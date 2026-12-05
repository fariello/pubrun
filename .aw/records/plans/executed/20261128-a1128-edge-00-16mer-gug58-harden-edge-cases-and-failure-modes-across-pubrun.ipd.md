---
id: 16mer-gug58
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/16mer-gug58.jsonl; use `aw show 16mer-gug58`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Harden edge cases and failure modes across pubrun

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

edge-cases

## Scope

Coordination of nine subsystem-focused child plans in Set `a1128-edge` (`23yug-gek29`, `50daq-yum47`, `25tut-jev33`, `87toy-yow49`, `86rav-dew58`, `51roj-mit87`, `66meb-him51`, `66jeq-rop67`, `56yej-vod44`). This orchestrator modifies no product code, tests, or documentation.

## Goal

This orchestrator coordinates nine subsystem-focused child Implementation Plan Documents (IPDs) in Set `a1128-edge` to harden verified input, collection, state, resource, time/ordering, external-failure, error-path, and numeric boundary defects across `pubrun`. Splitting the work into nine child plans keeps each execution pass focused on one subsystem while the runner isolates shared files (`src/pubrun/tracker.py`, `src/pubrun/core.py`, `tests/test_exec_runner.py`, and four `docs/*.md` files) in per-lane worktrees and merges them sequentially. Duplicate fixes already owned by sibling Sets (`a1128-bugs` and `a1128-compat`) are explicitly carried by those sibling plans, and child `56yej-vod44` (Order 09) performs whole-Set regression and three-platform `mypy` verification after all eight sibling children reach `executed`.

The diagram below shows how the eight parallel subsystem children feed into Order 09 whole-Set verification (`56yej-vod44`) and Order 00 orchestrator retirement (`16mer-gug58`):

```mermaid
flowchart TD
    C1["23yug-gek29 Order 01: Lifecycle and Exec"] --> C9["56yej-vod44 Order 09: Bench, Sanitizer, Whole-Set Verify"]
    C2["50daq-yum47 Order 02: Redaction and File I/O"] --> C9
    C3["25tut-jev33 Order 03: Console, Resources, Liveness"] --> C9
    C4["87toy-yow49 Order 04: Reconcile and Roots"] --> C9
    C5["86rav-dew58 Order 05: CLI, Status, Reports"] --> C9
    C6["51roj-mit87 Order 06: Portable Bundles"] --> C9
    C7["66meb-him51 Order 07: Diff and Render"] --> C9
    C8["66jeq-rop67 Order 08: TUI Dashboard"] --> C9
    C9 --> DONE["16mer-gug58 Order 00: Set Retired"]
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Confirm all child plans reached executed

- [ ] E-01 CONFIRM 23yug-gek29 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `23yug-gek29` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for runtime lifecycle, lethal signals, events, config, `exec_wrapper` invalid-dir/interrupt edge cases, and `docs/{api,functional_spec,configuration}.md` sync.
  - Execution state: pending

- [ ] E-02 CONFIRM 50daq-yum47 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `50daq-yum47` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for redaction, bounded invocation hashing, file provenance NUL/FIFO/close guards, directory fingerprinting, fail-closed environment mode, and `docs/{configuration,api,manifest}.md` sync.
  - Execution state: pending

- [ ] E-03 CONFIRM 25tut-jev33 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `25tut-jev33` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for console, resource polling, liveness, hardware, filesystem capture edge cases, and `docs/{configuration,manifest}.md` sync.
  - Execution state: pending

- [ ] E-04 CONFIRM 87toy-yow49 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `87toy-yow49` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for sidecar validation/normalization, Slurm UTF-8 decoding, run-root path expansion/rejection, and `docs/{manifest,hpc}.md` sync.
  - Execution state: pending

- [ ] E-05 CONFIRM 86rav-dew58 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `86rav-dew58` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for Command-Line Interface (CLI), status, reproducibility, diagnostics, hydration, `methods -n` validation, and `docs/{cli,functional_spec}.md` sync.
  - Execution state: pending

- [ ] E-06 CONFIRM 51roj-mit87 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `51roj-mit87` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for portable bundle share-safety allowlists, tuple/JSON Lines (JSONL) handling, archive verification, and Research Object Crate (RO-Crate) edge cases.
  - Execution state: pending

- [ ] E-07 CONFIRM 66meb-him51 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `66meb-him51` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for diff, regression analysis, and terminal render edge cases.
  - Execution state: pending

- [ ] E-08 CONFIRM 66jeq-rop67 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `66jeq-rop67` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for Textual User Interface (TUI) markup, type safety, config preservation, and atomic archiving edge cases.
  - Execution state: pending

- [ ] E-09 CONFIRM 56yej-vod44 REACHED executed
  - Depends on: E-01, E-02, E-03, E-04, E-05, E-06, E-07, E-08
  - Expected outcome: Child plan `56yej-vod44` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`, including benchmark/sanitizer fixes and whole-Set verification across `python -m pytest`, benchmark/intake suites, and three-platform `mypy`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `23yug-gek29` | `20261128-a1128-edge-01-23yug-gek29-harden-runtime-lifecycle-signals-events-and-exec-wrapper-edg.ipd.md` | Hardens lethal-signal finalization, `Run.stop` outcome escalation, whitespace-only `[core].output_dir`, `EventStream.emit` deep-nesting guard, reserved `reconciliation.json`, `run_exec` invalid-`output_dir` Ghost Mode, `exec_wrapper` interrupt classification after `MAX_SIGNALS_RECORDED`, and `docs/{api,functional_spec,configuration}.md` sync (`EC-05`/`EC-06a` carried by `36gib-den99`). | none |
| 02 | `50daq-yum47` | `20261128-a1128-edge-02-50daq-yum47-harden-capture-redaction-file-provenance-dir-fingerprint-and.ipd.md` | Hardens diagnostic/argv redaction, bounded script/input hashing in `invocation.py`, null-byte (`NUL`) and First-In First-Out (FIFO) guards plus failed output-close recording in `file_io.py`/`core.py`, `dir_fingerprint` symlink/bound guards, fail-closed `environment.mode`, and `docs/{configuration,api,manifest}.md` sync (`EC-03`/`EC-11` carried by `76joj-xun68`; `EC-04` chdir/`EC-19` carried by `67bev-pux26`). | none |
| 03 | `25tut-jev33` | `20261128-a1128-edge-03-25tut-jev33-harden-console-resource-polling-liveness-hardware-and-filesy.ipd.md` | Hardens `ConsoleInterceptor` idempotency, thread-local error guard, and non-table `[console]` handling, Linux tree Central Processing Unit (CPU) unreadable sentinel, `liveness` Linux zombie/Not-a-Number (NaN)/Process Identifier (PID) guards, hardware/macOS `mount` UTF-8 replacement decoding, and `docs/{configuration,manifest}.md` sync (`EC-17` carried by `20sik-maj10`; trailing `\r` flush carried by `67bev-pux26`). | none |
| 04 | `87toy-yow49` | `20261128-a1128-edge-04-87toy-yow49-harden-out-of-band-reconciliation-and-run-root-registry-edge.ipd.md` | Hardens sidecar `confidence`/`detail` validation and `evidence` normalization, Slurm UTF-8 replacement decoding, `roots.register_root`/`remove_root` path expansion and blank/non-UTF-8 refusal, and `docs/{manifest,hpc}.md` sync (`EC-23`/`EC-25` `squeue`/`EC-26` engine/`EC-27` carried by `38poh-hub60`; `DerivedExitCode`/requeue/`EC-28` declined). | none |
| 05 | `86rav-dew58` | `20261128-a1128-edge-05-86rav-dew58-harden-cli-status-reproducibility-diagnostics-and-methods-ed.ipd.md` | Hardens fail-closed reproducibility assessment on malformed `config.notices`, UTF-8 decoding and `RunInfo` string guards, Unicode `isdigit`, direct path resolution, `--limit` ordering, broken pipes, `methods -n` validation, `rerun`/hydration/JSONL guards, and `docs/{cli,functional_spec}.md` sync (`EC-33`/`EC-36` carried by `30duh-qaz42`). | none |
| 06 | `51roj-mit87` | `20261128-a1128-edge-06-51roj-mit87-harden-portable-bundle-redaction-share-safety-export-and-ro.ipd.md` | Hardens strict `_is_safe_redacted_value` key allowlists, legacy dict `environment.variables`, tuple traversal, strict JSONL `\n` splitting, `verify_bundle` `zlib.error`/`NUL`/multi-member gzip checks, timestamp clamping, dangling symlinks, and RO-Crate names (`EC-43` PEM redaction carried by `76joj-xun68`). | none |
| 07 | `66meb-him51` | `20261128-a1128-edge-07-66meb-him51-harden-diff-regression-analysis-and-terminal-render-edge-cas.ipd.md` | Hardens `diff` unhashable versions, boolean/non-finite timestamps, and suppressed environment variables, `regression` `NUL`/empty-dir/hex case handling, and `render` terminal escape sanitization, unhashable `_tag`, and malformed buckets (`EC-49b` and `EC-57` partial carried by `28pox-fod77`). | none |
| 08 | `66jeq-rop67` | `20261128-a1128-edge-08-66jeq-rop67-harden-tui-markup-type-safety-config-preservation-and-atomic.ipd.md` | Hardens Textual/Rich markup injection across `DataTable`, `Select`, `Label`, and error fallbacks, `RunDetailsView` and `RunsSidebar` type safety, `ConfigPanel` malformed Tom's Obvious, Minimal Language (TOML) protection, and atomic symlink-safe zip archiving. | none |
| 09 | `56yej-vod44` | `20261128-a1128-edge-09-56yej-vod44-harden-benchmark-intake-path-sanitizer-and-run-whole-set-ver.ipd.md` | Hardens benchmark share-safety Unicode/container bypasses, symlinked home scrubbing, non-finite aggregation, `pull_submissions` encoding/retag/atomicity, `sanitize_paths` `-z`/fail-closed/UTF-8 handling, and runs whole-Set verification. | `executed:23yug-gek29`, `executed:50daq-yum47`, `executed:25tut-jev33`, `executed:87toy-yow49`, `executed:86rav-dew58`, `executed:51roj-mit87`, `executed:66meb-him51`, `executed:66jeq-rop67` |

## Completion criteria (the whole Set is done only when)

- All scoped runtime lifecycle, lethal signal, event, config, `exec_wrapper`, and doc-sync edge cases are fixed and verified by regression tests. Owner: `23yug-gek29`.
- All scoped capture redaction, bounded invocation hashing, file provenance, directory fingerprinting, environment mode, and doc-sync edge cases are fixed and verified by regression tests. Owner: `50daq-yum47`.
- All scoped console, resource polling, liveness, hardware, filesystem capture, and doc-sync edge cases are fixed and verified by regression tests. Owner: `25tut-jev33`.
- All scoped reconciliation sidecar/Slurm UTF-8, run-root registry, and doc-sync edge cases are fixed and verified by regression tests. Owner: `87toy-yow49`.
- All scoped CLI, status, reproducibility, diagnostics, hydration, `methods -n`, and doc-sync edge cases are fixed and verified by regression tests. Owner: `86rav-dew58`.
- All scoped portable bundle redaction, share-safety, archive verification, and RO-Crate edge cases are fixed and verified by regression tests. Owner: `51roj-mit87`.
- All scoped diff, regression analysis, and terminal render edge cases are fixed and verified by regression tests. Owner: `66meb-him51`.
- All scoped TUI dashboard markup, type safety, config preservation, and archiving edge cases are fixed and verified by regression tests. Owner: `66jeq-rop67`.
- All benchmark share-safety, aggregation, intake, and path-sanitizer edge cases are fixed, and the combined repository passes `python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, and `mypy` across default, `win32`, and `darwin` platforms. Owner: `56yej-vod44`.

## Cross-IPD validation

- Across the nine reviewed child plans (54 total `E-*` items across 80 unique paths), seven files are shared across lanes (`src/pubrun/tracker.py`, `src/pubrun/core.py`, `tests/test_exec_runner.py`, `docs/api.md`, `docs/functional_spec.md`, `docs/configuration.md`, and `docs/manifest.md`) and are merged sequentially through isolated worktrees by the runner.
- Child `56yej-vod44` executes `python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, and three-platform static type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) after children `23yug-gek29`, `50daq-yum47`, `25tut-jev33`, `87toy-yow49`, `86rav-dew58`, `51roj-mit87`, `66meb-him51`, and `66jeq-rop67` reach `executed`, confirming zero cross-subsystem regressions or type conflicts across the combined Set. Owner: `56yej-vod44`.

## Deferred / out of scope (with reason)

- **EC-49 (Ghost Mode singleton replacement on subsequent `pubrun.start(output_dir=writable)`):** Remediation Risk `Medium-High` on `functionality`. `docs/architecture.md` specifies that Ghost Mode publishes `_active_run` safely for nested `start()` calls; replacing the active singleton inside a nested `tracked_run()` would break outer/inner `ref_count` pairing and `stop()` semantics without an explicit recovery contract.
  - Carrier-Declined: deferred in Set `a1128-edge` due to Medium-High functionality Remediation Risk; requires a separate recovery-contract design before changing Ghost Mode singleton semantics.
- **EC-50 (`LocalReconciliationAdapter` accepting candidates with blank/missing `hostname`):** Remediation Risk `Medium-High` on `functionality`. Existing contract tests in `tests/test_reconcile_local.py` explicitly require `LocalReconciliationAdapter.can_handle` to accept blank or `None` hostnames for legacy single-host runs; refusing them outright would break backward compatibility on local machines.
  - Carrier-Declined: deferred in Set `a1128-edge` due to Medium-High functionality Remediation Risk; preserving legacy single-host compatibility is required by existing contract tests.
- **EC-51 (Unbounded in-memory reads of `events.jsonl` and multi-run archives in `src/pubrun/bundle/export.py`):** Remediation Risk `Medium-High` on `complexity` and `functionality`. Switching `export_bundle` from in-memory `members: Dict[str, bytes]` to streaming requires redesigning the five-pass fail-closed pre-write gate (`src/pubrun/bundle/export.py::check_bundle_members_share_safe`), and imposing a hard truncation default on `events.jsonl` changes export completeness guarantees.
  - Carrier-Declined: deferred in Set `a1128-edge` due to Medium-High complexity and functionality Remediation Risk; streaming export requires a dedicated pre-write gate redesign.

## Scope check

- Over-scope: none. Every child item traces directly to a verified defect in current repository code, and duplicate items already owned by sibling Sets (`36gib-den99`, `76joj-xun68`, `67bev-pux26`, `38poh-hub60`, `30duh-qaz42`, `28pox-fod77`, `20sik-maj10`) have been cleanly deduplicated with explicit `- Carrier:` pointers in the respective child plans.
- Under-scope: none within the Remediation Risk threshold. The three Medium-High risk Set-level items (`EC-49`, `EC-50`, `EC-51`) are documented in `## Deferred / out of scope (with reason)` with `- Carrier-Declined:` rationales, and documentation updates (`docs/{api,cli,configuration,functional_spec,hpc,manifest}.md`) are owned by the five child plans that change documented edge behavior.

## Required tests / validation

This orchestrator executes no code or tests directly. Child `56yej-vod44` performs the whole-Set verification measurement (`python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, and `mypy` on default, `win32`, and `darwin` platforms) after all eight sibling child plans reach `executed`.

## Open questions

None. All scoped fixes across the nine reviewed child plans follow existing documented contracts in `docs/architecture.md` and `CONTRIBUTING.md`, overlapping fixes are explicitly carried by sibling plans, and the three design-sensitive Set-level items (`EC-49`, `EC-50`, `EC-51`) are deferred with explicit Remediation Risk rationales.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Paste `ls .aw/records/plans/executed/*23yug-gek29*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `ls .aw/records/plans/executed/*50daq-yum47*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `ls .aw/records/plans/executed/*25tut-jev33*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `ls .aw/records/plans/executed/*87toy-yow49*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste `ls .aw/records/plans/executed/*86rav-dew58*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Paste `ls .aw/records/plans/executed/*51roj-mit87*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: Paste `ls .aw/records/plans/executed/*66meb-him51*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: Paste `ls .aw/records/plans/executed/*66jeq-rop67*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-09 validates E-09
  - Required evidence: Paste `ls .aw/records/plans/executed/*56yej-vod44*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, passing `aw ipd lint --phase post-transition` output on that executed plan, and the pasted whole-Set `python -m pytest`, benchmark/intake suite, and three-platform `mypy` exit-0 results recorded in `56yej-vod44`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this orchestrator and its nine child plans):
1. **Open questions and approval:** All open questions are resolved (zero open questions). No child plan may execute until explicit human approval is recorded (`aw ipd set approved a1128-edge --by-human`).
2. **Scope fence and execution order:** `- Scope-Paths:` declares only this orchestrator file (`.aw/records/plans/pending/20261128-a1128-edge-00-16mer-gug58-harden-edge-cases-and-failure-modes-across-pubrun.ipd.md`); this Order-00 orchestrator modifies no product code, tests, or documentation. Children `23yug-gek29` through `66jeq-rop67` execute in isolated worktrees and merge sequentially through the merge-and-revalidate gate before `56yej-vod44` runs whole-Set verification. Any scope delta at manual finalization requires `--scope-reason` or `--scope-ack`; stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Validation honesty (hard requirement):** When finalized manually outside a runner, every `V-*` `Observed evidence:` field must paste actual command output from this workspace confirming each child plan reached `executed` and passed `aw ipd lint --phase post-transition`; never claim checks passed without running them.
4. **Path-scoped commits and push policy:** Any manual lifecycle commit must use `aw commit` scoped strictly to this plan's files (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle transition:** Under `aw oc run` or `aw agy run`, once every child in `## Child IPDs, sequence, and dependencies` reaches `executed`, the runner owns retiring `16mer-gug58` to `.aw/records/plans/executed/`. When finalized manually outside a runner, run `aw ipd lint --phase pre-transition` and then `aw ipd finalize 16mer-gug58` only after every `E-*` item is `performed` and every `V-*` item is `pass`.
