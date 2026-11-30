"""End-to-end CLI tests for ``pubrun bundle`` export and ``--verify``."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import time
from typing import Any, Dict, List, Optional, Tuple
import zipfile

import pytest

import pubrun
from pubrun.__main__ import _run_bundle


PYTHON = sys.executable
SRC_DIR = Path(__file__).resolve().parents[1] / "src"


def _clean_env(extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Build a subprocess environment with ``src/`` on ``PYTHONPATH`` and ambient ``PUBRUN_*`` stripped."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("PUBRUN_")}
    if SRC_DIR.is_dir():
        existing = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{SRC_DIR}{os.pathsep}{existing}" if existing else str(SRC_DIR)
    if extra:
        env.update(extra)
    return env


def _run_pubrun(
    *args: str,
    cwd: Path,
    env: Optional[Dict[str, str]] = None,
) -> subprocess.CompletedProcess[str]:
    """Run ``python -m pubrun <args>`` in a clean subprocess."""
    return subprocess.run(
        [PYTHON, "-m", "pubrun", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(cwd),
        env=_clean_env(env),
        timeout=60,
    )


def _reject_nonfinite(token: str) -> Any:
    raise ValueError(f"Non-RFC-8259 JSON constant: {token!r}")


def _parse_strict_json(raw: str) -> Any:
    return json.loads(raw, parse_constant=_reject_nonfinite)


def _create_tracked_run(
    project_dir: Path,
    script_name: str,
    *,
    note: str = "baseline",
    stdout_line: str = "training metric=0.95",
    stderr_line: str = "progress epoch=1",
    write_methods: bool = False,
    exit_code: int = 0,
) -> Path:
    """Execute a real tracked Python script using ``pubrun.full`` and return its run directory."""
    runs_dir = project_dir / "runs"
    before = {p.name for p in runs_dir.iterdir()} if runs_dir.is_dir() else set()

    script_path = project_dir / script_name
    script_body = (
        "import sys\n"
        "import pubrun.full as pubrun\n"
        f"pubrun.annotate('step_done', note={note!r})\n"
        f"print({stdout_line!r})\n"
        f"print({stderr_line!r}, file=sys.stderr)\n"
        + (f"sys.exit({exit_code})\n" if exit_code != 0 else "")
    )
    script_path.write_text(script_body, encoding="utf-8")

    proc = subprocess.run(
        [PYTHON, str(script_path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(project_dir),
        env=_clean_env(),
        timeout=60,
    )
    assert proc.returncode == exit_code, (
        f"Tracked script {script_name} exited with {proc.returncode} (expected {exit_code}):\n"
        f"stdout={proc.stdout}\nstderr={proc.stderr}"
    )

    after = [p for p in runs_dir.iterdir() if p.is_dir() and p.name not in before]
    assert len(after) == 1, f"Expected 1 new run directory, found {after}"
    run_dir = after[0]
    assert (run_dir / "manifest.json").is_file()
    assert (run_dir / "config.resolved.json").is_file()
    assert (run_dir / "events.jsonl").is_file()
    assert (run_dir / "stdout.log").is_file()
    assert (run_dir / "stderr.log").is_file()

    if write_methods:
        (run_dir / "methods.md").write_text(
            "## Computational Methods\n\nExecuted tracked experiment.\n",
            encoding="utf-8",
        )
    return run_dir


@pytest.fixture(scope="module")
def tracked_project(tmp_path_factory: pytest.TempPathFactory) -> Tuple[Path, List[Path]]:
    """Create a project directory with three real tracked runs (two completed, one failed)."""
    project_dir = tmp_path_factory.mktemp("bundle_cli_project")
    r1 = _create_tracked_run(project_dir, "train_a.py", note="run-one", write_methods=True)
    time.sleep(0.05)
    r2 = _create_tracked_run(project_dir, "train_b.py", note="run-two", write_methods=False)
    time.sleep(0.05)
    r3 = _create_tracked_run(
        project_dir,
        "train_fail.py",
        note="run-three-fail",
        exit_code=1,
    )
    return project_dir, [r1, r2, r3]


def test_help_surfaces(tmp_path: Path) -> None:
    top = _run_pubrun("--help", cwd=tmp_path)
    assert top.returncode == 0
    publish_lines = [line for line in top.stdout.splitlines() if "Publish & UI:" in line]
    assert publish_lines, top.stdout
    assert "bundle" in publish_lines[0]
    assert "Available core commands:" in top.stdout
    commands_section = top.stdout.split("Available core commands:", 1)[1]
    assert "    bundle" in commands_section

    sub = _run_pubrun("bundle", "--help", cwd=tmp_path)
    assert sub.returncode == 0
    assert "Examples:" in sub.stdout
    after_examples = sub.stdout.split("Examples:", 1)[1]
    assert "  pubrun bundle" in after_examples
    assert "--verify" in sub.stdout
    assert "--ro-crate" in sub.stdout
    assert "--redact-literal" in sub.stdout
    assert "--redact-pattern" in sub.stdout

    help_alias = _run_pubrun("help", "bundle", cwd=tmp_path)
    assert help_alias.returncode == 0
    assert "usage: pubrun bundle" in help_alias.stdout


def test_single_run_default_zip_export_with_dir_and_verify(
    tracked_project: Tuple[Path, List[Path]],
    tmp_path: Path,
) -> None:
    project_dir, _runs = tracked_project
    empty_cwd = tmp_path / "empty_workdir"
    empty_cwd.mkdir()

    export_proc = _run_pubrun(
        "bundle",
        "--dir",
        str(project_dir / "runs"),
        cwd=empty_cwd,
    )
    assert export_proc.returncode == 0, export_proc.stderr
    assert "Exported share-safe bundle" in export_proc.stdout

    zips = list(empty_cwd.glob("pubrun-bundle-*.zip"))
    assert len(zips) == 1
    archive = zips[0]

    with zipfile.ZipFile(archive, "r") as zf:
        names = set(zf.namelist())
    assert "bundle_manifest.json" in names
    assert "ro-crate-metadata.json" not in names
    assert any(n.endswith("/manifest.json") for n in names)
    assert any(n.endswith("/config.resolved.json") for n in names)
    assert any(n.endswith("/events.jsonl") for n in names)
    assert any(n.endswith("/methods.md") for n in names)
    assert not any(n.endswith("/stdout.log") for n in names)

    verify_proc = _run_pubrun("bundle", "--verify", str(archive), cwd=empty_cwd)
    assert verify_proc.returncode == 0, verify_proc.stderr
    assert "Verified bundle" in verify_proc.stdout
    assert "share_safe=true" in verify_proc.stdout


def test_targz_explicit_and_inferred_with_rocrate_license_logs_no_events(
    tracked_project: Tuple[Path, List[Path]],
    tmp_path: Path,
) -> None:
    project_dir, _runs = tracked_project

    # Explicit --format tar.gz with --ro-crate, --license, --include-logs, and --no-events.
    explicit_out = tmp_path / "explicit_archive"
    proc = _run_pubrun(
        "bundle",
        "1",
        "--dir",
        str(project_dir / "runs"),
        "-o",
        str(explicit_out),
        "--format",
        "tar.gz",
        "--ro-crate",
        "--license",
        "CC-BY-4.0",
        "--include-logs",
        "--no-events",
        cwd=tmp_path,
    )
    assert proc.returncode == 0, proc.stderr
    assert explicit_out.is_file()

    with tarfile.open(explicit_out, "r:gz") as tf:
        names = set(tf.getnames())
        rocrate_fh = tf.extractfile("ro-crate-metadata.json")
        assert rocrate_fh is not None
        rocrate_doc = json.loads(rocrate_fh.read().decode("utf-8"))

    assert "bundle_manifest.json" in names
    assert "ro-crate-metadata.json" in names
    assert any(n.endswith("/stdout.log") for n in names)
    assert any(n.endswith("/stderr.log") for n in names)
    assert not any(n.endswith("/events.jsonl") for n in names)

    root_entities = [e for e in rocrate_doc["@graph"] if e.get("@id") == "./"]
    assert len(root_entities) == 1
    assert root_entities[0].get("license") == "CC-BY-4.0"

    verify_proc = _run_pubrun("bundle", "--verify", str(explicit_out), cwd=tmp_path)
    assert verify_proc.returncode == 0, verify_proc.stderr
    assert "ro-crate=valid" in verify_proc.stdout

    # Format suffix inference from -o inferred.tar.gz without --format.
    inferred_out = tmp_path / "inferred.tar.gz"
    inferred_proc = _run_pubrun(
        "bundle",
        "2",
        "--dir",
        str(project_dir / "runs"),
        "-o",
        str(inferred_out),
        "--ro-crate",
        "--json",
        cwd=tmp_path,
    )
    assert inferred_proc.returncode == 0, inferred_proc.stderr
    payload = _parse_strict_json(inferred_proc.stdout)
    assert payload["format"] == "tar.gz"
    assert payload["ro_crate"] is True

    verify_inferred = _run_pubrun("bundle", "--verify", str(inferred_out), "--json", cwd=tmp_path)
    assert verify_inferred.returncode == 0, verify_inferred.stderr
    vpayload = _parse_strict_json(verify_inferred.stdout)
    assert vpayload["format"] == "tar.gz"
    assert vpayload["valid"] is True
    assert vpayload["ro_crate_present"] is True
    assert vpayload["ro_crate_valid"] is True


def test_multi_run_positional_dedup_and_all_filters(
    tracked_project: Tuple[Path, List[Path]],
    tmp_path: Path,
) -> None:
    project_dir, _runs = tracked_project
    runs_dir = str(project_dir / "runs")

    # Multi-run positional selectors.
    multi_out = tmp_path / "multi.zip"
    multi_proc = _run_pubrun(
        "bundle",
        "1",
        "2",
        "--dir",
        runs_dir,
        "-o",
        str(multi_out),
        "--json",
        cwd=tmp_path,
    )
    assert multi_proc.returncode == 0, multi_proc.stderr
    multi_json = _parse_strict_json(multi_proc.stdout)
    assert len(multi_json["run_ids"]) == 2
    assert _run_pubrun("bundle", "--verify", str(multi_out), cwd=tmp_path).returncode == 0

    # Duplicate selector deduplication with warning on stderr and clean JSON on stdout under FORCE_COLOR=1.
    dedup_out = tmp_path / "dedup.zip"
    dedup_proc = _run_pubrun(
        "bundle",
        "1",
        "1",
        "--dir",
        runs_dir,
        "-o",
        str(dedup_out),
        "--json",
        cwd=tmp_path,
        env={"FORCE_COLOR": "1"},
    )
    assert dedup_proc.returncode == 0, dedup_proc.stderr
    assert "\x1b[" not in dedup_proc.stdout
    dedup_json = _parse_strict_json(dedup_proc.stdout)
    assert len(dedup_json["run_ids"]) == 1
    assert "duplicate" in dedup_proc.stderr.lower()

    # --all with status filter and -n limit.
    all_out = tmp_path / "completed_two.zip"
    all_proc = _run_pubrun(
        "bundle",
        "--all",
        "-s",
        "completed",
        "-n",
        "2",
        "--dir",
        runs_dir,
        "-o",
        str(all_out),
        "--json",
        cwd=tmp_path,
    )
    assert all_proc.returncode == 0, all_proc.stderr
    all_json = _parse_strict_json(all_proc.stdout)
    assert len(all_json["run_ids"]) == 2
    assert _run_pubrun("bundle", "--verify", str(all_out), cwd=tmp_path).returncode == 0


def test_json_mode_strict_envelope_with_force_color(
    tracked_project: Tuple[Path, List[Path]],
    tmp_path: Path,
) -> None:
    project_dir, _runs = tracked_project
    out_zip = tmp_path / "strict_json.zip"

    exp = _run_pubrun(
        "bundle",
        "--dir",
        str(project_dir / "runs"),
        "-o",
        str(out_zip),
        "--json",
        cwd=tmp_path,
        env={"FORCE_COLOR": "1"},
    )
    assert exp.returncode == 0, exp.stderr
    assert "\x1b[" not in exp.stdout
    data = _parse_strict_json(exp.stdout)
    assert data["schema_version"] == "1.0"
    assert data["pubrun_version"] == pubrun.__version__
    assert data["mode"] == "export"
    assert data["share_safe"] is True
    assert isinstance(data["archive_bytes"], int) and data["archive_bytes"] > 0
    assert data["file_count"] >= 4

    ver = _run_pubrun(
        "bundle",
        "--verify",
        str(out_zip),
        "--json",
        cwd=tmp_path,
        env={"FORCE_COLOR": "1"},
    )
    assert ver.returncode == 0, ver.stderr
    assert ver.stderr == ""
    assert "\x1b[" not in ver.stdout
    vdata = _parse_strict_json(ver.stdout)
    assert vdata["schema_version"] == "1.0"
    assert vdata["pubrun_version"] == pubrun.__version__
    assert vdata["mode"] == "verify"
    assert vdata["valid"] is True
    assert vdata["share_safe"] is True


def test_verify_failure_modes_human_and_json(
    tracked_project: Tuple[Path, List[Path]],
    tmp_path: Path,
) -> None:
    project_dir, _runs = tracked_project
    base_zip = tmp_path / "base.zip"
    exp = _run_pubrun(
        "bundle",
        "1",
        "--dir",
        str(project_dir / "runs"),
        "-o",
        str(base_zip),
        cwd=tmp_path,
    )
    assert exp.returncode == 0, exp.stderr

    # 1. Tampered archive (SHA-256 mismatch).
    tampered_zip = tmp_path / "tampered.zip"
    with zipfile.ZipFile(base_zip, "r") as zin, zipfile.ZipFile(tampered_zip, "w") as zout:
        for info in zin.infolist():
            payload = zin.read(info.filename)
            if info.filename.endswith("/methods.md"):
                payload = payload + b"\ntampered line\n"
            zout.writestr(info, payload)

    tampered_human = _run_pubrun("bundle", "--verify", str(tampered_zip), cwd=tmp_path)
    assert tampered_human.returncode == 1
    assert tampered_human.stdout == ""
    assert "checksum mismatch" in tampered_human.stderr.lower() or "size mismatch" in tampered_human.stderr.lower()

    tampered_json = _run_pubrun(
        "bundle",
        "--verify",
        str(tampered_zip),
        "--json",
        cwd=tmp_path,
        env={"FORCE_COLOR": "1"},
    )
    assert tampered_json.returncode == 1
    assert tampered_json.stderr == ""
    tj = _parse_strict_json(tampered_json.stdout)
    assert tj["schema_version"] == "1.0"
    assert tj["mode"] == "verify"
    assert tj["valid"] is False
    assert tj["errors"]

    # 2. Missing archive.
    missing_archive = tmp_path / "does_not_exist.zip"
    missing_human = _run_pubrun("bundle", "--verify", str(missing_archive), cwd=tmp_path)
    assert missing_human.returncode == 1
    assert missing_human.stdout == ""
    assert "does not exist" in missing_human.stderr.lower()

    missing_json = _run_pubrun("bundle", "--verify", str(missing_archive), "--json", cwd=tmp_path)
    assert missing_json.returncode == 1
    assert missing_json.stderr == ""
    mj = _parse_strict_json(missing_json.stdout)
    assert mj["mode"] == "verify"
    assert mj["valid"] is False
    assert mj["errors"]

    # 3. Archive containing a leaked secret and home path (valid SHA-256 inventory).
    import hashlib

    fake_token = "ghp_" + "Z" * 30
    fake_home = "/" + "home" + "/leakuser/private_data"
    leaked_zip = tmp_path / "leaked.zip"
    with zipfile.ZipFile(base_zip, "r") as zin:
        members = {name: zin.read(name) for name in zin.namelist()}

    run_prefix = next(n.rsplit("/", 1)[0] for n in members if n.endswith("/manifest.json"))
    leak_log_path = f"{run_prefix}/stdout.log"
    leak_log_bytes = f"token={fake_token} dir={fake_home}\n".encode("utf-8")
    members[leak_log_path] = leak_log_bytes

    bm_doc = json.loads(members["bundle_manifest.json"].decode("utf-8"))
    bm_doc["files"].append(
        {
            "path": leak_log_path,
            "sha256": hashlib.sha256(leak_log_bytes).hexdigest(),
            "size_bytes": len(leak_log_bytes),
            "media_type": "text/plain",
        }
    )
    members["bundle_manifest.json"] = (json.dumps(bm_doc, indent=2) + "\n").encode("utf-8")
    with zipfile.ZipFile(leaked_zip, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for name in sorted(members):
            zout.writestr(name, members[name])

    leak_human = _run_pubrun("bundle", "--verify", str(leaked_zip), cwd=tmp_path)
    assert leak_human.returncode == 1
    assert leak_human.stdout == ""
    assert leak_log_path in leak_human.stderr
    assert fake_token not in leak_human.stdout
    assert fake_token not in leak_human.stderr
    assert fake_home not in leak_human.stdout
    assert fake_home not in leak_human.stderr

    leak_json = _run_pubrun("bundle", "--verify", str(leaked_zip), "--json", cwd=tmp_path)
    assert leak_json.returncode == 1
    assert leak_json.stderr == ""
    assert fake_token not in leak_json.stdout
    assert fake_home not in leak_json.stdout
    lj = _parse_strict_json(leak_json.stdout)
    assert lj["valid"] is False
    assert lj["share_safe"] is False
    assert lj["share_safety_findings"]


def test_overwrite_protection_and_force(
    tracked_project: Tuple[Path, List[Path]],
    tmp_path: Path,
) -> None:
    project_dir, _runs = tracked_project
    dest = tmp_path / "overwrite_test.zip"

    first = _run_pubrun(
        "bundle",
        "1",
        "--dir",
        str(project_dir / "runs"),
        "-o",
        str(dest),
        cwd=tmp_path,
    )
    assert first.returncode == 0, first.stderr

    second = _run_pubrun(
        "bundle",
        "1",
        "--dir",
        str(project_dir / "runs"),
        "-o",
        str(dest),
        "--json",
        cwd=tmp_path,
    )
    assert second.returncode == 1
    assert second.stdout == ""
    assert "--force" in second.stderr

    third = _run_pubrun(
        "bundle",
        "1",
        "--dir",
        str(project_dir / "runs"),
        "-o",
        str(dest),
        "--force",
        "--json",
        cwd=tmp_path,
    )
    assert third.returncode == 0, third.stderr
    assert _parse_strict_json(third.stdout)["mode"] == "export"


def test_custom_redact_literal_and_pattern_and_invalid_values(tmp_path: Path) -> None:
    project_dir = tmp_path / "custom_redact_proj"
    project_dir.mkdir()
    _create_tracked_run(
        project_dir,
        "custom_job.py",
        note="cohort=PROJ-SECRET-9988 id=CUST-424242",
        stdout_line="processed PROJ-SECRET-9988 for CUST-424242",
        stderr_line="warn CUST-424242",
    )

    out_zip = tmp_path / "scrubbed.zip"
    proc = _run_pubrun(
        "bundle",
        "--dir",
        str(project_dir / "runs"),
        "-o",
        str(out_zip),
        "--include-logs",
        "--redact-literal",
        "PROJ-SECRET-9988",
        "--redact-pattern",
        r"CUST-[0-9]{6}",
        cwd=tmp_path,
    )
    assert proc.returncode == 0, proc.stderr

    with zipfile.ZipFile(out_zip, "r") as zf:
        combined_text = "\n".join(zf.read(n).decode("utf-8", errors="replace") for n in zf.namelist())
    assert "PROJ-SECRET-9988" not in combined_text
    assert "CUST-424242" not in combined_text
    assert "<redacted>" in combined_text
    assert _run_pubrun("bundle", "--verify", str(out_zip), cwd=tmp_path).returncode == 0

    for bad_args in (
        ("--redact-pattern", "[unclosed"),
        ("--redact-pattern", ""),
        ("--redact-pattern", "a*"),
        ("--redact-literal", ""),
    ):
        bad = _run_pubrun("bundle", *bad_args, cwd=tmp_path)
        assert bad.returncode == 2, f"Expected exit 2 for {bad_args}, got {bad.returncode}: {bad.stderr}"
        assert bad.stdout == ""
        assert bad.stderr.strip()


@pytest.mark.parametrize(
    "cli_args",
    [
        ("--verify", "a.zip", "1"),
        ("--verify", "a.zip", "--dir", "runs"),
        ("--verify", "a.zip", "--redact-literal", "foo"),
        ("--verify", "a.zip", "--redact-pattern", "foo"),
        ("--verify", "a.zip", "-s", "completed"),
        ("--verify", "a.zip", "--all"),
        ("--verify", "a.zip", "--ro-crate"),
        ("--verify", "a.zip", "--force"),
        ("--verify", "a.zip", "-o", "b.zip"),
        ("--verify", "   "),
        ("--all", "1"),
        ("1", "-s", "completed"),
        ("1", "-f", "train"),
        ("-n", "1"),
        ("--license", "MIT"),
        ("--ro-crate", "--license", "   "),
        ("-o", "   "),
    ],
)
def test_incompatible_and_invalid_flags_exit_2(tmp_path: Path, cli_args: Tuple[str, ...]) -> None:
    res = _run_pubrun("bundle", *cli_args, cwd=tmp_path)
    assert res.returncode == 2, f"Args {cli_args} exited {res.returncode}: stderr={res.stderr}"
    assert res.stdout == ""
    assert res.stderr.strip()


def test_missing_ambiguous_invalid_status_and_lock_only_exit_1(tmp_path: Path) -> None:
    runs_dir = tmp_path / "runs"
    runs_dir.mkdir()

    # 1. Missing run selector.
    miss = _run_pubrun("bundle", "nonexistent_run_xyz", "--dir", str(runs_dir), "--json", cwd=tmp_path)
    assert miss.returncode == 1
    assert miss.stdout == ""
    assert "not found" in miss.stderr.lower()

    # 2. Invalid --status value.
    bad_status = _run_pubrun("bundle", "-s", "bogus_status", "--dir", str(runs_dir), "--json", cwd=tmp_path)
    assert bad_status.returncode == 1
    assert bad_status.stdout == ""
    assert bad_status.stderr.strip()

    # 3. Lock-only run missing manifest.json (crashed/running).
    lock_only = runs_dir / "pubrun-lockonly-20261128-99999-lock0001"
    lock_only.mkdir()
    (lock_only / ".pubrun.lock").write_text(
        json.dumps(
            {
                "run_id": "lock0001",
                "pid": 99999999,
                "hostname": "local-test-node",
                "started_at_utc": time.time() - 60,
                "script": "job.py",
            }
        ),
        encoding="utf-8",
    )

    lock_single = _run_pubrun("bundle", "1", "--dir", str(runs_dir), "--json", cwd=tmp_path)
    assert lock_single.returncode == 1
    assert lock_single.stdout == ""
    assert "manifest.json" in lock_single.stderr

    lock_all = _run_pubrun("bundle", "--all", "--dir", str(runs_dir), "--json", cwd=tmp_path)
    assert lock_all.returncode == 1
    assert lock_all.stdout == ""
    assert "manifest.json" in lock_all.stderr
    assert "-s completed" in lock_all.stderr

    # 4. Ambiguous selector matching two run directories.
    for suffix in ("a", "b"):
        amb_dir = runs_dir / f"pubrun-amb-20261128-1000-deadbeef{suffix}"
        amb_dir.mkdir()
        (amb_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": "0.1",
                    "manifest_type": "run",
                    "run": {"run_id": f"deadbeef{suffix}"},
                    "status": {"outcome": "completed", "exit_code": 0},
                    "timing": {"started_at_utc": time.time(), "ended_at_utc": time.time()},
                }
            ),
            encoding="utf-8",
        )

    amb = _run_pubrun("bundle", "deadbeef", "--dir", str(runs_dir), "--json", cwd=tmp_path)
    assert amb.returncode == 1
    assert amb.stdout == ""
    assert "ambiguous" in amb.stderr.lower()


def test_real_gate_share_safety_refusal_in_process(
    tracked_project: Tuple[Path, List[Path]],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    import pubrun.bundle.export as bundle_export

    project_dir, runs = tracked_project
    original_redact = bundle_export.redact_manifest_for_bundle

    fake_secret = "sk-proj-" + "X" * 28
    fake_home = "/" + "home" + "/leakperson/private_workspace"

    def _injecting_redact(manifest: Dict[str, Any], **kwargs: Any) -> Tuple[Dict[str, Any], Dict[str, int]]:
        redacted, counts = original_redact(manifest, **kwargs)
        redacted["extensions"] = {
            "injected_token": fake_secret,
            "injected_path": fake_home,
        }
        return redacted, counts

    monkeypatch.setattr(bundle_export, "redact_manifest_for_bundle", _injecting_redact)

    for as_json in (False, True):
        dest = tmp_path / f"refused_{'json' if as_json else 'human'}.zip"
        with pytest.raises(SystemExit) as exc_info:
            _run_bundle(
                [str(runs[0])],
                output_dir=str(project_dir / "runs"),
                output_path=str(dest),
                as_json=as_json,
            )
        assert exc_info.value.code == 1
        assert not dest.exists()

        captured = capsys.readouterr()
        assert captured.out == ""
        assert "zero archive files were written" in captured.err.lower()
        assert "manifest.json" in captured.err
        assert "--redact-literal" in captured.err
        assert "--redact-pattern" in captured.err
        assert "--include-logs" not in captured.err
        assert "--no-events" not in captured.err
        assert fake_secret not in captured.out
        assert fake_secret not in captured.err
        assert fake_home not in captured.out
        assert fake_home not in captured.err


def test_real_gate_share_safety_refusal_log_finding_hints(
    tracked_project: Tuple[Path, List[Path]],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    import pubrun.bundle.export as bundle_export

    project_dir, runs = tracked_project
    original_redact_text = bundle_export.redact_text_for_bundle

    fake_secret = "sk-proj-" + "L" * 28
    fake_home = "/" + "home" + "/logleakperson/private_workspace"

    def _injecting_log_redact(text: str, **kwargs: Any) -> str:
        redacted = original_redact_text(text, **kwargs)
        if "training metric=" in text or "progress epoch=" in text:
            return f"{redacted}\n{fake_secret}\n{fake_home}\n"
        return redacted

    monkeypatch.setattr(bundle_export, "redact_text_for_bundle", _injecting_log_redact)

    dest = tmp_path / "refused_logs.zip"
    with pytest.raises(SystemExit) as exc_info:
        _run_bundle(
            [str(runs[0])],
            output_dir=str(project_dir / "runs"),
            output_path=str(dest),
            include_logs=True,
        )
    assert exc_info.value.code == 1
    assert not dest.exists()

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "zero archive files were written" in captured.err.lower()
    assert "stdout.log" in captured.err
    assert "--redact-literal" in captured.err
    assert "--redact-pattern" in captured.err
    assert "--include-logs" in captured.err
    assert captured.err.count("--include-logs") == 1
    assert "--no-events" not in captured.err
    assert fake_secret not in captured.out
    assert fake_secret not in captured.err
    assert fake_home not in captured.out
    assert fake_home not in captured.err


def test_real_gate_share_safety_refusal_events_finding_hints(
    tracked_project: Tuple[Path, List[Path]],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    import pubrun.bundle.export as bundle_export

    project_dir, runs = tracked_project
    original_redact_events = bundle_export.redact_events_jsonl_for_bundle

    fake_secret = "sk-proj-" + "E" * 28
    fake_home = "/" + "home" + "/eventleakperson/private_workspace"

    def _injecting_events_redact(raw_text: str, **kwargs: Any) -> str:
        redacted = original_redact_events(raw_text, **kwargs)
        leaked_event = json.dumps(
            {
                "type": "annotation",
                "payload": {"token": fake_secret, "path": fake_home},
            }
        )
        prefix = redacted if not redacted or redacted.endswith("\n") else f"{redacted}\n"
        return f"{prefix}{leaked_event}\n"

    monkeypatch.setattr(bundle_export, "redact_events_jsonl_for_bundle", _injecting_events_redact)

    dest = tmp_path / "refused_events.zip"
    with pytest.raises(SystemExit) as exc_info:
        _run_bundle(
            [str(runs[0])],
            output_dir=str(project_dir / "runs"),
            output_path=str(dest),
            no_events=False,
        )
    assert exc_info.value.code == 1
    assert not dest.exists()

    captured = capsys.readouterr()
    assert captured.out == ""
    assert "zero archive files were written" in captured.err.lower()
    assert "events.jsonl" in captured.err
    assert "--redact-literal" in captured.err
    assert "--redact-pattern" in captured.err
    assert "--no-events" in captured.err
    assert captured.err.count("--no-events") == 1
    assert "--include-logs" not in captured.err
    assert fake_secret not in captured.out
    assert fake_secret not in captured.err
    assert fake_home not in captured.out
    assert fake_home not in captured.err
