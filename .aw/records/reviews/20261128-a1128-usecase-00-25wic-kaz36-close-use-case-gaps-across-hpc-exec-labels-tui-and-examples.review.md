---
subject: 25wic-kaz36
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/25wic-kaz36.jsonl; use aw show 25wic-kaz36; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 25wic-kaz36

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-usecase-00-25wic-kaz36-close-use-case-gaps-across-hpc-exec-labels-tui-and-examples.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan was tracked and unchanged at HEAD `6c70f78` (last commit `8fec838`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` before the review: outcome clean, 2 info `IPD-S408`.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One long sentence naming four children | Numbered list of children with their findings; states that the orchestrator does no work | Requirements 2 and 9 |
| Goal diagram | `<br/>` HTML labels; edges from orchestrator to children mixed with one dependency edge | Plain labels; dependency edge `58pox-xop41` to `85bad-mux86`; each child feeds orchestrator retirement | PR-008, requirement 12(d) |
| Child table | Rows omitted files the children change | Rows list every documentation, changelog, and spec file each child changes | PR-003 |
| Completion criteria | "safe remote-lock cleanup" for `pubrun clean` | `pubrun clean` applies the rule chosen in `58pox-xop41` OQ-01 | PR-002 |
| Cross-IPD validation | Three bullets | Cross-Set overlap list with an owning child for each item | PR-005 |
| Deferred | No carriers; UC-12 called fully excluded | Carriers `98sih-jub70`, `36sek-roj63`, `36joq-vun20` and two declines; UC-12 split into non-goals, declined RNG locking, and planned `register_*` APIs | PR-004, PR-006 |
| Open questions | "None. All design choices follow ..." | None in this plan; names the blocking `58pox-xop41` OQ-01 and its effect on the coverage check | PR-001 |
| V-01 to V-04 | "`aw ipd lint` confirmation or file listing" | Exact listing and status-line commands | Requirement 6 |
| Gate | One paragraph | Five-point execution contract for an orchestrator | PR-007 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: the four child plans (front matter, Scope-Paths, Required tests, overlap rules, open questions); `src/pubrun/reconcile/base.py::ADAPTER_ENTRY_POINT_GROUP`; `src/pubrun/exec_wrapper/runner.py` (`PUBRUN_PARENT_RUN_ID` propagated to `child_env` without mutating `os.environ`); `README.md` Windows support note; `docs/configuration.md` `[capture.resources]` `scope` row; `docs/architecture.md#20. Non-Goals`; `docs/architecture.md#22. Guiding Principles and Design Decisions`; `TODO.md#Removed from Roadmap`; `docs/functional_spec.md#14.3 Deferred APIs (Future Work)`; `examples/verify_all.py`.
- Found: UC-12 stated that `register_metadata()` and `register_seed()` are excluded by the docs; `docs/functional_spec.md#14.3 Deferred APIs (Future Work)` lists them as planned but not implemented (PR-006). The other deferral citations resolve.

### Step R2

- Checked: E/V bijection (E-01 to E-04, V-01 to V-04), child table rows against the child files (`IPD-S407`: no violation reported), Scope-Paths union against the children, gate contract, and the orchestrator coverage gate (`IPD-S408`).
- Coverage repair loop (budget 2):
  - Attempt 0 (pre-pass, before edits): `aw ipd coverage 25wic-kaz36` reported `child-lint-failing` for `58pox-xop41` (`IPD-Q501` OQ-01 blocking and open). The tool committed its record as `89f321b` and added `- Coverage: pass` from the model probe. Rows: 4 -> 4.
  - Attempt 1: revised the plan (all edits in Proofreading Changes, carriers filed), committed `f6acf9a`, re-ran coverage (record `acbcf28`). Reported: `child-lint-failing` (`58pox-xop41`) plus four `coverage-fail` items, all quoting text this review had added to Cross-IPD validation (the `96dof-muv52` note, the `68wih-fot15` and `85bad-mux86` "apply the same rule" sentences, and the combined-suite note). Rows: 4 -> 4.
  - Attempt 2: rewrote the overlap list so each item names its owning child by id6 and states facts only; removed the combined-suite note (recorded here instead: no child runs the full suite after all four land, and the runner's merge-and-revalidate gate covers lane integration). Committed `3382656`, re-ran coverage (record `71df3d8`). Reported: only `child-lint-failing` (`58pox-xop41` OQ-01). Rows: 4 -> 4.
  - Exhausted: the remaining finding is the open maintainer question in child `58pox-xop41`, which no edit to this orchestrator can resolve. Per the honest-exhaustion rule, the plan stays `- Status: to-review` and `- Readiness:` is left absent.
- `aw ipd lint --phase review-finalize` after attempt 2: one error, `IPD-S408` child-lint-failing (`58pox-xop41`); `check.ipd-uncarried-obligation` cleared.

### Step R7

- Checked: Set consistency (child dependencies, completion criteria owners, Cross-IPD validation owners) and pending plans in other Sets that name the same changes: `53yep-dov19`, `30duh-qaz42`, `72bop-ruw96`, `96dof-muv52` (Set `a1128-func`/`a1128-bugs`) for `58pox-xop41`; `72bop-ruw96`, `41kuk-qad81`, `93suc-fig51` for `68wih-fot15` E-01 (`--file-level sample_hash`); `54ves-jes61`, `72bop-ruw96` for `85bad-mux86` E-03 (`_build_rerun_command`).
- Found: PR-005. `68wih-fot15`'s overlap rule names only `72bop-ruw96`, and `85bad-mux86` (still `to-review`) names none; those child plans are outside this review's ledger, so the orchestrator now records the overlaps with an owner for each, and `85bad-mux86`'s own review should add the rule.

### Step S5

- Checked: questions in this plan (none) and in the Set. The only open decision is `58pox-xop41` OQ-01 (blocking, owner maintainer, recorded with options and a strong recommendation in that plan and its review record). It is not duplicated here. No finding at or above `HIGH` is left open.

### Step S6

- Checked: the review changed Scope-Paths, so a second pass re-read every section against the revised text and re-ran lint and coverage (attempts 1 and 2 above). Stale-wording sweep for "safe remote-lock cleanup", "All design choices follow", and "Explicitly excluded": none remain.

AW-REVIEW: DONE

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | R2 `IPD-S408` | `aw ipd coverage 25wic-kaz36` "child-lint-failing ... 58pox-xop41 ... OQ-01"; `58pox-xop41` OQ-01 `- Blocking: yes`, `- Status: open` | The orchestrator cannot pass its review-readiness check while child `58pox-xop41` has an unanswered blocking question. The defect is not in this plan, and `58pox-xop41` already escalates it (its finding PR-005). | C:Low; U:Low; S:Low; F:Low; Overall:Low | OPEN | Wait for the maintainer's answer to `58pox-xop41` OQ-01; then re-run `aw ipd coverage 25wic-kaz36` and a fresh review to set readiness. Open questions section names the dependency. |
| PR-002 | MEDIUM | IN-SCOPE | R7 / requirement 10 | Completion criteria "safe remote-lock cleanup across ... `pubrun clean`"; `58pox-xop41` OQ-01 option 4 keeps `--force-remote-locks` required | The criterion asserted an outcome that the maintainer has not decided. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Criterion now says `pubrun clean` applies the rule chosen in `58pox-xop41` OQ-01. |
| PR-003 | LOW | IN-SCOPE | R2 scope union | Child Scope-Paths include `docs/functional_spec.md`, `CHANGELOG.md`, `docs/manifest.md`, the `86duv-tig80` spec, `docs/research-use.md` | The orchestrator's union and child rows omitted files the children change. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Union and rows updated. |
| PR-004 | MEDIUM | UNDER-SCOPE | `check.ipd-uncarried-obligation` | `aw check plans` and review-finalize lint on the five Deferred items | Deferred items named no carrier, which fails the lint gate. Parked backlog carriers were also rejected as abandoned. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Filed open backlog items `98sih-jub70` (UC-08), `36sek-roj63` (UC-11), `36joq-vun20` (UC-12 `register_*` APIs); `Carrier-Declined` for UC-09 and UC-10. |
| PR-005 | MEDIUM | IN-SCOPE | R7 cross-Set | `68wih-fot15` overlap rule names only `72bop-ruw96`; `41kuk-qad81` E-01 and `93suc-fig51` E-02 also add `sample_hash`; `54ves-jes61` E-02 and `72bop-ruw96` also fix `_build_rerun_command`; `85bad-mux86` names neither | Duplicate changes across Sets were partly untracked. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cross-IPD validation lists each overlap with its owning child; `85bad-mux86`'s review should add an explicit rule. |
| PR-006 | MEDIUM | IN-SCOPE | R1 citation accuracy | `docs/functional_spec.md#14.3 Deferred APIs (Future Work)` "planned but not implemented" | UC-12 called `register_metadata()` and `register_seed()` excluded by the docs. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | UC-12 split: non-goals and declined RNG locking cited; `register_*` APIs deferred with carrier `36joq-vun20`. |
| PR-007 | LOW | UNDER-SCOPE | G execution contract | Original gate paragraph | The gate lacked the open-question, scope, honesty, commit, and lifecycle points. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point orchestrator execution contract added. |
| PR-008 | LOW | IN-SCOPE | Writing (req. 12) | Original diagram `O --> C1` with `<br/>` labels | Diagram mixed coordination and dependency edges. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Redrawn with one dependency edge and retirement edges. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Carrier type for UC-08, UC-11, and the `register_*` part of UC-12 | Open backlog items `98sih-jub70`, `36sek-roj63`, `36joq-vun20` | Parked items (rejected by lint as abandoned); `Carrier-Declined` | Each is real future work: `docs/functional_spec.md#14.3 Deferred APIs (Future Work)`, README Windows note, entry-point group for adapters | yes |
| D-2 | Carrier type for UC-09 and UC-10 | `Carrier-Declined` | Backlog items | UC-09 conflicts with host transparency and `pubrun exec` covers the child case; UC-10 is a deliberate fail-closed boundary | yes |
| D-3 | Add an orchestrator blocking question mirroring `58pox-xop41` OQ-01? | No | Mirror it as this plan's OQ-01 | The decision belongs to `58pox-xop41`, which already blocks on it; a second copy would ask the maintainer twice | yes |
| D-4 | Keep a combined-suite note in Cross-IPD validation? | No (recorded in this review instead) | Keep it; add an orchestrator item | The coverage gate treats it as uncovered work, and the runner's merge-and-revalidate gate covers lane integration | yes |

## Round 2

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Child IPDs`, `## Completion criteria`, `## Open questions`, `## Approval and execution gate` | Described `58pox-xop41` OQ-01 as open and blocking `aw ipd coverage 25wic-kaz36` | Updated to reflect `58pox-xop41` OQ-01 resolved (Option 1) on 2026-11-29 and `aw ipd coverage 25wic-kaz36` passing | Clear Round 1 PR-001 after child OQ-01 resolution |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: all four child plans (`58pox-xop41`, `68wih-fot15`, `85bad-mux86`, `18suh-gin43`) are now `Status: reviewed` with `58pox-xop41` OQ-01 resolved (`- Status: resolved`, Option 1) and `Readiness: go-pending-approval`.

### Step R2

- Checked: `aw ipd coverage 25wic-kaz36` now reports ready for review (`- Coverage: pass`), and `aw ipd lint --phase review-finalize --agent` exits 0 with 0 findings.

### Step R7

- Checked: Set `a1128-usecase` consistency after `58pox-xop41` OQ-01 resolution; updated stale prose in `25wic-kaz36` referencing `58pox-xop41` OQ-01 as open.

### Step S5

- Checked: zero open questions remain in `25wic-kaz36` or its four children; Round 1 `PR-001` is now `FIXED`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | R2 `IPD-S408` | `58pox-xop41` OQ-01 resolved 2026-11-29 (Option 1); `aw ipd coverage 25wic-kaz36` passed | Round 1 blocker cleared: `58pox-xop41` OQ-01 is resolved, `aw ipd coverage 25wic-kaz36` passes, and stale prose in `25wic-kaz36` referencing OQ-01 as open was updated. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `25wic-kaz36` prose, refreshed coverage, and cleared `PR-001` (recommendation strength: `very strong`). |


## Round 3

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-usecase-00-25wic-kaz36-close-use-case-gaps-across-hpc-exec-labels-tui-and-examples.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and Section 11.1 code-citation rules. The plan was tracked and unchanged (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 0`) and `aw ipd coverage 25wic-kaz36` reported ready before edits. Expanded acronyms on first use (HPC, TUI, IPDs, PBS, LSF, SGE, API, ML, CI, RSS, CPU, RNG), normalized code and heading citations in Deferred items (UC-09, UC-10, UC-12), tightened Completion criteria for `pubrun ui` / TUI prune and `tracked_run(label=...)`, and strengthened the Honesty rule with explicit `MUST`. Requirement 12: the existing Mermaid `flowchart LR` in Goal matches the four children, the `executed:58pox-xop41` dependency edge, and retirement into `25wic-kaz36`.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `- Scope-Paths:` & `## Child IPDs` rows 02, 03 | Omitted `docs/configuration.md`, `tests/conftest.py` (from `68wih-fot15`) and `tests/test_tui_widgets.py`, `__main__.py::_serialize_run_info`, `-F` (from `85bad-mux86`) | Added all three missing paths to `- Scope-Paths:` (29-path exact union) and updated rows 02 and 03 | PR-301; R2 / R7 accuracy |
| `## Goal`, `## Completion criteria`, `## Deferred` | Unexpanded acronyms (HPC, IPDs, PBS, LSF, SGE, API, ML, CI, RSS, CPU, RNG); `pubrun ui` grouped with crash-diagnosis root cause; comma-separated quote citation in UC-09, module-only allowlist in UC-10, quote form for heading in UC-12 | Expanded acronyms on first use; distinguished `inspect`/`show` crash diagnosis from `ui` reconciliation verdict and TUI prune/delete; applied Section 11.1 citation forms (`runner.py` quote, `export.py::_read_allowlisted_regular_file`, `TODO.md#Removed from Roadmap`) | PR-303; Requirements 1, 5, 11 and Section 11.1 |
| `## Cross-IPD validation` & `## Required tests / validation` | Present-tense `"OQ-01 decides"`; `68wih-fot15` overlap covered only E-01; `85bad-mux86` overlap covered only E-03; omitted three-platform `mypy` and `tests/test_tui_widgets.py` | Past-tense `"decided (Option 1)"`; updated `68wih-fot15` (E-01, E-02, E-04) and `85bad-mux86` (E-03, E-04) overlap lists with explicit child ownership; aligned validation summary with children's `pytest` and three-platform `mypy` checks | PR-302, PR-303; R7 cross-plan consistency |
| `## Approval and execution gate` | Honesty rule used declarative "pastes" / "paste" | Strengthened with hard `MUST` wording | PR-303; S7 gate contract |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| None | - | No unresolved proofreading ambiguity remains after Round 3 revisions. | None | None | very strong |

### Step R1

- Checked: every file, symbol, heading, backlog carrier, spec, and sibling plan cited by `25wic-kaz36`:
  - All four child IPDs in Set `a1128-usecase` (`58pox-xop41`, `68wih-fot15`, `85bad-mux86`, `18suh-gin43`, all `- Status: reviewed`, `- Readiness: go-pending-approval`) and their latest review records.
  - Code and doc citations: `src/pubrun/reconcile/base.py::ADAPTER_ENTRY_POINT_GROUP:24`, `src/pubrun/exec_wrapper/runner.py:922` (`"Propagate PUBRUN_PARENT_RUN_ID to child without mutating wrapper os.environ"`), `src/pubrun/bundle/export.py::_read_allowlisted_regular_file:269`, `README.md:204` (Windows support note), `docs/configuration.md:221` (`[capture.resources]` `scope` row), `docs/architecture.md#20. Non-Goals:316`, `docs/architecture.md#22. Guiding Principles and Design Decisions:375`, `TODO.md#Removed from Roadmap:49`, `docs/functional_spec.md#14.3 Deferred APIs (Future Work):867`, `examples/verify_all.py`, and approved spec `.aw/records/specs/approved/20261128-slurmarrgrp-01-86duv-tig80-slurm-array-grouping.spec.md`.
  - Open backlog carriers: `.aw/records/backlog/open/20261129-a1128-usecase-01-98sih-jub70-pbs-lsf-sge-reconcile-adapters.backlog.md`, `.aw/records/backlog/open/20261129-a1128-usecase-01-36sek-roj63-windows-process-tree-sampling.backlog.md`, `.aw/records/backlog/open/20261129-a1128-usecase-01-36joq-vun20-register-metadata-seed-apis.backlog.md`.
  - Cross-Set pending plans referenced in `## Cross-IPD validation`: `53yep-dov19`, `30duh-qaz42`, `72bop-ruw96`, `96dof-muv52`, `41kuk-qad81`, `93suc-fig51`, `54ves-jes61`, `70vug-war37`, `82vut-gez48`, `48cuf-zix64` (all confirmed present under `.aw/records/plans/pending/`).

### Step R2

- Checked: E/V bijection (`E-01`..`E-04` <-> `V-01`..`V-04`), typed child-tracking rows (`IPD-S407`: all four `CONFIRM <id6> REACHED executed` rows conform, rows 4 -> 4), exact child filenames in `E-*`, `## Child IPDs`, and `V-*`, `- Scope-Paths:` 29-path exact union against all four children (PR-301), concrete verification commands in `V-01`..`V-04`, deferred obligation carriers (`98sih-jub70`, `36sek-roj63`, `36joq-vun20`, and two `Carrier-Declined`), and the five-point orchestrator execution contract (PR-303).
- Coverage check (`IPD-S408`):
  - Pre-pass: `aw ipd coverage 25wic-kaz36` reported ready for review.
  - Attempt 1 (after Round 3 edits): `aw ipd coverage --no-commit 25wic-kaz36` exited `0` (`Orchestrator 25wic-kaz36 is ready for review.`, fingerprint `e932504cfc38`, `- Coverage: pass`). Rows: 4 -> 4.

### Step R7

- Checked: Set-wide consistency across `25wic-kaz36` and its four recently re-reviewed children (`58pox-xop41`, `68wih-fot15`, `85bad-mux86`, `18suh-gin43`), including dependencies (`85bad-mux86` depends on `executed:58pox-xop41`; `58pox-xop41`, `68wih-fot15`, and `18suh-gin43` have `none`), Scope-Paths union, child summaries, completion criteria, validation suites, and cross-Set sibling overlap rules.
- Found and fixed: `25wic-kaz36` lagged behind Round 2 additions in `68wih-fot15` (`docs/configuration.md`, `tests/conftest.py`, E-02/E-04 overlaps with `72bop-ruw96`/`96dof-muv52`) and `85bad-mux86` (`tests/test_tui_widgets.py`, `__main__.py::_serialize_run_info`, `-F`, E-04 overlaps with `70vug-war37`/`82vut-gez48`/`48cuf-zix64`/`72bop-ruw96`), plus `58pox-xop41` OQ-01 stale present tense and `pubrun ui` completion-criterion precision (PR-301, PR-302, PR-303).

### Step S5

- Checked: `## Open questions` in `25wic-kaz36` (none) and all four children (`58pox-xop41` OQ-01 resolved 2026-11-29 by user via `/askme` with Option 1; `68wih-fot15`, `85bad-mux86`, and `18suh-gin43` have none), carriers on all five deferred findings (UC-08..UC-12), and Round 3 findings `PR-301`..`PR-303` (all Low remediation risk and fixed in place; all decisions reversible `yes`). Zero open or blocking questions remain for the human.

### Step S6

- Checked: Round 3 modified `- Scope-Paths:` (adding `docs/configuration.md`, `tests/conftest.py`, and `tests/test_tui_widgets.py`), triggering a second pass per S6 rule 1. Second pass re-read the entire revised `25wic-kaz36` (lines 1-175), confirmed all 29 `- Scope-Paths:` entries match the exact union of the four children, verified zero stale references remain (`"OQ-01 decides"`, `"root cause in ... pubrun ui"`, `"sibling overlap rule for E-01"`), confirmed `aw ipd coverage --no-commit 25wic-kaz36` passed with fingerprint `e932504cfc38`, and confirmed no new findings or ambiguities were introduced. `aw ipd lint --phase review-finalize --agent` and `aw check plans` will be verified before committing.

AW-REVIEW: DONE

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-301 | MEDIUM | IN-SCOPE | R2 / R7 Scope-Paths union & Child table | `25wic-kaz36:7,92-93`; `68wih-fot15:7` (`docs/configuration.md`, `tests/conftest.py`); `85bad-mux86:7` (`src/pubrun/__main__.py`, `tests/test_tui_widgets.py`) | Round 2 reviews of `68wih-fot15` and `85bad-mux86` added `docs/configuration.md`, `tests/conftest.py`, `src/pubrun/__main__.py`, and `tests/test_tui_widgets.py` to child scopes, leaving `25wic-kaz36`'s `- Scope-Paths:` union and `## Child IPDs` rows 02 and 03 out of sync with its children. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `docs/configuration.md`, `tests/conftest.py`, and `tests/test_tui_widgets.py` to `25wic-kaz36` `- Scope-Paths:` (29-path exact union) and updated Child IPDs rows 02 and 03 (including `__main__.py::_serialize_run_info` and `-F`). Recommendation strength: very strong. |
| PR-302 | MEDIUM | IN-SCOPE | R7 Cross-IPD sibling overlaps | `25wic-kaz36:110-112`; `68wih-fot15:69` (E-01, E-02, E-04 overlaps with `72bop-ruw96`, `41kuk-qad81`, `93suc-fig51`, `96dof-muv52`); `85bad-mux86:47` (E-04 overlaps with `70vug-war37`, `82vut-gez48`, `48cuf-zix64`, `72bop-ruw96`); `58pox-xop41:215` (OQ-01 resolved) | `## Cross-IPD validation` still used present tense `"OQ-01 decides"`, listed only `E-01` for `68wih-fot15` (omitting `E-02` `exec` preflight and `E-04` docs overlaps), and listed only `E-03` for `85bad-mux86` (omitting its `E-04` TUI `actions.py`/`details.py` overlaps). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated all three overlap bullets under their owning child id6 to match current child overlap rules and past-tense OQ-01 resolution; verified `aw ipd coverage --no-commit 25wic-kaz36` passes. Recommendation strength: strong. |
| PR-303 | LOW | IN-SCOPE | P / R1 / R2 Writing, citations, completion criteria & validation parity | `25wic-kaz36:38-42,98-101,116-124,134,172`; `58pox-xop41:118,177` (`pubrun ui` shows reconciliation verdict, not crash diagnosis); `src/pubrun/bundle/export.py::_read_allowlisted_regular_file:269`; `TODO.md#Removed from Roadmap:49` | Acronyms (HPC, IPDs, PBS, LSF, SGE, API, ML, CI, RSS, CPU, RNG) were unexpanded on first use; Completion criteria grouped `pubrun ui` with crash diagnosis (owned by `48cuf-zix64`) and omitted TUI prune/delete and `tracked_run(label=...)`; Deferred citations deviated from Section 11.1 forms; Required tests omitted children's three-platform `mypy` checks; gate Honesty rule lacked hard `MUST`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded acronyms on first use, aligned Completion criteria and Required tests with the four children, normalized UC-09/UC-10/UC-12 citations to Section 11.1 forms, and added `MUST` to the gate Honesty rule. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-301 | Sync `25wic-kaz36` `- Scope-Paths:` and Child table with Round 2 child additions? | Yes; add `docs/configuration.md`, `tests/conftest.py`, and `tests/test_tui_widgets.py` and update rows 02 and 03 | Leave stale union in orchestrator | `25wic-kaz36` gate item 2 defines `- Scope-Paths:` as the exact union of child paths; `68wih-fot15:7` and `85bad-mux86:7` now declare those files | yes |
| D-302 | Sync `## Cross-IPD validation` overlap list with `68wih-fot15` E-02/E-04 and `85bad-mux86` E-04 overlaps? | Yes; keep every overlap explicitly owned by its child id6 | Leave only Round 1 overlaps | Keeps Set-level cross-plan reference aligned with child plans (`68wih-fot15:69`, `85bad-mux86:47`) without introducing uncovered orchestrator work (`aw ipd coverage` passed) | yes |
| D-303 | Clarify `pubrun ui` completion criterion to distinguish reconciliation verdict from crash diagnosis? | Yes; name `inspect`/`show` for crash diagnosis and `ui` for reconciliation verdict plus TUI prune/delete | Keep umbrella wording | `58pox-xop41:118,177` explicitly defers TUI crash diagnosis to `48cuf-zix64` E-02 and assigns TUI prune/delete to `58pox-xop41` E-03 | yes |
