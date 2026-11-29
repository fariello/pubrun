# IPD: Harden edge cases and failure modes across pubrun

- Date: 2026-11-28
- Kind: orchestrator
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/, tests/, benchmarks/, scripts/
- Item-Dependencies: none
- Status: to-review
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: 6116946e0219fd1421a9614e137e9c57b885262c3feb6a74c9991badb13f6395
- Coverage-Checked: 2026-11-29 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 0
- Highest E allocated: 09
- Author: Antigravity
- Id: q0ncqb

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 coverage pass (aw oc run): fingerprint 6116946e0219, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (Low)): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-29 coverage pass (aw oc run): fingerprint 575ac7b58829, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 9 child plans (44 execution steps) addressing 70 edge-case findings across pubrun (3 findings deferred on Remediation Risk).

## Goal

This orchestrator coordinates nine subsystem-focused child plans in Set `a1128-edge` to harden verified input, collection, state, resource, time/ordering, external-failure, error-path, and numeric boundary defects across `pubrun`. Splitting the fixes into nine child plans keeps each execution pass focused on one subsystem (shared files such as `src/pubrun/tracker.py`, `src/pubrun/core.py`, and docs are isolated per worktree and merged sequentially by the runner), while child `386ej4` (Order 9) performs whole-Set regression and cross-platform type verification after all sibling plans reach `executed`.

```mermaid
flowchart TD
    C1[8g5pa9 Order 01: Lifecycle and Exec] --> C9[386ej4 Order 09: Bench, Sanitizer, Whole-Set Verify]
    C2[piuxhc Order 02: Redaction and File IO] --> C9
    C3[kvwplo Order 03: Console, Resources, Liveness] --> C9
    C4[7q60g8 Order 04: Reconcile and Roots] --> C9
    C5[nigkvw Order 05: CLI, Status, Reports] --> C9
    C6[wr3nlm Order 06: Portable Bundles] --> C9
    C7[av9iix Order 07: Diff and Render] --> C9
    C8[9y3v5i Order 08: TUI Dashboard] --> C9
    C9 --> DONE[q0ncqb Set Retired]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each child plan holds at most five `E-*` items and eight work `Scope-Paths`. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Confirm all child plans reached executed

- [ ] E-01 CONFIRM 8g5pa9 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `8g5pa9` is in `.aw/records/plans/executed/` with `Status: executed` and verified tests for lifecycle, signals, events, and exec wrapper edge cases.
  - Execution state: pending

- [ ] E-02 CONFIRM piuxhc REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `piuxhc` is in `.aw/records/plans/executed/` with `Status: executed` and verified tests for redaction, file provenance, directory fingerprinting, and environment mode edge cases.
  - Execution state: pending

- [ ] E-03 CONFIRM kvwplo REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `kvwplo` is in `.aw/records/plans/executed/` with `Status: executed` and verified tests for console, resource polling, liveness, hardware, and filesystem edge cases.
  - Execution state: pending

- [ ] E-04 CONFIRM 7q60g8 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `7q60g8` is in `.aw/records/plans/executed/` with `Status: executed` and verified tests for out-of-band reconciliation and run-root registry edge cases.
  - Execution state: pending

- [ ] E-05 CONFIRM nigkvw REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `nigkvw` is in `.aw/records/plans/executed/` with `Status: executed` and verified tests for CLI, status, reproducibility, diagnostics, and methods edge cases.
  - Execution state: pending

- [ ] E-06 CONFIRM wr3nlm REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `wr3nlm` is in `.aw/records/plans/executed/` with `Status: executed` and verified tests for portable bundle redaction, share-safety, archive verification, and RO-Crate edge cases.
  - Execution state: pending

- [ ] E-07 CONFIRM av9iix REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `av9iix` is in `.aw/records/plans/executed/` with `Status: executed` and verified tests for diff, regression analysis, and terminal render edge cases.
  - Execution state: pending

- [ ] E-08 CONFIRM 9y3v5i REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `9y3v5i` is in `.aw/records/plans/executed/` with `Status: executed` and verified tests for TUI markup, type safety, config preservation, and atomic archiving edge cases.
  - Execution state: pending

- [ ] E-09 CONFIRM 386ej4 REACHED executed
  - Depends on: E-01, E-02, E-03, E-04, E-05, E-06, E-07, E-08
  - Expected outcome: Child plan `386ej4` is in `.aw/records/plans/executed/` with `Status: executed`, including benchmark/sanitizer fixes and whole-Set verification across `pytest`, benchmark/intake suites, and multi-platform `mypy`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `8g5pa9` | `20261128-a1128-edge-01-8g5pa9-harden-runtime-lifecycle-signals-events-and-exec-wrapper-edg.ipd.md` | Hardens nested lethal signals, nested `Run.stop`, `EventStream.emit` recursion, reserved `reconciliation.json`, and `exec_wrapper` pipe-close deadlock and signal forwarding. | none |
| 02 | `piuxhc` | `20261128-a1128-edge-02-piuxhc-harden-capture-redaction-file-provenance-dir-fingerprint-and.ipd.md` | Hardens `bytes` argv and diagnostic/inline-code redaction, `ProvenanceFileProxy` chdir/bytes/output-close failures, NUL/FIFO handling, `dir_fingerprint` symlink TOCTOU, and `environment.mode` fail-closed validation. | none |
| 03 | `kvwplo` | `20261128-a1128-edge-03-kvwplo-harden-console-resource-polling-liveness-hardware-and-filesy.ipd.md` | Hardens `ConsoleInterceptor` idempotency and thread-local error logging, Linux tree CPU unreadable sentinel, macOS `LC_ALL=C`, `liveness` NaN/zombie/PID guards, and subprocess UTF-8 error handling. | none |
| 04 | `7q60g8` | `20261128-a1128-edge-04-7q60g8-harden-out-of-band-reconciliation-and-run-root-registry-edge.ipd.md` | Hardens reconciliation against finalized-manifest races and adapter serialization errors, Slurm `UnicodeDecodeError`/`DerivedExitCode`/requeue/`squeue` fallback, sidecar validation, local PID script checks, and `roots.register_root` path expansion. | none |
| 05 | `nigkvw` | `20261128-a1128-edge-05-nigkvw-harden-cli-status-reproducibility-diagnostics-and-methods-ed.ipd.md` | Hardens fail-closed reproducibility assessment on malformed `config.notices`, UTF-8 decoding and `RunInfo` string guards, Unicode `isdigit`, `methods` commit truncation, `show` direct path resolution, `--limit` ordering, broken pipes, FIFO checks, and JSON/JSONL schema guards. | none |
| 06 | `wr3nlm` | `20261128-a1128-edge-06-wr3nlm-harden-portable-bundle-redaction-share-safety-export-and-ro.ipd.md` | Hardens full PEM block redaction, strict `_is_safe_redacted_value` key allowlists, legacy dict `environment.variables`, tuple traversal, strict JSONL `\n` splitting, `verify_bundle` `zlib.error`/NUL/multi-member gzip checks, timestamp clamping, dangling symlinks, and RO-Crate names. | none |
| 07 | `av9iix` | `20261128-a1128-edge-07-av9iix-harden-diff-regression-analysis-and-terminal-render-edge-cas.ipd.md` | Hardens `_stream_git_patch` stderr deadlock, `diff` unhashable versions/bool timestamps/suppressed env vars, `regression` NUL/empty dir/hex case, and `render` terminal escape sanitization and negative `max_length`. | none |
| 08 | `9y3v5i` | `20261128-a1128-edge-08-9y3v5i-harden-tui-markup-type-safety-config-preservation-and-atomic.ipd.md` | Hardens Textual/Rich markup injection across `DataTable`, `Select`, `Label`, and error fallbacks, `RunDetailsView` and `RunsSidebar` type safety, `ConfigPanel` malformed TOML protection, and atomic symlink-safe zip archiving. | none |
| 09 | `386ej4` | `20261128-a1128-edge-09-386ej4-harden-benchmark-intake-path-sanitizer-and-run-whole-set-ver.ipd.md` | Hardens benchmark share-safety Unicode/container bypasses, symlinked home scrubbing, non-finite aggregation, `pull_submissions` encoding/retag/atomicity, `sanitize_paths` `-z`/fail-closed/UTF-8 handling, and runs whole-Set verification. | `executed:8g5pa9`, `executed:piuxhc`, `executed:kvwplo`, `executed:7q60g8`, `executed:nigkvw`, `executed:wr3nlm`, `executed:av9iix`, `executed:9y3v5i` |

## Completion criteria (the whole Set is done only when)

- All runtime lifecycle, signal, event, and `exec_wrapper` edge cases are fixed and verified by regression tests. Owner: `8g5pa9`.
- All capture redaction, file provenance, directory fingerprinting, and environment mode edge cases are fixed and verified by regression tests. Owner: `piuxhc`.
- All console, resource polling, liveness, hardware, and filesystem capture edge cases are fixed and verified by regression tests. Owner: `kvwplo`.
- All out-of-band reconciliation and run-root registry edge cases are fixed and verified by regression tests. Owner: `7q60g8`.
- All CLI, status, reproducibility, diagnostics, and methods edge cases are fixed and verified by regression tests. Owner: `nigkvw`.
- All portable bundle redaction, share-safety, archive verification, and RO-Crate edge cases are fixed and verified by regression tests. Owner: `wr3nlm`.
- All diff, regression analysis, and terminal render edge cases are fixed and verified by regression tests. Owner: `av9iix`.
- All TUI dashboard markup, type safety, config preservation, and archiving edge cases are fixed and verified by regression tests. Owner: `9y3v5i`.
- All benchmark share-safety/aggregation/intake and path-sanitizer edge cases are fixed, and the combined repository passes full `pytest`, benchmark/intake suites, and `mypy` across default, `win32`, and `darwin` platforms. Owner: `386ej4`.

## Cross-IPD validation

- Child `386ej4` executes the full repository test suite (`python -m pytest`, benchmark/intake suites) and cross-platform static type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) after children `8g5pa9`, `piuxhc`, `kvwplo`, `7q60g8`, `nigkvw`, `wr3nlm`, `av9iix`, and `9y3v5i` reach `executed`, confirming zero cross-subsystem regressions or type conflicts across the combined Set. Owner: `386ej4`.

## Deferred / out of scope (with reason)

- **EC-49 (Ghost Mode singleton replacement on subsequent `pubrun.start(output_dir=writable)`):** Remediation Risk `Medium-High` on `functionality`. `docs/architecture.md` specifies that Ghost Mode publishes `_active_run` safely for nested `start()` calls; replacing the active singleton inside a nested `tracked_run()` would break outer/inner `ref_count` pairing and `stop()` semantics without an explicit recovery contract.
  - Carrier-Declined: deferred in Set `a1128-edge` due to Medium-High functionality Remediation Risk; requires a separate recovery-contract design before changing Ghost Mode singleton semantics.
- **EC-50 (`LocalReconciliationAdapter` accepting candidates with blank/missing `hostname`):** Remediation Risk `Medium-High` on `functionality`. Existing contract tests in `tests/test_reconcile_local.py` explicitly require `LocalReconciliationAdapter.can_handle` to accept blank or `None` hostnames for legacy single-host runs; refusing them outright would break backward compatibility on local machines.
  - Carrier-Declined: deferred in Set `a1128-edge` due to Medium-High functionality Remediation Risk; preserving legacy single-host compatibility is required by existing contract tests.
- **EC-51 (Unbounded in-memory reads of `events.jsonl` and multi-run archives in `bundle/export.py`):** Remediation Risk `Medium-High` on `complexity` and `functionality`. Switching `export_bundle` from in-memory `members: Dict[str, bytes]` to streaming requires redesigning the five-pass fail-closed pre-write gate (`check_bundle_members_share_safe`), and imposing a hard truncation default on `events.jsonl` changes export completeness guarantees.
  - Carrier-Declined: deferred in Set `a1128-edge` due to Medium-High complexity and functionality Remediation Risk; streaming export requires a dedicated pre-write gate redesign.

## Scope check

- Over-scope: none. Every child item traces directly to a verified defect in current repository code at HEAD.
- Under-scope: none within the Remediation Risk threshold. The three Medium-High risk items are explicitly documented in `Deferred / out of scope (with reason)` and the run record.

## Required tests / validation

This orchestrator executes no code or tests directly. Child `386ej4` performs the whole-Set verification measurement (`python -m pytest`, benchmark and intake test suites, and `mypy` on default, `win32`, and `darwin` platforms) after all eight sibling child plans reach `executed`.

## Open questions

None. All 43 proposed edge-case fixes follow existing documented contracts in `docs/architecture.md` and `CONTRIBUTING.md`, and the three design-sensitive items are deferred with explicit Remediation Risk rationales.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Path of `8g5pa9` in `.aw/records/plans/executed/` with `Status: executed` and passing `V-*` results.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Path of `piuxhc` in `.aw/records/plans/executed/` with `Status: executed` and passing `V-*` results.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Path of `kvwplo` in `.aw/records/plans/executed/` with `Status: executed` and passing `V-*` results.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Path of `7q60g8` in `.aw/records/plans/executed/` with `Status: executed` and passing `V-*` results.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Path of `nigkvw` in `.aw/records/plans/executed/` with `Status: executed` and passing `V-*` results.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Path of `wr3nlm` in `.aw/records/plans/executed/` with `Status: executed` and passing `V-*` results.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: Path of `av9iix` in `.aw/records/plans/executed/` with `Status: executed` and passing `V-*` results.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: Path of `9y3v5i` in `.aw/records/plans/executed/` with `Status: executed` and passing `V-*` results.
  - Observed evidence:
  - Result: pending

- [ ] V-09 validates E-09
  - Required evidence: Path of `386ej4` in `.aw/records/plans/executed/` with `Status: executed` and passing whole-Set `pytest` and multi-platform `mypy` evidence.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing any plan in Set `a1128-edge`. This assessment does not approve or execute any plan. Once approved, each child plan executes in its isolated worktree and moves to `.aw/records/plans/executed/` only after all `E-*` and `V-*` items pass and `aw ipd lint` reports conforming. Once every child in `## Child IPDs, sequence, and dependencies` reaches `executed`, in a managed lane the runner retires this orchestrator automatically; if finalizing by hand outside a managed lane, run `aw ipd finalize`. Never push without explicit human instruction.
