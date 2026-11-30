import fnmatch
import os
import sys
from typing import Any, Dict, List, Optional
from pubrun.capture.redaction import redact_env_vars

_VALID_ENV_MODES = frozenset({"off", "allowlist", "filtered", "full"})


def _allowlist_patterns(raw: Any) -> List[str]:
    """Return the usable allowlist patterns; anything malformed yields an empty list (fail closed)."""
    if not isinstance(raw, (list, tuple, set)):
        return []
    return [p for p in raw if isinstance(p, str) and p]


def get_environment(config: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """Capture environment variables, applying redaction to sensitive keys.

    Args:
        config: Resolved pubrun configuration.
    """
    if not isinstance(config, dict):
        return {
            "capture_state": {
                "status": "failed",
                "detail": "[capture.environment] is not a table; no variables captured",
            }
        }

    if "capture" not in config:
        capture_cfg: Dict[str, Any] = {}
    else:
        raw_capture = config["capture"]
        if not isinstance(raw_capture, dict):
            return {
                "capture_state": {
                    "status": "failed",
                    "detail": "[capture.environment] is not a table; no variables captured",
                }
            }
        capture_cfg = raw_capture

    if "environment" not in capture_cfg:
        cfg: Dict[str, Any] = {}
    else:
        raw_env_cfg = capture_cfg["environment"]
        if not isinstance(raw_env_cfg, dict):
            return {
                "capture_state": {
                    "status": "failed",
                    "detail": "[capture.environment] is not a table; no variables captured",
                }
            }
        cfg = raw_env_cfg

    raw_mode = cfg.get("mode")
    if raw_mode is None:
        mode = "filtered"
    elif isinstance(raw_mode, str):
        mode = raw_mode.strip().lower()
    else:
        mode = ""

    if mode not in _VALID_ENV_MODES:
        import logging

        logging.getLogger("pubrun").warning(
            "pubrun: unrecognized [capture.environment].mode %r; "
            "expected off, allowlist, filtered, or full; no variables captured",
            raw_mode,
        )
        return {
            "capture_state": {
                "status": "failed",
                "detail": (
                    "unrecognized [capture.environment].mode; "
                    "expected off, allowlist, filtered, or full; no variables captured"
                ),
            }
        }

    # Fast exit if disabled
    if mode == "off" or cfg.get("depth") == "off":
        return {"capture_state": {"status": "suppressed"}}

    raw_env = dict(os.environ)

    if mode == "allowlist":
        # Exact names or shell-style globs (case-insensitive on Windows,
        # case-sensitive on POSIX); an empty, omitted, or malformed allowlist
        # captures nothing.
        patterns = _allowlist_patterns(cfg.get("allowlist"))
        if sys.platform == "win32":
            upper_patterns = [pat.upper() for pat in patterns]
            raw_env = {
                k: v for k, v in raw_env.items()
                if any(fnmatch.fnmatchcase(k.upper(), pat) for pat in upper_patterns)
            }
        else:
            raw_env = {
                k: v for k, v in raw_env.items()
                if any(fnmatch.fnmatchcase(k, pat) for pat in patterns)
            }

    # Send through the engine to destructively redact matching keys
    variables = redact_env_vars(raw_env, config)

    return {
        "mode": mode,
        "variables": sorted(variables, key=lambda x: x["name"]),
        "capture_state": {"status": "complete"}
    }
