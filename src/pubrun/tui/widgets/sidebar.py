"""
Sidebar widget for run selection, search, and filtering.
"""

from __future__ import annotations
from typing import Any, List, Optional

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.events import Key
from textual.widgets import Input, Tree
from rich.text import Text

from pubrun.status import (
    RunInfo,
    STATUS_BROKEN_PIPE,
    STATUS_COMPLETED,
    STATUS_CRASHED,
    STATUS_FAILED,
    STATUS_GHOST,
    STATUS_INTERRUPTED,
    STATUS_RUNNING,
    scan_runs,
)

_SEARCH_DEBOUNCE_SECONDS = 0.15

_STATUS_COLORS = {
    STATUS_COMPLETED: "#a6e3a1",    # green
    STATUS_FAILED: "#f38ba8",       # red
    STATUS_INTERRUPTED: "#f9e2af",  # yellow/orange
    STATUS_BROKEN_PIPE: "#f9e2af",  # yellow/orange
    STATUS_RUNNING: "#89b4fa",      # blue
    STATUS_CRASHED: "#f38ba8",      # red
    STATUS_GHOST: "#a6adc8",        # gray
}


class RunsSidebar(Vertical):
    """Sidebar containing run search filtering and a tree view of detected runs."""

    def __init__(self, output_dir: Optional[str] = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.output_dir = output_dir
        self.all_runs: List[RunInfo] = []
        self._search_timer: Optional[Any] = None

    def _cancel_search_timer(self) -> None:
        """Cancel any pending debounced search timer."""
        timer = self._search_timer
        self._search_timer = None
        if timer is not None:
            try:
                timer.stop()
            except Exception:
                pass

    def compose(self) -> ComposeResult:
        yield Input(placeholder="Search script/ID/args/status...", id="runs-search")
        yield Tree("Runs", id="runs-tree")

    def on_mount(self) -> None:
        tree = self.query_one("#runs-tree", Tree)
        tree.show_root = False
        self.load_runs()

    def load_runs(self, filter_text: Optional[str] = None) -> None:
        """Scan the runs folder on disk and render the tree view."""
        self._cancel_search_timer()
        tree = self.query_one("#runs-tree", Tree)
        tree.clear()

        if filter_text is None:
            try:
                filter_text = self.query_one("#runs-search", Input).value.strip()
            except Exception:
                filter_text = ""

        try:
            self.all_runs = scan_runs(self.output_dir, keep_manifest=False)
        except Exception as e:
            self.all_runs = []
            tree.root.add_leaf(Text(f"Scan failed: {e}", style="red italic"))
            return

        self._render_tree(filter_text)

    def _render_tree(self, filter_text: str = "") -> None:
        """Filter ``self.all_runs`` purely in memory and repopulate the tree."""
        tree = self.query_one("#runs-tree", Tree)
        tree.clear()

        def _as_text(val: Any) -> str:
            if isinstance(val, str):
                return val
            return "" if val is None else str(val)

        needle = filter_text.strip().lower()
        if needle:
            filtered_runs = [
                r for r in self.all_runs
                if needle in _as_text(r.run_id).lower()
                or needle in _as_text(r.script).lower()
                or needle in _as_text(r.args).lower()
                or needle in _as_text(r.status).lower()
            ]
        else:
            filtered_runs = self.all_runs

        if not filtered_runs:
            if not self.all_runs:
                tree.root.add_leaf(Text("No runs found", style="dim italic"))
            else:
                query = filter_text.strip()
                tree.root.add_leaf(
                    Text(f"No runs match '{query}' (Esc to clear)", style="dim italic")
                )
            return

        for r in filtered_runs:
            run_id = (_as_text(r.run_id) or "unknown")[:8]
            script_name = _as_text(r.script) or "unknown"
            status = _as_text(r.status) or "crashed"

            label = Text(script_name, style="bold")
            label.append(f" [{run_id}]", style="dim")

            color = _STATUS_COLORS.get(status, "#f38ba8")
            label.append(f" • {status.upper()}", style=color)

            tree.root.add_leaf(label, data={"type": "run", "id": r.run_id, "run_info": r})

        tree.root.expand()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "runs-search":
            self._cancel_search_timer()
            self._search_timer = self.set_timer(
                _SEARCH_DEBOUNCE_SECONDS,
                self._on_search_debounce_timer,
            )

    def on_key(self, event: Key) -> None:
        """Clear a non-empty #runs-search query on Escape, or return focus to #runs-tree."""
        if event.key != "escape":
            return
        try:
            search = self.query_one("#runs-search", Input)
        except Exception:
            return
        if self.app.focused is not search:
            return
        event.stop()
        event.prevent_default()
        if search.value:
            self._cancel_search_timer()
            with search.prevent(Input.Changed):
                search.value = ""
            self._render_tree("")
        else:
            self.query_one("#runs-tree", Tree).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Focus #runs-tree and select the first matching run when Enter is pressed."""
        if event.input.id != "runs-search":
            return
        self._cancel_search_timer()
        self._render_tree(event.value.strip())
        tree = self.query_one("#runs-tree", Tree)
        tree.focus()
        first_node = next(
            (
                node
                for node in tree.root.children
                if isinstance(node.data, dict) and node.data.get("type") == "run"
            ),
            None,
        )
        if first_node is not None:
            # Run select_node from tree's own message pump so Tree.NodeSelected has
            # sender=tree (not parent RunsSidebar) and bubbles to PubrunTUIApp.
            tree.call_later(tree.select_node, first_node)

    def _on_search_debounce_timer(self) -> None:
        self._search_timer = None
        if not self.is_mounted:
            return
        try:
            current_filter = self.query_one("#runs-search", Input).value.strip()
        except Exception:
            current_filter = ""
        self._render_tree(current_filter)
