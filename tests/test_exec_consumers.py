"""Behavioral tests for downstream read-side consumers of ``pubrun exec`` manifests.

Covers:
- ``src/pubrun/status.py`` (``_display_script_name``, ``RunInfo``, ``render_inspect``,
  ``render_verbose_list``, ``close_out_crashed_run``, and live PID liveness target)
- ``src/pubrun/report/diagnostics.py`` (``print_report`` across depths/sections,
  ``_print_packages_block``, ``print_resources_report``, ``build_resources_payload``,
  and ANSI/control-character sanitization without ``Colors.DIM``)
- ``src/pubrun/report/reproducibility.py`` (``assess_run`` base and ``preflight=True``)
- ``src/pubrun/report/methods.py`` (``generate_report`` Markdown/LaTeX,
  ``generate_report_multi``, and ``build_methods_payload``)
"""

from __future__ import annotations

import io
import json
import platform
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import pytest

from pubrun.report.diagnostics import (
    Colors,
    build_resources_payload,
    print_report,
    print_resources_report,
)
from pubrun.report.methods import (
    build_methods_payload,
    generate_report,
    generate_report_multi,
)
from pubrun.report.reproducibility import CATEGORY_ORDER, assess_run
from pubrun.status import (
    RunInfo,
    STATUS_CRASHED,
    STATUS_RUNNING,
    _display_script_name,
    close_out_crashed_run,
    render_inspect,
    render_verbose_list,
)

try:
    import jsonschema
except ImportError:  # pragma: no cover - optional dev dependency
    jsonschema = None  # type: ignore[assignment]

_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "manifest.schema.json"


def _load_schema() -> Dict[str, Any]:
    return json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))


def _validate_manifest_schema(manifest: Dict[str, Any]) -> None:
    if jsonschema is None:
        pytest.skip("jsonschema not installed")
    schema = _load_schema()
    jsonschema.Draft202012Validator(schema).validate(manifest)


def _make_exec_manifest(
    *,
    run_id: str = "exec0001a",
    parent_run_id: Optional[str] = None,
    run_label: Optional[str] = None,
    exe_basename: str = "my_solver_v2",
    exe_path: str = "/usr/local/bin/my_solver_v2",
    exe_real_path: Optional[str] = "/opt/solvers/my_solver_v2",
    exe_format: Optional[str] = "elf",
    exe_sha256: Optional[str] = "a1b2c3d4e5f60718293a4b5c6d7e8f9011223344556677889900aabbccddeeff",
    exe_sha256_skipped: Optional[str] = None,
    exe_version: Optional[str] = None,
    container: Optional[Dict[str, Any]] = None,
    argv: Optional[List[str]] = None,
    git_section: Optional[Dict[str, Any]] = None,
    outcome: str = "completed",
    exit_code: int = 0,
    include_subprocesses_enabled: bool = True,
    python_section: Optional[Dict[str, Any]] = None,
    packages_section: Optional[Dict[str, Any]] = None,
    data_files: Optional[Dict[str, Any]] = None,
    os_name: Optional[str] = None,
    arch: Optional[str] = None,
    hostname: Optional[str] = None,
) -> Dict[str, Any]:
    now = 1700000000.0
    run_sec: Dict[str, Any] = {
        "run_id": run_id,
        "library_version": "0.9.0",
        "library_commit": "1234567890abcdef",
        "capture_state": {"status": "complete"},
    }
    if parent_run_id is not None:
        run_sec["parent_run_id"] = parent_run_id
    if run_label is not None:
        run_sec["run_label"] = run_label

    executable_sec: Dict[str, Any] = {
        "invoked": exe_basename,
        "path": exe_path,
        "real_path": exe_real_path,
        "basename": exe_basename,
        "size_bytes": 4096,
        "mtime": now - 100.0,
        "ctime": now - 200.0,
        "sha256": exe_sha256,
        "sha256_skipped": exe_sha256_skipped,
        "format": exe_format,
        "shebang": None,
        "version": exe_version,
        "container": container,
        "capture_state": {"status": "complete"},
    }

    capture_sec: Dict[str, Any] = {
        "output_base_dir": "/tmp/runs",
        "run_dir": f"/tmp/runs/pubrun-{exe_basename}-20261128_000000-1234-{run_id}",
        "event_stream_enabled": True,
        "console_capture_mode": "standard",
        "file_provenance_available": True,
        "capture_state": {"status": "complete"},
    }
    if include_subprocesses_enabled:
        capture_sec["subprocesses_enabled"] = False

    if git_section is None:
        git_section = {
            "commit": None,
            "dirty": None,
            "capture_state": {"status": "unavailable", "detail": "not inside a git repository"},
        }

    if python_section is None:
        python_section = {
            "capture_state": {"status": "suppressed", "detail": "non-Python exec wrapper"},
        }
    if packages_section is None:
        packages_section = {
            "capture_state": {"status": "suppressed", "detail": "non-Python exec wrapper"},
        }

    eff_os = os_name if os_name is not None else platform.system()
    eff_arch = arch if arch is not None else platform.machine()
    eff_host = hostname if hostname is not None else "compute-node-01"

    manifest: Dict[str, Any] = {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": run_sec,
        "timing": {
            "started_at_utc": now,
            "workload_started_at_utc": now + 0.01,
            "ended_at_utc": now + 2.51,
            "finalized_at_utc": now + 2.52,
            "elapsed_seconds": 2.5,
            "workload_seconds": 2.5,
            "startup_overhead_seconds": 0.01,
            "finalization_overhead_seconds": 0.01,
            "session_seconds": 2.52,
            "duration_clock": "monotonic",
            "elapsed_basis": "workload",
            "interval_scope": "tracked_interval",
            "cpu_time_seconds": 2.1,
            "capture_state": {"status": "complete"},
        },
        "invocation": {
            "entrypoint_type": "exec",
            "argv": argv if argv is not None else [exe_basename, "--iter", "100"],
            "command_line": f"{exe_basename} --iter 100",
            "rerun_command": f"cd /tmp/work && {exe_basename} --iter 100",
            "working_directory": {"path": "/tmp/work", "real_path": "/tmp/work"},
            "script": {},
            "executable": executable_sec,
            "inputs": [],
            "capture_state": {"status": "complete"},
        },
        "capture": capture_sec,
        "status": {
            "outcome": outcome,
            "exit_code": exit_code,
            "signal": None,
            "capture_state": {"status": "complete"},
        },
        "process": {
            "pid": 43210,
            "ppid": 43200,
            "user": {
                "username": {"representation": "plain", "value": "researcher"},
                "uid": 1000,
                "gid": 1000,
            },
            "capture_state": {"status": "complete"},
        },
        "host": {
            "hostname": eff_host,
            "os_name": eff_os,
            "os_version": "6.8.0",
            "capture_state": {"status": "complete"},
        },
        "hardware": {
            "cpu": {"model": "AMD EPYC 9654", "logical_cores": 64, "architecture": eff_arch},
            "memory_total_bytes": 128 * (1024**3),
            "gpus": [],
            "capture_state": {"status": "complete"},
        },
        "python": python_section,
        "packages": packages_section,
        "environment": {
            "variables": [],
            "capture_state": {"status": "complete"},
        },
        "git": git_section,
        "resources": {
            "scope": "tree",
            "peak_rss_bytes": 64 * (1024**2),
            "end_rss_bytes": 32 * (1024**2),
            "peak_tree_rss_bytes": 128 * (1024**2),
            "peak_cpu_percent": 95.0,
            "peak_tree_cpu_percent": 180.0,
            "capture_state": {"status": "complete"},
        },
        "console": {
            "capture_mode": "standard",
            "stdout": {
                "captured": True,
                "path": "stdout.log",
                "encoding": "utf-8",
                "line_timestamps": True,
                "lines_captured": 10,
            },
            "stderr": {
                "captured": True,
                "path": "stderr.log",
                "encoding": "utf-8",
                "line_timestamps": True,
                "lines_captured": 0,
            },
            "capture_state": {"status": "complete"},
        },
        "subprocesses": [],
        "errors": {
            "records": [],
            "capture_state": {"status": "complete"},
        },
        "signals": {
            "signals_received": [],
            "exit_code": exit_code,
            "exit_exception": None,
            "capture_state": {"status": "complete"},
        },
        "data_files": data_files
        if data_files is not None
        else {"inputs": [], "outputs": [], "mixed": []},
    }
    return manifest


def _make_python_manifest(
    *,
    run_id: str = "py000001",
    script_basename: str = "train.py",
    py_version: str = "3.11.8 (main)",
    packages: Optional[List[Dict[str, Any]]] = None,
    packages_suppressed: bool = False,
) -> Dict[str, Any]:
    now = 1700000000.0
    if packages_suppressed:
        pkg_sec: Dict[str, Any] = {
            "records": [],
            "capture_state": {"status": "suppressed"},
        }
    else:
        pkg_sec = {
            "mode": "full-environment",
            "records": packages
            if packages is not None
            else [{"name": "numpy", "version": "1.26.4"}],
            "capture_state": {"status": "complete"},
        }
    return {
        "schema_version": "1.0",
        "manifest_type": "pubrun-manifest",
        "run": {
            "run_id": run_id,
            "library_version": "0.9.0",
            "library_commit": "1234567890abcdef",
            "capture_state": {"status": "complete"},
        },
        "timing": {
            "started_at_utc": now,
            "ended_at_utc": now + 1.5,
            "elapsed_seconds": 1.5,
            "workload_seconds": 1.5,
            "duration_clock": "monotonic",
            "elapsed_basis": "workload",
            "interval_scope": "tracked_interval",
            "capture_state": {"status": "complete"},
        },
        "invocation": {
            "entrypoint_type": "script",
            "argv": [script_basename, "--epochs", "5"],
            "command_line": f"python {script_basename} --epochs 5",
            "rerun_command": f"cd /tmp/work && python {script_basename} --epochs 5",
            "working_directory": {"path": "/tmp/work", "real_path": "/tmp/work"},
            "script": {
                "path": f"/tmp/work/{script_basename}",
                "real_path": f"/tmp/work/{script_basename}",
                "basename": script_basename,
                "sha256": "deadbeef" * 8,
            },
            "inputs": [],
            "capture_state": {"status": "complete"},
        },
        "capture": {
            "output_base_dir": "/tmp/runs",
            "run_dir": f"/tmp/runs/pubrun-{script_basename}-20261128_000000-999-{run_id}",
            "event_stream_enabled": True,
            "console_capture_mode": "standard",
            "subprocesses_enabled": True,
            "file_provenance_available": True,
            "capture_state": {"status": "complete"},
        },
        "status": {
            "outcome": "completed",
            "exit_code": 0,
            "signal": None,
            "capture_state": {"status": "complete"},
        },
        "process": {
            "pid": 9999,
            "ppid": 9990,
            "user": {
                "username": {"representation": "plain", "value": "researcher"},
                "uid": 1000,
                "gid": 1000,
            },
            "capture_state": {"status": "complete"},
        },
        "host": {
            "hostname": "compute-node-01",
            "os_name": platform.system(),
            "os_version": "6.8.0",
            "capture_state": {"status": "complete"},
        },
        "hardware": {
            "cpu": {
                "model": "AMD EPYC 9654",
                "logical_cores": 64,
                "architecture": platform.machine(),
            },
            "memory_total_bytes": 128 * (1024**3),
            "gpus": [],
            "capture_state": {"status": "complete"},
        },
        "python": {
            "executable": "/usr/bin/python3",
            "version": py_version,
            "implementation": "CPython",
            "capture_state": {"status": "complete"},
        },
        "packages": pkg_sec,
        "environment": {"variables": [], "capture_state": {"status": "complete"}},
        "git": {
            "commit": "abcdef1234567890abcdef1234567890abcdef12",
            "dirty": False,
            "branch": "main",
            "remote_url": {"representation": "plain", "value": "https://example.org/repo.git"},
            "capture_state": {"status": "complete"},
        },
        "resources": {
            "scope": "tree",
            "peak_rss_bytes": 50 * (1024**2),
            "capture_state": {"status": "complete"},
        },
        "console": {
            "capture_mode": "standard",
            "capture_state": {"status": "complete"},
        },
        "subprocesses": [],
        "errors": {"records": [], "capture_state": {"status": "complete"}},
        "signals": {
            "signals_received": [],
            "exit_code": 0,
            "exit_exception": None,
            "capture_state": {"status": "complete"},
        },
        "data_files": {"inputs": [], "outputs": [], "mixed": []},
    }


def _write_run(run_dir: Path, manifest: Dict[str, Any]) -> Path:
    run_dir.mkdir(parents=True, exist_ok=True)
    mpath = run_dir / "manifest.json"
    mpath.write_text(json.dumps(manifest), encoding="utf-8")
    return mpath


# ---------------------------------------------------------------------------
# 1. Fixture schema validation
# ---------------------------------------------------------------------------


class TestExecFixtureSchemaValidity:
    def test_all_exec_fixtures_conform_to_manifest_schema(self) -> None:
        elf_manifest = _make_exec_manifest()
        r_manifest = _make_exec_manifest(
            run_id="exec_r001",
            exe_basename="Rscript",
            exe_path="/usr/bin/Rscript",
            exe_real_path="/usr/lib/R/bin/Rscript",
            exe_version="R scripting front-end version 4.4.1 (2024-06-14)",
            argv=["Rscript", "fit_model.R", "--chains", "4"],
        )
        docker_manifest = _make_exec_manifest(
            run_id="exec_dk01",
            exe_basename="docker",
            exe_path="/usr/bin/docker",
            exe_real_path="/usr/bin/docker",
            exe_version="Docker version 27.1.0, build 6312585",
            container={
                "runtime": "docker",
                "subcommand": "run",
                "image": "ghcr.io/lab/sim:1.2.3",
                "image_path": None,
                "image_size_bytes": None,
                "image_mtime": None,
                "image_sha256": None,
                "image_sha256_skipped": None,
            },
            argv=["docker", "run", "--rm", "ghcr.io/lab/sim:1.2.3", "./sim"],
        )
        sif_manifest = _make_exec_manifest(
            run_id="exec_sf01",
            exe_basename="apptainer",
            exe_path="/usr/bin/apptainer",
            exe_real_path="/usr/bin/apptainer",
            exe_sha256=None,
            exe_sha256_skipped="exceeds max_executable_hash_bytes",
            container={
                "runtime": "apptainer",
                "subcommand": "exec",
                "image": "analysis_v2.sif",
                "image_path": "/images/analysis_v2.sif",
                "image_size_bytes": 524288000,
                "image_mtime": 1699999000.0,
                "image_sha256": "99887766554433221100ffeeddccbbaa" * 2,
                "image_sha256_skipped": None,
            },
            argv=["apptainer", "exec", "analysis_v2.sif", "run_analysis"],
        )
        nested_manifest = _make_exec_manifest(
            run_id="exec_ns01",
            parent_run_id="outer_run_99",
            run_label="stage-2-solver",
        )

        for fixture in (
            elf_manifest,
            r_manifest,
            docker_manifest,
            sif_manifest,
            nested_manifest,
            _make_python_manifest(),
        ):
            _validate_manifest_schema(fixture)


# ---------------------------------------------------------------------------
# 2. src/pubrun/status.py consumer tests
# ---------------------------------------------------------------------------


class TestStatusExecSupport:
    def test_display_script_name_exec_precedence_and_python_parity(self) -> None:
        assert (
            _display_script_name(
                {},
                ["/opt/bin/custom_sim", "--fast"],
                entrypoint_type="exec",
                executable_data={"basename": "  my_solver_v2  "},
            )
            == "my_solver_v2"
        )
        assert (
            _display_script_name(
                {},
                ["/opt/bin/custom_sim", "--fast"],
                entrypoint_type="exec",
                executable_data={},
            )
            == "custom_sim"
        )
        assert (
            _display_script_name(
                {},
                [],
                entrypoint_type="exec",
                executable_data={"basename": "   "},
            )
            is None
        )
        # Non-exec Python runs stay unchanged
        assert (
            _display_script_name(
                {"basename": "train.py"},
                ["train.py"],
                entrypoint_type="script",
            )
            == "train.py"
        )

    def test_run_info_from_manifest_and_degraded_instances(self, tmp_path: Path) -> None:
        run_dir = tmp_path / "pubrun-my_solver_v2-20261128_000000-43210-exec0001a"
        manifest = _make_exec_manifest(
            parent_run_id="  parent_abc123  ",
            run_label="phase-1",
        )
        _write_run(run_dir, manifest)

        info = RunInfo(run_dir)
        assert info.script == "my_solver_v2"
        assert info.entrypoint_type == "exec"
        assert info.parent_run_id == "parent_abc123"

        degraded = RunInfo._make_degraded(run_dir)
        assert degraded is not None
        assert degraded.parent_run_id is None
        assert degraded.entrypoint_type is None

        bare_dir = tmp_path / "pubrun-bare_tool-20261128_000000-1234-bare0001"
        bare_dir.mkdir()
        bare_info = RunInfo(bare_dir)
        assert bare_info.parent_run_id is None
        assert bare_info.entrypoint_type is None

    def test_run_info_from_lock_and_enrich_from_manifest(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # Case 1: Lock carries exec_wrapper=True and parent_run_id
        run_dir = tmp_path / "pubrun-duckdb-20261128_000000-5555-lock0001"
        run_dir.mkdir()
        lock_payload = {
            "pid": 5555,
            "wrapper_pid": 5554,
            "started_at_utc": time.time(),
            "script": "duckdb",
            "run_id": "lock0001",
            "hostname": "local-host",
            "git_commit": "abcdef12",
            "cwd": "/tmp/work",
            "argv": ["-c", "SELECT 1"],
            "sys_argv": ["/usr/bin/duckdb", "-c", "SELECT 1"],
            "exec_wrapper": True,
            "parent_run_id": "parent_lock_77",
        }
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock_payload), encoding="utf-8")

        captured_expected: List[Optional[str]] = []

        def fake_is_same(pid: int, started_at: float, expected_script: Optional[str] = None) -> bool:
            captured_expected.append(expected_script)
            return True

        monkeypatch.setattr("pubrun.status.get_hostname", lambda: "local-host")
        monkeypatch.setattr("pubrun.status.is_same_process", fake_is_same)
        monkeypatch.setattr("pubrun.status.get_rss_bytes", lambda pid: 1024 * 1024)
        monkeypatch.setattr("pubrun.status.get_cpu_percent", lambda pid: 12.5)

        info = RunInfo(run_dir)
        assert info.status == STATUS_RUNNING
        assert info.script == "duckdb"
        assert info.entrypoint_type == "exec"
        assert info.parent_run_id == "parent_lock_77"
        assert captured_expected == ["duckdb"]

        # Case 2: Lock omits parent_run_id and exec_wrapper; _enrich_from_manifest fills them
        run_dir2 = tmp_path / "pubrun-solver-20261128_000000-6666-lock0002"
        run_dir2.mkdir()
        lock_minimal = {
            "pid": 6666,
            "started_at_utc": time.time(),
            "script": "solver",
            "run_id": "lock0002",
            "hostname": "local-host",
            "argv": ["--threads", "4"],
        }
        (run_dir2 / ".pubrun.lock").write_text(json.dumps(lock_minimal), encoding="utf-8")
        startup_manifest = _make_exec_manifest(
            run_id="lock0002",
            exe_basename="solver",
            parent_run_id="parent_from_manifest_88",
            outcome="running",
        )
        _write_run(run_dir2, startup_manifest)

        info2 = RunInfo(run_dir2)
        assert info2.status == STATUS_RUNNING
        assert info2.entrypoint_type == "exec"
        assert info2.parent_run_id == "parent_from_manifest_88"

    def test_live_manifest_uses_executable_basename_for_liveness(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        run_dir = tmp_path / "pubrun-my_solver_v2-20261128_000000-43210-live0001"
        manifest = _make_exec_manifest(
            run_id="live0001",
            exe_basename="my_solver_v2",
            argv=["/opt/solvers/my_solver_v2", "--run"],
            outcome="running",
            hostname="local-host",
        )
        _write_run(run_dir, manifest)

        seen_expected: List[Optional[str]] = []

        def fake_is_same(pid: int, started_at: float, expected_script: Optional[str] = None) -> bool:
            seen_expected.append(expected_script)
            return True

        monkeypatch.setattr("pubrun.status.get_hostname", lambda: "local-host")
        monkeypatch.setattr("pubrun.status.is_same_process", fake_is_same)
        monkeypatch.setattr("pubrun.status.get_rss_bytes", lambda pid: 2048)
        monkeypatch.setattr("pubrun.status.get_cpu_percent", lambda pid: 5.0)

        info = RunInfo(run_dir)
        assert info.status == STATUS_RUNNING
        assert seen_expected == ["my_solver_v2"]

    def test_render_inspect_and_verbose_list_exec_and_sanitization(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr("pubrun.status.use_color", lambda stream: False)
        monkeypatch.setattr("pubrun.status.use_icons", lambda stream: False)

        exec_dir = tmp_path / "pubrun-my_solver-20261128_000000-100-exec0009"
        exec_manifest = _make_exec_manifest(
            run_id="exec0009",
            exe_basename="my_solver\x1b[31m_bad\x07",
            parent_run_id="parent\x1b[32m_run_42\nnext",
        )
        _write_run(exec_dir, exec_manifest)
        exec_info = RunInfo(exec_dir)

        inspected = render_inspect(exec_info)
        assert "Executable:" in inspected
        assert "Script:" not in inspected
        assert "my_solver_bad" in inspected
        assert "Parent Run:" in inspected
        assert "parent_run_42 next" in inspected
        assert "\x1b[" not in inspected
        assert "\x07" not in inspected

        verbose = render_verbose_list([exec_info])
        assert "Parent Run:" in verbose
        assert "parent_run_42 next" in verbose
        assert "\x1b[" not in verbose

        # Python run keeps Script: and omits Parent Run when unset
        py_dir = tmp_path / "pubrun-train.py-20261128_000000-200-py000001"
        _write_run(py_dir, _make_python_manifest())
        py_info = RunInfo(py_dir)
        py_inspected = render_inspect(py_info)
        assert "Script:" in py_inspected
        assert "Executable:" not in py_inspected
        assert "Parent Run:" not in py_inspected

        py_verbose = render_verbose_list([py_info])
        assert "Parent Run:" not in py_verbose

    def test_close_out_crashed_run_preserves_exec_and_parent_run_id(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        run_dir = tmp_path / "pubrun-rscript-20261128_000000-7777-crash001"
        run_dir.mkdir()
        lock_data = {
            "pid": 7777,
            "wrapper_pid": 7776,
            "started_at_utc": 1700000000.0,
            "script": "Rscript",
            "run_id": "crash001",
            "hostname": "local-host",
            "git_commit": "11223344",
            "cwd": "/tmp/work",
            "argv": ["analysis.R"],
            "sys_argv": ["/usr/bin/Rscript", "analysis.R"],
            "exec_wrapper": True,
            "parent_run_id": "outer_parent_55",
        }
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock_data), encoding="utf-8")

        monkeypatch.setattr("pubrun.status.get_hostname", lambda: "local-host")
        monkeypatch.setattr("pubrun.status.is_same_process", lambda *a, **kw: False)

        close_out_crashed_run(run_dir, lock_data)

        assert not (run_dir / ".pubrun.lock").exists()
        closed_manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        _validate_manifest_schema(closed_manifest)
        assert closed_manifest["status"]["outcome"] == "crashed"
        assert closed_manifest["run"]["parent_run_id"] == "outer_parent_55"
        assert closed_manifest["invocation"]["entrypoint_type"] == "exec"
        assert closed_manifest["invocation"]["executable"]["basename"] == "Rscript"
        assert closed_manifest["invocation"]["executable"]["capture_state"] == {"status": "partial"}

        reloaded = RunInfo(run_dir)
        assert reloaded.status == STATUS_CRASHED
        assert reloaded.script == "Rscript"
        assert reloaded.entrypoint_type == "exec"
        assert reloaded.parent_run_id == "outer_parent_55"


# ---------------------------------------------------------------------------
# 3. src/pubrun/report/diagnostics.py consumer tests
# ---------------------------------------------------------------------------


class TestDiagnosticsExecSupport:
    def test_print_report_basic_standard_deep_and_packages(self, tmp_path: Path) -> None:
        manifest = _make_exec_manifest(
            run_id="exec_diag1",
            parent_run_id="parent_root_01",
            run_label="sim-batch-3",
            exe_basename="docker",
            exe_path="/usr/bin/docker",
            exe_real_path="/usr/bin/docker",
            exe_format="elf",
            exe_sha256="abcdef0123456789" * 4,
            exe_version="Docker version 27.1.0",
            container={
                "runtime": "docker",
                "subcommand": "run",
                "image": "ghcr.io/lab/sim:1.2.3",
                "image_path": None,
                "image_size_bytes": None,
                "image_mtime": None,
                "image_sha256": "1122334455667788" * 4,
                "image_sha256_skipped": None,
            },
            argv=["docker", "run", "ghcr.io/lab/sim:1.2.3"],
        )
        mpath = _write_run(tmp_path / "run_exec", manifest)

        # --basic
        buf_basic = io.StringIO()
        print_report(str(mpath), depth="basic", out=buf_basic)
        basic_out = buf_basic.getvalue()
        assert "Executable  : docker" in basic_out
        assert "Parent Run  : parent_root_01" in basic_out
        assert "Label       : sim-batch-3" in basic_out
        assert "<interactive or module>" not in basic_out
        assert Colors.DIM not in basic_out

        # --standard
        buf_std = io.StringIO()
        print_report(str(mpath), depth="standard", out=buf_std)
        std_out = buf_std.getvalue()
        assert "Executable  : /usr/bin/docker (elf, sha256:abcdef012345)" in std_out
        assert "Version     : Docker version 27.1.0" in std_out
        assert "Container   : docker ghcr.io/lab/sim:1.2.3 (sha256:112233445566)" in std_out
        assert "Python      : suppressed (non-Python exec wrapper)" in std_out
        assert "Packages    : suppressed (non-Python exec wrapper)" in std_out
        assert "None (vunknown)" not in std_out
        assert "0 recorded" not in std_out
        assert "<interactive or module>" not in std_out
        assert Colors.DIM not in std_out

        # --deep
        buf_deep = io.StringIO()
        print_report(str(mpath), depth="deep", out=buf_deep)
        deep_out = buf_deep.getvalue()
        assert "(capture suppressed: non-Python exec wrapper)" in deep_out
        assert "(None captured)" not in deep_out.split("[ Packages ]", 1)[1].split("[ Data Files ]", 1)[0]
        assert Colors.DIM not in deep_out

        # section="packages"
        buf_pkgs = io.StringIO()
        print_report(str(mpath), section="packages", out=buf_pkgs)
        pkgs_out = buf_pkgs.getvalue()
        assert "[ Packages ]" in pkgs_out
        assert "(capture suppressed: non-Python exec wrapper)" in pkgs_out
        assert "(None captured)" not in pkgs_out

    def test_print_report_sha256_skipped_and_suppressed_without_detail(self, tmp_path: Path) -> None:
        manifest = _make_exec_manifest(
            exe_sha256=None,
            exe_sha256_skipped="exceeds size cap",
            python_section={"capture_state": {"status": "suppressed"}},
            packages_section={"capture_state": {"status": "suppressed"}},
        )
        mpath = _write_run(tmp_path / "run_skip", manifest)

        buf = io.StringIO()
        print_report(str(mpath), depth="deep", out=buf)
        out = buf.getvalue()
        assert "sha256 skipped: exceeds size cap" in out
        assert "Python      : suppressed\n" in out
        assert "Packages    : suppressed\n" in out
        assert "  (capture suppressed)\n" in out

    def test_print_report_sanitizes_ansi_and_control_characters(self, tmp_path: Path) -> None:
        manifest = _make_exec_manifest(
            parent_run_id="par\x1b[31m_id\x07",
            run_label="lbl\x1b]0;title\x07_ok\nline2",
            exe_basename="bin\x1b[1m_name\r\x07",
            exe_real_path="/opt/\x1b[35mbin_name",
            exe_version="v1.0\x1b[33m-beta\x07",
            container={
                "runtime": "docker\x1b[31m",
                "subcommand": "run",
                "image": "img\x1b[36m:latest\x07",
                "image_path": None,
                "image_size_bytes": None,
                "image_mtime": None,
                "image_sha256": None,
                "image_sha256_skipped": None,
            },
            python_section={
                "capture_state": {
                    "status": "suppressed",
                    "detail": "non-Python\x1b[31m exec\x07",
                }
            },
            packages_section={
                "capture_state": {
                    "status": "suppressed",
                    "detail": "pkg\x1b[32m suppressed\x07",
                }
            },
        )
        mpath = _write_run(tmp_path / "run_ansi", manifest)

        buf = io.StringIO()
        print_report(str(mpath), depth="deep", out=buf)
        out = buf.getvalue()
        assert "\x1b" not in out
        assert "\x07" not in out
        assert "Parent Run  : par_id" in out
        assert "Label       : lbl_ok line2" in out
        assert "Executable  : bin_name" in out
        assert "Version     : v1.0-beta" in out
        assert "Container   : docker img:latest" in out
        assert "Python      : suppressed (non-Python exec)" in out
        assert "Packages    : suppressed (pkg suppressed)" in out
        assert "(capture suppressed: pkg suppressed)" in out

    def test_print_resources_report_and_python_parity(self, tmp_path: Path) -> None:
        exec_mpath = _write_run(tmp_path / "run_res_exec", _make_exec_manifest(exe_basename="duckdb"))
        buf_exec = io.StringIO()
        print_resources_report(str(exec_mpath), out=buf_exec)
        res_out = buf_exec.getvalue()
        assert "Executable  : duckdb" in res_out
        assert "<interactive or module>" not in res_out
        assert Colors.DIM not in res_out

        payload, _ = build_resources_payload(str(exec_mpath))
        assert payload["script"] == "duckdb"

        # Python run formatting stays intact
        py_mpath = _write_run(tmp_path / "run_res_py", _make_python_manifest())
        buf_py_show = io.StringIO()
        print_report(str(py_mpath), depth="standard", out=buf_py_show)
        py_show_out = buf_py_show.getvalue()
        assert "Script      : train.py" in py_show_out
        assert "Python      : /usr/bin/python3 (v3.11.8)" in py_show_out
        assert "Packages    : 1 recorded" in py_show_out

        buf_py_res = io.StringIO()
        print_resources_report(str(py_mpath), out=buf_py_res)
        assert "Script      : train.py" in buf_py_res.getvalue()


# ---------------------------------------------------------------------------
# 4. src/pubrun/report/reproducibility.py consumer tests
# ---------------------------------------------------------------------------


class TestReproducibilityExecSupport:
    def test_exec_manifest_outside_git_with_binary_hash_is_honest(self) -> None:
        manifest = _make_exec_manifest(
            include_subprocesses_enabled=False,
        )
        assessment = assess_run(manifest, current_hostname="compute-node-01", preflight=False)
        finding_codes = {f["code"] for f in assessment["findings"]}
        cats = {c["name"]: c for c in assessment["categories"]}

        assert [c["name"] for c in assessment["categories"]] == list(CATEGORY_ORDER)
        assert "python_runtime_missing" not in finding_codes
        assert "packages_off" not in finding_codes
        assert "subprocess_tracking_off" not in finding_codes
        assert "subprocess_unknown" not in finding_codes
        assert "sparse_or_legacy_manifest" not in finding_codes
        assert "executable_unhashed" not in finding_codes

        assert cats["source"]["status"] == "adequate"
        assert cats["source"]["evidence_status"] == "observed"
        assert "a1b2c3d4e5f6" in cats["source"]["summary"]

        assert cats["runtime"]["status"] == "adequate"
        assert cats["runtime"]["evidence_status"] == "observed"
        assert cats["runtime"]["summary"] == "Executable, host OS, and hardware metadata recorded."

        assert cats["dependencies"]["name"] == "dependencies"
        assert cats["dependencies"]["status"] == "not_checked"
        assert cats["dependencies"]["evidence_status"] == "not_checked"
        assert cats["dependencies"]["finding_codes"] == []
        assert (
            cats["dependencies"]["summary"]
            == "Non-Python exec run; Python package inventory is not applicable."
        )

    def test_exec_manifest_with_subprocesses_enabled_false_skips_warning(self) -> None:
        manifest = _make_exec_manifest(include_subprocesses_enabled=True)
        assessment = assess_run(manifest, current_hostname="compute-node-01", preflight=False)
        finding_codes = {f["code"] for f in assessment["findings"]}
        assert "subprocess_tracking_off" not in finding_codes
        assert "subprocess_unknown" not in finding_codes
        assert "sparse_or_legacy_manifest" not in finding_codes

    def test_container_image_sha256_satisfies_source_outside_git(self) -> None:
        manifest = _make_exec_manifest(
            exe_basename="apptainer",
            exe_sha256=None,
            exe_sha256_skipped="exceeds cap",
            container={
                "runtime": "apptainer",
                "subcommand": "exec",
                "image": "model.sif",
                "image_path": "/images/model.sif",
                "image_size_bytes": 1024,
                "image_mtime": 1700000000.0,
                "image_sha256": "fedcba9876543210" * 4,
                "image_sha256_skipped": None,
            },
            git_section={"capture_state": {"status": "suppressed"}},
        )
        assessment = assess_run(manifest, current_hostname="compute-node-01", preflight=False)
        cats = {c["name"]: c for c in assessment["categories"]}
        finding_codes = {f["code"] for f in assessment["findings"]}
        assert "executable_unhashed" not in finding_codes
        assert cats["source"]["status"] == "adequate"
        assert cats["source"]["evidence_status"] == "observed"
        assert "fedcba987654" in cats["source"]["summary"]

    def test_unhashed_exec_outside_git_emits_executable_unhashed(self) -> None:
        manifest = _make_exec_manifest(
            exe_sha256=None,
            exe_sha256_skipped="exceeds cap",
            container=None,
        )
        assessment = assess_run(manifest, current_hostname="compute-node-01", preflight=False)
        cats = {c["name"]: c for c in assessment["categories"]}
        finding_codes = {f["code"] for f in assessment["findings"]}
        assert "executable_unhashed" in finding_codes
        assert cats["source"]["status"] == "uncertain"

    def test_exec_missing_executable_identity_flags_runtime(self) -> None:
        manifest = _make_exec_manifest()
        manifest["invocation"]["executable"] = {"capture_state": {"status": "unavailable"}}
        assessment = assess_run(manifest, current_hostname="compute-node-01", preflight=False)
        cats = {c["name"]: c for c in assessment["categories"]}
        finding_codes = {f["code"] for f in assessment["findings"]}
        assert "executable_identity_missing" in finding_codes
        assert "python_runtime_missing" not in finding_codes
        assert cats["runtime"]["status"] == "uncertain"

    def test_exec_preflight_records_python_version_not_checked(self) -> None:
        manifest = _make_exec_manifest(hostname=platform.node())
        assessment = assess_run(
            manifest,
            current_hostname=platform.node(),
            preflight=True,
        )
        py_checks = [
            c
            for c in assessment["preflight"]["checks"]
            if c.get("name") == "python_version"
        ]
        assert len(py_checks) == 1
        assert py_checks[0]["comparison"] == "not_checked"
        assert py_checks[0]["evidence_status"] == "not_checked"
        cats = {c["name"]: c for c in assessment["categories"]}
        assert cats["runtime"]["status"] == "adequate"

    def test_python_manifest_reproducibility_behavior_preserved(self) -> None:
        py_manifest = _make_python_manifest(packages_suppressed=True)
        py_manifest["python"] = {"capture_state": {"status": "suppressed"}}
        py_manifest["capture"]["subprocesses_enabled"] = False
        assessment = assess_run(py_manifest, current_hostname="compute-node-01", preflight=False)
        finding_codes = {f["code"] for f in assessment["findings"]}
        assert "python_runtime_missing" in finding_codes
        assert "packages_off" in finding_codes
        assert "subprocess_tracking_off" in finding_codes


# ---------------------------------------------------------------------------
# 5. src/pubrun/report/methods.py consumer tests
# ---------------------------------------------------------------------------


class TestMethodsExecSupport:
    def test_generate_report_markdown_and_latex_for_exec_variants(self) -> None:
        df = {
            "inputs": [
                {
                    "path": "/data/input_matrix.csv",
                    "role": "input",
                    "entry_type": "file",
                    "evidence_strength": "verified",
                    "digest": {"algorithm": "sha256", "value": "1234" * 16},
                }
            ],
            "outputs": [],
            "mixed": [],
        }
        elf = _make_exec_manifest(
            exe_basename="my_solver_v2",
            exe_sha256="a1b2c3d4e5f60718" * 4,
            exe_version="solver 2.3_rc1",
            git_section={
                "commit": "abcdef1234567890",
                "dirty": False,
                "remote_url": {"representation": "plain", "value": "https://example.org/sim.git"},
                "capture_state": {"status": "complete"},
            },
            data_files=df,
        )

        md = generate_report(elf, "markdown")
        assert "my_solver_v2" in md
        assert "solver 2.3_rc1" in md
        assert "a1b2c3d4e5f6" in md
        assert "abcdef12" in md
        assert "pubrun v0.9.0" in md
        assert "Data file provenance tracked 1 file record" in md
        assert md.index("Data file provenance tracked") < md.index("**References:**")
        assert "Python unknown" not in md
        assert "Standard library dependencies were utilized" not in md
        assert "\u2014" not in md
        assert "\u2013" not in md

        tex = generate_report(elf, "latex")
        assert r"\texttt{my\_solver\_v2}" in tex
        assert r"solver 2.3\_rc1" in tex
        assert r"\texttt{a1b2c3d4e5f6}" in tex
        assert r"\texttt{abcdef12}" in tex
        assert "Data file provenance tracked 1 file record" in tex
        assert tex.index("Data file provenance tracked") < tex.index("%% Ensure you add")
        assert "Python unknown" not in tex
        assert "Standard library dependencies were utilized" not in tex
        assert "\u2014" not in tex
        assert "\u2013" not in tex

        # Container invocation in both formats
        container_manifest = _make_exec_manifest(
            exe_basename="apptainer",
            exe_sha256="1122334455667788" * 4,
            container={
                "runtime": "apptainer",
                "subcommand": "exec",
                "image": "sim_image_v1.sif",
                "image_path": "/images/sim_image_v1.sif",
                "image_size_bytes": 10000,
                "image_mtime": 1700000000.0,
                "image_sha256": "9988776655443322" * 4,
                "image_sha256_skipped": None,
            },
        )
        c_md = generate_report(container_manifest, "markdown")
        assert "`sim_image_v1.sif`" in c_md
        assert "via apptainer" in c_md
        assert "998877665544" in c_md
        assert "No Git source commit was recorded for this run." in c_md

        c_tex = generate_report(container_manifest, "latex")
        assert r"\texttt{sim\_image\_v1.sif}" in c_tex
        assert "via apptainer" in c_tex
        assert r"\texttt{998877665544}" in c_tex

    def test_generate_report_multi_homogeneous_heterogeneous_mixed_and_python(self) -> None:
        exec_a1 = _make_exec_manifest(run_id="e1", exe_basename="my_solver_v2")
        exec_a2 = _make_exec_manifest(run_id="e2", exe_basename="my_solver_v2")
        exec_b = _make_exec_manifest(
            run_id="e3",
            exe_basename="duckdb",
            exe_sha256="fedcba9876543210" * 4,
            exe_version="v1.1.0",
        )
        py_1 = _make_python_manifest(run_id="p1", py_version="3.11.8 (main)")
        py_2 = _make_python_manifest(run_id="p2", py_version="3.12.2 (main)")
        py_supp = _make_python_manifest(run_id="p3", packages_suppressed=True)

        # 1. Homogeneous exec set: no Executable variance row
        homo = generate_report_multi([exec_a1, exec_a2], "markdown")
        assert "across 2 runs" in homo
        assert "Environment variation" not in homo
        assert "Python unknown" not in homo

        # 2. Heterogeneous exec set: shows Executable variance row in Markdown, LaTeX, and payload
        hetero_md = generate_report_multi([exec_a1, exec_b], "markdown")
        assert "- Executable:" in hetero_md
        assert "my_solver_v2" in hetero_md
        assert "duckdb" in hetero_md
        assert "Python unknown" not in hetero_md

        hetero_tex = generate_report_multi([exec_a1, exec_b], "latex")
        assert "%   Executable:" in hetero_tex
        assert r"my\_solver\_v2" in hetero_tex

        hetero_payload = build_methods_payload([exec_a1, exec_b], "markdown")
        assert "Executable" in hetero_payload["variance"]

        # 3. Mixed Python + exec set: never displays "unknown" for Python; packages distinguish exec
        mixed_md = generate_report_multi([exec_a1, py_1], "markdown")
        assert "- Executable:" in mixed_md
        assert "(non-Python exec)" in mixed_md
        assert "- Python: (non-Python exec), 3.11.8" in mixed_md
        assert "(not applicable; non-Python exec)" in mixed_md
        assert "Python: 3.11.8, unknown" not in mixed_md

        # 4. Pure-Python multi-run output stays unchanged (no Executable row; suppressed stays disabled)
        py_multi = generate_report_multi([py_1, py_2], "markdown")
        assert "- Executable:" not in py_multi
        assert "- Python: 3.11.8, 3.12.2" in py_multi

        py_supp_multi = generate_report_multi([py_1, py_supp], "markdown")
        assert "- Executable:" not in py_supp_multi
        assert "(package capture disabled)" in py_supp_multi
        assert "(not applicable; non-Python exec)" not in py_supp_multi

        py_payload = build_methods_payload([py_1, py_2], "markdown")
        assert "Executable" not in py_payload["variance"]


# ---------------------------------------------------------------------------
# 6. CLI parity (`pubrun exec --file-level sample_hash`, `pubrun --info`) and
#    `exec` + local container image offline preflight verification (72bop-ruw96)
# ---------------------------------------------------------------------------


def _cli_subprocess_env(extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Build a clean subprocess environment rooted on this checkout's ``src/``."""
    import os

    src_dir = Path(__file__).resolve().parents[1] / "src"
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("PUBRUN_", "SLURM_", "PBS_", "LSB_", "SGE_"))
    }
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{src_dir}{os.pathsep}{existing}" if existing else str(src_dir)
    env["NO_COLOR"] = "1"
    env["PUBRUN_ICONS"] = "never"
    if extra:
        env.update(extra)
    return env


class TestExecCliAndInfoParity:
    """Behavioral tests for `pubrun exec --file-level sample_hash` and `pubrun --info` force_console."""

    def test_exec_cli_file_level_sample_hash_large_file_and_directory(self, tmp_path: Path) -> None:
        import subprocess
        import sys

        runs_dir = tmp_path / "runs"
        large_file = tmp_path / "dataset.bin"
        # > 3 MiB so sampled_3x1mib_v1 samples three 1 MiB windows (3145728 bytes)
        large_file.write_bytes(b"A" * (3 * 1024 * 1024 + 4096))

        data_dir = tmp_path / "dataset_dir"
        data_dir.mkdir()
        (data_dir / "part_0.csv").write_text("x,y\n1,2\n", encoding="utf-8")
        (data_dir / "part_1.csv").write_text("x,y\n3,4\n", encoding="utf-8")

        res = subprocess.run(
            [
                sys.executable,
                "-m",
                "pubrun",
                "exec",
                "--dir",
                str(runs_dir),
                "--file-level",
                "sample_hash",
                "--input",
                str(large_file),
                "--input",
                str(data_dir),
                "--no-version-probe",
                "--quiet",
                "--",
                sys.executable,
                "-c",
                "print('ok')",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(tmp_path),
            env=_cli_subprocess_env(),
            timeout=60,
        )
        assert res.returncode == 0, f"stdout={res.stdout}\nstderr={res.stderr}"

        manifests = list(runs_dir.glob("*/manifest.json"))
        assert len(manifests) == 1
        manifest = json.loads(manifests[0].read_text(encoding="utf-8"))
        inputs = manifest["data_files"]["inputs"]

        file_recs = [r for r in inputs if r.get("entry_type") == "file"]
        dir_recs = [r for r in inputs if r.get("entry_type") == "directory"]
        assert len(file_recs) == 1
        assert len(dir_recs) == 1

        f_rec = file_recs[0]
        assert f_rec["digest"]["algorithm"] == "sampled_3x1mib_v1"
        assert f_rec["hash_algorithm"] == "sampled_3x1mib_v1"
        assert f_rec["hash_status"] == "sampled"
        assert f_rec["hash_stats"]["bytes_hashed"] == 3145728

        d_rec = dir_recs[0]
        assert d_rec["digest"]["algorithm"] == "dir_fingerprint_v1"
        assert d_rec["hash_algorithm"] == "dir_fingerprint_v1"

    def test_info_reports_force_console_false_by_default_and_true_under_full_mode(
        self, tmp_path: Path
    ) -> None:
        import subprocess
        import sys

        res_default = subprocess.run(
            [sys.executable, "-m", "pubrun", "--info"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(tmp_path),
            env=_cli_subprocess_env(),
            timeout=30,
        )
        assert res_default.returncode == 0, res_default.stderr
        assert "force_console:       False" in res_default.stdout
        assert "force_console:       None" not in res_default.stdout

        res_full = subprocess.run(
            [sys.executable, "-m", "pubrun", "--info"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(tmp_path),
            env=_cli_subprocess_env({"PUBRUN_IMPORT_MODE": "full"}),
            timeout=30,
        )
        assert res_full.returncode == 0, res_full.stderr
        assert "Active mode:         full" in res_full.stdout
        assert "force_console:       True" in res_full.stdout


class TestExecAndContainerPreflight:
    """Behavioral tests for `assess_run(..., preflight=True)` on `exec` binaries and local container images."""

    @staticmethod
    def _check_by_name(assessment: Dict[str, Any], name: str) -> Dict[str, Any]:
        matches = [c for c in assessment["preflight"]["checks"] if c.get("name") == name]
        assert len(matches) == 1, f"expected 1 check named {name!r}, got {matches}"
        return matches[0]

    def test_exec_binary_preflight_all_states_and_never_executes_binary(
        self, tmp_path: Path
    ) -> None:
        import hashlib
        import os
        import sys

        marker = tmp_path / "should_not_run.txt"
        exe_file = tmp_path / "solver_bin.sh"
        body = f"#!/bin/sh\necho ran > {marker}\n".encode("utf-8")
        exe_file.write_bytes(body)
        if os.name != "nt":
            exe_file.chmod(0o755)
        digest = hashlib.sha256(body).hexdigest()

        base_manifest = _make_exec_manifest(
            exe_basename=exe_file.name,
            exe_path=str(exe_file),
            exe_real_path=str(exe_file.resolve()),
            exe_sha256=digest,
            hostname=platform.node(),
        )
        base_manifest["invocation"]["executable"]["size_bytes"] = len(body)

        # 1. Matching binary (and no entrypoint_script check, never executes binary)
        res_match = assess_run(
            base_manifest,
            current_hostname=platform.node(),
            preflight=True,
            cwd=tmp_path,
        )
        assert not marker.exists(), "preflight must never execute recorded binary"
        assert all(c.get("name") != "entrypoint_script" for c in res_match["preflight"]["checks"])
        chk_match = self._check_by_name(res_match, "entrypoint_executable")
        assert chk_match["comparison"] == "match"
        assert chk_match["evidence_status"] == "observed"

        # 2. Exceeds max_hash_bytes -> not_checked
        res_cap = assess_run(
            base_manifest,
            current_hostname=platform.node(),
            preflight=True,
            cwd=tmp_path,
            max_hash_bytes=len(body) - 1,
        )
        chk_cap = self._check_by_name(res_cap, "entrypoint_executable")
        assert chk_cap["comparison"] == "not_checked"
        assert chk_cap["evidence_status"] == "not_checked"

        # 3. Hash-modified binary (same size, different bytes) -> preflight_executable_hash_mismatch
        exe_file.write_bytes(b"X" + body[1:])
        if os.name != "nt":
            exe_file.chmod(0o755)
        res_hash = assess_run(
            base_manifest,
            current_hostname=platform.node(),
            preflight=True,
            cwd=tmp_path,
        )
        chk_hash = self._check_by_name(res_hash, "entrypoint_executable")
        assert chk_hash["comparison"] == "mismatch"
        assert "preflight_executable_hash_mismatch" in {f["code"] for f in res_hash["findings"]}

        # 4. Size-modified binary with check_hashes=False -> preflight_executable_size_mismatch
        exe_file.write_bytes(body + b"\n# extra bytes\n")
        if os.name != "nt":
            exe_file.chmod(0o755)
        res_size = assess_run(
            base_manifest,
            current_hostname=platform.node(),
            preflight=True,
            cwd=tmp_path,
            check_hashes=False,
        )
        chk_size = self._check_by_name(res_size, "entrypoint_executable")
        assert chk_size["comparison"] == "mismatch"
        assert "preflight_executable_size_mismatch" in {f["code"] for f in res_size["findings"]}

        # 5. Non-executable POSIX binary -> preflight_executable_not_executable
        if sys.platform != "win32":
            exe_file.chmod(0o644)
            try:
                res_noexec = assess_run(
                    base_manifest,
                    current_hostname=platform.node(),
                    preflight=True,
                    cwd=tmp_path,
                )
                chk_noexec = self._check_by_name(res_noexec, "entrypoint_executable")
                assert chk_noexec["comparison"] == "mismatch"
                assert "preflight_executable_not_executable" in {
                    f["code"] for f in res_noexec["findings"]
                }
            finally:
                exe_file.chmod(0o755)

        # 6. Missing binary -> preflight_executable_missing
        exe_file.unlink()
        res_missing = assess_run(
            base_manifest,
            current_hostname=platform.node(),
            preflight=True,
            cwd=tmp_path,
        )
        chk_missing = self._check_by_name(res_missing, "entrypoint_executable")
        assert chk_missing["comparison"] == "mismatch"
        assert "preflight_executable_missing" in {f["code"] for f in res_missing["findings"]}

        # 7. Missing identity -> not_checked
        no_id_manifest = _make_exec_manifest(hostname=platform.node())
        no_id_manifest["invocation"]["executable"] = {}
        res_noid = assess_run(
            no_id_manifest,
            current_hostname=platform.node(),
            preflight=True,
            cwd=tmp_path,
        )
        chk_noid = self._check_by_name(res_noid, "entrypoint_executable")
        assert chk_noid["comparison"] == "not_checked"
        assert chk_noid["evidence_status"] == "not_checked"
        assert not marker.exists()

    def test_local_container_image_preflight_and_remote_passthrough(self, tmp_path: Path) -> None:
        import hashlib
        import os

        runtime_bin = tmp_path / "apptainer"
        runtime_bytes = b"#!/bin/sh\nexit 0\n"
        runtime_bin.write_bytes(runtime_bytes)
        if os.name != "nt":
            runtime_bin.chmod(0o755)
        runtime_sha = hashlib.sha256(runtime_bytes).hexdigest()

        img_file = tmp_path / "model.sif"
        img_bytes = b"SIF-IMAGE-PAYLOAD-V1" * 16
        img_file.write_bytes(img_bytes)
        img_sha = hashlib.sha256(img_bytes).hexdigest()

        container_manifest = _make_exec_manifest(
            exe_basename="apptainer",
            exe_path=str(runtime_bin),
            exe_real_path=str(runtime_bin.resolve()),
            exe_sha256=runtime_sha,
            container={
                "runtime": "apptainer",
                "subcommand": "exec",
                "image": "model.sif",
                "image_path": str(img_file),
                "image_size_bytes": len(img_bytes),
                "image_mtime": 1700000000.0,
                "image_sha256": img_sha,
                "image_sha256_skipped": None,
            },
            hostname=platform.node(),
        )
        container_manifest["invocation"]["executable"]["size_bytes"] = len(runtime_bytes)

        # 1. Local container image matches
        res_ok = assess_run(
            container_manifest,
            current_hostname=platform.node(),
            preflight=True,
            cwd=tmp_path,
        )
        img_ok = self._check_by_name(res_ok, "entrypoint_container_image")
        assert img_ok["comparison"] == "match"
        assert img_ok["evidence_status"] == "observed"

        # 2. Local container image exceeds max_hash_bytes -> not_checked
        res_cap = assess_run(
            container_manifest,
            current_hostname=platform.node(),
            preflight=True,
            cwd=tmp_path,
            max_hash_bytes=len(img_bytes) - 1,
        )
        img_cap = self._check_by_name(res_cap, "entrypoint_container_image")
        assert img_cap["comparison"] == "not_checked"
        assert img_cap["evidence_status"] == "not_checked"

        # 3. Local container image hash mismatch
        img_file.write_bytes(b"X" + img_bytes[1:])
        res_hash = assess_run(
            container_manifest,
            current_hostname=platform.node(),
            preflight=True,
            cwd=tmp_path,
        )
        img_hash = self._check_by_name(res_hash, "entrypoint_container_image")
        assert img_hash["comparison"] == "mismatch"
        assert "preflight_container_image_hash_mismatch" in {
            f["code"] for f in res_hash["findings"]
        }

        # 4. Local container image size mismatch with check_hashes=False
        img_file.write_bytes(img_bytes + b"EXTRA")
        res_size = assess_run(
            container_manifest,
            current_hostname=platform.node(),
            preflight=True,
            cwd=tmp_path,
            check_hashes=False,
        )
        img_size = self._check_by_name(res_size, "entrypoint_container_image")
        assert img_size["comparison"] == "mismatch"
        assert "preflight_container_image_size_mismatch" in {
            f["code"] for f in res_size["findings"]
        }

        # 5. Local container image missing (even if runtime binary is also missing)
        img_file.unlink()
        res_miss = assess_run(
            container_manifest,
            current_hostname=platform.node(),
            preflight=True,
            cwd=tmp_path,
        )
        img_miss = self._check_by_name(res_miss, "entrypoint_container_image")
        assert img_miss["comparison"] == "mismatch"
        assert "preflight_container_image_missing" in {
            f["code"] for f in res_miss["findings"]
        }

        # 6. Remote registry reference (image_path: None) left untouched
        remote_manifest = _make_exec_manifest(
            exe_basename="apptainer",
            exe_path=str(runtime_bin),
            exe_real_path=str(runtime_bin.resolve()),
            exe_sha256=runtime_sha,
            container={
                "runtime": "docker",
                "subcommand": "run",
                "image": "alpine:3.20",
                "image_path": None,
                "image_size_bytes": None,
                "image_mtime": None,
                "image_sha256": None,
                "image_sha256_skipped": None,
            },
            hostname=platform.node(),
        )
        remote_manifest["invocation"]["executable"]["size_bytes"] = len(runtime_bytes)
        res_remote = assess_run(
            remote_manifest,
            current_hostname=platform.node(),
            preflight=True,
            cwd=tmp_path,
        )
        assert all(
            c.get("name") != "entrypoint_container_image"
            for c in res_remote["preflight"]["checks"]
        )
