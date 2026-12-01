# IPD: Toolhelp32 process-tree walker and per-tree sampler for Windows

- Date: 2026-11-30
- Kind: child
- Concern: On Windows, `ResourceWatcher._poll_tree_rss` in `src/pubrun/capture/resources.py` returns `0` (comment: "Windows tree not yet implemented"), and `ResourceWatcher._poll_tree_cpu` returns `0.0` on every platform except Linux. A `scope = "tree"` run on Windows therefore records no tree values. Backlog item `nifmdx` asks for native Windows tree sampling. This plan adds the native building block: one function that lists the process tree and sums its memory and CPU time.
- Scope: Add module-level helpers to `src/pubrun/capture/resources.py`: two `ctypes` structures, a cached Win32 function loader, a Toolhelp32 snapshot reader, a per-process reader, and `_sample_tree_windows`. Add `tests/test_resources_windows_tree.py`, which drives the helpers through a fake Win32 function set on any operating system. `ResourceWatcher` is not changed; child `q5wb9o` wires the helpers into it.
- Scope-Paths: src/pubrun/capture/resources.py, tests/test_resources_windows_tree.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: low
- From-Backlog: nifmdx
- Set: win-tree
- Order: 1
- Highest E allocated: 05
- Author: Claude Opus 5.5
- Id: 6m6sn5

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 6m6sn5 verified (set win-tree, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-005
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Give `pubrun` one function, `_sample_tree_windows(pid=None)`, that returns the process IDs in a Windows process tree, the sum of their working-set sizes (the Windows equivalent of Resident Set Size, RSS), and the sum of their cumulative kernel and user Central Processing Unit (CPU) time. The function uses only the standard library (`ctypes` calls into `kernel32.dll`), never raises, and never starts a subprocess.

Terms used in this plan:

- **Toolhelp32**: the `kernel32` Application Programming Interface (API) family that takes a read-only snapshot of all processes (`CreateToolhelp32Snapshot`) and iterates it (`Process32FirstW`, `Process32NextW`). Each entry is a `PROCESSENTRY32W` record that holds the process ID (`th32ProcessID`) and the parent process ID (`th32ParentProcessID`).
- **Working set**: the `WorkingSetSize` field that `K32GetProcessMemoryInfo` returns. `src/pubrun/capture/resources.py::_get_rss_windows` already reports it as process RSS, so tree RSS uses the same field.
- **100 ns units**: `GetProcessTimes` returns creation, exit, kernel, and user times as `FILETIME` values counted in 100-nanosecond intervals.

### Tree walk with the parent-ID reuse guard

Windows does not update `th32ParentProcessID` when a parent exits, and it may give the parent's old process ID to a new, unrelated process. A snapshot entry whose parent ID matches a tree member is therefore a real child only if it was created at or after that member. The walk checks this with creation times.

```mermaid
flowchart TD
    A["_sample_tree_windows(pid)"] --> B{"Win32 functions load?"}
    B -->|"No"| N["Return None"]
    B -->|"Yes"| C{"Snapshot taken?"}
    C -->|"No"| N
    C -->|"Yes"| D["Build parent ID to child IDs map; close snapshot"]
    D --> E{"Root process readable?"}
    E -->|"No"| N
    E -->|"Yes"| F["Add root to tree; queue root"]
    F --> G{"Queue empty?"}
    G -->|"Yes"| R["Return _WinTreeSample(pids, rss_bytes, cpu_100ns)"]
    G -->|"No"| H["Take next member M; for each candidate child C of M"]
    H --> I{"C not visited, readable, and created at or after M?"}
    I -->|"No"| G
    I -->|"Yes"| J["Add C's working set and CPU time; queue C"]
    J --> G
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Win32 structures and function loader

- [x] E-01 In `src/pubrun/capture/resources.py`, after `_get_win32_foreign_rss_api`, add the structures and the cached loader.
  - Add `class _PROCESSENTRY32W(ctypes.Structure)` at module level, next to `_PROCESS_MEMORY_COUNTERS`, with these fields in this order: `dwSize` (`ctypes.c_ulong`), `cntUsage` (`ctypes.c_ulong`), `th32ProcessID` (`ctypes.c_ulong`), `th32DefaultHeapID` (`ctypes.c_size_t`), `th32ModuleID` (`ctypes.c_ulong`), `cntThreads` (`ctypes.c_ulong`), `th32ParentProcessID` (`ctypes.c_ulong`), `pcPriClassBase` (`ctypes.c_long`), `dwFlags` (`ctypes.c_ulong`), `szExeFile` (`ctypes.c_wchar * 260`). Use `ctypes.c_ulong` for the Win32 `DWORD` type, as `_PROCESS_MEMORY_COUNTERS` does.
  - Add `class _FILETIME(ctypes.Structure)` with `dwLowDateTime` and `dwHighDateTime` (`ctypes.c_ulong`), and a helper `_filetime_to_int(ft) -> int` that returns `(ft.dwHighDateTime << 32) | ft.dwLowDateTime`. A module-level structure avoids importing `ctypes.wintypes` at import time.
  - Add constants `_TH32CS_SNAPPROCESS = 0x00000002`, `_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000`, and `_PROCESS_VM_READ = 0x0010`.
  - Add a module global `_WIN_TREE_API: Optional[Any] = None` and `def _get_win32_tree_api() -> Any`. Follow the double-checked locking pattern of `_get_win32_foreign_rss_api` under `_WIN_RSS_LOCK`. Raise `AttributeError` when `ctypes.WinDLL` is missing. Load `kernel32` with `use_last_error=True`, set `argtypes` and `restype` on `CreateToolhelp32Snapshot` (`[c_ulong, c_ulong]` -> `c_void_p`), `Process32FirstW` and `Process32NextW` (`[c_void_p, POINTER(_PROCESSENTRY32W)]` -> `c_int`), `OpenProcess` (`[c_ulong, c_int, c_ulong]` -> `c_void_p`), `CloseHandle` (`[c_void_p]` -> `c_int`), and `GetProcessTimes` (`[c_void_p]` plus four `POINTER(_FILETIME)` -> `c_int`). Resolve `K32GetProcessMemoryInfo` from `kernel32`, falling back to `psapi.GetProcessMemoryInfo`, with the same `argtypes` and `restype` as `_get_win32_foreign_rss_api`. Return a `types.SimpleNamespace` with the attributes `CreateToolhelp32Snapshot`, `Process32FirstW`, `Process32NextW`, `OpenProcess`, `CloseHandle`, `GetProcessTimes`, and `GetProcessMemoryInfo`. Import `types` locally inside the function.
  - Depends on: none
  - Expected outcome: `ctypes.sizeof(_PROCESSENTRY32W())` equals 568 on 64-bit Windows and 556 on 32-bit Windows; on Linux and macOS the structure still defines and `_get_win32_tree_api()` raises `AttributeError`.
  - Execution state: performed

### Task group 2: Snapshot and per-process readers

- [x] E-02 Add `def _win32_snapshot_children(api: Any) -> Optional[Dict[int, List[int]]]` to `src/pubrun/capture/resources.py`.
  - Call `api.CreateToolhelp32Snapshot(_TH32CS_SNAPPROCESS, 0)`. Treat `None`, `0`, `-1`, and `ctypes.c_void_p(-1).value` (the `INVALID_HANDLE_VALUE` sentinel) as failure and return `None` immediately without calling `api.CloseHandle` (no handle was opened).
  - Create one `_PROCESSENTRY32W`, set `dwSize = ctypes.sizeof(entry)`, and call `api.Process32FirstW(snapshot, ctypes.byref(entry))`, then `api.Process32NextW(snapshot, ctypes.byref(entry))` until the call returns a false value. For each entry, append `int(entry.th32ProcessID)` to the list for `int(entry.th32ParentProcessID)`. Skip process ID `0` (the System Idle Process), which Windows lists as its own parent.
  - Close a valid snapshot handle with `api.CloseHandle(snapshot)` in a `finally` block, including when an iteration call raises. Catch any `Exception` during snapshot creation or iteration, log it at `debug` level, and return `None` (consistent with `_win32_read_process`).
  - Return the map. Return an empty map when `Process32FirstW` returns a false value without raising.
  - Depends on: E-01
  - Expected outcome: For a fake snapshot of `(pid, ppid)` pairs the function returns the matching map; `CloseHandle` is called zero times when `CreateToolhelp32Snapshot` returns failure (`None`, `0`, `-1`, or `INVALID_HANDLE_VALUE`); `CloseHandle` is called exactly once with the snapshot handle on success, on false `Process32FirstW`, and when `Process32NextW` raises (which returns `None`).
  - Execution state: performed

- [x] E-03 Add `def _win32_read_process(api: Any, pid: int) -> Optional[Tuple[int, int, int]]` to `src/pubrun/capture/resources.py`. It returns `(creation_100ns, cpu_100ns, rss_bytes)` or `None`.
  - Return `None` when `_is_valid_pid(pid, max_pid=0xFFFFFFFF)` is false (calling neither `OpenProcess` nor `CloseHandle`).
  - Open the process with `api.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION | _PROCESS_VM_READ, 0, pid)`. When that returns a false value, retry with `_PROCESS_QUERY_LIMITED_INFORMATION` alone, as `src/pubrun/capture/resources.py::_get_rss_windows` does. Return `None` without calling `CloseHandle` when both fail.
  - Call `api.GetProcessTimes(handle, byref(creation), byref(exit_t), byref(kernel_t), byref(user_t))` with four `_FILETIME` values. Return `None` when it fails. Otherwise set `creation_100ns = _filetime_to_int(creation)` and `cpu_100ns = _filetime_to_int(kernel_t) + _filetime_to_int(user_t)`.
  - Call `api.GetProcessMemoryInfo(handle, byref(counters), counters.cb)` with a `_PROCESS_MEMORY_COUNTERS` whose `cb` is its size. Set `rss_bytes = int(counters.WorkingSetSize)` on success and `-1` on failure. A process whose memory is unreadable still has readable CPU time, so the function does not return `None` for this case.
  - Close the opened handle with `api.CloseHandle(handle)` in a `finally` block. Catch every `Exception`, log it at `debug` level, and return `None`.
  - Depends on: E-01
  - Expected outcome: For a fake process the function returns the expected triple; it returns `None` for an invalid ID, for two failed opens, and for a failed `GetProcessTimes`; it returns `rss_bytes == -1` for a failed memory read; every opened handle is closed exactly once; and invalid IDs or two failed opens call `CloseHandle` zero times.
  - Execution state: performed

### Task group 3: Tree sampler

- [x] E-04 Add `class _WinTreeSample(NamedTuple)` with fields `pids: Tuple[int, ...]`, `rss_bytes: int`, and `cpu_100ns: int`, and `def _sample_tree_windows(pid: Optional[int] = None) -> Optional[_WinTreeSample]`, to `src/pubrun/capture/resources.py`. Import `NamedTuple` from `typing`.
  - Return `None` when `pid` is not `None` and `_is_valid_pid(pid, max_pid=0xFFFFFFFF)` is false. Use `os.getpid()` as the root when `pid` is `None`.
  - Do not check `sys.platform`. Call `_get_win32_tree_api()` through the module global name so tests can replace it. When the call raises, log at `debug` and return `None`; this is the path on Linux and macOS.
  - Call `_win32_snapshot_children(api)`; return `None` when it returns `None`. Then call `_win32_read_process(api, root)`; return `None` when it returns `None`.
  - Walk the tree as the diagram in the Goal section shows. Keep a `visited` set, which also stops a cycle. Accept a candidate child only when `_win32_read_process` returns a triple and the child's `creation_100ns` is greater than or equal to the parent member's `creation_100ns`. Do not descend into a rejected or unreadable candidate.
  - Sum `cpu_100ns` over every accepted member, including the root. Sum `rss_bytes` over members whose `rss_bytes` is at least `0`. Return the member IDs in visit order, starting with the root.
  - Catch every `Exception` from the walk, log at `debug`, and return `None`. The function never raises.
  - Depends on: E-02, E-03
  - Expected outcome: A fake tree with a root, two children, and one grandchild returns all four IDs and the exact sums; a candidate created before its parent is excluded together with its own descendants; an unreadable child is excluded; a parent map cycle terminates.
  - Execution state: performed

### Task group 4: Tests

- [x] E-05 Create `tests/test_resources_windows_tree.py`. Build a fake Win32 function set as a `types.SimpleNamespace` whose callables read a test-owned table of processes `{pid: (ppid, creation_100ns, kernel_100ns, user_100ns, working_set)}` and write results through `ptr._obj`, the pattern `tests/test_platform_capture_seams.py::test_get_rss_windows_ctypes_and_wmic_fallback` uses. Install it with `monkeypatch.setattr(resources, "_get_win32_tree_api", lambda: fake)`. Track every handle opened and closed. Add one test per behavior:
  - `_PROCESSENTRY32W` field order and names match E-01. In a separate size test, skip with a stated reason when `sys.platform != "win32"` (because `ctypes.c_ulong` and `ctypes.c_wchar` widths differ on POSIX platforms), and on Windows assert `ctypes.sizeof(_PROCESSENTRY32W)` equals `568` when `ctypes.sizeof(ctypes.c_void_p) == 8` and `556` otherwise.
  - `_get_win32_tree_api()` raises `AttributeError` when `ctypes.WinDLL` is patched away with `monkeypatch.delattr(ctypes, "WinDLL", raising=False)` and `_WIN_TREE_API` is reset to `None`.
  - `_win32_snapshot_children`: the map, the `INVALID_HANDLE_VALUE`, `-1`, and `0` failures (asserting `None` returned and `CloseHandle` called zero times), a false `Process32FirstW` (empty map, handle closed once), a raising `Process32NextW` (`None` returned, handle closed once), and process ID `0` skipped (handle closed once).
  - `_win32_read_process`: the triple, the fallback open with limited rights, two failed opens (`CloseHandle` called zero times), a failed `GetProcessTimes` (handle closed once), a failed memory read (`rss_bytes == -1`, handle closed once), and invalid IDs (`0`, `-1`, `True`, `2**32`; `CloseHandle` called zero times).
  - `_sample_tree_windows`: the four-process tree sums; `pid=None` uses `os.getpid()`; a reused-parent-ID candidate created before its parent is excluded with its descendants; an unreadable child is excluded; a cycle terminates; an unreadable root, a failed snapshot, and a raising loader each return `None`; and on a non-Windows host with the real loader the function returns `None` without raising.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python3 -m pytest tests/test_resources_windows_tree.py -v` passes with zero failures, and the only skip is the documented non-Windows structure-size skip.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/capture/resources.py::_get_win32_rss_api` and `src/pubrun/capture/resources.py::_get_win32_foreign_rss_api` cache private `WinDLL` handles with explicit `argtypes` and `restype` under `_WIN_RSS_LOCK`, and raise `AttributeError` when `ctypes.WinDLL` is missing. The new loader follows this pattern.
- `src/pubrun/capture/resources.py::_get_rss_windows` opens a foreign process with `PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ`, retries with `PROCESS_QUERY_LIMITED_INFORMATION`, reads `WorkingSetSize`, and closes the handle in `finally`.
- `src/pubrun/capture/resources.py::ResourceWatcher._poll_cpu` already reads `GetProcessTimes` for a foreign Windows root and converts `FILETIME` values with `(high << 32) | low`.
- `src/pubrun/capture/resources.py::_collect_linux_tree_pids` and `src/pubrun/capture/resources.py::_get_tree_cpu_jiffies_linux` define the Linux semantics: root first, a `visited` set, unreadable members skipped, and cumulative CPU time rather than an instantaneous percentage.
- `tests/test_platform_capture_seams.py` tests Windows `ctypes` paths on every operating system with fakes that write through `ptr._obj`.
- `docs/architecture.md#22. Guiding Principles and Design Decisions` principle 2 requires the core library to stay standard-library only, and principle 1 requires capture failures never to affect the user's program.
- Continuous Integration (CI) type-checks with `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin` (`.github/workflows/ci.yml`, job `typecheck`).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `WT-01` | functionality | Medium | Medium | Domain Expert | `scope = "tree"` records no tree RSS or tree CPU on Windows, so multiprocessing, Dask, and Ray runs on Windows report only the thin main process. |
| `WT-02` | correctness | High | Low | Skeptic | Windows keeps a stale parent ID after the parent exits, and process IDs are reused. Without the creation-time guard, an unrelated process could be counted as a child. |
| `WT-03` | reliability | Medium | Low | Red-Teamer | A process that exits between the snapshot and `OpenProcess`, or that denies access, must be skipped without raising and without leaking a handle. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/capture/resources.py`): `_PROCESSENTRY32W`, `_FILETIME`, constants, and `_get_win32_tree_api`.
2. `E-02` (`src/pubrun/capture/resources.py`): `_win32_snapshot_children`.
3. `E-03` (`src/pubrun/capture/resources.py`): `_win32_read_process`.
4. `E-04` (`src/pubrun/capture/resources.py`): `_WinTreeSample` and `_sample_tree_windows`.
5. `E-05` (`tests/test_resources_windows_tree.py`): behavior tests with a fake Win32 function set.

## Deferred / out of scope (with reason)

- Calling `_sample_tree_windows` from `ResourceWatcher`, and tests that run real Windows processes, belong to child `q5wb9o`.
  - Carrier: q5wb9o
- Job Object accounting (`AssignProcessToJobObject` with `QueryInformationJobObject`). It would also count descendants whose parent has exited, but it changes the monitored processes: it assigns them to a job, which can fail or change behavior for programs that manage their own jobs. Toolhelp32 only reads.
  - Carrier-Declined: assigning user processes to a job conflicts with principle 1 in `docs/architecture.md#22. Guiding Principles and Design Decisions`, and the Linux walk has the same orphan limit, so Toolhelp32 gives platform parity.

## Scope check

- Over-scope: none. The plan adds private helpers and one test file.
- Under-scope: none for Order 1. Watcher wiring and real-process tests belong to `q5wb9o`; documentation belongs to `20ickl`.

## Required tests / validation

1. `python3 -m pytest tests/test_resources_windows_tree.py -v`
2. `python3 -m pytest tests/test_resources.py tests/test_platform_capture_seams.py tests/test_exec_foundation.py -v`
3. `mypy --python-version 3.10` and `for p in linux win32 darwin; do mypy --platform "$p" || exit 1; done`

## Spec / documentation sync

Not applicable for Order 1. The helpers are private and change no recorded output. Child `20ickl` updates the documentation after child `q5wb9o` changes the output.

## Open questions

### OQ-01: Is the summed working set the right tree RSS on Windows?

- Blocking: no
- Status: resolved
- Owner: plan author
- Resolution or deferral rationale: Yes. `src/pubrun/capture/resources.py::_get_rss_windows` already reports `WorkingSetSize` as process RSS, so tree RSS uses the same field. Summing working sets counts shared pages once per process, which matches the Linux sum of `/proc/<pid>/statm` RSS and the macOS sum of `ps` RSS.

### OQ-02: What happens to a descendant whose parent exits before a sample?

- Blocking: no
- Status: resolved
- Owner: plan author
- Resolution or deferral rationale: It is not counted. Its recorded parent is no longer a tree member, or a reused ID fails the creation-time guard. The Linux walk in `src/pubrun/capture/resources.py::_collect_linux_tree_pids` has the same limit, because Linux reparents such a process away from the tree. Job Object accounting, which would close this gap, is declined in the Deferred section.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `PASSED` line of the structure field-order test, the `SKIPPED` line of the structure-size test with its non-Windows reason (on Linux/macOS) or `PASSED` line (on Windows), and the `PASSED` line of the loader `AttributeError` test from `python3 -m pytest tests/test_resources_windows_tree.py -v`.
  - Observed evidence:
    ```text
    tests/test_resources_windows_tree.py::TestWin32StructuresAndLoader::test_processentry32w_field_order_and_names PASSED [  3%]
    tests/test_resources_windows_tree.py::TestWin32StructuresAndLoader::test_processentry32w_sizeof_windows SKIPPED [  6%]
    tests/test_resources_windows_tree.py::TestWin32StructuresAndLoader::test_get_win32_tree_api_raises_attribute_error_without_windll PASSED [  9%]
    tests/test_resources_windows_tree.py::TestWin32StructuresAndLoader::test_filetime_to_int_combines_high_and_low_words PASSED [ 12%]
    tests/test_resources_windows_tree.py::TestWin32StructuresAndLoader::test_get_win32_tree_api_caches_and_falls_back_to_psapi PASSED [ 15%]
    SKIPPED [1] tests/test_resources_windows_tree.py:168: ctypes.c_ulong and ctypes.c_wchar widths differ on POSIX platforms
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `PASSED` lines of every `_win32_snapshot_children` test (map, `INVALID_HANDLE_VALUE`, `-1`, and `0` handles closed zero times; false `Process32FirstW`, raising `Process32NextW`, and process ID `0` skipped each closing the opened snapshot handle exactly once).
  - Observed evidence:
    ```text
    tests/test_resources_windows_tree.py::TestWin32SnapshotChildren::test_win32_snapshot_children_builds_map_and_closes_once PASSED [ 18%]
    tests/test_resources_windows_tree.py::TestWin32SnapshotChildren::test_win32_snapshot_children_invalid_handle_returns_none_without_closing[INVALID_HANDLE_VALUE] PASSED [ 21%]
    tests/test_resources_windows_tree.py::TestWin32SnapshotChildren::test_win32_snapshot_children_invalid_handle_returns_none_without_closing[minus_one] PASSED [ 24%]
    tests/test_resources_windows_tree.py::TestWin32SnapshotChildren::test_win32_snapshot_children_invalid_handle_returns_none_without_closing[zero] PASSED [ 27%]
    tests/test_resources_windows_tree.py::TestWin32SnapshotChildren::test_win32_snapshot_children_invalid_handle_returns_none_without_closing[none] PASSED [ 30%]
    tests/test_resources_windows_tree.py::TestWin32SnapshotChildren::test_win32_snapshot_children_false_process32first_returns_empty_map_and_closes_once PASSED [ 33%]
    tests/test_resources_windows_tree.py::TestWin32SnapshotChildren::test_win32_snapshot_children_raising_process32next_returns_none_and_closes_once PASSED [ 36%]
    tests/test_resources_windows_tree.py::TestWin32SnapshotChildren::test_win32_snapshot_children_skips_pid_zero_and_closes_once PASSED [ 39%]
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `PASSED` lines of every `_win32_read_process` test (triple, limited-rights fallback, failed `GetProcessTimes`, and failed memory read closing the opened handle exactly once; two failed opens and invalid IDs closing zero handles).
  - Observed evidence:
    ```text
    tests/test_resources_windows_tree.py::TestWin32ReadProcess::test_win32_read_process_returns_triple_and_closes_once PASSED [ 42%]
    tests/test_resources_windows_tree.py::TestWin32ReadProcess::test_win32_read_process_fallback_to_limited_rights_and_closes_once PASSED [ 45%]
    tests/test_resources_windows_tree.py::TestWin32ReadProcess::test_win32_read_process_two_failed_opens_return_none_without_closing PASSED [ 48%]
    tests/test_resources_windows_tree.py::TestWin32ReadProcess::test_win32_read_process_failed_get_process_times_returns_none_and_closes_once PASSED [ 51%]
    tests/test_resources_windows_tree.py::TestWin32ReadProcess::test_win32_read_process_failed_memory_read_returns_minus_one_rss_and_closes_once PASSED [ 54%]
    tests/test_resources_windows_tree.py::TestWin32ReadProcess::test_win32_read_process_invalid_pid_returns_none_without_opening_or_closing[zero] PASSED [ 57%]
    tests/test_resources_windows_tree.py::TestWin32ReadProcess::test_win32_read_process_invalid_pid_returns_none_without_opening_or_closing[neg] PASSED [ 60%]
    tests/test_resources_windows_tree.py::TestWin32ReadProcess::test_win32_read_process_invalid_pid_returns_none_without_opening_or_closing[bool] PASSED [ 63%]
    tests/test_resources_windows_tree.py::TestWin32ReadProcess::test_win32_read_process_invalid_pid_returns_none_without_opening_or_closing[overflow] PASSED [ 66%]
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the `PASSED` lines of every `_sample_tree_windows` test (four-process sums, `pid=None`, reused parent ID excluded with descendants, unreadable child, cycle, unreadable root, failed snapshot, raising loader, real loader on a non-Windows host).
  - Observed evidence:
    ```text
    tests/test_resources_windows_tree.py::TestSampleTreeWindows::test_sample_tree_windows_four_process_tree_sums PASSED [ 69%]
    tests/test_resources_windows_tree.py::TestSampleTreeWindows::test_sample_tree_windows_default_pid_uses_current_process PASSED [ 72%]
    tests/test_resources_windows_tree.py::TestSampleTreeWindows::test_sample_tree_windows_excludes_reused_ppid_created_before_parent_and_descendants PASSED [ 75%]
    tests/test_resources_windows_tree.py::TestSampleTreeWindows::test_sample_tree_windows_excludes_unreadable_child PASSED [ 78%]
    tests/test_resources_windows_tree.py::TestSampleTreeWindows::test_sample_tree_windows_sums_cpu_when_member_memory_unreadable PASSED [ 81%]
    tests/test_resources_windows_tree.py::TestSampleTreeWindows::test_sample_tree_windows_terminates_on_cycle PASSED [ 84%]
    tests/test_resources_windows_tree.py::TestSampleTreeWindows::test_sample_tree_windows_unreadable_root_returns_none PASSED [ 87%]
    tests/test_resources_windows_tree.py::TestSampleTreeWindows::test_sample_tree_windows_failed_snapshot_returns_none PASSED [ 90%]
    tests/test_resources_windows_tree.py::TestSampleTreeWindows::test_sample_tree_windows_raising_loader_returns_none PASSED [ 93%]
    tests/test_resources_windows_tree.py::TestSampleTreeWindows::test_sample_tree_windows_invalid_pid_returns_none PASSED [ 96%]
    tests/test_resources_windows_tree.py::TestSampleTreeWindows::test_sample_tree_windows_real_loader_on_non_windows_returns_none PASSED [100%]
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste the final summary lines of required tests 1 and 2 showing zero failed, and the output of required test 3 showing `Success: no issues found` for Python 3.10, `linux`, `win32`, and `darwin`.
  - Observed evidence:
    ```text
    # Required test 1: python3 -m pytest tests/test_resources_windows_tree.py -v
    ======================== 32 passed, 1 skipped in 0.10s =========================

    # Required test 2: python3 -m pytest tests/test_resources.py tests/test_platform_capture_seams.py tests/test_exec_foundation.py -v
    ============================== 60 passed in 5.61s ==============================

    # Required test 3: mypy --python-version 3.10 && for p in linux win32 darwin; do mypy --platform "$p" || exit 1; done
    Success: no issues found in 95 source files
    === mypy --platform linux ===
    Success: no issues found in 95 source files
    === mypy --platform win32 ===
    Success: no issues found in 95 source files
    === mypy --platform darwin ===
    Success: no issues found in 95 source files
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** OQ-01 and OQ-02 are resolved. No question blocks execution.
2. **Scope fence:** Edit only `src/pubrun/capture/resources.py` and `tests/test_resources_windows_tree.py`. Do not change `ResourceWatcher`; child `q5wb9o` does that. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them. Do not claim real-Windows behavior from fake-based tests.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit 6m6sn5 -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize 6m6sn5 --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
