# IPD: Guard optional jsonschema imports with pytest.importorskip

- Date: 2026-11-28
- Kind: child
- Concern: testing
- Scope: whole project (pubrun)
- Scope-Paths: tests/test_bundle_export.py, tests/test_bundle_redact.py, tests/test_dir_fingerprint.py, tests/test_exec_cli.py, tests/test_reconcile_cli.py, tests/test_reconcile_core.py, tests/test_reconcile_local.py, tests/test_reconcile_slurm.py
- Item-Dependencies: executed:8h0pq4
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: simple
- Work-Kind: chore
- Priority: low
- Set: a1128-test
- Order: 3
- Highest E allocated: 02
- Author: Antigravity
- Id: z1mzab
- Approval: 2026-11-30, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-002, PR-003, PR-004, PR-005
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-28 /assess testing (Antigravity): assessed; proposed 2 changes covering TEST-09

## Goal

Standardize optional `jsonschema` dependency handling across the eight mixed test files that currently use a bare top-level `import jsonschema`, so test collection never crashes with `ModuleNotFoundError` in minimal environments without `.[dev]` extras, non-schema tests continue to execute, only `jsonschema`-dependent tests skip cleanly when `jsonschema` is absent, and all tests run in full whenever `jsonschema` is installed. Because this plan applies one mechanical import-guard pattern across independent test files with no multi-entity schema or branching lifecycle, no diagram is needed (technical-writing requirement 12(c)).

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Standardize jsonschema importorskip across test modules

- [ ] E-01 Remove bare top-level `import jsonschema` and guard every `jsonschema` call site with local `jsonschema = pytest.importorskip("jsonschema")` inside each schema-validating test (or shared validation helper) in `tests/test_bundle_export.py`, `tests/test_bundle_redact.py`, `tests/test_dir_fingerprint.py`, and `tests/test_exec_cli.py`.
  - Depends on: none
  - Expected outcome: Each of these four mixed files contains non-schema unit tests, so do NOT place `pytest.importorskip("jsonschema")` at module top level. Re-derive every `jsonschema` usage in each file at execution time (sibling plans such as `8h0pq4` may have added tests) and bind `jsonschema = pytest.importorskip("jsonschema")` locally inside each schema-validating test (or inside `_validate_manifest` in `tests/test_dir_fingerprint.py`). When `jsonschema` is absent, all four files collect with zero errors, non-schema tests execute and pass, and only `jsonschema`-dependent tests skip cleanly; when `jsonschema` is installed, all tests execute identically with zero `jsonschema`-related skips.
  - Execution state: pending

- [ ] E-02 Remove bare top-level `import jsonschema` and guard every `jsonschema` call site with local `jsonschema = pytest.importorskip("jsonschema")` inside each schema-validating test (or shared validation helper) in `tests/test_reconcile_cli.py`, `tests/test_reconcile_core.py`, `tests/test_reconcile_local.py`, and `tests/test_reconcile_slurm.py`.
  - Depends on: none
  - Expected outcome: Each of these four mixed reconciliation test files contains mostly non-schema unit tests, so do NOT place `pytest.importorskip("jsonschema")` at module top level. Re-derive every `jsonschema` usage in each file at execution time (sibling plans such as `8h0pq4` may have added tests) and bind `jsonschema = pytest.importorskip("jsonschema")` locally inside each schema-validating test. When `jsonschema` is absent, all four files collect with zero errors, non-schema tests execute and pass, and only `jsonschema`-dependent tests skip cleanly; when `jsonschema` is installed, all tests execute identically with zero `jsonschema`-related skips.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `tests/test_manifest_schema.py`, `tests/test_exec_foundation.py`, `tests/test_exec_runner.py`, and `tests/test_signals.py` already use `pytest.importorskip("jsonschema")`, matching the repository's convention for dev/optional test dependencies (`tests/test_tui.py` does the same for `textual`). All eight files in `- Scope-Paths:` already import `pytest` at module top level.
- `jsonschema>=4.0` remains listed in `[project.optional-dependencies].dev` in `pyproject.toml`, so all Continuous Integration (CI) `test`, `no-tui`, and `extra-suites` jobs continue to execute every schema validation test.
- Ordering note: this plan depends on `executed:8h0pq4` because both plans touch `tests/test_bundle_export.py` and `tests/test_reconcile_core.py`.

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence |
|---|---|---|---|---|
| TEST-09 | Low | Low (Usability) | QA / Novice Contributor | Eight test files (`tests/test_bundle_export.py`, `tests/test_bundle_redact.py`, `tests/test_dir_fingerprint.py`, `tests/test_exec_cli.py`, `tests/test_reconcile_cli.py`, `tests/test_reconcile_core.py`, `tests/test_reconcile_local.py`, `tests/test_reconcile_slurm.py`) do bare top-level `import jsonschema`, crashing collection with `ModuleNotFoundError` in environments without `jsonschema` instead of skipping cleanly like `tests/test_manifest_schema.py`. |

## Proposed changes (ordered, validatable)

1. **Bundle, directory-fingerprint, and exec CLI tests** (`TEST-09`, Remediation Risk: Low): In `tests/test_bundle_export.py`, `tests/test_bundle_redact.py`, `tests/test_dir_fingerprint.py`, and `tests/test_exec_cli.py`, remove bare top-level `import jsonschema` and add `jsonschema = pytest.importorskip("jsonschema")` inside every schema-validating test (or inside `_validate_manifest` in `tests/test_dir_fingerprint.py`) so non-schema unit tests still run and schema tests skip cleanly when `jsonschema` is unavailable.
2. **Reconciliation tests** (`TEST-09`, Remediation Risk: Low): Apply the same per-test `jsonschema = pytest.importorskip("jsonschema")` pattern in `tests/test_reconcile_cli.py`, `tests/test_reconcile_core.py`, `tests/test_reconcile_local.py`, and `tests/test_reconcile_slurm.py`.

## Deferred / out of scope (with reason)

- None.

## Scope check

- Over-scope: none. No test logic or schema assertions are weakened or removed; all tests continue to execute whenever `jsonschema` is installed.
- Under-scope: none. All eight bare-import test files discovered by the Abstract Syntax Tree (AST) audit of `tests/` are included; the remaining test files that mention `jsonschema` already guard their imports (`pytest.importorskip` or `try`/`except ImportError`).

## Required tests / validation

Run all eight updated test modules both normally (with `jsonschema` installed, confirming zero `jsonschema`-related skips) and in a subprocess that blocks `jsonschema` via `sys.meta_path` and `sys.modules` (running `pytest`, confirming exit code `0`, zero failures/errors, non-schema tests passing, and `jsonschema`-dependent tests skipping cleanly).

## Spec / documentation sync

N/A: Internal test-collection hygiene matching existing `tests/test_manifest_schema.py` and `tests/test_exec_foundation.py` conventions.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: (1) Paste output of `python -m pytest tests/test_bundle_export.py tests/test_bundle_redact.py tests/test_dir_fingerprint.py tests/test_exec_cli.py -v -p randomly` showing exit code `0` and zero `jsonschema`-related skips (zero skips on Linux/macOS with symlink support; report any platform/symlink skips as skipped) with `jsonschema` installed. (2) Paste output of a subprocess Python run that blocks `jsonschema` via a `sys.meta_path` blocker and clears any `jsonschema` entries in `sys.modules` before invoking `pytest.main(["tests/test_bundle_export.py", "tests/test_bundle_redact.py", "tests/test_dir_fingerprint.py", "tests/test_exec_cli.py", "-v"])`, showing exit code `0`, `0` failures, `0` collection/runtime errors, `passed > 0` (non-schema tests ran), and `skipped > 0` (schema-dependent tests skipped cleanly via `importorskip`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: (1) Paste output of `python -m pytest tests/test_reconcile_cli.py tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py -v -p randomly` showing exit code `0` and zero `jsonschema`-related skips (zero skips on Linux/macOS with symlink support; report any platform/symlink skips as skipped) with `jsonschema` installed. (2) Paste output of a subprocess Python run that blocks `jsonschema` via a `sys.meta_path` blocker and clears any `jsonschema` entries in `sys.modules` before invoking `pytest.main(["tests/test_reconcile_cli.py", "tests/test_reconcile_core.py", "tests/test_reconcile_local.py", "tests/test_reconcile_slurm.py", "-v"])`, showing exit code `0`, `0` failures, `0` collection/runtime errors, `passed > 0` (non-schema tests ran), and `skipped > 0` (schema-dependent tests skipped cleanly via `importorskip`).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves, `- Status: approved`):
1. **Open questions gate:** All open questions are resolved (zero open questions). Do not start until `8h0pq4` reaches `executed` (`- Item-Dependencies:`).
2. **Scope fence:** Declared scope is the eight paths in `- Scope-Paths:`. If an out-of-scope edit is required or a declared path is left unmodified, justify it via `--scope-reason` or `--scope-ack` at finalize. Do not edit production code under `src/`.
3. **Honesty rule:** You MUST paste the actual runner outputs into `V-01` and `V-02` `Observed evidence:` fields (never claim un-run success, and report skipped tests as skipped).
4. **Path-scoped commits:** Commit only the files you changed via `aw commit z1mzab -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: leave lifecycle finalization (`aw ipd finalize`) to the runner when executing in a managed lane, or run `aw ipd finalize z1mzab` as a post-gate step when executing standalone.
