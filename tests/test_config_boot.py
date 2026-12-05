"""Behavioral tests for boot-time upward project config discovery (Spec 33zuk-qeb71)."""
import os
import subprocess
import sys
from pathlib import Path

import pytest


def _clean_subprocess_env() -> dict:
    env = os.environ.copy()
    for key in (
        "PUBRUN_IMPORT_MODE",
        "PUBRUN_AUTO_START",
        "PUBRUN_RUN_MODE_OVERRIDE",
        "PUBRUN_IMPORT_CONFLICT",
        "PUBRUN_OUTPUT_DIR",
        "PUBRUN_NO_CONFIG_WALK",
    ):
        env.pop(key, None)
    src_path = str(Path(__file__).resolve().parents[1] / "src")
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src_path}{os.pathsep}{existing}" if existing else src_path
    return env


class TestBootUpwardConfigDiscovery:
    """Verify src/pubrun/_config_boot.py mirrors pubrun.config upward discovery."""

    def test_boot_honors_ancestor_mode_and_conflict_without_loading_core_or_config(self, tmp_path):
        proj = tmp_path / "project"
        deep = proj / "sub" / "deep"
        deep.mkdir(parents=True)
        (proj / ".pubrun.toml").write_text(
            '[imports]\nmode = "noauto"\non_conflict = "error"\n',
            encoding="utf-8",
        )

        # Importing pubrun honors ancestor noauto mode without loading pubrun.config or pubrun.tracker
        code = (
            "import sys, json\n"
            "import pubrun\n"
            "from pubrun._bootstrap import get_selected_mode\n"
            "from pubrun._config_boot import _read_local_toml_key\n"
            "print(json.dumps({\n"
            "  'mode': get_selected_mode(),\n"
            "  'active_run': pubrun.get_current_run() is not None,\n"
            "  'tracker_loaded': 'pubrun.tracker' in sys.modules,\n"
            "  'config_loaded': 'pubrun.config' in sys.modules,\n"
            "  'conflict': _read_local_toml_key('imports', 'on_conflict'),\n"
            "}))\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(deep),
            env=_clean_subprocess_env(),
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert proc.returncode == 0, proc.stderr
        import json
        payload = json.loads(proc.stdout.strip())
        assert payload["mode"] == "noauto"
        assert payload["active_run"] is False
        assert payload["tracker_loaded"] is False
        assert payload["config_loaded"] is False
        assert payload["conflict"] == "error"

    def test_boot_respects_git_boundary_and_no_config_walk(self, tmp_path):
        outer = tmp_path / "outer"
        repo = outer / "repo"
        sub = repo / "sub"
        sub.mkdir(parents=True)
        (outer / ".pubrun.toml").write_text('[imports]\nmode = "noauto"\n', encoding="utf-8")
        (repo / ".git").mkdir()

        code = (
            "from pubrun._config_boot import resolve_import_mode\n"
            "mode, src = resolve_import_mode()\n"
            "print(mode)\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(sub),
            env=_clean_subprocess_env(),
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert proc.returncode == 0, proc.stderr
        assert proc.stdout.strip() == "auto"

        # With .pubrun.toml inside repo, PUBRUN_NO_CONFIG_WALK=1 restricts to sub only
        (repo / ".pubrun.toml").write_text('[imports]\nmode = "noauto"\n', encoding="utf-8")
        env = _clean_subprocess_env()
        proc_walk = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(sub),
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert proc_walk.returncode == 0, proc_walk.stderr
        assert proc_walk.stdout.strip() == "noauto"

        env["PUBRUN_NO_CONFIG_WALK"] = "1"
        proc_nowalk = subprocess.run(
            [sys.executable, "-c", code],
            cwd=str(sub),
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert proc_nowalk.returncode == 0, proc_nowalk.stderr
        assert proc_nowalk.stdout.strip() == "auto"

    def test_end_to_end_tracked_run_and_status_from_subdirectory(self, tmp_path):
        proj = tmp_path / "project"
        deep = proj / "sub" / "deep"
        deep.mkdir(parents=True)
        (proj / ".pubrun.toml").write_text(
            '[core]\noutput_dir = "pubrun_out"\n',
            encoding="utf-8",
        )

        env = _clean_subprocess_env()
        env["XDG_CONFIG_HOME"] = str(tmp_path / "empty_cfg")
        env["NO_COLOR"] = "1"

        run_code = (
            "import pubrun\n"
            "r = pubrun.get_current_run()\n"
            "print(str(r.run_dir))\n"
            "pubrun.stop()\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", run_code],
            cwd=str(deep),
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert proc.returncode == 0, proc.stderr
        run_dir = Path(proc.stdout.strip())
        assert run_dir.parent.resolve() == (proj / "pubrun_out").resolve()
        assert not (deep / "pubrun_out").exists()

        # pubrun status from deep/ without --dir discovers the run in project/pubrun_out
        status_env = dict(env)
        status_env["COLUMNS"] = "120"
        status_proc = subprocess.run(
            [sys.executable, "-m", "pubrun", "status"],
            cwd=str(deep),
            env=status_env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert status_proc.returncode == 0, status_proc.stderr
        assert "1 runs" in status_proc.stdout
        assert "<python -c>" in status_proc.stdout
