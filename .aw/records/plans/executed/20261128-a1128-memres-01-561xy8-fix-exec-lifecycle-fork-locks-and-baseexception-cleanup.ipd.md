# IPD: Fix exec lifecycle, fork locks, and BaseException cleanup

- Date: 2026-11-28
- Kind: child
- Concern: memory-resources
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/exec_wrapper/runner.py, src/pubrun/exec_wrapper/signals.py, src/pubrun/tracker.py, src/pubrun/writer.py, src/pubrun/capture/console.py, tests/test_exec_runner.py, tests/test_runtime_safety.py, tests/test_writer.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-memres
- Order: 1
- Highest E allocated: 05
- Author: Antigravity
- Id: 561xy8

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 561xy8 verified (set a1128-memres, attempt 1). [Scope reconciliation - in-scope-unmodified src/pubrun/writer.py: declared-but-unmodified (auto-acknowledged by aw agy run)]
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-004, PR-005, PR-006, PR-007, PR-008, PR-009; review record `.aw/records/reviews/20261128-a1128-memres-01-561xy8-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.review.md`
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 /assess memory-resources (Antigravity): assessed; proposed 4 changes (MEM-01, MEM-02, MEM-03, MEM-05)

## Goal

Eliminate file-descriptor (FD) leaks, orphaned child processes, concurrent pipe and log close races, signal-handler premature reaping, incomplete Portable Operating System Interface (POSIX) fork-safety lock resets, and `BaseException` temp-file, `atexit`, and hook leaks across `pubrun`'s runtime and `pubrun exec` lifecycle paths.

```mermaid
flowchart TD
    A["run_exec() outer try"] --> B["Open EventStream, stdout.log/stderr.log, forwarder.install()"]
    B --> C{"forwarder.spawn() succeeds?"}
    C -->|"No (OSError / BaseException)"| F["finally: stop watcher, detach/close logs, close EventStream, remove lock, restore signals"]
    C -->|"Yes"| D["Start _PipeTeeThread(s), lock/startup manifest, ResourceWatcher"]
    D --> E{"Pre-wait exception before wait_child() completes?"}
    E -->|"Yes"| K["finally: terminate/kill process group or child & reap before joining tees"]
    K --> F
    E -->|"No (wait_res populated)"| J["finally: stop watcher, join/detach tees, close pipes & logs, restore signals"]
    J --> P["Post-wait finalization try: finalize outputs, close EventStream, write_artifacts()"]
    P --> L["finally: ensure EventStream closed and .pubrun.lock removed"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item targets one cohesive resource-lifecycle defect and maps 1:1 to a `V-*` check. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Cross-cutting coordination rule: pending plan `t2hiym` (Set `a1128-bugs`, Order 1) also updates `src/pubrun/writer.py::_atomic_json_write` to `except BaseException:` and adds `_finalization_started` / `_finalization_done` state in `src/pubrun/tracker.py` (`Run.__init__`, `_after_fork_in_child`). Before editing `writer.py` or `tracker.py`, inspect the current code: if `t2hiym` has already landed, preserve its `_finalization_started` / `_finalization_done` fields and do not duplicate already-applied changes.

### Task group 1: `pubrun exec` lifecycle and signal-reaping safety (`MEM-01`, `MEM-02`)

- [x] E-01 Harden `run_exec` and `_PipeTeeThread` cleanup in `src/pubrun/exec_wrapper/runner.py`
  - Depends on: none
  - Expected outcome: Opening `EventStream`, `stdout.log`, `stderr.log`, and calling `forwarder.install()` all sit inside a unified outer `try...finally` teardown block; if an exception or `BaseException` occurs after `forwarder.spawn()` succeeds and before `wait_res` is populated (`proc is not None and wait_res is None and getattr(proc, "returncode", None) is None`), `finally` terminates the child (using process-group `os.killpg(proc.pid, SIGTERM)` escalating to `SIGKILL` after a short grace timeout when `forwarder.use_new_session` is true, falling back to `proc.terminate()`/`proc.kill()`) and reaps `proc` before joining tee threads; `_PipeTeeThread` guards both `_emit_log_line()` writes and `run()`'s final `self._log_file.flush()` under `self._log_lock`, and exposes `detach_log_file()` (which acquires `self._log_lock`, flushes best-effort, and sets `self._log_file = None`) invoked before closing `stdout_log_fh`/`stderr_log_fh` so a timed-out tee thread never races `write()` or `flush()` against `close()`; and post-wait finalization (`finalize_pending_registrations` through `writer.write_artifacts()`) guarantees `run_rec.event_stream.close()` and `run_rec._remove_lock_file()` in `finally` even if a `BaseException` interrupts output hashing.
  - Execution state: performed

- [x] E-02 Remove `proc.poll()` from `ExecSignalForwarder._forward_signal_to_child`, cap `_pending_signals`, and clean up state in `restore()` in `src/pubrun/exec_wrapper/signals.py`
  - Depends on: none
  - Expected outcome: `ExecSignalForwarder._forward_signal_to_child` checks `getattr(proc, "returncode", None) is not None` (preserving compatibility with duck-typed test/caller process objects such as `_AliveProc` in `tests/test_exec_runner.py` that omit `returncode`, and removing the redundant second `proc.poll()` check on repeated `SIGINT`) instead of calling `proc.poll()`, so a signal arriving during `wait_child()`'s `os.wait4(proc.pid, 0)` never reaps the child inside the signal handler and discards POSIX resource usage (`rusage`); `_on_signal` caps `self._pending_signals` at `MAX_SIGNALS_RECORDED`; and `ExecSignalForwarder.restore()` clears `self._proc = None` and `self._pending_signals.clear()` after restoring all previous signal handlers.
  - Execution state: performed

### Task group 2: POSIX fork-safety and `BaseException` cleanup (`MEM-03`, `MEM-05`)

- [x] E-03 Complete module and run synchronization resets in `_after_fork_in_child()` in `src/pubrun/tracker.py`
  - Depends on: none
  - Expected outcome: `_after_fork_in_child()` additionally: (1) under `sys.modules.get("pubrun.capture.packages")`, replaces `old_index._files_lock = threading.Lock()` when `pkg_mod._CACHED_INDEX` is not `None`, then clears `_CACHED_INDEX = None`, `_CACHED_FINGERPRINT = None`, and `_CACHED_PROVIDER = None` alongside resetting `_CACHE_LOCK = threading.Lock()`; (2) under `sys.modules.get("pubrun.capture.filesystem")`, replaces `fs_mod._live_probe_sem` with a fresh `threading.BoundedSemaphore(fs_mod._MAX_LIVE_PROBES)`; (3) on inherited `run`, disarms `run.resource_watcher` by replacing `watcher._stop_event = threading.Event()` BEFORE calling `watcher._stop_event.set()` (never calling `.set()` on an inherited `threading.Event`, whose internal condition lock may be held at fork time), replacing `watcher._lock = threading.Lock()`, and setting `run.resource_watcher = None`; replaces `run._hardware_future_done = threading.Event()` and sets it (clearing `run._hardware_thread = None`); and resets `run._file_io_budget._lock = threading.Lock()` when present; and (4) under `sys.modules.get("pubrun.reconcile.base")` (never importing `pubrun.reconcile`), resets `_DEFAULT_REGISTRY_LOCK` and `_DEFAULT_REGISTRY._lock` to fresh `threading.RLock()` instances.
  - Execution state: performed

- [x] E-04 Guard temp-file cleanup and bootstrap rollback against `BaseException` in `src/pubrun/writer.py`, `src/pubrun/tracker.py`, and `src/pubrun/capture/console.py`
  - Depends on: none
  - Expected outcome: (1) `src/pubrun/writer.py::_atomic_json_write` unlinks `tmp_path` in `except BaseException:` before re-raising; (2) `src/pubrun/tracker.py::Run.__init__` wraps Phase 3 (`_bootstrap_engines()` through `_active_run = self`, including `write_startup_manifest()`, `self.writer.register_atexit()`, and `register_root()`) in an outer `except BaseException:` rollback (keeping every existing `except Exception:` Ghost Mode path unchanged) that latches `_finalized = True`, `_hardware_write_closed = True`, and `is_active = False` under `_run_lock` (plus `_finalization_started`/`_finalization_done` if present from `t2hiym`), unregisters `atexit` via `self.writer.unregister_atexit()` when `self.writer is not None`, runs `self._rollback_owned_hooks(stage="rollback")`, and re-raises; and (3) `src/pubrun/capture/console.py::ConsoleInterceptor.start` adds `except BaseException:` (after `except Exception:`) that calls `self._cleanup_resources()`, sets `self._started = False`, and re-raises so a `KeyboardInterrupt` leaves no orphaned `.tmp` files, no leaked log file descriptors, no orphaned `atexit` handlers, and no half-replaced standard streams.
  - Execution state: performed

### Task group 3: Behavioral regression tests

- [x] E-05 Add behavioral tests for exec cleanup, signal forwarding without `poll()`, fork lock safety, and `BaseException` rollback in `tests/test_exec_runner.py`, `tests/test_runtime_safety.py`, and `tests/test_writer.py`
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: Observable behavioral tests verify: (a) `run_exec` closes `EventStream`/log file descriptors and terminates+reaps the child when an error occurs after spawn, and closes `EventStream` + removes `.pubrun.lock` if `KeyboardInterrupt` occurs during post-wait finalization; (b) `_PipeTeeThread.detach_log_file()` prevents concurrent `ValueError`/crash when closing log files after a join timeout; (c) `ExecSignalForwarder._forward_signal_to_child` does not call `proc.poll()` (while still working for duck-typed objects omitting `returncode`), `_on_signal` caps `_pending_signals` at `MAX_SIGNALS_RECORDED`, and `restore()` clears `_proc` and `_pending_signals`; (d) `_after_fork_in_child()` unlocks/resets `_CACHED_INDEX._files_lock` (and clears `_CACHED_INDEX`/`_CACHED_FINGERPRINT`/`_CACHED_PROVIDER`), `_live_probe_sem`, `resource_watcher._stop_event` and `_lock`, `_hardware_future_done`, `_file_io_budget._lock`, and `pubrun.reconcile.base` registry locks (`_DEFAULT_REGISTRY_LOCK`, `_DEFAULT_REGISTRY._lock`) without importing `pubrun.reconcile` when unloaded; and (e) `KeyboardInterrupt` during `_atomic_json_write()`, `ConsoleInterceptor.start()`, and `Run.__init__` (during `_bootstrap_engines()`, `write_startup_manifest()`, or `register_root()`) leaves no `.tmp` file, no open log file descriptors, no leaked `atexit` handler, and no active hooks. All targeted tests and full `pytest tests/ -q` pass.
  - Execution state: performed

## Project conventions discovered (Step 0)

- Runtime error isolation: `pubrun` never crashes the host script on capture `Exception`s, while non-`Exception` `BaseException` (such as `KeyboardInterrupt`) must still propagate after cleaning up pubrun-owned resources.
- Atomic writes in `src/pubrun/roots.py::_atomic_write_marker` and `src/pubrun/report/meta_snapshot.py::generate_meta_snapshot` already clean up temp files on `BaseException`/`finally`; `src/pubrun/writer.py::_atomic_json_write` is the outlier using `except Exception:`.
- Command-Line Interface (CLI)-only import isolation: `pubrun.exec_wrapper` is CLI-only with standard-library-only imports, and `pubrun.reconcile` must never be imported by `import pubrun`, plain `pubrun status`, or `src/pubrun/tracker.py::_after_fork_in_child` (`tests/test_reconcile_cli.py::test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar`).
- Test suite runs with `pytest tests/ -q` and enforces behavioral testing (no code-pinning tests reading source with `inspect`/`ast`/regex).
- Cross-Set overlap: pending plan `t2hiym` (Set `a1128-bugs`, Order 1) also modifies `src/pubrun/writer.py::_atomic_json_write` and `src/pubrun/tracker.py` (`Run.__init__`, `_after_fork_in_child`).

## Findings

| ID | Severity | Remediation Risk | Persona | Area | Summary |
|---|---|---|---|---|---|
| MEM-01 | High | Low | Software Engineer | `src/pubrun/exec_wrapper/runner.py` | `run_exec` opens `EventStream` and `stdout.log`/`stderr.log` before `try:`, leaves spawned child un-terminated/un-reaped on pre-wait exceptions, closes log files concurrently with timed-out `_PipeTeeThread` writes/flushes, and leaves `event_stream`/`.pubrun.lock` unguarded on `BaseException` during post-wait finalization. |
| MEM-02 | High | Low | Software Engineer | `src/pubrun/exec_wrapper/signals.py` | `ExecSignalForwarder._forward_signal_to_child` calls `proc.poll()` inside a signal handler while `wait_child()` uses `os.wait4()`, risking premature child reaping and lost `rusage`; `_pending_signals` is uncapped and `_proc`/`_pending_signals` are retained after `restore()`. |
| MEM-03 | High | Low | Software Engineer | `src/pubrun/tracker.py` | `_after_fork_in_child()` omits `packages._CACHED_INDEX._files_lock`, `filesystem._live_probe_sem`, `run.resource_watcher` (`_stop_event` and `_lock`), `run._hardware_future_done`, `run._file_io_budget._lock`, and `reconcile.base` registry locks. |
| MEM-05 | Medium | Low | Software Engineer | `src/pubrun/writer.py`, `src/pubrun/tracker.py`, `src/pubrun/capture/console.py` | `KeyboardInterrupt` (`BaseException`) bypasses `except Exception:` cleanup in `_atomic_json_write()`, `Run.__init__`, and `ConsoleInterceptor.start()`, leaking `.tmp` files, open file descriptors, threads, `atexit` handlers, and hooks. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/exec_wrapper/runner.py` (`run_exec`, `_PipeTeeThread`) (E-01):**
   - Move `EventStream` creation, `stdout.log`/`stderr.log` opens, and `forwarder.install()` under the outer `try...finally` block.
   - In `finally:`, when `proc is not None and wait_res is None` and `getattr(proc, "returncode", None) is None`, terminate the child (using `os.killpg(proc.pid, SIGTERM)` escalating to `SIGKILL` after a short grace timeout when `forwarder.use_new_session` is true, falling back to `proc.terminate()`/`proc.kill()`) and reap `proc` before joining tee threads.
   - Add `self._log_lock = threading.Lock()` on `_PipeTeeThread` guarding both `_emit_log_line()` writes and `run()`'s final `self._log_file.flush()`, plus `detach_log_file()` (acquiring `self._log_lock`, flushing best-effort, setting `self._log_file = None`) called before closing `stdout_log_fh`/`stderr_log_fh` in `finally:`.
   - Wrap post-wait finalization (`finalize_pending_registrations` through `writer.write_artifacts()`) in a `try...finally` that ensures `run_rec.event_stream.close()` and `run_rec._remove_lock_file()` execute even on `BaseException`.
2. **`src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder`) (E-02):**
   - Replace `if proc.poll() is not None:` in `_forward_signal_to_child` with `if getattr(proc, "returncode", None) is not None:`, and remove the redundant `if proc.poll() is None:` check on repeated `SIGINT`.
   - Cap `self._pending_signals` at `MAX_SIGNALS_RECORDED` in `_on_signal`.
   - After restoring all previous signal handlers in `restore()`, set `self._proc = None` and call `self._pending_signals.clear()`.
3. **`src/pubrun/tracker.py` (`_after_fork_in_child`) (E-03):**
   - Under `sys.modules.get("pubrun.capture.packages")`: if `pkg_mod._CACHED_INDEX` is not `None`, reset `old_index._files_lock = threading.Lock()`, then set `pkg_mod._CACHED_INDEX = None`, `pkg_mod._CACHED_FINGERPRINT = None`, `pkg_mod._CACHED_PROVIDER = None`, and `pkg_mod._CACHE_LOCK = threading.Lock()`.
   - Under `sys.modules.get("pubrun.capture.filesystem")`: reset `fs_mod._live_probe_sem = threading.BoundedSemaphore(fs_mod._MAX_LIVE_PROBES)`.
   - On inherited `run`: disarm `run.resource_watcher` by replacing `watcher._stop_event = threading.Event()` BEFORE calling `watcher._stop_event.set()`, replacing `watcher._lock = threading.Lock()`, and setting `run.resource_watcher = None`; replace `run._hardware_future_done = threading.Event()`, call `.set()`, and clear `run._hardware_thread = None`; reset `budget._lock = threading.Lock()` if `run._file_io_budget` is present.
   - Under `sys.modules.get("pubrun.reconcile.base")` (never importing `pubrun.reconcile`): reset `_DEFAULT_REGISTRY_LOCK` and `_DEFAULT_REGISTRY._lock` to fresh `threading.RLock()` instances.
4. **`src/pubrun/writer.py`, `src/pubrun/tracker.py`, `src/pubrun/capture/console.py` (E-04):**
   - Change `except Exception:` to `except BaseException:` for temp-file unlink in `src/pubrun/writer.py::_atomic_json_write`.
   - In `src/pubrun/tracker.py::Run.__init__`, wrap Phase 3 (`_bootstrap_engines()` through `_active_run = self`) in an outer `except BaseException:` handler (preserving all existing `except Exception:` Ghost Mode degradation paths) that latches `_finalized`/`_hardware_write_closed`/`is_active` under `_run_lock` (and `_finalization_started`/`_finalization_done` if present), calls `self.writer.unregister_atexit()` when `self.writer is not None`, runs `self._rollback_owned_hooks(stage="rollback")`, and re-raises `BaseException`.
   - In `src/pubrun/capture/console.py::ConsoleInterceptor.start`, add `except BaseException:` (after `except Exception:`) that calls `self._cleanup_resources()`, sets `self._started = False`, and re-raises.

## Deferred / out of scope (with reason)

- `MEM-04`, `MEM-06`, `MEM-07`: owned by child plan `7et7z8`.
  - Carrier: 7et7z8
- `MEM-08`, `MEM-09`, `MEM-10`: owned by child plan `15v5mh`.
  - Carrier: 15v5mh
- `MEM-11`: deferred at Set level in orchestrator `skc8er` (`## Deferred / out of scope (with reason)`).
  - Carrier: skc8er

## Scope check

- Over-scope: none.
- Under-scope: none. All four findings (`MEM-01`, `MEM-02`, `MEM-03`, `MEM-05`) have explicit edits, fork/duck-typing/post-wait guardrails, and observable behavioral tests.

## Required tests / validation

- Run targeted suites: `python -m pytest tests/test_exec_runner.py tests/test_runtime_safety.py tests/test_writer.py tests/test_reconcile_cli.py -q --no-cov`
- Run full regression suite: `python -m pytest tests/ -q`
- All new tests must exercise live runtime behavior (real subprocesses, simulated failures, `KeyboardInterrupt`, `_after_fork_in_child()` after held locks/permits/events) and never inspect source text.

## Spec / documentation sync

N/A: these changes repair internal resource cleanup, signal handling, and fork-safety invariants without changing public CLI flags, config keys, or manifest schemas.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/exec_wrapper/runner.py` showing unified outer `try...finally`, unawaited-child process-group/child terminate+kill+reap, `_PipeTeeThread` lock-guarded writes/flush/`detach_log_file()`, and post-wait `event_stream`/lock cleanup, plus pasted `python -m pytest tests/test_exec_runner.py -q --no-cov` output with passing tests for post-spawn failure cleanup, post-wait `KeyboardInterrupt` cleanup, and timed-out tee-thread log close (code paths: `src/pubrun/exec_wrapper/runner.py::run_exec`, `src/pubrun/exec_wrapper/runner.py::_PipeTeeThread.detach_log_file`).
  - Observed evidence:
    - `git diff -w src/pubrun/exec_wrapper/runner.py`:
      - Added `import signal`, `_CHILD_CLEANUP_GRACE_TIMEOUT_SECONDS = 2.0`, and `_terminate_and_reap_unawaited_child(proc, forwarder, *, grace_timeout=...)` sending `os.killpg(pgid, SIGTERM)` (falling back to `proc.terminate()`), waiting up to `grace_timeout`, escalating to `os.killpg(pgid, SIGKILL)` (falling back to `proc.kill()`), and reaping `proc`.
      - Added `self._log_lock = threading.Lock()` and `detach_log_file()` on `_PipeTeeThread`, guarding `_emit_log_line()` and `run()`'s final `self._log_file.flush()` under `self._log_lock`.
      - Moved `EventStream` creation, explicit `--input`/`--output` registration, `stdout.log`/`stderr.log` opening, and `forwarder.install()` inside the unified outer `try...finally` in `run_exec`; terminated and reaped unawaited children before joining tee threads; invoked `detach_log_file()` before closing `stdout_log_fh`/`stderr_log_fh`; and wrapped post-wait finalization (`watcher.record_rusage_floor`, `console_data`, `finalize_pending_registrations`, `writer.write_artifacts`) in `try...finally` closing `run_rec.event_stream` and removing `.pubrun.lock`.
    - `python3 -m pytest tests/test_exec_runner.py -q --no-cov`:
      ```text
      ...................................                                      [100%]
      35 passed in 6.29s
      ```
    - Verbose confirmation of new E-01 tests (`test_run_exec_pre_spawn_interrupt_closes_event_stream_and_log_handles`, `test_run_exec_post_spawn_failure_terminates_reaps_child_and_closes_fds`, `test_terminate_and_reap_escalates_to_sigkill_when_child_ignores_sigterm`, `test_run_exec_post_wait_keyboard_interrupt_closes_event_stream_and_removes_lock`, `test_pipe_tee_thread_detach_log_file_prevents_close_race`): `8 passed, 27 deselected in 0.50s`.
    - `python3 -m mypy src/pubrun/exec_wrapper/runner.py src/pubrun/exec_wrapper/signals.py src/pubrun/tracker.py src/pubrun/capture/console.py`: `Success: no issues found in 4 source files`.
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/exec_wrapper/signals.py` showing `getattr(proc, "returncode", None)` checks replacing `proc.poll()`, `_pending_signals` cap, and `self._proc = None` + `self._pending_signals.clear()` after handler restore in `restore()`, plus pasted `python -m pytest tests/test_exec_runner.py -q --no-cov` output passing both existing `test_interactive_tty_sigint_and_sigterm_never_call_killpg` (`_AliveProc` without `returncode`) and new tests verifying a fake `Popen` whose `poll()` raises is not called during signal forwarding, `_pending_signals` stops at `MAX_SIGNALS_RECORDED`, and `_proc`/`_pending_signals` are cleared on `restore()` (code paths: `src/pubrun/exec_wrapper/signals.py::ExecSignalForwarder._forward_signal_to_child`, `_on_signal`, `restore`).
  - Observed evidence:
    - `git diff src/pubrun/exec_wrapper/signals.py`:
      ```diff
      --- a/src/pubrun/exec_wrapper/signals.py
      +++ b/src/pubrun/exec_wrapper/signals.py
      @@ -133,7 +133,7 @@ class ExecSignalForwarder:
               self, proc: Any, signum: int, *, from_buffer: bool = False
           ) -> None:
               """Deliver ``signum`` to ``proc`` using TTY-safe or process-group semantics."""
      -        if proc.returncode is not None:
      +        if getattr(proc, "returncode", None) is not None:
                   return
      @@ -174,11 +174,10 @@ class ExecSignalForwarder:
                   if self._sigint_count <= 1 and not from_buffer:
                       return
      -            if proc.returncode is None:
      -                try:
      -                    os.kill(proc.pid, int(sigint))
      -                except (ProcessLookupError, PermissionError, OSError):
      -                    pass
      +            try:
      +                os.kill(proc.pid, int(sigint))
      +            except (ProcessLookupError, PermissionError, OSError):
      +                pass
                   return
      @@ -197,7 +196,8 @@ class ExecSignalForwarder:
               proc = self._proc
               if proc is None:
      -            self._pending_signals.append(sig_int)
      +            if len(self._pending_signals) < MAX_SIGNALS_RECORDED:
      +                self._pending_signals.append(sig_int)
                   return
      @@ -232,6 +232,8 @@ class ExecSignalForwarder:
               self._prev_handlers.clear()
               self._installed = False
      +        self._proc = None
      +        self._pending_signals.clear()
      ```
    - `python3 -m pytest tests/test_exec_runner.py -q --no-cov`: `35 passed in 6.29s` (including `test_interactive_tty_sigint_and_sigterm_never_call_killpg`, `test_forward_signal_to_child_never_polls_or_calls_send_signal`, and `test_signal_forwarder_duck_typed_proc_without_returncode_caps_pending_and_clears_on_restore`).
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/tracker.py` showing `_after_fork_in_child()` resetting `_CACHED_INDEX._files_lock` and clearing `_CACHED_INDEX`/`_CACHED_FINGERPRINT`/`_CACHED_PROVIDER`, resetting `_live_probe_sem`, replacing `watcher._stop_event` before `.set()` and replacing `watcher._lock`, resetting `_hardware_future_done`, resetting `_file_io_budget._lock`, and resetting `pubrun.reconcile.base` registry locks via `sys.modules.get`, plus pasted `python -m pytest tests/test_runtime_safety.py tests/test_reconcile_cli.py -q --no-cov` output verifying each previously acquired lock/semaphore/event is usable immediately after `_after_fork_in_child()` and `pubrun.reconcile` stays unloaded when not previously imported (code path: `src/pubrun/tracker.py::_after_fork_in_child`).
  - Observed evidence:
    - `git diff -w src/pubrun/tracker.py` (`_after_fork_in_child` hunks):
      ```diff
      @@ -204,10 +204,34 @@ def _after_fork_in_child() -> None:
           try:
               pkg_mod: Any = sys.modules.get("pubrun.capture.packages")
               if pkg_mod is not None:
      +            old_index = getattr(pkg_mod, "_CACHED_INDEX", None)
      +            if old_index is not None:
      +                old_index._files_lock = threading.Lock()
      +            pkg_mod._CACHED_INDEX = None
      +            pkg_mod._CACHED_FINGERPRINT = None
      +            pkg_mod._CACHED_PROVIDER = None
                   pkg_mod._CACHE_LOCK = threading.Lock()
           except Exception:
               pass

      +    try:
      +        fs_mod: Any = sys.modules.get("pubrun.capture.filesystem")
      +        if fs_mod is not None:
      +            max_probes = getattr(fs_mod, "_MAX_LIVE_PROBES", 8)
      +            fs_mod._live_probe_sem = threading.BoundedSemaphore(max_probes)
      +    except Exception:
      +        pass
      +
      +    try:
      +        reconcile_base_mod: Any = sys.modules.get("pubrun.reconcile.base")
      +        if reconcile_base_mod is not None:
      +            reconcile_base_mod._DEFAULT_REGISTRY_LOCK = threading.RLock()
      +            default_registry = getattr(reconcile_base_mod, "_DEFAULT_REGISTRY", None)
      +            if default_registry is not None:
      +                default_registry._lock = threading.RLock()
      +    except Exception:
      +        pass
      @@ -270,6 +294,31 @@ def _after_fork_in_child() -> None:
      +    try:
      +        watcher = getattr(run, "resource_watcher", None)
      +        if watcher is not None:
      +            watcher._stop_event = threading.Event()
      +            watcher._stop_event.set()
      +            watcher._lock = threading.Lock()
      +            run.resource_watcher = None
      +    except Exception:
      +        pass
      +
      +    try:
      +        hw_done = threading.Event()
      +        hw_done.set()
      +        run._hardware_future_done = hw_done
      +        run._hardware_thread = None
      +    except Exception:
      +        pass
      +
      +    try:
      +        budget = getattr(run, "_file_io_budget", None)
      +        if budget is not None:
      +            budget._lock = threading.Lock()
      +    except Exception:
      +        pass
      ```
    - `python3 -m pytest tests/test_runtime_safety.py tests/test_reconcile_cli.py -q --no-cov`:
      ```text
      .................................................                        [100%]
      49 passed in 10.88s
      ```
    - Includes passing `test_after_fork_in_child_resets_packages_filesystem_watcher_budget_and_reconcile_locks` and `test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar`.
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/writer.py src/pubrun/tracker.py src/pubrun/capture/console.py` showing `BaseException` cleanup/rollback paths (including `self.writer.unregister_atexit()` in `Run.__init__`), plus pasted `python -m pytest tests/test_writer.py tests/test_runtime_safety.py -q --no-cov` output verifying `KeyboardInterrupt` during `_atomic_json_write()`, `ConsoleInterceptor.start()`, and `Run.__init__` (`_bootstrap_engines`, `write_startup_manifest`, `register_root`) leaves zero `.tmp` files, zero leaked open log file descriptors, zero leaked `atexit` handlers, and restored `sys.stdout`/`sys.stderr` (code paths: `src/pubrun/writer.py::_atomic_json_write`, `src/pubrun/tracker.py::Run.__init__`, `src/pubrun/capture/console.py::ConsoleInterceptor.start`).
  - Observed evidence:
    - `src/pubrun/writer.py`: `_atomic_json_write` (lines 181-186) already unlinks `tmp_path` in `except BaseException:` from executed sibling plan `t2hiym` (commit `890c3ea`); preserved unmodified per the plan's Cross-cutting coordination rule.
    - `git diff src/pubrun/capture/console.py`:
      ```diff
      @@ -692,6 +692,10 @@ class ConsoleInterceptor:
                   self._cleanup_resources()
                   self._started = False
                   return False
      +        except BaseException:
      +            self._cleanup_resources()
      +            self._started = False
      +            raise
      ```
    - `git diff -w src/pubrun/tracker.py` (`Run.__init__` Phase 3 and `_bootstrap_engines` `BaseException` handlers): wraps `_bootstrap_engines()` through `_active_run = self` in `except BaseException:` latching `_finalization_started = True`, `_finalized = True`, `_hardware_write_closed = True`, `is_active = False`, and `_finalization_done.set()` under `_run_lock`, calling `self.writer.unregister_atexit()` when `self.writer is not None`, calling `self._rollback_owned_hooks(stage="rollback")`, and re-raising; plus localized `BaseException` guards in `_bootstrap_engines()` Steps 8, 9, and 10 so in-flight `ResourceWatcher`, `SignalExitCapture`, and `_HARDWARE_SEMAPHORE` permits cannot leak.
    - `python3 -m pytest tests/test_writer.py tests/test_runtime_safety.py -q --no-cov`:
      ```text
      ............................................                             [100%]
      44 passed in 5.73s
      ```
    - Includes passing `test_atomic_json_write_keyboard_interrupt_cleans_up_tmp_file`, `test_console_interceptor_start_keyboard_interrupt_cleans_up_streams_and_fds`, and `test_run_init_keyboard_interrupt_rolls_back_hooks_fds_lock_and_atexit[bootstrap|startup_manifest|register_root]`.
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted output of `python -m pytest tests/test_exec_runner.py tests/test_runtime_safety.py tests/test_writer.py tests/test_reconcile_cli.py -q --no-cov` AND pasted output of full `python -m pytest tests/ -q` showing all tests passing with zero failures or unexpected skips.
  - Observed evidence:
    - Targeted suite (`python3 -m pytest tests/test_exec_runner.py tests/test_runtime_safety.py tests/test_writer.py tests/test_reconcile_cli.py -q --no-cov`):
      ```text
      ........................................................................ [ 75%]
      ........................                                                 [100%]
      96 passed in 15.24s
      ```
    - Randomized targeted suite (`python3 -m pytest -p randomly tests/test_exec_runner.py tests/test_runtime_safety.py tests/test_writer.py tests/test_reconcile_cli.py -q --no-cov`):
      ```text
      ........................................................................ [ 75%]
      ........................                                                 [100%]
      96 passed in 16.15s
      ```
    - Full repository suite (`aw suite`, 6 workers, 3754 items):
      ```text
      ================= 3753 passed, 1 skipped in 175.45s (0:02:55) ==================
      ```
      (The single skip is the expected platform-guarded test on Linux; zero failures or unexpected skips.)
    - Full package type check (`python3 -m mypy src/pubrun`): `Success: no issues found in 92 source files`.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not modify code or commit until a human sets `- Status: approved` and all blocking open questions are resolved. Scope fence: edits should stay within `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified at finalization (`--scope-reason` / `--scope-ack`). Hard-MUST honesty rule: paste the actual runner output for every test and validation check (never claim success you did not run). Commit only the paths you modified via `aw commit` and never push without explicit human instruction. Lifecycle transition: when run by a runner, the runner owns `aw ipd finalize`; when executed directly by an agent, run `aw ipd finalize` only after every `E-*` is `performed` and every `V-*` is `pass`.
