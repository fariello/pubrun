# IPD: Improve TUI empty states, search shortcuts, crash/diff parity, and config provenance

- Date: 2026-11-28
- Kind: child
- Concern: ui-ux
- Scope: TUI empty states, keyboard navigation, CLI parity, config provenance, and safe rendering (`src/pubrun/tui/`)
- Scope-Paths: src/pubrun/tui/widgets/sidebar.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/diff.py, src/pubrun/tui/widgets/config.py, src/pubrun/tui/widgets/resources.py, src/pubrun/tui/widgets/actions.py, tests/test_tui_widgets.py
- Item-Dependencies: executed:dri5dn
- Status: to-review
- Review-Depth: standard
- Work-Kind: feature
- Priority: medium
- Set: a1128-uiux
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: ycln5u

## Workflow history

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

Sibling overlap rule (applies to E-01): sibling plan `499yzi` (Set `a1128-sdoc`, Order 03) E-03 adds `#pkg-empty-state` and `#sub-empty-state` in `src/pubrun/tui/widgets/details.py`. Before editing `details.py`, read the current code; if those widgets already exist, reuse them rather than adding duplicates, and add only any missing messages or `Escape` handling.

### Task group 1: Empty states and search keyboard navigation (`UX-05`, `UX-06`)

- [ ] E-01 Distinguish zero-match search states from empty-disk states and add `Escape`/`Enter` keyboard flows to `#runs-search` and `#pkg-search` in `src/pubrun/tui/widgets/sidebar.py` and `src/pubrun/tui/widgets/details.py`.
  - Depends on: none
  - Expected outcome: `RunsSidebar._render_tree` shows `"No runs match '<query>' (Esc to clear)"` when runs exist on disk; pressing `Escape` in `#runs-search` clears a non-empty query or returns focus to `#runs-tree` when empty; pressing `Enter` in `#runs-search` focuses `#runs-tree` and selects the first matched run; and `RunDetailsView` shows explicit empty-state messages for empty packages, zero package search matches, and zero subprocesses plus `Escape` handling on `#pkg-search`.
  - Execution state: pending

### Task group 2: TUI crash-diagnostics and diff regression-delta parity (`UX-07`)

- [ ] E-02 Surface compact crash root-cause diagnostics for failed, crashed, or interrupted runs in `RunDetailsView.update_general_pane` (`src/pubrun/tui/widgets/details.py`).
  - Depends on: E-01
  - Expected outcome: Selecting a failed, crashed, or interrupted run renders a `=== CRASH DIAGNOSIS ===` block using `pubrun.report.crash_diag.diagnose_run()` and `format_crash_banner(..., use_color=False)` with markup escaped, while completed and running runs omit the block.
  - Execution state: pending

- [ ] E-03 Render regression deltas (`phase_timing`, `data_files`, `contention`) and add a `Wrap: ON/OFF` toggle button in `DiffView` (`src/pubrun/tui/widgets/diff.py`).
  - Depends on: none
  - Expected outcome: `DiffView.run_difference()` calls `build_regression_deltas()` and `DiffView.render_diff_report()` renders active phase timing, semantic data-file, and contention delta sections; `#btn-toggle-diff-wrap` toggles `#diff-output-area.wrap` and re-renders the current diff report.
  - Execution state: pending

### Task group 3: Config provenance, markup-safe resources, and non-blocking loading feedback (`UX-08`, `UX-09`)

- [ ] E-04 Surface active environment-variable overrides in `ConfigPanel` (`src/pubrun/tui/widgets/config.py`), wrap plain-text updates in `rich.text.Text` inside `RunResourcesView` (`src/pubrun/tui/widgets/resources.py`), and defer heavy diff/prune execution past the loading paint in `src/pubrun/tui/widgets/diff.py` and `src/pubrun/tui/widgets/actions.py`.
  - Depends on: E-03
  - Expected outcome: `ConfigPanel.load_settings()` uses `resolve_config_with_provenance()` to display a banner listing active `env`-layer overrides for form fields and does not overwrite local `.pubrun.toml` keys with unedited env-overridden values; `RunResourcesView.display_run()` passes `rich.text.Text(...)` to `Static.update()` so brackets never trigger markup parsing; and `DiffView.run_difference()` / `ActionsPanel.run_bulk_prune()` let the loading message render before executing disk I/O (preserving synchronous test stability via Textual worker/call-later completion).
  - Execution state: pending

### Task group 4: Behavioral regression tests

- [ ] E-05 Add behavioral regression tests in `tests/test_tui_widgets.py` covering contextual empty states, `Escape`/`Enter` search navigation, TUI crash-diagnosis display, TUI diff regression deltas and wrap toggle, `ConfigPanel` env-override banner/preservation, and markup-safe `RunResourcesView`, then run all TUI test suites.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py` and `mypy` pass with zero failures, confirming `dri5dn` layout and modal guarantees remain intact alongside all new tests.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pubrun.report.crash_diag` and `pubrun.analysis.regression` are CLI/report/TUI-only standard-library modules; importing them inside TUI widgets never touches the `import pubrun` host path.
- `ConfigPanel` already uses `pubrun.config.load_local_config` and `resolve_config`; `resolve_config_with_provenance` lives in the same module (`src/pubrun/config.py`).
- All TUI widgets must escape untrusted or plain-text strings (via `rich.text.Text` or `_escape_markup`) before calling `Static.update()`.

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
   - In `RunsSidebar._render_tree`, when `self.all_runs` is non-empty and `filtered_runs` is empty, add a leaf `Text(f"No runs match '{filter_text.strip()}' (Esc to clear)", style="dim italic")`.
   - In `RunsSidebar`, handle `Key` (`escape`) when `#runs-search` is focused: clear `#runs-search` if non-empty, else focus `#runs-tree`; handle `Input.Submitted` on `#runs-search` to focus `#runs-tree` and select the first matched run if present.
   - In `RunDetailsView`, add empty-state `Static` banners (shown/hidden via `.display` toggle) above or in place of empty `#packages-table` (`"No packages recorded for this run."` vs `"No packages match '<query>'."`) and `#subprocesses-table` (`"No child subprocesses recorded for this run."`), plus `Escape` handling on `#pkg-search` to clear/unfocus.
   - Remediation Risk: Low.
2. **`src/pubrun/tui/widgets/details.py` (`UX-07` part 1):**
   - In `RunDetailsView.update_general_pane()`, for runs whose status is `failed`, `crashed`, `interrupted`, or `broken pipe`, invoke `pubrun.report.crash_diag.diagnose_run(r.run_dir, manifest=manifest, lock_data=r.lock_data, run_status=r.status)` inside a defensive `try/except`, and when `diag.get("applicable")` is true render a `=== CRASH DIAGNOSIS ===` section using `format_crash_banner(diag, run_ref=..., use_color=False)` escaped via `_escape_markup`.
   - Remediation Risk: Low.
3. **`src/pubrun/tui/widgets/diff.py` (`UX-07` part 2):**
   - In `DiffView.run_difference()`, call `build_regression_deltas(manifest_a, manifest_b, run_dir_a=Path(str(run_dir_a)), run_dir_b=Path(str(run_dir_b)), include_git_diff=False)` and pass `extensions` into `render_diff_report()`.
   - Render active `phase_timing`, `data_files`, and `contention` sections clearly in `DiffView.render_diff_report()` using Rich `Text` styling consistent with the existing added/removed/modified palette.
   - Cache the latest rendered diff report and add `#btn-toggle-diff-wrap` (`"Wrap: OFF"` / `"Wrap: ON"`) in `#diff-actions-row` that toggles `#diff-output-area.wrap` and re-renders if a report is present.
   - Remediation Risk: Low.
4. **`src/pubrun/tui/widgets/config.py`, `src/pubrun/tui/widgets/resources.py`, `src/pubrun/tui/widgets/diff.py`, and `src/pubrun/tui/widgets/actions.py` (`UX-08`, `UX-09`):**
   - In `ConfigPanel.load_settings()`, call `resolve_config_with_provenance()` and record which form fields come from the `"env"` layer (plus their initial loaded values). Show a concise `#cfg-env-notice` `Static` banner when any displayed field is overridden by an environment variable, and in `save_settings()` omit writing an env-overridden key into `.pubrun.toml` unless the user actually modified that field from its loaded value.
   - In `RunResourcesView.display_run()`, wrap all plain-text messages passed to `Static.update()` in `rich.text.Text(...)`.
   - In `DiffView.run_difference()` and `ActionsPanel.run_bulk_prune()`, schedule the compute step via `self.call_after_refresh(...)` (or Textual `run_worker(..., thread=True)` with `call_from_thread` UI updates) so `"Computing semantic difference..."` and `"Scanning runs for pruning..."` actually paint before disk I/O runs, while staying deterministic under `pilot.pause()` in tests.
   - Remediation Risk: Low.

## Deferred / out of scope (with reason)

- Multi-root TUI switcher and interactive bundle wizard (`UX-17`) remain deferred at Set level (`6ypa0q`).
  - Carrier: 6ypa0q

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Run `python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py` and paste actual output.
- Run `mypy` and paste actual output.

## Spec / documentation sync

N/A for external docs: TUI improvements align with existing CLI crash diagnostics, diff regression deltas, and config provenance documented in `docs/cli.md` and `docs/configuration.md`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py -k "empty or search"` proving zero-match sidebar search distinguishes active filter from empty disk, `Escape`/`Enter` work on `#runs-search` and `#pkg-search`, and empty package/subprocess tables display contextual messages.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py -k "crash"` showing `RunDetailsView` renders the crash root-cause diagnosis on a failed/crashed run (and omits it on a completed run).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py tests/test_tui_bugs.py -k "diff"` verifying `DiffView` renders phase timing / data-file / contention deltas when present and `#btn-toggle-diff-wrap` toggles wrapping cleanly.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted output from `python -m pytest tests/test_tui_widgets.py -k "env_override or resources or markup"` proving `ConfigPanel` surfaces env-override provenance without silently baking untouched env values into `.pubrun.toml` and `RunResourcesView` safely renders bracketed text via `rich.text.Text`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted output from `python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py` (naming passing tests for `RunsSidebar`, `RunDetailsView`, `DiffView`, `ConfigPanel`, and `RunResourcesView` plus `dri5dn` responsive-layout and modal regressions) and `mypy` on `src/pubrun/tui/` both exiting `0` with zero failures.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This plan requires explicit human approval (`- Status: approved`), zero open blocking questions, and `dri5dn` at `executed` before execution. Do not auto-execute. When approved, execute each `E-*` item, verify every `V-*` item in a separate pass with pasted actual runner outputs, commit only scoped paths via `aw commit` (justifying any deviation with `--scope-reason` or `--scope-ack`), never push, and complete the terminal lifecycle transition into `.aw/records/plans/executed/` through `aw ipd finalize` (owned by the runner when executed in a runner lane, or by the executor when run interactively).
