"""Textual Pilot tests for TUI wiring and widget failure paths (IPD 47yaf-tef30, Set test-audit)."""

import asyncio
import json
import shutil
import subprocess
import sys
import time
import types
import zipfile
from pathlib import Path

import pytest

pytest.importorskip("textual")

try:
    import tomllib
except ImportError:
    import tomli as tomllib  # type: ignore[no-redef]

from textual.widgets import Button, Checkbox, Input, RichLog, Select, TabbedContent, Tree  # noqa: E402

from pubrun.config import load_local_config  # noqa: E402
from pubrun.report.methods import generate_report  # noqa: E402
from pubrun.report.utils import hydrate_manifest  # noqa: E402
from pubrun.status import RunInfo  # noqa: E402
from pubrun.tui.app import PubrunTUIApp  # noqa: E402
from pubrun.tui.widgets import actions as actions_mod  # noqa: E402
from pubrun.tui.widgets import details as details_mod  # noqa: E402
from pubrun.tui.widgets import sidebar as sidebar_mod  # noqa: E402
from pubrun.tui.widgets.actions import ActionsPanel, ConfirmDeleteModal, copy_to_clipboard  # noqa: E402
from pubrun.tui.widgets.config import ConfigPanel, _SELECT_EMPTY_VALUE, dict_to_toml  # noqa: E402
from pubrun.tui.widgets.details import RunDetailsView  # noqa: E402
from pubrun.tui.widgets.diff import DiffView  # noqa: E402
from pubrun.tui.widgets.resources import RunResourcesView  # noqa: E402
from pubrun.tui.widgets.sidebar import RunsSidebar  # noqa: E402
from pubrun.tui.widgets.viewer import LogViewer  # noqa: E402


@pytest.fixture(autouse=True)
def _isolated_config(tmp_path, monkeypatch):
    """Isolate user/global config and color/profile env vars for every TUI test."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "xdg"))
    monkeypatch.setenv("APPDATA", str(tmp_path / "appdata"))
    monkeypatch.setenv("NO_COLOR", "1")
    monkeypatch.delenv("PUBRUN_PROFILE", raising=False)
    monkeypatch.delenv("PUBRUN_META_REF", raising=False)
    monkeypatch.delenv("PUBRUN_OUTPUT_DIR", raising=False)
    monkeypatch.delenv("PUBRUN_IMPORT_MODE", raising=False)


def _write_run(runs, run_id, script="train.py", age=60.0, extra=None, logs=None):
    run_dir = Path(runs) / f"pubrun-{run_id}"
    run_dir.mkdir(parents=True, exist_ok=True)
    data = {
        "schema_version": "1.0",
        "run": {"run_id": run_id},
        "status": {"outcome": "completed", "exit_code": 0},
        "timing": {"started_at_utc": time.time() - age},
        "invocation": {
            "script": {"basename": script},
            "rerun_command": f"python {script}",
        },
    }
    if extra:
        data.update(extra)
    (run_dir / "manifest.json").write_text(json.dumps(data), encoding="utf-8")
    if logs:
        for rel_name, content in logs.items():
            log_path = run_dir / rel_name
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(content, encoding="utf-8")
    return run_dir


def _capture_notifications(app, monkeypatch):
    notes = []
    orig = app.notify

    def _notify(message, *, severity="information", **kwargs):
        notes.append((str(message), severity))
        return orig(message, severity=severity, **kwargs)

    monkeypatch.setattr(app, "notify", _notify)
    return notes


def _capture_posts(app, monkeypatch):
    posted = []
    orig = app.post_message

    def _post(msg):
        posted.append(type(msg).__name__)
        return orig(msg)

    monkeypatch.setattr(app, "post_message", _post)
    return posted


def _log_lines(log):
    return [line.text for line in log.lines]


def _general_text(app):
    return str(app.query_one("#lbl-general-info").render())


def _tree_labels(app):
    tree = app.query_one("#runs-tree", Tree)
    return [str(child.label) for child in tree.root.children]


async def _show_tab(app, pilot, tab_id):
    app.query_one("#workspace-tabs", TabbedContent).active = tab_id
    await pilot.pause()
    await pilot.pause()


async def _wait_until(pilot, predicate, max_pauses=40):
    """Pause until ``predicate()`` becomes true (accommodates slow CI runners)."""
    for _ in range(max_pauses):
        await pilot.pause(0.02)
        if predicate():
            return


_MODAL_REQUIRED_SELECTORS = {
    "ConfirmBulkPruneModal": (
        "#input-confirm-bulk-yes",
        "#btn-confirm-bulk-prune",
        "#btn-cancel-bulk-prune",
    ),
    "ConfirmDeleteModal": (
        "#input-confirm-yes",
        "#btn-confirm-del",
        "#btn-cancel-del",
    ),
}


async def _wait_for_modal(app, pilot, modal_cls, selector, max_pauses=50):
    """Wait until ``modal_cls`` is active and ``selector`` (and standard modal controls) are mounted."""
    requested = (selector,) if isinstance(selector, str) else tuple(selector)
    selectors = tuple(dict.fromkeys((*requested, *_MODAL_REQUIRED_SELECTORS.get(modal_cls.__name__, ()))))
    for _ in range(max_pauses):
        await pilot.pause(0.02)
        if isinstance(app.screen, modal_cls) and all(
            len(app.screen.query(sel)) > 0 for sel in selectors
        ):
            return app.screen
    assert isinstance(app.screen, modal_cls)
    for sel in selectors:
        app.screen.query_one(sel)
    return app.screen


async def _wait_button_enabled(pilot, modal, selector: str, max_pauses: int = 40) -> Button:
    """Wait until ``modal``'s confirmation button finishes enabling after Input.Changed."""
    btn = modal.query_one(selector, Button)
    for _ in range(max_pauses):
        if not btn.disabled:
            return btn
        await pilot.pause(0.02)
    assert btn.disabled is False
    return btn


def _run_app(runs, body, monkeypatch):
    result = {}

    async def _drive():
        app = PubrunTUIApp(output_dir=str(runs))
        notes = _capture_notifications(app, monkeypatch)
        async with app.run_test() as pilot:
            await body(app, pilot, notes)
            result["running"] = app.is_running
        result["return_code"] = app.return_code

    asyncio.run(_drive())
    return result


def _render_details(tmp_path, run_dir, monkeypatch):
    captured = {}

    async def _body(app, pilot, notes):
        details = app.query_one("#details-view", RunDetailsView)
        details.display_run(RunInfo(run_dir))
        await pilot.pause()
        captured["text"] = _general_text(app)

    _run_app(tmp_path / "runs", _body, monkeypatch)
    return captured["text"]


# --------------------------------------------------------------------------- #
# E-02: App wiring (tree selection -> all four panes; sidebar toggle)
# --------------------------------------------------------------------------- #


class TestAppWiring:
    def test_tree_selection_updates_details_logs_resources_and_actions(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        _write_run(runs, "aaaa1111", script="train.py", age=10, logs={"console.log": "train log\n"})
        _write_run(runs, "bbbb2222", script="eval.py", age=20, logs={"console.log": "eval log\n"})

        async def _body(app, pilot, notes):
            await pilot.pause()
            assert _tree_labels(app) == [
                "train.py [aaaa1111] • COMPLETED",
                "eval.py [bbbb2222] • COMPLETED",
            ]
            tree = app.query_one("#runs-tree", Tree)
            tree.select_node(tree.root.children[1])
            await pilot.pause()
            await pilot.pause()

            assert app.selected_run_info is not None
            assert app.selected_run_info.run_id == "bbbb2222"
            assert "  Run ID:        bbbb2222" in _general_text(app).splitlines()

            # Inactive tabs stay lazy until activated.
            assert app.query_one("#logs-view", LogViewer).run_dir is None
            assert app.query_one("#resources-view", RunResourcesView).run_info is None
            assert app.query_one("#actions-view", ActionsPanel).run_info is None

            await _show_tab(app, pilot, "tab-logs")
            assert [p.name for p in app.query_one("#logs-view", LogViewer).log_files] == [
                "console.log"
            ]

            await _show_tab(app, pilot, "tab-resources")
            assert str(app.query_one("#resources-body").render()).startswith(
                "No resource samples recorded for this run"
            )

            await _show_tab(app, pilot, "tab-actions")
            assert app.query_one("#actions-view", ActionsPanel).rerun_command == "python eval.py"

        res = _run_app(runs, _body, monkeypatch)
        assert res["return_code"] in (None, 0)

    def test_tree_selection_of_run_with_null_remote_url_keeps_app_running(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        _write_run(runs, "null0001", extra={"git": {"commit": "c" * 40, "remote_url": None}})

        async def _body(app, pilot, notes):
            await pilot.pause()
            tree = app.query_one("#runs-tree", Tree)
            tree.select_node(tree.root.children[0])
            await pilot.pause()
            await pilot.pause()
            assert "  Remote URL:     -" in _general_text(app).splitlines()

        res = _run_app(runs, _body, monkeypatch)
        assert res["running"] is True
        assert res["return_code"] in (None, 0)

    def test_toggle_sidebar_binding_and_action(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"

        async def _body(app, pilot, notes):
            await pilot.pause()
            sidebar = app.query_one("#sidebar")
            assert sidebar.display is True
            await pilot.press("ctrl+s")
            await pilot.pause()
            assert sidebar.display is False
            app.action_toggle_sidebar()
            await pilot.pause()
            assert sidebar.display is True

        _run_app(runs, _body, monkeypatch)

    def test_refresh_all_clears_all_run_panels_when_last_run_is_removed(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(
            runs,
            "last0001",
            script="train.py",
            age=10,
            extra={"resources": {"peak_rss_bytes": 64 * 1024 * 1024}},
            logs={"stdout.log": "hello from stdout\n"},
        )

        async def _body(app, pilot, notes):
            await pilot.pause()
            details = app.query_one("#details-view", RunDetailsView)
            logs = app.query_one("#logs-view", LogViewer)
            resources = app.query_one("#resources-view", RunResourcesView)
            actions = app.query_one("#actions-view", ActionsPanel)

            # Visit all four run-dependent tabs so every panel holds live state.
            assert details.run_info is not None
            await _show_tab(app, pilot, "tab-logs")
            select_log = logs.query_one("#select-log-file", Select)
            log_area = logs.query_one("#log-content-area", RichLog)
            assert logs.run_dir == run_dir
            assert [p.name for p in logs.log_files] == ["stdout.log"]
            assert select_log.value == str(run_dir / "stdout.log")
            assert "hello from stdout" in _log_lines(log_area)

            await _show_tab(app, pilot, "tab-resources")
            assert resources.run_info is not None
            assert "64.0MB" in str(app.query_one("#resources-body").render())

            await _show_tab(app, pilot, "tab-actions")
            assert actions.run_info is not None
            assert actions.rerun_command == "python train.py"

            # Verify direct None delegation on LogViewer and RunResourcesView as well.
            logs.display_run_logs(None)
            resources.display_run(None)
            await pilot.pause()
            assert logs.run_dir is None
            assert logs.log_files == []
            assert select_log.value == _SELECT_EMPTY_VALUE
            assert _log_lines(log_area) == [
                "Select a run from the sidebar to view its console and event logs."
            ]
            assert resources.run_info is None
            assert (
                str(app.query_one("#resources-body").render())
                == "Select a run to view its CPU and memory usage."
            )

            # Re-populate Logs and Resources so action_refresh_all() must clear all four panels.
            logs.display_run_logs(run_dir)
            resources.display_run(RunInfo(run_dir))
            await pilot.pause()
            assert logs.run_dir == run_dir
            assert resources.run_info is not None

            # Delete the only run and refresh.
            shutil.rmtree(run_dir)
            app.action_refresh_all()
            await pilot.pause()

            assert app.selected_run_info is None
            assert details.run_info is None
            assert "NO RUNS FOUND" in _general_text(app)
            assert logs.run_dir is None
            assert logs.log_files == []
            assert select_log.value == _SELECT_EMPTY_VALUE
            assert _log_lines(log_area) == [
                "Select a run from the sidebar to view its console and event logs."
            ]
            assert resources.run_info is None
            assert (
                str(app.query_one("#resources-body").render())
                == "Select a run to view its CPU and memory usage."
            )
            assert actions.run_info is None
            assert str(actions.query_one("#lbl-rerun-command").render()) == "Select a run."
            assert str(actions.query_one("#lbl-methods-citation").render()) == ""

        _run_app(runs, _body, monkeypatch)


# --------------------------------------------------------------------------- #
# E-10: RunsSidebar search and scan failure
# --------------------------------------------------------------------------- #


class TestRunsSidebar:
    def test_search_filters_by_script_and_run_id_case_insensitively(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        _write_run(runs, "aaaa1111", script="train.py", age=10)
        _write_run(runs, "bbbb2222", script="eval.py", age=20)

        async def _body(app, pilot, notes):
            await pilot.pause()
            search = app.query_one("#runs-search", Input)

            search.value = "TRAIN"
            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
            assert _tree_labels(app) == ["train.py [aaaa1111] • COMPLETED"]

            search.value = "bbbb"
            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
            assert _tree_labels(app) == ["eval.py [bbbb2222] • COMPLETED"]

            search.value = "zzz"
            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
            assert _tree_labels(app) == ["No runs match 'zzz' (Esc to clear)"]
            tree = app.query_one("#runs-tree", Tree)
            assert tree.root.children[0].data is None

            search.value = ""
            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
            assert len(_tree_labels(app)) == 2

        _run_app(runs, _body, monkeypatch)

    def test_rapid_search_typing_debounces_to_single_tree_rebuild_and_load_runs_cancels_timer(
        self, tmp_path, monkeypatch
    ):
        runs = tmp_path / "runs"
        _write_run(runs, "aaaa1111", script="train.py", age=10)
        _write_run(runs, "bbbb2222", script="eval.py", age=20)

        async def _body(app, pilot, notes):
            await pilot.pause()
            sidebar = app.query_one("#sidebar", RunsSidebar)
            search = app.query_one("#runs-search", Input)

            render_calls = []
            orig_render = sidebar._render_tree

            def spy_render(filter_text: str = "") -> None:
                render_calls.append(filter_text)
                orig_render(filter_text)

            monkeypatch.setattr(sidebar, "_render_tree", spy_render)

            # Three rapid changes followed by one wait produce exactly one tree rebuild
            # showing the final filter.
            search.value = "t"
            search.value = "tr"
            search.value = "eval"
            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
            assert len(render_calls) == 1
            assert render_calls[0] == "eval"
            assert _tree_labels(app) == ["eval.py [bbbb2222] • COMPLETED"]

            # Calling load_runs() while a search timer is pending cancels that timer
            # so no second rebuild fires after the debounce interval elapses.
            render_calls.clear()
            search.value = "train"
            await pilot.pause()
            assert sidebar._search_timer is not None
            sidebar.load_runs()
            assert sidebar._search_timer is None
            assert len(render_calls) == 1
            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
            assert len(render_calls) == 1
            assert _tree_labels(app) == ["train.py [aaaa1111] • COMPLETED"]

        _run_app(runs, _body, monkeypatch)

    def test_scan_failure_is_shown_as_a_tree_leaf(self, tmp_path, monkeypatch):
        def _boom(_output_dir, **_kwargs):
            raise RuntimeError("disk on fire")

        monkeypatch.setattr(sidebar_mod, "scan_runs", _boom)
        runs = tmp_path / "runs"

        async def _body(app, pilot, notes):
            await pilot.pause()
            assert _tree_labels(app) == ["Scan failed: disk on fire"]
            assert app.query_one("#sidebar", RunsSidebar).all_runs == []

        res = _run_app(runs, _body, monkeypatch)
        assert res["running"] is True


# --------------------------------------------------------------------------- #
# E-03: ActionsPanel archive flows
# --------------------------------------------------------------------------- #


class TestActionsArchive:
    def test_archive_creates_zip_and_keeps_raw_dir(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(
            runs,
            "arch0001",
            logs={"console.log": "hello\n", "sub/x.txt": "nested\n"},
        )

        async def _body(app, pilot, notes):
            panel = app.query_one("#actions-view", ActionsPanel)
            panel.display_run(RunInfo(run_dir))
            await pilot.pause()
            posts = _capture_posts(app, monkeypatch)
            notes.clear()
            panel.query_one("#btn-archive-run", Button).press()
            await pilot.pause()
            await pilot.pause()

            assert notes == [
                ("Created local unredacted archive (not share-safe): arch0001.zip", "information")
            ]
            assert "RefreshSidebar" not in posts
            zip_path = runs / "archive" / "arch0001.zip"
            assert zip_path.exists()
            with zipfile.ZipFile(zip_path) as zf:
                assert sorted(zf.namelist()) == ["console.log", "manifest.json", "sub/x.txt"]
            assert run_dir.exists()

        _run_app(runs, _body, monkeypatch)

    def test_archive_with_delete_raw_removes_dir_and_refreshes_sidebar(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(runs, "arch0002", logs={"console.log": "hello\n"})

        async def _body(app, pilot, notes):
            panel = app.query_one("#actions-view", ActionsPanel)
            panel.display_run(RunInfo(run_dir))
            panel.query_one("#check-delete-raw", Checkbox).value = True
            await pilot.pause()
            notes.clear()
            panel.query_one("#btn-archive-run", Button).press()
            modal = await _wait_for_modal(app, pilot, ConfirmDeleteModal, "#input-confirm-yes")
            # ZIP is created before confirmation; raw directory remains until confirmed.
            assert (runs / "archive" / "arch0002.zip").exists()
            assert run_dir.exists()

            modal.query_one("#input-confirm-yes", Input).value = "yes"
            await pilot.pause()
            modal.query_one("#btn-confirm-del", Button).press()
            await pilot.pause()
            await pilot.pause()

            assert ("Deleted original uncompressed directory.", "information") in notes
            assert ("Runs database and cache refreshed.", "information") in notes
            assert app.query_one("#sidebar", RunsSidebar).all_runs == []
            assert not run_dir.exists()
            assert (runs / "archive" / "arch0002.zip").exists()

        _run_app(runs, _body, monkeypatch)

    def test_archive_of_vanished_run_dir_reports_error(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(runs, "gone0001")

        async def _body(app, pilot, notes):
            panel = app.query_one("#actions-view", ActionsPanel)
            panel.display_run(RunInfo(run_dir))
            await pilot.pause()
            shutil.rmtree(run_dir)
            notes.clear()
            panel.query_one("#btn-archive-run", Button).press()
            await pilot.pause()

            assert notes == [
                ("Archive failed: run directory pubrun-gone0001 no longer exists.", "error")
            ]
            assert not (runs / "archive").exists()

        _run_app(runs, _body, monkeypatch)

    def test_archive_dir_creation_failure_reports_error_and_keeps_app(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(runs, "fail0001")
        (runs / "archive").write_text("blocker file", encoding="utf-8")

        async def _body(app, pilot, notes):
            panel = app.query_one("#actions-view", ActionsPanel)
            panel.display_run(RunInfo(run_dir))
            panel.query_one("#check-delete-raw", Checkbox).value = True
            await pilot.pause()
            notes.clear()
            panel.query_one("#btn-archive-run", Button).press()
            await pilot.pause()
            await pilot.pause()

            assert [sev for _, sev in notes] == ["error"]
            assert notes[0][0].startswith("Archive failed: ")
            assert run_dir.exists()

        res = _run_app(runs, _body, monkeypatch)
        assert res["running"] is True

    def test_archive_skips_external_symlinks_and_sanitizes_traversal_run_id(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(runs, "sec00001", logs={"console.log": "regular log\n"})

        outside_file = tmp_path / "outside_secret.txt"
        outside_file.write_text("do not archive file\n", encoding="utf-8")
        outside_dir = tmp_path / "outside_dir"
        outside_dir.mkdir()
        (outside_dir / "nested_secret.txt").write_text("do not archive dir\n", encoding="utf-8")

        try:
            (run_dir / "leak_file.txt").symlink_to(outside_file)
            (run_dir / "leak_dir").symlink_to(outside_dir, target_is_directory=True)
        except (OSError, NotImplementedError):
            pytest.skip("OS does not permit symlink creation")

        async def _body(app, pilot, notes):
            panel = app.query_one("#actions-view", ActionsPanel)
            panel.display_run(RunInfo(run_dir))
            await pilot.pause()
            notes.clear()
            panel.archive_selected_run()
            await pilot.pause()

            zip_path = runs / "archive" / "sec00001.zip"
            assert zip_path.exists()
            with zipfile.ZipFile(zip_path) as zf:
                assert sorted(zf.namelist()) == ["console.log", "manifest.json"]

            # Path-traversal run_id must be sanitized strictly inside <output_dir>/archive/.
            traversal_info = RunInfo(run_dir)
            traversal_info.run_id = "../../escape"
            panel.display_run(traversal_info)
            await pilot.pause()
            notes.clear()
            panel.archive_selected_run()
            await pilot.pause()

            sanitized_zip = runs / "archive" / "escape.zip"
            assert sanitized_zip.exists()
            assert not (runs / "escape.zip").exists()
            assert not (tmp_path / "escape.zip").exists()
            assert notes == [
                ("Created local unredacted archive (not share-safe): escape.zip", "information")
            ]
            with zipfile.ZipFile(sanitized_zip) as zf:
                assert sorted(zf.namelist()) == ["console.log", "manifest.json"]

        _run_app(runs, _body, monkeypatch)


# --------------------------------------------------------------------------- #
# E-11: ActionsPanel citations and no-selection guard
# --------------------------------------------------------------------------- #


class TestActionsCitations:
    @pytest.mark.parametrize(
        "button_id, fmt",
        [("btn-copy-md", "markdown"), ("btn-copy-latex", "latex")],
    )
    def test_copy_methods_copies_generated_report(self, tmp_path, monkeypatch, button_id, fmt):
        runs = tmp_path / "runs"
        run_dir = _write_run(runs, "cite0001")
        manifest_path = run_dir / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        expected = generate_report(hydrate_manifest(str(manifest_path), manifest)[0], fmt)

        copied = []
        monkeypatch.setattr(actions_mod, "copy_to_clipboard", lambda txt: copied.append(txt) or True)

        async def _body(app, pilot, notes):
            panel = app.query_one("#actions-view", ActionsPanel)
            panel.display_run(RunInfo(run_dir))
            await pilot.pause()
            notes.clear()
            panel.query_one(f"#{button_id}", Button).press()
            await pilot.pause()

            assert notes == [(f"Methods ({fmt}) copied to clipboard.", "information")]
            assert copied == [expected]

        _run_app(runs, _body, monkeypatch)

    def test_copy_methods_clipboard_failure_warns(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(runs, "cite0002")
        monkeypatch.setattr(actions_mod, "copy_to_clipboard", lambda _txt: False)

        async def _body(app, pilot, notes):
            panel = app.query_one("#actions-view", ActionsPanel)
            panel.display_run(RunInfo(run_dir))
            await pilot.pause()
            notes.clear()
            panel.query_one("#btn-copy-md", Button).press()
            await pilot.pause()

            assert notes == [("Failed to copy. Copy text manually.", "warning")]

        _run_app(runs, _body, monkeypatch)

    def test_copy_methods_without_manifest_reports_unavailable(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        lock_dir = runs / "pubrun-lock0001"
        lock_dir.mkdir(parents=True)
        (lock_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "pid": 999999,
                    "run_id": "lock0001",
                    "hostname": "elsewhere-host",
                    "started_at_utc": time.time(),
                }
            ),
            encoding="utf-8",
        )

        async def _body(app, pilot, notes):
            panel = app.query_one("#actions-view", ActionsPanel)
            panel.display_run(RunInfo(lock_dir))
            await pilot.pause()
            notes.clear()
            panel.query_one("#btn-copy-latex", Button).press()
            await pilot.pause()

            assert notes == [
                (
                    "Citations need this run's manifest.json, which is missing or unreadable. "
                    "A run writes it when it finishes.",
                    "error",
                )
            ]

        _run_app(runs, _body, monkeypatch)

    @pytest.mark.parametrize(
        "button_id",
        [
            "btn-copy-rerun",
            "btn-copy-md",
            "btn-copy-latex",
            "btn-archive-run",
            "btn-delete-selected",
        ],
    )
    def test_run_buttons_without_selection_ask_for_a_run(self, tmp_path, monkeypatch, button_id):
        runs = tmp_path / "runs"

        async def _body(app, pilot, notes):
            panel = app.query_one("#actions-view", ActionsPanel)
            await pilot.pause()
            notes.clear()
            panel.query_one(f"#{button_id}", Button).press()
            await pilot.pause()

            assert notes == [("Please select a run first.", "error")]
            assert not (runs / "archive").exists()

        _run_app(runs, _body, monkeypatch)

    def test_methods_citation_renders_computer_software_and_bracketed_remote_url_literally(
        self, tmp_path, monkeypatch
    ):
        runs = tmp_path / "runs"
        remote_url = "https://example.com/org/repo[/b]/tree"
        _write_run(
            runs,
            "citeb001",
            extra={
                "git": {
                    "commit": "a" * 40,
                    "branch": "main",
                    "remote_url": {"representation": "plain", "value": remote_url},
                }
            },
        )

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-actions")
            actions = app.query_one("#actions-view", ActionsPanel)
            rendered = str(actions.query_one("#lbl-methods-citation").render())
            assert "[Computer software]" in rendered
            assert remote_url in rendered

        res = _run_app(runs, _body, monkeypatch)
        assert res["running"] is True
        assert res["return_code"] in (None, 0)


# --------------------------------------------------------------------------- #
# E-12: ConfirmDeleteModal
# --------------------------------------------------------------------------- #


class TestConfirmDeleteModal:
    async def _open_modal(self, app, pilot, run_dir):
        panel = app.query_one("#actions-view", ActionsPanel)
        panel.display_run(RunInfo(run_dir))
        await pilot.pause()
        panel.query_one("#btn-delete-selected", Button).press()
        await _wait_for_modal(app, pilot, ConfirmDeleteModal, "#btn-confirm-del")

    def test_typing_gates_confirm_and_cancel_keeps_run(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(runs, "dele0001")

        async def _body(app, pilot, notes):
            await self._open_modal(app, pilot, run_dir)
            assert isinstance(app.screen, ConfirmDeleteModal)
            confirm_btn = app.screen.query_one("#btn-confirm-del", Button)
            confirm_input = app.screen.query_one("#input-confirm-yes", Input)
            assert confirm_btn.disabled is True

            confirm_input.value = "no"
            await pilot.pause()
            assert confirm_btn.disabled is True

            confirm_input.value = " YES "
            await pilot.pause()
            assert confirm_btn.disabled is False

            confirm_input.value = "yess"
            await pilot.pause()
            assert confirm_btn.disabled is True

            app.screen.query_one("#btn-cancel-del", Button).press()
            await pilot.pause()
            assert not isinstance(app.screen, ConfirmDeleteModal)
            assert notes == []
            assert run_dir.exists()

        _run_app(runs, _body, monkeypatch)

    def test_typed_yes_and_confirm_deletes_run(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(runs, "dele0002")

        async def _body(app, pilot, notes):
            await self._open_modal(app, pilot, run_dir)
            app.screen.query_one("#input-confirm-yes", Input).value = "yes"
            confirm_btn = await _wait_button_enabled(pilot, app.screen, "#btn-confirm-del")
            confirm_btn.press()
            await pilot.pause()
            await pilot.pause()

            assert ("Successfully deleted run dele0002", "information") in notes
            assert app.query_one("#actions-view", ActionsPanel).run_info is None
            assert not run_dir.exists()

        _run_app(runs, _body, monkeypatch)

    def test_delete_error_is_reported_and_run_kept(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(runs, "dele0003")

        def _deny(_path):
            raise PermissionError("read-only volume")

        async def _body(app, pilot, notes):
            await self._open_modal(app, pilot, run_dir)
            monkeypatch.setattr(actions_mod.shutil, "rmtree", _deny)
            notes.clear()
            app.screen.dismiss(True)
            await pilot.pause()
            await pilot.pause()

            assert notes == [("Deletion failed: read-only volume", "error")]
            assert app.query_one("#actions-view", ActionsPanel).run_info is not None
            assert run_dir.exists()

        _run_app(runs, _body, monkeypatch)


# --------------------------------------------------------------------------- #
# E-13: Bulk prune dry run
# --------------------------------------------------------------------------- #


class TestBulkPruneDryRun:
    def test_dry_run_lists_candidates_and_deletes_nothing(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(runs, "old00001", age=40 * 86400)

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-actions")
            posts = _capture_posts(app, monkeypatch)
            notes.clear()
            app.query_one("#btn-prune-dry", Button).press()
            await pilot.pause()
            await pilot.pause()

            lines = _log_lines(app.query_one("#cleanup-log-output", RichLog))
            assert lines[0] == "Scanning runs for pruning (dry_run=True)..."
            assert "1 run(s) eligible for removal." in lines
            assert "[INFO ] Dry run: no files were deleted." in lines
            assert any(line.startswith(" 1  old00001") for line in lines)
            assert "RefreshSidebar" not in posts
            assert notes == []
            assert run_dir.exists()

        _run_app(runs, _body, monkeypatch)


# --------------------------------------------------------------------------- #
# E-14: copy_to_clipboard per platform
# --------------------------------------------------------------------------- #


class TestCopyToClipboard:
    def _patch(self, monkeypatch, platform, outcomes=None):
        calls = []
        outcomes = outcomes or {}

        def _run(cmd, input=None, text=None, check=None, timeout=None, stdout=None, stderr=None):
            calls.append((cmd, input, text, check, timeout, stdout, stderr))
            err = outcomes.get(cmd[0])
            if err is not None:
                raise err

        monkeypatch.setattr(actions_mod, "sys", types.SimpleNamespace(platform=platform))
        monkeypatch.setattr(
            actions_mod,
            "subprocess",
            types.SimpleNamespace(
                run=_run,
                DEVNULL=subprocess.DEVNULL,
                CalledProcessError=subprocess.CalledProcessError,
                TimeoutExpired=subprocess.TimeoutExpired,
            ),
        )
        return calls

    def test_darwin_uses_pbcopy(self, monkeypatch):
        calls = self._patch(monkeypatch, "darwin")
        assert copy_to_clipboard("hi") is True
        assert calls == [(["pbcopy"], "hi", True, True, 5, subprocess.DEVNULL, subprocess.DEVNULL)]

    def test_win32_uses_clip(self, monkeypatch):
        calls = self._patch(monkeypatch, "win32")
        assert copy_to_clipboard("hi") is True
        assert calls == [(["clip"], "hi", True, True, 5, subprocess.DEVNULL, subprocess.DEVNULL)]

    def test_linux_uses_wl_copy_first(self, monkeypatch):
        calls = self._patch(monkeypatch, "linux")
        assert copy_to_clipboard("hi") is True
        assert calls == [(["wl-copy"], "hi", True, True, 5, subprocess.DEVNULL, subprocess.DEVNULL)]

    def test_linux_falls_back_to_xclip_then_xsel(self, monkeypatch):
        calls = self._patch(
            monkeypatch,
            "linux",
            {
                "wl-copy": FileNotFoundError("no wl-copy"),
                "xclip": FileNotFoundError("no xclip"),
            },
        )
        assert copy_to_clipboard("hi") is True
        assert [cmd for cmd, *_ in calls] == [
            ["wl-copy"],
            ["xclip", "-selection", "clipboard"],
            ["xsel", "--clipboard", "--input"],
        ]

    def test_linux_all_missing_returns_false(self, monkeypatch):
        calls = self._patch(
            monkeypatch,
            "linux",
            {
                "wl-copy": FileNotFoundError("no wl-copy"),
                "xclip": subprocess.TimeoutExpired(["xclip"], 5),
                "xsel": subprocess.CalledProcessError(1, ["xsel"]),
            },
        )
        assert copy_to_clipboard("hi") is False
        assert len(calls) == 3

    def test_darwin_failure_and_timeout_return_false(self, monkeypatch):
        self._patch(monkeypatch, "darwin", {"pbcopy": FileNotFoundError("no pbcopy")})
        assert copy_to_clipboard("hi") is False
        self._patch(monkeypatch, "darwin", {"pbcopy": subprocess.TimeoutExpired(["pbcopy"], 5)})
        assert copy_to_clipboard("hi") is False


# --------------------------------------------------------------------------- #
# E-04: DiffView states
# --------------------------------------------------------------------------- #


class TestDiffViewStates:
    def _make_runs(self, tmp_path):
        runs = tmp_path / "runs"
        a = _write_run(runs, "diffa001", age=20, extra={"custom": {"x": 1}})
        b = _write_run(runs, "diffb002", age=10, extra={"custom": {"x": 2}})
        return runs, a, b

    def _select_pair(self, app, a, b):
        view = app.query_one("#diff-view", DiffView)
        view.query_one("#select-diff-a", Select).value = str(a)
        view.query_one("#select-diff-b", Select).value = str(b)
        return view

    def test_same_run_guard(self, tmp_path, monkeypatch):
        runs, a, _ = self._make_runs(tmp_path)

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-diff")
            self._select_pair(app, a, a)
            await pilot.pause()
            notes.clear()
            app.query_one("#btn-execute-diff", Button).press()
            await pilot.pause()

            assert _log_lines(app.query_one("#diff-output-area", RichLog)) == [
                "Warning: Cannot compare a run against itself."
            ]
            assert notes == [("Selected the same run for both parameters.", "warning")]

        _run_app(runs, _body, monkeypatch)

    @pytest.mark.parametrize("which", ["a", "b"])
    def test_missing_manifest(self, tmp_path, monkeypatch, which):
        runs, a, b = self._make_runs(tmp_path)
        missing_path = (a if which == "a" else b) / "manifest.json"
        label = which.upper()

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-diff")
            view = self._select_pair(app, a, b)
            await pilot.pause()
            missing_path.unlink()
            view.run_difference()
            await pilot.pause()

            assert _log_lines(app.query_one("#diff-output-area", RichLog)) == [
                f"Error: Manifest {label} not found at {missing_path}"
            ]

        _run_app(runs, _body, monkeypatch)

    def test_corrupt_manifest_reports_error(self, tmp_path, monkeypatch):
        runs, a, b = self._make_runs(tmp_path)

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-diff")
            view = self._select_pair(app, a, b)
            await pilot.pause()
            (b / "manifest.json").write_text("{not json", encoding="utf-8")
            view.run_difference()
            diff_log = app.query_one("#diff-output-area", RichLog)
            await _wait_until(pilot, lambda: len(_log_lines(diff_log)) >= 2)

            lines = _log_lines(diff_log)
            assert lines[0] == "Computing semantic difference..."
            assert lines[1].startswith("Error computing diff: Expecting property name")

        _run_app(runs, _body, monkeypatch)

    def test_execute_then_clear(self, tmp_path, monkeypatch):
        runs, a, b = self._make_runs(tmp_path)

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-diff")
            self._select_pair(app, a, b)
            await pilot.pause()
            app.query_one("#btn-execute-diff", Button).press()
            await pilot.pause()
            await pilot.pause()

            lines = _log_lines(app.query_one("#diff-output-area", RichLog))
            assert lines[0] == "=== PUBRUN SEMANTIC DIFFERENCE ==="
            assert "MODIFIED KEYS (~):" in lines
            assert "  ~ custom.x:" in lines
            assert "      - Old: 1" in lines
            assert "      + New: 2" in lines

            app.query_one("#btn-clear-diff", Button).press()
            await pilot.pause()
            assert _log_lines(app.query_one("#diff-output-area", RichLog)) == []

        _run_app(runs, _body, monkeypatch)

    def test_render_diff_report_branches(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-diff")
            view = app.query_one("#diff-view", DiffView)
            view.render_diff_report(
                {
                    "added": {"extra.flag": True},
                    "removed": {"old.opt": "off"},
                    "modified": {
                        "env.PATH": {
                            "type": "path_split",
                            "added": ["/opt/bin"],
                            "removed": ["/usr/old"],
                        },
                        "pkg.ver": {
                            "old": "1.0",
                            "new": "1.1",
                            "note": "minor bump",
                        },
                    },
                    "same": {"run.id": "x"},
                },
                warnings=["parent missing"],
            )
            await pilot.pause()

            lines = _log_lines(app.query_one("#diff-output-area", RichLog))
            assert lines[0] == "[Warning] parent missing"
            assert "ADDED KEYS (+):" in lines
            assert "REMOVED KEYS (-):" in lines
            assert "MODIFIED KEYS (~):" in lines
            assert "UNCHANGED KEYS (=):" in lines
            assert "      + /opt/bin" in lines
            assert "      - /usr/old" in lines
            assert "      ! Note: minor bump" in lines
            assert "  = run.id: x" in lines

            view.render_diff_report({"same": {"run.id": "x"}})
            await pilot.pause()
            same_lines = _log_lines(app.query_one("#diff-output-area", RichLog))
            assert same_lines[-1] == "No differences detected between the selected runs."

        _run_app(runs, _body, monkeypatch)

    def test_show_same_checkbox_populates_unchanged_section(self, tmp_path, monkeypatch):
        runs, a, b = self._make_runs(tmp_path)

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-diff")
            view = self._select_pair(app, a, b)
            await pilot.pause()
            view.run_difference()
            diff_log = app.query_one("#diff-output-area", RichLog)
            await _wait_until(
                pilot,
                lambda: any(line != "Computing semantic difference..." for line in _log_lines(diff_log)),
            )
            assert "UNCHANGED KEYS (=):" not in _log_lines(diff_log)

            view.query_one("#check-show-same", Checkbox).value = True
            await pilot.pause()
            view.run_difference()
            await _wait_until(pilot, lambda: "UNCHANGED KEYS (=):" in _log_lines(diff_log))
            assert "UNCHANGED KEYS (=):" in _log_lines(diff_log)

        _run_app(runs, _body, monkeypatch)

    def test_populate_dropdowns_keeps_valid_selection_and_drops_stale_one(self, tmp_path, monkeypatch):
        runs, a, b = self._make_runs(tmp_path)

        async def _body(app, pilot, notes):
            await pilot.pause()
            view = self._select_pair(app, a, b)
            await pilot.pause()

            all_runs = [RunInfo(a), RunInfo(b)]
            view.populate_dropdowns(all_runs)
            await pilot.pause()
            assert view.query_one("#select-diff-a", Select).value == str(a)
            assert view.query_one("#select-diff-b", Select).value == str(b)

            view.populate_dropdowns([RunInfo(a)])
            await pilot.pause()
            assert view.query_one("#select-diff-a", Select).value == str(a)
            assert view.query_one("#select-diff-b", Select).value == _SELECT_EMPTY_VALUE

        _run_app(runs, _body, monkeypatch)

    def test_populate_dropdowns_uses_has_manifest_without_filesystem_stat(self, tmp_path, monkeypatch):
        from pathlib import Path

        runs, a, b = self._make_runs(tmp_path)
        lock_only = runs / "pubrun-lockonly"
        lock_only.mkdir(parents=True)
        (lock_only / ".pubrun.lock").write_text(
            json.dumps({"run_id": "lock0001", "pid": 999999, "started_at_utc": time.time() - 5}),
            encoding="utf-8",
        )

        run_a = RunInfo(a)
        run_b = RunInfo(b)
        run_no_man = RunInfo(lock_only)
        assert run_a.has_manifest is True
        assert run_b.has_manifest is True
        assert run_no_man.has_manifest is False

        async def _body(app, pilot, notes):
            await pilot.pause()
            view = app.query_one("#diff-view", DiffView)

            manifest_is_file_calls = []
            orig_is_file = Path.is_file

            def spy_is_file(self_path: Path) -> bool:
                if self_path.name == "manifest.json":
                    manifest_is_file_calls.append(self_path)
                return orig_is_file(self_path)

            monkeypatch.setattr(Path, "is_file", spy_is_file)
            view.populate_dropdowns([run_a, run_b, run_no_man])
            await pilot.pause()

            assert manifest_is_file_calls == []
            sel_a = view.query_one("#select-diff-a", Select)
            raw_legal = getattr(sel_a, "_legal_values", None)
            if raw_legal is None:
                raw_legal = [val for _, val in getattr(sel_a, "_options", [])]
            legal = {opt for opt in raw_legal if opt != _SELECT_EMPTY_VALUE}
            assert str(run_no_man.run_dir) not in legal
            assert legal == {str(a), str(b)}

        _run_app(runs, _body, monkeypatch)


# --------------------------------------------------------------------------- #
# E-15: LogViewer states
# --------------------------------------------------------------------------- #


class TestLogViewerStates:
    def test_missing_dir_and_dir_without_logs(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        empty_run = _write_run(runs, "nolog001")

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-logs")
            viewer = app.query_one("#logs-view", LogViewer)
            log_area = viewer.query_one("#log-content-area", RichLog)

            viewer.display_run_logs(tmp_path / "does-not-exist")
            await pilot.pause()
            assert viewer.log_files == []
            assert _log_lines(log_area) == []

            viewer.display_run_logs(empty_run)
            await pilot.pause()
            lines = _log_lines(log_area)
            assert lines[0] == "No log files found in this run directory."
            joined = "\n".join(lines)
            assert '[console].capture_mode = "standard"' in joined
            assert "import pubrun.full" in joined

        _run_app(runs, _body, monkeypatch)

    def test_select_switches_file_and_wrap_toggles(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(
            runs,
            "logs0002",
            logs={"console.log": "from console\n", "stderr.txt": "from stderr\n"},
        )

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-logs")
            viewer = app.query_one("#logs-view", LogViewer)
            log_area = viewer.query_one("#log-content-area", RichLog)
            select = viewer.query_one("#select-log-file", Select)

            viewer.display_run_logs(run_dir)
            await pilot.pause()
            assert select.value == str(run_dir / "console.log")

            select.value = str(run_dir / "stderr.txt")
            await pilot.pause()
            lines = _log_lines(log_area)
            assert "from stderr" in lines
            assert "from console" not in lines

            assert log_area.wrap is False
            viewer.query_one("#btn-toggle-wrap", Button).press()
            await pilot.pause()
            assert log_area.wrap is True
            viewer.query_one("#btn-toggle-wrap", Button).press()
            await pilot.pause()
            assert log_area.wrap is False

        _run_app(runs, _body, monkeypatch)

    def test_missing_and_unreadable_log_file(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        unreadable_dir = tmp_path / "a_directory.log"
        unreadable_dir.mkdir()

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-logs")
            viewer = app.query_one("#logs-view", LogViewer)
            log_area = viewer.query_one("#log-content-area", RichLog)

            viewer.load_log_file(str(tmp_path / "missing.log"))
            await pilot.pause()
            assert _log_lines(log_area) == ["Selected log file does not exist."]

            viewer.load_log_file(str(unreadable_dir))
            await pilot.pause()
            lines = _log_lines(log_area)
            assert len(lines) == 1
            assert lines[0].startswith("Failed to load log file: ")

        _run_app(runs, _body, monkeypatch)


# --------------------------------------------------------------------------- #
# E-05: ConfigPanel states and dict_to_toml types
# --------------------------------------------------------------------------- #


class TestConfigPanelStates:
    def test_reset_reloads_resolved_values(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"

        async def _body(app, pilot, notes):
            await pilot.pause()
            panel = app.query_one("#config-view", ConfigPanel)
            out_input = panel.query_one("#cfg-output-dir", Input)
            out_input.value = "./elsewhere/"
            await pilot.pause()
            notes.clear()
            panel.query_one("#btn-reset-config", Button).press()
            await pilot.pause()

            assert out_input.value == ""
            assert notes == [("Settings reloaded to current resolved values.", "information")]
            assert not (tmp_path / ".pubrun.toml").exists()

        _run_app(runs, _body, monkeypatch)

    def test_write_error_is_reported(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        (tmp_path / ".pubrun.toml").mkdir()

        async def _body(app, pilot, notes):
            await pilot.pause()
            panel = app.query_one("#config-view", ConfigPanel)
            notes.clear()
            panel.query_one("#btn-save-config", Button).press()
            await pilot.pause()

            assert [sev for _, sev in notes] == ["error"]
            assert notes[0][0].startswith("Failed to write configuration: ")

        res = _run_app(runs, _body, monkeypatch)
        assert res["running"] is True


class TestDictToToml:
    def test_scalar_types_and_sections_round_trip(self):
        data = {
            "a": 1.5,
            "b": [1, "x", True],
            "f": False,
            "n": 3,
            "empty": {},
            "g": {"h": {"i": 1}, "e": {}},
        }
        out = dict_to_toml(data)
        assert out.splitlines()[:4] == [
            "a = 1.5",
            'b = [1, "x", true]',
            "f = false",
            "n = 3",
        ]
        assert "[g.h]" in out
        assert "[empty]" not in out
        assert "[g.e]" not in out
        assert tomllib.loads(out) == {
            "a": 1.5,
            "b": [1, "x", True],
            "f": False,
            "n": 3,
            "g": {"h": {"i": 1}},
        }

    def test_inline_table_list_round_trips_and_omits_none(self):
        out = dict_to_toml({"custom": {"items": [{"b": 2, "a": "x", "skip": None}]}})
        assert tomllib.loads(out) == {"custom": {"items": [{"a": "x", "b": 2}]}}


# --------------------------------------------------------------------------- #
# E-18: dict_to_toml escaping and Save Settings round trip
# --------------------------------------------------------------------------- #


class TestTomlEscaping:
    @pytest.mark.parametrize(
        "value",
        [
            'say "hi"',
            "C:\\path\\to",
            "line1\nline2",
            "tab\there",
            "bell\x07",
            "del\x7f",
            "caf\u00e9 \U0001F600",
        ],
    )
    def test_strings_round_trip(self, value):
        parsed = tomllib.loads(dict_to_toml({"core": {"k": value}}))
        assert parsed == {"core": {"k": value}}

    @pytest.mark.parametrize(
        "value",
        [
            ["a\nb", "\U0001F600"],
            ["x\x7f"],
        ],
    )
    def test_string_lists_round_trip(self, value):
        parsed = tomllib.loads(dict_to_toml({"core": {"k": value}}))
        assert parsed == {"core": {"k": value}}

    def test_save_keeps_unrelated_non_bmp_list_value_loadable(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        (tmp_path / ".pubrun.toml").write_text(
            '[core]\noutput_dir = "./myruns"\n\n'
            '[diff]\nignore_basic = ["caf\\u00e9 \\U0001F600"]\n',
            encoding="utf-8",
        )

        async def _body(app, pilot, notes):
            await pilot.pause()
            panel = app.query_one("#config-view", ConfigPanel)
            notes.clear()
            panel.query_one("#btn-save-config", Button).press()
            await pilot.pause()

            assert notes[0] == ("Configuration saved to: .pubrun.toml", "information")

        _run_app(runs, _body, monkeypatch)
        loaded = load_local_config(tmp_path)
        assert loaded is not None
        assert loaded["diff"]["ignore_basic"] == ["caf\u00e9 \U0001F600"]
        assert loaded["core"]["output_dir"] == "./myruns"


# --------------------------------------------------------------------------- #
# E-16: RunDetailsView git section and degraded states
# --------------------------------------------------------------------------- #


class TestRunDetailsGit:
    @pytest.mark.parametrize(
        "remote_url, expected",
        [
            (None, "-"),
            ("https://example.com/repo", "https://example.com/repo"),
            ({"representation": "unavailable"}, "-"),
            ({"representation": "plain", "value": None}, "-"),
            ({"representation": "plain", "value": "git@host:r.git"}, "git@host:r.git"),
            (
                {"representation": "plain", "value": "https://user:[REDACTED]@h/r.git"},
                "https://user:[REDACTED]@h/r.git",
            ),
            (
                {"representation": "plain", "value": "https://h/[/x]"},
                "https://h/[/x]",
            ),
        ],
    )
    def test_remote_url_shapes(self, tmp_path, monkeypatch, remote_url, expected):
        run_dir = _write_run(
            tmp_path / "runs",
            "git00001",
            extra={"git": {"commit": "c" * 40, "remote_url": remote_url}},
        )
        lines = _render_details(tmp_path, run_dir, monkeypatch).splitlines()
        assert f"  Remote URL:     {expected}" in lines
        assert f"  Commit Hash:   {'c' * 40}" in lines

    def test_missing_remote_url_key(self, tmp_path, monkeypatch):
        run_dir = _write_run(
            tmp_path / "runs",
            "git00002",
            extra={"git": {"commit": "c" * 40}},
        )
        lines = _render_details(tmp_path, run_dir, monkeypatch).splitlines()
        assert "  Remote URL:     -" in lines

    def test_branch_and_commit_markup_is_shown_literally(self, tmp_path, monkeypatch):
        run_dir = _write_run(
            tmp_path / "runs",
            "git00003",
            extra={"git": {"commit": "[bold]c0ffee", "branch": "feat/[wip]"}},
        )
        lines = _render_details(tmp_path, run_dir, monkeypatch).splitlines()
        assert "  Commit Hash:   [bold]c0ffee" in lines
        assert "  Branch:        feat/[wip]" in lines

    def test_unbalanced_closing_tag_in_branch_does_not_raise(self, tmp_path, monkeypatch):
        run_dir = _write_run(
            tmp_path / "runs",
            "git00004",
            extra={"git": {"commit": "c" * 40, "branch": "[/bad]"}},
        )
        lines = _render_details(tmp_path, run_dir, monkeypatch).splitlines()
        assert "  Branch:        [/bad]" in lines

    @pytest.mark.parametrize("git_val", [None, ["x"], "abc"])
    def test_non_dict_git_section_falls_back_to_lock_fields(self, tmp_path, monkeypatch, git_val):
        runs = tmp_path / "runs"
        run_dir = _write_run(
            runs,
            "git00005",
            extra={"status": {"outcome": "running"}, "git": git_val},
        )
        (run_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "pid": 999999,
                    "run_id": "git00005",
                    "hostname": "elsewhere-host",
                    "cwd": "/tmp/[work]",
                    "started_at_utc": time.time(),
                }
            ),
            encoding="utf-8",
        )
        lines = _render_details(tmp_path, run_dir, monkeypatch).splitlines()
        idx = lines.index("=== REPOSITORY PROVENANCE (GIT) ===")
        assert lines[idx + 1 : idx + 3] == [
            "  Commit Hash:   -",
            "  Working Cwd:   /tmp/[work]",
        ]


class TestRunDetailsStates:
    def test_degraded_run_without_manifest_or_lock(self, tmp_path, monkeypatch):
        run_dir = tmp_path / "runs" / "pubrun-empty001"
        run_dir.mkdir(parents=True)
        lines = _render_details(tmp_path, run_dir, monkeypatch).splitlines()
        assert "  Status:        CRASHED" in lines
        assert "  (No resource metadata recorded)" in lines
        assert "  (No git information available)" in lines

    def test_assess_run_failure_falls_back(self, tmp_path, monkeypatch):
        from pubrun.report import reproducibility as repro_mod

        def _boom(*args, **kwargs):
            raise RuntimeError("assessment failed")

        monkeypatch.setattr(repro_mod, "assess_run", _boom)
        run_dir = _write_run(tmp_path / "runs", "repro001")
        lines = _render_details(tmp_path, run_dir, monkeypatch).splitlines()
        idx = lines.index("=== REPRODUCIBILITY & EVIDENCE ===")
        assert lines[idx + 1] == "  (Reproducibility assessment unavailable for this run)"

    def test_refresh_live_metrics_reloads_running_run_only(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        live_dir = runs / "pubrun-live0001"
        live_dir.mkdir(parents=True)
        lock_path = live_dir / ".pubrun.lock"
        lock_payload = {
            "pid": 999999,
            "run_id": "live0001",
            "script": "train.py",
            "argv": ["--step", "1"],
            "hostname": "elsewhere-host",
            "started_at_utc": time.time(),
        }
        lock_path.write_text(json.dumps(lock_payload), encoding="utf-8")
        done_dir = _write_run(runs, "done0001")

        async def _body(app, pilot, notes):
            details = app.query_one("#details-view", RunDetailsView)
            details.display_run(RunInfo(live_dir))
            await pilot.pause()
            assert "  Arguments:     --step 1" in _general_text(app).splitlines()

            lock_payload["argv"] = ["--step", "2"]
            lock_path.write_text(json.dumps(lock_payload), encoding="utf-8")
            details.refresh_live_metrics()
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert "  Arguments:     --step 2" in _general_text(app).splitlines()

            seen = []

            def _fail_run_info(path, **kwargs):
                seen.append((path, kwargs))
                raise OSError("transient read error")

            monkeypatch.setattr(details_mod, "RunInfo", _fail_run_info)
            details.refresh_live_metrics()
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert seen == [(live_dir, {"keep_manifest": False})]
            assert "  Arguments:     --step 2" in _general_text(app).splitlines()

            seen.clear()
            details.run_info = RunInfo(done_dir)
            details.refresh_live_metrics()
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert seen == []

        _run_app(runs, _body, monkeypatch)

    def test_refresh_live_metrics_hydrates_finalized_manifest_on_running_to_completed_transition(
        self, tmp_path, monkeypatch
    ):
        import os
        from textual.widgets import DataTable
        from pubrun import status as status_mod

        runs = tmp_path / "runs"
        live_dir = runs / "pubrun-livefin1"
        live_dir.mkdir(parents=True)
        lock_path = live_dir / ".pubrun.lock"
        lock_path.write_text(
            json.dumps(
                {
                    "pid": os.getpid(),
                    "run_id": "livefin1",
                    "script": "train.py",
                    "argv": ["--epochs", "3"],
                    "hostname": "",
                    "started_at_utc": time.time() - 5,
                }
            ),
            encoding="utf-8",
        )
        monkeypatch.setattr(status_mod, "is_same_process", lambda pid, *a, **kw: pid == os.getpid())

        async def _body(app, pilot, notes):
            await pilot.pause()
            details = app.query_one("#details-view", RunDetailsView)
            assert details.run_info is not None
            assert details.run_info.status == "running"
            assert "still in progress" in _general_text(app).lower()

            # Transition the run on disk: remove lock and write finalized manifest + parent meta.json.
            lock_path.unlink()
            (live_dir / "meta.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "manifest_type": "pubrun-meta-snapshot",
                        "hardware": {
                            "cpu": {
                                "model": "AMD EPYC 9654",
                                "logical_cores": 64,
                                "architecture": "x86_64",
                            },
                            "memory_total_bytes": 128 * 1024**3,
                            "capture_state": {"status": "complete"},
                        },
                        "git": {
                            "commit": "f" * 40,
                            "branch": "feat/hydrated",
                            "dirty": False,
                            "capture_state": {"status": "complete"},
                        },
                    }
                ),
                encoding="utf-8",
            )
            (live_dir / "manifest.json").write_text(
                json.dumps(
                    {
                        "schema_version": "1.0",
                        "meta_ref": "meta.json",
                        "run": {"run_id": "livefin1"},
                        "status": {"outcome": "completed", "exit_code": 0},
                        "timing": {
                            "started_at_utc": time.time() - 5,
                            "ended_at_utc": time.time(),
                            "elapsed_seconds": 5.0,
                        },
                        "invocation": {
                            "script": {"basename": "train.py"},
                            "argv": ["train.py", "--epochs", "3"],
                            "rerun_command": "python train.py --epochs 3",
                        },
                        "hardware": {"capture_state": {"status": "suppressed"}},
                        "git": {"capture_state": {"status": "suppressed"}},
                        "packages": {
                            "records": [
                                {"name": "numpy", "version": "1.26.4", "editable": False},
                                {"name": "scipy", "version": "1.13.0", "editable": False},
                            ],
                            "capture_state": {"status": "complete"},
                        },
                        "subprocesses": [
                            {
                                "argv": ["echo", "done"],
                                "started_at_utc": time.time() - 2,
                                "elapsed_seconds": 0.25,
                                "duration_clock": "monotonic",
                                "exit_code": 0,
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            details.refresh_live_metrics()
            await app.workers.wait_for_complete()
            await pilot.pause()

            assert details.run_info is not None
            assert details.run_info.status == "completed"
            gen = _general_text(app)
            assert "  Status:        COMPLETED" in gen.splitlines()
            assert "AMD EPYC 9654" in gen
            assert "feat/hydrated" in gen
            assert "still in progress" not in gen.lower()

            pkg_table = app.query_one("#packages-table", DataTable)
            sub_table = app.query_one("#subprocesses-table", DataTable)
            assert pkg_table.row_count == 2
            assert sub_table.row_count == 1

        _run_app(runs, _body, monkeypatch)

    def test_refresh_live_metrics_live_probe_runs_off_event_loop_thread(self, tmp_path, monkeypatch):
        import threading

        runs = tmp_path / "runs"
        live_dir = runs / "pubrun-livewkr1"
        live_dir.mkdir(parents=True)
        lock_path = live_dir / ".pubrun.lock"
        lock_payload = {
            "pid": 999999,
            "run_id": "livewkr1",
            "script": "train.py",
            "argv": ["--step", "10"],
            "hostname": "elsewhere-host",
            "started_at_utc": time.time(),
        }
        lock_path.write_text(json.dumps(lock_payload), encoding="utf-8")

        probe_threads = []
        orig_run_info = details_mod.RunInfo

        def _spy_run_info(path, **kwargs):
            probe_threads.append(threading.get_ident())
            return orig_run_info(path, **kwargs)

        async def _body(app, pilot, notes):
            details = app.query_one("#details-view", RunDetailsView)
            details.display_run(RunInfo(live_dir))
            await pilot.pause()

            loop_thread = threading.get_ident()
            lock_payload["argv"] = ["--step", "20"]
            lock_path.write_text(json.dumps(lock_payload), encoding="utf-8")
            monkeypatch.setattr(details_mod, "RunInfo", _spy_run_info)

            details.refresh_live_metrics()
            await app.workers.wait_for_complete()
            await pilot.pause()

            assert len(probe_threads) >= 1
            assert all(tid != loop_thread for tid in probe_threads)
            assert "  Arguments:     --step 20" in _general_text(app).splitlines()

        _run_app(runs, _body, monkeypatch)

    def test_refresh_live_metrics_live_probe_stale_selection_keeps_new_run(self, tmp_path, monkeypatch):
        import threading

        runs = tmp_path / "runs"
        live_dir = runs / "pubrun-livestl1"
        live_dir.mkdir(parents=True)
        lock_path = live_dir / ".pubrun.lock"
        lock_path.write_text(
            json.dumps(
                {
                    "pid": 999999,
                    "run_id": "livestl1",
                    "script": "slow_live.py",
                    "argv": ["--epoch", "1"],
                    "hostname": "elsewhere-host",
                    "started_at_utc": time.time(),
                }
            ),
            encoding="utf-8",
        )
        other_dir = _write_run(runs, "other999", script="other_done.py", age=30)

        probe_started = threading.Event()
        allow_finish = threading.Event()
        orig_run_info = details_mod.RunInfo

        def _blocking_run_info(path, **kwargs):
            probe_started.set()
            assert allow_finish.wait(timeout=5.0)
            return orig_run_info(path, **kwargs)

        async def _body(app, pilot, notes):
            details = app.query_one("#details-view", RunDetailsView)
            details.display_run(RunInfo(live_dir))
            await pilot.pause()
            assert "  Run ID:        livestl1" in _general_text(app).splitlines()

            monkeypatch.setattr(details_mod, "RunInfo", _blocking_run_info)
            details.refresh_live_metrics()

            # Wait until the background worker has entered the blocking probe.
            for _ in range(100):
                if probe_started.is_set():
                    break
                await pilot.pause(0.01)
            assert probe_started.is_set()

            # Switch selection while the live probe is still blocked.
            details.display_run(orig_run_info(other_dir))
            await pilot.pause()
            assert details.run_info is not None
            assert details.run_info.run_dir == other_dir

            # Unblock the stale probe and wait for worker completion.
            allow_finish.set()
            await app.workers.wait_for_complete()
            await pilot.pause()

            # Newly selected run remains displayed; stale probe result was discarded.
            assert details.run_info is not None
            assert details.run_info.run_dir == other_dir
            assert details.run_info.run_id == "other999"
            gen_lines = _general_text(app).splitlines()
            assert "  Run ID:        other999" in gen_lines
            assert "  Script:        other_done.py" in gen_lines
            assert details._live_probe_in_flight is False

        _run_app(runs, _body, monkeypatch)


# --------------------------------------------------------------------------- #
# E-17: RunResourcesView states
# --------------------------------------------------------------------------- #


class TestRunResourcesStates:
    def test_corrupt_events_file_shows_no_samples(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(
            runs,
            "res00001",
            logs={"events.jsonl": "{broken\nnot json at all\n"},
        )

        async def _body(app, pilot, notes):
            view = app.query_one("#resources-view", RunResourcesView)
            view.display_run(RunInfo(run_dir))
            await pilot.pause()
            assert str(app.query_one("#resources-body").render()).startswith(
                "No resource samples recorded for this run"
            )

        _run_app(runs, _body, monkeypatch)

    def test_reader_exception_is_rendered_not_raised(self, tmp_path, monkeypatch):
        from pubrun.report import diagnostics as diag_mod

        def _boom(_path):
            raise RuntimeError("bad series")

        monkeypatch.setattr(diag_mod, "read_resource_series", _boom)
        runs = tmp_path / "runs"
        run_dir = _write_run(runs, "res00002", logs={"events.jsonl": ""})

        async def _body(app, pilot, notes):
            view = app.query_one("#resources-view", RunResourcesView)
            view.display_run(RunInfo(run_dir))
            await pilot.pause()
            assert (
                str(app.query_one("#resources-body").render())
                == "Could not render resource usage: RuntimeError: bad series"
            )

        _run_app(runs, _body, monkeypatch)


# --------------------------------------------------------------------------- #
# 54tih-yic99: Bulk prune modal + stderr capture, safe_delete_run_dir, hydration,
#         in-memory sidebar, lazy tabs, keybindings, and atomic ConfigPanel
# --------------------------------------------------------------------------- #


class TestBulkPruneConfirmationAndStderr:
    def test_execute_prune_opens_modal_cancel_preserves_confirm_deletes_and_captures_stderr(
        self, tmp_path, monkeypatch, capsys
    ):
        from pubrun.tui.widgets.actions import ConfirmBulkPruneModal

        runs = tmp_path / "runs"
        old1 = _write_run(runs, "prun0001", age=30 * 86400, logs={"stdout.log": "A" * 2048})
        old2 = _write_run(runs, "prun0002", age=40 * 86400, logs={"stdout.log": "B" * 2048})
        recent = _write_run(runs, "keep0001", age=60)

        real_clean = actions_mod.clean_runs

        def _clean_with_stderr(*args, **kwargs):
            import sys as _sys

            print("Simulated stderr warning from clean_runs", file=_sys.stderr)
            return real_clean(*args, **kwargs)

        monkeypatch.setattr(actions_mod, "clean_runs", _clean_with_stderr)

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-actions")
            panel = app.query_one("#actions-view", ActionsPanel)

            # 1. Invalid age reports error and does NOT open modal.
            panel.query_one("#input-clean-older", Input).value = "2w"
            await pilot.pause()
            notes.clear()
            panel.query_one("#btn-prune-execute", Button).press()
            await pilot.pause()
            assert not isinstance(app.screen, ConfirmBulkPruneModal)
            assert any(sev == "error" for _, sev in notes)

            # 2. Zero matching runs notifies without opening modal.
            panel.query_one("#input-clean-older", Input).value = "365d"
            await pilot.pause()
            notes.clear()
            panel.query_one("#btn-prune-execute", Button).press()
            await pilot.pause()
            assert not isinstance(app.screen, ConfirmBulkPruneModal)
            assert any("No runs match" in msg for msg, _ in notes)

            # 3. Valid criteria: dry-run preview captures clean_runs stderr cleanly without bleeding out.
            panel.query_one("#input-clean-older", Input).value = "7d"
            await pilot.pause()
            panel.query_one("#btn-prune-dry", Button).press()
            await _wait_until(
                pilot,
                lambda: "Simulated stderr warning from clean_runs"
                in "\n".join(_log_lines(panel.query_one("#cleanup-log-output", RichLog))),
            )
            dry_log_text = "\n".join(_log_lines(panel.query_one("#cleanup-log-output", RichLog)))
            assert "Simulated stderr warning from clean_runs" in dry_log_text
            assert old1.exists() and old2.exists() and recent.exists()

            # 4. Execute prune opens modal with exact count & disk size; cancel deletes nothing.
            panel.query_one("#btn-prune-execute", Button).press()
            modal = await _wait_for_modal(
                app, pilot, ConfirmBulkPruneModal, "#btn-cancel-bulk-prune"
            )
            assert modal.matched_count == 2
            assert modal.total_size_bytes >= 4096
            rendered = " ".join(str(lbl.render()) for lbl in modal.query("Label"))
            assert "2 run(s)" in rendered

            modal.query_one("#btn-cancel-bulk-prune", Button).press()
            await _wait_until(pilot, lambda: not isinstance(app.screen, ConfirmBulkPruneModal))
            assert not isinstance(app.screen, ConfirmBulkPruneModal)
            assert old1.exists() and old2.exists() and recent.exists()

            # 5. Re-open and confirm -> requires typing 'yes', deletes only the confirmed candidates (old1/old2), keeps recent.
            panel.query_one("#btn-prune-execute", Button).press()
            confirm_modal = await _wait_for_modal(
                app, pilot, ConfirmBulkPruneModal, "#input-confirm-bulk-yes"
            )
            confirm_btn = confirm_modal.query_one("#btn-confirm-bulk-prune", Button)
            assert confirm_btn.disabled is True
            confirm_modal.query_one("#input-confirm-bulk-yes", Input).value = "yes"
            await pilot.pause()
            assert confirm_btn.disabled is False
            confirm_btn.press()
            await _wait_until(
                pilot,
                lambda: (
                    not isinstance(app.screen, ConfirmBulkPruneModal)
                    and not old1.exists()
                    and not old2.exists()
                    and "Pruning complete: deleted 2 run(s)."
                    in "\n".join(_log_lines(panel.query_one("#cleanup-log-output", RichLog)))
                ),
            )

            assert not old1.exists()
            assert not old2.exists()
            assert recent.exists()
            log_text = "\n".join(_log_lines(panel.query_one("#cleanup-log-output", RichLog)))
            assert "Deleted: pubrun-prun0001" in log_text
            assert "Deleted: pubrun-prun0002" in log_text
            assert "Pruning complete: deleted 2 run(s)." in log_text

        _run_app(runs, _body, monkeypatch)
        # No raw stderr bled outside the TUI.
        assert "Simulated stderr warning from clean_runs" not in capsys.readouterr().err

    def test_prune_preview_and_execute_exclude_active_running_and_old_remote_locked_runs(
        self, tmp_path, monkeypatch
    ):
        import os
        from pubrun import status as status_mod
        from pubrun.status import _dir_size
        from pubrun.tui.widgets.actions import ConfirmBulkPruneModal

        runs = tmp_path / "runs"
        old1 = _write_run(runs, "prun1001", age=30 * 86400, logs={"stdout.log": "A" * 2048})
        old2 = _write_run(runs, "prun1002", age=40 * 86400, logs={"stdout.log": "B" * 2048})
        recent = _write_run(runs, "keep1001", age=60)

        # Old active local run -> classified STATUS_RUNNING, must be skipped by STATUS_RUNNING guard.
        active_old = runs / "pubrun-actold01"
        active_old.mkdir(parents=True)
        (active_old / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "pid": os.getpid(),
                    "run_id": "actold01",
                    "script": "train.py",
                    "hostname": "",
                    "started_at_utc": time.time() - 30 * 86400,
                }
            ),
            encoding="utf-8",
        )
        (active_old / "stdout.log").write_text("X" * 16384, encoding="utf-8")

        # Old (>48h) remote-locked run -> classified crashed, must be skipped by lock_state == "remote" guard.
        remote_old = runs / "pubrun-remold01"
        remote_old.mkdir(parents=True)
        (remote_old / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "pid": 424242,
                    "run_id": "remold01",
                    "script": "train.py",
                    "hostname": "other-hpc-node-never-local",
                    "started_at_utc": time.time() - 30 * 86400,
                }
            ),
            encoding="utf-8",
        )
        (remote_old / "stdout.log").write_text("Y" * 16384, encoding="utf-8")

        monkeypatch.setattr(status_mod, "is_same_process", lambda pid, *a, **kw: pid == os.getpid())
        expected_bytes = _dir_size(old1) + _dir_size(old2)

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-actions")
            panel = app.query_one("#actions-view", ActionsPanel)

            # Include "running" so _preview_prune_candidates receives the active run from filter_runs.
            panel.query_one("#input-clean-older", Input).value = "7d"
            panel.query_one("#input-clean-status", Input).value = (
                "completed,failed,crashed,ghost,running"
            )
            await pilot.pause()

            panel.query_one("#btn-prune-execute", Button).press()
            modal = await _wait_for_modal(
                app,
                pilot,
                ConfirmBulkPruneModal,
                ("#input-confirm-bulk-yes", "#btn-confirm-bulk-prune"),
            )
            assert modal.matched_count == 2
            assert modal.total_size_bytes == expected_bytes

            confirm_btn = modal.query_one("#btn-confirm-bulk-prune", Button)
            assert confirm_btn.disabled is True
            modal.query_one("#input-confirm-bulk-yes", Input).value = "yes"
            await pilot.pause()
            assert confirm_btn.disabled is False
            confirm_btn.press()
            await pilot.pause()
            await pilot.pause()

            assert not old1.exists()
            assert not old2.exists()
            assert recent.exists()
            assert active_old.exists()
            assert remote_old.exists()

        _run_app(runs, _body, monkeypatch)


class TestSafeDeleteGuardsAndLabels:
    def test_handle_deletion_and_archive_delete_raw_refuse_symlink_escape_and_remote_lock(
        self, tmp_path, monkeypatch
    ):
        import os

        runs = tmp_path / "runs"
        runs.mkdir(parents=True)

        # 1. Symlink run directory
        real_target = tmp_path / "outside_real"
        real_target.mkdir()
        (real_target / "secret.txt").write_text("keep", encoding="utf-8")
        sym_dir = runs / "pubrun-sym00001"
        sym_dir.symlink_to(real_target)
        sym_info = RunInfo(sym_dir, keep_manifest=False)

        # 2. Out-of-output-dir path
        outside_run = _write_run(tmp_path / "other_runs", "esc00001")
        outside_info = RunInfo(outside_run, keep_manifest=False)

        # 3. Remote-locked run directory
        remote_dir = _write_run(runs, "rem00001")
        (remote_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "pid": 424242,
                    "run_id": "rem00001",
                    "hostname": "other-hpc-node-never-local",
                    "started_at_utc": time.time(),
                }
            ),
            encoding="utf-8",
        )
        remote_info = RunInfo(remote_dir, keep_manifest=False)

        # 4. Active local-locked run directory
        active_dir = _write_run(runs, "act00001")
        (active_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "pid": os.getpid(),
                    "run_id": "act00001",
                    "script": "train.py",
                    "hostname": "",
                    "started_at_utc": time.time(),
                }
            ),
            encoding="utf-8",
        )
        from pubrun import status as status_mod

        monkeypatch.setattr(status_mod, "is_same_process", lambda pid, *a, **kw: pid == os.getpid())
        active_info = RunInfo(active_dir, keep_manifest=False)

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-actions")
            panel = app.query_one("#actions-view", ActionsPanel)

            # Check archive destination label and cleanup hints
            dest_text = str(panel.query_one("#lbl-archive-dest").render())
            assert "<output_dir>/archive/<run_id>.zip" in dest_text
            hint_text = str(panel.query_one("#lbl-cleanup-hints").render())
            for st in ("completed", "failed", "interrupted", "broken pipe", "running", "crashed", "ghost"):
                assert st in hint_text

            # Verify handle_deletion_result refuses all 4 unsafe targets and keeps run_info intact.
            for unsafe_info in (sym_info, outside_info, remote_info, active_info):
                panel.display_run(unsafe_info)
                await pilot.pause()
                notes.clear()
                panel.handle_deletion_result(True)
                await pilot.pause()
                assert any(sev == "error" and msg.startswith("Deletion failed: ") for msg, sev in notes)
                assert panel.run_info is unsafe_info
                assert unsafe_info.run_dir.exists()

            # Verify archive_selected_run(delete_raw=True) refuses symlink and out-of-root
            # directories upfront without creating any archive, while remote/active locks
            # fail at safe_delete_run_dir after confirmation.
            panel.query_one("#check-delete-raw", Checkbox).value = True
            for upfront_unsafe in (sym_info, outside_info):
                panel.display_run(upfront_unsafe)
                await pilot.pause()
                notes.clear()
                panel.archive_selected_run()
                await pilot.pause()
                assert not isinstance(app.screen, ConfirmDeleteModal)
                assert any(sev == "error" and msg.startswith("Archive failed: ") for msg, sev in notes)
                assert upfront_unsafe.run_dir.exists()
            archive_dir = runs / "archive"
            assert not archive_dir.exists() or list(archive_dir.glob("*.zip")) == []

            for unsafe_info in (remote_info, active_info):
                panel.display_run(unsafe_info)
                await pilot.pause()
                notes.clear()
                panel.archive_selected_run()
                modal = await _wait_for_modal(app, pilot, ConfirmDeleteModal, "#input-confirm-yes")
                modal.query_one("#input-confirm-yes", Input).value = "yes"
                confirm_btn = await _wait_button_enabled(pilot, modal, "#btn-confirm-del")
                confirm_btn.press()
                await pilot.pause()
                await pilot.pause()
                assert any(sev == "error" and msg.startswith("Deletion failed: ") for msg, sev in notes)
                assert unsafe_info.run_dir.exists()

            assert real_target.exists() and (real_target / "secret.txt").exists()

        _run_app(runs, _body, monkeypatch)


class TestHydrationSidebarLazyAndKeybindings:
    def test_hpc_meta_ref_hydration_once_dirty_none_pkg_search_and_actions_under_keep_manifest_false(
        self, tmp_path, monkeypatch
    ):
        from textual.widgets import DataTable
        from pubrun.report import utils as report_utils

        runs = tmp_path / "runs"
        child_dir = runs / "pubrun-hpc00001"
        child_dir.mkdir(parents=True)
        # Parent meta.json inside child run dir (allowed under default confinement).
        (child_dir / "meta.json").write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "manifest_type": "pubrun-meta-snapshot",
                    "host": {
                        "hostname": "hpc-node-42",
                        "os_name": "Linux",
                        "os_release": "6.6.0",
                        "capture_state": {"status": "complete"},
                    },
                    "hardware": {
                        "cpu": {"model": "AMD EPYC 9654", "logical_cores": 96, "architecture": "x86_64"},
                        "memory_total_bytes": 512 * 1024**3,
                        "capture_state": {"status": "complete"},
                    },
                    "git": {
                        "commit": "deadbeef" * 5,
                        "branch": "hpc-main",
                        "dirty": None,
                        "capture_state": {"status": "complete"},
                    },
                    "packages": {
                        "records": [
                            {"name": "numpy", "version": "1.26.4", "editable": False},
                            {"name": "scipy", "version": "1.13.0", "editable": False},
                        ],
                        "capture_state": {"status": "complete"},
                    },
                }
            ),
            encoding="utf-8",
        )
        (child_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": "1.0",
                    "meta_ref": "meta.json",
                    "run": {"run_id": "hpc00001"},
                    "status": {"outcome": "completed", "exit_code": 0},
                    "timing": {"started_at_utc": time.time() - 10, "elapsed_seconds": 2.0},
                    "invocation": {
                        "script": {"basename": "hpc_train.py"},
                        "argv": ["hpc_train.py", "--batch", "64"],
                        "rerun_command": "python hpc_train.py --batch 64",
                    },
                    "host": {"capture_state": {"status": "suppressed"}},
                    "hardware": {"capture_state": {"status": "suppressed"}},
                    "git": {"capture_state": {"status": "suppressed"}},
                    "packages": {"capture_state": {"status": "suppressed"}},
                }
            ),
            encoding="utf-8",
        )

        other_dir = _write_run(
            runs,
            "hpc00002",
            script="other.py",
            age=100,
            extra={
                "git": {"commit": "1" * 40, "branch": "main", "dirty": False},
                "packages": {
                    "records": [
                        {"name": "numpy", "version": "2.0.0", "editable": False},
                        {"name": "pandas", "version": "2.2.0", "editable": False},
                    ]
                },
            },
        )

        hydrate_calls = []
        real_hydrate = report_utils.hydrate_manifest_with_report

        def _spy_hydrate(path, manifest):
            hydrate_calls.append(path)
            return real_hydrate(path, manifest)

        monkeypatch.setattr(report_utils, "hydrate_manifest_with_report", _spy_hydrate)

        async def _body(app, pilot, notes):
            await pilot.pause()
            # Auto-selected newest run (hpc00001) on mount with keep_manifest=False.
            assert app.selected_run_info is not None
            assert app.selected_run_info.run_id == "hpc00001"
            assert app.selected_run_info.manifest is None
            # Hydrated exactly ONCE per display_run!
            assert len(hydrate_calls) == 1

            gen = _general_text(app)
            assert "AMD EPYC 9654" in gen
            assert "hpc-node-42" in gen
            assert "hpc-main" in gen
            assert "Repo Dirty:     not checked" in gen

            # Hydrated parent packages are populated in #packages-table.
            pkg_table = app.query_one("#packages-table", DataTable)
            assert pkg_table.row_count == 2

            # Set #pkg-search filter and switch runs -> filter reapplies automatically.
            details = app.query_one("#details-view", RunDetailsView)
            details.query_one("#pkg-search", Input).value = "numpy"
            await pilot.pause()
            assert pkg_table.row_count == 1

            details.display_run(RunInfo(other_dir, keep_manifest=False))
            await pilot.pause()
            assert pkg_table.row_count == 1
            assert pkg_table.get_row_at(0)[0] == "numpy"
            assert pkg_table.get_row_at(0)[1] == "2.0.0"
            assert "Repo Dirty:     False" in _general_text(app)

            # Switch back to hpc00001 and activate Actions tab -> citations work under keep_manifest=False.
            app._select_run(RunInfo(child_dir, keep_manifest=False))
            await _show_tab(app, pilot, "tab-actions")
            actions = app.query_one("#actions-view", ActionsPanel)
            assert actions.rerun_command == "python hpc_train.py --batch 64"
            assert actions.raw_manifest is not None
            citation_text = str(actions.query_one("#lbl-methods-citation").render())
            assert "AMD EPYC 9654" in citation_text

        _run_app(runs, _body, monkeypatch)

    def test_in_memory_search_zero_scans_args_status_leaf_nodes_and_onboarding(self, tmp_path, monkeypatch):
        # 1. Zero-run onboarding guidance
        empty_runs = tmp_path / "empty_runs"

        async def _empty_body(app, pilot, notes):
            await pilot.pause()
            gen = _general_text(app)
            assert "import pubrun" in gen
            assert "pubrun init" in gen

        _run_app(empty_runs, _empty_body, monkeypatch)

        # 2. In-memory search with zero disk scans, matching args & status, and leaf nodes
        runs = tmp_path / "runs"
        _write_run(
            runs,
            "srch0001",
            script="train.py",
            age=10,
            extra={
                "invocation": {
                    "script": {"basename": "train.py"},
                    "argv": ["train.py", "--lr", "0.001", "--model", "resnet"],
                }
            },
        )
        _write_run(
            runs,
            "srch0002",
            script="eval.py",
            age=20,
            extra={"status": {"outcome": "failed", "exit_code": 1}},
        )

        scan_calls = []
        real_scan = sidebar_mod.scan_runs

        def _spy_scan(*args, **kwargs):
            scan_calls.append((args, kwargs))
            return real_scan(*args, **kwargs)

        monkeypatch.setattr(sidebar_mod, "scan_runs", _spy_scan)

        async def _body(app, pilot, notes):
            await pilot.pause()
            # Exactly 1 scan on mount, using keep_manifest=False.
            assert len(scan_calls) == 1
            assert scan_calls[0][1].get("keep_manifest") is False

            tree = app.query_one("#runs-tree", Tree)
            assert all(child.allow_expand is False for child in tree.root.children)

            search = app.query_one("#runs-search", Input)
            search.value = "resnet"
            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
            assert _tree_labels(app) == ["train.py [srch0001] • COMPLETED"]

            search.value = "FAILED"
            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
            assert _tree_labels(app) == ["eval.py [srch0002] • FAILED"]

            search.value = ""
            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
            assert len(_tree_labels(app)) == 2

            # Zero additional scan_runs() calls during typing!
            assert len(scan_calls) == 1

        _run_app(runs, _body, monkeypatch)

    def test_keybindings_project_config_tab_and_yield_to_focused_input(self, tmp_path, monkeypatch):
        from pubrun.tui.app import KeybindHelpModal

        runs = tmp_path / "runs"
        _write_run(runs, "keys0001", script="train.py", age=10)

        async def _body(app, pilot, notes):
            await pilot.pause()
            tabs = app.query_one("#workspace-tabs", TabbedContent)

            # Tab 6 is renamed from "TUI Settings" to "Project Config".
            cfg_tab = tabs.get_tab("tab-config")
            assert str(cfg_tab.label) == "Project Config"

            # Unfocused number keys 2..6 and 1 switch tabs.
            await pilot.press("2")
            await pilot.pause()
            assert tabs.active == "tab-logs"

            await pilot.press("6")
            await pilot.pause()
            assert tabs.active == "tab-config"

            await pilot.press("1")
            await pilot.pause()
            assert tabs.active == "tab-details"

            # '?' opens KeybindHelpModal when unfocused.
            await pilot.press("?")
            await _wait_for_modal(app, pilot, KeybindHelpModal, "#dialog-container")
            await pilot.press("escape")
            for _ in range(20):
                await pilot.pause()
                if not isinstance(app.screen, KeybindHelpModal):
                    break
            assert not isinstance(app.screen, KeybindHelpModal)

            # '/' focuses #runs-search; once focused, 1-6, /, ? go into the Input, NOT bindings!
            await pilot.press("/")
            await pilot.pause()
            search = app.query_one("#runs-search", Input)
            assert app.focused is search

            await pilot.press("2", "?", "/")
            await pilot.pause()
            assert tabs.active == "tab-details"
            assert not isinstance(app.screen, KeybindHelpModal)
            assert search.value == "2?/"

        _run_app(runs, _body, monkeypatch)


class TestConfigPanelHardening:
    def test_target_path_imports_mode_regex_rejection_nondict_guard_and_sidebar_refresh(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.chdir(tmp_path)
        runs_a = tmp_path / "runs_a"
        runs_b = tmp_path / "runs_b"
        _write_run(runs_a, "aaaa1111", script="a.py")
        _write_run(runs_b, "bbbb2222", script="b.py")

        # Write a .pubrun.toml with a non-dict section ("events" as scalar) to verify guard.
        (tmp_path / ".pubrun.toml").write_text(
            '[core]\noutput_dir = "runs_a"\n\n[imports]\nmode = "noauto"\n\nevents = "broken"\n',
            encoding="utf-8",
        )

        async def _drive():
            # Unpinned output_dir=None (no explicit --dir) so changing output_dir refreshes sidebar!
            app = PubrunTUIApp(output_dir=None)
            notes = _capture_notifications(app, monkeypatch)
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-config")
                panel = app.query_one("#config-view", ConfigPanel)
                sidebar = app.query_one("#sidebar", RunsSidebar)
                assert [r.run_id for r in sidebar.all_runs] == ["aaaa1111"]

                # Target path header displays resolved .pubrun.toml
                header_text = str(panel.query_one("#cfg-target-path").render())
                assert str(tmp_path / ".pubrun.toml") in header_text

                # [imports].mode initialized from resolved config + precedence hint present
                imports_sel = panel.query_one("#cfg-imports-mode", Select)
                assert imports_sel.value == "noauto"
                assert "takes precedence" in str(panel.query_one("#cfg-imports-mode-hint").render())

                # Invalid regex aborts save, notifies error, preserves user input AND disk file!
                regex_input = panel.query_one("#cfg-sensitive-regex", Input)
                orig_disk = (tmp_path / ".pubrun.toml").read_text(encoding="utf-8")
                regex_input.value = "[unclosed"
                await pilot.pause()
                notes.clear()
                panel.save_settings()
                await pilot.pause()
                assert any(sev == "error" and "regex" in msg.lower() for msg, sev in notes)
                assert regex_input.value == "[unclosed"
                assert (tmp_path / ".pubrun.toml").read_text(encoding="utf-8") == orig_disk

                # Fix regex, switch imports.mode and output_dir -> saves atomically and refreshes sidebar!
                regex_input.value = "(?i)token"
                imports_sel.value = "minimal"
                panel.query_one("#cfg-output-dir", Input).value = "runs_b"
                await pilot.pause()
                notes.clear()
                panel.save_settings()
                await pilot.pause()
                await pilot.pause()

                assert notes[0] == ("Configuration saved to: .pubrun.toml", "information")
                # No leftover .tmp files in tmp_path
                assert not list(tmp_path.glob("*.tmp"))
                # Saved TOML parses cleanly and preserves non-dict section recovery
                saved = tomllib.loads((tmp_path / ".pubrun.toml").read_text(encoding="utf-8"))
                assert saved["imports"]["mode"] == "minimal"
                assert saved["core"]["output_dir"] == "runs_b"
                assert saved["events"]["enabled"] is True
                assert saved["redaction"]["sensitive_keys_regex"] == "(?i)token"
                # Sidebar refreshed to runs_b!
                assert [r.run_id for r in sidebar.all_runs] == ["bbbb2222"]

        asyncio.run(_drive())

    def test_atomic_write_cleans_up_temp_file_on_replace_failure(self, tmp_path, monkeypatch):
        from pubrun.tui.widgets import config as config_mod

        def _boom(_src, _dst):
            raise OSError("simulated replace failure")

        monkeypatch.setattr(config_mod.os, "replace", _boom)
        target = tmp_path / ".pubrun.toml"
        with pytest.raises(OSError, match="simulated replace failure"):
            config_mod._atomic_write_text(target, "[core]\nauto_start = true\n")
        assert not target.exists()
        assert not list(tmp_path.glob("*.tmp"))

    def test_env_var_output_dir_expansion_preserves_portable_string_and_respects_env_and_explicit_pinning(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.chdir(tmp_path)
        monkeypatch.setenv("TEST_BASE", str(tmp_path))

        # 1. Saving "$TEST_BASE/my_runs" discovers expanded runs, keeps #cfg-output-dir unexpanded,
        #    and preserves "$TEST_BASE/my_runs" across a second save without spurious sidebar refresh.
        my_runs = tmp_path / "my_runs"
        _write_run(my_runs, "env00001", script="exp.py")

        async def _drive_env_expansion():
            app = PubrunTUIApp(output_dir=None)
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-config")
                panel = app.query_one("#config-view", ConfigPanel)
                sidebar = app.query_one("#sidebar", RunsSidebar)
                out_input = panel.query_one("#cfg-output-dir", Input)

                out_input.value = "$TEST_BASE/my_runs"
                await pilot.pause()
                panel.save_settings()
                await pilot.pause()
                await pilot.pause()

                assert len(sidebar.all_runs) == 1
                assert sidebar.all_runs[0].run_id == "env00001"
                assert out_input.value == "$TEST_BASE/my_runs"

                # Second save preserves the portable string and does not spuriously refresh sidebar.
                posts = _capture_posts(app, monkeypatch)
                panel.save_settings()
                await pilot.pause()
                await pilot.pause()

                saved = tomllib.loads((tmp_path / ".pubrun.toml").read_text(encoding="utf-8"))
                assert saved["core"]["output_dir"] == "$TEST_BASE/my_runs"
                assert out_input.value == "$TEST_BASE/my_runs"
                assert "RefreshSidebar" not in posts

        asyncio.run(_drive_env_expansion())

        # 2. PUBRUN_OUTPUT_DIR takes precedence over saved ConfigPanel output_dir.
        env_runs = tmp_path / "env_runs"
        other_runs = tmp_path / "other_runs"
        _write_run(env_runs, "envovr01", script="env.py")
        _write_run(other_runs, "other001", script="other.py")
        monkeypatch.setenv("PUBRUN_OUTPUT_DIR", str(env_runs))

        async def _drive_env_precedence():
            app = PubrunTUIApp(output_dir=None)
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-config")
                panel = app.query_one("#config-view", ConfigPanel)
                sidebar = app.query_one("#sidebar", RunsSidebar)
                assert [r.run_id for r in sidebar.all_runs] == ["envovr01"]

                panel.query_one("#cfg-output-dir", Input).value = "other_runs"
                await pilot.pause()
                panel.save_settings()
                await pilot.pause()
                await pilot.pause()

                saved = tomllib.loads((tmp_path / ".pubrun.toml").read_text(encoding="utf-8"))
                assert saved["core"]["output_dir"] == "other_runs"
                assert [r.run_id for r in sidebar.all_runs] == ["envovr01"]

        asyncio.run(_drive_env_precedence())

        # 3. Explicit --dir (output_dir=str(runs_a)) pins the sidebar even when ConfigPanel saves runs_b.
        monkeypatch.delenv("PUBRUN_OUTPUT_DIR", raising=False)
        runs_a = tmp_path / "runs_a"
        runs_b = tmp_path / "runs_b"
        _write_run(runs_a, "pina0001", script="a.py")
        _write_run(runs_b, "pinb0002", script="b.py")

        async def _drive_explicit_pinning():
            app = PubrunTUIApp(output_dir=str(runs_a))
            async with app.run_test() as pilot:
                await _show_tab(app, pilot, "tab-config")
                panel = app.query_one("#config-view", ConfigPanel)
                sidebar = app.query_one("#sidebar", RunsSidebar)
                assert [r.run_id for r in sidebar.all_runs] == ["pina0001"]

                panel.query_one("#cfg-output-dir", Input).value = "runs_b"
                await pilot.pause()
                panel.save_settings()
                await pilot.pause()
                await pilot.pause()

                saved = tomllib.loads((tmp_path / ".pubrun.toml").read_text(encoding="utf-8"))
                assert saved["core"]["output_dir"] == "runs_b"
                assert [r.run_id for r in sidebar.all_runs] == ["pina0001"]

        asyncio.run(_drive_explicit_pinning())


class TestTuiSecurityAndMarkupHardening:
    """Regression tests for LogViewer symlink rejection and details markup escaping."""

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX symlinks without elevated privileges")
    def test_log_viewer_rejects_symlinks_and_outside_paths(self, tmp_path, monkeypatch):
        from pubrun.tui.widgets.viewer import LogViewer

        outside = tmp_path / "secret.log"
        outside.write_text("TOP_SECRET_DATA\n", encoding="utf-8")

        runs_dir = tmp_path / "runs"
        rd = _write_run(runs_dir, "sym00001", script="a.py")
        (rd / "stdout.log").write_text("normal log line\n", encoding="utf-8")
        (rd / "escape.log").symlink_to(outside)

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-logs")
            viewer = app.query_one("#logs-view", LogViewer)
            names = [f.name for f in viewer.log_files]
            assert "stdout.log" in names
            assert "escape.log" not in names

            # Direct load_log_file on symlink or outside path must refuse.
            viewer.load_log_file(str(rd / "escape.log"))
            await pilot.pause()
            rendered_sym = "\n".join(str(line.text) for line in viewer.query_one("#log-content-area", RichLog).lines)
            assert "TOP_SECRET_DATA" not in rendered_sym
            assert "Refusing" in rendered_sym

            viewer.load_log_file(str(outside))
            await pilot.pause()
            rendered_out = "\n".join(str(line.text) for line in viewer.query_one("#log-content-area", RichLog).lines)
            assert "TOP_SECRET_DATA" not in rendered_out
            assert "Refusing" in rendered_out

        _run_app(runs_dir, _body, monkeypatch)

    def test_details_pane_escapes_markup_in_run_id_exit_code_and_dirty(self, tmp_path, monkeypatch):
        runs_dir = tmp_path / "runs"
        rd = _write_run(runs_dir, "mk000001", script="a.py")
        mpath = rd / "manifest.json"
        m = json.loads(mpath.read_text(encoding="utf-8"))
        m["run"]["run_id"] = "[red]bad[/red]"
        m["status"]["exit_code"] = "[bold]99[/bold]"
        m["git"] = {"commit": "abc", "branch": "main", "dirty": "[blink]yes[/blink]"}
        mpath.write_text(json.dumps(m), encoding="utf-8")

        async def _body(app, pilot, notes):
            await pilot.pause()
            details = app.query_one("#details-view", RunDetailsView)
            assert details.run_info is not None
            details.run_info.run_id = "[red]bad[/red]"
            details.run_info.exit_code = "[bold]99[/bold]"  # type: ignore[assignment]
            details.update_general_pane()
            await pilot.pause()
            rendered = str(details.query_one("#lbl-general-info").render())
            assert "[red]bad[/red]" in rendered
            assert "[bold]99[/bold]" in rendered
            assert "[blink]yes[/blink]" in rendered

        _run_app(runs_dir, _body, monkeypatch)

    def test_config_panel_target_path_uses_ancestor_project_config(self, tmp_path, monkeypatch):
        from pubrun.tui.widgets.config import ConfigPanel

        proj = tmp_path / "proj"
        sub = proj / "nested"
        sub.mkdir(parents=True)
        (proj / ".pubrun.toml").write_text('[core]\noutput_dir = "runs"\n', encoding="utf-8")
        monkeypatch.chdir(sub)
        monkeypatch.setattr(Path, "cwd", classmethod(lambda cls: sub))

        async def _resolve_target() -> Path:
            panel = ConfigPanel()
            return panel._target_path()

        assert asyncio.run(_resolve_target()) == proj / ".pubrun.toml"

    def test_archive_selected_run_atomic_cleanup_on_failure_and_success(
        self, tmp_path, monkeypatch
    ):
        runs = tmp_path / "runs"
        run_dir = _write_run(runs, "atom0001")
        (run_dir / "stdout.log").write_text("line 1\n", encoding="utf-8")

        orig_write = zipfile.ZipFile.write

        async def _body(app, pilot, notes):
            panel = app.query_one("#actions-view", ActionsPanel)
            panel.display_run(RunInfo(run_dir))
            await pilot.pause()

            archive_dir = runs / "archive"

            # 1. Exception mid-archive leaves neither a .zip nor a .tmp file.
            def _fail_oserror(self, *args, **kwargs):
                raise OSError("simulated disk full")

            with monkeypatch.context() as mp:
                mp.setattr(zipfile.ZipFile, "write", _fail_oserror)
                notes.clear()
                panel.archive_selected_run()
                await pilot.pause()

            assert any(sev == "error" and "Archive failed" in msg for msg, sev in notes)
            assert list(archive_dir.glob("*.zip")) == []
            assert list(archive_dir.glob("*.tmp")) == []

            # 2. BaseException mid-archive cleans up temp file and leaves no .zip.
            def _fail_base_exc(self, *args, **kwargs):
                raise KeyboardInterrupt("simulated interrupt")

            with monkeypatch.context() as mp:
                mp.setattr(zipfile.ZipFile, "write", _fail_base_exc)
                with pytest.raises(KeyboardInterrupt, match="simulated interrupt"):
                    panel.archive_selected_run()

            assert list(archive_dir.glob("*.zip")) == []
            assert list(archive_dir.glob("*.tmp")) == []

            # 3. Successful archive writes a valid .zip and leaves zero .tmp files.
            assert zipfile.ZipFile.write is orig_write
            notes.clear()
            panel.archive_selected_run()
            await pilot.pause()

            zip_path = archive_dir / "atom0001.zip"
            assert zip_path.exists()
            assert list(archive_dir.glob("*.tmp")) == []
            with zipfile.ZipFile(zip_path) as zf:
                assert "manifest.json" in zf.namelist()
                assert "stdout.log" in zf.namelist()

        _run_app(runs, _body, monkeypatch)


# --------------------------------------------------------------------------- #
# 70vug-war37: Self-documentation labels, warnings, empty states, and help
# --------------------------------------------------------------------------- #


class TestTuiSelfDocumentation:
    """Behavioral checks for ConfigPanel, ActionsPanel, RunDetailsView, LogViewer, and help."""

    def test_config_panel_labels_hints_bracketed_keys_and_console_mode_save(
        self, tmp_path, monkeypatch
    ):
        from pubrun.tui.widgets.config import _SELECT_OPTIONS

        monkeypatch.chdir(tmp_path)
        runs = tmp_path / "runs"

        expected_console_options = [
            ("Off (do not capture stdout/stderr)", "off"),
            ("Basic (copy stdout/stderr to log files)", "basic"),
            ("Standard (Basic plus UTC timestamps; needed by pubrun combined)", "standard"),
            ("Deep (same as Standard for now)", "deep"),
        ]
        assert _SELECT_OPTIONS["cfg-console-mode"] == expected_console_options

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-config")
            panel = app.query_one("#config-view", ConfigPanel)

            auto_start_label = str(panel.query_one("#cfg-auto-start", Checkbox).label)
            assert "[core].auto_start" in auto_start_label
            assert "[imports].mode" in auto_start_label
            assert "Legacy" in auto_start_label

            imports_hint = str(panel.query_one("#cfg-imports-mode-hint").render())
            assert "[imports].mode takes precedence over [core].auto_start." in imports_hint
            assert "No Auto-Start or Minimal" in imports_hint

            console_hint = str(panel.query_one("#cfg-console-mode-hint").render())
            assert (
                console_hint
                == "The Full import mode captures console output even when this is Off."
            )

            regex_hint = str(panel.query_one("#cfg-sensitive-regex-hint").render())
            assert "Python regular expression" in regex_hint
            assert "(?i)" in regex_hint
            assert "An empty pattern masks every value." in regex_hint

            advanced_note = str(panel.query_one("#cfg-advanced-note").render())
            assert "[capture.*]" in advanced_note
            assert "[capture.resources]" in advanced_note
            assert ".pubrun.toml" in advanced_note
            assert "pubrun show config" in advanced_note

            # Saving preserves the underlying console.capture_mode TOML value.
            panel.query_one("#cfg-console-mode", Select).value = "standard"
            await pilot.pause()
            panel.save_settings()
            await pilot.pause()

            saved = tomllib.loads((tmp_path / ".pubrun.toml").read_text(encoding="utf-8"))
            assert saved["console"]["capture_mode"] == "standard"

        _run_app(runs, _body, monkeypatch)

    def test_actions_archive_warning_and_missing_rerun_copy_toast(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        no_rerun_dir = _write_run(
            runs,
            "norun001",
            extra={"invocation": {"script": {"basename": "train.py"}}},
        )

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-actions")
            panel = app.query_one("#actions-view", ActionsPanel)

            archive_desc = str(panel.query_one("#lbl-archive-dest").render())
            assert "unredacted" in archive_desc
            assert "<output_dir>/archive/<run_id>.zip" in archive_desc
            assert "pubrun bundle" in archive_desc

            panel.display_run(RunInfo(no_rerun_dir))
            await pilot.pause()
            assert panel.rerun_command is None

            notes.clear()
            panel.query_one("#btn-copy-rerun", Button).press()
            await pilot.pause()
            assert notes == [("No rerun command is recorded for this run.", "warning")]

        _run_app(runs, _body, monkeypatch)

    def test_details_onboarding_and_table_empty_states(self, tmp_path, monkeypatch):
        from textual.widgets import DataTable

        # 1. Zero-run onboarding mentions pubrun exec -- <command> and hides table empty states.
        empty_runs = tmp_path / "empty_runs"

        async def _empty_body(app, pilot, notes):
            await pilot.pause()
            gen = _general_text(app)
            assert "=== NO RUNS FOUND ===" in gen
            assert "pubrun exec -- <command>" in gen
            details = app.query_one("#details-view", RunDetailsView)
            assert details.query_one("#pkg-empty-state").display is False
            assert details.query_one("#sub-empty-state").display is False

        _run_app(empty_runs, _empty_body, monkeypatch)

        # 2. All packages and subprocesses empty-state branches and lock-only hiding.
        runs = tmp_path / "runs"
        suppressed_dir = _write_run(
            runs,
            "pkgsup01",
            age=10,
            extra={
                "packages": {
                    "records": [],
                    "capture_state": {"status": "suppressed"},
                },
                "subprocesses": [],
            },
        )
        exec_dir = _write_run(
            runs,
            "pkgexe01",
            age=20,
            extra={
                "packages": {
                    "records": [],
                    "capture_state": {
                        "status": "suppressed",
                        "detail": "non-Python exec wrapper",
                    },
                },
                "subprocesses": [],
            },
        )
        plain_empty_dir = _write_run(
            runs,
            "pkgemp01",
            age=30,
            extra={
                "packages": {"records": [], "capture_state": "malformed"},
                "subprocesses": [],
            },
        )
        populated_dir = _write_run(
            runs,
            "pkgpop01",
            age=40,
            extra={
                "packages": {
                    "records": [
                        {"name": "numpy", "version": "1.26.4", "editable": False},
                    ],
                    "capture_state": {"status": "complete"},
                },
                "subprocesses": [
                    {
                        "argv": ["echo", "ok"],
                        "started_at_utc": time.time() - 5,
                        "elapsed_seconds": 0.1,
                        "duration_clock": "monotonic",
                        "exit_code": 0,
                    }
                ],
            },
        )
        lock_only_dir = runs / "pubrun-lockonly"
        lock_only_dir.mkdir(parents=True)
        (lock_only_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "pid": 999999,
                    "run_id": "lockonly",
                    "script": "live.py",
                    "hostname": "elsewhere-host",
                    "started_at_utc": time.time(),
                }
            ),
            encoding="utf-8",
        )

        async def _body(app, pilot, notes):
            await pilot.pause()
            details = app.query_one("#details-view", RunDetailsView)
            pkg_table = details.query_one("#packages-table", DataTable)
            sub_table = details.query_one("#subprocesses-table", DataTable)
            pkg_empty = details.query_one("#pkg-empty-state")
            sub_empty = details.query_one("#sub-empty-state")

            # Capture-off suppressed run
            details.display_run(RunInfo(suppressed_dir))
            await pilot.pause()
            assert pkg_table.row_count == 0
            assert pkg_empty.display is True
            assert (
                str(pkg_empty.render())
                == 'No packages recorded: package capture was off for this run ([capture.packages].mode = "off").'
            )
            assert sub_table.row_count == 0
            assert sub_empty.display is True
            assert str(sub_empty.render()) == "No child subprocesses recorded for this run."

            # pubrun exec suppressed run
            details.display_run(RunInfo(exec_dir))
            await pilot.pause()
            assert pkg_table.row_count == 0
            assert pkg_empty.display is True
            assert (
                str(pkg_empty.render())
                == "No Python packages are recorded for a 'pubrun exec' run."
            )

            # Plain empty records (including non-dict capture_state guard)
            details.display_run(RunInfo(plain_empty_dir))
            await pilot.pause()
            assert pkg_table.row_count == 0
            assert pkg_empty.display is True
            assert str(pkg_empty.render()) == "No packages recorded for this run."

            # Populated run hides both empty states
            details.display_run(RunInfo(populated_dir))
            await pilot.pause()
            assert pkg_table.row_count == 1
            assert pkg_empty.display is False
            assert sub_table.row_count == 1
            assert sub_empty.display is False

            # Search with no match shows literal search text, including '[/]' without MarkupError
            search_input = details.query_one("#pkg-search", Input)
            search_input.value = "does-not-exist"
            await pilot.pause()
            assert pkg_table.row_count == 0
            assert pkg_empty.display is True
            assert str(pkg_empty.render()) == "No packages match 'does-not-exist'."

            search_input.value = "[/]"
            await pilot.pause()
            assert pkg_table.row_count == 0
            assert pkg_empty.display is True
            assert str(pkg_empty.render()) == "No packages match '[/]'."

            # Clearing search restores rows and hides empty state
            search_input.value = ""
            await pilot.pause()
            assert pkg_table.row_count == 1
            assert pkg_empty.display is False

            # Switching from an empty-state run to a lock-only run hides both empty states
            details.display_run(RunInfo(suppressed_dir))
            await pilot.pause()
            assert pkg_empty.display is True
            assert sub_empty.display is True

            details.display_run(RunInfo(lock_only_dir))
            await pilot.pause()
            assert pkg_table.row_count == 0
            assert sub_table.row_count == 0
            assert pkg_empty.display is False
            assert sub_empty.display is False

        _run_app(runs, _body, monkeypatch)

    def test_log_viewer_no_run_hint_and_keybind_help_navigation_keys(self, tmp_path, monkeypatch):
        from pubrun.tui.app import KeybindHelpModal

        # 1. Launch with no runs: LogViewer shows the hint immediately on mount.
        empty_runs = tmp_path / "empty_runs"
        expected_hint = "Select a run from the sidebar to view its console and event logs."

        async def _empty_body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-logs")
            viewer = app.query_one("#logs-view", LogViewer)
            log_area = viewer.query_one("#log-content-area", RichLog)
            assert _log_lines(log_area) == [expected_hint]

            # Explicit clear() also leaves the hint in place.
            viewer.clear()
            await pilot.pause()
            assert _log_lines(log_area) == [expected_hint]

        _run_app(empty_runs, _empty_body, monkeypatch)

        # 2. '?' opens KeybindHelpModal with run-list and focus navigation keys.
        runs = tmp_path / "runs"
        _write_run(runs, "help0001")

        async def _help_body(app, pilot, notes):
            await pilot.pause()
            await pilot.press("?")
            modal = await _wait_for_modal(app, pilot, KeybindHelpModal, "#dialog-message")
            help_text = str(modal.query_one("#dialog-message").render())
            assert "Up/Down" in help_text
            assert "Enter" in help_text
            assert "Tab" in help_text
            assert "Shift+Tab" in help_text

        _run_app(runs, _help_body, monkeypatch)


# --------------------------------------------------------------------------- #
# 82vut-gez48: Responsive layout, DiffView geometry, modal shortcuts & safety
# --------------------------------------------------------------------------- #


class TestTuiResponsiveLayoutAndDiffGeometry:
    """Behavioral geometry checks across 80x24, 100x30, and 120x40 viewports."""

    @pytest.mark.parametrize("size", [(80, 24), (100, 30), (120, 40)])
    def test_actions_responsive_cleanup_and_copy_buttons_fit_across_viewports(
        self, tmp_path, monkeypatch, size
    ):
        runs = tmp_path / "runs"
        _write_run(runs, "resp0001")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test(size=size) as pilot:
                await _show_tab(app, pilot, "tab-actions")
                panel = app.query_one("#actions-view", ActionsPanel)
                cards = list(panel.query(".panel-card"))
                assert len(cards) >= 3

                left_card, right_card = cards[0], cards[1]
                expected_narrow = size[0] < 100
                assert panel.has_class("narrow-layout") is expected_narrow
                if expected_narrow:
                    assert left_card.region.y < right_card.region.y
                else:
                    assert left_card.region.y == right_card.region.y

                btn_md = panel.query_one("#btn-copy-md", Button)
                btn_latex = panel.query_one("#btn-copy-latex", Button)
                assert left_card.region.contains_region(btn_md.region)
                assert left_card.region.contains_region(btn_latex.region)
                assert 0 <= btn_md.region.x and btn_md.region.right <= size[0]
                assert 0 <= btn_latex.region.x and btn_latex.region.right <= size[0]

                cleanup_inputs = panel.query_one("#cleanup-inputs")
                older = panel.query_one("#input-clean-older", Input)
                status = panel.query_one("#input-clean-status", Input)
                assert older.region.y < status.region.y
                assert cleanup_inputs.region.contains_region(older.region)
                assert cleanup_inputs.region.contains_region(status.region)
                assert 0 <= older.region.x and older.region.right <= size[0]
                assert 0 <= status.region.x and status.region.right <= size[0]

        asyncio.run(_drive())

    def test_actions_responsive_resize_toggles_narrow_layout(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        _write_run(runs, "rsz00001")

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test(size=(120, 40)) as pilot:
                await _show_tab(app, pilot, "tab-actions")
                panel = app.query_one("#actions-view", ActionsPanel)
                cards = list(panel.query(".panel-card"))
                assert panel.has_class("narrow-layout") is False
                assert cards[0].region.y == cards[1].region.y

                await pilot.resize_terminal(80, 24)
                await pilot.pause()
                await pilot.pause()
                assert panel.has_class("narrow-layout") is True
                assert cards[0].region.y < cards[1].region.y
                btn_md = panel.query_one("#btn-copy-md", Button)
                btn_latex = panel.query_one("#btn-copy-latex", Button)
                assert cards[0].region.contains_region(btn_md.region)
                assert cards[0].region.contains_region(btn_latex.region)
                assert btn_latex.region.right <= 80

                await pilot.resize_terminal(100, 30)
                await pilot.pause()
                await pilot.pause()
                assert panel.has_class("narrow-layout") is False
                assert cards[0].region.y == cards[1].region.y

        asyncio.run(_drive())

    @pytest.mark.parametrize("size", [(80, 24), (100, 30), (120, 40)])
    def test_diff_controls_depth_hint_and_output_visibility_across_viewports(
        self, tmp_path, monkeypatch, size
    ):
        runs = tmp_path / "runs"
        _write_run(runs, "diffg001", script="train.py", age=20, extra={"custom": {"x": 1}})
        _write_run(runs, "diffg002", script="train.py", age=10, extra={"custom": {"x": 2}})

        async def _drive():
            app = PubrunTUIApp(output_dir=str(runs))
            async with app.run_test(size=size) as pilot:
                await _show_tab(app, pilot, "tab-diff")
                view = app.query_one("#diff-view", DiffView)
                controls = view.query_one("#diff-controls-card")
                sel_a = view.query_one("#select-diff-a", Select)
                sel_b = view.query_one("#select-diff-b", Select)
                sel_depth = view.query_one("#select-diff-depth", Select)
                chk_same = view.query_one("#check-show-same", Checkbox)
                hint = view.query_one("#lbl-diff-depth-hint")
                output = view.query_one("#diff-output-area", RichLog)

                for widget in (sel_a, sel_b, sel_depth, chk_same):
                    assert 0 <= widget.region.x
                    assert widget.region.right <= size[0]

                assert controls.region.height <= 12
                assert output.region.y + 4 < app.screen.size.height
                assert output.region.height >= 4

                # Verify depth hint reflects selection and stays single-line.
                assert str(hint.render()).startswith("Standard:")
                assert hint.region.height == 1

                sel_depth.value = "basic"
                await pilot.pause()
                assert str(hint.render()).startswith("Basic:")
                assert hint.region.height == 1

                sel_depth.value = "deep"
                await pilot.pause()
                assert str(hint.render()).startswith("Deep:")
                assert hint.region.height == 1

                sel_depth.value = _SELECT_EMPTY_VALUE
                await pilot.pause()
                assert str(hint.render()).startswith("Standard:")
                assert hint.region.height == 1

        asyncio.run(_drive())


class TestModalShortcutsAndDestructiveSafety:
    """Behavioral checks for Escape/Enter modal shortcuts, typed bulk prune, and archive+delete."""

    def test_delete_modal_escape_cancels_and_enter_requires_yes(self, tmp_path, monkeypatch):
        runs = tmp_path / "runs"
        run_dir = _write_run(runs, "modd0001")

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-actions")
            panel = app.query_one("#actions-view", ActionsPanel)
            panel.display_run(RunInfo(run_dir))
            await pilot.pause()

            # 1. Enter on non-"yes" values keeps modal open; Escape cancels and preserves run.
            panel.query_one("#btn-delete-selected", Button).press()
            modal = await _wait_for_modal(app, pilot, ConfirmDeleteModal, "#input-confirm-yes")
            inp = modal.query_one("#input-confirm-yes", Input)
            inp.focus()
            await pilot.pause()

            for bad_val in ("", "no", "yess"):
                inp.value = bad_val
                await pilot.pause()
                await pilot.press("enter")
                await pilot.pause()
                assert isinstance(app.screen, ConfirmDeleteModal)

            await pilot.press("escape")
            for _ in range(20):
                await pilot.pause()
                if not isinstance(app.screen, ConfirmDeleteModal):
                    break
            assert not isinstance(app.screen, ConfirmDeleteModal)
            assert run_dir.exists()

            # 2. Typing " YES " and pressing Enter confirms and deletes the run.
            notes.clear()
            panel.query_one("#btn-delete-selected", Button).press()
            modal2 = await _wait_for_modal(app, pilot, ConfirmDeleteModal, "#input-confirm-yes")
            inp2 = modal2.query_one("#input-confirm-yes", Input)
            inp2.focus()
            inp2.value = " YES "
            await pilot.pause()
            await pilot.press("enter")
            await _wait_until(
                pilot,
                lambda: not isinstance(app.screen, ConfirmDeleteModal) and not run_dir.exists(),
            )

            assert not isinstance(app.screen, ConfirmDeleteModal)
            assert not run_dir.exists()
            assert ("Successfully deleted run modd0001", "information") in notes

        _run_app(runs, _body, monkeypatch)

    def test_bulk_prune_modal_escape_enter_and_typed_yes(self, tmp_path, monkeypatch):
        from pubrun.tui.widgets.actions import ConfirmBulkPruneModal

        runs = tmp_path / "runs"
        old1 = _write_run(runs, "prnk0001", age=30 * 86400)
        recent = _write_run(runs, "keepk001", age=60)

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-actions")
            panel = app.query_one("#actions-view", ActionsPanel)
            panel.query_one("#input-clean-older", Input).value = "7d"
            await pilot.pause()

            # 1. Button starts disabled; Enter on invalid text keeps modal open; Escape cancels.
            panel.query_one("#btn-prune-execute", Button).press()
            modal = await _wait_for_modal(
                app,
                pilot,
                ConfirmBulkPruneModal,
                ("#input-confirm-bulk-yes", "#btn-confirm-bulk-prune"),
            )
            btn = modal.query_one("#btn-confirm-bulk-prune", Button)
            inp = modal.query_one("#input-confirm-bulk-yes", Input)
            assert btn.disabled is True

            inp.focus()
            await pilot.pause()
            for bad_val in ("", "no", "y"):
                inp.value = bad_val
                await pilot.pause()
                assert btn.disabled is True
                await pilot.press("enter")
                await pilot.pause()
                assert isinstance(app.screen, ConfirmBulkPruneModal)

            await pilot.press("escape")
            for _ in range(20):
                await pilot.pause()
                if not isinstance(app.screen, ConfirmBulkPruneModal):
                    break
            assert not isinstance(app.screen, ConfirmBulkPruneModal)
            assert old1.exists() and recent.exists()

            # 2. Typing " YES " enables button and Enter submits confirmation.
            panel.query_one("#btn-prune-execute", Button).press()
            modal2 = await _wait_for_modal(
                app,
                pilot,
                ConfirmBulkPruneModal,
                ("#input-confirm-bulk-yes", "#btn-confirm-bulk-prune"),
            )
            btn2 = modal2.query_one("#btn-confirm-bulk-prune", Button)
            inp2 = modal2.query_one("#input-confirm-bulk-yes", Input)
            inp2.focus()
            inp2.value = " YES "
            await pilot.pause()
            assert btn2.disabled is False
            await pilot.press("enter")
            await _wait_until(
                pilot,
                lambda: not isinstance(app.screen, ConfirmBulkPruneModal) and not old1.exists(),
            )

            assert not isinstance(app.screen, ConfirmBulkPruneModal)
            assert not old1.exists()
            assert recent.exists()

        _run_app(runs, _body, monkeypatch)

    def test_archive_delete_raw_cancel_escape_preserves_and_confirm_deletes_bound_run(
        self, tmp_path, monkeypatch
    ):
        runs = tmp_path / "runs"
        run1 = _write_run(runs, "arcd0001", age=20, logs={"console.log": "run1\n"})
        run2 = _write_run(runs, "arcd0002", age=10, logs={"console.log": "run2\n"})

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-actions")
            panel = app.query_one("#actions-view", ActionsPanel)

            # Verify honest unredacted archive backup label with no Rich markup brackets.
            archive_lbl = str(panel.query_one("#lbl-archive-dest").render())
            assert "<output_dir>/archive/<run_id>.zip" in archive_lbl
            assert "unredacted" in archive_lbl
            assert "'pubrun bundle'" in archive_lbl
            assert "[" not in archive_lbl

            panel.display_run(RunInfo(run1))
            panel.query_one("#check-delete-raw", Checkbox).value = True
            await pilot.pause()
            posts = _capture_posts(app, monkeypatch)

            # 1. Escape on archive+delete confirmation keeps both ZIP and raw dir intact.
            notes.clear()
            posts.clear()
            panel.query_one("#btn-archive-run", Button).press()
            modal = await _wait_for_modal(app, pilot, ConfirmDeleteModal, "#input-confirm-yes")
            assert (runs / "archive" / "arcd0001.zip").exists()
            assert run1.exists()
            await pilot.press("escape")
            for _ in range(20):
                await pilot.pause()
                if not isinstance(app.screen, ConfirmDeleteModal):
                    break
            assert not isinstance(app.screen, ConfirmDeleteModal)
            assert run1.exists()
            assert "RefreshSidebar" not in posts

            # 2. Cancel button also keeps both ZIP and raw dir intact.
            posts.clear()
            panel.query_one("#btn-archive-run", Button).press()
            modal2 = await _wait_for_modal(app, pilot, ConfirmDeleteModal, "#btn-cancel-del")
            modal2.query_one("#btn-cancel-del", Button).press()
            await pilot.pause()
            assert not isinstance(app.screen, ConfirmDeleteModal)
            assert (runs / "archive" / "arcd0001-2.zip").exists()
            assert run1.exists()
            assert "RefreshSidebar" not in posts

            # 3. Switching selection while modal is open still deletes ONLY the bound archived run1.
            notes.clear()
            posts.clear()
            panel.query_one("#btn-archive-run", Button).press()
            modal3 = await _wait_for_modal(app, pilot, ConfirmDeleteModal, "#input-confirm-yes")
            panel.display_run(RunInfo(run2))
            await pilot.pause()

            inp3 = modal3.query_one("#input-confirm-yes", Input)
            inp3.focus()
            inp3.value = "yes"
            await pilot.pause()
            await pilot.press("enter")
            await _wait_until(
                pilot,
                lambda: not isinstance(app.screen, ConfirmDeleteModal) and not run1.exists(),
            )

            assert not run1.exists()
            assert run2.exists()
            assert panel.run_info is not None and panel.run_info.run_dir == run2
            assert ("Deleted original uncompressed directory.", "information") in notes
            assert "RefreshSidebar" in posts

        _run_app(runs, _body, monkeypatch)


# --------------------------------------------------------------------------- #
# IPD 48cuf-zix64: TUI empty states, search shortcuts, crash/diff parity,
#             config env provenance, markup-safe resources, deferred paint
# --------------------------------------------------------------------------- #


class TestTuiUsabilityAndParityYcln5u:
    """Behavioral regression tests for IPD 48cuf-zix64 (UX-05 through UX-09)."""

    def test_sidebar_empty_disk_vs_zero_match_search_escape_and_enter_navigation(
        self, tmp_path, monkeypatch
    ):
        # 1. Empty disk keeps "No runs found".
        empty_runs = tmp_path / "empty_runs"

        async def _empty_body(app, pilot, notes):
            await pilot.pause()
            assert _tree_labels(app) == ["No runs found"]
            tree = app.query_one("#runs-tree", Tree)
            assert tree.root.children[0].data is None

        _run_app(empty_runs, _empty_body, monkeypatch)

        # 2. Populated disk distinguishes zero-match search, supports Escape/Enter, and escapes brackets.
        runs = tmp_path / "runs"
        _write_run(runs, "aaaa1111", script="train.py", age=10)
        _write_run(runs, "bbbb2222", script="eval.py", age=20)

        async def _body(app, pilot, notes):
            await pilot.pause()
            search = app.query_one("#runs-search", Input)
            tree = app.query_one("#runs-tree", Tree)

            # Focus search via '/' shortcut
            await pilot.press("/")
            await pilot.pause()
            assert app.focused is search

            # Zero-match query with markup-like brackets renders literally without MarkupError
            search.value = "[/][red]"
            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
            assert _tree_labels(app) == ["No runs match '[/][red]' (Esc to clear)"]
            assert tree.root.children[0].data is None

            # Pressing Enter on zero matches focuses tree without crashing or selecting placeholder
            await pilot.press("enter")
            await pilot.pause()
            assert app.focused is tree

            # Refocus search, press Escape with non-empty query -> clears query and restores all runs
            search.focus()
            await pilot.pause()
            await pilot.press("escape")
            await pilot.pause()
            assert search.value == ""
            assert app.focused is search
            assert len(_tree_labels(app)) == 2

            # Pressing Escape again when query is empty returns focus to #runs-tree
            await pilot.press("escape")
            await pilot.pause()
            assert app.focused is tree

            # Single-key workspace shortcut works again once focus left #runs-search
            await pilot.press("4")
            await pilot.pause()
            assert app.query_one("#workspace-tabs", TabbedContent).active == "tab-diff"
            await pilot.press("1")
            await pilot.pause()
            assert app.query_one("#workspace-tabs", TabbedContent).active == "tab-details"

            # Typing a query and immediately pressing Enter (before debounce expires)
            # flushes the filter, focuses #runs-tree, and loads the matched run via Tree.NodeSelected.
            search.focus()
            await pilot.pause()
            search.value = "eval"
            await pilot.press("enter")
            await pilot.pause()
            await pilot.pause()
            assert app.focused is tree
            assert _tree_labels(app) == ["eval.py [bbbb2222] • COMPLETED"]
            assert app.selected_run_info is not None
            assert app.selected_run_info.run_id == "bbbb2222"
            assert "bbbb2222" in _general_text(app)

        _run_app(runs, _body, monkeypatch)

    def test_details_package_search_escape_and_empty_states(self, tmp_path, monkeypatch):
        from textual.widgets import DataTable

        runs = tmp_path / "runs"
        _write_run(
            runs,
            "pkgnav01",
            age=10,
            extra={
                "packages": {
                    "records": [
                        {"name": "numpy", "version": "1.26.4", "editable": False},
                        {"name": "scipy", "version": "1.13.0", "editable": False},
                    ],
                    "capture_state": {"status": "complete"},
                },
                "subprocesses": [],
            },
        )

        async def _body(app, pilot, notes):
            await pilot.pause()
            details = app.query_one("#details-view", RunDetailsView)
            details.query_one("#details-tabs", TabbedContent).active = "pane-packages"
            await pilot.pause()

            pkg_search = details.query_one("#pkg-search", Input)
            pkg_table = details.query_one("#packages-table", DataTable)
            pkg_empty = details.query_one("#pkg-empty-state")
            sub_table = details.query_one("#subprocesses-table", DataTable)
            sub_empty = details.query_one("#sub-empty-state")

            assert pkg_table.row_count == 2
            assert pkg_empty.display is False
            assert sub_table.row_count == 0
            assert sub_empty.display is True

            # Zero-match query with brackets shows markup-safe banner and 0 rows
            pkg_search.focus()
            pkg_search.value = "zzz[/]"
            await pilot.pause()
            assert pkg_table.row_count == 0
            assert pkg_empty.display is True
            assert str(pkg_empty.render()) == "No packages match 'zzz[/]'."

            # First Escape clears non-empty query and restores package rows
            await pilot.press("escape")
            await pilot.pause()
            assert pkg_search.value == ""
            assert pkg_table.row_count == 2
            assert pkg_empty.display is False
            assert app.focused is pkg_search

            # Second Escape when empty moves focus to #packages-table
            await pilot.press("escape")
            await pilot.pause()
            assert app.focused is pkg_table

        _run_app(runs, _body, monkeypatch)

    def test_details_crash_diagnosis_rendered_escaped_and_omitted_when_not_failed(
        self, tmp_path, monkeypatch
    ):
        import os
        from pubrun import status as status_mod

        runs = tmp_path / "runs"
        failed_dir = _write_run(
            runs,
            "fail0001",
            script="train.py",
            age=10,
            extra={"status": {"outcome": "failed", "exit_code": 1}},
            logs={
                "stderr.log": (
                    "Traceback (most recent call last):\n"
                    "RuntimeError: CUDA out of memory. Tried to allocate 2.00 GiB [/][red]\n"
                )
            },
        )
        completed_dir = _write_run(
            runs,
            "done0002",
            script="train.py",
            age=20,
            extra={"status": {"outcome": "completed", "exit_code": 0}},
        )
        interrupted_dir = _write_run(
            runs,
            "intr0003",
            script="train.py",
            age=30,
            extra={"status": {"outcome": "interrupted", "exit_code": 130, "signal": "SIGINT"}},
        )
        crashed_dir = runs / "pubrun-crsh0005"
        crashed_dir.mkdir(parents=True)
        (crashed_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "pid": 999999,
                    "run_id": "crsh0005",
                    "script": "dead.py",
                    "hostname": "",
                    "started_at_utc": time.time() - 5,
                }
            ),
            encoding="utf-8",
        )
        running_dir = runs / "pubrun-live0004"
        running_dir.mkdir(parents=True)
        (running_dir / ".pubrun.lock").write_text(
            json.dumps(
                {
                    "pid": os.getpid(),
                    "run_id": "live0004",
                    "script": "live.py",
                    "hostname": "",
                    "started_at_utc": time.time(),
                }
            ),
            encoding="utf-8",
        )
        monkeypatch.setattr(
            status_mod,
            "is_same_process",
            lambda pid, *a, **kw: pid == os.getpid(),
        )

        async def _body(app, pilot, notes):
            await pilot.pause()
            details = app.query_one("#details-view", RunDetailsView)

            # Failed run with CUDA OOM + bracketed stderr renders escaped CRASH DIAGNOSIS
            details.display_run(RunInfo(failed_dir))
            await pilot.pause()
            failed_text = _general_text(app)
            assert "=== CRASH DIAGNOSIS ===" in failed_text
            assert "[CRASH ]" in failed_text
            assert "GPU" in failed_text or "CUDA" in failed_text
            assert "pubrun inspect fail0001 -v" in failed_text
            svg = app.export_screenshot()
            assert isinstance(svg, str) and len(svg) > 0

            # Interrupted run also surfaces crash diagnosis
            details.display_run(RunInfo(interrupted_dir))
            await pilot.pause()
            intr_text = _general_text(app)
            assert "=== CRASH DIAGNOSIS ===" in intr_text
            assert "[CRASH ]" in intr_text

            # Crashed lock-only run also surfaces crash diagnosis
            crashed_info = RunInfo(crashed_dir)
            assert crashed_info.status == "crashed"
            details.display_run(crashed_info)
            await pilot.pause()
            assert "=== CRASH DIAGNOSIS ===" in _general_text(app)

            # Completed run omits CRASH DIAGNOSIS
            details.display_run(RunInfo(completed_dir))
            await pilot.pause()
            assert "=== CRASH DIAGNOSIS ===" not in _general_text(app)

            # Running run omits CRASH DIAGNOSIS
            running_info = RunInfo(running_dir)
            assert running_info.status == "running"
            details.display_run(running_info)
            await pilot.pause()
            assert "=== CRASH DIAGNOSIS ===" not in _general_text(app)

        _run_app(runs, _body, monkeypatch)

    def test_diff_regression_deltas_wrap_toggle_and_clear_prevents_resurrection(
        self, tmp_path, monkeypatch
    ):
        runs = tmp_path / "runs"
        base_extra = {
            "data_files": {
                "inputs": [
                    {
                        "path": "/data/train.csv",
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
        changed_extra = {
            "data_files": {
                "inputs": [
                    {
                        "path": "/data/train.csv",
                        "role": "input",
                        "entry_type": "file",
                        "size_bytes": 250,
                        "digest": {"algorithm": "sha256", "value": "2" * 64},
                    }
                ],
                "outputs": [],
                "mixed": [],
            },
            "resources": {"peak_rss_bytes": 80 * 1024 * 1024},
        }
        events_a = (
            json.dumps({"type": "phase_start", "name": "train", "timestamp_utc": 100.0, "payload": {}})
            + "\n"
            + json.dumps(
                {
                    "type": "phase_end",
                    "name": "train",
                    "timestamp_utc": 101.0,
                    "payload": {"duration_seconds": 1.0},
                }
            )
            + "\n"
        )
        events_b = (
            json.dumps({"type": "phase_start", "name": "train", "timestamp_utc": 200.0, "payload": {}})
            + "\n"
            + json.dumps(
                {
                    "type": "phase_end",
                    "name": "train",
                    "timestamp_utc": 204.5,
                    "payload": {"duration_seconds": 4.5},
                }
            )
            + "\n"
        )
        run_a = _write_run(
            runs,
            "regd0001",
            age=20,
            extra=base_extra,
            logs={"events.jsonl": events_a},
        )
        run_b = _write_run(
            runs,
            "regd0002",
            age=10,
            extra=changed_extra,
            logs={"events.jsonl": events_b},
        )

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-diff")
            view = app.query_one("#diff-view", DiffView)
            output = view.query_one("#diff-output-area", RichLog)
            wrap_btn = view.query_one("#btn-toggle-diff-wrap", Button)

            # Initial wrap state matches RichLog.wrap = False
            assert output.wrap is False
            assert str(wrap_btn.label) == "Wrap: OFF"

            view.query_one("#select-diff-a", Select).value = str(run_a)
            view.query_one("#select-diff-b", Select).value = str(run_b)
            await pilot.pause()

            view.run_difference()
            await _wait_until(pilot, lambda: "PHASE TIMING DELTAS:" in "\n".join(_log_lines(output)))

            text = "\n".join(_log_lines(output))
            assert "PHASE TIMING DELTAS:" in text
            assert "DATA FILES DELTAS:" in text
            assert "CONTENTION & RESOURCE DELTAS:" in text
            assert "No differences detected between the selected runs." not in text

            # Delta-only render_diff_report(..., extensions=...) suppresses empty-diff summary
            view.render_diff_report(
                {"added": {}, "removed": {}, "modified": {}, "same": {}},
                extensions={
                    "phase_timing": {
                        "has_changes": True,
                        "phases": [
                            {
                                "name": "eval",
                                "status": "added",
                                "new_seconds": 2.5,
                            }
                        ],
                    }
                },
            )
            await pilot.pause()
            delta_only_text = "\n".join(_log_lines(output))
            assert "PHASE TIMING DELTAS:" in delta_only_text
            assert "No differences detected between the selected runs." not in delta_only_text

            # Toggle wrap ON re-renders the cached report
            wrap_btn.press()
            await pilot.pause()
            assert output.wrap is True
            assert str(wrap_btn.label) == "Wrap: ON"
            assert "PHASE TIMING DELTAS:" in "\n".join(_log_lines(output))

            # Toggle wrap back OFF preserves cached report
            wrap_btn.press()
            await pilot.pause()
            assert output.wrap is False
            assert str(wrap_btn.label) == "Wrap: OFF"
            assert "PHASE TIMING DELTAS:" in "\n".join(_log_lines(output))

            # Clear View drops both output and cache so subsequent wrap toggle does not resurrect output
            view.query_one("#btn-clear-diff", Button).press()
            await pilot.pause()
            assert _log_lines(output) == []

            wrap_btn.press()
            await pilot.pause()
            assert output.wrap is True
            assert str(wrap_btn.label) == "Wrap: ON"
            assert _log_lines(output) == []

        _run_app(runs, _body, monkeypatch)

    def test_config_panel_env_override_banner_and_save_preservation(
        self, tmp_path, monkeypatch
    ):
        monkeypatch.chdir(tmp_path)
        runs = tmp_path / "runs"

        # 1. No env overrides -> #cfg-env-notice is hidden.
        async def _no_env_body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-config")
            panel = app.query_one("#config-view", ConfigPanel)
            assert panel.query_one("#cfg-env-notice").display is False

        _run_app(runs, _no_env_body, monkeypatch)

        # 2. Active PUBRUN_OUTPUT_DIR (with brackets) + PUBRUN_IMPORT_MODE -> banner shown,
        #    saving without modifying those fields does not bake them into .pubrun.toml.
        env_dir = tmp_path / "env[runs]"
        monkeypatch.setenv("PUBRUN_OUTPUT_DIR", str(env_dir))
        monkeypatch.setenv("PUBRUN_IMPORT_MODE", "noauto")

        async def _with_env_body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-config")
            panel = app.query_one("#config-view", ConfigPanel)
            notice = panel.query_one("#cfg-env-notice")
            assert notice.display is True
            notice_text = str(notice.render())
            assert "PUBRUN_OUTPUT_DIR" in notice_text
            assert "PUBRUN_IMPORT_MODE" in notice_text
            assert "env[runs]" in notice_text
            svg = app.export_screenshot()
            assert isinstance(svg, str) and len(svg) > 0

            # Toggle an unrelated field and save: env-overridden keys stay omitted from .pubrun.toml
            panel.query_one("#cfg-events-enabled", Checkbox).value = False
            await pilot.pause()
            panel.save_settings()
            await pilot.pause()

            saved = tomllib.loads((tmp_path / ".pubrun.toml").read_text(encoding="utf-8"))
            assert saved["events"]["enabled"] is False
            assert "output_dir" not in saved.get("core", {})
            assert "mode" not in saved.get("imports", {})

            # Explicitly editing #cfg-output-dir DOES persist the user's explicit choice
            panel.query_one("#cfg-output-dir", Input).value = "./explicit_runs"
            await pilot.pause()
            panel.save_settings()
            await pilot.pause()

            saved_explicit = tomllib.loads((tmp_path / ".pubrun.toml").read_text(encoding="utf-8"))
            assert saved_explicit["core"]["output_dir"] == "./explicit_runs"
            assert "mode" not in saved_explicit.get("imports", {})

            # Re-saving without editing preserves the existing local output_dir
            panel.query_one("#cfg-events-enabled", Checkbox).value = True
            await pilot.pause()
            panel.save_settings()
            await pilot.pause()

            saved_preserved = tomllib.loads((tmp_path / ".pubrun.toml").read_text(encoding="utf-8"))
            assert saved_preserved["core"]["output_dir"] == "./explicit_runs"
            assert saved_preserved["events"]["enabled"] is True

        _run_app(runs, _with_env_body, monkeypatch)

    def test_resources_view_markup_safe_display_and_clear(self, tmp_path, monkeypatch):
        from pubrun.report import diagnostics as diag_mod

        runs = tmp_path / "runs"
        run_dir = _write_run(
            runs,
            "resm0001",
            age=10,
            logs={
                "events.jsonl": json.dumps(
                    {
                        "type": "resource_sample",
                        "timestamp_utc": 1000.0,
                        "payload": {"rss_bytes": 1024 * 1024, "cpu_percent": 12.5},
                    }
                )
                + "\n"
            },
        )
        monkeypatch.setattr(
            diag_mod,
            "format_resource_digest",
            lambda _series: "Peak [bold red]RSS[/]: 128 MiB [unclosed",
        )

        async def _body(app, pilot, notes):
            await _show_tab(app, pilot, "tab-resources")
            view = app.query_one("#resources-view", RunResourcesView)
            view.display_run(RunInfo(run_dir))
            await pilot.pause()

            rendered = str(view.query_one("#resources-body").render())
            assert "Peak [bold red]RSS[/]: 128 MiB [unclosed" in rendered
            svg = app.export_screenshot()
            assert isinstance(svg, str) and len(svg) > 0

            view.clear()
            await pilot.pause()
            assert (
                str(view.query_one("#resources-body").render())
                == "Select a run to view its CPU and memory usage."
            )

        _run_app(runs, _body, monkeypatch)

    def test_diff_and_prune_defer_compute_after_loading_paint_and_drop_stale(
        self, tmp_path, monkeypatch
    ):
        from pubrun.tui.widgets import diff as diff_mod

        runs = tmp_path / "runs"
        run_a = _write_run(runs, "defa0001", age=40 * 86400, extra={"custom": {"k": 1}})
        run_b = _write_run(runs, "defb0002", age=10, extra={"custom": {"k": 2}})

        compare_calls = []
        orig_compare = diff_mod.compare_manifests

        def spy_compare(*args, **kwargs):
            compare_calls.append(1)
            return orig_compare(*args, **kwargs)

        prune_calls = []
        orig_clean = actions_mod.clean_runs

        def spy_clean(*args, **kwargs):
            prune_calls.append((args, kwargs))
            return orig_clean(*args, **kwargs)

        monkeypatch.setattr(diff_mod, "compare_manifests", spy_compare)
        monkeypatch.setattr(actions_mod, "clean_runs", spy_clean)

        async def _body(app, pilot, notes):
            # 1. DiffView paints loading line synchronously before call_after_refresh runs compare.
            await _show_tab(app, pilot, "tab-diff")
            diff_view = app.query_one("#diff-view", DiffView)
            diff_log = diff_view.query_one("#diff-output-area", RichLog)
            diff_view.query_one("#select-diff-a", Select).value = str(run_a)
            diff_view.query_one("#select-diff-b", Select).value = str(run_b)
            await pilot.pause()

            compare_calls.clear()
            diff_view.run_difference()
            # Immediately after call (before event loop yields), loading line is present and compute has not run.
            assert _log_lines(diff_log) == ["Computing semantic difference..."]
            assert len(compare_calls) == 0

            await _wait_until(pilot, lambda: len(compare_calls) >= 1 and _log_lines(diff_log)[0] == "=== PUBRUN SEMANTIC DIFFERENCE ===")
            assert len(compare_calls) == 1
            assert _log_lines(diff_log)[0] == "=== PUBRUN SEMANTIC DIFFERENCE ==="

            # Two back-to-back run_difference() calls execute only the latest request (stale dropped).
            compare_calls.clear()
            diff_view.run_difference()
            diff_view.run_difference()
            assert _log_lines(diff_log) == ["Computing semantic difference..."]
            assert len(compare_calls) == 0
            await _wait_until(pilot, lambda: len(compare_calls) >= 1 and _log_lines(diff_log)[0] == "=== PUBRUN SEMANTIC DIFFERENCE ===")
            assert len(compare_calls) == 1
            assert _log_lines(diff_log)[0] == "=== PUBRUN SEMANTIC DIFFERENCE ==="

            # 2. ActionsPanel paints loading line synchronously before call_after_refresh runs clean_runs.
            await _show_tab(app, pilot, "tab-actions")
            panel = app.query_one("#actions-view", ActionsPanel)
            prune_log = panel.query_one("#cleanup-log-output", RichLog)

            prune_calls.clear()
            panel.run_bulk_prune(dry_run=True)
            assert _log_lines(prune_log) == ["Scanning runs for pruning (dry_run=True)..."]
            assert len(prune_calls) == 0

            await _wait_until(
                pilot,
                lambda: len(prune_calls) >= 1
                and any("Dry run: no files were deleted." in line for line in _log_lines(prune_log)),
            )
            assert len(prune_calls) == 1
            assert any("Dry run: no files were deleted." in line for line in _log_lines(prune_log))

            # Two back-to-back requests execute only the latest one (stale request dropped).
            prune_calls.clear()
            panel.run_bulk_prune(dry_run=True)
            panel.run_bulk_prune(dry_run=True)
            assert len(prune_calls) == 0
            await _wait_until(pilot, lambda: len(prune_calls) >= 1)
            assert len(prune_calls) == 1

        _run_app(runs, _body, monkeypatch)
