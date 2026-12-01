"""Batched Load Sharing Facility (LSF) ``bjobs`` out-of-band reconciliation adapter.

Uses only the Python standard library and never imports ``pubrun.core`` or
triggers auto-start hooks. Queries IBM Spectrum LSF 10.1 and later job records
with batched ``bjobs -a -json -o "<fields>"`` calls (at most 200 job IDs per
call) in Coordinated Universal Time (UTC), maps ``STAT``, ``EXIT_CODE``, and
``EXIT_REASON`` keywords to a reconciliation observation, and caps every
verdict at ``medium`` confidence.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
from pathlib import Path
from typing import (
    Any,
    Callable,
    Dict,
    FrozenSet,
    List,
    Optional,
    Sequence,
    Set,
    Tuple,
)

from pubrun.reconcile._scheduler_cli import (
    SCHED_DEFAULT_TIMEOUT_SECONDS,
    SCHED_MAX_BATCH_SIZE,
    BoundedWarnings,
    build_scheduler_env,
    chunk_ids,
    parse_duration_seconds,
    parse_memory_bytes,
    parse_scheduler_timestamp_utc,
    resolve_binary,
    run_scheduler_cmd,
    sanitize_text,
    scheduler_ids,
    signal_exit_fields,
    start_time_matches,
    truncate_snippet,
    validate_batch_size,
    validate_timeout_seconds,
)
from pubrun.reconcile.base import (
    AdapterBatchResult,
    ReconciliationCandidate,
    ReconciliationObservation,
)

__all__ = ["LsfReconciliationAdapter"]

_LSF_FIELDS = (
    "jobid jobindex stat exit_code exit_reason "
    "start_time finish_time run_time max_mem"
)

_LSF_JOB_ID_RE = re.compile(r"\A[0-9]{1,20}\Z")
_LSF_INDEX_RE = re.compile(r"\A[0-9]{1,10}\Z")
_LSF_RECORD_ID_RE = re.compile(r"\A([0-9]{1,20})(?:\[([0-9]{1,10})\])?\Z")
_LSF_EXIT_REASON_KEYWORD_RE = re.compile(r"\bTERM_[A-Z_]{1,40}\b")

_LSF_ACTIVE_STATES: FrozenSet[str] = frozenset(
    {"PEND", "PSUSP", "USUSP", "SSUSP", "RUN", "WAIT", "PROV"}
)
_LSF_MEMORY_REASONS: FrozenSet[str] = frozenset({"TERM_MEMLIMIT", "TERM_SWAP"})
_LSF_TIME_REASONS: FrozenSet[str] = frozenset(
    {"TERM_RUNLIMIT", "TERM_CPULIMIT", "TERM_DEADLINE"}
)
_LSF_PREEMPT_REASONS: FrozenSet[str] = frozenset({"TERM_PREEMPT"})
_LSF_CANCEL_REASONS: FrozenSet[str] = frozenset(
    {"TERM_OWNER", "TERM_ADMIN", "TERM_FORCE_OWNER", "TERM_FORCE_ADMIN"}
)

_DETAIL_MAX_LENGTH: int = 500


def _lsf_query(
    candidate: ReconciliationCandidate,
) -> Optional[Tuple[str, Optional[str]]]:
    """Return a validated ``(job_id, index)`` tuple for ``candidate``, or ``None``."""
    ids = scheduler_ids(candidate, "lsf")
    if ids is None:
        return None
    job_id, _array_job_id, array_task_id = ids
    if _LSF_JOB_ID_RE.fullmatch(job_id) is None:
        return None
    if (
        array_task_id is not None
        and _LSF_INDEX_RE.fullmatch(array_task_id) is not None
    ):
        index_int = int(array_task_id)
        if index_int > 0:
            return (job_id, str(index_int))
    return (job_id, None)


def _lsf_query_token(job_id: str, index: Optional[str]) -> str:
    """Format an LSF ``bjobs`` query token for a plain job or array element."""
    if index is not None:
        return f"{job_id}[{index}]"
    return job_id


def _lsf_record_key(record: Any) -> Optional[Tuple[str, Optional[str]]]:
    """Extract ``(job_id, index)`` from a ``bjobs -json`` record dict, or ``None``.

    Accepts both array encodings (``JOBID "123"`` with ``JOBINDEX "4"`` and
    ``JOBID "123[4]"``) and rejects records where a positive bracket index and
    a positive ``JOBINDEX`` disagree.
    """
    if not isinstance(record, dict):
        return None
    upper: Dict[str, Any] = {
        k.upper(): v for k, v in record.items() if isinstance(k, str)
    }

    raw_jobid = upper.get("JOBID")
    if isinstance(raw_jobid, str):
        jobid_text = raw_jobid.strip()
    elif (
        isinstance(raw_jobid, int)
        and not isinstance(raw_jobid, bool)
        and raw_jobid >= 0
    ):
        jobid_text = str(raw_jobid)
    else:
        return None

    match = _LSF_RECORD_ID_RE.fullmatch(jobid_text)
    if match is None:
        return None

    job_id = match.group(1)
    bracket_group = match.group(2)
    bracket_index: Optional[str] = None
    if bracket_group is not None:
        bracket_val = int(bracket_group)
        if bracket_val > 0:
            bracket_index = str(bracket_val)

    raw_index = upper.get("JOBINDEX")
    field_index: Optional[str] = None
    if isinstance(raw_index, int) and not isinstance(raw_index, bool):
        if raw_index > 0:
            field_index = str(raw_index)
    elif isinstance(raw_index, str):
        stripped_index = raw_index.strip()
        if _LSF_INDEX_RE.fullmatch(stripped_index) is not None:
            idx_val = int(stripped_index)
            if idx_val > 0:
                field_index = str(idx_val)

    if (
        bracket_index is not None
        and field_index is not None
        and bracket_index != field_index
    ):
        return None

    final_index = bracket_index if bracket_index is not None else field_index
    return (job_id, final_index)


def _lsf_payload_records(payload: Any) -> Optional[List[Any]]:
    """Return the ``RECORDS`` list (any key case) from a ``bjobs`` dict, or ``None``."""
    if not isinstance(payload, dict):
        return None
    if "RECORDS" in payload:
        records = payload["RECORDS"]
        return records if isinstance(records, list) else None
    for key, val in payload.items():
        if isinstance(key, str) and key.upper() == "RECORDS":
            return val if isinstance(val, list) else None
    return None


def _lsf_index_records(
    payload: Any,
    *,
    indexed: Optional[Dict[Tuple[str, Optional[str]], Dict[str, Any]]] = None,
    duplicates: Optional[Set[Tuple[str, Optional[str]]]] = None,
) -> Dict[Tuple[str, Optional[str]], Dict[str, Any]]:
    """Index valid, non-error ``bjobs`` JSON records and drop colliding keys."""
    result: Dict[Tuple[str, Optional[str]], Dict[str, Any]] = (
        indexed if indexed is not None else {}
    )
    seen_duplicates: Set[Tuple[str, Optional[str]]] = (
        duplicates if duplicates is not None else set()
    )

    records = _lsf_payload_records(payload)
    if records is None:
        return result

    for entry in records:
        if not isinstance(entry, dict):
            continue
        norm: Dict[str, Any] = {
            k.upper(): v for k, v in entry.items() if isinstance(k, str)
        }
        error_val = norm.get("ERROR")
        if error_val is not None:
            if not (isinstance(error_val, str) and error_val.strip() in ("", "-")):
                continue

        key = _lsf_record_key(norm)
        if key is None or key in seen_duplicates:
            continue
        if key in result:
            del result[key]
            seen_duplicates.add(key)
            continue
        result[key] = norm

    return result


def _lsf_value(record: Any, name: str) -> Optional[str]:
    """Read stripped string field ``name`` from an LSF record dict, or ``None``."""
    if not isinstance(record, dict):
        return None
    target = name.upper()
    if target in record:
        raw = record[target]
    else:
        raw = None
        for key, val in record.items():
            if isinstance(key, str) and key.upper() == target:
                raw = val
                break
    if not isinstance(raw, str):
        return None
    stripped = raw.strip()
    if not stripped or stripped == "-":
        return None
    return stripped


def _parse_lsf_exit_code(raw: Any) -> Optional[int]:
    """Parse a non-negative non-boolean integer or ASCII digit string, else ``None``."""
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw if raw >= 0 else None
    if isinstance(raw, str):
        stripped = raw.strip()
        if _LSF_INDEX_RE.fullmatch(stripped) is not None:
            return int(stripped)
    return None


def _is_not_found_only_stderr(stderr: str) -> bool:
    """Return ``True`` only when every non-empty stderr line reports not-found."""
    if not isinstance(stderr, str):
        return False
    lines = [line.strip() for line in stderr.splitlines() if line.strip()]
    return bool(lines) and all("is not found" in line.lower() for line in lines)


def _lsf_exit_reason_keyword(raw: Any) -> Optional[str]:
    """Extract the first ``TERM_*`` keyword from sanitized ``EXIT_REASON`` text."""
    cleaned = sanitize_text(raw)
    if not cleaned:
        return None
    match = _LSF_EXIT_REASON_KEYWORD_RE.search(cleaned)
    return match.group(0) if match is not None else None


def _map_lsf_outcome(
    stat: str,
    exit_code: Optional[int],
    keyword: Optional[str],
) -> Tuple[bool, str, str, Optional[int], Optional[int], Optional[str]]:
    """Map LSF ``STAT``, ``EXIT_CODE``, and ``EXIT_REASON`` keyword to an outcome.

    Returns ``(terminal, status, reason, exit_code, signal, signal_name)``.
    """
    if stat in _LSF_ACTIVE_STATES:
        return (False, "running", "lsf_active", None, None, None)
    if stat == "DONE":
        return (True, "completed", "completed", 0, None, None)
    if stat == "EXIT":
        if keyword in _LSF_MEMORY_REASONS:
            return (True, "crashed", "oom_killed", exit_code, None, None)
        if keyword in _LSF_TIME_REASONS:
            return (True, "crashed", "timeout", exit_code, None, None)
        if keyword in _LSF_PREEMPT_REASONS:
            return (True, "interrupted", "preempted", exit_code, None, None)
        if keyword in _LSF_CANCEL_REASONS:
            return (True, "interrupted", "cancelled", exit_code, None, None)
        if (
            isinstance(exit_code, int)
            and not isinstance(exit_code, bool)
            and 129 <= exit_code <= 192
        ):
            sig_fields = signal_exit_fields(exit_code - 128)
            if sig_fields is not None:
                _ec, sig, name = sig_fields
                return (True, "crashed", "failed", exit_code, sig, name)
        return (True, "failed", "failed", exit_code, None, None)
    return (False, "unresolved", "lsf_unknown", None, None, None)


class LsfReconciliationAdapter:
    """Reconcile IBM Spectrum LSF 10.1+ jobs via batched ``bjobs`` JSON calls."""

    name: str = "lsf"
    priority: int = 12

    def __init__(
        self,
        batch_size: int = SCHED_MAX_BATCH_SIZE,
        timeout_seconds: float = SCHED_DEFAULT_TIMEOUT_SECONDS,
        bjobs_bin: Optional[str] = None,
        runner: Optional[Callable[..., Any]] = None,
    ) -> None:
        self.batch_size: int = validate_batch_size(batch_size)
        self.timeout_seconds: float = validate_timeout_seconds(timeout_seconds)
        self._bjobs_bin: Optional[str] = bjobs_bin
        self._runner: Callable[..., Any] = (
            runner if runner is not None else subprocess.run
        )

    def can_handle(self, candidate: ReconciliationCandidate) -> bool:
        """Return ``True`` when ``candidate`` carries a valid LSF job identifier."""
        return _lsf_query(candidate) is not None

    def reconcile_batch(
        self, candidates: Sequence[ReconciliationCandidate]
    ) -> AdapterBatchResult:
        """Reconcile LSF candidates in bounded ``<= 200`` ID ``bjobs`` batches."""
        eligible: List[Tuple[ReconciliationCandidate, Tuple[str, Optional[str]]]] = []
        for candidate in candidates:
            query = _lsf_query(candidate)
            if query is not None:
                eligible.append((candidate, query))

        if not eligible:
            return AdapterBatchResult(observations={})

        bjobs_path = resolve_binary(self._bjobs_bin, "bjobs")
        if bjobs_path is None:
            return AdapterBatchResult(
                observations={},
                warnings=(
                    "LSF bjobs was not found on PATH; skipping LSF reconciliation.",
                ),
            )

        env = build_scheduler_env(
            strip_names=("LSB_BJOBS_FORMAT", "LSB_HMS_TIME_FORMAT"),
            overrides={"LSB_DISPLAY_YEAR": "Y"},
        )
        warnings = BoundedWarnings("bjobs")
        indexed: Dict[Tuple[str, Optional[str]], Dict[str, Any]] = {}
        duplicates: Set[Tuple[str, Optional[str]]] = set()

        query_tokens = [
            _lsf_query_token(job_id, index) for _, (job_id, index) in eligible
        ]
        for chunk in chunk_ids(query_tokens, self.batch_size):
            cmd = [bjobs_path, "-a", "-json", "-o", _LSF_FIELDS, *chunk]
            try:
                proc = run_scheduler_cmd(
                    self._runner,
                    cmd,
                    timeout_seconds=self.timeout_seconds,
                    env=env,
                )
            except OSError as exc:
                warnings.add(
                    f"Failed to execute LSF bjobs: {truncate_snippet(str(exc))}"
                )
                break
            except subprocess.TimeoutExpired:
                warnings.add(
                    f"LSF bjobs timed out after {self.timeout_seconds:g}s "
                    f"for {len(chunk)} job ID(s)."
                )
                continue

            raw_stdout = getattr(proc, "stdout", "")
            raw_stderr = getattr(proc, "stderr", "")
            stdout = raw_stdout if isinstance(raw_stdout, str) else ""
            stderr = raw_stderr if isinstance(raw_stderr, str) else ""
            returncode = getattr(proc, "returncode", 0)

            not_found_only = _is_not_found_only_stderr(stderr)
            snippet = truncate_snippet(stderr)

            if not stdout.strip():
                if not not_found_only:
                    if returncode not in (0, 255):
                        msg = (
                            f"LSF bjobs exited with code {returncode} "
                            "and returned no output"
                        )
                    else:
                        msg = "LSF bjobs returned empty output"
                    if snippet:
                        msg += f": {snippet}"
                    else:
                        msg += "."
                    warnings.add(msg)
                continue

            try:
                payload = json.loads(stdout, strict=False)
            except (ValueError, TypeError, RecursionError):
                if not not_found_only:
                    msg = "LSF bjobs returned unparseable JSON output"
                    if snippet:
                        msg += f": {snippet}"
                    else:
                        msg += "."
                    warnings.add(msg)
                continue

            records_list = _lsf_payload_records(payload)
            if records_list is None:
                if not not_found_only:
                    msg = "LSF bjobs JSON output did not contain a RECORDS list"
                    if snippet:
                        msg += f": {snippet}"
                    else:
                        msg += "."
                    warnings.add(msg)
                continue

            _lsf_index_records(payload, indexed=indexed, duplicates=duplicates)

            if (
                returncode not in (0, 255)
                and len(records_list) == 0
                and not not_found_only
            ):
                msg = f"LSF bjobs exited with code {returncode}"
                if snippet:
                    msg += f": {snippet}"
                else:
                    msg += "."
                warnings.add(msg)

        observations: Dict[Path, ReconciliationObservation] = {}

        for candidate, (job_id, index) in eligible:
            record = indexed.get((job_id, index))
            if record is None:
                continue

            token = _lsf_query_token(job_id, index)
            raw_stat = _lsf_value(record, "STAT")
            stat = raw_stat.upper() if raw_stat is not None else ""
            exit_reason = _lsf_value(record, "EXIT_REASON")
            keyword = _lsf_exit_reason_keyword(exit_reason)
            parsed_exit_code = _parse_lsf_exit_code(record.get("EXIT_CODE"))
            start = parse_scheduler_timestamp_utc(_lsf_value(record, "START_TIME"))
            finish = parse_scheduler_timestamp_utc(_lsf_value(record, "FINISH_TIME"))
            run_time = parse_duration_seconds(_lsf_value(record, "RUN_TIME"))
            max_mem_bytes = parse_memory_bytes(_lsf_value(record, "MAX_MEM"))

            if not start_time_matches(candidate.started_at_utc, start, finish):
                warnings.add(
                    f"LSF job {sanitize_text(token)} record does not match "
                    "the run start time; the job ID may have been reused."
                )
                continue

            (
                terminal,
                status,
                reason,
                mapped_exit_code,
                sig,
                sig_name,
            ) = _map_lsf_outcome(stat, parsed_exit_code, keyword)
            if not terminal and status != "running":
                continue

            started_at_utc = start
            ended_at_utc = finish if terminal else None
            elapsed_seconds = run_time
            if (
                elapsed_seconds is None
                and started_at_utc is not None
                and ended_at_utc is not None
            ):
                diff = ended_at_utc - started_at_utc
                if math.isfinite(diff):
                    elapsed_seconds = max(0.0, diff)

            sanitized_token = sanitize_text(token)
            sanitized_stat = sanitize_text(stat)
            detail_parts: List[str] = [f"STAT={sanitized_stat}"]
            if terminal and mapped_exit_code is not None:
                detail_parts.append(f"EXIT_CODE={mapped_exit_code}")
            if terminal and keyword is not None:
                detail_parts.append(sanitize_text(keyword))
            raw_detail = f"LSF job {sanitized_token}: {', '.join(detail_parts)}."
            detail = truncate_snippet(raw_detail, _DETAIL_MAX_LENGTH)

            evidence: Dict[str, Any] = {
                "query_source": "bjobs",
                "job_id": sanitize_text(job_id),
                "job_index": sanitize_text(index) if index is not None else None,
                "stat": sanitized_stat,
                "exit_code": mapped_exit_code,
                "exit_reason_keyword": keyword,
                "max_mem_bytes": max_mem_bytes,
            }

            observations[candidate.run_dir] = ReconciliationObservation(
                adapter=self.name,
                terminal=terminal,
                status=status,
                reason=reason,
                confidence="medium",
                detail=detail,
                exit_code=mapped_exit_code,
                signal=sig,
                signal_name=sig_name,
                started_at_utc=started_at_utc,
                ended_at_utc=ended_at_utc,
                elapsed_seconds=elapsed_seconds,
                evidence=evidence,
            )

        return AdapterBatchResult(
            observations=observations,
            warnings=tuple(warnings.finish()),
        )
