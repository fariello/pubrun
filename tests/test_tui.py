"""Tests for pubrun TUI CLI command and dynamic dependency imports."""
import sys
import pytest
from unittest import mock
import argparse

def test_tui_cli_parser_and_run():
    """Verify that pubrun ui parses correctly and launches when dependencies exist."""
    from pubrun.__main__ import main

    for sub in ("ui", "tui", "gui"):
        with mock.patch("sys.argv", ["pubrun", sub, "--dir", "/tmp/runs"]):
            mock_app = mock.Mock()
            # Inject mocked module; patch.dict restores the real module on exit so
            # later tests in the same worker never import this Mock.
            mock_module = mock.Mock()
            mock_module.PubrunTUIApp = mock_app
            with mock.patch.dict(sys.modules, {"pubrun.tui.app": mock_module}):
                try:
                    main()
                except SystemExit as e:
                    # main() might exit 0 after executing command
                    assert e.code in (0, None)

            mock_app.assert_called_once_with(output_dir="/tmp/runs")
            mock_app.return_value.run.assert_called_once()


def test_tui_cli_parser_and_run_leaves_real_tui_module():
    """Running the CLI launch test must leave the real pubrun.tui.app module in sys.modules."""
    pytest.importorskip("textual")
    import pubrun.tui.app as real_app_module

    test_tui_cli_parser_and_run()

    assert sys.modules.get("pubrun.tui.app") is real_app_module
    from pubrun.tui.app import PubrunTUIApp
    assert PubrunTUIApp is real_app_module.PubrunTUIApp


def test_tui_missing_dependencies_prints_notice(capsys, monkeypatch):
    """Verify that when TUI dependencies are missing, a friendly explanation is printed and exits 1."""
    from pubrun.__main__ import main

    # Temporarily remove pubrun.tui.app so pytest restores any pre-existing module on teardown.
    monkeypatch.delitem(sys.modules, "pubrun.tui.app", raising=False)

    with mock.patch("sys.argv", ["pubrun", "ui"]):
        # Mock import to raise ImportError
        original_import = __import__

        def mock_import(name, *args, **kwargs):
            if "pubrun.tui" in name or "textual" in name:
                raise ImportError("No module named 'textual'")
            return original_import(name, *args, **kwargs)

        with mock.patch("builtins.__import__", side_effect=mock_import):
            with pytest.raises(SystemExit) as exc_info:
                main()

            assert exc_info.value.code == 1

            captured = capsys.readouterr()
            assert "pubrun is by default zero-dependency (Python 3.11+)" in captured.err
            assert "Run `pip install textual rich`" in captured.err


def test_tui_missing_dependencies_leaves_real_tui_module(capsys, monkeypatch):
    """Running the missing-dependency test must restore the real pubrun.tui.app module on teardown."""
    pytest.importorskip("textual")
    import pubrun.tui.app as real_app_module

    with monkeypatch.context() as inner_mp:
        test_tui_missing_dependencies_prints_notice(capsys, inner_mp)

    assert sys.modules.get("pubrun.tui.app") is real_app_module
    from pubrun.tui.app import PubrunTUIApp
    assert PubrunTUIApp is real_app_module.PubrunTUIApp
    assert PubrunTUIApp.RefreshSidebar is real_app_module.PubrunTUIApp.RefreshSidebar


def test_tui_toml_serialization():
    """Verify that the dict_to_toml helper serializes configurations correctly."""
    pytest.importorskip("textual")
    from pubrun.tui.widgets.config import dict_to_toml

    test_dict = {
        "core": {
            "profile": "default",
            "auto_start": True,
            "sample_int": 15
        },
        "capture": {
            "environment": {
                "mode": "filtered"
            }
        }
    }

    toml_str = dict_to_toml(test_dict)

    # Assert section headers are generated correctly
    assert "[core]" in toml_str
    assert "[capture.environment]" in toml_str

    # Assert values are serialized correctly
    assert 'profile = "default"' in toml_str
    assert 'auto_start = true' in toml_str
    assert 'sample_int = 15' in toml_str
    assert 'mode = "filtered"' in toml_str


# ------------------------------------------------- IPD-F: TUI resource graphs (2026-07-07)

import json as _json
from pathlib import Path as _Path


class TestResourceDigest:
    """The pure text digest reused by the TUI resource view (no textual dependency)."""

    def test_summary_and_sparklines(self):
        from pubrun.report.diagnostics import format_resource_digest
        MB = 1024 * 1024
        series = {"timestamps": [1, 2, 3], "rss": [10 * MB, 30 * MB, 20 * MB],
                  "cpu": [5.0, 90.0, 40.0], "tree_rss": [], "tree_cpu": []}
        out = format_resource_digest(series)
        assert "RSS (main)" in out and "peak 30.0 MB" in out and "avg 20.0 MB" in out
        assert "CPU (main)" in out and "peak 90.0%" in out
        # a sparkline row (unicode block chars) is present
        assert any(ch in out for ch in "▁▂▃▄▅▆▇█")

    def test_empty_series_message(self):
        from pubrun.report.diagnostics import format_resource_digest
        assert "No resource samples" in format_resource_digest({"timestamps": []})

    def test_tree_metrics_shown_when_present(self):
        from pubrun.report.diagnostics import format_resource_digest
        series = {"timestamps": [1, 2], "rss": [1, 2], "cpu": [1.0, 2.0],
                  "tree_rss": [10, 20], "tree_cpu": [100.0, 250.0]}
        out = format_resource_digest(series)
        assert "RSS (tree)" in out and "CPU (tree)" in out and "peak 250.0%" in out


def _make_run_with_samples(tmp_path):
    """Create a minimal run dir with an events.jsonl of resource samples."""
    run = tmp_path / "runs" / "pubrun-abcd1234"
    run.mkdir(parents=True)
    (run / "manifest.json").write_text(_json.dumps({
        "run": {"run_id": "abcd1234"}, "status": {"outcome": "completed"},
        "timing": {"started_at_utc": 1000.0}, "resources": {"scope": "process"},
    }))
    with open(run / "events.jsonl", "w") as f:
        for i in range(5):
            f.write(_json.dumps({"type": "resource_sample", "timestamp_utc": 1000.0 + i,
                                 "name": "", "payload": {"rss_bytes": (10 + i) * 1024 * 1024,
                                                          "cpu_percent": 10.0 * i}}) + "\n")
    return run


class TestTuiResourceView:
    """Drive the TUI with textual's Pilot to confirm the resource view populates."""

    def test_resource_view_populates_and_degrades(self, tmp_path):
        pytest.importorskip("textual")
        import asyncio
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.resources import RunResourcesView
        from pubrun.status import RunInfo

        run = _make_run_with_samples(tmp_path)

        async def _drive():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            async with app.run_test() as pilot:
                view = app.query_one("#resources-view", RunResourcesView)
                # A run WITH samples -> digest with the RSS/CPU summary.
                view.display_run(RunInfo(run))
                await pilot.pause()
                body = app.query_one("#resources-body")
                text = str(body.render())
                assert "RSS (main)" in text and "CPU (main)" in text
                # A run WITHOUT events.jsonl -> graceful message, no crash.
                bare = tmp_path / "runs" / "pubrun-bare0000"
                bare.mkdir()
                (bare / "manifest.json").write_text(_json.dumps(
                    {"run": {"run_id": "bare0000"}, "status": {"outcome": "completed"}}))
                view.display_run(RunInfo(bare))
                await pilot.pause()
                assert "No resource samples" in str(app.query_one("#resources-body").render())
                # The Resources action jumps to the Resources tab. (Invoked directly: a plain
                # 'r' footer binding is intentionally NOT priority, so it yields to a focused
                # text input rather than stealing the key — verify the action's effect.)
                app.action_show_resources()
                await pilot.pause()
                from textual.widgets import TabbedContent
                assert app.query_one("#workspace-tabs", TabbedContent).active == "tab-resources"

        asyncio.run(_drive())


class TestReproducibilityTuiHelpers:
    """Pure-Python formatter and advisory unit tests (unconditional, zero textual dependency)."""

    def test_format_redacted_rerun_advisory(self):
        from pubrun.report.diagnostics import format_redacted_rerun_advisory

        assert format_redacted_rerun_advisory(None) is None
        assert format_redacted_rerun_advisory("") is None
        assert format_redacted_rerun_advisory("cd /tmp && python train.py --lr 0.01") is None

        advisory = format_redacted_rerun_advisory("cd /tmp && python train.py --api-key [REDACTED]")
        assert isinstance(advisory, str) and advisory
        assert "[REDACTED]" in advisory
        assert "\033[" not in advisory

    def test_format_reproducibility_summary_pure_python(self):
        from pubrun.report.reproducibility import (
            NON_GUARANTEE_DISCLAIMER,
            assess_run,
            format_reproducibility_summary,
        )
        from pubrun.report.utils import HydrationReport

        manifest = {
            "schema_version": "1.0",
            "status": {"outcome": "completed", "exit_code": 0},
            "git": {"commit": "a" * 40, "dirty": True, "capture_state": {"status": "complete"}},
            "invocation": {"rerun_command": "python train.py --token [REDACTED]"},
        }
        report = HydrationReport(
            meta_ref="meta.json",
            status="hydrated",
            inherited_sections=["hardware", "packages"],
            direct_sections=["git"],
        )
        assessment = assess_run(manifest, hydration_report=report, preflight=False)
        text = format_reproducibility_summary(assessment)
        assert "\033[" not in text
        assert "Summary:" in text
        assert "Next step:" in text
        assert "Inherited from parent snapshot: hardware, packages" in text
        assert NON_GUARANTEE_DISCLAIMER in text


class TestTuiReproducibilityAndActions:
    """Live Textual Pilot tests for RunDetailsView reproducibility and ActionsPanel redacted advisory."""

    def test_details_reproducibility_markup_safety_running_and_no_live_preflight(self, tmp_path, monkeypatch):
        pytest.importorskip("textual")
        import asyncio
        import os
        import time
        from pubrun.report import reproducibility as repro_mod
        from pubrun.report.reproducibility import NON_GUARANTEE_DISCLAIMER
        from pubrun.status import RunInfo
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.details import RunDetailsView

        # Prove live preflight is never executed on TUI display_run.
        preflight_calls = []

        def _forbid_preflight(*args, **kwargs):
            preflight_calls.append((args, kwargs))
            raise AssertionError("TUI RunDetailsView must never run live preflight")

        monkeypatch.setattr(repro_mod, "compare_with_current_environment", _forbid_preflight)

        # Completed run with bracketed tokens ([REDACTED], [/not-a-tag]) to test Rich markup safety.
        runs_dir = tmp_path / "runs"
        completed_dir = runs_dir / "pubrun-repro1"
        completed_dir.mkdir(parents=True)
        (completed_dir / "manifest.json").write_text(
            _json.dumps(
                {
                    "schema_version": "1.0",
                    "run": {"run_id": "repro1"},
                    "status": {"outcome": "completed", "exit_code": 0},
                    "timing": {"started_at_utc": 1780250000.0, "elapsed_seconds": 1.5},
                    "git": {"commit": "b" * 40, "dirty": True, "capture_state": {"status": "complete"}},
                    "invocation": {
                        "script": {"basename": "train[1].py"},
                        "argv": ["train[1].py", "--token", "[REDACTED]", "[/bad]"],
                        "rerun_command": "python train[1].py --token [REDACTED]",
                    },
                }
            ),
            encoding="utf-8",
        )

        # Active running run (current PID so RunInfo classifies it as STATUS_RUNNING).
        running_dir = runs_dir / "pubrun-active1"
        running_dir.mkdir(parents=True)
        (running_dir / ".pubrun.lock").write_text(
            _json.dumps(
                {
                    "run_id": "active1",
                    "pid": os.getpid(),
                    "started_at_utc": time.time(),
                    "script": "live.py",
                    "argv": ["--step", "1"],
                    "hostname": "localhost",
                    "cwd": str(tmp_path),
                }
            ),
            encoding="utf-8",
        )

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs_dir))
            async with app.run_test() as pilot:
                details = app.query_one("#details-view", RunDetailsView)

                # Completed run renders shared summary cleanly without Rich markup crash.
                details.display_run(RunInfo(completed_dir))
                await pilot.pause()
                rendered = str(details.query_one("#lbl-general-info").render())
                assert "REPRODUCIBILITY & EVIDENCE" in rendered
                assert "Summary:" in rendered
                assert "[GAPS]" in rendered
                assert "Next step:" in rendered
                assert NON_GUARANTEE_DISCLAIMER in rendered
                assert "[REDACTED]" in rendered
                assert "[/bad]" in rendered
                assert preflight_calls == []

                # Running run displays preliminary note safely.
                running_info = RunInfo(running_dir)
                details.display_run(running_info)
                await pilot.pause()
                running_rendered = str(details.query_one("#lbl-general-info").render())
                assert "REPRODUCIBILITY & EVIDENCE" in running_rendered
                assert "still in progress" in running_rendered.lower()
                assert preflight_calls == []

        asyncio.run(_drive())

    def test_actions_panel_redacted_advisory_clearing_and_clean_clipboard(self, tmp_path, monkeypatch):
        pytest.importorskip("textual")
        import asyncio
        from pubrun.status import RunInfo
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets import actions as actions_mod
        from pubrun.tui.widgets.actions import ActionsPanel

        copied = []
        monkeypatch.setattr(actions_mod, "copy_to_clipboard", lambda txt: copied.append(txt) or True)

        runs_dir = tmp_path / "runs"
        red_dir = runs_dir / "pubrun-redacted1"
        red_dir.mkdir(parents=True)
        red_cmd = "cd /tmp/work && python train.py --api-key [REDACTED] --tag [v1]"
        (red_dir / "manifest.json").write_text(
            _json.dumps(
                {
                    "schema_version": "1.0",
                    "run": {"run_id": "redacted1"},
                    "status": {"outcome": "completed", "exit_code": 0},
                    "invocation": {"rerun_command": red_cmd},
                }
            ),
            encoding="utf-8",
        )

        clean_dir = runs_dir / "pubrun-clean1"
        clean_dir.mkdir(parents=True)
        clean_cmd = "cd /tmp/work && python train.py --epochs 5"
        (clean_dir / "manifest.json").write_text(
            _json.dumps(
                {
                    "schema_version": "1.0",
                    "run": {"run_id": "clean1"},
                    "status": {"outcome": "completed", "exit_code": 0},
                    "invocation": {"rerun_command": clean_cmd},
                }
            ),
            encoding="utf-8",
        )

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs_dir))
            notifications = []
            orig_notify = app.notify

            def _capture_notify(message, *, severity="information", **kwargs):
                notifications.append((str(message), severity))
                return orig_notify(message, severity=severity, **kwargs)

            monkeypatch.setattr(app, "notify", _capture_notify)

            async with app.run_test() as pilot:
                panel = app.query_one("#actions-view", ActionsPanel)

                # 1. Redacted run: advisory shown separately; command text & clipboard stay clean.
                panel.display_run(RunInfo(red_dir))
                await pilot.pause()
                cmd_text = str(panel.query_one("#lbl-rerun-command").render())
                adv_text = str(panel.query_one("#lbl-rerun-advisory").render())
                assert cmd_text == red_cmd
                assert panel.rerun_command == red_cmd
                assert "[REDACTED]" in adv_text
                assert "not directly executable" in adv_text.lower()
                assert "not directly executable" not in cmd_text.lower()

                btn = panel.query_one("#btn-copy-rerun")
                btn.press()
                await pilot.pause()
                assert copied[-1] == red_cmd
                assert any(sev == "warning" and "[REDACTED]" in msg for msg, sev in notifications)

                # 2. Switch to clean run: advisory clears, clipboard copies clean command with info notice.
                notifications.clear()
                panel.display_run(RunInfo(clean_dir))
                await pilot.pause()
                assert str(panel.query_one("#lbl-rerun-command").render()) == clean_cmd
                assert panel.rerun_command == clean_cmd
                assert str(panel.query_one("#lbl-rerun-advisory").render()) == ""

                btn.press()
                await pilot.pause()
                assert copied[-1] == clean_cmd
                assert any(sev == "information" for _, sev in notifications)

        asyncio.run(_drive())


class TestBuildRerunCommand:
    """Unit tests for the pure _build_rerun_command helper (E-01)."""

    def test_win32_emits_powershell_newline_and_no_double_ampersand(self, monkeypatch):
        pytest.importorskip("textual")
        import types
        from pubrun.tui.widgets import actions as actions_mod

        monkeypatch.setattr(actions_mod, "sys", types.SimpleNamespace(platform="win32"))
        cmd = actions_mod._build_rerun_command(
            {
                "script": "train.py",
                "argv": ["--epochs", "5"],
                "cwd": r"C:\work\my project",
            }
        )
        assert "&&" not in cmd
        lines = cmd.splitlines()
        assert len(lines) == 2
        assert lines[0].startswith("cd ")
        assert "my project" in lines[0]
        assert lines[1] == "python train.py --epochs 5"

    def test_avoids_duplicating_script_from_argv_or_sys_argv(self, monkeypatch):
        pytest.importorskip("textual")
        import types
        from pubrun.tui.widgets import actions as actions_mod

        monkeypatch.setattr(actions_mod, "sys", types.SimpleNamespace(platform="linux"))
        cmd_dup = actions_mod._build_rerun_command(
            {"script": "train.py", "argv": ["train.py", "--lr", "0.01"], "cwd": "/tmp/work"}
        )
        assert cmd_dup == "cd /tmp/work && python train.py --lr 0.01"

        cmd_sys = actions_mod._build_rerun_command(
            {
                "script": "train.py",
                "argv": ["--lr", "0.01"],
                "sys_argv": ["src/train.py", "--lr", "0.01"],
                "cwd": "",
            }
        )
        assert cmd_sys == "python src/train.py --lr 0.01"


class TestConfigTomlHardening:
    """Unit tests for dict_to_toml hardening and _SELECT_OPTIONS cleanup (E-04)."""

    def test_dict_to_toml_omits_none_quotes_non_bare_keys_and_round_trips(self):
        pytest.importorskip("textual")
        import sys as _sys

        if _sys.version_info >= (3, 11):
            import tomllib
        else:
            import tomli as tomllib  # type: ignore[no-redef]

        from pubrun.tui.widgets.config import _SELECT_OPTIONS, dict_to_toml

        assert "cfg-profile" not in _SELECT_OPTIONS
        assert [val for _, val in _SELECT_OPTIONS["cfg-imports-mode"]] == [
            "auto",
            "full",
            "noauto",
            "nopatch",
            "noconsole",
            "minimal",
        ]

        data = {
            "core": {
                "output_dir": "./runs",
                "nullable": None,
                "key with spaces": "v1",
                "tags": ["a", None, "b", True, 3],
            },
            "only_none": {"empty_val": None},
            "dotted.section": {"x.y": 42},
        }
        toml_str = dict_to_toml(data)
        assert "nullable" not in toml_str
        assert "only_none" not in toml_str
        parsed = tomllib.loads(toml_str)
        assert parsed == {
            "core": {
                "output_dir": "./runs",
                "key with spaces": "v1",
                "tags": ["a", "b", True, 3],
            },
            "dotted.section": {"x.y": 42},
        }


class TestTuiManifestResourcesFallback:
    """Verify RunResourcesView renders manifest.resources fields with and without events.jsonl (E-02)."""

    def test_manifest_resources_rendered_without_and_with_events(self, tmp_path):
        pytest.importorskip("textual")
        import asyncio
        from pubrun.status import RunInfo
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.resources import RunResourcesView

        runs = tmp_path / "runs"
        summary_only = runs / "pubrun-resm0001"
        summary_only.mkdir(parents=True)
        (summary_only / "manifest.json").write_text(
            _json.dumps(
                {
                    "run": {"run_id": "resm0001"},
                    "status": {"outcome": "completed"},
                    "timing": {"started_at_utc": 1000.0},
                    "resources": {
                        "peak_rss_bytes": 256 * 1024 * 1024,
                        "peak_cpu_percent": 82.5,
                        "system_memory": {
                            "start": {"available_bytes": 8 * 1024**3, "total_bytes": 16 * 1024**3},
                            "min_available": {"available_bytes": 6 * 1024**3},
                        },
                        "load_average": {"start": {"1min": 1.25}, "max_1min": 3.5},
                        "system_iowait_pct": {"max": 12.4},
                        "io_counters": {
                            "delta": {
                                "read_bytes": 4 * 1024 * 1024,
                                "write_bytes": 2 * 1024 * 1024,
                                "rchar": 10 * 1024 * 1024,
                                "wchar": 5 * 1024 * 1024,
                            }
                        },
                    },
                }
            ),
            encoding="utf-8",
        )

        with_events = _make_run_with_samples(tmp_path)
        ev_manifest = _json.loads((with_events / "manifest.json").read_text(encoding="utf-8"))
        ev_manifest["resources"]["peak_rss_bytes"] = 64 * 1024 * 1024
        ev_manifest["resources"]["load_average"] = {"start": {"1min": 0.5}, "max_1min": 1.0}
        (with_events / "manifest.json").write_text(_json.dumps(ev_manifest), encoding="utf-8")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                view = app.query_one("#resources-view", RunResourcesView)

                # Fallback when events.jsonl is absent but manifest.resources is populated
                # (uses keep_manifest=False to verify on-demand load_manifest()).
                info_summary = RunInfo(summary_only, keep_manifest=False)
                assert info_summary.manifest is None
                view.display_run(info_summary)
                await pilot.pause()
                text = str(app.query_one("#resources-body").render())
                assert "Peak RSS:" in text and "256.0MB" in text
                assert "Peak CPU:" in text and "82.5%" in text
                assert "System RAM:" in text and "Min Avail RAM:" in text
                assert "Load Average:" in text and "3.50 peak (1-min)" in text
                assert "Node iowait:" in text and "12.4%" in text
                assert "Disk I/O:" in text and "Logical I/O:" in text

                # Alongside per-sample events.jsonl digest
                view.display_run(RunInfo(with_events, keep_manifest=False))
                await pilot.pause()
                both_text = str(app.query_one("#resources-body").render())
                assert "RSS (main)" in both_text
                assert "Manifest Resource Summary:" in both_text
                assert "Load Average:" in both_text

        asyncio.run(_drive())


class TestTuiLayout80x24:
    """Verify 80x24 terminal layout renders all tabs and modals without error or clipping (E-04)."""

    def test_80x24_pilot_mount_all_tabs_and_help_modal(self, tmp_path):
        pytest.importorskip("textual")
        import asyncio
        from textual.widgets import DataTable, TabbedContent
        from pubrun.tui.app import KeybindHelpModal, PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel

        run = _make_run_with_samples(tmp_path)
        (run / "stdout.log").write_text("line 1\nline 2\n", encoding="utf-8")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            async with app.run_test(size=(80, 24)) as pilot:
                await pilot.pause()
                sidebar = app.query_one("#sidebar")
                assert 20 <= sidebar.size.width <= 35

                # Verify subprocesses-table Elapsed column retains width=18
                sub_table = app.query_one("#subprocesses-table", DataTable)
                elapsed_cols = [c for c in sub_table.columns.values() if str(c.label) == "Elapsed"]
                assert elapsed_cols and elapsed_cols[0].width == 18

                tabs = app.query_one("#workspace-tabs", TabbedContent)
                for tab_id in (
                    "tab-details",
                    "tab-logs",
                    "tab-resources",
                    "tab-diff",
                    "tab-actions",
                    "tab-config",
                ):
                    tabs.active = tab_id
                    await pilot.pause()
                    assert tabs.active == tab_id

                # ActionsPanel wraps content in ScrollableContainer so bottom controls are reachable
                panel = app.query_one("#actions-view", ActionsPanel)
                assert panel.query_one("#actions-scroll") is not None
                assert panel.query_one("#btn-prune-execute") is not None

                # Help modal fits within 80x24 viewport (max-width: 90%)
                app.action_show_help()
                for _ in range(20):
                    await pilot.pause()
                    if isinstance(app.screen, KeybindHelpModal) and len(app.screen.query("#dialog-container")) > 0:
                        break
                assert isinstance(app.screen, KeybindHelpModal)
                dialog = app.screen.query_one("#dialog-container")
                assert dialog.size.width <= 72
                help_msg = str(app.screen.query_one("#dialog-message").render())
                assert "Up/Down" in help_msg
                assert "Enter" in help_msg
                assert "Shift+Tab" in help_msg
                app.screen.dismiss(None)
                for _ in range(20):
                    await pilot.pause()
                    if not isinstance(app.screen, KeybindHelpModal):
                        break
                assert not isinstance(app.screen, KeybindHelpModal)

        asyncio.run(_drive())


# ---------------------------------------------------------------------------
# 72bop-ruw96: TUI parity tests (no-tui safe helpers + live Pilot rendering)
# ---------------------------------------------------------------------------


class TestTuiParityPureHelpers:
    """Pure helper tests requiring zero optional ``textual``/``rich`` packages."""

    def test_build_rerun_command_exec_wrapper_posix_windows_empty_and_python(
        self, monkeypatch
    ) -> None:
        import types
        from pubrun.tui.widgets import actions as actions_mod

        # POSIX exec_wrapper: no "python" prefix
        monkeypatch.setattr(actions_mod, "sys", types.SimpleNamespace(platform="linux"))
        cmd_posix = actions_mod._build_rerun_command(
            {
                "exec_wrapper": True,
                "sys_argv": ["./solver", "--threads", "8"],
                "cwd": "/tmp/my work",
            }
        )
        assert cmd_posix == "cd '/tmp/my work' && ./solver --threads 8"
        assert "python " not in cmd_posix

        # POSIX exec_wrapper with empty tokens -> "-" (never malformed "cd <cwd> && ")
        cmd_empty = actions_mod._build_rerun_command(
            {"exec_wrapper": True, "sys_argv": [], "argv": [], "script": "", "cwd": "/tmp/work"}
        )
        assert cmd_empty == "-"

        # Windows exec_wrapper: PowerShell-safe two-line without "python"
        monkeypatch.setattr(actions_mod, "sys", types.SimpleNamespace(platform="win32"))
        cmd_win = actions_mod._build_rerun_command(
            {
                "exec_wrapper": True,
                "sys_argv": ["solver.exe", "--input", "data dir/in.csv"],
                "cwd": r"C:\my work\proj",
            }
        )
        assert cmd_win.startswith('cd "C:\\my work\\proj"\n')
        assert "python" not in cmd_win.lower()
        assert "solver.exe" in cmd_win

        cmd_win_empty = actions_mod._build_rerun_command(
            {"exec_wrapper": True, "cwd": r"C:\work"}
        )
        assert cmd_win_empty == "-"

        # Standard Python lock keeps "python" prefix on POSIX and Windows
        monkeypatch.setattr(actions_mod, "sys", types.SimpleNamespace(platform="linux"))
        py_cmd = actions_mod._build_rerun_command(
            {"script": "train.py", "argv": ["--epochs", "5"], "cwd": "/tmp/work"}
        )
        assert py_cmd == "cd /tmp/work && python train.py --epochs 5"

    def test_actions_details_and_diff_helpers_import_without_textual_or_rich(self) -> None:
        import os
        import subprocess

        src_dir = _Path(__file__).resolve().parents[1] / "src"
        env = dict(os.environ)
        existing = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{src_dir}{os.pathsep}{existing}" if existing else str(src_dir)

        probe_code = (
            "import sys\n"
            "class _BlockTui:\n"
            "    def find_spec(self, fullname, path, target=None):\n"
            "        if fullname == 'textual' or fullname.startswith('textual.') or fullname == 'rich' or fullname.startswith('rich.'):\n"
            "            raise ImportError(f'blocked {fullname}')\n"
            "        return None\n"
            "sys.meta_path.insert(0, _BlockTui())\n"
            "from pubrun.tui.widgets.actions import _build_rerun_command\n"
            "from pubrun.tui.widgets.details import (\n"
            "    _format_reconciliation_lines,\n"
            "    _format_exec_executable_lines,\n"
            "    _format_data_files_lines,\n"
            ")\n"
            "from pubrun.tui.widgets.diff import _format_regression_delta_lines\n"
            "assert _build_rerun_command({'exec_wrapper': True, 'sys_argv': ['./bin', '--x']}) == './bin --x'\n"
            "assert _build_rerun_command({'exec_wrapper': True, 'cwd': '/tmp'}) == '-'\n"
            "assert _format_reconciliation_lines(object()) == []\n"
            "assert _format_exec_executable_lines({}) == []\n"
            "assert _format_data_files_lines({}) == []\n"
            "assert _format_regression_delta_lines(None) == []\n"
            "print('NO_TUI_OK')\n"
        )
        res = subprocess.run(
            [sys.executable, "-c", probe_code],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=env,
            timeout=30,
        )
        assert res.returncode == 0, f"stdout={res.stdout}\nstderr={res.stderr}"
        assert "NO_TUI_OK" in res.stdout

    def test_details_pure_helpers_reconciliation_exec_data_files_sanitization_and_malformed(
        self,
    ) -> None:
        import types
        from pubrun.tui.widgets.details import (
            _format_data_files_lines,
            _format_exec_executable_lines,
            _format_reconciliation_lines,
        )

        # 1. Reconciliation from dict + ANSI/markup sanitization
        rec_run = types.SimpleNamespace(
            reconciled=True,
            status="crashed",
            reconciliation={
                "adapter": "slurm\x1b[31m",
                "status": "crashed",
                "reason": "oom_killed",
                "confidence": "high",
                "reconciled_at_utc": 1764333000.0,
                "detail": "\x1b[31mKilled [bold red]boom[/] limit\x07\nnext",
            },
            reconciliation_adapter="slurm",
            reconciliation_reason="oom_killed",
        )
        rec_lines = _format_reconciliation_lines(rec_run)
        rec_joined = "\n".join(rec_lines)
        assert "=== RECONCILIATION ===" in rec_joined
        assert "slurm" in rec_joined
        assert "oom_killed" in rec_joined
        assert "high" in rec_joined
        assert "\x1b" not in rec_joined
        assert "\x07" not in rec_joined
        assert r"\[bold red]boom\[/]" in rec_joined

        # 1b. Reconciliation fallback to reconciliation_adapter/reconciliation_reason when dict is malformed
        rec_fallback = types.SimpleNamespace(
            reconciled=True,
            status="failed",
            reconciliation="not-a-dict",
            reconciliation_adapter="local",
            reconciliation_reason="process_missing",
        )
        fb_joined = "\n".join(_format_reconciliation_lines(rec_fallback))
        assert "=== RECONCILIATION ===" in fb_joined
        assert "local" in fb_joined
        assert "process_missing" in fb_joined

        # 1c. Unreconciled run returns []
        assert _format_reconciliation_lines(types.SimpleNamespace(reconciled=False)) == []

        # 2. Exec executable + container metadata with ANSI/markup payloads
        exec_manifest = {
            "invocation": {
                "entrypoint_type": "exec",
                "executable": {
                    "path": "/opt/bin/[solver]\x1b[32m",
                    "real_path": "/opt/real/solver",
                    "format": "elf",
                    "version": "v2.1 [beta]\x1b[0m",
                    "sha256": "abcdef1234567890" * 4,
                    "container": {
                        "runtime": "apptainer",
                        "subcommand": "exec",
                        "image": "sim[1].sif\x1b[33m",
                        "image_path": "/images/sim[1].sif",
                        "image_sha256": "9988776655443322" * 4,
                    },
                },
            }
        }
        exe_joined = "\n".join(_format_exec_executable_lines(exec_manifest))
        assert "=== EXECUTABLE ===" in exe_joined
        assert r"\[solver]" in exe_joined
        assert "/opt/real/solver" in exe_joined
        assert "elf" in exe_joined
        assert r"v2.1 \[beta]" in exe_joined
        assert "abcdef123456" in exe_joined
        assert r"apptainer exec sim\[1].sif" in exe_joined
        assert r"/images/sim\[1].sif" in exe_joined
        assert "998877665544" in exe_joined
        assert "\x1b" not in exe_joined

        # 2b. Non-exec and malformed manifest sections tolerated
        assert _format_exec_executable_lines("bad") == []
        assert _format_exec_executable_lines({"invocation": "bad"}) == []
        assert (
            _format_exec_executable_lines(
                {"invocation": {"entrypoint_type": "script", "executable": {"path": "/bin/x"}}}
            )
            == []
        )
        assert (
            _format_exec_executable_lines(
                {"invocation": {"entrypoint_type": "exec", "executable": "not-a-dict"}}
            )
            == []
        )

        # 3. data_files summary with counts, truncation, and non-complete capture_state
        df_manifest = {
            "data_files": {
                "inputs": [{"path": "a.csv"}, {"path": "b.csv"}],
                "outputs": [{"path": "out.parquet"}],
                "mixed": [],
                "records_truncated": 12,
                "capture_state": {
                    "status": "partial",
                    "detail": "cap reached [warn]\x1b[31m",
                },
            }
        }
        df_joined = "\n".join(_format_data_files_lines(df_manifest))
        assert "=== DATA FILES ===" in df_joined
        assert "2 input(s), 1 output(s), 0 mixed" in df_joined
        assert "12 record(s) omitted" in df_joined
        assert r"partial (cap reached \[warn])" in df_joined
        assert "\x1b" not in df_joined

        # 3b. Empty complete data_files and malformed sections tolerated
        assert _format_data_files_lines({"data_files": {"inputs": [], "outputs": [], "mixed": []}}) == []
        assert _format_data_files_lines({"data_files": "malformed"}) == []
        assert (
            _format_data_files_lines(
                {"data_files": {"inputs": "bad", "outputs": 42, "mixed": None}}
            )
            == []
        )

    def test_diff_regression_delta_formatter_pure_python_and_sanitization(self, tmp_path) -> None:
        from pubrun.analysis.regression import build_regression_deltas
        from pubrun.tui.widgets.diff import _format_regression_delta_lines

        run_a = tmp_path / "run_a"
        run_b = tmp_path / "run_b"
        run_a.mkdir()
        run_b.mkdir()

        (run_a / "events.jsonl").write_text(
            _json.dumps(
                {
                    "type": "phase_start",
                    "name": "load\x1b[31m[red]",
                    "timestamp_utc": 1000.0,
                    "payload": {},
                }
            )
            + "\n"
            + _json.dumps(
                {
                    "type": "phase_end",
                    "name": "load\x1b[31m[red]",
                    "timestamp_utc": 1001.0,
                    "payload": {"duration_seconds": 1.0},
                }
            )
            + "\n",
            encoding="utf-8",
        )
        (run_b / "events.jsonl").write_text(
            _json.dumps(
                {
                    "type": "phase_start",
                    "name": "load\x1b[31m[red]",
                    "timestamp_utc": 2000.0,
                    "payload": {},
                }
            )
            + "\n"
            + _json.dumps(
                {
                    "type": "phase_end",
                    "name": "load\x1b[31m[red]",
                    "timestamp_utc": 2003.5,
                    "payload": {"duration_seconds": 3.5},
                }
            )
            + "\n",
            encoding="utf-8",
        )

        manifest_a = {
            "data_files": {
                "inputs": [
                    {
                        "path": "/data/in.csv",
                        "role": "input",
                        "entry_type": "file",
                        "size_bytes": 100,
                        "digest": {"algorithm": "sha256", "value": "1" * 64},
                    }
                ],
                "outputs": [],
                "mixed": [],
            },
            "resources": {"peak_rss_bytes": 10 * 1024 * 1024},
        }
        manifest_b = {
            "data_files": {
                "inputs": [
                    {
                        "path": "/data/in.csv",
                        "role": "input",
                        "entry_type": "file",
                        "size_bytes": 200,
                        "digest": {"algorithm": "sha256", "value": "2" * 64},
                    }
                ],
                "outputs": [],
                "mixed": [],
            },
            "resources": {"peak_rss_bytes": 50 * 1024 * 1024},
        }

        deltas = build_regression_deltas(
            manifest_a,
            manifest_b,
            run_dir_a=run_a,
            run_dir_b=run_b,
            include_git_diff=False,
        )
        rows = _format_regression_delta_lines(deltas)
        joined = "\n".join(line for line, _ in rows)
        assert "PHASE TIMING DELTAS:" in joined
        assert "load[red]" in joined
        assert "\x1b" not in joined
        assert "DATA FILES DELTAS:" in joined
        assert "/data/in.csv" in joined
        assert "CONTENTION & RESOURCE DELTAS:" in joined

        # Malformed inputs return empty safely
        assert _format_regression_delta_lines(None) == []
        assert _format_regression_delta_lines("bad") == []
        assert _format_regression_delta_lines({"phase_timing": "bad", "data_files": 1}) == []


class TestTuiParityPilotRendering:
    """Live Textual Pilot tests for RunDetailsView parity sections and DiffView regression deltas."""

    def test_details_renders_exec_executable_container_and_data_files_and_diff_renders_phase_only_regression(
        self, tmp_path
    ) -> None:
        pytest.importorskip("textual")
        import asyncio
        from textual.widgets import RichLog
        from pubrun.status import RunInfo
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.details import RunDetailsView
        from pubrun.tui.widgets.diff import DiffView

        runs_dir = tmp_path / "runs"
        run_a = runs_dir / "pubrun-exec-aaaa1111"
        run_b = runs_dir / "pubrun-exec-bbbb2222"
        run_a.mkdir(parents=True)
        run_b.mkdir(parents=True)

        shared_manifest = {
            "schema_version": "1.0",
            "run": {"run_id": "aaaa1111"},
            "status": {"outcome": "completed", "exit_code": 0},
            "timing": {"started_at_utc": 1700000000.0, "elapsed_seconds": 2.0},
            "invocation": {
                "entrypoint_type": "exec",
                "argv": ["apptainer", "exec", "sim.sif", "solver"],
                "rerun_command": "apptainer exec sim.sif solver",
                "executable": {
                    "path": "/usr/bin/apptainer",
                    "real_path": "/usr/bin/apptainer",
                    "basename": "apptainer",
                    "format": "elf",
                    "version": "apptainer 1.3.0",
                    "sha256": "deadbeef12345678" * 4,
                    "container": {
                        "runtime": "apptainer",
                        "subcommand": "exec",
                        "image": "sim.sif",
                        "image_path": "/images/sim.sif",
                        "image_sha256": "cafebabe87654321" * 4,
                    },
                },
            },
            "data_files": {
                "inputs": [{"path": "/data/input.csv", "role": "input"}],
                "outputs": [{"path": "/data/out.csv", "role": "output"}],
                "mixed": [],
                "records_truncated": 3,
                "capture_state": {"status": "partial", "detail": "cap reached"},
            },
        }
        (run_a / "manifest.json").write_text(_json.dumps(shared_manifest), encoding="utf-8")
        # Identical manifest for run_b so manifest diff has zero added/removed/modified keys
        # while events.jsonl has a phase timing regression!
        (run_b / "manifest.json").write_text(_json.dumps(shared_manifest), encoding="utf-8")

        (run_a / "events.jsonl").write_text(
            _json.dumps({"type": "phase_start", "name": "solve", "timestamp_utc": 100.0, "payload": {}})
            + "\n"
            + _json.dumps(
                {
                    "type": "phase_end",
                    "name": "solve",
                    "timestamp_utc": 101.0,
                    "payload": {"duration_seconds": 1.0},
                }
            )
            + "\n",
            encoding="utf-8",
        )
        (run_b / "events.jsonl").write_text(
            _json.dumps({"type": "phase_start", "name": "solve", "timestamp_utc": 200.0, "payload": {}})
            + "\n"
            + _json.dumps(
                {
                    "type": "phase_end",
                    "name": "solve",
                    "timestamp_utc": 205.0,
                    "payload": {"duration_seconds": 5.0},
                }
            )
            + "\n",
            encoding="utf-8",
        )

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs_dir))
            async with app.run_test(size=(120, 40)) as pilot:
                await pilot.pause()

                details = app.query_one("#details-view", RunDetailsView)
                details.display_run(RunInfo(run_a, keep_manifest=False))
                await pilot.pause()
                details_text = str(details.query_one("#lbl-general-info").render())

                from textual.widgets import TabbedContent

                app.query_one("#workspace-tabs", TabbedContent).active = "tab-diff"
                await pilot.pause()
                diff_view = app.query_one("#diff-view", DiffView)
                diff_view.query_one("#select-diff-a").value = str(run_a)
                diff_view.query_one("#select-diff-b").value = str(run_b)
                await pilot.pause()
                diff_view.run_difference()
                diff_log = diff_view.query_one("#diff-output-area", RichLog)
                for _ in range(40):
                    await pilot.pause(0.02)
                    diff_text = "\n".join(line.text for line in diff_log.lines)
                    if "PHASE TIMING DELTAS:" in diff_text or "No differences" in diff_text:
                        break
                return details_text, diff_text

        details_text, diff_text = asyncio.run(_drive())

        assert "=== EXECUTABLE ===" in details_text
        assert "/usr/bin/apptainer" in details_text
        assert "elf" in details_text
        assert "apptainer 1.3.0" in details_text
        assert "apptainer exec sim.sif" in details_text
        assert "/images/sim.sif" in details_text
        assert "=== DATA FILES ===" in details_text
        assert "1 input(s), 1 output(s), 0 mixed" in details_text
        assert "3 record(s) omitted" in details_text
        assert "partial (cap reached)" in details_text

        assert "PHASE TIMING DELTAS:" in diff_text
        assert "solve" in diff_text
        assert "No differences detected between the selected runs." not in diff_text
