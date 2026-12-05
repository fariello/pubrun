"""Behavioral tests for the user-level run-root registry, `pubrun roots`, and `pubrun status --all-roots` (Spec 86faj-yaw73)."""
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

import pytest

from pubrun import __version__, roots
from pubrun.__main__ import main as cli_main
from pubrun.config import resolve_config, resolve_config_with_provenance
from pubrun.status import render_multi_root_short_list, render_roots_table, scan_runs


def _make_run_dir(root: Path, run_id: str, script: str, started_utc: float, exit_code: int = 0) -> Path:
    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(started_utc))
    rdir = root / f"pubrun-{script}-{ts}-12345-{run_id}"
    rdir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {"run_id": run_id, "script_name": script},
        "timing": {
            "started_at_utc": started_utc,
            "ended_at_utc": started_utc + 2.0,
            "workload_seconds": 2.0,
            "elapsed_seconds": 2.0,
        },
        "invocation": {
            "argv": [f"{script}.py"],
            "script": {"basename": f"{script}.py"},
        },
        "signals": {"exit_code": exit_code, "signals_received": []},
        "status": {"outcome": "completed" if exit_code == 0 else "failed"},
    }
    (rdir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return rdir


def _clean_subproc_env(state_dir: Path, config_dir: Path) -> dict:
    env = os.environ.copy()
    for k in (
        "PYTEST_CURRENT_TEST",
        "PUBRUN_REGISTER_ROOT",
        "PUBRUN_STATE_DIR",
        "PUBRUN_OUTPUT_DIR",
        "PUBRUN_IMPORT_MODE",
        "PUBRUN_AUTO_START",
        "PUBRUN_RUN_MODE_OVERRIDE",
        "PUBRUN_NO_CONFIG_WALK",
        "XDG_STATE_HOME",
        "LOCALAPPDATA",
    ):
        env.pop(k, None)
    env["PUBRUN_STATE_DIR"] = str(state_dir)
    env["XDG_CONFIG_HOME"] = str(config_dir)
    env["APPDATA"] = str(config_dir)
    env["NO_COLOR"] = "1"
    src_path = str(Path(__file__).resolve().parents[1] / "src")
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src_path}{os.pathsep}{existing}" if existing else src_path
    return env


class TestRootsRegistryStore:
    """Tests for src/pubrun/roots.py (86faj-yaw73 R-01, R-02, R-05, R-06)."""

    def test_state_dir_precedence_and_provenance(self, tmp_path, monkeypatch):
        monkeypatch.delenv("PUBRUN_STATE_DIR", raising=False)
        monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "xdg_state"))
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "win_local"))

        default_dir = roots.get_registry_dir()
        if sys.platform == "win32":
            assert default_dir == (tmp_path / "win_local" / "pubrun" / "roots")
        else:
            assert default_dir == (tmp_path / "xdg_state" / "pubrun" / "roots")

        # Empty/whitespace XDG_STATE_HOME / LOCALAPPDATA treated as unset
        monkeypatch.setenv("XDG_STATE_HOME", "   ")
        monkeypatch.setenv("LOCALAPPDATA", "   ")
        assert roots.get_registry_dir() == (Path(os.path.expanduser("~/.local/state")) / "pubrun" / "roots")

        # [registry].state_dir expands $VAR and overrides platform default
        monkeypatch.setenv("MY_STATE_BASE", str(tmp_path / "cfg_state"))
        (tmp_path / ".pubrun.toml").write_text(
            '[registry]\nstate_dir = "${MY_STATE_BASE}/nested"\n',
            encoding="utf-8",
        )
        cfg, prov = resolve_config_with_provenance()
        expected_cfg_state = tmp_path / "cfg_state" / "nested"
        assert Path(cfg["registry"]["state_dir"]) == expected_cfg_state
        assert prov["registry.state_dir"]["layer"] == "local"
        assert Path(prov["registry.state_dir"]["value"]) == expected_cfg_state
        assert roots.get_registry_dir(cfg) == expected_cfg_state / "roots"

        # PUBRUN_STATE_DIR overrides [registry].state_dir
        monkeypatch.setenv("PUBRUN_STATE_DIR", str(tmp_path / "env_state"))
        cfg2, prov2 = resolve_config_with_provenance()
        assert cfg2["registry"]["state_dir"] == str(tmp_path / "env_state")
        assert prov2["registry.state_dir"]["layer"] == "env"
        assert roots.get_registry_dir(cfg2) == (tmp_path / "env_state" / "roots")

    def test_register_root_markers_idempotency_and_permissions(self, tmp_path, monkeypatch):
        state_dir = tmp_path / "state"
        monkeypatch.setenv("PUBRUN_STATE_DIR", str(state_dir))
        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        monkeypatch.setattr(roots, "is_ephemeral_root", lambda _p: False)

        root_a = tmp_path / "proj_a" / "runs"
        root_b = tmp_path / "proj_b" / "runs"
        root_a.mkdir(parents=True)
        root_b.mkdir(parents=True)

        assert roots.register_root(root_a, source="auto") is True
        assert roots.register_root(root_b, source="auto") is True

        reg_dir = state_dir / "roots"
        files = sorted(p.name for p in reg_dir.iterdir())
        assert len(files) == 2
        assert all(name.endswith(".json") and len(name) == 21 for name in files)
        assert not any(name.endswith(".tmp") for name in files)

        if sys.platform != "win32":
            assert stat.S_IMODE(os.stat(reg_dir).st_mode) == 0o700

        canon_a = os.path.realpath(str(root_a))
        key_a = os.path.normcase(canon_a) if sys.platform == "win32" else canon_a
        marker_a = reg_dir / f"{hashlib.sha256(key_a.encode('utf-8')).hexdigest()[:16]}.json"
        assert marker_a.is_file()
        payload = json.loads(marker_a.read_text(encoding="utf-8"))
        assert payload["version"] == 1
        assert payload["path"] == canon_a
        assert isinstance(payload["registered_at_utc"], float)
        assert payload["source"] == "auto"
        assert isinstance(payload["hostname"], str)

        # Steady-state second auto-registration performs zero writes (mtime_ns unchanged)
        mtime_before = os.stat(marker_a).st_mtime_ns
        time.sleep(0.02)
        assert roots.register_root(root_a, source="auto") is False
        assert os.stat(marker_a).st_mtime_ns == mtime_before

        # Manual registration overwrites with source="manual"
        assert roots.register_root(root_a, source="manual") is True
        payload2 = json.loads(marker_a.read_text(encoding="utf-8"))
        assert payload2["source"] == "manual"

    def test_register_root_manual_expands_env_and_auto_preserves_literal_dollar(
        self, tmp_path, monkeypatch
    ):
        state_dir = tmp_path / "state"
        monkeypatch.setenv("PUBRUN_STATE_DIR", str(state_dir))
        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        monkeypatch.setattr(roots, "is_ephemeral_root", lambda _p: False)

        target = tmp_path / "expanded_runs"
        target.mkdir()
        monkeypatch.setenv("PUBRUN_TEST_ROOT", str(target))

        assert roots.register_root("$PUBRUN_TEST_ROOT", source="manual") is True
        listed = roots.list_roots()
        assert len(listed) == 1
        assert listed[0]["path"] == os.path.realpath(str(target))
        assert roots.remove_root("$PUBRUN_TEST_ROOT") is True
        assert roots.list_roots() == []

        literal_dir = tmp_path / "$PUBRUN_TEST_ROOT"
        literal_dir.mkdir()
        assert roots.register_root(literal_dir, source="auto") is True
        listed_auto = roots.list_roots()
        assert len(listed_auto) == 1
        assert listed_auto[0]["path"] == os.path.realpath(str(literal_dir))

    def test_register_root_refuses_blank_and_empty_expanded_paths(
        self, tmp_path, monkeypatch
    ):
        state_dir = tmp_path / "state"
        monkeypatch.setenv("PUBRUN_STATE_DIR", str(state_dir))
        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        monkeypatch.setattr(roots, "is_ephemeral_root", lambda _p: False)
        monkeypatch.setenv("PUBRUN_EMPTY_ROOT", "")

        for blank in ("", "   ", "$PUBRUN_EMPTY_ROOT"):
            with pytest.raises(ValueError):
                roots.register_root(blank, source="manual")

        assert roots.register_root("   ", source="auto") is False
        reg_dir = state_dir / "roots"
        assert not reg_dir.exists() or list(reg_dir.iterdir()) == []
        assert roots.list_roots() == []

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX non-UTF-8 surrogate path")
    def test_register_and_remove_root_reject_non_utf8_paths(
        self, tmp_path, monkeypatch
    ):
        state_dir = tmp_path / "state"
        monkeypatch.setenv("PUBRUN_STATE_DIR", str(state_dir))
        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        monkeypatch.setattr(roots, "is_ephemeral_root", lambda _p: False)

        good_root = tmp_path / "valid_runs"
        good_root.mkdir()
        assert roots.register_root(good_root, source="manual") is True

        bad = str(tmp_path / "runs") + "\udcff"
        with pytest.raises(ValueError, match="UTF-8"):
            roots.register_root(bad, source="manual")
        assert roots.register_root(bad, source="auto") is False
        assert roots.remove_root(bad) is False

        listed = roots.list_roots()
        assert len(listed) == 1
        assert listed[0]["path"] == os.path.realpath(str(good_root))

    def test_ephemeral_exclusion_component_based(self, tmp_path, monkeypatch):
        import tempfile

        monkeypatch.setenv("PYTEST_CURRENT_TEST", "test_x")
        assert roots.is_ephemeral_root("/project/lab/runs") is True

        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        assert roots.is_ephemeral_root(tmp_path / "runs") is True
        sys_tmp = tempfile.gettempdir()
        assert roots.is_ephemeral_root(Path(sys_tmp) / "my_runs") is True
        assert roots.is_ephemeral_root("/work/pytest-of-user/runs") is True
        # Sibling path sharing string prefix with tempdir must NOT be skipped
        sibling_tmp = Path(os.path.realpath(sys_tmp).rstrip("/\\") + "_project") / "runs"
        assert roots.is_ephemeral_root(sibling_tmp) is False
        if sys.platform != "win32":
            assert roots.is_ephemeral_root("/tmp/my_runs") is True
            assert roots.is_ephemeral_root("/var/tmp/my_runs") is True
            assert roots.is_ephemeral_root("/tmp_project/runs") is False

    def test_pubrun_register_root_bool_parsing_and_invalid_warning(self, monkeypatch, caplog):
        monkeypatch.setenv("PUBRUN_REGISTER_ROOT", "0")
        assert resolve_config()["registry"]["enabled"] is False

        monkeypatch.setenv("PUBRUN_REGISTER_ROOT", "YES")
        assert resolve_config()["registry"]["enabled"] is True

        monkeypatch.setenv("PUBRUN_REGISTER_ROOT", "maybe")
        with caplog.at_level("WARNING", logger="pubrun"):
            cfg = resolve_config()
        assert cfg["registry"]["enabled"] is True
        assert any("PUBRUN_REGISTER_ROOT" in rec.message for rec in caplog.records)

    def test_security_symlinks_malformed_and_relative_markers_ignored(self, tmp_path, monkeypatch):
        state_dir = tmp_path / "state"
        reg_dir = state_dir / "roots"
        reg_dir.mkdir(parents=True)
        monkeypatch.setenv("PUBRUN_STATE_DIR", str(state_dir))

        outside = tmp_path / "outside.json"
        outside.write_text(json.dumps({"version": 1, "path": str(tmp_path / "real")}), encoding="utf-8")
        (reg_dir / "bad_json.json").write_text("{broken", encoding="utf-8")
        (reg_dir / "not_obj.json").write_text("[1, 2]", encoding="utf-8")
        (reg_dir / "bad_ver.json").write_text(json.dumps({"version": 2, "path": str(tmp_path)}), encoding="utf-8")
        (reg_dir / "rel_path.json").write_text(json.dumps({"version": 1, "path": "relative/runs"}), encoding="utf-8")
        (reg_dir / "ignore.txt").write_text("hello", encoding="utf-8")
        (reg_dir / "subdir.json").mkdir()
        if sys.platform != "win32":
            os.symlink(outside, reg_dir / "symlinked.json")

        valid = roots.list_roots()
        assert valid == []
        pruned = roots.prune_missing_roots(dry_run=False)
        assert pruned == []
        assert outside.exists()
        if sys.platform != "win32":
            assert (reg_dir / "symlinked.json").is_symlink()

    def test_unwritable_state_dir_fail_open_auto_vs_manual_error(self, tmp_path, monkeypatch, caplog):
        # Point state dir at a regular file so mkdir/write fails on all platforms
        blocker = tmp_path / "not_a_dir"
        blocker.write_text("x", encoding="utf-8")
        monkeypatch.setenv("PUBRUN_STATE_DIR", str(blocker))
        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        monkeypatch.setattr(roots, "is_ephemeral_root", lambda _p: False)

        target = tmp_path / "runs"
        target.mkdir()
        with caplog.at_level("DEBUG", logger="pubrun"):
            assert roots.register_root(target, source="auto") is False
        assert any("auto-register" in rec.message for rec in caplog.records)

        with pytest.raises(OSError):
            roots.register_root(target, source="manual")

    def test_startup_and_migration_auto_registration_in_subprocess(self, tmp_path):
        # Create two non-temp directories inside a unique per-test scratch folder
        # outside /tmp (cleaning up only this test's folder in finally).
        import shutil
        import uuid

        scratch_parent = Path(__file__).resolve().parents[1] / ".pytest_roots_probe"
        test_scratch = scratch_parent / f"probe_{os.getpid()}_{uuid.uuid4().hex[:8]}"
        test_scratch.mkdir(parents=True, exist_ok=True)
        run_root_1 = test_scratch / "root1"
        run_root_2 = test_scratch / "root2"
        state_dir = tmp_path / "state"
        cfg_dir = tmp_path / "cfg"
        try:
            run_root_1.mkdir(parents=True, exist_ok=True)
            run_root_2.mkdir(parents=True, exist_ok=True)
            env = _clean_subproc_env(state_dir, cfg_dir)

            # 1) Cold-start noauto does not import pubrun.roots
            cold_code = (
                "import sys, pubrun.noauto\n"
                "assert 'pubrun.roots' not in sys.modules\n"
            )
            p_cold = subprocess.run([sys.executable, "-c", cold_code], cwd=str(tmp_path), env=env, capture_output=True, text=True, timeout=30)
            assert p_cold.returncode == 0, p_cold.stderr

            # 2) Run 1 into root1 creates marker; Run 2 into root1 leaves mtime_ns unchanged;
            #    mid-run start(output_dir=root2) migrates and registers root2.
            run_code = (
                "import os, sys, pubrun.noauto as pubrun\n"
                "r = pubrun.start(output_dir=sys.argv[1])\n"
                "pubrun.stop()\n"
            )
            p1 = subprocess.run([sys.executable, "-c", run_code, str(run_root_1)], cwd=str(tmp_path), env=env, capture_output=True, text=True, timeout=30)
            assert p1.returncode == 0, p1.stderr

            reg_dir = state_dir / "roots"
            markers = list(reg_dir.glob("*.json"))
            assert len(markers) == 1
            mtime1 = os.stat(markers[0]).st_mtime_ns
            time.sleep(0.02)

            p2 = subprocess.run([sys.executable, "-c", run_code, str(run_root_1)], cwd=str(tmp_path), env=env, capture_output=True, text=True, timeout=30)
            assert p2.returncode == 0, p2.stderr
            assert os.stat(markers[0]).st_mtime_ns == mtime1

            # Mid-run migration to root2
            mig_code = (
                "import sys, pubrun.noauto as pubrun\n"
                "pubrun.start(output_dir=sys.argv[1])\n"
                "pubrun.start(output_dir=sys.argv[2])\n"
                "pubrun.stop()\n"
            )
            p3 = subprocess.run([sys.executable, "-c", mig_code, str(run_root_1), str(run_root_2)], cwd=str(tmp_path), env=env, capture_output=True, text=True, timeout=30)
            assert p3.returncode == 0, p3.stderr
            assert len(list(reg_dir.glob("*.json"))) == 2

            # PUBRUN_REGISTER_ROOT=0 skips registration for a fresh state dir
            state_off = tmp_path / "state_off"
            env_off = _clean_subproc_env(state_off, cfg_dir)
            env_off["PUBRUN_REGISTER_ROOT"] = "0"
            p4 = subprocess.run([sys.executable, "-c", run_code, str(run_root_1)], cwd=str(tmp_path), env=env_off, capture_output=True, text=True, timeout=30)
            assert p4.returncode == 0, p4.stderr
            assert not (state_off / "roots").exists()
        finally:
            shutil.rmtree(test_scratch, ignore_errors=True)
            try:
                scratch_parent.rmdir()
            except OSError:
                pass


class TestRootsCLIAndCrossRootStatus:
    """CLI tests for `pubrun roots` and `pubrun status --all-roots` (86faj-yaw73 AC-06..AC-12)."""

    def test_roots_cli_add_list_remove_prune_and_unreadable(self, tmp_path, monkeypatch, capsys):
        state_dir = tmp_path / "state"
        monkeypatch.setenv("PUBRUN_STATE_DIR", str(state_dir))
        monkeypatch.setenv("NO_COLOR", "1")

        # Empty registry
        cli_main(["pubrun", "roots"])
        out = capsys.readouterr().out
        assert "No registered run roots found" in out

        cli_main(["pubrun", "roots", "--json"])
        empty_payload = json.loads(capsys.readouterr().out)
        assert empty_payload["roots"] == []
        assert empty_payload["state_dir"].endswith("roots")

        # Add rejects nonexistent and regular file
        with pytest.raises(SystemExit) as exc:
            cli_main(["pubrun", "roots", "add", str(tmp_path / "does_not_exist")])
        assert exc.value.code == 1
        capsys.readouterr()

        f = tmp_path / "not_a_dir.txt"
        f.write_text("hi", encoding="utf-8")
        with pytest.raises(SystemExit) as exc:
            cli_main(["pubrun", "roots", "add", str(f)])
        assert exc.value.code == 1
        capsys.readouterr()

        # Create ok (older & newer), empty, missing, and unreadable roots
        r_old = tmp_path / "r_old"
        r_new = tmp_path / "r_new"
        r_empty = tmp_path / "r_empty"
        r_missing = tmp_path / "r_missing"
        for d in (r_old, r_new, r_empty, r_missing):
            d.mkdir()
        _make_run_dir(r_old, "aaaa1111", "old_job", 1700000100.0)
        _make_run_dir(r_new, "bbbb2222", "new_job", 1700000500.0)

        for d in (r_old, r_new, r_empty, r_missing):
            cli_main(["pubrun", "roots", "add", str(d)])
            capsys.readouterr()

        # Re-add is idempotent (exit 0)
        cli_main(["pubrun", "roots", "add", str(r_new)])
        capsys.readouterr()

        # Remove r_missing directory on disk so it becomes 'missing'
        r_missing.rmdir()

        # Optional unreadable root (POSIX non-root)
        r_unreadable = tmp_path / "r_unreadable"
        r_unreadable.mkdir()
        cli_main(["pubrun", "roots", "add", str(r_unreadable)])
        capsys.readouterr()
        test_unreadable = sys.platform != "win32" and os.geteuid() != 0
        if test_unreadable:
            os.chmod(r_unreadable, 0o000)

        try:
            # List JSON sorting: ok(new), ok(old), empty, [unreadable], missing
            cli_main(["pubrun", "roots", "list", "--json"])
            payload = json.loads(capsys.readouterr().out)
            items = payload["roots"]
            assert items[0]["path"] == os.path.realpath(str(r_new))
            assert items[0]["state"] == "ok"
            assert items[0]["run_count"] == 1
            assert items[1]["path"] == os.path.realpath(str(r_old))
            assert items[1]["state"] == "ok"
            states = [it["state"] for it in items]
            assert states[-1] == "missing"
            if test_unreadable:
                assert "unreadable" in states
                assert states.index("unreadable") < states.index("missing")

            # Human table + --utc
            cli_main(["pubrun", "roots", "--utc"])
            txt = capsys.readouterr().out
            assert "[MISSING]" in txt
            assert "Z" in txt
            assert "\033[2m" not in txt

            # Prune --dry-run changes nothing
            cli_main(["pubrun", "roots", "prune", "--dry-run"])
            dry_out = capsys.readouterr().out
            assert "Dry run" in dry_out
            assert str(r_missing.name) in dry_out
            assert len(roots.list_roots()) == 5

            # Prune without --yes refuses on non-TTY
            monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
            with pytest.raises(SystemExit) as exc:
                cli_main(["pubrun", "roots", "prune"])
            assert exc.value.code == 1
            capsys.readouterr()
            assert len(roots.list_roots()) == 5

            # Prune interactive cancel
            monkeypatch.setattr(sys.stdin, "isatty", lambda: True)
            monkeypatch.setattr("builtins.input", lambda _p: "n")
            cli_main(["pubrun", "roots", "prune"])
            assert "cancelled" in capsys.readouterr().out.lower()
            assert len(roots.list_roots()) == 5

            # Prune --yes removes ONLY missing (keeps ok, empty, and unreadable)
            cli_main(["pubrun", "roots", "prune", "--yes"])
            capsys.readouterr()
            remaining_paths = {e["path"] for e in roots.list_roots()}
            assert os.path.realpath(str(r_missing)) not in remaining_paths
            assert os.path.realpath(str(r_new)) in remaining_paths
            assert os.path.realpath(str(r_empty)) in remaining_paths
            if test_unreadable:
                assert os.path.realpath(str(r_unreadable)) in remaining_paths

            # Remove unregistered fails with exit 1
            with pytest.raises(SystemExit) as exc:
                cli_main(["pubrun", "roots", "remove", str(tmp_path / "never_added")])
            assert exc.value.code == 1
            capsys.readouterr()

            # Remove registered root leaves run directories untouched
            cli_main(["pubrun", "roots", "remove", str(r_old)])
            capsys.readouterr()
            expected_old = r_old / (
                f"pubrun-old_job-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime(1700000100.0))}-12345-aaaa1111"
            )
            assert expected_old.is_dir()
        finally:
            if test_unreadable:
                os.chmod(r_unreadable, 0o700)

    def test_status_all_roots_global_limit_json_and_fallback(self, tmp_path, monkeypatch, capsys):
        state_dir = tmp_path / "state"
        monkeypatch.setenv("PUBRUN_STATE_DIR", str(state_dir))
        monkeypatch.setenv("NO_COLOR", "1")

        root1 = tmp_path / "proj1" / "runs"
        root2 = tmp_path / "proj2" / "runs"
        root_missing = tmp_path / "expired_scratch"
        for d in (root1, root2, root_missing):
            d.mkdir(parents=True)

        _make_run_dir(root1, "1111aaaa", "alpha", 1700000100.0)
        _make_run_dir(root1, "2222bbbb", "beta", 1700000300.0)
        _make_run_dir(root2, "3333cccc", "gamma", 1700000200.0)
        _make_run_dir(root2, "4444dddd", "delta", 1700000400.0)

        for d in (root1, root2, root_missing):
            roots.register_root(d, source="manual")
        root_missing.rmdir()

        # --all-roots rejects --dir and positional RUN with exit 2
        with pytest.raises(SystemExit) as exc:
            cli_main(["pubrun", "status", "--all-roots", "--dir", str(root1)])
        assert exc.value.code == 2
        capsys.readouterr()

        with pytest.raises(SystemExit) as exc:
            cli_main(["pubrun", "status", "--all-roots", "1"])
        assert exc.value.code == 2
        capsys.readouterr()

        # --all is NOT bound to cross-root scanning (exit 2 unrecognized arg)
        with pytest.raises(SystemExit) as exc:
            cli_main(["pubrun", "status", "--all"])
        assert exc.value.code == 2
        capsys.readouterr()

        # --all-roots text output shows both roots, tip, and missing-root warning
        cli_main(["pubrun", "status", "--all-roots"])
        txt = capsys.readouterr().out
        assert "Root:" in txt
        assert "delta" in txt and "alpha" in txt
        assert "pubrun show --dir" in txt
        assert "pubrun roots prune" in txt
        assert "\033[2m" not in txt

        # Global -n 2 across all roots combined returns the 2 most recent overall (delta + beta)
        cli_main(["pubrun", "status", "--all-roots", "-n", "2", "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert payload["total_runs"] == 4
        assert payload["matched_runs"] == 2
        assert len(payload["runs"]) == 2
        returned_ids = {r["run_id"] for r in payload["runs"]}
        assert returned_ids == {"4444dddd", "2222bbbb"}
        assert all("root" in r for r in payload["runs"])
        assert any(rm["state"] == "missing" for rm in payload["roots"])

        # -n 0 returns 0 runs
        cli_main(["pubrun", "status", "--all-roots", "-n", "0", "--json"])
        zero_payload = json.loads(capsys.readouterr().out)
        assert zero_payload["matched_runs"] == 0
        assert zero_payload["runs"] == []

        # Text-only empty-local fallback: triggers on bare `pubrun status`
        cli_main(["pubrun", "status"])
        fb_out = capsys.readouterr().out
        assert "No local runs found" in fb_out
        assert "delta" in fb_out

        # Bare `pubrun status --json` NEVER falls back (stays strictly local)
        cli_main(["pubrun", "status", "--json"])
        local_json = json.loads(capsys.readouterr().out)
        assert local_json["schema_version"] == "1.0"
        assert local_json["pubrun_version"] == __version__
        assert local_json["total_runs"] == 0
        assert local_json["matched_runs"] == 0
        assert local_json["runs"] == []
        assert "roots" not in local_json

        # Explicit --dir suppresses fallback
        empty_local = tmp_path / "empty_dir"
        empty_local.mkdir()
        cli_main(["pubrun", "status", "--dir", str(empty_local)])
        assert "No runs found." in capsys.readouterr().out

        # Explicit PUBRUN_OUTPUT_DIR suppresses fallback
        monkeypatch.setenv("PUBRUN_OUTPUT_DIR", str(empty_local))
        cli_main(["pubrun", "status"])
        assert "No runs found." in capsys.readouterr().out
        monkeypatch.delenv("PUBRUN_OUTPUT_DIR")

        # [registry].fallback_on_empty = false suppresses fallback
        (tmp_path / ".pubrun.toml").write_text("[registry]\nfallback_on_empty = false\n", encoding="utf-8")
        cli_main(["pubrun", "status"])
        assert "No runs found." in capsys.readouterr().out

    def test_renderers_color_and_no_dim_escapes(self, tmp_path, monkeypatch):
        r1 = tmp_path / "r1"
        r1.mkdir()
        _make_run_dir(r1, "aaaa1111", "train", 1700000100.0)
        runs = scan_runs(str(r1), keep_manifest=False)

        for force_val in ("1", "0"):
            if force_val == "1":
                monkeypatch.delenv("NO_COLOR", raising=False)
                monkeypatch.setenv("FORCE_COLOR", "1")
            else:
                monkeypatch.delenv("FORCE_COLOR", raising=False)
                monkeypatch.setenv("NO_COLOR", "1")
            multi = render_multi_root_short_list([(r1, runs, runs)], [tmp_path / "gone"])
            table = render_roots_table(
                [
                    {"path": str(r1), "state": "ok", "run_count": 1, "latest_run_utc": 1700000100.0, "source": "auto"},
                    {"path": str(tmp_path / "gone"), "state": "missing", "run_count": None, "latest_run_utc": None, "source": "manual"},
                ]
            )
            assert "\033[2m" not in multi
            assert "\033[2m" not in table
            assert "Root:" in multi
            assert "[MISSING]" in table
