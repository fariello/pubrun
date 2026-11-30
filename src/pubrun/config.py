import copy
import logging
import os
import re
import stat
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import importlib.resources

logger = logging.getLogger("pubrun")

_NO_CONFIG_WALK_TRUE = frozenset({"1", "true", "yes", "on"})
_MAX_CONFIG_WALK_STEPS = 64
_VAR_DEFAULT_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*):-([^}]*)\}")
_UNEXPANDED_VAR_RE = re.compile(r"\$(?:[A-Za-z_][A-Za-z0-9_]*|\{[A-Za-z_][A-Za-z0-9_]*\})")

if sys.version_info >= (3, 11):
    import tomllib
else:
    try:
        import tomli as tomllib
    except ImportError:
        raise ImportError(
            "pubrun requires 'tomli' on Python versions before 3.11 for configuration parsing."
        )


def _deep_merge(dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
    """Recursively merge two config dicts. Values in dict2 override dict1.
    Non-dict values (including lists) are overwritten, not appended.
    Returns a new dict; originals are not mutated.
    """
    result = copy.deepcopy(dict1)
    for key, value in dict2.items():
        if isinstance(value, dict) and key in result and isinstance(result[key], dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def _read_package_resource(package: str, resource: str) -> str:
    """Read a text resource from a package, compatible with Python 3.8+."""
    if sys.version_info >= (3, 9):
        resource_path = importlib.resources.files(package).joinpath(resource)
        return resource_path.read_text(encoding="utf-8")
    else:
        # Python 3.8: use the legacy API
        return importlib.resources.read_text(package, resource, encoding="utf-8")


_DEFAULT_CONFIG_CACHE: Optional[Dict[str, Any]] = None


def load_default_config() -> Dict[str, Any]:
    """Load the built-in ``default.toml`` shipped with the package.

    The result is cached at module level since default.toml never changes
    at runtime. Returns a deep copy to prevent caller mutation of the cache.
    """
    global _DEFAULT_CONFIG_CACHE
    if _DEFAULT_CONFIG_CACHE is None:
        content = _read_package_resource("pubrun.resources", "default.toml")
        _DEFAULT_CONFIG_CACHE = tomllib.loads(content)
    return copy.deepcopy(_DEFAULT_CONFIG_CACHE)


def get_global_config_dir() -> Path:
    """Return the platform-specific global config directory for pubrun.

    - Windows: ``%APPDATA%/pubrun``
    - Linux/Mac: ``$XDG_CONFIG_HOME/pubrun`` or ``~/.config/pubrun``

    Empty or whitespace-only ``APPDATA`` / ``XDG_CONFIG_HOME`` values are
    treated as unset, so they never resolve to a relative ``./pubrun``.
    """
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA", "").strip()
        if appdata:
            return Path(appdata) / "pubrun"
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    config_dir = xdg if xdg else os.path.expanduser("~/.config")
    return Path(config_dir) / "pubrun"


_CORE_SHORTCUTS = frozenset({"profile", "output_dir", "auto_start", "meta_ref", "group", "label"})


def _section(cfg: Any, key: str) -> Dict[str, Any]:
    """Return mapping ``cfg[key]`` when both ``cfg`` and ``cfg[key]`` are dicts, else ``{}``."""
    if isinstance(cfg, dict):
        val = cfg.get(key)
        if isinstance(val, dict):
            return val
    return {}


def _safe_load_toml(path: Path) -> Optional[Dict[str, Any]]:
    """Parse a TOML config file, tolerating malformed or non-UTF-8 content.

    A syntactically invalid or non-UTF-8 ``.pubrun.toml`` (truncated,
    hand-edited, UTF-16 BOM, invalid bytes) must not crash ``pubrun`` commands
    or the host script. On a parse or decode error, log a warning and skip the
    file (returning None) so the remaining config layers still resolve.
    (IPD 20260705 EC-14.)
    """
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        logger.warning(f"pubrun: ignoring malformed config file {path}: {e}")
        return None
    except OSError as e:
        logger.debug(f"pubrun: could not read config file {path}: {e}")
        return None


def load_user_config() -> Optional[Dict[str, Any]]:
    """Load the user-level config from the global config directory, if it exists."""
    path = get_global_config_dir() / "config.toml"
    if path.is_file():
        return _safe_load_toml(path)
    return None


def _same_path(a: Path, b: Path) -> bool:
    """Return True if ``a`` and ``b`` refer to the same filesystem path."""
    try:
        return os.path.samefile(a, b)
    except OSError:
        try:
            return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))
        except OSError:
            return False


def _safe_home_dir() -> Optional[Path]:
    """Return ``Path.home()`` or None when home cannot be resolved."""
    try:
        return Path.home()
    except (RuntimeError, OSError):
        return None


def _no_config_walk_enabled() -> bool:
    """Return True when ``PUBRUN_NO_CONFIG_WALK`` requests CWD-only local config discovery."""
    return os.environ.get("PUBRUN_NO_CONFIG_WALK", "").strip().lower() in _NO_CONFIG_WALK_TRUE


def _is_world_writable_posix(st: os.stat_result) -> bool:
    """Return True on POSIX when directory mode has the world-writable bit (``S_IWOTH``)."""
    return sys.platform != "win32" and bool(st.st_mode & stat.S_IWOTH)


def _allow_dotconfig_in_dir(
    directory: Path,
    *,
    home_dir: Optional[Path],
    global_cfg_file: Optional[Path],
) -> bool:
    """Return True if ``directory/.config/pubrun/config.toml`` may act as a local config."""
    if home_dir is not None and _same_path(directory, home_dir):
        return False
    deep_path = directory / ".config" / "pubrun" / "config.toml"
    if global_cfg_file is not None and _same_path(deep_path, global_cfg_file):
        return False
    return True


def _dir_has_local_config(
    directory: Path,
    *,
    home_dir: Optional[Path],
    global_cfg_file: Optional[Path],
) -> bool:
    """Return True if ``directory`` contains a local project pubrun config file."""
    try:
        if (directory / ".pubrun.toml").is_file():
            return True
    except OSError:
        pass
    if _allow_dotconfig_in_dir(directory, home_dir=home_dir, global_cfg_file=global_cfg_file):
        try:
            if (directory / ".config" / "pubrun" / "config.toml").is_file():
                return True
        except OSError:
            pass
    return False


def find_local_config_dir(start_dir: Optional[Path] = None) -> Optional[Path]:
    """Locate the nearest ancestor directory containing a project pubrun config file.

    Walks upward from ``start_dir`` (default ``Path.cwd()``) up to 64 parent steps,
    stopping on the first directory containing ``.pubrun.toml`` or
    ``.config/pubrun/config.toml``. Respects ``PUBRUN_NO_CONFIG_WALK``, stops after
    inspecting a ``.git`` root or ``Path.home()`` (never treating
    ``~/.config/pubrun/config.toml`` as local), stops before any POSIX world-writable
    ancestor directory, and stops on filesystem mount (``st_dev``) boundaries or errors.
    """
    if start_dir is None:
        try:
            start_dir = Path.cwd()
        except OSError as e:
            logger.debug(f"pubrun: current working directory unavailable: {e}")
            return None

    try:
        start_path = Path(os.path.abspath(start_dir))
    except OSError:
        return None

    home_dir = _safe_home_dir()
    try:
        global_cfg_file: Optional[Path] = get_global_config_dir() / "config.toml"
    except Exception:
        global_cfg_file = None

    if _no_config_walk_enabled():
        if _dir_has_local_config(start_path, home_dir=home_dir, global_cfg_file=global_cfg_file):
            return start_path
        return None

    try:
        initial_dev = os.stat(start_path).st_dev
    except OSError:
        return None

    current = start_path
    for step in range(_MAX_CONFIG_WALK_STEPS + 1):
        if step > 0:
            try:
                st = os.stat(current)
            except OSError:
                return None
            if st.st_dev != initial_dev:
                return None
            if _is_world_writable_posix(st):
                return None

        if _dir_has_local_config(current, home_dir=home_dir, global_cfg_file=global_cfg_file):
            return current

        if home_dir is not None and _same_path(current, home_dir):
            return None
        try:
            if (current / ".git").exists():
                return None
        except OSError:
            return None

        parent = current.parent
        if parent == current:
            return None
        current = parent

    return None


def _load_local_config_from_dir(matched_dir: Path) -> Optional[Dict[str, Any]]:
    """Load local project config files from a resolved project directory."""
    home_dir = _safe_home_dir()
    try:
        global_cfg_file: Optional[Path] = get_global_config_dir() / "config.toml"
    except Exception:
        global_cfg_file = None

    merged: Dict[str, Any] = {}

    if _allow_dotconfig_in_dir(matched_dir, home_dir=home_dir, global_cfg_file=global_cfg_file):
        deep_path = matched_dir / ".config" / "pubrun" / "config.toml"
        try:
            if deep_path.is_file():
                deep_conf = _safe_load_toml(deep_path)
                if deep_conf:
                    merged = _deep_merge(merged, deep_conf)
        except OSError:
            pass

    root_path = matched_dir / ".pubrun.toml"
    try:
        if root_path.is_file():
            root_conf = _safe_load_toml(root_path)
            if root_conf:
                merged = _deep_merge(merged, root_conf)
    except OSError:
        pass

    return merged if merged else None


def load_local_config(start_dir: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    """Load project-level config from ``.pubrun.toml`` and/or ``.config/pubrun/config.toml``.

    Walks upward from ``start_dir`` via ``find_local_config_dir(start_dir)`` to find
    the nearest project directory. If both files exist in that directory,
    ``.pubrun.toml`` takes precedence (applied last).

    Args:
        start_dir: Directory to start searching from. Defaults to ``Path.cwd()``.
    """
    matched_dir = find_local_config_dir(start_dir)
    if matched_dir is None:
        return None
    return _load_local_config_from_dir(matched_dir)


_DEFAULT_LOAD_LOCAL_CONFIG = load_local_config


def _flatten_leaves(d: Dict[str, Any], prefix: str = "") -> Dict[str, Any]:
    """Flatten a nested dict to {dotted.key: value} for leaf (non-dict) values."""
    out: Dict[str, Any] = {}
    for k, v in d.items():
        dotted = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(_flatten_leaves(v, dotted + "."))
        else:
            out[dotted] = v
    return out


def _resolve_layers_with_anchor(
    overrides: Optional[Dict[str, Any]] = None,
) -> Tuple[List[Tuple[str, Dict[str, Any]]], Optional[Path]]:
    """Return ``(layers, local_anchor_dir)`` lowest-precedence first."""
    layers: List[Tuple[str, Dict[str, Any]]] = [("built-in", load_default_config())]

    user_conf = load_user_config()
    if user_conf:
        layers.append(("user", user_conf))

    local_anchor: Optional[Path] = None
    if load_local_config is _DEFAULT_LOAD_LOCAL_CONFIG:
        matched_dir = find_local_config_dir()
        if matched_dir is not None:
            local_anchor = matched_dir
            local_conf = _load_local_config_from_dir(matched_dir)
        else:
            local_conf = None
    else:
        local_conf = load_local_config()
    if local_conf:
        layers.append(("local", local_conf))

    env_profile = os.environ.get("PUBRUN_PROFILE")
    if env_profile:
        layers.append(("env", {"core": {"profile": env_profile}}))

    env_meta_ref = os.environ.get("PUBRUN_META_REF")
    if env_meta_ref:
        layers.append(("env", {"core": {"meta_ref": env_meta_ref}}))

    env_group = os.environ.get("PUBRUN_GROUP", "").strip()
    if env_group:
        layers.append(("env", {"core": {"group": env_group}}))

    env_label = os.environ.get("PUBRUN_LABEL", "").strip()
    if env_label:
        layers.append(("env", {"core": {"label": env_label}}))

    env_output_dir = os.environ.get("PUBRUN_OUTPUT_DIR", "").strip()
    if env_output_dir:
        layers.append(("env", {"core": {"output_dir": env_output_dir}}))

    env_color = os.environ.get("PUBRUN_COLOR", "").strip().lower()
    if env_color:
        layers.append(("env", {"display": {"color": env_color}}))

    env_icons = os.environ.get("PUBRUN_ICONS", "").strip().lower()
    if env_icons:
        layers.append(("env", {"display": {"icons": env_icons}}))

    env_elapsed_fmt = os.environ.get("PUBRUN_ELAPSED_FORMAT", "").strip().lower()
    if env_elapsed_fmt:
        layers.append(("env", {"display": {"elapsed_format": env_elapsed_fmt}}))

    env_group_arrays = os.environ.get("PUBRUN_GROUP_ARRAYS")
    if env_group_arrays is not None:
        norm_ga = env_group_arrays.strip().lower()
        if norm_ga in ("auto", "always", "never"):
            layers.append(("env", {"display": {"group_arrays": norm_ga}}))
        elif norm_ga:
            logger.warning(
                "pubrun: ignoring unrecognized PUBRUN_GROUP_ARRAYS value %r "
                "(expected auto, always, or never)",
                env_group_arrays,
            )

    env_register_root = os.environ.get("PUBRUN_REGISTER_ROOT")
    if env_register_root is not None:
        norm_reg = env_register_root.strip().lower()
        if norm_reg in ("1", "true", "yes", "on"):
            layers.append(("env", {"registry": {"enabled": True}}))
        elif norm_reg in ("0", "false", "no", "off"):
            layers.append(("env", {"registry": {"enabled": False}}))
        elif norm_reg:
            logger.warning(
                "pubrun: ignoring unrecognized PUBRUN_REGISTER_ROOT value %r "
                "(expected 1/true/yes/on or 0/false/no/off)",
                env_register_root,
            )

    env_state_dir = os.environ.get("PUBRUN_STATE_DIR", "").strip()
    if env_state_dir:
        layers.append(("env", {"registry": {"state_dir": env_state_dir}}))

    if overrides:
        # Convenience flattening: allow start(profile="deep", output_dir="./x")
        # as shorthand for start(core={"profile": "deep", "output_dir": "./x"}).
        # Deep copy so neither this flattening nor later merges mutate the caller's dicts.
        overrides = copy.deepcopy(overrides)
        flat_core = {k: overrides.pop(k) for k in list(overrides) if k in _CORE_SHORTCUTS}
        if flat_core:
            core = dict(_section(overrides, "core"))
            core.update(flat_core)
            overrides["core"] = core
        layers.append(("api", overrides))

    return layers, local_anchor


def _resolve_layers(overrides: Optional[Dict[str, Any]] = None) -> List[Tuple[str, Dict[str, Any]]]:
    """Return the ordered list of (layer-name, layer-dict) contributing to a resolve,
    lowest-precedence first. Single source of truth for both the merge and provenance."""
    layers, _ = _resolve_layers_with_anchor(overrides)
    return layers


def _expand_env_with_defaults(raw: str) -> str:
    """Expand ``${VAR:-default}``, ``$VAR``/``${VAR}``, and ``~`` in a path string."""
    def _replace_default(match: Any) -> str:
        var_name = match.group(1)
        default_val = match.group(2)
        val = os.environ.get(var_name)
        return val if val else default_val

    pre_expanded = _VAR_DEFAULT_RE.sub(_replace_default, raw)
    expanded = os.path.expanduser(os.path.expandvars(pre_expanded))
    if _UNEXPANDED_VAR_RE.search(expanded):
        logger.warning(
            "pubrun: [core].output_dir still contains unexpanded environment variable(s): %s",
            expanded,
        )
    return expanded


def _winning_layer_for_core_key(
    layers: List[Tuple[str, Dict[str, Any]]], key: str
) -> Optional[str]:
    """Return the layer name that last set ``core.<key>``, or None."""
    winner: Optional[str] = None
    for layer_name, layer in layers:
        if key in _section(layer, "core"):
            winner = layer_name
    return winner


def _expand_output_dir(
    config: Dict[str, Any],
    *,
    anchor_dir: Optional[Path] = None,
    winning_layer: Optional[str] = None,
) -> None:
    """Expand env vars (including ``${VAR:-default}``) and ``~`` in ``core.output_dir``,
    normalizing whitespace-only values to ``""`` and anchoring relative local-layer
    paths to ``anchor_dir``."""
    core = _section(config, "core")
    raw = core.get("output_dir")
    if isinstance(raw, str):
        if not raw.strip():
            core["output_dir"] = ""
            return
        expanded = _expand_env_with_defaults(raw)
        if not expanded.strip():
            core["output_dir"] = ""
            return
        if (
            winning_layer == "local"
            and anchor_dir is not None
            and not Path(expanded).is_absolute()
            and not os.path.isabs(expanded)
        ):
            expanded = os.path.normpath(os.path.join(str(anchor_dir), expanded))
        core["output_dir"] = expanded


def _expand_registry_state_dir(config: Dict[str, Any]) -> None:
    """Expand env vars and ``~`` in ``registry.state_dir`` when non-empty."""
    registry = _section(config, "registry")
    raw = registry.get("state_dir")
    if isinstance(raw, str) and raw.strip():
        registry["state_dir"] = os.path.expanduser(os.path.expandvars(raw.strip()))


def resolve_config(overrides: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Build the final configuration by merging all sources.

    Precedence (lowest to highest):
    1. Built-in defaults (``default.toml``)
    2. User home config (``~/.config/pubrun/config.toml``)
    3. Local project config (nearest ancestor ``.config/pubrun/config.toml`` then ``.pubrun.toml``)
    4. Environment variables (``PUBRUN_PROFILE`` / ``PUBRUN_META_REF`` / ``PUBRUN_GROUP`` / ``PUBRUN_LABEL`` / ``PUBRUN_OUTPUT_DIR``)
    5. API overrides (this function's ``overrides`` argument)

    Args:
        overrides: Dict of config keys to merge at highest priority.
    """
    layers, local_anchor = _resolve_layers_with_anchor(overrides)
    config: Dict[str, Any] = {}
    for _name, layer in layers:
        config = _deep_merge(config, layer)
    _expand_output_dir(
        config,
        anchor_dir=local_anchor,
        winning_layer=_winning_layer_for_core_key(layers, "output_dir"),
    )
    _expand_registry_state_dir(config)
    return config


def resolve_config_with_provenance(overrides: Optional[Dict[str, Any]] = None):
    """Like ``resolve_config`` but also return per-key origin provenance.

    Returns ``(config, provenance)`` where the config is byte-identical to
    ``resolve_config(overrides)`` and provenance maps each leaf dotted-key to
    ``{"layer": <winning layer>, "value": <winning value>,
       "overrides": [{"layer","value"}, ...]}`` (lower layers it shadowed, lowest-first).
    Kept separate from ``resolve_config`` so the hot path keeps a single, non-union return type.
    """
    layers, local_anchor = _resolve_layers_with_anchor(overrides)

    config: Dict[str, Any] = {}
    for _name, layer in layers:
        config = _deep_merge(config, layer)
    _expand_output_dir(
        config,
        anchor_dir=local_anchor,
        winning_layer=_winning_layer_for_core_key(layers, "output_dir"),
    )
    _expand_registry_state_dir(config)

    provenance: Dict[str, Any] = {}
    for layer_name, layer in layers:
        for dotted, value in _flatten_leaves(layer).items():
            if dotted in provenance:
                prior = provenance[dotted]
                provenance[dotted] = {
                    "layer": layer_name,
                    "value": value,
                    "overrides": prior.get("overrides", []) + [
                        {"layer": prior["layer"], "value": prior["value"]}
                    ],
                }
            else:
                provenance[dotted] = {"layer": layer_name, "value": value, "overrides": []}

    expanded_output_dir = _section(config, "core").get("output_dir")
    if (
        isinstance(expanded_output_dir, str)
        and "core.output_dir" in provenance
    ):
        provenance["core.output_dir"]["value"] = expanded_output_dir

    expanded_state_dir = _section(config, "registry").get("state_dir")
    if (
        isinstance(expanded_state_dir, str)
        and expanded_state_dir
        and "registry.state_dir" in provenance
    ):
        provenance["registry.state_dir"]["value"] = expanded_state_dir

    return config, provenance


# The only profile value that is a no-op regardless of wiring; setting it never
# implied a capture change, so it does not warrant a deprecation notice.
_INERT_PROFILE_DEFAULT = "default"


def profile_deprecation_notice(config: Dict[str, Any]) -> Optional[Dict[str, str]]:
    """Return a deprecation notice if `core.profile` was set to a capture-affecting value.

    `core.profile` ("minimal"/"deep") was documented and exposed as a "master capture
    depth" dial but was never wired to any capture engine — it has no effect on what
    pubrun captures. Per the Option-D decision it is deprecated: still accepted (so no
    caller breaks), but explicitly inert. This returns a machine-readable notice to be
    recorded in the manifest (never raised, never printed here — the caller decides how
    to surface it, so an imported host script is never disrupted).

    Returns None when `profile` is unset or set to the inert default ``"default"``.
    """
    profile = _section(config, "core").get("profile")
    if not profile or profile == _INERT_PROFILE_DEFAULT:
        return None
    return {
        "code": "profile_deprecated",
        "setting": "core.profile",
        "value": str(profile),
        "message": (
            f"core.profile={profile!r} has no effect: profile never controlled capture "
            f"depth and is deprecated. Set the specific capture.* keys instead "
            f"(e.g. capture.hardware.depth, capture.packages.mode)."
        ),
    }
