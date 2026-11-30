"""
Run details widget for presenting telemetry, python packages, and subprocess logs.
"""

from __future__ import annotations
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from textual.app import ComposeResult
    from textual.containers import ScrollableContainer, Vertical
    from textual.events import Key
    from textual.message import Message
    from textual.widgets import DataTable, Input, Static, TabbedContent, TabPane
    from rich.markup import escape as rich_escape
    from rich.text import Text
except ImportError:
    ComposeResult = Any  # type: ignore[assignment,misc]
    Vertical = object  # type: ignore[assignment,misc]
    ScrollableContainer = object  # type: ignore[assignment,misc]
    Key = Any  # type: ignore[assignment,misc]
    Message = object  # type: ignore[assignment,misc]
    Static = object  # type: ignore[assignment,misc]
    DataTable = object  # type: ignore[assignment,misc]
    TabbedContent = object  # type: ignore[assignment,misc]
    TabPane = object  # type: ignore[assignment,misc]
    Input = object  # type: ignore[assignment,misc]

    def rich_escape(markup: str) -> str:  # type: ignore[misc]
        return markup

    class _FallbackText(str):
        """Minimal fallback stub when optional ``rich`` is not installed."""

        def __new__(cls, text: str = "", *_args: Any, **_kwargs: Any) -> "_FallbackText":
            return super().__new__(cls, text)

    Text = _FallbackText  # type: ignore[assignment,misc]


class _CellText(Text):
    """Plain ``rich.text.Text`` cell that also compares equal to its plain ``str``."""

    def __eq__(self, other: object) -> bool:
        if isinstance(other, str):
            spans = getattr(self, "_spans", None)
            plain = getattr(self, "plain", str(self))
            return plain == other and not spans
        return super().__eq__(other)

from pubrun.status import (
    RunInfo,
    STATUS_BROKEN_PIPE,
    STATUS_CRASHED,
    STATUS_FAILED,
    STATUS_INTERRUPTED,
    STATUS_RUNNING,
    _as_float,
    _format_bytes,
    _format_duration_detail,
    _format_timestamp,
    _sanitize_terminal_text,
    classify_timing_semantics,
)

_CRASH_DIAG_STATUSES = (
    STATUS_FAILED,
    STATUS_CRASHED,
    STATUS_INTERRUPTED,
    STATUS_BROKEN_PIPE,
)


def _escape_markup(text: str) -> str:
    """Escape bracketed tokens safely for both Rich and Textual markup parsers."""
    escaped = rich_escape(text)
    return re.sub(r"(?<!\\)\[", r"\[", escaped)


def _format_safe_bytes(value: Any) -> str:
    """Format a byte count via ``_as_float`` and ``_format_bytes``, rejecting invalid or negative values."""
    num = _as_float(value)
    if num is None or num < 0:
        return "-"
    return _format_bytes(int(num))


def _format_safe_percent(value: Any) -> str:
    """Format a percentage via ``_as_float``, returning ``'-'`` for invalid or non-finite values."""
    num = _as_float(value)
    if num is None:
        return "-"
    return f"{num:.1f}%"


def _filter_package_rows(
    records: Any,
    filter_text: str = "",
) -> List[Tuple[str, str, str]]:
    """Filter manifest package records into ``(name, version, location_label)`` rows.

    Pure helper with no ``textual`` dependency so null-version filtering is
    directly testable even when optional TUI packages are not installed.
    """
    if not isinstance(records, list):
        return []
    needle = (filter_text or "").lower()
    rows: List[Tuple[str, str, str]] = []
    for pkg in records:
        if not isinstance(pkg, dict):
            continue
        raw_name = pkg.get("name")
        name = raw_name if isinstance(raw_name, str) else ("" if raw_name is None else str(raw_name))
        raw_version = pkg.get("version")
        version = (
            raw_version
            if isinstance(raw_version, str)
            else ("" if raw_version is None else str(raw_version))
        )
        raw_location = pkg.get("location")
        location = (
            raw_location
            if isinstance(raw_location, str)
            else ("" if raw_location is None else str(raw_location))
        )
        editable = pkg.get("editable")
        editable_str = "Editable" if editable else "Installed"

        if needle and needle not in name.lower() and needle not in version.lower():
            continue

        loc_str = f"{editable_str} ({location})" if location else editable_str
        rows.append((name, version, loc_str))
    return rows


def _format_subprocess_rows(subprocesses: Any) -> List[Tuple[str, str, str, str]]:
    """Format manifest subprocess records into ``(cmd, start_time, elapsed, exit_code)`` rows.

    Pure helper with no ``textual`` dependency so monotonic duration preference,
    legacy wall-clock fallback, and malformed-entry guards are directly testable.
    """
    if not isinstance(subprocesses, list):
        return []
    rows: List[Tuple[str, str, str, str]] = []
    for sub in subprocesses:
        if not isinstance(sub, dict):
            continue
        raw_argv = sub.get("argv", [])
        if isinstance(raw_argv, list):
            cmd = " ".join(str(a) for a in raw_argv)
        elif raw_argv is None:
            cmd = ""
        else:
            cmd = str(raw_argv)
        start_val = _as_float(sub.get("started_at_utc"))
        end_val = _as_float(sub.get("ended_at_utc"))
        start_time = _format_timestamp(start_val)

        sp_elapsed = _as_float(sub.get("elapsed_seconds"))
        if sp_elapsed is not None:
            dur = _format_duration_detail(max(0.0, sp_elapsed))
            clock = sub.get("duration_clock")
            if clock == "monotonic":
                elapsed = f"{dur} (mono)"
            elif clock == "wall_clock":
                elapsed = f"{dur} (wall)"
            else:
                elapsed = dur
        elif start_val is not None and end_val is not None:
            elapsed = f"{_format_duration_detail(max(0.0, end_val - start_val))} (wall)"
        else:
            elapsed = "-"

        exit_code = str(sub.get("exit_code")) if sub.get("exit_code") is not None else "Running"
        rows.append((cmd, start_time, elapsed, exit_code))
    return rows


def _format_remote_url(remote: Any) -> str:
    """Return the display text for a manifest ``git.remote_url`` value."""
    if isinstance(remote, dict):
        remote = remote.get("value")
    return remote if isinstance(remote, str) and remote else "-"


def _format_os_text(host: Any) -> str:
    """Format manifest ``host.os_name``/``host.os_release`` for the OS line.

    Pure helper with no ``textual`` dependency. Missing, null, or
    whitespace-only fields never render as ``None``: a missing release is
    omitted, a missing name becomes ``unknown``, and both missing gives ``-``.
    Values are markup-escaped because the pane parses Textual markup.
    """
    if not isinstance(host, dict):
        return "-"

    def _norm(value: Any) -> str:
        text = value if isinstance(value, str) else ("" if value is None else str(value))
        return text.strip()

    name = _norm(host.get("os_name"))
    release = _norm(host.get("os_release"))
    if name and release:
        return f"{_escape_markup(name)} ({_escape_markup(release)})"
    if name:
        return _escape_markup(name)
    if release:
        return f"unknown ({_escape_markup(release)})"
    return "-"


def _format_cpu_text(cpu: Any) -> str:
    """Format manifest ``hardware.cpu`` fields for the CPU model line.

    Pure helper with no ``textual`` dependency. Missing, null, or
    whitespace-only fields never render as ``None``: when all three fields
    are missing the result is ``-``, a missing model becomes ``unknown``,
    and a missing core count or architecture is omitted from the
    parenthesized details. Values are markup-escaped because the pane
    parses Textual markup.
    """
    if not isinstance(cpu, dict):
        return "-"

    def _norm(value: Any) -> str:
        text = value if isinstance(value, str) else ("" if value is None else str(value))
        return text.strip()

    model = _norm(cpu.get("model"))
    cores = _norm(cpu.get("logical_cores"))
    arch = _norm(cpu.get("architecture"))
    if not model and not cores and not arch:
        return "-"

    head = _escape_markup(model) if model else "unknown"
    details: List[str] = []
    if cores:
        details.append(f"{_escape_markup(cores)} cores")
    if arch:
        details.append(_escape_markup(arch))
    if details:
        return f"{head} ({', '.join(details)})"
    return head


def _unwrap_hostname(host: Any) -> Optional[str]:
    """Extract a plain hostname string from a manifest ``host`` section."""
    if not isinstance(host, dict):
        return None
    val = host.get("hostname")
    if isinstance(val, dict):
        val = val.get("value")
    return val if isinstance(val, str) and val else None


def _clean_plain_text(value: Any) -> str:
    """Return single-line ANSI/control-sanitized text for a string value, else ``''``."""
    if not isinstance(value, str):
        return ""
    return _sanitize_terminal_text(value)


def _format_reconciliation_lines(run_info: Any) -> List[str]:
    """Format sanitized, markup-escaped reconciliation summary lines for ``RunDetailsView``.

    Pure helper with no ``textual`` dependency. Reads ``run_info.reconciliation``
    when ``run_info.reconciled`` is true, falling back to
    ``run_info.reconciliation_adapter``, ``run_info.reconciliation_reason``, and
    ``run_info.status`` when individual keys or the dict are absent.
    """
    if not bool(getattr(run_info, "reconciled", False)):
        return []

    raw_rec = getattr(run_info, "reconciliation", None)
    rec: Dict[str, Any] = raw_rec if isinstance(raw_rec, dict) else {}

    def _clean_field(primary: Any, fallback: Any = None) -> str:
        text = _clean_plain_text(primary)
        if not text:
            text = _clean_plain_text(fallback)
        return _escape_markup(text) if text else "-"

    adapter_disp = _clean_field(rec.get("adapter"), getattr(run_info, "reconciliation_adapter", None))
    status_disp = _clean_field(rec.get("status"), getattr(run_info, "status", None))
    reason_disp = _clean_field(rec.get("reason"), getattr(run_info, "reconciliation_reason", None))
    confidence_disp = _clean_field(rec.get("confidence"))
    reconciled_at_disp = _format_timestamp(_as_float(rec.get("reconciled_at_utc")))
    detail_disp = _clean_field(rec.get("detail"))

    return [
        "[bold #cba6f7]=== RECONCILIATION ===[/bold #cba6f7]",
        f"  [bold]Adapter:[/]       {adapter_disp}",
        f"  [bold]Status:[/]        {status_disp}",
        f"  [bold]Reason:[/]        {reason_disp}",
        f"  [bold]Confidence:[/]    {confidence_disp}",
        f"  [bold]Reconciled at:[/] {reconciled_at_disp}",
        f"  [bold]Detail:[/]        {detail_disp}",
    ]


def _format_exec_executable_lines(manifest: Any) -> List[str]:
    """Format sanitized, markup-escaped ``invocation.executable`` lines for ``pubrun exec`` runs.

    Pure helper with no ``textual`` dependency. Tolerates non-dict or malformed
    sections and surfaces executable path/real_path, format, version, SHA-256
    prefix (or skip reason), and container runtime/image metadata when present.
    """
    if not isinstance(manifest, dict):
        return []
    inv = manifest.get("invocation")
    if not isinstance(inv, dict) or inv.get("entrypoint_type") != "exec":
        return []
    exe = inv.get("executable")
    if not isinstance(exe, dict):
        return []

    path = _clean_plain_text(exe.get("path"))
    real_path = _clean_plain_text(exe.get("real_path"))
    basename = _clean_plain_text(exe.get("basename")) or _clean_plain_text(exe.get("invoked"))
    fmt = _clean_plain_text(exe.get("format"))
    version = _clean_plain_text(exe.get("version"))
    sha256 = _clean_plain_text(exe.get("sha256"))
    sha256_skipped = _clean_plain_text(exe.get("sha256_skipped"))

    raw_container = exe.get("container")
    container: Optional[Dict[str, Any]] = raw_container if isinstance(raw_container, dict) else None
    c_runtime = _clean_plain_text(container.get("runtime")) if container else ""
    c_sub = _clean_plain_text(container.get("subcommand")) if container else ""
    c_image = _clean_plain_text(container.get("image")) if container else ""
    c_img_path = _clean_plain_text(container.get("image_path")) if container else ""
    c_img_sha = _clean_plain_text(container.get("image_sha256")) if container else ""

    has_container_info = bool(c_runtime or c_image or c_img_path)
    if not any((path, real_path, basename, fmt, version, sha256, sha256_skipped, has_container_info)):
        return []

    lines: List[str] = ["[bold #cba6f7]=== EXECUTABLE ===[/bold #cba6f7]"]
    if path:
        lines.append(f"  [bold]Path:[/]          {_escape_markup(path)}")
        if basename and basename != Path(path).name:
            lines.append(f"  [bold]Executable:[/]    {_escape_markup(basename)}")
        if real_path and real_path != path:
            lines.append(f"  [bold]Real Path:[/]     {_escape_markup(real_path)}")
    elif real_path:
        lines.append(f"  [bold]Path:[/]          {_escape_markup(real_path)}")
        if basename and basename != Path(real_path).name:
            lines.append(f"  [bold]Executable:[/]    {_escape_markup(basename)}")
    elif basename:
        lines.append(f"  [bold]Executable:[/]    {_escape_markup(basename)}")

    if fmt:
        lines.append(f"  [bold]Format:[/]        {_escape_markup(fmt)}")
    if version:
        lines.append(f"  [bold]Version:[/]       {_escape_markup(version)}")
    if sha256:
        lines.append(f"  [bold]SHA-256:[/]       {_escape_markup(sha256[:12])}")
    elif sha256_skipped:
        lines.append(f"  [bold]SHA-256:[/]       skipped ({_escape_markup(sha256_skipped)})")

    if has_container_info:
        c_parts = [p for p in (c_runtime, c_sub, c_image) if p]
        c_summary = " ".join(c_parts) if c_parts else "-"
        lines.append(f"  [bold]Container:[/]     {_escape_markup(c_summary)}")
        if c_img_path:
            lines.append(f"  [bold]Image Path:[/]    {_escape_markup(c_img_path)}")
        if c_img_sha:
            lines.append(f"  [bold]Image SHA-256:[/] {_escape_markup(c_img_sha[:12])}")

    return lines


def _format_data_files_lines(manifest: Any) -> List[str]:
    """Format a concise, sanitized, markup-escaped ``data_files`` provenance summary.

    Pure helper with no ``textual`` dependency. Returns lines when at least one
    tracked file record, truncation indicator, or non-complete capture state is
    present; tolerates non-dict or malformed sections.
    """
    if not isinstance(manifest, dict):
        return []
    df = manifest.get("data_files")
    if not isinstance(df, dict):
        return []

    raw_inputs = df.get("inputs")
    raw_outputs = df.get("outputs")
    raw_mixed = df.get("mixed")
    n_inputs = len(raw_inputs) if isinstance(raw_inputs, list) else 0
    n_outputs = len(raw_outputs) if isinstance(raw_outputs, list) else 0
    n_mixed = len(raw_mixed) if isinstance(raw_mixed, list) else 0

    raw_trunc = df.get("records_truncated")
    trunc_disp: Optional[str] = None
    if isinstance(raw_trunc, bool):
        if raw_trunc:
            trunc_disp = "yes (records omitted)"
    elif isinstance(raw_trunc, int) and raw_trunc > 0:
        trunc_disp = f"{raw_trunc} record(s) omitted"

    raw_cs = df.get("capture_state")
    cs: Dict[str, Any] = raw_cs if isinstance(raw_cs, dict) else {}
    cs_status = _clean_plain_text(cs.get("status"))
    cs_detail = _clean_plain_text(cs.get("detail"))
    non_complete = bool(cs_status and cs_status != "complete")

    if n_inputs == 0 and n_outputs == 0 and n_mixed == 0 and not trunc_disp and not non_complete:
        return []

    lines: List[str] = [
        "[bold #cba6f7]=== DATA FILES ===[/bold #cba6f7]",
        f"  [bold]Tracked:[/]       {n_inputs} input(s), {n_outputs} output(s), {n_mixed} mixed",
    ]
    if trunc_disp:
        lines.append(f"  [bold]Truncated:[/]     {_escape_markup(trunc_disp)}")
    if non_complete:
        state_str = _escape_markup(cs_status)
        if cs_detail:
            state_str += f" ({_escape_markup(cs_detail)})"
        lines.append(f"  [bold]Capture State:[/] {state_str}")
    return lines


class RunDetailsView(Vertical):
    """Component to display all metadata groups for a single selected run."""

    class RunFinalized(Message):
        """Posted when a polled running run transitions to a non-running state."""

        def __init__(self, run_info: RunInfo) -> None:
            super().__init__()
            self.run_info = run_info

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.run_info: Optional[RunInfo] = None
        self._hydrated_manifest: Optional[Dict[str, Any]] = None
        self._hydration_report: Optional[Any] = None
        self.timer_id: Optional[Any] = None
        self._live_probe_in_flight: bool = False

    def compose(self) -> ComposeResult:
        with TabbedContent(id="details-tabs"):
            with TabPane("General Info", id="pane-general"):
                yield ScrollableContainer(Static("Select a run to view details.", id="lbl-general-info"))
            with TabPane("Python & Packages", id="pane-packages"):
                with Vertical():
                    yield Input(placeholder="Search packages...", id="pkg-search")
                    yield Static("", id="pkg-empty-state", classes="info-value")
                    yield DataTable(id="packages-table")
            with TabPane("Subprocesses", id="pane-subprocesses"):
                yield Static("", id="sub-empty-state", classes="info-value")
                yield DataTable(id="subprocesses-table")

    def on_mount(self) -> None:
        self.query_one("#pkg-empty-state", Static).display = False
        self.query_one("#sub-empty-state", Static).display = False

        # Setup Packages table with narrow-terminal-friendly widths
        pkg_table = self.query_one("#packages-table", DataTable)
        pkg_table.add_column("Package Name", width=22)
        pkg_table.add_column("Version", width=12)
        pkg_table.add_column("Editable / Location")
        pkg_table.cursor_type = "row"

        # Setup Subprocesses table (preserve Elapsed width=18 for timing consumers)
        sub_table = self.query_one("#subprocesses-table", DataTable)
        sub_table.add_column("Command", width=24)
        sub_table.add_column("Start Time", width=16)
        sub_table.add_column("Elapsed", width=18)
        sub_table.add_column("Exit Code", width=9)
        sub_table.cursor_type = "row"

        # Start periodic refresh for active runs
        self.set_interval(1.0, self.refresh_live_metrics)

    def show_onboarding(self) -> None:
        """Render getting-started guidance when no runs exist in the output directory."""
        self.run_info = None
        self._hydrated_manifest = None
        self._hydration_report = None
        self.query_one("#packages-table", DataTable).clear()
        self.query_one("#subprocesses-table", DataTable).clear()
        self.query_one("#pkg-empty-state", Static).display = False
        self.query_one("#sub-empty-state", Static).display = False
        lines = [
            "[bold #cba6f7]=== NO RUNS FOUND ===[/bold #cba6f7]",
            "",
            "No pubrun runs were found in the configured output directory.",
            "",
            "[bold]Get started:[/]",
            "  1. Add [bold]import pubrun[/] to your Python script and run it normally.",
            "  2. Or run [bold]pubrun exec -- <command>[/] to record any other program.",
            "  3. Run [bold]pubrun init[/] in your project directory to create a .pubrun.toml file.",
            "  4. Press [bold]Ctrl+R[/] to refresh once runs appear, or press [bold]?[/] for keybindings.",
        ]
        self.query_one("#lbl-general-info", Static).update("\n".join(lines))

    def _active_manifest(self) -> Optional[Dict[str, Any]]:
        """Return the cached hydrated manifest (falling back to ``run_info.manifest``)."""
        if self._hydrated_manifest is not None:
            return self._hydrated_manifest
        if self.run_info is not None and isinstance(self.run_info.manifest, dict):
            return self.run_info.manifest
        return None

    def display_run(self, run_info: RunInfo) -> None:
        """Load manifest on demand, hydrate once, and update all detail panes."""
        self.run_info = run_info
        self._hydrated_manifest = None
        self._hydration_report = None

        raw_manifest = run_info.manifest if run_info.manifest is not None else run_info.load_manifest()
        if isinstance(raw_manifest, dict):
            try:
                from pubrun.report.utils import hydrate_manifest_with_report

                manifest_path = str(Path(run_info.run_dir) / "manifest.json")
                hydrated, _, report = hydrate_manifest_with_report(manifest_path, raw_manifest)
                self._hydrated_manifest = hydrated if isinstance(hydrated, dict) else raw_manifest
                self._hydration_report = report
            except Exception:
                self._hydrated_manifest = raw_manifest
                self._hydration_report = None

        self.update_general_pane()
        self.update_packages_pane()
        self.update_subprocesses_pane()

    def refresh_live_metrics(self) -> None:
        """Periodic callback to update live metrics and hydrate once a running run finishes."""
        if (
            self._live_probe_in_flight
            or self.run_info is None
            or self.run_info.status != STATUS_RUNNING
        ):
            return

        probed_run_dir = self.run_info.run_dir
        self._live_probe_in_flight = True

        def _probe() -> None:
            try:
                try:
                    refreshed = RunInfo(probed_run_dir, keep_manifest=False)
                except Exception:
                    return
                try:
                    self.app.call_from_thread(
                        self._apply_live_probe_result,
                        probed_run_dir,
                        refreshed,
                    )
                except Exception:
                    pass
            finally:
                self._live_probe_in_flight = False

        try:
            self.run_worker(
                _probe,
                thread=True,
                exclusive=True,
                group="live-metrics",
            )
        except Exception:
            self._live_probe_in_flight = False

    def _apply_live_probe_result(self, probed_run_dir: Path, refreshed: RunInfo) -> None:
        """Apply a completed live-metrics probe on the UI thread if the same run is still selected."""
        if (
            not self.is_mounted
            or self.run_info is None
            or self.run_info.run_dir != probed_run_dir
        ):
            return
        if refreshed.status != STATUS_RUNNING:
            self.display_run(refreshed)
            self.post_message(self.RunFinalized(refreshed))
        else:
            self.run_info = refreshed
            self.update_general_pane()

    def update_general_pane(self) -> None:
        """Re-render the core run stats on the General Info tab."""
        if not self.run_info:
            return

        r = self.run_info
        manifest = self._active_manifest()
        lines: List[str] = []
        lines.append("[bold #cba6f7]=== RUN IDENTITY ===[/bold #cba6f7]")
        lines.append(f"  [bold]Run ID:[/]        {_escape_markup(str(r.run_id)) if r.run_id else '-'}")
        raw_label = getattr(r, "run_label", None)
        if not raw_label and isinstance(manifest, dict):
            run_sec = manifest.get("run")
            if isinstance(run_sec, dict):
                raw_label = run_sec.get("run_label")
        clean_label = _clean_plain_text(raw_label)
        if clean_label:
            lines.append(f"  [bold]Label:[/]         {_escape_markup(clean_label)}")
        raw_parent = getattr(r, "parent_run_id", None)
        if not raw_parent and isinstance(manifest, dict):
            run_sec = manifest.get("run")
            if isinstance(run_sec, dict):
                raw_parent = run_sec.get("parent_run_id")
        clean_parent = _clean_plain_text(raw_parent)
        if clean_parent:
            lines.append(f"  [bold]Parent Run:[/]    {_escape_markup(clean_parent)}")
        lines.append(f"  [bold]Script:[/]        {_escape_markup(str(r.script)) if r.script else '-'}")
        lines.append(f"  [bold]Arguments:[/]     {_escape_markup(str(r.args)) if r.args else '-'}")
        status_str = (
            r.status
            if isinstance(r.status, str)
            else ("" if r.status is None else str(r.status))
        )
        status_display = _escape_markup(status_str.upper()) if status_str else "-"
        lines.append(f"  [bold]Status:[/]        {status_display}")
        lines.append(f"  [bold]Directory:[/]     {_escape_markup(str(r.run_dir))}")
        lines.append("")

        rec_lines = _format_reconciliation_lines(r)
        if rec_lines:
            lines.extend(rec_lines)
            lines.append("")

        if r.status in _CRASH_DIAG_STATUSES:
            try:
                from pubrun.report.crash_diag import diagnose_run, format_crash_banner

                diag = diagnose_run(
                    r.run_dir,
                    manifest=manifest,
                    lock_data=r.lock_data,
                    run_status=r.status,
                )
                if isinstance(diag, dict) and diag.get("applicable"):
                    run_ref = (
                        str(r.run_id)
                        if r.run_id not in (None, "")
                        else r.run_dir.name
                    )
                    banner = format_crash_banner(
                        diag,
                        run_ref=run_ref,
                        use_color=False,
                    )
                    if banner:
                        lines.append("[bold #f38ba8]=== CRASH DIAGNOSIS ===[/bold #f38ba8]")
                        for diag_line in banner.splitlines():
                            lines.append(f"  {_escape_markup(diag_line)}")
                        lines.append("")
            except Exception:
                pass

        exec_lines = _format_exec_executable_lines(manifest)
        if exec_lines:
            lines.extend(exec_lines)
            lines.append("")

        lines.append("[bold #cba6f7]=== TIMING & METRICS ===[/bold #cba6f7]")
        lines.append(f"  [bold]Started:[/]       {_format_timestamp(r.started_at_utc)}")
        if r.ended_at_utc is not None:
            lines.append(f"  [bold]Ended:[/]         {_format_timestamp(r.ended_at_utc)}")
        sem = getattr(r, "timing_semantics", None) or classify_timing_semantics(
            manifest.get("timing") if isinstance(manifest, dict) else None,
            status=r.status,
        )
        elapsed_label = _escape_markup(str(sem.get("label", "Elapsed")))
        elapsed_display = (
            "-"
            if r.elapsed is None or sem.get("is_incomplete")
            else _format_duration_detail(r.elapsed)
        )
        lines.append(f"  [bold]{elapsed_label}:[/] {elapsed_display}")
        lines.append(
            "  [bold]Timing Scope:[/]  tracked interval "
            "(start() to stop(), not full process lifetime if imported late)"
        )
        if r.startup_overhead_seconds is not None:
            lines.append(
                f"  [bold]Startup overhead:[/] {_format_duration_detail(r.startup_overhead_seconds)}"
            )
        if r.finalization_overhead_seconds is not None:
            fin_str = _format_duration_detail(r.finalization_overhead_seconds)
            if r.hardware_wait_seconds is not None:
                fin_str += (
                    f" (includes Hardware wait: {_format_duration_detail(r.hardware_wait_seconds)})"
                )
            lines.append(f"  [bold]Finalization overhead:[/] {fin_str}")
        elif r.hardware_wait_seconds is not None:
            lines.append(
                f"  [bold]Hardware wait:[/] {_format_duration_detail(r.hardware_wait_seconds)}"
            )
        if r.session_seconds is not None:
            lines.append(
                f"  [bold]Tracked session:[/] {_format_duration_detail(r.session_seconds)}"
            )
        if r.background_hardware_seconds is not None:
            lines.append(
                f"  [bold]Background hardware (overlaps workload):[/] "
                f"{_format_duration_detail(r.background_hardware_seconds)}"
            )
        lines.append(
            f"  [bold]Exit Code:[/]     "
            f"{_escape_markup(str(r.exit_code)) if r.exit_code is not None else '-'}"
        )
        lines.append("")

        # Live or Peak resources
        lines.append("[bold #cba6f7]=== RESOURCE CONSUMPTION ===[/bold #cba6f7]")
        if r.status == STATUS_RUNNING:
            pid_display = (
                _escape_markup(str(r.pid))
                if r.pid not in (None, "", 0) and not isinstance(r.pid, bool)
                else "-"
            )
            lines.append(f"  [bold]Process PID:[/]   {pid_display}")
            lines.append(f"  [bold]Live RSS Memory:[/] {_format_safe_bytes(r.rss_bytes)}")
            lines.append(f"  [bold]Live CPU usage:[/] {_format_safe_percent(r.cpu_percent)}")
        elif isinstance(manifest, dict):
            res = manifest.get("resources")
            res = res if isinstance(res, dict) else {}
            peak_rss = res.get("peak_rss_bytes")
            peak_cpu = res.get("peak_cpu_percent")
            lines.append(f"  [bold]Peak RSS Memory:[/] {_format_safe_bytes(peak_rss)}")
            lines.append(f"  [bold]Peak CPU usage:[/] {_format_safe_percent(peak_cpu)}")
        else:
            lines.append("  (No resource metadata recorded)")
        lines.append("")

        # Git (uses hydrated manifest when available)
        lines.append("[bold #cba6f7]=== REPOSITORY PROVENANCE (GIT) ===[/bold #cba6f7]")
        git = manifest.get("git") if isinstance(manifest, dict) else None
        if isinstance(git, dict):
            dirty_val = git.get("dirty")
            dirty_str = "not checked" if dirty_val is None else str(dirty_val)
            lines.append(f"  [bold]Commit Hash:[/]   {_escape_markup(str(git.get('commit') or '-'))}")
            lines.append(f"  [bold]Branch:[/]        {_escape_markup(str(git.get('branch') or '-'))}")
            lines.append(f"  [bold]Repo Dirty:[/]     {_escape_markup(dirty_str)}")
            lines.append(f"  [bold]Remote URL:[/]     {_escape_markup(_format_remote_url(git.get('remote_url')))}")
        elif r.lock_data:
            lines.append(f"  [bold]Commit Hash:[/]   {_escape_markup(str(r.git_commit or '-'))}")
            lines.append(f"  [bold]Working Cwd:[/]   {_escape_markup(str(r.cwd or '-'))}")
        else:
            lines.append("  (No git information available)")
        lines.append("")

        # System/Host (uses hydrated manifest when available)
        lines.append("[bold #cba6f7]=== HOST & HARDWARE SPECS ===[/bold #cba6f7]")
        host_sec = manifest.get("host") if isinstance(manifest, dict) else None
        hostname_val: Any = (
            r.hostname if r.hostname not in (None, "") else _unwrap_hostname(host_sec)
        )
        hostname_display = (
            _escape_markup(str(hostname_val)) if hostname_val not in (None, "") else "-"
        )
        lines.append(f"  [bold]Hostname:[/]      {hostname_display}")
        if isinstance(manifest, dict):
            host = host_sec if isinstance(host_sec, dict) else {}
            hw = manifest.get("hardware")
            hw = hw if isinstance(hw, dict) else {}
            cpu = hw.get("cpu")
            cpu = cpu if isinstance(cpu, dict) else {}
            gpus = hw.get("gpus")
            gpus = [g for g in gpus if isinstance(g, dict)] if isinstance(gpus, list) else []
            lines.append(f"  [bold]OS:[/]            {_format_os_text(host)}")
            lines.append(f"  [bold]CPU model:[/]     {_format_cpu_text(cpu)}")
            lines.append(f"  [bold]Total RAM:[/]     {_format_safe_bytes(hw.get('memory_total_bytes'))}")
            if gpus:
                lines.append("  [bold]GPUs Detected:[/]")
                for idx, gpu in enumerate(gpus):
                    gpu_model = _escape_markup(str(gpu.get("model") or gpu.get("name") or "unknown"))
                    driver = _escape_markup(str(gpu.get("driver_version") or "-"))
                    lines.append(f"    - [{idx}] {gpu_model} (Driver: {driver})")
        else:
            lines.append("  (No host specs recorded)")
        lines.append("")

        df_lines = _format_data_files_lines(manifest)
        if df_lines:
            lines.extend(df_lines)
            lines.append("")

        # Reproducibility & Evidence (read-only manifest summary; never runs live preflight)
        lines.append("[bold #cba6f7]=== REPRODUCIBILITY & EVIDENCE ===[/bold #cba6f7]")
        if r.status == STATUS_RUNNING:
            lines.append(
                "  Run is still in progress; full reproducibility assessment is available "
                "once manifest.json finalizes."
            )
        elif isinstance(manifest, dict):
            try:
                import socket
                from pubrun.report.reproducibility import (
                    assess_run,
                    format_reproducibility_summary,
                )

                manifest_path = str(Path(r.run_dir) / "manifest.json")
                try:
                    current_hostname: Optional[str] = socket.gethostname()
                except Exception:
                    current_hostname = None
                assessment = assess_run(
                    manifest,
                    manifest_path=manifest_path,
                    hydration_report=self._hydration_report,
                    current_hostname=current_hostname,
                    preflight=False,
                )
                for summary_line in format_reproducibility_summary(assessment).splitlines():
                    lines.append(f"  {_escape_markup(summary_line)}")
            except Exception:
                lines.append("  (Reproducibility assessment unavailable for this run)")
        else:
            lines.append("  (No finalized manifest.json available for reproducibility assessment)")

        self.query_one("#lbl-general-info", Static).update("\n".join(lines))

    def update_packages_pane(self, filter_text: Optional[str] = None) -> None:
        """Repopulate the dependencies table, reapplying current search text when omitted."""
        table = self.query_one("#packages-table", DataTable)
        empty_state = self.query_one("#pkg-empty-state", Static)
        table.clear()

        manifest = self._active_manifest()
        if not self.run_info or not isinstance(manifest, dict):
            empty_state.display = False
            return

        if filter_text is None:
            try:
                filter_text = self.query_one("#pkg-search", Input).value.strip()
            except Exception:
                filter_text = ""

        packages_sec = manifest.get("packages") or {}
        records = packages_sec.get("records") if isinstance(packages_sec, dict) else []

        rows = _filter_package_rows(records, filter_text)
        for row_idx, (name, version, loc_str) in enumerate(rows):
            table.add_row(
                _CellText(name),
                _CellText(version),
                _CellText(loc_str),
                key=str(row_idx),
            )

        if rows:
            empty_state.display = False
            return

        capture_state = (
            packages_sec.get("capture_state") if isinstance(packages_sec, dict) else None
        )
        status = capture_state.get("status") if isinstance(capture_state, dict) else None
        detail = capture_state.get("detail") if isinstance(capture_state, dict) else None

        if filter_text and isinstance(records, list) and len(records) > 0:
            empty_state.update(Text(f"No packages match '{filter_text}'."))
        elif status == "suppressed" and detail == "non-Python exec wrapper":
            empty_state.update(
                Text("No Python packages are recorded for a 'pubrun exec' run.")
            )
        elif status == "suppressed":
            empty_state.update(
                Text(
                    'No packages recorded: package capture was off for this run ([capture.packages].mode = "off").'
                )
            )
        else:
            empty_state.update(Text("No packages recorded for this run."))
        empty_state.display = True

    def update_subprocesses_pane(self) -> None:
        """Repopulate the child subprocess execution table."""
        table = self.query_one("#subprocesses-table", DataTable)
        empty_state = self.query_one("#sub-empty-state", Static)
        table.clear()

        manifest = self._active_manifest()
        if not self.run_info or not isinstance(manifest, dict):
            empty_state.display = False
            return

        subprocesses = manifest.get("subprocesses", [])
        rows = _format_subprocess_rows(subprocesses)
        for row_idx, (cmd, start_time, elapsed, exit_code) in enumerate(rows):
            table.add_row(
                _CellText(cmd),
                _CellText(start_time),
                _CellText(elapsed),
                _CellText(exit_code),
                key=str(row_idx),
            )

        if rows:
            empty_state.display = False
        else:
            empty_state.update(Text("No child subprocesses recorded for this run."))
            empty_state.display = True

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "pkg-search":
            self.update_packages_pane(event.value.strip())

    def on_key(self, event: Key) -> None:
        """Clear a non-empty #pkg-search query on Escape, or return focus to #packages-table."""
        if event.key != "escape":
            return
        try:
            search = self.query_one("#pkg-search", Input)
        except Exception:
            return
        if self.app.focused is not search:
            return
        event.stop()
        event.prevent_default()
        if search.value:
            with search.prevent(Input.Changed):
                search.value = ""
            self.update_packages_pane("")
        else:
            self.query_one("#packages-table", DataTable).focus()
