# IPD: Fix SystemExit exit-code capture and reserved methods filenames

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/signals.py, src/pubrun/tracker.py, src/pubrun/core.py, src/pubrun/__init__.py, tests/test_core_lifecycle_bugs.py, tests/test_explicit_api.py, tests/test_import_modes.py, docs/api.md, docs/manifest.md, docs/functional_spec.md
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 1
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: 92iawz

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 3 changes

## Goal

When a script that imported pubrun ends without calling `pubrun.stop()`, pubrun finalizes the run from an `atexit` handler ("implicit finalization") and records `signals.exit_code` and `status.outcome` in `manifest.json`. The only exit-code source at that point is a wrapper around `sys.exit`, because CPython calls no hook for an uncaught `SystemExit` and `sys.exc_info()` is empty in `atexit`. This plan fixes three defects, each reproduced at HEAD `2d7c8c3`:

1. `BUG-01` (High): a script ending in `raise SystemExit(3)`, the builtin `exit(4)`/`quit(4)`, or the idiom `raise SystemExit(main())` is recorded as `exit_code: 0`, `outcome: "completed"`, although the process exited non-zero. Measured: `raise SystemExit(3)` and `exit(4)` both gave `completed`/`0`; only `sys.exit(5)` gave `failed`/`5`. The 0 is fabricated by `Run._finalize_state` step 3 (`elif self._outcome == "completed": self.signal_capture.record_exit_code(0)`).
2. `BUG-02` (Medium): `pubrun.artifact("methods.md", text)` succeeds and logs an artifact event, and finalization then replaces the file with the generated methods report. The user's content is lost with no warning. `_RESERVED_RUN_FILES` in `src/pubrun/core.py` omits `methods.md` and `methods.tex`.
3. `BUG-03` (Medium): after any `importlib.util.find_spec("pubrun.<sub>")` probe (coverage.py `--source=pubrun`, pytest-cov `--cov=pubrun`, plugin discovery), a later plain `import pubrun` never auto-starts a run in auto mode. The probe executes `pubrun/__init__.py`, takes the `if _is_spec_probe(): pass` branch, and caches the module, so the later import is a cache hit and the boot sequence never runs.

The `BUG-01` fix has two parts. Part 1 wraps `builtins.exit`/`builtins.quit` like `sys.exit`. Part 2 records 0 at implicit finalization only when pubrun can prove the main module finished normally, and otherwise leaves `exit_code` null, which `docs/manifest.md` already defines as "unknown". On Python 3.12+ a `sys.monitoring` CALL event local to the main module's code object also captures the argument of `SystemExit(...)`, so `raise SystemExit(N)` in the main module records `N`.

```mermaid
flowchart TD
    A["atexit: Run._finalize_state step 3"] --> B{"Code recorded by sys.exit or exit()/quit() shim? (E-01)"}
    B -->|Yes| R1["Keep recorded code"]
    B -->|No| C{"Main module frame ended on RETURN_VALUE or RETURN_CONST? (E-02)"}
    C -->|Yes| R0["record_exit_code(0)"]
    C -->|"No: ended by an exception"| D{"Python 3.12+ and a SystemExit(N) call was seen in the main module? (E-02)"}
    D -->|Yes| RN["record_exit_code(N) and classify outcome from N"]
    D -->|No| RNULL["exit_code stays null (unknown)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test rule for every E-item: interpreter-exit behavior must be tested in a subprocess, because `tests/conftest.py` imports `pubrun.noauto` first. Use the `_run_script` and `_only_manifest` helpers of `tests/test_core_lifecycle_bugs.py` (class `TestExitOutcomeRecording`) or the `_clean_env` helper of `tests/test_import_modes.py` class `TestSpecProbeAndBackgroundImportLockSafety`. No test may read production source. Each test below states the value HEAD produces, so it must fail before the fix.

### Task group 1: Exit-code capture at implicit finalization (`BUG-01`)

- [ ] E-01 Wrap `builtins.exit` and `builtins.quit` with an owner-slot shim in `src/pubrun/capture/signals.py` (`BUG-01`, part 1), with tests in `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Change 1: add a `_build_builtin_exit_shim(prev, owner_slot, kind)` modeled on `_build_sys_exit_shim`. The shim records the code with `owner._set_exit(code, exit_exc_str, "SystemExit", from_sys_exit=True)` (main thread only, never raising) and then calls `prev(*args)`. It must forward `__repr__` and `__str__` to `prev`, so typing `exit` at an interactive prompt still prints the `site.Quitter` hint. Tag it with `_pubrun_shim_kind` set to `"builtin_exit"` or `"builtin_quit"`, `_pubrun_owner_slot`, and `_pubrun_prev`.
  - Change 2: add `_install_builtin_exits` and `_restore_builtin_exits`, following `_install_sys_exit` and `_restore_sys_exit` exactly (reuse an existing pubrun shim's owner slot on reinstall; on restore, hand the slot back to a still-active previous owner or put `prev` back only if the attribute is still our shim). Skip a name that `builtins` does not define (`python -S`). Call them from `SignalExitCapture.install`, inside the same transactional `try`, and from `uninstall` and the install rollback path.
  - Tests to add (class `TestExitOutcomeRecording`): a script ending in `exit(4)` records `exit_code == 4` and `outcome == "failed"`, and the process return code is 4; the same for `quit(6)`. HEAD records `0` and `"completed"`. A script that calls `exit()` with no argument records `0` and `"completed"`. A script that starts and stops two runs with `pubrun.noauto` and then calls `exit(3)` with no active run exits 3 and leaves `builtins.exit` with a working `repr` containing `exit`.
  - Expected outcome: the new tests pass, and `TestSysExitWrapperContract` still passes.
  - Execution state: pending

- [ ] E-02 Record 0 at implicit finalization only on a proven normal end, and capture `SystemExit(N)` in the main module on Python 3.12+, in `src/pubrun/capture/signals.py` and `src/pubrun/tracker.py` (`BUG-01`, part 2), with tests in `tests/test_core_lifecycle_bugs.py` and the docs sync.
  - Depends on: E-01
  - Change 1 (`signals.py`, at `install`): find the main module's top frame by walking `sys._getframe()` outward for the frame whose `f_globals is sys.modules["__main__"].__dict__` and whose `f_code.co_name == "<module>"`. Keep a reference to that frame, or `None` when none is on the stack (interactive use, notebooks, embedded interpreters, or pubrun imported inside a package `__init__` before `python -m` runs the module).
  - Change 2 (`signals.py`, Python 3.12+ only): claim a free `sys.monitoring` tool id (check `sys.monitoring.get_tool(i) is None`, avoiding the reserved debugger, coverage, profiler, and optimizer ids; skip silently when none is free) and enable a local `CALL` event on the main frame's code object only. The callback stores the first argument when the callable is a subclass of `SystemExit` (mapping `sys.monitoring.MISSING` to `None`) and returns `sys.monitoring.DISABLE` for every other callable, so each other call site in the main module costs one event at most. Free the tool id at `uninstall`. Measured on 3.12 and 3.14: `raise SystemExit(main())` delivers one CALL event with the argument `2`, and `exit(4)` (a call to a `site.Quitter` instance) delivers none.
  - Change 3 (`signals.py`): add a method, for example `main_frame_exit_evidence()`, returning `("returned", None)` when the saved frame's current instruction (`frame.f_lasti`, looked up with `dis.get_instructions`) is `RETURN_VALUE` or `RETURN_CONST`, `("raised", code)` when it is anything else and a `SystemExit` argument was stored (code mapped with the existing `_exit_details`), and `("unknown", None)` otherwise. Measured on 3.9, 3.11, 3.12, and 3.14 at `atexit`: a normal end and a caught `SystemExit` both end on a return opcode, and `raise SystemExit(...)` ends on `RAISE_VARARGS`.
  - Change 4 (`tracker.py`, `Run._finalize_state` pre-teardown step 3): keep the `exc_val`-is-`SystemExit` branch and the `failed` branch. Replace `elif self._outcome == "completed": self.signal_capture.record_exit_code(0)` with: on explicit finalization (`self._stop_anchor` is not `None`, set by `Run.stop`, which `tracked_run()` and `audit_run()` also reach), keep recording 0 as today; on implicit finalization, ask `main_frame_exit_evidence()`, record 0 for `"returned"`, record the code for `"raised"` (and, when that code is non-zero and the outcome is still `"completed"`, set the outcome to `"failed"` so the signal-override step and `docs/api.md` agree), and record nothing for `"unknown"`.
  - Change 5 (docs): update the `exit_code` row of `docs/manifest.md` (text "Process exit code at finalization.") and the "Interpreter-exit finalization (no explicit stop)" bullet of `docs/api.md` to say: `exit()` and `quit()` are recorded like `sys.exit()`; at interpreter-exit finalization, `0` is recorded only when the main module finished normally; a `raise SystemExit(N)` in the main module is recorded on Python 3.12 and later; otherwise `exit_code` is null. Write no em or en dashes.
  - Tests to add (class `TestExitOutcomeRecording`):
    - `raise SystemExit(3)` at module level: on 3.12+, `exit_code == 3` and `outcome == "failed"`; on 3.8 to 3.11, `exit_code is None` (HEAD on every version: `0`). Branch with `sys.version_info >= (3, 12)` in the test, not with a skip, so both lines are covered across the CI matrix.
    - `def main(): return 2` then `raise SystemExit(main())`: same two expectations with code 2.
    - `raise SystemExit(0)`: 3.12+ gives `0`/`"completed"`; 3.8 to 3.11 gives `None`/`"completed"`.
    - A module-level `try: raise SystemExit(5)` / `except SystemExit: pass` followed by a normal end: `0`/`"completed"` on every version.
    - A function `deep()` that raises `SystemExit(7)`, called from module level: `exit_code is None` (HEAD: `0`).
    - The script body run as `python -m child_mod` (write it as a module in `tmp_path` and run with `cwd=tmp_path`) ending normally: `0`/`"completed"`.
  - Expected outcome: the new tests pass, and these existing tests still pass unchanged: `TestExitOutcomeRecording::test_normal_return_records_completed`, `test_sys_exit_zero_records_completed`, `test_later_sys_exit_overwrites_caught_earlier_one`, and `tests/test_signals.py` `test_caught_sys_exit_recovers_while_uncaught_stays_failed` (all three parts).
  - Execution state: pending

### Task group 2: Reserved methods report filenames (`BUG-02`)

- [ ] E-03 Add `methods.md` and `methods.tex` to `_RESERVED_RUN_FILES` in `src/pubrun/core.py` (`BUG-02`), with a test in `tests/test_explicit_api.py` and the docs sync.
  - Depends on: none
  - Change 1: add `"methods.md"` and `"methods.tex"` to the frozenset. `_resolve_within_run_dir` already compares the lower-cased top-level name, so `METHODS.TEX` is refused too, and nested names such as `notes/methods.md` stay allowed.
  - Change 2: add both names to the two "Reserved filename protection" bullets in `docs/api.md` (each lists `manifest.json` through `reconciliation.json`). Write no em or en dashes.
  - Test to add, beside `test_report_and_artifact_reject_blank_and_reserved_names_case_insensitively`: start a run in `tmp_path` with `capture={"hardware": {"depth": "off"}}`; call `pubrun.artifact("methods.md", "USER-A")`, `pubrun.artifact("METHODS.TEX", "USER-B")`, and `pubrun.artifact("notes/methods.md", "USER-C")`; stop the run. Expect a warning naming the reserved file for each of the first two (use `caplog` or `pytest.warns`, matching how the neighboring test observes the refusal), `methods.md` in the run dir present and not containing `USER-A`, no `METHODS.TEX`/`methods.tex` containing `USER-B`, and `notes/methods.md` containing `USER-C`. HEAD writes `USER-A`, which finalization then overwrites, and logs no warning.
  - Expected outcome: the new test and the existing reserved-name test pass.
  - Execution state: pending

### Task group 3: Auto-start after a `find_spec` probe (`BUG-03`)

- [ ] E-04 Defer the boot sequence on the spec-probe branch of `src/pubrun/__init__.py` instead of skipping it (`BUG-03`), with tests in `tests/test_import_modes.py` and the docs sync.
  - Depends on: none
  - Change 1: in the `if _is_spec_probe():` branch, replace `pass` with installing a one-shot hook: set `sys.modules[__name__].__class__` to a `types.ModuleType` subclass whose `__getattribute__` intercepts `"__spec__"`. When the caller's current instruction (`sys._getframe(1)`, its `f_lasti` looked up with `dis.get_instructions`) is `IMPORT_NAME` with `argval == "pubrun"`, the hook first restores `__class__` to `types.ModuleType` (so it can never run twice or recurse), then runs `pubrun.core._execute_boot_sequence()` inside `try`/`except Exception` (a boot failure must not break the import, matching the root-import branch), and then returns the attribute. Every other access returns the attribute unchanged. A probe of 3.9, 3.11, 3.12, and 3.14 showed that a cached `import pubrun` reads `__spec__` with the caller on `IMPORT_NAME`, while `importlib.util.find_spec` and plain attribute access do not; `import pubrun.minimal` reaches `IMPORT_NAME` with `argval == "pubrun.minimal"`, which the `argval` check excludes so the mode submodule keeps choosing its own mode.
  - Change 2: when a mode submodule or `start()` selects a mode first (`pubrun._bootstrap.is_mode_selected()` is true at hook time), the hook restores `__class__` and does not boot.
  - Change 3: update `docs/functional_spec.md` item 3 ("Plain import is lightweight and safe ...") to add that the probe itself never starts a run and the first later `import pubrun` runs the normal boot sequence. Write no em or en dashes.
  - Tests to add (class `TestSpecProbeAndBackgroundImportLockSafety`, run with `_clean_env()` and `cwd=tmp_path`):
    - `find_spec("pubrun.tracker")`, then `import pubrun`, then print `pubrun.get_current_run() is not None`: expect `True`, and after the child exits `tmp_path/runs/*/manifest.json` exists with a finalized `status.outcome`. HEAD prints `False` and writes no `runs/`.
    - The same with `find_spec(".tracker", package="pubrun")`.
    - `find_spec("pubrun.tracker")`, then `import pubrun.noauto as pubrun`: no run is active and `get_import_metadata()["selected_mode"] == "noauto"` with zero conflicts.
  - Expected outcome: the new tests pass, and `test_find_spec_probe_skips_auto_start_and_atexit_growth` (all five parameters), `test_followup_mode_import_after_find_spec_has_no_conflicts`, `test_followup_root_import_and_api_after_find_spec_tracker`, and `test_followup_root_import_after_find_spec_report_output_preserves_callable_subpackage` still pass.
  - Execution state: pending

### Task group 4: Child validation

- [ ] E-05 Run the affected test files and three-platform `mypy`.
  - Depends on: E-01, E-02, E-03, E-04
  - Commands: `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_signals.py tests/test_explicit_api.py tests/test_import_modes.py -v --no-cov -p randomly`, then `python3.11 -m pytest tests/test_core_lifecycle_bugs.py -k "SystemExit or exit" --no-cov` if a 3.11 interpreter with pytest is available (otherwise record that the pre-3.12 branch is covered only by CI), then `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Expected outcome: every command exits `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems. Targeted commands here add `--no-cov -p randomly`.
- `requires-python = ">=3.8"`. `sys.monitoring` exists only on 3.12+, so E-02 must import and use it behind `sys.version_info >= (3, 12)` and keep `mypy` clean on every platform.
- `SignalExitCapture.record_exit_code` keeps the first recorded value, and `_set_exit` overwrites; E-02 uses `record_exit_code` so it never replaces a code from a `sys.exit` or `exit()` shim.
- `SignalExitCapture.clear_stale_sys_exit` resets a caught `sys.exit` code only from `Run.stop` and pubrun API calls (`core._mark_run_activity`). That gap is `BUG-34`, deferred in orchestrator `0omt72`; E-01 and E-02 must not change it.
- `AGENTS.md` forbids tests that read production source. Every test here runs code and asserts on manifests, files, return codes, or printed values.
- Cite code by SYMBOL (`module.function`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-01 | High | Medium (Functionality) | Data Integrity | `src/pubrun/tracker.py` (`Run._finalize_state`, step 3) and `src/pubrun/capture/signals.py` (`SignalExitCapture._install_sys_exit`): `exit(N)`, `quit(N)`, and a direct `raise SystemExit(N)` are invisible, and step 3 fabricates `exit_code: 0` for any `"completed"` outcome. Reproduced at HEAD. |
| BUG-02 | Medium | Low (Functionality) | QA Engineer | `src/pubrun/core.py` (`_RESERVED_RUN_FILES`): omits `methods.md`/`methods.tex`, so `pubrun.artifact("methods.md", ...)` is silently replaced by the generated report at finalization. Reproduced at HEAD. |
| BUG-03 | Medium | Medium (bootstrap ordering) | Software Engineer | `src/pubrun/__init__.py` (spec-probe branch `if _is_spec_probe(): pass`): a `find_spec("pubrun.*")` probe caches the module without booting, so a later `import pubrun` never auto-starts. Reproduced at HEAD. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/signals.py` (E-01, Remediation Risk: Low, Functionality):** wrap `builtins.exit` and `builtins.quit` with owner-slot shims installed and restored like the `sys.exit` shim.
2. **`src/pubrun/capture/signals.py` and `src/pubrun/tracker.py` (E-02, Remediation Risk: Medium, Functionality):** at implicit finalization, record 0 only when the main module frame ended on a return opcode, record the code of a `SystemExit(N)` call seen in the main module on 3.12+, and otherwise leave `exit_code` null. Update `docs/manifest.md` and `docs/api.md`.
3. **`src/pubrun/core.py` (E-03, Remediation Risk: Low, Functionality):** reserve `methods.md` and `methods.tex`; update `docs/api.md`.
4. **`src/pubrun/__init__.py` (E-04, Remediation Risk: Medium, bootstrap ordering):** on the spec-probe branch, install a one-shot `__spec__` hook that boots on the first `import pubrun`; update `docs/functional_spec.md`.

## Deferred / out of scope (with reason)

- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- `BUG-34` (a caught `sys.exit(N)` leaves the run `failed` at implicit finalization) shares the finalization step that E-02 edits but needs proof that the exception was handled.
  - Carrier-Declined: deferred by orchestrator `0omt72` with Remediation Risk Medium-High (Complexity).
- Recording the code of a `raise SystemExit(N)` on Python 3.8 to 3.11, or one raised outside the main module's own code, would need a global trace or `sys.setprofile` hook on every frame. E-02 records `null` there, which is accurate.
  - Carrier-Declined: a global hook adds per-call overhead to every workload; `null` is the documented "unknown" value.

## Scope check

- Over-scope: none. The three docs files describe behavior E-02, E-03, and E-04 change.
- Under-scope: none. `tests/test_signals.py` is run by E-05 but not edited.

## Required tests / validation

- `tests/test_core_lifecycle_bugs.py`: the E-01 and E-02 subprocess tests.
- `tests/test_explicit_api.py`: the E-03 reserved-name test.
- `tests/test_import_modes.py`: the E-04 probe-then-import tests.
- E-05: `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_signals.py tests/test_explicit_api.py tests/test_import_modes.py -v --no-cov -p randomly`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`. The 3.8 to 3.11 branch of E-02 is exercised by the CI matrix.

## Spec / documentation sync

- `docs/manifest.md` (`exit_code` row) and `docs/api.md` (interpreter-exit bullet): E-02.
- `docs/api.md` (both "Reserved filename protection" bullets): E-03.
- `docs/functional_spec.md` (item 3, "Plain import is lightweight and safe"): E-04.
- No `.spec.md`, schema, CLI option, or output format changes; `exit_code` is already `int | null` in `schemas/manifest.schema.json`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the `git diff src/pubrun/capture/signals.py` hunks adding the builtin exit shim and its install and restore calls. Paste `python -m pytest tests/test_core_lifecycle_bugs.py -v --no-cov -p randomly` output with exit code `0`, showing the `exit(4)`, `quit(6)`, bare `exit()`, and no-active-run tests passing by name.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunks for `main_frame_exit_evidence` and the `sys.monitoring` CALL setup in `src/pubrun/capture/signals.py`, for step 3 of `Run._finalize_state` in `src/pubrun/tracker.py`, and for `docs/manifest.md` and `docs/api.md`. Paste `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_signals.py -v --no-cov -p randomly` output with exit code `0`, showing by name the six new tests and the four existing tests listed in E-02.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunks for `_RESERVED_RUN_FILES` in `src/pubrun/core.py` and for `docs/api.md`. Paste `python -m pytest tests/test_explicit_api.py -v --no-cov -p randomly` output with exit code `0`, showing the new reserved methods test and `test_report_and_artifact_reject_blank_and_reserved_names_case_insensitively` passing.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the `git diff` hunks for `src/pubrun/__init__.py` and `docs/functional_spec.md`. Paste `python -m pytest tests/test_import_modes.py -k "SpecProbe" -v --no-cov -p randomly` output with exit code `0`, showing the three new tests and the four existing tests listed in E-04 passing by name.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the output and exit code of every E-05 command: the four-file `pytest` run (exit `0`), the 3.11 run or the note that no 3.11 interpreter with pytest was available, and each `mypy` run (`Success: no issues found`).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: Scope-Paths lists 10 paths against the 8-path guidance (`IPD-Z603` advisory); there are 5 E-items. Four paths are source files, three are test files, and three are docs edits of one or two lines each that describe the changed behavior. The plan has one subject: what `import pubrun` does at process start and process end in the core modules. Moving the docs edits into another plan would leave the docs wrong between the two plans.

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the ten paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit 92iawz -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 92iawz`.
