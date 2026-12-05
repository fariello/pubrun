---
subject: 76qun-wor34
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/76qun-wor34.jsonl; use aw show 76qun-wor34; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 76qun-wor34

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-docs-08-76qun-wor34-fix-example-expected-outputs-and-benchmark-intake-docstring.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 18 carried legacy `.agents/workflows/` fallback parenthetical boilerplate; line 137 contained two em dashes triggering `IPD-C802` advisories; line 75 recommended dotted `module.function` instead of `path::Symbol`; and citations in `E-01`..`E-04`, `## Findings`, and `V-01` used bare symbols (`MARKDOWN_TEMPLATE`, `store_accepted`) or comma-separated path/symbol pairs instead of `path::Symbol` (`PR-002`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 18 (now line 20) and Validation boilerplate (now line 140) | Legacy `.agents/workflows/` parenthetical and two em dashes (`IPD-C802`) | Clean technical-writing standard pointer and commas matching `51wep-ros36` | Remove legacy boilerplate and clear `IPD-C802` advisories (`PR-002`) |
| `E-01`..`E-04`, `## Project conventions discovered`, `## Findings`, `V-01` | Dotted `module.function` guidance; bare symbols and comma-separated path/symbol citations | Canonical `path::Symbol`, `path#Heading text`, and `` `path` "text" `` citations (`generate_report`, `MARKDOWN_TEMPLATE`, `get_git`, `get_host`, `Run.__init__`, `get_invocation`, `store_accepted`) | `p-proofread.md` Section 11.1 and technical writing Reqs 7, 11 (`PR-002`) |
| `## Required tests / validation`, `V-01`, `V-03`, `V-04` | Methods probe relied on `$OLDPWD/src`; dash check used `<f>` placeholder; no heading check for `expected_methods.md`; `V-03`/`V-04` did not state pinned pytest behaviors or exact docstring line bounds | Captured `REPO="$PWD"` in the methods probe (verified live); replaced `<f>` with a concrete 4-file dash check; added heading check for `expected_methods.md`; stated exact docstring bounds and pinned pytest behaviors with execution-time re-derivation in `V-03`/`V-04` | Make validation portable, self-contained, and conformant with `r2-executability.md` (`PR-001`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-a1130-docs-08-76qun-wor34-fix-example-expected-outputs-and-benchmark-intake-docstring.ipd.md` front matter, `E-01`..`E-04`, `- Scope-Paths:` (4 paths: 2 example reference files plus 2 `.py` module docstrings), and Set `a1130-docs` orchestrator `63giz-fub32`.
1. No. Updates two example reference outputs and two module docstrings only; no runtime behavior, API, schema, CLI, or spec changes.
2. No. Touches no runtime code guarding private data, commits, worktree isolation, merges to main, or the sandbox (edits to `examples/07_file_capture.py` and `benchmarks/pull_submissions.py` are strictly inside their module docstrings, verified by docstring-only diff check and pytest).
3. No. Contains 4 E-items across 2 task groups touching 4 `Scope-Paths` (`Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists all 4 files.
5. Yes (bounded). An accidental non-docstring edit in `benchmarks/pull_submissions.py` or `examples/07_file_capture.py` could break benchmark intake validation or `examples/verify_all.py` CI checks, and invalid JSON in `manifest_excerpt.json` would break the example artifact.

AW-TIER: standard

### Step R1

- Checked: `examples/minimal-research-workflow/expected_methods.md` (lines 1-33), `examples/minimal-research-workflow/manifest_excerpt.json` (lines 1-77), `examples/07_file_capture.py` (lines 1-45), `benchmarks/pull_submissions.py` (lines 1-100, `store_accepted` lines 199-247, `aggregate_corpus` lines 250-260), `src/pubrun/report/templates.py` (`MARKDOWN_TEMPLATE` lines 17-28), `src/pubrun/report/methods.py` (`generate_report` lines 425-515), `src/pubrun/resources/default.toml` (`[capture.inputs]` `compute_md5 = false` line 301), `src/pubrun/capture/invocation.py` (`get_invocation` lines 390-420), `examples/minimal-research-workflow/README.md` (grep for `expected_methods`/`manifest_excerpt`), and orchestrator `63giz-fub32`.
- Verified: every claim in `E-01`..`E-04` matches shipped code and live `pubrun methods` output (`Recorded third-party dependencies include pubrun (v1.4.0), setuptools (v80.10.2).` and `[1] Fariello, G. (2026). pubrun: Low-friction execution provenance for Python research [Computer software]. https://github.com/fariello/pubrun. https://doi.org/10.5281/zenodo.20801582`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 2 info-only `IPD-C802` advisories on boilerplate line 137), 1:1 E/V bijection (`E-01`..`E-04` <-> `V-01`..`V-04`, `Highest E allocated: 04`), `- Scope-Paths:` (4 paths), `- Item-Dependencies: none`, runtime-demonstration reachability (`V-01` names `analysis.py`, `generate_report`, `MARKDOWN_TEMPLATE`, verified live), `pytest tests/test_example_minimal_research_workflow.py tests/test_examples_smoke.py tests/test_benchmark_intake_bugs.py --collect-only -q` (96 tests collected), and S7 execution contract (all 5 clauses present and compliant).
- Found: methods probe relied on `$OLDPWD/src`, dash check used `<f>` placeholder, `expected_methods.md` lacked a heading check enforcing E-01's heading invariant, and `V-03`/`V-04` did not state pinned pytest behaviors or exact docstring line bounds (`PR-001`).

### Step R3

- Checked: security and privacy across `E-01`..`E-04` (full form).
- Verified: `manifest_excerpt.json` retains `"REDACTED"` placeholders (no real hostnames, user paths, or credentials); `.py` edits are strictly docstring-only (guarded by diff check and `tests/test_benchmark_intake_bugs.py`); and `V-04` runs `python3 scripts/sanitize_paths.py --check --all`.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync) plus Set `a1130-docs` orchestrator `63giz-fub32` (zero file overlap across all eight children; `docs/manifest.md` is owned by `49qur-map17` and `manifest_excerpt.json` by `76qun-wor34`).
- Verified: all 4 E-items are right-sized, cohesive, and executable in focused passes without splitting; `timing` values in `manifest_excerpt.json` remain synchronized with `README.md`.

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (carries valid `- Carrier-Declined:` matching orchestrator `63giz-fub32`), and findings `PR-001`..`PR-002` (both Low Remediation Risk and fixed in place). Zero open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing | `.aw/records/plans/pending/20261130-a1130-docs-08-76qun-wor34-fix-example-expected-outputs-and-benchmark-intake-docstring.ipd.md:36,111-112,117-121,150,155` (`## Required tests / validation`, `V-01`, `V-03`, `V-04`) | Four validation gaps: (1) methods probe relied on `$OLDPWD/src` inside a subshell instead of capturing `REPO="$PWD"`; (2) dash check used a `<f>` placeholder instead of listing all four files; (3) no heading check enforced line 36's heading-preservation invariant for `expected_methods.md`; (4) `V-03`/`V-04` did not state exact docstring bounds or pinned pytest behaviors with execution-time re-derivation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated the methods probe to capture `REPO="$PWD"` (verified live), replaced `<f>` with a 4-file dash check, added a heading check for `expected_methods.md`, and stated exact docstring bounds and pinned pytest behaviors with execution-time re-derivation in `V-03`/`V-04` (recommendation strength: `very strong`). |
| PR-002 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 7, 11 | `.aw/records/plans/pending/20261130-a1130-docs-08-76qun-wor34-fix-example-expected-outputs-and-benchmark-intake-docstring.ipd.md:18,41,48,59,65,75,81-84,137,140` | Line 18 carried legacy `.agents/workflows/` parenthetical boilerplate; line 137 had two em dashes (`IPD-C802`); line 75 recommended dotted `module.function` instead of `path::Symbol`; and citations used bare symbols or comma-separated path/symbol pairs. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed legacy line 18 boilerplate, replaced line 137 em dashes with commas, and standardized all code and doc citations to canonical `path::Symbol`, `path#Heading text`, and `` `path` "text" `` forms (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording and zero open questions. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
