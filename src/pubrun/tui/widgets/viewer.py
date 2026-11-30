"""
Log viewer widget for interactive console logs and event stream navigation.
"""

from __future__ import annotations
import os
from pathlib import Path
from typing import Any, List, Optional, Tuple

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, RichLog, Select
from rich.text import Text

from pubrun.status import _format_bytes
from pubrun.tui.widgets.config import _SELECT_EMPTY_VALUE, _is_select_empty

MAX_LOG_BYTES = 2 * 1024 * 1024  # 2 MiB tail window
MAX_LOG_LINES = 5000

_LOG_PRIORITY = {
    "stdout.log": 0,
    "stderr.log": 1,
    "console.log": 2,
}


def _log_sort_key(path: Path) -> Tuple[int, str, str]:
    """Deterministic sort key: stdout.log, stderr.log, legacy console.log, then alphabetical."""
    return (_LOG_PRIORITY.get(path.name, 3), path.name.lower(), path.name)


def _scan_log_files(run_dir: Path) -> List[Path]:
    """Scan ``run_dir`` for regular log files (.log, .jsonl, .txt), rejecting symlinks/escapes."""
    found: List[Path] = []
    if not run_dir.exists():
        return found
    try:
        resolved_run_dir = run_dir.resolve()
        for entry in run_dir.iterdir():
            if entry.is_symlink() or not entry.is_file():
                continue
            if entry.suffix not in (".log", ".jsonl", ".txt"):
                continue
            try:
                entry.resolve().relative_to(resolved_run_dir)
            except (OSError, ValueError):
                continue
            found.append(entry)
    except OSError:
        pass
    found.sort(key=_log_sort_key)
    return found


def _read_bounded_tail(
    path: Path,
    max_bytes: int = MAX_LOG_BYTES,
    max_lines: int = MAX_LOG_LINES,
) -> Tuple[str, bool, int]:
    """Read at most the final ``max_lines`` lines within ``max_bytes`` of EOF.

    Uses binary ``seek()`` so multi-hundred-MB logs never allocate full-file RAM.
    Returns ``(text, was_truncated, file_size_bytes)``.
    """
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        file_size = f.tell()
        byte_truncated = file_size > max_bytes
        if byte_truncated:
            f.seek(file_size - max_bytes)
            raw = f.read(max_bytes)
            if b"\n" in raw:
                raw = raw.split(b"\n", 1)[1]
        else:
            f.seek(0)
            raw = f.read()

    decoded = raw.decode("utf-8", errors="replace")
    lines = decoded.splitlines()
    line_truncated = len(lines) > max_lines
    if line_truncated:
        lines = lines[-max_lines:]
    return ("\n".join(lines), byte_truncated or line_truncated, file_size)


_NO_RUN_HINT = "Select a run from the sidebar to view its console and event logs."


class LogViewer(Vertical):
    """Component to select, load, and display log files associated with a run."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.run_dir: Optional[Path] = None
        self.log_files: List[Path] = []

    def compose(self) -> ComposeResult:
        with Horizontal(id="viewer-controls"):
            yield Select([], id="select-log-file", prompt="No logs available")
            yield Button("Wrap: OFF", id="btn-toggle-wrap", variant="primary")
            yield Button("Refresh", id="btn-refresh-log", variant="success")
        yield RichLog(id="log-content-area", classes="log-area")

    def on_mount(self) -> None:
        if self.run_dir is None:
            self.query_one("#log-content-area", RichLog).write(_NO_RUN_HINT)

    def clear(self) -> None:
        """Reset the log viewer to its empty no-run state."""
        self.run_dir = None
        self.log_files = []

        select_widget = self.query_one("#select-log-file", Select)
        log_content = self.query_one("#log-content-area", RichLog)
        log_content.clear()
        log_content.write(_NO_RUN_HINT)
        with select_widget.prevent(Select.Changed):
            select_widget.set_options([])
            select_widget.value = _SELECT_EMPTY_VALUE

    def display_run_logs(self, run_dir: Optional[Path]) -> None:
        """Scan the run directory for log files and populate the selection dropdown."""
        if run_dir is None:
            self.clear()
            return

        self.run_dir = run_dir
        self.log_files = []

        select_widget = self.query_one("#select-log-file", Select)
        log_content = self.query_one("#log-content-area", RichLog)
        log_content.clear()

        if not run_dir.exists():
            with select_widget.prevent(Select.Changed):
                select_widget.set_options([])
                select_widget.value = _SELECT_EMPTY_VALUE
            return

        self.log_files = _scan_log_files(run_dir)

        if not self.log_files:
            with select_widget.prevent(Select.Changed):
                select_widget.set_options([])
                select_widget.value = _SELECT_EMPTY_VALUE
            log_content.write("No log files found in this run directory.")
            log_content.write(
                'Tip: Enable console capture via [console].capture_mode = "standard" '
                "in .pubrun.toml or `import pubrun.full`."
            )
            return

        options = [(Text(f.name), str(f)) for f in self.log_files]
        default_val = str(self.log_files[0])

        with select_widget.prevent(Select.Changed):
            select_widget.set_options(options)
            select_widget.value = default_val

        self.load_log_file(default_val)

    def load_log_file(self, file_path_str: str) -> None:
        """Load a bounded tail of the selected log file into the RichLog display."""
        log_content = self.query_one("#log-content-area", RichLog)
        log_content.clear()

        try:
            p = Path(file_path_str)
            if p.is_symlink():
                log_content.write("Refusing to read symlinked log file.")
                return
            if self.run_dir is not None:
                try:
                    p.resolve().relative_to(self.run_dir.resolve())
                except (OSError, ValueError):
                    log_content.write("Refusing to read log file outside the run directory.")
                    return
            if p.exists():
                content, truncated, file_size = _read_bounded_tail(p)
                if truncated:
                    log_content.write(
                        f"[Truncated: showing last {MAX_LOG_LINES:,} lines within final "
                        f"2 MiB of {_format_bytes(file_size)} file]"
                    )
                log_content.write(content)
            else:
                log_content.write("Selected log file does not exist.")
        except Exception as e:
            log_content.write(f"Failed to load log file: {e}")

    def on_select_changed(self, event: Select.Changed) -> None:
        if event.select.id == "select-log-file" and not _is_select_empty(event.value) and event.value:
            self.load_log_file(str(event.value))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-toggle-wrap":
            log_content = self.query_one("#log-content-area", RichLog)
            log_content.wrap = not log_content.wrap
            btn = self.query_one("#btn-toggle-wrap", Button)
            btn.label = "Wrap: ON" if log_content.wrap else "Wrap: OFF"
            select_widget = self.query_one("#select-log-file", Select)
            if not _is_select_empty(select_widget.value) and select_widget.value:
                self.load_log_file(str(select_widget.value))
        elif event.button.id == "btn-refresh-log":
            if self.run_dir is None:
                return
            select_widget = self.query_one("#select-log-file", Select)
            log_content = self.query_one("#log-content-area", RichLog)
            had_logs = bool(self.log_files)
            prev_val = select_widget.value
            prev_empty = _is_select_empty(prev_val)

            self.log_files = _scan_log_files(self.run_dir)

            if not self.log_files:
                with select_widget.prevent(Select.Changed):
                    select_widget.set_options([])
                    select_widget.value = _SELECT_EMPTY_VALUE
                log_content.clear()
                log_content.write("No log files found in this run directory.")
                log_content.write(
                    'Tip: Enable console capture via [console].capture_mode = "standard" '
                    "in .pubrun.toml or `import pubrun.full`."
                )
                return

            options = [(Text(f.name), str(f)) for f in self.log_files]
            available_vals = {opt[1] for opt in options}
            prev_str = None if prev_empty else str(prev_val)

            if prev_str is not None and prev_str in available_vals:
                target_val: Any = prev_str
                should_load = True
            elif prev_empty and had_logs:
                target_val = _SELECT_EMPTY_VALUE
                should_load = False
            else:
                target_val = str(self.log_files[0])
                should_load = True

            with select_widget.prevent(Select.Changed):
                select_widget.set_options(options)
                select_widget.value = target_val

            if should_load:
                self.load_log_file(str(target_val))
