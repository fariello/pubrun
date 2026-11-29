# IPD: Fix TUI markup crashes, prune safety, live refresh, and verify set

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/tui/app.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/config.py, src/pubrun/tui/widgets/diff.py, src/pubrun/tui/widgets/viewer.py, src/pubrun/tui/widgets/resources.py, tests/test_tui_bugs.py
- Item-Dependencies: executed:t2hiym, executed:ohej4n, executed:gjtlc8, executed:hm25wu, executed:4bmoz0, executed:jgjmr4, executed:d4fpad
- Status: to-review
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-bugs
- Order: 8
- Highest E allocated: 05
- Author: Antigravity
- Id: yr2aww

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 6 changes plus whole-Set verification.

## Goal

Fix six verified correctness defects across the Textual User Interface (TUI) (`BUG-47` through `BUG-52`) — Rich/Textual markup crashes and stripped labels, destructive bulk-prune/delete TOCTOU and non-atomic archive safety, `pubrun exec` rerun command formatting, malformed config/metric crashes, cross-tab stale live-run refresh, and symlink/size guards on `events.jsonl` — and execute the whole-Set `python -m pytest` and three-platform `mypy` verification for Set `a1128-bugs`.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Eliminate Rich/Textual `MarkupError` crashes and stripped UI text

- [ ] E-01 Escape or wrap dynamic and bracket-bearing strings in `rich.text.Text(...)` or `markup=False` across `src/pubrun/tui/widgets/details.py` (`DataTable`), `actions.py` (`app.notify`, `ConfirmDeleteModal`, `ConfirmBulkPruneModal`), `config.py` (`app.notify`, `_SELECT_OPTIONS`, `Label`, `Static`, `Checkbox`), `diff.py` (`Select`), `viewer.py` (`Select`), and `resources.py` (error fallback) (`BUG-47`), with regression tests in `tests/test_tui_bugs.py`.
  - Depends on: none
  - Expected outcome: Subprocess commands, paths, exception messages, and run IDs containing `[/...]` never raise `MarkupError`; and `[REDACTED]`, `[imports].mode`, and `[core].auto_start` render verbatim in notifications and the Config tab.
  - Execution state: pending

### Task group 2: Fix bulk-prune/delete TOCTOU, atomic archive confinement, and `exec` rerun command

- [ ] E-02 Snapshot confirmed candidate `run_dir` paths for bulk prune and single-run delete, write archives atomically via temp file + `os.replace()` with symlink/parent confinement, and honor `lock_data["exec_wrapper"] is True` in `_build_rerun_command` in `src/pubrun/tui/widgets/actions.py` (`BUG-48`, `BUG-49`), with regression tests in `tests/test_tui_bugs.py`.
  - Depends on: E-01
  - Expected outcome: Bulk prune deletes only the exact runs counted in `ConfirmBulkPruneModal`; single-run delete removes only the confirmed run; failed zip writes leave no partial archive and symlinked run dirs are rejected; and `pubrun exec` lock rerun commands omit the bogus `"python"` prefix.
  - Execution state: pending

### Task group 3: Guard malformed config/metrics and `events.jsonl` symlink/size bounds

- [ ] E-03 Harden config regex parsing in `src/pubrun/tui/widgets/config.py`, numeric metric formatting in `src/pubrun/tui/widgets/details.py`, and symlink/read-bound checks for `events.jsonl` in `src/pubrun/tui/widgets/resources.py` (`BUG-50`, `BUG-52`), with regression tests in `tests/test_tui_bugs.py`.
  - Depends on: E-01
  - Expected outcome: Non-string `sensitive_keys_regex` (e.g., a TOML list) and non-numeric `peak_rss_bytes` / `peak_cpu_percent` / `memory_total_bytes` render safely without crashing; and `RunResourcesView` refuses symlinked `events.jsonl` and bounds unbounded log reads.
  - Execution state: pending

### Task group 4: Sync cross-tab state on live-run completion and rescan `run_dir` on LogViewer refresh

- [ ] E-04 Notify `PubrunTUIApp` (`src/pubrun/tui/app.py`) when `RunDetailsView.refresh_live_metrics` (`src/pubrun/tui/widgets/details.py`) detects a running run has finished (updating `selected_run_info`, dirtying lazy tabs, and refreshing sidebar + `DiffView`), and rescan `self.run_dir` on `#btn-refresh-log` in `LogViewer.on_button_pressed` (`src/pubrun/tui/widgets/viewer.py`) (`BUG-51`), with regression tests in `tests/test_tui_bugs.py`.
  - Depends on: E-01
  - Expected outcome: When an active run finishes while selected, switching to `Actions`, `Resources`, `Sidebar`, or `Diff` immediately reflects the finalized state; and clicking Refresh in `LogViewer` discovers newly created `stdout.log` / `stderr.log` / `events.jsonl` files.
  - Execution state: pending

### Task group 5: Whole-Set verification for Set `a1128-bugs`

- [ ] E-05 Run TUI tests, full repository test suite (`python -m pytest`), and three-platform static type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) to verify the entire `a1128-bugs` Set.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py`, full `python -m pytest`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin` all exit 0 with zero failures.
  - Execution state: pending

## Project conventions discovered (Step 0)

- TUI tests use Textual's async `run_test()` harness (`pytest.importorskip("textual")`); note `run_test(notifications=True)` is required to exercise `Toast.render()` markup parsing.
- CI runs `mypy`, `mypy --platform win32`, and `mypy --platform darwin` as mandatory gates (`CONTRIBUTING.md`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-47 | High | Low (Functionality) | QA / Usability | `tui/widgets/details.py`, `actions.py`, `config.py`, `diff.py`, `viewer.py`, `resources.py`: unescaped Rich/Textual markup in `DataTable`, `app.notify`, `Select`, `Label`, `Static`, `Checkbox`, `ConfirmDeleteModal`, and error fallback crashes on `[/...]` strings and silently strips `[REDACTED]`, `[imports]`, and `[core]`. |
| BUG-48 | High | Low (Functionality) | Data Integrity | `tui/widgets/actions.py` (`on_button_pressed`, `handle_bulk_prune_confirm`, `handle_deletion_result`, `archive_selected_run`): bulk prune re-scans via `clean_runs` instead of deleting confirmed candidates (TOCTOU); single-run delete reads mutable `self.run_info`; archive overwrites target zip non-atomically and does not reject symlinked `run_dir`. |
| BUG-49 | High | Low (Functionality) | QA Engineer | `tui/widgets/actions.py` (`_build_rerun_command`, `ActionsPanel.display_run`): ignores `lock_data["exec_wrapper"]` and unconditionally prepends `"python"` to non-Python `pubrun exec` commands. |
| BUG-50 | High | Low (Functionality) | QA Engineer | `tui/widgets/config.py` (`ConfigPanel.load_settings`) & `tui/widgets/details.py` (`RunDetailsView.update_general_pane`): assigns non-string `sensitive_keys_regex` directly to `Input.value` (crashing `on_mount` with `AttributeError`) and formats raw `peak_rss_bytes`/`peak_cpu_percent`/`memory_total_bytes` without `_as_float` validation. |
| BUG-51 | High | Low (Functionality) | Usability / QA | `tui/widgets/details.py` (`RunDetailsView.refresh_live_metrics`), `tui/app.py`, `tui/widgets/viewer.py` (`LogViewer.on_button_pressed`): live-run completion never updates `app.selected_run_info`, lazy tabs, sidebar, or diff dropdowns; and `LogViewer` Refresh never rescans `run_dir` for newly created log files. |
| BUG-52 | Medium | Low (Security) | Security / QA | `tui/widgets/resources.py` (`RunResourcesView.display_run`): calls `read_resource_series(events)` with no symlink check or byte/line cap on `events.jsonl`, unlike `viewer.py` and `regression.py`. |

## Proposed changes (ordered, validatable)

1. **`tui/widgets/{details,actions,config,diff,viewer,resources}.py` (Remediation Risk: Low — Functionality):** Wrap dynamic/bracketed strings in `rich.text.Text(...)` for `DataTable.add_row`, `Select` option prompts, `Label`, `Static`, `Checkbox`, and `body.update` error fallbacks; pass `markup=False` to all dynamic or `[REDACTED]` `self.app.notify(...)` calls.
2. **`src/pubrun/tui/widgets/actions.py` (Remediation Risk: Low — Functionality):** Bind the exact confirmed candidate `run_dir` list into the `ConfirmBulkPruneModal` callback (deleting only those directories via `safe_delete_run_dir`) and bind the confirmed `run_dir` in `ConfirmDeleteModal`'s callback. In `archive_selected_run`, reject symlinked `r.run_dir`, verify parent confinement, write to a temp file in `archive_dir`, and atomically `os.replace()` on success (unlinking temp file on failure). In `_build_rerun_command`, omit `"python"` when `lock_data.get("exec_wrapper") is True`, and fall back to lock-based rerun command whenever `rerun_cmd == "-"`.
3. **`src/pubrun/tui/widgets/{config,details,resources}.py` (Remediation Risk: Low — Functionality/Security):** Validate `isinstance(raw_rx, str)` before assigning `#cfg-sensitive-regex` in `ConfigPanel.load_settings`. Route `peak_rss`, `peak_cpu`, and `memory_total_bytes` through `_as_float` in `update_general_pane`. Reject `events.is_symlink()` and enforce bounded tail reading in `RunResourcesView.display_run`.
4. **`src/pubrun/tui/app.py`, `src/pubrun/tui/widgets/{details,viewer}.py` (Remediation Risk: Low — Functionality):** Post a run-finalized message from `RunDetailsView.refresh_live_metrics` when `refreshed.status != STATUS_RUNNING` so `PubrunTUIApp` updates `selected_run_info`, marks `_LAZY_RUN_TABS` dirty, and refreshes sidebar + `DiffView`. In `LogViewer.on_button_pressed("#btn-refresh-log")`, rescan `self.run_dir`, refresh dropdown options while preserving current selection (or selecting the first newly discovered log), and reload.

## Deferred / out of scope (with reason)

- `BUG-53`: Moving synchronous TUI I/O and subprocess calls (`copy_to_clipboard`, `archive_selected_run`, `run_bulk_prune`, `refresh_live_metrics`, `read_resource_series`) onto Textual `@work(thread=True)` worker threads with stale-selection guards — deferred with Remediation Risk **Medium-High** on **Complexity** and **Functionality** (widget thread-safety and test-harness timing sensitivity across Textual versions). The low-risk symlink and read-bound guard in `resources.py` is included in `E-03` (`BUG-52`).
  - Carrier-Declined: deferred in Set `a1128-bugs` due to Medium-High Complexity and Functionality Remediation Risk (Textual widget thread-safety and test-harness timing sensitivity across Textual versions); low-risk symlink and read-bound guard is already included in `E-03` (`BUG-52`).

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Add behavioral regression tests in `tests/test_tui_bugs.py` covering `DataTable` `[/]` commands/paths, `run_test(notifications=True)` with `[/bad]` prune criteria and `[REDACTED]` copy toast, `ConfigPanel` rendered text preserving `[imports].mode`/`[core].auto_start`/`[REDACTED]` and surviving list `sensitive_keys_regex`, `DiffView` `[/bar].py` script, `RunResourcesView` `[/bad]` exception and symlinked `events.jsonl`, bulk prune TOCTOU ignoring a newly added run after preview, failed zip write preserving existing archive without partial `.zip`, `_build_rerun_command` with `exec_wrapper=True`, `update_general_pane` malformed numeric fields, live-run completion updating `tab-actions`, and `LogViewer` Refresh discovering a newly created `stdout.log`.
- Whole-Set validation: `python -m pytest`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

N/A — TUI bug fixes restoring safe rendering, confirmed-only destructive actions, and live refresh behavior.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `python -m pytest tests/test_tui_bugs.py -v` output showing passing tests for `DataTable` `[/]`, `run_test(notifications=True)` toast markup safety + `[REDACTED]`, and `ConfigPanel` `[imports].mode` / `[core].auto_start` labels.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `python -m pytest tests/test_tui_bugs.py -v` output showing passing tests for bulk-prune TOCTOU isolation, atomic archive rollback, and `_build_rerun_command` with `exec_wrapper=True`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `python -m pytest tests/test_tui_bugs.py -v` output showing passing tests for list `sensitive_keys_regex`, malformed resource/hardware numbers, and symlinked `events.jsonl` rejection.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `python -m pytest tests/test_tui_bugs.py -v` output showing passing tests for live-run completion updating `Actions` / `selected_run_info` and `LogViewer` Refresh discovering a newly created `stdout.log`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste full output of `python -m pytest`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin` showing exit code 0 across the entire repository.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`) and resolution of all blocking open questions are required before executing this plan. Scope fence: edits are declared by `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified at finalize time (`--scope-reason` / `--scope-ack`). You MUST paste the actual runner output for every `V-*` item (never claim un-run success), commit only changed paths through `aw commit <plan> -- <paths>`, and never push without explicit human instruction. Lifecycle transition: once every `E-*` is `performed` and every `V-*` is `pass`, finalize via `aw ipd finalize` (owned by the runner when run by a runner, or by the executor when run standalone; never hand-roll `git mv` to `executed/`).
