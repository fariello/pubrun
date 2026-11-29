# IPD: Fix core bootstrap, finalization, config, and writer bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/_bootstrap.py, src/pubrun/core.py, src/pubrun/tracker.py, src/pubrun/writer.py, src/pubrun/roots.py, tests/test_core_lifecycle_bugs.py, tests/test_import_modes.py
- Item-Dependencies: none
- Status: to-review
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-bugs
- Order: 1
- Highest E allocated: 05
- Author: Antigravity
- Id: t2hiym

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 8 changes.

## Goal

Fix eight verified correctness defects in `pubrun` bootstrap, mode selection, run finalization, explicit API guards, atomic artifact writing, mid-run `output_dir` migration, and registry auto-registration parsing (`BUG-01` through `BUG-08`), with behavioral regression tests.

```mermaid
flowchart TD
    A["Finalize entered"] --> B{"Already finalizing?"}
    B -->|No| C["Claim _finalization_started + thread_id"]
    C --> D["Wait hardware, classify outcome, rollback hooks, mark end"]
    D --> E["Set _finalized = True and signal _finalization_done"]
    B -->|Other thread| F["Wait on _finalization_done"]
    B -->|Same thread in signal| G["Classify fatal signal, best-effort flush"]
    E --> H["Write manifest.json and freeze timing"]
    F --> H
    G --> H
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Bootstrap frame filtering and spec-probe mode selection

- [ ] E-01 Fix `is_mode_submodule_import_in_progress` frame filtering in `src/pubrun/_bootstrap.py` and lazy mode resolution in `src/pubrun/core.py` / `src/pubrun/tracker.py` (`BUG-01`, `BUG-03`), and add regression tests in `tests/test_import_modes.py`.
  - Depends on: none
  - Expected outcome: Importing `pubrun` inside a frame with an unhashable local `name` (such as a `dict` or `list`) succeeds without raising `TypeError`; local `name = "pubrun.noauto"` in user code does not suppress auto-start; and calling `importlib.util.find_spec("pubrun.tracker")` before `import pubrun` + `pubrun.start()` honors `PUBRUN_IMPORT_MODE`, `PUBRUN_RUN_MODE_OVERRIDE`, and `[imports].mode`.
  - Execution state: pending

### Task group 2: Finalization synchronization, timing freeze, and atomic writer safety

- [ ] E-02 Fix the premature `_finalized = True` latch and timing freeze in `src/pubrun/tracker.py` (`Run._finalize_state`, `Run.to_manifest_dict`) and fix `KeyboardInterrupt` `.tmp` cleanup and eager `methods.*` truncation in `src/pubrun/writer.py` (`_atomic_json_write`, `ArtifactWriter.write_artifacts`) (`BUG-02`, `BUG-06`), with regression tests in `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome: Concurrent `stop()` / `write_artifacts()` callers wait on `_finalization_done` until teardown completes; same-thread signal re-entry during finalization classifies the fatal signal rather than writing `status.outcome == "running"`; `_frozen_timing_dict` only freezes after finalization completes; `_atomic_json_write` removes temp files on `BaseException`; and `write_artifacts` generates the methods text before opening `methods.md` / `methods.tex`.
  - Execution state: pending

### Task group 3: Active-run `annotate`/`phase` policy and `paused()` subprocess wrappers

- [ ] E-03 Fix `annotate()` and `phase.__enter__()` active-run detection and `paused()` checks in `_PubrunSubprocessNamespace.run`, `_PubrunSubprocessNamespace.Popen`, and `popen()` in `src/pubrun/core.py`, and clear `self.event_stream` / `tracker._active_run` on finalization in `src/pubrun/tracker.py` and `src/pubrun/writer.py` (`BUG-04`, `BUG-05`), with regression tests in `tests/test_core_lifecycle_bugs.py`.
  - Depends on: E-02
  - Expected outcome: Calling `annotate()`, `phase()`, `report()`, or `artifact()` on an active run with `[events].enabled = false` and `on_inactive_annotate = "error"` succeeds without raising `RuntimeError`; calling `annotate()` after `atexit` finalization triggers `on_inactive_annotate`; and `pubrun.subprocess.run`, `pubrun.subprocess.Popen`, and `pubrun.popen` skip recording while inside `with pubrun.paused():`.
  - Execution state: pending

### Task group 4: Mid-run `output_dir` migration rollback and roots boolean parsing

- [ ] E-04 Fix `Run._merge_and_migrate` in `src/pubrun/tracker.py` to preserve prior `core.output_dir` on refused/failed migration and hold `_print_log_lock` across closing `_print_log_file` and `shutil.move()`, and fix `_is_auto_registration_enabled` in `src/pubrun/roots.py` to parse boolean strings strictly (`BUG-07`, `BUG-08`), with regression tests in `tests/test_core_lifecycle_bugs.py`.
  - Depends on: E-02
  - Expected outcome: Refused or failed `output_dir` migration leaves `run.config["core"]["output_dir"]`, `self._api_overrides`, and `config.resolved.json` pointing at the actual active directory; concurrent `pubrun.print()` cannot reopen the old `stdout.log` mid-move; and `registry.enabled = "false"` / `"0"` / `"no"` / `"off"` disables auto-registration.
  - Execution state: pending

### Task group 5: Subsystem validation

- [ ] E-05 Run targeted `pytest` and `mypy` validation on all modified core/lifecycle/bootstrap files.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_import_modes.py tests/test_tracker.py tests/test_writer.py tests/test_roots.py tests/test_pause_resume.py` and `mypy` pass with zero errors.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Target stack: Python `>=3.8` zero-dependency runtime (`tomli` only on `<3.11`), strict `mypy` across Linux, `win32`, and `darwin`.
- Tests live under `tests/` and run with `python -m pytest`; tests must assert observable behavior and outcomes (no code-pinning AST/source-string assertions).
- Cite code by symbol or quoted content string rather than bare line numbers.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-01 | Blocker | Low (Functionality) | Software Engineer | `src/pubrun/_bootstrap.py` (`is_mode_submodule_import_in_progress`): scans arbitrary caller frames' `f_locals.get("name")` without filtering to `importlib._bootstrap` or checking `isinstance(..., str)`, crashing `import pubrun` with `TypeError` on unhashable local `name` or silently suppressing boot when local `name == "pubrun.noauto"`. |
| BUG-02 | High | Medium (Functionality) | QA / Data Integrity | `src/pubrun/tracker.py` (`Run._finalize_state`, `Run.to_manifest_dict`) & `src/pubrun/writer.py` (`ArtifactWriter.write_artifacts`): sets `self._finalized = True` at entry before hardware wait, outcome classification, and hook rollback, allowing concurrent `stop()`/`write_artifacts()` or lethal-signal re-entry during `atexit` to write a corrupted pre-teardown `manifest.json` (`outcome: "running"`, `"pending"` sections) and freeze partial timing. |
| BUG-03 | High | Low (Functionality) | Software Engineer | `src/pubrun/__init__.py` & `src/pubrun/tracker.py` (`Run._bootstrap_engines`): when `importlib.util.find_spec("pubrun.*")` runs before `import pubrun`, `_selected_mode` stays `None` and `Run._bootstrap_engines` falls back to `"auto"` defaults, bypassing `PUBRUN_IMPORT_MODE`, `PUBRUN_RUN_MODE_OVERRIDE`, and `[imports].mode`. |
| BUG-04 | High | Low (Functionality) | QA Engineer | `src/pubrun/core.py` (`annotate`, `phase.__enter__`), `tracker.py` (`_rollback_owned_hooks`), `writer.py` (`write_artifacts`): checks `if event_stream:` instead of `is_active`, raising spurious `RuntimeError` on active runs when `[events].enabled = false` and ignoring `on_inactive_annotate` after `atexit` finalization. |
| BUG-05 | High | Low (Functionality) | QA Engineer | `src/pubrun/core.py` (`_PubrunSubprocessNamespace.run`, `_PubrunSubprocessNamespace.Popen`, `popen`): never checks `_spy_bypassed()`, recording explicit subprocess calls made inside `with pubrun.paused():`. |
| BUG-06 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/writer.py` (`_atomic_json_write`, `ArtifactWriter.write_artifacts`): `_atomic_json_write` catches `Exception` instead of `BaseException` (leaking `.tmp` files on `KeyboardInterrupt`), and `write_artifacts` opens `methods.md`/`methods.tex` for writing before calling `generate_report()` (leaving a 0-byte file on error). |
| BUG-07 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/tracker.py` (`Run._merge_and_migrate`): commits a refused/failed `output_dir` into `self.config` and `self._api_overrides` (causing contradictory `config.resolved.json` and repeated failed migrations), and releases `_print_log_lock` before `shutil.move()`, racing concurrent `pubrun.print()`. |
| BUG-08 | Low | Low (Functionality) | QA Engineer | `src/pubrun/roots.py` (`_is_auto_registration_enabled`): calls `bool(val)` on non-bool config values, coercing `"false"`, `"0"`, `"no"`, and `"off"` to `True`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/_bootstrap.py` (`is_mode_submodule_import_in_progress`) & `src/pubrun/core.py` / `src/pubrun/tracker.py` (Remediation Risk: Low — Functionality):** Restrict frame inspection to `frame.f_globals.get("__name__") in ("importlib._bootstrap", "_frozen_importlib")` and `frame.f_code.co_name in ("_find_and_load", "_find_and_load_unlocked")` with `isinstance(local_name, str)`. In `core.start()` and `Run._bootstrap_engines()`, if `not is_mode_selected()`, resolve and record the configured mode (`resolve_import_mode()` + `select_mode(..., source)` + `mark_core_loaded()`) without triggering auto-start.
2. **`src/pubrun/tracker.py` (`Run._finalize_state`, `Run.to_manifest_dict`) & `src/pubrun/writer.py` (`_atomic_json_write`, `ArtifactWriter.write_artifacts`) (Remediation Risk: Medium — Functionality):** Split `_finalization_started`, `_finalization_thread_id`, and `_finalization_done = threading.Event()` from finalization completion. Have secondary threads wait on `_finalization_done.wait(...)` before reading manifest state; on same-thread signal re-entry during `in_signal_finalization()`, classify `_outcome` from `signal_capture` and best-effort flush console/events before writing. Freeze `_frozen_timing_dict` only once finalization completes. In `writer.py`, change `except Exception:` in `_atomic_json_write` to `except BaseException:`, and compute `report_text = generate_report(...)` before opening `methods.{ext}` (writing via temp file + `os.replace`).
3. **`src/pubrun/core.py` (`annotate`, `phase.__enter__`, `_PubrunSubprocessNamespace`, `popen`) & `src/pubrun/tracker.py` / `writer.py` (Remediation Risk: Low — Functionality):** Check `if not current_run or not getattr(current_run, "is_active", False):` before `_handle_inactive(...)` in `annotate()` and `phase.__enter__()`, emitting only when `event_stream is not None`. Clear `self.event_stream = None` during finalization in `_rollback_owned_hooks` and clear `tracker._active_run` when `write_artifacts()` finishes for the active run. Sample `_spy_bypassed()` before entering `disable_spy()` in `run()`, `Popen.__init__()`, and `popen()`, skipping `_append_manual_subprocess_record` when paused.
4. **`src/pubrun/tracker.py` (`Run._merge_and_migrate`) & `src/pubrun/roots.py` (`_is_auto_registration_enabled`) (Remediation Risk: Low — Functionality):** Restore the prior `core.output_dir` in `accumulated` and `merged` whenever migration is refused or fails, and hold `_get_print_log_lock(self)` across closing the print log handle, `shutil.move()`, and updating `self.run_dir`. Parse string values in `_is_auto_registration_enabled` using explicit true/false token sets instead of `bool(val)`.

## Deferred / out of scope (with reason)

None in this child IPD.

## Scope check

- Over-scope: none.
- Under-scope: none. All eight core/lifecycle/writer/roots findings have concrete fixes and behavioral regression tests.

## Required tests / validation

- Subprocess tests in `tests/test_import_modes.py` verifying unhashable local `name`, `name = "pubrun.noauto"` in user code, and `importlib.util.find_spec("pubrun.tracker")` + `PUBRUN_IMPORT_MODE=nopatch`/`minimal`/`full`.
- Behavioral tests in `tests/test_core_lifecycle_bugs.py` covering concurrent `stop()`/`write_artifacts()` with a blocked hardware probe, lethal-signal re-entry during finalization, `annotate()`/`phase()`/`report()`/`artifact()` with `events.enabled=False` and `on_inactive_annotate="error"`, post-`write_artifacts()` `annotate()`, `pubrun.subprocess.*`/`pubrun.popen` inside `pubrun.paused()`, `_atomic_json_write` on `KeyboardInterrupt`, `generate_report` raising during `write_artifacts()`, refused/failed `output_dir` migration, concurrent `pubrun.print()` during migration, and `register_root(..., config={"registry": {"enabled": "false"}})`.
- Run `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_import_modes.py tests/test_tracker.py tests/test_writer.py tests/test_roots.py tests/test_pause_resume.py` and `mypy`.

## Spec / documentation sync

N/A — all eight changes restore already-documented runtime contracts without altering public CLI flags, config keys, or manifest schema.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `python -m pytest tests/test_import_modes.py -v` output showing new passing tests for unhashable local `name`, user local `name = "pubrun.noauto"`, and `find_spec("pubrun.tracker")` with `PUBRUN_IMPORT_MODE=nopatch`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_writer.py -v` output showing new passing tests for concurrent finalization barrier, signal re-entry outcome classification, `_atomic_json_write` `KeyboardInterrupt` cleanup, and no 0-byte `methods.md` on `generate_report` failure.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_pause_resume.py -v` output showing passing tests for `annotate()`/`phase()` with `events.enabled=False`, post-finalization `on_inactive_annotate="error"`, and `pubrun.subprocess.*`/`pubrun.popen` inside `pubrun.paused()`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_roots.py -v` output showing passing tests for failed/refused `output_dir` migration rollback, synchronized `pubrun.print()` during migration, and string `"false"`/`"0"` in `registry.enabled`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste full output of `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_import_modes.py tests/test_tracker.py tests/test_writer.py tests/test_roots.py tests/test_pause_resume.py` and `mypy` showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`) and resolution of all blocking open questions are required before executing this plan. Stay within the declared `- Scope-Paths:` fence (any out-of-scope edit must be justified via `--scope-reason` and any unmodified declared path via `--scope-ack`), commit only changed paths through `aw commit <plan> -- <paths>`, and never push without an explicit human directive. You MUST paste the actual runner output for every `V-*` item (never claim tests passed without running them). After every `E-*` is `performed` and every `V-*` is `pass`, complete the lifecycle transition to `.aw/records/plans/executed/` via `aw ipd finalize` when executing directly (or leave finalization to the runner when executing in an automated lane).
