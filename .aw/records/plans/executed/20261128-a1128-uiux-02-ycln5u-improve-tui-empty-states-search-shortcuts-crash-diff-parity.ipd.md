# IPD: Improve TUI empty states, search shortcuts, crash/diff parity, and config provenance

- Date: 2026-11-28
- Kind: child
- Concern: ui-ux
- Scope: TUI empty states, keyboard navigation, CLI parity, config provenance, and safe rendering (`src/pubrun/tui/`)
- Scope-Paths: src/pubrun/tui/widgets/sidebar.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/diff.py, src/pubrun/tui/widgets/config.py, src/pubrun/tui/widgets/resources.py, src/pubrun/tui/widgets/actions.py, tests/test_tui_widgets.py
- Scope-Exceeded: tests/test_tui_bugs.py (Update zero-match sidebar search assertion added by sibling 9y3v5i to match ycln5u E-01 contextual message)
- Item-Dependencies: executed:dri5dn
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: medium
- Set: a1128-uiux
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: ycln5u

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: ycln5u verified (set a1128-uiux, attempt 1). [Scope reconciliation - out-of-scope tests/test_tui_bugs.py: Update zero-match sidebar search assertion added by sibling 9y3v5i to match ycln5u E-01 contextual message]
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-005, PR-006, PR-007, PR-008, PR-009
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004
- 2026-11-28 /assess ui-ux (Antigravity): assessed; proposed 5 changes (`UX-05` through `UX-09`).

## Goal

Eliminate blank and ambiguous terminal user interface (TUI) empty states, add `Escape` and `Enter` keyboard navigation to search inputs, bring TUI run details and diff views into parity with command-line interface (CLI) crash diagnostics and regression deltas, surface active environment-variable overrides in `ConfigPanel`, and make resource rendering markup-safe with visible loading feedback.

```mermaid
flowchart LR
    S["RunsSidebar search"] -->|Enter| T["Focus #runs-tree and select match"]
    S -->|Escape| C["Clear query or return focus to #runs-tree"]
    T --> D["RunDetailsView: crash banner + package/subprocess empty states"]
    T --> F["DiffView: manifest diff + regression deltas + wrap toggle"]
    T --> R["RunResourcesView: markup-safe Text updates"]
    Cfg["ConfigPanel"] --> Prov["resolve_config_with_provenance: env override banner"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Sibling overlap rule (applies to E-01, E-02, E-04): sibling plan `499yzi` (Set `a1128-sdoc`, Order 03) E-03 adds `#pkg-empty-state` and `#sub-empty-state` in `src/pubrun/tui/widgets/details.py` and edits `src/pubrun/tui/widgets/config.py` and `src/pubrun/tui/widgets/actions.py`; siblings `yr2aww` and `9y3v5i` harden markup escaping in `config.py`, `details.py`, and `actions.py`. Before editing any widget, read the current code; if `#pkg-empty-state`/`#sub-empty-state` or markup escaping already exist, reuse them rather than adding duplicates, and add only what is missing.

### Task group 1: Empty states and search keyboard navigation (`UX-05`, `UX-06`)

- [x] E-01 Distinguish zero-match search states from empty-disk states and add `Escape`/`Enter` keyboard flows to `#runs-search` and `#pkg-search` in `src/pubrun/tui/widgets/sidebar.py` and `src/pubrun/tui/widgets/details.py`.
  - Depends on: none
  - Expected outcome: `RunsSidebar._render_tree` keeps `"No runs found"` when `self.all_runs` is empty (preserving `tests/test_tui_widgets.py`) and shows `Text(f"No runs match '{filter_text.strip()}' (Esc to clear)", style="dim italic")` when runs exist on disk; pressing `Escape` in `#runs-search` clears a non-empty query or focuses `#runs-tree` when empty; pressing `Enter` (`Input.Submitted`) in `#runs-search` focuses `#runs-tree`, moves the cursor to the first run node (`data.get("type") == "run"`), and calls `tree.select_node(first_node)` so `PubrunTUIApp.on_tree_node_selected` loads that run; and `RunDetailsView` shows `#pkg-empty-state` and `#sub-empty-state` (hidden on `on_mount`, `show_onboarding`, and lock-only runs with no dict manifest; passing dynamic search strings via `rich.text.Text(...)` so brackets never trigger markup parsing; keeping `DataTable.row_count == 0`) for empty packages, zero package search matches, and zero subprocesses plus `Escape` handling on `#pkg-search` (clear query if non-empty, else focus `#packages-table`). Keep any new `textual` (`Key`) or `rich` (`Text`) imports inside `details.py`'s existing `try`/`except ImportError:` block so `details.py` stays importable in the `no-tui` Continuous Integration (CI) job.
  - Execution state: performed

### Task group 2: TUI crash-diagnostics and diff regression-delta parity (`UX-07`)

- [x] E-02 Surface compact crash root-cause diagnostics for failed, crashed, interrupted, or broken-pipe runs in `RunDetailsView.update_general_pane` (`src/pubrun/tui/widgets/details.py`).
  - Depends on: E-01
  - Expected outcome: Import `STATUS_FAILED`, `STATUS_CRASHED`, `STATUS_INTERRUPTED`, and `STATUS_BROKEN_PIPE` from `pubrun.status` in `details.py`. Selecting a run whose status is in those four states renders a `=== CRASH DIAGNOSIS ===` block using `pubrun.report.crash_diag.diagnose_run()` and `format_crash_banner(..., run_ref=r.run_id or r.run_dir.name, use_color=False)` with every line passed through `_escape_markup`, while completed and running runs omit the block.
  - Execution state: performed

- [x] E-03 Render regression deltas (`phase_timing`, `data_files`, `contention`) and add a `Wrap: ON/OFF` toggle button in `DiffView` (`src/pubrun/tui/widgets/diff.py`).
  - Depends on: none
  - Expected outcome: `DiffView.run_difference()` calls `build_regression_deltas(..., include_git_diff=False)` and passes `extensions` to `DiffView.render_diff_report(diff_report, warnings=..., extensions=None)` (keeping `extensions` optional for backward compatibility with existing callers). `render_diff_report()` renders active `phase_timing`, `data_files`, and `contention` sections (`has_changes is True`) and suppresses `"No differences detected between the selected runs."` when any active delta section was rendered. `#btn-toggle-diff-wrap` (initialized `"Wrap: OFF"` matching `#diff-output-area.wrap = False`) toggles `#diff-output-area.wrap`, updates its label to `"Wrap: ON"` / `"Wrap: OFF"`, and re-renders the cached diff report if present; `#btn-clear-diff` clears both the `RichLog` and the cached report so toggling wrap after clearing does not resurrect stale output.
  - Execution state: performed

### Task group 3: Config provenance, markup-safe resources, and non-blocking loading feedback (`UX-08`, `UX-09`)

- [x] E-04 Surface active environment-variable overrides in `ConfigPanel` (`src/pubrun/tui/widgets/config.py`), wrap plain-text updates in `rich.text.Text` inside `RunResourcesView` (`src/pubrun/tui/widgets/resources.py`), and defer heavy diff/prune execution past the loading paint via `self.call_after_refresh(...)` in `src/pubrun/tui/widgets/diff.py` and `src/pubrun/tui/widgets/actions.py`.
  - Depends on: E-03
  - Expected outcome: `ConfigPanel.load_settings()` calls `resolve_config_with_provenance()` to record `"env"`-layer overrides (notably `core.output_dir` via `PUBRUN_OUTPUT_DIR`, plus active `PUBRUN_IMPORT_MODE` if set in `os.environ`) and initial loaded field values, renders a markup-safe `Text(...)` `#cfg-env-notice` banner when any override is active (hidden when none), and `save_settings()` omits overwriting an env-overridden key in `.pubrun.toml` unless the user actually modified that field from its loaded value (preserving explicit-edit behavior in `tests/test_tui_widgets.py`). `RunResourcesView.display_run()` and `clear()` wrap all plain-text `Static.update()` calls in `rich.text.Text(...)` so brackets never trigger markup parsing. `DiffView.run_difference()` and `ActionsPanel.run_bulk_prune()` write their loading line and schedule the compute step on the main event loop via `self.call_after_refresh(...)` (never `run_worker(..., thread=True)`, because `run_bulk_prune` uses process-global `contextlib.redirect_stdout`/`redirect_stderr` and existing tests rely on deterministic `pilot.pause()` completion), snapshotting inputs at call time and guarding callbacks with `self.is_mounted` and a monotonic request counter while keeping `"Computing semantic difference..."` as line 0 on error.
  - Execution state: performed

### Task group 4: Behavioral regression tests

- [x] E-05 Add behavioral regression tests in `tests/test_tui_widgets.py` covering contextual empty states, `Escape`/`Enter` search navigation, TUI crash-diagnosis display, TUI diff regression deltas and wrap toggle (including clear-then-toggle), `ConfigPanel` env-override banner/preservation, markup-safe `RunResourcesView`, and deferred loading paint in `DiffView`/`ActionsPanel`, then run the TUI and dependent test suites plus three-platform `mypy`.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py tests/test_package_lifecycle.py tests/test_timing_consumers.py -v -p randomly`, a `no-tui` import check for `pubrun.tui.widgets.details`, and `mypy`, `mypy --platform win32`, and `mypy --platform darwin` all pass with zero failures or errors, confirming `dri5dn` layout and modal guarantees remain intact alongside all new tests.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `pubrun.report.crash_diag` and `pubrun.analysis.regression` are CLI/report/TUI-only standard-library modules; importing them inside TUI widgets never touches the `import pubrun` host path.
- `src/pubrun/tui/widgets/details.py` guards all `textual` and `rich` imports inside a top-level `try`/`except ImportError:` block so pure helper tests stay importable in the `no-tui` CI job (`.github/workflows/ci.yml`).
- `ConfigPanel` already uses `pubrun.config.load_local_config` and `resolve_config`; `resolve_config_with_provenance` lives in the same module (`src/pubrun/config.py`) and places `PUBRUN_OUTPUT_DIR` (`core.output_dir`) and other env overrides in layer `"env"`.
- All TUI widgets must escape untrusted or plain-text strings (via `rich.text.Text` or `_escape_markup`) before calling `Static.update()`.
- CI runs `pytest tests/ -v -p randomly` and three-platform type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Evidence |
|---|---|---|---|---|
| UX-05 | Medium | Low (Usability) | Novice, UI/UX engineer | `RunsSidebar._render_tree` (`src/pubrun/tui/widgets/sidebar.py`) renders `"No runs found"` when a search query matches 0 of N runs (verified live: `['No runs found']`). `RunDetailsView.update_packages_pane` and `update_subprocesses_pane` (`src/pubrun/tui/widgets/details.py`) leave `#packages-table` and `#subprocesses-table` completely blank when 0 rows exist (`Packages rows: 0 Subproc rows: 0`). |
| UX-06 | Medium | Low (Usability) | Power user, UI/UX engineer | `PubrunTUIApp.action_focus_search` (`src/pubrun/tui/app.py`) focuses `#runs-search`, but `RunsSidebar` (`src/pubrun/tui/widgets/sidebar.py`) handles only `on_input_changed`. Pressing `Escape` does not clear or exit search, trapping single-key shortcuts (`1`-`6`, `r`, `?`), and pressing `Enter` does not jump to results. `#pkg-search` in `RunDetailsView` similarly lacks `Escape` handling. |
| UX-07 | Medium | Low (Usability) | UI/UX engineer, Stakeholder | Live verification on a failed run with CUDA OOM in `stderr.log` showed `Has CRASH in TUI details: False`, whereas `pubrun show` (`src/pubrun/report/diagnostics.py`, `print_report`) renders the compact `[CRASH ]` banner. In `src/pubrun/tui/widgets/diff.py`, `DiffView.run_difference` calls `compare_manifests()` only, omitting `build_regression_deltas()` (phase timing, data files, contention) and offering no `Wrap` toggle on `#diff-output-area`. |
| UX-08 | Low | Low (Usability) | UI/UX engineer | `ConfigPanel.load_settings` and `save_settings` (`src/pubrun/tui/widgets/config.py`) load `resolve_config()` without showing `env`-layer overrides and write all 5 sections into `.pubrun.toml` on save, silently baking active `PUBRUN_*` env values into project config without notifying the user. |
| UX-09 | Low | Low (Usability) | UI/UX engineer | `RunResourcesView.display_run` (`src/pubrun/tui/widgets/resources.py`) passes raw strings to `Static.update()` (which parses Textual markup). `DiffView.run_difference` (`src/pubrun/tui/widgets/diff.py`) and `ActionsPanel.run_bulk_prune` (`src/pubrun/tui/widgets/actions.py`) write a loading line synchronously right before blocking work and `output.clear()`, preventing the loading message from ever painting. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/tui/widgets/sidebar.py` and `src/pubrun/tui/widgets/details.py` (`UX-05`, `UX-06`):**
   - In `RunsSidebar._render_tree`, keep `"No runs found"` when `self.all_runs` is empty, and when `self.all_runs` is non-empty and `filtered_runs` is empty, add a leaf `Text(f"No runs match '{filter_text.strip()}' (Esc to clear)", style="dim italic")`.
   - In `RunsSidebar`, handle `Key` (`escape`) when `#runs-search` is focused: stop the event, clear `#runs-search` if non-empty, else focus `#runs-tree`; handle `Input.Submitted` on `#runs-search` to focus `#runs-tree`, find the first run leaf (`data.get("type") == "run"`), and call `tree.move_cursor(first_node)` and `tree.select_node(first_node)`.
   - In `RunDetailsView`, keep any added `textual` (`Key`) / `rich` (`Text`) imports inside the existing `try`/`except ImportError:` block; add (or reuse if `499yzi` landed first) `#pkg-empty-state` and `#sub-empty-state` `Static` banners (hidden on `on_mount`, `show_onboarding`, and lock-only runs; passing search queries as `Text(...)`) above empty `#packages-table` and `#subprocesses-table` while keeping `DataTable.row_count == 0`; add `Escape` handling on `#pkg-search` to clear a non-empty query or focus `#packages-table` when empty.
   - Remediation Risk: Low.
2. **`src/pubrun/tui/widgets/details.py` (`UX-07` part 1):**
   - Import `STATUS_FAILED`, `STATUS_CRASHED`, `STATUS_INTERRUPTED`, and `STATUS_BROKEN_PIPE` from `pubrun.status`. In `RunDetailsView.update_general_pane()`, for runs whose status is in that tuple, invoke `pubrun.report.crash_diag.diagnose_run(r.run_dir, manifest=manifest, lock_data=r.lock_data, run_status=r.status)` inside a defensive `try/except`, and when `diag.get("applicable")` is true render a `=== CRASH DIAGNOSIS ===` section using `format_crash_banner(diag, run_ref=r.run_id or r.run_dir.name, use_color=False)` with every line escaped via `_escape_markup`.
   - Remediation Risk: Low.
3. **`src/pubrun/tui/widgets/diff.py` (`UX-07` part 2):**
   - In `DiffView.run_difference()`, call `build_regression_deltas(manifest_a, manifest_b, run_dir_a=Path(str(run_dir_a)), run_dir_b=Path(str(run_dir_b)), include_git_diff=False)` and pass `extensions` into `render_diff_report(diff_report, warnings=warnings, extensions=extensions)` (with default `extensions: Optional[Dict[str, Any]] = None`).
   - Render active `phase_timing`, `data_files`, and `contention` sections (`has_changes is True`) clearly in `DiffView.render_diff_report()` using Rich `Text` styling consistent with the existing added/removed/modified palette, and suppress `"No differences detected between the selected runs."` when any active delta section was rendered.
   - Cache the latest rendered diff report/warnings/extensions, clear that cache on `#btn-clear-diff`, and add `#btn-toggle-diff-wrap` (initialized `"Wrap: OFF"` matching `#diff-output-area.wrap = False`) in `#diff-actions-row` that toggles `#diff-output-area.wrap`, updates its label, and re-renders if a cached report is present.
   - Remediation Risk: Low.
4. **`src/pubrun/tui/widgets/config.py`, `src/pubrun/tui/widgets/resources.py`, `src/pubrun/tui/widgets/diff.py`, and `src/pubrun/tui/widgets/actions.py` (`UX-08`, `UX-09`):**
   - In `ConfigPanel.load_settings()`, call `resolve_config_with_provenance()` and record which form fields come from the `"env"` layer (notably `core.output_dir` via `PUBRUN_OUTPUT_DIR`, plus active `PUBRUN_IMPORT_MODE` in `os.environ` if set) along with their initial loaded values. Show a concise markup-safe `Text(...)` `#cfg-env-notice` `Static` banner when any override is active (hidden when none), and in `save_settings()` omit writing an env-overridden key into `.pubrun.toml` unless the user actually modified that field from its loaded value.
   - In `RunResourcesView.display_run()` and `clear()`, import `rich.text.Text` and wrap all plain-text messages passed to `Static.update()` in `Text(...)`.
   - In `DiffView.run_difference()` and `ActionsPanel.run_bulk_prune()`, schedule the compute step on the main event loop via `self.call_after_refresh(...)` (do NOT use `run_worker(..., thread=True)`, which races with `contextlib.redirect_stdout`/`redirect_stderr` in `run_bulk_prune` and breaks `pilot.pause()` tests), snapshotting inputs at call time and guarding with `self.is_mounted` plus a monotonic request counter so `"Computing semantic difference..."` and `"Scanning runs for pruning..."` paint before disk I/O runs and `tests/test_tui_widgets.py:910` stays passing.
   - Remediation Risk: Low.

## Deferred / out of scope (with reason)

- Multi-root TUI switcher and interactive bundle wizard (`UX-17`) remain deferred at Set level (`6ypa0q`).
  - Carrier: 6ypa0q

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Run `python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py tests/test_package_lifecycle.py tests/test_timing_consumers.py -v -p randomly` and paste actual output.
- Verify `pubrun.tui.widgets.details` remains importable when `textual` and `rich` are blocked (`no-tui` CI safety).
- Run `mypy`, `mypy --platform win32`, and `mypy --platform darwin` and paste actual output.

## Spec / documentation sync

N/A for external docs: TUI improvements align with existing CLI crash diagnostics, diff regression deltas, and config provenance documented in `docs/cli.md` and `docs/configuration.md`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [x] V-01 validates E-01
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py tests/test_package_lifecycle.py tests/test_timing_consumers.py -v -p randomly -k "empty or search or package or subprocess"` proving zero-match sidebar search distinguishes active filter from empty disk (while empty disk still renders `"No runs found"`), `Escape`/`Enter` work on `#runs-search` (selecting the first run via `Tree.NodeSelected`) and `Escape` works on `#pkg-search`, and `#pkg-empty-state`/`#sub-empty-state` display markup-safe contextual messages while keeping `row_count == 0`, plus a subprocess check confirming `import pubrun.tui.widgets.details` succeeds when `textual` and `rich` are blocked.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_tui_widgets.py tests/test_package_lifecycle.py tests/test_timing_consumers.py -v -p randomly -k "empty or search or package or subprocess"
    Using --randomly-seed=104572333
    collected 151 items / 130 deselected / 21 selected
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_sidebar_empty_disk_vs_zero_match_search_escape_and_enter_navigation PASSED [ 71%]
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_details_package_search_escape_and_empty_states PASSED [ 76%]
    tests/test_tui_widgets.py::TestRunsSidebar::test_search_filters_by_script_and_run_id_case_insensitively PASSED [ 80%]
    tests/test_tui_widgets.py::TestRunsSidebar::test_rapid_search_typing_debounces_to_single_tree_rebuild_and_load_runs_cancels_timer PASSED [ 85%]
    tests/test_tui_widgets.py::TestHydrationSidebarLazyAndKeybindings::test_hpc_meta_ref_hydration_once_dirty_none_pkg_search_and_actions_under_keep_manifest_false PASSED [ 90%]
    tests/test_tui_widgets.py::TestHydrationSidebarLazyAndKeybindings::test_in_memory_search_zero_scans_args_status_leaf_nodes_and_onboarding PASSED [ 95%]
    tests/test_tui_widgets.py::TestTuiSelfDocumentation::test_details_onboarding_and_table_empty_states PASSED [100%]
    ===================== 21 passed, 130 deselected in 22.40s ======================

    $ PYTHONPATH=src python3 -c 'import sys; sys.modules["textual"] = None; sys.modules["rich"] = None; import pubrun.tui.widgets.details as d; print("no-tui import OK:", d.__file__.endswith("src/pubrun/tui/widgets/details.py"), hasattr(d, "RunDetailsView"))'
    no-tui import OK: True True
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py -v -p randomly -k "crash"` showing `RunDetailsView` renders the escaped `=== CRASH DIAGNOSIS ===` block on a failed/crashed run (and omits it on a completed run).
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_tui_widgets.py -v -p randomly -k "crash"
    Using --randomly-seed=2622457042
    collected 113 items / 112 deselected / 1 selected
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_details_crash_diagnosis_rendered_escaped_and_omitted_when_not_failed PASSED [100%]
    ====================== 1 passed, 112 deselected in 1.50s =======================
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py tests/test_tui_bugs.py -v -p randomly -k "diff"` verifying `DiffView` renders phase timing, data-file, and contention deltas when present (and suppresses `"No differences detected..."` on delta-only diffs), `#btn-toggle-diff-wrap` toggles wrapping cleanly, and `#btn-clear-diff` prevents stale re-render on subsequent wrap toggle.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_tui_widgets.py tests/test_tui_bugs.py -v -p randomly -k "diff"
    Using --randomly-seed=2389939213
    collected 183 items / 157 deselected / 26 selected
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_diff_regression_deltas_wrap_toggle_and_clear_prevents_resurrection PASSED [ 34%]
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_diff_and_prune_defer_compute_after_loading_paint_and_drop_stale PASSED [ 38%]
    tests/test_tui_widgets.py::TestDiffViewStates::test_execute_then_clear PASSED [ 46%]
    tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_diff_controls_depth_hint_and_output_visibility_across_viewports[size1] PASSED [ 92%]
    tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_diff_controls_depth_hint_and_output_visibility_across_viewports[size0] PASSED [ 96%]
    tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_diff_controls_depth_hint_and_output_visibility_across_viewports[size2] PASSED [100%]
    ===================== 26 passed, 157 deselected in 31.73s ======================
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py tests/test_tui_bugs.py -v -p randomly -k "env_override or resources or markup or defer or loading or prune"` proving `ConfigPanel` surfaces env-override provenance via `#cfg-env-notice` without silently baking untouched `PUBRUN_OUTPUT_DIR` into `.pubrun.toml` (while still saving explicit user edits), `RunResourcesView` safely renders bracketed text via `rich.text.Text`, and `DiffView.run_difference()` / `ActionsPanel.run_bulk_prune()` paint their loading line before `call_after_refresh` executes the compute step.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_tui_widgets.py tests/test_tui_bugs.py -v -p randomly -k "env_override or resources or markup or defer or loading or prune"
    Using --randomly-seed=2722825304
    collected 183 items / 151 deselected / 32 selected
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_config_panel_env_override_banner_and_save_preservation PASSED [ 28%]
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_diff_and_prune_defer_compute_after_loading_paint_and_drop_stale PASSED [ 31%]
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_resources_view_markup_safe_display_and_clear PASSED [ 34%]
    tests/test_tui_bugs.py::TestWidgetMarkupAndNonStringRunInfo::test_resources_view_renders_bracketed_exception_text_literally PASSED [ 90%]
    tests/test_tui_bugs.py::TestWidgetMarkupAndNonStringRunInfo::test_sidebar_renders_and_filters_non_string_run_info_fields PASSED [ 96%]
    ===================== 32 passed, 151 deselected in 33.31s ======================
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted output from `python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py tests/test_package_lifecycle.py tests/test_timing_consumers.py -v -p randomly` (naming passing tests for `RunsSidebar`, `RunDetailsView`, `DiffView`, `ConfigPanel`, `RunResourcesView`, and `ActionsPanel` plus `dri5dn` responsive-layout and modal regressions) and all three CI `mypy` checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) exiting `0` with zero failures or errors.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py tests/test_package_lifecycle.py tests/test_timing_consumers.py -v -p randomly
    Using --randomly-seed=2821091466
    collected 244 items
    tests/test_tui_widgets.py::TestModalShortcutsAndDestructiveSafety::test_delete_modal_escape_cancels_and_enter_requires_yes PASSED [  5%]
    tests/test_tui_widgets.py::TestModalShortcutsAndDestructiveSafety::test_bulk_prune_modal_escape_enter_and_typed_yes PASSED [  5%]
    tests/test_tui_widgets.py::TestModalShortcutsAndDestructiveSafety::test_archive_delete_raw_cancel_escape_preserves_and_confirm_deletes_bound_run PASSED [  6%]
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_details_crash_diagnosis_rendered_escaped_and_omitted_when_not_failed PASSED [ 11%]
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_diff_regression_deltas_wrap_toggle_and_clear_prevents_resurrection PASSED [ 11%]
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_details_package_search_escape_and_empty_states PASSED [ 12%]
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_config_panel_env_override_banner_and_save_preservation PASSED [ 12%]
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_diff_and_prune_defer_compute_after_loading_paint_and_drop_stale PASSED [ 13%]
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_sidebar_empty_disk_vs_zero_match_search_escape_and_enter_navigation PASSED [ 13%]
    tests/test_tui_widgets.py::TestTuiUsabilityAndParityYcln5u::test_resources_view_markup_safe_display_and_clear PASSED [ 13%]
    tests/test_tui_widgets.py::TestRunsSidebar::test_search_filters_by_script_and_run_id_case_insensitively PASSED [ 16%]
    tests/test_tui_bugs.py::TestWidgetMarkupAndNonStringRunInfo::test_sidebar_renders_and_filters_non_string_run_info_fields PASSED [ 61%]
    tests/test_tui_bugs.py::TestModalAndArchiveDestructiveRegressions::test_confirm_bulk_prune_modal_markup_safety_escape_and_enter PASSED [ 79%]
    tests/test_tui_bugs.py::TestModalAndArchiveDestructiveRegressions::test_archive_delete_raw_active_run_shows_active_modal_and_escape_preserves PASSED [ 79%]
    ======================= 244 passed in 199.01s (0:03:19) ========================

    $ mypy && mypy --platform win32 && mypy --platform darwin
    Success: no issues found in 93 source files
    Success: no issues found in 93 source files
    Success: no issues found in 93 source files
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves, `- Status: approved`):
1. **Open questions gate:** All open questions are resolved (zero open questions). Do not start until `dri5dn` reaches `executed` (`- Item-Dependencies:`). Apply the sibling overlap rule before editing `details.py`, `config.py`, or `actions.py`.
2. **Scope fence:** Declared scope is the seven paths in `- Scope-Paths:`. If another path must be edited or a declared path is left unmodified, justify it with `--scope-reason` or `--scope-ack` at finalize.
3. **Honesty rule:** You MUST paste the actual runner outputs into every `V-*` `Observed evidence:` field (never claim un-run success, and report skipped tests as skipped).
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit ycln5u -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: leave lifecycle finalization (`aw ipd finalize`) to the runner when executing in a managed lane, or run `aw ipd finalize ycln5u` as a post-gate step when executing standalone.
