# Review findings: ipd jc08t4

- Subject-Id: jc08t4
- Subject-Type: ipd
- Reviewed-At: 2026-12-01
- Reviewer: Antigravity / Gemini 4 Neon (High)
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-reg-meta-03-jc08t4-report-registered-seeds-and-metadata-in-checks-diffs-and-bun.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: `- Scope:` inaccurately claimed "update the two tests that assert it" (only one existing test asserts the suggestion, at `tests/test_cli.py:2214`); `E-02` omitted the enclosing class `TestCliErgonomicsAndCompat2ge0ea` on `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_reproducibility_schema_version_seed_annotation_humanized_and_utf8_git`; line 19 carried legacy `.agents/workflows/` fallback boilerplate; `API`, `CLI`, `JSON`, and `RO-Crate` were unexpanded on first prose use; bare symbol citations omitted `path::Symbol` anchors; `## Project conventions discovered (Step 0)` omitted cross-Set overlaps with approved Set `a1130-bugs` (`xksu8b`, `d8nsud`); and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/` (`PR-003`). Diagram not required per Req 12(c) (one string edit plus regression tests across three existing manifest readers, with no branched/looped process or three new/changed entities).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `- Concern:`, `- Scope:`, line 19 (now line 21), `## Goal`, `E-01`..`E-03`, `## Project conventions`, `## Deferred / out of scope`, gate clause 5 | "update the two tests that assert it"; missing class `TestCliErgonomicsAndCompat2ge0ea` in `E-02`; legacy `.agents/workflows/` parenthetical; unexpanded `API`, `CLI`, `JSON`, `RO-Crate`; bare symbol names; omitted `a1130-bugs` (`xksu8b`, `d8nsud`) overlaps; gate clause 5 omitted hand-rolled `git mv` ban | Corrected `- Scope:` to one existing CLI test plus one new reproducibility-assessment test; qualified `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_reproducibility_schema_version_seed_annotation_humanized_and_utf8_git`; cleaned line 21; expanded acronyms on first prose use; standardized all symbol citations to `path::Symbol`; noted `a1130-bugs` (`xksu8b`, `d8nsud`) overlaps; added `Never hand-roll git mv to executed/.` | `r1-references.md`, `p-proofread.md` Section 11.1, technical writing Reqs 1 and 11, `r7-cross-plan.md`, and S7 execution contract (`PR-003`) |
| `## Goal`, `E-03`, `E-04`, `## Project conventions`, `V-03` | `tests/test_bundle_redact.py` test omitted `IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)`, omitted explicit assertion on `api_token == "[REDACTED]"`, and tested only `<home path>` under `determinism.registered_seeds` | Added `identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)` to both `redact_manifest_for_bundle` and `check_manifest_share_safe`, added explicit `api_token == "[REDACTED]"` and raw-value absence assertions, added bare-username and `_fake_tok("ghp_")` entries to `determinism.registered_seeds`, and required zero skipped tests in `V-03` | Prevents false failure on bare-username scrubbing (`src/pubrun/bundle/redact.py:187,446`) that would wrongly trigger `E-04`'s stop clause, and aligns test coverage with `## Goal` (`PR-001`) |
| `E-02`, `E-03`, `E-04`, `## Required tests / validation`, `V-02`..`V-04` | Used `-p no:randomly`; omitted `mypy --python-version 3.10`; omitted `output_dir=str(tmp_path)`, `try ... finally: stop()`, `manifest_path`, and exact suggestion substrings in `E-02`; omitted `_ignores`, `capture_state`, and empty `added`/`removed` assertions in `E-03` diff test; omitted zero-skipped and execution-time count re-derivation in `V-02`..`V-04` | Switched pytest commands to `--no-cov -p randomly`; updated required test 4 to match CI (`mypy && mypy --python-version 3.10 && mypy --platform win32 && mypy --platform darwin`); tightened `E-02` and `E-03` diff test specifications; required zero skipped in `V-02`/`V-03` and execution-time count re-derivation in `V-04` | Matches `.github/workflows/ci.yml:45-48,257-264`, `r2-executability.md`, and reviewed siblings `7322ph`/`uf51ef` (`PR-002`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-reg-meta-03-jc08t4-report-registered-seeds-and-metadata-in-checks-diffs-and-bun.ipd.md` front matter, `E-01`..`E-04`, `- Scope-Paths:` (5 paths), backlog `nwua8b`, Set `reg-meta` orchestrator `e8e2tr` plus siblings `7322ph`, `uf51ef`, `1t6oy6`, `yaubi3`, and overlapping Set `a1130-bugs` children `xksu8b` and `d8nsud`.
1. Yes. Changes the user-facing `pubrun inspect` suggestion text for `determinism_seeds_not_recorded` in `src/pubrun/report/reproducibility.py::_assess_capture_completeness` and pins the `pubrun diff` and `pubrun bundle` contracts for `extensions.metadata` and `determinism.registered_seeds` that downstream child `1t6oy6` documents.
2. No (production privacy code is untouched), though `E-03` adds privacy/redaction regression tests to `tests/test_bundle_redact.py` covering `redact_manifest_for_bundle` and `check_manifest_share_safe`, so full security/privacy review (`R3`) is warranted.
3. No. Declares 5 `Scope-Paths` (1 production file + 4 test files), 4 E-items, and 2 task groups (`Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists all 5 files (`src/pubrun/report/reproducibility.py`, `tests/test_cli.py`, `tests/test_reproducibility_assessment.py`, `tests/test_diff_regression.py`, `tests/test_bundle_redact.py`).
5. No for the reversible one-line suggestion text edit; weak Yes if a misconfigured bundle-redaction test (missing `identity` or skipped `jsonschema` validation) either fails falsely or gives false confidence on share-safety.

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/report/reproducibility.py::_assess_capture_completeness` (lines 1707–1772), `src/pubrun/report/reproducibility.py::_has_recorded_seed_annotation` (line 1330), `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_reproducibility_schema_version_seed_annotation_humanized_and_utf8_git` (lines 2052, 2174–2215), `tests/test_reproducibility_assessment.py` (lines 716–718, 1107–1161), `src/pubrun/analysis/diff.py::compare_manifests` and `_normalize_manifest` (lines 183–552), `src/pubrun/resources/default.toml` (`[diff]` lines 598–635), `tests/test_diff_regression.py` (`_ignores` lines 36–39), `src/pubrun/bundle/redact.py::redact_manifest_for_bundle`, `_scrub_string`, `_scrub_json_tree`, `_redact_freeform_object` (lines 92–199, 289–458, 881–917), `src/pubrun/bundle/share_safety.py::_SCHEMA_STRUCTURAL_KEYS`, `_FREEFORM_DICT_KEYS`, `_walk_json_value` (lines 163–593, 1302–1441), `tests/test_bundle_redact.py` (`_MANIFEST_SCHEMA`, `_fake_tok`, `_linux_home`, `_rich_unredacted_manifest`, `TestManifestRedaction`, lines 27–464), `src/pubrun/core.py::start` and `stop` (lines 475–565), `schemas/manifest.schema.json` (`determinism_section`, lines 83–85, 2206–2224), `docs/cli.md` (lines 200–216), and `.github/workflows/ci.yml` (lines 45–48, 257–264).
- Verified: every behavior claim about `reproducibility.py`, `diff.py`, `redact.py`, `share_safety.py`, `default.toml`, `schemas/manifest.schema.json`, and `docs/cli.md` holds. Found `- Scope:` inaccurately said "two tests that assert it" (only `tests/test_cli.py:2214` asserts the suggestion), `E-02` omitted class `TestCliErgonomicsAndCompat2ge0ea` (`PR-003`), and `E-03` omitted `IdentityContext.from_manifest_and_runtime` (`PR-001`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), 1:1 E/V bijection (`E-01`..`E-04` <-> `V-01`..`V-04`, `Highest E allocated: 04`), `- Scope-Paths:` (5 paths), `- Item-Dependencies: executed:7322ph`, `- From-Backlog: nwua8b`, runtime-demonstration reachability (`E-02`'s new reproducibility-assessment test creates its own runs through `src/pubrun/core.py::start` and `stop`), live-artifact/count convention, CI parity, and S7 execution contract.
- Found: `E-03` bundle test omitted `identity` (causing a false failure on bare username that would trigger `E-04`'s stop clause) (`PR-001`); required tests 1–3 used `-p no:randomly` instead of `--no-cov -p randomly`, required test 4 omitted `mypy --python-version 3.10`, `V-02`/`V-03` did not forbid skips, `V-04` lacked execution-time count re-derivation, `E-02` omitted `output_dir=str(tmp_path)` / `try ... finally` / `manifest_path` / exact suggestion substrings, and `E-03` diff test omitted `_ignores` / `capture_state` / empty `added`/`removed` (`PR-002`); gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-003`).

### Step R3

- Checked: security and privacy across `E-01`..`E-04` (full form). Production security/redaction code is untouched; `E-03` adds privacy regression tests in `tests/test_bundle_redact.py` using synthetic `_fake_tok` and `_linux_home` helpers (no literal secrets or home paths). Verified `redact_manifest_for_bundle` scrubs `extensions` via `_redact_freeform_object(..., schema_extensions_top_level=True)` and `determinism` via `_scrub_json_tree(..., in_schema_object=True)` (home paths, tokens, secret keys, and bare usernames when `identity` is supplied). Fixed `E-03` to pass `identity`, assert `api_token == "[REDACTED]"` and raw-value absence, and test bare username and token scrubbing under `determinism.registered_seeds` as well as `extensions.metadata` (`PR-001`).

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync).
- Found: missing `identity` and incomplete redaction assertions in `E-03` (`PR-001`); pytest randomization, `mypy --python-version 3.10`, skip-forbidding, count re-derivation, and test-specification gaps in `E-02`, `E-03`, `## Required tests`, and `V-02`..`V-04` (`PR-002`). Confirmed `## Spec / documentation sync` is truthful (`docs/cli.md:208` mentions seeds only generally; child `1t6oy6` documents the new suggestion).

### Step R5

- Checked: all eight reviewer personas (`QA/QC`, `Testing and regression`, `UI/UX`, `Architect`, `Software engineer`, `Power user`, `Novice`, `Stakeholder`) per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`.
- Findings surfaced across personas: Software Engineer and QA/QC caught the missing `IdentityContext` in `E-03` that would falsely fail bare-username scrubbing and trip `E-04`'s stop clause (`PR-001`); Testing and Regression caught `-p no:randomly`, missing `mypy --python-version 3.10`, missing zero-skipped guard on `jsonschema`, missing `added == {}`/`removed == {}` assertions, and missing `try ... finally: stop()` + `manifest_path` in `E-02` (`PR-002`); Novice and QA/QC caught the inaccurate `- Scope:` count, missing class name on the `tests/test_cli.py` citation, unexpanded acronyms, and bare symbol citations (`PR-003`).

### Step R6

- Checked: decomposition and splitting against `IPD-Z603` (4 E-items, 5 `Scope-Paths`, 2 task groups, `- Size assessment: standard`).
- Assessed: `jc08t4` is already Order 03 of Set `reg-meta` (orchestrator `e8e2tr`) and stays well within standard size and conceptual-density limits (one string change plus focused tests across the three manifest readers). No split is needed or recommended.

### Step R7

- Checked: Set `reg-meta` orchestrator `e8e2tr`, reviewed prerequisite `7322ph`, reviewed sibling `uf51ef`, and downstream children `1t6oy6` and `yaubi3`, plus approved overlapping Set `a1130-bugs` children `xksu8b` and `d8nsud`.
- Verified: `- Scope-Paths:` (5 files) are strictly disjoint from `7322ph`, `uf51ef`, `1t6oy6`, and `yaubi3` and match `e8e2tr`'s union; `- Item-Dependencies: executed:7322ph` matches `e8e2tr` row 03; `E-02` imports from `pubrun.core` directly (consistent with not depending on `uf51ef`); `1t6oy6` depends on `executed:jc08t4` and documents the new `pubrun.register_seed(...)` suggestion; cross-Set overlaps with `a1130-bugs` (`xksu8b` on `tests/test_bundle_redact.py`, `d8nsud` on `src/pubrun/report/reproducibility.py` and `tests/test_diff_regression.py`) touch disjoint functions/tests and are now documented in `## Project conventions discovered (Step 0)` (`PR-003`).

### Step S5

- Checked: `## Open questions` (`- none.`), `## Deferred / out of scope` (two items, both `Carrier-Declined` per backlog `nwua8b`), and findings `PR-001`..`PR-003` (all Low Remediation Risk and fixed in place). Zero open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r2-executability.md` / `r3-security.md` / `r4-engineering.md` E Testing | `.aw/records/plans/pending/20261130-reg-meta-03-jc08t4-report-registered-seeds-and-metadata-in-checks-diffs-and-bun.ipd.md:33,59,65` (`## Goal`, `E-03`, `E-04`) vs `src/pubrun/bundle/redact.py:187,443-448`, `tests/test_bundle_redact.py:393-421` | `E-03`'s `tests/test_bundle_redact.py` test omits passing `identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)` to `redact_manifest_for_bundle` and `check_manifest_share_safe`; with `identity=None`, `_scrub_string` skips bare-username scrubbing, causing a false test failure that would trigger `E-04`'s stop clause. `E-03` also omits an explicit assertion that `api_token` is redacted to `"[REDACTED]"` (and its raw value absent) and tests only `<home path>` under `determinism.registered_seeds` rather than also testing bare username and token scrubbing promised by `## Goal`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-03` to construct `identity = IdentityContext.from_manifest_and_runtime(raw, include_runtime=False)` and pass it to both `redact_manifest_for_bundle` and `check_manifest_share_safe`, assert `redacted["extensions"]["metadata"]["api_token"] == "[REDACTED]"` and raw-value absence, include bare-username and `_fake_tok("ghp_")` entries in `determinism.registered_seeds`, and require zero skipped tests in `V-03` (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing / `r5-personas.md` | `.aw/records/plans/pending/20261130-reg-meta-03-jc08t4-report-registered-seeds-and-metadata-in-checks-diffs-and-bun.ipd.md:50,58,106-109,129,134,139` (`E-02`, `E-03`, `## Required tests`, `V-02`..`V-04`) vs `.github/workflows/ci.yml:45-48,257-264`, `tests/test_diff_regression.py:36-39`, `src/pubrun/core.py:475-551` | Five test and validation gaps: (1) required tests 1–3 used `-p no:randomly` instead of CI's `--no-cov -p randomly`; (2) required test 4 omitted `mypy --python-version 3.10`; (3) `V-02`/`V-03` did not forbid skipped tests and `V-04` lacked execution-time count re-derivation; (4) `E-02` omitted `output_dir=str(tmp_path)`, `try ... finally: stop()`, `manifest_path=str(manifest_path)`, and exact suggestion substrings; (5) `E-03` diff test omitted `_ignores`, `capture_state`, and `added == {}` / `removed == {}`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Switched required tests 1–3 to `--no-cov -p randomly`, aligned required test 4 with CI (`mypy && mypy --python-version 3.10 && mypy --platform win32 && mypy --platform darwin`), tightened `E-02` and `E-03` diff test details, required zero skipped tests in `V-02`/`V-03`, and required execution-time count re-derivation in `V-04` (recommendation strength: `very strong`). |
| PR-003 | LOW | IN-SCOPE | `r1-references.md` / `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `r7-cross-plan.md` / `s7-finalize.md` | `.aw/records/plans/pending/20261130-reg-meta-03-jc08t4-report-registered-seeds-and-metadata-in-checks-diffs-and-bun.ipd.md:6,19,31-33,41-50,58-59,72-75,96,153` vs `tests/test_cli.py:2052,2174,2214`, `tests/test_reproducibility_assessment.py:716-718` | Six factual, citation, proofreading, and contract issues: `- Scope:` claimed two existing tests assert the suggestion (only `tests/test_cli.py:2214` does); `E-02` omitted enclosing class `TestCliErgonomicsAndCompat2ge0ea`; bare symbol citations lacked `path::Symbol` anchors; line 19 carried legacy `.agents/workflows/` boilerplate and `API`/`CLI`/`JSON`/`RO-Crate` were unexpanded on first prose use; `## Project conventions` omitted disjoint cross-Set overlaps with `a1130-bugs` (`xksu8b`, `d8nsud`); and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Corrected `- Scope:`, qualified the `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_reproducibility_schema_version_seed_annotation_humanized_and_utf8_git` citation, standardized all code citations to `path::Symbol`, cleaned line 21, expanded acronyms on first prose use, documented the `a1130-bugs` (`xksu8b`, `d8nsud`) overlaps, and added `Never hand-roll git mv to executed/.` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (`two tests that assert it`, `-p no:randomly`, `for p in linux win32 darwin`, bare `tests/test_cli.py::test_reproducibility...`, missing `IdentityContext`, legacy `.agents/workflows/` boilerplate) and zero new questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
