---
id: 25wic-kaz36
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/25wic-kaz36.jsonl; use `aw show 25wic-kaz36`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Close use-case gaps across HPC, exec, labels, TUI, and examples

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

use-cases

## Scope

whole project (pubrun)

## Goal

Close seven verified use-case gaps in `pubrun` for researchers, High-Performance Computing (HPC) operators, users who wrap non-Python tools, and Terminal User Interface (TUI) users. Four child Implementation Plan Documents (IPDs) in Set `a1128-usecase` do the work:

1. `58pox-xop41`: show out-of-band reconciliation results (`reconciliation.json` sidecars) in `pubrun inspect`, `show`, `clean`, and `ui` (UC-01).
2. `68wih-fot15`: `pubrun exec --file-level sample_hash`, `exec` preflight checks, and Portable Batch System (PBS), Load Sharing Facility (LSF), and Sun Grid Engine (SGE) scheduler capture (UC-02, UC-03, UC-04).
3. `85bad-mux86`: `run_label` parity across the Python Application Programming Interface (API), `status`, and the TUI, plus TUI rerun and bundle actions (UC-05, UC-06). It runs after `58pox-xop41`.
4. `18suh-gin43`: three runnable worked examples (UC-07).

This orchestrator does no implementation work. The runner retires it once all four children are executed.

```mermaid
flowchart LR
    C1["58pox-xop41 (Order 1): reconciliation in inspect, show, clean, ui"]
    C2["68wih-fot15 (Order 2): exec sample_hash, exec preflight, PBS/LSF/SGE capture"]
    C3["85bad-mux86 (Order 3): run_label parity, TUI rerun and bundle"]
    C4["18suh-gin43 (Order 4): worked examples"]
    O["25wic-kaz36 (Order 0): retired when all four are executed"]
    C1 -->|"executed:58pox-xop41"| C3
    C1 --> O
    C2 --> O
    C3 --> O
    C4 --> O
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: this orchestrator owns no direct implementation work; every code, documentation, and test change is assigned to one of the four child IPDs below. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD completions

- [ ] E-01 CONFIRM 58pox-xop41 REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `58pox-xop41` (`20261128-a1128-usecase-01-58pox-xop41-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md`) reaches terminal status `executed` with all `E-*`/`V-*` items passed and full test evidence recorded.
  - Execution state: pending

- [ ] E-02 CONFIRM 68wih-fot15 REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `68wih-fot15` (`20261128-a1128-usecase-02-68wih-fot15-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md`) reaches terminal status `executed` with all `E-*`/`V-*` items passed and full test evidence recorded.
  - Execution state: pending

- [ ] E-03 CONFIRM 85bad-mux86 REACHED executed
  - Depends on: E-01
  - Expected outcome: Child IPD `85bad-mux86` (`20261128-a1128-usecase-03-85bad-mux86-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md`) reaches terminal status `executed` after `58pox-xop41` with all `E-*`/`V-*` items passed and full test evidence recorded.
  - Execution state: pending

- [ ] E-04 CONFIRM 18suh-gin43 REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `18suh-gin43` (`20261128-a1128-usecase-04-18suh-gin43-add-worked-hpc-array-ml-train-eval-and-exec-bundle-examples.ipd.md`) reaches terminal status `executed` with all `E-*`/`V-*` items passed and full test evidence recorded.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `58pox-xop41` | `20261128-a1128-usecase-01-58pox-xop41-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md` | Propagates validated `reconciliation.json` sidecars into `pubrun inspect` (`crash_diag.py`), `pubrun show` (`diagnostics.py`), `pubrun clean` (`status.py`), and `pubrun ui` (`tui/widgets/details.py`, `tui/widgets/actions.py`), updates `docs/hpc.md`, `docs/cli.md`, `docs/functional_spec.md`, and `CHANGELOG.md`, and adds end-to-end reconciliation scenario tests (closes UC-01; OQ-01 resolved with Option 1: high-confidence valid sidecar with matching `run_id`). | none |
| 02 | `68wih-fot15` | `20261128-a1128-usecase-02-68wih-fot15-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md` | Adds `sample_hash` to `pubrun exec --file-level`, extends `preflight` (`reproducibility.py`) to verify `invocation.executable` identity for `exec` runs, adds zero-subprocess PBS/LSF/SGE environment capture to `capture/scheduler.py`, isolates ambient PBS/LSF/SGE variables in `tests/conftest.py`, generalizes the `status` `--job` and `--group` help and tips (`__main__.py`, `status.py`), updates `docs/cli.md`, `docs/configuration.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/functional_spec.md`, and spec `86duv-tig80`, and adds end-to-end tests (closes UC-02, UC-03, UC-04). | none |
| 03 | `85bad-mux86` | `20261128-a1128-usecase-03-85bad-mux86-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md` | Adds `label` / `PUBRUN_LABEL` / `[core].label` support to Python `Run`, `status.py` (`RunInfo`, `-f`/`-F`, verbose/inspect renders), and `__main__.py` (`_serialize_run_info` for `--json`), fixes TUI `_build_rerun_command` for `exec_wrapper` locks, adds TUI share-safe bundle export and raw-archive warning (updating two toast assertions in `tests/test_tui_widgets.py`) plus missing metadata fields in `RunDetailsView`, updates `docs/api.md`, and adds end-to-end tests (closes UC-05, UC-06). | `executed:58pox-xop41` |
| 04 | `18suh-gin43` | `20261128-a1128-usecase-04-18suh-gin43-add-worked-hpc-array-ml-train-eval-and-exec-bundle-examples.ipd.md` | Adds runnable worked examples `examples/13_hpc_array_meta_ref.py`, `examples/14_ml_train_eval.py`, and `examples/15_exec_and_bundle.py`, updates `README.md` example links, `docs/research-use.md`, and `CHANGELOG.md`, and verifies all examples under `tests/test_examples_smoke.py` and `examples/verify_all.py` (closes UC-07). | none |

## Completion criteria (the whole Set is done only when)

- Out-of-band reconciled HPC runs (`reconciliation.json`) show their reconciled terminal status and crash diagnosis in `pubrun inspect` and `pubrun show`, display the reconciliation verdict in `pubrun ui`, and allow `pubrun clean` and TUI prune/delete to apply the resolved `58pox-xop41` OQ-01 Option 1 rule (high-confidence valid sidecar with matching `run_id`). Owner: `58pox-xop41`.
- `pubrun exec` supports `--file-level sample_hash` and `pubrun inspect --preflight` / `pubrun rerun --preflight` verify recorded `invocation.executable` identity; PBS, LSF, and SGE environment metadata are captured with zero subprocesses for array grouping and `--job` drilldown. Owner: `68wih-fot15`.
- `run_label` works symmetrically across Python `start(label=...)` / `tracked_run(label=...)` / `PUBRUN_LABEL`, `pubrun exec --label`, `pubrun status`, and `pubrun ui`; TUI rerun handles `exec_wrapper` locks and exposes share-safe bundle export alongside an explicit local-archive warning. Owner: `85bad-mux86`.
- Worked runnable examples for HPC array + `PUBRUN_META_REF`, Machine Learning (ML) training/evaluation, and `pubrun exec` + `pubrun bundle` pass under `pytest` and `examples/verify_all.py`, and `README.md` links directly to them. Owner: `18suh-gin43`.

## Cross-IPD validation

- Reconciled run compatibility with TUI details and `status.py` filtering/cleanup after `58pox-xop41` and `85bad-mux86` both land: `85bad-mux86` depends on `executed:58pox-xop41` and runs the targeted suites (`tests/test_reconciliation_downstream_use_cases.py`, `tests/test_label_and_tui_parity.py`, `tests/test_tui_widgets.py`), the full `pytest` suite, and three-platform `mypy`. Owner: `85bad-mux86`.
- Non-Python `exec` preflight, `--file-level sample_hash`, and PBS/LSF/SGE scheduler capture regression check across the full test suite and three-platform `mypy`: performed by `68wih-fot15`. Owner: `68wih-fot15`.
- End-to-end example suite verification (`pytest tests/test_examples_smoke.py` and `python examples/verify_all.py`): performed by `18suh-gin43`. Owner: `18suh-gin43`.
Overlapping pending plans in other Sets, for reference. Each child's own sibling-overlap rule (check the current code first; do not add a second copy of a change that already landed) is the only action, and it belongs to that child:

- Owner `58pox-xop41` (its checklist rule 5): `53yep-dov19` (Set `a1128-func`), `30duh-qaz42` E-03 (Set `a1128-bugs`), and `72bop-ruw96` E-04 (Set `a1128-func`) propose parts of the same change. `96dof-muv52` E-02 (Set `a1128-func`) documents `pubrun clean` reconciliation cleanup, the behavior that `58pox-xop41` OQ-01 decided (Option 1).
- Owner `68wih-fot15` (its sibling overlap rule for E-01, E-02, and E-04): `--file-level sample_hash` on `pubrun exec` is also proposed by `72bop-ruw96` E-01, `41kuk-qad81` E-01 (Set `a1128-sdoc`), and `93suc-fig51` E-02 (Set `a1128-uiux`); an `exec` preflight branch is also proposed by `72bop-ruw96` E-02; `sample_hash` documentation updates are also proposed by `96dof-muv52` (Set `a1128-func`).
- Owner `85bad-mux86` (its E-03 and sibling overlap rule for E-04): the `_build_rerun_command` fix for `exec_wrapper` locks is also proposed by `54ves-jes61` E-02 (`BUG-49`, Set `a1128-bugs`) and `72bop-ruw96`; `#lbl-archive-dest` in `src/pubrun/tui/widgets/actions.py` is also edited by `70vug-war37` E-02 (Set `a1128-sdoc`) and `82vut-gez48` E-03 (Set `a1128-uiux`); `src/pubrun/tui/widgets/details.py` is also edited by `48cuf-zix64` (Set `a1128-uiux`) and `72bop-ruw96`.

## Deferred / out of scope (with reason)

- **UC-08: Out-of-band PBS/LSF/SGE scheduler reconciliation adapters (`qstat`/`bjobs`/`qacct`)**: Deferred (Remediation Risk: Medium-High on Complexity / Functionality). Site-specific accounting schemas vary widely and no PBS/LSF/SGE cluster exists in Continuous Integration (CI); `pubrun` already exposes the pluggable `pubrun.reconcile_adapters` entry-point group (`src/pubrun/reconcile/base.py::ADAPTER_ENTRY_POINT_GROUP`) for site adapters.
  - Carrier: 98sih-jub70
- **UC-09: Automatic `PUBRUN_PARENT_RUN_ID` injection into `os.environ` from Python `Run`**: Deferred (Remediation Risk: Medium-High on Functionality). Mutating process-wide `os.environ` violates host transparency and causes data races in multi-threaded Python processes; `pubrun exec` already injects `PUBRUN_PARENT_RUN_ID` into the child process `env` dictionary without mutating the wrapper environment (`src/pubrun/exec_wrapper/runner.py` "Propagate PUBRUN_PARENT_RUN_ID to child without mutating wrapper os.environ").
  - Carrier-Declined: mutating the host process environment conflicts with host transparency; `pubrun exec` already covers the child-process case.
- **UC-10: Bundling arbitrary `pubrun.report()` / `pubrun.artifact()` user files inside `pubrun bundle`**: Deferred (Remediation Risk: High on Security). Arbitrary user files bypass structured schema redaction and could leak credentials or sensitive data; the allowlist in `src/pubrun/bundle/export.py::_read_allowlisted_regular_file` is an intentional fail-closed boundary.
  - Carrier-Declined: the bundle allowlist is a deliberate fail-closed security boundary.
- **UC-11: Windows full process-tree Resident Set Size (RSS) and Central Processing Unit (CPU) aggregation and Unix-only signal capture**: Deferred (Remediation Risk: Medium-High on Complexity). Requires native Windows Job Object / Toolhelp32 integration and is documented as a platform limitation in `README.md` (Windows support note) and `docs/configuration.md` (`[capture.resources]` `scope` row).
  - Carrier: 36sek-roj63
- **UC-12: Built-in `register_metadata()`, `register_seed()`, automatic random number generator (RNG) locking, remote experiment server, and dataset versioning**: a remote experiment server and dataset versioning are non-goals (`docs/architecture.md#20. Non-Goals`), and automatic RNG seed locking is deliberately declined (`docs/architecture.md#22. Guiding Principles and Design Decisions` points to `TODO.md#Removed from Roadmap`). `register_metadata()` and `register_seed()` are not excluded: `docs/functional_spec.md#14.3 Deferred APIs (Future Work)` lists them as planned but not implemented, so they are deferred (Complexity / Scope).
  - Carrier: 36joq-vun20

## Scope check

- Over-scope: none. Every child IPD addresses verified gaps in `pubrun` source, docs, examples, and tests at HEAD, and defers high-risk or out-of-scope features.
- Under-scope: none. All 7 actionable findings (UC-01 through UC-07) are explicitly assigned to Orders 1-4; all 5 deferred items (UC-08 through UC-12) carry a Remediation-Risk rationale and a carrier (backlog items `98sih-jub70`, `36sek-roj63`, `36joq-vun20`, or a recorded decline).

## Required tests / validation

This orchestrator plan runs no tests directly. Whole-Set validation is performed by the four child plans: `58pox-xop41` runs `pytest tests/test_reconciliation_downstream_use_cases.py`, full `pytest`, and three-platform `mypy`; `68wih-fot15` runs `pytest tests/test_exec_and_scheduler_parity.py`, full `pytest`, and three-platform `mypy`; `85bad-mux86` (after `58pox-xop41`) runs `pytest tests/test_label_and_tui_parity.py`, `tests/test_reconciliation_downstream_use_cases.py`, `tests/test_tui_widgets.py`, full `pytest`, and three-platform `mypy`; and `18suh-gin43` runs `pytest tests/test_examples_smoke.py` and `python examples/verify_all.py`.

## Open questions

None. Child `58pox-xop41` OQ-01 was resolved on 2026-11-29 (Option 1: high-confidence valid sidecar with matching `run_id`), and `aw ipd coverage 25wic-kaz36` passes.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 58pox-xop41` and of `grep -E "^- Status:" <that file>`, showing `20261128-a1128-usecase-01-58pox-xop41-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 68wih-fot15` and of `grep -E "^- Status:" <that file>`, showing `20261128-a1128-usecase-02-68wih-fot15-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 85bad-mux86` and of `grep -E "^- Status:" <that file>`, showing `20261128-a1128-usecase-03-85bad-mux86-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 18suh-gin43` and of `grep -E "^- Status:" <that file>`, showing `20261128-a1128-usecase-04-18suh-gin43-add-worked-hpc-array-ml-train-eval-and-exec-bundle-examples.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan and each child):
1. **Open questions gate:** Neither this plan nor its four children have open blocking questions (`58pox-xop41` OQ-01 resolved with Option 1), and `85bad-mux86` waits for `58pox-xop41` (`executed:58pox-xop41`).
2. **Scope fence:** This orchestrator edits no files. Each child declares its own `- Scope-Paths:`; the list above is their union, for reference.
3. **Honesty rule:** Each child MUST paste its actual runner output in its `V-*` items. The `V-*` items above MUST paste the actual directory listing and status lines.
4. **Path-scoped commits:** Each child commits only its own files with `aw commit <child-id6> -- <paths>`, and nobody pushes or tags without an explicit human request.
5. **Lifecycle transition:** This orchestrator is not agent-executed. Once all four children are `executed` on disk, the runner retires `25wic-kaz36` to `executed`; outside a runner, a maintainer runs `aw ipd finalize 25wic-kaz36`.
