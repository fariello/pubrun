"""Bounded, deterministic, modification-time-free directory fingerprinting.

This module uses only the Python standard library and helpers from
``pubrun.capture.file_io`` (Python 3.8+). It is loaded lazily when a directory
target is fingerprinted (at ``sample_hash`` or ``hash`` level, or during
explicit ``verify_digest=True`` / preflight verification of
``dir_fingerprint_v1`` digests).

Digests produced by ``dir_fingerprint_v1`` intentionally exclude copy-volatile
filesystem metadata (``mtime_ns``, ``mtime``, ``ctime``, ``inode``, ``device``,
``uid``, ``gid``, mode bits, and absolute root paths) so dataset copies across
machines and mount points yield identical hashes.
"""
from collections import deque
from dataclasses import dataclass
import hashlib
import heapq
import os
import re
import stat
import time
from typing import Any, Deque, Dict, List, Optional, Sequence, Tuple, Union

from pubrun.capture.file_io import (
    DEFAULT_DIR_MAX_CONTENT_FILES,
    DEFAULT_DIR_MAX_DEPTH,
    DEFAULT_DIR_MAX_ENTRIES,
    DEFAULT_DIR_MAX_HASH_BYTES,
    DEFAULT_DIR_MAX_SECONDS,
    FileIdentity,
    FileIoBudgetTracker,
    _readlink_normalized,
    compute_sample_windows,
    sample_hash_file_checked,
    validate_non_negative_float,
    validate_non_negative_int,
)

DIR_FINGERPRINT_ALGORITHM: str = "dir_fingerprint_v1"

DATASET_FORMATS: Tuple[str, ...] = (
    "hive_parquet",
    "parquet",
    "zarr",
    "arrow",
    "directory",
)

_ZARR_MARKERS = frozenset({".zgroup", ".zarray", ".zattrs", ".zmetadata", "zarr.json"})
_PARQUET_SUFFIXES: Tuple[str, ...] = (".parquet", ".parq")
_PARQUET_META_NAMES = frozenset({"_metadata", "_common_metadata"})
_ARROW_SUFFIXES: Tuple[str, ...] = (".arrow", ".ipc", ".feather")
_PRIORITY_META_NAMES = (
    _ZARR_MARKERS
    | _PARQUET_META_NAMES
    | frozenset({"_SUCCESS", "dataset_info.json", "schema.json"})
)
_HIVE_SEGMENT_RE = re.compile(r"^[^=./\\][^=/\\]*=[^/\\]+$")


@dataclass(frozen=True)
class DirectoryFingerprintConfig:
    """Immutable traversal and content-sampling bounds for ``dir_fingerprint_v1``."""

    max_entries: int = DEFAULT_DIR_MAX_ENTRIES
    max_depth: int = DEFAULT_DIR_MAX_DEPTH
    max_content_files: int = DEFAULT_DIR_MAX_CONTENT_FILES
    max_hash_bytes: int = DEFAULT_DIR_MAX_HASH_BYTES
    max_seconds: float = DEFAULT_DIR_MAX_SECONDS

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "max_entries",
            validate_non_negative_int(self.max_entries, DEFAULT_DIR_MAX_ENTRIES),
        )
        object.__setattr__(
            self,
            "max_depth",
            validate_non_negative_int(self.max_depth, DEFAULT_DIR_MAX_DEPTH),
        )
        object.__setattr__(
            self,
            "max_content_files",
            validate_non_negative_int(
                self.max_content_files, DEFAULT_DIR_MAX_CONTENT_FILES
            ),
        )
        object.__setattr__(
            self,
            "max_hash_bytes",
            validate_non_negative_int(
                self.max_hash_bytes, DEFAULT_DIR_MAX_HASH_BYTES
            ),
        )
        object.__setattr__(
            self,
            "max_seconds",
            validate_non_negative_float(self.max_seconds, DEFAULT_DIR_MAX_SECONDS),
        )

    @classmethod
    def from_file_io_config(cls, cfg: Dict[str, Any]) -> "DirectoryFingerprintConfig":
        """Build bounds from a resolved ``[capture.file_io]`` configuration dict."""
        if not isinstance(cfg, dict):
            return cls()
        return cls(
            max_entries=validate_non_negative_int(
                cfg.get("dir_max_entries", DEFAULT_DIR_MAX_ENTRIES),
                DEFAULT_DIR_MAX_ENTRIES,
            ),
            max_depth=validate_non_negative_int(
                cfg.get("dir_max_depth", DEFAULT_DIR_MAX_DEPTH),
                DEFAULT_DIR_MAX_DEPTH,
            ),
            max_content_files=validate_non_negative_int(
                cfg.get("dir_max_content_files", DEFAULT_DIR_MAX_CONTENT_FILES),
                DEFAULT_DIR_MAX_CONTENT_FILES,
            ),
            max_hash_bytes=validate_non_negative_int(
                cfg.get("dir_max_hash_bytes", DEFAULT_DIR_MAX_HASH_BYTES),
                DEFAULT_DIR_MAX_HASH_BYTES,
            ),
            max_seconds=validate_non_negative_float(
                cfg.get("dir_max_seconds", DEFAULT_DIR_MAX_SECONDS),
                DEFAULT_DIR_MAX_SECONDS,
            ),
        )

    @classmethod
    def from_bounds(
        cls, bounds: Optional[Dict[str, Any]]
    ) -> "DirectoryFingerprintConfig":
        """Build bounds from an unprefixed manifest ``directory_fingerprint.bounds`` dict."""
        if not isinstance(bounds, dict):
            return cls()
        return cls(
            max_entries=validate_non_negative_int(
                bounds.get("max_entries", DEFAULT_DIR_MAX_ENTRIES),
                DEFAULT_DIR_MAX_ENTRIES,
            ),
            max_depth=validate_non_negative_int(
                bounds.get("max_depth", DEFAULT_DIR_MAX_DEPTH),
                DEFAULT_DIR_MAX_DEPTH,
            ),
            max_content_files=validate_non_negative_int(
                bounds.get("max_content_files", DEFAULT_DIR_MAX_CONTENT_FILES),
                DEFAULT_DIR_MAX_CONTENT_FILES,
            ),
            max_hash_bytes=validate_non_negative_int(
                bounds.get("max_hash_bytes", DEFAULT_DIR_MAX_HASH_BYTES),
                DEFAULT_DIR_MAX_HASH_BYTES,
            ),
            max_seconds=validate_non_negative_float(
                bounds.get("max_seconds", DEFAULT_DIR_MAX_SECONDS),
                DEFAULT_DIR_MAX_SECONDS,
            ),
        )

    def to_bounds_dict(self) -> Dict[str, Any]:
        """Export exact schema-valid ``directory_fingerprint.bounds`` keys."""
        return {
            "max_entries": self.max_entries,
            "max_depth": self.max_depth,
            "max_content_files": self.max_content_files,
            "max_hash_bytes": self.max_hash_bytes,
            "max_seconds": self.max_seconds,
        }


@dataclass(frozen=True)
class _WalkEntry:
    """Single filesystem entry collected during bounded sorted BFS traversal."""

    rel_path: str
    abs_path: str
    name: str
    kind: str  # "F", "D", "L", "S"
    size_bytes: int
    depth: int
    symlink_target: Optional[str] = None


@dataclass
class _WalkOutcome:
    """Result of ``_walk_directory_bounded``."""

    entries: List[_WalkEntry]
    file_count: int = 0
    dir_count: int = 0
    symlink_count: int = 0
    special_count: int = 0
    total_size_bytes: int = 0
    max_depth_observed: int = 0
    truncated: bool = False
    truncation_reason: Optional[str] = None
    time_exceeded: bool = False
    changed_rel_path: Optional[str] = None
    error_detail: Optional[str] = None


def _sort_key_surrogate(text: str) -> bytes:
    """Encode ``text`` losslessly for deterministic cross-platform lexicographic order."""
    return text.encode("utf-8", "surrogateescape")


def _encode_len_prefixed(text: str) -> bytes:
    """Encode ``text`` as an injective ``<byte_len>:<bytes>`` frame."""
    raw = text.encode("utf-8", "surrogateescape")
    return f"{len(raw)}:".encode("ascii") + raw


def detect_dataset_format(entries: Sequence[_WalkEntry]) -> str:
    """Classify a directory's dataset format from its walked entries.

    Returns one of ``DATASET_FORMATS``: ``"zarr"``, ``"hive_parquet"``,
    ``"parquet"``, ``"arrow"``, or ``"directory"``.
    """
    for entry in entries:
        if entry.name in _ZARR_MARKERS:
            return "zarr"

    parquet_entries: List[_WalkEntry] = []
    for entry in entries:
        if (
            entry.kind == "F"
            and entry.name.lower().endswith(_PARQUET_SUFFIXES)
        ) or entry.name in _PARQUET_META_NAMES:
            parquet_entries.append(entry)

    if parquet_entries:
        for entry in parquet_entries:
            parent_parts = entry.rel_path.split("/")[:-1]
            if any(_HIVE_SEGMENT_RE.match(part) for part in parent_parts):
                return "hive_parquet"
        return "parquet"

    for entry in entries:
        if entry.kind == "F" and entry.name.lower().endswith(_ARROW_SUFFIXES):
            return "arrow"

    return "directory"


class _ReverseDirEntry:
    """Max-heap wrapper retaining the lexicographically smallest ``os.DirEntry`` items."""

    __slots__ = ("key", "seq", "entry")

    def __init__(self, key: bytes, seq: int, entry: Any) -> None:
        self.key = key
        self.seq = seq
        self.entry = entry

    def __lt__(self, other: "_ReverseDirEntry") -> bool:
        return (self.key, self.seq) > (other.key, other.seq)


def _walk_directory_bounded(
    root_path: str,
    config: DirectoryFingerprintConfig,
    deadline_mono: Optional[float],
) -> _WalkOutcome:
    """Perform a deterministic, bounded, sorted BFS walk of ``root_path``.

    Relative paths use POSIX forward slashes and never include ``root_path``'s
    basename or absolute prefix. Symlinks are recorded as kind ``"L"`` without
    following targets, and special files (FIFOs, sockets, devices) are recorded
    as kind ``"S"`` without opening them.
    """
    outcome = _WalkOutcome(entries=[])
    queue: Deque[Tuple[str, Tuple[str, ...], int]] = deque([(root_path, (), 0)])

    while queue:
        if deadline_mono is not None and time.monotonic() >= deadline_mono:
            outcome.time_exceeded = True
            outcome.truncated = True
            outcome.truncation_reason = "dir_max_seconds"
            return outcome

        current_dir, rel_parts, dir_depth = queue.popleft()
        if rel_parts:
            try:
                dir_lst = os.lstat(current_dir)
            except OSError as exc:
                outcome.error_detail = f"{type(exc).__name__}: {exc}"[:300]
                return outcome
            if stat.S_ISLNK(dir_lst.st_mode) or not stat.S_ISDIR(dir_lst.st_mode):
                outcome.changed_rel_path = "/".join(rel_parts)
                return outcome

        child_depth = dir_depth + 1
        remaining = config.max_entries - len(outcome.entries)
        if child_depth > config.max_depth or remaining <= 0:
            keep_limit = 1
        else:
            keep_limit = remaining + 1

        top_heap: List[_ReverseDirEntry] = []
        scanned_in_dir = 0
        try:
            with os.scandir(current_dir) as it:
                for entry in it:
                    scanned_in_dir += 1
                    if (
                        deadline_mono is not None
                        and scanned_in_dir % 256 == 0
                        and time.monotonic() >= deadline_mono
                    ):
                        outcome.time_exceeded = True
                        outcome.truncated = True
                        outcome.truncation_reason = "dir_max_seconds"
                        return outcome
                    key = _sort_key_surrogate(entry.name)
                    if len(top_heap) < keep_limit:
                        heapq.heappush(
                            top_heap, _ReverseDirEntry(key, scanned_in_dir, entry)
                        )
                    elif (key, scanned_in_dir) < (top_heap[0].key, top_heap[0].seq):
                        heapq.heapreplace(
                            top_heap, _ReverseDirEntry(key, scanned_in_dir, entry)
                        )
        except OSError as exc:
            outcome.error_detail = f"{type(exc).__name__}: {exc}"[:300]
            return outcome

        top_heap.sort(key=lambda item: item.key)
        dir_entries = [item.entry for item in top_heap]

        for de in dir_entries:
            if deadline_mono is not None and time.monotonic() >= deadline_mono:
                outcome.time_exceeded = True
                outcome.truncated = True
                outcome.truncation_reason = "dir_max_seconds"
                return outcome

            if child_depth > config.max_depth:
                outcome.truncated = True
                if outcome.truncation_reason is None:
                    outcome.truncation_reason = "dir_max_depth"
                break

            if len(outcome.entries) >= config.max_entries:
                outcome.truncated = True
                outcome.truncation_reason = "dir_max_entries"
                outcome.entries.sort(key=lambda item: _sort_key_surrogate(item.rel_path))
                return outcome

            try:
                st = de.stat(follow_symlinks=False)
                is_link = de.is_symlink() or stat.S_ISLNK(st.st_mode)
            except OSError as exc:
                outcome.error_detail = f"{type(exc).__name__}: {exc}"[:300]
                return outcome

            child_parts = rel_parts + (de.name,)
            rel_path = "/".join(child_parts)
            symlink_target: Optional[str] = None
            size_bytes = 0

            if is_link:
                try:
                    symlink_target = _readlink_normalized(de.path)
                except OSError as exc:
                    outcome.error_detail = f"{type(exc).__name__}: {exc}"[:300]
                    return outcome
                kind = "L"
                outcome.symlink_count += 1
            elif stat.S_ISREG(st.st_mode):
                kind = "F"
                size_bytes = int(st.st_size)
                outcome.file_count += 1
                outcome.total_size_bytes += size_bytes
            elif stat.S_ISDIR(st.st_mode):
                kind = "D"
                outcome.dir_count += 1
                if child_depth >= config.max_depth:
                    outcome.truncated = True
                    if outcome.truncation_reason is None:
                        outcome.truncation_reason = "dir_max_depth"
                else:
                    queue.append((de.path, child_parts, child_depth))
            else:
                kind = "S"
                outcome.special_count += 1

            if child_depth > outcome.max_depth_observed:
                outcome.max_depth_observed = child_depth

            outcome.entries.append(
                _WalkEntry(
                    rel_path=rel_path,
                    abs_path=de.path,
                    name=de.name,
                    kind=kind,
                    size_bytes=size_bytes,
                    depth=child_depth,
                    symlink_target=symlink_target,
                )
            )

    outcome.entries.sort(key=lambda item: _sort_key_surrogate(item.rel_path))
    return outcome


def _select_content_sample_files(
    regular_files: Sequence[_WalkEntry], max_content_files: int
) -> List[_WalkEntry]:
    """Deterministically select priority metadata files plus evenly-spaced stride files.

    Expects ``regular_files`` sorted canonically by ``rel_path`` and returns
    selected entries in canonical sorted ``rel_path`` order.
    """
    if max_content_files <= 0 or not regular_files:
        return []

    priority: List[_WalkEntry] = []
    others: List[_WalkEntry] = []
    for entry in regular_files:
        if entry.name in _PRIORITY_META_NAMES:
            priority.append(entry)
        else:
            others.append(entry)

    if len(priority) >= max_content_files:
        return priority[:max_content_files]

    k = max_content_files - len(priority)
    n = len(others)
    if n <= k:
        picked_others = list(others)
    elif k == 1:
        picked_others = [others[0]]
    else:
        picked_others = [others[(i * (n - 1)) // (k - 1)] for i in range(k)]

    selected = priority + picked_others
    selected.sort(key=lambda item: _sort_key_surrogate(item.rel_path))
    return selected


def _build_summary(
    *,
    dataset_format: str,
    walk: _WalkOutcome,
    content_sampled_files: int,
    content_bytes_hashed: int,
    truncated: bool,
    truncation_reason: Optional[str],
    content_truncated: bool,
    config: DirectoryFingerprintConfig,
) -> Dict[str, Any]:
    """Build a schema-conformant ``directory_fingerprint_summary`` dictionary."""
    return {
        "algorithm": DIR_FINGERPRINT_ALGORITHM,
        "dataset_format": dataset_format,
        "excludes_mtime": True,
        "file_count": walk.file_count,
        "dir_count": walk.dir_count,
        "symlink_count": walk.symlink_count,
        "special_count": walk.special_count,
        "total_size_bytes": walk.total_size_bytes,
        "content_sampled_files": content_sampled_files,
        "content_bytes_hashed": content_bytes_hashed,
        "max_depth_observed": walk.max_depth_observed,
        "truncated": truncated,
        "truncation_reason": truncation_reason,
        "content_truncated": content_truncated,
        "bounds": config.to_bounds_dict(),
    }


def fingerprint_directory(
    path: Union[str, os.PathLike],
    *,
    config: Optional[DirectoryFingerprintConfig] = None,
    budget: Optional[FileIoBudgetTracker] = None,
    record_budget_outcome: bool = True,
) -> Dict[str, Any]:
    """Compute a bounded, deterministic, mtime-free ``dir_fingerprint_v1`` digest.

    Never populates ``sha256``, never follows symlinks inside the directory,
    never opens special files (such as FIFOs, sockets, or devices), and honors
    both per-directory bounds and run-wide ``FileIoBudgetTracker`` caps.
    """
    cfg = config if config is not None else DirectoryFingerprintConfig()

    def _record_outcome(status: str) -> None:
        if budget is not None and record_budget_outcome:
            budget.record_outcome(status)

    def _result(
        *,
        hash_status: str,
        hash_status_detail: Optional[str] = None,
        digest: Optional[Dict[str, str]] = None,
        change_detected: bool = False,
        change_details: Optional[Dict[str, Any]] = None,
        evidence_source: str = "none",
        evidence_strength: str = "unavailable",
        entry_type: Optional[str] = None,
        hash_stats: Optional[Dict[str, Any]] = None,
        directory_fingerprint: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        out: Dict[str, Any] = {
            "hash_status": hash_status,
            "hash_status_detail": hash_status_detail,
            "hash_algorithm": DIR_FINGERPRINT_ALGORITHM,
            "digest": digest,
            "sha256": None,
            "change_detected": change_detected,
            "change_details": change_details,
            "evidence_source": evidence_source,
            "evidence_strength": evidence_strength,
            "hash_stats": hash_stats,
            "directory_fingerprint": directory_fingerprint,
        }
        if entry_type is not None:
            out["entry_type"] = entry_type
        return out

    try:
        raw_path = os.fspath(path)
    except (TypeError, ValueError) as exc:
        _record_outcome("failed")
        return _result(
            hash_status="failed",
            hash_status_detail=f"{type(exc).__name__}: {exc}"[:300],
        )
    path_str = os.fsdecode(raw_path) if isinstance(raw_path, bytes) else str(raw_path)

    # 1. Validate that target exists and is a directory before walking.
    is_symlink = False
    try:
        lst = os.lstat(path_str)
        is_symlink = stat.S_ISLNK(lst.st_mode)
    except FileNotFoundError:
        return _result(
            hash_status="unavailable",
            hash_status_detail="directory does not exist",
            entry_type="missing",
        )
    except (OSError, ValueError) as exc:
        _record_outcome("failed")
        return _result(
            hash_status="failed",
            hash_status_detail=f"{type(exc).__name__}: {exc}"[:300],
        )

    try:
        st = os.stat(path_str)
    except FileNotFoundError:
        detail = "broken symlink" if is_symlink else "directory does not exist"
        return _result(
            hash_status="unavailable",
            hash_status_detail=detail,
            entry_type="missing",
        )
    except (OSError, ValueError) as exc:
        _record_outcome("failed")
        return _result(
            hash_status="failed",
            hash_status_detail=f"{type(exc).__name__}: {exc}"[:300],
        )

    if not stat.S_ISDIR(st.st_mode):
        st_id = FileIdentity.from_stat_result(st)
        return _result(
            hash_status="unavailable",
            hash_status_detail="target is not a directory",
            evidence_source="observed",
            evidence_strength="metadata_only",
            entry_type=st_id.entry_type(),
        )

    # 2. Compute wall-clock deadline and enforce run-wide budget BEFORE walking.
    t_start = time.monotonic()
    deadline_mono: Optional[float] = (
        t_start + cfg.max_seconds if cfg.max_seconds > 0.0 else None
    )

    if budget is not None:
        over_reason = budget.check_before_sample_hash(0)
        if over_reason is not None:
            _record_outcome("over_budget")
            return _result(
                hash_status="over_budget",
                hash_status_detail=over_reason,
                evidence_source="observed",
                evidence_strength="metadata_only",
                entry_type="directory",
                hash_stats={
                    "bytes_hashed": 0,
                    "extra_read_bytes": 0,
                    "hash_duration_seconds": 0.0,
                },
                directory_fingerprint=None,
            )

    # 3. Bounded sorted BFS walk.
    walk = _walk_directory_bounded(path_str, cfg, deadline_mono)

    if walk.time_exceeded:
        elapsed = max(0.0, time.monotonic() - t_start)
        dataset_format = detect_dataset_format(walk.entries)
        _record_outcome("over_budget")
        return _result(
            hash_status="over_budget",
            hash_status_detail=(
                f"directory fingerprinting exceeded dir_max_seconds ({cfg.max_seconds}s)"
            ),
            evidence_source="observed",
            evidence_strength="metadata_only",
            entry_type="directory",
            hash_stats={
                "bytes_hashed": 0,
                "extra_read_bytes": 0,
                "hash_duration_seconds": round(elapsed, 6),
            },
            directory_fingerprint=_build_summary(
                dataset_format=dataset_format,
                walk=walk,
                content_sampled_files=0,
                content_bytes_hashed=0,
                truncated=True,
                truncation_reason="dir_max_seconds",
                content_truncated=False,
                config=cfg,
            ),
        )

    if walk.changed_rel_path is not None:
        elapsed = max(0.0, time.monotonic() - t_start)
        _record_outcome("file_changed")
        return _result(
            hash_status="file_changed",
            hash_status_detail=(
                f"directory entry changed during directory fingerprinting: {walk.changed_rel_path}"
            ),
            change_detected=True,
            change_details={
                "rel_path": walk.changed_rel_path,
                "expected_kind": "D",
            },
            evidence_source="observed",
            evidence_strength="changed_unverified",
            entry_type="directory",
            hash_stats={
                "bytes_hashed": 0,
                "extra_read_bytes": 0,
                "hash_duration_seconds": round(elapsed, 6),
            },
            directory_fingerprint=None,
        )

    if walk.error_detail is not None:
        elapsed = max(0.0, time.monotonic() - t_start)
        _record_outcome("failed")
        return _result(
            hash_status="failed",
            hash_status_detail=walk.error_detail,
            evidence_source="observed",
            evidence_strength="metadata_only",
            entry_type="directory",
            hash_stats={
                "bytes_hashed": 0,
                "extra_read_bytes": 0,
                "hash_duration_seconds": round(elapsed, 6),
            },
            directory_fingerprint=None,
        )

    # 4. Detect dataset format and select regular files for bounded content sampling.
    dataset_format = detect_dataset_format(walk.entries)
    regular_files = [entry for entry in walk.entries if entry.kind == "F"]
    selected_files = _select_content_sample_files(regular_files, cfg.max_content_files)

    sampled_digests: Dict[str, str] = {}
    content_sampled_files = 0
    content_bytes_hashed = 0
    content_truncated = False

    for entry in selected_files:
        if deadline_mono is not None and time.monotonic() >= deadline_mono:
            elapsed = max(0.0, time.monotonic() - t_start)
            _record_outcome("over_budget")
            return _result(
                hash_status="over_budget",
                hash_status_detail=(
                    f"directory fingerprinting exceeded dir_max_seconds ({cfg.max_seconds}s)"
                ),
                evidence_source="observed",
                evidence_strength="metadata_only",
                entry_type="directory",
                hash_stats={
                    "bytes_hashed": content_bytes_hashed,
                    "extra_read_bytes": content_bytes_hashed,
                    "hash_duration_seconds": round(elapsed, 6),
                },
                directory_fingerprint=_build_summary(
                    dataset_format=dataset_format,
                    walk=walk,
                    content_sampled_files=content_sampled_files,
                    content_bytes_hashed=content_bytes_hashed,
                    truncated=True,
                    truncation_reason="dir_max_seconds",
                    content_truncated=True,
                    config=cfg,
                ),
            )

        planned_sample_bytes = sum(
            length for _, length in compute_sample_windows(entry.size_bytes)
        )
        if (
            cfg.max_hash_bytes > 0
            and content_bytes_hashed + planned_sample_bytes > cfg.max_hash_bytes
        ):
            content_truncated = True
            break

        res = sample_hash_file_checked(
            entry.abs_path,
            budget=budget,
            record_budget_outcome=False,
        )
        res_status = res.get("hash_status")
        res_bytes = int((res.get("hash_stats") or {}).get("bytes_hashed", 0))

        if res.get("is_symlink") is True:
            elapsed = max(0.0, time.monotonic() - t_start)
            _record_outcome("file_changed")
            return _result(
                hash_status="file_changed",
                hash_status_detail=(
                    f"file replaced by symlink during directory fingerprinting: {entry.rel_path}"
                ),
                change_detected=True,
                change_details={
                    "rel_path": entry.rel_path,
                    "expected_kind": "F",
                    "is_symlink": True,
                },
                evidence_source="observed",
                evidence_strength="changed_unverified",
                entry_type="directory",
                hash_stats={
                    "bytes_hashed": content_bytes_hashed + res_bytes,
                    "extra_read_bytes": content_bytes_hashed + res_bytes,
                    "hash_duration_seconds": round(elapsed, 6),
                },
                directory_fingerprint=None,
            )

        if res_status == "sampled" and isinstance(res.get("digest"), dict):
            res_identity = res.get("identity")
            if (
                res_identity is not None
                and getattr(res_identity, "size_bytes", entry.size_bytes)
                != entry.size_bytes
            ):
                elapsed = max(0.0, time.monotonic() - t_start)
                _record_outcome("file_changed")
                return _result(
                    hash_status="file_changed",
                    hash_status_detail=(
                        f"file size changed during directory fingerprinting: {entry.rel_path}"
                    ),
                    change_detected=True,
                    change_details={
                        "rel_path": entry.rel_path,
                        "walk_size_bytes": entry.size_bytes,
                        "sampled_size_bytes": res_identity.size_bytes,
                    },
                    evidence_source="observed",
                    evidence_strength="changed_unverified",
                    entry_type="directory",
                    hash_stats={
                        "bytes_hashed": content_bytes_hashed + res_bytes,
                        "extra_read_bytes": content_bytes_hashed + res_bytes,
                        "hash_duration_seconds": round(elapsed, 6),
                    },
                    directory_fingerprint=None,
                )
            sampled_digests[entry.rel_path] = res["digest"]["value"]
            content_sampled_files += 1
            content_bytes_hashed += res_bytes
        elif res_status == "file_changed":
            elapsed = max(0.0, time.monotonic() - t_start)
            _record_outcome("file_changed")
            return _result(
                hash_status="file_changed",
                hash_status_detail=(
                    f"file changed during directory fingerprinting: {entry.rel_path}"
                ),
                change_detected=True,
                change_details=res.get("change_details"),
                evidence_source="observed",
                evidence_strength="changed_unverified",
                entry_type="directory",
                hash_stats={
                    "bytes_hashed": content_bytes_hashed + res_bytes,
                    "extra_read_bytes": content_bytes_hashed + res_bytes,
                    "hash_duration_seconds": round(elapsed, 6),
                },
                directory_fingerprint=None,
            )
        elif res_status == "over_budget":
            elapsed = max(0.0, time.monotonic() - t_start)
            _record_outcome("over_budget")
            return _result(
                hash_status="over_budget",
                hash_status_detail=(
                    res.get("hash_status_detail") or "run hashing budget exceeded"
                ),
                evidence_source="observed",
                evidence_strength="metadata_only",
                entry_type="directory",
                hash_stats={
                    "bytes_hashed": content_bytes_hashed + res_bytes,
                    "extra_read_bytes": content_bytes_hashed + res_bytes,
                    "hash_duration_seconds": round(elapsed, 6),
                },
                directory_fingerprint=_build_summary(
                    dataset_format=dataset_format,
                    walk=walk,
                    content_sampled_files=content_sampled_files,
                    content_bytes_hashed=content_bytes_hashed + res_bytes,
                    truncated=walk.truncated,
                    truncation_reason=walk.truncation_reason,
                    content_truncated=True,
                    config=cfg,
                ),
            )
        else:
            elapsed = max(0.0, time.monotonic() - t_start)
            _record_outcome("failed")
            inner_detail = res.get("hash_status_detail") or str(res_status)
            return _result(
                hash_status="failed",
                hash_status_detail=(
                    f"failed to sample '{entry.rel_path}': {inner_detail}"
                )[:300],
                evidence_source="observed",
                evidence_strength="metadata_only",
                entry_type="directory",
                hash_stats={
                    "bytes_hashed": content_bytes_hashed + res_bytes,
                    "extra_read_bytes": content_bytes_hashed + res_bytes,
                    "hash_duration_seconds": round(elapsed, 6),
                },
                directory_fingerprint=None,
            )

    # 5. Compute canonical mtime-free, inode-free, root-path-free SHA-256 digest.
    content_mode = "sampled_3x1mib_v1" if cfg.max_content_files > 0 else "structure_only"
    hasher = hashlib.sha256()
    hasher.update(b"pubrun:dir_fingerprint_v1\n")
    hasher.update(f"content_mode={content_mode}\n".encode("ascii"))
    hasher.update(f"truncated={'true' if walk.truncated else 'false'}\n".encode("ascii"))
    hasher.update(
        f"truncation_reason={walk.truncation_reason or 'none'}\n".encode("ascii")
    )
    hasher.update(
        f"content_truncated={'true' if content_truncated else 'false'}\n".encode("ascii")
    )

    for entry in walk.entries:
        if entry.kind == "D":
            hasher.update(b"D:")
            hasher.update(_encode_len_prefixed(entry.rel_path))
            hasher.update(b"\n")
        elif entry.kind == "F":
            sample_hex_or_dash = sampled_digests.get(entry.rel_path, "-")
            hasher.update(b"F:")
            hasher.update(_encode_len_prefixed(entry.rel_path))
            hasher.update(f":{entry.size_bytes}:{sample_hex_or_dash}\n".encode("ascii"))
        elif entry.kind == "L":
            hasher.update(b"L:")
            hasher.update(_encode_len_prefixed(entry.rel_path))
            hasher.update(b":")
            hasher.update(_encode_len_prefixed(entry.symlink_target or ""))
            hasher.update(b"\n")
        else:
            hasher.update(b"S:")
            hasher.update(_encode_len_prefixed(entry.rel_path))
            hasher.update(b"\n")

    digest_hex = hasher.hexdigest()
    elapsed = max(0.0, time.monotonic() - t_start)
    _record_outcome("directory_fingerprinted")

    final_evidence_strength = (
        "metadata_only"
        if walk.file_count > 0 and content_sampled_files == 0
        else "sampled_content"
    )

    return _result(
        hash_status="sampled",
        hash_status_detail=None,
        digest={"algorithm": DIR_FINGERPRINT_ALGORITHM, "value": digest_hex},
        change_detected=False,
        change_details=None,
        evidence_source="observed",
        evidence_strength=final_evidence_strength,
        entry_type="directory",
        hash_stats={
            "bytes_hashed": content_bytes_hashed,
            "extra_read_bytes": content_bytes_hashed,
            "hash_duration_seconds": round(elapsed, 6),
        },
        directory_fingerprint=_build_summary(
            dataset_format=dataset_format,
            walk=walk,
            content_sampled_files=content_sampled_files,
            content_bytes_hashed=content_bytes_hashed,
            truncated=walk.truncated,
            truncation_reason=walk.truncation_reason,
            content_truncated=content_truncated,
            config=cfg,
        ),
    )
