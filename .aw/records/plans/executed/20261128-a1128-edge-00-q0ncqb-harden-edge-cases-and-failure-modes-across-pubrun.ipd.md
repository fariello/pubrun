# IPD: Harden edge cases and failure modes across pubrun

- Date: 2026-11-28
- Kind: orchestrator
- Concern: edge-cases
- Scope: Coordination of nine subsystem-focused child plans in Set `a1128-edge` (`8g5pa9`, `piuxhc`, `kvwplo`, `7q60g8`, `nigkvw`, `wr3nlm`, `av9iix`, `9y3v5i`, `386ej4`). This orchestrator modifies no product code, tests, or documentation.
- Scope-Paths: .aw/records/plans/pending/20261128-a1128-edge-00-q0ncqb-harden-edge-cases-and-failure-modes-across-pubrun.ipd.md
- Item-Dependencies: executed:8g5pa9, executed:piuxhc, executed:kvwplo, executed:7q60g8, executed:nigkvw, executed:wr3nlm, executed:av9iix, executed:9y3v5i, executed:386ej4
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: c0a46d790f51e08bc95819df7e4c00de09f331d526f4735cb0762e09c4dca232
- Coverage-Checked: 2026-11-30 by host-default
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 0
- Highest E allocated: 09
- Author: Antigravity
- Id: q0ncqb

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set a1128-edge reached executed, so the runner (run run-20261130T045423Z-3023925) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: 8g5pa9, piuxhc, kvwplo, 7q60g8, nigkvw, wr3nlm, av9iix, 9y3v5i, 386ej4.
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-30 /plan-review (Antigravity (Gemini 4 Neon)): APPROVE WITH REVISIONS APPLIED; PR-201..PR-204
- 2026-11-30 coverage pass (aw agy run): fingerprint c0a46d790f51, model by host-default
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 coverage pass (aw oc run): fingerprint 6116946e0219, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (Low)): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-29 coverage pass (aw oc run): fingerprint 575ac7b58829, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 9 child plans (44 execution steps) addressing 70 edge-case findings across pubrun (3 findings deferred on Remediation Risk).

## Goal

This orchestrator coordinates nine subsystem-focused child Implementation Plan Documents (IPDs) in Set `a1128-edge` to harden verified input, collection, state, resource, time/ordering, external-failure, error-path, and numeric boundary defects across `pubrun`. Splitting the work into nine child plans keeps each execution pass focused on one subsystem while the runner isolates shared files (`src/pubrun/tracker.py`, `src/pubrun/core.py`, `tests/test_exec_runner.py`, and four `docs/*.md` files) in per-lane worktrees and merges them sequentially. Duplicate fixes already owned by sibling Sets (`a1128-bugs` and `a1128-compat`) are explicitly carried by those sibling plans, and child `386ej4` (Order 09) performs whole-Set regression and three-platform `mypy` verification after all eight sibling children reach `executed`.

The diagram below shows how the eight parallel subsystem children feed into Order 09 whole-Set verification (`386ej4`) and Order 00 orchestrator retirement (`q0ncqb`):

```mermaid
flowchart TD
    C1["8g5pa9 Order 01: Lifecycle and Exec"] --> C9["386ej4 Order 09: Bench, Sanitizer, Whole-Set Verify"]
    C2["piuxhc Order 02: Redaction and File I/O"] --> C9
    C3["kvwplo Order 03: Console, Resources, Liveness"] --> C9
    C4["7q60g8 Order 04: Reconcile and Roots"] --> C9
    C5["nigkvw Order 05: CLI, Status, Reports"] --> C9
    C6["wr3nlm Order 06: Portable Bundles"] --> C9
    C7["av9iix Order 07: Diff and Render"] --> C9
    C8["9y3v5i Order 08: TUI Dashboard"] --> C9
    C9 --> DONE["q0ncqb Order 00: Set Retired"]
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Confirm all child plans reached executed

- [ ] E-01 CONFIRM 8g5pa9 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `8g5pa9` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for runtime lifecycle, lethal signals, events, config, `exec_wrapper` invalid-dir/interrupt edge cases, and `docs/{api,functional_spec,configuration}.md` sync.
  - Execution state: pending

- [ ] E-02 CONFIRM piuxhc REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `piuxhc` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for redaction, bounded invocation hashing, file provenance NUL/FIFO/close guards, directory fingerprinting, fail-closed environment mode, and `docs/{configuration,api,manifest}.md` sync.
  - Execution state: pending

- [ ] E-03 CONFIRM kvwplo REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `kvwplo` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for console, resource polling, liveness, hardware, filesystem capture edge cases, and `docs/{configuration,manifest}.md` sync.
  - Execution state: pending

- [ ] E-04 CONFIRM 7q60g8 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `7q60g8` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for sidecar validation/normalization, Slurm UTF-8 decoding, run-root path expansion/rejection, and `docs/{manifest,hpc}.md` sync.
  - Execution state: pending

- [ ] E-05 CONFIRM nigkvw REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `nigkvw` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for Command-Line Interface (CLI), status, reproducibility, diagnostics, hydration, `methods -n` validation, and `docs/{cli,functional_spec}.md` sync.
  - Execution state: pending

- [ ] E-06 CONFIRM wr3nlm REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `wr3nlm` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for portable bundle share-safety allowlists, tuple/JSON Lines (JSONL) handling, archive verification, and Research Object Crate (RO-Crate) edge cases.
  - Execution state: pending

- [ ] E-07 CONFIRM av9iix REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `av9iix` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for diff, regression analysis, and terminal render edge cases.
  - Execution state: pending

- [ ] E-08 CONFIRM 9y3v5i REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `9y3v5i` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass` for Textual User Interface (TUI) markup, type safety, config preservation, and atomic archiving edge cases.
  - Execution state: pending

- [ ] E-09 CONFIRM 386ej4 REACHED executed
  - Depends on: E-01, E-02, E-03, E-04, E-05, E-06, E-07, E-08
  - Expected outcome: Child plan `386ej4` is in `.aw/records/plans/executed/` with `Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`, including benchmark/sanitizer fixes and whole-Set verification across `python -m pytest`, benchmark/intake suites, and three-platform `mypy`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `8g5pa9` | `20261128-a1128-edge-01-8g5pa9-harden-runtime-lifecycle-signals-events-and-exec-wrapper-edg.ipd.md` | Hardens lethal-signal finalization, `Run.stop` outcome escalation, whitespace-only `[core].output_dir`, `EventStream.emit` deep-nesting guard, reserved `reconciliation.json`, `run_exec` invalid-`output_dir` Ghost Mode, `exec_wrapper` interrupt classification after `MAX_SIGNALS_RECORDED`, and `docs/{api,functional_spec,configuration}.md` sync (`EC-05`/`EC-06a` carried by `4bmoz0`). | none |
| 02 | `piuxhc` | `20261128-a1128-edge-02-piuxhc-harden-capture-redaction-file-provenance-dir-fingerprint-and.ipd.md` | Hardens diagnostic/argv redaction, bounded script/input hashing in `invocation.py`, null-byte (`NUL`) and First-In First-Out (FIFO) guards plus failed output-close recording in `file_io.py`/`core.py`, `dir_fingerprint` symlink/bound guards, fail-closed `environment.mode`, and `docs/{configuration,api,manifest}.md` sync (`EC-03`/`EC-11` carried by `gjtlc8`; `EC-04` chdir/`EC-19` carried by `ohej4n`). | none |
| 03 | `kvwplo` | `20261128-a1128-edge-03-kvwplo-harden-console-resource-polling-liveness-hardware-and-filesy.ipd.md` | Hardens `ConsoleInterceptor` idempotency, thread-local error guard, and non-table `[console]` handling, Linux tree Central Processing Unit (CPU) unreadable sentinel, `liveness` Linux zombie/Not-a-Number (NaN)/Process Identifier (PID) guards, hardware/macOS `mount` UTF-8 replacement decoding, and `docs/{configuration,manifest}.md` sync (`EC-17` carried by `mcm1er`; trailing `\r` flush carried by `ohej4n`). | none |
| 04 | `7q60g8` | `20261128-a1128-edge-04-7q60g8-harden-out-of-band-reconciliation-and-run-root-registry-edge.ipd.md` | Hardens sidecar `confidence`/`detail` validation and `evidence` normalization, Slurm UTF-8 replacement decoding, `roots.register_root`/`remove_root` path expansion and blank/non-UTF-8 refusal, and `docs/{manifest,hpc}.md` sync (`EC-23`/`EC-25` `squeue`/`EC-26` engine/`EC-27` carried by `hm25wu`; `DerivedExitCode`/requeue/`EC-28` declined). | none |
| 05 | `nigkvw` | `20261128-a1128-edge-05-nigkvw-harden-cli-status-reproducibility-diagnostics-and-methods-ed.ipd.md` | Hardens fail-closed reproducibility assessment on malformed `config.notices`, UTF-8 decoding and `RunInfo` string guards, Unicode `isdigit`, direct path resolution, `--limit` ordering, broken pipes, `methods -n` validation, `rerun`/hydration/JSONL guards, and `docs/{cli,functional_spec}.md` sync (`EC-33`/`EC-36` carried by `jgjmr4`). | none |
| 06 | `wr3nlm` | `20261128-a1128-edge-06-wr3nlm-harden-portable-bundle-redaction-share-safety-export-and-ro.ipd.md` | Hardens strict `_is_safe_redacted_value` key allowlists, legacy dict `environment.variables`, tuple traversal, strict JSONL `\n` splitting, `verify_bundle` `zlib.error`/`NUL`/multi-member gzip checks, timestamp clamping, dangling symlinks, and RO-Crate names (`EC-43` PEM redaction carried by `gjtlc8`). | none |
| 07 | `av9iix` | `20261128-a1128-edge-07-av9iix-harden-diff-regression-analysis-and-terminal-render-edge-cas.ipd.md` | Hardens `diff` unhashable versions, boolean/non-finite timestamps, and suppressed environment variables, `regression` `NUL`/empty-dir/hex case handling, and `render` terminal escape sanitization, unhashable `_tag`, and malformed buckets (`EC-49b` and `EC-57` partial carried by `d4fpad`). | none |
| 08 | `9y3v5i` | `20261128-a1128-edge-08-9y3v5i-harden-tui-markup-type-safety-config-preservation-and-atomic.ipd.md` | Hardens Textual/Rich markup injection across `DataTable`, `Select`, `Label`, and error fallbacks, `RunDetailsView` and `RunsSidebar` type safety, `ConfigPanel` malformed Tom's Obvious, Minimal Language (TOML) protection, and atomic symlink-safe zip archiving. | none |
| 09 | `386ej4` | `20261128-a1128-edge-09-386ej4-harden-benchmark-intake-path-sanitizer-and-run-whole-set-ver.ipd.md` | Hardens benchmark share-safety Unicode/container bypasses, symlinked home scrubbing, non-finite aggregation, `pull_submissions` encoding/retag/atomicity, `sanitize_paths` `-z`/fail-closed/UTF-8 handling, and runs whole-Set verification. | `executed:8g5pa9`, `executed:piuxhc`, `executed:kvwplo`, `executed:7q60g8`, `executed:nigkvw`, `executed:wr3nlm`, `executed:av9iix`, `executed:9y3v5i` |

## Completion criteria (the whole Set is done only when)

- All scoped runtime lifecycle, lethal signal, event, config, `exec_wrapper`, and doc-sync edge cases are fixed and verified by regression tests. Owner: `8g5pa9`.
- All scoped capture redaction, bounded invocation hashing, file provenance, directory fingerprinting, environment mode, and doc-sync edge cases are fixed and verified by regression tests. Owner: `piuxhc`.
- All scoped console, resource polling, liveness, hardware, filesystem capture, and doc-sync edge cases are fixed and verified by regression tests. Owner: `kvwplo`.
- All scoped reconciliation sidecar/Slurm UTF-8, run-root registry, and doc-sync edge cases are fixed and verified by regression tests. Owner: `7q60g8`.
- All scoped CLI, status, reproducibility, diagnostics, hydration, `methods -n`, and doc-sync edge cases are fixed and verified by regression tests. Owner: `nigkvw`.
- All scoped portable bundle redaction, share-safety, archive verification, and RO-Crate edge cases are fixed and verified by regression tests. Owner: `wr3nlm`.
- All scoped diff, regression analysis, and terminal render edge cases are fixed and verified by regression tests. Owner: `av9iix`.
- All scoped TUI dashboard markup, type safety, config preservation, and archiving edge cases are fixed and verified by regression tests. Owner: `9y3v5i`.
- All benchmark share-safety, aggregation, intake, and path-sanitizer edge cases are fixed, and the combined repository passes `python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, and `mypy` across default, `win32`, and `darwin` platforms. Owner: `386ej4`.

## Cross-IPD validation

- Across the nine reviewed child plans (54 total `E-*` items across 80 unique paths), seven files are shared across lanes (`src/pubrun/tracker.py`, `src/pubrun/core.py`, `tests/test_exec_runner.py`, `docs/api.md`, `docs/functional_spec.md`, `docs/configuration.md`, and `docs/manifest.md`) and are merged sequentially through isolated worktrees by the runner.
- Child `386ej4` executes `python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, and three-platform static type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) after children `8g5pa9`, `piuxhc`, `kvwplo`, `7q60g8`, `nigkvw`, `wr3nlm`, `av9iix`, and `9y3v5i` reach `executed`, confirming zero cross-subsystem regressions or type conflicts across the combined Set. Owner: `386ej4`.

## Deferred / out of scope (with reason)

- **EC-49 (Ghost Mode singleton replacement on subsequent `pubrun.start(output_dir=writable)`):** Remediation Risk `Medium-High` on `functionality`. `docs/architecture.md` specifies that Ghost Mode publishes `_active_run` safely for nested `start()` calls; replacing the active singleton inside a nested `tracked_run()` would break outer/inner `ref_count` pairing and `stop()` semantics without an explicit recovery contract.
  - Carrier-Declined: deferred in Set `a1128-edge` due to Medium-High functionality Remediation Risk; requires a separate recovery-contract design before changing Ghost Mode singleton semantics.
- **EC-50 (`LocalReconciliationAdapter` accepting candidates with blank/missing `hostname`):** Remediation Risk `Medium-High` on `functionality`. Existing contract tests in `tests/test_reconcile_local.py` explicitly require `LocalReconciliationAdapter.can_handle` to accept blank or `None` hostnames for legacy single-host runs; refusing them outright would break backward compatibility on local machines.
  - Carrier-Declined: deferred in Set `a1128-edge` due to Medium-High functionality Remediation Risk; preserving legacy single-host compatibility is required by existing contract tests.
- **EC-51 (Unbounded in-memory reads of `events.jsonl` and multi-run archives in `src/pubrun/bundle/export.py`):** Remediation Risk `Medium-High` on `complexity` and `functionality`. Switching `export_bundle` from in-memory `members: Dict[str, bytes]` to streaming requires redesigning the five-pass fail-closed pre-write gate (`src/pubrun/bundle/export.py::check_bundle_members_share_safe`), and imposing a hard truncation default on `events.jsonl` changes export completeness guarantees.
  - Carrier-Declined: deferred in Set `a1128-edge` due to Medium-High complexity and functionality Remediation Risk; streaming export requires a dedicated pre-write gate redesign.

## Scope check

- Over-scope: none. Every child item traces directly to a verified defect in current repository code, and duplicate items already owned by sibling Sets (`4bmoz0`, `gjtlc8`, `ohej4n`, `hm25wu`, `jgjmr4`, `d4fpad`, `mcm1er`) have been cleanly deduplicated with explicit `- Carrier:` pointers in the respective child plans.
- Under-scope: none within the Remediation Risk threshold. The three Medium-High risk Set-level items (`EC-49`, `EC-50`, `EC-51`) are documented in `## Deferred / out of scope (with reason)` with `- Carrier-Declined:` rationales, and documentation updates (`docs/{api,cli,configuration,functional_spec,hpc,manifest}.md`) are owned by the five child plans that change documented edge behavior.

## Required tests / validation

This orchestrator executes no code or tests directly. Child `386ej4` performs the whole-Set verification measurement (`python -m pytest`, `python -m pytest .github/scripts/ benchmarks/test_share_safety.py benchmarks/test_pull_submissions.py benchmarks/test_benchmarks.py`, and `mypy` on default, `win32`, and `darwin` platforms) after all eight sibling child plans reach `executed`.

## Open questions

None. All scoped fixes across the nine reviewed child plans follow existing documented contracts in `docs/architecture.md` and `CONTRIBUTING.md`, overlapping fixes are explicitly carried by sibling plans, and the three design-sensitive Set-level items (`EC-49`, `EC-50`, `EC-51`) are deferred with explicit Remediation Risk rationales.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Paste `ls .aw/records/plans/executed/*8g5pa9*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `ls .aw/records/plans/executed/*piuxhc*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `ls .aw/records/plans/executed/*kvwplo*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `ls .aw/records/plans/executed/*7q60g8*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste `ls .aw/records/plans/executed/*nigkvw*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Paste `ls .aw/records/plans/executed/*wr3nlm*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: Paste `ls .aw/records/plans/executed/*av9iix*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: Paste `ls .aw/records/plans/executed/*9y3v5i*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, and passing `aw ipd lint --phase post-transition` output on that executed plan.
  - Observed evidence:
  - Result: pending

- [ ] V-09 validates E-09
  - Required evidence: Paste `ls .aw/records/plans/executed/*386ej4*`, the `- Status: executed` line confirming all `E-*` items `performed` and all `V-*` items `pass`, passing `aw ipd lint --phase post-transition` output on that executed plan, and the pasted whole-Set `python -m pytest`, benchmark/intake suite, and three-platform `mypy` exit-0 results recorded in `386ej4`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this orchestrator and its nine child plans):
1. **Open questions and approval:** All open questions are resolved (zero open questions). No child plan may execute until explicit human approval is recorded (`aw ipd set approved a1128-edge --by-human`).
2. **Scope fence and execution order:** `- Scope-Paths:` declares only this orchestrator file (`.aw/records/plans/pending/20261128-a1128-edge-00-q0ncqb-harden-edge-cases-and-failure-modes-across-pubrun.ipd.md`); this Order-00 orchestrator modifies no product code, tests, or documentation. Children `8g5pa9` through `9y3v5i` execute in isolated worktrees and merge sequentially through the merge-and-revalidate gate before `386ej4` runs whole-Set verification. Any scope delta at manual finalization requires `--scope-reason` or `--scope-ack`; stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Validation honesty (hard requirement):** When finalized manually outside a runner, every `V-*` `Observed evidence:` field must paste actual command output from this workspace confirming each child plan reached `executed` and passed `aw ipd lint --phase post-transition`; never claim checks passed without running them.
4. **Path-scoped commits and push policy:** Any manual lifecycle commit must use `aw commit` scoped strictly to this plan's files (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle transition:** Under `aw oc run` or `aw agy run`, once every child in `## Child IPDs, sequence, and dependencies` reaches `executed`, the runner owns retiring `q0ncqb` to `.aw/records/plans/executed/`. When finalized manually outside a runner, run `aw ipd lint --phase pre-transition` and then `aw ipd finalize q0ncqb` only after every `E-*` item is `performed` and every `V-*` item is `pass`.
