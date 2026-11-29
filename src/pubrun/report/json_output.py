"""Shared strict RFC 8259 JSON and JSONL envelope emitter for pubrun CLI read commands.

This module uses only the Python standard library (with a lazy lookup of
``pubrun.__version__`` when building envelopes) so importing it never loads
``pubrun.core``, ``pubrun.writer``, ``pubrun.capture``, or ``pubrun.tui``.
"""

import errno
import io
import json
import math
import os
from pathlib import PurePath
import sys
from typing import Any, Dict, Iterable, Iterator, List, Optional, Set, TextIO, Tuple

CLI_JSON_SCHEMA_VERSION = "1.0"

__all__ = [
    "CLI_JSON_SCHEMA_VERSION",
    "resolve_output_format",
    "sanitize_strict_json",
    "build_json_envelope",
    "dumps_strict_json",
    "dumps_strict_jsonl_line",
    "emit_json",
    "emit_jsonl",
    "iter_diff_jsonl_records",
    "flatten_config_records",
]


def _get_pubrun_version() -> str:
    """Return ``pubrun.__version__`` via a lazy import."""
    import pubrun

    return str(pubrun.__version__)


def _path_to_str(value: Any) -> str:
    """Convert a ``PurePath`` or ``os.PathLike`` value to ``str``."""
    raw_path = os.fspath(value)
    if isinstance(raw_path, bytes):
        return os.fsdecode(raw_path)
    return str(raw_path)


def _normalize_json_key(key: Any) -> Any:
    """Normalize dictionary keys before strict RFC 8259 JSON serialization."""
    if isinstance(key, float) and not math.isfinite(key):
        return "null"
    if isinstance(key, (PurePath, os.PathLike)):
        return _path_to_str(key)
    return key


def resolve_output_format(as_json: bool, as_jsonl: bool) -> Optional[str]:
    """Validate and resolve CLI ``--json`` and ``--jsonl`` output flags.

    Args:
        as_json: True when ``--json`` was requested.
        as_jsonl: True when ``--jsonl`` was requested.

    Returns:
        ``"json"``, ``"jsonl"``, or ``None`` for human-readable text output.

    Raises:
        ValueError: If both ``as_json`` and ``as_jsonl`` are True.
    """
    if as_json and as_jsonl:
        raise ValueError("--json and --jsonl cannot be combined.")
    if as_json:
        return "json"
    if as_jsonl:
        return "jsonl"
    return None


def sanitize_strict_json(value: Any, _seen: Optional[Set[int]] = None) -> Any:
    """Recursively sanitize values for strict RFC 8259 JSON serialization.

    Replaces non-finite floats (``NaN``, ``Inf``, ``-Inf``) with ``None``,
    converts ``PurePath`` and ``os.PathLike`` values and dictionary keys to
    ``str``, converts tuples to lists, preserves ``bool`` and finite numbers,
    allows shared non-circular references, and raises ``ValueError`` on
    circular container references.
    """
    if isinstance(value, bool):
        return value
    if isinstance(value, float):
        return None if not math.isfinite(value) else value
    if isinstance(value, (PurePath, os.PathLike)):
        return _path_to_str(value)
    if isinstance(value, dict):
        obj_id = id(value)
        seen = set() if _seen is None else _seen
        if obj_id in seen:
            raise ValueError("Circular reference detected")
        seen.add(obj_id)
        try:
            return {
                _normalize_json_key(k): sanitize_strict_json(v, seen)
                for k, v in value.items()
            }
        finally:
            seen.discard(obj_id)
    if isinstance(value, (list, tuple)):
        obj_id = id(value)
        seen = set() if _seen is None else _seen
        if obj_id in seen:
            raise ValueError("Circular reference detected")
        seen.add(obj_id)
        try:
            return [sanitize_strict_json(item, seen) for item in value]
        finally:
            seen.discard(obj_id)
    return value


def build_json_envelope(
    payload: Dict[str, Any],
    *,
    schema_version: str = CLI_JSON_SCHEMA_VERSION,
    pubrun_version: Optional[str] = None,
) -> Dict[str, Any]:
    """Wrap a payload dictionary in the versioned pubrun CLI JSON envelope.

    Returns a new dictionary without mutating ``payload``. Places
    ``schema_version`` first and ``pubrun_version`` second, then copies all
    remaining keys from ``payload`` in insertion order. Preserves an existing
    non-empty, non-whitespace string ``schema_version`` from ``payload``;
    ignores ``None``, empty, or whitespace-only ``schema_version`` and any
    ``pubrun_version`` inside ``payload``.

    Raises:
        TypeError: If ``payload`` is not a ``dict``.
    """
    if not isinstance(payload, dict):
        raise TypeError(f"payload must be a dict, got {type(payload).__name__}")

    raw_schema = payload.get("schema_version")
    resolved_schema = (
        raw_schema
        if isinstance(raw_schema, str) and bool(raw_schema.strip())
        else schema_version
    )
    resolved_version = (
        _get_pubrun_version() if pubrun_version is None else pubrun_version
    )

    envelope: Dict[str, Any] = {
        "schema_version": resolved_schema,
        "pubrun_version": resolved_version,
    }
    for key, value in payload.items():
        if key in ("schema_version", "pubrun_version"):
            continue
        envelope[key] = value
    return envelope


def dumps_strict_json(payload: Any, *, indent: Optional[int] = 2) -> str:
    """Serialize ``payload`` as strict RFC 8259 JSON."""
    return json.dumps(
        sanitize_strict_json(payload),
        indent=indent,
        allow_nan=False,
        default=str,
    )


def dumps_strict_jsonl_line(payload: Any) -> str:
    """Serialize ``payload`` as one compact, ASCII-safe RFC 8259 JSONL line."""
    return json.dumps(
        sanitize_strict_json(payload),
        indent=None,
        separators=(",", ":"),
        allow_nan=False,
        default=str,
    )


def _is_broken_pipe_error(exc: OSError) -> bool:
    """Return True for broken-pipe write errors across POSIX and Windows."""
    if isinstance(exc, BrokenPipeError):
        return True
    if exc.errno == errno.EPIPE:
        return True
    if sys.platform == "win32" and exc.errno == errno.EINVAL:
        return True
    return False


def _neutralize_broken_stdout(out: TextIO) -> None:
    """Redirect a broken ``sys.stdout`` descriptor to ``os.devnull``.

    Leaves caller-supplied or non-file-descriptor streams untouched.
    """
    if out is not sys.stdout:
        return
    try:
        stdout_fd = out.fileno()
    except (OSError, ValueError, AttributeError):
        return
    devnull_fd: Optional[int] = None
    try:
        devnull_fd = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull_fd, stdout_fd)
    except (OSError, ValueError, AttributeError):
        pass
    finally:
        if devnull_fd is not None:
            try:
                os.close(devnull_fd)
            except OSError:
                pass
    flush_failed = False
    try:
        out.flush()
    except (OSError, ValueError):
        flush_failed = True
    if sys.platform == "win32" or flush_failed:
        try:
            out.close()
        except (OSError, ValueError):
            pass
        sys.stdout = io.StringIO()


def emit_json(
    payload: Dict[str, Any],
    *,
    stream: Optional[TextIO] = None,
    schema_version: str = CLI_JSON_SCHEMA_VERSION,
    pubrun_version: Optional[str] = None,
    indent: Optional[int] = 2,
) -> None:
    """Wrap ``payload`` in the versioned envelope and write strict JSON to ``stream``."""
    out = sys.stdout if stream is None else stream
    envelope = build_json_envelope(
        payload,
        schema_version=schema_version,
        pubrun_version=pubrun_version,
    )
    rendered = dumps_strict_json(envelope, indent=indent) + "\n"
    try:
        out.write(rendered)
        out.flush()
    except OSError as exc:
        if not _is_broken_pipe_error(exc):
            raise
        _neutralize_broken_stdout(out)


def emit_jsonl(
    records: Iterable[Dict[str, Any]],
    *,
    stream: Optional[TextIO] = None,
    schema_version: str = CLI_JSON_SCHEMA_VERSION,
    pubrun_version: Optional[str] = None,
) -> None:
    """Stream versioned strict RFC 8259 JSONL records to ``stream``.

    Writes zero bytes when ``records`` is empty and stops consuming the
    iterable immediately if ``BrokenPipeError`` occurs.
    """
    out = sys.stdout if stream is None else stream
    resolved_version = (
        _get_pubrun_version() if pubrun_version is None else pubrun_version
    )
    for record in records:
        envelope = build_json_envelope(
            record,
            schema_version=schema_version,
            pubrun_version=resolved_version,
        )
        line = dumps_strict_jsonl_line(envelope) + "\n"
        try:
            out.write(line)
            out.flush()
        except OSError as exc:
            if not _is_broken_pipe_error(exc):
                raise
            _neutralize_broken_stdout(out)
            return


def iter_diff_jsonl_records(
    diff_report: Dict[str, Any],
    *,
    run_a: str,
    run_b: str,
    depth: str,
    show_same: bool = False,
) -> Iterator[Dict[str, Any]]:
    """Yield deterministic JSONL records from a manifest diff report.

    Iterates buckets in order ``("added", "removed", "modified")`` plus
    ``"same"`` when ``show_same`` is True, sorting keys lexicographically
    within each bucket and skipping missing or non-dict buckets.
    """
    if not isinstance(diff_report, dict):
        return

    buckets: Tuple[str, ...] = (
        ("added", "removed", "modified", "same")
        if show_same
        else ("added", "removed", "modified")
    )

    for bucket_name in buckets:
        bucket = diff_report.get(bucket_name)
        if not isinstance(bucket, dict):
            continue
        for field in sorted(bucket.keys(), key=str):
            value = bucket[field]
            if bucket_name == "added":
                yield {
                    "run_a": run_a,
                    "run_b": run_b,
                    "depth": depth,
                    "change": "added",
                    "field": field,
                    "new": value,
                }
            elif bucket_name == "removed":
                yield {
                    "run_a": run_a,
                    "run_b": run_b,
                    "depth": depth,
                    "change": "removed",
                    "field": field,
                    "old": value,
                }
            elif bucket_name == "modified":
                if isinstance(value, dict):
                    yield {
                        "run_a": run_a,
                        "run_b": run_b,
                        "depth": depth,
                        "change": "modified",
                        "field": field,
                        "old": value.get("old"),
                        "new": value.get("new"),
                        "detail": value,
                    }
                else:
                    yield {
                        "run_a": run_a,
                        "run_b": run_b,
                        "depth": depth,
                        "change": "modified",
                        "field": field,
                        "detail": value,
                    }
            else:
                yield {
                    "run_a": run_a,
                    "run_b": run_b,
                    "depth": depth,
                    "change": "same",
                    "field": field,
                    "value": value,
                }


def flatten_config_records(
    config: Dict[str, Any],
    *,
    config_source: str,
    provenance: Optional[Dict[str, Any]] = None,
    run_dir: Optional[str] = None,
    finalized: Optional[bool] = None,
) -> List[Dict[str, Any]]:
    """Flatten a nested configuration dict into sorted leaf JSONL records.

    Empty nested dictionaries emit no records. Circular nested dictionaries
    raise ``ValueError("Circular reference detected")``.
    """
    if not isinstance(config, dict):
        raise TypeError(f"config must be a dict, got {type(config).__name__}")

    leaves: List[Tuple[str, Any]] = []
    seen: Set[int] = set()

    def _walk(node: Dict[str, Any], prefix: str) -> None:
        node_id = id(node)
        if node_id in seen:
            raise ValueError("Circular reference detected")
        seen.add(node_id)
        try:
            for key, value in node.items():
                dotted = f"{prefix}{key}"
                if isinstance(value, dict):
                    _walk(value, f"{dotted}.")
                else:
                    leaves.append((dotted, value))
        finally:
            seen.discard(node_id)

    _walk(config, "")
    leaves.sort(key=lambda item: item[0])

    records: List[Dict[str, Any]] = []
    for dotted_key, value in leaves:
        record: Dict[str, Any] = {
            "config_source": config_source,
            "key": dotted_key,
            "value": value,
        }
        if run_dir is not None:
            record["run_dir"] = run_dir
        if finalized is not None:
            record["finalized"] = finalized
        if isinstance(provenance, dict):
            info = provenance.get(dotted_key)
            if isinstance(info, dict):
                record["layer"] = info.get("layer")
                record["overrides"] = list(info.get("overrides") or [])
        records.append(record)
    return records
