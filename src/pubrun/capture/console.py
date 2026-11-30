import sys
import logging
import threading
from datetime import datetime, timezone
from typing import Any, Collection, Dict, Iterable, Optional, TextIO
from pathlib import Path

from pubrun.capture.signals import finalization_lock
from pubrun.config import _section

logger = logging.getLogger("pubrun")

_CONSOLE_MODES = ("off", "basic", "standard", "deep")
_NON_TTY_MODES = ("inherit", "off", "basic", "standard", "deep")

# Per-thread console-recording pause gate (ref-counted). When depth > 0 on the
# calling thread, TqdmSafeTee.write still passes data through to the real stream
# but does NOT record it to the log file. Thread-local so a pause on one thread
# does not blind another thread's capture. Covers both the stdout and stderr
# tees (they consult this shared module-level gate). (IPD 20260705.)
_tee_local = threading.local()


def _tee_depth() -> int:
    return getattr(_tee_local, "depth", 0)


def _tee_paused() -> bool:
    """True if console RECORDING is suspended on the calling thread."""
    return _tee_depth() > 0


def pause_console() -> None:
    """Suspend console recording on the CALLING thread (ref-counted)."""
    _tee_local.depth = _tee_depth() + 1


def resume_console() -> None:
    """Undo one pause_console() on the calling thread (never below 0)."""
    _tee_local.depth = max(0, _tee_depth() - 1)


def _is_jupyter_kernel() -> bool:
    """Detect if running inside a Jupyter/IPython notebook kernel."""
    try:
        if "IPython" not in sys.modules:
            return False
        from IPython import get_ipython
        ip = get_ipython()
        if ip is None:
            return False
        # ZMQInteractiveShell = Jupyter kernel; TerminalInteractiveShell = IPython CLI
        return ip.__class__.__name__ == "ZMQInteractiveShell"
    except Exception:
        return False


def _normalize_console_mode(value: Any, allowed: Collection[str]) -> Optional[str]:
    """Return stripped, lower-cased ``value`` when it is a string in ``allowed``, else ``None``."""
    if isinstance(value, str):
        normalized = value.strip().lower()
        if normalized in allowed:
            return normalized
    return None


def resolve_console_mode(config: Dict[str, Any], force_base: Optional[str] = None) -> str:
    """Resolve the effective console capture mode considering context.

    Applies Jupyter and non-TTY overrides on top of the base capture_mode.

    Args:
        config: Resolved pubrun configuration.
        force_base: If given (e.g. ``"standard"`` from the ``full`` import mode),
            use it as the base instead of reading ``[console].capture_mode`` — the
            import mode forces the console tee on regardless of config. The
            Jupyter and non-TTY safety guards below STILL apply on top of it.

    Returns:
        The effective capture mode string ("off", "basic", "standard", "deep").
    """
    console_cfg = _section(config, "console")
    raw_base = force_base if force_base else console_cfg.get("capture_mode", "off")
    base_mode = _normalize_console_mode(raw_base, _CONSOLE_MODES)
    if base_mode is None:
        logger.warning(
            "pubrun: unrecognized [console].capture_mode %r; falling back to 'off'",
            raw_base,
        )
        return "off"

    if base_mode == "off":
        return "off"

    # Jupyter override
    if _is_jupyter_kernel():
        raw_jupyter_mode = console_cfg.get("jupyter_mode", "off")
        jupyter_mode = _normalize_console_mode(raw_jupyter_mode, _CONSOLE_MODES)
        if jupyter_mode is None:
            logger.warning(
                "pubrun: unrecognized [console].jupyter_mode %r; falling back to 'off'",
                raw_jupyter_mode,
            )
            return "off"
        return jupyter_mode

    # Non-TTY override
    try:
        is_non_tty = not sys.stdout.isatty()
    except Exception:
        is_non_tty = False  # isatty() can fail on broken streams; ignore

    if is_non_tty:
        raw_non_tty_mode = console_cfg.get("non_tty_mode", "inherit")
        non_tty_mode = _normalize_console_mode(raw_non_tty_mode, _NON_TTY_MODES)
        if non_tty_mode is None:
            logger.warning(
                "pubrun: unrecognized [console].non_tty_mode %r; falling back to 'off'",
                raw_non_tty_mode,
            )
            return "off"
        if non_tty_mode != "inherit":
            return non_tty_mode

    return base_mode

class TqdmSafeTee:
    """Transparent stream proxy that tees writes to a log file.

    Strips carriage-return (``\r``) redraws so progress bars don't
    inflate the log file.
    """
    _MAX_BUFFER_CHARS = 65536

    def __init__(self, original_stream: Optional[TextIO], log_file: Optional[TextIO], timestamped: bool = False) -> None:
        """Initialize the tee with the original stream and an optional log file."""
        self.original_stream: Optional[TextIO] = original_stream
        self.log_file: Optional[TextIO] = log_file
        self.timestamped = timestamped
        self.line_count = 0
        self._current_buffer = ""
        # A write ending in "\r" may be the first half of a "\r\n" split across
        # two write() calls, so the overwrite decision is deferred to the next chunk.
        self._pending_cr = False
        # Reentrant so a log write that re-enters the tee on the same thread
        # (for example a logging handler bound to this stream) cannot deadlock.
        self._lock = threading.RLock()
        self._log_write_failed = False
        self._error_guard = threading.local()

    def _handle_log_error(self, exc: BaseException) -> None:
        """Detach a failing log handle once and emit at most one bounded debug message."""
        was_failed = self._log_write_failed
        self._log_write_failed = True
        self.log_file = None
        if not was_failed and not getattr(self._error_guard, "active", False):
            self._error_guard.active = True
            try:
                from pubrun.capture.redaction import format_safe_error_detail
                logger.debug(
                    "pubrun tee log write failed: %s",
                    format_safe_error_detail(exc),
                )
            except Exception:
                pass
            finally:
                self._error_guard.active = False

    def write(self, data: str) -> int:
        """Write data to the original stream and the log file.

        Carriage returns (``\r``) trigger a buffer squash to prevent
        progress bar redraws from bloating the log file.
        """
        if getattr(self._error_guard, "active", False):
            return len(data)

        # 1. Passthrough exactly what was originally sent to the user's console
        if self.original_stream is not None:
            try:
                ret = self.original_stream.write(data)
            except BrokenPipeError:
                # Downstream reader closed (e.g., piped to head). Don't crash —
                # let the signal handler record SIGPIPE and let the process exit cleanly.
                ret = len(data)
            except (OSError, ValueError):
                # The original stream may be closed or in a bad state (e.g. host code
                # closed sys.stdout, or "I/O operation on closed file"). The tee must
                # never surface an error the plain stream would not have here; report
                # the bytes as consumed and keep logging. (IPD 20260705 EC-16.)
                ret = len(data)
        else:
            ret = len(data)

        # If logging is disabled or file is closed, simply return what was written
        log_file = self.log_file
        if not log_file or getattr(log_file, "closed", False):
            return ret

        # Paused on this thread? Output already passed through above; skip
        # RECORDING it (thread-local, ref-counted). (IPD 20260705 pause/resume.)
        # Inlined `getattr` (no helper-call indirection) to keep this hot-path
        # check cheap; the module-level pause_console/resume_console maintain
        # `_tee_local.depth`. When no pause has ever occurred on this thread the
        # attribute is absent, so the default-0 getattr is the common fast path.
        if getattr(_tee_local, "depth", 0):
            return ret

        if not data:
            return ret

        with finalization_lock(self._lock, 0.25) as acquired:
            if not acquired:
                return ret
            log_file = self.log_file
            if not log_file or getattr(log_file, "closed", False):
                return ret
            try:
                # 2. Process strings for log file safely (handling carriage returns aka TQDM interception).
                # Compute timestamp lazily only when at least one line is actually written.
                ts: Optional[str] = None
                timestamped = self.timestamped

                if '\r' not in data and not self._pending_cr:
                    # Fast path: no carriage returns and no deferred CR state.
                    if '\n' not in data:
                        self._current_buffer += data
                        if len(self._current_buffer) >= self._MAX_BUFFER_CHARS:
                            if timestamped:
                                ts = f"[{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]}Z] "
                                log_file.write(ts + self._current_buffer + '\n')
                            else:
                                log_file.write(self._current_buffer + '\n')
                            self.line_count += 1
                            self._current_buffer = ""
                    else:
                        if timestamped:
                            ts = f"[{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]}Z] "
                        else:
                            ts = ""
                        lines = data.split('\n')
                        last_idx = len(lines) - 1
                        if last_idx == 1 and not lines[1]:
                            # Most common single-line write("...\n") fast path.
                            full_line = (
                                self._current_buffer + lines[0]
                                if self._current_buffer
                                else lines[0]
                            )
                            if ts:
                                log_file.write(ts + full_line + '\n')
                            else:
                                log_file.write(full_line + '\n')
                            self.line_count += 1
                            self._current_buffer = ""
                        else:
                            for j, line in enumerate(lines):
                                if j < last_idx:
                                    full_line = (
                                        self._current_buffer + line
                                        if self._current_buffer
                                        else line
                                    )
                                    if ts:
                                        log_file.write(ts + full_line + '\n')
                                    else:
                                        log_file.write(full_line + '\n')
                                    self.line_count += 1
                                    self._current_buffer = ""
                                elif line:
                                    self._current_buffer = line
                                    if len(self._current_buffer) >= self._MAX_BUFFER_CHARS:
                                        if ts:
                                            log_file.write(ts + self._current_buffer + '\n')
                                        else:
                                            log_file.write(self._current_buffer + '\n')
                                        self.line_count += 1
                                        self._current_buffer = ""
                else:
                    # Full CR/CRLF path: normalize CRLF to \n first, then split on
                    # remaining bare \r to squash progress bar redraws.
                    if self._pending_cr:
                        self._pending_cr = False
                        if not data.startswith('\n'):
                            # The deferred \r was a bare redraw, not half of a CRLF.
                            self._current_buffer = ""
                    text = data.replace('\r\n', '\n')
                    if text.endswith('\r'):
                        self._pending_cr = True
                        text = text[:-1]
                    segments = text.split('\r')
                    for i, segment in enumerate(segments):
                        if i > 0:
                            # A bare \r was encountered: discard the current buffer (progress bar redraw)
                            self._current_buffer = ""
                        lines = segment.split('\n')
                        last_idx = len(lines) - 1
                        # All but the last piece end with \n
                        for j, line in enumerate(lines):
                            if j < last_idx:
                                if ts is None:
                                    ts = (
                                        f"[{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]}Z] "
                                        if timestamped
                                        else ""
                                    )
                                full_line = self._current_buffer + line
                                if ts:
                                    log_file.write(ts + full_line + '\n')
                                else:
                                    log_file.write(full_line + '\n')
                                self.line_count += 1
                                self._current_buffer = ""
                            else:
                                self._current_buffer += line
                                if len(self._current_buffer) >= self._MAX_BUFFER_CHARS:
                                    if ts is None:
                                        ts = (
                                            f"[{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]}Z] "
                                            if timestamped
                                            else ""
                                        )
                                    if ts:
                                        log_file.write(ts + self._current_buffer + '\n')
                                    else:
                                        log_file.write(self._current_buffer + '\n')
                                    self.line_count += 1
                                    self._current_buffer = ""
            except Exception as e:
                self._handle_log_error(e)

        return ret

    def writelines(self, lines: Iterable[str]) -> None:
        """Write an iterable of strings through ``write()`` so every line is captured."""
        for line in lines:
            self.write(line)

    def flush(self, *, final: bool = False) -> None:
        """Flush both the original stream and the log file.

        When ``final=True`` (run shutdown), flushes any buffered partial line
        even when it ended with a deferred carriage return (``_pending_cr``) or
        when console recording is paused on the calling thread.
        """
        if getattr(self._error_guard, "active", False):
            return
        if self.original_stream is not None:
            try:
                self.original_stream.flush()
            except (BrokenPipeError, OSError, ValueError):
                pass  # Downstream reader closed or original stream closed/broken
        # While paused on this thread, recording is suspended: do not move the
        # pending buffer into the log (the passthrough flush above still ran).
        # At shutdown (final=True), still flush any already-buffered text.
        if not final and _tee_paused():
            return
        log_file = self.log_file
        if not log_file or getattr(log_file, "closed", False):
            return
        with finalization_lock(self._lock, 0.25) as acquired:
            if not acquired:
                return
            log_file = self.log_file
            if log_file and not getattr(log_file, "closed", False):
                try:
                    # Dump whatever is left in the buffer on a flush. Mid-run, a
                    # buffer ending in a deferred \r is a progress redraw awaiting
                    # overwrite (or half a CRLF): leave it for the next write to
                    # resolve. At shutdown (final=True), flush non-empty buffered
                    # output and clear _pending_cr without emitting a blank line.
                    if self._current_buffer and (final or not self._pending_cr):
                        if self.timestamped:
                            ts = f"[{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3]}Z] "
                            log_file.write(ts + self._current_buffer + '\n')
                        else:
                            log_file.write(self._current_buffer + '\n')
                        self.line_count += 1
                        self._current_buffer = ""
                    if final:
                        self._pending_cr = False
                    log_file.flush()
                except Exception as e:
                    self._handle_log_error(e)

    def isatty(self) -> bool:
        """Return whether the underlying stream is a TTY, or False when None."""
        if self.original_stream is None:
            return False
        return bool(self.original_stream.isatty())

    def __getattr__(self, name: str) -> Any:
        """Delegate attribute access to the original stream (e.g. encoding)."""
        return getattr(self.original_stream, name)



class ConsoleInterceptor:
    """Manages tee-style interception of stdout/stderr into log files."""
    def __init__(
        self,
        run_dir: Path,
        mode: str,
        config: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Initialize the interceptor.

        Args:
            run_dir: Directory where log files will be written.
            mode: Capture mode (``"off"``, ``"basic"``, ``"standard"``, ``"deep"``).
            config: Optional resolved pubrun config for error-detail redaction.
        """
        self.run_dir = run_dir
        self.mode = mode
        self._config: Optional[Dict[str, Any]] = config
        self.stdout_log: Optional[TextIO] = None
        self.stderr_log: Optional[TextIO] = None
        self.stdout_tee: Optional[TqdmSafeTee] = None
        self.stderr_tee: Optional[TqdmSafeTee] = None

        # Save original streams for safe teardown later
        self.original_stdout = sys.stdout
        self.original_stderr = sys.stderr

        self._started = False
        self._failed_detail: Optional[str] = None
        self._faulthandler_owned = False
        self._faulthandler_was_enabled = False
        self._cached_result: Optional[Dict[str, Any]] = None

    @staticmethod
    def _flush_tee_final(tee: TqdmSafeTee) -> None:
        """Flush a tee at shutdown, tolerating 0-arg flush overrides."""
        if getattr(tee.flush, "__func__", None) is TqdmSafeTee.flush:
            tee.flush(final=True)
            return
        try:
            tee.flush(final=True)
        except TypeError as exc:
            if "final" in str(exc):
                tee.flush()
            else:
                raise

    def _cleanup_resources(self) -> tuple:
        """Run every teardown step independently and return (lines_out, lines_err, out_failed, err_failed)."""
        lines_out = 0
        lines_err = 0
        out_failed = False
        err_failed = False

        # 1. Revert stdout only if it still points to our tee.
        try:
            if self.stdout_tee is not None and sys.stdout is self.stdout_tee:
                sys.stdout = self.original_stdout
        except Exception:
            pass

        # 2. Revert stderr only if it still points to our tee.
        try:
            if self.stderr_tee is not None and sys.stderr is self.stderr_tee:
                sys.stderr = self.original_stderr
        except Exception:
            pass

        # 3. Flush stdout_tee, record metrics, and detach log_file under bounded tee lock.
        if self.stdout_tee is not None:
            with finalization_lock(self.stdout_tee._lock, 0.25) as acquired:
                try:
                    if acquired:
                        self._flush_tee_final(self.stdout_tee)
                except Exception:
                    out_failed = True
                finally:
                    try:
                        lines_out = self.stdout_tee.line_count
                    except Exception:
                        pass
                    try:
                        out_failed = out_failed or bool(
                            getattr(self.stdout_tee, "_log_write_failed", False)
                        )
                    except Exception:
                        pass
                    try:
                        self.stdout_tee.log_file = None
                    except Exception:
                        pass

        # 4. Flush stderr_tee, record metrics, and detach log_file under bounded tee lock.
        if self.stderr_tee is not None:
            with finalization_lock(self.stderr_tee._lock, 0.25) as acquired:
                try:
                    if acquired:
                        self._flush_tee_final(self.stderr_tee)
                except Exception:
                    err_failed = True
                finally:
                    try:
                        lines_err = self.stderr_tee.line_count
                    except Exception:
                        pass
                    try:
                        err_failed = err_failed or bool(
                            getattr(self.stderr_tee, "_log_write_failed", False)
                        )
                    except Exception:
                        pass
                    try:
                        self.stderr_tee.log_file = None
                    except Exception:
                        pass

        # 5. Disable faulthandler BEFORE closing stderr_log, only when we enabled it.
        if self._faulthandler_owned:
            try:
                import faulthandler
                faulthandler.disable()
            except Exception:
                pass
            finally:
                self._faulthandler_owned = False

        # 6. Close stdout_log independently.
        if self.stdout_log is not None:
            try:
                self.stdout_log.close()
            except Exception:
                pass
            finally:
                self.stdout_log = None

        # 7. Close stderr_log independently.
        if self.stderr_log is not None:
            try:
                self.stderr_log.close()
            except Exception:
                pass
            finally:
                self.stderr_log = None

        return lines_out, lines_err, out_failed, err_failed

    def suspend_for_migration(self) -> bool:
        """Safely disable owned faulthandler, flush/detach tees, and close log fds before moving run_dir.

        Returns True if owned faulthandler was active and should be re-enabled on resume.
        """
        was_faulthandler = False
        if self._faulthandler_owned:
            try:
                import faulthandler
                faulthandler.disable()
                was_faulthandler = True
            except Exception:
                pass
            finally:
                self._faulthandler_owned = False

        for tee, log_attr in ((self.stdout_tee, "stdout_log"), (self.stderr_tee, "stderr_log")):
            if tee is not None:
                with finalization_lock(tee._lock, 0.25) as acquired:
                    if acquired:
                        try:
                            tee.flush()
                        except Exception:
                            pass
                    tee.log_file = None
            log_handle = getattr(self, log_attr, None)
            if log_handle is not None:
                try:
                    log_handle.flush()
                except Exception:
                    pass
                finally:
                    try:
                        log_handle.close()
                    except Exception:
                        pass
                    finally:
                        setattr(self, log_attr, None)

        return was_faulthandler

    def resume_after_migration(self, new_dir: Path, *, reenable_faulthandler: bool = False) -> None:
        """Update run_dir, reopen console logs in append mode, reattach tees, and optionally re-enable faulthandler."""
        self.run_dir = new_dir
        if self.mode == "off" or not self._started:
            return

        for log_attr, tee, filename in (
            ("stdout_log", self.stdout_tee, "stdout.log"),
            ("stderr_log", self.stderr_tee, "stderr.log"),
        ):
            opened_handle: Optional[TextIO] = None
            try:
                opened_handle = open(
                    new_dir / filename, "a", encoding="utf-8", errors="backslashreplace"
                )
                setattr(self, log_attr, opened_handle)
                if tee is not None:
                    with finalization_lock(tee._lock, 0.25) as acquired:
                        if not acquired:
                            raise TimeoutError(
                                f"timed out acquiring tee lock while reopening {filename}"
                            )
                        tee.log_file = opened_handle
            except Exception as reopen_err:
                if opened_handle is not None:
                    try:
                        opened_handle.close()
                    except Exception:
                        pass
                setattr(self, log_attr, None)
                if tee is not None:
                    with finalization_lock(tee._lock, 0.25):
                        tee.log_file = None
                        tee._log_write_failed = True
                from pubrun.capture.redaction import format_safe_error_detail
                logger.debug(
                    "Failed to reopen %s after migration: %s",
                    filename,
                    format_safe_error_detail(reopen_err, self._config),
                )

        if reenable_faulthandler and self.stderr_log is not None:
            try:
                import faulthandler
                faulthandler.enable(file=self.stderr_log)
                self._faulthandler_owned = True
            except Exception:
                self._faulthandler_owned = False

    def migrate_directory(self, new_dir: Path) -> None:
        """Suspend, update target directory, and resume console logging in one step."""
        was_fh = self.suspend_for_migration()
        self.resume_after_migration(new_dir, reenable_faulthandler=was_fh)

    def start(self) -> bool:
        """Replace sys.stdout and sys.stderr with tee proxies transactionally.

        Returns True on success (including mode=="off"). On any setup error,
        rolls back opened handles, streams, and owned faulthandler state, records
        a bounded redacted failure detail, and returns False.
        """
        if self.mode == "off":
            return True
        if self._started:
            return True

        self._cached_result = None
        self._failed_detail = None
        self._faulthandler_owned = False
        self._faulthandler_was_enabled = False
        self.original_stdout = sys.stdout
        self.original_stderr = sys.stderr

        try:
            self.stdout_log = open(
                self.run_dir / "stdout.log", "w", encoding="utf-8", errors="backslashreplace"
            )
            self.stderr_log = open(
                self.run_dir / "stderr.log", "w", encoding="utf-8", errors="backslashreplace"
            )

            timestamped = self.mode in {"standard", "deep"}

            self.stdout_tee = TqdmSafeTee(self.original_stdout, self.stdout_log, timestamped)
            sys.stdout = self.stdout_tee

            self.stderr_tee = TqdmSafeTee(self.original_stderr, self.stderr_log, timestamped)
            sys.stderr = self.stderr_tee

            import faulthandler
            try:
                self._faulthandler_was_enabled = bool(faulthandler.is_enabled())
            except Exception:
                self._faulthandler_was_enabled = False
            if not self._faulthandler_was_enabled:
                try:
                    faulthandler.enable(file=self.stderr_log)
                    self._faulthandler_owned = True
                except Exception:
                    self._faulthandler_owned = False

            self._started = True
            return True
        except Exception as e:
            from pubrun.capture.redaction import format_safe_error_detail
            self._failed_detail = format_safe_error_detail(e, self._config)
            logger.debug("pubrun failed to intercept console: %s", self._failed_detail)
            self._cleanup_resources()
            self._started = False
            return False
        except BaseException:
            self._cleanup_resources()
            self._started = False
            raise

    def stop(self) -> Dict[str, Any]:
        """Restore original streams, close log files, and return capture metrics.

        Idempotent: repeated calls return a copy of the cached final result.
        """
        import copy

        if self._cached_result is not None:
            return copy.deepcopy(self._cached_result)

        was_started = self._started
        lines_out, lines_err, out_failed, err_failed = self._cleanup_resources()
        self._started = False

        if self._failed_detail is not None:
            result: Dict[str, Any] = {
                "capture_mode": self.mode,
                "stdout": {
                    "captured": False,
                    "path": None,
                    "lines_captured": None,
                },
                "stderr": {
                    "captured": False,
                    "path": None,
                    "lines_captured": None,
                },
                "combined": {"captured": False, "path": None, "lines_captured": None},
                "capture_state": {"status": "failed", "detail": self._failed_detail},
            }
        elif self.mode == "off":
            result = {
                "capture_mode": self.mode,
                "stdout": {
                    "captured": False,
                    "path": None,
                    "lines_captured": None,
                },
                "stderr": {
                    "captured": False,
                    "path": None,
                    "lines_captured": None,
                },
                "combined": {"captured": False, "path": None, "lines_captured": None},
                "capture_state": {"status": "complete"},
            }
        elif not was_started:
            result = {
                "capture_mode": self.mode,
                "stdout": {
                    "captured": False,
                    "path": None,
                    "lines_captured": None,
                },
                "stderr": {
                    "captured": False,
                    "path": None,
                    "lines_captured": None,
                },
                "combined": {"captured": False, "path": None, "lines_captured": None},
                "capture_state": {
                    "status": "unavailable",
                    "detail": "console interceptor was not started",
                },
            }
        else:
            if out_failed or err_failed:
                capture_state: Dict[str, Any] = {
                    "status": "partial",
                    "detail": "console log write failed during execution",
                }
            else:
                capture_state = {"status": "complete"}
            result = {
                "capture_mode": self.mode,
                "stdout": {
                    "captured": True,
                    "path": "stdout.log",
                    "lines_captured": lines_out,
                },
                "stderr": {
                    "captured": True,
                    "path": "stderr.log",
                    "lines_captured": lines_err,
                },
                # Dummy for combined, our phase 3 simply implements split
                "combined": {"captured": False, "path": None, "lines_captured": None},
                "capture_state": capture_state,
            }

        self._cached_result = result
        return copy.deepcopy(result)
