"""Write-once immutable ``reconciliation.json`` sidecar serialization and loading.

Serializes strict RFC 8259 JSON with finite POSIX epoch float timestamps and
never reads, creates, or mutates ``manifest.json``.
"""
from __future__ import annotations

import errno
import json
import math
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from pubrun.capture.redaction import _redact_value_string_heuristics
from pubrun.reconcile.base import (
    CONFIDENCE_LEVELS,
    RECONCILIATION_RECORD_TYPE,
    RECONCILIATION_SCHEMA_VERSION,
    TERMINAL_RECONCILIATION_STATUSES,
    ReconciliationCandidate,
    ReconciliationObservation,
    _ADAPTER_NAME_RE,
    _REASON_TOKEN_RE,
)
from pubrun.writer import _fsync_directory, _sanitize_json_value

RECONCILIATION_FILENAME = "reconciliation.json"
_DETAIL_MAX_LENGTH = 500

_ANSI_ESC_RE = re.compile(
    r"\x1b(?:\[[0-9;?]*[ -/]*[@-~]|\][^\x07\x1b]*(?:\x07|\x1b\\))"
)

_HARDLINK_FALLBACK_ERRNOS = frozenset(
    code
    for code in (
        getattr(errno, "EPERM", None),
        getattr(errno, "EXDEV", None),
        getattr(errno, "ENOSYS", None),
        getattr(errno, "EOPNOTSUPP", None),
        getattr(errno, "ENOTSUP", None),
        getattr(errno, "EINVAL", None),
        getattr(errno, "EMLINK", None),
        getattr(errno, "EACCES", None),
    )
    if code is not None
)


class ReconciliationWriteError(OSError):
    """Raised when ``reconciliation.json`` cannot be written safely."""


def _is_valid_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_finite_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _validate_optional_epoch_float(value: Any, field_name: str) -> Optional[float]:
    if value is None:
        return None
    if not _is_finite_number(value):
        raise ValueError(
            f"{field_name} must be a finite numeric POSIX epoch timestamp or None, got {value!r}"
        )
    return float(value)


def _normalize_evidence_key(key: Any) -> str:
    if isinstance(key, str):
        return key
    if isinstance(key, bool):
        return "true" if key else "false"
    if key is None:
        return "null"
    if isinstance(key, (int, float)):
        if isinstance(key, float) and not math.isfinite(key):
            return "null"
        try:
            return json.dumps(key, allow_nan=False)
        except (TypeError, ValueError):
            return str(key)
    return str(key)


def _normalize_evidence(value: Any) -> Any:
    """Normalize evidence keys and values so strict ``json.dumps`` always succeeds."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, (list, tuple)):
        return [_normalize_evidence(item) for item in value]
    if isinstance(value, dict):
        explicit_str_keys = {k for k in value if isinstance(k, str)}
        normalized: Dict[str, Any] = {}
        for k, v in value.items():
            if isinstance(k, str):
                normalized[k] = _normalize_evidence(v)
            else:
                str_key = _normalize_evidence_key(k)
                if str_key in explicit_str_keys:
                    continue
                normalized[str_key] = _normalize_evidence(v)
        return normalized
    return str(value)


def _sanitize_detail(detail: Any) -> str:
    if not isinstance(detail, str):
        raise ValueError(f"observation.detail must be a string, got {type(detail).__name__}")
    cleaned = _ANSI_ESC_RE.sub("", detail)
    cleaned = "".join(" " if (ord(ch) < 32 or ord(ch) == 127) else ch for ch in cleaned)
    cleaned = " ".join(cleaned.split())
    try:
        redacted = _redact_value_string_heuristics(cleaned)
    except Exception:
        redacted = cleaned
    redacted = _ANSI_ESC_RE.sub("", redacted)
    redacted = "".join(" " if (ord(ch) < 32 or ord(ch) == 127) else ch for ch in redacted)
    redacted = " ".join(redacted.split())
    if len(redacted) > _DETAIL_MAX_LENGTH:
        redacted = redacted[: _DETAIL_MAX_LENGTH - 3] + "..."
    return redacted


def build_reconciliation_record(
    candidate: ReconciliationCandidate,
    observation: ReconciliationObservation,
    *,
    reconciled_at_utc: Optional[float] = None,
) -> Dict[str, Any]:
    """Validate and build a schema-conformant ``reconciliation.json`` record."""
    if observation.terminal is not True:
        raise ValueError("Cannot build reconciliation record for a non-terminal observation")
    if (
        not isinstance(observation.status, str)
        or observation.status not in TERMINAL_RECONCILIATION_STATUSES
    ):
        raise ValueError(
            f"Invalid terminal status {observation.status!r}: expected one of {TERMINAL_RECONCILIATION_STATUSES}"
        )
    if (
        not isinstance(observation.confidence, str)
        or observation.confidence not in CONFIDENCE_LEVELS
    ):
        raise ValueError(
            f"Invalid confidence {observation.confidence!r}: expected one of {CONFIDENCE_LEVELS}"
        )
    if (
        not isinstance(observation.adapter, str)
        or not _ADAPTER_NAME_RE.match(observation.adapter)
    ):
        raise ValueError(
            f"Invalid adapter name {observation.adapter!r}: must match {_ADAPTER_NAME_RE.pattern}"
        )
    if (
        not isinstance(observation.reason, str)
        or not _REASON_TOKEN_RE.match(observation.reason)
    ):
        raise ValueError(
            f"Invalid reason token {observation.reason!r}: must match {_REASON_TOKEN_RE.pattern}"
        )

    if reconciled_at_utc is None:
        reconciled_ts = float(time.time())
    else:
        validated_rec = _validate_optional_epoch_float(
            reconciled_at_utc, "reconciled_at_utc"
        )
        assert validated_rec is not None
        reconciled_ts = validated_rec

    if observation.started_at_utc is not None:
        started_ts = _validate_optional_epoch_float(
            observation.started_at_utc, "started_at_utc"
        )
    elif _is_finite_number(candidate.started_at_utc):
        started_ts = float(candidate.started_at_utc)  # type: ignore[arg-type]
    else:
        started_ts = None

    ended_ts = _validate_optional_epoch_float(
        observation.ended_at_utc, "ended_at_utc"
    )

    if observation.exit_code is None:
        exit_code: Optional[int] = None
    elif _is_valid_int(observation.exit_code):
        exit_code = observation.exit_code
    else:
        raise ValueError(
            f"exit_code must be an integer or None, got {observation.exit_code!r}"
        )

    if observation.signal is None:
        sig: Optional[int] = None
    elif _is_valid_int(observation.signal) and observation.signal >= 1:
        sig = observation.signal
    else:
        raise ValueError(
            f"signal must be an integer >= 1 or None, got {observation.signal!r}"
        )

    if observation.signal_name is None:
        signal_name: Optional[str] = None
    elif isinstance(observation.signal_name, str):
        signal_name = observation.signal_name
    else:
        raise ValueError(
            f"signal_name must be a string or None, got {observation.signal_name!r}"
        )

    if observation.elapsed_seconds is None:
        elapsed: Optional[float] = None
    elif (
        _is_finite_number(observation.elapsed_seconds)
        and float(observation.elapsed_seconds) >= 0.0
    ):
        elapsed = float(observation.elapsed_seconds)
    else:
        raise ValueError(
            f"elapsed_seconds must be a finite non-negative number or None, got {observation.elapsed_seconds!r}"
        )

    if not isinstance(observation.evidence, dict):
        raise ValueError(
            f"observation.evidence must be a dict, got {type(observation.evidence).__name__}"
        )

    detail = _sanitize_detail(observation.detail)
    sanitized_evidence = _normalize_evidence(
        _sanitize_json_value(observation.evidence)
    )
    run_id = candidate.run_id if isinstance(candidate.run_id, str) else None

    return {
        "schema_version": RECONCILIATION_SCHEMA_VERSION,
        "record_type": RECONCILIATION_RECORD_TYPE,
        "run_id": run_id,
        "reconciled_at_utc": reconciled_ts,
        "adapter": observation.adapter,
        "status": observation.status,
        "reason": observation.reason,
        "confidence": observation.confidence,
        "final": True,
        "detail": detail,
        "exit_code": exit_code,
        "signal": sig,
        "signal_name": signal_name,
        "started_at_utc": started_ts,
        "ended_at_utc": ended_ts,
        "elapsed_seconds": elapsed,
        "evidence": sanitized_evidence,
    }


def load_reconciliation(run_dir: Path) -> Optional[Dict[str, Any]]:
    """Read and validate an existing ``reconciliation.json`` sidecar, or return ``None``."""
    try:
        base_dir = Path(run_dir)
        if base_dir.is_symlink() or not base_dir.is_dir():
            return None
        sidecar_path = base_dir / RECONCILIATION_FILENAME
        if sidecar_path.is_symlink() or not sidecar_path.is_file():
            return None
        with open(sidecar_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception:
        return None

    if not isinstance(data, dict):
        return None
    if data.get("schema_version") != RECONCILIATION_SCHEMA_VERSION:
        return None
    if data.get("record_type") != RECONCILIATION_RECORD_TYPE:
        return None
    if data.get("status") not in TERMINAL_RECONCILIATION_STATUSES:
        return None
    if data.get("final") is not True:
        return None
    if not _is_finite_number(data.get("reconciled_at_utc")):
        return None
    adapter = data.get("adapter")
    if not isinstance(adapter, str) or not _ADAPTER_NAME_RE.match(adapter):
        return None
    reason = data.get("reason")
    if not isinstance(reason, str) or not _REASON_TOKEN_RE.match(reason):
        return None
    confidence = data.get("confidence")
    if not isinstance(confidence, str) or confidence not in CONFIDENCE_LEVELS:
        return None
    detail = data.get("detail")
    if not isinstance(detail, str) or len(detail) > _DETAIL_MAX_LENGTH:
        return None
    if not isinstance(data.get("evidence"), dict):
        return None
    return data


def _write_exclusive_fallback(dest_path: Path, payload_bytes: bytes) -> None:
    """Create ``dest_path`` exclusively without following symlinks and fsync its contents."""
    flags = (
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_BINARY", 0)
    )
    try:
        fd = os.open(str(dest_path), flags, 0o644)
    except FileExistsError:
        if dest_path.is_symlink():
            raise ReconciliationWriteError(
                f"Refusing to write {RECONCILIATION_FILENAME}: target is a symlink: {dest_path}"
            )
        raise
    except OSError as exc:
        eloop = getattr(errno, "ELOOP", None)
        if (eloop is not None and exc.errno == eloop) or dest_path.is_symlink():
            raise ReconciliationWriteError(
                f"Refusing to write {RECONCILIATION_FILENAME}: target is a symlink: {dest_path}"
            ) from exc
        raise

    write_succeeded = False
    try:
        view = memoryview(payload_bytes)
        written = 0
        while written < len(view):
            chunk = os.write(fd, view[written:])
            if chunk <= 0:
                raise ReconciliationWriteError(
                    f"Short write while creating {dest_path}"
                )
            written += chunk
        os.fsync(fd)
        write_succeeded = True
    finally:
        os.close(fd)
        if not write_succeeded:
            try:
                dest_path.unlink()
            except OSError:
                pass


def write_reconciliation(run_dir: Path, record: Dict[str, Any]) -> Path:
    """Persist ``reconciliation.json`` atomically and write-once without touching ``manifest.json``."""
    if not isinstance(record, dict):
        raise ValueError(
            f"reconciliation record must be a dict, got {type(record).__name__}"
        )

    base_dir = Path(run_dir)
    if base_dir.is_symlink() or not base_dir.is_dir():
        raise ReconciliationWriteError(
            f"Refusing to write {RECONCILIATION_FILENAME}: run_dir is not a real directory: {base_dir}"
        )

    dest_path = base_dir / RECONCILIATION_FILENAME
    if dest_path.is_symlink():
        raise ReconciliationWriteError(
            f"Refusing to write {RECONCILIATION_FILENAME}: target is a symlink: {dest_path}"
        )
    if dest_path.exists():
        raise FileExistsError(
            f"{RECONCILIATION_FILENAME} already exists: {dest_path}"
        )

    sanitized = _sanitize_json_value(record)
    payload = json.dumps(sanitized, indent=2, sort_keys=True, allow_nan=False) + "\n"
    payload_bytes = payload.encode("utf-8")

    tmp_path = base_dir / f".reconciliation.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp"
    try:
        with open(tmp_path, "wb") as fh:
            fh.write(payload_bytes)
            fh.flush()
            os.fsync(fh.fileno())

        try:
            os.link(str(tmp_path), str(dest_path))
        except FileExistsError:
            if dest_path.is_symlink():
                raise ReconciliationWriteError(
                    f"Refusing to write {RECONCILIATION_FILENAME}: target is a symlink: {dest_path}"
                )
            raise
        except OSError as exc:
            if (
                isinstance(exc, PermissionError)
                or exc.errno in _HARDLINK_FALLBACK_ERRNOS
            ):
                _write_exclusive_fallback(dest_path, payload_bytes)
            else:
                raise
    finally:
        try:
            tmp_path.unlink()
        except OSError:
            pass

    _fsync_directory(base_dir)
    return dest_path
