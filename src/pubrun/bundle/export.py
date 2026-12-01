"""Self-contained portable zip/tar.gz provenance bundle exporter and verifier.

Collects allowlisted regular run artifacts with policy-checked parent
``meta_ref`` hydration, redacts every member via ``pubrun.bundle.redact``,
gates the entire bundle through ``check_bundle_members_share_safe`` before
writing any archive bytes, atomically writes deterministic ``.zip`` or
scrubbed-header ``.tar.gz`` archives, and verifies archives purely in memory.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass
from datetime import datetime, timezone
import gzip
import hashlib
import io
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tarfile
import time
from typing import Any, Dict, IO, List, Mapping, Optional, Sequence, Set, Tuple
import uuid
import zipfile
import zlib

from pubrun.bundle.redact import (
    redact_config_for_bundle,
    redact_events_jsonl_for_bundle,
    redact_json_document_for_bundle,
    redact_manifest_for_bundle,
    redact_text_for_bundle,
)
from pubrun.bundle.rocrate import build_rocrate_metadata, validate_rocrate_graph
from pubrun.bundle.share_safety import (
    BUNDLE_SHARE_SAFETY_VERSION,
    REDACTED,
    IdentityContext,
    ShareSafetyFinding,
    ShareSafetyReport,
    check_bundle_members_share_safe,
)

_BUNDLE_SCHEMA_VERSION = "1.0"
_BUNDLE_TYPE = "pubrun-bundle"
_DEFAULT_MAX_LOG_BYTES = 50 * 1024 * 1024
_DEFAULT_MAX_UNCOMPRESSED_BYTES = 256 * 1024 * 1024
_DEFAULT_MAX_MEMBERS = 10_000
_MAX_GZIP_MEMBERS = 1000
_READ_CHUNK_BYTES = 64 * 1024

_HYDRABLE_SECTIONS: Tuple[str, ...] = (
    "hardware",
    "process",
    "python",
    "packages",
    "environment",
    "git",
    "host",
)

_LOG_FILENAMES: Tuple[str, ...] = ("stdout.log", "stderr.log", "console.log")
_SAFE_RUN_ID_RE = re.compile(r"[^A-Za-z0-9._-]+")
_WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:")

_MEDIA_TYPES: Dict[str, str] = {
    ".json": "application/json",
    ".jsonl": "application/x-ndjson",
    ".md": "text/markdown",
    ".tex": "application/x-tex",
    ".log": "text/plain",
    ".txt": "text/plain",
}


class BundleError(Exception):
    """Base error raised for bundle export or collection failures."""


class BundleShareSafetyError(BundleError):
    """Raised when the fail-closed share-safety gate refuses a bundle export.

    Carries the full structured ``ShareSafetyReport`` on ``.report`` without
    echoing any raw leaked path, username, hostname, or secret in ``str(exc)``.
    """

    def __init__(self, report: ShareSafetyReport, message: Optional[str] = None) -> None:
        self.report: ShareSafetyReport = report
        if message is None:
            rule_ids = sorted({f.rule_id for f in report.findings})
            rules_note = ", ".join(rule_ids[:6])
            if len(rule_ids) > 6:
                rules_note += ", ..."
            suffix = f" [{rules_note}]" if rules_note else ""
            message = (
                f"Bundle export refused by share-safety gate: "
                f"{len(report.findings)} finding(s){suffix}; zero archive files written."
            )
        super().__init__(message)


class BundleVerificationError(BundleError):
    """Error type associated with bundle archive verification failures."""


@dataclass(frozen=True)
class BundleExportOptions:
    """Configuration options controlling provenance bundle export."""

    output_path: Optional[Path] = None
    format: Optional[str] = None
    ro_crate: bool = False
    license_id: Optional[str] = None
    bundle_name: Optional[str] = None
    include_logs: bool = False
    include_events: bool = True
    max_log_bytes: int = _DEFAULT_MAX_LOG_BYTES
    redact_literals: Tuple[str, ...] = ()
    redact_patterns: Tuple[str, ...] = ()
    force: bool = False
    created_at_utc: Optional[float] = None
    max_events_bytes: int = _DEFAULT_MAX_LOG_BYTES
    max_uncompressed_bytes: int = _DEFAULT_MAX_UNCOMPRESSED_BYTES


@dataclass(frozen=True)
class BundleExportResult:
    """Summary returned after a share-safe bundle archive is atomically written."""

    output_path: Path
    format: str
    share_safe: bool
    share_safety_version: int
    ro_crate: bool
    run_ids: Tuple[str, ...]
    file_count: int
    total_bytes: int
    archive_bytes: int
    files: Tuple[Dict[str, Any], ...]
    warnings: Tuple[str, ...]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "output_path": str(self.output_path),
            "format": self.format,
            "share_safe": self.share_safe,
            "share_safety_version": self.share_safety_version,
            "ro_crate": self.ro_crate,
            "run_ids": list(self.run_ids),
            "file_count": self.file_count,
            "total_bytes": self.total_bytes,
            "archive_bytes": self.archive_bytes,
            "files": [dict(entry) for entry in self.files],
            "warnings": list(self.warnings),
        }


@dataclass(frozen=True)
class BundleVerifyResult:
    """Result returned by standalone in-memory bundle archive verification."""

    archive_path: Path
    format: Optional[str]
    valid: bool
    share_safe: bool
    share_safety_version: int
    ro_crate_present: bool
    ro_crate_valid: Optional[bool]
    file_count: int
    run_ids: Tuple[str, ...]
    errors: Tuple[str, ...]
    share_safety_findings: Tuple[ShareSafetyFinding, ...]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "archive_path": str(self.archive_path),
            "format": self.format,
            "valid": self.valid,
            "share_safe": self.share_safe,
            "share_safety_version": self.share_safety_version,
            "ro_crate_present": self.ro_crate_present,
            "ro_crate_valid": self.ro_crate_valid,
            "file_count": self.file_count,
            "run_ids": list(self.run_ids),
            "errors": list(self.errors),
            "share_safety_findings": [f.to_dict() for f in self.share_safety_findings],
        }


def _sanitize_archive_run_id(raw_run_id: str) -> str:
    cleaned = _SAFE_RUN_ID_RE.sub("_", str(raw_run_id).strip()).strip("._-")
    if not cleaned or cleaned in (".", ".."):
        return "run"
    return cleaned[:80]


def infer_bundle_format(
    output_path: Optional[Path],
    explicit_format: Optional[str],
) -> str:
    """Resolve the archive format (``"zip"`` or ``"tar.gz"``) from flags or path suffix."""
    if explicit_format is not None:
        if not isinstance(explicit_format, str):
            raise ValueError("Bundle format must be 'zip' or 'tar.gz'")
        norm = explicit_format.strip().lower()
        if norm in ("zip", "tar.gz"):
            return norm
        raise ValueError(
            f"Unsupported bundle format {explicit_format!r}; expected 'zip' or 'tar.gz'"
        )
    if output_path is not None:
        name = Path(output_path).name.lower()
        if name.endswith(".tar.gz") or name.endswith(".tgz"):
            return "tar.gz"
        if name.endswith(".zip"):
            return "zip"
    return "zip"


def default_bundle_filename(
    run_ids: Sequence[str],
    fmt: str,
    *,
    created_at_utc: Optional[float] = None,
) -> str:
    """Return a deterministic, non-identifying default bundle filename."""
    resolved_fmt = infer_bundle_format(None, fmt)
    ext = "tar.gz" if resolved_fmt == "tar.gz" else "zip"
    if len(run_ids) == 1:
        safe_id = _sanitize_archive_run_id(run_ids[0])
        return f"pubrun-bundle-{safe_id}.{ext}"
    ts = _resolve_created_timestamp(created_at_utc)
    stamp = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y%m%d-%H%M%SZ")
    return f"pubrun-bundle-{len(run_ids)}runs-{stamp}.{ext}"


def _resolve_created_timestamp(created_at_utc: Optional[float]) -> float:
    if created_at_utc is None:
        return time.time()
    if (
        isinstance(created_at_utc, bool)
        or not isinstance(created_at_utc, (int, float))
        or not math.isfinite(created_at_utc)
    ):
        raise ValueError("created_at_utc must be a finite numeric epoch timestamp")
    val = float(created_at_utc)
    try:
        datetime.fromtimestamp(val, tz=timezone.utc)
    except (ValueError, OverflowError, OSError) as exc:
        raise ValueError(
            f"created_at_utc is outside the supported UTC timestamp range: {exc}"
        ) from exc
    return val


def _media_type_for_path(posix_path: str) -> str:
    suffix = PurePosixPath(posix_path).suffix.lower()
    return _MEDIA_TYPES.get(suffix, "application/octet-stream")


def _reject_nonfinite_json_constant(_token: str) -> Any:
    raise ValueError("non-RFC-8259 JSON constant is not allowed")


def _parse_strict_json(text: str) -> Any:
    return json.loads(text, parse_constant=_reject_nonfinite_json_constant)


def _dump_strict_json_bytes(data: Any) -> bytes:
    from pubrun.writer import _sanitize_json_value

    sanitized = _sanitize_json_value(data)
    payload = json.dumps(sanitized, indent=2, allow_nan=False) + "\n"
    return payload.encode("utf-8")


def _read_allowlisted_regular_file(
    run_dir: Path,
    resolved_run_dir: Path,
    filename: str,
    *,
    required: bool = False,
    max_bytes: Optional[int] = None,
    limit_name: str = "max_log_bytes",
) -> Optional[bytes]:
    """Read an allowlisted regular file directly inside ``run_dir`` safely.

    Rejects symlinks, non-regular files (directories, FIFOs, devices), paths
    resolving outside ``run_dir``, and oversized files.
    """
    candidate = run_dir / filename
    try:
        st = os.lstat(candidate)
    except FileNotFoundError:
        if required:
            raise BundleError(f"Required file {filename!r} is missing in run directory")
        return None
    except OSError as exc:
        raise BundleError(f"Unable to inspect {filename!r}: {exc}") from exc

    if stat.S_ISLNK(st.st_mode):
        raise BundleError(f"Allowlisted file {filename!r} must not be a symlink")
    if not stat.S_ISREG(st.st_mode):
        raise BundleError(f"Allowlisted entry {filename!r} is not a regular file")

    try:
        resolved_candidate = candidate.resolve()
        resolved_candidate.relative_to(resolved_run_dir)
    except (OSError, ValueError) as exc:
        raise BundleError(f"Allowlisted file {filename!r} resolves outside run directory") from exc

    file_label = "Log file" if limit_name == "max_log_bytes" else "Allowlisted file"
    if max_bytes is not None and st.st_size > max_bytes:
        raise BundleError(
            f"{file_label} {filename!r} exceeds {limit_name} ({st.st_size} > {max_bytes} bytes)"
        )

    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(str(candidate), flags)
    except OSError as exc:
        raise BundleError(f"Unable to open {filename!r}: {exc}") from exc

    try:
        fst = os.fstat(fd)
        if not stat.S_ISREG(fst.st_mode):
            raise BundleError(f"Allowlisted entry {filename!r} is not a regular file")
        with os.fdopen(fd, "rb") as fh:
            fd = -1
            if max_bytes is not None:
                data = fh.read(max_bytes + 1)
                if len(data) > max_bytes:
                    raise BundleError(
                        f"{file_label} {filename!r} exceeds {limit_name} ({max_bytes} bytes)"
                    )
                return data
            return fh.read()
    finally:
        if fd >= 0:
            try:
                os.close(fd)
            except OSError:
                pass


def _strip_is_hydrated(manifest: Dict[str, Any]) -> Dict[str, Any]:
    """Remove transient ``is_hydrated`` markers so bundled manifests match the JSON schema."""
    cleaned = copy.deepcopy(manifest)
    for sec_name in _HYDRABLE_SECTIONS:
        sec = cleaned.get(sec_name)
        if isinstance(sec, dict):
            sec.pop("is_hydrated", None)
    return cleaned


def _scrub_hydration_warning(
    warning: str,
    *,
    meta_ref: Optional[str],
    resolved_path: Optional[str],
    identity: IdentityContext,
    config: Optional[Dict[str, Any]],
) -> str:
    """Scrub raw ``meta_ref``/``resolved_path`` literals and identity/path leaks from warnings."""
    text = warning
    raw_literals: List[str] = []
    for candidate in (resolved_path, meta_ref):
        if isinstance(candidate, str) and candidate.strip():
            raw_literals.append(candidate)
    raw_literals.sort(key=lambda s: (-len(s), s))
    for lit in raw_literals:
        if lit in text:
            text = text.replace(lit, REDACTED)
    return redact_text_for_bundle(text, identity=identity, config=config)


def _zip_date_time(created_at_ts: float) -> Tuple[int, int, int, int, int, int]:
    dt = datetime.fromtimestamp(created_at_ts, tz=timezone.utc)
    if dt.year < 1980:
        return (1980, 1, 1, 0, 0, 0)
    if dt.year > 2107:
        return (2107, 12, 31, 23, 59, 58)
    return (dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second)


def _write_archive_atomically(
    output_path: Path,
    fmt: str,
    members: Mapping[str, bytes],
    *,
    created_at_ts: float,
) -> int:
    """Write a deterministic ``.zip`` or scrubbed-header ``.tar.gz`` atomically."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = output_path.parent / (
        f".{output_path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp"
    )
    sorted_names = sorted(members.keys())
    try:
        with open(tmp_path, "wb") as raw_f:
            if fmt == "zip":
                zip_dt = _zip_date_time(created_at_ts)
                with zipfile.ZipFile(
                    raw_f,
                    mode="w",
                    compression=zipfile.ZIP_DEFLATED,
                ) as zf:
                    for name in sorted_names:
                        zi = zipfile.ZipInfo(filename=name, date_time=zip_dt)
                        zi.compress_type = zipfile.ZIP_DEFLATED
                        zi.create_system = 3
                        zi.external_attr = (0o100644 & 0xFFFF) << 16
                        zf.writestr(zi, members[name], compress_type=zipfile.ZIP_DEFLATED)
            elif fmt == "tar.gz":
                gz_mtime = min(0xFFFFFFFF, max(0, int(created_at_ts)))
                tar_mtime = gz_mtime
                with gzip.GzipFile(
                    filename="",
                    mode="wb",
                    fileobj=raw_f,
                    mtime=gz_mtime,
                ) as gz_f:
                    with tarfile.open(
                        fileobj=gz_f,
                        mode="w",
                        format=tarfile.PAX_FORMAT,
                    ) as tf:
                        for name in sorted_names:
                            data = members[name]
                            ti = tarfile.TarInfo(name=name)
                            ti.size = len(data)
                            ti.type = tarfile.REGTYPE
                            ti.mode = 0o644
                            ti.mtime = tar_mtime
                            ti.uid = 0
                            ti.gid = 0
                            ti.uname = ""
                            ti.gname = ""
                            ti.pax_headers = {}
                            tf.addfile(ti, io.BytesIO(data))
            else:
                raise ValueError(f"Unsupported bundle format: {fmt!r}")
            raw_f.flush()
            os.fsync(raw_f.fileno())

        for _attempt in range(10 if os.name == "nt" else 1):
            try:
                os.replace(str(tmp_path), str(output_path))
                break
            except PermissionError:
                if os.name != "nt" or _attempt == 9:
                    raise
                time.sleep(0.005 * (_attempt + 1))
    finally:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass

    return output_path.stat().st_size


@dataclass
class _CollectedRun:
    run_dir: Path
    raw_manifest: Dict[str, Any]
    hydrated_manifest_raw: Dict[str, Any]
    hydrated_stripped: Dict[str, Any]
    hydration_status: str
    inherited_sections: List[str]
    hydration_warnings: List[str]
    hydration_meta_ref: Optional[str]
    hydration_resolved_path: Optional[str]
    mismatch_hostnames: List[str]
    config_doc: Optional[Dict[str, Any]]
    reconciliation_doc: Any
    has_reconciliation: bool
    events_raw: Optional[str]
    methods_md_raw: Optional[str]
    methods_tex_raw: Optional[str]
    logs_raw: Dict[str, str]


def export_bundle(
    run_dirs: Sequence[Path],
    options: BundleExportOptions,
    *,
    config: Optional[Dict[str, Any]] = None,
) -> BundleExportResult:
    """Export one or more tracked runs into a fail-closed share-safe provenance bundle."""
    if not run_dirs:
        raise BundleError("At least one run directory must be provided")
    for opt_name, opt_val in (
        ("max_log_bytes", options.max_log_bytes),
        ("max_events_bytes", options.max_events_bytes),
        ("max_uncompressed_bytes", options.max_uncompressed_bytes),
    ):
        if not isinstance(opt_val, int) or isinstance(opt_val, bool) or opt_val < 0:
            raise ValueError(f"{opt_name} must be a non-negative integer")

    created_at_ts = _resolve_created_timestamp(options.created_at_utc)
    explicit_output = Path(options.output_path) if options.output_path is not None else None
    fmt = infer_bundle_format(explicit_output, options.format)

    if (
        explicit_output is not None
        and (explicit_output.exists() or explicit_output.is_symlink())
        and not options.force
    ):
        raise FileExistsError(
            f"Destination archive already exists: {explicit_output} (use force=True to overwrite)"
        )

    # Validate runtime + user-supplied redaction literals/patterns early.
    base_identity = IdentityContext.from_manifest_and_runtime(
        None,
        include_runtime=True,
        extra_literals=options.redact_literals,
        extra_patterns=options.redact_patterns,
    )

    from pubrun.config import resolve_config
    from pubrun.report.methods import generate_report
    from pubrun.report.utils import hydrate_manifest_with_report
    import pubrun

    resolved_config: Dict[str, Any] = config if config is not None else resolve_config()
    pubrun_version = str(pubrun.__version__)

    # Pass 1: Validate directories, collect allowlisted regular files, and hydrate manifests.
    collected: List[_CollectedRun] = []
    raw_bytes_read = 0

    def _read_bounded_run_file(
        run_dir: Path,
        resolved_run_dir: Path,
        filename: str,
        *,
        required: bool = False,
        per_file_max: Optional[int] = None,
        per_file_limit_name: str = "max_log_bytes",
    ) -> Optional[bytes]:
        nonlocal raw_bytes_read
        effective_max = per_file_max
        limit_name = per_file_limit_name
        if options.max_uncompressed_bytes > 0:
            remaining = max(0, options.max_uncompressed_bytes - raw_bytes_read)
            if effective_max is None or remaining < effective_max:
                effective_max = remaining
                limit_name = "max_uncompressed_bytes"
        data = _read_allowlisted_regular_file(
            run_dir,
            resolved_run_dir,
            filename,
            required=required,
            max_bytes=effective_max,
            limit_name=limit_name,
        )
        if data is not None:
            raw_bytes_read += len(data)
            if (
                options.max_uncompressed_bytes > 0
                and raw_bytes_read > options.max_uncompressed_bytes
            ):
                raise BundleError(
                    f"Allowlisted file {filename!r} exceeds max_uncompressed_bytes "
                    f"({raw_bytes_read} > {options.max_uncompressed_bytes} bytes)"
                )
        return data

    for raw_dir in run_dirs:
        run_dir = Path(raw_dir)
        if not run_dir.exists() or not run_dir.is_dir():
            raise BundleError(f"Run directory does not exist or is not a directory: {run_dir}")
        resolved_run_dir = run_dir.resolve()

        manifest_bytes = _read_bounded_run_file(
            run_dir,
            resolved_run_dir,
            "manifest.json",
            required=True,
            per_file_limit_name="max_uncompressed_bytes",
        )
        assert manifest_bytes is not None
        try:
            manifest_text = manifest_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise BundleError(f"manifest.json is not valid UTF-8: {exc}") from exc
        try:
            parsed_manifest = json.loads(manifest_text)
        except json.JSONDecodeError as exc:
            raise BundleError(f"manifest.json is not valid JSON: {exc}") from exc
        if not isinstance(parsed_manifest, dict):
            raise BundleError("manifest.json top-level JSON value must be an object")

        raw_manifest = copy.deepcopy(parsed_manifest)
        hydrated_manifest, hyd_warnings, hyd_report = hydrate_manifest_with_report(
            str(run_dir / "manifest.json"),
            raw_manifest,
        )
        hydrated_manifest_raw = copy.deepcopy(hydrated_manifest)
        hydrated_stripped = _strip_is_hydrated(hydrated_manifest)

        mismatch_hostnames: List[str] = []
        for mismatch in hyd_report.identity_mismatches:
            if isinstance(mismatch, Mapping) and mismatch.get("field") == "host.hostname":
                for side in ("parent", "child"):
                    val = mismatch.get(side)
                    if isinstance(val, str) and val.strip():
                        mismatch_hostnames.append(val.strip())

        config_doc: Optional[Dict[str, Any]] = None
        cfg_bytes = _read_bounded_run_file(
            run_dir,
            resolved_run_dir,
            "config.resolved.json",
            required=False,
            per_file_limit_name="max_uncompressed_bytes",
        )
        if cfg_bytes is not None:
            try:
                cfg_parsed = json.loads(cfg_bytes.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise BundleError(f"config.resolved.json is not valid UTF-8 JSON: {exc}") from exc
            if not isinstance(cfg_parsed, dict):
                raise BundleError("config.resolved.json top-level JSON value must be an object")
            config_doc = cfg_parsed

        reconciliation_doc: Any = None
        has_reconciliation = False
        rec_bytes = _read_bounded_run_file(
            run_dir,
            resolved_run_dir,
            "reconciliation.json",
            required=False,
            per_file_limit_name="max_uncompressed_bytes",
        )
        if rec_bytes is not None:
            try:
                reconciliation_doc = json.loads(rec_bytes.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise BundleError(f"reconciliation.json is not valid UTF-8 JSON: {exc}") from exc
            has_reconciliation = True

        events_raw: Optional[str] = None
        if options.include_events:
            ev_bytes = _read_bounded_run_file(
                run_dir,
                resolved_run_dir,
                "events.jsonl",
                required=False,
                per_file_max=options.max_events_bytes,
                per_file_limit_name="max_events_bytes",
            )
            if ev_bytes is not None:
                try:
                    events_raw = ev_bytes.decode("utf-8")
                except UnicodeDecodeError as exc:
                    raise BundleError(f"events.jsonl is not valid UTF-8: {exc}") from exc

        methods_md_raw: Optional[str] = None
        md_bytes = _read_bounded_run_file(
            run_dir,
            resolved_run_dir,
            "methods.md",
            required=False,
            per_file_limit_name="max_uncompressed_bytes",
        )
        if md_bytes is not None:
            try:
                methods_md_raw = md_bytes.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise BundleError(f"methods.md is not valid UTF-8: {exc}") from exc

        methods_tex_raw: Optional[str] = None
        tex_bytes = _read_bounded_run_file(
            run_dir,
            resolved_run_dir,
            "methods.tex",
            required=False,
            per_file_limit_name="max_uncompressed_bytes",
        )
        if tex_bytes is not None:
            try:
                methods_tex_raw = tex_bytes.decode("utf-8")
            except UnicodeDecodeError as exc:
                raise BundleError(f"methods.tex is not valid UTF-8: {exc}") from exc

        logs_raw: Dict[str, str] = {}
        if options.include_logs:
            for log_name in _LOG_FILENAMES:
                log_bytes = _read_bounded_run_file(
                    run_dir,
                    resolved_run_dir,
                    log_name,
                    required=False,
                    per_file_max=options.max_log_bytes,
                    per_file_limit_name="max_log_bytes",
                )
                if log_bytes is not None:
                    logs_raw[log_name] = log_bytes.decode("utf-8", errors="replace")

        collected.append(
            _CollectedRun(
                run_dir=run_dir,
                raw_manifest=raw_manifest,
                hydrated_manifest_raw=hydrated_manifest_raw,
                hydrated_stripped=hydrated_stripped,
                hydration_status=hyd_report.status,
                inherited_sections=list(hyd_report.inherited_sections),
                hydration_warnings=list(hyd_warnings),
                hydration_meta_ref=hyd_report.meta_ref,
                hydration_resolved_path=hyd_report.resolved_path,
                mismatch_hostnames=mismatch_hostnames,
                config_doc=config_doc,
                reconciliation_doc=reconciliation_doc,
                has_reconciliation=has_reconciliation,
                events_raw=events_raw,
                methods_md_raw=methods_md_raw,
                methods_tex_raw=methods_tex_raw,
                logs_raw=logs_raw,
            )
        )

    # Pass 2: Build combined IdentityContext across all raw + hydrated manifests and runtime.
    identity_parts: List[IdentityContext] = [base_identity]
    for item in collected:
        identity_parts.append(
            IdentityContext.from_manifest_and_runtime(item.raw_manifest, include_runtime=False)
        )
        identity_parts.append(
            IdentityContext.from_manifest_and_runtime(
                item.hydrated_manifest_raw, include_runtime=False
            )
        )
        for h in item.mismatch_hostnames:
            identity_parts.append(
                IdentityContext.from_manifest_and_runtime(
                    {"host": {"hostname": h}},
                    include_runtime=False,
                )
            )
        item.raw_manifest = {}
        item.hydrated_manifest_raw = {}
    combined_identity = IdentityContext.merge(identity_parts)

    # Pass 3: Assign collision-free safe archive run IDs, redact every member, and collect metadata.
    used_safe_ids: Set[str] = set()
    members: Dict[str, bytes] = {}
    uncompressed_member_bytes = 0

    def _add_member(member_path: str, payload: bytes) -> None:
        nonlocal uncompressed_member_bytes
        uncompressed_member_bytes += len(payload)
        if (
            options.max_uncompressed_bytes > 0
            and uncompressed_member_bytes > options.max_uncompressed_bytes
        ):
            raise BundleError(
                f"Bundle uncompressed payload exceeds max_uncompressed_bytes "
                f"({uncompressed_member_bytes} > {options.max_uncompressed_bytes} bytes)"
            )
        members[member_path] = payload

    redacted_runs: List[Tuple[str, Dict[str, Any]]] = []
    bundle_runs_meta: List[Dict[str, Any]] = []
    all_warnings: List[str] = []
    run_ids_out: List[str] = []

    for item in collected:
        redacted_manifest, _redaction_counts = redact_manifest_for_bundle(
            item.hydrated_stripped,
            identity=combined_identity,
            config=resolved_config,
        )
        item.hydrated_stripped = {}

        raw_run_id: Any = None
        run_sec = redacted_manifest.get("run") if isinstance(redacted_manifest, dict) else None
        if isinstance(run_sec, dict):
            raw_run_id = run_sec.get("run_id")
        if not isinstance(raw_run_id, str) or not raw_run_id.strip():
            fallback_name = redact_text_for_bundle(
                item.run_dir.name,
                identity=combined_identity,
                config=resolved_config,
            )
            raw_run_id = fallback_name

        base_safe_id = _sanitize_archive_run_id(raw_run_id)
        safe_run_id = base_safe_id
        suffix = 2
        while safe_run_id in used_safe_ids:
            safe_run_id = f"{base_safe_id}-{suffix}"
            suffix += 1
        used_safe_ids.add(safe_run_id)
        run_ids_out.append(safe_run_id)
        redacted_runs.append((safe_run_id, redacted_manifest))

        prefix = f"runs/{safe_run_id}"
        _add_member(f"{prefix}/manifest.json", _dump_strict_json_bytes(redacted_manifest))

        if item.config_doc is not None:
            redacted_cfg = redact_config_for_bundle(
                item.config_doc,
                identity=combined_identity,
                config=resolved_config,
            )
            item.config_doc = None
            _add_member(f"{prefix}/config.resolved.json", _dump_strict_json_bytes(redacted_cfg))

        if item.has_reconciliation:
            redacted_rec = redact_json_document_for_bundle(
                item.reconciliation_doc,
                identity=combined_identity,
                config=resolved_config,
                schema_document=True,
            )
            item.reconciliation_doc = None
            _add_member(f"{prefix}/reconciliation.json", _dump_strict_json_bytes(redacted_rec))

        if item.events_raw is not None:
            try:
                redacted_events = redact_events_jsonl_for_bundle(
                    item.events_raw,
                    identity=combined_identity,
                    config=resolved_config,
                )
            except ValueError as exc:
                raise BundleError(f"events.jsonl contains malformed JSON: {exc}") from exc
            finally:
                item.events_raw = None
            _add_member(f"{prefix}/events.jsonl", redacted_events.encode("utf-8"))

        has_methods_md = item.methods_md_raw is not None
        has_methods_tex = item.methods_tex_raw is not None

        if item.methods_md_raw is not None:
            redacted_md = redact_text_for_bundle(
                item.methods_md_raw,
                identity=combined_identity,
                config=resolved_config,
            )
            item.methods_md_raw = None
            _add_member(f"{prefix}/methods.md", redacted_md.encode("utf-8"))

        if item.methods_tex_raw is not None:
            redacted_tex = redact_text_for_bundle(
                item.methods_tex_raw,
                identity=combined_identity,
                config=resolved_config,
            )
            item.methods_tex_raw = None
            _add_member(f"{prefix}/methods.tex", redacted_tex.encode("utf-8"))

        if not has_methods_md and not has_methods_tex:
            generated_md = generate_report(redacted_manifest, format_type="markdown")
            redacted_gen_md = redact_text_for_bundle(
                generated_md,
                identity=combined_identity,
                config=resolved_config,
            )
            _add_member(f"{prefix}/methods.md", redacted_gen_md.encode("utf-8"))

        for log_name, log_text in sorted(item.logs_raw.items()):
            redacted_log = redact_text_for_bundle(
                log_text,
                identity=combined_identity,
                config=resolved_config,
            )
            _add_member(f"{prefix}/{log_name}", redacted_log.encode("utf-8"))
        item.logs_raw.clear()

        scrubbed_run_warnings = [
            _scrub_hydration_warning(
                w,
                meta_ref=item.hydration_meta_ref,
                resolved_path=item.hydration_resolved_path,
                identity=combined_identity,
                config=resolved_config,
            )
            for w in item.hydration_warnings
        ]
        all_warnings.extend(scrubbed_run_warnings)

        bundle_runs_meta.append(
            {
                "run_id": safe_run_id,
                "archive_dir": prefix,
                "hydration_status": item.hydration_status,
                "inherited_sections": item.inherited_sections,
                "warnings": scrubbed_run_warnings,
            }
        )
    collected.clear()

    # Resolve final output path (checking overwrite protection if default name was computed).
    output_path = (
        explicit_output
        if explicit_output is not None
        else Path(default_bundle_filename(run_ids_out, fmt, created_at_utc=created_at_ts))
    )
    if (output_path.exists() or output_path.is_symlink()) and not options.force:
        raise FileExistsError(
            f"Destination archive already exists: {output_path} (use force=True to overwrite)"
        )

    # Pass 4: Build bundle_manifest.json and optional ro-crate-metadata.json.
    run_file_entries: List[Dict[str, Any]] = []
    for member_path in sorted(members.keys()):
        payload = members[member_path]
        run_file_entries.append(
            {
                "path": member_path,
                "sha256": hashlib.sha256(payload).hexdigest(),
                "size_bytes": len(payload),
                "media_type": _media_type_for_path(member_path),
            }
        )

    created_at_iso = datetime.fromtimestamp(created_at_ts, tz=timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    bundle_manifest: Dict[str, Any] = {
        "schema_version": _BUNDLE_SCHEMA_VERSION,
        "bundle_type": _BUNDLE_TYPE,
        "pubrun_version": pubrun_version,
        "created_at_utc": created_at_iso,
        "format": fmt,
        "share_safe": True,
        "share_safety_version": BUNDLE_SHARE_SAFETY_VERSION,
        "redacted": True,
        "ro_crate": bool(options.ro_crate),
        "runs": bundle_runs_meta,
        "files": run_file_entries,
    }
    bundle_manifest_bytes = _dump_strict_json_bytes(bundle_manifest)
    _add_member("bundle_manifest.json", bundle_manifest_bytes)

    if options.ro_crate:
        bm_entry = {
            "path": "bundle_manifest.json",
            "sha256": hashlib.sha256(bundle_manifest_bytes).hexdigest(),
            "size_bytes": len(bundle_manifest_bytes),
            "media_type": "application/json",
        }
        rocrate_file_entries = [bm_entry] + run_file_entries
        rocrate_doc = build_rocrate_metadata(
            bundle_manifest,
            redacted_runs,
            rocrate_file_entries,
            created_at_utc=created_at_ts,
            bundle_name=options.bundle_name,
            license_id=options.license_id,
        )
        _add_member("ro-crate-metadata.json", _dump_strict_json_bytes(rocrate_doc))

    total_uncompressed_bytes = sum(len(v) for v in members.values())
    if (
        options.max_uncompressed_bytes > 0
        and total_uncompressed_bytes > options.max_uncompressed_bytes
    ):
        raise BundleError(
            f"Bundle uncompressed payload exceeds max_uncompressed_bytes "
            f"({total_uncompressed_bytes} > {options.max_uncompressed_bytes} bytes)"
        )

    # Pass 5: Fail-closed share-safety gate across EVERY archive member BEFORE creating any file.
    safety_report = check_bundle_members_share_safe(
        members,
        identity=combined_identity,
        config=resolved_config,
    )
    if not safety_report.safe:
        raise BundleShareSafetyError(safety_report)

    # Pass 6: Atomic write of deterministic archive.
    archive_bytes = _write_archive_atomically(
        output_path,
        fmt,
        members,
        created_at_ts=created_at_ts,
    )

    all_file_entries = tuple(
        {
            "path": p,
            "sha256": hashlib.sha256(members[p]).hexdigest(),
            "size_bytes": len(members[p]),
            "media_type": _media_type_for_path(p),
        }
        for p in sorted(members.keys())
    )
    total_bytes = sum(len(payload) for payload in members.values())

    return BundleExportResult(
        output_path=output_path,
        format=fmt,
        share_safe=True,
        share_safety_version=BUNDLE_SHARE_SAFETY_VERSION,
        ro_crate=bool(options.ro_crate),
        run_ids=tuple(run_ids_out),
        file_count=len(members),
        total_bytes=total_bytes,
        archive_bytes=archive_bytes,
        files=all_file_entries,
        warnings=tuple(all_warnings),
    )


def _validate_archive_member_path(name: str) -> Optional[str]:
    """Validate that an archive member name is a safe relative POSIX file path."""
    if not isinstance(name, str) or not name:
        return "archive member name must be a non-empty string"
    if "\x00" in name:
        return "archive member name contains NUL byte"
    if "\\" in name:
        return f"archive member name contains backslash: {name!r}"
    if name.startswith("/"):
        return f"archive member name must not be absolute: {name!r}"
    if _WINDOWS_DRIVE_RE.match(name):
        return f"archive member name must not contain a Windows drive prefix: {name!r}"
    if name.endswith("/"):
        return f"archive member name must be a regular file, not a directory: {name!r}"
    parts = name.split("/")
    for part in parts:
        if part in ("", ".", ".."):
            return f"archive member name contains unsafe path segment: {name!r}"
    return None


class _DecompressionLimitError(Exception):
    """Internal signal raised when stream decompression exceeds configured bounds."""


class _BoundedDecompressStream:
    """File-like wrapper bounding total decompressed bytes read from a gzip stream."""

    def __init__(self, stream: Any, max_bytes: int) -> None:
        self._stream = stream
        self._max_bytes = max_bytes
        self._bytes_read = 0

    def read(self, size: int = -1) -> bytes:
        remaining = self._max_bytes - self._bytes_read
        if remaining < 0:
            raise _DecompressionLimitError()
        if size is None or size < 0:
            to_read = remaining + 1
        else:
            to_read = min(size, remaining + 1)
        chunk = self._stream.read(to_read)
        if not chunk:
            return b""
        self._bytes_read += len(chunk)
        if self._bytes_read > self._max_bytes:
            raise _DecompressionLimitError()
        return chunk


def _read_bounded_member_stream(
    stream: IO[bytes],
    *,
    remaining_budget: int,
) -> Tuple[Optional[bytes], int]:
    """Read a member stream in bounded chunks; returns ``(bytes | None, bytes_read)``."""
    buf = bytearray()
    total = 0
    while True:
        chunk = stream.read(_READ_CHUNK_BYTES)
        if not chunk:
            break
        total += len(chunk)
        if total > remaining_budget:
            return None, total
        buf.extend(chunk)
    return bytes(buf), total


def _detect_archive_format(archive_path: Path) -> Tuple[Optional[str], Optional[str]]:
    """Detect ``"zip"`` or ``"tar.gz"`` from magic bytes with suffix fallback."""
    try:
        with open(archive_path, "rb") as fh:
            magic = fh.read(4)
    except OSError as exc:
        return None, f"Unable to read archive: {exc}"

    if len(magic) >= 4 and magic[:4] in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08"):
        return "zip", None
    if len(magic) >= 2 and magic[:2] == b"\x1f\x8b":
        return "tar.gz", None

    lower = archive_path.name.lower()
    if lower.endswith(".zip"):
        return "zip", None
    if lower.endswith(".tar.gz") or lower.endswith(".tgz"):
        return "tar.gz", None
    return None, "Unrecognized or corrupt archive format (expected .zip or .tar.gz)"


def _read_zip_in_memory(
    archive_path: Path,
    *,
    max_uncompressed_bytes: int,
    max_members: int,
) -> Tuple[Dict[str, bytes], List[str], bool]:
    """Safely inspect and load zip archive members into memory without disk extraction."""
    members: Dict[str, bytes] = {}
    errors: List[str] = []
    aborted = False
    total_uncompressed = 0

    try:
        with zipfile.ZipFile(archive_path, mode="r") as zf:
            infos = zf.infolist()
            if len(infos) > max_members:
                errors.append(
                    f"Archive member count {len(infos)} exceeds max_members ({max_members})"
                )
                return members, errors, True

            seen: Set[str] = set()
            for info in infos:
                name = info.filename
                if info.flag_bits & 0x1:
                    errors.append(f"Encrypted zip member is not allowed: {name!r}")
                    continue

                if info.is_dir():
                    errors.append(f"Zip archive contains directory entry: {name!r}")
                    continue

                unix_mode = (info.external_attr >> 16) & 0xFFFF
                if unix_mode != 0:
                    if stat.S_ISLNK(unix_mode):
                        errors.append(f"Zip symlink member is not allowed: {name!r}")
                        continue
                    fmt_bits = stat.S_IFMT(unix_mode)
                    if fmt_bits != 0 and not stat.S_ISREG(unix_mode):
                        errors.append(
                            f"Zip member has non-regular file mode: {name!r}"
                        )
                        continue

                path_err = _validate_archive_member_path(name)
                if path_err is not None:
                    errors.append(path_err)
                    continue

                if name in seen:
                    errors.append(f"Duplicate archive member name: {name!r}")
                    continue
                seen.add(name)

                remaining = max_uncompressed_bytes - total_uncompressed
                with zf.open(info, mode="r") as member_fh:
                    payload, read_len = _read_bounded_member_stream(
                        member_fh, remaining_budget=remaining
                    )
                if payload is None:
                    errors.append(
                        f"Archive uncompressed size exceeds max_uncompressed_bytes "
                        f"({max_uncompressed_bytes} bytes)"
                    )
                    aborted = True
                    break
                total_uncompressed += read_len
                members[name] = payload
    except (
        zipfile.BadZipFile,
        zipfile.LargeZipFile,
        zlib.error,
        RuntimeError,
        EOFError,
        OSError,
        ValueError,
    ) as exc:
        errors.append(f"Corrupt or unreadable zip archive: {exc}")
        aborted = True

    return members, errors, aborted


def _inspect_gzip_header(
    archive_path: Path,
    *,
    stream_cap: int = _DEFAULT_MAX_UNCOMPRESSED_BYTES,
) -> List[str]:
    """Inspect every concatenated gzip member header for FNAME metadata within bounds."""
    effective_cap = max(0, stream_cap)
    errors: List[str] = []
    try:
        with open(archive_path, "rb") as fh:
            pending = b""
            eof = False
            total_decompressed = 0
            member_idx = 0

            def _fill(needed: int) -> None:
                nonlocal pending, eof
                while not eof and len(pending) < needed:
                    chunk = fh.read(_READ_CHUNK_BYTES)
                    if not chunk:
                        eof = True
                        break
                    pending += chunk

            while True:
                _fill(10)
                if member_idx == 0:
                    if len(pending) < 10 or pending[:2] != b"\x1f\x8b":
                        return ["Invalid gzip header in .tar.gz archive"]
                else:
                    if not pending:
                        break
                    if len(pending) < 10 or pending[:2] != b"\x1f\x8b":
                        all_nul = not pending.strip(b"\x00")
                        while all_nul and not eof:
                            chunk = fh.read(_READ_CHUNK_BYTES)
                            if not chunk:
                                eof = True
                                break
                            if chunk.strip(b"\x00"):
                                all_nul = False
                                break
                        if all_nul:
                            break
                        errors.append("Invalid gzip header in trailing .tar.gz member")
                        break

                if member_idx >= _MAX_GZIP_MEMBERS:
                    errors.append(
                        f"Gzip archive member count exceeds limit ({_MAX_GZIP_MEMBERS})"
                    )
                    break

                hdr = pending[:10]
                if hdr[2] != 8:
                    errors.append(f"Unsupported gzip compression method: {hdr[2]}")
                    break

                flg = hdr[3]
                if flg & 0x08:
                    fname_err = (
                        "Gzip header embeds FNAME filename metadata (flags & 0x08 is set)"
                    )
                    if fname_err not in errors:
                        errors.append(fname_err)

                decomp = zlib.decompressobj(16 + zlib.MAX_WBITS)
                buf = pending
                pending = b""
                try:
                    while not decomp.eof:
                        if not buf:
                            if eof:
                                break
                            buf = fh.read(_READ_CHUNK_BYTES)
                            if not buf:
                                eof = True
                                break
                        remaining = effective_cap - total_decompressed
                        max_out = min(_READ_CHUNK_BYTES, remaining + 1)
                        out = decomp.decompress(buf, max_out)
                        total_decompressed += len(out)
                        if total_decompressed > effective_cap:
                            errors.append(
                                f"Archive uncompressed stream exceeds max_uncompressed_bytes "
                                f"limit ({effective_cap} bytes)"
                            )
                            return errors
                        while decomp.unconsumed_tail and not decomp.eof:
                            prev_tail = decomp.unconsumed_tail
                            remaining = effective_cap - total_decompressed
                            max_out = min(_READ_CHUNK_BYTES, remaining + 1)
                            out = decomp.decompress(prev_tail, max_out)
                            total_decompressed += len(out)
                            if total_decompressed > effective_cap:
                                errors.append(
                                    f"Archive uncompressed stream exceeds max_uncompressed_bytes "
                                    f"limit ({effective_cap} bytes)"
                                )
                                return errors
                            if not out and decomp.unconsumed_tail == prev_tail:
                                errors.append(
                                    "Corrupt gzip stream in .tar.gz archive: decompressor stalled"
                                )
                                return errors
                        buf = b""
                    if not decomp.eof:
                        errors.append("Truncated or corrupt gzip member in .tar.gz archive")
                        break
                except zlib.error as exc:
                    errors.append(f"Corrupt gzip stream in .tar.gz archive: {exc}")
                    break

                pending = decomp.unused_data
                member_idx += 1
    except OSError as exc:
        return [f"Unable to read gzip header: {exc}"]
    return errors


def _read_targz_in_memory(
    archive_path: Path,
    *,
    max_uncompressed_bytes: int,
    max_members: int,
) -> Tuple[Dict[str, bytes], List[str], bool]:
    """Safely inspect and load tar.gz archive members into memory without disk extraction."""
    # Cap total decompressed tar stream (payload + headers/padding) to block raw gzip bombs.
    stream_cap = max_uncompressed_bytes + max(1024 * 1024, min(max_members, 100_000) * 4096)

    members: Dict[str, bytes] = {}
    errors: List[str] = _inspect_gzip_header(archive_path, stream_cap=stream_cap)
    aborted = False
    total_uncompressed = 0
    member_count = 0

    if any(
        "exceeds max_uncompressed_bytes" in err or "member count exceeds limit" in err
        for err in errors
    ):
        return members, errors, True

    try:
        with open(archive_path, "rb") as raw_f:
            with gzip.GzipFile(filename="", mode="rb", fileobj=raw_f) as gz_f:
                bounded_stream: Any = _BoundedDecompressStream(gz_f, stream_cap)
                with tarfile.open(fileobj=bounded_stream, mode="r|") as tf:
                    seen: Set[str] = set()
                    for ti in tf:
                        member_count += 1
                        if member_count > max_members:
                            errors.append(
                                f"Archive member count exceeds max_members ({max_members})"
                            )
                            aborted = True
                            break

                        name = ti.name
                        if ti.issym() or ti.islnk():
                            errors.append(
                                f"Tar symlink or hardlink member is not allowed: {name!r}"
                            )
                            continue
                        if not ti.isreg():
                            errors.append(
                                f"Tar non-regular member is not allowed: {name!r}"
                            )
                            continue

                        path_err = _validate_archive_member_path(name)
                        if path_err is not None:
                            errors.append(path_err)
                            continue

                        if name in seen:
                            errors.append(f"Duplicate archive member name: {name!r}")
                            continue
                        seen.add(name)

                        # Validate scrubbed tar identity headers and PAX header overrides.
                        if ti.uid != 0 or ti.gid != 0:
                            errors.append(
                                f"Tar member {name!r} carries non-zero uid/gid "
                                f"({ti.uid}/{ti.gid})"
                            )
                        if ti.uname != "" or ti.gname != "":
                            errors.append(
                                f"Tar member {name!r} carries non-empty uname/gname"
                            )
                        pax = ti.pax_headers if isinstance(ti.pax_headers, dict) else {}
                        for id_key in ("uname", "gname"):
                            if id_key in pax and str(pax[id_key]) != "":
                                errors.append(
                                    f"Tar member {name!r} carries PAX {id_key} identity override"
                                )
                        for num_key in ("uid", "gid"):
                            if num_key in pax and str(pax[num_key]) not in ("", "0"):
                                errors.append(
                                    f"Tar member {name!r} carries PAX {num_key} identity override"
                                )

                        if ti.size < 0:
                            errors.append(f"Tar member {name!r} has negative size")
                            continue

                        extracted = tf.extractfile(ti)
                        if extracted is None:
                            errors.append(f"Unable to read tar member payload: {name!r}")
                            continue
                        remaining = max_uncompressed_bytes - total_uncompressed
                        payload, read_len = _read_bounded_member_stream(
                            extracted, remaining_budget=remaining
                        )
                        if payload is None:
                            errors.append(
                                f"Archive uncompressed size exceeds max_uncompressed_bytes "
                                f"({max_uncompressed_bytes} bytes)"
                            )
                            aborted = True
                            break
                        total_uncompressed += read_len
                        members[name] = payload
    except _DecompressionLimitError:
        errors.append(
            f"Archive uncompressed stream exceeds max_uncompressed_bytes "
            f"({max_uncompressed_bytes} bytes)"
        )
        aborted = True
    except (
        tarfile.TarError,
        gzip.BadGzipFile,
        zlib.error,
        EOFError,
        OSError,
        ValueError,
    ) as exc:
        errors.append(f"Corrupt or unreadable tar.gz archive: {exc}")
        aborted = True

    return members, errors, aborted


def verify_bundle(
    archive_path: Path,
    *,
    max_uncompressed_bytes: int = _DEFAULT_MAX_UNCOMPRESSED_BYTES,
    max_members: int = _DEFAULT_MAX_MEMBERS,
    identity: Optional[IdentityContext] = None,
    config: Optional[Dict[str, Any]] = None,
) -> BundleVerifyResult:
    """Verify a provenance bundle archive purely in memory without extracting to disk.

    Never raises on archive, format, integrity, RO-Crate, or share-safety
    failures; returns ``BundleVerifyResult(valid=False, ...)`` with structured
    errors and non-echoing share-safety findings.
    """
    path = Path(archive_path)

    def _fail_early(fmt: Optional[str], msg: str) -> BundleVerifyResult:
        return BundleVerifyResult(
            archive_path=path,
            format=fmt,
            valid=False,
            share_safe=False,
            share_safety_version=BUNDLE_SHARE_SAFETY_VERSION,
            ro_crate_present=False,
            ro_crate_valid=None,
            file_count=0,
            run_ids=(),
            errors=(msg,),
            share_safety_findings=(),
        )

    if isinstance(max_uncompressed_bytes, bool) or max_uncompressed_bytes < 0:
        return _fail_early(None, "max_uncompressed_bytes must be a non-negative integer")
    if isinstance(max_members, bool) or max_members < 0:
        return _fail_early(None, "max_members must be a non-negative integer")

    try:
        st = os.stat(path)
    except FileNotFoundError:
        return _fail_early(None, f"Archive file does not exist: {path}")
    except (OSError, ValueError) as exc:
        return _fail_early(None, f"Unable to stat archive file: {exc}")

    if not stat.S_ISREG(st.st_mode):
        return _fail_early(None, f"Archive path is not a regular file: {path}")

    fmt, detect_err = _detect_archive_format(path)
    if fmt is None:
        return _fail_early(None, detect_err or "Unsupported archive format")

    if fmt == "zip":
        members, errors, aborted = _read_zip_in_memory(
            path,
            max_uncompressed_bytes=max_uncompressed_bytes,
            max_members=max_members,
        )
    else:
        members, errors, aborted = _read_targz_in_memory(
            path,
            max_uncompressed_bytes=max_uncompressed_bytes,
            max_members=max_members,
        )

    run_ids: Tuple[str, ...] = ()
    ro_crate_present = "ro-crate-metadata.json" in members
    ro_crate_valid: Optional[bool] = None

    if not aborted:
        # 1. Validate bundle_manifest.json and SHA-256 member inventory.
        bm_bytes = members.get("bundle_manifest.json")
        if bm_bytes is None:
            errors.append("Missing required archive member: 'bundle_manifest.json'")
        else:
            bm_doc: Any = None
            try:
                bm_doc = _parse_strict_json(bm_bytes.decode("utf-8"))
            except (UnicodeDecodeError, ValueError) as exc:
                errors.append(f"bundle_manifest.json is not valid strict RFC 8259 JSON: {exc}")

            if bm_doc is not None and not isinstance(bm_doc, dict):
                errors.append("bundle_manifest.json top-level JSON value must be an object")
                bm_doc = None

            if isinstance(bm_doc, dict):
                if bm_doc.get("schema_version") != _BUNDLE_SCHEMA_VERSION:
                    errors.append(
                        f"bundle_manifest.json schema_version must equal "
                        f"{_BUNDLE_SCHEMA_VERSION!r}"
                    )
                if bm_doc.get("bundle_type") != _BUNDLE_TYPE:
                    errors.append(
                        f"bundle_manifest.json bundle_type must equal {_BUNDLE_TYPE!r}"
                    )
                if bm_doc.get("share_safe") is not True:
                    errors.append("bundle_manifest.json share_safe must be true")

                raw_runs = bm_doc.get("runs")
                if isinstance(raw_runs, list):
                    extracted_ids: List[str] = []
                    for r in raw_runs:
                        if isinstance(r, Mapping):
                            rid = r.get("run_id")
                            if isinstance(rid, str) and rid:
                                extracted_ids.append(rid)
                    run_ids = tuple(extracted_ids)

                if bm_doc.get("ro_crate") is True and not ro_crate_present:
                    errors.append(
                        "bundle_manifest.json declares ro_crate=true but "
                        "'ro-crate-metadata.json' is missing"
                    )

                files_list = bm_doc.get("files")
                if not isinstance(files_list, list):
                    errors.append("bundle_manifest.json 'files' must be a list")
                else:
                    declared_paths: Set[str] = set()
                    for idx, entry in enumerate(files_list):
                        if not isinstance(entry, Mapping):
                            errors.append(f"bundle_manifest.json files[{idx}] must be an object")
                            continue
                        epath = entry.get("path")
                        esha = entry.get("sha256")
                        esize = entry.get("size_bytes")
                        if not isinstance(epath, str) or not epath:
                            errors.append(
                                f"bundle_manifest.json files[{idx}].path must be a non-empty string"
                            )
                            continue
                        if epath in declared_paths:
                            errors.append(
                                f"Duplicate entry in bundle_manifest.json files: {epath!r}"
                            )
                            continue
                        declared_paths.add(epath)

                        if (
                            isinstance(esize, bool)
                            or not isinstance(esize, int)
                            or esize < 0
                        ):
                            errors.append(
                                f"bundle_manifest.json files[{idx}].size_bytes must be a "
                                "non-negative integer"
                            )
                            continue
                        if not isinstance(esha, str) or not esha:
                            errors.append(
                                f"bundle_manifest.json files[{idx}].sha256 must be a "
                                "non-empty string"
                            )
                            continue

                        if epath not in members:
                            errors.append(f"Missing declared archive member: {epath!r}")
                            continue
                        actual_bytes = members[epath]
                        if len(actual_bytes) != esize:
                            errors.append(
                                f"Size mismatch for archive member {epath!r}: "
                                f"expected {esize}, got {len(actual_bytes)}"
                            )
                        actual_sha = hashlib.sha256(actual_bytes).hexdigest()
                        if actual_sha != esha:
                            errors.append(
                                f"SHA-256 checksum mismatch for archive member {epath!r}"
                            )

                    allowed_unlisted = {"bundle_manifest.json", "ro-crate-metadata.json"}
                    for member_name in sorted(members.keys()):
                        if member_name not in declared_paths and member_name not in allowed_unlisted:
                            errors.append(f"Undeclared extra archive member: {member_name!r}")

        # 2. Validate ro-crate-metadata.json when present.
        if ro_crate_present:
            roc_bytes = members["ro-crate-metadata.json"]
            try:
                roc_doc = _parse_strict_json(roc_bytes.decode("utf-8"))
            except (UnicodeDecodeError, ValueError) as exc:
                ro_crate_valid = False
                errors.append(
                    f"ro-crate-metadata.json is not valid strict RFC 8259 JSON: {exc}"
                )
            else:
                if not isinstance(roc_doc, dict):
                    ro_crate_valid = False
                    errors.append("ro-crate-metadata.json top-level JSON value must be an object")
                else:
                    expected_files = [
                        m for m in sorted(members.keys()) if m != "ro-crate-metadata.json"
                    ]
                    roc_ok, roc_errors = validate_rocrate_graph(
                        roc_doc, expected_files=expected_files
                    )
                    ro_crate_valid = roc_ok
                    errors.extend(roc_errors)

        # 3. Validate share-safety across all archive members.
        ss_report = check_bundle_members_share_safe(
            members, identity=identity, config=config
        )
        share_safe = ss_report.safe
        share_safety_findings = ss_report.findings
    else:
        share_safe = False
        share_safety_findings = ()

    valid = (not aborted) and (len(errors) == 0) and share_safe and (ro_crate_valid is not False)
    return BundleVerifyResult(
        archive_path=path,
        format=fmt,
        valid=valid,
        share_safe=share_safe,
        share_safety_version=BUNDLE_SHARE_SAFETY_VERSION,
        ro_crate_present=ro_crate_present,
        ro_crate_valid=ro_crate_valid,
        file_count=len(members),
        run_ids=run_ids,
        errors=tuple(errors),
        share_safety_findings=share_safety_findings,
    )
