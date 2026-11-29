"""End-to-end subprocess CLI tests for uniform --json, --jsonl, stderr routing, and exit codes.

Exercises fresh ``python -m pubrun ...`` subprocesses across all seven read commands
and their aliases: ``status``, ``show`` (``report``), ``inspect``, ``diff``, ``methods``,
``roots``, and ``res`` (``resources``, ``cpu``, ``mem``).
"""

import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any, Dict, List, Optional

import pytest

from pubrun import __version__

_SRC_DIR = Path(__file__).resolve().parents[1] / "src"


def _reject_nonstandard(token: str) -> Any:
    raise ValueError(f"Non-standard RFC 8259 JSON constant encountered: {token!r}")


def _parse_strict_json(text: str) -> Dict[str, Any]:
    assert "\033[" not in text, f"ANSI escape sequence leaked into JSON stdout: {text!r}"
    data = json.loads(text, parse_constant=_reject_nonstandard)
    assert isinstance(data, dict), f"Expected top-level JSON object, got {type(data).__name__}"
    assert data["schema_version"] == "1.0"
    assert data["pubrun_version"] == __version__
    return data


def _parse_strict_jsonl(text: str) -> List[Dict[str, Any]]:
    assert "\033[" not in text, f"ANSI escape sequence leaked into JSONL stdout: {text!r}"
    if text == "":
        return []
    lines = text.splitlines()
    records: List[Dict[str, Any]] = []
    for idx, line in enumerate(lines):
        assert line.strip(), f"Unexpected blank line at index {idx} in JSONL output"
        rec = json.loads(line, parse_constant=_reject_nonstandard)
        assert isinstance(rec, dict), f"Expected JSON object on line {idx}, got {type(rec).__name__}"
        assert rec["schema_version"] == "1.0"
        assert rec["pubrun_version"] == __version__
        records.append(rec)
    return records


def _make_env(
    tmp_path: Path,
    *,
    extra: Optional[Dict[str, str]] = None,
    force_color: bool = False,
) -> Dict[str, str]:
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("PUBRUN_", "SLURM_")) and k not in ("NO_COLOR", "FORCE_COLOR")
    }
    existing_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{_SRC_DIR}{os.pathsep}{existing_pp}" if existing_pp else str(_SRC_DIR)
    env["PUBRUN_AUTO_START"] = "false"
    env["PUBRUN_STATE_DIR"] = str(tmp_path / "xdg-state")
    env["XDG_CONFIG_HOME"] = str(tmp_path / "xdg-config")
    env["APPDATA"] = str(tmp_path / "xdg-config")
    if force_color:
        env["FORCE_COLOR"] = "1"
    else:
        env["NO_COLOR"] = "1"
    if extra:
        env.update(extra)
    return env


def _run_cli(
    tmp_path: Path,
    *args: str,
    cwd: Optional[Path] = None,
    extra_env: Optional[Dict[str, str]] = None,
    force_color: bool = False,
) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "pubrun", *args],
        cwd=str(cwd or tmp_path),
        env=_make_env(tmp_path, extra=extra_env, force_color=force_color),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )


def _sample_manifest(
    run_id: str = "aaaa1111",
    *,
    script: str = "train.py",
    started_at: float = 1700000100.0,
    outcome: str = "completed",
    exit_code: int = 0,
    python_version: str = "3.11.6",
    os_name: str = "Linux 6.1",
    cpu_model: str = "Test CPU",
    ram_bytes: int = 16 * 1024 ** 3,
    git_commit: str = "abcdef0123456789abcdef0123456789abcdef01",
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {
            "run_id": run_id,
            "library_version": __version__,
        },
        "status": {"outcome": outcome},
        "signals": {"exit_code": exit_code, "signals_received": []},
        "timing": {
            "started_at_utc": started_at,
            "ended_at_utc": started_at + 10.0,
            "elapsed_seconds": 10.0,
            "workload_seconds": 9.5,
        },
        "invocation": {
            "argv": [script, "--epochs", "5"],
            "script": {"basename": script},
            "cwd": "/workspace/project",
        },
        "host": {"os_name": os_name, "hostname": "node-a"},
        "hardware": {
            "cpu": {"model": cpu_model},
            "memory_total_bytes": ram_bytes,
        },
        "python": {"version": python_version, "implementation": "CPython"},
        "git": {"commit": git_commit, "dirty": False, "capture_state": {"status": "complete"}},
        "environment": {
            "capture_state": {"status": "complete"},
            "variables": [
                {"name": "OMP_NUM_THREADS", "value": {"representation": "plain", "value": "4"}},
                {"name": "API_TOKEN", "value": {"representation": "redacted"}},
            ],
        },
        "packages": {
            "capture_state": {"status": "complete"},
            "records": [
                {"name": "numpy", "version": "1.26.4", "source": "imported"},
                {"name": "pytest", "version": "8.0.0", "source": "imported"},
            ],
            "unresolved": [
                {"module": "local_helper", "reason": "not_found"},
            ],
        },
        "resources": {
            "scope": "process",
            "peak_rss_bytes": 4 * 1024 * 1024,
            "end_rss_bytes": 3 * 1024 * 1024,
            "peak_cpu_percent": 50.0,
        },
    }
    if extra:
        manifest.update(extra)
    return manifest


def _write_run(
    runs_dir: Path,
    dirname: str,
    *,
    manifest: Optional[Dict[str, Any]] = None,
    raw_manifest: Optional[str] = None,
    events: Optional[List[Any]] = None,
    stdout_log: Optional[str] = None,
    stderr_log: Optional[str] = None,
    resolved_config: Optional[Any] = None,
    lock_data: Optional[Dict[str, Any]] = None,
) -> Path:
    rdir = runs_dir / dirname
    rdir.mkdir(parents=True, exist_ok=True)
    if raw_manifest is not None:
        (rdir / "manifest.json").write_text(raw_manifest, encoding="utf-8")
    elif manifest is not None:
        (rdir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    if events is not None:
        with open(rdir / "events.jsonl", "w", encoding="utf-8") as fh:
            for item in events:
                if isinstance(item, str):
                    fh.write(item + "\n")
                else:
                    fh.write(json.dumps(item) + "\n")
    if stdout_log is not None:
        (rdir / "stdout.log").write_text(stdout_log, encoding="utf-8")
    if stderr_log is not None:
        (rdir / "stderr.log").write_text(stderr_log, encoding="utf-8")
    if resolved_config is not None:
        (rdir / "config.resolved.json").write_text(
            resolved_config if isinstance(resolved_config, str) else json.dumps(resolved_config),
            encoding="utf-8",
        )
    if lock_data is not None:
        (rdir / ".pubrun.lock").write_text(json.dumps(lock_data), encoding="utf-8")
    return rdir


def _resource_events(base_ts: float = 1700000100.0) -> List[Dict[str, Any]]:
    return [
        {
            "type": "resource_sample",
            "timestamp_utc": base_ts,
            "payload": {"rss_bytes": 1048576, "cpu_percent": 10.0},
        },
        {
            "type": "resource_sample",
            "timestamp_utc": base_ts + 20.0,
            "payload": {"rss_bytes": 2097152, "cpu_percent": 35.0},
        },
        {
            "type": "resource_sample",
            "timestamp_utc": base_ts + 40.0,
            "payload": {"rss_bytes": 4194304, "cpu_percent": 50.0},
        },
    ]


class TestStatusJsonAndJsonl:
    """End-to-end tests for ``pubrun status`` under --json and --jsonl."""

    def test_status_flat_grouped_single_job_all_roots_and_empty_jsonl(self, tmp_path: Path):
        runs_dir = tmp_path / "runs"
        _write_run(
            runs_dir,
            "pubrun-train-20260101T000001Z-100-aaaa1111",
            manifest=_sample_manifest(
                "aaaa1111",
                started_at=1700000100.0,
                extra={
                    "scheduler": {
                        "kind": "slurm",
                        "job_id": "9001_0",
                        "array_job_id": "9001",
                        "array_task_id": "0",
                        "job_name": "sweep",
                    }
                },
            ),
        )
        _write_run(
            runs_dir,
            "pubrun-train-20260101T000002Z-101-bbbb2222",
            manifest=_sample_manifest(
                "bbbb2222",
                started_at=1700000200.0,
                extra={
                    "scheduler": {
                        "kind": "slurm",
                        "job_id": "9001_1",
                        "array_job_id": "9001",
                        "array_task_id": "1",
                        "job_name": "sweep",
                    }
                },
            ),
        )
        _write_run(
            runs_dir,
            "pubrun-eval-20260101T000003Z-102-cccc3333",
            manifest=_sample_manifest("cccc3333", script="eval.py", started_at=1700000300.0),
        )

        # Flat list --json and --jsonl
        res_flat_json = _run_cli(tmp_path, "status", "--dir", str(runs_dir), "--no-group", "--json")
        assert res_flat_json.returncode == 0, res_flat_json.stderr
        flat_data = _parse_strict_json(res_flat_json.stdout)
        assert flat_data["total_runs"] == 3
        assert flat_data["matched_runs"] == 3
        assert len(flat_data["runs"]) == 3
        assert "array_groups" not in flat_data

        res_flat_jsonl = _run_cli(tmp_path, "status", "--dir", str(runs_dir), "--no-group", "--jsonl")
        assert res_flat_jsonl.returncode == 0, res_flat_jsonl.stderr
        flat_recs = _parse_strict_jsonl(res_flat_jsonl.stdout)
        assert len(flat_recs) == 3
        assert all(r["record_type"] == "run" for r in flat_recs)
        assert {r["run_id"] for r in flat_recs} == {"aaaa1111", "bbbb2222", "cccc3333"}

        # Grouped list --json and --jsonl
        res_grp_json = _run_cli(tmp_path, "status", "--dir", str(runs_dir), "--group", "--json")
        assert res_grp_json.returncode == 0, res_grp_json.stderr
        grp_data = _parse_strict_json(res_grp_json.stdout)
        assert grp_data["matched_runs"] == 3
        assert len(grp_data["array_groups"]) == 1

        res_grp_jsonl = _run_cli(tmp_path, "status", "--dir", str(runs_dir), "--group", "--jsonl")
        assert res_grp_jsonl.returncode == 0, res_grp_jsonl.stderr
        grp_recs = _parse_strict_jsonl(res_grp_jsonl.stdout)
        assert len(grp_recs) == 3
        assert all(r["record_type"] == "run" for r in grp_recs)

        # Single run preserves recency index in both --json and --jsonl
        res_one_json = _run_cli(tmp_path, "status", "bbbb2222", "--dir", str(runs_dir), "--json")
        assert res_one_json.returncode == 0, res_one_json.stderr
        one_data = _parse_strict_json(res_one_json.stdout)
        assert one_data["run"]["run_id"] == "bbbb2222"
        assert one_data["run"]["index"] == 2

        res_one_jsonl = _run_cli(tmp_path, "status", "bbbb2222", "--dir", str(runs_dir), "--jsonl")
        assert res_one_jsonl.returncode == 0, res_one_jsonl.stderr
        one_recs = _parse_strict_jsonl(res_one_jsonl.stdout)
        assert len(one_recs) == 1
        assert one_recs[0]["run_id"] == "bbbb2222"
        assert one_recs[0]["index"] == 2
        assert one_recs[0]["record_type"] == "run"

        # --job drill-down under --json and --jsonl
        res_job_json = _run_cli(tmp_path, "status", "--dir", str(runs_dir), "--job", "9001", "--json")
        assert res_job_json.returncode == 0, res_job_json.stderr
        job_data = _parse_strict_json(res_job_json.stdout)
        assert job_data["matched_runs"] == 2

        res_job_jsonl = _run_cli(tmp_path, "status", "--dir", str(runs_dir), "--job", "9001", "--jsonl")
        assert res_job_jsonl.returncode == 0, res_job_jsonl.stderr
        job_recs = _parse_strict_jsonl(res_job_jsonl.stdout)
        assert len(job_recs) == 2
        assert all(r["record_type"] == "run" for r in job_recs)

        # --all-roots under --json and --jsonl
        other_root = tmp_path / "other_runs"
        _write_run(
            other_root,
            "pubrun-other-20260101T000004Z-103-dddd4444",
            manifest=_sample_manifest("dddd4444", script="other.py", started_at=1700000400.0),
        )
        assert _run_cli(tmp_path, "roots", "add", str(runs_dir)).returncode == 0
        assert _run_cli(tmp_path, "roots", "add", str(other_root)).returncode == 0

        res_all_json = _run_cli(tmp_path, "status", "--all-roots", "--json")
        assert res_all_json.returncode == 0, res_all_json.stderr
        all_data = _parse_strict_json(res_all_json.stdout)
        assert all_data["total_runs"] == 4
        assert all_data["matched_runs"] == 4
        assert len(all_data["roots"]) >= 2

        res_all_jsonl = _run_cli(tmp_path, "status", "--all-roots", "--jsonl")
        assert res_all_jsonl.returncode == 0, res_all_jsonl.stderr
        all_recs = _parse_strict_jsonl(res_all_jsonl.stdout)
        assert len(all_recs) == 4
        assert all(r["record_type"] == "run" and "root" in r for r in all_recs)

        # Bare `pubrun status --jsonl` in an empty directory stays strictly local (no fallback)
        empty_cwd = tmp_path / "empty_project"
        empty_cwd.mkdir()
        res_empty_jsonl = _run_cli(tmp_path, "status", "--jsonl", cwd=empty_cwd)
        assert res_empty_jsonl.returncode == 0, res_empty_jsonl.stderr
        assert res_empty_jsonl.stdout == ""


class TestShowAndReportJsonAndJsonl:
    """End-to-end tests for ``pubrun show`` and hidden alias ``report``."""

    def test_show_and_report_depths_sections_and_lock_only_logs(self, tmp_path: Path):
        runs_dir = tmp_path / "runs"
        run1 = _write_run(
            runs_dir,
            "pubrun-train-1",
            manifest=_sample_manifest("1111aaaa", started_at=1700000100.0),
            events=_resource_events(),
            stdout_log="line 1\nline 2\n",
            stderr_log="warn line\n",
            resolved_config={"core": {"output_dir": "runs"}, "console": {"capture_mode": "standard"}},
        )
        run_no_logs = _write_run(
            runs_dir,
            "pubrun-nologs-2",
            manifest=_sample_manifest("2222bbbb", started_at=1700000200.0),
        )
        lock_run = _write_run(
            runs_dir,
            "pubrun-live-3",
            stdout_log="live stdout\n",
            stderr_log="live stderr\n",
            lock_data={
                "run_id": "3333cccc",
                "pid": os.getpid(),
                "started_at_utc": time.time(),
                "script": "live.py",
                "hostname": "remote-live-host",
            },
        )

        # Full reports at all depths (both show and report alias)
        for cmd in ("show", "report"):
            for depth_flag, depth_name in (("--basic", "basic"), ("--standard", "standard"), ("--deep", "deep")):
                res_j = _run_cli(tmp_path, cmd, str(run1), depth_flag, "--json")
                assert res_j.returncode == 0, res_j.stderr
                data_j = _parse_strict_json(res_j.stdout)
                assert data_j["mode"] == "run"
                assert data_j["depth"] == depth_name
                assert data_j["run_id"] == "1111aaaa"
                if depth_name == "deep":
                    assert data_j["resolved_config"]["core"]["output_dir"] == "runs"
                else:
                    assert data_j["resolved_config"] is None

                res_jl = _run_cli(tmp_path, cmd, str(run1), depth_flag, "--jsonl")
                assert res_jl.returncode == 0, res_jl.stderr
                recs_jl = _parse_strict_jsonl(res_jl.stdout)
                assert len(recs_jl) == 1
                assert recs_jl[0]["depth"] == depth_name

        # Sections: env, packages, logs (normal and lock-only)
        res_env_j = _run_cli(tmp_path, "show", str(run1), "env", "--json")
        assert res_env_j.returncode == 0, res_env_j.stderr
        env_data = _parse_strict_json(res_env_j.stdout)
        assert env_data["section"] == "env"
        assert len(env_data["variables"]) == 2

        res_env_jl = _run_cli(tmp_path, "show", "env", str(run1), "--jsonl")
        assert res_env_jl.returncode == 0, res_env_jl.stderr
        env_recs = _parse_strict_jsonl(res_env_jl.stdout)
        assert [r["name"] for r in env_recs] == ["OMP_NUM_THREADS", "API_TOKEN"]

        res_pkg_j = _run_cli(tmp_path, "show", str(run1), "packages", "--json")
        assert res_pkg_j.returncode == 0, res_pkg_j.stderr
        pkg_data = _parse_strict_json(res_pkg_j.stdout)
        assert pkg_data["section"] == "packages"
        assert len(pkg_data["records"]) == 2
        assert len(pkg_data["unresolved"]) == 1

        res_pkg_jl = _run_cli(tmp_path, "report", str(run1), "packages", "--jsonl")
        assert res_pkg_jl.returncode == 0, res_pkg_jl.stderr
        pkg_recs = _parse_strict_jsonl(res_pkg_jl.stdout)
        assert [r["record_type"] for r in pkg_recs] == ["package", "package", "unresolved"]

        res_logs_j = _run_cli(tmp_path, "show", str(run1), "logs", "--json")
        assert res_logs_j.returncode == 0, res_logs_j.stderr
        logs_data = _parse_strict_json(res_logs_j.stdout)
        assert logs_data["stdout"] == ["line 1", "line 2"]
        assert logs_data["stderr"] == ["warn line"]

        res_logs_jl = _run_cli(tmp_path, "show", str(run1), "logs", "--jsonl")
        assert res_logs_jl.returncode == 0, res_logs_jl.stderr
        logs_recs = _parse_strict_jsonl(res_logs_jl.stdout)
        assert [(r["stream"], r["line_number"], r["line"]) for r in logs_recs] == [
            ("stdout", 1, "line 1"),
            ("stdout", 2, "line 2"),
            ("stderr", 1, "warn line"),
        ]

        # Lock-only logs work in both --json and --jsonl
        res_lock_j = _run_cli(tmp_path, "show", str(lock_run), "logs", "--json")
        assert res_lock_j.returncode == 0, res_lock_j.stderr
        lock_data = _parse_strict_json(res_lock_j.stdout)
        assert lock_data["run_id"] == "3333cccc"
        assert lock_data["stdout"] == ["live stdout"]
        assert lock_data["stderr"] == ["live stderr"]

        res_lock_jl = _run_cli(tmp_path, "show", str(lock_run), "logs", "--jsonl")
        assert res_lock_jl.returncode == 0, res_lock_jl.stderr
        lock_recs = _parse_strict_jsonl(res_lock_jl.stdout)
        assert len(lock_recs) == 2
        assert all(r["run_id"] == "3333cccc" for r in lock_recs)

        # Missing logs: --json reports empty arrays + hint on stderr; --jsonl emits empty stdout + hint on stderr
        res_nolog_j = _run_cli(tmp_path, "show", str(run_no_logs), "logs", "--json")
        assert res_nolog_j.returncode == 0
        nolog_data = _parse_strict_json(res_nolog_j.stdout)
        assert nolog_data["has_stdout"] is False
        assert nolog_data["has_stderr"] is False
        assert 'capture_mode = "standard"' in res_nolog_j.stderr

        res_nolog_jl = _run_cli(tmp_path, "show", str(run_no_logs), "logs", "--jsonl")
        assert res_nolog_jl.returncode == 0
        assert res_nolog_jl.stdout == ""
        assert 'capture_mode = "standard"' in res_nolog_jl.stderr

    def test_show_multi_run_json_jsonl_lock_logs_and_corrupt_fail_closed(self, tmp_path: Path):
        runs_dir = tmp_path / "runs"
        _write_run(
            runs_dir,
            "pubrun-a",
            manifest=_sample_manifest("aaaa1111", started_at=1700000100.0),
            stdout_log="from a\n",
        )
        _write_run(
            runs_dir,
            "pubrun-b",
            manifest=_sample_manifest("bbbb2222", started_at=1700000200.0),
            stdout_log="from b\n",
        )

        # Multi-run full report (-n 2)
        res_mj = _run_cli(tmp_path, "show", "--dir", str(runs_dir), "-n", "2", "--json")
        assert res_mj.returncode == 0, res_mj.stderr
        mj = _parse_strict_json(res_mj.stdout)
        assert mj["mode"] == "runs"
        assert mj["matched_runs"] == 2
        assert len(mj["runs"]) == 2

        res_mjl = _run_cli(tmp_path, "show", "--dir", str(runs_dir), "-n", "2", "--jsonl")
        assert res_mjl.returncode == 0, res_mjl.stderr
        mjl = _parse_strict_jsonl(res_mjl.stdout)
        assert len(mjl) == 2

        # Add a lock-only run as newest and verify multi-run `show logs -n 2` succeeds
        _write_run(
            runs_dir,
            "pubrun-live",
            stdout_log="live line\n",
            lock_data={
                "run_id": "cccc3333",
                "pid": os.getpid(),
                "started_at_utc": 1700000300.0,
                "script": "live.py",
                "hostname": "remote-live-host",
            },
        )
        res_mlogs_j = _run_cli(tmp_path, "show", "logs", "--dir", str(runs_dir), "-n", "2", "--json")
        assert res_mlogs_j.returncode == 0, res_mlogs_j.stderr
        mlogs_j = _parse_strict_json(res_mlogs_j.stdout)
        assert mlogs_j["mode"] == "runs"
        assert mlogs_j["section"] == "logs"
        assert mlogs_j["matched_runs"] == 2
        assert {r["run_id"] for r in mlogs_j["runs"]} == {"cccc3333", "bbbb2222"}

        res_mlogs_jl = _run_cli(tmp_path, "show", "logs", "--dir", str(runs_dir), "-n", "2", "--jsonl")
        assert res_mlogs_jl.returncode == 0, res_mlogs_jl.stderr
        mlogs_jl = _parse_strict_jsonl(res_mlogs_jl.stdout)
        assert [r["line"] for r in mlogs_jl] == ["live line", "from b"]

        # Multi-run non-logs with a lock-only run fails closed (exit 1, empty stdout)
        for flag in ("--json", "--jsonl"):
            res_lock_fail = _run_cli(tmp_path, "show", "--dir", str(runs_dir), "-n", "2", flag)
            assert res_lock_fail.returncode == 1
            assert res_lock_fail.stdout == ""
            assert "manifest.json" in res_lock_fail.stderr

        # Multi-run with a corrupt manifest fails closed with empty stdout (no partial JSON/JSONL)
        corrupt_dir = tmp_path / "corrupt_runs"
        _write_run(corrupt_dir, "pubrun-good", manifest=_sample_manifest("good1111", started_at=1700000200.0))
        _write_run(corrupt_dir, "pubrun-bad", raw_manifest="{not valid json")
        for flag in ("--json", "--jsonl"):
            res_bad = _run_cli(tmp_path, "show", "--dir", str(corrupt_dir), "-n", "2", flag)
            assert res_bad.returncode == 1
            assert res_bad.stdout == ""
            assert "corrupt" in res_bad.stderr.lower() or "invalid" in res_bad.stderr.lower()

    def test_show_config_variants_json_and_jsonl(self, tmp_path: Path):
        runs_dir = tmp_path / "runs"
        run_dir = _write_run(
            runs_dir,
            "pubrun-cfg",
            manifest=_sample_manifest("cfg11111", started_at=1700000100.0),
            resolved_config={"core": {"output_dir": "runs"}, "diff": {"wrap": True}},
        )

        # show config (current)
        res_cur_j = _run_cli(tmp_path, "show", "config", "--json")
        assert res_cur_j.returncode == 0, res_cur_j.stderr
        cur_j = _parse_strict_json(res_cur_j.stdout)
        assert cur_j["mode"] == "config"
        assert cur_j["config_source"] == "current"
        assert isinstance(cur_j["config"], dict)
        assert isinstance(cur_j["provenance"], dict)
        assert cur_j["run_dir"] is None
        assert cur_j["finalized"] is None

        res_cur_jl = _run_cli(tmp_path, "show", "config", "--jsonl")
        assert res_cur_jl.returncode == 0, res_cur_jl.stderr
        cur_jl = _parse_strict_jsonl(res_cur_jl.stdout)
        assert cur_jl and all(r["config_source"] == "current" and "key" in r for r in cur_jl)

        # show default config & show config default
        for args in (("show", "default", "config"), ("show", "config", "default")):
            res_def_j = _run_cli(tmp_path, *args, "--json")
            assert res_def_j.returncode == 0, res_def_j.stderr
            def_j = _parse_strict_json(res_def_j.stdout)
            assert def_j["config_source"] == "default"
            assert def_j["provenance"] is None
            assert isinstance(def_j["config"], dict)

            res_def_jl = _run_cli(tmp_path, *args, "--jsonl")
            assert res_def_jl.returncode == 0, res_def_jl.stderr
            def_jl = _parse_strict_jsonl(res_def_jl.stdout)
            assert def_jl and all(r["config_source"] == "default" for r in def_jl)

        # show run config <run> & show config <run>
        for args in (("show", "run", "config", str(run_dir)), ("show", "config", str(run_dir))):
            res_run_j = _run_cli(tmp_path, *args, "--json")
            assert res_run_j.returncode == 0, res_run_j.stderr
            run_j = _parse_strict_json(res_run_j.stdout)
            assert run_j["config_source"] == "run"
            assert run_j["finalized"] is True
            assert run_j["run_dir"] == str(run_dir)
            assert run_j["config"]["diff"]["wrap"] is True

            res_run_jl = _run_cli(tmp_path, *args, "--jsonl")
            assert res_run_jl.returncode == 0, res_run_jl.stderr
            run_jl = _parse_strict_jsonl(res_run_jl.stdout)
            assert [r["key"] for r in run_jl] == ["core.output_dir", "diff.wrap"]
            assert all(r["finalized"] is True and r["run_dir"] == str(run_dir) for r in run_jl)


class TestInspectDiffMethodsRootsResJsonAndJsonl:
    """End-to-end tests for inspect, diff, methods, roots, and res/resources/cpu/mem."""

    def test_inspect_manifest_preflight_strict_fail_on_and_hydration_warning(self, tmp_path: Path):
        runs_dir = tmp_path / "runs"
        run_dir = _write_run(
            runs_dir,
            "pubrun-inspect",
            manifest=_sample_manifest(
                "insp1111",
                extra={"meta_ref": "missing_parent_meta.json"},
            ),
        )

        # Manifest mode --json and --jsonl with hydration warning routed to stderr
        res_j = _run_cli(tmp_path, "inspect", str(run_dir), "--json")
        assert res_j.returncode == 0, res_j.stderr
        data_j = _parse_strict_json(res_j.stdout)
        assert data_j["mode"] == "manifest"
        assert "findings" in data_j and "categories" in data_j
        assert "meta_ref" in res_j.stderr.lower() or "missing_parent_meta.json" in res_j.stderr

        res_jl = _run_cli(tmp_path, "inspect", str(run_dir), "--jsonl")
        assert res_jl.returncode == 0, res_jl.stderr
        recs_jl = _parse_strict_jsonl(res_jl.stdout)
        assert len(recs_jl) == 1
        assert recs_jl[0]["mode"] == "manifest"
        assert "missing_parent_meta.json" in res_jl.stderr

        # --preflight under --json and --jsonl
        res_pf_j = _run_cli(tmp_path, "inspect", str(run_dir), "--preflight", "--json")
        assert res_pf_j.returncode == 0, res_pf_j.stderr
        assert _parse_strict_json(res_pf_j.stdout)["mode"] == "preflight"

        res_pf_jl = _run_cli(tmp_path, "inspect", str(run_dir), "--preflight", "--jsonl")
        assert res_pf_jl.returncode == 0, res_pf_jl.stderr
        assert _parse_strict_jsonl(res_pf_jl.stdout)[0]["mode"] == "preflight"

        # --strict and --fail-on exit 1 while still emitting valid JSON/JSONL on stdout
        for flag_combo in (("--strict", "--json"), ("--strict", "--jsonl"), ("--fail-on", "unknown", "--json"), ("--fail-on", "unknown", "--jsonl")):
            res_gate = _run_cli(tmp_path, "inspect", str(run_dir), *flag_combo)
            assert res_gate.returncode == 1
            if "--json" in flag_combo:
                _parse_strict_json(res_gate.stdout)
            else:
                assert len(_parse_strict_jsonl(res_gate.stdout)) == 1

    def test_diff_two_runs_same_identical_and_hydration_warning(self, tmp_path: Path):
        runs_dir = tmp_path / "runs"
        dir_a = _write_run(
            runs_dir,
            "pubrun-a",
            manifest=_sample_manifest(
                "aaaa1111",
                python_version="3.11.6",
                started_at=1700000100.0,
                extra={"meta_ref": "missing_meta_a.json"},
            ),
        )
        dir_b = _write_run(
            runs_dir,
            "pubrun-b",
            manifest=_sample_manifest(
                "bbbb2222",
                python_version="3.12.1",
                started_at=1700000200.0,
            ),
        )

        # 2-run diff --json and --jsonl + hydration warning on stderr
        res_j = _run_cli(tmp_path, "diff", str(dir_a), str(dir_b), "--json")
        assert res_j.returncode == 0, res_j.stderr
        data_j = _parse_strict_json(res_j.stdout)
        assert data_j["run_a"] == "pubrun-a"
        assert data_j["run_b"] == "pubrun-b"
        assert "python.version" in data_j["diff"]["modified"]
        assert "missing_meta_a.json" in res_j.stderr

        res_jl = _run_cli(tmp_path, "diff", str(dir_a), str(dir_b), "--jsonl")
        assert res_jl.returncode == 0, res_jl.stderr
        recs_jl = _parse_strict_jsonl(res_jl.stdout)
        assert any(r["field"] == "python.version" and r["change"] == "modified" for r in recs_jl)
        assert "missing_meta_a.json" in res_jl.stderr

        # --same includes unchanged fields
        res_same_jl = _run_cli(tmp_path, "diff", str(dir_a), str(dir_b), "--same", "--jsonl")
        assert res_same_jl.returncode == 0, res_same_jl.stderr
        same_recs = _parse_strict_jsonl(res_same_jl.stdout)
        assert any(r["change"] == "same" for r in same_recs)

        # Identical runs -> 0 lines on --jsonl, exit 0
        res_ident = _run_cli(tmp_path, "diff", str(dir_b), str(dir_b), "--jsonl")
        assert res_ident.returncode == 0, res_ident.stderr
        assert res_ident.stdout == ""

    def test_methods_single_and_aggregate_homogeneous_heterogeneous_and_skipped(self, tmp_path: Path):
        runs_dir = tmp_path / "runs"
        dir_a = _write_run(
            runs_dir,
            "pubrun-m1",
            manifest=_sample_manifest("m1111111", python_version="3.11.6", started_at=1700000100.0),
        )
        _write_run(
            runs_dir,
            "pubrun-m2",
            manifest=_sample_manifest("m2222222", python_version="3.11.6", started_at=1700000200.0),
        )

        # Single run markdown and latex under --json and --jsonl
        for fmt in ("markdown", "latex"):
            res_j = _run_cli(tmp_path, "methods", str(dir_a), "--format", fmt, "--json")
            assert res_j.returncode == 0, res_j.stderr
            data_j = _parse_strict_json(res_j.stdout)
            assert data_j["mode"] == "single"
            assert data_j["format"] == fmt
            assert data_j["run_count"] == 1
            assert data_j["runs"] == [{"run_id": "m1111111", "run_dir": str(dir_a)}]
            assert "--- Generated Computational Methods Section ---" not in res_j.stdout
            assert "--- Generated Computational Methods Section ---" not in res_j.stderr

            res_jl = _run_cli(tmp_path, "methods", str(dir_a), "--format", fmt, "--jsonl")
            assert res_jl.returncode == 0, res_jl.stderr
            recs_jl = _parse_strict_jsonl(res_jl.stdout)
            assert len(recs_jl) == 1
            assert recs_jl[0]["format"] == fmt

        # Aggregate homogeneous set
        res_hom = _run_cli(tmp_path, "methods", "--all", "--dir", str(runs_dir), "--json")
        assert res_hom.returncode == 0, res_hom.stderr
        hom_data = _parse_strict_json(res_hom.stdout)
        assert hom_data["mode"] == "aggregate"
        assert hom_data["run_count"] == 2
        assert hom_data["variance"] == {}
        assert len(hom_data["runs"]) == 2

        # Add heterogeneous run (with missing meta_ref hydration warning) + corrupt run
        _write_run(
            runs_dir,
            "pubrun-m3",
            manifest=_sample_manifest(
                "m3333333",
                python_version="3.12.2",
                started_at=1700000300.0,
                extra={"meta_ref": "missing_methods_meta.json"},
            ),
        )
        _write_run(runs_dir, "pubrun-m-bad", raw_manifest="{corrupt")

        for flag in ("--json", "--jsonl"):
            res_het = _run_cli(tmp_path, "methods", "--all", "--dir", str(runs_dir), flag)
            assert res_het.returncode == 0, res_het.stderr
            if flag == "--json":
                het = _parse_strict_json(res_het.stdout)
            else:
                het_recs = _parse_strict_jsonl(res_het.stdout)
                assert len(het_recs) == 1
                het = het_recs[0]
            assert het["mode"] == "aggregate"
            assert het["run_count"] == 3
            assert het["skipped_count"] == 1
            assert "Python" in het["variance"]
            assert len(het["runs"]) == 3
            assert "--- Generated Computational Methods Section ---" not in res_het.stdout
            assert "--- Generated Computational Methods Section ---" not in res_het.stderr
            assert "1 matching run(s) had no readable manifest and were skipped." in res_het.stderr
            assert "missing_methods_meta.json" in res_het.stderr

    def test_roots_empty_and_populated_json_and_jsonl(self, tmp_path: Path):
        # Empty registry
        res_empty_j = _run_cli(tmp_path, "roots", "--json")
        assert res_empty_j.returncode == 0, res_empty_j.stderr
        empty_j = _parse_strict_json(res_empty_j.stdout)
        assert empty_j["roots"] == []

        res_empty_jl = _run_cli(tmp_path, "roots", "--jsonl")
        assert res_empty_jl.returncode == 0, res_empty_jl.stderr
        assert res_empty_jl.stdout == ""

        # Populate two roots
        r1 = tmp_path / "root1"
        r2 = tmp_path / "root2"
        r1.mkdir()
        r2.mkdir()
        _write_run(r1, "pubrun-r1", manifest=_sample_manifest("r1111111"))
        assert _run_cli(tmp_path, "roots", "add", str(r1)).returncode == 0
        assert _run_cli(tmp_path, "roots", "add", str(r2)).returncode == 0

        for args in (("roots", "--json"), ("roots", "list", "--json")):
            res_j = _run_cli(tmp_path, *args)
            assert res_j.returncode == 0, res_j.stderr
            data = _parse_strict_json(res_j.stdout)
            assert len(data["roots"]) == 2
            assert data["state_dir"]

        for args in (("roots", "--jsonl"), ("roots", "list", "--jsonl")):
            res_jl = _run_cli(tmp_path, *args)
            assert res_jl.returncode == 0, res_jl.stderr
            recs = _parse_strict_jsonl(res_jl.stdout)
            assert len(recs) == 2
            assert all("state_dir" in r and "path" in r for r in recs)

    def test_res_aliases_last_window_and_missing_events(self, tmp_path: Path):
        runs_dir = tmp_path / "runs"
        run_ev = _write_run(
            runs_dir,
            "pubrun-res",
            manifest=_sample_manifest("res11111"),
            events=_resource_events(1700000100.0),
        )
        run_no_ev = _write_run(
            runs_dir,
            "pubrun-noev",
            manifest=_sample_manifest("noev2222"),
        )

        # All aliases: res, resources, cpu, mem
        for cmd, expected_metric in (("res", "all"), ("resources", "all"), ("cpu", "cpu"), ("mem", "mem")):
            res_j = _run_cli(tmp_path, cmd, str(run_ev), "--json")
            assert res_j.returncode == 0, res_j.stderr
            data_j = _parse_strict_json(res_j.stdout)
            assert data_j["metric"] == expected_metric
            assert data_j["sample_count"] == 3
            assert len(data_j["samples"]) == 3

            res_jl = _run_cli(tmp_path, cmd, str(run_ev), "--jsonl")
            assert res_jl.returncode == 0, res_jl.stderr
            recs_jl = _parse_strict_jsonl(res_jl.stdout)
            assert len(recs_jl) == 3
            assert all(r["metric"] == expected_metric and r["run_id"] == "res11111" for r in recs_jl)

        # --last window narrows samples while preserving full-run summary
        res_last = _run_cli(tmp_path, "res", str(run_ev), "--last", "25s", "--json")
        assert res_last.returncode == 0, res_last.stderr
        last_data = _parse_strict_json(res_last.stdout)
        assert last_data["last"] == "25s"
        assert last_data["sample_count"] == 2
        assert last_data["summary"]["rss_main_bytes"]["min"] == 1048576.0

        # Missing events.jsonl: sample_count == 0 in --json, empty stdout in --jsonl, notice on stderr, exit 0
        res_noev_j = _run_cli(tmp_path, "res", str(run_no_ev), "--json")
        assert res_noev_j.returncode == 0
        noev_j = _parse_strict_json(res_noev_j.stdout)
        assert noev_j["sample_count"] == 0
        assert noev_j["events_file_present"] is False
        assert "No events.jsonl file found" in res_noev_j.stderr

        res_noev_jl = _run_cli(tmp_path, "res", str(run_no_ev), "--jsonl")
        assert res_noev_jl.returncode == 0
        assert res_noev_jl.stdout == ""
        assert "No events.jsonl file found" in res_noev_jl.stderr


class TestHygieneNonFiniteAndAnsi:
    """Verify ANSI-free stdout, non-finite float sanitization, and stderr-only warnings."""

    def test_force_color_and_color_flag_never_leak_ansi_into_json_or_jsonl(self, tmp_path: Path):
        runs_dir = tmp_path / "runs"
        dir_a = _write_run(
            runs_dir,
            "pubrun-a",
            manifest=_sample_manifest("aaaa1111", python_version="3.11.6", started_at=1700000100.0),
            events=_resource_events(),
            stdout_log="hello\n",
        )
        dir_b = _write_run(
            runs_dir,
            "pubrun-b",
            manifest=_sample_manifest("bbbb2222", python_version="3.12.0", started_at=1700000200.0),
            events=_resource_events(),
            stdout_log="world\n",
        )
        assert _run_cli(tmp_path, "roots", "add", str(runs_dir)).returncode == 0

        commands = [
            ["status", "--dir", str(runs_dir)],
            ["show", str(dir_a)],
            ["report", str(dir_a)],
            ["inspect", str(dir_a)],
            ["diff", str(dir_a), str(dir_b)],
            ["methods", str(dir_a)],
            ["roots", "list"],
            ["res", str(dir_a)],
            ["resources", str(dir_a)],
            ["cpu", str(dir_a)],
            ["mem", str(dir_a)],
        ]
        for base_cmd in commands:
            for fmt_flag in ("--json", "--jsonl"):
                res = _run_cli(
                    tmp_path,
                    "--color",
                    *base_cmd,
                    fmt_flag,
                    force_color=True,
                )
                assert res.returncode == 0, f"{base_cmd} {fmt_flag}: {res.stderr}"
                assert "\033[" not in res.stdout, f"ANSI leaked in {base_cmd} {fmt_flag}"
                if fmt_flag == "--json":
                    _parse_strict_json(res.stdout)
                else:
                    assert len(_parse_strict_jsonl(res.stdout)) >= 1

    def test_non_finite_floats_sanitized_to_rfc8259_null_and_warnings_routed_to_stderr(self, tmp_path: Path):
        runs_dir = tmp_path / "runs"
        nan_manifest = _sample_manifest(
            "nan11111",
            extra={
                "meta_ref": "missing_nan_meta.json",
                "config": {"notices": [{"code": "deprecated", "message": "Deprecated config option used."}]},
                "custom_metrics": {"loss": float("nan"), "upper": float("inf"), "lower": float("-inf")},
            },
        )
        raw_nan_json = json.dumps(nan_manifest, allow_nan=True)
        run_nan = _write_run(
            runs_dir,
            "pubrun-nan",
            raw_manifest=raw_nan_json,
            events=["not-json-line", *_resource_events()],
        )
        run_clean = _write_run(
            runs_dir,
            "pubrun-clean",
            manifest=_sample_manifest("cln22222", started_at=1700000200.0),
        )

        # show --json and --jsonl sanitize NaN/Inf to null and route all warnings to stderr
        res_show_j = _run_cli(tmp_path, "show", str(run_nan), "--json")
        assert res_show_j.returncode == 0, res_show_j.stderr
        show_j = _parse_strict_json(res_show_j.stdout)
        assert show_j["manifest"]["custom_metrics"] == {"loss": None, "upper": None, "lower": None}
        assert "missing_nan_meta.json" in res_show_j.stderr
        assert "Deprecated config option used." in res_show_j.stderr
        assert "Skipped 1 corrupt" in res_show_j.stderr

        res_show_jl = _run_cli(tmp_path, "show", str(run_nan), "--jsonl")
        assert res_show_jl.returncode == 0, res_show_jl.stderr
        show_jl = _parse_strict_jsonl(res_show_jl.stdout)
        assert show_jl[0]["manifest"]["custom_metrics"] == {"loss": None, "upper": None, "lower": None}
        assert "Deprecated config option used." in res_show_jl.stderr

        # diff --json and --jsonl sanitize NaN/Inf to null
        res_diff_j = _run_cli(tmp_path, "diff", str(run_nan), str(run_clean), "--deep", "--json")
        assert res_diff_j.returncode == 0, res_diff_j.stderr
        _parse_strict_json(res_diff_j.stdout)

        res_diff_jl = _run_cli(tmp_path, "diff", str(run_nan), str(run_clean), "--deep", "--jsonl")
        assert res_diff_jl.returncode == 0, res_diff_jl.stderr
        _parse_strict_jsonl(res_diff_jl.stdout)


class TestDeterministicExitCodeMatrix:
    """Verify deterministic 0/1/2 exit codes and empty stdout on errors."""

    def test_exit_code_1_matrix(self, tmp_path: Path):
        runs_dir = tmp_path / "runs"
        good_run = _write_run(
            runs_dir,
            "pubrun-good",
            manifest=_sample_manifest("good1111"),
            events=_resource_events(),
            resolved_config="[1, 2, 3]",
        )
        corrupt_run = _write_run(runs_dir, "pubrun-bad", raw_manifest="{corrupt")
        lock_run = _write_run(
            runs_dir,
            "pubrun-lock",
            lock_data={
                "run_id": "lock1111",
                "pid": os.getpid(),
                "started_at_utc": time.time(),
                "script": "train.py",
                "hostname": "remote-lock-host",
            },
        )
        empty_dir = tmp_path / "empty_runs"
        empty_dir.mkdir()

        exit_1_cases = [
            # Missing run
            ["status", "does-not-exist", "--dir", str(runs_dir), "--json"],
            ["status", "does-not-exist", "--dir", str(runs_dir), "--jsonl"],
            ["show", str(tmp_path / "nope"), "--json"],
            ["inspect", str(tmp_path / "nope"), "--json"],
            ["diff", str(tmp_path / "nope1"), str(tmp_path / "nope2"), "--json"],
            ["methods", str(tmp_path / "nope"), "--json"],
            ["res", str(tmp_path / "nope"), "--json"],
            # Corrupt manifest
            ["show", str(corrupt_run), "--json"],
            ["show", str(corrupt_run), "--jsonl"],
            ["inspect", str(corrupt_run), "--json"],
            ["diff", str(corrupt_run), str(good_run), "--json"],
            ["methods", str(corrupt_run), "--json"],
            ["res", str(corrupt_run), "--json"],
            # Non-dict config.resolved.json
            ["show", "run", "config", str(good_run), "--json"],
            ["show", "run", "config", str(good_run), "--jsonl"],
            ["show", "run", "config", str(good_run)],
            # Lock-only non-logs
            ["show", str(lock_run), "--json"],
            ["show", str(lock_run), "--jsonl"],
            ["inspect", str(lock_run), "--json"],
            ["diff", str(lock_run), str(good_run), "--json"],
            ["methods", str(lock_run), "--json"],
            ["res", str(lock_run), "--json"],
            # Invalid res --last
            ["res", str(good_run), "--last", "bogus", "--json"],
            ["res", str(good_run), "--last", "bogus", "--jsonl"],
            # Empty runs dir for show / diff / methods
            ["show", "--dir", str(empty_dir), "--json"],
            ["diff", "--dir", str(empty_dir), "--json"],
            ["methods", "--dir", str(empty_dir), "--json"],
            ["methods", "--all", "--dir", str(empty_dir), "--jsonl"],
        ]

        for argv in exit_1_cases:
            res = _run_cli(tmp_path, *argv)
            assert res.returncode == 1, f"Expected exit 1 for {argv}, got {res.returncode}: stderr={res.stderr!r}"
            assert res.stdout == "", f"Expected empty stdout on error for {argv}, got {res.stdout!r}"
            assert res.stderr.strip(), f"Expected error message on stderr for {argv}"

    def test_exit_code_2_matrix(self, tmp_path: Path):
        runs_dir = tmp_path / "runs"
        dir_a = _write_run(runs_dir, "pubrun-a", manifest=_sample_manifest("aaaa1111"))
        dir_b = _write_run(runs_dir, "pubrun-b", manifest=_sample_manifest("bbbb2222"))

        exit_2_cases = [
            # --json --jsonl mutual exclusion across all 7 read commands + aliases + sub-modes
            ["status", "--dir", str(runs_dir), "--json", "--jsonl"],
            ["status", "--all-roots", "--json", "--jsonl"],
            ["show", str(dir_a), "--json", "--jsonl"],
            ["show", "config", "--json", "--jsonl"],
            ["show", "default", "config", "--json", "--jsonl"],
            ["show", "run", "config", str(dir_a), "--json", "--jsonl"],
            ["report", str(dir_a), "--json", "--jsonl"],
            ["inspect", str(dir_a), "--json", "--jsonl"],
            ["diff", str(dir_a), str(dir_b), "--json", "--jsonl"],
            ["methods", str(dir_a), "--json", "--jsonl"],
            ["methods", "--all", str(dir_a), "--json", "--jsonl"],
            ["roots", "--json", "--jsonl"],
            ["roots", "list", "--json", "--jsonl"],
            ["res", str(dir_a), "--json", "--jsonl"],
            ["resources", str(dir_a), "--json", "--jsonl"],
            ["cpu", str(dir_a), "--json", "--jsonl"],
            ["mem", str(dir_a), "--json", "--jsonl"],
            # Command-specific flag/argument conflicts
            ["diff", str(dir_a), str(dir_b), "--json", "--export"],
            ["diff", str(dir_a), str(dir_b), "--jsonl", "--export"],
            ["roots", "--json", "add", str(runs_dir)],
            ["roots", "--jsonl", "remove", str(runs_dir)],
            ["roots", "--json", "prune"],
            ["show", str(dir_a), "bogus_section", "--json"],
            ["show", str(dir_a), "bogus_section", "--jsonl"],
            ["show", "logs", "env", "--json"],
            ["status", "--all-roots", "--dir", str(runs_dir), "--json"],
            ["status", "--job", "1", "1", "--json"],
        ]

        for argv in exit_2_cases:
            res = _run_cli(tmp_path, *argv)
            assert res.returncode == 2, f"Expected exit 2 for {argv}, got {res.returncode}: stderr={res.stderr!r}"
            assert res.stdout == "", f"Expected empty stdout on exit 2 for {argv}, got {res.stdout!r}"
            assert res.stderr.strip(), f"Expected error message on stderr for {argv}"
