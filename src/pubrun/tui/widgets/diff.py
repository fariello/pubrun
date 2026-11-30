"""
Semantic diff widget for comparing two runs.
"""

from __future__ import annotations
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    from textual.app import ComposeResult
    from textual.containers import Horizontal, Vertical
    from textual.widgets import Button, Checkbox, Label, RichLog, Select, Static
    from rich.text import Text
    from pubrun.tui.widgets.config import _is_select_empty
except ImportError:
    ComposeResult = Any  # type: ignore[assignment,misc]
    Horizontal = object  # type: ignore[assignment,misc]
    Vertical = object  # type: ignore[assignment,misc]
    Button = object  # type: ignore[assignment,misc]
    Checkbox = object  # type: ignore[assignment,misc]
    Label = object  # type: ignore[assignment,misc]
    RichLog = object  # type: ignore[assignment,misc]
    Select = object  # type: ignore[assignment,misc]
    Static = object  # type: ignore[assignment,misc]

    class _FallbackText(str):
        """Minimal fallback stub when optional ``rich`` is not installed."""

        def __new__(cls, text: str = "", *_args: Any, **_kwargs: Any) -> "_FallbackText":
            return super().__new__(cls, text)

        def append(self, text: str, *_args: Any, **_kwargs: Any) -> "_FallbackText":
            return _FallbackText(str(self) + str(text))

    Text = _FallbackText  # type: ignore[assignment,misc]

    def _is_select_empty(val: Any) -> bool:
        return val is None

from pubrun.status import RunInfo
from pubrun.report.utils import hydrate_manifest
from pubrun.analysis.diff import compare_manifests
from pubrun.analysis.regression import build_regression_deltas
from pubrun.analysis.render import (
    _fmt_data_file_brief,
    _fmt_metric_delta,
    _fmt_metric_value,
    _fmt_seconds,
    _sanitize_untrusted_text,
)
from pubrun.config import resolve_config


_DIFF_DEPTH_HINTS: Dict[str, str] = {
    "basic": "Basic: script & config; hides env, pkg, hardware.",
    "standard": "Standard: hides jitter; diffs code, env, packages.",
    "deep": "Deep: full comparison; hides nothing.",
}


def _format_regression_delta_lines(regression_deltas: Any) -> List[Tuple[str, str]]:
    """Format active regression delta sections into ``(line_text, style)`` rows.

    Pure helper with no ``textual`` dependency. Formats non-empty
    ``phase_timing``, ``data_files``, and ``contention`` sections produced by
    ``build_regression_deltas()``, stripping ANSI escapes and control characters
    via ``_sanitize_untrusted_text`` and tolerating malformed inputs.
    """
    if not isinstance(regression_deltas, dict):
        return []

    rows: List[Tuple[str, str]] = []

    phase_timing = regression_deltas.get("phase_timing")
    if isinstance(phase_timing, dict) and phase_timing.get("has_changes") is True:
        phase_rows: List[Tuple[str, str]] = []
        phases = phase_timing.get("phases")
        if isinstance(phases, list):
            for entry in phases:
                if not isinstance(entry, dict):
                    continue
                status = entry.get("status")
                if status == "unchanged":
                    continue
                name = _sanitize_untrusted_text(entry.get("name") or "?")
                old_s = _fmt_seconds(entry.get("old_seconds"))
                new_s = _fmt_seconds(entry.get("new_seconds"))
                delta = entry.get("delta_seconds")
                pct = entry.get("pct_change")

                markers: List[str] = []
                old_c = entry.get("old_count", 0)
                new_c = entry.get("new_count", 0)
                if status == "changed" and old_c != new_c:
                    markers.append(f"count {old_c}->{new_c}")
                old_e = entry.get("old_error_count", 0)
                new_e = entry.get("new_error_count", 0)
                if old_e != new_e or (isinstance(new_e, int) and not isinstance(new_e, bool) and new_e > 0):
                    markers.append(f"errors {old_e}->{new_e}")
                old_u = entry.get("old_unclosed", 0)
                new_u = entry.get("new_unclosed", 0)
                if (isinstance(old_u, int) and not isinstance(old_u, bool) and old_u > 0) or (
                    isinstance(new_u, int) and not isinstance(new_u, bool) and new_u > 0
                ):
                    markers.append(f"unclosed {old_u}->{new_u}")
                marker_str = f" [{', '.join(markers)}]" if markers else ""

                if status == "added":
                    phase_rows.append((f"  + [ADDED] {name}: {new_s}{marker_str}", "#a6e3a1"))
                elif status == "removed":
                    phase_rows.append((f"  - [REMOVED] {name}: {old_s}{marker_str}", "#f38ba8"))
                else:
                    delta_bits: List[str] = []
                    if isinstance(delta, (int, float)) and not isinstance(delta, bool) and math.isfinite(delta):
                        delta_bits.append(f"{float(delta):+.3f}s")
                    if isinstance(pct, (int, float)) and not isinstance(pct, bool) and math.isfinite(pct):
                        delta_bits.append(f"{float(pct):+.1f}%")
                    delta_str = f" ({', '.join(delta_bits)})" if delta_bits else ""
                    phase_rows.append((f"  ~ {name}: {old_s} -> {new_s}{delta_str}{marker_str}", "#f9e2af"))

                note = _sanitize_untrusted_text(entry.get("note"))
                if note:
                    phase_rows.append((f"      ! Note: {note}", "#f9e2af"))
        if phase_rows:
            rows.append(("PHASE TIMING DELTAS:", "bold #cba6f7"))
            rows.extend(phase_rows)
            rows.append(("", ""))

    data_files = regression_deltas.get("data_files")
    if isinstance(data_files, dict) and data_files.get("has_changes") is True:
        df_rows: List[Tuple[str, str]] = []
        raw_added = data_files.get("added")
        if isinstance(raw_added, list):
            for item in raw_added:
                if not isinstance(item, dict):
                    continue
                role = _sanitize_untrusted_text(item.get("role") or "file")
                path = _sanitize_untrusted_text(item.get("path") or "?")
                brief = _fmt_data_file_brief(
                    item.get("badge"),
                    item.get("size_bytes"),
                    item.get("digest_prefix"),
                    item.get("label"),
                )
                df_rows.append((f"  + [ADDED] [{role}] {path} ({brief})", "#a6e3a1"))

        raw_removed = data_files.get("removed")
        if isinstance(raw_removed, list):
            for item in raw_removed:
                if not isinstance(item, dict):
                    continue
                role = _sanitize_untrusted_text(item.get("role") or "file")
                path = _sanitize_untrusted_text(item.get("path") or "?")
                brief = _fmt_data_file_brief(
                    item.get("badge"),
                    item.get("size_bytes"),
                    item.get("digest_prefix"),
                    item.get("label"),
                )
                df_rows.append((f"  - [REMOVED] [{role}] {path} ({brief})", "#f38ba8"))

        raw_content = data_files.get("content_changed")
        if isinstance(raw_content, list):
            for item in raw_content:
                if not isinstance(item, dict):
                    continue
                role = _sanitize_untrusted_text(item.get("role") or "file")
                path = _sanitize_untrusted_text(item.get("path") or "?")
                old_brief = _fmt_data_file_brief(
                    item.get("old_badge"),
                    item.get("old_size_bytes"),
                    item.get("old_digest_prefix"),
                    None,
                )
                new_brief = _fmt_data_file_brief(
                    item.get("new_badge"),
                    item.get("new_size_bytes"),
                    item.get("new_digest_prefix"),
                    item.get("label"),
                )
                df_rows.append((f"  ~ [CONTENT] [{role}] {path}: {old_brief} -> {new_brief}", "#f9e2af"))

        raw_evidence = data_files.get("evidence_changed")
        if isinstance(raw_evidence, list):
            for item in raw_evidence:
                if not isinstance(item, dict):
                    continue
                role = _sanitize_untrusted_text(item.get("role") or "file")
                path = _sanitize_untrusted_text(item.get("path") or "?")
                old_b = _sanitize_untrusted_text(item.get("old_badge") or "unknown")
                new_b = _sanitize_untrusted_text(item.get("new_badge") or "unknown")
                old_alg = _sanitize_untrusted_text(item.get("old_algorithm"))
                new_alg = _sanitize_untrusted_text(item.get("new_algorithm"))
                old_dig = _sanitize_untrusted_text(item.get("old_digest_prefix"))
                new_dig = _sanitize_untrusted_text(item.get("new_digest_prefix"))
                extra_bits: List[str] = []
                if old_alg != new_alg:
                    extra_bits.append(f"alg {old_alg or 'none'} -> {new_alg or 'none'}")
                if old_dig or new_dig:
                    extra_bits.append(f"{old_dig or 'none'} -> {new_dig or 'none'}")
                extra = f" ({'; '.join(extra_bits)})" if extra_bits else ""
                df_rows.append((f"  ~ [EVIDENCE] [{role}] {path}: {old_b} -> {new_b}{extra}", "#f9e2af"))

        trunc = data_files.get("records_truncated")
        if isinstance(trunc, dict) and trunc.get("old") != trunc.get("new"):
            df_rows.append(
                (f"  ~ [TRUNCATED] records_truncated: {trunc.get('old', 0)} -> {trunc.get('new', 0)}", "#f9e2af")
            )

        meta_items = data_files.get("metadata_only_changed")
        if isinstance(meta_items, list) and meta_items:
            preview_limit = 5
            shown: List[str] = []
            for item in meta_items[:preview_limit]:
                if not isinstance(item, dict):
                    continue
                role = _sanitize_untrusted_text(item.get("role") or "file")
                path = _sanitize_untrusted_text(item.get("path") or "?")
                fields = item.get("changed_fields")
                field_list = (
                    ",".join(_sanitize_untrusted_text(f) for f in fields if isinstance(f, str))
                    if isinstance(fields, list)
                    else ""
                )
                suffix = f" ({field_list})" if field_list else ""
                shown.append(f"[{role}] {path}{suffix}")
            more = len(meta_items) - len(shown)
            tail = f" (+{more} more)" if more > 0 else ""
            df_rows.append((f"  ~ [METADATA ONLY] {len(meta_items)} file(s): {'; '.join(shown)}{tail}", "#f9e2af"))

        if df_rows:
            rows.append(("DATA FILES DELTAS:", "bold #cba6f7"))
            rows.extend(df_rows)
            rows.append(("", ""))

    contention = regression_deltas.get("contention")
    if isinstance(contention, dict) and contention.get("has_changes") is True:
        cont_rows: List[Tuple[str, str]] = []
        metrics = contention.get("metrics")
        if isinstance(metrics, list):
            for m in metrics:
                if not isinstance(m, dict):
                    continue
                old_v = m.get("old")
                new_v = m.get("new")
                delta = m.get("delta")
                changed = ((old_v is None) != (new_v is None)) or (
                    isinstance(delta, (int, float))
                    and not isinstance(delta, bool)
                    and abs(float(delta)) > 1e-9
                )
                if not changed:
                    continue
                label = _sanitize_untrusted_text(m.get("label") or m.get("metric") or "metric")
                unit = str(m.get("unit") or "")
                old_str = _fmt_metric_value(old_v, unit)
                new_str = _fmt_metric_value(new_v, unit)
                delta_parts: List[str] = []
                d_str = _fmt_metric_delta(delta, unit)
                if d_str:
                    delta_parts.append(d_str)
                pct = m.get("pct_change")
                if isinstance(pct, (int, float)) and not isinstance(pct, bool) and math.isfinite(pct):
                    delta_parts.append(f"{float(pct):+.1f}%")
                delta_str = f" ({', '.join(delta_parts)})" if delta_parts else ""
                caveat = " (node-wide, indicative only)" if m.get("indicative_only") is True else ""
                note = _sanitize_untrusted_text(m.get("note"))
                note_str = ""
                if note and not (m.get("indicative_only") is True and "indicative" in note.lower()):
                    note_str = f" [{note}]"
                cont_rows.append((f"  ~ {label}: {old_str} -> {new_str}{delta_str}{caveat}{note_str}", "#f9e2af"))

        shifts = contention.get("filesystem_shifts")
        if isinstance(shifts, list):
            for sh in shifts:
                if not isinstance(sh, dict):
                    continue
                loc = _sanitize_untrusted_text(sh.get("location") or "?")
                old_fs = _sanitize_untrusted_text(sh.get("old_fstype") or "unknown")
                new_fs = _sanitize_untrusted_text(sh.get("new_fstype") or "unknown")
                old_net = sh.get("old_is_network")
                new_net = sh.get("new_is_network")
                old_tag = " (network)" if old_net is True else (" (local)" if old_net is False else "")
                new_tag = " (network)" if new_net is True else (" (local)" if new_net is False else "")
                cont_rows.append((f"  ~ [FILESYSTEM] {loc}: {old_fs}{old_tag} -> {new_fs}{new_tag}", "#f9e2af"))

        highlights = contention.get("highlights")
        if isinstance(highlights, list):
            for h in highlights:
                clean_h = _sanitize_untrusted_text(h)
                if clean_h:
                    cont_rows.append((f"    * {clean_h}", "#cdd6f4"))

        if cont_rows:
            rows.append(("CONTENTION & RESOURCE DELTAS:", "bold #cba6f7"))
            rows.extend(cont_rows)
            rows.append(("", ""))

    return rows


class DiffView(Vertical):
    """Component to select, execute, and display semantic differences between two runs."""

    def __init__(self, output_dir: Optional[str] = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.output_dir = output_dir
        self._last_diff_state: Optional[
            Tuple[Dict[str, Any], Optional[List[str]], Optional[Dict[str, Any]]]
        ] = None
        self._diff_request_id: int = 0

    def compose(self) -> ComposeResult:
        with Vertical(classes="panel-card", id="diff-controls-card"):
            yield Label("SEMANTIC DIFF SETUP", classes="panel-card-title")
            with Horizontal(id="diff-dropdowns"):
                yield Select([], id="select-diff-a", prompt="Baseline Run A...")
                yield Select([], id="select-diff-b", prompt="Comparison Run B...")
            with Horizontal(id="diff-settings"):
                yield Select(
                    [
                        ("Basic", "basic"),
                        ("Standard (default)", "standard"),
                        ("Deep", "deep"),
                    ],
                    id="select-diff-depth",
                    value="standard",
                    prompt="Select Depth...",
                )
                yield Checkbox("Show Identical Keys", value=False, id="check-show-same")
            yield Static(
                Text(_DIFF_DEPTH_HINTS["standard"]),
                id="lbl-diff-depth-hint",
            )
            with Horizontal(id="diff-actions-row"):
                yield Button("Compare Runs", id="btn-execute-diff", variant="success")
                yield Button("Clear View", id="btn-clear-diff", variant="primary")
                yield Button("Wrap: OFF", id="btn-toggle-diff-wrap")

        yield Label("DIFFERENCE REPORT:", classes="info-label")
        yield RichLog(id="diff-output-area", max_lines=5000, classes="log-area")

    def on_select_changed(self, event: Select.Changed) -> None:
        """Update the concise depth hint when the diff depth selection changes."""
        if event.select.id != "select-diff-depth":
            return
        depth_key = (
            "standard"
            if _is_select_empty(event.value) or not event.value
            else str(event.value)
        )
        hint = _DIFF_DEPTH_HINTS.get(depth_key, _DIFF_DEPTH_HINTS["standard"])
        self.query_one("#lbl-diff-depth-hint", Static).update(Text(hint))

    def populate_dropdowns(self, runs: List[RunInfo]) -> None:
        """Populate Run A/B dropdowns with manifest-bearing runs and pre-select latest two."""
        select_a = self.query_one("#select-diff-a", Select)
        select_b = self.query_one("#select-diff-b", Select)

        # Only include runs that have a manifest.json file to compare.
        comparable = [r for r in runs if getattr(r, "has_manifest", False)]
        options = []
        for r in comparable:
            script_label = str(r.script) if r.script not in (None, "") else "unknown"
            run_id_label = (str(r.run_id) if r.run_id not in (None, "") else "unknown")[:8]
            options.append((Text(f"{script_label} ({run_id_label})"), str(r.run_dir)))
        option_values = {opt[1] for opt in options}

        prev_a = select_a.value
        prev_b = select_b.value

        select_a.set_options(options)
        select_b.set_options(options)

        valid_a = (not _is_select_empty(prev_a)) and prev_a in option_values
        valid_b = (not _is_select_empty(prev_b)) and prev_b in option_values

        if valid_a:
            select_a.value = prev_a
        if valid_b:
            select_b.value = prev_b

        # When both selections are empty/invalid and at least two comparable runs exist,
        # pre-select the two most recent comparable runs (older baseline A, newer B).
        if not valid_a and not valid_b and len(comparable) >= 2:
            select_a.value = str(comparable[1].run_dir)
            select_b.value = str(comparable[0].run_dir)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "btn-execute-diff":
            self.run_difference()
        elif event.button.id == "btn-clear-diff":
            self._diff_request_id += 1
            self._last_diff_state = None
            self.query_one("#diff-output-area", RichLog).clear()
        elif event.button.id == "btn-toggle-diff-wrap":
            output = self.query_one("#diff-output-area", RichLog)
            output.wrap = not output.wrap
            btn = self.query_one("#btn-toggle-diff-wrap", Button)
            btn.label = "Wrap: ON" if output.wrap else "Wrap: OFF"
            if self._last_diff_state is not None:
                diff_report, warnings, extensions = self._last_diff_state
                self.render_diff_report(
                    diff_report,
                    warnings=warnings,
                    extensions=extensions,
                )

    def run_difference(self) -> None:
        """Validate selections, paint loading status, and schedule semantic diff on the main loop."""
        self._diff_request_id += 1
        req_id = self._diff_request_id
        self._last_diff_state = None

        output = self.query_one("#diff-output-area", RichLog)
        output.clear()

        run_dir_a = self.query_one("#select-diff-a", Select).value
        run_dir_b = self.query_one("#select-diff-b", Select).value

        if _is_select_empty(run_dir_a) or _is_select_empty(run_dir_b) or not run_dir_a or not run_dir_b:
            self.app.notify("Please select both Run A and Run B to compare.", severity="error")
            output.write("Error: Select baseline and comparison runs.")
            return

        if run_dir_a == run_dir_b:
            self.app.notify("Selected the same run for both parameters.", severity="warning")
            output.write("Warning: Cannot compare a run against itself.")
            return

        # Prepare paths
        run_dir_a_str = str(run_dir_a)
        run_dir_b_str = str(run_dir_b)
        path_a = Path(run_dir_a_str) / "manifest.json"
        path_b = Path(run_dir_b_str) / "manifest.json"

        if not path_a.exists():
            output.write(f"Error: Manifest A not found at {path_a}")
            return
        if not path_b.exists():
            output.write(f"Error: Manifest B not found at {path_b}")
            return

        depth_val = self.query_one("#select-diff-depth", Select).value
        depth = "standard" if _is_select_empty(depth_val) or not depth_val else str(depth_val)
        show_same = bool(self.query_one("#check-show-same", Checkbox).value)

        output.write("Computing semantic difference...")
        self.call_after_refresh(
            self._execute_difference,
            req_id,
            run_dir_a_str,
            run_dir_b_str,
            depth,
            show_same,
        )

    def _execute_difference(
        self,
        req_id: int,
        run_dir_a: str,
        run_dir_b: str,
        depth: str,
        show_same: bool,
    ) -> None:
        """Hydrate manifests, perform semantic comparison, and render the diff report."""
        if not self.is_mounted or req_id != self._diff_request_id:
            return

        output = self.query_one("#diff-output-area", RichLog)
        path_a = Path(run_dir_a) / "manifest.json"
        path_b = Path(run_dir_b) / "manifest.json"

        try:
            # Load manifests
            with open(path_a, "r", encoding="utf-8") as f:
                manifest_a = json.load(f)
            with open(path_b, "r", encoding="utf-8") as f:
                manifest_b = json.load(f)

            # Hydrate manifests (HPC parent merge)
            manifest_a, warn_a = hydrate_manifest(str(path_a), manifest_a)
            manifest_b, warn_b = hydrate_manifest(str(path_b), manifest_b)

            warnings = list(warn_a or []) + list(warn_b or [])

            conf = resolve_config().get("diff", {})
            if depth == "basic":
                ignores = conf.get("ignore_basic", [])
            elif depth == "standard":
                ignores = conf.get("ignore_standard", [])
            else:
                ignores = conf.get("ignore_deep", [])

            # Compare
            diff_report = compare_manifests(
                manifest_a, manifest_b, ignores, show_same=show_same, depth=depth
            )

            # Compute regression deltas defensively so manifest diffs still render on error
            extensions: Optional[Dict[str, Any]] = None
            try:
                extensions = build_regression_deltas(
                    manifest_a,
                    manifest_b,
                    run_dir_a=Path(run_dir_a),
                    run_dir_b=Path(run_dir_b),
                    include_git_diff=False,
                )
            except Exception:
                extensions = None

            if not self.is_mounted or req_id != self._diff_request_id:
                return

            # Format and render
            self.render_diff_report(
                diff_report,
                warnings=warnings,
                extensions=extensions,
            )

        except Exception as e:
            if self.is_mounted and req_id == self._diff_request_id:
                output.write(f"Error computing diff: {e}")

    def render_diff_report(
        self,
        diff_report: Dict[str, Any],
        warnings: Optional[List[str]] = None,
        extensions: Optional[Dict[str, Any]] = None,
        regression_deltas: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Render difference report to the RichLog area using Textual colors."""
        deltas = extensions if extensions is not None else regression_deltas
        self._last_diff_state = (
            diff_report,
            list(warnings) if warnings is not None else None,
            deltas,
        )
        output = self.query_one("#diff-output-area", RichLog)
        output.clear()

        for w in warnings or []:
            output.write(Text(f"[Warning] {w}", style="#f9e2af"))

        def _fmt_val(val: Any) -> str:
            return json.dumps(val, indent=2) if isinstance(val, (dict, list)) else str(val)

        output.write(Text("=== PUBRUN SEMANTIC DIFFERENCE ===", style="bold #cba6f7"))
        output.write("")

        # ADDED (Green)
        added = diff_report.get("added", {})
        if added:
            output.write(Text("ADDED KEYS (+):", style="bold #a6e3a1"))
            for k, v in sorted(added.items()):
                t = Text(f"  + {k}: ", style="#a6e3a1")
                t.append(_fmt_val(v), style="#cdd6f4")
                output.write(t)
            output.write("")

        # REMOVED (Red)
        removed = diff_report.get("removed", {})
        if removed:
            output.write(Text("REMOVED KEYS (-):", style="bold #f38ba8"))
            for k, v in sorted(removed.items()):
                t = Text(f"  - {k}: ", style="#f38ba8")
                t.append(_fmt_val(v), style="#cdd6f4")
                output.write(t)
            output.write("")

        # MODIFIED (Yellow)
        modified = diff_report.get("modified", {})
        if modified:
            output.write(Text("MODIFIED KEYS (~):", style="bold #f9e2af"))
            for k, mod in sorted(modified.items()):
                output.write(Text(f"  ~ {k}:", style="#f9e2af"))
                mod_type = mod.get("type")
                if mod_type == "path_split":
                    for p_add in mod.get("added", []):
                        output.write(Text(f"      + {p_add}", style="#a6e3a1"))
                    for p_sub in mod.get("removed", []):
                        output.write(Text(f"      - {p_sub}", style="#f38ba8"))
                    if mod.get("order_changed") or (not mod.get("added") and not mod.get("removed")):
                        output.write(Text("      ~ [ORDER CHANGED]", style="#f9e2af"))
                        if "old" in mod and "new" in mod:
                            output.write(Text(f"      - {_fmt_val(mod.get('old', ''))}", style="#f38ba8"))
                            output.write(Text(f"      + {_fmt_val(mod.get('new', ''))}", style="#a6e3a1"))
                elif mod_type == "list_diff":
                    for item in mod.get("removed", []):
                        output.write(Text(f"      - {_fmt_val(item)}", style="#f38ba8"))
                    for item in mod.get("added", []):
                        output.write(Text(f"      + {_fmt_val(item)}", style="#a6e3a1"))
                    if mod.get("order_changed"):
                        output.write(Text("      ~ [ORDER CHANGED]", style="#f9e2af"))
                else:
                    old_str = _fmt_val(mod.get("old", ""))
                    new_str = _fmt_val(mod.get("new", ""))
                    output.write(Text(f"      - Old: {old_str}", style="#f38ba8"))
                    output.write(Text(f"      + New: {new_str}", style="#a6e3a1"))
                note = mod.get("note")
                if note:
                    output.write(Text(f"      ! Note: {note}", style="#f9e2af"))
            output.write("")

        # REGRESSION DELTAS (phase_timing, data_files, contention)
        reg_lines = _format_regression_delta_lines(deltas)
        if reg_lines:
            for line_text, style in reg_lines:
                if not line_text:
                    output.write("")
                elif style:
                    output.write(Text(line_text, style=style))
                else:
                    output.write(Text(line_text))

        # SAME (Dim/Unchanged)
        same = diff_report.get("same", {})
        if same:
            output.write(Text("UNCHANGED KEYS (=):", style="bold #a6adc8"))
            for k, v in sorted(same.items()):
                t = Text(f"  = {k}: ", style="#a6adc8")
                t.append(_fmt_val(v), style="#cdd6f4")
                output.write(t)

        # Summarize if nothing changed
        if not added and not removed and not modified and not reg_lines:
            output.write("No differences detected between the selected runs.")
