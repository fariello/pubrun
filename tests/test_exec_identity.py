"""Behavioral unit tests for pubrun.exec_wrapper.identity."""
import hashlib
import json
import os
from pathlib import Path
import stat
import sys

import pytest

from pubrun.exec_wrapper import identity
from pubrun.exec_wrapper.identity import (
    build_exec_invocation,
    inspect_executable,
    resolve_executable,
)

_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "manifest.schema.json"


def _load_subschema(def_name: str) -> dict:
    schema = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
    defs = schema["$defs"]
    sub = dict(defs[def_name])
    sub["$defs"] = defs
    return sub


def _make_executable(path: Path, data: bytes) -> Path:
    path.write_bytes(data)
    if os.name != "nt":
        path.chmod(0o755)
    return path


class TestResolveExecutable:
    """Observable resolution and exit-code classification in resolve_executable."""

    def test_empty_and_whitespace_return_127(self):
        for bad in ("", "   ", "\t\n"):
            resolved, code, msg = resolve_executable(bad)
            assert resolved is None
            assert code == 127
            assert msg

    def test_missing_path_returns_127(self, tmp_path):
        missing = tmp_path / "does_not_exist_tool"
        resolved, code, msg = resolve_executable(str(missing))
        assert resolved is None
        assert code == 127
        assert msg and "not found" in msg.lower()

    def test_directory_path_returns_126(self, tmp_path):
        sub = tmp_path / "subdir"
        sub.mkdir()
        resolved, code, msg = resolve_executable(str(sub))
        assert resolved is None
        assert code == 126
        assert msg and "directory" in msg.lower()

    @pytest.mark.skipif(os.name == "nt", reason="POSIX execute permission bit test")
    def test_non_executable_file_path_returns_126(self, tmp_path):
        non_exec = tmp_path / "plain_file"
        non_exec.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
        non_exec.chmod(0o644)
        resolved, code, msg = resolve_executable(str(non_exec))
        assert resolved is None
        assert code == 126
        assert msg and "permission" in msg.lower()

    def test_relative_and_absolute_executable_paths(self, tmp_path, monkeypatch):
        exe = _make_executable(tmp_path / "my_tool", b"#!/bin/sh\necho ok\n")
        abs_res, abs_code, abs_msg = resolve_executable(str(exe))
        assert abs_code is None
        assert abs_msg is None
        assert abs_res == os.path.abspath(str(exe))

        monkeypatch.chdir(tmp_path)
        rel_res, rel_code, rel_msg = resolve_executable(os.path.join(".", "my_tool"))
        assert rel_code is None
        assert rel_msg is None
        assert rel_res == os.path.abspath(str(exe))

    def test_path_lookup_success_and_missing(self, tmp_path, monkeypatch):
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        exe_name = "custom_lookup_bin.cmd" if os.name == "nt" else "custom_lookup_bin"
        tool = _make_executable(bin_dir / exe_name, b"#!/bin/sh\nexit 0\n")
        monkeypatch.setenv("PATH", str(bin_dir))

        res, code, msg = resolve_executable("custom_lookup_bin")
        assert code is None
        assert msg is None
        assert res is not None
        assert os.path.normcase(res) == os.path.normcase(os.path.abspath(str(tool)))

        res_miss, code_miss, _ = resolve_executable("nonexistent_cmd_xyz_12345")
        assert res_miss is None
        assert code_miss == 127

    @pytest.mark.skipif(os.name == "nt", reason="POSIX execute permission bit test")
    def test_path_lookup_non_executable_returns_126(self, tmp_path, monkeypatch):
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        non_exec = bin_dir / "no_x_bit_tool"
        non_exec.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
        non_exec.chmod(0o644)
        monkeypatch.setenv("PATH", str(bin_dir))

        res, code, msg = resolve_executable("no_x_bit_tool")
        assert res is None
        assert code == 126
        assert msg

    def test_win32_pathext_and_drive_relative_resolution(self, tmp_path, monkeypatch):
        monkeypatch.setattr(identity.sys, "platform", "win32")
        monkeypatch.setenv("PATHEXT", ".exe;.cmd")

        # Skip a directory matching an earlier PATHEXT candidate and resolve the file.
        (tmp_path / "tool.exe").mkdir()
        cmd_file = _make_executable(tmp_path / "tool.cmd", b"@echo off\r\nexit /b 0\r\n")

        res, code, msg = resolve_executable(str(tmp_path / "tool"))
        assert (res, code, msg) == (os.path.abspath(str(cmd_file)), None, None)

        # Unmatched path-qualified token still returns exit 127.
        miss_res, miss_code, miss_msg = resolve_executable(str(tmp_path / "missing_tool"))
        assert miss_res is None
        assert miss_code == 127
        assert miss_msg == f"executable not found: {tmp_path / 'missing_tool'}"

        # Drive-relative token C:tool is classified as path-qualified on win32 and never searches PATH.
        def forbid_which(cmd):
            raise AssertionError(f"shutil.which must not be called for drive-relative token: {cmd}")

        monkeypatch.setattr(identity.shutil, "which", forbid_which)
        drv_res, drv_code, drv_msg = resolve_executable("C:missing_drive_rel_tool")
        assert drv_res is None
        assert drv_code == 127
        assert drv_msg == "executable not found: C:missing_drive_rel_tool"

    @pytest.mark.skipif(os.name != "nt", reason="Native Windows PATHEXT resolution test")
    def test_native_windows_relative_pathext_resolution(self, tmp_path, monkeypatch):
        cmd_file = _make_executable(tmp_path / "tool.cmd", b"@echo off\r\nexit /b 0\r\n")
        monkeypatch.chdir(tmp_path)

        res, code, msg = resolve_executable(r".\tool")
        assert code is None
        assert msg is None
        assert res is not None
        assert os.path.normcase(res) == os.path.normcase(os.path.abspath(str(cmd_file)))


class TestInspectExecutableFormatsAndHashing:
    """Magic-byte classification, SHA-256 capping, symlink basename, and schema checks."""

    @pytest.mark.parametrize(
        "magic,expected_fmt",
        [
            (b"\x7fELF\x02\x01\x01\x00" + b"\x00" * 32, "elf"),
            (b"\xfe\xed\xfa\xce" + b"\x00" * 28, "mach-o"),
            (b"\xfe\xed\xfa\xcf" + b"\x00" * 28, "mach-o"),
            (b"\xce\xfa\xed\xfe" + b"\x00" * 28, "mach-o"),
            (b"\xcf\xfa\xed\xfe" + b"\x00" * 28, "mach-o"),
            (b"\xca\xfe\xba\xbe" + b"\x00" * 28, "mach-o"),
            (b"MZ\x90\x00\x03\x00" + b"\x00" * 26, "pe"),
            (b"UNKNOWN_RAW_BYTES_12345", "unknown"),
        ],
    )
    def test_binary_format_magic_detection(self, tmp_path, magic, expected_fmt):
        jsonschema = pytest.importorskip("jsonschema")
        exe = _make_executable(tmp_path / f"bin_{expected_fmt}", magic)
        info = inspect_executable([str(exe)], probe_version=False)
        jsonschema.validate(info, _load_subschema("executable_identity"))
        assert info["format"] == expected_fmt
        assert info["shebang"] is None
        assert info["sha256"] == hashlib.sha256(magic).hexdigest()
        assert info["sha256_skipped"] is None
        assert info["size_bytes"] == len(magic)
        assert info["capture_state"]["status"] == "complete"

    def test_script_shebang_detection_and_redaction(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        body = b"#!/usr/bin/env Rscript --token=supersecret123\x07\nprint('ok')\n"
        exe = _make_executable(tmp_path / "run_analysis.R", body)
        info = inspect_executable([str(exe)], probe_version=False)
        jsonschema.validate(info, _load_subschema("executable_identity"))
        assert info["format"] == "script"
        assert info["shebang"] is not None
        assert info["shebang"].startswith("#!/usr/bin/env Rscript")
        assert "supersecret123" not in info["shebang"]
        assert "[REDACTED]" in info["shebang"]
        assert "\x07" not in info["shebang"]

    def test_sha256_cap_skips_oversized_binary_and_zero_uncaps(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        payload = b"\x7fELF" + (b"A" * 4096)
        exe = _make_executable(tmp_path / "big_solver", payload)

        capped_cfg = {"capture": {"exec": {"max_executable_hash_bytes": 1024}}}
        capped = inspect_executable([str(exe)], capped_cfg, probe_version=False)
        jsonschema.validate(capped, _load_subschema("executable_identity"))
        assert capped["sha256"] is None
        assert capped["sha256_skipped"] is not None
        assert "1024" in capped["sha256_skipped"]

        uncapped_cfg = {"capture": {"exec": {"max_executable_hash_bytes": 0}}}
        uncapped = inspect_executable([str(exe)], uncapped_cfg, probe_version=False)
        assert uncapped["sha256"] == hashlib.sha256(payload).hexdigest()
        assert uncapped["sha256_skipped"] is None

    @pytest.mark.skipif(os.name == "nt", reason="POSIX symlink creation test")
    def test_symlink_preserves_invoked_basename_while_resolving_real_path(self, tmp_path):
        target = _make_executable(tmp_path / "apptainer", b"\x7fELF\x02\x01\x01\x00")
        link = tmp_path / "singularity"
        link.symlink_to(target)
        info = inspect_executable(
            [str(link), "run", "docker://alpine:3.19", "echo", "hi"],
            probe_version=False,
        )
        assert info["basename"] == "singularity"
        assert info["real_path"] == os.path.realpath(str(target))
        assert info["container"] is not None
        assert info["container"]["runtime"] == "singularity"
        assert info["container"]["subcommand"] == "run"
        assert info["container"]["image"] == "docker://alpine:3.19"


class TestContainerInspection:
    """Container runtime parsing, secret redaction, and local .sif hashing."""

    def test_docker_run_skips_value_flags_and_redacts_secrets(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        docker_bin = _make_executable(tmp_path / "docker", b"\x7fELF\x02\x01\x01\x00")
        argv = [
            str(docker_bin),
            "run",
            "--rm",
            "-it",
            "-e",
            "API_KEY=secret_value_999",
            "--env",
            "DB_PASSWORD=topsecret",
            "-v",
            "/data:/data:ro",
            "-w",
            "/work",
            "--network",
            "host",
            "--gpus",
            "all",
            "--user",
            "1000:1000",
            "ghcr.io/org/solver:v2.1",
            "./solve",
            "--threads",
            "8",
        ]
        info = inspect_executable(argv, probe_version=False)
        jsonschema.validate(info, _load_subschema("executable_identity"))
        cont = info["container"]
        assert cont is not None
        assert cont["runtime"] == "docker"
        assert cont["subcommand"] == "run"
        assert cont["image"] == "ghcr.io/org/solver:v2.1"
        assert cont["image_path"] is None
        assert cont["image_sha256"] is None

    def test_podman_run_redacts_credentialed_image_ref(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        podman_bin = _make_executable(tmp_path / "podman", b"\x7fELF\x02\x01\x01\x00")
        argv = [
            str(podman_bin),
            "--log-level",
            "info",
            "run",
            "--platform",
            "linux/amd64",
            "https://alice:s3cr3tpass@registry.example.org/team/model:latest",
            "run.sh",
        ]
        info = inspect_executable(argv, probe_version=False)
        jsonschema.validate(info, _load_subschema("executable_identity"))
        cont = info["container"]
        assert cont is not None
        assert cont["runtime"] == "podman"
        assert cont["subcommand"] == "run"
        assert cont["image"] is not None
        assert "s3cr3tpass" not in cont["image"]
        assert "[REDACTED]" in cont["image"]

    def test_apptainer_exec_local_sif_file_stat_and_hash(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        apptainer_bin = _make_executable(tmp_path / "apptainer", b"\x7fELF\x02\x01\x01\x00")
        sif_bytes = b"#!/usr/bin/env run-singularity\nSIF_CONTAINER_PAYLOAD_BYTES"
        sif_path = tmp_path / "analysis.sif"
        sif_path.write_bytes(sif_bytes)

        argv = [
            str(apptainer_bin),
            "exec",
            "--nv",
            "-B",
            "/scratch:/scratch",
            "--bind",
            "/data:/data",
            str(sif_path),
            "Rscript",
            "fit.R",
        ]
        info = inspect_executable(argv, probe_version=False)
        jsonschema.validate(info, _load_subschema("executable_identity"))
        cont = info["container"]
        assert cont is not None
        assert cont["runtime"] == "apptainer"
        assert cont["subcommand"] == "exec"
        assert cont["image"] == str(sif_path)
        assert cont["image_path"] == os.path.abspath(str(sif_path))
        assert cont["image_size_bytes"] == len(sif_bytes)
        assert cont["image_mtime"] is not None
        assert cont["image_sha256"] == hashlib.sha256(sif_bytes).hexdigest()
        assert cont["image_sha256_skipped"] is None

        # Verify cap applies to local container image hashing as well.
        small_cap = {"capture": {"exec": {"max_executable_hash_bytes": 10}}}
        info_capped = inspect_executable(argv, small_cap, probe_version=False)
        assert info_capped["container"]["image_sha256"] is None
        assert info_capped["container"]["image_sha256_skipped"] is not None


class TestVersionProbingSafety:
    """Allowlisted-only version probes never execute arbitrary user binaries."""

    def test_allowlisted_runtime_version_probe_succeeds(self):
        jsonschema = pytest.importorskip("jsonschema")
        info = inspect_executable([sys.executable, "-c", "pass"], probe_version=True)
        jsonschema.validate(info, _load_subschema("executable_identity"))
        assert info["version"] is not None
        assert "Python" in info["version"]

        # Disabled via argument or config returns version=None.
        info_off_arg = inspect_executable([sys.executable, "-c", "pass"], probe_version=False)
        assert info_off_arg["version"] is None

        info_off_cfg = inspect_executable(
            [sys.executable, "-c", "pass"],
            {"capture": {"exec": {"probe_version": False}}},
            probe_version=True,
        )
        assert info_off_cfg["version"] is None

    @pytest.mark.skipif(os.name == "nt", reason="POSIX executable script test")
    def test_arbitrary_user_binary_is_never_executed_during_inspection(self, tmp_path):
        marker = tmp_path / "side_effect.marker"
        user_bin = tmp_path / "my_custom_simulator"
        script = (
            "#!/bin/sh\n"
            f"echo EXECUTED > '{marker}'\n"
            "echo 'my_custom_simulator 9.9.9'\n"
        )
        _make_executable(user_bin, script.encode("utf-8"))

        info = inspect_executable([str(user_bin), "--threads", "4"], probe_version=True)
        assert not marker.exists(), "inspect_executable must never execute non-allowlisted binaries"
        assert info["version"] is None
        assert info["format"] == "script"
        assert info["sha256"] is not None

    @pytest.mark.skipif(os.name == "nt", reason="POSIX symlink and executable script test")
    def test_versioned_python_allowlisted_but_lookalike_never_executed(self, tmp_path):
        versioned_link = tmp_path / "python3.14"
        versioned_link.symlink_to(sys.executable)
        info = inspect_executable([str(versioned_link), "-c", "pass"], probe_version=True)
        assert info["version"] is not None
        assert "Python" in info["version"]

        marker = tmp_path / "lookalike.marker"
        lookalike = tmp_path / "python3.14_custom"
        _make_executable(
            lookalike,
            f"#!/bin/sh\necho EXECUTED > '{marker}'\necho 'Python 9.9.9'\n".encode("utf-8"),
        )
        info_bad = inspect_executable([str(lookalike)], probe_version=True)
        assert not marker.exists()
        assert info_bad["version"] is None


class TestBuildExecInvocation:
    """Schema conformance, redaction, rerun_command, and redacted input discovery."""

    def test_build_exec_invocation_schema_redaction_and_inputs(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        exe = _make_executable(tmp_path / "solver_bin", b"\x7fELF\x02\x01\x01\x00")
        public_data = tmp_path / "dataset.csv"
        public_data.write_text("x,y\n1,2\n", encoding="utf-8")
        secret_file = tmp_path / "secret_key.pem"
        secret_file.write_text("PRIVATE KEY DATA", encoding="utf-8")

        command_args = [
            str(exe),
            "--input",
            str(public_data),
            "--api-key",
            str(secret_file),
            f"--token={secret_file}",
            "DB_PASSWORD=my_db_pass",
        ]
        exe_info = inspect_executable(command_args, probe_version=False)
        inv = build_exec_invocation(command_args, exe_info)

        jsonschema.validate(inv, _load_subschema("invocation"))
        assert inv["entrypoint_type"] == "exec"
        assert inv["script"] == {}
        assert inv["executable"] == exe_info
        assert inv["capture_state"]["status"] == "complete"

        # Verify secrets are redacted in argv, command_line, and rerun_command.
        assert "my_db_pass" not in inv["command_line"]
        assert str(secret_file) not in inv["command_line"]
        assert str(secret_file) not in (inv["rerun_command"] or "")
        assert "DB_PASSWORD=[REDACTED]" in inv["argv"]
        assert "--token=[REDACTED]" in inv["argv"]

        # Verify rerun_command has no leading python prefix.
        rerun = inv["rerun_command"]
        assert rerun is not None
        assert "python " not in rerun.lower()
        assert str(exe) in rerun

        # Verify invocation.inputs discovers public_data but NEVER leaks secret_file.
        input_paths = [entry["path"] for entry in inv["inputs"]]
        assert str(public_data) in input_paths
        assert all(str(secret_file) not in p for p in input_paths)
        assert all("[REDACTED]" not in p for p in input_paths)

    def test_empty_and_unresolved_commands_degrade_to_schema_valid_dicts(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        empty_info = inspect_executable([], probe_version=False)
        jsonschema.validate(empty_info, _load_subschema("executable_identity"))
        assert empty_info["capture_state"]["status"] == "failed"

        missing_info = inspect_executable([str(tmp_path / "missing_tool_xyz")], probe_version=False)
        jsonschema.validate(missing_info, _load_subschema("executable_identity"))
        assert missing_info["capture_state"]["status"] == "partial"
        assert missing_info["path"] is None

    def test_container_instance_start_and_double_dash_parsing(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        app_bin = _make_executable(tmp_path / "apptainer", b"\x7fELF\x02\x01\x01\x00")
        info = inspect_executable(
            [str(app_bin), "instance", "start", "--nv", "--", "docker://ubuntu:24.04", "web1"],
            probe_version=False,
        )
        jsonschema.validate(info, _load_subschema("executable_identity"))
        assert info["container"]["runtime"] == "apptainer"
        assert info["container"]["subcommand"] == "instance"
        assert info["container"]["image"] == "docker://ubuntu:24.04"

    def test_build_exec_invocation_honors_input_md5_cap_and_ignore_extensions(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        exe = _make_executable(tmp_path / "proc_bin", b"\x7fELF\x02\x01\x01\x00")
        small_csv = tmp_path / "small.csv"
        small_csv.write_bytes(b"a,b\n1,2\n")
        big_bin = tmp_path / "big.dat"
        big_bin.write_bytes(b"X" * 2048)
        ignored_log = tmp_path / "skip.log"
        ignored_log.write_text("ignored\n", encoding="utf-8")

        cfg = {
            "capture": {
                "inputs": {
                    "enabled": True,
                    "ignore_extensions": ["log"],
                    "compute_md5": True,
                    "max_md5_bytes": 100,
                }
            }
        }
        cmd = [str(exe), f"--data={small_csv}", str(big_bin), str(ignored_log)]
        info = inspect_executable(cmd, cfg, probe_version=False)
        inv = build_exec_invocation(cmd, info, cfg)
        jsonschema.validate(inv, _load_subschema("invocation"))

        by_path = {entry["path"]: entry for entry in inv["inputs"]}
        assert str(small_csv) in by_path
        assert by_path[str(small_csv)]["md5"] == hashlib.md5(b"a,b\n1,2\n").hexdigest()
        assert str(big_bin) in by_path
        assert "md5_skipped" in by_path[str(big_bin)]
        assert str(ignored_log) not in by_path
