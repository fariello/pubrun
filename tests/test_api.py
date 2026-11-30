"""Tests for the pubrun public API contract (start, stop, annotate, phase, tracked_run, audit_run, diff)."""
import json
import os
import pytest
from pathlib import Path

import pubrun
from pubrun import start, stop, annotate, get_current_run, audit_run, tracked_run, phase


class TestStart:

    def test_returns_run_object(self):
        tracker = start()
        assert tracker is not None
        assert tracker.is_active is True
        tracker.stop()

    def test_sets_active_run(self):
        tracker = start()
        assert get_current_run() is tracker
        tracker.stop()

    def test_creates_run_directory(self, tmp_path):
        tracker = start()
        assert tracker.run_dir.exists()
        tracker.stop()

    def test_run_id_is_hex(self):
        tracker = start()
        assert len(tracker.run_id) == 8
        int(tracker.run_id, 16)  # Should not raise
        tracker.stop()


class TestStop:

    def test_module_level_stop(self):
        tracker = start()
        assert get_current_run() is tracker
        stop()
        assert get_current_run() is None

    def test_stop_without_active_run_no_crash(self):
        """Calling stop() with no active run should not crash."""
        assert get_current_run() is None
        stop()  # Should be silent
        assert get_current_run() is None

    def test_stop_sets_inactive(self):
        tracker = start()
        tracker.stop()
        assert tracker.is_active is False

    def test_stop_writes_manifest(self):
        tracker = start()
        tracker.stop()
        manifest_path = tracker.run_dir / "manifest.json"
        assert manifest_path.exists()
        with open(manifest_path, "r") as f:
            data = json.load(f)
        assert data["schema_version"] == "1.0"
        assert data["status"]["outcome"] == "completed"

    def test_stop_writes_config_resolved(self):
        tracker = start()
        tracker.stop()
        config_path = tracker.run_dir / "config.resolved.json"
        assert config_path.exists()


class TestAnnotate:

    def test_annotate_with_active_run(self):
        tracker = start(events={"enabled": True})
        assert tracker.event_stream is not None, "Event stream not initialized (ghost mode?)"
        annotate("test checkpoint", loss=0.5)
        tracker.stop()
        # Event should have been written
        events_path = tracker.run_dir / "events.jsonl"
        assert events_path.exists()
        with open(events_path, "r") as f:
            lines = f.readlines()
        assert len(lines) >= 1
        # Find the annotation event (resource_sample may appear first from background thread)
        annotations = [json.loads(l) for l in lines if '"annotation"' in l]
        assert len(annotations) >= 1
        assert annotations[0]["type"] == "annotation"

    def test_annotate_without_active_run_no_crash(self, caplog):
        """Annotating with no active run should be silent."""
        import logging
        assert get_current_run() is None
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            annotate("orphaned annotation")  # Should not raise
        assert get_current_run() is None
        assert not any("No active run" in r.getMessage() for r in caplog.records)

    def test_annotate_message_only(self):
        tracker = start(events={"enabled": True})
        assert tracker.event_stream is not None, "Event stream not initialized (ghost mode?)"
        annotate("just a message")
        tracker.stop()
        events_path = tracker.run_dir / "events.jsonl"
        with open(events_path, "r") as f:
            records = [json.loads(line) for line in f]
        annotation_records = [r for r in records if r.get("type") == "annotation"]
        assert len(annotation_records) >= 1
        assert annotation_records[0]["name"] == "just a message"

    def test_annotate_payload_only(self):
        tracker = start(events={"enabled": True})
        assert tracker.event_stream is not None, "Event stream not initialized (ghost mode?)"
        annotate(epoch=5, loss=0.123)
        tracker.stop()
        events_path = tracker.run_dir / "events.jsonl"
        with open(events_path, "r") as f:
            records = [json.loads(line) for line in f]
        annotation_records = [r for r in records if r.get("type") == "annotation"]
        assert len(annotation_records) >= 1
        assert annotation_records[0]["payload"]["epoch"] == 5
        assert annotation_records[0]["payload"]["loss"] == 0.123


class TestPhase:

    def test_phase_context_manager(self):
        tracker = start(events={"enabled": True})
        with phase("training"):
            pass
        tracker.stop()
        events_path = tracker.run_dir / "events.jsonl"
        with open(events_path, "r") as f:
            lines = [json.loads(l) for l in f.readlines()]
        types = [r["type"] for r in lines]
        assert "phase_start" in types
        assert "phase_end" in types

    def test_phase_with_exception(self):
        tracker = start(events={"enabled": True})
        with pytest.raises(ValueError):
            with phase("failing_phase"):
                raise ValueError("simulated failure")
        tracker.stop()
        events_path = tracker.run_dir / "events.jsonl"
        with open(events_path, "r") as f:
            lines = [json.loads(l) for l in f.readlines()]
        start_events = [r for r in lines if r["type"] == "phase_start"]
        end_events = [r for r in lines if r["type"] == "phase_end"]
        assert len(start_events) == 1
        assert len(end_events) == 1
        assert end_events[0]["payload"]["error"] == "ValueError"

    def test_phase_without_active_run_no_crash(self, caplog):
        """Phase with no active run should not crash."""
        import logging
        assert get_current_run() is None
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            with phase("orphaned"):
                pass
        assert get_current_run() is None
        assert not any("No active run" in r.getMessage() for r in caplog.records)


class TestTrackedRun:

    def test_context_manager_lifecycle(self):
        with tracked_run() as ctx:
            assert get_current_run() is not None
        assert get_current_run() is None

    def test_context_manager_writes_manifest(self, tmp_path):
        with tracked_run() as ctx:
            run_dir = ctx.run_tracker.run_dir
        manifest_path = run_dir / "manifest.json"
        assert manifest_path.exists()

    def test_context_manager_with_exception(self):
        with pytest.raises(RuntimeError):
            with tracked_run() as ctx:
                run_dir = ctx.run_tracker.run_dir
                raise RuntimeError("boom")
        manifest_path = run_dir / "manifest.json"
        assert manifest_path.exists()
        with open(manifest_path, "r") as f:
            data = json.load(f)
        assert data["status"]["outcome"] == "failed"

    def test_context_manager_with_overrides(self):
        with tracked_run(events={"enabled": True}) as ctx:
            tracker = ctx.run_tracker
        assert tracker.config.get("events", {}).get("enabled") is True


class TestAuditRun:

    def test_decorator_returns_value(self):
        @audit_run
        def my_logic():
            return 42
        assert my_logic() == 42

    def test_decorator_with_kwargs(self):
        @audit_run(events={"enabled": True})
        def my_logic():
            return "ok"
        assert my_logic() == "ok"

    def test_decorator_writes_manifest(self, tmp_path):
        @audit_run
        def my_logic():
            run_dir = get_current_run().run_dir
            return run_dir
        run_dir = my_logic()
        assert (run_dir / "manifest.json").exists()

    def test_decorator_handles_exception(self):
        @audit_run
        def crashing():
            raise ValueError("test crash")
        with pytest.raises(ValueError):
            crashing()


class TestDiff:

    def test_diff_two_runs(self, tmp_path):
        """Integration test: create two runs and diff them."""
        t1 = start()
        t1.stop()
        dir_a = str(t1.run_dir)

        t2 = start()
        t2.stop()
        dir_b = str(t2.run_dir)

        result = pubrun.diff(dir_a, dir_b)
        assert "added" in result
        assert "removed" in result
        assert "modified" in result

    def test_diff_with_ignores(self, tmp_path):
        t1 = start()
        t1.stop()
        dir_a = str(t1.run_dir)

        t2 = start()
        t2.stop()
        dir_b = str(t2.run_dir)

        result = pubrun.diff(dir_a, dir_b, ignores=["timing", "run", "capture"])
        # Ignored prefixes must not appear in any diff bucket
        assert isinstance(result, dict)
        diff_keys = set(result["modified"]) | set(result["added"]) | set(result["removed"])
        for prefix in ("timing", "run", "capture"):
            assert not any(k == prefix or k.startswith(prefix + ".") for k in diff_keys), (
                f"Ignored prefix {prefix!r} leaked into diff keys: {diff_keys}"
            )

    def test_diff_invalid_path(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            pubrun.diff("/nonexistent/path/a", "/nonexistent/path/b")


class TestManifestSchema:
    """Integration test: validates that a real start→stop produces a schema-compliant manifest."""

    REQUIRED_TOP_LEVEL_KEYS = {
        "schema_version", "manifest_type", "run", "timing", "invocation",
        "console", "subprocesses", "process", "python", "packages",
        "environment", "git", "errors", "config", "hardware", "host",
        "resources", "capture", "status"
    }

    SECTIONS_WITH_CAPTURE_STATE = {
        "run", "timing", "invocation", "process", "python", "packages",
        "environment", "git", "errors", "config", "hardware", "host",
        "resources", "capture", "status"
    }

    def test_manifest_has_all_required_keys(self):
        tracker = start()
        tracker.stop()
        manifest_path = tracker.run_dir / "manifest.json"
        with open(manifest_path, "r") as f:
            manifest = json.load(f)
        missing = self.REQUIRED_TOP_LEVEL_KEYS - set(manifest.keys())
        assert missing == set(), f"Missing top-level keys: {missing}"

    def test_capture_state_present_in_sections(self):
        tracker = start()
        tracker.stop()
        manifest_path = tracker.run_dir / "manifest.json"
        with open(manifest_path, "r") as f:
            manifest = json.load(f)
        for section in self.SECTIONS_WITH_CAPTURE_STATE:
            data = manifest.get(section)
            assert isinstance(data, dict), f"Section '{section}' is not a dict: {type(data)!r}"
            assert "capture_state" in data, f"Section '{section}' missing capture_state"

    def test_timing_values_are_floats(self):
        tracker = start()
        tracker.stop()
        manifest_path = tracker.run_dir / "manifest.json"
        with open(manifest_path, "r") as f:
            manifest = json.load(f)
        timing = manifest["timing"]
        assert isinstance(timing["started_at_utc"], float)
        assert isinstance(timing["ended_at_utc"], float)
        assert isinstance(timing["elapsed_seconds"], float)
        assert timing["elapsed_seconds"] >= 0

    def test_schema_version_is_1_0(self):
        tracker = start()
        tracker.stop()
        manifest_path = tracker.run_dir / "manifest.json"
        with open(manifest_path, "r") as f:
            manifest = json.load(f)
        assert manifest["schema_version"] == "1.0"
        assert manifest["manifest_type"] == "pubrun-manifest"

    def test_outcome_is_completed(self):
        tracker = start()
        tracker.stop()
        manifest_path = tracker.run_dir / "manifest.json"
        with open(manifest_path, "r") as f:
            manifest = json.load(f)
        assert manifest["status"]["outcome"] == "completed"


class TestModuleExports:
    """Regression test: __all__ must match actual module exports."""

    def test_all_symbols_exist(self):
        for name in pubrun.__all__:
            assert hasattr(pubrun, name), f"__all__ declares '{name}' but it does not exist on the module"

    def test_all_contains_expected_api(self):
        expected = {"start", "stop", "annotate", "phase", "diff", "audit_run", "tracked_run", "get_current_run", "__version__"}
        actual = set(pubrun.__all__)
        missing = expected - actual
        assert missing == set(), f"Expected public API symbols missing from __all__: {missing}"


class TestAutoStartBootSequence:
    """Tests for the import-time auto-start mechanism."""

    def test_auto_start_true_creates_run(self, tmp_path):
        """PUBRUN_AUTO_START=true triggers a run on import."""
        import subprocess
        import sys

        script = f"""
import os, sys, json
os.chdir({str(tmp_path)!r})
os.environ['PUBRUN_AUTO_START'] = 'true'
# Force reimport by clearing the module
for mod in list(sys.modules.keys()):
    if 'pubrun' in mod:
        del sys.modules[mod]
import pubrun
run = pubrun.get_current_run()
print(json.dumps({{"active": run is not None, "run_dir": str(run.run_dir) if run else None}}))
if run:
    run.stop()
"""
        result = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True, text=True, timeout=15,
            env={**__import__("os").environ, "PUBRUN_AUTO_START": "true"}
        )
        assert result.returncode == 0, f"stderr: {result.stderr}"
        data = json.loads(result.stdout.strip())
        assert data["active"] is True

    def test_auto_start_false_no_run(self, tmp_path):
        """PUBRUN_AUTO_START=false suppresses auto-start."""
        import subprocess
        import sys

        script = f"""
import os, sys, json
os.chdir({str(tmp_path)!r})
os.environ['PUBRUN_AUTO_START'] = 'false'
for mod in list(sys.modules.keys()):
    if 'pubrun' in mod:
        del sys.modules[mod]
import pubrun
run = pubrun.get_current_run()
print(json.dumps({{"active": run is not None}}))
"""
        result = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True, text=True, timeout=15,
            env={**__import__("os").environ, "PUBRUN_AUTO_START": "false"}
        )
        assert result.returncode == 0, f"stderr: {result.stderr}"
        data = json.loads(result.stdout.strip())
        assert data["active"] is False


class TestAutoStartResilience:
    """P3-T4: Regression test -- auto-start failure must not crash import."""

    def test_auto_start_failure_does_not_crash_import(self, tmp_path):
        """If start() raises during auto-start, import pubrun still succeeds.

        P3-T4: Regression test for the try/except around start() in __init__.py.
        Strategy: import pubrun with auto-start disabled, poison Run, then purge
        and re-import with auto-start enabled.
        """
        import subprocess
        import sys

        script = f"""
import os, sys, json
os.chdir({str(tmp_path)!r})

# Phase 1: Import pubrun with auto-start OFF so we can patch
os.environ['PUBRUN_AUTO_START'] = 'false'
import pubrun
import pubrun.tracker

# Phase 2: Poison Run.__init__ so start() always raises
import pubrun.core
_Orig = pubrun.tracker.Run
class _Broken(_Orig):
    def __init__(self, **kw):
        raise RuntimeError("simulated catastrophic failure")
pubrun.tracker.Run = _Broken
pubrun.core.Run = _Broken

# Phase 3: Reset state and re-import with auto-start ON
pubrun.tracker._active_run = None
os.environ['PUBRUN_AUTO_START'] = 'true'
# Purge only the top-level pubrun module to re-execute __init__.py
del sys.modules['pubrun']
import pubrun  # Re-runs __init__.py auto-start path with poisoned Run

run = pubrun.get_current_run()
print(json.dumps({{"imported": True, "active": run is not None}}))
"""
        result = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True, text=True, timeout=15,
            env={**os.environ, "PUBRUN_AUTO_START": "false"}
        )
        # The critical assertion: process must not crash (returncode 0)
        assert result.returncode == 0, f"Auto-start crash! stderr: {result.stderr}"
        data = json.loads(result.stdout.strip())
        assert data["imported"] is True
        assert data["active"] is False  # start() failed gracefully


class TestAuditRunMetadata:
    """Test that audit_run preserves function metadata via functools.wraps."""

    def test_preserves_name(self):
        @audit_run
        def my_training_function():
            """Docstring for training."""
            pass

        assert my_training_function.__name__ == "my_training_function"
        assert my_training_function.__doc__ == "Docstring for training."

    def test_preserves_qualname(self):
        @audit_run(profile="basic")
        def another_function():
            pass

        assert "another_function" in another_function.__qualname__


class TestHandleInactivePolicy:
    """Test on_inactive_annotate policy enforcement."""

    def test_error_policy_raises_runtime_error(self, monkeypatch):
        """on_inactive_annotate='error' raises RuntimeError with no active run."""
        from pubrun import config as config_module

        original_resolve = config_module.resolve_config

        def mock_resolve(overrides=None):
            cfg = original_resolve(overrides)
            cfg.setdefault("events", {})["on_inactive_annotate"] = "error"
            return cfg

        monkeypatch.setattr(config_module, "resolve_config", mock_resolve)

        assert get_current_run() is None
        with pytest.raises(RuntimeError, match="no run is active"):
            annotate("should raise")

    def test_warn_policy_logs_warning(self, monkeypatch, caplog):
        """on_inactive_annotate='warn' logs a warning with no active run."""
        import logging
        from pubrun import config as config_module

        original_resolve = config_module.resolve_config

        def mock_resolve(overrides=None):
            cfg = original_resolve(overrides)
            cfg.setdefault("events", {})["on_inactive_annotate"] = "warn"
            return cfg

        monkeypatch.setattr(config_module, "resolve_config", mock_resolve)

        assert get_current_run() is None
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            annotate("should warn")

        assert any("dropped" in r.message.lower() or "no active run" in r.message.lower()
                   for r in caplog.records)

    def test_ignore_policy_is_silent(self, caplog, capsys):
        """on_inactive_annotate='ignore' (default) does nothing."""
        import logging
        assert get_current_run() is None
        with caplog.at_level(logging.DEBUG, logger="pubrun"):
            annotate("silently dropped")
        assert caplog.records == []
        assert capsys.readouterr() == ("", "")

    def test_phase_error_policy_raises(self, monkeypatch):
        """on_inactive_annotate='error' also affects phase()."""
        from pubrun import config as config_module

        original_resolve = config_module.resolve_config

        def mock_resolve(overrides=None):
            cfg = original_resolve(overrides)
            cfg.setdefault("events", {})["on_inactive_annotate"] = "error"
            return cfg

        monkeypatch.setattr(config_module, "resolve_config", mock_resolve)

        assert get_current_run() is None
        with pytest.raises(RuntimeError, match="no run is active"):
            with phase("should_raise"):
                pass



class TestInactivePolicyCache:
    """The cached on_inactive_annotate policy still honors configuration changes on the next call."""

    @pytest.fixture(autouse=True)
    def empty_user_config_dir(self, tmp_path_factory, monkeypatch):
        """Point the user configuration directory at an empty directory unless a test overrides it."""
        empty = tmp_path_factory.mktemp("empty_user_cfg")
        monkeypatch.setenv("XDG_CONFIG_HOME", str(empty))
        monkeypatch.setenv("APPDATA", str(empty))
        assert get_current_run() is None
        yield

    @staticmethod
    def _policy_toml(policy):
        return f'[events]\non_inactive_annotate = "{policy}"\n'

    def test_local_file_lifecycle_is_honored_on_next_call(self, tmp_path, caplog):
        import logging

        local = tmp_path / ".pubrun.toml"
        annotate("silent, no local file")

        local.write_text(self._policy_toml("error"), encoding="utf-8")
        with pytest.raises(RuntimeError, match="no run is active"):
            annotate("should raise")
        with pytest.raises(RuntimeError, match="no run is active"):
            with phase("p"):
                pass

        local.write_text(self._policy_toml("warn") + "# size differs from the error file\n",
                         encoding="utf-8")
        caplog.clear()
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            annotate("should warn")
        assert any("dropped: No active run" in r.getMessage() for r in caplog.records)

        local.unlink()
        caplog.clear()
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            annotate("silent again")
        assert not any("No active run" in r.getMessage() for r in caplog.records)

    def test_deep_local_file_is_honored(self, tmp_path):
        annotate("silent before the file exists")
        deep = tmp_path / ".config" / "pubrun" / "config.toml"
        deep.parent.mkdir(parents=True)
        deep.write_text(self._policy_toml("error"), encoding="utf-8")
        with pytest.raises(RuntimeError, match="no run is active"):
            annotate("should raise")

    def test_user_config_dir_change_is_honored(self, tmp_path_factory, monkeypatch):
        with_cfg = tmp_path_factory.mktemp("user_cfg_error")
        (with_cfg / "pubrun").mkdir()
        (with_cfg / "pubrun" / "config.toml").write_text(self._policy_toml("error"),
                                                         encoding="utf-8")
        monkeypatch.setenv("XDG_CONFIG_HOME", str(with_cfg))
        monkeypatch.setenv("APPDATA", str(with_cfg))
        with pytest.raises(RuntimeError, match="no run is active"):
            annotate("should raise")

        empty = tmp_path_factory.mktemp("user_cfg_empty")
        monkeypatch.setenv("XDG_CONFIG_HOME", str(empty))
        monkeypatch.setenv("APPDATA", str(empty))
        annotate("silent after the user config dir changes")

    def test_working_directory_change_is_honored(self, tmp_path, monkeypatch):
        a = tmp_path / "a"
        b = tmp_path / "b"
        a.mkdir()
        b.mkdir()
        (a / ".pubrun.toml").write_text(self._policy_toml("error"), encoding="utf-8")

        monkeypatch.setattr("pathlib.Path.cwd", lambda: a)
        with pytest.raises(RuntimeError, match="no run is active"):
            annotate("should raise in a")

        monkeypatch.setattr("pathlib.Path.cwd", lambda: b)
        annotate("silent in b")

    def test_malformed_file_warns_once_per_change(self, tmp_path, caplog):
        import logging

        local = tmp_path / ".pubrun.toml"
        local.write_text("this is = = not toml\n", encoding="utf-8")

        def malformed_count():
            return sum(1 for r in caplog.records
                       if r.name == "pubrun" and r.levelno == logging.WARNING
                       and "ignoring malformed config file" in r.getMessage())

        with caplog.at_level(logging.WARNING, logger="pubrun"):
            for _ in range(3):
                annotate("ignored")
            assert malformed_count() == 1

            local.write_text("[events\nstill broken, and a different size\n", encoding="utf-8")
            for _ in range(3):
                annotate("ignored")
            assert malformed_count() == 2


class TestPublicApiRuntimeHelp:
    """Verify runtime help output across public Python API symbols and modes."""

    def test_public_api_symbols_expose_runtime_help_and_examples(self):
        import inspect
        import pydoc
        from pubrun.tracker import Run

        for name in pubrun.__all__:
            if name in ("__version__", "__commit__"):
                continue
            obj = getattr(pubrun, name)
            doc = inspect.getdoc(obj)
            assert doc, f"pubrun.{name} is missing a runtime docstring"
            if name == "paused":
                assert "with pubrun.paused():" in doc
            else:
                assert ("Example:" in doc) or (">>>" in doc), (
                    f"pubrun.{name} docstring is missing a worked example"
                )

        run_doc = inspect.getdoc(Run)
        assert run_doc and "Example:" in run_doc and ">>>" in run_doc
        run_stop_doc = inspect.getdoc(Run.stop)
        assert run_stop_doc and "Example:" in run_stop_doc and ">>>" in run_stop_doc

        get_cur_help = pydoc.render_doc(pubrun.get_current_run, renderer=pydoc.plaintext)
        for token in (
            "Returns:",
            "Example:",
            "run_dir",
            "run_id",
            "config",
            "is_active",
            "started_at_utc",
        ):
            assert token in get_cur_help, f"missing {token!r} in get_current_run help"

        print_help = pydoc.render_doc(pubrun.print, renderer=pydoc.plaintext)
        for token in ("Args:", "Returns:", "Example:", "stdout.log"):
            assert token in print_help, f"missing {token!r} in pubrun.print help"

        stop_help = pydoc.render_doc(pubrun.stop, renderer=pydoc.plaintext)
        for token in ("Returns:", "Example:"):
            assert token in stop_help, f"missing {token!r} in pubrun.stop help"

        subproc_help = pydoc.render_doc(pubrun.subprocess, renderer=pydoc.plaintext)
        for token in (
            "pubrun.subprocess.run",
            "pubrun.subprocess.Popen",
            "nopatch",
            "minimal",
            "Returns:",
            "Example:",
        ):
            assert token in subproc_help, f"missing {token!r} in pubrun.subprocess help"

        run_help = pydoc.render_doc(Run, renderer=pydoc.plaintext)
        for token in (
            "run_dir",
            "run_id",
            "config",
            "is_active",
            "started_at_utc",
            "stop",
            "to_manifest_dict",
            "Example:",
        ):
            assert token in run_help, f"missing {token!r} in Run help"

        run_stop_help = pydoc.render_doc(Run.stop, renderer=pydoc.plaintext)
        for token in (
            '"completed"',
            '"failed"',
            '"interrupted"',
            '"ghost"',
            "reference count",
            "Returns:",
            "Example:",
        ):
            assert token in run_stop_help, f"missing {token!r} in Run.stop help"

    def test_root_report_callable_module_help_includes_example_in_description(self):
        import pydoc

        report_obj = pubrun.report
        assert type(report_obj).__name__ == "CallableModule"

        rendered = pydoc.render_doc(report_obj, renderer=pydoc.plaintext)
        assert "DESCRIPTION" in rendered
        after_desc = rendered.split("DESCRIPTION", 1)[1]
        description_section = after_desc.split("PACKAGE CONTENTS", 1)[0]
        assert "Example:" in description_section
        assert 'pubrun.report("eval_metrics", {"accuracy": 0.942})' in description_section

    def test_noconsole_module_help_in_isolated_subprocess(self, tmp_path):
        import subprocess
        import sys

        script = (
            "import pydoc\n"
            "import pubrun.noconsole as pubrun\n"
            "try:\n"
            "    print(pydoc.render_doc(pubrun, renderer=pydoc.plaintext))\n"
            "finally:\n"
            "    pubrun.stop()\n"
        )
        env = dict(os.environ)
        env.pop("PUBRUN_RUN_MODE_OVERRIDE", None)
        env.pop("PUBRUN_IMPORT_MODE", None)
        result = subprocess.run(
            [sys.executable, "-W", "default", "-c", script],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert result.returncode == 0, f"stderr: {result.stderr}"
        assert "PubrunImportModeConflictWarning" not in result.stderr
        assert "PubrunImportModeConflictWarning" not in result.stdout
        header_and_desc = result.stdout.split("CLASSES", 1)[0]
        assert "\u2014" not in header_and_desc
        for token in (
            "Usage::",
            "pubrun.print()",
            "[console].capture_mode",
            "auto",
            "full",
            "noauto",
            "nopatch",
            "minimal",
        ):
            assert token in header_and_desc, f"missing {token!r} in pubrun.noconsole help"
