import sys
import time
import json
import pytest
from pubrun import start

def test_resources_watcher_threads(tmp_path, monkeypatch):
    monkeypatch.setattr("pathlib.Path.cwd", lambda: tmp_path)

    # Fast ticking to ensure the Thread successfully writes
    overrides = {
        "capture": {
            "resources": {"depth": "standard", "sample_interval_seconds": 0.05} # Fast 50ms tick
        },
        "events": {"enabled": True}
    }

    tracker = start(**overrides)

    # Poll until at least one tick has occurred (P3-T7: avoid fixed sleep)
    deadline = time.time() + 5.0  # generous 5s deadline
    while time.time() < deadline:
        if tracker.resource_watcher and tracker.resource_watcher.peak_rss_bytes > 0:
            break
        time.sleep(0.05)

    tracker.stop()

    # Verification
    manifest_path = tracker.run_dir / "manifest.json"
    assert manifest_path.exists()

    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    res = data.get("resources")
    assert res is not None
    assert "peak_rss_bytes" in res
    assert "end_rss_bytes" in res
    assert res["capture_state"]["status"] == "complete"
    # peak_rss_bytes is populated by the background sampler thread. On non-Windows
    # platforms polling is deterministic and must produce a positive int; only Windows
    # keeps the optional fallback where wmic/ctypes may be unavailable.
    if sys.platform != "win32":
        assert isinstance(res["peak_rss_bytes"], int) and res["peak_rss_bytes"] > 0
    elif res["peak_rss_bytes"] is not None:
        assert isinstance(res["peak_rss_bytes"], int) and res["peak_rss_bytes"] > 0

    # Ensure background thread streamed ticks (skip on Windows where
    # wmic is unavailable and the thread self-terminates with no samples)
    if sys.platform != "win32":
        events_path = tracker.run_dir / "events.jsonl"
        assert events_path.exists()

        lines = events_path.read_text("utf-8").strip().splitlines()
        # Find all emitted sample events
        samples = [json.loads(line) for line in lines if '"resource_sample"' in line]

        # At least initial tick and maybe one scheduled tick
        assert len(samples) >= 1
        assert "rss_bytes" in samples[0]["payload"]
        assert samples[0]["payload"]["rss_bytes"] >= 0


def test_resource_watcher_failure_threshold(tmp_path, monkeypatch):
    """ResourceWatcher stops itself after max_consecutive_failures."""
    from pubrun.capture.resources import ResourceWatcher
    from pubrun import start

    monkeypatch.setattr("pathlib.Path.cwd", lambda: tmp_path)

    tracker = start(capture={"resources": {"depth": "standard", "sample_interval_seconds": 0.02}})

    watcher = tracker.resource_watcher
    assert watcher is not None

    # Force _poll_rss to always return -1 (simulating an UNREADABLE poll, i.e.
    # a real error/timeout). A legitimate RSS of 0 no longer counts as a
    # failure, so only -1 triggers the self-abort. (IPD 20260705 EC-12.)
    monkeypatch.setattr(watcher, "_poll_rss", lambda: -1)

    # Poll until the watcher auto-stops (P3-T8: avoid fixed sleep)
    deadline = time.time() + 5.0
    while time.time() < deadline:
        if watcher._stop_event.is_set():
            break
        time.sleep(0.05)

    # The watcher should have auto-stopped itself
    assert watcher._stop_event.is_set()

    tracker.stop()


def test_resource_watcher_legit_zero_does_not_abort(monkeypatch):
    """A legitimate RSS reading of 0 must NOT count toward the failure
    threshold, so telemetry is not permanently disabled by transient zeros.
    (IPD 20260705 EC-12.)"""
    from pubrun.capture.resources import ResourceWatcher

    class FakeTracker:
        event_stream = None

    watcher = ResourceWatcher(FakeTracker(), interval_seconds=1, max_failures=3)
    # A readable poll that returns 0 (not the -1 unreadable sentinel).
    monkeypatch.setattr(watcher, "_poll_rss", lambda: 0)

    for _ in range(watcher.max_failures + 2):
        watcher._update_metrics()

    assert not watcher._stop_event.is_set()
    assert watcher._consecutive_failures == 0
    assert watcher.to_manifest_dict()["capture_state"]["status"] == "complete"


def test_resource_watcher_to_manifest_dict_zeros():
    """to_manifest_dict returns None for zero-value peaks."""
    from pubrun.capture.resources import ResourceWatcher

    class FakeTracker:
        event_stream = None

    watcher = ResourceWatcher(FakeTracker(), interval_seconds=1, max_failures=3)
    # Don't start the thread -- just test the dict builder
    result = watcher.to_manifest_dict()
    assert result["peak_rss_bytes"] is None
    assert result["end_rss_bytes"] is None
    assert result["peak_cpu_percent"] is None
    assert result["capture_state"]["status"] == "complete"


def test_resource_watcher_join(tmp_path, monkeypatch):
    """Verify that stop() calls join and the thread stops."""
    from pubrun import start

    monkeypatch.setattr("pathlib.Path.cwd", lambda: tmp_path)
    monkeypatch.setattr("pubrun.capture.resources._get_rss_windows", lambda: 1024 * 1024)

    tracker = start(capture={"resources": {"depth": "standard", "sample_interval_seconds": 0.05}})
    watcher = tracker.resource_watcher
    assert watcher is not None
    assert watcher.is_alive()

    tracker.stop()
    assert not watcher.is_alive()


def test_cpu_poll_excludes_reaped_children(monkeypatch):
    """CPU% for the main process must NOT jump when a batch of subprocesses is
    reaped (children_user/children_system spike). Regression for an observed
    5233% spike."""
    import os as _os
    from pubrun.capture.resources import ResourceWatcher

    class FakeTracker:
        event_stream = None

    w = ResourceWatcher(FakeTracker(), interval_seconds=1)

    # A namedtuple-like times() result. First poll seeds _last_times.
    class T:
        def __init__(self, user, system, cu, cs):
            self.user = user
            self.system = system
            self.children_user = cu
            self.children_system = cs

    clock = [1000.0]
    times = [T(1.0, 0.5, 0.0, 0.0)]
    monkeypatch.setattr("pubrun.capture.resources.time.perf_counter", lambda: clock[0])
    monkeypatch.setattr("pubrun.capture.resources.os.times", lambda: times[0])

    w._poll_cpu()  # seed

    # 1s later: main process barely moved, but 6000s of CHILD cpu was just reaped.
    clock[0] = 1001.0
    times[0] = T(1.05, 0.55, 6000.0, 0.0)
    cpu = w._poll_cpu()

    cores = _os.cpu_count() or 1
    # Main-process CPU should be ~10% (0.1s over 1s), definitely not thousands.
    assert cpu <= 100.0 * cores, f"cpu={cpu} exceeded {100.0*cores}"
    assert cpu < 100.0, f"cpu={cpu} should reflect only the main process, not reaped children"


def test_cpu_poll_clamped_to_cores(monkeypatch):
    """A pathological huge main-process delta is clamped to 100%*cores."""
    import os as _os
    from pubrun.capture.resources import ResourceWatcher

    class FakeTracker:
        event_stream = None

    w = ResourceWatcher(FakeTracker(), interval_seconds=1)

    class T:
        def __init__(self, user, system):
            self.user = user
            self.system = system
            self.children_user = 0.0
            self.children_system = 0.0

    clock = [0.0]
    times = [T(0.0, 0.0)]
    monkeypatch.setattr("pubrun.capture.resources.time.perf_counter", lambda: clock[0])
    monkeypatch.setattr("pubrun.capture.resources.os.times", lambda: times[0])
    w._poll_cpu()
    clock[0] = 0.001  # 1ms window
    times[0] = T(100.0, 0.0)  # absurd 100s of cpu in 1ms
    cpu = w._poll_cpu()
    assert cpu == 100.0 * (_os.cpu_count() or 1)


def test_resource_watcher_failed_manifest_state_when_no_successful_samples(monkeypatch):
    """When every sample fails until max_failures, capture_state reports failed."""
    from pubrun.capture.resources import ResourceWatcher

    class FakeTracker:
        event_stream = None

    watcher = ResourceWatcher(FakeTracker(), interval_seconds=1.0, max_failures=3, system_metrics=False)
    monkeypatch.setattr(watcher, "_poll_rss", lambda: -1)
    monkeypatch.setattr(watcher, "_poll_cpu", lambda: 0.0)

    for _ in range(watcher.max_failures):
        watcher._update_metrics()

    assert watcher._stop_event.is_set()
    manifest = watcher.to_manifest_dict()
    assert manifest["capture_state"] == {
        "status": "failed",
        "detail": "resource polling failed on every sample",
    }
    assert manifest["peak_rss_bytes"] is None
    assert manifest["end_rss_bytes"] is None


def test_resource_watcher_partial_manifest_state_after_successful_then_failures(monkeypatch):
    """When at least one sample succeeded before max_failures consecutive failures, capture_state reports partial."""
    from pubrun.capture.resources import ResourceWatcher

    class FakeTracker:
        event_stream = None

    watcher = ResourceWatcher(FakeTracker(), interval_seconds=1.0, max_failures=3, system_metrics=False)
    readings = iter([2 * 1024 * 1024, -1, -1, -1])
    monkeypatch.setattr(watcher, "_poll_rss", lambda: next(readings))
    monkeypatch.setattr(watcher, "_poll_cpu", lambda: 0.0)

    for _ in range(4):
        watcher._update_metrics()

    assert watcher._stop_event.is_set()
    manifest = watcher.to_manifest_dict()
    assert manifest["capture_state"] == {
        "status": "partial",
        "detail": "resource polling stopped after consecutive failures",
    }
    assert manifest["peak_rss_bytes"] == 2 * 1024 * 1024


def test_resource_watcher_stop_skips_final_poll_after_self_abort(monkeypatch):
    """A started watcher that self-aborts on consecutive failures skips the final poll on stop()."""
    from pubrun.capture.resources import ResourceWatcher

    class FakeTracker:
        event_stream = None

    watcher = ResourceWatcher(FakeTracker(), interval_seconds=0.05, max_failures=2, system_metrics=False)
    poll_calls = []

    def failing_poll() -> int:
        poll_calls.append(1)
        return -1

    monkeypatch.setattr(watcher, "_poll_rss", failing_poll)
    monkeypatch.setattr(watcher, "_poll_cpu", lambda: 0.0)

    watcher.start()
    try:
        assert watcher._stop_event.wait(timeout=5.0)
        watcher.join(timeout=5.0)
        assert not watcher.is_alive()
        assert len(poll_calls) == 2

        poll_calls.clear()
        watcher.stop()
        assert poll_calls == []
        manifest = watcher.to_manifest_dict()
        assert manifest["end_rss_bytes"] is None
        assert manifest["capture_state"] == {
            "status": "failed",
            "detail": "resource polling failed on every sample",
        }
    finally:
        watcher.stop()


def test_resource_watcher_stop_idempotent_double_stop_and_unstarted(monkeypatch):
    """stop() is idempotent on double-stop of a started watcher and on an unstarted watcher."""
    from pubrun.capture.resources import ResourceWatcher

    class FakeTracker:
        event_stream = None

    # 1. Unstarted watcher: stop() never polls and can be called twice safely.
    unstarted = ResourceWatcher(FakeTracker(), interval_seconds=1.0, max_failures=3, system_metrics=False)
    unstarted_calls = []
    monkeypatch.setattr(unstarted, "_poll_rss", lambda: (unstarted_calls.append(1) or 4096))
    unstarted.stop()
    unstarted.stop()
    assert unstarted_calls == []
    assert unstarted.to_manifest_dict()["end_rss_bytes"] is None

    # 2. Started watcher: second stop() performs no additional polling.
    started = ResourceWatcher(FakeTracker(), interval_seconds=0.05, max_failures=3, system_metrics=False)
    started_calls = []
    monkeypatch.setattr(started, "_poll_rss", lambda: (started_calls.append(1) or 8192))
    monkeypatch.setattr(started, "_poll_cpu", lambda: 0.0)
    started.start()
    try:
        deadline = time.time() + 5.0
        while time.time() < deadline and not started_calls:
            time.sleep(0.01)
        assert started_calls
        started.stop()
        count_after_first_stop = len(started_calls)
        started.stop()
        assert len(started_calls) == count_after_first_stop
        assert started.to_manifest_dict()["end_rss_bytes"] == 8192
    finally:
        started.stop()


def test_cpu_poll_clamps_negative_delta_to_zero(monkeypatch):
    """A negative os.times() CPU delta (counter wrap) clamps to 0.0."""
    from pubrun.capture.resources import ResourceWatcher

    class FakeTracker:
        event_stream = None

    watcher = ResourceWatcher(FakeTracker(), interval_seconds=1.0, system_metrics=False)

    class T:
        def __init__(self, user, system):
            self.user = user
            self.system = system
            self.children_user = 0.0
            self.children_system = 0.0

    clock = [100.0]
    times = [T(5.0, 2.0)]
    monkeypatch.setattr("pubrun.capture.resources.time.perf_counter", lambda: clock[0])
    monkeypatch.setattr("pubrun.capture.resources.os.times", lambda: times[0])

    watcher._poll_cpu()  # seed baseline
    clock[0] = 101.0
    times[0] = T(4.0, 1.0)  # negative user and system delta
    assert watcher._poll_cpu() == 0.0


def test_resource_subprocess_pollers_bypass_spy_and_fallback_when_unloaded(monkeypatch):
    """Darwin/Windows subprocess RSS pollers disable SubprocessSpy and survive _SYS_MODULES fallback."""
    import contextlib
    import os
    import subprocess
    import types
    from pubrun.capture import resources as R
    from pubrun.capture import subprocesses as subproc_mod

    depth = {"active": 0}
    orig_disable = subproc_mod.disable_spy

    @contextlib.contextmanager
    def _tracked_disable():
        depth["active"] += 1
        try:
            with orig_disable():
                yield
        finally:
            depth["active"] -= 1

    monkeypatch.setattr(subproc_mod, "disable_spy", _tracked_disable)

    my_pid = os.getpid()
    seen_disabled = []

    def _fake_check_output(cmd, **kwargs):
        seen_disabled.append(depth["active"])
        if cmd[0] == "ps" and "-eo" in cmd:
            return f"  PID  PPID   RSS\n{my_pid} 1 200\n999999 {my_pid} 300\n"
        if cmd[0] == "ps":
            return " 128 \n"
        if cmd[0] == "wmic":
            return "WorkingSetSize\n4096\n"
        raise AssertionError(f"unexpected cmd: {cmd}")

    monkeypatch.setattr(subprocess, "check_output", _fake_check_output)

    assert R._get_rss_darwin() == 128 * 1024
    assert R._get_tree_rss_darwin() == 500 * 1024
    monkeypatch.setattr(R.sys, "platform", "linux")  # force wmic fallback branch in _get_rss_windows
    assert R._get_rss_windows() == 4096
    assert seen_disabled == [1, 1, 1]
    assert depth["active"] == 0

    # Fallback to _SYS_MODULES when module-level sys lacks a modules attribute.
    monkeypatch.setattr(R, "sys", types.SimpleNamespace(platform="linux"))
    assert R._get_rss_darwin() == 128 * 1024
    assert R._get_tree_rss_darwin() == 500 * 1024
    assert R._get_rss_windows() == 4096
    assert seen_disabled == [1, 1, 1, 1, 1, 1]
    assert depth["active"] == 0


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux /proc tree polling only")
def test_linux_tree_sample_walks_children_once_and_matches_separate_helpers(monkeypatch):
    """E-05 (PERF-07): One scope='tree' sample walks /proc/<pid>/task/*/children once and matches separate helpers."""
    import builtins
    import io
    import os
    from pubrun.capture import resources as R

    root_pid = 42000
    child_a = 42001
    child_b = 42002
    grandchild = 42003
    page_size = 4096

    # Build a 4-node /proc tree with statm, stat, and task/*/children entries.
    stat_by_pid = {
        root_pid: (100, 10, 5),      # pages, utime, stime
        child_a: (200, 30, 10),
        child_b: (150, 20, 15),
        grandchild: (50, 40, 20),
    }
    children_by_pid = {
        root_pid: f"{child_a} {child_b}",
        child_a: f"{grandchild}",
        child_b: "",
        grandchild: "",
    }
    clock = [100.0]

    def _make_stat_line(pid: int, utime: int, stime: int) -> str:
        # Fields after '(comm)': state(0), ppid(1), ..., utime(11), stime(12)
        return f"{pid} (worker) S 1 1 1 0 -1 0 0 0 0 0 {utime} {stime} 0 0 20 0 1 0 100"

    proc_files = {}
    for p, (pages, ut, st) in stat_by_pid.items():
        proc_files[f"/proc/{p}/statm"] = f"{pages * 2} {pages} 0 0 0 0 0\n"
        proc_files[f"/proc/{p}/stat"] = _make_stat_line(p, ut, st) + "\n"
        proc_files[f"/proc/{p}/task/{p}/children"] = children_by_pid[p]

    children_reads = []
    sysconf_calls = []
    real_open = builtins.open
    real_listdir = os.listdir

    def _fake_listdir(path):
        p_str = str(path)
        for p in stat_by_pid:
            if p_str == f"/proc/{p}/task":
                return [str(p)]
        return real_listdir(path)

    def _fake_open(path, *args, **kwargs):
        p_str = str(path)
        if p_str in proc_files:
            if p_str.endswith("/children"):
                children_reads.append(p_str)
            return io.StringIO(proc_files[p_str])
        return real_open(path, *args, **kwargs)

    def _fake_sysconf(name: str) -> int:
        sysconf_calls.append(name)
        if name == "SC_PAGE_SIZE":
            return page_size
        if name == "SC_CLK_TCK":
            return 100
        return os.sysconf(name)

    monkeypatch.setattr(builtins, "open", _fake_open)
    monkeypatch.setattr(os, "listdir", _fake_listdir)
    monkeypatch.setattr(R, "_sysconf", _fake_sysconf)
    monkeypatch.setattr(R.time, "perf_counter", lambda: clock[0])

    # Baseline values from calling the two separate helpers directly.
    expected_rss = R._get_tree_rss_linux(pid=root_pid)
    expected_jiffies_1 = R._get_tree_cpu_jiffies_linux(pid=root_pid)
    assert expected_rss == (100 + 200 + 150 + 50) * page_size
    assert expected_jiffies_1 == (10 + 5) + (30 + 10) + (20 + 15) + (40 + 20)

    # _get_tree_rss_linux read SC_PAGE_SIZE once for all 4 PIDs, not 4 times.
    assert sysconf_calls.count("SC_PAGE_SIZE") == 1

    class FakeTracker:
        event_stream = None

    watcher = R.ResourceWatcher(
        FakeTracker(),
        interval_seconds=1.0,
        scope="tree",
        system_metrics=False,
        root_pid=root_pid,
    )
    monkeypatch.setattr(watcher, "_poll_rss", lambda: 100 * page_size)
    monkeypatch.setattr(watcher, "_poll_cpu", lambda: 0.0)

    # Sample 1: seeds tree CPU baseline; must walk each of the 4 PIDs' children file exactly once.
    children_reads.clear()
    sysconf_calls.clear()
    watcher._update_metrics()
    assert sorted(children_reads) == sorted(
        f"/proc/{p}/task/{p}/children" for p in stat_by_pid
    )
    assert len(children_reads) == len(stat_by_pid)
    assert sysconf_calls.count("SC_PAGE_SIZE") == 1
    assert watcher.peak_tree_rss_bytes == expected_rss
    assert watcher._last_tree_jiffies == expected_jiffies_1

    # Advance CPU jiffies by +100 ticks over 1.0 s -> 100.0% tree CPU.
    clock[0] = 101.0
    proc_files[f"/proc/{child_a}/stat"] = _make_stat_line(child_a, 130, 10) + "\n"
    expected_jiffies_2 = R._get_tree_cpu_jiffies_linux(pid=root_pid)
    assert expected_jiffies_2 == expected_jiffies_1 + 100

    # Sample 2: again walks children once and matches expected RSS and CPU%.
    children_reads.clear()
    watcher._update_metrics()
    assert len(children_reads) == len(stat_by_pid)
    assert watcher.peak_tree_rss_bytes == expected_rss
    assert watcher.peak_tree_cpu_percent == 100.0
    assert watcher._last_tree_jiffies == expected_jiffies_2

    # scope='process' performs zero children walks.
    proc_watcher = R.ResourceWatcher(
        FakeTracker(),
        interval_seconds=1.0,
        scope="process",
        system_metrics=False,
        root_pid=root_pid,
    )
    monkeypatch.setattr(proc_watcher, "_poll_rss", lambda: 100 * page_size)
    monkeypatch.setattr(proc_watcher, "_poll_cpu", lambda: 0.0)
    children_reads.clear()
    proc_watcher._update_metrics()
    assert children_reads == []
