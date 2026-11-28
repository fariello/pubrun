"""Central console-output helper: one consistent, accessible prefix vocabulary.

pubrun's CLI previously used ~8 inconsistent prefix styles (`[*]`, `[OK]`, `[ERRO]`,
`[WARN]`, `[WARNING]`, `[FAIL]`, lowercase `[warn]`/`[info]`, `[dry run]`) via duplicated
helpers and scattered ``print()`` calls. This module is the single source of truth.

Canonical prefixes (fixed 6-char bracket, left-aligned label):

    [INFO ]  informational / progress   (green)
    [WARN ]  warning                     (yellow)
    [ERROR]  error                       (red)
    [DEBUG]  debug (silent unless enabled) (bright blue)
    [ OK  ]  success                     (green)
    [FAIL ]  a self-test failure          (red)   -- distinct from [ERROR]

Accessibility: the TEXTUAL label is authoritative; color is optional reinforcement,
**never DIM**, and suppressed when ``NO_COLOR`` is set, ``--no-color`` was passed
(which sets ``NO_COLOR``), or the target stream is not a TTY. DEBUG never prints unless
``PUBRUN_DEBUG`` is set (or ``set_debug(True)`` is called), so a normal run is unchanged
apart from the prefix glyphs.

This module is CLI-facing only; it is not imported by ``import pubrun`` on the host path.
"""
import os
import sys
from typing import Optional, TextIO

# level -> (label shown in the bracket, ANSI SGR color code). Bright variants only (never
# code 2/DIM). "Light blue" for DEBUG = bright blue (94), high-contrast on dark + light.
_LEVELS = {
    "info":  ("INFO ", "32"),   # green
    "warn":  ("WARN ", "33"),   # yellow
    "error": ("ERROR", "31"),   # red
    "debug": ("DEBUG", "94"),   # bright blue
    "ok":    (" OK  ", "32"),   # green
    "fail":  ("FAIL ", "31"),   # red (self-test failure; distinct from error)
}

# Default stream per level (preserves pubrun's prior behavior): status/progress + errors go
# to stderr so stdout stays clean for data; success ("ok") historically printed to stdout.
_DEFAULT_STREAM = {
    "info":  "stderr",
    "warn":  "stderr",
    "error": "stderr",
    "debug": "stderr",
    "ok":    "stdout",
    "fail":  "stdout",
}

_debug_enabled: Optional[bool] = None
_color_mode_override: Optional[str] = None


def set_debug(enabled: Optional[bool]) -> None:
    """Explicitly enable/disable DEBUG output (e.g. from a --debug flag). Pass ``None`` to
    revert to env-driven (``PUBRUN_DEBUG``)."""
    global _debug_enabled
    _debug_enabled = enabled


def debug_enabled() -> bool:
    if _debug_enabled is not None:
        return _debug_enabled
    return bool(os.environ.get("PUBRUN_DEBUG", ""))


def _normalize_display_mode(value: object) -> Optional[str]:
    """Normalize a display mode value to 'auto', 'always', 'never', or None."""
    if not isinstance(value, str):
        if isinstance(value, bool):
            return "always" if value else "never"
        return None
    norm = value.strip().lower()
    if norm in ("always", "1", "true", "yes", "on", "force"):
        return "always"
    if norm in ("never", "0", "false", "no", "off"):
        return "never"
    if norm == "auto":
        return "auto"
    return None


def set_color_mode(mode: Optional[str]) -> None:
    """Explicitly set CLI color mode ('always', 'never', 'auto', or None to clear)."""
    global _color_mode_override
    _color_mode_override = _normalize_display_mode(mode) if mode is not None else None


def get_color_mode() -> Optional[str]:
    """Return the active CLI color-mode override ('always', 'never', 'auto', or None)."""
    return _color_mode_override


def _config_display_mode(key: str) -> Optional[str]:
    """Read [display].<key> from resolved configuration, failing open to None."""
    try:
        from pubrun.config import resolve_config
        cfg = resolve_config()
        display = cfg.get("display")
        if isinstance(display, dict):
            return _normalize_display_mode(display.get(key))
    except Exception:
        pass
    return None


def use_color(stream: Optional[TextIO] = None, force_no_color: bool = False) -> bool:
    """Determine whether ANSI color escapes should be emitted to ``stream``.

    Precedence:
    1. ``force_no_color=True`` -> ``False``
    2. CLI override via ``set_color_mode`` (``--no-color`` -> ``False``, ``--color`` -> ``True``)
    3. Non-empty ``NO_COLOR`` environment variable -> ``False``
    4. ``FORCE_COLOR`` environment variable set to any non-empty value other than ``"0"`` -> ``True``
    5. ``PUBRUN_COLOR`` environment variable (``always`` / ``never`` / ``auto``)
    6. Config file ``[display].color`` (``always`` / ``never`` / ``auto``)
    7. ``(stream or sys.stdout).isatty()`` (falling back to ``False`` on error)
    """
    if force_no_color:
        return False
    if _color_mode_override == "never":
        return False
    if _color_mode_override == "always":
        return True
    if os.environ.get("NO_COLOR", ""):
        return False
    force_color = os.environ.get("FORCE_COLOR", "")
    if force_color and force_color != "0":
        return True
    env_mode = _normalize_display_mode(os.environ.get("PUBRUN_COLOR", ""))
    if env_mode == "never":
        return False
    if env_mode == "always":
        return True
    if env_mode != "auto" and _color_mode_override != "auto":
        cfg_mode = _config_display_mode("color")
        if cfg_mode == "never":
            return False
        if cfg_mode == "always":
            return True
    target = stream if stream is not None else sys.stdout
    try:
        return bool(target.isatty())
    except Exception:
        return False


def _stream_supports_unicode(sample: str, stream: Optional[TextIO] = None) -> bool:
    """Return True if ``stream`` encoding can encode every character in ``sample``."""
    target = stream if stream is not None else sys.stdout
    encoding = getattr(target, "encoding", None) or "utf-8"
    try:
        sample.encode(encoding)
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def use_icons(stream: Optional[TextIO] = None) -> bool:
    """Determine whether Unicode status icons should be rendered on ``stream``.

    Precedence:
    1. ``PUBRUN_ICONS`` environment variable (``always`` / ``never`` / ``auto``)
    2. Config file ``[display].icons`` (``always`` / ``never`` / ``auto``)
    3. ``"auto"``: enabled when ``stream`` is a TTY (or color is explicitly forced)
       and its encoding supports the status glyphs; plain ASCII when piped.
    """
    env_mode = _normalize_display_mode(os.environ.get("PUBRUN_ICONS", ""))
    mode = env_mode if env_mode is not None else _config_display_mode("icons")
    if mode == "never":
        return False
    if mode == "always":
        return True
    target = stream if stream is not None else sys.stdout
    try:
        is_tty = bool(target.isatty())
    except Exception:
        is_tty = False
    if not is_tty and not use_color(target):
        return False
    return _stream_supports_unicode("\u25b6\u2713\u2717\u2716\u25a0\u26a0\u25cb", target)


_VALID_ELAPSED_FORMATS = frozenset({"hms", "units", "compact"})


def get_elapsed_format() -> str:
    """Return configured elapsed-duration format: 'hms', 'units', or 'compact'.

    Precedence:
    1. ``PUBRUN_ELAPSED_FORMAT`` environment variable
    2. Config file ``[display].elapsed_format``
    3. Default ``"hms"``
    """
    env_val = os.environ.get("PUBRUN_ELAPSED_FORMAT", "").strip().lower()
    if env_val in _VALID_ELAPSED_FORMATS:
        return env_val
    try:
        from pubrun.config import resolve_config
        cfg = resolve_config()
        display = cfg.get("display")
        if isinstance(display, dict):
            raw = display.get("elapsed_format")
            if isinstance(raw, str):
                norm = raw.strip().lower()
                if norm in _VALID_ELAPSED_FORMATS:
                    return norm
    except Exception:
        pass
    return "hms"


_VALID_GROUP_ARRAYS_MODES = frozenset({"auto", "always", "never"})


def get_group_arrays_mode() -> str:
    """Return configured array-grouping mode: 'auto', 'always', or 'never'.

    Precedence:
    1. ``PUBRUN_GROUP_ARRAYS`` environment variable
    2. Config file ``[display].group_arrays``
    3. Default ``"auto"``

    Logs a warning on unrecognized non-empty values and falls back cleanly.
    """
    import logging as _logging

    raw_env = os.environ.get("PUBRUN_GROUP_ARRAYS")
    if raw_env is not None:
        norm_env = raw_env.strip().lower()
        if norm_env in _VALID_GROUP_ARRAYS_MODES:
            return norm_env
        if norm_env:
            _logging.getLogger("pubrun").warning(
                "pubrun: invalid PUBRUN_GROUP_ARRAYS %r; falling back to config/default (valid: auto, always, never)",
                raw_env,
            )
    try:
        from pubrun.config import resolve_config
        cfg = resolve_config()
        display = cfg.get("display")
        if isinstance(display, dict):
            raw_cfg = display.get("group_arrays")
            if isinstance(raw_cfg, str):
                norm_cfg = raw_cfg.strip().lower()
                if norm_cfg in _VALID_GROUP_ARRAYS_MODES:
                    return norm_cfg
                if norm_cfg:
                    _logging.getLogger("pubrun").warning(
                        "pubrun: invalid [display].group_arrays %r; falling back to 'auto' (valid: auto, always, never)",
                        raw_cfg,
                    )
            elif raw_cfg is not None:
                _logging.getLogger("pubrun").warning(
                    "pubrun: invalid [display].group_arrays %r; falling back to 'auto' (valid: auto, always, never)",
                    raw_cfg,
                )
    except Exception:
        pass
    return "auto"


def _use_color(stream: TextIO) -> bool:
    return use_color(stream)


def _prefix(level: str, stream: TextIO) -> str:
    label, color = _LEVELS[level]
    if _use_color(stream):
        return f"\033[{color}m[{label}]\033[0m"
    return f"[{label}]"


def emit(level: str, message: str, stream: Optional[TextIO] = None) -> None:
    """Print ``message`` with the canonical prefix for ``level``.

    ``level`` is one of info/warn/error/debug/ok/fail. DEBUG is suppressed unless enabled.
    ``stream`` overrides the level's default stream (stdout/stderr).
    """
    if level == "debug" and not debug_enabled():
        return
    out: TextIO = stream if stream is not None else (
        sys.stdout if _DEFAULT_STREAM.get(level) == "stdout" else sys.stderr)
    print(f"{_prefix(level, out)} {message}", file=out)


def info(message: str, stream: Optional[TextIO] = None) -> None:
    emit("info", message, stream)


def warn(message: str, stream: Optional[TextIO] = None) -> None:
    emit("warn", message, stream)


def error(message: str, stream: Optional[TextIO] = None) -> None:
    emit("error", message, stream)


def debug(message: str, stream: Optional[TextIO] = None) -> None:
    emit("debug", message, stream)


def ok(message: str, stream: Optional[TextIO] = None) -> None:
    emit("ok", message, stream)


def fail(message: str, stream: Optional[TextIO] = None) -> None:
    emit("fail", message, stream)
