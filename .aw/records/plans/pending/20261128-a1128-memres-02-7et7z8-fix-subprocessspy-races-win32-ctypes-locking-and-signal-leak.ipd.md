# IPD: Fix SubprocessSpy races, Win32 ctypes locking, and signal leaks

- Date: 2026-11-28
- Kind: child
- Concern: memory-resources
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/subprocesses.py, src/pubrun/capture/hardware.py, src/pubrun/capture/signals.py, tests/test_capture_engine_bugs.py, tests/test_hardware.py, tests/test_signals.py
- Item-Dependencies: none
- Status: to-review
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-memres
- Order: 2
- Highest E allocated: 04
- Author: Antigravity
- Id: 7et7z8

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess memory-resources (Antigravity): assessed; proposed 3 changes (MEM-04, MEM-06, MEM-07)

## Goal

Eliminate concurrency races and object-retention leaks in `SubprocessSpy`, Windows `ctypes` hardware capture, and `SignalExitCapture` across repeated runs and multithreaded workloads.

```mermaid
flowchart LR
    T1["Concurrent worker threads"] --> Spy["SubprocessSpy._lock<br/>Atomic cap check & drain/uninstall sync"]
    T2["pubrun-hw threads (up to 4)"] --> Win["hardware._WIN_HW_LOCK<br/>Double-checked Win32 ctypes init"]
    Runs["Repeated start()/stop() cycles<br/>with 3rd-party wrappers"] --> Sig["SignalExitCapture trampoline<br/>O(1) chain depth & config release"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item addresses one module's concurrency or retention bug and maps 1:1 to a `V-*` check. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Capture-engine concurrency and lifetime fixes (`MEM-04`, `MEM-06`, `MEM-07`)

- [ ] E-01 Fix `SubprocessSpy` TOCTOU cap bypass, `_drain()`/`uninstall()` queue race, unbounded deques, and retained `_config` in `src/pubrun/capture/subprocesses.py`
  - Depends on: none
  - Expected outcome: `_patched_popen_init` (both spawn-failure and spawn-success paths) and `_patched_os_system` re-check `len(cls._records) < cls._max_records` while holding `cls._lock` before appending (setting `cls._truncated = True` if full); `pending_exits` and `pending_running` are created as bounded `collections.deque(maxlen=...)` (e.g., `max(1024, max_records * 2)`); `_drain()` acquires `cls._lock` (via `finalization_lock(cls._lock, 0.25)`) before checking `state["active"]` and re-extending `pending_running` so concurrent `uninstall()` cannot leave resurrected `Popen` objects trapped in `state["pending_running"]`; `SubprocessSpy.uninstall()` sets `cls._config = None`.
  - Execution state: pending

- [ ] E-02 Synchronize lazy Windows `ctypes` singleton initialization in `src/pubrun/capture/hardware.py`
  - Depends on: none
  - Expected outcome: A module-level `_WIN_HW_LOCK = threading.Lock()` guards lazy creation and caching of `_WIN_MEMORYSTATUSEX`, `_WIN_KERNEL32`, `_WIN_DISPLAY_DEVICEW`, and `_WIN_USER32` inside `_get_win_memorystatusex_cls`, `_get_win_display_devicew_cls`, `_get_windows_memory_bytes_native`, and `_get_windows_gpus_native` (matching `_WIN_RSS_LOCK` in `capture/resources.py` and `_WIN_CTYPES_LOCK` in `capture/liveness.py`), ensuring concurrent `pubrun-hw` threads always observe the same `Structure` class and `WinDLL` `argtypes`.
  - Execution state: pending

- [ ] E-03 Prevent unbounded `SignalExitCapture` wrapper chains and release `_config` on `uninstall()` in `src/pubrun/capture/signals.py`
  - Depends on: none
  - Expected outcome: `SignalExitCapture.uninstall()` clears `self._config = None`; repeated `install()`/`uninstall()` cycles in the presence of third-party wrappers on `sys.excepthook`, `sys.exit`, or OS signal handlers reuse a single process-level trampoline (or weakref-backed delegate) per hook rather than stacking dead closures that pin previous `SignalExitCapture` instances and deepen the call stack indefinitely, while still preserving identity-guarded restoration and post-uninstall `get_records()` reads on the uninstalled instance.
  - Execution state: pending

### Task group 2: Behavioral regression tests

- [ ] E-04 Add behavioral concurrency and leak tests in `tests/test_capture_engine_bugs.py`, `tests/test_hardware.py`, and `tests/test_signals.py`
  - Depends on: E-01, E-02, E-03
  - Expected outcome: Observable tests verify (a) concurrent `Popen`/`os.system` calls near `max_records` never exceed `max_records` and set `truncated`, `_drain()` racing with `uninstall()` leaves `pending_running` empty, pending queues stay bounded, and `SubprocessSpy._config` is `None` after `uninstall()`, (b) concurrent calls to Windows `ctypes` helpers in `hardware.py` (exercised with mocked `ctypes` on any OS) initialize singletons once and return identical Structure classes, and (c) repeated `SignalExitCapture.install()`/`uninstall()` cycles interleaved with third-party wrappers keep wrapper chain depth O(1) and allow prior uninstalled `SignalExitCapture` instances to be garbage-collected (verified with `weakref.ref` + `gc.collect()`). All targeted tests and full `pytest tests/ -q` pass.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/capture/resources.py` (`_WIN_RSS_LOCK`) and `src/pubrun/capture/liveness.py` (`_WIN_CTYPES_LOCK`) establish the house pattern for locking lazy Win32 `ctypes` initialization.
- `SubprocessSpy._disarm_in_child()` already clears `cls._config = None`, confirming `_config` is not needed after disarm/uninstall.
- `SignalExitCapture` signal shims must remain lock-free in signal-handler context (see `src/pubrun/capture/signals.py` comment on lock-free `list.append` and `_set_exit`), and callers may read `sig_cap.get_records()` after `uninstall()`, so `_signals_received` must remain readable on a live reference while the hook trampoline must not strongly pin uninstalled instances.

## Findings

| ID | Severity | Remediation Risk | Persona | Area | Summary |
|---|---|---|---|---|---|
| MEM-04 | High | Low | Software Engineer | `src/pubrun/capture/subprocesses.py` | `SubprocessSpy` checks `max_records` before releasing `_lock` and appends without re-checking; `_drain()` re-inserts `still_running` outside `_lock` (racing `uninstall()`); pending queues are unbounded; `uninstall()` retains `cls._config`. |
| MEM-06 | Medium | Low | Software Engineer | `src/pubrun/capture/hardware.py` | Lazy Win32 `ctypes` `Structure`/`WinDLL` singletons initialize without a lock across concurrent `pubrun-hw` threads. |
| MEM-07 | Medium | Low | Software Engineer | `src/pubrun/capture/signals.py` | Repeated `install()`/`uninstall()` cycles with third-party wrappers accumulate dead closures pinning `SignalExitCapture` + `_config` + `_signals_received` and growing call-stack depth. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/subprocesses.py` (`SubprocessSpy`)**:
   - Validate `max_records` (non-negative int, rejecting `bool`) and initialize `pending_exits` and `pending_running` with bounded `maxlen = max(1024, max_records * 2)`.
   - In `_patched_popen_init` (exception and success paths) and `_patched_os_system`, re-check `len(cls._records) >= cls._max_records` under `cls._lock` before appending; if reached, set `cls._truncated = True` and skip recording.
   - In `_drain()`, re-insert `still_running` into `pending_running` only while holding `finalization_lock(cls._lock, 0.25)` and verifying `state["active"]` is still True.
   - In `uninstall()`, set `cls._config = None`.
2. **`src/pubrun/capture/hardware.py`**:
   - Add `_WIN_HW_LOCK = threading.Lock()`.
   - Protect `_WIN_MEMORYSTATUSEX`, `_WIN_DISPLAY_DEVICEW`, `_WIN_KERNEL32`, and `_WIN_USER32` initialization with `_WIN_HW_LOCK` using double-checked locking so `Structure` class creation and `argtypes` binding are atomic across threads.
3. **`src/pubrun/capture/signals.py` (`SignalExitCapture`)**:
   - Clear `self._config = None` in `uninstall()`.
   - Store a weak reference to the active `SignalExitCapture` (or route through a single process-level active-capture trampoline per hook that delegates to the currently active capture and chains once to the original underlying handler) so third-party wrappers installed mid-run neither pin uninstalled `SignalExitCapture` instances nor grow wrapper chain depth across runs. Preserve lock-free signal handler execution and identity-guarded restoration when no third-party wrapper intervened.

## Deferred / out of scope (with reason)

- `MEM-01`, `MEM-02`, `MEM-03`, `MEM-05`: owned by child plan `561xy8`.
  - Carrier: 561xy8
- `MEM-08`, `MEM-09`, `MEM-10`: owned by child plan `15v5mh`.
  - Carrier: 15v5mh
- `MEM-11`: deferred at Set level in orchestrator `skc8er` (see `.aw/workflow-artifacts/assess-memory-resources/20261128-230700/decisions.md`).
  - Carrier: skc8er

## Scope check

- Over-scope: none.
- Under-scope: none. All three findings (`MEM-04`, `MEM-06`, `MEM-07`) have concrete edits and behavioral verification tests.

## Required tests / validation

- Run targeted suites: `pytest tests/test_capture_engine_bugs.py tests/test_hardware.py tests/test_signals.py -q`
- Run full regression suite: `pytest tests/ -q`
- Verify observable runtime outcomes (record counts, thread safety, `weakref` collection, call depth) with zero source-inspecting tests.

## Spec / documentation sync

N/A: internal concurrency and memory-retention hardening with no public API, CLI, or schema changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/capture/subprocesses.py` showing locked cap re-check, synchronized `_drain()` re-insertion, bounded pending deques, and `cls._config = None` in `uninstall()`, plus pasted `pytest tests/test_capture_engine_bugs.py -q` output verifying concurrent spawns stay at `<= max_records`, `_drain()`/`uninstall()` race leaves no trapped objects, and `_config` is cleared.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/capture/hardware.py` showing `_WIN_HW_LOCK` guarding all four Win32 `ctypes` singletons, plus pasted `pytest tests/test_hardware.py -q` output verifying concurrent threads share one `Structure` class and one `WinDLL` instance.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/capture/signals.py` showing `_config` cleanup and O(1) trampoline/weakref delegation, plus pasted `pytest tests/test_signals.py -q` output verifying repeated `install()`/`uninstall()` cycles with third-party wrappers do not leak `SignalExitCapture` instances (via `weakref.ref` + `gc.collect()`) and do not grow wrapper depth.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted output of `pytest tests/test_capture_engine_bugs.py tests/test_hardware.py tests/test_signals.py -q` AND pasted output of full `pytest tests/ -q` showing all tests passing.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not modify code or commit until a human sets `- Status: approved` and all blocking open questions are resolved. Scope fence: edits should stay within `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified at finalization (`--scope-reason` / `--scope-ack`). Hard-MUST honesty rule: paste the actual runner output for every test and validation check (never claim success you did not run). Commit only the paths you modified via `aw commit` and never push without explicit human instruction. Lifecycle transition: when run by a runner, the runner owns `aw ipd finalize`; when executed directly by an agent, run `aw ipd finalize` only after every `E-*` is `performed` and every `V-*` is `pass`.
