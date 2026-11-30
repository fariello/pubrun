# IPD: Fix TUI markup crashes, prune safety, live refresh, and verify set

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/tui/app.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/config.py, src/pubrun/tui/widgets/diff.py, src/pubrun/tui/widgets/viewer.py, src/pubrun/tui/widgets/resources.py, tests/test_tui_bugs.py, tests/test_tui_widgets.py
- Item-Dependencies: executed:t2hiym, executed:ohej4n, executed:gjtlc8, executed:hm25wu, executed:4bmoz0, executed:jgjmr4, executed:d4fpad
- Status: executed
- Readiness: go-pending-approval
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

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: yr2aww verified (set a1128-bugs, attempt 1). [Scope reconciliation - in-scope-unmodified src/pubrun/tui/widgets/diff.py: declared-but-unmodified (auto-acknowledged by aw agy run)]
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity (Gemini 4 Neon)): APPROVE WITH REVISIONS APPLIED; PR-201..PR-207
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 6 changes plus whole-Set verification.

## Goal

Fix six verified correctness defects across the Textual User Interface (TUI) (`BUG-47` through `BUG-52`), and execute whole-Set `python -m pytest` and three-platform `mypy` verification for Set `a1128-bugs`. The six defects cover Rich/Textual markup crashes and stripped labels, destructive bulk-prune and single-run delete time-of-check to time-of-use (TOCTOU) races and non-atomic archive writes, `pubrun exec` rerun command formatting, malformed configuration and metric crashes, cross-tab stale live-run refresh, and symlink plus read-size guards on `events.jsonl`.

Live-run completion cross-tab synchronization flow (`E-04`):

```mermaid
flowchart TD
    T["RunDetailsView.refresh_live_metrics"] --> R{"refreshed.status == STATUS_RUNNING?"}
    R -->|yes| G["Update RunDetailsView.run_info and update_general_pane"]
    R -->|no| D["RunDetailsView.display_run(refreshed)"]
    D --> P["Post RunDetailsView.RunFinalized(refreshed)"]
    P --> H["PubrunTUIApp.on_run_finalized"]
    H --> S{"selected_run_info matches run_dir?"}
    S -->|no| I["Ignore stale message"]
    S -->|yes| U["Reload RunsSidebar and DiffView silently; update selected_run_info; dirty _LAZY_RUN_TABS except tab-details"]
    U --> A{"active tab in _dirty_tabs?"}
    A -->|yes| M["Call _render_tab(active_tab) immediately"]
    A -->|no| L["Defer render until tab is activated"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Eliminate Rich/Textual `MarkupError` crashes and stripped TUI text

- [x] E-01 Escape or wrap dynamic and bracket-bearing strings in `rich.text.Text(...)` or `markup=False` across `src/pubrun/tui/widgets/details.py`, `src/pubrun/tui/widgets/actions.py`, `src/pubrun/tui/widgets/config.py`, `src/pubrun/tui/widgets/diff.py`, `src/pubrun/tui/widgets/viewer.py`, and `src/pubrun/tui/widgets/resources.py` (`BUG-47`), with regression tests in `tests/test_tui_bugs.py`.
  - Depends on: none
  - Contract:
    - `src/pubrun/tui/widgets/details.py`: import `rich.text.Text` inside the existing `try/except ImportError` guard (`details.py:10-27`) so zero-dependency imports without `textual`/`rich` stay intact; wrap cell strings in `Text(...)` in `RunDetailsView.update_packages_pane` and `RunDetailsView.update_subprocesses_pane`.
    - `src/pubrun/tui/widgets/actions.py`: wrap dynamic label text in `Text(...)` (or `markup=False`) in `ConfirmDeleteModal.compose` and `ConfirmBulkPruneModal.compose`; pass `markup=False` to every dynamic or `[REDACTED]`-bearing `self.app.notify(...)` call in `ActionsPanel` (`on_button_pressed`, `archive_selected_run`, `handle_deletion_result`, `run_bulk_prune`).
    - `src/pubrun/tui/widgets/config.py`: wrap bracket-bearing option and label text in `Text(...)` (or `markup=False`) in `_SELECT_OPTIONS["cfg-redact-repr"]` (`"Redacted [REDACTED]"`), `ConfigPanel.compose` (`Label` for `[imports].mode`, `Static` hint for `[imports].mode` / `[core].auto_start`, and `Checkbox` for `[core].auto_start`); pass `markup=False` to all dynamic `self.app.notify(...)` calls in `_set_select`, `load_settings`, and `save_settings`.
    - `src/pubrun/tui/widgets/diff.py`: wrap each option prompt in `Text(...)` in `DiffView.populate_dropdowns`.
    - `src/pubrun/tui/widgets/viewer.py`: wrap each log filename option prompt in `Text(f.name)` in `LogViewer.display_run_logs` (and in `#btn-refresh-log` rescan).
    - `src/pubrun/tui/widgets/resources.py`: construct `#resources-body` with `markup=False` or wrap error-fallback and status updates in `Text(...)` in `RunResourcesView.display_run` so bracketed exception text (such as `[/bad]`) never raises `MarkupError`.
  - Expected outcome: Subprocess commands, package locations, script names, log filenames, exception messages, prune criteria, and run IDs containing `[/...]` never raise `MarkupError`, and `[REDACTED]`, `[imports].mode`, and `[core].auto_start` render verbatim in notifications and the Config tab.
  - Execution state: performed

### Task group 2: Fix bulk-prune/delete TOCTOU, atomic archive confinement, and `exec` rerun command

- [x] E-02 Snapshot confirmed candidate `run_dir` paths for bulk prune and single-run delete, write archives atomically via temporary file plus `os.replace()` with symlink and parent confinement, honor `lock_data["exec_wrapper"] is True` in `_build_rerun_command` and lock fallback in `ActionsPanel.display_run` in `src/pubrun/tui/widgets/actions.py` (`BUG-48`, `BUG-49`), update affected expectations in `tests/test_tui_widgets.py`, and add regression tests in `tests/test_tui_bugs.py`.
  - Depends on: E-01
  - Contract:
    - Bulk prune TOCTOU (`ActionsPanel.on_button_pressed`, `ActionsPanel.handle_bulk_prune_confirm`): bind the exact previewed `candidates` snapshot into the `ConfirmBulkPruneModal` callback (keeping `handle_bulk_prune_confirm(self, confirmed: Optional[bool], candidates: Optional[List[RunInfo]] = None)` compatible). On confirmation, delete only those snapshotted `r.run_dir` entries via `safe_delete_run_dir(r.run_dir, base_dir)` (never re-scanning via `clean_runs`), log per-run deleted/skipped outcomes to `#cleanup-log-output`, clear `self.display_run(None)` if `self.run_info` was among the deleted directories, notify completion (`markup=False`), and post `_refresh_sidebar_message(self.app)`. Keep `#btn-prune-dry` / `run_bulk_prune(dry_run=True)` calling `clean_runs(..., dry_run=True)` under `redirect_stdout`/`redirect_stderr`.
    - Single-run delete TOCTOU (`ActionsPanel.on_button_pressed`, `ActionsPanel.handle_deletion_result`): snapshot `target_run = self.run_info` when opening `ConfirmDeleteModal` and pass it into `handle_deletion_result(self, confirmed: Optional[bool], target_run: Optional[RunInfo] = None)` (defaulting to `self.run_info` when `target_run is None` so direct callers such as `tests/test_tui_widgets.py::TestSafeDeleteGuardsAndLabels` remain compatible). Only clear `self.display_run(None)` when `self.run_info is not None and self.run_info.run_dir == run_dir`.
    - Atomic archive and confinement (`ActionsPanel.archive_selected_run`): before creating any archive file, reject symlinked `r.run_dir` (`r.run_dir.is_symlink()` or `not r.run_dir.is_dir()`) and reject `r.run_dir` outside `base_dir` (`r.run_dir.resolve().parent != base_dir.resolve()`) with an `"Archive failed: ..."` error notification (`markup=False`), leaving no `.zip` and leaving `r.run_dir` untouched. Also refuse symlinked `archive_dir` or `zip_path`. Write the zip into a unique temporary file in `archive_dir` and commit it via `os.replace(tmp_zip_path, zip_path)` only after `ZipFile` closes cleanly; unlink the temp file in `finally` if replacement did not succeed.
    - `exec` rerun command (`_build_rerun_command`, `ActionsPanel.display_run`): when `lock_data.get("exec_wrapper") is True`, omit the `"python"` prefix and return `"-"` if `tokens` is empty (never emitting `"cd <cwd> && "` or `""`). In `ActionsPanel.display_run`, fall back to `_build_rerun_command(run_info.lock_data)` whenever `rerun_cmd == "-"` and `run_info.lock_data` is present (not only when `manifest` is absent).
    - Existing test alignment (`tests/test_tui_widgets.py`): update `TestBulkPruneConfirmationAndStderr.test_execute_prune_opens_modal_cancel_preserves_confirm_deletes_and_captures_stderr` so `clean_runs` stderr capture is asserted via `#btn-prune-dry` while `#btn-confirm-bulk-prune` verifies exact confirmed-candidate deletion, and update `TestSafeDeleteGuardsAndLabels.test_handle_deletion_and_archive_delete_raw_refuse_symlink_escape_and_remote_lock` so `sym_info` and `outside_info` assert upfront `"Archive failed: ..."` (with no `.zip` created) while `remote_info` and `active_info` continue asserting `"Deletion failed: ..."`.
  - Expected outcome: Bulk prune deletes only the exact runs counted in `ConfirmBulkPruneModal`; single-run delete removes only the confirmed run; failed zip writes preserve any existing archive and leave no partial `.zip`; symlinked or out-of-root `run_dir` paths are rejected before archiving; and `pubrun exec` lock rerun commands omit `"python"` and fall back from empty manifest `rerun_command` values.
  - Execution state: performed

### Task group 3: Guard malformed config/metrics and `events.jsonl` symlink/size bounds

- [x] E-03 Harden config regex parsing in `src/pubrun/tui/widgets/config.py`, numeric metric formatting in `src/pubrun/tui/widgets/details.py`, and symlink/read-bound checks for `events.jsonl` in `src/pubrun/tui/widgets/resources.py` (`BUG-50`, `BUG-52`), with regression tests in `tests/test_tui_bugs.py`.
  - Depends on: E-01
  - Contract:
    - `src/pubrun/tui/widgets/config.py::ConfigPanel.load_settings`: check `isinstance(raw_rx, str)` before assigning `#cfg-sensitive-regex`; when non-string and non-`None` (for example a Tom's Obvious, Minimal Language (TOML) list or integer), set the input to `""` and emit a `markup=False` warning notification.
    - `src/pubrun/tui/widgets/details.py::RunDetailsView.update_general_pane`: route `peak_rss_bytes`, `peak_cpu_percent`, `memory_total_bytes`, and live `r.rss_bytes` / `r.cpu_percent` through `_as_float(...)`; convert finite non-negative byte values to `Optional[int]` (`int(val) if val is not None and val >= 0 else None`) before passing to `pubrun.status._format_bytes` so runtime formatting never raises `TypeError`/`ValueError` and `mypy` passes against `_format_bytes(nbytes: Optional[int]) -> str`.
    - `src/pubrun/tui/widgets/resources.py::RunResourcesView.display_run`: check `events.is_symlink()` BEFORE `events.exists()` (so both valid and dangling symlinks are caught), verify regular-file status and parent confinement (`events.resolve().parent == Path(run_info.run_dir).resolve()`), and refuse symlinks or escaping paths with an explicit plain-text refusal notice without opening the target. Define explicit bounds (`MAX_EVENTS_BYTES = 2 * 1024 * 1024`, matching `src/pubrun/tui/widgets/viewer.py::MAX_LOG_BYTES`, and `_MAX_EVENT_LINE_BYTES = 262_144`, matching `src/pubrun/analysis/regression.py::_MAX_EVENT_LINE_BYTES`). When `events.stat().st_size <= MAX_EVENTS_BYTES`, continue calling `pubrun.report.diagnostics.read_resource_series(events)` (preserving `pubrun res` parity and `tests/test_tui_widgets.py::TestRunResourcesStates.test_reader_exception_is_rendered_not_raised`); when `st_size > MAX_EVENTS_BYTES`, read only the bounded binary tail within `MAX_EVENTS_BYTES`, skip oversized lines over `_MAX_EVENT_LINE_BYTES`, parse `resource_sample` JSON Lines (JSONL) records into the same series dict shape, and prepend an honest truncation notice to the rendered digest.
  - Expected outcome: Non-string `sensitive_keys_regex` and malformed resource/hardware numbers render safely without crashing or failing `mypy`; `RunResourcesView` refuses valid and dangling symlinked `events.jsonl` files without reading targets and bounds reads of oversized `events.jsonl` files to `MAX_EVENTS_BYTES`.
  - Execution state: performed

### Task group 4: Sync cross-tab state on live-run completion and rescan `run_dir` on LogViewer refresh

- [x] E-04 Notify `PubrunTUIApp` (`src/pubrun/tui/app.py`) when `RunDetailsView.refresh_live_metrics` (`src/pubrun/tui/widgets/details.py`) detects a running run has finished, and rescan `self.run_dir` on `#btn-refresh-log` in `LogViewer.on_button_pressed` (`src/pubrun/tui/widgets/viewer.py`) (`BUG-51`), with regression tests in `tests/test_tui_bugs.py`.
  - Depends on: E-01
  - Contract:
    - `src/pubrun/tui/widgets/details.py`: import `textual.message.Message` inside the existing `try/except ImportError` guard (`details.py:10-27`); define `RunDetailsView.RunFinalized(Message)` carrying `run_info: RunInfo`; post `self.RunFinalized(refreshed)` in `refresh_live_metrics` right after `self.display_run(refreshed)` when `refreshed.status != STATUS_RUNNING`.
    - `src/pubrun/tui/app.py`: handle `@on(RunDetailsView.RunFinalized)` in `PubrunTUIApp.on_run_finalized`. Ignore stale messages if `self.selected_run_info is not None and self.selected_run_info.run_dir != event.run_info.run_dir`. Otherwise, reload `RunsSidebar.load_runs()` and `DiffView.populate_dropdowns(sidebar.all_runs)` silently (no manual-refresh toast), update `self.selected_run_info` to the finalized `RunInfo`, mark `_LAZY_RUN_TABS - {"tab-details"}` dirty (avoiding double-hydrating `RunDetailsView`), and immediately call `self._render_tab(active_tab)` if the currently active tab is in `self._dirty_tabs`.
    - `src/pubrun/tui/widgets/viewer.py`: extract a shared symlink-safe, confinement-checked `_scan_log_files(run_dir: Path) -> List[Path]` helper used by both `display_run_logs` and `#btn-refresh-log`. On `#btn-refresh-log`, return if `self.run_dir is None`; record `had_logs = bool(self.log_files)`, `prev_val = select_widget.value`, and `prev_empty = _is_select_empty(prev_val)` before rescanning. Update dropdown options using `Text(f.name)` inside `select_widget.prevent(Select.Changed)`: (1) if no log files exist, clear options, set `_SELECT_EMPTY_VALUE`, and render the no-logs message; (2) if `not prev_empty` and `str(prev_val)` is still present, keep `prev_val` and call `self.load_log_file(str(prev_val))`; (3) if `prev_empty` and `had_logs` is `True`, keep `_SELECT_EMPTY_VALUE` and do NOT call `load_log_file` (preserving `tests/test_tui_bugs.py::test_blank_selection_ignored_on_change_and_refresh`); (4) otherwise (newly discovered logs when `had_logs` was `False`, or the previously selected log vanished), select and load `str(self.log_files[0])`.
  - Expected outcome: When an active run finishes while selected, `selected_run_info`, `RunsSidebar`, `DiffView` dropdowns, currently active non-details tabs, and lazily opened `Actions`/`Resources`/`Logs` tabs immediately reflect the finalized state without double-hydrating `RunDetailsView`; and clicking Refresh in `LogViewer` discovers newly created `stdout.log` / `stderr.log` / `events.jsonl` files while preserving explicit blank selection when logs already existed.
  - Execution state: performed

### Task group 5: Whole-Set verification for Set `a1128-bugs`

- [x] E-05 Run TUI tests, full repository test suite (`python -m pytest`), and three-platform static type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) to verify the entire `a1128-bugs` Set.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py`, full `python -m pytest`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin` all exit 0 with zero failures.
  - Execution state: performed

## Project conventions discovered (Step 0)

- TUI tests use Textual's async `run_test()` harness (`pytest.importorskip("textual")`); `run_test(notifications=True)` is required to exercise `Toast.render()` markup parsing.
- `src/pubrun/tui/widgets/details.py` guards `textual` and `rich` imports in `try/except ImportError` so pure helpers stay importable without optional TUI extras (`CONTRIBUTING.md`).
- Continuous Integration (CI) runs `mypy`, `mypy --platform win32`, and `mypy --platform darwin` as mandatory gates (`CONTRIBUTING.md`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-47 | High | Low (Functionality) | QA / Usability | `src/pubrun/tui/widgets/details.py`, `actions.py`, `config.py`, `diff.py`, `viewer.py`, `resources.py`: unescaped Rich/Textual markup in `DataTable`, `app.notify`, `Select`, `Label`, `Static`, `Checkbox`, `ConfirmDeleteModal`, `ConfirmBulkPruneModal`, and error fallback crashes on `[/...]` strings and silently strips `[REDACTED]`, `[imports]`, and `[core]`. |
| BUG-48 | High | Low (Functionality) | Data Integrity | `src/pubrun/tui/widgets/actions.py` (`on_button_pressed`, `handle_bulk_prune_confirm`, `handle_deletion_result`, `archive_selected_run`): bulk prune re-scans via `clean_runs` instead of deleting confirmed candidates (TOCTOU); single-run delete reads mutable `self.run_info`; archive overwrites target zip non-atomically and does not reject symlinked or outside-root `run_dir`. |
| BUG-49 | High | Low (Functionality) | QA Engineer | `src/pubrun/tui/widgets/actions.py` (`_build_rerun_command`, `ActionsPanel.display_run`): ignores `lock_data["exec_wrapper"]` and unconditionally prepends `"python"` to non-Python `pubrun exec` commands, and skips lock-file fallback when a startup manifest has empty `rerun_command`. |
| BUG-50 | High | Low (Functionality) | QA Engineer | `src/pubrun/tui/widgets/config.py::ConfigPanel.load_settings` and `src/pubrun/tui/widgets/details.py::RunDetailsView.update_general_pane`: assigns non-string `sensitive_keys_regex` directly to `Input.value` (crashing `on_mount` with `AttributeError`) and formats raw `peak_rss_bytes`, `peak_cpu_percent`, `memory_total_bytes`, and live metrics without `_as_float` validation. |
| BUG-51 | High | Low (Functionality) | Usability / QA | `src/pubrun/tui/widgets/details.py::RunDetailsView.refresh_live_metrics`, `src/pubrun/tui/app.py::PubrunTUIApp`, and `src/pubrun/tui/widgets/viewer.py::LogViewer.on_button_pressed`: live-run completion never updates `app.selected_run_info`, lazy/active tabs, sidebar, or diff dropdowns; and `LogViewer` Refresh never rescans `run_dir` for newly created log files. |
| BUG-52 | Medium | Low (Security) | Security / QA | `src/pubrun/tui/widgets/resources.py::RunResourcesView.display_run`: calls `read_resource_series(events)` with no symlink/confinement check or byte/line cap on `events.jsonl`, unlike `src/pubrun/tui/widgets/viewer.py` and `src/pubrun/analysis/regression.py`. |

## Proposed changes (ordered, validatable)

1. **Markup safety (`src/pubrun/tui/widgets/{details,actions,config,diff,viewer,resources}.py`; Remediation Risk: Low, Functionality):** Wrap dynamic and bracket-bearing strings in `rich.text.Text(...)` (or `markup=False`) for `DataTable.add_row`, `Select` option prompts, `Label`, `Static`, `Checkbox`, `ConfirmDeleteModal`, `ConfirmBulkPruneModal`, and `#resources-body`; guard `rich.text.Text` inside `details.py`'s `try/except ImportError` block; pass `markup=False` to all dynamic or `[REDACTED]`-bearing `self.app.notify(...)` calls.
2. **Prune, delete, archive, and `exec` rerun safety (`src/pubrun/tui/widgets/actions.py`, `tests/test_tui_widgets.py`; Remediation Risk: Low, Functionality):** Bind snapshotted `candidates` into `ConfirmBulkPruneModal`'s callback and delete only those directories via `safe_delete_run_dir`; bind snapshotted `target_run` into `ConfirmDeleteModal`'s callback while keeping `target_run: Optional[RunInfo] = None` default on `handle_deletion_result`. In `archive_selected_run`, refuse symlinked or outside-`base_dir` `run_dir` (and symlinked `archive_dir`/`zip_path`) before writing, write to a unique temporary file in `archive_dir`, and commit via `os.replace()` (unlinking temp file on failure). In `_build_rerun_command`, omit `"python"` when `lock_data.get("exec_wrapper") is True` (returning `"-"` if `tokens` is empty), and in `ActionsPanel.display_run` fall back to lock-based rerun command whenever `rerun_cmd == "-"`. Update the two affected tests in `tests/test_tui_widgets.py`.
3. **Malformed config/metrics and `events.jsonl` guards (`src/pubrun/tui/widgets/{config,details,resources}.py`; Remediation Risk: Low, Functionality/Security):** Validate `isinstance(raw_rx, str)` before assigning `#cfg-sensitive-regex` in `ConfigPanel.load_settings`. Route `peak_rss_bytes`, `peak_cpu_percent`, `memory_total_bytes`, and live `r.rss_bytes`/`r.cpu_percent` through `_as_float` in `update_general_pane`, converting finite non-negative byte counts to `Optional[int]` for `_format_bytes`. In `RunResourcesView.display_run`, check `events.is_symlink()` before `events.exists()`, enforce parent confinement and regular-file checks, define `MAX_EVENTS_BYTES = 2 * 1024 * 1024` and `_MAX_EVENT_LINE_BYTES = 262_144`, keep `read_resource_series(events)` for files `<= MAX_EVENTS_BYTES`, and read a bounded binary tail with a truncation notice for oversized files.
4. **Live-run cross-tab sync and `LogViewer` Refresh rescan (`src/pubrun/tui/app.py`, `src/pubrun/tui/widgets/{details,viewer}.py`; Remediation Risk: Low, Functionality):** Guard `textual.message.Message` inside `details.py`'s `try/except ImportError` block and post `RunDetailsView.RunFinalized(refreshed)` when `refresh_live_metrics` observes `refreshed.status != STATUS_RUNNING`. In `PubrunTUIApp.on_run_finalized`, guard against stale `run_dir`, reload `RunsSidebar` and `DiffView` silently, update `selected_run_info`, dirty `_LAZY_RUN_TABS - {"tab-details"}`, and re-render the active tab if dirty. In `LogViewer.on_button_pressed("#btn-refresh-log")`, rescan `self.run_dir` via a shared confinement-checked helper, preserve valid selection, preserve explicit blank selection when logs already existed, and auto-select `self.log_files[0]` when logs are newly discovered or the prior selection vanished.

## Deferred / out of scope (with reason)

- `BUG-53`: Moving synchronous TUI I/O and subprocess calls (`copy_to_clipboard`, `archive_selected_run`, `run_bulk_prune`, `refresh_live_metrics`, `read_resource_series`) onto Textual `@work(thread=True)` worker threads with stale-selection guards is deferred with Remediation Risk **Medium-High** on **Complexity** and **Functionality** (widget thread-safety and test-harness timing sensitivity across Textual versions). The low-risk symlink and read-bound guard in `src/pubrun/tui/widgets/resources.py` is included in `E-03` (`BUG-52`).
  - Carrier-Declined: deferred in Set `a1128-bugs` due to Medium-High Complexity and Functionality Remediation Risk (Textual widget thread-safety and test-harness timing sensitivity across Textual versions); low-risk symlink and read-bound guard is already included in `E-03` (`BUG-52`).

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

Add behavioral regression tests in `tests/test_tui_bugs.py` and align the two affected expectations in `tests/test_tui_widgets.py`:

- **E-01 (`BUG-47`):** `DataTable` rows with `[/]` commands and package locations; `run_test(notifications=True)` with `[/bad]` prune criteria and `[REDACTED]` copy toast; `ConfirmDeleteModal` and `ConfirmBulkPruneModal` with `[/bad]` IDs/criteria; `ConfigPanel` rendered text preserving `[imports].mode`, `[core].auto_start`, and `[REDACTED]`; `DiffView` with `[/bar].py` script; `LogViewer` with `[/bad].log` filename; `RunResourcesView` with `[/bad]` exception fallback.
- **E-02 (`BUG-48`, `BUG-49`):** bulk prune TOCTOU ignoring a newly added run after preview; single-run delete removing only the confirmed run even after selection changes; failed zip write preserving an existing archive with no partial `.zip`; symlinked and outside-root `run_dir` rejected before archiving; `_build_rerun_command` with `exec_wrapper=True` (including empty tokens) and `ActionsPanel.display_run` lock fallback when manifest `rerun_command` is empty; updated assertions in `tests/test_tui_widgets.py`.
- **E-03 (`BUG-50`, `BUG-52`):** `ConfigPanel.load_settings` surviving list `sensitive_keys_regex`; `RunDetailsView.update_general_pane` surviving malformed `peak_rss_bytes`, `peak_cpu_percent`, `memory_total_bytes`, and live metrics; `RunResourcesView` rejecting valid and dangling symlinked `events.jsonl` and bounding oversized `events.jsonl` reads to `MAX_EVENTS_BYTES` (while keeping `test_reader_exception_is_rendered_not_raised` passing).
- **E-04 (`BUG-51`):** live-run completion updating `selected_run_info`, `tab-actions`, `RunsSidebar`, and `DiffView` dropdowns without double-hydrating `RunDetailsView`; `LogViewer` Refresh discovering a newly created `stdout.log` while `test_blank_selection_ignored_on_change_and_refresh` remains green.
- **E-05 (whole-Set validation):** `python -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py`, full `python -m pytest`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

Not applicable. These changes fix internal TUI rendering, confirmation-boundary safety, metric parsing, and live refresh defects without altering specifications, CLI flags, manifest schemas, or user-facing documentation.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste `python -m pytest tests/test_tui_bugs.py -v` output showing passing behavioral tests covering `DataTable` `[/]` rows, `run_test(notifications=True)` toast markup safety plus literal `[REDACTED]`, `ConfirmDeleteModal` and `ConfirmBulkPruneModal` bracketed labels, `ConfigPanel` `[imports].mode` / `[core].auto_start` / `[REDACTED]` rendering, `DiffView` `[/bar].py`, `LogViewer` `[/bad].log`, and `RunResourcesView` `[/bad]` exception fallback.
  - Observed evidence:
    `python3 -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py -v` (exit 0; 217 passed in 220.31s):
    ```text
    tests/test_tui_bugs.py::TestDetailsMarkupAndTypeSafety::test_packages_and_subprocesses_cells_render_markup_literally PASSED [ 23%]
    tests/test_tui_bugs.py::TestWidgetMarkupAndNonStringRunInfo::test_diff_view_handles_bracketed_script_and_non_string_fields PASSED [ 25%]
    tests/test_tui_bugs.py::TestWidgetMarkupAndNonStringRunInfo::test_log_viewer_handles_bracketed_log_filenames PASSED [ 25%]
    tests/test_tui_bugs.py::TestWidgetMarkupAndNonStringRunInfo::test_resources_view_renders_bracketed_exception_text_literally PASSED [ 26%]
    tests/test_tui_bugs.py::TestActionsDeleteAndAtomicArchive::test_confirm_delete_modal_and_handler_bracketed_and_non_string_run_id PASSED [ 29%]
    tests/test_tui_bugs.py::TestModalAndArchiveDestructiveRegressions::test_confirm_bulk_prune_modal_markup_safety_escape_and_enter PASSED [ 31%]
    tests/test_tui_bugs.py::TestYr2awwMarkupSafety::test_notifications_preserve_redacted_and_survive_bracketed_prune_criteria PASSED [ 32%]
    tests/test_tui_bugs.py::TestYr2awwMarkupSafety::test_config_panel_renders_bracketed_section_names_and_redacted_literally PASSED [ 33%]
    tests/test_tui_bugs.py::TestYr2awwMarkupSafety::test_diff_view_and_log_viewer_survive_closing_tag_names PASSED [ 33%]
    ```
    Note: `src/pubrun/tui/widgets/diff.py` already wrapped `populate_dropdowns` prompts in `Text(...)` (from prior commit `d95615b` / `9y3v5i`), so no edit to `diff.py` was required.
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste `python -m pytest tests/test_tui_bugs.py tests/test_tui_widgets.py -v` output showing passing tests for bulk-prune TOCTOU isolation, single-run delete snapshot isolation, atomic archive rollback, upfront symlink/outside-root `run_dir` archive rejection, `_build_rerun_command` with `exec_wrapper=True`, `ActionsPanel.display_run` lock fallback, and the aligned `tests/test_tui_widgets.py` bulk-prune and archive-confinement tests.
  - Observed evidence:
    `python3 -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py -v` (exit 0; 217 passed in 220.31s):
    ```text
    tests/test_tui_bugs.py::TestActionsDeleteAndAtomicArchive::test_archive_atomic_cleanup_on_write_error_and_base_exception PASSED [ 29%]
    tests/test_tui_bugs.py::TestActionsDeleteAndAtomicArchive::test_archive_rejects_symlinked_run_dir_and_survives_symlink_loops PASSED [ 30%]
    tests/test_tui_bugs.py::TestActionsDeleteAndAtomicArchive::test_archive_collision_disambiguates_and_preserves_existing_archive PASSED [ 30%]
    tests/test_tui_bugs.py::TestYr2awwPruneDeleteArchiveAndRerun::test_bulk_prune_toctou_deletes_only_confirmed_snapshot_not_new_run PASSED [ 34%]
    tests/test_tui_bugs.py::TestYr2awwPruneDeleteArchiveAndRerun::test_single_run_delete_snapshot_deletes_confirmed_run_after_selection_changes PASSED [ 34%]
    tests/test_tui_bugs.py::TestYr2awwPruneDeleteArchiveAndRerun::test_archive_failure_preserves_existing_archive_and_refuses_escape_and_symlinks PASSED [ 35%]
    tests/test_tui_bugs.py::TestYr2awwPruneDeleteArchiveAndRerun::test_actions_display_run_falls_back_to_exec_lock_when_manifest_rerun_empty PASSED [ 35%]
    tests/test_tui.py::TestTuiParityPureHelpers::test_build_rerun_command_exec_wrapper_posix_windows_empty_and_python PASSED [ 46%]
    tests/test_tui_widgets.py::TestBulkPruneConfirmationAndStderr::test_execute_prune_opens_modal_cancel_preserves_confirm_deletes_and_captures_stderr PASSED [ 84%]
    tests/test_tui_widgets.py::TestSafeDeleteGuardsAndLabels::test_handle_deletion_and_archive_delete_raw_refuse_symlink_escape_and_remote_lock PASSED [ 85%]
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste `python -m pytest tests/test_tui_bugs.py tests/test_tui_widgets.py -v` output showing passing tests for list `sensitive_keys_regex`, malformed resource/hardware/live numbers, valid and dangling symlinked `events.jsonl` rejection, oversized `events.jsonl` bounded tail reading (`MAX_EVENTS_BYTES`), and reader-exception fallback rendering (for example, `TestRunResourcesStates.test_reader_exception_is_rendered_not_raised`).
  - Observed evidence:
    `python3 -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py -v` (exit 0; 217 passed in 220.31s):
    ```text
    tests/test_tui_bugs.py::TestDetailsMarkupAndTypeSafety::test_general_pane_guards_non_numeric_metrics_and_non_string_lock_fields PASSED [ 24%]
    tests/test_tui_bugs.py::TestConfigPanelPreservationAndSafety::test_non_string_sensitive_keys_regex_loads_with_warning_and_no_crash PASSED [ 27%]
    tests/test_tui_bugs.py::TestYr2awwResourcesSecurityAndBounds::test_resources_view_refuses_valid_and_dangling_symlink_events_jsonl PASSED [ 35%]
    tests/test_tui_bugs.py::TestYr2awwResourcesSecurityAndBounds::test_resources_view_bounds_oversized_events_jsonl_and_shows_truncation_notice PASSED [ 36%]
    tests/test_tui_widgets.py::TestRunResourcesStates::test_corrupt_events_file_shows_no_samples PASSED [ 83%]
    tests/test_tui_widgets.py::TestRunResourcesStates::test_reader_exception_is_rendered_not_raised PASSED [ 84%]
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste `python -m pytest tests/test_tui_bugs.py tests/test_tui_widgets.py -v` output showing passing tests for live-run completion updating `selected_run_info`, `tab-actions`, `RunsSidebar`, and `DiffView` dropdowns, `LogViewer` Refresh discovering a newly created `stdout.log`, and explicit blank selection remaining unloaded on refresh when logs already existed (for example, `test_blank_selection_ignored_on_change_and_refresh`).
  - Observed evidence:
    `python3 -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py -v` (exit 0; 217 passed in 220.31s):
    ```text
    tests/test_tui_bugs.py::TestLogViewer::test_blank_selection_ignored_on_change_and_refresh PASSED [ 21%]
    tests/test_tui_bugs.py::TestYr2awwLiveRefreshAndLogViewerRescan::test_live_run_completion_syncs_selected_run_sidebar_diff_and_tabs_without_double_hydrate PASSED [ 36%]
    tests/test_tui_bugs.py::TestYr2awwLiveRefreshAndLogViewerRescan::test_log_viewer_refresh_discovers_newly_created_stdout_log PASSED [ 37%]
    tests/test_tui_widgets.py::TestRunDetailsStates::test_refresh_live_metrics_hydrates_finalized_manifest_on_running_to_completed_transition PASSED [ 82%]
    tests/test_tui_widgets.py::TestRunDetailsStates::test_refresh_live_metrics_live_probe_runs_off_event_loop_thread PASSED [ 82%]
    tests/test_tui_widgets.py::TestRunDetailsStates::test_refresh_live_metrics_live_probe_stale_selection_keeps_new_run PASSED [ 83%]
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste full output of `python -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py`, `python -m pytest`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin` showing exit code 0 across the entire repository.
  - Observed evidence:
    - `python3 -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py -v` (exit 0):
      ```text
      collected 217 items
      ======================= 217 passed in 220.31s (0:03:40) ========================
      ```
    - `aw suite` (full repository `pytest` suite via 6 xdist workers, exit 0):
      ```text
      6 workers [4074 items]
      ================= 4072 passed, 2 skipped in 275.77s (0:04:35) ==================
      ```
    - `mypy && mypy --platform win32 && mypy --platform darwin` (exit 0):
      ```text
      Success: no issues found in 93 source files
      Success: no issues found in 93 source files
      Success: no issues found in 93 source files
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: All 9 Scope-Paths belong to the single `src/pubrun/tui/` subsystem (7 TUI modules plus its 2 test files `tests/test_tui_bugs.py` and `tests/test_tui_widgets.py`) and execute as 5 focused E-items in Order 08 of Set `a1128-bugs`.

Human approval (`- Status: approved`) and resolution of all blocking open questions are required before executing this plan. Scope fence: edits are declared by `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified at finalize time (`--scope-reason` / `--scope-ack`). You MUST paste the actual runner output for every `V-*` item (never claim un-run success), commit only changed paths through `aw commit <plan> -- <paths>`, and never push without explicit human instruction. Lifecycle transition: once every `E-*` is `performed` and every `V-*` is `pass`, finalize via `aw ipd finalize` (owned by the runner when run by a runner, or by the executor when run standalone; never hand-roll `git mv` to `executed/`).
