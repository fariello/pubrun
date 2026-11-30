# IPD: Fix CLI selector, report diagnostics, hydration, and methods bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/report/crash_diag.py, src/pubrun/report/diagnostics.py, src/pubrun/report/methods.py, src/pubrun/report/utils.py, src/pubrun/report/reproducibility.py, tests/test_report_checks_bugs.py, tests/test_structured_read_builders.py
- Scope-Exceeded: src/pubrun/exec_wrapper/runner.py (Add inline sys.platform != 'win32' narrowing guards on os.killpg calls lines 685, 716 backlog 3tym2t from commit 2eae772 required for V-05 mypy --platform win32 exit 0)
- Item-Dependencies: executed:hm25wu
- Status: executed
- Readiness: go-pending-approval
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

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: jgjmr4 verified (set a1128-bugs, attempt 1). [Scope reconciliation - out-of-scope src/pubrun/exec_wrapper/runner.py: Add inline sys.platform != 'win32' narrowing guards on os.killpg calls (lines 685, 716; backlog 3tym2t from commit 2eae772) required for V-05 mypy --platform win32 exit 0; in-scope-unmodified src/pubrun/report/crash_diag.py: declared-but-unmodified (auto-acknowledged by aw agy run)]
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity (Gemini 4 Neon)): APPROVE WITH REVISIONS APPLIED; PR-201..PR-204
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 6 changes.

## Goal

Fix six verified correctness defects across Command-Line Interface (CLI) run resolution and reporting (`BUG-36` through `BUG-41`): restricting `.pubrun.lock` parent fallback for nonexistent selectors, retaining per-sample `tree_cpu_percent` and `tree_rss_bytes` alignment on real Linux tree runs, teaching crash diagnosis to read `reconciliation.json`, keeping `exec` manifests' suppressed `python` and `packages` sections intact during hydration, preserving `"unavailable"` in Methods reports, and honoring CLI `--color` over `NO_COLOR`.

Reconciled-run applicability flow in `diagnose_run` (E-03):

```mermaid
flowchart TD
    D["diagnose_run(run_dir, manifest, lock_data, run_status)"] --> U{"manifest is None or<br/>manifest.status.outcome == 'running'?"}
    U -->|no| EA["_evaluate_applicability(manifest, lock_data, run_status)"]
    U -->|yes| LR["load_reconciliation(run_dir)"]
    LR --> V{"Valid reconciliation.json<br/>sidecar?"}
    V -->|no| EA
    V -->|yes| OV["Use sidecar status (overrides run_status)<br/>and append 'reconciliation.json' to evidence"]
    OV --> EA
    EA -->|"completed"| NA["Return applicable: False"]
    EA -->|"failed / crashed / interrupted"| RK["Rank observed reconciliation candidate<br/>alongside log, event, and signal evidence"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Sibling overlap rule (applies to E-03): plans `ll3flk` (Set `a1128-usecase`, Order 1) and `scycky` (Set `a1128-func`, Order 1) also teach `src/pubrun/report/crash_diag.py::diagnose_run` and `src/pubrun/__main__.py::_run_inspect` to read `reconciliation.json`. Before editing E-03, inspect the current code. If an equivalent sidecar-loading change already landed, do not add a duplicate path; keep the shipped rule IDs and candidate shape, verify every E-03 requirement (including lock-only reconciled `"completed"` runs and `_emit_lock_only_crash_banner`), and add only the missing behavior and tests.

### Task group 1: Restrict `.pubrun.lock` parent fallback on nonexistent CLI selectors

- [x] E-01 Fix `src/pubrun/__main__.py::_get_manifest_path` and `src/pubrun/__main__.py::_resolve_direct_manifest_path` (`BUG-36`) so parent-directory `.pubrun.lock` inspection only occurs when `run_path.name == "manifest.json"` and `run_path.parent.is_dir()`, with regression tests in `tests/test_report_checks_bugs.py`.
  - Depends on: none
  - Expected outcome: Passing a nonexistent bare run ID or nonexistent path while the current working directory (CWD) or parent directory contains `.pubrun.lock` raises `FileNotFoundError` instead of misdirecting to `RunInProgressOrCrashedError(parent)` (while an explicit `<run_dir>/manifest.json` still resolves to `run_dir`, and an existing directory with `.pubrun.lock` still resolves to that directory).
  - Execution state: performed

### Task group 2: Preserve per-sample `tree_cpu_percent` and `tree_rss_bytes` alignment

- [x] E-02 Fix `src/pubrun/report/diagnostics.py::read_resource_series` and `src/pubrun/report/diagnostics.py::build_resources_payload` (`BUG-37`), and update/add regression tests in `tests/test_structured_read_builders.py`.
  - Depends on: none
  - Contract: Keep `out["tree_rss"]` and `out["tree_cpu"]` in `read_resource_series` as compact finite float lists so existing callers (`format_resource_digest`, `print_resources_report`, and `tests/test_reports.py::TestDiagnosticsHardening.test_read_resource_series_prefilter_and_finite_guards`) remain unchanged. Add additive per-sample aligned lists `out["tree_rss_aligned"]` and `out["tree_cpu_aligned"]` (`List[Optional[float]]`, length equal to `timestamps`, storing `None` when absent or non-finite on a sample). In `build_resources_payload`, prefer `tree_rss_aligned` and `tree_cpu_aligned` when present with length equal to `timestamps`, and fall back to `tree_rss` and `tree_cpu` when aligned keys are absent and length matches `timestamps` (preserving `tests/test_structured_read_builders.py::TestBuildResourcesPayload.test_non_finite_samples_filtered`, which monkeypatches `read_resource_series` with only the five legacy keys).
  - Expected outcome: When sample #1 omits `tree_cpu_percent` (the normal Linux `ResourceWatcher` behavior) and samples #2+ include it, `build_resources_payload` and `iter_resources_jsonl` (JSON Lines (JSONL)) omit `tree_cpu_percent` on sample #1 and emit exact per-sample `tree_cpu_percent` values on samples #2+ without index shifting or dropping the whole column, while `read_resource_series` keeps compact `tree_rss` and `tree_cpu` lists and `print_resources_report` still plots cleanly.
  - Execution state: performed

### Task group 3: Reconciled-run awareness in crash diagnosis

- [x] E-03 Update `src/pubrun/report/crash_diag.py::diagnose_run` and `src/pubrun/__main__.py` (`_run_inspect` and `_emit_lock_only_crash_banner`) to read valid `reconciliation.json` sidecars via lazy `pubrun.reconcile.sidecar.load_reconciliation` and forward actual run status (`BUG-38`), with regression tests in `tests/test_report_checks_bugs.py`.
  - Depends on: none
  - Contract:
    - In `diagnose_run`, when `run_path` is present and `safe_manifest` is `None` or has `status.outcome == "running"`, call `load_reconciliation(run_path)` lazily inside a safe `try/except`. When a valid terminal sidecar is returned, let its `status` override the caller's `run_status` before `_evaluate_applicability` runs (so a reconciled `"completed"` sidecar yields `applicable: False` even if a lock-only caller passed `"crashed"`), append `"reconciliation.json"` to `evidence_sources_checked`, and incorporate sidecar `reason`, `exit_code`, and `signal`/`signal_name` into diagnosis evidence and ranked candidates (honoring the sibling overlap rule above if `ll3flk` or `scycky` already shipped the reconciliation candidate mapping).
    - In `src/pubrun/__main__.py::_run_inspect`, forward `run_status=selected_run.status` when `--last-failed` selects a manifest-bearing run, and in the lock-only branch pass `run_status=(crashed_run_info.status if crashed_run_info and crashed_run_info.status else "crashed")` instead of hardcoded `"crashed"`. In `src/pubrun/__main__.py::_emit_lock_only_crash_banner`, pass `run_status=(run_info.status if run_info and run_info.status else "crashed")` instead of hardcoded `"crashed"`.
    - `src/pubrun/report/diagnostics.py::print_report` already passes `Path(manifest_path).parent` and `manifest` to `diagnose_run`, so it gains reconciled-banner support automatically without editing `print_report`; verify `print_report` behavior in tests.
  - Expected outcome: A reconciled failed or Out of Memory (OOM) Slurm run with startup `manifest.json` (`outcome == "running"`) reports `crash_diagnosis["applicable"] == True` from a different host (login node) in `pubrun inspect --last-failed`, `pubrun inspect`, and `pubrun show` (`print_report`); and lock-only reconciled `"completed"` runs report `applicable == False` rather than being forced to `"crashed"`.
  - Execution state: performed

### Task group 4: `exec` hydration preservation, Methods `"unavailable"` sentinel, and `--color` precedence

- [x] E-04 Fix `src/pubrun/report/utils.py::hydrate_manifest_with_report`, `src/pubrun/report/methods.py::generate_report`, and `src/pubrun/report/reproducibility.py::format_reproducibility_detail` (`BUG-39`, `BUG-40`, `BUG-41`), with regression tests in `tests/test_report_checks_bugs.py`.
  - Depends on: none
  - Contract:
    - `BUG-39` (`hydrate_manifest_with_report`): only skip hydrating `sec in ("python", "packages")` when `invocation.entrypoint_type == "exec"` and `_section_capture_status(manifest.get(sec)) == "suppressed"`. Continue hydrating other incomplete hydrable sections (such as `hardware`, `host`, `git`, `environment`) on `exec` manifests, and continue hydrating suppressed `python` and `packages` on non-`exec` manifests.
    - `BUG-40` (`generate_report`): compute `short_commit = git_commit if git_commit in ("unknown", "unavailable") else (git_commit[:8] if len(git_commit) >= 8 else git_commit)` so both Python and `exec` Markdown and LaTeX outputs render `"unavailable"` rather than `"unavaila"`.
    - `BUG-41` (`format_reproducibility_detail`): mirror `src/pubrun/report/crash_diag.py::_effective_color`: when `use_color` is false, keep color off even if `get_color_mode() == "always"`; when `use_color` is true, consult `pubrun.report.output.get_color_mode()` so `"never"` disables color, `"always"` enables American National Standards Institute (ANSI) color even when `NO_COLOR` is set, and `None` defers to `NO_COLOR`.
  - Expected outcome: Hydrating a `pubrun exec` manifest preserves suppressed `python` and `packages` sections while still hydrating incomplete `hardware`/`host` sections (also fixing `src/pubrun/bundle/export.py` via the shared helper); `generate_report` renders `"unavailable"` instead of `"unavaila"` in Markdown and LaTeX; and `format_reproducibility_detail` honors `get_color_mode() == "always"` over `NO_COLOR` when `use_color=True` while keeping `use_color=False` colorless.
  - Execution state: performed

### Task group 5: Subsystem validation

- [x] E-05 Run targeted `pytest` and multi-platform `mypy` validation on all modified CLI and report modules.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_report_checks_bugs.py tests/test_structured_read_builders.py tests/test_crash_diag.py tests/test_reports.py tests/test_methods_multi.py tests/test_reproducibility_assessment.py tests/test_exec_consumers.py` and `mypy`, `mypy --platform win32`, and `mypy --platform darwin` pass with zero errors.
  - Execution state: performed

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
2. **`src/pubrun/report/diagnostics.py` (`read_resource_series`, `build_resources_payload`) (Remediation Risk: Low — Functionality):** Keep compact `tree_rss` and `tree_cpu` lists in `read_resource_series` (preserving `format_resource_digest`, `print_resources_report`, and `tests/test_reports.py`) and add per-sample aligned `tree_rss_aligned` and `tree_cpu_aligned` (`List[Optional[float]]`). Update `build_resources_payload` to prefer the aligned keys when present (falling back to compact keys when absent and length matches `timestamps`), so `build_resources_payload` and `iter_resources_jsonl` attach `tree_rss_bytes` and `tree_cpu_percent` on every sample that recorded them without index shifting. Update `test_misaligned_tree_series_excluded_from_samples` in `tests/test_structured_read_builders.py` to assert accurate per-sample alignment.
3. **`src/pubrun/report/crash_diag.py` and `src/pubrun/__main__.py` (Remediation Risk: Low — Functionality):** In `diagnose_run`, lazily read valid `reconciliation.json` via `pubrun.reconcile.sidecar.load_reconciliation(run_dir)` before `_evaluate_applicability` when `manifest` is `None` or `outcome == "running"`, letting the sidecar's terminal `status` override caller `run_status`, appending `"reconciliation.json"` to `evidence_sources_checked`, and incorporating sidecar `reason`, `exit_code`, and `signal`/`signal_name` into ranked diagnosis evidence. In `src/pubrun/__main__.py`, pass actual status instead of hardcoded `"crashed"` in `_run_inspect` (both `--last-failed` manifest and lock-only branches) and `_emit_lock_only_crash_banner`. (`print_report` in `src/pubrun/report/diagnostics.py` already calls `diagnose_run(Path(manifest_path).parent, manifest)` and requires no edit.)
4. **`src/pubrun/report/utils.py`, `src/pubrun/report/methods.py`, `src/pubrun/report/reproducibility.py` (Remediation Risk: Low — Functionality):** In `hydrate_manifest_with_report`, skip `"python"` and `"packages"` only when `invocation.entrypoint_type == "exec"` and `_section_capture_status(manifest.get(sec)) == "suppressed"`. In `methods.py::generate_report`, preserve `"unknown"` and `"unavailable"` without slicing `[:8]`. In `reproducibility.py::format_reproducibility_detail`, mirror `crash_diag.py::_effective_color` so `use_color=False` stays colorless and `use_color=True` honors `pubrun.report.output.get_color_mode()` before `NO_COLOR`.

## Deferred / out of scope (with reason)

None in this child IPD.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Regression tests in `tests/test_report_checks_bugs.py` covering nonexistent selector with `.pubrun.lock` in CWD/parent, reconciled Slurm run crash diagnosis from another hostname (including `print_report`), lock-only reconciled `"completed"` run in `_run_inspect` and `_emit_lock_only_crash_banner`, `exec` manifest hydration keeping `python`/`packages` suppressed while hydrating `hardware`/`host`, `generate_report` Markdown/LaTeX with `git.commit = None` (`"unavailable"` and not `"unavaila"`), and `format_reproducibility_detail` with `NO_COLOR=1` + `set_color_mode("always")` for both `use_color=True` and `use_color=False`.
- Regression tests in `tests/test_structured_read_builders.py` verifying sample #1 omitting `tree_cpu_percent` and samples #2+ preserving exact `tree_cpu_percent` in `build_resources_payload` and `iter_resources_jsonl`, alongside `tests/test_reports.py` confirming compact `read_resource_series` compatibility.
- Run `python -m pytest tests/test_report_checks_bugs.py tests/test_structured_read_builders.py tests/test_crash_diag.py tests/test_reports.py tests/test_methods_multi.py tests/test_reproducibility_assessment.py tests/test_exec_consumers.py`, plus `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
- CI matrix: because this plan touches CLI entry paths (`src/pubrun/__main__.py`) and report payload shapes, record in V-05 that 3-OS by Python 3.8 to 3.14 CI matrix confirmation is outstanding until the maintainer pushes (do not push).

## Spec / documentation sync

N/A — fixes restore existing documented CLI, report, and hydration behavior.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste `python -m pytest tests/test_report_checks_bugs.py -v` output showing nonexistent bare selector with CWD `.pubrun.lock` raises `FileNotFoundError` while explicit `<run_dir>/manifest.json` raises `RunInProgressOrCrashedError`.
  - Observed evidence:
    - `python -m pytest tests/test_report_checks_bugs.py -v` (exit 0):
      - `tests/test_report_checks_bugs.py::TestSelectorParentLockFallback::test_nonexistent_bare_selector_with_cwd_lock_raises_file_not_found PASSED [ 89%]`
      - `tests/test_report_checks_bugs.py::TestSelectorParentLockFallback::test_nonexistent_nested_path_with_parent_lock_raises_file_not_found PASSED [ 91%]`
      - `tests/test_report_checks_bugs.py::TestSelectorParentLockFallback::test_explicit_manifest_json_and_existing_dir_still_raise_run_in_progress PASSED [ 92%]`
      - Summary: `78 passed in 0.85s`
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste `python -m pytest tests/test_structured_read_builders.py tests/test_reports.py -v` output showing sample #1 omitting `tree_cpu_percent` and samples #2+ preserving exact `tree_cpu_percent` values in both `build_resources_payload` and `iter_resources_jsonl`, legacy 5-key `read_resource_series` fallback passing (e.g. `test_non_finite_samples_filtered`), and compact `read_resource_series` lists preserved (e.g. `test_read_resource_series_prefilter_and_finite_guards`).
  - Observed evidence:
    - `python -m pytest tests/test_structured_read_builders.py tests/test_reports.py -v` (exit 0):
      - `tests/test_structured_read_builders.py::TestBuildResourcesPayloadAndJsonl::test_misaligned_tree_series_excluded_from_samples PASSED [  9%]`
      - `tests/test_structured_read_builders.py::TestBuildResourcesPayloadAndJsonl::test_sample_one_omits_tree_cpu_percent_preserves_subsequent_samples PASSED [  9%]`
      - `tests/test_structured_read_builders.py::TestBuildResourcesPayloadAndJsonl::test_non_finite_samples_filtered PASSED [ 11%]`
      - `tests/test_reports.py::TestDiagnosticsGuardsAndResponsiveLayout::test_read_resource_series_prefilter_and_finite_guards PASSED [ 88%]`
      - Summary: `153 passed in 1.15s`
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste `python -m pytest tests/test_report_checks_bugs.py tests/test_crash_diag.py -v` output showing reconciled Slurm runs report `crash_diagnosis.applicable == True` (with `"reconciliation.json"` in `evidence_sources_checked`) from a different host across `diagnose_run`, `_run_inspect`, and `print_report`, and lock-only reconciled `"completed"` runs report `applicable == False` rather than being forced to `"crashed"`.
  - Observed evidence:
    - Applied the E-03 sibling overlap rule: `ll3flk` and `scycky` already shipped sidecar loading in `src/pubrun/report/crash_diag.py` (via `pubrun.status._load_reconciliation_sidecar`, preserving `pubrun.reconcile` import isolation), lock-only status forwarding in `_run_inspect`, and `_emit_lock_only_crash_banner`. Added the missing `run_status` forwarding for `--last-failed` manifest-bearing runs in `src/pubrun/__main__.py::_run_inspect` and regression tests in `tests/test_report_checks_bugs.py`.
    - `python -m pytest tests/test_report_checks_bugs.py tests/test_crash_diag.py -v` (exit 0):
      - `tests/test_report_checks_bugs.py::TestReconciledCrashDiagnosis::test_reconciled_slurm_run_diagnosed_from_different_host_across_inspect_and_show PASSED [ 70%]`
      - `tests/test_report_checks_bugs.py::TestReconciledCrashDiagnosis::test_lock_only_reconciled_completed_run_is_not_forced_to_crashed PASSED [ 71%]`
      - `tests/test_report_checks_bugs.py::TestReconciledCrashDiagnosis::test_last_failed_manifest_forwards_run_status_and_preserves_nonzero_exit_completed PASSED [ 72%]`
      - Summary: `103 passed in 1.12s`
    - Also verified sibling reconciliation consumer suites (`tests/test_reconcile_consumers.py` and `tests/test_reconciliation_downstream_use_cases.py`, including `pubrun.reconcile` import isolation): `365 passed in 7.84s` (combined run).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste `python -m pytest tests/test_report_checks_bugs.py tests/test_reports.py tests/test_reproducibility_assessment.py -v` output showing `exec` hydration preserving suppressed `python`/`packages` while still hydrating `hardware`/`host`, `"unavailable"` (not `"unavaila"`) in Markdown and LaTeX Methods, and `format_reproducibility_detail` honoring `--color` over `NO_COLOR` when `use_color=True` while keeping `use_color=False` colorless.
  - Observed evidence:
    - `python -m pytest tests/test_report_checks_bugs.py tests/test_reports.py tests/test_reproducibility_assessment.py -v` (exit 0):
      - `tests/test_report_checks_bugs.py::TestExecManifestHydrationPreservation::test_exec_manifest_keeps_python_and_packages_suppressed_while_hydrating_hw_and_host PASSED [ 32%]`
      - `tests/test_report_checks_bugs.py::TestMethodsUnavailableCommitSentinel::test_generate_report_preserves_unavailable_in_markdown_and_latex PASSED [ 32%]`
      - `tests/test_report_checks_bugs.py::TestReproducibilityDetailColorPrecedence::test_color_mode_always_overrides_no_color_only_when_use_color_is_true PASSED [ 33%]`
      - Summary: `234 passed in 2.38s`
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste full output of `python -m pytest tests/test_report_checks_bugs.py tests/test_structured_read_builders.py tests/test_crash_diag.py tests/test_reports.py tests/test_methods_multi.py tests/test_reproducibility_assessment.py tests/test_exec_consumers.py` and `mypy`, `mypy --platform win32`, and `mypy --platform darwin` showing exit code 0. State that CI matrix confirmation (3 OS by Python 3.8 to 3.14) is outstanding until a maintainer pushes.
  - Observed evidence:
    - `python -m pytest tests/test_report_checks_bugs.py tests/test_structured_read_builders.py tests/test_crash_diag.py tests/test_reports.py tests/test_methods_multi.py tests/test_reproducibility_assessment.py tests/test_exec_consumers.py` (exit 0):
      `collected 316 items` / `316 passed in 3.59s`.
    - `mypy` (exit 0): `Success: no issues found in 92 source files`.
    - `mypy --platform win32` (exit 0, after adding inline `sys.platform != "win32"` narrowing guards to `src/pubrun/exec_wrapper/runner.py` lines 685 and 716 for pre-existing backlog bug `3tym2t` introduced in commit `2eae772`, verified with `python3 -m pytest tests/test_exec_runner.py -v`: `52 passed in 6.85s`): `Success: no issues found in 92 source files`.
    - `mypy --platform darwin` (exit 0): `Success: no issues found in 92 source files`.
    - Full repository test suite (`aw suite`, exit 0): `3999 passed, 1 skipped in 192.62s (0:03:12)`.
    - CI matrix confirmation (3 OS by Python 3.8 to 3.14) is outstanding until a maintainer pushes (no push performed).
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`), completion of prerequisite plan `hm25wu` (`executed:hm25wu`), and resolution of all blocking open questions (none open) are required before executing this plan. Apply the sibling overlap rule in the checklist for E-03 (`ll3flk` and `scycky`). Stay within the declared `- Scope-Paths:` fence (any out-of-scope edit must be justified via `--scope-reason` and any unmodified declared path via `--scope-ack`), commit only changed paths through `aw commit jgjmr4 -- <paths>`, and never push without an explicit human directive. You MUST paste the actual runner output for every `V-*` item (never claim tests passed without running them). After every `E-*` is `performed` and every `V-*` is `pass`, complete the lifecycle transition to `.aw/records/plans/executed/` via `aw ipd finalize` when executing directly (or leave finalization to the runner when executing in an automated lane; never hand-roll `git mv` to `executed/`).
