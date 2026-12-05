import copy
import inspect
import json
import logging
import os
import platform
import re
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, TYPE_CHECKING

if TYPE_CHECKING:
    from pubrun.writer import ArtifactWriter
    from pubrun.events import EventStream
    from pubrun.capture.console import ConsoleInterceptor
    from pubrun.capture.resources import ResourceWatcher
    from pubrun.capture.signals import SignalExitCapture


_DEP_UNSET = object()

# Deferred capture, writer, config, and event dependencies. Kept out of top-level
# imports so importing pubrun.tracker (or running with disabled capture sections)
# only loads the engines actually exercised, while PEP 562 __getattr__ preserves
# monkeypatch.setattr(tracker_mod, ...) seams.
_LAZY_DEPS: Dict[str, Tuple[str, str]] = {
    "resolve_config": ("pubrun.config", "resolve_config"),
    "ArtifactWriter": ("pubrun.writer", "ArtifactWriter"),
    "EventStream": ("pubrun.events", "EventStream"),
    "get_invocation": ("pubrun.capture.invocation", "get_invocation"),
    "SubprocessSpy": ("pubrun.capture.subprocesses", "SubprocessSpy"),
    "ConsoleInterceptor": ("pubrun.capture.console", "ConsoleInterceptor"),
    "get_hardware": ("pubrun.capture.hardware", "get_hardware"),
    "ResourceWatcher": ("pubrun.capture.resources", "ResourceWatcher"),
    "get_process_info": ("pubrun.capture.process", "get_process_info"),
    "get_python_runtime": ("pubrun.capture.python_runtime", "get_python_runtime"),
    "get_packages": ("pubrun.capture.packages", "get_packages"),
    "merge_package_snapshots": ("pubrun.capture.packages", "merge_package_snapshots"),
    "get_environment": ("pubrun.capture.environment", "get_environment"),
    "get_git": ("pubrun.capture.git", "get_git"),
    "get_host": ("pubrun.capture.host", "get_host"),
    "get_scheduler_info": ("pubrun.capture.scheduler", "get_scheduler_info"),
    "SignalExitCapture": ("pubrun.capture.signals", "SignalExitCapture"),
    "finalization_lock": ("pubrun.capture.signals", "finalization_lock"),
}


def _get_dep(name: str) -> Any:
    """Resolve a deferred dependency lazily, honoring module-level monkeypatches."""
    existing = globals().get(name, _DEP_UNSET)
    if existing is not _DEP_UNSET:
        return existing
    spec = _LAZY_DEPS.get(name)
    if spec is None:
        raise KeyError(name)
    module_name, attr_name = spec
    mod = sys.modules.get(module_name)
    if mod is not None:
        attr = getattr(mod, attr_name, _DEP_UNSET)
        if attr is not _DEP_UNSET:
            return attr
    import importlib
    mod = importlib.import_module(module_name)
    return getattr(mod, attr_name)


def __getattr__(name: str) -> Any:
    """PEP 562 lazy attribute lookup preserving monkeypatch seams on deferred deps."""
    if name in _LAZY_DEPS:
        return _get_dep(name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def _call_get_packages(
    config: Dict[str, Any],
    *,
    stage: str,
    include_transitive: bool = True,
) -> Dict[str, Any]:
    """Invoke ``get_packages`` while tolerating test mocks with narrower signatures."""
    fn = globals().get("get_packages", _DEP_UNSET)
    if fn is _DEP_UNSET:
        from pubrun.config import _section
        pkg_cfg = _section(_section(config, "capture"), "packages")
        if pkg_cfg.get("mode", "imported-only") == "off":
            return {"capture_state": {"status": "suppressed"}}
        fn = _get_dep("get_packages")
        real_get_packages: Any = fn
    else:
        pkg_mod = sys.modules.get("pubrun.capture.packages")
        real_get_packages = getattr(pkg_mod, "get_packages", None) if pkg_mod is not None else None

    if fn is real_get_packages:
        if include_transitive:
            return fn(config, stage=stage)
        return fn(config, stage=stage, include_transitive=False)
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        try:
            if include_transitive:
                return fn(config, stage=stage)
            return fn(config, stage=stage, include_transitive=False)
        except TypeError:
            try:
                return fn(config, stage=stage)
            except TypeError:
                return fn(config)
    has_var_kw = any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values())
    call_kwargs: Dict[str, Any] = {}
    if has_var_kw or "stage" in params:
        call_kwargs["stage"] = stage
    if not include_transitive and (has_var_kw or "include_transitive" in params):
        call_kwargs["include_transitive"] = False
    return fn(config, **call_kwargs)


# Maximum number of structured capture-error records retained per Run manifest.
MAX_CAPTURE_ERRORS = 50

# Cap concurrent background hardware-capture threads across overlapping Run instances.
_HARDWARE_SEMAPHORE = threading.BoundedSemaphore(4)

# Define a singleton instance to manage global tracking state
_active_run: Optional["Run"] = None


def get_current_run() -> Optional["Run"]:
    """Return the globally active Run instance, or None."""
    return _active_run


def _close_inherited_fd_without_flush(f: Any, closed_fds: set) -> None:
    """Close an inherited file wrapper's OS descriptor without flushing parent buffers.

    Calls ``os.close(fd)`` first so buffered parent bytes cannot flush into the
    parent's file, then immediately calls ``f.close()`` while ``fd`` cannot yet
    have been reused by child code so ``f.closed`` becomes ``True`` and later
    garbage collection cannot flush into or close a reused descriptor.
    """
    if f is None or getattr(f, "closed", False):
        return
    try:
        fd = f.fileno()
    except Exception:
        return
    if not isinstance(fd, int) or isinstance(fd, bool) or fd <= 2:
        return
    if fd not in closed_fds:
        closed_fds.add(fd)
        try:
            os.close(fd)
        except OSError:
            pass
    try:
        f.close()
    except Exception:
        pass


def _after_fork_in_child() -> None:
    """Disarm inherited parent Run state in a POSIX forked child process.

    Prevents a forked child from deleting the live parent's ``.pubrun.lock``,
    overwriting its ``manifest.json``, deadlocking on inherited locks, leaving
    ``SubprocessSpy`` armed, or flushing inherited buffers into the parent's
    open log/event file descriptors.
    """
    global _active_run, _HARDWARE_SEMAPHORE
    run = _active_run
    _active_run = None

    # Reset module-level locks and signal finalization latches unconditionally,
    # even if _active_run was not yet published when fork() ran.
    _HARDWARE_SEMAPHORE = threading.BoundedSemaphore(4)
    try:
        core_mod: Any = sys.modules.get("pubrun.core")
        if core_mod is not None:
            core_mod._run_lock = threading.RLock()
            core_mod._start_lock = threading.Lock()
            core_mod._profilers_lock = threading.Lock()
            core_mod._print_handle_init_lock = threading.Lock()
            core_mod._manual_subproc_lock = threading.Lock()
            core_mod._profile_filename_lock = threading.Lock()
            phase_cls = getattr(core_mod, "phase", None)
            if phase_cls is not None:
                phase_cls._yappi_lock = threading.Lock()
    except Exception:
        pass

    try:
        sig_mod: Any = sys.modules.get("pubrun.capture.signals")
        if sig_mod is not None:
            sig_mod._finalizing_active_run = False
            timed_out = getattr(sig_mod, "_timed_out_locks", None)
            if timed_out is not None:
                timed_out.clear()
    except Exception:
        pass

    try:
        pkg_mod: Any = sys.modules.get("pubrun.capture.packages")
        if pkg_mod is not None:
            old_index = getattr(pkg_mod, "_CACHED_INDEX", None)
            if old_index is not None:
                old_index._files_lock = threading.Lock()
            pkg_mod._CACHED_INDEX = None
            pkg_mod._CACHED_FINGERPRINT = None
            pkg_mod._CACHED_PROVIDER = None
            pkg_mod._CACHE_LOCK = threading.Lock()
    except Exception:
        pass

    try:
        fs_mod: Any = sys.modules.get("pubrun.capture.filesystem")
        if fs_mod is not None:
            max_probes = getattr(fs_mod, "_MAX_LIVE_PROBES", 8)
            fs_mod._live_probe_sem = threading.BoundedSemaphore(max_probes)
    except Exception:
        pass

    try:
        reconcile_base_mod: Any = sys.modules.get("pubrun.reconcile.base")
        if reconcile_base_mod is not None:
            reconcile_base_mod._DEFAULT_REGISTRY_LOCK = threading.RLock()
            default_registry = getattr(reconcile_base_mod, "_DEFAULT_REGISTRY", None)
            if default_registry is not None:
                default_registry._lock = threading.RLock()
    except Exception:
        pass

    try:
        boot_mod: Any = sys.modules.get("pubrun._bootstrap")
        if boot_mod is not None:
            boot_mod._lock = threading.Lock()
    except Exception:
        pass

    try:
        init_mod: Any = sys.modules.get("pubrun")
        if init_mod is not None:
            init_mod._version_lock = threading.Lock()
            init_mod._commit_lock = threading.Lock()
            init_mod._core_export_lock = threading.RLock()
    except Exception:
        pass

    try:
        writer_mod: Any = sys.modules.get("pubrun.writer")
        if writer_mod is not None:
            writer_mod._durability_warn_lock = threading.Lock()
    except Exception:
        pass

    try:
        fio_mod: Any = sys.modules.get("pubrun.capture.file_io")
        if fio_mod is not None:
            fio_mod._warn_lock = threading.Lock()
            fio_mod._fallback_data_files_lock = threading.Lock()
    except Exception:
        pass

    try:
        spy_cls = globals().get("SubprocessSpy")
        if spy_cls is None:
            subproc_mod: Any = sys.modules.get("pubrun.capture.subprocesses")
            if subproc_mod is not None:
                spy_cls = getattr(subproc_mod, "SubprocessSpy", None)
        if spy_cls is not None:
            spy_cls._disarm_in_child()
    except Exception:
        pass

    if run is None:
        return

    closed_fds: set = set()
    try:
        run._finalization_started = True
        run._finalization_thread_id = None
        run._finalized = True
        done_evt = threading.Event()
        done_evt.set()
        run._finalization_done = done_evt
        run.is_active = False
        run._hardware_write_closed = True
        run._spying_subprocesses = False
        run._errors_lock = threading.Lock()
        run._data_files_lock = threading.Lock()
        run._user_records_lock = threading.Lock()
        run._print_log_lock = threading.Lock()
    except Exception:
        pass

    try:
        watcher = getattr(run, "resource_watcher", None)
        if watcher is not None:
            watcher._stop_event = threading.Event()
            watcher._stop_event.set()
            watcher._lock = threading.Lock()
            run.resource_watcher = None
    except Exception:
        pass

    try:
        hw_done = threading.Event()
        hw_done.set()
        run._hardware_future_done = hw_done
        run._hardware_thread = None
    except Exception:
        pass

    try:
        budget = getattr(run, "_file_io_budget", None)
        if budget is not None:
            budget._lock = threading.Lock()
    except Exception:
        pass

    try:
        print_fh = getattr(run, "_print_log_file", None)
        _close_inherited_fd_without_flush(print_fh, closed_fds)
        run._print_log_file = None
        run._print_log_path = None
    except Exception:
        pass

    try:
        writer = getattr(run, "writer", None)
        if writer is not None:
            writer._write_lock = threading.RLock()
            writer._artifacts_written = True
            if hasattr(writer, "unregister_atexit"):
                writer.unregister_atexit()
    except Exception:
        pass

    try:
        sig = getattr(run, "signal_capture", None)
        if sig is not None:
            sig._active = False
            sig._lock = threading.RLock()
            sig.uninstall()
    except Exception:
        pass

    try:
        ev = getattr(run, "event_stream", None)
        if ev is not None:
            _close_inherited_fd_without_flush(getattr(ev, "_file", None), closed_fds)
            ev._file = None
            ev._buffer = []
            ev._lock = threading.Lock()
    except Exception:
        pass

    try:
        interceptor = getattr(run, "console_interceptor", None)
        if interceptor is not None:
            if getattr(interceptor, "_faulthandler_owned", False):
                try:
                    import faulthandler
                    faulthandler.disable()
                except Exception:
                    pass
                interceptor._faulthandler_owned = False
            stdout_tee = getattr(interceptor, "stdout_tee", None)
            if stdout_tee is not None:
                if sys.stdout is stdout_tee:
                    sys.stdout = interceptor.original_stdout
                _close_inherited_fd_without_flush(
                    getattr(stdout_tee, "log_file", None), closed_fds
                )
                stdout_tee.log_file = None
                stdout_tee._lock = threading.RLock()
            stderr_tee = getattr(interceptor, "stderr_tee", None)
            if stderr_tee is not None:
                if sys.stderr is stderr_tee:
                    sys.stderr = interceptor.original_stderr
                _close_inherited_fd_without_flush(
                    getattr(stderr_tee, "log_file", None), closed_fds
                )
                stderr_tee.log_file = None
                stderr_tee._lock = threading.RLock()
            _close_inherited_fd_without_flush(
                getattr(interceptor, "stdout_log", None), closed_fds
            )
            _close_inherited_fd_without_flush(
                getattr(interceptor, "stderr_log", None), closed_fds
            )
            interceptor.stdout_log = None
            interceptor.stderr_log = None
            interceptor._started = False
    except Exception:
        pass


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_after_fork_in_child)


def _is_safe_cgroup_rel_path(raw_path: str) -> bool:
    """Validate a raw cgroup path from ``/proc/self/cgroup`` before joining."""
    if not isinstance(raw_path, str):
        return False
    if "\x00" in raw_path or "\\" in raw_path:
        return False
    return ".." not in raw_path.split("/")


def _resolve_confined_cgroup_dir(root: Path, raw_path: str) -> Optional[Path]:
    """Resolve ``raw_path`` inside ``root`` and verify confinement (Python 3.8+)."""
    if not _is_safe_cgroup_rel_path(raw_path):
        return None
    rel = raw_path.lstrip("/")
    try:
        resolved_root = root.resolve()
        resolved_target = (resolved_root / rel).resolve() if rel else resolved_root
        if os.path.commonpath([str(resolved_root), str(resolved_target)]) != str(resolved_root):
            return None
        if not resolved_target.is_dir():
            return None
        return resolved_target
    except (OSError, ValueError):
        return None


def _find_cgroup_mount_from_mountinfo(proc_root: Path, cgroup_version: int) -> Optional[Path]:
    """Locate a cgroup v2 or v1 memory mount point from ``<proc_root>/self/mountinfo``."""
    mountinfo_path = proc_root / "self" / "mountinfo"
    try:
        if mountinfo_path.is_symlink() or not mountinfo_path.is_file():
            return None
        text = mountinfo_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return None

    for line in text.splitlines():
        if " - " not in line:
            continue
        pre, post = line.split(" - ", 1)
        pre_fields = pre.split()
        post_fields = post.split()
        if len(pre_fields) < 5 or len(post_fields) < 3:
            continue
        mount_point = pre_fields[4].replace("\\040", " ")
        fs_type = post_fields[0]
        super_opts = post_fields[2].split(",")
        if cgroup_version == 2 and fs_type == "cgroup2":
            return Path(mount_point)
        if cgroup_version == 1 and fs_type == "cgroup" and "memory" in super_opts:
            return Path(mount_point)
    return None


def _parse_cgroup_counter_file(counter_path: Path, keys: Tuple[str, ...]) -> Optional[Dict[str, int]]:
    """Read non-negative integer counters by exact key match from a regular cgroup file."""
    try:
        if counter_path.is_symlink() or not counter_path.is_file():
            return None
        text = counter_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return None

    parsed: Dict[str, int] = {}
    key_set = set(keys)
    for line in text.splitlines():
        parts = line.split()
        if len(parts) < 2:
            continue
        key, raw_val = parts[0], parts[1]
        if key in key_set:
            try:
                val = int(raw_val)
                if val >= 0:
                    parsed[key] = val
            except ValueError:
                pass
    return parsed


def _read_linux_lock_identity(
    proc_root: Path = Path("/proc"),
    cgroup_v2_root: Path = Path("/sys/fs/cgroup"),
    cgroup_v1_memory_root: Path = Path("/sys/fs/cgroup/memory"),
    *,
    platform_name: Optional[str] = None,
) -> Dict[str, Any]:
    """Capture Linux ``boot_id`` and cgroup OOM baseline counters with zero subprocesses.

    Returns ``{}`` on non-Linux platforms and never raises on unavailable or
    restricted ``/proc`` or ``/sys/fs/cgroup`` paths. Recorded in ``.pubrun.lock``
    only (never written to ``manifest.json``).
    """
    if (platform_name or sys.platform) != "linux":
        return {}

    identity: Dict[str, Any] = {}

    try:
        boot_id_path = proc_root / "sys" / "kernel" / "random" / "boot_id"
        if not boot_id_path.is_symlink() and boot_id_path.is_file():
            boot_id = boot_id_path.read_text(encoding="utf-8", errors="replace").strip()
            if boot_id:
                identity["boot_id"] = boot_id
    except Exception:
        pass

    v2_raw_path: Optional[str] = None
    v1_mem_raw_path: Optional[str] = None
    try:
        cgroup_file = proc_root / "self" / "cgroup"
        if not cgroup_file.is_symlink() and cgroup_file.is_file():
            for raw_line in cgroup_file.read_text(encoding="utf-8", errors="replace").splitlines():
                parts = raw_line.split(":", 2)
                if len(parts) != 3:
                    continue
                hier_id, controllers, cg_path = parts
                if hier_id == "0" and controllers == "":
                    if _is_safe_cgroup_rel_path(cg_path):
                        v2_raw_path = cg_path
                elif "memory" in controllers.split(","):
                    if _is_safe_cgroup_rel_path(cg_path):
                        v1_mem_raw_path = cg_path
    except Exception:
        pass

    v2_found_counters = False
    if v2_raw_path is not None:
        for attempt_idx in (0, 1):
            if attempt_idx == 0:
                candidate_root = cgroup_v2_root
            else:
                mount_root = _find_cgroup_mount_from_mountinfo(proc_root, 2)
                if mount_root is None or mount_root == cgroup_v2_root:
                    break
                candidate_root = mount_root
            cg_dir = _resolve_confined_cgroup_dir(candidate_root, v2_raw_path)
            if cg_dir is None:
                continue
            counters = _parse_cgroup_counter_file(
                cg_dir / "memory.events", ("oom_kill", "oom_group_kill")
            )
            if counters is not None:
                identity["cgroup_version"] = 2
                identity["cgroup_path"] = v2_raw_path
                if "oom_kill" in counters:
                    identity["cgroup_oom_kill_start"] = counters["oom_kill"]
                if "oom_group_kill" in counters:
                    identity["cgroup_oom_group_kill_start"] = counters["oom_group_kill"]
                v2_found_counters = True
                break

    v1_found_counters = False
    if not v2_found_counters and v1_mem_raw_path is not None:
        for attempt_idx in (0, 1):
            if attempt_idx == 0:
                candidate_root = cgroup_v1_memory_root
            else:
                mount_root = _find_cgroup_mount_from_mountinfo(proc_root, 1)
                if mount_root is None or mount_root == cgroup_v1_memory_root:
                    break
                candidate_root = mount_root
            cg_dir = _resolve_confined_cgroup_dir(candidate_root, v1_mem_raw_path)
            if cg_dir is None:
                continue
            counters = _parse_cgroup_counter_file(
                cg_dir / "memory.oom_control", ("oom_kill",)
            )
            if counters is not None:
                identity["cgroup_version"] = 1
                identity["cgroup_path"] = v1_mem_raw_path
                if "oom_kill" in counters:
                    identity["cgroup_oom_kill_start"] = counters["oom_kill"]
                v1_found_counters = True
                break

    if not v2_found_counters and not v1_found_counters and v2_raw_path is not None:
        identity["cgroup_version"] = 2
        identity["cgroup_path"] = v2_raw_path

    return identity


# Top-level ``start()`` keyword shortcuts that belong under ``[core]``; mirrors
# the flattening in ``pubrun.config._resolve_layers``.
_CORE_SHORTCUTS = frozenset({"profile", "output_dir", "auto_start", "meta_ref", "group", "label"})

_LABEL_ANSI_RE = re.compile(r"\x1b(?:\[[0-9;?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\))")


def _sanitize_run_label(value: Any) -> Optional[str]:
    """Return a trimmed, control-character-free run label, or None when empty."""
    if not isinstance(value, str):
        return None
    cleaned = _LABEL_ANSI_RE.sub("", value)
    cleaned = "".join(" " if (ord(ch) < 32 or ord(ch) == 127) else ch for ch in cleaned)
    cleaned = " ".join(cleaned.split())
    return cleaned if cleaned else None


def _normalize_overrides(overrides: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Return a deep copy of API overrides with core shortcuts folded under ``core``.

    The caller's dict (and any nested dict inside it) is never mutated.
    """
    normalized = copy.deepcopy(dict(overrides or {}))
    flat_core = {k: normalized.pop(k) for k in list(normalized) if k in _CORE_SHORTCUTS}
    if flat_core:
        core = normalized.get("core")
        if not isinstance(core, dict):
            core = {}
        core.update(flat_core)
        normalized["core"] = core
    return normalized


# Outcome severity ranking for escalation-only recording in Run.stop() and
# Run._finalize_state(). "ghost" is sticky and handled separately.
_OUTCOME_RANK: Dict[str, int] = {
    "completed": 1,
    "interrupted": 2,
    "failed": 3,
}


class Run:
    """Active provenance tracking session that collects metadata and writes artifacts.

    Instances are normally created via ``pubrun.start()`` or auto-start on
    import and retrieved with ``pubrun.get_current_run()``.

    Attributes:
        run_dir (Path): Directory where run artifacts are written.
        run_id (str): 8-character hexadecimal identifier for this run.
        config (dict): Resolved configuration dictionary for this run.
        is_active (bool): Whether the run is currently collecting data.
        started_at_utc (float): POSIX start timestamp in UTC.

    Public methods:
        - ``stop(outcome="completed")``: Decrement the reference count, finalize
          capture engines, and write artifacts when the count reaches zero.
        - ``to_manifest_dict()``: Build and return the ``manifest.json``
          dictionary for this run.

    Example:
        >>> run = pubrun.get_current_run()
        >>> if run is not None:
        ...     print(run.run_id, run.run_dir)
        ...     run.stop()
    """
    def __init__(self, overrides: Optional[Dict[str, Any]] = None) -> None:
        """Initialize and register the active run.

        Args:
            overrides: Configuration overrides merged on top of resolved config.

        If the run directory cannot be created (e.g. read-only filesystem),
        enters Ghost Mode: all capture is suppressed and the host script
        continues unaffected.
        """
        global _active_run

        # Timing anchors and interval state.
        # UTC epoch floats (time.time()) establish absolute chronology, while
        # private monotonic counter readings (time.perf_counter()) measure
        # nonnegative intervals immune to wall-clock jumps. Monotonic anchors
        # remain in memory only and are never serialized to manifest.json.
        self.started_at_utc: float = time.time()
        self._start_mono: float = time.perf_counter()
        self.workload_started_at_utc: Optional[float] = None
        self._workload_start_mono: Optional[float] = None
        self.ended_at_utc: Optional[float] = None
        self._workload_end_mono: Optional[float] = None
        self.finalized_at_utc: Optional[float] = None
        self._finalize_end_mono: Optional[float] = None
        self._stop_anchor: Optional[Tuple[float, float]] = None
        self._hardware_wait_seconds: Optional[float] = None
        self._background_hardware_seconds: Optional[float] = None
        self.writer_overhead_seconds: Optional[float] = None
        self._manifest_timing_frozen: bool = False
        self._frozen_timing_dict: Optional[Dict[str, Any]] = None

        # Accumulated API overrides; start() on an already-active run merges into
        # these so earlier overrides survive a later re-resolve (BUG-10).
        self._api_overrides: Dict[str, Any] = {}
        try:
            self._api_overrides = _normalize_overrides(overrides)
        except Exception:
            self._api_overrides = {}
        try:
            self.config = _get_dep("resolve_config")(self._api_overrides or overrides)
        except Exception as config_err:
            from pubrun.capture.redaction import format_safe_error_detail
            detail = format_safe_error_detail(config_err, None)
            logging.getLogger("pubrun").warning(
                "pubrun: config resolution failed, using defaults: %s", detail
            )
            from pubrun.config import load_default_config
            self.config = load_default_config()

        # Non-disruptive config notices (recorded in the manifest, never raised into the
        # host). Currently: the deprecated, inert `core.profile` setting.
        self.config_notices = []
        try:
            from pubrun.config import profile_deprecation_notice
            _profile_notice = profile_deprecation_notice(self.config)
            if _profile_notice:
                self.config_notices.append(_profile_notice)
        except Exception:
            # A notice must never break a run; degrade silently.
            pass

        self.ref_count = 1
        self.run_id = uuid.uuid4().hex[:8]
        self.pid = os.getpid()
        argv0 = sys.argv[0] if sys.argv else ""
        if argv0 == "-c":
            raw_script = "inline"
        elif argv0 == "-":
            raw_script = "stdin"
        elif argv0:
            p0 = Path(argv0)
            if p0.name in ("__main__.py", "__main__.pyw"):
                mod_slug: Optional[str] = None
                try:
                    main_mod = sys.modules.get("__main__")
                    main_spec = getattr(main_mod, "__spec__", None)
                    spec_name = getattr(main_spec, "name", None) if main_spec is not None else None
                    spec_origin = getattr(main_spec, "origin", None) if main_spec is not None else None
                    if (
                        isinstance(spec_name, str)
                        and spec_name
                        and spec_name != "__main__"
                        and isinstance(spec_origin, str)
                        and spec_origin
                        and os.path.normcase(os.path.normpath(argv0))
                        == os.path.normcase(os.path.normpath(spec_origin))
                    ):
                        mod_slug = (
                            spec_name[: -len(".__main__")]
                            if spec_name.endswith(".__main__")
                            else spec_name
                        )
                except Exception:
                    mod_slug = None
                if mod_slug:
                    raw_script = mod_slug
                else:
                    parent_name = p0.parent.name
                    if parent_name and parent_name not in (".", "..", "src", "lib", "bin", "site-packages"):
                        raw_script = parent_name
                    else:
                        raw_script = p0.stem
            else:
                raw_script = p0.stem
        else:
            raw_script = "interactive"
        import re
        sanitized_script = re.sub(r"[^a-zA-Z0-9_\-\.]", "_", raw_script)
        if not sanitized_script or not sanitized_script.strip("._-"):
            sanitized_script = "interactive"
        # Preserve the unhashed sanitized stem for .pubrun.lock so liveness.py
        # still matches live scripts whose names exceed 80 characters.
        self._lock_script_name = sanitized_script
        if len(sanitized_script) > 80:
            import hashlib
            digest = hashlib.sha256(
                raw_script.encode("utf-8", errors="replace")
            ).hexdigest()[:8]
            self.script_name = f"{sanitized_script[:71]}-{digest}"
        else:
            self.script_name = sanitized_script

        self.is_active = True
        self._outcome = "running"
        self._finalized = False
        self._finalization_started = False
        self._finalization_thread_id: Optional[int] = None
        self._finalization_done = threading.Event()
        self._hardware_write_closed = False

        # Error isolation, ownership, and fallback section state initialized before
        # any filesystem or hook operation so ghost/partial runs stay well-formed.
        self._errors_lock = threading.Lock()
        self._capture_errors: list = []
        self._capture_errors_truncated: int = 0
        self._warned_errors: set = set()
        self._failed_sections: set = set()
        self._spy_owner_token = object()
        self._spying_subprocesses = False
        self._subprocesses_was_enabled = False
        self.writer: Optional["ArtifactWriter"] = None

        self.invocation_data: Dict[str, Any] = {}
        self.git_data: Dict[str, Any] = {}
        self.process_data: Dict[str, Any] = {}
        self.python_data: Dict[str, Any] = {}
        self.packages_data: Dict[str, Any] = {}
        self._startup_packages_data: Dict[str, Any] = {}
        self.environment_data: Dict[str, Any] = {}
        self.hardware_data: Dict[str, Any] = {}
        self.host_data: Dict[str, Any] = {}
        self.scheduler_data: Optional[Dict[str, Any]] = None
        raw_group = (
            self.config.get("core", {}).get("group")
            if isinstance(self.config, dict) and isinstance(self.config.get("core"), dict)
            else None
        )
        self.group_id: Optional[str] = (
            raw_group.strip() if isinstance(raw_group, str) and raw_group.strip() else None
        )
        raw_label = (
            self.config.get("core", {}).get("label")
            if isinstance(self.config, dict) and isinstance(self.config.get("core"), dict)
            else None
        )
        self.run_label: Optional[str] = _sanitize_run_label(raw_label)
        self.parent_run_id: Optional[str] = (
            os.environ.get("PUBRUN_PARENT_RUN_ID", "").strip() or None
        )
        self.filesystem_data: Dict[str, Any] = {}
        self.console_data: Dict[str, Any] = {}
        self.resources_data: Optional[Dict[str, Any]] = None
        self.signals_data: Optional[Dict[str, Any]] = None
        self.data_files: Dict[str, Any] = {"inputs": [], "outputs": [], "mixed": []}
        self._data_files_lock = threading.Lock()
        self.user_metadata: Dict[str, Any] = {}
        self.registered_seeds: List[Dict[str, Any]] = []
        self._user_records_lock = threading.Lock()
        self._file_io_budget: Optional[Any] = None
        self._pending_file_registrations: list = []
        self.manual_subprocess_records: list = []
        self._active_profilers: list = []
        self.console_interceptor: Optional["ConsoleInterceptor"] = None
        self.event_stream: Optional["EventStream"] = None
        self.resource_watcher: Optional["ResourceWatcher"] = None
        self.signal_capture: Optional["SignalExitCapture"] = None
        self._hardware_thread: Optional[threading.Thread] = None
        self._hardware_future_done: Optional[threading.Event] = None
        self._print_log_lock: Optional[threading.Lock] = None
        self._print_log_file: Optional[Any] = None
        self._print_log_path: Optional[Path] = None

        # Format timezone for human-readable directory names and initialize
        # fallback paths before resolving CWD or touching the filesystem so
        # Ghost Mode and to_manifest_dict() stay well-formed if CWD is deleted.
        dt = datetime.fromtimestamp(self.started_at_utc, tz=timezone.utc)
        timestamp_str = dt.strftime("%Y%m%dT%H%M%SZ")
        dir_name = f"pubrun-{self.script_name}-{timestamp_str}-{self.pid}-{self.run_id}"
        self.output_base_dir: Path = Path("runs")
        self.run_dir = self.output_base_dir / dir_name

        # Ensure directory is created safely with restrictive permissions without
        # mutating process-wide umask (which races concurrent threads).
        try:
            from pubrun.config import _section

            base_dir_str = _section(self.config, "core").get("output_dir", "")
            base_dir = Path(base_dir_str) if base_dir_str else Path.cwd() / "runs"
            self.output_base_dir = base_dir
            self.run_dir = base_dir / dir_name
            self.run_dir.parent.mkdir(parents=True, exist_ok=True)
            self.run_dir.mkdir(mode=0o700, exist_ok=True)
            if sys.platform != "win32":
                try:
                    os.chmod(self.run_dir, 0o700)
                except OSError:
                    pass
        except Exception as e:
            # GHOST MODE: run directory cannot be created (e.g. deleted CWD or read-only storage).
            # No hooks have been installed yet; enter ghost mode cleanly.
            from pubrun.capture.redaction import format_safe_error_detail
            self._enter_ghost_mode(format_safe_error_detail(e, self.config))
            return

        # ---- Phase 3: Bootstrap Capture Engines ----
        # Every engine inside _bootstrap_engines() runs in its own isolated guard
        # so an individual engine failure degrades only that section rather than
        # entering ghost mode. If an unexpected exception still escapes bootstrap,
        # latch finalized/inactive under _run_lock, roll back owned hooks and lock
        # file, and enter ghost mode cleanly. Non-Exception BaseException (such as
        # KeyboardInterrupt) rolls back owned hooks, unregisters atexit, and
        # re-raises.
        try:
            try:
                self._bootstrap_engines()
            except Exception as bootstrap_exc:
                from pubrun.capture.redaction import format_safe_error_detail
                from pubrun.core import _run_lock

                reason = format_safe_error_detail(bootstrap_exc, self.config)
                with _run_lock:
                    self._finalization_started = True
                    self._finalized = True
                    self._hardware_write_closed = True
                    self.is_active = False
                    self._finalization_done.set()
                self._rollback_owned_hooks(stage="rollback")
                self._enter_ghost_mode(reason)
                return
            # ---------------------------------------------

            # Wire up crash-safety and verify startup output is writable before
            # registering atexit or publishing the active run.
            self.writer = _get_dep("ArtifactWriter")(self)
            startup_ok: Any = False
            startup_err: Optional[str] = None
            try:
                startup_ok = self.writer.write_startup_manifest()
            except Exception as write_exc:
                from pubrun.capture.redaction import format_safe_error_detail
                startup_err = format_safe_error_detail(write_exc, self.config)
                startup_ok = False

            if startup_ok is False or (
                startup_ok is None and getattr(self.writer, "last_error", None) is not None
            ):
                # Output directory is unusable (e.g. read-only storage after mkdir).
                # Latch _finalized under _run_lock FIRST so background threads cannot
                # race with rollback, roll back all hooks/threads/handles this run
                # owns, and enter ghost mode without registering atexit.
                reason = (
                    startup_err
                    or getattr(self.writer, "last_error", None)
                    or "unable to write startup manifest"
                )
                from pubrun.core import _run_lock
                with _run_lock:
                    self._finalization_started = True
                    self._finalized = True
                    self._hardware_write_closed = True
                    self.is_active = False
                    self._finalization_done.set()
                self._rollback_owned_hooks(stage="rollback")
                self._enter_ghost_mode(reason)
                return

            self.writer.register_atexit()

            # Best-effort user-level run-root registration (NFS-safe single-stat fast path).
            try:
                from pubrun.roots import register_root
                register_root(self.output_base_dir, source="auto", config=self.config)
            except Exception as exc:
                logging.getLogger("pubrun").debug("pubrun: root auto-registration skipped: %s", exc)

            # Anchor t1: synchronous startup complete; observed tracked workload begins.
            self._workload_start_mono = time.perf_counter()
            self.workload_started_at_utc = time.time()

            # Update global reference
            _active_run = self
        except BaseException:
            try:
                from pubrun.core import _run_lock
                with _run_lock:
                    self._finalization_started = True
                    self._finalized = True
                    self._hardware_write_closed = True
                    self.is_active = False
                    self._finalization_done.set()
            except Exception:
                self._finalization_started = True
                self._finalized = True
                self._hardware_write_closed = True
                self.is_active = False
                self._finalization_done.set()
            if self.writer is not None:
                try:
                    self.writer.unregister_atexit()
                except Exception:
                    pass
            try:
                self._rollback_owned_hooks(stage="rollback")
            except Exception:
                pass
            raise

    # ------------------------------------------------------------------
    # Error recording, ghost mode, and transactional rollback helpers
    # ------------------------------------------------------------------

    def _check_section_failed(self, section: str, data: Any) -> None:
        """Record ``section`` as failed if its returned dict carries a failed capture_state."""
        if isinstance(data, dict):
            cs = data.get("capture_state")
            if isinstance(cs, dict) and cs.get("status") == "failed":
                with _get_dep("finalization_lock")(self._errors_lock, 0.25):
                    self._failed_sections.add(section)

    def _store_capture_error_detail(
        self,
        section: str,
        stage: str,
        detail: str,
        exc_type: Optional[str] = None,
        *,
        warn: bool = True,
    ) -> bool:
        """Store a bounded capture-error record under ``_errors_lock``.

        Returns True when the caller should emit a one-time warning outside locks.
        """
        if exc_type is None and ":" in detail:
            prefix = detail.split(":", 1)[0].strip()
            if prefix:
                exc_type = prefix
        with _get_dep("finalization_lock")(self._errors_lock, 0.25):
            if (
                not self._finalized
                or not getattr(self, "_hardware_write_closed", True)
                or stage in ("finalization", "rollback", "writer")
            ):
                if len(self._capture_errors) < MAX_CAPTURE_ERRORS:
                    self._capture_errors.append({
                        "kind": "capture-error",
                        "type": exc_type,
                        "message": detail,
                        "traceback": None,
                        "section": section,
                        "stage": stage,
                    })
                else:
                    self._capture_errors_truncated += 1
                self._failed_sections.add(section)
            warn_key = (section, stage)
            should_warn = False
            if warn and warn_key not in self._warned_errors:
                self._warned_errors.add(warn_key)
                should_warn = True
        return should_warn

    def _emit_capture_warning(self, section: str, stage: str, detail: str) -> None:
        """Emit one bounded warning outside all internal locks."""
        try:
            logging.getLogger("pubrun").warning(
                "pubrun: %s capture failed (%s): %s", section, stage, detail
            )
        except Exception:
            pass

    def _record_capture_error_detail(
        self,
        section: str,
        stage: str,
        detail: str,
        exc_type: Optional[str] = None,
        *,
        warn: bool = True,
    ) -> str:
        """Record an already-formatted safe error detail and emit at most one warning."""
        should_warn = self._store_capture_error_detail(
            section, stage, detail, exc_type=exc_type, warn=warn
        )
        if should_warn:
            self._emit_capture_warning(section, stage, detail)
        return detail

    def _record_capture_error(
        self,
        section: str,
        stage: str,
        exc: BaseException,
        *,
        warn: bool = True,
    ) -> str:
        """Format, record, and warn once for a capture/cleanup exception."""
        redaction_mod: Any = sys.modules.get("pubrun.capture.redaction")
        if redaction_mod is None:
            from pubrun.capture import redaction as redaction_mod
        detail = redaction_mod.format_safe_error_detail(exc, getattr(self, "config", None))
        should_warn = self._store_capture_error_detail(
            section, stage, detail, exc_type=type(exc).__name__, warn=warn
        )
        if should_warn:
            self._emit_capture_warning(section, stage, detail)
        return detail

    def _enter_ghost_mode(self, reason: str) -> None:
        """Transition this run into Ghost Mode when output is genuinely unusable."""
        global _active_run
        self.is_active = False
        self._outcome = "ghost"
        self._finalization_started = True
        self._finalized = True
        done_evt = getattr(self, "_finalization_done", None)
        if done_evt is not None:
            done_evt.set()
        self.writer = None
        self._spying_subprocesses = False
        self._subprocesses_was_enabled = False
        self.console_interceptor = None
        self.event_stream = None
        self.resource_watcher = None
        self.signal_capture = None

        # Populate any uninitialized sections with schema-valid suppressed capture_state
        # so to_manifest_dict() conforms even when ghost mode triggers before bootstrap.
        suppressed: Dict[str, Any] = {"capture_state": {"status": "suppressed"}}
        if not self.invocation_data:
            self.invocation_data = {"argv": [], "capture_state": {"status": "suppressed"}}
        for sec_attr in (
            "console_data",
            "process_data",
            "python_data",
            "packages_data",
            "environment_data",
            "git_data",
            "hardware_data",
            "host_data",
            "filesystem_data",
        ):
            if not getattr(self, sec_attr, None):
                setattr(self, sec_attr, dict(suppressed))

        safe_reason = " ".join(str(reason or "output directory unavailable").splitlines()).strip()
        if len(safe_reason) > 240:
            safe_reason = safe_reason[:237] + "..."
        try:
            print(
                f"pubrun WARNING: Unable to write run artifacts ({safe_reason}). "
                "Running in Ghost Mode (tracking suppressed). "
                "Set [core].output_dir in .pubrun.toml or pass output_dir= to "
                "pubrun.start() with a writable path.",
                file=sys.stderr,
            )
        except Exception:
            pass
        _active_run = self

    # ------------------------------------------------------------------
    # Lock file (enables external status queries)
    # ------------------------------------------------------------------

    LOCK_FILENAME = ".pubrun.lock"

    def _write_lock_file(self) -> None:
        """Write a lock file to the run directory so external tools can detect
        this run is active.  Contains PID, start time, hostname, and git commit
        for status queries.  Best-effort -- never crashes the host script."""
        try:
            git_commit = None
            git_data = getattr(self, "git_data", None)
            if isinstance(git_data, dict):
                git_commit = git_data.get("commit")
            # Get compact import provenance
            _import_mode = None
            _import_selected_by = None
            try:
                from pubrun._bootstrap import get_selected_mode, _selected_by as _sel_by
                _import_mode = get_selected_mode()
                _import_selected_by = _sel_by
            except Exception:
                pass

            # Redact argv before writing to lock file (P2-S2). Fail closed:
            # if redaction raises with user config, retry with default rules;
            # if redaction still fails, omit argv rather than writing raw secrets.
            _raw_lock_argv = sys.argv[1:] if len(sys.argv) > 1 else []
            _raw_sys_argv = list(sys.argv) if sys.argv else []
            try:
                from pubrun.capture.redaction import redact_argv
                try:
                    config = getattr(self, "config", None)
                    _lock_argv = redact_argv(_raw_lock_argv, config)
                    _sys_argv = redact_argv(_raw_sys_argv, config)
                except Exception:
                    _lock_argv = redact_argv(_raw_lock_argv, None)
                    _sys_argv = redact_argv(_raw_sys_argv, None)
            except Exception:
                _lock_argv = []
                _sys_argv = []

            try:
                cwd_str = str(Path.cwd())
            except OSError:
                cwd_str = ""

            script_name = getattr(self, "_lock_script_name", None)
            if script_name is None:
                script_name = getattr(self, "script_name", None)

            lock_data: Dict[str, Any] = {
                "pid": self.pid,
                "started_at_utc": self.started_at_utc,
                "script": script_name,
                "run_id": self.run_id,
                "hostname": platform.node(),
                "git_commit": git_commit,
                "cwd": cwd_str,
                "argv": _lock_argv,
                "sys_argv": _sys_argv,
                "import_mode": _import_mode,
                "import_selected_by": _import_selected_by,
            }
            invocation_data = getattr(self, "invocation_data", None)
            if isinstance(invocation_data, dict):
                if isinstance(invocation_data.get("module_name"), str):
                    lock_data["module_name"] = invocation_data["module_name"]
                if isinstance(invocation_data.get("inline_code"), str):
                    lock_data["inline_code"] = invocation_data["inline_code"]
            scheduler_data = getattr(self, "scheduler_data", None)
            if isinstance(scheduler_data, dict):
                sched_subset: Dict[str, Any] = {}
                for skey in ("kind", "job_id", "array_job_id", "array_task_id", "job_name"):
                    sval = scheduler_data.get(skey)
                    if isinstance(sval, str) and sval:
                        sched_subset[skey] = sval
                if sched_subset:
                    lock_data["scheduler"] = sched_subset
            raw_group_id = getattr(self, "group_id", None)
            if isinstance(raw_group_id, str) and raw_group_id:
                lock_data["group_id"] = raw_group_id
            raw_run_label = getattr(self, "run_label", None)
            if isinstance(raw_run_label, str) and raw_run_label:
                lock_data["run_label"] = raw_run_label
            raw_parent_run_id = getattr(self, "parent_run_id", None)
            if isinstance(raw_parent_run_id, str) and raw_parent_run_id:
                lock_data["parent_run_id"] = raw_parent_run_id
            linux_identity = _read_linux_lock_identity()
            if linux_identity:
                lock_data.update(linux_identity)
            lock_path = self.run_dir / self.LOCK_FILENAME
            from pubrun.writer import _atomic_json_write
            _atomic_json_write(lock_path, lock_data, durability="atomic")
        except Exception:
            pass  # Best-effort: pubrun must never crash the host script.

    def _remove_lock_file(self) -> None:
        """Remove the lock file after finalization.  Best-effort."""
        if os.getpid() != self.pid:
            return
        try:
            lock_path = self.run_dir / self.LOCK_FILENAME
            if lock_path.exists():
                lock_path.unlink()
        except Exception:
            pass

    def _collect_hardware_section(self) -> None:
        """Collect hardware metadata inside an isolated failure guard."""
        core_mod: Any = sys.modules.get("pubrun.core")
        if core_mod is not None and hasattr(core_mod, "_run_lock"):
            _run_lock = core_mod._run_lock
        else:
            from pubrun.core import _run_lock
        redaction_mod: Any = sys.modules.get("pubrun.capture.redaction")
        if redaction_mod is None:
            from pubrun.capture import redaction as redaction_mod
        format_safe_error_detail = redaction_mod.format_safe_error_detail

        try:
            hw_res = _get_dep("get_hardware")(self.config)
            with _run_lock:
                if not self._hardware_write_closed:
                    self.hardware_data = hw_res
                    self._check_section_failed("hardware", hw_res)
        except Exception as exc:
            detail = format_safe_error_detail(exc, self.config)
            should_warn = False
            with _run_lock:
                if not self._hardware_write_closed:
                    self.hardware_data = {
                        "capture_state": {"status": "failed", "detail": detail}
                    }
                    should_warn = self._store_capture_error_detail(
                        "hardware", "bootstrap", detail, exc_type=type(exc).__name__
                    )
            if should_warn:
                self._emit_capture_warning("hardware", "bootstrap", detail)

    def _collect_host_and_filesystem(self) -> None:
        """Collect host and filesystem metadata in separate failure-isolated guards.

        Note: on macOS ``get_filesystem()`` runs a bounded 2-second ``mount``
        subprocess; on Linux and Windows it is non-blocking.
        """
        core_mod: Any = sys.modules.get("pubrun.core")
        if core_mod is not None and hasattr(core_mod, "_run_lock"):
            _run_lock = core_mod._run_lock
        else:
            from pubrun.core import _run_lock
        redaction_mod: Any = sys.modules.get("pubrun.capture.redaction")
        if redaction_mod is None:
            from pubrun.capture import redaction as redaction_mod
        format_safe_error_detail = redaction_mod.format_safe_error_detail

        try:
            host_res = _get_dep("get_host")(self.config)
            with _run_lock:
                if not self._hardware_write_closed:
                    self.host_data = host_res
                    self._check_section_failed("host", host_res)
        except Exception as exc:
            detail = format_safe_error_detail(exc, self.config)
            should_warn = False
            with _run_lock:
                if not self._hardware_write_closed:
                    self.host_data = {
                        "capture_state": {"status": "failed", "detail": detail}
                    }
                    should_warn = self._store_capture_error_detail(
                        "host", "bootstrap", detail, exc_type=type(exc).__name__
                    )
            if should_warn:
                self._emit_capture_warning("host", "bootstrap", detail)

        try:
            fs_mod: Any = sys.modules.get("pubrun.capture.filesystem")
            if fs_mod is None:
                from pubrun.capture import filesystem as fs_mod
            tf_mod: Any = sys.modules.get("tempfile")
            if tf_mod is None:
                import tempfile as tf_mod

            paths = {
                "output_dir": str(getattr(self, "output_base_dir", "") or ""),
                "run_dir": str(getattr(self, "run_dir", "") or ""),
                "tmpdir": tf_mod.gettempdir(),
            }
            fs_res = fs_mod.get_filesystem(self.config, {k: v for k, v in paths.items() if v})
            with _run_lock:
                if not self._hardware_write_closed:
                    self.filesystem_data = fs_res
                    self._check_section_failed("filesystem", fs_res)
        except Exception as exc:
            detail = format_safe_error_detail(exc, self.config)
            should_warn = False
            with _run_lock:
                if not self._hardware_write_closed:
                    self.filesystem_data = {
                        "capture_state": {"status": "failed", "detail": detail}
                    }
                    should_warn = self._store_capture_error_detail(
                        "filesystem", "bootstrap", detail, exc_type=type(exc).__name__
                    )
            if should_warn:
                self._emit_capture_warning("filesystem", "bootstrap", detail)

    def _bootstrap_engines(self) -> None:
        """Initialize all capture engines with per-engine failure isolation.

        Each capture engine runs inside its own isolated guard so an escaping
        exception marks only that section ``"failed"`` and records a bounded
        redacted ``capture-error`` without promoting healthy tracking into
        ghost mode.
        """
        import threading as _threading

        # Ensure import mode is resolved before writing .pubrun.lock or
        # inspecting engine-gating flags (covers find_spec -> Run() paths).
        try:
            from pubrun._bootstrap import ensure_mode_selected
            ensure_mode_selected()
        except Exception:
            pass

        # 1. Invocation canonical path extraction
        try:
            self.invocation_data = _get_dep("get_invocation")(self.config)
            self._check_section_failed("invocation", self.invocation_data)
        except Exception as exc:
            detail = self._record_capture_error("invocation", "bootstrap", exc)
            try:
                from pubrun.capture.redaction import redact_argv
                safe_argv = redact_argv(list(sys.argv), self.config)
            except Exception:
                safe_argv = []
            self.invocation_data = {
                "argv": safe_argv,
                "capture_state": {"status": "failed", "detail": detail},
            }

        # 2. Get Git provenance before subprocess tracking to prevent logging ourselves
        try:
            self.git_data = _get_dep("get_git")(self.config)
            self._check_section_failed("git", self.git_data)
        except Exception as exc:
            detail = self._record_capture_error("git", "bootstrap", exc)
            self.git_data = {"capture_state": {"status": "failed", "detail": detail}}

        # 2b. Zero-subprocess batch scheduler metadata (before lock file so live tasks group)
        try:
            sched_res = _get_dep("get_scheduler_info")(self.config)
            self.scheduler_data = sched_res if isinstance(sched_res, dict) else None
            if self.scheduler_data is not None:
                self._check_section_failed("scheduler", self.scheduler_data)
        except Exception as exc:
            self._record_capture_error("scheduler", "bootstrap", exc)
            self.scheduler_data = None

        # Write lock file early so external tools can detect this run is active.
        self._write_lock_file()

        # 3. Process, Python runtime, Packages, and Environment snapshotting
        try:
            self.process_data = _get_dep("get_process_info")(self.config)
            self._check_section_failed("process", self.process_data)
        except Exception as exc:
            detail = self._record_capture_error("process", "bootstrap", exc)
            self.process_data = {"capture_state": {"status": "failed", "detail": detail}}

        try:
            self.python_data = _get_dep("get_python_runtime")(self.config)
            self._check_section_failed("python", self.python_data)
        except Exception as exc:
            detail = self._record_capture_error("python", "bootstrap", exc)
            self.python_data = {"capture_state": {"status": "failed", "detail": detail}}

        try:
            self._startup_packages_data = _call_get_packages(self.config, stage="startup")
            self.packages_data = self._startup_packages_data
            self._check_section_failed("packages", self.packages_data)
        except Exception as exc:
            detail = self._record_capture_error("packages", "bootstrap", exc)
            failed_pkg = {"capture_state": {"status": "failed", "detail": detail}}
            self._startup_packages_data = failed_pkg
            self.packages_data = failed_pkg

        try:
            self.environment_data = _get_dep("get_environment")(self.config)
            self._check_section_failed("environment", self.environment_data)
        except Exception as exc:
            detail = self._record_capture_error("environment", "bootstrap", exc)
            self.environment_data = {"capture_state": {"status": "failed", "detail": detail}}

        # 4. Hardware, Host, and Filesystem tracking initialization.
        # When capture.hardware.depth == "off", collect all three synchronously in
        # separate guards without spawning pubrun-hw or triggering a second startup
        # manifest write. When depth != "off", run synchronous Steps 5 through 9
        # on the main thread first, then pre-load pubrun-hw dependencies and start
        # the background daemon thread so it never contends on Python import locks.
        from pubrun.config import _section
        capture_cfg = _section(self.config, "capture")
        hw_depth = _section(capture_cfg, "hardware").get("depth", "basic")
        self.hardware_data = {"capture_state": {"status": "pending"}}
        self.host_data = {"capture_state": {"status": "pending"}}
        self.filesystem_data = {"capture_state": {"status": "pending"}}
        self._hardware_future_done = _threading.Event()

        if hw_depth == "off":
            try:
                self._collect_hardware_section()
                self._collect_host_and_filesystem()
            finally:
                self._background_hardware_seconds = 0.0
                self._hardware_thread = None
                self._hardware_future_done.set()

        # Determine if global hooks and patches are permitted by the import mode.
        _patch_subprocesses = True
        _patch_console = True
        _signal_hooks = True
        _force_console = False
        try:
            from pubrun._bootstrap import get_selected_behavior
            _behavior = get_selected_behavior()
            if _behavior is not None:
                _patch_subprocesses = _behavior.get("patch_subprocesses", True)
                _patch_console = _behavior.get("patch_console", True)
                _signal_hooks = _behavior.get("signal_hooks", True)
                _force_console = _behavior.get("force_console", False)
        except Exception:
            pass

        # 5. Subprocess interception (monkeypatch)
        subproc_cfg = _section(capture_cfg, "subprocesses")
        if _patch_subprocesses and subproc_cfg.get("enabled", False):
            try:
                max_tracked = subproc_cfg.get("max_tracked_commands", 5000)
                installed = _get_dep("SubprocessSpy").install(
                    max_tracked, config=self.config, owner=self._spy_owner_token
                )
                self._spying_subprocesses = bool(installed)
                if self._spying_subprocesses:
                    self._subprocesses_was_enabled = True
            except Exception as exc:
                self._spying_subprocesses = False
                self._record_capture_error("subprocesses", "bootstrap", exc)

        # 6. Console tee (monkeypatch -- wraps sys.stdout/stderr)
        console_mode = "off"
        try:
            if _patch_console:
                from pubrun.capture.console import resolve_console_mode
                resolved_mode = resolve_console_mode(
                    self.config, force_base="standard" if _force_console else None
                )
                if resolved_mode in ("off", "basic", "standard", "deep"):
                    console_mode = resolved_mode
            interceptor = _get_dep("ConsoleInterceptor")(self.run_dir, console_mode, config=self.config)
            started = interceptor.start()
            if not started:
                failed_detail = (
                    getattr(interceptor, "_failed_detail", None)
                    or "console interceptor failed to start"
                )
                try:
                    self.console_data = interceptor.stop()
                except Exception:
                    self.console_data = {
                        "capture_mode": console_mode,
                        "capture_state": {"status": "failed", "detail": failed_detail},
                    }
                self._record_capture_error_detail("console", "bootstrap", failed_detail)
                self.console_interceptor = None
            else:
                self.console_interceptor = interceptor
                self.console_data = {
                    "capture_mode": interceptor.mode,
                    "capture_state": {"status": "pending"},
                }
        except Exception as exc:
            detail = self._record_capture_error("console", "bootstrap", exc)
            self.console_data = {
                "capture_mode": console_mode,
                "capture_state": {"status": "failed", "detail": detail},
            }
            self.console_interceptor = None

        # 7. Event Stream (not a global hook -- safe in all modes)
        if _section(self.config, "events").get("enabled", False):
            try:
                stream = _get_dep("EventStream")(self.run_dir, config=self.config)
                if getattr(stream, "_file", None) is None:
                    err_detail = (
                        getattr(stream, "_last_error", None)
                        or "event stream failed to open"
                    )
                    self._record_capture_error_detail("events", "bootstrap", err_detail)
                    self.event_stream = None
                else:
                    self.event_stream = stream
            except Exception as exc:
                self.event_stream = None
                self._record_capture_error("events", "bootstrap", exc)

        # 8. Background Telemetry (not a global hook -- background thread only)
        res_cfg = _section(capture_cfg, "resources")
        if res_cfg.get("depth", "off") != "off":
            watcher = None
            try:
                interval = res_cfg.get("sample_interval_seconds", 15)
                max_fails = res_cfg.get("max_consecutive_failures", 3)
                scope = res_cfg.get("scope", "process")
                system_metrics = res_cfg.get("system_metrics", True)
                from pubrun.capture.resources import set_poll_timeout
                set_poll_timeout(res_cfg.get("poll_timeout", 3))
                watcher = _get_dep("ResourceWatcher")(
                    self, interval, max_fails, scope=scope, system_metrics=system_metrics
                )
                watcher.start()
                self.resource_watcher = watcher
            except Exception as exc:
                if watcher is not None:
                    try:
                        watcher.stop()
                    except Exception:
                        pass
                self.resource_watcher = None
                detail = self._record_capture_error("resources", "bootstrap", exc)
                self.resources_data = {"capture_state": {"status": "failed", "detail": detail}}
            except BaseException:
                if watcher is not None:
                    try:
                        watcher.stop()
                    except Exception:
                        pass
                self.resource_watcher = None
                raise

        # 9. Signal and exit-code capture (standard registration hook)
        if _signal_hooks and _section(capture_cfg, "signals").get("enabled", True):
            sig_cap = None
            try:
                sig_cap = _get_dep("SignalExitCapture")(config=self.config)
                sig_cap.install()
                self.signal_capture = sig_cap
            except Exception as exc:
                if sig_cap is not None:
                    try:
                        sig_cap.uninstall()
                    except Exception:
                        pass
                self.signal_capture = None
                detail = self._record_capture_error("signals", "bootstrap", exc)
                self.signals_data = {"capture_state": {"status": "failed", "detail": detail}}
            except BaseException:
                if sig_cap is not None:
                    try:
                        sig_cap.uninstall()
                    except Exception:
                        pass
                self.signal_capture = None
                raise

        # 10. Start deferred background hardware/host/filesystem capture after
        # synchronous Steps 5 through 9 complete, pre-loading its dependencies on
        # the main thread so pubrun-hw performs zero pubrun.* imports concurrently.
        if hw_depth != "off":
            sem = _HARDWARE_SEMAPHORE
            if not sem.acquire(blocking=False):
                skip_detail = "hardware capture skipped: concurrent thread limit reached"
                self.hardware_data = {
                    "capture_state": {"status": "unavailable", "detail": skip_detail}
                }
                self.host_data = {
                    "capture_state": {"status": "unavailable", "detail": skip_detail}
                }
                self.filesystem_data = {
                    "capture_state": {"status": "unavailable", "detail": skip_detail}
                }
                self._background_hardware_seconds = 0.0
                self._hardware_thread = None
                self._hardware_future_done.set()
            else:
                hw_thread_started = False
                try:
                    # Best-effort main-thread pre-load before starting pubrun-hw.
                    # Each load is isolated so a broken or fault-injected module never
                    # leaks _HARDWARE_SEMAPHORE or escapes bootstrap into Ghost Mode.
                    import importlib as _importlib
                    for _preload_mod in (
                        "pubrun.core",
                        "pubrun.capture.console",
                        "pubrun.capture.redaction",
                        "pubrun.capture.signals",
                        "pubrun.capture.filesystem",
                        "pubrun.config",
                        "pubrun._bootstrap",
                        "tempfile",
                    ):
                        if _preload_mod not in sys.modules:
                            try:
                                _importlib.import_module(_preload_mod)
                            except Exception:
                                pass
                    for _preload_dep in ("get_hardware", "get_host"):
                        try:
                            _get_dep(_preload_dep)
                        except Exception:
                            pass

                    def _collect_hardware() -> None:
                        core_mod: Any = sys.modules.get("pubrun.core")
                        if core_mod is not None and hasattr(core_mod, "_run_lock"):
                            _run_lock = core_mod._run_lock
                        else:
                            from pubrun.core import _run_lock

                        hw_start = time.perf_counter()
                        try:
                            try:
                                self._collect_hardware_section()
                                self._collect_host_and_filesystem()
                            finally:
                                self._background_hardware_seconds = max(
                                    0.0, time.perf_counter() - hw_start
                                )
                                if self._hardware_future_done is not None:
                                    self._hardware_future_done.set()

                            # Coalesced refresh: skip when the initial startup write already
                            # included completed hardware data or when the run is inactive or
                            # finalized. Always acquire _run_lock before _write_lock.
                            try:
                                with _run_lock:
                                    writer = getattr(self, "writer", None)
                                    if (
                                        writer is not None
                                        and self.is_active
                                        and not self._finalized
                                        and not getattr(writer, "_startup_included_hardware", False)
                                    ):
                                        writer.write_startup_manifest(is_refresh=True)
                            except Exception:
                                pass  # Best-effort
                        finally:
                            try:
                                sem.release()
                            except ValueError:
                                pass

                    self._hardware_thread = _threading.Thread(
                        target=_collect_hardware, daemon=True, name="pubrun-hw"
                    )
                    try:
                        self._hardware_thread.start()
                        hw_thread_started = True
                    except Exception as exc:
                        try:
                            sem.release()
                        except ValueError:
                            pass
                        hw_thread_started = True
                        detail = self._record_capture_error("hardware", "bootstrap", exc)
                        self._record_capture_error("host", "bootstrap", exc, warn=False)
                        self._record_capture_error("filesystem", "bootstrap", exc, warn=False)
                        self.hardware_data = {"capture_state": {"status": "failed", "detail": detail}}
                        self.host_data = {"capture_state": {"status": "failed", "detail": detail}}
                        self.filesystem_data = {"capture_state": {"status": "failed", "detail": detail}}
                        self._hardware_thread = None
                        self._hardware_future_done.set()
                except BaseException:
                    if not hw_thread_started:
                        try:
                            sem.release()
                        except ValueError:
                            pass
                        self._hardware_thread = None
                        self._hardware_future_done.set()
                    raise

    def _merge_and_migrate(self, overrides: Dict[str, Any]) -> None:
        """Merge new overrides into a running config. Migrates the run directory
        if the output_dir changes."""
        if (
            self._outcome == "ghost"
            or not self.is_active
            or self._finalized
            or not overrides
        ):
            return

        try:
            norm_overrides = _normalize_overrides(overrides)
        except Exception as exc:
            from pubrun.capture.redaction import format_safe_error_detail
            detail = format_safe_error_detail(exc, getattr(self, "config", None))
            logging.getLogger("pubrun").warning(
                "pubrun: failed to resolve config overrides during merge: %s", detail
            )
            return

        def _check_migration_target(src: Path, dst: Path) -> str:
            """Return 'noop', 'descendant', or 'move' using Python 3.8-safe resolved paths."""
            try:
                src_resolved = src.resolve()
            except OSError:
                src_resolved = src
            try:
                dst_resolved = dst.resolve()
            except OSError:
                dst_resolved = dst
            if src_resolved == dst_resolved:
                return "noop"
            try:
                dst_resolved.relative_to(src_resolved)
                return "descendant"
            except ValueError:
                return "move"

        from contextlib import nullcontext
        from pubrun.config import _deep_merge, _section, profile_deprecation_notice
        from pubrun.core import (
            _close_print_log_handle_locked,
            _get_print_log_lock,
            _run_lock,
        )

        should_install_spy = False
        max_tracked_for_spy: Any = 5000
        merged_for_spy: Dict[str, Any] = {}
        waited_for_hw = False

        for _attempt in range(2):
            need_hw_wait = False
            hw_to_join: Optional[threading.Thread] = None
            done_to_wait: Optional[threading.Event] = None

            with _run_lock:
                if self._outcome == "ghost" or not self.is_active or self._finalized:
                    return

                prior_api = getattr(self, "_api_overrides", None) or {}
                prior_api_core = prior_api.get("core") if isinstance(prior_api, dict) else None
                if isinstance(prior_api_core, dict) and "output_dir" in prior_api_core:
                    had_prior_api_output_dir = True
                    prior_api_output_dir: Any = prior_api_core.get("output_dir")
                else:
                    had_prior_api_output_dir = False
                    prior_api_output_dir = None
                prior_cfg_output_dir = _section(self.config, "core").get("output_dir", "")

                try:
                    accumulated = _deep_merge(
                        prior_api,
                        norm_overrides,
                    )
                    merged = _get_dep("resolve_config")(accumulated)
                except Exception as exc:
                    from pubrun.capture.redaction import format_safe_error_detail
                    detail = format_safe_error_detail(exc, getattr(self, "config", None))
                    logging.getLogger("pubrun").warning(
                        "pubrun: failed to resolve config overrides during merge: %s", detail
                    )
                    return

                def _rollback_output_dir() -> None:
                    if had_prior_api_output_dir:
                        acc_core = accumulated.get("core")
                        if not isinstance(acc_core, dict):
                            acc_core = {}
                            accumulated["core"] = acc_core
                        acc_core["output_dir"] = prior_api_output_dir
                    else:
                        acc_core = accumulated.get("core")
                        if isinstance(acc_core, dict):
                            acc_core.pop("output_dir", None)
                            if not acc_core:
                                accumulated.pop("core", None)
                    if isinstance(merged, dict):
                        merged_core = merged.get("core")
                        if not isinstance(merged_core, dict):
                            merged_core = {}
                            merged["core"] = merged_core
                        merged_core["output_dir"] = prior_cfg_output_dir

                new_base_str = _section(merged, "core").get("output_dir", "")
                new_base: Optional[Path] = None
                target_kind = "noop"
                if isinstance(new_base_str, (str, os.PathLike)) and str(new_base_str):
                    new_base = Path(new_base_str)
                    candidate_dir = new_base / self.run_dir.name
                    target_kind = _check_migration_target(self.run_dir, candidate_dir)
                    if target_kind == "move" and not waited_for_hw:
                        hw = getattr(self, "_hardware_thread", None)
                        done = getattr(self, "_hardware_future_done", None)
                        if (hw is not None and hw.is_alive()) or (
                            done is not None and not done.is_set()
                        ):
                            need_hw_wait = True
                            hw_to_join = hw
                            done_to_wait = done

                if not need_hw_wait:
                    if target_kind == "descendant" and new_base is not None:
                        logging.getLogger("pubrun").warning(
                            "pubrun: refusing to migrate run directory %s into its own descendant %s",
                            self.run_dir,
                            new_base / self.run_dir.name,
                        )
                        _rollback_output_dir()
                    elif target_kind == "move" and new_base is not None:
                        # Acquire writer._write_lock while holding _run_lock
                        # (preserving strict _run_lock -> _write_lock order) so
                        # stop() and manifest writers cannot race with the move.
                        writer = getattr(self, "writer", None)
                        write_lock_ctx: Any = (
                            writer._write_lock
                            if writer is not None and hasattr(writer, "_write_lock")
                            else nullcontext()
                        )
                        with write_lock_ctx:
                            if not self.is_active or self._finalized:
                                return
                            new_dir = new_base / self.run_dir.name
                            recheck = _check_migration_target(self.run_dir, new_dir)
                            if recheck == "descendant":
                                logging.getLogger("pubrun").warning(
                                    "pubrun: refusing to migrate run directory %s into its own descendant %s",
                                    self.run_dir,
                                    new_dir,
                                )
                                _rollback_output_dir()
                            elif recheck == "move":
                                # Close event stream and suspend console logs first, then hold
                                # _print_log_lock across closing the print handle, mkdir,
                                # shutil.move, and updating run_dir/output_base_dir so concurrent
                                # pubrun.print() cannot reopen stdout.log in the old directory
                                # mid-move. Keep register_root, warning logs, and reopening
                                # outside _print_log_lock to preserve lock ordering and avoid
                                # self-deadlock on the non-reentrant threading.Lock.
                                event_stream = self.event_stream
                                interceptor = self.console_interceptor
                                if event_stream is not None:
                                    event_stream.close()

                                reenable_faulthandler = False
                                if interceptor is not None:
                                    reenable_faulthandler = interceptor.suspend_for_migration()

                                old_dir_str = str(self.run_dir)
                                target_dir = new_dir
                                moved = False
                                move_err: Optional[Exception] = None
                                with _get_print_log_lock(self):
                                    _close_print_log_handle_locked(self)
                                    try:
                                        import shutil
                                        new_dir.parent.mkdir(parents=True, exist_ok=True)
                                        shutil.move(str(self.run_dir), str(new_dir))
                                        self.run_dir = new_dir
                                        self.output_base_dir = new_base
                                        moved = True
                                    except Exception as e:
                                        move_err = e
                                        target_dir = self.run_dir

                                if moved:
                                    try:
                                        from pubrun.roots import register_root
                                        register_root(self.output_base_dir, source="auto", config=merged)
                                    except Exception as reg_exc:
                                        logging.getLogger("pubrun").debug(
                                            "pubrun: migrated root auto-registration skipped: %s",
                                            reg_exc,
                                        )
                                else:
                                    if move_err is not None:
                                        from pubrun.capture.redaction import format_safe_error_detail
                                        logging.getLogger("pubrun").warning(
                                            "Failed migrating runtime paths: %s",
                                            format_safe_error_detail(move_err, merged),
                                        )
                                    _rollback_output_dir()

                                # Re-check active/finalized before reopening handles.
                                if self.is_active and not self._finalized:
                                    if event_stream is not None:
                                        event_stream.migrate_directory(target_dir)
                                        # BUG-10: Only emit if the stream successfully reopened.
                                        if moved:
                                            if getattr(event_stream, "_file", None):
                                                event_stream.emit(
                                                    "warning",
                                                    payload={
                                                        "message": (
                                                            f"Storage directory changed mid-execution "
                                                            f"from {old_dir_str} to {target_dir}"
                                                        )
                                                    },
                                                )
                                            else:
                                                logging.getLogger("pubrun").warning(
                                                    "pubrun: storage migrated to %s but event stream failed to reopen",
                                                    target_dir,
                                                )

                                    if interceptor is not None:
                                        interceptor.resume_after_migration(
                                            target_dir, reenable_faulthandler=reenable_faulthandler
                                        )

                    if not self.is_active or self._finalized:
                        return

                    new_notices: list = []
                    try:
                        _profile_notice = profile_deprecation_notice(merged)
                        if _profile_notice:
                            new_notices.append(_profile_notice)
                    except Exception:
                        pass
                    self.config_notices = new_notices
                    self._api_overrides = accumulated
                    self.config = merged
                    prev_group_id = getattr(self, "group_id", None)
                    prev_run_label = getattr(self, "run_label", None)
                    merged_core = _section(merged, "core")
                    merged_group = merged_core.get("group")
                    if isinstance(merged_group, str) and merged_group.strip():
                        self.group_id = merged_group.strip()
                    merged_label = merged_core.get("label")
                    if isinstance(merged_label, str):
                        sanitized_label = _sanitize_run_label(merged_label)
                        if sanitized_label:
                            self.run_label = sanitized_label
                        elif "label" in _section(norm_overrides, "core"):
                            self.run_label = None
                    if (
                        (self.group_id != prev_group_id or self.run_label != prev_run_label)
                        and getattr(self, "run_dir", None) is not None
                        and (self.run_dir / self.LOCK_FILENAME).exists()
                    ):
                        self._write_lock_file()
                    writer = getattr(self, "writer", None)
                    if writer is not None and hasattr(writer, "sync_config_if_changed"):
                        writer.sync_config_if_changed()

                    subproc_cfg = _section(_section(merged, "capture"), "subprocesses")
                    if bool(subproc_cfg.get("enabled", False)) and not self._spying_subprocesses:
                        should_install_spy = True
                        max_tracked_for_spy = subproc_cfg.get("max_tracked_commands", 5000)
                        merged_for_spy = merged
                    break

            # Wait for the background hardware thread OUTSIDE _run_lock: joining
            # while holding _run_lock deadlocks against pubrun-hw's own _run_lock
            # writes, and on Windows an open file prevents shutil.move.
            waited_for_hw = True
            if hw_to_join is not None and hw_to_join.is_alive():
                hw_to_join.join(timeout=5)
            if done_to_wait is not None:
                done_to_wait.wait(timeout=5)

        if should_install_spy:
            _patch_subprocesses = True
            try:
                from pubrun._bootstrap import get_selected_behavior
                _behavior = get_selected_behavior()
                if _behavior is not None:
                    _patch_subprocesses = _behavior.get("patch_subprocesses", True)
            except Exception:
                pass
            if _patch_subprocesses:
                try:
                    installed = _get_dep("SubprocessSpy").install(
                        max_tracked_for_spy, config=merged_for_spy, owner=self._spy_owner_token
                    )
                except Exception as exc:
                    with _run_lock:
                        if not self._spying_subprocesses:
                            self._spying_subprocesses = False
                    self._record_capture_error("subprocesses", "runtime", exc)
                    installed = False
                if installed:
                    rollback_spy = False
                    with _run_lock:
                        if not self.is_active or self._finalized:
                            self._spying_subprocesses = False
                            rollback_spy = True
                        else:
                            self._spying_subprocesses = True
                            self._subprocesses_was_enabled = True
                    if rollback_spy:
                        try:
                            _get_dep("SubprocessSpy").uninstall(owner=self._spy_owner_token)
                        except Exception as exc:
                            self._record_capture_error("subprocesses", "rollback", exc)

    def _rollback_owned_hooks(self, *, stage: str = "rollback") -> None:
        """Tear down every hook, worker, handle, and lock file owned by this run.

        Every cleanup step executes in its own independent try/except block so a
        first or second failure never skips later teardown steps.
        """
        is_finalization = stage == "finalization"
        is_rollback = stage == "rollback"

        # 1. SubprocessSpy (separated so finalize_all / get_records failures never skip uninstall)
        if self._spying_subprocesses:
            spy_cls = _get_dep("SubprocessSpy")
            if is_finalization:
                try:
                    spy_cls.finalize_all()
                except Exception as exc:
                    self._record_capture_error("subprocesses", stage, exc)
                try:
                    self._saved_subprocess_records = list(spy_cls.get_records())
                except Exception as exc:
                    self._record_capture_error("subprocesses", stage, exc)
                    if not hasattr(self, "_saved_subprocess_records"):
                        self._saved_subprocess_records = []
            try:
                spy_cls.uninstall(owner=self._spy_owner_token)
            except Exception as exc:
                self._record_capture_error("subprocesses", stage, exc)
            finally:
                self._spying_subprocesses = False

        # 2. ConsoleInterceptor and cached pubrun.print() append handle
        if self.console_interceptor is not None:
            interceptor = self.console_interceptor
            try:
                res = interceptor.stop()
                if is_finalization:
                    self.console_data = res
                    self._check_section_failed("console", res)
            except Exception as exc:
                detail = self._record_capture_error("console", stage, exc)
                if is_finalization:
                    mode = getattr(interceptor, "mode", "off")
                    if mode not in ("off", "basic", "standard", "deep"):
                        mode = "off"
                    self.console_data = {
                        "capture_mode": mode,
                        "capture_state": {"status": "failed", "detail": detail},
                    }
            finally:
                self.console_interceptor = None

        try:
            from pubrun.core import _close_print_log_handle
            _close_print_log_handle(self)
        except Exception as exc:
            self._record_capture_error("console", stage, exc)

        # 3. ResourceWatcher (stop and manifest snapshot isolated separately)
        if self.resource_watcher is not None:
            watcher = self.resource_watcher
            try:
                watcher.stop()
            except Exception as exc:
                detail = self._record_capture_error("resources", stage, exc)
                if is_finalization and self.resources_data is None:
                    self.resources_data = {"capture_state": {"status": "failed", "detail": detail}}
            if is_finalization:
                try:
                    res_dict = watcher.to_manifest_dict()
                    self.resources_data = res_dict
                    self._check_section_failed("resources", res_dict)
                except Exception as exc:
                    detail = self._record_capture_error("resources", stage, exc)
                    self.resources_data = {"capture_state": {"status": "failed", "detail": detail}}
            if is_rollback:
                self.resource_watcher = None

        # 4. Pending deferred external file registrations and open file proxies (finalization only)
        if is_finalization:
            if getattr(self, "_pending_file_registrations", None):
                try:
                    from pubrun.capture.file_io import finalize_pending_registrations
                    finalize_pending_registrations(self)
                except Exception as exc:
                    self._record_capture_error("data_files", stage, exc)
            if getattr(self, "_live_file_proxies", None):
                try:
                    from pubrun.capture.file_io import finalize_open_proxies
                    finalize_open_proxies(self)
                except Exception as exc:
                    self._record_capture_error("data_files", stage, exc)

        # 5. EventStream
        if self.event_stream is not None:
            stream = self.event_stream
            try:
                stream.close()
            except Exception as exc:
                self._record_capture_error("events", stage, exc)
            if is_rollback:
                self.event_stream = None

        # 6. Orphaned profilers (BUG2-04 and yappi single-stop teardown contract)
        profilers = getattr(self, "_active_profilers", None)
        if profilers:
            _profilers_lock: Optional[Any] = None
            try:
                from pubrun.core import _profilers_lock as _core_profilers_lock
                _profilers_lock = _core_profilers_lock
            except Exception:
                _profilers_lock = None
            if _profilers_lock is not None:
                with _get_dep("finalization_lock")(_profilers_lock, 0.25):
                    snapshot = list(profilers)
                    try:
                        profilers.clear()
                    except Exception:
                        pass
            else:
                snapshot = list(profilers)
                try:
                    profilers.clear()
                except Exception:
                    pass
            for profiler in snapshot:
                try:
                    profiler.disable()
                except Exception as exc:
                    self._record_capture_error("profiling", stage, exc)

        try:
            from pubrun.core import phase as _phase_cls
            _phase_cls._release_yappi_for_run(self)
        except Exception as exc:
            self._record_capture_error("profiling", stage, exc)

        # 7. SignalExitCapture (snapshot and uninstall isolated separately)
        if self.signal_capture is not None:
            sig_cap = self.signal_capture
            if is_finalization:
                try:
                    sig_dict = sig_cap.get_records()
                    self.signals_data = sig_dict
                    self._check_section_failed("signals", sig_dict)
                except Exception as exc:
                    detail = self._record_capture_error("signals", stage, exc)
                    self.signals_data = {"capture_state": {"status": "failed", "detail": detail}}
            try:
                sig_cap.uninstall()
            except Exception as exc:
                self._record_capture_error("signals", stage, exc)
            if is_rollback:
                self.signal_capture = None

        # 8. Lock file removal (ghost rollback only; normal finalization removes
        # .pubrun.lock in ArtifactWriter.write_artifacts() after manifest.json is
        # atomically written, or in Run.stop()'s finally block when writer is None).
        if is_rollback:
            try:
                self._remove_lock_file()
            except Exception as exc:
                self._record_capture_error("lock_file", stage, exc)

        # 9. Ghost rollback extras: unregister atexit and bound-join background hardware thread
        if is_rollback:
            writer = getattr(self, "writer", None)
            if writer is not None and hasattr(writer, "unregister_atexit"):
                try:
                    writer.unregister_atexit()
                except Exception as exc:
                    self._record_capture_error("writer", stage, exc)
            hw_thread = getattr(self, "_hardware_thread", None)
            if hw_thread is not None and hw_thread.is_alive():
                try:
                    hw_thread.join(timeout=0.5)
                except Exception as exc:
                    self._record_capture_error("hardware", stage, exc)

    def _classify_emergency_signal_outcome(self) -> None:
        """Apply fatal-signal outcome classification during emergency re-entry or timeout."""
        sig_cap = getattr(self, "signal_capture", None)
        fatal_sig: Optional[str] = None
        if sig_cap is not None and hasattr(sig_cap, "fatal_signal_name"):
            try:
                fatal_sig = sig_cap.fatal_signal_name()
            except Exception:
                fatal_sig = None
        if fatal_sig is not None:
            if self._outcome in ("running", "unknown", "completed"):
                self._outcome = "interrupted"
        elif self._outcome in ("running", "unknown"):
            self._outcome = self._outcome_from_signal_capture()

    def _finalize_state(self) -> None:
        """Shut down all capture engines and record the final outcome.

        Idempotent -- safe to call multiple times. Uses ``_finalization_started``,
        ``_finalization_thread_id``, and ``_finalization_done`` so concurrent
        callers wait for teardown to finish before writing ``manifest.json``,
        while same-thread lethal-signal re-entry writes an emergency manifest
        without deadlocking, freezing partial timing, or suppressing a full
        final write if the process survives.
        """
        # Never let a POSIX forked child finalize or remove the parent's run artifacts.
        if os.getpid() != self.pid:
            return
        if getattr(self, "_finalized", False):
            return

        # Check signal-finalization state without eagerly importing signals.
        in_sig = False
        sig_mod: Any = sys.modules.get("pubrun.capture.signals")
        if sig_mod is not None:
            in_sig_fn = getattr(sig_mod, "in_signal_finalization", None)
            if callable(in_sig_fn):
                try:
                    in_sig = bool(in_sig_fn())
                except Exception:
                    in_sig = False

        # Read workload-end anchor t2 before acquiring _run_lock (a background
        # hardware refresh may hold it across a durable manifest write), then
        # claim _finalization_started under _run_lock before waiting on deferred
        # hardware collection so teardown latency never inflates workload_seconds
        # and the async hardware thread cannot overwrite a finalized manifest
        # (IPD 20260721-1425-01, IPD 99gim-haj41).
        from pubrun.core import _run_lock
        fin_lock = _get_dep("finalization_lock")
        end_mono = time.perf_counter()
        end_utc = time.time()
        current_tid = threading.get_ident()

        already_started = False
        same_thread = False
        with fin_lock(_run_lock, 2.0):
            if getattr(self, "_finalized", False):
                return
            if getattr(self, "_finalization_started", False):
                already_started = True
                same_thread = getattr(self, "_finalization_thread_id", None) == current_tid
            else:
                self._finalization_started = True
                self._finalization_thread_id = current_tid
                if self.is_active:
                    stop_anchor = getattr(self, "_stop_anchor", None)
                    if stop_anchor is not None:
                        end_mono, end_utc = stop_anchor
                    self._workload_end_mono = end_mono
                    self.ended_at_utc = end_utc
                    self.is_active = False

        if already_started:
            if same_thread:
                if in_sig:
                    self._classify_emergency_signal_outcome()
                    interceptor = getattr(self, "console_interceptor", None)
                    if interceptor is not None:
                        for tee_attr in ("stdout_tee", "stderr_tee"):
                            tee = getattr(interceptor, tee_attr, None)
                            if tee is not None:
                                try:
                                    tee.flush()
                                except Exception:
                                    pass
                    stream = getattr(self, "event_stream", None)
                    if stream is not None:
                        try:
                            stream.close()
                        except Exception:
                            pass
                return

            done_evt = getattr(self, "_finalization_done", None)
            if done_evt is not None:
                completed = done_evt.wait(timeout=2.0 if in_sig else None)
            else:
                completed = bool(getattr(self, "_finalized", False))
            if not completed and in_sig:
                self._classify_emergency_signal_outcome()
            return

        try:
            # Pre-teardown step 1: Wait for deferred hardware collection (capped at 2s),
            # then close the background hardware write window under _run_lock so a slow
            # worker outlasting the wait can never mutate finalized state afterward.
            hw_done = getattr(self, "_hardware_future_done", None)
            if hw_done is not None:
                hw_wait_start = time.perf_counter()
                try:
                    hw_done.wait(timeout=2.0)
                except Exception as exc:
                    self._record_capture_error("hardware", "finalization", exc)
                finally:
                    self._hardware_wait_seconds = max(0.0, time.perf_counter() - hw_wait_start)
                    with fin_lock(_run_lock, 2.0):
                        self._hardware_write_closed = True
            else:
                with fin_lock(_run_lock, 2.0):
                    self._hardware_write_closed = True

            exc_type, exc_val, _ = sys.exc_info()
            if self._outcome in ("unknown", "running", "interrupted"):
                # If sys.exc_info() denotes an active exception at exit time, classify
                # via core._classify_exit_outcome so SystemExit(0)/None/False map to
                # "completed", KeyboardInterrupt maps to "interrupted", and errors fail.
                if exc_val is not None:
                    from pubrun.core import _classify_exit_outcome
                    inferred_outcome = _classify_exit_outcome(exc_val)
                elif exc_type is not None:
                    if isinstance(exc_type, type) and issubclass(exc_type, KeyboardInterrupt):
                        inferred_outcome = "interrupted"
                    else:
                        inferred_outcome = "failed"
                else:
                    # At atexit sys.exc_info() is empty, so consult what the
                    # excepthook and sys.exit wrappers recorded (BUG-03).
                    inferred_outcome = self._outcome_from_signal_capture()
                if self._outcome in ("unknown", "running") or inferred_outcome == "failed":
                    self._outcome = inferred_outcome

            # Pre-teardown step 2: Upgrade nominally completed runs if interrupted by signal.
            if self._outcome == "completed" and self.signal_capture:
                try:
                    fatal_sig = (
                        self.signal_capture.fatal_signal_name()
                        if hasattr(self.signal_capture, "fatal_signal_name")
                        else None
                    )
                    if fatal_sig is not None:
                        self._outcome = "interrupted"
                    else:
                        records = self.signal_capture.get_records()
                        interruption_signals = {"SIGINT", "SIGTERM", "SIGHUP"}
                        for sig in records.get("signals_received", []):
                            if sig.get("signal_name") in interruption_signals:
                                self._outcome = "interrupted"
                                break
                except Exception as exc:
                    self._record_capture_error("signals", "finalization", exc)

            # Pre-teardown step 3: Record process exit code.
            if self.signal_capture:
                try:
                    if exc_val is not None and isinstance(exc_val, SystemExit):
                        code = exc_val.code
                        if isinstance(code, bool):
                            self.signal_capture.record_exit_code(int(code))
                        elif isinstance(code, int):
                            self.signal_capture.record_exit_code(code)
                        elif code is None:
                            self.signal_capture.record_exit_code(0)
                        else:
                            self.signal_capture.record_exit_code(1)
                    elif self._outcome == "completed":
                        if getattr(self, "_stop_anchor", None) is not None:
                            self.signal_capture.record_exit_code(0)
                        else:
                            existing_code = self.signal_capture.get_records().get(
                                "exit_code"
                            )
                            if existing_code is None:
                                evidence, ev_code = (
                                    self.signal_capture.main_frame_exit_evidence()
                                    if hasattr(
                                        self.signal_capture, "main_frame_exit_evidence"
                                    )
                                    else ("unknown", None)
                                )
                                if evidence == "returned":
                                    self.signal_capture.record_exit_code(0)
                                elif evidence == "raised" and ev_code is not None:
                                    self.signal_capture.record_exit_code(ev_code)
                                    if ev_code != 0 and self._outcome == "completed":
                                        self._outcome = "failed"
                    elif self._outcome == "failed":
                        # Unhandled exception -- exit code will be 1
                        self.signal_capture.record_exit_code(1)
                except Exception as exc:
                    self._record_capture_error("signals", "finalization", exc)

            # Execute every teardown step independently.
            self._rollback_owned_hooks(stage="finalization")

            # Refresh and merge packages against current sys.modules after workload end
            # t2 is latched so late imports are captured without inflating workload time.
            self._refresh_packages_at_finalization()

            # Stamp initial pre-manifest finalization end anchor t3 so direct callers
            # of _finalize_state() have complete finalization timing before freezing.
            self._mark_finalization_end()
        finally:
            self._finalized = True
            done_evt = getattr(self, "_finalization_done", None)
            if done_evt is not None:
                done_evt.set()

    def _outcome_from_signal_capture(self) -> str:
        """Classify the run outcome from the recorded exit code and exception.

        ``KeyboardInterrupt`` maps to ``"interrupted"``; a non-zero exit code or
        any other recorded unhandled exception maps to ``"failed"``; otherwise
        (no record, or exit code 0) the run ``"completed"``.
        """
        sig_cap = getattr(self, "signal_capture", None)
        if sig_cap is None:
            return "completed"
        try:
            records = sig_cap.get_records()
            exc_type_name = None
            if hasattr(sig_cap, "exit_exception_type"):
                exc_type_name = sig_cap.exit_exception_type()
        except Exception as exc:
            self._record_capture_error("signals", "finalization", exc)
            return "completed"
        if exc_type_name == "KeyboardInterrupt":
            return "interrupted"
        code = records.get("exit_code")
        if isinstance(code, int) and code != 0:
            return "failed"
        if exc_type_name not in (None, "SystemExit"):
            return "failed"
        return "completed"

    def _refresh_packages_at_finalization(self) -> None:
        """Refresh and merge startup/finalization package snapshots safely."""
        try:
            from pubrun.config import _section
            pkg_mode = _section(_section(self.config, "capture"), "packages").get(
                "mode", "imported-only"
            )
            if pkg_mode == "off":
                self.packages_data = {"capture_state": {"status": "suppressed"}}
                return
            final_pkg = _call_get_packages(
                self.config,
                stage="final",
                include_transitive=(pkg_mode != "imported-transitive"),
            )
            self.packages_data = _get_dep("merge_package_snapshots")(
                getattr(self, "_startup_packages_data", None),
                final_pkg,
                config=self.config,
            )
            self._check_section_failed("packages", self.packages_data)
        except Exception as pkg_err:
            if hasattr(self, "_record_capture_error"):
                detail = self._record_capture_error("packages", "finalization", pkg_err)
            else:
                from pubrun.capture.redaction import format_safe_error_detail
                detail = format_safe_error_detail(pkg_err, getattr(self, "config", None))
                logging.getLogger("pubrun").warning(
                    "pubrun: packages capture failed (finalization): %s", detail
                )

            raw_startup = getattr(self, "_startup_packages_data", None)
            degraded: Dict[str, Any] = {}
            startup_cs: Dict[str, Any] = {}
            if isinstance(raw_startup, dict) and raw_startup:
                for key in ("mode", "snapshot_stage"):
                    if key in raw_startup:
                        degraded[key] = raw_startup[key]
                for list_key in ("records", "unresolved", "local_modules", "coverage_notes"):
                    val = raw_startup.get(list_key)
                    if isinstance(val, list):
                        degraded[list_key] = copy.deepcopy(val)
                raw_cs = raw_startup.get("capture_state")
                if isinstance(raw_cs, dict):
                    startup_cs = raw_cs

            startup_status = startup_cs.get("status")
            final_status = "failed" if startup_status == "failed" else "partial"

            warnings: list = []
            seen_w: set = set()
            for w in startup_cs.get("warnings") or ():
                w_str = str(w)
                if w_str and w_str not in seen_w:
                    seen_w.add(w_str)
                    warnings.append(w_str)
            safe_detail = (
                detail
                if isinstance(detail, str) and detail
                else "Package finalization refresh failed"
            )
            fin_warn = f"Finalization package refresh failed: {safe_detail}"
            if fin_warn not in seen_w:
                warnings.append(fin_warn)

            cs: Dict[str, Any] = {
                "status": final_status,
                "detail": safe_detail,
            }
            if warnings:
                cs["warnings"] = warnings
            degraded["capture_state"] = cs
            self.packages_data = degraded

    def _mark_finalization_end(self) -> None:
        """Record or refresh pre-manifest finalization anchor t3 until timing is frozen."""
        if (
            self._workload_end_mono is not None
            and not getattr(self, "_manifest_timing_frozen", False)
        ):
            self._finalize_end_mono = time.perf_counter()
            self.finalized_at_utc = time.time()

    def _build_timing_dict(self) -> Dict[str, Any]:
        """Compute the manifest timing section from monotonic deltas and UTC anchors."""
        start_mono = getattr(self, "_start_mono", None)
        workload_start_mono = getattr(self, "_workload_start_mono", None)
        workload_end_mono = getattr(self, "_workload_end_mono", None)
        finalize_end_mono = getattr(self, "_finalize_end_mono", None)

        startup_overhead: Optional[float] = None
        if start_mono is not None and workload_start_mono is not None:
            startup_overhead = max(0.0, workload_start_mono - start_mono)

        workload_seconds: Optional[float] = None
        if workload_start_mono is not None and workload_end_mono is not None:
            workload_seconds = max(0.0, workload_end_mono - workload_start_mono)

        finalization_overhead: Optional[float] = None
        if workload_end_mono is not None and finalize_end_mono is not None:
            finalization_overhead = max(0.0, finalize_end_mono - workload_end_mono)

        session_seconds: Optional[float] = None
        if start_mono is not None and finalize_end_mono is not None:
            session_seconds = max(0.0, finalize_end_mono - start_mono)

        is_ghost = (
            getattr(self, "_outcome", None) == "ghost"
            or (getattr(self, "_finalized", False) and workload_start_mono is None)
        )

        if is_ghost:
            capture_state: Dict[str, Any] = {
                "status": "partial",
                "detail": "ghost mode: startup did not complete",
            }
            duration_clock: Optional[str] = None
            elapsed_basis: Optional[str] = None
            elapsed_seconds: Optional[float] = None
        elif (
            getattr(self, "_finalized", False)
            and start_mono is not None
            and workload_start_mono is not None
            and workload_end_mono is not None
            and finalize_end_mono is not None
        ):
            capture_state = {"status": "complete"}
            duration_clock = "monotonic"
            elapsed_basis = "workload"
            elapsed_seconds = workload_seconds
        else:
            capture_state = {"status": "partial"}
            duration_clock = "monotonic"
            elapsed_basis = "workload"
            elapsed_seconds = None

        return {
            "started_at_utc": self.started_at_utc,
            "workload_started_at_utc": getattr(self, "workload_started_at_utc", None),
            "ended_at_utc": self.ended_at_utc,
            "finalized_at_utc": getattr(self, "finalized_at_utc", None),
            "elapsed_seconds": elapsed_seconds,
            "workload_seconds": workload_seconds,
            "startup_overhead_seconds": startup_overhead,
            "finalization_overhead_seconds": finalization_overhead,
            "session_seconds": session_seconds,
            "hardware_wait_seconds": getattr(self, "_hardware_wait_seconds", None),
            "background_hardware_seconds": getattr(self, "_background_hardware_seconds", None),
            "duration_clock": duration_clock,
            "elapsed_basis": elapsed_basis,
            "interval_scope": "tracked_interval",
            "capture_state": capture_state,
        }

    def stop(self, outcome: str = "completed") -> None:
        """Stop tracking, finalize capture engines, and write artifacts.

        Decrements the reference count. Artifacts are written only when the
        count reaches zero.

        Args:
            outcome: Run outcome label: ``"completed"``, ``"interrupted"``, or
                ``"failed"`` (matching ``pubrun.core._classify_exit_outcome``).
                An inner ``stop(outcome="completed")`` while outer references
                remain does not record ``"completed"``. Once recorded, an
                outcome is replaced only by a higher-ranked one
                (``"completed"`` < ``"interrupted"`` < ``"failed"``), so
                ``"failed"`` is sticky and ``"ghost"`` is never replaced.

        Returns:
            None.

        Example:
            >>> run = pubrun.start()
            >>> run.stop(outcome="completed")
        """
        global _active_run
        from pubrun.core import _run_lock
        # Read t2 before waiting on _run_lock: the pubrun-hw refresh holds it
        # across a durable manifest write, which is pubrun overhead, not workload.
        stop_mono = time.perf_counter()
        stop_utc = time.time()
        if outcome == "completed" and sys.exc_info()[0] is None:
            sig_cap = getattr(self, "signal_capture", None)
            if sig_cap is not None and hasattr(sig_cap, "clear_stale_sys_exit"):
                try:
                    sig_cap.clear_stale_sys_exit()
                except Exception:
                    pass
        with _run_lock:
            remaining = getattr(self, "ref_count", 1) - 1
            if (
                not getattr(self, "_finalization_started", False)
                and not getattr(self, "_finalized", False)
                and self._outcome != "ghost"
            ):
                if not (remaining > 0 and outcome == "completed"):
                    current_rank = _OUTCOME_RANK.get(self._outcome)
                    new_rank = _OUTCOME_RANK.get(outcome)
                    if (
                        self._outcome in ("running", "unknown")
                        or (
                            current_rank is not None
                            and new_rank is not None
                            and new_rank > current_rank
                        )
                    ):
                        self._outcome = outcome
            self.ref_count = remaining
            if self.ref_count > 0:
                return  # Still referenced by an outer wrapper.
            if getattr(self, "_stop_anchor", None) is None:
                self._stop_anchor = (stop_mono, stop_utc)
            # Unpublish before finalizing so a concurrent start() never hands
            # out (and ref-counts) a run that is already tearing down (BUG-10).
            if _active_run is self:
                _active_run = None

        writer = getattr(self, "writer", None)
        try:
            self._finalize_state()
            if writer is not None:
                writer.write_artifacts()
        finally:
            if writer is None:
                try:
                    self._remove_lock_file()
                except Exception:
                    pass
            elif hasattr(writer, "unregister_atexit"):
                try:
                    writer.unregister_atexit()
                except Exception:
                    pass
            with _run_lock:
                if _active_run is self:
                    _active_run = None

    def _get_import_metadata(self) -> Dict[str, Any]:
        """Return import-mode provenance metadata for the manifest."""
        try:
            boot_mod: Any = sys.modules.get("pubrun._bootstrap")
            if boot_mod is None:
                from pubrun import _bootstrap as boot_mod
            return dict(boot_mod.get_import_metadata())
        except Exception:
            return {"selected_mode": None, "capture_state": {"status": "unavailable"}}

    def to_manifest_dict(self) -> Dict[str, Any]:
        """Build and return the complete ``manifest.json`` dictionary."""
        if getattr(self, "_finalized", False):
            if self._frozen_timing_dict is None:
                self._frozen_timing_dict = self._build_timing_dict()
                self._manifest_timing_frozen = True
            timing_dict = dict(self._frozen_timing_dict)
            if isinstance(timing_dict.get("capture_state"), dict):
                timing_dict["capture_state"] = dict(timing_dict["capture_state"])
        else:
            timing_dict = self._build_timing_dict()

        # Use saved records (captured before uninstall) if available; fall back to live.
        spy_records = getattr(self, "_saved_subprocess_records", None)
        if spy_records is None:
            if self._spying_subprocesses:
                try:
                    spy_records = list(_get_dep("SubprocessSpy").get_records())
                except Exception as exc:
                    self._record_capture_error("subprocesses", "runtime", exc)
                    spy_records = []
            else:
                spy_records = []
        manual_lock = getattr(self, "_manual_subproc_lock", None)
        try:
            if manual_lock is not None:
                with _get_dep("finalization_lock")(manual_lock, 0.25):
                    manual_records = list(getattr(self, "manual_subprocess_records", []))
            else:
                manual_records = list(getattr(self, "manual_subprocess_records", []))
        except Exception:
            manual_records = []
        subprocess_records = spy_records + manual_records

        __version__: str
        __commit__: Optional[str]
        try:
            if threading.current_thread() is not threading.main_thread():
                pubrun_mod: Any = sys.modules.get("pubrun")
                if pubrun_mod is None:
                    import pubrun as pubrun_mod
                __version__ = pubrun_mod.__version__
                __commit__ = pubrun_mod.__commit__
            else:
                from pubrun import __version__ as _pkg_version, __commit__ as _pkg_commit
                __version__ = _pkg_version
                __commit__ = _pkg_commit
        except ImportError:
            __version__ = "0.0.0+unknown"
            __commit__ = None

        data_files_lock = getattr(self, "_data_files_lock", None)
        if data_files_lock is not None:
            with _get_dep("finalization_lock")(data_files_lock, 0.25):
                raw_data_files = getattr(self, "data_files", None) or {}
                data_files_snapshot: Dict[str, Any] = {
                    "inputs": list(raw_data_files.get("inputs", [])),
                    "outputs": list(raw_data_files.get("outputs", [])),
                    "mixed": list(raw_data_files.get("mixed", [])),
                }
                data_files_truncated = raw_data_files.get("records_truncated", 0)
        else:
            raw_data_files = getattr(self, "data_files", None) or {}
            data_files_snapshot = {
                "inputs": list(raw_data_files.get("inputs", [])),
                "outputs": list(raw_data_files.get("outputs", [])),
                "mixed": list(raw_data_files.get("mixed", [])),
            }
            data_files_truncated = raw_data_files.get("records_truncated", 0)
        if (
            isinstance(data_files_truncated, int)
            and not isinstance(data_files_truncated, bool)
            and data_files_truncated > 0
        ):
            data_files_snapshot["records_truncated"] = int(data_files_truncated)
        file_io_budget = getattr(self, "_file_io_budget", None)
        if file_io_budget is not None:
            try:
                data_files_snapshot["hashing_summary"] = file_io_budget.to_summary_dict()
            except Exception:
                pass

        # Evaluate dynamic providers safely (preferring snapshotted data when present
        # so failed sections never falsely report "suppressed").
        resources_data = getattr(self, "resources_data", None)
        if resources_data is not None:
            resources_section = resources_data
        elif self.resource_watcher is not None:
            try:
                resources_section = self.resource_watcher.to_manifest_dict()
            except Exception as exc:
                detail = self._record_capture_error("resources", "runtime", exc)
                resources_section = {"capture_state": {"status": "failed", "detail": detail}}
        else:
            resources_section = {"capture_state": {"status": "suppressed"}}

        signals_data = getattr(self, "signals_data", None)
        if signals_data is not None:
            signals_section = signals_data
        elif self.signal_capture is not None:
            try:
                signals_section = self.signal_capture.get_records()
            except Exception as exc:
                detail = self._record_capture_error("signals", "runtime", exc)
                signals_section = {"capture_state": {"status": "failed", "detail": detail}}
        else:
            signals_section = {"capture_state": {"status": "suppressed"}}

        filesystem_section = getattr(self, "filesystem_data", {"capture_state": {"status": "suppressed"}})

        # Snapshot error state atomically under _errors_lock to prevent concurrent
        # iteration races with the background hardware thread.
        errors_lock = getattr(self, "_errors_lock", None)
        if errors_lock is not None:
            with _get_dep("finalization_lock")(errors_lock, 0.25):
                errors_copy = [dict(rec) for rec in list(getattr(self, "_capture_errors", []))]
                truncated = getattr(self, "_capture_errors_truncated", 0)
                failed_sections = set(getattr(self, "_failed_sections", set()))
        else:
            errors_copy = [dict(rec) for rec in getattr(self, "_capture_errors", [])]
            truncated = getattr(self, "_capture_errors_truncated", 0)
            failed_sections = set(getattr(self, "_failed_sections", set()))

        errors_section: Dict[str, Any] = {
            "records": errors_copy,
            "capture_state": (
                {
                    "status": "partial",
                    "detail": f"{truncated} additional capture error(s) omitted",
                }
                if truncated > 0
                else {"status": "complete"}
            ),
        }

        # Aggregate failed sections from both recorded exceptions and any section
        # dict returning capture_state.status == "failed" on its own.
        all_failed = set(failed_sections)
        section_entries = (
            ("invocation", self.invocation_data),
            ("console", self.console_data),
            ("process", self.process_data),
            ("python", self.python_data),
            ("packages", self.packages_data),
            ("environment", self.environment_data),
            ("git", self.git_data),
            ("hardware", self.hardware_data),
            ("host", self.host_data),
            ("filesystem", filesystem_section),
            ("resources", resources_section),
            ("signals", signals_section),
        )
        for sec_name, sec_val in section_entries:
            if isinstance(sec_val, dict):
                cs = sec_val.get("capture_state")
                if isinstance(cs, dict) and cs.get("status") == "failed":
                    all_failed.add(sec_name)

        if all_failed:
            capture_state: Dict[str, Any] = {
                "status": "partial",
                "detail": f"capture degraded in: {', '.join(sorted(all_failed))}",
            }
        else:
            capture_state = {"status": "complete"}

        config_mod: Any = sys.modules.get("pubrun.config")
        if config_mod is None:
            from pubrun import config as config_mod
        _section = config_mod._section
        core_cfg = _section(self.config, "core")
        events_cfg = _section(self.config, "events")
        console_cfg = _section(self.config, "console")
        console_mod: Any = sys.modules.get("pubrun.capture.console")
        if console_mod is None:
            from pubrun.capture import console as console_mod
        normalized_console_mode = (
            console_mod._normalize_console_mode(
                console_cfg.get("capture_mode", "off"),
                ("off", "basic", "standard", "deep"),
            )
            or "off"
        )

        run_section: Dict[str, Any] = {
            "run_id": self.run_id,
            "library_version": __version__,
            "library_commit": __commit__,
            "capture_state": {"status": "complete"},
        }
        raw_group_id = getattr(self, "group_id", None)
        if not raw_group_id:
            cfg_group = core_cfg.get("group")
            if isinstance(cfg_group, str) and cfg_group.strip():
                raw_group_id = cfg_group.strip()
        if isinstance(raw_group_id, str) and raw_group_id:
            run_section["group_id"] = raw_group_id
        raw_run_label = getattr(self, "run_label", None)
        if not raw_run_label:
            raw_run_label = _sanitize_run_label(core_cfg.get("label"))
        if isinstance(raw_run_label, str) and raw_run_label:
            run_section["run_label"] = raw_run_label
        raw_parent_run_id = getattr(self, "parent_run_id", None)
        if isinstance(raw_parent_run_id, str) and raw_parent_run_id:
            run_section["parent_run_id"] = raw_parent_run_id

        manifest_out: Dict[str, Any] = {
            "schema_version": "1.0",
            "manifest_type": "pubrun-manifest",
            "meta_ref": core_cfg.get("meta_ref", None),
            "run": run_section,
            "timing": timing_dict,

            # Integrated Phase 3 sections
            "invocation": self.invocation_data,
            "console": self.console_data,
            "subprocesses": subprocess_records,

            "process": self.process_data,
            "python": self.python_data,
            "packages": self.packages_data,
            "environment": self.environment_data,
            "git": self.git_data,
            "errors": errors_section,

            "config": {
                "resolved_config_path": "config.resolved.json",
                "sources_path": None,
                "source_files": [],
                "notices": list(getattr(self, "config_notices", [])),
                "capture_state": {"status": "complete"}
            },

            "hardware": self.hardware_data,
            "host": self.host_data,
            "filesystem": filesystem_section,
            "resources": resources_section,

            "capture": {
                "output_base_dir": str(self.run_dir.parent),
                "run_dir": str(self.run_dir),
                "event_stream_enabled": events_cfg.get("enabled", False),
                "console_capture_mode": normalized_console_mode,
                # Definitive enable flags so `pubrun inspect` can distinguish "feature was
                # OFF" from "feature was on but produced no records" (empty subprocesses /
                # data_files lists are otherwise ambiguous). Additive; do not remove.
                "subprocesses_enabled": bool(
                    getattr(self, "_subprocesses_was_enabled", False)
                    or getattr(self, "_spying_subprocesses", False)
                ),
                "file_provenance_available": True,  # a run was active and pubrun.open is importable
                "capture_state": capture_state,
            },
            "signals": signals_section,

            "pubrun_imports": self._get_import_metadata(),
            "data_files": data_files_snapshot,

            "status": {
                "outcome": self._outcome,
                "capture_state": {"status": "complete"}
            }
        }
        sched_data = getattr(self, "scheduler_data", None)
        if isinstance(sched_data, dict):
            manifest_out["scheduler"] = sched_data

        metadata_snapshot: Dict[str, Any] = {}
        seeds_snapshot: List[Dict[str, Any]] = []
        user_records_lock = getattr(self, "_user_records_lock", None)
        try:
            if user_records_lock is not None:
                with _get_dep("finalization_lock")(user_records_lock, 0.25):
                    raw_meta = getattr(self, "user_metadata", None)
                    raw_seeds = getattr(self, "registered_seeds", None)
                    meta_copy = dict(raw_meta) if isinstance(raw_meta, dict) else {}
                    seeds_copy = list(raw_seeds) if isinstance(raw_seeds, list) else []
            else:
                raw_meta = getattr(self, "user_metadata", None)
                raw_seeds = getattr(self, "registered_seeds", None)
                meta_copy = dict(raw_meta) if isinstance(raw_meta, dict) else {}
                seeds_copy = list(raw_seeds) if isinstance(raw_seeds, list) else []
            if meta_copy:
                metadata_snapshot = copy.deepcopy(meta_copy)
            if seeds_copy:
                seeds_snapshot = [
                    copy.deepcopy(item) for item in seeds_copy if isinstance(item, dict)
                ]
        except Exception:
            metadata_snapshot = {}
            seeds_snapshot = []
        if metadata_snapshot:
            manifest_out["extensions"] = {"metadata": metadata_snapshot}
        if seeds_snapshot:
            manifest_out["determinism"] = {
                "registered_seeds": seeds_snapshot,
                "capture_state": {"status": "complete"},
            }
        return manifest_out
