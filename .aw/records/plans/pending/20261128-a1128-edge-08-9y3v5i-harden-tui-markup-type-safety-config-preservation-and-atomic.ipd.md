# IPD: Harden TUI markup type safety config preservation and atomic archiving

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/diff.py, src/pubrun/tui/widgets/viewer.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/resources.py, src/pubrun/tui/widgets/config.py, src/pubrun/tui/widgets/sidebar.py, tests/test_tui_bugs.py
- Item-Dependencies: none
- Status: to-review
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 8
- Highest E allocated: 05
- Author: Antigravity
- Id: 9y3v5i

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering Textual/Rich markup injection, widget type safety, malformed `.pubrun.toml` preservation, and atomic symlink-safe archiving.

## Goal

Prevent Rich/Textual `MarkupError` startup and render crashes on valid filenames and command arguments containing brackets (`[/]`, `[gpu=0:1]`), harden TUI widgets against non-string lock `run_id`/`hostname` and non-numeric manifest fields, stop `ConfigPanel.save_settings` from silently wiping malformed `.pubrun.toml` files, and make `archive_selected_run` atomic and resilient to symlink loops and name collisions.

```mermaid
flowchart TD
    SAVE[ConfigPanel.save_settings] --> EXISTS{.pubrun.toml exists on disk?}
    EXISTS -->|No| WRITE[Merge and write atomically]
    EXISTS -->|Yes| PARSE{Strict tomllib.loads succeeds?}
    PARSE -->|No| ABORT[Notify error and refuse overwrite]
    PARSE -->|Yes| WRITE
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item covers one focused change and its matching `V-*` item verifies concrete pasted evidence. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Markup injection and widget type-safety hardening

- [ ] E-01 Neutralize Rich/Textual markup in `DataTable` cells and harden numeric and hostname coercion in `src/pubrun/tui/widgets/details.py`.
  - Depends on: none
  - Expected outcome: `update_packages_pane` and `update_subprocesses_pane` wrap untrusted cell strings in `rich.text.Text(...)` so `[/]` or `[red]` never triggers `MarkupError` or styling injection; `update_general_pane` validates numeric `peak_rss_bytes`, `peak_cpu_percent`, and `memory_total_bytes` through a finite-float helper (rejecting strings/bools/dicts) and coerces `hostname_val` to `str` before escaping.
  - Execution state: pending

- [ ] E-02 Neutralize Textual markup and non-string `run_id` crashes across `src/pubrun/tui/widgets/diff.py`, `src/pubrun/tui/widgets/viewer.py`, `src/pubrun/tui/widgets/resources.py`, and `src/pubrun/tui/widgets/sidebar.py`.
  - Depends on: none
  - Expected outcome: `DiffView.populate_dropdowns` and `LogViewer.display_run_logs` pass `rich.text.Text(...)` labels to `Select` options (preventing startup crashes on scripts/logs like `train[gpu=0:1].py` or `[rank=0:1].log`); `RunResourcesView.display_run`'s error fallback updates `Static` with `rich.text.Text(...)` (or escaped markup); and `RunsSidebar._render_tree` and `DiffView.populate_dropdowns` coerce `r.run_id` safely to `str` before `.lower()` or `[:8]`.
  - Execution state: pending

### Task group 2: Config preservation and atomic archiving

- [ ] E-03 Guard `ConfigPanel.load_settings` against non-string `sensitive_keys_regex` and refuse to overwrite malformed `.pubrun.toml` in `ConfigPanel.save_settings` in `src/pubrun/tui/widgets/config.py`.
  - Depends on: none
  - Expected outcome: Non-string `redaction.sensitive_keys_regex` does not crash `ConfigPanel.on_mount()`; when `.pubrun.toml` already exists on disk and strict `tomllib.loads` fails (syntax error or non-UTF-8), `save_settings` notifies the user and aborts without overwriting custom sections.
  - Execution state: pending

- [ ] E-04 Neutralize `ConfirmDeleteModal` markup, handle non-string `run_id`, and make `ActionsPanel.archive_selected_run` atomic and symlink-loop-safe in `src/pubrun/tui/widgets/actions.py`.
  - Depends on: none
  - Expected outcome: `ConfirmDeleteModal.compose` passes `rich.text.Text(...)` (or `markup=False`) to `Label` and both `ConfirmDeleteModal.compose` and `ActionsPanel.handle_deletion_result` coerce `r.run_id` to `str`; `archive_selected_run` writes to a temporary file in `archive_dir` and unlinks it on error before `os.replace`, catches `(OSError, ValueError)` on `file_p.resolve()` (surviving symlink loops), and disambiguates colliding `safe_stem` archive filenames instead of silently overwriting another run's archive.
  - Execution state: pending

### Task group 3: Behavior-based regression tests and validation

- [ ] E-05 Add behavior-based regression tests in `tests/test_tui_bugs.py` and run targeted `pytest` and `mypy`.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: Regression tests verify every TUI markup, type-safety, config-preservation, and archiving fix and pass alongside existing TUI suites and `mypy`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/tui/` is an optional extra (`pip install -e ".[tui]"`); tests skip cleanly when `textual` is not installed (`pytest.importorskip("textual")`), while unit helpers can be tested with or without Textual.
- Never parse untrusted run metadata, filenames, or command strings as Rich/Textual markup.
- Tests exercise observable widget behavior and file outputs; no code-pinning tests.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-58 | High | Low (usability) | QA / Security Engineer | `src/pubrun/tui/widgets/details.py` (`update_packages_pane`, `update_subprocesses_pane`): raw strings containing `[/]` (e.g., `grep '[/]'`) crash the TUI event loop with `rich.errors.MarkupError` in `DataTable.add_row`. |
| EC-59 | High | Low (usability) | QA / Security Engineer | `src/pubrun/tui/widgets/diff.py`, `viewer.py`, `actions.py`, `resources.py`: valid filenames or error text containing `[gpu=0:1]` or `[/]` crash `Select`, `Label`, and `Static.update` with `MarkupError` (including immediately on TUI mount in `DiffView.populate_dropdowns`). |
| EC-60 | High | Low (functionality) | QA Engineer | `src/pubrun/tui/widgets/details.py` (`update_general_pane`): non-numeric `peak_rss_bytes`/`peak_cpu_percent`/`memory_total_bytes` or non-string lock `hostname` raise `TypeError`/`ValueError`, crashing the TUI when viewing the run. |
| EC-61 | High | Low (functionality) | QA Engineer | `src/pubrun/tui/widgets/sidebar.py`, `diff.py`, `actions.py`: non-string lock `run_id` (e.g. `12345678`) crashes `RunsSidebar.on_mount()`, search filtering, diff dropdowns, and delete modal with `TypeError`/`AttributeError`. |
| EC-62 | High | Low (functionality) | QA Engineer | `src/pubrun/tui/widgets/config.py` (`ConfigPanel.save_settings`): when `.pubrun.toml` has a syntax or UTF-8 error, `load_local_config()` returns `None` and `save_settings` silently overwrites `.pubrun.toml` with only 5 TUI sections, wiping all other user configuration. |
| EC-63 | Medium | Low (functionality) | QA Engineer | `src/pubrun/tui/widgets/config.py` (`ConfigPanel.load_settings`): non-string `redaction.sensitive_keys_regex` crashes `ConfigPanel.on_mount()` with `AttributeError`. |
| EC-64 | Medium | Low (functionality) | QA Engineer | `src/pubrun/tui/widgets/actions.py` (`ActionsPanel.archive_selected_run`): writes `.zip` non-atomically (leaving truncated zips on failure), silently overwrites colliding `safe_stem` archives, and catches only `ValueError` instead of `(OSError, ValueError)` on symlink loops (`ELOOP`). |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/tui/widgets/details.py`:** Wrap cell values in `rich.text.Text(...)` inside `update_packages_pane` and `update_subprocesses_pane`. Guard `peak_rss_bytes`, `peak_cpu_percent`, and `memory_total_bytes` with a finite-float coercion helper (rejecting strings/bools/dicts/NaN/Inf) and coerce `hostname_val` to `str` before `_escape_markup`.
2. **`src/pubrun/tui/widgets/diff.py`, `viewer.py`, `resources.py`, `sidebar.py`:** Pass `rich.text.Text(...)` labels to `Select` options in `DiffView.populate_dropdowns` and `LogViewer.display_run_logs`. Pass `rich.text.Text(...)` to `body.update(...)` in `RunResourcesView.display_run`'s exception handler. Coerce `r.run_id` safely to `str` before `.lower()` or `[:8]` in `RunsSidebar._render_tree` and `DiffView.populate_dropdowns`.
3. **`src/pubrun/tui/widgets/config.py`:** Validate `isinstance(raw_regex, str)` in `ConfigPanel.load_settings`. In `ConfigPanel.save_settings`, if `target_path.is_file()`, parse it strictly with `tomllib.loads` first; on `OSError`, `UnicodeDecodeError`, or TOML parse error, notify the user and return without modifying disk.
4. **`src/pubrun/tui/widgets/actions.py`:** Coerce `r.run_id` to `str` in `ConfirmDeleteModal.compose` and `ActionsPanel.handle_deletion_result`, and pass `rich.text.Text(...)` (or `markup=False`) to `Label` in `ConfirmDeleteModal.compose`. In `archive_selected_run`, write to a unique temp file in `archive_dir` with cleanup on exception before `os.replace`, catch `(OSError, ValueError)` around `file_p.resolve()`, and disambiguate colliding `safe_stem` archive paths (e.g., appending a short directory-name/numeric suffix when `zip_path.exists()`).
5. **`tests/test_tui_bugs.py`:** Add regression tests covering every defect above.

## Deferred / out of scope (with reason)

None.

## Scope check

- Over-scope: none.
- Under-scope: none for this subsystem.

## Required tests / validation

Run `python -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py` and `mypy src/pubrun/tui/`.

## Spec / documentation sync

N/A: changes fix widget crash and data-loss edge cases within existing TUI behavior.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/tui/widgets/details.py` and pasted `pytest` output confirming `[/]` in subprocess/package cells renders without `MarkupError` and non-numeric manifest fields / non-string lock `hostname` do not crash `update_general_pane`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff` for `diff.py`, `viewer.py`, `resources.py`, and `sidebar.py`, plus pasted `pytest` output confirming `[gpu=0:1].py`, `[rank=0:1].log`, `[/]` exception text, and non-string `run_id` render cleanly without crashing.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/tui/widgets/config.py` and pasted `pytest` output confirming non-string `sensitive_keys_regex` loads cleanly and `save_settings` refuses to overwrite a malformed `.pubrun.toml`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/tui/widgets/actions.py` and pasted `pytest` output confirming `[a=b:c]` in `ConfirmDeleteModal`, atomic temp-file archive creation with cleanup on error, symlink-loop survival, and collision disambiguation.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted `pytest` and `mypy` runner output across `tests/test_tui*.py` and `src/pubrun/tui/` showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan. Do not execute until `Status: approved` is set by a human reviewer and all blocking open questions are resolved.

Execution contract:
- Scope fence: edits are declared under `- Scope-Paths:`; any out-of-scope file modified or declared file left unmodified must be justified at finalize with `--scope-reason` or `--scope-ack`.
- Honesty rule: you MUST run every required test and check and paste the actual runner output into `Observed evidence:`; never claim tests or checks passed without running them.
- Commits and push: commit only the paths you modified via `aw commit <plan> -- <paths>`; never push without an explicit human directive.
- Lifecycle transition: once all `E-*` items are `performed` and all `V-*` items are `pass`, the plan must be finalized to `.aw/records/plans/executed/` via `aw ipd finalize`. When executed by a runner, the runner owns `aw ipd finalize`; when executed manually, the executor runs `aw ipd finalize`.
