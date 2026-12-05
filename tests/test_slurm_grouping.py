"""Behavioral tests for Slurm array metadata capture, universal group_id, and grouped `pubrun status` (Spec 86duv-tig80)."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from typing import Any, Dict, Optional

import pytest

import pubrun.noauto as pubrun
from pubrun.__main__ import main as cli_main
from pubrun.capture.scheduler import get_scheduler_info
from pubrun.config import resolve_config
from pubrun.report.output import get_group_arrays_mode
from pubrun.status import (
    ArrayGroup,
    RunInfo,
    close_out_crashed_run,
    filter_runs,
    group_array_runs,
    render_inspect,
    render_short_list,
    render_verbose_list,
    scan_runs,
    sort_job_tasks,
)


def _write_slurm_run(
    root: Path,
    run_id: str,
    script: str,
    started_utc: float,
    *,
    outcome: str = "completed",
    exit_code: int = 0,
    elapsed: float = 5.0,
    commit: str = "abcdef1234567890",
    scheduler: Optional[Dict[str, Any]] = None,
    legacy_env_vars: Any = None,
    group_id: Optional[str] = None,
) -> Path:
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(started_utc))
    rdir = root / f"pubrun-{script}-{ts}-12345-{run_id}"
    rdir.mkdir(parents=True, exist_ok=True)
    run_sec: dict = {"run_id": run_id, "capture_state": {"status": "complete"}}
    if group_id:
        run_sec["group_id"] = group_id
    manifest: dict = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": run_sec,
        "timing": {
            "started_at_utc": started_utc,
            "ended_at_utc": started_utc + elapsed,
            "workload_seconds": elapsed,
            "elapsed_seconds": elapsed,
            "capture_state": {"status": "complete"},
        },
        "invocation": {
            "argv": [f"{script}.py"],
            "script": {"basename": f"{script}.py"},
            "capture_state": {"status": "complete"},
        },
        "git": {"commit": commit, "capture_state": {"status": "complete"}},
        "signals": {"exit_code": exit_code, "signals_received": [], "capture_state": {"status": "complete"}},
        "status": {"outcome": outcome, "capture_state": {"status": "complete"}},
    }
    if scheduler is not None:
        manifest["scheduler"] = scheduler
    if legacy_env_vars is not None:
        manifest["environment"] = {
            "variables": legacy_env_vars,
            "capture_state": {"status": "complete"},
        }
    (rdir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return rdir


class TestSchedulerCaptureAndCrashCloseout:
    """Tests for capture/scheduler.py, tracker.py, lock files, and crash closeout (86duv-tig80 AC-01..AC-03)."""

    def test_zero_subprocess_slurm_capture_redaction_and_non_slurm_none(self, monkeypatch):
        def _forbid(*args, **kwargs):
            raise AssertionError("get_scheduler_info must never spawn subprocesses")

        monkeypatch.setattr(subprocess, "run", _forbid)
        monkeypatch.setattr(subprocess, "Popen", _forbid)

        # Non-Slurm env -> None
        assert get_scheduler_info() is None

        # Full Slurm env + whitespace trimming + invalid task count ignored + job_name secret redacted
        monkeypatch.setenv("SLURM_JOB_ID", " 2352979_42 ")
        monkeypatch.setenv("SLURM_ARRAY_JOB_ID", "2352979")
        monkeypatch.setenv("SLURM_ARRAY_TASK_ID", "42")
        monkeypatch.setenv("SLURM_ARRAY_TASK_COUNT", "500")
        monkeypatch.setenv("SLURM_JOB_NAME", "rdl-step01A")
        monkeypatch.setenv("SLURM_JOB_PARTITION", "gpu")

        info = get_scheduler_info()
        assert info == {
            "kind": "slurm",
            "job_id": "2352979_42",
            "array_job_id": "2352979",
            "array_task_id": "42",
            "job_name": "rdl-step01A",
            "partition": "gpu",
            "array_task_count": 500,
            "capture_state": {"status": "complete"},
        }

        # Malformed or negative SLURM_ARRAY_TASK_COUNT omitted safely
        monkeypatch.setenv("SLURM_ARRAY_TASK_COUNT", "-5")
        info_neg = get_scheduler_info()
        assert info_neg is not None and "array_task_count" not in info_neg
        monkeypatch.setenv("SLURM_ARRAY_TASK_COUNT", "not-an-int")
        info_bad = get_scheduler_info()
        assert info_bad is not None and "array_task_count" not in info_bad

        # Secret token embedded in SLURM_JOB_NAME redacted when env_enabled=True
        monkeypatch.setenv("SLURM_JOB_NAME", "run-sk-1234567890abcdef1234567890abcdef")
        info_red = get_scheduler_info({"redaction": {"env_enabled": True}})
        assert info_red is not None
        assert "sk-1234567890abcdef" not in info_red["job_name"]
        assert "[REDACTED]" in info_red["job_name"]

    def test_tracker_lock_manifest_group_id_and_crashed_closeout(self, tmp_path, monkeypatch):
        monkeypatch.setenv("SLURM_JOB_ID", "2352979_7")
        monkeypatch.setenv("SLURM_ARRAY_JOB_ID", "2352979")
        monkeypatch.setenv("SLURM_ARRAY_TASK_ID", "7")
        monkeypatch.setenv("SLURM_JOB_NAME", "rdl-step01A")
        monkeypatch.setenv("PUBRUN_GROUP", "sweep-alpha")

        runs_dir = tmp_path / "runs"
        t = pubrun.start(output_dir=str(runs_dir))
        try:
            lock_data = json.loads((t.run_dir / ".pubrun.lock").read_text(encoding="utf-8"))
            assert lock_data["scheduler"]["kind"] == "slurm"
            assert lock_data["scheduler"]["array_job_id"] == "2352979"
            assert lock_data["scheduler"]["array_task_id"] == "7"
            assert lock_data["group_id"] == "sweep-alpha"
        finally:
            pubrun.stop()

        manifest = json.loads((t.run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["scheduler"]["array_job_id"] == "2352979"
        assert manifest["scheduler"]["capture_state"]["status"] == "complete"
        assert manifest["run"]["group_id"] == "sweep-alpha"

        # Crash closeout from lock-only directory preserves scheduler (partial) and group_id
        crashed_dir = runs_dir / "pubrun-train-20261128T100000Z-999999-deadbeef"
        crashed_dir.mkdir(parents=True)
        crashed_lock = {
            "pid": 999999,
            "started_at_utc": 1700000100.0,
            "script": "train",
            "run_id": "deadbeef",
            "hostname": "local-test-host",
            "scheduler": {
                "kind": "slurm",
                "job_id": "2352979_9",
                "array_job_id": "2352979",
                "array_task_id": "9",
                "job_name": "rdl-step01A",
            },
            "group_id": "sweep-alpha",
        }
        (crashed_dir / ".pubrun.lock").write_text(json.dumps(crashed_lock), encoding="utf-8")
        close_out_crashed_run(crashed_dir, crashed_lock)
        closed_m = json.loads((crashed_dir / "manifest.json").read_text(encoding="utf-8"))
        assert closed_m["status"]["outcome"] == "crashed"
        assert closed_m["scheduler"]["array_job_id"] == "2352979"
        assert closed_m["scheduler"]["capture_state"]["status"] == "partial"
        assert closed_m["run"]["group_id"] == "sweep-alpha"

    def test_legacy_environment_variables_list_dict_and_redacted_ignored(self, tmp_path):
        runs_dir = tmp_path / "runs"
        # Canonical list format (from pubrun.capture.environment)
        _write_slurm_run(
            runs_dir,
            "list0001",
            "step1",
            1700000100.0,
            legacy_env_vars=[
                {"name": "SLURM_ARRAY_JOB_ID", "value": {"representation": "plain", "value": "88001"}, "source": "process"},
                {"name": "SLURM_ARRAY_TASK_ID", "value": {"representation": "plain", "value": "3"}, "source": "process"},
                {"name": "SLURM_JOB_NAME", "value": {"representation": "redacted"}, "source": "process"},
            ],
        )
        # Dict fallback format
        _write_slurm_run(
            runs_dir,
            "dict0002",
            "step1",
            1700000200.0,
            legacy_env_vars={
                "SLURM_ARRAY_JOB_ID": "88001",
                "SLURM_ARRAY_TASK_ID": {"representation": "plain", "value": "4"},
                "SLURM_JOB_NAME": {"representation": "hashed", "hash_algorithm": "sha256", "hash_value": "abc"},
            },
        )
        scanned = scan_runs(str(runs_dir), keep_manifest=False)
        assert len(scanned) == 2
        for r in scanned:
            assert r.scheduler_kind == "slurm"
            assert r.array_job_id == "88001"
            assert r.job_name is None  # redacted/hashed entries ignored
        items = group_array_runs(scanned, mode="auto")
        assert len(items) == 1 and isinstance(items[0], ArrayGroup)
        assert items[0].task_count == 2


class TestSlurmStatusGroupingAndDrillDown:
    """CLI and renderer tests for rollup rows, --group/--no-group, --job, and --json (86duv-tig80 AC-05..AC-09)."""

    def test_group_arrays_config_precedence_and_invalid_warning(self, tmp_path, monkeypatch, caplog):
        assert get_group_arrays_mode() == "auto"

        (tmp_path / ".pubrun.toml").write_text('[display]\ngroup_arrays = "never"\n', encoding="utf-8")
        assert get_group_arrays_mode() == "never"

        monkeypatch.setenv("PUBRUN_GROUP_ARRAYS", "always")
        assert get_group_arrays_mode() == "always"
        assert resolve_config()["display"]["group_arrays"] == "always"

        monkeypatch.setenv("PUBRUN_GROUP_ARRAYS", "bogus")
        with caplog.at_level("WARNING", logger="pubrun"):
            mode = get_group_arrays_mode()
        assert mode == "never"  # falls back to valid config layer
        assert any("PUBRUN_GROUP_ARRAYS" in rec.message for rec in caplog.records)

    def test_grouped_rollup_ascii_sanitization_last_flag_wins_and_json_limit(
        self, tmp_path, monkeypatch, capsys
    ):
        runs_dir = tmp_path / "runs"
        # 5 array tasks (3 ok, 1 failed exit=2, 1 crashed) + 2 older standalone runs
        for idx, (rid, tid, ts, outc, ec) in enumerate(
            [
                ("t0000001", "10", 1700000500.0, "completed", 0),
                ("t0000002", "2", 1700000490.0, "completed", 0),
                ("t0000003", "1", 1700000480.0, "completed", 0),
                ("t0000004", "3", 1700000470.0, "failed", 2),
                ("t0000005", "x", 1700000460.0, "crashed", None),
            ]
        ):
            _write_slurm_run(
                runs_dir,
                rid,
                "train",
                ts,
                outcome=outc,
                exit_code=ec,
                elapsed=float(10 + idx),
                scheduler={
                    "kind": "slurm",
                    "job_id": f"2352979_{tid}",
                    "array_job_id": "2352979",
                    "array_task_id": tid,
                    "job_name": "rdl\x1b[31m-step01A\x07",  # ANSI/control injection test
                    "capture_state": {"status": "complete"},
                },
            )
        _write_slurm_run(runs_dir, "solo0001", "eval", 1700000200.0)
        _write_slurm_run(runs_dir, "solo0002", "prep", 1700000100.0)

        monkeypatch.setenv("NO_COLOR", "1")
        monkeypatch.setenv("PUBRUN_ICONS", "never")

        # Default grouped text view: 1 rollup row + 2 standalone rows, ASCII status labels, ANSI stripped, <N>! EXIT
        cli_main(["pubrun", "status", "--dir", str(runs_dir)])
        out = capsys.readouterr().out
        assert "arr" in out
        assert "2352979" in out
        assert "3 ok" in out and "1 fail" in out and "1 crash" in out
        assert "1!" in out
        assert "\x1b[31m" not in out and "\x07" not in out and "\033[2m" not in out
        assert "\u2713" not in out  # PUBRUN_ICONS=never -> zero raw Unicode icons
        assert "pass --job 2352979" in out
        # Standalone solo0001 retains exact all_runs recency index 6 (after 5 newer array tasks)
        assert any(" 6  solo0001" in line or "  6  solo0001" in line for line in out.splitlines())

        # Last-flag-wins: --group --no-group -> flat; --no-group --group -> grouped
        cli_main(["pubrun", "status", "--dir", str(runs_dir), "--group", "--no-group"])
        flat_out = capsys.readouterr().out
        assert "pass --job 2352979" not in flat_out
        assert "t0000001" in flat_out and "t0000002" in flat_out

        cli_main(["pubrun", "status", "--dir", str(runs_dir), "--no-group", "--group"])
        grp_out = capsys.readouterr().out
        assert "arr" in grp_out and "pass --job 2352979" in grp_out

        # Grouped -n 2 --json (Spec 86duv-tig80 OQ-01):
        # 2 newest top-level items = 5-task array group + solo0001 -> matched_runs == 6, task_count == 5!
        cli_main(["pubrun", "status", "--dir", str(runs_dir), "-n", "2", "--json"])
        j_grp = json.loads(capsys.readouterr().out)
        assert j_grp["total_runs"] == 7
        assert j_grp["matched_runs"] == 6
        assert len(j_grp["runs"]) == 6
        assert len(j_grp["array_groups"]) == 1
        assert j_grp["array_groups"][0]["array_job_id"] == "2352979"
        assert j_grp["array_groups"][0]["task_count"] == 5
        # Non-Slurm standalone run omits 'scheduler'; Slurm run includes it
        solo_entry = next(r for r in j_grp["runs"] if r["run_id"] == "solo0001")
        assert "scheduler" not in solo_entry
        slurm_entry = next(r for r in j_grp["runs"] if r["run_id"] == "t0000001")
        assert slurm_entry["scheduler"]["array_job_id"] == "2352979"

        # -n 0 --json returns 0 runs and omits array_groups
        cli_main(["pubrun", "status", "--dir", str(runs_dir), "-n", "0", "--json"])
        j_zero = json.loads(capsys.readouterr().out)
        assert j_zero["matched_runs"] == 0 and j_zero["runs"] == [] and "array_groups" not in j_zero

        # --no-group -n 2 --json caps runs strictly to 2 and omits array_groups
        cli_main(["pubrun", "status", "--dir", str(runs_dir), "--no-group", "-n", "2", "--json"])
        j_flat = json.loads(capsys.readouterr().out)
        assert j_flat["matched_runs"] == 2 and len(j_flat["runs"]) == 2 and "array_groups" not in j_flat

        # --job 2352979 drill-down: numeric TASK sort (1, 2, 3, 10, then non-numeric 'x')
        cli_main(["pubrun", "status", "--dir", str(runs_dir), "--job", "2352979"])
        drill_out = capsys.readouterr().out
        assert "TASK" in drill_out
        assert "Job 2352979" in drill_out
        pos_1 = drill_out.index("t0000003")  # task 1
        pos_2 = drill_out.index("t0000002")  # task 2
        pos_3 = drill_out.index("t0000004")  # task 3
        pos_10 = drill_out.index("t0000001")  # task 10
        pos_x = drill_out.index("t0000005")  # non-numeric task 'x'
        assert pos_1 < pos_2 < pos_3 < pos_10 < pos_x

        # --job 2352979 -s failed composes filters
        cli_main(["pubrun", "status", "--dir", str(runs_dir), "--job", "2352979", "-s", "failed", "--json"])
        j_fail = json.loads(capsys.readouterr().out)
        assert j_fail["matched_runs"] == 1
        assert j_fail["runs"][0]["run_id"] == "t0000004"
        assert "array_groups" not in j_fail

        # Unknown --job prints clear zero-match message and exits 0
        cli_main(["pubrun", "status", "--dir", str(runs_dir), "--job", "999999"])
        assert "0 of 7 runs matched job '999999'." in capsys.readouterr().out

        # --job combined with positional RUN exits 2
        with pytest.raises(SystemExit) as exc:
            cli_main(["pubrun", "status", "--dir", str(runs_dir), "--job", "2352979", "1"])
        assert exc.value.code == 2
        capsys.readouterr()

        # -v and single-run inspect print Scheduler: detail line
        cli_main(["pubrun", "status", "--dir", str(runs_dir), "-v"])
        v_out = capsys.readouterr().out
        assert "Scheduler:" in v_out and "array=2352979" in v_out

        cli_main(["pubrun", "status", "--dir", str(runs_dir), "t0000001"])
        insp_out = capsys.readouterr().out
        assert "Scheduler:" in insp_out and "array=2352979[10]" in insp_out

    def test_universal_group_id_rollup_and_drill_down(self, tmp_path, monkeypatch, capsys):
        runs_dir = tmp_path / "runs"
        _write_slurm_run(runs_dir, "g0000001", "sweep", 1700000200.0, group_id="lr-grid")
        _write_slurm_run(runs_dir, "g0000002", "sweep", 1700000100.0, group_id="lr-grid")
        monkeypatch.setenv("NO_COLOR", "1")
        monkeypatch.setenv("PUBRUN_ICONS", "never")

        cli_main(["pubrun", "status", "--dir", str(runs_dir)])
        out = capsys.readouterr().out
        assert "arr" in out and "lr-grid" in out and "2 tasks" in out

        cli_main(["pubrun", "status", "--dir", str(runs_dir), "--job", "lr-grid", "--json"])
        j = json.loads(capsys.readouterr().out)
        assert j["matched_runs"] == 2
        assert all(r["group_id"] == "lr-grid" for r in j["runs"])
