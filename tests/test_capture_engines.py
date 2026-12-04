"""Tests for capture engines: environment, host, process, python_runtime, packages, git."""
import os
import sys
import pytest
from unittest.mock import patch, MagicMock

from pubrun.capture.environment import get_environment
from pubrun.capture.host import get_host
from pubrun.capture.process import get_process_info
from pubrun.capture.python_runtime import get_python_runtime
from pubrun.capture.packages import get_packages
from pubrun.capture.git import get_git


# ---------------------------------------------------------------------------
# Environment
# ---------------------------------------------------------------------------
class TestEnvironment:

    def test_returns_correct_structure(self):
        config = {"capture": {"environment": {"mode": "filtered"}}}
        result = get_environment(config)
        assert "mode" in result
        assert "variables" in result
        assert "capture_state" in result
        assert result["capture_state"]["status"] == "complete"

    def test_variables_are_sorted_by_name(self):
        config = {"capture": {"environment": {"mode": "full"}}}
        result = get_environment(config)
        names = [v["name"] for v in result["variables"]]
        assert names == sorted(names)

    def test_each_variable_has_schema_keys(self):
        config = {"capture": {"environment": {"mode": "filtered"}}}
        result = get_environment(config)
        for var in result["variables"]:
            assert "name" in var
            assert "value" in var
            assert "source" in var
            assert isinstance(var["value"], dict)
            assert "representation" in var["value"]

    def test_suppressed_when_off(self):
        config = {"capture": {"environment": {"mode": "off"}}}
        result = get_environment(config)
        assert result["capture_state"]["status"] == "suppressed"
        assert "variables" not in result

    def test_redacts_secrets(self):
        config = {"capture": {"environment": {"mode": "filtered"}}}
        with patch.dict(os.environ, {"TEST_API_TOKEN": "sk-live-xxx"}, clear=False):
            result = get_environment(config)
        by_name = {v["name"]: v for v in result["variables"]}
        assert "TEST_API_TOKEN" in by_name
        assert by_name["TEST_API_TOKEN"]["value"]["representation"] == "redacted"
        assert "value" not in by_name["TEST_API_TOKEN"]["value"]

    def test_redaction_disabled_via_config(self):
        config = {
            "capture": {"environment": {"mode": "filtered"}},
            "redaction": {"env_enabled": False}
        }
        with patch.dict(os.environ, {"TEST_API_TOKEN": "visible"}, clear=False):
            result = get_environment(config)
        by_name = {v["name"]: v for v in result["variables"]}
        assert "TEST_API_TOKEN" in by_name
        assert by_name["TEST_API_TOKEN"]["value"]["representation"] == "plain"
        assert by_name["TEST_API_TOKEN"]["value"]["value"] == "visible"


# ---------------------------------------------------------------------------
# Host
# ---------------------------------------------------------------------------
class TestHost:

    def test_returns_correct_structure(self):
        result = get_host({})
        assert "os_name" in result
        assert "os_version" in result
        assert "hostname" in result
        assert result["capture_state"]["status"] == "complete"

    def test_os_name_is_string(self):
        result = get_host({})
        assert isinstance(result["os_name"], str)
        assert len(result["os_name"]) > 0

    def test_suppressed_when_disabled(self):
        config = {"capture": {"host": {"enabled": False}}}
        result = get_host(config)
        assert result["capture_state"]["status"] == "suppressed"
        assert "os_name" not in result


# ---------------------------------------------------------------------------
# Process
# ---------------------------------------------------------------------------
class TestProcess:

    def test_returns_correct_structure(self):
        result = get_process_info({})
        assert "pid" in result
        assert "ppid" in result
        assert "user" in result
        assert result["capture_state"]["status"] == "complete"

    def test_pid_is_current(self):
        result = get_process_info({})
        assert result["pid"] == os.getpid()

    def test_user_has_schema_keys(self):
        result = get_process_info({})
        user = result["user"]
        assert "username" in user
        assert "uid" in user
        assert "gid" in user
        assert user["username"]["representation"] == "plain"

    def test_uid_gid_are_integers_on_unix(self):
        result = get_process_info({})
        if hasattr(os, "getuid"):
            assert isinstance(result["user"]["uid"], int)
            assert isinstance(result["user"]["gid"], int)


# ---------------------------------------------------------------------------
# Python Runtime
# ---------------------------------------------------------------------------
class TestPythonRuntime:

    def test_returns_correct_structure(self):
        result = get_python_runtime({})
        assert "executable" in result
        assert "version" in result
        assert "implementation" in result
        assert "prefix" in result
        assert "sys_path" in result
        assert result["capture_state"]["status"] == "complete"

    def test_executable_matches_current(self):
        result = get_python_runtime({})
        assert result["executable"] == sys.executable

    def test_version_is_current(self):
        result = get_python_runtime({})
        assert result["version"] == sys.version

    def test_implementation_is_cpython(self):
        result = get_python_runtime({})
        assert result["implementation"] == "cpython"

    def test_sys_path_is_list(self):
        result = get_python_runtime({})
        assert isinstance(result["sys_path"], list)


# ---------------------------------------------------------------------------
# Packages
# ---------------------------------------------------------------------------
class TestPackages:

    def test_returns_correct_structure(self):
        config = {"capture": {"packages": {"mode": "imported-only"}}}
        result = get_packages(config)
        assert "mode" in result
        assert "records" in result
        assert result["capture_state"]["status"] == "complete"

    def test_records_sorted_by_name(self):
        config = {"capture": {"packages": {"mode": "imported-only"}}}
        result = get_packages(config)
        names = [r["name"].lower() for r in result["records"]]
        assert names == sorted(names)

    def test_each_record_has_schema_keys(self):
        config = {"capture": {"packages": {"mode": "imported-only"}}}
        result = get_packages(config)
        for rec in result["records"]:
            assert "name" in rec
            assert "version" in rec

    def test_suppressed_when_off(self):
        config = {"capture": {"packages": {"mode": "off"}}}
        result = get_packages(config)
        assert result["capture_state"]["status"] == "suppressed"
        assert "records" not in result

    def test_full_environment_returns_more(self):
        config_imported = {"capture": {"packages": {"mode": "imported-only"}}}
        config_full = {"capture": {"packages": {"mode": "full-environment"}}}
        imported = get_packages(config_imported)
        full = get_packages(config_full)
        # Full env should capture at least as many as imported-only
        assert len(full["records"]) >= len(imported["records"])

    def test_detects_pubrun_itself(self):
        config = {"capture": {"packages": {"mode": "imported-only"}}}
        result = get_packages(config)
        names = [r["name"].lower() for r in result["records"]]
        assert "pubrun" in names

    def test_default_mode_is_imported_only(self):
        result = get_packages({})
        assert result["mode"] == "imported-only"
        assert "records" in result

    def test_top_level_installed_is_subset_of_full_environment(self):
        top = get_packages({"capture": {"packages": {"mode": "top-level-installed"}}})
        full = get_packages({"capture": {"packages": {"mode": "full-environment"}}})
        assert top["mode"] == "top-level-installed"
        top_names = {r["name"].lower() for r in top["records"]}
        full_names = {r["name"].lower() for r in full["records"]}
        assert top_names.issubset(full_names)


# ---------------------------------------------------------------------------
# Git
# ---------------------------------------------------------------------------
class TestGit:

    @pytest.fixture
    def git_repo(self, tmp_path, monkeypatch):
        import subprocess
        repo = tmp_path / "repo"
        repo.mkdir()
        subprocess.run(
            ["git", "init"],
            cwd=repo, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        (repo / "README.txt").write_text("init\n", encoding="utf-8")
        subprocess.run(
            ["git", "add", "README.txt"],
            cwd=repo, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        subprocess.run(
            [
                "git",
                "-c", "user.email=test@example.com",
                "-c", "user.name=Test User",
                "-c", "commit.gpgsign=false",
                "commit", "-m", "initial commit",
            ],
            cwd=repo, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        monkeypatch.chdir(repo)
        return repo

    def test_returns_correct_structure(self):
        result = get_git({})
        assert "capture_state" in result

    def test_has_commit_when_in_repo(self, git_repo):
        """In a real git repository, git capture returns a 40-character commit SHA."""
        result = get_git({})
        assert result["capture_state"]["status"] == "complete"
        assert "commit" in result
        assert isinstance(result["commit"], str)
        assert len(result["commit"]) == 40  # Full SHA-1

    def test_has_branch(self, git_repo):
        result = get_git({})
        assert result["capture_state"]["status"] == "complete"
        assert "branch" in result
        assert isinstance(result["branch"], str)
        assert len(result["branch"]) > 0

    def test_has_dirty(self, git_repo):
        result = get_git({})
        assert result["capture_state"]["status"] == "complete"
        assert result["dirty"] is False

        (git_repo / "untracked.txt").write_text("dirty\n", encoding="utf-8")
        dirty_result = get_git({})
        assert dirty_result["capture_state"]["status"] == "complete"
        assert dirty_result["dirty"] is True

    def test_git_capture_redaction_token(self):
        """Test that git capture redacts token in remote url."""
        def mock_run(args, **kwargs):
            cmd = args
            if "--show-toplevel" in cmd:
                return MagicMock(returncode=0, stdout="/some/path")
            elif "--abbrev-ref" in cmd:
                return MagicMock(returncode=0, stdout="main")
            elif "HEAD" in cmd:
                return MagicMock(returncode=0, stdout="a"*40)
            elif "status" in cmd:
                return MagicMock(returncode=0, stdout="")
            elif "remote" in cmd and "get-url" in cmd:
                return MagicMock(returncode=0, stdout="https://mytoken@github.com/user/repo.git\n")
            return MagicMock(returncode=1)

        with patch("subprocess.run", side_effect=mock_run):
            result = get_git({})
            assert result["capture_state"]["status"] == "complete"
            assert result["commit"] == "a"*40
            assert result["branch"] == "main"
            assert result["dirty"] is False
            assert result["remote_url"] == {
                "representation": "plain",
                "value": "https://[REDACTED]@github.com/user/repo.git"
            }

    def test_git_capture_redaction_password(self):
        """Test that git capture redacts password in remote url."""
        def mock_run(args, **kwargs):
            cmd = args
            if "--show-toplevel" in cmd:
                return MagicMock(returncode=0, stdout="/some/path")
            elif "--abbrev-ref" in cmd:
                return MagicMock(returncode=0, stdout="main")
            elif "HEAD" in cmd:
                return MagicMock(returncode=0, stdout="a"*40)
            elif "status" in cmd:
                return MagicMock(returncode=0, stdout="")
            elif "remote" in cmd and "get-url" in cmd:
                return MagicMock(returncode=0, stdout="https://user:password@github.com/user/repo.git\n")
            return MagicMock(returncode=1)

        with patch("subprocess.run", side_effect=mock_run):
            result = get_git({})
            assert result["capture_state"]["status"] == "complete"
            assert result["remote_url"] == {
                "representation": "plain",
                "value": "https://user:[REDACTED]@github.com/user/repo.git"
            }

    def test_no_crash_outside_git_repo(self, tmp_path, monkeypatch):
        """Simulate running outside a git repo and verify single git subprocess spawn."""
        import subprocess
        monkeypatch.chdir(tmp_path)
        calls = []
        real_run = subprocess.run

        def spy_run(args, *a, **kw):
            calls.append(list(args))
            return real_run(args, *a, **kw)

        monkeypatch.setattr(subprocess, "run", spy_run)
        result = get_git({})
        assert result["capture_state"]["status"] == "unavailable"
        assert len(calls) == 1

    def test_combined_rev_parse_reduces_spawns_on_real_repo(self, tmp_path, monkeypatch):
        """Normal git repository uses combined rev-parse (3 spawns total, 2 without dirty check)."""
        import subprocess
        repo = tmp_path / "repo"
        repo.mkdir()
        subprocess.run(["git", "init"], cwd=repo, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=repo, check=True)
        (repo / "hello.txt").write_text("hi\n", encoding="utf-8")
        subprocess.run(["git", "add", "hello.txt"], cwd=repo, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=repo, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        monkeypatch.chdir(repo)

        calls = []
        real_run = subprocess.run

        def spy_run(args, *a, **kw):
            calls.append(list(args))
            return real_run(args, *a, **kw)

        monkeypatch.setattr(subprocess, "run", spy_run)
        result = get_git({"capture": {"git": {"enabled": True, "check_dirty": True}}})
        assert result["capture_state"]["status"] == "complete"
        assert len(result["commit"]) == 40
        assert result["dirty"] is False
        assert len(calls) == 3
        assert calls[0] == ["git", "rev-parse", "--show-toplevel", "HEAD", "--abbrev-ref", "HEAD"]

        calls.clear()
        result_no_dirty = get_git({"capture": {"git": {"enabled": True, "check_dirty": False}}})
        assert result_no_dirty["capture_state"]["status"] == "complete"
        assert result_no_dirty["dirty"] is None
        assert len(calls) == 2

    def test_unborn_head_empty_repo_handled_cleanly(self, tmp_path, monkeypatch):
        """Empty git repo with unborn HEAD returns repo_root, null commit/branch, complete state."""
        import subprocess
        repo = tmp_path / "empty_repo"
        repo.mkdir()
        subprocess.run(["git", "init"], cwd=repo, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        monkeypatch.chdir(repo)

        result = get_git({"capture": {"git": {"enabled": True}}})
        assert result["capture_state"]["status"] == "complete"
        assert result["repo_root"] is not None
        assert result["commit"] is None
        assert result["branch"] is None

    def test_git_total_timeout_zero_skips_spawns_and_reports_timeout(self, monkeypatch):
        """total_timeout=0 exhausts budget before launching any git subprocess."""
        import subprocess
        calls = []

        def spy_run(args, *a, **kw):
            calls.append(args)
            return MagicMock(returncode=0, stdout="", stderr="")

        monkeypatch.setattr(subprocess, "run", spy_run)
        result = get_git({"capture": {"git": {"enabled": True, "timeout": 5, "total_timeout": 0}}})
        assert result["capture_state"]["status"] == "timeout"
        assert calls == []

    def test_git_post_root_timeout_reports_partial_and_skips_remaining(self, monkeypatch):
        """When status --porcelain times out and exhausts total_timeout, report partial and skip remote."""
        import subprocess
        import pubrun.capture.git as git_mod

        now = [100.0]
        calls = []

        def fake_monotonic():
            return now[0]

        def fake_run(args, **kwargs):
            calls.append(list(args))
            if "rev-parse" in args:
                now[0] += 0.2
                return MagicMock(
                    returncode=0,
                    stdout="/repo/root\n" + ("a" * 40) + "\nmain\n",
                    stderr="",
                )
            if "status" in args:
                now[0] += 1.0
                raise subprocess.TimeoutExpired(cmd=args, timeout=kwargs.get("timeout", 1.0))
            return MagicMock(returncode=0, stdout="https://example.com/repo.git\n", stderr="")

        monkeypatch.setattr(git_mod.time, "monotonic", fake_monotonic)
        monkeypatch.setattr(git_mod.subprocess, "run", fake_run)

        result = get_git(
            {"capture": {"git": {"enabled": True, "timeout": 5, "total_timeout": 1.0}}}
        )
        assert result["capture_state"]["status"] == "partial"
        assert result["repo_root"] == "/repo/root"
        assert result["commit"] == "a" * 40
        assert result["branch"] == "main"
        assert result["dirty"] is None
        # remote get-url origin was skipped because budget was exhausted after status timeout
        assert len(calls) == 2

    def test_git_invalid_timeout_values_fall_back_safely(self, monkeypatch):
        """Non-finite, negative, or boolean timeout configs fall back safely without crashing."""
        import pubrun.capture.git as git_mod

        seen_timeouts = []

        def fake_run(args, **kwargs):
            seen_timeouts.append(kwargs.get("timeout"))
            return MagicMock(
                returncode=0,
                stdout="/repo\n" + ("b" * 40) + "\nmain\n",
                stderr="",
            )

        monkeypatch.setattr(git_mod.subprocess, "run", fake_run)
        result = get_git(
            {
                "capture": {
                    "git": {
                        "enabled": True,
                        "timeout": float("nan"),
                        "total_timeout": float("inf"),
                        "check_dirty": False,
                    }
                }
            }
        )
        assert result["capture_state"]["status"] == "complete"
        assert seen_timeouts
        assert all(0 < t <= 5.0 for t in seen_timeouts)

    def test_git_passes_utf8_and_lc_all_c_and_handles_non_ascii(self, monkeypatch):
        """git subprocess runs with UTF-8 decoding and LC_ALL=C for non-ASCII names and fast-exit."""
        import pubrun.capture.git as git_mod

        seen_kwargs = []

        def fake_run(args, **kwargs):
            seen_kwargs.append(kwargs)
            if "rev-parse" in args:
                return MagicMock(
                    returncode=0,
                    stdout="/proj/caf\u00e9\n" + ("c" * 40) + "\nfeat/na\u00efve-\u03b1\n",
                    stderr="",
                )
            if "status" in args:
                return MagicMock(returncode=0, stdout="", stderr="")
            return MagicMock(returncode=1, stdout="", stderr="")

        monkeypatch.setattr(git_mod.subprocess, "run", fake_run)
        result = get_git({"capture": {"git": {"enabled": True}}})
        assert result["capture_state"]["status"] == "complete"
        assert result["repo_root"] == "/proj/caf\u00e9"
        assert result["branch"] == "feat/na\u00efve-\u03b1"
        assert seen_kwargs
        for kw in seen_kwargs:
            assert kw.get("encoding") == "utf-8"
            assert kw.get("errors") == "replace"
            assert (kw.get("env") or {}).get("LC_ALL") == "C"
            assert (kw.get("env") or {}).get("GIT_OPTIONAL_LOCKS") == "0"

        # Verify fast-exit outside a repo uses LC_ALL=C even when caller env has a non-English locale.
        calls = []

        def fake_outside(args, **kwargs):
            calls.append((args, kwargs))
            return MagicMock(
                returncode=128,
                stdout="",
                stderr="fatal: not a git repository (or any of the parent directories): .git\n",
            )

        monkeypatch.setenv("LC_ALL", "de_DE.UTF-8")
        monkeypatch.setattr(git_mod.subprocess, "run", fake_outside)
        out = get_git({"capture": {"git": {"enabled": True}}})
        assert out["capture_state"]["status"] == "unavailable"
        assert len(calls) == 1
        assert calls[0][1]["env"]["LC_ALL"] == "C"

    def test_get_git_bypasses_active_subprocess_spy(self, git_repo, monkeypatch):
        """When SubprocessSpy is loaded and installed, get_git runs every git command with spy bypassed."""
        import subprocess
        import pubrun.capture.git as git_mod
        from pubrun.capture.subprocesses import SubprocessSpy, _spy_bypassed

        owner = object()
        assert SubprocessSpy.install(owner=owner) is True
        try:
            real_run = subprocess.run
            observed_bypass = []

            def wrapped_run(args, *a, **kw):
                observed_bypass.append(_spy_bypassed())
                return real_run(args, *a, **kw)

            monkeypatch.setattr(git_mod.subprocess, "run", wrapped_run)
            result = get_git({"capture": {"git": {"enabled": True}}})
            assert observed_bypass
            assert all(observed_bypass)
            assert _spy_bypassed() is False
            assert result["capture_state"]["status"] == "complete"
            assert SubprocessSpy.get_records() == []
        finally:
            SubprocessSpy.uninstall(owner=owner)

    def test_disable_spy_if_loaded_falls_back_when_sys_lacks_modules(self, monkeypatch):
        """_disable_spy_if_loaded uses _SYS_MODULES when pubrun.capture.git.sys has no modules attribute."""
        import types
        import pubrun.capture.git as git_mod
        from pubrun.capture.subprocesses import _spy_bypassed

        monkeypatch.setattr(git_mod, "sys", types.SimpleNamespace(platform="linux"))
        assert _spy_bypassed() is False
        with git_mod._disable_spy_if_loaded():
            assert _spy_bypassed() is True
        assert _spy_bypassed() is False

    def test_get_git_direct_does_not_load_subprocesses_module(self, git_repo):
        """Direct get_git in a fresh subprocess leaves pubrun.capture.subprocesses unloaded."""
        import json
        import pathlib
        import subprocess

        src_dir = pathlib.Path(__file__).resolve().parents[1] / "src"
        env = {
            k: v
            for k, v in os.environ.items()
            if k not in ("PUBRUN_AUTO_START", "PUBRUN_RUN_MODE_OVERRIDE")
        }
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{src_dir}{os.pathsep}{existing_pp}" if existing_pp else str(src_dir)
        env["PUBRUN_IMPORT_MODE"] = "minimal"

        script = """
import json, sys
import pubrun.capture.git as git_mod

loaded_before = "pubrun.capture.subprocesses" in sys.modules
result = git_mod.get_git({"capture": {"git": {"enabled": True}}})
loaded_after = "pubrun.capture.subprocesses" in sys.modules
print(json.dumps({
    "loaded_before": loaded_before,
    "loaded_after": loaded_after,
    "status": result["capture_state"]["status"],
    "commit": result.get("commit"),
}))
"""
        proc = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(git_repo),
            env=env,
        )
        assert proc.returncode == 0, f"stderr: {proc.stderr}"
        data = json.loads(proc.stdout.strip().splitlines()[-1])
        assert data["loaded_before"] is False
        assert data["status"] == "complete"
        assert isinstance(data["commit"], str) and len(data["commit"]) == 40
        assert data["loaded_after"] is False


# ---------------------------------------------------------------------------
# Filesystem live probing
# ---------------------------------------------------------------------------
class TestFilesystemLiveProbing:

    def test_probe_paths_live_uses_mount_point_when_first_path_uncreated(self, tmp_path):
        """BUG-E7: an uncreated first path sharing a mount point must not poison sibling probes."""
        from pubrun.capture.filesystem import probe_paths_live

        missing_results = tmp_path / "does-not-exist-yet"
        assert not missing_results.exists()

        fs_data = {
            "results_dir": {
                "path": str(missing_results),
                "mount_point": str(tmp_path),
                "fstype": "tmpfs",
                "is_network": False,
            },
            "install_dir": {
                "path": str(tmp_path),
                "mount_point": str(tmp_path),
                "fstype": "tmpfs",
                "is_network": False,
            },
            "capture_state": {"status": "complete"},
        }
        out = probe_paths_live(fs_data)
        assert out is fs_data
        for key in ("results_dir", "install_dir"):
            live = out[key]["live"]
            assert live["status"] == "complete", live
            assert isinstance(live["total_bytes"], int) and live["total_bytes"] > 0
            assert isinstance(live["free_bytes"], int) and live["free_bytes"] >= 0
            assert isinstance(live["avail_bytes"], int) and live["avail_bytes"] >= 0

    def test_probe_paths_live_falls_back_to_path_when_mount_point_absent(self, tmp_path):
        """When mount_point is absent or empty, probe_paths_live falls back to entry['path']."""
        from pubrun.capture.filesystem import probe_paths_live

        fs_data = {
            "fallback_only": {
                "path": str(tmp_path),
                "mount_point": "",
                "fstype": "tmpfs",
                "is_network": False,
            },
            "capture_state": {"status": "complete"},
        }
        out = probe_paths_live(fs_data)
        live = out["fallback_only"]["live"]
        assert live["status"] == "complete", live
        assert isinstance(live["total_bytes"], int) and live["total_bytes"] > 0


def test_scalar_false_capture_config_returns_suppressed():
    from pubrun.capture.hardware import get_hardware
    from pubrun.capture.host import get_host
    from pubrun.capture.process import get_process_info
    from pubrun.capture.python_runtime import get_python_runtime

    for fn, key in (
        (get_host, "host"),
        (get_process_info, "process"),
        (get_python_runtime, "python"),
        (get_hardware, "hardware"),
    ):
        assert fn({"capture": False})["capture_state"]["status"] == "suppressed"
        assert fn({"capture": {key: False}})["capture_state"]["status"] == "suppressed"
