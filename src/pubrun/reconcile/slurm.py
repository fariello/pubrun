"""Batched Slurm ``squeue`` and ``sacct`` out-of-band reconciliation adapter.

Uses only the Python standard library and never imports ``pubrun.core`` or
triggers auto-start hooks. Enforces strict job ID validation, bounded batch
sizes (``<= 200`` job IDs per subprocess call), Coordinated Universal Time
(UTC) Portable Operating System Interface (POSIX) epoch float timestamps,
multi-row step Out of Memory (OOM) elevation, and non-fatal degradation when
Slurm Command-Line Interface (CLI) tools are unavailable or time out.
"""
from __future__ import annotations

import math
import os
import re
import shutil
import signal
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

from pubrun.reconcile.base import (
    AdapterBatchResult,
    ReconciliationCandidate,
    ReconciliationObservation,
)

SLURM_MAX_BATCH_SIZE = 200
SLURM_DEFAULT_TIMEOUT_SECONDS = 15.0

_SLURM_JOB_ID_RE = re.compile(r"^[0-9]+(?:_[0-9]+)?$")
_DIGITS_RE = re.compile(r"\A[0-9]+\Z")
_EXIT_CODE_RE = re.compile(r"\A([0-9]+):([0-9]+)\Z")
_MEMORY_RE = re.compile(r"\A([0-9]+(?:\.[0-9]+)?)\s*([a-zA-Z]*)\Z")
_ISO_TS_RE = re.compile(
    r"\A(?P<base>\d{4}-\d{2}-\d{2}[Tt ]\d{2}:\d{2}:\d{2})"
    r"(?:\.(?P<frac>\d+))?"
    r"(?P<tz>[Zz]|[+-]\d{2}:\d{2}|[+-]\d{4})?\Z"
)
_ANSI_ESC_RE = re.compile(
    r"\x1b(?:\[[0-9;?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\))"
)
_SLURM_BY_SUFFIX_RE = re.compile(r"\s+by\s+\S+\Z", re.IGNORECASE)

_MEMORY_SUFFIX_MULTIPLIERS: Dict[str, int] = {
    "": 1,
    "b": 1,
    "k": 1024,
    "kib": 1024,
    "m": 1024 ** 2,
    "mib": 1024 ** 2,
    "g": 1024 ** 3,
    "gib": 1024 ** 3,
    "t": 1024 ** 4,
    "tib": 1024 ** 4,
    "p": 1024 ** 5,
    "pib": 1024 ** 5,
}

# Fallback POSIX signal names for hosts (such as Windows) where Python's
# signal.Signals enum omits signals emitted by Linux Slurm compute nodes.
_POSIX_SIGNAL_NAMES: Dict[int, str] = {
    1: "SIGHUP",
    2: "SIGINT",
    3: "SIGQUIT",
    4: "SIGILL",
    5: "SIGTRAP",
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
    25: "SIGXFSZ",
}

_SLURM_ACTIVE_STATES = frozenset(
    (
        "PENDING",
        "PD",
        "RUNNING",
        "R",
        "CONFIGURING",
        "CF",
        "COMPLETING",
        "CG",
        "STAGE_OUT",
        "SO",
        "SUSPENDED",
        "S",
        "RESIZING",
        "RS",
        "REQUEUED",
        "RQ",
        "REQUEUE_FED",
        "RF",
        "REQUEUE_HOLD",
        "RH",
        "SIGNALING",
        "SI",
        "SPECIAL_EXIT",
        "SE",
    )
)

_SLURM_OOM_STATES = frozenset(("OUT_OF_MEMORY", "OOM"))
_SLURM_TIMEOUT_STATES = frozenset(("TIMEOUT", "TO", "DEADLINE", "DL"))
_SLURM_CANCELLED_STATES = frozenset(("CANCELLED", "CA", "REVOKED", "RV"))
_SLURM_PREEMPTED_STATES = frozenset(("PREEMPTED", "PR"))
_SLURM_NODE_FAIL_STATES = frozenset(("NODE_FAIL", "NF", "BOOT_FAIL", "BF"))
_SLURM_FAILED_STATES = frozenset(("FAILED", "F"))
_SLURM_COMPLETED_STATES = frozenset(("COMPLETED", "CD"))

_MAX_WARNINGS_PER_TOOL = 5
_STDERR_SNIPPET_LIMIT = 200


@dataclass(frozen=True)
class _SqueueRow:
    """Parsed pipe-delimited row returned by ``squeue``."""

    job_id: str
    raw_state: str
    reason_raw: str
    start_raw: str


@dataclass(frozen=True)
class _SacctRow:
    """Parsed pipe-delimited row returned by ``sacct``."""

    job_id: str
    job_id_raw: str
    base_job_id: str
    base_job_id_raw: str
    step_suffix: Optional[str]
    state_raw: str
    exit_code_raw: str
    derived_exit_code_raw: str
    start_raw: str
    end_raw: str
    elapsed_raw: str
    max_rss_raw: str
    reason_raw: str


def _stripped_str(value: Any) -> Optional[str]:
    """Return a non-empty stripped string, or ``None`` for non-strings and blanks."""
    if not isinstance(value, str):
        return None
    stripped = value.strip()
    return stripped if stripped else None


def _extract_slurm_query_ids(
    candidate: ReconciliationCandidate,
) -> Tuple[Optional[str], Tuple[str, ...]]:
    """Extract canonical Slurm query ID and ordered lookup aliases for ``candidate``.

    Inspects ``candidate.scheduler`` only when it is a ``dict`` with
    ``kind == "slurm"``. Prefers composite ``f"{array_job_id}_{array_task_id}"``
    when both array identifiers are pure digits, validates all candidate IDs
    against ``_SLURM_JOB_ID_RE``, and returns ``(None, ())`` when no valid ID
    is available.
    """
    sched = candidate.scheduler
    if not isinstance(sched, dict) or sched.get("kind") != "slurm":
        return (None, ())

    job_id = _stripped_str(sched.get("job_id"))
    array_job_id = _stripped_str(sched.get("array_job_id"))
    array_task_id = _stripped_str(sched.get("array_task_id"))

    keys: List[str] = []
    if (
        array_job_id is not None
        and array_task_id is not None
        and _DIGITS_RE.fullmatch(array_job_id)
        and _DIGITS_RE.fullmatch(array_task_id)
    ):
        composite = f"{array_job_id}_{array_task_id}"
        if _SLURM_JOB_ID_RE.fullmatch(composite):
            keys.append(composite)

    if job_id is not None and _SLURM_JOB_ID_RE.fullmatch(job_id):
        if job_id not in keys:
            keys.append(job_id)

    if not keys:
        return (None, ())
    return (keys[0], tuple(keys))


def _chunk_ids(ids: Sequence[str], batch_size: int) -> List[List[str]]:
    """Deduplicate ``ids`` preserving order and slice into chunks of at most ``batch_size``."""
    if (
        isinstance(batch_size, bool)
        or not isinstance(batch_size, int)
        or batch_size < 1
        or batch_size > SLURM_MAX_BATCH_SIZE
    ):
        raise ValueError(
            f"batch_size must be an int between 1 and {SLURM_MAX_BATCH_SIZE}, got {batch_size!r}"
        )

    unique: List[str] = []
    seen: Set[str] = set()
    for item in ids:
        if item not in seen:
            seen.add(item)
            unique.append(item)

    return [
        unique[idx : idx + batch_size]
        for idx in range(0, len(unique), batch_size)
    ]


def _parse_slurm_timestamp_utc(raw: str) -> Optional[float]:
    """Parse a Slurm ISO-8601 UTC timestamp string into a finite POSIX epoch float."""
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text or text.lower() in ("unknown", "none", "n/a"):
        return None

    match = _ISO_TS_RE.fullmatch(text)
    if match is None:
        return None

    base = match.group("base")
    if base[10] != "T":
        base = base[:10] + "T" + base[11:]

    frac = match.group("frac")
    frac_part = ""
    if frac is not None:
        frac_part = "." + frac.ljust(6, "0")[:6]

    tz_raw = match.group("tz") or ""
    if tz_raw in ("Z", "z"):
        tz_part = "+00:00"
    elif len(tz_raw) == 5 and tz_raw[0] in ("+", "-"):
        tz_part = f"{tz_raw[:3]}:{tz_raw[3:]}"
    else:
        tz_part = tz_raw

    try:
        dt = datetime.fromisoformat(f"{base}{frac_part}{tz_part}")
    except ValueError:
        return None

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)

    try:
        epoch = float(dt.timestamp())
    except (ValueError, OverflowError, OSError):
        return None

    return epoch if math.isfinite(epoch) else None


def _resolve_signal_name(sig_num: int) -> str:
    """Resolve a positive POSIX signal number to its symbolic name."""
    try:
        return signal.Signals(sig_num).name
    except (ValueError, AttributeError):
        return _POSIX_SIGNAL_NAMES.get(sig_num, f"SIG{sig_num}")


def _parse_slurm_exit_code(
    raw: str,
) -> Tuple[Optional[int], Optional[int], Optional[str]]:
    """Parse a Slurm ``<exit>:<signal>`` pair into ``(exit_code, signal, signal_name)``."""
    if not isinstance(raw, str):
        return (None, None, None)
    text = raw.strip()
    match = _EXIT_CODE_RE.fullmatch(text)
    if match is None:
        return (None, None, None)

    exit_num = int(match.group(1))
    sig_num = int(match.group(2))
    if sig_num > 0:
        return (128 + sig_num, sig_num, _resolve_signal_name(sig_num))
    return (exit_num, None, None)


def _parse_slurm_memory_bytes(raw: str) -> Optional[int]:
    """Parse a Slurm ``MaxRSS`` value with binary suffix into non-negative bytes."""
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text:
        return None

    match = _MEMORY_RE.fullmatch(text)
    if match is None:
        return None

    num_str = match.group(1)
    suffix = match.group(2).lower()
    multiplier = _MEMORY_SUFFIX_MULTIPLIERS.get(suffix)
    if multiplier is None:
        return None

    if "." not in num_str:
        return int(num_str) * multiplier

    try:
        value = float(num_str) * multiplier
    except (ValueError, OverflowError):
        return None

    if not math.isfinite(value) or value < 0.0:
        return None
    return int(round(value))


def _sanitize_slurm_text(raw: str) -> str:
    """Strip ANSI escapes, ASCII control chars, and trailing ``by <uid|user>`` suffixes."""
    if not isinstance(raw, str):
        return ""
    cleaned = _ANSI_ESC_RE.sub("", raw)
    cleaned = "".join(
        " " if (ord(ch) < 32 or ord(ch) == 127) else ch for ch in cleaned
    )
    cleaned = " ".join(cleaned.split())
    cleaned = _SLURM_BY_SUFFIX_RE.sub("", cleaned).strip()
    return cleaned


def _normalize_slurm_state(raw_state: str) -> str:
    """Normalize a Slurm state string to an uppercase base state token."""
    cleaned = _sanitize_slurm_text(raw_state)
    if not cleaned:
        return ""
    return cleaned.split()[0].rstrip("+").upper()


def _map_slurm_state(
    normalized_state: str,
    *,
    exit_code: Optional[int],
    step_oom: bool,
) -> Tuple[bool, str, str]:
    """Map a normalized Slurm state to ``(terminal, status, reason)``."""
    if normalized_state in _SLURM_ACTIVE_STATES:
        return (False, "running", "slurm_active")
    if normalized_state in _SLURM_OOM_STATES:
        return (True, "crashed", "oom_killed")
    if normalized_state in _SLURM_TIMEOUT_STATES:
        return (True, "crashed", "timeout")
    if normalized_state in _SLURM_CANCELLED_STATES:
        return (True, "interrupted", "cancelled")
    if normalized_state in _SLURM_PREEMPTED_STATES:
        return (True, "interrupted", "preempted")
    if normalized_state in _SLURM_NODE_FAIL_STATES:
        return (True, "crashed", "node_fail")
    if normalized_state in _SLURM_FAILED_STATES:
        if step_oom:
            return (True, "crashed", "oom_killed")
        return (True, "failed", "failed")
    if normalized_state in _SLURM_COMPLETED_STATES:
        if exit_code is not None and exit_code != 0:
            if step_oom:
                return (True, "crashed", "oom_killed")
            return (True, "failed", "failed")
        return (True, "completed", "completed")
    return (False, "unresolved", "slurm_unknown")


def _parse_slurm_elapsed_seconds(raw: str) -> Optional[float]:
    """Parse Slurm ``ElapsedRaw`` into a finite non-negative float, or ``None``."""
    if not isinstance(raw, str):
        return None
    text = raw.strip()
    if not text:
        return None
    try:
        value = float(text)
    except ValueError:
        return None
    if not math.isfinite(value) or value < 0.0:
        return None
    return value


def _clean_slurm_reason(raw: str) -> Optional[str]:
    """Sanitize a Slurm ``Reason`` string, returning ``None`` for empty or ``None``."""
    cleaned = _sanitize_slurm_text(raw)
    if not cleaned or cleaned.lower() == "none":
        return None
    return cleaned


def _clean_optional_token(raw: str) -> Optional[str]:
    """Sanitize an optional Slurm scalar token, returning ``None`` when empty."""
    cleaned = _sanitize_slurm_text(raw)
    return cleaned if cleaned else None


def _truncate_snippet(raw: str, limit: int = _STDERR_SNIPPET_LIMIT) -> str:
    """Sanitize and bound a stderr snippet for non-fatal warnings."""
    cleaned = _sanitize_slurm_text(raw)
    if len(cleaned) > limit:
        return cleaned[: limit - 3] + "..."
    return cleaned


def _parse_squeue_stdout(stdout: str) -> Dict[str, _SqueueRow]:
    """Parse ``squeue --noheader --array --format=%i|%T|%r|%S`` output."""
    rows: Dict[str, _SqueueRow] = {}
    for line in stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("|", 3)
        if len(parts) < 2:
            continue
        job_id = parts[0].strip()
        if not job_id:
            continue
        raw_state = parts[1]
        reason_raw = parts[2] if len(parts) > 2 else ""
        start_raw = parts[3] if len(parts) > 3 else ""
        rows[job_id] = _SqueueRow(
            job_id=job_id,
            raw_state=raw_state,
            reason_raw=reason_raw,
            start_raw=start_raw,
        )
    return rows


def _parse_sacct_stdout(
    stdout: str,
    groups: Dict[str, List[_SacctRow]],
) -> None:
    """Parse ``sacct`` rows and index each job group under both ``JobID`` and ``JobIDRaw``."""
    for line in stdout.splitlines():
        if not line.strip():
            continue
        parts = line.split("|", 9)
        if len(parts) < 10:
            continue

        job_id_field = parts[0].strip()
        job_id_raw_field = parts[1].strip()
        if not job_id_field and not job_id_raw_field:
            continue

        if job_id_field:
            base_job_id, dot, step = job_id_field.partition(".")
            base_job_id = base_job_id.strip()
            step_suffix: Optional[str] = step.strip() if dot and step.strip() else None
        else:
            base_job_id = ""
            step_suffix = None

        if job_id_raw_field:
            base_job_id_raw, raw_dot, raw_step = job_id_raw_field.partition(".")
            base_job_id_raw = base_job_id_raw.strip()
            if not job_id_field:
                step_suffix = raw_step.strip() if raw_dot and raw_step.strip() else None
        else:
            base_job_id_raw = ""

        if not base_job_id and not base_job_id_raw:
            continue

        row = _SacctRow(
            job_id=job_id_field,
            job_id_raw=job_id_raw_field,
            base_job_id=base_job_id,
            base_job_id_raw=base_job_id_raw,
            step_suffix=step_suffix,
            state_raw=parts[2],
            exit_code_raw=parts[3],
            derived_exit_code_raw=parts[4],
            start_raw=parts[5],
            end_raw=parts[6],
            elapsed_raw=parts[7],
            max_rss_raw=parts[8],
            reason_raw=parts[9],
        )

        g1 = groups.get(base_job_id) if base_job_id else None
        g2 = groups.get(base_job_id_raw) if base_job_id_raw else None
        if g1 is not None and g2 is not None and g1 is not g2:
            g1.extend(g2)
            for alias_key, alias_group in list(groups.items()):
                if alias_group is g2:
                    groups[alias_key] = g1
            target_group = g1
        elif g1 is not None:
            target_group = g1
        elif g2 is not None:
            target_group = g2
        else:
            target_group = []

        target_group.append(row)
        if base_job_id:
            groups[base_job_id] = target_group
        if base_job_id_raw:
            groups[base_job_id_raw] = target_group


def _select_oom_step_row(rows: Sequence[_SacctRow]) -> Optional[_SacctRow]:
    """Return the most informative non-``.extern`` step row reporting OOM."""
    oom_rows: List[_SacctRow] = []
    for row in rows:
        if row.step_suffix is None or row.step_suffix.lower() == "extern":
            continue
        if _normalize_slurm_state(row.state_raw) in _SLURM_OOM_STATES:
            oom_rows.append(row)
    if not oom_rows:
        return None

    for row in oom_rows:
        _, sig, _ = _parse_slurm_exit_code(row.exit_code_raw)
        if sig is not None:
            return row
    for row in oom_rows:
        code, _, _ = _parse_slurm_exit_code(row.exit_code_raw)
        if code is not None and code != 0:
            return row
    return oom_rows[0]


def _build_sacct_observation(
    adapter_name: str,
    rows: Sequence[_SacctRow],
) -> Optional[ReconciliationObservation]:
    """Aggregate grouped ``sacct`` allocation and step rows into one observation."""
    auth_row: Optional[_SacctRow] = None
    step_matched: Optional[str] = None
    for row in rows:
        if row.step_suffix is None:
            auth_row = row
            break
    if auth_row is None:
        for row in rows:
            if row.step_suffix is not None and row.step_suffix.lower() == "batch":
                auth_row = row
                step_matched = "batch"
                break
    if auth_row is None:
        return None

    max_rss_bytes: Optional[int] = None
    for row in rows:
        rss = _parse_slurm_memory_bytes(row.max_rss_raw)
        if rss is not None and (max_rss_bytes is None or rss > max_rss_bytes):
            max_rss_bytes = rss

    oom_step_row = _select_oom_step_row(rows)
    step_oom = oom_step_row is not None

    auth_exit = _parse_slurm_exit_code(auth_row.exit_code_raw)
    derived_exit = _parse_slurm_exit_code(auth_row.derived_exit_code_raw)
    if auth_exit[0] is not None:
        exit_code, sig, sig_name = auth_exit
    else:
        exit_code, sig, sig_name = derived_exit

    norm_state = _normalize_slurm_state(auth_row.state_raw)
    terminal, status, reason = _map_slurm_state(
        norm_state, exit_code=exit_code, step_oom=step_oom
    )
    if not terminal and status != "running":
        return None

    if reason == "oom_killed":
        if oom_step_row is not None and step_matched is None:
            step_matched = oom_step_row.step_suffix
        if sig is None:
            oom_exit = (
                _parse_slurm_exit_code(oom_step_row.exit_code_raw)
                if oom_step_row is not None
                else (None, None, None)
            )
            if oom_exit[1] is not None or (
                oom_exit[0] is not None and oom_exit[0] != 0
            ):
                exit_code, sig, sig_name = oom_exit
            elif derived_exit[1] is not None or (
                derived_exit[0] is not None and derived_exit[0] != 0
            ):
                exit_code, sig, sig_name = derived_exit

    started_at_utc = _parse_slurm_timestamp_utc(auth_row.start_raw)
    ended_at_utc = (
        _parse_slurm_timestamp_utc(auth_row.end_raw) if terminal else None
    )
    elapsed_seconds = _parse_slurm_elapsed_seconds(auth_row.elapsed_raw)
    if (
        elapsed_seconds is None
        and started_at_utc is not None
        and ended_at_utc is not None
    ):
        diff = ended_at_utc - started_at_utc
        if math.isfinite(diff):
            elapsed_seconds = max(0.0, diff)

    job_id = _sanitize_slurm_text(auth_row.base_job_id or auth_row.base_job_id_raw)
    sanitized_raw_state = _sanitize_slurm_text(auth_row.state_raw)
    sanitized_reason = _clean_slurm_reason(auth_row.reason_raw)

    if not terminal:
        detail = f"Slurm job {job_id} is active in sacct ({norm_state})."
    elif (
        reason == "oom_killed"
        and oom_step_row is not None
        and norm_state not in _SLURM_OOM_STATES
    ):
        detail = (
            f"Slurm job {job_id} reported {norm_state} with step "
            f"{oom_step_row.step_suffix} OUT_OF_MEMORY"
        )
        if exit_code is not None:
            detail += f" (exit_code={exit_code}"
            if sig_name:
                detail += f", signal={sig_name}"
            detail += ")"
        detail += "."
    else:
        detail = f"Slurm job {job_id} terminated with state {norm_state}"
        if exit_code is not None:
            detail += f" (exit_code={exit_code}"
            if sig_name:
                detail += f", signal={sig_name}"
            detail += ")"
        detail += "."

    evidence: Dict[str, Any] = {
        "query_source": "sacct",
        "job_id": job_id,
        "raw_state": sanitized_raw_state,
        "normalized_state": norm_state,
        "exit_code_raw": _clean_optional_token(auth_row.exit_code_raw),
        "derived_exit_code_raw": _clean_optional_token(auth_row.derived_exit_code_raw),
        "reason": sanitized_reason,
        "max_rss_bytes": max_rss_bytes,
        "step_matched": step_matched,
    }

    return ReconciliationObservation(
        adapter=adapter_name,
        terminal=terminal,
        status=status,
        reason=reason,
        confidence="high",
        detail=detail,
        exit_code=exit_code if terminal else None,
        signal=sig if terminal else None,
        signal_name=sig_name if terminal else None,
        started_at_utc=started_at_utc,
        ended_at_utc=ended_at_utc,
        elapsed_seconds=elapsed_seconds,
        evidence=evidence,
    )


class SlurmReconciliationAdapter:
    """Reconcile Slurm jobs using bounded batched ``squeue`` and ``sacct`` queries."""

    name: str = "slurm"
    priority: int = 10

    def __init__(
        self,
        batch_size: int = SLURM_MAX_BATCH_SIZE,
        timeout_seconds: float = SLURM_DEFAULT_TIMEOUT_SECONDS,
        squeue_bin: Optional[str] = None,
        sacct_bin: Optional[str] = None,
        runner: Optional[Callable[..., Any]] = None,
    ) -> None:
        if (
            isinstance(batch_size, bool)
            or not isinstance(batch_size, int)
            or batch_size < 1
            or batch_size > SLURM_MAX_BATCH_SIZE
        ):
            raise ValueError(
                f"batch_size must be an int between 1 and {SLURM_MAX_BATCH_SIZE}, got {batch_size!r}"
            )
        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not math.isfinite(timeout_seconds)
            or timeout_seconds <= 0
        ):
            raise ValueError(
                f"timeout_seconds must be a positive finite number, got {timeout_seconds!r}"
            )

        self.batch_size: int = batch_size
        self.timeout_seconds: float = float(timeout_seconds)
        self._squeue_bin: Optional[str] = squeue_bin
        self._sacct_bin: Optional[str] = sacct_bin
        self._runner: Callable[..., Any] = (
            runner if runner is not None else subprocess.run
        )

    def can_handle(self, candidate: ReconciliationCandidate) -> bool:
        """Return ``True`` if ``candidate`` carries a valid Slurm job or array task ID."""
        return _extract_slurm_query_ids(candidate)[0] is not None

    def _resolve_binary(
        self, configured: Optional[str], default_name: str
    ) -> Optional[str]:
        if configured is None:
            return shutil.which(default_name)
        stripped = configured.strip()
        return stripped if stripped else None

    def _run_slurm_cmd(self, cmd: List[str]) -> Any:
        """Invoke a Slurm CLI command with ``shell=False``, UTC locale, and spy bypass."""
        env = {
            k: v
            for k, v in os.environ.items()
            if not k.startswith(("SQUEUE_", "SACCT_"))
        }
        env["TZ"] = "UTC"
        env["LC_ALL"] = "C"
        env["SLURM_TIME_FORMAT"] = "%Y-%m-%dT%H:%M:%S"
        subproc_mod = sys.modules.get("pubrun.capture.subprocesses")
        disable_spy = (
            getattr(subproc_mod, "disable_spy", None)
            if subproc_mod is not None
            else None
        )
        if callable(disable_spy):
            with disable_spy():
                return self._runner(
                    cmd,
                    shell=False,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=self.timeout_seconds,
                    env=env,
                )
        return self._runner(
            cmd,
            shell=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=self.timeout_seconds,
            env=env,
        )

    def reconcile_batch(
        self, candidates: Sequence[ReconciliationCandidate]
    ) -> AdapterBatchResult:
        """Reconcile Slurm candidates in bounded ``<= 200`` ID batches."""
        eligible: List[Tuple[ReconciliationCandidate, str, Tuple[str, ...]]] = []
        for cand in candidates:
            canonical_id, lookup_keys = _extract_slurm_query_ids(cand)
            if canonical_id is not None:
                eligible.append((cand, canonical_id, lookup_keys))

        if not eligible:
            return AdapterBatchResult(observations={})

        squeue_path = self._resolve_binary(self._squeue_bin, "squeue")
        sacct_path = self._resolve_binary(self._sacct_bin, "sacct")
        if squeue_path is None and sacct_path is None:
            return AdapterBatchResult(
                observations={},
                warnings=(
                    "Slurm CLI binaries (squeue, sacct) were not found on PATH; "
                    "skipping Slurm reconciliation.",
                ),
            )

        observations: Dict[Path, ReconciliationObservation] = {}
        warnings: List[str] = []
        squeue_rows: Dict[str, _SqueueRow] = {}

        # Phase A: batched squeue to identify active jobs and skip sacct for them.
        if squeue_path is not None:
            squeue_chunks = _chunk_ids(
                [cid for _, cid, _ in eligible], self.batch_size
            )
            squeue_warn_count = 0
            squeue_suppressed = 0
            for chunk in squeue_chunks:
                cmd = [
                    squeue_path,
                    "--noheader",
                    "--array",
                    "--jobs",
                    ",".join(chunk),
                    "--format=%i|%T|%r|%S",
                ]
                try:
                    proc = self._run_slurm_cmd(cmd)
                except subprocess.TimeoutExpired:
                    if squeue_warn_count < _MAX_WARNINGS_PER_TOOL:
                        warnings.append(
                            f"squeue timed out after {self.timeout_seconds:g}s "
                            f"for {len(chunk)} job ID(s); proceeding to sacct."
                        )
                        squeue_warn_count += 1
                    else:
                        squeue_suppressed += 1
                    continue
                except OSError as exc:
                    warnings.append(
                        f"Failed to execute squeue: {_truncate_snippet(str(exc))}"
                    )
                    break

                stdout = getattr(proc, "stdout", "")
                stderr = getattr(proc, "stderr", "")
                returncode = getattr(proc, "returncode", 0)

                if isinstance(stdout, str) and stdout:
                    squeue_rows.update(_parse_squeue_stdout(stdout))

                if returncode != 0:
                    stderr_text = stderr if isinstance(stderr, str) else ""
                    if "invalid job id" not in stderr_text.lower():
                        if squeue_warn_count < _MAX_WARNINGS_PER_TOOL:
                            snippet = _truncate_snippet(stderr_text)
                            msg = f"squeue exited with code {returncode}"
                            if snippet:
                                msg += f": {snippet}"
                            warnings.append(msg)
                            squeue_warn_count += 1
                        else:
                            squeue_suppressed += 1

            if squeue_suppressed > 0:
                warnings.append(
                    f"Suppressed {squeue_suppressed} additional squeue warning(s)."
                )

        remaining: List[Tuple[ReconciliationCandidate, str, Tuple[str, ...]]] = []
        squeue_terminal_fallbacks: Dict[
            Path, Tuple[_SqueueRow, str, str, str]
        ] = {}

        for cand, canonical_id, lookup_keys in eligible:
            matched_squeue: Optional[_SqueueRow] = None
            for key in lookup_keys:
                if key in squeue_rows:
                    matched_squeue = squeue_rows[key]
                    break

            if matched_squeue is not None:
                norm_state = _normalize_slurm_state(matched_squeue.raw_state)
                terminal, status, reason = _map_slurm_state(
                    norm_state, exit_code=None, step_oom=False
                )
                if not terminal and status == "running":
                    job_id = _sanitize_slurm_text(matched_squeue.job_id)
                    observations[cand.run_dir] = ReconciliationObservation(
                        adapter=self.name,
                        terminal=False,
                        status="running",
                        reason="slurm_active",
                        confidence="high",
                        detail=f"Slurm job {job_id} is active in squeue ({norm_state}).",
                        started_at_utc=_parse_slurm_timestamp_utc(
                            matched_squeue.start_raw
                        ),
                        evidence={
                            "query_source": "squeue",
                            "job_id": job_id,
                            "raw_state": _sanitize_slurm_text(
                                matched_squeue.raw_state
                            ),
                            "normalized_state": norm_state,
                            "exit_code_raw": None,
                            "derived_exit_code_raw": None,
                            "reason": _clean_slurm_reason(
                                matched_squeue.reason_raw
                            ),
                            "max_rss_bytes": None,
                            "step_matched": None,
                        },
                    )
                    continue
                if terminal:
                    squeue_terminal_fallbacks[cand.run_dir] = (
                        matched_squeue,
                        norm_state,
                        status,
                        reason,
                    )

            remaining.append((cand, canonical_id, lookup_keys))

        # Phase B: batched sacct for jobs not confirmed active in squeue.
        sacct_groups: Dict[str, List[_SacctRow]] = {}
        if remaining and sacct_path is not None:
            sacct_chunks = _chunk_ids(
                [cid for _, cid, _ in remaining], self.batch_size
            )
            sacct_warn_count = 0
            sacct_suppressed = 0
            for chunk in sacct_chunks:
                cmd = [
                    sacct_path,
                    "--noheader",
                    "--parsable2",
                    "--delimiter=|",
                    "--jobs",
                    ",".join(chunk),
                    "--format=JobID,JobIDRaw,State,ExitCode,DerivedExitCode,Start,End,ElapsedRaw,MaxRSS,Reason",
                ]
                try:
                    proc = self._run_slurm_cmd(cmd)
                except subprocess.TimeoutExpired:
                    if sacct_warn_count < _MAX_WARNINGS_PER_TOOL:
                        warnings.append(
                            f"sacct timed out after {self.timeout_seconds:g}s "
                            f"for {len(chunk)} job ID(s)."
                        )
                        sacct_warn_count += 1
                    else:
                        sacct_suppressed += 1
                    continue
                except OSError as exc:
                    warnings.append(
                        f"Failed to execute sacct: {_truncate_snippet(str(exc))}"
                    )
                    break

                stdout = getattr(proc, "stdout", "")
                stderr = getattr(proc, "stderr", "")
                returncode = getattr(proc, "returncode", 0)

                if returncode != 0:
                    stderr_text = stderr if isinstance(stderr, str) else ""
                    if sacct_warn_count < _MAX_WARNINGS_PER_TOOL:
                        snippet = _truncate_snippet(stderr_text)
                        msg = f"sacct exited with code {returncode}"
                        if snippet:
                            msg += f": {snippet}"
                        warnings.append(msg)
                        sacct_warn_count += 1
                    else:
                        sacct_suppressed += 1
                    continue

                if isinstance(stdout, str) and stdout:
                    _parse_sacct_stdout(stdout, sacct_groups)

            if sacct_suppressed > 0:
                warnings.append(
                    f"Suppressed {sacct_suppressed} additional sacct warning(s)."
                )

        # Build observations from sacct groups, falling back to squeue terminal state when needed.
        for cand, _, lookup_keys in remaining:
            matched_group: Optional[List[_SacctRow]] = None
            for key in lookup_keys:
                if key in sacct_groups:
                    matched_group = sacct_groups[key]
                    break

            if matched_group is not None:
                obs = _build_sacct_observation(self.name, matched_group)
                if obs is not None:
                    observations[cand.run_dir] = obs
                    continue

            fallback = squeue_terminal_fallbacks.get(cand.run_dir)
            if fallback is not None:
                row, norm_state, status, reason = fallback
                job_id = _sanitize_slurm_text(row.job_id)
                observations[cand.run_dir] = ReconciliationObservation(
                    adapter=self.name,
                    terminal=True,
                    status=status,
                    reason=reason,
                    confidence="medium",
                    detail=(
                        f"Slurm job {job_id} reported terminal state {norm_state} "
                        f"in squeue (sacct unavailable or returned no row)."
                    ),
                    exit_code=None,
                    signal=None,
                    signal_name=None,
                    started_at_utc=_parse_slurm_timestamp_utc(row.start_raw),
                    ended_at_utc=None,
                    elapsed_seconds=None,
                    evidence={
                        "query_source": "squeue",
                        "job_id": job_id,
                        "raw_state": _sanitize_slurm_text(row.raw_state),
                        "normalized_state": norm_state,
                        "exit_code_raw": None,
                        "derived_exit_code_raw": None,
                        "reason": _clean_slurm_reason(row.reason_raw),
                        "max_rss_bytes": None,
                        "step_matched": None,
                    },
                )

        return AdapterBatchResult(
            observations=observations,
            warnings=tuple(warnings),
        )


__all__ = [
    "SLURM_DEFAULT_TIMEOUT_SECONDS",
    "SLURM_MAX_BATCH_SIZE",
    "SlurmReconciliationAdapter",
]
