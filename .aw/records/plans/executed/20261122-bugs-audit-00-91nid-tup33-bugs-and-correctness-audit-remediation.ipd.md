---
id: 91nid-tup33
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/91nid-tup33.jsonl; use `aw show 91nid-tup33`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Bugs and correctness audit remediation

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

Bugs and correctness audit across the pubrun package, command-line interface, Terminal User Interface, benchmarks, intake scripts, and repository path-sanitizer tooling.

## Scope

Whole repository substance (`src/pubrun/`, `benchmarks/`, `scripts/sanitize_paths.py`, `.github/scripts/`, and additive documentation sync in `docs/cli.md`, `docs/functional_spec.md`, and `docs/configuration.md`), excluding `.aw/` workflow infrastructure and work already owned by the 6 pending IPD Sets (`file-prov`, `repro-check`, `startup-perf`, `cap-isolation`, `dep-capture`, `timing-acc`).

## Goal

Remediate all 69 active correctness, data-loss, privacy-leak, crash, and tooling findings from the `/assess-bugs` audit (out of 71 audited `BUG-*` IDs, with `BUG-57` and `BUG-59` verified already fixed in `HEAD` and retired inside `90yex-ziz46`, and `BUG-13` verified already fixed on `main` and retained as a regression guard in `21das-poq18`). Coordinate execution through 9 reviewed child Implementation Plan Documents (IPDs) with disjoint production code scopes (and serialized additive `docs/cli.md` edits from `11yok-hab51` to `84bas-rir32`), gating the `1.4.0` (`next`) release.

### Set dependency architecture

```mermaid
flowchart TD
    O1["01 11yok-hab51: status clean_runs & filter_runs blockers"]
    O2["02 30xey-bum53: core lifecycle, signals, writer & APIs"]
    O3["03 17yuc-nen55: console tee, redaction & capture engines"]
    O4["04 77dam-bav90: config boot, allowlist & depth=off"]
    O5["05 84bas-rir32: CLI routing, flags & diff/render"]
    O6["06 81meb-baw66: self-check, meta snapshot & reports"]
    O7["07 21das-poq18: TUI Select.NULL, refresh & widgets"]
    O8["08 82bot-joz78: benchmarks, share-safety & intake"]
    O9["09 90yex-ziz46: sanitize_paths binary, --repo-root & rules"]
    ORCH["00 91nid-tup33: orchestrator retirement"]

    O1 --> O5
    O1 --> O7
    O1 --> ORCH
    O2 --> ORCH
    O3 --> ORCH
    O4 --> ORCH
    O5 --> ORCH
    O6 --> ORCH
    O7 --> ORCH
    O8 --> ORCH
    O9 --> ORCH
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Child plan execution confirmation

- [ ] E-01 CONFIRM 11yok-hab51 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261122-bugs-audit-01-11yok-hab51-fix-status-clean-runs-and-filter-runs-data-loss-and-closeout.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-02 CONFIRM 30xey-bum53 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261122-bugs-audit-02-30xey-bum53-fix-core-lifecycle-exit-recording-signal-deadlock-and-writer.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-03 CONFIRM 17yuc-nen55 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261122-bugs-audit-03-17yuc-nen55-fix-console-tee-redaction-subprocess-spy-and-capture-engine.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-04 CONFIRM 77dam-bav90 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261122-bugs-audit-04-77dam-bav90-fix-config-boot-discovery-and-capture-mode-or-depth-enforcem.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-05 CONFIRM 84bas-rir32 REACHED executed
  - Depends on: E-01
  - Expected outcome: `.aw/records/plans/executed/20261122-bugs-audit-05-84bas-rir32-fix-cli-subcommand-routing-argument-handling-and-diff-or-ren.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-06 CONFIRM 81meb-baw66 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261122-bugs-audit-06-81meb-baw66-fix-self-check-meta-snapshot-and-report-rendering-bugs.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-07 CONFIRM 21das-poq18 REACHED executed
  - Depends on: E-01
  - Expected outcome: `.aw/records/plans/executed/20261122-bugs-audit-07-21das-poq18-fix-tui-widget-crashes-select-null-handling-and-sidebar-refr.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-08 CONFIRM 82bot-joz78 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261122-bugs-audit-08-82bot-joz78-fix-benchmark-redaction-intake-validation-and-aggregation-bu.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-09 CONFIRM 90yex-ziz46 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261122-bugs-audit-09-90yex-ziz46-fix-sanitizer-script-build-hook-and-benchmark-hotpath-worklo.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `11yok-hab51` | `20261122-bugs-audit-01-11yok-hab51-fix-status-clean-runs-and-filter-runs-data-loss-and-closeout.ipd.md` | Fixes `BUG-01`, `BUG-02` (Blocker data loss in `clean_runs` and `filter_runs`), `BUG-41`, `BUG-60`, `BUG-67` in `src/pubrun/status.py`, plus additive `--older-than` doc sync in `docs/cli.md` (`clean` row) and `docs/functional_spec.md`. | none |
| 02 | `30xey-bum53` | `20261122-bugs-audit-02-30xey-bum53-fix-core-lifecycle-exit-recording-signal-deadlock-and-writer.ipd.md` | Fixes `BUG-03`, `BUG-06`, `BUG-07`, `BUG-08`, `BUG-09`, `BUG-10`, `BUG-29`, `BUG-30`, `BUG-31`, `BUG-32`, `BUG-33`, `BUG-34`, `BUG-60a` across `tracker.py`, `signals.py`, `writer.py`, `core.py`, `events.py`. | none |
| 03 | `17yuc-nen55` | `20261122-bugs-audit-03-17yuc-nen55-fix-console-tee-redaction-subprocess-spy-and-capture-engine.ipd.md` | Fixes `BUG-04`, `BUG-05`, `BUG-28`, `BUG-35`, `BUG-36`, `BUG-37`, `BUG-38`, `BUG-61`, `BUG-62` across `console.py`, `redaction.py`, `subprocesses.py`, `filesystem.py`, `resources.py`, `liveness.py`, `hardware.py`. | none |
| 04 | `77dam-bav90` | `20261122-bugs-audit-04-77dam-bav90-fix-config-boot-discovery-and-capture-mode-or-depth-enforcem.ipd.md` | Fixes `BUG-39`, `BUG-40`, `BUG-63` across `_config_boot.py`, `config.py`, capture collectors (`environment.py`, `git.py`, `host.py`, `process.py`, `python_runtime.py`), `default.toml`, and `docs/configuration.md` (`[capture.environment].allowlist = []`, per resolved `OQ-01`). | none |
| 05 | `84bas-rir32` | `20261122-bugs-audit-05-84bas-rir32-fix-cli-subcommand-routing-argument-handling-and-diff-or-ren.ipd.md` | Fixes `BUG-11`, `BUG-12`, `BUG-42`, `BUG-43`, `BUG-44`, `BUG-45`, `BUG-50`, `BUG-64`, `BUG-66`, `BUG-67a`, `BUG-68` across `__main__.py`, `analysis/diff.py`, `analysis/render.py`, catches `ValueError` from `filter_runs`/`clean_runs`, and syncs `show` defaults in `docs/cli.md`. | 01 |
| 06 | `81meb-baw66` | `20261122-bugs-audit-06-81meb-baw66-fix-self-check-meta-snapshot-and-report-rendering-bugs.ipd.md` | Fixes `BUG-16`, `BUG-17`, `BUG-46`, `BUG-47`, `BUG-48`, `BUG-49`, `BUG-64a`, `BUG-65` across `report/checks.py`, `report/meta_snapshot.py`, `report/diagnostics.py`, `report/methods.py`, `report/utils.py`. | none |
| 07 | `21das-poq18` | `20261122-bugs-audit-07-21das-poq18-fix-tui-widget-crashes-select-null-handling-and-sidebar-refr.ipd.md` | Fixes `BUG-14`, `BUG-15`, `BUG-51`, `BUG-52`, `BUG-53` across `tui/app.py` and `tui/widgets/{actions,config,diff,details,viewer}.py`, preserves and regression-guards already-fixed `BUG-13` (`ActionsPanel.rerun_command`), and handles `ValueError` from `clean_runs` in Bulk Prune. | 01 |
| 08 | `82bot-joz78` | `20261122-bugs-audit-08-82bot-joz78-fix-benchmark-redaction-intake-validation-and-aggregation-bu.ipd.md` | Fixes `BUG-18`, `BUG-19`, `BUG-20`, `BUG-21`, `BUG-22`, `BUG-23`, `BUG-24`, `BUG-54`, `BUG-55`, `BUG-56` across `benchmarks/{harness,share_safety,aggregate,pull_submissions}.py` and `.github/scripts/{extract_attachment_url,validate_benchmark_submission}.py`. | none |
| 09 | `90yex-ziz46` | `20261122-bugs-audit-09-90yex-ziz46-fix-sanitizer-script-build-hook-and-benchmark-hotpath-worklo.ipd.md` | Fixes `BUG-25`, `BUG-26`, `BUG-27`, `BUG-58` in `scripts/sanitize_paths.py` (retiring `BUG-57` and `BUG-59` as already fixed in `HEAD` by executed plans `33gik-non51` and `58qay-jod33`). | none |

## Completion criteria (the whole Set is done only when)

- Both Blocker data-loss bugs in `status.clean_runs` and `status.filter_runs`, crashed-run closeout/display defects, and `--older-than` documentation sync are fixed and regression-tested. Owner: `11yok-hab51`
- Core lifecycle outcome/exit recording, signal deadlock prevention, atomic writer serialization, `python -m` auto-start, and public `core.py` / `events.py` Application Programming Interfaces (APIs) are fixed and regression-tested. Owner: `30xey-bum53`
- Console tee carriage-return/line-feed (CRLF) preservation, redaction heuristics/argv handling, subprocess wait-status decoding, mount precedence, Linux thread-child resources, liveness matching, and Graphics Processing Unit (GPU) capture are fixed and regression-tested. Owner: `17yuc-nen55`
- Boot-time config discovery, non-mutating config resolution, `[capture.environment].mode = "allowlist"` with `[capture.environment].allowlist = []` (including `default.toml` and `docs/configuration.md`), and per-collector `depth = "off"` handling are fixed and regression-tested. Owner: `77dam-bav90`
- Command-line interface (CLI) subcommand routing, exit codes, `show`/`combined`/`diff`/`bench` argument handling, hashed-redaction diffs, path/table/array rendering, and `docs/cli.md` `show` documentation are fixed and regression-tested. Owner: `84bas-rir32`
- `self-check` malformed Tom's Obvious Minimal Language (TOML) detection, `meta` depth mapping, Sun Grid Engine (SGE)/Portable Batch System (PBS) check precedence, multi-mount findings, Resident Set Size (RSS) labeling, null Central Processing Unit (CPU) formatting, and manifest `"host"` hydration are fixed and regression-tested. Owner: `81meb-baw66`
- Terminal User Interface (TUI) `Select.NULL` handling (without matching `Widget.BLANK = False`), `RefreshSidebar` delivery, GPU model display, diff blank-depth fallback and post-clear hydration warnings, degraded-run deletion, `ActionsPanel.rerun_command` preservation, and Bulk Prune `ValueError` handling are fixed and regression-tested. Owner: `21das-poq18`
- Benchmark `share_safety` `None` handling, Slurm node/job redaction, safe Personally Identifiable Information (PII) scrubbing, intake Uniform Resource Locator (URL)/schema/Not a Number (NaN) safety, corpus-safe aggregation, and idempotent `pull_submissions` are fixed and regression-tested. Owner: `82bot-joz78`
- `scripts/sanitize_paths.py` binary, `--repo-root`, staged `--fix`, `glob`, `home-user`, and Internet Protocol version 6 (IPv6) defects are fixed and regression-tested (with `BUG-57` and `BUG-59` verified already fixed by executed plans `33gik-non51` and `58qay-jod33`). Owner: `90yex-ziz46`

## Cross-IPD validation

- `11yok-hab51` `filter_runs` and `clean_runs` `ValueError` and `d`/`h`/`m`/`s` duration contract is consumed cleanly without uncaught tracebacks across all filter-capable CLI commands (verified by `84bas-rir32`) and TUI Bulk Prune (verified by `21das-poq18`), and serialized `docs/cli.md` updates remain disjoint (`11yok-hab51` `clean` row before `84bas-rir32` `methods`/`show` lines; verified by `11yok-hab51` and `84bas-rir32`).
- `84bas-rir32`'s additive `path_split` keys (`order_changed`, `old`, `new`) preserve backwards compatibility with existing diff consumers including `src/pubrun/tui/widgets/diff.py::DiffView` (verified by `84bas-rir32` and `21das-poq18` via their regression suites and full `pytest -q`).
- `77dam-bav90`'s maintainer-approved `[capture.environment].allowlist = []` contract (`OQ-01`) is enforced and documented consistently across `src/pubrun/resources/default.toml`, `docs/configuration.md`, and `src/pubrun/capture/environment.py` (verified by `77dam-bav90`).
- Full `pytest -q` regression suite passes after each child's changes without breaking existing tests across the repository (verified independently in each child plan `11yok-hab51`, `30xey-bum53`, `17yuc-nen55`, `77dam-bav90`, `84bas-rir32`, `81meb-baw66`, `21das-poq18`, `82bot-joz78`, and `90yex-ziz46`).
- `python3 scripts/sanitize_paths.py --check --all` exits 0 after sanitizer rule fixes (verified by `90yex-ziz46`).

## Deferred / out of scope (with reason)

- `BUG-59` (`scripts/update_commit_file.py`, `hatch_build.py`, `pyproject.toml`): already fixed in `HEAD` by commit `44cee0a` and retired in `90yex-ziz46`.
  - Carrier-Evidence: .aw/records/plans/executed/20261121-startup-perf-02-58qay-jod33-build-stamped-and-deferred-commit-identity-resolution.ipd.md
- `BUG-57` (`benchmarks/scenarios.py`, `benchmarks/workloads/file_read.py` `hotpath-open-pubrun`): already fixed in `HEAD` by commit `c7cc2db` and retired in `90yex-ziz46`.
  - Carrier-Evidence: .aw/records/plans/executed/20261121-file-prov-05-33gik-non51-external-file-example-stat-vs-hash-benchmarks-docs-sync-and.ipd.md

## Scope check

- Over-scope: none. Every child plan targets confirmed defects verified against `HEAD` during `/plan-review`. Work already owned by the 6 existing pending IPD Sets (`file-prov`, `repro-check`, `startup-perf`, `cap-isolation`, `dep-capture`, `timing-acc`), `.aw/` workflow infrastructure, and already-fixed items `BUG-57` and `BUG-59` is excluded from this Set.
- Under-scope: none. All 71 audited `BUG-*` IDs (`BUG-01`..`BUG-68`, `BUG-60a`, `BUG-64a`, `BUG-67a`) are accounted for across the 9 reviewed child plans (`11yok-hab51` through `90yex-ziz46`: 69 active findings plus `BUG-57` and `BUG-59` retired with `Carrier-Evidence`). Production code scopes across all 9 children are disjoint, and the shared `docs/cli.md` file is serialized via `executed:11yok-hab51` on `84bas-rir32` across disjoint sections.

## Required tests / validation

This orchestrator plan runs no application tests directly. Each child plan (`11yok-hab51`, `30xey-bum53`, `17yuc-nen55`, `77dam-bav90`, `84bas-rir32`, `81meb-baw66`, `21das-poq18`, `82bot-joz78`, `90yex-ziz46`) executes its targeted regression test module plus the full `pytest -q` suite (and `90yex-ziz46` also runs `python3 scripts/sanitize_paths.py --check --all`, while `11yok-hab51`, `77dam-bav90`, and `84bas-rir32` verify zero newly added em/en dashes in their doc diffs) and records actual command output in its own `V-*` items.

## Open questions

None. Child plan `77dam-bav90` `OQ-01` (`[capture.environment].allowlist = []`) was resolved by the maintainer on 2026-11-22, and child plan `90yex-ziz46` `OQ-01` (`hotpath-open-pubrun`) was resolved as superseded by executed plan `33gik-non51`. All 9 child plans carry `- Status: reviewed` and `- Readiness: go-pending-approval` with zero open blocking questions.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Path `.aw/records/plans/executed/20261122-bugs-audit-01-11yok-hab51-fix-status-clean-runs-and-filter-runs-data-loss-and-closeout.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Path `.aw/records/plans/executed/20261122-bugs-audit-02-30xey-bum53-fix-core-lifecycle-exit-recording-signal-deadlock-and-writer.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Path `.aw/records/plans/executed/20261122-bugs-audit-03-17yuc-nen55-fix-console-tee-redaction-subprocess-spy-and-capture-engine.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Path `.aw/records/plans/executed/20261122-bugs-audit-04-77dam-bav90-fix-config-boot-discovery-and-capture-mode-or-depth-enforcem.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Path `.aw/records/plans/executed/20261122-bugs-audit-05-84bas-rir32-fix-cli-subcommand-routing-argument-handling-and-diff-or-ren.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Path `.aw/records/plans/executed/20261122-bugs-audit-06-81meb-baw66-fix-self-check-meta-snapshot-and-report-rendering-bugs.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: Path `.aw/records/plans/executed/20261122-bugs-audit-07-21das-poq18-fix-tui-widget-crashes-select-null-handling-and-sidebar-refr.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: Path `.aw/records/plans/executed/20261122-bugs-audit-08-82bot-joz78-fix-benchmark-redaction-intake-validation-and-aggregation-bu.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-09 validates E-09
  - Required evidence: Path `.aw/records/plans/executed/20261122-bugs-audit-09-90yex-ziz46-fix-sanitizer-script-build-hook-and-benchmark-hotpath-worklo.ipd.md` exists, shows `- Status: executed`, has all `E-*` items `performed` and all `V-*` items `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This orchestrator plan coordinates Set `bugs-audit` (`11yok-hab51`, `30xey-bum53`, `17yuc-nen55`, `77dam-bav90`, `84bas-rir32`, `81meb-baw66`, `21das-poq18`, `82bot-joz78`, `90yex-ziz46`) and executes no application code directly.

Execution contract:
1. Precondition: wait for human approval (`- Status: approved`) of this orchestrator and its child plans with no unresolved `Blocking: yes` open questions before execution begins.
2. Scope declaration: this orchestrator declares only its own plan file as `- Scope-Paths:` for lifecycle retirement; it executes no application code and adds no non-confirmation checklist items.
3. Validation honesty (HARD MUST): confirm child completion only by inspecting the executed child plan files on disk and running `aw ipd lint --phase post-transition`, pasting actual runner output and exit codes into each `V-*` `Observed evidence:` field; never claim a child reached `executed` without verifying its file state.
4. Commit and push discipline: retire this orchestrator via `aw commit` path-scoped to its moved plan file (or let the `aw` runner retire it); never use `git add -A`, `git add .`, or `git commit -a`; never push without explicit human instruction.
5. Lifecycle transition on completion: once all nine child plans (`11yok-hab51`, `30xey-bum53`, `17yuc-nen55`, `77dam-bav90`, `84bas-rir32`, `81meb-baw66`, `21das-poq18`, `82bot-joz78`, `90yex-ziz46`) reach `executed` on disk, this orchestrator must reach `.aw/records/plans/executed/` with `- Status: executed` through `aw ipd finalize`. Under an `aw` runner, the runner automatically retires the orchestrator once every child is `executed` and coverage passes; in standalone execution, run `aw ipd finalize 91nid-tup33` directly. Never hand-roll a raw `git mv` to `.aw/records/plans/executed/`.
