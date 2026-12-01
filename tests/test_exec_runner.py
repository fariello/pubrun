"""Behavioral integration tests for pubrun.exec_wrapper.runner and signals."""
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import threading
import time
from typing import Any, Dict, List

import pytest

from pubrun.config import load_default_config
from pubrun.exec_wrapper import runner as exec_runner
from pubrun.exec_wrapper import signals as exec_signals
from pubrun.exec_wrapper.runner import run_exec
from pubrun.exec_wrapper.signals import ExecSignalForwarder
from pubrun.status import RunInfo, STATUS_RUNNING, clean_runs

_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "manifest.schema.json"
_SRC_DIR = str(Path(__file__).resolve().parents[1] / "src")


def _load_schema() -> dict:
    return json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))


def _single_run_dir(base_dir: Path) -> Path:
    runs = sorted(p for p in base_dir.iterdir() if p.is_dir() and p.name.startswith("pubrun-"))
    assert len(runs) == 1, f"expected 1 run dir in {base_dir}, found {[r.name for r in runs]}"
    return runs[0]


def _make_script(path: Path, body: str) -> Path:
    path.write_text(body, encoding="utf-8")
    if os.name != "nt":
        path.chmod(0o755)
    return path


@pytest.fixture(autouse=True)
def _clear_parent_run_env(monkeypatch):
    """Isolate every test from ambient PUBRUN_PARENT_RUN_ID and PUBRUN_ALLOW_NESTED."""
    monkeypatch.delenv("PUBRUN_PARENT_RUN_ID", raising=False)
    monkeypatch.delenv("PUBRUN_ALLOW_NESTED", raising=False)


class TestDefaultConfigExecSection:
    """Verify [capture.exec] defaults shipped in src/pubrun/resources/default.toml."""

    def test_capture_exec_defaults(self):
        cfg = load_default_config()
        exec_cfg = cfg["capture"]["exec"]
        assert exec_cfg["max_executable_hash_bytes"] == 67_108_864
        assert exec_cfg["probe_version"] is True


class TestRunExecEndToEnd:
    """End-to-end manifest, lock-file, tree resource, and file provenance checks."""

    @pytest.mark.skipif(os.name == "nt", reason="POSIX /bin/sh command execution test")
    def test_real_non_python_command_produces_schema_valid_manifest(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        runs_dir = tmp_path / "runs"
        rc = run_exec(
            ["/bin/sh", "-c", "printf 'hello exec\\n'"],
            output_dir=str(runs_dir),
            group="wave2-study",
            label="baseline-sh",
            sample_interval=0.05,
        )
        assert rc == 0

        run_dir = _single_run_dir(runs_dir)
        assert not (run_dir / ".pubrun.lock").exists()
        assert (run_dir / "config.resolved.json").exists()
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        jsonschema.validate(manifest, _load_schema())

        assert manifest["invocation"]["entrypoint_type"] == "exec"
        assert manifest["invocation"]["executable"]["sha256"]
        assert manifest["process"]["pid"] != os.getpid()
        assert manifest["process"]["ppid"] == os.getpid()
        assert manifest["python"]["capture_state"]["status"] == "suppressed"
        assert manifest["packages"]["capture_state"]["status"] == "suppressed"
        assert manifest["status"]["outcome"] == "completed"
        assert manifest["status"]["exit_code"] == 0
        assert manifest["run"]["group_id"] == "wave2-study"
        assert manifest["run"]["run_label"] == "baseline-sh"
        assert manifest["console"]["capture_mode"] == "off"
        assert not (run_dir / "stdout.log").exists()
        assert not (run_dir / "stderr.log").exists()

    @pytest.mark.skipif(os.name == "nt", reason="POSIX shell script live lock test")
    def test_live_lock_file_and_run_info_while_child_running(self, tmp_path):
        runs_dir = tmp_path / "runs"
        ready_file = tmp_path / "child_ready.txt"
        stop_file = tmp_path / "child_stop.flag"
        script = _make_script(
            tmp_path / "live_probe_worker",
            (
                "#!/bin/sh\n"
                f"echo $$ > '{ready_file}'\n"
                f"while [ ! -f '{stop_file}' ]; do sleep 0.02; done\n"
                "exit 0\n"
            ),
        )

        observed: Dict[str, Any] = {}

        def _inspector() -> None:
            deadline = time.monotonic() + 10.0
            try:
                while time.monotonic() < deadline:
                    if ready_file.exists() and runs_dir.exists():
                        dirs = [
                            p
                            for p in runs_dir.iterdir()
                            if p.is_dir() and p.name.startswith("pubrun-")
                        ]
                        if dirs:
                            lock_path = dirs[0] / ".pubrun.lock"
                            if lock_path.exists():
                                lock_data = json.loads(lock_path.read_text(encoding="utf-8"))
                                ready_pid_text = ready_file.read_text(encoding="utf-8").strip()
                                if ready_pid_text:
                                    observed["child_pid"] = int(ready_pid_text)
                                    observed["lock_data"] = lock_data
                                    observed["run_info_status"] = RunInfo(dirs[0]).status
                                    break
                    time.sleep(0.02)
            finally:
                stop_file.write_text("stop", encoding="utf-8")

        inspector_thread = threading.Thread(target=_inspector, daemon=True)
        inspector_thread.start()
        try:
            rc = run_exec(
                [str(script), "--api-key=topsecret_lock_value", "--epochs", "5"],
                output_dir=str(runs_dir),
                sample_interval=0.1,
            )
        finally:
            stop_file.write_text("stop", encoding="utf-8")
            inspector_thread.join(timeout=5.0)

        assert rc == 0
        assert "lock_data" in observed, "failed to observe live .pubrun.lock while child was running"
        lock = observed["lock_data"]
        assert lock["pid"] == observed["child_pid"]
        assert lock["wrapper_pid"] == os.getpid()
        assert isinstance(lock["started_at_utc"], (int, float))
        assert lock["script"] == "live_probe_worker"
        assert lock["run_id"]
        assert lock["hostname"]
        assert lock["exec_wrapper"] is True
        assert "topsecret_lock_value" not in json.dumps(lock["argv"])
        assert "topsecret_lock_value" not in json.dumps(lock["sys_argv"])
        assert observed["run_info_status"] == STATUS_RUNNING

    @pytest.mark.skipif(os.name == "nt", reason="POSIX tree RSS and wait4 rusage test")
    def test_tree_rss_monitoring_and_fast_command_wait4_rusage_floor(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        # 1. Parent + descendant worker memory monitored under scope="tree".
        runs_tree = tmp_path / "runs_tree"
        parent_code = (
            "import subprocess, sys, time\n"
            "worker_code = (\n"
            "    'import time; buf = bytearray(16 * 1024 * 1024); '\n"
            "    'buf[::4096] = bytes(len(buf[::4096])); time.sleep(0.35)'\n"
            ")\n"
            "p = subprocess.Popen([sys.executable, '-c', worker_code])\n"
            "p.wait()\n"
        )
        rc = run_exec(
            [sys.executable, "-c", parent_code],
            output_dir=str(runs_tree),
            resource_scope="tree",
            sample_interval=0.05,
        )
        assert rc == 0
        m_tree = json.loads((_single_run_dir(runs_tree) / "manifest.json").read_text(encoding="utf-8"))
        jsonschema.validate(m_tree, _load_schema())
        res = m_tree["resources"]
        assert res["scope"] == "tree"
        assert res["peak_rss_bytes"] is not None and res["peak_rss_bytes"] > 0
        assert res["peak_tree_rss_bytes"] is not None
        assert res["peak_tree_rss_bytes"] >= res["peak_rss_bytes"]

        # 2. Fast short-lived command with slow polling interval relies on wait4 rusage floor.
        runs_fast = tmp_path / "runs_fast"
        rc_fast = run_exec(
            [sys.executable, "-c", "s = sum(i * i for i in range(50000)); assert s > 0"],
            output_dir=str(runs_fast),
            resource_scope="tree",
            sample_interval=60.0,
        )
        assert rc_fast == 0
        m_fast = json.loads((_single_run_dir(runs_fast) / "manifest.json").read_text(encoding="utf-8"))
        jsonschema.validate(m_fast, _load_schema())
        assert m_fast["resources"]["peak_rss_bytes"] is not None
        assert m_fast["resources"]["peak_rss_bytes"] > 0
        assert m_fast["resources"]["peak_tree_rss_bytes"] >= m_fast["resources"]["peak_rss_bytes"]
        assert m_fast["timing"]["cpu_time_seconds"] is not None
        assert m_fast["timing"]["cpu_time_seconds"] >= 0.0

    def test_input_and_deferred_output_file_provenance_registration(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        runs_dir = tmp_path / "runs"
        in_file = tmp_path / "input.csv"
        in_bytes = b"col_a,col_b\n1,2\n3,4\n"
        in_file.write_bytes(in_bytes)

        created_out = tmp_path / "created_result.txt"
        overwritten_out = tmp_path / "overwritten_result.txt"
        overwritten_out.write_bytes(b"old stale bytes")
        missing_out = tmp_path / "never_created.bin"

        child_code = (
            "from pathlib import Path; import sys\n"
            "in_p, out_new, out_over = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])\n"
            "data = in_p.read_bytes()\n"
            "out_new.write_bytes(data + b'NEW_OUTPUT\\n')\n"
            "out_over.write_bytes(b'FRESH_OVERWRITTEN_CONTENT')\n"
        )
        rc = run_exec(
            [sys.executable, "-c", child_code, str(in_file), str(created_out), str(overwritten_out)],
            inputs=[str(in_file)],
            outputs=[str(created_out), str(overwritten_out), str(missing_out)],
            output_dir=str(runs_dir),
            file_level="hash",
            sample_interval=1.0,
        )
        assert rc == 0

        manifest = json.loads((_single_run_dir(runs_dir) / "manifest.json").read_text(encoding="utf-8"))
        jsonschema.validate(manifest, _load_schema())

        inputs = manifest["data_files"]["inputs"]
        assert len(inputs) == 1
        assert inputs[0]["sha256"] == hashlib.sha256(in_bytes).hexdigest()
        assert inputs[0]["registration_source"] == "register_input"

        outputs_by_name = {Path(rec["path"]).name: rec for rec in manifest["data_files"]["outputs"]}
        assert outputs_by_name["created_result.txt"]["sha256"] == hashlib.sha256(
            in_bytes + b"NEW_OUTPUT\n"
        ).hexdigest()
        assert outputs_by_name["overwritten_result.txt"]["sha256"] == hashlib.sha256(
            b"FRESH_OVERWRITTEN_CONTENT"
        ).hexdigest()
        assert outputs_by_name["never_created.bin"]["entry_type"] == "missing"
        assert outputs_by_name["never_created.bin"]["sha256"] is None


class TestParentRunDoubleTrackingGuard:
    """Verify PUBRUN_PARENT_RUN_ID suppresses duplicate tracking unless nested=True."""

    def test_wrapping_python_script_with_import_pubrun_creates_single_run(self, tmp_path):
        runs_dir = tmp_path / "runs"
        env_dump = tmp_path / "observed_parent.txt"
        child_script = tmp_path / "child_uses_pubrun.py"
        child_script.write_text(
            (
                "import os, pathlib, sys\n"
                f"sys.path.insert(0, {_SRC_DIR!r})\n"
                "import pubrun\n"
                f"pathlib.Path({str(env_dump)!r}).write_text("
                "os.environ.get('PUBRUN_PARENT_RUN_ID', ''), encoding='utf-8')\n"
            ),
            encoding="utf-8",
        )
        # Point PUBRUN_OUTPUT_DIR to runs_dir so an accidental auto-start would land here.
        prev_out = os.environ.get("PUBRUN_OUTPUT_DIR")
        os.environ["PUBRUN_OUTPUT_DIR"] = str(runs_dir)
        try:
            rc = run_exec(
                [sys.executable, str(child_script)],
                output_dir=str(runs_dir),
                sample_interval=1.0,
            )
        finally:
            if prev_out is None:
                os.environ.pop("PUBRUN_OUTPUT_DIR", None)
            else:
                os.environ["PUBRUN_OUTPUT_DIR"] = prev_out

        assert rc == 0
        run_dir = _single_run_dir(runs_dir)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert env_dump.read_text(encoding="utf-8") == manifest["run"]["run_id"]
        assert "PUBRUN_PARENT_RUN_ID" not in os.environ

    def test_run_exec_passthrough_when_parent_set_and_nested_override(
        self, tmp_path, monkeypatch, capsys
    ):
        jsonschema = pytest.importorskip("jsonschema")
        runs_dir = tmp_path / "runs"
        monkeypatch.setenv("PUBRUN_PARENT_RUN_ID", "outer999")

        # Default (nested=False): warns to stderr, executes child, creates zero run dirs.
        rc_pass = run_exec(
            [sys.executable, "-c", "import sys; sys.exit(7)"],
            output_dir=str(runs_dir),
        )
        assert rc_pass == 7
        captured = capsys.readouterr()
        assert "outer999" in captured.err
        assert "--nested" in captured.err
        assert not runs_dir.exists() or not list(runs_dir.iterdir())

        # nested=True: creates linked child run recording parent_run_id.
        rc_nested = run_exec(
            [sys.executable, "-c", "print('nested ok')"],
            output_dir=str(runs_dir),
            nested=True,
            sample_interval=1.0,
        )
        assert rc_nested == 0
        run_dir = _single_run_dir(runs_dir)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        jsonschema.validate(manifest, _load_schema())
        assert manifest["run"]["parent_run_id"] == "outer999"


class TestExecWrapperLivenessAcrossExecHop:
    """Regression tests for BUG-18: exec wrapper remains alive after child execve()."""

    @pytest.mark.skipif(os.name == "nt", reason="POSIX exec/nice subprocess liveness test")
    @pytest.mark.parametrize("case", ["shell_exec", "nice_exec"])
    def test_live_exec_run_survives_child_exec_hop(self, tmp_path, case):
        runs_dir = tmp_path / "runs"
        ready_file = tmp_path / "ready.pid"
        if case == "shell_exec":
            script = _make_script(
                tmp_path / "run_model.sh",
                (
                    "#!/bin/sh\n"
                    f"echo $$ > '{ready_file}'\n"
                    "exec sleep 5\n"
                ),
            )
            cmd = [str(script)]
        else:
            cmd = ["nice", "-n", "1", "sleep", "5"]

        env = {k: v for k, v in os.environ.items() if not k.startswith("PUBRUN_")}
        env["PUBRUN_AUTO_START"] = "false"
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{_SRC_DIR}{os.pathsep}{existing_pp}" if existing_pp else _SRC_DIR

        proc = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "pubrun",
                "exec",
                "--dir",
                str(runs_dir),
                "--console",
                "basic",
                "--sample-interval",
                "0.2",
                "--",
                *cmd,
            ],
            cwd=str(tmp_path),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        run_dir = None
        try:
            deadline = time.monotonic() + 10.0
            while time.monotonic() < deadline:
                if proc.poll() is not None:
                    out, err = proc.communicate(timeout=5)
                    pytest.fail(
                        f"pubrun exec exited early (rc={proc.returncode}): stdout={out!r} stderr={err!r}"
                    )
                if runs_dir.exists():
                    dirs = [
                        p
                        for p in runs_dir.iterdir()
                        if p.is_dir() and p.name.startswith("pubrun-")
                    ]
                    if dirs and (dirs[0] / ".pubrun.lock").exists():
                        if case != "shell_exec" or (
                            ready_file.exists() and ready_file.read_text(encoding="utf-8").strip()
                        ):
                            run_dir = dirs[0]
                            break
                time.sleep(0.05)

            assert run_dir is not None, "timed out waiting for .pubrun.lock"
            # Allow the wrapped child to finish its exec hop into sleep.
            time.sleep(0.35)

            assert RunInfo(run_dir).status == STATUS_RUNNING
            assert clean_runs(output_dir=str(runs_dir), status_filter="crashed", yes=True) == 0
            assert (run_dir / ".pubrun.lock").exists()

            rc = proc.wait(timeout=15)
            assert rc == 0
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)
            if proc.stdout is not None:
                proc.stdout.close()
            if proc.stderr is not None:
                proc.stderr.close()

        assert (run_dir / "stdout.log").exists()
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["status"]["outcome"] == "completed"


class TestTtySafeSignalForwarding:
    """Verify TTY session isolation rules, signal forwarding, and handler restoration."""

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX start_new_session semantics")
    def test_start_new_session_branches_on_is_interactive_tty(self, monkeypatch):
        captured_kwargs: List[Dict[str, Any]] = []

        class _DummyProc:
            pid = 12345
            returncode = 0

            def poll(self):
                return 0

            def wait(self):
                return 0

        def _fake_popen(cmd, **kwargs):
            captured_kwargs.append(dict(kwargs))
            return _DummyProc()

        monkeypatch.setattr(subprocess, "Popen", _fake_popen)

        # Interactive TTY -> start_new_session=False
        monkeypatch.setattr(exec_signals, "is_interactive_tty", lambda: True)
        fwd_tty = ExecSignalForwarder()
        fwd_tty.spawn(["echo", "hi"])
        assert captured_kwargs[-1]["start_new_session"] is False

        # Non-TTY (pipe / batch / HPC) -> start_new_session=True
        monkeypatch.setattr(exec_signals, "is_interactive_tty", lambda: False)
        fwd_batch = ExecSignalForwarder()
        fwd_batch.spawn(["echo", "hi"])
        assert captured_kwargs[-1]["start_new_session"] is True

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX TTY signal forwarding semantics")
    def test_interactive_tty_sigint_and_sigterm_never_call_killpg(self, monkeypatch):
        killed: List[Any] = []

        class _AliveProc:
            pid = 42424
            returncode = None

        def _record_kill(pid, sig):
            killed.append((pid, int(sig)))

        def _forbid_killpg(*args, **kwargs):
            raise AssertionError("os.killpg must never be called in interactive TTY mode")

        monkeypatch.setattr(os, "kill", _record_kill)
        monkeypatch.setattr(os, "killpg", _forbid_killpg)
        fwd = ExecSignalForwarder(interactive_tty=True)
        fwd.attach_process(_AliveProc())

        # First SIGINT records only (native foreground Ctrl+C reaches child).
        fwd._on_signal(int(signal.SIGINT), None)
        assert killed == []

        # Second SIGINT while child is still alive forwards directly to child via os.kill.
        fwd._on_signal(int(signal.SIGINT), None)
        assert killed == [(42424, int(signal.SIGINT))]

        # SIGTERM forwards directly via os.kill without os.killpg.
        fwd._on_signal(int(signal.SIGTERM), None)
        assert killed == [(42424, int(signal.SIGINT)), (42424, int(signal.SIGTERM))]

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX non-reaping os.kill forwarding")
    def test_forward_signal_to_child_never_polls_or_calls_send_signal(self, monkeypatch):
        kill_calls: List[Any] = []
        killpg_calls: List[Any] = []

        class _StrictFakeProc:
            pid = 4242
            returncode: Any = None

            def poll(self):
                raise AssertionError("poll() must never be called during signal forwarding")

            def send_signal(self, sig):
                raise AssertionError("send_signal() must never be called on POSIX")

        def _record_kill(pid, sig):
            kill_calls.append((pid, int(sig)))

        def _failing_killpg(pgid, sig):
            killpg_calls.append((pgid, int(sig)))
            raise ProcessLookupError("no such process group")

        monkeypatch.setattr(os, "kill", _record_kill)
        monkeypatch.setattr(os, "killpg", _failing_killpg)

        proc = _StrictFakeProc()

        # TTY mode: SIGTERM calls os.kill(4242, SIGTERM) and never os.killpg.
        fwd_tty = ExecSignalForwarder(interactive_tty=True)
        fwd_tty._forward_signal_to_child(proc, int(signal.SIGTERM))
        assert kill_calls == [(4242, int(signal.SIGTERM))]
        assert killpg_calls == []

        # New-session mode with os.killpg raising ProcessLookupError falls back to os.kill.
        kill_calls.clear()
        killpg_calls.clear()
        fwd_batch = ExecSignalForwarder(interactive_tty=False)
        fwd_batch._forward_signal_to_child(proc, int(signal.SIGTERM))
        assert killpg_calls == [(4242, int(signal.SIGTERM))]
        assert kill_calls == [(4242, int(signal.SIGTERM))]

        # Already-exited child (returncode=0): neither os.kill nor os.killpg is called.
        kill_calls.clear()
        killpg_calls.clear()
        proc.returncode = 0
        fwd_tty._forward_signal_to_child(proc, int(signal.SIGTERM))
        fwd_batch._forward_signal_to_child(proc, int(signal.SIGTERM))
        assert kill_calls == []
        assert killpg_calls == []

    @pytest.mark.skipif(
        sys.platform == "win32" or not hasattr(os, "waitid") or not hasattr(os, "WNOWAIT"),
        reason="POSIX waitid(WNOWAIT) and wait4 rusage test",
    )
    def test_forward_signal_after_child_exit_preserves_wait4_rusage(self):
        fwd = ExecSignalForwarder(interactive_tty=True)
        proc = fwd.spawn([sys.executable, "-c", "x = bytearray(30 * 1024 * 1024)"])
        try:
            os.waitid(os.P_PID, proc.pid, os.WEXITED | os.WNOWAIT)
            fwd._forward_signal_to_child(proc, int(signal.SIGTERM))
            res = fwd.wait_child(proc)
        finally:
            if proc.returncode is None:
                proc.wait()

        assert res.exit_code == 0
        assert res.max_rss_bytes is not None
        assert res.cpu_time_seconds is not None

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX interactive TTY buffered SIGINT test")
    def test_buffered_tty_sigint_forwarded_once_on_attach(self, monkeypatch):
        killed: List[Any] = []

        class _FakeProc:
            pid = 4243
            returncode = None

        monkeypatch.setattr(os, "kill", lambda pid, sig: killed.append((pid, int(sig))))

        # Buffered SIGINT arriving before attach_process is forwarded once on attach.
        fwd = ExecSignalForwarder(interactive_tty=True)
        fwd._on_signal(int(signal.SIGINT), None)
        assert killed == []
        fwd.attach_process(_FakeProc())
        assert killed == [(4243, int(signal.SIGINT))]

        # A subsequent live SIGINT is also forwarded (_sigint_count is now 2).
        fwd._on_signal(int(signal.SIGINT), None)
        assert killed == [(4243, int(signal.SIGINT)), (4243, int(signal.SIGINT))]

        # Separate case: first live SIGINT after attach_process is still not forwarded.
        killed.clear()
        fwd_live = ExecSignalForwarder(interactive_tty=True)
        fwd_live.attach_process(_FakeProc())
        fwd_live._on_signal(int(signal.SIGINT), None)
        assert killed == []

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX signal forwarding integration test")
    def test_non_tty_sigusr1_and_sigterm_forward_to_process_group_and_restore_handlers(
        self, tmp_path, monkeypatch
    ):
        jsonschema = pytest.importorskip("jsonschema")
        monkeypatch.setattr(exec_signals, "is_interactive_tty", lambda: False)

        runs_dir = tmp_path / "runs"
        ready_file = tmp_path / "pg_ready.flag"
        usr1_parent_file = tmp_path / "parent_got_usr1.flag"
        usr1_desc_file = tmp_path / "desc_got_usr1.flag"
        desc_pid_file = tmp_path / "desc.pid"

        # Parent spawns a descendant that catches SIGUSR1 and inherits the child's
        # process group; parent catches SIGUSR1 and lets default SIGTERM terminate it.
        desc_code = (
            "import os, pathlib, signal, sys, time\n"
            "usr1_f = pathlib.Path(sys.argv[1])\n"
            "pid_f = pathlib.Path(sys.argv[2])\n"
            "signal.signal(signal.SIGUSR1, lambda s, f: usr1_f.write_text('USR1', encoding='utf-8'))\n"
            "pid_f.write_text(str(os.getpid()), encoding='utf-8')\n"
            "deadline = time.monotonic() + 15.0\n"
            "while time.monotonic() < deadline:\n"
            "    time.sleep(0.05)\n"
        )
        parent_code = (
            "import pathlib, signal, subprocess, sys, time\n"
            "ready_f, p_usr1, d_usr1, d_pid, d_code = sys.argv[1:6]\n"
            "signal.signal(signal.SIGUSR1, lambda s, f: pathlib.Path(p_usr1).write_text('USR1', encoding='utf-8'))\n"
            "child = subprocess.Popen([sys.executable, '-c', d_code, d_usr1, d_pid])\n"
            "deadline = time.monotonic() + 10.0\n"
            "while not pathlib.Path(d_pid).exists() and time.monotonic() < deadline:\n"
            "    time.sleep(0.02)\n"
            "pathlib.Path(ready_f).write_text('READY', encoding='utf-8')\n"
            "while time.monotonic() < deadline:\n"
            "    time.sleep(0.05)\n"
        )

        prev_sigterm = signal.getsignal(signal.SIGTERM)
        prev_sigusr1 = signal.getsignal(signal.SIGUSR1)

        def _send_signals() -> None:
            deadline = time.monotonic() + 10.0
            while not ready_file.exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            # Send SIGUSR1 first and verify both parent and descendant receive it
            # without prematurely SIGKILLing the child.
            os.kill(os.getpid(), signal.SIGUSR1)
            usr_deadline = time.monotonic() + 5.0
            while (
                not (usr1_parent_file.exists() and usr1_desc_file.exists())
                and time.monotonic() < usr_deadline
            ):
                time.sleep(0.02)
            # Now send SIGTERM to terminate the child process group.
            os.kill(os.getpid(), signal.SIGTERM)

        sender = threading.Thread(target=_send_signals, daemon=True)
        sender.start()
        try:
            rc = run_exec(
                [
                    sys.executable,
                    "-c",
                    parent_code,
                    str(ready_file),
                    str(usr1_parent_file),
                    str(usr1_desc_file),
                    str(desc_pid_file),
                    desc_code,
                ],
                output_dir=str(runs_dir),
                sample_interval=0.2,
            )
        finally:
            sender.join(timeout=5.0)
            # Clean up descendant if somehow still alive.
            if desc_pid_file.exists():
                try:
                    os.kill(int(desc_pid_file.read_text(encoding="utf-8").strip()), signal.SIGKILL)
                except OSError:
                    pass

        assert rc == 128 + int(signal.SIGTERM)
        assert usr1_parent_file.exists(), "SIGUSR1 was not forwarded to wrapped child"
        assert usr1_desc_file.exists(), "SIGUSR1 was not forwarded to descendant in process group"
        assert signal.getsignal(signal.SIGTERM) == prev_sigterm
        assert signal.getsignal(signal.SIGUSR1) == prev_sigusr1

        manifest = json.loads((_single_run_dir(runs_dir) / "manifest.json").read_text(encoding="utf-8"))
        jsonschema.validate(manifest, _load_schema())
        assert manifest["status"]["outcome"] == "interrupted"
        assert manifest["status"]["exit_code"] == 128 + int(signal.SIGTERM)
        assert manifest["status"]["signal"] == int(signal.SIGTERM)
        sig_names = [rec["signal_name"] for rec in manifest["signals"]["signals_received"]]
        assert "SIGUSR1" in sig_names
        assert "SIGTERM" in sig_names


class TestConsoleTeeGhostModeAndErrorCodes:
    """Verify deadlock-free console teeing, Ghost Mode fallback, and 126/127 exit codes."""

    def test_console_standard_tees_high_volume_stdout_and_stderr_without_deadlock(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        runs_dir = tmp_path / "runs"
        # Emit > 128 KiB on BOTH stdout and stderr simultaneously to catch pipe deadlocks.
        noisy_code = (
            "import sys\n"
            "out_line = 'O' * 200 + '\\n'\n"
            "err_line = 'E' * 200 + '\\n'\n"
            "for i in range(800):\n"
            "    sys.stdout.write(f'{i:04d} ' + out_line)\n"
            "    sys.stderr.write(f'{i:04d} ' + err_line)\n"
            "sys.stdout.flush()\n"
            "sys.stderr.flush()\n"
        )
        rc = run_exec(
            [sys.executable, "-c", noisy_code],
            output_dir=str(runs_dir),
            console_mode="standard",
            sample_interval=1.0,
        )
        assert rc == 0

        run_dir = _single_run_dir(runs_dir)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        jsonschema.validate(manifest, _load_schema())

        console_sec = manifest["console"]
        assert console_sec["capture_mode"] == "standard"
        assert console_sec["stdout"]["captured"] is True
        assert console_sec["stdout"]["path"] == "stdout.log"
        assert console_sec["stdout"]["line_timestamps"] is True
        assert console_sec["stdout"]["lines_captured"] == 800
        assert console_sec["stderr"]["captured"] is True
        assert console_sec["stderr"]["path"] == "stderr.log"
        assert console_sec["stderr"]["line_timestamps"] is True
        assert console_sec["stderr"]["lines_captured"] == 800

        ts_pattern = re.compile(r"^\[\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z\] ")
        stdout_lines = (run_dir / "stdout.log").read_text(encoding="utf-8").splitlines()
        stderr_lines = (run_dir / "stderr.log").read_text(encoding="utf-8").splitlines()
        assert len(stdout_lines) == 800
        assert len(stderr_lines) == 800
        assert ts_pattern.match(stdout_lines[0])
        assert ts_pattern.match(stderr_lines[-1])

    def test_ghost_mode_fallback_on_unwritable_output_dir(self, tmp_path, capsys):
        # Pass a regular file path as output_dir so mkdir fails with OSError on all OSes.
        blocker_file = tmp_path / "not_a_directory"
        blocker_file.write_text("file blocking mkdir", encoding="utf-8")

        rc = run_exec(
            [sys.executable, "-c", "import sys; sys.exit(11)"],
            output_dir=str(blocker_file),
        )
        assert rc == 11
        captured = capsys.readouterr()
        assert "Ghost Mode" in captured.err

    def test_missing_and_non_executable_commands_return_127_and_126_with_zero_runs(
        self, tmp_path, capsys
    ):
        runs_dir = tmp_path / "runs"

        # Missing executable -> 127, no run dir
        rc_missing = run_exec(
            [str(tmp_path / "no_such_executable_xyz")],
            output_dir=str(runs_dir),
        )
        assert rc_missing == 127
        assert not runs_dir.exists()

        # Directory path -> 126, no run dir
        sub = tmp_path / "dir_not_exe"
        sub.mkdir()
        rc_dir = run_exec([str(sub)], output_dir=str(runs_dir))
        assert rc_dir == 126
        assert not runs_dir.exists()

        # Non-executable file on POSIX -> 126, no run dir
        if os.name != "nt":
            plain = tmp_path / "not_executable_file"
            plain.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
            plain.chmod(0o644)
            rc_noexec = run_exec([str(plain)], output_dir=str(runs_dir))
            assert rc_noexec == 126
            assert not runs_dir.exists()

        err_out = capsys.readouterr().err
        assert err_out

    def test_empty_command_returns_127_and_basic_console_has_no_timestamps(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        runs_dir = tmp_path / "runs"
        assert run_exec([], output_dir=str(runs_dir)) == 127
        assert not runs_dir.exists()

        rc = run_exec(
            [sys.executable, "-c", "import sys; print('plain-out'); print('plain-err', file=sys.stderr)"],
            output_dir=str(runs_dir),
            console_mode="basic",
            sample_interval=1.0,
        )
        assert rc == 0
        run_dir = _single_run_dir(runs_dir)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        jsonschema.validate(manifest, _load_schema())
        assert manifest["console"]["capture_mode"] == "basic"
        assert manifest["console"]["stdout"]["line_timestamps"] is False
        assert (run_dir / "stdout.log").read_text(encoding="utf-8").strip() == "plain-out"
        assert (run_dir / "stderr.log").read_text(encoding="utf-8").strip() == "plain-err"

    def test_allow_nested_env_and_suppressed_resources_depth(self, tmp_path, monkeypatch):
        jsonschema = pytest.importorskip("jsonschema")
        runs_dir = tmp_path / "runs"
        monkeypatch.setenv("PUBRUN_PARENT_RUN_ID", "parent42")
        monkeypatch.setenv("PUBRUN_ALLOW_NESTED", "1")
        monkeypatch.chdir(tmp_path)
        (tmp_path / ".pubrun.toml").write_text(
            '[capture.resources]\ndepth = "off"\n', encoding="utf-8"
        )

        rc = run_exec(
            [sys.executable, "-c", "print('ok')"],
            output_dir=str(runs_dir),
        )
        assert rc == 0
        manifest = json.loads((_single_run_dir(runs_dir) / "manifest.json").read_text(encoding="utf-8"))
        jsonschema.validate(manifest, _load_schema())
        assert manifest["run"]["parent_run_id"] == "parent42"
        assert manifest["resources"]["capture_state"]["status"] == "suppressed"

    def test_non_table_console_and_bogus_capture_mode_produce_schema_valid_manifests(
        self, tmp_path, monkeypatch
    ):
        jsonschema = pytest.importorskip("jsonschema")

        non_table_dir = tmp_path / "non_table"
        non_table_dir.mkdir()
        (non_table_dir / ".pubrun.toml").write_text('console = "standard"\n', encoding="utf-8")
        monkeypatch.chdir(non_table_dir)
        runs_dir_1 = non_table_dir / "runs"
        rc1 = run_exec(
            [sys.executable, "-c", "print(1)"],
            output_dir=str(runs_dir_1),
            probe_version=False,
        )
        assert rc1 == 0
        manifest1 = json.loads((_single_run_dir(runs_dir_1) / "manifest.json").read_text(encoding="utf-8"))
        jsonschema.validate(manifest1, _load_schema())
        assert manifest1["console"]["capture_mode"] == "off"

        bogus_dir = tmp_path / "bogus_mode"
        bogus_dir.mkdir()
        (bogus_dir / ".pubrun.toml").write_text(
            '[console]\ncapture_mode = "bogus"\n', encoding="utf-8"
        )
        monkeypatch.chdir(bogus_dir)
        runs_dir_2 = bogus_dir / "runs"
        rc2 = run_exec(
            [sys.executable, "-c", "print(2)"],
            output_dir=str(runs_dir_2),
            probe_version=False,
        )
        assert rc2 == 0
        manifest2 = json.loads((_single_run_dir(runs_dir_2) / "manifest.json").read_text(encoding="utf-8"))
        jsonschema.validate(manifest2, _load_schema())
        assert manifest2["capture"]["console_capture_mode"] == "off"

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX lingering grandchild pipe test")
    def test_lingering_grandchild_pipe_returns_promptly_with_partial_console(
        self, tmp_path, monkeypatch
    ):
        jsonschema = pytest.importorskip("jsonschema")
        monkeypatch.setattr(exec_runner, "_TEE_JOIN_TIMEOUT_SECONDS", 0.5)

        runs_dir = tmp_path / "runs"
        pid_file = tmp_path / "grandchild.pid"
        child_code = (
            "import pathlib, subprocess, sys\n"
            "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(6)'])\n"
            f"pathlib.Path({str(pid_file)!r}).write_text(str(p.pid), encoding='utf-8')\n"
            "print('ok', flush=True)\n"
        )

        start = time.monotonic()
        try:
            rc = run_exec(
                [sys.executable, "-c", child_code],
                output_dir=str(runs_dir),
                console_mode="basic",
                probe_version=False,
            )
            elapsed = time.monotonic() - start
        finally:
            if pid_file.exists():
                try:
                    grandchild_pid = int(pid_file.read_text(encoding="utf-8").strip())
                    os.kill(grandchild_pid, signal.SIGKILL)
                except (OSError, ValueError):
                    pass

        assert rc == 0
        assert elapsed < 3.0, f"run_exec blocked for {elapsed:.2f}s waiting on lingering grandchild pipe"

        run_dir = _single_run_dir(runs_dir)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        jsonschema.validate(manifest, _load_schema())
        assert manifest["console"]["capture_state"] == {
            "status": "partial",
            "detail": "console capture stopped before a background process closed stdout or stderr",
        }
        assert "ok" in (run_dir / "stdout.log").read_text(encoding="utf-8")

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX broken shebang and ENOEXEC spawn tests")
    def test_posix_spawn_broken_shebang_and_enoexec_clean_up_orphan_run_dir(self, tmp_path):
        runs_dir = tmp_path / "runs"

        # Broken shebang -> Popen raises FileNotFoundError -> exit 127, no orphan pubrun-* dir.
        bad_shebang = _make_script(tmp_path / "bad_shebang", "#!/nonexistent/interp\n")
        rc_shebang = run_exec(
            [str(bad_shebang)],
            output_dir=str(runs_dir),
            console_mode="basic",
            probe_version=False,
        )
        assert rc_shebang == 127
        orphan_dirs = [
            p for p in runs_dir.iterdir() if p.is_dir() and p.name.startswith("pubrun-")
        ] if runs_dir.exists() else []
        assert orphan_dirs == []

        # Empty executable file -> Popen raises OSError(ENOEXEC) -> exit 126, no orphan pubrun-* dir.
        empty_exec = _make_script(tmp_path / "empty_exec", "")
        rc_enoexec = run_exec(
            [str(empty_exec)],
            output_dir=str(runs_dir),
            console_mode="basic",
            probe_version=False,
        )
        assert rc_enoexec == 126
        orphan_dirs = [
            p for p in runs_dir.iterdir() if p.is_dir() and p.name.startswith("pubrun-")
        ] if runs_dir.exists() else []
        assert orphan_dirs == []

    def test_spawn_permission_error_cleans_up_orphan_run_dir(self, tmp_path, monkeypatch):
        runs_dir = tmp_path / "runs"

        def _raise_permission_error(*args, **kwargs):
            raise PermissionError("simulated permission denied")

        monkeypatch.setattr(subprocess, "Popen", _raise_permission_error)
        rc = run_exec(
            [sys.executable, "-c", "pass"],
            output_dir=str(runs_dir),
            console_mode="basic",
            probe_version=False,
        )
        assert rc == 126
        orphan_dirs = [
            p for p in runs_dir.iterdir() if p.is_dir() and p.name.startswith("pubrun-")
        ] if runs_dir.exists() else []
        assert orphan_dirs == []


class TestSignalForwarderEdgeCases:
    """Verify TTY detection, buffered spawn signals, EINTR/ECHILD wait4, and status translation."""

    def test_is_interactive_tty_handles_true_false_and_broken_streams(self, monkeypatch):
        class _BrokenStream:
            def isatty(self):
                raise ValueError("closed file")

        class _TtyStream:
            def isatty(self):
                return True

        class _PipeStream:
            def isatty(self):
                return False

        monkeypatch.setattr(sys, "stdin", _BrokenStream())
        monkeypatch.setattr(sys, "stdout", None)
        monkeypatch.setattr(sys, "stderr", _PipeStream())
        assert exec_signals.is_interactive_tty() is False

        monkeypatch.setattr(sys, "stderr", _TtyStream())
        assert exec_signals.is_interactive_tty() is True

    def test_buffered_signals_during_spawn_and_status_translation(self, monkeypatch):
        forwarded: List[int] = []
        killed: List[Any] = []

        class _FakeProc:
            pid = 99999
            returncode = None

            def poll(self):
                return self.returncode

            def send_signal(self, sig):
                forwarded.append(int(sig))

            def terminate(self):
                forwarded.append(int(signal.SIGTERM))

            def wait(self):
                self.returncode = 0
                return 0

        monkeypatch.setattr(os, "kill", lambda pid, sig: killed.append((pid, int(sig))))

        fwd = ExecSignalForwarder(interactive_tty=True)
        # Signal arrives before attach_process -> buffered until attach.
        fwd._on_signal(int(signal.SIGTERM), None)
        if sys.platform == "win32":
            assert forwarded == []
        else:
            assert killed == []
        fwd.attach_process(_FakeProc())
        if sys.platform == "win32":
            assert forwarded == [int(signal.SIGTERM)]
        else:
            assert killed == [(99999, int(signal.SIGTERM))]

        # Status translation cases.
        assert fwd._translate_status(0) == (0, "completed", None)
        assert fwd._translate_status(143) == (143, "interrupted", None)
        assert fwd._translate_status(130) == (130, "failed", None)  # no SIGINT received
        if hasattr(signal, "SIGKILL"):
            sigkill = int(signal.SIGKILL)
            code, outcome, term_sig = fwd._translate_status(-sigkill)
            assert code == 128 + sigkill
            assert outcome == "failed"
            assert term_sig == sigkill
            sig_sec = fwd.to_signals_section(exit_code=code)
            assert any(rec["signal"] == sigkill for rec in sig_sec["signals_received"])

    @pytest.mark.skipif(not hasattr(signal, "SIGHUP"), reason="SIGHUP not defined on this platform")
    def test_translate_status_classifies_sighup_129_as_interrupted(self):
        fwd_with_hup = ExecSignalForwarder(interactive_tty=True)
        fwd_with_hup._record_signal(int(signal.SIGHUP))
        assert fwd_with_hup._translate_status(129) == (129, "interrupted", None)

        fwd_fresh = ExecSignalForwarder(interactive_tty=True)
        assert fwd_fresh._translate_status(129) == (129, "failed", None)

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX wait4 EINTR/ECHILD test")
    def test_wait_child_retries_eintr_and_falls_back_on_echild(self, monkeypatch):
        calls = {"n": 0}

        class _ProcEchild:
            pid = 55555
            returncode = None

            def wait(self):
                self.returncode = 3
                return 3

        def _fake_wait4(pid, opts):
            calls["n"] += 1
            if calls["n"] == 1:
                raise InterruptedError("EINTR")
            raise ChildProcessError("ECHILD")

        monkeypatch.setattr(os, "wait4", _fake_wait4)
        fwd = ExecSignalForwarder(interactive_tty=False)
        res = fwd.wait_child(_ProcEchild())
        assert calls["n"] == 2
        assert res.exit_code == 3
        assert res.outcome == "failed"
        assert res.max_rss_bytes is None
        assert res.cpu_time_seconds is None

    def test_signals_truncation_respects_cap(self):
        fwd = ExecSignalForwarder(interactive_tty=True)
        sigterm = int(signal.SIGTERM)
        for _ in range(exec_signals.MAX_SIGNALS_RECORDED + 5):
            fwd._record_signal(sigterm)
        sec = fwd.to_signals_section(exit_code=143)
        assert len(sec["signals_received"]) == exec_signals.MAX_SIGNALS_RECORDED
        assert sec["signals_truncated"] == 5

    def test_translate_status_classifies_sigterm_after_max_signals_recorded(self):
        fwd = ExecSignalForwarder(interactive_tty=True)
        non_interrupt = int(getattr(signal, "SIGUSR1", 99))
        for _ in range(exec_signals.MAX_SIGNALS_RECORDED + 5):
            fwd._record_signal(non_interrupt)
        fwd._record_signal(int(signal.SIGTERM))

        assert fwd._translate_status(143) == (143, "interrupted", None)
        sec = fwd.to_signals_section(exit_code=143)
        assert len(sec["signals_received"]) == exec_signals.MAX_SIGNALS_RECORDED
        assert sec["signals_truncated"] == 6

    def test_run_exec_invalid_output_dir_degrades_to_ghost_mode(
        self, tmp_path, monkeypatch, capsys
    ):
        monkeypatch.chdir(tmp_path)
        monkeypatch.delenv("PUBRUN_PARENT_RUN_ID", raising=False)
        monkeypatch.delenv("PUBRUN_OUTPUT_DIR", raising=False)

        for bad_output_dir in (5, "a\x00b"):
            rc = run_exec(
                [sys.executable, "-c", "import sys; sys.exit(7)"],
                output_dir=bad_output_dir,
                probe_version=False,
            )
            captured = capsys.readouterr()
            assert rc == 7
            assert "Unable to create writable run directory" in captured.err
            assert "Ghost Mode" in captured.err


class TestExecLifecycleCleanupAndSignalSafety:
    """Verify exec lifecycle cleanup on failures, detach_log_file race safety, and forwarder invariants."""

    def test_run_exec_pre_spawn_interrupt_closes_event_stream_and_log_handles(
        self, tmp_path, monkeypatch
    ):
        """A BaseException before spawn closes EventStream, log files, and restores signals."""
        runs_dir = tmp_path / "runs"
        opened_event_streams: List[Any] = []
        opened_logs: List[Any] = []
        real_event_stream = exec_runner.EventStream
        real_open = open

        class _TrackedEventStream(real_event_stream):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                opened_event_streams.append(self)

        def _tracking_open(file, mode="r", *args, **kwargs):
            fh = real_open(file, mode, *args, **kwargs)
            if str(file).endswith(("stdout.log", "stderr.log")):
                opened_logs.append(fh)
            return fh

        def _interrupt_install(self_fwd):
            raise KeyboardInterrupt("simulated pre-spawn interrupt")

        monkeypatch.setattr(exec_runner, "EventStream", _TrackedEventStream)
        monkeypatch.setattr("builtins.open", _tracking_open)
        monkeypatch.setattr(ExecSignalForwarder, "install", _interrupt_install)

        with pytest.raises(KeyboardInterrupt, match="simulated pre-spawn interrupt"):
            run_exec(
                [sys.executable, "-c", "print('never')"],
                output_dir=str(runs_dir),
                console_mode="basic",
                probe_version=False,
            )

        assert len(opened_event_streams) == 1
        assert opened_event_streams[0]._file is None
        assert len(opened_logs) == 2
        assert all(fh.closed for fh in opened_logs)

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX child process-group kill and reap test")
    def test_run_exec_post_spawn_failure_terminates_reaps_child_and_closes_fds(
        self, tmp_path, monkeypatch
    ):
        """A post-spawn error before wait_child terminates+reaps the child and closes FDs."""
        runs_dir = tmp_path / "runs"
        opened_event_streams: List[Any] = []
        opened_logs: List[Any] = []
        spawned_procs: List[Any] = []
        real_event_stream = exec_runner.EventStream
        real_open = open
        real_spawn = ExecSignalForwarder.spawn

        class _TrackedEventStream(real_event_stream):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                opened_event_streams.append(self)

        def _tracking_open(file, mode="r", *args, **kwargs):
            fh = real_open(file, mode, *args, **kwargs)
            if str(file).endswith(("stdout.log", "stderr.log")):
                opened_logs.append(fh)
            return fh

        def _tracking_spawn(self_fwd, *args, **kwargs):
            proc = real_spawn(self_fwd, *args, **kwargs)
            spawned_procs.append(proc)
            return proc

        def _fail_startup_manifest(self_writer, *args, **kwargs):
            raise RuntimeError("simulated post-spawn failure")

        monkeypatch.setattr(exec_runner, "EventStream", _TrackedEventStream)
        monkeypatch.setattr("builtins.open", _tracking_open)
        monkeypatch.setattr(ExecSignalForwarder, "spawn", _tracking_spawn)
        monkeypatch.setattr(
            exec_runner.ArtifactWriter, "write_startup_manifest", _fail_startup_manifest
        )
        monkeypatch.setattr(exec_runner, "_CHILD_CLEANUP_GRACE_TIMEOUT_SECONDS", 0.5)

        prev_sigterm = signal.getsignal(signal.SIGTERM)
        with pytest.raises(RuntimeError, match="simulated post-spawn failure"):
            run_exec(
                [sys.executable, "-c", "import time; time.sleep(30)"],
                output_dir=str(runs_dir),
                console_mode="basic",
                probe_version=False,
            )

        assert signal.getsignal(signal.SIGTERM) == prev_sigterm
        assert len(spawned_procs) == 1
        child = spawned_procs[0]
        assert child.returncode is not None, "spawned child was not reaped"
        with pytest.raises(ProcessLookupError):
            os.kill(child.pid, 0)

        assert len(opened_event_streams) == 1
        assert opened_event_streams[0]._file is None
        assert len(opened_logs) == 2
        assert all(fh.closed for fh in opened_logs)
        run_dir = _single_run_dir(runs_dir)
        assert not (run_dir / ".pubrun.lock").exists()

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX SIGTERM-ignoring escalation test")
    def test_terminate_and_reap_escalates_to_sigkill_when_child_ignores_sigterm(
        self, tmp_path, monkeypatch
    ):
        """An unawaited child ignoring SIGTERM is escalated to SIGKILL and reaped."""
        monkeypatch.setattr(exec_runner, "_CHILD_CLEANUP_GRACE_TIMEOUT_SECONDS", 0.2)
        ready_file = tmp_path / "ignoring.ready"
        child_code = (
            "import pathlib, signal, sys, time\n"
            "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
            f"pathlib.Path({str(ready_file)!r}).write_text('ready', encoding='utf-8')\n"
            "time.sleep(30)\n"
        )
        fwd = ExecSignalForwarder(interactive_tty=False)
        proc = fwd.spawn([sys.executable, "-c", child_code])
        try:
            deadline = time.monotonic() + 5.0
            while not ready_file.exists() and time.monotonic() < deadline:
                time.sleep(0.01)
            assert ready_file.exists()
            exec_runner._terminate_and_reap_unawaited_child(
                proc, fwd, grace_timeout=0.2
            )
        finally:
            if proc.returncode is None:
                proc.kill()
                proc.wait()

        assert proc.returncode == -int(signal.SIGKILL)
        with pytest.raises(ProcessLookupError):
            os.kill(proc.pid, 0)

    def test_run_exec_post_wait_keyboard_interrupt_closes_event_stream_and_removes_lock(
        self, tmp_path, monkeypatch
    ):
        """KeyboardInterrupt during post-wait output hashing still closes EventStream and removes lock."""
        runs_dir = tmp_path / "runs"
        opened_event_streams: List[Any] = []
        real_event_stream = exec_runner.EventStream

        class _TrackedEventStream(real_event_stream):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                opened_event_streams.append(self)

        def _interrupt_finalize(_run_rec):
            raise KeyboardInterrupt("simulated interrupt during output hashing")

        monkeypatch.setattr(exec_runner, "EventStream", _TrackedEventStream)
        monkeypatch.setattr(exec_runner, "finalize_pending_registrations", _interrupt_finalize)

        out_file = tmp_path / "out.txt"
        with pytest.raises(KeyboardInterrupt, match="simulated interrupt during output hashing"):
            run_exec(
                [sys.executable, "-c", "print('done')"],
                outputs=[str(out_file)],
                output_dir=str(runs_dir),
                probe_version=False,
            )

        assert len(opened_event_streams) == 1
        assert opened_event_streams[0]._file is None
        run_dir = _single_run_dir(runs_dir)
        assert not (run_dir / ".pubrun.lock").exists()

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX os.pipe concurrency test")
    def test_pipe_tee_thread_detach_log_file_prevents_close_race(self, tmp_path):
        """Calling detach_log_file() before close() prevents ValueError while tee keeps draining."""
        r_fd, w_fd = os.pipe()
        pipe_reader = os.fdopen(r_fd, "rb")
        pipe_writer = os.fdopen(w_fd, "wb")
        log_path = tmp_path / "tee.log"
        log_fh = open(log_path, "w", encoding="utf-8")

        class _SinkStream:
            def __init__(self) -> None:
                self.chunks: List[str] = []

            def write(self, data: str) -> int:
                self.chunks.append(data)
                return len(data)

            def flush(self) -> None:
                pass

        sink = _SinkStream()
        tee = exec_runner._PipeTeeThread(
            pipe_reader,
            sink,
            log_fh,
            timestamped=False,
            name="test-tee-detach",
        )
        tee.start()
        try:
            pipe_writer.write(b"line-before-detach\n")
            pipe_writer.flush()
            deadline = time.monotonic() + 3.0
            while tee.lines_captured < 1 and time.monotonic() < deadline:
                time.sleep(0.01)
            assert tee.lines_captured == 1

            # Detach and close log handle while tee thread is still alive and writing.
            tee.detach_log_file()
            log_fh.close()

            for idx in range(50):
                pipe_writer.write(f"after-detach-{idx}\n".encode("utf-8"))
            pipe_writer.flush()
            pipe_writer.close()
            tee.join(timeout=3.0)
        finally:
            if not pipe_writer.closed:
                pipe_writer.close()
            if not log_fh.closed:
                log_fh.close()

        assert not tee.is_alive()
        assert tee.log_failed is False
        assert tee.lines_captured == 1
        assert log_path.read_text(encoding="utf-8") == "line-before-detach\n"

    @pytest.mark.parametrize(
        ("chunks", "expected_log", "expected_lines"),
        [
            ([b"a" * 10 + b"\r", b"\nb\n", b""], "a" * 10 + "\nb\n", 2),
            ([b"\r", b"\n", b""], "\n", 1),
            ([b"x\r", b""], "x\r\n", 1),
        ],
        ids=["split-crlf", "lone-cr-then-lf", "trailing-cr-eof"],
    )
    def test_pipe_tee_normalizes_split_crlf_and_preserves_eof_cr(
        self, tmp_path, chunks, expected_log, expected_lines
    ):
        class _FakePipe:
            def __init__(self, items: List[bytes]) -> None:
                self._iter = iter(items)

            def read1(self, _n: int) -> bytes:
                return next(self._iter, b"")

            def close(self) -> None:
                pass

        class _SinkStream:
            def write(self, data: str) -> int:
                return len(data)

            def flush(self) -> None:
                pass

        log_path = tmp_path / "split_crlf.log"
        with open(log_path, "w", encoding="utf-8", newline="\n") as log_fh:
            tee = exec_runner._PipeTeeThread(
                _FakePipe(chunks),
                _SinkStream(),  # type: ignore[arg-type]
                log_fh,
                timestamped=False,
                name="t",
            )
            tee.run()

        with open(log_path, "r", encoding="utf-8", newline="") as fh:
            actual = fh.read()
        assert actual == expected_log
        assert tee.lines_captured == expected_lines

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX signal forwarding safety test")
    def test_signal_forwarder_duck_typed_proc_without_returncode_caps_pending_and_clears_on_restore(
        self, monkeypatch
    ):
        """Forwarder tolerates proc without returncode, never calls poll(), caps pending, clears on restore."""
        killed: List[Any] = []
        monkeypatch.setattr(os, "kill", lambda pid, sig: killed.append((pid, int(sig))))

        # 1. Duck-typed proc omitting returncode altogether and raising if poll() is called.
        class _NoReturncodeProc:
            pid = 77777

            def poll(self):
                raise AssertionError("poll() must never be called")

        fwd = ExecSignalForwarder(interactive_tty=True)
        fwd.attach_process(_NoReturncodeProc())
        fwd._on_signal(int(signal.SIGINT), None)
        assert killed == []
        # Repeated SIGINT forwards without calling poll() or crashing on missing returncode.
        fwd._on_signal(int(signal.SIGINT), None)
        assert killed == [(77777, int(signal.SIGINT))]
        fwd._on_signal(int(signal.SIGTERM), None)
        assert killed == [(77777, int(signal.SIGINT)), (77777, int(signal.SIGTERM))]

        # 2. _pending_signals is capped at MAX_SIGNALS_RECORDED while _proc is None.
        fwd_pending = ExecSignalForwarder(interactive_tty=True)
        sigterm = int(signal.SIGTERM)
        for _ in range(exec_signals.MAX_SIGNALS_RECORDED + 25):
            fwd_pending._on_signal(sigterm, None)
        assert len(fwd_pending._pending_signals) == exec_signals.MAX_SIGNALS_RECORDED

        # 3. restore() clears _proc and _pending_signals after restoring signal handlers.
        fwd_pending._proc = _NoReturncodeProc()
        fwd_pending.restore()
        assert fwd_pending._proc is None
        assert fwd_pending._pending_signals == []


class TestPassthroughAndSpawnFailureExitCodes:
    """Behavioral tests for _passthrough_exec and run_exec spawn/console error paths."""

    @pytest.mark.parametrize("exit_code", [0, 5])
    def test_passthrough_exec_propagates_exit_code_and_restores_sigint(self, exit_code):
        before = signal.getsignal(signal.SIGINT)
        rc = exec_runner._passthrough_exec(
            [sys.executable, "-c", f"import sys; sys.exit({exit_code})"]
        )
        after = signal.getsignal(signal.SIGINT)
        assert rc == exit_code
        assert after == before

    @pytest.mark.parametrize(
        ("exc", "expected_rc", "expected_msg"),
        [
            (PermissionError("denied"), 126, "permission denied executing"),
            (FileNotFoundError("gone"), 127, "executable not found"),
            (OSError("boom"), 126, "failed to execute"),
        ],
    )
    def test_passthrough_exec_spawn_failures(
        self, monkeypatch, capsys, exc, expected_rc, expected_msg
    ):
        def _fail_spawn(self, *args, **kwargs):
            raise exc

        monkeypatch.setattr(ExecSignalForwarder, "spawn", _fail_spawn)
        rc = exec_runner._passthrough_exec(["fake-tool", "--flag"])
        captured = capsys.readouterr()
        assert rc == expected_rc
        assert expected_msg in captured.err

    @pytest.mark.parametrize(
        ("exc", "expected_rc", "expected_msg"),
        [
            (PermissionError("denied"), 126, "permission denied executing"),
            (FileNotFoundError("gone"), 127, "executable not found"),
            (OSError("boom"), 126, "failed to execute"),
        ],
    )
    def test_run_exec_spawn_failures(
        self, tmp_path, monkeypatch, capsys, exc, expected_rc, expected_msg
    ):
        def _fail_spawn(self, *args, **kwargs):
            raise exc

        monkeypatch.setattr(ExecSignalForwarder, "spawn", _fail_spawn)
        rc = run_exec(
            [sys.executable, "-c", "pass"],
            output_dir=str(tmp_path / "runs"),
            probe_version=False,
            quiet=True,
        )
        captured = capsys.readouterr()
        assert rc == expected_rc
        assert expected_msg in captured.err

    def test_run_exec_console_stdout_open_failure_degrades_gracefully(
        self, tmp_path, monkeypatch, capfd
    ):
        import builtins

        real_open = builtins.open

        def _fake_open(file, *args, **kwargs):
            if isinstance(file, (str, os.PathLike)) and Path(file).name == "stdout.log":
                raise OSError("disk full")
            return real_open(file, *args, **kwargs)

        monkeypatch.setattr(exec_runner, "open", _fake_open, raising=False)
        runs_dir = tmp_path / "runs"
        rc = run_exec(
            [sys.executable, "-c", "import sys; print('hi'); sys.exit(4)"],
            output_dir=str(runs_dir),
            console_mode="standard",
            probe_version=False,
            quiet=True,
        )
        captured = capfd.readouterr()
        assert rc == 4
        assert "hi" in captured.out

        run_dir = _single_run_dir(runs_dir)
        assert (run_dir / "manifest.json").exists()
        assert not (run_dir / "stdout.log").exists()

        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        console = manifest["console"]
        assert console["capture_state"]["status"] == "failed"
        assert "disk full" in console["capture_state"]["detail"]
        assert console["stdout"]["captured"] is False

        error_records = manifest["errors"]["records"]
        assert any(
            rec.get("section") == "console"
            and rec.get("stage") == "startup"
            and rec.get("type") == "OSError"
            for rec in error_records
        )

    def test_run_exec_console_stderr_open_failure_closes_stdout_log(
        self, tmp_path, monkeypatch
    ):
        import builtins

        real_open = builtins.open
        close_calls: List[int] = []

        class _BrokenCloseHandle:
            def close(self):
                close_calls.append(1)
                raise OSError("close failed")

        def _fake_open(file, *args, **kwargs):
            if isinstance(file, (str, os.PathLike)):
                name = Path(file).name
                if name == "stdout.log":
                    return _BrokenCloseHandle()
                if name == "stderr.log":
                    raise OSError("stderr disk full")
            return real_open(file, *args, **kwargs)

        monkeypatch.setattr(exec_runner, "open", _fake_open, raising=False)
        runs_dir = tmp_path / "runs"
        rc = run_exec(
            [sys.executable, "-c", "import sys; sys.exit(0)"],
            output_dir=str(runs_dir),
            console_mode="standard",
            probe_version=False,
            quiet=True,
        )
        assert rc == 0
        assert close_calls == [1]

        run_dir = _single_run_dir(runs_dir)
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["console"]["capture_state"]["status"] == "failed"
        assert "stderr disk full" in manifest["console"]["capture_state"]["detail"]
        assert manifest["console"]["stdout"]["captured"] is False
        assert manifest["console"]["stderr"]["captured"] is False


class TestSignalForwarderPlatformBranches:
    """Behavioral tests for Windows, POSIX killpg fallback, wait4, and non-wait4 branches."""

    @staticmethod
    def _make_fake_proc(*, terminate_raises: bool = False, wait_interrupts_once: bool = False):
        class _FakeProc:
            def __init__(self):
                self.pid = 4242
                self.returncode = None
                self.terminate_calls = 0
                self._wait_calls = 0

            def poll(self):
                return self.returncode

            def send_signal(self, _sig):
                raise AssertionError("send_signal should not be called")

            def terminate(self):
                self.terminate_calls += 1
                if terminate_raises:
                    raise OSError("terminate failed")

            def wait(self):
                self._wait_calls += 1
                if wait_interrupts_once and self._wait_calls == 1:
                    raise KeyboardInterrupt()
                self.returncode = 0
                return 0

        return _FakeProc()

    def test_windows_signal_forwarding_uses_terminate_for_sigterm_and_sigbreak(
        self, monkeypatch
    ):
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setattr(signal, "SIGBREAK", 21, raising=False)
        monkeypatch.setattr(
            os,
            "killpg",
            lambda *_a, **_kw: (_ for _ in ()).throw(AssertionError("killpg forbidden on win32")),
            raising=False,
        )

        fake = self._make_fake_proc()
        fwd = ExecSignalForwarder(interactive_tty=False)
        fwd.attach_process(fake)

        fwd._on_signal(signal.SIGTERM, None)
        assert fake.terminate_calls == 1
        fwd._on_signal(21, None)
        assert fake.terminate_calls == 2
        fwd._on_signal(signal.SIGINT, None)
        assert fake.terminate_calls == 2

    def test_windows_signal_forwarding_suppresses_terminate_oserror(self, monkeypatch):
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setattr(signal, "SIGBREAK", 21, raising=False)
        monkeypatch.setattr(
            os,
            "killpg",
            lambda *_a, **_kw: (_ for _ in ()).throw(AssertionError("killpg forbidden on win32")),
            raising=False,
        )

        fake = self._make_fake_proc(terminate_raises=True)
        fwd = ExecSignalForwarder(interactive_tty=False)
        fwd.attach_process(fake)

        fwd._on_signal(signal.SIGTERM, None)
        assert fake.terminate_calls == 1

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX process-group fallback test")
    def test_posix_killpg_failure_still_delivers_signal_to_child(self, monkeypatch):
        killpg_calls: List[Any] = []

        def _failing_killpg(pid, sig):
            killpg_calls.append((pid, int(sig)))
            raise ProcessLookupError("no such process group")

        fwd = ExecSignalForwarder(interactive_tty=False)
        proc = fwd.spawn([sys.executable, "-c", "import time; time.sleep(30)"])
        try:
            monkeypatch.setattr(os, "killpg", _failing_killpg)
            fwd._on_signal(signal.SIGTERM, None)
            assert proc.wait(timeout=10) == -signal.SIGTERM
            assert len(killpg_calls) == 1
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX wait4 KeyboardInterrupt test")
    def test_posix_wait4_keyboard_interrupt_forwards_sigint_and_completes(self, monkeypatch):
        from types import SimpleNamespace

        killpg_calls: List[Any] = []
        wait4_calls = {"n": 0}

        def _fake_killpg(pid, sig):
            killpg_calls.append((pid, int(sig)))

        def _fake_wait4(pid, _options):
            wait4_calls["n"] += 1
            if wait4_calls["n"] == 1:
                raise KeyboardInterrupt()
            return (pid, 0, SimpleNamespace(ru_maxrss=2048, ru_utime=0.25, ru_stime=0.5))

        monkeypatch.setattr(os, "killpg", _fake_killpg)
        monkeypatch.setattr(os, "wait4", _fake_wait4)

        fake = self._make_fake_proc()
        fwd = ExecSignalForwarder(interactive_tty=False)
        fwd.attach_process(fake)
        res = fwd.wait_child(fake)

        assert res.exit_code == 0
        assert res.outcome == "completed"
        assert killpg_calls == [(4242, int(signal.SIGINT))]
        received = fwd.to_signals_section(exit_code=0)["signals_received"]
        assert len(received) == 1
        assert received[0]["signal"] == int(signal.SIGINT)
        assert received[0]["signal_name"] == "SIGINT"

    @pytest.mark.skipif(sys.platform == "win32", reason="POSIX wait4 rusage unit test")
    @pytest.mark.parametrize(
        ("platform_name", "expected_rss_bytes"),
        [
            ("linux", 2048 * 1024),
            ("darwin", 2048),
        ],
    )
    def test_posix_wait4_rusage_memory_units_and_cpu_time(
        self, monkeypatch, platform_name, expected_rss_bytes
    ):
        from types import SimpleNamespace

        def _fake_wait4(pid, _options):
            return (pid, 0, SimpleNamespace(ru_maxrss=2048, ru_utime=0.25, ru_stime=0.5))

        monkeypatch.setattr(sys, "platform", platform_name)
        monkeypatch.setattr(os, "wait4", _fake_wait4)

        fake = self._make_fake_proc()
        fwd = ExecSignalForwarder(interactive_tty=False)
        fwd.attach_process(fake)
        res = fwd.wait_child(fake)

        assert res.exit_code == 0
        assert res.max_rss_bytes == expected_rss_bytes
        assert res.cpu_time_seconds == 0.75

    def test_non_wait4_loop_handles_keyboard_interrupt_and_returns_none_rusage(
        self, monkeypatch
    ):
        monkeypatch.setattr(sys, "platform", "win32")

        fake = self._make_fake_proc(wait_interrupts_once=True)
        fwd = ExecSignalForwarder(interactive_tty=False)
        fwd.attach_process(fake)
        res = fwd.wait_child(fake)

        assert res.exit_code == 0
        assert res.max_rss_bytes is None
        assert res.cpu_time_seconds is None
        received = fwd.to_signals_section(exit_code=0)["signals_received"]
        assert len(received) == 1
        assert received[0]["signal"] == int(signal.SIGINT)
        assert received[0]["signal_name"] == "SIGINT"
