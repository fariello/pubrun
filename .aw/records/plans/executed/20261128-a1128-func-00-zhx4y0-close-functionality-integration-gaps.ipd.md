# IPD: Close functionality integration gaps

- Date: 2026-11-28
- Kind: orchestrator
- Concern: functionality
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/report/crash_diag.py, src/pubrun/report/diagnostics.py, src/pubrun/report/reproducibility.py, src/pubrun/__main__.py, src/pubrun/status.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/diff.py, tests/test_reconcile_consumers.py, tests/test_exec_consumers.py, tests/test_tui.py, docs/configuration.md, docs/api.md, docs/cli.md, docs/functional_spec.md, docs/hpc.md, README.md
- Item-Dependencies: executed:scycky, executed:h3m06z, executed:cs3zg3
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: ed399de55c45caf0e189fe6edb4397b541fa5ad6f9367774e3a6c8e97ed5cd46
- Coverage-Checked: 2026-11-30 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: feature
- Priority: high
- Set: a1128-func
- Order: 0
- Highest E allocated: 03
- Author: Antigravity
- Id: zhx4y0

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set a1128-func reached executed, so the runner (run run-20261130T045423Z-3023925) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: scycky, h3m06z, cs3zg3.
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-30 /plan-review (Antigravity (Gemini 4 Neon (High))): APPROVE WITH REVISIONS APPLIED; PR-201, PR-202, PR-203
- 2026-11-30 coverage pass (aw oc run): fingerprint ed399de55c45, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 coverage pass (aw oc run): fingerprint d414f1b2307f, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 /plan-review (Gemini 4 Neon (Low)): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003
- 2026-11-29 coverage pass (aw oc run): fingerprint 585f9f814b48, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-28 /assess functionality (Antigravity): assessed; proposed 8 changes across 3 child Implementation Plan Documents (IPDs) (`scycky`, `h3m06z`, `cs3zg3`).

## Goal

Close the eight verified end-to-end functionality integration gaps (`FUNC-01` through `FUNC-08`) identified during the 2026-11-28 `/assess functionality` pass and detailed in child Implementation Plan Documents (IPDs) `scycky`, `h3m06z`, and `cs3zg3`: integrate High-Performance Computing (HPC) and local `reconciliation.json` sidecars across `inspect`, `show`, `assess_run`, and `clean` (`scycky`), close `pubrun exec` Command-Line Interface (CLI), offline preflight, `--info`, and Terminal User Interface (TUI) parity gaps (`h3m06z`), and align user-facing documentation with shipped features (`cs3zg3`).

This orchestrator performs no implementation work itself. The runner retires it once all three child IPDs reach `executed`.

### Execution sequence diagram

```mermaid
flowchart LR
    O1["Order 01 (scycky): Reconciliation consumers (inspect, show, clean)"]
    O2["Order 02 (h3m06z): exec CLI, preflight, --info, and TUI parity"]
    O3["Order 03 (cs3zg3): Docs, configuration, CLI, HPC, and README sync"]
    O0["Order 00 (zhx4y0): Orchestrator retirement"]

    O1 -->|"executed:scycky"| O2
    O1 -->|"executed:scycky"| O3
    O2 -->|"executed:h3m06z"| O3
    O3 -->|"all children executed"| O0
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Child IPD completion confirmations

- [ ] E-01 CONFIRM scycky REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `scycky` (`20261128-a1128-func-01-scycky-integrate-reconciliation-sidecars-into-inspect-show-and-clea.ipd.md`) reaches terminal status `executed` under `.aw/records/plans/executed/`.
  - Execution state: pending
- [ ] E-02 CONFIRM h3m06z REACHED executed
  - Depends on: E-01
  - Expected outcome: Child IPD `h3m06z` (`20261128-a1128-func-02-h3m06z-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md`) reaches terminal status `executed` under `.aw/records/plans/executed/`.
  - Execution state: pending
- [ ] E-03 CONFIRM cs3zg3 REACHED executed
  - Depends on: E-01, E-02
  - Expected outcome: Child IPD `cs3zg3` (`20261128-a1128-func-03-cs3zg3-align-configuration-cli-api-hpc-and-readme-documentation-wit.ipd.md`) reaches terminal status `executed` under `.aw/records/plans/executed/`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `scycky` | `.aw/records/plans/pending/20261128-a1128-func-01-scycky-integrate-reconciliation-sidecars-into-inspect-show-and-clea.ipd.md` | Integrates `reconciliation.json` sidecars into crash diagnostics (`pubrun inspect`, `--last-failed`), `pubrun show`, reproducibility assessment, and `pubrun clean` (`FUNC-01`, `FUNC-05`). | none |
| 02 | `h3m06z` | `.aw/records/plans/pending/20261128-a1128-func-02-h3m06z-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md` | Adds `sample_hash` to `pubrun exec --file-level`, adds `exec` executable/container verification to `--preflight`, fixes TUI rerun/details/diff parity, and adds `force_console` to `pubrun --info` (`FUNC-02`, `FUNC-03`, `FUNC-04`, `FUNC-08`). | `executed:scycky` |
| 03 | `cs3zg3` | `.aw/records/plans/pending/20261128-a1128-func-03-cs3zg3-align-configuration-cli-api-hpc-and-readme-documentation-wit.ipd.md` | Aligns `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/hpc.md`, and `README.md` with shipped features and runs the final whole-Set test suite (`FUNC-06`, `FUNC-07`, plus doc sync for `FUNC-02` and `FUNC-05`). | `executed:scycky`, `executed:h3m06z` |

## Completion criteria (the whole Set is done only when)

- `pubrun inspect` (including `--last-failed`), `pubrun show` (text and `--json`), `assess_run`, and `pubrun clean` honor valid `reconciliation.json` sidecars without mutating `manifest.json` (applying the human-resolved `ll3flk` OQ-01 Option 1 rule for remote-lock cleanup: valid `high`-confidence sidecar with matching `run_id`), with end-to-end outcome tests passing. Owner: `scycky`
- `pubrun exec --file-level sample_hash`, `pubrun inspect --preflight` executable/container checks for `exec` runs, `pubrun --info` (`force_console`), and TUI rerun/details/diff parity are implemented and verified by behavioral tests and `mypy`. Owner: `h3m06z`
- `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/hpc.md`, and `README.md` match all shipped flags, `default.toml` keys, and reconciliation cleanup semantics, with zero em or en dashes in user-facing documentation and the full `pytest` suite passing. Owner: `cs3zg3`

## Cross-IPD validation

- Verify no merge regressions across shared modules (`src/pubrun/__main__.py` and `src/pubrun/report/reproducibility.py`) edited by `scycky` and `h3m06z` by running the combined test suites for reconciliation, `exec` consumers, crash diagnostics, reproducibility, and TUI plus `mypy`. Owner: `h3m06z`
- Verify cross-document parity between code/config (`src/pubrun/resources/default.toml`, `src/pubrun/__main__.py`, `src/pubrun/status.py`) and updated docs (`docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/hpc.md`, `README.md`) via a section-scoped key audit, a Unicode em/en-dash check, and a full `pytest` pass over the integrated codebase. Owner: `cs3zg3`
- Cross-Set pending plan overlaps, for reference (handled solely by each child's own overlap rule when it runs):
  - Owner `scycky` (its cross-cutting rule 5): `ll3flk` (Set `a1128-usecase`) and `jgjmr4` E-03 (Set `a1128-bugs`) propose overlapping edits in `crash_diag.py`, `diagnostics.py`, `status.py`, and `__main__.py`.
  - Owner `h3m06z` (its cross-Set sibling overlap rule): `1vjfcg` (Set `a1128-usecase`) overlaps `--file-level sample_hash` and `entrypoint_executable` preflight; `ogpfbh` (Set `a1128-usecase`) and `yr2aww` (Set `a1128-bugs`) overlap `_build_rerun_command`; `ll3flk` and `ogpfbh` overlap `RunDetailsView`; `ycln5u` (Set `a1128-uiux`) overlaps `DiffView` regression deltas.
  - Owner `cs3zg3` (its Spec / documentation sync): `ll3flk` and `1vjfcg` also update `docs/cli.md`, `docs/functional_spec.md`, and `docs/hpc.md` if executed first.

## Deferred / out of scope (with reason)

- `FUNC-09` (`pubrun.diff()` Python Application Programming Interface (API) regression-delta parity, Low severity, Remediation Risk: Medium-High on complexity): extending `pubrun.diff()`'s return structure affects public API compatibility for callers unpacking its five-key dictionary; deferred to a dedicated API design decision.
  - Carrier-Declined: Public API schema extension requires a dedicated design decision rather than an ad-hoc functionality fix; intentionally not scheduled in this Set.
- `FUNC-10` (Roadmap and schema-reserved items: `[capture.determinism]`, `register_metadata()`, plugin/extension model, `config.source_files`, Windows process-tree metrics; Low severity, Remediation Risk: High on complexity): each is a multi-module feature epic honestly documented as reserved or planned; deferred to dedicated feature specifications (`register_metadata()` is also tracked by open backlog item `nwua8b` and Windows process-tree metrics by `nifmdx`).
  - Carrier-Declined: Each item is a multi-module roadmap epic intentionally left unscheduled until prioritized by the maintainer.

## Scope check

- Over-scope: none. Every child IPD addresses only verified findings classified Low or Medium Remediation Risk under `.aw/system/workflows/release-review/fix-decision-policy.md`.
- Under-scope: none. All eight proposed findings (`FUNC-01` through `FUNC-08`) are explicitly assigned to `scycky`, `h3m06z`, or `cs3zg3`, and the two deferred findings (`FUNC-09`, `FUNC-10`) are documented with rationale above.

## Required tests / validation

This orchestrator plan runs no tests directly. Child `scycky` runs the targeted reconciliation and consumer `pytest` suites; child `h3m06z` runs the combined `exec`, TUI, reproducibility, and reconciliation `pytest` suites plus `mypy`; and child `cs3zg3` performs whole-Set validation (section-scoped `default.toml`-to-`docs/configuration.md` key-coverage audit, Unicode em/en-dash check, and full `python -m pytest`) after both `scycky` and `h3m06z` reach `executed`.

## Open questions

None. All blocking design questions are resolved by existing repository contracts (`schemas/reconciliation.schema.json`, `schemas/manifest.schema.json`, `src/pubrun/resources/default.toml`, and `docs/functional_spec.md`) and the human maintainer's 2026-11-29 `ll3flk` OQ-01 Option 1 decision (`high`-confidence valid sidecar with matching `run_id` for `pubrun clean`).

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition) (as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep scycky` and `grep -E "^- Status:|^- Result:" <that file>`, showing `20261128-a1128-func-01-scycky-integrate-reconciliation-sidecars-into-inspect-show-and-clea.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed` and every `V-*` item marked `pass`.
  - Observed evidence:
  - Result: pending
- [ ] V-02 validates E-02
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep h3m06z` and `grep -E "^- Status:|^- Result:" <that file>`, showing `20261128-a1128-func-02-h3m06z-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed` and every `V-*` item marked `pass`.
  - Observed evidence:
  - Result: pending
- [ ] V-03 validates E-03
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep cs3zg3` and `grep -E "^- Status:|^- Result:" <that file>`, showing `20261128-a1128-func-03-cs3zg3-align-configuration-cli-api-hpc-and-readme-documentation-wit.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed` and every `V-*` item marked `pass`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not execute this Set until a human approves this orchestrator and its child IPDs (or runs `aw ipd set approved` for the Set) with all blocking open questions resolved. Each child IPD must be executed under the repository execution contract:
1. Work within `- Scope-Paths:` (any out-of-scope edit or unmodified declared path must be justified at finalize time with `--scope-reason` / `--scope-ack`).
2. You MUST paste the actual runner output for every test and validation command (never claim success without running it), with no code-pinning tests.
3. Commit only scoped paths via `aw commit <plan> -- <paths>` and never push.
4. Complete the lifecycle transition through `aw ipd finalize` (never a hand-rolled `git mv` to `.aw/records/plans/executed/`): when running under a runner (`aw oc run` / `aw agy run`), the runner retires this orchestrator automatically once all three children (`scycky`, `h3m06z`, `cs3zg3`) reach `executed`; in a standalone execution, the executor runs `aw ipd finalize zhx4y0` after all three children reach `executed`.
