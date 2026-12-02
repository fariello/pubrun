"""Sun Grid Engine (SGE) ``qacct`` out-of-band reconciliation adapter.

Uses only the Python standard library and never imports ``pubrun.core`` or
triggers auto-start hooks. Queries Son of Grid Engine, Open Grid Scheduler,
and Univa or Altair Grid Engine accounting records with one ``qacct -j`` call
per distinct job number (capped per reconciliation pass) in Coordinated
Universal Time (UTC), maps ``failed`` and ``exit_status`` to a reconciliation
observation, and caps every terminal verdict at ``medium`` confidence.
"""
from __future__ import annotations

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
    Mapping,
    Optional,
    Sequence,
    Tuple,
)

from pubrun.reconcile._scheduler_cli import (
    SCHED_DEFAULT_TIMEOUT_SECONDS,
    SCHED_MAX_BATCH_SIZE,
    BoundedWarnings,
    build_scheduler_env,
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

__all__ = ["SgeReconciliationAdapter"]

_SGE_JOB_ID_RE = re.compile(r"\A[0-9]{1,20}\Z")
_SGE_TASK_ID_RE = re.compile(r"\A[0-9]{1,10}\Z")
_SGE_LEADING_INT_RE = re.compile(r"\A([0-9]{1,10})(?:\Z|[\s:])")

_SGE_RERUN_FAILED_CODES: FrozenSet[int] = frozenset({24, 25})
_SGE_LIMIT_FAILED_CODE: int = 37

_SGE_FAILED_DESCRIPTIONS: Dict[int, str] = {
    1: "failed before job",
    2: "failed before job",
    3: "failed before job",
    4: "failed before job",
    5: "failed before job",
    6: "failed before job",
    7: "failed before job",
    8: "failed before job",
    9: "failed before job",
    10: "failed before job",
    11: "failed before job",
    24: "migrating",
    25: "rescheduling",
    26: "failed before job",
    37: "qmaster enforced limit",
    100: "assumedly after job",
}

_DETAIL_MAX_LENGTH: int = 500


def _sge_query(
    candidate: ReconciliationCandidate,
) -> Optional[Tuple[str, Optional[str]]]:
    """Return a validated ``(job_id, task_id)`` tuple for ``candidate``, or ``None``."""
    ids = scheduler_ids(candidate, "sge")
    if ids is None:
        return None
    job_id, _array_job_id, array_task_id = ids
    if _SGE_JOB_ID_RE.fullmatch(job_id) is None:
        return None
    if (
        array_task_id is not None
        and _SGE_TASK_ID_RE.fullmatch(array_task_id) is not None
    ):
        return (job_id, str(int(array_task_id)))
    return (job_id, None)


def _parse_qacct_records(stdout: str) -> List[Dict[str, str]]:
    """Parse ``qacct -j`` text output into records containing a non-empty ``jobnumber``."""
    if not isinstance(stdout, str):
        return []
    records: List[Dict[str, str]] = []
    current: Dict[str, str] = {}

    for raw_line in stdout.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue
        if len(stripped) >= 3 and stripped == "=" * len(stripped):
            if current:
                records.append(current)
                current = {}
            continue
        parts = stripped.split(None, 1)
        key = parts[0].lower()
        value = parts[1].strip() if len(parts) > 1 else ""
        if key not in current:
            current[key] = value

    if current:
        records.append(current)

    return [rec for rec in records if rec.get("jobnumber")]


def _parse_sge_int(raw: Any) -> Optional[int]:
    """Parse a leading non-negative ASCII integer from an SGE accounting value."""
    if not isinstance(raw, str):
        return None
    match = _SGE_LEADING_INT_RE.match(raw.strip())
    if match is None:
        return None
    return int(match.group(1))


def _is_not_found_only_stderr(stderr: str) -> bool:
    """Return ``True`` only when every non-empty stderr line contains ``not found``."""
    if not isinstance(stderr, str):
        return False
    lines = [line.strip() for line in stderr.splitlines() if line.strip()]
    return bool(lines) and all("not found" in line.lower() for line in lines)


def _sge_record_task(record: Mapping[str, Any]) -> Optional[str]:
    """Normalize a ``qacct`` record's ``taskid`` to ``None``, ASCII digits, or ``'invalid'``."""
    if not isinstance(record, Mapping):
        return "invalid"
    raw = record.get("taskid")
    if raw is None:
        return None
    if not isinstance(raw, str):
        return "invalid"
    stripped = raw.strip()
    if stripped.lower() == "undefined":
        return None
    if _SGE_TASK_ID_RE.fullmatch(stripped) is not None:
        return str(int(stripped))
    return "invalid"


def _select_sge_record(
    records: Sequence[Dict[str, str]],
    job_id: str,
    task_id: Optional[str],
    started_at_utc: Optional[float],
) -> Tuple[Optional[Dict[str, str]], Optional[str]]:
    """Select the matching ``qacct`` record for ``(job_id, task_id)`` and run start time.

    Returns ``(record, warning)``. Rejects records failing the start-time reuse
    guard and returns ``(None, None)`` when multiple candidates remain and any
    lacks a parsable ``end_time`` or ties for the greatest ``end_time``.
    """
    matched: List[Dict[str, str]] = []
    for rec in records:
        if not isinstance(rec, Mapping):
            continue
        raw_job = rec.get("jobnumber")
        if not isinstance(raw_job, str) or raw_job.strip() != job_id:
            continue
        if _sge_record_task(rec) != task_id:
            continue
        matched.append(rec)

    if not matched:
        return (None, None)

    remaining: List[Dict[str, str]] = []
    dropped_for_start = 0
    for rec in matched:
        start = parse_scheduler_timestamp_utc(rec.get("start_time"))
        end = parse_scheduler_timestamp_utc(rec.get("end_time"))
        if not start_time_matches(started_at_utc, start, end):
            dropped_for_start += 1
            continue
        remaining.append(rec)

    if not remaining:
        if dropped_for_start > 0:
            return (
                None,
                f"SGE job {sanitize_text(job_id)} accounting does not match "
                "the run start time; the job ID may have been reused.",
            )
        return (None, None)

    if len(remaining) == 1:
        return (remaining[0], None)

    timed: List[Tuple[float, Dict[str, str]]] = []
    for rec in remaining:
        end_ts = parse_scheduler_timestamp_utc(rec.get("end_time"))
        if end_ts is None:
            return (None, None)
        timed.append((end_ts, rec))

    max_end = max(end_ts for end_ts, _ in timed)
    latest = [rec for end_ts, rec in timed if end_ts == max_end]
    if len(latest) != 1:
        return (None, None)
    return (latest[0], None)


def _map_sge_outcome(
    failed: Optional[int],
    exit_status: Optional[int],
) -> Tuple[bool, str, str, Optional[int], Optional[int], Optional[str]]:
    """Map SGE ``failed`` and ``exit_status`` codes to reconciliation outcome fields.

    Returns ``(terminal, status, reason, exit_code, signal, signal_name)``.
    """
    norm_failed: Optional[int] = (
        None
        if isinstance(failed, bool) or not isinstance(failed, int)
        else failed
    )
    norm_exit: Optional[int] = (
        None
        if isinstance(exit_status, bool) or not isinstance(exit_status, int)
        else exit_status
    )

    if norm_failed is None:
        return (False, "unresolved", "sge_no_failed_field", None, None, None)
    if norm_failed in _SGE_RERUN_FAILED_CODES:
        return (False, "unresolved", "sge_rescheduled", None, None, None)
    if norm_failed == 0 and norm_exit == 0:
        return (True, "completed", "completed", 0, None, None)
    if norm_failed == 0 and norm_exit is None:
        return (False, "unresolved", "sge_no_exit_status", None, None, None)

    fields = (
        signal_exit_fields(norm_exit - 128)
        if norm_exit is not None and 129 <= norm_exit <= 192
        else None
    )
    if fields is not None:
        _ec, sig, name = fields
        return (True, "crashed", "failed", norm_exit, sig, name)
    if norm_failed in (_SGE_LIMIT_FAILED_CODE, 100):
        return (True, "crashed", "failed", norm_exit, None, None)
    return (True, "failed", "failed", norm_exit, None, None)


class SgeReconciliationAdapter:
    """Reconcile SGE jobs via bounded per-job ``qacct -j`` accounting queries."""

    name: str = "sge"
    priority: int = 13

    def __init__(
        self,
        max_queries: int = SCHED_MAX_BATCH_SIZE,
        timeout_seconds: float = SCHED_DEFAULT_TIMEOUT_SECONDS,
        qacct_bin: Optional[str] = None,
        runner: Optional[Callable[..., Any]] = None,
    ) -> None:
        self.max_queries: int = validate_batch_size(max_queries)
        self.timeout_seconds: float = validate_timeout_seconds(timeout_seconds)
        self._qacct_bin: Optional[str] = qacct_bin
        self._runner: Callable[..., Any] = (
            runner if runner is not None else subprocess.run
        )

    def can_handle(self, candidate: ReconciliationCandidate) -> bool:
        """Return ``True`` when ``candidate`` carries a valid SGE job identifier."""
        return _sge_query(candidate) is not None

    def reconcile_batch(
        self, candidates: Sequence[ReconciliationCandidate]
    ) -> AdapterBatchResult:
        """Reconcile SGE candidates with one ``qacct -j`` call per distinct job number."""
        eligible: List[Tuple[ReconciliationCandidate, Tuple[str, Optional[str]]]] = []
        for candidate in candidates:
            query = _sge_query(candidate)
            if query is not None:
                eligible.append((candidate, query))

        if not eligible:
            return AdapterBatchResult(observations={})

        qacct_path = resolve_binary(self._qacct_bin, "qacct")
        if qacct_path is None:
            return AdapterBatchResult(
                observations={},
                warnings=(
                    "SGE qacct was not found on PATH; skipping SGE reconciliation.",
                ),
            )

        # Preserve SGE_ROOT and SGE_CELL so qacct locates the accounting file.
        env = build_scheduler_env()
        warnings = BoundedWarnings("qacct")

        distinct_job_ids = list(
            dict.fromkeys(job_id for _, (job_id, _) in eligible)
        )
        query_job_ids = distinct_job_ids[: self.max_queries]
        skipped_count = len(distinct_job_ids) - len(query_job_ids)
        if skipped_count > 0:
            warnings.add(
                f"Skipped {skipped_count} SGE job(s) beyond the limit of "
                f"{self.max_queries} qacct calls per reconciliation pass."
            )

        records_by_job: Dict[str, List[Dict[str, str]]] = {}
        for job_number in query_job_ids:
            cmd = [qacct_path, "-j", job_number]
            try:
                proc = run_scheduler_cmd(
                    self._runner,
                    cmd,
                    timeout_seconds=self.timeout_seconds,
                    env=env,
                )
            except OSError as exc:
                warnings.add(
                    f"Failed to execute SGE qacct: {truncate_snippet(str(exc))}"
                )
                break
            except subprocess.TimeoutExpired:
                warnings.add(
                    f"SGE qacct timed out after {self.timeout_seconds:g}s "
                    f"for job {sanitize_text(job_number)}; "
                    "skipping remaining SGE jobs."
                )
                break

            raw_stdout = getattr(proc, "stdout", "")
            raw_stderr = getattr(proc, "stderr", "")
            stdout = raw_stdout if isinstance(raw_stdout, str) else ""
            stderr = raw_stderr if isinstance(raw_stderr, str) else ""
            returncode = getattr(proc, "returncode", 0)

            if isinstance(returncode, bool) or returncode != 0:
                if _is_not_found_only_stderr(stderr):
                    continue
                snippet = truncate_snippet(stderr)
                msg = (
                    f"SGE qacct exited with code {returncode} "
                    f"for job {sanitize_text(job_number)}"
                )
                if snippet:
                    msg += f": {snippet}"
                else:
                    msg += "."
                warnings.add(msg)
                continue

            records_by_job[job_number] = _parse_qacct_records(stdout)

        observations: Dict[Path, ReconciliationObservation] = {}
        for candidate, (job_id, task_id) in eligible:
            job_records = records_by_job.get(job_id)
            if job_records is None:
                continue

            record, select_warning = _select_sge_record(
                job_records, job_id, task_id, candidate.started_at_utc
            )
            if select_warning is not None:
                warnings.add(select_warning)
            if record is None:
                continue

            failed = _parse_sge_int(record.get("failed"))
            exit_status = _parse_sge_int(record.get("exit_status"))
            started_at_utc = parse_scheduler_timestamp_utc(
                record.get("start_time")
            )
            ended_at_utc = parse_scheduler_timestamp_utc(record.get("end_time"))
            wallclock = parse_duration_seconds(record.get("ru_wallclock"))
            max_vmem_bytes = parse_memory_bytes(record.get("maxvmem"))

            (
                terminal,
                status,
                reason,
                exit_code,
                sig,
                sig_name,
            ) = _map_sge_outcome(failed, exit_status)
            if not terminal or failed is None:
                continue

            elapsed_seconds = wallclock
            if (
                elapsed_seconds is None
                and started_at_utc is not None
                and ended_at_utc is not None
            ):
                diff = ended_at_utc - started_at_utc
                if math.isfinite(diff):
                    elapsed_seconds = max(0.0, diff)

            sanitized_job_id = sanitize_text(job_id)
            sanitized_task_id = (
                sanitize_text(task_id) if task_id is not None else None
            )
            job_label = (
                f"{sanitized_job_id}.{sanitized_task_id}"
                if sanitized_task_id is not None
                else sanitized_job_id
            )
            failed_desc = _SGE_FAILED_DESCRIPTIONS.get(failed)
            failed_part = (
                f"failed={failed} ({failed_desc})"
                if failed_desc is not None
                else f"failed={failed}"
            )
            if exit_status is not None:
                raw_detail = (
                    f"SGE job {job_label}: {failed_part}, "
                    f"exit_status={exit_status}."
                )
            else:
                raw_detail = f"SGE job {job_label}: {failed_part}."
            detail = truncate_snippet(raw_detail, _DETAIL_MAX_LENGTH)

            evidence: Dict[str, Any] = {
                "query_source": "qacct",
                "job_id": sanitized_job_id,
                "task_id": sanitized_task_id,
                "failed_code": failed,
                "exit_status": exit_status,
                "max_vmem_bytes": max_vmem_bytes,
            }

            observations[candidate.run_dir] = ReconciliationObservation(
                adapter=self.name,
                terminal=True,
                status=status,
                reason=reason,
                confidence="medium",
                detail=detail,
                exit_code=exit_code,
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
