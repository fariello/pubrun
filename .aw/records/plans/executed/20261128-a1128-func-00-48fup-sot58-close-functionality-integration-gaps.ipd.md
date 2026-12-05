---
id: 48fup-sot58
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/48fup-sot58.jsonl; use `aw show 48fup-sot58`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Close functionality integration gaps

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

functionality

## Scope

whole project (pubrun)

## Goal

Close the eight verified end-to-end functionality integration gaps (`FUNC-01` through `FUNC-08`) identified during the 2026-11-28 `/assess functionality` pass and detailed in child Implementation Plan Documents (IPDs) `53yep-dov19`, `72bop-ruw96`, and `96dof-muv52`: integrate High-Performance Computing (HPC) and local `reconciliation.json` sidecars across `inspect`, `show`, `assess_run`, and `clean` (`53yep-dov19`), close `pubrun exec` Command-Line Interface (CLI), offline preflight, `--info`, and Terminal User Interface (TUI) parity gaps (`72bop-ruw96`), and align user-facing documentation with shipped features (`96dof-muv52`).

This orchestrator performs no implementation work itself. The runner retires it once all three child IPDs reach `executed`.

### Execution sequence diagram

```mermaid
flowchart LR
    O1["Order 01 (53yep-dov19): Reconciliation consumers (inspect, show, clean)"]
    O2["Order 02 (72bop-ruw96): exec CLI, preflight, --info, and TUI parity"]
    O3["Order 03 (96dof-muv52): Docs, configuration, CLI, HPC, and README sync"]
    O0["Order 00 (48fup-sot58): Orchestrator retirement"]

    O1 -->|"executed:53yep-dov19"| O2
    O1 -->|"executed:53yep-dov19"| O3
    O2 -->|"executed:72bop-ruw96"| O3
    O3 -->|"all children executed"| O0
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Child IPD completion confirmations

- [ ] E-01 CONFIRM 53yep-dov19 REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `53yep-dov19` (`20261128-a1128-func-01-53yep-dov19-integrate-reconciliation-sidecars-into-inspect-show-and-clea.ipd.md`) reaches terminal status `executed` under `.aw/records/plans/executed/`.
  - Execution state: pending
- [ ] E-02 CONFIRM 72bop-ruw96 REACHED executed
  - Depends on: E-01
  - Expected outcome: Child IPD `72bop-ruw96` (`20261128-a1128-func-02-72bop-ruw96-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md`) reaches terminal status `executed` under `.aw/records/plans/executed/`.
  - Execution state: pending
- [ ] E-03 CONFIRM 96dof-muv52 REACHED executed
  - Depends on: E-01, E-02
  - Expected outcome: Child IPD `96dof-muv52` (`20261128-a1128-func-03-96dof-muv52-align-configuration-cli-api-hpc-and-readme-documentation-wit.ipd.md`) reaches terminal status `executed` under `.aw/records/plans/executed/`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `53yep-dov19` | `.aw/records/plans/pending/20261128-a1128-func-01-53yep-dov19-integrate-reconciliation-sidecars-into-inspect-show-and-clea.ipd.md` | Integrates `reconciliation.json` sidecars into crash diagnostics (`pubrun inspect`, `--last-failed`), `pubrun show`, reproducibility assessment, and `pubrun clean` (`FUNC-01`, `FUNC-05`). | none |
| 02 | `72bop-ruw96` | `.aw/records/plans/pending/20261128-a1128-func-02-72bop-ruw96-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md` | Adds `sample_hash` to `pubrun exec --file-level`, adds `exec` executable/container verification to `--preflight`, fixes TUI rerun/details/diff parity, and adds `force_console` to `pubrun --info` (`FUNC-02`, `FUNC-03`, `FUNC-04`, `FUNC-08`). | `executed:53yep-dov19` |
| 03 | `96dof-muv52` | `.aw/records/plans/pending/20261128-a1128-func-03-96dof-muv52-align-configuration-cli-api-hpc-and-readme-documentation-wit.ipd.md` | Aligns `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/hpc.md`, and `README.md` with shipped features and runs the final whole-Set test suite (`FUNC-06`, `FUNC-07`, plus doc sync for `FUNC-02` and `FUNC-05`). | `executed:53yep-dov19`, `executed:72bop-ruw96` |

## Completion criteria (the whole Set is done only when)

- `pubrun inspect` (including `--last-failed`), `pubrun show` (text and `--json`), `assess_run`, and `pubrun clean` honor valid `reconciliation.json` sidecars without mutating `manifest.json` (applying the human-resolved `58pox-xop41` OQ-01 Option 1 rule for remote-lock cleanup: valid `high`-confidence sidecar with matching `run_id`), with end-to-end outcome tests passing. Owner: `53yep-dov19`
- `pubrun exec --file-level sample_hash`, `pubrun inspect --preflight` executable/container checks for `exec` runs, `pubrun --info` (`force_console`), and TUI rerun/details/diff parity are implemented and verified by behavioral tests and `mypy`. Owner: `72bop-ruw96`
- `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/hpc.md`, and `README.md` match all shipped flags, `default.toml` keys, and reconciliation cleanup semantics, with zero em or en dashes in user-facing documentation and the full `pytest` suite passing. Owner: `96dof-muv52`

## Cross-IPD validation

- Verify no merge regressions across shared modules (`src/pubrun/__main__.py` and `src/pubrun/report/reproducibility.py`) edited by `53yep-dov19` and `72bop-ruw96` by running the combined test suites for reconciliation, `exec` consumers, crash diagnostics, reproducibility, and TUI plus `mypy`. Owner: `72bop-ruw96`
- Verify cross-document parity between code/config (`src/pubrun/resources/default.toml`, `src/pubrun/__main__.py`, `src/pubrun/status.py`) and updated docs (`docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/hpc.md`, `README.md`) via a section-scoped key audit, a Unicode em/en-dash check, and a full `pytest` pass over the integrated codebase. Owner: `96dof-muv52`
- Cross-Set pending plan overlaps, for reference (handled solely by each child's own overlap rule when it runs):
  - Owner `53yep-dov19` (its cross-cutting rule 5): `58pox-xop41` (Set `a1128-usecase`) and `30duh-qaz42` E-03 (Set `a1128-bugs`) propose overlapping edits in `crash_diag.py`, `diagnostics.py`, `status.py`, and `__main__.py`.
  - Owner `72bop-ruw96` (its cross-Set sibling overlap rule): `68wih-fot15` (Set `a1128-usecase`) overlaps `--file-level sample_hash` and `entrypoint_executable` preflight; `85bad-mux86` (Set `a1128-usecase`) and `54ves-jes61` (Set `a1128-bugs`) overlap `_build_rerun_command`; `58pox-xop41` and `85bad-mux86` overlap `RunDetailsView`; `48cuf-zix64` (Set `a1128-uiux`) overlaps `DiffView` regression deltas.
  - Owner `96dof-muv52` (its Spec / documentation sync): `58pox-xop41` and `68wih-fot15` also update `docs/cli.md`, `docs/functional_spec.md`, and `docs/hpc.md` if executed first.

## Deferred / out of scope (with reason)

- `FUNC-09` (`pubrun.diff()` Python Application Programming Interface (API) regression-delta parity, Low severity, Remediation Risk: Medium-High on complexity): extending `pubrun.diff()`'s return structure affects public API compatibility for callers unpacking its five-key dictionary; deferred to a dedicated API design decision.
  - Carrier-Declined: Public API schema extension requires a dedicated design decision rather than an ad-hoc functionality fix; intentionally not scheduled in this Set.
- `FUNC-10` (Roadmap and schema-reserved items: `[capture.determinism]`, `register_metadata()`, plugin/extension model, `config.source_files`, Windows process-tree metrics; Low severity, Remediation Risk: High on complexity): each is a multi-module feature epic honestly documented as reserved or planned; deferred to dedicated feature specifications (`register_metadata()` is also tracked by open backlog item `36joq-vun20` and Windows process-tree metrics by `36sek-roj63`).
  - Carrier-Declined: Each item is a multi-module roadmap epic intentionally left unscheduled until prioritized by the maintainer.

## Scope check

- Over-scope: none. Every child IPD addresses only verified findings classified Low or Medium Remediation Risk under `.aw/system/workflows/release-review/fix-decision-policy.md`.
- Under-scope: none. All eight proposed findings (`FUNC-01` through `FUNC-08`) are explicitly assigned to `53yep-dov19`, `72bop-ruw96`, or `96dof-muv52`, and the two deferred findings (`FUNC-09`, `FUNC-10`) are documented with rationale above.

## Required tests / validation

This orchestrator plan runs no tests directly. Child `53yep-dov19` runs the targeted reconciliation and consumer `pytest` suites; child `72bop-ruw96` runs the combined `exec`, TUI, reproducibility, and reconciliation `pytest` suites plus `mypy`; and child `96dof-muv52` performs whole-Set validation (section-scoped `default.toml`-to-`docs/configuration.md` key-coverage audit, Unicode em/en-dash check, and full `python -m pytest`) after both `53yep-dov19` and `72bop-ruw96` reach `executed`.

## Open questions

None. All blocking design questions are resolved by existing repository contracts (`schemas/reconciliation.schema.json`, `schemas/manifest.schema.json`, `src/pubrun/resources/default.toml`, and `docs/functional_spec.md`) and the human maintainer's 2026-11-29 `58pox-xop41` OQ-01 Option 1 decision (`high`-confidence valid sidecar with matching `run_id` for `pubrun clean`).

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition) (as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 53yep-dov19` and `grep -E "^- Status:|^- Result:" <that file>`, showing `20261128-a1128-func-01-53yep-dov19-integrate-reconciliation-sidecars-into-inspect-show-and-clea.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed` and every `V-*` item marked `pass`.
  - Observed evidence:
  - Result: pending
- [ ] V-02 validates E-02
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 72bop-ruw96` and `grep -E "^- Status:|^- Result:" <that file>`, showing `20261128-a1128-func-02-72bop-ruw96-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed` and every `V-*` item marked `pass`.
  - Observed evidence:
  - Result: pending
- [ ] V-03 validates E-03
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 96dof-muv52` and `grep -E "^- Status:|^- Result:" <that file>`, showing `20261128-a1128-func-03-96dof-muv52-align-configuration-cli-api-hpc-and-readme-documentation-wit.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed` and every `V-*` item marked `pass`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not execute this Set until a human approves this orchestrator and its child IPDs (or runs `aw ipd set approved` for the Set) with all blocking open questions resolved. Each child IPD must be executed under the repository execution contract:
1. Work within `- Scope-Paths:` (any out-of-scope edit or unmodified declared path must be justified at finalize time with `--scope-reason` / `--scope-ack`).
2. You MUST paste the actual runner output for every test and validation command (never claim success without running it), with no code-pinning tests.
3. Commit only scoped paths via `aw commit <plan> -- <paths>` and never push.
4. Complete the lifecycle transition through `aw ipd finalize` (never a hand-rolled `git mv` to `.aw/records/plans/executed/`): when running under a runner (`aw oc run` / `aw agy run`), the runner retires this orchestrator automatically once all three children (`53yep-dov19`, `72bop-ruw96`, `96dof-muv52`) reach `executed`; in a standalone execution, the executor runs `aw ipd finalize 48fup-sot58` after all three children reach `executed`.
