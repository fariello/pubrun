import contextlib
import ctypes
import logging
import math
import os
import sys
import threading
import time
from collections import deque
from typing import Any, Deque, Dict, List, NamedTuple, Optional, Sequence, Set, Tuple

from pubrun.capture.signals import finalization_lock, in_signal_finalization

logger = logging.getLogger("pubrun")

_SYS_MODULES = sys.modules


def _disable_spy_if_loaded() -> Any:
    """Return ``disable_spy()`` when ``pubrun.capture.subprocesses`` is loaded, else a no-op context."""
    modules = getattr(sys, "modules", _SYS_MODULES)
    spy_mod = modules.get("pubrun.capture.subprocesses") if modules is not None else None
    disable = getattr(spy_mod, "disable_spy", None)
    if callable(disable):
        return disable()
    return contextlib.nullcontext()


def _sysconf(name: str) -> int:
    """Return ``os.sysconf(name)``; raises ``AttributeError`` where ``os.sysconf`` is absent (Windows)."""
    return int(getattr(os, "sysconf")(name))


# _get_rss_windows uses GetProcessMemoryInfo through ctypes first and falls back to wmic.

# Per-poll timeout (seconds) for the macOS/Windows sampling subprocesses
# (ps/wmic). Bounds a hung tool so it cannot orphan the sampling thread.
# Overridable via [capture.resources].poll_timeout. (IPD 20260705 EC-11.)
_DEFAULT_POLL_TIMEOUT = 3.0
_poll_timeout = _DEFAULT_POLL_TIMEOUT

# Validation defaults and lower bound for ResourceWatcher polling intervals.
_DEFAULT_INTERVAL = 15.0
_MIN_INTERVAL = 0.05
_DEFAULT_MAX_FAILURES = 3

_MISSING = object()


class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    """Win32 PROCESS_MEMORY_COUNTERS defined once to avoid ctypes pointer-cache leaks."""

    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


class _PROCESSENTRY32W(ctypes.Structure):
    """Win32 PROCESSENTRY32W for Toolhelp32 process snapshots."""

    _fields_ = [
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


class _FILETIME(ctypes.Structure):
    """Win32 FILETIME structure in 100-nanosecond intervals."""

    _fields_ = [
        ("dwLowDateTime", ctypes.c_ulong),
        ("dwHighDateTime", ctypes.c_ulong),
    ]


def _filetime_to_int(ft: _FILETIME) -> int:
    """Convert a Win32 FILETIME structure to a 64-bit integer of 100 ns intervals."""
    return int((ft.dwHighDateTime << 32) | ft.dwLowDateTime)


_TH32CS_SNAPPROCESS = 0x00000002
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_PROCESS_VM_READ = 0x0010

_WIN_RSS_LOCK = threading.Lock()
_WIN_RSS_API: Optional[Tuple[Any, Any]] = None
_WIN_FOREIGN_RSS_API: Optional[Tuple[Any, Any, Any]] = None
_WIN_TREE_API: Optional[Any] = None


def _is_valid_pid(pid: Any, *, max_pid: Optional[int] = None) -> bool:
    """Return True if ``pid`` is a positive non-bool integer within optional bounds."""
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return False
    if max_pid is not None and pid > max_pid:
        return False
    return True


def _get_win32_rss_api() -> Tuple[Any, Any]:
    """Lazily initialize and cache private WinDLL handles for Windows RSS polling."""
    global _WIN_RSS_API
    cached = _WIN_RSS_API
    if cached is not None:
        return cached
    with _WIN_RSS_LOCK:
        cached = _WIN_RSS_API
        if cached is not None:
            return cached
        win_dll_cls = getattr(ctypes, "WinDLL", None)
        if win_dll_cls is None:
            raise AttributeError("ctypes.WinDLL is unavailable on this platform")
        kernel32 = win_dll_cls("kernel32", use_last_error=True)
        get_current_process = kernel32.GetCurrentProcess
        get_current_process.restype = ctypes.c_void_p

        get_mem_info = getattr(kernel32, "K32GetProcessMemoryInfo", None)
        if get_mem_info is None:
            psapi = win_dll_cls("psapi", use_last_error=True)
            get_mem_info = psapi.GetProcessMemoryInfo
        get_mem_info.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
            ctypes.c_ulong,
        ]
        get_mem_info.restype = ctypes.c_int

        _WIN_RSS_API = (get_current_process, get_mem_info)
        return _WIN_RSS_API


def _get_win32_foreign_rss_api() -> Tuple[Any, Any, Any]:
    """Lazily initialize and cache private WinDLL handles for foreign-PID Windows RSS polling."""
    global _WIN_FOREIGN_RSS_API
    cached = _WIN_FOREIGN_RSS_API
    if cached is not None:
        return cached
    with _WIN_RSS_LOCK:
        cached = _WIN_FOREIGN_RSS_API
        if cached is not None:
            return cached
        win_dll_cls = getattr(ctypes, "WinDLL", None)
        if win_dll_cls is None:
            raise AttributeError("ctypes.WinDLL is unavailable on this platform")
        kernel32 = win_dll_cls("kernel32", use_last_error=True)
        open_process = kernel32.OpenProcess
        open_process.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
        open_process.restype = ctypes.c_void_p

        close_handle = kernel32.CloseHandle
        close_handle.argtypes = [ctypes.c_void_p]
        close_handle.restype = ctypes.c_int

        get_mem_info = getattr(kernel32, "K32GetProcessMemoryInfo", None)
        if get_mem_info is None:
            psapi = win_dll_cls("psapi", use_last_error=True)
            get_mem_info = psapi.GetProcessMemoryInfo
        get_mem_info.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
            ctypes.c_ulong,
        ]
        get_mem_info.restype = ctypes.c_int

        _WIN_FOREIGN_RSS_API = (open_process, close_handle, get_mem_info)
        return _WIN_FOREIGN_RSS_API


def _get_win32_tree_api() -> Any:
    """Lazily initialize and cache private WinDLL handles for Windows tree sampling."""
    global _WIN_TREE_API
    cached = _WIN_TREE_API
    if cached is not None:
        return cached
    with _WIN_RSS_LOCK:
        cached = _WIN_TREE_API
        if cached is not None:
            return cached
        win_dll_cls = getattr(ctypes, "WinDLL", None)
        if win_dll_cls is None:
            raise AttributeError("ctypes.WinDLL is unavailable on this platform")
        import types

        kernel32 = win_dll_cls("kernel32", use_last_error=True)

        create_snapshot = kernel32.CreateToolhelp32Snapshot
        create_snapshot.argtypes = [ctypes.c_ulong, ctypes.c_ulong]
        create_snapshot.restype = ctypes.c_void_p

        process32_first = kernel32.Process32FirstW
        process32_first.argtypes = [ctypes.c_void_p, ctypes.POINTER(_PROCESSENTRY32W)]
        process32_first.restype = ctypes.c_int

        process32_next = kernel32.Process32NextW
        process32_next.argtypes = [ctypes.c_void_p, ctypes.POINTER(_PROCESSENTRY32W)]
        process32_next.restype = ctypes.c_int

        open_process = kernel32.OpenProcess
        open_process.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
        open_process.restype = ctypes.c_void_p

        close_handle = kernel32.CloseHandle
        close_handle.argtypes = [ctypes.c_void_p]
        close_handle.restype = ctypes.c_int

        get_process_times = kernel32.GetProcessTimes
        get_process_times.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(_FILETIME),
            ctypes.POINTER(_FILETIME),
            ctypes.POINTER(_FILETIME),
            ctypes.POINTER(_FILETIME),
        ]
        get_process_times.restype = ctypes.c_int

        get_mem_info = getattr(kernel32, "K32GetProcessMemoryInfo", None)
        if get_mem_info is None:
            psapi = win_dll_cls("psapi", use_last_error=True)
            get_mem_info = psapi.GetProcessMemoryInfo
        get_mem_info.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
            ctypes.c_ulong,
        ]
        get_mem_info.restype = ctypes.c_int

        _WIN_TREE_API = types.SimpleNamespace(
            CreateToolhelp32Snapshot=create_snapshot,
            Process32FirstW=process32_first,
            Process32NextW=process32_next,
            OpenProcess=open_process,
            CloseHandle=close_handle,
            GetProcessTimes=get_process_times,
            GetProcessMemoryInfo=get_mem_info,
        )
        return _WIN_TREE_API


def _win32_snapshot_children(api: Any) -> Optional[Dict[int, List[int]]]:
    """Read a Toolhelp32 process snapshot and return a parent-PID to child-PIDs map."""
    try:
        snapshot = api.CreateToolhelp32Snapshot(_TH32CS_SNAPPROCESS, 0)
        invalid_handle = ctypes.c_void_p(-1).value
        if not snapshot or snapshot == -1 or snapshot == invalid_handle:
            return None
        try:
            children_of: Dict[int, List[int]] = {}
            entry = _PROCESSENTRY32W()
            entry.dwSize = ctypes.sizeof(entry)
            ok = api.Process32FirstW(snapshot, ctypes.byref(entry))
            while ok:
                proc_pid = int(entry.th32ProcessID)
                if proc_pid != 0:
                    ppid = int(entry.th32ParentProcessID)
                    children_of.setdefault(ppid, []).append(proc_pid)
                ok = api.Process32NextW(snapshot, ctypes.byref(entry))
            return children_of
        finally:
            api.CloseHandle(snapshot)
    except Exception as e:
        logger.debug("pubrun failed Windows Toolhelp32 snapshot: %s", e)
        return None


def _win32_read_process(api: Any, pid: int) -> Optional[Tuple[int, int, int]]:
    """Read (creation_100ns, cpu_100ns, rss_bytes) for one Windows process, or None."""
    if not _is_valid_pid(pid, max_pid=0xFFFFFFFF):
        return None
    try:
        handle = api.OpenProcess(
            _PROCESS_QUERY_LIMITED_INFORMATION | _PROCESS_VM_READ, 0, pid
        )
        if not handle:
            handle = api.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, 0, pid)
        if not handle:
            return None
        try:
            creation = _FILETIME()
            exit_t = _FILETIME()
            kernel_t = _FILETIME()
            user_t = _FILETIME()
            if not api.GetProcessTimes(
                handle,
                ctypes.byref(creation),
                ctypes.byref(exit_t),
                ctypes.byref(kernel_t),
                ctypes.byref(user_t),
            ):
                return None
            creation_100ns = _filetime_to_int(creation)
            cpu_100ns = _filetime_to_int(kernel_t) + _filetime_to_int(user_t)

            counters = _PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(counters)
            if api.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
                rss_bytes = int(counters.WorkingSetSize)
            else:
                rss_bytes = -1
            return (creation_100ns, cpu_100ns, rss_bytes)
        finally:
            api.CloseHandle(handle)
    except Exception as e:
        logger.debug("pubrun failed Windows process read for pid %s: %s", pid, e)
        return None


class _WinTreeSample(NamedTuple):
    """Snapshot of a Windows process tree's member PIDs, RSS bytes, and CPU time."""

    pids: Tuple[int, ...]
    rss_bytes: int
    cpu_100ns: int


def _sample_tree_windows(pid: Optional[int] = None) -> Optional[_WinTreeSample]:
    """Walk a Windows process tree via Toolhelp32 and sum working set and CPU time."""
    if pid is not None and not _is_valid_pid(pid, max_pid=0xFFFFFFFF):
        return None
    root = os.getpid() if pid is None else pid
    try:
        api = _get_win32_tree_api()
    except Exception as e:
        logger.debug("pubrun failed to load Windows tree API: %s", e)
        return None
    try:
        children_of = _win32_snapshot_children(api)
        if children_of is None:
            return None
        root_info = _win32_read_process(api, root)
        if root_info is None:
            return None
        root_creation, root_cpu, root_rss = root_info
        pids: List[int] = [root]
        visited: Set[int] = {root}
        total_cpu = root_cpu
        total_rss = root_rss if root_rss >= 0 else 0
        queue: Deque[Tuple[int, int]] = deque([(root, root_creation)])
        while queue:
            member_pid, member_creation = queue.popleft()
            for candidate_pid in children_of.get(member_pid, ()):
                if candidate_pid in visited:
                    continue
                candidate_info = _win32_read_process(api, candidate_pid)
                if candidate_info is None:
                    continue
                cand_creation, cand_cpu, cand_rss = candidate_info
                if cand_creation < member_creation:
                    continue
                visited.add(candidate_pid)
                pids.append(candidate_pid)
                total_cpu += cand_cpu
                if cand_rss >= 0:
                    total_rss += cand_rss
                queue.append((candidate_pid, cand_creation))
        return _WinTreeSample(pids=tuple(pids), rss_bytes=total_rss, cpu_100ns=total_cpu)
    except Exception as e:
        logger.debug("pubrun failed Windows tree walk for pid %s: %s", root, e)
        return None


def set_poll_timeout(seconds: float) -> None:
    """Set the module-level subprocess poll timeout (seconds)."""
    global _poll_timeout
    if isinstance(seconds, bool):
        logger.warning(
            "pubrun: invalid poll_timeout %r; falling back to %s s",
            seconds,
            _DEFAULT_POLL_TIMEOUT,
        )
        _poll_timeout = _DEFAULT_POLL_TIMEOUT
        return
    try:
        val = float(seconds)
    except (TypeError, ValueError):
        logger.warning(
            "pubrun: invalid poll_timeout %r; falling back to %s s",
            seconds,
            _DEFAULT_POLL_TIMEOUT,
        )
        _poll_timeout = _DEFAULT_POLL_TIMEOUT
        return
    if not math.isfinite(val) or val <= 0:
        logger.warning(
            "pubrun: invalid poll_timeout %r; falling back to %s s",
            seconds,
            _DEFAULT_POLL_TIMEOUT,
        )
        _poll_timeout = _DEFAULT_POLL_TIMEOUT
        return
    _poll_timeout = val


def _get_rss_windows(pid: Optional[int] = None) -> int:
    if pid is not None and not _is_valid_pid(pid, max_pid=0xFFFFFFFF):
        return -1
    self_pid = os.getpid()
    target_pid = self_pid if pid is None else pid
    is_foreign = pid is not None and pid != self_pid

    # Primary path: Win32 GetProcessMemoryInfo via ctypes (in-process, no subprocess,
    # works on Windows Server 2025+ where wmic was removed).
    if sys.platform == "win32":
        if not is_foreign:
            try:
                windll: Any = getattr(ctypes, "windll", _MISSING)
                if windll is not _MISSING and not isinstance(windll, ctypes.LibraryLoader):
                    # Honor explicit test patches of ctypes.windll (fake namespace or None).
                    if windll is None:
                        raise RuntimeError("ctypes.windll disabled")
                    kernel32 = windll.kernel32
                    get_current_process = kernel32.GetCurrentProcess
                    get_current_process.restype = ctypes.c_void_p

                    get_mem_info = getattr(kernel32, "K32GetProcessMemoryInfo", None)
                    if get_mem_info is None:
                        get_mem_info = windll.psapi.GetProcessMemoryInfo
                    get_mem_info.argtypes = [
                        ctypes.c_void_p,
                        ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
                        ctypes.c_ulong,
                    ]
                    get_mem_info.restype = ctypes.c_int
                else:
                    get_current_process, get_mem_info = _get_win32_rss_api()

                counters = _PROCESS_MEMORY_COUNTERS()
                counters.cb = ctypes.sizeof(counters)
                if get_mem_info(get_current_process(), ctypes.byref(counters), counters.cb):
                    return int(counters.WorkingSetSize)
            except Exception as e:
                logger.debug(f"pubrun failed Windows ctypes RSS poll: {e}")
        else:
            try:
                windll = getattr(ctypes, "windll", _MISSING)
                if windll is not _MISSING and not isinstance(windll, ctypes.LibraryLoader):
                    if windll is None:
                        raise RuntimeError("ctypes.windll disabled")
                    kernel32 = windll.kernel32
                    open_process = kernel32.OpenProcess
                    open_process.argtypes = [ctypes.c_ulong, ctypes.c_int, ctypes.c_ulong]
                    open_process.restype = ctypes.c_void_p

                    close_handle = kernel32.CloseHandle
                    close_handle.argtypes = [ctypes.c_void_p]
                    close_handle.restype = ctypes.c_int

                    get_mem_info = getattr(kernel32, "K32GetProcessMemoryInfo", None)
                    if get_mem_info is None:
                        get_mem_info = windll.psapi.GetProcessMemoryInfo
                    get_mem_info.argtypes = [
                        ctypes.c_void_p,
                        ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
                        ctypes.c_ulong,
                    ]
                    get_mem_info.restype = ctypes.c_int
                else:
                    open_process, close_handle, get_mem_info = _get_win32_foreign_rss_api()

                PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
                PROCESS_VM_READ = 0x0010
                handle = open_process(
                    PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ,
                    0,
                    target_pid,
                )
                if not handle:
                    handle = open_process(
                        PROCESS_QUERY_LIMITED_INFORMATION,
                        0,
                        target_pid,
                    )
                if handle:
                    try:
                        counters = _PROCESS_MEMORY_COUNTERS()
                        counters.cb = ctypes.sizeof(counters)
                        if get_mem_info(handle, ctypes.byref(counters), counters.cb):
                            return int(counters.WorkingSetSize)
                    finally:
                        close_handle(handle)
            except Exception as e:
                logger.debug(f"pubrun failed Windows ctypes RSS poll for pid {target_pid}: {e}")

    # Fallback path: legacy wmic subprocess for older Windows environments.
    try:
        import subprocess
        with _disable_spy_if_loaded():
            out = subprocess.check_output(
                ["wmic", "process", "where", f"processid={target_pid}", "get", "WorkingSetSize"],
                text=True, stderr=subprocess.DEVNULL, timeout=_poll_timeout
            )
        lines = [l.strip() for l in out.splitlines() if l.strip()]
        if len(lines) >= 2 and lines[1].isdigit():
            return int(lines[1])
    except Exception as e:
        logger.debug(f"pubrun failed Windows RSS poll: {e}")
        return -1  # unreadable (distinct from a legitimate 0); see EC-12
    return -1


def _get_rss_linux(pid: Optional[int] = None) -> int:
    if pid is not None and not _is_valid_pid(pid):
        return -1
    target_pid = os.getpid() if pid is None else pid
    try:
        with open(f"/proc/{target_pid}/statm", "r", encoding="utf-8") as f:
            # Second column in statm is Resident Set Size in pages
            pages = int(f.read().split()[1])
            # SC_PAGE_SIZE maps to physical RAM bytes
            return pages * _sysconf("SC_PAGE_SIZE")
    except Exception as e:
        logger.debug(f"pubrun failed Linux RSS poll: {e}")
        return -1  # unreadable (distinct from a legitimate 0); see EC-12


def _get_rss_darwin(pid: Optional[int] = None) -> int:
    """Get current RSS on macOS via ps.

    Note: resource.getrusage(RUSAGE_SELF).ru_maxrss returns the PEAK RSS
    (high-water mark), not the current RSS. We use ps -o rss= for the
    actual current resident size. See BUG-01.
    """
    if pid is not None and not _is_valid_pid(pid):
        return -1
    target_pid = os.getpid() if pid is None else pid
    try:
        import subprocess
        with _disable_spy_if_loaded():
            out = subprocess.check_output(
                ['ps', '-o', 'rss=', '-p', str(target_pid)],
                text=True, stderr=subprocess.DEVNULL, timeout=_poll_timeout
            )
        return int(out.strip()) * 1024  # ps output is in KB
    except Exception as e:
        logger.debug(f"pubrun failed Mac RSS poll: {e}")
        return -1  # unreadable (distinct from a legitimate 0); see EC-12


def _get_cpu_percent_darwin(pid: int) -> float:
    """Return CPU% for one macOS process via ``ps -o %cpu= -p <pid>``."""
    if not _is_valid_pid(pid):
        return 0.0
    try:
        import subprocess
        with _disable_spy_if_loaded():
            out = subprocess.check_output(
                ["ps", "-o", "%cpu=", "-p", str(pid)],
                text=True,
                stderr=subprocess.DEVNULL,
                timeout=_poll_timeout,
                env={**os.environ, "LC_ALL": "C"},
            )
        raw = out.strip()
        if not raw:
            return 0.0
        cpu_pct = float(raw)
        if not math.isfinite(cpu_pct) or cpu_pct < 0.0:
            return 0.0
        ceiling = 100.0 * (os.cpu_count() or 1)
        if cpu_pct > ceiling:
            cpu_pct = ceiling
        return float(round(cpu_pct, 1))
    except Exception as e:
        logger.debug(f"pubrun failed Mac CPU poll for pid {pid}: {e}")
        return 0.0


def _get_linux_child_pids(pid: int) -> list:
    """Return the direct child PIDs of ``pid`` across ALL of its threads.

    ``/proc/<pid>/task/<tid>/children`` lists only the children forked by that one
    thread, so a child spawned from a worker thread is missing from the main
    thread's file. Unreadable entries are skipped.
    """
    children: list = []
    tids = [str(pid)]
    try:
        tids.extend(t for t in os.listdir(f'/proc/{pid}/task') if t != str(pid))
    except OSError:
        pass
    for tid in tids:
        try:
            with open(f'/proc/{pid}/task/{tid}/children', 'r') as f:
                children.extend(int(c) for c in f.read().split() if c)
        except (OSError, ValueError):
            continue
    return children


def _collect_linux_tree_pids(pid: Optional[int] = None) -> List[int]:
    """Collect the root PID and all descendant PIDs on Linux in one walk."""
    if pid is not None and not _is_valid_pid(pid):
        return []
    target_pid = os.getpid() if pid is None else pid
    collected: List[int] = []
    to_visit: List[int] = [target_pid]
    visited: Set[int] = set()
    while to_visit:
        p = to_visit.pop()
        if p in visited:
            continue
        visited.add(p)
        collected.append(p)
        to_visit.extend(_get_linux_child_pids(p))
    return collected


def _get_tree_rss_linux(
    pid: Optional[int] = None,
    *,
    tree_pids: Optional[Sequence[int]] = None,
) -> int:
    """Sum RSS across the process tree on Linux via /proc."""
    if pid is not None and not _is_valid_pid(pid):
        return 0
    try:
        page_size = _sysconf("SC_PAGE_SIZE")
        pids = _collect_linux_tree_pids(pid) if tree_pids is None else tree_pids
        total_rss = 0
        for p in pids:
            try:
                with open(f'/proc/{p}/statm', 'r') as f:
                    pages = int(f.read().split()[1])
                    total_rss += pages * page_size
            except (OSError, IndexError, ValueError):
                continue
        return total_rss
    except Exception as e:
        logger.debug(f"pubrun failed Linux tree RSS poll: {e}")
        return 0


_ORIG_GET_TREE_RSS_LINUX = _get_tree_rss_linux


def _get_tree_rss_darwin(pid: Optional[int] = None) -> int:
    """Sum RSS across the entire process tree on macOS.

    Uses a single `ps -eo pid,ppid,rss` call to get all processes, then
    walks the tree in Python to find all descendants. Always includes root
    PID RSS even if there are no children. (BUG2-01 + BUG2-06)
    """
    if pid is not None and not _is_valid_pid(pid):
        return 0
    try:
        import subprocess
        target_pid = os.getpid() if pid is None else pid

        # Single subprocess call: get pid, ppid, rss for ALL processes
        with _disable_spy_if_loaded():
            out = subprocess.check_output(
                ['ps', '-eo', 'pid,ppid,rss'],
                text=True, stderr=subprocess.DEVNULL, timeout=_poll_timeout
            )

        # Parse into {pid: (ppid, rss_kb)} map
        children_of: dict = {}  # ppid -> [pid, ...]
        rss_of: dict = {}       # pid -> rss_bytes
        for line in out.strip().split('\n')[1:]:  # skip header
            parts = line.split()
            if len(parts) < 3:
                continue
            try:
                proc_pid = int(parts[0])
                ppid = int(parts[1])
                rss_kb = int(parts[2])
                rss_of[proc_pid] = rss_kb * 1024
                children_of.setdefault(ppid, []).append(proc_pid)
            except (ValueError, IndexError):
                continue

        # Walk the tree from target_pid to collect all descendants
        total_rss = rss_of.get(target_pid, 0)
        to_visit = list(children_of.get(target_pid, []))
        visited = {target_pid}
        while to_visit:
            p = to_visit.pop()
            if p in visited:
                continue
            visited.add(p)
            total_rss += rss_of.get(p, 0)
            to_visit.extend(children_of.get(p, []))

        return total_rss
    except Exception as e:
        logger.debug(f"pubrun failed Mac tree RSS poll: {e}")
        # Graceful fallback: return at least root PID RSS (clamp the -1 unreadable
        # sentinel to 0, since the tree consumer only checks > 0).
        fallback = _get_rss_darwin() if pid is None else _get_rss_darwin(pid=pid)
        return max(0, fallback)


def _get_process_cpu_jiffies_linux(pid: int) -> int:
    """Read cumulative CPU time (utime+stime in clock ticks/jiffies) for one Linux PID."""
    if not _is_valid_pid(pid):
        return -1
    try:
        with open(f"/proc/{pid}/stat", "r", encoding="utf-8") as f:
            data = f.read()
        rparen = data.rfind(")")
        if rparen == -1:
            return -1
        fields = data[rparen + 2:].split()
        # After '(comm)' the fields are 0-indexed: state=0, ..., utime=11, stime=12
        utime = int(fields[11])
        stime = int(fields[12])
        return utime + stime
    except Exception as e:
        logger.debug(f"pubrun failed Linux process CPU poll for pid {pid}: {e}")
        return -1


def _get_tree_cpu_jiffies_linux(
    pid: Optional[int] = None,
    *,
    tree_pids: Optional[Sequence[int]] = None,
) -> int:
    """Sum CPU time (utime+stime, in clock ticks/jiffies) across the process tree on Linux.

    Reads fields 14 (utime) + 15 (stime) from /proc/<pid>/stat for root + all descendants.
    This is CUMULATIVE CPU TIME, not an instantaneous percentage — the watcher turns the
    delta between two samples into a percentage over the wall interval (the correct way to
    measure tree CPU; a sum of per-process instantaneous %% would be window-sensitive and
    can mislead). Returns total jiffies, or -1 if unreadable.
    """
    if pid is not None and not _is_valid_pid(pid):
        return -1
    try:
        pids = _collect_linux_tree_pids(pid) if tree_pids is None else tree_pids
        total = 0
        parsed_any = False
        for p in pids:
            try:
                with open(f'/proc/{p}/stat', 'r') as f:
                    # The comm field (2nd) may contain spaces/parens; split on the last ')'.
                    data = f.read()
                    rparen = data.rfind(')')
                    if rparen == -1:
                        continue
                    fields = data[rparen + 2:].split()
                    # After the '(comm)' the fields are 0-indexed: state=0, ... utime=11, stime=12
                    utime = int(fields[11])
                    stime = int(fields[12])
                    total += utime + stime
                    parsed_any = True
            except (OSError, IndexError, ValueError):
                continue
        return total if parsed_any else -1
    except Exception as e:
        logger.debug(f"pubrun failed Linux tree CPU poll: {e}")
        return -1


_ORIG_GET_TREE_CPU_JIFFIES_LINUX = _get_tree_cpu_jiffies_linux


class ResourceWatcher(threading.Thread):
    def __init__(self, run_tracker: Any, interval_seconds: float, max_failures: int = 3,
                 scope: str = "process", system_metrics: bool = True,
                 root_pid: Optional[int] = None):
        super().__init__(daemon=True)
        self.run_tracker = run_tracker

        if root_pid is None:
            self._root_pid: Optional[int] = None
        elif _is_valid_pid(root_pid):
            self._root_pid = root_pid
        else:
            logger.warning(
                "pubrun: invalid root_pid %r; falling back to current process",
                root_pid,
            )
            self._root_pid = None

        if isinstance(interval_seconds, bool):
            logger.warning(
                "pubrun: invalid sample_interval_seconds %r; falling back to %s s",
                interval_seconds,
                _DEFAULT_INTERVAL,
            )
            interval_val = _DEFAULT_INTERVAL
        else:
            try:
                interval_val = float(interval_seconds)
            except (TypeError, ValueError):
                logger.warning(
                    "pubrun: invalid sample_interval_seconds %r; falling back to %s s",
                    interval_seconds,
                    _DEFAULT_INTERVAL,
                )
                interval_val = _DEFAULT_INTERVAL
            else:
                if not math.isfinite(interval_val):
                    logger.warning(
                        "pubrun: non-finite sample_interval_seconds %r; falling back to %s s",
                        interval_seconds,
                        _DEFAULT_INTERVAL,
                    )
                    interval_val = _DEFAULT_INTERVAL
                elif interval_val < _MIN_INTERVAL:
                    logger.warning(
                        "pubrun: sample_interval_seconds %r below minimum %s s; clamping to %s s",
                        interval_seconds,
                        _MIN_INTERVAL,
                        _MIN_INTERVAL,
                    )
                    interval_val = _MIN_INTERVAL
        self.interval = interval_val

        if (
            isinstance(max_failures, bool)
            or not isinstance(max_failures, int)
            or max_failures < 1
        ):
            logger.warning(
                "pubrun: invalid max_consecutive_failures %r; falling back to %s",
                max_failures,
                _DEFAULT_MAX_FAILURES,
            )
            self.max_failures = _DEFAULT_MAX_FAILURES
        else:
            self.max_failures = max_failures
        self._scope = scope
        self._system_metrics = system_metrics
        self._stop_event = threading.Event()
        self._lock = threading.Lock()

        self.peak_rss_bytes = 0
        self.end_rss_bytes = 0
        self.peak_cpu_percent = 0.0
        # Tree-level metrics (only populated when scope="tree")
        self.peak_tree_rss_bytes = 0
        self.end_tree_rss_bytes = 0
        self.peak_tree_cpu_percent = 0.0
        self._last_times: Optional[Any] = None
        self._last_clock: Optional[float] = None
        self._last_proc_jiffies: Optional[int] = None
        self._last_win_cpu_100ns: Optional[int] = None
        self._last_proc_clock: Optional[float] = None
        # Tree CPU is computed from the delta of summed CPU time (jiffies on Linux,
        # 100 ns intervals on Windows) over the wall interval, not a sum of
        # per-process instantaneous cpu_percent.
        self._last_tree_jiffies: Optional[int] = None
        self._last_win_tree_cpu_100ns: Optional[int] = None
        self._last_tree_clock: Optional[float] = None
        self._clk_tck = 0
        try:
            self._clk_tck = _sysconf("SC_CLK_TCK")
        except (ValueError, OSError, AttributeError):
            self._clk_tck = 0
        self._sys_plat = sys.platform
        self._consecutive_failures = 0
        self._aborted_due_to_failures = False
        self._successful_samples = 0
        self._rusage_floor_recorded = False
        self._stopped = False

        # System-wide dynamic metrics (available RAM, load average, node iowait).
        # We track the "worst" observed point (min available RAM, max load) plus the
        # start and last samples, mirroring the peak/end shape used for RSS/CPU.
        self._sysmem_start: Optional[Dict[str, int]] = None
        self._sysmem_last: Optional[Dict[str, int]] = None
        self._sysmem_min_available: Optional[Dict[str, int]] = None  # tuple carrying the sample at min available
        self._load_start: Optional[Dict[str, float]] = None
        self._load_last: Optional[Dict[str, float]] = None
        self._load_max_1min: Optional[float] = None
        self._iowait_prev_raw: Optional[Tuple[int, int]] = None       # last /proc/stat (iowait, total) sample
        self._iowait_pct_last: Optional[float] = None
        self._iowait_pct_max: Optional[float] = None
        self._proc_io_start: Optional[Dict[str, int]] = None          # /proc/self/io cumulative counters at start
        self._proc_io_last: Optional[Dict[str, int]] = None
        if self._system_metrics:
            self._capture_system_start()


    def _poll_rss(self) -> int:
        """Return current RSS in bytes, or -1 if the reading was unreadable
        (error/timeout/unsupported platform). A return of 0 means a genuine
        zero, which must NOT count as a failure. (IPD 20260705 EC-12.)"""
        if self._sys_plat == "win32":
            return (
                _get_rss_windows()
                if self._root_pid is None
                else _get_rss_windows(pid=self._root_pid)
            )
        elif self._sys_plat.startswith("linux"):
            return (
                _get_rss_linux()
                if self._root_pid is None
                else _get_rss_linux(pid=self._root_pid)
            )
        elif self._sys_plat == "darwin":
            return (
                _get_rss_darwin()
                if self._root_pid is None
                else _get_rss_darwin(pid=self._root_pid)
            )
        return -1

    def run(self) -> None:
        """Background polling loop. Samples immediately, then at each interval."""
        # Check instantly so we don't skip short runs
        self._update_metrics()

        while not self._stop_event.wait(timeout=self.interval):
            self._update_metrics()

    def _poll_cpu(self) -> float:
        """CPU% for the MAIN process over the last interval.

        Uses only the process's own user+system time — NOT children_user/
        children_system. Reaped children's cumulative CPU lands in the
        children_* counters all at once when a batch of subprocesses exits, which
        over a short interval produced absurd spikes (e.g. 5000%+) for a
        mostly-idle orchestrator. Child CPU belongs to the "tree" scope metric,
        not the main-process CPU%. Result is clamped to a sane ceiling
        (100% * logical cores) as defense-in-depth against clock/counter jitter.
        """
        if self._root_pid is not None and self._root_pid != os.getpid():
            if self._sys_plat.startswith("linux"):
                if not self._clk_tck:
                    return 0.0
                try:
                    jiffies = _get_process_cpu_jiffies_linux(self._root_pid)
                    clock = time.perf_counter()
                    cpu_pct = 0.0
                    if (
                        jiffies >= 0
                        and self._last_proc_jiffies is not None
                        and self._last_proc_clock is not None
                    ):
                        jiffy_delta = jiffies - self._last_proc_jiffies
                        wall_delta = clock - self._last_proc_clock
                        if wall_delta > 0 and jiffy_delta > 0:
                            cpu_seconds = jiffy_delta / self._clk_tck
                            cpu_pct = (cpu_seconds / wall_delta) * 100.0
                    if jiffies >= 0:
                        self._last_proc_jiffies = jiffies
                        self._last_proc_clock = clock
                    if cpu_pct < 0.0:
                        cpu_pct = 0.0
                    ceiling = 100.0 * (os.cpu_count() or 1)
                    if cpu_pct > ceiling:
                        cpu_pct = ceiling
                    return float(round(cpu_pct, 1))
                except Exception as e:
                    logger.debug(f"pubrun failed target process CPU poll: {e}")
                    return 0.0
            if self._sys_plat == "darwin":
                return _get_cpu_percent_darwin(self._root_pid)
            if self._sys_plat == "win32":
                if not _is_valid_pid(self._root_pid, max_pid=0xFFFFFFFF):
                    return 0.0
                try:
                    import ctypes.wintypes
                    from pubrun.capture.liveness import _get_win_kernel32

                    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
                    kernel32 = _get_win_kernel32()
                    handle = kernel32.OpenProcess(
                        PROCESS_QUERY_LIMITED_INFORMATION, False, self._root_pid
                    )
                    if not handle:
                        return 0.0
                    try:
                        creation = ctypes.wintypes.FILETIME()
                        exit_t = ctypes.wintypes.FILETIME()
                        kernel_t = ctypes.wintypes.FILETIME()
                        user_t = ctypes.wintypes.FILETIME()
                        if not kernel32.GetProcessTimes(
                            handle,
                            ctypes.byref(creation),
                            ctypes.byref(exit_t),
                            ctypes.byref(kernel_t),
                            ctypes.byref(user_t),
                        ):
                            return 0.0
                        kernel_100ns = (
                            (kernel_t.dwHighDateTime << 32) | kernel_t.dwLowDateTime
                        )
                        user_100ns = (
                            (user_t.dwHighDateTime << 32) | user_t.dwLowDateTime
                        )
                        total_cpu_100ns = kernel_100ns + user_100ns
                    finally:
                        kernel32.CloseHandle(handle)
                    clock = time.perf_counter()
                    cpu_pct = 0.0
                    if (
                        self._last_win_cpu_100ns is not None
                        and self._last_proc_clock is not None
                    ):
                        cpu_delta_100ns = total_cpu_100ns - self._last_win_cpu_100ns
                        wall_delta = clock - self._last_proc_clock
                        if wall_delta > 0 and cpu_delta_100ns > 0:
                            cpu_delta_seconds = cpu_delta_100ns / 10_000_000.0
                            cpu_pct = (cpu_delta_seconds / wall_delta) * 100.0
                    self._last_win_cpu_100ns = total_cpu_100ns
                    self._last_proc_clock = clock
                    if cpu_pct < 0.0:
                        cpu_pct = 0.0
                    ceiling = 100.0 * (os.cpu_count() or 1)
                    if cpu_pct > ceiling:
                        cpu_pct = ceiling
                    return float(round(cpu_pct, 1))
                except Exception as e:
                    logger.debug(
                        f"pubrun failed Windows target process CPU poll: {e}"
                    )
                    return 0.0
            return 0.0

        try:
            current_times = os.times()
            current_clock = time.perf_counter()
            cpu_pct = 0.0

            if self._last_times is not None and self._last_clock is not None:
                user_delta = current_times.user - self._last_times.user
                sys_delta = current_times.system - self._last_times.system
                wall_delta = current_clock - self._last_clock

                if wall_delta > 0:
                    cpu_pct = ((user_delta + sys_delta) / wall_delta) * 100.0

            self._last_times = current_times
            self._last_clock = current_clock

            # Clamp: negative (counter wrap) -> 0; cap at 100% per logical core.
            if cpu_pct < 0:
                cpu_pct = 0.0
            cores = os.cpu_count() or 1
            ceiling = 100.0 * cores
            if cpu_pct > ceiling:
                cpu_pct = ceiling
            return float(round(cpu_pct, 1))
        except Exception as e:
            logger.debug(f"pubrun failed CPU poll: {e}")
            return 0.0

    def _poll_tree_rss(
        self,
        *,
        tree_pids: Optional[Sequence[int]] = None,
        win_sample: Any = _MISSING,
    ) -> int:
        """Poll the total RSS across the process tree."""
        if self._sys_plat.startswith("linux"):
            if tree_pids is not None and _get_tree_rss_linux is _ORIG_GET_TREE_RSS_LINUX:
                return (
                    _get_tree_rss_linux(tree_pids=tree_pids)
                    if self._root_pid is None
                    else _get_tree_rss_linux(pid=self._root_pid, tree_pids=tree_pids)
                )
            return (
                _get_tree_rss_linux()
                if self._root_pid is None
                else _get_tree_rss_linux(pid=self._root_pid)
            )
        elif self._sys_plat == "darwin":
            return (
                _get_tree_rss_darwin()
                if self._root_pid is None
                else _get_tree_rss_darwin(pid=self._root_pid)
            )
        elif self._sys_plat == "win32":
            try:
                sample = (
                    _sample_tree_windows(self._root_pid)
                    if win_sample is _MISSING
                    else win_sample
                )
                if sample is None:
                    return 0
                return max(0, int(sample.rss_bytes))
            except Exception as e:
                logger.debug(f"pubrun failed Windows tree RSS poll: {e}")
                return 0
        return 0

    def _poll_tree_cpu(
        self,
        *,
        tree_pids: Optional[Sequence[int]] = None,
        win_sample: Any = _MISSING,
    ) -> float:
        """Tree CPU% over the last interval, from the delta of summed CPU time across the tree.

        Measured on Linux (from /proc jiffies via _get_tree_cpu_jiffies_linux) and Windows
        (from 100 ns GetProcessTimes intervals via _sample_tree_windows). Stays unmeasured
        (0.0) on macOS and other platforms, on the first sample, or when unreadable. May
        exceed 100% on multi-core systems ("% of one core") and is not clamped. Negative
        deltas (when a child exits between samples) are floored at 0.0.
        """
        if self._sys_plat == "win32":
            try:
                sample = (
                    _sample_tree_windows(self._root_pid)
                    if win_sample is _MISSING
                    else win_sample
                )
                if sample is None:
                    return 0.0
                cpu_100ns = int(sample.cpu_100ns)
                if cpu_100ns < 0:
                    return 0.0
                clock = time.perf_counter()
                pct = 0.0
                if (
                    self._last_win_tree_cpu_100ns is not None
                    and self._last_tree_clock is not None
                ):
                    delta_100ns = cpu_100ns - self._last_win_tree_cpu_100ns
                    wall_delta = clock - self._last_tree_clock
                    if wall_delta > 0 and delta_100ns > 0:
                        pct = (delta_100ns / 10_000_000.0) / wall_delta * 100.0
                self._last_win_tree_cpu_100ns = cpu_100ns
                self._last_tree_clock = clock
                return float(round(max(0.0, pct), 1))
            except Exception as e:
                logger.debug(f"pubrun failed Windows tree CPU poll: {e}")
                return 0.0
        if not self._sys_plat.startswith("linux") or not self._clk_tck:
            return 0.0
        try:
            if (
                tree_pids is not None
                and _get_tree_cpu_jiffies_linux is _ORIG_GET_TREE_CPU_JIFFIES_LINUX
            ):
                jiffies = (
                    _get_tree_cpu_jiffies_linux(tree_pids=tree_pids)
                    if self._root_pid is None
                    else _get_tree_cpu_jiffies_linux(
                        pid=self._root_pid, tree_pids=tree_pids
                    )
                )
            else:
                jiffies = (
                    _get_tree_cpu_jiffies_linux()
                    if self._root_pid is None
                    else _get_tree_cpu_jiffies_linux(pid=self._root_pid)
                )
            clock = time.perf_counter()
            pct = 0.0
            if jiffies >= 0 and self._last_tree_jiffies is not None and self._last_tree_clock is not None:
                jiffy_delta = jiffies - self._last_tree_jiffies
                wall_delta = clock - self._last_tree_clock
                if wall_delta > 0 and jiffy_delta > 0:
                    cpu_seconds = jiffy_delta / self._clk_tck
                    pct = (cpu_seconds / wall_delta) * 100.0
            if jiffies >= 0:
                self._last_tree_jiffies = jiffies
                self._last_tree_clock = clock
            return float(round(max(0.0, pct), 1))
        except Exception as e:
            logger.debug(f"pubrun failed tree CPU poll: {e}")
            return 0.0

    def _capture_system_start(self) -> None:
        """Snapshot system memory / load / iowait baseline at watcher construction."""
        try:
            from pubrun.capture import system_metrics as _sm
            self._sysmem_start = _sm.get_system_memory()
            self._load_start = _sm.get_load_average()
            self._iowait_prev_raw = _sm.read_proc_stat_cpu_times()
            self._proc_io_start = (
                _sm.get_proc_io()
                if self._root_pid is None
                else _sm.get_proc_io(pid=self._root_pid)
            )
        except Exception as e:  # never let baseline capture abort the run
            logger.debug(f"pubrun failed system-metrics baseline: {e}")

    def _sample_system_metrics(self) -> None:
        """Sample system memory / load / node iowait in the watcher loop (cheap /proc reads).

        Tracks worst-case (min available RAM, max load) plus the last sample. Fully
        exception-safe: a failure here must never disturb the RSS/CPU sampling or the run.
        """
        if not self._system_metrics:
            return
        try:
            modules = getattr(sys, "modules", _SYS_MODULES)
            _sm: Any = (
                modules.get("pubrun.capture.system_metrics") if modules is not None else None
            )
            if _sm is None:
                from pubrun.capture import system_metrics as _sm
            mem = _sm.get_system_memory()
            load = _sm.get_load_average()
            curr_raw = _sm.read_proc_stat_cpu_times()
            iowait_pct = _sm.iowait_pct_between(self._iowait_prev_raw, curr_raw)
            proc_io = (
                _sm.get_proc_io()
                if self._root_pid is None
                else _sm.get_proc_io(pid=self._root_pid)
            )

            with self._lock:
                if proc_io is not None:
                    if self._proc_io_start is None:
                        self._proc_io_start = proc_io
                    self._proc_io_last = proc_io
                if mem is not None:
                    if self._sysmem_start is None:
                        self._sysmem_start = mem
                    self._sysmem_last = mem
                    avail = mem.get("available_bytes")
                    if avail is not None:
                        prev = self._sysmem_min_available
                        if prev is None or avail < prev.get("available_bytes", float("inf")):
                            self._sysmem_min_available = mem
                if load is not None:
                    if self._load_start is None:
                        self._load_start = load
                    self._load_last = load
                    one = load.get("1min")
                    if one is not None and (self._load_max_1min is None or one > self._load_max_1min):
                        self._load_max_1min = one
                if curr_raw is not None:
                    self._iowait_prev_raw = curr_raw
                if iowait_pct is not None:
                    self._iowait_pct_last = iowait_pct
                    if self._iowait_pct_max is None or iowait_pct > self._iowait_pct_max:
                        self._iowait_pct_max = iowait_pct
        except Exception as e:
            logger.debug(f"pubrun failed system-metrics sample: {e}")

    def _update_metrics(self) -> None:
        try:
            rss = self._poll_rss()
        except Exception as e:
            logger.debug(f"pubrun failed RSS poll: {e}")
            rss = -1
        try:
            cpu_pct = self._poll_cpu()
        except Exception as e:
            logger.debug(f"pubrun failed CPU poll: {e}")
            cpu_pct = 0.0
        tree_pids: Optional[List[int]] = None
        rss_is_default = False
        cpu_is_default = False
        if self._scope == "tree" and self._sys_plat.startswith("linux"):
            rss_is_default = (
                getattr(self._poll_tree_rss, "__func__", None) is _ORIG_POLL_TREE_RSS
            )
            cpu_is_default = (
                getattr(self._poll_tree_cpu, "__func__", None) is _ORIG_POLL_TREE_CPU
            )
            if (
                (rss_is_default and _get_tree_rss_linux is _ORIG_GET_TREE_RSS_LINUX)
                or (
                    cpu_is_default
                    and _get_tree_cpu_jiffies_linux is _ORIG_GET_TREE_CPU_JIFFIES_LINUX
                )
            ):
                try:
                    tree_pids = _collect_linux_tree_pids(self._root_pid)
                except Exception as e:
                    logger.debug(f"pubrun failed Linux tree PID walk: {e}")
                    tree_pids = None
        win_sample: Any = _MISSING
        if self._scope == "tree" and self._sys_plat == "win32":
            rss_is_default = (
                getattr(self._poll_tree_rss, "__func__", None) is _ORIG_POLL_TREE_RSS
            )
            cpu_is_default = (
                getattr(self._poll_tree_cpu, "__func__", None) is _ORIG_POLL_TREE_CPU
            )
            if rss_is_default and cpu_is_default:
                try:
                    win_sample = _sample_tree_windows(self._root_pid)
                except Exception as e:
                    logger.debug(f"pubrun failed Windows tree snapshot: {e}")
                    win_sample = None
        try:
            if self._scope == "tree":
                if win_sample is not _MISSING:
                    tree_rss = self._poll_tree_rss(win_sample=win_sample)
                elif rss_is_default and tree_pids is not None:
                    tree_rss = self._poll_tree_rss(tree_pids=tree_pids)
                else:
                    tree_rss = self._poll_tree_rss()
            else:
                tree_rss = 0
        except Exception as e:
            logger.debug(f"pubrun failed tree RSS poll: {e}")
            tree_rss = 0
        try:
            if self._scope == "tree":
                if win_sample is not _MISSING:
                    tree_cpu = self._poll_tree_cpu(win_sample=win_sample)
                elif cpu_is_default and tree_pids is not None:
                    tree_cpu = self._poll_tree_cpu(tree_pids=tree_pids)
                else:
                    tree_cpu = self._poll_tree_cpu()
            else:
                tree_cpu = 0.0
        except Exception as e:
            logger.debug(f"pubrun failed tree CPU poll: {e}")
            tree_cpu = 0.0
        try:
            self._sample_system_metrics()
        except Exception as e:
            logger.debug(f"pubrun failed system-metrics sample: {e}")

        # rss == -1 means the poll was UNREADABLE (error/timeout); rss >= 0 is a
        # successful reading (0 being a legitimate value). Only unreadable polls
        # count toward the consecutive-failure self-abort, so a transient blip
        # cannot permanently disable telemetry. (IPD 20260705 EC-12.)
        readable = rss >= 0
        rss_bytes = rss if readable else 0

        updated = False

        with self._lock:
            if readable:
                self._consecutive_failures = 0
                self._successful_samples += 1
                if rss_bytes > self.peak_rss_bytes:
                    self.peak_rss_bytes = rss_bytes
                updated = True
            else:
                self._consecutive_failures += 1
                if self._consecutive_failures >= self.max_failures:
                    self._aborted_due_to_failures = True
                    self._stop_event.set()  # Soft-abort the daemon purely for safety; OS hook is broken.

            if cpu_pct > self.peak_cpu_percent:
                self.peak_cpu_percent = cpu_pct

            if tree_rss > 0 and tree_rss > self.peak_tree_rss_bytes:
                self.peak_tree_rss_bytes = tree_rss

            if tree_cpu > self.peak_tree_cpu_percent:
                self.peak_tree_cpu_percent = tree_cpu

        payload = {"rss_bytes": rss_bytes, "cpu_percent": cpu_pct}
        if tree_rss > 0:
            payload["tree_rss_bytes"] = tree_rss
        if self._scope == "tree" and tree_cpu > 0:
            payload["tree_cpu_percent"] = tree_cpu
        if (updated or cpu_pct > 0) and not self._stop_event.is_set():
            event_stream = getattr(self.run_tracker, "event_stream", None)
            if event_stream is not None:
                try:
                    event_stream.emit("resource_sample", payload=payload)
                except Exception as e:
                    logger.debug(f"pubrun failed to emit resource_sample event: {e}")

    def stop(self) -> None:
        """Signal the polling thread to stop, wait for it, and take one final measurement.

        Idempotent: safe to call multiple times or on an unstarted thread.
        """
        self._stop_event.set()
        with finalization_lock(self._lock, 0.25):
            if self._stopped:
                return
            self._stopped = True

        was_started = self.ident is not None
        if was_started:
            # Wait for the daemon thread to finish its current cycle.
            # Cap at 0.5s during lethal-signal finalization, 5s normally.
            join_timeout = 0.5 if in_signal_finalization() else min(self.interval + 1, 5)
            try:
                self.join(timeout=join_timeout)
            except RuntimeError:
                pass

        with finalization_lock(self._lock, 0.25) as lock_acquired:
            aborted = self._aborted_due_to_failures

        # Only take final measurement if the thread was started, actually stopped (P2-E7),
        # and did not self-abort due to consecutive poll failures.
        if was_started and not self.is_alive() and not aborted:
            try:
                if lock_acquired:
                    self._update_metrics()
                end_rss = self._poll_rss()
                end_tree_rss = self._poll_tree_rss() if self._scope == "tree" else 0
                with finalization_lock(self._lock, 0.25):
                    if end_rss >= 0:
                        self.end_rss_bytes = end_rss
                        if self.end_rss_bytes > self.peak_rss_bytes:
                            self.peak_rss_bytes = self.end_rss_bytes
                    if end_tree_rss > 0:
                        if end_rss > end_tree_rss:
                            end_tree_rss = end_rss
                        self.end_tree_rss_bytes = end_tree_rss
                        if end_tree_rss > self.peak_tree_rss_bytes:
                            self.peak_tree_rss_bytes = end_tree_rss
                    if (
                        self._scope == "tree"
                        and self.peak_tree_rss_bytes > 0
                        and self.peak_rss_bytes > self.peak_tree_rss_bytes
                    ):
                        # Process-tree RSS includes the main process; separate non-atomic
                        # OS reads (for example two ps calls on macOS) can skew by a page.
                        self.peak_tree_rss_bytes = self.peak_rss_bytes
            except Exception as e:
                logger.debug(f"pubrun failed final resource measurement on stop: {e}")

    def record_rusage_floor(self, *, max_rss_bytes: Optional[int] = None) -> None:
        """Raise peak RSS floors using an authoritative child rusage reading.

        Intended for callers holding POSIX ``os.wait4`` ``ru_maxrss`` after a
        short-lived target process exits before or between polling intervals.
        Safe to call either before or after ``stop()``.
        """
        if (
            max_rss_bytes is None
            or isinstance(max_rss_bytes, bool)
            or not isinstance(max_rss_bytes, int)
            or max_rss_bytes <= 0
        ):
            return
        with finalization_lock(self._lock, 0.25):
            if max_rss_bytes > self.peak_rss_bytes:
                self.peak_rss_bytes = max_rss_bytes
            if self._scope == "tree" and max_rss_bytes > self.peak_tree_rss_bytes:
                self.peak_tree_rss_bytes = max_rss_bytes
            self._rusage_floor_recorded = True

    def to_manifest_dict(self) -> Dict[str, Any]:
        """Build the ``resources`` manifest section dict."""
        with finalization_lock(self._lock, 0.25):
            peak_rss = self.peak_rss_bytes
            end_rss = self.end_rss_bytes
            peak_cpu = self.peak_cpu_percent
            peak_tree = self.peak_tree_rss_bytes
            end_tree = self.end_tree_rss_bytes
            peak_tree_cpu = self.peak_tree_cpu_percent
            aborted = self._aborted_due_to_failures
            successful_samples = self._successful_samples
            rusage_floor_recorded = self._rusage_floor_recorded

        has_valid_data = successful_samples > 0 or rusage_floor_recorded
        if aborted:
            if has_valid_data:
                capture_state: Dict[str, Any] = {
                    "status": "partial",
                    "detail": (
                        "resource polling stopped after consecutive failures "
                        "(rusage floor recorded)"
                        if rusage_floor_recorded and successful_samples == 0
                        else "resource polling stopped after consecutive failures"
                    ),
                }
            else:
                capture_state = {
                    "status": "failed",
                    "detail": "resource polling failed on every sample",
                }
        else:
            capture_state = {"status": "complete"}

        result: Dict[str, Any] = {
            "scope": self._scope,
            "peak_rss_bytes": peak_rss if peak_rss > 0 else None,
            "end_rss_bytes": end_rss if end_rss > 0 else None,
            "peak_cpu_percent": peak_cpu if peak_cpu > 0 else None,
            "capture_state": capture_state,
        }
        if self._scope == "tree":
            if peak_tree > 0 and peak_rss > peak_tree:
                peak_tree = peak_rss
            if end_tree > 0 and end_rss > end_tree:
                end_tree = end_rss
            result["peak_tree_rss_bytes"] = peak_tree if peak_tree > 0 else None
            result["end_tree_rss_bytes"] = end_tree if end_tree > 0 else None
            # Tree CPU% ("of one core"; may exceed 100% on multi-core). Linux and Windows;
            # None where unmeasured. Computed from summed CPU-time deltas, not instantaneous %.
            result["peak_tree_cpu_percent"] = peak_tree_cpu if peak_tree_cpu > 0 else None

        if self._system_metrics:
            with finalization_lock(self._lock, 0.25):
                sysmem_start = self._sysmem_start
                sysmem_last = self._sysmem_last
                sysmem_min = self._sysmem_min_available
                load_start = self._load_start
                load_last = self._load_last
                load_max = self._load_max_1min
                iowait_last = self._iowait_pct_last
                iowait_max = self._iowait_pct_max
                proc_io_start = self._proc_io_start
                proc_io_last = self._proc_io_last
            # Only emit sections we actually captured (Linux for memory/iowait; load is
            # broadly available). Absent -> omit rather than emit misleading nulls.
            if sysmem_start or sysmem_last:
                result["system_memory"] = {
                    "start": sysmem_start,
                    "last": sysmem_last,
                    "min_available": sysmem_min,
                }
            if load_start or load_last:
                result["load_average"] = {
                    "start": load_start,
                    "last": load_last,
                    "max_1min": load_max,
                }
            if iowait_last is not None or iowait_max is not None:
                # NODE-WIDE, indicative only (see system_metrics module docstring).
                result["system_iowait_pct"] = {"last": iowait_last, "max": iowait_max}
            if proc_io_start or proc_io_last:
                # Cumulative per-PROCESS I/O byte counters (this run's process). The
                # start->last delta is the run's I/O volume. Linux /proc/self/io.
                io_obj = {"start": proc_io_start, "last": proc_io_last}
                if proc_io_start and proc_io_last:
                    io_obj["delta"] = {
                        k: proc_io_last.get(k, 0) - proc_io_start.get(k, 0)
                        for k in ("rchar", "wchar", "read_bytes", "write_bytes")
                        if k in proc_io_last and k in proc_io_start
                    }
                result["io_counters"] = io_obj
        return result


_ORIG_POLL_TREE_RSS = ResourceWatcher._poll_tree_rss
_ORIG_POLL_TREE_CPU = ResourceWatcher._poll_tree_cpu
