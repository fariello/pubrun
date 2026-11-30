# IPD: Performance optimization set: startup, hot paths, bundle redaction, and CLI/TUI scaling

- Date: 2026-11-28
- Kind: orchestrator
- Concern: performance
- Scope: whole project (pubrun); coordinates child IPDs 8uh9hj, d30p1u, and 6i97se with zero direct code edits
- Scope-Paths: .aw/records/plans/pending/20261128-a1128-perf-00-9ptewu-performance-optimization-set-startup-hot-paths-bundle-redact.ipd.md
- Item-Dependencies: executed:8uh9hj, executed:d30p1u, executed:6i97se
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: 0407c9cdf30910ec9fb80ca9230233fbb3c9696cb8ea32e9d25904640ab36dc3
- Coverage-Checked: 2026-11-30 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: chore
- Priority: high
- Set: a1128-perf
- Order: 0
- Highest E allocated: 03
- Author: Antigravity
- Id: 9ptewu

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set a1128-perf reached executed, so the runner (run run-20261130T045423Z-3023925) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: 8uh9hj, d30p1u, 6i97se.
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-30 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-003..PR-007
- 2026-11-30 coverage pass (aw oc run): fingerprint 0407c9cdf309, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-30 coverage fail (aw oc run): fingerprint 6a9e8c06ae38, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-29 coverage pass (aw oc run): fingerprint 23d7a5846c62, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-28 /assess performance (Antigravity): assessed; proposed 9 changes across 3 child IPDs (8uh9hj, d30p1u, 6i97se).

## Goal

Coordinate three child Implementation Plan Documents (IPDs) that eliminate measured performance bottlenecks across `pubrun` startup package indexing, runtime hot paths, bundle redaction and share-safety scanning, command-line interface (CLI) run scanning, reconciliation, CLI cold start, and terminal user interface (TUI) responsiveness. Every child preserves existing provenance, security, redaction, and configuration invariants.

```mermaid
flowchart LR
    C1["Order 01 (8uh9hj): Startup packages and runtime hot paths"]
    C2["Order 02 (d30p1u): Bundle redaction, share safety, and scaling benchmark"]
    C3["Order 03 (6i97se): CLI scan, reconcile, cold start, TUI, and whole-Set check"]
    O0["Order 00 (9ptewu): Orchestrator retirement"]

    C1 --> C3
    C2 --> C3
    C1 --> O0
    C2 --> O0
    C3 --> O0
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD execution

- [ ] E-01 CONFIRM 8uh9hj REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `8uh9hj` (Order 01) has completed all startup package indexing and runtime hot-path optimizations (PERF-01, PERF-03, PERF-05, PERF-07), passed its unit tests, type checks, and same-session benchmark checks, and moved to `.aw/records/plans/executed/`.
  - Execution state: pending

- [ ] E-02 CONFIRM d30p1u REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `d30p1u` (Order 02) has completed all bundle redaction, share-safety, benchmark redaction, scaling benchmark scenario and `--only` flag, smoke test, and documentation updates (PERF-02, PERF-09), passed its tests, type checks, and digest-verified benchmark checks, and moved to `.aw/records/plans/executed/`.
  - Execution state: pending

- [ ] E-03 CONFIRM 6i97se REACHED executed
  - Depends on: E-01, E-02
  - Expected outcome: Child IPD `6i97se` (Order 03) has completed all CLI cold-start, run scanning, reconciliation, and TUI responsiveness fixes (PERF-04, PERF-06, PERF-08) plus the whole-Set regression, type-check, and scaling benchmark validation, and moved to `.aw/records/plans/executed/`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `8uh9hj` | `20261128-a1128-perf-01-8uh9hj-accelerate-startup-package-indexing-and-runtime-hot-paths.ipd.md` | Accelerates `src/pubrun/capture/packages.py::_build_distribution_index` with header-only `METADATA` parsing and lazy top-level extraction (PERF-01), replaces the `pathlib` walk in `src/pubrun/core.py::_inactive_policy` with a string and `os.stat` probe (PERF-03), adds a guarded strict-JSON fast path in `src/pubrun/events.py::EventStream.emit` plus per-run resolved config caching and non-symlink `os.lstat` reuse in `src/pubrun/capture/file_io.py` (PERF-05), and consolidates Linux `src/pubrun/capture/resources.py::ResourceWatcher` tree polling to one child-PID walk per sample (PERF-07). | none |
| 02 | `d30p1u` | `20261128-a1128-perf-02-d30p1u-optimize-bundle-redaction-and-share-safety-scanning.ipd.md` | Caches precompiled identity matchers on `src/pubrun/bundle/share_safety.py::IdentityContext` and uses union regexes in `src/pubrun/bundle/share_safety.py::_matches_identity_needles` while keeping the per-rule token loop in `_scan_string_rules`, speeds up `src/pubrun/bundle/redact.py::_scrub_string` with a no-marker fast path, exact skip guards, and cached per-needle tuples while keeping each step marker-safe on its own, compiles needle regexes once per call in `src/pubrun/_bench/harness.py::_scrub_pii_substrings` (PERF-02), and adds the `bundle_redact_and_verify` scenario and `--only` flag to `benchmarks/scaling_bench.py`, updating `tests/test_compatibility.py` and `benchmarks/README.md` (PERF-09). | none |
| 03 | `6i97se` | `20261128-a1128-perf-03-6i97se-reduce-cli-cold-start-run-scanning-reconciliation-and-tui-ov.ipd.md` | Makes `RunInfo` artifact sizes lazy and adds `RunInfo.has_manifest` in `src/pubrun/status.py` (PERF-04, deferring `_extract_legacy_slurm_env`), eliminates duplicate manifest reads in `src/pubrun/reconcile/engine.py::reconcile_runs` (PERF-04), removes eager imports and version lookups from CLI startup via `src/pubrun/_status_labels.py`, `src/pubrun/status.py`, and `src/pubrun/__main__.py` (PERF-06), removes per-run disk checks in `src/pubrun/tui/widgets/diff.py`, debounces search in `src/pubrun/tui/widgets/sidebar.py`, and moves live probing in `src/pubrun/tui/widgets/details.py` to a thread worker (PERF-08), then runs whole-Set validation (randomized `pytest`, benchmark and compatibility suites, three-platform `mypy`, and `benchmarks/scaling_bench.py --quick`). | `executed:8uh9hj`, `executed:d30p1u` |

## Completion criteria (the whole Set is done only when)

- Startup package indexing (`src/pubrun/capture/packages.py::_build_distribution_index`), inactive policy checks (`src/pubrun/core.py::_inactive_policy` via `annotate()` and `phase()`), `src/pubrun/events.py::EventStream.emit`, `src/pubrun/capture/file_io.py` config resolution and non-symlink `os.lstat` reuse (`register_input`, `hash_file_checked`, `sample_hash_file_checked`, `_inspect_local_target`), and single-walk Linux `scope="tree"` resource polling (`src/pubrun/capture/resources.py::ResourceWatcher`) all meet their child verification criteria and behavioral parity checks. Owner: `8uh9hj` (Order 01).
- Bundle redaction (`src/pubrun/bundle/redact.py::_scrub_string`), share-safety identity matching (`src/pubrun/bundle/share_safety.py::_matches_identity_needles` via `IdentityContext`), and benchmark result redaction (`src/pubrun/_bench/harness.py::_scrub_pii_substrings`) eliminate per-string regex recompilation and avoidable marker scans with byte-identical outputs, `counts`, and findings, and `benchmarks/scaling_bench.py` adds `bundle_redact_and_verify` and `--only` with updated smoke tests (`tests/test_compatibility.py`) and docs (`benchmarks/README.md`). Owner: `d30p1u` (Order 02).
- `src/pubrun/status.py::scan_runs`, `src/pubrun/reconcile/engine.py::reconcile_runs`, CLI cold start (`src/pubrun/__main__.py`, `src/pubrun/status.py`, and new `src/pubrun/_status_labels.py`), and TUI widgets (`src/pubrun/tui/widgets/diff.py`, `sidebar.py`, `details.py`) eliminate avoidable per-run `stat` calls, duplicate manifest parses, eager CLI imports, per-keystroke tree rebuilds, and UI-thread blocking, and the combined whole-Set validation passes after all three children land. Owner: `6i97se` (Order 03).

## Cross-IPD validation

- Combined whole-Set validation after `8uh9hj` and `d30p1u` have reached `executed` and all `6i97se` implementation items are performed: `python3 -m pytest tests/ -p randomly`, `python3 -m pytest benchmarks/test_*.py tests/test_compatibility.py -p randomly`, three-platform static type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`), and `python3 benchmarks/scaling_bench.py --quick` (covering `run_scan_lookup` and the new `bundle_redact_and_verify` row), plus recording that the post-push 3-OS by Python 3.8 to 3.14 continuous integration (CI) matrix check (`AGENTS.md` Matrix-validation discipline) remains outstanding until a maintainer pushes. Owned and performed by `6i97se` (Order 03, E-05 and V-05).

## Deferred / out of scope (with reason)

- **PERF-10 (Streaming two-pass bundle archive assembly in `src/pubrun/bundle/export.py::export_bundle`)**: Deferred (Remediation Risk: Medium-High, axes: `complexity` and `security`). Per-log reads in `export_bundle` are bounded by `_DEFAULT_MAX_LOG_BYTES` (50 MiB, with `include_logs=False` by default; `_DEFAULT_MAX_UNCOMPRESSED_BYTES` at 256 MiB is the archive verification bound in `src/pubrun/bundle/export.py::verify_bundle`), and buffering redacted members in memory directly enforces the fail-closed guarantee that zero archive bytes are written if `src/pubrun/bundle/share_safety.py::check_bundle_members_share_safe` reports any finding.
  - Carrier-Declined: Medium-High complexity/security remediation risk; current bounded in-memory buffering preserves the fail-closed share-safety guarantee.
- **PERF-11 (Persistent on-disk run-index cache for `src/pubrun/status.py::scan_runs`)**: Deferred (Remediation Risk: Medium-High, axes: `functionality` and `usability`). Maintaining a sidecar or SQLite index across shared high-performance computing (HPC) filesystems (such as Network File System (NFS) or Lustre with concurrent writers and out-of-band deletions) introduces cache staleness and lock-contention risks; evaluate only after PERF-04 lazy stats are measured on large HPC run directories.
  - Carrier-Declined: Medium-High functionality/usability remediation risk on shared HPC filesystems; defer until PERF-04 is measured.

## Scope check

- Over-scope: none. This orchestrator edits no production or test files directly; its `- Scope-Paths:` lists only this orchestrator plan file. Across the three children, all 30 declared `- Scope-Paths:` are strictly disjoint (`8uh9hj`: 11 files in capture/core/events/tests; `d30p1u`: 9 files in bundle/_bench/benchmarks/tests; `6i97se`: 10 files in status/reconcile/__main__/tui/tests; zero overlaps). Each child documents its own sibling-plan overlaps outside Set `a1128-perf`.
- Under-scope: none. All 9 Low/Medium Remediation Risk findings (`PERF-01` through `PERF-09`) are tracked in the child IPDs' `## Findings` tables (`8uh9hj`: PERF-01, PERF-03, PERF-05, PERF-07; `d30p1u`: PERF-02, PERF-09; `6i97se`: PERF-04, PERF-06, PERF-08), and the 2 Medium-High Remediation Risk findings (`PERF-10`, `PERF-11`) are documented above in `## Deferred / out of scope (with reason)`. Sub-items dropped or deferred during child reviews (the combined token regex in `_scan_string_rules` in `d30p1u` E-01, and `_extract_legacy_slurm_env` plus `_classify` try-and-open rewrites in `6i97se` Deferred) are recorded in those child plans with empirical measurements and carriers.

## Required tests / validation

This orchestrator runs no tests directly. Individual subsystem unit tests, type checks, and targeted benchmarks are executed by `8uh9hj` (Order 01), `d30p1u` (Order 02), and `6i97se` (Order 03). Whole-Set validation (`python3 -m pytest tests/ -p randomly`, `python3 -m pytest benchmarks/test_*.py tests/test_compatibility.py -p randomly`, `mypy`, `mypy --platform win32`, `mypy --platform darwin`, and `python3 benchmarks/scaling_bench.py --quick`) after all children land is performed by `6i97se` (Order 03, E-05 and V-05), which also records the post-push 3-OS by Python 3.8 to 3.14 CI matrix check as outstanding until a maintainer pushes.

## Open questions

None.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste verification confirming `8uh9hj` resides in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items marked `pass` (and passing `aw ipd lint --phase post-transition`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste verification confirming `d30p1u` resides in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items marked `pass` (and passing `aw ipd lint --phase post-transition`).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste verification confirming `6i97se` resides in `.aw/records/plans/executed/` with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items marked `pass` (and passing `aw ipd lint --phase post-transition`), including pasted whole-Set `pytest tests/ -p randomly`, `pytest benchmarks/test_*.py tests/test_compatibility.py -p randomly`, three-platform `mypy`, and `benchmarks/scaling_bench.py --quick` output plus the outstanding CI matrix note in `6i97se` V-05.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves `- Status: approved` on this orchestrator and each child IPD):

1. **Open questions gate:** All open questions are resolved (there are none on this orchestrator or on children `8uh9hj`, `d30p1u`, and `6i97se`). Execute `8uh9hj` and `d30p1u` first (disjoint `- Scope-Paths:`; safe in parallel), then `6i97se` (`- Item-Dependencies: executed:8uh9hj, executed:d30p1u`), which performs whole-Set validation.
2. **Scope fence:** This orchestrator modifies no production or test code; its declared `- Scope-Paths:` contains only this orchestrator plan file. Each child's edits stay within its own `- Scope-Paths:` (any out-of-scope edit or unmodified declared path must be justified at finalization via `--scope-reason` / `--scope-ack`).
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field; never claim a child executed or tests passed without verifying the artifacts and outputs.
4. **Path-scoped commits:** Commit each child path-scoped via `aw commit <child-id6> -- <paths>`, and commit orchestrator retirement path-scoped via `aw ipd finalize`. Never use `git add -A`, never push without an explicit human instruction, and never create git tags or releases.
5. **Lifecycle transition:** When run by a runner, the runner owns retiring this orchestrator via `aw ipd finalize` once all three children (`8uh9hj`, `d30p1u`, `6i97se`) reach `executed`; when executed directly by an agent outside a managed runner, run `aw ipd finalize 9ptewu` only after all three children reach `executed` and `V-01..V-03` are verified.
