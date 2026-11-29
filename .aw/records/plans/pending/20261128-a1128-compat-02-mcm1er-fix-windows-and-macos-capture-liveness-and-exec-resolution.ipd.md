# IPD: Fix Windows and macOS capture, liveness, and exec resolution

- Date: 2026-11-28
- Kind: child
- Concern: compatibility
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/resources.py, src/pubrun/capture/liveness.py, src/pubrun/capture/filesystem.py, src/pubrun/exec_wrapper/identity.py, tests/test_platform_capture_seams.py, tests/test_exec_identity.py
- Item-Dependencies: none
- Status: to-review
- Short-Description: Add Windows foreign-PID CPU polling, PATHEXT/drive-relative exec resolution, non-wmic command check, private WinDLL in filesystem, and macOS LC_ALL=C.
- Work-Kind: bug
- Priority: high
- Set: a1128-compat
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: mcm1er

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess compatibility (Antigravity): assessed; proposed 5 findings (`COMPAT-02` through `COMPAT-06`) with 5 execution items

## Goal

Close five cross-platform Windows and macOS compatibility defects in resource telemetry, liveness verification, filesystem probing, and `pubrun exec` executable resolution so `pubrun` behaves accurately on modern Windows (including Windows 11 24H2 and Server 2025 without `wmic`) and non-English macOS locales.

```mermaid
flowchart TD
    WIN["Windows runtime seams"] --> R1["resources.py: GetProcessTimes foreign-PID CPU delta"]
    WIN --> L1["liveness.py: QueryFullProcessImageNameW before wmic"]
    WIN --> F1["filesystem.py: private cached WinDLL kernel32"]
    WIN --> E1["exec_wrapper/identity.py: PATHEXT + drive-relative resolution"]
    MAC["macOS runtime seam"] --> R2["resources.py: ps with LC_ALL=C"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Resource watcher CPU telemetry on Windows and macOS

- [ ] E-01 Implement Windows foreign-PID CPU delta polling and add `LC_ALL=C` to macOS `ps` polling in `src/pubrun/capture/resources.py`
  - Depends on: none
  - Expected outcome: `ResourceWatcher._poll_cpu` computes non-zero CPU percentages for foreign PIDs (`self._root_pid is not None`) on `win32` via `kernel32.GetProcessTimes` deltas (using a private cached `WinDLL("kernel32", use_last_error=True)` handle with explicit `argtypes`/`restype`, no blocking sleeps, graceful `0.0` fallback on access denied or exited PID), and `_get_cpu_percent_darwin` passes `env={**os.environ, "LC_ALL": "C"}` to `ps` so decimal parsing works under comma-decimal locales.
  - Execution state: pending

### Task group 2: Windows `pubrun exec` resolution, non-`wmic` liveness, and private `WinDLL`

- [ ] E-02 Support `PATHEXT` and drive-relative paths in `resolve_executable` in `src/pubrun/exec_wrapper/identity.py`
  - Depends on: none
  - Expected outcome: On `win32`, `resolve_executable` recognizes drive-prefixed tokens (such as `C:tool.exe`) as path-qualified via `os.path.splitdrive`, and when a path-qualified token does not match an exact filename (`os.path.exists(cmd0)` is False), delegates to `shutil.which(cmd0)` so `.\tool`, `bin\solver`, and `C:tool` resolve `.exe`/`.cmd`/`.bat` via `PATHEXT` instead of returning exit 127.
  - Execution state: pending
- [ ] E-03 Add native Windows `QueryFullProcessImageNameW` command verification before `wmic` fallback and fix stale docstring in `src/pubrun/capture/liveness.py`
  - Depends on: none
  - Expected outcome: `_check_command_windows` queries the process image path via `QueryFullProcessImageNameW` on the existing private `_get_win_kernel32()` handle first (matching script/executable basename or normalized stem without requiring `wmic`), falls back to `wmic` only when native query is unavailable or inconclusive (such as `python.exe` running a script name not present in the executable path), and `get_cpu_percent` docstring accurately documents `GetProcessTimes` instead of `wmic`.
  - Execution state: pending
- [ ] E-04 Replace global `ctypes.windll.kernel32` calls with a private cached `WinDLL` helper in `src/pubrun/capture/filesystem.py`
  - Depends on: none
  - Expected outcome: `_classify_windows_path` and `_statvfs_metrics` use a thread-safe cached `_get_win_kernel32()` helper built from `ctypes.WinDLL("kernel32", use_last_error=True)` with explicit `argtypes` and `restype` for `GetVolumePathNameW`, `GetVolumeInformationW`, `GetDriveTypeW`, and `GetDiskFreeSpaceExW` (removing the unused `wintypes` import and never mutating the process-global `ctypes.windll.kernel32`).
  - Execution state: pending

### Task group 3: Cross-platform behavioral seam tests

- [ ] E-05 Add behavioral tests covering all five fixes in `tests/test_platform_capture_seams.py` and `tests/test_exec_identity.py`
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `tests/test_platform_capture_seams.py` verifies Windows foreign-PID CPU delta calculation in `ResourceWatcher._poll_cpu`, `LC_ALL=C` in `_get_cpu_percent_darwin`, `QueryFullProcessImageNameW` behavior when `wmic` is absent (`FileNotFoundError`) in `_check_command_windows`, and private `WinDLL` usage with explicit signatures in `filesystem.py`; `tests/test_exec_identity.py` verifies `PATHEXT` resolution for `.\tool` / `bin\solver` and drive-relative `C:tool` paths under mocked `win32`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/capture/liveness.py::_get_win_kernel32` and `src/pubrun/capture/resources.py` isolate Windows APIs behind a lock-guarded private `ctypes.WinDLL("kernel32", use_last_error=True)` with explicit `argtypes`/`restype` to avoid mutating global `ctypes.windll`.
- `src/pubrun/capture/liveness.py::_get_cpu_macos` sets `env={**os.environ, "LC_ALL": "C"}` when invoking `ps` on macOS.
- `tests/test_platform_capture_seams.py` exercises platform-specific seams across Linux, macOS, and Windows via monkeypatching without requiring native OS runners for every seam.
- Tests must assert on observable outputs and behavior (no AST/source-inspection pinning).

## Findings

| ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| `COMPAT-02` | High | Low (Functionality) | Operator | `ResourceWatcher._poll_cpu` returns `0.0` unconditionally for foreign PIDs (`pubrun exec`) on Windows despite native `GetProcessTimes` support already existing in `liveness.py`. |
| `COMPAT-03` | Medium | Low (Functionality) | Power User / Integrator | `resolve_executable` in `src/pubrun/exec_wrapper/identity.py` skips `PATHEXT` for relative/explicit paths (`.\tool`, `bin\solver`) on Windows and does not recognize drive-relative paths (`C:tool.exe`). |
| `COMPAT-04` | Medium | Low (Functionality) | Operator | `liveness._check_command_windows` relies exclusively on removed `wmic` (gone in Windows 11 24H2 / Server 2025), and `get_cpu_percent` docstring still states Windows uses `wmic`. |
| `COMPAT-05` | Medium | Low (Functionality) | Operator | `resources._get_cpu_percent_darwin` calls `ps` without `LC_ALL=C`, causing `float()` `ValueError` and `0.0` CPU readings under comma-decimal macOS locales. |
| `COMPAT-06` | Medium | Low (Complexity) | Software Engineer | `filesystem._classify_windows_path` and `_statvfs_metrics` call global `ctypes.windll.kernel32` without `argtypes`/`restype` or a private `WinDLL` handle. |

## Proposed changes (ordered, validatable)

1. `src/pubrun/capture/resources.py`:
   - Add a Windows foreign-PID CPU delta reader using `kernel32.GetProcessTimes` on a private cached `WinDLL` (tracking previous `(kernel+user, wall_mono)` per PID so polls never sleep) and wire it into `ResourceWatcher._poll_cpu` when `sys.platform == "win32"` and `self._root_pid is not None`.
   - Pass `env={**os.environ, "LC_ALL": "C"}` in `_get_cpu_percent_darwin`.
2. `src/pubrun/exec_wrapper/identity.py`:
   - Extend `_has_path_separator` (or add `_is_path_qualified`) to include Windows drive-prefixed tokens (`os.path.splitdrive(token)[0]`) on `win32`.
   - In `resolve_executable`, when a path-qualified token does not exist verbatim on `win32`, try `shutil.which(cmd0)` before returning not-found so `PATHEXT` extensions resolve consistently.
3. `src/pubrun/capture/liveness.py`:
   - Configure `QueryFullProcessImageNameW` on `_get_win_kernel32()` and query the process image path in `_check_command_windows` first; return `True` if the image basename/stem matches the expected executable/script, return `False` if it clearly names an unrelated non-interpreter executable, and fall back to `wmic` only when the image is an interpreter (such as `python.exe`) or the Win32 call fails.
   - Update `get_cpu_percent` docstring to reference `kernel32.GetProcessTimes`.
4. `src/pubrun/capture/filesystem.py`:
   - Add a thread-safe cached `_get_win_kernel32()` helper using `ctypes.WinDLL("kernel32", use_last_error=True)` with explicit `argtypes` and `restype` for `GetVolumePathNameW`, `GetVolumeInformationW`, `GetDriveTypeW`, and `GetDiskFreeSpaceExW`, and remove the unused `wintypes` import.
5. `tests/test_platform_capture_seams.py` and `tests/test_exec_identity.py`:
   - Add deterministic unit tests for all five behaviors.

## Deferred / out of scope (with reason)

None in this child plan.

## Scope check

- Over-scope: none. Limited strictly to the four platform seam modules and their two test suites.
- Under-scope: none. Covers all five Windows/macOS runtime findings (`COMPAT-02` through `COMPAT-06`).

## Required tests / validation

Run `pytest tests/test_platform_capture_seams.py tests/test_platform_type_guards.py tests/test_exec_identity.py tests/test_exec_runner.py -v`, plus `mypy --platform win32 src/pubrun/capture/resources.py src/pubrun/capture/liveness.py src/pubrun/capture/filesystem.py src/pubrun/exec_wrapper/identity.py` and `mypy --platform darwin src/pubrun/capture/resources.py`.

## Spec / documentation sync

N/A: `README.md` already documents that Windows uses `ctypes` (`kernel32`) for liveness and CPU; this plan brings `resources.py`, `liveness.py`, `filesystem.py`, and `exec_wrapper/identity.py` in line with that contract.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff src/pubrun/capture/resources.py` showing Windows foreign-PID `GetProcessTimes` delta polling and `LC_ALL=C` in `_get_cpu_percent_darwin`, plus `mypy --platform win32` and `mypy --platform darwin` output on `src/pubrun/capture/resources.py`.
  - Observed evidence:
  - Result: pending
- [ ] V-02 validates E-02
  - Required evidence: Paste `git diff src/pubrun/exec_wrapper/identity.py` and the passing `pytest tests/test_exec_identity.py -v` output covering Windows `PATHEXT` and drive-relative paths.
  - Observed evidence:
  - Result: pending
- [ ] V-03 validates E-03
  - Required evidence: Paste `git diff src/pubrun/capture/liveness.py` showing `QueryFullProcessImageNameW` and the updated `get_cpu_percent` docstring, plus `mypy --platform win32 src/pubrun/capture/liveness.py` exit 0 output.
  - Observed evidence:
  - Result: pending
- [ ] V-04 validates E-04
  - Required evidence: Paste `git diff src/pubrun/capture/filesystem.py` showing private cached `WinDLL` with explicit `argtypes`/`restype`, plus `mypy --platform win32 src/pubrun/capture/filesystem.py` exit 0 output.
  - Observed evidence:
  - Result: pending
- [ ] V-05 validates E-05
  - Required evidence: Paste the full `pytest tests/test_platform_capture_seams.py tests/test_platform_type_guards.py tests/test_exec_identity.py tests/test_exec_runner.py -v` runner output showing all new and existing tests passing.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution requires human approval. Commit only modified Scope-Paths through `aw commit`, paste actual test runner output in Observed evidence, and transition this IPD to `.aw/records/plans/executed/` only after all `E-*` and `V-*` gates pass.
