# IPD: Coordinate testing rigor and coverage improvements

- Date: 2026-11-28
- Kind: orchestrator
- Concern: testing
- Scope: whole project (pubrun)
- Scope-Paths: none
- Item-Dependencies: none
- Status: to-review
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: c6e0ed0b76c2245e76c4ef5738838e65d9cead8bf64aa4c36df27d70c90f2781
- Coverage-Checked: 2026-11-29 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: chore
- Priority: high
- Set: a1128-test
- Order: 0
- Highest E allocated: 04
- Author: Antigravity
- Id: q2nrrq

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (Low)): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-29 coverage pass (aw oc run): fingerprint c6e0ed0b76c2, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-28 /assess testing (Antigravity): assessed; proposed 9 changes across 4 child plans (1 finding deferred)

## Goal

Coordinate four right-sized child plans that fix subprocess coverage-file isolation, close verified behavioral test gaps across invocation, `pubrun exec`, benchmark Slurm/workload/plotting code, bundle verification, reconciliation, and broken-pipe JSON output, standardize optional `jsonschema` import skips, and tighten CI coverage and type-checking gates for `pubrun`.

```mermaid
flowchart TD
    O1["Order 01 (nnx2ae): Isolation, invocation, exec, Slurm, file_read"] --> O4["Order 04 (vslh3s): CI coverage/mypy gates and whole-Set validation"]
    O2["Order 02 (8h0pq4): Bundle, reconcile, JSON pipe, plot.py tests"] --> O3["Order 03 (z1mzab): Optional jsonschema importorskip"]
    O3 --> O4
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Coordinate child plans in Set a1128-test

- [ ] E-01 CONFIRM nnx2ae REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `nnx2ae` (Order 01) reaches `executed` in `.aw/records/plans/executed/`.
  - Execution state: pending

- [ ] E-02 CONFIRM 8h0pq4 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `8h0pq4` (Order 02) reaches `executed` in `.aw/records/plans/executed/`.
  - Execution state: pending

- [ ] E-03 CONFIRM z1mzab REACHED executed
  - Depends on: E-02
  - Expected outcome: Child plan `z1mzab` (Order 03) reaches `executed` in `.aw/records/plans/executed/`.
  - Execution state: pending

- [ ] E-04 CONFIRM vslh3s REACHED executed
  - Depends on: E-01, E-02, E-03
  - Expected outcome: Child plan `vslh3s` (Order 04) reaches `executed` in `.aw/records/plans/executed/`, completing CI gate tightening and whole-Set validation.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `nnx2ae` | `20261128-a1128-test-01-nnx2ae-fix-coverage-isolation-and-close-runtime-exec-and-bench-work.ipd.md` | Fixes `COVERAGE_FILE` isolation in subprocess coverage tests (`TEST-01`) and adds behavioral tests for `_get_orig_argv`/`_extract_inline_code` (`TEST-02`), `exec_wrapper` passthrough/signals/errors (`TEST-03`), Slurm benchmark wait helpers (`TEST-04`), and `file_read` workload modes (`TEST-06`). | none |
| 02 | `8h0pq4` | `20261128-a1128-test-02-8h0pq4-close-bundle-reconcile-json-broken-pipe-and-plot-py-test-gap.ipd.md` | Adds negative and edge-case unit tests for `.tar.gz` bundle verification, RO-Crate run-ID normalization, legacy Slurm reconciliation env extraction, and JSON broken-pipe neutralization (`TEST-08`), plus creates `benchmarks/test_plot.py` (`TEST-05`). | none |
| 03 | `z1mzab` | `20261128-a1128-test-03-z1mzab-guard-optional-jsonschema-imports-with-pytest-importorskip.ipd.md` | Replaces bare top-level `import jsonschema` with `pytest.importorskip("jsonschema")` across all eight test files that lack skip guards (`TEST-09`). | `executed:8h0pq4` |
| 04 | `vslh3s` | `20261128-a1128-test-04-vslh3s-tighten-ci-coverage-and-mypy-gates-and-run-whole-set-validat.ipd.md` | Raises the CI `--cov-fail-under` gate from `78` to `82`, adds `hatch_build.py` to `[tool.mypy].files`, updates `CONTRIBUTING.md` coverage/test docs (`TEST-07`), and executes whole-Set validation across all test, coverage, example, and mypy gates. | `executed:nnx2ae`, `executed:8h0pq4`, `executed:z1mzab` |

## Completion criteria (the whole Set is done only when)

- Subprocess coverage test isolation prevents `COVERAGE_FILE` clobbering, and invocation, `exec_wrapper`, Slurm benchmark wait, and `file_read` workload tests pass. Owner: `nnx2ae`
- Bundle `.tar.gz`, RO-Crate normalization, legacy Slurm reconciliation, JSON broken-pipe, and `benchmarks/plot.py` tests pass. Owner: `8h0pq4`
- All eight bare-import test modules use `pytest.importorskip("jsonschema")` and still run in full when `jsonschema` is installed. Owner: `z1mzab`
- `.github/workflows/ci.yml` enforces `--cov-fail-under=82`, `pyproject.toml` type-checks `hatch_build.py`, `CONTRIBUTING.md` matches CI commands and threshold, and full-suite validation (`pytest tests/ -p randomly --cov=src --cov-fail-under=82`, extra suites including `benchmarks/test_plot.py`, `examples/verify_all.py`, and cross-platform `mypy`) passes with pasted output. Owner: `vslh3s`

## Cross-IPD validation

- `vslh3s` verifies that changes from `nnx2ae`, `8h0pq4`, and `z1mzab` work together under randomized test order (`-p randomly`), pass the raised `--cov-fail-under=82` coverage gate, pass `tests/test_compatibility.py` against the updated `.github/workflows/ci.yml`, and pass cross-platform `mypy` including `hatch_build.py`. Owner: `vslh3s`

## Deferred / out of scope (with reason)

- `TEST-10` (Subprocess coverage `.pth` instrumentation for `src/pubrun/__main__.py` and mode shims, plus enabling `pytest-xdist` parallel test execution across all 3,404 tests): Remediation Risk is Medium-High on **Complexity** and **Functionality** because global subprocess coverage `.pth` injection alters Python startup behavior inside isolation and startup-overhead tests, and parallel `pytest-xdist` execution requires auditing every signal/filesystem/subprocess test for worker races and adding a new dev/CI dependency. Full rationale is recorded in `.aw/workflow-artifacts/assess-testing/20261128-230700/decisions.md`.
  - Carrier-Declined: deferred in Set `a1128-test` due to Medium-High Complexity and Functionality Remediation Risk (global `.pth` startup-behavior side effects and `pytest-xdist` worker-race audit); full rationale in `.aw/workflow-artifacts/assess-testing/20261128-230700/decisions.md`.

## Scope check

- Over-scope: none. Every child plan addresses verified findings from the `testing` assessment at HEAD `6da3dff` without changing production runtime semantics.
- Under-scope: none. All nine low-risk findings (`TEST-01` through `TEST-09`) are explicitly assigned to Orders 01 through 04, and whole-Set validation is owned by `vslh3s` (Order 04).

## Required tests / validation

This orchestrator runs no tests directly. Child plan `vslh3s` (Order 04) owns whole-Set validation, including `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82`, `pytest .github/scripts/ benchmarks/test_*.py tests/test_compatibility.py -v -p randomly`, `python3 examples/verify_all.py`, and cross-platform `mypy` (`mypy`, `mypy --platform win32`, `mypy --platform darwin`).

## Open questions

None. All decisions are grounded in repository evidence at HEAD `6da3dff`.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Verify `20261128-a1128-test-01-nnx2ae-fix-coverage-isolation-and-close-runtime-exec-and-bench-work.ipd.md` exists in `.aw/records/plans/executed/` with `- Status: executed` and all `V-*` results set to `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Verify `20261128-a1128-test-02-8h0pq4-close-bundle-reconcile-json-broken-pipe-and-plot-py-test-gap.ipd.md` exists in `.aw/records/plans/executed/` with `- Status: executed` and all `V-*` results set to `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Verify `20261128-a1128-test-03-z1mzab-guard-optional-jsonschema-imports-with-pytest-importorskip.ipd.md` exists in `.aw/records/plans/executed/` with `- Status: executed` and all `V-*` results set to `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Verify `20261128-a1128-test-04-vslh3s-tighten-ci-coverage-and-mypy-gates-and-run-whole-set-validat.ipd.md` exists in `.aw/records/plans/executed/` with `- Status: executed`, all `V-*` results set to `pass`, and pasted whole-Set validation outputs.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This orchestrator and its four child plans must be reviewed and explicitly approved by a human (`- Status: approved`) before execution. No code, tests, or CI configurations are modified during assessment. Once all four children (`nnx2ae`, `8h0pq4`, `z1mzab`, `vslh3s`) reach `executed` on disk, in a managed lane the runner retires this orchestrator automatically; if finalizing by hand outside a managed lane, run `aw ipd finalize`. Never push without explicit human instruction.
