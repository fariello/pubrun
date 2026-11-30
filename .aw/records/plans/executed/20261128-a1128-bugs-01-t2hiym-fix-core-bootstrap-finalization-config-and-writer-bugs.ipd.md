# IPD: Fix core bootstrap, finalization, config, and writer bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/_bootstrap.py, src/pubrun/core.py, src/pubrun/tracker.py, src/pubrun/writer.py, src/pubrun/roots.py, tests/test_core_lifecycle_bugs.py, tests/test_import_modes.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-bugs
- Order: 1
- Highest E allocated: 09
- Author: Antigravity
- Id: t2hiym

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: t2hiym verified (set a1128-bugs, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 8 changes.

## Goal

Fix eight verified correctness defects (`BUG-01` through `BUG-08`) across `pubrun` import bootstrap, spec-probe mode selection, run finalization synchronization, explicit API active-run guards, `paused()` subprocess wrappers, atomic artifact writing, mid-run `output_dir` migration rollback and print-log locking, and run-root registry boolean parsing, with behavioral regression tests.

```mermaid
flowchart TD
    A["Run._finalize_state entered"] --> B{"_finalized is True?"}
    B -->|Yes| Z["Return immediately"]
    B -->|No| C{"_finalization_started is True?"}
    C -->|No| D["Claim _finalization_started and _finalization_thread_id under _run_lock"]
    D --> E["Wait _hardware_future_done, classify _outcome, rollback hooks, refresh packages, call _mark_finalization_end"]
    E --> F["In finally: set _finalized = True and _finalization_done.set()"]
    F --> G["Write manifest.json, freeze _frozen_timing_dict, set _artifacts_written = True"]
    G --> H["Release _write_lock, then clear tracker._active_run under _run_lock"]
    C -->|Other thread| I["Wait on _finalization_done (2.0s cap if in_signal_finalization)"]
    I -->|Completed| G
    I -->|Signal timeout| J["Classify fatal signal into _outcome"]
    C -->|Same thread and in_signal_finalization| K["Classify fatal signal into _outcome; flush console tees and close event_stream"]
    J --> L["Write emergency manifest.json without freezing timing or latching _artifacts_written"]
    K --> L
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Bootstrap frame filtering and spec-probe mode selection

- [x] E-01 Fix frame filtering in `src/pubrun/_bootstrap.py::is_mode_submodule_import_in_progress` (`BUG-01`), and add subprocess regression tests in `tests/test_import_modes.py`.
  - Depends on: none
  - Expected outcome: `is_mode_submodule_import_in_progress` walks up to `range(64)` frames (matching `is_spec_probe_in_progress`), inspects only frames with `frame.f_globals.get("__name__") in ("importlib._bootstrap", "_frozen_importlib")` and `frame.f_code.co_name in ("_find_and_load", "_find_and_load_unlocked")`, and requires `isinstance(local_name, str)` before checking `_MODE_SUBMODULES`. Importing `pubrun` in a scope with an unhashable local `name` (such as a `dict` or `list`) succeeds without raising `TypeError`, local `name = "pubrun.noauto"` in user code does not suppress auto-start, and genuine `import pubrun.noauto` continues to defer root boot.
  - Execution state: performed

- [x] E-02 Add fail-safe lazy mode selection `src/pubrun/_bootstrap.py::ensure_mode_selected` and wire it into `src/pubrun/core.py::start` and `src/pubrun/tracker.py::Run._bootstrap_engines` (`BUG-03`), with subprocess regression tests in `tests/test_import_modes.py`.
  - Depends on: E-01
  - Expected outcome: `ensure_mode_selected(selected_by: str = "pubrun")` resolves and selects the configured mode via `resolve_import_mode()` and `select_mode(mode, selected_by, source)` when `not is_mode_selected()`, catches exceptions so host code never crashes, and calls `mark_core_loaded()` in `finally:` without triggering auto-start. `core.start()` invokes `ensure_mode_selected()` inside `_start_lock` before instantiating `Run`, and `Run._bootstrap_engines()` invokes it before `self._write_lock_file()` so both `.pubrun.lock` and engine flags reflect the resolved mode. Calling `importlib.util.find_spec("pubrun.tracker")` before `import pubrun` + `pubrun.start()` honors `PUBRUN_IMPORT_MODE` (`nopatch`, `minimal`, `full`), `PUBRUN_RUN_MODE_OVERRIDE`, and `[imports].mode`, while `find_spec` alone still leaves `is_mode_selected() is False`.
  - Execution state: performed

### Task group 2: Finalization synchronization and atomic artifact writer safety

- [x] E-03 Fix finalization synchronization, signal re-entry classification, and timing freeze in `src/pubrun/tracker.py::Run` and `src/pubrun/writer.py::ArtifactWriter.write_artifacts` (`BUG-02`), with behavioral regression tests in `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome: `Run.__init__` initializes `_finalization_started = False`, `_finalization_thread_id: Optional[int] = None`, and `_finalization_done = threading.Event()`; `_after_fork_in_child()` and ghost-mode rollback paths mark `_finalization_started = True`, `_finalized = True`, and `_finalization_done` set (fresh event in child). In `Run._finalize_state`:
    1. Fast-return if `self._finalized` is already `True`.
    2. Under `finalization_lock(_run_lock, 2.0)`, claim `_finalization_started = True` and `_finalization_thread_id = threading.get_ident()`, and latch `is_active = False` plus workload-end anchor `t2`.
    3. Run hardware wait, outcome classification, hook rollback, package refresh, and `_mark_finalization_end()` in a `try` block; in `finally:`, set `self._finalized = True` and `self._finalization_done.set()`.
    4. If another thread already claimed `_finalization_started`, wait on `self._finalization_done.wait(timeout=2.0 if in_sig else None)` (checking `in_signal_finalization()` via `sys.modules.get("pubrun.capture.signals")` without eager import); if `in_sig` times out before `_finalization_done` is set, apply fatal-signal outcome classification so the emergency manifest never writes `outcome == "running"`.
    5. On same-thread re-entry while `in_signal_finalization()` is `True`, inspect `self.signal_capture.fatal_signal_name()` (upgrading `"running"`, `"unknown"`, or `"completed"` to `"interrupted"` when a fatal signal arrived, or falling back to `_outcome_from_signal_capture()` if still `"running"`/`"unknown"`), best-effort flush `console_interceptor.stdout_tee` / `stderr_tee` and call `event_stream.close()` in isolated `try/except Exception` blocks, and return without freezing `_frozen_timing_dict`.
    6. Guard `Run.stop()` outcome assignment with `not getattr(self, "_finalization_started", False) and not getattr(self, "_finalized", False)`.
    7. In `Run.to_manifest_dict()`, freeze `_frozen_timing_dict` only when `getattr(self, "_finalized", False)` is `True`.
    8. In `ArtifactWriter.write_artifacts()`, latch `self._artifacts_written = True` only when `getattr(self.run, "_finalized", False)` is `True` so an incomplete signal-re-entry emergency write does not suppress a subsequent full final write if the process survives.
  - Execution state: performed

- [x] E-04 Fix `BaseException` temp-file cleanup in `src/pubrun/writer.py::_atomic_json_write` and make `methods.{ext}` generation atomic in `src/pubrun/writer.py::ArtifactWriter.write_artifacts` (`BUG-06`), with behavioral regression tests in `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome: `_atomic_json_write` catches `BaseException` (not only `Exception`) to unlink `tmp_path` before re-raising on `KeyboardInterrupt` or `SystemExit`. `ArtifactWriter.write_artifacts` calls `report_text = generate_report(manifest_data, methods_format)` before opening any output file, then writes `methods.{ext}` via a dedicated atomic text write (unique `.tmp` sibling in `out_dir`, flush, Windows `PermissionError` retry loop, `os.replace`, and `except BaseException:` temp unlink — keeping `methods.{ext}` separate from `_atomic_json_write` so existing JSON-only spies in `tests/test_writer.py` remain unaffected). When `generate_report` raises, no 0-byte `methods.md` / `methods.tex` or `.tmp` file is created and `write_artifacts()` still returns `True`.
  - Execution state: performed

### Task group 3: Active-run `annotate`/`phase` policy and `paused()` subprocess wrappers

- [x] E-05 Fix active-run detection in `src/pubrun/core.py::annotate` and `src/pubrun/core.py::phase`, and clear `tracker._active_run` after `src/pubrun/writer.py::ArtifactWriter.write_artifacts` finishes (`BUG-04`), with behavioral regression tests in `tests/test_core_lifecycle_bugs.py`.
  - Depends on: E-03
  - Expected outcome: `annotate()` and `phase.__enter__()` check `if not current_run or not getattr(current_run, "is_active", False):` before calling `_handle_inactive(...)`, and emit events only when `event_stream is not None`. `phase.__exit__()` and `phase._emit_profile_saved()` also require `self.run_tracker and getattr(self.run_tracker, "is_active", False)` before emitting. `Run._rollback_owned_hooks` preserves `self.event_stream` after normal finalization (keeping `tests/test_capture_isolation.py` `assert run.event_stream._file is None` green). After releasing `self._write_lock` in `ArtifactWriter.write_artifacts()` (preserving strict `_run_lock -> _write_lock` order), when `getattr(self.run, "_finalized", False)` is `True`, clear `tracker._active_run` under `finalization_lock(_run_lock, 2.0)` only if `tracker_mod._active_run is self.run`. Calling `annotate()`, `phase()`, `report()`, or `artifact()` on an active run with `[events].enabled = false` and `on_inactive_annotate = "error"` succeeds without raising or warning, and calling `annotate()` or `phase()` after `atexit` `write_artifacts()` triggers `on_inactive_annotate`.
  - Execution state: performed

- [x] E-06 Honor `pubrun.paused()` in `src/pubrun/core.py::_PubrunSubprocessNamespace.run`, `_PubrunSubprocessNamespace.Popen`, and `popen` (`BUG-05`), with behavioral regression tests in `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome: `_PubrunSubprocessNamespace.run`, `Popen.__init__`, and `popen` sample `was_paused = _spy_bypassed()` before entering `with disable_spy():`, storing `self._pubrun_paused = was_paused` on `Popen` instances and closing over `was_paused` in `_PopenPipeProxy`. When paused at launch time, all three skip `_append_manual_subprocess_record` on both normal completion (`run`, `Popen._log_pubrun_record`, `_PopenPipeProxy.close`) and launch/execution exceptions (`CalledProcessError`, `FileNotFoundError`, `OSError`), matching `SubprocessSpy` launch-time pause semantics.
  - Execution state: performed

### Task group 4: Mid-run `output_dir` migration rollback and roots boolean parsing

- [x] E-07 Fix `output_dir` rollback and `_print_log_lock` synchronization in `src/pubrun/tracker.py::Run._merge_and_migrate` and `src/pubrun/core.py::_close_print_log_handle` (`BUG-07`), with behavioral regression tests in `tests/test_core_lifecycle_bugs.py`.
  - Depends on: E-03
  - Expected outcome: Extract unlocked helper `src/pubrun/core.py::_close_print_log_handle_locked(run)` called by `_close_print_log_handle(run)` (while holding `_print_log_lock`) and by `Run._merge_and_migrate`. In `Run._merge_and_migrate`:
    1. Snapshot `had_prior_api_output_dir`, `prior_api_output_dir` (from `self._api_overrides`), and `prior_cfg_output_dir` (from `self.config`) before merging.
    2. When `recheck == "move"`, close `event_stream` and suspend `console_interceptor` first, then hold `with _get_print_log_lock(self):` across `_close_print_log_handle_locked(self)`, `new_dir.parent.mkdir(parents=True, exist_ok=True)`, `shutil.move(str(self.run_dir), str(new_dir))`, and updating `self.run_dir` / `self.output_base_dir` (keeping `register_root`, warning logs, and handle reopening outside `_print_log_lock` so lock order stays strictly `_run_lock -> writer._write_lock -> _print_log_lock` with zero self-deadlock on the non-reentrant `threading.Lock`).
    3. Whenever migration is refused (`descendant`) or fails (`moved == False`), restore `accumulated["core"]["output_dir"]` if `had_prior_api_output_dir` else delete `"output_dir"` from `accumulated["core"]` (and remove empty `"core"`), and restore `merged["core"]["output_dir"] = prior_cfg_output_dir` while preserving all other valid overrides from the same `start(...)` call. Subsequent `start(...)` calls do not retry the failed migration, `config.resolved.json` matches the active directory, and concurrent `pubrun.print()` cannot reopen `stdout.log` in the old directory mid-move.
  - Execution state: performed

- [x] E-08 Fix boolean string parsing in `src/pubrun/roots.py::_is_auto_registration_enabled` (`BUG-08`), with behavioral regression tests in `tests/test_core_lifecycle_bugs.py`.
  - Depends on: none
  - Expected outcome: `_is_auto_registration_enabled` handles `bool` directly, parses `str` values using `_BOOL_FALSE` (`"0"`, `"false"`, `"no"`, `"off"`) and `_BOOL_TRUE` (`"1"`, `"true"`, `"yes"`, `"on"`) after `.strip().lower()`, maps `int` `0`/`1` cleanly, and falls through to `PUBRUN_REGISTER_ROOT` / default `True` for unrecognized strings or `None` (mirroring `PUBRUN_REGISTER_ROOT` parsing). Tests verify `register_root(..., source="auto", config={"registry": {"enabled": ...}})` with a positive control (`"true"` registers when ephemeral filtering is bypassed) alongside `"false"`, `"0"`, `"no"`, `"off"` (all skipped) and `"maybe"` (falls through).
  - Execution state: performed

### Task group 5: Subsystem validation

- [x] E-09 Run targeted randomized `pytest` and three-platform `mypy` validation on all modified and directly coupled modules.
  - Depends on: E-01, E-02, E-03, E-04, E-05, E-06, E-07, E-08
  - Expected outcome: `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_import_modes.py tests/test_tracker.py tests/test_writer.py tests/test_roots.py tests/test_pause_resume.py tests/test_capture_isolation.py tests/test_api.py tests/test_explicit_api.py tests/test_signals.py --no-cov -p randomly` and `mypy`, `mypy --platform win32`, and `mypy --platform darwin` all pass with exit code `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- Target stack: Python `>=3.8` zero-dependency runtime (`tomli` only on `<3.11`), strict `mypy` across Linux, `win32`, and `darwin` (`CONTRIBUTING.md`).
- CI runs `pytest` with `-p randomly` (`pyproject.toml`, `CONTRIBUTING.md`); tests live under `tests/` and must assert observable behavior and outcomes (no code-pinning AST/source-string assertions).
- Lock ordering invariants: `_run_lock -> writer._write_lock -> _print_log_lock` (leaf lock, non-reentrant `threading.Lock`), and `finalization_lock` bounds lock acquisition during lethal-signal finalization (`src/pubrun/writer.py`, `src/pubrun/capture/signals.py`).
- Cite code in `path::Symbol` form per spec Section 11.1 rather than bare line numbers.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-01 | Blocker | Low (Functionality) | Software Engineer | `src/pubrun/_bootstrap.py::is_mode_submodule_import_in_progress`: scans arbitrary caller frames' `f_locals.get("name")` without filtering to `importlib._bootstrap` / `_frozen_importlib` or checking `isinstance(..., str)`, crashing `import pubrun` with `TypeError` on unhashable local `name` or silently suppressing boot when user code sets `name = "pubrun.noauto"`. |
| BUG-02 | High | Medium (Functionality) | QA / Data Integrity | `src/pubrun/tracker.py::Run._finalize_state`, `src/pubrun/tracker.py::Run.to_manifest_dict`, `src/pubrun/tracker.py::Run.stop`, & `src/pubrun/writer.py::ArtifactWriter.write_artifacts`: sets `self._finalized = True` at entry before hardware wait, outcome classification, and hook rollback, allowing concurrent `stop()`/`write_artifacts()` or lethal-signal re-entry during `atexit` to write a corrupted pre-teardown `manifest.json` (`outcome: "running"`, `"pending"` sections), freeze partial timing, or suppress later full writes. |
| BUG-03 | High | Low (Functionality) | Software Engineer | `src/pubrun/_bootstrap.py::ensure_mode_selected`, `src/pubrun/core.py::start`, & `src/pubrun/tracker.py::Run._bootstrap_engines`: when `importlib.util.find_spec("pubrun.*")` runs before `import pubrun`, `_selected_mode` stays `None` and `Run._bootstrap_engines` falls back to `"auto"` defaults (and writes `import_mode: None` to `.pubrun.lock`), bypassing `PUBRUN_IMPORT_MODE`, `PUBRUN_RUN_MODE_OVERRIDE`, and `[imports].mode`. |
| BUG-04 | High | Low (Functionality) | QA Engineer | `src/pubrun/core.py::annotate`, `src/pubrun/core.py::phase.__enter__`, `src/pubrun/core.py::phase.__exit__`, `src/pubrun/core.py::phase._emit_profile_saved`, & `src/pubrun/writer.py::ArtifactWriter.write_artifacts`: checks `if event_stream:` instead of `is_active`, raising spurious `RuntimeError` on active runs when `[events].enabled = false` and ignoring `on_inactive_annotate` after `atexit` finalization because `tracker._active_run` stays populated. |
| BUG-05 | High | Low (Functionality) | QA Engineer | `src/pubrun/core.py::_PubrunSubprocessNamespace.run`, `src/pubrun/core.py::_PubrunSubprocessNamespace.Popen`, & `src/pubrun/core.py::popen`: never checks `_spy_bypassed()`, recording explicit subprocess calls (both success and exception paths) made inside `with pubrun.paused():`. |
| BUG-06 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/writer.py::_atomic_json_write` & `src/pubrun/writer.py::ArtifactWriter.write_artifacts`: `_atomic_json_write` catches `Exception` instead of `BaseException` (leaking `.tmp` files on `KeyboardInterrupt`), and `write_artifacts` opens `methods.md`/`methods.tex` for writing before calling `generate_report()` (leaving a 0-byte file on error). |
| BUG-07 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/tracker.py::Run._merge_and_migrate` & `src/pubrun/core.py::_close_print_log_handle`: commits a refused/failed `output_dir` into `self.config` and `self._api_overrides` (causing contradictory `config.resolved.json` and repeated failed migrations), and releases `_print_log_lock` before `shutil.move()`, racing concurrent `pubrun.print()`. |
| BUG-08 | Low | Low (Functionality) | QA Engineer | `src/pubrun/roots.py::_is_auto_registration_enabled`: calls `bool(val)` on non-bool config values, coercing `"false"`, `"0"`, `"no"`, and `"off"` to `True`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/_bootstrap.py::is_mode_submodule_import_in_progress` (Remediation Risk: Low — Functionality):** Walk up to `range(64)` frames (matching `is_spec_probe_in_progress`), restrict inspection to `frame.f_globals.get("__name__") in ("importlib._bootstrap", "_frozen_importlib")` and `frame.f_code.co_name in ("_find_and_load", "_find_and_load_unlocked")`, and require `isinstance(local_name, str)` before checking `_MODE_SUBMODULES`.
2. **`src/pubrun/_bootstrap.py::ensure_mode_selected`, `src/pubrun/core.py::start`, & `src/pubrun/tracker.py::Run._bootstrap_engines` (Remediation Risk: Low — Functionality):** Add fail-safe `ensure_mode_selected(selected_by: str = "pubrun")` that lazily imports `resolve_import_mode()`, runs `select_mode(import_mode, selected_by, import_source)` when `not is_mode_selected()`, catches exceptions, and calls `mark_core_loaded()` in `finally:` without triggering auto-start. Call it in `core.start()` inside `_start_lock` before `run_cls(overrides=kwargs)` and at the top of `Run._bootstrap_engines()` before `self._write_lock_file()`.
3. **`src/pubrun/tracker.py::Run._finalize_state`, `Run.__init__`, `_after_fork_in_child`, `Run.stop`, `Run.to_manifest_dict`, & `src/pubrun/writer.py::ArtifactWriter.write_artifacts` (Remediation Risk: Medium — Functionality):** Split `_finalization_started`, `_finalization_thread_id`, and `_finalization_done = threading.Event()` from finalization completion (`_finalized`), initializing/setting them in `Run.__init__`, `_after_fork_in_child`, and ghost-mode rollback paths. Set `self._finalized = True` and `self._finalization_done.set()` in `finally:` at the end of `_finalize_state()`. Have secondary threads wait on `_finalization_done.wait(timeout=2.0 if in_sig else None)` (checking `in_signal_finalization()` via `sys.modules.get("pubrun.capture.signals")`), applying fatal-signal outcome classification if a signal-finalization wait times out. On same-thread re-entry while `in_signal_finalization()` is `True`, check `signal_capture.fatal_signal_name()` (upgrading `"running"`, `"unknown"`, or `"completed"` to `"interrupted"`), best-effort flush `console_interceptor.stdout_tee` / `stderr_tee` and call `event_stream.close()` in isolated `try/except Exception` blocks, and write emergency `manifest.json` without freezing `_frozen_timing_dict` or latching `_artifacts_written = True`. Guard `Run.stop()` outcome assignment with `not getattr(self, "_finalization_started", False)`.
4. **`src/pubrun/writer.py::_atomic_json_write` & `ArtifactWriter.write_artifacts` (Remediation Risk: Low — Functionality):** Change `except Exception:` in `_atomic_json_write` to `except BaseException:`. In `write_artifacts()`, compute `report_text = generate_report(manifest_data, methods_format)` before opening any file, then write `methods.{ext}` via a dedicated atomic text write (unique `.tmp` sibling in `out_dir`, flush, Windows `PermissionError` retry, `os.replace`, `except BaseException:` unlink; do not route through `_atomic_json_write`).
5. **`src/pubrun/core.py::annotate`, `phase.__enter__`, `phase.__exit__`, `phase._emit_profile_saved`, & `src/pubrun/writer.py::ArtifactWriter.write_artifacts` (Remediation Risk: Low — Functionality):** Guard `annotate()` and `phase.__enter__()` on `if not current_run or not getattr(current_run, "is_active", False):` before `_handle_inactive(...)`, emitting only when `event_stream is not None`, and guard `phase.__exit__()` and `phase._emit_profile_saved()` on `is_active` as well. Do NOT set `self.event_stream = None` on normal finalization in `Run._rollback_owned_hooks` (preserving `tests/test_capture_isolation.py` lines 694 and 752). In `ArtifactWriter.write_artifacts()`, after releasing `self._write_lock` and when `getattr(self.run, "_finalized", False)` is `True`, clear `tracker._active_run` under `finalization_lock(_run_lock, 2.0)` only if `tracker_mod._active_run is self.run`.
6. **`src/pubrun/core.py::_PubrunSubprocessNamespace.run`, `_PubrunSubprocessNamespace.Popen`, & `popen` (Remediation Risk: Low — Functionality):** Sample `was_paused = _spy_bypassed()` before entering `disable_spy()` in all three wrappers, storing `self._pubrun_paused` on `Popen` and closing over `was_paused` in `_PopenPipeProxy`, and skip `_append_manual_subprocess_record` on both success and exception paths when paused.
7. **`src/pubrun/core.py::_close_print_log_handle` & `src/pubrun/tracker.py::Run._merge_and_migrate` (Remediation Risk: Low — Functionality):** Add unlocked helper `_close_print_log_handle_locked(run)` shared by `_close_print_log_handle` and `Run._merge_and_migrate`. In `Run._merge_and_migrate`, close `event_stream` and suspend `console_interceptor` first, then hold `_get_print_log_lock(self)` across `_close_print_log_handle_locked(self)`, `mkdir`, `shutil.move()`, and updating `self.run_dir` / `self.output_base_dir` (keeping `register_root`, warning logs, and reopening outside `_print_log_lock`). On refused (`descendant`) or failed (`moved == False`) migration, restore `accumulated["core"]["output_dir"]` if originally present in `_api_overrides` (else delete it and clean empty `"core"`) and restore `merged["core"]["output_dir"]` to the prior `self.config["core"]["output_dir"]` while keeping other valid overrides from the same call.
8. **`src/pubrun/roots.py::_is_auto_registration_enabled` (Remediation Risk: Low — Functionality):** Parse `str` values using `_BOOL_FALSE` / `_BOOL_TRUE`, map `int` `0`/`1`, and fall through to `PUBRUN_REGISTER_ROOT` / default `True` for unrecognized strings or `None`.

## Deferred / out of scope (with reason)

None in this child IPD.

## Scope check

- Over-scope: none.
- Under-scope: none. All eight core/lifecycle/writer/roots findings have single-concern E-items, explicit concurrency/lock-order contracts, and behavioral regression tests. Sibling plans `7q60g8` (in Set `a1128-edge`, touching `src/pubrun/roots.py`) and `561xy8` (in Set `a1128-memres`, also changing `except Exception:` to `except BaseException:` in `_atomic_json_write`) are compatible and composable in either merge order.

## Required tests / validation

- Subprocess tests in `tests/test_import_modes.py` verifying:
  - `BUG-01`: unhashable local `name = {}` / `name = []` during `import pubrun`, user local `name = "pubrun.noauto"` not suppressing auto-start, and genuine `import pubrun.noauto` still deferring auto-start.
  - `BUG-03`: `importlib.util.find_spec("pubrun.tracker")` followed by `import pubrun; pubrun.start()` honoring `PUBRUN_IMPORT_MODE` (`nopatch`, `minimal`, `full`), `PUBRUN_RUN_MODE_OVERRIDE=nopatch`, and `[imports].mode = "nopatch"` in `.pubrun.toml` (verifying both `pubrun_imports` and `.pubrun.lock`), while `find_spec` alone still leaves `is_mode_selected() is False`.
- Behavioral tests in `tests/test_core_lifecycle_bugs.py` verifying:
  - `BUG-02`: concurrent `stop()`/`write_artifacts()` with a blocked hardware probe waiting on `_finalization_done` and writing a complete finalized manifest (never `outcome == "running"` or prematurely frozen timing); same-thread lethal-signal re-entry during `_finalize_state()` classifying `outcome == "interrupted"`, flushing console/events, not freezing partial timing, and not suppressing a subsequent full final manifest write if the process survives; and `Run.stop()` not overwriting `_outcome` while `_finalization_started` is `True`.
  - `BUG-04`: `annotate()`, `phase()`, `report()`, and `artifact()` on an active run with `[events].enabled = false` and `on_inactive_annotate = "error"` succeeding without error/warning; `phase.__exit__()` after mid-phase finalization skipping closed-stream emits; and `annotate()`/`phase()` after `atexit` `write_artifacts()` triggering `on_inactive_annotate = "error"` with `get_current_run() is None`.
  - `BUG-05`: `pubrun.subprocess.run`, `pubrun.subprocess.Popen`, and `pubrun.popen` inside `with pubrun.paused():` skipping recording on both success and exception paths (including `Popen` launched inside `paused()` and waited outside), and resuming recording afterward.
  - `BUG-06`: `_atomic_json_write` unlinking `.tmp` on `KeyboardInterrupt`; `generate_report` raising during `write_artifacts()` leaving no 0-byte `methods.md`/`methods.tex` or `.tmp` file while returning `True`.
  - `BUG-07`: refused (`descendant`) and failed (`shutil.move` error) `output_dir` migration preserving prior `core.output_dir` in `run.config`, `run._api_overrides` (including popping absent prior key so `.pubrun.toml` is not shadowed), and `config.resolved.json` while keeping other valid overrides and avoiding retry on subsequent `start(...)`; and concurrent `pubrun.print()` during migration not reopening `stdout.log` in the old directory mid-move and not deadlocking on `_print_log_lock`.
  - `BUG-08`: `register_root(..., source="auto", config={"registry": {"enabled": ...}})` with ephemeral filtering bypassed verifying `"true"` registers (positive control), `"false"` / `"0"` / `"no"` / `"off"` do not register, and `"maybe"` falls through to `PUBRUN_REGISTER_ROOT` / default `True`.
- Validation command: `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_import_modes.py tests/test_tracker.py tests/test_writer.py tests/test_roots.py tests/test_pause_resume.py tests/test_capture_isolation.py tests/test_api.py tests/test_explicit_api.py tests/test_signals.py --no-cov -p randomly` plus `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

N/A — all eight changes restore already-documented runtime contracts (`docs/api.md`, `docs/architecture.md`, `docs/configuration.md`, `docs/functional_spec.md`) without altering public CLI flags, config keys, or manifest schema.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste `git diff src/pubrun/_bootstrap.py` for `is_mode_submodule_import_in_progress` and `python -m pytest tests/test_import_modes.py -v --no-cov -p randomly` output (exit code `0`) showing passing subprocess tests for unhashable local `name`, user local `name = "pubrun.noauto"`, and real `import pubrun.noauto`.
  - Observed evidence:
    - `git diff src/pubrun/_bootstrap.py` (`is_mode_submodule_import_in_progress`): walks `for _ in range(64):`, filters `frame.f_globals.get("__name__") in ("importlib._bootstrap", "_frozen_importlib")` and `frame.f_code.co_name in ("_find_and_load", "_find_and_load_unlocked")`, and checks `isinstance(local_name, str) and local_name in _MODE_SUBMODULES`.
    - `python3 -m pytest tests/test_import_modes.py -v --no-cov -p randomly` (exit code `0`, seed `2108885552`):
      ```text
      tests/test_import_modes.py::TestBootstrapFrameFilteringAndSpecProbeModeSelection::test_import_pubrun_with_unhashable_local_name_succeeds[['pubrun.noauto']] PASSED
      tests/test_import_modes.py::TestBootstrapFrameFilteringAndSpecProbeModeSelection::test_import_pubrun_with_unhashable_local_name_succeeds[{'k': 'v'}] PASSED
      tests/test_import_modes.py::TestBootstrapFrameFilteringAndSpecProbeModeSelection::test_import_pubrun_with_user_local_name_pubrun_noauto_does_not_suppress_autostart PASSED
      tests/test_import_modes.py::TestBootstrapFrameFilteringAndSpecProbeModeSelection::test_genuine_import_pubrun_noauto_still_defers_root_boot PASSED
      ============================= 125 passed in 33.36s =============================
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste `git diff src/pubrun/_bootstrap.py src/pubrun/core.py src/pubrun/tracker.py` for `ensure_mode_selected` wiring and `python -m pytest tests/test_import_modes.py -v --no-cov -p randomly` output (exit code `0`) showing passing subprocess tests for `find_spec("pubrun.tracker")` before `import pubrun; pubrun.start()` with `PUBRUN_IMPORT_MODE` (`nopatch`, `minimal`, `full`), `PUBRUN_RUN_MODE_OVERRIDE=nopatch`, and `[imports].mode = "nopatch"` (including `.pubrun.lock` mode metadata and `find_spec` alone leaving `is_mode_selected() is False`).
  - Observed evidence:
    - `git diff src/pubrun/_bootstrap.py src/pubrun/core.py src/pubrun/tracker.py`: added fail-safe `ensure_mode_selected(selected_by: str = "pubrun")` calling `resolve_import_mode()` and `select_mode(...)` when `not is_mode_selected()` and `mark_core_loaded()` in `finally:`; invoked inside `_start_lock` before `run_cls(overrides=kwargs)` in `core.start()` and at the top of `Run._bootstrap_engines()` before `self._write_lock_file()`.
    - `python3 -m pytest tests/test_import_modes.py -v --no-cov -p randomly` (exit code `0`, seed `2108885552`):
      ```text
      tests/test_import_modes.py::TestBootstrapFrameFilteringAndSpecProbeModeSelection::test_find_spec_before_start_honors_pubrun_import_mode_env[nopatch] PASSED
      tests/test_import_modes.py::TestBootstrapFrameFilteringAndSpecProbeModeSelection::test_find_spec_before_start_honors_pubrun_import_mode_env[minimal] PASSED
      tests/test_import_modes.py::TestBootstrapFrameFilteringAndSpecProbeModeSelection::test_find_spec_before_start_honors_pubrun_import_mode_env[full] PASSED
      tests/test_import_modes.py::TestBootstrapFrameFilteringAndSpecProbeModeSelection::test_find_spec_before_start_honors_run_mode_override_env PASSED
      tests/test_import_modes.py::TestBootstrapFrameFilteringAndSpecProbeModeSelection::test_find_spec_before_start_honors_toml_imports_mode PASSED
      ============================= 125 passed in 33.36s =============================
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste `git diff src/pubrun/tracker.py src/pubrun/writer.py` for `_finalization_started` / `_finalization_done` / signal re-entry / conditional `_artifacts_written` and `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_tracker.py tests/test_signals.py -v --no-cov -p randomly` output (exit code `0`) showing passing behavioral tests for the concurrent finalization barrier, same-thread signal re-entry outcome classification and non-frozen timing, surviving-process full rewrite, and `Run.stop()` outcome protection.
  - Observed evidence:
    - `git diff src/pubrun/tracker.py src/pubrun/writer.py`: added `_finalization_started`, `_finalization_thread_id`, `_finalization_done` in `Run.__init__`, `_after_fork_in_child`, and ghost-mode rollbacks; split claiming `_finalization_started` from setting `_finalized = True` and `_finalization_done.set()` in `finally:`; added secondary-thread barrier wait and same-thread signal re-entry outcome classification (`_classify_emergency_signal_outcome`) with best-effort console flush / `event_stream.close()`; guarded `Run.stop()` outcome assignment with `not getattr(self, "_finalization_started", False)`; gated `self._artifacts_written = True` on `getattr(self.run, "_finalized", False)`.
    - `python3 -m pytest tests/test_core_lifecycle_bugs.py tests/test_tracker.py tests/test_signals.py -v --no-cov -p randomly` (exit code `0`, seed `182440988`):
      ```text
      tests/test_core_lifecycle_bugs.py::TestFinalizationSynchronizationAndSignalReentry::test_concurrent_write_artifacts_waits_for_finalization_done PASSED
      tests/test_core_lifecycle_bugs.py::TestFinalizationSynchronizationAndSignalReentry::test_same_thread_signal_reentry_classifies_interrupted_and_allows_surviving_full_write PASSED
      tests/test_core_lifecycle_bugs.py::TestFinalizationSynchronizationAndSignalReentry::test_stop_does_not_overwrite_outcome_while_finalization_started PASSED
      tests/test_core_lifecycle_bugs.py::TestFinalizationSynchronizationAndSignalReentry::test_signal_wait_timeout_classifies_fatal_signal_outcome PASSED
      ============================= 149 passed in 35.75s =============================
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste `git diff src/pubrun/writer.py` for `_atomic_json_write` `BaseException` cleanup and atomic `methods.{ext}` writing, plus `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_writer.py -v --no-cov -p randomly` output (exit code `0`) showing passing tests for `_atomic_json_write` `KeyboardInterrupt` cleanup, no 0-byte `methods.*` or `.tmp` file on `generate_report` failure, and existing `_atomic_json_write` spy assertions remaining green.
  - Observed evidence:
    - `git diff src/pubrun/writer.py`: changed `_atomic_json_write` cleanup to `except BaseException:`, added dedicated `_atomic_text_write(path, text)` (unique `.tmp` sibling, flush, Windows `PermissionError` retry, `os.replace`, `except BaseException:` unlink), and called `report_text = generate_report(manifest_data, methods_format)` before `_atomic_text_write(methods_path, report_text)`.
    - `python3 -m pytest tests/test_core_lifecycle_bugs.py tests/test_writer.py -v --no-cov -p randomly` (exit code `0`, seed `627779667`):
      ```text
      tests/test_writer.py::test_finalize_durability_upgrades_unchanged_config_in_place PASSED [ 10%]
      tests/test_writer.py::test_write_artifacts_idempotency_skips_rewrites_after_finalization PASSED [  2%]
      tests/test_core_lifecycle_bugs.py::TestAtomicWriterAndMethodsCleanup::test_atomic_json_write_unlinks_tmp_on_keyboard_interrupt PASSED
      tests/test_core_lifecycle_bugs.py::TestAtomicWriterAndMethodsCleanup::test_generate_report_failure_leaves_no_zero_byte_or_tmp_methods_file[markdown-md] PASSED
      tests/test_core_lifecycle_bugs.py::TestAtomicWriterAndMethodsCleanup::test_generate_report_failure_leaves_no_zero_byte_or_tmp_methods_file[latex-tex] PASSED
      ============================= 98 passed in 17.62s ==============================
      ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste `git diff src/pubrun/core.py src/pubrun/writer.py` for `annotate`/`phase` `is_active` guards and post-`_write_lock` `_active_run` clearing, plus `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_capture_isolation.py tests/test_api.py tests/test_explicit_api.py -v --no-cov -p randomly` output (exit code `0`) showing passing tests for `annotate()`/`phase()`/`report()`/`artifact()` with `events.enabled = False` and `on_inactive_annotate = "error"`, post-`atexit` `on_inactive_annotate = "error"`, and `tests/test_capture_isolation.py` remaining green.
  - Observed evidence:
    - `git diff src/pubrun/core.py src/pubrun/writer.py`: updated `annotate()`, `phase.__enter__()`, `phase.__exit__()`, and `phase._emit_profile_saved()` to check `is_active` before calling `_handle_inactive` or emitting to `event_stream`; preserved `self.event_stream` on normal finalization in `Run._rollback_owned_hooks`; added `ArtifactWriter._clear_active_run_if_finalized()` in `write_artifacts()` `finally:` after releasing `_write_lock`.
    - `python3 -m pytest tests/test_core_lifecycle_bugs.py tests/test_capture_isolation.py tests/test_api.py tests/test_explicit_api.py -v --no-cov -p randomly` (exit code `0`, seed `2932113960`):
      ```text
      tests/test_core_lifecycle_bugs.py::TestActiveRunAnnotatePhaseAndAtexitClear::test_annotate_phase_report_artifact_succeed_with_events_disabled_and_error_policy PASSED
      tests/test_core_lifecycle_bugs.py::TestActiveRunAnnotatePhaseAndAtexitClear::test_phase_exit_after_mid_phase_finalization_skips_closed_stream PASSED
      tests/test_core_lifecycle_bugs.py::TestActiveRunAnnotatePhaseAndAtexitClear::test_annotate_and_phase_after_atexit_write_artifacts_trigger_inactive_policy PASSED
      tests/test_capture_isolation.py::test_independent_finalization_survives_multiple_cleanup_failures PASSED [ 87%]
      tests/test_capture_isolation.py::test_uninstall_failure_still_cleans_later_engines PASSED [ 82%]
      ============================= 193 passed in 50.23s =============================
      ```
  - Result: pass

- [x] V-06 validates E-06
  - Required evidence: Paste `git diff src/pubrun/core.py` for `_spy_bypassed()` checks in `_PubrunSubprocessNamespace.run`, `Popen`, and `popen`, plus `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_pause_resume.py -v --no-cov -p randomly` output (exit code `0`) showing passing tests for success and exception paths inside `pubrun.paused()`, `Popen` launched inside `paused()` and waited outside, and resumed recording afterward.
  - Observed evidence:
    - `git diff src/pubrun/core.py`: sampled `was_paused = _spy_bypassed()` before `with disable_spy():` in `_PubrunSubprocessNamespace.run`, `Popen.__init__` (`self._pubrun_paused = was_paused`), and `popen` (closed over in `_PopenPipeProxy.close`), skipping `_append_manual_subprocess_record` on both normal completion and exception paths when paused at launch time.
    - `python3 -m pytest tests/test_core_lifecycle_bugs.py tests/test_pause_resume.py -v --no-cov -p randomly` (exit code `0`, seed `1535924044`):
      ```text
      tests/test_core_lifecycle_bugs.py::TestPausedManualSubprocessWrappers::test_paused_skips_manual_subprocess_wrappers_on_success_and_error PASSED
      ============================= 106 passed in 19.94s =============================
      ```
  - Result: pass

- [x] V-07 validates E-07
  - Required evidence: Paste `git diff src/pubrun/core.py src/pubrun/tracker.py` for `_close_print_log_handle_locked` and `Run._merge_and_migrate` rollback + locking, plus `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_tracker.py -v --no-cov -p randomly` output (exit code `0`) showing passing tests for refused (`descendant`) and failed migration rollback (both with and without prior `_api_overrides` `output_dir`, preserving sibling overrides, no retry on subsequent `start()`), and deadlock-free concurrent `pubrun.print()` during migration.
  - Observed evidence:
    - `git diff src/pubrun/core.py src/pubrun/tracker.py`: extracted `_close_print_log_handle_locked(run)` shared by `_close_print_log_handle(run)` and `Run._merge_and_migrate`; snapshotted prior `_api_overrides` / `self.config` `output_dir` before merging and restored both on `descendant` refusal or `moved == False` while preserving sibling overrides; held `_get_print_log_lock(self)` across `_close_print_log_handle_locked(self)`, `mkdir`, `shutil.move`, and `self.run_dir` / `self.output_base_dir` update with `register_root`, warning logs, and reopening outside `_print_log_lock`.
    - `python3 -m pytest tests/test_core_lifecycle_bugs.py tests/test_tracker.py -v --no-cov -p randomly` (exit code `0`, seed `2403904179`):
      ```text
      tests/test_core_lifecycle_bugs.py::TestMigrationRollbackAndPrintLogLock::test_refused_descendant_migration_rolls_back_without_prior_api_override PASSED [ 26%]
      tests/test_core_lifecycle_bugs.py::TestMigrationRollbackAndPrintLogLock::test_concurrent_pubrun_print_during_migration_no_old_dir_reopen_or_deadlock PASSED [ 27%]
      tests/test_core_lifecycle_bugs.py::TestMigrationRollbackAndPrintLogLock::test_failed_migration_rolls_back_prior_api_override_and_skips_retry PASSED [ 28%]
      ============================= 107 passed in 21.13s =============================
      ```
  - Result: pass

- [x] V-08 validates E-08
  - Required evidence: Paste `git diff src/pubrun/roots.py` for `_is_auto_registration_enabled`, plus `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_roots.py -v --no-cov -p randomly` output (exit code `0`) showing passing tests with a positive control (`"true"` registers when ephemeral filtering is bypassed), `"false"` / `"0"` / `"no"` / `"off"` disabled, and `"maybe"` falling through.
  - Observed evidence:
    - `git diff src/pubrun/roots.py`: updated `_is_auto_registration_enabled` to parse `str` via `_BOOL_FALSE` / `_BOOL_TRUE` after `.strip().lower()`, map `int` `0`/`1`, and fall through to `PUBRUN_REGISTER_ROOT` / default `True` for unrecognized strings or `None`.
    - `python3 -m pytest tests/test_core_lifecycle_bugs.py tests/test_roots.py -v --no-cov -p randomly` (exit code `0`, seed `2134130542`):
      ```text
      tests/test_core_lifecycle_bugs.py::TestRootsBooleanStringParsing::test_register_root_auto_config_boolean_strings_and_fallthrough PASSED [  1%]
      ============================= 97 passed in 31.04s ==============================
      ```
  - Result: pass

- [x] V-09 validates E-09
  - Required evidence: Paste full summary output (exit code `0`) of `python -m pytest tests/test_core_lifecycle_bugs.py tests/test_import_modes.py tests/test_tracker.py tests/test_writer.py tests/test_roots.py tests/test_pause_resume.py tests/test_capture_isolation.py tests/test_api.py tests/test_explicit_api.py tests/test_signals.py --no-cov -p randomly` and full output (exit code `0`, `Success: no issues found`) of `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Observed evidence:
    - `python3 -m pytest tests/test_core_lifecycle_bugs.py tests/test_import_modes.py tests/test_tracker.py tests/test_writer.py tests/test_roots.py tests/test_pause_resume.py tests/test_capture_isolation.py tests/test_api.py tests/test_explicit_api.py tests/test_signals.py -v --no-cov -p randomly` (exit code `0`, seed `3878579002`):
      ```text
      ======================== 420 passed in 92.43s (0:01:32) ========================
      ```
    - `mypy && mypy --platform win32 && mypy --platform darwin` (exit code `0`):
      ```text
      Success: no issues found in 92 source files
      Success: no issues found in 92 source files
      Success: no issues found in 92 source files
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: Nine single-concern E-items (eight bug fixes plus one subsystem validation pass) across five task groups and seven tightly coupled core/lifecycle/writer/roots Scope-Paths in child IPD `t2hiym` (Order 01 of Set `a1128-bugs`); splitting further into separate child IPDs would fragment Set `a1128-bugs` without reducing file contention or review surface.

Human approval (`- Status: approved`) and resolution of all blocking open questions are required before executing this plan. Stay within the declared `- Scope-Paths:` fence (any out-of-scope edit must be justified via `--scope-reason` and any unmodified declared path via `--scope-ack`), commit only changed paths through `aw commit <plan> -- <paths>`, and never push without an explicit human directive. You MUST paste the actual runner output for every `V-*` item (never claim tests passed without running them). After every `E-*` is `performed` and every `V-*` is `pass`, complete the lifecycle transition to `.aw/records/plans/executed/` via `aw ipd finalize` when executing directly (or leave finalization to the runner when executing in an automated lane).
