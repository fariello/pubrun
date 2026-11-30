"""RO-Crate 1.1 JSON-LD metadata builder and structural graph validator.

Generates Research Object Crate (RO-Crate) 1.1 JSON-LD graphs strictly from
already-redacted run manifests and bundle file inventory entries, using Python
standard-library modules only.
"""
from __future__ import annotations

from datetime import datetime, timezone
import math
from pathlib import PurePosixPath
import re
from typing import Any, Dict, List, Mapping, Optional, Sequence, Set, Tuple, Union

ROCRATE_CONTEXT = "https://w3id.org/ro/crate/1.1/context"
ROCRATE_SPEC_ID = "https://w3id.org/ro/crate/1.1"
PUBRUN_REPOSITORY_URL = "https://github.com/fariello/pubrun"

_EXTERNAL_URI_PREFIXES: Tuple[str, ...] = ("http://", "https://", "urn:")
_SAFE_ID_RE = re.compile(r"[^A-Za-z0-9._-]+")
_WINDOWS_DRIVE_PREFIX_RE = re.compile(r"^[A-Za-z]:")

_ACTION_STATUS_MAP: Dict[str, str] = {
    "completed": "https://schema.org/CompletedActionStatus",
    "failed": "https://schema.org/FailedActionStatus",
    "crashed": "https://schema.org/FailedActionStatus",
    "interrupted": "https://schema.org/FailedActionStatus",
    "running": "https://schema.org/ActiveActionStatus",
    "partial": "https://schema.org/PotentialActionStatus",
    "unknown": "https://schema.org/PotentialActionStatus",
    "ghost": "https://schema.org/PotentialActionStatus",
}
_DEFAULT_ACTION_STATUS = "https://schema.org/PotentialActionStatus"

_MEDIA_TYPE_BY_SUFFIX: Dict[str, str] = {
    ".json": "application/json",
    ".jsonl": "application/x-ndjson",
    ".md": "text/markdown",
    ".tex": "application/x-tex",
    ".log": "text/plain",
    ".txt": "text/plain",
}


def _sanitize_run_id_fragment(raw: Any) -> str:
    """Return a safe POSIX/URI fragment identifier derived from a run ID."""
    text = str(raw).strip() if raw is not None else ""
    cleaned = _SAFE_ID_RE.sub("_", text).strip("._-")
    if not cleaned or cleaned in (".", ".."):
        return "run"
    return cleaned[:80]


def _format_utc_timestamp(value: Any) -> Optional[str]:
    """Convert a finite non-bool epoch number to ISO-8601 UTC ``YYYY-MM-DDTHH:MM:SSZ``."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if not math.isfinite(value):
        return None
    try:
        dt = datetime.fromtimestamp(float(value), tz=timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _infer_media_type(path: str, explicit: Any = None) -> str:
    if isinstance(explicit, str) and explicit.strip():
        return explicit.strip()
    suffix = PurePosixPath(path).suffix.lower()
    return _MEDIA_TYPE_BY_SUFFIX.get(suffix, "application/octet-stream")


def _extract_sha256(record: Mapping[str, Any]) -> Optional[str]:
    """Extract a SHA-256 hex digest from a data-file or artifact record."""
    direct = record.get("sha256")
    if isinstance(direct, str) and direct.strip():
        return direct.strip()
    for nested_key in ("digest", "hash"):
        nested = record.get(nested_key)
        if isinstance(nested, Mapping):
            algo = nested.get("algorithm")
            val = nested.get("value")
            if (
                isinstance(algo, str)
                and algo.strip().lower() == "sha256"
                and isinstance(val, str)
                and val.strip()
            ):
                return val.strip()
    return None


_UNSAFE_CONTEXTUAL_NAMES: Tuple[str, ...] = (
    "",
    ".",
    "..",
    "<redacted>",
    "[REDACTED]",
)


def _safe_basename_from_normalized_path(norm: str) -> Optional[str]:
    """Extract a safe basename from a slash-normalized path, or return None."""
    stripped = norm.rstrip("/")
    if not stripped:
        return None
    raw_last = stripped.rsplit("/", 1)[-1]
    if _WINDOWS_DRIVE_PREFIX_RE.match(raw_last):
        raw_last = _WINDOWS_DRIVE_PREFIX_RE.sub("", raw_last).lstrip("/\\")
    if raw_last in _UNSAFE_CONTEXTUAL_NAMES:
        return None
    basename = PurePosixPath(norm).name
    if _WINDOWS_DRIVE_PREFIX_RE.match(basename):
        basename = _WINDOWS_DRIVE_PREFIX_RE.sub("", basename).lstrip("/\\")
    if basename in _UNSAFE_CONTEXTUAL_NAMES:
        return None
    return basename


def _safe_contextual_file_name(record: Mapping[str, Any], fallback: str) -> str:
    """Derive a cross-platform safe basename or sanitized label without host paths."""
    raw_path = record.get("path")
    if isinstance(raw_path, str) and raw_path.strip():
        normalized = raw_path.strip().replace("\\", "/")
        basename = _safe_basename_from_normalized_path(normalized)
        if basename is not None:
            return basename
    raw_label = record.get("label")
    if isinstance(raw_label, str) and raw_label.strip():
        label_norm = raw_label.strip().replace("\\", "/")
        if "/" in label_norm:
            label_base = _safe_basename_from_normalized_path(label_norm)
            if label_base is not None:
                return label_base
            return fallback
        cleaned_label = label_norm
        if _WINDOWS_DRIVE_PREFIX_RE.match(cleaned_label):
            cleaned_label = _WINDOWS_DRIVE_PREFIX_RE.sub("", cleaned_label).lstrip("/\\")
        if cleaned_label in _UNSAFE_CONTEXTUAL_NAMES:
            return fallback
        return cleaned_label
    return fallback


def _extract_nonneg_int_str(value: Any) -> Optional[str]:
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return str(value)
    return None


def _normalize_redacted_runs(
    bundle_manifest: Mapping[str, Any],
    redacted_manifests: Union[
        Mapping[str, Mapping[str, Any]],
        Sequence[Tuple[str, Mapping[str, Any]]],
        Sequence[Mapping[str, Any]],
    ],
) -> List[Tuple[str, Mapping[str, Any]]]:
    """Normalize caller-supplied redacted manifests to ``[(safe_run_id, manifest), ...]``."""
    raw_pairs: List[Tuple[str, Mapping[str, Any]]] = []
    if isinstance(redacted_manifests, Mapping):
        for run_key, manifest in redacted_manifests.items():
            if isinstance(manifest, Mapping):
                raw_pairs.append((_sanitize_run_id_fragment(run_key), manifest))
    else:
        bm_runs = bundle_manifest.get("runs")
        bm_run_list = bm_runs if isinstance(bm_runs, list) else []
        for idx, item in enumerate(redacted_manifests):
            if (
                isinstance(item, tuple)
                and len(item) == 2
                and isinstance(item[0], str)
                and isinstance(item[1], Mapping)
            ):
                raw_pairs.append((_sanitize_run_id_fragment(item[0]), item[1]))
            elif isinstance(item, Mapping):
                candidate_id: Any = None
                if idx < len(bm_run_list) and isinstance(bm_run_list[idx], Mapping):
                    archive_dir = bm_run_list[idx].get("archive_dir")
                    if isinstance(archive_dir, str) and archive_dir.startswith("runs/"):
                        candidate_id = archive_dir.split("/", 1)[1]
                    else:
                        candidate_id = bm_run_list[idx].get("run_id")
                if not candidate_id:
                    run_sec = item.get("run")
                    if isinstance(run_sec, Mapping):
                        candidate_id = run_sec.get("run_id")
                raw_pairs.append((_sanitize_run_id_fragment(candidate_id or f"run-{idx + 1}"), item))

    # Guarantee unique safe_run_id values across runs.
    seen: Set[str] = set()
    deduped: List[Tuple[str, Mapping[str, Any]]] = []
    for base_id, manifest in raw_pairs:
        candidate = base_id
        suffix = 2
        while candidate in seen:
            candidate = f"{base_id}-{suffix}"
            suffix += 1
        seen.add(candidate)
        deduped.append((candidate, manifest))
    return deduped


def _map_action_status(manifest: Mapping[str, Any]) -> str:
    status_sec = manifest.get("status")
    if isinstance(status_sec, Mapping):
        outcome = status_sec.get("outcome")
        if isinstance(outcome, str):
            return _ACTION_STATUS_MAP.get(outcome.strip().lower(), _DEFAULT_ACTION_STATUS)
    return _DEFAULT_ACTION_STATUS


def build_rocrate_metadata(
    bundle_manifest: Mapping[str, Any],
    redacted_manifests: Union[
        Mapping[str, Mapping[str, Any]],
        Sequence[Tuple[str, Mapping[str, Any]]],
        Sequence[Mapping[str, Any]],
    ],
    file_entries: Sequence[Mapping[str, Any]],
    *,
    created_at_utc: Union[int, float, str],
    bundle_name: Optional[str] = None,
    license_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Build a conforming RO-Crate 1.1 JSON-LD metadata document.

    Inputs must already be redacted. Accesses ``pubrun.__version__`` lazily so
    importing this module triggers zero eager package boot side effects.
    """
    import pubrun

    pubrun_version = str(pubrun.__version__)
    runs = _normalize_redacted_runs(bundle_manifest, redacted_manifests)

    if isinstance(created_at_utc, str) and created_at_utc.strip():
        date_published = created_at_utc.strip()
    else:
        formatted = _format_utc_timestamp(created_at_utc)
        if formatted is None:
            raise ValueError("created_at_utc must be a finite epoch timestamp or ISO-8601 UTC string")
        date_published = formatted

    # Normalize bundled File data entities (excluding ro-crate-metadata.json).
    file_nodes: List[Dict[str, Any]] = []
    seen_file_ids: Set[str] = set()
    bundled_paths: List[str] = []
    for entry in file_entries:
        if not isinstance(entry, Mapping):
            continue
        raw_path = entry.get("path")
        if not isinstance(raw_path, str):
            continue
        posix_path = raw_path.strip().replace("\\", "/")
        if not posix_path or posix_path == "ro-crate-metadata.json" or posix_path in seen_file_ids:
            continue
        seen_file_ids.add(posix_path)
        bundled_paths.append(posix_path)

        file_node: Dict[str, Any] = {
            "@id": posix_path,
            "@type": "File",
            "name": PurePosixPath(posix_path).name or posix_path,
            "encodingFormat": _infer_media_type(posix_path, entry.get("media_type")),
            "contentSize": _extract_nonneg_int_str(entry.get("size_bytes")) or "0",
        }
        digest = _extract_sha256(entry)
        if digest is not None:
            file_node["sha256"] = digest
        file_nodes.append(file_node)

    # Default bundle name matches single-run vs multi-run convention.
    if isinstance(bundle_name, str) and bundle_name.strip():
        resolved_name = bundle_name.strip()
    elif len(runs) == 1:
        resolved_name = f"pubrun provenance bundle ({runs[0][0]})"
    else:
        resolved_name = f"pubrun provenance bundle ({len(runs)} runs)"

    root_entity: Dict[str, Any] = {
        "@id": "./",
        "@type": "Dataset",
        "name": resolved_name,
        "description": (
            "Self-contained, share-safe execution provenance bundle generated by pubrun."
        ),
        "datePublished": date_published,
        "hasPart": [{"@id": p} for p in bundled_paths],
    }

    if runs:
        root_entity["mentions"] = [{"@id": f"#run-{safe_run_id}"} for safe_run_id, _ in runs]

    if isinstance(license_id, str) and license_id.strip():
        lic = license_id.strip()
        if lic.startswith(("http://", "https://")):
            root_entity["license"] = {"@id": lic}
        else:
            root_entity["license"] = lic

    metadata_descriptor: Dict[str, Any] = {
        "@id": "ro-crate-metadata.json",
        "@type": "CreativeWork",
        "conformsTo": {"@id": ROCRATE_SPEC_ID},
        "about": {"@id": "./"},
    }

    pubrun_software: Dict[str, Any] = {
        "@id": "#pubrun-software",
        "@type": "SoftwareApplication",
        "name": "pubrun",
        "version": pubrun_version,
        "url": PUBRUN_REPOSITORY_URL,
    }

    graph: List[Dict[str, Any]] = [
        metadata_descriptor,
        root_entity,
        *file_nodes,
        pubrun_software,
    ]
    used_ids: Set[str] = {node["@id"] for node in graph}

    for safe_run_id, manifest in runs:
        action_id = f"#run-{safe_run_id}"
        instruments: List[Dict[str, str]] = [{"@id": "#pubrun-software"}]

        # Optional per-run Python runtime entity.
        py_sec = manifest.get("python")
        if isinstance(py_sec, Mapping):
            py_version = py_sec.get("version")
            if isinstance(py_version, str) and py_version.strip():
                py_id = f"#python-{safe_run_id}"
                py_impl = py_sec.get("implementation")
                py_name = (
                    py_impl.strip()
                    if isinstance(py_impl, str) and py_impl.strip()
                    else "Python"
                )
                if py_id not in used_ids:
                    used_ids.add(py_id)
                    graph.append(
                        {
                            "@id": py_id,
                            "@type": "SoftwareApplication",
                            "name": py_name,
                            "version": py_version.strip(),
                        }
                    )
                instruments.append({"@id": py_id})

        # Optional per-run Git repository entity.
        git_sec = manifest.get("git")
        if isinstance(git_sec, Mapping):
            git_commit = git_sec.get("commit")
            has_commit = isinstance(git_commit, str) and bool(git_commit.strip())
            remote_obj = git_sec.get("remote_url")
            plain_remote: Optional[str] = None
            if (
                isinstance(remote_obj, Mapping)
                and remote_obj.get("representation") == "plain"
                and isinstance(remote_obj.get("value"), str)
                and remote_obj["value"].strip()
            ):
                plain_remote = remote_obj["value"].strip()
            if has_commit or plain_remote is not None:
                git_id = f"#git-{safe_run_id}"
                git_node: Dict[str, Any] = {
                    "@id": git_id,
                    "@type": "SoftwareSourceCode",
                    "name": f"Git repository ({safe_run_id})",
                }
                if has_commit:
                    assert isinstance(git_commit, str)
                    commit_str = git_commit.strip()
                    git_node["version"] = commit_str
                    git_node["identifier"] = commit_str
                if plain_remote is not None:
                    git_node["codeRepository"] = plain_remote
                if git_id not in used_ids:
                    used_ids.add(git_id)
                    graph.append(git_node)
                instruments.append({"@id": git_id})

        # Contextual input, output, and mixed entities from data_files and artifacts.
        object_refs: List[Dict[str, str]] = []
        result_refs: List[Dict[str, str]] = []

        # Link this run's bundled files as CreateAction results.
        run_prefix = f"runs/{safe_run_id}/"
        for p in bundled_paths:
            if p.startswith(run_prefix):
                result_refs.append({"@id": p})

        bucket_counters: Dict[str, int] = {"input": 0, "output": 0, "io": 0}

        def _add_contextual_entity(bucket: str, record: Mapping[str, Any]) -> None:
            bucket_counters[bucket] += 1
            idx = bucket_counters[bucket]
            ent_id = f"#{bucket}-{safe_run_id}-{idx}"
            while ent_id in used_ids:
                bucket_counters[bucket] += 1
                idx = bucket_counters[bucket]
                ent_id = f"#{bucket}-{safe_run_id}-{idx}"
            used_ids.add(ent_id)

            ent_name = _safe_contextual_file_name(record, fallback=f"{bucket}-{idx}")
            ent_node: Dict[str, Any] = {
                "@id": ent_id,
                "@type": "File",
                "name": ent_name,
            }
            size_str = _extract_nonneg_int_str(record.get("size_bytes"))
            if size_str is not None:
                ent_node["contentSize"] = size_str
            sha256_val = _extract_sha256(record)
            if sha256_val is not None:
                ent_node["sha256"] = sha256_val
            graph.append(ent_node)

            if bucket == "input":
                object_refs.append({"@id": ent_id})
            elif bucket == "output":
                result_refs.append({"@id": ent_id})
            else:
                object_refs.append({"@id": ent_id})
                result_refs.append({"@id": ent_id})

        data_files = manifest.get("data_files")
        if isinstance(data_files, Mapping):
            for df_key, bucket in (("inputs", "input"), ("outputs", "output"), ("mixed", "io")):
                recs = data_files.get(df_key)
                if isinstance(recs, list):
                    for rec in recs:
                        if isinstance(rec, Mapping):
                            _add_contextual_entity(bucket, rec)

        artifacts = manifest.get("artifacts")
        if isinstance(artifacts, list):
            for art in artifacts:
                if not isinstance(art, Mapping):
                    continue
                role = art.get("role")
                role_lower = role.strip().lower() if isinstance(role, str) else ""
                if role_lower == "input":
                    bucket = "input"
                elif role_lower in ("mixed", "input_output"):
                    bucket = "io"
                else:
                    bucket = "output"
                _add_contextual_entity(bucket, art)

        action_node: Dict[str, Any] = {
            "@id": action_id,
            "@type": "CreateAction",
            "name": f"pubrun execution {safe_run_id}",
            "instrument": instruments,
            "actionStatus": _map_action_status(manifest),
        }

        timing = manifest.get("timing")
        if isinstance(timing, Mapping):
            start_iso = _format_utc_timestamp(timing.get("started_at_utc"))
            if start_iso is not None:
                action_node["startTime"] = start_iso
            end_iso = _format_utc_timestamp(timing.get("ended_at_utc"))
            if end_iso is not None:
                action_node["endTime"] = end_iso

        if object_refs:
            action_node["object"] = object_refs
        if result_refs:
            action_node["result"] = result_refs

        if action_id not in used_ids:
            used_ids.add(action_id)
            graph.append(action_node)

    return {
        "@context": ROCRATE_CONTEXT,
        "@graph": graph,
    }


def _has_type(node: Mapping[str, Any], expected_type: str) -> bool:
    raw = node.get("@type")
    if isinstance(raw, str):
        return raw == expected_type
    if isinstance(raw, list):
        return any(isinstance(t, str) and t == expected_type for t in raw)
    return False


def _is_valid_type_field(raw: Any) -> bool:
    if isinstance(raw, str):
        return bool(raw.strip())
    if isinstance(raw, list) and raw:
        return all(isinstance(item, str) and bool(item.strip()) for item in raw)
    return False


def _is_external_uri(ref: str) -> bool:
    return ref.startswith(_EXTERNAL_URI_PREFIXES)


def _collect_nested_id_refs(
    value: Any,
    *,
    owner_id: str,
    location: str,
    refs: List[Tuple[str, Any]],
) -> None:
    """Collect all nested ``{"@id": ...}`` reference targets inside a graph entity."""
    if isinstance(value, Mapping):
        if "@id" in value:
            refs.append((location, value["@id"]))
        for k, v in value.items():
            if k == "@id":
                continue
            _collect_nested_id_refs(v, owner_id=owner_id, location=f"{location}.{k}", refs=refs)
    elif isinstance(value, list):
        for idx, item in enumerate(value):
            _collect_nested_id_refs(
                item, owner_id=owner_id, location=f"{location}[{idx}]", refs=refs
            )


def _extract_has_part_ids(root_node: Mapping[str, Any]) -> Set[str]:
    has_part = root_node.get("hasPart")
    ids: Set[str] = set()
    if isinstance(has_part, Mapping):
        ref = has_part.get("@id")
        if isinstance(ref, str) and ref:
            ids.add(ref)
    elif isinstance(has_part, list):
        for item in has_part:
            if isinstance(item, Mapping):
                ref = item.get("@id")
                if isinstance(ref, str) and ref:
                    ids.add(ref)
    return ids


def validate_rocrate_graph(
    doc: Dict[str, Any],
    *,
    expected_files: Optional[Sequence[str]] = None,
) -> Tuple[bool, List[str]]:
    """Validate an RO-Crate 1.1 JSON-LD document's structure and internal links."""
    errors: List[str] = []
    if not isinstance(doc, Mapping):
        return False, ["RO-Crate metadata must be a JSON object"]

    if doc.get("@context") != ROCRATE_CONTEXT:
        errors.append(f'RO-Crate @context must equal "{ROCRATE_CONTEXT}"')

    graph = doc.get("@graph")
    if not isinstance(graph, list) or len(graph) == 0:
        errors.append("RO-Crate @graph must be a non-empty list")
        return False, errors

    nodes_by_id: Dict[str, Mapping[str, Any]] = {}
    for idx, node in enumerate(graph):
        if not isinstance(node, Mapping):
            errors.append(f"RO-Crate @graph[{idx}] must be a JSON object")
            continue
        node_id = node.get("@id")
        if not isinstance(node_id, str) or not node_id.strip():
            errors.append(f"RO-Crate @graph[{idx}] must have a non-empty string @id")
            continue
        if not _is_valid_type_field(node.get("@type")):
            errors.append(f"RO-Crate entity {node_id!r} must have a non-empty @type")
        if node_id in nodes_by_id:
            errors.append(f"Duplicate RO-Crate @id: {node_id!r}")
        else:
            nodes_by_id[node_id] = node

    # Metadata Descriptor check.
    descriptor = nodes_by_id.get("ro-crate-metadata.json")
    if descriptor is None:
        errors.append('Missing RO-Crate Metadata Descriptor entity ("ro-crate-metadata.json")')
    else:
        if not _has_type(descriptor, "CreativeWork"):
            errors.append('RO-Crate Metadata Descriptor must have @type "CreativeWork"')
        conforms_to = descriptor.get("conformsTo")
        conforms_ok = False
        if isinstance(conforms_to, Mapping) and conforms_to.get("@id") == ROCRATE_SPEC_ID:
            conforms_ok = True
        elif isinstance(conforms_to, list):
            conforms_ok = any(
                isinstance(item, Mapping) and item.get("@id") == ROCRATE_SPEC_ID
                for item in conforms_to
            )
        if not conforms_ok:
            errors.append(
                f'RO-Crate Metadata Descriptor conformsTo must reference "{ROCRATE_SPEC_ID}"'
            )
        about = descriptor.get("about")
        if not (isinstance(about, Mapping) and about.get("@id") == "./"):
            errors.append('RO-Crate Metadata Descriptor about must reference {"@id": "./"}')

    # Root Data Entity check.
    root_node = nodes_by_id.get("./")
    if root_node is None:
        errors.append('Missing RO-Crate Root Data Entity ("./")')
    elif not _has_type(root_node, "Dataset"):
        errors.append('RO-Crate Root Data Entity ("./") must have @type "Dataset"')

    # Internal referential integrity check across all graph entities.
    for node_id, node in nodes_by_id.items():
        refs: List[Tuple[str, Any]] = []
        for k, v in node.items():
            if k == "@id":
                continue
            _collect_nested_id_refs(v, owner_id=node_id, location=f"{node_id}.{k}", refs=refs)
        for loc, ref_val in refs:
            if not isinstance(ref_val, str) or not ref_val.strip():
                errors.append(f"RO-Crate reference at {loc} must have a non-empty string @id")
                continue
            if _is_external_uri(ref_val):
                continue
            if ref_val not in nodes_by_id:
                errors.append(f"Dangling internal RO-Crate @id reference {ref_val!r} at {loc}")

    # Expected bundled files coverage check.
    if expected_files is not None and root_node is not None:
        has_part_ids = _extract_has_part_ids(root_node)
        for expected in expected_files:
            if not isinstance(expected, str) or expected == "ro-crate-metadata.json":
                continue
            if expected not in has_part_ids:
                errors.append(
                    f"RO-Crate Root Data Entity hasPart is missing expected file {expected!r}"
                )
            file_node = nodes_by_id.get(expected)
            if file_node is None:
                errors.append(f"RO-Crate @graph is missing File entity for {expected!r}")
            elif not _has_type(file_node, "File"):
                errors.append(f"RO-Crate entity {expected!r} must have @type 'File'")

    return len(errors) == 0, errors
