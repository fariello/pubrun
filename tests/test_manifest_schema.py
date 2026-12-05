"""Regression tests guarding the shipped manifest JSON schema against drift.

Context: `schemas/manifest.schema.json` is a published contract / documentation of the
manifest shape, but nothing validated real manifests against it, so it drifted silently
as manifest sections were added over time. A scoped documentation assessment (2026-07-09)
found 7 pre-existing conformance errors on a default-run manifest.

These tests:
  1. Guard the sections fixed in that session (notably `config`, incl. the new
     `config.notices` field) so they conform NOW and cannot regress.
  2. Validate complete real manifests as a hard gate (`test_full_manifest_conforms_to_schema`);
     the temporary xfail was removed at the 2026-07-09 schema reconciliation.

`jsonschema` is a dev/test-only dependency (never a runtime dep — pubrun stays
zero-runtime-dependency); the tests skip cleanly if it is unavailable.
"""
import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from pubrun._modes import MODES, get_mode_behavior

jsonschema = pytest.importorskip("jsonschema")

_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "manifest.schema.json"


def _schema():
    return json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))


def _make_manifest(tmp_path, **start_kwargs):
    """Produce a real manifest via a start/stop cycle in an isolated cwd."""
    import os
    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        import pubrun.noauto as pubrun
        t = pubrun.start(**start_kwargs)
        pubrun.stop()
        return json.loads((t.run_dir / "manifest.json").read_text(encoding="utf-8"))
    finally:
        os.chdir(cwd)


def _config_subschema(schema):
    """Extract a standalone schema for the `config` section from $defs."""
    defs = schema.get("$defs", schema.get("definitions", {}))
    assert "config_section" in defs, "config_section missing from schema $defs"
    sub = dict(defs["config_section"])
    sub["$defs"] = defs  # keep $ref targets (capture_state) resolvable
    return sub


def _timing_subschema(schema):
    """Extract a standalone schema for the `timing` section from $defs."""
    defs = schema.get("$defs", schema.get("definitions", {}))
    assert "timing" in defs, "timing missing from schema $defs"
    sub = dict(defs["timing"])
    sub["$defs"] = defs  # keep $ref targets (utc_datetime, capture_state) resolvable
    return sub


def _subprocess_record_subschema(schema):
    """Extract a standalone schema for `$defs.subprocess_record`."""
    defs = schema.get("$defs", schema.get("definitions", {}))
    assert "subprocess_record" in defs, "subprocess_record missing from schema $defs"
    sub = dict(defs["subprocess_record"])
    sub["$defs"] = defs
    return sub


def test_config_section_conforms_including_notices(tmp_path):
    """The `config` manifest section (incl. the new `notices` field) must validate.

    This is the field added in the profile-deprecation work; it previously violated the
    schema's `additionalProperties: false`. Guards that fix.
    """
    manifest = _make_manifest(tmp_path, profile="minimal")  # non-default -> emits a notice
    assert manifest["config"]["notices"], "expected a deprecation notice for profile=minimal"

    jsonschema.validate(manifest["config"], _config_subschema(_schema()))


def test_config_section_conforms_without_notices(tmp_path):
    manifest = _make_manifest(tmp_path)  # default profile -> empty notices
    assert manifest["config"]["notices"] == []
    jsonschema.validate(manifest["config"], _config_subschema(_schema()))


def test_schema_is_valid_draft(tmp_path):
    """The schema document itself must be a well-formed JSON Schema."""
    schema = _schema()
    cls = jsonschema.validators.validator_for(schema)
    cls.check_schema(schema)  # raises if the schema is malformed


def test_full_manifest_conforms_to_schema(tmp_path):
    """A complete real manifest must validate end-to-end against the shipped schema.

    Hard gate (was an xfail tripwire until the 2026-07-09 schema reconciliation): any
    future manifest field added without a corresponding schema update fails here, so the
    published contract cannot silently drift again.
    """
    manifest = _make_manifest(tmp_path)
    jsonschema.validate(manifest, _schema())

    # Optional invocation.module_name and invocation.inline_code also conform.
    m_mod = copy.deepcopy(manifest)
    m_mod["invocation"]["entrypoint_type"] = "module"
    m_mod["invocation"]["module_name"] = "mypkg.train"
    jsonschema.validate(m_mod, _schema())

    m_inline = copy.deepcopy(manifest)
    m_inline["invocation"]["entrypoint_type"] = "interactive"
    m_inline["invocation"]["rerun_command"] = None
    m_inline["invocation"]["inline_code"] = "import pubrun; print(1)"
    jsonschema.validate(m_inline, _schema())


@pytest.mark.parametrize(
    "kwargs",
    [
        pytest.param({}, id="default"),
        pytest.param({"profile": "minimal"}, id="profile-notice"),
        pytest.param({"console": {"capture_mode": "standard"}}, id="console-on"),
        pytest.param({"capture": {"resources": {"scope": "tree"}}}, id="tree-scope"),
        # imported-transitive is a real packages.mode the code writes to the manifest; the
        # schema enum omitted it (a run using it would fail this gate). Covers that mode.
        pytest.param({"capture": {"packages": {"mode": "imported-transitive"}}}, id="packages-transitive"),
    ],
)
def test_manifest_variants_conform_to_schema(tmp_path, kwargs):
    """Validate several manifest shapes, not just the happy path: the profile-notice
    variant, console capture on, process-tree resource scope (which adds tree_* fields),
    and packages.mode='imported-transitive'. Guards drift a single default manifest would miss."""
    manifest = _make_manifest(tmp_path, **kwargs)
    jsonschema.validate(manifest, _schema())


def test_packages_mode_written_to_manifest_is_in_schema_enum(tmp_path):
    """Every packages.mode value the code writes to the manifest must be in the schema enum.
    Directly asserts the imported-transitive value lands as-configured and validates."""
    manifest = _make_manifest(tmp_path, capture={"packages": {"mode": "imported-transitive"}})
    assert manifest["packages"]["mode"] == "imported-transitive"
    schema = _schema()
    enum = schema["$defs"]["packages_section"]["properties"]["mode"]["enum"]
    assert manifest["packages"]["mode"] in enum


def test_committed_sample_fixture_conforms_to_schema():
    """The committed report-rendering fixture must itself be a schema-valid manifest,
    so it cannot silently drift from the real manifest shape (it did: it had the old
    git `is_dirty` and an `invocation.working_directory.basename` the code no longer
    emits, plus console streams missing `captured`)."""
    fixture = _SCHEMA_PATH.parent.parent / "tests" / "fixtures" / "sample_manifest.json"
    manifest = json.loads(fixture.read_text(encoding="utf-8"))
    jsonschema.validate(manifest, _schema())


@pytest.mark.parametrize("status", ["pending", "timeout"])
def test_transient_capture_states_are_valid(status):
    """The schema's capture-state enum must accept the transient statuses the code
    actually emits: `pending` (async hardware/host/filesystem sections at start(), which
    persist in a run that crashed before finalizing) and `timeout` (git/hardware
    external-tool timeout). Deterministic — no thread-timing dependence."""
    section = {"capture_state": {"status": status}}
    # capture_state is referenced identically across sections; validate the shared def.
    schema = _schema()
    defs = schema.get("$defs", schema.get("definitions", {}))
    sub = dict(defs["capture_state"])
    sub["$defs"] = defs
    jsonschema.validate(section["capture_state"], sub)


def test_startup_manifest_conforms_to_schema(tmp_path):
    """The STARTUP manifest (written at start(), before finalization) must validate.

    This is the on-disk shape a run that CRASHED before finalizing leaves behind — read
    by pubrun status/inspect/show. Whichever state its async hardware/host/filesystem
    sections are in when read (`pending` if the background hw thread has not finished, or
    `complete` if it has — a race we deliberately do NOT assert on), the manifest must
    conform. The `pending`-is-valid guarantee is pinned deterministically by
    test_transient_capture_states_are_valid above.
    """
    import os
    import time
    cwd = os.getcwd()
    os.chdir(tmp_path)
    manifest = None
    try:
        import pubrun.noauto as pubrun
        t = pubrun.start()
        try:
            # Read the manifest written synchronously at start(), BEFORE stop(). On Windows a
            # live run's file can briefly raise PermissionError during concurrent access, so
            # retry PermissionError only on win32; all other errors must fail immediately.
            mpath = t.run_dir / "manifest.json"
            for attempt in range(10):
                try:
                    manifest = json.loads(mpath.read_text(encoding="utf-8"))
                    break
                except PermissionError:
                    if sys.platform != "win32" or attempt == 9:
                        raise
                    time.sleep(0.05)
        finally:
            pubrun.stop()
    finally:
        os.chdir(cwd)

    assert manifest is not None
    jsonschema.validate(manifest, _schema())


@pytest.mark.parametrize("level", ["name", "stat", "realpath", "sample_hash", "hash"])
def test_populated_data_files_manifest_conforms_across_levels(tmp_path, level):
    """Real manifests with populated data_files (inputs, outputs, mixed, hashing_summary)
    must validate against schemas/manifest.schema.json across every tracking level."""
    import os

    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        import pubrun.noauto as pubrun

        inp_path = tmp_path / f"in_{level}.bin"
        inp_path.write_bytes(b"input-data-bytes")
        out_path = tmp_path / f"out_{level}.bin"
        mix_path = tmp_path / f"mix_{level}.bin"
        mix_path.write_bytes(b"mix0")

        t = pubrun.start(
            console={"capture_mode": "off"},
            capture={"file_io": {"level": level}},
        )
        try:
            with pubrun.open(inp_path, "rb") as fh:
                fh.read()
            with pubrun.open(out_path, "wb") as fh:
                fh.write(b"output-data-bytes")
            with pubrun.open(mix_path, "r+b") as fh:
                fh.read(2)
                fh.write(b"99")
        finally:
            pubrun.stop()

        manifest = json.loads((t.run_dir / "manifest.json").read_text(encoding="utf-8"))
    finally:
        os.chdir(cwd)

    assert len(manifest["data_files"]["inputs"]) == 1
    assert len(manifest["data_files"]["outputs"]) == 1
    assert len(manifest["data_files"]["mixed"]) == 1
    if level in ("sample_hash", "hash"):
        assert "hashing_summary" in manifest["data_files"]
    if level == "sample_hash":
        for bucket in ("inputs", "outputs", "mixed"):
            rec = manifest["data_files"][bucket][0]
            assert rec["hash_status"] == "sampled"
            assert rec["evidence_strength"] == "sampled_content"
            assert rec["sha256"] is None
        assert manifest["data_files"]["hashing_summary"]["files_sampled"] == 3
    jsonschema.validate(manifest, _schema())


def test_populated_data_files_on_over_budget_sample_hash_conforms(tmp_path):
    """Real manifests produced with on_over_budget='sample_hash' conform to schema."""
    import os

    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        import pubrun.noauto as pubrun

        big = tmp_path / "big_downgrade.bin"
        big.write_bytes(b"0123456789abcdef")

        t = pubrun.start(
            console={"capture_mode": "off"},
            capture={
                "file_io": {
                    "level": "hash",
                    "max_hash_bytes": 8,
                    "on_over_budget": "sample_hash",
                }
            },
        )
        try:
            with pubrun.open(big, "rb") as fh:
                fh.read()
        finally:
            pubrun.stop()

        manifest = json.loads((t.run_dir / "manifest.json").read_text(encoding="utf-8"))
    finally:
        os.chdir(cwd)

    rec = manifest["data_files"]["inputs"][0]
    assert rec["hash_status"] == "sampled"
    assert rec["evidence_strength"] == "sampled_content"
    assert rec["sha256"] is None
    assert manifest["data_files"]["hashing_summary"]["on_over_budget"] == "sample_hash"
    assert manifest["data_files"]["hashing_summary"]["files_sampled"] == 1
    assert manifest["data_files"]["hashing_summary"]["files_skipped_over_budget"] == 0
    jsonschema.validate(manifest, _schema())


def test_directory_fingerprint_summary_manifest_conforms_and_rejects_invalid():
    """Manifests carrying a directory_fingerprint summary object validate cleanly,
    while invalid algorithm, excludes_mtime=false, or unknown keys are rejected."""
    fixture = _SCHEMA_PATH.parent.parent / "tests" / "fixtures" / "sample_manifest.json"
    schema = _schema()
    manifest = json.loads(fixture.read_text(encoding="utf-8"))
    manifest["data_files"] = {
        "inputs": [
            {
                "path": "/tmp/hive_dataset",
                "role": "input",
                "entry_type": "directory",
                "sha256": None,
                "digest": {
                    "algorithm": "dir_fingerprint_v1",
                    "value": "a" * 64,
                },
                "hash_status": "sampled",
                "hash_algorithm": "dir_fingerprint_v1",
                "evidence_source": "observed",
                "evidence_strength": "sampled_content",
                "directory_fingerprint": {
                    "algorithm": "dir_fingerprint_v1",
                    "dataset_format": "hive_parquet",
                    "excludes_mtime": True,
                    "file_count": 4,
                    "dir_count": 2,
                    "symlink_count": 0,
                    "special_count": 0,
                    "total_size_bytes": 4096,
                    "content_sampled_files": 4,
                    "content_bytes_hashed": 4096,
                    "max_depth_observed": 2,
                    "truncated": False,
                    "truncation_reason": None,
                    "content_truncated": False,
                    "bounds": {
                        "max_entries": 10000,
                        "max_depth": 16,
                        "max_content_files": 64,
                        "max_hash_bytes": 67108864,
                        "max_seconds": 5.0,
                    },
                },
            }
        ],
        "outputs": [],
        "mixed": [],
        "hashing_summary": {
            "max_hash_bytes": 0,
            "max_total_hash_bytes": 0,
            "max_total_hash_seconds": 0.0,
            "hash_algorithm": "sha256",
            "on_over_budget": "skip",
            "total_bytes_hashed": 4096,
            "total_hash_seconds": 0.01,
            "files_hashed": 0,
            "files_sampled": 0,
            "directories_fingerprinted": 1,
            "files_skipped_over_budget": 0,
            "files_changed": 0,
            "files_failed": 0,
        },
    }
    jsonschema.validate(manifest, schema)

    # Nullable directory_fingerprint is also accepted.
    m_null = copy.deepcopy(manifest)
    m_null["data_files"]["inputs"][0]["directory_fingerprint"] = None
    jsonschema.validate(m_null, schema)

    # excludes_mtime=False must fail schema validation.
    m_mtime = copy.deepcopy(manifest)
    m_mtime["data_files"]["inputs"][0]["directory_fingerprint"]["excludes_mtime"] = False
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(m_mtime, schema)

    # Unknown property inside directory_fingerprint must fail additionalProperties: false.
    m_extra = copy.deepcopy(manifest)
    m_extra["data_files"]["inputs"][0]["directory_fingerprint"]["unexpected"] = 1
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(m_extra, schema)


def test_populated_data_files_over_budget_and_file_changed_conform(tmp_path):
    """Real manifests containing over_budget skips, file_changed records, and non-SHA-256
    digests must validate against schemas/manifest.schema.json."""
    import os

    cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        import pubrun.noauto as pubrun

        big = tmp_path / "big.bin"
        big.write_bytes(b"0123456789abcdef")
        changed = tmp_path / "changed.bin"
        changed.write_bytes(b"orig")
        small = tmp_path / "small.bin"
        small.write_bytes(b"ok")

        t = pubrun.start(
            console={"capture_mode": "off"},
            capture={
                "file_io": {
                    "level": "hash",
                    "max_hash_bytes": 8,
                    "hash_algorithm": "sha512",
                }
            },
        )
        try:
            with pubrun.open(big, "rb") as fh:
                fh.read()
            with pubrun.open(changed, "rb") as fh:
                fh.read(2)
                with open(changed, "ab") as writer:
                    writer.write(b"-mut")
            with pubrun.open(small, "rb") as fh:
                fh.read()
        finally:
            pubrun.stop()

        manifest = json.loads((t.run_dir / "manifest.json").read_text(encoding="utf-8"))
    finally:
        os.chdir(cwd)

    statuses = [rec["hash_status"] for rec in manifest["data_files"]["inputs"]]
    assert statuses == ["over_budget", "file_changed", "completed"]
    jsonschema.validate(manifest, _schema())


def test_legacy_data_files_manifest_without_mixed_or_hashing_summary_conforms():
    """Legacy manifests carrying only inputs and outputs (without mixed or hashing_summary)
    remain valid under schemas/manifest.schema.json."""
    fixture = _SCHEMA_PATH.parent.parent / "tests" / "fixtures" / "sample_manifest.json"
    manifest = json.loads(fixture.read_text(encoding="utf-8"))
    manifest["data_files"] = {
        "inputs": [
            {
                "path": "/tmp/legacy_in.csv",
                "size_bytes": 128,
                "mtime": 1715280000.0,
                "ctime": 1715280000.0,
                "sha256": None,
                "accessed_at_utc": 1715280001.0,
            }
        ],
        "outputs": [
            {
                "path": "/tmp/legacy_out.csv",
                "size_bytes": 256,
                "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
                "modified_at_utc": 1715280002.0,
            }
        ],
    }
    jsonschema.validate(manifest, _schema())


def test_finalized_manifest_timing_fields_conform_to_schema(tmp_path):
    """A finalized run emits monotonic timing interval fields and validates end-to-end."""
    manifest = _make_manifest(tmp_path)
    jsonschema.validate(manifest, _schema())

    timing = manifest["timing"]
    assert timing["duration_clock"] == "monotonic"
    assert timing["elapsed_basis"] == "workload"
    assert timing["interval_scope"] == "tracked_interval"
    assert timing["capture_state"] == {"status": "complete"}
    assert isinstance(timing["workload_started_at_utc"], float)
    assert isinstance(timing["finalized_at_utc"], float)
    assert timing["elapsed_seconds"] == timing["workload_seconds"]
    for key in (
        "elapsed_seconds",
        "workload_seconds",
        "startup_overhead_seconds",
        "finalization_overhead_seconds",
        "session_seconds",
    ):
        assert isinstance(timing[key], float)
        assert timing[key] >= 0.0


def test_legacy_v1_timing_manifest_without_new_fields_conforms():
    """Legacy v1.0 manifests carrying only started_at_utc, ended_at_utc,
    elapsed_seconds, and capture_state remain valid under schemas/manifest.schema.json."""
    fixture = _SCHEMA_PATH.parent.parent / "tests" / "fixtures" / "sample_manifest.json"
    manifest = json.loads(fixture.read_text(encoding="utf-8"))
    manifest["timing"] = {
        "started_at_utc": 1715280000.0,
        "ended_at_utc": 1715280045.5,
        "elapsed_seconds": 45.5,
        "capture_state": {"status": "complete"},
    }
    jsonschema.validate(manifest, _schema())


def test_ghost_run_timing_subschema_conforms(tmp_path, monkeypatch):
    """Ghost-mode runs (unwritable run_dir or startup manifest write failure)
    emit a timing section that conforms to `$defs.timing`."""
    import pubrun.writer as writer_mod
    from pubrun.tracker import Run

    schema = _schema()
    timing_schema = _timing_subschema(schema)

    # Startup output write failure ghost run (post-bootstrap rollback)
    def failing_startup(self, *args, **kwargs):
        self.last_error = "PermissionError: read-only output"
        return False

    monkeypatch.setattr(writer_mod.ArtifactWriter, "write_startup_manifest", failing_startup)
    ghost_output = Run()
    assert ghost_output._outcome == "ghost"
    timing_output = ghost_output.to_manifest_dict()["timing"]
    assert timing_output["capture_state"] == {
        "status": "partial",
        "detail": "ghost mode: startup did not complete",
    }
    assert timing_output["elapsed_seconds"] is None
    assert timing_output["workload_seconds"] is None
    assert timing_output["duration_clock"] is None
    assert timing_output["elapsed_basis"] is None
    jsonschema.validate(timing_output, timing_schema)
    ghost_output.stop()

    # Unwritable run_dir ghost run (mkdir failure)
    monkeypatch.undo()
    monkeypatch.setattr(
        Path,
        "mkdir",
        lambda self, *a, **kw: (_ for _ in ()).throw(PermissionError("read-only")),
    )
    ghost_fs = Run()
    assert ghost_fs._outcome == "ghost"
    timing_fs = ghost_fs.to_manifest_dict()["timing"]
    jsonschema.validate(timing_fs, timing_schema)
    ghost_fs.stop()


@pytest.mark.parametrize(
    "fault_section",
    ["invocation", "git", "packages", "hardware", "console", "resources", "signals"],
)
def test_partial_manifest_under_engine_fault_conforms_to_schema(
    tmp_path, monkeypatch, fault_section
):
    """Real partial manifests produced when any capture engine fails must validate
    end-to-end against schemas/manifest.schema.json with structured capture-error records."""
    import pubrun.tracker as tracker_mod
    from pubrun.tracker import Run

    monkeypatch.setattr("pathlib.Path.cwd", lambda: tmp_path)

    def _boom(*args, **kwargs):
        raise RuntimeError(f"fault in {fault_section} api_key=secret_token_value")

    overrides = {}
    if fault_section == "invocation":
        monkeypatch.setattr(tracker_mod, "get_invocation", _boom)
    elif fault_section == "git":
        monkeypatch.setattr(tracker_mod, "get_git", _boom)
    elif fault_section == "packages":
        monkeypatch.setattr(tracker_mod, "get_packages", _boom)
    elif fault_section == "hardware":
        monkeypatch.setattr(tracker_mod, "get_hardware", _boom)
    elif fault_section == "console":
        overrides = {"console": {"capture_mode": "standard"}}
        monkeypatch.setattr(tracker_mod.ConsoleInterceptor, "start", _boom)
    elif fault_section == "resources":
        overrides = {"capture": {"resources": {"depth": "basic"}}}
        monkeypatch.setattr(tracker_mod.ResourceWatcher, "start", _boom)
    elif fault_section == "signals":
        overrides = {"capture": {"signals": {"enabled": True}}}
        monkeypatch.setattr(tracker_mod.SignalExitCapture, "install", _boom)

    run = Run(overrides=overrides)
    if run._hardware_future_done is not None:
        run._hardware_future_done.wait(timeout=2.0)
    run.stop()

    manifest = json.loads((run.run_dir / "manifest.json").read_text(encoding="utf-8"))
    jsonschema.validate(manifest, _schema())

    assert manifest["status"]["outcome"] == "completed"
    assert manifest[fault_section]["capture_state"]["status"] == "failed"
    assert "secret_token_value" not in manifest[fault_section]["capture_state"].get("detail", "")
    assert manifest["capture"]["capture_state"]["status"] == "partial"

    matching = [
        rec
        for rec in manifest["errors"]["records"]
        if rec.get("kind") == "capture-error" and rec.get("section") == fault_section
    ]
    assert matching, f"Expected capture-error record for {fault_section}"
    assert matching[0]["stage"] == "bootstrap"
    assert matching[0]["traceback"] is None
    assert "secret_token_value" not in (matching[0].get("message") or "")


def test_error_record_schema_accepts_legacy_and_extended_shapes():
    """$defs.error_record keeps required=['kind'] and accepts optional section/stage."""
    schema = _schema()
    defs = schema["$defs"]
    err_sub = dict(defs["error_record"])
    err_sub["$defs"] = defs

    # Legacy minimal record (only required field 'kind')
    jsonschema.validate({"kind": "exception"}, err_sub)
    # Extended capture-error record with section and stage
    jsonschema.validate(
        {
            "kind": "capture-error",
            "type": "RuntimeError",
            "message": "RuntimeError: git unavailable",
            "traceback": None,
            "section": "git",
            "stage": "bootstrap",
        },
        err_sub,
    )
    # Nullable section/stage
    jsonschema.validate(
        {
            "kind": "capture-error",
            "section": None,
            "stage": None,
        },
        err_sub,
    )


def test_timing_and_subprocess_schema_constraints():
    """Additive timing and subprocess_record fields validate valid values and reject
    negative durations or unknown enum strings."""
    schema = _schema()
    timing_schema = _timing_subschema(schema)
    subproc_schema = _subprocess_record_subschema(schema)

    # Valid enriched subprocess_record (used by child 13hep-moq51)
    jsonschema.validate(
        {
            "argv": ["python3", "-c", "print(1)"],
            "started_at_utc": 1715280000.0,
            "ended_at_utc": 1715280001.25,
            "exit_code": 0,
            "elapsed_seconds": 1.25,
            "duration_clock": "monotonic",
            "pid": 12345,
            "error": None,
            "capture_state": {"status": "complete"},
        },
        subproc_schema,
    )
    # Valid legacy subprocess_record without new fields
    jsonschema.validate(
        {
            "argv": ["echo", "ok"],
            "capture_state": {"status": "complete"},
        },
        subproc_schema,
    )

    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(
            {
                "started_at_utc": 1715280000.0,
                "workload_seconds": -0.1,
                "capture_state": {"status": "complete"},
            },
            timing_schema,
        )

    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(
            {
                "started_at_utc": 1715280000.0,
                "duration_clock": "bogus_clock",
                "capture_state": {"status": "complete"},
            },
            timing_schema,
        )

    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(
            {
                "argv": ["echo", "bad"],
                "elapsed_seconds": -1.0,
                "capture_state": {"status": "complete"},
            },
            subproc_schema,
        )


def _packages_subschema(schema):
    """Extract a standalone schema for `$defs.packages_section`."""
    defs = schema.get("$defs", schema.get("definitions", {}))
    assert "packages_section" in defs, "packages_section missing from schema $defs"
    sub = dict(defs["packages_section"])
    sub["$defs"] = defs
    return sub


def test_packages_extended_fields_and_legacy_v1_conform():
    """$defs.packages_section accepts startup, finalized, imported-transitive, partial,
    and legacy v1.0 package shapes while keeping existing required fields unchanged."""
    schema = _schema()
    pkg_schema = _packages_subschema(schema)

    # Legacy v1.0 manifest section without any of the new additive fields.
    jsonschema.validate(
        {
            "mode": "imported-only",
            "records": [
                {"name": "numpy", "version": "1.26.4", "location": "/site", "editable": False, "source": "imported"},
                {"name": "bare-pkg", "version": None},
            ],
            "capture_state": {"status": "complete"},
        },
        pkg_schema,
    )

    # Startup snapshot with observed_at="startup" and snapshot_stage="startup".
    jsonschema.validate(
        {
            "mode": "imported-only",
            "snapshot_stage": "startup",
            "records": [
                {
                    "name": "pubrun",
                    "version": "1.0.0",
                    "location": "/src",
                    "editable": True,
                    "source": "imported",
                    "import_names": ["pubrun"],
                    "observed_at": "startup",
                }
            ],
            "unresolved": [],
            "local_modules": ["helper"],
            "coverage_notes": [],
            "capture_state": {"status": "complete"},
        },
        pkg_schema,
    )

    # Finalized imported-transitive snapshot with all additive fields and partial state.
    jsonschema.validate(
        {
            "mode": "imported-transitive",
            "snapshot_stage": "final",
            "records": [
                {
                    "name": "scikit-learn",
                    "version": "1.5.0",
                    "location": "/site",
                    "editable": False,
                    "source": "imported",
                    "import_names": ["sklearn"],
                    "observed_at": "final",
                },
                {
                    "name": "numpy",
                    "version": "1.26.4",
                    "location": "/site",
                    "editable": False,
                    "source": "imported",
                    "import_names": ["numpy"],
                    "observed_at": "startup_and_final",
                },
                {
                    "name": "scipy",
                    "version": "1.13.0",
                    "location": "/site",
                    "editable": False,
                    "source": "transitive",
                    "required_by": ["scikit-learn"],
                    "import_names": None,
                    "observed_at": None,
                },
            ],
            "unresolved": [
                {
                    "module": "ambig_mod",
                    "reason": "ambiguous",
                    "candidates": ["pkg-a", "pkg-b"],
                    "observed_at": "startup_and_final",
                    "detail": "matches multiple distributions",
                },
                {
                    "module": "missing-dep",
                    "reason": "missing_transitive_dependency",
                    "candidates": [],
                    "observed_at": "final",
                    "detail": "required by scikit-learn",
                },
            ],
            "local_modules": ["train_utils"],
            "coverage_notes": [
                "Package capture ran at startup and finalization without a global import hook."
            ],
            "capture_state": {
                "status": "partial",
                "detail": "some modules unresolved",
                "warnings": ["missing-dep (missing_transitive_dependency): required by scikit-learn"],
            },
        },
        pkg_schema,
    )

    # Suppressed mode omits "mode" cleanly.
    jsonschema.validate({"capture_state": {"status": "suppressed"}}, pkg_schema)


@pytest.mark.parametrize(
    "bad_section",
    [
        pytest.param(
            {
                "mode": "imported-only",
                "snapshot_stage": "midrun",
                "records": [],
                "capture_state": {"status": "complete"},
            },
            id="invalid-snapshot-stage",
        ),
        pytest.param(
            {
                "mode": "imported-only",
                "snapshot_stage": "final",
                "records": [
                    {
                        "name": "numpy",
                        "version": "1.0.0",
                        "observed_at": "middle",
                    }
                ],
                "capture_state": {"status": "complete"},
            },
            id="invalid-observed-at",
        ),
        pytest.param(
            {
                "mode": "imported-only",
                "snapshot_stage": "final",
                "records": [],
                "unresolved": [
                    {
                        "module": "foo",
                        "reason": "invented_reason",
                    }
                ],
                "capture_state": {"status": "partial"},
            },
            id="invalid-unresolved-reason",
        ),
        pytest.param(
            {
                "mode": "imported-only",
                "snapshot_stage": "final",
                "records": [],
                "unexpected_section_key": True,
                "capture_state": {"status": "complete"},
            },
            id="unknown-section-key",
        ),
        pytest.param(
            {
                "mode": "imported-only",
                "snapshot_stage": "final",
                "records": [
                    {
                        "name": "numpy",
                        "version": "1.0.0",
                        "unexpected_record_key": 123,
                    }
                ],
                "capture_state": {"status": "complete"},
            },
            id="unknown-record-key",
        ),
        pytest.param(
            {
                "mode": "imported-only",
                "snapshot_stage": "final",
                "records": [],
                "unresolved": [
                    {
                        "module": "foo",
                        "reason": "ambiguous",
                        "unexpected_unresolved_key": "nope",
                    }
                ],
                "capture_state": {"status": "partial"},
            },
            id="unknown-unresolved-key",
        ),
    ],
)
def test_packages_schema_rejects_invalid_enums_and_unknown_keys(bad_section):
    """Negative conformance checks: invalid enums and unknown extra keys must fail."""
    schema = _schema()
    pkg_schema = _packages_subschema(schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad_section, pkg_schema)


def test_populated_meta_ref_manifest_conforms(tmp_path):
    """A real manifest with a non-null `meta_ref` must validate against the schema."""
    manifest = _make_manifest(tmp_path, meta_ref="meta.json")
    assert manifest["meta_ref"] == "meta.json"
    jsonschema.validate(manifest, _schema())


def test_populated_determinism_and_artifacts_sections_conform(tmp_path):
    """Optional `determinism` and `artifacts` schema contracts accept valid records
    and reject missing required seed values or negative artifact sizes."""
    schema = _schema()
    manifest = _make_manifest(tmp_path)
    manifest["determinism"] = {
        "python_hash_seed": {"representation": "plain", "value": "0"},
        "registered_seeds": [
            {"name": "random", "value": 42},
            {"name": "numpy", "value": "12345"},
        ],
        "capture_state": {"status": "complete"},
    }
    manifest["artifacts"] = [
        {
            "role": "checkpoint",
            "path": "model.pt",
            "label": "final weights",
            "exists": True,
            "size_bytes": 1024,
            "modified_at_utc": 1715280000.5,
            "hash": {
                "algorithm": "sha256",
                "value": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            },
        },
        {
            "role": "log",
            "path": "metrics.csv",
        },
    ]
    jsonschema.validate(manifest, schema)

    missing_seed_value = copy.deepcopy(manifest)
    missing_seed_value["determinism"]["registered_seeds"] = [{"name": "random"}]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(missing_seed_value, schema)

    negative_artifact_size = copy.deepcopy(manifest)
    negative_artifact_size["artifacts"][0]["size_bytes"] = -1
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(negative_artifact_size, schema)


def _selected_behavior_subschema(schema):
    """Extract a standalone schema for `properties.pubrun_imports.properties.selected_behavior`."""
    props = schema.get("properties", {})
    assert "pubrun_imports" in props, "pubrun_imports missing from schema properties"
    import_props = props["pubrun_imports"].get("properties", {})
    assert "selected_behavior" in import_props, (
        "selected_behavior missing from pubrun_imports properties"
    )
    return dict(import_props["selected_behavior"])


@pytest.mark.parametrize("mode", sorted(MODES))
def test_import_mode_manifest_selected_behavior_conforms(tmp_path, mode):
    """Every import mode in MODES writes its exact selected_behavior dict and validates."""
    script = (
        "import importlib, sys\n"
        "mode = sys.argv[1]\n"
        "mod = importlib.import_module(f'pubrun.{mode}')\n"
        "run = mod.get_current_run()\n"
        "if run is None:\n"
        "    run = mod.start()\n"
        "run_dir = str(run.run_dir)\n"
        "mod.stop()\n"
        "print(run_dir)\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", script, mode],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=str(tmp_path),
        env={**os.environ, "PUBRUN_IMPORT_MODE": "", "PUBRUN_AUTO_START": ""},
    )
    assert result.returncode == 0, f"mode={mode} subprocess failed: {result.stderr}"
    stdout_lines = [line for line in result.stdout.splitlines() if line.strip()]
    assert stdout_lines, f"mode={mode} produced no run_dir on stdout: {result.stderr}"
    run_dir = Path(stdout_lines[-1])
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["pubrun_imports"]["selected_mode"] == mode
    assert manifest["pubrun_imports"]["selected_behavior"] == get_mode_behavior(mode)
    jsonschema.validate(manifest, _schema())


@pytest.mark.parametrize(
    "value",
    [
        pytest.param(None, id="null"),
        pytest.param({"auto_start": True, "global_hooks": True}, id="legacy-two-keys"),
        pytest.param({}, id="empty-object"),
    ],
)
def test_selected_behavior_schema_accepts_null_legacy_and_partial_shapes(value):
    """selected_behavior accepts null, pre-2026-06-20 two-key dicts, and empty dicts."""
    jsonschema.validate(value, _selected_behavior_subschema(_schema()))


@pytest.mark.parametrize(
    "bad_value",
    [
        pytest.param({"auto_start": "yes"}, id="string-auto_start"),
        pytest.param({"global_hooks": "yes"}, id="string-global_hooks"),
        pytest.param({"patch_subprocesses": "yes"}, id="string-patch_subprocesses"),
        pytest.param({"patch_console": "yes"}, id="string-patch_console"),
        pytest.param({"signal_hooks": "yes"}, id="string-signal_hooks"),
        pytest.param({"force_console": "yes"}, id="string-force_console"),
        pytest.param({"force_console": 1}, id="int-force_console"),
        pytest.param({"auto_start": True, "bogus_flag": True}, id="undeclared-bogus_flag"),
    ],
)
def test_selected_behavior_schema_rejects_bad_values(bad_value):
    """selected_behavior rejects non-boolean values and undeclared flags."""
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad_value, _selected_behavior_subschema(_schema()))


def test_hashed_redaction_and_nested_hash_both_conform_to_schema(tmp_path, monkeypatch):
    """Runtime hashed redaction (hash_algorithm/hash_value) and nested hash both validate."""
    from pubrun.analysis.diff import _normalize_manifest
    from pubrun.capture.redaction import redact_value

    manifest = _make_manifest(tmp_path)
    hashed_val = redact_value("super_secret_token", {"redaction": {"representation": "hashed"}})
    nested_val = {
        "representation": "hashed",
        "hash": {"algorithm": "sha256", "value": "a" * 64},
    }
    manifest["environment"]["variables"] = [
        {"name": "API_TOKEN", "value": hashed_val, "source": "process"},
        {"name": "LEGACY_TOKEN", "value": nested_val, "source": "process"},
    ]
    jsonschema.validate(manifest, _schema())

    flat = _normalize_manifest(manifest, [], depth="deep")
    assert flat["environment.API_TOKEN"].startswith("[HASHED:sha256:")
    assert flat["environment.LEGACY_TOKEN"] == f"[HASHED:sha256:{'a' * 64}]"


def test_crashed_closeout_existing_and_fallback_conform_and_trigger_inspect_warn(tmp_path):
    """Both existing-manifest and fallback crashed closeouts conform and warn in reproducibility."""
    from pubrun.status import close_out_crashed_run
    from pubrun.report.reproducibility import assess_manifest_reproducibility

    # 1. Existing manifest updated to crashed
    run_dir1 = tmp_path / "pubrun-train-20261126T000000Z-999999-crsh0001"
    run_dir1.mkdir()
    src_run = tmp_path / "src_run"
    src_run.mkdir()
    base_manifest = _make_manifest(src_run)
    base_manifest["status"] = {"outcome": "running", "capture_state": {"status": "complete"}}
    (run_dir1 / "manifest.json").write_text(json.dumps(base_manifest), encoding="utf-8")
    (run_dir1 / ".pubrun.lock").write_text(
        json.dumps({"pid": 999999, "started_at_utc": 1700000000.0, "run_id": "crsh0001"}),
        encoding="utf-8",
    )
    close_out_crashed_run(run_dir1, {"pid": 999999, "started_at_utc": 1700000000.0, "run_id": "crsh0001"})
    m1 = json.loads((run_dir1 / "manifest.json").read_text(encoding="utf-8"))
    assert m1["status"]["outcome"] == "crashed"
    jsonschema.validate(m1, _schema())

    # Crashed outcome triggers run_outcome_incomplete WARN and falls back to signals.exit_code
    m1["signals"] = {"signals_received": [], "exit_code": 137, "capture_state": {"status": "complete"}}
    report = assess_manifest_reproducibility(m1)
    incomplete = [f for f in report["findings"] if f["code"] == "run_outcome_incomplete"]
    assert len(incomplete) == 1
    assert incomplete[0]["details"]["outcome"] == "crashed"
    assert incomplete[0]["details"]["exit_code"] == 137

    # 2. Fallback manifest with missing lock_data fields derives run_id and started_at_utc
    run_dir2 = tmp_path / "pubrun-train-20261126T000000Z-999998-crsh0002"
    run_dir2.mkdir()
    close_out_crashed_run(run_dir2, {})
    m2 = json.loads((run_dir2 / "manifest.json").read_text(encoding="utf-8"))
    assert m2["run"]["run_id"] == "crsh0002"
    assert isinstance(m2["timing"]["started_at_utc"], float)
    jsonschema.validate(m2, _schema())


def test_large_script_sha256_skipped_and_early_ghost_and_resources_conform(tmp_path, monkeypatch):
    """Scripts >1 MiB (sha256_skipped), early ghost full manifest, and system_memory/io_counters conform."""
    from pubrun.tracker import Run

    manifest = _make_manifest(tmp_path)
    manifest["invocation"]["script"] = {
        "path": str(tmp_path / "big.py"),
        "real_path": str(tmp_path / "big.py"),
        "basename": "big.py",
        "size": 2_000_000,
        "mtime": 1700000000.0,
        "sha256_skipped": "file exceeds 1MB",
    }
    manifest["invocation"]["inputs"] = [
        {
            "arg_index": 1,
            "path": str(tmp_path / "huge.bin"),
            "real_path": str(tmp_path / "huge.bin"),
            "is_dir": False,
            "size": 200_000_000,
            "mtime": 1700000000.0,
            "ctime": 1700000000.0,
            "md5": None,
            "md5_skipped": "file exceeds 104857600 bytes",
        }
    ]
    manifest["filesystem"] = {
        "output_dir": {
            "path": str(tmp_path),
            "mount_point": "/",
            "fstype": "ext4",
            "is_network": False,
        },
        "run_dir": {
            "path": str(tmp_path / "run"),
            "capture_state": {"status": "failed", "detail": "no matching mount"},
        },
        "capture_state": {"status": "complete"},
    }
    manifest["resources"] = {
        "peak_rss_bytes": 1024 * 1024,
        "system_memory": {
            "start": {"total_bytes": 8 * 1024**3, "available_bytes": 5 * 1024**3},
            "last": {"total_bytes": 8 * 1024**3, "available_bytes": 4 * 1024**3},
            "min_available": {"total_bytes": 8 * 1024**3, "available_bytes": 4 * 1024**3},
        },
        "io_counters": {
            "start": {"rchar": 0, "wchar": 0, "read_bytes": 0, "write_bytes": 0},
            "last": {"rchar": 8192, "wchar": 4096, "read_bytes": 4096, "write_bytes": 2048},
            "delta": {"rchar": 8192, "wchar": 4096, "read_bytes": 4096, "write_bytes": 2048},
        },
        "capture_state": {"status": "complete"},
    }
    jsonschema.validate(manifest, _schema())

    # Early ghost mode (mkdir fails before bootstrap) emits full schema-valid manifest dict
    orig_mkdir = Path.mkdir

    def _fail_run_mkdir(self, *args, **kwargs):
        if "pubrun-" in str(self):
            raise PermissionError("ro")
        return orig_mkdir(self, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", _fail_run_mkdir)
    ghost = Run(overrides={"core": {"output_dir": str(tmp_path / "ro_runs")}})
    try:
        assert ghost._outcome == "ghost"
        ghost_dict = ghost.to_manifest_dict()
        jsonschema.validate(ghost_dict, _schema())
    finally:
        ghost.stop()


def test_crashed_run_sanitizes_invalid_pid_and_populates_started_at_utc(tmp_path):
    """close_out_crashed_run coerces negative/bad pid to None and populates missing started_at_utc."""
    from pubrun.status import close_out_crashed_run

    # 1. Fallback manifest with bad/negative pid coerces pid to None and validates.
    run_dir1 = tmp_path / "pubrun-badpid-20261126T000000Z-1-badp0001"
    run_dir1.mkdir()
    close_out_crashed_run(run_dir1, {"pid": -7, "run_id": "badp0001"})
    m1 = json.loads((run_dir1 / "manifest.json").read_text(encoding="utf-8"))
    assert m1["process"]["pid"] is None
    jsonschema.validate(m1, _schema())

    # 2. Existing non-terminal manifest missing timing.started_at_utc gets populated.
    run_dir2 = tmp_path / "pubrun-notime-20261126T000000Z-2-notm0002"
    run_dir2.mkdir()
    m_partial = _make_manifest(tmp_path)
    m_partial["status"] = {"outcome": "running", "capture_state": {"status": "partial"}}
    m_partial["timing"] = {"capture_state": {"status": "partial"}}
    (run_dir2 / "manifest.json").write_text(json.dumps(m_partial), encoding="utf-8")
    close_out_crashed_run(run_dir2, {"pid": 99999999})
    m2 = json.loads((run_dir2 / "manifest.json").read_text(encoding="utf-8"))
    assert m2["status"]["outcome"] == "crashed"
    assert isinstance(m2["timing"]["started_at_utc"], float)
    jsonschema.validate(m2, _schema())


def test_harness_dumps_compact_strict_sanitizes_non_finite_floats():
    """Benchmark strict JSON serializer replaces NaN/Inf with null and rejects raw NaN."""
    from pubrun._bench.harness import _dumps_compact_strict

    raw = {"ok": 1.25, "nan": float("nan"), "inf": float("inf"), "nested": [float("-inf")]}
    text = _dumps_compact_strict(raw)
    assert "NaN" not in text and "Infinity" not in text
    assert json.loads(text) == {"ok": 1.25, "nan": None, "inf": None, "nested": [None]}


def test_scheduler_and_group_id_conform_to_schema(tmp_path, monkeypatch):
    """Slurm runs (complete and crash-closeout) and non-Slurm runs validate against manifest.schema.json (86duv-tig80)."""
    from pubrun.status import close_out_crashed_run

    schema = _schema()

    # 1. Non-Slurm run omits scheduler and group_id and conforms
    non_slurm_dir = tmp_path / "non_slurm"
    non_slurm_dir.mkdir()
    non_slurm = _make_manifest(non_slurm_dir)
    assert "scheduler" not in non_slurm
    assert "group_id" not in non_slurm["run"]
    jsonschema.validate(non_slurm, schema)

    # 2. Real Slurm run with group_id conforms
    monkeypatch.setenv("SLURM_JOB_ID", "2352979_42")
    monkeypatch.setenv("SLURM_ARRAY_JOB_ID", "2352979")
    monkeypatch.setenv("SLURM_ARRAY_TASK_ID", "42")
    monkeypatch.setenv("SLURM_ARRAY_TASK_COUNT", "500")
    monkeypatch.setenv("SLURM_JOB_NAME", "rdl-step01A")
    monkeypatch.setenv("SLURM_JOB_PARTITION", "gpu")
    slurm_dir = tmp_path / "slurm_run"
    slurm_dir.mkdir()
    slurm_manifest = _make_manifest(slurm_dir, group="exp-grid-1")
    assert slurm_manifest["scheduler"]["kind"] == "slurm"
    assert slurm_manifest["scheduler"]["array_task_count"] == 500
    assert slurm_manifest["run"]["group_id"] == "exp-grid-1"
    jsonschema.validate(slurm_manifest, schema)

    # 3. Crash-closeout manifest preserving scheduler (partial) and group_id conforms
    crashed_dir = tmp_path / "pubrun-crash-20261128T100000Z-999998-c0ffee01"
    crashed_dir.mkdir()
    close_out_crashed_run(
        crashed_dir,
        {
            "pid": 999998,
            "run_id": "c0ffee01",
            "scheduler": {
                "kind": "slurm",
                "job_id": "2352979_43",
                "array_job_id": "2352979",
                "array_task_id": "43",
                "job_name": "rdl-step01A",
            },
            "group_id": "exp-grid-1",
        },
    )
    crashed_m = json.loads((crashed_dir / "manifest.json").read_text(encoding="utf-8"))
    assert crashed_m["scheduler"]["capture_state"]["status"] == "partial"
    jsonschema.validate(crashed_m, schema)

    # 4. Negative schema checks: unknown kind, extra property, negative array_task_count
    bad_kind = copy.deepcopy(slurm_manifest)
    bad_kind["scheduler"]["kind"] = "grid_unknown"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad_kind, schema)

    bad_extra = copy.deepcopy(slurm_manifest)
    bad_extra["scheduler"]["unexpected_field"] = "nope"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad_extra, schema)

    bad_neg = copy.deepcopy(slurm_manifest)
    bad_neg["scheduler"]["array_task_count"] = -1
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad_neg, schema)


def _make_exec_manifest_base():
    """Return a minimal schema-valid exec manifest fixture derived from sample_manifest.json."""
    fixture = _SCHEMA_PATH.parent.parent / "tests" / "fixtures" / "sample_manifest.json"
    manifest = json.loads(fixture.read_text(encoding="utf-8"))
    manifest["run"]["parent_run_id"] = "parent01"
    manifest["invocation"] = {
        "argv": ["/usr/bin/mytool", "--threads", "4"],
        "command_line": "/usr/bin/mytool --threads 4",
        "rerun_command": "cd /tmp && /usr/bin/mytool --threads 4",
        "entrypoint_type": "exec",
        "working_directory": {"path": "/tmp", "real_path": "/tmp"},
        "script": {},
        "inputs": [],
        "executable": {
            "invoked": "mytool",
            "path": "/usr/bin/mytool",
            "real_path": "/usr/bin/mytool",
            "basename": "mytool",
            "size_bytes": 65536,
            "mtime": 1715280000.5,
            "ctime": 1715280000.0,
            "sha256": "a" * 64,
            "sha256_skipped": None,
            "format": "elf",
            "shebang": None,
            "version": "mytool 1.2.3",
            "container": None,
            "capture_state": {"status": "complete"},
        },
        "capture_state": {"status": "complete"},
    }
    manifest["python"] = {
        "capture_state": {"status": "suppressed", "detail": "non-Python exec wrapper"},
    }
    manifest["packages"] = {
        "capture_state": {"status": "suppressed", "detail": "non-Python exec wrapper"},
    }
    manifest["resources"] = {
        "scope": "tree",
        "peak_rss_bytes": 4_194_304,
        "end_rss_bytes": 2_097_152,
        "peak_cpu_percent": 45.2,
        "peak_tree_rss_bytes": 12_582_912,
        "end_tree_rss_bytes": 6_291_456,
        "peak_tree_cpu_percent": 140.5,
        "capture_state": {"status": "complete"},
    }
    manifest["data_files"] = {
        "inputs": [
            {
                "path": "/tmp/in.parquet",
                "size_bytes": 1024,
                "sha256": "b" * 64,
                "registration_source": "register_input",
            }
        ],
        "outputs": [
            {
                "path": "/tmp/out.csv",
                "size_bytes": 512,
                "sha256": "c" * 64,
                "registration_source": "register_output",
            }
        ],
        "mixed": [],
    }
    return manifest


@pytest.mark.parametrize(
    "executable_override",
    [
        pytest.param(
            {"format": "elf", "shebang": None, "container": None},
            id="native-elf",
        ),
        pytest.param(
            {
                "invoked": "/opt/homebrew/bin/duckdb",
                "path": "/opt/homebrew/bin/duckdb",
                "real_path": "/opt/homebrew/Cellar/duckdb/1.0/bin/duckdb",
                "basename": "duckdb",
                "format": "mach-o",
                "sha256": None,
                "sha256_skipped": "file exceeds 67108864 bytes",
                "container": None,
            },
            id="native-mach-o-skipped-hash",
        ),
        pytest.param(
            {
                "invoked": "tool.exe",
                "path": "C:\\tools\\tool.exe",
                "real_path": "C:\\tools\\tool.exe",
                "basename": "tool.exe",
                "format": "pe",
                "container": None,
            },
            id="native-pe",
        ),
        pytest.param(
            {
                "invoked": "./run_pipeline.sh",
                "path": "/work/run_pipeline.sh",
                "real_path": "/work/run_pipeline.sh",
                "basename": "run_pipeline.sh",
                "size_bytes": 420,
                "format": "script",
                "shebang": "#!/usr/bin/env bash",
                "version": None,
                "container": None,
            },
            id="script-with-shebang",
        ),
        pytest.param(
            {
                "invoked": "apptainer",
                "path": "/usr/bin/apptainer",
                "real_path": "/usr/bin/apptainer",
                "basename": "apptainer",
                "format": "elf",
                "version": "apptainer version 1.3.0",
                "container": {
                    "runtime": "apptainer",
                    "subcommand": "exec",
                    "image": "analysis.sif",
                    "image_path": "/work/images/analysis.sif",
                    "image_size_bytes": 524_288_000,
                    "image_mtime": 1715270000.0,
                    "image_sha256": None,
                    "image_sha256_skipped": "file exceeds 67108864 bytes",
                },
            },
            id="container-apptainer-sif",
        ),
        pytest.param(
            {
                "invoked": "docker",
                "path": "/usr/bin/docker",
                "real_path": "/usr/bin/docker",
                "basename": "docker",
                "format": "elf",
                "container": {
                    "runtime": "docker",
                    "subcommand": "run",
                    "image": "ghcr.io/org/tool:1.4",
                    "image_path": None,
                    "image_size_bytes": None,
                    "image_mtime": None,
                    "image_sha256": None,
                    "image_sha256_skipped": None,
                },
            },
            id="container-docker-image",
        ),
    ],
)
def test_exec_manifest_contract_conforms_to_schema(executable_override):
    """Exec manifests with executable identity, parent_run_id, suppressed python/packages,
    tree resources, and data_files validate against schemas/manifest.schema.json."""
    schema = _schema()
    manifest = _make_exec_manifest_base()
    manifest["invocation"]["executable"].update(executable_override)
    jsonschema.validate(manifest, schema)


@pytest.mark.parametrize(
    "mutator",
    [
        pytest.param(
            lambda m: m["invocation"]["executable"].__setitem__("unexpected_exec_key", 1),
            id="unknown-executable-key",
        ),
        pytest.param(
            lambda m: m["invocation"]["executable"].__setitem__(
                "container", {"runtime": "docker", "bogus_container_key": True}
            ),
            id="unknown-container-key",
        ),
        pytest.param(
            lambda m: m["invocation"]["executable"].__setitem__("size_bytes", -1),
            id="negative-size-bytes",
        ),
        pytest.param(
            lambda m: m["invocation"]["executable"].__setitem__(
                "container", {"runtime": "apptainer", "image_size_bytes": -10}
            ),
            id="negative-container-image-size-bytes",
        ),
        pytest.param(
            lambda m: m["invocation"]["executable"].__setitem__("format", "wasm"),
            id="invalid-format-enum",
        ),
        pytest.param(
            lambda m: m["invocation"]["executable"].pop("capture_state"),
            id="missing-executable-capture-state",
        ),
        pytest.param(
            lambda m: m["invocation"]["executable"].__setitem__("container", "docker://alpine"),
            id="non-object-container",
        ),
        pytest.param(
            lambda m: m["invocation"]["executable"].__setitem__(
                "container", {"runtime": "apptainer", "image_size_bytes": "big"}
            ),
            id="non-integer-image-size-bytes",
        ),
    ],
)
def test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values(mutator):
    """Negative conformance checks: unknown keys, missing capture_state, and invalid
    values inside invocation.executable or invocation.executable.container must fail."""
    schema = _schema()
    manifest = _make_exec_manifest_base()
    mutator(manifest)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(manifest, schema)
