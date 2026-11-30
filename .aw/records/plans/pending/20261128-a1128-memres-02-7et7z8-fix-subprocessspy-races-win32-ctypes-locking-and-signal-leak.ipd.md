# IPD: Fix SubprocessSpy races, Win32 ctypes locking, and signal leaks

- Date: 2026-11-28
- Kind: child
- Concern: memory-resources
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/subprocesses.py, src/pubrun/capture/hardware.py, src/pubrun/capture/signals.py, tests/test_capture_engine_bugs.py, tests/test_hardware.py, tests/test_signals.py
- Item-Dependencies: none
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-memres
- Order: 2
- Highest E allocated: 04
- Author: Antigravity
- Id: 7et7z8
- Approval: 2026-11-30, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-003, PR-004, PR-005, PR-006, PR-007; review record `.aw/records/reviews/20261128-a1128-memres-02-7et7z8-fix-subprocessspy-races-win32-ctypes-locking-and-signal-leak.review.md`
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess memory-resources (Antigravity): assessed; proposed 3 changes (MEM-04, MEM-06, MEM-07)

## Goal

Eliminate concurrency races and object-retention leaks in `SubprocessSpy`, Windows `ctypes` hardware capture, and `SignalExitCapture` across repeated runs and multithreaded workloads.

```mermaid
flowchart LR
    T1["Concurrent worker threads"] --> Spy["SubprocessSpy._lock<br/>Atomic cap re-check & guarded drain/uninstall sync"]
    T2["pubrun-hw threads (up to 4)"] --> Win["hardware._WIN_HW_LOCK<br/>Non-nested double-checked Win32 ctypes init"]
    Runs["Repeated start()/stop() cycles<br/>with 3rd-party wrappers"] --> Sig["SignalExitCapture weakref shims<br/>In-place top reuse, cycle-free chain & config release"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item addresses one module's concurrency or retention bug and maps 1:1 to a `V-*` check. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Cross-cutting coordination rule: pending plan `8g5pa9` E-01 (Set `a1128-edge`, Order 1) also modifies `src/pubrun/capture/signals.py` (`SignalExitCapture._make_handler`, `uninstall`, `_finalize_active_run`, `_LETHAL_SIGNALS`). Before executing `E-03`, inspect the current `src/pubrun/capture/signals.py`: if `8g5pa9` has already landed, preserve its `in_signal_finalization()` early-return guards, deferred `_restore_signal_handlers()`, and `_terminating_signal` tracking.

### Task group 1: Capture-engine concurrency and lifetime fixes (`MEM-04`, `MEM-06`, `MEM-07`)

- [ ] E-01 Fix `SubprocessSpy` Time-of-Check to Time-of-Use (TOCTOU) cap bypass, `_drain()`/`uninstall()` queue race, unbounded deques, and retained `_config` in `src/pubrun/capture/subprocesses.py`
  - Depends on: none
  - Expected outcome: `SubprocessSpy.install()` normalizes invalid `max_records` (non-`int`, `bool`, or `< 0`) to default `5000` without raising into host code, and initializes `pending_exits` and `pending_running` as bounded `collections.deque(maxlen=min(max(1024, max_records * 2), 65536))`; `_patched_popen_init` (both spawn-failure and spawn-success paths) and `_patched_os_system` re-check `len(cls._records) >= cls._max_records` while holding `cls._lock` before appending (setting `cls._truncated = True`, skipping append, leaving unrecorded `Popen` objects unattached to `_pubrun_state`/`_pubrun_rec`/`_pubrun_idx`, and tracking a `recorded` flag in `_patched_os_system` so post-call exit updates skip unrecorded runs); `_drain()` acquires `cls._lock` via `with finalization_lock(cls._lock, 0.25) as acquired:` and re-extends `pending_running` ONLY when `acquired and state["active"]` so neither concurrent `uninstall()` nor a lock-timeout during lethal-signal finalization can trap resurrected `Popen` objects; and both `SubprocessSpy.uninstall()` and `SubprocessSpy.install()`'s failure rollback clear `cls._config = None`.
  - Execution state: pending

- [ ] E-02 Synchronize lazy Windows `ctypes` singleton initialization in `src/pubrun/capture/hardware.py`
  - Depends on: none
  - Expected outcome: `src/pubrun/capture/hardware.py` imports `threading` and defines a module-level `_WIN_HW_LOCK = threading.Lock()` guarding lazy double-checked creation and caching of `_WIN_MEMORYSTATUSEX`, `_WIN_DISPLAY_DEVICEW`, `_WIN_KERNEL32`, and `_WIN_USER32` inside `_get_win_memorystatusex_cls`, `_get_win_display_devicew_cls`, `_get_windows_memory_bytes_native`, and `_get_windows_gpus_native` (matching `_WIN_RSS_LOCK` in `src/pubrun/capture/resources.py` and `_WIN_CTYPES_LOCK` in `src/pubrun/capture/liveness.py`), keeping `_get_win_memorystatusex_cls()` and `_get_win_display_devicew_cls()` calls outside the `_WIN_KERNEL32` / `_WIN_USER32` `with _WIN_HW_LOCK:` blocks so the non-reentrant lock cannot self-deadlock, and ensuring concurrent `pubrun-hw` threads observe one `Structure` class and one `WinDLL` instance with atomically configured `argtypes`/`restype`.
  - Execution state: pending

- [ ] E-03 Prevent `SignalExitCapture` strong-reference leaks and redundant wrapper stacking without recursion cycles, and release `_config` on `uninstall()`, in `src/pubrun/capture/signals.py`
  - Depends on: none
  - Expected outcome: `SignalExitCapture.uninstall()` clears `self._config = None`; every installed hook shim (`_make_handler`, `_install_excepthook`, `_install_sys_exit`) holds a mutable slot containing `weakref.ref(self)` (never a strong reference to `self` or `self._config`) plus the captured `prev` handler and carries a private marker attribute; on `install()`, if the currently installed hook at the top of `sys.excepthook`, `sys.exit`, or `signal.getsignal(signum)` is already a `pubrun` shim, its weakref slot is rebound in place to `weakref.ref(self)` (zero new closure added); otherwise a fresh thin weakref-backed shim wrapping `prev` is installed (guaranteeing zero recursion cycle even when an intervening third-party wrapper `TP` wraps an earlier `pubrun` shim, and still capturing hooks when `TP` replaced rather than wrapped an earlier shim); on `uninstall()`, the shim's weakref slot is cleared so uninstalled `SignalExitCapture` instances are immediately eligible for garbage collection while preserving lock-free signal-handler execution, identity-guarded restoration of `prev`, and post-uninstall `get_records()` reads on live references.
  - Execution state: pending

### Task group 2: Behavioral regression tests

- [ ] E-04 Add behavioral concurrency, cycle-freedom, and leak tests in `tests/test_capture_engine_bugs.py`, `tests/test_hardware.py`, and `tests/test_signals.py`
  - Depends on: E-01, E-02, E-03
  - Expected outcome: Observable tests verify: (a) concurrent `Popen`/`os.system` calls near `max_records` never exceed `max_records` and set `truncated`, invalid `max_records` (`True`, `-1`, `"bad"`) falls back safely without crashing, `_drain()` racing with `uninstall()` leaves `pending_running` empty, pending queues stay bounded, and `SubprocessSpy._config` is `None` after `uninstall()`; (b) concurrent calls to Windows `ctypes` helpers in `hardware.py` (exercised with mocked `ctypes` on any Operating System (OS)) initialize singletons once without deadlocking and return identical `Structure` classes and `WinDLL` instances; and (c) repeated `SignalExitCapture.install()`/`uninstall()` cycles interleaved with a third-party wrapper `TP` (installed once and remaining across cycles, and also installed per cycle) keep call-stack depth bounded for persistent `TP`, never trigger `RecursionError` when `sys.excepthook`, `sys.exit`, or a signal fires after Run 2 installs over `TP`, still capture when `TP` replaces rather than wraps a hook, preserve `get_records()` on live uninstalled references, and allow prior uninstalled `SignalExitCapture` instances to be garbage-collected (verified with `weakref.ref` + `gc.collect()`). All targeted tests and full `pytest tests/ -q` pass.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/capture/resources.py::_WIN_RSS_LOCK` and `src/pubrun/capture/liveness.py::_WIN_CTYPES_LOCK` establish the house pattern for locking lazy Win32 `ctypes` initialization.
- `src/pubrun/capture/subprocesses.py::SubprocessSpy._disarm_in_child` already clears `cls._config = None`, confirming `_config` is not needed after disarm/uninstall.
- `SignalExitCapture` signal shims must remain lock-free in signal-handler context (see `src/pubrun/capture/signals.py::_make_handler` and `_set_exit`), and callers may read `sig_cap.get_records()` after `uninstall()`, so `_signals_received` must remain readable on a live reference while installed hook shims must hold only a `weakref.ref` (cleared on `uninstall()`).
- Cross-Set overlap: pending plan `8g5pa9` E-01 (Set `a1128-edge`, Order 1) also modifies `src/pubrun/capture/signals.py`.

## Findings

| ID | Severity | Remediation Risk | Persona | Area | Summary |
|---|---|---|---|---|---|
| MEM-04 | High | Low | Software Engineer | `src/pubrun/capture/subprocesses.py` | `SubprocessSpy` checks `max_records` before releasing `_lock` and appends without re-checking; `_drain()` re-inserts `still_running` outside `_lock` (racing `uninstall()`); pending queues are unbounded; `uninstall()` (and `install()` rollback) retains `cls._config`. |
| MEM-06 | Medium | Low | Software Engineer | `src/pubrun/capture/hardware.py` | Lazy Win32 `ctypes` `Structure`/`WinDLL` singletons initialize without a lock across concurrent `pubrun-hw` threads. |
| MEM-07 | Medium | Low | Software Engineer | `src/pubrun/capture/signals.py` | Repeated `install()`/`uninstall()` cycles with third-party wrappers accumulate dead closures strongly pinning `SignalExitCapture` + `_config` + `_signals_received`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/subprocesses.py` (`SubprocessSpy`) (E-01):**
   - Normalize invalid `max_records` (`bool`, non-`int`, or `< 0`) to default `5000` (never raising into user code) and initialize `pending_exits` and `pending_running` with `maxlen = min(max(1024, max_records * 2), 65536)`.
   - In `_patched_popen_init` (exception and success paths) and `_patched_os_system`, re-check `len(cls._records) >= cls._max_records` under `cls._lock` before appending; if reached, set `cls._truncated = True`, skip appending/attaching (`_pubrun_state`/`_pubrun_rec`/`_pubrun_idx`), and skip post-call mutation in `_patched_os_system` via a `recorded` flag.
   - In `_drain()`, re-insert `still_running` into `pending_running` only under `with finalization_lock(cls._lock, 0.25) as acquired:` when `acquired and state["active"]`.
   - Set `cls._config = None` in both `uninstall()` and `install()`'s failure rollback.
2. **`src/pubrun/capture/hardware.py` (E-02):**
   - Import `threading` and add `_WIN_HW_LOCK = threading.Lock()`.
   - Protect `_WIN_MEMORYSTATUSEX`, `_WIN_DISPLAY_DEVICEW`, `_WIN_KERNEL32`, and `_WIN_USER32` initialization with `_WIN_HW_LOCK` using double-checked locking, invoking `_get_win_memorystatusex_cls()` and `_get_win_display_devicew_cls()` outside the `_WIN_KERNEL32` / `_WIN_USER32` lock critical sections so the non-reentrant lock cannot self-deadlock.
3. **`src/pubrun/capture/signals.py` (`SignalExitCapture`) (E-03):**
   - Clear `self._config = None` in `uninstall()`.
   - Replace strong `_self = self` / `self` captures in `_make_handler`, `_install_excepthook`, and `_install_sys_exit` with a mutable slot holding `weakref.ref(self)` and mark each installed shim with a private attribute. On `install()`, if the top-of-stack hook is already a `pubrun` shim, rebind its weakref slot in place (zero new closure); otherwise install a fresh thin weakref-backed shim wrapping `prev` (cycle-free with any third-party wrapper `TP`, and functional whether `TP` wraps or replaces). On `uninstall()`, clear the shim's weakref slot before identity-guarded restoration of `prev`, preserving lock-free signal execution and `get_records()` on live references.

## Deferred / out of scope (with reason)

- `MEM-01`, `MEM-02`, `MEM-03`, `MEM-05`: owned by child plan `561xy8`.
  - Carrier: 561xy8
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-memres-01-561xy8-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md
- `MEM-08`, `MEM-09`, `MEM-10`: owned by child plan `15v5mh`.
  - Carrier: 15v5mh
- `MEM-11`: deferred at Set level in orchestrator `skc8er` (`## Deferred / out of scope (with reason)`).
  - Carrier: skc8er

## Scope check

- Over-scope: none.
- Under-scope: none. All three findings (`MEM-04`, `MEM-06`, `MEM-07`) have concrete, deadlock-free, cycle-free edits and behavioral verification tests.

## Required tests / validation

- Run targeted suites: `python -m pytest tests/test_capture_engine_bugs.py tests/test_capture.py tests/test_runtime_safety.py tests/test_hardware.py tests/test_signals.py -q --no-cov`
- Run full regression suite: `python -m pytest tests/ -q`
- Verify observable runtime outcomes (record counts, thread safety, `weakref` collection, absence of `RecursionError`) with zero source-inspecting tests.

## Spec / documentation sync

N/A: internal concurrency and memory-retention hardening with no public Application Programming Interface (API), Command-Line Interface (CLI), or schema changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/capture/subprocesses.py` showing `max_records` normalization, bounded pending deques, locked cap re-check (with `recorded` guard in `_patched_os_system` and unattached skip in `_patched_popen_init`), `acquired and state["active"]` guard in `_drain()`, and `cls._config = None` in `uninstall()` and `install()` rollback, plus pasted `python -m pytest tests/test_capture_engine_bugs.py tests/test_capture.py tests/test_runtime_safety.py -q --no-cov` output verifying concurrent spawns stay at `<= max_records`, invalid `max_records` falls back safely, `_drain()`/`uninstall()` race leaves no trapped objects, and `_config` is cleared (code paths: `src/pubrun/capture/subprocesses.py::SubprocessSpy.install`, `_drain`, `uninstall`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/capture/hardware.py` showing `import threading` and non-nested `_WIN_HW_LOCK` double-checked locking across all four Win32 `ctypes` singletons, plus pasted `python -m pytest tests/test_hardware.py -q --no-cov` output verifying concurrent threads share one `Structure` class and one `WinDLL` instance without deadlocking (code paths: `src/pubrun/capture/hardware.py::_get_win_memorystatusex_cls`, `_get_win_display_devicew_cls`, `_get_windows_memory_bytes_native`, `_get_windows_gpus_native`).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/capture/signals.py` showing `_config = None` cleanup and cycle-free weakref-backed shims with in-place top-of-stack reuse, plus pasted `python -m pytest tests/test_signals.py -q --no-cov` output verifying repeated `install()`/`uninstall()` cycles interleaved with third-party wrappers (both wrapping and replacing) never trigger `RecursionError`, allow prior uninstalled `SignalExitCapture` instances to be garbage-collected (via `weakref.ref` + `gc.collect()`), keep persistent-wrapper depth O(1), and preserve `get_records()` on live uninstalled references (code paths: `src/pubrun/capture/signals.py::SignalExitCapture.install`, `uninstall`, `_make_handler`, `_install_excepthook`, `_install_sys_exit`).
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted output of `python -m pytest tests/test_capture_engine_bugs.py tests/test_capture.py tests/test_runtime_safety.py tests/test_hardware.py tests/test_signals.py -q --no-cov` AND pasted output of full `python -m pytest tests/ -q` showing all tests passing with zero failures.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not modify code or commit until a human sets `- Status: approved` and all blocking open questions are resolved. Scope fence: edits should stay within `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified at finalization (`--scope-reason` / `--scope-ack`). Hard-MUST honesty rule: paste the actual runner output for every test and validation check (never claim success you did not run). Commit only the paths you modified via `aw commit` and never push without explicit human instruction. Lifecycle transition: when run by a runner, the runner owns `aw ipd finalize`; when executed directly by an agent, run `aw ipd finalize` only after every `E-*` is `performed` and every `V-*` is `pass`.
