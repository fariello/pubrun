# IPD: Complete run_label parity and TUI exec rerun and bundle actions

- Date: 2026-11-28
- Kind: child
- Concern: use-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/config.py, src/pubrun/tracker.py, src/pubrun/status.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/details.py, docs/api.md, tests/test_label_and_tui_parity.py
- Item-Dependencies: executed:ll3flk
- Status: to-review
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

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-28 draft (Antigravity): created.
- 2026-11-28 /assess use-cases (Antigravity): assessed; proposed 5 changes closing UC-05 and UC-06.

## Goal

Give researchers symmetric `run_label` support across Python `start()` / `tracked_run()` / `PUBRUN_LABEL` and `pubrun status`, and close verified TUI parity and safety gaps (`exec_wrapper` lock-only rerun command reconstruction, share-safe bundle export vs local raw archive warning, and missing run metadata in `RunDetailsView`).

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item is one focused step and its matching V-item requires pasted empirical output. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Make `run_label` symmetric across Python API, env/config, and `pubrun status`

- [ ] E-01 Update `src/pubrun/config.py` (`_CORE_SHORTCUTS` and `_resolve_layers_with_anchor`) and `src/pubrun/tracker.py` (`Run.__init__` / manifest `run` section builder) to accept `label` as a `[core]` shortcut (`pubrun.start(label="...")`, `pubrun.tracked_run(label="...")`), read `PUBRUN_LABEL` from `os.environ` (with API override precedence over env, local, and user layers), and write sanitized non-empty `run.run_label` into `manifest.json` and `.pubrun.lock`.
  - Depends on: none
  - Expected outcome: Calling `pubrun.start(label="baseline-lr1e-3")` or running with `PUBRUN_LABEL=ablation-no-norm` records `manifest["run"]["run_label"]` with zero unrecognized-kwarg warnings and validates against `schemas/manifest.schema.json`.
  - Execution state: pending

- [ ] E-02 Update `src/pubrun/status.py` (`RunInfo`, `filter_runs`, `render_inspect`, `render_verbose_list`, and JSON serialization helpers) to load `run.run_label` (falling back to `.pubrun.lock` `run_label`), match `run_label` in `-f` / `--filter` substring/regex queries, include `run_label` in `pubrun status --json`, and display `Label:` in `status -i` / `status -v` output when set.
  - Depends on: E-01
  - Expected outcome: `pubrun status -f baseline-lr1e-3` finds labeled Python and `exec` runs, `pubrun status --json` includes `"run_label"`, and `pubrun status -i` / `status -v` display the label.
  - Execution state: pending

### Task group 2: Fix TUI `exec` rerun safety, share-safe bundling, and details metadata parity

- [ ] E-03 Update `src/pubrun/tui/widgets/actions.py` (`_build_rerun_command`) to detect `lock_data.get("exec_wrapper") is True` (matching `src/pubrun/__main__.py::_run_rerun`) and reconstruct the wrapped executable command directly without prepending `"python"`.
  - Depends on: none
  - Expected outcome: For a lock-only `pubrun exec` run (such as `./target/release/solver --iters 100`), `_build_rerun_command` preserves its `str` return type and emits `"./target/release/solver --iters 100"` (with `cd <cwd> && ` / PowerShell newline prefix when `cwd` is set) instead of prepending `"python"`, while Python lock-only runs retain existing `"python"` behavior.
  - Execution state: pending

- [ ] E-04 Update `src/pubrun/tui/widgets/actions.py` (`ActionsPanel`) to clearly label local raw archiving as unredacted/local-only (`Archive Local Copy (Unredacted)`) with an explicit notification that it is not share-safe, add an `Export Share-Safe Bundle` action delegating to `pubrun.bundle.export.export_bundle`, and update `src/pubrun/tui/widgets/details.py` (`RunDetailsView.update_general_pane`) to display `run_label`, `parent_run_id`, and `invocation.executable` identity for `exec` runs.
  - Depends on: E-01, E-02
  - Expected outcome: TUI users can export a schema-redacted share-safe bundle directly from `ActionsPanel`, see an explicit warning when creating a raw local archive, and view `run_label`, `parent_run_id`, and `exec` executable metadata in `RunDetailsView`.
  - Execution state: pending

### Task group 3: Sync documentation and add end-to-end tests

- [ ] E-05 Update `docs/api.md` (document `label` shortcut on `start()` / `tracked_run()` and `PUBRUN_LABEL`) and add behavior tests in `tests/test_label_and_tui_parity.py` verifying Python `start(label=...)` / `PUBRUN_LABEL`, `status -f` / `--json` / `-i` label support, TUI `_build_rerun_command` on `exec_wrapper` vs Python locks, TUI share-safe bundle export (redacting sensitive env vars) vs local raw archive notice, and `RunDetailsView` rendering of `run_label`, `parent_run_id`, and `executable`.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `pytest tests/test_label_and_tui_parity.py`, `pytest tests/test_reconciliation_downstream_use_cases.py`, and the full `pytest` suite pass with zero failures.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `schemas/manifest.schema.json` already defines `run.run_label`, `src/pubrun/exec_wrapper/runner.py` already populates it from `--label`, `src/pubrun/report/diagnostics.py::print_report` already prints `Label:`, and `src/pubrun/bundle/share_safety.py` already allowlists `"run_label"`.
- `src/pubrun/config.py::_CORE_SHORTCUTS` currently contains `{"profile", "output_dir", "auto_start", "meta_ref", "group"}`; adding `"label"` follows the exact same layer precedence (`built-in` < `user` < `local` < `env` < `api`) used by `group` and `PUBRUN_GROUP`.
- `src/pubrun/__main__.py::_run_rerun` already checks `bool(lock_data.get("exec_wrapper"))` before prepending a Python interpreter; `src/pubrun/tui/widgets/actions.py::_build_rerun_command` diverged by unconditionally prepending `"python"`.
- `Item-Dependencies: executed:ll3flk` ensures `ogpfbh` builds cleanly on top of `ll3flk`'s changes to `src/pubrun/status.py` and `src/pubrun/tui/widgets/details.py` and re-validates both test suites together.

## Findings

| Finding ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| UC-05 | Medium | Low | Researcher / Power User | `run.run_label` is only settable via `pubrun exec --label` and displayed in `pubrun show`; Python `pubrun.start(label=...)` triggers an unrecognized-kwarg warning, `PUBRUN_LABEL` does not exist, and `src/pubrun/status.py::RunInfo` / `filter_runs` / `--json` / verbose renders ignore `run_label`. |
| UC-06 | Medium | Low | TUI Operator / Researcher | `src/pubrun/tui/widgets/actions.py::_build_rerun_command` unconditionally prepends `"python"` for lock-only `exec_wrapper` runs; `ActionsPanel.archive_selected_run` writes an unredacted raw ZIP without warning it is not share-safe and provides no `pubrun bundle` export action; `RunDetailsView.update_general_pane` omits `run_label`, `parent_run_id`, and `invocation.executable`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/config.py` & `src/pubrun/tracker.py`**: Add `"label"` to `_CORE_SHORTCUTS`, read `PUBRUN_LABEL` in `_resolve_layers_with_anchor`, and populate `run.run_label` (trimmed, bounded string) in `Run` manifests and `.pubrun.lock`.
2. **`src/pubrun/status.py`**: Load `run_label` on `RunInfo` (from `manifest.json` or `.pubrun.lock`), include it in `filter_runs` search targets, JSON output, and inspect/verbose text renders.
3. **`src/pubrun/tui/widgets/actions.py`**: Fix `_build_rerun_command` to skip `"python"` when `lock_data.get("exec_wrapper") is True`; rename/clarify local unredacted archive button and toast message; add an `Export Share-Safe Bundle` button calling `pubrun.bundle.export.export_bundle` to `<output_dir>/bundles/<run_id>.pubrun-bundle.zip` (or `.tar.gz` consistent with CLI defaults) and reporting the redaction summary.
4. **`src/pubrun/tui/widgets/details.py`**: Display `run_label`, `parent_run_id`, and `invocation.executable` (path/basename/hash) in `RunDetailsView.update_general_pane` while preserving `ll3flk`'s reconciliation and crash-summary display.
5. **`docs/api.md` & `tests/test_label_and_tui_parity.py`**: Sync API documentation and add end-to-end tests.

## Deferred / out of scope (with reason)

- Bundling arbitrary `pubrun.report()` / `pubrun.artifact()` user files inside share-safe bundles is deferred in orchestrator `vyqd2t` (UC-10, High Security risk).
  - Carrier-Declined: deferred in orchestrator `vyqd2t` due to High security risk (arbitrary user files cannot be safely redacted automatically).
- Automatic `PUBRUN_PARENT_RUN_ID` injection into `os.environ` from Python `Run` is deferred in orchestrator `vyqd2t` (UC-09, Medium-High Functionality risk).
  - Carrier-Declined: deferred in orchestrator `vyqd2t` due to Medium-High functionality risk (mutating `os.environ` in-process can affect user code and nested threads).

## Scope check

- Over-scope: none. Scoped tightly to `run_label` parity and the three verified TUI action/details defects.
- Under-scope: none. Covers UC-05 and UC-06 end-to-end across Python API, CLI `status`, and TUI widgets.

## Required tests / validation

- Run `pytest tests/test_label_and_tui_parity.py tests/test_reconciliation_downstream_use_cases.py tests/test_tui_logic.py tests/test_status_cli.py tests/test_api.py` and paste actual output.
- Run full test suite `pytest` (confirming cross-IPD compatibility with `ll3flk`) and paste actual summary output.

## Spec / documentation sync

- Update `docs/api.md` to document `label` on `pubrun.start()` / `pubrun.tracked_run()` and the `PUBRUN_LABEL` environment variable.

## Open questions

None. All semantics follow existing `group` / `PUBRUN_GROUP`, `pubrun exec --label`, and `pubrun.bundle.export.export_bundle` contracts.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste `pytest` output verifying `pubrun.start(label="...")`, `pubrun.tracked_run(label="...")`, and `PUBRUN_LABEL=...` write `manifest["run"]["run_label"]` with no warnings and pass `schemas/manifest.schema.json` validation.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `pytest` output verifying `pubrun status -f <label>`, `pubrun status --json`, and `pubrun status -i` surface `run_label` for both Python and `pubrun exec` runs.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `pytest` output verifying `src/pubrun/tui/widgets/actions.py::_build_rerun_command` omits `"python"` for `exec_wrapper: true` lock-only runs and preserves `"python"` for Python lock-only runs.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `pytest` output verifying TUI share-safe bundle export creates a redacted bundle (secrets stripped via `export_bundle`), raw local archive surfaces an explicit unredacted warning, and `RunDetailsView.update_general_pane` renders `run_label`, `parent_run_id`, and `invocation.executable` alongside `ll3flk`'s reconciliation details.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste `git diff --stat` showing `docs/api.md` and `tests/test_label_and_tui_parity.py`, plus full `pytest` output (including `tests/test_reconciliation_downstream_use_cases.py`) with zero failures.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not execute until this plan is reviewed, all blocking open questions are resolved, a human approves it (`Status: approved`), and `ll3flk` reaches `executed`. When executed: execute each `E-*` item and verify every `V-*` item in a separate pass; stay within `- Scope-Paths:` (if an out-of-scope edit is required or a declared path is unmodified, justify it via `--scope-reason` or `--scope-ack` at finalize); you MUST paste the actual runner outputs into `V-01` through `V-05` (never claim un-run success); commit only the files you changed via path-scoped `aw commit ogpfbh -- <paths>` and never push without an explicit human request; and leave lifecycle finalization (`aw ipd finalize`) to the runner when executing in a runner lane, or run `aw ipd finalize` as a post-gate step when executing standalone.
