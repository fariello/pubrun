---
id: 20web-xix93
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/20web-xix93.jsonl; use `aw show 20web-xix93`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Fix verified correctness bugs across pubrun subsystems

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

bugs

## Scope

whole project (pubrun)

## Goal

Coordinate eight right-sized child Implementation Plan Documents (IPDs) with disjoint source modules that fix 53 active empirically verified correctness defects (`BUG-01` through `BUG-52`, excluding deferred `BUG-35b` and counting `BUG-46a`/`BUG-46b` separately) across `pubrun` (core bootstrap/lifecycle, capture engines, redaction and bundle share-safety, out-of-band reconciliation, `pubrun exec`, Command-Line Interface (CLI) and report diagnostics, analysis and benchmark harness, and Textual User Interface (TUI)) with behavioral regression tests and whole-Set verification. (`BUG-35b` was deferred from `36gib-den99` to `20sik-maj10` in Set `a1128-compat`, and `BUG-53` was deferred; see `## Deferred / out of scope (with reason)`.)

This orchestrator performs no implementation work itself. The runner retires it once all eight child IPDs reach `executed`.

```mermaid
flowchart TD
    C1["01 69qas-zes57: Core bootstrap, finalization, config, writer"] --> C8
    C2["02 67bev-pux26: Capture file_io, signals, console, resources, liveness"] --> C8
    C3["03 76joj-xun68: Redaction, subprocess bytes, bundle share-safety"] --> C8
    C4["04 38poh-hub60: Out-of-band reconciliation engine, sidecar, Slurm"] --> C6["06 30duh-qaz42: CLI selector, report diagnostics, hydration, methods"]
    C5["05 36gib-den99: pubrun exec signals, pipe cleanup, spawn"] --> C8
    C6 --> C8
    C7["07 28pox-fod77: Analysis diff/regression/render, benchmark harness"] --> C8
    C8["08 54ves-jes61: TUI markup/prune/refresh + whole-Set pytest & 3-platform mypy"] --> O["00 20web-xix93: Retired once all eight children are executed"]
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm all eight child IPDs reach `executed`

- [ ] E-01 CONFIRM 69qas-zes57 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `69qas-zes57` (Order 01) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-01` through `BUG-08`.
  - Execution state: pending

- [ ] E-02 CONFIRM 67bev-pux26 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `67bev-pux26` (Order 02) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-09` through `BUG-16`.
  - Execution state: pending

- [ ] E-03 CONFIRM 76joj-xun68 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `76joj-xun68` (Order 03) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-17` through `BUG-24`.
  - Execution state: pending

- [ ] E-04 CONFIRM 38poh-hub60 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `38poh-hub60` (Order 04) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-25` through `BUG-30`.
  - Execution state: pending

- [ ] E-05 CONFIRM 36gib-den99 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `36gib-den99` (Order 05) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-31` through `BUG-35a` (`BUG-35b` is deferred to `20sik-maj10`).
  - Execution state: pending

- [ ] E-06 CONFIRM 30duh-qaz42 REACHED executed
  - Depends on: E-04
  - Expected outcome: Child plan `30duh-qaz42` (Order 06) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-36` through `BUG-41`.
  - Execution state: pending

- [ ] E-07 CONFIRM 28pox-fod77 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `28pox-fod77` (Order 07) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-42` through `BUG-46b`.
  - Execution state: pending

- [ ] E-08 CONFIRM 54ves-jes61 REACHED executed
  - Depends on: E-01, E-02, E-03, E-04, E-05, E-06, E-07
  - Expected outcome: Child plan `54ves-jes61` (Order 08) moves to `.aw/records/plans/executed/` with `Status: executed`, verified TUI fixes for `BUG-47` through `BUG-52`, and passing whole-Set `python -m pytest` plus three-platform `mypy` evidence.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `69qas-zes57` | `.aw/records/plans/pending/20261128-a1128-bugs-01-69qas-zes57-fix-core-bootstrap-finalization-config-and-writer-bugs.ipd.md` | Fixes core bootstrap frame filter, spec-probe mode selection, finalization barrier, `annotate`/`phase` active checks, `paused()` subprocess wrappers, atomic writer/methods cleanup, migration rollback, and roots boolean parsing (`BUG-01`..`BUG-08`). | none |
| 02 | `67bev-pux26` | `.aw/records/plans/pending/20261128-a1128-bugs-02-67bev-pux26-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md` | Fixes `chdir`-safe file Input/Output (I/O) provenance, C-level signal handler preservation, thread-scoped `finalization_lock`, `stdout=None` console crashes, `verify_digest` budget accounting, macOS `LC_ALL=C` Central Processing Unit (CPU) polling, final `\r` flush, and Windows `wmic` quoting (`BUG-09`..`BUG-16`). | none |
| 03 | `76joj-xun68` | `.aw/records/plans/pending/20261128-a1128-bugs-03-76joj-xun68-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md` | Fixes Privacy-Enhanced Mail (PEM) private key block redaction/detection, case-insensitive bundle member routing, empty-password Uniform Resource Identifier (URI) credentials, subprocess `bytes` decoding and `max_tracked_commands` validation, `sk-` regex order, inline code redaction, hashed env var gate, dict key collisions, and `git.remote_url` schema integrity, plus `docs/manifest.md` sync (`BUG-17`..`BUG-24`). | none |
| 04 | `38poh-hub60` | `.aw/records/plans/pending/20261128-a1128-bugs-04-38poh-hub60-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md` | Fixes stale-lock and time-of-check to time-of-use (TOCTOU) finalized-manifest skip, non-JavaScript Object Notation (JSON) `evidence` `TypeError` isolation, `exec` manifest script extraction, Slurm `squeue` fallback skip, Slurm env var hygiene, sidecar `adapter`/`reason` validation, and registry lock race, plus `docs/hpc.md` and `docs/functional_spec.md` sync (`BUG-25`..`BUG-30`). | none |
| 05 | `36gib-den99` | `.aw/records/plans/pending/20261128-a1128-bugs-05-36gib-den99-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md` | Fixes lingering-grandchild `BufferedReader.close()` hang, dropped teletypewriter (TTY) buffered `SIGINT`, signal-handler `proc.poll()` reaping out from under `wait4`, orphan `run_dir` on spawn failure, and `SIGHUP` exit code `129`, plus `docs/manifest.md` sync (`BUG-31`..`BUG-35a`; `BUG-35b` deferred to `20sik-maj10`). | none |
| 06 | `30duh-qaz42` | `.aw/records/plans/pending/20261128-a1128-bugs-06-30duh-qaz42-fix-cli-selector-report-diagnostics-hydration-and-methods-bu.ipd.md` | Fixes current working directory (CWD) `.pubrun.lock` parent fallback, per-sample `tree_cpu_percent` retention, reconciled run crash diagnosis, `exec` manifest hydration preserving suppressed `python`/`packages`, `"unavailable"` commit truncation, and `--color` override over `NO_COLOR` (`BUG-36`..`BUG-41`). | `executed:38poh-hub60` |
| 07 | `28pox-fod77` | `.aw/records/plans/pending/20261128-a1128-bugs-07-28pox-fod77-fix-analysis-diff-regression-render-and-benchmark-harness-bu.ipd.md` | Fixes benchmark Pass 0 `file_read.py` baseline contamination, `HOME="/"` redaction corruption, hashed `*_PATH` splitting in diff, directory `total_size_bytes` diffing, `_render_table` `wrap=True`, and `_stream_git_patch` unread `stderr` pipe deadlock (`BUG-42`..`BUG-46b`). | none |
| 08 | `54ves-jes61` | `.aw/records/plans/pending/20261128-a1128-bugs-08-54ves-jes61-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md` | Fixes TUI Rich/Textual markup crashes and stripped labels, destructive bulk-prune/delete TOCTOU and non-atomic archive safety, `exec` rerun command prefix, malformed config/metric guards, live refresh cross-tab sync, `events.jsonl` symlink/size guard (`BUG-47`..`BUG-52`), and executes whole-Set `pytest` + 3-platform `mypy` validation. | `executed:69qas-zes57`, `executed:67bev-pux26`, `executed:76joj-xun68`, `executed:38poh-hub60`, `executed:36gib-den99`, `executed:30duh-qaz42`, `executed:28pox-fod77` |

## Completion criteria (the whole Set is done only when)

- Core bootstrap, finalization barrier, `annotate`/`phase` active-run handling, `paused()` subprocess wrappers, atomic writer cleanup, migration rollback, and roots boolean parsing pass targeted regression tests. Owner: `69qas-zes57`
- Capture engines pass regression tests for `chdir`-safe file provenance, C-level signal preservation, thread-scoped `finalization_lock`, `stdout=None` safety, `verify_digest` budget accounting, macOS `LC_ALL=C`, final `\r` flushing, and Windows `wmic` quote parsing. Owner: `67bev-pux26`
- Redaction and bundle share-safety pass regression tests for multiline PEM private keys, case-insensitive bundle member routing, empty-password URIs, subprocess `bytes` decoding and `max_tracked_commands`, `sk-` regex order, inline code redaction, hashed env var rejection, dict key collisions, and `git.remote_url` under custom `sensitive_keys_regex`. Owner: `76joj-xun68`
- Out-of-band reconciliation passes regression tests for stale-lock/TOCTOU finalized skipping, `TypeError` isolation, `exec` basename extraction, Slurm `squeue` fallback, Slurm env hygiene, sidecar `adapter`/`reason` validation, and registry thread safety. Owner: `38poh-hub60`
- `pubrun exec` passes regression tests for non-blocking pipe teardown with lingering grandchildren, buffered TTY `SIGINT` delivery, non-reaping signal forwarding, orphan `run_dir` cleanup on spawn failure, and `SIGHUP` `129` mapping (`BUG-31`..`BUG-35a`; `BUG-35b` is owned by `20sik-maj10`). Owner: `36gib-den99`
- CLI and report modules pass regression tests for nonexistent selector isolation, per-sample `tree_cpu_percent` retention, reconciled crash diagnosis, `exec` manifest hydration without clobbering suppressed `python`/`packages`, `"unavailable"` git commit rendering, and `--color` precedence over `NO_COLOR`. Owner: `30duh-qaz42`
- Analysis and benchmark harness pass regression tests for clean Pass 0 baselines, `HOME="/"` redaction safety, hashed `*_PATH` scalar diffing, directory `total_size_bytes` diffing, `_render_table` `wrap=True`, and non-deadlocking `git diff` stderr handling. Owner: `28pox-fod77`
- TUI widgets pass regression tests for markup safety, confirmed-only bulk prune/delete and atomic archive safety, `exec` rerun commands, malformed config/metric handling, live-run completion cross-tab sync, and `events.jsonl` symlink/size guards, and the full repository test suite (`python -m pytest`) plus three-platform static type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) pass with zero regressions. Owner: `54ves-jes61`

## Cross-IPD validation

- Sidecar contract alignment between `src/pubrun/reconcile/sidecar.py::load_reconciliation` (modified by `38poh-hub60`) and `src/pubrun/report/crash_diag.py::diagnose_run` (modified by `30duh-qaz42`) is validated when `30duh-qaz42` runs its reconciled crash-diagnosis tests after `38poh-hub60` reaches `executed`. Owner: `30duh-qaz42`.
- Hydration alignment between `src/pubrun/report/utils.py::hydrate_manifest_with_report` (modified by `30duh-qaz42`) and `src/pubrun/bundle/export.py::export_bundle` (which calls `hydrate_manifest_with_report`) is validated by the full `python -m pytest` suite run in `54ves-jes61`. Owner: `54ves-jes61`.
- Whole-Set integration across all eight children (disjoint `src/` modules; `docs/manifest.md` is updated by both `76joj-xun68` and `36gib-den99` in isolated worktrees and merged sequentially; full `python -m pytest` and three-platform `mypy`) is validated in `54ves-jes61` (Order 08) after children `69qas-zes57` through `28pox-fod77` reach `executed`. Owner: `54ves-jes61`.
- Cross-Set pending plan overlaps, for reference (handled solely by each child's own overlap rule when it runs):
  - Owner `30duh-qaz42` (its sibling overlap rule for E-03): `58pox-xop41` (Set `a1128-usecase`) and `53yep-dov19` (Set `a1128-func`) also teach `src/pubrun/report/crash_diag.py::diagnose_run` to read `reconciliation.json`.
  - Owner `54ves-jes61` (its E-02 `BUG-49`): `85bad-mux86` E-03 (Set `a1128-usecase`) and `72bop-ruw96` (Set `a1128-func`) also fix `_build_rerun_command` for `exec_wrapper` locks.
  - Owner `67bev-pux26` (`BUG-14`, `BUG-16`): `20sik-maj10` (Set `a1128-compat`) also edits `src/pubrun/capture/resources.py` (`LC_ALL=C`) and `src/pubrun/capture/liveness.py` (Windows process-image check).

## Deferred / out of scope (with reason)

- `BUG-35b` (Windows executable-extension list `PATHEXT` resolution of path-qualified commands in `src/pubrun/exec_wrapper/identity.py::resolve_executable`): Removed from `36gib-den99` during review and carried by plan `20sik-maj10` (Set `a1128-compat`, E-02), which implements an explicit `PATHEXT` mechanism across Python 3.8 through 3.14.
  - Carrier: 20sik-maj10
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-compat-02-20sik-maj10-fix-windows-and-macos-capture-liveness-and-exec-resolution.ipd.md
- `BUG-53` (TUI blocking synchronous I/O worker-thread refactor in `src/pubrun/tui/widgets/actions.py`, `src/pubrun/tui/widgets/details.py`, and `src/pubrun/tui/widgets/resources.py`): Deferred with Remediation Risk **Medium-High** on **Complexity** and **Functionality**. Rewriting synchronous event handlers across those three Textual widget modules into `@work(thread=True)` background workers with cancellation/stale-selection tokens and `call_from_thread` marshaling adds concurrency complexity and risks widget lifecycle/test-harness flakiness across Textual versions. The safe, low-risk part (rejecting symlinked `events.jsonl` and bounding reads in `src/pubrun/tui/widgets/resources.py`) is included immediately in `54ves-jes61` as `BUG-52`.
  - Carrier-Declined: deferred in Set `a1128-bugs` due to Medium-High Complexity and Functionality Remediation Risk (Textual widget thread-safety and test-harness timing sensitivity across Textual versions); low-risk symlink and read-bound guard is already included in `54ves-jes61` (`BUG-52`).

## Scope check

- Over-scope: none. Every proposed fix addresses an empirically verified correctness defect in current `pubrun` source code at HEAD (`43ca5b7`).
- Under-scope: none. All 53 active low/medium-risk verified defects (`BUG-01` through `BUG-52`, excluding deferred `BUG-35b` and counting `BUG-46a`/`BUG-46b` separately) are assigned to child IPDs with disjoint source modules and behavioral regression tests (`BUG-35b` is tracked by `20sik-maj10`; `BUG-53` is deferred with `Carrier-Declined`), and `54ves-jes61` performs whole-Set regression and three-platform `mypy` verification.

## Required tests / validation

This orchestrator runs no tests directly. Each child IPD runs targeted `pytest` and `mypy` checks for its subsystem, and child `54ves-jes61` (Order 08) performs the whole-Set `python -m pytest`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin` validation after children `69qas-zes57`, `67bev-pux26`, `76joj-xun68`, `38poh-hub60`, `36gib-den99`, `30duh-qaz42`, and `28pox-fod77` reach `executed`.

## Open questions

None.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition; as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 69qas-zes57` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-01-69qas-zes57-fix-core-bootstrap-finalization-config-and-writer-bugs.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 67bev-pux26` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-02-67bev-pux26-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 76joj-xun68` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-03-76joj-xun68-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 38poh-hub60` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-04-38poh-hub60-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 36gib-den99` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-05-36gib-den99-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 30duh-qaz42` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-06-30duh-qaz42-fix-cli-selector-report-diagnostics-hydration-and-methods-bu.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 28pox-fod77` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-07-28pox-fod77-fix-analysis-diff-regression-render-and-benchmark-harness-bu.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 54ves-jes61` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-08-54ves-jes61-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed` and confirming whole-Set `python -m pytest` and three-platform `mypy` passed.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this orchestrator and each child, `- Status: approved`):
1. **Open questions gate:** Neither this orchestrator nor its eight children have open blocking questions. Child dependencies are enforced (`30duh-qaz42` waits for `executed:38poh-hub60`; `54ves-jes61` waits for `69qas-zes57`, `67bev-pux26`, `76joj-xun68`, `38poh-hub60`, `36gib-den99`, `30duh-qaz42`, and `28pox-fod77`).
2. **Scope fence:** This orchestrator edits no files. Each child declares its own `- Scope-Paths:`; the 60-path list above is their union for reference. If a child must edit an undeclared file or leave a declared path untouched, it justifies or acknowledges that at finalization via `--scope-reason` or `--scope-ack`.
3. **Honesty rule:** Each child MUST paste the actual runner output in its `V-*` `Observed evidence:` fields (never claim un-run success). The `V-*` items above MUST paste the actual directory listing and status lines.
4. **Path-scoped commits:** Each child commits only its own modified files with `aw commit <child-id6> -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without explicit human instruction.
5. **Lifecycle transition:** This orchestrator is not agent-executed. Once all eight child IPDs reach `executed` on disk, in a managed lane the runner retires `20web-xix93` to `executed` automatically; if finalizing by hand outside a managed lane, a maintainer runs `aw ipd finalize 20web-xix93`.
