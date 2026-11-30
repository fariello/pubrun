#!/usr/bin/env python3
"""Test 15: Wrapping an external pipeline step and exporting a share-safe bundle.

Demonstrates how to wrap a pipeline step that is not Python code from pubrun's
point of view with ``pubrun exec``, export a share-safe archive with
``pubrun bundle``, verify the archive with ``pubrun bundle --verify``, and
confirm that secrets and local identity values are absent from the bundle.

Workflow and real-world mapping:
- ``pubrun exec -i exec_demo/input.csv -o exec_demo/output.csv --label
  csv-copy-step -- <python -c copy>`` stands for wrapping any external tool
  (such as a compiled solver, R script, DuckDB query, or shell command) with
  explicit input/output provenance and a run label.
- Setting a runtime-generated dummy ``OPENAI_API_KEY`` in the child environment
  stands for credentials present in a real workstation or cluster shell.
- ``pubrun bundle <run_id> -o exec_demo/bundle.zip --force --json`` exports a
  redacted archive suitable for sharing with collaborators or reviewers.
- ``pubrun bundle --verify exec_demo/bundle.zip --json`` verifies archive
  integrity and the share-safety gate without extracting to disk.
"""
import getpass
import json
import os
from pathlib import Path, PurePosixPath
import re
import socket
import subprocess
import sys
import uuid
import zipfile

RUN_LABEL = "csv-copy-step"
DEGENERATE_IDENTITY_LOWER = {"unknown", "localhost", "local"}
REDACTION_MARKERS = {"[REDACTED]", "<redacted>"}


def _fail(message, stderr=""):
    sys.stderr.write("ERROR: %s\n" % message)
    if stderr:
        sys.stderr.write("Captured stderr:\n%s\n" % stderr)
    sys.exit(1)


def _run_cli(args, cwd=None, env=None):
    cmd = [sys.executable, "-m", "pubrun"] + list(args)
    result = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd is not None else None,
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        _fail(
            "Command %r exited with status %d" % (" ".join(args), result.returncode),
            result.stderr,
        )
    return result


def _parse_json(result, label):
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        _fail("Invalid JSON from %s: %s" % (label, exc), result.stderr)


def _iter_json_strings(node):
    """Yield every string value inside a decoded JSON structure (keys skipped)."""
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            for item in _iter_json_strings(value):
                yield item
    elif isinstance(node, list):
        for element in node:
            for item in _iter_json_strings(element):
                yield item


def _collect_identity_needles():
    """Return non-degenerate local username and hostname strings (length >= 3)."""
    needles = []
    for probe in (getpass.getuser, socket.gethostname):
        try:
            raw = probe()
        except Exception:
            raw = ""
        if (
            isinstance(raw, str)
            and len(raw) >= 3
            and raw.lower() not in DEGENERATE_IDENTITY_LOWER
            and raw not in needles
        ):
            needles.append(raw)
    return needles


def main():
    print("Testing 15_exec_and_bundle...")

    work_dir = Path.cwd()
    demo_dir = work_dir / "exec_demo"
    demo_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Write a small input file inside a subdirectory owned by this example.
    input_csv = demo_dir / "input.csv"
    output_csv = demo_dir / "output.csv"
    input_csv.write_text("sample,value\ns1,10.5\ns2,20.0\n", encoding="utf-8")

    # Step 2: Build a dummy secret at runtime so no secret-looking literal is committed.
    dummy_secret = "demo-" + "not-a-real-key-" + uuid.uuid4().hex
    exec_env = dict(os.environ)
    exec_env["OPENAI_API_KEY"] = dummy_secret

    runs_dir = work_dir / "runs"
    runs_before = set(p.name for p in runs_dir.iterdir()) if runs_dir.is_dir() else set()

    # Step 3: Wrap a stand-in command with `pubrun exec`, recording input, output,
    # and label. On a real pipeline this wrapped command would be any non-Python tool.
    copy_snippet = "import shutil, sys; shutil.copyfile(sys.argv[1], sys.argv[2])"
    _run_cli(
        [
            "exec",
            "-i",
            str(input_csv),
            "-o",
            str(output_csv),
            "--label",
            RUN_LABEL,
            "--",
            sys.executable,
            "-c",
            copy_snippet,
            str(input_csv),
            str(output_csv),
        ],
        cwd=work_dir,
        env=exec_env,
    )
    if not output_csv.is_file():
        _fail("Wrapped command did not create output file %s" % output_csv)

    # Step 4: Locate the new run by label and validate its manifest fields.
    if not runs_dir.is_dir():
        _fail("Expected runs/ directory after pubrun exec")
    new_run_names = sorted(p.name for p in runs_dir.iterdir() if p.name not in runs_before)

    matched_manifest = None
    for run_name in new_run_names:
        manifest_file = runs_dir / run_name / "manifest.json"
        if not manifest_file.is_file():
            continue
        candidate = json.loads(manifest_file.read_text(encoding="utf-8"))
        if (candidate.get("run") or {}).get("run_label") == RUN_LABEL:
            matched_manifest = candidate
            break

    if matched_manifest is None:
        _fail("No new run with run.run_label == %r found in %r" % (RUN_LABEL, new_run_names))

    entrypoint_type = (matched_manifest.get("invocation") or {}).get("entrypoint_type")
    if entrypoint_type != "exec":
        _fail("Expected invocation.entrypoint_type == 'exec'; got %r" % entrypoint_type)

    data_files = matched_manifest.get("data_files") or {}
    inputs = data_files.get("inputs") or []
    outputs = data_files.get("outputs") or []
    if len(inputs) != 1:
        _fail("Expected 1 data_files.inputs entry; got %d" % len(inputs))
    if len(outputs) != 1:
        _fail("Expected 1 data_files.outputs entry; got %d" % len(outputs))

    env_vars = (matched_manifest.get("environment") or {}).get("variables")
    api_key_value = None
    if isinstance(env_vars, list):
        for entry in env_vars:
            if isinstance(entry, dict) and entry.get("name") == "OPENAI_API_KEY":
                api_key_value = entry.get("value")
                break
    elif isinstance(env_vars, dict):
        api_key_value = env_vars.get("OPENAI_API_KEY")
    if api_key_value != {"representation": "redacted"}:
        _fail(
            "Expected OPENAI_API_KEY entry to have value {'representation': 'redacted'}; got %r"
            % (api_key_value,)
        )

    run_id = (matched_manifest.get("run") or {}).get("run_id")
    if not run_id:
        _fail("Matched manifest is missing run.run_id")

    # Step 5: Export a share-safe bundle archive.
    bundle_path = demo_dir / "bundle.zip"
    bundle_payload = _parse_json(
        _run_cli(
            ["bundle", run_id, "-o", str(bundle_path), "--force", "--json"],
            cwd=work_dir,
        ),
        "bundle --json",
    )
    if bundle_payload.get("share_safe") is not True:
        _fail("Expected bundle share_safe == True; got %r" % bundle_payload)

    # Step 6: Verify the bundle in memory with `pubrun bundle --verify`.
    verify_payload = _parse_json(
        _run_cli(["bundle", "--verify", str(bundle_path), "--json"], cwd=work_dir),
        "bundle --verify --json",
    )
    if verify_payload.get("valid") is not True:
        _fail("Expected bundle --verify valid == True; got %r" % verify_payload)
    if verify_payload.get("share_safe") is not True:
        _fail("Expected bundle --verify share_safe == True; got %r" % verify_payload)
    if verify_payload.get("share_safety_findings") != []:
        _fail(
            "Expected empty share_safety_findings; got %r"
            % (verify_payload.get("share_safety_findings"),)
        )

    # Step 7: Inspect every bundle member directly to confirm secret and
    # identity redaction.
    identity_needles = _collect_identity_needles()
    identity_patterns = [
        (name, re.compile(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])"))
        for name in identity_needles
    ]

    found_run_manifest = False
    with zipfile.ZipFile(str(bundle_path), "r") as archive:
        members = archive.namelist()
        for member in members:
            raw_text = archive.read(member).decode("utf-8")
            if dummy_secret in raw_text:
                _fail("Dummy secret value leaked into bundle member %s" % member)

            member_name = PurePosixPath(member).name
            suffix = PurePosixPath(member).suffix.lower()

            if member_name == "manifest.json":
                found_run_manifest = True
                bundled_manifest = json.loads(raw_text)
                host_info = bundled_manifest.get("host") or {}
                if "hostname" in host_info and host_info["hostname"] is not None:
                    if host_info["hostname"] != "<redacted>":
                        _fail(
                            "Expected bundled host.hostname == '<redacted>'; got %r"
                            % (host_info["hostname"],)
                        )
                user_info = (bundled_manifest.get("process") or {}).get("user") or {}
                if "username" in user_info and user_info["username"] is not None:
                    uname = user_info["username"]
                    is_redacted_obj = (
                        isinstance(uname, dict)
                        and uname.get("representation") == "redacted"
                    )
                    is_redacted_str = isinstance(uname, str) and uname in REDACTION_MARKERS
                    if not (is_redacted_obj or is_redacted_str):
                        _fail(
                            "Expected bundled process.user.username to be redacted; got %r"
                            % (uname,)
                        )

            if suffix == ".json":
                decoded = json.loads(raw_text)
                values_to_scan = list(_iter_json_strings(decoded))
            elif suffix == ".jsonl":
                values_to_scan = []
                for line in raw_text.splitlines():
                    if line.strip():
                        values_to_scan.extend(_iter_json_strings(json.loads(line)))
            else:
                values_to_scan = [raw_text]

            for needle_name, pattern in identity_patterns:
                for value in values_to_scan:
                    if pattern.search(value):
                        _fail(
                            "Local identity token matched unredacted value in bundle member %s"
                            % member
                        )

    if not found_run_manifest:
        _fail("Bundled run manifest.json was not found in %r" % members)

    print("  bundle members (%d): %s" % (len(members), members))
    print("[PASS] PASS: 15_exec_and_bundle.py")


if __name__ == "__main__":
    main()
