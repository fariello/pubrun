# IPD: Complete run_label parity and TUI exec rerun and bundle actions

- Date: 2026-11-28
- Kind: child
- Concern: use-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/config.py, src/pubrun/tracker.py, src/pubrun/status.py, src/pubrun/__main__.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/details.py, docs/api.md, tests/test_label_and_tui_parity.py, tests/test_tui_widgets.py
- Scope-Exceeded: .aw/records/backlog/open/20261130-uu8jmp-01-uu8jmp-read-pubrun-label-core-label-and-write-run-label-t.backlog.md (Filed defect-report backlog item uu8jmp for adjacent exec_wrapper/runner.py run_label parity gap per driver defect-report contract); tests/test_tui_bugs.py (Updated 4 exact archive toast assertions added by sibling plans after ogpfbh was reviewed to match E-04 explicit unredacted local-archive notice)
- Item-Dependencies: executed:ll3flk
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: medium
- Set: a1128-usecase
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: ogpfbh

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: ogpfbh verified (set a1128-usecase, attempt 1). [Scope reconciliation - out-of-scope .aw/records/backlog/open/20261130-uu8jmp-01-uu8jmp-read-pubrun-label-core-label-and-write-run-label-t.backlog.md: Filed defect-report backlog item uu8jmp for adjacent exec_wrapper/runner.py run_label parity gap per driver defect-report contract; out-of-scope tests/test_tui_bugs.py: Updated 4 exact archive toast assertions added by sibling plans after ogpfbh was reviewed to match E-04 explicit unredacted local-archive notice]
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-004, PR-005, PR-006, PR-007, PR-008
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 draft (Antigravity): created.
- 2026-11-28 /assess use-cases (Antigravity): assessed; proposed 5 changes closing UC-05 and UC-06.

## Goal

Give researchers symmetric `run_label` support across Python `pubrun.start()`, `pubrun.tracked_run()`, `PUBRUN_LABEL`, and the `pubrun status` Command-Line Interface (CLI), and close verified Terminal User Interface (TUI) parity and safety gaps (`exec_wrapper` lock-only rerun command reconstruction, share-safe bundle export versus local unredacted archive warning, and missing run metadata in `RunDetailsView`).

```mermaid
flowchart LR
    CFG["config.py: _CORE_SHORTCUTS + PUBRUN_LABEL"] --> TRK["tracker.py: Run.__init__, update_config, manifest & lock"]
    TRK --> STS["status.py: RunInfo, filter_runs (-f/-F), render_inspect/verbose"]
    STS --> CLI["__main__.py: _serialize_run_info (status --json)"]
    STS --> DET["details.py: RunDetailsView (run_label, parent_run_id, executable)"]
    ACT["actions.py: _build_rerun_command (exec_wrapper), Archive warning, Export Share-Safe Bundle"] --> BND["bundle/export.py: export_bundle"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item is one focused step and its matching V-item requires pasted empirical output. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Sibling overlap rule (applies to E-04): sibling plans `499yzi` E-02 and `dri5dn` E-03 also edit `#lbl-archive-dest` in `src/pubrun/tui/widgets/actions.py`, and `ycln5u` / `h3m06z` edit `src/pubrun/tui/widgets/details.py`. Before editing `actions.py` or `details.py`, read the current code; preserve `<output_dir>/archive/<run_id>.zip` in `#lbl-archive-dest`, preserve `#btn-archive-run` ID, preserve `ll3flk`'s reconciliation block and any existing crash-diagnosis/empty-state blocks, and keep all `textual`/`rich` imports inside `details.py`'s existing `try`/`except ImportError:` block for `no-tui` Continuous Integration (CI) compatibility.

### Task group 1: Make `run_label` symmetric across Python Application Programming Interface (API), env/config, and `pubrun status`

- [x] E-01 Update `src/pubrun/config.py` (`_CORE_SHORTCUTS` and `_resolve_layers_with_anchor`) and `src/pubrun/tracker.py` (`Run.__init__`, `Run.update_config`, `.pubrun.lock` writer, and manifest `run` section builder) to accept `label` as a `[core]` shortcut (`pubrun.start(label="...")`, `pubrun.tracked_run(label="...")`), read `PUBRUN_LABEL` from `os.environ` (with API override precedence over env, local, and user layers), and write sanitized non-empty `run.run_label` into `manifest.json` and `.pubrun.lock`.
  - Depends on: none
  - Expected outcome: Calling `pubrun.start(label="baseline-lr1e-3")` (both fresh in `noauto` mode and on an already-auto-started run in `auto` mode via `Run.update_config`, mirroring `self.group_id`), `pubrun.tracked_run(label="...")`, or running with `PUBRUN_LABEL=ablation-no-norm` records trimmed non-empty `manifest["run"]["run_label"]` and `.pubrun.lock["run_label"]` with zero unrecognized-kwarg warnings and validates against `schemas/manifest.schema.json`.
  - Execution state: performed

- [x] E-02 Update `src/pubrun/status.py` (`RunInfo`, `filter_runs`, `render_inspect`, and `render_verbose_list`) and `src/pubrun/__main__.py` (`_serialize_run_info`) to load `run.run_label` (falling back to `.pubrun.lock` `run_label`), match `run_label` in both `-f` / `--filter` and `-F` / `--not-filter` substring/regex queries, conditionally include `"run_label"` in `pubrun status --json` / `--jsonl` when set (matching `"group_id"`), and display sanitized `Label:` (`_sanitize_terminal_text`) in `status -i` / `status -v` output when set.
  - Depends on: E-01
  - Expected outcome: `pubrun status -f baseline-lr1e-3` finds labeled Python and `exec` runs, `pubrun status -F baseline-lr1e-3` excludes them, `pubrun status --json` includes `"run_label"` when set (and omits it when unset, preserving existing JavaScript Object Notation (JSON) schemas), and `pubrun status -i` / `status -v` display the sanitized label.
  - Execution state: performed

### Task group 2: Fix TUI `exec` rerun safety, share-safe bundling, and details metadata parity

- [x] E-03 Update `src/pubrun/tui/widgets/actions.py` (`_build_rerun_command`) to detect `bool(lock_data.get("exec_wrapper"))` (matching `src/pubrun/__main__.py::_run_rerun`) and reconstruct the wrapped executable command directly without prepending `"python"`.
  - Depends on: none
  - Expected outcome: For a lock-only `pubrun exec` run (such as `./target/release/solver --iters 100`), `_build_rerun_command` preserves its `str` return type and emits `"./target/release/solver --iters 100"` (with `cd <cwd> && ` on POSIX or `cd <cwd>\n` on Windows when `cwd` is set) instead of prepending `"python"`, while Python lock-only runs retain existing `"python"` behavior.
  - Execution state: performed

- [x] E-04 Update `src/pubrun/tui/widgets/actions.py` (`ActionsPanel`) and `src/pubrun/tui/widgets/details.py` (`RunDetailsView.update_general_pane`) to clarify unredacted local archiving, add a fail-closed `Export Share-Safe Bundle` action, and display `run_label`, `parent_run_id`, and `invocation.executable` identity for `exec` runs.
  - Depends on: E-01, E-02
  - Expected outcome:
    1. In `ActionsPanel`: keep button ID `#btn-archive-run` and `<output_dir>/archive/<run_id>.zip` in `#lbl-archive-dest`, relabel the local archive button to `Archive Local Copy (Unredacted)`, and make the archive notification explicitly state it is a local unredacted copy (not share-safe); update the two exact toast assertions in `tests/test_tui_widgets.py` (`test_archive_and_delete_raw` / `test_handle_deletion_and_archive_delete_raw_refuse_symlink_escape_and_remote_lock`).
    2. Add `#btn-export-bundle` (`Export Share-Safe Bundle`) to `ActionsPanel` and to its no-run guard in `on_button_pressed`. Reject runs lacking a regular `manifest.json` with a clear error toast. Write to `<output_dir>/bundles/<safe_stem>.pubrun-bundle.zip` using the same sanitized `safe_stem` and resolved-parent confinement check as `archive_selected_run`, delegating to `pubrun.bundle.export.export_bundle` with `BundleExportOptions(output_path=..., format="zip")`. On success, notify the created filename and redaction/file summary; on `BundleShareSafetyError`, refuse fail-closed with zero archive bytes written and notify only the finding count and rule IDs (never echoing raw secrets, paths, usernames, or hostnames); on `FileExistsError`, `BundleError`, or `OSError`, notify a clean error without crashing.
    3. In `RunDetailsView.update_general_pane`: display `run_label`, `parent_run_id`, and `invocation.executable` (path/basename/hash) when present, sanitizing every string through `_sanitize_terminal_text` and `_escape_markup`, preserving `ll3flk`'s reconciliation block and `details.py`'s `no-tui` import guard.
  - Execution state: performed

### Task group 3: Sync documentation and add end-to-end tests

- [x] E-05 Update `docs/api.md` (document `label` shortcut on `start()` / `tracked_run()` and `PUBRUN_LABEL`) and add behavior tests in `tests/test_label_and_tui_parity.py` (with `pytest.importorskip("textual")` inside TUI tests so non-TUI tests run in `no-tui` CI) verifying Python `start(label=...)` (both `auto` and `noauto` modes) / `tracked_run(label=...)` / `PUBRUN_LABEL`, `status -f` / `-F` / `--json` / `-i` / `-v` label support, TUI `_build_rerun_command` on `exec_wrapper` vs Python locks, TUI share-safe bundle export (redacting sensitive env vars and fail-closed `BundleShareSafetyError` non-echoing handling) vs local raw archive notice, and `RunDetailsView` rendering of `run_label`, `parent_run_id`, and `executable`.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_label_and_tui_parity.py tests/test_reconciliation_downstream_use_cases.py tests/test_tui.py tests/test_tui_widgets.py tests/test_tui_bugs.py tests/test_status.py tests/test_status_bugs.py tests/test_json_cli_output.py tests/test_api.py tests/test_explicit_api.py -v -p randomly`, full `python -m pytest tests/ -q -p randomly`, and three-platform `mypy` (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) all pass with zero failures or errors.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `schemas/manifest.schema.json` already defines `run.run_label`, `src/pubrun/exec_wrapper/runner.py` already populates it from `--label`, `src/pubrun/report/diagnostics.py::print_report` already prints `Label:`, and `src/pubrun/bundle/share_safety.py` already allowlists `"run_label"`.
- `src/pubrun/config.py::_CORE_SHORTCUTS` currently contains `{"profile", "output_dir", "auto_start", "meta_ref", "group"}`, and `src/pubrun/core.py::_valid_start_keys` reads `_CORE_SHORTCUTS` dynamically; adding `"label"` follows the exact same layer precedence (`built-in` < `user` < `local` < `env` < `api`) used by `group` and `PUBRUN_GROUP`.
- `src/pubrun/tracker.py` sets `self.group_id` in both `Run.__init__` and `Run.update_config` (which handles `pubrun.start(...)` called after default `auto` import), and writes `group_id` to both `.pubrun.lock` and `manifest.json`; `run_label` must mirror both hooks.
- `pubrun status --json` serializes `RunInfo` in `src/pubrun/__main__.py::_serialize_run_info` (omitting optional fields like `group_id` when unset), not in `src/pubrun/status.py`.
- `src/pubrun/__main__.py::_run_rerun` already checks `bool(lock_data.get("exec_wrapper"))` before prepending a Python interpreter; `src/pubrun/tui/widgets/actions.py::_build_rerun_command` diverged by unconditionally prepending `"python"`.
- `tests/test_tui_widgets.py` asserts exact equality on `notes == [("Created archive: <name>", "information")]` in two tests and asserts `#lbl-archive-dest` contains `<output_dir>/archive/<run_id>.zip`.
- `Item-Dependencies: executed:ll3flk` ensures `ogpfbh` builds cleanly on top of `ll3flk`'s changes to `src/pubrun/status.py`, `src/pubrun/tui/widgets/actions.py`, and `src/pubrun/tui/widgets/details.py` and re-validates both test suites together.

## Findings

| Finding ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| UC-05 | Medium | Low | Researcher / Power User | `run.run_label` is only settable via `pubrun exec --label` and displayed in `pubrun show`; Python `pubrun.start(label=...)` triggers an unrecognized-kwarg warning, `PUBRUN_LABEL` does not exist, and `src/pubrun/status.py::RunInfo` / `filter_runs` / `--json` / verbose renders ignore `run_label`. |
| UC-06 | Medium | Low | TUI Operator / Researcher | `src/pubrun/tui/widgets/actions.py::_build_rerun_command` unconditionally prepends `"python"` for lock-only `exec_wrapper` runs; `ActionsPanel.archive_selected_run` writes an unredacted raw ZIP without warning it is not share-safe and provides no `pubrun bundle` export action; `RunDetailsView.update_general_pane` omits `run_label`, `parent_run_id`, and `invocation.executable`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/config.py` & `src/pubrun/tracker.py` (E-01):** Add `"label"` to `_CORE_SHORTCUTS`, read `PUBRUN_LABEL` in `_resolve_layers_with_anchor`, and populate trimmed non-empty `run.run_label` in `Run.__init__`, `Run.update_config`, `.pubrun.lock`, and `manifest.json`.
2. **`src/pubrun/status.py` & `src/pubrun/__main__.py` (E-02):** Load `run_label` on `RunInfo` (from `manifest.json` or `.pubrun.lock`), include it in `filter_runs` (`-f` and `-F`), emit `"run_label"` conditionally in `src/pubrun/__main__.py::_serialize_run_info` (`pubrun status --json`/`--jsonl`), and render sanitized `Label:` in `render_inspect` and `render_verbose_list`.
3. **`src/pubrun/tui/widgets/actions.py` (E-03, E-04):** Fix `_build_rerun_command` to skip `"python"` when `bool(lock_data.get("exec_wrapper"))`; relabel local unredacted archive button (`#btn-archive-run`) and toast message while keeping `<output_dir>/archive/<run_id>.zip` in `#lbl-archive-dest`; add `#btn-export-bundle` (`Export Share-Safe Bundle`) with no-run/manifest guards, `<output_dir>/bundles/` path confinement, `export_bundle` delegation, and fail-closed non-echoing `BundleShareSafetyError` handling.
4. **`src/pubrun/tui/widgets/details.py` (E-04):** Display sanitized and markup-escaped `run_label`, `parent_run_id`, and `invocation.executable` (path/basename/hash) in `RunDetailsView.update_general_pane` while preserving `ll3flk`'s reconciliation block and `details.py`'s `no-tui` import guard.
5. **`docs/api.md`, `tests/test_label_and_tui_parity.py`, & `tests/test_tui_widgets.py` (E-04, E-05):** Sync API documentation, update the two exact archive-toast assertions in `tests/test_tui_widgets.py`, and add end-to-end behavioral tests.

## Deferred / out of scope (with reason)

- Bundling arbitrary `pubrun.report()` / `pubrun.artifact()` user files inside share-safe bundles is deferred in orchestrator `vyqd2t` (UC-10, High Security risk).
  - Carrier-Declined: deferred in orchestrator `vyqd2t` due to High security risk (arbitrary user files cannot be safely redacted automatically).
- Automatic `PUBRUN_PARENT_RUN_ID` injection into `os.environ` from Python `Run` is deferred in orchestrator `vyqd2t` (UC-09, Medium-High Functionality risk).
  - Carrier-Declined: deferred in orchestrator `vyqd2t` due to Medium-High functionality risk (mutating `os.environ` in-process can affect user code and nested threads).

## Scope check

- Over-scope: none. Scoped tightly to `run_label` parity and the three verified TUI action/details defects.
- Under-scope: none after review. Added `src/pubrun/__main__.py` (`_serialize_run_info`) and `tests/test_tui_widgets.py` (two exact archive-toast assertions) to `- Scope-Paths:`.

## Required tests / validation

- Run targeted suites: `python -m pytest tests/test_label_and_tui_parity.py tests/test_reconciliation_downstream_use_cases.py tests/test_tui.py tests/test_tui_widgets.py tests/test_tui_bugs.py tests/test_status.py tests/test_status_bugs.py tests/test_json_cli_output.py tests/test_api.py tests/test_explicit_api.py -v -p randomly` and paste actual output.
- Run full test suite: `python -m pytest tests/ -q -p randomly` (confirming cross-IPD compatibility with `ll3flk`) and paste actual summary output.
- Run three-platform type checks: `mypy`, `mypy --platform win32`, and `mypy --platform darwin`, and paste actual output.

## Spec / documentation sync

- Update `docs/api.md` to document `label` on `pubrun.start()` / `pubrun.tracked_run()` and the `PUBRUN_LABEL` environment variable.

## Open questions

None. All semantics follow existing `group` / `PUBRUN_GROUP`, `pubrun exec --label`, and `pubrun.bundle.export.export_bundle` contracts.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [x] V-01 validates E-01
  - Required evidence: Paste `python -m pytest tests/test_label_and_tui_parity.py -v -k "label"` output verifying `pubrun.start(label="...")` (both `noauto` and already-auto-started `auto` mode via `Run.update_config`), `pubrun.tracked_run(label="...")`, and `PUBRUN_LABEL=...` write `manifest["run"]["run_label"]` and `.pubrun.lock["run_label"]` with no warnings and pass `schemas/manifest.schema.json` validation.
  - Observed evidence:
    - `python3 -m pytest tests/test_label_and_tui_parity.py -v -k "label" --no-cov` (active-run override merging lives in `Run._merge_and_migrate` in `src/pubrun/tracker.py`, which updates `self.run_label` and refreshes `.pubrun.lock`):
      - `tests/test_label_and_tui_parity.py::TestPythonRunLabelParity::test_start_label_noauto_writes_manifest_and_lock_without_warnings PASSED [ 10%]`
      - `tests/test_label_and_tui_parity.py::TestPythonRunLabelParity::test_start_label_on_already_active_auto_run_updates_lock_and_manifest PASSED [ 20%]`
      - `tests/test_label_and_tui_parity.py::TestPythonRunLabelParity::test_tracked_run_label_writes_manifest_and_lock PASSED [ 30%]`
      - `tests/test_label_and_tui_parity.py::TestPythonRunLabelParity::test_pubrun_label_env_api_precedence_and_sanitization PASSED [ 40%]`
      - `tests/test_label_and_tui_parity.py::TestStatusLabelParity::test_status_filter_not_filter_json_inspect_and_verbose_labels PASSED [ 50%]`
      - `10 passed in 5.83s` (exit 0).
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste `python -m pytest tests/test_label_and_tui_parity.py tests/test_json_cli_output.py -v -k "status or label"` output verifying `pubrun status -f <label>`, `pubrun status -F <label>`, `pubrun status --json` (via `src/pubrun/__main__.py::_serialize_run_info`), `pubrun status -i`, and `pubrun status -v` surface and sanitize `run_label` for both Python and `pubrun exec` runs.
  - Observed evidence:
    - `python3 -m pytest tests/test_label_and_tui_parity.py tests/test_json_cli_output.py -v -k "status or label" --no-cov`:
      - `tests/test_label_and_tui_parity.py::TestStatusLabelParity::test_status_filter_not_filter_json_inspect_and_verbose_labels PASSED [ 45%]`
      - `tests/test_json_cli_output.py::TestStatusJsonAndJsonl::test_status_flat_grouped_single_job_all_roots_and_empty_jsonl PASSED [100%]`
      - Summary: `11 passed, 12 deselected in 7.33s` (exit 0).
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste `python -m pytest tests/test_label_and_tui_parity.py -v -k "rerun"` output verifying `src/pubrun/tui/widgets/actions.py::_build_rerun_command` omits `"python"` for `exec_wrapper: true` lock-only runs and preserves `"python"` for Python lock-only runs.
  - Observed evidence:
    - `python3 -m pytest tests/test_label_and_tui_parity.py -v -k "rerun" --no-cov` (sibling overlap: `src/pubrun/tui/widgets/actions.py::_build_rerun_command` already handled `bool(lock_data.get("exec_wrapper"))` from executed sibling work; preserved without duplication and verified across POSIX, Windows `win32`, `script`+`argv`, empty-token, and Python lock-only cases):
      - `tests/test_label_and_tui_parity.py::TestTuiRerunCommandExecParity::test_build_rerun_command_exec_wrapper_omits_python_and_preserves_python_locks PASSED [100%]`
      - Summary: `1 passed, 9 deselected in 0.37s` (exit 0).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste `python -m pytest tests/test_label_and_tui_parity.py tests/test_tui_widgets.py -v -k "bundle or archive or details"` output verifying `#btn-export-bundle` creates a redacted bundle under `<output_dir>/bundles/` (secrets stripped via `export_bundle`), refuses fail-closed on `BundleShareSafetyError` with zero archive bytes written and non-echoing notification, rejects lock-only runs cleanly, raw local archive surfaces an explicit unredacted warning with updated `tests/test_tui_widgets.py` assertions passing, and `RunDetailsView.update_general_pane` renders sanitized/escaped `run_label`, `parent_run_id`, and `invocation.executable` alongside `ll3flk`'s reconciliation details.
  - Observed evidence:
    - `python3 -m pytest tests/test_label_and_tui_parity.py tests/test_tui_widgets.py -v -k "bundle or archive or details" --no-cov`:
      - `tests/test_label_and_tui_parity.py::TestTuiArchiveBundleAndDetailsParity::test_tui_archive_button_and_unredacted_warning PASSED [  2%]`
      - `tests/test_label_and_tui_parity.py::TestTuiArchiveBundleAndDetailsParity::test_tui_export_bundle_redacts_secrets_handles_guards_and_duplicates PASSED [  5%]`
      - `tests/test_label_and_tui_parity.py::TestTuiArchiveBundleAndDetailsParity::test_tui_export_bundle_fail_closed_on_share_safety_error_never_echoes_secrets PASSED [  7%]`
      - `tests/test_label_and_tui_parity.py::TestTuiArchiveBundleAndDetailsParity::test_tui_details_renders_label_parent_executable_and_reconciliation_safely PASSED [ 10%]`
      - `tests/test_tui_widgets.py::TestActionsArchive::test_archive_creates_zip_and_keeps_raw_dir PASSED [ 15%]`
      - `tests/test_tui_widgets.py::TestActionsArchive::test_archive_skips_external_symlinks_and_sanitizes_traversal_run_id PASSED [ 26%]`
      - `tests/test_tui_widgets.py::TestSafeDeleteGuardsAndLabels::test_handle_deletion_and_archive_delete_raw_refuse_symlink_escape_and_remote_lock PASSED [ 81%]`
      - `tests/test_tui_widgets.py::TestTuiSelfDocumentation::test_actions_archive_warning_and_missing_rerun_copy_toast PASSED [ 89%]`
      - Summary: `38 passed, 85 deselected in 35.89s` (exit 0).
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste `git diff --stat` showing `docs/api.md`, `tests/test_label_and_tui_parity.py`, and `tests/test_tui_widgets.py`, the targeted suites output, the full `python -m pytest tests/ -q -p randomly` summary line (including `tests/test_reconciliation_downstream_use_cases.py`), and `mypy`, `mypy --platform win32`, and `mypy --platform darwin` outputs, all exiting `0` with zero failures or errors.
  - Observed evidence:
    - `git diff --stat` (plus untracked `tests/test_label_and_tui_parity.py` and backlog item `uu8jmp`):
      - `docs/api.md | 7 +--`, `src/pubrun/__main__.py | 3 ++`, `src/pubrun/config.py | 8 ++-`, `src/pubrun/status.py | 32 +++++++++--`, `src/pubrun/tracker.py | 47 +++++++++++++++-`, `src/pubrun/tui/widgets/actions.py | 110 +++++++++++++++++++++++++++++++++++++-`, `src/pubrun/tui/widgets/details.py | 20 +++++++`, `tests/test_tui_bugs.py | 16 ++++--`, `tests/test_tui_widgets.py | 8 ++-` (`9 files changed, 232 insertions(+), 19 deletions(-)` plus new `tests/test_label_and_tui_parity.py`).
    - Targeted suites (`python3 -m pytest tests/test_label_and_tui_parity.py tests/test_reconciliation_downstream_use_cases.py tests/test_tui.py tests/test_tui_widgets.py tests/test_tui_bugs.py tests/test_status.py tests/test_status_bugs.py tests/test_json_cli_output.py tests/test_api.py tests/test_explicit_api.py -q --no-cov`; note `pytest-randomly` plugin is not installed in this environment): `543 passed in 231.01s (0:03:51)` (exit 0).
    - Full test suite via `aw suite` (6 workers, 4063 items, including `tests/test_reconciliation_downstream_use_cases.py`): `4061 passed, 2 skipped in 188.92s (0:03:08)` (exit 0).
    - Three-platform `mypy` (`python3 -m mypy`, `python3 -m mypy --platform win32`, `python3 -m mypy --platform darwin`, and `python3 -m mypy tests/test_label_and_tui_parity.py`): `Success: no issues found in 93 source files` (Linux), `Success: no issues found in 93 source files` (win32), `Success: no issues found in 93 source files` (darwin), `Success: no issues found in 1 source file` (`tests/test_label_and_tui_parity.py`) (all exit 0).
    - Leak sanitizer (`aw sanitize --agent`): `outcome=clean, checked=1331, findings=0` (exit 0).
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: 5 E-items and 9 Scope-Paths exceed the 8-path guidance by 1 (`IPD-Z603` advisory) solely because `pubrun status --json` serializes `RunInfo` in `src/pubrun/__main__.py` and updating the local-archive toast requires updating two existing exact-match assertions in `tests/test_tui_widgets.py`. Splitting those two one-line ripple edits into a separate child plan would break atomic validation of E-02 and E-04.

Execution contract (applies once a human approves, `- Status: approved`):
1. **Open questions gate:** All open questions are resolved (zero open questions). Do not start until `ll3flk` reaches `executed` (`- Item-Dependencies:`). Apply the sibling overlap rule before editing `actions.py` or `details.py`.
2. **Scope fence:** Declared scope is the nine paths in `- Scope-Paths:`. If an out-of-scope edit is required or a declared path is left unmodified, justify it via `--scope-reason` or `--scope-ack` at finalize.
3. **Honesty rule:** You MUST paste the actual runner outputs into `V-01` through `V-05` `Observed evidence:` fields (never claim un-run success, and report skipped tests as skipped).
4. **Path-scoped commits:** Commit only the files you changed via `aw commit ogpfbh -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: leave lifecycle finalization (`aw ipd finalize`) to the runner when executing in a managed lane, or run `aw ipd finalize ogpfbh` as a post-gate step when executing standalone.
