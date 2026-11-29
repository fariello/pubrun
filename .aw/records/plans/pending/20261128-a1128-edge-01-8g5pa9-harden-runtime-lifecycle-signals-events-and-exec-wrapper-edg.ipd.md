# IPD: Harden runtime lifecycle signals events and exec wrapper edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/signals.py, src/pubrun/tracker.py, src/pubrun/events.py, src/pubrun/core.py, src/pubrun/exec_wrapper/runner.py, src/pubrun/exec_wrapper/signals.py, tests/test_core_lifecycle_bugs.py, tests/test_exec_runner.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 1
- Highest E allocated: 05
- Author: Antigravity
- Id: 8g5pa9

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering runtime lifecycle, signal handling, event streaming, reserved files, and exec wrapper boundaries.

## Goal

Eliminate crash, deadlock, and outcome-corruption edge cases in `pubrun`'s runtime lifecycle, signal finalization, event serialization, reserved run-file protection, and `pubrun exec` wrapper so host scripts and wrapped executables never hang, crash, or record false completion states.

```mermaid
flowchart TD
    SIG[Lethal signal received] --> FIN{in_signal_finalization?}
    FIN -->|Yes| RET[Return and let outer handler complete]
    FIN -->|No| RUN[Run _finalize_active_run]
    RUN --> DFL[Restore SIG_DFL and raise_signal]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item covers one focused change and its matching `V-*` item verifies concrete pasted evidence. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Runtime signal, lifecycle, and event-stream boundaries

- [ ] E-01 Harden `SignalExitCapture._make_handler` against nested lethal signals and unhandled `SIG_DFL` lethal signals in `src/pubrun/capture/signals.py`.
  - Depends on: none
  - Expected outcome: A second lethal signal arriving while `in_signal_finalization()` is `True` returns immediately without resetting `SIG_DFL` and killing the process mid-finalization; when `previous_handler is signal.SIG_DFL`, lethal signals including `SIGINT`, `SIGPIPE`, and Windows `SIGBREAK` finalize before re-delivery.
  - Execution state: pending

- [ ] E-02 Fix nested `Run.stop` outcome transitions and whitespace-only `output_dir` handling in `src/pubrun/tracker.py`.
  - Depends on: none
  - Expected outcome: When `ref_count > 0`, `Run.stop(outcome="completed")` does not overwrite `"running"` with `"completed"`, `"interrupted"` remains sticky alongside `("failed", "ghost")`, and whitespace-only `output_dir` falls back to the default `./runs` directory rather than creating a whitespace directory name.
  - Execution state: pending

- [ ] E-03 Guard `EventStream.emit` against `RecursionError` in `src/pubrun/events.py` and reserve `reconciliation.json` in `src/pubrun/core.py`.
  - Depends on: none
  - Expected outcome: Deeply nested non-circular event payloads drop with a warning instead of raising `RecursionError` to host code; `pubrun.report("reconciliation", ...)` and `pubrun.artifact("reconciliation.json", ...)` raise `ValueError` via `_resolve_within_run_dir`.
  - Execution state: pending

### Task group 2: Exec wrapper pipe-close deadlock and signal forwarding boundaries

- [ ] E-04 Fix grandchild pipe-close deadlock, invalid `output_dir` handling, and signal-handler re-entrancy/overflow in `src/pubrun/exec_wrapper/runner.py` and `src/pubrun/exec_wrapper/signals.py`.
  - Depends on: none
  - Expected outcome: `run_exec` does not hang on `pipe.close()` when a background grandchild holds stdout/stderr open past `_TEE_JOIN_TIMEOUT_SECONDS`, handles `(OSError, TypeError, ValueError)` and whitespace-only `[core].output_dir` cleanly without crashing before child launch, checks `proc.returncode is not None` instead of `proc.poll()` inside `ExecSignalForwarder._forward_signal_to_child`, and tracks distinct seen signal numbers separately from `MAX_SIGNALS_RECORDED` so `SIGTERM`/`SIGINT` exits remain `"interrupted"` after 1000+ signals.
  - Execution state: pending

### Task group 3: Behavior-based regression tests and validation

- [ ] E-05 Add behavior-based regression tests in `tests/test_core_lifecycle_bugs.py` and `tests/test_exec_runner.py` and run targeted `pytest` and `mypy`.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: New tests exercise observable runtime behavior for every fixed edge case and pass alongside existing tests and `mypy`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Core library must remain Python 3.8+ standard-library-only (zero third-party runtime dependencies on Python 3.11+); `src/pubrun/exec_wrapper/` must remain CLI-only and never load on `import pubrun`.
- Tests must validate observable behavior, outputs, exit codes, and side effects; never write code-pinning tests using `inspect`, `ast`, or source regexes.
- Validate with `python -m pytest` and `mypy` (`mypy`, `mypy --platform win32`, `mypy --platform darwin`).

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-01 | High | Low (functionality) | QA / Software Engineer | `src/pubrun/capture/signals.py` (`SignalExitCapture._make_handler`): nested lethal signal sees `_finalizing_active_run == True`, returns from `_finalize_active_run()`, and immediately executes `signal.signal(sig, SIG_DFL); signal.raise_signal(sig)`, killing the process mid-finalization. Also omits `SIGINT`/`SIGPIPE`/`SIGBREAK` when `previous_handler is SIG_DFL`. |
| EC-02 | High | Low-Medium (functionality) | QA / Software Engineer | `src/pubrun/tracker.py` (`Run.stop`, `Run._finalize_state`): inner `stop(outcome="completed")` sets `self._outcome = "completed"` while `ref_count > 0`, masking later outer crashes as `"completed"`, and `"interrupted"` is missing from sticky `("failed", "ghost")`. |
| EC-05 | High | Medium (functionality) | QA / Software Engineer | `src/pubrun/exec_wrapper/runner.py` (`run_exec`, `_PipeTeeThread._read_chunk`): if a wrapped child spawns a background grandchild holding stdout/stderr pipes open, `_PipeTeeThread.join` times out while holding `BufferedReader`'s internal lock, and main-thread `pipe.close()` deadlocks indefinitely. |
| EC-06 | Medium | Low (functionality) | Software Engineer | `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder._forward_signal_to_child`, `_record_signal`, `_translate_status`): calling `proc.poll()` inside signal handler risks `Popen._waitpid_lock` re-entrancy deadlock and steals `wait4` rusage; receiving >= `MAX_SIGNALS_RECORDED` signals drops later `SIGTERM`/`SIGINT` from `received_sigs`, misclassifying exit `143`/`130` as `"failed"`. |
| EC-08 | Medium | Low (functionality) | QA Engineer | `src/pubrun/exec_wrapper/runner.py` (`run_exec`) catches only `OSError` when resolving `[core].output_dir`, crashing on non-string (`TypeError`) or NUL byte (`ValueError`); whitespace-only `output_dir` creates a literal `"   "` directory in `tracker.py` and `runner.py`. |
| EC-09 | Medium | Low (functionality) | QA Engineer | `src/pubrun/events.py` (`EventStream.emit`) catches `(TypeError, ValueError, OverflowError)` but not `RecursionError`, letting deeply nested payloads crash the host script. |
| EC-10 | Medium | Low (security) | Security / QA Engineer | `src/pubrun/core.py` (`_RESERVED_RUN_FILES`) omits `"reconciliation.json"`, allowing `pubrun.report("reconciliation", ...)` or `pubrun.artifact("reconciliation.json", ...)` to clobber or forge the reconciliation sidecar. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/signals.py` (`SignalExitCapture._make_handler`, `_LETHAL_SIGNALS`):** When `previous_handler is signal.SIG_DFL` and `in_signal_finalization()` is `True`, return early without resetting `SIG_DFL` or calling `signal.raise_signal(sig)` so the outer signal handler finishes writing `manifest.json` and re-delivers the signal. Ensure lethal `SIG_DFL` signals (`SIGINT`, `SIGPIPE`, `SIGBREAK` when present) trigger `_finalize_active_run()` before `SIG_DFL` re-delivery.
2. **`src/pubrun/tracker.py` (`Run.stop`, `Run.__init__`):** Only assign `self._outcome = outcome` when `self.ref_count` reaches `0` OR when `outcome` is a terminal non-completed failure/interruption (`"failed"`, `"interrupted"`, `"ghost"`); preserve `"interrupted"` alongside `("failed", "ghost")` so an outer `"completed"` cannot overwrite it. Strip whitespace when checking `output_dir` emptiness so `"   "` falls back to `./runs`.
3. **`src/pubrun/events.py` (`EventStream.emit`) & `src/pubrun/core.py` (`_RESERVED_RUN_FILES`):** Catch `RecursionError` alongside `(TypeError, ValueError, OverflowError)` in `EventStream.emit` and drop the event with a warning. Add `"reconciliation.json"` to `_RESERVED_RUN_FILES` in `src/pubrun/core.py`.
4. **`src/pubrun/exec_wrapper/runner.py` (`run_exec`, `_PipeTeeThread`) & `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder`):** Avoid calling `pipe.close()` on a `BufferedReader` whose `_PipeTeeThread` is still alive after `join(timeout=...)` (or drain pipes using non-blocking FDs / `selectors` with a stop event so the thread exits promptly before close). Validate `[core].output_dir` as a stripped string and catch `(OSError, TypeError, ValueError)` before falling back to `_passthrough_exec`. In `ExecSignalForwarder._forward_signal_to_child`, replace `proc.poll() is not None` with `proc.returncode is not None`. Maintain a bounded `_seen_signal_numbers: Set[int]` updated on every signal regardless of `MAX_SIGNALS_RECORDED`, and consult it in `_translate_status`.
5. **`tests/test_core_lifecycle_bugs.py` & `tests/test_exec_runner.py`:** Add targeted regression tests exercising each defect end-to-end.

## Deferred / out of scope (with reason)

- **Ghost Mode singleton replacement on subsequent `pubrun.start(output_dir=writable)` (EC-49):** Deferred (`Medium-High` Remediation Risk on `functionality`; tracked in orchestrator `q0ncqb`).

## Scope check

- Over-scope: none.
- Under-scope: none for this subsystem.

## Required tests / validation

Run `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_signals.py tests/test_events.py tests/test_exec_runner.py tests/test_exec_cli.py` and `mypy src/pubrun/capture/signals.py src/pubrun/tracker.py src/pubrun/events.py src/pubrun/core.py src/pubrun/exec_wrapper/runner.py src/pubrun/exec_wrapper/signals.py`.

## Spec / documentation sync

N/A: all changes enforce documented contracts already stated in `docs/architecture.md` (failure isolation, signal finalization, reserved run files, and TTY-safe exec signal forwarding).

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/capture/signals.py` and pasted `pytest` output confirming a nested lethal signal during `in_signal_finalization()` does not invoke `signal.raise_signal` prematurely and `SIG_DFL` lethal signals finalize before re-delivery.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/tracker.py` and pasted `pytest` output confirming nested `tracked_run()` / `stop()` preserves `"running"` until `ref_count == 0`, keeps `"interrupted"` sticky, and ignores whitespace-only `output_dir`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/events.py src/pubrun/core.py` and pasted `pytest` output confirming deeply nested payloads drop safely without raising `RecursionError` and `pubrun.report("reconciliation", ...)` / `pubrun.artifact("reconciliation.json", ...)` raise `ValueError`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/exec_wrapper/runner.py src/pubrun/exec_wrapper/signals.py` and pasted `pytest` output confirming `run_exec` completes within timeout when a child spawns a grandchild holding stdout/stderr open, handles non-string/NUL/whitespace `output_dir` without crashing, avoids `proc.poll()` in `_forward_signal_to_child`, and classifies `SIGTERM`/`SIGINT` exits as `"interrupted"` after 1000+ prior signals.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_signals.py tests/test_events.py tests/test_exec_runner.py tests/test_exec_cli.py` and `mypy` output showing exit code 0 with zero failures or errors.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan. Do not execute until `Status: approved` is set by a human reviewer. Upon execution, commit only scoped paths via `aw commit`, run all validations, and move this plan to `.aw/records/plans/executed/` as the post-gate lifecycle transition.
