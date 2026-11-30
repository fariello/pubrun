"""Regression-focused diff analyzers for ``pubrun diff``.

Provides four standard-library-only delta analyzers over two run manifests
(and optional run directories):

1. Phase timing deltas from ``events.jsonl`` (``read_phase_timings``,
   ``diff_phase_timings``).
2. Semantic path-keyed ``data_files`` deltas (``diff_data_files``).
3. Resource and node contention deltas (``diff_contention``).
4. Opt-in read-only ``--git-diff`` source deltas (``compute_git_diff``).

This module is CLI/analysis-only and must never be imported on the
``import pubrun`` host path.
"""
import contextlib
import json
import math
import os
import re
import stat
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union

from pubrun.analysis.diff import _sanitize_json_floats
from pubrun.report.file_evidence import _classify_file_record

_SYS_MODULES = sys.modules

_MAX_EVENT_LINE_BYTES: int = 262_144  # 256 KiB per JSONL line
_MAX_OPEN_PHASE_STACK: int = 256
_FLOAT_EPS: float = 1e-9

_HEX_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,64}$")
_HEX_DIGEST_RE = re.compile(r"^[0-9a-fA-F]+$")
_REDACTED_PLACEHOLDERS = frozenset({"<redacted>", "[redacted]"})
_GIT_ENV_STRIP_KEYS: Tuple[str, ...] = (
    "GIT_DIR",
    "GIT_WORK_TREE",
    "GIT_COMMON_DIR",
    "GIT_INDEX_FILE",
)

_DATA_FILE_SECTIONS: Tuple[Tuple[str, str], ...] = (
    ("inputs", "input"),
    ("outputs", "output"),
    ("mixed", "mixed"),
)
_METADATA_ONLY_FIELDS: Tuple[str, ...] = ("mtime", "mtime_ns", "inode", "mode")

_IOWAIT_NOTE = "node-wide counter, indicative only"


def _disable_spy_if_loaded() -> Any:
    """Return ``disable_spy()`` when ``pubrun.capture.subprocesses`` is loaded, else a no-op context."""
    modules = getattr(sys, "modules", _SYS_MODULES)
    spy_mod = modules.get("pubrun.capture.subprocesses") if modules is not None else None
    disable = getattr(spy_mod, "disable_spy", None)
    if callable(disable):
        return disable()
    return contextlib.nullcontext()


def _finite_float(value: Any) -> Optional[float]:
    """Return *value* as a finite float, rejecting ``bool``, ``NaN``, and ``Inf``."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        f = float(value)
        if math.isfinite(f):
            return f
    return None


def _nonneg_finite_float(value: Any) -> Optional[float]:
    """Return *value* as a finite non-negative float, or ``None``."""
    f = _finite_float(value)
    if f is not None and f >= 0.0:
        return f
    return None


def _pos_finite_float(value: Any) -> Optional[float]:
    """Return *value* as a finite positive float, or ``None``."""
    f = _finite_float(value)
    if f is not None and f > 0.0:
        return f
    return None


def _pos_int(value: Any) -> Optional[int]:
    """Return *value* when it is a positive ``int`` (excluding ``bool``), else ``None``."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if value > 0 else None


def _nonneg_finite_size(value: Any) -> Optional[Union[int, float]]:
    """Return a finite non-negative size value (excluding ``bool``), or ``None``."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value >= 0 else None
    if isinstance(value, float):
        if math.isfinite(value) and value >= 0.0:
            return value
    return None


def _pct_change(old: Optional[float], new: Optional[float]) -> Optional[float]:
    """Compute percentage change ``(new - old) / old * 100`` when *old* > 0 and both are finite."""
    if old is None or new is None or old <= 0.0:
        return None
    pct = ((new - old) / old) * 100.0
    if not math.isfinite(pct):
        return None
    return round(pct, 2)


def _dict_get(container: Any, *keys: str) -> Any:
    """Safely traverse nested dicts by *keys*, returning ``None`` on any missing or non-dict step."""
    cur: Any = container
    for key in keys:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(key)
    return cur


def _values_differ(a: Any, b: Any) -> bool:
    """Compare two metadata values safely without ``bool``/``int`` aliasing or ``NaN != NaN``."""
    if isinstance(a, float) and math.isnan(a) and isinstance(b, float) and math.isnan(b):
        return False
    if type(a) is bool or type(b) is bool:
        return type(a) is not type(b) or a != b
    return bool(a != b)


# ---------------------------------------------------------------------------
# 1. Phase timing delta analyzer
# ---------------------------------------------------------------------------

def _open_regular_file_binary(path: Path) -> Optional[Any]:
    """Open *path* in binary read mode only if it is a non-symlink regular file."""
    try:
        st = os.lstat(path)
    except (OSError, ValueError):
        return None
    if not stat.S_ISREG(st.st_mode):
        return None

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    try:
        fd = os.open(str(path), flags)
    except (OSError, ValueError):
        return None
    try:
        fd_st = os.fstat(fd)
        if not stat.S_ISREG(fd_st.st_mode):
            os.close(fd)
            return None
        return os.fdopen(fd, "rb")
    except OSError:
        try:
            os.close(fd)
        except OSError:
            pass
        return None


def read_phase_timings(events_path: Optional[Union[str, Path]]) -> Dict[str, Dict[str, Any]]:
    """Stream ``events.jsonl`` and aggregate ``phase_start``/``phase_end`` timings per phase.

    Rejects symlinks and non-regular files via ``lstat``, skips JSONL lines exceeding
    262,144 bytes as corrupt, caps per-phase open stacks at 256, and guards all numeric
    fields against ``bool``, ``NaN``, and ``Inf``.
    """
    if events_path is None:
        return {}
    raw_str = str(events_path)
    if not raw_str.strip():
        return {}
    path = Path(raw_str)

    fh = _open_regular_file_binary(path)
    if fh is None:
        return {}

    raw_phases: Dict[str, Dict[str, Any]] = {}
    try:
        while True:
            raw_line = fh.readline(_MAX_EVENT_LINE_BYTES + 1)
            if not raw_line:
                break
            if len(raw_line) > _MAX_EVENT_LINE_BYTES:
                # Drain the remainder of this oversized line in bounded chunks and skip it.
                while raw_line and not raw_line.endswith(b"\n"):
                    raw_line = fh.readline(_MAX_EVENT_LINE_BYTES)
                continue

            line_text = raw_line.decode("utf-8", errors="replace").strip()
            if not line_text:
                continue

            try:
                rec = json.loads(line_text)
            except (ValueError, TypeError):
                continue
            if not isinstance(rec, dict):
                continue

            ev_type = rec.get("type")
            if ev_type not in ("phase_start", "phase_end"):
                continue

            name = rec.get("name")
            if not isinstance(name, str) or not name:
                continue

            state = raw_phases.get(name)
            if state is None:
                state = {
                    "stack": [],
                    "total_seconds": 0.0,
                    "count": 0,
                    "error_count": 0,
                    "clocks": set(),
                }
                raw_phases[name] = state

            if ev_type == "phase_start":
                start_ts = _finite_float(rec.get("timestamp_utc"))
                if len(state["stack"]) < _MAX_OPEN_PHASE_STACK:
                    state["stack"].append(start_ts)
            else:
                start_ts = state["stack"].pop() if state["stack"] else None
                payload = rec.get("payload")
                payload_dict = payload if isinstance(payload, dict) else {}

                err_val = payload_dict.get("error")
                if err_val not in (None, "", False):
                    state["error_count"] += 1

                elapsed = _nonneg_finite_float(payload_dict.get("elapsed_seconds"))
                if elapsed is not None:
                    raw_clock = payload_dict.get("duration_clock")
                    clock = (
                        raw_clock.strip()
                        if isinstance(raw_clock, str) and raw_clock.strip()
                        else "monotonic"
                    )
                    state["total_seconds"] += elapsed
                    state["count"] += 1
                    state["clocks"].add(clock)
                else:
                    end_ts = _finite_float(rec.get("timestamp_utc"))
                    if start_ts is not None and end_ts is not None:
                        fallback_elapsed = max(0.0, end_ts - start_ts)
                        if math.isfinite(fallback_elapsed):
                            state["total_seconds"] += fallback_elapsed
                            state["count"] += 1
                            state["clocks"].add("wall_clock")
    except OSError:
        return {}
    finally:
        try:
            fh.close()
        except OSError:
            pass

    result: Dict[str, Dict[str, Any]] = {}
    for name in sorted(raw_phases.keys()):
        st = raw_phases[name]
        count = int(st["count"])
        unclosed_count = len(st["stack"])
        error_count = int(st["error_count"])
        if count == 0 and unclosed_count == 0 and error_count == 0:
            continue
        clocks: Set[str] = st["clocks"]
        if not clocks:
            duration_clock: Optional[str] = None
        elif len(clocks) == 1:
            duration_clock = next(iter(clocks))
        else:
            duration_clock = "mixed"
        total_seconds: Optional[float] = (
            float(st["total_seconds"]) if count > 0 and math.isfinite(st["total_seconds"]) else None
        )
        result[name] = {
            "total_seconds": total_seconds,
            "count": count,
            "error_count": error_count,
            "unclosed_count": unclosed_count,
            "duration_clock": duration_clock,
        }
    return result


def _events_path_for_run_dir(run_dir: Optional[Union[str, Path]]) -> Optional[Path]:
    """Return ``Path(run_dir) / 'events.jsonl'`` or ``None`` when *run_dir* is absent or blank."""
    if run_dir is None:
        return None
    raw = str(run_dir)
    if not raw.strip():
        return None
    return Path(raw) / "events.jsonl"


def diff_phase_timings(
    run_dir_a: Optional[Union[str, Path]],
    run_dir_b: Optional[Union[str, Path]],
) -> Dict[str, Any]:
    """Compare per-phase timings between ``run_dir_a/events.jsonl`` and ``run_dir_b/events.jsonl``."""
    path_a = _events_path_for_run_dir(run_dir_a)
    path_b = _events_path_for_run_dir(run_dir_b)

    phases_a = read_phase_timings(path_a)
    phases_b = read_phase_timings(path_b)
    all_names = sorted(set(phases_a.keys()) | set(phases_b.keys()))

    entries: List[Dict[str, Any]] = []
    has_changes = False

    for name in all_names:
        rec_a = phases_a.get(name)
        rec_b = phases_b.get(name)

        old_sec: Optional[float] = rec_a["total_seconds"] if rec_a is not None else None
        new_sec: Optional[float] = rec_b["total_seconds"] if rec_b is not None else None
        old_count: int = rec_a["count"] if rec_a is not None else 0
        new_count: int = rec_b["count"] if rec_b is not None else 0
        old_err: int = rec_a["error_count"] if rec_a is not None else 0
        new_err: int = rec_b["error_count"] if rec_b is not None else 0
        old_unc: int = rec_a["unclosed_count"] if rec_a is not None else 0
        new_unc: int = rec_b["unclosed_count"] if rec_b is not None else 0
        old_clk: Optional[str] = rec_a["duration_clock"] if rec_a is not None else None
        new_clk: Optional[str] = rec_b["duration_clock"] if rec_b is not None else None

        clock_changed = rec_a is not None and rec_b is not None and old_clk != new_clk

        if rec_a is None:
            status = "added"
        elif rec_b is None:
            status = "removed"
        else:
            sec_changed = ((old_sec is None) != (new_sec is None)) or (
                old_sec is not None and new_sec is not None and abs(new_sec - old_sec) > _FLOAT_EPS
            )
            if (
                sec_changed
                or old_count != new_count
                or old_err != new_err
                or old_unc != new_unc
                or clock_changed
            ):
                status = "changed"
            else:
                status = "unchanged"

        if status != "unchanged":
            has_changes = True

        delta_seconds: Optional[float] = (
            (new_sec - old_sec) if (old_sec is not None and new_sec is not None) else None
        )
        pct = _pct_change(old_sec, new_sec)

        notes: List[str] = []
        if clock_changed:
            notes.append(
                f"clock changed ({old_clk or 'unknown'} -> {new_clk or 'unknown'})"
            )
        if old_unc > 0 and old_sec is None:
            notes.append("unclosed in run A")
        if new_unc > 0 and new_sec is None:
            notes.append("unclosed in run B")
        note: Optional[str] = "; ".join(notes) if notes else None

        entries.append(
            {
                "name": name,
                "status": status,
                "old_seconds": old_sec,
                "new_seconds": new_sec,
                "delta_seconds": delta_seconds,
                "pct_change": pct,
                "old_count": old_count,
                "new_count": new_count,
                "old_error_count": old_err,
                "new_error_count": new_err,
                "old_unclosed": old_unc,
                "new_unclosed": new_unc,
                "clock_changed": clock_changed,
                "note": note,
            }
        )

    return {
        "available": bool(all_names),
        "has_changes": has_changes,
        "phases": entries,
    }


# ---------------------------------------------------------------------------
# 2. Semantic data_files delta analyzer
# ---------------------------------------------------------------------------

def _normalize_digest_value(raw: str) -> str:
    """Strip *raw* and lowercase it only when it is pure hexadecimal."""
    stripped = raw.strip()
    if _HEX_DIGEST_RE.fullmatch(stripped):
        return stripped.lower()
    return stripped


def _extract_canonical_digest(rec: Dict[str, Any]) -> Optional[Tuple[str, str]]:
    """Extract canonical ``(algorithm, value)`` digest pair from a ``data_files`` record."""
    digest = rec.get("digest")
    if isinstance(digest, dict):
        val = digest.get("value")
        alg = digest.get("algorithm")
        if isinstance(val, str) and val.strip():
            alg_str = (
                alg.strip().lower()
                if isinstance(alg, str) and alg.strip()
                else "unknown"
            )
            return (alg_str, _normalize_digest_value(val))

    sha256 = rec.get("sha256")
    if isinstance(sha256, str) and sha256.strip():
        return ("sha256", _normalize_digest_value(sha256))

    md5 = rec.get("md5")
    if isinstance(md5, str) and md5.strip():
        return ("md5", _normalize_digest_value(md5))

    caller_digest = rec.get("caller_digest")
    if isinstance(caller_digest, dict):
        val = caller_digest.get("value")
        alg = caller_digest.get("algorithm")
        if isinstance(val, str) and val.strip() and isinstance(alg, str) and alg.strip():
            return (alg.strip().lower(), _normalize_digest_value(val))

    return None


def _extract_effective_size_bytes(rec: Dict[str, Any]) -> Optional[Union[int, float]]:
    """Return the effective byte size of a ``data_files`` record.

    For directory records, use ``directory_fingerprint.total_size_bytes`` rather
    than the filesystem-dependent inode ``size_bytes``, returning ``None`` when
    no fingerprint is present.
    """
    fp = rec.get("directory_fingerprint")
    is_dir_rec = (
        rec.get("entry_type") == "directory"
        or rec.get("is_dir") is True
        or isinstance(fp, dict)
    )
    if is_dir_rec:
        if isinstance(fp, dict):
            return _nonneg_finite_size(fp.get("total_size_bytes"))
        return None
    return _nonneg_finite_size(rec.get("size_bytes"))


def _format_digest_prefix(digest_pair: Optional[Tuple[str, str]]) -> Optional[str]:
    """Return compact ``alg:prefix`` string (first 12 chars of digest value) or ``None``."""
    if digest_pair is None:
        return None
    alg, val = digest_pair
    return f"{alg}:{val[:12]}"


def _index_data_files(manifest: Any) -> Tuple[Dict[Tuple[str, str], Dict[str, Any]], int]:
    """Index ``manifest['data_files']`` records by ``(role, path)`` (last-wins) and return ``records_truncated``."""
    indexed: Dict[Tuple[str, str], Dict[str, Any]] = {}
    if not isinstance(manifest, dict):
        return indexed, 0
    df = manifest.get("data_files")
    if not isinstance(df, dict):
        return indexed, 0

    for section_key, normalized_role in _DATA_FILE_SECTIONS:
        records = df.get(section_key)
        if not isinstance(records, list):
            continue
        for rec in records:
            if not isinstance(rec, dict):
                continue
            path_val = rec.get("path")
            if not isinstance(path_val, str) or not path_val:
                continue
            # Section determines normalized role ("mixed" covers "input_output").
            raw_role = rec.get("role")
            if section_key == "mixed" or raw_role == "input_output":
                role = "mixed"
            else:
                role = normalized_role
            indexed[(role, path_val)] = rec

    trunc = _pos_int(df.get("records_truncated")) or 0
    return indexed, trunc


def diff_data_files(
    manifest_a: Dict[str, Any],
    manifest_b: Dict[str, Any],
) -> Dict[str, Any]:
    """Compute semantic, path-keyed ``data_files`` deltas between two manifests."""
    idx_a, trunc_a = _index_data_files(manifest_a)
    idx_b, trunc_b = _index_data_files(manifest_b)

    all_keys = sorted(set(idx_a.keys()) | set(idx_b.keys()))
    added: List[Dict[str, Any]] = []
    removed: List[Dict[str, Any]] = []
    content_changed: List[Dict[str, Any]] = []
    evidence_changed: List[Dict[str, Any]] = []
    metadata_only_changed: List[Dict[str, Any]] = []

    for key in all_keys:
        role, path = key
        rec_a = idx_a.get(key)
        rec_b = idx_b.get(key)

        if rec_a is None and rec_b is not None:
            dig_b = _extract_canonical_digest(rec_b)
            label_b = rec_b.get("label") if isinstance(rec_b.get("label"), str) else None
            added.append(
                {
                    "role": role,
                    "path": path,
                    "badge": _classify_file_record(rec_b),
                    "size_bytes": _extract_effective_size_bytes(rec_b),
                    "digest_prefix": _format_digest_prefix(dig_b),
                    "label": label_b,
                }
            )
            continue

        if rec_b is None and rec_a is not None:
            dig_a = _extract_canonical_digest(rec_a)
            label_a = rec_a.get("label") if isinstance(rec_a.get("label"), str) else None
            removed.append(
                {
                    "role": role,
                    "path": path,
                    "badge": _classify_file_record(rec_a),
                    "size_bytes": _extract_effective_size_bytes(rec_a),
                    "digest_prefix": _format_digest_prefix(dig_a),
                    "label": label_a,
                }
            )
            continue

        assert rec_a is not None and rec_b is not None
        dig_a = _extract_canonical_digest(rec_a)
        dig_b = _extract_canonical_digest(rec_b)
        alg_a = dig_a[0] if dig_a is not None else None
        alg_b = dig_b[0] if dig_b is not None else None

        size_a = _extract_effective_size_bytes(rec_a)
        size_b = _extract_effective_size_bytes(rec_b)
        badge_a = _classify_file_record(rec_a)
        badge_b = _classify_file_record(rec_b)
        hs_a = rec_a.get("hash_status") if isinstance(rec_a.get("hash_status"), str) else None
        hs_b = rec_b.get("hash_status") if isinstance(rec_b.get("hash_status"), str) else None

        label = (
            rec_b.get("label")
            if isinstance(rec_b.get("label"), str)
            else (rec_a.get("label") if isinstance(rec_a.get("label"), str) else None)
        )

        same_alg_pair = dig_a is not None and dig_b is not None and dig_a[0] == dig_b[0]
        if same_alg_pair:
            assert dig_a is not None and dig_b is not None
            is_content_changed = dig_a[1] != dig_b[1]
        else:
            is_content_changed = (
                size_a is not None and size_b is not None and size_a != size_b
            )

        is_evidence_changed = (
            (badge_a != badge_b) or (hs_a != hs_b) or (alg_a != alg_b)
        )

        if is_content_changed:
            content_changed.append(
                {
                    "role": role,
                    "path": path,
                    "old_badge": badge_a,
                    "new_badge": badge_b,
                    "old_size_bytes": size_a,
                    "new_size_bytes": size_b,
                    "old_digest_prefix": _format_digest_prefix(dig_a),
                    "new_digest_prefix": _format_digest_prefix(dig_b),
                    "old_algorithm": alg_a,
                    "new_algorithm": alg_b,
                    "label": label,
                }
            )

        if is_evidence_changed:
            evidence_changed.append(
                {
                    "role": role,
                    "path": path,
                    "old_badge": badge_a,
                    "new_badge": badge_b,
                    "old_hash_status": hs_a,
                    "new_hash_status": hs_b,
                    "old_algorithm": alg_a,
                    "new_algorithm": alg_b,
                    "old_digest_prefix": _format_digest_prefix(dig_a),
                    "new_digest_prefix": _format_digest_prefix(dig_b),
                    "label": label,
                }
            )

        if not is_content_changed and not is_evidence_changed:
            changed_meta = [
                f
                for f in _METADATA_ONLY_FIELDS
                if _values_differ(rec_a.get(f), rec_b.get(f))
            ]
            if changed_meta:
                metadata_only_changed.append(
                    {
                        "role": role,
                        "path": path,
                        "badge": badge_b,
                        "changed_fields": changed_meta,
                        "label": label,
                    }
                )

    available = bool(all_keys or trunc_a > 0 or trunc_b > 0)
    has_changes = bool(
        added
        or removed
        or content_changed
        or evidence_changed
        or metadata_only_changed
        or trunc_a != trunc_b
    )

    return {
        "available": available,
        "has_changes": has_changes,
        "added": added,
        "removed": removed,
        "content_changed": content_changed,
        "evidence_changed": evidence_changed,
        "metadata_only_changed": metadata_only_changed,
        "records_truncated": {"old": trunc_a, "new": trunc_b},
    }


# ---------------------------------------------------------------------------
# 3. Contention and resource-pressure delta analyzer
# ---------------------------------------------------------------------------

def _extract_workload_seconds(manifest: Any) -> Optional[float]:
    """Return finite ``timing.workload_seconds`` falling back to ``timing.elapsed_seconds``."""
    timing = manifest.get("timing") if isinstance(manifest, dict) else None
    if not isinstance(timing, dict):
        return None
    w = _nonneg_finite_float(timing.get("workload_seconds"))
    if w is not None:
        return w
    return _nonneg_finite_float(timing.get("elapsed_seconds"))


def _extract_sysmem_min_avail_fraction(manifest: Any) -> Optional[float]:
    """Return ``min_available.available_bytes / total_bytes`` when total is finite and positive."""
    sysmem = _dict_get(manifest, "resources", "system_memory")
    if not isinstance(sysmem, dict):
        return None
    min_avail = _nonneg_finite_float(_dict_get(sysmem, "min_available", "available_bytes"))
    if min_avail is None:
        return None
    total = (
        _pos_finite_float(_dict_get(sysmem, "min_available", "total_bytes"))
        or _pos_finite_float(_dict_get(sysmem, "start", "total_bytes"))
        or _pos_finite_float(_dict_get(sysmem, "last", "total_bytes"))
        or _pos_finite_float(_dict_get(manifest, "hardware", "memory_total_bytes"))
    )
    if total is None:
        return None
    frac = min_avail / total
    if not math.isfinite(frac):
        return None
    return round(frac, 4)


def _extract_load_per_core(manifest: Any) -> Optional[float]:
    """Return ``load_average.max_1min / logical_cores`` when ``logical_cores`` is a positive int."""
    max_1min = _nonneg_finite_float(_dict_get(manifest, "resources", "load_average", "max_1min"))
    if max_1min is None:
        return None
    cores = _pos_int(_dict_get(manifest, "hardware", "cpu", "logical_cores"))
    if cores is None:
        return None
    val = max_1min / float(cores)
    if not math.isfinite(val):
        return None
    return round(val, 4)


def _build_metric_entry(
    metric: str,
    label: str,
    unit: str,
    old_val: Optional[float],
    new_val: Optional[float],
    *,
    indicative_only: bool = False,
    note: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """Build a metric delta dict, or return ``None`` if both sides are absent."""
    if old_val is None and new_val is None:
        return None
    delta: Optional[float] = (
        (new_val - old_val) if (old_val is not None and new_val is not None) else None
    )
    if delta is not None and not math.isfinite(delta):
        delta = None
    return {
        "metric": metric,
        "label": label,
        "unit": unit,
        "old": old_val,
        "new": new_val,
        "delta": delta,
        "pct_change": _pct_change(old_val, new_val),
        "indicative_only": indicative_only,
        "note": note,
    }


def _metric_changed(entry: Dict[str, Any]) -> bool:
    """Return True when metric availability changed or finite delta is non-zero."""
    old_v = entry.get("old")
    new_v = entry.get("new")
    if (old_v is None) != (new_v is None):
        return True
    delta = entry.get("delta")
    return isinstance(delta, (int, float)) and not isinstance(delta, bool) and abs(float(delta)) > _FLOAT_EPS


def _extract_filesystem_shifts(
    manifest_a: Any,
    manifest_b: Any,
) -> Tuple[List[Dict[str, Any]], bool]:
    """Compare filesystem locality entries across both manifests.

    Returns ``(shifts, has_any_fs_locality)``.
    """
    fs_a = manifest_a.get("filesystem") if isinstance(manifest_a, dict) else None
    fs_b = manifest_b.get("filesystem") if isinstance(manifest_b, dict) else None
    dict_a = fs_a if isinstance(fs_a, dict) else {}
    dict_b = fs_b if isinstance(fs_b, dict) else {}

    preferred = ("run_dir", "output_dir", "tmpdir")
    extra_keys: Set[str] = set()
    for src in (dict_a, dict_b):
        for k, v in src.items():
            if k == "capture_state" or k in preferred:
                continue
            if isinstance(v, dict) and ("fstype" in v or "is_network" in v):
                extra_keys.add(k)

    ordered_keys = list(preferred) + sorted(extra_keys)
    shifts: List[Dict[str, Any]] = []
    has_any_fs = False

    for loc in ordered_keys:
        sec_a = dict_a.get(loc) if isinstance(dict_a.get(loc), dict) else None
        sec_b = dict_b.get(loc) if isinstance(dict_b.get(loc), dict) else None

        raw_fs_a = sec_a.get("fstype") if sec_a is not None else None
        raw_fs_b = sec_b.get("fstype") if sec_b is not None else None
        old_fstype = raw_fs_a.strip() if isinstance(raw_fs_a, str) and raw_fs_a.strip() else None
        new_fstype = raw_fs_b.strip() if isinstance(raw_fs_b, str) and raw_fs_b.strip() else None

        raw_net_a = sec_a.get("is_network") if sec_a is not None else None
        raw_net_b = sec_b.get("is_network") if sec_b is not None else None
        old_is_net = raw_net_a if isinstance(raw_net_a, bool) else None
        new_is_net = raw_net_b if isinstance(raw_net_b, bool) else None

        if old_fstype is None and new_fstype is None and old_is_net is None and new_is_net is None:
            continue
        has_any_fs = True

        if (old_fstype, old_is_net) != (new_fstype, new_is_net):
            shifts.append(
                {
                    "location": loc,
                    "old_fstype": old_fstype,
                    "new_fstype": new_fstype,
                    "old_is_network": old_is_net,
                    "new_is_network": new_is_net,
                    "local_to_network": (old_is_net is False and new_is_net is True),
                    "network_to_local": (old_is_net is True and new_is_net is False),
                }
            )

    return shifts, has_any_fs


def diff_contention(
    manifest_a: Dict[str, Any],
    manifest_b: Dict[str, Any],
) -> Dict[str, Any]:
    """Compare resource, timing, load, memory headroom, I/O, and filesystem locality signals."""
    from pubrun.status import classify_timing_semantics

    metrics: List[Dict[str, Any]] = []

    def _add(
        metric: str,
        label: str,
        unit: str,
        old_val: Optional[float],
        new_val: Optional[float],
        *,
        indicative_only: bool = False,
        note: Optional[str] = None,
    ) -> None:
        entry = _build_metric_entry(
            metric,
            label,
            unit,
            old_val,
            new_val,
            indicative_only=indicative_only,
            note=note,
        )
        if entry is not None:
            metrics.append(entry)

    # 1. Workload elapsed time (with clock/basis drift note)
    w_a = _extract_workload_seconds(manifest_a)
    w_b = _extract_workload_seconds(manifest_b)
    timing_note: Optional[str] = None
    if w_a is not None and w_b is not None:
        sem_a = classify_timing_semantics(
            manifest_a.get("timing") if isinstance(manifest_a, dict) else None
        )
        sem_b = classify_timing_semantics(
            manifest_b.get("timing") if isinstance(manifest_b, dict) else None
        )
        if (sem_a["elapsed_basis"], sem_a["duration_clock"]) != (
            sem_b["elapsed_basis"],
            sem_b["duration_clock"],
        ):
            old_basis = sem_a["elapsed_basis"] or "unknown"
            old_clock = sem_a["duration_clock"] or "unknown"
            new_basis = sem_b["elapsed_basis"] or "unknown"
            new_clock = sem_b["duration_clock"] or "unknown"
            timing_note = (
                f"timing definition changed ({old_basis}/{old_clock} -> {new_basis}/{new_clock})"
            )
    _add("workload_seconds", "Workload elapsed", "s", w_a, w_b, note=timing_note)

    # 2. Peak main and tree RSS & CPU
    _add(
        "peak_rss_bytes",
        "Peak RSS",
        "bytes",
        _nonneg_finite_float(_dict_get(manifest_a, "resources", "peak_rss_bytes")),
        _nonneg_finite_float(_dict_get(manifest_b, "resources", "peak_rss_bytes")),
    )
    _add(
        "peak_tree_rss_bytes",
        "Peak tree RSS",
        "bytes",
        _nonneg_finite_float(_dict_get(manifest_a, "resources", "peak_tree_rss_bytes")),
        _nonneg_finite_float(_dict_get(manifest_b, "resources", "peak_tree_rss_bytes")),
    )
    _add(
        "peak_cpu_percent",
        "Peak CPU",
        "%",
        _nonneg_finite_float(_dict_get(manifest_a, "resources", "peak_cpu_percent")),
        _nonneg_finite_float(_dict_get(manifest_b, "resources", "peak_cpu_percent")),
    )
    _add(
        "peak_tree_cpu_percent",
        "Peak tree CPU",
        "%",
        _nonneg_finite_float(_dict_get(manifest_a, "resources", "peak_tree_cpu_percent")),
        _nonneg_finite_float(_dict_get(manifest_b, "resources", "peak_tree_cpu_percent")),
    )

    # 3. System memory headroom
    _add(
        "system_memory_min_available_bytes",
        "System memory min available",
        "bytes",
        _nonneg_finite_float(
            _dict_get(manifest_a, "resources", "system_memory", "min_available", "available_bytes")
        ),
        _nonneg_finite_float(
            _dict_get(manifest_b, "resources", "system_memory", "min_available", "available_bytes")
        ),
    )
    _add(
        "system_memory_min_available_fraction",
        "System memory min available fraction",
        "fraction",
        _extract_sysmem_min_avail_fraction(manifest_a),
        _extract_sysmem_min_avail_fraction(manifest_b),
    )
    _add(
        "system_memory_start_available_bytes",
        "System memory start available",
        "bytes",
        _nonneg_finite_float(
            _dict_get(manifest_a, "resources", "system_memory", "start", "available_bytes")
        ),
        _nonneg_finite_float(
            _dict_get(manifest_b, "resources", "system_memory", "start", "available_bytes")
        ),
    )

    # 4. Load average and load per core
    _add(
        "load_average_max_1min",
        "Load average max (1m)",
        "load",
        _nonneg_finite_float(_dict_get(manifest_a, "resources", "load_average", "max_1min")),
        _nonneg_finite_float(_dict_get(manifest_b, "resources", "load_average", "max_1min")),
    )
    _add(
        "load_average_start_1min",
        "Load average start (1m)",
        "load",
        _nonneg_finite_float(_dict_get(manifest_a, "resources", "load_average", "start", "1min")),
        _nonneg_finite_float(_dict_get(manifest_b, "resources", "load_average", "start", "1min")),
    )
    _add(
        "load_per_core",
        "Load per logical core",
        "load/core",
        _extract_load_per_core(manifest_a),
        _extract_load_per_core(manifest_b),
    )

    # 5. Node-wide I/O wait (ALWAYS indicative_only with explicit node-wide caveat)
    _add(
        "system_iowait_pct_max",
        "System I/O wait max",
        "%",
        _nonneg_finite_float(_dict_get(manifest_a, "resources", "system_iowait_pct", "max")),
        _nonneg_finite_float(_dict_get(manifest_b, "resources", "system_iowait_pct", "max")),
        indicative_only=True,
        note=_IOWAIT_NOTE,
    )
    _add(
        "system_iowait_pct_last",
        "System I/O wait last",
        "%",
        _nonneg_finite_float(_dict_get(manifest_a, "resources", "system_iowait_pct", "last")),
        _nonneg_finite_float(_dict_get(manifest_b, "resources", "system_iowait_pct", "last")),
        indicative_only=True,
        note=_IOWAIT_NOTE,
    )

    # 6. Process I/O byte volume
    _add(
        "io_read_bytes",
        "Process I/O read",
        "bytes",
        _nonneg_finite_float(_dict_get(manifest_a, "resources", "io_counters", "delta", "read_bytes")),
        _nonneg_finite_float(_dict_get(manifest_b, "resources", "io_counters", "delta", "read_bytes")),
    )
    _add(
        "io_write_bytes",
        "Process I/O write",
        "bytes",
        _nonneg_finite_float(_dict_get(manifest_a, "resources", "io_counters", "delta", "write_bytes")),
        _nonneg_finite_float(_dict_get(manifest_b, "resources", "io_counters", "delta", "write_bytes")),
    )

    # 7. Filesystem locality shifts
    filesystem_shifts, has_any_fs = _extract_filesystem_shifts(manifest_a, manifest_b)

    has_changes = any(_metric_changed(m) for m in metrics) or bool(filesystem_shifts)

    # Build concise regression highlights when material shifts occur.
    highlights: List[str] = []
    for sh in filesystem_shifts:
        loc = sh["location"]
        old_fs = sh["old_fstype"] or "unknown"
        new_fs = sh["new_fstype"] or "unknown"
        if sh["local_to_network"]:
            highlights.append(
                f"Filesystem {loc} shifted from local ({old_fs}) to network ({new_fs})"
            )
        elif sh["network_to_local"]:
            highlights.append(
                f"Filesystem {loc} shifted from network ({old_fs}) to local ({new_fs})"
            )
        elif old_fs != new_fs:
            highlights.append(f"Filesystem {loc} changed type ({old_fs} -> {new_fs})")

    by_metric = {m["metric"]: m for m in metrics}
    lpc = by_metric.get("load_per_core")
    if lpc and lpc["delta"] is not None and lpc["new"] is not None:
        if lpc["delta"] > 0.25 and lpc["new"] >= 1.0:
            highlights.append(
                f"Node load per core rose to {lpc['new']:.2f} ({lpc['delta']:+.2f})"
            )
    mem_avail = by_metric.get("system_memory_min_available_bytes")
    if mem_avail and mem_avail["pct_change"] is not None and mem_avail["pct_change"] <= -20.0:
        highlights.append(
            f"System minimum available memory dropped by {abs(mem_avail['pct_change']):.1f}%"
        )
    iow = by_metric.get("system_iowait_pct_max")
    if iow and iow["delta"] is not None and iow["delta"] >= 5.0 and iow["new"] is not None:
        highlights.append(
            f"System I/O wait max increased to {iow['new']:.1f}% ({iow['delta']:+.1f} pp, node-wide, indicative only)"
        )

    return {
        "available": bool(metrics or has_any_fs),
        "has_changes": has_changes,
        "metrics": metrics,
        "filesystem_shifts": filesystem_shifts,
        "highlights": highlights,
    }


# ---------------------------------------------------------------------------
# 4. Opt-in read-only --git-diff analyzer
# ---------------------------------------------------------------------------

def _dirty_warning(dirty_a: Optional[bool], dirty_b: Optional[bool]) -> Optional[str]:
    if dirty_a is True and dirty_b is True:
        return (
            "Both runs had uncommitted local changes (dirty=True); "
            "git diff reflects committed history only."
        )
    if dirty_a is True:
        return (
            "Run A had uncommitted local changes (dirty=True); "
            "git diff reflects committed history only."
        )
    if dirty_b is True:
        return (
            "Run B had uncommitted local changes (dirty=True); "
            "git diff reflects committed history only."
        )
    return None


def _candidate_repo_dirs(
    git_a: Dict[str, Any],
    git_b: Dict[str, Any],
    cwd: Optional[Union[str, Path]],
) -> List[str]:
    """Build ordered, deduplicated existing candidate repo dirs from B, A, and *cwd*."""
    raw_candidates: List[Any] = [
        git_b.get("repo_root"),
        git_a.get("repo_root"),
        str(cwd) if cwd is not None else None,
    ]
    seen: Set[str] = set()
    resolved: List[str] = []
    for raw in raw_candidates:
        if not isinstance(raw, str):
            continue
        stripped = raw.strip()
        if not stripped or stripped.lower() in _REDACTED_PLACEHOLDERS:
            continue
        norm = os.path.abspath(stripped)
        dedup_key = os.path.normcase(norm)
        if dedup_key in seen:
            continue
        seen.add(dedup_key)
        if os.path.isdir(norm):
            resolved.append(norm)
    return resolved


def _safe_git_env() -> Dict[str, str]:
    env = dict(os.environ)
    for k in _GIT_ENV_STRIP_KEYS:
        env.pop(k, None)
    env["LC_ALL"] = "C"
    env["GIT_OPTIONAL_LOCKS"] = "0"
    return env


def _parse_numstat(output: str) -> Tuple[List[Dict[str, Any]], int, int]:
    """Parse ``git diff --numstat`` output, tolerating binary ``-\\t-\\t<path>`` entries."""
    files: List[Dict[str, Any]] = []
    total_ins = 0
    total_dels = 0
    for line in output.splitlines():
        if not line:
            continue
        parts = line.split("\t", 2)
        if len(parts) != 3:
            continue
        ins_raw, del_raw, path_str = parts
        if ins_raw == "-" or del_raw == "-":
            files.append(
                {
                    "path": path_str,
                    "insertions": 0,
                    "deletions": 0,
                    "binary": True,
                }
            )
            continue
        try:
            ins = int(ins_raw)
            dels = int(del_raw)
            binary = False
        except ValueError:
            ins = 0
            dels = 0
            binary = True
        total_ins += ins
        total_dels += dels
        files.append(
            {
                "path": path_str,
                "insertions": ins,
                "deletions": dels,
                "binary": binary,
            }
        )
    return files, total_ins, total_dels


def _stream_git_patch(
    repo_dir: str,
    sha_a: str,
    sha_b: str,
    env: Dict[str, str],
    deadline: float,
    max_patch_lines: int,
    max_patch_bytes: int,
) -> Tuple[str, bool, Optional[str]]:
    """Stream ``git diff`` incrementally up to *max_patch_lines* / *max_patch_bytes*.

    Returns ``(patch_text, patch_truncated, error_reason)``.
    """
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        return "", False, "git diff timed out"

    cmd = [
        "git",
        "-c",
        "core.fsmonitor=false",
        "-C",
        repo_dir,
        "diff",
        "--no-color",
        "--no-ext-diff",
        "--no-textconv",
        sha_a,
        sha_b,
        "--",
    ]
    proc: Any = None
    timed_out = threading.Event()
    timer: Optional[threading.Timer] = None

    def _on_timeout() -> None:
        timed_out.set()
        if proc is not None:
            try:
                proc.kill()
            except OSError:
                pass

    try:
        with _disable_spy_if_loaded():
            proc = subprocess.Popen(
                cmd,
                shell=False,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                env=env,
            )
    except FileNotFoundError:
        return "", False, "git binary not found"
    except OSError as exc:
        return "", False, f"failed to launch git diff: {exc}"

    chunks: List[bytes] = []
    total_bytes = 0
    truncated = False
    did_timeout = False

    try:
        timer = threading.Timer(max(0.001, remaining), _on_timeout)
        timer.daemon = True
        timer.start()

        stdout = proc.stdout
        if stdout is not None:
            read_limit = max(1, max_patch_bytes + 1)
            while True:
                if timed_out.is_set() or time.monotonic() >= deadline:
                    did_timeout = True
                    break
                raw_line = stdout.readline(read_limit)
                if not raw_line:
                    break
                if timed_out.is_set() or time.monotonic() >= deadline:
                    did_timeout = True
                    break
                if len(chunks) >= max_patch_lines:
                    truncated = True
                    break
                if total_bytes + len(raw_line) > max_patch_bytes:
                    avail = max_patch_bytes - total_bytes
                    if avail > 0:
                        chunks.append(raw_line[:avail])
                        total_bytes += avail
                    truncated = True
                    break
                chunks.append(raw_line)
                total_bytes += len(raw_line)
    finally:
        if timer is not None:
            timer.cancel()
        if proc is not None:
            if truncated or did_timeout or timed_out.is_set():
                try:
                    proc.terminate()
                except OSError:
                    pass
                try:
                    proc.wait(timeout=0.5)
                except subprocess.TimeoutExpired:
                    try:
                        proc.kill()
                    except OSError:
                        pass
                    try:
                        proc.wait(timeout=1.0)
                    except (subprocess.TimeoutExpired, OSError):
                        pass
                except OSError:
                    pass
            else:
                wait_rem = max(0.05, deadline - time.monotonic())
                try:
                    proc.wait(timeout=wait_rem)
                except subprocess.TimeoutExpired:
                    did_timeout = True
                    try:
                        proc.kill()
                    except OSError:
                        pass
                    try:
                        proc.wait(timeout=1.0)
                    except (subprocess.TimeoutExpired, OSError):
                        pass
                except OSError:
                    pass
            for pipe in (proc.stdout, proc.stderr):
                if pipe is not None:
                    try:
                        pipe.close()
                    except OSError:
                        pass

    if did_timeout or timed_out.is_set():
        return "", False, "git diff timed out"
    if not truncated and proc is not None and proc.returncode not in (0, None):
        return "", False, f"git diff exited with status {proc.returncode}"

    patch_text = b"".join(chunks).decode("utf-8", errors="replace")
    return patch_text, truncated, None


def compute_git_diff(
    manifest_a: Dict[str, Any],
    manifest_b: Dict[str, Any],
    *,
    cwd: Optional[Union[str, Path]] = None,
    timeout: float = 5.0,
    max_patch_lines: int = 200,
    max_patch_bytes: int = 65_536,
) -> Dict[str, Any]:
    """Compute a safe, read-only, bounded git diff between the commits recorded in two manifests."""
    git_a = manifest_a.get("git") if isinstance(manifest_a, dict) else None
    git_b = manifest_b.get("git") if isinstance(manifest_b, dict) else None
    dict_a = git_a if isinstance(git_a, dict) else {}
    dict_b = git_b if isinstance(git_b, dict) else {}

    dirty_a = dict_a.get("dirty") if isinstance(dict_a.get("dirty"), bool) else None
    dirty_b = dict_b.get("dirty") if isinstance(dict_b.get("dirty"), bool) else None
    warning = _dirty_warning(dirty_a, dirty_b)

    raw_a = dict_a.get("commit")
    raw_b = dict_b.get("commit")

    def _result(
        status: str,
        *,
        reason: Optional[str] = None,
        commit_a: Optional[str] = None,
        commit_b: Optional[str] = None,
        repo_root: Optional[str] = None,
        files_changed: int = 0,
        insertions: int = 0,
        deletions: int = 0,
        files: Optional[List[Dict[str, Any]]] = None,
        patch: str = "",
        patch_truncated: bool = False,
    ) -> Dict[str, Any]:
        return {
            "status": status,
            "reason": reason,
            "commit_a": commit_a,
            "commit_b": commit_b,
            "repo_root": repo_root,
            "dirty_a": dirty_a,
            "dirty_b": dirty_b,
            "dirty_warning": warning,
            "files_changed": files_changed,
            "insertions": insertions,
            "deletions": deletions,
            "files": files if files is not None else [],
            "patch": patch,
            "patch_truncated": patch_truncated,
        }

    if (
        not isinstance(raw_a, str)
        or not raw_a.strip()
        or not isinstance(raw_b, str)
        or not raw_b.strip()
    ):
        return _result(
            "unavailable",
            reason="Missing git commit hash in one or both manifests",
            commit_a=raw_a.strip() if isinstance(raw_a, str) and raw_a.strip() else None,
            commit_b=raw_b.strip() if isinstance(raw_b, str) and raw_b.strip() else None,
        )

    sha_a = raw_a.strip()
    sha_b = raw_b.strip()

    if not _HEX_SHA_RE.match(sha_a) or not _HEX_SHA_RE.match(sha_b):
        return _result(
            "unavailable",
            reason="Invalid git commit hash format (expected 7-64 hexadecimal characters)",
        )

    if sha_a.lower() == sha_b.lower():
        return _result(
            "same_commit",
            commit_a=sha_a,
            commit_b=sha_b,
        )

    candidates = _candidate_repo_dirs(dict_a, dict_b, cwd)
    if not candidates:
        return _result(
            "unavailable",
            reason="No accessible local git repository directory found",
            commit_a=sha_a,
            commit_b=sha_b,
        )

    eff_timeout = _pos_finite_float(timeout) or 5.0
    eff_max_lines = max(0, int(max_patch_lines))
    eff_max_bytes = max(0, int(max_patch_bytes))
    deadline = time.monotonic() + eff_timeout
    env = _safe_git_env()

    resolved_repo: Optional[str] = None
    numstat_stdout = ""
    last_reason = "Commits not found in local git repository"

    for repo_dir in candidates:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return _result(
                "unavailable",
                reason="git diff timed out",
                commit_a=sha_a,
                commit_b=sha_b,
            )

        numstat_cmd = [
            "git",
            "-c",
            "core.fsmonitor=false",
            "-C",
            repo_dir,
            "diff",
            "--numstat",
            "--no-color",
            "--no-ext-diff",
            "--no-textconv",
            sha_a,
            sha_b,
            "--",
        ]
        try:
            with _disable_spy_if_loaded():
                res = subprocess.run(
                    numstat_cmd,
                    shell=False,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    env=env,
                    timeout=remaining,
                )
        except FileNotFoundError:
            return _result(
                "unavailable",
                reason="git binary not found",
                commit_a=sha_a,
                commit_b=sha_b,
            )
        except subprocess.TimeoutExpired:
            return _result(
                "unavailable",
                reason="git diff timed out",
                commit_a=sha_a,
                commit_b=sha_b,
            )
        except OSError as exc:
            last_reason = f"git invocation failed: {exc}"
            continue

        if res.returncode == 0:
            resolved_repo = repo_dir
            numstat_stdout = res.stdout or ""
            break
        err_msg = (res.stderr or "").strip().splitlines()
        if err_msg:
            last_reason = f"Commits could not be diffed in local repository ({err_msg[0][:120]})"

    if resolved_repo is None:
        return _result(
            "unavailable",
            reason=last_reason,
            commit_a=sha_a,
            commit_b=sha_b,
        )

    files, total_ins, total_dels = _parse_numstat(numstat_stdout)

    if eff_max_lines == 0 or eff_max_bytes == 0:
        patch_text = ""
        patch_truncated = bool(files)
    else:
        patch_text, patch_truncated, patch_err = _stream_git_patch(
            resolved_repo,
            sha_a,
            sha_b,
            env,
            deadline,
            eff_max_lines,
            eff_max_bytes,
        )
        if patch_err is not None:
            return _result(
                "unavailable",
                reason=patch_err,
                commit_a=sha_a,
                commit_b=sha_b,
                repo_root=resolved_repo,
            )

    return _result(
        "ok",
        commit_a=sha_a,
        commit_b=sha_b,
        repo_root=resolved_repo,
        files_changed=len(files),
        insertions=total_ins,
        deletions=total_dels,
        files=files,
        patch=patch_text,
        patch_truncated=patch_truncated,
    )


# ---------------------------------------------------------------------------
# 5. Unified regression builder
# ---------------------------------------------------------------------------

def build_regression_deltas(
    manifest_a: Dict[str, Any],
    manifest_b: Dict[str, Any],
    *,
    run_dir_a: Optional[Union[str, Path]] = None,
    run_dir_b: Optional[Union[str, Path]] = None,
    include_git_diff: bool = False,
    cwd: Optional[Union[str, Path]] = None,
) -> Dict[str, Any]:
    """Assemble RFC 8259 JSON-safe regression deltas across all enabled analyzers."""
    result: Dict[str, Any] = {
        "phase_timing": diff_phase_timings(run_dir_a, run_dir_b),
        "data_files": diff_data_files(manifest_a, manifest_b),
        "contention": diff_contention(manifest_a, manifest_b),
    }
    if include_git_diff:
        result["git_diff"] = compute_git_diff(manifest_a, manifest_b, cwd=cwd)
    sanitized: Dict[str, Any] = _sanitize_json_floats(result)
    return sanitized
