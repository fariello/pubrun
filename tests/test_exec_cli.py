"""End-to-end CLI tests for ``pubrun exec`` and lock-only exec ``pubrun rerun``."""
import json
import os
import signal
import stat
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional

import pytest

PYTHON = sys.executable
REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
SCHEMA_PATH = REPO_ROOT / "schemas" / "manifest.schema.json"


def _clean_env(extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    """Build a clean subprocess environment with ``src/`` on PYTHONPATH and no ambient PUBRUN_*."""
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("PUBRUN_")
    }
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = f"{SRC_DIR}{os.pathsep}{existing}" if existing else str(SRC_DIR)
    env["NO_COLOR"] = "1"
    if extra:
        env.update(extra)
    return env


def run_pubrun(
    *args: str,
    cwd: Optional[Path] = None,
    env: Optional[Dict[str, str]] = None,
    timeout: int = 30,
) -> subprocess.CompletedProcess:
    """Invoke ``python3 -m pubrun ...`` in a fresh subprocess with clean environment."""
    cmd = [PYTHON, "-m", "pubrun", *args]
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(cwd) if cwd is not None else os.getcwd(),
        env=_clean_env(env),
        timeout=timeout,
    )


def _find_run_dirs(runs_dir: Path) -> List[Path]:
    """Return all ``pubrun-*`` run directories under ``runs_dir`` sorted by name."""
    if not runs_dir.is_dir():
        return []
    return sorted(
        p for p in runs_dir.iterdir()
        if p.is_dir() and p.name.startswith("pubrun-")
    )


def _dead_pid() -> int:
    """Spawn a short-lived process, wait for exit, and return its now-dead PID."""
    proc = subprocess.Popen([PYTHON, "-c", "pass"])
    proc.wait(timeout=30)
    return proc.pid


def _make_executable_tool(tmp_path: Path, name: str, body: str) -> List[str]:
    """Create a runnable non-Python shell script on POSIX or Python script on Windows."""
    if sys.platform != "win32":
        tool = tmp_path / name
        tool.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
        tool.chmod(tool.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        return [str(tool)]
    tool = tmp_path / f"{name}.py"
    tool.write_text(body, encoding="utf-8")
    return [PYTHON, str(tool)]


class TestExecCliHelp:
    """Verify help surfaces for ``pubrun --help``, ``pubrun exec --help``, and ``pubrun run --help``."""

    def test_top_level_help_lists_exec_in_groups_and_commands(self) -> None:
        res = run_pubrun("--help")
        assert res.returncode == 0
        assert "Setup & run:" in res.stdout
        setup_line = next(
            line for line in res.stdout.splitlines() if "Setup & run:" in line
        )
        assert "exec" in setup_line
        assert "run" in setup_line
        after_avail = res.stdout.split("Available core commands:", 1)[1]
        assert "    exec " in after_avail

    def test_exec_help_documents_options_and_examples(self) -> None:
        res = run_pubrun("exec", "--help")
        assert res.returncode == 0
        assert "Examples:" in res.stdout
        after_examples = res.stdout.split("Examples:", 1)[1]
        assert "  pubrun exec" in after_examples
        for flag in (
            "--input",
            "--output",
            "--resource-scope",
            "--console",
            "--nested",
            "--no-version-probe",
            "--quiet",
            "--dir",
            "--group",
            "--label",
            "--sample-interval",
            "--file-level",
        ):
            assert flag in res.stdout, f"missing {flag} in `pubrun exec --help`"
        collapsed = " ".join(res.stdout.split())
        assert "sample_hash" in collapsed
        assert "where the new run folder is written" in collapsed

    def test_help_word_translations_for_exec(self) -> None:
        res1 = run_pubrun("help", "exec")
        assert res1.returncode == 0
        assert "usage: pubrun exec" in res1.stdout.lower()

        res2 = run_pubrun("exec", "help")
        assert res2.returncode == 0
        assert "usage: pubrun exec" in res2.stdout.lower()

    def test_run_help_preserves_python_import_mode_override(self) -> None:
        res = run_pubrun("run", "--help")
        assert res.returncode == 0
        assert "--mode" in res.stdout
        assert "PUBRUN_IMPORT_MODE" in res.stdout


class TestExecCliEndToEnd:
    """End-to-end execution, schema validation, and downstream CLI interoperability."""

    def test_exec_full_workflow_and_downstream_commands(self, tmp_path: Path) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        runs_dir = tmp_path / "runs"
        in_file = tmp_path / "input.csv"
        out_file = tmp_path / "output.txt"
        in_file.write_text("col1,col2\n1,2\n", encoding="utf-8")

        if sys.platform != "win32":
            cmd = _make_executable_tool(
                tmp_path,
                "solver.sh",
                f'echo "solver stdout line"\n'
                f'echo "solver stderr line" >&2\n'
                f'cat "{in_file}" > "{out_file}"\n'
                f'echo "done" >> "{out_file}"\n',
            )
            expected_exe_name = "solver.sh"
        else:
            py_body = (
                "import sys\n"
                "from pathlib import Path\n"
                "print('solver stdout line')\n"
                "print('solver stderr line', file=sys.stderr)\n"
                f"Path(r'{out_file}').write_text(Path(r'{in_file}').read_text(encoding='utf-8') + 'done\\n', encoding='utf-8')\n"
            )
            cmd = _make_executable_tool(tmp_path, "solver", py_body)
            expected_exe_name = Path(PYTHON).name

        res = run_pubrun(
            "exec",
            "--dir", str(runs_dir),
            "-i", str(in_file),
            "-o", str(out_file),
            "--file-level", "hash",
            "--group", "exp-grp-1",
            "--label", "solver-smoke",
            "--console", "standard",
            "--no-version-probe",
            "--quiet",
            "--",
            *cmd,
            cwd=tmp_path,
        )
        assert res.returncode == 0, res.stderr
        assert "solver stdout line" in res.stdout
        assert "solver stderr line" in res.stderr

        run_dirs = _find_run_dirs(runs_dir)
        assert len(run_dirs) == 1
        run_dir = run_dirs[0]

        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        jsonschema.validate(instance=manifest, schema=schema)

        assert manifest["invocation"]["entrypoint_type"] == "exec"
        assert manifest["run"]["group_id"] == "exp-grp-1"
        assert manifest["run"]["run_label"] == "solver-smoke"
        assert manifest["invocation"]["executable"]["basename"] == expected_exe_name
        assert manifest["invocation"]["executable"]["version"] is None
        assert manifest["console"]["capture_mode"] == "standard"
        assert (run_dir / "stdout.log").is_file()
        assert (run_dir / "stderr.log").is_file()
        assert len(manifest["data_files"]["inputs"]) == 1
        assert manifest["data_files"]["inputs"][0].get("sha256")
        assert len(manifest["data_files"]["outputs"]) == 1
        assert manifest["data_files"]["outputs"][0].get("sha256")

        # Verify downstream CLI commands all exit 0 and render exec metadata cleanly.
        for subcmd_args in (
            ("status", "--dir", str(runs_dir)),
            ("status", "-v", "--dir", str(runs_dir)),
            ("show", "--dir", str(runs_dir), "--deep"),
            ("res", "--dir", str(runs_dir)),
            ("inspect", "--dir", str(runs_dir)),
            ("methods", "--dir", str(runs_dir)),
            ("rerun", "--dir", str(runs_dir)),
        ):
            down = run_pubrun(*subcmd_args, cwd=tmp_path)
            assert down.returncode == 0, (
                f"`pubrun {' '.join(subcmd_args)}` failed ({down.returncode}):\n"
                f"STDOUT:\n{down.stdout}\nSTDERR:\n{down.stderr}"
            )
            combined = down.stdout + "\n" + down.stderr
            assert "<interactive or module>" not in combined
            assert "Python unknown" not in combined
            assert "None (vunknown)" not in combined

        # Specific assertions on show, status, methods, and rerun output.
        show_res = run_pubrun("show", "--dir", str(runs_dir), "--deep", cwd=tmp_path)
        assert "Executable" in show_res.stdout
        assert expected_exe_name in show_res.stdout
        assert "input.csv" in show_res.stdout
        assert "output.txt" in show_res.stdout

        status_res = run_pubrun("status", "--dir", str(runs_dir), cwd=tmp_path)
        assert expected_exe_name in status_res.stdout

        status_detail = run_pubrun("status", "1", "--dir", str(runs_dir), cwd=tmp_path)
        assert status_detail.returncode == 0
        assert "Executable" in status_detail.stdout
        assert expected_exe_name in status_detail.stdout

        methods_res = run_pubrun("methods", "--dir", str(runs_dir), cwd=tmp_path)
        assert expected_exe_name in methods_res.stdout

        rerun_res = run_pubrun("rerun", "--dir", str(runs_dir), cwd=tmp_path)
        rerun_line = rerun_res.stdout.strip()
        assert expected_exe_name in rerun_line
        if sys.platform != "win32":
            assert "&& python " not in rerun_line
            assert not rerun_line.startswith("python ")

    def test_exec_file_level_sample_hash(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        in_file = tmp_path / "sample_input.bin"
        in_file.write_bytes(b"pubrun sample_hash payload\n" * 64)

        res = run_pubrun(
            "exec",
            "--dir", str(runs_dir),
            "-i", str(in_file),
            "--file-level", "sample_hash",
            "--no-version-probe",
            "--quiet",
            "--",
            PYTHON, "-c", "pass",
            cwd=tmp_path,
        )
        assert res.returncode == 0, res.stderr

        run_dirs = _find_run_dirs(runs_dir)
        assert len(run_dirs) == 1
        manifest = json.loads((run_dirs[0] / "manifest.json").read_text(encoding="utf-8"))
        inputs = manifest["data_files"]["inputs"]
        assert len(inputs) == 1
        assert inputs[0]["hash_status"] == "sampled"
        assert inputs[0]["hash_algorithm"] == "sampled_3x1mib_v1"


class TestExecChildFlagPreservation:
    """Verify child flags after ``--`` (and after ``exec``) are preserved verbatim."""

    def test_child_flags_forwarded_verbatim(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        echo_script = tmp_path / "echo_args.py"
        echo_script.write_text(
            "import json, sys\nprint(json.dumps(sys.argv[1:]))\n",
            encoding="utf-8",
        )
        child_flags = [
            "--no-color",
            "--color",
            "always",
            "--input",
            "child_in.csv",
            "--output",
            "child_out.csv",
            "--dir",
            "child_dir",
            "--help",
        ]
        res = run_pubrun(
            "--no-color",
            "exec",
            "--dir", str(runs_dir),
            "--no-version-probe",
            "--",
            PYTHON,
            str(echo_script),
            *child_flags,
            cwd=tmp_path,
        )
        assert res.returncode == 0, res.stderr
        received = json.loads(res.stdout.strip())
        assert received == child_flags

    def test_preprocess_argv_does_not_rewrite_exec_double_dash_help(self) -> None:
        from pubrun.__main__ import _preprocess_argv, _preprocess_argv_with_color

        subcommands = {"run", "exec", "status"}
        raw = ["pubrun", "exec", "--", "help", "--no-color"]
        rewritten, no_color = _preprocess_argv(raw, subcommands)
        assert rewritten == raw
        assert no_color is False

        raw2 = ["pubrun", "--no-color", "exec", "--", "cargo", "test", "--color", "always"]
        rewritten2, color_mode2 = _preprocess_argv_with_color(raw2, subcommands)
        assert rewritten2 == ["pubrun", "exec", "--", "cargo", "test", "--color", "always"]
        assert color_mode2 == "never"


class TestExecParentRunIdGuard:
    """Verify ``PUBRUN_PARENT_RUN_ID`` double-tracking guard and ``--nested`` via CLI."""

    def test_python_child_importing_pubrun_creates_single_run(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        child_py = tmp_path / "child_tracked.py"
        child_py.write_text(
            "import os\n"
            "import pubrun\n"
            "print('PARENT=' + os.environ.get('PUBRUN_PARENT_RUN_ID', ''))\n",
            encoding="utf-8",
        )
        res = run_pubrun(
            "exec",
            "--dir", str(runs_dir),
            "--no-version-probe",
            "--",
            PYTHON,
            str(child_py),
            cwd=tmp_path,
        )
        assert res.returncode == 0, res.stderr
        run_dirs = _find_run_dirs(runs_dir)
        assert len(run_dirs) == 1
        manifest = json.loads((run_dirs[0] / "manifest.json").read_text(encoding="utf-8"))
        assert f"PARENT={manifest['run']['run_id']}" in res.stdout

    def test_nested_pubrun_exec_default_warns_and_creates_one_run(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        res = run_pubrun(
            "exec",
            "--dir", str(runs_dir),
            "--no-version-probe",
            "--",
            PYTHON, "-m", "pubrun", "exec",
            "--dir", str(runs_dir),
            "--no-version-probe",
            "--",
            PYTHON, "-c", "print('inner-ok')",
            cwd=tmp_path,
        )
        assert res.returncode == 0, res.stderr
        assert "inner-ok" in res.stdout
        assert "PUBRUN_PARENT_RUN_ID" in res.stderr
        run_dirs = _find_run_dirs(runs_dir)
        assert len(run_dirs) == 1

    def test_nested_pubrun_exec_with_flag_creates_linked_child_run(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        res = run_pubrun(
            "exec",
            "--dir", str(runs_dir),
            "--no-version-probe",
            "--label", "outer-run",
            "--",
            PYTHON, "-m", "pubrun", "exec",
            "--dir", str(runs_dir),
            "--nested",
            "--no-version-probe",
            "--label", "inner-run",
            "--",
            PYTHON, "-c", "print('nested-linked')",
            cwd=tmp_path,
        )
        assert res.returncode == 0, res.stderr
        assert "nested-linked" in res.stdout
        run_dirs = _find_run_dirs(runs_dir)
        assert len(run_dirs) == 2

        manifests = [
            json.loads((rd / "manifest.json").read_text(encoding="utf-8"))
            for rd in run_dirs
        ]
        by_label = {m["run"].get("run_label"): m for m in manifests}
        assert "outer-run" in by_label
        assert "inner-run" in by_label
        outer_id = by_label["outer-run"]["run"]["run_id"]
        assert by_label["inner-run"]["run"].get("parent_run_id") == outer_id


class TestExecExitCodesAndSignals:
    """Verify exit codes 0, 2, 42, 126, 127, and POSIX SIGTERM 143."""

    def test_child_nonzero_exit_code_propagated(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        res = run_pubrun(
            "exec",
            "--dir", str(runs_dir),
            "--no-version-probe",
            "--",
            PYTHON, "-c", "import sys; sys.exit(42)",
            cwd=tmp_path,
        )
        assert res.returncode == 42
        run_dirs = _find_run_dirs(runs_dir)
        assert len(run_dirs) == 1
        manifest = json.loads((run_dirs[0] / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["status"]["exit_code"] == 42
        assert manifest["status"]["outcome"] == "failed"

    def test_missing_executable_exits_127_with_zero_runs(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        res = run_pubrun(
            "exec",
            "--dir", str(runs_dir),
            "--",
            "definitely_missing_pubrun_exec_binary_xyz_98765",
            cwd=tmp_path,
        )
        assert res.returncode == 127
        assert _find_run_dirs(runs_dir) == []

    def test_directory_as_executable_exits_126_with_zero_runs(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        some_dir = tmp_path / "a_directory"
        some_dir.mkdir()
        res = run_pubrun(
            "exec",
            "--dir", str(runs_dir),
            "--",
            str(some_dir),
            cwd=tmp_path,
        )
        assert res.returncode == 126
        assert _find_run_dirs(runs_dir) == []

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX execute permission bit test")
    def test_non_executable_file_exits_126_with_zero_runs(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        non_exec = tmp_path / "plain_file.sh"
        non_exec.write_text("#!/bin/sh\necho nope\n", encoding="utf-8")
        non_exec.chmod(0o644)
        res = run_pubrun(
            "exec",
            "--dir", str(runs_dir),
            "--",
            str(non_exec),
            cwd=tmp_path,
        )
        assert res.returncode == 126
        assert _find_run_dirs(runs_dir) == []

    @pytest.mark.parametrize(
        "bad_args",
        [
            ["exec"],
            ["exec", "--"],
            ["exec", "--sample-interval", "0", "--", PYTHON, "-c", "pass"],
            ["exec", "--sample-interval", "-1", "--", PYTHON, "-c", "pass"],
            ["exec", "--sample-interval", "nan", "--", PYTHON, "-c", "pass"],
            ["exec", "--sample-interval", "inf", "--", PYTHON, "-c", "pass"],
            ["exec", "--input", "", "--", PYTHON, "-c", "pass"],
            ["exec", "--input", "   ", "--", PYTHON, "-c", "pass"],
            ["exec", "--output", "", "--", PYTHON, "-c", "pass"],
            ["exec", "--output", "   ", "--", PYTHON, "-c", "pass"],
        ],
        ids=[
            "missing-cmd",
            "double-dash-only",
            "interval-zero",
            "interval-neg",
            "interval-nan",
            "interval-inf",
            "empty-input",
            "blank-input",
            "empty-output",
            "blank-output",
        ],
    )
    def test_invalid_arguments_exit_2_with_zero_runs(
        self, tmp_path: Path, bad_args: List[str]
    ) -> None:
        runs_dir = tmp_path / "runs"
        args = [bad_args[0], "--dir", str(runs_dir), *bad_args[1:]]
        res = run_pubrun(*args, cwd=tmp_path)
        assert res.returncode == 2, f"expected 2, got {res.returncode}: {res.stderr}"
        assert _find_run_dirs(runs_dir) == []

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX SIGTERM forwarding test")
    def test_posix_sigterm_forwarded_and_recorded(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        ready_file = tmp_path / "child_ready.txt"
        sleeper = tmp_path / "wait_sigterm.py"
        sleeper.write_text(
            "import pathlib, time\n"
            f"pathlib.Path({str(ready_file)!r}).write_text('ready', encoding='utf-8')\n"
            "for _ in range(300):\n"
            "    time.sleep(0.05)\n",
            encoding="utf-8",
        )
        proc = subprocess.Popen(
            [
                PYTHON, "-m", "pubrun", "exec",
                "--dir", str(runs_dir),
                "--no-version-probe",
                "--",
                PYTHON, str(sleeper),
            ],
            cwd=str(tmp_path),
            env=_clean_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        try:
            deadline = time.monotonic() + 10.0
            while not ready_file.exists():
                assert proc.poll() is None, "pubrun exec exited before child became ready"
                assert time.monotonic() < deadline, "timed out waiting for child ready file"
                time.sleep(0.02)

            proc.send_signal(signal.SIGTERM)
            _stdout, stderr = proc.communicate(timeout=15)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)

        assert proc.returncode == 143, stderr
        run_dirs = _find_run_dirs(runs_dir)
        assert len(run_dirs) == 1
        manifest = json.loads((run_dirs[0] / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["status"]["exit_code"] == 143
        assert manifest["status"]["outcome"] == "interrupted"
        sigs = manifest["signals"]["signals_received"]
        assert any(s.get("signal_name") == "SIGTERM" for s in sigs)


class TestExecLockOnlyRerun:
    """Verify lock-only crashed ``exec`` runs reconstruct non-Python ``pubrun rerun`` commands."""

    def test_lock_only_exec_rerun_with_sys_argv(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        run_dir = runs_dir / "pubrun-solver-20261128T000000Z-1234-aaaa1111"
        run_dir.mkdir(parents=True)
        lock_payload = {
            "pid": _dead_pid(),
            "started_at_utc": time.time() - 60.0,
            "script": "solver",
            "run_id": "aaaa1111",
            "hostname": "localhost",
            "cwd": str(tmp_path),
            "argv": ["--threads", "4"],
            "sys_argv": ["./target/release/solver", "--threads", "4"],
            "exec_wrapper": True,
        }
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock_payload), encoding="utf-8")

        res = run_pubrun("rerun", str(run_dir), cwd=tmp_path)
        assert res.returncode == 0, res.stderr
        cmd_out = res.stdout.strip()
        assert "./target/release/solver" in cmd_out
        assert "--threads" in cmd_out
        assert "python " not in cmd_out

    def test_lock_only_exec_rerun_without_sys_argv_no_py_suffix(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        run_dir = runs_dir / "pubrun-duckdb-20261128T000000Z-1235-bbbb2222"
        run_dir.mkdir(parents=True)
        lock_payload = {
            "pid": _dead_pid(),
            "started_at_utc": time.time() - 60.0,
            "script": "duckdb",
            "run_id": "bbbb2222",
            "hostname": "localhost",
            "cwd": str(tmp_path),
            "argv": ["-c", "SELECT 1"],
            "exec_wrapper": True,
        }
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock_payload), encoding="utf-8")

        res = run_pubrun("rerun", str(run_dir), cwd=tmp_path)
        assert res.returncode == 0, res.stderr
        cmd_out = res.stdout.strip()
        assert "duckdb" in cmd_out
        assert "duckdb.py" not in cmd_out
        assert "python " not in cmd_out

    def test_lock_only_exec_rerun_without_script_falls_back_to_placeholder(
        self, tmp_path: Path
    ) -> None:
        runs_dir = tmp_path / "runs"
        run_dir = runs_dir / "pubrun-unknown-20261128T000000Z-1236-cccc3333"
        run_dir.mkdir(parents=True)
        lock_payload = {
            "pid": _dead_pid(),
            "started_at_utc": time.time() - 60.0,
            "run_id": "cccc3333",
            "hostname": "localhost",
            "cwd": str(tmp_path),
            "argv": ["--flag"],
            "exec_wrapper": True,
        }
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock_payload), encoding="utf-8")

        res = run_pubrun("rerun", str(run_dir), cwd=tmp_path)
        assert res.returncode == 0, res.stderr
        cmd_out = res.stdout.strip()
        assert "<command>" in cmd_out
        assert ".py" not in cmd_out
        assert "python " not in cmd_out

    def test_lock_only_python_rerun_preserved(self, tmp_path: Path) -> None:
        runs_dir = tmp_path / "runs"
        run_dir = runs_dir / "pubrun-train-20261128T000000Z-1237-dddd4444"
        run_dir.mkdir(parents=True)
        lock_payload = {
            "pid": _dead_pid(),
            "started_at_utc": time.time() - 60.0,
            "script": "train",
            "run_id": "dddd4444",
            "hostname": "localhost",
            "cwd": str(tmp_path),
            "argv": ["--epochs", "5"],
        }
        (run_dir / ".pubrun.lock").write_text(json.dumps(lock_payload), encoding="utf-8")

        res = run_pubrun("rerun", str(run_dir), cwd=tmp_path)
        assert res.returncode == 0, res.stderr
        cmd_out = res.stdout.strip()
        assert "python train.py --epochs 5" in cmd_out
