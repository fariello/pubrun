---
subject: 63giz-fub32
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/63giz-fub32.jsonl; use aw show 63giz-fub32; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 63giz-fub32

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 21 carried legacy `.agents/workflows/` fallback boilerplate; acronyms (`API`, `IPD`, `HPC`, `CLI`, `CI`) were unexpanded on first prose use; bare symbol names (`core.start`, `resolve_import_mode`, `redact_argv`, `_get_caller_info`) lacked `path::Symbol` citations; `## Child IPDs` listed bare filenames instead of repository-relative paths (`PR-004`); and several cross-plan counts/facts were inaccurate (`PR-002`). The Mermaid flowchart accurately represents the eight-child dependency graph and orchestrator retirement.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 21 (now line 23), `## Goal`, `## Child IPDs`, `## Completion criteria`, `## Deferred / out of scope` | Legacy `.agents/workflows/` parenthetical; unexpanded `API`, `IPD`, `HPC`, `CLI`, `CI`; bare symbol names; bare child filenames | Clean technical-writing standard pointer; expanded acronyms on first prose use; standardized symbol citations to `path::Symbol` (`src/pubrun/core.py::start`, `src/pubrun/core.py::diff`, `src/pubrun/_config_boot.py::resolve_import_mode`, `src/pubrun/capture/redaction.py::redact_argv`, `src/pubrun/_bootstrap.py::_get_caller_info`); full `.aw/records/plans/pending/...` child paths | `p-proofread.md` Section 11.1 and technical writing Reqs 1, 11 (`PR-004`) |
| `## Child IPDs` summary paragraph, `## Scope check`, `## Approval and execution gate` clause 1 | Claimed 23 work `Scope-Paths`, four two-file findings, three docstrings (listing four), stale `a1130-bugs` overlap (`_config_boot.py`, `benchmarks/pull_submissions.py`), and `Q1 in 81xiv-pud63` still defaulted | Corrected to 22 work `Scope-Paths`, five two-file findings (63 + 5 = 68 rows), four docstrings, actual five-file `a1130-bugs` overlap (`core.py`, `docs/api.md`, `docs/manifest.md`, `docs/functional_spec.md`, `docs/configuration.md`), resolved `81xiv-pud63` `OQ-01` (wired into `E-05`), and blocking `OQ-02` | Factual accuracy and cross-Set alignment with reviewed children and `37vip-xuh26` (`PR-002`) |
| `## Deferred / out of scope` (`CLI-04` / choice-error entry) | Used `- Carrier-Evidence:` pointing to pending (`reviewed`) plan `35ges-qow43` alongside `- Carrier: 35ges-qow43` | Kept `- Carrier: 35ges-qow43` and moved `35ges-qow43`'s path into the bullet prose | `s5-questions.md` restricts `- Carrier-Evidence:` to already-executed plans or implemented specs (`PR-003`) |
| `## Scope check`, `## Open questions` (`OQ-02`), `## Approval and execution gate` clause 1 | `OQ-01` resolved to migrate `TODO.md` items to backlog and retire them with no child or backlog carrier; `## Scope check` claimed `Under-scope: none` | Escalated `PR-001` as blocking `OQ-02` (`- Blocking: yes`, `- Status: open`, `- Owner: maintainer`, `- Finding: PR-001`) stating the corrected `TODO.md` inventory (1 checklist item, 2 deferred ideas, 2 `Removed from Roadmap` notes) and updated `## Scope check` and gate clause 1 | Prevent silently dropping maintainer's resolved `OQ-01` decision upon orchestrator retirement (`PR-001`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| PR-001 | `## Open questions` (`OQ-01` / `OQ-02`), `## Scope check` | Maintainer resolved `OQ-01` on 2026-12-01 to move `TODO.md` items to backlog and retire them, but no child plan or backlog item carries that work and `OQ-01` miscounted two `Removed from Roadmap` notes as active work items. | Confirm (1) whether to carry the `TODO.md` migration in a standalone backlog item outside Set `a1130-docs` or in a new child 09 inside Set `a1130-docs`, and (2) whether to migrate only the 3 actionable/deferred items (keeping the 2 `Removed from Roadmap` notes in `TODO.md`) or all 5 subsections. | Track the migration in a standalone backlog item outside Set `a1130-docs` and migrate only the 3 actionable/deferred items while keeping the 2 `Removed from Roadmap` notes in `TODO.md`. | `strong` |

### Step R1

- Checked: `.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md`, all eight child IPDs in Set `a1130-docs` (`84qof-dak40`, `86bab-bax99`, `47zej-cuk99`, `68yin-pof52`, `49qur-map17`, `81xiv-pud63`, `16woj-haw70`, `76qun-wor34`), Set `a1130-bugs` orchestrator `37vip-xuh26` and child `35ges-qow43`, executed plan `51wep-ros36`, `TODO.md` (lines 1-81), `.aw/records/backlog/`, and cited production/test symbols (`src/pubrun/core.py::start`, `src/pubrun/core.py::diff`, `src/pubrun/_config_boot.py::resolve_import_mode`, `src/pubrun/capture/redaction.py::redact_argv`, `src/pubrun/_bootstrap.py::_get_caller_info`, `src/pubrun/__main__.py`, `tests/test_tui.py:64`).
- Verified: every cited child plan, executed plan `51wep-ros36`, pending carrier `35ges-qow43` (`BUG-24`/`BUG-25`), and code symbol resolves accurately. Found four factual inaccuracies in `63giz-fub32` (22 vs 23 work `Scope-Paths`, 5 vs 4 two-file findings, 4 vs 3 docstrings, actual 5-file overlap with `a1130-bugs` instead of `_config_boot.py`/`benchmarks/pull_submissions.py`, and stale `Q1 in 81xiv-pud63` note) (`PR-002`), misused `- Carrier-Evidence:` on pending `35ges-qow43` (`PR-003`), and uncarried resolved `OQ-01` whose premise misclassified two `Removed from Roadmap` notes in `TODO.md` as work items (`PR-001`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (pre-edit: clean, exit 0, 0 findings), `E-01`..`E-08` <-> `V-01`..`V-08` bijection (`Highest E allocated: 08`), typed child-tracking row conformance (`IPD-S407`: all eight `CONFIRM <id6> REACHED executed` rows intact, rows 8 -> 8), exact child filenames in `E-01`..`E-08` and `## Child IPDs`, `- Item-Dependencies:` matching all eight children, carrier declarations on all 12 deferred items, and orchestrator coverage (`IPD-S408`).
- Coverage check (`IPD-S408`):
  - Pre-pass: `aw ipd coverage 63giz-fub32` exited `0` against pre-review fingerprint `b1870011e9d4` (written before commit `80b12ad` resolved `OQ-01`).
  - Attempt 1 (after Round 1 edits surfacing the uncarried resolved `OQ-01` obligation): `aw ipd coverage --no-commit 63giz-fub32` exited `1` (`coverage-fail`, fingerprint `4f79e428ce11`), quoting the uncovered `TODO.md` migration obligation from `OQ-01` (`remedy: assign the quoted obligation by id6 to a child in the table or add a child for it; do not delete the checklist`). Rows: 8 -> 8.
  - Exhaustion / human-gate stop (R6): resolving `IPD-S408` requires a human scope decision (standalone backlog item outside Set `a1130-docs` vs new child 09 inside Set `a1130-docs`, and 3 actionable items vs all 5 `TODO.md` subsections). Per `r2-executability.md` `IPD-S408` item 3 and `s7-finalize.md` (R6 exception), `63giz-fub32` remains `- Status: to-review` with `- Readiness:` left ABSENT, `OQ-02` (`- Blocking: yes`, `- Finding: PR-001`) recorded in the plan, and the blocking question emitted in `02-63giz-fub32.json` (`gates_verdict: true`) to park the item as `awaiting-human`.
  - Post-edit `aw ipd lint --phase review-finalize` confirmed the three expected fail-closed diagnostics on the uncarried/blocking state (`IPD-Q501`, `check.ipd-uncarried-obligation`, `IPD-S408`), with zero other structural defects.

### Step R7

- Checked: Set-wide consistency across `63giz-fub32` and all eight reviewed children (`84qof-dak40`, `86bab-bax99`, `47zej-cuk99`, `68yin-pof52`, `49qur-map17`, `81xiv-pud63`, `16woj-haw70`, `76qun-wor34`, all `- Status: reviewed`, `- Readiness: go-pending-approval`). Verified exact 22 disjoint work `Scope-Paths`, exact 68 finding rows across 63 distinct findings (5 two-file findings split cleanly by file), exact `Item-Dependencies: none` across all eight children, exact child validation parity (`51wep-ros36` dash/heading/link checks, `sanitize_paths.py --check --all`, `76qun-wor34` `examples/verify_all.py`), resolved `81xiv-pud63` `OQ-01` wired into `81xiv-pud63` `E-05`, and five-file cross-Set overlap with Set `a1130-bugs` (`37vip-xuh26`). Fixed `PR-002`..`PR-004` in place; escalated uncarried resolved `63giz-fub32` `OQ-01` (`TODO.md` migration) as `PR-001` / `OQ-02`.

### Step S5

- Checked: `## Open questions` in `63giz-fub32` (`OQ-01` resolved 2026-12-01 by maintainer; `OQ-02` added as `- Blocking: yes`, `- Status: open`, `- Finding: PR-001`) and across all eight children (zero open questions; `81xiv-pud63` `OQ-01` resolved and applied), `## Deferred / out of scope` (12 entries: 1 `- Carrier: 35ges-qow43`, 11 `- Carrier-Declined:`), and findings `PR-001`..`PR-004`. `PR-001` has High Functionality Remediation Risk and requires human scope/content judgment; recorded in `02-63giz-fub32.json` (`gates_verdict: true`).

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | UNDER-SCOPE | `r7-cross-plan.md` / `r2-executability.md` (`IPD-S408`) / `s5-questions.md` | `.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md:170,179-184,238` (`OQ-01`) vs `TODO.md:1-81`, `.aw/records/backlog/`, `84qof-dak40`..`76qun-wor34` | Maintainer resolved `OQ-01` on 2026-12-01 to move `TODO.md` items to backlog and retire them, but this Order-00 orchestrator executes no work itself and no child plan or backlog item carries that migration (`aw ipd coverage` reports `IPD-S408` `coverage-fail`). In addition, `OQ-01` inaccurately described `TODO.md` as holding five work items when two of the five subsections (`Determinism Tracking` and `summary.txt Generation`) are explicitly `## Removed from Roadmap` durable rejection notes. | C:Low; U:Medium; S:Low; F:High; Overall:High | OPEN | Escalated into `63giz-fub32` as blocking `OQ-02` (`- Blocking: yes`, `- Finding: PR-001`) and emitted in `02-63giz-fub32.json` (`gates_verdict: true`) for human decision. Recommended tracking the migration in a standalone backlog item outside Set `a1130-docs` and migrating only the 3 actionable/deferred items while keeping the 2 `Removed from Roadmap` notes in `TODO.md` (recommendation strength: `strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r7-cross-plan.md` / `r1-references.md` | `.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md:119,169,171,238` vs `84qof-dak40`..`76qun-wor34` and `37vip-xuh26:7` | Four cross-plan factual inaccuracies: (1) line 119 claimed 23 work `Scope-Paths` and four two-file findings (actual: 22 disjoint paths and five two-file findings); (2) line 169 claimed three docstrings while listing four; (3) line 171 claimed `a1130-bugs` had no declared `Scope-Paths` and overlapped on `_config_boot.py` and `benchmarks/pull_submissions.py` (actual: `37vip-xuh26` overlaps on `core.py`, `docs/api.md`, `docs/manifest.md`, `docs/functional_spec.md`, and `docs/configuration.md`, and does not touch `_config_boot.py` or `benchmarks/pull_submissions.py`); (4) line 238 referred to `Q1 in 81xiv-pud63` as defaulted (actual: `81xiv-pud63` `OQ-01` was resolved on 2026-12-01 and wired into `81xiv-pud63` `E-05`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Corrected all four statements in `## Child IPDs`, `## Scope check`, and gate clause 1 (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | IN-SCOPE | `s5-questions.md` carrier semantics / `r2-executability.md` | `.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md:141-143` vs `.aw/system/workflows/plan-review/steps/s5-questions.md:84-86` and `35ges-qow43:9` | The first deferred entry (`CLI-04` and choice-error finding) carried `- Carrier-Evidence:` pointing to pending (`- Status: reviewed`) plan `35ges-qow43`, whereas `s5-questions.md` restricts `- Carrier-Evidence:` to already-executed plans or implemented specs. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Retained `- Carrier: 35ges-qow43` and cited `35ges-qow43`'s path in the bullet prose (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `r1-references.md` | `.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md:21,32,45,110-117,124-129,148` | Line 21 carried legacy `.agents/workflows/` boilerplate; `API`, `IPD`, `HPC`, `CLI`, and `CI` were unexpanded on first prose use; symbol citations omitted `path::Symbol` anchors; and `## Child IPDs` listed bare filenames instead of repo-relative paths. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 21, expanded acronyms on first prose use, standardized symbol citations to `path::Symbol`, and used repo-relative child paths in `## Child IPDs` (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 fixed `PR-002`..`PR-004` without altering `E-*`/`V-*` rows (8 -> 8), `- Scope-Paths:`, or `- Item-Dependencies:`. Blocking finding `PR-001` (`OQ-02`) and `IPD-S408` (`coverage-fail`, fingerprint `4f79e428ce11`) require human input via `02-63giz-fub32.json` (`gates_verdict: true`); another automated review pass without that human decision cannot resolve them. Stopping cleanly per R6 (`- Status: to-review`, `- Readiness:` absent).

## Round 2

### Step P

- Checked: Complete revised `.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md` and newly created standalone backlog item `.aw/records/backlog/open/20261201-migratetodotod-01-26miz-xuf90-migrate-actionable-todo-md-items-to-backlog.backlog.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Verified: Python Package Index (PyPI) is expanded on first use in `## Deferred / out of scope`, all paths and symbol citations conform to Section 11.1, and no ambiguity or placeholder remains.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Child IPDs` rows 01 and 02 (`84qof-dak40`, `86bab-bax99`) | Listed `.aw/records/plans/pending/...` paths | Updated to `.aw/records/plans/executed/...` paths matching current disk state | Factual accuracy after `84qof-dak40` and `86bab-bax99` executed on `main` (`PR-005`) |
| `## Deferred / out of scope` entry 1 (`35ges-qow43`) | Referred to `pending plan 35ges-qow43` with `- Carrier: 35ges-qow43` | Updated to `executed plan 35ges-qow43` with `- Carrier-Evidence: .aw/records/plans/executed/20261130-a1130-bugs-06-35ges-qow43-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md` | `35ges-qow43` moved to `executed/`; matches `s5-questions.md` carrier semantics and resolves stale path drift (`PR-005`) |
| `## Deferred / out of scope` entry 2, `## Scope check`, `## Open questions` (`OQ-01`, `OQ-02`), `## Approval and execution gate` clause 1 | Escalated blocking `OQ-02` (`PR-001`) with `Under-scope` gap | Recorded maintainer's 2026-12-01 `Option 1` resolution on `OQ-02` (`- Status: resolved`, `- Blocking: no` with recorded reason), added out-of-scope entry with `- Carrier: 26miz-xuf90`, cleared `Under-scope`, and updated gate clause 1 | Apply maintainer `Option 1` decision and clear `PR-001` / `IPD-S408` (`PR-001`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| (none) | - | No unresolved ambiguities remain. | None | None | very strong |

### Step R1

- Checked: Verified live disk state of all eight children in Set `a1130-docs` (`84qof-dak40` and `86bab-bax99` now `executed` under `.aw/records/plans/executed/`; `47zej-cuk99`, `68yin-pof52`, `49qur-map17`, `81xiv-pud63`, `16woj-haw70`, `76qun-wor34` `approved` under `.aw/records/plans/pending/`), executed plan `35ges-qow43` under `.aw/records/plans/executed/`, newly created standalone backlog carrier `26miz-xuf90` (`.aw/records/backlog/open/20261201-migratetodotod-01-26miz-xuf90-migrate-actionable-todo-md-items-to-backlog.backlog.md`), and `TODO.md` (lines 1-81). Updated the three executed plan paths (`35ges-qow43`, `84qof-dak40`, `86bab-bax99`) in `63giz-fub32` (`PR-005`).

### Step R2

- Checked: Pre-edit `aw ipd lint --phase author --agent` reported the two expected Round 1 stops (`IPD-Q501`, `IPD-S408`). After creating standalone backlog item `26miz-xuf90` (`aw check backlog --agent`: exit 0, `conforms`) and applying the maintainer's `Option 1` resolution to `63giz-fub32`:
  - `E-01`..`E-08` <-> `V-01`..`V-08` bijection intact (`Highest E allocated: 08`), typed child-tracking rows (`IPD-S407`) unchanged (`rows: 8 -> 8`).
  - Coverage check (`IPD-S408`): Attempt 2 (`aw ipd coverage --no-commit 63giz-fub32`) exited `0` (`Orchestrator 63giz-fub32 is ready for review.`, fingerprint `16688af5ded7`, model `uri/its_direct/pt3-claude-opus-5.5-1m-us`), clearing `## Coverage findings` and recording `- Coverage: pass`. Rows: `8 -> 8`.
  - Post-edit `aw ipd lint --phase review-finalize --agent` verified `outcome: clean` (exit 0; 0 errors, 0 warnings).

### Step R7

- Checked: Set-wide consistency across `63giz-fub32`, executed children `84qof-dak40` and `86bab-bax99`, approved children `47zej-cuk99`..`76qun-wor34`, executed `35ges-qow43`, and standalone backlog carrier `26miz-xuf90`. Every documentation-drift finding is owned by `84qof-dak40`..`76qun-wor34` or explicitly deferred with a valid carrier (`- Carrier-Evidence:` for `35ges-qow43`, `- Carrier: 26miz-xuf90` for the three actionable/deferred `TODO.md` subsections, and `- Carrier-Declined:` for the 11 out-of-scope code/schema/release-note items).

### Step S5

- Checked: Applied maintainer's 2026-12-01 terminal answer (`Option 1`) to `02-63giz-fub32-a1-todo-md-migration-carrier`: created standalone backlog item `26miz-xuf90` outside Set `a1130-docs`, resolved `OQ-02` (`- Status: resolved`, `- Blocking: no` with recorded reason, `- Owner: maintainer`, `- Finding: PR-001`), cross-referenced `26miz-xuf90` from `OQ-01` and `## Deferred / out of scope`, and cleared Round 1 finding `PR-001` via the escalation return path (`s5-questions.md`). Zero open questions remain on `63giz-fub32` or any child of Set `a1130-docs`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | UNDER-SCOPE | `r7-cross-plan.md` / `r2-executability.md` (`IPD-S408`) / `s5-questions.md` | `.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md:146-147,174,183-196,250` (`OQ-01`, `OQ-02`) vs `.aw/records/backlog/open/20261201-migratetodotod-01-26miz-xuf90-migrate-actionable-todo-md-items-to-backlog.backlog.md` | Maintainer resolved `OQ-01` on 2026-12-01 to migrate `TODO.md` items to backlog, leaving an uncarried obligation (`IPD-S408` `coverage-fail`) and an inaccurate `TODO.md` item count. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Maintainer answered `OQ-02` on 2026-12-01 with `Option 1`: filed standalone backlog item `26miz-xuf90` outside Set `a1130-docs` to migrate the 3 actionable/deferred `TODO.md` subsections while keeping the 2 `Removed from Roadmap` notes in `TODO.md`, resolved `OQ-02` (`- Blocking: no`), added `- Carrier: 26miz-xuf90` to `## Deferred / out of scope`, and re-verified `aw ipd coverage` passes (fingerprint `16688af5ded7`, exit 0) (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r7-cross-plan.md` / `r1-references.md` | `.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md:122,173,175,250` | Four cross-plan factual inaccuracies (Scope-Paths count, two-file finding count, docstring count, `a1130-bugs` overlap, and stale `81xiv-pud63` `OQ-01` note). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Fixed in Round 1 and verified in Round 2 (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | IN-SCOPE | `s5-questions.md` carrier semantics / `r2-executability.md` | `.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md:144-145` | Deferred entry 1 (`35ges-qow43`) originally used `- Carrier-Evidence:` while `35ges-qow43` was still pending. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Fixed in Round 1 and updated in Round 2 (`PR-005`) once `35ges-qow43` reached `executed` (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `r1-references.md` | `.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md:21,35,113-120,127-132,146` | Legacy `.agents/workflows/` boilerplate, unexpanded acronyms, bare symbols, and bare child filenames. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Fixed in Round 1 and verified in Round 2 (including expanding PyPI in new deferred entry 2) (recommendation strength: `strong`). |
| PR-005 | MEDIUM | IN-SCOPE | `r1-references.md` / `s5-questions.md` | `.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md:113-114,144-145` vs `.aw/records/plans/executed/` (`84qof-dak40`, `86bab-bax99`, `35ges-qow43`) | After Round 1 parked, `35ges-qow43`, `84qof-dak40`, and `86bab-bax99` executed and moved to `.aw/records/plans/executed/`, leaving stale `.aw/records/plans/pending/` references in `## Child IPDs` rows 01-02 and `## Deferred / out of scope` entry 1. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `## Child IPDs` rows 01 (`84qof-dak40`) and 02 (`86bab-bax99`) to their `executed/` paths, updated deferred entry 1 prose for executed `35ges-qow43`, and set `- Carrier-Evidence:` to `.aw/records/plans/executed/20261130-a1130-bugs-06-35ges-qow43-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md` (recommendation strength: `very strong`). |

### Step S6

- Checked: Round 2 applied the maintainer's `Option 1` decision (`PR-001`, creating carrier `26miz-xuf90` and resolving `OQ-02`) and updated three newly executed plan paths (`PR-005`) without adding or removing `E-*`/`V-*` rows (`8 -> 8`) or changing `- Scope-Paths:` or `- Item-Dependencies:`. `aw ipd coverage` passed (fingerprint `16688af5ded7`), `aw ipd lint --phase review-finalize` passed, and zero open questions or unfixed findings remain. No further re-review pass is needed.

AW-REVIEW: DONE
