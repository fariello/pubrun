#!/usr/bin/env python3
"""Test 13: Simulated Slurm HPC job array with a shared parent snapshot.

Demonstrates how a High-Performance Computing (HPC) job array shares one parent
environment snapshot across tasks through ``PUBRUN_META_REF`` so each task
skips redundant package capture.

Commands exercised:
- ``pubrun meta --basic --out hpc_project/meta.json``: stands for capturing a
  shared node and environment snapshot once on shared storage before array
  submission.
- Three child processes with ``SLURM_ARRAY_JOB_ID``, ``SLURM_ARRAY_TASK_ID``,
  ``SLURM_JOB_ID``, and ``PUBRUN_META_REF`` set: stands for submitting a Slurm
  array job (on a cluster, ``sbatch --array=0-2 train.sh``) where each task
  disables per-task package capture.
- ``pubrun status --json`` and ``pubrun status --json --job <id>``: verifies
  the array rollup (``array_groups``) and per-task drill-down.
- ``pubrun show <task0_run_dir> --json`` from ``hpc_project/``: verifies
  report-time parent hydration using ``[report].meta_ref_allowed_dirs``.
- ``pubrun diff <task0_run_dir> <task1_run_dir> --json``: verifies task-to-task
  comparison detects the differing ``scheduler.array_task_id``.
"""
import json
import os
from pathlib import Path
import subprocess
import sys

ARRAY_JOB_ID = "990013"
TASK_IDS = ("0", "1", "2")
SCHEDULER_ENV_PREFIXES = ("SLURM_", "PBS_", "LSB_", "SGE_")


def _fail(message, stderr=""):
    sys.stderr.write("ERROR: %s\n" % message)
    if stderr:
        sys.stderr.write("Captured stderr:\n%s\n" % stderr)
    sys.exit(1)


def _run_cli(args, cwd=None, env=None):
    cmd = [sys.executable, "-m", "pubrun"] + list(args)
    result = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd is not None else None,
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        _fail(
            "Command %r exited with status %d" % (" ".join(args), result.returncode),
            result.stderr,
        )
    return result


def _parse_json(result, label):
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        _fail("Invalid JSON from %s: %s" % (label, exc), result.stderr)


def _collect_diff_keys(diff_section):
    """Collect dotted keys from a diff section (handles flat or nested dicts)."""
    keys = set()

    def _walk(node, prefix=""):
        if not isinstance(node, dict):
            return
        for key, value in node.items():
            full = "%s.%s" % (prefix, key) if prefix else str(key)
            keys.add(full)
            if isinstance(value, dict) and not ({"old", "new"} <= set(value.keys())):
                _walk(value, full)

    for bucket in ("modified", "added", "removed"):
        _walk(diff_section.get(bucket, {}))
    return keys


def _clean_scheduler_env():
    env = {}
    for key, value in os.environ.items():
        if key == "JOB_ID" or key.startswith(SCHEDULER_ENV_PREFIXES):
            continue
        env[key] = value
    return env


def main():
    print("Testing 13_hpc_array_meta_ref...")

    work_dir = Path.cwd()
    hpc_dir = (work_dir / "hpc_project").resolve()
    hpc_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Allow report-time hydration from hpc_project/ without touching
    # the shared working directory's root configuration.
    config_path = hpc_dir / ".pubrun.toml"
    config_content = (
        "[report]\n"
        "meta_ref_allowed_dirs = [%s]\n" % json.dumps(str(hpc_dir))
    )
    config_path.write_text(config_content, encoding="utf-8")

    # Step 2: Capture one shared parent snapshot (stands for running `pubrun meta`
    # once on shared storage before submitting the array).
    meta_path = hpc_dir / "meta.json"
    _run_cli(["meta", "--basic", "--out", str(meta_path)], cwd=work_dir)
    if not meta_path.is_file():
        _fail("Parent snapshot file was not created at %s" % meta_path)

    # Step 3: Run three simulated Slurm array tasks sharing PUBRUN_META_REF.
    child_code = (
        "import os\n"
        "import pubrun.noauto as pubrun\n"
        "task_id = os.environ['SLURM_ARRAY_TASK_ID']\n"
        "with pubrun.tracked_run(capture={'packages': {'mode': 'off'}}) as active:\n"
        "    score = sum((i + 1) * (int(task_id) + 1) for i in range(50))\n"
        "    pubrun.annotate('array_task_result', task_id=task_id, score=score)\n"
        "    run_dir = getattr(getattr(active, 'run_tracker', active), 'run_dir', None)\n"
        "print('RUN_DIR=' + str(run_dir))\n"
    )

    task_run_dirs = {}
    base_env = _clean_scheduler_env()
    for index, task_id in enumerate(TASK_IDS):
        child_env = dict(base_env)
        child_env["SLURM_ARRAY_JOB_ID"] = ARRAY_JOB_ID
        child_env["SLURM_ARRAY_TASK_ID"] = task_id
        child_env["SLURM_JOB_ID"] = str(int(ARRAY_JOB_ID) + index + 1)
        child_env["PUBRUN_META_REF"] = str(meta_path.resolve())

        proc = subprocess.run(
            [sys.executable, "-c", child_code],
            cwd=str(work_dir),
            env=child_env,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            _fail(
                "Array task %s exited with status %d" % (task_id, proc.returncode),
                proc.stderr,
            )

        run_dir = None
        for line in proc.stdout.splitlines():
            if line.startswith("RUN_DIR="):
                run_dir = line.split("=", 1)[1].strip()
                break
        if not run_dir:
            _fail(
                "Array task %s did not print RUN_DIR (stdout=%r)"
                % (task_id, proc.stdout),
                proc.stderr,
            )
        task_run_dirs[task_id] = str(Path(run_dir).resolve())

    # Step 4a: Verify the array rollup in `pubrun status --json`.
    status_all = _parse_json(_run_cli(["status", "--json"], cwd=work_dir), "status --json")
    array_groups = status_all.get("array_groups") or []
    matching_groups = [
        group
        for group in array_groups
        if isinstance(group, dict) and group.get("array_job_id") == ARRAY_JOB_ID
    ]
    if not matching_groups:
        _fail(
            "Expected array_groups entry for array_job_id=%s; got %r"
            % (ARRAY_JOB_ID, array_groups)
        )
    group = matching_groups[0]
    if group.get("task_count") != 3:
        _fail(
            "Expected task_count == 3 for array_job_id=%s; got %r"
            % (ARRAY_JOB_ID, group.get("task_count"))
        )

    # Step 4b: Verify per-task drill-down in `pubrun status --json --job`.
    status_job = _parse_json(
        _run_cli(["status", "--json", "--job", ARRAY_JOB_ID], cwd=work_dir),
        "status --json --job",
    )
    if status_job.get("matched_runs") != 3:
        _fail(
            "Expected matched_runs == 3 for --job %s; got %r"
            % (ARRAY_JOB_ID, status_job.get("matched_runs"))
        )
    returned_task_ids = {
        (run.get("scheduler") or {}).get("array_task_id")
        for run in status_job.get("runs", [])
        if isinstance(run, dict)
    }
    if returned_task_ids != set(TASK_IDS):
        _fail(
            "Expected scheduler.array_task_id set %r; got %r"
            % (set(TASK_IDS), returned_task_ids)
        )

    # Step 5: Verify report-time parent hydration from hpc_project/ where
    # `.pubrun.toml` allowlists the parent snapshot directory.
    task0_abs = task_run_dirs["0"]
    task1_abs = task_run_dirs["1"]
    show_payload = _parse_json(
        _run_cli(["show", task0_abs, "--json"], cwd=hpc_dir),
        "show --json",
    )
    parent_meta = show_payload.get("parent_metadata") or {}
    if parent_meta.get("status") != "hydrated":
        _fail("Expected parent_metadata.status == 'hydrated'; got %r" % parent_meta)
    inherited = parent_meta.get("inherited_sections") or []
    if "packages" not in inherited:
        _fail(
            "Expected 'packages' in parent_metadata.inherited_sections; got %r"
            % inherited
        )

    # Step 6: Verify task-to-task diff surfaces scheduler.array_task_id.
    diff_payload = _parse_json(
        _run_cli(["diff", task0_abs, task1_abs, "--json"], cwd=work_dir),
        "diff --json",
    )
    diff_keys = _collect_diff_keys(diff_payload.get("diff") or {})
    if "scheduler.array_task_id" not in diff_keys:
        _fail(
            "Expected 'scheduler.array_task_id' in diff keys; got %r"
            % sorted(diff_keys)
        )

    # Step 7: Print a concise summary and [PASS].
    print(
        "  array_groups rollup: array_job_id=%s, task_count=%d"
        % (group["array_job_id"], group["task_count"])
    )
    print(
        "  --job drill-down: matched_runs=%d, array_task_ids=%s"
        % (status_job["matched_runs"], sorted(returned_task_ids))
    )
    print(
        "  show hydration: status=%s, inherited_sections=%s"
        % (parent_meta["status"], inherited)
    )
    scheduler_diff_keys = sorted(k for k in diff_keys if k.startswith("scheduler."))
    print("  diff changed scheduler keys: %s" % scheduler_diff_keys)
    print("[PASS] PASS: 13_hpc_array_meta_ref.py")


if __name__ == "__main__":
    main()
