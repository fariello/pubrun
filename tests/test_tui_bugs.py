"""Regression tests for TUI widget bugs (IPD 21das-poq18, Set bugs-audit).

Covers BUG-13 (rerun clipboard on Textual 8.x), BUG-14 (Select.NULL handling in
ConfigPanel, DiffView, LogViewer), BUG-15 (RefreshSidebar routing), BUG-51 (GPU
model display), BUG-52 (diff depth fallback and warning preservation), BUG-53
(degraded-run deletion), and Bulk Prune ValueError handling (11yok-hab51 contract).
"""
import asyncio
import json
import os
import sys
import time
from pathlib import Path

import pytest

pytest.importorskip("textual")

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib  # type: ignore[no-redef]

from textual.widgets import Select, RichLog, Input  # noqa: E402

from pubrun.status import RunInfo  # noqa: E402
from pubrun.tui.widgets.config import _SELECT_EMPTY_VALUE  # noqa: E402


@pytest.fixture(autouse=True)
def _isolated_config(tmp_path, monkeypatch):
    """Keep user/global config and PUBRUN_* env out of every TUI test."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.delenv("PUBRUN_PROFILE", raising=False)
    monkeypatch.delenv("PUBRUN_META_REF", raising=False)


def _write_manifest(run_dir: Path, run_id, started_at=None, gpus=None, extra=None):
    run_dir.mkdir(parents=True, exist_ok=True)
    data = {
        "schema_version": "1.0",
        "run": {"run_id": run_id},
        "status": {"outcome": "completed", "exit_code": 0},
        "timing": {"started_at_utc": started_at if started_at is not None else time.time()},
        "invocation": {"rerun_command": f"python {run_id}.py"},
    }
    if gpus is not None:
        data["hardware"] = {"cpu": {"model": "TestCPU"}, "gpus": gpus}
    if extra:
        data.update(extra)
    (run_dir / "manifest.json").write_text(json.dumps(data), encoding="utf-8")
    return run_dir


def _capture_notifications(app, monkeypatch):
    notes = []
    orig = app.notify

    def _notify(message, *, severity="information", **kwargs):
        notes.append((str(message), severity))
        return orig(message, severity=severity, **kwargs)

    monkeypatch.setattr(app, "notify", _notify)
    return notes


def _log_text(log: RichLog) -> str:
    return "\n".join(line.text for line in log.lines)


async def _show_tab(app, pilot, tab_id):
    """Activate a workspace tab so its RichLog has a size and renders writes."""
    from textual.widgets import TabbedContent

    app.query_one("#workspace-tabs", TabbedContent).active = tab_id
    await pilot.pause()
    await pilot.pause()


async def _wait_until(pilot, predicate, max_pauses=40):
    """Pause until ``predicate()`` becomes true (accommodates slow CI runners)."""
    for _ in range(max_pauses):
        await pilot.pause(0.02)
        if predicate():
            return


# --------------------------------------------------------------------------- #
# BUG-15: RefreshSidebar message routing
# --------------------------------------------------------------------------- #

class TestRefreshSidebarRouting:
    def test_posted_refresh_sidebar_reloads_sidebar_and_diff_dropdowns(self, tmp_path, monkeypatch):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.sidebar import RunsSidebar

        runs = tmp_path / "runs"
        _write_manifest(runs / "pubrun-aaaa1111", "aaaa1111")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test() as pilot:
                await pilot.pause()
                sidebar = app.query_one("#sidebar", RunsSidebar)
                assert len(sidebar.all_runs) == 1

                _write_manifest(runs / "pubrun-bbbb2222", "bbbb2222")
                app.post_message(app.RefreshSidebar())
                await pilot.pause()
                await pilot.pause()

                assert len(sidebar.all_runs) == 2
                select_a = app.query_one("#select-diff-a", Select)
                raw_legal = getattr(select_a, "_legal_values", None)
                if raw_legal is None:
                    raw_legal = [val for _, val in getattr(select_a, "_options", [])]
                legal = {opt for opt in raw_legal if opt != _SELECT_EMPTY_VALUE}
                assert str(runs / "pubrun-bbbb2222") in legal
                assert any("refreshed" in msg for msg, _ in notes)

        asyncio.run(_drive())


# --------------------------------------------------------------------------- #
# BUG-13, BUG-53, Bulk Prune ValueError handling
# --------------------------------------------------------------------------- #

class TestActionsPanel:
    def test_rerun_copy_for_lock_only_run(self, tmp_path, monkeypatch):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets import actions as actions_mod
        from pubrun.tui.widgets.actions import ActionsPanel

        copied = []
        monkeypatch.setattr(actions_mod, "copy_to_clipboard", lambda t: copied.append(t) or True)

        runs = tmp_path / "runs"
        lock_dir = runs / "pubrun-lock0001"
        lock_dir.mkdir(parents=True)
        (lock_dir / ".pubrun.lock").write_text(json.dumps({
            "pid": 999999, "run_id": "lock0001", "script": "train.py",
            "argv": ["--epochs", "3"], "cwd": "/tmp/work",
            "hostname": "elsewhere-host", "started_at_utc": time.time(),
        }), encoding="utf-8")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test() as pilot:
                panel = app.query_one("#actions-view", ActionsPanel)
                panel.display_run(RunInfo(lock_dir))
                await pilot.pause()
                expected_cmd = (
                    "cd /tmp/work\npython train.py --epochs 3"
                    if sys.platform == "win32"
                    else "cd /tmp/work && python train.py --epochs 3"
                )
                assert panel.rerun_command == expected_cmd
                panel.query_one("#btn-copy-rerun").press()
                await pilot.pause()
                assert copied == [expected_cmd]
                assert any("copied" in msg.lower() for msg, _ in notes)

        asyncio.run(_drive())

    def test_delete_degraded_run_with_none_run_id(self, tmp_path, monkeypatch):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel, ConfirmDeleteModal

        runs = tmp_path / "runs"
        run_dir = runs / "pubrun-degraded"
        run_dir.mkdir(parents=True)
        (run_dir / "junk.txt").write_text("x", encoding="utf-8")
        info = RunInfo(run_dir)
        info.run_id = None

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test() as pilot:
                panel = app.query_one("#actions-view", ActionsPanel)
                panel.display_run(info)
                await pilot.pause()
                panel.query_one("#btn-delete-selected").press()
                for _ in range(20):
                    await pilot.pause()
                    if isinstance(app.screen, ConfirmDeleteModal) and len(app.screen.query("Label")) > 0:
                        break
                modal = app.screen
                assert isinstance(modal, ConfirmDeleteModal)
                assert modal.run_id == "pubrun-degraded"
                rendered = " ".join(str(lbl.render()) for lbl in modal.query("Label"))
                assert "pubrun-d" in rendered

                modal.dismiss(True)
                await pilot.pause()
                await pilot.pause()
                assert not run_dir.exists()
                assert panel.run_info is None
                assert any(sev == "information" and "deleted run pubrun-d" in msg for msg, sev in notes)
                assert not any(sev == "error" for _, sev in notes)

        asyncio.run(_drive())

    def test_confirm_delete_modal_with_none_run_id_composes(self, tmp_path):
        from textual.app import App
        from pubrun.tui.widgets.actions import ConfirmDeleteModal

        class _Host(App):
            pass

        async def _drive():
            app = _Host()
            async with app.run_test() as pilot:
                modal = ConfirmDeleteModal(None)
                app.push_screen(modal)
                for _ in range(20):
                    await pilot.pause()
                    if len(modal.query("Label")) > 0:
                        break
                rendered = " ".join(str(lbl.render()) for lbl in modal.query("Label"))
                assert "unknown" in rendered

        asyncio.run(_drive())

    @pytest.mark.parametrize("age", ["2w", "abc", "-5d", "nan", "inf"])
    def test_bulk_prune_invalid_age_reports_error_and_deletes_nothing(self, tmp_path, monkeypatch, age):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel

        runs = tmp_path / "runs"
        old = _write_manifest(runs / "pubrun-old00001", "old00001", started_at=time.time() - 30 * 86400)

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            posted = []
            orig_post = app.post_message

            def _post(msg):
                posted.append(type(msg).__name__)
                return orig_post(msg)

            monkeypatch.setattr(app, "post_message", _post)
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-actions")
                panel = app.query_one("#actions-view", ActionsPanel)
                panel.query_one("#input-clean-older", Input).value = age
                await pilot.pause()
                posted.clear()
                panel.run_bulk_prune(dry_run=False)
                cleanup_log = panel.query_one("#cleanup-log-output", RichLog)
                await _wait_until(pilot, lambda: "Pruning failed" in _log_text(cleanup_log))
                log_text = _log_text(cleanup_log)
                assert "Pruning failed" in log_text
                assert any(sev == "error" for _, sev in notes)
                assert "RefreshSidebar" not in posted
                assert old.exists()

        asyncio.run(_drive())

    @pytest.mark.parametrize("age, expect_deleted", [("60m", True), ("3600s", True), ("90d", False), ("7", True)])
    def test_bulk_prune_accepts_canonical_age_units(self, tmp_path, monkeypatch, age, expect_deleted):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel

        runs = tmp_path / "runs"
        old = _write_manifest(runs / "pubrun-old00002", "old00002", started_at=time.time() - 30 * 86400)

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test() as pilot:
                await _wait_until(pilot, lambda: len(app.query("#sidebar")) > 0)
                await _show_tab(app, pilot, "tab-actions")
                panel = app.query_one("#actions-view", ActionsPanel)
                panel.query_one("#input-clean-older", Input).value = age
                await pilot.pause()
                panel.run_bulk_prune(dry_run=False)
                cleanup_log = panel.query_one("#cleanup-log-output", RichLog)
                await _wait_until(
                    pilot,
                    lambda: (old.exists() is (not expect_deleted))
                    and len(cleanup_log.lines) >= 2,
                )
                assert not any(sev == "error" for _, sev in notes)
                assert old.exists() is (not expect_deleted)

        asyncio.run(_drive())


# --------------------------------------------------------------------------- #
# BUG-14: ConfigPanel Select.NULL handling
# --------------------------------------------------------------------------- #

class TestConfigPanel:
    def test_is_select_empty_sentinels(self):
        from pubrun.tui.widgets.config import _is_select_empty

        assert _is_select_empty(_SELECT_EMPTY_VALUE) is True
        assert _is_select_empty(None) is True
        assert _is_select_empty(False) is False
        assert _is_select_empty(0) is False
        assert _is_select_empty("basic") is False

    def test_save_never_writes_select_null(self, tmp_path, monkeypatch):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.config import ConfigPanel

        async def _drive():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            async with app.run_test() as pilot:
                panel = app.query_one("#config-view", ConfigPanel)
                for wid in ("#cfg-console-mode", "#cfg-redact-repr"):
                    panel.query_one(wid, Select).value = _SELECT_EMPTY_VALUE
                await pilot.pause()
                panel.save_settings()
                await pilot.pause()

        asyncio.run(_drive())
        text = (tmp_path / ".pubrun.toml").read_text(encoding="utf-8")
        assert "Select.NULL" not in text
        assert "Select.BLANK" not in text
        assert str(_SELECT_EMPTY_VALUE) not in text
        assert "profile" not in text
        assert "capture_mode" not in text
        assert "representation" not in text
        assert "auto_start" in text

    def test_save_writes_selected_values(self, tmp_path):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.config import ConfigPanel

        async def _drive():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            async with app.run_test() as pilot:
                panel = app.query_one("#config-view", ConfigPanel)
                panel.query_one("#cfg-console-mode", Select).value = "standard"
                await pilot.pause()
                panel.save_settings()
                await pilot.pause()

        asyncio.run(_drive())
        text = (tmp_path / ".pubrun.toml").read_text(encoding="utf-8")
        assert 'capture_mode = "standard"' in text

    def test_unknown_env_profile_mounts_with_warning(self, tmp_path, monkeypatch):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.config import ConfigPanel

        monkeypatch.setenv("PUBRUN_PROFILE", "standard")
        (tmp_path / ".pubrun.toml").write_text(
            '[redaction]\nrepresentation = "legacy-mask"\n', encoding="utf-8"
        )

        async def _drive():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test() as pilot:
                await pilot.pause()
                panel = app.query_one("#config-view", ConfigPanel)
                assert len(panel.query("#cfg-profile")) == 0
                assert panel.query_one("#cfg-redact-repr", Select).value == _SELECT_EMPTY_VALUE
                assert panel.query_one("#cfg-console-mode", Select).value == "off"
                warnings = [m for m, s in notes if s == "warning"]
                assert any("core.profile" in m and "standard" in m for m in warnings)
                assert any("redaction.representation" in m for m in warnings)

                panel.save_settings()
                await pilot.pause()

        asyncio.run(_drive())
        text = (tmp_path / ".pubrun.toml").read_text(encoding="utf-8")
        assert "Select.NULL" not in text
        assert "Select.BLANK" not in text
        assert str(_SELECT_EMPTY_VALUE) not in text
        # The unknown file value is preserved rather than corrupted.
        assert 'representation = "legacy-mask"' in text

    def test_save_does_not_copy_dotconfig_values_into_new_pubrun_toml(self, tmp_path, monkeypatch):
        from pubrun.config import resolve_config
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.config import ConfigPanel

        monkeypatch.delenv("PUBRUN_OUTPUT_DIR", raising=False)
        (tmp_path / ".git").mkdir()
        dotconfig = tmp_path / ".config" / "pubrun" / "config.toml"
        dotconfig.parent.mkdir(parents=True)
        dotconfig.write_text(
            '[core]\noutput_dir = "dot_runs"\n[capture.packages]\nmode = "none"\n',
            encoding="utf-8",
        )

        async def _drive():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            async with app.run_test() as pilot:
                await pilot.pause()
                panel = app.query_one("#config-view", ConfigPanel)
                panel.save_settings()
                await pilot.pause()

        asyncio.run(_drive())

        with open(tmp_path / ".pubrun.toml", "rb") as f:
            written = tomllib.load(f)
        assert "capture" not in written
        assert "output_dir" not in written.get("core", {})
        assert "auto_start" in written.get("core", {})

        dotconfig.write_text(
            '[core]\noutput_dir = "edited_runs"\n[capture.packages]\nmode = "full"\n',
            encoding="utf-8",
        )
        resolved = resolve_config()
        assert resolved["capture"]["packages"]["mode"] == "full"
        assert resolved["core"]["output_dir"].endswith("edited_runs")

    def test_save_writes_user_edited_dotconfig_key_without_copying_others(self, tmp_path, monkeypatch):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.config import ConfigPanel

        monkeypatch.delenv("PUBRUN_OUTPUT_DIR", raising=False)
        (tmp_path / ".git").mkdir()
        dotconfig = tmp_path / ".config" / "pubrun" / "config.toml"
        dotconfig.parent.mkdir(parents=True)
        dotconfig.write_text(
            '[core]\noutput_dir = "dot_runs"\n[capture.packages]\nmode = "none"\n',
            encoding="utf-8",
        )

        async def _drive():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            async with app.run_test() as pilot:
                await pilot.pause()
                panel = app.query_one("#config-view", ConfigPanel)
                panel.query_one("#cfg-output-dir", Input).value = "mine"
                await pilot.pause()
                panel.save_settings()
                await pilot.pause()

        asyncio.run(_drive())

        with open(tmp_path / ".pubrun.toml", "rb") as f:
            written = tomllib.load(f)
        assert written["core"]["output_dir"] == "mine"
        assert "capture" not in written

    def test_save_with_existing_pubrun_toml_does_not_copy_dotconfig_key(self, tmp_path, monkeypatch):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.config import ConfigPanel

        monkeypatch.delenv("PUBRUN_OUTPUT_DIR", raising=False)
        (tmp_path / ".git").mkdir()
        dotconfig = tmp_path / ".config" / "pubrun" / "config.toml"
        dotconfig.parent.mkdir(parents=True)
        dotconfig.write_text('[core]\noutput_dir = "dot_runs"\n', encoding="utf-8")
        (tmp_path / ".pubrun.toml").write_text("[core]\nauto_start = false\n", encoding="utf-8")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            async with app.run_test() as pilot:
                await pilot.pause()
                panel = app.query_one("#config-view", ConfigPanel)
                panel.save_settings()
                await pilot.pause()

        asyncio.run(_drive())

        with open(tmp_path / ".pubrun.toml", "rb") as f:
            written = tomllib.load(f)
        assert written["core"]["auto_start"] is False
        assert "output_dir" not in written.get("core", {})


# --------------------------------------------------------------------------- #
# BUG-14 / BUG-52: DiffView
# --------------------------------------------------------------------------- #

class TestDiffView:
    def _setup_runs(self, tmp_path):
        runs = tmp_path / "runs"
        a = _write_manifest(runs / "pubrun-diffa001", "diffa001", extra={"custom": {"x": 1}})
        b = _write_manifest(runs / "pubrun-diffb002", "diffb002", extra={"custom": {"x": 2}})
        return runs, a, b

    def test_blank_runs_report_selection_error(self, tmp_path, monkeypatch):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.diff import DiffView

        runs, _, _ = self._setup_runs(tmp_path)

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-diff")
                view = app.query_one("#diff-view", DiffView)
                # Explicitly clear auto-preselected runs to exercise the blank guard.
                view.query_one("#select-diff-a", Select).value = _SELECT_EMPTY_VALUE
                view.query_one("#select-diff-b", Select).value = _SELECT_EMPTY_VALUE
                await pilot.pause()
                assert view.query_one("#select-diff-a", Select).value == _SELECT_EMPTY_VALUE
                view.run_difference()
                diff_log = view.query_one("#diff-output-area", RichLog)
                await _wait_until(pilot, lambda: "Select baseline and comparison runs" in _log_text(diff_log))
                out = _log_text(diff_log)
                assert "Select baseline and comparison runs" in out
                assert "against itself" not in out
                assert "Error computing diff" not in out
                assert any("Please select both Run A and Run B" in m for m, _ in notes)

        asyncio.run(_drive())

    @pytest.mark.parametrize("depth", [_SELECT_EMPTY_VALUE, "standard", "deep"])
    def test_depth_fallback_and_warnings_preserved(self, tmp_path, monkeypatch, depth):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets import diff as diff_mod
        from pubrun.tui.widgets.diff import DiffView

        runs, a, b = self._setup_runs(tmp_path)
        seen_depth = []
        real_compare = diff_mod.compare_manifests

        def _compare(ma, mb, ignores, show_same=False, depth="standard"):
            seen_depth.append(depth)
            return real_compare(ma, mb, ignores, show_same=show_same, depth=depth)

        monkeypatch.setattr(diff_mod, "compare_manifests", _compare)
        monkeypatch.setattr(
            diff_mod, "hydrate_manifest", lambda p, m: (m, [f"hydration note for {Path(p).parent.name}"])
        )

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-diff")
                view = app.query_one("#diff-view", DiffView)
                view.query_one("#select-diff-a", Select).value = str(a)
                view.query_one("#select-diff-b", Select).value = str(b)
                view.query_one("#select-diff-depth", Select).value = depth
                await pilot.pause()
                view.run_difference()
                diff_log = view.query_one("#diff-output-area", RichLog)
                await _wait_until(pilot, lambda: "PUBRUN SEMANTIC DIFFERENCE" in _log_text(diff_log))
                out = _log_text(diff_log)
                assert "Error computing diff" not in out
                assert "PUBRUN SEMANTIC DIFFERENCE" in out
                assert "[Warning] hydration note for pubrun-diffa001" in out
                assert "[Warning] hydration note for pubrun-diffb002" in out

        asyncio.run(_drive())
        expected = "standard" if depth == _SELECT_EMPTY_VALUE else depth
        assert seen_depth == [expected]


# --------------------------------------------------------------------------- #
# BUG-51: GPU model display
# --------------------------------------------------------------------------- #

class TestRunDetailsGpu:
    def _render(self, tmp_path, monkeypatch, manifest_hw):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.details import RunDetailsView

        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-gpu00001", "gpu00001")
        data = json.loads((run_dir / "manifest.json").read_text())
        data["hardware"] = manifest_hw
        (run_dir / "manifest.json").write_text(json.dumps(data))
        result = {}

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                details = app.query_one("#details-view", RunDetailsView)
                details.display_run(RunInfo(run_dir))
                await pilot.pause()
                result["text"] = str(details.query_one("#lbl-general-info").render())

        asyncio.run(_drive())
        return result["text"]

    def test_gpu_model_key_rendered(self, tmp_path, monkeypatch):
        text = self._render(tmp_path, monkeypatch, {
            "cpu": {"model": "TestCPU"},
            "gpus": [
                {"model": "NVIDIA A100 [80GB]", "driver_version": "535.1"},
                {"name": "Legacy GPU"},
                "not-a-dict",
            ],
        })
        assert "NVIDIA A100 [80GB]" in text
        assert "535.1" in text
        assert "Legacy GPU" in text
        assert "(Driver: -)" in text
        assert "None (Driver" not in text

    def test_non_dict_hardware_does_not_crash(self, tmp_path, monkeypatch):
        text = self._render(tmp_path, monkeypatch, ["unexpected"])
        assert "HOST & HARDWARE SPECS" in text


# --------------------------------------------------------------------------- #
# 89qox-reh58: OS line with missing or null host OS fields
# --------------------------------------------------------------------------- #

_DROP = object()


class TestRunDetailsOsLine:
    def _os_line(self, tmp_path, os_name, os_release):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.details import RunDetailsView

        host = {"capture_state": {"status": "complete"}, "hostname": "arm-01"}
        if os_name is not _DROP:
            host["os_name"] = os_name
        if os_release is not _DROP:
            host["os_release"] = os_release
        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-os000001", "os000001", extra={"host": host})
        result = {}

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                details = app.query_one("#details-view", RunDetailsView)
                details.display_run(RunInfo(run_dir))
                await pilot.pause()
                result["text"] = str(details.query_one("#lbl-general-info").render())

        asyncio.run(_drive())
        os_lines = [
            line.strip() for line in result["text"].splitlines() if line.strip().startswith("OS:")
        ]
        assert len(os_lines) == 1
        return os_lines[0][len("OS:"):].lstrip()

    @pytest.mark.parametrize(
        "os_name, os_release, expected",
        [
            ("Linux", _DROP, "Linux"),
            ("Linux", None, "Linux"),
            (_DROP, "#101-Ubuntu SMP", "unknown (#101-Ubuntu SMP)"),
            (None, "#101-Ubuntu SMP", "unknown (#101-Ubuntu SMP)"),
            (_DROP, _DROP, "-"),
            ("", "", "-"),
            ("Linux", "  ", "Linux"),
        ],
        ids=[
            "release-missing",
            "release-null",
            "name-missing",
            "name-null",
            "both-missing",
            "both-empty",
            "release-whitespace",
        ],
    )
    def test_missing_fields_never_render_none(self, tmp_path, os_name, os_release, expected):
        text = self._os_line(tmp_path, os_name, os_release)
        assert text == expected
        assert "None" not in text

    def test_both_present_unchanged(self, tmp_path):
        assert self._os_line(tmp_path, "Linux", "#101-Ubuntu SMP") == "Linux (#101-Ubuntu SMP)"

    def test_bracketed_release_rendered_literally(self, tmp_path):
        text = self._os_line(tmp_path, "Linux", "#1 SMP [PREEMPT_DYNAMIC] [/]")
        assert text == "Linux (#1 SMP [PREEMPT_DYNAMIC] [/])"


# --------------------------------------------------------------------------- #
# 63wiv-wak70: CPU model line with missing or null hardware.cpu fields
# --------------------------------------------------------------------------- #

class TestRunDetailsCpuLine:
    _FULL_CPU = {
        "model": "Intel(R) Xeon(R) Gold 6248",
        "logical_cores": 8,
        "architecture": "x86_64",
    }

    def _cpu_line(self, tmp_path, cpu):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.details import RunDetailsView

        extra = None
        if cpu is not _DROP:
            extra = {"hardware": {"capture_state": {"status": "complete"}, "cpu": cpu}}
        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-cpu00001", "cpu00001", extra=extra)
        result = {}

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                details = app.query_one("#details-view", RunDetailsView)
                details.display_run(RunInfo(run_dir))
                await pilot.pause()
                result["text"] = str(details.query_one("#lbl-general-info").render())

        asyncio.run(_drive())
        cpu_lines = [
            line.strip()
            for line in result["text"].splitlines()
            if line.strip().startswith("CPU model:")
        ]
        assert len(cpu_lines) == 1
        return cpu_lines[0][len("CPU model:"):].lstrip()

    @pytest.mark.parametrize(
        "cpu, expected",
        [
            (
                {"logical_cores": 8, "architecture": "x86_64"},
                "unknown (8 cores, x86_64)",
            ),
            (
                {"model": None, "logical_cores": 8, "architecture": "x86_64"},
                "unknown (8 cores, x86_64)",
            ),
            (
                {"model": "Intel(R) Xeon(R) Gold 6248", "architecture": "x86_64"},
                "Intel(R) Xeon(R) Gold 6248 (x86_64)",
            ),
            (
                {
                    "model": "Intel(R) Xeon(R) Gold 6248",
                    "logical_cores": None,
                    "architecture": "x86_64",
                },
                "Intel(R) Xeon(R) Gold 6248 (x86_64)",
            ),
            (
                {"model": "Intel(R) Xeon(R) Gold 6248", "logical_cores": 8},
                "Intel(R) Xeon(R) Gold 6248 (8 cores)",
            ),
            (
                {
                    "model": "Intel(R) Xeon(R) Gold 6248",
                    "logical_cores": 8,
                    "architecture": None,
                },
                "Intel(R) Xeon(R) Gold 6248 (8 cores)",
            ),
            (
                {
                    "model": "Intel(R) Xeon(R) Gold 6248",
                    "logical_cores": None,
                    "architecture": None,
                },
                "Intel(R) Xeon(R) Gold 6248",
            ),
            (
                {"model": "  ", "logical_cores": None, "architecture": "x86_64"},
                "unknown (x86_64)",
            ),
            (
                {"model": None, "logical_cores": None, "architecture": None},
                "-",
            ),
            (
                {},
                "-",
            ),
            (
                _DROP,
                "-",
            ),
            (
                {
                    "model": "Intel(R) Xeon(R) Gold 6248",
                    "logical_cores": 0,
                    "architecture": "x86_64",
                },
                "Intel(R) Xeon(R) Gold 6248 (0 cores, x86_64)",
            ),
        ],
        ids=[
            "model-missing",
            "model-null",
            "cores-missing",
            "cores-null",
            "arch-missing",
            "arch-null",
            "cores-and-arch-null",
            "model-whitespace-cores-null",
            "all-null",
            "empty-cpu-dict",
            "no-hardware-section",
            "cores-zero",
        ],
    )
    def test_missing_fields_never_render_none(self, tmp_path, cpu, expected):
        text = self._cpu_line(tmp_path, cpu)
        assert text == expected
        assert "None" not in text

    def test_all_present_unchanged(self, tmp_path):
        assert (
            self._cpu_line(tmp_path, dict(self._FULL_CPU))
            == "Intel(R) Xeon(R) Gold 6248 (8 cores, x86_64)"
        )

    def test_bracketed_model_rendered_literally(self, tmp_path):
        cpu = dict(self._FULL_CPU, model="Vendor [Rev 2] [/]")
        assert self._cpu_line(tmp_path, cpu) == "Vendor [Rev 2] [/] (8 cores, x86_64)"


# --------------------------------------------------------------------------- #
# BUG-14: LogViewer
# --------------------------------------------------------------------------- #

class TestLogViewer:
    def test_blank_selection_ignored_on_change_and_refresh(self, tmp_path, monkeypatch):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.viewer import LogViewer

        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-logs0001", "logs0001")
        (run_dir / "console.log").write_text("hello from console\n", encoding="utf-8")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-logs")
                viewer = app.query_one("#logs-view", LogViewer)
                loaded = []
                orig_load = viewer.load_log_file

                def _load(path):
                    loaded.append(path)
                    return orig_load(path)

                monkeypatch.setattr(viewer, "load_log_file", _load)

                viewer.display_run_logs(run_dir)
                await pilot.pause()
                assert loaded and loaded[0].endswith("console.log")

                loaded.clear()
                select = viewer.query_one("#select-log-file", Select)
                select.value = _SELECT_EMPTY_VALUE
                await pilot.pause()
                viewer.query_one("#btn-refresh-log").press()
                await pilot.pause()
                assert loaded == []
                assert str(_SELECT_EMPTY_VALUE) not in [str(p) for p in loaded]
                out = _log_text(viewer.query_one("#log-content-area", RichLog))
                assert "does not exist" not in out

        asyncio.run(_drive())


# --------------------------------------------------------------------------- #
# 54tih-yic99: LogViewer single bounded tail read, wrap toggle, priority sort
# --------------------------------------------------------------------------- #

class TestLogViewerHardening:
    def test_single_load_per_selection_and_log_priority(self, tmp_path, monkeypatch):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.viewer import LogViewer

        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-prio0001", "prio0001")
        (run_dir / "console.log").write_text("legacy console\n", encoding="utf-8")
        (run_dir / "stderr.log").write_text("stderr line\n", encoding="utf-8")
        (run_dir / "stdout.log").write_text("stdout line\n", encoding="utf-8")
        (run_dir / "alpha.txt").write_text("alpha line\n", encoding="utf-8")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-logs")
                viewer = app.query_one("#logs-view", LogViewer)
                loaded = []
                orig_load = viewer.load_log_file

                def _spy_load(path_str):
                    loaded.append(path_str)
                    return orig_load(path_str)

                monkeypatch.setattr(viewer, "load_log_file", _spy_load)

                viewer.display_run_logs(run_dir)
                await pilot.pause()
                await pilot.pause()

                # Exactly ONE read per run selection (no duplicate via Select.Changed).
                assert len(loaded) == 1
                assert loaded[0].endswith("stdout.log")
                assert [p.name for p in viewer.log_files] == [
                    "stdout.log",
                    "stderr.log",
                    "console.log",
                    "alpha.txt",
                ]

        asyncio.run(_drive())

    def test_bounded_tail_truncation_banner_and_wrap_toggle_reloads(self, tmp_path, monkeypatch):
        from textual.widgets import Button
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets import viewer as viewer_mod
        from pubrun.tui.widgets.viewer import LogViewer

        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-huge0001", "huge0001")
        # Write a >2 MiB log file with >5,000 lines to trigger bounded tail truncation.
        chunk = ("x" * 400) + "\n"
        huge_path = run_dir / "stdout.log"
        with open(huge_path, "w", encoding="utf-8") as f:
            f.write("FIRST_LINE_SHOULD_BE_TRUNCATED\n")
            for i in range(6000):
                f.write(f"line-{i:05d} {chunk}")
            f.write("FINAL_TAIL_MARKER\n")

        # Unit check on _read_bounded_tail
        text, truncated, file_size = viewer_mod._read_bounded_tail(huge_path)
        assert truncated is True
        assert file_size > viewer_mod.MAX_LOG_BYTES
        assert "FIRST_LINE_SHOULD_BE_TRUNCATED" not in text
        assert "FINAL_TAIL_MARKER" in text
        assert len(text.splitlines()) <= viewer_mod.MAX_LOG_LINES

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-logs")
                viewer = app.query_one("#logs-view", LogViewer)
                log_area = viewer.query_one("#log-content-area", RichLog)
                wrap_btn = viewer.query_one("#btn-toggle-wrap", Button)

                out = _log_text(log_area)
                assert "[Truncated:" in out
                assert "FINAL_TAIL_MARKER" in out
                assert "FIRST_LINE_SHOULD_BE_TRUNCATED" not in out

                # Wrap button updates label, toggles wrap, and reloads current file.
                reloads = []
                orig_load = viewer.load_log_file

                def _spy(path_str):
                    reloads.append(path_str)
                    return orig_load(path_str)

                monkeypatch.setattr(viewer, "load_log_file", _spy)

                assert str(wrap_btn.label) == "Wrap: OFF"
                assert log_area.wrap is False

                wrap_btn.press()
                await pilot.pause()
                assert log_area.wrap is True
                assert str(wrap_btn.label) == "Wrap: ON"
                assert len(reloads) == 1

                wrap_btn.press()
                await pilot.pause()
                assert log_area.wrap is False
                assert str(wrap_btn.label) == "Wrap: OFF"
                assert len(reloads) == 2

        asyncio.run(_drive())


# --------------------------------------------------------------------------- #
# 54tih-yic99: DiffView standard default, pre-selection, path_split & list_diff
# --------------------------------------------------------------------------- #

class TestDiffViewHardening:
    def test_defaults_to_standard_excludes_non_manifest_and_preselects_latest_two(self, tmp_path):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.diff import DiffView

        runs = tmp_path / "runs"
        oldest = _write_manifest(runs / "pubrun-diff1", "diff1", started_at=1000.0)
        middle = _write_manifest(runs / "pubrun-diff2", "diff2", started_at=2000.0)
        newest = _write_manifest(runs / "pubrun-diff3", "diff3", started_at=3000.0)
        # Lock-only run with no manifest.json must be excluded from diff dropdowns.
        lock_only = runs / "pubrun-nomani"
        lock_only.mkdir(parents=True)
        (lock_only / ".pubrun.lock").write_text(
            json.dumps({"run_id": "nomani", "pid": 999999, "started_at_utc": 4000.0}),
            encoding="utf-8",
        )

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-diff")
                view = app.query_one("#diff-view", DiffView)
                depth_sel = view.query_one("#select-diff-depth", Select)
                sel_a = view.query_one("#select-diff-a", Select)
                sel_b = view.query_one("#select-diff-b", Select)

                assert depth_sel.value == "standard"
                # Older baseline A = middle, newer comparison B = newest
                assert sel_a.value == str(middle)
                assert sel_b.value == str(newest)

                raw_legal = getattr(sel_a, "_legal_values", None)
                if raw_legal is None:
                    raw_legal = [val for _, val in getattr(sel_a, "_options", [])]
                legal = {opt for opt in raw_legal if opt != _SELECT_EMPTY_VALUE}
                assert str(lock_only) not in legal
                assert {str(oldest), str(middle), str(newest)} == legal

        asyncio.run(_drive())

    def test_renders_path_split_reorder_and_list_diff_deltas(self, tmp_path):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.diff import DiffView

        runs = tmp_path / "runs"

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-diff")
                view = app.query_one("#diff-view", DiffView)
                view.render_diff_report(
                    {
                        "added": {},
                        "removed": {},
                        "modified": {
                            "env.PATH": {
                                "type": "path_split",
                                "added": [],
                                "removed": [],
                                "order_changed": True,
                                "old": "/usr/bin:/opt/bin",
                                "new": "/opt/bin:/usr/bin",
                            },
                            "invocation.argv": {
                                "type": "list_diff",
                                "removed": ["--old-flag"],
                                "added": ["--new-flag"],
                                "order_changed": True,
                            },
                        },
                        "same": {},
                    }
                )
                await pilot.pause()
                out = _log_text(view.query_one("#diff-output-area", RichLog))
                assert "~ [ORDER CHANGED]" in out
                assert "- /usr/bin:/opt/bin" in out
                assert "+ /opt/bin:/usr/bin" in out
                assert "- --old-flag" in out
                assert "+ --new-flag" in out

        asyncio.run(_drive())


# --------------------------------------------------------------------------- #
# 66jeq-rop67 E-01: Details DataTable markup neutralization & type-safety hardening
# --------------------------------------------------------------------------- #

class TestDetailsMarkupAndTypeSafety:
    def test_packages_and_subprocesses_cells_render_markup_literally(self, tmp_path):
        from textual.widgets import DataTable
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.details import RunDetailsView

        runs = tmp_path / "runs"
        run_dir = _write_manifest(
            runs / "pubrun-mkup0001",
            "mkup0001",
            extra={
                "packages": {
                    "records": [
                        {
                            "name": "pkg[/][red]bad[/red]",
                            "version": "1.0[b]",
                            "location": "/tmp/src[/]/pkg",
                            "editable": True,
                        }
                    ]
                },
                "subprocesses": [
                    {
                        "argv": ["grep", "[/]", "[red]needle[/red]"],
                        "started_at_utc": 1700000000.0,
                        "elapsed_seconds": 1.5,
                        "duration_clock": "monotonic",
                        "exit_code": 0,
                    }
                ],
            },
        )

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test(size=(120, 36)) as pilot:
                details = app.query_one("#details-view", RunDetailsView)
                details.display_run(RunInfo(run_dir))
                await pilot.pause()
                await pilot.pause()

                pkg_table = details.query_one("#packages-table", DataTable)
                sub_table = details.query_one("#subprocesses-table", DataTable)
                assert pkg_table.row_count == 1
                assert sub_table.row_count == 1

                pkg_row = pkg_table.get_row_at(0)
                assert str(pkg_row[0]) == "pkg[/][red]bad[/red]"
                assert str(pkg_row[1]) == "1.0[b]"
                assert "/tmp/src[/]/pkg" in str(pkg_row[2])
                assert getattr(pkg_row[0], "spans", []) == []

                sub_row = sub_table.get_row_at(0)
                assert str(sub_row[0]) == "grep [/] [red]needle[/red]"
                assert getattr(sub_row[0], "spans", []) == []

                # Force Textual compositor rendering of both tables to prove no MarkupError.
                svg = app.export_screenshot()
                assert isinstance(svg, str) and len(svg) > 0

        asyncio.run(_drive())

    def test_general_pane_guards_non_numeric_metrics_and_non_string_lock_fields(
        self, tmp_path, monkeypatch
    ):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.details import RunDetailsView

        monkeypatch.setattr(RunDetailsView, "refresh_live_metrics", lambda self: None)

        runs = tmp_path / "runs"
        # 1. Completed run with malformed numeric manifest fields and non-string hostname/status.
        bad_manifest_dir = _write_manifest(
            runs / "pubrun-badnum01",
            "badnum01",
            extra={
                "resources": {
                    "peak_rss_bytes": "not-a-number",
                    "peak_cpu_percent": True,
                },
                "hardware": {
                    "cpu": {"model": "TestCPU"},
                    "memory_total_bytes": {"unexpected": 123},
                },
            },
        )
        # 2. Negative/non-finite numeric fields.
        neg_manifest_dir = _write_manifest(
            runs / "pubrun-badnum02",
            "badnum02",
            extra={
                "resources": {
                    "peak_rss_bytes": -512,
                    "peak_cpu_percent": "inf",
                },
                "hardware": {
                    "memory_total_bytes": -1024,
                },
            },
        )
        # 3. Live running run with malformed live RSS/CPU/PID/hostname/status.
        live_dir = runs / "pubrun-badlive1"
        live_dir.mkdir(parents=True)

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                details = app.query_one("#details-view", RunDetailsView)

                info1 = RunInfo(bad_manifest_dir)
                info1.hostname = 98765  # type: ignore[assignment]
                info1.status = ["bad[/]status"]  # type: ignore[assignment]
                details.display_run(info1)
                await pilot.pause()
                rendered1 = str(details.query_one("#lbl-general-info").render())
                assert "Peak RSS Memory: -" in rendered1
                assert "Peak CPU usage: -" in rendered1
                assert "Total RAM:     -" in rendered1
                assert "Hostname:      98765" in rendered1
                assert "['BAD[/]STATUS']" in rendered1

                info2 = RunInfo(neg_manifest_dir)
                info2.manifest = json.loads((neg_manifest_dir / "manifest.json").read_text(encoding="utf-8"))
                info2.manifest["resources"]["peak_cpu_percent"] = float("nan")
                info2.manifest["hardware"]["memory_total_bytes"] = float("inf")
                details.display_run(info2)
                await pilot.pause()
                rendered2 = str(details.query_one("#lbl-general-info").render())
                assert "Peak RSS Memory: -" in rendered2
                assert "Peak CPU usage: -" in rendered2
                assert "Total RAM:     -" in rendered2

                live_info = RunInfo(live_dir)
                live_info.status = "running"
                live_info.pid = "[red]4242[/]"  # type: ignore[assignment]
                live_info.rss_bytes = "bad-rss"  # type: ignore[assignment]
                live_info.cpu_percent = False  # type: ignore[assignment]
                live_info.hostname = ["node[/]1"]  # type: ignore[assignment]
                details.display_run(live_info)
                await pilot.pause()
                rendered3 = str(details.query_one("#lbl-general-info").render())
                assert "Process PID:   [red]4242[/]" in rendered3
                assert "Live RSS Memory: -" in rendered3
                assert "Live CPU usage: -" in rendered3
                assert "Hostname:      ['node[/]1']" in rendered3

        asyncio.run(_drive())

    def test_details_pure_helpers_importable_without_textual_or_rich(self):
        import subprocess

        probe = (
            "import sys\n"
            "class _Block:\n"
            "    def find_spec(self, name, path, target=None):\n"
            "        if name == 'textual' or name.startswith('textual.') or name == 'rich' or name.startswith('rich.'):\n"
            "            raise ImportError(f'blocked {name}')\n"
            "        return None\n"
            "sys.meta_path.insert(0, _Block())\n"
            "from pubrun.tui.widgets import details\n"
            "assert details._filter_package_rows([{'name': 'a[/]', 'version': '1'}]) == [('a[/]', '1', 'Installed')]\n"
            "assert details._format_safe_bytes('bad') == '-'\n"
            "assert details._format_safe_bytes(True) == '-'\n"
            "assert details._format_safe_bytes(-1) == '-'\n"
            "assert details._format_safe_bytes(2048) == '2KB'\n"
            "assert details._format_safe_percent(float('nan')) == '-'\n"
            "assert details._format_safe_percent(12.5) == '12.5%'\n"
            "assert str(details._CellText('[/]')) == '[/]'\n"
            "assert details._CellText('numpy') == 'numpy'\n"
        )
        proc = subprocess.run(
            [sys.executable, "-c", probe],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"stdout={proc.stdout}\nstderr={proc.stderr}"


# --------------------------------------------------------------------------- #
# 66jeq-rop67 E-02: DiffView, LogViewer, RunResourcesView, RunsSidebar hardening
# --------------------------------------------------------------------------- #

class TestWidgetMarkupAndNonStringRunInfo:
    def test_diff_view_handles_bracketed_script_and_non_string_fields(self, tmp_path):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.diff import DiffView

        runs = tmp_path / "runs"
        d1 = _write_manifest(
            runs / "pubrun-gpu01",
            "[/]id12345",
            started_at=1000.0,
            extra={"invocation": {"script": {"basename": "train[gpu=0:1].py"}}},
        )
        d2 = _write_manifest(
            runs / "pubrun-gpu02",
            "id222222",
            started_at=2000.0,
            extra={"invocation": {"script": {"basename": "eval[red].py"}}},
        )

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test(size=(120, 36)) as pilot:
                await _show_tab(app, pilot, "tab-diff")
                view = app.query_one("#diff-view", DiffView)
                r1 = RunInfo(d1)
                r2 = RunInfo(d2)
                r2.script = 12345  # type: ignore[assignment]
                r2.run_id = 987654321  # type: ignore[assignment]
                view.populate_dropdowns([r1, r2])
                await pilot.pause()

                sel_a = view.query_one("#select-diff-a", Select)
                assert sel_a.value in {str(d1), str(d2)}
                svg = app.export_screenshot()
                assert isinstance(svg, str) and len(svg) > 0

        asyncio.run(_drive())

    def test_log_viewer_handles_bracketed_log_filenames(self, tmp_path):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.viewer import LogViewer

        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-blog0001", "blog0001")
        # Colon is an NTFS Alternate Data Stream separator on Windows; use ';' on win32.
        rank_log = "[rank=0:1].log" if os.name != "nt" else "[rank=0;1].log"
        (run_dir / rank_log).write_text("rank log line\n", encoding="utf-8")
        (run_dir / "[red]bad.log").write_text("red log line\n", encoding="utf-8")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test(size=(120, 36)) as pilot:
                await _show_tab(app, pilot, "tab-logs")
                viewer = app.query_one("#logs-view", LogViewer)
                viewer.display_run_logs(run_dir)
                await pilot.pause()
                names = [p.name for p in viewer.log_files]
                assert rank_log in names
                assert "[red]bad.log" in names
                out = _log_text(viewer.query_one("#log-content-area", RichLog))
                assert "log line" in out
                svg = app.export_screenshot()
                assert isinstance(svg, str) and len(svg) > 0

        asyncio.run(_drive())

    def test_resources_view_renders_bracketed_exception_text_literally(self, tmp_path, monkeypatch):
        from pubrun.report import diagnostics as diag_mod
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.resources import RunResourcesView

        def _boom(_path):
            raise RuntimeError("corrupt [/] [red]series[/red]")

        monkeypatch.setattr(diag_mod, "read_resource_series", _boom)

        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-resmk001", "resmk001")
        (run_dir / "events.jsonl").write_text("{}\n", encoding="utf-8")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test(size=(120, 36)) as pilot:
                await _show_tab(app, pilot, "tab-resources")
                view = app.query_one("#resources-view", RunResourcesView)
                view.display_run(RunInfo(run_dir))
                await pilot.pause()
                rendered = str(view.query_one("#resources-body").render())
                assert "corrupt [/] [red]series[/red]" in rendered
                svg = app.export_screenshot()
                assert isinstance(svg, str) and len(svg) > 0

        asyncio.run(_drive())

    def test_sidebar_renders_and_filters_non_string_run_info_fields(self, tmp_path):
        from textual.widgets import Tree
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.sidebar import RunsSidebar

        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-nonst001", "nonst001")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                sidebar = app.query_one("#sidebar", RunsSidebar)
                weird = RunInfo(run_dir)
                weird.run_id = 1234567890  # type: ignore[assignment]
                weird.script = ["train[gpu=0:1].py"]  # type: ignore[assignment]
                weird.args = {"epochs": 99}  # type: ignore[assignment]
                weird.status = {"custom": "odd"}  # type: ignore[assignment]
                sidebar.all_runs = [weird]

                sidebar._render_tree("")
                await pilot.pause()
                tree = sidebar.query_one("#runs-tree", Tree)
                assert len(tree.root.children) == 1
                lbl = str(tree.root.children[0].label)
                assert "12345678" in lbl
                assert "train[gpu=0:1].py" in lbl

                # Filter by each coerced non-string field.
                for query in ("123456", "gpu=0:1", "epochs", "odd"):
                    sidebar._render_tree(query)
                    await pilot.pause()
                    assert len(tree.root.children) == 1
                    assert tree.root.children[0].data is not None

                sidebar._render_tree("no-match-zzz")
                await pilot.pause()
                assert (
                    str(tree.root.children[0].label)
                    == "No runs match 'no-match-zzz' (Esc to clear)"
                )

        asyncio.run(_drive())


# --------------------------------------------------------------------------- #
# 66jeq-rop67 E-03: ConfigPanel non-string regex, malformed TOML preservation, notifications
# --------------------------------------------------------------------------- #

class TestConfigPanelPreservationAndSafety:
    def test_non_string_sensitive_keys_regex_loads_with_warning_and_no_crash(
        self, tmp_path, monkeypatch
    ):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.config import ConfigPanel

        monkeypatch.chdir(tmp_path)
        (tmp_path / ".pubrun.toml").write_text(
            '[redaction]\nsensitive_keys_regex = ["secret[/]", "[red]key"]\n',
            encoding="utf-8",
        )

        async def _drive():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test(notifications=True) as pilot:
                await pilot.pause()
                panel = app.query_one("#config-view", ConfigPanel)
                assert panel.query_one("#cfg-sensitive-regex", Input).value == ""
                assert any(
                    sev == "warning" and "sensitive_keys_regex" in msg
                    for msg, sev in notes
                )
                svg = app.export_screenshot()
                assert isinstance(svg, str) and len(svg) > 0

        asyncio.run(_drive())

    def test_save_settings_preserves_malformed_toml_and_notifies_safely(
        self, tmp_path, monkeypatch
    ):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.config import ConfigPanel

        monkeypatch.chdir(tmp_path)
        malformed = "[custom]\nkeep_me = true\n[broken [/]\nkey = \n"
        cfg_file = tmp_path / ".pubrun.toml"
        cfg_file.write_text(malformed, encoding="utf-8")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test(notifications=True) as pilot:
                await _show_tab(app, pilot, "tab-config")
                panel = app.query_one("#config-view", ConfigPanel)
                notes.clear()
                panel.save_settings()
                await pilot.pause()
                assert any(
                    sev == "error" and "refusing to overwrite" in msg.lower()
                    for msg, sev in notes
                )
                svg = app.export_screenshot()
                assert isinstance(svg, str) and len(svg) > 0

        asyncio.run(_drive())
        assert cfg_file.read_text(encoding="utf-8") == malformed

    def test_save_settings_preserves_non_utf8_toml_and_notifies_safely(
        self, tmp_path, monkeypatch
    ):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.config import ConfigPanel

        monkeypatch.chdir(tmp_path)
        raw_bytes = b"\xff\xfe[core]\noutput_dir = \"runs\"\n"
        cfg_file = tmp_path / ".pubrun.toml"
        cfg_file.write_bytes(raw_bytes)

        async def _drive():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test(notifications=True) as pilot:
                await _show_tab(app, pilot, "tab-config")
                panel = app.query_one("#config-view", ConfigPanel)
                notes.clear()
                panel.save_settings()
                await pilot.pause()
                assert any(
                    sev == "error" and "refusing to overwrite" in msg.lower()
                    for msg, sev in notes
                )

        asyncio.run(_drive())
        assert cfg_file.read_bytes() == raw_bytes

    def test_save_settings_refuses_directory_and_bracketed_regex_toast(
        self, tmp_path, monkeypatch
    ):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.config import ConfigPanel

        (tmp_path / ".pubrun.toml").mkdir()

        async def _drive_dir():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test(notifications=True) as pilot:
                await _show_tab(app, pilot, "tab-config")
                panel = app.query_one("#config-view", ConfigPanel)
                # Also verify invalid regex whose error message contains [/] renders safely.
                panel.query_one("#cfg-sensitive-regex", Input).value = "(?P<[/]>)"
                await pilot.pause()
                notes.clear()
                panel.save_settings()
                await pilot.pause()
                assert any(
                    sev == "error" and "regex" in msg.lower() and "[/]" in msg
                    for msg, sev in notes
                )

                panel.query_one("#cfg-sensitive-regex", Input).value = ""
                await pilot.pause()
                notes.clear()
                panel.save_settings()
                await pilot.pause()
                assert any(
                    sev == "error" and "not a regular file" in msg for msg, sev in notes
                )
                svg = app.export_screenshot()
                assert isinstance(svg, str) and len(svg) > 0

        asyncio.run(_drive_dir())
        assert (tmp_path / ".pubrun.toml").is_dir()

    def test_save_settings_refuses_symlink_target(self, tmp_path, monkeypatch):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.config import ConfigPanel

        external_toml = tmp_path / "external.toml"
        external_toml.write_text('[core]\noutput_dir = "keep"\n', encoding="utf-8")
        link_path = tmp_path / ".pubrun.toml"
        try:
            link_path.symlink_to(external_toml)
        except (OSError, NotImplementedError):
            pytest.skip("OS does not permit symlink creation")

        async def _drive_sym():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test(notifications=True) as pilot:
                await _show_tab(app, pilot, "tab-config")
                panel = app.query_one("#config-view", ConfigPanel)
                notes.clear()
                panel.save_settings()
                await pilot.pause()
                assert any(sev == "error" and "symlink" in msg.lower() for msg, sev in notes)

        asyncio.run(_drive_sym())
        assert link_path.is_symlink()
        assert external_toml.read_text(encoding="utf-8") == '[core]\noutput_dir = "keep"\n'


# --------------------------------------------------------------------------- #
# 66jeq-rop67 E-04: ConfirmDeleteModal markup/type safety & atomic symlink/collision-safe archive
# --------------------------------------------------------------------------- #

class TestActionsDeleteAndAtomicArchive:
    def test_confirm_delete_modal_and_handler_bracketed_and_non_string_run_id(
        self, tmp_path, monkeypatch
    ):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel, ConfirmDeleteModal

        runs = tmp_path / "runs"
        d_bracket = _write_manifest(runs / "pubrun-brack001", "[a=b:c]")
        d_non_str = _write_manifest(runs / "pubrun-int00001", "int00001")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test(notifications=True) as pilot:
                panel = app.query_one("#actions-view", ActionsPanel)

                # Bracketed run_id through ConfirmDeleteModal + handle_deletion_result.
                info_b = RunInfo(d_bracket)
                info_b.run_id = "[a=b:c][/]"
                panel.display_run(info_b)
                await pilot.pause()
                panel.query_one("#btn-delete-selected").press()
                for _ in range(20):
                    await pilot.pause()
                    if isinstance(app.screen, ConfirmDeleteModal) and len(app.screen.query("Label")) > 0:
                        break
                modal = app.screen
                assert isinstance(modal, ConfirmDeleteModal)
                rendered = " ".join(str(lbl.render()) for lbl in modal.query("Label"))
                assert "[a=b:c][" in rendered
                notes.clear()
                modal.dismiss(True)
                await pilot.pause()
                await pilot.pause()
                assert not d_bracket.exists()
                assert any(sev == "information" and "[a=b:c][" in msg for msg, sev in notes)

                # Non-string run_id through ConfirmDeleteModal + handle_deletion_result.
                info_i = RunInfo(d_non_str)
                info_i.run_id = 123456789  # type: ignore[assignment]
                panel.display_run(info_i)
                await pilot.pause()
                panel.query_one("#btn-delete-selected").press()
                for _ in range(20):
                    await pilot.pause()
                    if isinstance(app.screen, ConfirmDeleteModal) and len(app.screen.query("Label")) > 0:
                        break
                modal2 = app.screen
                assert isinstance(modal2, ConfirmDeleteModal)
                rendered2 = " ".join(str(lbl.render()) for lbl in modal2.query("Label"))
                assert "12345678" in rendered2
                notes.clear()
                modal2.dismiss(True)
                await pilot.pause()
                await pilot.pause()
                assert not d_non_str.exists()
                assert any(sev == "information" and "12345678" in msg for msg, sev in notes)
                svg = app.export_screenshot()
                assert isinstance(svg, str) and len(svg) > 0

        asyncio.run(_drive())

    def test_archive_atomic_cleanup_on_write_error_and_base_exception(
        self, tmp_path, monkeypatch
    ):
        import zipfile
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel

        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-atom0001", "atom0001")
        (run_dir / "stdout.log").write_text("payload\n", encoding="utf-8")

        def _fail_oserror(self, *args, **kwargs):
            raise OSError("disk full [/] [red]err")

        def _fail_base_exc(self, *args, **kwargs):
            raise KeyboardInterrupt("aborted")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test(notifications=True) as pilot:
                panel = app.query_one("#actions-view", ActionsPanel)
                panel.display_run(RunInfo(run_dir))
                await pilot.pause()

                # OSError mid-write cleans up temp file and leaves no partial zip.
                monkeypatch.setattr(zipfile.ZipFile, "write", _fail_oserror)
                notes.clear()
                panel.archive_selected_run()
                await pilot.pause()
                assert any(sev == "error" and "disk full [/]" in msg for msg, sev in notes)
                archive_dir = runs / "archive"
                assert list(archive_dir.glob("*.zip")) == []
                assert list(archive_dir.glob("*.tmp")) == []

                # BaseException mid-write also cleans up temp file via finally.
                monkeypatch.setattr(zipfile.ZipFile, "write", _fail_base_exc)
                with pytest.raises(KeyboardInterrupt):
                    panel.archive_selected_run()
                assert list(archive_dir.glob("*.zip")) == []
                assert list(archive_dir.glob("*.tmp")) == []

        asyncio.run(_drive())

    def test_archive_rejects_symlinked_run_dir_and_survives_symlink_loops(
        self, tmp_path, monkeypatch
    ):
        import zipfile
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel

        runs = tmp_path / "runs"
        real_dir = _write_manifest(runs / "pubrun-loop0001", "loop0001")
        (real_dir / "console.log").write_text("good log\n", encoding="utf-8")
        sub_dir = real_dir / "sub"
        sub_dir.mkdir()
        (sub_dir / "ok.txt").write_text("nested ok\n", encoding="utf-8")

        symlink_run_dir = runs / "pubrun-symlink1"
        try:
            symlink_run_dir.symlink_to(real_dir, target_is_directory=True)
            # Mutual symlink loop + parent directory loop inside real_dir.
            (real_dir / "loop_a").symlink_to(real_dir / "loop_b")
            (real_dir / "loop_b").symlink_to(real_dir / "loop_a")
            (sub_dir / "up_loop").symlink_to(real_dir, target_is_directory=True)
        except (OSError, NotImplementedError):
            pytest.skip("OS does not permit symlink creation")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test(notifications=True) as pilot:
                panel = app.query_one("#actions-view", ActionsPanel)

                # 1. Symlinked run_dir is rejected.
                sym_info = RunInfo(symlink_run_dir)
                sym_info.run_id = "symlink1"
                panel.display_run(sym_info)
                await pilot.pause()
                notes.clear()
                panel.archive_selected_run()
                await pilot.pause()
                assert any(sev == "error" and "symlink" in msg.lower() for msg, sev in notes)
                assert not (runs / "archive" / "symlink1.zip").exists()

                # 2. Regular run_dir containing symlink loops archives cleanly.
                panel.display_run(RunInfo(real_dir))
                await pilot.pause()
                notes.clear()
                panel.archive_selected_run()
                await pilot.pause()
                zip_path = runs / "archive" / "loop0001.zip"
                assert zip_path.exists()
                assert any(sev == "information" and "loop0001.zip" in msg for msg, sev in notes)
                with zipfile.ZipFile(zip_path) as zf:
                    assert sorted(zf.namelist()) == ["console.log", "manifest.json", "sub/ok.txt"]

        asyncio.run(_drive())

    def test_archive_collision_disambiguates_and_preserves_existing_archive(
        self, tmp_path, monkeypatch
    ):
        import zipfile
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel

        runs = tmp_path / "runs"
        run1 = _write_manifest(runs / "pubrun-col00001", "same_id")
        (run1 / "first.txt").write_text("from run 1\n", encoding="utf-8")
        run2 = _write_manifest(runs / "pubrun-col00002", "same_id")
        (run2 / "second.txt").write_text("from run 2\n", encoding="utf-8")
        run3 = _write_manifest(runs / "pubrun-col00003", "same_id")
        (run3 / "third.txt").write_text("from run 3\n", encoding="utf-8")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test(notifications=True) as pilot:
                panel = app.query_one("#actions-view", ActionsPanel)

                # First archive keeps {safe_stem}.zip.
                panel.display_run(RunInfo(run1))
                await pilot.pause()
                notes.clear()
                panel.archive_selected_run()
                await pilot.pause()
                z1 = runs / "archive" / "same_id.zip"
                assert z1.exists()
                assert notes == [
                    ("Created local unredacted archive (not share-safe): same_id.zip", "information")
                ]

                # Second archive disambiguates to same_id-2.zip and preserves same_id.zip.
                panel.display_run(RunInfo(run2))
                await pilot.pause()
                notes.clear()
                panel.archive_selected_run()
                await pilot.pause()
                z2 = runs / "archive" / "same_id-2.zip"
                assert z2.exists()
                assert notes == [
                    ("Created local unredacted archive (not share-safe): same_id-2.zip", "information")
                ]

                # Third archive disambiguates to same_id-3.zip.
                panel.display_run(RunInfo(run3))
                await pilot.pause()
                notes.clear()
                panel.archive_selected_run()
                await pilot.pause()
                z3 = runs / "archive" / "same_id-3.zip"
                assert z3.exists()
                assert notes == [
                    ("Created local unredacted archive (not share-safe): same_id-3.zip", "information")
                ]

                with zipfile.ZipFile(z1) as zf1:
                    assert sorted(zf1.namelist()) == ["first.txt", "manifest.json"]
                with zipfile.ZipFile(z2) as zf2:
                    assert sorted(zf2.namelist()) == ["manifest.json", "second.txt"]
                with zipfile.ZipFile(z3) as zf3:
                    assert sorted(zf3.namelist()) == ["manifest.json", "third.txt"]

        asyncio.run(_drive())

    def test_archive_survives_python38_runtime_error_symlink_loop(
        self, tmp_path, monkeypatch
    ):
        import zipfile
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel

        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-rtloop01", "rtloop01")
        (run_dir / "good.log").write_text("ok\n", encoding="utf-8")
        (run_dir / "loop_entry.txt").write_text("simulated loop\n", encoding="utf-8")

        orig_resolve = Path.resolve

        def _resolve_with_loop(self, strict=False):
            if self.name == "loop_entry.txt":
                raise RuntimeError("Symlink loop from loop_entry.txt")
            return orig_resolve(self, strict=strict)

        monkeypatch.setattr(Path, "resolve", _resolve_with_loop)

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test(notifications=True) as pilot:
                panel = app.query_one("#actions-view", ActionsPanel)
                panel.display_run(RunInfo(run_dir))
                await pilot.pause()
                notes.clear()
                panel.archive_selected_run()
                await pilot.pause()

                zip_path = runs / "archive" / "rtloop01.zip"
                assert zip_path.exists()
                assert notes == [
                    ("Created local unredacted archive (not share-safe): rtloop01.zip", "information")
                ]
                with zipfile.ZipFile(zip_path) as zf:
                    assert sorted(zf.namelist()) == ["good.log", "manifest.json"]

        asyncio.run(_drive())


# --------------------------------------------------------------------------- #
# 82vut-gez48: Modal markup safety, Escape/Enter shortcuts, and archive-delete guard
# --------------------------------------------------------------------------- #


class TestModalAndArchiveDestructiveRegressions:
    def test_confirm_bulk_prune_modal_markup_safety_escape_and_enter(self):
        from textual.app import App
        from textual.widgets import Button
        from pubrun.tui.widgets.actions import ConfirmBulkPruneModal

        class _Host(App):
            pass

        results = []

        async def _drive():
            app = _Host()
            async with app.run_test(size=(100, 30)) as pilot:
                modal = ConfirmBulkPruneModal(
                    matched_count=3,
                    total_size_bytes=4096,
                    older_than="[red]7d[/]",
                    status_filter="failed[/]",
                )
                app.push_screen(modal, lambda res: results.append(res))
                await _wait_until(
                    pilot,
                    lambda: (
                        isinstance(app.screen, ConfirmBulkPruneModal)
                        and len(app.screen.query("#input-confirm-bulk-yes")) > 0
                        and len(app.screen.query("#btn-confirm-bulk-prune")) > 0
                    ),
                )
                assert isinstance(app.screen, ConfirmBulkPruneModal)
                rendered = " ".join(str(lbl.render()) for lbl in modal.query("Label"))
                assert "[red]7d[/]" in rendered
                assert "failed[/]" in rendered
                svg = app.export_screenshot()
                assert isinstance(svg, str) and len(svg) > 0

                inp = modal.query_one("#input-confirm-bulk-yes", Input)
                btn = modal.query_one("#btn-confirm-bulk-prune", Button)
                assert btn.disabled is True
                inp.focus()
                await pilot.pause()

                inp.value = "nope"
                await pilot.pause()
                await pilot.press("enter")
                await pilot.pause()
                assert isinstance(app.screen, ConfirmBulkPruneModal)

                await pilot.press("escape")
                for _ in range(20):
                    await pilot.pause()
                    if not isinstance(app.screen, ConfirmBulkPruneModal):
                        break
                assert not isinstance(app.screen, ConfirmBulkPruneModal)
                assert results == [False]

                # Second open: typing "yes" + Enter returns True.
                modal2 = ConfirmBulkPruneModal(matched_count=1, total_size_bytes=512)
                app.push_screen(modal2, lambda res: results.append(res))
                await _wait_until(
                    pilot,
                    lambda: (
                        isinstance(app.screen, ConfirmBulkPruneModal)
                        and len(app.screen.query("#input-confirm-bulk-yes")) > 0
                        and len(app.screen.query("#btn-confirm-bulk-prune")) > 0
                    ),
                )
                inp2 = modal2.query_one("#input-confirm-bulk-yes", Input)
                inp2.focus()
                inp2.value = "yes"
                await pilot.pause()
                await pilot.press("enter")
                for _ in range(20):
                    await pilot.pause()
                    if not isinstance(app.screen, ConfirmBulkPruneModal):
                        break
                assert not isinstance(app.screen, ConfirmBulkPruneModal)
                assert results == [False, True]

        asyncio.run(_drive())

    def test_archive_delete_raw_active_run_shows_active_modal_and_escape_preserves(
        self, tmp_path, monkeypatch
    ):
        import os
        from textual.widgets import Checkbox
        from pubrun import status as status_mod
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel, ConfirmDeleteModal

        runs = tmp_path / "runs"
        active_dir = _write_manifest(
            runs / "pubrun-actarch1",
            "actarch1",
            extra={"status": {"outcome": "running"}},
        )
        (active_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "pid": os.getpid(),
                    "run_id": "actarch1",
                    "script": "train.py",
                    "hostname": "",
                    "started_at_utc": time.time(),
                }
            ),
            encoding="utf-8",
        )
        monkeypatch.setattr(status_mod, "is_same_process", lambda pid, *a, **kw: pid == os.getpid())

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test(size=(100, 30)) as pilot:
                await _show_tab(app, pilot, "tab-actions")
                panel = app.query_one("#actions-view", ActionsPanel)
                panel.display_run(RunInfo(active_dir))
                panel.query_one("#check-delete-raw", Checkbox).value = True
                await pilot.pause()

                notes.clear()
                panel.archive_selected_run()
                for _ in range(20):
                    await pilot.pause()
                    if isinstance(app.screen, ConfirmDeleteModal) and len(
                        app.screen.query("#dialog-title")
                    ) > 0:
                        break
                assert isinstance(app.screen, ConfirmDeleteModal)
                assert "CONFIRM ACTIVE RUN DELETION" in str(
                    app.screen.query_one("#dialog-title").render()
                )
                assert (runs / "archive" / "actarch1.zip").exists()

                await pilot.press("escape")
                for _ in range(20):
                    await pilot.pause()
                    if not isinstance(app.screen, ConfirmDeleteModal):
                        break
                assert not isinstance(app.screen, ConfirmDeleteModal)
                assert active_dir.exists()
                assert not any(sev == "error" for _, sev in notes)

        asyncio.run(_drive())


# --------------------------------------------------------------------------- #
# 54ves-jes61 (Set a1128-bugs): BUG-47..BUG-52 behavioral regressions
# --------------------------------------------------------------------------- #


class TestYr2awwMarkupSafety:
    """BUG-47: Toast markup safety, literal [REDACTED]/[imports]/[core], and bracketed labels."""

    def test_notifications_preserve_redacted_and_survive_bracketed_prune_criteria(
        self, tmp_path, monkeypatch
    ):
        from textual.widgets import Button
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets import actions as actions_mod
        from pubrun.tui.widgets.actions import ActionsPanel

        runs = tmp_path / "runs"
        run_dir = _write_manifest(
            runs / "pubrun-red00001",
            "red00001",
            extra={
                "invocation": {
                    "rerun_command": "python train.py --api-key [REDACTED]",
                }
            },
        )
        monkeypatch.setattr(actions_mod, "copy_to_clipboard", lambda _txt: True)

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test(size=(120, 36), notifications=True) as pilot:
                await _show_tab(app, pilot, "tab-actions")
                panel = app.query_one("#actions-view", ActionsPanel)
                panel.display_run(RunInfo(run_dir))
                await pilot.pause()

                # 1. Copy redacted rerun command -> Toast renders literal "[REDACTED]"
                panel.query_one("#btn-copy-rerun", Button).press()
                await pilot.pause()
                await pilot.pause()
                toasts = list(app.screen.query("Toast"))
                assert toasts
                toast_texts = [str(t.render()) for t in toasts]
                assert any("[REDACTED]" in txt for txt in toast_texts)

                # 2. Invalid prune criteria containing [/bad] -> Toast renders without MarkupError
                panel.query_one("#input-clean-older", Input).value = "[/bad]"
                await pilot.pause()
                panel.query_one("#btn-prune-execute", Button).press()
                await pilot.pause()
                await pilot.pause()
                svg = app.export_screenshot()
                assert isinstance(svg, str) and len(svg) > 0
                toasts_after = [str(t.render()) for t in app.screen.query("Toast")]
                assert any("[/bad]" in txt for txt in toasts_after)

        asyncio.run(_drive())

    def test_config_panel_renders_bracketed_section_names_and_redacted_literally(
        self, tmp_path
    ):
        from textual.widgets import Checkbox, Label, Static
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.config import ConfigPanel

        async def _drive():
            app = PubrunTUIApp(output_dir=str(tmp_path / "runs"))
            async with app.run_test(size=(120, 40), notifications=True) as pilot:
                await _show_tab(app, pilot, "tab-config")
                panel = app.query_one("#config-view", ConfigPanel)

                label_texts = [str(lbl.render()) for lbl in panel.query(Label)]
                assert any("[imports].mode" in txt for txt in label_texts)

                hint_text = str(panel.query_one("#cfg-imports-mode-hint", Static).render())
                assert "[imports].mode" in hint_text
                assert "[core].auto_start" in hint_text

                auto_start_text = str(panel.query_one("#cfg-auto-start", Checkbox).render())
                assert "[core].auto_start" in auto_start_text

                redact_sel = panel.query_one("#cfg-redact-repr", Select)
                select_child_texts = [str(w.render()) for w in redact_sel.query("*")]
                assert any("Redacted [REDACTED]" in txt for txt in select_child_texts)

                svg = app.export_screenshot()
                assert isinstance(svg, str) and len(svg) > 0

        asyncio.run(_drive())

    def test_diff_view_and_log_viewer_survive_closing_tag_names(self, tmp_path):
        from textual.widgets import Button
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.diff import DiffView
        from pubrun.tui.widgets.viewer import LogViewer

        runs = tmp_path / "runs"
        d1 = _write_manifest(
            runs / "pubrun-dtag0001",
            "dtag0001",
            started_at=1000.0,
            extra={"invocation": {"script": {"basename": "[/bar].py"}}},
        )
        d2 = _write_manifest(
            runs / "pubrun-dtag0002",
            "dtag0002",
            started_at=2000.0,
            extra={"invocation": {"script": {"basename": "normal.py"}}},
        )
        # Bracketed style-syntax-breaking and tag-like filenames valid on POSIX/Windows filesystems.
        # Colon denotes an NTFS Alternate Data Stream on Windows; use ';' on win32.
        bad_log = "[bad=1:2].log" if os.name != "nt" else "[bad=1;2].log"
        (d2 / bad_log).write_text("bad style log line\n", encoding="utf-8")
        (d2 / "[red]bad.log").write_text("red tag log line\n", encoding="utf-8")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test(size=(120, 36), notifications=True) as pilot:
                await _show_tab(app, pilot, "tab-diff")
                diff_view = app.query_one("#diff-view", DiffView)
                assert str(d1) in {
                    val for _, val in getattr(diff_view.query_one("#select-diff-a", Select), "_options", [])
                }
                svg_diff = app.export_screenshot()
                assert isinstance(svg_diff, str) and len(svg_diff) > 0

                await _show_tab(app, pilot, "tab-logs")
                viewer = app.query_one("#logs-view", LogViewer)
                viewer.display_run_logs(d2)
                await pilot.pause()
                assert bad_log in [p.name for p in viewer.log_files]
                assert "[red]bad.log" in [p.name for p in viewer.log_files]
                sel_texts = [str(w.render()) for w in viewer.query_one("#select-log-file", Select).query("*")]
                assert any(bad_log in txt for txt in sel_texts)
                # Refresh rescan also keeps Text(f.name) markup-safe.
                viewer.query_one("#btn-refresh-log", Button).press()
                await pilot.pause()
                assert bad_log in [p.name for p in viewer.log_files]
                svg_logs = app.export_screenshot()
                assert isinstance(svg_logs, str) and len(svg_logs) > 0

        asyncio.run(_drive())


class TestYr2awwPruneDeleteArchiveAndRerun:
    """BUG-48 & BUG-49: Confirmed-only bulk prune/delete TOCTOU, archive safety, exec rerun."""

    def test_bulk_prune_toctou_deletes_only_confirmed_snapshot_not_new_run(
        self, tmp_path, monkeypatch
    ):
        from textual.widgets import Button
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel, ConfirmBulkPruneModal

        runs = tmp_path / "runs"
        old1 = _write_manifest(
            runs / "pubrun-snap0001", "snap0001", started_at=time.time() - 30 * 86400
        )
        old2 = _write_manifest(
            runs / "pubrun-snap0002", "snap0002", started_at=time.time() - 40 * 86400
        )
        late_matching: Path = runs / "pubrun-late0003"

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test(notifications=True) as pilot:
                await _show_tab(app, pilot, "tab-actions")
                panel = app.query_one("#actions-view", ActionsPanel)
                panel.display_run(RunInfo(old1))
                panel.query_one("#input-clean-older", Input).value = "7d"
                await pilot.pause()

                panel.query_one("#btn-prune-execute", Button).press()
                await _wait_until(
                    pilot,
                    lambda: (
                        isinstance(app.screen, ConfirmBulkPruneModal)
                        and len(app.screen.query("#input-confirm-bulk-yes")) > 0
                        and len(app.screen.query("#btn-confirm-bulk-prune")) > 0
                    ),
                )
                modal = app.screen
                assert isinstance(modal, ConfirmBulkPruneModal)
                assert modal.matched_count == 2

                # A third matching run appears AFTER the user previewed 2 runs.
                _write_manifest(late_matching, "late0003", started_at=time.time() - 50 * 86400)
                assert late_matching.exists()

                cleared_selection = []
                orig_display = panel.display_run

                def _spy_display(info):
                    if info is None:
                        cleared_selection.append(True)
                    return orig_display(info)

                monkeypatch.setattr(panel, "display_run", _spy_display)

                modal.query_one("#input-confirm-bulk-yes", Input).value = "yes"
                confirm_btn = modal.query_one("#btn-confirm-bulk-prune", Button)
                await _wait_until(pilot, lambda: not confirm_btn.disabled)
                assert confirm_btn.disabled is False
                confirm_btn.press()
                await _wait_until(
                    pilot,
                    lambda: (
                        not isinstance(app.screen, ConfirmBulkPruneModal)
                        and not old1.exists()
                        and not old2.exists()
                        and panel.run_info is not None
                        and panel.run_info.run_dir == late_matching
                    ),
                )

                assert not old1.exists()
                assert not old2.exists()
                assert late_matching.exists()
                assert cleared_selection == [True]
                # RefreshSidebar re-selects the surviving late_matching run instead of deleted old1.
                assert panel.run_info is not None
                assert panel.run_info.run_dir == late_matching
                assert any("deleted 2 run(s)" in msg for msg, _ in notes)

        asyncio.run(_drive())

    def test_single_run_delete_snapshot_deletes_confirmed_run_after_selection_changes(
        self, tmp_path, monkeypatch
    ):
        from textual.widgets import Button
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel, ConfirmDeleteModal

        runs = tmp_path / "runs"
        run_a = _write_manifest(runs / "pubrun-sela0001", "sela0001")
        run_b = _write_manifest(runs / "pubrun-selb0002", "selb0002")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test(notifications=True) as pilot:
                await _show_tab(app, pilot, "tab-actions")
                panel = app.query_one("#actions-view", ActionsPanel)
                panel.display_run(RunInfo(run_a))
                await pilot.pause()

                panel.query_one("#btn-delete-selected", Button).press()
                await _wait_until(
                    pilot,
                    lambda: (
                        isinstance(app.screen, ConfirmDeleteModal)
                        and len(app.screen.query("#input-confirm-yes")) > 0
                        and len(app.screen.query("#btn-confirm-del")) > 0
                    ),
                )
                modal = app.screen
                assert isinstance(modal, ConfirmDeleteModal)

                # Selection mutates to run_b before user confirms deletion of run_a.
                panel.display_run(RunInfo(run_b))
                await pilot.pause()
                assert panel.run_info is not None and panel.run_info.run_dir == run_b

                modal.query_one("#input-confirm-yes", Input).value = "yes"
                confirm_btn = modal.query_one("#btn-confirm-del", Button)
                await _wait_until(pilot, lambda: not confirm_btn.disabled)
                assert confirm_btn.disabled is False
                confirm_btn.press()
                await _wait_until(
                    pilot,
                    lambda: not isinstance(app.screen, ConfirmDeleteModal) and not run_a.exists(),
                )

                assert not run_a.exists()
                assert run_b.exists()
                assert panel.run_info is not None
                assert panel.run_info.run_dir == run_b

        asyncio.run(_drive())

    def test_archive_failure_preserves_existing_archive_and_refuses_escape_and_symlinks(
        self, tmp_path, monkeypatch
    ):
        import zipfile
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel

        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-keep0001", "keep0001")
        (run_dir / "stdout.log").write_text("payload\n", encoding="utf-8")
        outside_run = _write_manifest(tmp_path / "outside_runs" / "pubrun-out00001", "out00001")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test(notifications=True) as pilot:
                panel = app.query_one("#actions-view", ActionsPanel)

                # 1. Create a valid archive first, then fail a second archive write for the same run_id.
                panel.display_run(RunInfo(run_dir))
                await pilot.pause()
                panel.archive_selected_run()
                await pilot.pause()
                existing_zip = runs / "archive" / "keep0001.zip"
                assert existing_zip.exists()
                existing_bytes = existing_zip.read_bytes()

                def _fail_write(self, *args, **kwargs):
                    raise OSError("simulated disk error")

                monkeypatch.setattr(zipfile.ZipFile, "write", _fail_write)
                notes.clear()
                panel.archive_selected_run()
                await pilot.pause()
                assert any(sev == "error" and "Archive failed:" in msg for msg, sev in notes)
                assert existing_zip.read_bytes() == existing_bytes
                assert sorted(p.name for p in (runs / "archive").glob("*.zip")) == ["keep0001.zip"]
                assert list((runs / "archive").glob("*.tmp")) == []

                # 2. Outside-root run_dir is rejected upfront with no zip created.
                panel.display_run(RunInfo(outside_run))
                await pilot.pause()
                notes.clear()
                panel.archive_selected_run()
                await pilot.pause()
                assert any(sev == "error" and "outside output root" in msg for msg, sev in notes)
                assert not (runs / "archive" / "out00001.zip").exists()
                assert outside_run.exists()

                # 3. Symlinked archive destination path is refused.
                sym_target = tmp_path / "do_not_touch.txt"
                sym_target.write_text("untouched", encoding="utf-8")
                sym_zip = runs / "archive" / "symzip01.zip"
                sym_run = _write_manifest(runs / "pubrun-symzip01", "symzip01")
                try:
                    sym_zip.symlink_to(sym_target)
                except (OSError, NotImplementedError):
                    return
                panel.display_run(RunInfo(sym_run))
                await pilot.pause()
                notes.clear()
                panel.archive_selected_run()
                await pilot.pause()
                assert any(sev == "error" and "symlink" in msg.lower() for msg, sev in notes)
                assert sym_target.read_text(encoding="utf-8") == "untouched"

        asyncio.run(_drive())

    def test_actions_display_run_falls_back_to_exec_lock_when_manifest_rerun_empty(
        self, tmp_path, monkeypatch
    ):
        import types
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets import actions as actions_mod
        from pubrun.tui.widgets.actions import ActionsPanel

        monkeypatch.setattr(actions_mod, "sys", types.SimpleNamespace(platform="linux"))
        assert (
            actions_mod._build_rerun_command(
                {"exec_wrapper": True, "sys_argv": ["./mybin", "--flag"], "cwd": "/tmp/run"}
            )
            == "cd /tmp/run && ./mybin --flag"
        )
        assert actions_mod._build_rerun_command({"exec_wrapper": True, "cwd": "/tmp/run"}) == "-"

        runs = tmp_path / "runs"
        run_dir = _write_manifest(
            runs / "pubrun-execfb01",
            "execfb01",
            extra={
                "status": {"outcome": "running"},
                "invocation": {
                    "entrypoint_type": "exec",
                    "rerun_command": "",
                },
            },
        )
        (run_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "pid": 999999,
                    "run_id": "execfb01",
                    "exec_wrapper": True,
                    "sys_argv": ["./solver", "--threads", "4"],
                    "cwd": "/tmp/work",
                    "hostname": "elsewhere-host",
                    "started_at_utc": time.time(),
                }
            ),
            encoding="utf-8",
        )

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                panel = app.query_one("#actions-view", ActionsPanel)
                panel.display_run(RunInfo(run_dir))
                await pilot.pause()
                assert panel.rerun_command == "cd /tmp/work && ./solver --threads 4"
                assert "python" not in panel.rerun_command

        asyncio.run(_drive())


class TestYr2awwResourcesSecurityAndBounds:
    """BUG-52: RunResourcesView symlink refusal and MAX_EVENTS_BYTES bounded tail reads."""

    def test_resources_view_refuses_valid_and_dangling_symlink_events_jsonl(
        self, tmp_path, monkeypatch
    ):
        from pubrun.report import diagnostics as diag_mod
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.resources import RunResourcesView

        called = []

        def _spy_reader(path):
            called.append(path)
            return {"timestamps": []}

        monkeypatch.setattr(diag_mod, "read_resource_series", _spy_reader)

        runs = tmp_path / "runs"
        valid_dir = _write_manifest(runs / "pubrun-resv0001", "resv0001")
        dangling_dir = _write_manifest(runs / "pubrun-resd0002", "resd0002")
        outside = tmp_path / "outside_events.jsonl"
        outside.write_text(
            json.dumps(
                {
                    "type": "resource_sample",
                    "timestamp_utc": 1700000000.0,
                    "payload": {"rss_bytes": 1048576, "cpu_percent": 25.0},
                }
            )
            + "\n",
            encoding="utf-8",
        )
        try:
            (valid_dir / "events.jsonl").symlink_to(outside)
            (dangling_dir / "events.jsonl").symlink_to(tmp_path / "does_not_exist.jsonl")
        except (OSError, NotImplementedError):
            pytest.skip("OS does not permit symlink creation")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-resources")
                view = app.query_one("#resources-view", RunResourcesView)

                view.display_run(RunInfo(valid_dir))
                await pilot.pause()
                rendered_valid = str(view.query_one("#resources-body").render())
                assert "symlink" in rendered_valid.lower()

                view.display_run(RunInfo(dangling_dir))
                await pilot.pause()
                rendered_dangling = str(view.query_one("#resources-body").render())
                assert "symlink" in rendered_dangling.lower()

        asyncio.run(_drive())
        assert called == []

    def test_resources_view_bounds_oversized_events_jsonl_and_shows_truncation_notice(
        self, tmp_path, monkeypatch
    ):
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets import resources as res_mod
        from pubrun.tui.widgets.resources import RunResourcesView

        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-big00001", "big00001")
        events_path = run_dir / "events.jsonl"

        early_sample = json.dumps(
            {
                "type": "resource_sample",
                "timestamp_utc": 1700000001.0,
                "payload": {"rss_bytes": 999 * 1024 * 1024, "cpu_percent": 99.0},
            }
        )
        tail_sample = json.dumps(
            {
                "type": "resource_sample",
                "timestamp_utc": 1700000099.0,
                "payload": {"rss_bytes": 16 * 1024 * 1024, "cpu_percent": 12.5},
            }
        )
        # Keep the test fast by patching MAX_EVENTS_BYTES and _MAX_EVENT_LINE_BYTES to small values.
        monkeypatch.setattr(res_mod, "MAX_EVENTS_BYTES", 4096)
        monkeypatch.setattr(res_mod, "_MAX_EVENT_LINE_BYTES", 512)

        filler_line = json.dumps({"type": "note", "payload": {"pad": "x" * 200}})
        oversized_line = json.dumps(
            {
                "type": "resource_sample",
                "timestamp_utc": 1700000050.0,
                "payload": {"rss_bytes": 777 * 1024 * 1024, "cpu_percent": 88.0, "blob": "y" * 1000},
            }
        )
        with open(events_path, "w", encoding="utf-8") as f:
            f.write(early_sample + "\n")
            for _ in range(30):
                f.write(filler_line + "\n")
            f.write(oversized_line + "\n")
            f.write(tail_sample + "\n")

        assert events_path.stat().st_size > 4096

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-resources")
                view = app.query_one("#resources-view", RunResourcesView)
                view.display_run(RunInfo(run_dir))
                await pilot.pause()
                rendered = str(view.query_one("#resources-body").render())
                assert "[Truncated:" in rendered
                assert "16.0 MB" in rendered
                assert "12.5%" in rendered
                # Neither the out-of-window early sample (999 MB) nor oversized line (777 MB) was parsed.
                assert "999.0 MB" not in rendered
                assert "777.0 MB" not in rendered

        asyncio.run(_drive())


class TestYr2awwLiveRefreshAndLogViewerRescan:
    """BUG-51: Live-run completion cross-tab sync and LogViewer refresh rescan."""

    def test_live_run_completion_syncs_selected_run_sidebar_diff_and_tabs_without_double_hydrate(
        self, tmp_path, monkeypatch
    ):
        import os
        from pubrun import status as status_mod
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.actions import ActionsPanel
        from pubrun.tui.widgets.details import RunDetailsView
        from pubrun.tui.widgets.diff import DiffView
        from pubrun.tui.widgets.sidebar import RunsSidebar

        runs = tmp_path / "runs"
        live_dir = runs / "pubrun-sync0001"
        live_dir.mkdir(parents=True)
        lock_path = live_dir / ".pubrun.lock"
        lock_path.write_text(
            json.dumps(
                {
                    "pid": os.getpid(),
                    "run_id": "sync0001",
                    "script": "train.py",
                    "argv": ["--epochs", "1"],
                    "hostname": "",
                    "started_at_utc": time.time() - 5.0,
                }
            ),
            encoding="utf-8",
        )
        monkeypatch.setattr(status_mod, "is_same_process", lambda pid, *a, **kw: pid == os.getpid())

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test() as pilot:
                await pilot.pause()
                details = app.query_one("#details-view", RunDetailsView)
                sidebar = app.query_one("#sidebar", RunsSidebar)
                actions = app.query_one("#actions-view", ActionsPanel)
                diff_view = app.query_one("#diff-view", DiffView)

                assert app.selected_run_info is not None
                assert app.selected_run_info.status == "running"

                # Switch to tab-actions while running so tab-actions is active and must re-render on finalize.
                await _show_tab(app, pilot, "tab-actions")
                assert actions.run_info is not None
                assert actions.run_info.status == "running"
                assert actions.raw_manifest is None

                # Spy on details.display_run to ensure no double-hydration occurs.
                display_calls = []
                orig_display = details.display_run

                def _spy_display(info):
                    display_calls.append(info.status)
                    return orig_display(info)

                monkeypatch.setattr(details, "display_run", _spy_display)

                # Finalize the run on disk: remove lock and write manifest.json.
                lock_path.unlink()
                _write_manifest(
                    live_dir,
                    "sync0001",
                    extra={
                        "invocation": {
                            "script": {"basename": "train.py"},
                            "rerun_command": "python train.py --finalized",
                        }
                    },
                )

                notes.clear()
                details.refresh_live_metrics()
                await app.workers.wait_for_complete()
                await pilot.pause()
                await pilot.pause()

                # 1. RunDetailsView hydrated exactly once.
                assert display_calls == ["completed"]
                # 2. App selected_run_info updated.
                assert app.selected_run_info is not None
                assert app.selected_run_info.status == "completed"
                # 3. Active tab-actions re-rendered immediately with finalized manifest & rerun command.
                assert actions.run_info is not None
                assert actions.run_info.status == "completed"
                assert actions.rerun_command == "python train.py --finalized"
                assert actions.raw_manifest is not None
                # 4. Sidebar and DiffView dropdowns reloaded silently (no refresh toast).
                assert sidebar.all_runs[0].status == "completed"
                select_a = diff_view.query_one("#select-diff-a", Select)
                raw_legal = getattr(select_a, "_legal_values", None)
                if raw_legal is None:
                    raw_legal = [val for _, val in getattr(select_a, "_options", [])]
                assert str(live_dir) in raw_legal
                assert not any("refreshed" in msg.lower() for msg, _ in notes)

                # 5. Stale RunFinalized for a different run_dir is ignored.
                other_dir = _write_manifest(runs / "pubrun-stale002", "stale002")
                stale_info = RunInfo(other_dir)
                details.post_message(RunDetailsView.RunFinalized(stale_info))
                await pilot.pause()
                assert app.selected_run_info.run_dir == live_dir

        asyncio.run(_drive())

    def test_log_viewer_refresh_discovers_newly_created_stdout_log(self, tmp_path):
        from textual.widgets import Button
        from pubrun.tui.app import PubrunTUIApp
        from pubrun.tui.widgets.viewer import LogViewer

        runs = tmp_path / "runs"
        run_dir = _write_manifest(runs / "pubrun-newlog01", "newlog01")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-logs")
                viewer = app.query_one("#logs-view", LogViewer)
                select = viewer.query_one("#select-log-file", Select)
                log_area = viewer.query_one("#log-content-area", RichLog)

                assert viewer.log_files == []
                assert select.value == _SELECT_EMPTY_VALUE
                assert "No log files found" in _log_text(log_area)

                # Create stdout.log while viewing the empty Logs tab and click Refresh.
                (run_dir / "stdout.log").write_text("fresh stdout output\n", encoding="utf-8")
                viewer.query_one("#btn-refresh-log", Button).press()
                await pilot.pause()
                assert [p.name for p in viewer.log_files] == ["stdout.log"]
                assert select.value == str(run_dir / "stdout.log")
                assert "fresh stdout output" in _log_text(log_area)

                # Add stderr.log and append to stdout.log -> Refresh keeps stdout.log selected and lists stderr.log.
                (run_dir / "stderr.log").write_text("fresh stderr\n", encoding="utf-8")
                (run_dir / "stdout.log").write_text("fresh stdout output\nsecond line\n", encoding="utf-8")
                viewer.query_one("#btn-refresh-log", Button).press()
                await pilot.pause()
                assert [p.name for p in viewer.log_files] == ["stdout.log", "stderr.log"]
                assert select.value == str(run_dir / "stdout.log")
                assert "second line" in _log_text(log_area)

                # Remove stdout.log -> Refresh falls back to remaining stderr.log.
                (run_dir / "stdout.log").unlink()
                viewer.query_one("#btn-refresh-log", Button).press()
                await pilot.pause()
                assert [p.name for p in viewer.log_files] == ["stderr.log"]
                assert select.value == str(run_dir / "stderr.log")
                assert "fresh stderr" in _log_text(log_area)

        asyncio.run(_drive())
