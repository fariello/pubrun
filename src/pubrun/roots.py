"""Lock-free, NFS-safe user-level registry of pubrun run root directories.

Each registered run root is stored as an individual JSON marker file under
``<state_dir>/roots/<sha256[:16]>.json``. Steady-state startup checks require
a single ``stat()`` call and zero writes; first-time writes use a unique temp
file plus atomic ``os.replace()`` with zero file locking.

This module intentionally uses only the Python standard library and never
imports heavy ``pubrun`` capture, report, or status modules so startup import
latency remains minimal.
"""
from datetime import datetime, timezone
import hashlib
import json
import logging
import math
import os
from pathlib import Path
import re
import socket
import stat
import sys
import tempfile
import time
from typing import Any, Dict, List, Optional, Tuple, Union
import uuid

logger = logging.getLogger("pubrun")

_BOOL_TRUE = frozenset({"1", "true", "yes", "on"})
_BOOL_FALSE = frozenset({"0", "false", "no", "off"})
_RUN_DIR_TS_RE = re.compile(r"^pubrun-.+-(\d{8}T\d{6}Z)-\d+-[A-Za-z0-9]+$")


def _expand_path_str(raw: str) -> str:
    return os.path.expanduser(os.path.expandvars(raw))


def _canonical_path(path: Union[str, Path]) -> str:
    raw = os.fspath(path)
    try:
        return os.path.realpath(raw)
    except OSError:
        return os.path.normpath(os.path.abspath(raw))


def _path_key(canonical: str) -> str:
    if sys.platform == "win32":
        return os.path.normcase(canonical)
    return canonical


def _is_utf8_encodable(text: str) -> bool:
    try:
        text.encode("utf-8")
        return True
    except UnicodeEncodeError:
        return False


def _marker_filename(canonical: str) -> str:
    digest = hashlib.sha256(_path_key(canonical).encode("utf-8")).hexdigest()[:16]
    return f"{digest}.json"


def _default_state_dir() -> Path:
    if sys.platform == "win32":
        local_appdata = os.environ.get("LOCALAPPDATA", "").strip()
        if local_appdata:
            return Path(local_appdata) / "pubrun"
        return Path(os.path.expanduser("~/.local/state")) / "pubrun"
    xdg_state = os.environ.get("XDG_STATE_HOME", "").strip()
    if xdg_state:
        return Path(xdg_state) / "pubrun"
    return Path(os.path.expanduser("~/.local/state")) / "pubrun"


def get_registry_dir(config: Optional[Dict[str, Any]] = None) -> Path:
    """Return the ``<state_dir>/roots`` marker directory.

    Precedence (highest to lowest; empty or whitespace-only values count as unset):
    1. ``PUBRUN_STATE_DIR`` environment variable (``~`` and ``$VAR`` expanded)
    2. ``[registry].state_dir`` from *config* (``~`` and ``$VAR`` expanded)
    3. Platform default (``%LOCALAPPDATA%\\pubrun`` on Windows,
       ``$XDG_STATE_HOME/pubrun`` or ``~/.local/state/pubrun`` on POSIX)
    """
    env_state = os.environ.get("PUBRUN_STATE_DIR", "").strip()
    if env_state:
        return Path(_expand_path_str(env_state)) / "roots"

    if isinstance(config, dict):
        reg_cfg = config.get("registry")
        if isinstance(reg_cfg, dict):
            cfg_state = reg_cfg.get("state_dir")
            if isinstance(cfg_state, str) and cfg_state.strip():
                return Path(_expand_path_str(cfg_state.strip())) / "roots"

    return _default_state_dir() / "roots"


def _is_descendant_or_equal(canonical_path: str, canonical_base: str) -> bool:
    p = _path_key(canonical_path)
    b = _path_key(canonical_base)
    try:
        return os.path.commonpath([p, b]) == b
    except (ValueError, OSError):
        return False


def is_ephemeral_root(path: Union[str, Path]) -> bool:
    """Return True when *path* is an ephemeral/temporary or pytest directory."""
    if os.environ.get("PYTEST_CURRENT_TEST", "").strip():
        return True

    canonical = _canonical_path(path)
    try:
        parts = Path(canonical).parts
    except Exception:
        parts = ()
    for part in parts:
        if part.startswith("pytest-"):
            return True

    temp_bases: List[str] = []
    try:
        temp_bases.append(tempfile.gettempdir())
    except Exception:
        pass
    for env_key in ("TMPDIR", "TEMP", "TMP"):
        val = os.environ.get(env_key, "").strip()
        if val:
            temp_bases.append(val)
    if sys.platform != "win32":
        temp_bases.extend(["/tmp", "/var/tmp"])

    seen_bases: set = set()
    for base in temp_bases:
        canon_base = _canonical_path(base)
        key = _path_key(canon_base)
        if key in seen_bases:
            continue
        seen_bases.add(key)
        if _is_descendant_or_equal(canonical, canon_base):
            return True

    return False


def _is_auto_registration_enabled(config: Optional[Dict[str, Any]]) -> bool:
    if isinstance(config, dict):
        reg_cfg = config.get("registry")
        if isinstance(reg_cfg, dict) and "enabled" in reg_cfg:
            val = reg_cfg.get("enabled")
            if isinstance(val, bool):
                return val
            if isinstance(val, str):
                norm = val.strip().lower()
                if norm in _BOOL_FALSE:
                    return False
                if norm in _BOOL_TRUE:
                    return True
            elif isinstance(val, int) and val in (0, 1):
                return bool(val)

    raw_env = os.environ.get("PUBRUN_REGISTER_ROOT")
    if raw_env is not None:
        norm = raw_env.strip().lower()
        if norm in _BOOL_FALSE:
            return False
        if norm in _BOOL_TRUE:
            return True
    return True


def _chmod_private_dir(path: Path) -> None:
    if sys.platform == "win32":
        return
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass


def _atomic_write_marker(reg_dir: Path, marker_path: Path, payload: Dict[str, Any]) -> None:
    parent_existed = reg_dir.parent.exists()
    reg_existed = reg_dir.exists()
    reg_dir.mkdir(parents=True, exist_ok=True)
    if not parent_existed:
        _chmod_private_dir(reg_dir.parent)
    if not reg_existed:
        _chmod_private_dir(reg_dir)

    text = json.dumps(payload, indent=2, allow_nan=False) + "\n"
    tmp_path = reg_dir / f".{marker_path.stem}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp"
    try:
        with open(tmp_path, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
        attempts = 5 if sys.platform == "win32" else 1
        for attempt in range(attempts):
            try:
                os.replace(tmp_path, marker_path)
                break
            except PermissionError:
                if sys.platform != "win32" or attempt + 1 >= attempts:
                    raise
                time.sleep(0.01 * (attempt + 1))
    except BaseException:
        try:
            if tmp_path.exists() or tmp_path.is_symlink():
                os.unlink(tmp_path)
        except OSError:
            pass
        raise


def register_root(
    root_path: Union[str, Path],
    *,
    source: str = "auto",
    config: Optional[Dict[str, Any]] = None,
) -> bool:
    """Register *root_path* in the user-level run-root registry.

    Returns ``True`` when a marker file was written, or ``False`` when skipped
    (already registered in ``auto`` mode, disabled, ephemeral, or failed in
    fail-open ``auto`` mode). When ``source == "manual"``, errors propagate.
    """
    is_auto = source == "auto"

    def _do_register() -> bool:
        raw = os.fspath(root_path)
        candidate_raw = _expand_path_str(raw) if source == "manual" else raw
        if not candidate_raw.strip():
            raise ValueError("Run root path is empty")
        canonical = _canonical_path(candidate_raw)
        if not _is_utf8_encodable(canonical):
            raise ValueError(
                f"Run root path cannot be encoded as UTF-8: {canonical!r}"
            )
        if is_auto:
            if not _is_auto_registration_enabled(config):
                return False
            if is_ephemeral_root(canonical):
                return False

        reg_dir = get_registry_dir(config)
        marker_path = reg_dir / _marker_filename(canonical)

        if is_auto and marker_path.exists():
            return False

        try:
            hostname = socket.gethostname() or ""
        except Exception:
            hostname = ""

        payload: Dict[str, Any] = {
            "version": 1,
            "path": canonical,
            "registered_at_utc": float(time.time()),
            "source": source,
            "hostname": hostname,
        }
        _atomic_write_marker(reg_dir, marker_path, payload)
        return True

    if is_auto:
        try:
            return _do_register()
        except Exception as exc:
            logger.debug("pubrun: failed to auto-register run root %r: %s", root_path, exc)
            return False

    return _do_register()


def list_roots(config: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Return validated marker records stored directly under ``get_registry_dir()``.

    Safely ignores symlinks, subdirectories, non-``.json`` files, unreadable or
    corrupt JSON, unsupported schema versions, and missing/relative ``path`` values.
    """
    reg_dir = get_registry_dir(config)
    if not reg_dir.exists() or not reg_dir.is_dir():
        return []

    records: List[Dict[str, Any]] = []
    try:
        with os.scandir(reg_dir) as it:
            entries = list(it)
    except OSError:
        return []

    for entry in entries:
        try:
            if not entry.name.endswith(".json"):
                continue
            if entry.is_symlink():
                continue
            if not entry.is_file(follow_symlinks=False):
                continue
            with open(entry.path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
            continue

        if not isinstance(data, dict):
            continue
        version = data.get("version")
        if type(version) is not int or version != 1:
            continue
        raw_path = data.get("path")
        if not isinstance(raw_path, str) or not raw_path.strip() or not os.path.isabs(raw_path):
            continue

        raw_ts = data.get("registered_at_utc")
        reg_ts: Optional[float] = None
        if isinstance(raw_ts, (int, float)) and not isinstance(raw_ts, bool):
            fval = float(raw_ts)
            if math.isfinite(fval):
                reg_ts = fval

        raw_source = data.get("source")
        src_val = raw_source if isinstance(raw_source, str) and raw_source else "auto"
        raw_host = data.get("hostname")
        host_val = raw_host if isinstance(raw_host, str) else ""

        records.append(
            {
                "version": 1,
                "path": raw_path,
                "registered_at_utc": reg_ts,
                "source": src_val,
                "hostname": host_val,
                "marker_file": entry.name,
            }
        )

    return records


def _parse_run_dir_timestamp(name: str) -> Optional[float]:
    m = _RUN_DIR_TS_RE.match(name)
    if not m:
        return None
    try:
        dt = datetime.strptime(m.group(1), "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
        return float(dt.timestamp())
    except (ValueError, OSError, OverflowError):
        return None


def inspect_root(record: Dict[str, Any]) -> Dict[str, Any]:
    """Enrich a marker *record* with ``state``, ``run_count``, and ``latest_run_utc``.

    States:
    - ``"ok"``: directory exists and has >= 1 non-symlink ``pubrun-*`` subdir
    - ``"empty"``: directory exists and has 0 non-symlink ``pubrun-*`` subdirs
    - ``"unreadable"``: directory exists (or stat failed with PermissionError/OSError)
      and cannot be scanned; never classified as ``"missing"``
    - ``"missing"``: path does not exist or is not a directory
    """
    target = Path(record["path"])
    state = "missing"
    run_count: Optional[int] = None
    latest_run_utc: Optional[float] = None

    try:
        st = os.stat(target)
    except (FileNotFoundError, NotADirectoryError):
        st = None
        state = "missing"
    except OSError:
        st = None
        state = "unreadable"

    if st is not None:
        if not stat.S_ISDIR(st.st_mode):
            state = "missing"
        else:
            try:
                count = 0
                latest: Optional[float] = None
                with os.scandir(target) as it:
                    for entry in it:
                        try:
                            if not entry.name.startswith("pubrun-"):
                                continue
                            if not entry.is_dir(follow_symlinks=False):
                                continue
                            count += 1
                            ts = _parse_run_dir_timestamp(entry.name)
                            if ts is None:
                                try:
                                    ts = float(entry.stat(follow_symlinks=False).st_mtime)
                                except OSError:
                                    ts = None
                            if ts is not None and (latest is None or ts > latest):
                                latest = ts
                        except OSError:
                            continue
                run_count = count
                latest_run_utc = latest
                state = "ok" if count > 0 else "empty"
            except OSError:
                state = "unreadable"
                run_count = None
                latest_run_utc = None

    return {
        "path": record["path"],
        "state": state,
        "run_count": run_count,
        "latest_run_utc": latest_run_utc,
        "source": record.get("source", "auto"),
        "registered_at_utc": record.get("registered_at_utc"),
        "hostname": record.get("hostname", ""),
        "marker_file": record["marker_file"],
    }


_STATE_TIER = {
    "ok": 0,
    "empty": 1,
    "unreadable": 2,
    "missing": 3,
}


def inspect_roots(config: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Return inspected root entries sorted by state tier, latest activity desc, and path asc."""
    entries = [inspect_root(rec) for rec in list_roots(config=config)]

    def _sort_key(item: Dict[str, Any]) -> Tuple[int, float, str]:
        tier = _STATE_TIER.get(item["state"], 99)
        latest = item.get("latest_run_utc")
        recency = -float(latest) if (tier == 0 and isinstance(latest, (int, float))) else 0.0
        return (tier, recency, str(item.get("path", "")))

    entries.sort(key=_sort_key)
    return entries


def _safe_unlink_marker(marker_path: Path, reg_dir: Path) -> bool:
    """Unlink *marker_path* only if it is a regular non-symlink .json directly in *reg_dir*."""
    if marker_path.suffix != ".json":
        return False
    try:
        st = os.lstat(marker_path)
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode):
        return False

    try:
        parent_canon = _path_key(_canonical_path(marker_path.parent))
        reg_canon = _path_key(_canonical_path(reg_dir))
    except OSError:
        return False
    if parent_canon != reg_canon:
        return False

    try:
        os.unlink(marker_path)
        return True
    except OSError:
        return False


def remove_root(
    root_path: Union[str, Path],
    *,
    config: Optional[Dict[str, Any]] = None,
) -> bool:
    """Remove the registry marker matching *root_path* without touching run directories."""
    reg_dir = get_registry_dir(config)
    if not reg_dir.exists() or not reg_dir.is_dir():
        return False

    expanded = _expand_path_str(os.fspath(root_path))
    canonical = _canonical_path(expanded)
    norm_abs = os.path.normpath(os.path.abspath(expanded))

    for candidate in (canonical, norm_abs):
        if not _is_utf8_encodable(candidate):
            continue
        marker_path = reg_dir / _marker_filename(candidate)
        if _safe_unlink_marker(marker_path, reg_dir):
            return True

    target_keys = {_path_key(canonical), _path_key(norm_abs)}
    for rec in list_roots(config=config):
        rec_norm = _path_key(os.path.normpath(rec["path"]))
        if rec_norm in target_keys:
            marker_path = reg_dir / rec["marker_file"]
            if _safe_unlink_marker(marker_path, reg_dir):
                return True

    return False


def prune_missing_roots(
    *,
    dry_run: bool = False,
    config: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Find (and unless *dry_run*, unlink) markers whose target directory is confirmed missing.

    Never prunes ``ok``, ``empty``, or ``unreadable`` roots, never follows symlinks,
    and never touches user run directories.
    """
    reg_dir = get_registry_dir(config)
    inspected = inspect_roots(config=config)
    missing = [e for e in inspected if e["state"] == "missing"]
    missing.sort(key=lambda e: str(e.get("path", "")))
    if dry_run:
        return missing

    removed: List[Dict[str, Any]] = []
    for entry in missing:
        marker_path = reg_dir / entry["marker_file"]
        if _safe_unlink_marker(marker_path, reg_dir):
            removed.append(entry)
    return removed
