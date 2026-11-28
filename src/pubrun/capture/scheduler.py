"""Zero-subprocess HPC batch scheduler metadata capture (Spec rnh8y4).

Inspects only allowlisted environment variables in ``os.environ`` (never spawns
``squeue``, ``sacct``, or any other scheduler CLI). Returns ``None`` when no
supported scheduler environment is detected so non-HPC manifests remain
structurally unchanged.
"""
import os
from typing import Any, Dict, Optional

_SLURM_ALLOWED_STR_VARS = (
    ("SLURM_JOB_ID", "job_id"),
    ("SLURM_ARRAY_JOB_ID", "array_job_id"),
    ("SLURM_ARRAY_TASK_ID", "array_task_id"),
    ("SLURM_JOB_NAME", "job_name"),
    ("SLURM_JOB_PARTITION", "partition"),
)


def _env_redaction_enabled(config: Optional[Dict[str, Any]]) -> bool:
    if isinstance(config, dict):
        red = config.get("redaction")
        if isinstance(red, dict) and "env_enabled" in red:
            return bool(red.get("env_enabled", True))
    return True


def _redact_job_name(raw_name: str, config: Optional[Dict[str, Any]]) -> str:
    if not _env_redaction_enabled(config):
        return raw_name
    try:
        from pubrun.capture.redaction import _redact_value_string_heuristics
        return _redact_value_string_heuristics(raw_name, config)
    except Exception:
        return raw_name


def get_scheduler_info(config: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Capture compact scheduler metadata from ``os.environ`` with zero subprocesses.

    Currently detects Slurm when ``SLURM_JOB_ID`` or ``SLURM_ARRAY_JOB_ID`` is
    non-empty after trimming whitespace. Returns ``None`` outside a detected
    scheduler allocation.
    """
    job_id = os.environ.get("SLURM_JOB_ID", "").strip()
    array_job_id = os.environ.get("SLURM_ARRAY_JOB_ID", "").strip()
    if not job_id and not array_job_id:
        return None

    info: Dict[str, Any] = {"kind": "slurm"}
    for env_key, field_name in _SLURM_ALLOWED_STR_VARS:
        val = os.environ.get(env_key, "").strip()
        if not val:
            continue
        if field_name == "job_name":
            val = _redact_job_name(val, config)
        info[field_name] = val

    raw_count = os.environ.get("SLURM_ARRAY_TASK_COUNT", "").strip()
    if raw_count:
        try:
            count_val = int(raw_count)
            if count_val >= 0:
                info["array_task_count"] = count_val
        except ValueError:
            pass

    info["capture_state"] = {"status": "complete"}
    return info
