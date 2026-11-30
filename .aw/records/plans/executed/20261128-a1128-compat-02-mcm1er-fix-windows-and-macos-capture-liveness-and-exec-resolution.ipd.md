# IPD: Fix Windows and macOS capture, liveness, and exec resolution

- Date: 2026-11-28
- Kind: child
- Concern: compatibility
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/resources.py, src/pubrun/capture/liveness.py, src/pubrun/capture/filesystem.py, src/pubrun/exec_wrapper/identity.py, tests/test_platform_capture_seams.py, tests/test_exec_identity.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Short-Description: Add Windows foreign-PID CPU polling, PATHEXT/drive-relative exec resolution, non-wmic command check, private WinDLL in filesystem, and macOS LC_ALL=C.
- Work-Kind: bug
- Priority: high
- Set: a1128-compat
- Order: 2
- Highest E allocated: 07
- Author: Antigravity
- Id: mcm1er

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: mcm1er verified (set a1128-compat, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-201, PR-202, PR-203, PR-204, PR-205
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-28 /plan-review (Antigravity / Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010, PR-011
- 2026-11-28 /assess compatibility (Antigravity): assessed; proposed 5 findings (`COMPAT-02` through `COMPAT-06`) with 5 execution items

## Goal

Close five Windows and macOS compatibility defects in resource telemetry, liveness verification, filesystem probing, and `pubrun exec` executable resolution. The target hosts are current Windows releases where `wmic` is disabled by default or absent (Windows 11 24H2 and later, Windows Server 2025), and macOS hosts with a comma-decimal locale. Every supported Python version (3.8 through 3.14, per `pyproject.toml` `requires-python = ">=3.8"`) must get the same behavior.

```mermaid
flowchart TD
    WIN["Windows runtime seams"] --> R1["E-01 resources.py: GetProcessTimes foreign-PID CPU delta"]
    WIN --> E1["E-02 exec_wrapper/identity.py: PATHEXT + drive-relative resolution"]
    WIN --> L1["E-03 liveness.py: QueryFullProcessImageNameW before wmic"]
    WIN --> F1["E-04 filesystem.py: private cached WinDLL kernel32"]
    MAC["macOS runtime seam"] --> R2["E-06 resources.py: ps with LC_ALL=C"]
    R1 --> T1["E-05 tests/test_platform_capture_seams.py"]
    L1 --> T1
    F1 --> T1
    R2 --> T1
    E1 --> T2["E-07 tests/test_exec_identity.py"]
```

How E-03 decides whether a Windows process is still the recorded run:

```mermaid
flowchart TD
    A["_check_command_windows(pid, expected_script)"] --> B{"Native image query succeeds?"}
    B -->|Yes| C{"Image basename or stem equals expected_script?"}
    C -->|Yes| T["Return True"]
    C -->|No| W["Try wmic command line"]
    B -->|No| W
    W --> D{"wmic returns a command line?"}
    D -->|Yes| M["Return _match_script_in_tokens result"]
    D -->|No| N["Return None (start-time check decides)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Resource watcher CPU telemetry on Windows and macOS

- [x] E-01 Implement Windows foreign-PID CPU delta polling in `ResourceWatcher._poll_cpu` in `src/pubrun/capture/resources.py`
  - Depends on: none
  - Expected outcome: In `src/pubrun/capture/resources.py::ResourceWatcher._poll_cpu`, the foreign-PID block (`self._root_pid is not None and self._root_pid != os.getpid()`) gains a `win32` branch beside the existing Linux and `darwin` branches. The branch gets its kernel32 handle from `pubrun.capture.liveness._get_win_kernel32()`, imported lazily inside the branch. That helper already configures `OpenProcess`, `GetProcessTimes`, and `CloseHandle` on a private cached `WinDLL` and honors test fakes, so no third kernel32 cache is added. The branch opens the PID with `PROCESS_QUERY_LIMITED_INFORMATION` (`0x1000`), reads kernel and user `FILETIME` values with `GetProcessTimes`, and always closes the handle. It stores the summed CPU time in 100-nanosecond units on a new instance field (`self._last_win_cpu_100ns`, initialized to `None` in `__init__`) and the `time.perf_counter()` clock in the existing `self._last_proc_clock`, as the Linux branch does. The first sample returns `0.0` and seeds the baseline. Later samples return `(cpu_delta_seconds / wall_delta) * 100.0`, floored at `0.0`, capped at `100.0 * (os.cpu_count() or 1)`, and rounded to one decimal. A failed `OpenProcess` (access denied or exited PID), a failed `GetProcessTimes`, or any exception returns `0.0` without updating the baseline and never sleeps.
  - Execution state: performed
- [x] E-06 Run macOS `ps` under `LC_ALL=C` in `_get_cpu_percent_darwin` in `src/pubrun/capture/resources.py`
  - Depends on: none
  - Expected outcome: `src/pubrun/capture/resources.py::_get_cpu_percent_darwin` passes `env={**os.environ, "LC_ALL": "C"}` to its `subprocess.check_output(["ps", "-o", "%cpu=", "-p", str(pid)], ...)` call. A host with a comma-decimal locale then prints `12.5` instead of `12,5`, so `float()` no longer raises `ValueError` and the poll no longer returns `0.0`. This matches the existing `src/pubrun/capture/liveness.py::_get_cpu_macos` call. If sibling plan `ohej4n` E-07 has already applied this exact line, confirm it is present rather than duplicating it.
  - Execution state: performed

### Task group 2: Windows `pubrun exec` resolution, non-`wmic` liveness, and private `WinDLL`

- [x] E-02 Support `PATHEXT` and drive-relative paths in `resolve_executable` in `src/pubrun/exec_wrapper/identity.py`
  - Depends on: none
  - Expected outcome: On `sys.platform == "win32"` only, `src/pubrun/exec_wrapper/identity.py::_has_path_separator` (or a renamed `_is_path_qualified`) also returns `True` for a drive-prefixed token, detected with `ntpath.splitdrive(token)[0]`. Use `ntpath` explicitly rather than `os.path`, so tests that set `sys.platform` to `win32` on Linux behave as on Windows. Examples: `C:tool`, `C:tool.exe`. In `resolve_executable`, when a path-qualified token does not exist verbatim and `sys.platform == "win32"`, try `cmd0 + ext` for each extension in `os.environ.get("PATHEXT")`, falling back to `".COM;.EXE;.BAT;.CMD"` when it is unset or empty. Split on literal `";"` (not `os.pathsep`, which is `":"` on Linux and macOS and breaks mocked-`win32` tests) and skip empty entries. The first candidate that exists and is not a directory resolves to `os.path.abspath(candidate)`. Do not delegate to `shutil.which` here: on Python 3.8 through 3.11, `shutil.which` checks a token with a directory component verbatim and never applies `PATHEXT`. Verbatim-existing tokens and all non-Windows behavior are unchanged, including the 126 and 127 classification and messages. Under this rule `.\tool`, `bin\solver`, and `C:tool` resolve to `tool.exe`, `solver.cmd`, and similar files.
  - Execution state: performed
- [x] E-03 Add native Windows `QueryFullProcessImageNameW` image matching before the `wmic` fallback, and fix the stale docstring, in `src/pubrun/capture/liveness.py`
  - Depends on: none
  - Expected outcome: `src/pubrun/capture/liveness.py::_get_win_kernel32` also configures `QueryFullProcessImageNameW` (`argtypes` `[HANDLE, DWORD, LPWSTR, POINTER(DWORD)]`, `restype` `BOOL`) on the private cached handle when `getattr(kernel32, "QueryFullProcessImageNameW", None)` is not `None` (matching `K32GetProcessMemoryInfo`). `src/pubrun/capture/liveness.py::_check_command_windows` keeps its generic-script early return. It then opens the PID with `PROCESS_QUERY_LIMITED_INFORMATION`, reads the image path into a 32768-character buffer, and always closes the handle. Extract the image basename and stem with `ntpath.basename` and `ntpath.splitext` (or `PureWindowsPath`) rather than `os.path.basename` so Windows backslash paths split identically when tested on Linux and macOS. Return `True` only when `expected_script` equals the image basename, the image stem (basename without its extension), or the `_sanitize_script_name` form of either, compared case-insensitively. In every other case, including any native failure or exception, it falls through to the existing `wmic` code path unchanged (preserving `_split_windows_cmdline` and `windows=True` if sibling plan `ohej4n` E-08 has already landed), which still returns `True`, `False`, or `None`. The image query must never return `False` by itself. The recorded lock PID is the tracker's own Python host process (`src/pubrun/tracker.py` `self.pid = os.getpid()`), so its image is usually `python.exe` or an embedding application. A `False` there would make `pubrun status` report a live run as crashed and `pubrun clean` classify it `stale_local` (`src/pubrun/status.py` `return "stale_local", None`). For ordinary Python runs the image query is therefore inconclusive. On hosts without `wmic`, `is_same_process` falls through to the existing `GetProcessTimes` start-time check. The image query confirms frozen executables whose image name equals the recorded script name. The `get_cpu_percent` docstring states that Windows uses `kernel32.GetProcessTimes`, not `wmic`.
  - Execution state: performed
- [x] E-04 Replace global `ctypes.windll.kernel32` calls with a private cached `WinDLL` helper in `src/pubrun/capture/filesystem.py`
  - Depends on: none
  - Expected outcome: `src/pubrun/capture/filesystem.py` gains a lock-guarded `_get_win_kernel32()` helper that mirrors `src/pubrun/capture/liveness.py::_get_win_kernel32`. When `ctypes.windll.kernel32` is a real `ctypes.WinDLL` instance, the helper returns a private cached `ctypes.WinDLL("kernel32", use_last_error=True)`. That handle has explicit `argtypes` and `restype` for `GetVolumePathNameW`, `GetVolumeInformationW`, `GetDriveTypeW`, and `GetDiskFreeSpaceExW`, and the helper never sets attributes on the process-global `ctypes.windll.kernel32` functions. When `ctypes.windll.kernel32` is any other object (the plain fakes that `tests/test_platform_capture_seams.py::TestWindowsFilesystemClassification` and `tests/test_capture_engine_bugs.py` install), the helper returns that object unchanged and sets no attributes on it. `_classify_windows_path` and `_statvfs_metrics` call the helper. The unused `from ctypes import wintypes` import in `_classify_windows_path` is removed, unless the new signatures use `wintypes`, in which case it moves into the helper.
  - Execution state: performed

### Task group 3: Cross-platform behavioral seam tests

- [x] E-05 Add behavioral tests for E-01, E-03, E-04, and E-06 in `tests/test_platform_capture_seams.py`
  - Depends on: E-01, E-03, E-04, E-06
  - Expected outcome: Tests run on every CI platform by setting the module's platform attribute (`resources.sys.platform` and `ResourceWatcher._sys_plat`, `liveness._PLATFORM`, `filesystem.sys.platform`) and installing fake kernel32 objects. They assert on returned values, not on source text. They show that: (1) `ResourceWatcher(..., root_pid=<foreign pid>)._poll_cpu()` returns `0.0` on the first call and the expected rounded percentage on a second call, using a fake `GetProcessTimes` whose kernel-plus-user time advances by a known amount and a controlled `time.perf_counter`; it returns `0.0` when `OpenProcess` returns `0`, and closes every handle it opens; (2) `_get_cpu_percent_darwin` passes an `env` whose `LC_ALL` is `"C"` to `subprocess.check_output` and parses `"12.5"` to `12.5`; (3) `_check_command_windows` returns `True` when a fake `QueryFullProcessImageNameW` reports a Windows backslash image path (such as `C:\Tools\my_solver.exe`) whose stem equals `expected_script`, even when `subprocess.run` raises `FileNotFoundError` (no `wmic`); it returns `None`, not `False`, when the image is `python.exe` and `wmic` is absent; and it still returns the `wmic` result when the native call fails; (4) `_classify_windows_path` returns the same dicts as today through a plain fake installed as `ctypes.windll.kernel32`, and with `filesystem._WIN_KERNEL32` reset via `monkeypatch` and `ctypes.windll.kernel32` set to an instance of a fake `ctypes.WinDLL` class, both `_classify_windows_path` and `_statvfs_metrics` call the private handle built by `_get_win_kernel32()`, with `argtypes` set on the private handle and none set on the global object.
  - Execution state: performed
- [x] E-07 Add behavioral tests for E-02 in `tests/test_exec_identity.py`
  - Depends on: E-02
  - Expected outcome: A test that runs on every platform sets `identity.sys.platform` to `"win32"` and `PATHEXT` to `".exe;.cmd"`. Lowercase is used because Linux file names are case-sensitive. The test creates `tmp_path/tool.cmd` (executable bit set, since `os.access` still applies when `os.name` is not `nt`). It then asserts that `resolve_executable(str(tmp_path / "tool"))` returns `(os.path.abspath(tmp_path / "tool.cmd"), None, None)`, and that an unmatched path-qualified token still returns exit code 127. A second assertion shows that `C:tool` is classified as path-qualified under `win32`: with no file present it returns 127 with the `executable not found: C:tool` message and does not search `PATH`. A test marked `skipif(os.name != "nt")` repeats the `.\tool` to `tool.cmd` case on a real Windows runner, where the CI matrix covers Python 3.8 through 3.14.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/capture/liveness.py::_get_win_kernel32` returns a lock-guarded private `ctypes.WinDLL("kernel32", use_last_error=True)` with explicit `argtypes`/`restype` when `ctypes.windll.kernel32` is a real `WinDLL`, and otherwise returns the patched object unchanged. `tests/test_capture_engine_bugs.py` pins both halves of that rule. `src/pubrun/capture/resources.py::_get_win32_foreign_rss_api` and `_get_rss_windows` follow the same rule with their own caches.
- `src/pubrun/capture/liveness.py::_get_cpu_macos` sets `env={**os.environ, "LC_ALL": "C"}` when invoking `ps` on macOS.
- `src/pubrun/status.py::is_same_process` callers treat `False` as positive evidence of a dead or recycled PID: `pubrun status` marks the run crashed, and the `pubrun clean` classifier returns `stale_local`. A `None` from a command check falls through to the start-time comparison.
- `src/pubrun/exec_wrapper/runner.py` spawns the raw command tokens (`forwarder.spawn(cmd_list, ...)`), not the path that `resolve_executable` returned.
- CI runs `ubuntu-latest`, `windows-latest`, and `macos-latest` on Python 3.8 through 3.14 (`.github/workflows/ci.yml`).
- `tests/test_platform_capture_seams.py` exercises platform-specific seams across Linux, macOS, and Windows through monkeypatching, without requiring a native runner for every seam.
- Tests must assert on observable outputs and behavior (no AST or source-inspection pinning).
- Cross-plan overlap: sibling plan `ohej4n` (Set `a1128-bugs`, Order 2) also adds `env={**os.environ, "LC_ALL": "C"}` to `resources._get_cpu_percent_darwin` (its E-07) and updates the `wmic` command-line tokenizer in `liveness._check_command_windows` (its E-08: `_split_windows_cmdline` and `windows=True`). If `ohej4n` lands first, confirm `LC_ALL=C` is present in E-06 and preserve `_split_windows_cmdline`/`windows=True` in E-03's `wmic` fallback.

## Findings

| ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| `COMPAT-02` | High | Low (Functionality) | Operator | `ResourceWatcher._poll_cpu` returns `0.0` unconditionally for foreign PIDs (`pubrun exec`) on Windows, although `liveness.py` already has native `GetProcessTimes` support. |
| `COMPAT-03` | Medium | Low (Functionality) | Power User / Integrator | `resolve_executable` in `src/pubrun/exec_wrapper/identity.py` skips `PATHEXT` for path-qualified tokens (`.\tool`, `bin\solver`) on Windows and does not treat drive-relative tokens (`C:tool`) as path-qualified. |
| `COMPAT-04` | Medium | Low (Functionality) | Operator | `liveness._check_command_windows` relies only on `wmic`, which is disabled by default or absent on current Windows releases, and the `get_cpu_percent` docstring still says Windows uses `wmic`. |
| `COMPAT-05` | Medium | Low (Functionality) | Operator | `resources._get_cpu_percent_darwin` calls `ps` without `LC_ALL=C`, causing a `float()` `ValueError` and `0.0` CPU readings under comma-decimal macOS locales. |
| `COMPAT-06` | Medium | Low (Complexity) | Software Engineer | `filesystem._classify_windows_path` and `_statvfs_metrics` call the global `ctypes.windll.kernel32` without `argtypes`/`restype` or a private `WinDLL` handle. |

## Proposed changes (ordered, validatable)

1. `src/pubrun/capture/resources.py` (E-01, E-06):
   - Add a `win32` branch to the foreign-PID block of `ResourceWatcher._poll_cpu` that reads `GetProcessTimes` through `liveness._get_win_kernel32()` and computes a delta against instance-level state, as described in E-01.
   - Pass `env={**os.environ, "LC_ALL": "C"}` in `_get_cpu_percent_darwin`.
2. `src/pubrun/exec_wrapper/identity.py` (E-02):
   - Treat `ntpath.splitdrive(token)[0]` as path-qualifying on `win32`.
   - When a path-qualified token does not exist verbatim on `win32`, try each `PATHEXT` extension explicitly, without `shutil.which`.
3. `src/pubrun/capture/liveness.py` (E-03):
   - Configure `QueryFullProcessImageNameW` on `_get_win_kernel32()`. In `_check_command_windows`, return `True` on an exact image-name match and otherwise fall through to `wmic`. Never return `False` from the image alone.
   - Update the `get_cpu_percent` docstring to reference `kernel32.GetProcessTimes`.
4. `src/pubrun/capture/filesystem.py` (E-04):
   - Add a lock-guarded `_get_win_kernel32()` helper that mirrors the liveness rule (private configured `WinDLL` for a real handle, the patched object otherwise), and call it from `_classify_windows_path` and `_statvfs_metrics`.
5. `tests/test_platform_capture_seams.py` (E-05) and `tests/test_exec_identity.py` (E-07):
   - Add deterministic behavioral tests for each fix.

## Deferred / out of scope (with reason)

None in this child plan.

## Scope check

- Over-scope: none. Changes are limited to the four platform seam modules and their two test suites.
- Under-scope: none. The plan covers all five Windows and macOS findings (`COMPAT-02` through `COMPAT-06`).
- Boundary: E-02 fixes resolution, which drives the pre-flight exit code and the recorded executable identity. `pubrun exec` still spawns the raw token, and Windows `CreateProcess` appends only `.exe` to an extensionless name. So `.\tool` launches end to end when `tool.exe` or `tool.com` is the match. An extensionless token whose match is `tool.cmd` or `tool.bat` resolves, then fails at spawn with the existing `executable not found` error. That is the same behavior bare names already have today (`shutil.which("tool")` finds `tool.cmd`, then spawning `tool` fails). Spawning the resolved path or routing batch files through `cmd.exe` would change the child's `argv[0]` and the batch-argument quoting risk, so this plan does not do it.

## Required tests / validation

Run `python -m pytest tests/test_platform_capture_seams.py tests/test_exec_identity.py tests/test_liveness.py tests/test_resources.py tests/test_capture_engine_bugs.py tests/test_env_capture.py tests/test_platform_type_guards.py tests/test_exec_runner.py -v -p randomly`. Also run `python -m mypy --platform win32 src/pubrun/capture/resources.py src/pubrun/capture/liveness.py src/pubrun/capture/filesystem.py src/pubrun/exec_wrapper/identity.py`, `python -m mypy --platform darwin src/pubrun/capture/resources.py src/pubrun/capture/liveness.py src/pubrun/capture/filesystem.py src/pubrun/exec_wrapper/identity.py`, and `python -m mypy src/pubrun/capture/resources.py src/pubrun/capture/liveness.py src/pubrun/capture/filesystem.py src/pubrun/exec_wrapper/identity.py`. Paste the exact runner output. A test marked to run only on Windows is skipped on a Linux executor; report it as skipped and do not claim native Windows verification. Native Windows and macOS confirmation comes from the CI matrix.

## Spec / documentation sync

N/A, for three reasons. First, `README.md` text "uses `ctypes` (`kernel32` for liveness, start time, and CPU" already describes Windows liveness and CPU through `kernel32`, with `wmic` only as a fallback. Second, `docs/cli.md` text "process-tree Resident Set Size (RSS) and Central Processing Unit (CPU) telemetry" already promises CPU telemetry for `pubrun exec`. This plan brings the code in line with both. Third, no document describes `pubrun exec` resolution of path-qualified tokens or the macOS `ps` locale.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [x] V-01 validates E-01
  - Required evidence: Paste `git diff src/pubrun/capture/resources.py` showing the `win32` foreign-PID branch in `ResourceWatcher._poll_cpu`, its use of `liveness._get_win_kernel32()`, the `_last_win_cpu_100ns` baseline, and the `CloseHandle` in a `finally`. Also paste the `mypy --platform win32 src/pubrun/capture/resources.py` output showing exit 0, and the passing `pytest` line for E-05 behavior (1).
  - Observed evidence:
    1. `git diff src/pubrun/capture/resources.py`:
       ```diff
       @@ -604,6 +604,7 @@ class ResourceWatcher(threading.Thread):
                self._last_times: Optional[Any] = None
                self._last_clock: Optional[float] = None
                self._last_proc_jiffies: Optional[int] = None
       +        self._last_win_cpu_100ns: Optional[int] = None
                self._last_proc_clock: Optional[float] = None
                # Tree CPU is computed from the delta of summed CPU-TIME (jiffies) over the wall
                # interval — NOT a sum of per-process instantaneous cpu_percent.
       @@ -714,6 +715,66 @@ class ResourceWatcher(threading.Thread):
                            return 0.0
                    if self._sys_plat == "darwin":
                        return _get_cpu_percent_darwin(self._root_pid)
       +            if self._sys_plat == "win32":
       +                if not _is_valid_pid(self._root_pid, max_pid=0xFFFFFFFF):
       +                    return 0.0
       +                try:
       +                    import ctypes.wintypes
       +                    from pubrun.capture.liveness import _get_win_kernel32
       +
       +                    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
       +                    kernel32 = _get_win_kernel32()
       +                    handle = kernel32.OpenProcess(
       +                        PROCESS_QUERY_LIMITED_INFORMATION, False, self._root_pid
       +                    )
       +                    if not handle:
       +                        return 0.0
       +                    try:
       +                        creation = ctypes.wintypes.FILETIME()
       +                        exit_t = ctypes.wintypes.FILETIME()
       +                        kernel_t = ctypes.wintypes.FILETIME()
       +                        user_t = ctypes.wintypes.FILETIME()
       +                        if not kernel32.GetProcessTimes(
       +                            handle,
       +                            ctypes.byref(creation),
       +                            ctypes.byref(exit_t),
       +                            ctypes.byref(kernel_t),
       +                            ctypes.byref(user_t),
       +                        ):
       +                            return 0.0
       +                        kernel_100ns = (
       +                            (kernel_t.dwHighDateTime << 32) | kernel_t.dwLowDateTime
       +                        )
       +                        user_100ns = (
       +                            (user_t.dwHighDateTime << 32) | user_t.dwLowDateTime
       +                        )
       +                        total_cpu_100ns = kernel_100ns + user_100ns
       +                    finally:
       +                        kernel32.CloseHandle(handle)
       +                    clock = time.perf_counter()
       +                    cpu_pct = 0.0
       +                    if (
       +                        self._last_win_cpu_100ns is not None
       +                        and self._last_proc_clock is not None
       +                    ):
       +                        cpu_delta_100ns = total_cpu_100ns - self._last_win_cpu_100ns
       +                        wall_delta = clock - self._last_proc_clock
       +                        if wall_delta > 0 and cpu_delta_100ns > 0:
       +                            cpu_delta_seconds = cpu_delta_100ns / 10_000_000.0
       +                            cpu_pct = (cpu_delta_seconds / wall_delta) * 100.0
       +                    self._last_win_cpu_100ns = total_cpu_100ns
       +                    self._last_proc_clock = clock
       +                    if cpu_pct < 0.0:
       +                        cpu_pct = 0.0
       +                    ceiling = 100.0 * (os.cpu_count() or 1)
       +                    if cpu_pct > ceiling:
       +                        cpu_pct = ceiling
       +                    return float(round(cpu_pct, 1))
       +                except Exception as e:
       +                    logger.debug(
       +                        f"pubrun failed Windows target process CPU poll: {e}"
       +                    )
       +                    return 0.0
                    return 0.0
       ```
    2. `python3 -m mypy --platform win32 src/pubrun/capture/resources.py` (exit 0):
       ```text
       Success: no issues found in 1 source file
       ```
    3. Passing `pytest` line for E-05 behavior (1):
       ```text
       tests/test_platform_capture_seams.py::TestResourcesSystemMetricsAndPlatformRss::test_windows_foreign_pid_cpu_delta_and_handle_cleanup PASSED [ 85%]
       ```
  - Result: pass
- [x] V-02 validates E-02
  - Required evidence: Paste `git diff src/pubrun/exec_wrapper/identity.py` showing `ntpath.splitdrive` path qualification and the explicit `PATHEXT` loop splitting on literal `";"` (not `os.pathsep`) with no `shutil.which` call for path-qualified tokens. Also paste the `python -m mypy --platform win32 src/pubrun/exec_wrapper/identity.py` output showing exit 0.
  - Observed evidence:
    1. `git diff src/pubrun/exec_wrapper/identity.py`:
       ```diff
       @@ -8,6 +8,7 @@ explicit static allowlist of known runtimes.
        import contextlib
        import hashlib
        import logging
       +import ntpath
        import os
        import re
        import shlex
       @@ -257,12 +258,14 @@ def _parse_non_negative_int(raw: Any, default: int) -> int:
            return default


       -def _has_path_separator(token: str) -> bool:
       -    """Return True if ``token`` contains any POSIX or Windows path separator."""
       +def _is_path_qualified(token: str) -> bool:
       +    """Return True if ``token`` contains a path separator or (on Windows) a drive prefix."""
            if os.sep in token or "/" in token or "\\" in token:
                return True
            if os.altsep is not None and os.altsep in token:
                return True
       +    if sys.platform == "win32" and ntpath.splitdrive(token)[0]:
       +        return True
            return False


       @@ -279,14 +282,28 @@ def resolve_executable(cmd0: str) -> Tuple[Optional[str], Optional[int], Optiona
            if not isinstance(cmd0, str) or not cmd0.strip():
                return (None, 127, "executable command is empty")

       -    if _has_path_separator(cmd0):
       -        if not os.path.exists(cmd0):
       -            return (None, 127, f"executable not found: {cmd0}")
       -        if os.path.isdir(cmd0):
       -            return (None, 126, f"executable path is a directory: {cmd0}")
       -        if os.name != "nt" and not os.access(cmd0, os.X_OK):
       -            return (None, 126, f"permission denied (not executable): {cmd0}")
       -        return (os.path.abspath(cmd0), None, None)
       +    if _is_path_qualified(cmd0):
       +        if os.path.exists(cmd0):
       +            if os.path.isdir(cmd0):
       +                return (None, 126, f"executable path is a directory: {cmd0}")
       +            if os.name != "nt" and not os.access(cmd0, os.X_OK):
       +                return (None, 126, f"permission denied (not executable): {cmd0}")
       +            return (os.path.abspath(cmd0), None, None)
       +        if sys.platform == "win32":
       +            pathext_raw = os.environ.get("PATHEXT") or ".COM;.EXE;.BAT;.CMD"
       +            for ext in pathext_raw.split(";"):
       +                if not ext:
       +                    continue
       +                candidate = cmd0 + ext
       +                if os.path.exists(candidate) and not os.path.isdir(candidate):
       +                    if os.name != "nt" and not os.access(candidate, os.X_OK):
       +                        return (
       +                            None,
       +                            126,
       +                            f"permission denied (not executable): {candidate}",
       +                        )
       +                    return (os.path.abspath(candidate), None, None)
       +        return (None, 127, f"executable not found: {cmd0}")
       ```
    2. `python3 -m mypy --platform win32 src/pubrun/exec_wrapper/identity.py` (exit 0):
       ```text
       Success: no issues found in 1 source file
       ```
  - Result: pass
- [x] V-03 validates E-03
  - Required evidence: Paste `git diff src/pubrun/capture/liveness.py` showing the `getattr`-guarded `QueryFullProcessImageNameW` signature, `ntpath`/`PureWindowsPath` basename/stem extraction, the image-match branch that only ever returns `True` before falling through to `wmic`, and the updated `get_cpu_percent` docstring. Also paste the `python -m mypy --platform win32 src/pubrun/capture/liveness.py` output showing exit 0, and the passing `python -m pytest tests/test_liveness.py -v -p randomly` output, which must include `test_windows_wmic_helpers` unchanged.
  - Observed evidence:
    1. `git diff src/pubrun/capture/liveness.py`:
       ```diff
       @@ -4,6 +4,7 @@ Cross-platform process liveness checking, RSS, and CPU queries.
        All functions use only the Python standard library.  Platform-specific
        branches handle Linux (/proc), macOS (ps), and Windows (ctypes/wmic).
        """
       +import ntpath
        import os
        import platform
        import subprocess
       @@ -224,9 +225,54 @@ def _check_command_macos(pid: int, expected_script: str) -> Optional[bool]:
                return None


       +def _get_windows_process_image_path(pid: int) -> Optional[str]:
       +    """Return the executable image path for ``pid`` via QueryFullProcessImageNameW, or None."""
       +    if pid <= 0 or pid > 0xFFFFFFFF:
       +        return None
       +    try:
       +        import ctypes
       +        import ctypes.wintypes
       +
       +        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
       +        kernel32 = _get_win_kernel32()
       +        query_image = getattr(kernel32, "QueryFullProcessImageNameW", None)
       +        if query_image is None:
       +            return None
       +        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
       +        if not handle:
       +            return None
       +        try:
       +            buf_len = 32768
       +            buf = ctypes.create_unicode_buffer(buf_len)
       +            size = ctypes.wintypes.DWORD(buf_len)
       +            if query_image(handle, 0, buf, ctypes.byref(size)):
       +                image_path = buf.value
       +                if image_path:
       +                    return image_path
       +            return None
       +        finally:
       +            kernel32.CloseHandle(handle)
       +    except Exception:
       +        return None
       +
       +
        def _check_command_windows(pid: int, expected_script: str) -> Optional[bool]:
            if _script_is_generic(expected_script):
                return None
       +    image_path = _get_windows_process_image_path(pid)
       +    if image_path:
       +        image_basename = ntpath.basename(image_path)
       +        if image_basename:
       +            image_stem, _ = ntpath.splitext(image_basename)
       +            image_forms = {
       +                image_basename.lower(),
       +                _sanitize_script_name(image_basename).lower(),
       +            }
       +            if image_stem:
       +                image_forms.add(image_stem.lower())
       +                image_forms.add(_sanitize_script_name(image_stem).lower())
       +            if expected_script.lower() in image_forms:
       +                return True
            try:
                from pubrun.capture.subprocesses import disable_spy
                with disable_spy():
       @@ -329,7 +375,7 @@ def get_cpu_percent(pid: int) -> Optional[float]:

            On Linux, computes percent from /proc/<pid>/stat cumulative times
            against system uptime.  On macOS, reads from ``ps``.  On Windows,
       -    uses wmic.
       +    uses ``kernel32.GetProcessTimes``.

            Note: This is a point-in-time estimate, not a sampled interval.
            """
       @@ -598,6 +644,15 @@ def _get_win_kernel32() -> Any:
                                ctypes.wintypes.DWORD,
                            ]
                            k32_get_mem.restype = ctypes.wintypes.BOOL
       +                query_image = getattr(kernel32, "QueryFullProcessImageNameW", None)
       +                if query_image is not None:
       +                    query_image.argtypes = [
       +                        ctypes.wintypes.HANDLE,
       +                        ctypes.wintypes.DWORD,
       +                        ctypes.wintypes.LPWSTR,
       +                        ctypes.POINTER(ctypes.wintypes.DWORD),
       +                    ]
       +                    query_image.restype = ctypes.wintypes.BOOL
                        _WIN_KERNEL32 = kernel32
                    return _WIN_KERNEL32
            return ctypes.windll.kernel32  # type: ignore[attr-defined]
       ```
    2. `python3 -m mypy --platform win32 src/pubrun/capture/liveness.py` (exit 0):
       ```text
       Success: no issues found in 1 source file
       ```
    3. `python3 -m pytest tests/test_liveness.py -v -p randomly` (exit 0, `--randomly-seed=705035136`, includes unchanged `test_windows_wmic_helpers`):
       ```text
       collected 34 items
       tests/test_liveness.py::TestLivenessPlatformBranches::test_all_six_subprocess_helpers_bypass_subprocess_spy PASSED [ 82%]
       tests/test_liveness.py::TestLivenessPlatformBranches::test_windows_ctypes_pid_alive_start_time_and_overflow PASSED [ 85%]
       tests/test_liveness.py::TestLivenessPlatformBranches::test_windows_wmic_helpers PASSED [ 88%]
       tests/test_liveness.py::TestLivenessPlatformBranches::test_macos_ps_helpers PASSED [ 91%]
       ============================== 34 passed in 0.41s ==============================
       ```
  - Result: pass
- [x] V-04 validates E-04
  - Required evidence: Paste `git diff src/pubrun/capture/filesystem.py` showing the lock-guarded `_get_win_kernel32()` helper with explicit `argtypes`/`restype`, the fake-honoring branch, and calls from both `_classify_windows_path` and `_statvfs_metrics`. Also paste the `python -m mypy --platform win32 src/pubrun/capture/filesystem.py` output showing exit 0, and the passing `python -m pytest tests/test_capture_engine_bugs.py tests/test_env_capture.py -v -p randomly` output, which must include the existing `_classify_windows_path` tests unchanged.
  - Observed evidence:
    1. `git diff src/pubrun/capture/filesystem.py`:
       ```diff
       @@ -24,6 +24,58 @@ from typing import Dict, Any, List, Optional, Tuple
        logger = logging.getLogger("pubrun")

        _SYS_MODULES = sys.modules
       +_WIN_CTYPES_LOCK = threading.Lock()
       +_WIN_KERNEL32: Optional[Any] = None
       +
       +
       +def _get_win_kernel32() -> Any:
       +    """Return a kernel32 DLL handle with explicit argtypes/restype on Windows."""
       +    global _WIN_KERNEL32
       +    import ctypes
       +    import ctypes.wintypes
       +
       +    windll_obj = getattr(ctypes, "windll", None)
       +    windll_k32 = getattr(windll_obj, "kernel32", None)
       +    win_dll_cls = getattr(ctypes, "WinDLL", None)
       +    # Honor monkeypatched fake kernel32 objects in unit tests (on both Linux and
       +    # Windows), while caching a private WinDLL with explicit argtypes/restype in
       +    # real Windows execution.
       +    if win_dll_cls is not None and isinstance(windll_k32, win_dll_cls):
       +        cached = _WIN_KERNEL32
       +        if cached is not None:
       +            return cached
       +        with _WIN_CTYPES_LOCK:
       +            if _WIN_KERNEL32 is None:
       +                kernel32 = win_dll_cls("kernel32", use_last_error=True)
       +                kernel32.GetVolumePathNameW.argtypes = [
       +                    ctypes.wintypes.LPCWSTR,
       +                    ctypes.wintypes.LPWSTR,
       +                    ctypes.wintypes.DWORD,
       +                ]
       +                kernel32.GetVolumePathNameW.restype = ctypes.wintypes.BOOL
       +                kernel32.GetVolumeInformationW.argtypes = [
       +                    ctypes.wintypes.LPCWSTR,
       +                    ctypes.wintypes.LPWSTR,
       +                    ctypes.wintypes.DWORD,
       +                    ctypes.POINTER(ctypes.wintypes.DWORD),
       +                    ctypes.POINTER(ctypes.wintypes.DWORD),
       +                    ctypes.POINTER(ctypes.wintypes.DWORD),
       +                    ctypes.wintypes.LPWSTR,
       +                    ctypes.wintypes.DWORD,
       +                ]
       +                kernel32.GetVolumeInformationW.restype = ctypes.wintypes.BOOL
       +                kernel32.GetDriveTypeW.argtypes = [ctypes.wintypes.LPCWSTR]
       +                kernel32.GetDriveTypeW.restype = ctypes.wintypes.UINT
       +                kernel32.GetDiskFreeSpaceExW.argtypes = [
       +                    ctypes.wintypes.LPCWSTR,
       +                    ctypes.POINTER(ctypes.c_ulonglong),
       +                    ctypes.POINTER(ctypes.c_ulonglong),
       +                    ctypes.POINTER(ctypes.c_ulonglong),
       +                ]
       +                kernel32.GetDiskFreeSpaceExW.restype = ctypes.wintypes.BOOL
       +                _WIN_KERNEL32 = kernel32
       +            return _WIN_KERNEL32
       +    return ctypes.windll.kernel32  # type: ignore[attr-defined]
       @@ -210,9 +262,8 @@ def _classify_windows_path(path: str) -> Dict[str, Any]:
            drive. All are local metadata calls, so they respect the non-blocking constraint.
            """
            import ctypes
       -    from ctypes import wintypes
            DRIVE_REMOTE = 4
       -    k32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
       +    k32 = _get_win_kernel32()
       @@ -330,7 +381,8 @@ def _statvfs_metrics(path: str) -> Dict[str, Any]:
                free = ctypes.c_ulonglong(0)
                total = ctypes.c_ulonglong(0)
                avail = ctypes.c_ulonglong(0)
       -        ok = ctypes.windll.kernel32.GetDiskFreeSpaceExW(  # type: ignore[attr-defined]
       +        k32 = _get_win_kernel32()
       +        ok = k32.GetDiskFreeSpaceExW(
       ```
    2. `python3 -m mypy --platform win32 src/pubrun/capture/filesystem.py` (exit 0):
       ```text
       Success: no issues found in 1 source file
       ```
    3. `python3 -m pytest tests/test_capture_engine_bugs.py tests/test_env_capture.py -v -p randomly` (exit 0, `--randomly-seed=3082566301`, includes existing unchanged `_classify_windows_path` test `test_windows_dynamic_volume_buffer_for_long_path`):
       ```text
       collected 119 items
       tests/test_capture_engine_bugs.py::TestFilesystemCrossPlatformFixes::test_windows_dynamic_volume_buffer_for_long_path PASSED [ 36%]
       ============================= 119 passed in 3.40s ==============================
       ```
  - Result: pass
- [x] V-05 validates E-05
  - Required evidence: Paste the `python -m pytest tests/test_platform_capture_seams.py -v -p randomly` output. For each of the four behaviors in E-05 (including `_statvfs_metrics` and `_WIN_KERNEL32` cache reset in behavior (4)), name the passing test that pins it. Test names are pointers only; the behavior is the bar.
  - Observed evidence:
    1. `python3 -m pytest tests/test_platform_capture_seams.py -v -p randomly` (exit 0, `--randomly-seed=3133451733`):
       ```text
       collected 20 items
       tests/test_platform_capture_seams.py::TestWindowsFilesystemClassification::test_classify_windows_isolates_errors_and_skips_empty_paths PASSED [  5%]
       tests/test_platform_capture_seams.py::TestWindowsFilesystemClassification::test_classify_windows_path_remote_and_api_failures PASSED [ 10%]
       tests/test_platform_capture_seams.py::TestWindowsFilesystemClassification::test_private_cached_windll_sets_argtypes_without_mutating_global_kernel32 PASSED [ 15%]
       tests/test_platform_capture_seams.py::TestMacFilesystemMountTable::test_get_filesystem_darwin_timeout_returns_failed PASSED [ 20%]
       tests/test_platform_capture_seams.py::TestMacFilesystemMountTable::test_mac_mount_table_parses_spaces_and_skips_malformed PASSED [ 25%]
       tests/test_platform_capture_seams.py::TestLiveProbeSemaphoreSeam::test_live_probe_error_releases_injected_semaphore_not_global PASSED [ 30%]
       tests/test_platform_capture_seams.py::TestLiveProbeSemaphoreSeam::test_live_probe_exhausted_semaphore_returns_skipped PASSED [ 35%]
       tests/test_platform_capture_seams.py::TestProcPathSeams::test_read_proc_stat_cpu_times_seam_and_edge_cases PASSED [ 40%]
       tests/test_platform_capture_seams.py::TestProcPathSeams::test_get_proc_io_seam_and_edge_cases PASSED [ 45%]
       tests/test_platform_capture_seams.py::TestProcPathSeams::test_get_system_memory_seam_converts_kb_to_bytes PASSED [ 50%]
       tests/test_platform_capture_seams.py::TestProcPathSeams::test_parse_proc_mountinfo_seam_unescapes_and_skips_malformed PASSED [ 55%]
       tests/test_platform_capture_seams.py::TestProcPathSeams::test_parse_proc_mounts_seam_returns_pairs PASSED [ 60%]
       tests/test_platform_capture_seams.py::TestProcPathSeams::test_default_paths_work_without_arguments PASSED [ 65%]
       tests/test_platform_capture_seams.py::TestResourcesSystemMetricsAndPlatformRss::test_get_rss_darwin_uses_poll_timeout_and_handles_timeout PASSED [ 70%]
       tests/test_platform_capture_seams.py::TestResourcesSystemMetricsAndPlatformRss::test_system_metrics_aggregation PASSED [ 75%]
       tests/test_platform_capture_seams.py::TestResourcesSystemMetricsAndPlatformRss::test_set_poll_timeout_sets_and_resets_default PASSED [ 80%]
       tests/test_platform_capture_seams.py::TestResourcesSystemMetricsAndPlatformRss::test_windows_foreign_pid_cpu_delta_and_handle_cleanup PASSED [ 85%]
       tests/test_platform_capture_seams.py::TestResourcesSystemMetricsAndPlatformRss::test_get_cpu_percent_darwin_forces_lc_all_c PASSED [ 90%]
       tests/test_platform_capture_seams.py::TestResourcesSystemMetricsAndPlatformRss::test_get_rss_windows_ctypes_and_wmic_fallback PASSED [ 95%]
       tests/test_platform_capture_seams.py::TestWindowsLivenessImageQuerySeam::test_check_command_windows_native_image_match_inconclusive_and_wmic_fallback PASSED [100%]
       ============================== 20 passed in 0.10s ==============================
       ```
    2. Behavior mapping:
       - Behavior (1) Windows foreign-PID CPU delta, `OpenProcess` failure, and `CloseHandle` cleanup: `TestResourcesSystemMetricsAndPlatformRss::test_windows_foreign_pid_cpu_delta_and_handle_cleanup` (PASSED).
       - Behavior (2) macOS `_get_cpu_percent_darwin` `LC_ALL=C` env and `"12.5"` float parse: `TestResourcesSystemMetricsAndPlatformRss::test_get_cpu_percent_darwin_forces_lc_all_c` (PASSED).
       - Behavior (3) Windows `_check_command_windows` native `QueryFullProcessImageNameW` match without `wmic`, `None` (never `False`) on `python.exe` without `wmic`, and `wmic` fallback on native failure: `TestWindowsLivenessImageQuerySeam::test_check_command_windows_native_image_match_inconclusive_and_wmic_fallback` (PASSED).
       - Behavior (4) Plain fake `ctypes.windll.kernel32` behavior (`TestWindowsFilesystemClassification::test_classify_windows_path_remote_and_api_failures`, PASSED) and private cached `WinDLL` handle with `_WIN_KERNEL32` reset exercising both `_classify_windows_path` and `_statvfs_metrics` while leaving global `argtypes`/`restype` untouched (`TestWindowsFilesystemClassification::test_private_cached_windll_sets_argtypes_without_mutating_global_kernel32`, PASSED).
  - Result: pass
- [x] V-06 validates E-06
  - Required evidence: Paste `git diff src/pubrun/capture/resources.py` showing `env={**os.environ, "LC_ALL": "C"}` in `_get_cpu_percent_darwin` (or confirm it was already landed by `ohej4n` E-07), the `python -m mypy --platform darwin src/pubrun/capture/resources.py src/pubrun/capture/liveness.py src/pubrun/capture/filesystem.py src/pubrun/exec_wrapper/identity.py` output showing exit 0, and the passing `pytest` line for E-05 behavior (2).
  - Observed evidence:
    1. Confirmed already landed by sibling plan `ohej4n` E-07 in `src/pubrun/capture/resources.py::_get_cpu_percent_darwin` (lines 333-339):
       ```python
                   out = subprocess.check_output(
                       ["ps", "-o", "%cpu=", "-p", str(pid)],
                       text=True,
                       stderr=subprocess.DEVNULL,
                       timeout=_poll_timeout,
                       env={**os.environ, "LC_ALL": "C"},
                   )
       ```
    2. `python3 -m mypy --platform darwin src/pubrun/capture/resources.py src/pubrun/capture/liveness.py src/pubrun/capture/filesystem.py src/pubrun/exec_wrapper/identity.py` (exit 0):
       ```text
       Success: no issues found in 4 source files
       ```
    3. Passing `pytest` line for E-05 behavior (2):
       ```text
       tests/test_platform_capture_seams.py::TestResourcesSystemMetricsAndPlatformRss::test_get_cpu_percent_darwin_forces_lc_all_c PASSED [ 90%]
       ```
  - Result: pass
- [x] V-07 validates E-07
  - Required evidence: Paste the `python -m pytest tests/test_exec_identity.py tests/test_exec_runner.py -v -p randomly` output. Name the passing tests for the mocked-`win32` `PATHEXT` case and the `C:tool` classification case, and show the Windows-only test as `SKIPPED` on a non-Windows executor (or `PASSED` on Windows).
  - Observed evidence:
    1. `python3 -m pytest tests/test_exec_identity.py tests/test_exec_runner.py -v -p randomly` (exit 0, `--randomly-seed=1976897761`):
       ```text
       collected 56 items
       tests/test_exec_identity.py::TestResolveExecutable::test_native_windows_relative_pathext_resolution SKIPPED [ 50%]
       tests/test_exec_identity.py::TestResolveExecutable::test_win32_pathext_and_drive_relative_resolution PASSED [ 62%]
       ======================== 55 passed, 1 skipped in 8.97s =========================
       ```
    2. Behavior mapping:
       - Mocked-`win32` `PATHEXT` resolution (`tmp_path/tool` -> `tmp_path/tool.cmd`, directory skipping, exit 127 on missing) and `C:tool` drive-relative path-qualified classification (returns 127 `executable not found: C:tool` without calling `shutil.which` / searching `PATH`): `TestResolveExecutable::test_win32_pathext_and_drive_relative_resolution` (PASSED).
       - Native Windows `.\tool` -> `tool.cmd` test: `TestResolveExecutable::test_native_windows_relative_pathext_resolution` (`SKIPPED` on this Linux executor; runs on Windows CI matrix Python 3.8 through 3.14).
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans. Read the `ohej4n` cross-plan overlap note under Project conventions before editing.
2. **Scope fence:** Declared scope is the six paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them, and report Windows-only tests skipped on another platform as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit mcm1er -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize mcm1er`.
