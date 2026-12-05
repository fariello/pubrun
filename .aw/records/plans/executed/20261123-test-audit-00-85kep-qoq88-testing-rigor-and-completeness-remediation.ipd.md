---
id: 85kep-qoq88
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/85kep-qoq88.jsonl; use `aw show 85kep-qoq88`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Testing rigor and completeness remediation

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Concern

Testing rigor and completeness audit across the `pubrun` source package, test suite, Continuous Integration (CI) workflows, static type checking, examples, and benchmark/intake validation scripts.

## Scope

Whole repository substance (`src/pubrun/`, `tests/`, `.github/workflows/ci.yml`, `.github/scripts/`, `benchmarks/`, `examples/`, `pyproject.toml`, `tox.ini`, `hatch_build.py`, `schemas/`), excluding `.aw/` process artifacts and work already completed by the 11 executed bug/hygiene plans (`21hiv-mah18`, `86sur-rax38`, `64wup-nuw53`, `57noz-yip12`, `51daw-rem63`, `99gim-haj41`, `23yan-miy70`, `97zoh-far73`, `80sim-qes66`, `95cef-dix10`, `14kos-wax35`) and graduated backlog item `63wiv-wak70` (tracked in reviewed plan `34yib-wun32`).

## Goal

Close the 17 actionable testing, CI-gating, type-checking, test-hygiene, capture, command-line interface (CLI), and terminal user interface (TUI) verification gaps surfaced by `/assess-testing` (run record `.aw/workflow-artifacts/assess-testing/20261123-085500/`), together with the concrete production defects surfaced during child plan reviews. Coordinate execution through 8 right-sized child Implementation Plan Documents (IPDs) with `59rer-mek11` serialized after `39roj-poq64` (`executed:39roj-poq64`) for `pyproject.toml`, `.github/workflows/ci.yml`, `CONTRIBUTING.md`, and `CHANGELOG.md`; remaining additive overlaps across isolated worktrees (`CHANGELOG.md`, `src/pubrun/__main__.py` between `59rer-mek11` and `21suv-sav16`, and `src/pubrun/tui/widgets/actions.py` between `59rer-mek11` and `47yaf-tef30`) touch disjoint sections and integrate through the runner's merge-and-revalidate gate.

### Set dependency architecture

```mermaid
flowchart TD
    O1["01 39roj-poq64: CI, tox, excluded suites, examples & coverage gate"]
    O2["02 59rer-mek11: mypy repair & CI type ratchet"]
    O3["03 91cuw-nex33: isolation, leaks, sleeps & code-pinning removal"]
    O4["04 45cig-gur78: silent-skip hardening & vacuous test repair"]
    O5["05 84zod-yub17: capture security/provenance fixes & tests"]
    O6["06 82dip-zax17: platform capture seams & cross-platform tests"]
    O7["07 21suv-sav16: CLI, liveness/EOF fixes, status & render negative paths"]
    O8["08 47yaf-tef30: TUI git/archive/TOML fixes & Pilot widget tests"]
    ORCH["00 85kep-qoq88: orchestrator retirement"]

    O1 --> O2
    O1 --> ORCH
    O2 --> ORCH
    O3 --> ORCH
    O4 --> ORCH
    O5 --> ORCH
    O6 --> ORCH
    O7 --> ORCH
    O8 --> ORCH
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Child plan execution confirmation

- [ ] E-01 CONFIRM 39roj-poq64 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261123-test-audit-01-39roj-poq64-ci-pipeline-tox-excluded-suites-examples-and-coverage-gate.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-02 CONFIRM 59rer-mek11 REACHED executed
  - Depends on: E-01
  - Expected outcome: `.aw/records/plans/executed/20261123-test-audit-02-59rer-mek11-mypy-type-check-repair-and-ci-type-gate.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-03 CONFIRM 91cuw-nex33 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261123-test-audit-03-91cuw-nex33-test-isolation-global-state-leaks-flaky-sleeps-and-code-pinn.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-04 CONFIRM 45cig-gur78 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261123-test-audit-04-45cig-gur78-silent-skip-hardening-and-vacuous-or-zero-assertion-test-rep.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-05 CONFIRM 84zod-yub17 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261123-test-audit-05-84zod-yub17-capture-security-and-provenance-tests-for-invocation-redacti.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-06 CONFIRM 82dip-zax17 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261123-test-audit-06-82dip-zax17-platform-capture-tests-and-testable-seams-for-hardware-files.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-07 CONFIRM 21suv-sav16 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261123-test-audit-07-21suv-sav16-cli-status-diagnostics-and-render-negative-paths-and-asserti.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-08 CONFIRM 47yaf-tef30 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261123-test-audit-08-47yaf-tef30-tui-interactive-wiring-and-widget-failure-path-tests.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `39roj-poq64` | `20261123-test-audit-01-39roj-poq64-ci-pipeline-tox-excluded-suites-examples-and-coverage-gate.ipd.md` | Gates excluded `.github/scripts/` and `benchmarks/` contract suites, non-TUI installs (fixing two `tests/test_tui.py` failures when Textual is absent), real wheel/sdist builds, `tox.ini`, `pyproject.toml` `addopts` / `slow` marker / CI coverage floor, `examples/verify_all.py` isolation, example smoke tests, and contributor docs (`benchmarks/README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`); removes `benchmarks/test_benchmarks.py` code-pinning regex. | none |
| 02 | `59rer-mek11` | `20261123-test-audit-02-59rer-mek11-mypy-type-check-repair-and-ci-type-gate.ipd.md` | Fixes duplicate-module import in `src/pubrun/__main__.py`, fixes real type defects in `__main__.py`, `actions.py`, `diff.py`, and `reproducibility.py`, configures the `[tool.mypy]` ratchet in `pyproject.toml`, adds a blocking Linux `typecheck` CI job, adds `tests/test_type_repair_regressions.py`, and updates `CONTRIBUTING.md` and `CHANGELOG.md`. | 01 |
| 03 | `91cuw-nex33` | `20261123-test-audit-03-91cuw-nex33-test-isolation-global-state-leaks-flaky-sleeps-and-code-pinn.ipd.md` | Extends `tests/conftest.py` isolation resets (with regression coverage in `tests/test_conftest_isolation.py`), fixes `test_signals.py`/`test_env_capture.py`/`test_resources.py`/`test_startup_overhead_writes.py` leaks and fixed sleeps, and replaces code-pinning/private-dict tests in `test_bench_command.py`, `benchmarks/test_pull_submissions.py`, and `test_output.py`. | none |
| 04 | `45cig-gur78` | `20261123-test-audit-04-45cig-gur78-silent-skip-hardening-and-vacuous-or-zero-assertion-test-rep.ipd.md` | Hardens silent skips in `test_manifest_schema.py` and `test_methods_multi.py`, and repairs zero-assertion, vacuous, and tautological tests in `test_capture_engines.py`, `test_tracker.py`, `test_quality.py`, `test_new_features.py`, `test_capture.py`, and `test_api.py`. | none |
| 05 | `84zod-yub17` | `20261123-test-audit-05-84zod-yub17-capture-security-and-provenance-tests-for-invocation-redacti.ipd.md` | Fixes four capture defects (`invocation.inputs` secret-flag leak, hyphenated OpenAI `sk-proj-...` redaction, `pathlib.Path` in `sys.argv` failing `invocation`, and silent unknown `[capture.profiling].backend`), updates `docs/manifest.md` and `CHANGELOG.md`, and adds tests for `invocation.py`, `redaction.py`, `file_io.py`, core fallbacks, and `test_sanitize_paths.py`. | none |
| 06 | `82dip-zax17` | `20261123-test-audit-06-82dip-zax17-platform-capture-tests-and-testable-seams-for-hardware-files.ipd.md` | Adds backward-compatible testable seams in `filesystem.py`, `system_metrics.py`, and `resources.py`, hardens silent skips in `test_liveness.py`, and adds cross-platform unit tests in `test_hardware.py`, `test_liveness.py`, and `test_platform_capture_seams.py`. | none |
| 07 | `21suv-sav16` | `20261123-test-audit-07-21suv-sav16-cli-status-diagnostics-and-render-negative-paths-and-asserti.ipd.md` | Fixes `python -m <package>` live-process detection in `src/pubrun/capture/liveness.py` and `--create-config` end-of-file (EOF) handling in `src/pubrun/__main__.py`, strengthens CLI/status/report/render assertions, fixes subprocess helpers and relative timestamps, hardens `test_status.py` skips, adds `tests/test_cli_negative_paths.py`, and updates `CHANGELOG.md`. | none |
| 08 | `47yaf-tef30` | `20261123-test-audit-08-47yaf-tef30-tui-interactive-wiring-and-widget-failure-path-tests.ipd.md` | Fixes three TUI defects (`details.py` `git`/`remote_url` null handling and Textual markup escaping, `actions.py` archive error handling, and `config.py` TOML control-character/surrogate escaping), adds Textual Pilot tests in `tests/test_tui_widgets.py`, and updates `CHANGELOG.md`. | none |

## Completion criteria (the whole Set is done only when)

- CI gates excluded `.github/scripts/` and `benchmarks/` contract tests, non-TUI installs, real sdist/wheel build-and-install verification, example smoke tests, `tox.ini`, and a coverage floor, with updated contributor docs. Owner: `39roj-poq64`.
- `mypy` runs cleanly without duplicate-module crashes, real type bugs in `__main__.py`, `actions.py`, `diff.py`, and `reproducibility.py` are fixed, and a blocking Linux `mypy` ratchet job runs in CI. Owner: `59rer-mek11`.
- Global state isolation, leaked threads/hooks, fixed sleeps, and code-pinning tests are eliminated across the test infrastructure. Owner: `91cuw-nex33`.
- Silent bug-masking skips and zero-assertion, vacuous, or tautological core/schema tests are hardened to fail on real regressions. Owner: `45cig-gur78`.
- High-risk capture paths (`invocation.py`, `redaction.py`, `core.py`, `file_io.py`, core fallbacks, and `test_sanitize_paths.py`) fix the four review-confirmed capture defects and have deterministic behavioral tests. Owner: `84zod-yub17`.
- Platform capture modules (`hardware.py`, `filesystem.py`, `system_metrics.py`, `resources.py`, `liveness.py`) expose backward-compatible seams where needed (`filesystem.py`, `system_metrics.py`, `resources.py`) and pass cross-platform unit tests without Linux silent skips. Owner: `82dip-zax17`.
- CLI, `liveness.py` (`python -m`), `--create-config` EOF handling, `status.py`, `diagnostics.py`, and `render.py` negative paths, flags, and assertion rigor are verified with deterministic subprocess and unit tests. Owner: `21suv-sav16`.
- TUI `details.py`/`actions.py`/`config.py` defects are fixed and end-to-end tree-selection wiring plus widget interactive/error flows pass under Textual Pilot. Owner: `47yaf-tef30`.

## Cross-IPD validation

- `59rer-mek11` runs after `39roj-poq64` (`Item-Dependencies: executed:39roj-poq64`) and validates the combined `.github/workflows/ci.yml`, `pyproject.toml`, `CONTRIBUTING.md`, and `CHANGELOG.md` updates (both pytest coverage/markers and `[tool.mypy]`). Owner: `59rer-mek11`.
- Overlapping edits to `src/pubrun/__main__.py` (`59rer-mek11` and `21suv-sav16`), `src/pubrun/tui/widgets/actions.py` (`59rer-mek11` and `47yaf-tef30`), and `CHANGELOG.md` (`39roj-poq64`, `59rer-mek11`, `84zod-yub17`, `21suv-sav16`, `47yaf-tef30`) touch disjoint sections and are validated sequentially on combined `main` by each child's merge-and-revalidate gate. Owners: `39roj-poq64`, `59rer-mek11`, `84zod-yub17`, `21suv-sav16`, `47yaf-tef30`.
- Each child IPD runs `pytest` on its owned test modules and `python3 scripts/sanitize_paths.py --check --all` before transition. Owners: `39roj-poq64`, `59rer-mek11`, `91cuw-nex33`, `45cig-gur78`, `84zod-yub17`, `82dip-zax17`, `21suv-sav16`, `47yaf-tef30`.

## Deferred / out of scope (with reason)

- **T-18 (`src/pubrun/__main__.py::main` 878-line CLI entrypoint refactor and `src/pubrun/report/diagnostics.py` `print_*` stream/exit refactor):** Deferred. Remediation Risk **Medium-High** on **complexity** and **functionality** because refactoring the global `sys.argv`/`NO_COLOR`/`_DISPLAY_UTC`/`pbr` entrypoint risks regressions across all CLI subcommands. Safe behavioral coverage is executed now by `21suv-sav16`.
  - Carrier: 70zif-zut36
- **T-19 (Enabling `pytest-randomly` across all 21 CI jobs and rewriting all 24 source files to clear all 175 legacy `mypy` errors in one sweep):** Deferred. Remediation Risk **Medium-High** on **functionality** and **complexity**. Safe incremental steps are executed now by `91cuw-nex33` (`conftest.py` isolation) and `59rer-mek11` (`__main__.py`, real type bugs, and `[tool.mypy]` ratchet).
  - Carrier: 50piw-foz56

## Scope check

- Over-scope: none. The 11 already-executed bug/hygiene plans (`21hiv-mah18`, `86sur-rax38`, `64wup-nuw53`, `57noz-yip12`, `51daw-rem63`, `99gim-haj41`, `23yan-miy70`, `97zoh-far73`, `80sim-qes66`, `95cef-dix10`, `14kos-wax35`) and graduated backlog item `63wiv-wak70` (reviewed plan `34yib-wun32`) are explicitly excluded to avoid duplication.
- Under-scope: none. Every finding from `/assess-testing` with Remediation Risk Low or Medium is assigned to a child IPD in `## Child IPDs, sequence, and dependencies`, and every child plan (`01`..`08`) is `reviewed` with `- Readiness: go-pending-approval`.

## Required tests / validation

This orchestrator executes no code and runs no tests directly. Each child plan (`39roj-poq64`, `59rer-mek11`, `91cuw-nex33`, `45cig-gur78`, `84zod-yub17`, `82dip-zax17`, `21suv-sav16`, `47yaf-tef30`) executes and records its own targeted `pytest`, `mypy`, build, and `scripts/sanitize_paths.py --check --all` evidence.

## Open questions

None. All child policy questions (`39roj-poq64` `OQ-01` coverage floor and `21suv-sav16` `OQ-01` unknown `show` section behavior) are resolved inside the owning child IPDs.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Confirm `.aw/records/plans/executed/20261123-test-audit-01-39roj-poq64-ci-pipeline-tox-excluded-suites-examples-and-coverage-gate.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`, and paste the output of `aw ipd lint --phase post-transition .aw/records/plans/executed/20261123-test-audit-01-39roj-poq64-ci-pipeline-tox-excluded-suites-examples-and-coverage-gate.ipd.md` showing exit 0 and `conforming`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Confirm `.aw/records/plans/executed/20261123-test-audit-02-59rer-mek11-mypy-type-check-repair-and-ci-type-gate.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`, and paste the output of `aw ipd lint --phase post-transition .aw/records/plans/executed/20261123-test-audit-02-59rer-mek11-mypy-type-check-repair-and-ci-type-gate.ipd.md` showing exit 0 and `conforming`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Confirm `.aw/records/plans/executed/20261123-test-audit-03-91cuw-nex33-test-isolation-global-state-leaks-flaky-sleeps-and-code-pinn.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`, and paste the output of `aw ipd lint --phase post-transition .aw/records/plans/executed/20261123-test-audit-03-91cuw-nex33-test-isolation-global-state-leaks-flaky-sleeps-and-code-pinn.ipd.md` showing exit 0 and `conforming`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Confirm `.aw/records/plans/executed/20261123-test-audit-04-45cig-gur78-silent-skip-hardening-and-vacuous-or-zero-assertion-test-rep.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`, and paste the output of `aw ipd lint --phase post-transition .aw/records/plans/executed/20261123-test-audit-04-45cig-gur78-silent-skip-hardening-and-vacuous-or-zero-assertion-test-rep.ipd.md` showing exit 0 and `conforming`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Confirm `.aw/records/plans/executed/20261123-test-audit-05-84zod-yub17-capture-security-and-provenance-tests-for-invocation-redacti.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`, and paste the output of `aw ipd lint --phase post-transition .aw/records/plans/executed/20261123-test-audit-05-84zod-yub17-capture-security-and-provenance-tests-for-invocation-redacti.ipd.md` showing exit 0 and `conforming`.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Confirm `.aw/records/plans/executed/20261123-test-audit-06-82dip-zax17-platform-capture-tests-and-testable-seams-for-hardware-files.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`, and paste the output of `aw ipd lint --phase post-transition .aw/records/plans/executed/20261123-test-audit-06-82dip-zax17-platform-capture-tests-and-testable-seams-for-hardware-files.ipd.md` showing exit 0 and `conforming`.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: Confirm `.aw/records/plans/executed/20261123-test-audit-07-21suv-sav16-cli-status-diagnostics-and-render-negative-paths-and-asserti.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`, and paste the output of `aw ipd lint --phase post-transition .aw/records/plans/executed/20261123-test-audit-07-21suv-sav16-cli-status-diagnostics-and-render-negative-paths-and-asserti.ipd.md` showing exit 0 and `conforming`.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: Confirm `.aw/records/plans/executed/20261123-test-audit-08-47yaf-tef30-tui-interactive-wiring-and-widget-failure-path-tests.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`, and paste the output of `aw ipd lint --phase post-transition .aw/records/plans/executed/20261123-test-audit-08-47yaf-tef30-tui-interactive-wiring-and-widget-failure-path-tests.ipd.md` showing exit 0 and `conforming`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution begins only after a human approves this orchestrator and its 8 child plans (`- Status: approved`).

Execution contract:
1. **Open-questions precondition:** Zero blocking open questions remain before execution (`## Open questions` is empty, and all child questions are resolved).
2. **Scope declaration:** This Order-0 orchestrator modifies no product code or tests; its declared `- Scope-Paths:` covers only this orchestrator file. If a manual closeout must record an unexpected path change or leave a declared path untouched, justify it with `--scope-reason` or `--scope-ack` at finalize rather than inventing an ad-hoc move.
3. **Validation honesty (HARD MUST):** Every `V-01`..`V-08` validation claim in standalone retirement must paste the actual `aw ipd lint --phase post-transition` output observed on disk. Never claim a child is executed without verifying its executed file.
4. **Path-scoped commit and never-push:** Commit only this orchestrator's retirement files through `aw commit 85kep-qoq88` (or the runner's bookkeeping transaction); never use `git add -A` or `-a`, and never push without explicit human instruction.
5. **Lifecycle transition (conditional runner vs. standalone ownership):** When executed inside `aw oc run` / `aw agy run`, the runner retires this Order-0 orchestrator to `.aw/records/plans/executed/` as a bookkeeping transaction once all 8 children (`39roj-poq64`, `59rer-mek11`, `91cuw-nex33`, `45cig-gur78`, `84zod-yub17`, `82dip-zax17`, `21suv-sav16`, `47yaf-tef30`) reach `executed/`, spending no agent turn; if retired manually outside the runner after all 8 children are executed, run `aw ipd finalize 85kep-qoq88` (never a hand-rolled `git mv` to `executed/`).
