"""Behavioral tests for `pubrun exec` parity (`sample_hash`, preflight) and PBS/LSF/SGE scheduler capture."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from unittest import mock

import pytest

from pubrun.__main__ import main as cli_main
from pubrun.capture.scheduler import get_scheduler_info
from pubrun.report.reproducibility import compare_with_current_environment

PYTHON = sys.executable
REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
SCHEMA_PATH = REPO_ROOT / "schemas" / "manifest.schema.json"
SAMPLE_MANIFEST_PATH = Path(__file__).resolve().parent / "fixtures" / "sample_manifest.json"


def _clean_env(extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Build a clean subprocess environment with ``src/`` on PYTHONPATH."""
    exact_sched = frozenset({"JOB_ID", "JOB_NAME", "QUEUE"})
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("PUBRUN_", "SLURM_", "PBS_", "LSB_", "SGE_"))
        and k not in exact_sched
    }
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{SRC_DIR}{os.pathsep}{existing}" if existing else str(SRC_DIR)
    env["NO_COLOR"] = "1"
    env["PUBRUN_ICONS"] = "never"
    if extra:
        env.update(extra)
    return env


def _run_pubrun(
    *args: str,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    timeout: int = 30,
) -> subprocess.CompletedProcess:
    """Invoke ``python -m pubrun ...`` in a fresh subprocess."""
    return subprocess.run(
        [PYTHON, "-m", "pubrun", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(cwd) if cwd is not None else os.getcwd(),
        env=_clean_env(env),
        timeout=timeout,
    )


def _find_run_dirs(runs_dir: Path) -> List[Path]:
    if not runs_dir.is_dir():
        return []
    return sorted(
        p for p in runs_dir.iterdir()
        if p.is_dir() and p.name.startswith("pubrun-")
    )


def _make_runnable_tool(tmp_path: Path, name: str, marker_path: Optional[Path] = None) -> Path:
    """Create a standalone runnable tool whose bytes can be modified, chmodded, or deleted."""
    if sys.platform != "win32":
        tool = tmp_path / name
        lines = ["#!/bin/sh"]
        if marker_path is not None:
            lines.append(f'echo "ran" > "{marker_path}"')
        lines.append('echo "tool-ok"')
        tool.write_text("\n".join(lines) + "\n", encoding="utf-8")
        tool.chmod(0o755)
        return tool
    tool = tmp_path / f"{name}.cmd"
    lines = ["@echo off"]
    if marker_path is not None:
        lines.append(f'echo ran > "{marker_path}"')
    lines.append("echo tool-ok")
    tool.write_text("\r\n".join(lines) + "\r\n", encoding="utf-8")
    return tool


def _validate_schema(manifest: Dict[str, Any]) -> None:
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    jsonschema.validate(instance=manifest, schema=schema)


def _minimal_valid_manifest(
    run_id: str,
    started_utc: float,
    *,
    script_name: str = "train.py",
    outcome: str = "completed",
    exit_code: int = 0,
    elapsed: float = 5.0,
    scheduler: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    manifest: Dict[str, Any] = json.loads(SAMPLE_MANIFEST_PATH.read_text(encoding="utf-8"))
    manifest["run"]["run_id"] = run_id
    manifest["timing"]["started_at_utc"] = started_utc
    manifest["timing"]["ended_at_utc"] = started_utc + elapsed
    manifest["timing"]["workload_seconds"] = elapsed
    manifest["timing"]["elapsed_seconds"] = elapsed
    manifest["invocation"]["argv"] = [script_name]
    manifest["invocation"]["entrypoint_type"] = "script"
    manifest["invocation"]["script"] = {"basename": script_name}
    manifest["signals"] = {
        "exit_code": exit_code,
        "signals_received": [],
        "capture_state": {"status": "complete"},
    }
    manifest["status"]["outcome"] = outcome
    manifest["status"]["exit_code"] = exit_code
    if scheduler is not None:
        manifest["scheduler"] = scheduler
    else:
        manifest.pop("scheduler", None)
    return manifest


def _write_run_manifest(runs_dir: Path, run_id: str, started_utc: float, manifest: Dict[str, Any]) -> Path:
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(started_utc))
    rdir = runs_dir / f"pubrun-train-{ts}-12345-{run_id}"
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return rdir


def _check_by_name(checks: List[Dict[str, Any]], name: str) -> Dict[str, Any]:
    matches = [c for c in checks if c.get("name") == name]
    assert len(matches) == 1, f"Expected 1 check named {name!r}; got {[c.get('name') for c in checks]}"
    return matches[0]


# ---------------------------------------------------------------------------
# E-01 / V-01: pubrun exec --file-level sample_hash
# ---------------------------------------------------------------------------


class TestExecSampleHash:
    """Behavior tests for `pubrun exec --file-level sample_hash` (E-01 / V-01)."""

    def test_exec_help_lists_sample_hash_in_file_level_choices(self, tmp_path: Path) -> None:
        res = _run_pubrun("exec", "--help", cwd=tmp_path)
        assert res.returncode == 0, res.stderr
        collapsed = " ".join(res.stdout.split())
        assert "{none,name,stat,realpath,sample_hash,hash}" in collapsed
        assert "sample_hash" in collapsed

    def test_exec_sample_hash_large_file_and_directory_input(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"

        # Regular file larger than 3 MiB (4 MiB) proves bounded 3 x 1 MiB sampling.
        large_file = tmp_path / "dataset_4mib.bin"
        chunk = (b"pubrun-sample-hash-block-" * 42)[:1024]
        large_file.write_bytes(chunk * 4096)  # 4 MiB = 4,194,304 bytes
        assert large_file.stat().st_size == 4 * 1024 * 1024

        # Directory dataset proves directory fingerprinting (dir_fingerprint_v1).
        data_dir = tmp_path / "dataset_dir"
        data_dir.mkdir()
        (data_dir / "part-000.csv").write_text("id,val\n1,10\n", encoding="utf-8")
        (data_dir / "part-001.csv").write_text("id,val\n2,20\n", encoding="utf-8")

        res = _run_pubrun(
            "exec",
            "--dir",
            str(runs_dir),
            "-i",
            str(large_file),
            "-i",
            str(data_dir),
            "--file-level",
            "sample_hash",
            "--no-version-probe",
            "--quiet",
            "--",
            PYTHON,
            "-c",
            "pass",
            cwd=tmp_path,
        )
        assert res.returncode == 0, res.stderr

        run_dirs = _find_run_dirs(runs_dir)
        assert len(run_dirs) == 1
        manifest = json.loads((run_dirs[0] / "manifest.json").read_text(encoding="utf-8"))
        _validate_schema(manifest)

        inputs = manifest["data_files"]["inputs"]
        assert len(inputs) == 2

        by_type = {rec.get("entry_type"): rec for rec in inputs}
        assert "file" in by_type and "directory" in by_type

        file_rec = by_type["file"]
        assert file_rec["hash_status"] == "sampled"
        assert file_rec["hash_algorithm"] == "sampled_3x1mib_v1"
        assert file_rec["hash_stats"]["bytes_hashed"] == 3145728
        assert file_rec.get("sha256") is None

        dir_rec = by_type["directory"]
        assert dir_rec["hash_algorithm"] == "dir_fingerprint_v1"
        assert dir_rec["hash_status"] == "sampled"
        assert dir_rec.get("sha256") is None


# ---------------------------------------------------------------------------
# E-02 / V-02: pubrun exec preflight executable identity verification
# ---------------------------------------------------------------------------


class TestExecPreflight:
    """Behavior tests for `entrypoint_executable` preflight checks (E-02 / V-02)."""

    def test_preflight_exec_unchanged_modified_deleted_chmod_rerun_and_safety(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        marker_file = tmp_path / "sentinel_was_executed.txt"
        tool_path = _make_runnable_tool(tmp_path, "sentinel_solver", marker_path=marker_file)

        # Record a real `pubrun exec` run.
        exec_res = _run_pubrun(
            "exec",
            "--dir",
            str(runs_dir),
            "--no-version-probe",
            "--quiet",
            "--",
            str(tool_path),
            cwd=tmp_path,
        )
        assert exec_res.returncode == 0, exec_res.stderr
        assert marker_file.exists(), "sentinel executable should run during `pubrun exec`"
        marker_file.unlink()

        run_dirs = _find_run_dirs(runs_dir)
        assert len(run_dirs) == 1
        run_dir = run_dirs[0]

        # Case 1 + Case 8 (safety): unchanged executable matches, no entrypoint_script check, never executes binary.
        inspect_ok = _run_pubrun(
            "inspect",
            str(run_dir),
            "--preflight",
            "--json",
            "--fail-on",
            "mismatch",
            cwd=tmp_path,
        )
        assert inspect_ok.returncode == 0, f"stdout={inspect_ok.stdout}\nstderr={inspect_ok.stderr}"
        assert not marker_file.exists(), "preflight must never execute the recorded binary"

        payload_ok = json.loads(inspect_ok.stdout)
        checks_ok = payload_ok["preflight"]["checks"]
        assert all(c.get("name") != "entrypoint_script" for c in checks_ok)
        exe_chk = _check_by_name(checks_ok, "entrypoint_executable")
        assert exe_chk["comparison"] == "match"
        assert exe_chk["evidence_status"] == "observed"

        # Case 9a: `pubrun rerun <run> --preflight --fail-on mismatch` exits 0 when unchanged.
        rerun_ok = _run_pubrun(
            "rerun",
            str(run_dir),
            "--preflight",
            "--fail-on",
            "mismatch",
            cwd=tmp_path,
        )
        assert rerun_ok.returncode == 0, rerun_ok.stderr
        assert not marker_file.exists(), "rerun --preflight must never execute the recorded binary"

        # Case 4 (POSIX only): non-executable file -> non-zero exit + preflight_executable_not_executable.
        if sys.platform != "win32":
            tool_path.chmod(0o644)
            try:
                inspect_noexec = _run_pubrun(
                    "inspect",
                    str(run_dir),
                    "--preflight",
                    "--json",
                    "--fail-on",
                    "mismatch",
                    cwd=tmp_path,
                )
                assert inspect_noexec.returncode != 0
                payload_noexec = json.loads(inspect_noexec.stdout)
                noexec_chk = _check_by_name(payload_noexec["preflight"]["checks"], "entrypoint_executable")
                assert noexec_chk["comparison"] == "mismatch"
                finding_codes = {f["code"] for f in payload_noexec["findings"]}
                assert "preflight_executable_not_executable" in finding_codes
            finally:
                tool_path.chmod(0o755)

        # Case 2: modified bytes -> non-zero exit + preflight_executable_hash_mismatch.
        tool_path.write_bytes(tool_path.read_bytes() + b"\n# modified\n")
        inspect_mod = _run_pubrun(
            "inspect",
            str(run_dir),
            "--preflight",
            "--json",
            "--fail-on",
            "mismatch",
            cwd=tmp_path,
        )
        assert inspect_mod.returncode != 0
        assert not marker_file.exists()
        payload_mod = json.loads(inspect_mod.stdout)
        mod_chk = _check_by_name(payload_mod["preflight"]["checks"], "entrypoint_executable")
        assert mod_chk["comparison"] == "mismatch"
        assert any(f["code"] == "preflight_executable_hash_mismatch" for f in payload_mod["findings"])

        # Case 9b: `pubrun rerun <run> --preflight --fail-on mismatch` exits non-zero when bytes changed.
        rerun_mod = _run_pubrun(
            "rerun",
            str(run_dir),
            "--preflight",
            "--fail-on",
            "mismatch",
            cwd=tmp_path,
        )
        assert rerun_mod.returncode != 0
        assert not marker_file.exists()

        # Case 3: deleted file -> non-zero exit, preflight_executable_missing, and shutil.which hint on PATH.
        alt_bin_dir = tmp_path / "alt_path_bin"
        alt_bin_dir.mkdir()
        alt_tool = _make_runnable_tool(alt_bin_dir, "sentinel_solver", marker_path=marker_file)
        tool_path.unlink()

        path_env = f"{alt_bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"
        inspect_miss = _run_pubrun(
            "inspect",
            str(run_dir),
            "--preflight",
            "--json",
            "--fail-on",
            "mismatch",
            cwd=tmp_path,
            env={"PATH": path_env},
        )
        assert inspect_miss.returncode != 0
        assert not marker_file.exists()
        payload_miss = json.loads(inspect_miss.stdout)
        miss_chk = _check_by_name(payload_miss["preflight"]["checks"], "entrypoint_executable")
        assert miss_chk["comparison"] == "mismatch"
        assert miss_chk["evidence_status"] == "unavailable"
        assert miss_chk["details"].get("which_hint") == str(alt_tool)
        miss_findings = [
            f for f in payload_miss["findings"] if f["code"] == "preflight_executable_missing"
        ]
        assert len(miss_findings) == 1
        assert miss_findings[0]["severity"] == "warn"
        assert miss_findings[0]["impact"] == "material"
        assert miss_findings[0]["details"].get("which_hint") == str(alt_tool)

    def test_preflight_exec_size_only_over_cap_missing_identity_and_read_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        tool_path = _make_runnable_tool(tmp_path, "size_check_tool")
        raw_bytes = tool_path.read_bytes()
        digest = hashlib.sha256(raw_bytes).hexdigest()

        # Case 5a: no recorded hash + different size_bytes -> preflight_executable_size_mismatch.
        manifest_no_hash_diff_size = {
            "invocation": {
                "entrypoint_type": "exec",
                "executable": {
                    "path": str(tool_path),
                    "real_path": str(tool_path.resolve()),
                    "basename": tool_path.name,
                    "size_bytes": len(raw_bytes) + 123,
                    "sha256": None,
                    "sha256_skipped": "file exceeds 67108864 bytes",
                },
            }
        }
        res_sz = compare_with_current_environment(manifest_no_hash_diff_size, cwd=tmp_path)
        sz_chk = _check_by_name(res_sz["checks"], "entrypoint_executable")
        assert sz_chk["comparison"] == "mismatch"
        assert sz_chk["impact"] == "material"
        assert any(f["code"] == "preflight_executable_size_mismatch" for f in res_sz["findings"])

        # Case 5b: no recorded hash + matching size_bytes -> comparison unknown, evidence not_checked, reason in details.
        manifest_no_hash_same_size = {
            "invocation": {
                "entrypoint_type": "exec",
                "executable": {
                    "path": str(tool_path),
                    "real_path": str(tool_path.resolve()),
                    "basename": tool_path.name,
                    "size_bytes": len(raw_bytes),
                    "sha256": None,
                    "sha256_skipped": "file exceeds 67108864 bytes",
                },
            }
        }
        res_same = compare_with_current_environment(manifest_no_hash_same_size, cwd=tmp_path)
        same_chk = _check_by_name(res_same["checks"], "entrypoint_executable")
        assert same_chk["comparison"] == "unknown"
        assert same_chk["evidence_status"] == "not_checked"
        assert same_chk["impact"] == "informational"
        assert "reason" in same_chk["details"]
        assert "exceeds" in same_chk["details"]["reason"]

        # Case 5c: check_hashes=False with matching size_bytes -> comparison unknown, evidence not_checked.
        manifest_with_hash = {
            "invocation": {
                "entrypoint_type": "exec",
                "executable": {
                    "path": str(tool_path),
                    "real_path": str(tool_path.resolve()),
                    "basename": tool_path.name,
                    "size_bytes": len(raw_bytes),
                    "sha256": digest,
                },
            }
        }
        res_nohash = compare_with_current_environment(
            manifest_with_hash, cwd=tmp_path, check_hashes=False
        )
        nh_chk = _check_by_name(res_nohash["checks"], "entrypoint_executable")
        assert nh_chk["comparison"] == "unknown"
        assert nh_chk["evidence_status"] == "not_checked"
        assert "check_hashes=False" in nh_chk["details"]["reason"]

        # Case 6: file exceeding max_hash_bytes -> not_checked.
        res_cap = compare_with_current_environment(
            manifest_with_hash, cwd=tmp_path, max_hash_bytes=2
        )
        cap_chk = _check_by_name(res_cap["checks"], "entrypoint_executable")
        assert cap_chk["comparison"] == "not_checked"
        assert cap_chk["evidence_status"] == "not_checked"
        assert cap_chk["impact"] == "informational"

        # Case 7: missing invocation.executable (or neither path nor real_path) -> not_checked, no entrypoint_script.
        for missing_manifest in (
            {"invocation": {"entrypoint_type": "exec"}},
            {"invocation": {"entrypoint_type": "exec", "executable": {"basename": "solver"}}},
        ):
            res_noid = compare_with_current_environment(missing_manifest, cwd=tmp_path)
            assert all(c.get("name") != "entrypoint_script" for c in res_noid["checks"])
            noid_chk = _check_by_name(res_noid["checks"], "entrypoint_executable")
            assert noid_chk["comparison"] == "not_checked"
            assert noid_chk["evidence_status"] == "not_checked"
            assert noid_chk["impact"] == "informational"

        # Fallback from missing path to existing real_path works.
        manifest_real_fallback = {
            "invocation": {
                "entrypoint_type": "exec",
                "executable": {
                    "path": str(tmp_path / "gone_symlink"),
                    "real_path": str(tool_path.resolve()),
                    "basename": tool_path.name,
                    "size_bytes": len(raw_bytes),
                    "sha256": digest,
                },
            }
        }
        res_fb = compare_with_current_environment(manifest_real_fallback, cwd=tmp_path)
        fb_chk = _check_by_name(res_fb["checks"], "entrypoint_executable")
        assert fb_chk["comparison"] == "match"

        # OSError while reading file mirrors script branch -> mismatch + unavailable + preflight_executable_missing.
        with mock.patch(
            "pubrun.report.reproducibility._stream_file_digest",
            side_effect=PermissionError("read denied"),
        ):
            res_err = compare_with_current_environment(manifest_with_hash, cwd=tmp_path)
        err_chk = _check_by_name(res_err["checks"], "entrypoint_executable")
        assert err_chk["comparison"] == "mismatch"
        assert err_chk["evidence_status"] == "unavailable"
        assert err_chk["impact"] == "material"
        assert err_chk["severity"] == "warn"
        assert any(f["code"] == "preflight_executable_missing" for f in res_err["findings"])


# ---------------------------------------------------------------------------
# E-03 / V-03: PBS, LSF, and SGE zero-subprocess scheduler capture and status grouping
# ---------------------------------------------------------------------------


class TestSchedulerParity:
    """Behavior tests for PBS, LSF, and SGE capture, schema, grouping, and isolation (E-03 / V-03)."""

    def test_scheduler_pbs_lsf_sge_capture_precedence_and_schema(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def _forbid(*args: Any, **kwargs: Any) -> Any:
            raise AssertionError("get_scheduler_info must never spawn subprocesses")

        monkeypatch.setattr(subprocess, "run", _forbid)
        monkeypatch.setattr(subprocess, "Popen", _forbid)

        def _clear_sched() -> None:
            for key in list(os.environ.keys()):
                if key.startswith(("SLURM_", "PBS_", "LSB_", "SGE_")) or key in {
                    "JOB_ID",
                    "JOB_NAME",
                    "QUEUE",
                }:
                    monkeypatch.delenv(key, raising=False)

        _clear_sched()
        assert get_scheduler_info() is None

        # 1. PBS with bracketed PBS_JOBID: 12345[3].pbs-server
        monkeypatch.setenv("PBS_JOBID", " 12345[3].pbs-server ")
        monkeypatch.setenv("PBS_JOBNAME", "sim-sk-1234567890abcdef1234567890abcdef")
        monkeypatch.setenv("PBS_QUEUE", " gpu_long ")
        pbs_bracket = get_scheduler_info({"redaction": {"env_enabled": True}})
        assert pbs_bracket is not None
        assert pbs_bracket["kind"] == "pbs"
        assert pbs_bracket["job_id"] == "12345[3].pbs-server"
        assert pbs_bracket["array_job_id"] == "12345"
        assert pbs_bracket["array_task_id"] == "3"
        assert pbs_bracket["partition"] == "gpu_long"
        assert "[REDACTED]" in pbs_bracket["job_name"]
        assert "sk-1234567890abcdef" not in pbs_bracket["job_name"]
        assert "array_task_count" not in pbs_bracket
        assert pbs_bracket["capture_state"] == {"status": "complete"}
        _validate_schema(_minimal_valid_manifest("pbs00001", 1700000100.0, scheduler=pbs_bracket))

        # 2. PBS with non-bracketed PBS_JOBID + PBS_ARRAY_INDEX (and PBS_ARRAYID fallback)
        _clear_sched()
        monkeypatch.setenv("PBS_JOBID", "99887.pbs-head")
        monkeypatch.setenv("PBS_ARRAY_INDEX", " 14 ")
        monkeypatch.setenv("PBS_JOBNAME", "pbs-sweep")
        pbs_idx = get_scheduler_info()
        assert pbs_idx == {
            "kind": "pbs",
            "job_id": "99887.pbs-head",
            "array_job_id": "99887.pbs-head",
            "array_task_id": "14",
            "job_name": "pbs-sweep",
            "capture_state": {"status": "complete"},
        }
        _validate_schema(_minimal_valid_manifest("pbs00002", 1700000101.0, scheduler=pbs_idx))

        monkeypatch.delenv("PBS_ARRAY_INDEX")
        monkeypatch.setenv("PBS_ARRAYID", "22")
        pbs_arrid = get_scheduler_info()
        assert pbs_arrid is not None
        assert pbs_arrid["array_job_id"] == "99887.pbs-head"
        assert pbs_arrid["array_task_id"] == "22"

        # 3. PBS non-array (no bracket, no PBS_ARRAY_INDEX/PBS_ARRAYID)
        _clear_sched()
        monkeypatch.setenv("PBS_JOBID", "55555.pbs-head")
        monkeypatch.setenv("PBS_QUEUE", "standard")
        pbs_single = get_scheduler_info()
        assert pbs_single == {
            "kind": "pbs",
            "job_id": "55555.pbs-head",
            "partition": "standard",
            "capture_state": {"status": "complete"},
        }
        assert "array_job_id" not in pbs_single and "array_task_id" not in pbs_single
        _validate_schema(_minimal_valid_manifest("pbs00003", 1700000102.0, scheduler=pbs_single))

        # 4. LSF array
        _clear_sched()
        monkeypatch.setenv("LSB_JOBID", " 77001 ")
        monkeypatch.setenv("LSB_JOBINDEX", " 5 ")
        monkeypatch.setenv("LSB_JOBNAME", "lsf-train")
        monkeypatch.setenv("LSB_QUEUE", "short")
        lsf_arr = get_scheduler_info()
        assert lsf_arr == {
            "kind": "lsf",
            "job_id": "77001",
            "array_job_id": "77001",
            "array_task_id": "5",
            "job_name": "lsf-train",
            "partition": "short",
            "capture_state": {"status": "complete"},
        }
        assert "array_task_count" not in lsf_arr
        _validate_schema(_minimal_valid_manifest("lsf00001", 1700000200.0, scheduler=lsf_arr))

        # 5. LSF non-array (LSB_JOBINDEX=0) and malformed non-integer LSB_JOBINDEX ignored safely
        monkeypatch.setenv("LSB_JOBINDEX", "0")
        lsf_zero = get_scheduler_info()
        assert lsf_zero is not None
        assert lsf_zero["kind"] == "lsf"
        assert lsf_zero["job_id"] == "77001"
        assert "array_job_id" not in lsf_zero and "array_task_id" not in lsf_zero
        _validate_schema(_minimal_valid_manifest("lsf00002", 1700000201.0, scheduler=lsf_zero))

        monkeypatch.setenv("LSB_JOBINDEX", "not-an-integer")
        lsf_bad = get_scheduler_info()
        assert lsf_bad is not None
        assert lsf_bad["kind"] == "lsf"
        assert "array_job_id" not in lsf_bad and "array_task_id" not in lsf_bad

        # 6. SGE array
        _clear_sched()
        monkeypatch.setenv("JOB_ID", " 88010 ")
        monkeypatch.setenv("SGE_TASK_ID", " 12 ")
        monkeypatch.setenv("JOB_NAME", "sge-eval")
        monkeypatch.setenv("QUEUE", "all.q")
        sge_arr = get_scheduler_info()
        assert sge_arr == {
            "kind": "sge",
            "job_id": "88010",
            "array_job_id": "88010",
            "array_task_id": "12",
            "job_name": "sge-eval",
            "partition": "all.q",
            "capture_state": {"status": "complete"},
        }
        assert "array_task_count" not in sge_arr
        _validate_schema(_minimal_valid_manifest("sge00001", 1700000300.0, scheduler=sge_arr))

        # 7. SGE non-array: SGE_TASK_ID=undefined and SGE_TASK_ID=UNDEFINED still detect sge, omit array fields
        for undef_val in ("undefined", "UNDEFINED"):
            monkeypatch.setenv("SGE_TASK_ID", undef_val)
            sge_single = get_scheduler_info()
            assert sge_single is not None
            assert sge_single["kind"] == "sge"
            assert sge_single["job_id"] == "88010"
            assert "array_job_id" not in sge_single and "array_task_id" not in sge_single
            _validate_schema(_minimal_valid_manifest("sge00002", 1700000301.0, scheduler=sge_single))

        # SGE_ROOT or SGE_O_HOST also satisfy marker requirement
        monkeypatch.delenv("SGE_TASK_ID")
        monkeypatch.setenv("SGE_ROOT", "/opt/sge")
        sge_root_only = get_scheduler_info()
        assert sge_root_only is not None and sge_root_only["kind"] == "sge"
        assert "array_job_id" not in sge_root_only

        # 8. Bare JOB_ID without any SGE marker returns None
        _clear_sched()
        monkeypatch.setenv("JOB_ID", "424242")
        monkeypatch.setenv("JOB_NAME", "generic-ci-job")
        monkeypatch.setenv("QUEUE", "default")
        assert get_scheduler_info() is None

        # 9. Precedence: Slurm > PBS > LSF > SGE
        _clear_sched()
        monkeypatch.setenv("SLURM_JOB_ID", "111")
        monkeypatch.setenv("PBS_JOBID", "222.pbs")
        monkeypatch.setenv("LSB_JOBID", "333")
        monkeypatch.setenv("JOB_ID", "444")
        monkeypatch.setenv("SGE_ROOT", "/opt/sge")
        assert get_scheduler_info()["kind"] == "slurm"  # type: ignore[index]

        monkeypatch.delenv("SLURM_JOB_ID")
        assert get_scheduler_info()["kind"] == "pbs"  # type: ignore[index]

        monkeypatch.delenv("PBS_JOBID")
        assert get_scheduler_info()["kind"] == "lsf"  # type: ignore[index]

        monkeypatch.delenv("LSB_JOBID")
        assert get_scheduler_info()["kind"] == "sge"  # type: ignore[index]

    def test_scheduler_status_grouping_drilldown_and_wording(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
    ) -> None:
        runs_dir = tmp_path / "runs"

        # Two PBS array tasks, two LSF array tasks, and two SGE array tasks.
        specs = [
            ("pbs00010", 1700001010.0, {"kind": "pbs", "job_id": "12345[10].pbs", "array_job_id": "12345", "array_task_id": "10", "job_name": "pbs-arr", "capture_state": {"status": "complete"}}),
            ("pbs00002", 1700001000.0, {"kind": "pbs", "job_id": "12345[2].pbs", "array_job_id": "12345", "array_task_id": "2", "job_name": "pbs-arr", "capture_state": {"status": "complete"}}),
            ("lsf00005", 1700002010.0, {"kind": "lsf", "job_id": "77001", "array_job_id": "77001", "array_task_id": "5", "job_name": "lsf-arr", "capture_state": {"status": "complete"}}),
            ("lsf00001", 1700002000.0, {"kind": "lsf", "job_id": "77001", "array_job_id": "77001", "array_task_id": "1", "job_name": "lsf-arr", "capture_state": {"status": "complete"}}),
            ("sge00008", 1700003010.0, {"kind": "sge", "job_id": "88010", "array_job_id": "88010", "array_task_id": "8", "job_name": "sge-arr", "capture_state": {"status": "complete"}}),
            ("sge00003", 1700003000.0, {"kind": "sge", "job_id": "88010", "array_job_id": "88010", "array_task_id": "3", "job_name": "sge-arr", "capture_state": {"status": "complete"}}),
        ]
        for rid, ts, sched in specs:
            m = _minimal_valid_manifest(rid, ts, scheduler=sched)
            _validate_schema(m)
            _write_run_manifest(runs_dir, rid, ts, m)

        monkeypatch.setenv("NO_COLOR", "1")
        monkeypatch.setenv("PUBRUN_ICONS", "never")

        # Grouped status shows 3 rollup rows (one per array) and uses "scheduler array" wording.
        cli_main(["pubrun", "status", "--dir", str(runs_dir)])
        out = capsys.readouterr().out
        assert "12345" in out and "77001" in out and "88010" in out
        assert "in a scheduler array." in out
        assert "in a Slurm array" not in out
        arr_rows = [line for line in out.splitlines() if line.lstrip().startswith("arr ")]
        assert len(arr_rows) == 3

        # JSON grouping reports 3 array groups with 2 tasks each.
        cli_main(["pubrun", "status", "--dir", str(runs_dir), "--json"])
        j_grouped = json.loads(capsys.readouterr().out)
        groups_by_id = {g["array_job_id"]: g for g in j_grouped["array_groups"]}
        assert set(groups_by_id.keys()) == {"12345", "77001", "88010"}
        assert groups_by_id["12345"]["kind"] == "pbs" and groups_by_id["12345"]["task_count"] == 2
        assert groups_by_id["77001"]["kind"] == "lsf" and groups_by_id["77001"]["task_count"] == 2
        assert groups_by_id["88010"]["kind"] == "sge" and groups_by_id["88010"]["task_count"] == 2

        # Drill-down with --job lists tasks sorted numerically for each scheduler.
        for arr_id, first_rid, second_rid in (
            ("12345", "pbs00002", "pbs00010"),
            ("77001", "lsf00001", "lsf00005"),
            ("88010", "sge00003", "sge00008"),
        ):
            cli_main(["pubrun", "status", "--dir", str(runs_dir), "--job", arr_id])
            drill = capsys.readouterr().out
            assert "TASK" in drill
            assert drill.index(first_rid) < drill.index(second_rid)

        # CLI help for `pubrun status --help` uses "scheduler array" for --job and --group.
        help_res = _run_pubrun("status", "--help", cwd=tmp_path)
        assert help_res.returncode == 0
        collapsed_help = " ".join(help_res.stdout.split())
        assert "scheduler array_job_id" in collapsed_help
        assert "Force scheduler array and group_id" in collapsed_help

    def test_scheduler_isolation_sentinel(self) -> None:
        """Sentinel executed both normally and under ambient PBS/LSF/SGE env vars in a child pytest."""
        for key in ("PBS_JOBID", "PBS_QUEUE", "LSB_JOBID", "LSB_JOBINDEX", "SGE_ROOT", "SGE_TASK_ID", "JOB_ID", "JOB_NAME", "QUEUE"):
            assert key not in os.environ, f"conftest _isolate_user_config failed to strip {key}"
        assert get_scheduler_info() is None

    def test_scheduler_conftest_strips_and_restores_ambient_pbs_lsf_sge_vars(self) -> None:
        """Verify tests/conftest.py::_isolate_user_config strips ambient PBS/LSF/SGE vars and restores them on teardown."""
        ambient = {
            "PBS_JOBID": "12345[1].pbs-server",
            "PBS_QUEUE": "batch",
            "LSB_JOBID": "77001",
            "LSB_JOBINDEX": "2",
            "SGE_ROOT": "/opt/sge",
            "SGE_TASK_ID": "3",
            "JOB_ID": "88010",
            "JOB_NAME": "ambient-job",
            "QUEUE": "all.q",
        }
        driver_code = (
            "import json, os, sys, pytest\n"
            "rc = pytest.main(['-q', '-o', 'addopts=', sys.argv[1], '-k', 'test_scheduler_isolation_sentinel'])\n"
            "keys = ['PBS_JOBID', 'PBS_QUEUE', 'LSB_JOBID', 'LSB_JOBINDEX', 'SGE_ROOT', 'SGE_TASK_ID', 'JOB_ID', 'JOB_NAME', 'QUEUE']\n"
            "print('RESTORED_JSON=' + json.dumps({k: os.environ.get(k) for k in keys}))\n"
            "sys.exit(rc)\n"
        )
        child_env = _clean_env(ambient)
        res = subprocess.run(
            [PYTHON, "-c", driver_code, str(Path(__file__))],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(REPO_ROOT),
            env=child_env,
            timeout=60,
        )
        assert res.returncode == 0, f"STDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
        marker = "RESTORED_JSON="
        restored_line = next(
            (line for line in res.stdout.splitlines() if line.startswith(marker)),
            None,
        )
        assert restored_line is not None, f"missing restored marker in output:\n{res.stdout}"
        restored = json.loads(restored_line[len(marker):])
        assert restored == ambient
