---
subject: 36xof-zep41
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/36xof-zep41.jsonl; use aw show 36xof-zep41; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 36xof-zep41

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261201-migratetodotod-01-36xof-zep41-migrate-actionable-todo-md-items-to-backlog.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: `## Goal` referred to `26miz-xuf90` as an "open backlog item" even though `26miz-xuf90` is now `- Status: graduated` under `.aw/records/backlog/graduated/`; Markdown section references used prose phrasing instead of `path#Heading text`; `E-04` and `V-04` omitted the backticks present in `TODO.md`'s exact preserved subsection headings; `## Project conventions discovered (Step 0)` omitted `46sax-nus49`'s file path; `F-01` cited commit `79ce0da` without its subject (`PR-003`); and the Mermaid entity-relationship diagram omitted `docs/api.md` (`DOCS_API_MD`), which also links to `../TODO.md#removed-from-roadmap` (`PR-001`). Requirement 12 (diagrams) is otherwise satisfied: the plan governs seven related entities/records and includes a Mermaid `erDiagram` consistent with the normative prose.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` | Called `26miz-xuf90` "open backlog item `26miz-xuf90`" without path | Called `26miz-xuf90` "graduated backlog item `26miz-xuf90`" with its `.aw/records/backlog/graduated/` path | Match current backlog status on disk (`PR-003`) |
| `E-01` (verification step 2(b)) | Omitted the yank-over-delete rationale from `TODO.md` | Preserved "so new installs resolve to `1.4.0` or newer while existing pinned installs keep working" | Prevent losing context when `TODO.md` is pruned (`PR-002`) |
| `E-04`, `## Project conventions discovered`, `F-04`, Mermaid `erDiagram`, `## Scope check`, `## Required tests / validation` #4, `## Spec / documentation sync`, `V-05` | Cited and checked only `docs/architecture.md` for `../TODO.md#removed-from-roadmap`; used prose heading references; omitted horizontal-rule retention detail and exact backticks on preserved `TODO.md` headings | Added `docs/api.md#pubrun.register_seed(value, name="seed")` across prose, `DOCS_API_MD` in the Mermaid `erDiagram`, and `api_link_present` in the validation script and `V-05`; standardized `path#Heading text` citations; preserved single `---` rule under the opening sentence and exact backticked heading text in `E-04`/`V-04` | Cover both in-repo `#removed-from-roadmap` links, preserve formatting, and follow `p-proofread.md` Section 11.1 (`PR-001`, `PR-002`, `PR-003`) |
| `## Project conventions discovered`, `## Deferred / out of scope (with reason)` | Cited `46sax-nus49` without path or discharged-carrier guidance; `F-01` cited `79ce0da` without subject | Cited `46sax-nus49`'s pending path and noted replacing `- Carrier: 46sax-nus49` with `- Carrier-Evidence: <executed path>` if `46sax-nus49` executes first; added `79ce0da`'s commit subject in `F-01` | Prevent pre-transition refusal if approved plan `46sax-nus49` executes before `36xof-zep41`, and improve citation precision (`PR-002`, `PR-003`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261201-migratetodotod-01-36xof-zep41-migrate-actionable-todo-md-items-to-backlog.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:` (4 paths, no `.spec.md`), graduated backlog item `26miz-xuf90`, `TODO.md`, `docs/architecture.md`, `docs/api.md`, and pending plan `46sax-nus49`.
1. No. Creates three tracked backlog records under `.aw/records/backlog/` and prunes `TODO.md` while preserving `## Removed from Roadmap` (`#removed-from-roadmap`) and both preserved subsections verbatim; changes no spec, CLI option, API, schema, or public contract.
2. No. Modifies zero Python source files and zero tooling/security/isolation modules.
3. No. Contains 5 execution items across 3 task groups and 4 `- Scope-Paths:` entries covering one bounded housekeeping concern (`Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists `TODO.md` and the three status-agnostic globs matching the three `aw backlog new` outputs.
5. Yes (bounded). Pruning `TODO.md` could lose maintainer checklist context, break the `#removed-from-roadmap` anchor linked from `docs/architecture.md` and `docs/api.md`, or clobber pending plan `46sax-nus49`'s edit to `Determinism Tracking`; all edits are tracked in git and reversible.

AW-TIER: standard

### Step R1

- Checked: `TODO.md` (lines 1-81), `.aw/records/backlog/graduated/20261201-migratetodotod-01-26miz-xuf90-migrate-actionable-todo-md-items-to-backlog.backlog.md`, `.aw/records/backlog/blocked/20261130-sched-recon-01-42pap-mup40-validate-pbs-lsf-and-sge-reconciliation-adapters-o.backlog.md`, `.aw/records/plans/pending/20261130-reg-meta-05-46sax-nus49-update-readme-changelog-and-roadmap-notes-and-validate-the-s.ipd.md`, `.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md`, `docs/architecture.md#22. Guiding Principles and Design Decisions` (line 390), `docs/api.md#pubrun.register_seed(value, name="seed")` (line 202), `src/pubrun/status.py::scan_runs` (lines 1579-1629) and `.pubrun.lock`/`manifest.json` reads, `.github/workflows/ci.yml` (line 119), `.aw/system/workflows/templates/plans-README.md`, `AGENTS.md#What needs attention (cross-tree view)`, `CHANGELOG.md` dash count (confirmed 11 lines containing `U+2013` or `U+2014`), user-facing docs dash count across `README.md`, `CONTRIBUTING.md`, and `docs/**/*.md` (confirmed 0 hits), commit `79ce0da` (`feat(citation): wire live Zenodo concept DOI (10.5281/zenodo.20801582)`), and `git grep -n "TODO\.md"` across the repository.
- Found: `docs/api.md:202` also links to `[Removed from Roadmap](../TODO.md#removed-from-roadmap)` and was omitted from the plan (`PR-001`); `26miz-xuf90` is now `graduated` rather than `open` (`PR-003`). Every other code symbol, file path, commit hash, dash count, and repository claim resolved accurately.

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), 1:1 E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), `- Scope-Paths:` (4 entries matching dry-run `aw backlog new` outputs for `E-01`..`E-03` plus `TODO.md`), `- Item-Dependencies: none`, dry-runs of all three `aw backlog new` commands (without `--apply`), live baseline outputs of `aw check backlog`, `aw attention --check`, `aw attention --type backlog --all`, `python3 scripts/sanitize_paths.py --check --all`, and `aw sanitize --agent`, runtime-demonstration reachability (all V-items check files, diffs, and validation command outputs, reachable by construction), and S7 execution contract (all 5 clauses present and compliant with the 2026-09-01 scope-fence ruling and conditional finalize ownership).
- Found: `E-01` dropped `TODO.md`'s yank-over-delete rationale, `E-04` left retention of the single opening `---` rule implicit, and `## Deferred / out of scope` did not warn about replacing `- Carrier: 46sax-nus49` with `- Carrier-Evidence:` if `46sax-nus49` reaches `executed/` first (`PR-002`); `## Required tests / validation` #4 and `V-05` checked only `docs/architecture.md` and omitted `docs/api.md` (`PR-001`). All fixed in place.

### Step R3

- Checked: security and privacy (full form) across `E-01`..`E-05`: the plan modifies only `TODO.md` and three newly created backlog records under `.aw/records/backlog/`, introduces no secrets, credentials, outbound calls, or trust-boundary changes, performs no live PyPI or Zenodo operations, and requires both `python3 scripts/sanitize_paths.py --check --all` and `aw sanitize --agent` (`findings: 0`) in `E-05`/`V-05`.
- Verified: no security or privacy gaps; leak-hygiene verification is explicit and satisfiable.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and `## Spec / documentation sync`).
- Verified: all 5 E-items are single-concern, cohesive, and right-sized (4 `- Scope-Paths:`, 5 E-items, within `IPD-Z603` guidance); `E-01`..`E-03` reuse the canonical `aw backlog new` CLI rather than hand-crafting backlog files; `E-04` preserves `## Removed from Roadmap` verbatim on disk so concurrent/sibling `46sax-nus49` edits to `Determinism Tracking` survive regardless of execution order; after `PR-001`, `## Spec / documentation sync` truthfully covers both `docs/architecture.md` and `docs/api.md`.

### Step S5

- Checked: `## Open questions` (`OQ-01` and `OQ-02`, both `- Blocking: no`, `- Status: resolved`, `- Owner: plan author`), `## Deferred / out of scope (with reason)` (3 valid `- Carrier-Declined:` entries and 1 live `- Carrier: 46sax-nus49`), and findings `PR-001`..`PR-003` (all Low Remediation Risk and fixed in place). Recorded self-resolved decisions `D-1` and `D-2` in `### Decisions` below; both are reversible (`Reversible: yes`). Zero open or blocking questions remain.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Should `E-01` file a `blocked` backlog record for the four PyPI yank and Zenodo DOI verification steps when the repository contains no completion record (`OQ-01`)? | File the `blocked` (`--gate-kind external`) backlog record in `E-01` so the checklist is tracked in `aw attention` until the maintainer confirms completion via `aw backlog set done <id6>` | Skip filing `E-01` by assuming completion without evidence, or halt migration behind a blocking question | `.aw/records/backlog/graduated/20261201-migratetodotod-01-26miz-xuf90-migrate-actionable-todo-md-items-to-backlog.backlog.md:21,29` (requires filing the backlog record unless the maintainer confirms completion) and `TODO.md:9-25` | yes |
| D-2 | Which backlog statuses should the three migrated records use (`OQ-02`)? | Use `blocked` (`--gate-kind external`) for the manual PyPI/Zenodo verification checklist (`E-01`) and `parked` for both `Deferred ideas` items (`E-02`, `E-03`) | File all three as `open` (risking unattended backlog graduation of manual external checks or benchmark-gated deferred ideas) | `AGENTS.md#What needs attention (cross-tree view)` (`parked` for uncommitted deferred maybes), `.aw/records/backlog/blocked/20261130-sched-recon-01-42pap-mup40-validate-pbs-lsf-and-sge-reconciliation-adapters-o.backlog.md:2,8-9` (`blocked` with `--gate-kind external` for external maintainer checks), and `TODO.md:35,44-45` | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | `r1-references.md` / `r4-engineering.md` Spec & documentation sync / E Testing | `.aw/records/plans/pending/20261201-migratetodotod-01-36xof-zep41-migrate-actionable-todo-md-items-to-backlog.ipd.md:112,132,144,146-156,180,189-213,222,265` vs `docs/api.md#pubrun.register_seed(value, name="seed"):202` | The plan claimed only `docs/architecture.md#22. Guiding Principles and Design Decisions` links to `../TODO.md#removed-from-roadmap`, omitting `docs/api.md#pubrun.register_seed(value, name="seed")` (`docs/api.md:202`), which also links to `[Removed from Roadmap](../TODO.md#removed-from-roadmap)`. As a result, the Mermaid diagram, `## Spec / documentation sync`, `## Scope check`, `E-04`, and the `E-05`/`V-05` verification script failed to track and check the `docs/api.md` link. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `docs/api.md#pubrun.register_seed(value, name="seed")` to `E-04`, `## Project conventions discovered (Step 0)`, `F-04`, the Mermaid `erDiagram` (`DOCS_API_MD`), `## Scope check`, `## Spec / documentation sync`, the `## Required tests / validation` #4 Python script (`api_link_present`), and `V-05` (recommendation strength: `very strong`). |
| PR-002 | LOW | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` A Correctness & Data Integrity | `.aw/records/plans/pending/20261201-migratetodotod-01-36xof-zep41-migrate-actionable-todo-md-items-to-backlog.ipd.md:54-55,109-112,174-175` vs `TODO.md:5,15-16,27,47`, `.aw/system/workflows/templates/plans-README.md#Discharged carriers and the Carrier-Evidence remedy:78-84` | Three small executability and data-preservation gaps: (1) `E-01` omitted `TODO.md`'s yank-over-delete rationale ("so new installs resolve to `1.4.0` (or newer) while existing pinned installs keep working"); (2) `E-04` removed the trailing `---` horizontal rules of the pruned sections without explicitly preserving the single opening `---` rule above `## Removed from Roadmap`; (3) `## Deferred / out of scope` cited `- Carrier: 46sax-nus49` (currently `pending`/`approved`) without noting the `plans-README.md` rule to switch to `- Carrier-Evidence: <executed path>` if `46sax-nus49` reaches `executed/` before `36xof-zep41` finalizes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added the yank-over-delete rationale to `E-01`, clarified keeping the single `---` rule below the opening sentence in `E-04`, and documented the `46sax-nus49` discharged-carrier switch in `## Project conventions discovered (Step 0)` and `## Deferred / out of scope (with reason)` (recommendation strength: `strong`). |
| PR-003 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 7, 11 / `r1-references.md` | `.aw/records/plans/pending/20261201-migratetodotod-01-36xof-zep41-migrate-actionable-todo-md-items-to-backlog.ipd.md:29,112,128,131-133,141,144,222,260` vs `.aw/records/backlog/graduated/20261201-migratetodotod-01-26miz-xuf90-migrate-actionable-todo-md-items-to-backlog.backlog.md:2`, `TODO.md:51,70` | Minor factual drift and citation-format polish: (1) `## Goal` called `26miz-xuf90` "open backlog item `26miz-xuf90`" even though `26miz-xuf90` is now `- Status: graduated` in `.aw/records/backlog/graduated/`; (2) Markdown heading references used prose phrasing instead of `path#Heading text`; (3) `E-04` and `V-04` omitted the backticks in `TODO.md`'s exact preserved headings; (4) `## Project conventions discovered` omitted `46sax-nus49`'s path and `F-01` omitted commit `79ce0da`'s subject. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `## Goal` to cite graduated backlog item `26miz-xuf90` with its `graduated/` path, standardized `path#Heading text` citations, matched exact backticked heading text in `E-04` and `V-04`, added `46sax-nus49`'s pending path in `## Project conventions discovered`, and added `79ce0da`'s commit subject in `F-01` (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (`docs/api.md` tracked and verified alongside `docs/architecture.md`, `26miz-xuf90` status updated to `graduated`, yank-over-delete rationale preserved, single opening `---` rule clarified, `46sax-nus49` discharged-carrier note added, exact backticked headings and `path#Heading text` citations aligned) and zero new open questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
