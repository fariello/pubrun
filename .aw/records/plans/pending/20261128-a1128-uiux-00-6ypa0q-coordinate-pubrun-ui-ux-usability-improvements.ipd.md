# IPD: Coordinate pubrun UI/UX usability improvements

- Date: 2026-11-28
- Kind: orchestrator
- Concern: ui-ux
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/tui/css/style.css, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/diff.py, src/pubrun/tui/widgets/sidebar.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/config.py, src/pubrun/tui/widgets/resources.py, src/pubrun/__main__.py, src/pubrun/status.py, src/pubrun/report/diagnostics.py, src/pubrun/core.py, tests/test_tui_widgets.py, tests/test_tui_bugs.py, tests/test_cli_negative_paths.py, tests/test_cli_seams.py, tests/test_combined.py, tests/test_explicit_api.py
- Item-Dependencies: executed:dri5dn, executed:ycln5u, executed:26vvpj
- Status: to-review
- Coverage: pass
- Coverage-Fingerprint: 779efeedf2c04276ac9c9546b5f691c97ed75919928a8262d90af97a40c5d5b5
- Coverage-Checked: 2026-11-29 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: feature
- Priority: high
- Set: a1128-uiux
- Order: 0
- Highest E allocated: 03
- Author: Antigravity
- Id: 6ypa0q

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Gemini 4 Neon (Low)): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-29 coverage pass (aw oc run): fingerprint 779efeedf2c0, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 /askme (Antigravity): resolved OQ-01 by user decision (reject positional `RUN` + run-filter flags with exit code `2` and an error message, matching `pubrun bundle`, `status --job`, and `status --all-roots`).
- 2026-11-28 /assess ui-ux (Antigravity): assessed; proposed 16 changes across 3 child plans (`dri5dn`, `ycln5u`, `26vvpj`).

## Goal

Coordinate three focused child plans that fix high-impact terminal user interface (TUI) layout defects, align destructive-action safeguards and keyboard flows, bring TUI crash and diff views into parity with the command-line interface (CLI), and tighten CLI and Python API usability across `pubrun`.

```mermaid
flowchart LR
    C1["Order 01 (dri5dn): TUI layout, modals, and destructive safety"] --> C2["Order 02 (ycln5u): TUI empty states, search, parity, and config"]
    C2 --> C3["Order 03 (26vvpj): CLI/API ergonomics and whole-Set validation"]
    C3 --> O0["Order 00 (6ypa0q): Orchestrator retirement"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Child plan completion

- [ ] E-01 CONFIRM dri5dn REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `dri5dn` (Order 01) has completed all TUI responsive layout, modal shortcut, and destructive-action safety changes, passed its validation checks, and moved to `.aw/records/plans/executed/`.
  - Execution state: pending

- [ ] E-02 CONFIRM ycln5u REACHED executed
  - Depends on: E-01
  - Expected outcome: Child plan `ycln5u` (Order 02) has completed all TUI empty-state, search navigation, crash/diff parity, config provenance, and async-feedback changes, passed its validation checks, and moved to `.aw/records/plans/executed/`.
  - Execution state: pending

- [ ] E-03 CONFIRM 26vvpj REACHED executed
  - Depends on: E-02
  - Expected outcome: Child plan `26vvpj` (Order 03) has completed all CLI prompt, filter-conflict rejection, typo-suggestion, `--file-level`, duration-help, canonical-warning, and Python API `pubrun.diff()` changes, run the whole-Set `pytest` and multi-platform `mypy` suites, and moved to `.aw/records/plans/executed/`.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `dri5dn` | `.aw/records/plans/pending/20261128-a1128-uiux-01-dri5dn-fix-tui-responsive-layout-modal-shortcuts-and-destructive-ac.ipd.md` | Fixes TUI `ActionsPanel` off-screen bulk-prune input, `DiffView` inaccessible output at 80x24 and 100x30, modal `Escape`/`Enter` shortcuts, and inconsistent destructive-action safeguards (`UX-01` to `UX-04`). | none |
| 02 | `ycln5u` | `.aw/records/plans/pending/20261128-a1128-uiux-02-ycln5u-improve-tui-empty-states-search-shortcuts-crash-diff-parity.ipd.md` | Adds contextual empty states, search `Escape`/`Enter` navigation, TUI crash-diagnosis and diff regression-delta parity, `ConfigPanel` environment-override visibility, and markup-safe resource rendering plus non-blocking feedback (`UX-05` to `UX-09`). | `executed:dri5dn` |
| 03 | `26vvpj` | `.aw/records/plans/pending/20261128-a1128-uiux-03-26vvpj-improve-cli-prompt-filter-consistency-typo-suggestions-and-p.ipd.md` | Adds CLI typo suggestions with sorted command list, consistent non-TTY prompt handling, positional `RUN` plus filter conflict rejection (exit `2`), `pubrun exec --file-level sample_hash`, duration parser whitespace and help parity, canonical warning prefixes, `pubrun.diff()` `PathLike`/direct-manifest support, and runs whole-Set validation (`UX-10` to `UX-16`). | `executed:ycln5u` |

## Completion criteria (the whole Set is done only when)

- TUI `ActionsPanel` and `DiffView` fit within 80x24, 100x30, and 120x40 viewports without pushing inputs or diff output off-screen, modal dialogs honor `Escape` and `Enter`, and destructive actions follow consistent typed confirmation and honest unredacted-archive labeling. Owner: `dri5dn`
- TUI sidebar, package, and subprocess views show distinct contextual empty states; search inputs support `Escape` and `Enter`; `RunDetailsView` surfaces crash root-cause banners; `DiffView` renders regression deltas with a wrap toggle; `ConfigPanel` flags environment overrides; and `RunResourcesView` renders plain text safely. Owner: `ycln5u`
- CLI unknown-command errors suggest close matches and list primary commands alphabetically; non-TTY interactive prompts fail closed with actionable flags; positional `RUN` plus filter flags fail closed with exit code `2` and an error message; `pubrun exec --file-level` accepts `sample_hash`; duration parsing and help text align across `--last` and `--older-than`; legacy warning prints use `_out.warn()`; and `pubrun.diff()` accepts `os.PathLike` and direct `manifest.json` paths. Owner: `26vvpj`
- The complete `pytest` suite and all three `mypy` platform checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) pass on the combined tree after all three children execute. Owner: `26vvpj`

## Cross-IPD validation

- Verify that `src/pubrun/tui/widgets/diff.py` and `src/pubrun/tui/widgets/actions.py` changes from `dri5dn` (responsive layout and modals) remain intact after `ycln5u` adds regression-delta rendering, wrap toggle, and worker feedback: verified by `ycln5u` running `python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py`.
- Verify end-to-end compatibility across TUI, CLI, and Python API after all three children execute: verified by `26vvpj` running the full `python -m pytest` suite and all three `mypy` platform checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`).

## Deferred / out of scope (with reason)

- **UX-17 (Multi-root TUI switcher and interactive share-safe bundle wizard):** Remediation Risk **Medium-High** on **Complexity**. Adding a full multi-root workspace switcher and interactive bundle-export wizard with custom redaction patterns and RO-Crate options expands TUI state and test surface substantially and requires product design input on whether the TUI should stay a focused single-root inspector. The safe portion (honestly labeling the existing local ZIP archive as unredacted and pointing users to `pubrun bundle`) is included in `dri5dn` (`UX-04`).
  - Carrier-Declined: Major TUI product-scope expansion intentionally not scheduled unless prioritized by the maintainer; safe labeling portion is covered in `dri5dn`.
- **UX-18 (Unifying bare-number duration units between `--last` seconds and `--older-than` days):** Remediation Risk **Medium-High** on **Functionality**. Changing bare `"30"` in either parser would silently change the meaning of existing user scripts and tests (`--older-than 30` means 30 days; `--last 30` means 30 seconds). The safe portion (consistent whitespace handling and explicit bare-number unit documentation in `--last` help) is included in `26vvpj` (`UX-14`).
  - Carrier-Declined: Breaking CLI change for existing scripts; intentionally not scheduled unless a future major version unifies duration flags.

## Scope check

- Over-scope: none. No new TUI tabs, new CLI subcommands, or external dependencies are introduced; core `pubrun` remains zero-dependency on Python 3.11+.
- Under-scope: none. All 16 Low-risk UI/UX findings (`UX-01` through `UX-16`) are assigned to child plans `dri5dn`, `ycln5u`, and `26vvpj`, and both deferred findings (`UX-17`, `UX-18`) record their Remediation-Risk axis and retain their safe parts in scope.

## Required tests / validation

This orchestrator runs no tests directly. Child `dri5dn` validates TUI layout, modals, and destructive safety (`python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py`); child `ycln5u` validates all TUI behavior after adding empty states, search shortcuts, crash/diff parity, and config provenance (`python -m pytest tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py`); and child `26vvpj` performs the whole-Set validation by running `python -m pytest` and `mypy && mypy --platform win32 && mypy --platform darwin`.

## Open questions

### OQ-01: Should `pubrun status/show/inspect/rerun/methods/res <RUN> --filter ...` warn or exit 2?

- Blocking: no
- Status: resolved
- Owner: maintainer
- Resolution or deferral rationale: Child `26vvpj` defaults to emitting a clear `[WARN ]` on `stderr` when filter flags accompany an explicit positional `RUN` selector so existing scripts do not break. The maintainer can choose exit `2` (matching `pubrun bundle`) during plan review if strict rejection is preferred. RESOLVED 2026-11-29 by the user via /askme: Reject conflicting positional `RUN` and run-filter flags with exit code `2` and an error message on `status`, `show`, `inspect`, `rerun`, `methods`, `res`, `cpu`, and `mem` (matching `pubrun bundle`, `status --job`, and `status --all-roots`). No reason was given.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Verify child `dri5dn` resides in `.aw/records/plans/executed/` with `- Status: executed` and all `V-*` items marked `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Verify child `ycln5u` resides in `.aw/records/plans/executed/` with `- Status: executed` and all `V-*` items marked `pass`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Verify child `26vvpj` resides in `.aw/records/plans/executed/` with `- Status: executed` and all `V-*` items marked `pass`, including pasted whole-Set `pytest` and `mypy` pass output.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This orchestrator coordinates three child plans and must be human-approved (`- Status: approved`) with all blocking open questions resolved before execution. Do not auto-execute. Each child executes in sequence (`dri5dn` -> `ycln5u` -> `26vvpj`) under the repository execution contract:
1. Work within `- Scope-Paths:` (any out-of-scope edit or unmodified declared path must be justified at finalize time with `--scope-reason` / `--scope-ack`).
2. You MUST paste the actual runner output for every test and type-check command (never claim success without running it), with no code-pinning tests.
3. Commit only scoped paths via `aw commit <plan> -- <paths>` and never push.
4. Complete the lifecycle transition through `aw ipd finalize` (never a hand-rolled `git mv` to `.aw/records/plans/executed/`): when running under a runner (`aw oc run` / `aw agy run`), the runner retires this orchestrator automatically once all three children (`dri5dn`, `ycln5u`, `26vvpj`) reach `executed`; in a standalone execution, the executor runs `aw ipd finalize 6ypa0q` after all three children reach `executed`.
