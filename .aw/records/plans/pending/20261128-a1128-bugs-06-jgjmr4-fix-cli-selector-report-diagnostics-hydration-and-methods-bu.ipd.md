# IPD: Fix CLI selector, report diagnostics, hydration, and methods bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/report/crash_diag.py, src/pubrun/report/diagnostics.py, src/pubrun/report/methods.py, src/pubrun/report/utils.py, src/pubrun/report/reproducibility.py, tests/test_report_checks_bugs.py, tests/test_structured_read_builders.py
- Item-Dependencies: executed:hm25wu
- Status: to-review
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-bugs
- Order: 6
- Highest E allocated: 05
- Author: Antigravity
- Id: jgjmr4

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 6 changes.

## Goal

Fix six verified correctness defects across CLI run resolution and reporting (`BUG-36` through `BUG-41`): restricting `.pubrun.lock` parent fallback for nonexistent selectors, retaining per-sample `tree_cpu_percent` / `tree_rss_bytes` on real Linux tree runs, teaching crash diagnosis to read `reconciliation.json`, keeping `exec` manifests' suppressed `python`/`packages` intact during hydration, preserving `"unavailable"` in Methods reports, and honoring CLI `--color` over `NO_COLOR`.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Restrict `.pubrun.lock` parent fallback on nonexistent CLI selectors

- [ ] E-01 Fix `_get_manifest_path` and `_resolve_direct_manifest_path` in `src/pubrun/__main__.py` (`BUG-36`) so parent-directory `.pubrun.lock` inspection only occurs when `run_path.name == "manifest.json"` and `run_path.parent.is_dir()`, with regression tests in `tests/test_report_checks_bugs.py`.
  - Depends on: none
  - Expected outcome: Passing a nonexistent bare run ID or nonexistent path while CWD or parent contains `.pubrun.lock` raises `FileNotFoundError` instead of misdirecting to `RunInProgressOrCrashedError(parent)` (while `<run_dir>/manifest.json` still resolves to `run_dir`).
  - Execution state: pending

### Task group 2: Preserve per-sample `tree_cpu_percent` and `tree_rss_bytes` alignment

- [ ] E-02 Fix `read_resource_series` / aligned sample reading and `build_resources_payload` in `src/pubrun/report/diagnostics.py` (`BUG-37`), and update/add regression tests in `tests/test_structured_read_builders.py`.
  - Depends on: none
  - Expected outcome: When sample #1 omits `tree_cpu_percent` (the normal Linux `ResourceWatcher` behavior) and samples #2+ include it, `build_resources_payload` and `iter_resources_jsonl` omit `tree_cpu_percent` on sample #1 and emit exact per-sample `tree_cpu_percent` values on samples #2+ without index shifting or dropping the whole column.
  - Execution state: pending

### Task group 3: Reconciled-run awareness in crash diagnosis

- [ ] E-03 Update `diagnose_run` (`src/pubrun/report/crash_diag.py`), `_run_inspect` (`src/pubrun/__main__.py`), and `print_report` (`src/pubrun/report/diagnostics.py`) to read valid `reconciliation.json` sidecars via `load_reconciliation` and forward actual `selected_run.status` (`BUG-38`), with regression tests in `tests/test_report_checks_bugs.py`.
  - Depends on: none
  - Expected outcome: A reconciled failed/OOM Slurm run with startup `manifest.json` (`outcome == "running"`) reports `crash_diagnosis["applicable"] == True` from a different host (login node) in `pubrun inspect --last-failed` / `inspect` / `show`; and lock-only reconciled `"completed"` runs are not hardcoded as `"crashed"`.
  - Execution state: pending

### Task group 4: `exec` hydration preservation, Methods `"unavailable"` sentinel, and `--color` precedence

- [ ] E-04 Fix `hydrate_manifest_with_report` (`src/pubrun/report/utils.py`), `generate_report` (`src/pubrun/report/methods.py`), and `format_reproducibility_detail` (`src/pubrun/report/reproducibility.py`) (`BUG-39`, `BUG-40`, `BUG-41`), with regression tests in `tests/test_report_checks_bugs.py`.
  - Depends on: none
  - Expected outcome: Hydrating a `pubrun exec` manifest preserves suppressed `python` and `packages` sections (also fixing `bundle/export.py` via the shared helper); `generate_report` renders `"unavailable"` instead of `"unavaila"` in Markdown and LaTeX; and `format_reproducibility_detail` honors `get_color_mode() == "always"` over `NO_COLOR`.
  - Execution state: pending

### Task group 5: Subsystem validation

- [ ] E-05 Run targeted `pytest` and `mypy` validation on all modified CLI and report modules.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_report_checks_bugs.py tests/test_structured_read_builders.py tests/test_crash_diag.py tests/test_reports.py tests/test_methods_multi.py tests/test_reproducibility_assessment.py tests/test_exec_consumers.py` and `mypy` pass with zero errors.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Depends on `executed:hm25wu` so `pubrun.reconcile.sidecar.load_reconciliation` already validates `adapter` and `reason` before `crash_diag.py` consumes it.
- CLI color precedence across `report/output.py` and `report/crash_diag.py`: explicit `--color` (`"always"`) overrides `NO_COLOR`; `--no-color` (`"never"`) disables color; `None` defers to `NO_COLOR`.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-36 | High | Low (Functionality) | Data Integrity | `src/pubrun/__main__.py` (`_get_manifest_path`, `_resolve_direct_manifest_path`): falls back to `run_path.parent / ".pubrun.lock"` for any nonexistent selector, redirecting typos to CWD or parent `.pubrun.lock` (including `close_out_crashed_run` in `pubrun show`). |
| BUG-37 | High | Low (Functionality) | QA Engineer | `src/pubrun/report/diagnostics.py` (`read_resource_series`, `build_resources_payload`): compacts `tree_cpu` / `tree_rss` without preserving sample indices and drops the entire column when `len(tree_cpu_values) != len(timestamps)`, silencing `tree_cpu_percent` on every real Linux `scope="tree"` run because sample #1 omits `tree_cpu_percent`. |
| BUG-38 | High | Low (Functionality) | QA Engineer | `src/pubrun/__main__.py` (`_run_inspect`), `src/pubrun/report/crash_diag.py` (`diagnose_run`, `_evaluate_applicability`), `src/pubrun/report/diagnostics.py` (`print_report`): ignores `reconciliation.json` when startup `manifest.json` has `outcome == "running"` (returning `applicable: False` from a login node) and hardcodes `run_status="crashed"` for lock-only reconciled `"completed"` runs. |
| BUG-39 | High | Low (Functionality) | Software Engineer | `src/pubrun/report/utils.py` (`hydrate_manifest_with_report`): treats `capture_state.status == "suppressed"` as incomplete and overwrites `pubrun exec` manifests' intentionally suppressed `python` and `packages` sections with parent `meta.json` data (affecting `inspect --preflight`, `show`, and `bundle`). |
| BUG-40 | High | Low (Functionality) | QA Engineer | `src/pubrun/report/methods.py` (`generate_report`): slices `git_commit[:8]` without guarding `"unavailable"`, emitting corrupted text ``Git commit `unavaila` `` / `\texttt{unavaila}` in Markdown and LaTeX Methods reports. |
| BUG-41 | Medium | Low (Functionality) | Usability / QA | `src/pubrun/report/reproducibility.py` (`format_reproducibility_detail`): checks `os.environ.get("NO_COLOR")` directly without consulting `pubrun.report.output.get_color_mode()`, ignoring explicit `--color`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/__main__.py` (`_get_manifest_path`, `_resolve_direct_manifest_path`) (Remediation Risk: Low — Functionality):** Only inspect `run_path.parent / ".pubrun.lock"` when `run_path.name == "manifest.json"` and `run_path.parent.is_dir()`; otherwise only inspect `run_path / ".pubrun.lock"` when `run_path.is_dir()`.
2. **`src/pubrun/report/diagnostics.py` (`read_resource_series`, `build_resources_payload`, `print_resources_report`) (Remediation Risk: Low — Functionality):** Preserve per-sample `Optional[float]` alignment for `tree_rss_bytes` and `tree_cpu_percent` (while keeping compact numeric series available for existing callers such as `format_resource_digest`) so `build_resources_payload` / `iter_resources_jsonl` attach `tree_rss_bytes` and `tree_cpu_percent` on every sample that recorded them without index shifting. Update `test_misaligned_tree_series_excluded_from_samples` in `tests/test_structured_read_builders.py` to assert accurate per-sample alignment.
3. **`src/pubrun/report/crash_diag.py`, `src/pubrun/__main__.py`, `src/pubrun/report/diagnostics.py` (Remediation Risk: Low — Functionality):** In `diagnose_run`, read valid `reconciliation.json` via `pubrun.reconcile.sidecar.load_reconciliation(run_dir)` when `manifest` is `None` or `outcome == "running"`, incorporating sidecar `status`, `exit_code`, and `signal` into applicability and diagnosis evidence. In `_run_inspect`, pass `run_status=selected_run.status` and use `crashed_run_info.status` instead of hardcoded `"crashed"` in the lock-only branch.
4. **`src/pubrun/report/utils.py`, `src/pubrun/report/methods.py`, `src/pubrun/report/reproducibility.py` (Remediation Risk: Low — Functionality):** In `hydrate_manifest_with_report`, skip `"python"` and `"packages"` when `invocation.entrypoint_type == "exec"` and the child section has `capture_state.status == "suppressed"`. In `methods.py:generate_report`, preserve `"unknown"` and `"unavailable"` without slicing `[:8]`. In `reproducibility.py:format_reproducibility_detail`, honor `pubrun.report.output.get_color_mode()` before `NO_COLOR`.

## Deferred / out of scope (with reason)

None in this child IPD.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Regression tests in `tests/test_report_checks_bugs.py` covering nonexistent selector with `.pubrun.lock` in CWD/parent, reconciled Slurm run crash diagnosis from another hostname, lock-only reconciled `"completed"` run in `_run_inspect`, `exec` manifest hydration keeping `python`/`packages` suppressed, `generate_report` Markdown/LaTeX with `git.commit = None` (`"unavailable"` and not `"unavaila"`), and `format_reproducibility_detail` with `NO_COLOR=1` + `set_color_mode("always")`.
- Regression tests in `tests/test_structured_read_builders.py` verifying sample #1 omitting `tree_cpu_percent` and samples #2+ preserving exact `tree_cpu_percent` in `build_resources_payload` and `iter_resources_jsonl`.
- Run `python -m pytest tests/test_report_checks_bugs.py tests/test_structured_read_builders.py tests/test_crash_diag.py tests/test_reports.py tests/test_methods_multi.py tests/test_reproducibility_assessment.py tests/test_exec_consumers.py` and `mypy`.

## Spec / documentation sync

N/A — fixes restore existing documented CLI, report, and hydration behavior.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `python -m pytest tests/test_report_checks_bugs.py -v` output showing nonexistent bare selector with CWD `.pubrun.lock` raises `FileNotFoundError` while explicit `<run_dir>/manifest.json` raises `RunInProgressOrCrashedError`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `python -m pytest tests/test_structured_read_builders.py -v` output showing sample #1 omitting `tree_cpu_percent` and samples #2+ preserving exact `tree_cpu_percent` values.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `python -m pytest tests/test_report_checks_bugs.py tests/test_crash_diag.py -v` output showing reconciled Slurm runs report `crash_diagnosis.applicable == True` from a different host and lock-only reconciled `"completed"` runs are not forced to `"crashed"`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `python -m pytest tests/test_report_checks_bugs.py tests/test_reports.py tests/test_reproducibility_assessment.py -v` output showing `exec` hydration preserving suppressed `python`/`packages`, `"unavailable"` (not `"unavaila"`) in Methods, and `--color` overriding `NO_COLOR`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste full output of `python -m pytest tests/test_report_checks_bugs.py tests/test_structured_read_builders.py tests/test_crash_diag.py tests/test_reports.py tests/test_methods_multi.py tests/test_reproducibility_assessment.py tests/test_exec_consumers.py` and `mypy` showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`) and resolution of all blocking open questions are required before executing this plan. Stay within the declared `- Scope-Paths:` fence (any out-of-scope edit must be justified via `--scope-reason` and any unmodified declared path via `--scope-ack`), commit only changed paths through `aw commit <plan> -- <paths>`, and never push without an explicit human directive. You MUST paste the actual runner output for every `V-*` item (never claim tests passed without running them). After every `E-*` is `performed` and every `V-*` is `pass`, complete the lifecycle transition to `.aw/records/plans/executed/` via `aw ipd finalize` when executing directly (or leave finalization to the runner when executing in an automated lane).
