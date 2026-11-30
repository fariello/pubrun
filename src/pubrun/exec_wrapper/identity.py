"""Executable resolution, identity inspection, container parsing, and invocation building.

All routines in this module use only the Python standard library (Python 3.8+)
and existing ``pubrun.capture`` helpers. Arbitrary user binaries are never
executed during inspection; read-only ``--version`` probes are restricted to an
explicit static allowlist of known runtimes.
"""
import contextlib
import hashlib
import logging
import ntpath
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, FrozenSet, List, Optional, Sequence, Tuple

from pubrun.capture.redaction import (
    _redact_diagnostic_message,
    _truncate_detail,
    format_safe_error_detail,
    redact_argv,
)

logger = logging.getLogger("pubrun")

DEFAULT_MAX_EXECUTABLE_HASH_BYTES: int = 67_108_864  # 64 MiB
_DEFAULT_MAX_INPUT_MD5_BYTES: int = 100 * 1024 * 1024  # 100 MiB
_HASH_CHUNK_BYTES: int = 65_536  # 64 KiB
_HEADER_READ_BYTES: int = 256
_MAX_STRING_LEN: int = 200
_VERSION_PROBE_TIMEOUT_SECONDS: float = 2.0

_MACH_O_MAGICS: Tuple[bytes, ...] = (
    b"\xfe\xed\xfa\xce",  # 32-bit big-endian
    b"\xfe\xed\xfa\xcf",  # 64-bit big-endian
    b"\xce\xfa\xed\xfe",  # 32-bit little-endian
    b"\xcf\xfa\xed\xfe",  # 64-bit little-endian
    b"\xca\xfe\xba\xbe",  # Universal / fat binary
)

_CONTAINER_RUNTIMES: FrozenSet[str] = frozenset(
    {"docker", "podman", "apptainer", "singularity"}
)

_CONTAINER_SUBCOMMANDS: FrozenSet[str] = frozenset(
    {"run", "exec", "shell", "instance"}
)

# Container global flags that consume the next argument when not given as --flag=val.
_CONTAINER_GLOBAL_VALUE_FLAGS: FrozenSet[str] = frozenset(
    {
        "-H",
        "--host",
        "--context",
        "--config",
        "-c",
        "-l",
        "--log-level",
        "--root",
        "--runroot",
        "--storage-driver",
        "--storage-opt",
        "--tmpdir",
        "--url",
        "--connection",
        "--identity",
    }
)

# Container subcommand flags that consume the next argument when not given as --flag=val.
_CONTAINER_SUBCMD_VALUE_FLAGS: FrozenSet[str] = frozenset(
    {
        "-e",
        "--env",
        "--env-file",
        "-v",
        "--volume",
        "-w",
        "--workdir",
        "--pwd",
        "--mount",
        "--bind",
        "-B",
        "--name",
        "--user",
        "-u",
        "-p",
        "--publish",
        "--network",
        "--net",
        "--platform",
        "--gpus",
        "--entrypoint",
        "-h",
        "--hostname",
        "--cpus",
        "-m",
        "--memory",
        "--memory-swap",
        "--shm-size",
        "--device",
        "-l",
        "--label",
        "--label-file",
        "--cap-add",
        "--cap-drop",
        "--security-opt",
        "--ulimit",
        "--tmpfs",
        "--ipc",
        "--pid",
        "--uts",
        "--cgroupns",
        "--runtime",
        "--pull",
        "--restart",
        "--log-driver",
        "--log-opt",
        "--add-host",
        "--dns",
        "--dns-search",
        "--overlay",
        "-H",
        "--home",
        "-S",
        "--scratch",
        "-W",
        "--app",
        "--cidfile",
        "--expose",
        "--group-add",
        "--mac-address",
        "--stop-signal",
        "--stop-timeout",
        "--ulimit",
        "--volumes-from",
    }
)

# Static allowlist of known read-only runtimes safe to probe with --version.
VERSION_PROBE_ALLOWLIST: FrozenSet[str] = frozenset(
    {
        "rscript",
        "r",
        "duckdb",
        "julia",
        "node",
        "rustc",
        "cargo",
        "gcc",
        "g++",
        "clang",
        "clang++",
        "gfortran",
        "docker",
        "podman",
        "apptainer",
        "singularity",
        "bash",
        "zsh",
        "sh",
        "perl",
        "ruby",
        "java",
        "go",
        "python",
        "python3",
        "awk",
        "gawk",
        "make",
        "cmake",
        "snakemake",
        "nextflow",
    }
)

# Versioned Python 3 executables (for example python3.11, python3.14) are also
# known read-only runtimes safe to probe with --version.
_VERSIONED_PYTHON_RE = re.compile(r"^python3\.\d+$")


def _is_version_probe_allowlisted(norm_basename: str) -> bool:
    """Return True if ``norm_basename`` matches the static read-only version-probe allowlist."""
    if norm_basename in VERSION_PROBE_ALLOWLIST:
        return True
    return bool(_VERSIONED_PYTHON_RE.match(norm_basename))


def _disable_spy_if_loaded() -> Any:
    """Return ``disable_spy()`` if ``pubrun.capture.subprocesses`` is loaded, else a no-op context."""
    spy_mod = sys.modules.get("pubrun.capture.subprocesses")
    disable = getattr(spy_mod, "disable_spy", None)
    if callable(disable):
        return disable()
    return contextlib.nullcontext()


def _normalize_basename(basename: str) -> str:
    """Lowercase ``basename`` and strip a trailing ``.exe`` suffix if present."""
    norm = basename.lower()
    if norm.endswith(".exe"):
        return norm[:-4]
    return norm


def _strip_control_chars(text: str) -> str:
    """Replace ASCII control characters with spaces and collapse runs of whitespace."""
    cleaned = "".join(" " if (ord(ch) < 32 or ord(ch) == 127) else ch for ch in text)
    return " ".join(cleaned.split())


def _sanitize_bounded_string(
    raw: Optional[str],
    config: Optional[Dict[str, Any]] = None,
    max_len: int = _MAX_STRING_LEN,
) -> Optional[str]:
    """Strip control characters, apply secret redaction, and bound length to ``max_len``."""
    if not isinstance(raw, str):
        return None
    cleaned = _strip_control_chars(raw)
    if not cleaned:
        return None
    try:
        redacted = _redact_diagnostic_message(cleaned, config)
    except Exception:
        try:
            redacted = _redact_diagnostic_message(cleaned, None)
        except Exception:
            return "[REDACTED]"
    redacted = _strip_control_chars(redacted)
    if not redacted:
        return None
    return _truncate_detail(redacted, max_len)


def _exec_config(config: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Return the ``[capture.exec]`` configuration table, tolerating missing or malformed entries."""
    if not isinstance(config, dict):
        return {}
    cap = config.get("capture")
    if not isinstance(cap, dict):
        return {}
    exec_cfg = cap.get("exec")
    return exec_cfg if isinstance(exec_cfg, dict) else {}


def _parse_non_negative_int(raw: Any, default: int) -> int:
    """Parse a non-negative integer config cap (0 = uncapped), falling back to ``default``."""
    if raw is None or isinstance(raw, bool):
        return default
    if isinstance(raw, int) and raw >= 0:
        return raw
    return default


def _is_path_qualified(token: str) -> bool:
    """Return True if ``token`` contains a path separator or (on Windows) a drive prefix."""
    if os.sep in token or "/" in token or "\\" in token:
        return True
    if os.altsep is not None and os.altsep in token:
        return True
    if sys.platform == "win32" and ntpath.splitdrive(token)[0]:
        return True
    return False


def resolve_executable(cmd0: str) -> Tuple[Optional[str], Optional[int], Optional[str]]:
    """Resolve ``cmd0`` to an absolute runnable executable path.

    Returns:
        A 3-tuple ``(resolved_path, error_exit_code, error_message)``.
        On success, returns ``(abspath, None, None)``.
        When the command is empty or missing, returns ``(None, 127, message)``.
        When the target is a directory or lacks execute permission on POSIX,
        returns ``(None, 126, message)``.
    """
    if not isinstance(cmd0, str) or not cmd0.strip():
        return (None, 127, "executable command is empty")

    if _is_path_qualified(cmd0):
        if os.path.exists(cmd0):
            if os.path.isdir(cmd0):
                return (None, 126, f"executable path is a directory: {cmd0}")
            if os.name != "nt" and not os.access(cmd0, os.X_OK):
                return (None, 126, f"permission denied (not executable): {cmd0}")
            return (os.path.abspath(cmd0), None, None)
        if sys.platform == "win32":
            pathext_raw = os.environ.get("PATHEXT") or ".COM;.EXE;.BAT;.CMD"
            for ext in pathext_raw.split(";"):
                if not ext:
                    continue
                candidate = cmd0 + ext
                if os.path.exists(candidate) and not os.path.isdir(candidate):
                    if os.name != "nt" and not os.access(candidate, os.X_OK):
                        return (
                            None,
                            126,
                            f"permission denied (not executable): {candidate}",
                        )
                    return (os.path.abspath(candidate), None, None)
        return (None, 127, f"executable not found: {cmd0}")

    found = shutil.which(cmd0)
    if found is not None:
        if os.path.isdir(found):
            return (None, 126, f"executable path is a directory: {found}")
        if os.name != "nt" and not os.access(found, os.X_OK):
            return (None, 126, f"permission denied (not executable): {found}")
        return (os.path.abspath(found), None, None)

    # Search PATH entries for a matching non-executable file or directory so
    # callers receive POSIX-conventional exit 126 rather than 127.
    path_env = os.environ.get("PATH")
    if path_env is None:
        path_env = os.defpath
    for entry in path_env.split(os.pathsep):
        if not entry:
            continue
        candidate = os.path.join(entry, cmd0)
        if os.path.exists(candidate):
            if os.path.isdir(candidate):
                return (None, 126, f"executable path is a directory: {candidate}")
            if os.name != "nt" and not os.access(candidate, os.X_OK):
                return (None, 126, f"permission denied (not executable): {candidate}")

    return (None, 127, f"executable not found in PATH: {cmd0}")


def _detect_format_and_shebang(
    file_path: str,
    config: Optional[Dict[str, Any]],
) -> Tuple[str, Optional[str]]:
    """Inspect the first 256 bytes of ``file_path`` to classify executable format and shebang."""
    try:
        with open(file_path, "rb") as fh:
            header = fh.read(_HEADER_READ_BYTES)
    except OSError:
        return ("unknown", None)

    if header.startswith(b"\x7fELF"):
        return ("elf", None)
    if len(header) >= 4 and header[:4] in _MACH_O_MAGICS:
        return ("mach-o", None)
    if header.startswith(b"MZ"):
        return ("pe", None)
    if header.startswith(b"#!"):
        first_line_bytes = header.split(b"\n", 1)[0].split(b"\r", 1)[0]
        raw_shebang = first_line_bytes.decode("utf-8", errors="replace").strip()
        shebang = _sanitize_bounded_string(raw_shebang, config, max_len=_MAX_STRING_LEN)
        return ("script", shebang)
    return ("unknown", None)


def _hash_file_bounded(
    file_path: str,
    *,
    is_regular: bool,
    size_bytes: Optional[int],
    max_hash_bytes: int,
    config: Optional[Dict[str, Any]],
) -> Tuple[Optional[str], Optional[str]]:
    """Compute a streaming SHA-256 digest bounded by ``max_hash_bytes`` (0 = uncapped)."""
    if not is_regular:
        return (None, "not a regular file")
    if size_bytes is not None and max_hash_bytes > 0 and size_bytes > max_hash_bytes:
        return (None, f"file exceeds {max_hash_bytes} bytes")

    hasher = hashlib.sha256()
    bytes_read = 0
    try:
        with open(file_path, "rb") as fh:
            while True:
                chunk = fh.read(_HASH_CHUNK_BYTES)
                if not chunk:
                    break
                bytes_read += len(chunk)
                if max_hash_bytes > 0 and bytes_read > max_hash_bytes:
                    return (None, f"file exceeds {max_hash_bytes} bytes")
                hasher.update(chunk)
        return (hasher.hexdigest(), None)
    except OSError as exc:
        return (None, format_safe_error_detail(exc, config))


def _parse_container_invocation(
    runtime: str,
    redacted_argv: Sequence[str],
    *,
    max_hash_bytes: int,
    config: Optional[Dict[str, Any]],
) -> Dict[str, Any]:
    """Parse container subcommand, image reference, and local image file metadata."""
    args = list(redacted_argv[1:])
    subcommand: Optional[str] = None
    idx = 0
    n = len(args)

    # Locate subcommand, skipping global options before it.
    while idx < n:
        tok = args[idx]
        if tok == "--":
            idx += 1
            break
        if tok.startswith("-"):
            if "=" not in tok and tok in _CONTAINER_GLOBAL_VALUE_FLAGS:
                idx += 2
            else:
                idx += 1
            continue
        if tok in _CONTAINER_SUBCOMMANDS:
            subcommand = tok
            idx += 1
        break

    raw_image: Optional[str] = None
    if subcommand is not None:
        # Handle `apptainer/singularity instance start [OPTIONS] <image> <name>`.
        if subcommand == "instance" and idx < n and not args[idx].startswith("-"):
            if args[idx] in ("start", "run", "exec"):
                idx += 1

        while idx < n:
            tok = args[idx]
            if tok == "--":
                if idx + 1 < n:
                    raw_image = args[idx + 1]
                break
            if tok.startswith("-"):
                if "=" not in tok and tok in _CONTAINER_SUBCMD_VALUE_FLAGS:
                    idx += 2
                else:
                    idx += 1
                continue
            raw_image = tok
            break

    image = _sanitize_bounded_string(raw_image, config, max_len=_MAX_STRING_LEN)

    image_path: Optional[str] = None
    image_size_bytes: Optional[int] = None
    image_mtime: Optional[float] = None
    image_sha256: Optional[str] = None
    image_sha256_skipped: Optional[str] = None

    # Only stat a local file when the raw token was not redacted/modified.
    if (
        raw_image is not None
        and image is not None
        and "[REDACTED]" not in raw_image
        and raw_image == image
    ):
        try:
            st = os.stat(raw_image)
            if stat.S_ISREG(st.st_mode):
                image_path = os.path.abspath(raw_image)
                image_size_bytes = int(st.st_size)
                image_mtime = float(st.st_mtime)
                image_sha256, image_sha256_skipped = _hash_file_bounded(
                    image_path,
                    is_regular=True,
                    size_bytes=image_size_bytes,
                    max_hash_bytes=max_hash_bytes,
                    config=config,
                )
        except OSError:
            pass

    return {
        "runtime": runtime,
        "subcommand": subcommand,
        "image": image,
        "image_path": image_path,
        "image_size_bytes": image_size_bytes,
        "image_mtime": image_mtime,
        "image_sha256": image_sha256,
        "image_sha256_skipped": image_sha256_skipped,
    }


def _probe_runtime_version(
    resolved_path: str,
    norm_basename: str,
    config: Optional[Dict[str, Any]],
) -> Optional[str]:
    """Run ``[resolved_path, "--version"]`` strictly for allowlisted read-only runtimes."""
    if not _is_version_probe_allowlisted(norm_basename):
        return None

    env = dict(os.environ)
    env["LC_ALL"] = "C"

    try:
        with _disable_spy_if_loaded():
            proc = subprocess.run(
                [resolved_path, "--version"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=_VERSION_PROBE_TIMEOUT_SECONDS,
                env=env,
            )
    except (OSError, subprocess.TimeoutExpired):
        return None

    if proc.returncode != 0:
        return None

    for raw_stream in (proc.stdout, proc.stderr):
        if not raw_stream:
            continue
        text = raw_stream.decode("utf-8", errors="replace")
        for line in text.splitlines():
            stripped = line.strip()
            if stripped:
                return _sanitize_bounded_string(stripped, config, max_len=_MAX_STRING_LEN)
    return None


def inspect_executable(
    command_args: Sequence[str],
    config: Optional[Dict[str, Any]] = None,
    *,
    probe_version: bool = True,
) -> Dict[str, Any]:
    """Inspect a wrapped executable and return a schema-valid ``executable_identity`` dict.

    Redacts ``command_args`` before inspecting arguments or extracting free-form
    strings. Computes a bounded streaming SHA-256 digest, detects binary/script
    format from magic bytes, parses container invocations, and probes
    ``--version`` only for allowlisted read-only runtimes.
    """
    raw_args = [str(a) for a in command_args]
    try:
        redacted_argv = redact_argv(raw_args, config)
    except Exception:
        redacted_argv = redact_argv(raw_args, None)

    invoked_raw = redacted_argv[0] if redacted_argv else None
    invoked = _sanitize_bounded_string(invoked_raw, config, max_len=1024) if invoked_raw else None

    if not raw_args:
        return {
            "invoked": None,
            "path": None,
            "real_path": None,
            "basename": None,
            "size_bytes": None,
            "mtime": None,
            "ctime": None,
            "sha256": None,
            "sha256_skipped": "empty command",
            "format": "unknown",
            "shebang": None,
            "version": None,
            "container": None,
            "capture_state": {"status": "failed", "detail": "empty command"},
        }

    resolved_path, err_code, err_msg = resolve_executable(raw_args[0])
    if resolved_path is None or err_code is not None:
        safe_err = _sanitize_bounded_string(
            err_msg or "executable not resolved", config, max_len=_MAX_STRING_LEN
        )
        fallback_base = os.path.basename(invoked) if invoked else None
        return {
            "invoked": invoked,
            "path": None,
            "real_path": None,
            "basename": fallback_base,
            "size_bytes": None,
            "mtime": None,
            "ctime": None,
            "sha256": None,
            "sha256_skipped": safe_err,
            "format": "unknown",
            "shebang": None,
            "version": None,
            "container": None,
            "capture_state": {
                "status": "partial",
                "detail": safe_err or "executable not resolved",
            },
        }

    real_path = os.path.realpath(resolved_path)
    # Keep the resolved path's basename rather than real_path's basename so
    # symlinks like sh -> dash or singularity -> apptainer retain their
    # invoked command name.
    basename = os.path.basename(resolved_path)

    exec_cfg = _exec_config(config)
    max_hash_bytes = _parse_non_negative_int(
        exec_cfg.get("max_executable_hash_bytes"), DEFAULT_MAX_EXECUTABLE_HASH_BYTES
    )
    cfg_probe_version = exec_cfg.get("probe_version", True)
    allow_version_probe = bool(probe_version) and (cfg_probe_version is not False)

    size_bytes: Optional[int] = None
    mtime: Optional[float] = None
    ctime: Optional[float] = None
    is_regular = False
    try:
        st = os.stat(resolved_path)
        size_bytes = int(st.st_size)
        mtime = float(st.st_mtime)
        ctime = float(st.st_ctime)
        is_regular = stat.S_ISREG(st.st_mode)
    except OSError:
        pass

    exe_format = "unknown"
    shebang: Optional[str] = None
    if is_regular:
        exe_format, shebang = _detect_format_and_shebang(resolved_path, config)

    sha256, sha256_skipped = _hash_file_bounded(
        resolved_path,
        is_regular=is_regular,
        size_bytes=size_bytes,
        max_hash_bytes=max_hash_bytes,
        config=config,
    )

    norm_base = _normalize_basename(basename)
    container: Optional[Dict[str, Any]] = None
    if norm_base in _CONTAINER_RUNTIMES:
        container = _parse_container_invocation(
            norm_base,
            redacted_argv,
            max_hash_bytes=max_hash_bytes,
            config=config,
        )

    version: Optional[str] = None
    if allow_version_probe:
        version = _probe_runtime_version(resolved_path, norm_base, config)

    return {
        "invoked": invoked,
        "path": resolved_path,
        "real_path": real_path,
        "basename": basename,
        "size_bytes": size_bytes,
        "mtime": mtime,
        "ctime": ctime,
        "sha256": sha256,
        "sha256_skipped": sha256_skipped,
        "format": exe_format,
        "shebang": shebang,
        "version": version,
        "container": container,
        "capture_state": {"status": "complete"},
    }


def _discover_exec_argv_inputs(
    raw_args: Sequence[str],
    redacted_argv: Sequence[str],
    config: Optional[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Discover existing filesystem paths from non-redacted tokens of ``redacted_argv[1:]``."""
    inputs_data: List[Dict[str, Any]] = []
    cap_cfg = config.get("capture", {}) if isinstance(config, dict) else {}
    input_cfg = cap_cfg.get("inputs", {}) if isinstance(cap_cfg, dict) else {}
    if not isinstance(input_cfg, dict) or not input_cfg.get("enabled", True):
        return inputs_data

    compute_md5 = bool(input_cfg.get("compute_md5", False))
    max_md5_bytes = _parse_non_negative_int(
        input_cfg.get("max_md5_bytes"), _DEFAULT_MAX_INPUT_MD5_BYTES
    )
    raw_ignore = input_cfg.get("ignore_extensions", [])
    ignore_ext = (
        [str(x).lower() for x in raw_ignore] if isinstance(raw_ignore, list) else []
    )

    for idx in range(1, len(redacted_argv)):
        try:
            red_tok = str(redacted_argv[idx])
            raw_tok = str(raw_args[idx]) if idx < len(raw_args) else red_tok

            # Never probe or leak any token modified by redaction or containing [REDACTED].
            if red_tok != raw_tok or "[REDACTED]" in red_tok:
                continue

            candidate = red_tok
            if red_tok.startswith("-"):
                if "=" not in red_tok:
                    continue
                _, candidate = red_tok.split("=", 1)
                if not candidate or "[REDACTED]" in candidate:
                    continue

            po = Path(candidate)
            if po.suffix and po.suffix.lstrip(".").lower() in ignore_ext:
                continue

            try:
                st = os.stat(candidate)
            except OSError:
                continue

            is_dir = stat.S_ISDIR(st.st_mode)
            is_reg = stat.S_ISREG(st.st_mode)
            arg_data: Dict[str, Any] = {
                "arg_index": idx,
                "path": candidate,
                "real_path": os.path.realpath(candidate),
                "is_dir": is_dir,
                "size": int(st.st_size),
                "mtime": float(st.st_mtime),
                "ctime": float(st.st_ctime),
            }

            if compute_md5 and is_reg:
                if max_md5_bytes > 0 and st.st_size > max_md5_bytes:
                    arg_data["md5_skipped"] = f"file exceeds {max_md5_bytes} bytes"
                else:
                    try:
                        md5 = hashlib.md5()
                        with open(po, "rb") as fh:
                            for chunk in iter(lambda: fh.read(4096), b""):
                                md5.update(chunk)
                        arg_data["md5"] = md5.hexdigest()
                    except OSError:
                        pass

            inputs_data.append(arg_data)
        except Exception:
            pass

    return inputs_data


def build_exec_invocation(
    command_args: Sequence[str],
    executable_info: Dict[str, Any],
    config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Build a schema-valid ``invocation`` manifest section for ``pubrun exec``.

    Produces ``entrypoint_type: "exec"``, redacted ``argv`` and ``command_line``,
    a non-Python ``rerun_command``, working directory paths, empty ``script``,
    attached ``executable`` identity, and heuristic ``inputs`` discovered only
    from unredacted argument tokens.
    """
    raw_args = [str(a) for a in command_args]
    try:
        redacted_argv = redact_argv(raw_args, config)
    except Exception:
        redacted_argv = redact_argv(raw_args, None)

    try:
        cwd = Path.cwd()
        wd_data: Dict[str, Any] = {
            "path": str(cwd),
            "real_path": str(cwd.resolve()),
        }
        cwd_str: Optional[str] = str(cwd)
    except OSError:
        wd_data = {}
        cwd_str = None

    if sys.platform == "win32":
        command_line = subprocess.list2cmdline(redacted_argv)
        if redacted_argv and cwd_str is not None:
            quoted_cwd = subprocess.list2cmdline([cwd_str])
            rerun_command: Optional[str] = f"cd {quoted_cwd}\n{command_line}"
        elif redacted_argv:
            rerun_command = command_line
        else:
            rerun_command = None
    else:
        command_line = shlex.join(redacted_argv)
        if redacted_argv and cwd_str is not None:
            quoted_cwd = shlex.quote(cwd_str)
            rerun_command = f"cd {quoted_cwd} && {command_line}"
        elif redacted_argv:
            rerun_command = command_line
        else:
            rerun_command = None

    inputs_data = _discover_exec_argv_inputs(raw_args, redacted_argv, config)

    return {
        "argv": redacted_argv,
        "command_line": command_line,
        "rerun_command": rerun_command,
        "entrypoint_type": "exec",
        "working_directory": wd_data,
        "script": {},
        "executable": executable_info,
        "inputs": inputs_data,
        "capture_state": {"status": "complete"},
    }
