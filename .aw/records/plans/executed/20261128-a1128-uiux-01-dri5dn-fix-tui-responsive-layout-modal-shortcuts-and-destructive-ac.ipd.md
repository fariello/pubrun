# IPD: Fix TUI responsive layout, modal shortcuts, and destructive-action safety

- Date: 2026-11-28
- Kind: child
- Concern: ui-ux
- Scope: TUI responsive layout, modal keyboard ergonomics, and destructive-action safeguards (`src/pubrun/tui/`)
- Scope-Paths: src/pubrun/tui/css/style.css, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/diff.py, tests/test_tui_widgets.py, tests/test_tui_bugs.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-uiux
- Order: 1
- Highest E allocated: 04
- Author: Antigravity
- Id: dri5dn

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: dri5dn verified (set a1128-uiux, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-004, PR-005, PR-006, PR-007, PR-008
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 /assess ui-ux (Antigravity): assessed; proposed 4 changes (`UX-01` through `UX-04`).

## Goal

Fix two high-severity terminal user interface (TUI) layout defects that push the bulk-prune status input and diff output off-screen, add standard `Escape` and `Enter` keyboard handling to confirmation modals, and make destructive-action safeguards and archive labels consistent in `ActionsPanel`.

```mermaid
flowchart TD
    U[User opens TUI destructive or diff flow] --> L{Terminal size 80x24 to 120x40}
    L --> A[ActionsPanel: stacked/1fr cleanup inputs + responsive cards]
    L --> D[DiffView: compact controls + visible output area]
    A --> M{Destructive action triggered}
    M -->|Single delete / Bulk prune / Archive+delete| C[Confirmation modal: type yes + Enter or Esc to cancel]
    C -->|Confirmed| X[Execute safely and refresh sidebar]
    C -->|Esc or Cancel| N[No files modified]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: TUI responsive layout (`UX-01`, `UX-02`)

- [x] E-01 Fix `ActionsPanel` bulk-cleanup horizontal overflow and narrow-terminal card layout in `src/pubrun/tui/css/style.css` and `src/pubrun/tui/widgets/actions.py`.
  - Depends on: none
  - Expected outcome: `#cleanup-inputs` stacks its two label+input fields vertically (`Vertical(id="cleanup-inputs")`) so both `#input-clean-older` and `#input-clean-status` stay completely inside `#cleanup-inputs` and screen width with zero horizontal clipping at `80x24`, `100x30`, and `120x40`. `ActionsPanel` toggles a `.narrow-layout` class in both `on_mount` and `on_resize` when `self.app.size.width < 100` so `.narrow-layout .grid-container` switches to 1 column (`grid-size: 1; grid-columns: 1fr`) and compact `.button-row Button` spacing keeps `#btn-copy-md` and `#btn-copy-latex` inside card and screen bounds at `80x24` while keeping 2 columns at `>= 100` columns.
  - Execution state: performed

- [x] E-02 Compact `DiffView` controls and ensure `#diff-output-area` stays visible and reachable across `80x24`, `100x30`, and `120x40` viewports in `src/pubrun/tui/widgets/diff.py` and `src/pubrun/tui/css/style.css`.
  - Depends on: none
  - Expected outcome: `#select-diff-depth` uses concise single-line option labels (`"Basic"`, `"Standard (default)"`, `"Deep"`) paired with a compact 1-line description caption (`#lbl-diff-depth-hint`) updated on `Select.Changed`; `#diff-dropdowns Select` and `#diff-settings Select` use `width: 1fr` (with `#check-show-same { width: auto; }`) so neither horizontal row pushes controls off-screen; `#diff-controls-card Select { border: none; }` removes the double border on Textual `Select` widgets (reducing each `Select` from 5 rows to 3 rows); compact card padding/margins (`#diff-controls-card` without vertical padding/outer border, zero bottom margin on its title, `margin: 0 1 0 0` on `#diff-actions-row Button`) keep controls `<= 12` rows tall; `#diff-view` allows vertical scrolling (`overflow-y: auto`) for ultra-short terminals; and `#diff-output-area` (`min-height: 4`) is visible above the Footer (`region.y + 4 < screen.size.height` and `region.height >= 4`) at `80x24`, `100x30`, and `120x40`.
  - Execution state: performed

### Task group 2: Modal keyboard shortcuts and destructive-action safety (`UX-03`, `UX-04`)

- [x] E-03 Add `Escape` dismissal to `ConfirmDeleteModal` and `ConfirmBulkPruneModal`, add `Enter` submission after typing `yes` in both modals, and align destructive safeguards plus honest unredacted-archive labeling in `src/pubrun/tui/widgets/actions.py`.
  - Depends on: E-01
  - Expected outcome: `actions.py` imports `Binding` from `textual.binding`; pressing `Escape` dismisses `ConfirmDeleteModal` and `ConfirmBulkPruneModal` with `False`; typing `"yes"` (case-insensitive, stripped) and pressing `Enter` submits confirmation (`True`) in both modals while pressing `Enter` on any other value leaves the modal open; `ConfirmBulkPruneModal` adds `Input(placeholder="Type 'yes' to confirm", id="input-confirm-bulk-yes")` and keeps `#btn-confirm-bulk-prune` disabled until `"yes"` is typed; dynamic labels in both modals wrap dynamic text in `rich.text.Text(...)` so brackets never trigger markup errors; `#lbl-archive-dest` states the ZIP is a local unredacted backup at `<output_dir>/archive/<run_id>.zip` and points to `'pubrun bundle'` for share-safe export (with no `[` markup chars); and when `#check-delete-raw` is enabled in `ActionsPanel.archive_selected_run`, the ZIP is created first and then `ConfirmDeleteModal` is presented with a callback bound to the archived `r.run_dir` and `base_dir` (not mutable `self.run_info`), calling `safe_delete_run_dir`, notifying `"Deleted original uncompressed directory."`, clearing selection only if still selected, and refreshing the sidebar only on confirmation while leaving the raw directory intact on cancel or `Escape`.
  - Execution state: performed

### Task group 3: Behavioral regression tests

- [x] E-04 Add and update behavioral TUI tests in `tests/test_tui_widgets.py` and `tests/test_tui_bugs.py` covering responsive geometry (`80x24`, `100x30`, `120x40`), modal `Escape`/`Enter` flows, typed bulk-prune confirmation, and archive-plus-delete confirmation.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: Existing `tests/test_tui_widgets.py` tests affected by the new confirmation guards are updated (`test_execute_prune_opens_modal_cancel_preserves_confirm_deletes_and_captures_stderr`, `test_prune_preview_and_execute_exclude_active_running_and_old_remote_locked_runs`, `test_archive_with_delete_raw_removes_dir_and_refreshes_sidebar`, and `test_handle_deletion_and_archive_delete_raw_refuse_symlink_escape_and_remote_lock`), and new `app.run_test(size=...)` behavioral tests assert `ActionsPanel` and `DiffView` geometry at `80x24`/`100x30`/`120x40`, `#lbl-diff-depth-hint` updates, modal `Escape`/`Enter` (including non-`"yes"` rejection) and typed bulk-prune flows, unredacted backup label wording, and `#check-delete-raw` cancel-preserves / confirm-deletes behavior, with zero code-pinning assertions.
  - Execution state: performed

## Project conventions discovered (Step 0)

- Core `pubrun` stays zero-dependency on Python 3.11+; `textual` and `rich` are optional `[tui]` extras, and TUI tests call `pytest.importorskip("textual")`.
- Behavioral tests only: assert on widget regions, rendered content, notifications, and disk state using `app.run_test(size=...)`, never source-code inspection.
- `pyproject.toml` sets `addopts = "-p no:randomly"`, while `.github/workflows/ci.yml` passes `-p randomly` and runs `mypy` across Linux, `win32`, and `darwin`. Validation commands pass `-p randomly` and `-o cache_dir=/tmp/pytest_cache_dri5dn` (keeping `.pytest_cache` out of the repo root) and run all three `mypy` platform checks.
- Cross-plan coordination:
  - `499yzi` (Set `a1128-sdoc`, Order 03, `reviewed`) E-02 also updates `#lbl-archive-dest` with the unredacted-backup warning. If `499yzi` lands first, keep its text as long as it contains `<output_dir>/archive/<run_id>.zip`, `unredacted`, and `pubrun bundle` (with no `[` markup chars).
  - `yr2aww` (Set `a1128-bugs`, Order 08) and `9y3v5i` (Set `a1128-edge`, Order 08) add markup-safe `Text(...)` rendering, atomic archive writes, and confirmed-candidate binding in `src/pubrun/tui/widgets/actions.py`. Preserve any already-landed markup escaping, atomic archive writing, or candidate binding when editing `actions.py`.
  - `ycln5u` (Set `a1128-uiux`, Order 02, depends on `executed:dri5dn`) adds a third button (`#btn-toggle-diff-wrap`) to `#diff-actions-row`; compact horizontal margins in `#diff-actions-row` keep space for it.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Evidence |
|---|---|---|---|---|
| UX-01 | High | Low (Usability) | UI/UX engineer, Novice | In `src/pubrun/tui/widgets/actions.py` (`ActionsPanel.compose`, `#cleanup-inputs`) and `src/pubrun/tui/css/style.css`, `#cleanup-inputs` is a `Horizontal` containing two `Input` widgets that default to `width: 100%`. Live `app.run_test` measurement shows `#input-clean-status` pushed completely off-screen at `80x24` (`x=113` in width-48 container), `100x30` (`x=133`), and `120x40` (`x=153`). In `.grid-container` (`grid-size: 2`), `#btn-copy-md` and `#btn-copy-latex` overflow the left card at `80x24`. |
| UX-02 | High | Low (Usability) | UI/UX engineer, Novice | In `src/pubrun/tui/widgets/diff.py` (`DiffView`), long `#select-diff-depth` option strings wrap across 10+ lines and `DiffView` inherits non-scrolling `Vertical` (`allow_vertical_scroll=False`). Live `app.run_test` measurement shows `#diff-controls-card` taking height `29` at `80x24` (`#diff-output-area` at `y=35`, off-screen) and height `23` at `100x30` (`#diff-output-area` at `y=29`, 0 visible lines above Footer). |
| UX-03 | Medium | Low (Usability) | UI/UX engineer, Power user | `ConfirmDeleteModal` and `ConfirmBulkPruneModal` in `src/pubrun/tui/widgets/actions.py` declare no `escape` binding (unlike `KeybindHelpModal` in `src/pubrun/tui/app.py`). Live `pilot.press("escape")` leaves both modals open. `ConfirmDeleteModal` also lacks `on_input_submitted`, so pressing `Enter` after typing `yes` does not confirm. |
| UX-04 | Medium | Low (Usability) | UI/UX engineer, Novice | In `src/pubrun/tui/widgets/actions.py`, single-run deletion (`ConfirmDeleteModal`) requires typing `yes`, while bulk deletion (`ConfirmBulkPruneModal`) executes on a single click. Checking `#check-delete-raw` deletes the raw run folder immediately without confirmation in `ActionsPanel.archive_selected_run`, and `#lbl-archive-dest` omits that the local ZIP is unredacted (unlike `pubrun bundle`). |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/tui/css/style.css` and `src/pubrun/tui/widgets/actions.py` (`UX-01`):**
   - Replace `Horizontal(id="cleanup-inputs")` with `Vertical(id="cleanup-inputs")` so `#input-clean-older` and `#input-clean-status` stack vertically with full card width and zero horizontal clipping at 80, 100, and 120 columns.
   - Toggle `.narrow-layout` on `ActionsPanel` in both `on_mount` and `on_resize` when `self.app.size.width < 100`, with CSS `.narrow-layout .grid-container { grid-size: 1; grid-columns: 1fr; }` and compact `.button-row Button` spacing so `#btn-copy-md` and `#btn-copy-latex` stay inside card and screen bounds at `80x24`.
   - Remediation Risk: Low.
2. **`src/pubrun/tui/widgets/diff.py` and `src/pubrun/tui/css/style.css` (`UX-02`):**
   - Shorten `#select-diff-depth` option labels to single-line titles (`"Basic"`, `"Standard (default)"`, `"Deep"`) and show a single concise helper caption (`#lbl-diff-depth-hint`) updated on `Select.Changed`.
   - Set `#diff-dropdowns Select { width: 1fr; }`, `#diff-settings Select { width: 1fr; }`, and `#check-show-same { width: auto; }` so horizontal control rows do not push `#select-diff-b` or `#check-show-same` off-screen.
   - Set `#diff-controls-card Select { border: none; }` (removing the double border around Textual's `SelectCurrent` so each `Select` shrinks from 5 rows to 3 rows), remove excess vertical padding/border/margins in `#diff-controls-card` and `#diff-actions-row Button` (`margin: 0 1 0 0`), set `#diff-view { overflow-y: auto; }` and `#diff-output-area { min-height: 4; }` so `#diff-output-area` always has `>= 4` visible rows above the Footer at `80x24` and `100x30`.
   - Remediation Risk: Low.
3. **`src/pubrun/tui/widgets/actions.py` (`UX-03`, `UX-04`):**
   - Import `Binding` from `textual.binding` and add `BINDINGS = [Binding("escape", "cancel", "Cancel", show=False)]` with `action_cancel(self) -> None: self.dismiss(False)` to `ConfirmDeleteModal` and `ConfirmBulkPruneModal`.
   - Add `on_input_submitted` to both `ConfirmDeleteModal` and `ConfirmBulkPruneModal` so pressing `Enter` when `event.value.strip().lower() == "yes"` dismisses with `True` and leaves the modal open otherwise.
   - Add `Input(placeholder="Type 'yes' to confirm", id="input-confirm-bulk-yes")` and `on_input_changed` to `ConfirmBulkPruneModal`, keeping `#btn-confirm-bulk-prune` initialized `disabled=True` until `"yes"` is typed, matching `ConfirmDeleteModal`. Wrap dynamic label text in both modals with `rich.text.Text(...)` for markup safety.
   - Update `#lbl-archive-dest` text to state explicitly: `"Creates a local unredacted backup at <output_dir>/archive/<run_id>.zip (not share-safe; use 'pubrun bundle' for share-safe export)."` (preserving compatibility with `499yzi` E-02 if already landed).
   - When `#check-delete-raw` is checked in `ActionsPanel.archive_selected_run`, create the ZIP archive first, then present `ConfirmDeleteModal(r.run_id or r.run_dir.name, is_running=(r.status == STATUS_RUNNING))` with a callback bound to the archived `r.run_dir` and `base_dir` (never reading mutable `self.run_info`) before calling `safe_delete_run_dir`, so raw run deletion is never silent and cannot target a newly selected run.
   - Remediation Risk: Low.
4. **`tests/test_tui_widgets.py` and `tests/test_tui_bugs.py`:**
   - Update the four existing `tests/test_tui_widgets.py` tests affected by the stricter confirmation guards: type `"yes"` into `#input-confirm-bulk-yes` in `test_execute_prune_opens_modal_cancel_preserves_confirm_deletes_and_captures_stderr` and `test_prune_preview_and_execute_exclude_active_running_and_old_remote_locked_runs`, and confirm `ConfirmDeleteModal` after archiving with `#check-delete-raw` in `test_archive_with_delete_raw_removes_dir_and_refreshes_sidebar` and `test_handle_deletion_and_archive_delete_raw_refuse_symlink_escape_and_remote_lock`.
   - Add behavioral tests verifying: (a) `#input-clean-older`, `#input-clean-status`, `#btn-copy-md`, and `#btn-copy-latex` regions lie within their containers and screen width at `80x24`, `100x30`, and `120x40`; (b) `#diff-dropdowns`/`#diff-settings` controls fit within screen width, `#lbl-diff-depth-hint` updates on depth change, and `#diff-output-area` is visible above the Footer (`region.y + 4 < screen.size.height` and `region.height >= 4`) at `80x24`, `100x30`, and `120x40`; (c) `Escape` dismisses both confirmation modals with `False`, `Enter` without `"yes"` keeps the modal open, and `Enter` after typing `"yes"` confirms with `True`; and (d) `#check-delete-raw` prompts before removing the raw directory, preserves both ZIP and raw directory on cancel/`Escape`, and removes the raw directory on confirm.
   - Remediation Risk: Low.

## Deferred / out of scope (with reason)

- Full multi-root TUI switcher and interactive share-safe bundle wizard (`UX-17`) are deferred at Set level (`6ypa0q`) due to Medium-High Complexity risk.
  - Carrier-Declined: deferred at Set level (`6ypa0q`) due to Medium-High complexity risk; no standalone backlog item is planned.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Run `python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py -v -p randomly -o cache_dir=/tmp/pytest_cache_dri5dn` and paste actual output.
- Run `python -m mypy src/pubrun/tui/`, `python -m mypy --platform win32 src/pubrun/tui/`, and `python -m mypy --platform darwin src/pubrun/tui/` and paste actual output.

## Spec / documentation sync

N/A for user docs: the changes fix TUI layout defects, add standard modal keyboard shortcuts, and align existing confirmation behavior without changing CLI flags, manifest schema, or public Python APIs.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [x] V-01 validates E-01
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py -v -p randomly -o cache_dir=/tmp/pytest_cache_dri5dn -k "cleanup or narrow or responsive"` demonstrating `#input-clean-older`, `#input-clean-status`, `#btn-copy-md`, and `#btn-copy-latex` lie inside their containers and screen bounds at `80x24`, `100x30`, and `120x40` with exit code `0`.
  - Observed evidence:
    - `python3 -m pytest tests/test_tui_widgets.py -v -p randomly -o cache_dir=/tmp/pytest_cache_dri5dn -k "cleanup or narrow or responsive"` (exit `0`, `--randomly-seed=3673402505`):
      ```text
      collected 102 items / 94 deselected / 8 selected
      tests/test_tui_widgets.py::TestTuiSecurityAndMarkupHardening::test_archive_selected_run_atomic_cleanup_on_failure_and_success PASSED [ 12%]
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_diff_controls_depth_hint_and_output_visibility_across_viewports[size2] PASSED [ 25%]
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_actions_responsive_cleanup_and_copy_buttons_fit_across_viewports[size1] PASSED [ 37%]
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_actions_responsive_cleanup_and_copy_buttons_fit_across_viewports[size0] PASSED [ 50%]
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_actions_responsive_cleanup_and_copy_buttons_fit_across_viewports[size2] PASSED [ 62%]
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_diff_controls_depth_hint_and_output_visibility_across_viewports[size1] PASSED [ 75%]
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_diff_controls_depth_hint_and_output_visibility_across_viewports[size0] PASSED [ 87%]
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_actions_responsive_resize_toggles_narrow_layout PASSED [100%]
      ====================== 8 passed, 94 deselected in 12.79s =======================
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py -v -p randomly -o cache_dir=/tmp/pytest_cache_dri5dn -k "diff"` showing `#diff-dropdowns`/`#diff-settings` controls fit within screen width, `#lbl-diff-depth-hint` updates on depth selection, and `#diff-output-area` is positioned inside the viewport above the Footer (`region.y + 4 < screen.size.height` and `region.height >= 4`) at `80x24`, `100x30`, and `120x40` with exit code `0`.
  - Observed evidence:
    - `python3 -m pytest tests/test_tui_widgets.py -v -p randomly -o cache_dir=/tmp/pytest_cache_dri5dn -k "diff"` (exit `0`, `--randomly-seed=3214199686`):
      ```text
      collected 102 items / 87 deselected / 15 selected
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_actions_responsive_cleanup_and_copy_buttons_fit_across_viewports[size2] PASSED [  6%]
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_actions_responsive_cleanup_and_copy_buttons_fit_across_viewports[size1] PASSED [ 13%]
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_actions_responsive_cleanup_and_copy_buttons_fit_across_viewports[size0] PASSED [ 20%]
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_diff_controls_depth_hint_and_output_visibility_across_viewports[size2] PASSED [ 26%]
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_diff_controls_depth_hint_and_output_visibility_across_viewports[size1] PASSED [ 33%]
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_diff_controls_depth_hint_and_output_visibility_across_viewports[size0] PASSED [ 40%]
      tests/test_tui_widgets.py::TestTuiResponsiveLayoutAndDiffGeometry::test_actions_responsive_resize_toggles_narrow_layout PASSED [ 46%]
      tests/test_tui_widgets.py::TestDiffViewStates::test_render_diff_report_branches PASSED [ 53%]
      tests/test_tui_widgets.py::TestDiffViewStates::test_show_same_checkbox_populates_unchanged_section PASSED [ 60%]
      tests/test_tui_widgets.py::TestDiffViewStates::test_same_run_guard PASSED [ 66%]
      tests/test_tui_widgets.py::TestDiffViewStates::test_missing_manifest[a] PASSED [ 73%]
      tests/test_tui_widgets.py::TestDiffViewStates::test_populate_dropdowns_keeps_valid_selection_and_drops_stale_one PASSED [ 80%]
      tests/test_tui_widgets.py::TestDiffViewStates::test_missing_manifest[b] PASSED [ 86%]
      tests/test_tui_widgets.py::TestDiffViewStates::test_execute_then_clear PASSED [ 93%]
      tests/test_tui_widgets.py::TestDiffViewStates::test_corrupt_manifest_reports_error PASSED [100%]
      ====================== 15 passed, 87 deselected in 16.72s ======================
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py tests/test_tui_bugs.py -v -p randomly -o cache_dir=/tmp/pytest_cache_dri5dn -k "modal or prune or delete or archive"` verifying `Escape` dismissal, `Enter` rejection before `"yes"` and submission after typing `"yes"` in both modals, typed bulk-prune confirmation, honest unredacted-backup label, and archive-plus-delete confirmation (cancel preserves raw dir, confirm deletes bound `run_dir`) with exit code `0`.
  - Observed evidence:
    - `python3 -m pytest tests/test_tui_widgets.py tests/test_tui_bugs.py -v -p randomly -o cache_dir=/tmp/pytest_cache_dri5dn -k "modal or prune or delete or archive"` (exit `0`, `--randomly-seed=3523527784`):
      ```text
      collected 172 items / 135 deselected / 37 selected
      tests/test_tui_bugs.py::TestModalAndArchiveDestructiveRegressions::test_confirm_bulk_prune_modal_markup_safety_escape_and_enter PASSED [ 16%]
      tests/test_tui_bugs.py::TestModalAndArchiveDestructiveRegressions::test_archive_delete_raw_active_run_shows_active_modal_and_escape_preserves PASSED [ 18%]
      tests/test_tui_widgets.py::TestModalShortcutsAndDestructiveSafety::test_bulk_prune_modal_escape_enter_and_typed_yes PASSED [ 51%]
      tests/test_tui_widgets.py::TestModalShortcutsAndDestructiveSafety::test_archive_delete_raw_cancel_escape_preserves_and_confirm_deletes_bound_run PASSED [ 54%]
      tests/test_tui_widgets.py::TestModalShortcutsAndDestructiveSafety::test_delete_modal_escape_cancels_and_enter_requires_yes PASSED [ 56%]
      tests/test_tui_widgets.py::TestSafeDeleteGuardsAndLabels::test_handle_deletion_and_archive_delete_raw_refuse_symlink_escape_and_remote_lock PASSED [ 59%]
      tests/test_tui_widgets.py::TestTuiSelfDocumentation::test_actions_archive_warning_and_missing_rerun_copy_toast PASSED [ 78%]
      tests/test_tui_widgets.py::TestBulkPruneConfirmationAndStderr::test_prune_preview_and_execute_exclude_active_running_and_old_remote_locked_runs PASSED [ 83%]
      tests/test_tui_widgets.py::TestBulkPruneConfirmationAndStderr::test_execute_prune_opens_modal_cancel_preserves_confirm_deletes_and_captures_stderr PASSED [ 86%]
      tests/test_tui_widgets.py::TestActionsArchive::test_archive_with_delete_raw_removes_dir_and_refreshes_sidebar PASSED [ 91%]
      ===================== 37 passed, 135 deselected in 44.71s ======================
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted output from `python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py -v -p randomly -o cache_dir=/tmp/pytest_cache_dri5dn` (showing all existing updated tests and new tests covering `ActionsPanel` 80x24/100x30/120x40 bounds, `DiffView` control and output visibility, `ConfirmDeleteModal` and `ConfirmBulkPruneModal` `Escape`/`Enter` + typed `"yes"`, and `#check-delete-raw` confirmation) and all three `mypy` platform checks (`python -m mypy src/pubrun/tui/`, `python -m mypy --platform win32 src/pubrun/tui/`, `python -m mypy --platform darwin src/pubrun/tui/`) exiting `0` with zero failures or errors.
  - Observed evidence:
    - `python3 -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py -v -p randomly -o cache_dir=/tmp/pytest_cache_dri5dn` (exit `0`, `--randomly-seed=4276673278`):
      ```text
      collected 190 items
      ======================= 190 passed in 169.87s (0:02:49) ========================
      ```
    - Three-platform `mypy` (`python3 -m mypy src/pubrun/tui/`, `python3 -m mypy --platform win32 src/pubrun/tui/`, `python3 -m mypy --platform darwin src/pubrun/tui/`, exit `0`):
      ```text
      Success: no issues found in 9 source files
      Success: no issues found in 9 source files
      Success: no issues found in 9 source files
      ```
    - Full suite (`aw suite`, exit `0`):
      ```text
      6 workers [3956 items]
      ================= 3955 passed, 1 skipped in 193.96s (0:03:13) ==================
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This plan must be reviewed, have all blocking open questions resolved, and be explicitly approved by a human (`Status: approved`) before execution. Do not auto-execute. When executed: execute each `E-*` item and verify every `V-*` item in a separate pass; stay within `- Scope-Paths:` (if an out-of-scope edit is required or a declared path is unmodified, justify it via `--scope-reason` or `--scope-ack` at finalize); you MUST paste the actual runner outputs into `V-01` through `V-04` (never claim un-run success); commit only the files you changed via path-scoped `aw commit` and never push without an explicit human request; and leave lifecycle finalization (`aw ipd finalize`) to the runner when executing in a runner lane, or run `aw ipd finalize` as a post-gate step when executing standalone.
