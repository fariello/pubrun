---
id: 83pih-ted52
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/83pih-ted52.jsonl; use `aw show 83pih-ted52`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Reproducibility gap assessment and rerun preflight

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Concern

Reproducibility evidence assessment, parent hydration transparency, and read-only offline rerun preflight comparison

## Scope

Orchestrate four child plans implementing a shared reproducibility evidence model, read-only offline preflight comparison, CLI and TUI integration with strict exit options, and documentation plus whole-Set validation for backlog item `66gir-rir63`.

## Goal

Deliver graduated backlog item `66gir-rir63` (`.aw/records/backlog/graduated/20261121-pubrun-improve-01-66gir-rir63-repro-preflight.backlog.md`) through four ordered, independently verifiable child plans. Together, the four child plans add a shared reproducibility gap assessment and an explicitly invoked, read-only, offline preflight check across the command-line interface (CLI), terminal user interface (TUI), and machine-readable JavaScript Object Notation (JSON) output. All four child plans preserve one-import adoption (`import pubrun` must not import report or preflight modules), the lightweight Python standard-library runtime (Python 3.8 or newer), redaction, offline operation, and backwards-compatible `pubrun rerun` piping.

### Plan Set dependency flow

This diagram summarizes the execution order of the four child plans. The text and table below are normative.

```mermaid
flowchart TD
    C1["27var-nob93: Shared evidence model and recorded gap analysis"] --> C2["25wov-muv19: Read-only offline preflight comparison engine"]
    C2 --> C3["98dek-nut35: CLI and TUI integration"]
    C3 --> C4["49quj-wih52: Docs sync, subpackage guard, and whole-Set validation"]
    C4 --> O0["83pih-ted52: Set complete"]
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD execution

- [ ] E-01 CONFIRM 27var-nob93 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `27var-nob93` (`20261121-repro-check-01-27var-nob93-shared-reproducibility-evidence-model-and-recorded-gap-analy.ipd.md`) is in `.aw/records/plans/executed/` with `- Status: executed` and all validation items passing.
  - Execution state: pending

- [ ] E-02 CONFIRM 25wov-muv19 REACHED executed
  - Depends on: E-01
  - Expected outcome: Child plan `25wov-muv19` (`20261121-repro-check-02-25wov-muv19-read-only-offline-rerun-preflight-comparison-engine.ipd.md`) is in `.aw/records/plans/executed/` with `- Status: executed` and all validation items passing.
  - Execution state: pending

- [ ] E-03 CONFIRM 98dek-nut35 REACHED executed
  - Depends on: E-02
  - Expected outcome: Child plan `98dek-nut35` (`20261121-repro-check-03-98dek-nut35-cli-and-tui-integration-for-reproducibility-assessment-and-p.ipd.md`) is in `.aw/records/plans/executed/` with `- Status: executed` and all validation items passing.
  - Execution state: pending

- [ ] E-04 CONFIRM 49quj-wih52 REACHED executed
  - Depends on: E-03
  - Expected outcome: Child plan `49quj-wih52` (`20261121-repro-check-04-49quj-wih52-documentation-sync-subpackage-guard-and-whole-set-validation.ipd.md`) is in `.aw/records/plans/executed/` with `- Status: executed` and all validation items passing.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `27var-nob93` | `20261121-repro-check-01-27var-nob93-shared-reproducibility-evidence-model-and-recorded-gap-analy.ipd.md` | Adds structured parent hydration reporting (`src/pubrun/report/utils.py::hydrate_manifest_with_report`), creates the shared reproducibility evidence model (`src/pubrun/report/reproducibility.py`) with recorded-manifest gap analysis across all seven structured evidence categories, integrates `src/pubrun/report/checks.py::manifest_findings` with it, and adds unit tests. | none |
| 02 | `25wov-muv19` | `20261121-repro-check-02-25wov-muv19-read-only-offline-rerun-preflight-comparison-engine.ipd.md` | Adds shared Python Enhancement Proposal (PEP) 503 package normalization and lookup helpers in `src/pubrun/capture/packages.py`, implements read-only offline preflight comparison (`src/pubrun/report/reproducibility.py::compare_with_current_environment`), wires `assess_run(preflight=...)` and `should_fail_strict` through `src/pubrun/report/checks.py`, and adds preflight unit and side-effect tests. | 01 |
| 03 | `98dek-nut35` | `20261121-repro-check-03-98dek-nut35-cli-and-tui-integration-for-reproducibility-assessment-and-p.ipd.md` | Wires shared assessment and opt-in `--preflight` into `pubrun inspect`, `pubrun rerun`, `pubrun show`, and the TUI (`RunDetailsView`, `ActionsPanel` with separate `#lbl-rerun-advisory` and `format_redacted_rerun_advisory`), adds `--strict` and `--fail-on` exit options (plus exit code `2` on invalid `rerun` flag combinations without `--preflight` and lock-file fallback) without breaking default exit, `NO_COLOR`, or piping contracts, and adds CLI and TUI tests. | 02 |
| 04 | `49quj-wih52` | `20261121-repro-check-04-49quj-wih52-documentation-sync-subpackage-guard-and-whole-set-validation.ipd.md` | Updates `docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, and `docs/api.md` (zero added em or en dashes), guards `pubrun.report.reproducibility` and six-mode import isolation in `tests/test_report_subpackage_integrity.py`, adds end-to-end tests for all eight `66gir-rir63` scenarios, and runs `pytest tests/ -v`, `tests/test_manifest_schema.py`, and `python3 scripts/sanitize_paths.py --check --all`. | 03 |

## Completion criteria (the whole Set is done only when)

- The shared reproducibility evidence model distinguishes `observed`, `inferred`, `asserted`, `inherited`, `unavailable`, and `not_checked` evidence across all seven structured categories (`source`, `runtime`, `dependencies`, `inputs_outputs`, `capture_completeness`, `parent_metadata`, `invocation`) without an unexplained numerical score. Owner: `27var-nob93`
- Parent metadata (`meta_ref`) assessment evaluates snapshot availability, policy rules, age, and identity against the child run, and distinguishes inherited sections from direct child observations. It never treats script modification time (`mtime`) alone as proof of matching dependencies, and handles missing, moved, blocked, or invalid snapshots without inventing completeness. Owner: `27var-nob93`
- Explicitly invoked preflight comparison runs read-only and offline over supported recorded evidence only (Python and platform, package versions, source state, accessible input identity, working directory, and redaction). It separates material mismatches from incidental or portability differences and unknowns, provides `should_fail_strict`, and never executes recorded commands, installs packages, fetches data, or mutates seeds or files. Owner: `25wov-muv19`
- CLI (`pubrun inspect`, `pubrun rerun`, `pubrun show`), TUI (`RunDetailsView`, `ActionsPanel`), and `--json` output consume the single shared assessment model, explain the highest-value next step, and state the non-guarantee disclaimer. Optional `--strict` and `--fail-on` exit behavior (including exit code `2` on invalid `rerun` flag combinations without `--preflight` and lock-file fallback) keeps default exit codes, `NO_COLOR` accessibility, and `pubrun rerun` stdout piping backwards compatible. Owner: `98dek-nut35`
- Documentation (`docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/api.md`, with zero added em or en dashes), six-mode subpackage import-isolation guards, all eight scenario examples from `66gir-rir63`, `tests/test_manifest_schema.py`, `python3 scripts/sanitize_paths.py --check --all`, and the full `pytest tests/ -v` suite pass with captured output. Owner: `49quj-wih52`

## Cross-IPD validation

- Verify that `src/pubrun/report/checks.py::manifest_findings` and `src/pubrun/report/reproducibility.py::assess_run` (`preflight=False`) produce consistent finding codes and evidence categories with no duplicate package resolution or schema loading. Owner: `25wov-muv19`
- Verify that CLI (`pubrun inspect --json`, `pubrun inspect --preflight --json`, `pubrun rerun --preflight --json`), `pubrun show`, and the TUI formatter all consume `pubrun.report.reproducibility` and agree on categories, findings, and next actions. Owner: `98dek-nut35`
- Verify that `import pubrun` under every import mode (`auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal`) never imports `pubrun.report.checks` or `pubrun.report.reproducibility`, while `pubrun.report.reproducibility` remains importable alongside callable `pubrun.report()`. Owner: `49quj-wih52`
- Verify that all eight backlog scenarios (adequate recorded evidence with non-guarantee disclaimer, dirty source without recorded diff, missing dependencies, package mismatch, missing or changed input, redacted arguments, unavailable parent snapshot, and partial or failed capture) pass end-to-end through the real CLI and Python application programming interface (API) alongside the full `pytest tests/ -v` suite. Owner: `49quj-wih52`

## Deferred / out of scope (with reason)

- Manifest schema changes (`schemas/manifest.schema.json`): deferred; `66gir-rir63` reads existing manifest v1.0 fields and degrades honestly on older or sparse manifests while consuming optional richer fields from sibling items `81xor-yub15` (Set `dep-capture`, orchestrator `59soj-wuz17`) and `75yof-zab97` (Set `file-prov`, orchestrator `30guv-wiw27`) when present.
  - Carrier-Declined: backlog item 66gir-rir63 does not require manifest schema changes; sibling schema extensions are owned separately by Sets dep-capture (59soj-wuz17) and file-prov (30guv-wiw27).
- Automatic environment restoration, package installation, data fetching, random-seed modification, and automatic replay of historical commands: explicitly prohibited by `66gir-rir63`.
  - Carrier-Declined: explicitly prohibited by backlog item 66gir-rir63.
- Hosted services, schedulers, web dashboards, and mandatory scientific-framework dependencies: explicitly prohibited by `66gir-rir63`.
  - Carrier-Declined: explicitly prohibited by backlog item 66gir-rir63.
- Multi-operating-system (OS) and multi-Python continuous integration (CI) matrix execution (`ubuntu-latest`, `ubuntu-24.04`, `windows-latest`, `macos-latest` across Python 3.8 through 3.14 in `.github/workflows/ci.yml`): cannot be executed inside a single local Linux worktree and must pass on pull request or push before release; noted explicitly by `49quj-wih52`.
  - Carrier-Declined: executed automatically by GitHub Actions CI (.github/workflows/ci.yml) on pull request or push; unavailable in a single local Linux worktree.

## Scope check

- Over-scope: none. Every child plan maps directly to requirements in `66gir-rir63` without modifying manifest capture on the `import pubrun` hot path or adding runtime dependencies.
- Under-scope: none. All six implementation guidance items, all five acceptance-criteria bullets, and all shared documentation and validation requirements in `66gir-rir63` are assigned to child plans `27var-nob93`, `25wov-muv19`, `98dek-nut35`, and `49quj-wih52`.

## Required tests / validation

This orchestrator plan runs no tests directly. Whole-Set validation is performed by its child plans:

- Child `27var-nob93` runs `pytest tests/test_reproducibility_assessment.py tests/test_checks_commands.py tests/test_profile_deprecation.py tests/test_reports.py tests/test_hpc_hydration_e2e.py tests/test_quality.py -v` and a fresh-subprocess import-isolation check.
- Child `25wov-muv19` runs `pytest tests/test_reproducibility_preflight.py tests/test_reproducibility_assessment.py tests/test_capture_engines.py tests/test_checks_commands.py -v` (including read-only, offline, and no-replay tests) and a fresh-subprocess import-isolation check.
- Child `98dek-nut35` runs `pytest tests/test_checks_commands.py tests/test_cli.py tests/test_tui.py tests/test_reports.py tests/test_show_sections.py -v` and a fresh-subprocess import-isolation check.
- Child `49quj-wih52` runs `pytest tests/test_report_subpackage_integrity.py tests/test_reproducibility_e2e.py tests/test_manifest_schema.py -v`, the full `pytest tests/ -v` suite, `python3 scripts/sanitize_paths.py --check --all`, six-mode import-isolation verification, and the diff-scoped em/en dash check over updated documentation.

## Open questions

### OQ-01: Future coordination with sibling backlog items `81xor-yub15`, `75yof-zab97`, and `87xik-fey67`

- Blocking: no
- Status: resolved
- Owner: plan author (confirmed by evidence 2026-11-21)
- Resolution or deferral rationale: Backlog item `66gir-rir63` states that reproducibility assessment must ship using existing manifest fields without blocking on sibling improvements (`81xor-yub15` for dependency capture, `75yof-zab97` for external file registration and hashing guarantees, `87xik-fey67` for timing accuracy). Child plans `27var-nob93` and `25wov-muv19` read existing manifest fields first and inspect optional richer fields defensively if present. RESOLVED 2026-11-21 by evidence via /askme: Confirmed per backlog item `66gir-rir63` and the user's `30guv-wiw27` OQ-01 approval (`evidence_source`, `hash_status`) that `repro-check` ships without cross-Set blocking and inspects optional richer fields defensively.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition) (as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Confirm `.aw/records/plans/executed/20261121-repro-check-01-27var-nob93-shared-reproducibility-evidence-model-and-recorded-gap-analy.ipd.md` exists with `- Status: executed`, all `E-*` marked `performed`, all `V-*` marked `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Confirm `.aw/records/plans/executed/20261121-repro-check-02-25wov-muv19-read-only-offline-rerun-preflight-comparison-engine.ipd.md` exists with `- Status: executed`, all `E-*` marked `performed`, all `V-*` marked `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Confirm `.aw/records/plans/executed/20261121-repro-check-03-98dek-nut35-cli-and-tui-integration-for-reproducibility-assessment-and-p.ipd.md` exists with `- Status: executed`, all `E-*` marked `performed`, all `V-*` marked `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Confirm `.aw/records/plans/executed/20261121-repro-check-04-49quj-wih52-documentation-sync-subpackage-guard-and-whole-set-validation.ipd.md` exists with `- Status: executed`, all `E-*` marked `performed`, all `V-*` marked `pass`, and `aw ipd lint --phase post-transition` exits 0 on it.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This orchestrator plan coordinates Set `repro-check` (`27var-nob93`, `25wov-muv19`, `98dek-nut35`, `49quj-wih52`) and executes no application code directly.

Execution contract:
1. Open questions: all open questions (`OQ-01`) are resolved by evidence; execution of this Set requires explicit human approval (`- Status: approved`).
2. Scope declaration: `- Scope-Paths:` records the union of files modified by child plans `27var-nob93`, `25wov-muv19`, `98dek-nut35`, and `49quj-wih52`; this orchestrator executes no application code directly and adds no non-confirmation checklist items.
3. Honesty rule (HARD MUST): confirm child completion only by inspecting the executed child plan files on disk and running `aw ipd lint --phase post-transition`, pasting actual runner output and exit codes into each `V-*` `Observed evidence:` field; never claim a child reached `executed` without verifying its file state.
4. Commit and push discipline: retire this orchestrator via `aw commit` path-scoped to its moved plan file (or let the `aw` runner retire it); never use `git add -A`, `git add .`, or `git commit -a`; never push without explicit human authorization.
5. Lifecycle transition on completion: once all four child plans (`27var-nob93`, `25wov-muv19`, `98dek-nut35`, `49quj-wih52`) reach `executed` on disk, this orchestrator must reach `.aw/records/plans/executed/` with `- Status: executed` through `aw ipd finalize`. Under an `aw` runner, the runner automatically retires the orchestrator once every child is `executed` and coverage passes; in standalone execution, run `aw ipd finalize 83pih-ted52` directly. Never hand-roll a raw `git mv` to `.aw/records/plans/executed/`.
