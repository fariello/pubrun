"""Batch reconciliation orchestration engine.

Inspects run directories strictly read-only, skips already-reconciled and
in-band finalized runs, dispatches eligible candidates across registered
adapters in ``(priority, name)`` order, and persists write-once
``reconciliation.json`` sidecars only for terminal outcomes without ever
mutating ``manifest.json``.
"""
from __future__ import annotations

import json
import math
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

from pubrun.reconcile.base import (
    AdapterRegistry,
    ReconciliationCandidate,
    ReconciliationObservation,
    get_default_registry,
)
from pubrun.reconcile.sidecar import (
    RECONCILIATION_FILENAME,
    ReconciliationWriteError,
    build_reconciliation_record,
    load_reconciliation,
    write_reconciliation,
)

_LOCK_FILENAME = ".pubrun.lock"
_MANIFEST_FILENAME = "manifest.json"
_FINALIZED_MANIFEST_OUTCOMES = frozenset(
    ("completed", "failed", "interrupted", "ghost")
)

_SLURM_LEGACY_ENV_KEYS: Dict[str, str] = {
    "SLURM_JOB_ID": "job_id",
    "SLURM_ARRAY_JOB_ID": "array_job_id",
    "SLURM_ARRAY_TASK_ID": "array_task_id",
    "SLURM_JOB_NAME": "job_name",
    "SLURM_JOB_PARTITION": "partition",
}


@dataclass(frozen=True)
class RunReconciliationOutcome:
    """Result of inspecting and reconciling a single run directory."""

    run_dir: Path
    run_id: Optional[str]
    action: str
    adapter: Optional[str] = None
    status: Optional[str] = None
    reason: Optional[str] = None
    record: Optional[Dict[str, Any]] = None
    detail: Optional[str] = None


@dataclass(frozen=True)
class ReconciliationSummary:
    """Aggregate counts, adapter telemetry, warnings, and per-run outcomes."""

    inspected: int
    reconciled: int
    already_reconciled: int
    still_running: int
    unresolved: int
    skipped_finalized: int
    errors: int
    adapters_used: Tuple[str, ...]
    warnings: Tuple[str, ...]
    outcomes: Tuple[RunReconciliationOutcome, ...]

    def to_json_dict(self) -> Dict[str, Any]:
        """Return a strict JSON-serializable summary dictionary."""
        return {
            "inspected": self.inspected,
            "reconciled": self.reconciled,
            "already_reconciled": self.already_reconciled,
            "still_running": self.still_running,
            "unresolved": self.unresolved,
            "skipped_finalized": self.skipped_finalized,
            "errors": self.errors,
            "adapters_used": list(self.adapters_used),
            "warnings": list(self.warnings),
        }


def _norm_nonresolving(path: Path) -> str:
    norm = os.path.normpath(os.path.abspath(str(path)))
    return os.path.normcase(norm) if sys.platform == "win32" else norm


def _as_optional_int(value: Any) -> Optional[int]:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


def _as_optional_nonneg_int(value: Any) -> Optional[int]:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    return None


def _as_optional_finite_float(value: Any) -> Optional[float]:
    if (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    ):
        return float(value)
    return None


def _as_optional_str(value: Any) -> Optional[str]:
    if isinstance(value, str):
        stripped = value.strip()
        return stripped if stripped else None
    return None


def _read_json_dict_readonly(path: Path) -> Optional[Dict[str, Any]]:
    """Read a regular (non-symlink) JSON file as a dict without modifying it."""
    try:
        if path.is_symlink() or not path.is_file():
            return None
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _extract_manifest_outcome(manifest_data: Optional[Dict[str, Any]]) -> Optional[str]:
    if not isinstance(manifest_data, dict):
        return None
    status_sec = manifest_data.get("status")
    if isinstance(status_sec, dict):
        outcome = _as_optional_str(status_sec.get("outcome"))
        if outcome is not None:
            return outcome
    run_sec = manifest_data.get("run")
    if isinstance(run_sec, dict):
        outcome = _as_optional_str(run_sec.get("outcome"))
        if outcome is not None:
            return outcome
    return None


def _extract_run_id(
    lock_data: Optional[Dict[str, Any]],
    manifest_data: Optional[Dict[str, Any]],
) -> Optional[str]:
    if isinstance(lock_data, dict):
        rid = _as_optional_str(lock_data.get("run_id"))
        if rid is not None:
            return rid
    if isinstance(manifest_data, dict):
        run_sec = manifest_data.get("run")
        if isinstance(run_sec, dict):
            rid = _as_optional_str(run_sec.get("run_id")) or _as_optional_str(
                run_sec.get("id")
            )
            if rid is not None:
                return rid
    return None


def _plain_env_value(raw: Any) -> Optional[str]:
    if isinstance(raw, str):
        stripped = raw.strip()
        return stripped if stripped else None
    if isinstance(raw, dict) and raw.get("representation") == "plain":
        val = raw.get("value")
        if isinstance(val, str) and val.strip():
            return val.strip()
    return None


def _extract_legacy_slurm_env(env_section: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(env_section, dict):
        return None
    variables = env_section.get("variables")
    found: Dict[str, Any] = {}
    if isinstance(variables, list):
        for entry in variables:
            if not isinstance(entry, dict):
                continue
            name = entry.get("name")
            if isinstance(name, str) and name in _SLURM_LEGACY_ENV_KEYS:
                val = _plain_env_value(entry.get("value"))
                if val is not None:
                    found[_SLURM_LEGACY_ENV_KEYS[name]] = val
    elif isinstance(variables, dict):
        for env_key, field_name in _SLURM_LEGACY_ENV_KEYS.items():
            if env_key in variables:
                val = _plain_env_value(variables.get(env_key))
                if val is not None:
                    found[field_name] = val
    if "job_id" in found or "array_job_id" in found:
        found["kind"] = "slurm"
        return found
    return None


def _extract_scheduler(
    lock_data: Optional[Dict[str, Any]],
    manifest_data: Optional[Dict[str, Any]],
) -> Optional[Dict[str, Any]]:
    merged: Dict[str, Any] = {}
    if isinstance(lock_data, dict):
        lock_sched = lock_data.get("scheduler")
        if isinstance(lock_sched, dict) and lock_sched:
            merged.update(lock_sched)
    if isinstance(manifest_data, dict):
        man_sched = manifest_data.get("scheduler")
        if isinstance(man_sched, dict) and man_sched:
            merged.update(man_sched)
        elif not merged:
            legacy = _extract_legacy_slurm_env(manifest_data.get("environment"))
            if legacy:
                merged.update(legacy)
    return merged if merged else None


def _extract_hostname(
    lock_data: Optional[Dict[str, Any]],
    manifest_data: Optional[Dict[str, Any]],
) -> Optional[str]:
    if isinstance(lock_data, dict):
        host = _as_optional_str(lock_data.get("hostname"))
        if host is not None:
            return host
    if isinstance(manifest_data, dict):
        host_sec = manifest_data.get("host")
        if isinstance(host_sec, dict):
            raw_host = host_sec.get("hostname")
            if isinstance(raw_host, dict):
                host = _as_optional_str(raw_host.get("value"))
            else:
                host = _as_optional_str(raw_host)
            if host is not None:
                return host
    return None


def _extract_raw_script(
    lock_data: Optional[Dict[str, Any]],
    manifest_data: Optional[Dict[str, Any]],
) -> Optional[str]:
    if isinstance(lock_data, dict):
        script = _as_optional_str(lock_data.get("script"))
        if script is not None:
            return script
    if isinstance(manifest_data, dict):
        inv = manifest_data.get("invocation")
        if isinstance(inv, dict):
            script_sec = inv.get("script")
            if isinstance(script_sec, dict):
                basename = _as_optional_str(script_sec.get("basename"))
                if basename is not None:
                    return basename
            exec_sec = inv.get("executable")
            if isinstance(exec_sec, dict):
                exec_basename = _as_optional_str(exec_sec.get("basename"))
                if exec_basename is not None:
                    return exec_basename
            argv = inv.get("argv")
            if isinstance(argv, list) and argv:
                first = _as_optional_str(argv[0])
                if first is not None:
                    return first
    return None


def candidate_from_run_dir(
    run_dir: Path,
    manifest_data: Optional[Dict[str, Any]] = None,
) -> Optional[ReconciliationCandidate]:
    """Build a read-only ``ReconciliationCandidate`` from ``run_dir``, or return ``None``."""
    base_dir = Path(run_dir)
    if base_dir.is_symlink() or not base_dir.exists() or not base_dir.is_dir():
        return None

    lock_path = base_dir / _LOCK_FILENAME
    manifest_path = base_dir / _MANIFEST_FILENAME

    has_lock = not lock_path.is_symlink() and lock_path.is_file()
    has_manifest = not manifest_path.is_symlink() and manifest_path.is_file()
    if not has_lock and not has_manifest:
        return None

    lock_data = _read_json_dict_readonly(lock_path) if has_lock else None
    if has_manifest:
        manifest_data = (
            manifest_data
            if isinstance(manifest_data, dict)
            else _read_json_dict_readonly(manifest_path)
        )
    else:
        manifest_data = None

    run_id = _extract_run_id(lock_data, manifest_data)
    manifest_outcome = _extract_manifest_outcome(manifest_data)
    current_status = manifest_outcome if manifest_outcome is not None else (
        "running" if has_lock else None
    )

    pid: Optional[int] = None
    wrapper_pid: Optional[int] = None
    if isinstance(lock_data, dict):
        pid = _as_optional_int(lock_data.get("pid"))
        if lock_data.get("exec_wrapper") is True:
            raw_wrapper_pid = _as_optional_int(lock_data.get("wrapper_pid"))
            if raw_wrapper_pid is not None and raw_wrapper_pid > 0:
                wrapper_pid = raw_wrapper_pid
    if pid is None and isinstance(manifest_data, dict):
        proc_sec = manifest_data.get("process")
        if isinstance(proc_sec, dict):
            pid = _as_optional_int(proc_sec.get("pid"))

    hostname = _extract_hostname(lock_data, manifest_data)

    started_at_utc: Optional[float] = None
    if isinstance(lock_data, dict):
        started_at_utc = _as_optional_finite_float(lock_data.get("started_at_utc"))
    if started_at_utc is None and isinstance(manifest_data, dict):
        timing_sec = manifest_data.get("timing")
        if isinstance(timing_sec, dict):
            started_at_utc = _as_optional_finite_float(
                timing_sec.get("started_at_utc")
            )

    raw_script = _extract_raw_script(lock_data, manifest_data)

    boot_id: Optional[str] = None
    cgroup_version: Optional[int] = None
    cgroup_path: Optional[str] = None
    cgroup_oom_kill_start: Optional[int] = None
    cgroup_oom_group_kill_start: Optional[int] = None
    if isinstance(lock_data, dict):
        boot_id = _as_optional_str(lock_data.get("boot_id"))
        cgroup_version = _as_optional_int(lock_data.get("cgroup_version"))
        cgroup_path = _as_optional_str(lock_data.get("cgroup_path"))
        cgroup_oom_kill_start = _as_optional_nonneg_int(
            lock_data.get("cgroup_oom_kill_start")
        )
        cgroup_oom_group_kill_start = _as_optional_nonneg_int(
            lock_data.get("cgroup_oom_group_kill_start")
        )

    scheduler = _extract_scheduler(lock_data, manifest_data)

    return ReconciliationCandidate(
        run_dir=base_dir,
        run_id=run_id,
        current_status=current_status,
        manifest_outcome=manifest_outcome,
        has_manifest=has_manifest,
        has_lock=has_lock,
        pid=pid,
        hostname=hostname,
        started_at_utc=started_at_utc,
        raw_script=raw_script,
        boot_id=boot_id,
        cgroup_version=cgroup_version,
        cgroup_path=cgroup_path,
        cgroup_oom_kill_start=cgroup_oom_kill_start,
        cgroup_oom_group_kill_start=cgroup_oom_group_kill_start,
        scheduler=scheduler,
        wrapper_pid=wrapper_pid,
    )


def _lookup_observation(
    observations: Dict[Path, ReconciliationObservation],
    candidate_dir: Path,
    norm_obs: Dict[str, ReconciliationObservation],
) -> Optional[ReconciliationObservation]:
    obs = observations.get(candidate_dir)
    if obs is not None:
        return obs
    return norm_obs.get(_norm_nonresolving(candidate_dir))


def reconcile_runs(
    run_dirs: Sequence[Path],
    *,
    registry: Optional[AdapterRegistry] = None,
    now_utc: Optional[float] = None,
) -> ReconciliationSummary:
    """Reconcile unfinalized run directories across registered adapters in priority order."""
    deduped_dirs: List[Path] = []
    seen_keys: Set[str] = set()
    for raw_dir in run_dirs:
        p = Path(raw_dir)
        norm_key = _norm_nonresolving(p)
        if norm_key not in seen_keys:
            seen_keys.add(norm_key)
            deduped_dirs.append(p)

    outcomes_by_key: Dict[str, RunReconciliationOutcome] = {}
    warnings: List[str] = []
    eligible: List[Tuple[str, ReconciliationCandidate]] = []

    for run_dir in deduped_dirs:
        prefetched_manifest: Optional[Dict[str, Any]] = None
        key = _norm_nonresolving(run_dir)
        if run_dir.is_symlink() or not run_dir.exists() or not run_dir.is_dir():
            msg = f"Skipping {run_dir}: run directory is a symlink or does not exist as a directory."
            warnings.append(msg)
            outcomes_by_key[key] = RunReconciliationOutcome(
                run_dir=run_dir,
                run_id=None,
                action="error",
                detail=msg,
            )
            continue

        sidecar_path = run_dir / RECONCILIATION_FILENAME
        if sidecar_path.is_symlink():
            msg = (
                f"Refusing to overwrite symlinked {RECONCILIATION_FILENAME} "
                f"in {run_dir}."
            )
            warnings.append(msg)
            outcomes_by_key[key] = RunReconciliationOutcome(
                run_dir=run_dir,
                run_id=None,
                action="error",
                detail=msg,
            )
            continue

        if sidecar_path.exists():
            existing = load_reconciliation(run_dir)
            if existing is not None:
                outcomes_by_key[key] = RunReconciliationOutcome(
                    run_dir=run_dir,
                    run_id=existing.get("run_id"),
                    action="already_reconciled",
                    adapter=existing.get("adapter"),
                    status=existing.get("status"),
                    reason=existing.get("reason"),
                    record=existing,
                    detail=existing.get("detail"),
                )
            else:
                msg = (
                    f"Existing {RECONCILIATION_FILENAME} in {run_dir} is malformed "
                    f"or invalid; refusing to overwrite."
                )
                warnings.append(msg)
                outcomes_by_key[key] = RunReconciliationOutcome(
                    run_dir=run_dir,
                    run_id=None,
                    action="error",
                    detail=msg,
                )
            continue

        manifest_data = _read_json_dict_readonly(run_dir / _MANIFEST_FILENAME)
        manifest_outcome = _extract_manifest_outcome(manifest_data)
        if manifest_outcome in _FINALIZED_MANIFEST_OUTCOMES:
            outcomes_by_key[key] = RunReconciliationOutcome(
                run_dir=run_dir,
                run_id=_extract_run_id(None, manifest_data),
                action="skipped_finalized",
                status=manifest_outcome,
            )
            continue

        if isinstance(manifest_data, dict):
            prefetched_manifest = manifest_data
        candidate = candidate_from_run_dir(run_dir, manifest_data=prefetched_manifest)
        if candidate is None:
            outcomes_by_key[key] = RunReconciliationOutcome(
                run_dir=run_dir,
                run_id=None,
                action="unresolved",
            )
            continue

        eligible.append((key, candidate))

    active_registry = registry if registry is not None else get_default_registry()
    adapters_used: List[str] = []
    remaining: List[Tuple[str, ReconciliationCandidate]] = list(eligible)

    for adapter in active_registry.list_adapters():
        if not remaining:
            break

        handled_pairs: List[Tuple[str, ReconciliationCandidate]] = []
        for key, cand in remaining:
            try:
                if adapter.can_handle(cand):
                    handled_pairs.append((key, cand))
            except Exception as exc:
                warnings.append(
                    f"Adapter {adapter.name!r} raised in can_handle for {cand.run_dir}: {exc}"
                )

        if not handled_pairs:
            continue

        adapters_used.append(adapter.name)
        handled_candidates = [cand for _, cand in handled_pairs]
        try:
            batch_result = adapter.reconcile_batch(handled_candidates)
        except Exception as exc:
            warnings.append(
                f"Adapter {adapter.name!r} raised in reconcile_batch: {exc}"
            )
            continue

        for warn_msg in getattr(batch_result, "warnings", ()) or ():
            if isinstance(warn_msg, str) and warn_msg:
                warnings.append(warn_msg)
        for err_msg in getattr(batch_result, "errors", ()) or ():
            if isinstance(err_msg, str) and err_msg:
                warnings.append(err_msg)

        observations = getattr(batch_result, "observations", None)
        if not isinstance(observations, dict):
            warnings.append(
                f"Adapter {adapter.name!r} returned non-dict observations."
            )
            continue

        norm_obs: Dict[str, ReconciliationObservation] = {}
        for raw_key, raw_val in observations.items():
            if not isinstance(raw_key, (Path, str)):
                warnings.append(
                    f"Adapter {adapter.name!r} returned non-path observation key {raw_key!r}."
                )
                continue
            if not isinstance(raw_val, ReconciliationObservation):
                warnings.append(
                    f"Adapter {adapter.name!r} returned non-observation value for {raw_key!r}."
                )
                continue
            norm_obs[_norm_nonresolving(Path(raw_key))] = raw_val

        resolved_keys: Set[str] = set()
        for key, cand in handled_pairs:
            obs = _lookup_observation(observations, cand.run_dir, norm_obs)
            if not isinstance(obs, ReconciliationObservation):
                continue

            for obs_warn in getattr(obs, "warnings", ()) or ():
                if isinstance(obs_warn, str) and obs_warn:
                    warnings.append(obs_warn)

            if obs.terminal is True:
                resolved_keys.add(key)
                manifest_data = _read_json_dict_readonly(
                    cand.run_dir / _MANIFEST_FILENAME
                )
                manifest_outcome = _extract_manifest_outcome(manifest_data)
                if manifest_outcome in _FINALIZED_MANIFEST_OUTCOMES:
                    outcomes_by_key[key] = RunReconciliationOutcome(
                        run_dir=cand.run_dir,
                        run_id=_extract_run_id(None, manifest_data) or cand.run_id,
                        action="skipped_finalized",
                        status=manifest_outcome,
                    )
                    continue
                try:
                    record = build_reconciliation_record(
                        cand, obs, reconciled_at_utc=now_utc
                    )
                    write_reconciliation(cand.run_dir, record)
                except FileExistsError:
                    existing = load_reconciliation(cand.run_dir)
                    if existing is not None:
                        outcomes_by_key[key] = RunReconciliationOutcome(
                            run_dir=cand.run_dir,
                            run_id=existing.get("run_id"),
                            action="already_reconciled",
                            adapter=existing.get("adapter"),
                            status=existing.get("status"),
                            reason=existing.get("reason"),
                            record=existing,
                            detail=existing.get("detail"),
                        )
                    else:
                        msg = (
                            f"Concurrent {RECONCILIATION_FILENAME} in {cand.run_dir} "
                            f"is malformed or unreadable; refusing to overwrite."
                        )
                        warnings.append(msg)
                        outcomes_by_key[key] = RunReconciliationOutcome(
                            run_dir=cand.run_dir,
                            run_id=cand.run_id,
                            action="error",
                            adapter=obs.adapter,
                            detail=msg,
                        )
                except (ReconciliationWriteError, OSError, ValueError, TypeError) as exc:
                    msg = (
                        f"Failed to write {RECONCILIATION_FILENAME} for "
                        f"{cand.run_dir}: {exc}"
                    )
                    warnings.append(msg)
                    outcomes_by_key[key] = RunReconciliationOutcome(
                        run_dir=cand.run_dir,
                        run_id=cand.run_id,
                        action="error",
                        adapter=obs.adapter,
                        detail=msg,
                    )
                else:
                    outcomes_by_key[key] = RunReconciliationOutcome(
                        run_dir=cand.run_dir,
                        run_id=record.get("run_id"),
                        action="reconciled",
                        adapter=record.get("adapter"),
                        status=record.get("status"),
                        reason=record.get("reason"),
                        record=record,
                        detail=record.get("detail"),
                    )
            elif obs.terminal is False and obs.status == "running":
                resolved_keys.add(key)
                outcomes_by_key[key] = RunReconciliationOutcome(
                    run_dir=cand.run_dir,
                    run_id=cand.run_id,
                    action="still_running",
                    adapter=obs.adapter,
                    status="running",
                    reason=obs.reason,
                    record=None,
                    detail=obs.detail,
                )

        if resolved_keys:
            remaining = [
                (key, cand) for key, cand in remaining if key not in resolved_keys
            ]

    for key, cand in remaining:
        outcomes_by_key[key] = RunReconciliationOutcome(
            run_dir=cand.run_dir,
            run_id=cand.run_id,
            action="unresolved",
        )

    ordered_outcomes = tuple(
        outcomes_by_key[_norm_nonresolving(d)] for d in deduped_dirs
    )

    reconciled_count = sum(1 for o in ordered_outcomes if o.action == "reconciled")
    already_count = sum(1 for o in ordered_outcomes if o.action == "already_reconciled")
    running_count = sum(1 for o in ordered_outcomes if o.action == "still_running")
    unresolved_count = sum(1 for o in ordered_outcomes if o.action == "unresolved")
    skipped_count = sum(1 for o in ordered_outcomes if o.action == "skipped_finalized")
    error_count = sum(1 for o in ordered_outcomes if o.action == "error")

    return ReconciliationSummary(
        inspected=len(ordered_outcomes),
        reconciled=reconciled_count,
        already_reconciled=already_count,
        still_running=running_count,
        unresolved=unresolved_count,
        skipped_finalized=skipped_count,
        errors=error_count,
        adapters_used=tuple(adapters_used),
        warnings=tuple(warnings),
        outcomes=ordered_outcomes,
    )
