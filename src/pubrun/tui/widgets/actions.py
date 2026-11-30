"""
Actions and Citations panel for managing runs (deleting, archiving, and methods citations).
"""

from __future__ import annotations
import contextlib
import io
import os
import re
import shlex
import shutil
import subprocess
import sys
import uuid
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    from textual.app import ComposeResult
    from textual.binding import Binding
    from textual.containers import Horizontal, ScrollableContainer, Vertical
    from textual.message import Message
    from textual.screen import ModalScreen
    from textual.widgets import Button, Checkbox, Input, Label, RichLog, Static
    from rich.text import Text
except ImportError:
    ComposeResult = Any  # type: ignore[assignment,misc]
    Horizontal = object  # type: ignore[assignment,misc]
    ScrollableContainer = object  # type: ignore[assignment,misc]
    Vertical = object  # type: ignore[assignment,misc]
    Message = object  # type: ignore[assignment,misc]
    Button = object  # type: ignore[assignment,misc]
    Checkbox = object  # type: ignore[assignment,misc]
    Input = object  # type: ignore[assignment,misc]
    Label = object  # type: ignore[assignment,misc]
    RichLog = object  # type: ignore[assignment,misc]
    Static = object  # type: ignore[assignment,misc]

    class _FallbackBinding:
        """Minimal Binding stub when optional ``textual`` is absent."""

        def __init__(self, *_args: Any, **_kwargs: Any) -> None:
            pass

    Binding = _FallbackBinding  # type: ignore[assignment,misc]

    class _FallbackModalScreen:
        """Minimal subscriptable ModalScreen stub when optional ``textual`` is absent."""

        @classmethod
        def __class_getitem__(cls, _item: Any) -> type:
            return cls

    ModalScreen = _FallbackModalScreen  # type: ignore[assignment,misc]

    class _FallbackText(str):
        """Minimal fallback stub when optional ``rich`` is not installed."""

        def __new__(cls, text: str = "", *_args: Any, **_kwargs: Any) -> "_FallbackText":
            return super().__new__(cls, text)

    Text = _FallbackText  # type: ignore[assignment,misc]

from pubrun.status import (
    RunInfo,
    STATUS_RUNNING,
    VALID_STATUSES,
    _dir_size,
    _format_bytes,
    _inspect_run_lock,
    _remote_lock_reconciled,
    _resolve_output_dir,
    clean_runs,
    filter_runs,
    safe_delete_run_dir,
    scan_runs,
)
from pubrun.report.diagnostics import format_redacted_rerun_advisory
from pubrun.report.methods import generate_report
from pubrun.report.utils import hydrate_manifest


_ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*m")


def _refresh_sidebar_message(app: Any) -> Message:
    """Create a RefreshSidebar message for ``app`` without a top-level circular import."""
    refresh_cls = getattr(app, "RefreshSidebar", None)
    if isinstance(refresh_cls, type) and issubclass(refresh_cls, Message):
        return refresh_cls()
    from pubrun.tui.app import PubrunTUIApp
    return PubrunTUIApp.RefreshSidebar()


def _format_delete_reason(run_dir: Path, reason: Optional[str]) -> str:
    """Normalize ``safe_delete_run_dir`` error messages to avoid redundant prefixes."""
    detail = reason or "unknown error"
    prefix = f"Failed to remove {run_dir.name}: "
    if detail.startswith(prefix):
        detail = detail[len(prefix):]
    return detail


def _build_rerun_command(lock_data: Dict[str, Any]) -> str:
    """Reconstruct a shell-safe rerun command from a run's ``.pubrun.lock`` payload.

    On Windows (``sys.platform == "win32"``), emits PowerShell 5.1-safe two-line
    output (``cd <cwd>\\n<cmd>``) instead of ``&&``. On POSIX, preserves
    ``cd <cwd> && <cmd>``. For lock-only ``pubrun exec`` runs
    (``exec_wrapper`` truthy), omits the ``python`` prefix (matching
    ``build_exec_invocation``) and returns ``"-"`` when no command tokens are
    recorded. Avoids duplicating ``script`` when ``sys_argv`` is present or
    ``argv`` already begins with ``script``.
    """
    sys_argv = lock_data.get("sys_argv")
    if isinstance(sys_argv, list) and sys_argv:
        tokens = [str(a) for a in sys_argv]
    else:
        raw_argv = lock_data.get("argv", [])
        argv = [str(a) for a in raw_argv] if isinstance(raw_argv, list) else []
        script = str(lock_data.get("script") or "")
        if script:
            if argv and (
                argv[0] == script
                or Path(argv[0]).name == script
                or Path(argv[0]).stem == script
            ):
                tokens = argv
            else:
                tokens = [script] + argv
        else:
            tokens = argv

    is_exec_wrapper = lock_data.get("exec_wrapper") is True
    if is_exec_wrapper:
        if not tokens:
            return "-"
        cmd_tokens = tokens
    else:
        cmd_tokens = ["python"] + tokens

    cwd = str(lock_data.get("cwd") or "")
    if sys.platform == "win32":
        cmd = subprocess.list2cmdline(cmd_tokens)
        if cwd:
            return f"cd {subprocess.list2cmdline([cwd])}\n{cmd}"
        return cmd

    cmd = shlex.join(cmd_tokens)
    return f"cd {shlex.quote(cwd)} && {cmd}" if cwd else cmd


# Dynamic clipboard helper
def copy_to_clipboard(text: str) -> bool:
    """Attempt to copy text to system clipboard using native commands."""
    try:
        if sys.platform == "darwin":
            subprocess.run(
                ["pbcopy"],
                input=text,
                text=True,
                check=True,
                timeout=5,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        elif sys.platform == "win32":
            subprocess.run(
                ["clip"],
                input=text,
                text=True,
                check=True,
                timeout=5,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        else:
            # Linux / BSD: try wl-copy (Wayland), xclip, then xsel
            for cmd in [
                ["wl-copy"],
                ["xclip", "-selection", "clipboard"],
                ["xsel", "--clipboard", "--input"],
            ]:
                try:
                    subprocess.run(
                        cmd,
                        input=text,
                        text=True,
                        check=True,
                        timeout=5,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    return True
                except (
                    FileNotFoundError,
                    subprocess.CalledProcessError,
                    subprocess.TimeoutExpired,
                ):
                    continue
    except subprocess.TimeoutExpired:
        return False
    except Exception:
        pass
    return False


class ConfirmDeleteModal(ModalScreen[bool]):
    """Safety modal confirming deletion of a run directory."""

    BINDINGS = [Binding("escape", "cancel", "Cancel", show=False)]

    def __init__(self, run_id: Any, is_running: bool = False) -> None:
        super().__init__()
        self.run_id = run_id
        self.run_is_active = is_running

    def compose(self) -> ComposeResult:
        title = "CONFIRM ACTIVE RUN DELETION" if self.run_is_active else "CONFIRM RUN DELETION"
        raw_id = str(self.run_id) if self.run_id not in (None, "") else "unknown"
        short_id = raw_id[:8]
        yield Vertical(
            Label(title, id="dialog-title"),
            Label(
                Text(f"Are you sure you want to permanently delete run {short_id}?"),
                classes="info-label",
            ),
            Label("This will delete the manifest, configuration, and log files. This is irreversible!", id="dialog-message"),
            Input(placeholder="Type 'yes' to confirm", id="input-confirm-yes"),
            Horizontal(
                Button("Cancel", id="btn-cancel-del"),
                Button("CONFIRM DELETE", id="btn-confirm-del", variant="error", disabled=True),
                classes="horizontal-buttons"
            ),
            id="dialog-container"
        )

    def action_cancel(self) -> None:
        self.dismiss(False)

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "input-confirm-yes":
            confirm_btn = self.query_one("#btn-confirm-del", Button)
            confirm_btn.disabled = (event.value.strip().lower() != "yes")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "input-confirm-yes" and event.value.strip().lower() == "yes":
            self.dismiss(True)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-cancel-del":
            self.dismiss(False)
        elif event.button.id == "btn-confirm-del":
            self.dismiss(True)


class ConfirmBulkPruneModal(ModalScreen[bool]):
    """Safety modal confirming permanent bulk deletion of matched runs."""

    BINDINGS = [Binding("escape", "cancel", "Cancel", show=False)]

    def __init__(
        self,
        matched_count: int,
        total_size_bytes: int,
        older_than: str = "",
        status_filter: str = "",
    ) -> None:
        super().__init__()
        self.matched_count = matched_count
        self.total_size_bytes = total_size_bytes
        self.older_than = older_than
        self.status_filter = status_filter

    def compose(self) -> ComposeResult:
        size_str = _format_bytes(self.total_size_bytes)
        criteria_parts: List[str] = []
        if self.older_than:
            criteria_parts.append(f"older than {self.older_than}")
        if self.status_filter:
            criteria_parts.append(f"statuses: {self.status_filter}")
        criteria_note = f"Criteria: {'; '.join(criteria_parts)}." if criteria_parts else "Criteria: all deletable runs."
        yield Vertical(
            Label("CONFIRM BULK PRUNE", id="dialog-title"),
            Label(
                Text(f"Permanently delete {self.matched_count} run(s) freeing {size_str}?"),
                classes="info-label",
            ),
            Label(
                Text(f"{criteria_note} This action cannot be undone!"),
                id="dialog-message",
            ),
            Input(placeholder="Type 'yes' to confirm", id="input-confirm-bulk-yes"),
            Horizontal(
                Button("Cancel", id="btn-cancel-bulk-prune"),
                Button("CONFIRM PRUNE", id="btn-confirm-bulk-prune", variant="error", disabled=True),
                classes="horizontal-buttons",
            ),
            id="dialog-container",
        )

    def action_cancel(self) -> None:
        self.dismiss(False)

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "input-confirm-bulk-yes":
            confirm_btn = self.query_one("#btn-confirm-bulk-prune", Button)
            confirm_btn.disabled = (event.value.strip().lower() != "yes")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "input-confirm-bulk-yes" and event.value.strip().lower() == "yes":
            self.dismiss(True)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-cancel-bulk-prune":
            self.dismiss(False)
        elif event.button.id == "btn-confirm-bulk-prune":
            self.dismiss(True)


class ActionsPanel(Vertical):
    """Component handling citations compiler, rerun command, archive compress, and deletions."""

    def __init__(self, output_dir: Optional[str] = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.output_dir = output_dir
        self.run_info: Optional[RunInfo] = None
        self.raw_manifest: Optional[Dict[str, Any]] = None
        self.rerun_command: Optional[str] = None
        self._prune_request_id: int = 0

    def compose(self) -> ComposeResult:
        all_statuses = ", ".join(VALID_STATUSES)
        with ScrollableContainer(id="actions-scroll"):
            with Horizontal(classes="grid-container"):
                # Left Card: Citation & Rerun
                with Vertical(classes="panel-card"):
                    yield Label("CITATION & REPLICABILITY", classes="panel-card-title")
                    yield Label("Rerun Command:", classes="info-label")
                    yield Static("Select a run to view rerun command.", id="lbl-rerun-command", classes="info-value")
                    yield Static("", id="lbl-rerun-advisory", classes="info-value")
                    yield Button("Copy Rerun Command", id="btn-copy-rerun", variant="primary")
                    yield Label("Academic Methods Citation:", classes="info-label")
                    yield ScrollableContainer(Static("", id="lbl-methods-citation"), classes="transcript-area")
                    with Horizontal(classes="button-row"):
                        yield Button("Copy Markdown", id="btn-copy-md", variant="primary")
                        yield Button("Copy LaTeX", id="btn-copy-latex", variant="primary")

                # Right Card: Run Archiving & Deletion
                with Vertical(classes="panel-card"):
                    yield Label("RUN MANAGEMENT", classes="panel-card-title")
                    yield Label("Archive / Compress Run Folder:", classes="info-label")
                    yield Static(
                        "Creates a local, unredacted backup at <output_dir>/archive/<run_id>.zip. "
                        "It is not share-safe: use 'pubrun bundle' to export a redacted copy.",
                        id="lbl-archive-dest",
                        classes="info-value",
                    )
                    yield Button("Archive Local Copy (Unredacted)", id="btn-archive-run", variant="success")
                    yield Checkbox("Delete raw directory after archiving", value=False, id="check-delete-raw")
                    yield Label("Share-Safe Bundle:", classes="info-label")
                    yield Static(
                        "Exports a redacted, share-safe bundle to <output_dir>/bundles/<run_id>.pubrun-bundle.zip.",
                        id="lbl-bundle-dest",
                        classes="info-value",
                    )
                    yield Button("Export Share-Safe Bundle", id="btn-export-bundle", variant="primary")
                    yield Label("Danger Zone:", classes="info-label")
                    yield Button("Delete Selected Run", id="btn-delete-selected", variant="error")

            # Bottom section: Bulk cleanup
            with Vertical(classes="panel-card margin-vertical"):
                yield Label("BULK RUN CLEANUP", classes="panel-card-title")
                with Vertical(id="cleanup-inputs"):
                    yield Label("Older Than:", classes="info-label")
                    yield Input(
                        "7d",
                        id="input-clean-older",
                        placeholder="Units: d, h, m, s, or bare days (e.g. 7d, 24h, 30m, 90s, 3)",
                    )
                    yield Label("Statuses (comma separated):", classes="info-label")
                    yield Input(
                        "completed,failed,crashed,ghost",
                        id="input-clean-status",
                        placeholder="completed,failed,interrupted,broken pipe,running,crashed,ghost",
                    )
                yield Static(
                    f"Valid statuses: {all_statuses} (running runs are never deleted). "
                    "Age units: d, h, m, s, or bare days.",
                    id="lbl-cleanup-hints",
                    classes="info-value",
                )
                with Horizontal(classes="button-row"):
                    yield Button("Preview Prune (Dry Run)", id="btn-prune-dry", variant="primary")
                    yield Button("Execute Prune", id="btn-prune-execute", variant="error")
                yield RichLog(id="cleanup-log-output", max_lines=500, classes="log-area")

    def _update_responsive_layout(self) -> None:
        """Toggle single-column card layout on narrow terminals (< 100 columns)."""
        self.set_class(self.app.size.width < 100, "narrow-layout")

    def on_mount(self) -> None:
        self._update_responsive_layout()

    def on_resize(self) -> None:
        self._update_responsive_layout()

    def display_run(self, run_info: Optional[RunInfo]) -> None:
        """Update display citation, rerun, and manifest fields."""
        self.run_info = run_info
        self.raw_manifest = None
        self.rerun_command = None

        rerun_lbl = self.query_one("#lbl-rerun-command", Static)
        advisory_lbl = self.query_one("#lbl-rerun-advisory", Static)
        citation_lbl = self.query_one("#lbl-methods-citation", Static)

        if not run_info:
            rerun_lbl.update("Select a run.")
            advisory_lbl.update("")
            citation_lbl.update("")
            return

        manifest = run_info.manifest if run_info.manifest is not None else run_info.load_manifest()

        # Fetch Rerun Command
        rerun_cmd = "-"
        if isinstance(manifest, dict):
            self.raw_manifest = manifest
            inv = manifest.get("invocation")
            raw_cmd = inv.get("rerun_command") if isinstance(inv, dict) else None
            rerun_cmd = raw_cmd if isinstance(raw_cmd, str) and raw_cmd else "-"
        if rerun_cmd == "-" and run_info.lock_data:
            rerun_cmd = _build_rerun_command(run_info.lock_data)

        self.rerun_command = None if rerun_cmd == "-" else rerun_cmd
        rerun_lbl.update(Text(rerun_cmd))

        advisory = format_redacted_rerun_advisory(self.rerun_command)
        if advisory:
            advisory_lbl.update(Text(advisory))
        else:
            advisory_lbl.update("")

        # Generate Methods Citation
        methods_str = "(No citation available - manifest not complete)"
        if isinstance(manifest, dict):
            try:
                path = Path(run_info.run_dir) / "manifest.json"
                hydrated, _ = hydrate_manifest(str(path), manifest)
                methods_str = generate_report(hydrated, "markdown")
            except Exception as e:
                methods_str = f"Failed to compile citation: {e}"

        citation_lbl.update(Text(methods_str))

    def _preview_prune_candidates(
        self, older_val: str, status_val: str
    ) -> List[RunInfo]:
        """Validate prune criteria and return the runs eligible for bulk deletion."""
        all_runs = scan_runs(self.output_dir, keep_manifest=False)
        candidates = filter_runs(
            all_runs,
            status_filter=status_val or None,
            older_than=older_val or None,
        )
        eligible: List[RunInfo] = []
        for r in candidates:
            if r.status == STATUS_RUNNING:
                continue
            lock_state, _ = _inspect_run_lock(r.run_dir)
            if lock_state == "remote" and not _remote_lock_reconciled(r.run_dir):
                continue
            eligible.append(r)
        return eligible

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if not self.run_info and event.button.id in (
            "btn-copy-rerun",
            "btn-copy-md",
            "btn-copy-latex",
            "btn-archive-run",
            "btn-export-bundle",
            "btn-delete-selected",
        ):
            self.app.notify("Please select a run first.", severity="error")
            return

        if event.button.id == "btn-copy-rerun":
            cmd = self.rerun_command
            if cmd and cmd != "-":
                is_redacted = "[REDACTED]" in cmd
                if copy_to_clipboard(cmd):
                    if is_redacted:
                        self.app.notify(
                            "Rerun command copied to clipboard. Supply [REDACTED] arguments manually before running.",
                            severity="warning",
                            markup=False,
                        )
                    else:
                        self.app.notify("Rerun command copied to clipboard.", severity="information")
                else:
                    msg = "Failed to copy automatically. Please copy text manually."
                    if is_redacted:
                        msg += " Remember to supply [REDACTED] arguments before running."
                    self.app.notify(msg, severity="warning", markup=False)
            else:
                self.app.notify(
                    "No rerun command is recorded for this run.",
                    severity="warning",
                )

        elif event.button.id in ("btn-copy-md", "btn-copy-latex"):
            if self.run_info is None:
                return
            if not self.raw_manifest:
                self.app.notify(
                    "Citations need this run's manifest.json, which is missing or unreadable. A run writes it when it finishes.",
                    severity="error",
                )
                return
            try:
                path = Path(self.run_info.run_dir) / "manifest.json"
                hydrated, _ = hydrate_manifest(str(path), self.raw_manifest)
                fmt = "markdown" if event.button.id == "btn-copy-md" else "latex"
                text = generate_report(hydrated, fmt)
                if copy_to_clipboard(text):
                    self.app.notify(
                        f"Methods ({fmt}) copied to clipboard.",
                        severity="information",
                        markup=False,
                    )
                else:
                    self.app.notify("Failed to copy. Copy text manually.", severity="warning")
            except Exception as e:
                self.app.notify(f"Failed: {e}", severity="error", markup=False)

        elif event.button.id == "btn-archive-run":
            self.archive_selected_run()

        elif event.button.id == "btn-export-bundle":
            self.export_selected_bundle()

        elif event.button.id == "btn-delete-selected":
            if self.run_info is None:
                return
            target_run = self.run_info
            is_active = (target_run.status == STATUS_RUNNING)
            raw_run_id = target_run.run_id
            run_id_str = (
                str(raw_run_id)
                if raw_run_id not in (None, "")
                else target_run.run_dir.name
            )
            self.app.push_screen(
                ConfirmDeleteModal(run_id_str, is_active),
                lambda confirmed, _target=target_run: self.handle_deletion_result(
                    confirmed, _target
                ),
            )

        elif event.button.id == "btn-prune-dry":
            self.run_bulk_prune(dry_run=True)

        elif event.button.id == "btn-prune-execute":
            older_val = self.query_one("#input-clean-older", Input).value.strip()
            status_val = self.query_one("#input-clean-status", Input).value.strip()
            log = self.query_one("#cleanup-log-output", RichLog)
            try:
                candidates = self._preview_prune_candidates(older_val, status_val)
            except ValueError as e:
                log.clear()
                log.write(f"Pruning failed: {e}")
                self.app.notify(f"Invalid prune criteria: {e}", severity="error", markup=False)
                return
            except Exception as e:
                log.clear()
                log.write(f"Pruning failed: {e}")
                self.app.notify(f"Prune failed: {e}", severity="error", markup=False)
                return

            if not candidates:
                log.clear()
                log.write("No runs match the cleanup criteria.")
                self.app.notify("No runs match the cleanup criteria.", severity="information")
                return

            candidates_snapshot = list(candidates)
            total_bytes = sum(_dir_size(r.run_dir) for r in candidates_snapshot)
            self.app.push_screen(
                ConfirmBulkPruneModal(
                    matched_count=len(candidates_snapshot),
                    total_size_bytes=total_bytes,
                    older_than=older_val,
                    status_filter=status_val,
                ),
                lambda confirmed, _snap=candidates_snapshot: self.handle_bulk_prune_confirm(
                    confirmed, _snap
                ),
            )

    def handle_bulk_prune_confirm(
        self,
        confirmed: Optional[bool],
        candidates: Optional[List[RunInfo]] = None,
    ) -> None:
        """Execute bulk prune only after explicit modal confirmation."""
        if not confirmed:
            return
        if candidates is None:
            self.run_bulk_prune(dry_run=False)
            return

        log = self.query_one("#cleanup-log-output", RichLog)
        log.clear()
        base_dir = _resolve_output_dir(self.output_dir)
        deleted_dirs = set()
        deleted_count = 0
        skipped_count = 0

        for run in candidates:
            ok, reason = safe_delete_run_dir(run.run_dir, base_dir)
            if ok:
                deleted_dirs.add(run.run_dir)
                deleted_count += 1
                log.write(Text(f"Deleted: {run.run_dir.name}"))
            else:
                skipped_count += 1
                detail = _format_delete_reason(run.run_dir, reason)
                log.write(Text(f"Skipped {run.run_dir.name}: {detail}"))

        if self.run_info is not None and self.run_info.run_dir in deleted_dirs:
            self.display_run(None)

        summary = (
            f"Pruning complete: deleted {deleted_count} run(s), skipped {skipped_count}."
            if skipped_count
            else f"Pruning complete: deleted {deleted_count} run(s)."
        )
        log.write(Text(summary))
        self.app.notify(summary, severity="information", markup=False)
        self.app.post_message(_refresh_sidebar_message(self.app))

    def archive_selected_run(self) -> None:
        """Create zip archive in <output_dir>/archive/ and optionally delete original folder."""
        r = self.run_info
        if not r:
            return
        base_dir = _resolve_output_dir(self.output_dir)
        try:
            if r.run_dir.is_symlink():
                self.app.notify(
                    f"Archive failed: refusing to archive symlinked run directory {r.run_dir.name}.",
                    severity="error",
                    markup=False,
                )
                return
            if not r.run_dir.exists() or not r.run_dir.is_dir():
                self.app.notify(
                    f"Archive failed: run directory {r.run_dir.name} no longer exists.",
                    severity="error",
                    markup=False,
                )
                return
            resolved_run_dir = r.run_dir.resolve()
            if resolved_run_dir.parent != base_dir.resolve():
                self.app.notify(
                    f"Archive failed: refusing to archive run directory outside output root ({r.run_dir.name}).",
                    severity="error",
                    markup=False,
                )
                return
        except OSError as e:
            self.app.notify(f"Archive failed: {e}", severity="error", markup=False)
            return

        archive_dir = base_dir / "archive"
        raw_stem = str(r.run_id) if r.run_id not in (None, "") else r.run_dir.name
        safe_stem = re.sub(r"[^A-Za-z0-9._-]", "_", raw_stem).strip("._") or "run"

        try:
            if archive_dir.is_symlink():
                raise OSError("Archive directory must not be a symlink.")
            archive_dir.mkdir(parents=True, exist_ok=True)
            resolved_archive = archive_dir.resolve()

            # Keep {safe_stem}.zip on first archive; disambiguate only on collision.
            zip_path: Optional[Path] = None
            max_collision_attempts = 1000
            for suffix_idx in range(1, max_collision_attempts + 1):
                candidate_name = (
                    f"{safe_stem}.zip"
                    if suffix_idx == 1
                    else f"{safe_stem}-{suffix_idx}.zip"
                )
                candidate = archive_dir / candidate_name
                if candidate.is_symlink():
                    raise OSError(
                        f"Refusing to overwrite symlinked archive path: {candidate.name}"
                    )
                if candidate.exists():
                    continue
                resolved_candidate = candidate.resolve()
                if resolved_candidate.parent != resolved_archive:
                    raise ValueError(
                        f"Archive path escapes archive directory: {candidate.name}"
                    )
                zip_path = candidate
                break

            if zip_path is None:
                raise OSError(
                    f"Archive filename collision limit exceeded for {safe_stem!r}."
                )

            tmp_path = (
                archive_dir
                / f".{zip_path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp"
            )
            replaced = False
            try:
                # Walk regular files without following directory symlinks (ELOOP-safe on Py 3.8-3.14).
                with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zip_f:
                    for dirpath, dirnames, filenames in os.walk(
                        r.run_dir, followlinks=False
                    ):
                        dirnames.sort()
                        filenames.sort()
                        cur_dir = Path(dirpath)
                        safe_dirs: List[str] = []
                        for dname in dirnames:
                            d_path = cur_dir / dname
                            try:
                                if d_path.is_symlink():
                                    continue
                                d_path.resolve().relative_to(resolved_run_dir)
                            except (OSError, ValueError, RuntimeError):
                                continue
                            safe_dirs.append(dname)
                        dirnames[:] = safe_dirs

                        for fname in filenames:
                            file_p = cur_dir / fname
                            try:
                                if file_p.is_symlink() or not file_p.is_file():
                                    continue
                                file_p.resolve().relative_to(resolved_run_dir)
                            except (OSError, ValueError, RuntimeError):
                                continue
                            zip_f.write(file_p, file_p.relative_to(r.run_dir))

                os.replace(str(tmp_path), str(zip_path))
                replaced = True
            finally:
                if not replaced:
                    try:
                        tmp_path.unlink(missing_ok=True)
                    except OSError:
                        pass

            self.app.notify(
                f"Created local unredacted archive (not share-safe): {zip_path.name}",
                severity="information",
                markup=False,
            )

            # Check if deleting raw
            delete_raw = self.query_one("#check-delete-raw", Checkbox).value
            if delete_raw:
                archived_dir = r.run_dir
                archived_base = base_dir
                run_id_str = (
                    str(r.run_id)
                    if r.run_id not in (None, "")
                    else archived_dir.name
                )
                is_active = (r.status == STATUS_RUNNING)

                def _on_confirm_delete_raw(confirmed: Optional[bool]) -> None:
                    if not confirmed:
                        return
                    ok, reason = safe_delete_run_dir(archived_dir, archived_base)
                    if ok:
                        self.app.notify(
                            "Deleted original uncompressed directory.",
                            severity="information",
                        )
                        if self.run_info is not None and self.run_info.run_dir == archived_dir:
                            self.display_run(None)
                        self.app.post_message(_refresh_sidebar_message(self.app))
                    else:
                        detail = _format_delete_reason(archived_dir, reason)
                        self.app.notify(
                            f"Deletion failed: {detail}",
                            severity="error",
                            markup=False,
                        )

                self.app.push_screen(
                    ConfirmDeleteModal(run_id_str, is_running=is_active),
                    _on_confirm_delete_raw,
                )

        except Exception as e:
            self.app.notify(f"Archive failed: {e}", severity="error", markup=False)

    def export_selected_bundle(self) -> None:
        """Export a fail-closed, redacted share-safe bundle into <output_dir>/bundles/."""
        r = self.run_info
        if not r:
            return
        try:
            if r.run_dir.is_symlink():
                self.app.notify(
                    f"Bundle export failed: refusing to export symlinked run directory {r.run_dir.name}.",
                    severity="error",
                    markup=False,
                )
                return
            if not r.run_dir.exists() or not r.run_dir.is_dir():
                self.app.notify(
                    f"Bundle export failed: run directory {r.run_dir.name} no longer exists.",
                    severity="error",
                    markup=False,
                )
                return
            manifest_path = r.run_dir / "manifest.json"
            if manifest_path.is_symlink() or not manifest_path.is_file():
                self.app.notify(
                    "Bundle export failed: selected run has no regular manifest.json.",
                    severity="error",
                    markup=False,
                )
                return
        except OSError as e:
            self.app.notify(f"Bundle export failed: {e}", severity="error", markup=False)
            return

        from pubrun.bundle.export import (
            BundleError,
            BundleExportOptions,
            BundleShareSafetyError,
            export_bundle,
        )

        base_dir = _resolve_output_dir(self.output_dir)
        bundles_dir = base_dir / "bundles"
        raw_stem = str(r.run_id) if r.run_id not in (None, "") else r.run_dir.name
        safe_stem = re.sub(r"[^A-Za-z0-9._-]", "_", raw_stem).strip("._") or "run"
        bundle_path = bundles_dir / f"{safe_stem}.pubrun-bundle.zip"

        try:
            if bundles_dir.is_symlink():
                raise OSError("Bundles directory must not be a symlink.")
            resolved_bundles = bundles_dir.resolve()
            if bundle_path.is_symlink():
                raise FileExistsError(f"Destination archive already exists: {bundle_path.name}")
            resolved_bundle = bundle_path.resolve()
            if resolved_bundle.parent != resolved_bundles:
                raise ValueError(
                    f"Bundle path escapes bundles directory: {bundle_path.name}"
                )

            result = export_bundle(
                [r.run_dir],
                BundleExportOptions(output_path=bundle_path, format="zip"),
            )
            self.app.notify(
                f"Exported share-safe redacted bundle: {result.output_path.name} "
                f"({result.file_count} files, {_format_bytes(result.archive_bytes)})",
                severity="information",
                markup=False,
            )
        except BundleShareSafetyError as exc:
            findings = getattr(getattr(exc, "report", None), "findings", ()) or ()
            rule_ids = sorted(
                {str(f.rule_id) for f in findings if getattr(f, "rule_id", None)}
            )
            rules_summary = ", ".join(rule_ids[:6])
            if len(rule_ids) > 6:
                rules_summary += ", ..."
            rules_suffix = f" [{rules_summary}]" if rules_summary else ""
            self.app.notify(
                f"Bundle export refused by share-safety gate: {len(findings)} finding(s)"
                f"{rules_suffix}; zero archive bytes written.",
                severity="error",
                markup=False,
            )
        except FileExistsError:
            self.app.notify(
                f"Bundle export failed: {bundle_path.name} already exists.",
                severity="error",
                markup=False,
            )
        except (BundleError, OSError, ValueError) as exc:
            self.app.notify(
                f"Bundle export failed: {exc}",
                severity="error",
                markup=False,
            )

    def handle_deletion_result(
        self,
        confirmed: Optional[bool],
        target_run: Optional[RunInfo] = None,
    ) -> None:
        run = target_run if target_run is not None else self.run_info
        if not confirmed or not run:
            return

        run_dir = run.run_dir
        raw_run_id = run.run_id
        label = (str(raw_run_id) if raw_run_id not in (None, "") else run_dir.name)[:8]
        base_dir = _resolve_output_dir(self.output_dir)
        ok, reason = safe_delete_run_dir(run_dir, base_dir)
        if ok:
            self.app.notify(
                f"Successfully deleted run {label}",
                severity="information",
                markup=False,
            )
            if self.run_info is not None and self.run_info.run_dir == run_dir:
                self.display_run(None)
            self.app.post_message(_refresh_sidebar_message(self.app))
        else:
            detail = _format_delete_reason(run_dir, reason)
            self.app.notify(
                f"Deletion failed: {detail}",
                severity="error",
                markup=False,
            )

    def run_bulk_prune(self, dry_run: bool) -> None:
        """Paint loading feedback and schedule bulk cleanup on the main event loop."""
        self._prune_request_id += 1
        req_id = self._prune_request_id

        log = self.query_one("#cleanup-log-output", RichLog)
        log.clear()

        # Age parsing (d/h/m/s or bare days) is owned by clean_runs, which raises
        # ValueError on an invalid, negative, or non-finite age.
        older_val = self.query_one("#input-clean-older", Input).value.strip()

        # Parse statuses
        status_val = self.query_one("#input-clean-status", Input).value.strip()
        status_filter = [s.strip() for s in status_val.split(",")] if status_val else None
        output_dir = self.output_dir

        log.write(f"Scanning runs for pruning (dry_run={dry_run})...")
        self.call_after_refresh(
            self._execute_bulk_prune,
            req_id,
            dry_run,
            output_dir,
            older_val,
            status_filter,
        )

    def _execute_bulk_prune(
        self,
        req_id: int,
        dry_run: bool,
        output_dir: Optional[str],
        older_val: str,
        status_filter: Optional[List[str]],
    ) -> None:
        """Execute or dry-run a bulk cleanup pruning candidates after loading paint."""
        if not self.is_mounted or req_id != self._prune_request_id:
            return

        log = self.query_one("#cleanup-log-output", RichLog)

        # Redirect both stdout and stderr so no raw terminal output bleeds into the live TUI.
        buffer = io.StringIO()

        try:
            with contextlib.redirect_stdout(buffer), contextlib.redirect_stderr(buffer):
                clean_runs(
                    output_dir=output_dir,
                    older_than=older_val or None,
                    status_filter=status_filter,
                    yes=True,
                    dry_run=dry_run,
                )

            if not self.is_mounted or req_id != self._prune_request_id:
                return

            output_str = buffer.getvalue()
            clean_str = _ANSI_ESCAPE_RE.sub("", output_str)
            log.write(clean_str)

            if not dry_run:
                self.app.notify("Pruning complete.", severity="information")
                self.app.post_message(_refresh_sidebar_message(self.app))
        except ValueError as e:
            if self.is_mounted and req_id == self._prune_request_id:
                log.write(f"Pruning failed: {e}")
                self.app.notify(f"Invalid prune criteria: {e}", severity="error", markup=False)
        except Exception as e:
            if self.is_mounted and req_id == self._prune_request_id:
                log.write(f"Pruning failed: {e}")
                self.app.notify(f"Prune failed: {e}", severity="error", markup=False)
