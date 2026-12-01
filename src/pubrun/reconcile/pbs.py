"""Batched Portable Batch System (PBS) ``qstat`` out-of-band reconciliation adapter.

Uses only the Python standard library and never imports ``pubrun.core`` or
triggers auto-start hooks. Queries OpenPBS and PBS Professional history records
with batched ``qstat -x -f -F json`` calls (at most 200 job IDs per call) in
Coordinated Universal Time (UTC), maps ``job_state`` and ``Exit_status`` to a
reconciliation observation, and caps every verdict at ``medium`` confidence.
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

__all__ = ["PbsReconciliationAdapter"]

_PBS_JOB_ID_RE = re.compile(
    r"\A[0-9]+(?:\[[0-9]*\])?(?:\.[A-Za-z0-9][A-Za-z0-9._-]{0,252})?\Z"
)
_ASCII_DIGITS_RE = re.compile(r"\A[0-9]+\Z")
_ASCII_INT_RE = re.compile(r"\A-?[0-9]+\Z")
_PBS_MATCH_KEY_RE = re.compile(r"\A([0-9]+)(?:\[([0-9]*)\])?(?:\.|\Z)")

_PBS_ACTIVE_STATES: FrozenSet[str] = frozenset(
    {"Q", "H", "W", "T", "R", "E", "B", "S", "U"}
)
_PBS_TERMINAL_STATES: FrozenSet[str] = frozenset({"F", "X"})

_PBS_EXEC_CODE_NAMES: Dict[int, str] = {
    -1: "JOB_EXEC_FAIL1",
    -2: "JOB_EXEC_FAIL2",
    -3: "JOB_EXEC_RETRY",
    -4: "JOB_EXEC_INITABT",
    -24: "JOB_EXEC_KILL_NCPUS_BURST",
    -25: "JOB_EXEC_KILL_NCPUS_SUM",
    -26: "JOB_EXEC_KILL_VMEM",
    -27: "JOB_EXEC_KILL_MEM",
    -28: "JOB_EXEC_KILL_CPUT",
    -29: "JOB_EXEC_KILL_WALLTIME",
}

_DETAIL_MAX_LENGTH: int = 500


def _pbs_query_id(candidate: ReconciliationCandidate) -> Optional[str]:
    """Return a validated PBS ``qstat`` query ID for ``candidate``, or ``None``."""
    ids = scheduler_ids(candidate, "pbs")
    if ids is None:
        return None
    job_id, _array_job_id, array_task_id = ids
    if _PBS_JOB_ID_RE.fullmatch(job_id) is None:
        return None
    if (
        "[]" in job_id
        and array_task_id is not None
        and _ASCII_DIGITS_RE.fullmatch(array_task_id) is not None
    ):
        return job_id.replace("[]", f"[{array_task_id}]", 1)
    return job_id


def _pbs_match_key(job_id: str) -> Optional[Tuple[str, Optional[str]]]:
    """Extract ``(digits, bracket_index)`` from a PBS job ID for alias matching.

    Returns ``None`` when ``job_id`` does not begin with ASCII digits plus an
    optional bracketed index followed by ``.`` or end-of-string. Non-array IDs
    produce ``(digits, None)`` while empty-bracket array IDs (``[]``) produce
    ``(digits, "")`` so they never alias each other.
    """
    if not isinstance(job_id, str):
        return None
    match = _PBS_MATCH_KEY_RE.match(job_id)
    if match is None:
        return None
    return (match.group(1), match.group(2))


def _pbs_index_jobs(
    payload: Any,
) -> Tuple[
    Dict[str, Dict[str, Any]],
    Dict[Tuple[str, Optional[str]], Tuple[str, Dict[str, Any]]],
]:
    """Index a parsed ``qstat -F json`` payload into exact and unique-alias maps."""
    if not isinstance(payload, dict):
        return ({}, {})
    jobs = payload.get("Jobs")
    if not isinstance(jobs, dict):
        return ({}, {})

    exact: Dict[str, Dict[str, Any]] = {}
    aliases: Dict[Tuple[str, Optional[str]], Tuple[str, Dict[str, Any]]] = {}
    collisions: Set[Tuple[str, Optional[str]]] = set()

    for raw_key, record in jobs.items():
        if not isinstance(raw_key, str) or not isinstance(record, dict):
            continue
        exact[raw_key] = record
        mkey = _pbs_match_key(raw_key)
        if mkey is None or mkey in collisions:
            continue
        if mkey in aliases:
            del aliases[mkey]
            collisions.add(mkey)
        else:
            aliases[mkey] = (raw_key, record)

    return (exact, aliases)


def _pbs_attr(record: Any, name: str) -> Any:
    """Read flat or nested dot-delimited attribute ``name`` from a PBS job dict."""
    if not isinstance(record, dict):
        return None
    if name in record:
        return record[name]
    if "." in name:
        prefix, suffix = name.split(".", 1)
        nested = record.get(prefix)
        if isinstance(nested, dict):
            return nested.get(suffix)
    return None


def _parse_pbs_exit_status(raw: Any) -> Optional[int]:
    """Parse a non-boolean integer or ASCII integer string, else return ``None``."""
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str):
        stripped = raw.strip()
        if _ASCII_INT_RE.fullmatch(stripped) is not None:
            try:
                return int(stripped)
            except ValueError:
                return None
    return None


def _map_pbs_outcome(
    job_state: str,
    exit_status: Optional[int],
) -> Tuple[bool, str, str, Optional[int], Optional[int], Optional[str]]:
    """Map PBS ``job_state`` and ``Exit_status`` to reconciliation outcome fields.

    Returns ``(terminal, status, reason, exit_code, signal, signal_name)``.
    """
    if job_state in _PBS_ACTIVE_STATES:
        return (False, "running", "pbs_active", None, None, None)
    if job_state not in _PBS_TERMINAL_STATES:
        return (False, "unresolved", "pbs_unknown", None, None, None)
    if exit_status is None:
        return (False, "unresolved", "pbs_no_exit_status", None, None, None)
    if exit_status == 0:
        return (True, "completed", "completed", 0, None, None)
    if exit_status in (-27, -26):
        return (True, "crashed", "oom_killed", None, None, None)
    if exit_status in (-29, -28):
        return (True, "crashed", "timeout", None, None, None)
    if exit_status < 0:
        return (True, "crashed", "failed", None, None, None)
    if 257 <= exit_status <= 320:
        sig_fields = signal_exit_fields(exit_status - 256)
        if sig_fields is not None:
            ec, sig, sig_name = sig_fields
            return (True, "crashed", "failed", ec, sig, sig_name)
    return (True, "failed", "failed", exit_status, None, None)


def _is_unknown_job_only_stderr(stderr: str) -> bool:
    """Return ``True`` only when every non-empty stderr line reports an unknown job."""
    if not isinstance(stderr, str):
        return False
    lines = [line.strip() for line in stderr.splitlines() if line.strip()]
    if not lines:
        return False
    return all("unknown job id" in line.lower() for line in lines)


class PbsReconciliationAdapter:
    """Reconcile OpenPBS and PBS Professional jobs via batched ``qstat`` calls."""

    name: str = "pbs"
    priority: int = 11

    def __init__(
        self,
        batch_size: int = SCHED_MAX_BATCH_SIZE,
        timeout_seconds: float = SCHED_DEFAULT_TIMEOUT_SECONDS,
        qstat_bin: Optional[str] = None,
        runner: Optional[Callable[..., Any]] = None,
    ) -> None:
        self.batch_size: int = validate_batch_size(batch_size)
        self.timeout_seconds: float = validate_timeout_seconds(timeout_seconds)
        self._qstat_bin: Optional[str] = qstat_bin
        self._runner: Callable[..., Any] = (
            runner if runner is not None else subprocess.run
        )

    def can_handle(self, candidate: ReconciliationCandidate) -> bool:
        """Return ``True`` when ``candidate`` carries a valid PBS job identifier."""
        return _pbs_query_id(candidate) is not None

    def reconcile_batch(
        self, candidates: Sequence[ReconciliationCandidate]
    ) -> AdapterBatchResult:
        """Reconcile PBS candidates in bounded ``<= 200`` ID ``qstat`` batches."""
        eligible: List[Tuple[ReconciliationCandidate, str]] = []
        for candidate in candidates:
            query_id = _pbs_query_id(candidate)
            if query_id is not None:
                eligible.append((candidate, query_id))

        if not eligible:
            return AdapterBatchResult(observations={})

        qstat_path = resolve_binary(self._qstat_bin, "qstat")
        if qstat_path is None:
            return AdapterBatchResult(
                observations={},
                warnings=(
                    "PBS qstat was not found on PATH; skipping PBS reconciliation.",
                ),
            )

        env = build_scheduler_env()
        warnings = BoundedWarnings("qstat")
        all_jobs: Dict[str, Dict[str, Any]] = {}

        query_ids = [query_id for _, query_id in eligible]
        for chunk in chunk_ids(query_ids, self.batch_size):
            cmd = [qstat_path, "-x", "-f", "-F", "json", *chunk]
            try:
                proc = run_scheduler_cmd(
                    self._runner,
                    cmd,
                    timeout_seconds=self.timeout_seconds,
                    env=env,
                )
            except OSError as exc:
                warnings.add(
                    f"Failed to execute PBS qstat: {truncate_snippet(str(exc))}"
                )
                break
            except subprocess.TimeoutExpired:
                warnings.add(
                    f"PBS qstat timed out after {self.timeout_seconds:g}s "
                    f"for {len(chunk)} job ID(s)."
                )
                continue

            raw_stdout = getattr(proc, "stdout", "")
            raw_stderr = getattr(proc, "stderr", "")
            stdout = raw_stdout if isinstance(raw_stdout, str) else ""
            stderr = raw_stderr if isinstance(raw_stderr, str) else ""
            returncode = getattr(proc, "returncode", 0)

            unknown_only = _is_unknown_job_only_stderr(stderr)
            snippet = truncate_snippet(stderr)

            if not stdout.strip():
                if not unknown_only:
                    if returncode != 0:
                        msg = f"PBS qstat exited with code {returncode} and returned no output"
                    else:
                        msg = "PBS qstat returned empty output"
                    if snippet:
                        msg += f": {snippet}"
                    else:
                        msg += "."
                    warnings.add(msg)
                continue

            try:
                payload = json.loads(stdout, strict=False)
            except (ValueError, TypeError, RecursionError):
                if not unknown_only:
                    msg = "PBS qstat returned unparseable JSON output"
                    if snippet:
                        msg += f": {snippet}"
                    else:
                        msg += "."
                    warnings.add(msg)
                continue

            if not isinstance(payload, dict) or not isinstance(
                payload.get("Jobs"), dict
            ):
                if not unknown_only:
                    msg = "PBS qstat JSON output did not contain a Jobs object"
                    if snippet:
                        msg += f": {snippet}"
                    else:
                        msg += "."
                    warnings.add(msg)
                continue

            jobs_obj = payload["Jobs"]
            valid_count = 0
            for raw_key, rec in jobs_obj.items():
                if isinstance(raw_key, str) and isinstance(rec, dict):
                    all_jobs[raw_key] = rec
                    valid_count += 1

            if returncode != 0 and valid_count == 0 and not unknown_only:
                msg = f"PBS qstat exited with code {returncode}"
                if snippet:
                    msg += f": {snippet}"
                else:
                    msg += "."
                warnings.add(msg)

        exact, aliases = _pbs_index_jobs({"Jobs": all_jobs})
        observations: Dict[Path, ReconciliationObservation] = {}

        for candidate, query_id in eligible:
            matched_key: Optional[str] = None
            record: Optional[Dict[str, Any]] = None

            if query_id in exact:
                matched_key = query_id
                record = exact[query_id]
            else:
                mkey = _pbs_match_key(query_id)
                if mkey is not None and mkey in aliases:
                    matched_key, record = aliases[mkey]

            if matched_key is None or record is None:
                continue

            raw_state = _pbs_attr(record, "job_state")
            job_state = (
                raw_state.strip().upper() if isinstance(raw_state, str) else ""
            )
            exit_status = _parse_pbs_exit_status(
                _pbs_attr(record, "Exit_status")
            )
            substate = _parse_pbs_exit_status(_pbs_attr(record, "substate"))
            stime = parse_scheduler_timestamp_utc(_pbs_attr(record, "stime"))
            obittime = parse_scheduler_timestamp_utc(
                _pbs_attr(record, "obittime")
            )
            walltime = parse_duration_seconds(
                _pbs_attr(record, "resources_used.walltime")
            )
            max_mem_bytes = parse_memory_bytes(
                _pbs_attr(record, "resources_used.mem")
            )

            if not start_time_matches(candidate.started_at_utc, stime, obittime):
                warnings.add(
                    f"PBS job {sanitize_text(query_id)} record does not match "
                    f"the run start time; the job ID may have been reused."
                )
                continue

            terminal, status, reason, exit_code, sig, sig_name = _map_pbs_outcome(
                job_state, exit_status
            )
            if not terminal and status != "running":
                continue

            started_at_utc = stime
            ended_at_utc = obittime if terminal else None
            elapsed_seconds = walltime
            if (
                elapsed_seconds is None
                and started_at_utc is not None
                and ended_at_utc is not None
            ):
                diff = ended_at_utc - started_at_utc
                if math.isfinite(diff):
                    elapsed_seconds = max(0.0, diff)

            sanitized_job_id = sanitize_text(matched_key)
            exec_code_name = (
                _PBS_EXEC_CODE_NAMES.get(exit_status)
                if exit_status is not None
                else None
            )

            if exit_status is not None:
                if exec_code_name is not None:
                    raw_detail = (
                        f"PBS job {sanitized_job_id}: job_state={job_state}, "
                        f"Exit_status={exit_status} ({exec_code_name})."
                    )
                else:
                    raw_detail = (
                        f"PBS job {sanitized_job_id}: job_state={job_state}, "
                        f"Exit_status={exit_status}."
                    )
            else:
                raw_detail = (
                    f"PBS job {sanitized_job_id}: job_state={job_state}."
                )
            detail = truncate_snippet(raw_detail, _DETAIL_MAX_LENGTH)

            evidence: Dict[str, Any] = {
                "query_source": "qstat",
                "job_id": sanitized_job_id,
                "job_state": job_state,
                "substate": substate,
                "exit_status": exit_status,
                "exec_code_name": exec_code_name,
                "max_mem_bytes": max_mem_bytes,
            }

            observations[candidate.run_dir] = ReconciliationObservation(
                adapter=self.name,
                terminal=terminal,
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
