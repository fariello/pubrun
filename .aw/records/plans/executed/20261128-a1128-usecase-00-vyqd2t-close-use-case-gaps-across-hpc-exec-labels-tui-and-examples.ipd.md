# IPD: Close use-case gaps across HPC, exec, labels, TUI, and examples

- Date: 2026-11-28
- Kind: orchestrator
- Concern: use-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/report/crash_diag.py, src/pubrun/report/diagnostics.py, src/pubrun/status.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/actions.py, src/pubrun/__main__.py, src/pubrun/capture/scheduler.py, src/pubrun/report/reproducibility.py, src/pubrun/config.py, src/pubrun/tracker.py, docs/hpc.md, docs/cli.md, docs/configuration.md, docs/api.md, docs/functional_spec.md, docs/manifest.md, docs/research-use.md, README.md, CHANGELOG.md, .aw/records/specs/approved/20261128-rnh8y4-01-rnh8y4-slurm-array-grouping.spec.md, examples/13_hpc_array_meta_ref.py, examples/14_ml_train_eval.py, examples/15_exec_and_bundle.py, tests/conftest.py, tests/test_reconciliation_downstream_use_cases.py, tests/test_exec_and_scheduler_parity.py, tests/test_label_and_tui_parity.py, tests/test_tui_widgets.py, tests/test_examples_smoke.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: e932504cfc383d31cfa1cdf906aab3b2df1e50c21625be1853e80bcb504f555b
- Coverage-Checked: 2026-11-30 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: feature
- Priority: high
- Set: a1128-usecase
- Order: 0
- Highest E allocated: 04
- Author: Antigravity
- Id: vyqd2t

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set a1128-usecase reached executed, so the runner (run run-20261130T045423Z-3023925) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: ll3flk, 1vjfcg, ogpfbh, iuo5kh.
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-30 /plan-review (Antigravity (Gemini 4 Neon (High))): APPROVE WITH REVISIONS APPLIED; PR-301, PR-302, PR-303
- 2026-11-30 coverage pass (aw oc run): fingerprint e932504cfc38, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 coverage pass (aw oc run): fingerprint d16bac3a37b9, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-29 coverage pass (aw oc run): fingerprint d0d91ca6c66d, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 coverage fail (aw oc run): fingerprint 87ad9197910c, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 /plan-review (Claude Opus 5.5): REVIEWED - OPEN QUESTIONS; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008
- 2026-11-29 coverage pass (aw oc run): fingerprint ddba4b6e0412, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-28 draft (Antigravity): created.
- 2026-11-28 /assess use-cases (Antigravity): assessed; proposed 4 child IPDs closing 7 verified use-case gaps (UC-01 through UC-07).

## Goal

Close seven verified use-case gaps in `pubrun` for researchers, High-Performance Computing (HPC) operators, users who wrap non-Python tools, and Terminal User Interface (TUI) users. Four child Implementation Plan Documents (IPDs) in Set `a1128-usecase` do the work:

1. `ll3flk`: show out-of-band reconciliation results (`reconciliation.json` sidecars) in `pubrun inspect`, `show`, `clean`, and `ui` (UC-01).
2. `1vjfcg`: `pubrun exec --file-level sample_hash`, `exec` preflight checks, and Portable Batch System (PBS), Load Sharing Facility (LSF), and Sun Grid Engine (SGE) scheduler capture (UC-02, UC-03, UC-04).
3. `ogpfbh`: `run_label` parity across the Python Application Programming Interface (API), `status`, and the TUI, plus TUI rerun and bundle actions (UC-05, UC-06). It runs after `ll3flk`.
4. `iuo5kh`: three runnable worked examples (UC-07).

This orchestrator does no implementation work. The runner retires it once all four children are executed.

```mermaid
flowchart LR
    C1["ll3flk (Order 1): reconciliation in inspect, show, clean, ui"]
    C2["1vjfcg (Order 2): exec sample_hash, exec preflight, PBS/LSF/SGE capture"]
    C3["ogpfbh (Order 3): run_label parity, TUI rerun and bundle"]
    C4["iuo5kh (Order 4): worked examples"]
    O["vyqd2t (Order 0): retired when all four are executed"]
    C1 -->|"executed:ll3flk"| C3
    C1 --> O
    C2 --> O
    C3 --> O
    C4 --> O
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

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
| 01 | `ll3flk` | `20261128-a1128-usecase-01-ll3flk-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md` | Propagates validated `reconciliation.json` sidecars into `pubrun inspect` (`crash_diag.py`), `pubrun show` (`diagnostics.py`), `pubrun clean` (`status.py`), and `pubrun ui` (`tui/widgets/details.py`, `tui/widgets/actions.py`), updates `docs/hpc.md`, `docs/cli.md`, `docs/functional_spec.md`, and `CHANGELOG.md`, and adds end-to-end reconciliation scenario tests (closes UC-01; OQ-01 resolved with Option 1: high-confidence valid sidecar with matching `run_id`). | none |
| 02 | `1vjfcg` | `20261128-a1128-usecase-02-1vjfcg-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md` | Adds `sample_hash` to `pubrun exec --file-level`, extends `preflight` (`reproducibility.py`) to verify `invocation.executable` identity for `exec` runs, adds zero-subprocess PBS/LSF/SGE environment capture to `capture/scheduler.py`, isolates ambient PBS/LSF/SGE variables in `tests/conftest.py`, generalizes the `status` `--job` and `--group` help and tips (`__main__.py`, `status.py`), updates `docs/cli.md`, `docs/configuration.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/functional_spec.md`, and spec `rnh8y4`, and adds end-to-end tests (closes UC-02, UC-03, UC-04). | none |
| 03 | `ogpfbh` | `20261128-a1128-usecase-03-ogpfbh-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md` | Adds `label` / `PUBRUN_LABEL` / `[core].label` support to Python `Run`, `status.py` (`RunInfo`, `-f`/`-F`, verbose/inspect renders), and `__main__.py` (`_serialize_run_info` for `--json`), fixes TUI `_build_rerun_command` for `exec_wrapper` locks, adds TUI share-safe bundle export and raw-archive warning (updating two toast assertions in `tests/test_tui_widgets.py`) plus missing metadata fields in `RunDetailsView`, updates `docs/api.md`, and adds end-to-end tests (closes UC-05, UC-06). | `executed:ll3flk` |
| 04 | `iuo5kh` | `20261128-a1128-usecase-04-iuo5kh-add-worked-hpc-array-ml-train-eval-and-exec-bundle-examples.ipd.md` | Adds runnable worked examples `examples/13_hpc_array_meta_ref.py`, `examples/14_ml_train_eval.py`, and `examples/15_exec_and_bundle.py`, updates `README.md` example links, `docs/research-use.md`, and `CHANGELOG.md`, and verifies all examples under `tests/test_examples_smoke.py` and `examples/verify_all.py` (closes UC-07). | none |

## Completion criteria (the whole Set is done only when)

- Out-of-band reconciled HPC runs (`reconciliation.json`) show their reconciled terminal status and crash diagnosis in `pubrun inspect` and `pubrun show`, display the reconciliation verdict in `pubrun ui`, and allow `pubrun clean` and TUI prune/delete to apply the resolved `ll3flk` OQ-01 Option 1 rule (high-confidence valid sidecar with matching `run_id`). Owner: `ll3flk`.
- `pubrun exec` supports `--file-level sample_hash` and `pubrun inspect --preflight` / `pubrun rerun --preflight` verify recorded `invocation.executable` identity; PBS, LSF, and SGE environment metadata are captured with zero subprocesses for array grouping and `--job` drilldown. Owner: `1vjfcg`.
- `run_label` works symmetrically across Python `start(label=...)` / `tracked_run(label=...)` / `PUBRUN_LABEL`, `pubrun exec --label`, `pubrun status`, and `pubrun ui`; TUI rerun handles `exec_wrapper` locks and exposes share-safe bundle export alongside an explicit local-archive warning. Owner: `ogpfbh`.
- Worked runnable examples for HPC array + `PUBRUN_META_REF`, Machine Learning (ML) training/evaluation, and `pubrun exec` + `pubrun bundle` pass under `pytest` and `examples/verify_all.py`, and `README.md` links directly to them. Owner: `iuo5kh`.

## Cross-IPD validation

- Reconciled run compatibility with TUI details and `status.py` filtering/cleanup after `ll3flk` and `ogpfbh` both land: `ogpfbh` depends on `executed:ll3flk` and runs the targeted suites (`tests/test_reconciliation_downstream_use_cases.py`, `tests/test_label_and_tui_parity.py`, `tests/test_tui_widgets.py`), the full `pytest` suite, and three-platform `mypy`. Owner: `ogpfbh`.
- Non-Python `exec` preflight, `--file-level sample_hash`, and PBS/LSF/SGE scheduler capture regression check across the full test suite and three-platform `mypy`: performed by `1vjfcg`. Owner: `1vjfcg`.
- End-to-end example suite verification (`pytest tests/test_examples_smoke.py` and `python examples/verify_all.py`): performed by `iuo5kh`. Owner: `iuo5kh`.
Overlapping pending plans in other Sets, for reference. Each child's own sibling-overlap rule (check the current code first; do not add a second copy of a change that already landed) is the only action, and it belongs to that child:

- Owner `ll3flk` (its checklist rule 5): `scycky` (Set `a1128-func`), `jgjmr4` E-03 (Set `a1128-bugs`), and `h3m06z` E-04 (Set `a1128-func`) propose parts of the same change. `cs3zg3` E-02 (Set `a1128-func`) documents `pubrun clean` reconciliation cleanup, the behavior that `ll3flk` OQ-01 decided (Option 1).
- Owner `1vjfcg` (its sibling overlap rule for E-01, E-02, and E-04): `--file-level sample_hash` on `pubrun exec` is also proposed by `h3m06z` E-01, `3x0j7d` E-01 (Set `a1128-sdoc`), and `26vvpj` E-02 (Set `a1128-uiux`); an `exec` preflight branch is also proposed by `h3m06z` E-02; `sample_hash` documentation updates are also proposed by `cs3zg3` (Set `a1128-func`).
- Owner `ogpfbh` (its E-03 and sibling overlap rule for E-04): the `_build_rerun_command` fix for `exec_wrapper` locks is also proposed by `yr2aww` E-02 (`BUG-49`, Set `a1128-bugs`) and `h3m06z`; `#lbl-archive-dest` in `src/pubrun/tui/widgets/actions.py` is also edited by `499yzi` E-02 (Set `a1128-sdoc`) and `dri5dn` E-03 (Set `a1128-uiux`); `src/pubrun/tui/widgets/details.py` is also edited by `ycln5u` (Set `a1128-uiux`) and `h3m06z`.

## Deferred / out of scope (with reason)

- **UC-08: Out-of-band PBS/LSF/SGE scheduler reconciliation adapters (`qstat`/`bjobs`/`qacct`)**: Deferred (Remediation Risk: Medium-High on Complexity / Functionality). Site-specific accounting schemas vary widely and no PBS/LSF/SGE cluster exists in Continuous Integration (CI); `pubrun` already exposes the pluggable `pubrun.reconcile_adapters` entry-point group (`src/pubrun/reconcile/base.py::ADAPTER_ENTRY_POINT_GROUP`) for site adapters.
  - Carrier: fw6yj1
- **UC-09: Automatic `PUBRUN_PARENT_RUN_ID` injection into `os.environ` from Python `Run`**: Deferred (Remediation Risk: Medium-High on Functionality). Mutating process-wide `os.environ` violates host transparency and causes data races in multi-threaded Python processes; `pubrun exec` already injects `PUBRUN_PARENT_RUN_ID` into the child process `env` dictionary without mutating the wrapper environment (`src/pubrun/exec_wrapper/runner.py` "Propagate PUBRUN_PARENT_RUN_ID to child without mutating wrapper os.environ").
  - Carrier-Declined: mutating the host process environment conflicts with host transparency; `pubrun exec` already covers the child-process case.
- **UC-10: Bundling arbitrary `pubrun.report()` / `pubrun.artifact()` user files inside `pubrun bundle`**: Deferred (Remediation Risk: High on Security). Arbitrary user files bypass structured schema redaction and could leak credentials or sensitive data; the allowlist in `src/pubrun/bundle/export.py::_read_allowlisted_regular_file` is an intentional fail-closed boundary.
  - Carrier-Declined: the bundle allowlist is a deliberate fail-closed security boundary.
- **UC-11: Windows full process-tree Resident Set Size (RSS) and Central Processing Unit (CPU) aggregation and Unix-only signal capture**: Deferred (Remediation Risk: Medium-High on Complexity). Requires native Windows Job Object / Toolhelp32 integration and is documented as a platform limitation in `README.md` (Windows support note) and `docs/configuration.md` (`[capture.resources]` `scope` row).
  - Carrier: nifmdx
- **UC-12: Built-in `register_metadata()`, `register_seed()`, automatic random number generator (RNG) locking, remote experiment server, and dataset versioning**: a remote experiment server and dataset versioning are non-goals (`docs/architecture.md#20. Non-Goals`), and automatic RNG seed locking is deliberately declined (`docs/architecture.md#22. Guiding Principles and Design Decisions` points to `TODO.md#Removed from Roadmap`). `register_metadata()` and `register_seed()` are not excluded: `docs/functional_spec.md#14.3 Deferred APIs (Future Work)` lists them as planned but not implemented, so they are deferred (Complexity / Scope).
  - Carrier: nwua8b

## Scope check

- Over-scope: none. Every child IPD addresses verified gaps in `pubrun` source, docs, examples, and tests at HEAD, and defers high-risk or out-of-scope features.
- Under-scope: none. All 7 actionable findings (UC-01 through UC-07) are explicitly assigned to Orders 1-4; all 5 deferred items (UC-08 through UC-12) carry a Remediation-Risk rationale and a carrier (backlog items `fw6yj1`, `nifmdx`, `nwua8b`, or a recorded decline).

## Required tests / validation

This orchestrator plan runs no tests directly. Whole-Set validation is performed by the four child plans: `ll3flk` runs `pytest tests/test_reconciliation_downstream_use_cases.py`, full `pytest`, and three-platform `mypy`; `1vjfcg` runs `pytest tests/test_exec_and_scheduler_parity.py`, full `pytest`, and three-platform `mypy`; `ogpfbh` (after `ll3flk`) runs `pytest tests/test_label_and_tui_parity.py`, `tests/test_reconciliation_downstream_use_cases.py`, `tests/test_tui_widgets.py`, full `pytest`, and three-platform `mypy`; and `iuo5kh` runs `pytest tests/test_examples_smoke.py` and `python examples/verify_all.py`.

## Open questions

None. Child `ll3flk` OQ-01 was resolved on 2026-11-29 (Option 1: high-confidence valid sidecar with matching `run_id`), and `aw ipd coverage vyqd2t` passes.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep ll3flk` and of `grep -E "^- Status:" <that file>`, showing `20261128-a1128-usecase-01-ll3flk-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 1vjfcg` and of `grep -E "^- Status:" <that file>`, showing `20261128-a1128-usecase-02-1vjfcg-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep ogpfbh` and of `grep -E "^- Status:" <that file>`, showing `20261128-a1128-usecase-03-ogpfbh-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep iuo5kh` and of `grep -E "^- Status:" <that file>`, showing `20261128-a1128-usecase-04-iuo5kh-add-worked-hpc-array-ml-train-eval-and-exec-bundle-examples.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan and each child):
1. **Open questions gate:** Neither this plan nor its four children have open blocking questions (`ll3flk` OQ-01 resolved with Option 1), and `ogpfbh` waits for `ll3flk` (`executed:ll3flk`).
2. **Scope fence:** This orchestrator edits no files. Each child declares its own `- Scope-Paths:`; the list above is their union, for reference.
3. **Honesty rule:** Each child MUST paste its actual runner output in its `V-*` items. The `V-*` items above MUST paste the actual directory listing and status lines.
4. **Path-scoped commits:** Each child commits only its own files with `aw commit <child-id6> -- <paths>`, and nobody pushes or tags without an explicit human request.
5. **Lifecycle transition:** This orchestrator is not agent-executed. Once all four children are `executed` on disk, the runner retires `vyqd2t` to `executed`; outside a runner, a maintainer runs `aw ipd finalize vyqd2t`.
