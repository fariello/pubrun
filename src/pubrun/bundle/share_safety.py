"""Generalized fail-closed structural share-safety gate for pubrun provenance bundles.

This module validates run manifests, resolved configuration files, generic JSON
documents, JSON Lines (JSONL) event streams, and text files before they are
written into a shareable provenance bundle. Every check fails closed without
echoing raw secret, path, username, or hostname values in findings.
"""
from __future__ import annotations

import getpass
import json
import math
import os
import platform
import re
import socket
from dataclasses import dataclass
from functools import cached_property
from pathlib import PurePosixPath
from typing import (
    Any,
    Dict,
    FrozenSet,
    Iterable,
    List,
    Mapping,
    Optional,
    Pattern,
    Sequence,
    Set,
    Tuple,
    Union,
)

from pubrun.capture.redaction import (
    DEFAULT_SECRET_REGEX,
    _AUTH_HEADER_RE,
    _BEARER_TOKEN_RE,
    _DIAG_URI_TOKEN_RE,
    _DIAG_URI_USERPASS_RE,
    _OPENAI_KEY_RE,
    _PREFIXED_KEY_VALUE_RE,
    is_secret_key,
)

BUNDLE_SHARE_SAFETY_VERSION = 1
REDACTED = "<redacted>"
_REDACTION_MARKERS: FrozenSet[str] = frozenset({"<redacted>", "[REDACTED]"})
_SAFE_CONSOLE_FILENAMES: FrozenSet[str] = frozenset(
    {"stdout.log", "stderr.log", "console.log"}
)
_SAFE_CONFIG_FILENAMES: FrozenSet[str] = frozenset({"config.resolved.json"})

_IDENTIFYING_ENV_VARS: FrozenSet[str] = frozenset(
    {
        "USER",
        "LOGNAME",
        "USERNAME",
        "SUDO_USER",
        "HOME",
        "USERPROFILE",
        "HOMEPATH",
        "HOMEDRIVE",
        "APPDATA",
        "LOCALAPPDATA",
        "USERDOMAIN",
        "USERDOMAIN_ROAMINGPROFILE",
        "MAIL",
        "HOSTNAME",
        "HOST",
        "COMPUTERNAME",
        "SLURM_NODELIST",
        "SLURM_JOB_NODELIST",
        "SLURMD_NODENAME",
        "SLURM_SUBMIT_DIR",
        "SLURM_SUBMIT_HOST",
        "SLURM_JOB_USER",
        "SLURM_JOB_ID",
        "SLURM_ARRAY_JOB_ID",
        "PBS_O_HOST",
        "PBS_O_WORKDIR",
        "PBS_O_LOGNAME",
        "SSH_CONNECTION",
        "SSH_CLIENT",
        "SSH_TTY",
        "SSH_AUTH_SOCK",
        "PWD",
        "OLDPWD",
        "TMPDIR",
        "TEMP",
        "TMP",
        "XDG_CONFIG_HOME",
        "XDG_DATA_HOME",
        "XDG_STATE_HOME",
        "XDG_CACHE_HOME",
        "XDG_RUNTIME_DIR",
        "VIRTUAL_ENV",
        "CONDA_PREFIX",
        "PYTHONPATH",
        "PATH",
        "PUBRUN_OUTPUT_DIR",
        "PUBRUN_META_REF",
        "PUBRUN_STATE_DIR",
        "PUBRUN_RESULTS_DIR",
    }
)

# Fixed non-identifying contract and schema-enum keys skipped for bare
# username/hostname identifier-boundary scans. Contextual keys (`status` inside
# `capture_state` and `commit` inside `git`) are handled by `_is_scrub_skip_key`.
_SCRUB_SKIP_KEYS: FrozenSet[str] = frozenset(
    {
        "schema_version",
        "manifest_type",
        "bundle_type",
        "format",
        "media_type",
        "@context",
        "@type",
        "conformsTo",
        "encodingFormat",
        "actionStatus",
        "outcome",
        "entrypoint_type",
        "console_capture_mode",
        "capture_mode",
        "mode",
        "source",
        "snapshot_stage",
        "observed_at",
        "reason",
        "duration_clock",
        "elapsed_basis",
        "interval_scope",
        "kind",
        "representation",
        "algorithm",
        "role",
        "open_disposition",
        "registration_source",
        "entry_type",
        "hash_status",
        "observation_time",
        "evidence_source",
        "evidence_strength",
        "hash_algorithm",
        "os_name",
        "architecture",
        "implementation",
        "fstype",
        "environment_kind",
        "library_version",
        "library_commit",
        "sha256",
        "dataset_format",
        "on_over_budget",
    }
)

# Fixed structural keys defined by schemas/manifest.schema.json, config.resolved.json,
# bundle_manifest.json, and RO-Crate 1.1 JSON-LD. Bare username/hostname key scans
# skip these fixed schema keys outside free-form objects so usernames such as "run",
# "script", or "slurm" never trigger false positives on required JSON object keys.
_SCHEMA_STRUCTURAL_KEYS: FrozenSet[str] = frozenset(
    {
        # Top-level manifest & core sections
        "schema_version",
        "manifest_type",
        "run",
        "timing",
        "invocation",
        "capture",
        "status",
        "process",
        "host",
        "python",
        "packages",
        "environment",
        "git",
        "hardware",
        "resources",
        "console",
        "subprocesses",
        "artifacts",
        "determinism",
        "config",
        "errors",
        "signals",
        "meta_ref",
        "extensions",
        "pubrun_imports",
        "data_files",
        "filesystem",
        "scheduler",
        # Shared & nested manifest fields
        "capture_state",
        "detail",
        "warnings",
        "algorithm",
        "value",
        "representation",
        "hash",
        "hash_algorithm",
        "hash_value",
        "run_id",
        "parent_run_id",
        "session_id",
        "run_label",
        "group_id",
        "library_version",
        "library_commit",
        "profile",
        "started_at_utc",
        "workload_started_at_utc",
        "ended_at_utc",
        "finalized_at_utc",
        "elapsed_seconds",
        "workload_seconds",
        "startup_overhead_seconds",
        "finalization_overhead_seconds",
        "session_seconds",
        "hardware_wait_seconds",
        "background_hardware_seconds",
        "duration_clock",
        "elapsed_basis",
        "interval_scope",
        "cpu_time_seconds",
        "argv",
        "command_line",
        "rerun_command",
        "entrypoint_type",
        "module_name",
        "inline_code",
        "script",
        "path",
        "real_path",
        "basename",
        "sha256",
        "sha256_skipped",
        "size",
        "mtime",
        "ctime",
        "working_directory",
        "inputs",
        "outputs",
        "mixed",
        "arg_index",
        "is_dir",
        "md5",
        "md5_skipped",
        "output_base_dir",
        "run_dir",
        "event_stream_enabled",
        "console_capture_mode",
        "subprocesses_enabled",
        "file_provenance_available",
        "outcome",
        "exit_code",
        "signal",
        "pid",
        "ppid",
        "user",
        "username",
        "uid",
        "gid",
        "os_name",
        "os_version",
        "os_release",
        "hostname",
        "executable",
        "version",
        "implementation",
        "prefix",
        "base_prefix",
        "virtual_env",
        "sys_path",
        "environment_kind",
        "in_venv",
        "sys_path_len",
        "pyenv",
        "mode",
        "snapshot_stage",
        "records",
        "unresolved",
        "local_modules",
        "coverage_notes",
        "name",
        "location",
        "editable",
        "source",
        "required_by",
        "import_names",
        "observed_at",
        "module",
        "reason",
        "candidates",
        "variables",
        "repo_root",
        "commit",
        "branch",
        "dirty",
        "remote_url",
        "cpu",
        "memory_total_bytes",
        "gpus",
        "model",
        "physical_cores",
        "logical_cores",
        "architecture",
        "clock_speed_mhz",
        "floating_point_precision",
        "vendor",
        "driver_version",
        "peak_rss_bytes",
        "end_rss_bytes",
        "scope",
        "peak_cpu_percent",
        "system_memory",
        "start",
        "last",
        "min_available",
        "total_bytes",
        "free_bytes",
        "available_bytes",
        "cached_bytes",
        "load_average",
        "1min",
        "5min",
        "15min",
        "max_1min",
        "system_iowait_pct",
        "max",
        "io_counters",
        "delta",
        "rchar",
        "wchar",
        "syscr",
        "syscw",
        "read_bytes",
        "write_bytes",
        "peak_tree_rss_bytes",
        "end_tree_rss_bytes",
        "peak_tree_cpu_percent",
        "capture_mode",
        "stdout",
        "stderr",
        "combined",
        "captured",
        "encoding",
        "line_timestamps",
        "lines_captured",
        "resolved_executable",
        "error",
        "cwd",
        "role",
        "label",
        "exists",
        "size_bytes",
        "modified_at_utc",
        "python_hash_seed",
        "registered_seeds",
        "resolved_config_path",
        "sources_path",
        "source_files",
        "notices",
        "code",
        "setting",
        "message",
        "kind",
        "type",
        "traceback",
        "section",
        "stage",
        "signals_received",
        "signal_name",
        "timestamp_utc",
        "signals_truncated",
        "exit_exception",
        "output_dir",
        "tmpdir",
        "results_dir",
        "pubrun_install",
        "mount_point",
        "fstype",
        "is_network",
        "realpath",
        "open_disposition",
        "registration_source",
        "entry_type",
        "is_symlink",
        "symlink_target",
        "mtime_ns",
        "inode",
        "device",
        "digest",
        "caller_digest",
        "verified",
        "hash_status",
        "hash_status_detail",
        "observation_time",
        "evidence_source",
        "evidence_strength",
        "change_detected",
        "change_details",
        "access_observations",
        "hash_stats",
        "registration_count",
        "registered_before_creation",
        "accessed_at_utc",
        "registered_at_utc",
        "last_observed_at_utc",
        "metadata",
        "records_truncated",
        "hashing_summary",
        "max_hash_bytes",
        "max_total_hash_bytes",
        "max_total_hash_seconds",
        "total_bytes_hashed",
        "total_hash_seconds",
        "files_hashed",
        "files_skipped_over_budget",
        "files_changed",
        "files_failed",
        # invocation.executable and container fields
        "invoked",
        "shebang",
        "container",
        "runtime",
        "subcommand",
        "image",
        "image_path",
        "image_size_bytes",
        "image_mtime",
        "image_sha256",
        "image_sha256_skipped",
        # directory_fingerprint_summary, bounds, and hashing_summary fields
        "bounds",
        "content_bytes_hashed",
        "content_sampled_files",
        "content_truncated",
        "dataset_format",
        "dir_count",
        "directories_fingerprinted",
        "directory_fingerprint",
        "excludes_mtime",
        "file_count",
        "files_sampled",
        "max_content_files",
        "max_depth",
        "max_depth_observed",
        "max_entries",
        "max_seconds",
        "on_over_budget",
        "special_count",
        "symlink_count",
        "total_size_bytes",
        "truncated",
        "truncation_reason",
        "job_id",
        "array_job_id",
        "array_task_id",
        "array_task_count",
        "job_name",
        "partition",
        "selected_mode",
        "selected_behavior",
        "auto_start",
        "global_hooks",
        "patch_subprocesses",
        "patch_console",
        "signal_hooks",
        "force_console",
        "selected_by",
        "selected_source",
        "selected_at_utc",
        "core_loaded",
        "conflict_policy",
        "conflicts_detected",
        "requests",
        # config.resolved.json sections & keys
        "core",
        "imports",
        "events",
        "redaction",
        "logging",
        "display",
        "methods",
        "report",
        "diff",
        "registry",
        "group",
        "artifact_durability",
        "on_conflict",
        "record_provenance",
        "provenance_depth",
        "provenance_path_mode",
        "max_requests",
        "non_tty_mode",
        "jupyter_mode",
        "enabled",
        "max_tracked_events",
        "flush_interval_events",
        "on_inactive_annotate",
        "sensitive_keys_regex",
        "env_enabled",
        "argv_enabled",
        "depth",
        "allowlist",
        "max_tracked_commands",
        "check_dirty",
        "timeout",
        "total_timeout",
        "ignore_extensions",
        "compute_md5",
        "max_md5_bytes",
        "capture_gpu_clock_speed",
        "capture_gpu_fp_precision",
        "capture_cpu_clock_speed",
        "capture_cpu_fp_precision",
        "sample_interval_seconds",
        "max_consecutive_failures",
        "poll_timeout",
        "system_metrics",
        "file_io",
        "level",
        "max_tracked_files",
        "profiling",
        "backend",
        "write_summary",
        "color",
        "icons",
        "elapsed_format",
        "group_arrays",
        "format",
        "allow_external_meta_ref",
        "meta_ref_allowed_dirs",
        "ignore_standard",
        "ignore_basic",
        "ignore_deep",
        "show_same",
        "export_format",
        "wrap",
        "max_string_length",
        "fallback_on_empty",
        "state_dir",
        # bundle_manifest.json & RO-Crate 1.1 keys
        "bundle_type",
        "pubrun_version",
        "created_at_utc",
        "share_safe",
        "share_safety_version",
        "redacted",
        "ro_crate",
        "runs",
        "files",
        "archive_dir",
        "hydration_status",
        "inherited_sections",
        "media_type",
        "@context",
        "@graph",
        "@id",
        "@type",
        "conformsTo",
        "about",
        "description",
        "datePublished",
        "hasPart",
        "mentions",
        "license",
        "encodingFormat",
        "contentSize",
        "url",
        "instrument",
        "startTime",
        "endTime",
        "actionStatus",
        "object",
        "result",
        "identifier",
        "codeRepository",
        # reconciliation.json fixed schema keys
        "record_type",
        "reconciled_at_utc",
        "adapter",
        "confidence",
        "final",
        "evidence",
    }
)

# Manifest and reconciliation keys whose dict children are free-form user/plugin/adapter mappings.
_FREEFORM_DICT_KEYS: FrozenSet[str] = frozenset(
    {
        "extensions",
        "metadata",
        "registered_seeds",
        "change_details",
        "access_observations",
        "hash_stats",
        "evidence",
    }
)

_MARKER_SPLIT_RE: Pattern[str] = re.compile(r"(<redacted>|\[REDACTED\])")
_LEADING_REGEX_FLAGS_RE: Pattern[str] = re.compile(r"^\(\?([aiLmsux]+)\)(.*)$", re.DOTALL)

# Home and user-profile path detector (POSIX and Windows, tolerating JSON-escaped backslashes).
# Allow single spaces inside the user segment only when the spaced name runs to the matching
# path separator, so trailing prose after a bare home path is not swallowed.
_HOME_SEG_WORD = r"(?:[^\s/\\\"'`:;,|<>=()\[\]{}\x00-\x1f]|'(?=[^\W_]))+"
_HOME_SEG_SLASH = rf"(?:{_HOME_SEG_WORD}(?: {_HOME_SEG_WORD})*(?=/)|{_HOME_SEG_WORD})"
_HOME_SEG_BSLASH = rf"(?:{_HOME_SEG_WORD}(?: {_HOME_SEG_WORD})*(?=\\)|{_HOME_SEG_WORD})"
_HOME_PATH_RE: Pattern[str] = re.compile(
    rf"(?:/home|/Users)/{_HOME_SEG_SLASH}"
    rf"|[A-Za-z]:\\+[Uu]sers\\+{_HOME_SEG_BSLASH}"
    rf"|[A-Za-z]:/[Uu]sers/{_HOME_SEG_SLASH}"
)

# High-confidence token and private-key detectors.
_GITHUB_TOKEN_RE: Pattern[str] = re.compile(r"(?<![A-Za-z0-9])gh[pousr]_[A-Za-z0-9]{20,}")
_GITHUB_PAT_RE: Pattern[str] = re.compile(r"(?<![A-Za-z0-9])github_pat_[A-Za-z0-9_]{20,}")
_GITLAB_PAT_RE: Pattern[str] = re.compile(r"(?<![A-Za-z0-9])glpat-[A-Za-z0-9_-]{20,}")
_AWS_KEY_RE: Pattern[str] = re.compile(r"(?<![A-Za-z0-9])A(?:KIA|SIA)[0-9A-Z]{16}(?![A-Za-z0-9])")
_HF_TOKEN_RE: Pattern[str] = re.compile(r"(?<![A-Za-z0-9])hf_[A-Za-z0-9]{20,}")
_SLACK_TOKEN_RE: Pattern[str] = re.compile(r"(?<![A-Za-z0-9])xox[baprs]-[A-Za-z0-9-]{10,}")
_PEM_PRIVATE_KEY_RE: Pattern[str] = re.compile(
    r"-----(?:BEGIN|END) [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----"
)
_JWT_RE: Pattern[str] = re.compile(
    r"(?<![A-Za-z0-9])eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
)

_HIGH_CONFIDENCE_TOKEN_REGEXES: Tuple[Tuple[str, Pattern[str]], ...] = (
    ("openai_key", _OPENAI_KEY_RE),
    ("prefixed_key", _PREFIXED_KEY_VALUE_RE),
    ("github_token", _GITHUB_TOKEN_RE),
    ("github_pat", _GITHUB_PAT_RE),
    ("gitlab_pat", _GITLAB_PAT_RE),
    ("aws_access_key", _AWS_KEY_RE),
    ("huggingface_token", _HF_TOKEN_RE),
    ("slack_token", _SLACK_TOKEN_RE),
    ("pem_private_key", _PEM_PRIVATE_KEY_RE),
    ("jwt_token", _JWT_RE),
)

_WINDOWS_DRIVE_RE: Pattern[str] = re.compile(r"^[A-Za-z]:[/\\]")
_SCP_REMOTE_RE: Pattern[str] = re.compile(r"^([^/\s:@]+)@([^/\s:]+):")
_GENERIC_URI_USERINFO_RE: Pattern[str] = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://[^/\s]*@")

_DEGENERATE_IDENTITY_LOWER: FrozenSet[str] = frozenset({"unknown", "localhost", "local"})
_DEGENERATE_HOME_VALUES: FrozenSet[str] = frozenset({"~", "/", "\\"})

_HOME_ENV_KEYS_UPPER: FrozenSet[str] = frozenset({"HOME", "USERPROFILE"})
_USER_ENV_KEYS_UPPER: FrozenSet[str] = frozenset(
    {"USER", "LOGNAME", "USERNAME", "SLURM_JOB_USER", "PBS_O_LOGNAME"}
)
_HOST_ENV_KEYS_UPPER: FrozenSet[str] = frozenset(
    {
        "HOSTNAME",
        "HOST",
        "COMPUTERNAME",
        "SLURMD_NODENAME",
        "SLURM_SUBMIT_HOST",
        "PBS_O_HOST",
    }
)

_TEXT_EXTENSIONS: FrozenSet[str] = frozenset({".md", ".tex", ".log", ".txt"})
_MISSING = object()


def _is_scrub_skip_key(
    key: Optional[str],
    parent_key: Optional[str] = None,
    *,
    in_schema_object: bool,
) -> bool:
    """Return True when bare username/hostname boundary scans should skip `key`."""
    if not in_schema_object or not isinstance(key, str):
        return False
    if key in _SCRUB_SKIP_KEYS:
        return True
    if key == "status" and parent_key == "capture_state":
        return True
    if key == "commit" and parent_key == "git":
        return True
    return False


def _scope_regex(pattern_str: str) -> str:
    """Convert leading global inline regex flags into scoped group flags for safe union."""
    flags = ""
    rest = pattern_str
    while True:
        m = _LEADING_REGEX_FLAGS_RE.match(rest)
        if m is None:
            break
        flags += m.group(1)
        rest = m.group(2)
    if flags:
        dedup = "".join(dict.fromkeys(flags))
        return f"(?{dedup}:{rest})"
    return f"(?:{rest})"


def _extract_custom_secret_regex(config: Optional[Dict[str, Any]]) -> Optional[str]:
    """Return a validated custom non-empty sensitive_keys_regex from config, or None."""
    if not isinstance(config, dict):
        return None
    section = config.get("redaction")
    if not isinstance(section, dict):
        return None
    raw = section.get("sensitive_keys_regex")
    if not isinstance(raw, str) or not raw or raw == DEFAULT_SECRET_REGEX:
        return None
    try:
        re.compile(raw)
    except re.error:
        return None
    return raw


def _normalize_bundle_config(config: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Normalize config so bundle redaction and validation never weaken defaults.

    Forces ``env_enabled=True``, ``argv_enabled=True``, ``representation="redacted"``,
    and unions any valid custom ``sensitive_keys_regex`` with ``DEFAULT_SECRET_REGEX``.
    """
    custom = _extract_custom_secret_regex(config)
    effective_regex = DEFAULT_SECRET_REGEX
    if custom is not None:
        candidate = f"{_scope_regex(DEFAULT_SECRET_REGEX)}|{_scope_regex(custom)}"
        try:
            re.compile(candidate)
            effective_regex = candidate
        except re.error:
            effective_regex = DEFAULT_SECRET_REGEX
    return {
        "redaction": {
            "env_enabled": True,
            "argv_enabled": True,
            "representation": "redacted",
            "sensitive_keys_regex": effective_regex,
        }
    }


def _is_bundle_secret_key(key: str, config: Optional[Dict[str, Any]] = None) -> bool:
    """Return True when `key` matches default secret regex OR valid custom config regex."""
    if is_secret_key(key, None):
        return True
    custom = _extract_custom_secret_regex(config)
    if custom is not None:
        return is_secret_key(key, {"redaction": {"sensitive_keys_regex": custom}})
    return False


_SAFE_REDACTED_VALUE_KEYS: FrozenSet[str] = frozenset(
    {"representation", "value", "hash", "hash_algorithm", "hash_value"}
)


def _is_safe_redacted_value(obj: Any) -> bool:
    """Return True only for schema-valid non-plain, non-hashed redacted_value objects."""
    if not isinstance(obj, Mapping):
        return False
    if not (set(obj.keys()) <= _SAFE_REDACTED_VALUE_KEYS):
        return False
    if obj.get("representation") not in ("redacted", "suppressed", "unavailable"):
        return False
    if obj.get("value") is not None:
        return False
    if obj.get("hash") is not None:
        return False
    if obj.get("hash_algorithm") is not None:
        return False
    if obj.get("hash_value") is not None:
        return False
    return True


def _clean_home_dir_candidates(raw: str) -> List[str]:
    """Normalize a home path into non-degenerate literal candidates (both slash forms on Windows)."""
    if not isinstance(raw, str):
        return []
    cleaned = raw.rstrip("/\\")
    if (
        not cleaned
        or cleaned in _REDACTION_MARKERS
        or cleaned in _DEGENERATE_HOME_VALUES
        or len(cleaned) < 3
    ):
        return []
    # Reject bare drive root like "C:" after stripping trailing slash.
    if len(cleaned) == 2 and cleaned[1] == ":" and cleaned[0].isalpha():
        return []
    out = [cleaned]
    if _WINDOWS_DRIVE_RE.match(raw) or (len(cleaned) >= 3 and cleaned[1] == ":" and cleaned[0].isalpha()):
        win_bs = cleaned.replace("/", "\\")
        win_fs = cleaned.replace("\\", "/")
        for candidate in (win_bs, win_fs):
            if candidate not in out:
                out.append(candidate)
    return out


def _extract_home_prefixes_from_string(text: str) -> List[str]:
    """Extract POSIX or Windows home-directory prefixes from a path string."""
    if not isinstance(text, str) or not text:
        return []
    found: List[str] = []
    for match in _HOME_PATH_RE.finditer(text):
        matched = match.group(0)
        # Collapse JSON-escaped double backslashes to single backslashes when extracting prefixes.
        normalized = re.sub(r"\\+", r"\\", matched)
        for cand in _clean_home_dir_candidates(normalized):
            if cand not in found:
                found.append(cand)
    return found


def _is_valid_identity_token(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    if value in _REDACTION_MARKERS:
        return False
    if value.lower() in _DEGENERATE_IDENTITY_LOWER:
        return False
    return True


def _add_hostname_needles(raw: Any, target: Set[str]) -> None:
    if not _is_valid_identity_token(raw):
        return
    assert isinstance(raw, str)
    target.add(raw)
    if "." in raw:
        short = raw.split(".", 1)[0]
        if len(short) >= 3 and _is_valid_identity_token(short):
            target.add(short)


def _dedup_longest_first(values: Iterable[str]) -> Tuple[str, ...]:
    return tuple(sorted(set(values), key=lambda s: (-len(s), s)))


def _dedup_patterns(patterns: Iterable[Pattern[str]]) -> Tuple[Pattern[str], ...]:
    seen: Set[Tuple[str, int]] = set()
    out: List[Pattern[str]] = []
    for pat in patterns:
        key = (pat.pattern, pat.flags)
        if key not in seen:
            seen.add(key)
            out.append(pat)
    return tuple(out)


def _compile_extra_patterns(
    raw_patterns: Sequence[Union[str, Pattern[str]]],
) -> Tuple[Pattern[str], ...]:
    compiled: List[Pattern[str]] = []
    for item in raw_patterns:
        if isinstance(item, str):
            try:
                pat = re.compile(item)
            except re.error as exc:
                raise ValueError(f"invalid redaction regex pattern: {type(exc).__name__}") from exc
        elif isinstance(item, re.Pattern):
            pat = item
        else:
            raise ValueError("extra_patterns entries must be regex strings or compiled patterns")
        if pat.search("") is not None:
            raise ValueError("redaction regex pattern must not match the empty string")
        compiled.append(pat)
    return _dedup_patterns(compiled)


@dataclass(frozen=True)
class IdentityContext:
    """Observed host, user, home-path, and caller-supplied redaction needles."""

    home_dirs: Tuple[str, ...] = ()
    usernames: Tuple[str, ...] = ()
    hostnames: Tuple[str, ...] = ()
    extra_literals: Tuple[str, ...] = ()
    extra_patterns: Tuple[Pattern[str], ...] = ()

    @cached_property
    def _username_union_re(self) -> Optional[Pattern[str]]:
        if not self.usernames:
            return None
        return re.compile(
            r"(?<![A-Za-z0-9_])(?:"
            + "|".join(re.escape(u) for u in self.usernames)
            + r")(?![A-Za-z0-9_])"
        )

    @cached_property
    def _hostname_union_re(self) -> Optional[Pattern[str]]:
        if not self.hostnames:
            return None
        return re.compile(
            r"(?<![A-Za-z0-9_])(?:"
            + "|".join(re.escape(h) for h in self.hostnames)
            + r")(?![A-Za-z0-9_])"
        )

    @cached_property
    def _bare_redaction_regexes(self) -> Tuple[Tuple[str, Pattern[str]], ...]:
        bare_needles = sorted(
            (s for s in (set(self.usernames) | set(self.hostnames)) if s),
            key=lambda s: (-len(s), s),
        )
        return tuple(
            (
                needle,
                re.compile(
                    r"(?<![A-Za-z0-9_])" + re.escape(needle) + r"(?![A-Za-z0-9_])"
                ),
            )
            for needle in bare_needles
        )

    @cached_property
    def _literal_redaction_pairs(self) -> Tuple[Tuple[str, str], ...]:
        pairs: List[Tuple[str, str]] = []
        for home in self.home_dirs:
            if home:
                pairs.append((home, "home_paths"))
        for lit in self.extra_literals:
            if lit:
                pairs.append((lit, "extra_literals"))
        pairs.sort(key=lambda item: (-len(item[0]), item[0]))
        return tuple(pairs)

    @classmethod
    def from_manifest_and_runtime(
        cls,
        manifest: Optional[Mapping[str, Any]],
        *,
        include_runtime: bool = True,
        extra_literals: Sequence[str] = (),
        extra_patterns: Sequence[Union[str, Pattern[str]]] = (),
    ) -> IdentityContext:
        """Extract identity needles from an unredacted manifest and optional live runtime."""
        home_dirs: Set[str] = set()
        usernames: Set[str] = set()
        hostnames: Set[str] = set()

        def _collect_paths(val: Any) -> None:
            if isinstance(val, str):
                for prefix in _extract_home_prefixes_from_string(val):
                    home_dirs.add(prefix)

        if isinstance(manifest, Mapping):
            host = manifest.get("host")
            if isinstance(host, Mapping):
                _add_hostname_needles(host.get("hostname"), hostnames)

            process = manifest.get("process")
            if isinstance(process, Mapping):
                user = process.get("user")
                if isinstance(user, Mapping):
                    uname_obj = user.get("username")
                    if (
                        isinstance(uname_obj, Mapping)
                        and uname_obj.get("representation") == "plain"
                    ):
                        raw_user = uname_obj.get("value")
                        if isinstance(raw_user, str) and _is_valid_identity_token(raw_user):
                            usernames.add(raw_user)

            capture = manifest.get("capture")
            if isinstance(capture, Mapping):
                _collect_paths(capture.get("run_dir"))
                _collect_paths(capture.get("output_base_dir"))

            invocation = manifest.get("invocation")
            if isinstance(invocation, Mapping):
                wd = invocation.get("working_directory")
                if isinstance(wd, Mapping):
                    _collect_paths(wd.get("path"))
                    _collect_paths(wd.get("real_path"))
                script = invocation.get("script")
                if isinstance(script, Mapping):
                    _collect_paths(script.get("path"))
                    _collect_paths(script.get("real_path"))
                executable = invocation.get("executable")
                if isinstance(executable, Mapping):
                    for key in ("path", "real_path", "invoked", "shebang"):
                        _collect_paths(executable.get(key))
                    container = executable.get("container")
                    if isinstance(container, Mapping):
                        _collect_paths(container.get("image"))
                        _collect_paths(container.get("image_path"))

            py_info = manifest.get("python")
            if isinstance(py_info, Mapping):
                for key in ("executable", "prefix", "base_prefix", "virtual_env"):
                    _collect_paths(py_info.get(key))
                sys_path = py_info.get("sys_path")
                if isinstance(sys_path, list):
                    for item in sys_path:
                        _collect_paths(item)

            git_info = manifest.get("git")
            if isinstance(git_info, Mapping):
                _collect_paths(git_info.get("repo_root"))

            fs_info = manifest.get("filesystem")
            if isinstance(fs_info, Mapping):
                def _walk_fs(obj: Mapping[str, Any]) -> None:
                    for k, v in obj.items():
                        if k in ("path", "mount_point"):
                            _collect_paths(v)
                        elif isinstance(v, Mapping):
                            _walk_fs(v)

                _walk_fs(fs_info)

            env_info = manifest.get("environment")
            if isinstance(env_info, Mapping):
                def _collect_env_identity(
                    env_name: Any,
                    env_val_obj: Any,
                    *,
                    allow_plain_str: bool,
                ) -> None:
                    if not isinstance(env_name, str):
                        return
                    raw_val: Any = None
                    if allow_plain_str and isinstance(env_val_obj, str):
                        raw_val = env_val_obj
                    elif (
                        isinstance(env_val_obj, Mapping)
                        and env_val_obj.get("representation") == "plain"
                    ):
                        raw_val = env_val_obj.get("value")
                    if not isinstance(raw_val, str) or not raw_val:
                        return
                    upper = env_name.upper()
                    if upper in _HOME_ENV_KEYS_UPPER:
                        for cand in _clean_home_dir_candidates(raw_val):
                            home_dirs.add(cand)
                        _collect_paths(raw_val)
                    elif upper in _USER_ENV_KEYS_UPPER:
                        if _is_valid_identity_token(raw_val):
                            usernames.add(raw_val)
                    elif upper in _HOST_ENV_KEYS_UPPER:
                        _add_hostname_needles(raw_val, hostnames)

                variables = env_info.get("variables")
                if isinstance(variables, list):
                    for entry in variables:
                        if not isinstance(entry, Mapping):
                            continue
                        _collect_env_identity(
                            entry.get("name"),
                            entry.get("value"),
                            allow_plain_str=False,
                        )
                elif isinstance(variables, Mapping):
                    for env_name, env_val_obj in variables.items():
                        _collect_env_identity(
                            env_name,
                            env_val_obj,
                            allow_plain_str=True,
                        )

        if include_runtime:
            try:
                live_home = os.path.expanduser("~")
                for cand in _clean_home_dir_candidates(live_home):
                    home_dirs.add(cand)
            except Exception:
                pass
            try:
                live_user = getpass.getuser()
                if _is_valid_identity_token(live_user):
                    usernames.add(live_user)
            except Exception:
                pass
            # Use strictly local hostname syscalls and env vars; avoid socket.getfqdn(),
            # which triggers blocking reverse DNS / mDNS lookups (30-60s stalls on macOS
            # and unwanted network I/O on air-gapped HPC nodes).
            for host_fn in (platform.node, socket.gethostname):
                try:
                    _add_hostname_needles(host_fn(), hostnames)
                except Exception:
                    pass
            for env_host_key in ("HOSTNAME", "HOST", "COMPUTERNAME"):
                env_host = os.environ.get(env_host_key, "").strip()
                if env_host:
                    _add_hostname_needles(env_host, hostnames)

        cleaned_literals = [
            lit
            for lit in extra_literals
            if isinstance(lit, str) and lit and lit not in _REDACTION_MARKERS
        ]
        compiled_patterns = _compile_extra_patterns(extra_patterns)

        return cls(
            home_dirs=_dedup_longest_first(home_dirs),
            usernames=_dedup_longest_first(usernames),
            hostnames=_dedup_longest_first(hostnames),
            extra_literals=_dedup_longest_first(cleaned_literals),
            extra_patterns=compiled_patterns,
        )

    @classmethod
    def merge(cls, contexts: Sequence[IdentityContext]) -> IdentityContext:
        """Merge multiple IdentityContext instances with deduplication and longest-first order."""
        home_dirs: List[str] = []
        usernames: List[str] = []
        hostnames: List[str] = []
        extra_literals: List[str] = []
        extra_patterns: List[Pattern[str]] = []
        for ctx in contexts:
            home_dirs.extend(ctx.home_dirs)
            usernames.extend(ctx.usernames)
            hostnames.extend(ctx.hostnames)
            extra_literals.extend(ctx.extra_literals)
            extra_patterns.extend(ctx.extra_patterns)
        return cls(
            home_dirs=_dedup_longest_first(home_dirs),
            usernames=_dedup_longest_first(usernames),
            hostnames=_dedup_longest_first(hostnames),
            extra_literals=_dedup_longest_first(extra_literals),
            extra_patterns=_dedup_patterns(extra_patterns),
        )


@dataclass(frozen=True)
class ShareSafetyFinding:
    """Single non-echoing share-safety failure finding."""

    member: str
    location: str
    rule_id: str
    message: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "member": self.member,
            "location": self.location,
            "rule_id": self.rule_id,
            "message": self.message,
        }


@dataclass(frozen=True)
class ShareSafetyReport:
    """Aggregated share-safety validation result."""

    safe: bool
    version: int
    findings: Tuple[ShareSafetyFinding, ...]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "safe": self.safe,
            "version": self.version,
            "findings": [finding.to_dict() for finding in self.findings],
        }


def _get_dotted(mapping: Mapping[str, Any], dotted: str) -> Any:
    cur: Any = mapping
    for part in dotted.split("."):
        if not isinstance(cur, Mapping) or part not in cur:
            return _MISSING
        cur = cur[part]
    return cur


def _has_unsafe_uri_credentials(text: str) -> bool:
    """Return True if `text` contains unredacted or half-redacted URI userinfo."""
    # Relies on _DIAG_URI_USERPASS_RE and _DIAG_URI_TOKEN_RE matching through the
    # final `@` in the authority (including `@` in the username and the trailing
    # `(?![^\s/?#]*@)` lookahead), so half-redacted leftovers such as
    # `postgres://<redacted>@tP4ss@db/x` and `postgres://<redacted>@foo:bar@db/x`
    # fail closed instead of matching only the leading marker.
    for match in _DIAG_URI_USERPASS_RE.finditer(text):
        user, password = match.group(2), match.group(3)
        if user not in _REDACTION_MARKERS or password not in _REDACTION_MARKERS:
            return True
    for match in _DIAG_URI_TOKEN_RE.finditer(text):
        userinfo = match.group(2)
        if userinfo not in _REDACTION_MARKERS:
            return True
    return False


def _matches_identity_needles(
    segment: str,
    identity: Optional[IdentityContext],
    *,
    skip_bare_identity: bool = False,
) -> Optional[str]:
    """Return the first matched identity rule_id on a non-marker text segment, or None."""
    if identity is None or not segment:
        return None
    for home in identity.home_dirs:
        if home in segment:
            return "identity_home_dir"
    for lit in identity.extra_literals:
        if lit in segment:
            return "extra_literal_leak"
    for pat in identity.extra_patterns:
        if pat.search(segment) is not None:
            return "extra_pattern_leak"
    if not skip_bare_identity:
        user_re = identity._username_union_re
        if user_re is not None and user_re.search(segment) is not None:
            return "identity_username"
        host_re = identity._hostname_union_re
        if host_re is not None and host_re.search(segment) is not None:
            return "identity_hostname"
    return None


def _scan_string_rules(
    text: str,
    *,
    identity: Optional[IdentityContext],
    skip_bare_identity: bool = False,
) -> List[Tuple[str, str]]:
    """Return list of `(rule_id, non-echo message)` violations for `text`."""
    if not text or text in _REDACTION_MARKERS:
        return []
    issues: List[Tuple[str, str]] = []

    if _has_unsafe_uri_credentials(text):
        issues.append(
            ("uri_credentials", "string contains unredacted or partially redacted URI credentials")
        )

    parts = _MARKER_SPLIT_RE.split(text)
    home_found = False
    bearer_found = False
    token_rules_seen: Set[str] = set()
    identity_rules_seen: Set[str] = set()

    for idx in range(0, len(parts), 2):
        seg = parts[idx]
        if not seg:
            continue
        if not home_found and _HOME_PATH_RE.search(seg) is not None:
            home_found = True
            issues.append(
                ("home_path", "string contains an absolute home or user-profile path")
            )
        if not bearer_found and (
            _AUTH_HEADER_RE.search(seg) is not None
            or _BEARER_TOKEN_RE.search(seg) is not None
        ):
            bearer_found = True
            issues.append(
                ("bearer_token", "string contains an unredacted bearer or auth token")
            )
        for rule_id, pat in _HIGH_CONFIDENCE_TOKEN_REGEXES:
            if rule_id not in token_rules_seen and pat.search(seg) is not None:
                token_rules_seen.add(rule_id)
                issues.append(
                    (rule_id, f"string matches high-confidence credential pattern ({rule_id})")
                )
        id_rule = _matches_identity_needles(
            seg, identity, skip_bare_identity=skip_bare_identity
        )
        if id_rule is not None and id_rule not in identity_rules_seen:
            identity_rules_seen.add(id_rule)
            issues.append(
                (id_rule, f"string contains an unredacted identity needle ({id_rule})")
            )

    return issues


def _is_safe_git_remote_url_value(
    raw_url: str,
    *,
    identity: Optional[IdentityContext] = None,
) -> bool:
    """Return True only when a plain git.remote_url value is share-safe."""
    if not isinstance(raw_url, str) or not raw_url.strip():
        return False
    stripped = raw_url.strip()
    lower = stripped.lower()
    # Reject local paths and file URIs.
    if (
        lower.startswith("file:")
        or stripped.startswith("/")
        or stripped.startswith("\\")
        or stripped.startswith("~")
        or stripped.startswith("./")
        or stripped.startswith("../")
        or _WINDOWS_DRIVE_RE.match(stripped) is not None
    ):
        return False
    # Reject ANY embedded URI userinfo (including already-redacted [REDACTED]@).
    if (
        _DIAG_URI_USERPASS_RE.search(stripped) is not None
        or _DIAG_URI_TOKEN_RE.search(stripped) is not None
        or _GENERIC_URI_USERINFO_RE.search(stripped) is not None
    ):
        return False
    # Reject SCP-like non-git user prefixes (e.g. alice@host:repo or user:pass@host:repo).
    if "://" not in stripped:
        scp_match = _SCP_REMOTE_RE.match(stripped)
        if scp_match is not None:
            if scp_match.group(1) != "git":
                return False
        elif "@" in stripped.split("/", 1)[0]:
            return False
    # Reject home paths, tokens, and identity needles.
    if _scan_string_rules(stripped, identity=identity, skip_bare_identity=False):
        return False
    return True


def _format_location(parent: str, segment: str) -> str:
    if not parent or parent == "$":
        return segment
    if segment.startswith("["):
        return f"{parent}{segment}"
    return f"{parent}.{segment}"


def _walk_json_value(
    obj: Any,
    *,
    member: str,
    location: str,
    findings: List[ShareSafetyFinding],
    identity: Optional[IdentityContext],
    config: Optional[Dict[str, Any]],
    parent_key: Optional[str] = None,
    in_schema_object: bool = False,
    skip_git_remote_location: Optional[str] = None,
) -> None:
    """Recursively scan parsed JSON values and dict keys for leaks without echoing raw values."""
    if isinstance(obj, float):
        if not math.isfinite(obj):
            findings.append(
                ShareSafetyFinding(
                    member=member,
                    location=location,
                    rule_id="non_finite_number",
                    message="JSON document contains a non-RFC-8259 non-finite number",
                )
            )
        return

    if isinstance(obj, str):
        if skip_git_remote_location is not None and location == skip_git_remote_location:
            return
        skip_bare = _is_scrub_skip_key(
            parent_key, None, in_schema_object=in_schema_object
        )
        for rule_id, msg in _scan_string_rules(
            obj, identity=identity, skip_bare_identity=skip_bare
        ):
            findings.append(
                ShareSafetyFinding(
                    member=member,
                    location=location,
                    rule_id=rule_id,
                    message=msg,
                )
            )
        return

    if isinstance(obj, (list, tuple)):
        for idx, item in enumerate(obj):
            _walk_json_value(
                item,
                member=member,
                location=_format_location(location, f"[{idx}]"),
                findings=findings,
                identity=identity,
                config=config,
                parent_key=parent_key,
                in_schema_object=in_schema_object,
                skip_git_remote_location=skip_git_remote_location,
            )
        return

    if isinstance(obj, dict):
        for k, v in obj.items():
            if not isinstance(k, str):
                findings.append(
                    ShareSafetyFinding(
                        member=member,
                        location=_format_location(location, "<redacted-key>"),
                        rule_id="non_string_key",
                        message="JSON object contains a non-string key",
                    )
                )
                continue

            is_fixed_schema_key = in_schema_object and k in _SCHEMA_STRUCTURAL_KEYS
            key_issues = _scan_string_rules(
                k,
                identity=identity,
                skip_bare_identity=is_fixed_schema_key,
            )
            key_is_unsafe = bool(key_issues)
            safe_key_segment = "<redacted-key>" if key_is_unsafe else k
            child_loc = _format_location(location, safe_key_segment)

            if key_is_unsafe:
                for rule_id, _msg in key_issues:
                    findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location=child_loc,
                            rule_id=f"key_{rule_id}",
                            message=f"JSON object key contains an unredacted sensitive value ({rule_id})",
                        )
                    )

            if _is_bundle_secret_key(k, config):
                if not (
                    v is None
                    or (isinstance(v, str) and v in _REDACTION_MARKERS)
                    or _is_safe_redacted_value(v)
                ):
                    findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location=child_loc,
                            rule_id="unredacted_secret_key",
                            message="value for sensitive key is not safely redacted",
                        )
                    )
                    # Do not recurse into unredacted secret dict to avoid echoing or duplicate noise,
                    # unless it is a container whose keys might themselves be unsafe.
                    if not isinstance(v, (dict, list, tuple)):
                        continue

            child_in_schema = in_schema_object and (k not in _FREEFORM_DICT_KEYS)

            if isinstance(v, str):
                if skip_git_remote_location is not None and child_loc == skip_git_remote_location:
                    continue
                skip_bare = _is_scrub_skip_key(
                    k, parent_key, in_schema_object=in_schema_object
                )
                for rule_id, msg in _scan_string_rules(
                    v, identity=identity, skip_bare_identity=skip_bare
                ):
                    findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location=child_loc,
                            rule_id=rule_id,
                            message=msg,
                        )
                    )
            else:
                _walk_json_value(
                    v,
                    member=member,
                    location=child_loc,
                    findings=findings,
                    identity=identity,
                    config=config,
                    parent_key=k,
                    in_schema_object=child_in_schema,
                    skip_git_remote_location=skip_git_remote_location,
                )


_REQUIRED_REDACTED_MANIFEST_FIELDS: Tuple[str, ...] = (
    "host.hostname",
    "python.executable",
    "python.prefix",
    "python.base_prefix",
    "python.virtual_env",
    "capture.output_base_dir",
    "capture.run_dir",
    "invocation.working_directory.path",
    "invocation.working_directory.real_path",
    "invocation.executable.path",
    "invocation.executable.real_path",
    "invocation.executable.container.image_path",
    "git.repo_root",
    "meta_ref",
    "config.sources_path",
    "scheduler.job_id",
    "scheduler.array_job_id",
)


def _check_manifest_structural(
    manifest: Dict[str, Any],
    *,
    member: str,
    identity: Optional[IdentityContext],
    config: Optional[Dict[str, Any]],
) -> List[ShareSafetyFinding]:
    findings: List[ShareSafetyFinding] = []

    # Rule group 1: Required-redacted scalar fields.
    for dotted in _REQUIRED_REDACTED_MANIFEST_FIELDS:
        val = _get_dotted(manifest, dotted)
        if val is _MISSING or val is None:
            continue
        if not isinstance(val, str) or val != REDACTED:
            findings.append(
                ShareSafetyFinding(
                    member=member,
                    location=dotted,
                    rule_id="unredacted_manifest_field",
                    message=f'field `{dotted}` must equal "{REDACTED}" when present',
                )
            )

    # process.user.username, uid, gid
    proc_user = _get_dotted(manifest, "process.user")
    if isinstance(proc_user, dict):
        if "username" in proc_user and proc_user["username"] is not None:
            if not _is_safe_redacted_value(proc_user["username"]):
                findings.append(
                    ShareSafetyFinding(
                        member=member,
                        location="process.user.username",
                        rule_id="unredacted_manifest_field",
                        message="field `process.user.username` must be a safe redacted_value object",
                    )
                )
        for id_field in ("uid", "gid"):
            if id_field in proc_user and proc_user[id_field] is not None:
                findings.append(
                    ShareSafetyFinding(
                        member=member,
                        location=f"process.user.{id_field}",
                        rule_id="unredacted_manifest_field",
                        message=f"field `process.user.{id_field}` must be null in a share-safe bundle",
                    )
                )
    elif proc_user is not _MISSING and proc_user is not None:
        findings.append(
            ShareSafetyFinding(
                member=member,
                location="process.user",
                rule_id="malformed_manifest_field",
                message="field `process.user` must be an object or null",
            )
        )

    # python.sys_path
    sys_path = _get_dotted(manifest, "python.sys_path")
    if sys_path is not _MISSING and sys_path is not None:
        if not isinstance(sys_path, list):
            findings.append(
                ShareSafetyFinding(
                    member=member,
                    location="python.sys_path",
                    rule_id="malformed_manifest_field",
                    message="field `python.sys_path` must be a list",
                )
            )
        else:
            for idx, entry in enumerate(sys_path):
                if entry is not None and (not isinstance(entry, str) or entry != REDACTED):
                    findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location=f"python.sys_path[{idx}]",
                            rule_id="unredacted_manifest_field",
                            message=f'field `python.sys_path[{idx}]` must equal "{REDACTED}"',
                        )
                    )

    # config.resolved_config_path and config.source_files[*].path
    resolved_cfg_path = _get_dotted(manifest, "config.resolved_config_path")
    if resolved_cfg_path is not _MISSING and resolved_cfg_path is not None:
        if not isinstance(resolved_cfg_path, str) or (
            resolved_cfg_path != REDACTED and resolved_cfg_path not in _SAFE_CONFIG_FILENAMES
        ):
            findings.append(
                ShareSafetyFinding(
                    member=member,
                    location="config.resolved_config_path",
                    rule_id="unredacted_manifest_field",
                    message=(
                        f'field `config.resolved_config_path` must equal "{REDACTED}" '
                        'or "config.resolved.json"'
                    ),
                )
            )

    source_files = _get_dotted(manifest, "config.source_files")
    if isinstance(source_files, list):
        for idx, sf in enumerate(source_files):
            if isinstance(sf, dict) and sf.get("path") is not None:
                sf_path = sf["path"]
                if not isinstance(sf_path, str) or sf_path != REDACTED:
                    findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location=f"config.source_files[{idx}].path",
                            rule_id="unredacted_manifest_field",
                            message=f'field `config.source_files[{idx}].path` must equal "{REDACTED}"',
                        )
                    )

    # packages.records[*].location
    pkg_records = _get_dotted(manifest, "packages.records")
    if isinstance(pkg_records, list):
        for idx, rec in enumerate(pkg_records):
            if isinstance(rec, dict) and rec.get("location") is not None:
                loc_val = rec["location"]
                if not isinstance(loc_val, str) or loc_val != REDACTED:
                    findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location=f"packages.records[{idx}].location",
                            rule_id="unredacted_manifest_field",
                            message=f'field `packages.records[{idx}].location` must equal "{REDACTED}"',
                        )
                    )

    # subprocesses[*].cwd
    subprocs = manifest.get("subprocesses")
    if isinstance(subprocs, list):
        for idx, sp in enumerate(subprocs):
            if isinstance(sp, dict) and sp.get("cwd") is not None:
                cwd_val = sp["cwd"]
                if not isinstance(cwd_val, str) or cwd_val != REDACTED:
                    findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location=f"subprocesses[{idx}].cwd",
                            rule_id="unredacted_manifest_field",
                            message=f'field `subprocesses[{idx}].cwd` must equal "{REDACTED}"',
                        )
                    )

    # console.{stdout,stderr,combined}.path
    console = manifest.get("console")
    if isinstance(console, dict):
        for stream_name in ("stdout", "stderr", "combined"):
            stream = console.get(stream_name)
            if isinstance(stream, dict) and stream.get("path") is not None:
                sp_val = stream["path"]
                if not isinstance(sp_val, str) or (
                    sp_val != REDACTED and sp_val not in _SAFE_CONSOLE_FILENAMES
                ):
                    findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location=f"console.{stream_name}.path",
                            rule_id="unredacted_manifest_field",
                            message=(
                                f'field `console.{stream_name}.path` must equal "{REDACTED}" '
                                "or a safe bare console log filename"
                            ),
                        )
                    )

    # filesystem.*.{path,mount_point}
    fs_val = manifest.get("filesystem")
    if isinstance(fs_val, dict):
        def _check_fs(obj: Dict[str, Any], prefix: str) -> None:
            for k, v in obj.items():
                if k in ("path", "mount_point") and v is not None:
                    if not isinstance(v, str) or v != REDACTED:
                        findings.append(
                            ShareSafetyFinding(
                                member=member,
                                location=f"{prefix}.{k}",
                                rule_id="unredacted_manifest_field",
                                message=f'field `{prefix}.{k}` must equal "{REDACTED}"',
                            )
                        )
                elif isinstance(v, dict):
                    _check_fs(v, f"{prefix}.{k}")

        _check_fs(fs_val, "filesystem")

    # Rule group 2b: Sensitive registered seed names (determinism.registered_seeds).
    reg_seeds = _get_dotted(manifest, "determinism.registered_seeds")
    if isinstance(reg_seeds, list):
        for idx, entry in enumerate(reg_seeds):
            if not isinstance(entry, Mapping):
                continue
            seed_name = entry.get("name")
            seed_val = entry.get("value")
            if isinstance(seed_name, str) and _is_bundle_secret_key(seed_name, config):
                if not (
                    seed_val is None
                    or (isinstance(seed_val, str) and seed_val in _REDACTION_MARKERS)
                    or _is_safe_redacted_value(seed_val)
                ):
                    findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location=f"determinism.registered_seeds[{idx}].value",
                            rule_id="unredacted_secret_key",
                            message="value for sensitive registered seed name is not safely redacted",
                        )
                    )

    # Rule group 2: Sensitive and identifying environment variables.
    env_vars = _get_dotted(manifest, "environment.variables")
    if isinstance(env_vars, list):
        for idx, entry in enumerate(env_vars):
            if not isinstance(entry, dict):
                continue
            env_name = entry.get("name")
            env_val = entry.get("value")
            if isinstance(env_name, str) and (
                _is_bundle_secret_key(env_name, config)
                or env_name.upper() in _IDENTIFYING_ENV_VARS
            ):
                if not _is_safe_redacted_value(env_val):
                    findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location=f"environment.variables[{idx}]",
                            rule_id="unredacted_env_var",
                            message="sensitive or identifying environment variable is not safely redacted",
                        )
                    )
            elif isinstance(env_val, Mapping) and (
                env_val.get("representation") == "hashed"
                or env_val.get("hash") is not None
                or env_val.get("hash_value") is not None
                or env_val.get("hash_algorithm") is not None
            ):
                findings.append(
                    ShareSafetyFinding(
                        member=member,
                        location=f"environment.variables[{idx}]",
                        rule_id="unredacted_env_var",
                        message="environment variable must not carry a hashed representation or hash digest in a shareable bundle",
                    )
                )
            elif (
                isinstance(env_val, Mapping)
                and env_val.get("representation") in ("redacted", "suppressed", "unavailable")
                and not _is_safe_redacted_value(env_val)
            ):
                findings.append(
                    ShareSafetyFinding(
                        member=member,
                        location=f"environment.variables[{idx}]",
                        rule_id="unredacted_env_var",
                        message="environment variable redacted_value contains disallowed fields",
                    )
                )
    elif isinstance(env_vars, Mapping):
        for env_name, env_val in env_vars.items():
            if not isinstance(env_name, str):
                continue
            loc = (
                "environment.variables.<redacted-key>"
                if _scan_string_rules(env_name, identity=identity)
                else f"environment.variables.{env_name}"
            )
            if (
                _is_bundle_secret_key(env_name, config)
                or env_name.upper() in _IDENTIFYING_ENV_VARS
            ):
                if not _is_safe_redacted_value(env_val):
                    findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location=loc,
                            rule_id="unredacted_env_var",
                            message="sensitive or identifying environment variable is not safely redacted",
                        )
                    )
            elif isinstance(env_val, Mapping) and (
                env_val.get("representation") == "hashed"
                or env_val.get("hash") is not None
                or env_val.get("hash_value") is not None
                or env_val.get("hash_algorithm") is not None
            ):
                findings.append(
                    ShareSafetyFinding(
                        member=member,
                        location=loc,
                        rule_id="unredacted_env_var",
                        message="environment variable must not carry a hashed representation or hash digest in a shareable bundle",
                    )
                )
            elif (
                isinstance(env_val, Mapping)
                and env_val.get("representation") in ("redacted", "suppressed", "unavailable")
                and not _is_safe_redacted_value(env_val)
            ):
                findings.append(
                    ShareSafetyFinding(
                        member=member,
                        location=loc,
                        rule_id="unredacted_env_var",
                        message="environment variable redacted_value contains disallowed fields",
                    )
                )

    # Rule group 3: Git remote URI safety.
    git_remote = _get_dotted(manifest, "git.remote_url")
    if git_remote is not _MISSING and git_remote is not None:
        if _is_safe_redacted_value(git_remote):
            pass
        elif (
            isinstance(git_remote, dict)
            and git_remote.get("representation") == "plain"
            and isinstance(git_remote.get("value"), str)
            and _is_safe_git_remote_url_value(git_remote["value"], identity=identity)
        ):
            pass
        else:
            findings.append(
                ShareSafetyFinding(
                    member=member,
                    location="git.remote_url",
                    rule_id="unsafe_git_remote_url",
                    message="field `git.remote_url` is not a safe redacted_value or public remote URL",
                )
            )

    return findings


def _validator_error_report(member: str, exc: BaseException) -> ShareSafetyReport:
    return ShareSafetyReport(
        safe=False,
        version=BUNDLE_SHARE_SAFETY_VERSION,
        findings=(
            ShareSafetyFinding(
                member=member,
                location="$",
                rule_id="validator_error",
                message=f"internal share-safety validator error ({type(exc).__name__})",
            ),
        ),
    )


def check_manifest_share_safe(
    manifest: Any,
    *,
    member: str = "manifest.json",
    identity: Optional[IdentityContext] = None,
    config: Optional[Dict[str, Any]] = None,
) -> ShareSafetyReport:
    """Validate a parsed `manifest.json` object against all structural and leak rules."""
    try:
        if not isinstance(manifest, dict):
            return ShareSafetyReport(
                safe=False,
                version=BUNDLE_SHARE_SAFETY_VERSION,
                findings=(
                    ShareSafetyFinding(
                        member=member,
                        location="$",
                        rule_id="invalid_manifest_type",
                        message="manifest top-level JSON must be an object",
                    ),
                ),
            )
        findings = _check_manifest_structural(
            manifest, member=member, identity=identity, config=config
        )
        _walk_json_value(
            manifest,
            member=member,
            location="$",
            findings=findings,
            identity=identity,
            config=config,
            in_schema_object=True,
            skip_git_remote_location="git.remote_url.value",
        )
        return ShareSafetyReport(
            safe=len(findings) == 0,
            version=BUNDLE_SHARE_SAFETY_VERSION,
            findings=tuple(findings),
        )
    except Exception as exc:
        return _validator_error_report(member, exc)


def check_json_document_share_safe(
    doc: Any,
    *,
    member: str = "document.json",
    identity: Optional[IdentityContext] = None,
    config: Optional[Dict[str, Any]] = None,
    _in_schema_object: bool = False,
) -> ShareSafetyReport:
    """Validate any parsed JSON value for home paths, tokens, secret keys, and identity leaks."""
    try:
        findings: List[ShareSafetyFinding] = []
        _walk_json_value(
            doc,
            member=member,
            location="$",
            findings=findings,
            identity=identity,
            config=config,
            in_schema_object=_in_schema_object,
        )
        return ShareSafetyReport(
            safe=len(findings) == 0,
            version=BUNDLE_SHARE_SAFETY_VERSION,
            findings=tuple(findings),
        )
    except Exception as exc:
        return _validator_error_report(member, exc)


def check_config_share_safe(
    config_doc: Any,
    *,
    member: str = "config.resolved.json",
    identity: Optional[IdentityContext] = None,
    config: Optional[Dict[str, Any]] = None,
) -> ShareSafetyReport:
    """Validate a parsed `config.resolved.json` object for path fields and secret/identity leaks."""
    try:
        if not isinstance(config_doc, dict):
            return ShareSafetyReport(
                safe=False,
                version=BUNDLE_SHARE_SAFETY_VERSION,
                findings=(
                    ShareSafetyFinding(
                        member=member,
                        location="$",
                        rule_id="invalid_config_type",
                        message="resolved config top-level JSON must be an object",
                    ),
                ),
            )
        findings: List[ShareSafetyFinding] = []
        for dotted in ("core.output_dir", "core.meta_ref", "registry.state_dir"):
            val = _get_dotted(config_doc, dotted)
            if val is _MISSING or val is None or val == "":
                continue
            if not isinstance(val, str) or val not in _REDACTION_MARKERS:
                findings.append(
                    ShareSafetyFinding(
                        member=member,
                        location=dotted,
                        rule_id="unredacted_config_field",
                        message=f"field `{dotted}` must be redacted when non-empty",
                    )
                )

        allowed_dirs = _get_dotted(config_doc, "report.meta_ref_allowed_dirs")
        if allowed_dirs is not _MISSING and allowed_dirs is not None:
            if not isinstance(allowed_dirs, list):
                findings.append(
                    ShareSafetyFinding(
                        member=member,
                        location="report.meta_ref_allowed_dirs",
                        rule_id="malformed_config_field",
                        message="field `report.meta_ref_allowed_dirs` must be a list",
                    )
                )
            else:
                for idx, entry in enumerate(allowed_dirs):
                    if entry is None or entry == "":
                        continue
                    if not isinstance(entry, str) or entry not in _REDACTION_MARKERS:
                        findings.append(
                            ShareSafetyFinding(
                                member=member,
                                location=f"report.meta_ref_allowed_dirs[{idx}]",
                                rule_id="unredacted_config_field",
                                message=(
                                    f"field `report.meta_ref_allowed_dirs[{idx}]` "
                                    "must be redacted when non-empty"
                                ),
                            )
                        )

        _walk_json_value(
            config_doc,
            member=member,
            location="$",
            findings=findings,
            identity=identity,
            config=config,
            in_schema_object=True,
        )
        return ShareSafetyReport(
            safe=len(findings) == 0,
            version=BUNDLE_SHARE_SAFETY_VERSION,
            findings=tuple(findings),
        )
    except Exception as exc:
        return _validator_error_report(member, exc)


def check_text_share_safe(
    text: Any,
    *,
    member: str = "text.txt",
    identity: Optional[IdentityContext] = None,
    config: Optional[Dict[str, Any]] = None,
) -> ShareSafetyReport:
    """Validate Markdown, LaTeX, console log, or plain text content line-by-line."""
    del config  # Reserved for API symmetry with JSON validators.
    try:
        if not isinstance(text, str):
            return ShareSafetyReport(
                safe=False,
                version=BUNDLE_SHARE_SAFETY_VERSION,
                findings=(
                    ShareSafetyFinding(
                        member=member,
                        location="$",
                        rule_id="invalid_text_type",
                        message="text member payload must be a string",
                    ),
                ),
            )
        findings: List[ShareSafetyFinding] = []
        for line_no, line in enumerate(text.splitlines(), start=1):
            for rule_id, msg in _scan_string_rules(
                line, identity=identity, skip_bare_identity=False
            ):
                findings.append(
                    ShareSafetyFinding(
                        member=member,
                        location=f"line:{line_no}",
                        rule_id=rule_id,
                        message=msg,
                    )
                )
        return ShareSafetyReport(
            safe=len(findings) == 0,
            version=BUNDLE_SHARE_SAFETY_VERSION,
            findings=tuple(findings),
        )
    except Exception as exc:
        return _validator_error_report(member, exc)


def _reject_nonfinite_json_constant(_token: str) -> Any:
    raise ValueError("non-RFC-8259 JSON constant is not allowed")


def _parse_strict_json(text: str) -> Any:
    return json.loads(text, parse_constant=_reject_nonfinite_json_constant)


def check_bundle_members_share_safe(
    members: Mapping[str, bytes],
    *,
    identity: Optional[IdentityContext] = None,
    config: Optional[Dict[str, Any]] = None,
) -> ShareSafetyReport:
    """Validate every member byte payload planned for or extracted from a provenance bundle.

    Routes members strictly by POSIX basename and file suffix, rejecting binary or
    unknown extensions, invalid UTF-8, malformed JSON/JSONL, and non-RFC-8259
    ``NaN``/``Infinity`` constants. Fails closed on any unexpected internal error
    without echoing exception text.
    """
    try:
        if not isinstance(members, Mapping):
            return ShareSafetyReport(
                safe=False,
                version=BUNDLE_SHARE_SAFETY_VERSION,
                findings=(
                    ShareSafetyFinding(
                        member="<bundle>",
                        location="$",
                        rule_id="invalid_members_mapping",
                        message="bundle members input must be a mapping of path to bytes",
                    ),
                ),
            )

        all_findings: List[ShareSafetyFinding] = []
        for member, raw_bytes in members.items():
            if not isinstance(member, str) or not isinstance(raw_bytes, (bytes, bytearray)):
                all_findings.append(
                    ShareSafetyFinding(
                        member=member if isinstance(member, str) else "<invalid-member>",
                        location="$",
                        rule_id="invalid_member_entry",
                        message="bundle member must map a string path to bytes",
                    )
                )
                continue

            posix_path = PurePosixPath(member)
            basename = posix_path.name.lower()
            suffix = posix_path.suffix.lower()

            if (
                basename not in ("manifest.json", "config.resolved.json")
                and suffix not in (".json", ".jsonl")
                and suffix not in _TEXT_EXTENSIONS
            ):
                all_findings.append(
                    ShareSafetyFinding(
                        member=member,
                        location="$",
                        rule_id="disallowed_member_type",
                        message="member has an unsupported or binary file extension",
                    )
                )
                continue

            try:
                text = bytes(raw_bytes).decode("utf-8")
            except UnicodeDecodeError:
                all_findings.append(
                    ShareSafetyFinding(
                        member=member,
                        location="$",
                        rule_id="invalid_utf8",
                        message="member bytes are not valid UTF-8",
                    )
                )
                continue

            if basename == "manifest.json":
                try:
                    parsed = _parse_strict_json(text)
                except ValueError:
                    all_findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location="$",
                            rule_id="invalid_json",
                            message="member is not valid strict RFC 8259 JSON",
                        )
                    )
                    continue
                rep = check_manifest_share_safe(
                    parsed, member=member, identity=identity, config=config
                )
                all_findings.extend(rep.findings)
            elif basename == "config.resolved.json":
                try:
                    parsed = _parse_strict_json(text)
                except ValueError:
                    all_findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location="$",
                            rule_id="invalid_json",
                            message="member is not valid strict RFC 8259 JSON",
                        )
                    )
                    continue
                rep = check_config_share_safe(
                    parsed, member=member, identity=identity, config=config
                )
                all_findings.extend(rep.findings)
            elif suffix == ".json":
                try:
                    parsed = _parse_strict_json(text)
                except ValueError:
                    all_findings.append(
                        ShareSafetyFinding(
                            member=member,
                            location="$",
                            rule_id="invalid_json",
                            message="member is not valid strict RFC 8259 JSON",
                        )
                    )
                    continue
                is_schema_doc = basename in (
                    "bundle_manifest.json",
                    "ro-crate-metadata.json",
                    "reconciliation.json",
                )
                rep = check_json_document_share_safe(
                    parsed,
                    member=member,
                    identity=identity,
                    config=config,
                    _in_schema_object=is_schema_doc,
                )
                all_findings.extend(rep.findings)
            elif suffix == ".jsonl":
                for line_no, raw_line in enumerate(text.split("\n"), start=1):
                    line = raw_line[:-1] if raw_line.endswith("\r") else raw_line
                    if not line.strip():
                        continue
                    try:
                        parsed = _parse_strict_json(line)
                    except ValueError:
                        all_findings.append(
                            ShareSafetyFinding(
                                member=member,
                                location=f"line:{line_no}",
                                rule_id="invalid_jsonl",
                                message="line is not valid strict RFC 8259 JSON",
                            )
                        )
                        continue
                    rep = check_json_document_share_safe(
                        parsed, member=member, identity=identity, config=config
                    )
                    for finding in rep.findings:
                        loc = (
                            f"line:{line_no}"
                            if finding.location == "$"
                            else f"line:{line_no}:{finding.location}"
                        )
                        all_findings.append(
                            ShareSafetyFinding(
                                member=member,
                                location=loc,
                                rule_id=finding.rule_id,
                                message=finding.message,
                            )
                        )
            else:
                rep = check_text_share_safe(
                    text, member=member, identity=identity, config=config
                )
                all_findings.extend(rep.findings)

        return ShareSafetyReport(
            safe=len(all_findings) == 0,
            version=BUNDLE_SHARE_SAFETY_VERSION,
            findings=tuple(all_findings),
        )
    except Exception as exc:
        return _validator_error_report("<bundle>", exc)
