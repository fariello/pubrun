# IPD: Fix exec lifecycle, fork locks, and BaseException cleanup

- Date: 2026-11-28
- Kind: child
- Concern: memory-resources
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/exec_wrapper/runner.py, src/pubrun/exec_wrapper/signals.py, src/pubrun/tracker.py, src/pubrun/writer.py, src/pubrun/capture/console.py, tests/test_exec_runner.py, tests/test_runtime_safety.py, tests/test_writer.py
- Item-Dependencies: none
- Status: to-review
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-memres
- Order: 1
- Highest E allocated: 05
- Author: Antigravity
- Id: 561xy8

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 /assess memory-resources (Antigravity): assessed; proposed 4 changes (MEM-01, MEM-02, MEM-03, MEM-05)

## Goal

Eliminate file-descriptor leaks, orphaned child processes, concurrent pipe/log close races, signal-handler premature reaping, incomplete POSIX fork-safety lock resets, and `BaseException` temp-file/hook leaks across `pubrun`'s runtime and `pubrun exec` lifecycle paths.

```mermaid
flowchart TD
    A["run_exec() outer try"] --> B["Open EventStream & stdout/stderr logs"]
    B --> C["forwarder.install() & forwarder.spawn()"]
    C --> D["Start _PipeTeeThread & ResourceWatcher"]
    D --> E["forwarder.wait_child() via os.wait4()"]
    E --> F["finally: terminate/reap child if unawaited"]
    F --> G["Stop watcher, join/detach tee threads"]
    G --> H["Close pipes, log FDs, EventStream; restore signals"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item targets one cohesive resource-lifecycle defect and maps 1:1 to a `V-*` check. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: `pubrun exec` lifecycle and signal-reaping safety (`MEM-01`, `MEM-02`)

- [ ] E-01 Harden `run_exec` and `_PipeTeeThread` cleanup in `src/pubrun/exec_wrapper/runner.py`
  - Depends on: none
  - Expected outcome: Opening `EventStream`, `stdout.log`, `stderr.log`, and calling `forwarder.install()` all sit inside a unified `try...finally` teardown block; if an exception or `KeyboardInterrupt` occurs after `forwarder.spawn()` succeeds and before `wait_res` is populated, `finally` terminates/kills and reaps `proc` before joining tee threads; `_PipeTeeThread` guards `self._log_file` with a lock and exposes a `detach_log_file()` helper invoked before closing `stdout_log_fh`/`stderr_log_fh` so a timed-out tee thread (e.g., when a grandchild holds a pipe open) never races `write()` against `close()`.
  - Execution state: pending

- [ ] E-02 Remove `proc.poll()` from `ExecSignalForwarder._forward_signal_to_child`, cap `_pending_signals`, and clear `_proc` in `src/pubrun/exec_wrapper/signals.py`
  - Depends on: none
  - Expected outcome: `ExecSignalForwarder._forward_signal_to_child` checks `proc.returncode is not None` (and `proc.returncode is None` on repeated `SIGINT`) instead of calling `proc.poll()`, so a signal arriving during `wait_child()`'s `os.wait4(proc.pid, 0)` never reaps the child inside the signal handler and discards `rusage`; `_on_signal` caps `_pending_signals` at `MAX_SIGNALS_RECORDED`; `ExecSignalForwarder.restore()` clears `self._proc = None`.
  - Execution state: pending

### Task group 2: POSIX fork-safety and `BaseException` cleanup (`MEM-03`, `MEM-05`)

- [ ] E-03 Complete module and run synchronization resets in `_after_fork_in_child()` in `src/pubrun/tracker.py`
  - Depends on: none
  - Expected outcome: `_after_fork_in_child()` additionally clears or resets `pubrun.capture.packages._CACHED_INDEX` (avoiding a permanently locked `_DistributionIndex._files_lock`), replaces `pubrun.capture.filesystem._live_probe_sem` with a fresh `threading.BoundedSemaphore(_MAX_LIVE_PROBES)` when loaded, disarms `run.resource_watcher` (replacing `_lock`, setting `_stop_event`, and clearing the reference) and resets `run._file_io_budget._lock` when present, and resets `pubrun.reconcile.base._DEFAULT_REGISTRY_LOCK` and `_DEFAULT_REGISTRY._lock` when loaded.
  - Execution state: pending

- [ ] E-04 Guard temp-file cleanup and bootstrap rollback against `BaseException` in `src/pubrun/writer.py`, `src/pubrun/tracker.py`, and `src/pubrun/capture/console.py`
  - Depends on: none
  - Expected outcome: `_atomic_json_write()` in `src/pubrun/writer.py` unlinks `tmp_path` in `except BaseException:` before re-raising; `Run.__init__` in `src/pubrun/tracker.py` rolls back owned hooks/handles/threads on `BaseException` escaping `_bootstrap_engines()` or `write_startup_manifest()` before re-raising; `ConsoleInterceptor.start()` in `src/pubrun/capture/console.py` runs `_cleanup_resources()` on `BaseException` before re-raising so a `KeyboardInterrupt` never leaves orphaned `.tmp` files, open log FDs, or half-replaced standard streams.
  - Execution state: pending

### Task group 3: Behavioral regression tests

- [ ] E-05 Add behavioral tests for exec cleanup, signal forwarding without `poll()`, fork lock safety, and `BaseException` rollback in `tests/test_exec_runner.py`, `tests/test_runtime_safety.py`, and `tests/test_writer.py`
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: Observable behavioral tests verify (a) `run_exec` closes `EventStream`/log FDs and terminates+reaps the child when an error occurs after spawn, (b) `_PipeTeeThread.detach_log_file()` prevents concurrent `ValueError`/crash when closing log files after a join timeout, (c) `ExecSignalForwarder._forward_signal_to_child` does not call `proc.poll()`, caps `_pending_signals`, and clears `_proc` on `restore()`, (d) `_after_fork_in_child()` unlocks/resets `_CACHED_INDEX._files_lock`, `_live_probe_sem`, `resource_watcher._lock`, `_file_io_budget._lock`, and `pubrun.reconcile.base` registry locks (`_DEFAULT_REGISTRY_LOCK`, `_DEFAULT_REGISTRY._lock`), and (e) `KeyboardInterrupt` during `_atomic_json_write()`, `ConsoleInterceptor.start()`, and `Run.__init__` bootstrap leaves no `.tmp` file, no open log FDs, and no active hooks. All targeted tests and full `pytest tests/ -q` pass.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Runtime error isolation: `pubrun` never crashes the host script on capture errors, while `BaseException` (such as `KeyboardInterrupt`) must still propagate after cleaning up pubrun-owned resources.
- Atomic writes in `src/pubrun/roots.py` (`_atomic_write_marker`) and `src/pubrun/report/meta_snapshot.py` (`generate_meta_snapshot`) already clean up temp files on `BaseException`/`finally`; `writer._atomic_json_write` is the outlier using `except Exception:`.
- Test suite runs with `pytest tests/ -q` and enforces behavioral testing (no code-pinning tests reading source with `inspect`/`ast`/regex).
- `pubrun.exec_wrapper` is CLI-only and keeps standard-library-only imports.

## Findings

| ID | Severity | Remediation Risk | Persona | Area | Summary |
|---|---|---|---|---|---|
| MEM-01 | High | Low | Software Engineer | `src/pubrun/exec_wrapper/runner.py` | `run_exec` opens `EventStream` and `stdout.log`/`stderr.log` before `try:`, leaves spawned child un-terminated/un-reaped on pre-wait exceptions, and closes log files concurrently with timed-out `_PipeTeeThread`. |
| MEM-02 | High | Low | Software Engineer | `src/pubrun/exec_wrapper/signals.py` | `ExecSignalForwarder._forward_signal_to_child` calls `proc.poll()` inside a signal handler while `wait_child()` uses `os.wait4()`, risking premature child reaping and lost `rusage`; `_pending_signals` is uncapped and `_proc` is retained after `restore()`. |
| MEM-03 | High | Low | Software Engineer | `src/pubrun/tracker.py` | `_after_fork_in_child()` omits `packages._CACHED_INDEX._files_lock`, `filesystem._live_probe_sem`, `run.resource_watcher`, `run._file_io_budget._lock`, and `reconcile.base` registry locks. |
| MEM-05 | Medium | Low | Software Engineer | `src/pubrun/writer.py`, `src/pubrun/tracker.py`, `src/pubrun/capture/console.py` | `KeyboardInterrupt` (`BaseException`) bypasses `except Exception:` cleanup in `_atomic_json_write()`, `Run.__init__`, and `ConsoleInterceptor.start()`, leaking `.tmp` files, open FDs, threads, and hooks. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/exec_wrapper/runner.py` (`run_exec`, `_PipeTeeThread`)**:
   - Move `EventStream` creation, `stdout.log`/`stderr.log` opens, and `forwarder.install()` under the outer `try...finally` block.
   - In `finally:`, when `proc is not None and wait_res is None` and `proc.returncode is None`, terminate (and escalate to kill after a short grace timeout) and reap `proc` before joining tee threads.
   - Add a `threading.Lock` on `_PipeTeeThread` guarding writes to `self._log_file`, plus `detach_log_file()` called before closing `stdout_log_fh`/`stderr_log_fh` in `finally:` so any still-alive tee thread stops touching the closed file object cleanly.
2. **`src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder`)**:
   - Replace `if proc.poll() is not None:` and `if proc.poll() is None:` in `_forward_signal_to_child` with `if proc.returncode is not None:` and `if proc.returncode is None:`.
   - Cap `self._pending_signals` at `MAX_SIGNALS_RECORDED` in `_on_signal`.
   - Set `self._proc = None` in `restore()`.
3. **`src/pubrun/tracker.py` (`_after_fork_in_child`)**:
   - Under `pubrun.capture.packages`, set `pkg_mod._CACHED_INDEX = None` (and reset `pkg_mod._CACHE_LOCK`) so no inherited `_DistributionIndex._files_lock` can deadlock a child.
   - Under `pubrun.capture.filesystem`, reset `fs_mod._live_probe_sem = threading.BoundedSemaphore(fs_mod._MAX_LIVE_PROBES)` when loaded.
   - On inherited `run`, disarm `run.resource_watcher` (set `_stop_event`, replace `_lock`, clear `run.resource_watcher = None`) and reset `budget._lock = threading.Lock()` if `run._file_io_budget` is present.
   - Under `pubrun.reconcile.base` when loaded, reset `_DEFAULT_REGISTRY_LOCK` and `_DEFAULT_REGISTRY._lock` to fresh `threading.RLock()` instances.
4. **`src/pubrun/writer.py`, `src/pubrun/tracker.py`, `src/pubrun/capture/console.py`**:
   - Change `except Exception:` to `except BaseException:` for temp-file unlink in `_atomic_json_write()`.
   - In `Run.__init__`, add a `BaseException` handler around `_bootstrap_engines()` and `write_startup_manifest()` that latches `_finalized`/`is_active` under `_run_lock`, runs `_rollback_owned_hooks(stage="rollback")`, and re-raises `BaseException` (while keeping the existing `except Exception:` ghost-mode degradation path unchanged).
   - In `ConsoleInterceptor.start()`, add `except BaseException:` (after `except Exception:`) that calls `self._cleanup_resources()`, sets `self._started = False`, and re-raises.

## Deferred / out of scope (with reason)

- `MEM-04`, `MEM-06`, `MEM-07`: owned by child plan `7et7z8`.
  - Carrier: 7et7z8
- `MEM-08`, `MEM-09`, `MEM-10`: owned by child plan `15v5mh`.
  - Carrier: 15v5mh
- `MEM-11`: deferred at Set level in orchestrator `skc8er` (see `.aw/workflow-artifacts/assess-memory-resources/20261128-230700/decisions.md`).
  - Carrier: skc8er

## Scope check

- Over-scope: none.
- Under-scope: none. All four findings (`MEM-01`, `MEM-02`, `MEM-03`, `MEM-05`) have explicit edits and observable behavioral tests.

## Required tests / validation

- Run targeted suites: `pytest tests/test_exec_runner.py tests/test_runtime_safety.py tests/test_writer.py -q`
- Run full regression suite: `pytest tests/ -q`
- All new tests must exercise live runtime behavior (real subprocesses, simulated failures, `KeyboardInterrupt`, `_after_fork_in_child()` after held locks/permits) and never inspect source text.

## Spec / documentation sync

N/A: these changes repair internal resource cleanup, signal handling, and fork-safety invariants without changing public CLI flags, config keys, or manifest schemas.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/exec_wrapper/runner.py` showing unified outer `try...finally`, unawaited-child terminate/kill+reap, and `_PipeTeeThread` lock-guarded `detach_log_file()`, plus pasted `pytest tests/test_exec_runner.py -q` output with passing tests for post-spawn failure cleanup and timed-out tee-thread log close.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/exec_wrapper/signals.py` showing `proc.returncode` checks replacing `proc.poll()`, `_pending_signals` cap, and `self._proc = None` in `restore()`, plus pasted `pytest tests/test_exec_runner.py -q` output passing tests that verify a fake `Popen` whose `poll()` raises is not called during signal forwarding, `_pending_signals` stops at `MAX_SIGNALS_RECORDED`, and `_proc` is cleared on `restore()`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/tracker.py` showing `_after_fork_in_child()` resetting `_CACHED_INDEX`, `_live_probe_sem`, `resource_watcher`, `_file_io_budget._lock`, and `reconcile.base` registry locks, plus pasted `pytest tests/test_runtime_safety.py -q` output verifying each previously acquired lock/semaphore is usable immediately after calling `_after_fork_in_child()`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/writer.py src/pubrun/tracker.py src/pubrun/capture/console.py` showing `BaseException` cleanup/rollback paths, plus pasted `pytest tests/test_writer.py tests/test_runtime_safety.py -q` output verifying `KeyboardInterrupt` during `_atomic_json_write()`, `ConsoleInterceptor.start()`, and `Run.__init__` leaves zero `.tmp` files, zero leaked open log FDs, and restored `sys.stdout`/`sys.stderr`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted output of `pytest tests/test_exec_runner.py tests/test_runtime_safety.py tests/test_writer.py -q` AND pasted output of full `pytest tests/ -q` showing all tests passing with zero failures or unexpected skips.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not modify code or commit until a human sets `- Status: approved` and all blocking open questions are resolved. Scope fence: edits should stay within `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified at finalization (`--scope-reason` / `--scope-ack`). Hard-MUST honesty rule: paste the actual runner output for every test and validation check (never claim success you did not run). Commit only the paths you modified via `aw commit` and never push without explicit human instruction. Lifecycle transition: when run by a runner, the runner owns `aw ipd finalize`; when executed directly by an agent, run `aw ipd finalize` only after every `E-*` is `performed` and every `V-*` is `pass`.
