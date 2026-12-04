"""Schema-preserving run-artifact redaction engine for pubrun provenance bundles.

Reuses ``pubrun.capture.redaction`` with hardened union-normalized secret config
and shares canonical rules with ``pubrun.bundle.share_safety`` so redacted run
artifacts stay valid against ``schemas/manifest.schema.json`` and pass the
fail-closed share-safety gate.
"""
from __future__ import annotations

import copy
import json
import re
from typing import Any, Callable, Dict, List, Optional, Tuple

from pubrun.bundle.share_safety import (
    REDACTED,
    IdentityContext,
    _FREEFORM_DICT_KEYS,
    _HIGH_CONFIDENCE_TOKEN_REGEXES,
    _HOME_PATH_RE,
    _IDENTIFYING_ENV_VARS,
    _MARKER_SPLIT_RE,
    _REDACTION_MARKERS,
    _SAFE_CONFIG_FILENAMES,
    _SAFE_CONSOLE_FILENAMES,
    _SAFE_REDACTED_VALUE_KEYS,
    _SCHEMA_STRUCTURAL_KEYS,
    _WINDOWS_DRIVE_RE,
    _is_bundle_secret_key,
    _is_safe_git_remote_url_value,
    _is_safe_redacted_value,
    _is_scrub_skip_key,
    _normalize_bundle_config,
    _scan_string_rules,
)
from pubrun.capture.redaction import (
    _AUTH_HEADER_RE,
    _BEARER_TOKEN_RE,
    _DIAG_URI_TOKEN_RE,
    _DIAG_URI_USERPASS_RE,
    _redact_any,
    _redact_diagnostic_message,
    _redact_value_string_heuristics,
    redact_argv,
)

_EXT_KEY_PATTERN = re.compile(r"^[A-Za-z0-9_.-]+$")
_PEM_PRIVATE_KEY_BLOCK_RE = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----[\s\S]*?"
    r"(?:-----END [A-Z0-9 ]*PRIVATE KEY(?: BLOCK)?-----|\Z)"
)


def _bump(counts: Dict[str, int], category: str, delta: int = 1) -> None:
    if delta > 0:
        counts[category] = counts.get(category, 0) + delta


def _is_absolute_local_path(value: str) -> bool:
    """Return True when `value` is an absolute local path or file URI."""
    return (
        value.startswith(("/", "\\", "~"))
        or value.lower().startswith("file:")
        or _WINDOWS_DRIVE_RE.match(value) is not None
    )


def _apply_marker_safe(text: str, transform: Callable[[str], str]) -> str:
    """Apply `transform` only to segments outside `<redacted>` and `[REDACTED]` markers."""
    if not text or text in _REDACTION_MARKERS:
        return text
    parts = _MARKER_SPLIT_RE.split(text)
    changed = False
    for idx in range(0, len(parts), 2):
        seg = parts[idx]
        if seg:
            updated = transform(seg)
            if updated != seg:
                parts[idx] = updated
                changed = True
    return "".join(parts) if changed else text


def _apply_marker_safe_fast(text: str, transform: Callable[[str], str]) -> str:
    """Apply `transform` marker-safely without splitting when `text` has no markers."""
    if not text or text in _REDACTION_MARKERS:
        return text
    if "<redacted>" not in text and "[REDACTED]" not in text:
        return transform(text)
    return _apply_marker_safe(text, transform)


def _scrub_string(
    text: str,
    *,
    identity: Optional[IdentityContext],
    counts: Dict[str, int],
    skip_bare_identity: bool = False,
) -> str:
    """Scrub URI credentials, tokens, home paths, and identity needles marker-safely."""
    if not isinstance(text, str) or not text or text in _REDACTION_MARKERS:
        return text

    result = text

    # 1. URI credentials BEFORE splitting around redaction markers so half-redacted
    # forms such as `postgres://alice:[REDACTED]@db` are fully scrubbed to
    # `postgres://<redacted>@db` while preserving already-clean marker userinfo.
    if "://" in result and "@" in result:
        def _replace_userpass(match: re.Match) -> str:
            user, password = match.group(2), match.group(3)
            if user in _REDACTION_MARKERS and password in _REDACTION_MARKERS:
                return match.group(0)
            _bump(counts, "uri_credentials")
            return f"{match.group(1)}://{REDACTED}@{match.group(4)}"

        def _replace_uri_token(match: re.Match) -> str:
            userinfo = match.group(2)
            if userinfo in _REDACTION_MARKERS:
                return match.group(0)
            _bump(counts, "uri_credentials")
            return f"{match.group(1)}://{REDACTED}@{match.group(3)}"

        result = _DIAG_URI_USERPASS_RE.sub(_replace_userpass, result)
        result = _DIAG_URI_TOKEN_RE.sub(_replace_uri_token, result)

    # 2. High-confidence bearer/auth and secret token patterns (marker-safe).
    if _AUTH_HEADER_RE.search(result) is not None:
        def _sub_auth_header(seg: str) -> str:
            updated, n = _AUTH_HEADER_RE.subn(
                lambda m: f"{m.group(1)}{m.group(2) or ''}{REDACTED}",
                seg,
            )
            _bump(counts, "tokens", n)
            return updated

        result = _apply_marker_safe_fast(result, _sub_auth_header)

    if _BEARER_TOKEN_RE.search(result) is not None:
        def _sub_bearer(seg: str) -> str:
            updated, n = _BEARER_TOKEN_RE.subn(rf"\1 {REDACTED}", seg)
            _bump(counts, "tokens", n)
            return updated

        result = _apply_marker_safe_fast(result, _sub_bearer)

    if "-----BEGIN " in result:
        result, pem_count = _PEM_PRIVATE_KEY_BLOCK_RE.subn(REDACTED, result)
        _bump(counts, "tokens", pem_count)

    for _rule_id, pat in _HIGH_CONFIDENCE_TOKEN_REGEXES:
        if pat.search(result) is None:
            continue

        def _sub_token(seg: str, _pat: Any = pat) -> str:
            updated, n = _pat.subn(REDACTED, seg)
            _bump(counts, "tokens", n)
            return updated

        result = _apply_marker_safe_fast(result, _sub_token)

    # 3. Literal home_dirs and extra_literals merged longest-first so longer literals
    # win over shorter prefixes.
    if identity is not None:
        for needle, category in identity._literal_redaction_pairs:
            if needle not in result:
                continue

            def _sub_literal(seg: str, _needle: str = needle, _cat: str = category) -> str:
                if _needle not in seg:
                    return seg
                n = seg.count(_needle)
                _bump(counts, _cat, n)
                return seg.replace(_needle, REDACTED)

            result = _apply_marker_safe_fast(result, _sub_literal)

    # 4. Generic POSIX and Windows home/user-profile paths.
    if _HOME_PATH_RE.search(result) is not None:
        def _sub_home(seg: str) -> str:
            updated, n = _HOME_PATH_RE.subn(REDACTED, seg)
            _bump(counts, "home_paths", n)
            return updated

        result = _apply_marker_safe_fast(result, _sub_home)

    # 5. Caller-supplied regex patterns (no whole-text skip guard: caller patterns
    # may use anchors or lookarounds that only match at a segment boundary).
    if identity is not None:
        for pat in identity.extra_patterns:
            def _sub_extra_pat(seg: str, _pat: Any = pat) -> str:
                updated, n = _pat.subn(REDACTED, seg)
                _bump(counts, "extra_patterns", n)
                return updated

            result = _apply_marker_safe_fast(result, _sub_extra_pat)

    # 6. Bare usernames and hostnames at identifier boundaries (unless skipped).
    if identity is not None and not skip_bare_identity:
        for needle, boundary_re in identity._bare_redaction_regexes:
            if needle not in result:
                continue

            def _sub_bare(seg: str, _re: Any = boundary_re) -> str:
                updated, n = _re.subn(REDACTED, seg)
                _bump(counts, "identity", n)
                return updated

            result = _apply_marker_safe_fast(result, _sub_bare)

    return result


def _redact_multiline_diagnostic(
    text: str,
    *,
    identity: Optional[IdentityContext],
    norm_cfg: Dict[str, Any],
    counts: Dict[str, int],
) -> str:
    """Apply diagnostic secret redaction + bundle scrubbing line-by-line, preserving line endings."""
    if not text:
        return text
    text, pem_count = _PEM_PRIVATE_KEY_BLOCK_RE.subn(REDACTED, text)
    _bump(counts, "tokens", pem_count)
    out_parts: List[str] = []
    for raw_line in text.splitlines(keepends=True):
        if raw_line.endswith("\r\n"):
            body, ending = raw_line[:-2], "\r\n"
        elif raw_line.endswith(("\n", "\r")):
            body, ending = raw_line[:-1], raw_line[-1:]
        else:
            body, ending = raw_line, ""
        redacted_body = _redact_diagnostic_message(body, norm_cfg)
        if redacted_body != body:
            _bump(counts, "diagnostics")
        scrubbed_body = _scrub_string(
            redacted_body,
            identity=identity,
            counts=counts,
            skip_bare_identity=False,
        )
        out_parts.append(scrubbed_body + ending)
    return "".join(out_parts)


def _safe_disambiguated_key(
    base: str,
    existing: Dict[str, Any],
    *,
    schema_extensions_key: bool = False,
) -> str:
    candidate = base
    if schema_extensions_key and not _EXT_KEY_PATTERN.match(candidate):
        candidate = "redacted"
    if candidate not in existing:
        return candidate
    idx = 2
    while True:
        numbered = f"{candidate}_{idx}"
        if numbered not in existing:
            return numbered
        idx += 1


def _scrub_dict_key(
    key: str,
    existing: Dict[str, Any],
    *,
    identity: Optional[IdentityContext],
    counts: Dict[str, int],
    in_schema_object: bool,
    schema_extensions_top_level: bool = False,
) -> str:
    """Scrub an unsafe JSON dict key while preserving fixed schema keys and uniqueness."""
    is_fixed_schema_key = in_schema_object and key in _SCHEMA_STRUCTURAL_KEYS
    issues = _scan_string_rules(
        key, identity=identity, skip_bare_identity=is_fixed_schema_key
    )
    if not issues:
        return key
    _bump(counts, "keys")
    if schema_extensions_top_level:
        base = "redacted"
        if _scan_string_rules(base, identity=identity, skip_bare_identity=False):
            base = "ext"
        return _safe_disambiguated_key(base, existing, schema_extensions_key=True)
    scrubbed = _scrub_string(
        key,
        identity=identity,
        counts=counts,
        skip_bare_identity=is_fixed_schema_key,
    )
    if not scrubbed or _scan_string_rules(
        scrubbed, identity=identity, skip_bare_identity=is_fixed_schema_key
    ):
        scrubbed = REDACTED
    return _safe_disambiguated_key(scrubbed, existing, schema_extensions_key=False)


def _scrub_json_tree(
    obj: Any,
    *,
    identity: Optional[IdentityContext],
    config: Optional[Dict[str, Any]],
    norm_cfg: Dict[str, Any],
    counts: Dict[str, int],
    parent_key: Optional[str] = None,
    in_schema_object: bool = False,
    schema_extensions_top_level: bool = False,
    skip_git_remote_url: bool = False,
) -> Any:
    """Recursively scrub strings, secret-key values, and unsafe dict keys across JSON data."""
    if isinstance(obj, str):
        skip_bare = _is_scrub_skip_key(
            parent_key, None, in_schema_object=in_schema_object
        )
        return _scrub_string(
            obj,
            identity=identity,
            counts=counts,
            skip_bare_identity=skip_bare,
        )

    if isinstance(obj, (list, tuple)):
        return [
            _scrub_json_tree(
                item,
                identity=identity,
                config=config,
                norm_cfg=norm_cfg,
                counts=counts,
                parent_key=parent_key,
                in_schema_object=in_schema_object,
                schema_extensions_top_level=False,
                skip_git_remote_url=False,
            )
            for item in obj
        ]

    if isinstance(obj, dict):
        out: Dict[Any, Any] = {}
        for k, v in obj.items():
            if not isinstance(k, str):
                out[k] = _scrub_json_tree(
                    v,
                    identity=identity,
                    config=config,
                    norm_cfg=norm_cfg,
                    counts=counts,
                    parent_key=None,
                    in_schema_object=False,
                )
                continue

            new_k = _scrub_dict_key(
                k,
                {**dict.fromkeys(kk for kk in obj if isinstance(kk, str)), **out},
                identity=identity,
                counts=counts,
                in_schema_object=in_schema_object,
                schema_extensions_top_level=schema_extensions_top_level,
            )

            # Enforce union-normalized secret-key value redaction.
            if _is_bundle_secret_key(k, config) or _is_bundle_secret_key(new_k, config):
                if (
                    v is None
                    or (isinstance(v, str) and v in _REDACTION_MARKERS)
                    or _is_safe_redacted_value(v)
                ):
                    out[new_k] = v
                elif in_schema_object and isinstance(v, dict) and "representation" in v:
                    out[new_k] = {"representation": "redacted"}
                    _bump(counts, "secret_keys")
                else:
                    out[new_k] = "[REDACTED]"
                    _bump(counts, "secret_keys")
                continue

            # Preserve validated git.remote_url object untouched by generic value pass.
            if skip_git_remote_url and parent_key == "git" and k == "remote_url":
                out[new_k] = v
                continue

            child_in_schema = in_schema_object and (k not in _FREEFORM_DICT_KEYS)
            child_ext_top = in_schema_object and (k == "extensions")

            if isinstance(v, str):
                skip_bare = _is_scrub_skip_key(
                    k, parent_key, in_schema_object=in_schema_object
                )
                out[new_k] = _scrub_string(
                    v,
                    identity=identity,
                    counts=counts,
                    skip_bare_identity=skip_bare,
                )
            else:
                out[new_k] = _scrub_json_tree(
                    v,
                    identity=identity,
                    config=config,
                    norm_cfg=norm_cfg,
                    counts=counts,
                    parent_key=k,
                    in_schema_object=child_in_schema,
                    schema_extensions_top_level=child_ext_top,
                    skip_git_remote_url=skip_git_remote_url and (k == "git"),
                )
        return out

    return obj


def _tuples_to_lists(obj: Any, _seen: Optional[Dict[int, Any]] = None) -> Any:
    """Convert tuple containers to lists so `_redact_any` traverses them like JSON arrays."""
    if not isinstance(obj, (dict, list, tuple)):
        return obj
    seen = {} if _seen is None else _seen
    oid = id(obj)
    if oid in seen:
        return seen[oid]
    if isinstance(obj, (list, tuple)):
        out_list: List[Any] = []
        seen[oid] = out_list
        out_list.extend(_tuples_to_lists(item, seen) for item in obj)
        return out_list
    out_dict: Dict[Any, Any] = {}
    seen[oid] = out_dict
    for k, v in obj.items():
        out_dict[k] = _tuples_to_lists(v, seen)
    return out_dict


def _redact_freeform_object(
    obj: Any,
    *,
    identity: Optional[IdentityContext],
    config: Optional[Dict[str, Any]],
    norm_cfg: Dict[str, Any],
    counts: Dict[str, int],
    in_schema_object: bool = False,
    schema_extensions_top_level: bool = False,
) -> Any:
    """Apply bundle-normalized `_redact_any` plus key and string scrubbing."""
    redacted = _redact_any(_tuples_to_lists(obj), norm_cfg)
    return _scrub_json_tree(
        redacted,
        identity=identity,
        config=config,
        norm_cfg=norm_cfg,
        counts=counts,
        in_schema_object=in_schema_object,
        schema_extensions_top_level=schema_extensions_top_level,
    )


def redact_manifest_for_bundle(
    manifest: Dict[str, Any],
    *,
    identity: Optional[IdentityContext] = None,
    config: Optional[Dict[str, Any]] = None,
) -> Tuple[Dict[str, Any], Dict[str, int]]:
    """Return a deep-copied, schema-valid, share-safe manifest and counts by category.

    Does not mutate `manifest`. Preserves non-identifying scientific provenance
    fields while enforcing all structural, environment, git remote, path,
    token, secret-key, and identity redaction rules checked by
    ``pubrun.bundle.share_safety.check_manifest_share_safe``.
    """
    out = copy.deepcopy(manifest)
    norm_cfg = _normalize_bundle_config(config)
    counts: Dict[str, int] = {}

    if not isinstance(out, dict):
        return out, counts

    # 1. Host
    host = out.get("host")
    if isinstance(host, dict) and host.get("hostname") is not None:
        if host["hostname"] != REDACTED:
            host["hostname"] = REDACTED
            _bump(counts, "structural")

    # 2. Process user identity (schema-valid redacted_value + null uid/gid)
    process = out.get("process")
    if isinstance(process, dict):
        user = process.get("user")
        if isinstance(user, dict):
            if "username" in user and user["username"] is not None:
                if not _is_safe_redacted_value(user["username"]):
                    user["username"] = {"representation": "redacted"}
                    _bump(counts, "structural")
            for id_field in ("uid", "gid"):
                if id_field in user and user[id_field] is not None:
                    user[id_field] = None
                    _bump(counts, "structural")

    # 3. Python runtime paths
    py_info = out.get("python")
    if isinstance(py_info, dict):
        for field in ("executable", "prefix", "base_prefix", "virtual_env"):
            if py_info.get(field) is not None and py_info[field] != REDACTED:
                py_info[field] = REDACTED
                _bump(counts, "structural")
        if isinstance(py_info.get("sys_path"), list):
            new_sys_path: List[Any] = []
            for entry in py_info["sys_path"]:
                if entry is not None:
                    if entry != REDACTED:
                        _bump(counts, "structural")
                    new_sys_path.append(REDACTED)
                else:
                    new_sys_path.append(None)
            py_info["sys_path"] = new_sys_path

    # 4. Capture directories
    capture = out.get("capture")
    if isinstance(capture, dict):
        for field in ("output_base_dir", "run_dir"):
            if capture.get(field) is not None and capture[field] != REDACTED:
                capture[field] = REDACTED
                _bump(counts, "structural")

    # 5. Invocation
    invocation = out.get("invocation")
    if isinstance(invocation, dict):
        wd = invocation.get("working_directory")
        if isinstance(wd, dict):
            for field in ("path", "real_path"):
                if wd.get(field) is not None and wd[field] != REDACTED:
                    wd[field] = REDACTED
                    _bump(counts, "structural")
        if isinstance(invocation.get("argv"), list):
            redacted_argv = redact_argv(invocation["argv"], norm_cfg)
            invocation["argv"] = [
                _scrub_string(arg, identity=identity, counts=counts)
                for arg in redacted_argv
            ]
        for diag_field in ("command_line", "rerun_command", "inline_code"):
            if isinstance(invocation.get(diag_field), str):
                invocation[diag_field] = _redact_multiline_diagnostic(
                    invocation[diag_field],
                    identity=identity,
                    norm_cfg=norm_cfg,
                    counts=counts,
                )
        script = invocation.get("script")
        if isinstance(script, dict):
            for field in ("path", "real_path", "basename"):
                if isinstance(script.get(field), str):
                    script[field] = _scrub_string(
                        _redact_value_string_heuristics(script[field], norm_cfg),
                        identity=identity,
                        counts=counts,
                    )
        if isinstance(invocation.get("inputs"), list):
            for inp in invocation["inputs"]:
                if isinstance(inp, dict):
                    for field in ("path", "real_path"):
                        if isinstance(inp.get(field), str):
                            inp[field] = _scrub_string(
                                _redact_value_string_heuristics(inp[field], norm_cfg),
                                identity=identity,
                                counts=counts,
                            )
        executable = invocation.get("executable")
        if isinstance(executable, dict):
            for field in ("path", "real_path"):
                if executable.get(field) is not None and executable[field] != REDACTED:
                    executable[field] = REDACTED
                    _bump(counts, "structural")
            invoked_val = executable.get("invoked")
            if isinstance(invoked_val, str):
                if _is_absolute_local_path(invoked_val):
                    if invoked_val != REDACTED:
                        executable["invoked"] = REDACTED
                        _bump(counts, "structural")
                else:
                    executable["invoked"] = _scrub_string(
                        _redact_value_string_heuristics(invoked_val, norm_cfg),
                        identity=identity,
                        counts=counts,
                    )
            shebang_val = executable.get("shebang")
            if isinstance(shebang_val, str):
                executable["shebang"] = _scrub_string(
                    _redact_value_string_heuristics(shebang_val, norm_cfg),
                    identity=identity,
                    counts=counts,
                )
            container = executable.get("container")
            if isinstance(container, dict):
                if (
                    container.get("image_path") is not None
                    and container["image_path"] != REDACTED
                ):
                    container["image_path"] = REDACTED
                    _bump(counts, "structural")
                image_val = container.get("image")
                if isinstance(image_val, str):
                    if _is_absolute_local_path(image_val):
                        if image_val != REDACTED:
                            container["image"] = REDACTED
                            _bump(counts, "structural")
                    else:
                        container["image"] = _scrub_string(
                            _redact_value_string_heuristics(image_val, norm_cfg),
                            identity=identity,
                            counts=counts,
                        )

    # 6. Git
    git_info = out.get("git")
    if isinstance(git_info, dict):
        if git_info.get("repo_root") is not None and git_info["repo_root"] != REDACTED:
            git_info["repo_root"] = REDACTED
            _bump(counts, "structural")
        if "remote_url" in git_info and git_info["remote_url"] is not None:
            ru = git_info["remote_url"]
            if _is_safe_redacted_value(ru):
                pass
            elif _is_bundle_secret_key("remote_url", config) or _is_bundle_secret_key("value", config):
                git_info["remote_url"] = {"representation": "redacted"}
                _bump(counts, "git_remote")
            elif (
                isinstance(ru, dict)
                and ru.get("representation") == "plain"
                and isinstance(ru.get("value"), str)
                and _is_safe_git_remote_url_value(ru["value"], identity=identity)
            ):
                pass
            else:
                git_info["remote_url"] = {"representation": "redacted"}
                _bump(counts, "git_remote")

    # 7. meta_ref
    if out.get("meta_ref") is not None and out["meta_ref"] != REDACTED:
        out["meta_ref"] = REDACTED
        _bump(counts, "structural")

    # 8. Filesystem
    fs_info = out.get("filesystem")
    if isinstance(fs_info, dict):
        def _redact_fs(obj: Dict[str, Any]) -> None:
            for k, v in obj.items():
                if k in ("path", "mount_point") and v is not None:
                    if v != REDACTED:
                        obj[k] = REDACTED
                        _bump(counts, "structural")
                elif isinstance(v, dict):
                    _redact_fs(v)

        _redact_fs(fs_info)

    # 9. Config section
    cfg_sec = out.get("config")
    if isinstance(cfg_sec, dict):
        rcp = cfg_sec.get("resolved_config_path")
        if rcp is not None and rcp not in _SAFE_CONFIG_FILENAMES and rcp != REDACTED:
            cfg_sec["resolved_config_path"] = REDACTED
            _bump(counts, "structural")
        if cfg_sec.get("sources_path") is not None and cfg_sec["sources_path"] != REDACTED:
            cfg_sec["sources_path"] = REDACTED
            _bump(counts, "structural")
        if isinstance(cfg_sec.get("source_files"), list):
            for sf in cfg_sec["source_files"]:
                if isinstance(sf, dict) and sf.get("path") is not None and sf["path"] != REDACTED:
                    sf["path"] = REDACTED
                    _bump(counts, "structural")

    # 10. Console section
    console = out.get("console")
    if isinstance(console, dict):
        for stream_name in ("stdout", "stderr", "combined"):
            stream = console.get(stream_name)
            if isinstance(stream, dict):
                sp = stream.get("path")
                if sp is not None and sp not in _SAFE_CONSOLE_FILENAMES and sp != REDACTED:
                    stream["path"] = REDACTED
                    _bump(counts, "structural")

    # 11. Packages locations
    packages = out.get("packages")
    if isinstance(packages, dict) and isinstance(packages.get("records"), list):
        for rec in packages["records"]:
            if isinstance(rec, dict) and rec.get("location") is not None and rec["location"] != REDACTED:
                rec["location"] = REDACTED
                _bump(counts, "structural")

    # 12. Subprocesses
    subprocs = out.get("subprocesses")
    if isinstance(subprocs, list):
        for sp in subprocs:
            if not isinstance(sp, dict):
                continue
            if sp.get("cwd") is not None and sp["cwd"] != REDACTED:
                sp["cwd"] = REDACTED
                _bump(counts, "structural")
            if isinstance(sp.get("argv"), list):
                redacted_sp_argv = redact_argv(sp["argv"], norm_cfg)
                sp["argv"] = [
                    _scrub_string(arg, identity=identity, counts=counts)
                    for arg in redacted_sp_argv
                ]
            if isinstance(sp.get("resolved_executable"), str):
                sp["resolved_executable"] = _scrub_string(
                    _redact_value_string_heuristics(sp["resolved_executable"], norm_cfg),
                    identity=identity,
                    counts=counts,
                )
            if isinstance(sp.get("error"), str):
                sp["error"] = _redact_multiline_diagnostic(
                    sp["error"],
                    identity=identity,
                    norm_cfg=norm_cfg,
                    counts=counts,
                )

    # 13. Scheduler IDs
    scheduler = out.get("scheduler")
    if isinstance(scheduler, dict):
        for field in ("job_id", "array_job_id"):
            if scheduler.get(field) is not None and scheduler[field] != REDACTED:
                scheduler[field] = REDACTED
                _bump(counts, "structural")

    # 14. Environment variables
    env_sec = out.get("environment")
    if isinstance(env_sec, dict):
        env_vars = env_sec.get("variables")
        if isinstance(env_vars, list):
            for entry in env_vars:
                if not isinstance(entry, dict):
                    continue
                env_name = entry.get("name")
                val_obj = entry.get("value")
                if isinstance(env_name, str) and (
                    _is_bundle_secret_key(env_name, config)
                    or env_name.upper() in _IDENTIFYING_ENV_VARS
                ):
                    if not _is_safe_redacted_value(val_obj):
                        entry["value"] = {"representation": "redacted"}
                        _bump(counts, "environment")
                else:
                    if isinstance(val_obj, dict):
                        rep = val_obj.get("representation")
                        if (
                            rep == "plain"
                            and set(val_obj.keys()) <= _SAFE_REDACTED_VALUE_KEYS
                            and val_obj.get("hash") is None
                            and val_obj.get("hash_value") is None
                            and val_obj.get("hash_algorithm") is None
                        ):
                            raw_val = val_obj.get("value")
                            if isinstance(raw_val, str):
                                heur = _redact_value_string_heuristics(raw_val, norm_cfg)
                                if heur != raw_val:
                                    _bump(counts, "environment")
                                val_obj["value"] = _scrub_string(
                                    heur, identity=identity, counts=counts
                                )
                        elif rep == "hashed" or not _is_safe_redacted_value(val_obj):
                            entry["value"] = {"representation": "redacted"}
                            _bump(counts, "environment")
                    elif val_obj is not None:
                        entry["value"] = {"representation": "redacted"}
                        _bump(counts, "environment")
        elif isinstance(env_vars, dict):
            for env_name, val_obj in list(env_vars.items()):
                if isinstance(env_name, str) and (
                    _is_bundle_secret_key(env_name, config)
                    or env_name.upper() in _IDENTIFYING_ENV_VARS
                ):
                    if not _is_safe_redacted_value(val_obj):
                        env_vars[env_name] = {"representation": "redacted"}
                        _bump(counts, "environment")
                else:
                    if isinstance(val_obj, str):
                        heur = _redact_value_string_heuristics(val_obj, norm_cfg)
                        if heur != val_obj:
                            _bump(counts, "environment")
                        env_vars[env_name] = _scrub_string(
                            heur, identity=identity, counts=counts
                        )
                    elif isinstance(val_obj, dict):
                        rep = val_obj.get("representation")
                        if (
                            rep == "plain"
                            and isinstance(val_obj.get("value"), str)
                            and set(val_obj.keys()) <= _SAFE_REDACTED_VALUE_KEYS
                            and val_obj.get("hash") is None
                            and val_obj.get("hash_value") is None
                            and val_obj.get("hash_algorithm") is None
                        ):
                            raw_val = val_obj["value"]
                            heur = _redact_value_string_heuristics(raw_val, norm_cfg)
                            if heur != raw_val:
                                _bump(counts, "environment")
                            val_obj["value"] = _scrub_string(
                                heur, identity=identity, counts=counts
                            )
                        elif rep == "hashed" or not _is_safe_redacted_value(val_obj):
                            env_vars[env_name] = {"representation": "redacted"}
                            _bump(counts, "environment")
                    elif val_obj is not None:
                        env_vars[env_name] = {"representation": "redacted"}
                        _bump(counts, "environment")

    # 15. Data files provenance (note `realpath` has no underscore in schema)
    data_files = out.get("data_files")
    if isinstance(data_files, dict):
        for bucket in ("inputs", "outputs", "mixed"):
            records = data_files.get(bucket)
            if not isinstance(records, list):
                continue
            for rec in records:
                if not isinstance(rec, dict):
                    continue
                for field in (
                    "path",
                    "realpath",
                    "symlink_target",
                    "label",
                    "hash_status_detail",
                ):
                    if isinstance(rec.get(field), str):
                        rec[field] = _scrub_string(
                            _redact_value_string_heuristics(rec[field], norm_cfg),
                            identity=identity,
                            counts=counts,
                        )
                for free_field in (
                    "metadata",
                    "change_details",
                    "access_observations",
                    "hash_stats",
                ):
                    if isinstance(rec.get(free_field), dict):
                        rec[free_field] = _redact_freeform_object(
                            rec[free_field],
                            identity=identity,
                            config=config,
                            norm_cfg=norm_cfg,
                            counts=counts,
                        )

    # 16. Artifacts
    artifacts = out.get("artifacts")
    if isinstance(artifacts, list):
        for art in artifacts:
            if not isinstance(art, dict):
                continue
            for field in ("path", "label"):
                if isinstance(art.get(field), str):
                    art[field] = _scrub_string(
                        _redact_value_string_heuristics(art[field], norm_cfg),
                        identity=identity,
                        counts=counts,
                    )

    # 17. Errors and signals
    errors_sec = out.get("errors")
    if isinstance(errors_sec, dict) and isinstance(errors_sec.get("records"), list):
        for err in errors_sec["records"]:
            if not isinstance(err, dict):
                continue
            for field in ("message", "traceback"):
                if isinstance(err.get(field), str):
                    err[field] = _redact_multiline_diagnostic(
                        err[field],
                        identity=identity,
                        norm_cfg=norm_cfg,
                        counts=counts,
                    )

    signals_sec = out.get("signals")
    if isinstance(signals_sec, dict) and isinstance(signals_sec.get("exit_exception"), str):
        signals_sec["exit_exception"] = _redact_multiline_diagnostic(
            signals_sec["exit_exception"],
            identity=identity,
            norm_cfg=norm_cfg,
            counts=counts,
        )

    # 18. Free-form / semi-structured sections (pubrun_imports and extensions)
    if isinstance(out.get("pubrun_imports"), dict):
        out["pubrun_imports"] = _redact_freeform_object(
            out["pubrun_imports"],
            identity=identity,
            config=config,
            norm_cfg=norm_cfg,
            counts=counts,
            in_schema_object=True,
        )
    if isinstance(out.get("extensions"), dict):
        out["extensions"] = _redact_freeform_object(
            out["extensions"],
            identity=identity,
            config=config,
            norm_cfg=norm_cfg,
            counts=counts,
            in_schema_object=False,
            schema_extensions_top_level=True,
        )
    det_sec = out.get("determinism")
    if isinstance(det_sec, dict) and isinstance(det_sec.get("registered_seeds"), list):
        new_seeds: List[Any] = []
        for entry in det_sec["registered_seeds"]:
            if isinstance(entry, dict):
                entry_copy = dict(entry)
                seed_name = entry_copy.get("name")
                if isinstance(seed_name, str):
                    entry_copy["name"] = _redact_freeform_object(
                        seed_name,
                        identity=identity,
                        config=config,
                        norm_cfg=norm_cfg,
                        counts=counts,
                        in_schema_object=False,
                    )
                if isinstance(seed_name, str) and _is_bundle_secret_key(seed_name, config):
                    raw_val = entry_copy.get("value")
                    if (
                        raw_val is not None
                        and not (isinstance(raw_val, str) and raw_val in _REDACTION_MARKERS)
                        and not _is_safe_redacted_value(raw_val)
                    ):
                        entry_copy["value"] = REDACTED
                        _bump(counts, "secret_key")
                elif "value" in entry_copy:
                    entry_copy["value"] = _redact_freeform_object(
                        entry_copy["value"],
                        identity=identity,
                        config=config,
                        norm_cfg=norm_cfg,
                        counts=counts,
                        in_schema_object=False,
                    )
                for ek in list(entry_copy.keys()):
                    if ek not in ("name", "value"):
                        entry_copy[ek] = _redact_freeform_object(
                            entry_copy[ek],
                            identity=identity,
                            config=config,
                            norm_cfg=norm_cfg,
                            counts=counts,
                            in_schema_object=False,
                        )
                new_seeds.append(entry_copy)
            else:
                new_seeds.append(
                    _redact_freeform_object(
                        entry,
                        identity=identity,
                        config=config,
                        norm_cfg=norm_cfg,
                        counts=counts,
                        in_schema_object=False,
                    )
                )
        det_sec["registered_seeds"] = new_seeds

    # 19. Final belt-and-suspenders whole-manifest recursive scrub pass.
    scrubbed = _scrub_json_tree(
        out,
        identity=identity,
        config=config,
        norm_cfg=norm_cfg,
        counts=counts,
        in_schema_object=True,
        skip_git_remote_url=True,
    )
    if isinstance(scrubbed, dict):
        # Ensure bare-filename allowlisted fields never end up partially scrubbed.
        s_cfg = scrubbed.get("config")
        if isinstance(s_cfg, dict):
            s_rcp = s_cfg.get("resolved_config_path")
            if s_rcp is not None and s_rcp != REDACTED and s_rcp not in _SAFE_CONFIG_FILENAMES:
                s_cfg["resolved_config_path"] = REDACTED
        s_console = scrubbed.get("console")
        if isinstance(s_console, dict):
            for stream_name in ("stdout", "stderr", "combined"):
                s_stream = s_console.get(stream_name)
                if isinstance(s_stream, dict):
                    s_path = s_stream.get("path")
                    if s_path is not None and s_path != REDACTED and s_path not in _SAFE_CONSOLE_FILENAMES:
                        s_stream["path"] = REDACTED
    return scrubbed, counts


def redact_config_for_bundle(
    config_doc: Dict[str, Any],
    *,
    identity: Optional[IdentityContext] = None,
    config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Return a deep-copied, share-safe `config.resolved.json` dictionary."""
    out = copy.deepcopy(config_doc)
    norm_cfg = _normalize_bundle_config(config)
    counts: Dict[str, int] = {}

    if not isinstance(out, dict):
        return out

    core = out.get("core")
    if isinstance(core, dict):
        for field in ("output_dir", "meta_ref"):
            val = core.get(field)
            if val is not None and val != "":
                core[field] = REDACTED

    registry = out.get("registry")
    if isinstance(registry, dict):
        val = registry.get("state_dir")
        if val is not None and val != "":
            registry["state_dir"] = REDACTED

    report = out.get("report")
    if isinstance(report, dict) and isinstance(report.get("meta_ref_allowed_dirs"), list):
        report["meta_ref_allowed_dirs"] = [
            REDACTED if (item is not None and item != "") else item
            for item in report["meta_ref_allowed_dirs"]
        ]

    redacted = _redact_any(out, norm_cfg)
    scrubbed = _scrub_json_tree(
        redacted,
        identity=identity,
        config=config,
        norm_cfg=norm_cfg,
        counts=counts,
        in_schema_object=True,
    )
    return scrubbed if isinstance(scrubbed, dict) else {}


def redact_json_document_for_bundle(
    doc: Any,
    *,
    identity: Optional[IdentityContext] = None,
    config: Optional[Dict[str, Any]] = None,
    schema_document: bool = False,
) -> Any:
    """Return a deep-copied, share-safe generic JSON value (e.g. `reconciliation.json`)."""
    copied = copy.deepcopy(doc)
    norm_cfg = _normalize_bundle_config(config)
    counts: Dict[str, int] = {}
    return _redact_freeform_object(
        copied,
        identity=identity,
        config=config,
        norm_cfg=norm_cfg,
        counts=counts,
        in_schema_object=schema_document,
    )


def redact_events_jsonl_for_bundle(
    raw_jsonl: str,
    *,
    identity: Optional[IdentityContext] = None,
    config: Optional[Dict[str, Any]] = None,
) -> str:
    """Redact an `events.jsonl` stream and emit strict RFC 8259 JSONL (`allow_nan=False`).

    Raises ``ValueError`` on malformed JSON lines so callers fail closed.
    """
    from pubrun.writer import _sanitize_json_value

    out_lines: List[str] = []
    for raw_line in raw_jsonl.split("\n"):
        if raw_line.endswith("\r"):
            raw_line = raw_line[:-1]
        if not raw_line.strip():
            continue
        parsed = json.loads(raw_line)
        redacted = redact_json_document_for_bundle(
            parsed, identity=identity, config=config
        )
        sanitized = _sanitize_json_value(redacted)
        out_lines.append(json.dumps(sanitized, allow_nan=False))
    if not out_lines:
        return ""
    return "\n".join(out_lines) + "\n"


def redact_text_for_bundle(
    raw_text: str,
    *,
    identity: Optional[IdentityContext] = None,
    config: Optional[Dict[str, Any]] = None,
) -> str:
    """Redact Markdown, LaTeX, or console log text line-by-line for bundle export."""
    if not raw_text:
        return ""
    norm_cfg = _normalize_bundle_config(config)
    counts: Dict[str, int] = {}
    return _redact_multiline_diagnostic(
        raw_text,
        identity=identity,
        norm_cfg=norm_cfg,
        counts=counts,
    )
