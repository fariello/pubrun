---
id: 10jab-qed60
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/10jab-qed60.jsonl; use `aw show 10jab-qed60`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Add local PID, cgroup, and Slurm out-of-band reconciliation with immutable sidecar

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Concern

Backlog item `77pis-van74` requires adding Command-Line Interface (CLI)-only `pubrun status --reconcile` to write an immutable `reconciliation.json` sidecar (using Portable Operating System Interface (POSIX) epoch floats and never mutating `manifest.json`) via a pluggable adapter interface starting with local Process Identifier (PID), `boot_id`, and Linux control group (cgroup) Out of Memory (OOM) detection and batched Slurm `squeue`/`sacct` queries (`<= 200` job IDs per call).

## Scope

Coordination of five right-sized child plans for Set `wave2-recon`: `20yus-bat96` (Order 01: `schemas/reconciliation.schema.json`, Python standard-library-only `src/pubrun/reconcile/` core contract, registry, write-once sidecar Input/Output (I/O), engine, Linux `.pubrun.lock` `boot_id` and cgroup v1/v2 baseline capture, host-path isolation guard, and core tests), `24net-ref87` (Order 02: `LocalReconciliationAdapter` in `src/pubrun/reconcile/local.py` and unit tests), `85jud-but89` (Order 03: batched `SlurmReconciliationAdapter` (`<= 200` IDs/call) in `src/pubrun/reconcile/slurm.py` and unit tests), `99xos-yoc11` (Order 04: default adapter registration, read-only `reconciliation.json` consumption and rendering in `src/pubrun/status.py`, CLI-only `pubrun status --reconcile` wiring in `src/pubrun/__main__.py`, and end-to-end CLI tests), and `76fed-nuk43` (Order 05: documentation sync across `docs/` and `README.md` plus whole-Set verification). This orchestrator modifies no product code, schemas, tests, or documentation.

## Goal

Deliver all requirements of backlog item `77pis-van74` through five right-sized child plans so operators can reconcile unfinalized local and High-Performance Computing (HPC) Slurm runs explicitly via CLI-only `pubrun status --reconcile`, persisting write-once, schema-validated `reconciliation.json` sidecars with POSIX epoch floats without ever mutating `manifest.json`.

### Set dependency architecture

The flowchart below shows the execution order and dependencies connecting the five child plans (`20yus-bat96`, `24net-ref87`, `85jud-but89`, `99xos-yoc11`, and `76fed-nuk43`) to Order 00 orchestrator `10jab-qed60`.

```mermaid
flowchart TD
    C1["01 20yus-bat96: Schema, adapter contract, write-once sidecar, engine, and lock identity"]
    C2["02 24net-ref87: Local PID, boot_id, and cgroup OOM adapter"]
    C3["03 85jud-but89: Batched Slurm squeue/sacct adapter (<=200 IDs/call)"]
    C4["04 99xos-yoc11: Default registry wiring, RunInfo sidecar integration, and status --reconcile CLI"]
    C5["05 76fed-nuk43: Documentation sync and whole-Set verification"]
    ORCH["00 10jab-qed60: Orchestrator retirement"]

    C1 --> C2
    C1 --> C3
    C1 --> C4
    C2 --> C4
    C3 --> C4
    C4 --> C5
    C1 --> ORCH
    C2 --> ORCH
    C3 --> ORCH
    C4 --> ORCH
    C5 --> ORCH
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Child plan execution confirmation

- [ ] E-01 CONFIRM 20yus-bat96 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-recon-01-20yus-bat96-reconciliation-adapter-contract-immutable-sidecar-schema-eng.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-02 CONFIRM 24net-ref87 REACHED executed
  - Depends on: E-01
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-recon-02-24net-ref87-local-pid-boot-id-and-linux-cgroup-oom-reconciliation-adapte.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-03 CONFIRM 85jud-but89 REACHED executed
  - Depends on: E-01
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-recon-03-85jud-but89-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-04 CONFIRM 99xos-yoc11 REACHED executed
  - Depends on: E-01, E-02, E-03
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-recon-04-99xos-yoc11-default-adapter-wiring-runinfo-sidecar-integration-and-pubru.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-05 CONFIRM 76fed-nuk43 REACHED executed
  - Depends on: E-04
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-recon-05-76fed-nuk43-documentation-sync-and-whole-set-verification-for-out-of-ban.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `20yus-bat96` | `20261128-wave2-recon-01-20yus-bat96-reconciliation-adapter-contract-immutable-sidecar-schema-eng.ipd.md` | Create `schemas/reconciliation.schema.json`, build the Python standard-library-only `src/pubrun/reconcile/` core package (`__init__.py`, `base.py`, `sidecar.py`, `engine.py`) with pluggable `AdapterRegistry` and write-once `reconciliation.json` I/O (POSIX epoch floats, symlink refusal, never mutating `manifest.json`), add zero-subprocess Linux `boot_id` and cgroup v1/v2 (including hybrid) OOM baseline capture to `.pubrun.lock` in `src/pubrun/tracker.py`, guard host-path import isolation in `tests/test_report_subpackage_integrity.py` plus bare `import pubrun`, and add unit and schema-conformance tests in `tests/test_reconcile_core.py`. | none |
| 02 | `24net-ref87` | `20261128-wave2-recon-02-24net-ref87-local-pid-boot-id-and-linux-cgroup-oom-reconciliation-adapte.ipd.md` | Implement `LocalReconciliationAdapter` (priority `20`) in `src/pubrun/reconcile/local.py` checking same-host `boot_id` and `/proc/stat` `btime` reboot detection, direct `reconcile_batch` host guarding, PID liveness and recycling, and path-confined Linux cgroup v1/v2 OOM detection (`/proc/self/mountinfo` fallback and exact v1 `oom_kill` parsing) with privacy-clean evidence, plus cross-platform unit tests in `tests/test_reconcile_local.py`. | 01 |
| 03 | `85jud-but89` | `20261128-wave2-recon-03-85jud-but89-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md` | Implement `SlurmReconciliationAdapter` (priority `10`) in `src/pubrun/reconcile/slurm.py` with strict job ID validation, two-phase batched `squeue`/`sacct` queries capped at `<= 200` IDs per call, `squeue` terminal fallback when `sacct` is unavailable, `TZ=UTC` POSIX epoch float parsing, step-level `OUT_OF_MEMORY` elevation and `MaxRSS` aggregation, UID and username stripping on `CANCELLED`, and non-fatal missing-binary or timeout handling, plus unit tests in `tests/test_reconcile_slurm.py`. | 01 |
| 04 | `99xos-yoc11` | `20261128-wave2-recon-04-99xos-yoc11-default-adapter-wiring-runinfo-sidecar-integration-and-pubru.ipd.md` | Register `SlurmReconciliationAdapter` and `LocalReconciliationAdapter` in `get_default_registry()` (`src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/__init__.py`), consume and render immutable `reconciliation.json` sidecars with accurate terminal timing semantics in `src/pubrun/status.py` while guarding both `can_safely_auto_close_crashed_run` and `close_out_crashed_run` against mutating `manifest.json`, wire CLI-only `pubrun status --reconcile` (with fail-closed filter validation, suppressed empty-local fallback, `--group`/`--no-group`, `--job`, `--all-roots`, single-run, `-v`, and `--json` modes) in `src/pubrun/__main__.py`, and add end-to-end tests in `tests/test_reconcile_cli.py`. | 01, 02, 03 |
| 05 | `76fed-nuk43` | `20261128-wave2-recon-05-76fed-nuk43-documentation-sync-and-whole-set-verification-for-out-of-ban.ipd.md` | Synchronize `docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` with zero added Unicode em or en dashes, and execute whole-Set verification (13 targeted suites, full `pytest` with `--cov=src --cov-fail-under=78` plus `-p randomly`, three-platform `mypy`, `scripts/sanitize_paths.py --check --all`, diff-scoped documentation dash check, isolated bare plus six-mode host-path import-isolation check, and `pyproject.toml` wheel/sdist packaging-path verification). | 04 |

## Completion criteria (the whole Set is done only when)

- `schemas/reconciliation.schema.json` and `src/pubrun/reconcile/` (`__init__.py`, `base.py`, `sidecar.py`, `engine.py`) deliver the pluggable `ReconciliationAdapter` protocol, `AdapterRegistry` (programmatic registration and `pubrun.reconcile_adapters` entry-point discovery), race-free write-once `reconciliation.json` serialization with symlink refusal using strict Request for Comments (RFC) 8259 JavaScript Object Notation (JSON) and POSIX epoch floats without ever mutating `manifest.json`, zero-subprocess Linux `boot_id` and cgroup v1/v2 (including hybrid) OOM baseline capture in `.pubrun.lock` (`src/pubrun/tracker.py`), and bare `import pubrun` plus six-mode host-path import isolation (`tests/test_report_subpackage_integrity.py`, `tests/test_reconcile_core.py`). Owner: `20yus-bat96`.
- `src/pubrun/reconcile/local.py` implements `LocalReconciliationAdapter` (priority `20`) handling same-host `boot_id` and `btime` reboot detection, direct `reconcile_batch` host guarding, PID liveness and recycling, and path-confined Linux cgroup v1/v2 OOM detection (`/proc/self/mountinfo` fallback and exact v1 `oom_kill` parsing) without guessing on remote hosts or leaking raw host Universally Unique Identifiers (UUIDs) or User Identifier (UID)-bearing cgroup paths, verified by `tests/test_reconcile_local.py`. Owner: `24net-ref87`.
- `src/pubrun/reconcile/slurm.py` implements `SlurmReconciliationAdapter` (priority `10`) enforcing `<= 200` validated Slurm job IDs per `squeue`/`sacct` call, `squeue` terminal fallback when `sacct` is unavailable, `TZ=UTC` POSIX epoch float parsing, multi-row step `OUT_OF_MEMORY` elevation and `MaxRSS` aggregation, UID and username stripping on `CANCELLED`, and non-fatal degradation when Slurm CLI tools are unavailable or time out, verified by `tests/test_reconcile_slurm.py`. Owner: `85jud-but89`.
- `src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/__init__.py`, `src/pubrun/status.py`, and `src/pubrun/__main__.py` register the built-in Slurm and local adapters, read and render immutable `reconciliation.json` sidecars with accurate terminal timing semantics in `RunInfo`/`pubrun status` while preventing both `can_safely_auto_close_crashed_run` and `close_out_crashed_run` from mutating `manifest.json`, and expose CLI-only `pubrun status --reconcile` with fail-closed filter validation and suppressed empty-local fallback across single-run, single-root (flat, `--group`/`--no-group`, `-v`), `--job`, `--all-roots`, and `--json` modes with warnings routed to Standard Error (`stderr`), verified by `tests/test_reconcile_cli.py`. Owner: `99xos-yoc11`.
- `docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` document `pubrun status --reconcile`, `reconciliation.json`, and the pluggable adapter interface with zero added Unicode em or en dashes, and whole-Set verification passes all 13 targeted suites, full `pytest` (`--cov=src --cov-fail-under=78`, plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, diff-scoped documentation dash checks, isolated fresh-subprocess bare plus six-mode host-path import-isolation checks, and `pyproject.toml` wheel/sdist packaging-path verification. Owner: `76fed-nuk43`.

## Cross-IPD validation

- Disjoint `Scope-Paths`, shared-file serialization, and parallel safety: after `20yus-bat96` (Order 01) lands, `24net-ref87` (Order 02: `src/pubrun/reconcile/local.py`, `tests/test_reconcile_local.py`) and `85jud-but89` (Order 03: `src/pubrun/reconcile/slurm.py`, `tests/test_reconcile_slurm.py`) have strictly disjoint `Scope-Paths` and zero dependencies on each other, enabling safe parallel execution. `99xos-yoc11` (Order 04, depending on `executed:20yus-bat96`, `executed:24net-ref87`, `executed:85jud-but89`) explicitly serializes edits to the two shared files (`src/pubrun/reconcile/__init__.py`, `src/pubrun/reconcile/base.py`) after `20yus-bat96`, wires both adapters into `get_default_registry()`, `src/pubrun/status.py`, and `src/pubrun/__main__.py`, and verifies combined end-to-end CLI behavior in `tests/test_reconcile_cli.py`. `76fed-nuk43` (Order 05) touches only the six documentation files, disjoint from all four code plans.
- `76fed-nuk43` (Order 05, depending on `executed:99xos-yoc11`) validates end-to-end consistency across `20yus-bat96`, `24net-ref87`, `85jud-but89`, `99xos-yoc11`, and `76fed-nuk43` by running all 13 targeted reconciliation, status, Slurm grouping, roots, negative-path, import-mode, subpackage-integrity, and schema suites, full `pytest` (`--cov=src --cov-fail-under=78`, plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, diff-scoped documentation em/en dash checks, isolated fresh-subprocess bare plus six-mode host-path import-isolation verification, and `pyproject.toml` wheel/sdist packaging-path verification.

## Deferred / out of scope (with reason)

- Additional batch scheduler adapters (PBS/Torque, LSF, SGE, Kubernetes) are excluded from the initial built-in adapters because backlog item `77pis-van74` specifies starting with local PID/`boot_id`/cgroup and Slurm via the pluggable adapter interface.
  - Carrier-Declined: Third-party and future scheduler adapters plug into `AdapterRegistry` or the `pubrun.reconcile_adapters` entry-point group without changing core reconciliation code.
- Standardizing versioned `schema_version` / `pubrun_version` `--json` and `--jsonl` envelopes across all seven `pubrun` read commands is handled separately by Set `wave2-json`; `99xos-yoc11`'s additive `"reconciliation"` and `"reconciliation_summary"` keys compose cleanly regardless of execution order.
  - Carrier: 47kij-mor54
- Folding crash root-cause diagnostics into `pubrun inspect` and `pubrun show` is handled separately by Set `wave2-diag`.
  - Carrier: 25yiv-jab16
- Portable share-safe provenance bundle export (`pubrun bundle`, which already allowlists optional `reconciliation.json`) is handled separately by Set `wave2-bundle`.
  - Carrier: 65bah-sit50
- Interactive reconciliation triggers inside the Textual User Interface (TUI) `pubrun ui` are excluded because backlog item `77pis-van74` requires CLI-only `pubrun status --reconcile`.
  - Carrier-Declined: Backlog item `77pis-van74` explicitly scopes reconciliation to CLI-only `pubrun status --reconcile`.

## Scope check

- Over-scope: none. Every child plan maps directly to CLI-only `pubrun status --reconcile`, the pluggable adapter interface, local PID/`boot_id`/cgroup OOM detection, batched Slurm `squeue`/`sacct` (`<= 200` IDs/call), immutable `reconciliation.json` sidecars with POSIX epoch floats and zero `manifest.json` mutation, documentation, and verification required by backlog item `77pis-van74`.
- Under-scope: none. Every requirement of backlog item `77pis-van74` and every cross-cutting repository quality gate is assigned to an explicit child plan (`20yus-bat96`, `24net-ref87`, `85jud-but89`, `99xos-yoc11`, `76fed-nuk43`) in `## Child IPDs, sequence, and dependencies`.

## Required tests / validation

This orchestrator runs no commands directly. Each child executes its own targeted `pytest` and `mypy` validation during execution (`20yus-bat96`, `24net-ref87`, `85jud-but89`, `99xos-yoc11`), and child `76fed-nuk43` executes the whole-Set acceptance, regression (all 13 targeted suites plus full `pytest` with coverage `>= 78%` and `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, diff-scoped documentation em/en dash check, isolated fresh-subprocess bare plus six-mode host-path import-isolation suite, and `pyproject.toml` wheel/sdist packaging-path verification.

## Open questions

None. All manifest schema conventions, `.pubrun.lock` capture paths, cross-platform liveness helpers, Slurm metadata capture fields, `pubrun status` CLI flows, and host-path import-isolation rules are verified directly in `schemas/manifest.schema.json`, `src/pubrun/tracker.py`, `src/pubrun/capture/liveness.py`, `src/pubrun/capture/scheduler.py`, `src/pubrun/status.py`, `src/pubrun/__main__.py`, and `tests/test_report_subpackage_integrity.py`.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-recon-01-20yus-bat96-reconciliation-adapter-contract-immutable-sidecar-schema-eng.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-recon-02-24net-ref87-local-pid-boot-id-and-linux-cgroup-oom-reconciliation-adapte.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-recon-03-85jud-but89-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-recon-04-99xos-yoc11-default-adapter-wiring-runinfo-sidecar-integration-and-pubru.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-recon-05-76fed-nuk43-documentation-sync-and-whole-set-verification-for-out-of-ban.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** All open questions are resolved (zero open questions). No child plan may execute until explicit human approval is recorded (`aw ipd set approved wave2-recon --by-human`).
2. **Scope declaration and execution order:** `- Scope-Paths:` declares only this orchestrator file (`.aw/records/plans/pending/20261128-wave2-recon-00-10jab-qed60-add-local-pid-cgroup-and-slurm-out-of-band-reconciliation-wi.ipd.md`); this Order-0 orchestrator performs no code, schema, test, or documentation edits. `20yus-bat96` (Order 01) executes first; `24net-ref87` (Order 02) and `85jud-but89` (Order 03) have disjoint `Scope-Paths` and may execute in parallel once `20yus-bat96` reaches `executed`; `99xos-yoc11` (Order 04) executes after `20yus-bat96`, `24net-ref87`, and `85jud-but89` reach `executed`; `76fed-nuk43` (Order 05) executes after `99xos-yoc11` reaches `executed`, each in an isolated worktree through the merge-and-revalidate gate. Any scope delta at manual finalization requires `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** When finalized manually outside a runner, every `V-*` `Observed evidence:` field must paste actual verification command output from this workspace confirming each child plan reached `executed` and passed `aw ipd lint --phase post-transition`; never claim checks passed without running them.
4. **Commits and push policy:** Any manual lifecycle commit must use `aw commit` scoped strictly to this plan's files (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Under `aw oc run` or `aw agy run`, once every child (`20yus-bat96`, `24net-ref87`, `85jud-but89`, `99xos-yoc11`, `76fed-nuk43`) reaches `executed`, the runner owns retiring `10jab-qed60` to `.aw/records/plans/executed/`. When finalized manually outside a runner, run `aw ipd lint --phase pre-transition` and then `aw ipd finalize 10jab-qed60` only after every `E-*` item is `performed` and every `V-*` item is `pass`.
