# IPD: Harden runtime lifecycle signals events and exec wrapper edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/signals.py, src/pubrun/tracker.py, src/pubrun/config.py, src/pubrun/events.py, src/pubrun/core.py, src/pubrun/exec_wrapper/runner.py, src/pubrun/exec_wrapper/signals.py, docs/api.md, docs/functional_spec.md, docs/configuration.md, tests/test_core_lifecycle_bugs.py, tests/test_exec_runner.py
- Item-Dependencies: none
- Status: to-review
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

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (OpenCode / Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010, PR-011, PR-012, PR-013, PR-014
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering runtime lifecycle, signal handling, event streaming, reserved files, and exec wrapper boundaries.

## Goal

Close seven edge cases in `pubrun`'s run lifecycle, signal finalization, event serialization, reserved run-file protection, and the `pubrun exec` wrapper. After this plan, a host script or wrapped executable must not crash, and its run must not record a false outcome. Each fix keeps the documented outcome contract: `SIGINT`, `SIGTERM`, and `SIGHUP` make a run `"interrupted"`, and `SIGPIPE` leaves it `"completed"` (shown as `broken pipe` by `pubrun status`, per `docs/manifest.md:630`).

Two related defects belong to sibling plans and are not fixed here (see `## Deferred / out of scope`): the grandchild pipe-close hang (`EC-05`, owned by `4bmoz0` E-02) and the `proc.poll()` call in the exec signal forwarder (`EC-06` first half, owned by `4bmoz0` E-01 and `561xy8` E-02).

How the capture signal handler treats a signal whose previous disposition was the default action (`SIG_DFL`) after E-01:

```mermaid
flowchart TD
    SIG[Signal arrives, previous handler is SIG_DFL] --> REC[Record signal in signals_received]
    REC --> LETHAL{Signal in _LETHAL_SIGNALS?}
    LETHAL -->|No| RAISE[Restore SIG_DFL and raise_signal]
    LETHAL -->|Yes| NESTED{in_signal_finalization?}
    NESTED -->|Yes| RET[Return; the outer handler finishes and re-delivers its own signal]
    NESTED -->|No| FIRST[Record terminating signal if none recorded yet]
    FIRST --> PIPE{Signal is SIGPIPE?}
    PIPE -->|No| FATAL[Set fatal signal so the outcome becomes interrupted]
    PIPE -->|Yes| KEEP[Leave fatal signal unset so the outcome stays completed]
    FATAL --> FIN[Run _finalize_active_run]
    KEEP --> FIN
    FIN --> RAISE
```

How `Run.stop(outcome)` records an outcome after E-02:

```mermaid
flowchart TD
    STOP["Run.stop(outcome)"] --> DONE{Run already finalized, or current outcome is ghost?}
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

- [ ] E-01 Make lethal-signal finalization complete and outcome-correct in `src/pubrun/capture/signals.py` (`SignalExitCapture._make_handler`, `_LETHAL_SIGNALS`, `SignalExitCapture.record_exit_code`), and add regression tests to `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. In the `previous_handler is signal.SIG_DFL` branch, when the signal is in `_LETHAL_SIGNALS` and `in_signal_finalization()` returns `True`, the handler returns at once. It does not reset the disposition and does not call `signal.raise_signal`. The signal is still recorded in `signals_received`. The outer handler then finishes writing `manifest.json` and re-delivers its own signal. Call the `in_signal_finalization()` function, not the module variable `_finalizing_active_run`, because sibling plan `ohej4n` E-02 replaces that variable.
    2. `_LETHAL_SIGNALS` also contains `SIGINT`, `SIGPIPE`, and `SIGBREAK` when the platform defines them (use `getattr(signal, name, None)`). These signals reach this branch only when user code set them to `SIG_DFL`, because Python installs `default_int_handler` for `SIGINT` and `SIG_IGN` for `SIGPIPE` by default.
    3. The first lethal signal is the terminating signal. A later signal does not overwrite `_fatal_signal`.
    4. `SIGPIPE` never sets `_fatal_signal`, so a run killed by a default-action `SIGPIPE` finalizes as `"completed"` with the `SIGPIPE` record in `signals_received`. `SIGINT` sets `_fatal_signal`, so that run finalizes as `"interrupted"`.
    5. While a terminating signal is recorded, `record_exit_code` records nothing, so `signals.exit_code` stays `null` (unknown) instead of `0` for a process the signal kills.
    6. Tests run a child Python process that sets the signal to `SIG_DFL`, calls `pubrun.start()`, and signals itself. They assert the exit status (`128 + signum` on POSIX), `status.outcome`, `signals.exit_code`, and `signals.signals_received` in `manifest.json`. One test sends `SIGHUP` from inside `writer.write_artifacts` during a `SIGTERM` finalization and asserts the manifest is finalized as `"interrupted"`, lists both signals, and the process exits with `143`. Skip each test on platforms that lack the signal, and report every skip.
  - Execution state: pending

- [ ] E-02 Make `Run.stop` record outcomes by escalation only in `src/pubrun/tracker.py` (`Run.stop`), and add regression tests to `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. Compute `remaining = ref_count - 1` before assigning `_outcome`.
    2. Keep the current outcome when the run is already finalized or `_outcome == "ghost"`.
    3. When `remaining > 0` and `outcome == "completed"`, keep the current outcome. An inner block that completes normally does not record `"completed"`.
    4. Otherwise record the new outcome only when `_outcome` is `"running"` or `"unknown"`, or the new outcome ranks higher (`completed` < `interrupted` < `failed`). An `"interrupted"` outcome therefore survives a later `stop(outcome="completed")`, and a later `"failed"` still replaces it.
    5. Tests assert `manifest.json` `status.outcome` for: an outer `pubrun.start()` with a completed inner `tracked_run()` followed by an outer crash (`"failed"`; today it records `"completed"`); an inner `KeyboardInterrupt` caught by user code followed by `pubrun.stop()` (`"interrupted"`); an inner `"interrupted"` followed by an outer failure (`"failed"`); and plain nested start/stop with no error (`"completed"`). The existing test `tests/test_capture_isolation.py::test_nested_runs_tracked_run_audit_run_and_multi_stop` must keep passing.
  - Execution state: pending

- [ ] E-06 Treat a whitespace-only `[core].output_dir` as unset in `src/pubrun/config.py` (`_expand_output_dir`), and add a regression test to `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. When `core.output_dir` is a string that is empty after `.strip()`, `_expand_output_dir` sets it to `""` and returns. `resolve_config` and `resolve_config_with_provenance` both call this function, so every reader gets `""` and falls back to `./runs`. The readers are `Run.__init__`, `Run._merge_and_migrate`, `run_exec`, `status.py`, `__main__.py`, and `report/checks.py`.
    2. A non-string value is left unchanged.
    3. The test asserts that `resolve_config({"core": {"output_dir": "   "}})["core"]["output_dir"] == ""`, and that `pubrun.start(output_dir="   ")` creates its run directory under `<cwd>/runs/` and creates no directory named with spaces.
  - Execution state: pending

### Task group 2: Event stream and reserved run files

- [ ] E-03 Drop an event whose payload nests too deeply in `src/pubrun/events.py` (`EventStream.emit`), and add a regression test to `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. The serialization `except` clause catches `RecursionError` with `TypeError`, `ValueError`, and `OverflowError`. The event is dropped with the existing `pubrun: event '<type>' dropped (payload not JSON-serializable): ...` warning.
    2. The test emits an annotation with a 5,000-level nested dict, then a normal annotation. It asserts that no exception reaches the caller, that the warning is logged, and that `events.jsonl` contains the second event.
  - Execution state: pending

- [ ] E-07 Reserve `reconciliation.json` in `src/pubrun/core.py` (`_RESERVED_RUN_FILES`), and add a regression test to `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. `_RESERVED_RUN_FILES` contains `"reconciliation.json"`.
    2. `pubrun.report("reconciliation", {...})` and `pubrun.artifact("reconciliation.json", ...)` do not raise. Each logs the existing `pubrun: failed to write report '<name>': ...` or `pubrun: failed to write artifact '<name>': ...` warning and writes no `reconciliation.json` file. The same check is case-insensitive (`"RECONCILIATION.json"`).
    3. The test asserts the warning text and that `reconciliation.json` is absent from the run directory.
  - Execution state: pending

### Task group 3: Exec wrapper boundaries

- [ ] E-04 Degrade to Ghost Mode on any invalid `[core].output_dir` in `src/pubrun/exec_wrapper/runner.py` (`run_exec`), and add a regression test to `tests/test_exec_runner.py`.
  - Depends on: none
  - Expected outcome:
    1. The `except` clause around run-directory creation and the writability probe catches `(OSError, TypeError, ValueError)`.
    2. A non-string `output_dir` (for example `5`) or a path that contains a NUL character (`"a\x00b"`) prints the existing `Unable to create writable run directory (...)` Ghost Mode warning and runs the child through `_passthrough_exec`. `run_exec` returns the child's exit code. Today it raises `TypeError` or `ValueError` before the child starts.
    3. The test asserts the child's exit code (for example `7`) and the Ghost Mode warning on stderr for both values.
  - Execution state: pending

- [ ] E-08 Classify `pubrun exec` interrupt exits correctly after `MAX_SIGNALS_RECORDED` signals in `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder._record_signal`, `ExecSignalForwarder._translate_status`), and add a regression test to `tests/test_exec_runner.py`.
  - Depends on: none
  - Expected outcome:
    1. `ExecSignalForwarder.__init__` creates `self._seen_signal_numbers: Set[int] = set()` (`typing.Set`, for Python 3.8). `_record_signal` adds every signal number to it before the cap check. The set holds at most one entry per signal number.
    2. `_translate_status` builds `received_sigs` from `_seen_signal_numbers`, not from the capped `_signals_received` list.
    3. The test records `MAX_SIGNALS_RECORDED + 5` `SIGUSR1` signals and then one `SIGTERM`. It asserts `_translate_status(143) == (143, "interrupted", None)` (today it returns `"failed"`) and that `signals_truncated` still counts the dropped records.
    4. Sibling plan `4bmoz0` E-01 also edits `_translate_status` (it maps `128 + signum` for `SIGHUP`). Whichever plan lands second keeps both changes.
  - Execution state: pending

### Task group 4: Documentation and validation

- [ ] E-09 Update the documented contracts in `docs/api.md`, `docs/functional_spec.md`, and `docs/configuration.md`.
  - Depends on: E-01, E-02, E-06, E-07
  - Expected outcome:
    1. `docs/api.md` "Explicit `pubrun.stop()`" bullet (near line 114) and `docs/functional_spec.md` stop step 1 (near line 1028) state the E-02 rule: an inner `stop()` that completes normally does not record `"completed"` while outer references remain, and an outcome is replaced only by a higher-ranked one (`completed` < `interrupted` < `failed`; `"ghost"` is never replaced).
    2. Both "Reserved filename protection" bullets in `docs/api.md` (near lines 324 and 337) list `reconciliation.json`.
    3. The `output_dir` row in `docs/configuration.md` (near line 55) states that an empty or whitespace-only value defaults to `./runs/`.
    4. Write no em or en dashes in these user-facing files.
  - Execution state: pending

- [ ] E-05 Run the targeted regression suites and the three static type checks.
  - Depends on: E-01, E-02, E-03, E-04, E-06, E-07, E-08, E-09
  - Expected outcome: `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_signals.py tests/test_events.py tests/test_config.py tests/test_explicit_api.py tests/test_capture_isolation.py tests/test_cli.py tests/test_exec_runner.py tests/test_exec_cli.py` exits `0`. `mypy`, `mypy --platform win32`, and `mypy --platform darwin` each exit `0` (the file list comes from `[tool.mypy] files` in `pyproject.toml`).
  - Execution state: pending

## Project conventions discovered (Step 0)

- The core library must stay Python 3.8+ standard-library-only (zero third-party runtime dependencies on Python 3.11+). `src/pubrun/exec_wrapper/` must stay CLI-only and must never load on `import pubrun`.
- Tests must validate observable behavior, outputs, exit codes, and side effects. Never write code-pinning tests that use `inspect`, `ast`, or source regexes.
- Validate with `python -m pytest` and the three `mypy` runs: `mypy`, `mypy --platform win32`, `mypy --platform darwin` (`.github/workflows/ci.yml:257-262`).
- `AGENTS.md` "Matrix-validation discipline": behavior that varies by operating system (here, which signals exist and how `SIG_DFL` delivery ends a process) must pass the full CI matrix (3 operating systems, Python 3.8 to 3.14) before the work counts as complete.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-01 | High | Low (functionality) | QA / Software Engineer | `src/pubrun/capture/signals.py` (`SignalExitCapture._make_handler`): a second lethal signal during finalization reaches `_finalize_active_run()`, which returns early on its re-entry latch, and the handler then runs `signal.signal(sig, SIG_DFL); signal.raise_signal(sig)`. The process dies before `manifest.json` is written, so the run stays `"running"` and `pubrun status` later shows it as crashed (reproduced in review). The nested signal also overwrites `_fatal_signal`. A default-action (`SIG_DFL`) `SIGINT`, `SIGPIPE`, or `SIGBREAK` kills the process with no finalization, because `_LETHAL_SIGNALS` holds only `SIGTERM`, `SIGHUP`, `SIGUSR1`, and `SIGUSR2`. |
| EC-02 | High | Low-Medium (functionality) | QA / Software Engineer | `src/pubrun/tracker.py` (`Run.stop`): an inner `stop(outcome="completed")` assigns `_outcome` before `ref_count` is decremented, so a later outer crash is recorded as `"completed"` (reproduced in review). An `"interrupted"` outcome can be overwritten by a later `"completed"`, because only `"failed"` and `"ghost"` are sticky. |
| EC-05 | High | Medium (functionality) | QA / Software Engineer | `src/pubrun/exec_wrapper/runner.py` (`run_exec` `finally` block): when a background grandchild keeps stdout or stderr open, `tee_thread.join(timeout=5.0)` returns with the tee thread still blocked in a read, and `pipe.close()` then blocks indefinitely (reproduced in review with `console_mode="basic"`). Owned by `4bmoz0` E-02; see Deferred. |
| EC-06 | Medium | Low (functionality) | Software Engineer | `src/pubrun/exec_wrapper/signals.py`: (a) `_forward_signal_to_child` calls `proc.poll()` inside the signal handler (lines 131 and 165), which can reap the child before `wait_child`'s `os.wait4` and lose its resource usage (`rusage`). It cannot deadlock, because CPython's `Popen._internal_poll` acquires `_waitpid_lock` without blocking. `Popen.send_signal` also calls `poll()` itself (bpo-38630). Owned by `4bmoz0` E-01 and `561xy8` E-02; see Deferred. (b) `_translate_status` reads the capped `_signals_received` list, so after `MAX_SIGNALS_RECORDED` signals a later `SIGTERM` exit `143` is classified `"failed"` (reproduced in review). Part (b) is fixed here (E-08). |
| EC-08 | Medium | Low (functionality) | QA Engineer | `src/pubrun/exec_wrapper/runner.py` (`run_exec`) catches only `OSError` while creating the run directory, so a non-string `output_dir` raises `TypeError` and a NUL character raises `ValueError` before the child starts. A whitespace-only `output_dir` passes the truthiness checks in `config.py`, `tracker.py`, `runner.py`, `status.py`, `__main__.py`, and `report/checks.py`, and `pubrun.start(output_dir="   ")` creates a directory literally named `"   "` (reproduced in review). |
| EC-09 | Medium | Low (functionality) | QA Engineer | `src/pubrun/events.py` (`EventStream.emit`) catches `(TypeError, ValueError, OverflowError)` but not `RecursionError`, so a deeply nested non-circular payload raises into the host script (reproduced in review). |
| EC-10 | Medium | Low (security) | Security / QA Engineer | `src/pubrun/core.py` (`_RESERVED_RUN_FILES`) omits `"reconciliation.json"`, so `pubrun.report("reconciliation", ...)` or `pubrun.artifact("reconciliation.json", ...)` can create or overwrite the reconciliation sidecar that `src/pubrun/status.py` reads as trusted metadata. |

## Proposed changes (ordered, validatable)

1. **E-01, `src/pubrun/capture/signals.py`:** return early from a nested lethal `SIG_DFL` signal; add `SIGINT`, `SIGPIPE`, and `SIGBREAK` to `_LETHAL_SIGNALS`; keep the first terminating signal; never mark `SIGPIPE` fatal; leave `exit_code` `null` while a terminating signal is recorded.
2. **E-02, `src/pubrun/tracker.py`:** record a `stop()` outcome by escalation only, and ignore an inner `"completed"` while outer references remain.
3. **E-06, `src/pubrun/config.py`:** normalize a whitespace-only `core.output_dir` to `""` in `_expand_output_dir`, the single function both config resolvers call.
4. **E-03, `src/pubrun/events.py`:** catch `RecursionError` in `EventStream.emit` and drop the event with the existing warning.
5. **E-07, `src/pubrun/core.py`:** add `"reconciliation.json"` to `_RESERVED_RUN_FILES`.
6. **E-04, `src/pubrun/exec_wrapper/runner.py`:** catch `(OSError, TypeError, ValueError)` around run-directory creation and fall back to `_passthrough_exec`.
7. **E-08, `src/pubrun/exec_wrapper/signals.py`:** track every seen signal number in `_seen_signal_numbers` and use it in `_translate_status`.
8. **E-09, documentation:** update `docs/api.md`, `docs/functional_spec.md`, and `docs/configuration.md`.
9. **E-05:** run the targeted suites and the three `mypy` checks.

## Deferred / out of scope (with reason)

- **Ghost Mode singleton replacement on a later `pubrun.start(output_dir=writable)` (`EC-49`):** deferred because its Remediation Risk is `Medium-High` on functionality. Orchestrator `q0ncqb` records the reason under its Deferred section.
  - Carrier: q0ncqb
- **Grandchild pipe-close hang in `run_exec` (`EC-05`):** not fixed here, so two plans do not rewrite the same `finally` block in different ways. Sibling plan `4bmoz0` E-02 skips `pipe.close()` while the tee thread is alive and marks console capture `"partial"`. A review probe confirmed that approach returns in about 10 seconds where the current code blocks indefinitely.
  - Carrier: 4bmoz0
- **`proc.poll()` inside `ExecSignalForwarder._forward_signal_to_child` (`EC-06` part a):** not fixed here. `4bmoz0` E-01 and `561xy8` E-02 both replace it with a `proc.returncode` check. Note for those plans: `Popen.send_signal` calls `poll()` internally, so replacing the explicit call alone does not stop the handler from reaping the child.
  - Carrier: 4bmoz0
- **`CHANGELOG.md` is not edited here.**
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time, as sibling plan `hs7ist` also records.

## Scope check

- Over-scope: none. Each E-item traces to one finding row (EC-01 to E-01, EC-02 to E-02, EC-08 to E-04 and E-06, EC-09 to E-03, EC-10 to E-07, EC-06 part b to E-08) or to the documentation they change (E-09).
- Under-scope: none after review. Review added `src/pubrun/config.py` (E-06), the documentation updates (E-09), and the existing regression suites in E-05.

## Required tests / validation

1. Add the regression tests named in E-01, E-02, E-03, E-06, and E-07 to `tests/test_core_lifecycle_bugs.py`, and those named in E-04 and E-08 to `tests/test_exec_runner.py`. Every test calls the code and asserts outputs, exit codes, log text, or files on disk.
2. Run `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_signals.py tests/test_events.py tests/test_config.py tests/test_explicit_api.py tests/test_capture_isolation.py tests/test_cli.py tests/test_exec_runner.py tests/test_exec_cli.py`.
3. Run `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
4. Report every skipped test, for example a signal test skipped on a platform without that signal, as skipped, not as passed.
5. Matrix validation: the signal tests behave differently by operating system. The executor does not push. After a human pushes the Set, the CI matrix must pass before the Set is complete. Child `386ej4` owns whole-Set verification.

## Spec / documentation sync

E-09 changes three user-facing documents:

- `docs/api.md`: the `pubrun.stop()` outcome rule and the two reserved-filename lists.
- `docs/functional_spec.md`: stop step 1, the same outcome rule.
- `docs/configuration.md`: the `output_dir` default for whitespace-only values.

`docs/manifest.md:630` already states that a `SIGPIPE` run stays `"completed"` and is shown as `broken pipe`. E-01 keeps that contract, so that file does not change. No `.spec.md` file is amended.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: pasted `git diff src/pubrun/capture/signals.py`, and pasted `pytest` output for the new E-01 tests, with test names that show each case: (1) `SIG_DFL` `SIGINT` exits `130` with `status.outcome == "interrupted"`; (2) `SIG_DFL` `SIGPIPE` exits `141` with `status.outcome == "completed"`, `signals.exit_code` `null`, and a `SIGPIPE` entry in `signals_received`; (3) a `SIGHUP` sent during `SIGTERM` finalization still produces a finalized `"interrupted"` manifest that lists both signals, and the process exits `143`. Paste the skip list if any case was skipped.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: pasted `git diff src/pubrun/tracker.py`, and pasted `pytest` output for the four E-02 cases: completed inner block then outer crash gives `"failed"`; caught inner `KeyboardInterrupt` then `pubrun.stop()` gives `"interrupted"`; inner `"interrupted"` then outer failure gives `"failed"`; plain nested start/stop gives `"completed"`. Also paste the passing result line for `tests/test_capture_isolation.py::test_nested_runs_tracked_run_audit_run_and_multi_stop`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: pasted `git diff src/pubrun/events.py`, and pasted `pytest` output for the E-03 test showing that the 5,000-level payload raised nothing, the `dropped (payload not JSON-serializable)` warning was logged, and the following annotation is present in `events.jsonl`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: pasted `git diff src/pubrun/exec_wrapper/runner.py`, and pasted `pytest` output for the E-04 test showing that `output_dir=5` and `output_dir="a\x00b"` each return the child's exit code and print the Ghost Mode warning.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: pasted final summary lines of the `python -m pytest` command in E-05 with exit code `0` and the count of passed and skipped tests, and the pasted final line of each of `mypy`, `mypy --platform win32`, and `mypy --platform darwin` with exit code `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: pasted `git diff src/pubrun/config.py`, and pasted `pytest` output for the E-06 test showing `resolve_config` returns `""` for `"   "` and that `pubrun.start(output_dir="   ")` created its run directory under `<cwd>/runs/`. Also paste the passing result for the existing whitespace `PUBRUN_OUTPUT_DIR` assertions in `tests/test_cli.py`.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: pasted `git diff src/pubrun/core.py`, and pasted `pytest` output for the E-07 test showing the `failed to write report` and `failed to write artifact` warnings, the case-insensitive check, and that no `reconciliation.json` exists in the run directory. Also paste the passing result for `tests/test_explicit_api.py::test_report_and_artifact_reject_blank_and_reserved_names_case_insensitively`.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: pasted `git diff src/pubrun/exec_wrapper/signals.py`, and pasted `pytest` output for the E-08 test showing `_translate_status(143)` returns `(143, "interrupted", None)` after `MAX_SIGNALS_RECORDED + 5` `SIGUSR1` records and one `SIGTERM`, with `signals_truncated` counting the dropped records. Also paste the passing result for the existing `test_signals_truncation_respects_cap`.
  - Observed evidence:
  - Result: pending

- [ ] V-09 validates E-09
  - Required evidence: pasted `git diff docs/api.md docs/functional_spec.md docs/configuration.md` showing the stop outcome rule in both stop sections, `reconciliation.json` in both reserved-filename lists, and the whitespace-only `output_dir` default. Also paste the command `git diff docs/api.md docs/functional_spec.md docs/configuration.md | grep -n "^+.*[–—]"` with its empty output, showing that no added line contains an em or en dash.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):

1. **Open questions gate:** all open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** the declared scope is the twelve paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization. Acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them. Report tests skipped on a platform as skipped.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit 8g5pa9 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 8g5pa9`.
