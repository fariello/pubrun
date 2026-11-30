"""TTY-safe process spawning, signal forwarding, and POSIX wait4 reaping for ``pubrun exec``.

Avoids calling ``start_new_session=True`` when attached to an interactive
teletypewriter (TTY) so interactive programs retain their controlling terminal,
foreground process group, window-resize signals, and job control. On non-TTY
Portable Operating System Interface (POSIX) batch and High-Performance
Computing (HPC) runs, spawns the child in its own session so forwarded signals
reach the child's entire process group.
"""
from dataclasses import dataclass
import math
import os
import signal
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

MAX_SIGNALS_RECORDED: int = 1000

_POSIX_SIGNAL_NAMES: Tuple[str, ...] = (
    "SIGINT",
    "SIGTERM",
    "SIGHUP",
    "SIGUSR1",
    "SIGUSR2",
)

_WINDOWS_SIGNAL_NAMES: Tuple[str, ...] = (
    "SIGINT",
    "SIGTERM",
    "SIGBREAK",
)


@dataclass
class ExecWaitResult:
    """Exit status and POSIX ``rusage`` telemetry collected when a wrapped child exits."""

    returncode: int
    exit_code: int
    outcome: str
    terminating_signal: Optional[int]
    max_rss_bytes: Optional[int]
    cpu_time_seconds: Optional[float]


def is_interactive_tty() -> bool:
    """Return True if any standard stream (stdin, stdout, stderr) is an interactive TTY.

    Handles ``None``, closed, or replaced streams defensively without raising.
    """
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if stream is None:
            continue
        isatty = getattr(stream, "isatty", None)
        if not callable(isatty):
            continue
        try:
            if bool(isatty()):
                return True
        except Exception:
            continue
    return False


def _signal_name(signum: int) -> str:
    """Resolve a numeric signal to its symbolic name (for example ``'SIGTERM'``)."""
    try:
        return signal.Signals(signum).name
    except (ValueError, AttributeError):
        return f"SIG{signum}"


def _interrupt_signal_numbers() -> Tuple[int, ...]:
    """Return OS signal numbers that map to an ``'interrupted'`` run outcome."""
    nums: List[int] = []
    for name in ("SIGINT", "SIGTERM", "SIGHUP"):
        sig = getattr(signal, name, None)
        if sig is not None:
            nums.append(int(sig))
    return tuple(nums)


class ExecSignalForwarder:
    """Manage signal handlers, TTY-safe spawning, signal forwarding, and child reaping.

    Install handlers via ``install()`` (or as a context manager) **before**
    calling ``spawn()`` so signals arriving during process creation are buffered
    and forwarded once the child process handle exists. Always call
    ``restore()`` in a ``finally`` block.
    """

    def __init__(self, *, interactive_tty: Optional[bool] = None) -> None:
        self.interactive_tty: bool = (
            is_interactive_tty() if interactive_tty is None else bool(interactive_tty)
        )
        self.use_new_session: bool = (
            False if sys.platform == "win32" else (not self.interactive_tty)
        )
        self._proc: Optional[Any] = None
        self._prev_handlers: Dict[int, Any] = {}
        self._signals_received: List[Dict[str, Any]] = []
        self._seen_signal_numbers: Set[int] = set()
        self._signals_truncated: int = 0
        self._pending_signals: List[int] = []
        self._sigint_count: int = 0
        self._installed: bool = False

    def __enter__(self) -> "ExecSignalForwarder":
        self.install()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.restore()

    def _record_signal(self, signum: int) -> None:
        """Record one received OS signal while respecting ``MAX_SIGNALS_RECORDED``."""
        sig_int = int(signum)
        self._seen_signal_numbers.add(sig_int)
        if len(self._signals_received) < MAX_SIGNALS_RECORDED:
            self._signals_received.append(
                {
                    "signal": sig_int,
                    "signal_name": _signal_name(sig_int),
                    "timestamp_utc": time.time(),
                }
            )
        else:
            self._signals_truncated += 1

    def _forward_signal_to_child(
        self, proc: Any, signum: int, *, from_buffer: bool = False
    ) -> None:
        """Deliver ``signum`` to ``proc`` using TTY-safe or process-group semantics."""
        if getattr(proc, "returncode", None) is not None:
            return

        if sys.platform == "win32":
            sigterm = getattr(signal, "SIGTERM", None)
            sigbreak = getattr(signal, "SIGBREAK", None)
            if signum in (sigterm, sigbreak):
                try:
                    proc.terminate()
                except OSError:
                    pass
            return

        if self.use_new_session:
            try:
                os.killpg(proc.pid, signum)
                return
            except (ProcessLookupError, PermissionError, OSError):
                pass
            try:
                os.kill(proc.pid, signum)
            except (ProcessLookupError, PermissionError, OSError):
                pass
            return

        # Interactive TTY mode (start_new_session=False): never signal the shared
        # caller process group with os.killpg.
        sigint = getattr(signal, "SIGINT", 2)
        if signum == int(sigint):
            # First live SIGINT lets native foreground-group Ctrl+C reach the
            # child without sending an immediate duplicate. A buffered SIGINT
            # was received while _proc was None: if it arrived before the child
            # called exec, the child never received it and forwarding is the
            # only delivery; if it arrived after exec but before Popen returned,
            # the terminal already delivered it through the shared foreground
            # process group and forwarding sends a second SIGINT. Both windows
            # are short, and losing Ctrl+C silently ignores the user, which is
            # worse than a rare duplicate. New-session mode is unaffected
            # because the child is not in the foreground process group.
            if self._sigint_count <= 1 and not from_buffer:
                return
            try:
                os.kill(proc.pid, int(sigint))
            except (ProcessLookupError, PermissionError, OSError):
                pass
            return

        try:
            os.kill(proc.pid, signum)
        except (ProcessLookupError, PermissionError, OSError):
            pass

    def _on_signal(self, signum: int, _frame: Any) -> None:
        """Handle an incoming OS signal by recording it and forwarding or buffering."""
        sig_int = int(signum)
        self._record_signal(sig_int)

        sigint = getattr(signal, "SIGINT", 2)
        if sig_int == int(sigint):
            self._sigint_count += 1

        proc = self._proc
        if proc is None:
            if len(self._pending_signals) < MAX_SIGNALS_RECORDED:
                self._pending_signals.append(sig_int)
            return

        self._forward_signal_to_child(proc, sig_int)

    def install(self) -> None:
        """Install signal handlers before spawning the wrapped process.

        Tolerates ``ValueError`` when invoked off the main thread (for example in
        unit tests).
        """
        if self._installed:
            return
        names = _WINDOWS_SIGNAL_NAMES if sys.platform == "win32" else _POSIX_SIGNAL_NAMES
        for name in names:
            sig = getattr(signal, name, None)
            if sig is None:
                continue
            sig_num = int(sig)
            try:
                prev = signal.signal(sig, self._on_signal)
                self._prev_handlers[sig_num] = prev
            except (ValueError, OSError):
                continue
        self._installed = True

    def restore(self) -> None:
        """Restore every previously installed signal handler and clear transient state."""
        for sig_num, prev in list(self._prev_handlers.items()):
            try:
                signal.signal(sig_num, prev)
            except (ValueError, OSError):
                pass
        self._prev_handlers.clear()
        self._installed = False
        self._proc = None
        self._pending_signals.clear()

    def attach_process(self, proc: Any) -> None:
        """Bind the spawned ``Popen`` object and flush any signals buffered during spawn."""
        self._proc = proc
        if self._pending_signals:
            buffered = list(self._pending_signals)
            self._pending_signals.clear()
            for sig_num in buffered:
                self._forward_signal_to_child(proc, sig_num, from_buffer=True)

    def spawn(
        self,
        command_args: Sequence[str],
        *,
        env: Optional[Dict[str, str]] = None,
        stdin: Any = None,
        stdout: Any = None,
        stderr: Any = None,
        cwd: Optional[str] = None,
    ) -> Any:
        """Spawn the wrapped child process with TTY-safe session settings.

        On POSIX, passes ``start_new_session=False`` on interactive TTYs and
        ``start_new_session=True`` on non-TTY batch/pipe invocations. On Windows,
        never passes ``start_new_session=True``.
        """
        kwargs: Dict[str, Any] = {
            "env": env,
            "stdin": stdin,
            "stdout": stdout,
            "stderr": stderr,
        }
        if cwd is not None:
            kwargs["cwd"] = cwd
        if sys.platform != "win32":
            kwargs["start_new_session"] = self.use_new_session

        proc = subprocess.Popen(list(command_args), **kwargs)
        self.attach_process(proc)
        return proc

    def wait_child(self, proc: Any) -> ExecWaitResult:
        """Wait for ``proc`` to terminate, collect POSIX ``wait4`` ``rusage``, and map outcome."""
        max_rss_bytes: Optional[int] = None
        cpu_time_seconds: Optional[float] = None

        if proc.returncode is None:
            if sys.platform != "win32" and hasattr(os, "wait4"):
                status: Optional[int] = None
                rusage: Any = None
                while True:
                    try:
                        _, status, rusage = os.wait4(proc.pid, 0)
                        break
                    except InterruptedError:
                        continue
                    except KeyboardInterrupt:
                        sigint = int(getattr(signal, "SIGINT", 2))
                        self._record_signal(sigint)
                        self._sigint_count += 1
                        self._forward_signal_to_child(proc, sigint)
                        continue
                    except ChildProcessError:
                        proc.wait()
                        status = None
                        rusage = None
                        break

                if status is not None:
                    if os.WIFSIGNALED(status):
                        proc.returncode = -os.WTERMSIG(status)
                    elif os.WIFEXITED(status):
                        proc.returncode = os.WEXITSTATUS(status)
                    else:
                        proc.wait()

                    if rusage is not None:
                        ru_maxrss = getattr(rusage, "ru_maxrss", 0)
                        if (
                            isinstance(ru_maxrss, (int, float))
                            and not isinstance(ru_maxrss, bool)
                            and ru_maxrss > 0
                        ):
                            if sys.platform == "darwin":
                                max_rss_bytes = int(ru_maxrss)
                            else:
                                max_rss_bytes = int(ru_maxrss) * 1024

                        ru_utime = getattr(rusage, "ru_utime", None)
                        ru_stime = getattr(rusage, "ru_stime", None)
                        if (
                            isinstance(ru_utime, (int, float))
                            and isinstance(ru_stime, (int, float))
                            and not isinstance(ru_utime, bool)
                            and not isinstance(ru_stime, bool)
                            and math.isfinite(ru_utime)
                            and math.isfinite(ru_stime)
                        ):
                            cpu_time_seconds = max(0.0, float(ru_utime) + float(ru_stime))
            else:
                while proc.returncode is None:
                    try:
                        proc.wait()
                    except KeyboardInterrupt:
                        sigint = int(getattr(signal, "SIGINT", 2))
                        self._record_signal(sigint)
                        self._sigint_count += 1
                        continue

        rc = int(proc.returncode) if proc.returncode is not None else int(proc.wait())
        exit_code, outcome, terminating_signal = self._translate_status(rc)
        return ExecWaitResult(
            returncode=rc,
            exit_code=exit_code,
            outcome=outcome,
            terminating_signal=terminating_signal,
            max_rss_bytes=max_rss_bytes,
            cpu_time_seconds=cpu_time_seconds,
        )

    def _translate_status(self, returncode: int) -> Tuple[int, str, Optional[int]]:
        """Translate raw ``Popen.returncode`` to ``(exit_code, outcome, terminating_signal)``."""
        received_sigs = self._seen_signal_numbers
        interrupt_sigs = set(_interrupt_signal_numbers())

        if returncode == 0:
            return (0, "completed", None)

        if returncode > 0:
            if any(
                returncode == 128 + s and s in received_sigs
                for s in interrupt_sigs
            ):
                return (returncode, "interrupted", None)
            return (returncode, "failed", None)

        # POSIX signal termination (returncode == -signal_number).
        sig_num = -returncode
        if sig_num not in received_sigs:
            self._record_signal(sig_num)
        outcome = "interrupted" if sig_num in interrupt_sigs else "failed"
        return (128 + sig_num, outcome, sig_num)

    def to_signals_section(self, *, exit_code: Optional[int]) -> Dict[str, Any]:
        """Build a schema-valid ``signals`` manifest section dict."""
        section: Dict[str, Any] = {
            "signals_received": [dict(rec) for rec in self._signals_received],
            "exit_code": exit_code,
            "exit_exception": None,
            "capture_state": {"status": "complete"},
        }
        if self._signals_truncated > 0:
            section["signals_truncated"] = self._signals_truncated
        return section
