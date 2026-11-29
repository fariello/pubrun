# IPD: Guard optional jsonschema imports with pytest.importorskip

- Date: 2026-11-28
- Kind: child
- Concern: testing
- Scope: whole project (pubrun)
- Scope-Paths: tests/test_bundle_export.py, tests/test_bundle_redact.py, tests/test_dir_fingerprint.py, tests/test_exec_cli.py, tests/test_reconcile_cli.py, tests/test_reconcile_core.py, tests/test_reconcile_local.py, tests/test_reconcile_slurm.py
- Item-Dependencies: executed:8h0pq4
- Status: to-review
- Review-Depth: simple
- Work-Kind: chore
- Priority: low
- Set: a1128-test
- Order: 3
- Highest E allocated: 02
- Author: Antigravity
- Id: z1mzab

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-28 /assess testing (Antigravity): assessed; proposed 2 changes covering TEST-09

## Goal

Standardize optional `jsonschema` dependency handling across the eight test files that currently use bare top-level `import jsonschema`, so test collection skips cleanly instead of crashing with `ModuleNotFoundError` in minimal environments without `.[dev]` extras while continuing to run in full whenever `jsonschema` is installed.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Standardize jsonschema importorskip across test modules

- [ ] E-01 Replace bare top-level `import jsonschema` with `jsonschema = pytest.importorskip("jsonschema")` (or per-test `pytest.importorskip("jsonschema")` where only a subset of tests require `jsonschema`) in `tests/test_bundle_export.py`, `tests/test_bundle_redact.py`, `tests/test_dir_fingerprint.py`, and `tests/test_exec_cli.py`.
  - Depends on: none
  - Expected outcome: Each of the four test files collects and skips only `jsonschema`-dependent tests cleanly when `jsonschema` is absent, and executes all tests identically when `jsonschema` is installed.
  - Execution state: pending

- [ ] E-02 Replace bare top-level `import jsonschema` with `jsonschema = pytest.importorskip("jsonschema")` (or per-test `pytest.importorskip("jsonschema")` where only a subset of tests require `jsonschema`) in `tests/test_reconcile_cli.py`, `tests/test_reconcile_core.py`, `tests/test_reconcile_local.py`, and `tests/test_reconcile_slurm.py`.
  - Depends on: none
  - Expected outcome: Each of the four reconciliation test files collects and skips cleanly when `jsonschema` is absent, and executes all tests identically when `jsonschema` is installed.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `tests/test_manifest_schema.py`, `tests/test_exec_consumers.py`, `tests/test_exec_foundation.py`, and `tests/test_signals.py` already use `pytest.importorskip("jsonschema")`, matching the repository's convention for dev/optional test dependencies (`tests/test_tui.py` does the same for `textual`).
- `jsonschema>=4.0` remains listed in `[project.optional-dependencies].dev` in `pyproject.toml`, so all CI `test`, `no-tui`, and `extra-suites` jobs continue to execute every schema validation test.
- Ordering note: this plan depends on `executed:8h0pq4` because both plans touch `tests/test_bundle_export.py` and `tests/test_reconcile_core.py`.

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence |
|---|---|---|---|---|
| TEST-09 | Low | Low (Usability) | QA / Novice Contributor | Eight test files (`tests/test_bundle_export.py`, `tests/test_bundle_redact.py`, `tests/test_dir_fingerprint.py`, `tests/test_exec_cli.py`, `tests/test_reconcile_cli.py`, `tests/test_reconcile_core.py`, `tests/test_reconcile_local.py`, `tests/test_reconcile_slurm.py`) do bare top-level `import jsonschema`, crashing collection with `ModuleNotFoundError` in environments without `jsonschema` instead of skipping cleanly like `tests/test_manifest_schema.py`. |

## Proposed changes (ordered, validatable)

1. **Bundle, directory-fingerprint, and exec CLI tests** (`TEST-09`, Remediation Risk: Low): In `tests/test_bundle_export.py`, `tests/test_bundle_redact.py`, `tests/test_dir_fingerprint.py`, and `tests/test_exec_cli.py`, move `jsonschema = pytest.importorskip("jsonschema")` inside schema-validating tests (or at module level if every test in the file requires `jsonschema`) so non-schema unit tests still run and schema tests skip cleanly when `jsonschema` is unavailable.
2. **Reconciliation tests** (`TEST-09`, Remediation Risk: Low): Apply the same pattern in `tests/test_reconcile_cli.py`, `tests/test_reconcile_core.py`, `tests/test_reconcile_local.py`, and `tests/test_reconcile_slurm.py`.

## Deferred / out of scope (with reason)

- None.

## Scope check

- Over-scope: none. No test logic or schema assertions are weakened or removed; all tests continue to execute whenever `jsonschema` is installed.
- Under-scope: none. All eight bare-import test files discovered by the AST audit of `tests/` are included.

## Required tests / validation

Run all eight updated test modules both normally (with `jsonschema` installed, confirming zero skips) and in a subprocess with `jsonschema` blocked in `sys.modules` via `pytest --collect-only` (confirming zero collection errors).

## Spec / documentation sync

N/A: Internal test-collection hygiene matching existing `tests/test_manifest_schema.py` convention.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste output of `pytest tests/test_bundle_export.py tests/test_bundle_redact.py tests/test_dir_fingerprint.py tests/test_exec_cli.py -v -p randomly` showing exit code 0 and zero skipped tests with `jsonschema` installed, plus output of a subprocess python check blocking `jsonschema` (via a `sys.meta_path` blocker) running `pytest --collect-only` on those 4 files with zero `ImportError`/`ModuleNotFoundError` collection errors.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste output of `pytest tests/test_reconcile_cli.py tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py -v -p randomly` showing exit code 0 and zero skipped tests with `jsonschema` installed, plus output of a subprocess python check blocking `jsonschema` running `pytest --collect-only` on those 4 files with zero `ImportError`/`ModuleNotFoundError` collection errors.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This plan must be reviewed, have all blocking open questions resolved, and be explicitly approved by a human (`Status: approved`) before execution. Do not auto-execute. When executed: stay within `- Scope-Paths:` (if an out-of-scope edit is required or a declared path is unmodified, justify it via `--scope-reason` or `--scope-ack` at finalize); you MUST paste the actual runner outputs into `V-01` and `V-02` (never claim un-run success); commit only the files you changed via path-scoped `aw commit` and never push without an explicit human request; and leave lifecycle finalization (`aw ipd finalize`) to the runner when executing in a runner lane, or run `aw ipd finalize` as a post-gate step when executing standalone.
