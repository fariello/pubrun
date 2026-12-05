"""
pubrun status -- list and inspect runs.

Scans the configured output directory for run directories, classifies each
as completed/running/crashed, and renders tables or detailed views.
"""
import json
import math
import os
import re
import shutil
import stat
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, TextIO, Tuple, Union

from pubrun.capture.liveness import (
    get_cpu_percent,
    get_hostname,
    get_rss_bytes,
    is_same_process,
)
from pubrun._status_labels import (
    STATUS_BROKEN_PIPE,
    STATUS_COMPLETED,
    STATUS_CRASHED,
    STATUS_FAILED,
    STATUS_GHOST,
    STATUS_INTERRUPTED,
    STATUS_RUNNING,
    VALID_STATUSES,
)
from pubrun.config import _section, resolve_config
from pubrun.report.output import get_elapsed_format, get_group_arrays_mode, use_color, use_icons


# --------------------------------------------------------------------------
# Run classification
# --------------------------------------------------------------------------

_LOCK_FILENAME = ".pubrun.lock"

_VALID_STATUS_SET = frozenset(VALID_STATUSES)
_RECONCILIATION_TERMINAL_STATUSES = frozenset(
    (STATUS_COMPLETED, STATUS_FAILED, STATUS_INTERRUPTED, STATUS_CRASHED)
)


def _validate_status_tokens(tokens: List[str], *, flag_name: str = "--status") -> None:
    """Raise ValueError if any non-empty status token is not in VALID_STATUSES."""
    invalid = [t for t in tokens if t not in _VALID_STATUS_SET]
    if invalid:
        bad = ", ".join(repr(t) for t in invalid)
        valid_list = ", ".join(VALID_STATUSES)
        raise ValueError(
            f"Unknown status {bad} in {flag_name}. "
            f"Valid statuses are: {valid_list}."
        )


def _validate_limit(limit: Optional[int]) -> Optional[int]:
    """Validate limit is None or a non-negative integer (rejecting bool and < 0)."""
    if limit is None:
        return None
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 0:
        raise ValueError("limit must be a non-negative integer")
    return limit


def _as_float(value: Any) -> Optional[float]:
    """Coerce a value read from a manifest/lock JSON to a finite float, or None.

    Manifests and lock files can be truncated by a killed process, hand-edited,
    or produced by a different pubrun version, so a field that should be a POSIX
    epoch may arrive as a string, bool, None, NaN, or infinity. Routing every
    numeric timing field through this single choke point keeps all downstream
    arithmetic (elapsed = now - started_at, sorting, formatting) safe by
    construction. (IPD 20260705 EC-01/EC-02/EC-03.)
    """
    if isinstance(value, bool):  # bool is an int subclass; never a timestamp
        return None
    if isinstance(value, (int, float)):
        f = float(value)
        # Reject NaN / +-inf, which would crash datetime.fromtimestamp and
        # poison comparisons.
        if f != f or f in (float("inf"), float("-inf")):
            return None
        return f
    return None


_GENERIC_PARENT_DIRS = frozenset({
    "", ".", "..", "/", "\\", "src", "lib", "bin", "scripts",
    "site-packages", "dist-packages",
})


def _parent_dir_for_dunder_main(path_value: Any) -> Optional[str]:
    """Return a meaningful package/directory name for a ``.../<pkg>/__main__.py`` path."""
    if not isinstance(path_value, str) or not path_value:
        return None
    normalized = path_value.replace("\\", "/").rstrip("/")
    parts = [p for p in normalized.split("/") if p]
    if len(parts) < 2:
        return None
    if parts[-1] not in ("__main__.py", "__main__.pyw"):
        return None
    parent = parts[-2]
    if parent in _GENERIC_PARENT_DIRS:
        return None
    return parent


def _extract_module_from_rerun(rerun_command: Any) -> Optional[str]:
    """Extract ``<mod>`` from a module ``rerun_command`` (e.g. ``... python3 -m <mod> ...``)."""
    if not isinstance(rerun_command, str) or " -m " not in rerun_command:
        return None
    # Strip any leading `cd ... && ` or `cd ...\n` prefix before scanning argv tokens.
    cmd = rerun_command
    if "&&" in cmd:
        cmd = cmd.split("&&", 1)[1]
    elif "\n" in cmd:
        cmd = cmd.split("\n", 1)[1]
    try:
        import shlex
        tokens = shlex.split(cmd)
    except ValueError:
        tokens = cmd.split()
    for idx, tok in enumerate(tokens[:-1]):
        if tok == "-m":
            candidate = tokens[idx + 1]
            if candidate and not candidate.startswith("-"):
                return candidate
    return None


def _display_script_name(
    script_data: Dict[str, Any],
    argv: Any,
    entrypoint_type: Optional[str] = None,
    module_name: Optional[str] = None,
    rerun_command: Optional[str] = None,
    executable_data: Optional[Dict[str, Any]] = None,
) -> Optional[str]:
    """Derive a readable script/entrypoint label for status tables and summaries."""
    if entrypoint_type == "exec":
        if isinstance(executable_data, dict):
            raw_exec_base = executable_data.get("basename")
            if isinstance(raw_exec_base, str) and raw_exec_base.strip():
                return raw_exec_base.strip()
        if isinstance(argv, list) and argv and isinstance(argv[0], str) and argv[0].strip():
            fallback_name = Path(argv[0]).name.strip()
            if fallback_name:
                return fallback_name
        return None
    script_path = (
        script_data.get("path")
        or script_data.get("real_path")
        or (argv[0] if isinstance(argv, list) and argv and isinstance(argv[0], str) else None)
    )
    if entrypoint_type == "module":
        if isinstance(module_name, str) and module_name:
            return f"-m {module_name}"
        inferred_mod = _extract_module_from_rerun(rerun_command)
        if inferred_mod:
            return f"-m {inferred_mod}"
        if (
            isinstance(argv, list)
            and len(argv) > 1
            and argv[0] == "-m"
            and isinstance(argv[1], str)
            and argv[1]
        ):
            return f"-m {argv[1]}"
        parent = _parent_dir_for_dunder_main(script_path)
        if parent:
            return f"-m {parent}"
    if entrypoint_type == "notebook":
        return "<notebook>"
    basename = script_data.get("basename")
    if isinstance(basename, str) and basename:
        if basename in ("__main__.py", "__main__.pyw"):
            parent = _parent_dir_for_dunder_main(script_path)
            if parent:
                return f"{parent}/{basename}"
        return basename
    if isinstance(argv, list) and argv:
        argv0 = argv[0]
        if isinstance(argv0, str):
            if argv0 == "-c":
                return "<python -c>"
            if argv0 == "-":
                return "<stdin>"
            if argv0 == "":
                return "<interactive>"
            if argv0 == "-m" and len(argv) > 1 and isinstance(argv[1], str) and argv[1]:
                return f"-m {argv[1]}"
            parent = _parent_dir_for_dunder_main(argv0)
            if parent:
                return f"{parent}/{Path(argv0).name}"
            stem = Path(argv0).stem
            return stem if stem else Path(argv0).name
    if entrypoint_type == "interactive":
        return "<interactive>"
    return None


def _display_lock_script(
    raw_script: Any,
    sys_argv: Any,
    module_name: Optional[str] = None,
) -> Optional[str]:
    """Derive a readable script label from .pubrun.lock fields."""
    if isinstance(module_name, str) and module_name:
        return f"-m {module_name}"
    if isinstance(sys_argv, list) and sys_argv and isinstance(sys_argv[0], str):
        argv0 = sys_argv[0]
        if argv0 == "-c":
            return "<python -c>"
        if argv0 == "-":
            return "<stdin>"
        if argv0 == "":
            return "<interactive>"
        parent = _parent_dir_for_dunder_main(argv0)
        if parent:
            return f"{parent}/{Path(argv0).name}"
    if isinstance(raw_script, str) and raw_script:
        if raw_script in ("-c", "inline"):
            return "<python -c>"
        if raw_script in ("-", "stdin"):
            return "<stdin>"
        if raw_script == "interactive":
            return "<interactive>"
        return raw_script
    return None


def _as_int(value: Any) -> Optional[int]:
    """Coerce a value read from a manifest/lock JSON to an int, or None.

    Used for PID and exit-code fields, which must be integers before they reach
    ``os.kill``/liveness checks. (IPD 20260705 EC-01/EC-05.)
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        f = float(value)
        if f != f or f in (float("inf"), float("-inf")):
            return None
        return int(f)
    return None


def _lock_owner_alive(
    pid: int,
    started_at_utc: float,
    script: Optional[str],
    lock: Dict[str, Any],
) -> bool:
    """Return True if the lock's PID or (for exec wrappers) wrapper_pid is the same process."""
    if is_same_process(pid, started_at_utc, expected_script=script):
        return True
    if lock.get("exec_wrapper") is True:
        wrapper_pid = _as_int(lock.get("wrapper_pid"))
        if wrapper_pid is not None and wrapper_pid > 0 and wrapper_pid != pid:
            return is_same_process(wrapper_pid, started_at_utc, expected_script=script)
    return False


def _as_nonempty_str(value: Any) -> Optional[str]:
    """Return ``value`` if it is a non-empty string, else None."""
    return value if isinstance(value, str) and value else None


def _unwrap_hostname(value: Any) -> Optional[str]:
    """Return a non-empty hostname string from a plain string or legacy dict wrapper."""
    if isinstance(value, str):
        return value if value else None
    if isinstance(value, dict):
        rep = value.get("representation")
        if rep in (None, "plain"):
            raw = value.get("value")
            if isinstance(raw, str) and raw:
                return raw
    return None


def _as_signal_list(value: Any) -> List[Dict[str, Any]]:
    """Coerce a ``signals_received`` value to a list of dicts, dropping junk.

    A version-drifted or hand-edited manifest may store this as a non-list, or
    a list containing non-dict entries; iterating those with ``.get`` would
    raise. (IPD 20260705 EC-04.)
    """
    if not isinstance(value, list):
        return []
    return [s for s in value if isinstance(s, dict)]


def classify_timing_semantics(
    timing: Optional[Dict[str, Any]],
    *,
    status: Optional[str] = None,
) -> Dict[str, Any]:
    """Classify manifest or live-run timing metadata into explicit display semantics.

    Handles explicit monotonic fields, legacy v1.0 wall-clock manifests (without
    ``duration_clock`` or ``elapsed_basis``), live running estimates, crashed
    estimates, session totals, and incomplete or malformed timing dicts safely.
    """
    if not isinstance(timing, dict):
        timing = {}

    if status == STATUS_RUNNING:
        return {
            "duration_clock": "wall_clock_estimated",
            "elapsed_basis": "running_estimate",
            "interval_scope": "tracked_interval",
            "label": "Elapsed (running, wall-clock estimate)",
            "is_legacy": False,
            "is_incomplete": False,
        }

    raw_clock = timing.get("duration_clock")
    duration_clock: Optional[str] = (
        raw_clock if isinstance(raw_clock, str) and raw_clock else None
    )
    raw_basis = timing.get("elapsed_basis")
    elapsed_basis: Optional[str] = (
        raw_basis if isinstance(raw_basis, str) and raw_basis else None
    )

    workload_val = _as_float(timing.get("workload_seconds"))
    elapsed_val = _as_float(timing.get("elapsed_seconds"))

    is_legacy = False
    if duration_clock is None and elapsed_basis is None and elapsed_val is not None:
        duration_clock = "wall_clock"
        elapsed_basis = "wall_clock_legacy"
        is_legacy = True

    raw_scope = timing.get("interval_scope")
    interval_scope = (
        raw_scope if isinstance(raw_scope, str) and raw_scope else "tracked_interval"
    )

    has_duration = (workload_val is not None) or (elapsed_val is not None)
    is_incomplete = not has_duration

    if elapsed_basis == "workload" and duration_clock == "monotonic":
        label = "Tracked workload (monotonic)"
    elif elapsed_basis == "session" and duration_clock == "monotonic":
        label = "Tracked session (monotonic)"
    elif elapsed_basis == "session":
        label = "Tracked session"
    elif elapsed_basis == "crashed_estimate":
        label = "Estimated elapsed (crashed, wall-clock)"
    elif elapsed_basis == "wall_clock_legacy":
        label = "Elapsed (legacy wall-clock, includes capture)"
    else:
        label = "Elapsed"

    return {
        "duration_clock": duration_clock,
        "elapsed_basis": elapsed_basis,
        "interval_scope": interval_scope,
        "label": label,
        "is_legacy": is_legacy,
        "is_incomplete": is_incomplete,
    }


_ANSI_ESC_RE = re.compile(r"\x1b(?:\[[0-9;?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\))")
_VALID_SCHEDULER_KINDS = frozenset({"slurm", "pbs", "lsf", "sge", "unknown"})
_SLURM_LEGACY_KEYS = {
    "SLURM_JOB_ID": "job_id",
    "SLURM_ARRAY_JOB_ID": "array_job_id",
    "SLURM_ARRAY_TASK_ID": "array_task_id",
    "SLURM_JOB_NAME": "job_name",
    "SLURM_JOB_PARTITION": "partition",
}


def _sanitize_terminal_text(value: Optional[str]) -> str:
    """Strip ANSI escapes and ASCII control characters before terminal display."""
    if not isinstance(value, str) or not value:
        return ""
    cleaned = _ANSI_ESC_RE.sub("", value)
    cleaned = "".join(" " if (ord(ch) < 32 or ord(ch) == 127) else ch for ch in cleaned)
    return " ".join(cleaned.split())


def _plain_env_value(raw: Any) -> Optional[str]:
    """Extract a non-empty plain string from a legacy manifest environment value."""
    if isinstance(raw, str):
        s = raw.strip()
        return s if s else None
    if isinstance(raw, dict):
        if raw.get("representation") == "plain":
            v = raw.get("value")
            if isinstance(v, str) and v.strip():
                return v.strip()
    return None


def _extract_legacy_slurm_env(env_section: Any) -> Dict[str, str]:
    """Extract Slurm identifiers from manifest['environment']['variables'] (list or dict)."""
    if not isinstance(env_section, dict):
        return {}
    variables = env_section.get("variables")
    found: Dict[str, str] = {}
    if isinstance(variables, list):
        for entry in variables:
            if not isinstance(entry, dict):
                continue
            name = entry.get("name")
            if isinstance(name, str) and name in _SLURM_LEGACY_KEYS:
                val = _plain_env_value(entry.get("value"))
                if val is not None:
                    found[_SLURM_LEGACY_KEYS[name]] = val
    elif isinstance(variables, dict):
        for env_key, field_name in _SLURM_LEGACY_KEYS.items():
            if env_key in variables:
                val = _plain_env_value(variables.get(env_key))
                if val is not None:
                    found[field_name] = val
    if "job_id" in found or "array_job_id" in found:
        found["kind"] = "slurm"
        return found
    return {}


def _load_reconciliation_sidecar(run_dir: Path) -> Optional[Dict[str, Any]]:
    """Read and validate an immutable reconciliation.json sidecar strictly read-only.

    Rejects symlinked run directories and symlinked sidecar files, and validates
    required terminal reconciliation fields without raising on missing or invalid data.
    """
    try:
        if run_dir.is_symlink():
            return None
        sidecar_path = run_dir / "reconciliation.json"
        if sidecar_path.is_symlink() or not sidecar_path.is_file():
            return None
        with open(sidecar_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError, ValueError):
        return None

    if not isinstance(data, dict):
        return None
    if data.get("record_type") != "pubrun-reconciliation":
        return None
    if data.get("final") is not True:
        return None
    status = data.get("status")
    if not isinstance(status, str) or status not in _RECONCILIATION_TERMINAL_STATUSES:
        return None
    adapter = data.get("adapter")
    if not isinstance(adapter, str) or not adapter.strip():
        return None
    reason = data.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        return None
    if _as_float(data.get("reconciled_at_utc")) is None:
        return None
    return data


class RunInfo:
    """Lightweight descriptor for a single run directory."""

    def __init__(self, run_dir: Path, *, keep_manifest: bool = True) -> None:
        self.run_dir = run_dir
        self._keep_manifest = keep_manifest
        self.run_id: Optional[str] = None
        self.parent_run_id: Optional[str] = None
        self.entrypoint_type: Optional[str] = None
        self.script: Optional[str] = None
        self.args: Optional[str] = None  # Command-line arguments (after script name)
        self.status: str = STATUS_CRASHED  # default until proven otherwise
        self.exit_code: Optional[int] = None
        self.started_at_utc: Optional[float] = None
        self.ended_at_utc: Optional[float] = None
        self.elapsed: Optional[float] = None
        self.timing_semantics: Dict[str, Any] = classify_timing_semantics({})
        self.workload_seconds: Optional[float] = None
        self.startup_overhead_seconds: Optional[float] = None
        self.finalization_overhead_seconds: Optional[float] = None
        self.session_seconds: Optional[float] = None
        self.hardware_wait_seconds: Optional[float] = None
        self.background_hardware_seconds: Optional[float] = None
        self.pid: Optional[int] = None
        self.hostname: Optional[str] = None
        self.git_commit: Optional[str] = None
        self.cwd: Optional[str] = None
        self.outcome: Optional[str] = None

        # Scheduler and grouping metadata (Spec 86duv-tig80)
        self.scheduler_kind: Optional[str] = None
        self.job_id: Optional[str] = None
        self.array_job_id: Optional[str] = None
        self.array_task_id: Optional[str] = None
        self.job_name: Optional[str] = None
        self.partition: Optional[str] = None
        self.array_task_count: Optional[int] = None
        self.group_id: Optional[str] = None
        self.run_label: Optional[str] = None

        # Live process info (only for running)
        self.rss_bytes: Optional[int] = None
        self.cpu_percent: Optional[float] = None

        # Extra detail from manifest (for verbose/inspect)
        self.manifest: Optional[Dict[str, Any]] = None
        self.lock_data: Optional[Dict[str, Any]] = None
        self.has_manifest: bool = False
        self._event_count: Optional[int] = None
        self._console_log_size: Optional[int] = None
        self._artifact_sizes_pending: bool = False
        self.signals_received: Optional[List[Dict[str, Any]]] = None
        self.config_notices: List[Dict[str, Any]] = []

        # Read-only reconciliation sidecar metadata (reconciliation.json)
        self.reconciliation: Optional[Dict[str, Any]] = None
        self.reconciled: bool = False
        self.reconciliation_reason: Optional[str] = None
        self.reconciliation_adapter: Optional[str] = None

        if run_dir is not None:
            self._classify()

    def load_manifest(self) -> Optional[Dict[str, Any]]:
        """Return the manifest dict, reading manifest.json on demand without retaining it."""
        if self.manifest is not None:
            return self.manifest
        if self.run_dir is None:
            return None
        manifest_path = self.run_dir / "manifest.json"
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else None
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            return None

    @property
    def event_count(self) -> Optional[int]:
        """Estimated event count from ``events.jsonl``, populated lazily on first read."""
        if self._artifact_sizes_pending:
            self._populate_artifact_sizes()
        return self._event_count

    @event_count.setter
    def event_count(self, value: Optional[int]) -> None:
        self._artifact_sizes_pending = False
        self._event_count = value

    @property
    def console_log_size(self) -> Optional[int]:
        """Total byte size of console log files, populated lazily on first read."""
        if self._artifact_sizes_pending:
            self._populate_artifact_sizes()
        return self._console_log_size

    @console_log_size.setter
    def console_log_size(self, value: Optional[int]) -> None:
        self._artifact_sizes_pending = False
        self._console_log_size = value

    def _populate_artifact_sizes(self) -> None:
        """Populate event_count and console_log_size via O(1) os.stat() calls."""
        self._artifact_sizes_pending = False
        if self.run_dir is None:
            return
        events_path = self.run_dir / "events.jsonl"
        try:
            file_size = os.stat(events_path).st_size
            # Use 120 bytes per line as a fast O(1) estimate for JSONL event records.
            self._event_count = max(1, file_size // 120) if file_size > 0 else 0
        except OSError:
            pass

        split_total = 0
        found_split = False
        for log_name in ("stdout.log", "stderr.log"):
            try:
                split_total += os.stat(self.run_dir / log_name).st_size
                found_split = True
            except OSError:
                pass

        if found_split:
            self._console_log_size = split_total
        else:
            try:
                self._console_log_size = os.stat(self.run_dir / "console.log").st_size
            except OSError:
                pass

    @classmethod
    def _make_degraded(cls, run_dir: Path) -> Optional["RunInfo"]:
        """Build a RunInfo with only defaults + the directory, skipping the
        artifact-parsing that raised. Used as the scan_runs backstop so one
        unreadable run cannot crash the whole listing. (IPD 20260705 EC-01.)
        """
        try:
            info = cls(None)  # type: ignore[arg-type]  # skips _classify
            info.run_dir = run_dir
            info.status = STATUS_CRASHED
            try:
                info.run_id = run_dir.name.split("-")[-1]
            except Exception:
                pass
            try:
                info.has_manifest = (run_dir / "manifest.json").is_file()
            except OSError:
                info.has_manifest = False
            return info
        except Exception:
            return None

    def _enrich_from_manifest(self, manifest_path: Path) -> None:
        """Enrich a running/crashed run's metadata using the startup manifest."""
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return
            if self._keep_manifest:
                self.manifest = data

            git = _section(data, "git")
            if not self.git_commit:
                self.git_commit = _as_nonempty_str(git.get("commit"))

            host = _section(data, "host")
            unwrapped_host = _unwrap_hostname(host.get("hostname"))
            if unwrapped_host:
                self.hostname = unwrapped_host

            run_sec = _section(data, "run")
            if not self.group_id:
                raw_gid = run_sec.get("group_id")
                if isinstance(raw_gid, str) and raw_gid.strip():
                    self.group_id = raw_gid.strip()
            if not self.run_label:
                raw_label = run_sec.get("run_label")
                if isinstance(raw_label, str) and raw_label.strip():
                    self.run_label = raw_label.strip()
            if not self.parent_run_id:
                raw_parent_id = run_sec.get("parent_run_id")
                if isinstance(raw_parent_id, str) and raw_parent_id.strip():
                    self.parent_run_id = raw_parent_id.strip()
            if not self.entrypoint_type:
                raw_ep = _section(data, "invocation").get("entrypoint_type")
                if isinstance(raw_ep, str) and raw_ep.strip():
                    self.entrypoint_type = raw_ep.strip()
            self._apply_scheduler_from_manifest(data, only_if_missing=True)
        except Exception:
            pass

    def _apply_scheduler_dict(self, sched: Any, *, only_if_missing: bool = False) -> bool:
        """Populate scheduler fields from a manifest/lock scheduler dict."""
        if not isinstance(sched, dict):
            return False
        any_found = False
        raw_kind = sched.get("kind")
        if isinstance(raw_kind, str) and raw_kind.strip():
            if not only_if_missing or not self.scheduler_kind:
                self.scheduler_kind = raw_kind.strip()
            any_found = True
        for key, attr in (
            ("job_id", "job_id"),
            ("array_job_id", "array_job_id"),
            ("array_task_id", "array_task_id"),
            ("job_name", "job_name"),
            ("partition", "partition"),
        ):
            val = sched.get(key)
            if isinstance(val, str) and val.strip():
                if not only_if_missing or not getattr(self, attr, None):
                    setattr(self, attr, val.strip())
                any_found = True
        raw_cnt = _as_int(sched.get("array_task_count"))
        if raw_cnt is not None and raw_cnt >= 0:
            if not only_if_missing or self.array_task_count is None:
                self.array_task_count = raw_cnt
            any_found = True
        return any_found

    def _apply_scheduler_from_manifest(self, data: Dict[str, Any], *, only_if_missing: bool = False) -> None:
        sched = data.get("scheduler")
        if self._apply_scheduler_dict(sched, only_if_missing=only_if_missing):
            return
        legacy = _extract_legacy_slurm_env(data.get("environment"))
        if legacy:
            self._apply_scheduler_dict(legacy, only_if_missing=only_if_missing)

    def _classify(self) -> None:
        """Determine run status from artifacts on disk."""
        manifest_path = self.run_dir / "manifest.json"
        lock_path = self.run_dir / _LOCK_FILENAME

        has_manifest = manifest_path.is_file()
        self.has_manifest = has_manifest
        has_lock = lock_path.exists()

        if has_lock:
            loaded_terminal = False
            if has_manifest:
                # If manifest.json already carries a finalized terminal outcome
                # (e.g., process exited after atomic manifest write before lock
                # unlink, or a remote lock lingered), trust the manifest
                # whatever the lock's host or liveness.
                try:
                    with open(manifest_path, "r", encoding="utf-8") as f:
                        mdata = json.load(f)
                    if isinstance(mdata, dict):
                        m_outcome = (
                            mdata.get("status", {}).get("outcome")
                            if isinstance(mdata.get("status"), dict)
                            else None
                        )
                        if m_outcome in ("completed", "failed", "interrupted", "ghost"):
                            self._load_from_manifest(manifest_path)
                            loaded_terminal = True
                except Exception:
                    pass
            if not loaded_terminal:
                self._load_from_lock(lock_path)
                if has_manifest:
                    self._enrich_from_manifest(manifest_path)
        elif has_manifest:
            self._load_from_manifest(manifest_path)
        else:
            # No manifest, no lock -- parse what we can from directory name
            self._parse_dir_name()
            self.status = STATUS_CRASHED

        self._apply_reconciliation_sidecar()

    def _apply_reconciliation_sidecar(self) -> None:
        """Apply a valid immutable reconciliation.json sidecar to unfinalized runs."""
        if self.outcome in ("completed", "failed", "interrupted", "ghost"):
            return
        rec = _load_reconciliation_sidecar(self.run_dir)
        if rec is None:
            return

        was_running = self.status == STATUS_RUNNING
        self.reconciliation = rec
        self.reconciled = True
        self.reconciliation_adapter = rec["adapter"].strip()
        self.reconciliation_reason = rec["reason"].strip()
        self.status = rec["status"]

        if self.exit_code is None:
            raw_exit = rec.get("exit_code")
            if isinstance(raw_exit, int) and not isinstance(raw_exit, bool):
                self.exit_code = _as_int(raw_exit)

        if self.ended_at_utc is None:
            rec_ended = _as_float(rec.get("ended_at_utc"))
            if rec_ended is not None:
                self.ended_at_utc = rec_ended

        rec_elapsed_raw = _as_float(rec.get("elapsed_seconds"))
        rec_elapsed = (
            rec_elapsed_raw
            if (rec_elapsed_raw is not None and rec_elapsed_raw >= 0.0)
            else None
        )
        if rec_elapsed is not None:
            if self.elapsed is None or was_running:
                self.elapsed = rec_elapsed
        elif was_running:
            self.elapsed = None

        self.rss_bytes = None
        self.cpu_percent = None
        self.timing_semantics = classify_timing_semantics(
            {"elapsed_seconds": self.elapsed} if self.elapsed is not None else {},
            status=self.status,
        )

    def _received_sigpipe(self) -> bool:
        """Check if SIGPIPE was received during the run."""
        if not self.signals_received:
            return False
        return any(
            s.get("signal_name") == "SIGPIPE" or s.get("signal") == 13
            for s in self.signals_received
        )

    def _load_from_manifest(self, manifest_path: Path) -> None:
        """Load status from a completed run's manifest.json."""
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                self._parse_dir_name()
                self.status = STATUS_CRASHED
                self.timing_semantics = classify_timing_semantics({}, status=self.status)
                return
            if self._keep_manifest:
                self.manifest = data
            run_sec = _section(data, "run")
            self.run_id = _as_nonempty_str(run_sec.get("run_id"))
            raw_gid = run_sec.get("group_id")
            if isinstance(raw_gid, str) and raw_gid.strip():
                self.group_id = raw_gid.strip()
            raw_label = run_sec.get("run_label")
            if isinstance(raw_label, str) and raw_label.strip():
                self.run_label = raw_label.strip()
            raw_parent_id = run_sec.get("parent_run_id")
            if isinstance(raw_parent_id, str) and raw_parent_id.strip():
                self.parent_run_id = raw_parent_id.strip()
            self._apply_scheduler_from_manifest(data, only_if_missing=False)
            raw_outcome = _section(data, "status").get("outcome", "unknown")
            self.outcome = (
                raw_outcome if isinstance(raw_outcome, str) and raw_outcome else "unknown"
            )

            timing = _section(data, "timing")
            self.started_at_utc = _as_float(timing.get("started_at_utc"))
            self.ended_at_utc = _as_float(timing.get("ended_at_utc"))
            self.workload_seconds = _as_float(timing.get("workload_seconds"))
            self.startup_overhead_seconds = _as_float(timing.get("startup_overhead_seconds"))
            self.finalization_overhead_seconds = _as_float(
                timing.get("finalization_overhead_seconds")
            )
            self.session_seconds = _as_float(timing.get("session_seconds"))
            self.hardware_wait_seconds = _as_float(timing.get("hardware_wait_seconds"))
            self.background_hardware_seconds = _as_float(
                timing.get("background_hardware_seconds")
            )
            elapsed_raw = _as_float(timing.get("elapsed_seconds"))
            if timing.get("elapsed_basis") == "session" and elapsed_raw is not None:
                self.elapsed = elapsed_raw
            else:
                self.elapsed = (
                    self.workload_seconds
                    if self.workload_seconds is not None
                    else elapsed_raw
                )

            # Git
            git = _section(data, "git")
            self.git_commit = _as_nonempty_str(git.get("commit"))

            # Invocation
            invocation = _section(data, "invocation")
            script_data = _section(invocation, "script")
            executable_data = _section(invocation, "executable")
            argv = invocation.get("argv")
            entrypoint_type = invocation.get("entrypoint_type")
            if isinstance(entrypoint_type, str) and entrypoint_type.strip():
                self.entrypoint_type = entrypoint_type.strip()
            module_name = invocation.get("module_name") or invocation.get("module")
            rerun_command = invocation.get("rerun_command")
            self.script = _display_script_name(
                script_data,
                argv,
                entrypoint_type=entrypoint_type if isinstance(entrypoint_type, str) else None,
                module_name=module_name if isinstance(module_name, str) else None,
                rerun_command=rerun_command if isinstance(rerun_command, str) else None,
                executable_data=executable_data,
            )

            # Command-line arguments (and redacted inline code preview for `python -c`).
            # Coerce every element to str so a non-string entry cannot crash the join.
            cli_args: Optional[str] = None
            if isinstance(argv, list) and len(argv) > 1:
                if argv[0] == "-m" and len(argv) > 2:
                    cli_args = " ".join(str(a) for a in argv[2:])
                elif argv[0] != "-m":
                    cli_args = " ".join(str(a) for a in argv[1:])
            inline_code = invocation.get("inline_code")
            if isinstance(inline_code, str) and inline_code.strip():
                snippet = " ".join(inline_code.split())
                self.args = f"{snippet} -- {cli_args}" if cli_args else snippet
            elif cli_args:
                self.args = cli_args

            # Raw script name for live PID liveness verification (never the synthetic display label).
            raw_script_for_liveness: Optional[str] = None
            raw_basename = script_data.get("basename")
            exec_basename = executable_data.get("basename")
            if isinstance(raw_basename, str) and raw_basename:
                raw_script_for_liveness = raw_basename
            elif isinstance(exec_basename, str) and exec_basename.strip():
                raw_script_for_liveness = exec_basename.strip()
            elif isinstance(argv, list) and argv and isinstance(argv[0], str) and argv[0]:
                raw_script_for_liveness = argv[0]

            # Signals/exit
            signals = _section(data, "signals")
            self.exit_code = _as_int(signals.get("exit_code"))
            self.signals_received = _as_signal_list(signals.get("signals_received", []))

            # Non-disruptive config notices (e.g. deprecated core.profile)
            cfg = _section(data, "config")
            notices = cfg.get("notices", [])
            if isinstance(notices, list):
                self.config_notices = [n for n in notices if isinstance(n, dict)]

            # Process
            process = _section(data, "process")
            self.pid = _as_int(process.get("pid"))
            # host.hostname is ``string | null`` per the schema; older crash
            # closeouts wrote a ``{"representation": ..., "value": ...}`` dict.
            host = _section(data, "host")
            self.hostname = _unwrap_hostname(host.get("hostname"))

            # Status mapping
            if self.outcome == "failed":
                self.status = STATUS_FAILED
            elif self.outcome == "crashed":
                self.status = STATUS_CRASHED
            elif self.outcome == "interrupted":
                self.status = STATUS_INTERRUPTED
            elif self.outcome == "ghost":
                self.status = STATUS_GHOST
            elif self.outcome == "running":
                if (
                    (not self.hostname or self.hostname == get_hostname())
                    and self.pid
                    and self.pid > 0
                    and self.started_at_utc is not None
                    and is_same_process(
                        self.pid,
                        self.started_at_utc,
                        expected_script=raw_script_for_liveness,
                    )
                ):
                    self.status = STATUS_RUNNING
                    if self.elapsed is None:
                        self.elapsed = max(0.0, time.time() - self.started_at_utc)
                    self.rss_bytes = get_rss_bytes(self.pid)
                    self.cpu_percent = get_cpu_percent(self.pid)
                else:
                    self.status = STATUS_CRASHED
            elif self._received_sigpipe():
                self.status = STATUS_BROKEN_PIPE
            else:
                self.status = STATUS_COMPLETED

            self.timing_semantics = classify_timing_semantics(timing, status=self.status)
            self._artifact_sizes_pending = True

        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            self._parse_dir_name()
            self.status = STATUS_CRASHED
            self.timing_semantics = classify_timing_semantics({}, status=self.status)

    def _load_from_lock(self, lock_path: Path) -> None:
        """Load status from a lock file (in-progress or crashed)."""
        try:
            with open(lock_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                self._parse_dir_name()
                self.status = STATUS_CRASHED
                self.timing_semantics = classify_timing_semantics({}, status=self.status)
                return
            self.lock_data = data
            self.pid = _as_int(data.get("pid"))
            self.started_at_utc = _as_float(data.get("started_at_utc"))
            raw_lock_script = data.get("script")
            lock_mod = data.get("module_name")
            self.script = _display_lock_script(
                raw_lock_script,
                data.get("sys_argv"),
                module_name=lock_mod if isinstance(lock_mod, str) else None,
            )
            self.run_id = _as_nonempty_str(data.get("run_id"))
            self.hostname = _unwrap_hostname(data.get("hostname"))
            self.git_commit = _as_nonempty_str(data.get("git_commit"))
            self.cwd = _as_nonempty_str(data.get("cwd"))
            raw_gid = data.get("group_id")
            if isinstance(raw_gid, str) and raw_gid.strip():
                self.group_id = raw_gid.strip()
            raw_label = data.get("run_label")
            if isinstance(raw_label, str) and raw_label.strip():
                self.run_label = raw_label.strip()
            raw_parent_id = data.get("parent_run_id")
            if isinstance(raw_parent_id, str) and raw_parent_id.strip():
                self.parent_run_id = raw_parent_id.strip()
            if data.get("exec_wrapper") is True:
                self.entrypoint_type = "exec"
            self._apply_scheduler_dict(data.get("scheduler"), only_if_missing=False)

            # Command-line arguments (and redacted inline code preview) from lock file.
            # Coerce every element to str so a non-string entry cannot crash the join.
            argv = data.get("argv", [])
            cli_args = " ".join(str(a) for a in argv) if isinstance(argv, list) and argv else None
            inline_code = data.get("inline_code")
            if isinstance(inline_code, str) and inline_code.strip():
                snippet = " ".join(inline_code.split())
                self.args = f"{snippet} -- {cli_args}" if cli_args else snippet
            elif cli_args:
                self.args = cli_args

            # Determine if the process is still alive
            current_host = get_hostname()
            if self.hostname and self.hostname != current_host:
                # Different host -- can't verify PID liveness
                # If started more than 48 hours ago, assume crashed (stale lock from synced dir or dead node)
                if self.started_at_utc is not None:
                    age = time.time() - self.started_at_utc
                else:
                    try:
                        age = time.time() - lock_path.stat().st_mtime
                    except OSError:
                        age = 0.0
                if age > 172800:  # 48 hours
                    self.status = STATUS_CRASHED
                    self.elapsed = None
                else:
                    # Assume running (could be on a cluster node)
                    self.status = STATUS_RUNNING
                    self.elapsed = (
                        max(0.0, time.time() - self.started_at_utc)
                        if self.started_at_utc is not None
                        else None
                    )
            elif self.pid and self.started_at_utc is not None:
                expected_script = raw_lock_script if isinstance(raw_lock_script, str) else None
                if _lock_owner_alive(self.pid, self.started_at_utc, expected_script, data):
                    self.status = STATUS_RUNNING
                    self.elapsed = max(0.0, time.time() - self.started_at_utc)
                    # Fetch live resource usage
                    self.rss_bytes = get_rss_bytes(self.pid)
                    self.cpu_percent = get_cpu_percent(self.pid)
                else:
                    self.status = STATUS_CRASHED
                    self.elapsed = None  # Unknown when it died
            else:
                self.status = STATUS_CRASHED

            self.timing_semantics = classify_timing_semantics({}, status=self.status)
            self._artifact_sizes_pending = True

        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
            self._parse_dir_name()
            self.status = STATUS_CRASHED
            self.timing_semantics = classify_timing_semantics({}, status=self.status)

    def _parse_dir_name(self) -> None:
        """Extract what we can from the directory name pattern:
        pubrun-<script>-<timestamp>-<pid>-<run_id>
        """
        parts = self.run_dir.name.split("-")
        # Minimum expected: pubrun-script-timestamp-pid-runid
        if len(parts) >= 5 and parts[0] == "pubrun":
            # The script name may itself contain hyphens; the last three parts
            # are always timestamp, pid, and run_id.
            self.script = "-".join(parts[1:-3])
            self.run_id = parts[-1]
            try:
                pid = int(parts[-2])
                # Only accept a plausible positive PID; a non-positive or absurd
                # value from a malformed dir name must not reach os.kill.
                self.pid = pid if pid > 0 else None
            except (ValueError, OverflowError):
                pass


_AGE_UNIT_DAYS = {
    "d": 1.0,
    "h": 1.0 / 24.0,
    "m": 1.0 / 1440.0,
    "s": 1.0 / 86400.0,
}


def _parse_older_than_days(older_than: Any) -> float:
    """Parse an age string ('7d', '24h', '30m', '90s', or bare days) into days.

    Raises ValueError for non-strings, empty strings, unknown units, malformed
    numbers, negative values, NaN, and infinity.
    """
    if not isinstance(older_than, str):
        raise ValueError(
            f"Invalid --older-than value {older_than!r}: expected a string such as '7d', '24h', '30m', '90s', or '3'."
        )
    val = older_than.strip().lower()
    if not val:
        raise ValueError(
            "Invalid --older-than value '': expected an age such as '7d', '24h', '30m', '90s', or '3'."
        )
    factor = 1.0
    number = val
    if val[-1] in _AGE_UNIT_DAYS:
        factor = _AGE_UNIT_DAYS[val[-1]]
        number = val[:-1].strip()
    try:
        amount = float(number)
    except ValueError:
        raise ValueError(
            f"Invalid --older-than value {older_than!r}: use a number with an optional unit "
            f"d (days), h (hours), m (minutes), or s (seconds)."
        ) from None
    if not math.isfinite(amount):
        raise ValueError(f"Invalid --older-than value {older_than!r}: age must be a finite number.")
    if amount < 0:
        raise ValueError(f"Invalid --older-than value {older_than!r}: age must not be negative.")
    return amount * factor


def filter_runs(
    runs: List[RunInfo],
    filter_str: Optional[str] = None,
    status_filter: Optional[str] = None,
    limit: Optional[int] = None,
    older_than: Optional[str] = None,
    exit_code: Optional[int] = None,
    not_filter_str: Optional[str] = None,
    not_status_filter: Optional[str] = None,
    job_id: Optional[str] = None,
) -> List[RunInfo]:
    """Filter a list of runs by search pattern, status, job/group ID, age limit, limit count, and exit code."""
    _validate_limit(limit)

    # Validate status and age filter inputs before any early return (such as a blank job_id).
    allowed: Optional[List[str]] = None
    if status_filter:
        allowed = [s.strip().lower() for s in status_filter.split(",") if s.strip()]
        _validate_status_tokens(allowed, flag_name="--status")

    excluded: Optional[List[str]] = None
    if not_status_filter:
        excluded = [s.strip().lower() for s in not_status_filter.split(",") if s.strip()]
        _validate_status_tokens(excluded, flag_name="--not-status")

    older_than_days: Optional[float] = None
    if older_than is not None:
        older_than_days = _parse_older_than_days(older_than)

    # 0. Filter by scheduler job_id / array_job_id / group_id (exact match after trim)
    if job_id is not None:
        target_job = job_id.strip() if isinstance(job_id, str) else ""
        if not target_job:
            return []
        runs = [
            r for r in runs
            if (
                r.array_job_id == target_job
                or r.job_id == target_job
                or r.group_id == target_job
            )
        ]

    # 1. Filter by status (tokens already validated against VALID_STATUSES)
    if allowed is not None:
        if allowed:
            runs = [r for r in runs if r.status.lower() in allowed]
        else:
            runs = []

    # 1b. Exclude by status (tokens already validated against VALID_STATUSES)
    if excluded:
        runs = [r for r in runs if r.status.lower() not in excluded]

    # 2. Filter by search string/regex
    if filter_str:
        import re
        try:
            rx = re.compile(filter_str, re.IGNORECASE)
            runs = [r for r in runs if (
                (r.script and rx.search(r.script)) or
                (r.args and rx.search(r.args)) or
                (r.run_id and rx.search(r.run_id)) or
                (r.run_label and rx.search(r.run_label))
            )]
        except re.error:
            q = filter_str.lower()
            runs = [r for r in runs if (
                (r.script and q in r.script.lower()) or
                (r.args and q in r.args.lower()) or
                (r.run_id and q in r.run_id.lower()) or
                (r.run_label and q in r.run_label.lower())
            )]

    # 2b. Exclude by search string/regex
    if not_filter_str:
        import re
        try:
            rx = re.compile(not_filter_str, re.IGNORECASE)
            runs = [r for r in runs if not (
                (r.script and rx.search(r.script)) or
                (r.args and rx.search(r.args)) or
                (r.run_id and rx.search(r.run_id)) or
                (r.run_label and rx.search(r.run_label))
            )]
        except re.error:
            q = not_filter_str.lower()
            runs = [r for r in runs if not (
                (r.script and q in r.script.lower()) or
                (r.args and q in r.args.lower()) or
                (r.run_id and q in r.run_id.lower()) or
                (r.run_label and q in r.run_label.lower())
            )]

    # 3. Filter by age (older_than already validated and parsed above)
    if older_than_days is not None:
        now = time.time()
        filtered = []
        for r in runs:
            if r.started_at_utc is None:
                continue
            age_days = (now - r.started_at_utc) / 86400.0
            if age_days >= older_than_days:
                filtered.append(r)
        runs = filtered

    # 4. Filter by exit code
    if exit_code is not None:
        runs = [r for r in runs if r.exit_code == exit_code]

    # 5. Limit (fail closed: limit == 0 returns [])
    if limit is not None:
        if limit == 0:
            return []
        runs = runs[:limit]

    return runs


def _crash_invocation_argv(lock_data: Dict[str, Any]) -> List[str]:
    """Rebuild a full ``invocation.argv`` (script first) from lock file data.

    The lock's ``argv`` holds ``sys.argv[1:]`` while ``sys_argv`` holds the full
    ``sys.argv``. Older lock files lack ``sys_argv``, so the script name is
    prepended to ``argv`` unless ``argv`` already starts with it.
    """
    sys_argv = lock_data.get("sys_argv")
    if isinstance(sys_argv, list) and sys_argv:
        return [str(a) for a in sys_argv]
    raw_argv = lock_data.get("argv")
    argv = [str(a) for a in raw_argv] if isinstance(raw_argv, list) else []
    script = lock_data.get("script")
    if isinstance(script, str) and script:
        if argv and (argv[0] == script or Path(argv[0]).stem == script):
            return argv
        return [script] + argv
    return argv


def can_safely_auto_close_crashed_run(
    run_dir: Path, lock_data: Optional[Dict[str, Any]]
) -> bool:
    """Return True only when a crashed run can be safely auto-closed on disk.

    Refuses to auto-close when:
    - an immutable ``reconciliation.json`` sidecar (or symlink) is already present,
    - ``.pubrun.lock`` is missing or unreadable (e.g. concurrent startup write),
    - the lock belongs to a different host (cannot verify remote PID liveness;
      protects long-running >48h HPC compute-node jobs), or
    - the recorded local PID is still alive for this run.
    """
    reconciliation_path = run_dir / "reconciliation.json"
    if reconciliation_path.is_symlink() or reconciliation_path.exists():
        return False

    lock_path = run_dir / _LOCK_FILENAME
    if not lock_path.exists() or lock_path.is_symlink():
        return False

    disk_lock: Any = None
    try:
        with open(lock_path, "r", encoding="utf-8") as f:
            disk_lock = json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return False

    if not isinstance(disk_lock, dict):
        return False

    hostname = disk_lock.get("hostname")
    if isinstance(hostname, str) and hostname and hostname != get_hostname():
        return False

    pid = _as_int(disk_lock.get("pid"))
    started_at = _as_float(disk_lock.get("started_at_utc"))
    script = disk_lock.get("script")
    if not pid or pid <= 0 or started_at is None:
        return False

    return not _lock_owner_alive(
        pid,
        started_at,
        script if isinstance(script, str) else None,
        disk_lock,
    )


def close_out_crashed_run(run_dir: Path, lock_data: Optional[Dict[str, Any]]) -> None:
    """Close out a crashed run by updating/writing manifest.json and removing the lock file."""
    reconciliation_path = run_dir / "reconciliation.json"
    if reconciliation_path.is_symlink() or reconciliation_path.exists():
        return

    manifest_path = run_dir / "manifest.json"
    lock_path = run_dir / _LOCK_FILENAME

    # TOCTOU re-check: if a live local process still owns the lock, never touch
    # its lock or manifest.
    if lock_path.exists():
        try:
            with open(lock_path, "r", encoding="utf-8") as f:
                disk_lock = json.load(f)
            if isinstance(disk_lock, dict):
                l_host = disk_lock.get("hostname")
                l_pid = _as_int(disk_lock.get("pid"))
                l_start = _as_float(disk_lock.get("started_at_utc"))
                l_script = disk_lock.get("script")
                if (
                    (not l_host or l_host == get_hostname())
                    and l_pid
                    and l_pid > 0
                    and l_start is not None
                    and _lock_owner_alive(
                        l_pid,
                        l_start,
                        l_script if isinstance(l_script, str) else None,
                        disk_lock,
                    )
                ):
                    return
        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
            pass

    lock_data = lock_data or {}
    started_at = lock_data.get("started_at_utc")

    manifest = {}
    if manifest_path.exists():
        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                manifest = loaded
        except Exception:
            pass

    # If manifest.json already carries a finalized terminal outcome, never
    # overwrite it with "crashed" even if a stale .pubrun.lock lingered after
    # atomic manifest finalization. Remove only the stale lock if present.
    if manifest:
        existing_outcome = (
            manifest.get("status", {}).get("outcome")
            if isinstance(manifest.get("status"), dict)
            else None
        )
        if existing_outcome in ("completed", "failed", "interrupted", "ghost"):
            if lock_path.exists():
                try:
                    lock_path.unlink()
                except OSError:
                    pass
            return

    if not manifest:
        # Compile what we can into a schema-valid fallback manifest
        lock_hostname = lock_data.get("hostname")
        fallback_hostname = lock_hostname if isinstance(lock_hostname, str) and lock_hostname else None
        raw_run_id = lock_data.get("run_id")
        if isinstance(raw_run_id, str) and raw_run_id:
            fallback_run_id = raw_run_id
        else:
            parts = run_dir.name.split("-")
            if len(parts) >= 5 and parts[0] == "pubrun" and parts[-1]:
                fallback_run_id = parts[-1]
            else:
                fallback_run_id = "unknown"
        fallback_started_at = _as_float(started_at)
        if fallback_started_at is None:
            for probe in (lock_path, run_dir):
                try:
                    if probe.exists():
                        fallback_started_at = float(probe.stat().st_mtime)
                        break
                except OSError:
                    pass
        if fallback_started_at is None:
            fallback_started_at = time.time()
        raw_pid = _as_int(lock_data.get("pid"))
        fallback_pid = raw_pid if (raw_pid is not None and raw_pid >= 0) else None
        fallback_run_sec: Dict[str, Any] = {
            "run_id": fallback_run_id,
            "capture_state": {"status": "partial"},
        }
        raw_lock_gid = lock_data.get("group_id")
        if isinstance(raw_lock_gid, str) and raw_lock_gid.strip():
            fallback_run_sec["group_id"] = raw_lock_gid.strip()
        raw_lock_label = lock_data.get("run_label")
        if isinstance(raw_lock_label, str) and raw_lock_label.strip():
            fallback_run_sec["run_label"] = raw_lock_label.strip()
        raw_lock_parent = lock_data.get("parent_run_id")
        if isinstance(raw_lock_parent, str) and raw_lock_parent.strip():
            fallback_run_sec["parent_run_id"] = raw_lock_parent.strip()
        fallback_argv = _crash_invocation_argv(lock_data)
        raw_lock_script = lock_data.get("script")
        if lock_data.get("exec_wrapper"):
            exec_base = (
                Path(raw_lock_script).name
                if isinstance(raw_lock_script, str) and raw_lock_script.strip()
                else (
                    Path(fallback_argv[0]).name
                    if fallback_argv and isinstance(fallback_argv[0], str) and fallback_argv[0].strip()
                    else None
                )
            )
            fallback_invocation: Dict[str, Any] = {
                "entrypoint_type": "exec",
                "script": {},
                "executable": {
                    "basename": exec_base or None,
                    "capture_state": {"status": "partial"},
                },
                "argv": fallback_argv,
                "capture_state": {"status": "partial"},
            }
        else:
            fallback_invocation = {
                "script": {
                    "basename": Path(str(raw_lock_script)).name if isinstance(raw_lock_script, str) else None,
                } if isinstance(raw_lock_script, str) else {},
                "argv": fallback_argv,
                "capture_state": {"status": "partial"},
            }
        manifest = {
            "schema_version": "1.0",
            "manifest_type": "pubrun-manifest",
            "run": fallback_run_sec,
            "status": {
                "outcome": "crashed",
                "capture_state": {"status": "complete"},
            },
            "timing": {
                "started_at_utc": fallback_started_at,
                "ended_at_utc": None,
                "elapsed_seconds": None,
                "duration_clock": None,
                "elapsed_basis": None,
                "interval_scope": "tracked_interval",
                "capture_state": {"status": "partial"},
            },
            "capture": {
                "output_base_dir": None,
                "run_dir": str(run_dir),
                "capture_state": {"status": "unavailable"},
            },
            "process": {
                "pid": fallback_pid,
                "capture_state": {"status": "partial"},
            },
            "host": {
                "hostname": fallback_hostname,
                "capture_state": {"status": "partial"},
            },
            "invocation": fallback_invocation,
            "git": {
                "commit": lock_data.get("git_commit"),
                "capture_state": {"status": "partial"},
            }
        }
        raw_lock_sched = lock_data.get("scheduler")
        if isinstance(raw_lock_sched, dict):
            lk_kind = raw_lock_sched.get("kind")
            if isinstance(lk_kind, str) and lk_kind in _VALID_SCHEDULER_KINDS:
                preserved_sched: Dict[str, Any] = {"kind": lk_kind}
                for skey in ("job_id", "array_job_id", "array_task_id", "job_name", "partition"):
                    sval = raw_lock_sched.get(skey)
                    if isinstance(sval, str) and sval.strip():
                        preserved_sched[skey] = sval.strip()
                raw_cnt = _as_int(raw_lock_sched.get("array_task_count"))
                if raw_cnt is not None and raw_cnt >= 0:
                    preserved_sched["array_task_count"] = raw_cnt
                preserved_sched["capture_state"] = {"status": "partial"}
                manifest["scheduler"] = preserved_sched
    else:
        # Update status of existing manifest to crashed
        manifest["status"] = {
            "outcome": "crashed",
            "capture_state": {"status": "complete"},
        }

        # Estimate ended_at_utc from the latest modification time of regular
        # non-symlink run artifacts (logs, events, manifest, and lock).
        latest_mtime: Optional[float] = None
        for artifact_name in (
            "events.jsonl",
            "stdout.log",
            "stderr.log",
            "console.log",
            "manifest.json",
            _LOCK_FILENAME,
        ):
            artifact_path = run_dir / artifact_name
            try:
                st = os.lstat(artifact_path)
            except OSError:
                continue
            if stat.S_ISREG(st.st_mode) and math.isfinite(st.st_mtime):
                if latest_mtime is None or st.st_mtime > latest_mtime:
                    latest_mtime = float(st.st_mtime)

        raw_timing = manifest.get("timing")
        timing = raw_timing if isinstance(raw_timing, dict) else {}
        started_at_val = _as_float(timing.get("started_at_utc"))
        if started_at_val is None:
            started_at_val = _as_float(started_at)
        if started_at_val is not None:
            timing["started_at_utc"] = started_at_val
            if latest_mtime is not None and latest_mtime > started_at_val:
                timing["ended_at_utc"] = latest_mtime
                timing["elapsed_seconds"] = latest_mtime - started_at_val
                timing["duration_clock"] = "wall_clock_estimated"
                timing["elapsed_basis"] = "crashed_estimate"
            else:
                timing["ended_at_utc"] = None
                timing["elapsed_seconds"] = None
                timing["duration_clock"] = None
                timing["elapsed_basis"] = None
        else:
            fallback_start: Optional[float] = None
            for probe in (lock_path, run_dir):
                try:
                    if probe.exists():
                        fallback_start = float(probe.stat().st_mtime)
                        break
                except OSError:
                    pass
            if fallback_start is None:
                fallback_start = time.time()
            timing["started_at_utc"] = fallback_start
            timing["ended_at_utc"] = None
            timing["elapsed_seconds"] = None
            timing["duration_clock"] = None
            timing["elapsed_basis"] = None
        timing["interval_scope"] = "tracked_interval"
        timing["capture_state"] = {"status": "partial"}
        manifest["timing"] = timing

    try:
        from pubrun.writer import _atomic_json_write
        _atomic_json_write(manifest_path, manifest, durability="fsync")
        if lock_path.exists():
            lock_path.unlink()
        from pubrun.report import output as _out
        _out.info(f"Closed out crashed run '{run_dir.name}' (process dead). Updated manifest.json.")
    except Exception as e:
        print(f"Warning: Failed to close out crashed run '{run_dir.name}': {e}", file=sys.stderr)


# --------------------------------------------------------------------------
# Scanning
# --------------------------------------------------------------------------

def _resolve_output_dir(output_dir: Optional[Union[str, "os.PathLike[str]"]] = None) -> Path:
    """Resolve the runs output directory from an override, config, or ./runs."""
    if output_dir:
        raw = os.fspath(output_dir)
        return Path(os.path.expanduser(os.path.expandvars(raw)))
    config = resolve_config()
    base_str = _section(config, "core").get("output_dir", "")
    if isinstance(base_str, str) and base_str:
        return Path(os.path.expanduser(os.path.expandvars(base_str)))
    return Path.cwd() / "runs"


def scan_runs(
    output_dir: Optional[str] = None,
    *,
    keep_manifest: bool = True,
) -> List[RunInfo]:
    """Scan the output directory and return RunInfo for each run found.

    Args:
        output_dir: Override the configured output directory.  If None,
            uses the resolved config's ``[core].output_dir`` or ``./runs``.
        keep_manifest: When True (default), retain each run's parsed
            ``manifest.json`` dict on ``RunInfo.manifest`` for backward
            compatibility. When False, release the dict immediately after
            extracting summary fields (use ``RunInfo.load_manifest()`` to
            reload on demand).

    Returns:
        List of RunInfo objects, sorted by start time (most recent first).
    """
    base = _resolve_output_dir(output_dir)
    if not base.exists():
        return []

    runs: List[RunInfo] = []
    try:
        with os.scandir(base) as it:
            for entry in it:
                try:
                    if not entry.name.startswith("pubrun-"):
                        continue
                    if not entry.is_dir(follow_symlinks=False):
                        continue
                except OSError:
                    continue
                entry_path = Path(entry.path)
                try:
                    runs.append(RunInfo(entry_path, keep_manifest=keep_manifest))
                except Exception:
                    # Backstop: a single malformed/foreign run directory must never
                    # crash the whole listing. Numeric fields are coerced at the
                    # source (see _as_float/_as_int), but this guards any unforeseen
                    # bad field so the other runs still render. (IPD 20260705 EC-01.)
                    degraded = RunInfo._make_degraded(entry_path)
                    if degraded is not None:
                        runs.append(degraded)
    except OSError:
        return []

    # Sort by start time (most recent first), with None/non-numeric start last.
    runs.sort(key=lambda r: r.started_at_utc if isinstance(r.started_at_utc, (int, float)) else 0, reverse=True)
    return runs


class AmbiguousRunSelectorError(Exception):
    """A run selector matched multiple runs; refuse to guess.

    Carries either ``(by_recency, by_id)`` for recency-index vs exact-ID collisions
    or ``candidates`` for ambiguous ID-prefix / directory-substring matches.
    """

    def __init__(
        self,
        selector: str,
        by_recency: Optional[RunInfo] = None,
        by_id: Optional[RunInfo] = None,
        *,
        candidates: Optional[List[RunInfo]] = None,
    ) -> None:
        self.selector = selector
        self.by_recency = by_recency
        self.by_id = by_id
        if candidates is not None:
            self.candidates: List[RunInfo] = list(candidates)
        else:
            self.candidates = [c for c in (by_recency, by_id) if c is not None]

        if by_recency is not None and by_id is not None:
            msg = f"run selector {selector!r} is ambiguous (recency index vs run id)"
        else:
            ids = [c.run_id or c.run_dir.name for c in self.candidates]
            listed = ", ".join(ids[:10])
            if len(ids) > 10:
                listed += f", ... ({len(ids)} total)"
            msg = (
                f"run selector {selector!r} is ambiguous; "
                f"matched {len(self.candidates)} runs: {listed}"
            )
        super().__init__(msg)


def find_run(
    run_id_or_prefix: str,
    output_dir: Optional[str] = None,
    *,
    runs: Optional[List[RunInfo]] = None,
) -> Optional[RunInfo]:
    """Find a specific run by recency index, ID, ID prefix, or directory substring.

    Resolution order:
      1. A bare positive integer ``1 <= n <= len(all_runs)`` is a RECENCY INDEX
         (1 = most recent). If a run is literally named the exact integer and is
         not that recency entry, raise ``AmbiguousRunSelectorError``. Values above
         ``len(all_runs)`` fall through to ID/directory lookup.
      2. Exact/prefix match on ``run_id`` (unique match wins; multiple ambiguous
         matches raise ``AmbiguousRunSelectorError`` with ``candidates``).
      3. Directory-name substring match (unique match wins; multiple matches
         raise ``AmbiguousRunSelectorError`` with ``candidates``).

    Args:
        run_id_or_prefix: Recency index, full run ID, unique prefix, or directory substring.
        output_dir: Override the configured output directory.
        runs: Optional pre-scanned list of ``RunInfo`` objects to search without
            rescanning disk.

    Returns:
        RunInfo for the matched run, or None if not found.

    Raises:
        AmbiguousRunSelectorError: When the selector matches multiple runs.
    """
    sel = run_id_or_prefix.strip()
    if not sel:
        return None

    if runs is not None:
        all_runs = runs
    else:
        # Fast path for non-digit full run IDs (>= 8 chars): scan directory names
        # without opening every manifest.json, falling back to full scan if ambiguous
        # or if the run uses a custom directory name.
        if not (sel.isascii() and sel.isdigit()) and len(sel) >= 8:
            base = _resolve_output_dir(output_dir)
            if base.exists():
                suffix = "-" + sel
                suffix_matches: List[Path] = []
                substr_hits = 0
                try:
                    with os.scandir(base) as it:
                        for entry in it:
                            try:
                                if not entry.name.startswith("pubrun-"):
                                    continue
                                if not entry.is_dir(follow_symlinks=False):
                                    continue
                            except OSError:
                                continue
                            if sel in entry.name:
                                substr_hits += 1
                            if entry.name.endswith(suffix):
                                suffix_matches.append(Path(entry.path))
                except OSError:
                    suffix_matches = []
                if len(suffix_matches) == 1 and substr_hits == 1:
                    try:
                        candidate = RunInfo(suffix_matches[0], keep_manifest=False)
                        if candidate.run_id == sel:
                            return candidate
                    except Exception:
                        pass

        all_runs = scan_runs(output_dir, keep_manifest=False)

    # (1) Recency index: any bare positive integer 1 <= n <= len(all_runs) resolves
    # to all_runs[n - 1], with exact-ID collision guard.
    if sel.isascii() and sel.isdigit():
        try:
            n = int(sel)
        except ValueError:
            n = 0
        if n >= 1:
            by_recency = all_runs[n - 1] if n <= len(all_runs) else None
            exact_id = [r for r in all_runs if r.run_id == sel]
            other_exact = [r for r in exact_id if r is not by_recency]
            if by_recency is not None and other_exact:
                # One or more runs are literally named the same as the recency
                # index -> do not guess.
                raise AmbiguousRunSelectorError(
                    sel,
                    by_recency,
                    other_exact[0],
                    candidates=[by_recency, *other_exact],
                )
            if by_recency is not None:
                return by_recency
            # Out of range: fall through to id/dirname resolution.

    # (2) id / prefix match.
    matches = [r for r in all_runs if r.run_id and r.run_id.startswith(sel)]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        exact = [r for r in matches if r.run_id == sel]
        if len(exact) == 1:
            return exact[0]
        raise AmbiguousRunSelectorError(sel, None, None, candidates=matches)

    # (3) directory-name substring match.
    matches = [r for r in all_runs if sel in r.run_dir.name]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise AmbiguousRunSelectorError(sel, None, None, candidates=matches)
    return None


# --------------------------------------------------------------------------
# Formatting / rendering
# --------------------------------------------------------------------------

def _format_elapsed(seconds: Optional[float], fmt: str = "hms") -> str:
    """Format elapsed seconds according to ``fmt`` ('hms', 'units', or 'compact').

    - ``"hms"``: ``00:00:03``, ``03:44:59``, ``1d 03:44:59`` (default)
    - ``"units"``: ``00h00m03s``, ``03h44m59s``, ``1d 03h44m59s``
    - ``"compact"``: ``0s``, ``3s``, ``4m 12s``, ``3h 44m 59s``, ``1d 3h 44m 59s``
    """
    if (
        seconds is None
        or isinstance(seconds, bool)
        or not isinstance(seconds, (int, float))
        or not math.isfinite(seconds)
    ):
        return "unknown"

    is_negative = seconds < 0
    total_seconds = int(round(abs(seconds)))

    s = total_seconds % 60
    m = (total_seconds // 60) % 60
    h = total_seconds // 3600

    if fmt == "units":
        if h >= 24:
            days = h // 24
            hours = h % 24
            formatted = f"{days}d {hours:02d}h{m:02d}m{s:02d}s"
        else:
            formatted = f"{h:02d}h{m:02d}m{s:02d}s"
    elif fmt == "compact":
        if h >= 24:
            days = h // 24
            hours = h % 24
            formatted = f"{days}d {hours}h {m}m {s}s"
        elif h > 0:
            formatted = f"{h}h {m}m {s}s"
        elif m > 0:
            formatted = f"{m}m {s}s"
        else:
            formatted = f"{s}s"
    else:
        if h >= 24:
            days = h // 24
            hours = h % 24
            formatted = f"{days}d {hours:02d}:{m:02d}:{s:02d}"
        else:
            formatted = f"{h:02d}:{m:02d}:{s:02d}"

    return f"-{formatted}" if is_negative else formatted


def _style_elapsed(text: str, width: int, enabled: bool) -> str:
    """Right-align and two-tone style an elapsed string (numbers cyan, units plain, zero DIM)."""
    pad = " " * max(0, width - len(text))
    if not enabled:
        return f"{pad}{text}"
    if text == "unknown":
        return f"{pad}\033[90m{text}\033[0m"

    # Find the first non-zero digit so leading zero groups (e.g. "00:00:" or "00h00m")
    # stay muted gray while active digits stand out in cyan and unit letters stay regular.
    first_nz = -1
    for idx, ch in enumerate(text):
        if ch in "123456789":
            first_nz = idx
            break

    out: List[str] = [pad]
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch.isdigit():
            j = i
            while j < n and text[j].isdigit():
                j += 1
            digits = text[i:j]
            if first_nz == -1 or j <= first_nz:
                out.append(f"\033[90m{digits}\033[0m")
            else:
                out.append(f"\033[36m{digits}\033[0m")
            i = j
        elif ch == ":":
            if first_nz == -1 or i < first_nz:
                out.append("\033[90m:\033[0m")
            else:
                out.append(":")
            i += 1
        else:
            # Unit letters (d, h, m, s), spaces, and '-' stay regular foreground
            out.append(ch)
            i += 1
    return "".join(out)


def _format_duration_detail(seconds: Optional[float]) -> str:
    """Format a duration with millisecond visibility for sub-minute intervals."""
    val = _as_float(seconds)
    if val is None:
        return "unknown"
    clamped = max(0.0, val)
    if clamped < 60.0:
        return f"{clamped:.3f}s"
    return f"{_format_elapsed(clamped)} ({clamped:.1f}s)"


# Display timezone preference for the CLI render. Timestamps are always STORED
# as UTC epochs; this only controls how status/show/inspect render them. Local
# is the default (researchers reason in local time); `pubrun ... --utc` sets
# this True. Kept as a module flag so it does not have to thread through every
# render function signature (KISS). (IPD 20260705 EC-17.)
_DISPLAY_UTC = False


def set_display_utc(utc: bool) -> None:
    """Set the CLI timestamp display timezone (True = UTC, False = local)."""
    global _DISPLAY_UTC
    _DISPLAY_UTC = bool(utc)


def _format_timestamp(epoch: Optional[float], utc: Optional[bool] = None) -> str:
    """Format a POSIX timestamp for display.

    Timestamps are stored as UTC epochs. By default they render in the viewer's
    LOCAL time; when the ``--utc`` flag is set (via ``set_display_utc``) or
    ``utc=True`` is passed, they render UTC with a ``Z`` suffix. Any non-numeric
    / out-of-range epoch (from a malformed or foreign manifest) degrades to
    ``"-"`` rather than crashing the render. (IPD 20260705 EC-03/EC-17.)
    """
    if (
        epoch is None
        or isinstance(epoch, bool)
        or not isinstance(epoch, (int, float))
        or not math.isfinite(epoch)
    ):
        return "-"
    use_utc = _DISPLAY_UTC if utc is None else utc
    try:
        if use_utc:
            dt = datetime.fromtimestamp(epoch, tz=timezone.utc)
            return dt.strftime("%Y-%m-%d %H:%M") + "Z"
        dt = datetime.fromtimestamp(epoch)
        return dt.strftime("%Y-%m-%d %H:%M")
    except (ValueError, OverflowError, OSError):
        return "-"


def _format_bytes(nbytes: Optional[int]) -> str:
    """Format byte count as human-friendly string."""
    if nbytes is None:
        return "-"
    if nbytes < 1024:
        return f"{nbytes}B"
    elif nbytes < 1024 * 1024:
        return f"{nbytes / 1024:.0f}KB"
    elif nbytes < 1024 * 1024 * 1024:
        return f"{nbytes / (1024 * 1024):.1f}MB"
    else:
        return f"{nbytes / (1024 * 1024 * 1024):.2f}GB"


def _truncate(s: str, max_len: int, *, stream: Optional[TextIO] = None) -> str:
    """Truncate a string with ellipsis if too long, using ASCII '...' when needed."""
    if max_len <= 0:
        return ""
    if len(s) <= max_len:
        return s
    target = stream if stream is not None else sys.stdout
    encoding = getattr(target, "encoding", None) or "utf-8"
    try:
        "\u2026".encode(encoding)
        return s[:max_len - 1] + "\u2026"
    except (UnicodeEncodeError, LookupError):
        if max_len >= 3:
            return s[:max_len - 3] + "..."
        return s[:max_len]


def _get_terminal_width() -> int:
    """Get terminal width, with a sensible fallback."""
    try:
        return shutil.get_terminal_size().columns
    except (AttributeError, ValueError):
        return 80


_STATUS_ICONS = {
    STATUS_RUNNING: "\u25b6",      # ▶
    STATUS_COMPLETED: "\u2713",    # ✓
    STATUS_FAILED: "\u2717",       # ✗
    STATUS_CRASHED: "\u2716",      # ✖
    STATUS_INTERRUPTED: "\u25a0",  # ■
    STATUS_BROKEN_PIPE: "\u26a0",  # ⚠
    STATUS_GHOST: "\u25cb",        # ○
}

_STATUS_ANSI = {
    STATUS_COMPLETED: "\033[1;32m",   # bold green
    STATUS_FAILED: "\033[1;91m",      # bold bright red
    STATUS_INTERRUPTED: "\033[1;35m", # bold magenta
    STATUS_BROKEN_PIPE: "\033[1;33m", # bold yellow
    STATUS_RUNNING: "\033[1;93m",     # bold bright yellow
    STATUS_CRASHED: "\033[1;31m",     # bold red
    STATUS_GHOST: "\033[90m",         # gray
}


def _status_plain(status: str, *, icons: Optional[bool] = None) -> str:
    """Return the visible status text (with optional single-width Unicode icon, no ANSI)."""
    show_icons = use_icons(sys.stdout) if icons is None else bool(icons)
    if show_icons:
        icon = _STATUS_ICONS.get(status)
        if icon:
            return f"{icon} {status}"
    return status


def _status_marker(
    status: str,
    *,
    color: Optional[bool] = None,
    icons: Optional[bool] = None,
) -> str:
    """Return a colored/styled status string (with icon when enabled) for terminal output."""
    text = _status_plain(status, icons=icons)
    use_ansi = use_color(sys.stdout) if color is None else bool(color)
    if not use_ansi:
        return text
    code = _STATUS_ANSI.get(status, "")
    return f"{code}{text}\033[0m" if code else text


def _style(text: str, ansi: str, enabled: bool) -> str:
    return f"{ansi}{text}\033[0m" if (enabled and ansi) else text


def _style_exit_code(exit_str: str, exit_code: Optional[int], width: int, enabled: bool) -> str:
    padded = f"{exit_str:>{width}}"
    if not enabled or exit_code is None:
        return padded
    if exit_code == 0:
        return f"\033[32m{padded}\033[0m"
    return f"\033[1;91m{padded}\033[0m"


# --------------------------------------------------------------------------
# Public rendering functions
# --------------------------------------------------------------------------

_NO_RUNS_GUIDANCE = (
    "No runs found.\n"
    "  To start tracking: add 'import pubrun' to your script and run it normally,\n"
    "  run 'pubrun exec -- <command>' for any other program,\n"
    "  or run 'pubrun init' to create a .pubrun.toml configuration file."
)


def _render_summary(runs: List[RunInfo], *, color: Optional[bool] = None) -> str:
    """Render a 2-line summary: count, date range, status/exit frequencies."""
    from collections import Counter

    use_ansi = use_color(sys.stdout) if color is None else bool(color)
    show_icons = use_icons(sys.stdout)
    bold = "\033[1m" if use_ansi else ""
    bold_red = "\033[1;91m" if use_ansi else ""
    cyan = "\033[36m" if use_ansi else ""
    reset = "\033[0m" if use_ansi else ""

    count = len(runs)
    # Date range (runs are sorted most-recent-first)
    earliest = None
    latest = None
    for r in runs:
        if r.started_at_utc is not None:
            if earliest is None or r.started_at_utc < earliest:
                earliest = r.started_at_utc
            if latest is None or r.started_at_utc > latest:
                latest = r.started_at_utc

    date_range = ""
    if earliest is not None and latest is not None:
        date_range = (
            f" | {cyan}{_format_timestamp(earliest)}{reset} to "
            f"{cyan}{_format_timestamp(latest)}{reset}"
        )

    # Status frequencies (colored per status, with icon when enabled)
    statuses = Counter(r.status for r in runs)
    status_parts = [
        f"{bold}{c}{reset} {_status_marker(s, color=use_ansi, icons=show_icons)}"
        for s, c in statuses.most_common()
    ]
    status_str = ", ".join(status_parts)

    # Exit code frequencies (non-zero only, to keep it concise)
    exit_codes = Counter(r.exit_code for r in runs if r.exit_code is not None and r.exit_code != 0)
    exit_str = ""
    if exit_codes:
        exit_parts = [f"{bold_red}exit {code}{reset}: {c}" for code, c in exit_codes.most_common(5)]
        exit_str = " | " + ", ".join(exit_parts)

    line1 = f"{bold}{count} runs{reset}{date_range}"
    line2 = f"  {status_str}{exit_str}"
    return f"{line1}\n{line2}"


class ArrayGroup:
    """Aggregated rollup of runs sharing a Slurm array job ID or explicit group ID."""

    def __init__(self, kind: str, array_job_id: str, runs: List[RunInfo]) -> None:
        self.kind: str = kind
        self.array_job_id: str = array_job_id
        self.runs: List[RunInfo] = list(runs)

        job_name: Optional[str] = None
        for r in self.runs:
            if r.job_name:
                job_name = r.job_name
                break
        self.job_name: Optional[str] = job_name

        statuses: Dict[str, int] = {}
        commits_set: set = set()
        latest: Optional[float] = None
        max_elapsed: Optional[float] = None
        non_zero_exits = 0

        for r in self.runs:
            statuses[r.status] = statuses.get(r.status, 0) + 1
            if r.git_commit:
                commits_set.add(r.git_commit)
            if r.started_at_utc is not None:
                if latest is None or r.started_at_utc > latest:
                    latest = r.started_at_utc
            if r.elapsed is not None:
                if max_elapsed is None or r.elapsed > max_elapsed:
                    max_elapsed = r.elapsed
            if r.exit_code is not None and r.exit_code != 0:
                non_zero_exits += 1

        self.statuses: Dict[str, int] = statuses
        self.commits: List[str] = sorted(commits_set)
        self.latest_started_at_utc: Optional[float] = latest
        self.max_elapsed_seconds: Optional[float] = max_elapsed
        self.non_zero_exit_count: int = non_zero_exits

    @property
    def task_count(self) -> int:
        return len(self.runs)

    @property
    def started_at_utc(self) -> Optional[float]:
        return self.latest_started_at_utc

    def to_json_dict(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "array_job_id": self.array_job_id,
            "job_name": self.job_name,
            "task_count": self.task_count,
            "statuses": dict(self.statuses),
            "latest_started_at_utc": self.latest_started_at_utc,
            "max_elapsed_seconds": self.max_elapsed_seconds,
            "commits": list(self.commits),
        }


def _group_key_for_run(r: RunInfo) -> Optional[Tuple[str, str]]:
    if r.group_id:
        return ("group", r.group_id)
    if r.array_job_id:
        return (r.scheduler_kind or "slurm", r.array_job_id)
    return None


def group_array_runs(
    runs: List[RunInfo],
    *,
    mode: str = "auto",
) -> List[Union[ArrayGroup, RunInfo]]:
    """Collapse runs sharing ``group_id`` or ``(scheduler_kind, array_job_id)`` into ``ArrayGroup`` rows.

    - ``"never"``: returns all runs ungrouped.
    - ``"auto"``: collapses keys with >= 2 matching runs.
    - ``"always"``: collapses any run carrying a group or array ID (count >= 1).
    """
    if mode == "never" or not runs:
        return list(runs)

    min_count = 1 if mode == "always" else 2
    buckets: Dict[Tuple[str, str], List[RunInfo]] = {}
    standalone: List[RunInfo] = []
    for r in runs:
        key = _group_key_for_run(r)
        if key is None:
            standalone.append(r)
        else:
            buckets.setdefault(key, []).append(r)

    items: List[Union[ArrayGroup, RunInfo]] = list(standalone)
    for (kind, aid), members in buckets.items():
        if len(members) >= min_count:
            items.append(ArrayGroup(kind, aid, members))
        else:
            items.extend(members)

    def _item_sort_key(item: Union[ArrayGroup, RunInfo]) -> Tuple[int, float, str]:
        ts = item.started_at_utc
        if ts is None:
            return (1, 0.0, item.array_job_id if isinstance(item, ArrayGroup) else (item.run_id or ""))
        ident = item.array_job_id if isinstance(item, ArrayGroup) else (item.run_id or "")
        return (0, -float(ts), ident)

    items.sort(key=_item_sort_key)
    return items


def sort_job_tasks(runs: List[RunInfo]) -> List[RunInfo]:
    """Sort tasks for ``--job <ID>`` numerically by non-negative integer ``array_task_id`` ascending."""
    def _task_key(r: RunInfo) -> Tuple[int, int, float, str]:
        tid_raw = r.array_task_id
        ts = -(float(r.started_at_utc)) if r.started_at_utc is not None else 0.0
        if isinstance(tid_raw, str) and tid_raw.isascii() and tid_raw.isdigit():
            try:
                return (0, int(tid_raw), ts, r.run_id or "")
            except ValueError:
                pass
        return (1, 0, ts, r.run_id or "")

    return sorted(runs, key=_task_key)


_GROUP_STATUS_ORDER = (
    STATUS_COMPLETED,
    STATUS_RUNNING,
    STATUS_FAILED,
    STATUS_CRASHED,
    STATUS_INTERRUPTED,
    STATUS_BROKEN_PIPE,
    STATUS_GHOST,
)

_GROUP_STATUS_ICON = {
    STATUS_COMPLETED: ("\u2713", "\033[32m"),
    STATUS_RUNNING: ("\u25b6", "\033[1;33m"),
    STATUS_FAILED: ("\u2717", "\033[1;91m"),
    STATUS_CRASHED: ("\u2716", "\033[1;91m"),
    STATUS_INTERRUPTED: ("\u25a0", "\033[33m"),
    STATUS_BROKEN_PIPE: ("\u26a0", "\033[33m"),
    STATUS_GHOST: ("\u25cb", "\033[36m"),
}

_GROUP_STATUS_ASCII = {
    STATUS_COMPLETED: ("ok", "\033[32m"),
    STATUS_RUNNING: ("run", "\033[1;33m"),
    STATUS_FAILED: ("fail", "\033[1;91m"),
    STATUS_CRASHED: ("crash", "\033[1;91m"),
    STATUS_INTERRUPTED: ("int", "\033[33m"),
    STATUS_BROKEN_PIPE: ("pipe", "\033[33m"),
    STATUS_GHOST: ("ghost", "\033[36m"),
}


def _format_group_status(
    group: ArrayGroup, *, color: bool, icons: bool
) -> Tuple[str, str]:
    """Return ``(visible_plain, styled_text)`` for an ``ArrayGroup`` status summary."""
    table = _GROUP_STATUS_ICON if icons else _GROUP_STATUS_ASCII
    ordered_keys = [s for s in _GROUP_STATUS_ORDER if s in group.statuses]
    for s in sorted(group.statuses):
        if s not in ordered_keys:
            ordered_keys.append(s)

    plain_parts: List[str] = []
    styled_parts: List[str] = []
    for st in ordered_keys:
        cnt = group.statuses[st]
        token, ansi = table.get(st, (st, ""))
        piece = f"{cnt} {token}"
        plain_parts.append(piece)
        styled_parts.append(_style(piece, ansi, color) if ansi else piece)

    return ", ".join(plain_parts), ", ".join(styled_parts)


def _format_group_script_label(group: ArrayGroup, max_len: Optional[int] = None) -> str:
    scripts = [r.script or "-" for r in group.runs]
    unique_scripts: List[str] = []
    for s in scripts:
        if s not in unique_scripts:
            unique_scripts.append(s)
    n_tasks = group.task_count
    noun = "task" if n_tasks == 1 else "tasks"
    suffix = f" ({n_tasks} {noun})"
    if len(unique_scripts) == 1:
        base_script = unique_scripts[0]
        clean_jname = _sanitize_terminal_text(group.job_name)
        if clean_jname and clean_jname != base_script:
            prefix = f"{base_script} ({clean_jname})"
        else:
            prefix = base_script
    else:
        most_recent_script = scripts[0]
        extra = len(unique_scripts) - 1
        prefix = f"{most_recent_script} (+{extra} more)"
    full = f"{prefix}{suffix}"
    if max_len is not None and len(full) > max_len:
        budget = max_len - len(suffix)
        if budget >= 4:
            return f"{_truncate(prefix, budget)}{suffix}"
        return _truncate(full, max_len)
    return full


def _format_scheduler_detail(r: RunInfo) -> Optional[str]:
    """Build a sanitized single-line Scheduler detail summary for `-v` / inspect."""
    parts: List[str] = []
    if r.scheduler_kind:
        parts.append(_sanitize_terminal_text(r.scheduler_kind))
    if r.job_id:
        parts.append(f"job={_sanitize_terminal_text(r.job_id)}")
    if r.array_job_id:
        aid = _sanitize_terminal_text(r.array_job_id)
        if r.array_task_id:
            tid = _sanitize_terminal_text(r.array_task_id)
            parts.append(f"array={aid}[{tid}]")
        else:
            parts.append(f"array={aid}")
    if r.job_name:
        parts.append(f"name={_sanitize_terminal_text(r.job_name)}")
    if r.partition:
        parts.append(f"partition={_sanitize_terminal_text(r.partition)}")
    if r.group_id:
        parts.append(f"group={_sanitize_terminal_text(r.group_id)}")
    return " ".join(p for p in parts if p) if parts else None


def _render_compact_table_lines(
    runs: List[RunInfo],
    all_runs: Optional[List[RunInfo]],
    *,
    use_ansi: bool,
    show_icons: bool,
    term_width: int,
    elapsed_fmt: str,
    items: Optional[List[Union[ArrayGroup, RunInfo]]] = None,
    show_task_col: bool = False,
) -> Tuple[List[str], Optional[str]]:
    """Render compact status table header, rule, and rows (supporting rollups and TASK column).

    Returns ``(lines, first_array_id)`` where ``first_array_id`` is the sanitized ID of the
    first ``ArrayGroup`` rendered (or ``None`` if no rollup rows were rendered).
    """
    display_items: List[Union[ArrayGroup, RunInfo]] = (
        list(items) if items is not None else list(runs)
    )
    has_groups = any(isinstance(it, ArrayGroup) for it in display_items)

    recency_of = {}
    _order = all_runs if all_runs is not None else runs
    for i, r in enumerate(_order, start=1):
        recency_of[id(r)] = i

    num_w = max(3 if has_groups else 2, len(str(len(_order))))
    idx_width = num_w + 2

    # Compute dynamic RUN ID width (8..16) so 8-10 digit Slurm job IDs are never truncated
    raw_ids: List[str] = []
    for it in display_items:
        if isinstance(it, ArrayGroup):
            raw_ids.append(_sanitize_terminal_text(it.array_job_id) or "-")
        else:
            raw_ids.append((it.run_id or "-")[:8])
    run_id_w = max(8, min(16, max((len(s) for s in raw_ids), default=8)))
    run_id_col_w = run_id_w + 2

    # Optional TASK column for --job drill-down
    task_strs: List[str] = []
    task_w = 0
    if show_task_col:
        for it in display_items:
            if isinstance(it, RunInfo) and it.array_task_id:
                task_strs.append(_sanitize_terminal_text(it.array_task_id) or "-")
            else:
                task_strs.append("-")
        task_w = max(4, max((len(t) for t in task_strs), default=4))
    task_col_w = (task_w + 2) if show_task_col else 0

    show_commit = term_width >= 76

    # Pre-compute status, exit, and elapsed visible strings for exact alignment
    status_pairs: List[Tuple[str, str]] = []
    exit_strs: List[str] = []
    elapsed_vals: List[str] = []
    for it in display_items:
        if isinstance(it, ArrayGroup):
            st_plain, st_styled = _format_group_status(it, color=use_ansi, icons=show_icons)
            status_pairs.append((st_plain, st_styled))
            exit_strs.append(f"{it.non_zero_exit_count}!" if it.non_zero_exit_count > 0 else "-")
            elapsed_vals.append(_format_elapsed(it.max_elapsed_seconds, fmt=elapsed_fmt))
        else:
            st_plain = _status_plain(it.status, icons=show_icons)
            st_styled = _status_marker(it.status, color=use_ansi, icons=show_icons)
            status_pairs.append((st_plain, st_styled))
            exit_strs.append(str(it.exit_code) if it.exit_code is not None else "-")
            elapsed_vals.append(_format_elapsed(it.elapsed, fmt=elapsed_fmt))

    base_status_w = 14 if show_icons else 12
    status_w = max(base_status_w, max((len(p) + 2 for p, _s in status_pairs), default=base_status_w))
    exit_w = max(4, max((len(e) for e in exit_strs), default=4))
    elapsed_w = max(8, max((len(e) for e in elapsed_vals), default=8))

    fixed_width = (
        idx_width
        + run_id_col_w
        + task_col_w
        + (9 if show_commit else 0)
        + 18
        + status_w
        + (exit_w + 2)
        + elapsed_w
    )
    available = term_width - fixed_width
    min_script_w = 18 if has_groups else 8
    script_max = max(min_script_w, min(max(available, min_script_w), int(term_width * 0.45)))

    task_hdr = f"{'TASK':>{task_w}}  " if show_task_col else ""
    commit_hdr = f"{'COMMIT':<9}" if show_commit else ""
    hdr_plain = (
        f"{'#':>{num_w}}  "
        f"{'RUN ID':<{run_id_w}}  "
        f"{task_hdr}"
        f"{'SCRIPT':<{script_max}}"
        f"{commit_hdr}"
        f"{'STARTED':<18}"
        f"{'STATUS':<{status_w}}"
        f"{'EXIT':>{exit_w}}  "
        f"{'ELAPSED':>{elapsed_w}}"
    )
    rule_plain = "-" * min(len(hdr_plain), max(term_width, len(hdr_plain)))
    lines = [
        _style(hdr_plain, "\033[1;36m", use_ansi),
        _style(rule_plain, "\033[36m", use_ansi),
    ]

    first_array_id: Optional[str] = None
    for row_idx, (it, id_raw, (st_plain, st_styled), exit_str, elapsed) in enumerate(
        zip(display_items, raw_ids, status_pairs, exit_strs, elapsed_vals)
    ):
        if isinstance(it, ArrayGroup):
            clean_aid = _sanitize_terminal_text(it.array_job_id) or "-"
            if first_array_id is None:
                first_array_id = clean_aid
            idx_cell = _style(f"{'arr':>{num_w}}", "\033[1;36m", use_ansi) + "  "
            id_disp = _truncate(id_raw, run_id_w)
            run_id_cell = _style(f"{id_disp:<{run_id_w}}", "\033[1;36m", use_ansi) + "  "
            task_cell = f"{'-':>{task_w}}  " if show_task_col else ""

            script_plain = _format_group_script_label(it, max_len=script_max - 2)
            script_pad = " " * max(0, script_max - len(script_plain))
            script_cell = f"{script_plain}{script_pad}"

            if show_commit:
                if len(it.commits) == 1:
                    c_raw = it.commits[0][:7]
                    commit_cell = _style(f"{c_raw:<7}", "\033[94m", use_ansi) + "  "
                elif len(it.commits) > 1:
                    commit_cell = _style(f"{'mixed':<7}", "\033[33m", use_ansi) + "  "
                else:
                    commit_cell = _style(f"{'-':<7}", "\033[94m", use_ansi) + "  "
            else:
                commit_cell = ""

            started = _format_timestamp(it.latest_started_at_utc)
            status_cell = st_styled + " " * max(1, status_w - len(st_plain))
            if it.non_zero_exit_count > 0:
                exit_cell = _style(f"{exit_str:>{exit_w}}", "\033[1;91m", use_ansi) + "  "
            else:
                exit_cell = f"{exit_str:>{exit_w}}  "
            elapsed_cell = _style_elapsed(elapsed, elapsed_w, use_ansi)
        else:
            idx = recency_of.get(id(it))
            idx_str = f"{idx}" if idx is not None else "-"
            idx_cell = _style(f"{idx_str:>{num_w}}", "\033[36m", use_ansi) + "  "
            run_id_cell = _style(f"{id_raw:<{run_id_w}}", "\033[1m", use_ansi) + "  "
            task_cell = (
                _style(f"{task_strs[row_idx]:>{task_w}}", "\033[36m", use_ansi) + "  "
                if show_task_col
                else ""
            )

            script_name = it.script or "-"
            if it.args:
                script_with_args = f"{script_name} {it.args}"
            else:
                script_with_args = script_name
            script_plain = _truncate(script_with_args, script_max - 2)
            script_pad = " " * max(0, script_max - len(script_plain))
            if use_ansi and script_name.startswith("<") and script_name.endswith(">"):
                if script_plain.startswith(script_name):
                    rest = script_plain[len(script_name):]
                    script_cell = f"\033[33m{script_name}\033[0m{rest}{script_pad}"
                else:
                    script_cell = f"\033[33m{script_plain}\033[0m{script_pad}"
            else:
                script_cell = f"{script_plain}{script_pad}"

            if show_commit:
                commit_raw = (it.git_commit or "-")[:7]
                commit_cell = _style(f"{commit_raw:<7}", "\033[94m", use_ansi) + "  "
            else:
                commit_cell = ""

            started = _format_timestamp(it.started_at_utc)
            status_cell = st_styled + " " * max(1, status_w - len(st_plain))
            exit_cell = _style_exit_code(exit_str, it.exit_code, exit_w, use_ansi) + "  "
            elapsed_cell = _style_elapsed(elapsed, elapsed_w, use_ansi)

        lines.append(
            f"{idx_cell}"
            f"{run_id_cell}"
            f"{task_cell}"
            f"{script_cell}"
            f"{commit_cell}"
            f"{started:<18}"
            f"{status_cell}"
            f"{exit_cell}"
            f"{elapsed_cell}"
        )

    return lines, first_array_id


def render_short_list(
    runs: List[RunInfo],
    all_runs: Optional[List[RunInfo]] = None,
    *,
    group_mode: str = "never",
    job_id: Optional[str] = None,
    display_limit: Optional[int] = None,
) -> str:
    """Render a compact table of runs (optionally grouped into Slurm array rollups or job drill-down).

    Args:
        runs: The runs to display in the table (may be filtered/limited).
        all_runs: The full unfiltered run set for recency indices and the summary line.
        group_mode: ``"never"`` (default for direct callers), ``"auto"``, or ``"always"``.
        job_id: When set, render an ungrouped ``--job <ID>`` drill-down with a ``TASK`` column.
        display_limit: Optional cap on top-level displayed rows (rollups + standalone runs).
    """
    _validate_limit(display_limit)
    if not runs:
        if job_id is not None:
            clean_jid = _sanitize_terminal_text(job_id) or job_id
            if all_runs:
                return f"0 of {len(all_runs)} runs matched job '{clean_jid}'."
            return _NO_RUNS_GUIDANCE
        if all_runs:
            return (
                f"0 of {len(all_runs)} runs matched the filter criteria. "
                "Run 'pubrun status' to list all runs."
            )
        return _NO_RUNS_GUIDANCE

    use_ansi = use_color(sys.stdout)
    show_icons = use_icons(sys.stdout)
    term_width = _get_terminal_width()
    elapsed_fmt = get_elapsed_format()

    lines: List[str] = []
    if job_id is not None:
        ordered_runs = sort_job_tasks(runs)
        if display_limit is not None:
            ordered_runs = [] if display_limit == 0 else ordered_runs[:display_limit]
        clean_jid = _sanitize_terminal_text(job_id) or job_id
        jname = next((_sanitize_terminal_text(r.job_name) for r in ordered_runs if r.job_name), "")
        name_part = f" ({jname})" if jname else ""
        hdr_line = f"Job {clean_jid}{name_part}: {len(ordered_runs)} task(s)"
        lines.append(_style(hdr_line, "\033[1;36m", use_ansi))
        table_lines, first_array_id = _render_compact_table_lines(
            ordered_runs,
            all_runs,
            use_ansi=use_ansi,
            show_icons=show_icons,
            term_width=term_width,
            elapsed_fmt=elapsed_fmt,
            show_task_col=True,
        )
        lines.extend(table_lines)
        shown_runs = ordered_runs
    else:
        items = group_array_runs(runs, mode=group_mode)
        if display_limit is not None:
            items = [] if display_limit == 0 else items[:display_limit]
        if not items:
            if all_runs:
                return (
                    f"0 of {len(all_runs)} runs matched the filter criteria. "
                    "Run 'pubrun status' to list all runs."
                )
            return _NO_RUNS_GUIDANCE
        table_lines, first_array_id = _render_compact_table_lines(
            runs,
            all_runs,
            use_ansi=use_ansi,
            show_icons=show_icons,
            term_width=term_width,
            elapsed_fmt=elapsed_fmt,
            items=items,
            show_task_col=False,
        )
        lines.extend(table_lines)
        shown_runs = []
        for it in items:
            if isinstance(it, ArrayGroup):
                shown_runs.extend(it.runs)
            else:
                shown_runs.append(it)

    # Append summary (based on full run set if provided)
    summary_runs = all_runs if all_runs is not None else runs
    lines.append("")
    summary = _render_summary(summary_runs, color=use_ansi)
    if all_runs is not None and len(all_runs) != len(shown_runs):
        summary += f" (showing {len(shown_runs)})"
    lines.append(summary)

    # Discovery hint for config notices
    notice_runs = sum(1 for r in shown_runs if getattr(r, "config_notices", None))
    if notice_runs:
        plural = "run has" if notice_runs == 1 else "runs have"
        warn_tag = _style("[WARN ]", "\033[1;33m", use_ansi)
        lines.append(
            f"{warn_tag} {notice_runs} {plural} config notices -- see `pubrun status <id>` "
            f"or `pubrun inspect`."
        )

    tip_prefix = _style("Tip:", "\033[1;36m", use_ansi)
    if first_array_id is not None:
        lines.append(
            f"{tip_prefix} pass --job {first_array_id} to inspect individual tasks in a scheduler array."
        )
    else:
        lines.append(
            f"{tip_prefix} pass a # index (e.g. 'pubrun show 1' or 'pubrun diff 1 2') to any command."
        )

    return "\n".join(lines)


def render_multi_root_short_list(
    root_runs: List[Tuple[Path, List[RunInfo], List[RunInfo]]],
    missing_roots: List[Path],
    *,
    fallback_notice: Optional[str] = None,
    verbose: bool = False,
    group_mode: str = "never",
    job_id: Optional[str] = None,
) -> str:
    """Render runs grouped by canonical run root directory (Spec ``86faj-yaw73``)."""
    use_ansi = use_color(sys.stdout)
    show_icons = use_icons(sys.stdout)
    term_width = _get_terminal_width()
    elapsed_fmt = get_elapsed_format()

    all_combined: List[RunInfo] = []
    matched_combined: List[RunInfo] = []
    non_empty: List[Tuple[Path, List[RunInfo], List[RunInfo]]] = []
    for root_path, matched, all_r in root_runs:
        all_combined.extend(all_r)
        matched_combined.extend(matched)
        if matched:
            non_empty.append((root_path, matched, all_r))

    def _root_sort_key(item: Tuple[Path, List[RunInfo], List[RunInfo]]) -> Tuple[float, str]:
        root_p, matched_r, _all_r = item
        latest = max((r.started_at_utc or 0.0) for r in matched_r)
        return (-float(latest), str(root_p))

    non_empty.sort(key=_root_sort_key)

    lines: List[str] = []
    if fallback_notice:
        info_tag = _style("[INFO ]", "\033[1;32m", use_ansi)
        lines.append(f"{info_tag} {fallback_notice}")
        lines.append("")

    first_array_id_any: Optional[str] = None
    if not matched_combined:
        if job_id is not None and all_combined:
            clean_jid = _sanitize_terminal_text(job_id) or job_id
            lines.append(
                f"0 of {len(all_combined)} runs matched job '{clean_jid}' across "
                f"{len(root_runs)} root(s)."
            )
        elif all_combined:
            lines.append(
                f"0 of {len(all_combined)} runs matched the filter criteria across "
                f"{len(root_runs)} root(s)."
            )
        else:
            lines.append(
                "No runs found across registered roots. Run a tracked script or register "
                "a directory with 'pubrun roots add <PATH>'."
            )
    else:
        for block_idx, (root_path, matched, all_r) in enumerate(non_empty):
            if block_idx > 0:
                lines.append("")
            count_word = "run" if len(matched) == 1 else "runs"
            hdr_text = f"Root: {root_path} ({len(matched)} {count_word})"
            lines.append(_style(hdr_text, "\033[1;36m", use_ansi))
            if verbose:
                lines.append(render_verbose_list(matched, all_runs=all_r))
            elif job_id is not None:
                ordered = sort_job_tasks(matched)
                t_lines, _ = _render_compact_table_lines(
                    ordered,
                    all_r,
                    use_ansi=use_ansi,
                    show_icons=show_icons,
                    term_width=term_width,
                    elapsed_fmt=elapsed_fmt,
                    show_task_col=True,
                )
                lines.extend(t_lines)
            else:
                items = group_array_runs(matched, mode=group_mode)
                t_lines, found_aid = _render_compact_table_lines(
                    matched,
                    all_r,
                    use_ansi=use_ansi,
                    show_icons=show_icons,
                    term_width=term_width,
                    elapsed_fmt=elapsed_fmt,
                    items=items,
                    show_task_col=False,
                )
                if first_array_id_any is None and found_aid is not None:
                    first_array_id_any = found_aid
                lines.extend(t_lines)

        lines.append("")
        summary = _render_summary(all_combined, color=use_ansi)
        if len(all_combined) != len(matched_combined):
            summary += f" (showing {len(matched_combined)})"
        root_word = "root" if len(root_runs) == 1 else "roots"
        lines.append(f"{summary} across {len(root_runs)} {root_word}")

        tip_prefix = _style("Tip:", "\033[1;36m", use_ansi)
        if first_array_id_any is not None:
            lines.append(
                f"{tip_prefix} pass --job {first_array_id_any} to inspect individual tasks in a scheduler array, "
                "or 'pubrun show --dir <root> <id>' for a specific run."
            )
        else:
            lines.append(
                f"{tip_prefix} inspect a run in another root with "
                "'pubrun show --dir <root> <id>' or pass its full run directory path."
            )

    if missing_roots:
        lines.append("")
        warn_tag = _style("[WARN ]", "\033[1;33m", use_ansi)
        m_word = "root is" if len(missing_roots) == 1 else "roots are"
        lines.append(
            f"{warn_tag} {len(missing_roots)} registered {m_word} missing on disk "
            "(run 'pubrun roots prune' to clean stale markers):"
        )
        for mp in missing_roots:
            lines.append(f"  - {mp}")

    return "\n".join(lines)


def render_roots_table(entries: List[Dict[str, Any]]) -> str:
    """Render registered run-root entries for ``pubrun roots`` (Spec ``86faj-yaw73``)."""
    use_ansi = use_color(sys.stdout)
    show_icons = use_icons(sys.stdout)
    term_width = _get_terminal_width()

    if not entries:
        return (
            "No registered run roots found.\n"
            "  Run a tracked script to auto-register its output directory, or register one manually with:\n"
            "    pubrun roots add <PATH>"
        )

    state_meta = {
        "ok": ("ok", "✓", "\033[32m"),
        "empty": ("empty", "○", "\033[36m"),
        "unreadable": ("unreadable", "⚠", "\033[1;33m"),
        "missing": ("missing", "✗", "\033[1;91m"),
    }

    def _state_plain(state: str) -> str:
        word, icon, _code = state_meta.get(state, (state, "?", ""))
        return f"{icon} {word}" if show_icons else word

    def _state_styled(state: str) -> str:
        word, icon, code = state_meta.get(state, (state, "?", ""))
        plain = f"{icon} {word}" if show_icons else word
        return _style(plain, code, use_ansi) if code else plain

    state_w = max(12, max(len(_state_plain(str(e.get("state", "")))) for e in entries) + 2)
    count_strs = [
        str(e["run_count"]) if isinstance(e.get("run_count"), int) else "-"
        for e in entries
    ]
    runs_w = max(4, max(len(c) for c in count_strs))
    source_w = max(6, max(len(str(e.get("source", "auto"))) for e in entries))
    latest_w = 18

    fixed_w = state_w + (runs_w + 2) + (latest_w + 2) + (source_w + 2)
    path_w = max(20, min(max(len(str(e.get("path", ""))) for e in entries) + 2, max(20, term_width - fixed_w)))

    hdr_plain = (
        f"{'STATE':<{state_w}}"
        f"{'RUNS':>{runs_w}}  "
        f"{'LATEST':<{latest_w}}  "
        f"{'SOURCE':<{source_w}}  "
        f"PATH"
    )
    rule_plain = "-" * min(max(len(hdr_plain) + path_w, 60), term_width)
    lines = [
        _style(hdr_plain, "\033[1;36m", use_ansi),
        _style(rule_plain, "\033[36m", use_ansi),
    ]

    missing_count = 0
    for e, count_s in zip(entries, count_strs):
        state = str(e.get("state", "missing"))
        if state == "missing":
            missing_count += 1
        st_plain = _state_plain(state)
        st_cell = _state_styled(state) + " " * max(1, state_w - len(st_plain))
        runs_cell = _style(f"{count_s:>{runs_w}}", "\033[1m", use_ansi) + "  "
        latest_raw = e.get("latest_run_utc")
        latest_str = _format_timestamp(latest_raw) if isinstance(latest_raw, (int, float)) else "-"
        latest_cell = f"{latest_str:<{latest_w}}  "
        src_str = str(e.get("source", "auto"))
        src_cell = f"{src_str:<{source_w}}  "
        path_str = str(e.get("path", ""))
        if state == "missing":
            badge = _style("[MISSING]", "\033[1;33m", use_ansi)
            path_cell = f"{path_str} {badge}"
        else:
            path_cell = path_str
        lines.append(f"{st_cell}{runs_cell}{latest_cell}{src_cell}{path_cell}")

    lines.append("")
    total_word = "root" if len(entries) == 1 else "roots"
    lines.append(f"{len(entries)} registered {total_word}")
    if missing_count:
        warn_tag = _style("[WARN ]", "\033[1;33m", use_ansi)
        m_word = "root is" if missing_count == 1 else "roots are"
        lines.append(
            f"{warn_tag} {missing_count} registered {m_word} missing on disk. "
            "Run 'pubrun roots prune' to remove stale markers (run directories are never deleted)."
        )

    return "\n".join(lines)


def render_verbose_list(runs: List[RunInfo], all_runs: Optional[List[RunInfo]] = None) -> str:
    """Render a detailed table with additional columns.

    Adds: PID, HOSTNAME, RSS (for running), CPU% (for running), EVENTS, SIGNALS
    """
    if not runs:
        if all_runs:
            return (
                f"0 of {len(all_runs)} runs matched the filter criteria. "
                "Run 'pubrun status' to list all runs."
            )
        return _NO_RUNS_GUIDANCE

    use_ansi = use_color(sys.stdout)
    show_icons = use_icons(sys.stdout)
    elapsed_fmt = get_elapsed_format()

    def _lbl(name: str) -> str:
        return _style(name, "\033[1m", use_ansi)

    lines = []
    for r in runs:
        run_id = _style((r.run_id or "-")[:8], "\033[1;36m", use_ansi)
        if r.entrypoint_type == "exec":
            script = _sanitize_terminal_text(r.script) or "-"
        else:
            script = r.script or "-"
        commit = _style((r.git_commit or "-")[:7], "\033[94m", use_ansi)
        started = _format_timestamp(r.started_at_utc)
        status = _status_marker(r.status, color=use_ansi, icons=show_icons)
        exit_str = str(r.exit_code) if r.exit_code is not None else "-"
        exit_code = _style_exit_code(exit_str, r.exit_code, len(exit_str), use_ansi)
        elapsed_raw = _format_elapsed(r.elapsed, fmt=elapsed_fmt)
        elapsed = _style_elapsed(elapsed_raw, len(elapsed_raw), use_ansi)
        pid = str(r.pid) if r.pid else "-"
        hostname = r.hostname or "-"
        rss = _format_bytes(r.rss_bytes) if r.status == STATUS_RUNNING else "-"
        cpu = f"{r.cpu_percent:.1f}%" if r.cpu_percent is not None and r.status == STATUS_RUNNING else "-"
        sig_count = str(len(r.signals_received)) if r.signals_received else "0"
        events = f"~{r.event_count} (est.)" if r.event_count else ("0" if r.event_count == 0 else "-")

        args = r.args or "-"
        sanitized_label = _sanitize_terminal_text(r.run_label) if r.run_label else ""
        label_line = f"  {_lbl('Label:')}     {sanitized_label}\n" if sanitized_label else ""
        sanitized_parent = _sanitize_terminal_text(r.parent_run_id) if r.parent_run_id else ""
        parent_line = f"  {_lbl('Parent Run:')} {sanitized_parent}\n" if sanitized_parent else ""
        sched_detail = _format_scheduler_detail(r)
        sched_line = f"  {_lbl('Scheduler:')} {sched_detail}\n" if sched_detail else ""
        rec_line = ""
        if r.reconciled and isinstance(r.reconciliation, dict):
            raw_reason = r.reconciliation.get("reason")
            raw_adapter = r.reconciliation.get("adapter")
            rec_reason = _sanitize_terminal_text(raw_reason if isinstance(raw_reason, str) else None) or "-"
            rec_adapter = _sanitize_terminal_text(raw_adapter if isinstance(raw_adapter, str) else None) or "-"
            rec_ts = _format_timestamp(_as_float(r.reconciliation.get("reconciled_at_utc")))
            rec_line = f"  {_lbl('Reconciled:')} {rec_reason} via {rec_adapter} at {rec_ts}\n"

        lines.append(
            f"  {_lbl('Run ID:')}    {run_id}\n"
            f"{label_line}"
            f"{parent_line}"
            f"  {_lbl('Script:')}    {script}\n"
            f"  {_lbl('Args:')}      {args}\n"
            f"  {_lbl('Commit:')}    {commit}\n"
            f"  {_lbl('Status:')}    {status}\n"
            f"  {_lbl('Started:')}   {started}\n"
            f"  {_lbl('Elapsed:')}   {elapsed}\n"
            f"  {_lbl('Exit Code:')} {exit_code}\n"
            f"  {_lbl('PID:')}       {pid}\n"
            f"  {_lbl('Host:')}      {hostname}\n"
            f"{sched_line}"
            f"  {_lbl('RSS:')}       {rss}\n"
            f"  {_lbl('CPU:')}       {cpu}\n"
            f"  {_lbl('Events:')}    {events}\n"
            f"  {_lbl('Signals:')}   {sig_count}\n"
            f"  {_lbl('Directory:')} {r.run_dir}\n"
            f"{rec_line}"
        )

    sep = "\n" + _style("-" * 40, "\033[36m", use_ansi) + "\n\n"
    return sep.join(lines)


def render_inspect(run_info: RunInfo) -> str:
    """Render detailed information about a single run."""
    use_ansi = use_color(sys.stdout)
    show_icons = use_icons(sys.stdout)

    def _lbl(name: str) -> str:
        return _style(name, "\033[1m", use_ansi)

    lines: List[str] = []

    lines.append(_style(f"Run: {run_info.run_id or '-'}", "\033[1;36m", use_ansi))
    lines.append(_style("=" * 50, "\033[36m", use_ansi))
    lines.append("")

    # Core info
    if run_info.entrypoint_type == "exec":
        exec_label_val = _sanitize_terminal_text(run_info.script) if run_info.script else ""
        lines.append(f"  {_lbl('Executable:')}    {exec_label_val or '-'}")
    else:
        lines.append(f"  {_lbl('Script:')}        {run_info.script or '-'}")
    sanitized_label = _sanitize_terminal_text(run_info.run_label) if run_info.run_label else ""
    if sanitized_label:
        lines.append(f"  {_lbl('Label:')}         {sanitized_label}")
    sanitized_parent = _sanitize_terminal_text(run_info.parent_run_id) if run_info.parent_run_id else ""
    if sanitized_parent:
        lines.append(f"  {_lbl('Parent Run:')}    {sanitized_parent}")
    if run_info.args:
        lines.append(f"  {_lbl('Arguments:')}     {run_info.args}")
    lines.append(f"  {_lbl('Status:')}        {_status_marker(run_info.status, color=use_ansi, icons=show_icons)}")
    lines.append(f"  {_lbl('Started:')}       {_format_timestamp(run_info.started_at_utc)}")
    if run_info.ended_at_utc is not None:
        lines.append(f"  {_lbl('Ended:')}         {_format_timestamp(run_info.ended_at_utc)}")
    sem = getattr(run_info, "timing_semantics", None) or classify_timing_semantics(
        run_info.manifest.get("timing") if isinstance(run_info.manifest, dict) else None,
        status=run_info.status,
    )
    elapsed_label = sem.get("label", "Elapsed")
    elapsed_str = (
        "unknown"
        if run_info.elapsed is None or sem.get("is_incomplete")
        else _format_duration_detail(run_info.elapsed)
    )
    elapsed_styled = _style(elapsed_str, "\033[36m", use_ansi)
    lines.append(f"  {_lbl(elapsed_label + ':')} {elapsed_styled}")
    lines.append(
        f"  {_lbl('Timing Scope:')}  tracked interval "
        "(start() to stop(), not full process lifetime if imported late)"
    )
    if run_info.startup_overhead_seconds is not None:
        lines.append(
            f"  {_lbl('Startup overhead:')} {_format_duration_detail(run_info.startup_overhead_seconds)}"
        )
    if run_info.finalization_overhead_seconds is not None:
        fin_str = _format_duration_detail(run_info.finalization_overhead_seconds)
        if run_info.hardware_wait_seconds is not None:
            fin_str += (
                f" (includes Hardware wait: {_format_duration_detail(run_info.hardware_wait_seconds)})"
            )
        lines.append(f"  {_lbl('Finalization overhead:')} {fin_str}")
    elif run_info.hardware_wait_seconds is not None:
        lines.append(
            f"  {_lbl('Hardware wait:')} {_format_duration_detail(run_info.hardware_wait_seconds)}"
        )
    if run_info.session_seconds is not None:
        lines.append(
            f"  {_lbl('Tracked session:')} {_format_duration_detail(run_info.session_seconds)}"
        )
    if run_info.background_hardware_seconds is not None:
        lines.append(
            f"  {_lbl('Background hardware (overlaps workload):')} "
            f"{_format_duration_detail(run_info.background_hardware_seconds)}"
        )
    exit_raw = str(run_info.exit_code) if run_info.exit_code is not None else "-"
    exit_styled = _style_exit_code(exit_raw, run_info.exit_code, len(exit_raw), use_ansi)
    lines.append(f"  {_lbl('Exit Code:')}     {exit_styled}")
    lines.append("")

    # Config notices (e.g. deprecated core.profile) — surfaced, not buried in JSON.
    if run_info.config_notices:
        lines.append("  Notices:")
        for notice in run_info.config_notices:
            msg = notice.get("message", notice.get("code", "config notice"))
            lines.append(f"    [WARN ] {msg}")
        lines.append("")

    # Process info
    lines.append(f"  PID:           {run_info.pid or '-'}")
    lines.append(f"  Hostname:      {run_info.hostname or '-'}")
    if run_info.cwd:
        lines.append(f"  Working Dir:   {run_info.cwd}")
    sched_detail = _format_scheduler_detail(run_info)
    if sched_detail:
        lines.append(f"  Scheduler:     {sched_detail}")
    lines.append("")

    # Git
    lines.append(f"  Git Commit:    {run_info.git_commit or '-'}")
    lines.append("")

    # Live resource info (running only)
    if run_info.status == STATUS_RUNNING:
        lines.append("  Live Resources:")
        lines.append(f"    RSS Memory:  {_format_bytes(run_info.rss_bytes)}")
        cpu_str = f"{run_info.cpu_percent:.1f}%" if run_info.cpu_percent is not None else "-"
        lines.append(f"    CPU Usage:   {cpu_str}")
        lines.append("")

    # Events and console
    if run_info.event_count is not None:
        events_str = f"~{run_info.event_count} (est.)" if run_info.event_count else "0"
        lines.append(f"  Events:        {events_str}")
    if run_info.console_log_size is not None:
        lines.append(f"  Console Log:   {_format_bytes(run_info.console_log_size)}")

    # Signals
    if run_info.signals_received:
        lines.append(f"  Signals ({len(run_info.signals_received)}):")
        for sig in run_info.signals_received:
            sig_name = sig.get("signal_name", "?")
            sig_time = _format_timestamp(sig.get("timestamp_utc"))
            lines.append(f"    {sig_name} at {sig_time}")
    else:
        lines.append(f"  Signals:       none")
    lines.append("")

    # Reconciliation sidecar (read-only from reconciliation.json)
    if run_info.reconciled and isinstance(run_info.reconciliation, dict):
        rec = run_info.reconciliation
        raw_adapter = rec.get("adapter")
        raw_reason = rec.get("reason")
        raw_confidence = rec.get("confidence")
        raw_detail = rec.get("detail")
        rec_adapter = _sanitize_terminal_text(raw_adapter if isinstance(raw_adapter, str) else None) or "-"
        rec_reason = _sanitize_terminal_text(raw_reason if isinstance(raw_reason, str) else None) or "-"
        rec_confidence = _sanitize_terminal_text(raw_confidence if isinstance(raw_confidence, str) else None) or "-"
        rec_ts = _format_timestamp(_as_float(rec.get("reconciled_at_utc")))
        rec_detail = _sanitize_terminal_text(raw_detail) if isinstance(raw_detail, str) else ""
        lines.append(f"  {_lbl('Reconciliation:')}")
        lines.append(f"    {_lbl('Adapter:')}       {rec_adapter}")
        lines.append(f"    {_lbl('Reason:')}        {rec_reason}")
        lines.append(f"    {_lbl('Confidence:')}    {rec_confidence}")
        lines.append(f"    {_lbl('Reconciled At:')} {rec_ts}")
        if rec_detail:
            lines.append(f"    {_lbl('Detail:')}        {rec_detail}")
        lines.append(f"    {_lbl('Sidecar:')}       reconciliation.json")
        lines.append("")

    # Directory
    lines.append(f"  Directory:     {run_info.run_dir}")
    lines.append("")

    return "\n".join(lines)


# --------------------------------------------------------------------------
# Cleanup
# --------------------------------------------------------------------------

def _dir_size(path: Path) -> int:
    """Calculate total size of a directory in bytes."""
    total = 0
    try:
        for f in path.rglob("*"):
            try:
                if not f.is_symlink() and f.is_file():
                    total += f.stat().st_size
            except OSError:
                continue
    except OSError:
        pass
    return total


def _format_age(seconds: Optional[float]) -> str:
    """Format age in human-friendly terms."""
    if (
        seconds is None
        or isinstance(seconds, bool)
        or not isinstance(seconds, (int, float))
        or not math.isfinite(seconds)
    ):
        return "unknown"
    if seconds < 0:
        seconds = 0.0
    days = int(seconds // 86400)
    if days == 0:
        hours = int(seconds // 3600)
        if hours == 0:
            return f"{int(seconds // 60)}m ago"
        return f"{hours}h ago"
    elif days == 1:
        return "1 day ago"
    else:
        return f"{days} days ago"


def _inspect_run_lock(run_dir: Path) -> Tuple[str, Optional[str]]:
    """Inspect a run directory's lock file and classify its deletion safety.

    Returns a tuple ``(state, remote_hostname)`` where ``state`` is one of:
    - ``"none"``: no lock file present
    - ``"symlink"``: lock file is a symlink (including broken symlink)
    - ``"unreadable"``: lock file cannot be parsed as a valid dict or lacks local PID/start time
    - ``"remote"``: readable lock owned by a non-empty hostname different from ``get_hostname()``
    - ``"active_local"``: local PID is still alive for this run
    - ``"stale_local"``: local PID is verified dead
    """
    lock_path = run_dir / _LOCK_FILENAME
    if lock_path.is_symlink():
        return "symlink", None
    if not lock_path.exists():
        return "none", None

    try:
        with open(lock_path, "r", encoding="utf-8") as f:
            disk_lock = json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return "unreadable", None

    if not isinstance(disk_lock, dict):
        return "unreadable", None

    hostname = disk_lock.get("hostname")
    if isinstance(hostname, str) and hostname and hostname != get_hostname():
        return "remote", hostname

    pid = _as_int(disk_lock.get("pid"))
    started_at = _as_float(disk_lock.get("started_at_utc"))
    script = disk_lock.get("script")
    if not pid or pid <= 0 or started_at is None:
        return "unreadable", None

    if _lock_owner_alive(
        pid,
        started_at,
        script if isinstance(script, str) else None,
        disk_lock,
    ):
        return "active_local", None
    return "stale_local", None


def _remote_lock_reconciled(run_dir: Path) -> bool:
    """Return True only when a high-confidence sidecar confirms this remote run ended.

    Requires a valid non-symlink ``reconciliation.json`` (loaded via
    ``_load_reconciliation_sidecar`` without importing ``pubrun.reconcile``)
    with ``confidence == "high"`` and a non-empty string ``run_id`` matching
    ``.pubrun.lock`` (or ``manifest.json`` ``run.run_id`` when ``.pubrun.lock``
    omits ``run_id``). Any read, parse, symlink, or identity mismatch fails
    closed and returns ``False``.
    """
    rec = _load_reconciliation_sidecar(run_dir)
    if rec is None:
        return False
    if rec.get("confidence") != "high":
        return False
    raw_rec_id = rec.get("run_id")
    if not isinstance(raw_rec_id, str) or not raw_rec_id.strip():
        return False

    expected_run_id: Optional[str] = None
    try:
        lock_path = run_dir / _LOCK_FILENAME
        if lock_path.is_symlink():
            return False
        if lock_path.is_file():
            with open(lock_path, "r", encoding="utf-8") as fh:
                disk_lock = json.load(fh)
            if not isinstance(disk_lock, dict):
                return False
            raw_lock_id = disk_lock.get("run_id")
            if isinstance(raw_lock_id, str) and raw_lock_id.strip():
                expected_run_id = raw_lock_id.strip()
            elif raw_lock_id is not None and not (
                isinstance(raw_lock_id, str) and not raw_lock_id.strip()
            ):
                return False

        if expected_run_id is None:
            manifest_path = run_dir / "manifest.json"
            if manifest_path.is_symlink() or not manifest_path.is_file():
                return False
            with open(manifest_path, "r", encoding="utf-8") as fh:
                mdata = json.load(fh)
            if not isinstance(mdata, dict):
                return False
            run_sec = mdata.get("run")
            if not isinstance(run_sec, dict):
                return False
            raw_manifest_id = run_sec.get("run_id")
            if isinstance(raw_manifest_id, str) and raw_manifest_id.strip():
                expected_run_id = raw_manifest_id.strip()
            else:
                return False
    except (OSError, json.JSONDecodeError, UnicodeDecodeError, ValueError):
        return False

    return raw_rec_id.strip() == expected_run_id


def safe_delete_run_dir(
    run_dir: Path,
    base_dir: Path,
    force_remote_locks: bool = False,
) -> Tuple[bool, Optional[str]]:
    """Safely delete a run directory after symlink, confinement, and lock checks.

    Returns ``(True, None)`` when ``run_dir`` is deleted, or ``(False, reason)``
    when deletion is refused or ``shutil.rmtree`` raises ``OSError``.

    Safety guards enforced (and whether ``force_remote_locks`` or reconciliation can override):
    1. Symlink / non-directory rejection (NEVER bypassed).
    2. Parent-directory confinement ``run_dir.resolve().parent == base_dir.resolve()`` (NEVER bypassed).
    3. Symlinked, unreadable/corrupt, or active-local-PID lock refusal (NEVER bypassed).
    4. Remote-host lock refusal (bypassed ONLY when ``force_remote_locks=True`` or
       ``_remote_lock_reconciled(run_dir)`` confirms a ``high``-confidence sidecar
       whose ``run_id`` matches ``.pubrun.lock`` or ``manifest.json``).
    """
    try:
        if run_dir.is_symlink() or not run_dir.is_dir():
            return False, "not a regular directory."
        if run_dir.resolve().parent != base_dir.resolve():
            return False, "path escapes output directory."
    except OSError as e:
        return False, str(e)

    lock_state, lock_host = _inspect_run_lock(run_dir)
    if lock_state == "symlink":
        return False, "lock file is a symlink."
    if lock_state == "unreadable":
        return False, "lock is unreadable or corrupt."
    if lock_state == "active_local":
        return False, "lock belongs to an active local process."
    if lock_state == "remote" and not force_remote_locks and not _remote_lock_reconciled(run_dir):
        host_note = f" ({lock_host})" if lock_host else ""
        return (
            False,
            f"lock belongs to a remote host{host_note}; re-run with --force-remote-locks to override.",
        )

    try:
        shutil.rmtree(run_dir)
    except OSError as e:
        return False, f"Failed to remove {run_dir.name}: {e}"
    return True, None


def _parse_selection_detailed(response: str, candidates: List[Any]) -> Tuple[List[Any], List[str]]:
    """Parse a selection string like '1-3,5,7-9' into ``(selected, ignored_tokens)``.

    Supports individual numbers, comma-separated numbers, and ranges.
    Each candidate is selected at most once (first-seen order is preserved).
    Invalid or out-of-range tokens are collected in ``ignored_tokens``.
    """
    selected: List[Any] = []
    ignored: List[str] = []
    seen: set = set()
    n = len(candidates)

    def _add(idx: int) -> None:
        if 0 <= idx < n and idx not in seen:
            seen.add(idx)
            selected.append(candidates[idx])

    for raw_part in response.split(","):
        part = raw_part.strip()
        if not part:
            continue
        compact = part.replace(" ", "")
        if "-" in compact and not compact.startswith("-"):
            # Range: "1-3"
            try:
                start_s, end_s = compact.split("-", 1)
                start_i = int(start_s) - 1
                end_i = int(end_s) - 1
            except ValueError:
                ignored.append(part)
                continue
            if start_i > end_i or end_i < 0 or start_i >= n:
                ignored.append(part)
                continue
            # Clamp before iterating so a huge range cannot hang.
            for idx in range(max(0, start_i), min(n - 1, end_i) + 1):
                _add(idx)
        else:
            # Single number
            try:
                idx = int(part) - 1
            except ValueError:
                ignored.append(part)
                continue
            if 0 <= idx < n:
                _add(idx)
            else:
                ignored.append(part)
    return selected, ignored


def _parse_selection(response: str, candidates: List[Any]) -> List[Any]:
    """Parse a selection string like '1-3,5,7-9' into a list of items.

    Supports individual numbers, comma-separated numbers, and ranges.
    Invalid indices are silently skipped, and each candidate is selected at
    most once (first-seen order is preserved).
    """
    selected, _ = _parse_selection_detailed(response, candidates)
    return selected


def clean_runs(
    output_dir: Optional[str] = None,
    older_than: Optional[str] = None,
    status_filter: Optional[Any] = None,
    yes: bool = False,
    dry_run: bool = False,
    filter_str: Optional[str] = None,
    limit: Optional[int] = None,
    exit_code: Optional[int] = None,
    # Backward compatibility:
    older_than_days: Optional[float] = None,
    not_filter_str: Optional[str] = None,
    not_status_filter: Optional[str] = None,
    force_remote_locks: bool = False,
) -> int:
    """Interactively or automatically clean up old run directories.

    Args:
        output_dir: Override the configured output directory.
        older_than: Only consider runs older than this age (e.g. '7d', '24h').
        status_filter: Comma-separated status labels or list of statuses.
        yes: Skip confirmation prompt (non-interactive mode).
        dry_run: Show what would be deleted without deleting.
        filter_str: Regex or string query filter.
        limit: Limit number of runs to consider (0 deletes nothing; negative raises).
        exit_code: Filter by exit code.
        older_than_days: Backward-compatible float for age.
        not_filter_str: Exclude runs matching regex or substring.
        not_status_filter: Exclude runs with these comma-separated statuses.
        force_remote_locks: When True, allow deleting runs locked by a different host.
            Never bypasses symlink, directory-confinement, unreadable-lock, or
            active-local-PID checks.

    Returns:
        Number of run directories deleted.
    """
    # 0. Validate limit and status filters up front (fail closed).
    _validate_limit(limit)

    if not_status_filter:
        not_tokens = [s.strip().lower() for s in not_status_filter.split(",") if s.strip()]
        _validate_status_tokens(not_tokens, flag_name="--not-status")

    # 1. Resolve status filter (validate BEFORE stripping STATUS_RUNNING). An explicit
    # filter that normalizes to nothing deletes nothing: passing an empty filter
    # on to filter_runs would disable status filtering and match every run.
    if status_filter is not None:
        if isinstance(status_filter, str):
            raw_tokens: List[Any] = status_filter.split(",")
        else:
            try:
                raw_tokens = list(status_filter)
            except TypeError:
                raw_tokens = [status_filter]
        parsed_tokens: List[str] = []
        for token in raw_tokens:
            for piece in str(token).split(","):
                s = piece.strip().lower()
                if s and s not in parsed_tokens:
                    parsed_tokens.append(s)
        _validate_status_tokens(parsed_tokens, flag_name="--status")
        status_filter_list = [s for s in parsed_tokens if s != STATUS_RUNNING]
        if not status_filter_list:
            print("No deletable statuses selected (running runs are never deleted). Nothing to clean.")
            return 0
    else:
        status_filter_list = [
            STATUS_COMPLETED,
            STATUS_FAILED,
            STATUS_INTERRUPTED,
            STATUS_BROKEN_PIPE,
            STATUS_CRASHED,
            STATUS_GHOST,
        ]

    status_filter_str = ",".join(status_filter_list)

    # 2. Resolve older_than / older_than_days (invalid values raise ValueError)
    if older_than_days is not None:
        if isinstance(older_than_days, bool) or not isinstance(older_than_days, (int, float)):
            raise ValueError(
                f"Invalid older_than_days value {older_than_days!r}: expected a non-negative number of days."
            )
        if not math.isfinite(older_than_days):
            raise ValueError(f"Invalid older_than_days value {older_than_days!r}: age must be a finite number.")
        if older_than_days < 0:
            raise ValueError(f"Invalid older_than_days value {older_than_days!r}: age must not be negative.")
    if older_than is None and older_than_days is not None:
        older_than = f"{float(older_than_days)!r}d"

    all_runs = scan_runs(output_dir, keep_manifest=False)
    now = time.time()

    # 3. Apply standard filter_runs without slicing limit yet so excluded running
    # or remote-locked runs do not consume the user's requested limit.
    candidates = filter_runs(
        all_runs,
        filter_str=filter_str,
        status_filter=status_filter_str,
        limit=None,
        older_than=older_than,
        exit_code=exit_code,
        not_filter_str=not_filter_str,
        not_status_filter=not_status_filter,
    )
    # Defense in depth: a running run is never eligible, whatever the filters.
    candidates = [r for r in candidates if r.status != STATUS_RUNNING]

    # Exclude unverified remote-host locks up front unless explicitly overridden.
    if not force_remote_locks:
        eligible: List[RunInfo] = []
        skipped_remote = 0
        included_reconciled_remote = 0
        for r in candidates:
            lock_state, _ = _inspect_run_lock(r.run_dir)
            if lock_state == "remote":
                if _remote_lock_reconciled(r.run_dir):
                    eligible.append(r)
                    included_reconciled_remote += 1
                else:
                    skipped_remote += 1
            else:
                eligible.append(r)
        candidates = eligible
        if included_reconciled_remote:
            print(
                f"Note: included {included_reconciled_remote} remote-locked run(s) "
                f"because reconciliation.json confirms the job ended."
            )
        if skipped_remote:
            plural = "run" if skipped_remote == 1 else "runs"
            print(
                f"Note: skipped {skipped_remote} {plural} with an unverified remote-host lock "
                f"(re-run with --force-remote-locks if the remote job is confirmed dead)."
            )

    if limit is not None:
        if limit == 0:
            print("No runs match the cleanup criteria.")
            return 0
        candidates = candidates[:limit]

    if not candidates:
        print("No runs match the cleanup criteria.")
        return 0

    # Display candidates with terminal-width-adaptive columns
    use_ansi = use_color(sys.stdout)
    show_icons = use_icons(sys.stdout)
    term_width = _get_terminal_width()
    num_w = max(2, len(str(len(candidates))))
    idx_width = num_w + 2
    status_w = 14 if show_icons else 13
    fixed_cols = idx_width + 10 + status_w + 6 + 14 + 10
    script_max = max(8, min(term_width - fixed_cols, int(term_width * 0.4)))

    hdr_plain = (
        f"{'#':>{num_w}}  "
        f"{'RUN ID':<10}"
        f"{'SCRIPT':<{script_max}}"
        f"{'STATUS':<{status_w}}"
        f"{'EXIT':>4}  "
        f"{'AGE':>12}  "
        f"{'SIZE':>10}"
    )

    def _print_clean_table(rows: List[RunInfo]) -> None:
        hdr_styled = _style(hdr_plain, "\033[1;36m", use_ansi)
        print(f"\n{hdr_styled}")
        print(_style("-" * min(len(hdr_plain), term_width), "\033[36m", use_ansi))
        for i, r in enumerate(rows, 1):
            idx_cell = _style(f"{i:>{num_w}}", "\033[36m", use_ansi) + "  "
            run_id_raw = (r.run_id or "-")[:8]
            run_id_cell = _style(f"{run_id_raw:<8}", "\033[1m", use_ansi) + "  "
            # Show script + args if space permits
            script_name = r.script or "-"
            if r.args:
                script_with_args = f"{script_name} {r.args}"
            else:
                script_with_args = script_name
            script_plain = _truncate(script_with_args, script_max - 2)
            script_pad = " " * max(0, script_max - len(script_plain))
            if use_ansi and script_name.startswith("<") and script_name.endswith(">"):
                if script_plain.startswith(script_name):
                    rest = script_plain[len(script_name):]
                    script_cell = f"\033[33m{script_name}\033[0m{rest}{script_pad}"
                else:
                    script_cell = f"\033[33m{script_plain}\033[0m{script_pad}"
            else:
                script_cell = f"{script_plain}{script_pad}"
            status_visible = _status_plain(r.status, icons=show_icons)
            status_cell = _status_marker(r.status, color=use_ansi, icons=show_icons) + " " * max(1, status_w - len(status_visible))
            exit_str = str(r.exit_code) if r.exit_code is not None else "-"
            exit_cell = _style_exit_code(exit_str, r.exit_code, 4, use_ansi) + "  "
            age_seconds = (now - r.started_at_utc) if r.started_at_utc is not None else None
            age = _format_age(age_seconds)
            size = _format_bytes(_dir_size(r.run_dir))
            size_cell = _style(f"{size:>10}", "\033[36m", use_ansi)
            print(
                f"{idx_cell}"
                f"{run_id_cell}"
                f"{script_cell}"
                f"{status_cell}"
                f"{exit_cell}"
                f"{age:>12}  "
                f"{size_cell}"
            )

    _print_clean_table(candidates)

    print(f"\n{len(candidates)} run(s) eligible for removal.")

    if dry_run:
        from pubrun.report import output as _out
        _out.info("Dry run: no files were deleted.", stream=sys.stdout)
        return 0

    # Confirmation -- nothing is selected by default, requires explicit choice
    if not yes:
        to_delete: List[RunInfo] = []
        prompt = "\nSelect runs to delete [numbers/ranges (e.g. 1-3,5), 'all', or Enter to cancel]: "
        for attempt in range(2):
            try:
                response = input(prompt).strip()
            except (KeyboardInterrupt, EOFError):
                print("\nCleanup cancelled.")
                return 0

            if response == "" or response.lower() in ("n", "no", "none"):
                print("Cleanup cancelled.")
                return 0
            if response.lower() == "all":
                to_delete = candidates
                break

            selected, ignored = _parse_selection_detailed(response, candidates)
            if ignored:
                print(f"Ignored invalid selection token(s): {', '.join(ignored)}")
            if selected:
                to_delete = selected
                break
            if attempt == 0:
                print(
                    f"No valid selections (enter 1-{len(candidates)}, a range like 1-3, 'all', or Enter to cancel). "
                    "Please try again."
                )
                prompt = "Select runs to delete: "
            else:
                print("No valid selections. Cleanup cancelled.")
                return 0

        # Show what will be deleted
        print(f"\nThe following {len(to_delete)} run(s) will be permanently deleted:")
        _print_clean_table(to_delete)

        try:
            confirm = input(f"\nConfirm: permanently delete {len(to_delete)} run(s)? [y/N] ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print("\nCleanup cancelled.")
            return 0
        if confirm not in ("y", "yes"):
            print("Cleanup cancelled.")
            return 0
    else:
        to_delete = candidates

    # UX-06: Print summary before deleting (even with -y) so user sees what happened.
    total_size = sum(_dir_size(r.run_dir) for r in to_delete)
    print(f"\nDeleting {len(to_delete)} run(s) ({_format_bytes(total_size)})...")

    # Resolve base output directory for symlink / parent-confinement checks before deletion.
    _clean_base_resolved = _resolve_output_dir(output_dir).resolve()

    # Delete
    deleted = 0
    for r in to_delete:
        ok, reason = safe_delete_run_dir(
            r.run_dir,
            _clean_base_resolved,
            force_remote_locks=force_remote_locks,
        )
        if ok:
            deleted += 1
        elif reason and reason.startswith("Failed to remove "):
            print(f"  {reason}", file=sys.stderr)
        else:
            print(f"  Skipped {r.run_dir.name}: {reason}", file=sys.stderr)

    print(f"\nDeleted {deleted} run(s).")
    return deleted
