# IPD: Add local PID, cgroup, and Slurm out-of-band reconciliation with immutable sidecar

- Date: 2026-11-28
- Kind: orchestrator
- Concern: Backlog item `iq836y` requires adding Command-Line Interface (CLI)-only `pubrun status --reconcile` to write an immutable `reconciliation.json` sidecar (using Portable Operating System Interface (POSIX) epoch floats and never mutating `manifest.json`) via a pluggable adapter interface starting with local Process Identifier (PID), `boot_id`, and Linux control group (cgroup) Out of Memory (OOM) detection and batched Slurm `squeue`/`sacct` queries (`<= 200` job IDs per call).
- Scope: Coordination of five right-sized child plans for Set `wave2-recon`: `dw6l1p` (Order 01: `schemas/reconciliation.schema.json`, Python standard-library-only `src/pubrun/reconcile/` core contract, registry, write-once sidecar I/O, engine, Linux `.pubrun.lock` `boot_id`/cgroup baseline capture, host-path isolation guard, and core tests), `tchbgo` (Order 02: `LocalReconciliationAdapter` in `src/pubrun/reconcile/local.py` and unit tests), `9w4aqx` (Order 03: batched `SlurmReconciliationAdapter` (`<= 200` IDs/call) in `src/pubrun/reconcile/slurm.py` and unit tests), `rn56i7` (Order 04: default adapter registration, read-only `reconciliation.json` consumption and rendering in `src/pubrun/status.py`, CLI-only `pubrun status --reconcile` wiring in `src/pubrun/__main__.py`, and end-to-end CLI tests), and `xjcuxd` (Order 05: documentation sync across `docs/` and `README.md` plus whole-Set verification). This orchestrator modifies no product code, schemas, tests, or documentation.
- Scope-Paths: .aw/records/plans/pending/20261128-wave2-recon-00-2gibu2-add-local-pid-cgroup-and-slurm-out-of-band-reconciliation-wi.ipd.md
- Item-Dependencies: executed:dw6l1p, executed:tchbgo, executed:9w4aqx, executed:rn56i7, executed:xjcuxd
- Status: to-review
- Coverage: pass
- Coverage-Fingerprint: 99328c3edcd4ea4558769f8db5705d545a2b5bb912d77bf5fb03dc47c3612a75
- Coverage-Checked: 2026-11-28 by host-default
- Short-Description: Orchestrate Set wave2-recon delivering CLI-only pubrun status --reconcile, pluggable local and batched Slurm adapters, and immutable reconciliation.json sidecars
- Work-Kind: feature
- Priority: medium
- From-Backlog: iq836y
- Set: wave2-recon
- Order: 0
- Highest E allocated: 05
- Author: Antigravity
- Id: 2gibu2

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 coverage pass (aw agy run): fingerprint 99328c3edcd4, model by host-default
- 2026-11-28 to-review (Antigravity): Authored review-ready orchestrator plan for Set wave2-recon from backlog item iq836y.
- 2026-11-28 draft (Antigravity): created.

## Goal

Deliver all requirements of backlog item `iq836y` through five right-sized child plans so operators can reconcile unfinalized local and High-Performance Computing (HPC) Slurm runs explicitly via CLI-only `pubrun status --reconcile`, persisting write-once, schema-validated `reconciliation.json` sidecars with POSIX epoch floats without ever mutating `manifest.json`.

### Set dependency architecture

```mermaid
flowchart TD
    C1["01 dw6l1p: Schema, adapter contract, write-once sidecar, engine, and lock identity"]
    C2["02 tchbgo: Local PID, boot_id, and cgroup OOM adapter"]
    C3["03 9w4aqx: Batched Slurm squeue/sacct adapter (<=200 IDs/call)"]
    C4["04 rn56i7: Default registry wiring, RunInfo sidecar integration, and status --reconcile CLI"]
    C5["05 xjcuxd: Documentation sync and whole-Set verification"]
    ORCH["00 2gibu2: Orchestrator retirement"]

    C1 --> C2
    C1 --> C3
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

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Child plan execution confirmation

- [ ] E-01 CONFIRM dw6l1p REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-recon-01-dw6l1p-reconciliation-adapter-contract-immutable-sidecar-schema-eng.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-02 CONFIRM tchbgo REACHED executed
  - Depends on: E-01
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-recon-02-tchbgo-local-pid-boot-id-and-linux-cgroup-oom-reconciliation-adapte.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-03 CONFIRM 9w4aqx REACHED executed
  - Depends on: E-01
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-recon-03-9w4aqx-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-04 CONFIRM rn56i7 REACHED executed
  - Depends on: E-02, E-03
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-recon-04-rn56i7-default-adapter-wiring-runinfo-sidecar-integration-and-pubru.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-05 CONFIRM xjcuxd REACHED executed
  - Depends on: E-04
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-recon-05-xjcuxd-documentation-sync-and-whole-set-verification-for-out-of-ban.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `dw6l1p` | `20261128-wave2-recon-01-dw6l1p-reconciliation-adapter-contract-immutable-sidecar-schema-eng.ipd.md` | Create `schemas/reconciliation.schema.json`, build the Python standard-library-only `src/pubrun/reconcile/` core package (`__init__.py`, `base.py`, `sidecar.py`, `engine.py`) with pluggable `AdapterRegistry` and write-once `reconciliation.json` I/O (POSIX epoch floats, never mutating `manifest.json`), add zero-subprocess Linux `boot_id` and cgroup OOM baseline capture to `.pubrun.lock` in `src/pubrun/tracker.py`, guard host-path import isolation in `tests/test_report_subpackage_integrity.py`, and add unit and schema-conformance tests in `tests/test_reconcile_core.py`. | none |
| 02 | `tchbgo` | `20261128-wave2-recon-02-tchbgo-local-pid-boot-id-and-linux-cgroup-oom-reconciliation-adapte.ipd.md` | Implement `LocalReconciliationAdapter` (priority `20`) in `src/pubrun/reconcile/local.py` checking same-host `boot_id` and `/proc/stat` `btime` reboot detection, PID liveness and recycling, and path-confined Linux cgroup v1/v2 OOM detection with privacy-clean evidence, plus cross-platform unit tests in `tests/test_reconcile_local.py`. | 01 |
| 03 | `9w4aqx` | `20261128-wave2-recon-03-9w4aqx-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md` | Implement `SlurmReconciliationAdapter` (priority `10`) in `src/pubrun/reconcile/slurm.py` with strict job ID validation, two-phase batched `squeue`/`sacct` queries capped at `<= 200` IDs per call, `TZ=UTC` POSIX epoch float parsing, step-level `OUT_OF_MEMORY` elevation and `MaxRSS` aggregation, and non-fatal missing-binary or timeout handling, plus unit tests in `tests/test_reconcile_slurm.py`. | 01 |
| 04 | `rn56i7` | `20261128-wave2-recon-04-rn56i7-default-adapter-wiring-runinfo-sidecar-integration-and-pubru.ipd.md` | Register `SlurmReconciliationAdapter` and `LocalReconciliationAdapter` in `get_default_registry()` (`src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/__init__.py`), consume and render immutable `reconciliation.json` sidecars in `src/pubrun/status.py` while guarding `can_safely_auto_close_crashed_run` against mutating `manifest.json`, wire CLI-only `pubrun status --reconcile` across single-run, single-root, `--job`, `--all-roots`, `-v`, and `--json` modes in `src/pubrun/__main__.py`, and add end-to-end tests in `tests/test_reconcile_cli.py`. | 02, 03 |
| 05 | `xjcuxd` | `20261128-wave2-recon-05-xjcuxd-documentation-sync-and-whole-set-verification-for-out-of-ban.ipd.md` | Synchronize `docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` with zero added Unicode em or en dashes, and execute whole-Set verification (`pytest` with `--cov=src --cov-fail-under=78`, three-platform `mypy`, `scripts/sanitize_paths.py --check --all`, documentation dash check, and six-mode host-path import-isolation check). | 04 |

## Completion criteria (the whole Set is done only when)

- `schemas/reconciliation.schema.json` and `src/pubrun/reconcile/` (`__init__.py`, `base.py`, `sidecar.py`, `engine.py`) deliver the pluggable `ReconciliationAdapter` protocol, `AdapterRegistry` (programmatic registration and `pubrun.reconcile_adapters` entry-point discovery), race-free write-once `reconciliation.json` serialization using strict Request for Comments (RFC) 8259 JSON and POSIX epoch floats without ever mutating `manifest.json`, zero-subprocess Linux `boot_id` and cgroup OOM baseline capture in `.pubrun.lock` (`src/pubrun/tracker.py`), and six-mode host-path import isolation (`tests/test_report_subpackage_integrity.py`, `tests/test_reconcile_core.py`). Owner: `dw6l1p`.
- `src/pubrun/reconcile/local.py` implements `LocalReconciliationAdapter` (priority `20`) handling same-host `boot_id` and `btime` reboot detection, PID liveness and recycling, and path-confined Linux cgroup v1/v2 OOM detection without guessing on remote hosts or leaking raw host Universally Unique Identifiers (UUIDs) or User Identifier (UID)-bearing cgroup paths, verified by `tests/test_reconcile_local.py`. Owner: `tchbgo`.
- `src/pubrun/reconcile/slurm.py` implements `SlurmReconciliationAdapter` (priority `10`) enforcing `<= 200` validated Slurm job IDs per `squeue`/`sacct` call, `TZ=UTC` POSIX epoch float parsing, multi-row step `OUT_OF_MEMORY` elevation and `MaxRSS` aggregation, UID stripping on `CANCELLED`, and non-fatal degradation when Slurm CLI tools are unavailable or time out, verified by `tests/test_reconcile_slurm.py`. Owner: `9w4aqx`.
- `src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/__init__.py`, `src/pubrun/status.py`, and `src/pubrun/__main__.py` register the built-in Slurm and local adapters, read and render immutable `reconciliation.json` sidecars in `RunInfo`/`pubrun status` while preventing `close_out_crashed_run` from mutating `manifest.json`, and expose CLI-only `pubrun status --reconcile` across single-run, single-root, `--job`, `--all-roots`, `-v`, and `--json` modes with warnings routed to `stderr`, verified by `tests/test_reconcile_cli.py`. Owner: `rn56i7`.
- `docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` document `pubrun status --reconcile`, `reconciliation.json`, and the pluggable adapter interface with zero added Unicode em or en dashes, and whole-Set verification passes targeted tests, full `pytest` (`--cov=src --cov-fail-under=78`, plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, documentation dash checks, and fresh-subprocess host-path import isolation across all six import modes. Owner: `xjcuxd`.

## Cross-IPD validation

- Disjoint `Scope-Paths` and parallel safety: after `dw6l1p` (Order 01) lands, `tchbgo` (Order 02: `src/pubrun/reconcile/local.py`, `tests/test_reconcile_local.py`) and `9w4aqx` (Order 03: `src/pubrun/reconcile/slurm.py`, `tests/test_reconcile_slurm.py`) have strictly disjoint `Scope-Paths` and zero dependencies on each other, enabling safe parallel execution; `rn56i7` (Order 04, depending on `executed:dw6l1p`, `executed:tchbgo`, `executed:9w4aqx`) integrates both adapters into `get_default_registry()`, `src/pubrun/status.py`, and `src/pubrun/__main__.py` and verifies combined end-to-end CLI behavior in `tests/test_reconcile_cli.py`.
- `xjcuxd` (Order 05, depending on `executed:rn56i7`) validates end-to-end consistency across `dw6l1p`, `tchbgo`, `9w4aqx`, `rn56i7`, and `xjcuxd` by running all reconciliation, status, Slurm grouping, roots, schema, and subpackage-integrity suites, full `pytest` (`--cov=src --cov-fail-under=78`, plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, documentation em/en dash checks, and fresh-subprocess six-mode host-path import-isolation verification.

## Deferred / out of scope (with reason)

- Additional batch scheduler adapters (PBS/Torque, LSF, SGE, Kubernetes) are excluded from the initial built-in adapters because backlog item `iq836y` specifies starting with local PID/`boot_id`/cgroup and Slurm via the pluggable adapter interface.
  - Carrier-Declined: Third-party and future scheduler adapters plug into `AdapterRegistry` or the `pubrun.reconcile_adapters` entry-point group without changing core reconciliation code.
- Standardizing versioned `schema_version` / `pubrun_version` `--json` and `--jsonl` envelopes across all seven `pubrun` read commands is handled separately by Set `wave2-json`; `rn56i7`'s additive `"reconciliation"` and `"reconciliation_summary"` keys compose cleanly regardless of execution order.
  - Carrier: lvduv6
- Folding crash root-cause diagnostics into `pubrun inspect` and `pubrun show` is handled separately by Set `wave2-diag`.
  - Carrier: ewol09
- Portable share-safe provenance bundle export (`pubrun bundle`, which already allowlists optional `reconciliation.json`) is handled separately by Set `wave2-bundle`.
  - Carrier: n9ivn1
- Interactive reconciliation triggers inside the Textual User Interface (TUI) `pubrun ui` are excluded because backlog item `iq836y` requires CLI-only `pubrun status --reconcile`.
  - Carrier-Declined: Backlog item `iq836y` explicitly scopes reconciliation to CLI-only `pubrun status --reconcile`.

## Scope check

- Over-scope: none. Every child plan maps directly to CLI-only `pubrun status --reconcile`, the pluggable adapter interface, local PID/`boot_id`/cgroup OOM detection, batched Slurm `squeue`/`sacct` (`<= 200` IDs/call), immutable `reconciliation.json` sidecars with POSIX epoch floats and zero `manifest.json` mutation, documentation, and verification required by backlog item `iq836y`.
- Under-scope: none. Every requirement of backlog item `iq836y` and every cross-cutting repository quality gate is assigned to an explicit child plan (`dw6l1p`, `tchbgo`, `9w4aqx`, `rn56i7`, `xjcuxd`) in `## Child IPDs, sequence, and dependencies`.

## Required tests / validation

This orchestrator runs no commands directly. Each child executes its own targeted `pytest` and `mypy` validation during execution (`dw6l1p`, `tchbgo`, `9w4aqx`, `rn56i7`), and child `xjcuxd` executes the whole-Set acceptance, regression, coverage (`>= 78%`), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, documentation em/en dash check, and fresh-subprocess six-mode host-path import-isolation suite.

## Open questions

None. All manifest schema conventions, `.pubrun.lock` capture paths, cross-platform liveness helpers, Slurm metadata capture fields, `pubrun status` CLI flows, and host-path import-isolation rules are verified directly in `schemas/manifest.schema.json`, `src/pubrun/tracker.py`, `src/pubrun/capture/liveness.py`, `src/pubrun/capture/scheduler.py`, `src/pubrun/status.py`, `src/pubrun/__main__.py`, and `tests/test_report_subpackage_integrity.py`.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-recon-01-dw6l1p-reconciliation-adapter-contract-immutable-sidecar-schema-eng.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-recon-02-tchbgo-local-pid-boot-id-and-linux-cgroup-oom-reconciliation-adapte.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-recon-03-9w4aqx-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-recon-04-rn56i7-default-adapter-wiring-runinfo-sidecar-integration-and-pubru.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-recon-05-xjcuxd-documentation-sync-and-whole-set-verification-for-out-of-ban.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Retirement-only orchestrator:** This Order-0 orchestrator performs no code, schema, test, or documentation edits. Under `aw oc run` or `aw agy run`, once every child (`dw6l1p`, `tchbgo`, `9w4aqx`, `rn56i7`, `xjcuxd`) reaches `executed`, the runner retires `2gibu2` to `.aw/records/plans/executed/`.
2. **Approval gate:** No child plan may execute until explicit human approval is recorded (`aw ipd set approved wave2-recon --by-human`).
3. **Child execution order:** `dw6l1p` (Order 01) executes first; `tchbgo` (Order 02) and `9w4aqx` (Order 03) have disjoint `Scope-Paths` and may execute in parallel once `dw6l1p` reaches `executed`; `rn56i7` (Order 04) executes after `dw6l1p`, `tchbgo`, and `9w4aqx` reach `executed`; `xjcuxd` (Order 05) executes after `rn56i7` reaches `executed`, each in an isolated worktree through the merge-and-revalidate gate.
