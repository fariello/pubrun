"""Resource-usage view for the TUI: CPU / memory over a run's lifecycle.

Reuses the same per-sample series (`events.jsonl`) and peak/avg/min digest that `pubrun res`
renders on the CLI, so the numbers are identical, and also surfaces populated
``manifest.resources`` summary fields alongside samples or as a fallback when
``events.jsonl`` has no samples.
"""
from __future__ import annotations
import json
import math
import os
import stat
from pathlib import Path
from typing import Any, Dict, List, Optional

from textual.app import ComposeResult
from textual.containers import ScrollableContainer, Vertical
from textual.widgets import Static
from rich.text import Text

from pubrun.status import RunInfo, _format_bytes

MAX_EVENTS_BYTES = 2 * 1024 * 1024  # 2 MiB tail window (matches viewer.MAX_LOG_BYTES)
_MAX_EVENT_LINE_BYTES = 262_144  # 256 KiB line cap (matches regression._MAX_EVENT_LINE_BYTES)


def _as_finite_float(val: Any) -> Optional[float]:
    if isinstance(val, (int, float)) and not isinstance(val, bool) and math.isfinite(val):
        return float(val)
    return None


def _as_dict(val: Any) -> Dict[str, Any]:
    return val if isinstance(val, dict) else {}


def _format_manifest_resources_summary(resources: Any) -> List[str]:
    """Extract human-readable summary lines from ``manifest['resources']``."""
    if not isinstance(resources, dict):
        return []

    lines: List[str] = []

    peak_rss = _as_finite_float(resources.get("peak_rss_bytes"))
    if peak_rss is not None:
        lines.append(f"  Peak RSS:      {_format_bytes(int(peak_rss))}")

    peak_cpu = _as_finite_float(resources.get("peak_cpu_percent"))
    if peak_cpu is not None:
        lines.append(f"  Peak CPU:      {peak_cpu:.1f}%")

    sysmem = _as_dict(resources.get("system_memory"))
    if sysmem:
        start = _as_dict(sysmem.get("start"))
        worst = _as_dict(sysmem.get("min_available"))
        avail = _as_finite_float(start.get("available_bytes"))
        total = _as_finite_float(start.get("total_bytes"))
        if avail is not None and total is not None and total > 0:
            lines.append(
                f"  System RAM:    {_format_bytes(int(avail))} available of "
                f"{_format_bytes(int(total))} at start"
            )
        worst_avail = _as_finite_float(worst.get("available_bytes"))
        if worst_avail is not None:
            lines.append(f"  Min Avail RAM: {_format_bytes(int(worst_avail))} (lowest during run)")

    load = _as_dict(resources.get("load_average"))
    if load:
        start_dict = _as_dict(load.get("start"))
        start_1m = _as_finite_float(start_dict.get("1min"))
        max_1m = _as_finite_float(load.get("max_1min"))
        parts: List[str] = []
        if start_1m is not None:
            parts.append(f"{start_1m:.2f} at start")
        if max_1m is not None:
            parts.append(f"{max_1m:.2f} peak (1-min)")
        if parts:
            lines.append(f"  Load Average:  {', '.join(parts)}")

    raw_iowait = resources.get("system_iowait_pct")
    if isinstance(raw_iowait, dict):
        mx = _as_finite_float(raw_iowait.get("max"))
        if mx is not None:
            lines.append(f"  Node iowait:   {mx}% peak (node-wide, indicative only)")
    else:
        iowait_val = _as_finite_float(raw_iowait)
        if iowait_val is not None:
            lines.append(f"  Node iowait:   {iowait_val}% (node-wide, indicative only)")

    io_counters = _as_dict(resources.get("io_counters"))
    if io_counters:
        delta = _as_dict(io_counters.get("delta"))
        rb = _as_finite_float(delta.get("read_bytes"))
        wb = _as_finite_float(delta.get("write_bytes"))
        rc = _as_finite_float(delta.get("rchar"))
        wc = _as_finite_float(delta.get("wchar"))
        if rb is not None or wb is not None:
            rb_val = int(rb) if rb is not None else 0
            wb_val = int(wb) if wb is not None else 0
            lines.append(
                f"  Disk I/O:      read {_format_bytes(rb_val)}, "
                f"wrote {_format_bytes(wb_val)} (storage layer)"
            )
        if rc is not None or wc is not None:
            rc_val = int(rc) if rc is not None else 0
            wc_val = int(wc) if wc is not None else 0
            lines.append(
                f"  Logical I/O:   read {_format_bytes(rc_val)}, "
                f"wrote {_format_bytes(wc_val)} (incl. cache)"
            )

    return lines


def _read_bounded_resource_series(
    events_path: Path,
    max_bytes: int = MAX_EVENTS_BYTES,
    max_line_bytes: int = _MAX_EVENT_LINE_BYTES,
) -> Dict[str, List[Any]]:
    """Read ``resource_sample`` records from at most the final ``max_bytes`` of ``events_path``.

    Skips any single line exceeding ``max_line_bytes`` without buffering it into memory and
    returns the same dictionary shape as ``pubrun.report.diagnostics.read_resource_series``.
    """
    out: Dict[str, List[Any]] = {
        "timestamps": [],
        "rss": [],
        "cpu": [],
        "tree_rss": [],
        "tree_cpu": [],
        "tree_rss_aligned": [],
        "tree_cpu_aligned": [],
    }
    cap_bytes = max(1, int(max_bytes))
    cap_line = max(1, int(max_line_bytes))
    with open(events_path, "rb") as ef:
        ef.seek(0, os.SEEK_END)
        file_size = ef.tell()
        start_pos = max(0, file_size - cap_bytes)
        ef.seek(start_pos)
        remaining = file_size - start_pos

        if start_pos > 0:
            # Discard the potentially partial leading line within the remaining byte budget.
            while remaining > 0:
                chunk = ef.readline(min(cap_line + 1, remaining))
                if not chunk:
                    remaining = 0
                    break
                remaining -= len(chunk)
                if chunk.endswith(b"\n"):
                    break

        while remaining > 0:
            raw = ef.readline(min(cap_line + 1, remaining))
            if not raw:
                break
            remaining -= len(raw)
            if len(raw) > cap_line:
                if not raw.endswith(b"\n"):
                    while remaining > 0:
                        more = ef.readline(min(cap_line, remaining))
                        if not more:
                            remaining = 0
                            break
                        remaining -= len(more)
                        if more.endswith(b"\n"):
                            break
                continue
            line = raw.decode("utf-8", errors="replace")
            if '"resource_sample"' not in line:
                continue
            try:
                event = json.loads(line)
                if not isinstance(event, dict) or event.get("type") != "resource_sample":
                    continue
                payload = event.get("payload")
                if not isinstance(payload, dict):
                    continue
                ts = _as_finite_float(event.get("timestamp_utc"))
                rss = _as_finite_float(payload.get("rss_bytes"))
                cpu = _as_finite_float(payload.get("cpu_percent"))
                if ts is None or rss is None or cpu is None:
                    continue
                out["timestamps"].append(ts)
                out["rss"].append(rss)
                out["cpu"].append(cpu)
                tree_rss = _as_finite_float(payload.get("tree_rss_bytes"))
                out["tree_rss_aligned"].append(tree_rss)
                if tree_rss is not None:
                    out["tree_rss"].append(tree_rss)
                tree_cpu = _as_finite_float(payload.get("tree_cpu_percent"))
                out["tree_cpu_aligned"].append(tree_cpu)
                if tree_cpu is not None:
                    out["tree_cpu"].append(tree_cpu)
            except Exception:
                continue
    return out


class RunResourcesView(Vertical):
    """Displays CPU/memory usage (summary + sparklines) for the selected run."""

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.run_info: Optional[RunInfo] = None

    def compose(self) -> ComposeResult:
        yield ScrollableContainer(
            Static(
                Text("Select a run to view its CPU and memory usage."),
                id="resources-body",
                markup=False,
            )
        )

    def clear(self) -> None:
        """Reset the resources view to its empty no-run state."""
        self.run_info = None
        self.query_one("#resources-body", Static).update(
            Text("Select a run to view its CPU and memory usage.")
        )

    def display_run(self, run_info: Optional[RunInfo]) -> None:
        """Render the resource digest and manifest summary for ``run_info`` (never raises)."""
        if run_info is None:
            self.clear()
            return
        self.run_info = run_info
        body = self.query_one("#resources-body", Static)
        try:
            from pubrun.report.diagnostics import format_resource_digest, read_resource_series

            run_dir = Path(run_info.run_dir)
            events = run_dir / "events.jsonl"
            series: Optional[Dict[str, Any]] = None
            has_samples = False
            truncated = False
            file_size = 0

            # Check symlink BEFORE exists() so both valid and dangling symlinks are caught.
            if events.is_symlink():
                body.update(Text("Refusing to read symlinked events.jsonl."))
                return

            events_present = events.exists()
            if events_present:
                st = events.lstat()
                if not stat.S_ISREG(st.st_mode):
                    body.update(Text("Refusing to read non-regular events.jsonl."))
                    return
                if events.resolve().parent != run_dir.resolve():
                    body.update(
                        Text("Refusing to read events.jsonl outside the run directory.")
                    )
                    return

                file_size = st.st_size
                if file_size <= MAX_EVENTS_BYTES:
                    series = read_resource_series(events)
                else:
                    series = _read_bounded_resource_series(
                        events,
                        max_bytes=MAX_EVENTS_BYTES,
                        max_line_bytes=_MAX_EVENT_LINE_BYTES,
                    )
                    truncated = True
                has_samples = bool(series and series.get("timestamps"))

            manifest = run_info.manifest if run_info.manifest is not None else run_info.load_manifest()
            resources = manifest.get("resources") if isinstance(manifest, dict) else None
            summary_lines = _format_manifest_resources_summary(resources)

            truncation_prefix = (
                f"[Truncated: showing resource samples from final {_format_bytes(MAX_EVENTS_BYTES)} "
                f"of {_format_bytes(file_size)} events.jsonl]\n"
                if truncated
                else ""
            )

            if has_samples and series is not None:
                digest = format_resource_digest(series)
                if summary_lines:
                    body.update(
                        Text(
                            truncation_prefix
                            + digest
                            + "\n\nManifest Resource Summary:\n"
                            + "\n".join(summary_lines)
                        )
                    )
                else:
                    body.update(Text(truncation_prefix + digest))
                return

            if summary_lines:
                body.update(
                    Text(
                        truncation_prefix
                        + "Manifest Resource Summary (no per-sample timeline in events.jsonl):\n"
                        + "\n".join(summary_lines)
                    )
                )
                return

            if not events_present:
                body.update(
                    Text(
                        "No resource samples recorded for this run "
                        "(no events.jsonl; the run was very short or resource capture was off)."
                    )
                )
            else:
                body.update(
                    Text(truncation_prefix + format_resource_digest(series or {"timestamps": []}))
                )
        except Exception as e:  # a rendering hiccup must never crash the TUI
            body.update(Text(f"Could not render resource usage: {type(e).__name__}: {e}"))
