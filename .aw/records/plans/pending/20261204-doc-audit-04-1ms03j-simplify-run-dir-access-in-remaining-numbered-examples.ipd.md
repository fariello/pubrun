# IPD: Simplify run_dir access in remaining numbered examples

- Date: 2026-12-04
- Kind: child
- Concern: Seven numbered example scripts (`examples/01_minimal_start_stop.py`, `02_context_manager.py`, `03_audit_decorator.py`, `04_annotate_events.py`, `05_execution_phases.py`, `08_diff_engine.py`, and `14_ml_train_eval.py`) still use defensive private attribute fallbacks (`getattr(tracker, "_run_dir", None)` or `getattr(getattr(active, "run_tracker", active), "run_dir", None)`) instead of the documented public `tracker.run_dir` and `tracked_run` pass-through `active.run_dir` properties (`docs/api.md` Sections 2 and 5). In addition, this final child owns whole-Set cross-documentation link checking and full example and config/CLI regression validation after siblings `v1dd6x`, `tlpmpl`, and `5om37y` complete.
- Scope: Simplify `run_dir` lookups in those seven example scripts to the public API and run whole-Set validation (markdown link/anchor audit, `examples/verify_all.py`, and targeted `pytest` suites).
- Scope-Paths: examples/01_minimal_start_stop.py, examples/02_context_manager.py, examples/03_audit_decorator.py, examples/04_annotate_events.py, examples/05_execution_phases.py, examples/08_diff_engine.py, examples/14_ml_train_eval.py
- Item-Dependencies: executed:v1dd6x, executed:tlpmpl, executed:5om37y
- Status: to-review
- Work-Kind: chore
- Priority: low
- Set: doc-audit
- Order: 4
- Highest E allocated: 03
- Author: Antigravity model=Gemini
- Id: 1ms03j

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-04 /assess documentation (Antigravity model=Gemini): assessed; proposed remaining example cleanup (DOC-09 part 2) and whole-Set verification for Set doc-audit.

## Goal

Ensure every numbered example script models the idiomatic public `run_dir` API for novices copying code from `examples/`, and validate the entire Set `doc-audit` across all documentation links, examples, and tests.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Simplify example run_dir access and run whole-Set validation

- [ ] E-01 Update `examples/01_minimal_start_stop.py`, `examples/02_context_manager.py`, `examples/03_audit_decorator.py`, and `examples/04_annotate_events.py` to replace private `_run_dir` and `run_tracker` fallbacks with direct public `tracker.run_dir` or `active_run.run_dir` access.
  - Depends on: none
  - Expected outcome: All four examples use clean public `run_dir` properties with no `_run_dir` or `run_tracker` workarounds.
  - Execution state: pending

- [ ] E-02 Update `examples/05_execution_phases.py`, `examples/08_diff_engine.py`, and `examples/14_ml_train_eval.py` to replace private `_run_dir` and `run_tracker` fallbacks with direct public `tracker.run_dir` or `active.run_dir` access.
  - Depends on: none
  - Expected outcome: All three examples use clean public `run_dir` properties with no `_run_dir` or `run_tracker` workarounds.
  - Execution state: pending

- [ ] E-03 Execute whole-Set verification across all changes from `v1dd6x`, `tlpmpl`, `5om37y`, and `1ms03j`: run a markdown link and heading-anchor check across all tracked project `.md` files (excluding `.aw/`), verify zero Unicode em/en dashes (`U+2014`/`U+2013`) in all user-facing markdown docs edited by the Set, run `python3 examples/verify_all.py`, and run `python3 -m pytest tests/test_examples_smoke.py tests/test_example_minimal_research_workflow.py tests/test_config.py tests/test_show_config.py tests/test_cli.py`.
  - Depends on: E-01, E-02
  - Expected outcome: Zero broken markdown links or anchors, zero em/en dashes in Set-edited docs, `[SUCCESS] All examples passed.` from `examples/verify_all.py`, and all pytest suites green.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `tracked_run` exposes pass-through properties (`run_dir`, `run_id`, `config`, `is_active`, `started_at_utc`) documented in `docs/api.md` Section 5 (`pubrun.tracked_run`).
- `Run.run_dir` is a public `Path` attribute; convert with `str(run.run_dir)` or `os.path.join(run.run_dir, ...)` where needed.

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Proposed Action |
|---|---|---|---|---|---|
| `DOC-09` (part 2) | Low | Low | Complete Novice, Software Engineer | `examples/01_minimal_start_stop.py`, `02_context_manager.py`, `03_audit_decorator.py`, `04_annotate_events.py`, `05_execution_phases.py`, `08_diff_engine.py`, and `14_ml_train_eval.py` use `getattr(..., "_run_dir", None)` or `run_tracker` fallbacks instead of the documented public `run_dir` property. | `E-01`, `E-02`, `E-03` |

## Proposed changes (ordered, validatable)

1. `examples/01` through `04` (`E-01`, Remediation Risk: Low): Replace `_run_dir` / `run_tracker` lookups with `tracker.run_dir` / `active_run.run_dir`.
2. `examples/05`, `08`, `14` (`E-02`, Remediation Risk: Low): Replace `_run_dir` / `run_tracker` lookups with `tracker.run_dir` / `active.run_dir`.
3. Whole-Set validation (`E-03`, Remediation Risk: Low): Verify all markdown links/anchors, dash hygiene, `examples/verify_all.py`, and regression tests across the combined Set.

## Deferred / out of scope (with reason)

None within this child plan (see orchestrator `ci35jq` for Set-level out-of-scope items `DOC-10` and `DOC-11`).

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- `python3 examples/verify_all.py`
- `python3 -m pytest tests/test_examples_smoke.py tests/test_example_minimal_research_workflow.py tests/test_config.py tests/test_show_config.py tests/test_cli.py`
- Markdown link and heading-anchor validation script across all project `.md` files (excluding `.aw/`).

## Spec / documentation sync

N/A: this child aligns example code with the already-documented public `run_dir` API and validates the documentation updated by `v1dd6x`, `tlpmpl`, and `5om37y`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Diff of `examples/01_minimal_start_stop.py`, `02_context_manager.py`, `03_audit_decorator.py`, and `04_annotate_events.py` confirming zero `_run_dir` or `run_tracker` references remain.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Diff of `examples/05_execution_phases.py`, `08_diff_engine.py`, and `14_ml_train_eval.py` confirming zero `_run_dir` or `run_tracker` references remain.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted command outputs confirming (a) zero broken markdown links or anchors across tracked project `.md` files, (b) zero Unicode em/en dashes in Set-edited user-facing docs, (c) `[SUCCESS] All examples passed.` from `python3 examples/verify_all.py`, and (d) passing `pytest` summary for `tests/test_examples_smoke.py`, `tests/test_example_minimal_research_workflow.py`, `tests/test_config.py`, `tests/test_show_config.py`, and `tests/test_cli.py`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan (optionally run `/plan-review` first). Follow the agent execution contract: run `aw ipd begin` before edits, commit only files modified for this plan through `aw commit 1ms03j -- <paths>`, paste actual validation outputs into `Observed evidence:`, and complete the terminal lifecycle transition via `aw ipd finalize` once every `E-*` is `performed` and every `V-*` is `pass`.
