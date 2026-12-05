---
subject: 16woj-haw70
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/16woj-haw70.jsonl; use aw show 16woj-haw70; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 16woj-haw70

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-docs-07-16woj-haw70-fix-changelog-link-targets-and-stale-release-entries.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 18 carried legacy `.agents/workflows/` fallback parenthetical boilerplate; line 154 contained two em dashes triggering `IPD-C802` advisories; line 76 recommended dotted `module.function` instead of `path::Symbol`; and acronyms (`CI`, `URL`, `PEP`) were unexpanded at first prose use (`PR-002`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 18 (now line 20) and Validation boilerplate (now line 158) | Legacy `.agents/workflows/` parenthetical and two em dashes (`IPD-C802`) | Clean technical-writing standard pointer and commas matching `51wep-ros36` | Remove legacy boilerplate and clear `IPD-C802` advisories (`PR-002`) |
| `E-01`..`E-04`, `## Project conventions discovered`, `## Findings` | Dotted `module.function` guidance; unexpanded `URL`, `CI`, `PEP`; informal section references | Canonical `path#Heading text` / `` `path` "text" `` citations; expanded `URL`, `CI`, and `PEP` on first prose use | `p-proofread.md` Section 11.1 and technical writing Reqs 1, 7, 11 (`PR-002`) |
| `E-03`, `## Findings`, `## Required tests / validation`, `V-03` | Omitted `packaging` job Windows matrix and wheel `pubrun bench` gate from CI list; `V-03` grep omitted `test_compatibility.py`, `plot.py`, `windows-latest`/`TestWheelNonCheckoutBench`, and `pyproject.toml` `hatch_build.py`; released-section check used bash `<(...)` without noting `bash` | Added `packaging` Windows/wheel-bench CI gate to `E-03`, expanded `V-03` diff checks to cover every listed `.github/workflows/ci.yml` and `pyproject.toml` change, and tagged the released-section diff block as `bash` | Make `E-03` complete against `git diff v1.4.0` and ensure `V-03` verifies every item (`PR-001`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-a1130-docs-07-16woj-haw70-fix-changelog-link-targets-and-stale-release-entries.ipd.md` front matter, `E-01`..`E-04`, `- Scope-Paths:` (1 path: `CHANGELOG.md`), and Set `a1130-docs` orchestrator `63giz-fub32`.
1. No. Updates `CHANGELOG.md` only (preamble, `[Unreleased]`, and link reference definitions above the footer); no runtime behavior, API, schema, CLI, spec, or released-section text changes, and no git tags are created.
2. No. Touches only `CHANGELOG.md` and modifies zero code.
3. No. Contains 4 E-items in 1 task group touching 1 file (`CHANGELOG.md`).
4. Yes. `- Scope-Paths:` lists `CHANGELOG.md`.
5. No. A mistake in `CHANGELOG.md` loses no data, breaks no code or tests (no test or script reads `CHANGELOG.md`), and is trivial to undo; the released-section diff check and link-definition check guard against modifying released entries or referencing missing tags.

AW-TIER: simple

### Step Q

- Checked: `CHANGELOG.md` (lines 1-152, headings lines 9-494, footer), `git tag --sort=-v:refname` (13 tags `v0.2.0` through `v1.4.0`; `0.1.1` and `0.1.0` untagged), `git ls-tree --name-only v1.4.0 src/pubrun/ | grep -c _bench` (`0`), `git diff v1.4.0 -- .github/workflows/ci.yml` and `pyproject.toml:125-132`, `grep -rn "CHANGELOG\.md" tests/ scripts/ .github/scripts/` (exit 1), baseline released-section diff check (`exit=0`), and `aw ipd lint --phase author --agent` (clean, exit 0, 2 info-only `IPD-C802` advisories).
- Risk assessment: Only two risks exist in editing `CHANGELOG.md`: (1) accidentally rewriting a released section (`## [1.4.0]` or older) or altering headings/anchors, which the released-section diff check and heading check prevent; and (2) referencing non-existent git tags (`v0.1.0`/`v0.1.1`) or omitting newly added CI gates in `[Unreleased]`, which the link-definition check and `V-03` CI diff checks guard against. Found minor omission of the `packaging` job Windows/wheel-bench CI gate in `E-03` and incomplete `V-03` diff greps (`PR-001`).

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (carries valid `- Carrier-Declined:` matching orchestrator `63giz-fub32`), and findings `PR-001`..`PR-002` (both Low Remediation Risk and fixed in place). Zero open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | UNDER-SCOPE | `q-quick-risk.md` / `r2-executability.md` | `.aw/records/plans/pending/20261130-a1130-docs-07-16woj-haw70-fix-changelog-link-targets-and-stale-release-entries.ipd.md:54-62,127,166-168` (`E-03`, `V-03`) vs `.github/workflows/ci.yml:59-67,89-95,216-244`, `pyproject.toml:128` | `E-03` omitted the `packaging` job expansion to `windows-latest` and wheel `pubrun bench` verification (`TestWheelNonCheckoutBench`) added after `v1.4.0`; `V-03` diff grep did not cover `test_compatibility.py`, `plot.py`, `windows-latest`/`TestWheelNonCheckoutBench`, or `pyproject.toml`'s `hatch_build.py`; and the released-section check used bash process substitution `<(...)` inside a `sh` fence. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added the `packaging` Windows/wheel-bench gate to `E-03`, expanded `V-03`'s `git diff` commands to verify every listed `.github/workflows/ci.yml` and `pyproject.toml` change, and tagged the released-section diff block as `bash` (recommendation strength: `strong`). |
| PR-002 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 7, 11 | `.aw/records/plans/pending/20261130-a1130-docs-07-16woj-haw70-fix-changelog-link-targets-and-stale-release-entries.ipd.md:18,39,54,76,82-85,154` | Line 18 carried legacy `.agents/workflows/` parenthetical boilerplate; line 154 had two em dashes (`IPD-C802`); line 76 recommended dotted `module.function` instead of `path::Symbol`; and acronyms (`URL`, `CI`, `PEP`) were unexpanded at first prose use. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed legacy line 18 boilerplate, replaced line 154 em dashes with commas, updated line 76 and citations to canonical forms, and expanded `URL`, `CI`, and `PEP` on first prose use (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording and zero open questions. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
