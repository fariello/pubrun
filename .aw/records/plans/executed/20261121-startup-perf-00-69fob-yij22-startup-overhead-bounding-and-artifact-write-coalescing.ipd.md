---
id: 69fob-yij22
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/69fob-yij22.jsonl; use `aw show 69fob-yij22`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Startup Overhead Bounding and Artifact Write Coalescing

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Concern

Startup overhead bounding, truthful build-stamped and deferred commit identity, redundant artifact write elimination, explicit durability policy, and bounded capture work.

## Scope

Full-Set coordination for backlog item `45hih-caw11` across baseline measurement, commit identity and boot configuration loading, snapshot write coalescing, explicit durability policy, bounded Git and hardware capture budgets, post-change benchmark comparison, documentation reconciliation, and whole-Set verification.

## Goal

Graduate open backlog item `45hih-caw11` (startup overhead bounding and artifact write coalescing) into four bounded, verifiable child Implementation Plan Documents (IPDs). Together, the four child plans establish pre-change startup and finalization baselines (`40hax-sih39`), remove avoidable Git process spawns at import time while preserving truthful package identity (`58qay-jod33`), eliminate redundant configuration snapshot writes, coalesce hardware refreshes, expose an explicit artifact durability policy separate from atomic visibility, and bound total Git and hardware capture work (`94miv-yes23`), and verify post-change gains with synchronized documentation (`59biw-got91`).

### Set structure and execution sequence

The child table and text below are normative. These diagrams summarize the execution sequence and entity relationships in Set `startup-perf`.

```mermaid
flowchart TD
    A["40hax-sih39: Startup and Finalization Overhead Baseline Measurement"] --> B["58qay-jod33: Build-Stamped and Deferred Commit Identity Resolution"]
    A --> C["94miv-yes23: Snapshot Write Coalescing Durability Policy and Bounded Capture Work"]
    B --> D["59biw-got91: Post-Change Overhead Comparison Documentation Sync and Whole-Set Verification"]
    C --> D
    A --> D
```

```mermaid
erDiagram
    BACKLOG_T1XQPW ||--|| ORCHESTRATOR_9PPA0R : graduates_to
    ORCHESTRATOR_9PPA0R ||--|| CHILD_FTHYV5 : coordinates
    ORCHESTRATOR_9PPA0R ||--|| CHILD_4IL383 : coordinates
    ORCHESTRATOR_9PPA0R ||--|| CHILD_TKMM5P : coordinates
    ORCHESTRATOR_9PPA0R ||--|| CHILD_CKC3VL : coordinates
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD completion

- [ ] E-01 CONFIRM 40hax-sih39 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `40hax-sih39` is moved to `.aw/records/plans/executed/` with `- Status: executed`, all `E-*` items marked `performed`, and all `V-*` items marked `pass`.
  - Execution state: pending

- [ ] E-02 CONFIRM 58qay-jod33 REACHED executed
  - Depends on: E-01
  - Expected outcome: Child plan `58qay-jod33` is moved to `.aw/records/plans/executed/` with `- Status: executed`, all `E-*` items marked `performed`, and all `V-*` items marked `pass`.
  - Execution state: pending

- [ ] E-03 CONFIRM 94miv-yes23 REACHED executed
  - Depends on: E-01
  - Expected outcome: Child plan `94miv-yes23` is moved to `.aw/records/plans/executed/` with `- Status: executed`, all `E-*` items marked `performed`, and all `V-*` items marked `pass`.
  - Execution state: pending

- [ ] E-04 CONFIRM 59biw-got91 REACHED executed
  - Depends on: E-02, E-03
  - Expected outcome: Child plan `59biw-got91` is moved to `.aw/records/plans/executed/` with `- Status: executed`, all `E-*` items marked `performed`, and all `V-*` items marked `pass`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `40hax-sih39` | `20261121-startup-perf-01-40hax-sih39-startup-and-finalization-overhead-baseline-measurement.ipd.md` | Builds a local, non-publishing startup/finalization breakdown benchmark (`benchmarks/startup_breakdown.py`), extends `benchmarks/scenarios.py` (`startup-auto-default`) and `benchmarks/README.md`, adds behavioral benchmark tests (`tests/test_startup_benchmark.py`), and records pre-change baseline measurements with baseline-derived targets. | none |
| 02 | `58qay-jod33` | `20261121-startup-perf-02-58qay-jod33-build-stamped-and-deferred-commit-identity-resolution.ipd.md` | Replaces eager import-time Git execution in `src/pubrun/__init__.py` with lazy Python Enhancement Proposal 562 (PEP 562) `__commit__` resolution, prefers validated build-stamped metadata for installed wheels, enforces repository ownership, `GIT_*` env stripping, `SubprocessSpy` isolation, and bounded Git lookup for verified checkouts, avoids duplicate Tom's Obvious Minimal Language (TOML) boot reads in `src/pubrun/_config_boot.py`, updates `hatch_build.py`, `pyproject.toml`, and `scripts/update_commit_file.py`, and adds commit-identity tests (`tests/test_commit_identity.py`). | 01 |
| 03 | `94miv-yes23` | `20261121-startup-perf-03-94miv-yes23-snapshot-write-coalescing-durability-policy-and-bounded-capt.ipd.md` | Eliminates redundant `config.resolved.json` rewrites while preserving early crash evidence and mid-run reconfiguration updates, coalesces startup and background hardware snapshot writes safely with deadlock-free lock ordering (`_run_lock` before `_write_lock`), adds an explicit `[core].artifact_durability` policy separate from atomic visibility (including `"finalize"` in-place `fsync` upgrade), bounds total Git and hardware capture time in `src/pubrun/capture/git.py` and `src/pubrun/capture/hardware.py`, and adds behavioral tests. | 01 |
| 04 | `59biw-got91` | `20261121-startup-perf-04-59biw-got91-post-change-overhead-comparison-documentation-sync-and-whole.ipd.md` | Runs post-change benchmarks against the `40hax-sih39` baseline across default and opt-in durability policies (`benchmarks/startup_breakdown.py` and local non-publishing `benchmarks/harness.py`), reconciles `docs/performance.md`, `docs/configuration.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `docs/manifest.md`, and runs whole-Set verification. | 01, 02, 03 |

## Completion criteria (the whole Set is done only when)

- Pre-change baseline measurements separate import-only (`noauto` and `minimal`), auto-start, startup capture, workload, finalization, subprocess creation, serialization, and synchronization across cold and warm passes. Measurements record environment, revision, filesystem type, repetitions, median, mean, 95th percentile (p95), standard deviation, and Interquartile Range (IQR), and derive concrete numerical targets from that baseline rather than invented budgets. Owner: `40hax-sih39`.
- Minimal and `noauto` imports of an installed package do not launch Git solely to identify `pubrun`. Wheel and source-checkout cases report accurate or explicitly unknown (`None`) identity across nested repositories, inherited `GIT_*` variables, active `SubprocessSpy`, missing Git, Git timeout, and stale build metadata without polluting the source tree or parsing `.pubrun.toml` twice during boot mode resolution. Owner: `58qay-jod33`.
- Unchanged configuration snapshots (`config.resolved.json`) are not rewritten during background hardware refresh or finalization, while mid-run configuration changes update `config.resolved.json` accurately. Startup crash evidence, read-only ghost mode, concurrent readers, atomic replacement, deadlock-free lock ordering, and slow hardware finishing after `stop()` retain correct behavior. Explicit durability policy (`[core].artifact_durability`) is separated from atomic visibility (supporting `"finalize"` in-place `fsync` upgrade without silently weakening the `"fsync"` default), and total Git and hardware capture work is bounded with honest `"partial"`/`"timeout"` states without deferring source-state capture past user modifications. Owner: `94miv-yes23`.
- Post-change measurements compare against the `40hax-sih39` baseline with separate fixed startup and finalization costs plus absolute milliseconds and relative overhead for short and long workloads under default and opt-in durability policies. No unauthorized benchmark submission, GitHub Gist publication, or High-Performance Computing (HPC) scheduler job occurs. Documentation and specifications (`docs/performance.md`, `docs/configuration.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`) match the implemented behavior, and whole-Set regression checks pass. Owner: `59biw-got91`.

## Cross-IPD validation

- Baseline-to-implementation measurement contract: child `40hax-sih39` (baseline measurement) establishes the reproducible local breakdown measurement tool (`benchmarks/startup_breakdown.py`) and pre-change baseline numbers, and child `59biw-got91` (post-change comparison and docs sync) runs that exact tool after `58qay-jod33` and `94miv-yes23` land to produce an apples-to-apples before/after table without changing default durability.
- Import-identity and writer integration check: child `58qay-jod33` (build-stamped and deferred commit identity) verifies lazy `__commit__` resolution across wheel and checkout paths, child `94miv-yes23` (snapshot write coalescing, durability policy, and bounded capture) verifies startup, refresh, and finalization manifest and config write behavior including `run.library_commit` persistence, and child `59biw-got91` runs the full repository test suite (`pytest tests/ -v`) and benchmark conformance tests to verify both changes compose cleanly.
- Documentation, example, and hygiene check: child `59biw-got91` runs `pytest tests/ -v`, `pytest benchmarks/test_benchmarks.py benchmarks/test_share_safety.py -o addopts="" -v`, `python3 examples/verify_all.py`, and `python3 scripts/sanitize_paths.py --check --all` after `40hax-sih39`, `58qay-jod33`, and `94miv-yes23` are executed.

## Deferred / out of scope (with reason)

- Monotonic run, phase, and subprocess timing and workload-versus-overhead manifest fields belong to sibling Set `timing-acc` (orchestrator `94wex-xad16`, backlog item `87xik-fey67`). Set `startup-perf` coordinates with `timing-acc` by reading additive manifest timing fields when present and avoiding any second `manifest.json` write at finalization while remaining independently executable.
  - Carrier: 94wex-xad16
- Unrelated graduated backlog items (`81xor-yub15` dependency capture, `96hih-waw70` capture isolation, `75yof-zab97` file provenance, `66gir-rir63` reproducibility preflight) are out of scope for this Set.
  - Carrier: 81xor-yub15
- Runs-index performance optimization is out of scope for Set `startup-perf` per backlog item `45hih-caw11` (`Priority and dependencies`: this item concerns startup and artifact writes, not status indexing).
  - Carrier-Declined: explicitly excluded by backlog item 45hih-caw11 (no separate runs-index backlog item exists in this checkout).
- External benchmark submission, GitHub Gist creation, GitHub Issue posting, and HPC scheduler job submission (`benchmarks/submit_bench*.sh`, `pubrun bench --contribute`) are prohibited unless explicitly authorized by the maintainer.
  - Carrier-Declined: explicitly prohibited by backlog item 45hih-caw11 Acceptance Criterion 6 without explicit maintainer authorization.
- Multi-Operating-System (OS) and multi-Python Continuous Integration (CI) matrix execution (`ubuntu-latest`, `ubuntu-24.04`, `windows-latest`, `macos-latest` across Python 3.8 through 3.14 in `.github/workflows/ci.yml`) runs in GitHub Actions after local execution and is recorded as a required post-merge gate by child `59biw-got91`.
  - Carrier-Declined: executed automatically by GitHub Actions CI (.github/workflows/ci.yml) on pull request or push; unavailable in a single local Linux worktree.

## Scope check

- Over-scope: none. Every child plan maps directly to the startup overhead, commit identity, snapshot write coalescing, durability policy, capture budget, benchmarking, and documentation requirements of backlog item `45hih-caw11`.
- Under-scope: none. Every requirement and acceptance criterion in `45hih-caw11` is assigned to a named child plan (`40hax-sih39`, `58qay-jod33`, `94miv-yes23`, or `59biw-got91`).

## Required tests / validation

This orchestrator plan runs no tests directly. Whole-Set validation is performed by its child plans:

- Child `40hax-sih39` runs `pytest tests/test_startup_benchmark.py tests/test_bench_command.py -v`, `pytest benchmarks/test_benchmarks.py benchmarks/test_share_safety.py -o addopts="" -v`, and the pre-change baseline benchmark via `python benchmarks/startup_breakdown.py --passes 3 --iterations 15 --warmup 1`.
- Child `58qay-jod33` runs `pytest tests/test_commit_identity.py tests/test_import_modes.py tests/test_api.py tests/test_cli.py tests/test_tracker.py -v`.
- Child `94miv-yes23` runs `pytest tests/test_startup_overhead_writes.py tests/test_writer.py tests/test_config.py tests/test_tracker.py tests/test_capture_engines.py tests/test_hardware.py tests/test_edge_cases.py tests/test_manifest_schema.py -v` and `pytest tests/test_quality.py -k TestDoubleStop -v`.
- Child `59biw-got91` runs the post-change comparison benchmarks (`python3 benchmarks/startup_breakdown.py --passes 3 --iterations 15 --warmup 1 --durability-policies fsync,finalize,atomic,strict` and local non-publishing `python3 benchmarks/harness.py --passes 3 --iterations 15 --redacted-out <temp_path>` with cleanup), `pytest tests/ -v`, `pytest benchmarks/test_benchmarks.py benchmarks/test_share_safety.py -o addopts="" -v`, `python3 examples/verify_all.py`, and `python3 scripts/sanitize_paths.py --check --all`.

## Open questions

### OQ-01: Proposed configuration key names for durability policy and total capture budgets

- Blocking: no
- Status: resolved
- Owner: plan author (binding upon plan approval)
- Resolution or deferral rationale: Backlog item `45hih-caw11` notes that new configuration names are proposals rather than pre-approved contracts. Child `94miv-yes23` proposes `[core].artifact_durability` (`"fsync"` default, plus `"finalize"`, `"atomic"`, `"strict"`), `[capture.git].total_timeout` (default `5`), and `[capture.hardware].total_timeout` (default `10`). Keeping `"fsync"` as default preserves existing file-synchronization durability with zero silent weakening. Human approval of this Set confirms these key names before execution.

### OQ-02: Shared-filesystem measurement availability in local execution

- Blocking: no
- Status: resolved
- Owner: plan author (binding upon plan approval)
- Resolution or deferral rationale: Local developer machines and CI runners typically expose only local filesystems (such as `ext4` or `tmpfs`), whereas shared Network File System (NFS) or Lustre mounts live on HPC clusters where scheduler submission requires explicit authorization. Child `40hax-sih39` and child `59biw-got91` record detected filesystem types via `src/pubrun/capture/filesystem.py::get_filesystem`, document local-storage scope honestly, support an optional `--workdir` flag so the maintainer can run the exact same breakdown script on a shared filesystem without modifying code, and never submit scheduler jobs automatically.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition) (as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Path `.aw/records/plans/executed/20261121-startup-perf-01-40hax-sih39-startup-and-finalization-overhead-baseline-measurement.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Path `.aw/records/plans/executed/20261121-startup-perf-02-58qay-jod33-build-stamped-and-deferred-commit-identity-resolution.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Path `.aw/records/plans/executed/20261121-startup-perf-03-94miv-yes23-snapshot-write-coalescing-durability-policy-and-bounded-capt.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Path `.aw/records/plans/executed/20261121-startup-perf-04-59biw-got91-post-change-overhead-comparison-documentation-sync-and-whole.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This orchestrator plan coordinates Set `startup-perf` (`40hax-sih39`, `58qay-jod33`, `94miv-yes23`, `59biw-got91`) and executes no application code directly.

Execution contract:
1. Open questions: all open questions (`OQ-01`, `OQ-02`) are resolved for review and become binding upon human approval of this Set (`- Status: approved`).
2. Scope declaration: this orchestrator declares only its own plan file as `- Scope-Paths:` for lifecycle retirement; it executes no application code and adds no non-confirmation checklist items.
3. Honesty rule (HARD MUST): confirm child completion only by inspecting the executed child plan files on disk and running `aw ipd lint --phase post-transition`, pasting actual runner output and exit codes into each `V-*` `Observed evidence:` field; never claim a child reached `executed` without verifying its file state.
4. Commit and push discipline: retire this orchestrator via `aw commit` path-scoped to its moved plan file (or let the `aw` runner retire it); never use `git add -A`, `git add .`, or `git commit -a`; never push without explicit human instruction.
5. Lifecycle transition on completion: once all four child plans (`40hax-sih39`, `58qay-jod33`, `94miv-yes23`, `59biw-got91`) reach `executed` on disk, this orchestrator must reach `.aw/records/plans/executed/` with `- Status: executed` through `aw ipd finalize`. Under an `aw` runner, the runner automatically retires the orchestrator once every child is `executed` and coverage passes; in standalone execution, run `aw ipd finalize 69fob-yij22` directly. Never hand-roll a raw `git mv` to `.aw/records/plans/executed/`.
