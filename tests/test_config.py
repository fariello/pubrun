"""Tests for configuration resolution, file loading, and merge precedence."""
import logging
import os
import sys
import pytest
from pathlib import Path

from pubrun.config import (
    _deep_merge,
    load_default_config,
    load_local_config,
    load_user_config,
    resolve_config,
)


class TestDeepMerge:

    def test_basic_merge(self):
        a = {"core": {"profile": "default", "auto_start": False}, "events": {"enabled": False}}
        b = {"core": {"auto_start": True}, "console": {"capture_mode": "off"}}
        result = _deep_merge(a, b)
        assert result["core"]["profile"] == "default"
        assert result["core"]["auto_start"] is True
        assert result["events"]["enabled"] is False
        assert result["console"]["capture_mode"] == "off"

    def test_does_not_mutate_originals(self):
        a = {"core": {"profile": "default", "nested": {"x": 1}}}
        b = {"core": {"nested": {"y": 2}}}
        result = _deep_merge(a, b)
        # Original a should be untouched
        assert "y" not in a["core"]["nested"]
        # Result should have both
        assert result["core"]["nested"]["x"] == 1
        assert result["core"]["nested"]["y"] == 2

    def test_non_dict_overwrite(self):
        a = {"core": {"profile": "default"}}
        b = {"core": {"profile": "deep"}}
        result = _deep_merge(a, b)
        assert result["core"]["profile"] == "deep"

    def test_list_overwrite_not_append(self):
        a = {"items": [1, 2, 3]}
        b = {"items": [4, 5]}
        result = _deep_merge(a, b)
        assert result["items"] == [4, 5]

    def test_empty_dicts(self):
        assert _deep_merge({}, {}) == {}
        assert _deep_merge({"a": 1}, {}) == {"a": 1}
        assert _deep_merge({}, {"b": 2}) == {"b": 2}

    def test_deeply_nested(self):
        a = {"a": {"b": {"c": {"d": 1}}}}
        b = {"a": {"b": {"c": {"e": 2}}}}
        result = _deep_merge(a, b)
        assert result["a"]["b"]["c"]["d"] == 1
        assert result["a"]["b"]["c"]["e"] == 2


class TestLoadDefaultConfig:

    def test_returns_dict(self):
        conf = load_default_config()
        assert isinstance(conf, dict)

    def test_has_core_section(self):
        conf = load_default_config()
        assert "core" in conf
        assert conf["core"]["profile"] == "default"

    def test_has_capture_section(self):
        conf = load_default_config()
        assert "capture" in conf

    def test_has_redaction_section(self):
        conf = load_default_config()
        assert "redaction" in conf

    def test_has_events_section(self):
        conf = load_default_config()
        assert "events" in conf

    def test_has_console_section(self):
        conf = load_default_config()
        assert "console" in conf


class TestLoadUserConfig:

    def test_missing_user_config_returns_none(self, tmp_path, monkeypatch):
        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
        assert load_user_config() is None

    def test_valid_user_config_under_xdg(self, tmp_path, monkeypatch):
        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
        cfg_file = tmp_path / "pubrun" / "config.toml"
        cfg_file.parent.mkdir(parents=True)
        cfg_file.write_text(
            '[core]\nprofile = "deep"\n[events]\nenabled = true\n',
            encoding="utf-8",
        )
        result = load_user_config()
        assert result == {"core": {"profile": "deep"}, "events": {"enabled": True}}

    def test_malformed_user_config_returns_none_and_warns(self, tmp_path, monkeypatch, caplog):
        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
        cfg_file = tmp_path / "pubrun" / "config.toml"
        cfg_file.parent.mkdir(parents=True)
        cfg_file.write_text("[core\nprofile = = bad\n", encoding="utf-8")
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            result = load_user_config()
        assert result is None
        assert any("ignoring malformed config file" in r.getMessage() for r in caplog.records)

    def test_windows_appdata_user_config(self, tmp_path, monkeypatch):
        monkeypatch.setattr(sys, "platform", "win32")
        appdata = tmp_path / "appdata"
        monkeypatch.setenv("APPDATA", str(appdata))
        cfg_file = appdata / "pubrun" / "config.toml"
        cfg_file.parent.mkdir(parents=True)
        cfg_file.write_text('[core]\nprofile = "minimal"\n', encoding="utf-8")
        result = load_user_config()
        assert result == {"core": {"profile": "minimal"}}


class TestLoadLocalConfig:

    def test_no_local_config_returns_none(self, tmp_path):
        result = load_local_config(start_dir=tmp_path)
        assert result is None

    def test_pubrun_toml_discovered(self, tmp_path):
        config_file = tmp_path / ".pubrun.toml"
        config_file.write_text('[core]\nprofile = "deep"\n', encoding="utf-8")
        result = load_local_config(start_dir=tmp_path)
        assert result is not None
        assert result["core"]["profile"] == "deep"

    def test_deep_config_discovered(self, tmp_path):
        config_dir = tmp_path / ".config" / "pubrun"
        config_dir.mkdir(parents=True)
        config_file = config_dir / "config.toml"
        config_file.write_text('[events]\nenabled = true\n', encoding="utf-8")
        result = load_local_config(start_dir=tmp_path)
        assert result is not None
        assert result["events"]["enabled"] is True

    def test_pubrun_toml_overrides_deep_config(self, tmp_path):
        """When both exist, .pubrun.toml takes precedence (applied last)."""
        deep_dir = tmp_path / ".config" / "pubrun"
        deep_dir.mkdir(parents=True)
        (deep_dir / "config.toml").write_text('[core]\nprofile = "deep"\n', encoding="utf-8")
        (tmp_path / ".pubrun.toml").write_text('[core]\nprofile = "minimal"\n', encoding="utf-8")
        result = load_local_config(start_dir=tmp_path)
        assert result["core"]["profile"] == "minimal"

    def test_non_overlapping_keys_merge_from_both_files(self, tmp_path):
        """Non-overlapping sections from both files are merged together."""
        deep_dir = tmp_path / ".config" / "pubrun"
        deep_dir.mkdir(parents=True)
        # Deep config has [capture.resources]
        (deep_dir / "config.toml").write_text(
            '[capture.resources]\ndepth = "deep"\n',
            encoding="utf-8"
        )
        # .pubrun.toml has [events]
        (tmp_path / ".pubrun.toml").write_text(
            '[events]\nenabled = false\n',
            encoding="utf-8"
        )
        result = load_local_config(start_dir=tmp_path)
        # Both sections should be present
        assert result["capture"]["resources"]["depth"] == "deep"
        assert result["events"]["enabled"] is False


class TestResolveConfig:

    def test_defaults_present(self, monkeypatch):
        monkeypatch.setattr("pubrun.config.load_user_config", lambda: None)
        monkeypatch.setattr("pubrun.config.load_local_config", lambda start_dir=None: None)
        resolved = resolve_config()
        assert "core" in resolved
        assert "capture" in resolved

    def test_api_overrides_take_highest_precedence(self, monkeypatch):
        monkeypatch.setattr("pubrun.config.load_user_config", lambda: None)
        monkeypatch.setattr("pubrun.config.load_local_config", lambda start_dir=None: None)
        resolved = resolve_config({"core": {"profile": "deep"}})
        assert resolved["core"]["profile"] == "deep"

    def test_local_overrides_user(self, monkeypatch):
        monkeypatch.setattr("pubrun.config.load_user_config", lambda: {"core": {"profile": "user-pref"}})
        monkeypatch.setattr("pubrun.config.load_local_config", lambda start_dir=None: {"core": {"profile": "local-pref"}})
        resolved = resolve_config()
        assert resolved["core"]["profile"] == "local-pref"

    def test_user_overrides_defaults(self, monkeypatch):
        monkeypatch.setattr("pubrun.config.load_user_config", lambda: {"core": {"profile": "user-pref"}})
        monkeypatch.setattr("pubrun.config.load_local_config", lambda start_dir=None: None)
        resolved = resolve_config()
        assert resolved["core"]["profile"] == "user-pref"

    def test_preserves_unrelated_defaults(self, monkeypatch):
        monkeypatch.setattr("pubrun.config.load_user_config", lambda: None)
        monkeypatch.setattr("pubrun.config.load_local_config", lambda start_dir=None: None)
        resolved = resolve_config({"core": {"profile": "deep"}})
        # Console defaults should be preserved
        assert "capture_mode" in resolved.get("console", {})


class TestMetaRefEnvVar:

    def test_pubrun_meta_ref_sets_core_meta_ref(self, monkeypatch):
        monkeypatch.setenv("PUBRUN_META_REF", "parent_meta.json")
        monkeypatch.setattr("pubrun.config.load_user_config", lambda: None)
        monkeypatch.setattr("pubrun.config.load_local_config", lambda start_dir=None: None)
        resolved = resolve_config()
        assert resolved["core"]["meta_ref"] == "parent_meta.json"

    def test_pubrun_meta_ref_absent_means_none(self, monkeypatch):
        monkeypatch.delenv("PUBRUN_META_REF", raising=False)
        monkeypatch.setattr("pubrun.config.load_user_config", lambda: None)
        monkeypatch.setattr("pubrun.config.load_local_config", lambda start_dir=None: None)
        resolved = resolve_config()
        assert resolved["core"].get("meta_ref") is None

    def test_api_override_trumps_env_var(self, monkeypatch):
        monkeypatch.setenv("PUBRUN_META_REF", "env_meta.json")
        monkeypatch.setattr("pubrun.config.load_user_config", lambda: None)
        monkeypatch.setattr("pubrun.config.load_local_config", lambda start_dir=None: None)
        resolved = resolve_config({"core": {"meta_ref": "api_meta.json"}})
        assert resolved["core"]["meta_ref"] == "api_meta.json"

    def test_env_var_trumps_config_file(self, monkeypatch):
        monkeypatch.setenv("PUBRUN_META_REF", "env_meta.json")
        monkeypatch.setattr("pubrun.config.load_user_config", lambda: None)
        monkeypatch.setattr("pubrun.config.load_local_config", lambda start_dir=None: {"core": {"meta_ref": "local_meta.json"}})
        resolved = resolve_config()
        assert resolved["core"]["meta_ref"] == "env_meta.json"


class TestProfileEnvVar:

    def test_pubrun_profile_sets_core_profile(self, monkeypatch):
        monkeypatch.setenv("PUBRUN_PROFILE", "deep")
        monkeypatch.setattr("pubrun.config.load_user_config", lambda: None)
        monkeypatch.setattr("pubrun.config.load_local_config", lambda start_dir=None: None)
        resolved = resolve_config()
        assert resolved["core"]["profile"] == "deep"

    def test_pubrun_profile_absent_uses_default(self, monkeypatch):
        monkeypatch.delenv("PUBRUN_PROFILE", raising=False)
        monkeypatch.setattr("pubrun.config.load_user_config", lambda: None)
        monkeypatch.setattr("pubrun.config.load_local_config", lambda start_dir=None: None)
        resolved = resolve_config()
        assert resolved["core"]["profile"] == "default"

    def test_api_override_trumps_profile_env_var(self, monkeypatch):
        monkeypatch.setenv("PUBRUN_PROFILE", "minimal")
        monkeypatch.setattr("pubrun.config.load_user_config", lambda: None)
        monkeypatch.setattr("pubrun.config.load_local_config", lambda start_dir=None: None)
        resolved = resolve_config({"core": {"profile": "deep"}})
        assert resolved["core"]["profile"] == "deep"

    def test_profile_env_var_trumps_config_file(self, monkeypatch):
        monkeypatch.setenv("PUBRUN_PROFILE", "minimal")
        monkeypatch.setattr("pubrun.config.load_user_config", lambda: None)
        monkeypatch.setattr("pubrun.config.load_local_config", lambda start_dir=None: {"core": {"profile": "deep"}})
        resolved = resolve_config()
        assert resolved["core"]["profile"] == "minimal"


class TestKwargFlattening:
    """P6-R7/R8: Regression tests for convenience kwarg flattening."""

    def test_flat_profile_sets_core_profile(self):
        """P6-R8: start(profile='deep') correctly sets config['core']['profile']."""
        resolved = resolve_config({"profile": "deep"})
        assert resolved["core"]["profile"] == "deep"

    def test_flat_output_dir_sets_core_output_dir(self):
        """Flat output_dir kwarg is nested under core."""
        resolved = resolve_config({"output_dir": "/tmp/runs"})
        assert resolved["core"]["output_dir"] == "/tmp/runs"

    def test_flat_meta_ref_sets_core_meta_ref(self):
        """Flat meta_ref kwarg is nested under core."""
        resolved = resolve_config({"meta_ref": "meta.json"})
        assert resolved["core"]["meta_ref"] == "meta.json"

    def test_resolve_config_does_not_mutate_caller_dict(self):
        """P6-R7: resolve_config must not mutate the caller's overrides dict."""
        overrides = {"profile": "deep", "events": {"enabled": False}}
        original_keys = set(overrides.keys())
        resolve_config(overrides)
        # Caller's dict must be unchanged
        assert set(overrides.keys()) == original_keys
        assert overrides["profile"] == "deep"

    def test_nested_core_still_works(self):
        """Nested core dict syntax still works alongside flat kwargs."""
        resolved = resolve_config({"core": {"output_dir": "/x"}, "profile": "deep"})
        assert resolved["core"]["profile"] == "deep"
        assert resolved["core"]["output_dir"] == "/x"


class TestUpwardDiscoveryAndConfigRelativeOutputDir:
    """Behavioral tests for Spec 33zuk-qeb71 (upward discovery, boundaries, anchoring, VAR:-default)."""

    def test_upward_discovery_and_local_anchoring(self, tmp_path, monkeypatch):
        from pathlib import Path
        from pubrun.config import find_local_config_dir, resolve_config_with_provenance

        proj = tmp_path / "proj"
        deep = proj / "a" / "b"
        deep.mkdir(parents=True)
        (proj / ".config" / "pubrun").mkdir(parents=True)
        (proj / ".config" / "pubrun" / "config.toml").write_text(
            '[core]\noutput_dir = "from_dotconfig"\n[events]\nmax_tracked_events = 777\n',
            encoding="utf-8",
        )

        monkeypatch.chdir(deep)
        monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: deep))
        assert find_local_config_dir() == proj
        cfg, prov = resolve_config_with_provenance()
        assert cfg["core"]["output_dir"] == os.path.normpath(str(proj / "from_dotconfig"))
        assert prov["core.output_dir"]["layer"] == "local"
        assert prov["core.output_dir"]["value"] == cfg["core"]["output_dir"]
        assert cfg["events"]["max_tracked_events"] == 777

        # .pubrun.toml in same project dir wins over .config/pubrun/config.toml
        (proj / ".pubrun.toml").write_text('[core]\noutput_dir = "pubrun_out"\n', encoding="utf-8")
        cfg2 = resolve_config()
        assert cfg2["core"]["output_dir"] == os.path.normpath(str(proj / "pubrun_out"))
        assert cfg2["events"]["max_tracked_events"] == 777

        # Empty output_dir stays empty (CWD-relative ./runs)
        (proj / ".pubrun.toml").write_text('[core]\noutput_dir = ""\n', encoding="utf-8")
        assert resolve_config()["core"]["output_dir"] == ""

    def test_git_home_world_writable_mount_and_no_walk_boundaries(self, tmp_path, monkeypatch):
        import stat
        from pathlib import Path
        from pubrun.config import find_local_config_dir

        # .git directory boundary stops walk above repo root
        outer = tmp_path / "outer"
        repo = outer / "repo"
        sub = repo / "sub"
        sub.mkdir(parents=True)
        (outer / ".pubrun.toml").write_text('[core]\noutput_dir = "outer_runs"\n', encoding="utf-8")
        (repo / ".git").mkdir()

        monkeypatch.chdir(sub)
        monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: sub))
        assert find_local_config_dir() is None

        # .git file (worktree/submodule) also stops walk
        repo2 = outer / "repo_wt"
        sub2 = repo2 / "sub"
        sub2.mkdir(parents=True)
        (repo2 / ".git").write_text("gitdir: /somewhere\n", encoding="utf-8")
        assert find_local_config_dir(sub2) is None

        # PUBRUN_NO_CONFIG_WALK=1 restricts to start_dir only
        (repo / ".pubrun.toml").write_text('[core]\noutput_dir = "repo_runs"\n', encoding="utf-8")
        assert find_local_config_dir(sub) == repo
        monkeypatch.setenv("PUBRUN_NO_CONFIG_WALK", "1")
        assert find_local_config_dir(sub) is None
        assert find_local_config_dir(repo) == repo
        monkeypatch.delenv("PUBRUN_NO_CONFIG_WALK")

        # Home boundary: ~/.config/pubrun/config.toml is never treated as local,
        # and walk never climbs above Path.home().
        fake_home = outer / "home_user"
        home_sub = fake_home / "work"
        home_sub.mkdir(parents=True)
        (fake_home / ".config" / "pubrun").mkdir(parents=True)
        (fake_home / ".config" / "pubrun" / "config.toml").write_text(
            '[core]\noutput_dir = "./user_rel"\n', encoding="utf-8"
        )
        monkeypatch.setattr(Path, "home", classmethod(lambda cls: fake_home))
        assert find_local_config_dir(home_sub) is None
        assert find_local_config_dir(fake_home) is None

        # ~/.pubrun.toml IS local when inside home
        (fake_home / ".pubrun.toml").write_text('[events]\nenabled = false\n', encoding="utf-8")
        assert find_local_config_dir(home_sub) == fake_home

        # st_dev mount boundary stops walk
        real_stat = os.stat
        def fake_stat(p, *a, **kw):
            st = real_stat(p, *a, **kw)
            if Path(p) == repo:
                class _FakeSt:
                    st_dev = st.st_dev + 999
                    st_mode = st.st_mode
                return _FakeSt()
            return st
        monkeypatch.setattr(os, "stat", fake_stat)
        assert find_local_config_dir(sub) is None
        monkeypatch.setattr(os, "stat", real_stat)

        # POSIX world-writable ancestor (S_IWOTH) stops walk
        if sys.platform != "win32":
            def fake_ww_stat(p, *a, **kw):
                st = real_stat(p, *a, **kw)
                if Path(p) == repo:
                    class _WWSt:
                        st_dev = st.st_dev
                        st_mode = st.st_mode | stat.S_IWOTH
                    return _WWSt()
                return st
            monkeypatch.setattr(os, "stat", fake_ww_stat)
            assert find_local_config_dir(sub) is None

    def test_var_default_expansion_unexpanded_warning_and_layer_anchoring(
        self, tmp_path, monkeypatch, caplog
    ):
        import logging
        from pathlib import Path

        proj = tmp_path / "proj"
        sub = proj / "sub"
        sub.mkdir(parents=True)
        (proj / ".pubrun.toml").write_text(
            '[core]\noutput_dir = "${TEST_SCRATCH_VAR:-fallback_runs}/stage1"\n',
            encoding="utf-8",
        )
        monkeypatch.chdir(sub)
        monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: sub))
        monkeypatch.delenv("TEST_SCRATCH_VAR", raising=False)

        # Fallback relative path anchors to project root
        cfg = resolve_config()
        assert cfg["core"]["output_dir"] == os.path.normpath(str(proj / "fallback_runs" / "stage1"))

        # When env var IS set to an absolute path, uses env var value
        target_abs = str(tmp_path / "scratch_root")
        monkeypatch.setenv("TEST_SCRATCH_VAR", target_abs)
        assert Path(resolve_config()["core"]["output_dir"]) == Path(target_abs) / "stage1"

        # Unexpanded $VAR logs a warning
        (proj / ".pubrun.toml").write_text('[core]\noutput_dir = "$DEFINITELY_UNSET_XYZ/runs"\n', encoding="utf-8")
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            res = resolve_config()
        assert "$DEFINITELY_UNSET_XYZ" in res["core"]["output_dir"]
        assert any("unexpanded" in r.message.lower() for r in caplog.records)

        # User/env/api relative output_dir stays CWD-relative (not anchored to proj)
        monkeypatch.setenv("PUBRUN_OUTPUT_DIR", "./env_rel")
        assert resolve_config()["core"]["output_dir"] == "./env_rel"
        monkeypatch.delenv("PUBRUN_OUTPUT_DIR")
        assert resolve_config({"output_dir": "./api_rel"})["core"]["output_dir"] == "./api_rel"

    def test_inactive_policy_cache_invalidates_on_ancestor_config_change(self, tmp_path, monkeypatch):
        from pathlib import Path
        from pubrun import core as core_mod

        proj = tmp_path / "proj"
        sub = proj / "nested"
        sub.mkdir(parents=True)
        monkeypatch.chdir(sub)
        monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: sub))
        monkeypatch.delenv("PUBRUN_NO_CONFIG_WALK", raising=False)

        assert core_mod._inactive_policy() == "ignore"
        (proj / ".pubrun.toml").write_text('[events]\non_inactive_annotate = "warn"\n', encoding="utf-8")
        assert core_mod._inactive_policy() == "warn"
        monkeypatch.setenv("PUBRUN_NO_CONFIG_WALK", "1")
        assert core_mod._inactive_policy() == "ignore"

    def test_inactive_policy_fast_probe_invalidation_create_edit_delete_and_dual_file(
        self, tmp_path, monkeypatch
    ):
        from pathlib import Path
        from pubrun import core as core_mod

        proj = tmp_path / "proj"
        sub = proj / "sub"
        sub.mkdir(parents=True)
        monkeypatch.chdir(sub)
        monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: sub))
        monkeypatch.delenv("PUBRUN_NO_CONFIG_WALK", raising=False)

        # Start clean -> default "ignore"
        assert core_mod._inactive_policy() == "ignore"

        # Create, edit, and delete .pubrun.toml in CWD
        cwd_cfg = sub / ".pubrun.toml"
        cwd_cfg.write_text('[events]\non_inactive_annotate = "warn"\n', encoding="utf-8")
        assert core_mod._inactive_policy() == "warn"
        cwd_cfg.write_text('[events]\non_inactive_annotate = "error"\n', encoding="utf-8")
        assert core_mod._inactive_policy() == "error"
        cwd_cfg.unlink()
        assert core_mod._inactive_policy() == "ignore"

        # Create, edit, and delete .pubrun.toml in ancestor
        anc_cfg = proj / ".pubrun.toml"
        anc_cfg.write_text('[events]\non_inactive_annotate = "warn"\n', encoding="utf-8")
        assert core_mod._inactive_policy() == "warn"
        anc_cfg.write_text('[events]\non_inactive_annotate = "error"\n', encoding="utf-8")
        assert core_mod._inactive_policy() == "error"
        anc_cfg.unlink()
        assert core_mod._inactive_policy() == "ignore"

        # Dual-file invalidation: .pubrun.toml exists (without [events]) and
        # .config/pubrun/config.toml in the same directory is created and then edited.
        cwd_cfg.write_text('[core]\nprofile = "default"\n', encoding="utf-8")
        assert core_mod._inactive_policy() == "ignore"
        deep_cfg = sub / ".config" / "pubrun" / "config.toml"
        deep_cfg.parent.mkdir(parents=True)
        deep_cfg.write_text('[events]\non_inactive_annotate = "warn"\n', encoding="utf-8")
        assert core_mod._inactive_policy() == "warn"
        deep_cfg.write_text('[events]\non_inactive_annotate = "error"\n', encoding="utf-8")
        assert core_mod._inactive_policy() == "error"

    def test_inactive_policy_fast_probe_git_boundary_world_writable_dir_and_monkeypatch(
        self, tmp_path, monkeypatch
    ):
        import stat
        import sys
        from pathlib import Path
        from pubrun import config as cfg_mod
        from pubrun import core as core_mod

        proj = tmp_path / "proj"
        mid = proj / "mid"
        sub = mid / "sub"
        sub.mkdir(parents=True)
        (proj / ".pubrun.toml").write_text(
            '[events]\non_inactive_annotate = "warn"\n', encoding="utf-8"
        )
        monkeypatch.chdir(sub)
        monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: sub))
        monkeypatch.delenv("PUBRUN_NO_CONFIG_WALK", raising=False)

        # Directory named .pubrun.toml in CWD must NOT stop the walk to ancestor regular file.
        (sub / ".pubrun.toml").mkdir()
        assert core_mod._inactive_policy() == "warn"

        # Appearing .git directory between sub and proj stops the walk.
        git_marker = mid / ".git"
        git_marker.mkdir()
        assert core_mod._inactive_policy() == "ignore"
        git_marker.rmdir()
        assert core_mod._inactive_policy() == "warn"

        # Appearing worktree .git file between sub and proj also stops the walk.
        git_marker.write_text("gitdir: /tmp/fake-gitdir\n", encoding="utf-8")
        assert core_mod._inactive_policy() == "ignore"
        git_marker.unlink()
        assert core_mod._inactive_policy() == "warn"

        # PUBRUN_NO_CONFIG_WALK stops ancestor discovery.
        monkeypatch.setenv("PUBRUN_NO_CONFIG_WALK", "true")
        assert core_mod._inactive_policy() == "ignore"
        monkeypatch.delenv("PUBRUN_NO_CONFIG_WALK", raising=False)
        assert core_mod._inactive_policy() == "warn"

        # World-writable ancestor stops the walk on POSIX.
        if sys.platform != "win32":
            orig_mode = stat.S_IMODE(os.stat(proj).st_mode)
            try:
                os.chmod(proj, orig_mode | stat.S_IWOTH)
                if os.stat(proj).st_mode & stat.S_IWOTH:
                    assert core_mod._inactive_policy() == "ignore"
            finally:
                os.chmod(proj, orig_mode)
            assert core_mod._inactive_policy() == "warn"

        # Monkeypatching config.find_local_config_dir falls back and still drives _inactive_policy.
        alt = tmp_path / "alt_proj"
        alt.mkdir()
        (alt / ".pubrun.toml").write_text(
            '[events]\non_inactive_annotate = "error"\n', encoding="utf-8"
        )
        patch_calls = []

        def _custom_find(start_dir=None):
            patch_calls.append(start_dir)
            return alt

        monkeypatch.setattr(cfg_mod, "find_local_config_dir", _custom_find)
        assert core_mod._inactive_policy() == "error"
        assert len(patch_calls) >= 1
