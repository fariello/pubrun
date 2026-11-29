# IPD: Performance optimization set: startup, hot paths, bundle redaction, and CLI/TUI scaling

- Date: 2026-11-28
- Kind: orchestrator
- Concern: performance
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/packages.py, src/pubrun/core.py, src/pubrun/events.py, src/pubrun/capture/file_io.py, src/pubrun/capture/resources.py, src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, src/pubrun/_bench/harness.py, benchmarks/scaling_bench.py, src/pubrun/status.py, src/pubrun/reconcile/engine.py, src/pubrun/__main__.py, src/pubrun/tui/widgets/diff.py, src/pubrun/tui/widgets/sidebar.py, src/pubrun/tui/widgets/details.py, tests/test_package_resolution.py, tests/test_config.py, tests/test_file_registration.py, tests/test_bundle_redact.py, tests/test_bundle_share_safety.py, tests/test_status.py, tests/test_tui_widgets.py
- Item-Dependencies: executed:8uh9hj, executed:d30p1u, executed:6i97se
- Status: to-review
- Coverage: pass
- Coverage-Fingerprint: 23d7a5846c62571e756aaf45a0ae1e71181ff10ffd01cc4f6f2df19b08c6d2fa
- Coverage-Checked: 2026-11-29 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: chore
- Priority: high
- Set: a1128-perf
- Order: 0
- Highest E allocated: 03
- Author: Antigravity
- Id: 9ptewu

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-29 coverage pass (aw oc run): fingerprint 23d7a5846c62, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-28 /assess performance (Antigravity): assessed; proposed 9 changes across 3 child IPDs (8uh9hj, d30p1u, 6i97se).

## Goal

Eliminate the empirically measured performance bottlenecks across `pubrun` startup package indexing, runtime hot paths, bundle redaction and share-safety scanning, CLI run scanning and reconciliation, and TUI responsiveness while preserving all existing provenance, security, and redaction invariants.

```mermaid
flowchart LR
    C1["Order 01 (8uh9hj): Startup packages and runtime hot paths"]
    C2["Order 02 (d30p1u): Bundle redaction, share safety, and scaling bench"]
    C3["Order 03 (6i97se): CLI scan, reconcile, cold start, TUI, and whole-set check"]
    O0["Order 00 (9ptewu): Orchestrator retirement"]

    C1 --> C3
    C2 --> C3
    C1 --> O0
    C2 --> O0
    C3 --> O0
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD execution

- [ ] E-01 CONFIRM 8uh9hj REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `8uh9hj` (Order 01) has completed all startup package indexing and runtime hot-path optimizations, passed its tests and benchmarks, and moved to `.aw/records/plans/executed/`.
  - Execution state: pending

- [ ] E-02 CONFIRM d30p1u REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `d30p1u` (Order 02) has completed all bundle redaction, share-safety, and scaling benchmark additions, passed its tests and benchmarks, and moved to `.aw/records/plans/executed/`.
  - Execution state: pending

- [ ] E-03 CONFIRM 6i97se REACHED executed
  - Depends on: E-01, E-02
  - Expected outcome: Child IPD `6i97se` (Order 03) has completed all CLI cold-start, run scanning, reconciliation, TUI responsiveness fixes, and the whole-Set regression and scaling benchmark validation, and moved to `.aw/records/plans/executed/`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `8uh9hj` | `20261128-a1128-perf-01-8uh9hj-accelerate-startup-package-indexing-and-runtime-hot-paths.ipd.md` | Accelerates `packages._build_distribution_index` header parsing and lazy top-level extraction (PERF-01), optimizes `core._inactive_policy` ancestor caching (PERF-03), speeds up `EventStream.emit` strict JSON encoding and `file_io` config/stat hot paths (PERF-05), and consolidates Linux `ResourceWatcher` tree walks (PERF-07). | none |
| 02 | `d30p1u` | `20261128-a1128-perf-02-d30p1u-optimize-bundle-redaction-and-share-safety-scanning.ipd.md` | Precompiles and caches identity/token regexes on `IdentityContext`, refactors `bundle.redact._scrub_string` to single-split per string, accelerates `bundle.share_safety._scan_string_rules` and `_bench.harness._scrub_pii_substrings` (PERF-02), and adds a `bundle_redact_and_verify` scenario to `benchmarks/scaling_bench.py` (PERF-09). | none |
| 03 | `6i97se` | `20261128-a1128-perf-03-6i97se-reduce-cli-cold-start-run-scanning-reconciliation-and-tui-ov.ipd.md` | Makes `RunInfo` artifact sizes lazy and optimizes legacy Slurm env scanning in `status.py` (PERF-04), removes double manifest reads in `reconcile/engine.py` (PERF-04), slims CLI cold-start imports in `__main__.py` and `status.py` (PERF-06), removes synchronous per-run stats and UI-thread blocking in TUI widgets (PERF-08), and runs the whole-Set `pytest` and `scaling_bench.py --quick` cross-check. | `executed:8uh9hj`, `executed:d30p1u` |

## Completion criteria (the whole Set is done only when)

- Startup package indexing (`packages._build_distribution_index`), inactive `annotate()`/`phase()` (`core._inactive_policy`), `EventStream.emit`, `file_io` registration/open, and Linux `scope="tree"` resource polling all meet their measured speedup targets with full behavioral parity. Owner: `8uh9hj` (Order 01).
- Bundle manifest/text/events redaction (`bundle/redact.py`), share-safety scanning (`bundle/share_safety.py`), and benchmark result redaction (`_bench/harness.py`) eliminate per-string regex recompilation and repeated marker splitting, and `benchmarks/scaling_bench.py` exercises `bundle_redact_and_verify`. Owner: `d30p1u` (Order 02).
- `status.py::scan_runs`, `reconcile/engine.py::reconcile_runs`, CLI cold start (`__main__.py`), and TUI widgets (`diff.py`, `sidebar.py`, `details.py`) eliminate avoidable per-run stat syscalls, duplicate manifest parses, eager CLI imports, and UI-thread blocking, and the combined full test suite and scaling benchmark pass after all three children land. Owner: `6i97se` (Order 03).

## Cross-IPD validation

- Combined full-suite regression check (`pytest`) and combined scaling benchmark sweep (`python3 benchmarks/scaling_bench.py --quick`) verifying zero regressions across startup, hot paths, bundle redaction/share-safety, CLI scanning, reconciliation, and TUI after `8uh9hj` and `d30p1u` have executed: performed by `6i97se` (Order 03, V-05).

## Deferred / out of scope (with reason)

- **PERF-10 (Streaming two-pass bundle archive assembly in `src/pubrun/bundle/export.py::export_bundle`)**: Deferred (Remediation Risk: Medium-High, axis: `complexity` and `security`). Buffering redacted members in memory is bounded by `_DEFAULT_MAX_LOG_BYTES` (50 MiB) and `_DEFAULT_MAX_UNCOMPRESSED_BYTES` (256 MiB) and directly enforces the fail-closed guarantee that zero archive bytes are written if `check_bundle_members_share_safe` reports any finding.
  - Carrier-Declined: Medium-High complexity/security remediation risk; current bounded in-memory buffering preserves fail-closed share-safety guarantee.
- **PERF-11 (Persistent on-disk run-index cache for `src/pubrun/status.py::scan_runs`)**: Deferred (Remediation Risk: Medium-High, axis: `functionality` and `usability`). Maintaining a sidecar or SQLite index across shared HPC filesystems (NFS/Lustre with concurrent writers and out-of-band deletions) introduces cache staleness and lock-contention risks; evaluate only after PERF-04 lazy stats and fast scanning are measured on large HPC run directories.
  - Carrier-Declined: Medium-High functionality/usability remediation risk on shared HPC filesystems; defer until PERF-04 is measured.

## Scope check

- Over-scope: none. Each child touches strictly disjoint source files (`8uh9hj`: capture/core/events; `d30p1u`: bundle/_bench/benchmarks; `6i97se`: status/reconcile/__main__/tui).
- Under-scope: none. All 9 Low/Medium Remediation Risk findings from `.aw/workflow-artifacts/assess-performance/20261128-230700/findings.csv` are assigned across the three children; the 2 Medium-High Remediation Risk findings are documented in Deferred / out of scope.

## Required tests / validation

This orchestrator runs no tests directly. Individual subsystem unit tests and targeted benchmarks are executed by `8uh9hj` (Order 01), `d30p1u` (Order 02), and `6i97se` (Order 03); the whole-Set `pytest` and `python3 benchmarks/scaling_bench.py --quick` measurement after all children land is performed by `6i97se` (Order 03).

## Open questions

None.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Confirm `8uh9hj` resides in `.aw/records/plans/executed/` with `- Status: executed` and all V-items marked `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Confirm `d30p1u` resides in `.aw/records/plans/executed/` with `- Status: executed` and all V-items marked `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Confirm `6i97se` resides in `.aw/records/plans/executed/` with `- Status: executed` and all V-items marked `pass`, including pasted whole-Set `pytest` and `benchmarks/scaling_bench.py --quick` output.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution of this Set requires explicit human approval (`- Status: approved`) on the orchestrator and each child IPD, with all blocking open questions resolved. Scope fence: child edits should stay within each child's `- Scope-Paths:` (any out-of-scope edit or unmodified declared path must be justified at finalization via `--scope-reason` / `--scope-ack`). Hard-MUST honesty rule: paste the actual runner output for every test and validation check (never claim success you did not run). Execute `8uh9hj` and `d30p1u` first (disjoint Scope-Paths; safe in parallel), then `6i97se` (which performs whole-Set validation), committing each child path-scoped via `aw commit` and never pushing without explicit human instruction. Lifecycle transition: when run by a runner, the runner owns retiring this orchestrator via `aw ipd finalize` once all three children reach `executed`; when executed directly by an agent, run `aw ipd finalize` only after all three children reach `executed`. Never create git tags or releases.
