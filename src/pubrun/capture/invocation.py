import hashlib
import os
import shlex
import stat
import sys
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from pubrun.config import _section

_DEFAULT_MAX_INPUT_MD5_BYTES = 100 * 1024 * 1024  # 100 MiB
_INLINE_CODE_MAX_CHARS = 200
_PYTHON_OPTS_WITH_ARG = frozenset({"-W", "-X", "-m", "--check-hash-based-pycs"})
_PYTHON_NOARG_SHORT_FLAGS = frozenset("bBdEiIOqsSuv")

_JUPYTER_CONN_FLAGS = ("-f", "--f", "--ConnectionFile", "--IPKernelApp.connection_file")
_JUPYTER_CONN_PREFIXES = tuple(flag + "=" for flag in _JUPYTER_CONN_FLAGS)


_WIN_CTYPES_LOCK = threading.Lock()
_WIN_ARGV_DLLS: Optional[Tuple[Any, Any]] = None


def _get_win_argv_dlls() -> Tuple[Any, Any]:
    """Return private kernel32/shell32 WinDLL handles with explicit argtypes/restype."""
    global _WIN_ARGV_DLLS
    import ctypes
    from ctypes import wintypes

    windll_obj = getattr(ctypes, "windll", None)
    windll_k32 = getattr(windll_obj, "kernel32", None)
    windll_s32 = getattr(windll_obj, "shell32", None)
    win_dll_cls = getattr(ctypes, "WinDLL", None)
    if (
        win_dll_cls is not None
        and isinstance(windll_k32, win_dll_cls)
        and isinstance(windll_s32, win_dll_cls)
    ):
        cached = _WIN_ARGV_DLLS
        if cached is not None:
            return cached
        with _WIN_CTYPES_LOCK:
            if _WIN_ARGV_DLLS is None:
                k32 = win_dll_cls("kernel32", use_last_error=True)
                k32.GetCommandLineW.argtypes = []
                k32.GetCommandLineW.restype = wintypes.LPCWSTR
                k32.LocalFree.argtypes = [ctypes.c_void_p]
                k32.LocalFree.restype = ctypes.c_void_p
                s32 = win_dll_cls("shell32", use_last_error=True)
                s32.CommandLineToArgvW.argtypes = [
                    wintypes.LPCWSTR,
                    ctypes.POINTER(ctypes.c_int),
                ]
                s32.CommandLineToArgvW.restype = ctypes.POINTER(wintypes.LPWSTR)
                _WIN_ARGV_DLLS = (k32, s32)
            return _WIN_ARGV_DLLS
    return ctypes.windll.kernel32, ctypes.windll.shell32  # type: ignore[attr-defined]


def _get_orig_argv() -> List[str]:
    """Return the original interpreter argv (sys.orig_argv on 3.10+, OS fallbacks on 3.8-3.9)."""
    orig = getattr(sys, "orig_argv", None)
    if isinstance(orig, list) and orig:
        return [str(tok) for tok in orig]
    if sys.platform == "linux":
        try:
            raw = Path("/proc/self/cmdline").read_bytes()
            if raw:
                parts = raw.decode("utf-8", errors="replace").split("\x00")
                if parts and parts[-1] == "":
                    parts.pop()
                return parts
        except OSError:
            pass
    elif sys.platform == "win32":
        try:
            import ctypes

            k32, s32 = _get_win_argv_dlls()
            cmdline = k32.GetCommandLineW()
            if cmdline:
                argc = ctypes.c_int(0)
                argv_ptr = s32.CommandLineToArgvW(cmdline, ctypes.byref(argc))
                if argv_ptr:
                    try:
                        return [
                            argv_ptr[i]
                            for i in range(argc.value)
                            if argv_ptr[i] is not None
                        ]
                    finally:
                        k32.LocalFree(argv_ptr)
        except Exception:
            pass
    elif sys.platform == "darwin":
        try:
            import ctypes

            lib = ctypes.CDLL(None)
            lib._NSGetArgc.restype = ctypes.POINTER(ctypes.c_int)
            lib._NSGetArgv.restype = ctypes.POINTER(ctypes.POINTER(ctypes.c_char_p))
            argc_val = lib._NSGetArgc().contents.value
            argv_ptr = lib._NSGetArgv().contents
            if argc_val > 0 and argv_ptr:
                return [
                    os.fsdecode(argv_ptr[i])
                    for i in range(argc_val)
                    if argv_ptr[i] is not None
                ]
        except Exception:
            pass
    return []


def _extract_inline_code(config: Optional[Dict[str, Any]] = None) -> Optional[str]:
    """Extract a bounded, whitespace-collapsed, redacted preview of ``python -c <code>``."""
    orig = _get_orig_argv()
    if len(orig) < 2:
        return None
    raw_code: Optional[str] = None
    i = 1
    while i < len(orig):
        tok = orig[i]
        if tok == "-c":
            if i + 1 < len(orig):
                raw_code = orig[i + 1]
            break
        if tok.startswith("-c") and len(tok) > 2:
            raw_code = tok[2:]
            break
        if tok in _PYTHON_OPTS_WITH_ARG:
            i += 2
            continue
        if tok.startswith("--"):
            i += 1
            continue
        if tok.startswith("-") and len(tok) > 1:
            # Handle combined short flags ending in -c (e.g. -uc "code" or -uc"code")
            c_idx = tok.find("c", 1)
            if c_idx != -1 and all(ch in _PYTHON_NOARG_SHORT_FLAGS for ch in tok[1:c_idx]):
                if c_idx + 1 < len(tok):
                    raw_code = tok[c_idx + 1:]
                elif i + 1 < len(orig):
                    raw_code = orig[i + 1]
                break
            i += 1
            continue
        break

    if not raw_code:
        return None

    snippet = " ".join(raw_code.split())
    if not snippet:
        return None

    # Fail closed on secret detection when argv redaction is enabled (default).
    red_cfg = config.get("redaction", {}) if isinstance(config, dict) else {}
    argv_redact_enabled = red_cfg.get("argv_enabled", True) if isinstance(red_cfg, dict) else True
    if argv_redact_enabled:
        try:
            from pubrun.capture.redaction import (
                _redact_value_string_heuristics,
                is_secret_key,
            )
            if is_secret_key(snippet, config):
                return "[REDACTED]"
            snippet = _redact_value_string_heuristics(snippet, config)
        except Exception:
            return "[REDACTED]"

    if len(snippet) > _INLINE_CODE_MAX_CHARS:
        return snippet[: _INLINE_CODE_MAX_CHARS - 3] + "..."
    return snippet


def _module_name_from_orig_argv() -> Optional[str]:
    """Recover the module name from ``python -m <mod>`` via original interpreter argv."""
    orig = _get_orig_argv()
    if len(orig) < 2:
        return None
    i = 1
    while i < len(orig):
        tok = orig[i]
        if tok == "-m":
            if i + 1 < len(orig) and orig[i + 1]:
                return orig[i + 1]
            return None
        if tok.startswith("-m") and len(tok) > 2:
            return tok[2:] or None
        if tok == "-c" or (tok.startswith("-c") and len(tok) > 2):
            return None
        if tok == "--":
            return None
        if tok in _PYTHON_OPTS_WITH_ARG:
            i += 2
            continue
        if tok.startswith("--"):
            i += 1
            continue
        if tok.startswith("-") and len(tok) > 1:
            c_idx = tok.find("c", 1)
            if c_idx != -1 and all(
                ch in _PYTHON_NOARG_SHORT_FLAGS for ch in tok[1:c_idx]
            ):
                return None
            m_idx = tok.find("m", 1)
            if m_idx != -1 and all(
                ch in _PYTHON_NOARG_SHORT_FLAGS for ch in tok[1:m_idx]
            ):
                if m_idx + 1 < len(tok):
                    return tok[m_idx + 1:] or None
                if i + 1 < len(orig) and orig[i + 1]:
                    return orig[i + 1]
                return None
            i += 1
            continue
        return None
    return None


def _is_jupyter_kernel() -> bool:
    """Detect an active Jupyter ZMQInteractiveShell without importing IPython."""
    ipython_mod = sys.modules.get("IPython")
    if ipython_mod is None:
        return False
    get_ipython_fn = getattr(ipython_mod, "get_ipython", None)
    if not callable(get_ipython_fn):
        return False
    try:
        shell = get_ipython_fn()
    except Exception:
        return False
    return shell is not None and type(shell).__name__ == "ZMQInteractiveShell"


def _paths_match(a: str, b: str) -> bool:
    """Return True when two path strings refer to the same file or normalized path."""
    if a == b:
        return True
    if os.path.normcase(os.path.normpath(a)) == os.path.normcase(os.path.normpath(b)):
        return True
    try:
        pa, pb = Path(a), Path(b)
        if pa.exists() and pb.exists():
            return pa.resolve() == pb.resolve()
    except OSError:
        pass
    return False


def _parse_max_md5_bytes(raw: Any) -> int:
    """Parse [capture.inputs].max_md5_bytes (non-negative int; 0 = uncapped)."""
    if raw is None or isinstance(raw, bool):
        return _DEFAULT_MAX_INPUT_MD5_BYTES
    if isinstance(raw, int) and raw >= 0:
        return raw
    return _DEFAULT_MAX_INPUT_MD5_BYTES


def get_invocation(config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Capture invocation context: argv, working directory, script metadata, and input files.

    Builds the ``rerun_command`` needed to reproduce the run and heuristically
    discovers input file paths from ``sys.argv``.

    Args:
        config: Resolved pubrun configuration. Controls input-file scanning
            and MD5 hashing behavior.
    """
    if config is None:
        config = {}
    try:
        argv = sys.argv

        # ---------------------------------------------------------
        # 1. Canonical Working Directory Extractor
        # ---------------------------------------------------------
        # Path.cwd().resolve() is used to guarantee we shatter any symlinks the user
        # might be operating behind. This ensures the literal physical disk footprint
        # is logged, which prevents directory relocation bugs when reviving old runs.
        cwd = Path.cwd()
        wd_data = {
            "path": str(cwd),
            "real_path": str(cwd.resolve())
        }

        # ---------------------------------------------------------
        # 2. Main Entrypoint Script / Module / Notebook Evaluator
        # ---------------------------------------------------------
        script_data: Dict[str, Any] = {}
        entrypoint_type = "unknown"
        module_name: Optional[str] = None
        is_jupyter = _is_jupyter_kernel()

        main_file = str(argv[0]) if argv else ""
        if is_jupyter:
            entrypoint_type = "notebook"
        elif main_file:
            path_obj = Path(main_file)
            if path_obj.exists() and path_obj.is_file():
                entrypoint_type = "script"
                real_path = path_obj.resolve()
                script_data = {
                    "path": str(path_obj),
                    "real_path": str(real_path),
                    "basename": path_obj.name,
                }

                # Standard stat tracking
                stats: Optional[os.stat_result] = None
                try:
                    stats = path_obj.stat()
                    script_data["size"] = stats.st_size
                    script_data["mtime"] = stats.st_mtime
                    script_data["ctime"] = stats.st_ctime
                except Exception:
                    stats = None

                # Try to hash the script file for exact reproducibility validation.
                # PERF-04: skip hashing for files > 1MB to avoid startup latency
                # on large notebooks/generated scripts.
                _max_hash_size = 1_048_576  # 1 MB
                try:
                    if (
                        stats is not None
                        and stat.S_ISREG(stats.st_mode)
                        and "size" in script_data
                    ):
                        if script_data["size"] <= _max_hash_size:
                            sha = hashlib.sha256()
                            bytes_read = 0
                            exceeded = False
                            with open(real_path, "rb") as f:
                                while True:
                                    to_read = min(8192, _max_hash_size + 1 - bytes_read)
                                    chunk = f.read(to_read)
                                    if not chunk:
                                        break
                                    bytes_read += len(chunk)
                                    if bytes_read > _max_hash_size:
                                        exceeded = True
                                        break
                                    sha.update(chunk)
                            if exceeded:
                                script_data["sha256_skipped"] = "file exceeds 1MB"
                            else:
                                script_data["sha256"] = sha.hexdigest()
                        else:
                            script_data["sha256_skipped"] = "file exceeds 1MB"
                except Exception:
                    pass
            elif main_file == "-m":
                entrypoint_type = "module"
            elif main_file in ("-c", "-"):
                entrypoint_type = "interactive"

            # Detect `python -m <pkg.mod>` via __main__.__spec__ when the spec
            # matches this invocation (avoiding hijack under `python -m pytest`).
            main_mod = sys.modules.get("__main__")
            main_spec = getattr(main_mod, "__spec__", None)
            spec_name = getattr(main_spec, "name", None) if main_spec is not None else None
            spec_origin = getattr(main_spec, "origin", None) if main_spec is not None else None
            if (
                isinstance(spec_name, str)
                and spec_name
                and spec_name != "__main__"
                and (
                    main_file == "-m"
                    or (
                        isinstance(spec_origin, str)
                        and bool(spec_origin)
                        and _paths_match(main_file, spec_origin)
                    )
                )
            ):
                stripped_name = (
                    spec_name[: -len(".__main__")]
                    if spec_name.endswith(".__main__")
                    else spec_name
                )
                if stripped_name:
                    entrypoint_type = "module"
                    module_name = stripped_name

            if main_file == "-m" and module_name is None:
                module_name = _module_name_from_orig_argv()
        else:
            entrypoint_type = "interactive"

        # Apply argv redaction before input discovery and manifest storage
        from pubrun.capture.redaction import redact_argv
        redacted_argv = redact_argv(argv, config)

        # ---------------------------------------------------------
        # 4. sys.argv Dataset Discovery Heuristics
        # ---------------------------------------------------------
        # Scan CLI arguments for file paths that look like input datasets.
        # Bridges the gap of knowing if `data.csv` changed between runs
        # when the user ran `python train.py --data data.csv`.
        inputs_data: List[Dict[str, Any]] = []
        capture_cfg = _section(config, "capture")
        input_cfg = _section(capture_cfg, "inputs")
        if capture_cfg.get("inputs") is not False and input_cfg.get("enabled", True):
            compute_md5 = input_cfg.get("compute_md5", False)
            max_md5_bytes = _parse_max_md5_bytes(input_cfg.get("max_md5_bytes"))
            ignore_ext = [x.lower() for x in input_cfg.get("ignore_extensions", [])]
            skip_next_jupyter_arg = False
            for idx, arg in enumerate((str(a) for a in argv[1:]), start=1):
                try:
                    if is_jupyter:
                        if skip_next_jupyter_arg:
                            skip_next_jupyter_arg = False
                            continue
                        if arg in _JUPYTER_CONN_FLAGS:
                            skip_next_jupyter_arg = True
                            continue
                        if arg.startswith(_JUPYTER_CONN_PREFIXES):
                            continue

                    # A value redaction removed from argv must not reappear here.
                    # Check BEFORE splitting --flag=value so sensitive flag values
                    # (such as --api-key=creds.json) are never inspected.
                    if idx < len(redacted_argv) and redacted_argv[idx] != arg:
                        continue

                    # Heuristic Safety 1: Discard Option Flags (unless --flag=value)
                    candidate = arg
                    if arg.startswith("-"):
                        if "=" not in arg:
                            continue
                        _, candidate = arg.split("=", 1)
                        if not candidate:
                            continue

                    po = Path(candidate)
                    if is_jupyter and po.name == "ipykernel_launcher.py":
                        continue

                    # Heuristic Safety 2: Discard Runtime Caches
                    # Filter extensions designated safely ignorable by the user.
                    if po.suffix and po.suffix.lstrip(".").lower() in ignore_ext:
                        continue

                    # Single os.stat() call replaces exists/is_dir/stat/is_file.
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
                        "size": st.st_size,
                        "mtime": st.st_mtime,
                        "ctime": st.st_ctime,
                    }

                    # DANGER ZONE: Deep Cryptographic Hash (bounded by max_md5_bytes)
                    if compute_md5 and is_reg:
                        if max_md5_bytes > 0 and st.st_size > max_md5_bytes:
                            arg_data["md5_skipped"] = f"file exceeds {max_md5_bytes} bytes"
                        else:
                            try:
                                import logging
                                logger = logging.getLogger("pubrun")
                                logger.warning(
                                    f"Computing MD5 for sys.argv[{idx}] ({candidate}). "
                                    f"This may cause startup latency."
                                )

                                # Iterate in 4KB chunks memory-safely so we don't blow up RAM.
                                md5 = hashlib.md5()
                                bytes_read = 0
                                exceeded = False
                                with open(po, "rb") as f:
                                    while True:
                                        if max_md5_bytes > 0:
                                            to_read = min(4096, max_md5_bytes + 1 - bytes_read)
                                        else:
                                            to_read = 4096
                                        chunk = f.read(to_read)
                                        if not chunk:
                                            break
                                        bytes_read += len(chunk)
                                        if max_md5_bytes > 0 and bytes_read > max_md5_bytes:
                                            exceeded = True
                                            break
                                        md5.update(chunk)
                                if exceeded:
                                    arg_data["md5_skipped"] = f"file exceeds {max_md5_bytes} bytes"
                                else:
                                    arg_data["md5"] = md5.hexdigest()
                            except Exception:
                                pass

                    inputs_data.append(arg_data)
                except Exception:
                    pass

        # Rebuild command_line and rerun_command from redacted argv
        exe = sys.executable or "python"
        if sys.platform == "win32":
            import subprocess as _sp
            redacted_cmdline = _sp.list2cmdline(redacted_argv)
            quoted_cwd = _sp.list2cmdline([str(cwd)])
            quoted_exe = _sp.list2cmdline([exe])
            if is_jupyter or main_file in ("-c", "-") or not main_file:
                redacted_rerun: Optional[str] = None
            elif entrypoint_type == "module":
                if module_name:
                    extra_args = (
                        redacted_argv[2:]
                        if main_file == "-m" and len(redacted_argv) > 1 and redacted_argv[1] == module_name
                        else redacted_argv[1:]
                    )
                    mod_tokens = ["-m", module_name] + extra_args
                    redacted_rerun = f"cd {quoted_cwd}\n{quoted_exe} {_sp.list2cmdline(mod_tokens)}"
                else:
                    redacted_rerun = None
            else:
                redacted_rerun = f"cd {quoted_cwd}\n{quoted_exe} {redacted_cmdline}"
        else:
            redacted_cmdline = shlex.join(redacted_argv)
            quoted_cwd = shlex.quote(str(cwd))
            quoted_exe = shlex.quote(exe)
            if is_jupyter or main_file in ("-c", "-") or not main_file:
                redacted_rerun = None
            elif entrypoint_type == "module":
                if module_name:
                    extra_args = (
                        redacted_argv[2:]
                        if main_file == "-m" and len(redacted_argv) > 1 and redacted_argv[1] == module_name
                        else redacted_argv[1:]
                    )
                    mod_tokens = ["-m", module_name] + extra_args
                    redacted_rerun = f"cd {quoted_cwd} && {quoted_exe} {shlex.join(mod_tokens)}"
                else:
                    redacted_rerun = None
            else:
                redacted_rerun = f"cd {quoted_cwd} && {quoted_exe} {redacted_cmdline}"

        inline_code: Optional[str] = (
            _extract_inline_code(config) if main_file == "-c" else None
        )

        result: Dict[str, Any] = {
            "argv": redacted_argv,
            "command_line": redacted_cmdline,
            "rerun_command": redacted_rerun,
            "entrypoint_type": entrypoint_type,
            "script": script_data,
            "working_directory": wd_data,
            "inputs": inputs_data,
            "capture_state": {"status": "complete"},
        }
        if module_name:
            result["module_name"] = module_name
        if inline_code:
            result["inline_code"] = inline_code
        return result
    except Exception as e:
        from pubrun.capture.redaction import format_safe_error_detail, redact_argv
        try:
            safe_argv = redact_argv(list(sys.argv), config)
        except Exception:
            safe_argv = []
        return {
            "argv": safe_argv,
            "capture_state": {
                "status": "failed",
                "detail": format_safe_error_detail(e, config),
            },
        }
