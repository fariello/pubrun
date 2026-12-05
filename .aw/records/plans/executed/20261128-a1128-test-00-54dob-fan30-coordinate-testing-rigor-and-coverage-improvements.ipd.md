---
id: 54dob-fan30
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/54dob-fan30.jsonl; use `aw show 54dob-fan30`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Coordinate testing rigor and coverage improvements

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

testing

## Scope

whole project (pubrun)

## Goal

Coordinate four right-sized child Implementation Plan Documents (IPDs) that strengthen testing rigor and coverage for `pubrun` without changing production runtime code. Orders 01 and 02 fix subprocess coverage-file and `.pytest_cache` isolation and close verified behavioral test gaps across command-line invocation, `pubrun exec`, benchmark Slurm workload-manager helpers, benchmark workloads and plotting, archive bundle verification, Research Object Crate (RO-Crate) metadata, reconciliation, and broken-pipe JavaScript Object Notation (JSON) output. Order 03 standardizes local optional `jsonschema` import skips, and Order 04 tightens Continuous Integration (CI) coverage and `mypy` gates and executes whole-Set validation.

```mermaid
flowchart TD
    O1["Order 01 (31suh-car30): Coverage/cache isolation, invocation, exec, Slurm, file_read"] --> O4["Order 04 (62xim-yax54): CI coverage/mypy gates and whole-Set validation"]
    O2["Order 02 (75coc-tow30): Bundle, reconcile, JSON pipe, plot.py tests"] --> O3["Order 03 (85kem-dut16): Local jsonschema importorskip"]
    O2 --> O4
    O3 --> O4
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Coordinate child plans in Set a1128-test

- [ ] E-01 CONFIRM 31suh-car30 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `31suh-car30` (Order 01) reaches `executed` in `.aw/records/plans/executed/`.
  - Execution state: pending

- [ ] E-02 CONFIRM 75coc-tow30 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `75coc-tow30` (Order 02) reaches `executed` in `.aw/records/plans/executed/`.
  - Execution state: pending

- [ ] E-03 CONFIRM 85kem-dut16 REACHED executed
  - Depends on: E-02
  - Expected outcome: Child plan `85kem-dut16` (Order 03) reaches `executed` in `.aw/records/plans/executed/`.
  - Execution state: pending

- [ ] E-04 CONFIRM 62xim-yax54 REACHED executed
  - Depends on: E-01, E-02, E-03
  - Expected outcome: Child plan `62xim-yax54` (Order 04) reaches `executed` in `.aw/records/plans/executed/`, completing CI gate tightening and whole-Set validation.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `31suh-car30` | `20261128-a1128-test-01-31suh-car30-fix-coverage-isolation-and-close-runtime-exec-and-bench-work.ipd.md` | Isolates `COVERAGE_FILE`, `COVERAGE_*`/`COV_CORE_*` environment variables, and `.pytest_cache` in subprocess coverage tests (`TEST-01`), and adds behavioral tests for `src/pubrun/capture/invocation.py::_get_orig_argv` and `_extract_inline_code` (`TEST-02`), `src/pubrun/exec_wrapper/runner.py::_passthrough_exec`, `run_exec`, and `src/pubrun/exec_wrapper/signals.py::ExecSignalForwarder` (`TEST-03`), `src/pubrun/__main__.py::_slurm_job_state`, `_slurm_wait_and_contribute`, and `_print_slurm_finish_later` (`TEST-04`), and `src/pubrun/_bench/workloads/file_read.py` (`TEST-06`). | none |
| 02 | `75coc-tow30` | `20261128-a1128-test-02-75coc-tow30-close-bundle-reconcile-json-broken-pipe-and-plot-py-test-gap.ipd.md` | Adds negative and edge-case unit tests for `.tar.gz` bundle verification (`src/pubrun/bundle/export.py`), RO-Crate run-ID normalization and graph validation (`src/pubrun/bundle/rocrate.py`), legacy Slurm reconciliation environment extraction (`src/pubrun/reconcile/engine.py`), and JSON broken-pipe neutralization (`src/pubrun/report/json_output.py`) (`TEST-08`), plus creates `benchmarks/test_plot.py` for `benchmarks/plot.py` (`TEST-05`). | none |
| 03 | `85kem-dut16` | `20261128-a1128-test-03-85kem-dut16-guard-optional-jsonschema-imports-with-pytest-importorskip.ipd.md` | Removes bare top-level `import jsonschema` and guards every schema-validating test (or shared validation helper) locally with `pytest.importorskip("jsonschema")` across all eight mixed test files (`TEST-09`) so non-schema tests continue to run when `jsonschema` is absent. | `executed:75coc-tow30` |
| 04 | `62xim-yax54` | `20261128-a1128-test-04-62xim-yax54-tighten-ci-coverage-and-mypy-gates-and-run-whole-set-validat.ipd.md` | Raises the CI `--cov-fail-under` gate from `78` to `82` in `.github/workflows/ci.yml`, adds `hatch_build.py` to `[tool.mypy].files` in `pyproject.toml`, updates `CONTRIBUTING.md` coverage, extra-suites, and `typecheck` documentation (`TEST-07`), and executes whole-Set validation across all test, coverage, example, compatibility, path-sanitization, and `mypy` gates. | `executed:31suh-car30`, `executed:75coc-tow30`, `executed:85kem-dut16` |

## Completion criteria (the whole Set is done only when)

- Subprocess coverage tests isolate `COVERAGE_FILE`, strip inherited `COVERAGE_*`/`COV_CORE_*` variables, and redirect `.pytest_cache` under `tmp_path`; behavioral tests for invocation, `pubrun exec` and `ExecSignalForwarder`, Slurm benchmark wait helpers, and `file_read` workload modes pass. Owner: `31suh-car30`
- Behavioral tests for `.tar.gz` bundle verification, RO-Crate run-ID normalization and graph rejections, legacy Slurm reconciliation environment extraction, JSON broken-pipe neutralization, and `benchmarks/plot.py` pass. Owner: `75coc-tow30`
- All eight mixed test modules guard `jsonschema` locally inside schema-validating tests (or shared helpers) with `pytest.importorskip("jsonschema")`, collect cleanly with non-schema tests passing and schema tests skipping when `jsonschema` is absent, and run in full with zero `jsonschema`-related skips when `jsonschema` is installed. Owner: `85kem-dut16`
- `.github/workflows/ci.yml` enforces `--cov-fail-under=82`, `pyproject.toml` includes `hatch_build.py` in `[tool.mypy].files`, and `CONTRIBUTING.md` documents the 82% threshold, `benchmarks/test_*.py` extra-suites command, and `hatch_build.py` type-check scope with no em or en dashes. Whole-Set validation passes with pasted output across `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82`, extra suites including `benchmarks/test_plot.py`, `examples/verify_all.py`, `scripts/sanitize_paths.py --check --all`, and all `mypy` checks (Linux, `win32`, `darwin`, downstream Python Enhancement Proposal (PEP) 561 strict mode, and `--python-version 3.10` if present in `.github/workflows/ci.yml`), while explicitly recording that the post-push 3-OS by Python 3.8 to 3.14 CI matrix remains outstanding until pushed. Owner: `62xim-yax54`

## Cross-IPD validation

- `62xim-yax54` verifies that changes from `31suh-car30`, `75coc-tow30`, and `85kem-dut16` work together under randomized test order (`-p randomly`), pass the raised `--cov-fail-under=82` coverage gate, pass `extra-suites` (`.github/scripts/`, `benchmarks/test_*.py` including `benchmarks/test_plot.py`, and `tests/test_compatibility.py` against the updated `.github/workflows/ci.yml`), pass `examples/verify_all.py` and `scripts/sanitize_paths.py --check --all`, and pass cross-platform `mypy` including `hatch_build.py`, downstream PEP 561 strict mode, and `mypy --python-version 3.10` if sibling `69puy-fex94` has added that step. `62xim-yax54` also records that the post-push 3-OS by Python 3.8 to 3.14 CI matrix (including the live `ubuntu-latest` Python 3.12 coverage gate) remains outstanding until a maintainer pushes. Owner: `62xim-yax54`

## Deferred / out of scope (with reason)

- `TEST-10` (Subprocess coverage `.pth` instrumentation for `src/pubrun/__main__.py` and mode shims, plus enabling `pytest-xdist` parallel test execution across the full `tests/` suite, which held 3,404 tests at baseline HEAD `6da3dff`): Remediation Risk is Medium-High on **Complexity** and **Functionality**. Global subprocess coverage `.pth` injection alters Python startup behavior inside isolation and startup-overhead tests. Enabling parallel `pytest-xdist` execution requires auditing every signal, filesystem, and subprocess test for worker races and adding a new dev and CI dependency. This deferral rationale is recorded inline here from local-only `assess-testing` run `20261128-230700` (`.aw/workflow-artifacts/` is gitignored per `.aw/.gitignore`).
  - Carrier-Declined: deferred in Set `a1128-test` due to Medium-High Complexity and Functionality Remediation Risk (global `.pth` startup-behavior side effects and `pytest-xdist` worker-race audit plus new dependency); full rationale recorded inline above (originating from local-only `assess-testing` run `20261128-230700`).

## Scope check

- Over-scope: none. Every child plan addresses verified findings from the `testing` assessment at HEAD `6da3dff` without changing production runtime semantics.
- Under-scope: none. All nine low-risk findings (`TEST-01` through `TEST-09`) are explicitly assigned to Orders 01 through 04, and whole-Set validation is owned by `62xim-yax54` (Order 04).

## Required tests / validation

This orchestrator runs no tests directly. Child plan `62xim-yax54` (Order 04) owns whole-Set validation, including `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82`, `pytest .github/scripts/ benchmarks/test_*.py tests/test_compatibility.py -v -p randomly`, `python3 examples/verify_all.py`, `python3 scripts/sanitize_paths.py --check --all`, and all `mypy` checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`, the downstream PEP 561 `--strict --no-implicit-reexport` check, and `mypy --python-version 3.10` if present in `.github/workflows/ci.yml`), plus recording that the post-push 3-OS by Python 3.8 to 3.14 CI matrix remains outstanding until pushed.

## Open questions

None. All decisions are grounded in repository evidence at HEAD `6da3dff`.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Verify `20261128-a1128-test-01-31suh-car30-fix-coverage-isolation-and-close-runtime-exec-and-bench-work.ipd.md` exists in `.aw/records/plans/executed/` with `- Status: executed` and all `V-*` results set to `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Verify `20261128-a1128-test-02-75coc-tow30-close-bundle-reconcile-json-broken-pipe-and-plot-py-test-gap.ipd.md` exists in `.aw/records/plans/executed/` with `- Status: executed` and all `V-*` results set to `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Verify `20261128-a1128-test-03-85kem-dut16-guard-optional-jsonschema-imports-with-pytest-importorskip.ipd.md` exists in `.aw/records/plans/executed/` with `- Status: executed` and all `V-*` results set to `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Verify `20261128-a1128-test-04-62xim-yax54-tighten-ci-coverage-and-mypy-gates-and-run-whole-set-validat.ipd.md` exists in `.aw/records/plans/executed/` with `- Status: executed`, all `V-*` results set to `pass`, and pasted whole-Set validation outputs (including the explicit post-push CI matrix follow-up statement).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this orchestrator and its four child plans with `- Status: approved`):

1. **Open questions gate:** Zero open questions remain. All four child plans (`31suh-car30`, `75coc-tow30`, `85kem-dut16`, `62xim-yax54`) must be approved before execution.
2. **Scope fence:** Declared scope is `- Scope-Paths: none`. This orchestrator modifies no production code, tests, CI configuration, or documentation; all implementation edits belong to its four child plans.
3. **Honesty rule:** When verifying `V-01` through `V-04`, inspect each executed child plan on disk and record actual observed evidence; never mark a `V-*` item complete from memory or claim un-run validation passed.
4. **Path-scoped commits:** If finalizing outside a managed lane, commit only this orchestrator's lifecycle transition via `aw ipd finalize 54dob-fan30` (or `aw commit`). Never use `git add -A`, never commit unrelated files, and never push or tag without explicit human instruction.
5. **Lifecycle transition:** Once all four children (`31suh-car30`, `75coc-tow30`, `85kem-dut16`, `62xim-yax54`) reach `executed` on disk: in a managed lane, the runner retires this orchestrator automatically; when finalizing standalone outside a managed lane, confirm `aw ipd lint --phase pre-transition` passes and run `aw ipd finalize 54dob-fan30`.
