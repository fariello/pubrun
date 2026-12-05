---
id: 25yiv-jab16
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/25yiv-jab16.jsonl; use `aw show 25yiv-jab16`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Fold crash root-cause diagnostics into pubrun inspect and extend pubrun diff with regression deltas

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Concern

Backlog item `71row-foq69` requires folding ranked crash root-cause diagnostics (host Out of Memory (OOM), Graphics Processing Unit (GPU) OOM, disk space or quota exhaustion (`ENOSPC`/`EDQUOT`), execution timeouts, signal aborts, and network filesystem input/output wait (`iowait`)) and a `--last-failed` selector into `pubrun inspect`, adding a compact crash banner to `pubrun show` without introducing a duplicate `diagnose` verb, and extending `pubrun diff` with phase timing, `data_files`, contention, and opt-in `--git-diff` deltas.

## Scope

Coordination of three right-sized child plans for Set `wave2-diag`: `19xey-wep26` (Order 01: Python standard-library-only crash root-cause diagnostics engine in `src/pubrun/report/crash_diag.py`, compact crash banner in `src/pubrun/report/diagnostics.py`, subpackage import-isolation guard, and unit tests), `14reb-fem88` (Order 02: phase timing, semantic `data_files`, contention, and read-only `--git-diff` analyzers in `src/pubrun/analysis/regression.py`, `data_files` normalization in `src/pubrun/analysis/diff.py`, inline/table rendering in `src/pubrun/analysis/render.py`, and unit tests), and `17mig-paq20` (Order 03: Command-Line Interface (CLI) wiring in `src/pubrun/__main__.py`, end-to-end CLI tests, documentation sync across `docs/` and `README.md`, and whole-Set verification). This orchestrator modifies no product code, tests, or documentation.

## Goal

Deliver all requirements of backlog item `71row-foq69` through three right-sized child plans so users can diagnose failed or crashed runs directly via `pubrun inspect` (including `--last-failed`) and `pubrun show` (compact banner), and analyze performance, dataset, contention, and source-code regressions via `pubrun diff`.

### Set dependency architecture

```mermaid
flowchart TD
    C1["01 19xey-wep26: Crash root-cause diagnostics engine and show banner"]
    C2["02 14reb-fem88: Diff regression analyzers (phase, data_files, contention, git-diff) and renderer"]
    C3["03 17mig-paq20: CLI integration, docs sync, and whole-Set verification"]
    ORCH["00 25yiv-jab16: Orchestrator retirement"]

    C1 --> C3
    C2 --> C3
    C1 --> ORCH
    C2 --> ORCH
    C3 --> ORCH
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Child plan execution confirmation

- [ ] E-01 CONFIRM 19xey-wep26 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-diag-01-19xey-wep26-crash-root-cause-diagnostics-engine-and-pubrun-show-compact.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-02 CONFIRM 14reb-fem88 REACHED executed
  - Depends on: none
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-diag-02-14reb-fem88-semantic-diff-regression-extensions-and-renderer.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

- [ ] E-03 CONFIRM 17mig-paq20 REACHED executed
  - Depends on: E-01, E-02
  - Expected outcome: `.aw/records/plans/executed/20261128-wave2-diag-03-17mig-paq20-cli-integration-for-inspect-crash-diagnostics-last-failed-an.ipd.md` exists with `- Status: executed`, all `E-*` items `performed`, and all `V-*` items `pass`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `19xey-wep26` | `20261128-wave2-diag-01-19xey-wep26-crash-root-cause-diagnostics-engine-and-pubrun-show-compact.ipd.md` | Build the Python standard-library-only `src/pubrun/report/crash_diag.py` ranked crash root-cause diagnostics engine (GPU OOM, host OOM, ENOSPC/EDQUOT, timeout, signal abort, network iowait, plus fallbacks), wire the compact crash banner into `src/pubrun/report/diagnostics.py::print_report`, guard host-path import isolation in `tests/test_report_subpackage_integrity.py`, and add unit tests in `tests/test_crash_diag.py`. | none |
| 02 | `14reb-fem88` | `20261128-wave2-diag-02-14reb-fem88-semantic-diff-regression-extensions-and-renderer.ipd.md` | Build `src/pubrun/analysis/regression.py` (phase timing, semantic path-keyed `data_files`, resource/node contention, and safe read-only `--git-diff` analyzers), summarize `data_files` below `--deep` in `src/pubrun/analysis/diff.py`, render regression sections in inline and `--table` views in `src/pubrun/analysis/render.py`, and add unit and renderer tests in `tests/test_diff_regression.py`. | none |
| 03 | `17mig-paq20` | `20261128-wave2-diag-03-17mig-paq20-cli-integration-for-inspect-crash-diagnostics-last-failed-an.ipd.md` | Wire crash diagnostics, `--last-failed`, and lock-only crash handling into `pubrun inspect`, wire lock-only compact crash banner into `pubrun show`, wire regression sections and `--git-diff` into `pubrun diff` in `src/pubrun/__main__.py` (adding no duplicate `diagnose` verb), add end-to-end CLI tests in `tests/test_diag_diff_cli.py`, synchronize `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`, and run whole-Set verification. | 01, 02 |

## Completion criteria (the whole Set is done only when)

- `src/pubrun/report/crash_diag.py` evaluates all six ranked crash diagnostic rules (`gpu_oom`, `host_oom`, `disk_space_or_quota`, `timeout`, `signal_abort`, `network_iowait`) plus explicit fallbacks (including dead-PID unfinalized `outcome="running"` startup manifests and lock-only crashes) using bounded O(1)-memory regular-file log/event readers with symlink rejection, diagnostic-level redacted/sanitized excerpts, and strict Request for Comments (RFC) 8259 JavaScript Object Notation (JSON)-safe output, preserves the node-wide indicative-only caveat for `system_iowait_pct`, stays unimported on the `import pubrun` host path across all six import modes, and `src/pubrun/report/diagnostics.py::print_report` renders a compact ASCII-safe crash banner on failed, crashed, or interrupted full reports without altering completed runs or `logs`/`env`/`packages` extracts. Owner: `19xey-wep26`.
- `src/pubrun/analysis/regression.py`, `src/pubrun/analysis/diff.py`, and `src/pubrun/analysis/render.py` compute and render phase timing deltas from `events.jsonl` (regular-file/symlink guarded), path-keyed semantic `data_files` deltas (same-algorithm digest rule, preventing index-based noise below `--deep` while emitting zero keys for empty `data_files`), resource/node contention deltas (with explicit node-wide `iowait` caveats), and opt-in safe read-only `--git-diff` deltas (validated Secure Hash Algorithm (SHA) commit hashes, `--no-ext-diff --no-textconv --`, binary `--numstat`, streamed bounded patch, dirty-tree warning) in both inline and `--table` modes (including when base diff rows are empty, with ANSI escape sanitization) while preserving backward compatibility for callers without extensions. Owner: `14reb-fem88`.
- `src/pubrun/__main__.py` exposes crash diagnostics, lock-only crashed-run support (including `--strict` and `--fail-on mismatch` via `run_not_finalized`), and `--last-failed` inside `pubrun inspect`, prints the compact crash banner on lock-only crashed runs in `pubrun show` (only when `section is None` and before auto-closeout), wires regression deltas and `--git-diff` into `pubrun diff`, and adds no duplicate `diagnose` verb; `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` document these features with zero added Unicode em or en dashes; and all targeted tests, full `pytest` (`--cov=src --cov-fail-under=78`), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, wheel-packaging inclusion checks, and fresh-subprocess host-import isolation checks pass. Owner: `17mig-paq20`.

## Cross-IPD validation

- Disjoint Scope-Paths and parallel safety: `19xey-wep26` (Order 01) and `14reb-fem88` (Order 02) have strictly disjoint `Scope-Paths` and zero dependencies on each other, while `17mig-paq20` (Order 03, depending on `executed:19xey-wep26` and `executed:14reb-fem88`) integrates both into `src/pubrun/__main__.py` and verifies combined behavior via `tests/test_diag_diff_cli.py` and the full test suite.
- `17mig-paq20` verifies end-to-end integration of `19xey-wep26` (`diagnose_run`, `format_crash_diagnosis_terse`, `format_crash_diagnosis_detail`, `format_crash_banner`) and `14reb-fem88` (`build_regression_deltas`, `print_diff` regression sections) through fresh-subprocess CLI tests (`pubrun inspect`, `pubrun inspect --last-failed`, `pubrun show`, `pubrun diff --git-diff`, and `--json` schema compatibility), `tests/test_report_subpackage_integrity.py` across all six import modes, full `pytest` with coverage `>= 78%`, three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, documentation em/en dash check, wheel-packaging inclusion verification, and fresh-subprocess host-path import isolation.

## Deferred / out of scope (with reason)

- Adding a standalone `pubrun diagnose` CLI subcommand is excluded because backlog item `71row-foq69` specifies folding crash diagnostics into `pubrun inspect` and a compact banner in `pubrun show`.
  - Carrier-Declined: Backlog item `71row-foq69` explicitly rejects adding a duplicate `diagnose` verb.
- Out-of-band local Process Identifier (PID)/cgroup and Slurm `squeue`/`sacct` reconciliation (`pubrun status --reconcile` writing `reconciliation.json`) is handled separately.
  - Carrier: 77pis-van74
- Standardizing top-level `schema_version` / `pubrun_version` `--json` / `--jsonl` (JSON Lines) envelopes across all pre-existing read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`) is handled separately.
  - Carrier: 97har-rur59
- Adding interactive crash-diagnosis or regression-diff widgets inside the optional Textual User Interface (TUI) `pubrun ui` is excluded from this feature Set.
  - Carrier-Declined: Not requested by backlog item `71row-foq69`.

## Scope check

- Over-scope: none. Every child plan maps directly to ranked crash root-cause diagnostics (`gpu_oom`, `host_oom`, `disk_space_or_quota`, `timeout`, `signal_abort`, `network_iowait`), `--last-failed` in `pubrun inspect`, compact crash banner in `pubrun show`, and `pubrun diff` phase timing, `data_files`, contention, and `--git-diff` extensions required by backlog item `71row-foq69`.
- Under-scope: none. Every requirement of backlog item `71row-foq69` and every cross-cutting quality gate is assigned to an explicit child plan (`19xey-wep26`, `14reb-fem88`, `17mig-paq20`) in `## Child IPDs, sequence, and dependencies`.

## Required tests / validation

This orchestrator runs no commands directly. Each child runs its own targeted unit and `mypy` checks during execution (`19xey-wep26` covering `tests/test_crash_diag.py`, `tests/test_report_subpackage_integrity.py`, `tests/test_show_sections.py`, `tests/test_diagnostics_seams.py`; `14reb-fem88` covering `tests/test_diff_regression.py`, `tests/test_diff_usability.py`, `tests/test_cli_diff_bugs.py`, `tests/test_render.py`, `tests/test_timing_consumers.py`), and child `17mig-paq20` executes the whole-Set acceptance, host-import isolation, packaging, and regression suite: `tests/test_crash_diag.py`, `tests/test_diff_regression.py`, `tests/test_diag_diff_cli.py`, `tests/test_checks_commands.py`, `tests/test_diff_usability.py`, `tests/test_cli_diff_bugs.py`, `tests/test_cli_negative_paths.py`, `tests/test_show_sections.py`, `tests/test_render.py`, `tests/test_report_subpackage_integrity.py`, `tests/test_reproducibility_assessment.py`, full `pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (plus `-p randomly` when installed), three-platform `mypy` (`linux`, `win32`, `darwin`), `scripts/sanitize_paths.py --check --all`, documentation em/en dash check, wheel-packaging inclusion check, and fresh-subprocess host-path import isolation check.

## Open questions

None. All manifest schemas, `events.jsonl` phase/resource records, CLI selector rules, JSON compatibility contracts, and git safety invariants are grounded in `schemas/manifest.schema.json`, `src/pubrun/core.py`, `src/pubrun/capture/resources.py`, `src/pubrun/capture/signals.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/analysis/diff.py`, and `src/pubrun/__main__.py`.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-diag-01-19xey-wep26-crash-root-cause-diagnostics-engine-and-pubrun-show-compact.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-diag-02-14reb-fem88-semantic-diff-regression-extensions-and-renderer.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted confirmation that `.aw/records/plans/executed/20261128-wave2-diag-03-17mig-paq20-cli-integration-for-inspect-crash-diagnostics-last-failed-an.ipd.md` exists, carries `- Status: executed`, has all `E-*` performed and all `V-*` passed, and passes `aw ipd lint --phase post-transition`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** All open questions are resolved (zero open questions). No child plan may execute until explicit human approval is recorded (`aw ipd set approved wave2-diag --by-human`).
2. **Scope declaration and execution order:** `- Scope-Paths:` declares only this orchestrator file (`.aw/records/plans/pending/20261128-wave2-diag-00-25yiv-jab16-fold-crash-root-cause-diagnostics-into-pubrun-inspect-and-ex.ipd.md`); this Order-0 orchestrator performs no code, test, or documentation edits. `19xey-wep26` (Order 01) and `14reb-fem88` (Order 02) have disjoint `Scope-Paths` and may execute in parallel or in either order; `17mig-paq20` (Order 03) executes after both reach `executed`, each in an isolated worktree through the merge-and-revalidate gate. Any scope delta at manual finalization requires `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** When finalized manually outside a runner, every `V-*` `Observed evidence:` field must paste actual verification command output from this workspace confirming each child plan reached `executed` and passed `aw ipd lint --phase post-transition`; never claim checks passed without running them.
4. **Commits and push policy:** Any manual lifecycle commit must use `aw commit` scoped strictly to this plan's files (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Under `aw oc run` or `aw agy run`, once every child (`19xey-wep26`, `14reb-fem88`, `17mig-paq20`) reaches `executed`, the runner owns retiring `25yiv-jab16` to `.aw/records/plans/executed/`. When finalized manually outside a runner, run `aw ipd lint --phase pre-transition` and then `aw ipd finalize 25yiv-jab16` only after every `E-*` item is `performed` and every `V-*` item is `pass`.
