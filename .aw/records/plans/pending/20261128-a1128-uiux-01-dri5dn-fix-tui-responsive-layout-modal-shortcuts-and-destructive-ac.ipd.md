# IPD: Fix TUI responsive layout, modal shortcuts, and destructive-action safety

- Date: 2026-11-28
- Kind: child
- Concern: ui-ux
- Scope: TUI responsive layout, modal keyboard ergonomics, and destructive-action safeguards (`src/pubrun/tui/`)
- Scope-Paths: src/pubrun/tui/css/style.css, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/diff.py, tests/test_tui_widgets.py, tests/test_tui_bugs.py
- Item-Dependencies: none
- Status: to-review
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-uiux
- Order: 1
- Highest E allocated: 04
- Author: Antigravity
- Id: dri5dn

## Workflow history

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

- [ ] E-01 Fix `ActionsPanel` bulk-cleanup horizontal overflow and narrow-terminal card layout in `src/pubrun/tui/css/style.css` and `src/pubrun/tui/widgets/actions.py`.
  - Depends on: none
  - Expected outcome: At `80x24`, `100x30`, and `120x40`, both `#input-clean-older` and `#input-clean-status` stay completely inside `#cleanup-inputs` with zero horizontal clipping, and the top cards plus `#btn-copy-md` / `#btn-copy-latex` do not clip horizontally on an 80-column terminal.
  - Execution state: pending

- [ ] E-02 Compact `DiffView` controls and ensure `#diff-output-area` stays visible and reachable across `80x24`, `100x30`, and `120x40` viewports in `src/pubrun/tui/widgets/diff.py` and `src/pubrun/tui/css/style.css`.
  - Depends on: none
  - Expected outcome: `#select-diff-depth` uses concise single-line option labels with a compact one-line description caption, `#diff-controls-card` takes compact vertical space, and `#diff-output-area` is visible inside the viewport (height >= 4 rows) at `80x24`, `100x30`, and `120x40` (with scrollability on very short terminals).
  - Execution state: pending

### Task group 2: Modal keyboard shortcuts and destructive-action safety (`UX-03`, `UX-04`)

- [ ] E-03 Add `Escape` dismissal to `ConfirmDeleteModal` and `ConfirmBulkPruneModal`, add `Enter` submission after typing `yes` in `ConfirmDeleteModal`, and align destructive safeguards plus honest unredacted-archive labeling in `src/pubrun/tui/widgets/actions.py`.
  - Depends on: E-01
  - Expected outcome: Pressing `Escape` dismisses `ConfirmDeleteModal` and `ConfirmBulkPruneModal` with `False`; typing `yes` and pressing `Enter` submits confirmation; `ConfirmBulkPruneModal` requires typing `yes` before enabling `#btn-confirm-bulk-prune`; `#lbl-archive-dest` clearly states the ZIP is a local unredacted backup and points to `pubrun bundle` for share-safe export; and enabling `#check-delete-raw` asks for confirmation before deleting the original run directory after archiving.
  - Execution state: pending

### Task group 3: Behavioral regression tests

- [ ] E-04 Add and update behavioral TUI tests in `tests/test_tui_widgets.py` and `tests/test_tui_bugs.py` covering responsive geometry (`80x24`, `100x30`, `120x40`), modal `Escape`/`Enter` flows, typed bulk-prune confirmation, and archive-plus-delete confirmation.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: All TUI tests exercise real Textual `app.run_test(size=...)` interactions and assert observable widget regions, modal dismissal, and filesystem outcomes, with zero code-pinning assertions.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Core `pubrun` stays zero-dependency on Python 3.11+; `textual` and `rich` are optional `[tui]` extras, and TUI tests call `pytest.importorskip("textual")`.
- Behavioral tests only: assert on widget regions, rendered content, notifications, and disk state using `app.run_test(size=...)`, never source-code inspection.
- Validation commands: `python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py` and `mypy`.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Evidence |
|---|---|---|---|---|
| UX-01 | High | Low (Usability) | UI/UX engineer, Novice | In `src/pubrun/tui/widgets/actions.py` (`ActionsPanel.compose`, `#cleanup-inputs`) and `src/pubrun/tui/css/style.css`, `#cleanup-inputs` is a `Horizontal` containing two `Input` widgets that default to `width: 100%`. Live `app.run_test` measurement shows `#input-clean-status` pushed completely off-screen at `80x24` (`x=113` in width-48 container), `100x30` (`x=133`), and `120x40` (`x=153`). In `.grid-container` (`grid-size: 2`), `#btn-copy-md` and `#btn-copy-latex` overflow the left card at `80x24`. |
| UX-02 | High | Low (Usability) | UI/UX engineer, Novice | In `src/pubrun/tui/widgets/diff.py` (`DiffView`), long `#select-diff-depth` option strings wrap across 10+ lines and `DiffView` inherits non-scrolling `Vertical` (`allow_vertical_scroll=False`). Live `app.run_test` measurement shows `#diff-controls-card` taking height `29` at `80x24` (`#diff-output-area` at `y=35`, off-screen) and height `23` at `100x30` (`#diff-output-area` at `y=29`, 0 visible lines above Footer). |
| UX-03 | Medium | Low (Usability) | UI/UX engineer, Power user | `ConfirmDeleteModal` and `ConfirmBulkPruneModal` in `src/pubrun/tui/widgets/actions.py` declare no `escape` binding (unlike `KeybindHelpModal` in `src/pubrun/tui/app.py`). Live `pilot.press("escape")` leaves both modals open. `ConfirmDeleteModal` also lacks `on_input_submitted`, so pressing `Enter` after typing `yes` does not confirm. |
| UX-04 | Medium | Low (Usability) | UI/UX engineer, Novice | In `src/pubrun/tui/widgets/actions.py`, single-run deletion (`ConfirmDeleteModal`) requires typing `yes`, while bulk deletion (`ConfirmBulkPruneModal`) executes on a single click. Checking `#check-delete-raw` deletes the raw run folder immediately without confirmation in `ActionsPanel.archive_selected_run`, and `#lbl-archive-dest` omits that the local ZIP is unredacted (unlike `pubrun bundle`). |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/tui/css/style.css` and `src/pubrun/tui/widgets/actions.py` (`UX-01`):**
   - Replace the overflowing horizontal `#cleanup-inputs` layout with a clean stacked or `1fr`-column form layout (each field in a `Vertical` with `width: 1fr`, or stacked vertically so `#input-clean-older` and `#input-clean-status` both fit cleanly within the viewport at 80, 100, and 120 columns).
   - Add a narrow-width CSS class (or responsive `on_resize` toggle when terminal width < 100) so `.grid-container` switches from 2 columns to 1 column on narrow terminals, keeping `#btn-copy-md` and `#btn-copy-latex` inside the card bounds.
   - Remediation Risk: Low.
2. **`src/pubrun/tui/widgets/diff.py` and `src/pubrun/tui/css/style.css` (`UX-02`):**
   - Shorten `#select-diff-depth` option labels to single-line titles (`"Basic"`, `"Standard (default)"`, `"Deep"`) and show a single concise helper caption describing the selected depth below or beside the control.
   - Tighten vertical margins/padding inside `#diff-controls-card` (for example compact button margin inside `#diff-actions-row` and compact `Select` layout) and allow scrolling or compact stacking so `#diff-output-area` always begins well above the bottom of an `80x24` and `100x30` screen with visible output rows.
   - Remediation Risk: Low.
3. **`src/pubrun/tui/widgets/actions.py` (`UX-03`, `UX-04`):**
   - Add `BINDINGS = [Binding("escape", "cancel", "Cancel", show=False)]` with `action_cancel(self) -> None: self.dismiss(False)` to `ConfirmDeleteModal` and `ConfirmBulkPruneModal`.
   - Add `on_input_submitted` to `ConfirmDeleteModal` (and `ConfirmBulkPruneModal`) so pressing `Enter` when the confirmation input equals `"yes"` (case-insensitive) dismisses with `True`.
   - Add `Input(placeholder="Type 'yes' to confirm", id="input-confirm-bulk-yes")` to `ConfirmBulkPruneModal` and keep `#btn-confirm-bulk-prune` disabled until `"yes"` is typed, matching `ConfirmDeleteModal`.
   - Update `#lbl-archive-dest` text to state explicitly: `"Creates a local unredacted backup at <output_dir>/archive/<run_id>.zip (not share-safe; use 'pubrun bundle' for share-safe export)."`
   - When `#check-delete-raw` is checked in `ActionsPanel.archive_selected_run`, create the ZIP archive first, then present `ConfirmDeleteModal` (or a dedicated confirmation modal with `Escape` support) before calling `safe_delete_run_dir`, so raw run deletion is never silent.
   - Remediation Risk: Low.
4. **`tests/test_tui_widgets.py` and `tests/test_tui_bugs.py`:**
   - Update existing `ConfirmBulkPruneModal` tests in `tests/test_tui_widgets.py` to type `"yes"` into `#input-confirm-bulk-yes` before clicking `#btn-confirm-bulk-prune`.
   - Add behavioral tests verifying: (a) `#input-clean-older` and `#input-clean-status` regions lie within `#cleanup-inputs` and screen width at `80x24`, `100x30`, and `120x40`; (b) `#diff-output-area` is visible inside screen height at `80x24` and `100x30`; (c) `Escape` dismisses both confirmation modals with `False` and `Enter` after typing `"yes"` confirms; and (d) `#check-delete-raw` prompts before removing the raw directory and preserves it on cancel.
   - Remediation Risk: Low.

## Deferred / out of scope (with reason)

- Full multi-root TUI switcher and interactive share-safe bundle wizard (`UX-17`) are deferred at Set level (`6ypa0q`) due to Medium-High Complexity risk.
  - Carrier-Declined: deferred at Set level (`6ypa0q`) due to Medium-High complexity risk; no standalone backlog item is planned.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Run `python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py` and paste actual output.
- Run `mypy` on `src/pubrun/tui/` and paste actual output.

## Spec / documentation sync

N/A for user docs: the changes fix TUI layout defects, add standard modal keyboard shortcuts, and align existing confirmation behavior without changing CLI flags, manifest schema, or public Python APIs.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py -k "cleanup or narrow or responsive"` (or the new responsive-layout test) demonstrating `#input-clean-older` and `#input-clean-status` lie inside screen bounds at `80x24`, `100x30`, and `120x40` with exit code `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py -k "diff"` showing `#diff-output-area` is positioned inside the viewport (`region.y + 4 < screen.size.height` and `region.height >= 4`) at `80x24` and `100x30` with exit code `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py tests/test_tui_bugs.py -k "modal or prune or delete or archive"` verifying `Escape` dismissal, `Enter` submit after typing `"yes"`, typed bulk-prune confirmation, honest unredacted-backup label, and archive-plus-delete confirmation with exit code `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted output from `python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py` (showing new/updated tests covering `ActionsPanel` 80x24/100x30/120x40 bounds, `DiffView` output visibility, `ConfirmDeleteModal` and `ConfirmBulkPruneModal` `Escape`/`Enter` + typed `yes`, and `#check-delete-raw` confirmation) and `mypy` on `src/pubrun/tui/` both exiting `0` with zero failures or errors.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This plan must be reviewed, have all blocking open questions resolved, and be explicitly approved by a human (`Status: approved`) before execution. Do not auto-execute. When executed: execute each `E-*` item and verify every `V-*` item in a separate pass; stay within `- Scope-Paths:` (if an out-of-scope edit is required or a declared path is unmodified, justify it via `--scope-reason` or `--scope-ack` at finalize); you MUST paste the actual runner outputs into `V-01` through `V-04` (never claim un-run success); commit only the files you changed via path-scoped `aw commit` and never push without an explicit human request; and leave lifecycle finalization (`aw ipd finalize`) to the runner when executing in a runner lane, or run `aw ipd finalize` as a post-gate step when executing standalone.
