# IPD: Improve self-documentation across CLI, TUI, and API

- Date: 2026-11-28
- Kind: orchestrator
- Concern: self-documentation
- Scope: whole project (pubrun)
- Scope-Paths: none
- Item-Dependencies: executed:3x0j7d, executed:ykk38s, executed:499yzi, executed:x4ggi3
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: 927a02915fa353bd1ce08e22cdf5fc2dd16764eda700ef241e6d7e2c5685b589
- Coverage-Checked: 2026-11-30 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: feature
- Priority: medium
- Set: a1128-sdoc
- Order: 0
- Highest E allocated: 04
- Author: Antigravity
- Id: 39h53h

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set a1128-sdoc reached executed, so the runner (run run-20261130T045423Z-3023925) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: 3x0j7d, ykk38s, 499yzi, x4ggi3.
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-30 /plan-review (Antigravity (Gemini 4 Neon (High))): APPROVE WITH REVISIONS APPLIED; PR-201, PR-202, PR-203
- 2026-11-30 coverage pass (aw oc run): fingerprint 927a02915fa3, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-30 coverage pass (aw oc run): fingerprint 231005f43233, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 coverage pass (aw oc run): fingerprint 50a295061eec, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-29 coverage pass (aw oc run): fingerprint 9a3dc9a11c2e, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-28 /assess self-documentation (Antigravity): assessed; proposed 8 changes across 4 child IPDs (1 finding deferred)

## Goal

Coordinate four focused child Implementation Plan Documents (IPDs) that close eight verified self-documentation gaps across the `pubrun` Command-Line Interface (CLI), Terminal User Interface (TUI), and public Python Application Programming Interface (API) so new and experienced users can learn the product from in-product help, labels, errors, empty states, and docstrings without consulting external documentation.

This orchestrator performs no implementation work itself. The runner retires it once all four child IPDs reach `executed`.

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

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
| 01 | `3x0j7d` | `.aw/records/plans/pending/20261128-a1128-sdoc-01-3x0j7d-clarify-cli-help-exec-flags-onboarding-and-info-output.ipd.md` | Fixes `pubrun exec --file-level` (`sample_hash`) and `--dir` help (SD-01); clarifies `diff`, `bench`, and `report` `--help` strings (SD-02); aligns CLI first-run onboarding with `pubrun exec` (SD-03); clarifies `pubrun --info` output and syncs the changed `docs/cli.md` rows (SD-05). | none |
| 02 | `ykk38s` | `.aw/records/plans/pending/20261128-a1128-sdoc-02-ykk38s-make-cli-error-and-empty-state-messages-actionable.ipd.md` | Makes CLI error and empty-state messages actionable across `_format_no_runs_error`, `_run_diff`, `_run_report`, `_run_bundle`, and `print_resources_report` (SD-04; unknown-command suggestions deferred to `26vvpj`). | `executed:3x0j7d` |
| 03 | `499yzi` | `.aw/records/plans/pending/20261128-a1128-sdoc-03-499yzi-improve-tui-labels-archive-warning-empty-states-and-help.ipd.md` | Clarifies TUI `ConfigPanel` labels and legacy `auto_start` warning (SD-06); adds unredacted-archive warning, missing-action toasts, table/log empty states, `pubrun exec` onboarding step, and navigation help in TUI (SD-03, SD-07). | none |
| 04 | `x4ggi3` | `.aw/records/plans/pending/20261128-a1128-sdoc-04-x4ggi3-complete-public-python-api-docstrings-and-validate-set.ipd.md` | Completes public Python API docstrings and examples (`core.py`, `tracker.py`, `noconsole.py`, `report/__init__.py`) (SD-08, SD-09 docstring mitigation) and runs whole-Set `pytest` (`-p randomly`) and cross-platform `mypy` validation. | `executed:3x0j7d`, `executed:ykk38s`, `executed:499yzi` |

```mermaid
flowchart TD
    C1["Order 01 (3x0j7d): CLI help, exec flags, onboarding, and --info"]
    C2["Order 02 (ykk38s): Actionable CLI errors and empty states"]
    C3["Order 03 (499yzi): TUI labels, archive warning, empty states, and help"]
    C4["Order 04 (x4ggi3): Public API docstrings and whole-Set validation"]
    ORCH["Order 00 (39h53h): Orchestrator retirement"]

    C1 -->|"executed:3x0j7d"| C2
    C2 -->|"executed:ykk38s"| C4
    C3 -->|"executed:499yzi"| C4
    C1 -->|"executed:3x0j7d"| C4
    C4 -->|"all children executed"| ORCH
```

## Completion criteria (the whole Set is done only when)

- `pubrun exec --file-level` accepts `sample_hash`, `pubrun exec --dir` help describes writing rather than scanning, `diff`/`bench`/`report` help strings explain flag interactions, CLI onboarding includes `pubrun exec`, `pubrun --info` clarifies live-probe and console-capture state, and the matching `docs/cli.md` rows are updated. Owner: `3x0j7d`.
- CLI empty-state and error paths (`show`, `diff`, `bundle`, `combined`, and `res`/`cpu`/`mem`) provide concrete recovery hints (unknown-command suggestions deferred to `26vvpj`). Owner: `ykk38s`.
- TUI `ConfigPanel`, `ActionsPanel`, `RunDetailsView`, `LogViewer`, and `KeybindHelpModal` expose clear option labels, unredacted-archive guidance, empty-state explanations, and navigation shortcuts. Owner: `499yzi`.
- Public Python API docstrings (`get_current_run`, `print`, `stop`, `subprocess`, `Run`, `noconsole`, `report`) include clear descriptions and worked examples, and the randomized full test suite (`python -m pytest tests/ -p randomly`) and three-platform type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) pass on the integrated HEAD (with post-push Continuous Integration (CI) matrix confirmation noted as outstanding until a maintainer pushes). Owner: `x4ggi3`.

## Cross-IPD validation

- Verify that CLI onboarding wording in `3x0j7d` (`src/pubrun/__main__.py`, `src/pubrun/status.py`) and TUI onboarding wording in `499yzi` (`src/pubrun/tui/widgets/details.py`) both mention `import pubrun` and `pubrun exec -- <command>`, and confirm no CLI/TUI/API regressions across the integrated repository by running `python -m pytest tests/ -p randomly` and three-platform `mypy` checks. Owner: `x4ggi3`.
- Cross-Set pending plan overlaps, for reference (handled solely by each child's own sibling-overlap rule when it runs):
  - Owner `3x0j7d` (its sibling overlap rule for E-01 and E-04): `--file-level sample_hash` is also proposed by `h3m06z` (Set `a1128-func`), `1vjfcg` (Set `a1128-usecase`), and `26vvpj` (Set `a1128-uiux`); `h3m06z` also adds `force_console` to `pubrun --info`.
  - Owner `499yzi` (its sibling overlap rule): `dri5dn` E-03 (Set `a1128-uiux`), `ogpfbh` E-04 (Set `a1128-usecase`), `ycln5u` E-01/E-04 (Set `a1128-uiux`), `yr2aww` E-01 (Set `a1128-bugs`), `9y3v5i` E-01 (Set `a1128-edge`), `h3m06z` E-03/E-04 (Set `a1128-func`), and `15v5mh` E-04 (Set `a1128-memres`) also edit TUI widgets (`config.py`, `actions.py`, `details.py`).
  - Owner `x4ggi3` (its sibling overlap rule for E-01, E-02, and E-04): pending plans including `8uh9hj`, `t2hiym`, `8g5pa9`, `561xy8`, and `ogpfbh` also edit `src/pubrun/core.py`, `src/pubrun/tracker.py`, and `tests/test_api.py`.

## Deferred / out of scope (with reason)

- **SD-04 unknown-command sorting and close-match suggestions (`_SubcommandAwareArgumentParser.error`)**: Deferred from `ykk38s` to sibling plan `26vvpj` (Set `a1128-uiux`, `UX-12`, E-01) to avoid conflicting edits to the same parser error handler.
  - Carrier: 26vvpj
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-uiux-03-26vvpj-improve-cli-prompt-filter-consistency-typo-suggestions-and-p.ipd.md
- **SD-09 (Unify root `import pubrun` vs mode-submodule `pubrun.report` binding)**: Deferred. Remediation Risk: **Medium-High** on the **functionality** axis. `src/pubrun/__init__.py::_load_core_exports` lazily binds `pubrun.report` to `src/pubrun/report/__init__.py::CallableModule`, whereas mode submodules (such as `pubrun.noauto`) bind `pubrun.report` to the plain function `pubrun.core.report`; unifying them across mode submodules risks violating cold-import latency budgets and import-isolation invariants for `pubrun.report.*` submodules. Safe partial mitigation is assigned to `x4ggi3` (expand the `src/pubrun/report/__init__.py` module docstring with a worked `pubrun.report(name, data)` example).
  - Carrier-Declined: mitigated via `x4ggi3` E-03 docstring improvement in `src/pubrun/report/__init__.py`; unifying root vs mode-submodule binding is declined due to cold-import latency and import-isolation constraints.
- External repository documentation (`docs/*.md`, `README.md`) is out of scope for the `self-documentation` lens except where runtime product text itself changes (such as `3x0j7d` E-04 syncing changed `docs/cli.md` help rows).
  - Carrier-Declined: out of scope for the `self-documentation` lens beyond direct sync of changed CLI help rows in `3x0j7d`; broader external documentation is covered by the `documentation` lens.

## Scope check

- Over-scope: none. Every child item traces directly to verified findings SD-01 through SD-08 (plus the SD-09 docstring mitigation in `x4ggi3` and `docs/cli.md` help-row sync in `3x0j7d`).
- Under-scope: none. All Low-risk findings from the assessment are assigned to child plans; only SD-09 is deferred with a named Remediation-Risk axis and safe mitigation.

## Required tests / validation

This orchestrator plan runs no tests directly. Child plan `x4ggi3` performs the whole-Set validation (`python -m pytest tests/ -p randomly`, `mypy`, `mypy --platform win32`, `mypy --platform darwin`, and CLI/TUI onboarding parity checks) after `3x0j7d`, `ykk38s`, and `499yzi` reach `executed`, recording that post-push CI matrix confirmation remains outstanding until a maintainer pushes.

## Open questions

None.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 3x0j7d` and `grep -E "^- Status:|^- Result:" <that file>`, showing `20261128-a1128-sdoc-01-3x0j7d-clarify-cli-help-exec-flags-onboarding-and-info-output.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed` and every `V-*` result marked `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep ykk38s` and `grep -E "^- Status:|^- Result:" <that file>`, showing `20261128-a1128-sdoc-02-ykk38s-make-cli-error-and-empty-state-messages-actionable.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed` and every `V-*` result marked `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 499yzi` and `grep -E "^- Status:|^- Result:" <that file>`, showing `20261128-a1128-sdoc-03-499yzi-improve-tui-labels-archive-warning-empty-states-and-help.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed` and every `V-*` result marked `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep x4ggi3` and `grep -E "^- Status:|^- Result:" <that file>`, showing `20261128-a1128-sdoc-04-x4ggi3-complete-public-python-api-docstrings-and-validate-set.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`, every `V-*` result marked `pass`, and recorded whole-Set `python -m pytest tests/ -p randomly` and three-platform `mypy` evidence.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this orchestrator and each child, `- Status: approved`):
1. **Open questions gate:** Neither this orchestrator nor its four children have open blocking questions. Child dependencies are enforced (`ykk38s` waits for `executed:3x0j7d`; `x4ggi3` waits for `executed:3x0j7d`, `executed:ykk38s`, and `executed:499yzi`).
2. **Scope fence:** This orchestrator edits no files (`- Scope-Paths: none`). Each child declares its own `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified or acknowledged at finalize time via `--scope-reason` or `--scope-ack`.
3. **Honesty rule:** Each child MUST paste the actual runner output in its `V-*` `Observed evidence:` fields (never claim un-run success, and report skips honestly). The `V-*` items above MUST paste the actual directory listing and status/result lines.
4. **Path-scoped commits:** Each child commits only its own modified files with `aw commit <child-id6> -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without explicit human instruction.
5. **Lifecycle transition:** This orchestrator is not agent-executed. Once all four child IPDs reach `executed` on disk, in a managed lane the runner retires `39h53h` to `executed` automatically; if finalizing by hand outside a managed lane, a maintainer runs `aw ipd finalize 39h53h` (never a hand-rolled `git mv`).
