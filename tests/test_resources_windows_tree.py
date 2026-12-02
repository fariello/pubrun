"""Unit tests for Windows Toolhelp32 process-tree helpers in pubrun.capture.resources."""
import ctypes
import json
import os
import sys
import threading
import time
import types
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import pytest

from pubrun.capture import resources

_SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "manifest.schema.json"


def _resources_subschema() -> Dict[str, Any]:
    """Return the resources_section subschema with top-level $defs attached."""
    schema = json.loads(_SCHEMA_PATH.read_text(encoding="utf-8"))
    defs = schema["$defs"]
    sub = dict(defs["resources_section"])
    sub["$defs"] = defs
    return sub


class _RecordingEventStream:
    """Minimal event stream stand-in that records emitted events."""

    def __init__(self) -> None:
        self.events: List[Tuple[str, Dict[str, Any]]] = []
        self._lock = threading.Lock()

    def emit(self, event_type: str, payload: Optional[Dict[str, Any]] = None) -> None:
        with self._lock:
            self.events.append((event_type, dict(payload or {})))


class _FakeTracker:
    """Minimal Run stand-in carrying a recording event stream."""

    def __init__(self) -> None:
        self.event_stream = _RecordingEventStream()


def _write_filetime(ft_ptr: Any, value_100ns: int) -> None:
    """Write a 64-bit 100 ns integer into a ctypes pointer to _FILETIME."""
    ft_ptr._obj.dwHighDateTime = (value_100ns >> 32) & 0xFFFFFFFF
    ft_ptr._obj.dwLowDateTime = value_100ns & 0xFFFFFFFF


def _make_fake_win32_api(
    processes: Dict[int, Tuple[int, int, int, int, int]],
    *,
    snapshot_entries: Optional[Sequence[Tuple[int, int]]] = None,
    snapshot_return: Any = None,
    use_snapshot_return: bool = False,
    first_returns_false: bool = False,
    next_raises: Optional[Exception] = None,
    limited_only_pids: Optional[Set[int]] = None,
    unopenable_pids: Optional[Set[int]] = None,
    times_fail_pids: Optional[Set[int]] = None,
    mem_fail_pids: Optional[Set[int]] = None,
) -> Tuple[types.SimpleNamespace, Dict[str, Any]]:
    """Build a fake Win32 function set backed by a process table.

    Each entry in ``processes`` maps ``pid`` to
    ``(ppid, creation_100ns, kernel_100ns, user_100ns, working_set)``.
    """
    entries: List[Tuple[int, int]] = (
        list(snapshot_entries)
        if snapshot_entries is not None
        else [(pid, row[0]) for pid, row in processes.items()]
    )
    limited_only = set(limited_only_pids or ())
    unopenable = set(unopenable_pids or ())
    times_fail = set(times_fail_pids or ())
    mem_fail = set(mem_fail_pids or ())

    state: Dict[str, Any] = {
        "next_handle": 1000,
        "opened_handles": [],
        "closed_handles": [],
        "snapshot_handles": {},
        "process_handles": {},
        "open_calls": [],
        "snapshot_calls": [],
    }

    def create_snapshot(flags: int, th32_pid: int) -> Any:
        state["snapshot_calls"].append((flags, th32_pid))
        if use_snapshot_return:
            return snapshot_return
        handle = state["next_handle"]
        state["next_handle"] += 1
        state["opened_handles"].append(handle)
        state["snapshot_handles"][handle] = {"index": 0}
        return handle

    def process32_first(snapshot_handle: int, entry_ptr: Any) -> int:
        assert entry_ptr._obj.dwSize == ctypes.sizeof(resources._PROCESSENTRY32W)
        snap = state["snapshot_handles"][snapshot_handle]
        if first_returns_false or not entries:
            return 0
        pid, ppid = entries[0]
        entry_ptr._obj.th32ProcessID = pid
        entry_ptr._obj.th32ParentProcessID = ppid
        snap["index"] = 1
        return 1

    def process32_next(snapshot_handle: int, entry_ptr: Any) -> int:
        assert entry_ptr._obj.dwSize == ctypes.sizeof(resources._PROCESSENTRY32W)
        snap = state["snapshot_handles"][snapshot_handle]
        if next_raises is not None:
            raise next_raises
        idx = snap["index"]
        if idx >= len(entries):
            return 0
        pid, ppid = entries[idx]
        entry_ptr._obj.th32ProcessID = pid
        entry_ptr._obj.th32ParentProcessID = ppid
        snap["index"] = idx + 1
        return 1

    def open_process(access: int, inherit: int, pid: int) -> int:
        state["open_calls"].append((access, inherit, pid))
        if pid in unopenable or pid not in processes:
            return 0
        if pid in limited_only and (access & resources._PROCESS_VM_READ):
            return 0
        handle = state["next_handle"]
        state["next_handle"] += 1
        state["opened_handles"].append(handle)
        state["process_handles"][handle] = pid
        return handle

    def close_handle(handle: int) -> int:
        state["closed_handles"].append(handle)
        return 1

    def get_process_times(
        handle: int,
        creation_ptr: Any,
        exit_ptr: Any,
        kernel_ptr: Any,
        user_ptr: Any,
    ) -> int:
        pid = state["process_handles"][handle]
        if pid in times_fail:
            return 0
        _, creation_100ns, kernel_100ns, user_100ns, _ = processes[pid]
        _write_filetime(creation_ptr, creation_100ns)
        _write_filetime(exit_ptr, 0)
        _write_filetime(kernel_ptr, kernel_100ns)
        _write_filetime(user_ptr, user_100ns)
        return 1

    def get_process_memory_info(handle: int, counters_ptr: Any, size: int) -> int:
        assert counters_ptr._obj.cb == ctypes.sizeof(resources._PROCESS_MEMORY_COUNTERS)
        assert size == counters_ptr._obj.cb
        pid = state["process_handles"][handle]
        if pid in mem_fail:
            return 0
        _, _, _, _, working_set = processes[pid]
        counters_ptr._obj.WorkingSetSize = working_set
        return 1

    api = types.SimpleNamespace(
        CreateToolhelp32Snapshot=create_snapshot,
        Process32FirstW=process32_first,
        Process32NextW=process32_next,
        OpenProcess=open_process,
        CloseHandle=close_handle,
        GetProcessTimes=get_process_times,
        GetProcessMemoryInfo=get_process_memory_info,
    )
    return api, state


class TestWin32StructuresAndLoader:
    """Tests for _PROCESSENTRY32W, _FILETIME, and _get_win32_tree_api."""

    def test_processentry32w_field_order_and_names(self) -> None:
        expected = [
            ("dwSize", ctypes.c_ulong),
            ("cntUsage", ctypes.c_ulong),
            ("th32ProcessID", ctypes.c_ulong),
            ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", ctypes.c_ulong),
            ("cntThreads", ctypes.c_ulong),
            ("th32ParentProcessID", ctypes.c_ulong),
            ("pcPriClassBase", ctypes.c_long),
            ("dwFlags", ctypes.c_ulong),
            ("szExeFile", ctypes.c_wchar * 260),
        ]
        assert list(resources._PROCESSENTRY32W._fields_) == expected
        entry = resources._PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        assert entry.dwSize == ctypes.sizeof(resources._PROCESSENTRY32W)

    @pytest.mark.skipif(
        sys.platform != "win32",
        reason="ctypes.c_ulong and ctypes.c_wchar widths differ on POSIX platforms",
    )
    def test_processentry32w_sizeof_windows(self) -> None:
        expected = 568 if ctypes.sizeof(ctypes.c_void_p) == 8 else 556
        assert ctypes.sizeof(resources._PROCESSENTRY32W) == expected

    def test_get_win32_tree_api_raises_attribute_error_without_windll(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(resources, "_WIN_TREE_API", None)
        monkeypatch.delattr(ctypes, "WinDLL", raising=False)
        with pytest.raises(AttributeError):
            resources._get_win32_tree_api()

    def test_filetime_to_int_combines_high_and_low_words(self) -> None:
        ft = resources._FILETIME()
        ft.dwHighDateTime = 0x01DB1234
        ft.dwLowDateTime = 0x56789ABC
        assert resources._filetime_to_int(ft) == ((0x01DB1234 << 32) | 0x56789ABC)

    def test_get_win32_tree_api_caches_and_falls_back_to_psapi(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        loaded: List[Tuple[str, bool]] = []
        include_k32_mem = {"value": True}

        class FakeFn:
            def __init__(self, name: str) -> None:
                self.name = name
                self.argtypes: Any = None
                self.restype: Any = None

        class FakeWinDLL:
            def __init__(self, name: str, use_last_error: bool = False) -> None:
                loaded.append((name, use_last_error))
                if name == "kernel32":
                    self.CreateToolhelp32Snapshot = FakeFn("CreateToolhelp32Snapshot")
                    self.Process32FirstW = FakeFn("Process32FirstW")
                    self.Process32NextW = FakeFn("Process32NextW")
                    self.OpenProcess = FakeFn("OpenProcess")
                    self.CloseHandle = FakeFn("CloseHandle")
                    self.GetProcessTimes = FakeFn("GetProcessTimes")
                    if include_k32_mem["value"]:
                        self.K32GetProcessMemoryInfo = FakeFn("K32GetProcessMemoryInfo")
                elif name == "psapi":
                    self.GetProcessMemoryInfo = FakeFn("psapi.GetProcessMemoryInfo")

        monkeypatch.setattr(resources, "_WIN_TREE_API", None)
        monkeypatch.setattr(ctypes, "WinDLL", FakeWinDLL, raising=False)

        api1 = resources._get_win32_tree_api()
        api2 = resources._get_win32_tree_api()
        assert api1 is api2
        assert loaded == [("kernel32", True)]
        assert api1.GetProcessMemoryInfo.name == "K32GetProcessMemoryInfo"
        assert api1.CreateToolhelp32Snapshot.argtypes == [ctypes.c_ulong, ctypes.c_ulong]
        assert api1.CreateToolhelp32Snapshot.restype is ctypes.c_void_p
        assert api1.Process32FirstW.restype is ctypes.c_int
        assert api1.Process32NextW.restype is ctypes.c_int
        assert api1.OpenProcess.argtypes == [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
        assert api1.OpenProcess.restype is ctypes.c_void_p
        assert api1.CloseHandle.argtypes == [ctypes.c_void_p]
        assert api1.CloseHandle.restype is ctypes.c_int
        assert len(api1.GetProcessTimes.argtypes) == 5
        assert api1.GetProcessTimes.restype is ctypes.c_int
        assert api1.GetProcessMemoryInfo.restype is ctypes.c_int

        # Fallback to psapi.GetProcessMemoryInfo when K32GetProcessMemoryInfo is absent
        loaded.clear()
        include_k32_mem["value"] = False
        monkeypatch.setattr(resources, "_WIN_TREE_API", None)
        api3 = resources._get_win32_tree_api()
        assert loaded == [("kernel32", True), ("psapi", True)]
        assert api3.GetProcessMemoryInfo.name == "psapi.GetProcessMemoryInfo"
        assert api3.GetProcessMemoryInfo.restype is ctypes.c_int


class TestWin32SnapshotChildren:
    """Tests for _win32_snapshot_children."""

    def test_win32_snapshot_children_builds_map_and_closes_once(self) -> None:
        fake, state = _make_fake_win32_api(
            {},
            snapshot_entries=[(10, 1), (20, 10), (30, 10), (40, 20)],
        )
        result = resources._win32_snapshot_children(fake)
        assert result == {1: [10], 10: [20, 30], 20: [40]}
        assert state["snapshot_calls"] == [(resources._TH32CS_SNAPPROCESS, 0)]
        assert len(state["opened_handles"]) == 1
        assert state["closed_handles"] == state["opened_handles"]

    @pytest.mark.parametrize(
        "bad_handle",
        [
            ctypes.c_void_p(-1).value,
            -1,
            0,
            None,
        ],
        ids=["INVALID_HANDLE_VALUE", "minus_one", "zero", "none"],
    )
    def test_win32_snapshot_children_invalid_handle_returns_none_without_closing(
        self, bad_handle: Any
    ) -> None:
        fake, state = _make_fake_win32_api(
            {},
            snapshot_return=bad_handle,
            use_snapshot_return=True,
        )
        assert resources._win32_snapshot_children(fake) is None
        assert state["closed_handles"] == []

    def test_win32_snapshot_children_false_process32first_returns_empty_map_and_closes_once(
        self,
    ) -> None:
        fake, state = _make_fake_win32_api(
            {},
            snapshot_entries=[(10, 1)],
            first_returns_false=True,
        )
        assert resources._win32_snapshot_children(fake) == {}
        assert len(state["opened_handles"]) == 1
        assert state["closed_handles"] == state["opened_handles"]

    def test_win32_snapshot_children_raising_process32next_returns_none_and_closes_once(
        self,
    ) -> None:
        fake, state = _make_fake_win32_api(
            {},
            snapshot_entries=[(10, 1), (20, 10)],
            next_raises=OSError("snapshot iteration failed"),
        )
        assert resources._win32_snapshot_children(fake) is None
        assert len(state["opened_handles"]) == 1
        assert state["closed_handles"] == state["opened_handles"]

    def test_win32_snapshot_children_skips_pid_zero_and_closes_once(self) -> None:
        fake, state = _make_fake_win32_api(
            {},
            snapshot_entries=[(0, 0), (4, 0), (100, 4)],
        )
        assert resources._win32_snapshot_children(fake) == {0: [4], 4: [100]}
        assert len(state["opened_handles"]) == 1
        assert state["closed_handles"] == state["opened_handles"]


class TestWin32ReadProcess:
    """Tests for _win32_read_process."""

    def test_win32_read_process_returns_triple_and_closes_once(self) -> None:
        creation = (0x01DB0000 << 32) | 0x00001000
        kernel = (0x00000001 << 32) | 0x00000010
        user = 5_000_000
        fake, state = _make_fake_win32_api(
            {100: (1, creation, kernel, user, 4096)},
        )
        result = resources._win32_read_process(fake, 100)
        assert result == (creation, kernel + user, 4096)
        assert len(state["opened_handles"]) == 1
        assert state["closed_handles"] == state["opened_handles"]
        assert state["open_calls"] == [
            (
                resources._PROCESS_QUERY_LIMITED_INFORMATION | resources._PROCESS_VM_READ,
                0,
                100,
            )
        ]

    def test_win32_read_process_fallback_to_limited_rights_and_closes_once(self) -> None:
        fake, state = _make_fake_win32_api(
            {100: (1, 1000, 200, 300, 8192)},
            limited_only_pids={100},
        )
        result = resources._win32_read_process(fake, 100)
        assert result == (1000, 500, 8192)
        assert state["open_calls"] == [
            (
                resources._PROCESS_QUERY_LIMITED_INFORMATION | resources._PROCESS_VM_READ,
                0,
                100,
            ),
            (resources._PROCESS_QUERY_LIMITED_INFORMATION, 0, 100),
        ]
        assert len(state["opened_handles"]) == 1
        assert state["closed_handles"] == state["opened_handles"]

    def test_win32_read_process_two_failed_opens_return_none_without_closing(self) -> None:
        fake, state = _make_fake_win32_api(
            {100: (1, 1000, 200, 300, 8192)},
            unopenable_pids={100},
        )
        assert resources._win32_read_process(fake, 100) is None
        assert len(state["open_calls"]) == 2
        assert state["closed_handles"] == []

    def test_win32_read_process_failed_get_process_times_returns_none_and_closes_once(
        self,
    ) -> None:
        fake, state = _make_fake_win32_api(
            {100: (1, 1000, 200, 300, 8192)},
            times_fail_pids={100},
        )
        assert resources._win32_read_process(fake, 100) is None
        assert len(state["opened_handles"]) == 1
        assert state["closed_handles"] == state["opened_handles"]

    def test_win32_read_process_failed_memory_read_returns_minus_one_rss_and_closes_once(
        self,
    ) -> None:
        fake, state = _make_fake_win32_api(
            {100: (1, 1000, 200, 300, 8192)},
            mem_fail_pids={100},
        )
        assert resources._win32_read_process(fake, 100) == (1000, 500, -1)
        assert len(state["opened_handles"]) == 1
        assert state["closed_handles"] == state["opened_handles"]

    @pytest.mark.parametrize("bad_pid", [0, -1, True, 2**32], ids=["zero", "neg", "bool", "overflow"])
    def test_win32_read_process_invalid_pid_returns_none_without_opening_or_closing(
        self, bad_pid: Any
    ) -> None:
        fake, state = _make_fake_win32_api({100: (1, 1000, 200, 300, 8192)})
        assert resources._win32_read_process(fake, bad_pid) is None
        assert state["open_calls"] == []
        assert state["closed_handles"] == []


class TestSampleTreeWindows:
    """Tests for _sample_tree_windows."""

    def test_sample_tree_windows_four_process_tree_sums(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        base = 0x01DB0000 << 32
        processes = {
            10: (1, base + 100, 1000, 2000, 10_000),
            20: (10, base + 200, 300, 400, 20_000),
            30: (10, base + 100, 500, 600, 30_000),  # equal creation time is accepted
            40: (20, base + 300, 700, 800, 40_000),
            99: (1, base + 50, 9999, 9999, 99_999),  # unrelated sibling
        }
        fake, state = _make_fake_win32_api(processes)
        monkeypatch.setattr(resources, "_get_win32_tree_api", lambda: fake)

        sample = resources._sample_tree_windows(10)
        assert sample == resources._WinTreeSample(
            pids=(10, 20, 30, 40),
            rss_bytes=100_000,
            cpu_100ns=6300,
        )
        assert state["closed_handles"] == state["opened_handles"]

    def test_sample_tree_windows_default_pid_uses_current_process(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        self_pid = os.getpid()
        child_pid = self_pid + 1
        fake, state = _make_fake_win32_api(
            {
                self_pid: (1, 500, 100, 200, 1024),
                child_pid: (self_pid, 600, 50, 50, 2048),
            }
        )
        monkeypatch.setattr(resources, "_get_win32_tree_api", lambda: fake)

        sample = resources._sample_tree_windows()
        assert sample == resources._WinTreeSample(
            pids=(self_pid, child_pid),
            rss_bytes=3072,
            cpu_100ns=400,
        )
        assert state["closed_handles"] == state["opened_handles"]

    def test_sample_tree_windows_excludes_reused_ppid_created_before_parent_and_descendants(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        processes = {
            10: (1, 1000, 100, 100, 5000),
            20: (10, 999, 200, 200, 6000),  # created before pid 10 -> stale reused PPID
            21: (20, 2000, 300, 300, 7000),  # descendant of rejected pid 20 -> also excluded
            30: (10, 1001, 400, 400, 8000),  # genuine child
        }
        fake, state = _make_fake_win32_api(processes)
        monkeypatch.setattr(resources, "_get_win32_tree_api", lambda: fake)

        sample = resources._sample_tree_windows(10)
        assert sample == resources._WinTreeSample(
            pids=(10, 30),
            rss_bytes=13_000,
            cpu_100ns=1000,
        )
        assert state["closed_handles"] == state["opened_handles"]

    def test_sample_tree_windows_excludes_unreadable_child(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        processes = {
            10: (1, 1000, 100, 100, 5000),
            20: (10, 1100, 200, 200, 6000),  # unreadable
            21: (20, 1200, 300, 300, 7000),  # child of unreadable -> not descended
            30: (10, 1150, 400, 400, 8000),  # readable
        }
        fake, state = _make_fake_win32_api(processes, unopenable_pids={20})
        monkeypatch.setattr(resources, "_get_win32_tree_api", lambda: fake)

        sample = resources._sample_tree_windows(10)
        assert sample == resources._WinTreeSample(
            pids=(10, 30),
            rss_bytes=13_000,
            cpu_100ns=1000,
        )
        assert state["closed_handles"] == state["opened_handles"]

    def test_sample_tree_windows_sums_cpu_when_member_memory_unreadable(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        processes = {
            10: (1, 1000, 100, 100, 5000),
            20: (10, 1100, 200, 300, 9999),
        }
        fake, state = _make_fake_win32_api(processes, mem_fail_pids={20})
        monkeypatch.setattr(resources, "_get_win32_tree_api", lambda: fake)

        sample = resources._sample_tree_windows(10)
        assert sample == resources._WinTreeSample(
            pids=(10, 20),
            rss_bytes=5000,
            cpu_100ns=700,
        )
        assert state["closed_handles"] == state["opened_handles"]

    def test_sample_tree_windows_terminates_on_cycle(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        processes = {
            10: (20, 1000, 100, 100, 5000),
            20: (10, 1000, 200, 200, 6000),
        }
        fake, state = _make_fake_win32_api(processes)
        monkeypatch.setattr(resources, "_get_win32_tree_api", lambda: fake)

        sample = resources._sample_tree_windows(10)
        assert sample == resources._WinTreeSample(
            pids=(10, 20),
            rss_bytes=11_000,
            cpu_100ns=600,
        )
        assert state["closed_handles"] == state["opened_handles"]

    def test_sample_tree_windows_unreadable_root_returns_none(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        fake, state = _make_fake_win32_api(
            {10: (1, 1000, 100, 100, 5000)},
            unopenable_pids={10},
        )
        monkeypatch.setattr(resources, "_get_win32_tree_api", lambda: fake)

        assert resources._sample_tree_windows(10) is None
        assert state["closed_handles"] == state["opened_handles"]

    def test_sample_tree_windows_failed_snapshot_returns_none(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        fake, state = _make_fake_win32_api(
            {10: (1, 1000, 100, 100, 5000)},
            snapshot_return=ctypes.c_void_p(-1).value,
            use_snapshot_return=True,
        )
        monkeypatch.setattr(resources, "_get_win32_tree_api", lambda: fake)

        assert resources._sample_tree_windows(10) is None
        assert state["closed_handles"] == []

    def test_sample_tree_windows_raising_loader_returns_none(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def _boom() -> Any:
            raise RuntimeError("loader boom")

        monkeypatch.setattr(resources, "_get_win32_tree_api", _boom)
        assert resources._sample_tree_windows(10) is None

    def test_sample_tree_windows_invalid_pid_returns_none(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        called = False

        def _should_not_call() -> Any:
            nonlocal called
            called = True
            raise AssertionError("loader should not be called for invalid pid")

        monkeypatch.setattr(resources, "_get_win32_tree_api", _should_not_call)
        assert resources._sample_tree_windows(-1) is None
        assert resources._sample_tree_windows(0) is None
        assert resources._sample_tree_windows(2**32) is None
        assert called is False

    @pytest.mark.skipif(
        sys.platform == "win32",
        reason="real Win32 loader succeeds on Windows",
    )
    def test_sample_tree_windows_real_loader_on_non_windows_returns_none(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(resources, "_WIN_TREE_API", None)
        assert resources._sample_tree_windows() is None


class TestWindowsTreeWatcher:
    """Tests for Windows tree RSS and CPU wiring in ResourceWatcher."""

    @staticmethod
    def _make_watcher(
        *,
        scope: str = "tree",
        interval_seconds: float = 0.05,
        root_pid: Optional[int] = None,
        plat: str = "win32",
    ) -> Tuple[resources.ResourceWatcher, _FakeTracker]:
        tracker = _FakeTracker()
        watcher = resources.ResourceWatcher(
            tracker,
            interval_seconds=interval_seconds,
            scope=scope,
            system_metrics=False,
            root_pid=root_pid,
        )
        watcher._sys_plat = plat
        return watcher, tracker

    def test_poll_tree_rss_returns_sample_value(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        calls: List[Optional[int]] = []

        def fake_sample(pid: Optional[int] = None) -> Optional[resources._WinTreeSample]:
            calls.append(pid)
            return resources._WinTreeSample(pids=(10, 20), rss_bytes=65_536, cpu_100ns=100)

        monkeypatch.setattr(resources, "_sample_tree_windows", fake_sample)
        watcher, _ = self._make_watcher(root_pid=10)
        assert watcher._poll_tree_rss() == 65_536
        assert calls == [10]

    def test_poll_tree_rss_returns_zero_on_none_sample(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        calls: List[Optional[int]] = []

        def fake_sample(pid: Optional[int] = None) -> Optional[resources._WinTreeSample]:
            calls.append(pid)
            return None

        monkeypatch.setattr(resources, "_sample_tree_windows", fake_sample)
        watcher, _ = self._make_watcher()
        assert watcher._poll_tree_rss() == 0
        assert calls == [None]
        assert watcher._poll_tree_rss(win_sample=None) == 0
        assert len(calls) == 1

    def test_poll_tree_rss_returns_zero_when_sampler_raises(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def boom(pid: Optional[int] = None) -> Optional[resources._WinTreeSample]:
            raise RuntimeError("snapshot failed")

        monkeypatch.setattr(resources, "_sample_tree_windows", boom)
        watcher, _ = self._make_watcher()
        assert watcher._poll_tree_rss() == 0

    @pytest.mark.parametrize("plat", ["freebsd", "aix"])
    def test_poll_tree_rss_returns_zero_on_other_non_windows_platforms(
        self, monkeypatch: pytest.MonkeyPatch, plat: str
    ) -> None:
        called = False

        def should_not_call(pid: Optional[int] = None) -> Optional[resources._WinTreeSample]:
            nonlocal called
            called = True
            return resources._WinTreeSample(pids=(1,), rss_bytes=1234, cpu_100ns=10)

        monkeypatch.setattr(resources, "_sample_tree_windows", should_not_call)
        watcher, _ = self._make_watcher(plat=plat)
        assert watcher._poll_tree_rss() == 0
        assert called is False

    def test_poll_tree_rss_darwin_preserves_darwin_helper_without_windows_sampler(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        win_called = False
        darwin_calls: List[Optional[int]] = []

        def should_not_call(pid: Optional[int] = None) -> Optional[resources._WinTreeSample]:
            nonlocal win_called
            win_called = True
            return resources._WinTreeSample(pids=(1,), rss_bytes=9999, cpu_100ns=10)

        def fake_darwin(pid: Optional[int] = None) -> int:
            darwin_calls.append(pid)
            return 8192

        monkeypatch.setattr(resources, "_sample_tree_windows", should_not_call)
        monkeypatch.setattr(resources, "_get_tree_rss_darwin", fake_darwin)
        watcher, _ = self._make_watcher(plat="darwin")
        assert watcher._poll_tree_rss() == 8192
        assert win_called is False
        assert darwin_calls == [None]

    @pytest.mark.parametrize("plat", ["darwin", "freebsd"])
    def test_poll_tree_cpu_returns_zero_on_non_windows_non_linux_platforms(
        self, monkeypatch: pytest.MonkeyPatch, plat: str
    ) -> None:
        called = False

        def should_not_call(pid: Optional[int] = None) -> Optional[resources._WinTreeSample]:
            nonlocal called
            called = True
            return resources._WinTreeSample(pids=(1,), rss_bytes=1234, cpu_100ns=10_000_000)

        monkeypatch.setattr(resources, "_sample_tree_windows", should_not_call)
        watcher, _ = self._make_watcher(plat=plat)
        assert watcher._poll_tree_cpu() == 0.0
        assert called is False

    def test_poll_tree_cpu_first_sample_zero_and_second_sample_200_percent_unclamped(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        samples = iter(
            [
                resources._WinTreeSample(pids=(10, 20), rss_bytes=4096, cpu_100ns=10_000_000),
                resources._WinTreeSample(pids=(10, 20), rss_bytes=4096, cpu_100ns=30_000_000),
            ]
        )
        clocks = iter([100.0, 101.0])
        monkeypatch.setattr(resources, "_sample_tree_windows", lambda pid=None: next(samples))
        monkeypatch.setattr(resources.time, "perf_counter", lambda: next(clocks))

        watcher, _ = self._make_watcher()
        assert watcher._poll_tree_cpu() == 0.0
        assert watcher._poll_tree_cpu() == 200.0

    def test_poll_tree_cpu_falling_total_gives_zero_and_becomes_new_baseline(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        samples = iter(
            [
                resources._WinTreeSample(pids=(10, 20), rss_bytes=4096, cpu_100ns=50_000_000),
                resources._WinTreeSample(pids=(10,), rss_bytes=2048, cpu_100ns=20_000_000),
                resources._WinTreeSample(pids=(10,), rss_bytes=2048, cpu_100ns=30_000_000),
            ]
        )
        clocks = iter([10.0, 11.0, 12.0])
        monkeypatch.setattr(resources, "_sample_tree_windows", lambda pid=None: next(samples))
        monkeypatch.setattr(resources.time, "perf_counter", lambda: next(clocks))

        watcher, _ = self._make_watcher()
        assert watcher._poll_tree_cpu() == 0.0
        assert watcher._poll_tree_cpu() == 0.0
        assert watcher._last_win_tree_cpu_100ns == 20_000_000
        assert watcher._last_tree_clock == 11.0
        # +10_000_000 (1.0 s CPU) over 1.0 s wall from the new lower baseline -> 100.0%
        assert watcher._poll_tree_cpu() == 100.0

    def test_poll_tree_cpu_none_sample_keeps_baseline_without_advancing_clock(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        samples: Sequence[Optional[resources._WinTreeSample]] = [
            resources._WinTreeSample(pids=(10,), rss_bytes=4096, cpu_100ns=10_000_000),
            None,
            resources._WinTreeSample(pids=(10,), rss_bytes=4096, cpu_100ns=-1),
            resources._WinTreeSample(pids=(10,), rss_bytes=4096, cpu_100ns=30_000_000),
        ]
        sample_iter = iter(samples)
        clock_calls = 0
        clocks = iter([10.0, 12.0])

        def fake_clock() -> float:
            nonlocal clock_calls
            clock_calls += 1
            return next(clocks)

        monkeypatch.setattr(resources, "_sample_tree_windows", lambda pid=None: next(sample_iter))
        monkeypatch.setattr(resources.time, "perf_counter", fake_clock)

        watcher, _ = self._make_watcher()
        assert watcher._poll_tree_cpu() == 0.0
        assert clock_calls == 1
        assert watcher._poll_tree_cpu() == 0.0
        assert clock_calls == 1
        assert watcher._last_win_tree_cpu_100ns == 10_000_000
        assert watcher._last_tree_clock == 10.0
        assert watcher._poll_tree_cpu() == 0.0
        assert clock_calls == 1
        assert watcher._last_win_tree_cpu_100ns == 10_000_000
        # +20_000_000 (2.0 s CPU) over 2.0 s wall against preserved baseline -> 100.0%
        assert watcher._poll_tree_cpu() == 100.0
        assert clock_calls == 2

    def test_poll_tree_cpu_returns_zero_when_sampler_raises_and_keeps_baseline(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        step = {"idx": 0}
        clocks = iter([10.0, 11.0])

        def fake_sample(pid: Optional[int] = None) -> Optional[resources._WinTreeSample]:
            idx = step["idx"]
            step["idx"] += 1
            if idx == 0:
                return resources._WinTreeSample(pids=(10,), rss_bytes=4096, cpu_100ns=10_000_000)
            if idx == 1:
                raise RuntimeError("cpu snapshot boom")
            return resources._WinTreeSample(pids=(10,), rss_bytes=4096, cpu_100ns=20_000_000)

        monkeypatch.setattr(resources, "_sample_tree_windows", fake_sample)
        monkeypatch.setattr(resources.time, "perf_counter", lambda: next(clocks))

        watcher, _ = self._make_watcher()
        assert watcher._poll_tree_cpu() == 0.0
        assert watcher._poll_tree_cpu() == 0.0
        assert watcher._last_win_tree_cpu_100ns == 10_000_000
        assert watcher._poll_tree_cpu() == 100.0

    @pytest.mark.parametrize("mode", ["success", "none", "raising"])
    def test_update_metrics_calls_windows_sampler_once_per_tree_sample(
        self, monkeypatch: pytest.MonkeyPatch, mode: str
    ) -> None:
        calls = 0

        def fake_sample(pid: Optional[int] = None) -> Optional[resources._WinTreeSample]:
            nonlocal calls
            calls += 1
            if mode == "none":
                return None
            if mode == "raising":
                raise RuntimeError("snapshot error")
            return resources._WinTreeSample(
                pids=(10, 20),
                rss_bytes=50_000,
                cpu_100ns=calls * 10_000_000,
            )

        now = {"t": 10.0}
        monkeypatch.setattr(resources, "_sample_tree_windows", fake_sample)
        monkeypatch.setattr(resources, "_get_rss_windows", lambda pid=None: 1024)
        monkeypatch.setattr(resources.time, "perf_counter", lambda: now["t"])

        watcher, _ = self._make_watcher(scope="tree")
        watcher._update_metrics()
        assert calls == 1
        now["t"] = 11.0
        watcher._update_metrics()
        assert calls == 2
        assert watcher._successful_samples == 2
        assert watcher._aborted_due_to_failures is False

    def test_update_metrics_calls_windows_sampler_zero_times_for_process_scope(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        calls = 0

        def fake_sample(pid: Optional[int] = None) -> Optional[resources._WinTreeSample]:
            nonlocal calls
            calls += 1
            return resources._WinTreeSample(pids=(10,), rss_bytes=50_000, cpu_100ns=10_000_000)

        monkeypatch.setattr(resources, "_sample_tree_windows", fake_sample)
        monkeypatch.setattr(resources, "_get_rss_windows", lambda pid=None: 1024)

        watcher, _ = self._make_watcher(scope="process")
        watcher._update_metrics()
        watcher._update_metrics()
        assert calls == 0
        assert watcher.peak_tree_rss_bytes == 0
        assert watcher.peak_tree_cpu_percent == 0.0

    def test_update_metrics_emits_tree_payload_and_tracks_peaks(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        samples = iter(
            [
                resources._WinTreeSample(pids=(10, 20), rss_bytes=90_000, cpu_100ns=10_000_000),
                resources._WinTreeSample(pids=(10, 20), rss_bytes=60_000, cpu_100ns=30_000_000),
            ]
        )
        calls = 0
        now = {"t": 100.0}

        def fake_sample(pid: Optional[int] = None) -> Optional[resources._WinTreeSample]:
            nonlocal calls
            calls += 1
            return next(samples)

        monkeypatch.setattr(resources, "_sample_tree_windows", fake_sample)
        monkeypatch.setattr(resources, "_get_rss_windows", lambda pid=None: 1024)
        monkeypatch.setattr(resources.time, "perf_counter", lambda: now["t"])

        watcher, tracker = self._make_watcher(scope="tree")
        watcher._update_metrics()
        now["t"] = 101.0
        watcher._update_metrics()

        assert calls == 2
        assert len(tracker.event_stream.events) == 2
        ev1_type, ev1_payload = tracker.event_stream.events[0]
        ev2_type, ev2_payload = tracker.event_stream.events[1]
        assert ev1_type == "resource_sample"
        assert ev2_type == "resource_sample"
        assert ev1_payload["tree_rss_bytes"] == 90_000
        assert "tree_cpu_percent" not in ev1_payload
        assert ev2_payload["tree_rss_bytes"] == 60_000
        assert ev2_payload["tree_cpu_percent"] == 200.0
        assert watcher.peak_tree_rss_bytes == 90_000
        assert watcher.peak_tree_cpu_percent == 200.0

    def test_start_stop_to_manifest_dict_validates_against_schema(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        jsonschema = pytest.importorskip("jsonschema")
        clock_lock = threading.Lock()
        clock_state = {"t": 100.0}
        sample_lock = threading.Lock()
        sample_state = {"n": 0}

        def fake_perf_counter() -> float:
            with clock_lock:
                clock_state["t"] += 0.5
                return clock_state["t"]

        def fake_sample(pid: Optional[int] = None) -> Optional[resources._WinTreeSample]:
            with sample_lock:
                sample_state["n"] += 1
                n = sample_state["n"]
            return resources._WinTreeSample(
                pids=(100, 101),
                rss_bytes=50_000 + n * 10_000,
                cpu_100ns=n * 10_000_000,
            )

        monkeypatch.setattr(resources, "_sample_tree_windows", fake_sample)
        monkeypatch.setattr(resources, "_get_rss_windows", lambda pid=None: 40_000)
        monkeypatch.setattr(resources.time, "perf_counter", fake_perf_counter)

        watcher, _ = self._make_watcher(scope="tree", interval_seconds=0.05)
        try:
            watcher.start()
            deadline = time.monotonic() + 5.0
            while (
                (watcher._successful_samples < 2 or watcher.peak_tree_cpu_percent <= 0.0)
                and time.monotonic() < deadline
            ):
                time.sleep(0.01)
            watcher.stop()
        finally:
            watcher.stop()

        manifest_res = watcher.to_manifest_dict()
        assert manifest_res["scope"] == "tree"
        assert manifest_res["peak_tree_rss_bytes"] is not None
        assert manifest_res["peak_tree_rss_bytes"] > 0
        assert manifest_res["end_tree_rss_bytes"] is not None
        assert manifest_res["end_tree_rss_bytes"] > 0
        assert manifest_res["peak_tree_cpu_percent"] is not None
        assert manifest_res["peak_tree_cpu_percent"] > 0
        assert manifest_res["capture_state"]["status"] == "complete"
        jsonschema.validate(manifest_res, _resources_subschema())

    def test_replaced_poll_tree_rss_lambda_is_called_and_recorded(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(resources, "_get_rss_windows", lambda pid=None: 1024)
        monkeypatch.setattr(
            resources,
            "_sample_tree_windows",
            lambda pid=None: resources._WinTreeSample(pids=(10,), rss_bytes=999, cpu_100ns=10_000_000),
        )
        watcher, tracker = self._make_watcher(scope="tree")
        monkeypatch.setattr(watcher, "_poll_tree_rss", lambda: 123)

        watcher._update_metrics()
        assert watcher.peak_tree_rss_bytes == 123
        assert tracker.event_stream.events[-1][1]["tree_rss_bytes"] == 123

    def test_replaced_poll_tree_cpu_lambda_is_called_and_recorded(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(resources, "_get_rss_windows", lambda pid=None: 1024)
        monkeypatch.setattr(
            resources,
            "_sample_tree_windows",
            lambda pid=None: resources._WinTreeSample(pids=(10,), rss_bytes=5555, cpu_100ns=10_000_000),
        )
        watcher, tracker = self._make_watcher(scope="tree")
        monkeypatch.setattr(watcher, "_poll_tree_cpu", lambda: 42.5)

        watcher._update_metrics()
        assert watcher.peak_tree_cpu_percent == 42.5
        assert watcher.peak_tree_rss_bytes == 5555
        assert tracker.event_stream.events[-1][1]["tree_cpu_percent"] == 42.5
