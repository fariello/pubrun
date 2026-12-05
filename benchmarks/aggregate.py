#!/usr/bin/env python3
"""Aggregate pubrun benchmark result JSONs into a CSV and a Markdown summary.

Stdlib-only. Merges one or more result files (see ``harness.py``) into:
  - a tidy CSV (one row per machine x scenario), and
  - a Markdown table of overhead relative to each group's baseline.

Overhead is computed within a group against that group's baseline scenario:
  startup  -> baseline-noop
  feature  -> feature-baseline
  hotpath  -> the matching *-baseline scenario (open/print)

Usage:
    python benchmarks/aggregate.py benchmarks/results/*.json
    python benchmarks/aggregate.py results/*.json --csv out.csv --md out.md
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import math
import re
import statistics
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent

_CSV_FIELDS = (
    "machine",
    "pubrun_version",
    "pubrun_commit",
    "generated_utc",
    "group",
    "scenario",
    "mode",
    "workload",
    "median_ms",
    "p95_ms",
    "stdev_ms",
    "n",
    "vs_baseline",
    "overhead_ms",
    "overhead_pct",
)

_HEX_COMMIT_RE = re.compile(r"^[0-9a-fA-F]{9,64}$")


def _reject_non_finite_constant(token: str) -> None:
    """Reject non-standard JSON constants (NaN, Infinity, -Infinity)."""
    raise ValueError(f"non-finite JSON constant not allowed: {token}")


def _finite_round(value, ndigits: int):
    """Return round(value, ndigits) when value and rounded result are finite, else None."""
    if value is None:
        return None
    try:
        if not math.isfinite(value):
            return None
        rounded = round(value, ndigits)
        return rounded if math.isfinite(rounded) else None
    except (OverflowError, TypeError, ValueError):
        return None


def _stats(samples: list) -> dict:
    """Recompute summary stats from raw timings. Mirrors ``harness._stats`` so that a schema/5
    result (which stores NO derived stats) aggregates IDENTICALLY to the equivalent schema/4
    file (which stored them). Kept as a small local copy: benchmarks/ is not a package and
    aggregate.py must stay stdlib-only + independently runnable."""
    s = sorted(samples)
    n = len(s)

    def _pct(p: float):
        if not s:
            return 0.0
        idx = min(n - 1, int(round(p * (n - 1))))
        return s[idx]

    def _safe(fn):
        try:
            val = fn()
        except (OverflowError, ValueError, statistics.StatisticsError):
            return None
        return _num(val)

    return {
        "n": n,
        "min_s": _num(s[0]) if s else None,
        "median_s": _safe(lambda: statistics.median(s)) if s else None,
        "mean_s": _safe(lambda: statistics.fmean(s)) if s else None,
        "p95_s": _num(_pct(0.95)) if s else None,
        "max_s": _num(s[-1]) if s else None,
        "stdev_s": _safe(lambda: statistics.pstdev(s)) if n > 1 else 0.0,
    }


def _scenarios_view(run: dict) -> dict:
    """Return a {name: entry} view with group/mode/workload + derived stats, regardless of the
    result schema version.

    - schema/5: read the static descriptors from ``scenario_defs`` and RECOMPUTE stats from the
      LAST measured pass's timings (matching the old last-pass alias behavior). Skipped
      scenarios (present in a pass's ``skipped`` map, absent from ``timings``) are marked.
    - schema/4 (or older with a top-level ``scenarios``): use the stored last-pass alias with
      its stored stats verbatim.
    """
    schema = run.get("schema")
    if isinstance(schema, str) and schema.endswith("/5"):
        defs = _as_dict(run.get("scenario_defs"))
        passes = run.get("pass_results")
        passes = passes if isinstance(passes, list) else []
        last = _as_dict(passes[-1]) if passes else {}
        timings = _as_dict(last.get("timings"))
        skipped = _as_dict(last.get("skipped"))
        view: dict = {}
        for name, d in defs.items():
            if not isinstance(d, dict):
                continue
            entry = {"group": _group_label(d.get("group")), "mode": d.get("mode"),
                     "workload": d.get("workload")}
            if name in skipped:
                entry["skipped"] = skipped[name]
            elif isinstance(timings.get(name), list):
                samples = [t for t in timings[name] if _num(t) is not None]
                entry.update(_stats(samples))
            view[name] = entry
        return view
    # schema/4 (and older schema/1 top-level alias): the stored last-pass scenarios map.
    scns = _as_dict(run.get("scenarios"))
    return {name: s for name, s in scns.items() if isinstance(s, dict)}


def _as_dict(value) -> dict:
    """Return value when it is a dict, else an empty dict (corpus entries are untrusted)."""
    return value if isinstance(value, dict) else {}


def _group_label(value) -> str:
    """Normalize a scenario group to a string; a missing/null/non-string group becomes "?"."""
    return value if isinstance(value, str) and value else "?"


def _text_or_none(value) -> str | None:
    """Return a stripped string when value is a non-empty string, else None."""
    if isinstance(value, str):
        stripped = value.strip()
        if stripped:
            return stripped
    return None


def _pubrun_commit(run: dict) -> str | None:
    """Return the pubrun commit for a run, preferring machine.pubrun_commit over git_commit."""
    machine = _as_dict(run.get("machine"))
    return _text_or_none(machine.get("pubrun_commit")) or _text_or_none(run.get("git_commit"))


def _short_commit(commit: str | None) -> str:
    """Return an 8-character prefix for long hex SHAs, or the commit string (or '-') as-is."""
    text = _text_or_none(commit)
    if text is None:
        return "-"
    if _HEX_COMMIT_RE.match(text):
        return text[:8]
    return text

# Which baseline scenario each scenario is compared against.
_GROUP_BASELINE = {
    "startup": "baseline-noop",
    "feature": "feature-baseline",
}
# hotpath scenarios pair explicitly (scenario -> baseline)
_HOTPATH_BASELINE = {
    # Legacy pairing, kept so older committed results still aggregate.
    "hotpath-open-pubrun": "hotpath-open-baseline",
    # File provenance: stat-only versus full hashing.
    "hotpath-open-stat": "hotpath-open-baseline",
    "hotpath-open-hash-stream": "hotpath-open-baseline",
    "hotpath-open-hash-fallback": "hotpath-open-baseline",
    "hotpath-register-stat": "hotpath-open-baseline",
    "hotpath-register-hash": "hotpath-open-baseline",
    "hotpath-print-tee": "hotpath-print-baseline",
}


def _load(paths: list[str]) -> list[dict]:
    runs = []
    for p in paths:
        try:
            doc = json.loads(
                Path(p).read_text(encoding="utf-8"),
                parse_constant=_reject_non_finite_constant,
            )
        except Exception as e:
            print(f"warning: skipping {p}: {e}", file=sys.stderr)
            continue
        if not isinstance(doc, dict):
            print(f"warning: skipping {p}: top-level JSON is not an object", file=sys.stderr)
            continue
        runs.append(doc)
    return runs


def _machine_label(run: dict) -> str:
    m = _as_dict(run.get("machine"))
    cpu = _as_dict(_as_dict(m.get("hardware")).get("cpu"))
    os_name = _as_dict(m.get("host")).get("os_name")
    model = cpu.get("model")
    cores = cpu.get("logical_cores")
    return (f"{'?' if os_name is None else os_name}/{'?' if model is None else model}/"
            f"{'?' if cores is None else cores}c")


def _baseline_for(name: str, group: str) -> str | None:
    if name in _HOTPATH_BASELINE:
        return _HOTPATH_BASELINE[name]
    return _GROUP_BASELINE.get(group)


def build_rows(runs: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for run in runs:
        label = _machine_label(run)
        machine = _as_dict(run.get("machine"))
        pubrun_version = _text_or_none(machine.get("pubrun_version"))
        pubrun_commit = _pubrun_commit(run)
        generated_utc = _text_or_none(run.get("generated_utc"))
        scns = _scenarios_view(run)
        for name, s in scns.items():
            if s.get("skipped"):
                continue
            group = _group_label(s.get("group"))
            base_name = _baseline_for(name, group)
            base = _as_dict(scns.get(base_name)) if base_name else {}
            med = _num(s.get("median_s"))
            p95 = _num(s.get("p95_s"))
            stdev = _num(s.get("stdev_s"))
            base_med = _num(base.get("median_s"))
            overhead_ms = None
            overhead_pct = None
            if med is not None and base_med is not None and base_name != name:
                try:
                    raw_overhead_ms = (med - base_med) * 1000.0
                except OverflowError:
                    raw_overhead_ms = float("inf")
                overhead_ms = _finite_round(raw_overhead_ms, 2)
                if base_med > 0:
                    try:
                        raw_overhead_pct = (med - base_med) / base_med * 100.0
                    except OverflowError:
                        raw_overhead_pct = float("inf")
                    overhead_pct = _finite_round(raw_overhead_pct, 1)
            median_ms = None
            if med is not None:
                try:
                    median_ms = _finite_round(med * 1000, 2)
                except OverflowError:
                    median_ms = None
            p95_ms = None
            if p95 is not None:
                try:
                    p95_ms = _finite_round(p95 * 1000, 2)
                except OverflowError:
                    p95_ms = None
            stdev_ms = None
            if stdev is not None:
                try:
                    stdev_ms = _finite_round(stdev * 1000, 2)
                except OverflowError:
                    stdev_ms = None
            rows.append({
                "machine": label,
                "pubrun_version": pubrun_version,
                "pubrun_commit": pubrun_commit,
                "generated_utc": generated_utc,
                "group": group,
                "scenario": name,
                "mode": s.get("mode"),
                "workload": s.get("workload"),
                "median_ms": median_ms,
                "p95_ms": p95_ms,
                "stdev_ms": stdev_ms,
                "n": s.get("n"),
                "vs_baseline": base_name if base_name != name else "",
                "overhead_ms": overhead_ms,
                "overhead_pct": overhead_pct,
            })
    return rows


def _num(value):
    """Return value when it is a finite real number (not bool), else None."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            if math.isfinite(value):
                return value
        except OverflowError:
            return None
    return None


def _sanitize_csv_cell(value):
    """Neutralize spreadsheet formula injection on untrusted string cells."""
    if isinstance(value, str) and value and value[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def _sanitize_md_cell(value) -> str:
    """Sanitize untrusted values before interpolating into Markdown tables/lists."""
    s = str(value)
    s = "".join(" " if (ord(ch) < 32 or ord(ch) == 127) else ch for ch in s)
    for src, dst in (("\\", "\\\\"), ("|", "\\|"), ("`", "\\`"), ("[", "\\["), ("]", "\\]"), ("<", "&lt;"), (">", "&gt;")):
        s = s.replace(src, dst)
    return s.strip()


def write_csv(rows: list[dict], path: Path) -> None:
    fields = list(rows[0].keys()) if rows else list(_CSV_FIELDS)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in rows:
            w.writerow({k: _sanitize_csv_cell(v) for k, v in row.items()})


def write_markdown(rows: list[dict], path: Path) -> None:
    lines = ["# pubrun overhead summary", ""]
    machines = sorted({str(r["machine"]) for r in rows})
    lines.append(f"Machines aggregated: {len(machines)}")
    for mlabel in machines:
        lines.append(f"- `{_sanitize_md_cell(mlabel)}`")
    lines.append("")
    versions = sorted({
        (
            _text_or_none(r.get("pubrun_version")) or "?",
            _short_commit(r.get("pubrun_commit")),
        )
        for r in rows
    })
    lines.append(f"Versions aggregated: {len(versions)}")
    for ver, commit in versions:
        if commit != "-":
            lines.append(f"- `{_sanitize_md_cell(ver)}` (`{_sanitize_md_cell(commit)}`)")
        else:
            lines.append(f"- `{_sanitize_md_cell(ver)}`")
    lines.append("")
    lines.append("Overhead is median wall time relative to the group baseline "
                 "(a fresh Python process with no pubrun / no features).")
    lines.append("")
    lines.append(
        "| Machine | Version | Commit | Group | Scenario | Median (ms) | p95 (ms) | "
        "vs baseline | Overhead (ms) | Overhead (%) |"
    )
    lines.append("|---|---|---|---|---|---:|---:|---|---:|---:|")
    for r in sorted(
        rows,
        key=lambda x: (
            str(x.get("machine") or ""),
            str(x.get("group") or ""),
            str(x.get("scenario") or ""),
            str(x.get("pubrun_version") or ""),
            str(x.get("pubrun_commit") or ""),
            str(x.get("generated_utc") or ""),
        ),
    ):
        ver_cell = _sanitize_md_cell(_text_or_none(r.get("pubrun_version")) or "-")
        commit_cell = _sanitize_md_cell(_short_commit(r.get("pubrun_commit")))
        lines.append(
            f"| {_sanitize_md_cell(r['machine'])} | {ver_cell} | {commit_cell} | "
            f"{_sanitize_md_cell(r['group'])} | {_sanitize_md_cell(r['scenario'])} | "
            f"{'-' if r['median_ms'] is None else _sanitize_md_cell(r['median_ms'])} | "
            f"{'-' if r['p95_ms'] is None else _sanitize_md_cell(r['p95_ms'])} | "
            f"{_sanitize_md_cell(r['vs_baseline'] or '-')} | "
            f"{'-' if r['overhead_ms'] is None else _sanitize_md_cell(r['overhead_ms'])} | "
            f"{'-' if r['overhead_pct'] is None else _sanitize_md_cell(r['overhead_pct'])} |"
        )
    lines.append("")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Aggregate pubrun benchmark results.")
    ap.add_argument("inputs", nargs="+", help="Result JSON files or globs.")
    ap.add_argument("--csv", default=str(_HERE / "results" / "summary.csv"))
    ap.add_argument("--md", default=str(_HERE / "results" / "summary.md"))
    args = ap.parse_args()

    paths: list[str] = []
    for pat in args.inputs:
        expanded = glob.glob(pat)
        paths.extend(expanded if expanded else [pat])
    runs = _load(paths)
    if not runs:
        print("No valid result files found.", file=sys.stderr)
        sys.exit(1)

    rows = build_rows(runs)
    write_csv(rows, Path(args.csv))
    write_markdown(rows, Path(args.md))
    print(f"Aggregated {len(runs)} run(s), {len(rows)} rows -> {args.csv}, {args.md}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
