---
subject: 69tuy-don51
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/69tuy-don51.jsonl; use aw show 69tuy-don51; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 69tuy-don51

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-win-tree-03-69tuy-don51-document-windows-process-tree-rss-and-cpu-sampling.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 19 carried legacy `.agents/workflows/` fallback boilerplate; `RSS`, `CPU`, and `CI` were unexpanded on first prose use; `tests/test_cli.py::test_default_toml_comments_accuracy_and_gpu_clock_active` omitted its enclosing class `TestCliErgonomicsAndCompat2ge0ea` (lines 65, 68, 85); `E-04` used bare `ResourceWatcher._poll_tree_rss` / `_poll_tree_cpu` without `src/pubrun/capture/resources.py::`; `E-02` used prose section references instead of `path#Heading text`; `## Deferred` omitted backlog `36sek-roj63`'s path; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/` (`PR-004`). No Mermaid diagram is needed because the platform support table in `## Goal` directly summarizes a linear documentation sync across eight files (Req 12).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 19 (now line 21) | Included legacy `.agents/workflows/` fallback parenthetical | Clean technical-writing standard pointer | Remove unnecessary boilerplate (`PR-004`) |
| `## Goal`, `E-02`, `E-03`, `E-04`, `## Project conventions`, `## Deferred`, `## Required tests / validation` | Unexpanded `RSS`, `CPU`, `CI`; missing `TestCliErgonomicsAndCompat2ge0ea` class on `test_default_toml_comments_accuracy_and_gpu_clock_active`; bare `ResourceWatcher` method refs; prose section refs; unlinked `36sek-roj63` path | Expanded acronyms on first prose use; standardized `path::Class.method`, `path::Symbol`, and `path#Heading text` citations; cited `36sek-roj63` path | `p-proofread.md` Section 11.1 and technical writing Reqs 1 and 11 (`PR-004`) |
| `E-02`, `E-04`, `## Required tests / validation`, `V-03`, `V-04` | Omitted em/en-dash rule in `E-02` and verification in `E-04`/`V-04`; `E-04` grep omitted `on linux only`; Required test 3 and `V-04` omitted `python3 -m mypy --python-version 3.10` and used bare `mypy`; `V-03` did not name pinned `default.toml` comment behavior | Added em/en-dash prohibition to `E-02` and cross-platform diff check to `E-04`/`V-04`; added `on linux only` to `E-04` grep; updated Required test 3 and `V-04` to `python3 -m mypy --python-version 3.10` plus three platforms; named pinned behavior in `V-03` | Matches CI `typecheck`, `AGENTS.md` dash rule, and `r2-executability.md` (`PR-002`) |
| `V-04` | Demanded `aw sanitize --agent` `result` record `"with status pass"` | Demanded `"outcome":"clean"`, `"findings":0`, and `"exit":0` | `aw sanitize --agent` emits `aw.agent/v1` `"outcome":"clean"`, not `"status":"pass"` (`PR-001`) |
| `OQ-01` | Recorded `- Owner: maintainer` on author-resolved question | Changed `- Owner:` to `plan author` and recorded reversible decision `D-1` in `### Decisions` | `s5-questions.md` item 5 owner attestation rule (`PR-003`) |
| `## Approval and execution gate` (clause 5) | Did not explicitly forbid hand-rolled `git mv` | Added explicit `Never hand-roll git mv to executed/.` | Plan Review S7 execution contract (`PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-win-tree-03-69tuy-don51-document-windows-process-tree-rss-and-cpu-sampling.ipd.md` front matter, `E-01`..`E-04`, `- Scope-Paths:` (8 paths), Set `win-tree` orchestrator `92kot-zeq60`, dependencies `32weg-ved34` and `21civ-ton46`, and backlog item `36sek-roj63`.
1. No. Updates user documentation, the shipped `src/pubrun/resources/default.toml` comment (no key or value changed), and `CHANGELOG.md`; changes no runtime behavior, API signature, schema, or contract.
2. No. Touches no code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. No. Contains 4 E-items across 3 task groups and 8 `- Scope-Paths:` (`Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists all eight modified files (`README.md`, `docs/configuration.md`, `docs/functional_spec.md`, `docs/manifest.md`, `docs/cli.md`, `docs/architecture.md`, `src/pubrun/resources/default.toml`, `CHANGELOG.md`).
5. Yes (bounded). An accidental key/value edit or forbidden comment text in `src/pubrun/resources/default.toml` could break default config or `test_default_toml_comments_accuracy_and_gpu_clock_active`, and inaccurate platform claims could mislead Windows/macOS users; all edits are local and reversible.

AW-TIER: standard

### Step R1

- Checked: `README.md` (Windows support note lines 204-205, live process inspection lines 455-462), `docs/configuration.md` (`[capture.resources]` lines 218-245), `docs/functional_spec.md` (`16.2 Configuration`..`16.4 Output` lines 917-949), `docs/manifest.md` (`resources` table lines 464-486), `docs/cli.md` (`pubrun res` lines 933-953), `docs/architecture.md` (`21. System Components` `Resource Tree Walker` line 338), `src/pubrun/resources/default.toml` (`[capture.resources]` lines 336-373), `CHANGELOG.md` (`## [Unreleased]` / `### Added` lines 9-18), `tests/test_cli.py` (`TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active` lines 2052, 2145-2160), `.github/workflows/ci.yml` (`typecheck` job lines 245-268), backlog item `36sek-roj63`, Set `win-tree` orchestrator `92kot-zeq60`, and hardened prerequisites `32weg-ved34` and `21civ-ton46`. Also ran the `E-04` stale-statement grep (confirmed 9 exact pre-execution matches), a broader search across `README.md`, `docs/`, and `default.toml` for `linux-only` / `on linux only` / `tree` / `windows`, and `aw sanitize --agent`.
- Found: `aw sanitize --agent` emits `{"schema":"aw.agent/v1","kind":"result","cmd":"check-local-leaks","outcome":"clean","exit":0,"verified":true,"complete":true,"checked":1392,"findings":0,"evidence":["leak-scan"],"next":null}` rather than `"status":"pass"` (`PR-001`); `on linux only` matches the two stale tree-CPU clauses in `docs/configuration.md:223` and `docs/functional_spec.md:925` (`PR-002`); `test_default_toml_comments_accuracy_and_gpu_clock_active` is a method on `TestCliErgonomicsAndCompat2ge0ea` (`PR-004`). Every other target document line and quoted phrase matches verbatim, and no other user-facing doc carries stale Windows tree-scope claims.

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), 1:1 E/V bijection (`E-01`..`E-04` <-> `V-01`..`V-04`, `Highest E allocated: 04`), `- Scope-Paths:` (8 paths), `- Item-Dependencies: executed:21civ-ton46`, evidence feasibility (`aw sanitize --agent` schema), runtime-demonstration reachability (all V-items verify diffs, greps, pytest, mypy, and sanitizer outputs, reachable by construction), CI `typecheck` parity, and S7 execution contract.
- Found: `V-04` demanded a nonexistent `"status":"pass"` field on `aw sanitize --agent` (`PR-001`), Required test 3 and `V-04` omitted `python3 -m mypy --python-version 3.10`, `E-04` omitted `on linux only` and an em/en-dash check, `V-03` did not name the pinned `default.toml` comment behavior (`PR-002`), and gate clause 5 omitted `Never hand-roll git mv to executed/.` (`PR-004`). All fixed in place.

### Step R3

- Checked: security, privacy, and documentation integrity across `E-01`..`E-04` (full form): plan modifies only documentation, the `scope` comment in `src/pubrun/resources/default.toml` (explicitly forbidding key/value edits), and `CHANGELOG.md`, and runs `aw sanitize --agent` to confirm zero local/machine leaks across the repository.
- Verified: no runtime security boundary or config default is altered, and `README.md` retains all remaining Windows platform limits accurately.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync) plus cross-plan alignment with orchestrator `92kot-zeq60` and hardened siblings `32weg-ved34` and `21civ-ton46`.
- Verified: all 4 E-items are cohesive and right-sized (8 work Scope-Paths, 4 E-items, within `IPD-Z603` guidance); platform support claims in `## Goal`, `E-01`..`E-03` match `32weg-ved34` (`_sample_tree_windows`, `CreateToolhelp32Snapshot`, `WorkingSetSize`, `GetProcessTimes`, creation-time guard) and `21civ-ton46` (`ResourceWatcher._poll_tree_rss`, `_poll_tree_cpu`, `win32` branches, `pubrun.start()` and `pubrun exec`, macOS tree RSS only); `## Spec / documentation sync` is accurate.

### Step S5

- Checked: `## Open questions` (`OQ-01`), `## Deferred / out of scope (with reason)` (carries valid `- Carrier-Declined:`), and findings `PR-001`..`PR-004` (all Low Remediation Risk and fixed in place). Changed `OQ-01` `- Owner: maintainer` to `- Owner: plan author` (`PR-003`) and recorded reversible decision `D-1` in `### Decisions` below. Zero blocking open questions remain.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Can `69tuy-don51` update documentation for Windows process-tree RSS and CPU before the maintainer pushes and runs Windows CI (`OQ-01`)? | Update the documentation after `21civ-ton46` lands and record Windows CI matrix confirmation as outstanding in `V-04` until the maintainer pushes | Delay documentation changes until after a separate push and Windows CI run | `AGENTS.md#Matrix-validation discipline` (executor never pushes; maintainer confirms 3-OS CI matrix before release) and Set `win-tree` orchestrator `92kot-zeq60` `OQ-01` / sibling `21civ-ton46` `D-1` | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | `r2-executability.md` evidence feasibility | `.aw/records/plans/pending/20261130-win-tree-03-69tuy-don51-document-windows-process-tree-rss-and-cpu-sampling.ipd.md:153` (`V-04`) vs `aw sanitize --agent` (`aw.agent/v1` JSON output) | `V-04` demanded pasting the `result` record of `aw sanitize --agent` `"with status pass"`. In reality, `aw sanitize --agent` emits `{"schema":"aw.agent/v1","kind":"result","cmd":"check-local-leaks","outcome":"clean","exit":0,"verified":true,"complete":true,"checked":1392,"findings":0,"evidence":["leak-scan"],"next":null}` with no `status` field and no `"pass"` value. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `V-04` to require the `aw sanitize --agent` `result` record showing `"outcome":"clean"`, `"findings":0`, and `"exit":0` (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing & CI Parity | `.aw/records/plans/pending/20261130-win-tree-03-69tuy-don51-document-windows-process-tree-rss-and-cpu-sampling.ipd.md:51-60,74,116,148,153` (`E-02`, `E-04`, `## Required tests / validation`, `V-03`, `V-04`) vs `.github/workflows/ci.yml:257-264`, `docs/configuration.md:223`, `docs/functional_spec.md:925`, `AGENTS.md` | Four validation gaps: (1) Required test 3 and `V-04` omitted `python3 -m mypy --python-version 3.10` (enforced by CI `typecheck` and aligned with `32weg-ved34` and `21civ-ton46`) and used bare `mypy`; (2) `E-04`'s stale-statement grep omitted `on linux only`, which catches the stale tree-CPU clauses in `docs/configuration.md:223` and `docs/functional_spec.md:925`; (3) `E-02` omitted the user-facing em/en-dash rule and `E-04`/`V-04` did not verify changed lines for em/en dashes; (4) `V-03` cited required test 1 without naming the pinned behavior. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `python3 -m mypy --python-version 3.10` and `python3 -m mypy --platform "$p"` to Required test 3 and `V-04`; added `on linux only` to `E-04`'s stale-statement grep; added the em/en-dash rule to `E-02` and a cross-platform `python3 -c` changed-line check to `E-04`/`V-04`; and named the pinned `pubrun show default config` comment behavior alongside the non-binding test pointer in `V-03` (recommendation strength: `very strong`). |
| PR-003 | LOW | IN-SCOPE | `s5-questions.md` owner attestation rule | `.aw/records/plans/pending/20261130-win-tree-03-69tuy-don51-document-windows-process-tree-rss-and-cpu-sampling.ipd.md:126-131` (`OQ-01`) vs `.aw/system/workflows/plan-review/steps/s5-questions.md:21` | `OQ-01` recorded `- Owner: maintainer` even though it was resolved by the plan author during unattended graduation rather than answered by a human maintainer (matching sibling `21civ-ton46` `PR-004`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Changed `- Owner: maintainer` to `- Owner: plan author` on `OQ-01` and recorded reversible decision `D-1` in `### Decisions` above (recommendation strength: `strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-win-tree-03-69tuy-don51-document-windows-process-tree-rss-and-cpu-sampling.ipd.md:19,27-35,52-57,65,68,75,85,104,118,167` vs `tests/test_cli.py:2052,2145` | Line 19 carried legacy `.agents/workflows/` fallback boilerplate; `RSS`, `CPU`, and `CI` were unexpanded on first prose use; `tests/test_cli.py::test_default_toml_comments_accuracy_and_gpu_clock_active` omitted its enclosing class `TestCliErgonomicsAndCompat2ge0ea`; `E-04` used bare `ResourceWatcher` method names, `E-02` used prose section names, and `## Deferred` omitted `36sek-roj63`'s path; gate clause 5 omitted `Never hand-roll git mv to executed/.`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 19, expanded `RSS`, `CPU`, and `CI` on first prose use, standardized `path::Class.method`, `path::Symbol`, and `path#Heading text` citations, cited `36sek-roj63`'s path, and added `Never hand-roll git mv to executed/.` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan (lines 1-172) and confirmed zero stale wording (no `"status pass"` demand, `mypy --python-version 3.10` and `on linux only` grep present, cross-platform em/en-dash check added, `OQ-01` owner corrected, acronyms expanded, boilerplate removed) and zero new open questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
