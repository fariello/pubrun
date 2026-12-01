"""Behavioral unit and integration tests for pubrun.bundle.export (IPD e2nz8u)."""
from __future__ import annotations

import copy
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import tarfile
from typing import Any, Dict, Optional, Tuple
import zipfile

import pytest

import pubrun.bundle.export as export_mod
from pubrun.bundle import (
    BundleError,
    BundleExportOptions,
    BundleShareSafetyError,
    BundleVerifyResult,
    default_bundle_filename,
    export_bundle,
    infer_bundle_format,
    verify_bundle,
)

_SCHEMA_PATH = Path(__file__).resolve().parent.parent / "schemas" / "manifest.schema.json"
_MANIFEST_SCHEMA = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))


def _fake_tok(prefix: str, fill: str = "a", count: int = 24) -> str:
    return prefix + (fill * count)


def _linux_home(user: str) -> str:
    return "/" + "home" + "/" + user


def _win_home(user: str) -> str:
    return "C:\\" + "Users\\" + user


def _make_schema_valid_manifest(
    run_id: str = "20261128_180000_ab12cd34",
    *,
    username: str = "alice",
    hostname: str = "compute-07.hpc.example.edu",
    meta_ref: Optional[str] = None,
    suppress_host_and_hardware: bool = False,
) -> Dict[str, Any]:
    home = _linux_home(username)
    ghp_tok = _fake_tok("ghp_")
    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {
            "run_id": run_id,
            "run_label": f"training run by {username} on {hostname}",
            "library_version": "1.4.0",
            "capture_state": {"status": "complete"},
        },
        "timing": {
            "started_at_utc": 1732795200.0,
            "ended_at_utc": 1732795242.0,
            "elapsed_seconds": 42.0,
            "capture_state": {"status": "complete"},
        },
        "invocation": {
            "argv": [f"{home}/proj/train.py", "--token", ghp_tok, "--epochs", "5"],
            "command_line": f"python {home}/proj/train.py --host {hostname}",
            "entrypoint_type": "script",
            "script": {
                "path": f"{home}/proj/train.py",
                "real_path": f"{home}/proj/train.py",
                "basename": "train.py",
                "sha256": "1" * 64,
                "size": 1024,
            },
            "working_directory": {
                "path": f"{home}/proj",
                "real_path": f"{home}/proj",
            },
            "capture_state": {"status": "complete"},
        },
        "capture": {
            "output_base_dir": f"{home}/runs",
            "run_dir": f"{home}/runs/{run_id}",
            "console_capture_mode": "standard",
            "capture_state": {"status": "complete"},
        },
        "status": {
            "outcome": "completed",
            "exit_code": 0,
            "capture_state": {"status": "complete"},
        },
        "process": {
            "pid": 12345,
            "ppid": 1000,
            "user": {
                "username": {"representation": "plain", "value": username},
                "uid": 1001,
                "gid": 1001,
            },
            "capture_state": {"status": "complete"},
        },
        "host": {
            "os_name": "Linux",
            "os_version": "6.6.0",
            "hostname": hostname,
            "capture_state": {
                "status": "suppressed" if suppress_host_and_hardware else "complete"
            },
        },
        "python": {
            "executable": f"{home}/venv/bin/python",
            "version": "3.11.7",
            "implementation": "CPython",
            "prefix": f"{home}/venv",
            "base_prefix": "/usr",
            "virtual_env": f"{home}/venv",
            "sys_path": [f"{home}/proj"],
            "capture_state": {"status": "complete"},
        },
        "packages": {
            "records": [
                {
                    "name": "numpy",
                    "version": "1.26.4",
                    "location": f"{home}/venv/lib/python3.11/site-packages",
                }
            ],
            "capture_state": {"status": "complete"},
        },
        "environment": {
            "variables": [
                {
                    "name": "HOME",
                    "value": {"representation": "plain", "value": home},
                },
                {
                    "name": "API_TOKEN",
                    "value": {"representation": "plain", "value": ghp_tok},
                },
                {
                    "name": "OMP_NUM_THREADS",
                    "value": {"representation": "plain", "value": "4"},
                },
            ],
            "capture_state": {"status": "complete"},
        },
        "git": {
            "repo_root": f"{home}/proj",
            "commit": "a" * 40,
            "branch": "main",
            "dirty": False,
            "remote_url": {
                "representation": "plain",
                "value": "https://github.com/org/science-repo.git",
            },
            "capture_state": {"status": "complete"},
        },
        "hardware": {
            "cpu": {"model": "AMD EPYC 9654", "physical_cores": 64, "logical_cores": 128},
            "memory_total_bytes": 256 * 1024 ** 3,
            "capture_state": {
                "status": "suppressed" if suppress_host_and_hardware else "complete"
            },
        },
        "console": {
            "stdout": {"path": "stdout.log", "captured": True},
            "stderr": {"path": "stderr.log", "captured": True},
        },
        "data_files": {
            "inputs": [
                {
                    "path": f"{home}/datasets/train.csv",
                    "role": "input",
                    "size_bytes": 2048,
                    "sha256": "2" * 64,
                }
            ],
            "outputs": [
                {
                    "path": f"{home}/outputs/metrics.json",
                    "role": "output",
                    "size_bytes": 512,
                    "sha256": "3" * 64,
                }
            ],
            "mixed": [
                {
                    "path": f"{home}/cache/state.db",
                    "role": "input_output",
                    "size_bytes": 1024,
                    "digest": {"algorithm": "sha256", "value": "4" * 64},
                }
            ],
        },
        "artifacts": [
            {
                "role": "output",
                "path": f"{home}/artifacts/model.pt",
                "size_bytes": 4096,
                "hash": {"algorithm": "sha256", "value": "5" * 64},
            }
        ],
    }
    if meta_ref is not None:
        manifest["meta_ref"] = meta_ref
    return manifest


def _populate_run_dir(
    run_dir: Path,
    manifest: Dict[str, Any],
    *,
    include_config: bool = True,
    include_events: bool = True,
    include_reconciliation: bool = False,
    include_methods_md: bool = False,
    include_logs: bool = True,
    include_disallowed: bool = True,
) -> None:
    run_dir.mkdir(parents=True, exist_ok=True)
    home = _linux_home("alice")
    ghp_tok = _fake_tok("ghp_")

    (run_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    if include_config:
        cfg_doc = {
            "core": {"output_dir": f"{home}/runs", "meta_ref": f"{home}/meta.json"},
            "registry": {"state_dir": f"{home}/.pubrun"},
            "report": {"meta_ref_allowed_dirs": [f"{home}/shared"]},
        }
        (run_dir / "config.resolved.json").write_text(
            json.dumps(cfg_doc, indent=2), encoding="utf-8"
        )
    if include_events:
        ev1 = {"event": "phase_start", "name": "train", "note": f"loaded {home}/data.csv"}
        ev2 = {"event": "annotation", "api_key": ghp_tok, "metric": 0.98}
        (run_dir / "events.jsonl").write_text(
            json.dumps(ev1) + "\n" + json.dumps(ev2) + "\n", encoding="utf-8"
        )
    if include_reconciliation:
        rec = {"status": "matched", "note": f"checked on compute-07 at {home}/out"}
        (run_dir / "reconciliation.json").write_text(
            json.dumps(rec, indent=2), encoding="utf-8"
        )
    if include_methods_md:
        (run_dir / "methods.md").write_text(
            f"# Methods\nRan by alice on compute-07 in {home}/proj.\n",
            encoding="utf-8",
        )
    if include_logs:
        (run_dir / "stdout.log").write_text(
            f"Epoch 1 done on compute-07; saved under {home}/out with token {ghp_tok}\n",
            encoding="utf-8",
        )
        (run_dir / "stderr.log").write_text("No warnings.\n", encoding="utf-8")
    if include_disallowed:
        (run_dir / ".pubrun.lock").write_text("pid=12345\n", encoding="utf-8")
        (run_dir / "phase.prof").write_bytes(b"\x00\x01\x02binary-profile")
        (run_dir / "secret.txt").write_text(
            f"untracked secret {ghp_tok} {home}/private\n", encoding="utf-8"
        )


def _tamper_zip(
    src_zip: Path,
    dst_zip: Path,
    *,
    modify: Optional[Dict[str, bytes]] = None,
    remove: Tuple[str, ...] = (),
    add: Optional[Dict[str, bytes]] = None,
    raw_entries: Optional[Tuple[Tuple[zipfile.ZipInfo, bytes], ...]] = None,
) -> Path:
    with zipfile.ZipFile(src_zip, "r") as zin, zipfile.ZipFile(
        dst_zip, "w", compression=zipfile.ZIP_DEFLATED
    ) as zout:
        for info in zin.infolist():
            if info.filename in remove:
                continue
            payload = (
                modify[info.filename]
                if modify and info.filename in modify
                else zin.read(info.filename)
            )
            new_info = zipfile.ZipInfo(filename=info.filename, date_time=info.date_time)
            new_info.create_system = info.create_system
            new_info.external_attr = info.external_attr
            zout.writestr(new_info, payload, compress_type=zipfile.ZIP_DEFLATED)
        if add:
            for name, payload in add.items():
                zi = zipfile.ZipInfo(filename=name, date_time=(2026, 11, 28, 0, 0, 0))
                zi.create_system = 3
                zi.external_attr = (0o100644 & 0xFFFF) << 16
                zout.writestr(zi, payload, compress_type=zipfile.ZIP_DEFLATED)
        if raw_entries:
            for zi, payload in raw_entries:
                zout.writestr(zi, payload, compress_type=zipfile.ZIP_DEFLATED)
    return dst_zip


@pytest.mark.parametrize("fmt", ["zip", "tar.gz"])
@pytest.mark.parametrize("ro_crate", [False, True])
def test_single_run_export_and_verify_roundtrip(
    tmp_path: Path, fmt: str, ro_crate: bool
) -> None:
    jsonschema = pytest.importorskip("jsonschema")
    run_dir = tmp_path / "run_1"
    manifest = _make_schema_valid_manifest("20261128_180000_ab12cd34")
    _populate_run_dir(
        run_dir,
        manifest,
        include_reconciliation=True,
        include_methods_md=False,
        include_logs=True,
        include_disallowed=True,
    )

    ext = "tar.gz" if fmt == "tar.gz" else "zip"
    out_path = tmp_path / f"bundle.{ext}"
    result = export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=out_path,
            format=fmt,
            ro_crate=ro_crate,
            license_id="Apache-2.0" if ro_crate else None,
            include_logs=True,
            include_events=True,
            created_at_utc=1732800000.0,
        ),
    )

    assert result.output_path == out_path
    assert result.format == fmt
    assert result.share_safe is True
    assert result.ro_crate is ro_crate
    assert result.run_ids == ("20261128_180000_ab12cd34",)
    assert result.archive_bytes == out_path.stat().st_size
    assert out_path.exists()

    verify_res = verify_bundle(out_path)
    assert verify_res.valid is True, verify_res.errors
    assert verify_res.share_safe is True, verify_res.share_safety_findings
    assert verify_res.format == fmt
    assert verify_res.ro_crate_present is ro_crate
    assert verify_res.ro_crate_valid is (True if ro_crate else None)
    assert verify_res.file_count == result.file_count
    assert verify_res.run_ids == ("20261128_180000_ab12cd34",)

    # Inspect archive members, schema validity, allowlisting, and archive headers.
    prefix = "runs/20261128_180000_ab12cd34"
    if fmt == "zip":
        with zipfile.ZipFile(out_path, "r") as zf:
            names = set(zf.namelist())
            for zi in zf.infolist():
                assert (zi.external_attr >> 16) == 0o100644
            extracted_manifest = json.loads(zf.read(f"{prefix}/manifest.json").decode("utf-8"))
    else:
        raw_hdr = out_path.read_bytes()[:10]
        assert raw_hdr[:2] == b"\x1f\x8b"
        assert (raw_hdr[3] & 0x08) == 0  # zero gzip FNAME flag
        with tarfile.open(out_path, "r:gz") as tf:
            members = tf.getmembers()
            names = {m.name for m in members}
            for m in members:
                assert m.uid == 0
                assert m.gid == 0
                assert m.uname == ""
                assert m.gname == ""
                assert m.mode == 0o644
            mf_fh = tf.extractfile(f"{prefix}/manifest.json")
            assert mf_fh is not None
            extracted_manifest = json.loads(mf_fh.read().decode("utf-8"))

    # Allowlisted + auto-generated methods.md included; disallowed excluded.
    assert f"{prefix}/manifest.json" in names
    assert f"{prefix}/config.resolved.json" in names
    assert f"{prefix}/events.jsonl" in names
    assert f"{prefix}/reconciliation.json" in names
    assert f"{prefix}/methods.md" in names
    assert f"{prefix}/stdout.log" in names
    assert f"{prefix}/stderr.log" in names
    assert f"{prefix}/.pubrun.lock" not in names
    assert f"{prefix}/phase.prof" not in names
    assert f"{prefix}/secret.txt" not in names

    # Bundled manifest.json must validate against schemas/manifest.schema.json.
    jsonschema.validate(instance=extracted_manifest, schema=_MANIFEST_SCHEMA)


def test_multi_run_colliding_run_id_and_no_events_option(tmp_path: Path) -> None:
    run_a = tmp_path / "run_a"
    run_b = tmp_path / "run_b"
    m = _make_schema_valid_manifest("20261128_180000_dup12345")
    _populate_run_dir(run_a, copy.deepcopy(m), include_methods_md=True, include_logs=False)
    _populate_run_dir(run_b, copy.deepcopy(m), include_methods_md=True, include_logs=False)

    out_path = tmp_path / "multi.zip"
    res = export_bundle(
        [run_a, run_b],
        BundleExportOptions(
            output_path=out_path,
            ro_crate=True,
            include_events=False,
            include_logs=False,
            created_at_utc=1732800000.0,
        ),
    )
    assert res.run_ids == ("20261128_180000_dup12345", "20261128_180000_dup12345-2")

    vres = verify_bundle(out_path)
    assert vres.valid is True, vres.errors
    assert vres.ro_crate_valid is True

    with zipfile.ZipFile(out_path, "r") as zf:
        names = set(zf.namelist())
        assert "runs/20261128_180000_dup12345/manifest.json" in names
        assert "runs/20261128_180000_dup12345-2/manifest.json" in names
        assert not any(n.endswith("/events.jsonl") for n in names)


def test_parent_meta_ref_hydration_strips_is_hydrated_and_scrubs_both_hosts(
    tmp_path: Path,
) -> None:
    jsonschema = pytest.importorskip("jsonschema")
    run_dir = tmp_path / "child_run"
    run_dir.mkdir()

    # Parent meta.json in same directory (allowed by default policy) with distinct hostname.
    parent_host = "head-node-99.cluster.example.edu"
    child_host = "compute-07.hpc.example.edu"
    parent_home = _linux_home("parentuser")
    parent_meta = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-meta-snapshot",
        "timing": {"started_at_utc": 1732795100.0},
        "host": {
            "os_name": "Linux",
            "os_version": "6.6.0",
            "hostname": parent_host,
            "capture_state": {"status": "complete"},
        },
        "hardware": {
            "cpu": {"model": "Intel Xeon Gold 6430", "physical_cores": 32, "logical_cores": 64},
            "memory_total_bytes": 512 * 1024 ** 3,
            "capture_state": {"status": "complete"},
        },
        "environment": {
            "variables": [
                {"name": "HOME", "value": {"representation": "plain", "value": parent_home}}
            ],
            "capture_state": {"status": "complete"},
        },
    }
    (run_dir / "meta.json").write_text(json.dumps(parent_meta), encoding="utf-8")

    child_manifest = _make_schema_valid_manifest(
        "20261128_180000_hyd00001",
        hostname=child_host,
        meta_ref="meta.json",
        suppress_host_and_hardware=True,
    )
    # Include parent hostname inside an event line to prove cross-manifest scrubbing.
    _populate_run_dir(run_dir, child_manifest, include_logs=False, include_disallowed=False)
    (run_dir / "events.jsonl").write_text(
        json.dumps({"event": "note", "msg": f"parent={parent_host} child={child_host}"}) + "\n",
        encoding="utf-8",
    )

    out_path = tmp_path / "hydrated.tar.gz"
    res = export_bundle(
        [run_dir],
        BundleExportOptions(output_path=out_path, ro_crate=True, created_at_utc=1732800000.0),
    )
    assert res.share_safe is True

    vres = verify_bundle(out_path)
    assert vres.valid is True, vres.errors

    with tarfile.open(out_path, "r:gz") as tf:
        mf_bytes = tf.extractfile("runs/20261128_180000_hyd00001/manifest.json")
        bm_bytes = tf.extractfile("bundle_manifest.json")
        ev_bytes = tf.extractfile("runs/20261128_180000_hyd00001/events.jsonl")
        assert mf_bytes is not None and bm_bytes is not None and ev_bytes is not None
        bundled_manifest = json.loads(mf_bytes.read().decode("utf-8"))
        bundle_manifest = json.loads(bm_bytes.read().decode("utf-8"))
        events_text = ev_bytes.read().decode("utf-8")

    # Hardware was inherited from parent, and transient `is_hydrated` was stripped.
    assert bundled_manifest["hardware"]["cpu"]["model"] == "Intel Xeon Gold 6430"
    assert "is_hydrated" not in bundled_manifest["hardware"]
    assert "is_hydrated" not in bundled_manifest["host"]
    assert bundled_manifest["meta_ref"] == "<redacted>"
    jsonschema.validate(instance=bundled_manifest, schema=_MANIFEST_SCHEMA)

    # Both parent and child hostnames were scrubbed everywhere.
    all_text = json.dumps(bundled_manifest) + json.dumps(bundle_manifest) + events_text
    assert parent_host not in all_text
    assert "head-node-99" not in all_text
    assert child_host not in all_text
    assert "compute-07" not in all_text

    run_entry = bundle_manifest["runs"][0]
    assert run_entry["hydration_status"] == "hydrated"
    assert "hardware" in run_entry["inherited_sections"]
    assert "meta_ref" not in run_entry
    assert "resolved_path" not in run_entry


def test_policy_blocked_external_meta_ref_is_not_read_and_stays_share_safe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("PUBRUN_REPORT_ALLOW_EXTERNAL_META_REF", raising=False)
    monkeypatch.delenv("PUBRUN_REPORT_META_REF_ALLOWED_DIRS", raising=False)

    # Create a real external meta.json outside run_dir and also test a /home/alice/... ref.
    outside_dir = tmp_path / "outside"
    outside_dir.mkdir()
    outside_meta = outside_dir / "meta.json"
    outside_meta.write_text(
        json.dumps(
            {
                "schema_version": "1.0",
                "manifest_type": "pubrun-meta-snapshot",
                "hardware": {
                    "cpu": {"model": "FORBIDDEN_EXTERNAL_CPU"},
                    "capture_state": {"status": "complete"},
                },
            }
        ),
        encoding="utf-8",
    )

    run_dir = tmp_path / "child_blocked"
    blocked_ref = _linux_home("alice") + "/external/meta.json"
    child_manifest = _make_schema_valid_manifest(
        "20261128_180000_blk00001",
        meta_ref=blocked_ref,
        suppress_host_and_hardware=True,
    )
    _populate_run_dir(run_dir, child_manifest, include_logs=False, include_disallowed=False)

    out_path = tmp_path / "blocked.zip"
    res = export_bundle(
        [run_dir],
        BundleExportOptions(output_path=out_path, created_at_utc=1732800000.0),
    )
    assert res.share_safe is True
    assert len(res.warnings) >= 1
    assert blocked_ref not in " ".join(res.warnings)
    assert "alice" not in " ".join(res.warnings)

    vres = verify_bundle(out_path)
    assert vres.valid is True, vres.errors

    with zipfile.ZipFile(out_path, "r") as zf:
        bm_text = zf.read("bundle_manifest.json").decode("utf-8")
        mf_doc = json.loads(zf.read("runs/20261128_180000_blk00001/manifest.json").decode("utf-8"))

    bm_doc = json.loads(bm_text)
    assert bm_doc["runs"][0]["hydration_status"] == "blocked_by_policy"
    assert blocked_ref not in bm_text
    assert "alice" not in bm_text
    assert mf_doc["meta_ref"] == "<redacted>"
    assert mf_doc["hardware"]["cpu"]["model"] != "FORBIDDEN_EXTERNAL_CPU"


def test_allowlist_rejects_symlink_escape_and_oversized_logs(tmp_path: Path) -> None:
    outside = tmp_path / "outside_secret.txt"
    outside.write_text('{"event": "escape"}\n', encoding="utf-8")

    # 1. Symlinked allowlisted file escaping run_dir raises BundleError.
    run_sym = tmp_path / "run_symlink"
    _populate_run_dir(
        run_sym,
        _make_schema_valid_manifest("20261128_180000_sym00001"),
        include_events=False,
        include_logs=False,
    )
    try:
        os.symlink(outside, run_sym / "events.jsonl")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not supported in this environment")

    with pytest.raises(BundleError, match="symlink"):
        export_bundle(
            [run_sym],
            BundleExportOptions(output_path=tmp_path / "sym.zip", include_events=True),
        )
    assert not (tmp_path / "sym.zip").exists()

    # 2. Oversized log file exceeding max_log_bytes raises BundleError.
    run_big = tmp_path / "run_biglog"
    _populate_run_dir(
        run_big,
        _make_schema_valid_manifest("20261128_180000_log00001"),
        include_logs=False,
    )
    (run_big / "stdout.log").write_text("x" * 2048, encoding="utf-8")

    with pytest.raises(BundleError, match="max_log_bytes"):
        export_bundle(
            [run_big],
            BundleExportOptions(
                output_path=tmp_path / "biglog.zip",
                include_logs=True,
                max_log_bytes=512,
            ),
        )
    assert not (tmp_path / "biglog.zip").exists()


@pytest.mark.parametrize("leak_kind", ["home_path", "token"])
def test_fail_closed_gate_refuses_injected_leak_and_writes_zero_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, leak_kind: str
) -> None:
    run_dir = tmp_path / "run_leak"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest("20261128_180000_lek00001"),
        include_logs=False,
    )

    real_redact = export_mod.redact_manifest_for_bundle
    leaked_val = (
        _linux_home("alice") + "/secret/file.txt"
        if leak_kind == "home_path"
        else _fake_tok("ghp_", "z", 28)
    )

    def _leaky_redact(manifest: Dict[str, Any], **kwargs: Any) -> Tuple[Dict[str, Any], Dict[str, int]]:
        redacted, counts = real_redact(manifest, **kwargs)
        redacted.setdefault("run", {})["run_label"] = f"leaked {leaked_val}"
        return redacted, counts

    monkeypatch.setattr(export_mod, "redact_manifest_for_bundle", _leaky_redact)

    out_dir = tmp_path / "dest"
    out_dir.mkdir()
    out_path = out_dir / "refused.zip"

    with pytest.raises(BundleShareSafetyError) as exc_info:
        export_bundle([run_dir], BundleExportOptions(output_path=out_path))

    exc = exc_info.value
    assert exc.report.safe is False
    assert len(exc.report.findings) >= 1
    assert leaked_val not in str(exc)
    for finding in exc.report.findings:
        assert leaked_val not in finding.message
        assert leaked_val not in finding.location
    assert not out_path.exists()
    assert list(out_dir.iterdir()) == []  # zero leftover .tmp files


def test_overwrite_protection_format_inference_and_default_filename(tmp_path: Path) -> None:
    assert infer_bundle_format(Path("out.zip"), None) == "zip"
    assert infer_bundle_format(Path("out.tar.gz"), None) == "tar.gz"
    assert infer_bundle_format(Path("out.tgz"), None) == "tar.gz"
    assert infer_bundle_format(None, None) == "zip"
    assert infer_bundle_format(Path("out.zip"), "tar.gz") == "tar.gz"
    with pytest.raises(ValueError, match="Unsupported bundle format"):
        infer_bundle_format(None, "rar")

    assert (
        default_bundle_filename(["20261128_180000_ab12cd34"], "zip")
        == "pubrun-bundle-20261128_180000_ab12cd34.zip"
    )
    assert (
        default_bundle_filename(["r1", "r2"], "tar.gz", created_at_utc=1732800000.0)
        == "pubrun-bundle-2runs-20241128-132000Z.tar.gz"
    )
    assert default_bundle_filename(
        ["r1", "r2"], "tar.gz", created_at_utc=1732800000.0
    ) == default_bundle_filename(["r1", "r2"], "tar.gz", created_at_utc=1732800000.0)

    run_dir = tmp_path / "run_ow"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest("20261128_180000_ow000001"),
        include_logs=False,
    )
    out_path = tmp_path / "existing.zip"
    export_bundle([run_dir], BundleExportOptions(output_path=out_path))

    with pytest.raises(FileExistsError):
        export_bundle([run_dir], BundleExportOptions(output_path=out_path, force=False))

    res = export_bundle([run_dir], BundleExportOptions(output_path=out_path, force=True))
    assert res.output_path == out_path


def test_verify_bundle_detects_integrity_rocrate_and_security_failures(
    tmp_path: Path,
) -> None:
    run_dir = tmp_path / "run_v"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest("20261128_180000_ver00001"),
        include_logs=False,
    )
    valid_zip = tmp_path / "valid.zip"
    export_bundle(
        [run_dir],
        BundleExportOptions(output_path=valid_zip, ro_crate=True, created_at_utc=1732800000.0),
    )
    assert verify_bundle(valid_zip).valid is True

    # 1. Missing archive, directory path, corrupt archive
    for bad_path in (tmp_path / "missing.zip", tmp_path):
        res = verify_bundle(bad_path)
        assert isinstance(res, BundleVerifyResult)
        assert res.valid is False
        assert res.errors

    corrupt = tmp_path / "corrupt.zip"
    corrupt.write_bytes(b"not a valid zip or gzip archive")
    res_corrupt = verify_bundle(corrupt)
    assert res_corrupt.valid is False
    assert res_corrupt.errors

    # 2. Tampered content (SHA-256 mismatch)
    tampered = _tamper_zip(
        valid_zip,
        tmp_path / "tampered.zip",
        modify={"runs/20261128_180000_ver00001/methods.md": b"tampered methods\n"},
    )
    res_tampered = verify_bundle(tampered)
    assert res_tampered.valid is False
    assert any("SHA-256" in e or "Size mismatch" in e for e in res_tampered.errors)

    # 3. Missing declared member
    missing_member = _tamper_zip(
        valid_zip,
        tmp_path / "missing_member.zip",
        remove=("runs/20261128_180000_ver00001/methods.md",),
    )
    res_missing = verify_bundle(missing_member)
    assert res_missing.valid is False
    assert any("Missing declared" in e for e in res_missing.errors)

    # 4. Undeclared extra member
    extra_member = _tamper_zip(
        valid_zip,
        tmp_path / "extra_member.zip",
        add={"runs/20261128_180000_ver00001/sneaky.txt": b"hello\n"},
    )
    res_extra = verify_bundle(extra_member)
    assert res_extra.valid is False
    assert any("Undeclared extra" in e for e in res_extra.errors)

    # 5. ro_crate: true with missing ro-crate-metadata.json
    missing_roc = _tamper_zip(
        valid_zip,
        tmp_path / "missing_roc.zip",
        remove=("ro-crate-metadata.json",),
    )
    res_missing_roc = verify_bundle(missing_roc)
    assert res_missing_roc.valid is False
    assert any("ro-crate-metadata.json" in e for e in res_missing_roc.errors)

    # 6. Invalid RO-Crate graph
    bad_roc = _tamper_zip(
        valid_zip,
        tmp_path / "bad_roc.zip",
        modify={"ro-crate-metadata.json": json.dumps({"@context": "bad", "@graph": []}).encode()},
    )
    res_bad_roc = verify_bundle(bad_roc)
    assert res_bad_roc.valid is False
    assert res_bad_roc.ro_crate_present is True
    assert res_bad_roc.ro_crate_valid is False

    # 7. Zip-slip, backslash, and Windows drive paths
    for bad_name in ("../escape.txt", "runs\\escape.txt", "C:/escape.txt", "/abs.txt"):
        zi = zipfile.ZipInfo(filename=bad_name)
        zi.create_system = 3
        zi.external_attr = (0o100644 & 0xFFFF) << 16
        slip_zip = _tamper_zip(
            valid_zip,
            tmp_path / f"slip_{abs(hash(bad_name))}.zip",
            raw_entries=((zi, b"boom"),),
        )
        res_slip = verify_bundle(slip_zip)
        assert res_slip.valid is False, bad_name

    # 8. Zip symlink member
    sym_zi = zipfile.ZipInfo(filename="runs/20261128_180000_ver00001/link.txt")
    sym_zi.create_system = 3
    sym_zi.external_attr = (0o120777 & 0xFFFF) << 16
    sym_zip = _tamper_zip(valid_zip, tmp_path / "zip_sym.zip", raw_entries=((sym_zi, b"/etc/passwd"),))
    res_sym = verify_bundle(sym_zip)
    assert res_sym.valid is False
    assert any("symlink" in e.lower() for e in res_sym.errors)

    # 9. Duplicate zip member name
    dup_zi = zipfile.ZipInfo(filename="bundle_manifest.json")
    dup_zi.create_system = 3
    dup_zi.external_attr = (0o100644 & 0xFFFF) << 16
    with pytest.warns(UserWarning, match="Duplicate name"):
        dup_zip = _tamper_zip(valid_zip, tmp_path / "dup.zip", raw_entries=((dup_zi, b"{}"),))
    res_dup = verify_bundle(dup_zip)
    assert res_dup.valid is False
    assert any("Duplicate" in e for e in res_dup.errors)

    # 10. Zip decompression bomb exceeding max_uncompressed_bytes & max_members
    bomb_zip = tmp_path / "bomb.zip"
    with zipfile.ZipFile(bomb_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("big.txt", b"A" * (64 * 1024))
    res_bomb = verify_bundle(bomb_zip, max_uncompressed_bytes=4096)
    assert res_bomb.valid is False
    assert any("max_uncompressed_bytes" in e for e in res_bomb.errors)

    res_max_mem = verify_bundle(valid_zip, max_members=1)
    assert res_max_mem.valid is False
    assert any("max_members" in e for e in res_max_mem.errors)

    # 11. Unredacted member bytes with valid SHA-256 checksum
    leaked_text = f"ran in {_linux_home('alice')}/secret with {_fake_tok('ghp_')}\n".encode("utf-8")
    with zipfile.ZipFile(valid_zip, "r") as zf:
        bm = json.loads(zf.read("bundle_manifest.json").decode("utf-8"))
    for entry in bm["files"]:
        if entry["path"].endswith("/methods.md"):
            entry["sha256"] = hashlib.sha256(leaked_text).hexdigest()
            entry["size_bytes"] = len(leaked_text)
    unredacted_zip = _tamper_zip(
        valid_zip,
        tmp_path / "unredacted.zip",
        modify={
            "runs/20261128_180000_ver00001/methods.md": leaked_text,
            "bundle_manifest.json": (json.dumps(bm, indent=2) + "\n").encode("utf-8"),
        },
        remove=("ro-crate-metadata.json",),
    )
    # Also set ro_crate=False so only share-safety fails.
    bm["ro_crate"] = False
    unredacted_zip = _tamper_zip(
        unredacted_zip,
        tmp_path / "unredacted_clean_manifest.zip",
        modify={"bundle_manifest.json": (json.dumps(bm, indent=2) + "\n").encode("utf-8")},
    )
    res_unredacted = verify_bundle(unredacted_zip)
    assert res_unredacted.valid is False
    assert res_unredacted.share_safe is False
    assert len(res_unredacted.share_safety_findings) >= 1


def test_verify_bundle_detects_tar_and_gzip_header_and_link_violations(
    tmp_path: Path,
) -> None:
    def _build_targz(
        path: Path,
        entries: Tuple[Tuple[tarfile.TarInfo, Optional[bytes]], ...],
        *,
        gzip_filename: str = "",
    ) -> Path:
        with open(path, "wb") as raw_f:
            with gzip.GzipFile(filename=gzip_filename, mode="wb", fileobj=raw_f, mtime=0) as gz_f:
                with tarfile.open(fileobj=gz_f, mode="w", format=tarfile.PAX_FORMAT) as tf:
                    for ti, data in entries:
                        if data is not None:
                            ti.size = len(data)
                            tf.addfile(ti, io.BytesIO(data))
                        else:
                            tf.addfile(ti)
        return path

    def _clean_tarinfo(name: str) -> tarfile.TarInfo:
        ti = tarfile.TarInfo(name=name)
        ti.type = tarfile.REGTYPE
        ti.mode = 0o644
        ti.uid = 0
        ti.gid = 0
        ti.uname = ""
        ti.gname = ""
        return ti

    # 1. Tar symlink member
    sym = _clean_tarinfo("runs/r1/link.txt")
    sym.type = tarfile.SYMTYPE
    sym.linkname = "/etc/passwd"
    p_sym = _build_targz(tmp_path / "tar_sym.tar.gz", ((sym, None),))
    res_sym = verify_bundle(p_sym)
    assert res_sym.valid is False
    assert any("symlink" in e.lower() for e in res_sym.errors)

    # 2. Tar hardlink member
    lnk = _clean_tarinfo("runs/r1/hard.txt")
    lnk.type = tarfile.LNKTYPE
    lnk.linkname = "bundle_manifest.json"
    p_lnk = _build_targz(tmp_path / "tar_lnk.tar.gz", ((lnk, None),))
    res_lnk = verify_bundle(p_lnk)
    assert res_lnk.valid is False
    assert any("hardlink" in e.lower() for e in res_lnk.errors)

    # 3. Non-empty uname/gname
    ti_user = _clean_tarinfo("bundle_manifest.json")
    ti_user.uname = "alice"
    ti_user.gname = "staff"
    p_user = _build_targz(tmp_path / "tar_uname.tar.gz", ((ti_user, b"{}"),))
    res_user = verify_bundle(p_user)
    assert res_user.valid is False
    assert any("uname/gname" in e for e in res_user.errors)

    # 4. Non-zero uid/gid
    ti_uid = _clean_tarinfo("bundle_manifest.json")
    ti_uid.uid = 1000
    ti_uid.gid = 1000
    p_uid = _build_targz(tmp_path / "tar_uid.tar.gz", ((ti_uid, b"{}"),))
    res_uid = verify_bundle(p_uid)
    assert res_uid.valid is False
    assert any("uid/gid" in e for e in res_uid.errors)

    # 5. Gzip FNAME header embedded
    ti_ok = _clean_tarinfo("bundle_manifest.json")
    p_fname = _build_targz(
        tmp_path / "gzip_fname.tar.gz",
        ((ti_ok, b"{}"),),
        gzip_filename="leaked-local-name.tar",
    )
    res_fname = verify_bundle(p_fname)
    assert res_fname.valid is False
    assert any("FNAME" in e for e in res_fname.errors)

    # 6. Tar.gz decompression bomb
    ti_bomb = _clean_tarinfo("big.txt")
    p_bomb = _build_targz(tmp_path / "tar_bomb.tar.gz", ((ti_bomb, b"B" * (64 * 1024)),))
    res_bomb = verify_bundle(p_bomb, max_uncompressed_bytes=4096)
    assert res_bomb.valid is False
    assert any("max_uncompressed_bytes" in e for e in res_bomb.errors)

    # 7. Tar PAX header identity override
    ti_pax = _clean_tarinfo("bundle_manifest.json")
    ti_pax.pax_headers = {"uname": "leaked_pax_user"}
    p_pax = _build_targz(tmp_path / "tar_pax.tar.gz", ((ti_pax, b"{}"),))
    res_pax = verify_bundle(p_pax)
    assert res_pax.valid is False
    assert any("uname" in e for e in res_pax.errors)

    # 8. Encrypted zip flag bit rejected without raising
    enc_zip = tmp_path / "encrypted.zip"
    with zipfile.ZipFile(enc_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("bundle_manifest.json", b"{}")
    raw = bytearray(enc_zip.read_bytes())
    # Set bit 0 (encrypted) in local header (offset 6) and central directory header
    raw[6] |= 0x01
    cd_pos = raw.find(b"PK\x01\x02")
    assert cd_pos != -1
    raw[cd_pos + 8] |= 0x01
    enc_zip.write_bytes(bytes(raw))
    res_enc = verify_bundle(enc_zip)
    assert res_enc.valid is False
    assert any("Encrypted" in e for e in res_enc.errors)


def test_custom_redaction_literals_patterns_and_result_to_dict(tmp_path: Path) -> None:
    run_dir = tmp_path / "run_custom"
    manifest = _make_schema_valid_manifest("20261128_180000_cst00001")
    manifest["run"]["run_label"] = "project-apollo PRJ-99421 experiment"
    _populate_run_dir(run_dir, manifest, include_logs=False, include_disallowed=False)

    out_path = tmp_path / "custom.zip"
    res = export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=out_path,
            ro_crate=True,
            redact_literals=("project-apollo",),
            redact_patterns=(r"PRJ-\d+",),
            created_at_utc=1732800000.0,
        ),
    )
    res_dict = res.to_dict()
    assert res_dict["format"] == "zip"
    assert res_dict["share_safe"] is True
    assert res_dict["archive_bytes"] == out_path.stat().st_size

    with zipfile.ZipFile(out_path, "r") as zf:
        mf_text = zf.read("runs/20261128_180000_cst00001/manifest.json").decode("utf-8")
    assert "project-apollo" not in mf_text
    assert "PRJ-99421" not in mf_text

    vres = verify_bundle(out_path)
    assert vres.valid is True
    vdict = vres.to_dict()
    assert vdict["valid"] is True
    assert vdict["share_safe"] is True
    assert vdict["ro_crate_valid"] is True


def test_degenerate_mismatch_hostnames_do_not_poison_identity_context(tmp_path: Path) -> None:
    run_dir = tmp_path / "run_degen_host"
    run_dir.mkdir()
    parent_meta = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-meta-snapshot",
        "host": {
            "os_name": "Linux",
            "hostname": "unknown",
            "capture_state": {"status": "complete"},
        },
        "hardware": {
            "cpu": {"model": "TestCPU", "physical_cores": 8, "logical_cores": 16},
            "capture_state": {"status": "complete"},
        },
    }
    (run_dir / "meta.json").write_text(json.dumps(parent_meta), encoding="utf-8")

    child_manifest = _make_schema_valid_manifest(
        "20261128_180000_dgn00001",
        hostname="compute-07.hpc.example.edu",
        meta_ref="meta.json",
        suppress_host_and_hardware=False,
    )
    child_manifest["hardware"]["capture_state"]["status"] = "suppressed"
    _populate_run_dir(run_dir, child_manifest, include_logs=False, include_disallowed=False)
    (run_dir / "methods.md").write_text(
        "Status was unknown on localhost.\n",
        encoding="utf-8",
    )

    out_path = tmp_path / "degen.zip"
    res = export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=out_path,
            ro_crate=True,
            bundle_name="unknown dataset summary",
            created_at_utc=1732800000.0,
        ),
    )
    assert res.share_safe is True
    vres = verify_bundle(out_path)
    assert vres.valid is True, vres.errors

    with zipfile.ZipFile(out_path, "r") as zf:
        methods_text = zf.read("runs/20261128_180000_dgn00001/methods.md").decode("utf-8")
    assert "unknown" in methods_text
    assert "localhost" in methods_text


def _update_bundle_manifest_files(
    zip_path: Path,
    *,
    modify_files: Optional[Dict[str, bytes]] = None,
    add_files: Optional[Dict[str, bytes]] = None,
) -> bytes:
    """Return updated bundle_manifest.json bytes with refreshed sizes and SHA-256 digests."""
    with zipfile.ZipFile(zip_path, "r") as zf:
        bm = json.loads(zf.read("bundle_manifest.json").decode("utf-8"))
    if modify_files:
        for entry in bm["files"]:
            if entry["path"] in modify_files:
                payload = modify_files[entry["path"]]
                entry["size_bytes"] = len(payload)
                entry["sha256"] = hashlib.sha256(payload).hexdigest()
    if add_files:
        for path, payload in add_files.items():
            bm["files"].append(
                {
                    "path": path,
                    "size_bytes": len(payload),
                    "sha256": hashlib.sha256(payload).hexdigest(),
                    "role": "manifest",
                }
            )
    return (json.dumps(bm, indent=2) + "\n").encode("utf-8")


def test_export_strips_full_pem_private_key_block_from_stdout_log(tmp_path: Path) -> None:
    run_id = "20261128_180000_pem00001"
    run_dir = tmp_path / "run_pem"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest(run_id),
        include_logs=True,
        include_disallowed=False,
    )
    key_body = "A" * 64
    begin_line = "-----BEGIN " + "PRIVATE KEY-----"
    end_line = "-----END " + "PRIVATE KEY-----"
    (run_dir / "stdout.log").write_text(
        f"start\n{begin_line}\n{key_body}\n{end_line}\nend\n",
        encoding="utf-8",
    )

    out_path = tmp_path / "pem.zip"
    res = export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=out_path,
            include_logs=True,
            ro_crate=False,
            created_at_utc=1732800000.0,
        ),
    )
    assert res.share_safe is True
    vres = verify_bundle(out_path)
    assert vres.valid is True, vres.errors
    assert vres.share_safe is True

    with zipfile.ZipFile(out_path, "r") as zf:
        archived_log = zf.read(f"runs/{run_id}/stdout.log").decode("utf-8")
    assert archived_log.startswith("start\n")
    assert archived_log.endswith("\nend\n")
    assert begin_line not in archived_log
    assert key_body not in archived_log
    assert end_line not in archived_log


def test_verify_rejects_tampered_pem_end_only_stdout_log(tmp_path: Path) -> None:
    run_id = "20261128_180000_pem00002"
    run_dir = tmp_path / "run_pem_end"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest(run_id),
        include_logs=True,
        include_disallowed=False,
    )
    base_zip = tmp_path / "base_pem_end.zip"
    export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=base_zip,
            include_logs=True,
            ro_crate=False,
            created_at_utc=1732800000.0,
        ),
    )

    member_path = f"runs/{run_id}/stdout.log"
    tampered_log = (
        "start\n" + ("A" * 64) + "\n-----END " + "PRIVATE KEY-----\nend\n"
    ).encode("utf-8")
    updated_bm = _update_bundle_manifest_files(
        base_zip, modify_files={member_path: tampered_log}
    )
    tampered_zip = _tamper_zip(
        base_zip,
        tmp_path / "tampered_pem_end.zip",
        modify={
            member_path: tampered_log,
            "bundle_manifest.json": updated_bm,
        },
    )
    vres = verify_bundle(tampered_zip)
    assert vres.errors == ()
    assert vres.share_safe is False
    assert vres.valid is False
    assert any(f.rule_id == "pem_private_key" for f in vres.share_safety_findings)


def test_export_redacts_empty_password_uri_in_stdout_log(tmp_path: Path) -> None:
    run_id = "20261128_180000_uri00001"
    run_dir = tmp_path / "run_empty_pw_uri"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest(run_id),
        include_logs=True,
        include_disallowed=False,
    )
    (run_dir / "stdout.log").write_text(
        "clone https://deploy99:@git.example.com/org/repo\n",
        encoding="utf-8",
    )

    out_path = tmp_path / "empty_pw_uri.zip"
    res = export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=out_path,
            include_logs=True,
            ro_crate=False,
            created_at_utc=1732800000.0,
        ),
    )
    assert res.share_safe is True
    vres = verify_bundle(out_path)
    assert vres.valid is True, vres.errors
    assert vres.share_safe is True

    with zipfile.ZipFile(out_path, "r") as zf:
        archived_log = zf.read(f"runs/{run_id}/stdout.log").decode("utf-8")
    assert "deploy99" not in archived_log
    assert "https://[REDACTED]@git.example.com" in archived_log


def test_verify_rejects_tampered_uppercase_manifest_member(tmp_path: Path) -> None:
    run_id = "20261128_180000_upr00001"
    run_dir = tmp_path / "run_upper"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest(run_id),
        include_logs=False,
        include_disallowed=False,
    )
    base_zip = tmp_path / "base_upper.zip"
    export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=base_zip,
            ro_crate=False,
            created_at_utc=1732800000.0,
        ),
    )

    with zipfile.ZipFile(base_zip, "r") as zf:
        safe_mf = json.loads(zf.read(f"runs/{run_id}/manifest.json").decode("utf-8"))
    unsafe_mf = copy.deepcopy(safe_mf)
    unsafe_mf["host"]["hostname"] = "leaked-upper-host-99"
    upper_member = f"runs/{run_id}/MANIFEST.JSON"
    upper_bytes = (json.dumps(unsafe_mf, indent=2) + "\n").encode("utf-8")
    updated_bm = _update_bundle_manifest_files(
        base_zip, add_files={upper_member: upper_bytes}
    )
    tampered_zip = _tamper_zip(
        base_zip,
        tmp_path / "tampered_upper.zip",
        modify={"bundle_manifest.json": updated_bm},
        add={upper_member: upper_bytes},
    )
    vres = verify_bundle(tampered_zip)
    assert vres.errors == ()
    assert vres.share_safe is False
    assert vres.valid is False
    assert any(
        f.member == upper_member and f.location == "host.hostname"
        for f in vres.share_safety_findings
    )


def test_verify_rejects_tampered_hashed_custom_env_var_without_integrity_error(
    tmp_path: Path,
) -> None:
    run_id = "20261128_180000_hsh00001"
    run_dir = tmp_path / "run_hashed_env"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest(run_id),
        include_logs=False,
        include_disallowed=False,
    )
    base_zip = tmp_path / "base_hashed_env.zip"
    export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=base_zip,
            ro_crate=False,
            created_at_utc=1732800000.0,
        ),
    )

    mf_member = f"runs/{run_id}/manifest.json"
    with zipfile.ZipFile(base_zip, "r") as zf:
        mf_doc = json.loads(zf.read(mf_member).decode("utf-8"))
    mf_doc["environment"]["variables"].append(
        {
            "name": "MY_CUSTOM",
            "value": {"representation": "hashed", "hash": "sha256:" + "a" * 64},
            "source": "process",
        }
    )
    tampered_mf = (json.dumps(mf_doc, indent=2) + "\n").encode("utf-8")
    updated_bm = _update_bundle_manifest_files(
        base_zip, modify_files={mf_member: tampered_mf}
    )
    tampered_zip = _tamper_zip(
        base_zip,
        tmp_path / "tampered_hashed_env.zip",
        modify={
            mf_member: tampered_mf,
            "bundle_manifest.json": updated_bm,
        },
    )
    vres = verify_bundle(tampered_zip)
    assert vres.errors == ()
    assert vres.share_safe is False
    assert vres.valid is False
    assert any(f.rule_id == "unredacted_env_var" for f in vres.share_safety_findings)


def test_export_with_remote_url_sensitive_keys_regex_succeeds_and_validates_schema(
    tmp_path: Path,
) -> None:
    jsonschema = pytest.importorskip("jsonschema")
    run_id = "20261128_180000_url00001"
    run_dir = tmp_path / "run_remote_url_regex"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest(run_id),
        include_logs=False,
        include_disallowed=False,
    )
    out_path = tmp_path / "remote_url_regex.zip"
    cfg = {"redaction": {"sensitive_keys_regex": "remote_url"}}
    res = export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=out_path,
            ro_crate=False,
            created_at_utc=1732800000.0,
        ),
        config=cfg,
    )
    assert res.share_safe is True
    vres = verify_bundle(out_path, config=cfg)
    assert vres.valid is True, vres.errors
    assert vres.share_safe is True

    with zipfile.ZipFile(out_path, "r") as zf:
        archived_mf = json.loads(zf.read(f"runs/{run_id}/manifest.json").decode("utf-8"))
    jsonschema.validate(instance=archived_mf, schema=_MANIFEST_SCHEMA)
    assert archived_mf["git"]["remote_url"] == {"representation": "redacted"}


def test_verify_bundle_catches_corrupt_deflate_zlib_error(tmp_path: Path) -> None:
    import zlib

    corrupt_zip = tmp_path / "corrupt_deflate.zip"
    payload = b"hello world " * 400
    with zipfile.ZipFile(corrupt_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("bundle_manifest.json", payload)

    raw = bytearray(corrupt_zip.read_bytes())
    # Locate the compressed data right after the local file header (30 + filename_len + extra_len).
    fname_len = int.from_bytes(raw[26:28], "little")
    extra_len = int.from_bytes(raw[28:30], "little")
    data_start = 30 + fname_len + extra_len
    # Overwrite the start of the DEFLATE stream with invalid block type 3 (0b110) bytes.
    raw[data_start : data_start + 8] = b"\x06\xff\xff\xff\xff\xff\xff\xff"
    corrupt_zip.write_bytes(bytes(raw))

    # Confirm the fixture genuinely triggers zlib.error when read directly.
    with zipfile.ZipFile(corrupt_zip, "r") as zf:
        with pytest.raises(zlib.error):
            zf.read("bundle_manifest.json")

    vres = verify_bundle(corrupt_zip)
    assert isinstance(vres, BundleVerifyResult)
    assert vres.valid is False
    assert vres.share_safe is False
    assert any("Corrupt or unreadable zip archive" in err for err in vres.errors)


def test_verify_bundle_handles_nul_byte_path_without_raising(tmp_path: Path) -> None:
    bad_path = Path(str(tmp_path / "archive") + "\x00.zip")
    vres = verify_bundle(bad_path)
    assert isinstance(vres, BundleVerifyResult)
    assert vres.valid is False
    assert vres.share_safe is False
    assert len(vres.errors) == 1
    assert "Unable to stat archive file" in vres.errors[0]


def test_export_targz_clamps_mtime_above_uint32_and_rejects_extreme_timestamp(
    tmp_path: Path,
) -> None:
    run_id = "20261128_180000_ts000001"
    run_dir = tmp_path / "run_ts"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest(run_id),
        include_logs=False,
        include_disallowed=False,
    )

    out_targz = tmp_path / "future_mtime.tar.gz"
    res = export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=out_targz,
            format="tar.gz",
            ro_crate=False,
            created_at_utc=4300000000.0,
        ),
    )
    assert res.share_safe is True
    raw_hdr = out_targz.read_bytes()[:10]
    assert int.from_bytes(raw_hdr[4:8], "little") == 0xFFFFFFFF
    vres = verify_bundle(out_targz)
    assert vres.valid is True, vres.errors

    with pytest.raises(ValueError, match="timestamp"):
        export_bundle(
            [run_dir],
            BundleExportOptions(
                output_path=tmp_path / "extreme.tar.gz",
                format="tar.gz",
                created_at_utc=1e15,
            ),
        )


def test_verify_bundle_rejects_concatenated_gzip_fname_in_member_two_and_bounds_bomb(
    tmp_path: Path,
) -> None:
    # Build two valid tar.gz members: member 1 clean (no FNAME), member 2 with FNAME set.
    tar_buf1 = io.BytesIO()
    with tarfile.open(fileobj=tar_buf1, mode="w", format=tarfile.PAX_FORMAT) as tf:
        ti = tarfile.TarInfo(name="bundle_manifest.json")
        body = b'{"schema_version":"1.0"}\n'
        ti.size = len(body)
        ti.mode = 0o644
        ti.uid = 0
        ti.gid = 0
        ti.uname = ""
        ti.gname = ""
        tf.addfile(ti, io.BytesIO(body))

    m1 = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=m1, mtime=0) as gz:
        gz.write(tar_buf1.getvalue())

    m2 = io.BytesIO()
    with gzip.GzipFile(filename="leaked_host_name.tar", mode="wb", fileobj=m2, mtime=0) as gz:
        gz.write(b"\x00" * 1024)

    concat_path = tmp_path / "concat_fname.tar.gz"
    concat_path.write_bytes(m1.getvalue() + m2.getvalue())

    hdr_errors = export_mod._inspect_gzip_header(concat_path)
    assert any(
        "Gzip header embeds FNAME filename metadata (flags & 0x08 is set)" in e
        for e in hdr_errors
    )

    vres = verify_bundle(concat_path)
    assert vres.valid is False
    assert any("FNAME" in e for e in vres.errors)

    # Valid concatenated member with trailing NUL padding passes _inspect_gzip_header.
    clean_m2 = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=clean_m2, mtime=0) as gz:
        gz.write(b"\x00" * 512)
    nul_padded = tmp_path / "clean_nul_padded.tar.gz"
    nul_padded.write_bytes(m1.getvalue() + clean_m2.getvalue() + b"\x00" * 64)
    assert export_mod._inspect_gzip_header(nul_padded) == []

    # Oversized gzip bomb is bounded by stream_cap without raising.
    bomb_path = tmp_path / "raw_gzip_bomb.tar.gz"
    with open(bomb_path, "wb") as raw_bomb:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw_bomb, mtime=0) as gz:
            gz.write(b"\x00" * (2 * 1024 * 1024))

    bomb_hdr_errors = export_mod._inspect_gzip_header(bomb_path, stream_cap=4096)
    assert any("max_uncompressed_bytes" in e for e in bomb_hdr_errors)

    bomb_vres = verify_bundle(bomb_path, max_uncompressed_bytes=4096, max_members=10)
    assert bomb_vres.valid is False
    assert any("max_uncompressed_bytes" in e for e in bomb_vres.errors)


def test_export_refuses_dangling_symlink_at_explicit_and_default_output_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run_id = "20261128_180000_dsym0001"
    run_dir = tmp_path / "run_dsym"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest(run_id),
        include_logs=False,
        include_disallowed=False,
    )

    missing_target = tmp_path / "does_not_exist.zip"
    explicit_link = tmp_path / "explicit_dangling.zip"
    default_name = default_bundle_filename([run_id], "zip")
    default_link = tmp_path / default_name
    try:
        os.symlink(missing_target, explicit_link)
        os.symlink(missing_target, default_link)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks are not supported in this environment")

    assert not explicit_link.exists()
    assert explicit_link.is_symlink()
    with pytest.raises(FileExistsError):
        export_bundle(
            [run_dir],
            BundleExportOptions(
                output_path=explicit_link,
                force=False,
                created_at_utc=1732800000.0,
            ),
        )
    assert explicit_link.is_symlink()
    assert not missing_target.exists()

    monkeypatch.chdir(tmp_path)
    assert not default_link.exists()
    assert default_link.is_symlink()
    with pytest.raises(FileExistsError):
        export_bundle(
            [run_dir],
            BundleExportOptions(
                output_path=None,
                force=False,
                created_at_utc=1732800000.0,
            ),
        )
    assert default_link.is_symlink()
    assert not missing_target.exists()


@pytest.mark.parametrize(
    "field_name",
    ["max_log_bytes", "max_events_bytes", "max_uncompressed_bytes"],
)
@pytest.mark.parametrize("bad_value", [-1, True, False, "1024", 1.5])
def test_export_bundle_rejects_invalid_size_limit_options(
    tmp_path: Path, field_name: str, bad_value: Any
) -> None:
    run_dir = tmp_path / "run_invalid_opt"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest("20261128_180000_opt00001"),
        include_events=False,
        include_logs=False,
        include_disallowed=False,
    )
    opts = BundleExportOptions(
        output_path=tmp_path / "invalid.zip",
        **{field_name: bad_value},
    )
    with pytest.raises(ValueError, match=field_name):
        export_bundle([run_dir], opts)
    assert not (tmp_path / "invalid.zip").exists()


def test_export_bundle_enforces_max_events_bytes_and_writes_zero_files(
    tmp_path: Path,
) -> None:
    run_dir = tmp_path / "run_big_events"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest("20261128_180000_evt00001"),
        include_events=False,
        include_logs=False,
        include_disallowed=False,
    )
    big_event = json.dumps({"type": "annotation", "name": "huge", "payload": {"pad": "a" * 2048}})
    (run_dir / "events.jsonl").write_text(big_event + "\n", encoding="utf-8")

    out_zip = tmp_path / "big_events.zip"
    with pytest.raises(BundleError, match="max_events_bytes"):
        export_bundle(
            [run_dir],
            BundleExportOptions(
                output_path=out_zip,
                include_events=True,
                max_events_bytes=512,
            ),
        )
    assert not out_zip.exists()


def test_export_bundle_enforces_pass1_and_pass34_max_uncompressed_bytes(
    tmp_path: Path,
) -> None:
    # 1. Pass 1 single-run non-log file exceeds max_uncompressed_bytes.
    run1 = tmp_path / "run_cap_1"
    _populate_run_dir(
        run1,
        _make_schema_valid_manifest("20261128_180000_cap00001"),
        include_events=False,
        include_logs=False,
        include_disallowed=False,
    )
    manifest_len = (run1 / "manifest.json").stat().st_size
    (run1 / "methods.md").write_text("M" * 4096, encoding="utf-8")

    out_p1_single = tmp_path / "p1_single.zip"
    with pytest.raises(BundleError, match="max_uncompressed_bytes"):
        export_bundle(
            [run1],
            BundleExportOptions(
                output_path=out_p1_single,
                include_events=False,
                max_uncompressed_bytes=manifest_len + 256,
            ),
        )
    assert not out_p1_single.exists()

    # 2. Pass 1 cumulative raw bytes across two runs exceed max_uncompressed_bytes.
    run2 = tmp_path / "run_cap_2"
    _populate_run_dir(
        run2,
        _make_schema_valid_manifest("20261128_180000_cap00002"),
        include_events=False,
        include_logs=False,
        include_disallowed=False,
    )
    (run1 / "methods.md").unlink()
    run1_raw = sum(p.stat().st_size for p in run1.iterdir() if p.is_file())
    run2_raw = sum(p.stat().st_size for p in run2.iterdir() if p.is_file())
    assert run1_raw > 0 and run2_raw > 0

    out_p1_multi = tmp_path / "p1_multi.zip"
    with pytest.raises(BundleError, match="max_uncompressed_bytes"):
        export_bundle(
            [run1, run2],
            BundleExportOptions(
                output_path=out_p1_multi,
                include_events=False,
                max_uncompressed_bytes=run1_raw + max(1, run2_raw // 2),
            ),
        )
    assert not out_p1_multi.exists()

    # 3. Pass 3/4 cumulative members (with generated methods.md + bundle_manifest + ro-crate)
    # exceed max_uncompressed_bytes even when Pass 1 raw bytes fit.
    out_full = tmp_path / "measure_full.zip"
    full_res = export_bundle(
        [run1],
        BundleExportOptions(
            output_path=out_full,
            ro_crate=True,
            include_events=False,
            created_at_utc=1732800000.0,
        ),
    )
    assert full_res.total_bytes > run1_raw

    out_p4 = tmp_path / "p4_cap.zip"
    tight_cap = run1_raw + (full_res.total_bytes - run1_raw) // 2
    assert run1_raw < tight_cap < full_res.total_bytes
    with pytest.raises(BundleError, match="max_uncompressed_bytes"):
        export_bundle(
            [run1],
            BundleExportOptions(
                output_path=out_p4,
                ro_crate=True,
                include_events=False,
                max_uncompressed_bytes=tight_cap,
                created_at_utc=1732800000.0,
            ),
        )
    assert not out_p4.exists()

    # 4. max_uncompressed_bytes=0 disables cumulative uncompressed limit.
    out_unlimited = tmp_path / "unlimited.zip"
    res_unlim = export_bundle(
        [run1],
        BundleExportOptions(
            output_path=out_unlimited,
            ro_crate=True,
            include_events=False,
            max_uncompressed_bytes=0,
            created_at_utc=1732800000.0,
        ),
    )
    assert out_unlimited.exists()
    assert res_unlim.total_bytes == full_res.total_bytes


def test_export_bundle_releases_collected_run_raw_buffers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import pubrun.bundle.export as export_mod

    run_dir = tmp_path / "run_release"
    _populate_run_dir(
        run_dir,
        _make_schema_valid_manifest("20261128_180000_rel00001"),
        include_events=True,
        include_logs=True,
        include_disallowed=False,
    )
    (run_dir / "reconciliation.json").write_text(
        json.dumps({"status": "completed", "adapter": "local"}),
        encoding="utf-8",
    )
    (run_dir / "methods.md").write_text("# Methods\nSample run.\n", encoding="utf-8")
    (run_dir / "methods.tex").write_text("\\section{Methods}\nSample run.\n", encoding="utf-8")

    created_items: list = []
    orig_cls = export_mod._CollectedRun

    def _capture_collected(*args: Any, **kwargs: Any) -> Any:
        inst = orig_cls(*args, **kwargs)
        created_items.append(inst)
        return inst

    monkeypatch.setattr(export_mod, "_CollectedRun", _capture_collected)

    out_zip = tmp_path / "release.zip"
    res = export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=out_zip,
            include_events=True,
            include_logs=True,
            created_at_utc=1732800000.0,
        ),
    )
    assert res.share_safe is True
    assert len(created_items) == 1
    item = created_items[0]
    assert item.raw_manifest == {}
    assert item.hydrated_manifest_raw == {}
    assert item.hydrated_stripped == {}
    assert item.config_doc is None
    assert item.reconciliation_doc is None
    assert item.events_raw is None
    assert item.methods_md_raw is None
    assert item.methods_tex_raw is None
    assert item.logs_raw == {}


def _build_custom_targz(
    path: Path,
    entries: Tuple[Tuple[tarfile.TarInfo, Optional[bytes]], ...],
    *,
    gzip_filename: str = "",
) -> Path:
    """Write a PAX-format ``.tar.gz`` archive with caller-supplied ``TarInfo`` headers."""
    with open(path, "wb") as raw_f:
        with gzip.GzipFile(filename=gzip_filename, mode="wb", fileobj=raw_f, mtime=0) as gz_f:
            with tarfile.open(fileobj=gz_f, mode="w", format=tarfile.PAX_FORMAT) as tf:
                for ti, data in entries:
                    if data is not None:
                        ti.size = len(data)
                        tf.addfile(ti, io.BytesIO(data))
                    else:
                        tf.addfile(ti)
    return path


def _clean_reg_tarinfo(name: str) -> tarfile.TarInfo:
    """Return a zeroed regular-file ``TarInfo`` header for ``.tar.gz`` tests."""
    ti = tarfile.TarInfo(name=name)
    ti.type = tarfile.REGTYPE
    ti.mode = 0o644
    ti.uid = 0
    ti.gid = 0
    ti.uname = ""
    ti.gname = ""
    return ti


@pytest.mark.parametrize(
    ("case_id", "expected_substring", "max_members"),
    [
        ("invalid_header", "Invalid gzip header in .tar.gz archive", None),
        ("method_7", "Unsupported gzip compression method: 7", None),
        ("truncated", "Corrupt or unreadable tar.gz archive", None),
        ("directory", "Tar non-regular member is not allowed", None),
        ("fifo", "Tar non-regular member is not allowed", None),
        ("duplicate", "Duplicate archive member name", None),
        ("pax_uid", "carries PAX uid identity override", None),
        ("dotdot_path", "unsafe path segment", None),
        ("absolute_path", "must not be absolute", None),
        ("max_members", "Archive member count exceeds max_members (1)", 1),
    ],
    ids=[
        "invalid_header",
        "method_7",
        "truncated",
        "directory",
        "fifo",
        "duplicate",
        "pax_uid",
        "dotdot_path",
        "absolute_path",
        "max_members",
    ],
)
def test_verify_bundle_targz_rejections_and_no_disk_extraction(
    tmp_path: Path,
    case_id: str,
    expected_substring: str,
    max_members: Optional[int],
) -> None:
    if case_id == "invalid_header":
        archive_path = tmp_path / "bad.tar.gz"
        archive_path.write_bytes(b"not gzip at all")
    elif case_id == "method_7":
        archive_path = _build_custom_targz(
            tmp_path / "method7.tar.gz",
            ((_clean_reg_tarinfo("bundle_manifest.json"), b'{"schema_version": "1.0"}\n'),),
        )
        raw = bytearray(archive_path.read_bytes())
        assert raw[2] == 8
        raw[2] = 7
        archive_path.write_bytes(bytes(raw))
    elif case_id == "truncated":
        archive_path = _build_custom_targz(
            tmp_path / "truncated.tar.gz",
            ((_clean_reg_tarinfo("bundle_manifest.json"), b'{"schema_version": "1.0"}\n'),),
        )
        full_bytes = archive_path.read_bytes()
        assert len(full_bytes) > 30
        archive_path.write_bytes(full_bytes[:30])
    elif case_id == "directory":
        ti_dir = _clean_reg_tarinfo("runs/dir_entry")
        ti_dir.type = tarfile.DIRTYPE
        archive_path = _build_custom_targz(tmp_path / "dir.tar.gz", ((ti_dir, None),))
    elif case_id == "fifo":
        ti_fifo = _clean_reg_tarinfo("runs/fifo_entry")
        ti_fifo.type = tarfile.FIFOTYPE
        archive_path = _build_custom_targz(tmp_path / "fifo.tar.gz", ((ti_fifo, None),))
    elif case_id == "duplicate":
        archive_path = _build_custom_targz(
            tmp_path / "dup.tar.gz",
            (
                (_clean_reg_tarinfo("bundle_manifest.json"), b"{}"),
                (_clean_reg_tarinfo("bundle_manifest.json"), b"{}"),
            ),
        )
    elif case_id == "pax_uid":
        ti_pax_uid = _clean_reg_tarinfo("bundle_manifest.json")
        ti_pax_uid.pax_headers = {"uid": "1000"}
        archive_path = _build_custom_targz(tmp_path / "pax_uid.tar.gz", ((ti_pax_uid, b"{}"),))
    elif case_id == "dotdot_path":
        archive_path = _build_custom_targz(
            tmp_path / "dotdot.tar.gz",
            ((_clean_reg_tarinfo("../evil.json"), b"{}"),),
        )
    elif case_id == "absolute_path":
        archive_path = _build_custom_targz(
            tmp_path / "abs.tar.gz",
            ((_clean_reg_tarinfo("/abs.json"), b"{}"),),
        )
    elif case_id == "max_members":
        archive_path = _build_custom_targz(
            tmp_path / "two_members.tar.gz",
            (
                (_clean_reg_tarinfo("bundle_manifest.json"), b"{}"),
                (_clean_reg_tarinfo("runs/r1/manifest.json"), b"{}"),
            ),
        )
    else:
        raise AssertionError(f"Unhandled case_id: {case_id}")

    written_archives = {archive_path.name}
    if max_members is None:
        result = verify_bundle(archive_path)
    else:
        result = verify_bundle(archive_path, max_members=max_members)

    assert result.valid is False
    assert any(expected_substring in err for err in result.errors), result.errors
    assert {p.name for p in tmp_path.iterdir()} == written_archives


def test_export_redacts_uri_password_containing_at_sign(tmp_path: Path) -> None:
    run_id = "20261130_100000_uriat001"
    run_dir = tmp_path / "run_uri_at"
    manifest = _make_schema_valid_manifest(run_id)
    manifest["run"]["run_label"] = (
        "etl from postgresql://etl_user:Spr1ng@2026!x@db.example.org/warehouse"
    )
    _populate_run_dir(run_dir, manifest, include_logs=False, include_disallowed=False)

    out_path = tmp_path / "bundle_uri_at.zip"
    res = export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=out_path,
            format="zip",
            created_at_utc=1732800000.0,
        ),
    )
    assert res.share_safe is True

    with zipfile.ZipFile(out_path, "r") as zf:
        archived_manifest_text = zf.read(f"runs/{run_id}/manifest.json").decode("utf-8")
    assert "2026!x" not in archived_manifest_text
    assert "Spr1ng" not in archived_manifest_text


def test_export_redacts_spaced_windows_home_directory(tmp_path: Path) -> None:
    run_id = "20261130_100100_winhome1"
    run_dir = tmp_path / "run_win_home"
    manifest = _make_schema_valid_manifest(run_id)
    manifest["run"]["run_label"] = (
        "results in " + _win_home("John Smith") + "\\Documents\\thesis"
    )
    _populate_run_dir(run_dir, manifest, include_logs=False, include_disallowed=False)

    out_path = tmp_path / "bundle_win_home.zip"
    res = export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=out_path,
            format="zip",
            created_at_utc=1732800000.0,
        ),
    )
    assert res.share_safe is True

    with zipfile.ZipFile(out_path, "r") as zf:
        for member in zf.namelist():
            payload_text = zf.read(member).decode("utf-8")
            assert "Smith" not in payload_text, f"leaked 'Smith' in {member}"


def test_export_redacts_bare_identity_under_skip_key_in_extensions(tmp_path: Path) -> None:
    run_id = "20261130_100200_extskip1"
    run_dir = tmp_path / "run_ext_skip"
    manifest = _make_schema_valid_manifest(run_id)
    manifest["extensions"] = {
        "mylab": {"source": "alice@compute-07.hpc.example.edu"}
    }
    _populate_run_dir(run_dir, manifest, include_logs=False, include_disallowed=False)

    out_path = tmp_path / "bundle_ext_skip.zip"
    res = export_bundle(
        [run_dir],
        BundleExportOptions(
            output_path=out_path,
            format="zip",
            created_at_utc=1732800000.0,
        ),
    )
    assert res.share_safe is True

    with zipfile.ZipFile(out_path, "r") as zf:
        archived_manifest = json.loads(
            zf.read(f"runs/{run_id}/manifest.json").decode("utf-8")
        )
    ext_serialized = json.dumps(archived_manifest["extensions"])
    assert "alice" not in ext_serialized
    assert "compute-07" not in ext_serialized
