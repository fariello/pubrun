"""Zero-subprocess HPC batch scheduler metadata capture (Spec 86duv-tig80).

Inspects only allowlisted environment variables in ``os.environ`` (never spawns
``squeue``, ``sacct``, ``qstat``, ``bjobs``, or any other scheduler CLI).
Supports Slurm, PBS/Torque, LSF, and SGE, returning ``None`` when no supported
scheduler environment is detected so non-HPC manifests remain structurally
unchanged.
"""
import os
import re
from typing import Any, Dict, Optional

_SLURM_ALLOWED_STR_VARS = (
    ("SLURM_JOB_ID", "job_id"),
    ("SLURM_ARRAY_JOB_ID", "array_job_id"),
    ("SLURM_ARRAY_TASK_ID", "array_task_id"),
    ("SLURM_JOB_NAME", "job_name"),
    ("SLURM_JOB_PARTITION", "partition"),
)

_PBS_BRACKET_INDEX_RE = re.compile(r"\[(\d+)\]")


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


def _trimmed_env(key: str) -> str:
    return os.environ.get(key, "").strip()


def get_scheduler_info(config: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
    """Capture compact scheduler metadata from ``os.environ`` with zero subprocesses.

    Checks schedulers in deterministic order: Slurm, PBS/Torque, LSF, then SGE
    (SGE requires ``JOB_ID`` together with at least one SGE marker:
    ``SGE_TASK_ID``, ``SGE_ROOT``, or ``SGE_O_HOST``). Returns ``None`` outside
    a detected scheduler allocation.
    """
    # 1. Slurm (unchanged)
    job_id = _trimmed_env("SLURM_JOB_ID")
    array_job_id = _trimmed_env("SLURM_ARRAY_JOB_ID")
    if job_id or array_job_id:
        info: Dict[str, Any] = {"kind": "slurm"}
        for env_key, field_name in _SLURM_ALLOWED_STR_VARS:
            val = _trimmed_env(env_key)
            if not val:
                continue
            if field_name == "job_name":
                val = _redact_job_name(val, config)
            info[field_name] = val

        raw_count = _trimmed_env("SLURM_ARRAY_TASK_COUNT")
        if raw_count:
            try:
                count_val = int(raw_count)
                if count_val >= 0:
                    info["array_task_count"] = count_val
            except ValueError:
                pass

        info["capture_state"] = {"status": "complete"}
        return info

    # 2. PBS / Torque
    pbs_job_id = _trimmed_env("PBS_JOBID")
    if pbs_job_id:
        info = {"kind": "pbs", "job_id": pbs_job_id}
        pbs_task_id = _trimmed_env("PBS_ARRAY_INDEX") or _trimmed_env("PBS_ARRAYID")
        if not pbs_task_id:
            match = _PBS_BRACKET_INDEX_RE.search(pbs_job_id)
            if match:
                pbs_task_id = match.group(1)
        if pbs_task_id:
            bracket_idx = pbs_job_id.find("[")
            if bracket_idx != -1:
                prefix = pbs_job_id[:bracket_idx].strip()
                info["array_job_id"] = prefix if prefix else pbs_job_id
            else:
                info["array_job_id"] = pbs_job_id
            info["array_task_id"] = pbs_task_id

        pbs_job_name = _trimmed_env("PBS_JOBNAME")
        if pbs_job_name:
            info["job_name"] = _redact_job_name(pbs_job_name, config)
        pbs_queue = _trimmed_env("PBS_QUEUE")
        if pbs_queue:
            info["partition"] = pbs_queue

        info["capture_state"] = {"status": "complete"}
        return info

    # 3. LSF
    lsb_job_id = _trimmed_env("LSB_JOBID")
    if lsb_job_id:
        info = {"kind": "lsf", "job_id": lsb_job_id}
        raw_lsb_index = _trimmed_env("LSB_JOBINDEX")
        if raw_lsb_index:
            try:
                parsed_index = int(raw_lsb_index)
                if parsed_index > 0:
                    info["array_job_id"] = lsb_job_id
                    info["array_task_id"] = str(parsed_index)
            except ValueError:
                pass

        lsb_job_name = _trimmed_env("LSB_JOBNAME")
        if lsb_job_name:
            info["job_name"] = _redact_job_name(lsb_job_name, config)
        lsb_queue = _trimmed_env("LSB_QUEUE")
        if lsb_queue:
            info["partition"] = lsb_queue

        info["capture_state"] = {"status": "complete"}
        return info

    # 4. SGE (requires JOB_ID plus at least one SGE marker)
    sge_job_id = _trimmed_env("JOB_ID")
    if sge_job_id:
        sge_task_id = _trimmed_env("SGE_TASK_ID")
        sge_root = _trimmed_env("SGE_ROOT")
        sge_o_host = _trimmed_env("SGE_O_HOST")
        if sge_task_id or sge_root or sge_o_host:
            info = {"kind": "sge", "job_id": sge_job_id}
            if sge_task_id and sge_task_id.lower() != "undefined":
                info["array_job_id"] = sge_job_id
                info["array_task_id"] = sge_task_id

            sge_job_name = _trimmed_env("JOB_NAME")
            if sge_job_name:
                info["job_name"] = _redact_job_name(sge_job_name, config)
            sge_queue = _trimmed_env("QUEUE")
            if sge_queue:
                info["partition"] = sge_queue

            info["capture_state"] = {"status": "complete"}
            return info

    return None
