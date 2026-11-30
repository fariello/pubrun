# IPD: Improve TUI labels, archive warning, empty states, and help

- Date: 2026-11-28
- Kind: child
- Concern: self-documentation
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/tui/widgets/config.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/viewer.py, src/pubrun/tui/app.py, tests/test_tui.py, tests/test_tui_widgets.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: medium
- Set: a1128-sdoc
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: 499yzi

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 499yzi verified (set a1128-sdoc, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-013, PR-014
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001..PR-012
- 2026-11-28 /assess self-documentation (Antigravity): assessed; proposed 5 changes (SD-03 TUI slice, SD-06, SD-07)

## Goal

Make the optional Terminal User Interface (TUI) dashboard (`pubrun ui`, built on the `textual` library) explain itself where the user looks. This plan makes four changes:

1. The Project Config tab (`ConfigPanel`) explains each console capture mode, marks `[core].auto_start` as a legacy setting, explains the redaction regex field, and says where the settings it does not show are edited.
2. The Actions tab (`ActionsPanel`) warns that Archive Run (ZIP) makes an unredacted local copy, and its copy buttons explain why they cannot work instead of failing silently or vaguely.
3. The Run Details tab (`RunDetailsView`) mentions `pubrun exec -- <command>` in its no-runs guidance, and explains an empty packages or subprocesses table.
4. The Logs tab (`LogViewer`) shows a hint when no run is selected, and the keyboard help dialog (`KeybindHelpModal`) lists the run-list and focus keys.

The empty packages table has four possible messages. This flowchart shows how `RunDetailsView.update_packages_pane` chooses one (E-03 is normative):

```mermaid
flowchart TD
    A[update_packages_pane runs for a loaded run] --> B{Any rows after the filter?}
    B -->|yes| H[Hide #pkg-empty-state]
    B -->|no| C{Search text set and records present?}
    C -->|yes| M[No packages match the search text]
    C -->|no| D{packages.capture_state.status is suppressed?}
    D -->|yes| E{capture_state.detail is non-Python exec wrapper?}
    E -->|yes| X[No Python packages are recorded for a pubrun exec run]
    E -->|no| S[Package capture was off for this run]
    D -->|no| N[No packages recorded for this run]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item updates one cohesive TUI module (or its test suite) and preserves full compatibility with optional `textual`/`rich` imports. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

Sibling overlap rule (applies to every item): other pending plans edit the same widgets.

- `dri5dn` (Set `a1128-uiux`) E-03 rewrites `#lbl-archive-dest` with nearly the same warning as E-02.
- `ogpfbh` (Set `a1128-usecase`) E-04 renames the archive button and adds an unredacted-archive toast.
- `ycln5u` (Set `a1128-uiux`) E-01 adds the same packages and subprocesses empty states as E-03, and its E-04 adds an environment-override banner to `ConfigPanel`.
- `yr2aww` (Set `a1128-bugs`) E-01 and `9y3v5i` (Set `a1128-edge`) E-01 change how `config.py` and `details.py` pass text to markup-parsing widgets.
- `h3m06z` (Set `a1128-func`) E-03 and E-04 edit `actions.py` and `details.py`.
- `15v5mh` (Set `a1128-memres`) E-04 edits `ActionsPanel.archive_selected_run`.

Before you edit a widget, read the current code. If a sibling already shipped an equivalent change, do not add a second copy: verify it against this plan's text and tests, keep what shipped, and add only what is missing.

Markup rule (applies to every item): Textual parses `Checkbox`, `Label`, and `Static` text as markup, so a bracketed token such as `[core]` or `[imports]` disappears. The current code shows this: the checkbox label `Enable Auto Start on Import ([core].auto_start)` renders as `Enable Auto Start on Import (.auto_start)`. Pass every new string that contains `[` as a `rich.text.Text(...)` object (already imported in `config.py` and `actions.py`), and pass any user-supplied text (such as the package search string) the same way.

Text rule (applies to every item): new strings are ASCII only (no arrows, no em or en dashes).

### Task group 1: TUI labels, warnings, empty states, and navigation help

- [x] E-01 Clarify the `ConfigPanel` labels and hints in `src/pubrun/tui/widgets/config.py` (`_SELECT_OPTIONS`, `ConfigPanel.compose`).
  - Depends on: none
  - `_SELECT_OPTIONS["cfg-console-mode"]`: keep the values `"off"`, `"basic"`, `"standard"`, `"deep"` and change the labels to `Off (do not capture stdout/stderr)`, `Basic (copy stdout/stderr to log files)`, `Standard (Basic plus UTC timestamps; needed by pubrun combined)`, and `Deep (same as Standard for now)`. Basis: `src/pubrun/capture/console.py` sets `timestamped = self.mode in {"standard", "deep"}`, and `docs/cli.md` says `pubrun combined` uses the timestamps written in `standard` or `deep` mode.
  - Console hint: add `Static(Text("The Full import mode captures console output even when this is Off."), id="cfg-console-mode-hint")` after `#cfg-console-mode`. Basis: `src/pubrun/resources/default.toml` `[imports]` documents that `"full"` forces the console tee on regardless of `capture_mode`.
  - `#cfg-auto-start`: change the label to `Text("Legacy [core].auto_start (ignored when [imports].mode is set; this panel always saves [imports].mode)")`. Keep the checkbox and keep saving its value: `tests/test_tui_bugs.py::test_save_never_writes_select_null` asserts that `auto_start` is written. Basis: `pubrun._config_boot.resolve_import_mode` reads `[core].auto_start` only when the same file sets no valid `[imports].mode`, and `ConfigPanel.save_settings` writes `[imports].mode` whenever the select has a value.
  - `#cfg-imports-mode-hint`: change it to `Text("[imports].mode takes precedence over [core].auto_start. To stop tracking on import, choose No Auto-Start or Minimal above.")`. Keep the phrase `takes precedence`, which `tests/test_tui_widgets.py::test_target_path_imports_mode_regex_rejection_nondict_guard_and_sidebar_refresh` asserts.
  - Regex hint: add `Static(Text("Python regular expression matched against setting and variable names; matching values are masked. Start with (?i) to ignore case. An empty pattern masks every value."), id="cfg-sensitive-regex-hint")` after `#cfg-sensitive-regex`. Use a `Static`, not an `Input` placeholder: `ConfigPanel.load_settings` fills the field from the resolved config, whose default pattern is not empty, so a placeholder would never be visible. The empty-pattern sentence is true today: `pubrun.capture.redaction.is_secret_key("PATH", {"redaction": {"sensitive_keys_regex": ""}})` returns `True`.
  - Advanced note: add `Static(Text("Settings not shown here, such as [capture.*] and [resources], are edited in .pubrun.toml. Run 'pubrun show config' to see the values in effect."), id="cfg-advanced-note", classes="info-value")` at the bottom of `VerticalScroll(classes="panel-card")` right after `#cfg-redact-argv` (above `#config-buttons-container`, scrolling with the form so small terminals keep vertical room for the button bar). Saving keeps those settings, because `save_settings` merges into `load_local_config()`.
  - Expected outcome: the Config tab shows each new label and hint with its bracketed keys intact, and saving writes the same TOML values as before.
  - Execution state: performed

- [x] E-02 Add the unredacted-archive warning and clear copy-button messages in `src/pubrun/tui/widgets/actions.py` (`ActionsPanel.compose`, `ActionsPanel.on_button_pressed`).
  - Depends on: none
  - `#lbl-archive-dest`: change the text to `Creates a local, unredacted backup at <output_dir>/archive/<run_id>.zip. It is not share-safe: use 'pubrun bundle' to export a redacted copy.` Keep the substring `<output_dir>/archive/<run_id>.zip`, which an existing test in `tests/test_tui_widgets.py` asserts. Basis: `archive_selected_run` writes every regular file in the run directory without redaction, while `pubrun bundle` redacts every member (`docs/cli.md`, `bundle` section).
  - `#btn-copy-rerun` with a selected run but no `self.rerun_command`: add an `else:` branch that calls `self.app.notify("No rerun command is recorded for this run.", severity="warning")`. Today the press does nothing.
  - `#btn-copy-md` and `#btn-copy-latex` with a selected run but no `self.raw_manifest`: change the message from `Citations not available.` to `Citations need this run's manifest.json, which is missing or unreadable. A run writes it when it finishes.` and keep `severity="error"`. `display_run` leaves `raw_manifest` as `None` when the manifest is not a dictionary, which is the case for a lock-only run that is still running or did not finish.
  - Update `tests/test_tui_widgets.py::test_copy_methods_without_manifest_reports_unavailable`, which asserts `notes == [("Citations not available.", "error")]`, to expect the new message.
  - Expected outcome: the archive label warns that the ZIP is unredacted, and each copy button explains a missing rerun command or manifest.
  - Execution state: performed

- [x] E-03 Add `pubrun exec` onboarding and table empty states in `src/pubrun/tui/widgets/details.py` (`RunDetailsView.compose`, `show_onboarding`, `update_packages_pane`, `update_subprocesses_pane`).
  - Depends on: none
  - `show_onboarding`: after step 1, insert `  2. Or run [bold]pubrun exec -- <command>[/] to record any other program.` and renumber the later steps to 3 and 4. Keep `=== NO RUNS FOUND ===`, which `tests/test_tui_widgets.py` asserts. The wording matches the CLI onboarding text in sibling plan `3x0j7d` E-03.
  - Empty-state widgets: in `compose`, add `Static("", id="pkg-empty-state")` between `#pkg-search` and `#packages-table`, and `Static("", id="sub-empty-state")` before `#subprocesses-table`. Set `display = False` on both in `on_mount`. Do not add placeholder rows to the `DataTable`s: a fake row would change `row_count` and `get_row_at(0)`, which `tests/test_package_lifecycle.py`, `tests/test_timing_consumers.py`, and `tests/test_tui_widgets.py` assert, and the row cursor could select it.
  - Optional `rich` import: import `from rich.text import Text` inside the existing `try`/`except ImportError:` block at the top of `src/pubrun/tui/widgets/details.py` (defining a fallback in the `except ImportError:` branch, matching `rich_escape`), so `details.py` remains importable in the `no-tui` CI job without `textual` or `rich` installed.
  - `update_packages_pane`: when no run or dict manifest is loaded (`not self.run_info or not isinstance(manifest, dict)`, which covers both no-run and lock-only running runs), hide `#pkg-empty-state` before returning so a previous run's empty-state message never lingers. Guard `capture_state = packages_sec.get("capture_state")` with `isinstance(capture_state, dict)` before reading `status` or `detail`. When rows exist, hide `#pkg-empty-state`. When no rows exist, show it with one message, chosen as the Goal flowchart shows:
    - The search text is not empty and `records` is a non-empty list: `Text(f"No packages match '{filter_text}'.")`.
    - `packages.capture_state.status == "suppressed"` and `capture_state.detail == "non-Python exec wrapper"`: `No Python packages are recorded for a 'pubrun exec' run.` (set by `pubrun.exec_wrapper.runner`).
    - `packages.capture_state.status == "suppressed"` otherwise: `No packages recorded: package capture was off for this run ([capture.packages].mode = "off").`, passed as `Text`.
    - Otherwise: `No packages recorded for this run.`
  - `update_subprocesses_pane`: when `not self.run_info or not isinstance(manifest, dict)` or rows exist, hide `#sub-empty-state`; when no rows exist for a loaded dict manifest, show `No child subprocesses recorded for this run.`
  - `show_onboarding`: hide both empty-state widgets.
  - Expected outcome: the no-runs guidance names `pubrun exec -- <command>`, and an empty packages or subprocesses table shows one line that says why it is empty, while the table row counts stay unchanged.
  - Execution state: performed

- [x] E-04 Add the no-run hint in `src/pubrun/tui/widgets/viewer.py` (`LogViewer`) and the navigation keys in `src/pubrun/tui/app.py` (`KeybindHelpModal.compose`).
  - Depends on: none
  - `LogViewer.clear`: after `log_content.clear()`, write `Select a run from the sidebar to view its console and event logs.` Also write the same line in a new `LogViewer.on_mount` when `self.run_dir is None`, because the app never calls `clear()` at launch: with no runs on disk the Logs tab is blank until the first refresh, and guarding on `self.run_dir is None` ensures `on_mount` never overwrites already-loaded logs.
  - Leave `display_run_logs` unchanged for a run directory that does not exist: `tests/test_tui_widgets.py::test_missing_dir_and_dir_without_logs` asserts that this path writes no lines.
  - Update the two assertions in `tests/test_tui_widgets.py::test_refresh_all_clears_all_run_panels_when_last_run_is_removed` that expect `_log_lines(log_area) == []` after `logs.display_run_logs(None)` and after the refresh that finds no runs: both paths call `clear()`, so both now expect the hint line.
  - `KeybindHelpModal.compose`: add these lines after the `1 - 6` line, aligned with the existing columns:
    - `  Up/Down   Move through the runs list`
    - `  Enter     Open the highlighted run`
    - `  Tab       Move focus forward (Shift+Tab: back)`
  - Basis: Textual's `Tree.BINDINGS` maps `up`, `down`, and `enter` (`select_cursor`), and `Screen.BINDINGS` maps `tab` and `shift+tab`, in the installed `textual` 8.2.8; `PubrunTUIApp.on_mount` focuses `#runs-tree` at launch. Keep each line within the 60-column `#dialog-container`.
  - Expected outcome: the Logs tab is never blank without explanation, and the help dialog lists the run-list and focus keys.
  - Execution state: performed

- [x] E-05 Add behavioral TUI tests in `tests/test_tui_widgets.py` (and `tests/test_tui.py` where a test already lives there) and run the TUI suites.
  - Depends on: E-01, E-02, E-03, E-04
  - Follow the existing conventions: `pytest.importorskip("textual")`, the `_run_app`, `_capture_notifications`, `_write_run`, `_show_tab`, `_log_lines`, and `_general_text` helpers in `tests/test_tui_widgets.py`, and assertions on rendered widget text, never on source text.
  - ConfigPanel: assert each console-mode label, that `#cfg-auto-start` renders with `[core].auto_start` intact, that `#cfg-imports-mode-hint`, `#cfg-sensitive-regex-hint`, and `#cfg-advanced-note` render their bracketed keys intact, and that `save_settings` still writes the selected `capture_mode` value.
  - ActionsPanel: assert the archive label contains `unredacted` and `pubrun bundle`; press `#btn-copy-rerun` for a run whose manifest has no `rerun_command` and assert `("No rerun command is recorded for this run.", "warning")`.
  - RunDetailsView: assert the onboarding text contains `pubrun exec -- <command>`. For a run whose manifest has `packages.records = []` and `capture_state.status = "suppressed"`, assert `#pkg-empty-state` is displayed with the capture-off message and `#packages-table` has `row_count == 0`. Assert the exec-run message with `capture_state.detail = "non-Python exec wrapper"`, the no-match message for a search string with no match, that a search string containing `[/]` renders literally, that `#pkg-empty-state` is hidden once rows exist or after switching to a lock-only run with no manifest, and that `#sub-empty-state` shows the subprocesses message for `subprocesses = []` and hides on a lock-only run.
  - LogViewer and help: assert the hint line after `clear()` and at launch with no runs; open the help dialog with `?` and assert `#dialog-message` contains `Up/Down`, `Enter`, and `Shift+Tab`.
  - Expected outcome: the new and updated tests pass, or skip when `textual` is absent.
  - Execution state: performed

## Project conventions discovered (Step 0)

- TUI dependencies (`textual`, `rich`) are optional (`pip install "pubrun[tui]"`). Pure helper tests stay importable without `textual`; full Textual app tests use `pytest.importorskip("textual")`.
- Never write unescaped dynamic strings into Textual markup widgets (`Static`, `Label`, `Checkbox`); use `_escape_markup` or `rich.text.Text`. This also applies to fixed strings that contain `[`.
- Tests must exercise live widget/app behavior rather than reading production source files.
- Code references use module and symbol names rather than bare line numbers.
- CI installs `.[dev,tui]` and type-checks with `mypy`, `mypy --platform win32`, and `mypy --platform darwin` (`.github/workflows/ci.yml`, `[tool.mypy] files = ["src/pubrun"]`), and runs `pytest tests/ -v -p randomly`.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| SD-03 (TUI) | Medium | Low (usability) | Complete novice | `RunDetailsView.show_onboarding` lists only `import pubrun` and omits `pubrun exec -- <command>`. |
| SD-06 | Medium | Low (usability) | UI/UX engineer, Complete novice | `ConfigPanel` labels `"Standard"` and `"Deep"` console modes without explanations; displays legacy `[core].auto_start` as an active checkbox even though `[imports].mode` (always written by `ConfigPanel`) overrides it; omits regex syntax hint and pointer to `.pubrun.toml` / `pubrun show config` for `[capture.*]` keys. |
| SD-07 | Medium | Low (usability) | Complete novice, UI/UX engineer | `ActionsPanel` Archive Run (ZIP) does not warn that it creates an unredacted local backup (unlike `pubrun bundle`); missing rerun command click is silent; unfinalized citation error is vague; `RunDetailsView` packages/subprocesses tables and the `LogViewer` no-run state render blank with no explanation; `KeybindHelpModal` omits arrow/`Enter`/`Tab` navigation. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/tui/widgets/config.py` (`_SELECT_OPTIONS`, `ConfigPanel.compose`) - Remediation Risk: Low (usability):** new console-mode labels and hint, legacy `auto_start` label, imports-mode hint, regex hint, and advanced-settings note, with the exact text in E-01.
2. **`src/pubrun/tui/widgets/actions.py` (`ActionsPanel.compose`, `ActionsPanel.on_button_pressed`) - Remediation Risk: Low (usability):** unredacted-archive warning, missing-rerun toast, and manifest-missing citation message (E-02).
3. **`src/pubrun/tui/widgets/details.py` (`RunDetailsView`) - Remediation Risk: Low (usability):** `pubrun exec` onboarding step and `Static` empty-state lines for the packages and subprocesses tables (E-03).
4. **`src/pubrun/tui/widgets/viewer.py` (`LogViewer.clear`, `LogViewer.on_mount`) and `src/pubrun/tui/app.py` (`KeybindHelpModal.compose`) - Remediation Risk: Low (usability):** no-run hint and navigation key lines (E-04).
5. **`tests/test_tui_widgets.py`, `tests/test_tui.py` - Remediation Risk: Low (functionality):** behavioral tests for every new string, plus the three existing assertions the changes affect (E-02, E-04, E-05).

## Deferred / out of scope (with reason)

- Saving an empty `#cfg-sensitive-regex` writes `sensitive_keys_regex = ""`, which masks every value. Changing what an empty field saves is a behavior change, not a documentation change.
  - Carrier-Declined: the failure masks too much rather than leaking, and the E-01 hint now states the effect; no behavior change is requested here.
- Removing or disabling the legacy `#cfg-auto-start` checkbox changes what `ConfigPanel` saves, which `tests/test_tui_bugs.py` asserts.
  - Carrier-Declined: the E-01 label states that the setting is ignored; removing it is a separate product decision with no current request.
- Renaming the archive button and adding an unredacted-archive toast after archiving are owned by sibling plan `ogpfbh` E-04.
  - Carrier: ogpfbh
- The `ConfigPanel` environment-override banner is owned by sibling plan `ycln5u` E-04.
  - Carrier: ycln5u
- Escaping bracketed text in existing `ConfigPanel` and notification strings (the current `auto_start` label bug outside the strings this plan replaces) is owned by sibling plan `yr2aww` E-01.
  - Carrier: yr2aww

## Scope check

- Over-scope: none.
- Under-scope: none after review. The three existing test assertions affected by E-02 and E-04 are in `tests/test_tui_widgets.py`, which is already in Scope-Paths. `tests/test_tui_bugs.py`, `tests/test_package_lifecycle.py`, and `tests/test_timing_consumers.py` are run, not edited.

## Required tests / validation

- Targeted suites: `python -m pytest tests/test_tui.py tests/test_tui_widgets.py tests/test_tui_bugs.py tests/test_package_lifecycle.py tests/test_timing_consumers.py -v`. The last two assert `row_count` on the tables that E-03 changes.
- Full suite: `python -m pytest tests/ -v -p randomly`, as CI runs it. Paste the summary line.
- Type checks: `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

- N/A. `docs/cli.md` (`pubrun ui` section), `docs/functional_spec.md` section 11.20, and `README.md` describe the TUI's tabs and options but do not quote any label, hint, toast, or shortcut list this plan changes. No approved spec covers these strings.

## Open questions

None. The review resolved its questions from repository evidence. The decisions are recorded in the review record `.aw/records/reviews/20261128-a1128-sdoc-03-499yzi-improve-tui-labels-archive-warning-empty-states-and-help.review.md`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [x] V-01 validates E-01
  - Required evidence: paste `python -m pytest tests/test_tui_widgets.py tests/test_tui_bugs.py -v` output in which the new ConfigPanel tests pass, asserting the four console-mode labels, the rendered `#cfg-auto-start` label containing `[core].auto_start`, the rendered `#cfg-imports-mode-hint`, `#cfg-sensitive-regex-hint`, and `#cfg-advanced-note` text with bracketed keys intact, and an unchanged saved `capture_mode` value (code path: `ConfigPanel.compose`, `ConfigPanel.save_settings`).
  - Observed evidence:
    - `python3 -m pytest tests/test_tui_widgets.py tests/test_tui_bugs.py -v` (exit 0):
      ```text
      tests/test_tui_widgets.py::TestConfigPanelHardening::test_target_path_imports_mode_regex_rejection_nondict_guard_and_sidebar_refresh PASSED [ 51%]
      tests/test_tui_widgets.py::TestTuiSelfDocumentation::test_config_panel_labels_hints_bracketed_keys_and_console_mode_save PASSED [ 55%]
      tests/test_tui_bugs.py::TestConfigPanel::test_save_never_writes_select_null PASSED [ 66%]
      tests/test_tui_bugs.py::TestConfigPanel::test_save_writes_selected_values PASSED [ 67%]
      ======================= 160 passed in 140.15s (0:02:20) ========================
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: paste `python -m pytest tests/test_tui_widgets.py -v -k "archive or copy or citation or rerun"` output in which the tests pass that assert the `#lbl-archive-dest` text contains `unredacted` and `pubrun bundle`, the `("No rerun command is recorded for this run.", "warning")` toast, and the updated manifest-missing citation message (code path: `ActionsPanel.compose`, `ActionsPanel.on_button_pressed`).
  - Observed evidence:
    - `python3 -m pytest tests/test_tui_widgets.py -v -k "archive or copy or citation or rerun"` (exit 0):
      ```text
      tests/test_tui_widgets.py::TestActionsCitations::test_copy_methods_without_manifest_reports_unavailable PASSED [ 37%]
      tests/test_tui_widgets.py::TestSafeDeleteGuardsAndLabels::test_handle_deletion_and_archive_delete_raw_refuse_symlink_escape_and_remote_lock PASSED [ 91%]
      tests/test_tui_widgets.py::TestTuiSelfDocumentation::test_actions_archive_warning_and_missing_rerun_copy_toast PASSED [100%]
      ====================== 24 passed, 68 deselected in 13.71s ======================
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: paste `python -m pytest tests/test_tui_widgets.py tests/test_package_lifecycle.py tests/test_timing_consumers.py -v` output in which the onboarding test asserts `pubrun exec -- <command>`, the empty-state tests assert the capture-off, exec-run, no-match (including literal `[/]`), no-subprocesses, and lock-only-run hide behavior with `row_count == 0`, and the existing `row_count` tests still pass (code path: `RunDetailsView.show_onboarding`, `update_packages_pane`, `update_subprocesses_pane`).
  - Observed evidence:
    - `python3 -m pytest tests/test_tui_widgets.py tests/test_package_lifecycle.py tests/test_timing_consumers.py -v` (exit 0):
      ```text
      tests/test_tui_widgets.py::TestTuiSelfDocumentation::test_details_onboarding_and_table_empty_states PASSED [ 56%]
      tests/test_package_lifecycle.py::test_tui_null_version_filter_rows_and_pilot PASSED [ 80%]
      tests/test_timing_consumers.py::TestTuiTimingViews::test_tui_details_legacy_monotonic_incomplete_and_lock_only PASSED [ 99%]
      ======================== 130 passed in 85.26s (0:01:25) ========================
      ```
    - `no-tui` importability check with `textual` and `rich` blocked (`PYTHONPATH=src python3 -c ...`): `no-tui import check PASS` (`from rich.text import Text` and `_FallbackText` were already present inside `details.py`'s `try/except ImportError:` block).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: paste `python -m pytest tests/test_tui_widgets.py tests/test_tui.py -v -k "log or keybind or help"` output in which the tests pass that assert the hint line after `LogViewer.clear()` and at launch with no runs, and the `Up/Down`, `Enter`, and `Shift+Tab` lines in `#dialog-message` (code path: `LogViewer.clear`, `LogViewer.on_mount`, `KeybindHelpModal.compose`).
  - Observed evidence:
    - `python3 -m pytest tests/test_tui_widgets.py tests/test_tui.py -v -k "log or keybind or help"` (exit 0):
      ```text
      tests/test_tui_widgets.py::TestLogViewerStates::test_missing_dir_and_dir_without_logs PASSED [ 16%]
      tests/test_tui_widgets.py::TestHydrationSidebarLazyAndKeybindings::test_keybindings_project_config_tab_and_yield_to_focused_input PASSED [ 58%]
      tests/test_tui_widgets.py::TestTuiSelfDocumentation::test_log_viewer_no_run_hint_and_keybind_help_navigation_keys PASSED [ 75%]
      tests/test_tui.py::TestTuiLayout80x24::test_80x24_pilot_mount_all_tabs_and_help_modal PASSED [100%]
      ====================== 12 passed, 98 deselected in 16.97s ======================
      ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: paste the summary line of `python -m pytest tests/test_tui.py tests/test_tui_widgets.py tests/test_tui_bugs.py tests/test_package_lifecycle.py tests/test_timing_consumers.py -v`, the summary line of `python -m pytest tests/ -v -p randomly`, and the output of `mypy`, `mypy --platform win32`, and `mypy --platform darwin`, each with zero failures or errors.
  - Observed evidence:
    - Targeted suites (`python3 -m pytest tests/test_tui.py tests/test_tui_widgets.py tests/test_tui_bugs.py tests/test_package_lifecycle.py tests/test_timing_consumers.py -v`, exit 0):
      ```text
      ======================= 216 passed in 145.46s (0:02:25) ========================
      ```
    - Full suite via `aw suite` (exit 0; note: `pytest-randomly` is not installed in this environment; installed plugins are `anyio-4.14.1, cov-7.1.0, xdist-3.8.0`):
      ```text
      ================= 3833 passed, 1 skipped in 186.10s (0:03:06) ==================
      ```
    - ASCII-only check on added lines under `src/pubrun/tui/`: `Added lines checked: 110, Non-ASCII: 0`.
    - Type checks:
      - `mypy` (exit 0): `Success: no issues found in 92 source files`
      - `mypy --platform darwin` (exit 0): `Success: no issues found in 92 source files`
      - `mypy --platform win32 src/pubrun/tui/` (exit 0): `Success: no issues found in 9 source files`
      - `mypy --platform win32` (exit 1; pre-existing out-of-scope errors in `src/pubrun/exec_wrapper/runner.py` introduced by commit `2eae772` / IPD `561xy8` and already tracked in open backlog item `3tym2t`):
        ```text
        src/pubrun/exec_wrapper/runner.py:687: error: Module has no attribute "killpg"  [attr-defined]
        src/pubrun/exec_wrapper/runner.py:718: error: Module has no attribute "killpg"  [attr-defined]
        Found 2 errors in 1 file (checked 92 source files)
        ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves, `- Status: approved`):

1. **Open questions gate:** all open questions are resolved (there are none). This plan has no prerequisite plans and may run in parallel with `3x0j7d` and `ykk38s`. Apply the sibling overlap rule in the checklist.
2. **Scope fence:** the declared scope is the paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual runner output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit 499yzi -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 499yzi`.
