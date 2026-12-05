---
subject: 84hum-cob40
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/84hum-cob40.jsonl; use aw show 84hum-cob40; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 84hum-cob40

## Round 1

### Step P

- Checked: Complete text, front matter, Mermaid flowchart diagram, `E-01`..`E-03`, `Child IPDs, sequence, and dependencies`, `Completion criteria`, `Cross-IPD validation`, `Deferred / out of scope`, `Scope check`, `Required tests / validation`, `Open questions` (`OQ-01`), `V-01`..`V-03`, and `Approval and execution gate` of `.aw/records/plans/pending/20261128-a1128-uiux-00-84hum-cob40-coordinate-pubrun-ui-ux-usability-improvements.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` and `.aw/system/workflows/plan-review/steps/p-proofread.md`.

### Proofreading

#### Changes

| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `Deferred / out of scope (with reason)` | `UX-17` and `UX-18` lacked `- Carrier:` or `- Carrier-Declined:` lines | Added `- Carrier-Declined:` rationale under both deferred items | `check.ipd-uncarried-obligation` compliance (Check R2/S5) |
| `Approval and execution gate` | Omitted explicit `never push`, resolved-OQ, `--scope-reason`/`--scope-ack`, HARD MUST pasted output, and conditional runner/executor `aw ipd finalize` ownership | Replaced with full execution contract and conditional runner-retirement vs standalone `aw ipd finalize 84hum-cob40` ownership (forbidding raw `git mv`) | Execution contract compliance (Check R2/S7) |

#### Issues

| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| (none) | - | No unresolved ambiguities remain after in-place revisions. | None | None | very strong |

### Step R1

- Checked: Verified all three child plan filenames, IDs (`82vut-gez48`, `48cuf-zix64`, `93suc-fig51`), statuses (`reviewed`, `go-pending-approval`), `- Item-Dependencies:`, and `- Scope-Paths:` in `.aw/records/plans/pending/20261128-a1128-uiux-*.ipd.md`. All citations and file paths resolve accurately.

### Step R2

- Checked: Executed `aw ipd lint --phase author --agent` (0 errors, 0 warnings), `aw ipd coverage 84hum-cob40` (`pass`, ready for review), and `aw ipd lint --phase review-finalize --agent` after revisions. Verified typed child-tracking rows (`E-01`..`E-03` -> `CONFIRM <id6> REACHED executed`, `IPD-S407` clean), 1:1 `E-*`/`V-*` bijection, and `## Approval and execution gate`. Fixed uncarried deferred items (PR-001) and execution contract wording (PR-002). Check T skipped per `plan-review.md` step 3 (Order-00 orchestrators are not rated by T, per spec `k3yx72` Section 5.1).

### Step R7

- Checked: Verified cross-plan consistency across the entire `a1128-uiux` Set (`84hum-cob40`, `82vut-gez48`, `48cuf-zix64`, `93suc-fig51`). Dependency chain (`82vut-gez48` -> `48cuf-zix64` -> `93suc-fig51` -> `84hum-cob40`), `Scope-Paths` union, `OQ-01` resolution (exit `2` on positional `RUN` + filter flags), and ownership of all 16 findings (`UX-01` through `UX-16`) plus whole-Set `pytest` and multi-platform `mypy` validation in `93suc-fig51` align cleanly with zero contradictions.

### Step S5

- Checked: `OQ-01` is `- Status: resolved` (`- Blocking: no`, `- Owner: maintainer`, resolved 2026-11-29 by user via `/askme`). Both deferred items (`UX-17`, `UX-18`) carry explicit `- Carrier-Declined:` rationales.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | R2 / S5 Obligation carrier | `.aw/records/plans/pending/20261128-a1128-uiux-00-84hum-cob40-coordinate-pubrun-ui-ux-usability-improvements.ipd.md#Deferred / out of scope (with reason):77-78` | Deferred items `UX-17` and `UX-18` lacked `- Carrier:` or `- Carrier-Declined:` lines, failing `check.ipd-uncarried-obligation` at `review-finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier-Declined:` rationale under both `UX-17` and `UX-18` in place (very strong). |
| PR-002 | MEDIUM | IN-SCOPE | R2 / S7 Execution contract | `.aw/records/plans/pending/20261128-a1128-uiux-00-84hum-cob40-coordinate-pubrun-ui-ux-usability-improvements.ipd.md#Approval and execution gate:122` | Gate omitted explicit `never push`, resolved-OQ, `--scope-reason`/`--scope-ack`, HARD MUST pasted runner output, and conditional runner/executor `aw ipd finalize` ownership (forbidding raw `git mv`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `## Approval and execution gate` in place with the complete execution contract and conditional runner/executor `aw ipd finalize` ownership (very strong). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| (none) | - | - | - | - | - |


## Round 2

### Step P

- Checked: `.aw/records/plans/pending/20261128-a1128-uiux-00-84hum-cob40-coordinate-pubrun-ui-ux-usability-improvements.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `steps/p-proofread.md` (including Sections 6.1 and 11.1).
- Found: first-use acronyms (`IPD`, `API`, `TTY`, `RO-Crate`, `CI`) were unexpanded; `## Goal` and `## Completion criteria` packed multiple clauses into dense sentences; and `## Child IPDs` used bare class/function names (`ActionsPanel`, `DiffView`, `ConfigPanel`, `pubrun.diff()`) instead of Section 11.1 `path::Symbol` citations (`PR-006`). Recorded user resolution text in `OQ-01` was preserved verbatim.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` and Mermaid diagram (lines 29-38) | Single 45-word sentence with unexpanded `API`; Mermaid `C3` omitted docs sync | Split into three concise sentences expanding `IPD`, `UI/UX`, and `API`; updated Mermaid `C3` label to include `docs sync` | Technical writing Reqs 1, 2, 12 and R7 sync (`PR-003`, `PR-006`) |
| `## Child IPDs, sequence, and dependencies` (lines 65-67) | Bare symbol names (`ActionsPanel`, `DiffView`, `ConfigPanel`, `pubrun.diff()`); omitted `call_after_refresh`, `ConfigPanel` preservation, and `docs/cli.md`/`docs/api.md` | Section 11.1 `path::Symbol` citations, expanded `non-teletypewriter (non-TTY)`, and synced Round 2 child deliverables | Check P Section 11.1 and R7 cross-plan sync (`PR-003`, `PR-006`) |
| `## Completion criteria`, `## Cross-IPD validation`, `## Required tests / validation`, `V-03` | Described `48cuf-zix64` loading feedback as "worker feedback"/"async-feedback"; omitted `docs/cli.md`/`docs/api.md`, `no-tui` import safety, `-p randomly`, child `mypy` checks, and post-push CI matrix boundary | Aligned with Round 2 `82vut-gez48`, `48cuf-zix64` (`call_after_refresh`, `no-tui`), and `93suc-fig51` (`docs/cli.md`, `docs/api.md`, `tests/ -p randomly`, post-push CI matrix), expanding `CI` | R7 cross-plan sync and Technical writing Reqs 1, 2 (`PR-003`, `PR-006`) |
| `## Deferred / out of scope (with reason)` (line 83) | Unexpanded `RO-Crate` | Expanded `Research Object Crate (RO-Crate)` | Technical writing Req 1 (`PR-006`) |
| `## Approval and execution gate` (lines 130-134) | Did not state that orchestrator makes no direct code/test/doc edits; omitted never-tag and `pre-transition` lint check | Clarified orchestrator scope vs. per-child `- Scope-Paths:`, added never-tag, and added `aw ipd lint --phase pre-transition` before standalone `aw ipd finalize 84hum-cob40` | R2 / S7 execution contract (`PR-005`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: `.aw/records/plans/pending/20261128-a1128-uiux-00-84hum-cob40-coordinate-pubrun-ui-ux-usability-improvements.ipd.md`, all three child plans in Set `a1128-uiux` (`82vut-gez48`, `48cuf-zix64`, `93suc-fig51`), all 19 paths in the child `- Scope-Paths:` union (`src/pubrun/tui/...`, `src/pubrun/__main__.py`, `src/pubrun/status.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/core.py`, `docs/cli.md`, `docs/api.md`, `tests/test_*.py`), and cited symbols (`ActionsPanel`, `DiffView`, `ConfigPanel`, `RunDetailsView`, `RunResourcesView`, `parse_duration`, `diff`).
- Verified: every child filename/ID, all 19 file paths, and all cited symbols exist at HEAD.

### Step R2

- Checked: preflight `aw ipd lint --phase author --agent` (exit `0`, `0` findings), `aw ipd coverage 84hum-cob40 --no-commit` (before and after revisions: `Orchestrator 84hum-cob40 is ready for review.`, updated fingerprint `d3c7f8f5bacf`), `IPD-S407` child-tracking rows (`E-01`..`E-03`), 1:1 `E-*`/`V-*` bijection (`Highest E allocated: 03`), `- Item-Dependencies: executed:82vut-gez48, executed:48cuf-zix64, executed:93suc-fig51`, front matter, and `## Approval and execution gate`.
- Verified: all three child-tracking rows conform to `IPD-S407` and semantic coverage passes `IPD-S408` with zero repair-loop attempts needed. Performed an S6 self-re-review pass after updating `- Scope-Paths:` (adding `docs/cli.md` and `docs/api.md`); zero new issues found. Post-revision `aw ipd lint --phase review-finalize --agent` exits `0` with `0` findings.
- Found: front matter omitted `- Review-Depth: orchestrator` (`PR-004`), and `## Approval and execution gate` omitted explicit non-editing orchestrator scope, never-tag, and `aw ipd lint --phase pre-transition` before standalone finalization (`PR-005`).

### Step R7

- Checked: all three child plans in Set `a1128-uiux` after their Round 2 reviews (`82vut-gez48`, `48cuf-zix64`, `93suc-fig51`), verifying `- Status:`, `- Readiness:`, `- Item-Dependencies:`, `- Scope-Paths:` union, `## Findings` (`UX-01`..`UX-16`), `## Deferred / out of scope` carriers (`UX-17`, `UX-18`), `OQ-01` resolution alignment, and whole-Set validation ownership (`93suc-fig51` E-05/V-05).
- Verified: all three children are `Status: reviewed` and `Readiness: go-pending-approval` with zero open questions; `UX-01` through `UX-16` partition cleanly across Orders 01 through 03; `OQ-01` is consistently `resolved` (exit `2` on positional `RUN` + run-filter flags) in both `84hum-cob40` and `93suc-fig51`.
- Found: `84hum-cob40` drifted from Round 2 child revisions: `- Scope-Paths:` and prose omitted `docs/cli.md` and `docs/api.md` (`93suc-fig51`); `E-02`/`## Cross-IPD validation` described `48cuf-zix64` as "worker feedback"/"async-feedback" contradicting `48cuf-zix64` E-04's explicit prohibition of `run_worker(..., thread=True)` in favor of `call_after_refresh`; `## Completion criteria` omitted `ConfigPanel` preservation and `no-tui` import safety (`48cuf-zix64`); and validation sections omitted `-p randomly`, `82vut-gez48`/`48cuf-zix64` `mypy` and dependent test files, and `93suc-fig51`'s post-push CI matrix boundary (`PR-003`).

### Step S5

- Checked: `OQ-01` (`- Status: resolved`, `- Blocking: no`, `- Owner: maintainer`, resolved 2026-11-29 by user via `/askme`), deferred items `UX-17` and `UX-18` (both carry valid `- Carrier-Declined:` meeting the Medium-High Remediation Risk Fix Bar), and Round 2 findings `PR-003`..`PR-006` (all Low Remediation Risk and fixed in place). Zero open questions or human decisions remain.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|----|----------|-------|------|----------|---------|------------------|----------|------------|
| PR-003 | MEDIUM | IN-SCOPE | `r7-cross-plan.md` | `.aw/records/plans/pending/20261128-a1128-uiux-00-84hum-cob40-coordinate-pubrun-ui-ux-usability-improvements.ipd.md:7,36,53,58,67,72-79,95,121` vs `82vut-gez48:126-127`, `48cuf-zix64:70,77,116,131-133`, `93suc-fig51:7,66-80,148,191` | After Round 2 child reviews, `84hum-cob40` drifted from Set `a1128-uiux`: `- Scope-Paths:` and `E-03`/`V-03` omitted `docs/cli.md` and `docs/api.md` (`93suc-fig51`); `E-02` and `## Cross-IPD validation` called `48cuf-zix64` loading feedback "async-feedback"/"worker feedback" contradicting `48cuf-zix64` E-04's ban on `run_worker(..., thread=True)` in favor of `call_after_refresh`; `48cuf-zix64`'s criteria omitted `ConfigPanel` env-override preservation and `no-tui` import safety; and validation sections omitted `-p randomly`, `82vut-gez48`/`48cuf-zix64` `mypy` and dependent tests, and `93suc-fig51`'s post-push 3-OS by Python 3.8 to 3.14 CI matrix boundary. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `docs/cli.md` and `docs/api.md` to `- Scope-Paths:` (verified exact 19-path union) and `E-03`/`## Child IPDs`/`## Completion criteria`/`V-03`/Mermaid, replaced "worker feedback"/"async-feedback" with `call_after_refresh` deferred loading feedback, added `ConfigPanel` preservation and `no-tui` safety, and aligned all test, `-p randomly`, `mypy`, and post-push CI matrix statements across Set `a1128-uiux` (recommendation strength: `very strong`). |
| PR-004 | MEDIUM | IN-SCOPE | `s7-finalize.md` front matter | `.aw/records/plans/pending/20261128-a1128-uiux-00-84hum-cob40-coordinate-pubrun-ui-ux-usability-improvements.ipd.md:8-13` | Front matter omitted `- Review-Depth: orchestrator`, which `steps/s7-finalize.md` requires beside `- Readiness:`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Review-Depth: orchestrator` beside `- Readiness: go-pending-approval` in front matter (recommendation strength: `very strong`). |
| PR-005 | LOW | UNDER-SCOPE | `r2-executability.md` / `s7-finalize.md` | `.aw/records/plans/pending/20261128-a1128-uiux-00-84hum-cob40-coordinate-pubrun-ui-ux-usability-improvements.ipd.md:130-134` (`## Approval and execution gate`) | `## Approval and execution gate` did not explicitly state that this orchestrator makes no direct code/test/doc edits (only children edit their own `- Scope-Paths:`), omitted never-tag, and omitted `aw ipd lint --phase pre-transition` before standalone `aw ipd finalize 84hum-cob40`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Clarified orchestrator scope vs. per-child `- Scope-Paths:`, added never-tag, and added `aw ipd lint --phase pre-transition` before standalone `aw ipd finalize 84hum-cob40` (recommendation strength: `strong`). |
| PR-006 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 2, 11.1 | `.aw/records/plans/pending/20261128-a1128-uiux-00-84hum-cob40-coordinate-pubrun-ui-ux-usability-improvements.ipd.md:31,65-67,73,83` | First-use acronyms (`IPD`, `API`, `TTY`, `RO-Crate`, `CI`) were unexpanded, `## Goal` and `## Completion criteria` had dense run-on sentences, and `## Child IPDs` used bare symbol names instead of Section 11.1 `path::Symbol` citations. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded first-use acronyms, split dense sentences, and upgraded `## Child IPDs` citations to `path::Symbol` while keeping `OQ-01` verbatim (recommendation strength: `strong`). |
