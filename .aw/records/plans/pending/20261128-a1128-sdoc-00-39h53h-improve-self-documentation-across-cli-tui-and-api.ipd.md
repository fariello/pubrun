# IPD: Improve self-documentation across CLI, TUI, and API

- Date: 2026-11-28
- Kind: orchestrator
- Concern: self-documentation
- Scope: whole project (pubrun)
- Scope-Paths: none
- Item-Dependencies: executed:3x0j7d, executed:ykk38s, executed:499yzi, executed:x4ggi3
- Status: to-review
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: 50a295061eec2dc199117f92607a145c673798fed53b4a24957032080e2e41f7
- Coverage-Checked: 2026-11-29 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: feature
- Priority: medium
- Set: a1128-sdoc
- Order: 0
- Highest E allocated: 04
- Author: Antigravity
- Id: 39h53h

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 coverage pass (aw oc run): fingerprint 50a295061eec, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-29 coverage pass (aw oc run): fingerprint 9a3dc9a11c2e, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-28 /assess self-documentation (Antigravity): assessed; proposed 8 changes across 4 child IPDs (1 finding deferred)

## Goal

Coordinate four focused child Implementation Plan Documents (IPDs) that close eight verified self-documentation gaps across the `pubrun` Command-Line Interface (CLI), Terminal User Interface (TUI), and public Python Application Programming Interface (API) so new and experienced users can learn the product from in-product help, labels, errors, empty states, and docstrings without consulting external documentation.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. This orchestrator performs no direct repository edits; all work is delegated to the four child IPDs listed in `## Child IPDs, sequence, and dependencies`. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Coordinate child IPD execution

- [ ] E-01 CONFIRM 3x0j7d REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `3x0j7d` (Order 01) reaches `executed` status with CLI help, `exec` flags, onboarding, and `--info` improvements verified.
  - Execution state: pending

- [ ] E-02 CONFIRM ykk38s REACHED executed
  - Depends on: E-01
  - Expected outcome: Child plan `ykk38s` (Order 02) reaches `executed` status with actionable CLI error and empty-state guidance verified.
  - Execution state: pending

- [ ] E-03 CONFIRM 499yzi REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `499yzi` (Order 03) reaches `executed` status with TUI labels, unredacted-archive warning, empty states, and keybinding help verified.
  - Execution state: pending

- [ ] E-04 CONFIRM x4ggi3 REACHED executed
  - Depends on: E-01, E-02, E-03
  - Expected outcome: Child plan `x4ggi3` (Order 04) reaches `executed` status with public Python API docstrings completed and whole-Set `pytest` and `mypy` checks passing.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `3x0j7d` | `.aw/records/plans/pending/20261128-a1128-sdoc-01-3x0j7d-clarify-cli-help-exec-flags-onboarding-and-info-output.ipd.md` | Fixes `pubrun exec --file-level` (`sample_hash`) and `--dir` help (SD-01); clarifies `diff`, `bench`, and `report` `--help` strings (SD-02); aligns CLI first-run onboarding with `pubrun exec` (SD-03); clarifies `pubrun --info` output (SD-05). | none |
| 02 | `ykk38s` | `.aw/records/plans/pending/20261128-a1128-sdoc-02-ykk38s-make-cli-error-and-empty-state-messages-actionable.ipd.md` | Makes CLI error and empty-state messages actionable across `_format_no_runs_error`, `_run_diff`, `_run_report`, `_run_bundle`, and `print_resources_report` (SD-04; unknown-command suggestions deferred to `26vvpj`). | `executed:3x0j7d` |
| 03 | `499yzi` | `.aw/records/plans/pending/20261128-a1128-sdoc-03-499yzi-improve-tui-labels-archive-warning-empty-states-and-help.ipd.md` | Clarifies TUI `ConfigPanel` labels and legacy `auto_start` warning (SD-06); adds unredacted-archive warning, missing-action toasts, table/log empty states, `pubrun exec` onboarding step, and navigation help in TUI (SD-03, SD-07). | none |
| 04 | `x4ggi3` | `.aw/records/plans/pending/20261128-a1128-sdoc-04-x4ggi3-complete-public-python-api-docstrings-and-validate-set.ipd.md` | Completes public Python API docstrings and examples (`core.py`, `tracker.py`, `noconsole.py`, `report/__init__.py`) (SD-08) and runs whole-Set `pytest` and cross-platform `mypy` validation. | `executed:3x0j7d`, `executed:ykk38s`, `executed:499yzi` |

```mermaid
flowchart TD
    C1["Order 01 (3x0j7d): CLI help, exec flags, onboarding, and --info"]
    C2["Order 02 (ykk38s): Actionable CLI errors and empty states"]
    C3["Order 03 (499yzi): TUI labels, archive warning, empty states, and help"]
    C4["Order 04 (x4ggi3): Public API docstrings and whole-Set validation"]
    ORCH["Order 00 (39h53h): Orchestrator completion"]

    C1 --> C2
    C2 --> C4
    C3 --> C4
    C1 --> C4
    C4 --> ORCH
```

## Completion criteria (the whole Set is done only when)

- `pubrun exec --file-level` accepts `sample_hash`, `pubrun exec --dir` help describes writing rather than scanning, `diff`/`bench`/`report` help strings explain flag interactions, CLI onboarding includes `pubrun exec`, and `pubrun --info` clarifies live-probe and console-capture state. Owner: `3x0j7d`.
- CLI empty-state and error paths (`show`, `diff`, `bundle`, `combined`, and `res`/`cpu`/`mem`) provide concrete recovery hints (unknown-command suggestions deferred to `26vvpj`). Owner: `ykk38s`.
- TUI `ConfigPanel`, `ActionsPanel`, `RunDetailsView`, `LogViewer`, and `KeybindHelpModal` expose clear option labels, unredacted-archive guidance, empty-state explanations, and navigation shortcuts. Owner: `499yzi`.
- Public Python API docstrings (`get_current_run`, `print`, `stop`, `subprocess`, `Run`, `noconsole`, `report`) include clear descriptions and worked examples, and the combined test suite (`python -m pytest`) and three-platform type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) pass on the integrated HEAD. Owner: `x4ggi3`.

## Cross-IPD validation

- Verify that CLI onboarding wording in `3x0j7d` (`src/pubrun/__main__.py`, `src/pubrun/status.py`) and TUI onboarding wording in `499yzi` (`src/pubrun/tui/widgets/details.py`) both mention `import pubrun` and `pubrun exec -- <command>`, and confirm no CLI/TUI/API regressions across the integrated repository by running the full `pytest` suite and three-platform `mypy` checks. Owner: `x4ggi3`.

## Deferred / out of scope (with reason)

- **SD-04 unknown-command sorting and close-match suggestions (`_SubcommandAwareArgumentParser.error`)**: Deferred from `ykk38s` to sibling plan `26vvpj` (Set `a1128-uiux`, `UX-12`, E-01) to avoid conflicting edits to the same parser error handler.
  - Carrier: 26vvpj
- **SD-09 (Unify root `import pubrun` vs submodule `pubrun.report` binding)**: Deferred. Remediation Risk: **Medium-High** on the **functionality** axis. Changing `src/pubrun/__init__.py` to eagerly bind `pubrun.report` to `CallableModule` risks violating cold-import latency budgets and import-isolation invariants for `pubrun.report.*` submodules. Safe partial mitigation is assigned to `x4ggi3` (expand the `src/pubrun/report/__init__.py` module docstring with a worked `pubrun.report(name, data)` example).
  - Carrier-Declined: mitigated via `x4ggi3` E-03 docstring improvement in `src/pubrun/report/__init__.py`; unifying root vs submodule binding is declined due to cold-import latency and import-isolation constraints.
- External repository documentation (`docs/*.md`, `README.md`) is out of scope for the `self-documentation` lens except where runtime product text itself changes.
  - Carrier-Declined: out of scope for the `self-documentation` lens; external documentation is covered by the `documentation` lens.

## Scope check

- Over-scope: none. Every child item traces directly to verified findings SD-01 through SD-08.
- Under-scope: none. All Low-risk findings from the assessment are assigned to child plans; only SD-09 is deferred with a named Remediation-Risk axis and safe mitigation.

## Required tests / validation

This orchestrator plan runs no tests directly. Child plan `x4ggi3` performs the whole-Set validation (`python -m pytest` and `mypy`, `mypy --platform win32`, `mypy --platform darwin`) after `3x0j7d`, `ykk38s`, and `499yzi` reach `executed`.

## Open questions

None.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Confirm `.aw/records/plans/executed/20261128-a1128-sdoc-01-3x0j7d-clarify-cli-help-exec-flags-onboarding-and-info-output.ipd.md` exists with `- Status: executed` and all `V-*` results marked `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Confirm `.aw/records/plans/executed/20261128-a1128-sdoc-02-ykk38s-make-cli-error-and-empty-state-messages-actionable.ipd.md` exists with `- Status: executed` and all `V-*` results marked `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Confirm `.aw/records/plans/executed/20261128-a1128-sdoc-03-499yzi-improve-tui-labels-archive-warning-empty-states-and-help.ipd.md` exists with `- Status: executed` and all `V-*` results marked `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Confirm `.aw/records/plans/executed/20261128-a1128-sdoc-04-x4ggi3-complete-public-python-api-docstrings-and-validate-set.ipd.md` exists with `- Status: executed`, all `V-*` results marked `pass`, and pasted passing whole-Set `pytest` and `mypy` output.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This orchestrator and its four child IPDs require explicit human review and approval (`Status: approved`) before execution. No application code, tests, or documentation were modified during this assessment. Once all four child IPDs reach `executed`, retire this orchestrator through the standard lifecycle transition into `.aw/records/plans/executed/` without modifying project files directly.
