"""Post-hoc ranked crash root-cause diagnostics engine and compact formatters.

This module provides a deterministic, read-only, Python standard-library crash
diagnostics engine shared by ``pubrun inspect`` and ``pubrun show``. It analyzes
manifests, lock files, bounded console log tails, and streamed ``events.jsonl``
records across six primary diagnostic rule families (GPU OOM, host OOM, disk
space or quota exhaustion, execution timeout, signal/native abort, and network
filesystem I/O wait) plus two explicit fallbacks (unhandled Python exception and
inconclusive unknown crash).

IMPORTANT: this module is CLI/report-only and must never be imported by
``import pubrun`` or the runtime capture path.
"""

from __future__ import annotations

import collections
import json
import math
import os
import re
import stat
import time
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional, Pattern, Sequence, Set, Tuple, Union

CRASH_DIAG_SCHEMA_VERSION: str = "1.0"

RULE_IDS: Tuple[str, ...] = (
    "gpu_oom",
    "host_oom",
    "disk_space_or_quota",
    "timeout",
    "signal_abort",
    "network_iowait",
    "python_exception",
    "unknown_crash",
)

CONFIDENCE_LEVELS: Tuple[str, ...] = ("high", "medium", "low")
EVIDENCE_BASES: Tuple[str, ...] = ("observed", "inferred")

_MAX_LOG_TAIL_BYTES: int = 262_144  # 256 KiB bounded tail per log file
_MAX_EXCERPT_LEN: int = 200
_MAX_PHASE_STACK_DEPTH: int = 256
_MAX_EVENT_LINE_BYTES: int = 262_144
_MAX_RSS_SAMPLES: int = 8

_LOG_FILENAMES: Tuple[str, ...] = ("stderr.log", "stdout.log", "console.log")

_ANSI_ESCAPE_RE = re.compile(
    r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[@-Z\\-_])"
)
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x1f\x7f]")

_CONFIDENCE_ORDER: Dict[str, int] = {"high": 0, "medium": 1, "low": 2}
_CONFIDENCE_ANSI: Dict[str, str] = {"high": "31", "medium": "33", "low": "36"}

# Explicit precedence tiers (higher score ranks first).
_RANK_GPU_OOM_OBSERVED: int = 100
_RANK_HOST_OOM_OBSERVED: int = 90
_RANK_DISK_SPACE_OBSERVED: int = 88
_RANK_TIMEOUT_OBSERVED: int = 86
_RANK_HOST_OOM_INFERRED_HIGH: int = 80
_RANK_SIGNAL_NATIVE_CRASH: int = 75
_RANK_HOST_OOM_INFERRED_MEDIUM: int = 70
_RANK_TIMEOUT_INFERRED_MEDIUM: int = 65
_RANK_NETWORK_IOWAIT_OBSERVED: int = 60
_RANK_SIGNAL_TERMINATION: int = 50
_RANK_SIGNAL_SUBPROCESS: int = 40
_RANK_NETWORK_IOWAIT_INFERRED_MEDIUM: int = 35
_RANK_NETWORK_IOWAIT_INFERRED_LOW: int = 30
_RANK_PYTHON_EXCEPTION: int = 20
_RANK_UNKNOWN_CRASH: int = 10

_APPLICABLE_RUN_STATUSES = frozenset(
    ("failed", "crashed", "interrupted", "broken pipe")
)
_NON_APPLICABLE_RUN_STATUSES = frozenset(("running", "ghost", "completed"))
_FINALIZED_MANIFEST_OUTCOMES = frozenset(("completed", "failed", "interrupted", "ghost"))
_APPLICABLE_OUTCOMES = frozenset(("failed", "crashed", "interrupted"))
_CLEAN_EXIT_EXCEPTIONS = frozenset(
    ("SystemExit(0)", "SystemExit(None)", "SystemExit()")
)

_SIG_NUM_TO_NAME: Dict[int, str] = {
    1: "SIGHUP",
    2: "SIGINT",
    4: "SIGILL",
    6: "SIGABRT",
    7: "SIGBUS",
    8: "SIGFPE",
    9: "SIGKILL",
    10: "SIGUSR1",
    11: "SIGSEGV",
    12: "SIGUSR2",
    13: "SIGPIPE",
    14: "SIGALRM",
    15: "SIGTERM",
    24: "SIGXCPU",
}

_LETHAL_OR_INTERRUPT_SIGNALS = frozenset(
    (
        "SIGTERM",
        "SIGKILL",
        "SIGABRT",
        "SIGSEGV",
        "SIGBUS",
        "SIGFPE",
        "SIGILL",
        "SIGXCPU",
        "SIGALRM",
        "SIGHUP",
        "SIGINT",
        "SIGPIPE",
        "SIGBREAK",
    )
)

_NATIVE_CRASH_SIGNALS = frozenset(
    ("SIGSEGV", "SIGABRT", "SIGBUS", "SIGFPE", "SIGILL")
)

_TERMINATION_SIGNALS = frozenset(
    ("SIGTERM", "SIGINT", "SIGHUP", "SIGPIPE", "SIGBREAK", "SIGKILL")
)

_EXIT_CODE_TO_SIGNAL: Dict[int, str] = {
    129: "SIGHUP",
    -1: "SIGHUP",
    130: "SIGINT",
    -2: "SIGINT",
    132: "SIGILL",
    -4: "SIGILL",
    134: "SIGABRT",
    -6: "SIGABRT",
    135: "SIGBUS",
    -7: "SIGBUS",
    136: "SIGFPE",
    -8: "SIGFPE",
    137: "SIGKILL",
    -9: "SIGKILL",
    139: "SIGSEGV",
    -11: "SIGSEGV",
    141: "SIGPIPE",
    -13: "SIGPIPE",
    142: "SIGALRM",
    -14: "SIGALRM",
    143: "SIGTERM",
    -15: "SIGTERM",
    152: "SIGXCPU",
    -24: "SIGXCPU",
}

_SUBPROCESS_FATAL_EXIT_CODES = frozenset((132, 134, 135, 136, 137, 139))

# Compiled diagnostic patterns.
_GPU_OOM_DIRECT_PATTERNS: Tuple[Tuple[str, Pattern[str]], ...] = (
    ("cuda_oom", re.compile(r"CUDA\s+out\s+of\s+memory", re.IGNORECASE)),
    ("torch_oom", re.compile(r"torch(?:\.cuda)?\.OutOfMemoryError", re.IGNORECASE)),
    ("hip_oom", re.compile(r"HIP\s+out\s+of\s+memory", re.IGNORECASE)),
    ("mps_oom", re.compile(r"MPS\s+backend\s+out\s+of\s+memory", re.IGNORECASE)),
    ("cudnn_alloc_failed", re.compile(r"CUDNN_STATUS_ALLOC_FAILED", re.IGNORECASE)),
    ("cublas_alloc_failed", re.compile(r"cublas_status_alloc_failed", re.IGNORECASE)),
    ("cuda_mem_alloc", re.compile(r"cudaErrorMemoryAllocation", re.IGNORECASE)),
    ("cupy_oom", re.compile(r"cupy\.cuda\.memory\.OutOfMemoryError", re.IGNORECASE)),
    ("tensor_oom", re.compile(r"OOM\s+when\s+allocating\s+tensor", re.IGNORECASE)),
)
_GPU_RESOURCE_EXHAUSTED_RE = re.compile(r"\bRESOURCE_EXHAUSTED\b", re.IGNORECASE)
_GPU_CONTEXT_RE = re.compile(
    r"\b(?:gpu|cuda|xla|tensor|cudnn|cublas|hip|mps|vram|jax|torch|device)\b",
    re.IGNORECASE,
)

_HOST_OOM_OBSERVED_PATTERNS: Tuple[Tuple[str, Pattern[str]], ...] = (
    ("memory_error", re.compile(r"\bMemoryError\b")),
    ("std_bad_alloc", re.compile(r"std::bad_alloc")),
    ("cannot_allocate_memory", re.compile(r"Cannot\s+allocate\s+memory", re.IGNORECASE)),
    (
        "kernel_oom_killer",
        re.compile(r"Out\s+of\s+memory:\s*Killed\s+process", re.IGNORECASE),
    ),
    (
        "slurm_oom_kill",
        re.compile(r"Detected\s+.*\boom[-_]kill\s+event", re.IGNORECASE),
    ),
    ("oom_kill_marker", re.compile(r"\boom[-_]kill\b", re.IGNORECASE)),
    (
        "slurm_mem_limit",
        re.compile(r"Exceeded\s+job\s+memory\s+limit", re.IGNORECASE),
    ),
)

_DISK_SPACE_PATTERNS: Tuple[Tuple[str, Pattern[str]], ...] = (
    ("enospc", re.compile(r"\bENOSPC\b")),
    ("errno_28", re.compile(r"\bErrno\s+28\b", re.IGNORECASE)),
    ("no_space_left", re.compile(r"No\s+space\s+left\s+on\s+device", re.IGNORECASE)),
    ("edquot", re.compile(r"\bEDQUOT\b")),
    ("errno_122", re.compile(r"\bErrno\s+122\b", re.IGNORECASE)),
    ("disk_quota_exceeded", re.compile(r"Disk\s+quota\s+exceeded", re.IGNORECASE)),
    ("quota_exceeded", re.compile(r"Quota\s+exceeded", re.IGNORECASE)),
    ("sqlite_full", re.compile(r"\bSQLITE_FULL\b")),
)

_TIMEOUT_TEXT_PATTERNS: Tuple[Tuple[str, Pattern[str]], ...] = (
    ("slurm_time_limit", re.compile(r"DUE\s+TO\s+TIME\s+LIMIT", re.IGNORECASE)),
    ("scheduler_time_limit", re.compile(r"\bTIME\s+LIMIT\b", re.IGNORECASE)),
    ("pbs_walltime", re.compile(r"job\s+killed:\s*walltime", re.IGNORECASE)),
    ("lsf_runlimit", re.compile(r"\bTERM_RUNLIMIT\b")),
    ("timeout_error", re.compile(r"\bTimeoutError\b")),
    ("timeout_expired", re.compile(r"\bTimeoutExpired\b")),
)

_NATIVE_CRASH_TEXT_PATTERNS: Tuple[Tuple[str, Pattern[str]], ...] = (
    (
        "fatal_python_segfault",
        re.compile(r"Fatal\s+Python\s+error:\s*Segmentation\s+fault", re.IGNORECASE),
    ),
    ("segfault", re.compile(r"Segmentation\s+fault", re.IGNORECASE)),
    ("bus_error", re.compile(r"\bBus\s+error\b", re.IGNORECASE)),
    ("aborted", re.compile(r"\bAborted\b")),
    ("double_free", re.compile(r"double\s+free", re.IGNORECASE)),
    ("corrupted_size", re.compile(r"corrupted\s+size", re.IGNORECASE)),
    ("assertion_failed", re.compile(r"Assertion\s+.*\s+failed", re.IGNORECASE)),
)

_NETWORK_FS_OBSERVED_PATTERNS: Tuple[Tuple[str, Pattern[str]], ...] = (
    ("stale_file_handle", re.compile(r"Stale\s+file\s+handle", re.IGNORECASE)),
    ("errno_116", re.compile(r"\bErrno\s+116\b", re.IGNORECASE)),
    ("estale", re.compile(r"\bESTALE\b")),
    (
        "nfs_not_responding",
        re.compile(r"NFS\s+server\s+.*\s+not\s+responding", re.IGNORECASE),
    ),
    (
        "transport_not_connected",
        re.compile(r"Transport\s+endpoint\s+is\s+not\s+connected", re.IGNORECASE),
    ),
)

_NETWORK_FS_CONDITIONAL_PATTERNS: Tuple[Tuple[str, Pattern[str]], ...] = (
    ("input_output_error", re.compile(r"Input/output\s+error", re.IGNORECASE)),
    ("errno_5", re.compile(r"\bErrno\s+5\b", re.IGNORECASE)),
)

_SLURM_MEM_RE = re.compile(r"^\s*(\d+)\s*([KMGT])?\s*$", re.IGNORECASE)
_SLURM_MEM_MULTIPLIERS: Dict[str, int] = {
    "K": 1024,
    "M": 1024 ** 2,
    "G": 1024 ** 3,
    "T": 1024 ** 4,
}


def _is_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _as_int(val: Any) -> Optional[int]:
    if _is_int(val):
        return int(val)
    return None


def _as_finite_float(val: Any) -> Optional[float]:
    if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val):
        return float(val)
    return None


def _as_positive_finite_float(val: Any) -> Optional[float]:
    num = _as_finite_float(val)
    if num is not None and num > 0.0:
        return num
    return None


def _as_dict(val: Any) -> Dict[str, Any]:
    return val if isinstance(val, dict) else {}


def _as_dict_list(val: Any) -> List[Dict[str, Any]]:
    if not isinstance(val, list):
        return []
    return [item for item in val if isinstance(item, dict)]


def _unwrap_hostname(raw: Any) -> Optional[str]:
    if isinstance(raw, str):
        cleaned = raw.strip()
        return cleaned if cleaned else None
    if isinstance(raw, dict):
        rep = raw.get("representation")
        if rep is None or rep == "plain":
            val = raw.get("value")
            if isinstance(val, str) and val.strip():
                return val.strip()
    return None


def _format_bytes(num_bytes: float) -> str:
    if not math.isfinite(num_bytes) or num_bytes < 0:
        return "unknown"
    gib = 1024.0 ** 3
    mib = 1024.0 ** 2
    kib = 1024.0
    if num_bytes >= gib:
        return f"{num_bytes / gib:.1f} GiB"
    if num_bytes >= mib:
        return f"{num_bytes / mib:.1f} MiB"
    if num_bytes >= kib:
        return f"{num_bytes / kib:.1f} KiB"
    return f"{int(num_bytes)} B"


def _is_regular_non_symlink(path: Path) -> Tuple[bool, Optional[os.stat_result]]:
    try:
        st = os.lstat(path)
    except OSError:
        return False, None
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
        return False, None
    return True, st


def _read_log_tail(path: Path, max_bytes: int = _MAX_LOG_TAIL_BYTES) -> str:
    """Read at most ``max_bytes`` from the tail of a regular non-symlink log file.

    Never raises on missing, unreadable, symlinked, non-regular, or corrupt files.
    Drops any split leading partial line when the read was truncated from the start.
    """
    if max_bytes <= 0:
        return ""
    ok, _st = _is_regular_non_symlink(path)
    if not ok:
        return ""
    try:
        with open(path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            start = max(0, size - max_bytes)
            truncated = start > 0
            fh.seek(start)
            raw = fh.read(max_bytes)
        text = raw.decode("utf-8", errors="replace")
        if truncated and "\n" in text:
            text = text.split("\n", 1)[1]
        return text
    except Exception:
        return ""


def _strip_ansi_and_controls(text: Any) -> str:
    if text is None:
        return ""
    s = text if isinstance(text, str) else str(text)
    s = _ANSI_ESCAPE_RE.sub("", s)
    s = s.replace("\r", " ").replace("\n", " ").replace("\t", " ")
    s = _CONTROL_CHAR_RE.sub("", s)
    return " ".join(s.split())


def _redact_text_safe(text: str) -> str:
    if not text:
        return ""
    try:
        from pubrun.capture.redaction import _redact_diagnostic_message

        redacted = _redact_diagnostic_message(text)
        if not isinstance(redacted, str):
            return "[redacted]"
        return " ".join(redacted.split())
    except Exception:
        # Fail safe: never return unredacted untrusted text if redaction fails.
        return "[redacted: sanitizer unavailable]"


def _sanitize_excerpt(text: Any, max_len: int = _MAX_EXCERPT_LEN) -> str:
    """Strip ANSI/controls, collapse to one line, redact secrets, and bound length."""
    cleaned = _strip_ansi_and_controls(text)
    if not cleaned:
        return ""
    redacted = _redact_text_safe(cleaned)
    if not redacted:
        return ""
    if max_len > 0 and len(redacted) > max_len:
        if max_len <= 3:
            return redacted[:max_len]
        return redacted[: max_len - 3].rstrip() + "..."
    return redacted


def _to_ascii(text: str) -> str:
    """Ensure formatted output is strictly ASCII-safe for ASCII-encoded streams."""
    return text.encode("ascii", errors="replace").decode("ascii")


def _read_event_crash_context(events_path: Path) -> Dict[str, Any]:
    """Stream ``events.jsonl`` in O(1) memory to extract active phase and RSS tail."""
    empty: Dict[str, Any] = {
        "exists": False,
        "active_phase": None,
        "phase_error": None,
        "rss_samples": [],
        "corrupt_lines": 0,
    }
    ok, _st = _is_regular_non_symlink(events_path)
    if not ok:
        return empty

    phase_stack: List[str] = []
    last_error_phase: Optional[str] = None
    last_error_class: Optional[str] = None
    rss_samples: Deque[float] = collections.deque(maxlen=_MAX_RSS_SAMPLES)
    corrupt_lines = 0

    try:
        with open(events_path, "rb") as fh:
            while True:
                chunk = fh.readline(_MAX_EVENT_LINE_BYTES + 1)
                if not chunk:
                    break
                if len(chunk) > _MAX_EVENT_LINE_BYTES:
                    corrupt_lines += 1
                    if not chunk.endswith(b"\n"):
                        while True:
                            more = fh.readline(_MAX_EVENT_LINE_BYTES)
                            if not more or more.endswith(b"\n"):
                                break
                    continue

                line = chunk.decode("utf-8", errors="replace").strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except Exception:
                    corrupt_lines += 1
                    continue
                if not isinstance(rec, dict):
                    corrupt_lines += 1
                    continue

                ev_type = rec.get("type")
                if ev_type == "phase_start":
                    raw_name = rec.get("name")
                    if isinstance(raw_name, str) and raw_name.strip():
                        if len(phase_stack) < _MAX_PHASE_STACK_DEPTH:
                            phase_stack.append(raw_name.strip())
                elif ev_type == "phase_end":
                    raw_name = rec.get("name")
                    name_str = (
                        raw_name.strip()
                        if isinstance(raw_name, str) and raw_name.strip()
                        else None
                    )
                    if phase_stack:
                        if name_str is None or phase_stack[-1] == name_str:
                            phase_stack.pop()
                        elif name_str in phase_stack:
                            # Unwind matching open phase from innermost occurrence.
                            for idx in range(len(phase_stack) - 1, -1, -1):
                                if phase_stack[idx] == name_str:
                                    del phase_stack[idx:]
                                    break
                    payload = rec.get("payload")
                    if isinstance(payload, dict):
                        raw_err = payload.get("error")
                        if isinstance(raw_err, str) and raw_err.strip():
                            last_error_phase = name_str
                            last_error_class = raw_err.strip()
                elif ev_type == "resource_sample":
                    payload = rec.get("payload")
                    if isinstance(payload, dict):
                        rss = _as_positive_finite_float(payload.get("rss_bytes"))
                        tree_rss = _as_positive_finite_float(
                            payload.get("tree_rss_bytes")
                        )
                        sample: Optional[float] = None
                        if rss is not None and tree_rss is not None:
                            sample = max(rss, tree_rss)
                        elif rss is not None:
                            sample = rss
                        elif tree_rss is not None:
                            sample = tree_rss
                        if sample is not None:
                            rss_samples.append(sample)
    except Exception:
        return empty

    active_phase: Optional[str] = None
    phase_error: Optional[str] = None
    if phase_stack:
        sanitized_phase = _sanitize_excerpt(phase_stack[-1])
        active_phase = sanitized_phase if sanitized_phase else None
    elif last_error_phase:
        sanitized_phase = _sanitize_excerpt(last_error_phase)
        active_phase = sanitized_phase if sanitized_phase else None
        if last_error_class:
            sanitized_err = _sanitize_excerpt(last_error_class)
            phase_error = sanitized_err if sanitized_err else None

    return {
        "exists": True,
        "active_phase": active_phase,
        "phase_error": phase_error,
        "rss_samples": list(rss_samples),
        "corrupt_lines": corrupt_lines,
    }


def _extract_signal_info(
    manifest: Optional[Dict[str, Any]],
) -> Tuple[Optional[int], Optional[str], List[Tuple[Optional[int], str]]]:
    """Return ``(exit_code, exit_exception, signal_events)`` from manifest."""
    if not isinstance(manifest, dict):
        return None, None, []

    signals_sec = _as_dict(manifest.get("signals"))
    status_sec = _as_dict(manifest.get("status"))

    exit_code = _as_int(signals_sec.get("exit_code"))
    if exit_code is None:
        exit_code = _as_int(status_sec.get("exit_code"))

    raw_exc = signals_sec.get("exit_exception")
    exit_exception = (
        raw_exc.strip() if isinstance(raw_exc, str) and raw_exc.strip() else None
    )

    events: List[Tuple[Optional[int], str]] = []
    for entry in _as_dict_list(signals_sec.get("signals_received")):
        sig_num = _as_int(entry.get("signal"))
        raw_name = entry.get("signal_name")
        sig_name = ""
        if isinstance(raw_name, str) and raw_name.strip():
            sig_name = raw_name.strip().upper()
        elif sig_num is not None:
            sig_name = _SIG_NUM_TO_NAME.get(sig_num, f"SIG{sig_num}")
        if sig_name:
            events.append((sig_num, sig_name))

    if not events:
        status_sig = status_sec.get("signal")
        status_sig_int = _as_int(status_sig)
        if status_sig_int is not None and status_sig_int > 0:
            sig_name = _SIG_NUM_TO_NAME.get(status_sig_int, f"SIG{status_sig_int}")
            events.append((status_sig_int, sig_name))
        elif isinstance(status_sig, str) and status_sig.strip():
            events.append((None, status_sig.strip().upper()))

    return exit_code, exit_exception, events


def _check_local_process_alive(
    pid: Optional[int],
    hostname: Optional[str],
    started_at_utc: Optional[float],
    expected_script: Optional[str],
) -> Optional[bool]:
    """Check whether a local PID is still the same running process.

    Returns ``True`` if verified alive locally, ``False`` if verified dead locally,
    or ``None`` if liveness cannot be verified (missing/invalid PID or remote host).
    """
    if pid is None or pid <= 0:
        return None
    try:
        from pubrun.capture.liveness import get_hostname, is_same_process

        local_host = get_hostname()
        if hostname and local_host and hostname != local_host:
            return None
        start_ts = started_at_utc if started_at_utc is not None else time.time()
        return bool(
            is_same_process(pid, start_ts, expected_script=expected_script)
        )
    except Exception:
        return None


def _evaluate_applicability(
    manifest: Optional[Dict[str, Any]],
    *,
    lock_data: Optional[Dict[str, Any]] = None,
    run_status: Optional[str] = None,
) -> Tuple[bool, bool]:
    """Return ``(applicable, is_dead_pid_running)`` for a run."""
    if isinstance(run_status, str):
        norm_status = run_status.strip().lower()
        if norm_status in _NON_APPLICABLE_RUN_STATUSES:
            return False, False
        if norm_status in _APPLICABLE_RUN_STATUSES:
            return True, False

    if manifest is None:
        if isinstance(lock_data, dict):
            pid = _as_int(lock_data.get("pid"))
            hostname = _unwrap_hostname(lock_data.get("hostname"))
            started_at = _as_finite_float(lock_data.get("started_at_utc"))
            raw_script = lock_data.get("script")
            expected_script = (
                raw_script.strip()
                if isinstance(raw_script, str) and raw_script.strip()
                else None
            )
            alive = _check_local_process_alive(
                pid, hostname, started_at, expected_script
            )
            if alive is not True and lock_data.get("exec_wrapper") is True:
                wrapper_pid = _as_int(lock_data.get("wrapper_pid"))
                if wrapper_pid is not None and wrapper_pid > 0 and wrapper_pid != pid:
                    wrapper_alive = _check_local_process_alive(
                        wrapper_pid, hostname, started_at, expected_script
                    )
                    if wrapper_alive is True:
                        alive = True
            if alive is True:
                return False, False
            return True, False
        return False, False

    if not isinstance(manifest, dict):
        return False, False

    status_sec = _as_dict(manifest.get("status"))
    raw_outcome = status_sec.get("outcome")
    outcome = (
        raw_outcome.strip().lower()
        if isinstance(raw_outcome, str) and raw_outcome.strip()
        else None
    )

    if outcome == "running":
        process_sec = _as_dict(manifest.get("process"))
        host_sec = _as_dict(manifest.get("host"))
        timing_sec = _as_dict(manifest.get("timing"))
        inv_sec = _as_dict(manifest.get("invocation"))
        script_sec = _as_dict(inv_sec.get("script"))
        exec_sec = _as_dict(inv_sec.get("executable"))

        pid = _as_int(process_sec.get("pid"))
        hostname = _unwrap_hostname(host_sec.get("hostname"))
        started_at = _as_finite_float(timing_sec.get("started_at_utc"))
        raw_script = script_sec.get("basename")
        if not (isinstance(raw_script, str) and raw_script.strip()):
            raw_script = exec_sec.get("basename")
        lock_script: Optional[str] = None
        if isinstance(lock_data, dict):
            raw_lock_script = lock_data.get("script")
            if isinstance(raw_lock_script, str) and raw_lock_script.strip():
                lock_script = raw_lock_script.strip()
        expected_script = (
            raw_script.strip()
            if isinstance(raw_script, str) and raw_script.strip()
            else lock_script
        )
        alive = _check_local_process_alive(
            pid, hostname, started_at, expected_script
        )
        if (
            alive is not True
            and isinstance(lock_data, dict)
            and lock_data.get("exec_wrapper") is True
        ):
            wrapper_pid = _as_int(lock_data.get("wrapper_pid"))
            if wrapper_pid is not None and wrapper_pid > 0 and wrapper_pid != pid:
                wrapper_host = hostname or _unwrap_hostname(lock_data.get("hostname"))
                wrapper_start = (
                    started_at
                    if started_at is not None
                    else _as_finite_float(lock_data.get("started_at_utc"))
                )
                wrapper_script = expected_script or lock_script
                wrapper_alive = _check_local_process_alive(
                    wrapper_pid, wrapper_host, wrapper_start, wrapper_script
                )
                if wrapper_alive is True:
                    alive = True
        if alive is False:
            return True, True
        return False, False

    if outcome in _APPLICABLE_OUTCOMES:
        return True, False

    exit_code, exit_exception, signal_events = _extract_signal_info(manifest)

    if exit_code is not None and exit_code != 0:
        return True, False

    if exit_exception is not None and exit_exception not in _CLEAN_EXIT_EXCEPTIONS:
        return True, False

    for _sig_num, sig_name in signal_events:
        if sig_name in _LETHAL_OR_INTERRUPT_SIGNALS:
            return True, False

    if outcome in ("completed", "ghost"):
        return False, False

    return False, False


def is_crash_diagnostic_applicable(
    manifest: Optional[Dict[str, Any]],
    *,
    lock_data: Optional[Dict[str, Any]] = None,
    run_status: Optional[str] = None,
) -> bool:
    """Return True if crash root-cause diagnostics should run for this run."""
    try:
        applicable, _dead_pid = _evaluate_applicability(
            manifest, lock_data=lock_data, run_status=run_status
        )
        return applicable
    except Exception:
        return False


def _parse_slurm_mem_per_node(manifest: Optional[Dict[str, Any]]) -> Optional[float]:
    """Parse plain ``SLURM_MEM_PER_NODE`` from ``manifest.environment.variables``."""
    if not isinstance(manifest, dict):
        return None
    env_sec = _as_dict(manifest.get("environment"))
    for entry in _as_dict_list(env_sec.get("variables")):
        if entry.get("name") != "SLURM_MEM_PER_NODE":
            continue
        raw_val = entry.get("value")
        plain_str: Optional[str] = None
        if isinstance(raw_val, dict):
            if raw_val.get("representation") == "plain":
                inner = raw_val.get("value")
                if isinstance(inner, str):
                    plain_str = inner
                elif _is_int(inner):
                    plain_str = str(inner)
        elif isinstance(raw_val, str):
            plain_str = raw_val
        elif _is_int(raw_val):
            plain_str = str(raw_val)

        if not plain_str:
            return None
        match = _SLURM_MEM_RE.match(plain_str)
        if not match:
            return None
        try:
            qty = float(match.group(1))
        except ValueError:
            return None
        if not math.isfinite(qty) or qty <= 0.0:
            return None
        unit = match.group(2)
        mult = _SLURM_MEM_MULTIPLIERS.get(unit.upper(), 1024 ** 2) if unit else 1024 ** 2
        total = qty * mult
        if not math.isfinite(total) or total <= 0.0:
            return None
        return total
    return None


def _collect_text_sources(
    manifest: Optional[Dict[str, Any]],
    log_tails: List[Tuple[str, str]],
) -> List[Tuple[str, str]]:
    """Collect ``(source_label, text)`` pairs from exception, errors, and log tails."""
    sources: List[Tuple[str, str]] = []
    if isinstance(manifest, dict):
        signals_sec = _as_dict(manifest.get("signals"))
        raw_exc = signals_sec.get("exit_exception")
        if isinstance(raw_exc, str) and raw_exc.strip():
            sources.append(("signals.exit_exception", raw_exc))

        errors_sec = _as_dict(manifest.get("errors"))
        for rec in _as_dict_list(errors_sec.get("records")):
            kind = rec.get("kind")
            src_label = (
                "errors.records (capture-error)"
                if kind == "capture-error"
                else "errors.records"
            )
            parts: List[str] = []
            for key in ("type", "message", "traceback"):
                val = rec.get(key)
                if isinstance(val, str) and val.strip():
                    parts.append(val)
            if parts:
                sources.append((src_label, "\n".join(parts)))

    for log_name, log_text in log_tails:
        if log_text:
            sources.append((log_name, log_text))

    return sources


def _match_patterns_in_sources(
    sources: Sequence[Tuple[str, str]],
    patterns: Sequence[Tuple[str, Pattern[str]]],
    *,
    max_matches: int = 3,
) -> List[Tuple[str, str, str]]:
    """Return up to ``max_matches`` ``(source, signal_name, sanitized_line)`` tuples."""
    matches: List[Tuple[str, str, str]] = []
    seen: Set[Tuple[str, str, str]] = set()
    for src, text in sources:
        for line in text.splitlines():
            if not line.strip():
                continue
            for sig_name, pat in patterns:
                if pat.search(line):
                    excerpt = _sanitize_excerpt(line)
                    if not excerpt:
                        continue
                    key = (src, sig_name, excerpt)
                    if key not in seen:
                        seen.add(key)
                        matches.append(key)
                        if len(matches) >= max_matches:
                            return matches
                    break
    return matches


def _make_evidence(source: str, signal: str, detail: str) -> Dict[str, str]:
    return {
        "source": _strip_ansi_and_controls(source),
        "signal": _strip_ansi_and_controls(signal),
        "detail": _sanitize_excerpt(detail),
    }


def _make_candidate(
    *,
    rank_score: int,
    rule_id: str,
    category: str,
    confidence: str,
    evidence_basis: str,
    summary: str,
    evidence: List[Dict[str, str]],
    suggestions: List[str],
) -> Tuple[int, Dict[str, Any]]:
    safe_summary = _redact_text_safe(_strip_ansi_and_controls(summary))
    safe_suggestions = [
        _redact_text_safe(_strip_ansi_and_controls(s))
        for s in suggestions
        if isinstance(s, str) and s.strip()
    ]
    cand: Dict[str, Any] = {
        "rank": 0,
        "rule_id": rule_id,
        "category": category,
        "confidence": confidence,
        "evidence_basis": evidence_basis,
        "summary": safe_summary,
        "evidence": evidence,
        "suggestions": safe_suggestions,
    }
    return rank_score, cand


def _eval_gpu_oom(
    manifest: Optional[Dict[str, Any]],
    sources: Sequence[Tuple[str, str]],
) -> Optional[Tuple[int, Dict[str, Any]]]:
    matches = _match_patterns_in_sources(sources, _GPU_OOM_DIRECT_PATTERNS)

    if not matches:
        for src, text in sources:
            if not _GPU_RESOURCE_EXHAUSTED_RE.search(text):
                continue
            if not _GPU_CONTEXT_RE.search(text):
                continue
            for line in text.splitlines():
                if _GPU_RESOURCE_EXHAUSTED_RE.search(line):
                    excerpt = _sanitize_excerpt(line)
                    if excerpt:
                        matches.append((src, "resource_exhausted_gpu", excerpt))
                        break
            if matches:
                break

    if not matches:
        return None

    evidence = [_make_evidence(src, sig, detail) for src, sig, detail in matches]

    gpu_desc: Optional[str] = None
    if isinstance(manifest, dict):
        hw = _as_dict(manifest.get("hardware"))
        gpu_parts: List[str] = []
        for gpu in _as_dict_list(hw.get("gpus")):
            raw_model = gpu.get("model")
            model = _sanitize_excerpt(raw_model, max_len=80) if isinstance(raw_model, str) and raw_model.strip() else "GPU"
            vram = _as_positive_finite_float(gpu.get("memory_total_bytes"))
            if vram is not None:
                gpu_parts.append(f"{model} ({_format_bytes(vram)} VRAM)")
            elif isinstance(raw_model, str) and raw_model.strip():
                gpu_parts.append(model)
        if gpu_parts:
            gpu_desc = ", ".join(gpu_parts[:4])
            evidence.append(
                _make_evidence("hardware.gpus", "gpu_hardware", gpu_desc)
            )

    summary = "GPU memory allocation failed (device out of memory)"
    if gpu_desc:
        summary += f" on {gpu_desc}"
    summary += "."

    suggestions = [
        "Reduce batch size, sequence length, or model memory footprint (for example fp16/bf16 or gradient checkpointing).",
        "Free unused device caches between steps or request a GPU with larger VRAM.",
    ]
    return _make_candidate(
        rank_score=_RANK_GPU_OOM_OBSERVED,
        rule_id="gpu_oom",
        category="GPU Out of Memory",
        confidence="high",
        evidence_basis="observed",
        summary=summary,
        evidence=evidence,
        suggestions=suggestions,
    )


def _eval_host_oom(
    manifest: Optional[Dict[str, Any]],
    sources: Sequence[Tuple[str, str]],
    *,
    is_abrupt_death: bool,
    rss_samples: Sequence[float],
) -> Optional[Tuple[int, Dict[str, Any]]]:
    observed_matches = _match_patterns_in_sources(sources, _HOST_OOM_OBSERVED_PATTERNS)

    hw = _as_dict(manifest.get("hardware")) if isinstance(manifest, dict) else {}
    res = _as_dict(manifest.get("resources")) if isinstance(manifest, dict) else {}
    host_mem = _as_positive_finite_float(hw.get("memory_total_bytes"))
    slurm_mem = _parse_slurm_mem_per_node(manifest)

    mem_ceiling: Optional[float] = None
    ceiling_source: Optional[str] = None
    if host_mem is not None and slurm_mem is not None:
        if slurm_mem <= host_mem:
            mem_ceiling = slurm_mem
            ceiling_source = "SLURM_MEM_PER_NODE"
        else:
            mem_ceiling = host_mem
            ceiling_source = "hardware.memory_total_bytes"
    elif slurm_mem is not None:
        mem_ceiling = slurm_mem
        ceiling_source = "SLURM_MEM_PER_NODE"
    elif host_mem is not None:
        mem_ceiling = host_mem
        ceiling_source = "hardware.memory_total_bytes"

    peak_rss = _as_positive_finite_float(res.get("peak_rss_bytes"))
    peak_tree_rss = _as_positive_finite_float(res.get("peak_tree_rss_bytes"))
    best_peak_rss: Optional[float] = None
    peak_rss_field = "resources.peak_rss_bytes"
    if peak_rss is not None and peak_tree_rss is not None:
        if peak_tree_rss >= peak_rss:
            best_peak_rss = peak_tree_rss
            peak_rss_field = "resources.peak_tree_rss_bytes"
        else:
            best_peak_rss = peak_rss
    elif peak_tree_rss is not None:
        best_peak_rss = peak_tree_rss
        peak_rss_field = "resources.peak_tree_rss_bytes"
    elif peak_rss is not None:
        best_peak_rss = peak_rss

    sys_mem = _as_dict(res.get("system_memory"))
    min_avail_sec = _as_dict(sys_mem.get("min_available"))
    min_avail_bytes = _as_finite_float(min_avail_sec.get("available_bytes"))
    if min_avail_bytes is not None and min_avail_bytes < 0.0:
        min_avail_bytes = None
    sys_mem_total = (
        _as_positive_finite_float(min_avail_sec.get("total_bytes"))
        or _as_positive_finite_float(_as_dict(sys_mem.get("last")).get("total_bytes"))
        or _as_positive_finite_float(_as_dict(sys_mem.get("start")).get("total_bytes"))
        or host_mem
    )

    peak_ratio: Optional[float] = (
        best_peak_rss / mem_ceiling
        if best_peak_rss is not None and mem_ceiling is not None
        else None
    )
    min_avail_ratio: Optional[float] = (
        min_avail_bytes / sys_mem_total
        if min_avail_bytes is not None and sys_mem_total is not None
        else None
    )

    rising_trajectory = False
    if len(rss_samples) >= 3 and mem_ceiling is not None:
        non_decreasing = all(
            rss_samples[i] <= rss_samples[i + 1]
            for i in range(len(rss_samples) - 1)
        )
        if (
            non_decreasing
            and rss_samples[0] > 0.0
            and rss_samples[-1] >= 1.25 * rss_samples[0]
            and rss_samples[-1] >= 0.70 * mem_ceiling
        ):
            rising_trajectory = True

    suggestions = [
        "Inspect memory usage over time with `pubrun mem` or `pubrun res`.",
        "Reduce batch size, worker count, or in-memory buffers, or request more host memory (for example Slurm `--mem`).",
    ]

    if observed_matches:
        evidence = [
            _make_evidence(src, sig, detail) for src, sig, detail in observed_matches
        ]
        if best_peak_rss is not None and mem_ceiling is not None and peak_ratio is not None:
            evidence.append(
                _make_evidence(
                    peak_rss_field,
                    "peak_rss_vs_ceiling",
                    f"Peak RSS {_format_bytes(best_peak_rss)} reached {peak_ratio * 100:.1f}% of {_format_bytes(mem_ceiling)} ({ceiling_source}).",
                )
            )
        return _make_candidate(
            rank_score=_RANK_HOST_OOM_OBSERVED,
            rule_id="host_oom",
            category="Host Out of Memory",
            confidence="high",
            evidence_basis="observed",
            summary="Host memory allocation failed or the process was terminated by an OOM killer.",
            evidence=evidence,
            suggestions=suggestions,
        )

    if not is_abrupt_death:
        return None

    # Inferred High tier
    high_evidence: List[Dict[str, str]] = []
    if peak_ratio is not None and peak_ratio >= 0.85 and best_peak_rss is not None and mem_ceiling is not None:
        high_evidence.append(
            _make_evidence(
                peak_rss_field,
                "peak_rss_near_limit",
                f"Peak RSS {_format_bytes(best_peak_rss)} reached {peak_ratio * 100:.1f}% of {_format_bytes(mem_ceiling)} ({ceiling_source}) before abrupt termination.",
            )
        )
    low_avail_high = (
        (min_avail_ratio is not None and min_avail_ratio <= 0.05)
        or (min_avail_bytes is not None and min_avail_bytes <= 256.0 * 1024.0 * 1024.0)
    )
    if low_avail_high and min_avail_bytes is not None:
        pct_part = (
            f" ({min_avail_ratio * 100:.1f}% of {_format_bytes(sys_mem_total)})"
            if min_avail_ratio is not None and sys_mem_total is not None
            else ""
        )
        high_evidence.append(
            _make_evidence(
                "resources.system_memory.min_available",
                "system_memory_exhausted",
                f"Host available memory dropped to {_format_bytes(min_avail_bytes)}{pct_part} before abrupt termination.",
            )
        )

    if high_evidence:
        return _make_candidate(
            rank_score=_RANK_HOST_OOM_INFERRED_HIGH,
            rule_id="host_oom",
            category="Host Out of Memory",
            confidence="high",
            evidence_basis="inferred",
            summary="Abrupt termination corroborated by host memory exhaustion near the available limit.",
            evidence=high_evidence,
            suggestions=suggestions,
        )

    # Inferred Medium tier
    med_evidence: List[Dict[str, str]] = []
    if min_avail_ratio is not None and min_avail_ratio <= 0.10 and min_avail_bytes is not None and sys_mem_total is not None:
        med_evidence.append(
            _make_evidence(
                "resources.system_memory.min_available",
                "system_memory_low",
                f"Host available memory dropped to {_format_bytes(min_avail_bytes)} ({min_avail_ratio * 100:.1f}% of {_format_bytes(sys_mem_total)}) before abrupt termination.",
            )
        )
    if peak_ratio is not None and peak_ratio >= 0.75 and best_peak_rss is not None and mem_ceiling is not None:
        med_evidence.append(
            _make_evidence(
                peak_rss_field,
                "peak_rss_elevated",
                f"Peak RSS {_format_bytes(best_peak_rss)} reached {peak_ratio * 100:.1f}% of {_format_bytes(mem_ceiling)} ({ceiling_source}) before abrupt termination.",
            )
        )
    if rising_trajectory and mem_ceiling is not None:
        growth = rss_samples[-1] / rss_samples[0]
        pct = (rss_samples[-1] / mem_ceiling) * 100.0
        med_evidence.append(
            _make_evidence(
                "events.jsonl",
                "rising_rss_trajectory",
                f"RSS rose monotonically {growth:.2f}x from {_format_bytes(rss_samples[0])} to {_format_bytes(rss_samples[-1])} ({pct:.1f}% of {_format_bytes(mem_ceiling)}).",
            )
        )

    if med_evidence:
        return _make_candidate(
            rank_score=_RANK_HOST_OOM_INFERRED_MEDIUM,
            rule_id="host_oom",
            category="Host Out of Memory",
            confidence="medium",
            evidence_basis="inferred",
            summary="Abrupt termination accompanied by high or climbing host memory usage (likely OOM).",
            evidence=med_evidence,
            suggestions=suggestions,
        )

    return None


def _eval_disk_space_or_quota(
    manifest: Optional[Dict[str, Any]],
    sources: Sequence[Tuple[str, str]],
) -> Optional[Tuple[int, Dict[str, Any]]]:
    matches = _match_patterns_in_sources(sources, _DISK_SPACE_PATTERNS)
    if not matches:
        return None

    evidence = [_make_evidence(src, sig, detail) for src, sig, detail in matches]

    mounts: List[str] = []
    if isinstance(manifest, dict):
        fs_sec = _as_dict(manifest.get("filesystem"))
        for key in ("run_dir", "output_dir", "tmpdir"):
            info = _as_dict(fs_sec.get(key))
            mp = info.get("mount_point")
            if isinstance(mp, str) and mp.strip():
                safe_mp = _sanitize_excerpt(mp, max_len=100)
                if safe_mp:
                    label = f"{key}={safe_mp}"
                    if label not in mounts:
                        mounts.append(label)

    suggestions = [
        "Check free disk space, inode counts, and user/project storage quotas (`df -h`, `df -i`).",
        "Remove stale temporary or checkpoint files, or redirect outputs and `TMPDIR` to a filesystem with more capacity.",
    ]
    if mounts:
        suggestions.insert(
            0,
            f"Inspect disk space and quota limits on recorded mount points: {', '.join(mounts)}.",
        )

    return _make_candidate(
        rank_score=_RANK_DISK_SPACE_OBSERVED,
        rule_id="disk_space_or_quota",
        category="Disk Space / Quota Exhausted",
        confidence="high",
        evidence_basis="observed",
        summary="Storage write failed because the target filesystem ran out of space or exceeded its quota.",
        evidence=evidence,
        suggestions=suggestions,
    )


def _eval_timeout(
    manifest: Optional[Dict[str, Any]],
    lock_data: Optional[Dict[str, Any]],
    sources: Sequence[Tuple[str, str]],
    *,
    exit_code: Optional[int],
    signal_events: Sequence[Tuple[Optional[int], str]],
) -> Optional[Tuple[int, Dict[str, Any]]]:
    scheduler: Dict[str, Any] = {}
    if isinstance(manifest, dict):
        scheduler = _as_dict(manifest.get("scheduler"))
    if not scheduler and isinstance(lock_data, dict):
        scheduler = _as_dict(lock_data.get("scheduler"))
    raw_sched_kind = scheduler.get("kind")
    sched_kind = (
        raw_sched_kind.strip().lower()
        if isinstance(raw_sched_kind, str) and raw_sched_kind.strip()
        else None
    )

    sig_names = [name for _num, name in signal_events]
    if exit_code is not None and exit_code > 0 and exit_code in _EXIT_CODE_TO_SIGNAL:
        ec_sig = _EXIT_CODE_TO_SIGNAL[exit_code]
        if ec_sig not in sig_names:
            sig_names.append(ec_sig)

    observed_evidence: List[Dict[str, str]] = []
    for src, sig, detail in _match_patterns_in_sources(sources, _TIMEOUT_TEXT_PATTERNS):
        observed_evidence.append(_make_evidence(src, sig, detail))

    if exit_code == 124:
        observed_evidence.append(
            _make_evidence(
                "signals.exit_code",
                "exit_code_124",
                "Process exited with code 124 (GNU timeout limit reached).",
            )
        )
    if "SIGXCPU" in sig_names:
        observed_evidence.append(
            _make_evidence(
                "signals",
                "sigxcpu",
                "Process received SIGXCPU (CPU time limit exceeded).",
            )
        )
    if "SIGALRM" in sig_names:
        observed_evidence.append(
            _make_evidence(
                "signals",
                "sigalrm",
                "Process received SIGALRM (wall-clock alarm/timeout triggered).",
            )
        )

    suggestions = [
        "Increase the configured wall-time or CPU-time limit (for example Slurm `--time` or command timeout).",
        "Add periodic checkpointing/resume support or inspect slow phases in `events.jsonl`.",
    ]

    if observed_evidence:
        return _make_candidate(
            rank_score=_RANK_TIMEOUT_OBSERVED,
            rule_id="timeout",
            category="Execution Timeout / Wall-Time Limit",
            confidence="high",
            evidence_basis="observed",
            summary="Execution terminated due to a wall-time, CPU-time, or operation timeout limit.",
            evidence=observed_evidence,
            suggestions=suggestions,
        )

    # Inferred Medium tier: SIGUSR1/SIGUSR2 preceding SIGTERM, or SIGTERM inside Slurm allocation.
    inferred_evidence: List[Dict[str, str]] = []
    ordered_names = [name for _num, name in signal_events]
    if "SIGTERM" in ordered_names:
        last_term_idx = max(
            idx for idx, name in enumerate(ordered_names) if name == "SIGTERM"
        )
        prior_usr = [
            name
            for name in ordered_names[:last_term_idx]
            if name in ("SIGUSR1", "SIGUSR2")
        ]
        if prior_usr:
            inferred_evidence.append(
                _make_evidence(
                    "signals.signals_received",
                    "warning_signal_before_sigterm",
                    f"Received {prior_usr[0]} warning signal before SIGTERM (typical scheduler wall-time preemption).",
                )
            )

    if sched_kind == "slurm" and "SIGTERM" in sig_names:
        job_id = scheduler.get("job_id")
        job_note = (
            f" (Slurm job {_sanitize_excerpt(job_id, max_len=40)})"
            if isinstance(job_id, str) and job_id.strip()
            else ""
        )
        inferred_evidence.append(
            _make_evidence(
                "scheduler",
                "slurm_sigterm",
                f"Process received SIGTERM inside a Slurm allocation{job_note}; check `sacct` for TIMEOUT or PREEMPTED state.",
            )
        )

    if inferred_evidence:
        return _make_candidate(
            rank_score=_RANK_TIMEOUT_INFERRED_MEDIUM,
            rule_id="timeout",
            category="Execution Timeout / Wall-Time Limit",
            confidence="medium",
            evidence_basis="inferred",
            summary="Termination signal pattern suggests a scheduler wall-time limit or preemption.",
            evidence=inferred_evidence,
            suggestions=suggestions,
        )

    return None


def _eval_signal_abort(
    manifest: Optional[Dict[str, Any]],
    sources: Sequence[Tuple[str, str]],
    *,
    exit_code: Optional[int],
    signal_events: Sequence[Tuple[Optional[int], str]],
) -> Optional[Tuple[int, Dict[str, Any]]]:
    sig_names = [name for _num, name in signal_events]
    if exit_code is not None and exit_code > 0 and exit_code in _EXIT_CODE_TO_SIGNAL:
        ec_sig = _EXIT_CODE_TO_SIGNAL[exit_code]
        if ec_sig not in sig_names:
            sig_names.append(ec_sig)

    # Tier 1: Native crash signals or crash log messages.
    native_sigs = [s for s in sig_names if s in _NATIVE_CRASH_SIGNALS]
    native_text = _match_patterns_in_sources(sources, _NATIVE_CRASH_TEXT_PATTERNS)
    if native_sigs or native_text:
        evidence: List[Dict[str, str]] = []
        for s in native_sigs:
            ec_note = f" (exit code {exit_code})" if exit_code is not None else ""
            evidence.append(
                _make_evidence(
                    "signals",
                    s.lower(),
                    f"Fatal native crash signal {s} recorded{ec_note}.",
                )
            )
        for src, sig, detail in native_text:
            evidence.append(_make_evidence(src, sig, detail))
        label = ", ".join(native_sigs) if native_sigs else "native crash"
        return _make_candidate(
            rank_score=_RANK_SIGNAL_NATIVE_CRASH,
            rule_id="signal_abort",
            category="Signal / Native Abort",
            confidence="high",
            evidence_basis="observed",
            summary=f"Process aborted with a fatal native crash ({label}).",
            evidence=evidence,
            suggestions=[
                "Re-run with `python -X faulthandler` to capture the native call stack.",
                "Verify compiled extension/library ABI compatibility (for example NumPy, PyTorch, CUDA, or system shared libraries).",
            ],
        )

    # Tier 2: Termination or interruption signals.
    term_sigs = [s for s in sig_names if s in _TERMINATION_SIGNALS]
    if term_sigs:
        primary_sig = term_sigs[-1]
        ec_note = f" (exit code {exit_code})" if exit_code is not None else ""
        evidence = [
            _make_evidence(
                "signals",
                s.lower(),
                f"Process terminated after {s}{ec_note}.",
            )
            for s in term_sigs
        ]
        if primary_sig == "SIGPIPE":
            summary = "Process stopped with SIGPIPE because a downstream pipe consumer closed early (broken pipe)."
            suggestions = [
                "Check the downstream command in the shell pipeline (for example `head` closing stdout early).",
                "Handle `BrokenPipeError` explicitly if early pipe closure is expected.",
            ]
        elif primary_sig == "SIGKILL":
            summary = "Process was forcefully killed by SIGKILL (exit 137 / -9), which cannot be caught by the process."
            suggestions = [
                "Check kernel logs (`dmesg`) or scheduler accounting (`sacct`) to distinguish OOM kills, wall-time kills, and manual `kill -9`.",
            ]
        else:
            summary = f"Process terminated after receiving {primary_sig}{ec_note}."
            suggestions = [
                "Verify whether the run was stopped by a user interrupt, scheduler cancellation, or terminal hangup.",
                "For long interactive runs, use a batch scheduler or terminal multiplexer (`tmux`/`screen`).",
            ]
        return _make_candidate(
            rank_score=_RANK_SIGNAL_TERMINATION,
            rule_id="signal_abort",
            category="Signal / Native Abort",
            confidence="high",
            evidence_basis="observed",
            summary=summary,
            evidence=evidence,
            suggestions=suggestions,
        )

    # Tier 3: Child subprocess terminated by a fatal signal.
    if isinstance(manifest, dict):
        subproc_evidence: List[Dict[str, str]] = []
        first_cmd = "child subprocess"
        for sub in _as_dict_list(manifest.get("subprocesses")):
            sub_ec = _as_int(sub.get("exit_code"))
            if sub_ec is None:
                continue
            if sub_ec < 0 or sub_ec in _SUBPROCESS_FATAL_EXIT_CODES:
                raw_argv = sub.get("argv")
                cmd_raw: Any = None
                if isinstance(raw_argv, list) and raw_argv:
                    cmd_raw = raw_argv[0]
                elif sub.get("resolved_executable"):
                    cmd_raw = sub.get("resolved_executable")
                cmd = _sanitize_excerpt(cmd_raw, max_len=80) or "<unknown>"
                if not subproc_evidence:
                    first_cmd = cmd
                sig_label = _EXIT_CODE_TO_SIGNAL.get(sub_ec, f"signal {abs(sub_ec)}" if sub_ec < 0 else f"exit {sub_ec}")
                subproc_evidence.append(
                    _make_evidence(
                        "subprocesses",
                        "child_subprocess_signal",
                        f"Child subprocess '{cmd}' exited with fatal signal {sig_label} (exit code {sub_ec}).",
                    )
                )
        if subproc_evidence:
            return _make_candidate(
                rank_score=_RANK_SIGNAL_SUBPROCESS,
                rule_id="signal_abort",
                category="Signal / Native Abort",
                confidence="medium",
                evidence_basis="observed",
                summary=f"Child subprocess '{first_cmd}' terminated via a fatal signal.",
                evidence=subproc_evidence[:3],
                suggestions=[
                    f"Inspect logs and resource usage for child subprocess '{first_cmd}'.",
                    "Reproduce the child command directly to isolate native crashes or memory limits.",
                ],
            )

    return None


def _eval_network_iowait(
    manifest: Optional[Dict[str, Any]],
    sources: Sequence[Tuple[str, str]],
) -> Optional[Tuple[int, Dict[str, Any]]]:
    network_mounts: List[str] = []
    if isinstance(manifest, dict):
        fs_sec = _as_dict(manifest.get("filesystem"))
        for key in ("run_dir", "output_dir", "tmpdir"):
            info = _as_dict(fs_sec.get(key))
            if info.get("is_network") is True:
                fstype = _sanitize_excerpt(info.get("fstype"), max_len=32) or "network"
                mp = _sanitize_excerpt(info.get("mount_point"), max_len=80) or key
                network_mounts.append(f"{key} ({fstype} at {mp})")

    git_timeout = False
    if isinstance(manifest, dict):
        git_cs = _as_dict(_as_dict(manifest.get("git")).get("capture_state"))
        git_timeout = git_cs.get("status") == "timeout"

    res = _as_dict(manifest.get("resources")) if isinstance(manifest, dict) else {}
    iowait_sec = _as_dict(res.get("system_iowait_pct"))
    iowait_max = _as_finite_float(iowait_sec.get("max"))
    if iowait_max is not None and iowait_max < 0.0:
        iowait_max = None
    iowait_last = _as_finite_float(iowait_sec.get("last"))
    if iowait_last is not None and iowait_last < 0.0:
        iowait_last = None

    suggestions = [
        "Stage high-throughput input/output and temporary files onto node-local scratch storage (`$TMPDIR`) instead of network mounts.",
        "Check network filesystem (NFS/Lustre/GPFS) server health and reduce concurrent metadata operations.",
    ]

    # Observed High tier
    obs_matches = _match_patterns_in_sources(sources, _NETWORK_FS_OBSERVED_PATTERNS)
    if network_mounts:
        obs_matches.extend(
            _match_patterns_in_sources(sources, _NETWORK_FS_CONDITIONAL_PATTERNS)
        )
    if obs_matches:
        evidence = [
            _make_evidence(src, sig, detail) for src, sig, detail in obs_matches[:3]
        ]
        if network_mounts:
            evidence.append(
                _make_evidence(
                    "filesystem",
                    "network_mount",
                    f"Network filesystem mount(s) recorded: {', '.join(network_mounts)}.",
                )
            )
        return _make_candidate(
            rank_score=_RANK_NETWORK_IOWAIT_OBSERVED,
            rule_id="network_iowait",
            category="Network Filesystem / I/O Wait",
            confidence="high",
            evidence_basis="observed",
            summary="Network filesystem I/O error observed (stale file handle, unresponsive NFS server, or transport disconnect).",
            evidence=evidence,
            suggestions=suggestions,
        )

    peak_iowait = max(
        [v for v in (iowait_max, iowait_last) if v is not None],
        default=None,
    )
    if peak_iowait is None:
        return None

    iowait_parts: List[str] = []
    if iowait_max is not None:
        iowait_parts.append(f"max={iowait_max:.1f}%")
    if iowait_last is not None:
        iowait_parts.append(f"last={iowait_last:.1f}%")
    iowait_desc = ", ".join(iowait_parts)

    # Inferred Medium tier: >= 20% with network mount or git capture timeout
    if peak_iowait >= 20.0 and (network_mounts or git_timeout):
        evidence = [
            _make_evidence(
                "resources.system_iowait_pct",
                "high_node_iowait",
                f"Observed system_iowait_pct ({iowait_desc}); note that system_iowait_pct is a node-wide counter and indicative only.",
            )
        ]
        if network_mounts:
            evidence.append(
                _make_evidence(
                    "filesystem",
                    "network_mount",
                    f"Network filesystem mount(s) recorded: {', '.join(network_mounts)}.",
                )
            )
        if git_timeout:
            evidence.append(
                _make_evidence(
                    "git.capture_state",
                    "git_capture_timeout",
                    "Git metadata capture timed out during run startup/finalization.",
                )
            )
        return _make_candidate(
            rank_score=_RANK_NETWORK_IOWAIT_INFERRED_MEDIUM,
            rule_id="network_iowait",
            category="Network Filesystem / I/O Wait",
            confidence="medium",
            evidence_basis="inferred",
            summary=(
                f"Elevated node-wide I/O wait ({iowait_desc}) alongside network storage or metadata timeout "
                "(system_iowait_pct is a node-wide counter and indicative only; it does not prove this process caused the wait)."
            ),
            evidence=evidence,
            suggestions=suggestions,
        )

    # Inferred Low tier: >= 25% alone without network mount markers
    if peak_iowait >= 25.0:
        evidence = [
            _make_evidence(
                "resources.system_iowait_pct",
                "elevated_node_iowait",
                f"Observed system_iowait_pct ({iowait_desc}) without network mount markers; system_iowait_pct is a node-wide counter and indicative only.",
            )
        ]
        return _make_candidate(
            rank_score=_RANK_NETWORK_IOWAIT_INFERRED_LOW,
            rule_id="network_iowait",
            category="Network Filesystem / I/O Wait",
            confidence="low",
            evidence_basis="inferred",
            summary=(
                f"Elevated node-wide I/O wait ({iowait_desc}) detected "
                "(system_iowait_pct is a node-wide counter and indicative only; other jobs on the node may have caused the wait)."
            ),
            evidence=evidence,
            suggestions=suggestions,
        )

    return None


def _eval_python_exception_fallback(
    manifest: Optional[Dict[str, Any]],
    *,
    exit_exception: Optional[str],
) -> Optional[Tuple[int, Dict[str, Any]]]:
    evidence: List[Dict[str, str]] = []
    headline: Optional[str] = None

    if exit_exception and exit_exception not in _CLEAN_EXIT_EXCEPTIONS:
        sanitized = _sanitize_excerpt(exit_exception)
        if sanitized:
            headline = sanitized
            evidence.append(
                _make_evidence("signals.exit_exception", "unhandled_exception", sanitized)
            )

    if isinstance(manifest, dict):
        errors_sec = _as_dict(manifest.get("errors"))
        for rec in _as_dict_list(errors_sec.get("records")):
            if rec.get("kind") != "exception":
                continue
            exc_type = rec.get("type") if isinstance(rec.get("type"), str) else ""
            exc_msg = rec.get("message") if isinstance(rec.get("message"), str) else ""
            combined = f"{exc_type}: {exc_msg}".strip(": ").strip()
            if not combined and isinstance(rec.get("traceback"), str):
                tb_lines = [ln.strip() for ln in rec["traceback"].splitlines() if ln.strip()]
                combined = tb_lines[-1] if tb_lines else ""
            sanitized = _sanitize_excerpt(combined)
            if sanitized:
                if headline is None:
                    headline = sanitized
                evidence.append(
                    _make_evidence("errors.records", "exception_record", sanitized)
                )
                if len(evidence) >= 3:
                    break

    if not evidence or headline is None:
        return None

    return _make_candidate(
        rank_score=_RANK_PYTHON_EXCEPTION,
        rule_id="python_exception",
        category="Unhandled Python Exception",
        confidence="high",
        evidence_basis="observed",
        summary=f"Run failed with an unhandled Python exception: {headline}",
        evidence=evidence,
        suggestions=[
            "Inspect the full traceback in `stderr.log` or via `pubrun show <run> logs`.",
            "Fix the raised exception at the failing call site and re-run.",
        ],
    )


def _is_manifest_finalized(manifest: Optional[Dict[str, Any]]) -> bool:
    """Return True when ``manifest`` already carries a finalized terminal outcome."""
    if not isinstance(manifest, dict):
        return False
    status_sec = _as_dict(manifest.get("status"))
    raw_outcome = status_sec.get("outcome")
    return (
        isinstance(raw_outcome, str)
        and raw_outcome.strip().lower() in _FINALIZED_MANIFEST_OUTCOMES
    )


def _load_sidecar_if_unfinalized(
    run_path: Optional[Path],
    manifest: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    """Lazily read ``reconciliation.json`` via ``pubrun.status`` for unfinalized runs."""
    if run_path is None or _is_manifest_finalized(manifest):
        return None
    try:
        from pubrun.status import _load_reconciliation_sidecar

        return _load_reconciliation_sidecar(run_path)
    except Exception:
        return None


def _make_reconciliation_evidence(reconciliation: Dict[str, Any]) -> Dict[str, str]:
    """Build a sanitized evidence entry from a validated ``reconciliation.json`` sidecar."""
    raw_adapter = reconciliation.get("adapter")
    adapter = (
        _sanitize_excerpt(raw_adapter, max_len=64)
        if isinstance(raw_adapter, str) and raw_adapter.strip()
        else "unknown"
    )
    raw_reason = reconciliation.get("reason")
    reason = (
        _sanitize_excerpt(raw_reason, max_len=64)
        if isinstance(raw_reason, str) and raw_reason.strip()
        else "unknown"
    )
    raw_status = reconciliation.get("status")
    status = (
        _sanitize_excerpt(raw_status, max_len=32)
        if isinstance(raw_status, str) and raw_status.strip()
        else "unknown"
    )
    raw_conf = reconciliation.get("confidence")
    conf = (
        raw_conf.strip().lower()
        if isinstance(raw_conf, str) and raw_conf.strip().lower() in CONFIDENCE_LEVELS
        else "low"
    )
    raw_detail = reconciliation.get("detail")
    detail_text = (
        _sanitize_excerpt(raw_detail)
        if isinstance(raw_detail, str) and raw_detail.strip()
        else ""
    )
    parts = [
        f"adapter={adapter}",
        f"status={status}",
        f"reason={reason}",
        f"confidence={conf}",
    ]
    if detail_text:
        parts.append(detail_text)
    return _make_evidence(
        "reconciliation.json",
        f"reconciled_{reason}",
        "; ".join(parts),
    )


def _eval_reconciliation_candidate(
    reconciliation: Optional[Dict[str, Any]],
) -> Optional[Tuple[int, Dict[str, Any]]]:
    """Map canonical reconciliation reasons onto existing crash diagnostic ``RULE_IDS``."""
    if not isinstance(reconciliation, dict):
        return None
    raw_reason = reconciliation.get("reason")
    reason = raw_reason.strip().lower() if isinstance(raw_reason, str) else ""
    if reason not in ("oom_killed", "timeout", "cancelled", "preempted"):
        return None

    raw_adapter = reconciliation.get("adapter")
    adapter = (
        _sanitize_excerpt(raw_adapter, max_len=64)
        if isinstance(raw_adapter, str) and raw_adapter.strip()
        else "out-of-band"
    )
    raw_conf = reconciliation.get("confidence")
    confidence = (
        raw_conf.strip().lower()
        if isinstance(raw_conf, str) and raw_conf.strip().lower() in CONFIDENCE_LEVELS
        else "low"
    )
    evidence = [_make_reconciliation_evidence(reconciliation)]

    if reason == "oom_killed":
        return _make_candidate(
            rank_score=_RANK_HOST_OOM_OBSERVED,
            rule_id="host_oom",
            category="Host Out of Memory",
            confidence=confidence,
            evidence_basis="observed",
            summary=f"Host out-of-memory kill reported by {adapter} reconciliation.",
            evidence=evidence,
            suggestions=[
                "Inspect memory usage over time with `pubrun mem` or `pubrun res`.",
                "Reduce batch size, worker count, or in-memory buffers, or request more host memory (for example Slurm `--mem`).",
            ],
        )

    if reason == "timeout":
        return _make_candidate(
            rank_score=_RANK_TIMEOUT_OBSERVED,
            rule_id="timeout",
            category="Execution Timeout / Wall-Time Limit",
            confidence=confidence,
            evidence_basis="observed",
            summary=f"Execution terminated due to a wall-time or timeout limit reported by {adapter} reconciliation.",
            evidence=evidence,
            suggestions=[
                "Increase the configured wall-time or CPU-time limit (for example Slurm `--time` or command timeout).",
                "Add periodic checkpointing/resume support or inspect slow phases in `events.jsonl`.",
            ],
        )

    if reason == "preempted":
        summary = f"Run was preempted by the scheduler ({adapter} reconciliation)."
        suggestions = [
            "Check scheduler partition preemption policies and add periodic checkpointing/resume support.",
            "Re-submit on a non-preemptible partition if uninterrupted execution is required.",
        ]
    else:
        summary = f"Run was cancelled externally ({adapter} reconciliation)."
        suggestions = [
            "Verify whether the run was stopped by a user cancellation (`scancel`), scheduler policy, or dependency failure.",
            "Check scheduler accounting (`sacct`) and job logs for the cancellation source.",
        ]

    return _make_candidate(
        rank_score=_RANK_SIGNAL_TERMINATION,
        rule_id="signal_abort",
        category="Signal / Native Abort",
        confidence=confidence,
        evidence_basis="observed",
        summary=summary,
        evidence=evidence,
        suggestions=suggestions,
    )


def _eval_unknown_crash_fallback(
    missing_evidence: Sequence[str],
    *,
    exit_code: Optional[int],
    reconciliation: Optional[Dict[str, Any]] = None,
) -> Tuple[int, Dict[str, Any]]:
    evidence: List[Dict[str, str]] = []
    if exit_code is not None and exit_code != 0:
        evidence.append(
            _make_evidence(
                "signals.exit_code",
                "nonzero_exit",
                f"Process exited with non-zero exit code {exit_code} without a specific crash signature.",
            )
        )
    if reconciliation is not None:
        evidence.append(_make_reconciliation_evidence(reconciliation))
    if missing_evidence:
        evidence.append(
            _make_evidence(
                "telemetry",
                "missing_evidence",
                "Missing evidence: " + "; ".join(missing_evidence),
            )
        )
    elif reconciliation is None:
        evidence.append(
            _make_evidence(
                "telemetry",
                "no_signature_matched",
                "No known crash pattern or unhandled exception signature matched available telemetry.",
            )
        )

    missing_summary = (
        f" Missing evidence: {', '.join(missing_evidence)}."
        if missing_evidence
        else ""
    )
    return _make_candidate(
        rank_score=_RANK_UNKNOWN_CRASH,
        rule_id="unknown_crash",
        category="Unknown Crash",
        confidence="low",
        evidence_basis="inferred",
        summary=f"Insufficient telemetry to determine a specific crash root cause.{missing_summary}",
        evidence=evidence,
        suggestions=[
            'Enable console capture with `[console].capture_mode = "standard"` (or `import pubrun.full`) so stdout/stderr crash messages are preserved.',
            "Check external scheduler logs (`sacct`, job stderr) or system logs (`dmesg`) for out-of-band termination causes.",
        ],
    )


def diagnose_run(
    run_dir: Optional[Union[str, Path]],
    manifest: Optional[Dict[str, Any]] = None,
    *,
    lock_data: Optional[Dict[str, Any]] = None,
    run_status: Optional[str] = None,
) -> Dict[str, Any]:
    """Run deterministic, read-only crash root-cause diagnostics for a pubrun run.

    Always returns a strictly RFC 8259 JSON-serializable dictionary and never raises
    on malformed inputs or missing/unreadable files.
    """
    safe_manifest: Optional[Dict[str, Any]] = (
        manifest if isinstance(manifest, dict) else None
    )
    safe_lock: Optional[Dict[str, Any]] = (
        lock_data if isinstance(lock_data, dict) else None
    )

    run_path: Optional[Path] = None
    if run_dir is not None:
        try:
            run_path = Path(run_dir)
        except Exception:
            run_path = None

    reconciliation = _load_sidecar_if_unfinalized(run_path, safe_manifest)
    effective_run_status: Optional[str] = run_status
    if reconciliation is not None:
        raw_rec_status = reconciliation.get("status")
        if isinstance(raw_rec_status, str) and raw_rec_status.strip():
            effective_run_status = raw_rec_status.strip().lower()

    try:
        applicable, is_dead_pid_running = _evaluate_applicability(
            safe_manifest, lock_data=safe_lock, run_status=effective_run_status
        )
    except Exception:
        applicable, is_dead_pid_running = False, False

    if not applicable:
        return {
            "schema_version": CRASH_DIAG_SCHEMA_VERSION,
            "applicable": False,
            "status": "not_applicable",
            "active_phase": None,
            "top_cause": None,
            "candidates": [],
            "evidence_sources_checked": [],
            "missing_evidence": [],
        }

    evidence_sources_checked: List[str] = []
    missing_evidence: List[str] = []

    if safe_manifest is not None:
        evidence_sources_checked.append("manifest")
    else:
        missing_evidence.append("no finalized manifest.json")

    if safe_lock is not None:
        evidence_sources_checked.append("lock_file")

    if reconciliation is not None:
        evidence_sources_checked.append("reconciliation.json")

    # Read bounded console log tails.
    log_tails: List[Tuple[str, str]] = []
    any_log_found = False
    if run_path is not None:
        for log_name in _LOG_FILENAMES:
            lp = run_path / log_name
            ok, _st = _is_regular_non_symlink(lp)
            if ok:
                any_log_found = True
                evidence_sources_checked.append(log_name)
                tail = _read_log_tail(lp, max_bytes=_MAX_LOG_TAIL_BYTES)
                if tail:
                    log_tails.append((log_name, tail))

    console_disabled = False
    if safe_manifest is not None:
        cap_sec = _as_dict(safe_manifest.get("capture"))
        cons_sec = _as_dict(safe_manifest.get("console"))
        cmode = cons_sec.get("capture_mode") or cap_sec.get("console_capture_mode")
        if cmode == "off":
            console_disabled = True
    if not any_log_found:
        if console_disabled:
            missing_evidence.append("console capture disabled")
        else:
            missing_evidence.append("no console log files captured")

    # Stream events.jsonl in O(1) memory.
    event_ctx: Dict[str, Any] = {
        "exists": False,
        "active_phase": None,
        "phase_error": None,
        "rss_samples": [],
        "corrupt_lines": 0,
    }
    if run_path is not None:
        event_ctx = _read_event_crash_context(run_path / "events.jsonl")
    if event_ctx["exists"]:
        evidence_sources_checked.append("events.jsonl")
    else:
        missing_evidence.append("no events.jsonl")

    rss_samples: List[float] = list(event_ctx["rss_samples"])
    has_resource_metrics = bool(rss_samples)
    if safe_manifest is not None:
        res_sec = _as_dict(safe_manifest.get("resources"))
        if any(
            _as_positive_finite_float(res_sec.get(k)) is not None
            for k in ("peak_rss_bytes", "peak_tree_rss_bytes", "end_rss_bytes")
        ):
            has_resource_metrics = True
    if not has_resource_metrics:
        missing_evidence.append("no resource samples captured")

    exit_code, exit_exception, signal_events = _extract_signal_info(safe_manifest)
    if reconciliation is not None:
        if exit_code is None:
            rec_exit = _as_int(reconciliation.get("exit_code"))
            if rec_exit is not None:
                exit_code = rec_exit
        rec_sig_num = _as_int(reconciliation.get("signal"))
        if rec_sig_num is not None and rec_sig_num <= 0:
            rec_sig_num = None
        raw_rec_sig_name = reconciliation.get("signal_name")
        rec_sig_name = (
            raw_rec_sig_name.strip().upper()
            if isinstance(raw_rec_sig_name, str) and raw_rec_sig_name.strip()
            else None
        )
        if rec_sig_name is None and rec_sig_num is not None:
            rec_sig_name = _SIG_NUM_TO_NAME.get(rec_sig_num, f"SIG{rec_sig_num}")
        if rec_sig_name and not any(name == rec_sig_name for _n, name in signal_events):
            signal_events.append((rec_sig_num, rec_sig_name))

    status_sec = _as_dict(safe_manifest.get("status")) if safe_manifest else {}
    raw_outcome = status_sec.get("outcome")
    outcome = (
        raw_outcome.strip().lower()
        if isinstance(raw_outcome, str) and raw_outcome.strip()
        else None
    )
    norm_run_status = (
        effective_run_status.strip().lower()
        if isinstance(effective_run_status, str) and effective_run_status.strip()
        else None
    )
    sig_names_set = {name for _num, name in signal_events}
    is_abrupt_death = (
        outcome == "crashed"
        or norm_run_status == "crashed"
        or is_dead_pid_running
        or exit_code == 137
        or "SIGKILL" in sig_names_set
        or (safe_manifest is None and safe_lock is not None)
    )

    text_sources = _collect_text_sources(safe_manifest, log_tails)

    scored_candidates: List[Tuple[int, Dict[str, Any]]] = []
    for res_cand in (
        _eval_gpu_oom(safe_manifest, text_sources),
        _eval_host_oom(
            safe_manifest,
            text_sources,
            is_abrupt_death=is_abrupt_death,
            rss_samples=rss_samples,
        ),
        _eval_disk_space_or_quota(safe_manifest, text_sources),
        _eval_timeout(
            safe_manifest,
            safe_lock,
            text_sources,
            exit_code=exit_code,
            signal_events=signal_events,
        ),
        _eval_signal_abort(
            safe_manifest,
            text_sources,
            exit_code=exit_code,
            signal_events=signal_events,
        ),
        _eval_network_iowait(safe_manifest, text_sources),
    ):
        if res_cand is not None:
            scored_candidates.append(res_cand)

    rec_cand = _eval_reconciliation_candidate(reconciliation)
    if rec_cand is not None:
        rec_score, rec_obj = rec_cand
        existing_idx: Optional[int] = None
        for idx, (_ex_score, ex_obj) in enumerate(scored_candidates):
            if ex_obj.get("rule_id") == rec_obj["rule_id"]:
                existing_idx = idx
                break
        if existing_idx is None:
            scored_candidates.append((rec_score, rec_obj))
        else:
            ex_score, ex_obj = scored_candidates[existing_idx]
            ex_ev = ex_obj.get("evidence")
            if not isinstance(ex_ev, list):
                ex_ev = []
                ex_obj["evidence"] = ex_ev
            for ev_item in rec_obj.get("evidence", []):
                if ev_item not in ex_ev:
                    ex_ev.append(ev_item)
            if ex_obj.get("evidence_basis") != "observed":
                ex_obj["evidence_basis"] = "observed"
            ex_conf = str(ex_obj.get("confidence") or "low")
            rec_conf = str(rec_obj.get("confidence") or "low")
            if _CONFIDENCE_ORDER.get(rec_conf, 99) < _CONFIDENCE_ORDER.get(ex_conf, 99):
                ex_obj["confidence"] = rec_conf
            scored_candidates[existing_idx] = (max(ex_score, rec_score), ex_obj)

    diag_status = "diagnosed"
    if not scored_candidates:
        py_exc = _eval_python_exception_fallback(
            safe_manifest, exit_exception=exit_exception
        )
        if py_exc is not None:
            scored_candidates.append(py_exc)
        else:
            scored_candidates.append(
                _eval_unknown_crash_fallback(
                    missing_evidence,
                    exit_code=exit_code,
                    reconciliation=reconciliation,
                )
            )
            diag_status = "inconclusive"

    scored_candidates.sort(
        key=lambda item: (
            -item[0],
            _CONFIDENCE_ORDER.get(str(item[1].get("confidence")), 99),
            str(item[1].get("rule_id", "")),
        )
    )

    ranked_candidates: List[Dict[str, Any]] = []
    for idx, (_score, cand) in enumerate(scored_candidates, start=1):
        cand["rank"] = idx
        ranked_candidates.append(cand)

    top_cause: Optional[Dict[str, Any]] = (
        dict(ranked_candidates[0]) if ranked_candidates else None
    )
    active_phase = event_ctx.get("active_phase")
    if not isinstance(active_phase, str) or not active_phase:
        active_phase = None

    return {
        "schema_version": CRASH_DIAG_SCHEMA_VERSION,
        "applicable": True,
        "status": diag_status,
        "active_phase": active_phase,
        "top_cause": top_cause,
        "candidates": ranked_candidates,
        "evidence_sources_checked": evidence_sources_checked,
        "missing_evidence": missing_evidence,
    }


def _effective_color(use_color: bool) -> bool:
    if not use_color:
        return False
    try:
        from pubrun.report.output import get_color_mode

        mode = get_color_mode()
    except Exception:
        mode = None
    if mode == "never":
        return False
    if mode == "always":
        return True
    return not bool(os.environ.get("NO_COLOR", ""))


def _colorize(text: str, ansi_code: str, color_active: bool) -> str:
    if not color_active or not ansi_code or ansi_code == "2":
        return text
    return f"\033[{ansi_code}m{text}\033[0m"


def _format_confidence_badge(confidence: Any, color_active: bool) -> str:
    conf = str(confidence or "low").strip().lower()
    if conf not in _CONFIDENCE_ANSI:
        conf = "low"
    return _colorize(f"[{conf.upper()}]", _CONFIDENCE_ANSI[conf], color_active)


def format_crash_diagnosis_terse(
    diagnosis: Dict[str, Any],
    *,
    use_color: bool = False,
) -> str:
    """Format a concise, ASCII-safe crash diagnosis summary for ``pubrun inspect``."""
    if not isinstance(diagnosis, dict) or not diagnosis.get("applicable"):
        return ""

    color = _effective_color(use_color)
    crash_badge = _colorize("[CRASH ]", "31", color)
    status = _strip_ansi_and_controls(diagnosis.get("status") or "inconclusive")
    candidates = _as_dict_list(diagnosis.get("candidates"))
    top = _as_dict(diagnosis.get("top_cause")) or (candidates[0] if candidates else {})

    lines: List[str] = [f"{crash_badge} Crash Root-Cause Diagnosis ({status})"]

    if top:
        rank = _as_int(top.get("rank")) or 1
        conf_badge = _format_confidence_badge(top.get("confidence"), color)
        category = _strip_ansi_and_controls(
            top.get("category") or top.get("rule_id") or "Unknown Crash"
        )
        rule_id = _strip_ansi_and_controls(top.get("rule_id") or "unknown_crash")
        basis = _strip_ansi_and_controls(top.get("evidence_basis") or "inferred")
        summary = _redact_text_safe(_strip_ansi_and_controls(top.get("summary") or ""))
        lines.append(f"  #{rank} {conf_badge} {category} ({rule_id}, {basis}): {summary}")

    active_phase = _sanitize_excerpt(diagnosis.get("active_phase"))
    if active_phase:
        lines.append(f"  Active phase: {active_phase}")

    if len(candidates) > 1:
        others = [
            f"{_strip_ansi_and_controls(c.get('rule_id') or '?')} [{str(c.get('confidence') or 'low').upper()}]"
            for c in candidates[1:]
        ]
        lines.append("  Other candidates: " + ", ".join(others))

    raw_sugs = top.get("suggestions") if isinstance(top, dict) else None
    if isinstance(raw_sugs, list) and raw_sugs:
        first_sug = _redact_text_safe(_strip_ansi_and_controls(raw_sugs[0]))
        if first_sug:
            lines.append(f"  Next step: {first_sug}")

    lines.append("  Details: re-run with -v / --show-suggestions for full evidence.")
    return _to_ascii("\n".join(lines))


def format_crash_diagnosis_detail(
    diagnosis: Dict[str, Any],
    *,
    use_color: bool = False,
) -> str:
    """Format a full itemized, ASCII-safe crash diagnosis report for ``pubrun inspect -v``."""
    if not isinstance(diagnosis, dict) or not diagnosis.get("applicable"):
        return ""

    color = _effective_color(use_color)
    crash_badge = _colorize("[CRASH ]", "31", color)
    status = _strip_ansi_and_controls(diagnosis.get("status") or "inconclusive")
    candidates = _as_dict_list(diagnosis.get("candidates"))

    lines: List[str] = [f"{crash_badge} Crash Root-Cause Diagnosis ({status})"]

    active_phase = _sanitize_excerpt(diagnosis.get("active_phase"))
    if active_phase:
        lines.append(f"  Active phase: {active_phase}")

    for idx, cand in enumerate(candidates, start=1):
        rank = _as_int(cand.get("rank")) or idx
        conf_badge = _format_confidence_badge(cand.get("confidence"), color)
        category = _strip_ansi_and_controls(
            cand.get("category") or cand.get("rule_id") or "Unknown Crash"
        )
        rule_id = _strip_ansi_and_controls(cand.get("rule_id") or "unknown_crash")
        basis = _strip_ansi_and_controls(cand.get("evidence_basis") or "inferred")
        summary = _redact_text_safe(_strip_ansi_and_controls(cand.get("summary") or ""))

        lines.append(f"  #{rank} {conf_badge} {category} ({rule_id}, {basis})")
        if summary:
            lines.append(f"      Summary: {summary}")

        ev_list = _as_dict_list(cand.get("evidence"))
        if ev_list:
            lines.append("      Evidence:")
            for ev in ev_list:
                src = _strip_ansi_and_controls(ev.get("source") or "unknown")
                sig = _strip_ansi_and_controls(ev.get("signal") or "signal")
                detail = _sanitize_excerpt(ev.get("detail"))
                lines.append(f"        - [{src} / {sig}] {detail}")

        raw_sugs = cand.get("suggestions")
        if isinstance(raw_sugs, list):
            sugs = [
                _redact_text_safe(_strip_ansi_and_controls(s))
                for s in raw_sugs
                if isinstance(s, str) and s.strip()
            ]
            if sugs:
                lines.append("      Suggestions:")
                for sug in sugs:
                    lines.append(f"        - {sug}")

    checked = diagnosis.get("evidence_sources_checked")
    if isinstance(checked, list) and checked:
        safe_checked = [
            _strip_ansi_and_controls(s) for s in checked if isinstance(s, str) and s.strip()
        ]
        if safe_checked:
            lines.append("  Evidence sources checked: " + ", ".join(safe_checked))

    missing = diagnosis.get("missing_evidence")
    if isinstance(missing, list) and missing:
        safe_missing = [
            _strip_ansi_and_controls(s) for s in missing if isinstance(s, str) and s.strip()
        ]
        if safe_missing:
            lines.append("  Missing evidence: " + "; ".join(safe_missing))

    return _to_ascii("\n".join(lines))


def format_crash_banner(
    diagnosis: Dict[str, Any],
    *,
    run_ref: Optional[str] = None,
    use_color: bool = False,
) -> str:
    """Format a compact 2-to-3-line ASCII-safe crash banner for ``pubrun show``.

    Returns ``""`` when ``diagnosis.get("applicable")`` is False.
    """
    if not isinstance(diagnosis, dict) or not diagnosis.get("applicable"):
        return ""

    color = _effective_color(use_color)
    crash_badge = _colorize("[CRASH ]", "31", color)
    candidates = _as_dict_list(diagnosis.get("candidates"))
    top = _as_dict(diagnosis.get("top_cause")) or (candidates[0] if candidates else {})

    conf_badge = _format_confidence_badge(top.get("confidence"), color)
    category = _strip_ansi_and_controls(
        top.get("category") or top.get("rule_id") or "Unknown Crash"
    )
    basis = _strip_ansi_and_controls(top.get("evidence_basis") or "inferred")
    summary = _redact_text_safe(_strip_ansi_and_controls(top.get("summary") or ""))

    lines: List[str] = [
        f"{crash_badge} {conf_badge} {category} ({basis}): {summary}"
    ]

    active_phase = _sanitize_excerpt(diagnosis.get("active_phase"))
    if active_phase:
        lines.append(f"         Active phase: {active_phase}")

    safe_ref = _sanitize_excerpt(run_ref, max_len=120) if run_ref is not None else ""
    if safe_ref:
        lines.append(f"         Inspect: pubrun inspect {safe_ref} -v")
    else:
        lines.append("         Inspect: pubrun inspect -v")

    return _to_ascii("\n".join(lines))
