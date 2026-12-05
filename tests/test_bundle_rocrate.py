"""Behavioral unit tests for pubrun.bundle.rocrate (IPD 53gar-sap13)."""
from __future__ import annotations

import copy
import math
from typing import Any, Dict, List, Optional

import pytest

from pubrun.bundle import (
    ROCRATE_CONTEXT,
    IdentityContext,
    build_rocrate_metadata,
    check_json_document_share_safe,
    redact_manifest_for_bundle,
    validate_rocrate_graph,
)


def _linux_home(user: str) -> str:
    return "/" + "home" + "/" + user


def _win_path(*parts: str) -> str:
    return "C:\\" + "\\".join(parts)


def _sample_redacted_manifest(
    run_id: str = "20261128_180000_ab12cd34",
    *,
    outcome: str = "completed",
    started_at: Any = 1732795200.0,
    ended_at: Any = 1732795260.0,
    git_remote: Any = None,
) -> Dict[str, Any]:
    if git_remote is None:
        git_remote = {
            "representation": "plain",
            "value": "https://github.com/org/science-repo.git",
        }
    return {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {"run_id": run_id},
        "timing": {
            "started_at_utc": started_at,
            "ended_at_utc": ended_at,
        },
        "status": {"outcome": outcome, "exit_code": 0},
        "python": {"version": "3.11.7", "implementation": "CPython"},
        "git": {
            "commit": "a" * 40,
            "remote_url": git_remote,
        },
        "data_files": {
            "inputs": [
                {
                    "path": "<redacted>/datasets/train.csv",
                    "size_bytes": 1024,
                    "sha256": "1" * 64,
                },
                {
                    "path": _win_path("Users", "alice", "data", "eval.parquet"),
                    "size_bytes": 2048,
                    "digest": {"algorithm": "sha256", "value": "2" * 64},
                },
            ],
            "outputs": [
                {
                    "path": "/srv/work/results/metrics.json",
                    "size_bytes": 512,
                    "sha256": "3" * 64,
                }
            ],
            "mixed": [
                {
                    "path": "<redacted>",
                    "label": "checkpoint_state.db",
                    "size_bytes": 4096,
                    "digest": {"algorithm": "sha256", "value": "4" * 64},
                }
            ],
        },
        "artifacts": [
            {
                "role": "output",
                "path": "/var/tmp/artifacts/model.pt",
                "size_bytes": 8192,
                "hash": {"algorithm": "sha256", "value": "5" * 64},
            },
            {
                "role": "input",
                "path": _win_path("data", "priors.yaml"),
                "size_bytes": 256,
                "hash": {"algorithm": "sha256", "value": "6" * 64},
            },
            {
                "role": "input_output",
                "path": "/scratch/cache/index.bin",
                "size_bytes": 128,
                "hash": {"algorithm": "sha256", "value": "7" * 64},
            },
        ],
    }


def _file_entries_for_runs(run_ids: List[str]) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = [
        {
            "path": "bundle_manifest.json",
            "sha256": "0" * 64,
            "size_bytes": 400,
            "media_type": "application/json",
        }
    ]
    for rid in run_ids:
        entries.extend(
            [
                {
                    "path": f"runs/{rid}/manifest.json",
                    "sha256": "a" * 64,
                    "size_bytes": 1200,
                    "media_type": "application/json",
                },
                {
                    "path": f"runs/{rid}/methods.md",
                    "sha256": "b" * 64,
                    "size_bytes": 320,
                    "media_type": "text/markdown",
                },
            ]
        )
    return entries


def _by_id(doc: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    return {node["@id"]: node for node in doc["@graph"]}


def test_single_run_rocrate_metadata_validates_and_links_all_entities() -> None:
    run_id = "20261128_180000_ab12cd34"
    manifest = _sample_redacted_manifest(run_id)
    file_entries = _file_entries_for_runs([run_id])
    bundle_manifest = {
        "schema_version": "1.0",
        "bundle_type": "pubrun-bundle",
        "runs": [{"run_id": run_id, "archive_dir": f"runs/{run_id}"}],
        "files": file_entries[1:],
    }

    doc = build_rocrate_metadata(
        bundle_manifest,
        [(run_id, manifest)],
        file_entries,
        created_at_utc=1732800000.0,
    )

    ok, errors = validate_rocrate_graph(
        doc, expected_files=[e["path"] for e in file_entries]
    )
    assert ok, errors
    assert doc["@context"] == ROCRATE_CONTEXT

    nodes = _by_id(doc)
    assert nodes["ro-crate-metadata.json"]["@type"] == "CreativeWork"
    assert nodes["ro-crate-metadata.json"]["conformsTo"] == {
        "@id": "https://w3id.org/ro/crate/1.1"
    }
    assert nodes["ro-crate-metadata.json"]["about"] == {"@id": "./"}

    root = nodes["./"]
    assert root["@type"] == "Dataset"
    assert root["name"] == f"pubrun provenance bundle ({run_id})"
    assert root["datePublished"] == "2024-11-28T13:20:00Z"
    assert "license" not in root

    has_part_ids = {ref["@id"] for ref in root["hasPart"]}
    assert has_part_ids == {
        "bundle_manifest.json",
        f"runs/{run_id}/manifest.json",
        f"runs/{run_id}/methods.md",
    }
    assert root["mentions"] == [{"@id": f"#run-{run_id}"}]

    # SoftwareApplication + SoftwareSourceCode linked from CreateAction.
    assert nodes["#pubrun-software"]["@type"] == "SoftwareApplication"
    assert nodes["#pubrun-software"]["url"] == "https://github.com/fariello/pubrun"
    assert nodes[f"#python-{run_id}"]["@type"] == "SoftwareApplication"
    assert nodes[f"#python-{run_id}"]["version"] == "3.11.7"
    assert nodes[f"#git-{run_id}"]["@type"] == "SoftwareSourceCode"
    assert nodes[f"#git-{run_id}"]["version"] == "a" * 40
    assert nodes[f"#git-{run_id}"]["identifier"] == "a" * 40
    assert (
        nodes[f"#git-{run_id}"]["codeRepository"]
        == "https://github.com/org/science-repo.git"
    )

    action = nodes[f"#run-{run_id}"]
    assert action["@type"] == "CreateAction"
    assert action["actionStatus"] == "https://schema.org/CompletedActionStatus"
    assert action["startTime"] == "2024-11-28T12:00:00Z"
    assert action["endTime"] == "2024-11-28T12:01:00Z"
    instrument_ids = {ref["@id"] for ref in action["instrument"]}
    assert instrument_ids == {
        "#pubrun-software",
        f"#python-{run_id}",
        f"#git-{run_id}",
    }

    # Contextual entities: never in Root hasPart, safe basenames only, digests preserved.
    object_ids = {ref["@id"] for ref in action["object"]}
    result_ids = {ref["@id"] for ref in action["result"]}

    contextual_ids = [
        nid
        for nid in nodes
        if nid.startswith((f"#input-{run_id}-", f"#output-{run_id}-", f"#io-{run_id}-"))
    ]
    assert len(contextual_ids) == 7  # 4 data_files + 3 artifacts
    for cid in contextual_ids:
        assert cid not in has_part_ids
        assert nodes[cid]["@type"] == "File"
        assert "/" not in nodes[cid]["name"]
        assert "\\" not in nodes[cid]["name"]

    # Check specific extracted basenames and SHA-256 values.
    names_to_nodes = {nodes[cid]["name"]: nodes[cid] for cid in contextual_ids}
    assert names_to_nodes["train.csv"]["sha256"] == "1" * 64
    assert names_to_nodes["train.csv"]["contentSize"] == "1024"
    assert names_to_nodes["eval.parquet"]["sha256"] == "2" * 64
    assert names_to_nodes["metrics.json"]["sha256"] == "3" * 64
    assert names_to_nodes["checkpoint_state.db"]["sha256"] == "4" * 64
    assert names_to_nodes["model.pt"]["sha256"] == "5" * 64
    assert names_to_nodes["priors.yaml"]["sha256"] == "6" * 64
    assert names_to_nodes["index.bin"]["sha256"] == "7" * 64

    # Mixed entities appear in both object and result.
    io_ids = [nid for nid in contextual_ids if nid.startswith(f"#io-{run_id}-")]
    assert len(io_ids) == 2
    for io_id in io_ids:
        assert io_id in object_ids
        assert io_id in result_ids

    # Bundled run files appear in CreateAction result.
    assert f"runs/{run_id}/manifest.json" in result_ids
    assert f"runs/{run_id}/methods.md" in result_ids


def test_multi_run_rocrate_and_collision_safe_ids() -> None:
    m1 = _sample_redacted_manifest("run_alpha", outcome="completed")
    m2 = _sample_redacted_manifest(
        "run_beta",
        outcome="failed",
        git_remote={"representation": "redacted"},
    )
    entries = _file_entries_for_runs(["run_alpha", "run_beta"])
    bundle_manifest = {
        "runs": [
            {"run_id": "run_alpha", "archive_dir": "runs/run_alpha"},
            {"run_id": "run_beta", "archive_dir": "runs/run_beta"},
        ],
        "files": entries[1:],
    }

    doc = build_rocrate_metadata(
        bundle_manifest,
        {"run_alpha": m1, "run_beta": m2},
        entries,
        created_at_utc=1732800000.0,
    )
    ok, errors = validate_rocrate_graph(doc, expected_files=[e["path"] for e in entries])
    assert ok, errors

    nodes = _by_id(doc)
    assert nodes["./"]["name"] == "pubrun provenance bundle (2 runs)"
    assert nodes["./"]["mentions"] == [
        {"@id": "#run-run_alpha"},
        {"@id": "#run-run_beta"},
    ]
    # Redacted git remote must not emit codeRepository.
    assert "codeRepository" not in nodes["#git-run_beta"]
    assert nodes["#run-run_beta"]["actionStatus"] == "https://schema.org/FailedActionStatus"


@pytest.mark.parametrize(
    ("outcome", "expected_status"),
    [
        ("completed", "https://schema.org/CompletedActionStatus"),
        ("failed", "https://schema.org/FailedActionStatus"),
        ("crashed", "https://schema.org/FailedActionStatus"),
        ("interrupted", "https://schema.org/FailedActionStatus"),
        ("running", "https://schema.org/ActiveActionStatus"),
        ("partial", "https://schema.org/PotentialActionStatus"),
        ("unknown", "https://schema.org/PotentialActionStatus"),
        ("ghost", "https://schema.org/PotentialActionStatus"),
        ("unexpected_value", "https://schema.org/PotentialActionStatus"),
    ],
)
def test_action_status_mapping_covers_all_outcomes(
    outcome: str, expected_status: str
) -> None:
    manifest = _sample_redacted_manifest("run_status", outcome=outcome)
    entries = _file_entries_for_runs(["run_status"])
    doc = build_rocrate_metadata(
        {"runs": [{"run_id": "run_status"}], "files": entries[1:]},
        [("run_status", manifest)],
        entries,
        created_at_utc=1732800000.0,
    )
    ok, errors = validate_rocrate_graph(doc, expected_files=[e["path"] for e in entries])
    assert ok, errors
    nodes = _by_id(doc)
    assert nodes["#run-run_status"]["actionStatus"] == expected_status


@pytest.mark.parametrize("bad_ts", [math.nan, math.inf, -math.inf, True, False, 1e30, "not-a-num"])
def test_non_finite_bool_and_invalid_timestamps_are_omitted_safely(bad_ts: Any) -> None:
    manifest = _sample_redacted_manifest(
        "run_ts",
        started_at=bad_ts,
        ended_at=bad_ts,
    )
    # Also test bool size_bytes is ignored.
    manifest["data_files"]["inputs"][0]["size_bytes"] = True
    entries = _file_entries_for_runs(["run_ts"])
    doc = build_rocrate_metadata(
        {"runs": [{"run_id": "run_ts"}], "files": entries[1:]},
        [("run_ts", manifest)],
        entries,
        created_at_utc=1732800000.0,
    )
    ok, errors = validate_rocrate_graph(doc, expected_files=[e["path"] for e in entries])
    assert ok, errors
    nodes = _by_id(doc)
    action = nodes["#run-run_ts"]
    assert "startTime" not in action
    assert "endTime" not in action
    assert "contentSize" not in nodes["#input-run_ts-1"]


def test_license_id_omitted_url_and_spdx_forms() -> None:
    manifest = _sample_redacted_manifest("run_lic")
    entries = _file_entries_for_runs(["run_lic"])
    bm = {"runs": [{"run_id": "run_lic"}], "files": entries[1:]}

    # Default omitted
    doc_none = build_rocrate_metadata(bm, [("run_lic", manifest)], entries, created_at_utc=1732800000.0)
    assert "license" not in _by_id(doc_none)["./"]
    assert validate_rocrate_graph(doc_none)[0]

    # URL emitted as {"@id": url} and accepted as external URI
    url = "https://creativecommons.org/licenses/by/4.0/"
    doc_url = build_rocrate_metadata(
        bm,
        [("run_lic", manifest)],
        entries,
        created_at_utc=1732800000.0,
        license_id=url,
    )
    assert _by_id(doc_url)["./"]["license"] == {"@id": url}
    ok_url, errs_url = validate_rocrate_graph(doc_url)
    assert ok_url, errs_url

    # Bare SPDX emitted as plain string with zero dangling internal @id references
    doc_spdx = build_rocrate_metadata(
        bm,
        [("run_lic", manifest)],
        entries,
        created_at_utc=1732800000.0,
        license_id="Apache-2.0",
    )
    assert _by_id(doc_spdx)["./"]["license"] == "Apache-2.0"
    ok_spdx, errs_spdx = validate_rocrate_graph(doc_spdx)
    assert ok_spdx, errs_spdx


def test_rocrate_from_redacted_manifest_is_share_safe() -> None:
    home = _linux_home("alice")
    raw_manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {"run_id": "20261128_180000_ab12cd34"},
        "timing": {"started_at_utc": 1732795200.0, "ended_at_utc": 1732795210.0},
        "status": {"outcome": "completed"},
        "host": {"hostname": "gpu-node-07.hpc.example.edu"},
        "process": {"user": {"username": {"representation": "plain", "value": "alice"}}},
        "python": {"version": "3.11.7", "executable": f"{home}/venv/bin/python"},
        "git": {
            "commit": "b" * 40,
            "repo_root": f"{home}/repo",
            "remote_url": {
                "representation": "plain",
                "value": "https://alice:secret@github.com/org/private.git",
            },
        },
        "data_files": {
            "inputs": [
                {"path": f"{home}/datasets/train.csv", "size_bytes": 100, "sha256": "1" * 64}
            ],
            "outputs": [
                {"path": f"{home}/outputs/result.json", "size_bytes": 200, "sha256": "2" * 64}
            ],
            "mixed": [
                {"path": f"{home}/cache/state.bin", "size_bytes": 300, "sha256": "3" * 64}
            ],
        },
        "artifacts": [
            {
                "role": "output",
                "path": f"{home}/artifacts/weights.pt",
                "size_bytes": 400,
                "hash": {"algorithm": "sha256", "value": "4" * 64},
            }
        ],
    }
    identity = IdentityContext.from_manifest_and_runtime(raw_manifest, include_runtime=False)
    redacted_manifest, _ = redact_manifest_for_bundle(raw_manifest, identity=identity)
    entries = _file_entries_for_runs(["20261128_180000_ab12cd34"])
    doc = build_rocrate_metadata(
        {"runs": [{"run_id": "20261128_180000_ab12cd34"}], "files": entries[1:]},
        [("20261128_180000_ab12cd34", redacted_manifest)],
        entries,
        created_at_utc=1732800000.0,
        license_id="CC-BY-4.0",
    )
    ok, errors = validate_rocrate_graph(doc, expected_files=[e["path"] for e in entries])
    assert ok, errors

    report = check_json_document_share_safe(
        doc,
        member="ro-crate-metadata.json",
        identity=identity,
        _in_schema_object=True,
    )
    assert report.safe, report.findings


def test_validate_rocrate_graph_negative_cases() -> None:
    manifest = _sample_redacted_manifest("run_neg")
    entries = _file_entries_for_runs(["run_neg"])
    valid_doc = build_rocrate_metadata(
        {"runs": [{"run_id": "run_neg"}], "files": entries[1:]},
        [("run_neg", manifest)],
        entries,
        created_at_utc=1732800000.0,
    )

    # 1. Wrong @context
    bad_ctx = copy.deepcopy(valid_doc)
    bad_ctx["@context"] = "https://example.org/wrong"
    ok, errs = validate_rocrate_graph(bad_ctx)
    assert not ok
    assert any("@context" in e for e in errs)

    # 2. Missing Metadata Descriptor
    no_desc = copy.deepcopy(valid_doc)
    no_desc["@graph"] = [n for n in no_desc["@graph"] if n["@id"] != "ro-crate-metadata.json"]
    ok, errs = validate_rocrate_graph(no_desc)
    assert not ok
    assert any("Metadata Descriptor" in e for e in errs)

    # 3. Duplicate @id
    dup_id = copy.deepcopy(valid_doc)
    dup_id["@graph"].append({"@id": "#pubrun-software", "@type": "SoftwareApplication"})
    ok, errs = validate_rocrate_graph(dup_id)
    assert not ok
    assert any("Duplicate" in e for e in errs)

    # 4. Dangling internal @id reference
    dangling = copy.deepcopy(valid_doc)
    for node in dangling["@graph"]:
        if node["@id"] == "./":
            node["mentions"].append({"@id": "#nonexistent-action"})
    ok, errs = validate_rocrate_graph(dangling)
    assert not ok
    assert any("Dangling" in e for e in errs)

    # 5. External URI tolerance (http://, https://, urn:)
    ext_uri = copy.deepcopy(valid_doc)
    for node in ext_uri["@graph"]:
        if node["@id"] == "./":
            node["license"] = {"@id": "urn:spdx:Apache-2.0"}
    ok, errs = validate_rocrate_graph(ext_uri)
    assert ok, errs

    # 6. Missing File entity for expected bundled file
    ok, errs = validate_rocrate_graph(
        valid_doc,
        expected_files=[e["path"] for e in entries] + ["runs/run_neg/extra.json"],
    )
    assert not ok
    assert any("runs/run_neg/extra.json" in e for e in errs)


@pytest.mark.parametrize(
    "record",
    [
        {"path": _linux_home("alice") + "/."},
        {"path": _linux_home("alice") + "/./"},
        {"path": _linux_home("alice") + "/.."},
        {"path": _linux_home("alice") + "/../"},
        {"path": _win_path("Users", "alice", ".")},
        {"path": "<redacted>", "label": "/var/secret/.."},
        {"path": "<redacted>", "label": _linux_home("alice") + "/."},
        {"path": "<redacted>", "label": _linux_home("alice") + "/./"},
        {"path": "<redacted>", "label": _win_path("Users", "alice", "..")},
        {"path": "<redacted>", "label": ".."},
        {"path": "<redacted>", "label": "."},
        {"path": "<redacted>", "label": "<redacted>"},
        {"path": "<redacted>", "label": "[REDACTED]"},
        {"path": "<redacted>", "label": "C:."},
    ],
    ids=[
        "path_dot",
        "path_dot_slash",
        "path_dotdot",
        "path_dotdot_slash",
        "path_win_dot",
        "label_var_secret_dotdot",
        "label_home_dot",
        "label_home_dot_slash",
        "label_win_dotdot",
        "label_dotdot",
        "label_dot",
        "label_redacted_angle",
        "label_redacted_bracket",
        "label_win_drive_dot",
    ],
)
def test_contextual_file_name_rejects_dot_segments_and_unsafe_labels(
    record: Dict[str, Any],
) -> None:
    run_id = "20261128_180000_rocsafe1"
    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {"run_id": run_id},
        "status": {"outcome": "completed"},
        "data_files": {
            "inputs": [dict(record, size_bytes=64, sha256="1" * 64)],
            "outputs": [],
            "mixed": [],
        },
    }
    entries = _file_entries_for_runs([run_id])
    doc = build_rocrate_metadata(
        {"runs": [{"run_id": run_id}], "files": entries[1:]},
        [(run_id, manifest)],
        entries,
        created_at_utc=1732800000.0,
    )
    ok, errs = validate_rocrate_graph(doc, expected_files=[e["path"] for e in entries])
    assert ok, errs

    node = _by_id(doc)[f"#input-{run_id}-1"]
    assert node["name"] == "input-1"
    assert "alice" not in node["name"]
    assert "secret" not in node["name"]
    assert "/" not in node["name"]
    assert "\\" not in node["name"]

    identity = IdentityContext(
        home_dirs=(_linux_home("alice"), _win_path("Users", "alice")),
        usernames=("alice",),
    )
    report = check_json_document_share_safe(
        doc,
        member="ro-crate-metadata.json",
        identity=identity,
        _in_schema_object=True,
    )
    assert report.safe is True, report.findings


def test_contextual_file_name_strips_drive_prefix_on_valid_label() -> None:
    run_id = "20261128_180000_rocsafe2"
    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {"run_id": run_id},
        "status": {"outcome": "completed"},
        "data_files": {
            "inputs": [
                {"path": "<redacted>", "label": "C:dataset.parquet", "size_bytes": 128}
            ],
            "outputs": [
                {
                    "path": _linux_home("alice") + "/.",
                    "label": "clean_output.json",
                    "size_bytes": 256,
                }
            ],
            "mixed": [],
        },
    }
    entries = _file_entries_for_runs([run_id])
    doc = build_rocrate_metadata(
        {"runs": [{"run_id": run_id}], "files": entries[1:]},
        [(run_id, manifest)],
        entries,
        created_at_utc=1732800000.0,
    )
    nodes = _by_id(doc)
    assert nodes[f"#input-{run_id}-1"]["name"] == "dataset.parquet"
    assert nodes[f"#output-{run_id}-1"]["name"] == "clean_output.json"


@pytest.mark.parametrize(
    "case_id",
    [
        "precedence_archive_dir_bundle_manifest",
        "fallback_run_index_without_run_ids",
        "collision_suffixing_for_duplicate_pairs",
    ],
)
def test_normalize_redacted_runs_derivation_and_deduplication(case_id: str) -> None:
    if case_id == "precedence_archive_dir_bundle_manifest":
        bundle_manifest: Dict[str, Any] = {
            "runs": [
                {"run_id": "r1", "archive_dir": "runs/dirA"},
                {"run_id": "r2", "archive_dir": "other/x"},
                {"run_id": ""},
            ]
        }
        manifests: Any = [
            _sample_redacted_manifest("ma"),
            _sample_redacted_manifest("mb"),
            _sample_redacted_manifest("mc"),
            _sample_redacted_manifest("md"),
        ]
        expected_ids = ["#run-dirA", "#run-r2", "#run-mc", "#run-md"]
        doc = build_rocrate_metadata(
            bundle_manifest,
            manifests,
            [],
            created_at_utc=1732800000.0,
        )
        run_ids = [n["@id"] for n in doc["@graph"] if n["@id"].startswith("#run-")]
        assert run_ids == expected_ids
    elif case_id == "fallback_run_index_without_run_ids":
        manifests = []
        for _ in range(3):
            mf = _sample_redacted_manifest("unused")
            mf["run"] = {}
            manifests.append(mf)
        expected_ids = ["#run-run-1", "#run-run-2", "#run-run-3"]
        doc = build_rocrate_metadata(
            {"runs": []},
            manifests,
            [],
            created_at_utc=1732800000.0,
        )
        run_ids = [n["@id"] for n in doc["@graph"] if n["@id"].startswith("#run-")]
        assert run_ids == expected_ids
    elif case_id == "collision_suffixing_for_duplicate_pairs":
        manifests = [
            ("same", _sample_redacted_manifest("m1")),
            ("same", _sample_redacted_manifest("m2")),
            ("same", _sample_redacted_manifest("m3")),
        ]
        expected_ids = ["#run-same", "#run-same-2", "#run-same-3"]
        doc = build_rocrate_metadata(
            {"runs": []},
            manifests,
            [],
            created_at_utc=1732800000.0,
        )
        run_ids = [n["@id"] for n in doc["@graph"] if n["@id"].startswith("#run-")]
        assert run_ids == expected_ids
        assert validate_rocrate_graph(doc) == (True, [])
    else:
        raise AssertionError(f"Unhandled case_id: {case_id}")


@pytest.mark.parametrize(
    ("case_id", "expected_substring"),
    [
        ("non_dict_doc", "must be a JSON object"),
        ("empty_graph", "@graph must be a non-empty list"),
        ("non_dict_graph_entry", "must be a JSON object"),
        ("node_missing_id", "must have a non-empty string @id"),
        ("node_empty_type", "must have a non-empty @type"),
        ("descriptor_missing_conforms_to", "conformsTo must reference"),
        ("descriptor_wrong_about", "about must reference"),
        ("missing_root_entity", "Missing RO-Crate Root Data Entity"),
        ("empty_reference_id", "must have a non-empty string @id"),
    ],
    ids=[
        "non_dict_doc",
        "empty_graph",
        "non_dict_graph_entry",
        "node_missing_id",
        "node_empty_type",
        "descriptor_missing_conforms_to",
        "descriptor_wrong_about",
        "missing_root_entity",
        "empty_reference_id",
    ],
)
def test_validate_rocrate_graph_structural_rejections(
    case_id: str, expected_substring: str
) -> None:
    manifest = _sample_redacted_manifest("run_struct")
    entries = _file_entries_for_runs(["run_struct"])
    base_doc = build_rocrate_metadata(
        {"runs": [{"run_id": "run_struct"}], "files": entries[1:]},
        [("run_struct", manifest)],
        entries,
        created_at_utc=1732800000.0,
    )

    doc: Any = copy.deepcopy(base_doc)
    expected_index: Optional[int] = None

    if case_id == "non_dict_doc":
        doc = ["not-a-dict"]
    elif case_id == "empty_graph":
        doc["@graph"] = []
    elif case_id == "non_dict_graph_entry":
        expected_index = len(doc["@graph"])
        doc["@graph"].append("not-a-dict-node")
    elif case_id == "node_missing_id":
        doc["@graph"].append({"@type": "Thing"})
    elif case_id == "node_empty_type":
        doc["@graph"].append({"@id": "#bad-type", "@type": ""})
    elif case_id == "descriptor_missing_conforms_to":
        for node in doc["@graph"]:
            if node.get("@id") == "ro-crate-metadata.json":
                node.pop("conformsTo", None)
    elif case_id == "descriptor_wrong_about":
        for node in doc["@graph"]:
            if node.get("@id") == "ro-crate-metadata.json":
                node["about"] = {"@id": "./other"}
    elif case_id == "missing_root_entity":
        doc["@graph"] = [n for n in doc["@graph"] if n.get("@id") != "./"]
    elif case_id == "empty_reference_id":
        for node in doc["@graph"]:
            if node.get("@id") == "./":
                node["mentions"].append({"@id": ""})
    else:
        raise AssertionError(f"Unhandled case_id: {case_id}")

    ok, errs = validate_rocrate_graph(doc)
    assert ok is False
    assert any(expected_substring in e for e in errs), errs
    if expected_index is not None:
        assert any(
            f"@graph[{expected_index}]" in e and expected_substring in e for e in errs
        ), errs
