---
subject: 22giq-pif52
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/22giq-pif52.jsonl; use aw show 22giq-pif52; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 22giq-pif52

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-reg-meta-04-22giq-pif52-document-register-metadata-and-register-seed-in-the-referenc.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: `E-01` and `E-03` cited a non-existent `Convenience wrapper` table in `docs/api.md` and mis-cited `docs/architecture.md` section `16` (`## 16. Public API`) as section `21` (`PR-001`); `E-03` and `## Project conventions` omitted enclosing class `TestCliErgonomicsAndCompat2ge0ea` on `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active`; `E-04` used parenthetical symbol references instead of `path::Symbol`; line 19 carried legacy `.agents/workflows/` fallback boilerplate; `API`, `JSON`, and `CLI` were unexpanded on first prose use; `## Project conventions` omitted other approved overlapping Sets (`a1130-bugs`, `sched-recon`, `win-tree`, `38haw-sed13`); and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/` (`PR-004`). Diagram not required per Req 12(c) (documentation sync across existing files for two functions whose flowcharts already live in `77xan-pok23` and `29fiy-wut15`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `E-01`, `E-03`, `V-01`, `V-03` | `E-01` targeted a non-existent `register_output()` \| `Convenience wrapper` table in `docs/api.md`; `E-03` targeted `docs/architecture.md` section `21` for the module-level function table | Updated `E-01`/`V-01` to target `docs/api.md#API Summary` and `docs/api.md#Threading Model`; updated `E-03`/`V-03` to target `docs/architecture.md#16. Public API` | Both citations pointed at non-existent tables (`docs/api.md:637-681`, `docs/architecture.md:249-276,325-374`) (`PR-001`) |
| `E-04`, `## Required tests / validation`, `V-03`, `V-04` | Bare `python3 -c` with `start()` (no `PYTHONPATH=src`, no `TemporaryDirectory`); `V-04` demanded `status: pass` from `aw sanitize --agent`; `-p no:randomly`; omitted zero-skipped and execution-time count re-derivation | Prefixed probe with `PYTHONPATH=src` and `tempfile.TemporaryDirectory()` as `output_dir`; fixed `V-04` to require `"outcome":"clean"`, `"exit":0`, `"findings":0`; switched pytest to `--no-cov -p randomly`; required zero skipped and execution-time count re-derivation | Prevents stray `runs/` and wrong-checkout imports, matches actual `aw sanitize --agent` schema, and matches CI (`.github/workflows/ci.yml:45-48`) (`PR-002`) |
| `## Goal`, `E-01`..`E-03`, `V-02` | "redacts both sections like other free-form user data"; omitted whitespace-stripping / empty no-op / `pubrun.annotate(seed=...)` alternative; omitted `docs/functional_spec.md#5.2` note; inconsistent heading backticks; missing no-em/en-dash reminder in `E-02`/`E-03` | Aligned wording with reviewed `77xan-pok23`/`93wog-yof21`, added `docs/functional_spec.md#5.2` determinism note, matched backticked heading style in `docs/api.md` and `docs/manifest.md`, and added no-em/en-dash reminders to `E-02`/`E-03` | Keeps reference docs accurate against reviewed siblings and existing doc conventions (`PR-003`) |
| `- Concern:`, line 19 (now line 21), `E-03`, `E-04`, `## Project conventions`, gate clause 5 | Legacy `.agents/workflows/` boilerplate; unexpanded `API`, `JSON`, `CLI`; missing class `TestCliErgonomicsAndCompat2ge0ea`; parenthetical symbol refs; incomplete cross-Set overlap note; gate clause 5 omitted hand-rolled `git mv` ban | Cleaned line 21; expanded acronyms on first prose use; standardized all citations to `path::Symbol`; noted approved overlapping Sets (`a1130-docs`, `a1130-bugs`, `sched-recon`, `win-tree`, `38haw-sed13`); added `Never hand-roll git mv to executed/.` | `r1-references.md`, `p-proofread.md` Section 11.1, technical writing Reqs 1 and 11, `r7-cross-plan.md`, and S7 execution contract (`PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-reg-meta-04-22giq-pif52-document-register-metadata-and-register-seed-in-the-referenc.ipd.md` front matter, `E-01`..`E-04`, `- Scope-Paths:` (6 paths), backlog `36joq-vun20`, Set `reg-meta` orchestrator `29fiy-wut15` plus siblings `77xan-pok23`, `58dix-fam85`, `93wog-yof21`, `46sax-nus49`, and overlapping Sets.
1. Yes. Updates five authoritative reference documents (`docs/api.md`, `docs/functional_spec.md`, `docs/manifest.md`, `docs/configuration.md`, `docs/architecture.md`) and the shipped `src/pubrun/resources/default.toml` configuration asset (tested by `tests/test_cli.py`), and downstream child `46sax-nus49` depends on `executed:22giq-pif52`.
2. No. Does not touch leak-sanitizing, redaction, commit, worktree-isolation, or sandbox code.
3. No. Declares 6 `Scope-Paths`, 4 E-items, and 3 task groups (`Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists all 6 files (`docs/api.md`, `docs/functional_spec.md`, `docs/manifest.md`, `docs/configuration.md`, `docs/architecture.md`, `src/pubrun/resources/default.toml`).
5. Yes (bounded). A malformed edit to `src/pubrun/resources/default.toml` breaks default config parsing across the package, and wrong table targets or an unisolated `python3 -c` probe would misplace edits or dirty the checkout with `runs/`.

AW-TIER: complex

### Step R1

- Checked: `docs/api.md` (lines 120–200, 515–689), `docs/functional_spec.md` (lines 220–255, 791, 835–890), `docs/manifest.md` (lines 1–50, 540–765), `docs/configuration.md` (lines 115–280, 316–326), `docs/architecture.md` (lines 150–394), `src/pubrun/resources/default.toml` (lines 168–173, 508–511), `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active` (lines 2052, 2145–2162), `TODO.md:49` (`#removed-from-roadmap`), `aw sanitize --agent` actual output, and `E-04`'s `grep` regex against `docs/` and `src/pubrun/resources/default.toml`.
- Verified: `E-04`'s `grep` matches the exact 7 lines described (6 stale lines to update + 1 unrelated CLI line `docs/functional_spec.md:791`); nothing links to `14.3 Deferred APIs (Future Work)` so retitling to `14.3 Retired APIs` breaks zero links. Found broken table/section citations in `E-01` and `E-03` (`PR-001`), wrong `aw sanitize --agent` result key in `V-04` (`PR-002`), missing `docs/functional_spec.md#5.2` sync (`PR-003`), and missing class name on the `tests/test_cli.py` citation (`PR-004`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), 1:1 E/V bijection (`E-01`..`E-04` <-> `V-01`..`V-04`, `Highest E allocated: 04`), `- Scope-Paths:` (6 paths), `- Item-Dependencies: executed:77xan-pok23, executed:58dix-fam85, executed:93wog-yof21`, `- From-Backlog: 36joq-vun20`, runtime-demonstration reachability (`E-04` runs an isolated `pubrun.noauto` start/stop cycle to print `extensions` and `determinism`), live-artifact/count convention, and S7 execution contract.
- Found: `E-01` and `E-03` pointed at non-existent tables (`PR-001`); `E-04`'s `python3 -c` lacked `PYTHONPATH=src` and `tempfile.TemporaryDirectory()`, `V-04` demanded non-existent `status: pass` from `aw sanitize --agent`, required tests 1–2 used `-p no:randomly`, and `V-03`/`V-04` lacked zero-skipped and execution-time count re-derivation (`PR-002`); gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-004`).

### Step R3

- Checked: security and privacy across `E-01`..`E-04` (full form). No production security code is modified; `E-04` runs `aw sanitize --agent` to confirm no local paths or machine-identifying strings enter the docs, and isolating `E-04`'s `python3 -c` probe inside `tempfile.TemporaryDirectory()` with `PYTHONPATH=src` prevents writing stray run directories into the repository checkout (`PR-002`).

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync).
- Found: non-existent table citations in `E-01`/`E-03` (`PR-001`); probe isolation, `aw sanitize --agent` schema mismatch, `-p no:randomly`, and skip/count-rederivation gaps (`PR-002`); bundle redaction wording, `register_seed` whitespace-stripping / empty `register_metadata()` details, `docs/functional_spec.md#5.2` sync, heading backtick consistency, and missing no-em/en-dash reminders in `E-02`/`E-03` (`PR-003`). Confirmed `## Spec / documentation sync` is truthful.

### Step R5

- Checked: all eight reviewer personas (`QA/QC`, `Testing and regression`, `UI/UX`, `Architect`, `Software engineer`, `Power user`, `Novice`, `Stakeholder`) per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`.
- Findings surfaced across personas: QA/QC and Software Engineer caught the non-existent table in `docs/api.md` and wrong section number (`21` vs `16`) in `docs/architecture.md` (`PR-001`), plus the unisolated `python3 -c` probe and wrong `aw sanitize --agent` result key (`PR-002`); Testing and Regression caught `-p no:randomly`, missing zero-skipped guard, and missing count re-derivation (`PR-002`); Power User and Novice caught the `docs/functional_spec.md#5.2` mismatch, inaccurate bundle-redaction phrasing, missing `## Threading Model` entries, and unexpanded acronyms (`PR-003`, `PR-004`).

### Step R6

- Checked: decomposition and splitting against `IPD-Z603` (4 E-items, 6 `Scope-Paths`, 3 task groups, `- Size assessment: standard`).
- Assessed: `22giq-pif52` is already Order 04 of Set `reg-meta` (orchestrator `29fiy-wut15`) and stays within standard size limits (focused reference-doc sync paired with code verification). No split is needed or recommended.

### Step R7

- Checked: Set `reg-meta` orchestrator `29fiy-wut15`, reviewed prerequisites `77xan-pok23`, `58dix-fam85`, `93wog-yof21`, and downstream child `46sax-nus49`, plus approved overlapping plans across Sets `a1130-docs`, `a1130-bugs`, `sched-recon`, `win-tree`, and `38haw-sed13`.
- Verified: `- Scope-Paths:` (6 files) are strictly disjoint from `77xan-pok23`, `58dix-fam85`, `93wog-yof21`, and `46sax-nus49` and match `29fiy-wut15`'s union; `- Item-Dependencies: executed:77xan-pok23, executed:58dix-fam85, executed:93wog-yof21` matches `29fiy-wut15` row 04; `46sax-nus49` depends on `executed:22giq-pif52`; `## Goal` and `E-01`..`E-03` now match every behavioral detail finalized during reviews of `77xan-pok23`, `58dix-fam85`, and `93wog-yof21` (`PR-003`); cross-Set overlaps are documented in `## Project conventions discovered (Step 0)` (`PR-004`).

### Step S5

- Checked: `## Open questions` (`- none.`), `## Deferred / out of scope` (one item, `Carrier-Declined` per backlog `36joq-vun20`), and findings `PR-001`..`PR-004` (all Low Remediation Risk and fixed in place). Zero open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r1-references.md` / `r2-executability.md` | `.aw/records/plans/pending/20261130-reg-meta-04-22giq-pif52-document-register-metadata-and-register-seed-in-the-referenc.ipd.md:47,67,133` (`E-01`, `E-03`, `V-01`) vs `docs/api.md:637-681`, `docs/architecture.md:249-276,325-374` | Two broken table/section citations: `E-01` instructed adding rows to a non-existent `register_output()` \| `Convenience wrapper` table in `docs/api.md` (which only has `## API Summary` and `## Threading Model`), and `E-03` instructed adding rows to a "module-level function table" in `docs/architecture.md` section `21` (which is a bulleted component list; the module-level function table with `register_output()` actually lives in `docs/architecture.md` section `16`, `## 16. Public API`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01` and `V-01` to target `docs/api.md#API Summary` and `docs/api.md#Threading Model`, and corrected `E-03` and `V-03` to target `docs/architecture.md#16. Public API` (recommendation strength: `very strong`). |
| PR-002 | HIGH | IN-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing / `r5-personas.md` | `.aw/records/plans/pending/20261130-reg-meta-04-22giq-pif52-document-register-metadata-and-register-seed-in-the-referenc.ipd.md:77,116-118,148` (`E-04`, `## Required tests`, `V-04`) vs `tests/conftest.py:10-12`, `.github/workflows/ci.yml:45-48`, `aw sanitize --agent` output | Four verification defects: (1) `E-04`'s `python3 -c` run omitted `PYTHONPATH=src` and `tempfile.TemporaryDirectory()` for `output_dir`, risking an outside-checkout import and a stray `runs/` directory in the worktree; (2) `V-04` demanded `status: pass` from `aw sanitize --agent`, which actually emits `"outcome":"clean"`, `"exit":0`, `"findings":0`; (3) required tests 1 and 2 used `-p no:randomly` instead of `--no-cov -p randomly`; (4) `V-03`/`V-04` omitted zero-skipped and execution-time count re-derivation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Isolated `E-04`'s `python3 -c` probe with `PYTHONPATH=src` and `tempfile.TemporaryDirectory()`, updated `V-04` to require `"outcome":"clean"`, `"exit":0`, `"findings":0`, switched pytest commands to `--no-cov -p randomly`, and required zero skipped and execution-time count re-derivation in `V-03`/`V-04` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `r4-engineering.md` Spec and doc sync / `r7-cross-plan.md` | `.aw/records/plans/pending/20261130-reg-meta-04-22giq-pif52-document-register-metadata-and-register-seed-in-the-referenc.ipd.md:30,34,45,56-59,65-68` (`## Goal`, `E-01`..`E-03`) vs `docs/functional_spec.md:230-235`, `docs/manifest.md:732`, reviewed `77xan-pok23` and `93wog-yof21` | Four documentation-accuracy gaps: `## Goal` inaccurately described `pubrun bundle` as treating `determinism` like free-form user data; `## Goal`/`E-01` omitted `register_seed` name stripping, empty `register_metadata()` no-op, and `pubrun.annotate(seed=...)` alternative; `E-02` omitted updating `docs/functional_spec.md#5.2` (`Determinism` row); and `E-02`/`E-03` lacked no-em/en-dash reminders and backticked heading alignment with `docs/manifest.md:732`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Aligned `## Goal`, `E-01`, and `E-02` with reviewed `77xan-pok23`/`93wog-yof21`, added the `docs/functional_spec.md#5.2` update, matched `docs/api.md` and `docs/manifest.md` backticked heading styles, and added no-em/en-dash reminders to `E-02` and `E-03` (recommendation strength: `strong`). |
| PR-004 | LOW | IN-SCOPE | `r1-references.md` / `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `r7-cross-plan.md` / `s7-finalize.md` | `.aw/records/plans/pending/20261130-reg-meta-04-22giq-pif52-document-register-metadata-and-register-seed-in-the-referenc.ipd.md:5-6,19,29,68,77,88-89,162` vs `tests/test_cli.py:2052,2145` | Five citation, proofreading, cross-Set, and contract issues: `E-03` and `## Project conventions` omitted enclosing class `TestCliErgonomicsAndCompat2ge0ea`; `E-04` used parenthetical symbol citations; line 19 carried legacy `.agents/workflows/` boilerplate and `API`/`JSON`/`CLI` were unexpanded on first prose use; `## Project conventions` omitted approved cross-Set overlaps (`a1130-bugs`, `sched-recon`, `win-tree`, `38haw-sed13`); and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Qualified `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active`, standardized all symbol citations to `path::Symbol`, cleaned line 21, expanded acronyms on first prose use, updated the cross-Set overlap note, and added `Never hand-roll git mv to executed/.` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (no `Convenience wrapper` in `docs/api.md`, no `section 21` in `docs/architecture.md`, no bare `python3 -c` / `start()`, no `status: pass` for `aw sanitize --agent`, no `-p no:randomly`, no legacy `.agents/workflows/` boilerplate) and zero new questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
