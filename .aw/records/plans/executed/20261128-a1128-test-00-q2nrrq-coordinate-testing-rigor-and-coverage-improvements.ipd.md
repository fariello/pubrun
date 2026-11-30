# IPD: Coordinate testing rigor and coverage improvements

- Date: 2026-11-28
- Kind: orchestrator
- Concern: testing
- Scope: whole project (pubrun)
- Scope-Paths: none
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: a9370a8d5d3040d67c2212fb22736902dbd58242cbd7bd43874fa88c1eacef35
- Coverage-Checked: 2026-11-30 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: chore
- Priority: high
- Set: a1128-test
- Order: 0
- Highest E allocated: 04
- Author: Antigravity
- Id: q2nrrq

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set a1128-test reached executed, so the runner (run run-20261130T045423Z-3023925) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: nnx2ae, 8h0pq4, z1mzab, vslh3s.
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-30 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-003..PR-006
- 2026-11-30 coverage pass (aw oc run): fingerprint a9370a8d5d30, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (Low)): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-29 coverage pass (aw oc run): fingerprint c6e0ed0b76c2, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-28 /assess testing (Antigravity): assessed; proposed 9 changes across 4 child plans (1 finding deferred)

## Goal

Coordinate four right-sized child Implementation Plan Documents (IPDs) that strengthen testing rigor and coverage for `pubrun` without changing production runtime code. Orders 01 and 02 fix subprocess coverage-file and `.pytest_cache` isolation and close verified behavioral test gaps across command-line invocation, `pubrun exec`, benchmark Slurm workload-manager helpers, benchmark workloads and plotting, archive bundle verification, Research Object Crate (RO-Crate) metadata, reconciliation, and broken-pipe JavaScript Object Notation (JSON) output. Order 03 standardizes local optional `jsonschema` import skips, and Order 04 tightens Continuous Integration (CI) coverage and `mypy` gates and executes whole-Set validation.

```mermaid
flowchart TD
    O1["Order 01 (nnx2ae): Coverage/cache isolation, invocation, exec, Slurm, file_read"] --> O4["Order 04 (vslh3s): CI coverage/mypy gates and whole-Set validation"]
    O2["Order 02 (8h0pq4): Bundle, reconcile, JSON pipe, plot.py tests"] --> O3["Order 03 (z1mzab): Local jsonschema importorskip"]
    O2 --> O4
    O3 --> O4
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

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
| 01 | `nnx2ae` | `20261128-a1128-test-01-nnx2ae-fix-coverage-isolation-and-close-runtime-exec-and-bench-work.ipd.md` | Isolates `COVERAGE_FILE`, `COVERAGE_*`/`COV_CORE_*` environment variables, and `.pytest_cache` in subprocess coverage tests (`TEST-01`), and adds behavioral tests for `src/pubrun/capture/invocation.py::_get_orig_argv` and `_extract_inline_code` (`TEST-02`), `src/pubrun/exec_wrapper/runner.py::_passthrough_exec`, `run_exec`, and `src/pubrun/exec_wrapper/signals.py::ExecSignalForwarder` (`TEST-03`), `src/pubrun/__main__.py::_slurm_job_state`, `_slurm_wait_and_contribute`, and `_print_slurm_finish_later` (`TEST-04`), and `src/pubrun/_bench/workloads/file_read.py` (`TEST-06`). | none |
| 02 | `8h0pq4` | `20261128-a1128-test-02-8h0pq4-close-bundle-reconcile-json-broken-pipe-and-plot-py-test-gap.ipd.md` | Adds negative and edge-case unit tests for `.tar.gz` bundle verification (`src/pubrun/bundle/export.py`), RO-Crate run-ID normalization and graph validation (`src/pubrun/bundle/rocrate.py`), legacy Slurm reconciliation environment extraction (`src/pubrun/reconcile/engine.py`), and JSON broken-pipe neutralization (`src/pubrun/report/json_output.py`) (`TEST-08`), plus creates `benchmarks/test_plot.py` for `benchmarks/plot.py` (`TEST-05`). | none |
| 03 | `z1mzab` | `20261128-a1128-test-03-z1mzab-guard-optional-jsonschema-imports-with-pytest-importorskip.ipd.md` | Removes bare top-level `import jsonschema` and guards every schema-validating test (or shared validation helper) locally with `pytest.importorskip("jsonschema")` across all eight mixed test files (`TEST-09`) so non-schema tests continue to run when `jsonschema` is absent. | `executed:8h0pq4` |
| 04 | `vslh3s` | `20261128-a1128-test-04-vslh3s-tighten-ci-coverage-and-mypy-gates-and-run-whole-set-validat.ipd.md` | Raises the CI `--cov-fail-under` gate from `78` to `82` in `.github/workflows/ci.yml`, adds `hatch_build.py` to `[tool.mypy].files` in `pyproject.toml`, updates `CONTRIBUTING.md` coverage, extra-suites, and `typecheck` documentation (`TEST-07`), and executes whole-Set validation across all test, coverage, example, compatibility, path-sanitization, and `mypy` gates. | `executed:nnx2ae`, `executed:8h0pq4`, `executed:z1mzab` |

## Completion criteria (the whole Set is done only when)

- Subprocess coverage tests isolate `COVERAGE_FILE`, strip inherited `COVERAGE_*`/`COV_CORE_*` variables, and redirect `.pytest_cache` under `tmp_path`; behavioral tests for invocation, `pubrun exec` and `ExecSignalForwarder`, Slurm benchmark wait helpers, and `file_read` workload modes pass. Owner: `nnx2ae`
- Behavioral tests for `.tar.gz` bundle verification, RO-Crate run-ID normalization and graph rejections, legacy Slurm reconciliation environment extraction, JSON broken-pipe neutralization, and `benchmarks/plot.py` pass. Owner: `8h0pq4`
- All eight mixed test modules guard `jsonschema` locally inside schema-validating tests (or shared helpers) with `pytest.importorskip("jsonschema")`, collect cleanly with non-schema tests passing and schema tests skipping when `jsonschema` is absent, and run in full with zero `jsonschema`-related skips when `jsonschema` is installed. Owner: `z1mzab`
- `.github/workflows/ci.yml` enforces `--cov-fail-under=82`, `pyproject.toml` includes `hatch_build.py` in `[tool.mypy].files`, and `CONTRIBUTING.md` documents the 82% threshold, `benchmarks/test_*.py` extra-suites command, and `hatch_build.py` type-check scope with no em or en dashes. Whole-Set validation passes with pasted output across `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82`, extra suites including `benchmarks/test_plot.py`, `examples/verify_all.py`, `scripts/sanitize_paths.py --check --all`, and all `mypy` checks (Linux, `win32`, `darwin`, downstream Python Enhancement Proposal (PEP) 561 strict mode, and `--python-version 3.10` if present in `.github/workflows/ci.yml`), while explicitly recording that the post-push 3-OS by Python 3.8 to 3.14 CI matrix remains outstanding until pushed. Owner: `vslh3s`

## Cross-IPD validation

- `vslh3s` verifies that changes from `nnx2ae`, `8h0pq4`, and `z1mzab` work together under randomized test order (`-p randomly`), pass the raised `--cov-fail-under=82` coverage gate, pass `extra-suites` (`.github/scripts/`, `benchmarks/test_*.py` including `benchmarks/test_plot.py`, and `tests/test_compatibility.py` against the updated `.github/workflows/ci.yml`), pass `examples/verify_all.py` and `scripts/sanitize_paths.py --check --all`, and pass cross-platform `mypy` including `hatch_build.py`, downstream PEP 561 strict mode, and `mypy --python-version 3.10` if sibling `hs7ist` has added that step. `vslh3s` also records that the post-push 3-OS by Python 3.8 to 3.14 CI matrix (including the live `ubuntu-latest` Python 3.12 coverage gate) remains outstanding until a maintainer pushes. Owner: `vslh3s`

## Deferred / out of scope (with reason)

- `TEST-10` (Subprocess coverage `.pth` instrumentation for `src/pubrun/__main__.py` and mode shims, plus enabling `pytest-xdist` parallel test execution across the full `tests/` suite, which held 3,404 tests at baseline HEAD `6da3dff`): Remediation Risk is Medium-High on **Complexity** and **Functionality**. Global subprocess coverage `.pth` injection alters Python startup behavior inside isolation and startup-overhead tests. Enabling parallel `pytest-xdist` execution requires auditing every signal, filesystem, and subprocess test for worker races and adding a new dev and CI dependency. This deferral rationale is recorded inline here from local-only `assess-testing` run `20261128-230700` (`.aw/workflow-artifacts/` is gitignored per `.aw/.gitignore`).
  - Carrier-Declined: deferred in Set `a1128-test` due to Medium-High Complexity and Functionality Remediation Risk (global `.pth` startup-behavior side effects and `pytest-xdist` worker-race audit plus new dependency); full rationale recorded inline above (originating from local-only `assess-testing` run `20261128-230700`).

## Scope check

- Over-scope: none. Every child plan addresses verified findings from the `testing` assessment at HEAD `6da3dff` without changing production runtime semantics.
- Under-scope: none. All nine low-risk findings (`TEST-01` through `TEST-09`) are explicitly assigned to Orders 01 through 04, and whole-Set validation is owned by `vslh3s` (Order 04).

## Required tests / validation

This orchestrator runs no tests directly. Child plan `vslh3s` (Order 04) owns whole-Set validation, including `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82`, `pytest .github/scripts/ benchmarks/test_*.py tests/test_compatibility.py -v -p randomly`, `python3 examples/verify_all.py`, `python3 scripts/sanitize_paths.py --check --all`, and all `mypy` checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`, the downstream PEP 561 `--strict --no-implicit-reexport` check, and `mypy --python-version 3.10` if present in `.github/workflows/ci.yml`), plus recording that the post-push 3-OS by Python 3.8 to 3.14 CI matrix remains outstanding until pushed.

## Open questions

None. All decisions are grounded in repository evidence at HEAD `6da3dff`.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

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
  - Required evidence: Verify `20261128-a1128-test-04-vslh3s-tighten-ci-coverage-and-mypy-gates-and-run-whole-set-validat.ipd.md` exists in `.aw/records/plans/executed/` with `- Status: executed`, all `V-*` results set to `pass`, and pasted whole-Set validation outputs (including the explicit post-push CI matrix follow-up statement).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this orchestrator and its four child plans with `- Status: approved`):

1. **Open questions gate:** Zero open questions remain. All four child plans (`nnx2ae`, `8h0pq4`, `z1mzab`, `vslh3s`) must be approved before execution.
2. **Scope fence:** Declared scope is `- Scope-Paths: none`. This orchestrator modifies no production code, tests, CI configuration, or documentation; all implementation edits belong to its four child plans.
3. **Honesty rule:** When verifying `V-01` through `V-04`, inspect each executed child plan on disk and record actual observed evidence; never mark a `V-*` item complete from memory or claim un-run validation passed.
4. **Path-scoped commits:** If finalizing outside a managed lane, commit only this orchestrator's lifecycle transition via `aw ipd finalize q2nrrq` (or `aw commit`). Never use `git add -A`, never commit unrelated files, and never push or tag without explicit human instruction.
5. **Lifecycle transition:** Once all four children (`nnx2ae`, `8h0pq4`, `z1mzab`, `vslh3s`) reach `executed` on disk: in a managed lane, the runner retires this orchestrator automatically; when finalizing standalone outside a managed lane, confirm `aw ipd lint --phase pre-transition` passes and run `aw ipd finalize q2nrrq`.
