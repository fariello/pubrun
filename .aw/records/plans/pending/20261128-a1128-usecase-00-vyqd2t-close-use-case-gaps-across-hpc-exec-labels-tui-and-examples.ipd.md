# IPD: Close use-case gaps across HPC, exec, labels, TUI, and examples

- Date: 2026-11-28
- Kind: orchestrator
- Concern: use-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/report/crash_diag.py, src/pubrun/report/diagnostics.py, src/pubrun/status.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/actions.py, src/pubrun/__main__.py, src/pubrun/capture/scheduler.py, src/pubrun/report/reproducibility.py, src/pubrun/config.py, src/pubrun/tracker.py, docs/hpc.md, docs/cli.md, docs/api.md, README.md, examples/13_hpc_array_meta_ref.py, examples/14_ml_train_eval.py, examples/15_exec_and_bundle.py, tests/test_reconciliation_downstream_use_cases.py, tests/test_exec_and_scheduler_parity.py, tests/test_label_and_tui_parity.py, tests/test_examples_smoke.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: feature
- Priority: high
- Set: a1128-usecase
- Order: 0
- Highest E allocated: 04
- Author: Antigravity
- Id: vyqd2t

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 draft (Antigravity): created.
- 2026-11-28 /assess use-cases (Antigravity): assessed; proposed 4 child IPDs closing 7 verified use-case gaps (UC-01 through UC-07).

## Goal

Close seven verified end-to-end user, HPC operator, polyglot integrator, and TUI use-case gaps across `pubrun` by coordinating four right-sized child IPDs in Set `a1128-usecase`: out-of-band reconciliation downstream parity (`ll3flk`), non-Python `exec` and multi-scheduler HPC parity (`1vjfcg`), `run_label` and TUI action/details parity (`ogpfbh`), and worked runnable examples (`iuo5kh`).

```mermaid
flowchart LR
    O["vyqd2t (Order 0)<br/>Set Orchestrator"]
    C1["ll3flk (Order 1)<br/>Reconciliation downstream:<br/>inspect, show, clean, ui"]
    C2["1vjfcg (Order 2)<br/>exec sample_hash + preflight<br/>& PBS/LSF/SGE capture"]
    C3["ogpfbh (Order 3)<br/>run_label parity & TUI<br/>exec rerun / bundle / details"]
    C4["iuo5kh (Order 4)<br/>Worked examples:<br/>HPC array, ML, exec+bundle"]

    O --> C1
    O --> C2
    O --> C4
    C1 -->|executed:ll3flk| C3
    O --> C3
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: this orchestrator owns no direct implementation work; every code, documentation, and test change is assigned to one of the four child IPDs below. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD completions

- [ ] E-01 CONFIRM ll3flk REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `ll3flk` (`20261128-a1128-usecase-01-ll3flk-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md`) reaches terminal status `executed` with all `E-*`/`V-*` items passed and full test evidence recorded.
  - Execution state: pending

- [ ] E-02 CONFIRM 1vjfcg REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `1vjfcg` (`20261128-a1128-usecase-02-1vjfcg-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md`) reaches terminal status `executed` with all `E-*`/`V-*` items passed and full test evidence recorded.
  - Execution state: pending

- [ ] E-03 CONFIRM ogpfbh REACHED executed
  - Depends on: E-01
  - Expected outcome: Child IPD `ogpfbh` (`20261128-a1128-usecase-03-ogpfbh-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md`) reaches terminal status `executed` after `ll3flk` with all `E-*`/`V-*` items passed and full test evidence recorded.
  - Execution state: pending

- [ ] E-04 CONFIRM iuo5kh REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `iuo5kh` (`20261128-a1128-usecase-04-iuo5kh-add-worked-hpc-array-ml-train-eval-and-exec-bundle-examples.ipd.md`) reaches terminal status `executed` with all `E-*`/`V-*` items passed and full test evidence recorded.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `ll3flk` | `20261128-a1128-usecase-01-ll3flk-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md` | Propagates validated `reconciliation.json` sidecars into `pubrun inspect` (`crash_diag.py`), `pubrun show` (`diagnostics.py`), `pubrun clean` (`status.py`), and `pubrun ui` (`tui/widgets/details.py`), updates `docs/hpc.md`, and adds end-to-end reconciliation scenario tests (closes UC-01). | none |
| 02 | `1vjfcg` | `20261128-a1128-usecase-02-1vjfcg-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md` | Adds `sample_hash` to `pubrun exec --file-level`, extends `preflight` (`reproducibility.py`) to verify `invocation.executable` identity for `exec` runs, adds zero-subprocess PBS/LSF/SGE environment capture to `capture/scheduler.py`, updates `docs/cli.md` and `docs/hpc.md`, and adds end-to-end tests (closes UC-02, UC-03, UC-04). | none |
| 03 | `ogpfbh` | `20261128-a1128-usecase-03-ogpfbh-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md` | Adds `label` / `PUBRUN_LABEL` / `[core].label` support to Python `Run` and `status.py` (`RunInfo`, `-f`, `--json`, verbose/inspect renders), fixes TUI `_build_rerun_command` for `exec_wrapper` locks, adds TUI share-safe bundle export and raw-archive warning plus missing metadata fields in `RunDetailsView`, updates `docs/api.md`, and adds end-to-end tests (closes UC-05, UC-06). | `executed:ll3flk` |
| 04 | `iuo5kh` | `20261128-a1128-usecase-04-iuo5kh-add-worked-hpc-array-ml-train-eval-and-exec-bundle-examples.ipd.md` | Adds runnable worked examples `examples/13_hpc_array_meta_ref.py`, `examples/14_ml_train_eval.py`, and `examples/15_exec_and_bundle.py`, updates `README.md` example links, and verifies all examples under `tests/test_examples_smoke.py` and `examples/verify_all.py` (closes UC-07). | none |

## Completion criteria (the whole Set is done only when)

- Out-of-band reconciled HPC runs (`reconciliation.json`) render authoritative terminal status, root cause, and safe remote-lock cleanup across `pubrun inspect`, `pubrun show`, `pubrun clean`, and `pubrun ui`. Owner: `ll3flk`.
- `pubrun exec` supports `--file-level sample_hash` and `pubrun inspect --preflight` / `pubrun rerun --preflight` verify recorded `invocation.executable` identity; PBS, LSF, and SGE environment metadata are captured with zero subprocesses for array grouping and `--job` drilldown. Owner: `1vjfcg`.
- `run_label` works symmetrically across Python `start(label=...)` / `PUBRUN_LABEL`, `pubrun exec --label`, `pubrun status`, and `pubrun ui`; TUI rerun handles `exec_wrapper` locks and exposes share-safe bundle export alongside an explicit local-archive warning. Owner: `ogpfbh`.
- Worked runnable examples for HPC array + `PUBRUN_META_REF`, ML training/evaluation, and `pubrun exec` + `pubrun bundle` pass under `pytest` and `examples/verify_all.py`, and `README.md` links directly to them. Owner: `iuo5kh`.

## Cross-IPD validation

- Reconciled run compatibility with TUI details and `status.py` filtering/cleanup after `ll3flk` and `ogpfbh` both land: `ogpfbh` depends on `executed:ll3flk` and runs the full `pytest` suite covering both `tests/test_reconciliation_downstream_use_cases.py` and `tests/test_label_and_tui_parity.py`. Owner: `ogpfbh`.
- Non-Python `exec` preflight, `--file-level sample_hash`, and PBS/LSF/SGE scheduler capture regression check across the full test suite: performed by `1vjfcg`. Owner: `1vjfcg`.
- End-to-end example suite verification (`pytest tests/test_examples_smoke.py` and `python examples/verify_all.py`): performed by `iuo5kh`. Owner: `iuo5kh`.

## Deferred / out of scope (with reason)

- **UC-08: Out-of-band PBS/LSF/SGE scheduler reconciliation adapters (`qstat`/`bjobs`/`qacct`)**: Deferred (Remediation Risk: Medium-High on Complexity / Functionality). Site-specific accounting schemas vary widely and no PBS/LSF/SGE cluster exists in CI; `pubrun` already exposes the pluggable `pubrun.reconcile_adapters` entry-point contract for site adapters.
- **UC-09: Automatic `PUBRUN_PARENT_RUN_ID` injection into `os.environ` from Python `Run`**: Deferred (Remediation Risk: Medium-High on Functionality). Mutating process-wide `os.environ` violates host transparency and causes data races in multi-threaded Python processes; `pubrun exec` already injects `PUBRUN_PARENT_RUN_ID` into the child process `env` dictionary without mutating the wrapper environment.
- **UC-10: Bundling arbitrary `pubrun.report()` / `pubrun.artifact()` user files inside `pubrun bundle`**: Deferred (Remediation Risk: High on Security). Arbitrary user files bypass structured schema redaction and could leak credentials or sensitive data; the allowlist in `pubrun.bundle.export` is an intentional fail-closed boundary.
- **UC-11: Windows full process-tree RSS/CPU aggregation and Unix-only signal capture**: Deferred (Remediation Risk: Medium-High on Complexity). Requires native Windows Job Object / Toolhelp32 integration and is explicitly documented as a platform limitation in `README.md` and `docs/configuration.md`.
- **UC-12: Built-in `register_metadata()`, `register_seed()`, automatic RNG locking, remote experiment server, and dataset versioning**: Deferred / Out of Scope (Complexity / Scope). Explicitly excluded by `docs/functional_spec.md` and `docs/architecture.md` Guiding Principles.

## Scope check

- Over-scope: none. Every child IPD addresses verified gaps in `pubrun` source, docs, examples, and tests at HEAD, and defers high-risk or out-of-scope features.
- Under-scope: none. All 7 actionable findings (UC-01 through UC-07) are explicitly assigned to Orders 1-4; all 5 deferred items (UC-08 through UC-12) carry explicit Remediation-Risk rationales.

## Required tests / validation

This orchestrator plan runs no tests directly. Whole-Set validation is performed by the four child plans: `ll3flk` runs `pytest tests/test_reconciliation_downstream_use_cases.py` and full `pytest`, `1vjfcg` runs `pytest tests/test_exec_and_scheduler_parity.py` and full `pytest`, `ogpfbh` (after `ll3flk`) runs `pytest tests/test_label_and_tui_parity.py` and full `pytest`, and `iuo5kh` runs `pytest tests/test_examples_smoke.py` and `python examples/verify_all.py`.

## Open questions

None. All design choices follow existing `schemas/manifest.schema.json`, `docs/functional_spec.md`, and `docs/architecture.md` contracts.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste `aw ipd lint` confirmation or file listing showing `20261128-a1128-usecase-01-ll3flk-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md` is in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `aw ipd lint` confirmation or file listing showing `20261128-a1128-usecase-02-1vjfcg-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md` is in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `aw ipd lint` confirmation or file listing showing `20261128-a1128-usecase-03-ogpfbh-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md` is in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `aw ipd lint` confirmation or file listing showing `20261128-a1128-usecase-04-iuo5kh-add-worked-hpc-array-ml-train-eval-and-exec-bundle-examples.ipd.md` is in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not execute this plan set until a human approves it and moves the plans to `- Status: approved`. Execute each child IPD (`ll3flk`, `1vjfcg`, `ogpfbh`, `iuo5kh`) under the repository execution contract (`aw commit <plan> -- <paths>`, pasted real validation output, no code-pinning tests). Once all four child IPDs reach `executed` on disk, the runner or maintainer retires `vyqd2t` to `.aw/records/plans/executed/` as a post-gate lifecycle transition.
