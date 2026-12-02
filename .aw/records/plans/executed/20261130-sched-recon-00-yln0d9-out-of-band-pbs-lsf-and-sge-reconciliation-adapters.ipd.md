# IPD: Out-of-band PBS, LSF, and SGE reconciliation adapters

- Date: 2026-11-30
- Kind: orchestrator
- Concern: `pubrun status --reconcile` can close out a run that died without finalizing only when the run belongs to Slurm or to the current host. Runs on Portable Batch System (PBS), Load Sharing Facility (LSF), and Sun Grid Engine (SGE) clusters that are killed by a memory or time limit stay `running` forever. Backlog item `fw6yj1` asks for out-of-band adapters that read the outcome from `qstat`, `bjobs`, and `qacct`.
- Scope: Six child plans in Set `sched-recon`: shared helpers, one adapter per scheduler, registration with command-line tests, and documentation. This orchestrator edits no file; the list below is the union of the children's `- Scope-Paths:`.
- Scope-Paths: src/pubrun/reconcile/_scheduler_cli.py, src/pubrun/reconcile/pbs.py, src/pubrun/reconcile/lsf.py, src/pubrun/reconcile/sge.py, src/pubrun/reconcile/base.py, src/pubrun/reconcile/__init__.py, src/pubrun/__main__.py, tests/test_reconcile_scheduler_cli.py, tests/test_reconcile_pbs.py, tests/test_reconcile_lsf.py, tests/test_reconcile_sge.py, tests/test_reconcile_cli.py, docs/hpc.md, docs/cli.md, docs/functional_spec.md, docs/architecture.md, docs/manifest.md, README.md, CHANGELOG.md
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: 33a72c91a9286f89f96338f9c7230ea6029003ea9e7c1828b695f60ac10b76ca
- Coverage-Checked: 2026-12-01 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: feature
- Priority: low
- From-Backlog: fw6yj1
- Set: sched-recon
- Order: 0
- Highest E allocated: 06
- Author: Claude Opus 5.5
- Id: yln0d9

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set sched-recon reached executed, so the runner (run run-20261201T185047Z-604267) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: nayeq7, hgfk8u, vz6eqy, z4ubi0, 6010qd, qdem95.
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-002
- 2026-12-01 coverage pass (aw oc run): fingerprint 33a72c91a928, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-12-01 coverage pass (aw oc run): fingerprint 59cef1c02100, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Let `pubrun status --reconcile` write a `reconciliation.json` sidecar for PBS, LSF, and SGE runs that died without finalizing, using the same safety rules as the existing Slurm adapter (`src/pubrun/reconcile/slurm.py`). Six child Implementation Plan Documents (IPDs) do the work:

1. `nayeq7`: shared, private helpers for running scheduler commands and parsing their output.
2. `hgfk8u`: the PBS adapter (`qstat -x -f -F json`).
3. `vz6eqy`: the LSF adapter (`bjobs -a -json`).
4. `z4ubi0`: the SGE adapter (`qacct -j`).
5. `6010qd`: registration in the default registry, the `--reconcile` help text, and command-line end-to-end tests.
6. `qdem95`: user documentation and the changelog entry.

Three design rules apply to every adapter, from research `f13s5j` (`.aw/records/research/20261130-sched-recon-01-f13s5j-pbs-lsf-sge-accounting-cli-formats.claude-opus.findings.md`):

- Every verdict carries `medium` confidence. No PBS, LSF, or SGE cluster exists in continuous integration (CI), so the formats are tested only against recorded examples. `src/pubrun/status.py::_remote_lock_reconciled` lets `pubrun clean` delete a remote-locked run only for a `high`-confidence sidecar, so a misread format cannot delete a live run.
- Absence is never an outcome. A job ID the scheduler cannot find, an unknown state, a task that will be rescheduled, or output that does not parse leaves the run unresolved.
- The adapters reuse the existing reason tokens (`completed`, `failed`, `oom_killed`, `timeout`, `cancelled`, `preempted`), so `schemas/reconciliation.schema.json` and `src/pubrun/report/crash_diag.py` need no change.

This orchestrator does no implementation work. The runner retires it once all six children are executed.

```mermaid
flowchart LR
    C1["nayeq7 (Order 1): shared helpers"]
    C2["hgfk8u (Order 2): PBS qstat adapter"]
    C3["vz6eqy (Order 3): LSF bjobs adapter"]
    C4["z4ubi0 (Order 4): SGE qacct adapter"]
    C5["6010qd (Order 5): registration and command-line tests"]
    C6["qdem95 (Order 6): documentation"]
    O["yln0d9 (Order 0): retired when all six are executed"]
    C1 -->|"executed:nayeq7"| C2
    C1 -->|"executed:nayeq7"| C3
    C1 -->|"executed:nayeq7"| C4
    C2 -->|"executed:hgfk8u"| C5
    C3 -->|"executed:vz6eqy"| C5
    C4 -->|"executed:z4ubi0"| C5
    C5 -->|"executed:6010qd"| C6
    C6 --> O
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: this orchestrator owns no direct implementation work; every code, test, and documentation change is assigned to one of the six child IPDs below. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD completions

- [ ] E-01 CONFIRM nayeq7 REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `nayeq7` (`20261130-sched-recon-01-nayeq7-shared-scheduler-cli-helpers-for-pbs-lsf-and-sge-reconciliat.ipd.md`) reaches terminal status `executed` with all `E-*` and `V-*` items passed and its test evidence recorded.
  - Execution state: pending

- [ ] E-02 CONFIRM hgfk8u REACHED executed
  - Depends on: E-01
  - Expected outcome: Child IPD `hgfk8u` (`20261130-sched-recon-02-hgfk8u-batched-pbs-qstat-reconciliation-adapter.ipd.md`) reaches terminal status `executed` after `nayeq7`, with all `E-*` and `V-*` items passed and its test evidence recorded.
  - Execution state: pending

- [ ] E-03 CONFIRM vz6eqy REACHED executed
  - Depends on: E-01
  - Expected outcome: Child IPD `vz6eqy` (`20261130-sched-recon-03-vz6eqy-batched-lsf-bjobs-reconciliation-adapter.ipd.md`) reaches terminal status `executed` after `nayeq7`, with all `E-*` and `V-*` items passed and its test evidence recorded.
  - Execution state: pending

- [ ] E-04 CONFIRM z4ubi0 REACHED executed
  - Depends on: E-01
  - Expected outcome: Child IPD `z4ubi0` (`20261130-sched-recon-04-z4ubi0-sge-qacct-reconciliation-adapter.ipd.md`) reaches terminal status `executed` after `nayeq7`, with all `E-*` and `V-*` items passed and its test evidence recorded.
  - Execution state: pending

- [ ] E-05 CONFIRM 6010qd REACHED executed
  - Depends on: E-02, E-03, E-04
  - Expected outcome: Child IPD `6010qd` (`20261130-sched-recon-05-6010qd-register-pbs-lsf-and-sge-adapters-and-add-cli-end-to-end-tes.ipd.md`) reaches terminal status `executed` after `hgfk8u`, `vz6eqy`, and `z4ubi0`, with all `E-*` and `V-*` items passed and its test evidence recorded.
  - Execution state: pending

- [ ] E-06 CONFIRM qdem95 REACHED executed
  - Depends on: E-05
  - Expected outcome: Child IPD `qdem95` (`20261130-sched-recon-06-qdem95-document-pbs-lsf-and-sge-out-of-band-reconciliation.ipd.md`) reaches terminal status `executed` after `6010qd`, with all `E-*` and `V-*` items passed and its evidence recorded.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `nayeq7` | `20261130-sched-recon-01-nayeq7-shared-scheduler-cli-helpers-for-pbs-lsf-and-sge-reconciliat.ipd.md` | Adds the private module `src/pubrun/reconcile/_scheduler_cli.py` (input validation, ID batching, safe command execution with `TZ=UTC`, `LC_ALL=C`, and `disable_spy`, text sanitizing, bounded warnings, locale-independent timestamp, duration, memory, and signal parsing, a job-ID reuse guard, and candidate ID extraction) and `tests/test_reconcile_scheduler_cli.py`. | none |
| 02 | `hgfk8u` | `20261130-sched-recon-02-hgfk8u-batched-pbs-qstat-reconciliation-adapter.ipd.md` | Adds `PbsReconciliationAdapter` (`pbs`, priority 11) in `src/pubrun/reconcile/pbs.py`, using batched `qstat -x -f -F json` calls and mapping `job_state` and `Exit_status`, plus `tests/test_reconcile_pbs.py`. | `executed:nayeq7` |
| 03 | `vz6eqy` | `20261130-sched-recon-03-vz6eqy-batched-lsf-bjobs-reconciliation-adapter.ipd.md` | Adds `LsfReconciliationAdapter` (`lsf`, priority 12) in `src/pubrun/reconcile/lsf.py`, using batched `bjobs -a -json -o` calls and mapping `STAT`, `EXIT_CODE`, and `EXIT_REASON` keywords, plus `tests/test_reconcile_lsf.py`. | `executed:nayeq7` |
| 04 | `z4ubi0` | `20261130-sched-recon-04-z4ubi0-sge-qacct-reconciliation-adapter.ipd.md` | Adds `SgeReconciliationAdapter` (`sge`, priority 13) in `src/pubrun/reconcile/sge.py`, using one `qacct -j` call per job number with a call cap and mapping `failed` and `exit_status`, plus `tests/test_reconcile_sge.py`. | `executed:nayeq7` |
| 05 | `6010qd` | `20261130-sched-recon-05-6010qd-register-pbs-lsf-and-sge-adapters-and-add-cli-end-to-end-tes.ipd.md` | Registers the three adapters in `src/pubrun/reconcile/base.py::_ensure_builtin_adapters_registered`, re-exports them from `src/pubrun/reconcile/__init__.py`, updates the `--reconcile` help in `src/pubrun/__main__.py`, updates the default-order assertions, and adds command-line end-to-end tests with fake `qstat`, `bjobs`, and `qacct` executables in `tests/test_reconcile_cli.py`. Runs the full suite and Python 3.10 plus three-platform `mypy`. | `executed:hgfk8u`, `executed:vz6eqy`, `executed:z4ubi0` |
| 06 | `qdem95` | `20261130-sched-recon-06-qdem95-document-pbs-lsf-and-sge-out-of-band-reconciliation.ipd.md` | Updates `docs/hpc.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/architecture.md`, `docs/manifest.md`, `README.md`, and `CHANGELOG.md` to describe the five built-in adapters, the cluster requirements, and the `medium` confidence cap. | `executed:6010qd` |

## Completion criteria (the whole Set is done only when)

- The three adapters share one tested helper module, and that module loads no third-party package and no `pubrun.core`. Owner: `nayeq7`.
- A PBS run whose job finished with `Exit_status` `-27` or `-26` is reconciled as `crashed` with reason `oom_killed`, and `-29` or `-28` as `crashed` with reason `timeout`, at `medium` confidence; unknown and purged job IDs stay unresolved. Owner: `hgfk8u`.
- An LSF run whose job ended with `TERM_MEMLIMIT`, `TERM_RUNLIMIT`, `TERM_PREEMPT`, or `TERM_OWNER` is reconciled with reason `oom_killed`, `timeout`, `preempted`, or `cancelled`, at `medium` confidence; jobs missing from `bjobs` stay unresolved. Owner: `vz6eqy`.
- An SGE run with a `qacct` record is reconciled from `failed` and `exit_status` at `medium` confidence; running, rescheduled (`failed` 24 or 25), and not-found tasks stay unresolved, and the adapter makes at most one `qacct` call per distinct job number. Owner: `z4ubi0`.
- Each adapter rejects a scheduler record whose times do not fit the run start time (reused job ID). Owners: `hgfk8u`, `vz6eqy`, and `z4ubi0`, each for its own adapter, using the guard from `nayeq7`.
- `pubrun status --reconcile` uses the five built-in adapters in the order `slurm` (10), `pbs` (11), `lsf` (12), `sge` (13), `local` (20), and `pubrun clean` still refuses to delete a remote-locked run that a new adapter reconciled at `medium` confidence. Owner: `6010qd`.
- The user documentation and the changelog describe the new adapters, their cluster requirements, and the confidence cap, and no document still says that only Slurm and local reconciliation ship. Owner: `qdem95`.

## Cross-IPD validation

- Every adapter imports the helpers from `src/pubrun/reconcile/_scheduler_cli.py` instead of copying them, and each adapter plan's scope fence says to stop and report when a helper is missing rather than editing the module. Owners: `hgfk8u`, `vz6eqy`, and `z4ubi0`, each in its own scope fence and `V-02` (Python 3.10 plus three-platform `mypy` against the real helper module).
- All three adapters, the existing Slurm and local adapters, and the engine work together in one registry: `6010qd` runs every reconciliation test file, `tests/test_reconciliation_downstream_use_cases.py`, `tests/test_report_subpackage_integrity.py`, the full suite, and Python 3.10 plus three-platform `mypy` (its required tests 2 to 4 and `V-04`). Owner: `6010qd`.
- The documented adapter order, commands, help text, and confidence match the code: `qdem95` compares each new documentation claim with the code on disk, pastes the registry order and `pubrun status --help` parity, and checks the changed user-facing files for em and en dashes (its `V-01`, `V-02`, and `V-03`). Owner: `qdem95`.
- The CI matrix (3 operating systems by Python 3.8 to 3.14) is required by `AGENTS.md#Matrix-validation discipline` for import and command-line entry-path changes. `6010qd` records in its `V-04` that the confirmation is outstanding until the maintainer pushes. Owner: `6010qd`.

## Deferred / out of scope (with reason)

- Checking the adapters on live PBS, LSF, and SGE clusters, adding real captured output to the test fixtures, and deciding whether any branch may report `high` confidence. No such cluster exists in CI, and backlog item `fw6yj1` (`.aw/records/backlog/graduated/20261129-a1128-usecase-01-fw6yj1-pbs-lsf-sge-reconcile-adapters.backlog.md`) itself says the work needs a maintainer with access to a real cluster. Tracked by backlog item `yxptdx` (`.aw/records/backlog/blocked/20261130-sched-recon-01-yxptdx-validate-pbs-lsf-and-sge-reconciliation-adapters-o.backlog.md`).
  - Carrier: yxptdx
- An LSF `bhist` or `bacct` fallback for jobs older than the cluster's `CLEAN_PERIOD`. Their text output wraps lines and needs a live cluster to parse safely.
  - Carrier: yxptdx
- TORQUE support. TORQUE has no `qstat -F json`, and parsing its text or Extensible Markup Language (XML) output is a separate feature that no user has asked for.
  - Carrier-Declined: no user request, and the PBS adapter fails safe (one warning, runs unresolved) on TORQUE.
- Runs written before scheduler capture existed (manifests without a `scheduler` block). `src/pubrun/reconcile/engine.py::_extract_legacy_slurm_env` recovers only Slurm variables from such manifests, and PBS, LSF, and SGE capture was added recently by executed plan `1vjfcg` (`.aw/records/plans/executed/20261128-a1128-usecase-02-1vjfcg-add-exec-preflight-sample-hash-and-pbs-lsf-sge-scheduler-cap.ipd.md`), so few such runs exist.
  - Carrier-Declined: very few PBS, LSF, or SGE runs predate scheduler capture, and those runs stay unresolved, which is safe.
- Moving `src/pubrun/reconcile/slurm.py` onto the shared helpers. The Slurm adapter is executed, tested, and in use.
  - Carrier-Declined: a refactor would risk a regression in a stable adapter for no user-visible gain.

## Scope check

- Over-scope: none. Every child addresses the adapters that backlog item `fw6yj1` names, or the registration, tests, and documentation those adapters need.
- Under-scope: none. Every completion criterion and cross-IPD check names its owning child; live-cluster work is carried by backlog item `yxptdx`.

## Required tests / validation

This orchestrator runs no tests. Each child runs its own: `nayeq7` runs `tests/test_reconcile_scheduler_cli.py`, `tests/test_report_subpackage_integrity.py`, and Python 3.10 plus three-platform `mypy`; `hgfk8u`, `vz6eqy`, and `z4ubi0` run their own test file and Python 3.10 plus three-platform `mypy`; `6010qd` runs `tests/test_reconcile_cli.py`, every reconciliation test file (plus `tests/test_reconciliation_downstream_use_cases.py` and `tests/test_report_subpackage_integrity.py`), the full suite, and Python 3.10 plus three-platform `mypy`, and records the outstanding CI matrix confirmation; `qdem95` runs `tests/test_reconcile_cli.py`, the documentation `grep` checks, the registry-order and `pubrun status --help` parity checks, and the em/en-dash check (`NO_EM_EN_DASHES`).

## Open questions

### OQ-01: Can the Set be called verified without a live PBS, LSF, or SGE cluster?

- Blocking: no
- Status: deferred
- Owner: maintainer
- Resolution or deferral rationale: No. The children verify behavior only against synthesized fixture output built from research `f13s5j`, which was itself compiled from search summaries, not from a live scheduler. The Set ships with every verdict capped at `medium` confidence so that a format mistake cannot let `pubrun clean` delete a live run. Each child's own deferred open question (PBS `-29` against `256 + 15`, the LSF array record shape and `EXIT_CODE` `128 + signal`, and SGE `failed 37`) is carried to the same item. No child may report live-cluster behavior as verified.
- Carrier: yxptdx

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep nayeq7` and of `grep -E "^- Status:" <that file>`, showing `20261130-sched-recon-01-nayeq7-shared-scheduler-cli-helpers-for-pbs-lsf-and-sge-reconciliat.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep hgfk8u` and of `grep -E "^- Status:" <that file>`, showing `20261130-sched-recon-02-hgfk8u-batched-pbs-qstat-reconciliation-adapter.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep vz6eqy` and of `grep -E "^- Status:" <that file>`, showing `20261130-sched-recon-03-vz6eqy-batched-lsf-bjobs-reconciliation-adapter.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep z4ubi0` and of `grep -E "^- Status:" <that file>`, showing `20261130-sched-recon-04-z4ubi0-sge-qacct-reconciliation-adapter.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 6010qd` and of `grep -E "^- Status:" <that file>`, showing `20261130-sched-recon-05-6010qd-register-pbs-lsf-and-sge-adapters-and-add-cli-end-to-end-tes.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep qdem95` and of `grep -E "^- Status:" <that file>`, showing `20261130-sched-recon-06-qdem95-document-pbs-lsf-and-sge-out-of-band-reconciliation.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan and each child):
1. **Open questions gate:** OQ-01 is deferred and non-blocking, and backlog item `yxptdx` carries it. No child has an open blocking question. Children run in the dependency order shown in the child table.
2. **Scope fence:** This orchestrator edits no files. Each child declares its own `- Scope-Paths:`; the list above is their union, for reference.
3. **Honesty rule:** Each child MUST paste its actual runner output in its `V-*` items. The `V-*` items above MUST paste the actual directory listing and status lines. No one may report live-cluster behavior as verified.
4. **Path-scoped commits:** Each child commits only its own files with `aw commit <child-id6> -- <paths>`, and nobody pushes or tags without an explicit human request.
5. **Lifecycle transition:** This orchestrator is not agent-executed. Once all six children are `executed` on disk, the runner retires `yln0d9` to `executed`; outside a runner, a maintainer runs `aw ipd finalize yln0d9 --actor '<actor>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
