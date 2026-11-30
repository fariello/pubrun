# IPD: Harden runtime lifecycle signals events and exec wrapper edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/signals.py, src/pubrun/tracker.py, src/pubrun/config.py, src/pubrun/events.py, src/pubrun/core.py, src/pubrun/exec_wrapper/runner.py, src/pubrun/exec_wrapper/signals.py, docs/api.md, docs/functional_spec.md, docs/configuration.md, tests/test_core_lifecycle_bugs.py, tests/test_exec_runner.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 1
- Highest E allocated: 09
- Author: Antigravity
- Id: 8g5pa9

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 8g5pa9 verified (set a1128-edge, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-015, PR-016, PR-017, PR-018, PR-019, PR-020, PR-021, PR-022
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (OpenCode / Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010, PR-011, PR-012, PR-013, PR-014
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering runtime lifecycle, signal handling, event streaming, reserved files, and exec wrapper boundaries.

## Goal

Close seven edge cases in `pubrun`'s run lifecycle, signal finalization, event serialization, reserved run-file protection, and the `pubrun exec` wrapper. After this plan, a host script or wrapped executable must not crash, and its run must not record a false outcome. Each fix keeps the documented outcome contract: `SIGINT`, `SIGTERM`, and `SIGHUP` make a run `"interrupted"`, and `SIGPIPE` leaves it `"completed"` (shown as `broken pipe` by `pubrun status`, per `docs/manifest.md#status`).

Two related defects belong to sibling plans and are not fixed here (see `## Deferred / out of scope`): the grandchild pipe-close hang (`EC-05`, owned by `4bmoz0` E-02) and the `proc.poll()` call in the exec signal forwarder (`EC-06` first half, owned by `4bmoz0` E-01 and `561xy8` E-02).

How the capture signal handler treats a signal whose previous disposition was the default action (`SIG_DFL`) after E-01:

```mermaid
flowchart TD
    SIG["Signal arrives, previous handler is SIG_DFL"] --> ACT{"Handler active?"}
    ACT -->|No| INACT{"Lethal signal and in_signal_finalization?"}
    INACT -->|Yes| RET["Return; the outer handler finishes and re-delivers its own signal"]
    INACT -->|No| RAISE["Restore SIG_DFL and raise_signal"]
    ACT -->|Yes| REC["Record signal in signals_received"]
    REC --> LETHAL{"Signal in _LETHAL_SIGNALS?"}
    LETHAL -->|No| RAISE
    LETHAL -->|Yes| NESTED{"in_signal_finalization?"}
    NESTED -->|Yes| RET
    NESTED -->|No| FIRST["Record _terminating_signal if unset"]
    FIRST --> PIPE{"Signal is SIGPIPE?"}
    PIPE -->|No| FATAL["Set _fatal_signal if unset so the outcome becomes interrupted"]
    PIPE -->|Yes| KEEP["Leave _fatal_signal unset so the outcome stays completed"]
    FATAL --> FIN["Run _finalize_active_run; defer handler restore until finally"]
    KEEP --> FIN
    FIN --> RAISE
```

How `Run.stop(outcome)` records an outcome after E-02:

```mermaid
flowchart TD
    STOP["Run.stop(outcome)"] --> DONE{Finalization started or finished, or current outcome is ghost?}
    DONE -->|Yes| SKIP[Keep current outcome]
    DONE -->|No| INNER{Outer references remain and new outcome is completed?}
    INNER -->|Yes| SKIP
    INNER -->|No| RANK{Current outcome is running or unknown, or new outcome ranks higher?}
    RANK -->|Yes| SET[Record new outcome]
    RANK -->|No| SKIP
    SET --> DEC[Decrement ref_count]
    SKIP --> DEC
```

The ranking is `completed` < `interrupted` < `failed`.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Run lifecycle and signal finalization

- [x] E-01 Make lethal-signal finalization complete and outcome-correct in `src/pubrun/capture/signals.py` (`SignalExitCapture.__init__`, `SignalExitCapture._make_handler`, `SignalExitCapture.uninstall`, `_finalize_active_run`, `_LETHAL_SIGNALS`, `SignalExitCapture.record_exit_code`), and add regression tests to `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. In `SignalExitCapture._make_handler`, when `previous_handler is signal.SIG_DFL`, `sig in _LETHAL_SIGNALS`, and `in_signal_finalization()` returns `True`, the handler returns at once in BOTH the active branch (after recording the signal in `signals_received`) and the `not self._active` passive-passthrough branch. It does not reset the disposition and does not call `signal.raise_signal`. The outer handler then finishes writing `manifest.json` and re-delivers its own signal. Call the `in_signal_finalization()` function, not the module variable `_finalizing_active_run`, because sibling plan `ohej4n` E-04 scopes `in_signal_finalization()` to the finalizing thread and PID.
    2. In `SignalExitCapture.uninstall`, when `in_signal_finalization()` is `True`, skip calling `_restore_signal_handlers()` (still set `_active = False`, `_installed = False`, and restore `excepthook` and `sys.exit`) so lethal signals remain intercepted during package refresh and `manifest.json` writing after `_rollback_owned_hooks` runs. In `_finalize_active_run`'s `finally:` block (preserving any thread/PID resets added by `ohej4n` E-04), after `write_artifacts()` finishes and the finalization latch is cleared, call `sig_cap._restore_signal_handlers()` on `run.signal_capture` when `not getattr(sig_cap, "_installed", True)` so no shim leaks if the process survives or `_finalize_active_run` is called in a unit test.
    3. `_LETHAL_SIGNALS` also contains `SIGINT`, `SIGPIPE`, and `SIGBREAK` when the platform defines them (use `getattr(signal, name, None)`). These signals reach this branch only when user code set them to `SIG_DFL`, because Python installs `default_int_handler` for `SIGINT` and `SIG_IGN` for `SIGPIPE` by default.
    4. `SignalExitCapture.__init__` initializes `self._terminating_signal: Optional[str] = None` separately from `self._fatal_signal`. The first lethal `SIG_DFL` signal sets `_terminating_signal` once (never overwritten by a later signal). `SIGPIPE` never sets `_fatal_signal`, so a run killed by a default-action `SIGPIPE` finalizes as `"completed"` with the `SIGPIPE` record in `signals_received`. `SIGINT` (and every other non-`SIGPIPE` lethal signal) sets `_fatal_signal` once if unset, so that run finalizes as `"interrupted"`.
    5. While `self._terminating_signal` is not `None`, `record_exit_code` records nothing, so `signals.exit_code` stays `null` (unknown) instead of `0` for a process the signal kills.
    6. Tests run a child Python process (`subprocess.run`) that sets the signal to `SIG_DFL`, calls `pubrun.start()`, and signals itself. They assert the POSIX `returncode == -signum` (`-signal.SIGINT`, `-signal.SIGPIPE`, `-signal.SIGTERM`, equivalent to shell exit status `128 + signum`), `status.outcome`, `signals.exit_code`, and `signals.signals_received` in `manifest.json`. Test BOTH nested-signal windows during `SIGTERM` finalization: (a) sending `SIGHUP` early inside `writer.write_artifacts` (before `sig_cap.uninstall()`), asserting the manifest is finalized as `"interrupted"`, lists both `SIGTERM` and `SIGHUP`, and the process exits with `-signal.SIGTERM`; and (b) sending `SIGHUP` late inside `writer._atomic_json_write` (after `sig_cap.uninstall()` has run inside `_finalize_state()`), asserting the manifest is still finalized as `"interrupted"` and the process exits with `-signal.SIGTERM` rather than `-signal.SIGHUP`. Skip each test on platforms that lack the signal, and report every skip.
  - Execution state: performed

- [x] E-02 Make `Run.stop` and `Run._finalize_state` record outcomes by escalation only in `src/pubrun/tracker.py` (`Run.stop`, `Run._finalize_state`), and add regression tests to `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. In `Run.stop`, compute `remaining = ref_count - 1` before assigning `_outcome`.
    2. Keep the current outcome when finalization has started or finished (`getattr(self, "_finalization_started", False) or getattr(self, "_finalized", False)`) or `_outcome == "ghost"`. Guarding on `_finalization_started` keeps compatibility with sibling plan `t2hiym` E-03 in either merge order.
    3. When `remaining > 0` and `outcome == "completed"`, keep the current outcome. An inner block that completes normally does not record `"completed"`.
    4. Otherwise record the new outcome only when `_outcome` is `"running"` or `"unknown"`, or the new outcome ranks higher (`completed` < `interrupted` < `failed`). An `"interrupted"` outcome therefore survives a later `stop(outcome="completed")`, and a later `"failed"` still replaces it.
    5. In `Run._finalize_state`, when `self._outcome == "interrupted"` and exit classification from `sys.exc_info()` or `_outcome_from_signal_capture()` is `"failed"`, escalate `self._outcome` to `"failed"` so an unhandled outer crash exiting via `atexit` also overrides a prior caught inner `KeyboardInterrupt`.
    6. Tests assert `manifest.json` `status.outcome` for: an outer `pubrun.start()` with a completed inner `tracked_run()` followed by an outer crash (`"failed"`; today it records `"completed"`); an inner `KeyboardInterrupt` caught by user code followed by `pubrun.stop()` (`"interrupted"`); an inner `"interrupted"` followed by an outer `tracked_run()` failure (`"failed"`); an inner `"interrupted"` followed by an unhandled outer crash exiting via `atexit` (`"failed"`); and plain nested start/stop with no error (`"completed"`). Existing nested-run lifecycle coverage (currently `tests/test_capture_isolation.py::test_nested_runs_tracked_run_audit_run_and_multi_stop`) must keep passing.
  - Execution state: performed

- [x] E-06 Treat a whitespace-only `[core].output_dir` as unset in `src/pubrun/config.py` (`_expand_output_dir`, `resolve_config_with_provenance`), and add a regression test to `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. When `core.output_dir` is a string that is empty after `.strip()` either before or after `_expand_env_with_defaults(raw)`, `_expand_output_dir` sets `core["output_dir"] = ""` and returns. `resolve_config` and `resolve_config_with_provenance` both call this function, so every reader gets `""` and falls back to `./runs`. The readers are `Run.__init__`, `Run._merge_and_migrate`, `run_exec`, `status.py::_resolve_output_dir`, `__main__.py::_resolve_output_base_dir`, and `report/checks.py::_live_paths`.
    2. In `resolve_config_with_provenance`, update `provenance["core.output_dir"]["value"] = expanded_output_dir` whenever `isinstance(expanded_output_dir, str) and "core.output_dir" in provenance` (removing the truthiness check `and expanded_output_dir`), so provenance records `""` instead of stale `"   "` after normalization.
    3. A non-string value is left unchanged.
    4. The test asserts that `resolve_config({"core": {"output_dir": "   "}})["core"]["output_dir"] == ""`, that `resolve_config_with_provenance({"core": {"output_dir": "   "}})` returns `""` in both `config["core"]["output_dir"]` and `provenance["core.output_dir"]["value"]`, that an environment variable expanding to whitespace (for example `output_dir="${SPACE_VAR}"` with `SPACE_VAR="   "`) normalizes to `""`, and that `pubrun.start(output_dir="   ")` creates its run directory under `<cwd>/runs/` and creates no directory named with spaces.
  - Execution state: performed

### Task group 2: Event stream and reserved run files

- [x] E-03 Drop an event whose payload nests too deeply in `src/pubrun/events.py` (`EventStream.emit`), and add a regression test to `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. The serialization `except` clause catches `RecursionError` with `TypeError`, `ValueError`, and `OverflowError`. The event is dropped with the existing `pubrun: event '<type>' dropped (payload not JSON-serializable): ...` warning.
    2. The test emits an annotation with a 5,000-level nested dict, then a normal annotation. It asserts that no exception reaches the caller, that the warning is logged, and that `events.jsonl` contains the second event.
  - Execution state: performed

- [x] E-07 Reserve `reconciliation.json` in `src/pubrun/core.py` (`_RESERVED_RUN_FILES`), and add a regression test to `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. `_RESERVED_RUN_FILES` contains `"reconciliation.json"`.
    2. `pubrun.report("reconciliation", {...})` and `pubrun.artifact("reconciliation.json", ...)` do not raise. Each logs the existing `pubrun: failed to write report '<name>': ...` or `pubrun: failed to write artifact '<name>': ...` warning and writes no `reconciliation.json` file. The same check is case-insensitive (`"RECONCILIATION.json"`).
    3. The test asserts the warning text and that `reconciliation.json` is absent from the run directory.
  - Execution state: performed

### Task group 3: Exec wrapper boundaries

- [x] E-04 Degrade to Ghost Mode on any invalid `[core].output_dir` in `src/pubrun/exec_wrapper/runner.py` (`run_exec`), and add a regression test to `tests/test_exec_runner.py`.
  - Depends on: none
  - Expected outcome:
    1. The `except` clause around run-directory creation and the writability probe catches `(OSError, TypeError, ValueError)`.
    2. A non-string `output_dir` (for example `5`) or a path that contains a NUL character (`"a\x00b"`) prints the existing `Unable to create writable run directory (...)` Ghost Mode warning and runs the child through `_passthrough_exec`. `run_exec` returns the child's exit code. Today it raises `TypeError` or `ValueError` before the child starts.
    3. The test asserts the child's exit code (for example `7`) and the Ghost Mode warning on stderr for both values.
  - Execution state: performed

- [x] E-08 Classify `pubrun exec` interrupt exits correctly after `MAX_SIGNALS_RECORDED` signals in `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder._record_signal`, `ExecSignalForwarder._translate_status`), and add a regression test to `tests/test_exec_runner.py`.
  - Depends on: none
  - Expected outcome:
    1. Import `Set` from `typing` and initialize `self._seen_signal_numbers: Set[int] = set()` in `ExecSignalForwarder.__init__` (`typing.Set`, for Python 3.8). `_record_signal` adds `int(signum)` to `_seen_signal_numbers` before the cap check. The set holds at most one entry per signal number.
    2. `_translate_status` builds `received_sigs` from `_seen_signal_numbers`, not from the capped `_signals_received` list.
    3. The test records `MAX_SIGNALS_RECORDED + 5` non-interrupt signals using `int(getattr(signal, "SIGUSR1", 99))` (so the test runs on Linux, macOS, and Windows without `AttributeError`) and then one `int(signal.SIGTERM)`. It asserts `_translate_status(143) == (143, "interrupted", None)` (today it returns `"failed"`) and that `signals_truncated` still counts the dropped records.
    4. Sibling plan `4bmoz0` E-07 also edits `_translate_status` (it maps `128 + signum` for `SIGHUP`). Whichever plan lands second keeps both changes.
  - Execution state: performed

### Task group 4: Documentation and validation

- [x] E-09 Update the documented contracts in `docs/api.md`, `docs/functional_spec.md`, and `docs/configuration.md`.
  - Depends on: E-01, E-02, E-06, E-07
  - Expected outcome:
    1. `docs/api.md#pubrun.stop()` ("Explicit `pubrun.stop()`" bullet, near line 114) and `docs/functional_spec.md#19.2 Finalization Lifecycle` (step 1, near line 1028) state the E-02 rule: an inner `stop()` that completes normally does not record `"completed"` while outer references remain, and an outcome is replaced only by a higher-ranked one (`completed` < `interrupted` < `failed`; `"ghost"` is never replaced).
    2. Both "Reserved filename protection" bullets in `docs/api.md#pubrun.report(name: str, data: Any)` and `docs/api.md#pubrun.artifact(filename: str, content: Any)` (near lines 324 and 337) list `reconciliation.json`.
    3. The `output_dir` row in `docs/configuration.md#[core]` (near line 55) states that an empty or whitespace-only value defaults to `./runs/`.
    4. Write no em or en dashes in these user-facing files.
  - Execution state: performed

- [x] E-05 Run the targeted regression suites and the three static type checks.
  - Depends on: E-01, E-02, E-03, E-04, E-06, E-07, E-08, E-09
  - Expected outcome: `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_tracker.py tests/test_signals.py tests/test_events.py tests/test_config.py tests/test_explicit_api.py tests/test_capture_isolation.py tests/test_cli.py tests/test_exec_runner.py tests/test_exec_cli.py --no-cov -p randomly` exits `0`. `mypy`, `mypy --platform win32`, and `mypy --platform darwin` each exit `0` (the file list comes from `[tool.mypy] files` in `pyproject.toml`).
  - Execution state: performed

## Project conventions discovered (Step 0)

- The core library must stay Python 3.8+ standard-library-only (zero third-party runtime dependencies on Python 3.11+). `src/pubrun/exec_wrapper/` must stay CLI-only and must never load on `import pubrun`.
- Tests must validate observable behavior, outputs, exit codes, and side effects. Never write code-pinning tests that use `inspect`, `ast`, or source regexes.
- Validate with `python -m pytest --no-cov -p randomly` (matching CI) and the three `mypy` runs: `mypy`, `mypy --platform win32`, `mypy --platform darwin` (`.github/workflows/ci.yml` `typecheck` job, lines 257-262).
- `AGENTS.md` "Matrix-validation discipline": behavior that varies by operating system (here, which signals exist and how `SIG_DFL` delivery ends a process) must pass the full CI matrix (3 operating systems, Python 3.8 to 3.14) before the work counts as complete.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-01 | High | Low (functionality) | QA / Software Engineer | `src/pubrun/capture/signals.py` (`SignalExitCapture._make_handler`, `SignalExitCapture.uninstall`): a second lethal signal during finalization reaches `_finalize_active_run()`, which returns early on its re-entry latch, and the handler then runs `signal.signal(sig, SIG_DFL); signal.raise_signal(sig)`. In addition, `SignalExitCapture.uninstall()` runs inside `_finalize_state()` before `manifest.json` is written, restoring `SIG_DFL` across the remaining disk-write window (and the `not self._active` branch also lacks an `in_signal_finalization()` guard). The process dies before `manifest.json` is written, so the run stays `"running"` and `pubrun status` later shows it as crashed (reproduced in review). The nested signal also overwrites `_fatal_signal`. A default-action (`SIG_DFL`) `SIGINT`, `SIGPIPE`, or `SIGBREAK` kills the process with no finalization, because `_LETHAL_SIGNALS` holds only `SIGTERM`, `SIGHUP`, `SIGUSR1`, and `SIGUSR2`. |
| EC-02 | High | Low-Medium (functionality) | QA / Software Engineer | `src/pubrun/tracker.py` (`Run.stop`): an inner `stop(outcome="completed")` assigns `_outcome` before `ref_count` is decremented, so a later outer crash is recorded as `"completed"` (reproduced in review). An `"interrupted"` outcome can be overwritten by a later `"completed"`, because only `"failed"` and `"ghost"` are sticky. |
| EC-05 | High | Medium (functionality) | QA / Software Engineer | `src/pubrun/exec_wrapper/runner.py` (`run_exec` `finally` block): when a background grandchild keeps stdout or stderr open, `tee_thread.join(timeout=5.0)` returns with the tee thread still blocked in a read, and `pipe.close()` then blocks indefinitely (reproduced in review with `console_mode="basic"`). Owned by `4bmoz0` E-02; see Deferred. |
| EC-06 | Medium | Low (functionality) | Software Engineer | `src/pubrun/exec_wrapper/signals.py`: (a) `_forward_signal_to_child` calls `proc.poll()` inside the signal handler (lines 131 and 165), which can reap the child before `wait_child`'s `os.wait4` and lose its resource usage (`rusage`). It cannot deadlock, because CPython's `Popen._internal_poll` acquires `_waitpid_lock` without blocking. `Popen.send_signal` also calls `poll()` itself (bpo-38630). Owned by `4bmoz0` E-01 and `561xy8` E-02; see Deferred. (b) `_translate_status` reads the capped `_signals_received` list, so after `MAX_SIGNALS_RECORDED` signals a later `SIGTERM` exit `143` is classified `"failed"` (reproduced in review). Part (b) is fixed here (E-08). |
| EC-08 | Medium | Low (functionality) | QA Engineer | `src/pubrun/exec_wrapper/runner.py` (`run_exec`) catches only `OSError` while creating the run directory, so a non-string `output_dir` raises `TypeError` and a NUL character raises `ValueError` before the child starts. A whitespace-only `output_dir` passes the truthiness checks in `config.py`, `tracker.py`, `runner.py`, `status.py`, `__main__.py`, and `report/checks.py`, and `pubrun.start(output_dir="   ")` creates a directory literally named `"   "` (reproduced in review). |
| EC-09 | Medium | Low (functionality) | QA Engineer | `src/pubrun/events.py` (`EventStream.emit`) catches `(TypeError, ValueError, OverflowError)` but not `RecursionError`, so a deeply nested non-circular payload raises into the host script (reproduced in review). |
| EC-10 | Medium | Low (security) | Security / QA Engineer | `src/pubrun/core.py` (`_RESERVED_RUN_FILES`) omits `"reconciliation.json"`, so `pubrun.report("reconciliation", ...)` or `pubrun.artifact("reconciliation.json", ...)` can create or overwrite the reconciliation sidecar that `src/pubrun/status.py` reads as trusted metadata. |

## Proposed changes (ordered, validatable)

1. **E-01, `src/pubrun/capture/signals.py`:** return early from a nested lethal `SIG_DFL` signal in both active and passive-passthrough branches; defer `_restore_signal_handlers()` during `in_signal_finalization()` until `_finalize_active_run`'s `finally:`; add `SIGINT`, `SIGPIPE`, and `SIGBREAK` to `_LETHAL_SIGNALS`; track `_terminating_signal` separately from `_fatal_signal` (first lethal signal wins, `SIGPIPE` never sets `_fatal_signal`); leave `exit_code` `null` while `_terminating_signal` is set.
2. **E-02, `src/pubrun/tracker.py`:** record a `stop()` outcome by escalation only, guard on both `_finalization_started` and `_finalized`, ignore an inner `"completed"` while outer references remain, and escalate `"interrupted"` to `"failed"` in `_finalize_state` on unhandled outer crashes.
3. **E-06, `src/pubrun/config.py`:** normalize a whitespace-only `core.output_dir` (raw or env-expanded) to `""` in `_expand_output_dir`, and keep `resolve_config_with_provenance` provenance consistent with the normalized `""` value.
4. **E-03, `src/pubrun/events.py`:** catch `RecursionError` in `EventStream.emit` and drop the event with the existing warning.
5. **E-07, `src/pubrun/core.py`:** add `"reconciliation.json"` to `_RESERVED_RUN_FILES`.
6. **E-04, `src/pubrun/exec_wrapper/runner.py`:** catch `(OSError, TypeError, ValueError)` around run-directory creation and fall back to `_passthrough_exec`.
7. **E-08, `src/pubrun/exec_wrapper/signals.py`:** track every seen signal number in `_seen_signal_numbers` and use it in `_translate_status`.
8. **E-09, documentation:** update `docs/api.md`, `docs/functional_spec.md`, and `docs/configuration.md`.
9. **E-05:** run the targeted suites (`--no-cov -p randomly`, including `tests/test_tracker.py`) and the three `mypy` checks.

## Deferred / out of scope (with reason)

- **Ghost Mode singleton replacement on a later `pubrun.start(output_dir=writable)` (`EC-49`):** deferred because its Remediation Risk is `Medium-High` on functionality. Orchestrator `q0ncqb` records the reason under its Deferred section.
  - Carrier: q0ncqb
- **Grandchild pipe-close hang in `run_exec` (`EC-05`):** not fixed here, so two plans do not rewrite the same `finally` block in different ways. Sibling plan `4bmoz0` E-02 skips `pipe.close()` while the tee thread is alive and marks console capture `"partial"`. A review probe confirmed that approach returns in about 10 seconds where the current code blocks indefinitely.
  - Carrier: 4bmoz0
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-05-4bmoz0-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md
- **`proc.poll()` inside `ExecSignalForwarder._forward_signal_to_child` (`EC-06` part a):** not fixed here. `4bmoz0` E-01 replaces both `proc.poll()` (with `proc.returncode`) and POSIX `proc.send_signal` (with `os.kill`), while `561xy8` E-02 replaces `proc.poll()` with `proc.returncode` (still keeping `proc.send_signal`, which calls `poll()` internally on Python 3.9+, so `4bmoz0` E-01 is the complete fix).
  - Carrier: 4bmoz0
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-05-4bmoz0-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md
- **`CHANGELOG.md` is not edited here.**
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time, as sibling plan `hs7ist` also records.

## Scope check

- Over-scope: none. Each E-item traces to one finding row (EC-01 to E-01, EC-02 to E-02, EC-08 to E-04 and E-06, EC-09 to E-03, EC-10 to E-07, EC-06 part b to E-08) or to the documentation they change (E-09).
- Under-scope: none after review. Review added `src/pubrun/config.py` (E-06, including provenance sync), post-`uninstall()` nested-signal protection (E-01), `_finalize_state` escalation and `_finalization_started` compatibility (E-02), the documentation updates (E-09), and `tests/test_tracker.py` plus `--no-cov -p randomly` in E-05.

## Required tests / validation

1. Add the regression tests named in E-01, E-02, E-03, E-06, and E-07 to `tests/test_core_lifecycle_bugs.py`, and those named in E-04 and E-08 to `tests/test_exec_runner.py`. Every test calls the code and asserts outputs, exit codes, log text, or files on disk.
2. Run `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_tracker.py tests/test_signals.py tests/test_events.py tests/test_config.py tests/test_explicit_api.py tests/test_capture_isolation.py tests/test_cli.py tests/test_exec_runner.py tests/test_exec_cli.py --no-cov -p randomly`.
3. Run `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
4. Report every skipped test, for example a signal test skipped on a platform without that signal, as skipped, not as passed.
5. Matrix validation: the signal tests behave differently by operating system. The executor does not push. After a human pushes the Set, the CI matrix must pass before the Set is complete. Child `386ej4` owns whole-Set verification.

## Spec / documentation sync

E-09 changes three user-facing documents:

- `docs/api.md`: the `pubrun.stop()` outcome rule and the two reserved-filename lists.
- `docs/functional_spec.md`: stop step 1, the same outcome rule.
- `docs/configuration.md`: the `output_dir` default for whitespace-only values.

`docs/manifest.md#status` already states that a `SIGPIPE` run stays `"completed"` and is shown as `broken pipe`. E-01 keeps that contract, so that file does not change. No `.spec.md` file is amended.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [x] V-01 validates E-01
  - Required evidence: pasted `git diff src/pubrun/capture/signals.py` (showing `_terminating_signal`, deferred `_restore_signal_handlers()` during `in_signal_finalization()`, and early return in both active and passive-passthrough branches), and pasted `pytest` output for the new E-01 tests, with test names that show each case: (1) `SIG_DFL` `SIGINT` exits with POSIX `returncode == -signal.SIGINT` (`-2`, shell `130`) and `status.outcome == "interrupted"`; (2) `SIG_DFL` `SIGPIPE` exits with POSIX `returncode == -signal.SIGPIPE` (`-13`, shell `141`), `status.outcome == "completed"`, `signals.exit_code` `null`, and a `SIGPIPE` entry in `signals_received`; (3) a `SIGHUP` sent early inside `writer.write_artifacts` (before `uninstall()`) during `SIGTERM` finalization produces a finalized `"interrupted"` manifest that lists both signals and exits `-signal.SIGTERM` (`-15`, shell `143`); (4) a `SIGHUP` sent late inside `writer._atomic_json_write` (after `uninstall()`) during `SIGTERM` finalization still produces a finalized `"interrupted"` manifest and exits `-signal.SIGTERM`. Paste the skip list if any case was skipped.
  - Observed evidence:
    `git diff src/pubrun/capture/signals.py`:
    ```diff
    diff --git a/src/pubrun/capture/signals.py b/src/pubrun/capture/signals.py
    index 5ba8703..ef4ee3a 100644
    --- a/src/pubrun/capture/signals.py
    +++ b/src/pubrun/capture/signals.py
    @@ -40,7 +40,15 @@ _TARGET_SIGNALS: List[str] = [
     # Signals that will kill the process when delivered with SIG_DFL disposition.
     # For these, we must finalize the run before re-delivering.
     _LETHAL_SIGNALS: set = set()
    -for _sig_name in ("SIGTERM", "SIGHUP", "SIGUSR1", "SIGUSR2"):
    +for _sig_name in (
    +    "SIGTERM",
    +    "SIGHUP",
    +    "SIGUSR1",
    +    "SIGUSR2",
    +    "SIGINT",
    +    "SIGPIPE",
    +    "SIGBREAK",
    +):
         _sig = getattr(signal, _sig_name, None)
         if _sig is not None:
             _LETHAL_SIGNALS.add(_sig)
    @@ -163,6 +171,7 @@ def _finalize_active_run() -> None:
         _finalizing_pid = pid
         _finalizing_generation += 1
         _finalizing_active_run = True
    +    run: Any = None
         try:
             from pubrun.tracker import get_current_run
             run = get_current_run()
    @@ -181,6 +190,16 @@ def _finalize_active_run() -> None:
             _timed_out_locks.clear()
             _finalizing_thread_ident = None
             _finalizing_pid = None
    +        sig_cap = (
    +            getattr(run, "signal_capture", None)
    +            if run is not None and getattr(run, "pid", pid) == pid
    +            else None
    +        )
    +        if sig_cap is not None and not getattr(sig_cap, "_installed", True):
    +            try:
    +                sig_cap._restore_signal_handlers()
    +            except Exception:
    +                pass
    @@ -204,6 +223,7 @@ class SignalExitCapture:
             self._signals_received: List[Dict[str, Any]] = []
             self._signals_truncated: int = 0
             self._fatal_signal: Optional[str] = None
    +        self._terminating_signal: Optional[str] = None
             self._exit_code: Optional[int] = None
    @@ -264,10 +284,11 @@ class SignalExitCapture:
                 return
             self._active = False
             self._installed = False
    -        try:
    -            self._restore_signal_handlers()
    -        except Exception:
    -            pass
    +        if not in_signal_finalization():
    +            try:
    +                self._restore_signal_handlers()
    +            except Exception:
    +                pass
    @@ -328,8 +349,11 @@ class SignalExitCapture:
             Keeps the first recorded value, so a finalization-time default never
             overwrites a code captured from ``sys.exit`` or an unhandled exception.
    +        Does nothing while a lethal ``SIG_DFL`` signal is terminating the process.
             """
             with self._lock:
    +            if self._terminating_signal is not None:
    +                return
                 if self._exit_code is None:
                     self._exit_code = code
    @@ -437,6 +461,8 @@ class SignalExitCapture:
                     # Passive passthrough after uninstall: no recording, no
                     # _finalize_active_run(), and never reinstall _handler on SIG_DFL.
                     if previous_handler is signal.SIG_DFL:
    +                    if sig in _LETHAL_SIGNALS and in_signal_finalization():
    +                        return
                         signal.signal(sig, signal.SIG_DFL)
                         signal.raise_signal(sig)
    @@ -465,11 +491,18 @@ class SignalExitCapture:
                 if previous_handler is signal.SIG_DFL:
                     if sig in _LETHAL_SIGNALS:
    -                    self._fatal_signal = sig_name
    +                    if in_signal_finalization():
    +                        return
    +                    if self._terminating_signal is None:
    +                        self._terminating_signal = sig_name
    +                    if sig_name != "SIGPIPE" and self._fatal_signal is None:
    +                        self._fatal_signal = sig_name
                         _finalize_active_run()
    ```
    `pytest` output (0 skipped on Linux):
    ```text
    tests/test_core_lifecycle_bugs.py::TestLethalSignalFinalizationEdgeCases::test_sig_dfl_sigint_finalizes_interrupted PASSED [  8%]
    tests/test_core_lifecycle_bugs.py::TestLethalSignalFinalizationEdgeCases::test_sig_dfl_sigpipe_finalizes_completed_with_null_exit_code PASSED [ 16%]
    tests/test_core_lifecycle_bugs.py::TestLethalSignalFinalizationEdgeCases::test_nested_sighup_early_in_write_artifacts_during_sigterm PASSED [ 25%]
    tests/test_core_lifecycle_bugs.py::TestLethalSignalFinalizationEdgeCases::test_nested_sighup_late_in_atomic_json_write_after_uninstall_during_sigterm PASSED [ 33%]
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: pasted `git diff src/pubrun/tracker.py` (showing `Run.stop` escalation, `_finalization_started`/`_finalized` guard, and `Run._finalize_state` `"interrupted"` -> `"failed"` escalation), and pasted `pytest` output for the five E-02 cases: completed inner block then outer crash gives `"failed"`; caught inner `KeyboardInterrupt` then `pubrun.stop()` gives `"interrupted"`; inner `"interrupted"` then outer `tracked_run()` failure gives `"failed"`; inner `"interrupted"` then unhandled outer crash via `atexit` gives `"failed"`; plain nested start/stop gives `"completed"`. Also paste passing output for existing nested-run lifecycle coverage (currently `tests/test_capture_isolation.py::test_nested_runs_tracked_run_audit_run_and_multi_stop`).
  - Observed evidence:
    `git diff src/pubrun/tracker.py`:
    ```diff
    diff --git a/src/pubrun/tracker.py b/src/pubrun/tracker.py
    index b72f876..40fd9b5 100644
    --- a/src/pubrun/tracker.py
    +++ b/src/pubrun/tracker.py
    @@ -556,6 +556,15 @@ def _normalize_overrides(overrides: Optional[Dict[str, Any]]) -> Dict[str, Any]:
         return normalized


    +# Outcome severity ranking for escalation-only recording in Run.stop() and
    +# Run._finalize_state(). "ghost" is sticky and handled separately.
    +_OUTCOME_RANK: Dict[str, int] = {
    +    "completed": 1,
    +    "interrupted": 2,
    +    "failed": 3,
    +}
    +
    +
     class Run:
    @@ -2141,22 +2150,24 @@ class Run:
                         self._hardware_write_closed = True

                 exc_type, exc_val, _ = sys.exc_info()
    -            if self._outcome in ("unknown", "running"):
    +            if self._outcome in ("unknown", "running", "interrupted"):
                     if exc_val is not None:
                         from pubrun.core import _classify_exit_outcome
    -                    self._outcome = _classify_exit_outcome(exc_val)
    +                    inferred_outcome = _classify_exit_outcome(exc_val)
                     elif exc_type is not None:
                         if isinstance(exc_type, type) and issubclass(exc_type, KeyboardInterrupt):
    -                        self._outcome = "interrupted"
    +                        inferred_outcome = "interrupted"
                         else:
    -                        self._outcome = "failed"
    +                        inferred_outcome = "failed"
                     else:
    -                    self._outcome = self._outcome_from_signal_capture()
    +                    inferred_outcome = self._outcome_from_signal_capture()
    +                if self._outcome in ("unknown", "running") or inferred_outcome == "failed":
    +                    self._outcome = inferred_outcome
    @@ -2420,13 +2434,25 @@ class Run:
                     except Exception:
                         pass
             with _run_lock:
    +            remaining = getattr(self, "ref_count", 1) - 1
                 if (
                     not getattr(self, "_finalization_started", False)
                     and not getattr(self, "_finalized", False)
    -                and self._outcome not in ("failed", "ghost")
    +                and self._outcome != "ghost"
                 ):
    -                self._outcome = outcome
    -            self.ref_count = getattr(self, "ref_count", 1) - 1
    +                if not (remaining > 0 and outcome == "completed"):
    +                    current_rank = _OUTCOME_RANK.get(self._outcome)
    +                    new_rank = _OUTCOME_RANK.get(outcome)
    +                    if (
    +                        self._outcome in ("running", "unknown")
    +                        or (
    +                            current_rank is not None
    +                            and new_rank is not None
    +                            and new_rank > current_rank
    +                        )
    +                    ):
    +                        self._outcome = outcome
    +            self.ref_count = remaining
                 if self.ref_count > 0:
                     return  # Still referenced by an outer wrapper.
    ```
    `pytest` output:
    ```text
    tests/test_core_lifecycle_bugs.py::TestNestedStopOutcomeEscalation::test_outer_start_completed_inner_tracked_run_then_outer_crash_records_failed PASSED [ 41%]
    tests/test_core_lifecycle_bugs.py::TestNestedStopOutcomeEscalation::test_inner_caught_keyboard_interrupt_then_outer_stop_records_interrupted PASSED [ 50%]
    tests/test_core_lifecycle_bugs.py::TestNestedStopOutcomeEscalation::test_inner_interrupted_then_outer_tracked_run_failure_records_failed PASSED [ 58%]
    tests/test_core_lifecycle_bugs.py::TestNestedStopOutcomeEscalation::test_inner_interrupted_then_unhandled_outer_crash_via_atexit_records_failed PASSED [ 66%]
    tests/test_core_lifecycle_bugs.py::TestNestedStopOutcomeEscalation::test_plain_nested_start_stop_no_error_records_completed PASSED [ 75%]
    tests/test_capture_isolation.py::test_nested_runs_tracked_run_audit_run_and_multi_stop PASSED [ 50%]
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: pasted `git diff src/pubrun/events.py`, and pasted `pytest` output for the E-03 test showing that the 5,000-level payload raised nothing, the `dropped (payload not JSON-serializable)` warning was logged, and the following annotation is present in `events.jsonl`.
  - Observed evidence:
    `git diff src/pubrun/events.py`:
    ```diff
    diff --git a/src/pubrun/events.py b/src/pubrun/events.py
    index 670d038..bfc3cfe 100644
    --- a/src/pubrun/events.py
    +++ b/src/pubrun/events.py
    @@ -118,7 +118,7 @@ class EventStream:
             # Serialize outside the lock for reduced contention (PERF-06).
             try:
                 line = json.dumps(_sanitize_json_value(record), allow_nan=False) + "\n"
    -        except (TypeError, ValueError, OverflowError) as ser_err:
    +        except (TypeError, ValueError, OverflowError, RecursionError) as ser_err:
                 # BUG-05: Non-serializable payload -- log at warning so user knows.
                 logger.warning(
                     f"pubrun: event '{event_type}' dropped (payload not JSON-serializable): {ser_err}"
    ```
    `pytest` output:
    ```text
    tests/test_core_lifecycle_bugs.py::TestEventStreamDeepNesting::test_deeply_nested_payload_dropped_and_subsequent_event_written PASSED [ 91%]
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: pasted `git diff src/pubrun/exec_wrapper/runner.py`, and pasted `pytest` output for the E-04 test showing that `output_dir=5` and `output_dir="a\x00b"` each return the child's exit code and print the Ghost Mode warning.
  - Observed evidence:
    `git diff src/pubrun/exec_wrapper/runner.py`:
    ```diff
    diff --git a/src/pubrun/exec_wrapper/runner.py b/src/pubrun/exec_wrapper/runner.py
    index bee125c..1060810 100644
    --- a/src/pubrun/exec_wrapper/runner.py
    +++ b/src/pubrun/exec_wrapper/runner.py
    @@ -763,7 +763,7 @@ def run_exec(
             with open(probe_path, "wb"):
                 pass
             probe_path.unlink()
    -    except OSError as exc:
    +    except (OSError, TypeError, ValueError) as exc:
             safe_detail = format_safe_error_detail(exc, config)
             cli_output.warn(
                 f"Unable to create writable run directory ({safe_detail}). "
    ```
    `pytest` output:
    ```text
    tests/test_exec_runner.py::TestSignalForwarderEdgeCases::test_run_exec_invalid_output_dir_degrades_to_ghost_mode PASSED [100%]
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: pasted final summary lines of the `python -m pytest` command in E-05 (including `tests/test_tracker.py` and `--no-cov -p randomly`) with exit code `0` and the count of passed and skipped tests, and the pasted final line of each of `mypy`, `mypy --platform win32`, and `mypy --platform darwin` with exit code `0`.
  - Observed evidence:
    `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_tracker.py tests/test_signals.py tests/test_events.py tests/test_config.py tests/test_explicit_api.py tests/test_capture_isolation.py tests/test_cli.py tests/test_exec_runner.py tests/test_exec_cli.py --no-cov -p randomly` (exit code 0, 460 passed, 0 skipped):
    ```text
    Using --randomly-seed=240311185
    collected 460 items
    ======================= 460 passed in 102.53s (0:01:42) ========================
    ```
    Static type checks (`mypy && mypy --platform win32 && mypy --platform darwin`, exit code 0):
    ```text
    mypy:                   Success: no issues found in 92 source files
    mypy --platform win32:  Success: no issues found in 92 source files
    mypy --platform darwin: Success: no issues found in 92 source files
    ```
  - Result: pass

- [x] V-06 validates E-06
  - Required evidence: pasted `git diff src/pubrun/config.py` (showing raw and post-expansion whitespace normalization in `_expand_output_dir` and provenance sync in `resolve_config_with_provenance`), and pasted `pytest` output for the E-06 test showing `resolve_config` returns `""` for `"   "` and whitespace-expanding env vars, `resolve_config_with_provenance` returns `""` in both `config` and `provenance`, and `pubrun.start(output_dir="   ")` created its run directory under `<cwd>/runs/`. Also paste passing output for the existing whitespace `PUBRUN_OUTPUT_DIR` coverage in `tests/test_cli.py`.
  - Observed evidence:
    `git diff src/pubrun/config.py`:
    ```diff
    diff --git a/src/pubrun/config.py b/src/pubrun/config.py
    index fb37f3e..1e9e10d 100644
    --- a/src/pubrun/config.py
    +++ b/src/pubrun/config.py
    @@ -459,15 +459,21 @@ def _expand_output_dir(
         winning_layer: Optional[str] = None,
     ) -> None:
         """Expand env vars (including ``${VAR:-default}``) and ``~`` in ``core.output_dir``,
    -    anchoring relative local-layer paths to ``anchor_dir``."""
    +    normalizing whitespace-only values to ``""`` and anchoring relative local-layer
    +    paths to ``anchor_dir``."""
         core = _section(config, "core")
         raw = core.get("output_dir")
    -    if isinstance(raw, str) and raw:
    +    if isinstance(raw, str):
    +        if not raw.strip():
    +            core["output_dir"] = ""
    +            return
             expanded = _expand_env_with_defaults(raw)
    +        if not expanded.strip():
    +            core["output_dir"] = ""
    +            return
             if (
                 winning_layer == "local"
                 and anchor_dir is not None
    -            and expanded.strip()
                 and not Path(expanded).is_absolute()
                 and not os.path.isabs(expanded)
             ):
    @@ -548,7 +554,6 @@ def resolve_config_with_provenance(overrides: Optional[Dict[str, Any]] = None):
         expanded_output_dir = _section(config, "core").get("output_dir")
         if (
             isinstance(expanded_output_dir, str)
    -        and expanded_output_dir
             and "core.output_dir" in provenance
         ):
             provenance["core.output_dir"]["value"] = expanded_output_dir
    ```
    `pytest` output:
    ```text
    tests/test_core_lifecycle_bugs.py::TestWhitespaceOutputDirConfig::test_whitespace_output_dir_normalizes_and_defaults_to_runs PASSED [ 83%]
    tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea::test_config_pubrun_output_dir_and_var_tilde_expansion PASSED [100%]
    ```
  - Result: pass

- [x] V-07 validates E-07
  - Required evidence: pasted `git diff src/pubrun/core.py`, and pasted `pytest` output for the E-07 test showing the `failed to write report` and `failed to write artifact` warnings, the case-insensitive check, and that no `reconciliation.json` exists in the run directory. Also paste passing output for existing reserved-filename coverage (currently `tests/test_explicit_api.py::test_report_and_artifact_reject_blank_and_reserved_names_case_insensitively`).
  - Observed evidence:
    `git diff src/pubrun/core.py`:
    ```diff
    diff --git a/src/pubrun/core.py b/src/pubrun/core.py
    index 681774a..5dc244b 100644
    --- a/src/pubrun/core.py
    +++ b/src/pubrun/core.py
    @@ -1078,6 +1078,7 @@ _RESERVED_RUN_FILES = frozenset(
             "events.jsonl",
             "stdout.log",
             "stderr.log",
    +        "reconciliation.json",
         }
     )
    ```
    `pytest` output:
    ```text
    tests/test_core_lifecycle_bugs.py::TestReservedReconciliationFile::test_report_and_artifact_reject_reconciliation_json_case_insensitively PASSED [100%]
    tests/test_explicit_api.py::test_report_and_artifact_reject_blank_and_reserved_names_case_insensitively PASSED [100%]
    ```
  - Result: pass

- [x] V-08 validates E-08
  - Required evidence: pasted `git diff src/pubrun/exec_wrapper/signals.py`, and pasted `pytest` output for the E-08 test showing `_translate_status(143)` returns `(143, "interrupted", None)` after `MAX_SIGNALS_RECORDED + 5` cross-platform non-interrupt records (`getattr(signal, "SIGUSR1", 99)`) and one `SIGTERM`, with `signals_truncated` counting the dropped records. Also paste passing output for existing signal-cap truncation coverage (currently `test_signals_truncation_respects_cap`).
  - Observed evidence:
    `git diff src/pubrun/exec_wrapper/signals.py`:
    ```diff
    diff --git a/src/pubrun/exec_wrapper/signals.py b/src/pubrun/exec_wrapper/signals.py
    index 96025fc..1fb0946 100644
    --- a/src/pubrun/exec_wrapper/signals.py
    +++ b/src/pubrun/exec_wrapper/signals.py
    @@ -14,7 +14,7 @@ import signal
     import subprocess
     import sys
     import time
    -from typing import Any, Dict, List, Optional, Sequence, Tuple
    +from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

     MAX_SIGNALS_RECORDED: int = 1000

    @@ -101,6 +101,7 @@ class ExecSignalForwarder:
             self._proc: Optional[Any] = None
             self._prev_handlers: Dict[int, Any] = {}
             self._signals_received: List[Dict[str, Any]] = []
    +        self._seen_signal_numbers: Set[int] = set()
             self._signals_truncated: int = 0
             self._pending_signals: List[int] = []
             self._sigint_count: int = 0
    @@ -115,11 +116,13 @@ class ExecSignalForwarder:

         def _record_signal(self, signum: int) -> None:
             """Record one received OS signal while respecting ``MAX_SIGNALS_RECORDED``."""
    +        sig_int = int(signum)
    +        self._seen_signal_numbers.add(sig_int)
             if len(self._signals_received) < MAX_SIGNALS_RECORDED:
                 self._signals_received.append(
                     {
    -                    "signal": int(signum),
    -                    "signal_name": _signal_name(int(signum)),
    +                    "signal": sig_int,
    +                    "signal_name": _signal_name(sig_int),
                         "timestamp_utc": time.time(),
                     }
                 )
    @@ -351,7 +354,7 @@ class ExecSignalForwarder:

         def _translate_status(self, returncode: int) -> Tuple[int, str, Optional[int]]:
             """Translate raw ``Popen.returncode`` to ``(exit_code, outcome, terminating_signal)``."""
    -        received_sigs = {rec["signal"] for rec in self._signals_received}
    +        received_sigs = self._seen_signal_numbers
             interrupt_sigs = set(_interrupt_signal_numbers())
    ```
    `pytest` output:
    ```text
    tests/test_exec_runner.py::TestSignalForwarderEdgeCases::test_signals_truncation_respects_cap PASSED [ 33%]
    tests/test_exec_runner.py::TestSignalForwarderEdgeCases::test_translate_status_classifies_sigterm_after_max_signals_recorded PASSED [ 66%]
    ```
  - Result: pass

- [x] V-09 validates E-09
  - Required evidence: pasted `git diff docs/api.md docs/functional_spec.md docs/configuration.md` showing the stop outcome rule in both stop sections, `reconciliation.json` in both reserved-filename lists, and the whitespace-only `output_dir` default. Also paste the command `git diff docs/api.md docs/functional_spec.md docs/configuration.md | grep -n "^+.*[–—]"` (or against the committed diff via `git show HEAD -- ...`) with empty output (`grep` exit code `1`), showing that no added line contains an em or en dash.
  - Observed evidence:
    `git diff docs/api.md docs/functional_spec.md docs/configuration.md`:
    ```diff
    diff --git a/docs/api.md b/docs/api.md
    index 361003e..9c7a333 100644
    --- a/docs/api.md
    +++ b/docs/api.md
    @@ -111,7 +111,7 @@ Finalizes the active run: writes the manifest, closes log files, and resets inte
     The run outcome depends on how the run ends:
    -- **Explicit `pubrun.stop()`:** records `"completed"`, even when called inside an `except` block, unless the run is already `"failed"` or `"ghost"`, in which case that existing outcome is kept.
    +- **Explicit `pubrun.stop()`:** records `"completed"` only when the final outer reference closes (an inner `stop()` that completes normally does not record `"completed"` while outer references remain). Once an outcome is recorded, it is replaced only by a higher-ranked outcome (`"completed"` < `"interrupted"` < `"failed"`); `"ghost"` is never replaced. Calling the final `pubrun.stop()` inside an `except` block still records `"completed"` if no higher-ranked outcome was already recorded.
    @@ -321,7 +321,7 @@ Saves a structured custom report directly to the run directory.
    -*   **Reserved filename protection**: Blank names, path escapes, and case-insensitive collisions with reserved top-level run files (`manifest.json`, `config.resolved.json`, `.pubrun.lock`, `events.jsonl`, `stdout.log`, `stderr.log`) are rejected with a warning without raising.
    +*   **Reserved filename protection**: Blank names, path escapes, and case-insensitive collisions with reserved top-level run files (`manifest.json`, `config.resolved.json`, `.pubrun.lock`, `events.jsonl`, `stdout.log`, `stderr.log`, `reconciliation.json`) are rejected with a warning without raising.
    @@ -334,7 +334,7 @@ Writes a raw artifact file (such as CSV data, text, or binary bytes) directly to
    -*   **Reserved filename protection**: Blank names, path escapes, and case-insensitive collisions with reserved top-level run files (`manifest.json`, `config.resolved.json`, `.pubrun.lock`, `events.jsonl`, `stdout.log`, `stderr.log`) are rejected with a warning without raising.
    +*   **Reserved filename protection**: Blank names, path escapes, and case-insensitive collisions with reserved top-level run files (`manifest.json`, `config.resolved.json`, `.pubrun.lock`, `events.jsonl`, `stdout.log`, `stderr.log`, `reconciliation.json`) are rejected with a warning without raising.
    diff --git a/docs/configuration.md b/docs/configuration.md
    index a3d9548..b084226 100644
    --- a/docs/configuration.md
    +++ b/docs/configuration.md
    @@ -52,7 +52,7 @@ Core behaviors governing run initialization and storage.
    -| `output_dir` | string | `""` | Base directory for run output. Empty string defaults to `./runs/` in the current working directory. Supports `$VAR`, `${VAR}`, `${VAR:-default}` fallback, and `~` home expansion (logging a warning if an unexpanded `$VAR` remains). A relative path declared in a local project config (`.pubrun.toml` or `.config/pubrun/config.toml`) anchors to that project's root directory; relative paths from user config, `PUBRUN_OUTPUT_DIR`, or API `pubrun.start(output_dir=...)` remain CWD-relative. Overridden by `PUBRUN_OUTPUT_DIR` (above `.pubrun.toml`) or by explicit `pubrun.start(output_dir=...)` / CLI `--dir`. |
    +| `output_dir` | string | `""` | Base directory for run output. An empty or whitespace-only value defaults to `./runs/` in the current working directory. Supports `$VAR`, `${VAR}`, `${VAR:-default}` fallback, and `~` home expansion (logging a warning if an unexpanded `$VAR` remains). A relative path declared in a local project config (`.pubrun.toml` or `.config/pubrun/config.toml`) anchors to that project's root directory; relative paths from user config, `PUBRUN_OUTPUT_DIR`, or API `pubrun.start(output_dir=...)` remain CWD-relative. Overridden by `PUBRUN_OUTPUT_DIR` (above `.pubrun.toml`) or by explicit `pubrun.start(output_dir=...)` / CLI `--dir`. |
    diff --git a/docs/functional_spec.md b/docs/functional_spec.md
    index fa074de..ae0d568 100644
    --- a/docs/functional_spec.md
    +++ b/docs/functional_spec.md
    @@ -1025,7 +1025,7 @@ When `write_artifacts()` fails to write `manifest.json`, it records a bounded re
    -1. `stop()` preserves sticky `"failed"` and `"ghost"` outcomes, decrements `ref_count`, and when `ref_count` reaches zero calls `_finalize_state()` and `write_artifacts()` inside `try ... finally:`. The `finally` block always removes `.pubrun.lock` when `writer is None`, unregisters `atexit` when a writer exists, and clears `_active_run` if it still points to this run.
    +1. `stop()` updates `_outcome` by escalation only: an inner `stop()` that completes normally does not record `"completed"` while outer references remain, an existing outcome is replaced only by a higher-ranked one (`"completed"` < `"interrupted"` < `"failed"`), and `"ghost"` is never replaced (nor is `_outcome` changed once finalization has started or finished). It then decrements `ref_count`, and when `ref_count` reaches zero calls `_finalize_state()` and `write_artifacts()` inside `try ... finally:`. The `finally` block always removes `.pubrun.lock` when `writer is None`, unregisters `atexit` when a writer exists, and clears `_active_run` if it still points to this run.
    ```
    Em/en dash check:
    ```text
    $ git diff docs/api.md docs/functional_spec.md docs/configuration.md | grep -n "^+.*[–—]" ; echo "grep_exit=$?"
    grep_exit=1
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: Nine single-concern E-items (seven small runtime-lifecycle/exec-boundary fixes, one doc-sync pass, and one targeted validation pass) across twelve Scope-Paths (five of which are test and documentation files) inside child plan `8g5pa9` (Order 01 of Set `a1128-edge`); five of the seven code changes are one-to-six-line fixes, so splitting further would fragment Set `a1128-edge` without reducing execution risk.

Execution contract (applies once a human approves):

1. **Open questions gate:** all open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** the declared scope is the twelve paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization. Acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them. Report tests skipped on a platform as skipped.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit 8g5pa9 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 8g5pa9`.
