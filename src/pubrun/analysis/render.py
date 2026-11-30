"""
Diff report rendering -- plain-text ANSI output (git-style).
"""
import collections
import json
import math
import re
import sys
from typing import Any, Dict, Iterable, List, Optional, TextIO, Tuple

from pubrun.analysis.diff import _tag as _tag
from pubrun.report.output import use_color as _output_use_color

_ANSI_SGR_RE = re.compile(r"\x1b\[[0-9;]*m")
_ANSI_ANY_ESC_RE = re.compile(
    r"\x1b(?:\[[0-9;?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\)|[@-Z\\-_])"
)
_LINE_SPLIT_RE = re.compile(r"\r\n|\r|\n")


class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    DIM = '\033[2m'
    BOLD = '\033[1m'
    RESET = '\033[0m'


def _can_encode(text: str, stream: Optional[TextIO] = None) -> bool:
    target = stream if stream is not None else sys.stdout
    encoding = getattr(target, "encoding", None) or "utf-8"
    try:
        text.encode(encoding)
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def _format_array_diff(
    elements: list,
    is_new_list: bool,
    added_set: Iterable[Any],
    removed_set: Iterable[Any],
    common_a: list,
    common_b: list,
    use_color: bool
) -> str:
    """Format an array/list of simple types with color coding for additions, removals, and rearrangements."""
    grn = Colors.BOLD + Colors.GREEN if use_color else ""
    red = Colors.BOLD + Colors.RED if use_color else ""
    yel = Colors.BOLD + Colors.YELLOW if use_color else ""
    rst = Colors.RESET if use_color else ""

    # Compare by a type-tagged key so bool/int do not alias (True == 1, False == 0)
    # and NaN == NaN. Track common elements as multisets keyed by (tag, occurrence_idx)
    # so duplicate occurrences match diff.py without false rearrangement markers.
    pos_a: Dict[Tuple[Any, int], int] = {}
    seen_a: Dict[Any, int] = {}
    for idx, x in enumerate(common_a):
        t = _tag(x)
        occ = seen_a.get(t, 0)
        pos_a[(t, occ)] = idx
        seen_a[t] = occ + 1

    pos_b: Dict[Tuple[Any, int], int] = {}
    seen_b: Dict[Any, int] = {}
    for idx, x in enumerate(common_b):
        t = _tag(x)
        occ = seen_b.get(t, 0)
        pos_b[(t, occ)] = idx
        seen_b[t] = occ + 1

    def _moved(t: Any, occ: int) -> bool:
        ia = pos_a.get((t, occ))
        if ia is None:
            return False
        ib = pos_b.get((t, occ))
        return ib is not None and ia != ib

    common_budget = collections.Counter(_tag(x) for x in (common_b if is_new_list else common_a))
    delta_budget = collections.Counter(_tag(x) for x in (added_set if is_new_list else removed_set))
    common_occ: Dict[Any, int] = {}

    parts = []
    for x in elements:
        x_repr = repr(x)
        t = _tag(x)
        if common_budget[t] > 0:
            common_budget[t] -= 1
            occ = common_occ.get(t, 0)
            common_occ[t] = occ + 1
            if _moved(t, occ):
                parts.append(f"{yel}~{x_repr}{rst}")
            else:
                parts.append(x_repr)
        elif delta_budget[t] > 0:
            delta_budget[t] -= 1
            if is_new_list:
                parts.append(f"{grn}+{x_repr}{rst}")
            else:
                parts.append(f"{red}-{x_repr}{rst}")
        else:
            parts.append(x_repr)

    return "[" + ", ".join(parts) + "]"


def _has_color(no_color_flag: bool, stream: Optional[TextIO] = None) -> bool:
    """Determine if color output should be used."""
    return _output_use_color(stream if stream is not None else sys.stdout, force_no_color=no_color_flag)


def _truncate_ansi_aware(text: str, max_length: int) -> str:
    """Truncate *text* to *max_length* visible characters without splitting ANSI SGR sequences."""
    limit = max(0, max_length)
    if "\x1b" not in text:
        if len(text) > limit:
            return text[:limit] + " ... [TRUNCATED]"
        return text

    parts: List[str] = []
    visible = 0
    pos = 0
    truncated = False
    has_sgr = False

    for match in _ANSI_SGR_RE.finditer(text):
        start, end = match.span()
        if start > pos:
            chunk = text[pos:start]
            remaining = limit - visible
            if len(chunk) > remaining:
                if remaining > 0:
                    parts.append(chunk[:remaining])
                visible = limit
                truncated = True
                break
            parts.append(chunk)
            visible += len(chunk)
        seq = match.group(0)
        if visible < limit or seq == Colors.RESET:
            parts.append(seq)
            has_sgr = True
        pos = end

    if not truncated and pos < len(text):
        chunk = text[pos:]
        remaining = limit - visible
        if len(chunk) > remaining:
            if remaining > 0:
                parts.append(chunk[:remaining])
            truncated = True
        else:
            parts.append(chunk)

    if not truncated:
        return text

    prefix = "".join(parts)
    if has_sgr and not prefix.endswith(Colors.RESET):
        prefix += Colors.RESET
    return prefix + " ... [TRUNCATED]"


def _sanitize_multiline_text(value: str) -> str:
    """Strip ANSI escapes and ASCII control characters line-by-line while preserving indentation."""
    return "\n".join(_sanitize_patch_line(line) for line in _LINE_SPLIT_RE.split(value))


def _fmt(val: Any, max_length: int, wrap: bool, *, sanitize: bool = True) -> str:
    """Format a value for display, handling sanitization and truncation or wrapping."""
    s = json.dumps(val, indent=2, default=str) if isinstance(val, (dict, list)) else str(val)
    if sanitize:
        s = _sanitize_multiline_text(s)
    if wrap:
        return s  # Let the terminal wrap naturally
    return _truncate_ansi_aware(s, max_length)


def _sanitize_untrusted_text(value: Any) -> str:
    """Strip ANSI escape sequences and ASCII control characters from single-line display text."""
    if not isinstance(value, str):
        if value is None:
            return ""
        value = str(value)
    if not value:
        return ""
    cleaned = _ANSI_ANY_ESC_RE.sub("", value)
    cleaned = "".join(
        " " if (ord(ch) < 32 or ord(ch) == 127) else ch
        for ch in cleaned
    )
    return " ".join(cleaned.split())


def _sanitize_patch_line(value: str) -> str:
    """Strip ANSI escapes and control characters from a git patch line while preserving indentation."""
    cleaned = _ANSI_ANY_ESC_RE.sub("", value)
    out: List[str] = []
    for ch in cleaned:
        code = ord(ch)
        if ch == "\t":
            out.append("    ")
        elif code < 32 or code == 127:
            continue
        else:
            out.append(ch)
    return "".join(out)


def _has_extension_output(extensions: Any) -> bool:
    """Return True when *extensions* contains at least one active regression section to render."""
    if not isinstance(extensions, dict):
        return False
    for key in ("phase_timing", "data_files", "contention"):
        sec = extensions.get(key)
        if isinstance(sec, dict) and sec.get("has_changes") is True:
            return True
    if isinstance(extensions.get("git_diff"), dict):
        return True
    return False


def _fmt_bytes(value: float) -> str:
    """Format a byte count using binary IEC units (pure ASCII)."""
    sign = "-" if value < 0 else ""
    mag = abs(value)
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if mag < 1024.0 or unit == "TiB":
            if unit == "B":
                return f"{sign}{int(round(mag))} B"
            return f"{sign}{mag:.2f} {unit}"
        mag /= 1024.0
    return f"{sign}{mag:.2f} TiB"


def _fmt_metric_value(value: Any, unit: str) -> str:
    """Format a contention metric value with its unit."""
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
        return "n/a"
    f = float(value)
    if not math.isfinite(f):
        return "n/a"
    if unit == "bytes":
        return _fmt_bytes(f)
    if unit == "s":
        return f"{f:.3f}s"
    if unit == "%":
        return f"{f:.2f}%"
    if unit == "fraction":
        return f"{f * 100.0:.1f}%"
    if unit in ("load", "load/core"):
        return f"{f:.2f}"
    return f"{f:g}"


def _fmt_metric_delta(delta: Any, unit: str) -> str:
    """Format a signed metric delta with its unit."""
    if delta is None or isinstance(delta, bool) or not isinstance(delta, (int, float)):
        return ""
    f = float(delta)
    if not math.isfinite(f):
        return ""
    sign = "+" if f >= 0 else "-"
    mag = abs(f)
    if unit == "bytes":
        return f"{sign}{_fmt_bytes(mag)}"
    if unit == "s":
        return f"{sign}{mag:.3f}s"
    if unit == "%":
        return f"{sign}{mag:.2f} pp"
    if unit == "fraction":
        return f"{sign}{mag * 100.0:.1f} pp"
    if unit in ("load", "load/core"):
        return f"{sign}{mag:.2f}"
    return f"{sign}{mag:g}"


def _fmt_seconds(value: Any) -> str:
    if value is None or isinstance(value, bool) or not isinstance(value, (int, float)):
        return "n/a"
    f = float(value)
    return f"{f:.3f}s" if math.isfinite(f) else "n/a"


def _render_phase_timing_section(
    phase_timing: Dict[str, Any],
    use_color: bool,
) -> None:
    grn = Colors.GREEN if use_color else ""
    red = Colors.RED if use_color else ""
    yel = Colors.YELLOW if use_color else ""
    bold = Colors.BOLD if use_color else ""
    rst = Colors.RESET if use_color else ""

    print(f"\n{bold}--- Phase Timing Deltas ---{rst}")
    phases = phase_timing.get("phases")
    if not isinstance(phases, list):
        return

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
        if old_e != new_e or (isinstance(new_e, int) and new_e > 0):
            markers.append(f"errors {old_e}->{new_e}")
        old_u = entry.get("old_unclosed", 0)
        new_u = entry.get("new_unclosed", 0)
        if (isinstance(old_u, int) and old_u > 0) or (isinstance(new_u, int) and new_u > 0):
            markers.append(f"unclosed {old_u}->{new_u}")
        marker_str = f" [{', '.join(markers)}]" if markers else ""

        if status == "added":
            print(f"{grn}+ [ADDED] {name}: {new_s}{marker_str}{rst}")
        elif status == "removed":
            print(f"{red}- [REMOVED] {name}: {old_s}{marker_str}{rst}")
        else:
            delta_bits: List[str] = []
            if isinstance(delta, (int, float)) and not isinstance(delta, bool) and math.isfinite(delta):
                delta_bits.append(f"{float(delta):+.3f}s")
            if isinstance(pct, (int, float)) and not isinstance(pct, bool) and math.isfinite(pct):
                delta_bits.append(f"{float(pct):+.1f}%")
            delta_str = f" ({', '.join(delta_bits)})" if delta_bits else ""
            print(f"{yel}~ {name}: {old_s} -> {new_s}{delta_str}{marker_str}{rst}")

        note = _sanitize_untrusted_text(entry.get("note"))
        if note:
            print(f"    {yel}note: {note}{rst}")


def _fmt_data_file_brief(
    badge: Any,
    size_bytes: Any,
    digest_prefix: Any,
    label: Any,
) -> str:
    bits: List[str] = []
    clean_badge = _sanitize_untrusted_text(badge)
    if clean_badge:
        bits.append(clean_badge)
    if isinstance(size_bytes, (int, float)) and not isinstance(size_bytes, bool) and math.isfinite(size_bytes):
        bits.append(_fmt_bytes(float(size_bytes)))
    clean_dig = _sanitize_untrusted_text(digest_prefix)
    if clean_dig:
        bits.append(clean_dig)
    clean_label = _sanitize_untrusted_text(label)
    if clean_label:
        bits.append(f"label={clean_label}")
    return ", ".join(bits) if bits else "unknown"


def _render_data_files_section(
    data_files: Dict[str, Any],
    use_color: bool,
) -> None:
    grn = Colors.GREEN if use_color else ""
    red = Colors.RED if use_color else ""
    yel = Colors.YELLOW if use_color else ""
    bold = Colors.BOLD if use_color else ""
    rst = Colors.RESET if use_color else ""

    print(f"\n{bold}--- Data Files Deltas ---{rst}")

    for item in data_files.get("added", []) or []:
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
        print(f"{grn}+ [ADDED] [{role}] {path} ({brief}){rst}")

    for item in data_files.get("removed", []) or []:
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
        print(f"{red}- [REMOVED] [{role}] {path} ({brief}){rst}")

    for item in data_files.get("content_changed", []) or []:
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
        print(f"{yel}~ [CONTENT] [{role}] {path}: {old_brief} -> {new_brief}{rst}")

    for item in data_files.get("evidence_changed", []) or []:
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
        print(f"{yel}~ [EVIDENCE] [{role}] {path}: {old_b} -> {new_b}{extra}{rst}")

    trunc = data_files.get("records_truncated")
    if isinstance(trunc, dict) and trunc.get("old") != trunc.get("new"):
        print(
            f"{yel}~ [TRUNCATED] records_truncated: {trunc.get('old', 0)} -> {trunc.get('new', 0)}{rst}"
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
        print(f"{yel}~ [METADATA ONLY] {len(meta_items)} file(s): {'; '.join(shown)}{tail}{rst}")


def _render_contention_section(
    contention: Dict[str, Any],
    use_color: bool,
) -> None:
    yel = Colors.YELLOW if use_color else ""
    bold = Colors.BOLD if use_color else ""
    rst = Colors.RESET if use_color else ""

    print(f"\n{bold}--- Contention & Resource Deltas ---{rst}")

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

            print(f"{yel}~ {label}: {old_str} -> {new_str}{delta_str}{caveat}{note_str}{rst}")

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
            print(f"{yel}~ [FILESYSTEM] {loc}: {old_fs}{old_tag} -> {new_fs}{new_tag}{rst}")

    highlights = contention.get("highlights")
    if isinstance(highlights, list):
        for h in highlights:
            clean_h = _sanitize_untrusted_text(h)
            if clean_h:
                print(f"  * {clean_h}")


def _render_git_diff_section(
    git_diff: Dict[str, Any],
    use_color: bool,
    max_length: int,
    wrap: bool,
) -> None:
    grn = Colors.GREEN if use_color else ""
    red = Colors.RED if use_color else ""
    yel = Colors.YELLOW if use_color else ""
    bold = Colors.BOLD if use_color else ""
    rst = Colors.RESET if use_color else ""

    print(f"\n{bold}--- Git Code Diff ---{rst}")
    commit_a = _sanitize_untrusted_text(git_diff.get("commit_a"))
    commit_b = _sanitize_untrusted_text(git_diff.get("commit_b"))
    if commit_a and commit_b:
        print(f"Commits: {commit_a[:8]}..{commit_b[:8]}")

    dirty_warning = _sanitize_untrusted_text(git_diff.get("dirty_warning"))
    if dirty_warning:
        print(f"{yel}WARNING: {dirty_warning}{rst}")

    status = git_diff.get("status")
    if status == "same_commit":
        print("Same commit (no committed code differences).")
        return
    if status != "ok":
        reason = _sanitize_untrusted_text(git_diff.get("reason") or "git diff unavailable")
        print(f"Unavailable: {reason}")
        return

    fc = git_diff.get("files_changed", 0)
    ins = git_diff.get("insertions", 0)
    dels = git_diff.get("deletions", 0)
    print(f"Summary: {fc} file(s) changed, +{ins} / -{dels}")

    files = git_diff.get("files")
    if isinstance(files, list):
        for f in files:
            if not isinstance(f, dict):
                continue
            fpath = _sanitize_untrusted_text(f.get("path") or "?")
            if f.get("binary"):
                print(f"  {fpath} (binary)")
            else:
                print(f"  {fpath} (+{f.get('insertions', 0)} / -{f.get('deletions', 0)})")

    patch = git_diff.get("patch")
    if isinstance(patch, str) and patch:
        for raw_line in patch.splitlines():
            clean_line = _sanitize_patch_line(raw_line)
            if not wrap and len(clean_line) > max_length:
                clean_line = clean_line[: max(0, max_length)] + " ... [TRUNCATED]"
            if use_color:
                if clean_line.startswith("+") and not clean_line.startswith("+++"):
                    print(f"  {grn}{clean_line}{rst}")
                elif clean_line.startswith("-") and not clean_line.startswith("---"):
                    print(f"  {red}{clean_line}{rst}")
                elif clean_line.startswith("@@"):
                    print(f"  {yel}{clean_line}{rst}")
                else:
                    print(f"  {clean_line}")
            else:
                print(f"  {clean_line}")

    if git_diff.get("patch_truncated"):
        print(f"{yel}... [patch truncated]{rst}")


def _render_extensions(
    extensions: Dict[str, Any],
    use_color: bool,
    max_length: int = 300,
    wrap: bool = False,
) -> None:
    """Render active regression sections from ``diff_report['extensions']``."""
    phase_timing = extensions.get("phase_timing")
    if isinstance(phase_timing, dict) and phase_timing.get("has_changes") is True:
        _render_phase_timing_section(phase_timing, use_color)

    data_files = extensions.get("data_files")
    if isinstance(data_files, dict) and data_files.get("has_changes") is True:
        _render_data_files_section(data_files, use_color)

    contention = extensions.get("contention")
    if isinstance(contention, dict) and contention.get("has_changes") is True:
        _render_contention_section(contention, use_color)

    git_diff = extensions.get("git_diff")
    if isinstance(git_diff, dict):
        _render_git_diff_section(git_diff, use_color, max_length=max_length, wrap=wrap)


def _dict_bucket(report: Dict[str, Any], key: str) -> Dict[str, Any]:
    """Return a dict bucket from *report*, falling back to ``{}`` for ``None`` or non-dict values."""
    raw = report.get(key)
    return raw if isinstance(raw, dict) else {}


def _render_inline(diff_report: Dict[str, Any], use_color: bool, max_length: int = 300, wrap: bool = False, depth: str = "basic") -> None:
    """Print a plain-text diff using +/- prefixes (git-style)."""
    grn = Colors.GREEN if use_color else ""
    red = Colors.RED if use_color else ""
    yel = Colors.YELLOW if use_color else ""
    rst = Colors.RESET if use_color else ""

    print("--- Pubrun Diagnostic Difference ---")

    added = _dict_bucket(diff_report, "added")
    removed = _dict_bucket(diff_report, "removed")
    modified = _dict_bucket(diff_report, "modified")
    extensions = diff_report.get("extensions")
    has_ext_output = _has_extension_output(extensions)
    if not added and not removed and not modified and not has_ext_output:
        print("(no differences)")

    # ADDED
    for k, v in sorted(added.items()):
        print(f"{grn}+ [ADDED] {_sanitize_untrusted_text(str(k))}: {_fmt(v, max_length, wrap)}{rst}")

    # REMOVED
    for k, v in sorted(removed.items()):
        print(f"{red}- [REMOVED] {_sanitize_untrusted_text(str(k))}: {_fmt(v, max_length, wrap)}{rst}")

    # MODIFIED
    for k, mod in sorted(modified.items()):
        print(f"\n{yel}~ [CHANGED] {_sanitize_untrusted_text(str(k))}:{rst}")

        if not isinstance(mod, dict):
            print(f"    {yel}~ {_fmt(mod, max_length, wrap)}{rst}")
            continue

        mod_type = mod.get("type")
        if mod_type == "path_split":
            # PATH-style: show added/removed path segments
            raw_added = mod.get("added")
            path_added = raw_added if isinstance(raw_added, list) else []
            raw_removed = mod.get("removed")
            path_removed = raw_removed if isinstance(raw_removed, list) else []
            for p_add in path_added:
                print(f"    {grn}+ {_sanitize_untrusted_text(str(p_add))}{rst}")
            for p_sub in path_removed:
                print(f"    {red}- {_sanitize_untrusted_text(str(p_sub))}{rst}")
            if mod.get("order_changed") or (not path_added and not path_removed):
                print(f"    {yel}~ [ORDER CHANGED]{rst}")
                if "old" in mod and "new" in mod:
                    print(f"    {red}- {_fmt(mod.get('old', ''), max_length, wrap)}{rst}")
                    print(f"    {grn}+ {_fmt(mod.get('new', ''), max_length, wrap)}{rst}")
        elif mod_type == "list_diff":
            raw_added = mod.get("added")
            added_list = raw_added if isinstance(raw_added, list) else []
            raw_removed = mod.get("removed")
            removed_list = raw_removed if isinstance(raw_removed, list) else []
            if depth in ("standard", "deep"):
                raw_old = mod.get("old")
                val_a = raw_old if isinstance(raw_old, list) else []
                raw_new = mod.get("new")
                val_b = raw_new if isinstance(raw_new, list) else []

                rem_a = collections.Counter(_tag(x) for x in val_a)
                rem_b = collections.Counter(_tag(x) for x in val_b)
                common_a = []
                for x in val_a:
                    t = _tag(x)
                    if rem_b[t] > 0:
                        rem_b[t] -= 1
                        common_a.append(x)
                common_b = []
                for x in val_b:
                    t = _tag(x)
                    if rem_a[t] > 0:
                        rem_a[t] -= 1
                        common_b.append(x)

                old_repr = _format_array_diff(val_a, False, added_list, removed_list, common_a, common_b, use_color)
                new_repr = _format_array_diff(val_b, True, added_list, removed_list, common_a, common_b, use_color)

                print(f"    {red}-{rst} {_fmt(old_repr, max_length, wrap, sanitize=False)}")
                print(f"    {grn}+{rst} {_fmt(new_repr, max_length, wrap, sanitize=False)}")
            else:
                # List-style: show added/removed elements, order change warning
                for p_sub in removed_list:
                    print(f"    {red}- {_sanitize_untrusted_text(str(p_sub))}{rst}")
                for p_add in added_list:
                    print(f"    {grn}+ {_sanitize_untrusted_text(str(p_add))}{rst}")
                if mod.get("order_changed", False):
                    print(f"    {yel}~ [ORDER CHANGED]{rst}")
        else:
            old_val = _fmt(mod.get("old", ""), max_length, wrap)
            new_val = _fmt(mod.get("new", ""), max_length, wrap)
            print(f"    {red}- {old_val}{rst}")
            print(f"    {grn}+ {new_val}{rst}")

        note = _sanitize_untrusted_text(mod.get("note"))
        if note:
            print(f"    {yel}note: {note}{rst}")

    # REGRESSION EXTENSIONS (if present and active)
    if has_ext_output and isinstance(extensions, dict):
        _render_extensions(extensions, use_color=use_color, max_length=max_length, wrap=wrap)

    # SAME (if present)
    same = _dict_bucket(diff_report, "same")
    if same:
        print("\n--- Unchanged ---")
        for k, v in sorted(same.items()):
            print(f"= {_sanitize_untrusted_text(str(k))}: {_fmt(v, max_length, wrap)}")


def _truncate_table_cell(text: str, max_length: int, wrap: bool) -> str:
    """Truncate a table cell unless ``wrap=True``, clamping negative limits at zero."""
    if wrap:
        return text
    limit = max(0, max_length)
    if len(text) > limit:
        return text[:limit] + " ..."
    return text


def _summarize_change(mod: Any, max_length: int, wrap: bool = False) -> str:
    """One-cell 'A -> B' summary of a modified entry for the table view."""
    if not isinstance(mod, dict):
        return _truncate_table_cell(_sanitize_untrusted_text(str(mod)), max_length, wrap)
    t = mod.get("type")
    note = _sanitize_untrusted_text(mod.get("note"))
    note_suffix = f" [{note}]" if note else ""
    if t == "path_split":
        raw_added = mod.get("added")
        raw_removed = mod.get("removed")
        added = raw_added if isinstance(raw_added, list) else []
        removed = raw_removed if isinstance(raw_removed, list) else []
        bits = []
        if added:
            bits.append(f"+{len(added)}")
        if removed:
            bits.append(f"-{len(removed)}")
        if mod.get("order_changed"):
            bits.append("reordered")
        cell = (f"PATH {' '.join(bits)}" if bits else "PATH changed") + note_suffix
        return _truncate_table_cell(cell, max_length, wrap)
    if t == "list_diff":
        raw_added = mod.get("added")
        raw_removed = mod.get("removed")
        added = raw_added if isinstance(raw_added, list) else []
        removed = raw_removed if isinstance(raw_removed, list) else []
        parts = []
        if added:
            parts.append(f"+{len(added)}")
        if removed:
            parts.append(f"-{len(removed)}")
        if mod.get("order_changed"):
            parts.append("reordered")
        cell = (f"list [{', '.join(parts)}]" if parts else "list changed") + note_suffix
        return _truncate_table_cell(cell, max_length, wrap)
    old = _sanitize_untrusted_text(str(mod.get("old", "")))
    new = _sanitize_untrusted_text(str(mod.get("new", "")))
    cell = f"{old}  ->  {new}{note_suffix}"
    return _truncate_table_cell(cell, max_length, wrap)


def _render_table(diff_report: Dict[str, Any], use_color: bool, max_length: int = 300, wrap: bool = False) -> None:
    """Aligned two-column table view: 'change | field | A -> B'. Opt-in (--table)."""
    grn = Colors.GREEN if use_color else ""
    red = Colors.RED if use_color else ""
    yel = Colors.YELLOW if use_color else ""
    bold = Colors.BOLD if use_color else ""
    rst = Colors.RESET if use_color else ""

    def _cell(v: Any) -> str:
        return _truncate_table_cell(_sanitize_untrusted_text(str(v)), max_length, wrap)

    added = _dict_bucket(diff_report, "added")
    removed = _dict_bucket(diff_report, "removed")
    modified = _dict_bucket(diff_report, "modified")
    same = _dict_bucket(diff_report, "same")

    rows = []  # (mark, color, key, detail)
    for k, v in sorted(added.items()):
        rows.append(("+", grn, _sanitize_untrusted_text(str(k)), _cell(v)))
    for k, v in sorted(removed.items()):
        rows.append(("-", red, _sanitize_untrusted_text(str(k)), _cell(v)))
    for k, mod in sorted(modified.items()):
        rows.append(("~", yel, _sanitize_untrusted_text(str(k)), _summarize_change(mod, max_length, wrap=wrap)))
    has_differences = bool(rows)
    for k, v in sorted(same.items()):
        rows.append(("=", "", _sanitize_untrusted_text(str(k)), _cell(v)))

    extensions = diff_report.get("extensions")
    has_ext_output = _has_extension_output(extensions)

    print("--- Pubrun Diagnostic Difference ---")
    if not has_differences and not has_ext_output:
        print("(no differences)")
    if rows:
        # Column widths (based on the uncolored text), capped so a huge key can't blow out.
        key_w = min(48, max(len("Field"), max(len(k) for _, _, k, _ in rows)))
        use_unicode_ellipsis = _can_encode("\u2026", sys.stdout)
        print(f"{bold}{'':1}  {'Field'.ljust(key_w)}  Change{rst}")
        print(f"{'-' * (key_w + 12)}")
        for mark, color, k, detail in rows:
            if len(k) <= key_w:
                key_disp = k
            elif use_unicode_ellipsis:
                key_disp = k[: key_w - 1] + "\u2026"
            elif key_w >= 4:
                key_disp = k[: key_w - 3] + "..."
            else:
                key_disp = k[:key_w]
            detail = detail.replace("\n", " ")
            mark_str = f"{color}{mark}{rst}" if color else mark
            detail_str = f"{color}{detail}{rst}" if color else detail
            print(f"{mark_str}  {key_disp.ljust(key_w)}  {detail_str}")

    if has_ext_output and isinstance(extensions, dict):
        _render_extensions(extensions, use_color=use_color, max_length=max_length, wrap=wrap)


def print_diff(diff_report: Dict[str, Any], no_color: bool = False, wrap: bool = False, max_length: int = 300, depth: str = "basic", table: bool = False) -> None:
    """Render a diff report to stdout using ANSI-colored text.

    Args:
        diff_report: Structured diff from ``compare_manifests()``.
        no_color: Suppress ANSI color output.
        wrap: Allow long values to wrap naturally instead of truncating.
        max_length: Max characters before truncation (ignored when wrap=True).
        depth: The diff depth level ("basic", "standard", or "deep").
        table: If True, render the compact aligned table view instead of the
            default git-style ``+/-/~`` inline output.
    """
    has_colors = _has_color(no_color)
    if table:
        _render_table(diff_report, has_colors, max_length=max_length, wrap=wrap)
    else:
        _render_inline(diff_report, has_colors, max_length=max_length, wrap=wrap, depth=depth)
