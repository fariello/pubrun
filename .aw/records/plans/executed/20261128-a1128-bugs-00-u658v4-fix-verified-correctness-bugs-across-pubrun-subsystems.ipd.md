# IPD: Fix verified correctness bugs across pubrun subsystems

- Date: 2026-11-28
- Kind: orchestrator
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/_bootstrap.py, src/pubrun/core.py, src/pubrun/tracker.py, src/pubrun/writer.py, src/pubrun/roots.py, src/pubrun/capture/file_io.py, src/pubrun/capture/signals.py, src/pubrun/capture/console.py, src/pubrun/capture/resources.py, src/pubrun/capture/liveness.py, src/pubrun/capture/redaction.py, src/pubrun/capture/invocation.py, src/pubrun/capture/subprocesses.py, src/pubrun/bundle/redact.py, src/pubrun/bundle/share_safety.py, src/pubrun/reconcile/engine.py, src/pubrun/reconcile/slurm.py, src/pubrun/reconcile/sidecar.py, src/pubrun/reconcile/base.py, src/pubrun/exec_wrapper/signals.py, src/pubrun/exec_wrapper/runner.py, src/pubrun/__main__.py, src/pubrun/report/crash_diag.py, src/pubrun/report/diagnostics.py, src/pubrun/report/methods.py, src/pubrun/report/utils.py, src/pubrun/report/reproducibility.py, src/pubrun/analysis/diff.py, src/pubrun/analysis/regression.py, src/pubrun/analysis/render.py, src/pubrun/_bench/harness.py, src/pubrun/tui/app.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/config.py, src/pubrun/tui/widgets/diff.py, src/pubrun/tui/widgets/viewer.py, src/pubrun/tui/widgets/resources.py, docs/functional_spec.md, docs/hpc.md, docs/manifest.md, tests/test_core_lifecycle_bugs.py, tests/test_import_modes.py, tests/test_capture_engine_bugs.py, tests/test_redaction.py, tests/test_invocation.py, tests/test_capture.py, tests/test_bundle_redact.py, tests/test_bundle_share_safety.py, tests/test_bundle_export.py, tests/test_reconcile_core.py, tests/test_reconcile_slurm.py, tests/test_exec_runner.py, tests/test_report_checks_bugs.py, tests/test_structured_read_builders.py, tests/test_cli_diff_bugs.py, tests/test_cli_negative_paths.py, tests/test_bench_command.py, tests/test_tui_bugs.py, tests/test_tui_widgets.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: e9ecc5033a3a4c1a6f6fd35d3ad08ed90cf888307d5d6d461c899a1cec9ebfb6
- Coverage-Checked: 2026-11-30 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: bug
- Priority: high
- Set: a1128-bugs
- Order: 0
- Highest E allocated: 08
- Author: Antigravity
- Id: u658v4

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set a1128-bugs reached executed, so the runner (run run-20261130T045423Z-3023925) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: t2hiym, ohej4n, gjtlc8, hm25wu, 4bmoz0, jgjmr4, d4fpad, yr2aww.
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-30 /plan-review (Antigravity (Gemini 4 Neon (High))): APPROVE WITH REVISIONS APPLIED; PR-201, PR-202, PR-203, PR-204
- 2026-11-30 coverage pass (aw oc run): fingerprint e9ecc5033a3a, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 coverage pass (aw oc run): fingerprint a5bcbceb9215, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (Low)): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004
- 2026-11-29 coverage pass (aw oc run): fingerprint bf0431138e06, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 52 fixes across 8 child IPDs (1 deferred).

## Goal

Coordinate eight right-sized child Implementation Plan Documents (IPDs) with disjoint source modules that fix 53 active empirically verified correctness defects (`BUG-01` through `BUG-52`, excluding deferred `BUG-35b` and counting `BUG-46a`/`BUG-46b` separately) across `pubrun` (core bootstrap/lifecycle, capture engines, redaction and bundle share-safety, out-of-band reconciliation, `pubrun exec`, Command-Line Interface (CLI) and report diagnostics, analysis and benchmark harness, and Textual User Interface (TUI)) with behavioral regression tests and whole-Set verification. (`BUG-35b` was deferred from `4bmoz0` to `mcm1er` in Set `a1128-compat`, and `BUG-53` was deferred; see `## Deferred / out of scope (with reason)`.)

This orchestrator performs no implementation work itself. The runner retires it once all eight child IPDs reach `executed`.

```mermaid
flowchart TD
    C1["01 t2hiym: Core bootstrap, finalization, config, writer"] --> C8
    C2["02 ohej4n: Capture file_io, signals, console, resources, liveness"] --> C8
    C3["03 gjtlc8: Redaction, subprocess bytes, bundle share-safety"] --> C8
    C4["04 hm25wu: Out-of-band reconciliation engine, sidecar, Slurm"] --> C6["06 jgjmr4: CLI selector, report diagnostics, hydration, methods"]
    C5["05 4bmoz0: pubrun exec signals, pipe cleanup, spawn"] --> C8
    C6 --> C8
    C7["07 d4fpad: Analysis diff/regression/render, benchmark harness"] --> C8
    C8["08 yr2aww: TUI markup/prune/refresh + whole-Set pytest & 3-platform mypy"] --> O["00 u658v4: Retired once all eight children are executed"]
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm all eight child IPDs reach `executed`

- [ ] E-01 CONFIRM t2hiym REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `t2hiym` (Order 01) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-01` through `BUG-08`.
  - Execution state: pending

- [ ] E-02 CONFIRM ohej4n REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `ohej4n` (Order 02) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-09` through `BUG-16`.
  - Execution state: pending

- [ ] E-03 CONFIRM gjtlc8 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `gjtlc8` (Order 03) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-17` through `BUG-24`.
  - Execution state: pending

- [ ] E-04 CONFIRM hm25wu REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `hm25wu` (Order 04) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-25` through `BUG-30`.
  - Execution state: pending

- [ ] E-05 CONFIRM 4bmoz0 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `4bmoz0` (Order 05) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-31` through `BUG-35a` (`BUG-35b` is deferred to `mcm1er`).
  - Execution state: pending

- [ ] E-06 CONFIRM jgjmr4 REACHED executed
  - Depends on: E-04
  - Expected outcome: Child plan `jgjmr4` (Order 06) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-36` through `BUG-41`.
  - Execution state: pending

- [ ] E-07 CONFIRM d4fpad REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `d4fpad` (Order 07) moves to `.aw/records/plans/executed/` with `Status: executed` and verified tests for `BUG-42` through `BUG-46b`.
  - Execution state: pending

- [ ] E-08 CONFIRM yr2aww REACHED executed
  - Depends on: E-01, E-02, E-03, E-04, E-05, E-06, E-07
  - Expected outcome: Child plan `yr2aww` (Order 08) moves to `.aw/records/plans/executed/` with `Status: executed`, verified TUI fixes for `BUG-47` through `BUG-52`, and passing whole-Set `python -m pytest` plus three-platform `mypy` evidence.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `t2hiym` | `.aw/records/plans/pending/20261128-a1128-bugs-01-t2hiym-fix-core-bootstrap-finalization-config-and-writer-bugs.ipd.md` | Fixes core bootstrap frame filter, spec-probe mode selection, finalization barrier, `annotate`/`phase` active checks, `paused()` subprocess wrappers, atomic writer/methods cleanup, migration rollback, and roots boolean parsing (`BUG-01`..`BUG-08`). | none |
| 02 | `ohej4n` | `.aw/records/plans/pending/20261128-a1128-bugs-02-ohej4n-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md` | Fixes `chdir`-safe file Input/Output (I/O) provenance, C-level signal handler preservation, thread-scoped `finalization_lock`, `stdout=None` console crashes, `verify_digest` budget accounting, macOS `LC_ALL=C` Central Processing Unit (CPU) polling, final `\r` flush, and Windows `wmic` quoting (`BUG-09`..`BUG-16`). | none |
| 03 | `gjtlc8` | `.aw/records/plans/pending/20261128-a1128-bugs-03-gjtlc8-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md` | Fixes Privacy-Enhanced Mail (PEM) private key block redaction/detection, case-insensitive bundle member routing, empty-password Uniform Resource Identifier (URI) credentials, subprocess `bytes` decoding and `max_tracked_commands` validation, `sk-` regex order, inline code redaction, hashed env var gate, dict key collisions, and `git.remote_url` schema integrity, plus `docs/manifest.md` sync (`BUG-17`..`BUG-24`). | none |
| 04 | `hm25wu` | `.aw/records/plans/pending/20261128-a1128-bugs-04-hm25wu-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md` | Fixes stale-lock and time-of-check to time-of-use (TOCTOU) finalized-manifest skip, non-JavaScript Object Notation (JSON) `evidence` `TypeError` isolation, `exec` manifest script extraction, Slurm `squeue` fallback skip, Slurm env var hygiene, sidecar `adapter`/`reason` validation, and registry lock race, plus `docs/hpc.md` and `docs/functional_spec.md` sync (`BUG-25`..`BUG-30`). | none |
| 05 | `4bmoz0` | `.aw/records/plans/pending/20261128-a1128-bugs-05-4bmoz0-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md` | Fixes lingering-grandchild `BufferedReader.close()` hang, dropped teletypewriter (TTY) buffered `SIGINT`, signal-handler `proc.poll()` reaping out from under `wait4`, orphan `run_dir` on spawn failure, and `SIGHUP` exit code `129`, plus `docs/manifest.md` sync (`BUG-31`..`BUG-35a`; `BUG-35b` deferred to `mcm1er`). | none |
| 06 | `jgjmr4` | `.aw/records/plans/pending/20261128-a1128-bugs-06-jgjmr4-fix-cli-selector-report-diagnostics-hydration-and-methods-bu.ipd.md` | Fixes current working directory (CWD) `.pubrun.lock` parent fallback, per-sample `tree_cpu_percent` retention, reconciled run crash diagnosis, `exec` manifest hydration preserving suppressed `python`/`packages`, `"unavailable"` commit truncation, and `--color` override over `NO_COLOR` (`BUG-36`..`BUG-41`). | `executed:hm25wu` |
| 07 | `d4fpad` | `.aw/records/plans/pending/20261128-a1128-bugs-07-d4fpad-fix-analysis-diff-regression-render-and-benchmark-harness-bu.ipd.md` | Fixes benchmark Pass 0 `file_read.py` baseline contamination, `HOME="/"` redaction corruption, hashed `*_PATH` splitting in diff, directory `total_size_bytes` diffing, `_render_table` `wrap=True`, and `_stream_git_patch` unread `stderr` pipe deadlock (`BUG-42`..`BUG-46b`). | none |
| 08 | `yr2aww` | `.aw/records/plans/pending/20261128-a1128-bugs-08-yr2aww-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md` | Fixes TUI Rich/Textual markup crashes and stripped labels, destructive bulk-prune/delete TOCTOU and non-atomic archive safety, `exec` rerun command prefix, malformed config/metric guards, live refresh cross-tab sync, `events.jsonl` symlink/size guard (`BUG-47`..`BUG-52`), and executes whole-Set `pytest` + 3-platform `mypy` validation. | `executed:t2hiym`, `executed:ohej4n`, `executed:gjtlc8`, `executed:hm25wu`, `executed:4bmoz0`, `executed:jgjmr4`, `executed:d4fpad` |

## Completion criteria (the whole Set is done only when)

- Core bootstrap, finalization barrier, `annotate`/`phase` active-run handling, `paused()` subprocess wrappers, atomic writer cleanup, migration rollback, and roots boolean parsing pass targeted regression tests. Owner: `t2hiym`
- Capture engines pass regression tests for `chdir`-safe file provenance, C-level signal preservation, thread-scoped `finalization_lock`, `stdout=None` safety, `verify_digest` budget accounting, macOS `LC_ALL=C`, final `\r` flushing, and Windows `wmic` quote parsing. Owner: `ohej4n`
- Redaction and bundle share-safety pass regression tests for multiline PEM private keys, case-insensitive bundle member routing, empty-password URIs, subprocess `bytes` decoding and `max_tracked_commands`, `sk-` regex order, inline code redaction, hashed env var rejection, dict key collisions, and `git.remote_url` under custom `sensitive_keys_regex`. Owner: `gjtlc8`
- Out-of-band reconciliation passes regression tests for stale-lock/TOCTOU finalized skipping, `TypeError` isolation, `exec` basename extraction, Slurm `squeue` fallback, Slurm env hygiene, sidecar `adapter`/`reason` validation, and registry thread safety. Owner: `hm25wu`
- `pubrun exec` passes regression tests for non-blocking pipe teardown with lingering grandchildren, buffered TTY `SIGINT` delivery, non-reaping signal forwarding, orphan `run_dir` cleanup on spawn failure, and `SIGHUP` `129` mapping (`BUG-31`..`BUG-35a`; `BUG-35b` is owned by `mcm1er`). Owner: `4bmoz0`
- CLI and report modules pass regression tests for nonexistent selector isolation, per-sample `tree_cpu_percent` retention, reconciled crash diagnosis, `exec` manifest hydration without clobbering suppressed `python`/`packages`, `"unavailable"` git commit rendering, and `--color` precedence over `NO_COLOR`. Owner: `jgjmr4`
- Analysis and benchmark harness pass regression tests for clean Pass 0 baselines, `HOME="/"` redaction safety, hashed `*_PATH` scalar diffing, directory `total_size_bytes` diffing, `_render_table` `wrap=True`, and non-deadlocking `git diff` stderr handling. Owner: `d4fpad`
- TUI widgets pass regression tests for markup safety, confirmed-only bulk prune/delete and atomic archive safety, `exec` rerun commands, malformed config/metric handling, live-run completion cross-tab sync, and `events.jsonl` symlink/size guards, and the full repository test suite (`python -m pytest`) plus three-platform static type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) pass with zero regressions. Owner: `yr2aww`

## Cross-IPD validation

- Sidecar contract alignment between `src/pubrun/reconcile/sidecar.py::load_reconciliation` (modified by `hm25wu`) and `src/pubrun/report/crash_diag.py::diagnose_run` (modified by `jgjmr4`) is validated when `jgjmr4` runs its reconciled crash-diagnosis tests after `hm25wu` reaches `executed`. Owner: `jgjmr4`.
- Hydration alignment between `src/pubrun/report/utils.py::hydrate_manifest_with_report` (modified by `jgjmr4`) and `src/pubrun/bundle/export.py::export_bundle` (which calls `hydrate_manifest_with_report`) is validated by the full `python -m pytest` suite run in `yr2aww`. Owner: `yr2aww`.
- Whole-Set integration across all eight children (disjoint `src/` modules; `docs/manifest.md` is updated by both `gjtlc8` and `4bmoz0` in isolated worktrees and merged sequentially; full `python -m pytest` and three-platform `mypy`) is validated in `yr2aww` (Order 08) after children `t2hiym` through `d4fpad` reach `executed`. Owner: `yr2aww`.
- Cross-Set pending plan overlaps, for reference (handled solely by each child's own overlap rule when it runs):
  - Owner `jgjmr4` (its sibling overlap rule for E-03): `ll3flk` (Set `a1128-usecase`) and `scycky` (Set `a1128-func`) also teach `src/pubrun/report/crash_diag.py::diagnose_run` to read `reconciliation.json`.
  - Owner `yr2aww` (its E-02 `BUG-49`): `ogpfbh` E-03 (Set `a1128-usecase`) and `h3m06z` (Set `a1128-func`) also fix `_build_rerun_command` for `exec_wrapper` locks.
  - Owner `ohej4n` (`BUG-14`, `BUG-16`): `mcm1er` (Set `a1128-compat`) also edits `src/pubrun/capture/resources.py` (`LC_ALL=C`) and `src/pubrun/capture/liveness.py` (Windows process-image check).

## Deferred / out of scope (with reason)

- `BUG-35b` (Windows executable-extension list `PATHEXT` resolution of path-qualified commands in `src/pubrun/exec_wrapper/identity.py::resolve_executable`): Removed from `4bmoz0` during review and carried by plan `mcm1er` (Set `a1128-compat`, E-02), which implements an explicit `PATHEXT` mechanism across Python 3.8 through 3.14.
  - Carrier: mcm1er
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-compat-02-mcm1er-fix-windows-and-macos-capture-liveness-and-exec-resolution.ipd.md
- `BUG-53` (TUI blocking synchronous I/O worker-thread refactor in `src/pubrun/tui/widgets/actions.py`, `src/pubrun/tui/widgets/details.py`, and `src/pubrun/tui/widgets/resources.py`): Deferred with Remediation Risk **Medium-High** on **Complexity** and **Functionality**. Rewriting synchronous event handlers across those three Textual widget modules into `@work(thread=True)` background workers with cancellation/stale-selection tokens and `call_from_thread` marshaling adds concurrency complexity and risks widget lifecycle/test-harness flakiness across Textual versions. The safe, low-risk part (rejecting symlinked `events.jsonl` and bounding reads in `src/pubrun/tui/widgets/resources.py`) is included immediately in `yr2aww` as `BUG-52`.
  - Carrier-Declined: deferred in Set `a1128-bugs` due to Medium-High Complexity and Functionality Remediation Risk (Textual widget thread-safety and test-harness timing sensitivity across Textual versions); low-risk symlink and read-bound guard is already included in `yr2aww` (`BUG-52`).

## Scope check

- Over-scope: none. Every proposed fix addresses an empirically verified correctness defect in current `pubrun` source code at HEAD (`43ca5b7`).
- Under-scope: none. All 53 active low/medium-risk verified defects (`BUG-01` through `BUG-52`, excluding deferred `BUG-35b` and counting `BUG-46a`/`BUG-46b` separately) are assigned to child IPDs with disjoint source modules and behavioral regression tests (`BUG-35b` is tracked by `mcm1er`; `BUG-53` is deferred with `Carrier-Declined`), and `yr2aww` performs whole-Set regression and three-platform `mypy` verification.

## Required tests / validation

This orchestrator runs no tests directly. Each child IPD runs targeted `pytest` and `mypy` checks for its subsystem, and child `yr2aww` (Order 08) performs the whole-Set `python -m pytest`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin` validation after children `t2hiym`, `ohej4n`, `gjtlc8`, `hm25wu`, `4bmoz0`, `jgjmr4`, and `d4fpad` reach `executed`.

## Open questions

None.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition; as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep t2hiym` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-01-t2hiym-fix-core-bootstrap-finalization-config-and-writer-bugs.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep ohej4n` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-02-ohej4n-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep gjtlc8` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-03-gjtlc8-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep hm25wu` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-04-hm25wu-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 4bmoz0` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-05-4bmoz0-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep jgjmr4` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-06-jgjmr4-fix-cli-selector-report-diagnostics-hydration-and-methods-bu.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep d4fpad` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-07-d4fpad-fix-analysis-diff-regression-render-and-benchmark-harness-bu.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep yr2aww` and `grep -E "^- Status:" <that file>`, showing `20261128-a1128-bugs-08-yr2aww-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed` and confirming whole-Set `python -m pytest` and three-platform `mypy` passed.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this orchestrator and each child, `- Status: approved`):
1. **Open questions gate:** Neither this orchestrator nor its eight children have open blocking questions. Child dependencies are enforced (`jgjmr4` waits for `executed:hm25wu`; `yr2aww` waits for `t2hiym`, `ohej4n`, `gjtlc8`, `hm25wu`, `4bmoz0`, `jgjmr4`, and `d4fpad`).
2. **Scope fence:** This orchestrator edits no files. Each child declares its own `- Scope-Paths:`; the 60-path list above is their union for reference. If a child must edit an undeclared file or leave a declared path untouched, it justifies or acknowledges that at finalization via `--scope-reason` or `--scope-ack`.
3. **Honesty rule:** Each child MUST paste the actual runner output in its `V-*` `Observed evidence:` fields (never claim un-run success). The `V-*` items above MUST paste the actual directory listing and status lines.
4. **Path-scoped commits:** Each child commits only its own modified files with `aw commit <child-id6> -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without explicit human instruction.
5. **Lifecycle transition:** This orchestrator is not agent-executed. Once all eight child IPDs reach `executed` on disk, in a managed lane the runner retires `u658v4` to `executed` automatically; if finalizing by hand outside a managed lane, a maintainer runs `aw ipd finalize u658v4`.
