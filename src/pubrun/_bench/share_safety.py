"""Structural share-safety validator for benchmark result JSON (IPD 20260721-2255-01).

This is a VALIDATOR, not a redactor. It answers one question: "is this result already
safe to publish?" by checking that privacy-sensitive fields carry the expected redaction
marker and that no unredacted-looking value survives. It does NOT produce redacted output
(that is ``src/pubrun/capture/redaction.py``'s job, and the harness's redaction pass), and it
does NOT compare against the current machine's live hostname (meaningless server-side: the
CI runner is a different machine than the submitter). The check is STRUCTURAL
(is-it-redacted), not identity-based (does-it-match-this-host).

Packaged inside ``pubrun._bench`` using standard-library modules only and shared by:
  - the local ``pubrun bench`` command-line interface (CLI) and harness self-check gate, and
  - the server-side GitHub Actions intake validator (via the ``benchmarks/share_safety.py``
    checkout shim),
so local and server checks stay in lockstep.
"""
from __future__ import annotations

import json as _json
import re
from typing import Any, Dict, List, Tuple

# Versioned so an accepted result can record which ruleset validated it, and so the local
# client and the server Action can assert they agree.
SHARE_SAFETY_VERSION = 1

REDACTED = "<redacted>"

# Absolute home / user-profile path shapes that must never appear in a shareable result.
# Detection patterns only (reused idea from scripts/sanitize_paths.py); NOT live-host based.
# The scan runs over the JSON-serialized document, where a single backslash is escaped to
# two, so the Windows pattern tolerates one-or-more backslashes (\\+) between segments.
_HOME_PATH_RE = re.compile(
    r"(?:/home|/Users)/[^/\\\"\s]+"                 # POSIX: /home/<x> or /Users/<x> (Unicode-safe)
    r"|[A-Za-z]:(?:\\+|/)[Uu]sers(?:\\+|/)[^/\\\"]+"  # Windows: C:\Users\<x> or C:/Users/<x>
)

# Intermediate dict containers that must not be non-dict non-null values (otherwise nested
# sensitive keys inside them would be silently skipped by `_get`).
_CONTAINER_DICT_PATHS = (
    "machine",
    "machine.host",
    "machine.python",
    "machine.slurm",
)

# Dotted paths (into the result dict) whose leaf value MUST equal the redaction marker when
# present and non-null. These are the fields the harness redacts; if any carries a real value
# that is not the marker, the file is not safe. `None` is allowed (e.g. `virtual_env` on a
# non-venv run, or an optional field that was never captured): a null carries no identity.
_MUST_BE_REDACTED = (
    "machine.host.hostname",
    "machine.python.executable",
    "machine.python.prefix",
    "machine.python.base_prefix",
    "machine.python.virtual_env",
    "machine.python_executable",
    "machine.slurm.node",
    "machine.slurm.job_id",
)

_MISSING = object()


def _get(d: Dict[str, Any], dotted: str) -> Any:
    cur: Any = d
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return _MISSING
        cur = cur[part]
    return cur


def check_share_safe(result: Dict[str, Any]) -> Tuple[bool, List[str]]:
    """Return (is_safe, reasons). reasons is empty when safe.

    Rules (structural):
      1. Each field in _MUST_BE_REDACTED, when PRESENT and not null, must equal "<redacted>"
         (a non-string value such as an integer job id is also unsafe).
      2. No absolute home/user-profile path may appear anywhere in the serialized document.
    A missing field is not by itself unsafe (a partial/older result may omit it); an
    unredacted PRESENT value is unsafe.
    """
    reasons: List[str] = []

    for dotted in _CONTAINER_DICT_PATHS:
        val = _get(result, dotted)
        if val is not _MISSING and val is not None and not isinstance(val, dict):
            reasons.append(f"field `{dotted}` must be an object or null")

    for dotted in _MUST_BE_REDACTED:
        val = _get(result, dotted)
        if val is _MISSING or val is None:
            continue
        if not isinstance(val, str) or val != REDACTED:
            # Report the field, never the raw value (do not echo a potential leak).
            reasons.append(f'field `{dotted}` is not redacted (must equal "{REDACTED}")')

    # List-typed sensitive paths (machine.python.sys_path)
    sys_path_val = _get(result, "machine.python.sys_path")
    if sys_path_val is not _MISSING and sys_path_val is not None:
        if not isinstance(sys_path_val, list):
            reasons.append("field `machine.python.sys_path` must be a list or null")
        else:
            for entry in sys_path_val:
                if entry is not None and (not isinstance(entry, str) or entry != REDACTED):
                    reasons.append(
                        f'field `machine.python.sys_path` contains an unredacted entry (must equal "{REDACTED}")'
                    )
                    break

    # Filesystem path / mount_point fields anywhere under machine.filesystem
    _safe_fs_key_re = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
    fs_val = _get(result, "machine.filesystem")
    if fs_val is not _MISSING and fs_val is not None:
        if not isinstance(fs_val, (dict, list)):
            reasons.append("field `machine.filesystem` must be an object, list, or null")
        else:
            def _check_fs(obj: Any, prefix: str) -> None:
                if isinstance(obj, dict):
                    for k, v in obj.items():
                        safe_k = (
                            k
                            if isinstance(k, str) and _safe_fs_key_re.match(k)
                            else "<key>"
                        )
                        if k in ("path", "mount_point") and v is not None:
                            if not isinstance(v, str) or v != REDACTED:
                                reasons.append(
                                    f'field `{prefix}.{safe_k}` is not redacted (must equal "{REDACTED}")'
                                )
                        elif isinstance(v, (dict, list)):
                            _check_fs(v, f"{prefix}.{safe_k}")
                elif isinstance(obj, list):
                    for idx, item in enumerate(obj):
                        if isinstance(item, (dict, list)):
                            _check_fs(item, f"{prefix}[{idx}]")

            _check_fs(fs_val, "machine.filesystem")

    # Whole-document scan for home/user-profile paths. Serialize once with ensure_ascii=False
    # so non-ASCII usernames remain literal instead of \uXXXX escapes.
    blob = _json.dumps(result, ensure_ascii=False)
    if _HOME_PATH_RE.search(blob):
        reasons.append("an absolute home or user-profile path is present somewhere in the result")

    return (len(reasons) == 0, reasons)


def check_share_safe_text(text: str) -> Tuple[bool, List[str]]:
    """Convenience wrapper: parse JSON text then check. Returns (False, [reason]) on parse
    failure so callers get a uniform result."""
    try:
        result = _json.loads(text)
    except (ValueError, TypeError) as e:
        return (False, [f"not valid JSON: {e}"])
    if not isinstance(result, dict):
        return (False, ["top-level JSON is not an object"])
    return check_share_safe(result)
