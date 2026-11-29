# IPD: Improve TUI labels, archive warning, empty states, and help

- Date: 2026-11-28
- Kind: child
- Concern: self-documentation
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/tui/widgets/config.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/viewer.py, src/pubrun/tui/app.py, tests/test_tui.py, tests/test_tui_widgets.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: feature
- Priority: medium
- Set: a1128-sdoc
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: 499yzi

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess self-documentation (Antigravity): assessed; proposed 5 changes (SD-03 TUI slice, SD-06, SD-07)

## Goal

Eliminate misleading controls, missing privacy warnings, and silent blank states inside the optional Terminal User Interface (TUI) dashboard (`pubrun ui`) so users understand every setting, action, empty table, and keyboard shortcut directly inside the interface.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item updates one cohesive TUI module (or its test suite) and preserves full compatibility with optional `textual`/`rich` imports. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: TUI labels, warnings, empty states, and navigation help

- [ ] E-01 Clarify `ConfigPanel` labels, legacy `auto_start` wording, regex hint, and advanced-config note in `src/pubrun/tui/widgets/config.py`
  - Depends on: none
  - Expected outcome: (1) `_SELECT_OPTIONS["cfg-console-mode"]` labels clearly explain every choice: `"Off (No stdout/stderr wrapping)"`, `"Basic (Tee stdout/stderr to log)"`, `"Standard (Tee with UTC timestamps; enables pubrun combined)"`, and `"Deep (Currently same as Standard)"`; (2) the `[core].auto_start` checkbox label and adjacent hint explicitly state it is a legacy fallback ignored whenever `[imports].mode` is set, directing users to select `No Auto-Start` or `Minimal` in Import Mode instead; (3) `#cfg-sensitive-regex` carries a clear placeholder (e.g. `Python regex, e.g. (?i)(password|secret|token)`); (4) a short note informs users that additional `[capture.*]` settings can be edited in `.pubrun.toml` or inspected with `pubrun show config`.
  - Execution state: pending

- [ ] E-02 Add unredacted-archive warning and missing-action notifications in `src/pubrun/tui/widgets/actions.py`
  - Depends on: none
  - Expected outcome: `#lbl-archive-dest` in `ActionsPanel.compose` explicitly warns that the ZIP archive is an unredacted local backup and directs users to `pubrun bundle` for share-safe exports. Clicking `#btn-copy-rerun` when `self.rerun_command` is absent notifies the user with a warning toast instead of silently doing nothing, and clicking `#btn-copy-md` or `#btn-copy-latex` without a manifest explains that methods citations require a finalized `manifest.json`.
  - Execution state: pending

- [ ] E-03 Add `pubrun exec` onboarding guidance and table empty states in `src/pubrun/tui/widgets/details.py`
  - Depends on: none
  - Expected outcome: `RunDetailsView.show_onboarding` includes `pubrun exec -- <command>` for non-Python commands alongside `import pubrun`. When `update_packages_pane` has zero rows, it displays an informative status row distinguishing `"No packages match '<filter>'"` from `"No packages recorded (packages capture off or non-Python exec run)"`. When `update_subprocesses_pane` has zero rows, it displays an informative status row (`"No subprocesses recorded for this run"`).
  - Execution state: pending

- [ ] E-04 Add empty-state guidance in `src/pubrun/tui/widgets/viewer.py` (`LogViewer.clear`) and expand navigation shortcuts in `src/pubrun/tui/app.py` (`KeybindHelpModal`)
  - Depends on: none
  - Expected outcome: `LogViewer.clear` writes `"Select a run from the sidebar to view its console and event logs."` into `#log-content-area` instead of leaving a blank pane. `KeybindHelpModal.compose` lists sidebar navigation (`Up/Down` and `Enter` to select a run) and focus navigation (`Tab` / `Shift+Tab`) alongside existing shortcuts.
  - Execution state: pending

- [ ] E-05 Add behavioral TUI tests in `tests/test_tui.py` and `tests/test_tui_widgets.py`
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: Behavioral tests exercise the updated `ConfigPanel` options and hints, `ActionsPanel` archive warning and missing-rerun/unfinalized-citation toasts, `RunDetailsView` onboarding and empty-table messages, `LogViewer.clear` empty state, and `KeybindHelpModal` navigation shortcuts, and pass cleanly (or skip cleanly if optional `textual` is absent, matching existing TUI test conventions).
  - Execution state: pending

## Project conventions discovered (Step 0)

- TUI dependencies (`textual`, `rich`) are optional (`pip install "pubrun[tui]"`). Pure helper tests stay importable without `textual`; full Textual app tests use `pytest.importorskip("textual")`.
- Never write unescaped dynamic strings into Textual markup widgets (`Static`); use `_escape_markup` or `rich.text.Text` where dynamic text appears.
- Tests must exercise live widget/app behavior rather than reading production source files.
- Code references use module and symbol names rather than bare line numbers.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| SD-03 (TUI) | Medium | Low (usability) | Complete novice | `RunDetailsView.show_onboarding` lists only `import pubrun` and omits `pubrun exec -- <command>`. |
| SD-06 | Medium | Low (usability) | UI/UX engineer, Complete novice | `ConfigPanel` labels `"Standard"` and `"Deep"` console modes without explanations; displays legacy `[core].auto_start` as an active checkbox even though `[imports].mode` (always written by `ConfigPanel`) overrides it; omits regex syntax hint and pointer to `.pubrun.toml` / `pubrun show config` for `[capture.*]` keys. |
| SD-07 | Medium | Low (usability) | Complete novice, UI/UX engineer | `ActionsPanel` Archive Run (ZIP) does not warn that it creates an unredacted local backup (unlike `pubrun bundle`); missing rerun command click is silent; unfinalized citation error is vague; `RunDetailsView` packages/subprocesses tables and `LogViewer.clear` render blank with no explanation; `KeybindHelpModal` omits arrow/`Enter`/`Tab` navigation. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/tui/widgets/config.py` (`_SELECT_OPTIONS`, `ConfigPanel.compose`) - Remediation Risk: Low (usability):**
   - Expand `_SELECT_OPTIONS["cfg-console-mode"]` display strings (keeping underlying values `"off"`, `"basic"`, `"standard"`, `"deep"` unchanged).
   - Relabel `#cfg-auto-start` checkbox to clarify legacy fallback status and expand `#cfg-imports-mode-hint` to direct users to Import Mode.
   - Add a `placeholder` to `#cfg-sensitive-regex` and a short static note pointing to `.pubrun.toml` / `pubrun show config` for `[capture.*]` settings.
2. **`src/pubrun/tui/widgets/actions.py` (`ActionsPanel.compose`, `ActionsPanel.on_button_pressed`) - Remediation Risk: Low (usability):**
   - Update `#lbl-archive-dest` text to warn: local unredacted backup only; use `pubrun bundle` for share-safe archives.
   - Add an `else:` notification toast in `#btn-copy-rerun` when `self.rerun_command` is missing, and clarify the `#btn-copy-md`/`#btn-copy-latex` notification when `self.raw_manifest` is missing.
3. **`src/pubrun/tui/widgets/details.py` (`RunDetailsView.show_onboarding`, `update_packages_pane`, `update_subprocesses_pane`) - Remediation Risk: Low (usability):**
   - Add `pubrun exec -- <command>` step to `show_onboarding`.
   - When filtered package rows or subprocess rows are empty (for a loaded run), insert a single explanatory placeholder row into the `DataTable` so the pane never appears broken.
4. **`src/pubrun/tui/widgets/viewer.py` (`LogViewer.clear`) and `src/pubrun/tui/app.py` (`KeybindHelpModal.compose`) - Remediation Risk: Low (usability):**
   - Write a helpful selection prompt inside `LogViewer.clear`.
   - Add `Up/Down`, `Enter`, and `Tab` / `Shift+Tab` lines to `KeybindHelpModal.compose`.
5. **`tests/test_tui.py`, `tests/test_tui_widgets.py` - Remediation Risk: Low (functionality):**
   - Add behavioral tests covering all updated TUI labels, notifications, empty states, and keybind help content.

## Deferred / out of scope (with reason)

- None within TUI self-documentation; all identified TUI clarity gaps are Low Remediation Risk and included.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Run: `python -m pytest tests/test_tui.py tests/test_tui_widgets.py tests/test_tui_bugs.py`
- Run `mypy src/pubrun/tui/`.

## Spec / documentation sync

- N/A: TUI in-product wording and empty-state guidance do not change CLI flags, manifest schema, or external contracts.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Paste `pytest` output from `tests/test_tui_widgets.py` / `tests/test_tui.py` confirming `ConfigPanel` mounts with the descriptive console-mode labels, legacy `auto_start` warning label, regex placeholder, and advanced-config note while saving identical valid TOML values (code path: `ConfigPanel.compose` / `ConfigPanel.save_settings`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `pytest` output confirming `ActionsPanel` renders the unredacted-archive / `pubrun bundle` warning and emits user-visible notifications when `#btn-copy-rerun` is pressed without a rerun command or `#btn-copy-md` is pressed without a finalized manifest (code path: `ActionsPanel.compose` / `ActionsPanel.on_button_pressed`).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `pytest` output confirming `RunDetailsView.show_onboarding` mentions `pubrun exec` and `update_packages_pane` / `update_subprocesses_pane` display explanatory empty-state rows when zero packages or subprocesses exist (code path: `RunDetailsView.show_onboarding`, `update_packages_pane`, `update_subprocesses_pane`).
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `pytest` output confirming `LogViewer.clear` writes the selection hint and `KeybindHelpModal` displays arrow/`Enter`/`Tab` navigation lines (code path: `LogViewer.clear`, `KeybindHelpModal.compose`).
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste full output of `python -m pytest tests/test_tui.py tests/test_tui_widgets.py tests/test_tui_bugs.py` and `mypy src/pubrun/tui/` showing all checks pass.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This plan must be reviewed and explicitly approved by a human (`Status: approved`) before execution. It has no dependencies on CLI child plans and may run in parallel with `3x0j7d` and `ykk38s`. Do not auto-execute. When executed, commit only the scoped files via `aw commit`, paste real validation output in `V-01` through `V-05`, and move this IPD to `.aw/records/plans/executed/` as a post-gate lifecycle step.
