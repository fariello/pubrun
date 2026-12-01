# IPD: Fix SystemExit exit-code capture and reserved methods filenames

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/signals.py, src/pubrun/tracker.py, src/pubrun/core.py, src/pubrun/__init__.py, tests/test_core_lifecycle_bugs.py, tests/test_explicit_api.py, tests/test_import_modes.py, docs/api.md, docs/manifest.md, docs/functional_spec.md
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 1
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: 92iawz

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 92iawz verified (set a1130-bugs, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-005
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 3 changes

## Goal

When a script that imported pubrun ends without calling `pubrun.stop()`, pubrun finalizes the run from an `atexit` handler ("implicit finalization") and records `signals.exit_code` and `status.outcome` in `manifest.json`. The only exit-code source at that point is a wrapper around `sys.exit`, because CPython calls no hook for an uncaught `SystemExit` and `sys.exc_info()` is empty in `atexit`. This plan fixes three defects, each reproduced at HEAD `2d7c8c3`:

1. `BUG-01` (High): a script ending in `raise SystemExit(3)`, the builtin `exit(4)`/`quit(4)`, or the idiom `raise SystemExit(main())` is recorded as `exit_code: 0`, `outcome: "completed"`, although the process exited non-zero. Measured: `raise SystemExit(3)` and `exit(4)` both gave `completed`/`0`; only `sys.exit(5)` gave `failed`/`5`. The 0 is fabricated by `src/pubrun/tracker.py::Run._finalize_state` step 3 (`elif self._outcome == "completed": self.signal_capture.record_exit_code(0)`).
2. `BUG-02` (Medium): `pubrun.artifact("methods.md", text)` succeeds and logs an artifact event, and finalization then replaces the file with the generated methods report. The user's content is lost with no warning. `src/pubrun/core.py::_RESERVED_RUN_FILES` omits `methods.md` and `methods.tex`.
3. `BUG-03` (Medium): after any `importlib.util.find_spec("pubrun.<sub>")` probe (coverage.py `--source=pubrun`, pytest-cov `--cov=pubrun`, plugin discovery), a later plain `import pubrun` never auto-starts a run in auto mode. The probe executes `src/pubrun/__init__.py`, takes the `if _is_spec_probe(): pass` branch, and caches the module, so the later import is a cache hit and the boot sequence never runs.

The `BUG-01` fix has two parts. Part 1 wraps `builtins.exit`/`builtins.quit` like `sys.exit`. Part 2 records 0 at implicit finalization only when pubrun can prove the main module finished normally, and otherwise leaves `exit_code` null, which `docs/manifest.md` already defines as "unknown". On Python 3.12+ a `sys.monitoring` `CALL` event local to the main module's code object also captures the argument of `SystemExit(...)`, so `raise SystemExit(N)` in the main module (confirmed by a `RAISE_VARARGS` stop instruction) records `N`.

```mermaid
flowchart TD
    A["atexit: Run._finalize_state step 3"] --> B{"Code already recorded by sys.exit, exit()/quit(), or excepthook? (E-01)"}
    B -->|Yes| R1["Keep recorded code and outcome"]
    B -->|No| C{"Main module frame ended on RETURN_VALUE or RETURN_CONST? (E-02)"}
    C -->|Yes| R0["record_exit_code(0)"]
    C -->|"No: no saved frame or non-return opcode"| D{"Python 3.12+, frame ended on RAISE_VARARGS, and a SystemExit(N) call was seen in the main module? (E-02)"}
    D -->|Yes| RN["record_exit_code(N) and classify outcome from N"]
    D -->|No| RNULL["exit_code stays null (unknown)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test rule for every E-item: interpreter-exit behavior must be tested in a subprocess, because `tests/conftest.py` imports `pubrun.noauto` first. Use the `_run_script` and `_only_manifest` helpers of `tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording` or the `_clean_env` helper of `tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety`. No test may read production source. Each test below states the value HEAD produces, so it must fail before the fix.

### Task group 1: Exit-code capture at implicit finalization (`BUG-01`)

- [x] E-01 Wrap `builtins.exit` and `builtins.quit` with an owner-slot shim in `src/pubrun/capture/signals.py` (`BUG-01`, part 1), with tests in `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Change 1: add `_build_builtin_exit_shim(prev, owner_slot, kind)` modeled on `src/pubrun/capture/signals.py::_build_sys_exit_shim`, returning an instance of a small callable class (not a plain function, because Python looks up `__repr__` and `__str__` on the type, not an instance dictionary). Implement `__call__(self, *args, **kwargs)` to record the code with `owner._set_exit(code, exit_exc_str, "SystemExit", from_sys_exit=True)` (main thread only, never raising, accepting 0 or 1 positional argument or a single `code=` keyword argument to match `site.Quitter.__call__(self, code=None)`) and then delegate `return prev(*args, **kwargs)`. Implement `__repr__` and `__str__` forwarding to `prev`, so typing `exit` at an interactive prompt still prints the `site.Quitter` hint. Set `_pubrun_shim_kind` to `"builtin_exit"` or `"builtin_quit"`, `_pubrun_owner_slot`, and `_pubrun_prev` on the shim instance.
  - Change 2: add `_install_builtin_exits` and `_restore_builtin_exits`, following `_install_sys_exit` and `_restore_sys_exit` exactly (reuse an existing pubrun shim's owner slot on reinstall; on restore, hand the slot back to a still-active previous owner or put `prev` back only if the attribute is still our shim). Skip a name that `builtins` does not define (`python -S`). Call them from `SignalExitCapture.install`, inside the same transactional `try`, and from `uninstall` and the `install` rollback path.
  - Tests to add (`tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording`): a script ending in `exit(4)` records `exit_code == 4` and `outcome == "failed"`, and the process return code is 4; the same for `exit(code=4)` and `quit(6)`. HEAD records `0` and `"completed"`. A script that calls `exit()` with no argument records `0` and `"completed"`. A script that starts and stops two runs with `pubrun.noauto` and then calls `exit(3)` with no active run exits 3 and leaves `builtins.exit` with a working `repr` containing `exit`.
  - Expected outcome: the new tests pass, and `tests/test_core_lifecycle_bugs.py::TestSysExitWrapperContract` still passes.
  - Execution state: performed

- [x] E-02 Record 0 at implicit finalization only on a proven normal end, and capture `SystemExit(N)` in the main module on Python 3.12+, in `src/pubrun/capture/signals.py` and `src/pubrun/tracker.py` (`BUG-01`, part 2), with tests in `tests/test_core_lifecycle_bugs.py` and the docs sync.
  - Depends on: E-01
  - Change 1 (`src/pubrun/capture/signals.py`, at `install`): find the main module's top frame by walking `sys._getframe()` outward for the frame whose `f_globals is sys.modules["__main__"].__dict__` and whose `f_code.co_name == "<module>"`. Keep a reference to that frame (for example `self._main_frame`), or `None` when none is on the stack (interactive use, notebooks, embedded interpreters, or pubrun imported inside a package `__init__` before `python -m` runs the module). Clear `self._main_frame = None` and any stored `SystemExit` argument in both `uninstall()` and the `install()` rollback path so finished runs never retain the main frame or arbitrary exit arguments.
  - Change 2 (`src/pubrun/capture/signals.py`, Python 3.12+ only, guarded behind `sys.version_info >= (3, 12)`): claim a free `sys.monitoring` tool id from non-reserved ids (`i in range(6)` excluding `DEBUGGER_ID`, `COVERAGE_ID`, `PROFILER_ID`, and `OPTIMIZER_ID`, checking `sys.monitoring.get_tool(i) is None` and catching `ValueError` on `use_tool_id`; skip silently when none is free) and enable a local `CALL` event on the main frame's code object only. The callback must hold only a `weakref.ref(self)` (never a strong reference to `SignalExitCapture`), guard everything inside `try`/`except Exception`, and record only when `owner is not None and owner._active and threading.current_thread() is threading.main_thread()`. When `isinstance(callable_obj, type) and issubclass(callable_obj, SystemExit)`, store the first argument (mapping `sys.monitoring.MISSING` to `None`) and return `None` so subsequent `SystemExit(...)` calls still update it; for every other callable, return `sys.monitoring.DISABLE`, so each other call site in the main module costs one event at most. In both `uninstall()` and the `install()` rollback path, clear local events on the code object (`set_local_events(tid, code_obj, 0)`), unregister the callback (`register_callback(tid, events.CALL, None)`), and free the claimed tool id (`free_tool_id(tid)`), all best-effort inside `try`/`except Exception`. Measured on 3.12 and 3.14: `raise SystemExit(main())` delivers one `CALL` event with the argument `2`, and `exit(4)` (a call to a `site.Quitter` instance) delivers none.
  - Change 3 (`src/pubrun/capture/signals.py`): add `main_frame_exit_evidence()` (importing `dis` lazily inside the method). Look up the saved frame's current instruction (`frame.f_lasti` via `dis.get_instructions(frame.f_code)`): return `("returned", None)` when the opcode is `RETURN_VALUE` or `RETURN_CONST`; return `("raised", code)` only when the opcode is `RAISE_VARARGS` and a `SystemExit` argument was stored (mapped with `_exit_details(SystemExit(arg), self._config)`); and return `("unknown", None)` otherwise (including when `self._main_frame is None` or when the main frame unwound out of a `CALL` to a helper function after an earlier caught `SystemExit`). Measured on 3.9, 3.11, 3.12, and 3.14 at `atexit`: a normal end and a caught `SystemExit` both end on a return opcode, a module-level `raise SystemExit(...)` ends on `RAISE_VARARGS`, and a helper raising `SystemExit` ends on `CALL`.
  - Change 4 (`src/pubrun/tracker.py::Run._finalize_state` pre-teardown step 3): keep the `exc_val`-is-`SystemExit` branch and the `failed` branch. Replace `elif self._outcome == "completed": self.signal_capture.record_exit_code(0)` with: on explicit finalization (`self._stop_anchor` is not `None`, set by `Run.stop`, which `tracked_run()` and `audit_run()` also reach), keep recording `0` as today; on implicit finalization, first check whether `self.signal_capture` already has a recorded `exit_code` (not `None`, for example from `sys.exit()`, `exit()`, `quit()`, or `sys.excepthook`) and if so keep it without altering `self._outcome`; otherwise ask `main_frame_exit_evidence()`, record `0` for `"returned"`, record `code` for `"raised"` (and, when `code != 0` and `self._outcome == "completed"`, set `self._outcome = "failed"` so the signal-override step and `docs/api.md` agree), and record nothing for `"unknown"`.
  - Change 5 (docs): update the `exit_code` row of `docs/manifest.md` (text `"Process exit code at finalization."`) and the `"Interpreter-exit finalization (no explicit stop)"` bullet of `docs/api.md` to say: `exit()` and `quit()` are recorded like `sys.exit()`; at interpreter-exit finalization, `0` is recorded only when the main module finished normally; a `raise SystemExit(N)` in the main module is recorded on Python 3.12 and later; otherwise `exit_code` is null. Write no em or en dashes.
  - Tests to add (`tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording`):
    - `raise SystemExit(3)` at module level: on 3.12+, `exit_code == 3` and `outcome == "failed"`; on 3.8 to 3.11, `exit_code is None` (HEAD on every version: `0`). Branch with `sys.version_info >= (3, 12)` in the test, not with a skip, so both lines are covered across the Continuous Integration (CI) matrix.
    - `def main(): return 2` then `raise SystemExit(main())`: same two expectations with code 2.
    - `raise SystemExit(0)`: 3.12+ gives `0`/`"completed"`; 3.8 to 3.11 gives `None`/`"completed"`.
    - A module-level `try: raise SystemExit(5)` / `except SystemExit: pass` followed by a normal end: `0`/`"completed"` on every version.
    - A module-level `try: raise SystemExit(5)` / `except SystemExit: pass` followed by `sys.exit(0)`: `0`/`"completed"` on every version (verifies already-recorded `exit_code` takes precedence over `main_frame_exit_evidence()`).
    - A module-level `try: raise SystemExit(5)` / `except SystemExit: pass` followed by a helper `deep()` that raises `SystemExit(7)`: `exit_code is None` on every version (verifies `RAISE_VARARGS` prevents misattributing the earlier caught `5`).
    - A function `deep()` that raises `SystemExit(7)`, called from module level: `exit_code is None` (HEAD: `0`).
    - The script body run as `python -m child_mod` (write it as a module in `tmp_path` and run with `cwd=tmp_path`) ending normally: `0`/`"completed"`.
  - Expected outcome: the eight new tests pass, and existing exit-outcome tests in `tests/test_core_lifecycle_bugs.py` and `tests/test_signals.py` (covering normal return, `sys.exit(0)`, later `sys.exit` overwriting an earlier caught one, and caught-vs-uncaught `sys.exit` recovery) still pass unchanged.
  - Execution state: performed

### Task group 2: Reserved methods report filenames (`BUG-02`)

- [x] E-03 Add `methods.md` and `methods.tex` to `src/pubrun/core.py::_RESERVED_RUN_FILES` (`BUG-02`), with a test in `tests/test_explicit_api.py` and the docs sync.
  - Depends on: none
  - Change 1: add `"methods.md"` and `"methods.tex"` to the frozenset. `src/pubrun/core.py::_resolve_within_run_dir` already compares the lower-cased top-level name, so `METHODS.TEX` is refused too, and nested names such as `notes/methods.md` stay allowed.
  - Change 2: add both names to the two `"Reserved filename protection"` bullets in `docs/api.md` (each lists `manifest.json` through `reconciliation.json`). Write no em or en dashes.
  - Test to add, beside `tests/test_explicit_api.py::test_report_and_artifact_reject_blank_and_reserved_names_case_insensitively`: start a run in `tmp_path` with `capture={"hardware": {"depth": "off"}}`; capture warnings with `caplog.at_level(logging.WARNING, logger="pubrun")` (matching how `pubrun.artifact()` logs refusals); call `pubrun.artifact("methods.md", "USER-A")`, `pubrun.artifact("METHODS.TEX", "USER-B")`, and `pubrun.artifact("notes/methods.md", "USER-C")`; stop the run. Expect warning log records naming `methods.md` and `METHODS.TEX`, `methods.md` in the run dir present and not containing `USER-A`, no `METHODS.TEX`/`methods.tex` containing `USER-B`, and `notes/methods.md` containing `USER-C`. HEAD writes `USER-A`, which finalization then overwrites, and logs no warning.
  - Expected outcome: the new test and the existing reserved-name test in `tests/test_explicit_api.py` pass.
  - Execution state: performed

### Task group 3: Auto-start after a `find_spec` probe (`BUG-03`)

- [x] E-04 Defer the boot sequence on the spec-probe branch of `src/pubrun/__init__.py` instead of skipping it (`BUG-03`), with tests in `tests/test_import_modes.py` and the docs sync.
  - Depends on: none
  - Change 1: in the `if _is_spec_probe():` branch, import `types` locally and replace `pass` with installing a one-shot hook: set `sys.modules[__name__].__class__` to a `types.ModuleType` subclass whose `__getattribute__` intercepts `"__spec__"`. Inside the `"__spec__"` branch, import `dis` lazily and wrap frame/bytecode inspection (`sys._getframe(1)`, looking up `f_lasti` with `dis.get_instructions`) in `try`/`except Exception` so shallow frames or non-CPython runtimes can never break attribute access. When the caller's current instruction is `IMPORT_NAME` with `argval == "pubrun"`, serialize the one-shot transition under `_core_export_lock`: re-check that `object.__getattribute__(self, "__class__")` is still the hook class, restore it via `object.__setattr__(self, "__class__", types.ModuleType)` before booting (so concurrent threads or re-entry can never boot twice or recurse), then check `pubrun._bootstrap.is_mode_selected()` and, if still unselected, run `pubrun.core._execute_boot_sequence()` inside `try`/`except Exception` (a boot failure must not break the import, matching the root-import branch), and then return `super().__getattribute__(name)`. Every other access returns `super().__getattribute__(name)` unchanged. A probe of 3.9, 3.11, 3.12, and 3.14 showed that a cached `import pubrun` reads `__spec__` with the caller on `IMPORT_NAME`, while `importlib.util.find_spec` and plain attribute access do not; `import pubrun.minimal` reaches `IMPORT_NAME` with `argval == "pubrun.minimal"`, which the `argval` check excludes so the mode submodule keeps choosing its own mode.
  - Change 2: whenever `pubrun._bootstrap.is_mode_selected()` is already true at `"__spec__"` hook time (for example because a mode submodule or `start()` ran first), restore `__class__` to `types.ModuleType` under `_core_export_lock` and do not boot.
  - Change 3: update `docs/functional_spec.md` item 3 (`"Plain import is lightweight and safe ..."`) to add that the probe itself never starts a run and the first later `import pubrun` runs the normal boot sequence. Write no em or en dashes.
  - Tests to add (`tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety`, run with `_clean_env()` and `cwd=tmp_path`):
    - `find_spec("pubrun.tracker")`, then `import pubrun`, then print `pubrun.get_current_run() is not None`: expect `True`, and after the child exits `tmp_path/runs/*/manifest.json` exists with a finalized `status.outcome`. HEAD prints `False` and writes no `runs/`.
    - The same with `find_spec(".tracker", package="pubrun")`.
    - `find_spec("pubrun.tracker")`, then `import pubrun.noauto as pubrun`: no run is active and `get_import_metadata()["selected_mode"] == "noauto"` with zero conflicts.
  - Expected outcome: the three new tests pass, and the existing spec-probe regression tests in `tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety` (skipping auto-start and `atexit` growth across all five probe targets, conflict-free follow-up mode import, follow-up root import and Application Programming Interface (API) access, and preserving callable `pubrun.report` subpackage) still pass.
  - Execution state: performed

### Task group 4: Child validation

- [x] E-05 Run the affected test files, four-way `mypy`, and a user-facing docs dash check.
  - Depends on: E-01, E-02, E-03, E-04
  - Commands: `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_signals.py tests/test_explicit_api.py tests/test_import_modes.py -v --no-cov -p randomly`, then `python3.11 -m pytest tests/test_core_lifecycle_bugs.py -k "SystemExit or exit" --no-cov` if a 3.11 interpreter with pytest is available (otherwise record that the pre-3.12 branch is covered only by CI), then `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`, then a portable Python check confirming zero em/en dashes (`U+2013`/`U+2014`) in added lines of `docs/manifest.md`, `docs/api.md`, and `docs/functional_spec.md`. Record that full CI matrix confirmation across three Operating Systems (OS) and Python 3.8 to 3.14 remains outstanding until a maintainer pushes.
  - Expected outcome: every command exits `0`, zero em/en dashes appear in added doc lines, and the CI-matrix follow-up note is recorded.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems. Targeted commands here add `--no-cov -p randomly`.
- `.github/workflows/ci.yml` (`typecheck` job) runs `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`.
- `requires-python = ">=3.8"`. `sys.monitoring` exists only on 3.12+, so E-02 must import and use it behind `sys.version_info >= (3, 12)` and keep `mypy` clean on Python 3.10 and every platform.
- `src/pubrun/capture/signals.py::SignalExitCapture.record_exit_code` keeps the first recorded value, and `_set_exit` overwrites; E-02 checks existing `exit_code` first and uses `record_exit_code` so it never replaces a code or outcome from a `sys.exit`, `exit()`/`quit()`, or `excepthook` capture.
- `src/pubrun/capture/signals.py::SignalExitCapture.clear_stale_sys_exit` resets a caught `sys.exit` code only from `Run.stop` and pubrun API calls (`src/pubrun/core.py::_mark_run_activity`). That gap is `BUG-34`, deferred in orchestrator `0omt72`; E-01 and E-02 must not change it.
- `AGENTS.md` forbids tests that read production source. Every test here runs code and asserts on manifests, files, return codes, or printed values.
- Cite code by `path::Symbol` (for example `src/pubrun/core.py::_RESERVED_RUN_FILES`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-01 | High | Medium (Functionality) | Data Integrity | `src/pubrun/tracker.py::Run._finalize_state` (step 3) and `src/pubrun/capture/signals.py::SignalExitCapture._install_sys_exit`: `exit(N)`, `quit(N)`, and a direct `raise SystemExit(N)` are invisible, and step 3 fabricates `exit_code: 0` for any `"completed"` outcome. Reproduced at HEAD. |
| BUG-02 | Medium | Low (Functionality) | QA Engineer | `src/pubrun/core.py::_RESERVED_RUN_FILES`: omits `methods.md`/`methods.tex`, so `pubrun.artifact("methods.md", ...)` is silently replaced by the generated report at finalization. Reproduced at HEAD. |
| BUG-03 | Medium | Medium (bootstrap ordering) | Software Engineer | `src/pubrun/__init__.py` (spec-probe branch `if _is_spec_probe(): pass`): a `find_spec("pubrun.*")` probe caches the module without booting, so a later `import pubrun` never auto-starts. Reproduced at HEAD. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/signals.py` (E-01, Remediation Risk: Low, Functionality):** wrap `builtins.exit` and `builtins.quit` with callable-class owner-slot shims (`*args, **kwargs`, forwarding `__repr__`/`__str__`) installed and restored like the `sys.exit` shim.
2. **`src/pubrun/capture/signals.py` and `src/pubrun/tracker.py` (E-02, Remediation Risk: Medium, Functionality):** at implicit finalization, keep any already-recorded `exit_code`, otherwise record 0 only when the main module frame ended on a return opcode, record the code of a `SystemExit(N)` call seen in the main module on 3.12+ when the main frame ended on `RAISE_VARARGS`, and otherwise leave `exit_code` null; clean up frame and `sys.monitoring` resources in `uninstall()` and rollback. Update `docs/manifest.md` and `docs/api.md`.
3. **`src/pubrun/core.py` (E-03, Remediation Risk: Low, Functionality):** reserve `methods.md` and `methods.tex`; update `docs/api.md`.
4. **`src/pubrun/__init__.py` (E-04, Remediation Risk: Medium, bootstrap ordering):** on the spec-probe branch, install a thread-safe, lazily imported one-shot `__spec__` hook that boots on the first `import pubrun`; update `docs/functional_spec.md`.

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
- E-05: `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_signals.py tests/test_explicit_api.py tests/test_import_modes.py -v --no-cov -p randomly`, `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`, and a zero-em/en-dash check on added lines of `docs/manifest.md`, `docs/api.md`, and `docs/functional_spec.md`. Full 3-OS by Python 3.8 to 3.14 CI matrix confirmation (including the 3.8 to 3.11 branch of E-02) remains outstanding until a maintainer pushes.

## Spec / documentation sync

- `docs/manifest.md` (`exit_code` row) and `docs/api.md` (interpreter-exit bullet): E-02.
- `docs/api.md` (both `"Reserved filename protection"` bullets): E-03.
- `docs/functional_spec.md` (item 3, `"Plain import is lightweight and safe"`): E-04.
- No `.spec.md`, schema, CLI option, or output format changes; `exit_code` is already `int | null` in `schemas/manifest.schema.json`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `git diff src/pubrun/capture/signals.py` hunks adding the callable-class builtin exit shim (`*args, **kwargs`, `__repr__`/`__str__`) and its install and restore calls. Paste `python -m pytest tests/test_core_lifecycle_bugs.py -v --no-cov -p randomly` output with exit code `0`, showing the `exit(4)`, `exit(code=4)`, `quit(6)`, bare `exit()`, and no-active-run tests passing, plus existing `TestSysExitWrapperContract` tests passing.
  - Observed evidence:
    Diff hunks from `git diff src/pubrun/capture/signals.py`:
    ```diff
    @@ -242,6 +242,14 @@ class SignalExitCapture:
             self._previous_sys_exit: Optional[Callable] = None
             self._installed_sys_exit: Optional[Callable] = None
             self._prev_sys_exit_owner_ref: Optional[Any] = None
    +        self._previous_builtin_exits: Dict[str, Any] = {}
    +        self._installed_builtin_exits: Dict[str, Callable] = {}
    +        self._prev_builtin_exit_owner_refs: Dict[str, Any] = {}
    @@ -262,6 +270,8 @@ class SignalExitCapture:
                 self._install_signal_handlers()
                 self._install_excepthook()
                 self._install_sys_exit()
    +            self._install_builtin_exits()
    +            self._install_main_frame_monitoring()
    @@ -279,6 +289,14 @@ class SignalExitCapture:
                     self._restore_sys_exit()
                 except Exception:
                     pass
    +            try:
    +                self._restore_builtin_exits()
    +            except Exception:
    +                pass
    @@ -307,6 +325,14 @@ class SignalExitCapture:
                 self._restore_sys_exit()
             except Exception:
                 pass
    +        try:
    +            self._restore_builtin_exits()
    +        except Exception:
    +            pass
    @@ -648,6 +674,196 @@ class SignalExitCapture:
    +    def _install_builtin_exits(self) -> None:
    +        ...
    +        for attr_name, kind in (("exit", "builtin_exit"), ("quit", "builtin_quit")):
    +            if not hasattr(builtins, attr_name):
    +                continue
    +            ...
    +            shim = _build_builtin_exit_shim(prev, owner_slot, kind)
    +            setattr(builtins, attr_name, shim)
    +            self._installed_builtin_exits[attr_name] = shim
    +
    +    def _restore_builtin_exits(self) -> None:
    +        ...
    @@ -817,6 +1033,123 @@ def _build_sys_exit_shim(
    +class _BuiltinExitShim:
    +    def __init__(self, prev: Callable, owner_slot: List[Optional[Any]], kind: str) -> None:
    +        self._pubrun_shim_kind = kind
    +        self._pubrun_owner_slot = owner_slot
    +        self._pubrun_prev = prev
    +
    +    def __call__(self, *args: Any, **kwargs: Any) -> Any:
    +        ...
    +        return self._pubrun_prev(*args, **kwargs)
    +
    +    def __repr__(self) -> str:
    +        return repr(self._pubrun_prev)
    +
    +    def __str__(self) -> str:
    +        return str(self._pubrun_prev)
    +
    +def _build_builtin_exit_shim(prev: Callable, owner_slot: List[Optional[Any]], kind: str) -> Callable:
    +    return _BuiltinExitShim(prev, owner_slot, kind)
    ```
    Output of `python -m pytest tests/test_core_lifecycle_bugs.py -v --no-cov -p randomly` (exit code `0`, Python 3.14.6, `--randomly-seed=3357777101`):
    ```text
    tests/test_core_lifecycle_bugs.py::TestSysExitWrapperContract::test_sys_exit_on_worker_thread_is_not_recorded PASSED [ 52%]
    tests/test_core_lifecycle_bugs.py::TestSysExitWrapperContract::test_install_failure_rolls_back_sys_exit_and_excepthook PASSED [ 53%]
    tests/test_core_lifecycle_bugs.py::TestSysExitWrapperContract::test_install_wraps_and_uninstall_restores_sys_exit PASSED [ 54%]
    tests/test_core_lifecycle_bugs.py::TestSysExitWrapperContract::test_uninstall_keeps_third_party_sys_exit PASSED [ 55%]
    tests/test_core_lifecycle_bugs.py::TestSysExitWrapperContract::test_inactive_wrapper_passes_through_without_recording PASSED [ 56%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_builtin_exit_keyword_code_records_failed_and_code PASSED [ 81%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_builtin_exit_nonzero_records_failed_and_code PASSED [ 85%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_builtin_quit_nonzero_records_failed_and_code PASSED [ 89%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_builtin_exit_after_two_stopped_runs_exits_and_preserves_repr PASSED [ 91%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_builtin_exit_no_arg_records_completed_and_zero PASSED [ 93%]
    ============================= 112 passed in 16.20s =============================
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunks for `main_frame_exit_evidence`, the `sys.monitoring` `CALL` setup, and `uninstall()`/rollback cleanup in `src/pubrun/capture/signals.py`, for step 3 of `Run._finalize_state` in `src/pubrun/tracker.py`, and for `docs/manifest.md` and `docs/api.md`. Paste `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_signals.py -v --no-cov -p randomly` output with exit code `0`, showing the eight new `SystemExit` tests (including caught-then-`sys.exit(0)` and caught-then-`deep()`) and the existing exit-outcome regression tests (covering normal return, `sys.exit(0)`, later `sys.exit` overwrite, and caught-vs-uncaught recovery; currently `test_normal_return_records_completed`, `test_sys_exit_zero_records_completed`, `test_later_sys_exit_overwrites_caught_earlier_one`, and `test_caught_sys_exit_recovers_while_uncaught_stays_failed`, re-derived at execution time) passing.
  - Observed evidence:
    Diff hunks:
    ```diff
    diff --git a/src/pubrun/capture/signals.py b/src/pubrun/capture/signals.py
    +        self._main_frame: Optional[Any] = None
    +        self._has_system_exit_arg: bool = False
    +        self._last_system_exit_arg: Any = None
    +        self._mon_tool_id: Optional[int] = None
    +        self._mon_code_obj: Optional[Any] = None
    +            self._install_main_frame_monitoring()
    +            try:
    +                self._cleanup_main_frame_monitoring()
    +            except Exception:
    +                pass
    +    def _install_main_frame_monitoring(self) -> None:
    +        self._main_frame = _find_main_module_frame()
    +        if self._main_frame is None:
    +            return
    +        if sys.version_info >= (3, 12):
    +            mon = sys.monitoring
    +            ... # claims free non-reserved tool id, registers weakref CALL callback on self._main_frame.f_code
    +    def _release_monitoring_tool(self) -> None:
    +        ... # clears local events (0), unregisters CALL callback (None), frees tool id
    +    def _cleanup_main_frame_monitoring(self) -> None:
    +        self._release_monitoring_tool()
    +        self._main_frame = None
    +        self._has_system_exit_arg = False
    +        self._last_system_exit_arg = None
    +    def main_frame_exit_evidence(self) -> Tuple[str, Optional[int]]:
    +        ... # lazy import dis; RETURN_VALUE/RETURN_CONST -> ("returned", None); RAISE_VARARGS + stored arg -> ("raised", code); else ("unknown", None)

    diff --git a/src/pubrun/tracker.py b/src/pubrun/tracker.py
    @@ -2377,7 +2377,26 @@ class Run:
                         elif self._outcome == "completed":
    -                        self.signal_capture.record_exit_code(0)
    +                        if getattr(self, "_stop_anchor", None) is not None:
    +                            self.signal_capture.record_exit_code(0)
    +                        else:
    +                            existing_code = self.signal_capture.get_records().get("exit_code")
    +                            if existing_code is None:
    +                                evidence, ev_code = (
    +                                    self.signal_capture.main_frame_exit_evidence()
    +                                    if hasattr(self.signal_capture, "main_frame_exit_evidence")
    +                                    else ("unknown", None)
    +                                )
    +                                if evidence == "returned":
    +                                    self.signal_capture.record_exit_code(0)
    +                                elif evidence == "raised" and ev_code is not None:
    +                                    self.signal_capture.record_exit_code(ev_code)
    +                                    if ev_code != 0 and self._outcome == "completed":
    +                                        self._outcome = "failed"

    diff --git a/docs/manifest.md b/docs/manifest.md
    -| `exit_code` | int \| null | Process exit code at finalization. `0` for clean exit, `1` for unhandled exception, or the `SystemExit` code. Null if unknown. |
    +| `exit_code` | int \| null | Process exit code at finalization. Records codes from `sys.exit()`, `exit()`, `quit()`, and unhandled exceptions (`1`). At interpreter-exit finalization, records `0` only when the main module finished normally, records `raise SystemExit(N)` in the main module on Python 3.12 and later, and leaves `exit_code` as `null` otherwise. |

    diff --git a/docs/api.md b/docs/api.md
    -- **Interpreter-exit finalization (no explicit stop):** classifies the recorded exit. A `KeyboardInterrupt` gives `"interrupted"`; a non-zero exit code (for example `sys.exit(3)`) or an unhandled exception other than `SystemExit` gives `"failed"`; anything else gives `"completed"`.
    +- **Interpreter-exit finalization (no explicit stop):** classifies the recorded exit. Builtin `exit()` and `quit()` are recorded like `sys.exit()`. A `KeyboardInterrupt` gives `"interrupted"`; a non-zero exit code (for example `sys.exit(3)`, `exit(4)`, or `quit(4)`) or an unhandled exception other than `SystemExit` gives `"failed"`; anything else gives `"completed"`. At interpreter-exit finalization, `signals.exit_code` is recorded as `0` only when the main module finished normally; a `raise SystemExit(N)` in the main module is recorded on Python 3.12 and later (classifying non-zero `N` as `"failed"`); otherwise `exit_code` remains `null`.
    ```
    Output of `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_signals.py -v --no-cov -p randomly` (exit code `0`, Python 3.14.6, `--randomly-seed=2191882530`):
    ```text
    tests/test_signals.py::TestSignalHardeningAndRecovery::test_caught_sys_exit_recovers_while_uncaught_stays_failed PASSED [  1%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_normal_return_records_completed PASSED [ 44%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_raise_system_exit_main_idiom PASSED [ 45%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_caught_raise_system_exit_then_sys_exit_zero_records_zero PASSED [ 46%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_raise_system_exit_nonzero_in_main_module PASSED [ 47%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_python_m_module_normal_end_records_zero PASSED [ 47%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_caught_raise_system_exit_then_deep_raise_records_none PASSED [ 48%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_sys_exit_zero_records_completed PASSED [ 49%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_later_sys_exit_overwrites_caught_earlier_one PASSED [ 50%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_deep_helper_raise_system_exit_records_none PASSED [ 55%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_caught_raise_system_exit_then_normal_end_records_zero PASSED [ 55%]
    tests/test_core_lifecycle_bugs.py::TestExitOutcomeRecording::test_raise_system_exit_zero_in_main_module PASSED [ 56%]
    ============================= 159 passed in 27.75s =============================
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunks for `_RESERVED_RUN_FILES` in `src/pubrun/core.py` and for `docs/api.md`. Paste `python -m pytest tests/test_explicit_api.py -v --no-cov -p randomly` output with exit code `0`, showing the new `methods.md`/`METHODS.TEX` reserved-filename test (using `caplog`) and the existing case-insensitive reserved-name regression test (currently `test_report_and_artifact_reject_blank_and_reserved_names_case_insensitively`, re-derived at execution time) passing.
  - Observed evidence:
    Diff hunks:
    ```diff
    diff --git a/src/pubrun/core.py b/src/pubrun/core.py
    @@ -1288,6 +1288,8 @@ _RESERVED_RUN_FILES = frozenset(
             "stdout.log",
             "stderr.log",
             "reconciliation.json",
    +        "methods.md",
    +        "methods.tex",
         }
     )

    diff --git a/docs/api.md b/docs/api.md
    @@ -324,7 +324,7 @@
    -*   **Reserved filename protection**: Blank names, path escapes, and case-insensitive collisions with reserved top-level run files (`manifest.json`, `config.resolved.json`, `.pubrun.lock`, `events.jsonl`, `stdout.log`, `stderr.log`, `reconciliation.json`) are rejected with a warning without raising.
    +*   **Reserved filename protection**: Blank names, path escapes, and case-insensitive collisions with reserved top-level run files (`manifest.json`, `config.resolved.json`, `.pubrun.lock`, `events.jsonl`, `stdout.log`, `stderr.log`, `reconciliation.json`, `methods.md`, `methods.tex`) are rejected with a warning without raising.
    @@ -337,7 +337,7 @@
    -*   **Reserved filename protection**: Blank names, path escapes, and case-insensitive collisions with reserved top-level run files (`manifest.json`, `config.resolved.json`, `.pubrun.lock`, `events.jsonl`, `stdout.log`, `stderr.log`, `reconciliation.json`) are rejected with a warning without raising.
    +*   **Reserved filename protection**: Blank names, path escapes, and case-insensitive collisions with reserved top-level run files (`manifest.json`, `config.resolved.json`, `.pubrun.lock`, `events.jsonl`, `stdout.log`, `stderr.log`, `reconciliation.json`, `methods.md`, `methods.tex`) are rejected with a warning without raising.
    ```
    Output of `python -m pytest tests/test_explicit_api.py -v --no-cov -p randomly` (exit code `0`, Python 3.14.6, `--randomly-seed=114016895`):
    ```text
    tests/test_explicit_api.py::test_report_and_artifact_reject_blank_and_reserved_names_case_insensitively PASSED [ 34%]
    tests/test_explicit_api.py::test_artifact_rejects_reserved_methods_filenames_case_insensitively PASSED [ 50%]
    ============================== 26 passed in 6.98s ==============================
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the `git diff` hunks for `src/pubrun/__init__.py` and `docs/functional_spec.md`. Paste `python -m pytest tests/test_import_modes.py -k "SpecProbe" -v --no-cov -p randomly` output with exit code `0`, showing the three new `find_spec`-then-import tests and the existing spec-probe regression tests (skipping auto-start/`atexit` growth across all probe targets, conflict-free follow-up mode import, follow-up root import and API access, and preserving callable `pubrun.report`; currently `test_find_spec_probe_skips_auto_start_and_atexit_growth`, `test_followup_mode_import_after_find_spec_has_no_conflicts`, `test_followup_root_import_and_api_after_find_spec_tracker`, and `test_followup_root_import_after_find_spec_report_output_preserves_callable_subpackage`, re-derived at execution time) passing.
  - Observed evidence:
    Diff hunks:
    ```diff
    diff --git a/src/pubrun/__init__.py b/src/pubrun/__init__.py
    @@ -532,8 +532,68 @@ from pubrun._bootstrap import (  # noqa: E402
     if _is_spec_probe():
         # Spec probe targeting pubrun: skip eager core loading, boot sequence, and
    -    # atexit registration. Follow-up attribute access resolves lazily via PEP 562.
    -    pass
    +    # atexit registration, and install a one-shot __spec__ hook so the first
    +    # later `import pubrun` runs the normal boot sequence.
    +    def _install_deferred_boot_hook() -> None:
    +        import types as _types
    +        from pubrun._bootstrap import is_mode_selected as _is_mode_selected
    +
    +        class _DeferredBootModule(_types.ModuleType):
    +            def __getattribute__(self, name: str) -> _Any:
    +                if name == "__spec__":
    +                    if _is_mode_selected():
    +                        with _core_export_lock:
    +                            if object.__getattribute__(self, "__class__") is _DeferredBootModule:
    +                                object.__setattr__(self, "__class__", _types.ModuleType)
    +                        return _types.ModuleType.__getattribute__(self, name)
    +                    ... # dis.get_instructions checks IMPORT_NAME with argval == "pubrun", restores __class__ under _core_export_lock, runs _execute_boot_sequence() inside try/except
    +                return _types.ModuleType.__getattribute__(self, name)
    +
    +        mod = sys.modules.get(__name__)
    +        if mod is not None:
    +            object.__setattr__(mod, "__class__", _DeferredBootModule)
    +
    +    _install_deferred_boot_hook()
    +    del _install_deferred_boot_hook

    diff --git a/docs/functional_spec.md b/docs/functional_spec.md
    @@ -1081,7 +1081,7 @@ A valid implementation must satisfy all of the following:
    -3. Plain import is lightweight and safe (boot failure does not crash, and `importlib.util.find_spec` module discovery suppresses auto-start so probing never starts a run or deadlocks under the import lock).
    +3. Plain import is lightweight and safe (boot failure does not crash; `importlib.util.find_spec` module discovery defers auto-start so the probe itself never starts a run or deadlocks under the import lock, and the first later `import pubrun` runs the normal boot sequence).
    ```
    Note: `_types.ModuleType.__getattribute__(self, name)` is used in place of `super().__getattribute__(name)` because restoring `self.__class__` to `types.ModuleType` before returning makes `super()` raise `TypeError` on Python 3.14.
    Output of `python -m pytest tests/test_import_modes.py -k "SpecProbe" -v --no-cov -p randomly` (exit code `0`, Python 3.14.6, `--randomly-seed=2250657263`):
    ```text
    tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_find_spec_probe_skips_auto_start_and_atexit_growth[.tracker-pubrun] PASSED [ 34%]
    tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_find_spec_probe_skips_auto_start_and_atexit_growth[pubrun.tracker-None] PASSED [ 44%]
    tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_followup_root_import_after_find_spec_report_output_preserves_callable_subpackage PASSED [ 48%]
    tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_find_spec_probe_skips_auto_start_and_atexit_growth[pubrun.noauto-None] PASSED [ 55%]
    tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_find_spec_probe_skips_auto_start_and_atexit_growth[pubrun.config-None] PASSED [ 65%]
    tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_find_spec_probe_skips_auto_start_and_atexit_growth[pubrun.capture.subprocesses-None] PASSED [ 68%]
    tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_followup_mode_import_after_find_spec_has_no_conflicts PASSED [ 72%]
    tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_followup_noauto_import_after_find_spec_has_no_active_run_or_conflicts PASSED [ 82%]
    tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_followup_root_import_and_api_after_find_spec_tracker PASSED [ 86%]
    tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_followup_root_import_auto_starts_after_find_spec_tracker PASSED [ 89%]
    tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_followup_root_import_auto_starts_after_relative_find_spec PASSED [ 96%]
    ====================== 29 passed, 100 deselected in 7.49s ======================
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste the output and exit code of every E-05 command: the four-file `pytest` run (exit `0`), the Python 3.11 run or the note that no 3.11 interpreter with pytest was available, each of `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin` (each exit `0` and `Success: no issues found in <N> source files` with `<N>` re-derived at execution time), and the zero-em/en-dash check on added lines of `docs/manifest.md`, `docs/api.md`, and `docs/functional_spec.md`. State that full 3-OS by Python 3.8 to 3.14 CI matrix confirmation remains outstanding until a maintainer pushes.
  - Observed evidence:
    1. Four-file `pytest` (`python -m pytest tests/test_core_lifecycle_bugs.py tests/test_signals.py tests/test_explicit_api.py tests/test_import_modes.py -v --no-cov -p randomly`, `--randomly-seed=3802381273`, exit code `0`):
       ```text
       collected 314 items
       ============================= 314 passed in 58.09s =============================
       ```
    2. Python 3.11 check: `python3.11 -m pytest tests/test_core_lifecycle_bugs.py -k "SystemExit or exit" --no-cov` exited `1` (`No module named pytest`); no Python 3.11 interpreter with `pytest` is available locally, so full pytest coverage of the pre-3.12 branch remains covered by CI. A direct `python3.11` behavioral probe against `src/` confirmed: `exit(4)` -> `(4, 'failed', 4)`, `raise SystemExit(3)` -> `(3, 'completed', None)`, normal end -> `(0, 'completed', 0)`, deep helper `raise SystemExit(7)` -> `(7, 'completed', None)`, and `find_spec("pubrun.tracker")` followed by `import pubrun` -> `(0, 'completed', 0)`.
    3. Four-way `mypy`:
       ```text
       === mypy ===
       Success: no issues found in 94 source files
       exit=0
       === mypy --python-version 3.10 ===
       Success: no issues found in 94 source files
       exit=0
       === mypy --platform win32 ===
       Success: no issues found in 94 source files
       exit=0
       === mypy --platform darwin ===
       Success: no issues found in 94 source files
       exit=0
       ```
    4. User-facing docs em/en-dash check (`U+2013`/`U+2014` on added lines of `docs/manifest.md`, `docs/api.md`, `docs/functional_spec.md`, exit code `0`):
       ```text
       checked 5 added doc line(s); em/en dashes found: 0
       ```
    5. Matrix follow-up: full 3-OS by Python 3.8 to 3.14 CI matrix confirmation (including the pre-3.12 pytest branch of E-02) remains outstanding until a maintainer pushes.
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: Scope-Paths lists 10 paths against the 8-path guidance (`IPD-Z603` advisory); there are 5 E-items. Four paths are source files, three are test files, and three are docs edits of one or two lines each that describe the changed behavior. The plan has one subject: what `import pubrun` does at process start and process end in the core modules. Moving the docs edits into another plan would leave the docs wrong between the two plans.

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the ten paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit 92iawz -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 92iawz`. Never hand-roll `git mv` to `executed/`.
