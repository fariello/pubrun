---
subject: 20web-xix93
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/20web-xix93.jsonl; use aw show 20web-xix93; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: plan 20web-xix93

## Round 1

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Cross-IPD validation` | Cited `reconcile.sidecar.load_reconciliation`, `report.crash_diag.diagnose_run`, `report.utils.hydrate_manifest_with_report`, and `bundle.export.export_bundle` without full repository paths | Cited `src/pubrun/reconcile/sidecar.py::load_reconciliation`, `src/pubrun/report/crash_diag.py::diagnose_run`, `src/pubrun/report/utils.py::hydrate_manifest_with_report`, and `src/pubrun/bundle/export.py::export_bundle` | Conforms to Section 11.1 code citation format (`path::Symbol`) |
| `## Goal`, `## Cross-IPD validation`, `## Scope check` | Described children as "disjoint" / "disjoint files" | Qualified as "disjoint source modules" (`src/`) and noted that `docs/manifest.md` is updated by both `76joj-xun68` and `36gib-den99` in isolated worktrees | Accurate cross-plan scope description after child reviews added `docs/manifest.md` to both `76joj-xun68` and `36gib-den99` |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: `.aw/records/plans/pending/20261128-a1128-bugs-00-20web-xix93-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md`, all 8 child IPDs (`69qas-zes57`, `67bev-pux26`, `76joj-xun68`, `38poh-hub60`, `36gib-den99`, `30duh-qaz42`, `28pox-fod77`, `54ves-jes61`), all 39 declared `- Scope-Paths:` on disk, git commit `43ca5b7`, and the four cross-IPD symbols (`load_reconciliation`, `diagnose_run`, `hydrate_manifest_with_report`, `export_bundle`).
- Verified: git commit `43ca5b7` and all four cited symbols resolve in the repository. Found `src/pubrun/exec_wrapper/identity.py` in `20web-xix93`'s `- Scope-Paths:` with no child plan owning it after `36gib-den99` deferred `BUG-35b` to `20sik-maj10` (recorded as `PR-001` and fixed).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (exit 0, clean), `aw ipd coverage 20web-xix93` (`Orchestrator 20web-xix93 is ready for review`), `E-01`..`E-08` and `V-01`..`V-08` bijection, `## Child IPDs, sequence, and dependencies` table, and `## Approval and execution gate`.
- Verified: All 8 child-tracking rows conform to `IPD-S407` and `IPD-S408`. Updated `## Approval and execution gate` to state conditional runner/executor finalize ownership and never-push rule explicitly (`PR-003`).

### Step R7

- Checked: All 8 child plans in Set `a1128-bugs` (`69qas-zes57`, `67bev-pux26`, `76joj-xun68`, `38poh-hub60`, `36gib-den99`, `30duh-qaz42`, `28pox-fod77`, `54ves-jes61`) for `- Status:`, `- Readiness:`, `- Item-Dependencies:`, `- Scope-Paths:`, and `## Deferred / out of scope`.
- Verified: All 8 children are `Status: reviewed` and `Readiness: go-pending-approval`. Dependency graph (`38poh-hub60` -> `30duh-qaz42`, and all 7 -> `54ves-jes61`) matches `20web-xix93`'s Mermaid diagram, `E-*` dependencies, and child table. Reconciled `BUG-35b` deferral from `36gib-den99` to `20sik-maj10` (`PR-001`) and `docs/manifest.md` overlap between `76joj-xun68` and `36gib-den99` (`PR-002`).

### Step S5

- Checked: `## Open questions` in `20web-xix93` (`None.`) and all findings (`PR-001`, `PR-002`, `PR-003`).
- Verified: All findings were fixed in place with Low Remediation Risk; no open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|----|----------|-------|------|----------|---------|------------------|----------|------------|
| PR-001 | MEDIUM | IN-SCOPE | R7 / R1 (Cross-plan consistency) | `.aw/records/plans/pending/20261128-a1128-bugs-00-20web-xix93-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md:7`, `.aw/records/plans/pending/20261128-a1128-bugs-05-36gib-den99-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md:37` | Orchestrator still listed `src/pubrun/exec_wrapper/identity.py` in `- Scope-Paths:` and claimed `36gib-den99` fixes `BUG-35b` (Windows `PATHEXT` resolution), whereas `36gib-den99` removed `identity.py` and deferred `BUG-35b` to `20sik-maj10` (Set `a1128-compat`, E-02) during review. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed `src/pubrun/exec_wrapper/identity.py` from `- Scope-Paths:`, updated `Child IPDs` row 05 and `Completion criteria` bullet 5 to `BUG-31`..`BUG-35a`, and documented `BUG-35b` deferral to `20sik-maj10` in `## Deferred / out of scope (with reason)`. Recommendation strength: very strong. |
| PR-002 | LOW | IN-SCOPE | R7 / Check P (Cross-plan consistency) | `.aw/records/plans/pending/20261128-a1128-bugs-00-20web-xix93-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md:26`, `.aw/records/plans/pending/20261128-a1128-bugs-03-76joj-xun68-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md:7`, `.aw/records/plans/pending/20261128-a1128-bugs-05-36gib-den99-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md:7` | Orchestrator claimed "disjoint files" across all 8 children, but `docs/manifest.md` is in `- Scope-Paths:` of both `76joj-xun68` and `36gib-den99`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Qualified `Goal`, `Cross-IPD validation`, and `Scope check` to "disjoint source modules" and noted that `docs/manifest.md` is updated by both `76joj-xun68` and `36gib-den99` in isolated worktrees. Recommendation strength: strong. |
| PR-003 | LOW | IN-SCOPE | R2 / S7 (Execution contract) | `.aw/records/plans/pending/20261128-a1128-bugs-00-20web-xix93-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md:182` | `## Approval and execution gate` instructed finalizing through `aw ipd finalize` as the primary clause without clearly separating managed-lane runner retirement from manual finalization, and omitted the never-push rule. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `## Approval and execution gate` to state conditional runner/executor finalize ownership and the never-push rule explicitly. Recommendation strength: strong. |
| PR-004 | MEDIUM | IN-SCOPE | S5 (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-bugs-00-20web-xix93-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md:122` | Deferred items (`BUG-35b` and `BUG-53`) lacked explicit `- Carrier:` / `- Carrier-Declined:` lines required by `check.ipd-uncarried-obligation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: 20sik-maj10` to `BUG-35b` and `- Carrier-Declined:` to `BUG-53` (matching `54ves-jes61`). Recommendation strength: very strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|


## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-00-20web-xix93-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and Section 11.1 code-citation rules. The plan was tracked and unchanged (`git status --short` empty), so no pre-review snapshot commit was needed. Pre-pass `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, two `IPD-C802` em-dash advisories on line 146) and `aw ipd coverage --no-commit 20web-xix93` reported ready. Removed the two em dashes on line 146, expanded acronyms on first use (CLI, I/O, CPU, PEM, URI, TOCTOU, JSON, TTY, CWD, `PATHEXT`), normalized `BUG-53` widget paths to repo-relative `src/pubrun/tui/widgets/...`, added the `20web-xix93` retirement node to the Goal Mermaid flowchart (requirement 12(d)-(e)), and kept all structural markers intact.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `- Scope-Paths:` & `## Child IPDs` rows 03-05 | Listed only 38 `src/` files (omitting 3 `docs/` and 19 `tests/` files from children); rows 03-05 omitted doc sync | Updated `- Scope-Paths:` to the exact 60-path union of all eight children and noted `docs/manifest.md`, `docs/hpc.md`, and `docs/functional_spec.md` in rows 03-05 | PR-201; R2 / R7 accuracy |
| `## Goal`, Mermaid diagram, `E-05`, `E-07`, row 07, `BUG-53`, `Scope check` | Said 52 / 51 remaining bugs, `BUG-31..BUG-35`, `BUG-42..BUG-46`, "four Textual widgets" naming 3 short paths; diagram omitted `20web-xix93` retirement | Reconciled to 53 active defects (`BUG-01..BUG-52` excluding `BUG-35b`, counting `BUG-46a`/`BUG-46b`), `BUG-31..BUG-35a`, `BUG-42..BUG-46b`, three `src/pubrun/tui/widgets/...` modules matching `54ves-jes61`, and added `20web-xix93` retirement node to diagram | PR-202; R7 and requirement 12(d)-(e) |
| `V-01`..`V-08` & `## Approval and execution gate` | Glob-only `V-*` evidence; single-paragraph gate lacking open-questions, scope-fence, hard-`MUST` honesty, and path-scoped commit clauses | Strengthened `V-01`..`V-08` with exact `ls` / `grep -E "^- Status:"` commands and exact child filenames; structured the five-point orchestrator execution contract naming `aw ipd finalize 20web-xix93` | PR-203; R2 / S7 gate contract |
| `## Cross-IPD validation`, `## Validation and cross-check`, `## Goal`, `## Child IPDs` | Two em dashes (`IPD-C802`), unexpanded acronyms (CLI, I/O, CPU, PEM, URI, TOCTOU, JSON, TTY, CWD, `PATHEXT`), missing child-owned cross-Set overlap notes | Removed em dashes, expanded acronyms on first use, added explicit `Owner:` labels and child-owned cross-Set overlap pointers (`30duh-qaz42`, `54ves-jes61`, `67bev-pux26`) | PR-204; Check P and R7 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| None | - | No unresolved proofreading ambiguity remains after Round 2 revisions. | None | None | very strong |

### Step R1

- Checked: every file, commit, symbol, carrier, and child plan cited by `20web-xix93`:
  - All eight child IPDs in Set `a1128-bugs` (`69qas-zes57`, `67bev-pux26`, `76joj-xun68`, `38poh-hub60`, `36gib-den99`, `30duh-qaz42`, `28pox-fod77`, `54ves-jes61`, all `- Status: reviewed` and `- Readiness: go-pending-approval`) and their latest review records.
  - All 60 unique `- Scope-Paths:` across the eight children verified present on disk (`38` `src/` modules, `3` `docs/` files, `19` `tests/` files).
  - Commit `43ca5b7f503e01564d050d197e2f73768c220582` (`git rev-parse --verify 43ca5b7`).
  - Cited symbols: `src/pubrun/reconcile/sidecar.py::load_reconciliation:227`, `src/pubrun/report/crash_diag.py::diagnose_run:1636`, `src/pubrun/report/utils.py::hydrate_manifest_with_report:213`, `src/pubrun/bundle/export.py::export_bundle:474`, `src/pubrun/exec_wrapper/identity.py::resolve_executable:269`.
  - Deferred carrier `20sik-maj10` (`.aw/records/plans/pending/20261128-a1128-compat-02-20sik-maj10-fix-windows-and-macos-capture-liveness-and-exec-resolution.ipd.md` E-02 owns `PATHEXT` resolution in `resolve_executable`) and `54ves-jes61` Deferred section (`BUG-53` across `actions.py`, `details.py`, `resources.py`).

### Step R2

- Checked: E/V bijection (`E-01`..`E-08` <-> `V-01`..`V-08`), typed child-tracking rows (`IPD-S407`: all eight `CONFIRM <id6> REACHED executed` rows conform, rows 8 -> 8), exact child filenames in `## Child IPDs` and `V-01`..`V-08`, 60-path `- Scope-Paths:` union (PR-201), concrete `V-*` verification commands and five-point execution contract (PR-203), deferred obligation carriers (`Carrier: 20sik-maj10` and `Carrier-Declined:`), and orchestrator coverage (`IPD-S408`).
- Coverage check (`IPD-S408`):
  - Pre-pass: `aw ipd coverage --no-commit 20web-xix93` reported ready for review.
  - Attempt 1 (after Round 2 edits): `aw ipd coverage --no-commit 20web-xix93` exited `0` (`Orchestrator 20web-xix93 is ready for review.`, fingerprint `e9ecc5033a3a`, `- Coverage: pass`). Rows: 8 -> 8.

### Step R7

- Checked: Set-wide consistency across `20web-xix93` and all eight recently re-reviewed children (`69qas-zes57`, `67bev-pux26`, `76joj-xun68`, `38poh-hub60`, `36gib-den99`, `30duh-qaz42`, `28pox-fod77`, `54ves-jes61`). Verified dependencies (`30duh-qaz42` depends on `executed:38poh-hub60`; `54ves-jes61` depends on all seven preceding children; all others have `none`), disjoint `src/` module partitioning (with only `docs/manifest.md` shared between `76joj-xun68` and `36gib-den99`), exact `BUG-*` ranges (`BUG-31..BUG-35a`, `BUG-42..BUG-46b`), 60-path `- Scope-Paths:` union, and cross-Set sibling overlaps (`30duh-qaz42`/`58pox-xop41`/`53yep-dov19`, `54ves-jes61`/`85bad-mux86`/`72bop-ruw96`, `67bev-pux26`/`20sik-maj10`).

### Step S5

- Checked: `## Open questions` in `20web-xix93` (`None.`) and all eight children (`None.` in every child), deferred carriers (`Carrier: 20sik-maj10`, `Carrier-Declined:`), and Round 2 findings `PR-201`..`PR-204` (all Low remediation risk and fixed in place; all decisions reversible `yes`). Zero open or blocking questions remain for the human.

### Step S6

- Checked: Round 2 modified `- Scope-Paths:` (expanding from 38 `src/` files to the 60-path child union), triggering a second pass per S6 rule 1. Second pass re-read the entire revised `20web-xix93` (lines 1-205), verified all eight child filenames in `## Child IPDs` and `V-01`..`V-08` match files on disk character-for-character, verified zero stale text remains (`"51 remaining"`, `"BUG-31 through BUG-35."`, `"BUG-42 through BUG-46"`, `"four Textual widgets"`, em dashes), confirmed `aw ipd coverage --no-commit 20web-xix93` passed (`e9ecc5033a3a`), and confirmed no new findings or ambiguities remain. `aw ipd lint --phase review-finalize --agent` will be verified before and after committing.

AW-REVIEW: DONE

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-201 | MEDIUM | IN-SCOPE | R2 / R7 Scope-Paths union and Child table | `20web-xix93:7,100-102`; child `- Scope-Paths:` across `69qas-zes57`..`54ves-jes61` (60 unique paths total) | `20web-xix93`'s `- Scope-Paths:` listed only 38 `src/` files and omitted all 3 `docs/` files (`docs/functional_spec.md`, `docs/hpc.md`, `docs/manifest.md`) and 19 `tests/` files declared by its eight children, and `## Child IPDs` rows 03-05 omitted the doc updates. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `20web-xix93` `- Scope-Paths:` to the exact 60-path union of all eight children and noted the doc updates in rows 03-05. Recommendation strength: very strong. |
| PR-202 | MEDIUM | IN-SCOPE | R7 / Check P Bug counts, ranges, `BUG-53`, and diagram | `20web-xix93:34,36-46,76,86,104,128,134`; `36gib-den99` (`BUG-31..BUG-35a`); `28pox-fod77` (`BUG-42..BUG-46b`, 6 defects); `54ves-jes61:136` (`BUG-53`, 3 widget modules) | `Goal` and `Scope check` counted 52 / 51 bugs while children cover 53 active defects (`BUG-01..BUG-52` excluding `BUG-35b`, counting `BUG-46a`/`BUG-46b`); `E-05` still read `BUG-31..BUG-35`; `E-07` and row 07 omitted `BUG-46a`/`BUG-46b`; `BUG-53` said "four Textual widgets" while naming three short paths; Goal Mermaid flowchart omitted orchestrator retirement. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Reconciled active defect count and `BUG-35a`/`BUG-46b` ranges across `Goal`, `E-05`, `E-07`, row 07, and `Scope check`; aligned `BUG-53` to the three `src/pubrun/tui/widgets/...` modules; added the `20web-xix93` retirement node to the Mermaid diagram. Recommendation strength: very strong. |
| PR-203 | MEDIUM | UNDER-SCOPE | R2 / S7 Execution contract and `V-*` evidence | `20web-xix93:148-193`; `.aw/system/workflows/plan-review/steps/s7-finalize.md:31-46` | `V-01`..`V-08` used wildcard globs without exact verification commands or child filenames, and `## Approval and execution gate` was a single paragraph missing the open-questions gate, scope-fence declaration, hard-`MUST` honesty rule, path-scoped commit rule, and `20web-xix93` ID on `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Strengthened `V-01`..`V-08` with exact `ls` / `grep -E "^- Status:"` commands and exact child filenames, and replaced the gate paragraph with a complete five-point orchestrator execution contract. Recommendation strength: very strong. |
| PR-204 | LOW | IN-SCOPE | Check P / R7 Em dashes, acronyms, and cross-Set overlaps | `aw ipd lint --phase author --verbose` (2 `IPD-C802` em dashes on `20web-xix93:146`); `20web-xix93:34,99-103,120-126`; `30duh-qaz42:52`, `54ves-jes61`, `67bev-pux26` | Line 146 contained two em dashes (`IPD-C802` advisories), multiple acronyms were unexpanded on first use (CLI, I/O, CPU, PEM, URI, TOCTOU, JSON, TTY, CWD, `PATHEXT`), and `## Cross-IPD validation` omitted explicit `Owner:` labels and child-owned cross-Set overlap references. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed em dashes (clearing `IPD-C802`), expanded acronyms on first use, and added explicit `Owner:` labels plus child-owned cross-Set overlap notes in `## Cross-IPD validation`. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-201 | Include all 60 child `- Scope-Paths:` (docs + tests + src) in `20web-xix93`? | Yes; full 60-path union | Keep only 38 `src/` files | Orchestrator `- Scope-Paths:` represents the union of its children's scopes (consistent with sibling orchestrator `25wic-kaz36`) | yes |
| D-202 | How to count active bugs in `20web-xix93` after `BUG-35b` deferral and `BUG-46a`/`BUG-46b` split? | State "53 active defects (`BUG-01` through `BUG-52`, excluding deferred `BUG-35b` and counting `BUG-46a`/`BUG-46b` separately)" | Keep stale "51 remaining" | Exact sum across children: 8+8+8+6+5+6+6+6 = 53 active defects | yes |
| D-203 | Add child-owned cross-Set overlap notes to `## Cross-IPD validation`? | Yes, each explicitly owned by its child id6 (`30duh-qaz42`, `54ves-jes61`, `67bev-pux26`) | Omit cross-Set overlaps from orchestrator | Matches `30duh-qaz42:52`, `25wic-kaz36`, and `20sik-maj10` while passing `aw ipd coverage 20web-xix93` cleanly | yes |
