"""
Signal and exit-code capture for pubrun.

Design principles:
    1. **Chain, don't replace** -- Every installed handler saves the previous
       handler and invokes it after recording.  If the importing script had
       its own SIGINT handler, pubrun calls it unchanged.
    2. **Record, don't suppress** -- Signals are logged with timestamp and
       signal number/name; the original behavior (raise KeyboardInterrupt,
       terminate, etc.) proceeds normally.
    3. **Exit code capture** -- A thin wrapper around sys.excepthook captures
       SystemExit codes; atexit captures clean exits (code 0).  The process
       still exits with the same code the user's script intended.
    4. **Platform-safe** -- Only registers handlers for signals that exist on
       the current OS (e.g. SIGHUP is unavailable on Windows).
"""
import os
import signal
import sys
import threading
import time
import weakref
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


# Maximum number of signal records retained per run manifest.
MAX_SIGNALS_RECORDED = 1000

# Signals we attempt to intercept (subset of catchable, meaningful signals).
# We intentionally omit SIGKILL/SIGSTOP (uncatchable) and obscure signals.
_TARGET_SIGNALS: List[str] = [
    "SIGINT",    # Ctrl+C -> KeyboardInterrupt
    "SIGTERM",   # Polite kill
    "SIGHUP",    # Terminal hangup (Unix only)
    "SIGPIPE",   # Broken pipe (Unix only) — downstream reader closed
    "SIGUSR1",   # User-defined (Unix only)
    "SIGUSR2",   # User-defined (Unix only)
    "SIGBREAK",  # Ctrl+Break on Windows
]

# Signals that will kill the process when delivered with SIG_DFL disposition.
# For these, we must finalize the run before re-delivering.
_LETHAL_SIGNALS: set = set()
for _sig_name in (
    "SIGTERM",
    "SIGHUP",
    "SIGUSR1",
    "SIGUSR2",
    "SIGINT",
    "SIGPIPE",
    "SIGBREAK",
):
    _sig = getattr(signal, _sig_name, None)
    if _sig is not None:
        _LETHAL_SIGNALS.add(_sig)


# Re-entrancy latch for _finalize_active_run(). Signal handlers run on the main
# thread between bytecodes, so a second lethal signal can arrive while the first
# one is still writing artifacts; the nested call must return immediately.
_finalizing_active_run: bool = False
_finalizing_thread_ident: Optional[int] = None
_finalizing_pid: Optional[int] = None
_finalizing_generation: int = 0
# Lock object ids that already timed out during the current signal finalization;
# subsequent acquires for the same lock only try a non-blocking acquire.
_timed_out_locks: Set[int] = set()


def _reset_finalization_state_in_child() -> None:
    """Reset inherited signal-finalization latch state in a POSIX forked child."""
    global _finalizing_active_run, _finalizing_thread_ident, _finalizing_pid, _finalizing_generation
    _finalizing_active_run = False
    _finalizing_generation += 1
    _timed_out_locks.clear()
    _finalizing_thread_ident = None
    _finalizing_pid = None


_register_at_fork = getattr(os, "register_at_fork", None)
if _register_at_fork is not None:
    _register_at_fork(after_in_child=_reset_finalization_state_in_child)


def in_signal_finalization() -> bool:
    """Return True while the current thread is finalizing a lethal signal."""
    gen = _finalizing_generation
    if not _finalizing_active_run:
        return False
    pid = _finalizing_pid
    tid = _finalizing_thread_ident
    if not _finalizing_active_run or _finalizing_generation != gen:
        return False
    if pid not in (None, os.getpid()):
        return False
    if tid is not None:
        return threading.get_ident() == tid
    return True


class finalization_lock:
    """Acquire ``lock`` normally, or with a bound during lethal-signal finalization.

    Outside signal finalization (``in_signal_finalization()`` is False), this
    acquires ``lock`` with a normal blocking acquire and returns ``True`` from
    ``__enter__``. During signal finalization on the finalizing thread, it waits
    at most ``timeout`` seconds (or uses ``acquire(blocking=False)`` if ``lock``
    already timed out in this finalization), returning ``True`` when the lock is
    held and ``False`` when it gave up so the caller can proceed lock-free.
    """

    __slots__ = ("_lock", "_timeout", "_acquired")

    def __init__(self, lock: Any, timeout: float) -> None:
        self._lock = lock
        self._timeout = timeout
        self._acquired = False

    def __enter__(self) -> bool:
        if not in_signal_finalization():
            self._lock.acquire()
            self._acquired = True
            return True

        lock_id = id(self._lock)
        if lock_id in _timed_out_locks:
            acquired = bool(self._lock.acquire(blocking=False))
        else:
            acquired = bool(self._lock.acquire(timeout=self._timeout))
            if not acquired:
                _timed_out_locks.add(lock_id)
        self._acquired = acquired
        return acquired

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        if self._acquired:
            self._acquired = False
            self._lock.release()


# Signal-context lock rule: during signal finalization, never block without a
# bound; on timeout, do the work lock-free and still write the manifest.
#
# Lock inventory (every lock audited for lethal-signal finalization):
# - src/pubrun/core.py::_run_lock (RLock): bounded 2.0 s via finalization_lock in Run._finalize_state; lock-free fallback prevents cross-thread deadlock with pubrun-hw.
# - src/pubrun/writer.py::ArtifactWriter._write_lock (RLock): bounded 2.0 s via finalization_lock in ArtifactWriter.write_artifacts; lock-free fallback still writes manifest.json.
# - src/pubrun/tracker.py::Run._errors_lock (Lock): bounded 0.25 s via finalization_lock in Run._check_section_failed, Run._store_capture_error_detail, and Run.to_manifest_dict; lock-free fallback.
# - src/pubrun/tracker.py::Run._data_files_lock (Lock): bounded 0.25 s via finalization_lock in Run.to_manifest_dict, file_io.finalize_pending_registrations, and file_io.get_or_create_budget_tracker; lock-free fallback.
# - src/pubrun/capture/file_io.py::FileIoBudgetTracker._lock (Lock): bounded 0.25 s via finalization_lock in all FileIoBudgetTracker methods; lock-free fallback.
# - src/pubrun/events.py::EventStream._lock (Lock): bounded 0.25 s via finalization_lock in EventStream.emit (drops event on timeout) and EventStream.close (returns without closing; OS closes fd at exit).
# - src/pubrun/capture/subprocesses.py::SubprocessSpy._lock (Lock, class): bounded 0.25 s via finalization_lock in SubprocessSpy.finalize_all (and its _complete_record helper) and SubprocessSpy.uninstall; lock-free fallback.
# - src/pubrun/capture/resources.py::ResourceWatcher._lock (Lock): bounded 0.25 s via finalization_lock in ResourceWatcher.stop (with 0.5 s thread join cap) and ResourceWatcher.to_manifest_dict; lock-free fallback.
# - src/pubrun/__init__.py::_commit_lock (Lock): unchanged; startup manifest write caches the commit before the active run is published, so _get_commit returns without taking the lock.
# - src/pubrun/capture/signals.py::SignalExitCapture._lock (RLock): unchanged; get_records already uses acquire(blocking=False) with lock-free fallback (commit 94e504a).
# - src/pubrun/capture/console.py::TqdmSafeTee._lock (RLock): bounded 0.25 s via finalization_lock in TqdmSafeTee.write, TqdmSafeTee.flush, ConsoleInterceptor.suspend_for_migration, ConsoleInterceptor.resume_after_migration, and ConsoleInterceptor._cleanup_resources (skips flush on timeout, still detaches log_file).
# - src/pubrun/capture/packages.py::_CACHE_LOCK and _DistributionIndex._files_lock (Lock): unchanged; main thread holds them only at startup (before handlers are installed) or inside _finalize_state after _finalized is latched.
# - src/pubrun/writer.py::_durability_warn_lock and src/pubrun/capture/file_io.py::_warn_lock (Lock): unchanged; only acquired when a configuration value is invalid.
# - src/pubrun/_bootstrap.py::_lock, src/pubrun/core.py::_start_lock, and src/pubrun/core.py::_pubrun_log_lock (Lock): unchanged; not reached during finalization (_bootstrap.get_import_metadata takes no lock).
def _finalize_active_run() -> None:
    """Best-effort finalization of the active run before process death.

    Called when a lethal signal (SIGTERM, SIGHUP, SIGUSR1, SIGUSR2, SIGINT,
    SIGPIPE, SIGBREAK) is about to kill the process via SIG_DFL re-delivery.
    Imports tracker lazily to avoid circular imports. A nested call made while
    a finalization is already in progress returns without writing.
    """
    global _finalizing_active_run, _finalizing_thread_ident, _finalizing_pid, _finalizing_generation
    pid = os.getpid()
    if _finalizing_active_run and _finalizing_pid in (None, pid):
        return
    _finalizing_thread_ident = threading.get_ident()
    _finalizing_pid = pid
    _finalizing_generation += 1
    _finalizing_active_run = True
    run: Any = None
    try:
        from pubrun.tracker import get_current_run
        run = get_current_run()
        if (
            run
            and getattr(run, "pid", pid) == pid
            and hasattr(run, "writer")
            and run.writer
        ):
            run.writer.write_artifacts()
    except Exception:
        pass  # Best-effort: never crash during signal handling
    finally:
        _finalizing_active_run = False
        _finalizing_generation += 1
        _timed_out_locks.clear()
        _finalizing_thread_ident = None
        _finalizing_pid = None
        sig_cap = (
            getattr(run, "signal_capture", None)
            if run is not None and getattr(run, "pid", pid) == pid
            else None
        )
        if sig_cap is not None and not getattr(sig_cap, "_installed", True):
            try:
                sig_cap._restore_signal_handlers()
            except Exception:
                pass


class SignalExitCapture:
    """Non-intrusive signal and exit-code recorder.

    Installs thin shim handlers that:
      - Record the signal number + timestamp in an internal list.
      - Forward to the previously-installed handler (user's or default).

    Also wraps ``sys.excepthook`` to capture unhandled exceptions and
    ``sys.exit`` to capture explicit exit codes (CPython never passes
    ``SystemExit`` to ``sys.excepthook``).
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        # Re-entrant: signal handlers run on the main thread and can interrupt
        # code that already holds this lock (for example get_records() inside
        # a manifest write), so a non-reentrant lock could deadlock forever.
        self._lock = threading.RLock()
        self._config: Optional[Dict[str, Any]] = config
        self._signals_received: List[Dict[str, Any]] = []
        self._signals_truncated: int = 0
        self._fatal_signal: Optional[str] = None
        self._terminating_signal: Optional[str] = None
        self._exit_code: Optional[int] = None
        self._exit_exception: Optional[str] = None
        self._exit_exception_type: Optional[str] = None
        self._exit_from_sys_exit: bool = False
        self._installed = False
        self._active = False
        self._signals_unavailable = False
        self._install_error: Optional[str] = None
        self._previous_handlers: Dict[int, Any] = {}
        self._installed_handlers: Dict[int, Callable] = {}
        self._prev_signal_owner_refs: Dict[int, Any] = {}
        self._previous_excepthook: Optional[Callable] = None
        self._installed_excepthook: Optional[Callable] = None
        self._prev_excepthook_owner_ref: Optional[Any] = None
        self._previous_sys_exit: Optional[Callable] = None
        self._installed_sys_exit: Optional[Callable] = None
        self._prev_sys_exit_owner_ref: Optional[Any] = None
        self._previous_builtin_exits: Dict[str, Any] = {}
        self._installed_builtin_exits: Dict[str, Callable] = {}
        self._prev_builtin_exit_owner_refs: Dict[str, Any] = {}
        self._main_frame: Optional[Any] = None
        self._has_system_exit_arg: bool = False
        self._last_system_exit_arg: Any = None
        self._mon_tool_id: Optional[int] = None
        self._mon_code_obj: Optional[Any] = None

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def install(self) -> None:
        """Install signal shims and excepthook wrapper transactionally.

        Safe to call multiple times. On an unexpected setup error, rolls back
        any already-registered signal handlers or excepthook and re-raises.
        """
        if self._installed:
            return
        self._install_error = None
        self._signals_unavailable = False
        self._active = True
        try:
            self._install_signal_handlers()
            self._install_excepthook()
            self._install_sys_exit()
            self._install_builtin_exits()
            self._install_main_frame_monitoring()
        except Exception as e:
            from pubrun.capture.redaction import format_safe_error_detail
            self._active = False
            self._installed = False
            self._install_error = format_safe_error_detail(e, self._config)
            try:
                self._restore_signal_handlers()
            except Exception:
                pass
            try:
                self._restore_excepthook()
            except Exception:
                pass
            try:
                self._restore_sys_exit()
            except Exception:
                pass
            try:
                self._restore_builtin_exits()
            except Exception:
                pass
            try:
                self._cleanup_main_frame_monitoring()
            except Exception:
                pass
            raise
        self._installed = True

    def uninstall(self) -> None:
        """Deactivate wrappers and restore still-owned handlers independently."""
        if not self._installed:
            return
        self._active = False
        self._installed = False
        self._config = None
        if not in_signal_finalization():
            try:
                self._restore_signal_handlers()
            except Exception:
                pass
        else:
            try:
                self._detach_signal_slots()
            except Exception:
                pass
        try:
            self._restore_excepthook()
        except Exception:
            pass
        try:
            self._restore_sys_exit()
        except Exception:
            pass
        try:
            self._restore_builtin_exits()
        except Exception:
            pass
        try:
            self._cleanup_main_frame_monitoring()
        except Exception:
            pass

    def get_records(self) -> Dict[str, Any]:
        """Return the captured signal/exit data for manifest inclusion.

        Never blocks on ``_lock``. A background manifest refresh calls this
        while holding ``pubrun.core._run_lock``; if the main thread holds
        ``_lock`` and a lethal signal makes it finalize (which takes
        ``_run_lock``), a blocking acquire here would deadlock both threads.
        When the lock is busy the snapshot is taken lock-free, which is safe
        because the signal shim and ``_set_exit`` already write lock-free.
        """
        acquired = self._lock.acquire(blocking=False)
        try:
            return self._snapshot_records()
        finally:
            if acquired:
                self._lock.release()

    def _snapshot_records(self) -> Dict[str, Any]:
        truncated = self._signals_truncated
        if self._install_error:
            capture_state: Dict[str, Any] = {
                "status": "failed",
                "detail": self._install_error,
            }
        elif self._signals_unavailable:
            capture_state = {
                "status": "partial",
                "detail": "signal handlers unavailable off main thread",
            }
        elif truncated > 0:
            capture_state = {
                "status": "partial",
                "detail": f"{truncated} additional signal(s) omitted",
            }
        else:
            capture_state = {"status": "complete"}
        result: Dict[str, Any] = {
            "signals_received": list(self._signals_received),
            "exit_code": self._exit_code,
            "exit_exception": self._exit_exception,
            "capture_state": capture_state,
        }
        if truncated > 0:
            result["signals_truncated"] = truncated
        return result

    def record_exit_code(self, code: Optional[int]) -> None:
        """Explicitly record the process exit code (called at finalization).

        Keeps the first recorded value, so a finalization-time default never
        overwrites a code captured from ``sys.exit`` or an unhandled exception.
        Does nothing while a lethal ``SIG_DFL`` signal is terminating the process.
        """
        with self._lock:
            if self._terminating_signal is not None:
                return
            if self._exit_code is None:
                self._exit_code = code

    def exit_exception_type(self) -> Optional[str]:
        """Return the class name of the exception that ended the process, if recorded."""
        return self._exit_exception_type

    def fatal_signal_name(self) -> Optional[str]:
        """Return the symbolic name of the lethal SIG_DFL signal finalizing this run, if any."""
        return self._fatal_signal

    def _set_exit(
        self,
        code: int,
        exc_str: Optional[str],
        exc_type_name: Optional[str],
        *,
        from_sys_exit: bool = False,
    ) -> None:
        """Record a definitive exit, overwriting any earlier value.

        Lock-free on purpose: this runs from the ``sys.exit`` wrapper, which a
        user signal handler may call while the main thread holds ``_lock``.
        Single attribute assignments are atomic under the GIL.
        """
        self._exit_code = code
        self._exit_exception = exc_str
        self._exit_exception_type = exc_type_name
        self._exit_from_sys_exit = from_sys_exit

    def clear_stale_sys_exit(self) -> None:
        """Clear a non-zero exit recorded by ``sys.exit()`` after execution continued.

        When host code catches ``SystemExit`` and resumes normal execution,
        calling this method resets the stale non-zero exit state so the run
        is not misclassified as failed at finalization.
        """
        if self._exit_from_sys_exit and self._exit_code not in (None, 0):
            self._exit_code = None
            self._exit_exception = None
            self._exit_exception_type = None
            self._exit_from_sys_exit = False

    # ------------------------------------------------------------------
    # Signal handler installation
    # ------------------------------------------------------------------

    def _install_signal_handlers(self) -> None:
        """Register shim handlers for all target signals available on this platform."""
        import logging
        install_failed = False
        for sig_name in _TARGET_SIGNALS:
            signum = getattr(signal, sig_name, None)
            if signum is None:
                continue  # Signal not available on this OS

            try:
                previous = signal.getsignal(signum)
                if previous is None:
                    # Non-Python C-level signal handler (for example CUDA, MPI,
                    # or OpenMP). Leave it untouched because Python cannot chain
                    # to or restore None.
                    logging.getLogger("pubrun").debug(
                        "pubrun: preserving native C-level handler for %s",
                        sig_name,
                    )
                    continue
                if (
                    callable(previous)
                    and getattr(previous, "_pubrun_shim_kind", None) == "signal"
                    and getattr(previous, "_pubrun_signum", None) == signum
                    and isinstance(getattr(previous, "_pubrun_owner_slot", None), list)
                ):
                    # Verify signal.signal() is permitted on this thread before rebinding.
                    signal.signal(signum, previous)
                    owner_slot = getattr(previous, "_pubrun_owner_slot")
                    prev_owner_ref = owner_slot[0]
                    owner_slot[0] = weakref.ref(self)
                    self._previous_handlers[signum] = getattr(
                        previous, "_pubrun_prev", signal.SIG_DFL
                    )
                    self._installed_handlers[signum] = previous
                    self._prev_signal_owner_refs[signum] = prev_owner_ref
                    continue
                shim = self._make_handler(signum, previous)
                signal.signal(signum, shim)
                # Only record the previous handler and shim if signal.signal() succeeded.
                self._previous_handlers[signum] = previous
                self._installed_handlers[signum] = shim
            except (OSError, ValueError):
                # Cannot set handler (e.g. not main thread, or signal not
                # settable). Skip and track for the warning below.
                install_failed = True

        # If installation failed for every attempted signal (typically because
        # we're not on the main thread), emit a single warning so users know why
        # signal data is missing.
        if install_failed and not self._previous_handlers:
            self._signals_unavailable = True
            logging.getLogger("pubrun").warning(
                "pubrun: signal capture unavailable (not running on the main thread). "
                "Signal and exit-code data will not be recorded for this run."
            )

    def _detach_signal_slots(self) -> None:
        """Detach this capture's weakref from any signal shim slots it currently owns."""
        for signum, installed_shim in list(self._installed_handlers.items()):
            owner_slot = getattr(installed_shim, "_pubrun_owner_slot", None)
            if not isinstance(owner_slot, list) or not owner_slot:
                continue
            cur_ref = owner_slot[0]
            if cur_ref is not None and cur_ref() is self:
                prev_owner_ref = self._prev_signal_owner_refs.get(signum)
                prev_owner = prev_owner_ref() if prev_owner_ref is not None else None
                if prev_owner is not None and prev_owner._active:
                    owner_slot[0] = prev_owner_ref
                else:
                    owner_slot[0] = None

    def _restore_signal_handlers(self) -> None:
        """Clear weakref slots and restore original handlers we displaced when still ours."""
        for signum, previous in list(self._previous_handlers.items()):
            try:
                installed_shim = self._installed_handlers.get(signum)
                prev_owner_ref = self._prev_signal_owner_refs.get(signum)
                keep_installed = False
                if installed_shim is not None:
                    owner_slot = getattr(installed_shim, "_pubrun_owner_slot", None)
                    if isinstance(owner_slot, list) and owner_slot:
                        cur_ref = owner_slot[0]
                        cur_owner = cur_ref() if cur_ref is not None else None
                        if cur_owner is self:
                            prev_owner = (
                                prev_owner_ref() if prev_owner_ref is not None else None
                            )
                            if prev_owner is not None and prev_owner._active:
                                owner_slot[0] = prev_owner_ref
                                keep_installed = True
                            else:
                                owner_slot[0] = None
                        elif cur_owner is not None and cur_owner._active:
                            keep_installed = True
                    if not keep_installed and signal.getsignal(signum) is installed_shim:
                        signal.signal(signum, previous)
            except Exception:
                pass
        self._previous_handlers.clear()
        self._installed_handlers.clear()
        self._prev_signal_owner_refs.clear()

    def _make_handler(self, signum: int, previous_handler: Any) -> Callable:
        """Create a weakref-backed shim handler that records the signal, then chains."""
        owner_slot: List[Optional[Any]] = [weakref.ref(self)]
        return _build_signal_shim(signum, previous_handler, owner_slot)

    # ------------------------------------------------------------------
    # sys.excepthook wrapper (captures SystemExit exit codes + unhandled exceptions)
    # ------------------------------------------------------------------

    def _install_excepthook(self) -> None:
        """Wrap sys.excepthook to capture SystemExit and unhandled exceptions."""
        prev_hook = sys.excepthook
        if (
            getattr(prev_hook, "_pubrun_shim_kind", None) == "excepthook"
            and isinstance(getattr(prev_hook, "_pubrun_owner_slot", None), list)
        ):
            owner_slot = getattr(prev_hook, "_pubrun_owner_slot")
            prev_owner_ref = owner_slot[0]
            owner_slot[0] = weakref.ref(self)
            self._previous_excepthook = getattr(prev_hook, "_pubrun_prev", None)
            self._installed_excepthook = prev_hook
            self._prev_excepthook_owner_ref = prev_owner_ref
            return

        self._previous_excepthook = prev_hook
        self._installed_excepthook = None
        self._prev_excepthook_owner_ref = None
        owner_slot = [weakref.ref(self)]
        excepthook_shim = _build_excepthook_shim(prev_hook, owner_slot)
        sys.excepthook = excepthook_shim
        self._installed_excepthook = excepthook_shim

    def _restore_excepthook(self) -> None:
        """Clear weakref slot and restore the original sys.excepthook if still ours.

        If a third party replaced sys.excepthook after we installed our wrapper,
        blindly restoring the previous hook would silently discard theirs. Only
        restore when the current hook is the wrapper we installed, matching the
        identity-guarded pattern used for the console stream restore.
        (IPD 20260705 EC-15.)
        """
        installed = getattr(self, "_installed_excepthook", None)
        previous = getattr(self, "_previous_excepthook", None)
        prev_owner_ref = getattr(self, "_prev_excepthook_owner_ref", None)
        keep_installed = False
        if installed is not None:
            owner_slot = getattr(installed, "_pubrun_owner_slot", None)
            if isinstance(owner_slot, list) and owner_slot:
                cur_ref = owner_slot[0]
                cur_owner = cur_ref() if cur_ref is not None else None
                if cur_owner is self:
                    prev_owner = (
                        prev_owner_ref() if prev_owner_ref is not None else None
                    )
                    if prev_owner is not None and prev_owner._active:
                        owner_slot[0] = prev_owner_ref
                        keep_installed = True
                    else:
                        owner_slot[0] = None
                elif cur_owner is not None and cur_owner._active:
                    keep_installed = True
            if not keep_installed and previous is not None and sys.excepthook is installed:
                sys.excepthook = previous
        self._previous_excepthook = None
        self._installed_excepthook = None
        self._prev_excepthook_owner_ref = None

    # ------------------------------------------------------------------
    # sys.exit wrapper (captures explicit exit codes)
    # ------------------------------------------------------------------

    def _install_sys_exit(self) -> None:
        """Wrap ``sys.exit`` to record the requested exit code before delegating.

        CPython handles an uncaught ``SystemExit`` without calling
        ``sys.excepthook``, and ``sys.exc_info()`` is empty by the time atexit
        handlers run, so this wrapper is the only place the code is visible.
        Only calls on the main thread are recorded, because ``sys.exit()`` on a
        worker thread ends that thread, not the process.  A later call
        overwrites an earlier one.
        """
        prev_exit = sys.exit
        if (
            getattr(prev_exit, "_pubrun_shim_kind", None) == "sys_exit"
            and isinstance(getattr(prev_exit, "_pubrun_owner_slot", None), list)
        ):
            owner_slot = getattr(prev_exit, "_pubrun_owner_slot")
            prev_owner_ref = owner_slot[0]
            owner_slot[0] = weakref.ref(self)
            self._previous_sys_exit = getattr(prev_exit, "_pubrun_prev", None)
            self._installed_sys_exit = prev_exit
            self._prev_sys_exit_owner_ref = prev_owner_ref
            return

        self._previous_sys_exit = prev_exit
        self._installed_sys_exit = None
        self._prev_sys_exit_owner_ref = None
        owner_slot = [weakref.ref(self)]
        sys_exit_shim = _build_sys_exit_shim(prev_exit, owner_slot)
        sys.exit = sys_exit_shim
        self._installed_sys_exit = sys_exit_shim

    def _restore_sys_exit(self) -> None:
        """Clear weakref slot and restore the previous ``sys.exit`` if still ours."""
        installed = getattr(self, "_installed_sys_exit", None)
        previous = getattr(self, "_previous_sys_exit", None)
        prev_owner_ref = getattr(self, "_prev_sys_exit_owner_ref", None)
        keep_installed = False
        if installed is not None:
            owner_slot = getattr(installed, "_pubrun_owner_slot", None)
            if isinstance(owner_slot, list) and owner_slot:
                cur_ref = owner_slot[0]
                cur_owner = cur_ref() if cur_ref is not None else None
                if cur_owner is self:
                    prev_owner = (
                        prev_owner_ref() if prev_owner_ref is not None else None
                    )
                    if prev_owner is not None and prev_owner._active:
                        owner_slot[0] = prev_owner_ref
                        keep_installed = True
                    else:
                        owner_slot[0] = None
                elif cur_owner is not None and cur_owner._active:
                    keep_installed = True
            if (
                not keep_installed
                and previous is not None
                and sys.exit is installed
            ):
                sys.exit = previous
        self._previous_sys_exit = None
        self._installed_sys_exit = None
        self._prev_sys_exit_owner_ref = None

    # ------------------------------------------------------------------
    # builtins.exit / builtins.quit wrappers (site.Quitter raises directly)
    # ------------------------------------------------------------------

    def _install_builtin_exits(self) -> None:
        """Wrap ``builtins.exit`` and ``builtins.quit`` when defined.

        ``site.Quitter.__call__`` raises ``SystemExit`` directly without going
        through ``sys.exit``, so wrapping both builtins captures ``exit(N)``
        and ``quit(N)`` with the same owner-slot lifecycle as ``sys.exit``.
        Skipped when a name is absent (for example under ``python -S``).
        """
        import builtins

        for attr_name, kind in (("exit", "builtin_exit"), ("quit", "builtin_quit")):
            if not hasattr(builtins, attr_name):
                continue
            prev = getattr(builtins, attr_name)
            if not callable(prev):
                continue
            if (
                getattr(prev, "_pubrun_shim_kind", None) == kind
                and isinstance(getattr(prev, "_pubrun_owner_slot", None), list)
            ):
                owner_slot = getattr(prev, "_pubrun_owner_slot")
                prev_owner_ref = owner_slot[0]
                owner_slot[0] = weakref.ref(self)
                self._previous_builtin_exits[attr_name] = getattr(
                    prev, "_pubrun_prev", None
                )
                self._installed_builtin_exits[attr_name] = prev
                self._prev_builtin_exit_owner_refs[attr_name] = prev_owner_ref
                continue

            self._previous_builtin_exits[attr_name] = prev
            self._installed_builtin_exits.pop(attr_name, None)
            self._prev_builtin_exit_owner_refs.pop(attr_name, None)
            owner_slot = [weakref.ref(self)]
            shim = _build_builtin_exit_shim(prev, owner_slot, kind)
            setattr(builtins, attr_name, shim)
            self._installed_builtin_exits[attr_name] = shim

    def _restore_builtin_exits(self) -> None:
        """Clear weakref slots and restore ``builtins.exit``/``quit`` if still ours."""
        import builtins

        for attr_name, installed in list(self._installed_builtin_exits.items()):
            previous = self._previous_builtin_exits.get(attr_name)
            prev_owner_ref = self._prev_builtin_exit_owner_refs.get(attr_name)
            keep_installed = False
            owner_slot = getattr(installed, "_pubrun_owner_slot", None)
            if isinstance(owner_slot, list) and owner_slot:
                cur_ref = owner_slot[0]
                cur_owner = cur_ref() if cur_ref is not None else None
                if cur_owner is self:
                    prev_owner = (
                        prev_owner_ref() if prev_owner_ref is not None else None
                    )
                    if prev_owner is not None and prev_owner._active:
                        owner_slot[0] = prev_owner_ref
                        keep_installed = True
                    else:
                        owner_slot[0] = None
                elif cur_owner is not None and cur_owner._active:
                    keep_installed = True
            if (
                not keep_installed
                and previous is not None
                and getattr(builtins, attr_name, None) is installed
            ):
                setattr(builtins, attr_name, previous)
        self._previous_builtin_exits.clear()
        self._installed_builtin_exits.clear()
        self._prev_builtin_exit_owner_refs.clear()

    # ------------------------------------------------------------------
    # Main-module frame tracking and Python 3.12+ sys.monitoring CALL hook
    # ------------------------------------------------------------------

    def _install_main_frame_monitoring(self) -> None:
        """Locate the ``__main__`` module frame and monitor ``SystemExit`` on 3.12+."""
        self._main_frame = None
        self._has_system_exit_arg = False
        self._last_system_exit_arg = None
        self._main_frame = _find_main_module_frame()
        if self._main_frame is None:
            return
        if sys.version_info >= (3, 12):
            mon = sys.monitoring
            reserved = {
                getattr(mon, attr, None)
                for attr in (
                    "DEBUGGER_ID",
                    "COVERAGE_ID",
                    "PROFILER_ID",
                    "OPTIMIZER_ID",
                )
            }
            claimed_id: Optional[int] = None
            for candidate in range(6):
                if candidate in reserved:
                    continue
                try:
                    if mon.get_tool(candidate) is not None:
                        continue
                    mon.use_tool_id(candidate, "pubrun")
                    claimed_id = candidate
                    break
                except ValueError:
                    continue
            if claimed_id is not None:
                code_obj = self._main_frame.f_code
                self._mon_tool_id = claimed_id
                self._mon_code_obj = code_obj
                callback = _build_monitoring_call_callback(
                    weakref.ref(self),
                    mon.MISSING,
                    mon.DISABLE,
                )
                try:
                    mon.register_callback(claimed_id, mon.events.CALL, callback)
                    mon.set_local_events(claimed_id, code_obj, mon.events.CALL)
                except Exception:
                    self._release_monitoring_tool()

    def _release_monitoring_tool(self) -> None:
        """Clear local CALL events, unregister callback, and free claimed tool id."""
        tid = self._mon_tool_id
        code_obj = self._mon_code_obj
        self._mon_tool_id = None
        self._mon_code_obj = None
        if tid is not None and sys.version_info >= (3, 12):
            mon = sys.monitoring
            if code_obj is not None:
                try:
                    mon.set_local_events(tid, code_obj, 0)
                except Exception:
                    pass
            try:
                mon.register_callback(tid, mon.events.CALL, None)
            except Exception:
                pass
            try:
                mon.free_tool_id(tid)
            except Exception:
                pass

    def _cleanup_main_frame_monitoring(self) -> None:
        """Release monitoring resources and drop references to the main frame and exit arg."""
        self._release_monitoring_tool()
        self._main_frame = None
        self._has_system_exit_arg = False
        self._last_system_exit_arg = None

    def main_frame_exit_evidence(self) -> Tuple[str, Optional[int]]:
        """Inspect the saved ``__main__`` frame's stop instruction at implicit finalization.

        Returns ``("returned", None)`` when the main module finished on a return
        opcode (``RETURN_VALUE`` or ``RETURN_CONST``), ``("raised", code)`` when
        it stopped on ``RAISE_VARARGS`` and a ``SystemExit(...)`` call was
        recorded in the main module (Python 3.12+), and ``("unknown", None)``
        otherwise.
        """
        frame = self._main_frame
        if frame is None:
            return ("unknown", None)
        try:
            import dis

            lasti = frame.f_lasti
            opname: Optional[str] = None
            for instr in dis.get_instructions(frame.f_code):
                if instr.offset == lasti:
                    opname = instr.opname
                    break
        except Exception:
            return ("unknown", None)

        if opname in ("RETURN_VALUE", "RETURN_CONST"):
            return ("returned", None)
        if opname == "RAISE_VARARGS" and self._has_system_exit_arg:
            try:
                code, _ = _exit_details(
                    SystemExit(self._last_system_exit_arg), self._config
                )
                return ("raised", code)
            except Exception:
                return ("unknown", None)
        return ("unknown", None)


# --------------------------------------------------------------------------
# Weakref-backed shim builders (never close over SignalExitCapture or config)
# --------------------------------------------------------------------------

def _build_signal_shim(
    signum: int,
    previous_handler: Any,
    owner_slot: List[Optional[Any]],
) -> Callable:
    """Build a lock-free signal shim that holds only a weakref slot to its owner."""

    def _handler(sig: int, frame: Any) -> Any:
        owner_ref = owner_slot[0]
        owner = owner_ref() if owner_ref is not None else None
        if owner is None or not owner._active:
            # Passive passthrough after uninstall: no recording, no
            # _finalize_active_run(), and never reinstall _handler on SIG_DFL.
            if previous_handler is signal.SIG_DFL:
                if sig in _LETHAL_SIGNALS and in_signal_finalization():
                    return
                signal.signal(sig, signal.SIG_DFL)
                signal.raise_signal(sig)
            elif previous_handler is signal.SIG_IGN:
                pass
            elif callable(previous_handler):
                previous_handler(sig, frame)
            return

        # Record the signal (capped at MAX_SIGNALS_RECORDED per run).
        # Lock-free: list.append is atomic under the GIL, and taking
        # owner._lock here could deadlock if the interrupted main-thread code
        # already holds it.
        sig_name = _signal_name(sig)
        if len(owner._signals_received) < MAX_SIGNALS_RECORDED:
            owner._signals_received.append({
                "signal": sig,
                "signal_name": sig_name,
                "timestamp_utc": time.time(),
            })
        else:
            owner._signals_truncated += 1

        # Chain to the previous handler.
        # The previous handler can be:
        #   - signal.SIG_DFL (0) -- default behavior
        #   - signal.SIG_IGN (1) -- ignore
        #   - A callable (user handler or Python's default KeyboardInterrupt raiser)
        if previous_handler is signal.SIG_DFL:
            # For lethal signals, finalize the run before re-delivering,
            # because SIG_DFL will kill the process without running atexit
            # handlers. A second lethal signal arriving during finalization
            # returns immediately so the outer handler finishes writing
            # manifest.json and re-delivers its own signal.
            if sig in _LETHAL_SIGNALS:
                if in_signal_finalization():
                    return
                if owner._terminating_signal is None:
                    owner._terminating_signal = sig_name
                if sig_name != "SIGPIPE" and owner._fatal_signal is None:
                    owner._fatal_signal = sig_name
                _finalize_active_run()

            # Re-raise with default behavior: temporarily reset to SIG_DFL,
            # re-send the signal to ourselves. Drop local strong ref first so
            # any raised KeyboardInterrupt traceback cannot pin the capture.
            owner = None
            signal.signal(sig, signal.SIG_DFL)
            signal.raise_signal(sig)
            # If we survive (e.g., SIGINT raised KeyboardInterrupt which was
            # caught by user code), re-install our shim only while active.
            cur_ref = owner_slot[0]
            cur_owner = cur_ref() if cur_ref is not None else None
            if cur_owner is not None and cur_owner._active:
                signal.signal(sig, _handler)
        elif previous_handler is signal.SIG_IGN:
            # The previous disposition was to ignore.  Respect that.
            pass
        elif callable(previous_handler):
            # A real callable (user's handler or Python's default).
            owner = None
            previous_handler(sig, frame)
        # If previous_handler is None (shouldn't happen), do nothing extra.

    setattr(_handler, "_pubrun_shim_kind", "signal")
    setattr(_handler, "_pubrun_signum", signum)
    setattr(_handler, "_pubrun_owner_slot", owner_slot)
    setattr(_handler, "_pubrun_prev", previous_handler)
    return _handler


def _build_excepthook_shim(
    prev_hook: Optional[Callable],
    owner_slot: List[Optional[Any]],
) -> Callable:
    """Build a sys.excepthook shim that holds only a weakref slot to its owner."""

    def _excepthook(exc_type: type, exc_value: BaseException, exc_tb: Any) -> None:
        owner_ref = owner_slot[0]
        owner = owner_ref() if owner_ref is not None else None
        if owner is None or not owner._active:
            if prev_hook is not None:
                prev_hook(exc_type, exc_value, exc_tb)
            return

        from pubrun.capture.redaction import format_safe_error_detail

        # Record exit information. An unhandled exception is the definitive
        # end of the process, so it overwrites any earlier recorded value.
        if exc_type is SystemExit and isinstance(exc_value, SystemExit):
            code, exit_exc_str = _exit_details(exc_value, owner._config)
            owner._set_exit(code, exit_exc_str, "SystemExit")
        else:
            # Unhandled exception -- process will exit with code 1
            exit_exc_str = format_safe_error_detail(exc_value, owner._config)
            type_name = getattr(exc_type, "__name__", None) or type(exc_value).__name__
            owner._set_exit(1, exit_exc_str, type_name)

        # Drop local strong ref before chaining so tracebacks cannot pin owner.
        owner = None

        # Chain to previous excepthook (which prints the traceback, etc.)
        if prev_hook is not None:
            prev_hook(exc_type, exc_value, exc_tb)

        # Flush stdout and stderr to ensure log files receive the traceback
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        except Exception:
            pass

    setattr(_excepthook, "_pubrun_shim_kind", "excepthook")
    setattr(_excepthook, "_pubrun_owner_slot", owner_slot)
    setattr(_excepthook, "_pubrun_prev", prev_hook)
    return _excepthook


def _build_sys_exit_shim(
    prev_exit: Callable,
    owner_slot: List[Optional[Any]],
) -> Callable:
    """Build a sys.exit shim that holds only a weakref slot to its owner."""

    def _sys_exit(*args: Any) -> Any:
        if len(args) > 1:
            return prev_exit(*args)
        owner_ref = owner_slot[0]
        owner = owner_ref() if owner_ref is not None else None
        if (
            owner is not None
            and owner._active
            and threading.current_thread() is threading.main_thread()
        ):
            try:
                status = args[0] if args else None
                code, exit_exc_str = _exit_details(SystemExit(status), owner._config)
                owner._set_exit(code, exit_exc_str, "SystemExit", from_sys_exit=True)
            except Exception:
                pass  # Recording must never change how the process exits.
        owner = None
        return prev_exit(*args)

    setattr(_sys_exit, "_pubrun_shim_kind", "sys_exit")
    setattr(_sys_exit, "_pubrun_owner_slot", owner_slot)
    setattr(_sys_exit, "_pubrun_prev", prev_exit)
    return _sys_exit


class _BuiltinExitShim:
    """Callable shim for ``builtins.exit`` and ``builtins.quit``.

    Implemented as a class so ``repr(exit)`` and ``str(exit)`` forward to the
    underlying ``site.Quitter`` object (Python looks up special methods on the
    type rather than the instance dictionary).
    """

    def __init__(
        self,
        prev: Callable,
        owner_slot: List[Optional[Any]],
        kind: str,
    ) -> None:
        self._pubrun_shim_kind = kind
        self._pubrun_owner_slot = owner_slot
        self._pubrun_prev = prev

    def __call__(self, *args: Any, **kwargs: Any) -> Any:
        valid = False
        status: Any = None
        if not kwargs and len(args) <= 1:
            valid = True
            status = args[0] if args else None
        elif not args and len(kwargs) == 1 and "code" in kwargs:
            valid = True
            status = kwargs["code"]

        if valid:
            owner_ref = self._pubrun_owner_slot[0]
            owner = owner_ref() if owner_ref is not None else None
            if (
                owner is not None
                and owner._active
                and threading.current_thread() is threading.main_thread()
            ):
                try:
                    code, exit_exc_str = _exit_details(
                        SystemExit(status), owner._config
                    )
                    owner._set_exit(
                        code, exit_exc_str, "SystemExit", from_sys_exit=True
                    )
                except Exception:
                    pass  # Recording must never change how the process exits.
            owner = None
        return self._pubrun_prev(*args, **kwargs)

    def __repr__(self) -> str:
        return repr(self._pubrun_prev)

    def __str__(self) -> str:
        return str(self._pubrun_prev)


def _build_builtin_exit_shim(
    prev: Callable,
    owner_slot: List[Optional[Any]],
    kind: str,
) -> Callable:
    """Build a ``builtins.exit``/``quit`` shim holding only a weakref slot."""
    return _BuiltinExitShim(prev, owner_slot, kind)


def _find_main_module_frame() -> Optional[Any]:
    """Return the active ``__main__`` top-level module frame on the main thread, or ``None``."""
    if threading.current_thread() is not threading.main_thread():
        return None
    main_mod = sys.modules.get("__main__")
    if main_mod is None:
        return None
    main_globals = getattr(main_mod, "__dict__", None)
    if main_globals is None:
        return None
    try:
        frame: Optional[Any] = sys._getframe(1)
    except (AttributeError, ValueError):
        return None
    while frame is not None:
        if frame.f_globals is main_globals and frame.f_code.co_name == "<module>":
            return frame
        frame = frame.f_back
    return None


def _build_monitoring_call_callback(
    owner_ref: Any,
    missing_sentinel: Any,
    disable_sentinel: Any,
) -> Callable:
    """Build a ``sys.monitoring`` ``CALL`` callback holding only a weakref to its owner."""

    def _on_call(
        code: Any,
        instruction_offset: int,
        callable_obj: Any,
        arg0: Any,
    ) -> Any:
        try:
            owner = owner_ref()
            if owner is None or not owner._active:
                return disable_sentinel
            if threading.current_thread() is not threading.main_thread():
                return None
            if isinstance(callable_obj, type) and issubclass(callable_obj, SystemExit):
                owner._last_system_exit_arg = (
                    None if arg0 is missing_sentinel else arg0
                )
                owner._has_system_exit_arg = True
                return None
            return disable_sentinel
        except Exception:
            return None

    return _on_call


# --------------------------------------------------------------------------
# Utility
# --------------------------------------------------------------------------

def _exit_details(exc: SystemExit, config: Optional[Dict[str, Any]]) -> Tuple[int, str]:
    """Map a ``SystemExit`` to the process exit code and a safe description.

    ``None`` exits 0, an integer (including ``bool``) exits with that value,
    and any other object is printed by CPython and exits 1; its text is
    redacted because it may carry arbitrary user data.
    """
    code = exc.code
    if code is None:
        return 0, "SystemExit(None)"
    if isinstance(code, int):
        return int(code), f"SystemExit({int(code)!r})"
    from pubrun.capture.redaction import format_safe_error_detail
    return 1, format_safe_error_detail(exc, config)


def _signal_name(signum: int) -> str:
    """Resolve a signal number to its symbolic name (e.g. 2 -> 'SIGINT')."""
    try:
        return signal.Signals(signum).name
    except (ValueError, AttributeError):
        return f"SIG{signum}"
