"""Behavioral tests for exec-wrapper foundations: target-PID ResourceWatcher,
system_metrics.get_proc_io(pid=...), and the PUBRUN_PARENT_RUN_ID guard/linkage.
"""
import ctypes
import io
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

from pubrun.capture import resources as res_mod
from pubrun.capture import system_metrics as sm_mod
from pubrun.capture.resources import ResourceWatcher

_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "manifest.schema.json"


def _clean_child_env(**extra: str) -> dict:
    """Return a copy of os.environ with ambient pubrun mode/parent vars cleared."""
    env = dict(os.environ)
    for key in (
        "PUBRUN_PARENT_RUN_ID",
        "PUBRUN_ALLOW_NESTED",
        "PUBRUN_IMPORT_MODE",
        "PUBRUN_AUTO_START",
    ):
        env.pop(key, None)
    env.update(extra)
    return env


def _resources_subschema() -> dict:
    schema = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
    defs = schema["$defs"]
    sub = dict(defs["resources_section"])
    sub["$defs"] = defs
    return sub


class _FakeTracker:
    event_stream = None


class TestResourceWatcherTargetPid:
    """Observable target-PID process and tree monitoring in ResourceWatcher."""

    def test_target_pid_tree_monitors_real_subprocess_and_validates_schema(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        stop_file = tmp_path / "stop.flag"
        child_code = (
            "import pathlib, sys, time\n"
            "buf = bytearray(12 * 1024 * 1024)\n"
            "for i in range(0, len(buf), 4096):\n"
            "    buf[i] = 1\n"
            "print('READY', flush=True)\n"
            "flag = pathlib.Path(sys.argv[1])\n"
            "deadline = time.monotonic() + 15.0\n"
            "while not flag.exists() and time.monotonic() < deadline:\n"
            "    time.sleep(0.02)\n"
        )
        proc = subprocess.Popen(
            [sys.executable, "-c", child_code, str(stop_file)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        watcher = None
        try:
            assert proc.stdout is not None
            ready = proc.stdout.readline().strip()
            assert ready == "READY"

            watcher = ResourceWatcher(
                _FakeTracker(),
                interval_seconds=0.05,
                scope="tree",
                system_metrics=True,
                root_pid=proc.pid,
            )
            watcher.start()
            deadline = time.monotonic() + 5.0
            while watcher.peak_rss_bytes <= 0 and time.monotonic() < deadline:
                time.sleep(0.03)
            time.sleep(0.08)
            stop_file.write_text("done", encoding="utf-8")
            proc.wait(timeout=10)
            watcher.stop()
        finally:
            if watcher is not None:
                watcher.stop()
            stop_file.write_text("done", encoding="utf-8")
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait(timeout=5)

        manifest_res = watcher.to_manifest_dict()
        assert manifest_res["scope"] == "tree"
        assert manifest_res["peak_rss_bytes"] is not None
        assert manifest_res["peak_rss_bytes"] > 0
        assert manifest_res["peak_tree_rss_bytes"] is not None
        assert manifest_res["peak_tree_rss_bytes"] >= manifest_res["peak_rss_bytes"]
        assert manifest_res["capture_state"]["status"] in ("complete", "partial")
        jsonschema.validate(manifest_res, _resources_subschema())

    def test_tree_rss_manifest_and_stop_floor_non_atomic_skew_at_main_rss(self):
        """Separate main/tree OS reads can skew by a page; measured tree RSS never under-reports main."""
        watcher = ResourceWatcher(
            _FakeTracker(),
            interval_seconds=60.0,
            scope="tree",
            system_metrics=False,
        )
        watcher._poll_rss = lambda: 25_395_200  # type: ignore[method-assign]
        watcher._poll_tree_rss = lambda: 25_378_816  # type: ignore[method-assign]
        watcher._poll_cpu = lambda: 0.0  # type: ignore[method-assign]
        watcher._poll_tree_cpu = lambda: 0.0  # type: ignore[method-assign]
        watcher.start()
        watcher.stop()

        assert watcher.peak_rss_bytes == 25_395_200
        assert watcher.peak_tree_rss_bytes >= watcher.peak_rss_bytes
        assert watcher.end_tree_rss_bytes >= watcher.end_rss_bytes
        manifest_res = watcher.to_manifest_dict()
        assert manifest_res["peak_tree_rss_bytes"] == 25_395_200
        assert manifest_res["end_tree_rss_bytes"] == 25_395_200

        # When tree polling never produced a reading, peak_tree_rss_bytes remains None (not fabricated).
        unmeasured = ResourceWatcher(
            _FakeTracker(),
            interval_seconds=60.0,
            scope="tree",
            system_metrics=False,
        )
        unmeasured._poll_rss = lambda: 25_395_200  # type: ignore[method-assign]
        unmeasured._poll_tree_rss = lambda: 0  # type: ignore[method-assign]
        unmeasured._poll_cpu = lambda: 0.0  # type: ignore[method-assign]
        unmeasured._poll_tree_cpu = lambda: 0.0  # type: ignore[method-assign]
        unmeasured.start()
        unmeasured.stop()
        assert unmeasured.to_manifest_dict()["peak_tree_rss_bytes"] is None

    def test_target_pid_tree_includes_descendant_worker_memory(self, tmp_path):
        stop_file = tmp_path / "stop_tree.flag"
        worker_code = (
            "import pathlib, sys, time\n"
            "buf = bytearray(24 * 1024 * 1024)\n"
            "for i in range(0, len(buf), 4096):\n"
            "    buf[i] = 7\n"
            "print('WORKER_READY', flush=True)\n"
            "flag = pathlib.Path(sys.argv[1])\n"
            "deadline = time.monotonic() + 15.0\n"
            "while not flag.exists() and time.monotonic() < deadline:\n"
            "    time.sleep(0.02)\n"
        )
        parent_code = (
            "import pathlib, subprocess, sys, time\n"
            "flag = pathlib.Path(sys.argv[1])\n"
            "w = subprocess.Popen(\n"
            "    [sys.executable, '-c', sys.argv[2], sys.argv[1]],\n"
            "    stdout=subprocess.PIPE, text=True,\n"
            ")\n"
            "try:\n"
            "    assert w.stdout.readline().strip() == 'WORKER_READY'\n"
            "    print('PARENT_READY', flush=True)\n"
            "    deadline = time.monotonic() + 15.0\n"
            "    while not flag.exists() and time.monotonic() < deadline:\n"
            "        time.sleep(0.02)\n"
            "finally:\n"
            "    w.wait(timeout=10)\n"
        )
        parent = subprocess.Popen(
            [sys.executable, "-c", parent_code, str(stop_file), worker_code],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        watcher = None
        try:
            assert parent.stdout is not None
            assert parent.stdout.readline().strip() == "PARENT_READY"

            watcher = ResourceWatcher(
                _FakeTracker(),
                interval_seconds=0.05,
                scope="tree",
                system_metrics=False,
                root_pid=parent.pid,
            )
            watcher.start()
            deadline = time.monotonic() + 5.0
            while (
                watcher.peak_tree_rss_bytes <= watcher.peak_rss_bytes
                and time.monotonic() < deadline
            ):
                time.sleep(0.03)
            stop_file.write_text("done", encoding="utf-8")
            parent.wait(timeout=10)
            watcher.stop()
        finally:
            if watcher is not None:
                watcher.stop()
            stop_file.write_text("done", encoding="utf-8")
            if parent.poll() is None:
                parent.terminate()
                try:
                    parent.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    parent.kill()
                    parent.wait(timeout=5)

        assert watcher.peak_rss_bytes > 0
        assert watcher.peak_tree_rss_bytes >= watcher.peak_rss_bytes
        if sys.platform.startswith("linux") or sys.platform == "win32":
            assert watcher.peak_tree_rss_bytes > watcher.peak_rss_bytes

    def test_target_pid_handles_child_exit_mid_poll_without_losing_peaks(self, tmp_path):
        stop_file = tmp_path / "exit_soon.flag"
        child_code = (
            "import pathlib, sys, time\n"
            "buf = bytearray(8 * 1024 * 1024)\n"
            "for i in range(0, len(buf), 4096):\n"
            "    buf[i] = 3\n"
            "print('READY', flush=True)\n"
            "flag = pathlib.Path(sys.argv[1])\n"
            "deadline = time.monotonic() + 10.0\n"
            "while not flag.exists() and time.monotonic() < deadline:\n"
            "    time.sleep(0.01)\n"
        )
        proc = subprocess.Popen(
            [sys.executable, "-c", child_code, str(stop_file)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        watcher = None
        try:
            assert proc.stdout is not None
            assert proc.stdout.readline().strip() == "READY"
            watcher = ResourceWatcher(
                _FakeTracker(),
                interval_seconds=0.05,
                max_failures=2,
                scope="tree",
                system_metrics=False,
                root_pid=proc.pid,
            )
            watcher.start()
            deadline = time.monotonic() + 5.0
            while watcher.peak_rss_bytes <= 0 and time.monotonic() < deadline:
                time.sleep(0.02)
            recorded_peak = watcher.peak_rss_bytes
            assert recorded_peak > 0

            # Let child exit while watcher continues polling for several intervals.
            stop_file.write_text("go", encoding="utf-8")
            proc.wait(timeout=10)
            time.sleep(0.2)
            watcher.stop()
        finally:
            if watcher is not None:
                watcher.stop()
            stop_file.write_text("go", encoding="utf-8")
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)

        res = watcher.to_manifest_dict()
        assert res["peak_rss_bytes"] >= recorded_peak
        assert res["capture_state"]["status"] in ("complete", "partial")
        assert res["capture_state"]["status"] != "failed"

    def test_invalid_root_pid_warns_and_falls_back_to_none(self, caplog):
        with caplog.at_level(logging.WARNING, logger="pubrun"):
            for bad_pid in (0, -5, True, False, "123", 1.5):
                w = ResourceWatcher(
                    _FakeTracker(),
                    interval_seconds=1.0,
                    system_metrics=False,
                    root_pid=bad_pid,  # type: ignore[arg-type]
                )
                assert w._root_pid is None
        assert any("invalid root_pid" in rec.getMessage() for rec in caplog.records)

    def test_process_cpu_jiffies_linux_handles_spaces_parens_and_bad_input(self, monkeypatch):
        # Fields after '(comm)': index 0=state, ..., 11=utime, 12=stime
        stat_text = "999 (worker (v2) main) S 1 2 3 4 5 6 7 8 9 10 120 35 0 0\n"
        monkeypatch.setattr("builtins.open", lambda path, *a, **kw: io.StringIO(stat_text))
        assert res_mod._get_process_cpu_jiffies_linux(999) == 155

        # Malformed stat (missing ')') -> -1
        monkeypatch.setattr("builtins.open", lambda path, *a, **kw: io.StringIO("999 broken 1 2 3"))
        assert res_mod._get_process_cpu_jiffies_linux(999) == -1

        # Invalid PIDs -> -1 without touching open
        monkeypatch.setattr(
            "builtins.open",
            lambda *a, **kw: (_ for _ in ()).throw(AssertionError("open should not be called")),
        )
        for bad_pid in (0, -1, True, False, "999"):
            assert res_mod._get_process_cpu_jiffies_linux(bad_pid) == -1  # type: ignore[arg-type]

    def test_invalid_pid_helpers_degrade_without_subprocess_or_openprocess(self, monkeypatch):
        def _must_not_run(*args, **kwargs):
            raise AssertionError("subprocess or OpenProcess must not be called on invalid pid")

        monkeypatch.setattr(subprocess, "check_output", _must_not_run)
        monkeypatch.setattr(
            ctypes,
            "windll",
            SimpleNamespace(kernel32=SimpleNamespace(OpenProcess=_must_not_run)),
            raising=False,
        )

        for bad_pid in (0, -1, True, False, "123"):
            assert res_mod._get_rss_linux(bad_pid) == -1  # type: ignore[arg-type]
            assert res_mod._get_tree_rss_linux(bad_pid) == 0  # type: ignore[arg-type]
            assert res_mod._get_tree_cpu_jiffies_linux(bad_pid) == -1  # type: ignore[arg-type]
            assert res_mod._get_rss_darwin(bad_pid) == -1  # type: ignore[arg-type]
            assert res_mod._get_tree_rss_darwin(bad_pid) == 0  # type: ignore[arg-type]
            assert res_mod._get_cpu_percent_darwin(bad_pid) == 0.0  # type: ignore[arg-type]
            assert res_mod._get_rss_windows(bad_pid) == -1  # type: ignore[arg-type]

        # Windows DWORD upper bound (> 0xFFFFFFFF)
        monkeypatch.setattr(res_mod.sys, "platform", "win32")
        assert res_mod._get_rss_windows(0x1_0000_0000) == -1

    def test_darwin_tree_rss_fallback_passes_target_pid_and_zero_arg_when_none(self, monkeypatch):
        calls = []

        def _fake_check_output(*args, **kwargs):
            raise OSError("ps unavailable")

        def _fake_get_rss_darwin(*args, **kwargs):
            calls.append((args, kwargs))
            return 4096

        monkeypatch.setattr(subprocess, "check_output", _fake_check_output)
        monkeypatch.setattr(res_mod, "_get_rss_darwin", _fake_get_rss_darwin)

        assert res_mod._get_tree_rss_darwin(pid=4242) == 4096
        assert calls[-1] == ((), {"pid": 4242})

        assert res_mod._get_tree_rss_darwin() == 4096
        assert calls[-1] == ((), {})

    def test_darwin_cpu_percent_parsing_clamping_and_error(self, monkeypatch):
        monkeypatch.setattr(os, "cpu_count", lambda: 2)
        monkeypatch.setattr(subprocess, "check_output", lambda *a, **kw: "  47.26\n")
        assert res_mod._get_cpu_percent_darwin(1234) == 47.3

        monkeypatch.setattr(subprocess, "check_output", lambda *a, **kw: "999.9\n")
        assert res_mod._get_cpu_percent_darwin(1234) == 200.0

        monkeypatch.setattr(subprocess, "check_output", lambda *a, **kw: "-5.0\n")
        assert res_mod._get_cpu_percent_darwin(1234) == 0.0

        monkeypatch.setattr(
            subprocess,
            "check_output",
            lambda *a, **kw: (_ for _ in ()).throw(OSError("ps failed")),
        )
        assert res_mod._get_cpu_percent_darwin(1234) == 0.0

    def test_windows_foreign_pid_openprocess_fallback_and_wmic(self, monkeypatch):
        monkeypatch.setattr(res_mod.sys, "platform", "win32")
        foreign_pid = os.getpid() + 1000
        open_calls = []
        closed_handles = []

        def _fake_open_process(access, inherit, pid):
            open_calls.append((access, inherit, pid))
            # Deny VM_READ, grant QUERY_LIMITED_INFORMATION
            if access == (0x1000 | 0x0010):
                return 0
            return 555

        def _fake_close_handle(handle):
            closed_handles.append(handle)
            return 1

        def _fake_k32_mem(handle, counters_ptr, size):
            assert handle == 555
            counters_ptr._obj.WorkingSetSize = 777_000
            return 1

        fake_kernel32 = SimpleNamespace(
            OpenProcess=_fake_open_process,
            CloseHandle=_fake_close_handle,
            K32GetProcessMemoryInfo=_fake_k32_mem,
        )
        monkeypatch.setattr(
            ctypes,
            "windll",
            SimpleNamespace(kernel32=fake_kernel32),
            raising=False,
        )

        assert res_mod._get_rss_windows(pid=foreign_pid) == 777_000
        assert open_calls == [(0x1010, 0, foreign_pid), (0x1000, 0, foreign_pid)]
        assert closed_handles == [555]

        # When ctypes is unavailable, wmic fallback targets foreign_pid (not wrapper pid)
        monkeypatch.setattr(ctypes, "windll", None, raising=False)
        captured_cmds = []

        def _fake_wmic(cmd, **kwargs):
            captured_cmds.append(cmd)
            return "WorkingSetSize\n888000\n"

        monkeypatch.setattr(subprocess, "check_output", _fake_wmic)
        assert res_mod._get_rss_windows(pid=foreign_pid) == 888_000
        assert any(f"processid={foreign_pid}" in tok for tok in captured_cmds[0])

    def test_poll_cpu_foreign_root_pid_linux_darwin_and_win32(self, monkeypatch):
        foreign_pid = os.getpid() + 500

        # Linux: jiffies delta over perf_counter with dedicated state
        w_linux = ResourceWatcher(
            _FakeTracker(), interval_seconds=1.0, system_metrics=False, root_pid=foreign_pid
        )
        w_linux._sys_plat = "linux"
        w_linux._clk_tck = 100
        jiffies_iter = iter([1000, 1050])
        clock_iter = iter([10.0, 11.0])
        monkeypatch.setattr(
            res_mod, "_get_process_cpu_jiffies_linux", lambda pid: next(jiffies_iter)
        )
        monkeypatch.setattr(res_mod.time, "perf_counter", lambda: next(clock_iter))
        assert w_linux._poll_cpu() == 0.0
        assert w_linux._poll_cpu() == 50.0

        # macOS: delegates to _get_cpu_percent_darwin(root_pid)
        w_mac = ResourceWatcher(
            _FakeTracker(), interval_seconds=1.0, system_metrics=False, root_pid=foreign_pid
        )
        w_mac._sys_plat = "darwin"
        seen = []
        monkeypatch.setattr(
            res_mod,
            "_get_cpu_percent_darwin",
            lambda pid: (seen.append(pid) or 33.3),
        )
        assert w_mac._poll_cpu() == 33.3
        assert seen == [foreign_pid]

        # Windows: returns 0.0 and never falls through to wrapper os.times()
        w_win = ResourceWatcher(
            _FakeTracker(), interval_seconds=1.0, system_metrics=False, root_pid=foreign_pid
        )
        w_win._sys_plat = "win32"
        monkeypatch.setattr(
            os,
            "times",
            lambda: (_ for _ in ()).throw(AssertionError("os.times must not run for foreign pid")),
        )
        assert w_win._poll_cpu() == 0.0


class TestRecordRusageFloor:
    """Behavioral tests for ResourceWatcher.record_rusage_floor()."""

    def test_rusage_floor_before_and_after_stop_and_capture_state_invariant(self):
        # 1. Called BEFORE stop() on tree scope raises both process and tree peaks
        w_before = ResourceWatcher(
            _FakeTracker(),
            interval_seconds=1.0,
            scope="tree",
            system_metrics=False,
            root_pid=os.getpid() + 1,
        )
        w_before.record_rusage_floor(max_rss_bytes=4_000_000)
        assert w_before.peak_rss_bytes == 4_000_000
        assert w_before.peak_tree_rss_bytes == 4_000_000
        # Does not lower an already higher observed peak
        w_before.peak_rss_bytes = 9_000_000
        w_before.peak_tree_rss_bytes = 12_000_000
        w_before.record_rusage_floor(max_rss_bytes=5_000_000)
        assert w_before.peak_rss_bytes == 9_000_000
        assert w_before.peak_tree_rss_bytes == 12_000_000
        w_before.stop()
        assert w_before.to_manifest_dict()["capture_state"]["status"] == "complete"

        # 2. Called AFTER stop() when earlier polls all failed (-1) prevents "failed" status
        w_after = ResourceWatcher(
            _FakeTracker(),
            interval_seconds=0.05,
            max_failures=2,
            scope="tree",
            system_metrics=False,
            root_pid=os.getpid() + 2,
        )
        w_after._poll_rss = lambda: -1  # type: ignore[method-assign]
        w_after._poll_tree_rss = lambda: 0  # type: ignore[method-assign]
        w_after._poll_cpu = lambda: 0.0  # type: ignore[method-assign]
        w_after._poll_tree_cpu = lambda: 0.0  # type: ignore[method-assign]
        w_after._update_metrics()
        w_after._update_metrics()
        assert w_after._aborted_due_to_failures is True
        assert w_after._successful_samples == 0
        w_after.stop()
        assert w_after.to_manifest_dict()["capture_state"]["status"] == "failed"

        w_after.record_rusage_floor(max_rss_bytes=8_388_608)
        manifest_res = w_after.to_manifest_dict()
        assert manifest_res["peak_rss_bytes"] == 8_388_608
        assert manifest_res["peak_tree_rss_bytes"] == 8_388_608
        assert manifest_res["capture_state"]["status"] == "partial"

    def test_rusage_floor_ignores_invalid_values_and_respects_process_scope(self):
        w = ResourceWatcher(
            _FakeTracker(),
            interval_seconds=1.0,
            scope="process",
            system_metrics=False,
            root_pid=os.getpid() + 3,
        )
        for bad_val in (None, 0, -1024, True, False, 12.5, "4096"):
            w.record_rusage_floor(max_rss_bytes=bad_val)  # type: ignore[arg-type]
        assert w.peak_rss_bytes == 0
        assert w.peak_tree_rss_bytes == 0
        assert w._rusage_floor_recorded is False

        w.record_rusage_floor(max_rss_bytes=2_097_152)
        assert w.peak_rss_bytes == 2_097_152
        assert w.peak_tree_rss_bytes == 0
        assert w._rusage_floor_recorded is True


class TestGetProcIoPid:
    """Behavioral tests for system_metrics.get_proc_io(pid=...)."""

    def test_get_proc_io_real_linux_invalid_pid_and_explicit_path_precedence(
        self, monkeypatch, tmp_path
    ):
        # 1. Invalid PIDs always return None
        for bad_pid in (0, -1, True, False, "123"):
            assert sm_mod.get_proc_io(pid=bad_pid) is None  # type: ignore[arg-type]

        # 2. Real Linux /proc/<pid>/io read when available on this kernel
        if sys.platform.startswith("linux") and os.path.exists("/proc/self/io"):
            try:
                with open("/proc/self/io", "r", encoding="utf-8") as fh:
                    can_read = bool(fh.read())
            except OSError:
                can_read = False
            if can_read:
                data = sm_mod.get_proc_io(pid=os.getpid())
                assert data is not None
                assert "rchar" in data and "wchar" in data

        # 3. Explicit path takes precedence over pid (cross-platform with patched sys.platform)
        synthetic = tmp_path / "synthetic_io"
        synthetic.write_text(
            "rchar: 4096\nwchar: 1024\nread_bytes: 512\nwrite_bytes: 256\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(sm_mod.sys, "platform", "linux")
        assert sm_mod.get_proc_io(str(synthetic), pid=999999999) == {
            "rchar": 4096,
            "wchar": 1024,
            "read_bytes": 512,
            "write_bytes": 256,
        }


class TestParentRunIdGuardAndLinkage:
    """Behavioral subprocess tests for PUBRUN_PARENT_RUN_ID guard and parent_run_id linkage."""

    @pytest.mark.parametrize(
        "import_target",
        ["pubrun", "pubrun.auto", "pubrun.full", "pubrun.nopatch", "pubrun.noconsole"],
    )
    def test_parent_run_id_suppresses_auto_start_across_all_auto_modes(
        self, tmp_path, import_target
    ):
        script = (
            "import importlib, logging, sys\n"
            "logging.basicConfig(level=logging.INFO, stream=sys.stderr)\n"
            "mod = importlib.import_module(sys.argv[1])\n"
            "print('ACTIVE=' + str(mod.get_current_run() is not None))\n"
        )
        res = subprocess.run(
            [sys.executable, "-c", script, import_target],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(tmp_path),
            env=_clean_child_env(PUBRUN_PARENT_RUN_ID="parent99"),
        )
        assert res.returncode == 0, f"stderr={res.stderr}"
        assert "ACTIVE=False" in res.stdout
        runs_dir = tmp_path / "runs"
        assert not runs_dir.exists() or list(runs_dir.iterdir()) == []
        assert "'parent99'" in res.stderr
        assert "PUBRUN_ALLOW_NESTED=1" in res.stderr

    def test_parent_run_id_info_log_sanitizes_control_characters(self, tmp_path):
        script = (
            "import logging, sys\n"
            "logging.basicConfig(level=logging.INFO, stream=sys.stderr, format='LOG:%(message)s')\n"
            "import pubrun\n"
            "print('ACTIVE=' + str(pubrun.get_current_run() is not None))\n"
        )
        malicious_id = "outer1\nFAKE_LOG_LINE\r\x1b[31m"
        res = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(tmp_path),
            env=_clean_child_env(PUBRUN_PARENT_RUN_ID=malicious_id),
        )
        assert res.returncode == 0, f"stderr={res.stderr}"
        assert "ACTIVE=False" in res.stdout
        # Must not inject a bare line starting with FAKE_LOG_LINE or raw ANSI ESC
        assert not any(line.startswith("FAKE_LOG_LINE") for line in res.stderr.splitlines())
        assert "\x1b[" not in res.stderr
        assert repr(malicious_id) in res.stderr

    @pytest.mark.parametrize("nested_val", ["1", "true", "yes", "on"])
    def test_allow_nested_permits_auto_start_and_records_parent_run_id(
        self, tmp_path, nested_val
    ):
        jsonschema = pytest.importorskip("jsonschema")
        script = (
            "import pubrun\n"
            "run = pubrun.get_current_run()\n"
            "assert run is not None\n"
            "print(str(run.run_dir))\n"
            "pubrun.stop()\n"
        )
        res = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(tmp_path),
            env=_clean_child_env(
                PUBRUN_PARENT_RUN_ID="nestedparent1",
                PUBRUN_ALLOW_NESTED=nested_val,
            ),
        )
        assert res.returncode == 0, f"stderr={res.stderr}"
        run_dir = Path(res.stdout.strip().splitlines()[-1])
        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
        assert manifest["run"]["parent_run_id"] == "nestedparent1"
        schema = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
        jsonschema.validate(manifest, schema)

    def test_explicit_start_tracked_run_and_audit_run_record_parent_run_id(self, tmp_path):
        jsonschema = pytest.importorskip("jsonschema")
        script = (
            "import json, os, pathlib, pubrun\n"
            "# Auto-start must be suppressed\n"
            "assert pubrun.get_current_run() is None\n"
            "out_root = pathlib.Path(os.getcwd()) / 'explicit_runs'\n"
            "# 1. Explicit start(): lock file and manifest carry parent_run_id\n"
            "r1 = pubrun.start(output_dir=str(out_root))\n"
            "lock_data = json.loads((r1.run_dir / '.pubrun.lock').read_text(encoding='utf-8'))\n"
            "assert lock_data.get('parent_run_id') == 'explicitparent7'\n"
            "assert os.environ.get('PUBRUN_PARENT_RUN_ID') == 'explicitparent7'\n"
            "r1_dir = str(r1.run_dir)\n"
            "pubrun.stop()\n"
            "# 2. tracked_run()\n"
            "with pubrun.tracked_run(output_dir=str(out_root)) as ctx:\n"
            "    r2_dir = str(ctx.run_dir)\n"
            "# 3. @audit_run\n"
            "r3_holder = []\n"
            "@pubrun.audit_run(output_dir=str(out_root))\n"
            "def _work():\n"
            "    r3_holder.append(str(pubrun.get_current_run().run_dir))\n"
            "_work()\n"
            "assert os.environ.get('PUBRUN_PARENT_RUN_ID') == 'explicitparent7'\n"
            "print(json.dumps([r1_dir, r2_dir, r3_holder[0]]))\n"
        )
        res = subprocess.run(
            [sys.executable, "-c", script],
            capture_output=True,
            text=True,
            timeout=60,
            cwd=str(tmp_path),
            env=_clean_child_env(PUBRUN_PARENT_RUN_ID="explicitparent7"),
        )
        assert res.returncode == 0, f"stderr={res.stderr}"
        run_dirs = json.loads(res.stdout.strip().splitlines()[-1])
        assert len(run_dirs) == 3
        schema = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
        for rdir in run_dirs:
            manifest = json.loads((Path(rdir) / "manifest.json").read_text(encoding="utf-8"))
            assert manifest["run"]["parent_run_id"] == "explicitparent7"
            jsonschema.validate(manifest, schema)

    def test_ghost_mode_preserves_parent_run_id_without_mutating_environ(
        self, tmp_path, monkeypatch
    ):
        jsonschema = pytest.importorskip("jsonschema")
        from pubrun.tracker import Run

        monkeypatch.setenv("PUBRUN_PARENT_RUN_ID", "ghostparent42")
        orig_mkdir = Path.mkdir

        def _fail_run_mkdir(self, *args, **kwargs):
            if "pubrun-" in str(self):
                raise PermissionError("read-only")
            return orig_mkdir(self, *args, **kwargs)

        monkeypatch.setattr(Path, "mkdir", _fail_run_mkdir)
        ghost = Run(overrides={"core": {"output_dir": str(tmp_path / "ro_runs")}})
        try:
            assert ghost._outcome == "ghost"
            assert ghost.parent_run_id == "ghostparent42"
            manifest = ghost.to_manifest_dict()
            assert manifest["run"]["parent_run_id"] == "ghostparent42"
            assert os.environ.get("PUBRUN_PARENT_RUN_ID") == "ghostparent42"
            schema = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
            jsonschema.validate(manifest, schema)
        finally:
            ghost.stop()
