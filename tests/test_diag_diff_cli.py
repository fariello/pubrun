"""End-to-end subprocess CLI tests for crash diagnostics, --last-failed, show banner, and diff extensions."""

from __future__ import annotations

import json
import os
import socket
import stat
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / "src"

TEN_INSPECT_KEYS = {
    "schema_version",
    "mode",
    "summary",
    "next_action",
    "next_actions",
    "disclaimer",
    "categories",
    "findings",
    "parent_metadata",
    "preflight",
}


def _run_cli(
    *args: str,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
) -> subprocess.CompletedProcess[str]:
    run_env = os.environ.copy()
    existing_pp = run_env.get("PYTHONPATH", "")
    run_env["PYTHONPATH"] = (
        f"{SRC_DIR}{os.pathsep}{existing_pp}" if existing_pp else str(SRC_DIR)
    )
    # Prevent accidental host-mode auto-start or parent env leakage.
    run_env.pop("PUBRUN_OUTPUT_DIR", None)
    run_env.pop("FORCE_COLOR", None)
    run_env.setdefault("NO_COLOR", "1")
    if env:
        run_env.update(env)
    return subprocess.run(
        [sys.executable, "-m", "pubrun", *args],
        cwd=str(cwd) if cwd is not None else None,
        env=run_env,
        capture_output=True,
        text=True,
        timeout=30,
    )


def _get_dead_pid() -> int:
    """Spawn a trivial child process and wait for it so its PID is guaranteed dead."""
    proc = subprocess.Popen([sys.executable, "-c", "pass"])
    proc.wait(timeout=10)
    return proc.pid


def _make_manifest(
    *,
    run_id: str,
    script_name: str = "train.py",
    outcome: str = "failed",
    exit_code: Optional[int] = 1,
    exit_exception: Optional[str] = None,
    signals_received: Optional[List[Dict[str, Any]]] = None,
    started_at: Optional[float] = None,
    elapsed: float = 12.0,
    hostname: Optional[str] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    start = started_at if started_at is not None else (time.time() - elapsed)
    host = hostname or socket.gethostname()
    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {"run_id": run_id},
        "status": {"outcome": outcome},
        "invocation": {
            "argv": [script_name, "--epochs", "5"],
            "script": {"basename": script_name},
            "cwd": "/work/project",
        },
        "timing": {
            "started_at_utc": start,
            "ended_at_utc": start + elapsed,
            "elapsed_seconds": elapsed,
        },
        "signals": {
            "exit_code": exit_code,
            "exit_exception": exit_exception,
            "signals_received": signals_received or [],
        },
        "python": {
            "version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
            "implementation": "CPython",
            "executable": sys.executable,
        },
        "host": {
            "hostname": host,
            "os_name": "Linux",
            "os_version": "6.8",
        },
        "hardware": {"cpu": {"logical_cores": 8}, "ram_total_bytes": 16 * 1024**3},
        "capture_state": {"manifest": {"status": "complete"}},
    }
    if extra:
        manifest.update(extra)
    return manifest


def _write_run_dir(
    base_dir: Path,
    name: str,
    manifest: Optional[Dict[str, Any]] = None,
    *,
    lock_data: Optional[Dict[str, Any]] = None,
    raw_lock_text: Optional[str] = None,
    stderr_text: Optional[str] = None,
    stdout_text: Optional[str] = None,
    events: Optional[List[Dict[str, Any]]] = None,
) -> Path:
    run_dir = base_dir / name
    run_dir.mkdir(parents=True, exist_ok=True)
    if manifest is not None:
        (run_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    if lock_data is not None:
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock_data), encoding="utf-8")
    elif raw_lock_text is not None:
        (run_dir / ".pubrun.lock").write_text(raw_lock_text, encoding="utf-8")
    if stderr_text is not None:
        (run_dir / "stderr.log").write_text(stderr_text, encoding="utf-8")
    if stdout_text is not None:
        (run_dir / "stdout.log").write_text(stdout_text, encoding="utf-8")
    if events is not None:
        (run_dir / "events.jsonl").write_text(
            "\n".join(json.dumps(ev) for ev in events) + "\n",
            encoding="utf-8",
        )
    return run_dir


def _git_cmd(repo: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", *args],
        cwd=str(repo),
        capture_output=True,
        text=True,
        check=True,
        timeout=15,
    )
    return res.stdout.strip()


class TestNoDuplicateDiagnoseVerb:
    """Confirm crash diagnostics live inside inspect/show with no duplicate diagnose verb."""

    def test_diagnose_subcommand_is_rejected_and_omitted_from_help(self, tmp_path: Path) -> None:
        res_diag = _run_cli("diagnose", cwd=tmp_path)
        assert res_diag.returncode == 2
        assert "diagnose" in res_diag.stderr.lower()

        res_help = _run_cli("--help", cwd=tmp_path)
        assert res_help.returncode == 0
        # Ensure no subcommand named 'diagnose' appears in top-level help.
        for line in res_help.stdout.splitlines():
            stripped = line.strip()
            assert not stripped.startswith("diagnose "), f"Unexpected diagnose command in help: {line}"


class TestInspectCrashDiagnosticsAndLastFailed:
    """End-to-end CLI tests for pubrun inspect crash root-cause diagnostics and --last-failed."""

    @pytest.mark.parametrize(
        ("case_name", "expected_rule", "manifest_kwargs", "stderr_text"),
        [
            (
                "gpu-oom",
                "gpu_oom",
                {
                    "outcome": "failed",
                    "exit_code": 1,
                    "exit_exception": "RuntimeError: CUDA out of memory. Tried to allocate 4.00 GiB",
                    "extra": {"hardware": {"gpus": [{"name": "NVIDIA A100", "memory_total_mb": 40960}]}},
                },
                "torch.cuda.OutOfMemoryError: CUDA out of memory. Tried to allocate 4.00 GiB\n",
            ),
            (
                "host-oom",
                "host_oom",
                {
                    "outcome": "crashed",
                    "exit_code": 137,
                    "signals_received": [{"signal": 9, "signal_name": "SIGKILL", "timestamp_utc": 100.0}],
                },
                "slurmstepd: error: Detected 1 oom_kill event in StepId=12345.0\n",
            ),
            (
                "enospc",
                "disk_space_or_quota",
                {
                    "outcome": "failed",
                    "exit_code": 1,
                    "exit_exception": "OSError: [Errno 28] No space left on device",
                    "extra": {
                        "filesystem": {
                            "run_dir": {"mount_point": "/scratch", "fstype": "xfs", "is_network": False}
                        }
                    },
                },
                "OSError: [Errno 28] No space left on device: '/scratch/ckpt.pt'\n",
            ),
            (
                "timeout",
                "timeout",
                {
                    "outcome": "interrupted",
                    "exit_code": 143,
                    "signals_received": [{"signal": 15, "signal_name": "SIGTERM", "timestamp_utc": 200.0}],
                    "extra": {"scheduler": {"kind": "slurm", "job_id": "99881"}},
                },
                "slurmstepd: error: *** JOB 99881 ON node01 CANCELLED AT 2026-11-28 DUE TO TIME LIMIT ***\n",
            ),
            (
                "signal-abort",
                "signal_abort",
                {
                    "outcome": "crashed",
                    "exit_code": 139,
                    "signals_received": [{"signal": 11, "signal_name": "SIGSEGV", "timestamp_utc": 300.0}],
                },
                "Fatal Python error: Segmentation fault\n",
            ),
            (
                "network-iowait",
                "network_iowait",
                {
                    "outcome": "failed",
                    "exit_code": 1,
                    "extra": {
                        "filesystem": {
                            "run_dir": {"mount_point": "/mnt/nfs", "fstype": "nfs4", "is_network": True}
                        },
                        "resources": {"system_iowait_pct": {"max": 34.0, "last": 28.0}},
                    },
                },
                "OSError: [Errno 116] Stale file handle: '/mnt/nfs/dataset.bin'\n",
            ),
        ],
    )
    def test_inspect_all_six_crash_rules_terse_verbose_and_json(
        self,
        tmp_path: Path,
        case_name: str,
        expected_rule: str,
        manifest_kwargs: Dict[str, Any],
        stderr_text: str,
    ) -> None:
        runs_dir = tmp_path / "runs"
        manifest = _make_manifest(run_id=f"rule-{case_name}", **manifest_kwargs)
        run_dir = _write_run_dir(
            runs_dir,
            f"pubrun-{case_name}",
            manifest,
            stderr_text=stderr_text,
        )

        # Terse mode
        res_terse = _run_cli("inspect", str(run_dir), cwd=tmp_path)
        assert res_terse.returncode == 0, res_terse.stderr
        assert "[CRASH ]" in res_terse.stdout
        assert expected_rule in res_terse.stdout
        assert "re-run with -v" in res_terse.stdout

        # Verbose / --show-suggestions mode
        res_verb = _run_cli("inspect", str(run_dir), "-v", cwd=tmp_path)
        assert res_verb.returncode == 0, res_verb.stderr
        assert "[CRASH ]" in res_verb.stdout
        assert expected_rule in res_verb.stdout
        assert "Evidence:" in res_verb.stdout
        assert "Suggestions:" in res_verb.stdout

        # JSON mode: strict RFC 8259 JSON with all 10 existing keys + crash_diagnosis
        res_json = _run_cli("inspect", str(run_dir), "--json", cwd=tmp_path)
        assert res_json.returncode == 0, res_json.stderr
        payload = json.loads(res_json.stdout)
        # Re-serialize with allow_nan=False to guarantee strict RFC 8259 JSON
        json.dumps(payload, allow_nan=False)
        assert TEN_INSPECT_KEYS.issubset(set(payload.keys()))
        assert "crash_diagnosis" in payload
        diag = payload["crash_diagnosis"]
        assert diag["applicable"] is True
        assert diag["status"] == "diagnosed"
        assert isinstance(diag["candidates"], list) and len(diag["candidates"]) >= 1
        assert diag["candidates"][0]["rule_id"] == expected_rule
        assert diag["top_cause"]["rule_id"] == expected_rule

    def test_inspect_healthy_completed_run_unchanged(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        manifest = _make_manifest(
            run_id="healthy01",
            outcome="completed",
            exit_code=0,
            exit_exception=None,
        )
        run_dir = _write_run_dir(runs_dir, "pubrun-healthy01", manifest)

        res_text = _run_cli("inspect", str(run_dir), cwd=tmp_path)
        assert res_text.returncode == 0, res_text.stderr
        assert "[CRASH ]" not in res_text.stdout
        assert "Crash Root-Cause Diagnosis" not in res_text.stdout
        assert "pubrun inspect:" in res_text.stdout

        res_json = _run_cli("inspect", str(run_dir), "--json", cwd=tmp_path)
        assert res_json.returncode == 0, res_json.stderr
        payload = json.loads(res_json.stdout)
        assert TEN_INSPECT_KEYS.issubset(set(payload.keys()))
        assert payload["crash_diagnosis"]["applicable"] is False
        assert payload["crash_diagnosis"]["candidates"] == []

    def test_inspect_last_failed_skips_newer_completed_finalized_and_lock_only(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        now = time.time()

        # Older failed finalized run
        m_fail = _make_manifest(
            run_id="failold1",
            script_name="train.py",
            outcome="failed",
            exit_code=1,
            exit_exception="RuntimeError: CUDA out of memory",
            started_at=now - 300.0,
        )
        _write_run_dir(
            runs_dir,
            "pubrun-failold1",
            m_fail,
            stderr_text="RuntimeError: CUDA out of memory. Tried to allocate 2.00 GiB\n",
        )

        # Newer completed run (must be skipped by --last-failed)
        m_ok = _make_manifest(
            run_id="oknew001",
            script_name="train.py",
            outcome="completed",
            exit_code=0,
            started_at=now - 10.0,
        )
        _write_run_dir(runs_dir, "pubrun-oknew001", m_ok)

        res_fin = _run_cli("inspect", "--last-failed", "--dir", str(runs_dir), "--json", cwd=tmp_path)
        assert res_fin.returncode == 0, res_fin.stderr
        # stdout must be pure JSON; auto-detect info belongs on stderr.
        data_fin = json.loads(res_fin.stdout)
        assert data_fin["crash_diagnosis"]["applicable"] is True
        assert data_fin["crash_diagnosis"]["top_cause"]["rule_id"] == "gpu_oom"
        assert "failold1" in res_fin.stderr

        # Now add a newer lock-only dead-PID crashed run (between failold1 and oknew001).
        dead_pid = _get_dead_pid()
        lock_run = _write_run_dir(
            runs_dir,
            "pubrun-lockcrash2",
            manifest=None,
            lock_data={
                "run_id": "lockcrash2",
                "script": "eval.py",
                "pid": dead_pid,
                "hostname": socket.gethostname(),
                "started_at_utc": now - 60.0,
            },
            stderr_text="OSError: [Errno 28] No space left on device\n",
            events=[
                {"type": "phase_start", "name": "checkpoint", "timestamp_utc": now - 59.0},
            ],
        )

        res_lock_json = _run_cli(
            "inspect", "--last-failed", "--dir", str(runs_dir), "--json", cwd=tmp_path
        )
        assert res_lock_json.returncode == 0, res_lock_json.stderr
        data_lock = json.loads(res_lock_json.stdout)
        json.dumps(data_lock, allow_nan=False)
        assert TEN_INSPECT_KEYS.issubset(set(data_lock.keys()))
        assert data_lock["crash_diagnosis"]["applicable"] is True
        assert data_lock["crash_diagnosis"]["top_cause"]["rule_id"] == "disk_space_or_quota"
        assert data_lock["crash_diagnosis"]["active_phase"] == "checkpoint"
        assert any(
            f.get("code") == "run_not_finalized"
            and f.get("severity") == "warn"
            and f.get("impact") == "material"
            for f in data_lock["findings"]
        )
        assert "lockcrash2" in res_lock_json.stderr

        # --strict and --fail-on mismatch must exit 1 on lock-only crashes
        res_strict = _run_cli("inspect", str(lock_run), "--strict", cwd=tmp_path)
        assert res_strict.returncode == 1
        assert "[CRASH ]" in res_strict.stdout

        res_mismatch = _run_cli("inspect", str(lock_run), "--fail-on", "mismatch", cwd=tmp_path)
        assert res_mismatch.returncode == 1

        # -f filter narrows --last-failed to train.py (skipping eval.py lockcrash2)
        res_filtered = _run_cli(
            "inspect", "--last-failed", "-f", "train.py", "--dir", str(runs_dir), "--json", cwd=tmp_path
        )
        assert res_filtered.returncode == 0, res_filtered.stderr
        data_filtered = json.loads(res_filtered.stdout)
        assert data_filtered["crash_diagnosis"]["top_cause"]["rule_id"] == "gpu_oom"

    def test_inspect_last_failed_error_paths_and_flag_conflicts(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        m_ok = _make_manifest(run_id="onlyok01", outcome="completed", exit_code=0)
        run_dir = _write_run_dir(runs_dir, "pubrun-onlyok01", m_ok)

        # Zero failed runs match -> exit 1
        res_none = _run_cli("inspect", "--last-failed", "--dir", str(runs_dir), cwd=tmp_path)
        assert res_none.returncode == 1
        assert "no failed or crashed runs" in res_none.stderr.lower()

        # Non-existent --dir -> exit 1
        res_nodir = _run_cli(
            "inspect", "--last-failed", "--dir", str(tmp_path / "does-not-exist"), cwd=tmp_path
        )
        assert res_nodir.returncode == 1

        # Conflicts: positional RUN, -s/--status, -S/--not-status -> exit 2
        res_pos = _run_cli("inspect", str(run_dir), "--last-failed", cwd=tmp_path)
        assert res_pos.returncode == 2
        assert "--last-failed" in res_pos.stderr

        res_s = _run_cli(
            "inspect", "--last-failed", "-s", "failed", "--dir", str(runs_dir), cwd=tmp_path
        )
        assert res_s.returncode == 2
        assert "--last-failed" in res_s.stderr

        res_ns = _run_cli(
            "inspect", "--last-failed", "-S", "completed", "--dir", str(runs_dir), cwd=tmp_path
        )
        assert res_ns.returncode == 2
        assert "--last-failed" in res_ns.stderr

    def test_inspect_live_lock_only_running_run_exits_one_without_crash_diagnosis(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        sleep_script = tmp_path / "sleep_worker.py"
        sleep_script.write_text("import time\ntime.sleep(60)\n", encoding="utf-8")
        sleeper = subprocess.Popen([sys.executable, str(sleep_script)])
        try:
            live_dir = _write_run_dir(
                runs_dir,
                "pubrun-liverun1",
                manifest=None,
                lock_data={
                    "run_id": "liverun1",
                    "script": str(sleep_script),
                    "pid": sleeper.pid,
                    "hostname": socket.gethostname(),
                    "started_at_utc": time.time(),
                },
            )
            res = _run_cli("inspect", str(live_dir), cwd=tmp_path)
            assert res.returncode == 1
            assert "still running" in res.stderr.lower()
            assert "[CRASH ]" not in res.stdout
            assert "[CRASH ]" not in res.stderr

            # --last-failed must NOT select the live running run
            res_lf = _run_cli("inspect", "--last-failed", "--dir", str(runs_dir), cwd=tmp_path)
            assert res_lf.returncode == 1
            assert "no failed or crashed runs" in res_lf.stderr.lower()
        finally:
            sleeper.terminate()
            sleeper.wait(timeout=10)


class TestShowCompactCrashBanner:
    """End-to-end CLI tests for pubrun show compact crash banner on finalized and lock-only runs."""

    def test_show_finalized_failed_vs_completed_and_section_extracts(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        m_fail = _make_manifest(
            run_id="showfail1",
            outcome="failed",
            exit_code=1,
            exit_exception="RuntimeError: CUDA out of memory",
            extra={
                "environment": {"variables": [{"name": "DEMO_VAR", "value": "1"}]},
                "packages": {"packages": [{"name": "pytest", "version": "8.0.0"}]},
            },
        )
        fail_dir = _write_run_dir(
            runs_dir,
            "pubrun-showfail1",
            m_fail,
            stderr_text="RuntimeError: CUDA out of memory. Tried to allocate 1.00 GiB\n",
            stdout_text="training step 1\n",
        )

        # Full report (NO_COLOR): [CRASH ] banner before --- Basic Information ---
        res_plain = _run_cli("show", str(fail_dir), cwd=tmp_path, env={"NO_COLOR": "1"})
        assert res_plain.returncode == 0, res_plain.stderr
        assert "[CRASH ]" in res_plain.stdout
        assert "\x1b[" not in res_plain.stdout
        assert res_plain.stdout.index("[CRASH ]") < res_plain.stdout.index("--- Basic Information ---")

        # Forced color: no ANSI DIM (\x1b[2m)
        res_color = _run_cli(
            "show", str(fail_dir), cwd=tmp_path, env={"NO_COLOR": "", "FORCE_COLOR": "1"}
        )
        assert res_color.returncode == 0, res_color.stderr
        assert "[CRASH ]" in res_color.stdout
        assert "\x1b[2m" not in res_color.stdout

        # Section extracts (logs, env, packages) must emit zero crash banner lines
        for sec in ("logs", "env", "packages"):
            res_sec = _run_cli("show", str(fail_dir), sec, cwd=tmp_path)
            assert res_sec.returncode == 0, res_sec.stderr
            assert "[CRASH ]" not in res_sec.stdout
            assert "[CRASH ]" not in res_sec.stderr

        # Completed run emits zero crash banner lines
        m_ok = _make_manifest(run_id="showok01", outcome="completed", exit_code=0)
        ok_dir = _write_run_dir(runs_dir, "pubrun-showok01", m_ok)
        res_ok = _run_cli("show", str(ok_dir), cwd=tmp_path)
        assert res_ok.returncode == 0, res_ok.stderr
        assert "[CRASH ]" not in res_ok.stdout

    def test_show_lock_only_crashed_run_banner_and_section_suppression(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        dead_pid = _get_dead_pid()
        now = time.time()

        # Use a distinct lock-only run for full show (since show may auto-closeout after printing).
        lock_full = _write_run_dir(
            runs_dir,
            "pubrun-lockshow1",
            manifest=None,
            lock_data={
                "run_id": "lockshow1",
                "script": "worker.py",
                "pid": dead_pid,
                "hostname": socket.gethostname(),
                "started_at_utc": now - 30.0,
            },
            stderr_text="OSError: [Errno 28] No space left on device: '/tmp/out.bin'\n",
        )
        res_full = _run_cli("show", str(lock_full), cwd=tmp_path)
        assert res_full.returncode == 1
        assert "Status: CRASHED" in res_full.stderr
        assert "[CRASH ]" in res_full.stderr
        assert "Last 10 lines of stderr.log:" in res_full.stderr
        assert res_full.stderr.index("Status: CRASHED") < res_full.stderr.index("[CRASH ]")
        assert res_full.stderr.index("[CRASH ]") < res_full.stderr.index("Last 10 lines of stderr.log:")

        # Section extracts env and packages on lock-only crash must NOT emit [CRASH ] banner
        for idx, sec in enumerate(("env", "packages"), start=2):
            lock_sec = _write_run_dir(
                runs_dir,
                f"pubrun-lockshow{idx}",
                manifest=None,
                lock_data={
                    "run_id": f"lockshow{idx}",
                    "script": "worker.py",
                    "pid": dead_pid,
                    "hostname": socket.gethostname(),
                    "started_at_utc": now - 30.0,
                },
                stderr_text="OSError: [Errno 28] No space left on device\n",
            )
            res_sec = _run_cli("show", str(lock_sec), sec, cwd=tmp_path)
            assert res_sec.returncode == 1
            assert "[CRASH ]" not in res_sec.stdout
            assert "[CRASH ]" not in res_sec.stderr

        # Corrupt-lock run (run_info is None) still prints compact [CRASH ] banner on full show
        corrupt_lock = _write_run_dir(
            runs_dir,
            "pubrun-lockcorrupt1",
            manifest=None,
            raw_lock_text="{corrupt lock json",
            stderr_text="RuntimeError: CUDA out of memory. Tried to allocate 2.00 GiB\n",
        )
        res_corrupt = _run_cli("show", str(corrupt_lock), cwd=tmp_path)
        assert res_corrupt.returncode == 1
        assert "[CRASH ]" in res_corrupt.stderr
        assert "GPU" in res_corrupt.stderr or "CUDA" in res_corrupt.stderr


class TestDiffRegressionExtensionsAndGitDiff:
    """End-to-end CLI tests for pubrun diff regression extensions and --git-diff."""

    def _create_diff_fixture(self, tmp_path: Path) -> tuple[Path, Path, Path]:
        repo = tmp_path / "repo"
        repo.mkdir()
        _git_cmd(repo, "init")
        _git_cmd(repo, "config", "user.email", "test@example.com")
        _git_cmd(repo, "config", "user.name", "Test Author")

        script = repo / "model.py"
        script.write_text("LR = 0.01\nprint('v1')\n", encoding="utf-8")
        _git_cmd(repo, "add", "model.py")
        _git_cmd(repo, "commit", "-m", "initial commit")
        sha_a = _git_cmd(repo, "rev-parse", "HEAD")

        script.write_text("LR = 0.001\nprint('v2')\n", encoding="utf-8")
        _git_cmd(repo, "add", "model.py")
        _git_cmd(repo, "commit", "-m", "tune lr")
        sha_b = _git_cmd(repo, "rev-parse", "HEAD")

        runs_dir = tmp_path / "runs"
        now = time.time()

        manifest_a = _make_manifest(
            run_id="diffa001",
            outcome="completed",
            exit_code=0,
            started_at=now - 200.0,
            extra={
                "git": {"commit": sha_a, "dirty": False, "repo_root": str(repo)},
                "data_files": {
                    "inputs": [
                        {
                            "path": "/data/train.csv",
                            "size_bytes": 1000,
                            "sha256": "1111111111111111111111111111111111111111111111111111111111111111",
                            "hash_status": "completed",
                            "mtime_ns": 100,
                        },
                        {
                            "path": "/data/meta.csv",
                            "size_bytes": 500,
                            "sha256": "2222222222222222222222222222222222222222222222222222222222222222",
                            "hash_status": "completed",
                            "mtime_ns": 100,
                        },
                    ],
                    "outputs": [],
                    "mixed": [],
                },
                "resources": {
                    "load_average": {"1m": 1.2, "5m": 1.0, "15m": 0.9},
                    "system_memory": {"total_bytes": 64 * 1024**3, "available_bytes": 48 * 1024**3},
                    "system_iowait_pct": {"max": 3.0, "last": 2.0},
                },
                "filesystem": {
                    "run_dir": {"mount_point": "/local", "fstype": "ext4", "is_network": False}
                },
            },
        )
        manifest_b = _make_manifest(
            run_id="diffb002",
            outcome="completed",
            exit_code=0,
            started_at=now - 100.0,
            extra={
                "git": {"commit": sha_b, "dirty": False, "repo_root": str(repo)},
                "data_files": {
                    # Reordered + modified digest for train.csv + metadata-only change for meta.csv
                    "inputs": [
                        {
                            "path": "/data/meta.csv",
                            "size_bytes": 500,
                            "sha256": "2222222222222222222222222222222222222222222222222222222222222222",
                            "hash_status": "completed",
                            "mtime_ns": 999,
                        },
                        {
                            "path": "/data/train.csv",
                            "size_bytes": 1200,
                            "sha256": "3333333333333333333333333333333333333333333333333333333333333333",
                            "hash_status": "completed",
                            "mtime_ns": 200,
                        },
                    ],
                    "outputs": [],
                    "mixed": [],
                },
                "resources": {
                    "load_average": {"1m": 12.5, "5m": 10.0, "15m": 8.0},
                    "system_memory": {"total_bytes": 64 * 1024**3, "available_bytes": 16 * 1024**3},
                    "system_iowait_pct": {"max": 28.0, "last": 22.0},
                },
                "filesystem": {
                    "run_dir": {"mount_point": "/mnt/nfs", "fstype": "nfs4", "is_network": True}
                },
            },
        )

        run_a = _write_run_dir(
            runs_dir,
            "pubrun-diffa001",
            manifest_a,
            events=[
                {"type": "phase_start", "name": "load_data", "timestamp_utc": 10.0},
                {"type": "phase_end", "name": "load_data", "timestamp_utc": 14.0, "payload": {"elapsed_seconds": 4.0}},
                {"type": "phase_start", "name": "train", "timestamp_utc": 14.0},
                {"type": "phase_end", "name": "train", "timestamp_utc": 24.0, "payload": {"elapsed_seconds": 10.0}},
            ],
        )
        run_b = _write_run_dir(
            runs_dir,
            "pubrun-diffb002",
            manifest_b,
            events=[
                {"type": "phase_start", "name": "load_data", "timestamp_utc": 10.0},
                {"type": "phase_end", "name": "load_data", "timestamp_utc": 16.0, "payload": {"elapsed_seconds": 6.0}},
                {"type": "phase_start", "name": "train", "timestamp_utc": 16.0},
                {"type": "phase_end", "name": "train", "timestamp_utc": 36.0, "payload": {"elapsed_seconds": 20.0}},
            ],
        )
        return repo, run_a, run_b

    def test_diff_inline_table_git_diff_and_json_extensions(self, tmp_path: Path) -> None:
        repo, run_a, run_b = self._create_diff_fixture(tmp_path)

        # Inline default diff (without --git-diff)
        res_inline = _run_cli("diff", str(run_a), str(run_b), cwd=repo)
        assert res_inline.returncode == 0, res_inline.stderr
        assert "--- Phase Timing Deltas ---" in res_inline.stdout
        assert "train" in res_inline.stdout
        assert "--- Data Files Deltas ---" in res_inline.stdout
        assert "/data/train.csv" in res_inline.stdout
        assert "/data/meta.csv" in res_inline.stdout
        assert "--- Contention & Resource Deltas ---" in res_inline.stdout
        assert "node-wide, indicative only" in res_inline.stdout
        assert "nfs4" in res_inline.stdout
        assert "--- Git Code Diff ---" not in res_inline.stdout

        # Table view
        res_table = _run_cli("diff", str(run_a), str(run_b), "--table", cwd=repo)
        assert res_table.returncode == 0, res_table.stderr
        assert "--- Phase Timing Deltas ---" in res_table.stdout
        assert "--- Data Files Deltas ---" in res_table.stdout
        assert "--- Contention & Resource Deltas ---" in res_table.stdout

        # --git-diff inline
        res_git = _run_cli("diff", str(run_a), str(run_b), "--git-diff", cwd=repo)
        assert res_git.returncode == 0, res_git.stderr
        assert "--- Git Code Diff ---" in res_git.stdout
        assert "model.py" in res_git.stdout
        assert "LR = 0.001" in res_git.stdout

        # --git-diff --json
        res_json = _run_cli("diff", str(run_a), str(run_b), "--git-diff", "--json", cwd=repo)
        assert res_json.returncode == 0, res_json.stderr
        payload = json.loads(res_json.stdout)
        json.dumps(payload, allow_nan=False)
        for key in ("run_a", "run_b", "depth", "diff", "extensions"):
            assert key in payload
        ext = payload["extensions"]
        assert ext["phase_timing"]["has_changes"] is True
        assert ext["data_files"]["has_changes"] is True
        assert any(c["path"] == "/data/train.csv" for c in ext["data_files"]["content_changed"])
        assert any(c["path"] == "/data/meta.csv" for c in ext["data_files"]["metadata_only_changed"])
        assert ext["contention"]["has_changes"] is True
        assert ext["git_diff"]["status"] == "ok"
        assert ext["git_diff"]["files_changed"] == 1
        assert "LR = 0.001" in ext["git_diff"]["patch"]

    def test_diff_git_diff_with_export_exits_two(self, tmp_path: Path) -> None:
        repo, run_a, run_b = self._create_diff_fixture(tmp_path)
        res = _run_cli("diff", str(run_a), str(run_b), "--git-diff", "--export", cwd=repo)
        assert res.returncode == 2
        assert "--git-diff" in res.stderr

    def test_diff_without_git_diff_omits_git_diff_and_never_spawns_git(
        self, tmp_path: Path
    ) -> None:
        repo, run_a, run_b = self._create_diff_fixture(tmp_path)

        # Shadow git on PATH with a failing stub that records every invocation's argv.
        stub_dir = tmp_path / "stub-bin"
        stub_dir.mkdir()
        git_log = tmp_path / "git_calls.log"
        if sys.platform == "win32":
            stub_py = (
                "import sys\n"
                f"with open({str(git_log)!r}, 'a', encoding='utf-8') as fh:\n"
                "    fh.write(' '.join(sys.argv[1:]) + '\\n')\n"
                "sys.stderr.write('GIT_STUB_CALLED\\n')\n"
                "sys.exit(99)\n"
            )
            src_dir = stub_dir / "_src"
            src_dir.mkdir(parents=True, exist_ok=True)
            (src_dir / "git.py").write_text(f"#!python\n{stub_py}", encoding="utf-8")
            try:
                from distlib.scripts import ScriptMaker
            except ImportError:
                from pip._vendor.distlib.scripts import ScriptMaker  # type: ignore[no-redef]
            maker = ScriptMaker(str(src_dir), str(stub_dir))
            maker.executable = sys.executable
            maker.variants = {""}
            maker.clobber = True
            maker.make("git.py")
        else:
            git_stub = stub_dir / "git"
            git_stub.write_text(
                f"#!/bin/sh\nprintf '%s\\n' \"$*\" >> {git_log}\necho GIT_STUB_CALLED >&2\nexit 99\n",
                encoding="utf-8",
            )
            git_stub.chmod(git_stub.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

        shadow_path = f"{stub_dir}{os.pathsep}{os.environ.get('PATH', '')}"
        res_json = _run_cli(
            "diff",
            str(run_a),
            str(run_b),
            "--json",
            cwd=repo,
            env={"PATH": shadow_path},
        )
        assert res_json.returncode == 0, res_json.stderr
        payload = json.loads(res_json.stdout)
        assert "extensions" in payload
        assert "git_diff" not in payload["extensions"]

        res_text = _run_cli(
            "diff",
            str(run_a),
            str(run_b),
            cwd=repo,
            env={"PATH": shadow_path},
        )
        assert res_text.returncode == 0, res_text.stderr
        assert "--- Git Code Diff ---" not in res_text.stdout

        # Note: running from a source checkout may probe pubrun.__commit__ via
        # `git -C <workspace> rev-parse --show-toplevel HEAD` at argparse setup,
        # so verify that zero git calls targeted the diff repo or ran diff/cat-file.
        logged_calls = (
            [ln for ln in git_log.read_text(encoding="utf-8").splitlines() if ln.strip()]
            if git_log.exists()
            else []
        )
        for call in logged_calls:
            assert str(repo) not in call, f"diff unexpectedly invoked git against target repo: {call}"
            assert " diff " not in f" {call} ", f"diff unexpectedly ran git diff: {call}"
            assert "cat-file" not in call, f"diff unexpectedly ran git cat-file: {call}"

        # Contrast: passing --git-diff with the same failing stub DOES invoke git against repo.
        git_log.unlink(missing_ok=True)
        res_with_git = _run_cli(
            "diff",
            str(run_a),
            str(run_b),
            "--git-diff",
            "--json",
            cwd=repo,
            env={"PATH": shadow_path},
        )
        assert res_with_git.returncode == 0, res_with_git.stderr
        payload_with_git = json.loads(res_with_git.stdout)
        assert "git_diff" in payload_with_git["extensions"]
        assert payload_with_git["extensions"]["git_diff"]["status"] != "ok"
        assert git_log.exists() and str(repo) in git_log.read_text(encoding="utf-8")
