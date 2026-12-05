---
subject: 86nih-woc60
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/86nih-woc60.jsonl; use aw show 86nih-woc60; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 86nih-woc60

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-07-86nih-woc60-fix-crash-diagnosis-git-dirty-preflight-input-dedupe-and-pat.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 18 carried legacy `.agents/workflows/` fallback boilerplate; the Mermaid diagram on line 36 used HTML entities (`&lt;output dir&gt;`); acronyms (`MD5`, `CI`, `QA`, `CLI`, `RSS`) were unexpanded on first prose use; line 106 recommended dotted `module.function` citations instead of `path::Symbol`; and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-004`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 18 (now line 20) | Included legacy `.agents/workflows/` fallback path parenthetical | Clean technical-writing standard pointer | Remove unnecessary boilerplate (`PR-004`) |
| `## Goal` Mermaid diagram | Label contained HTML entities `&lt;output dir&gt;` | Replaced with plain `output-dir` | Technical writing Req 12 (no HTML tags/entities in Mermaid labels) (`PR-004`) |
| `## Goal`, `E-01`..`E-05`, `## Project conventions`, `## Findings`, `## Spec / documentation sync`, `## Approval and execution gate` | Unexpanded `MD5`, `CI`, `QA`, `CLI`, `RSS`; dotted `module.function` citations | Expanded acronyms on first prose use; standardized code citations to `path::Symbol` | `p-proofread.md` Section 11.1 and technical writing Reqs 1, 11 (`PR-004`) |
| `## Goal`, `E-01`, `## Findings`, `## Proposed changes`, `V-01` | Updated only `_eval_signal_abort` and `_eval_timeout`; missed `exit_code in (137, -9)` in `diagnose_run` (`is_abrupt_death`) | Added `diagnose_run` (`is_abrupt_death`: `exit_code == 137`) and `-9` high-RSS test verifying neither `signal_abort` nor `host_oom` fires | Prevents `sys.exit(-9)` on high-memory runs from triggering false `host_oom` (`PR-001`) |
| `E-02`, `## Proposed changes`, `## Required tests / validation`, `V-02` | `dirty_status_args` used `rel.startswith("..")` and did not deduplicate; `get_git` assumed `_section` import and bare `Path.cwd()`; `_preflight_source` omitted `capture.output_base_dir`, relative resolution against `probed_dir`, and redaction-marker filtering | Specified `rel == ".." or rel.startswith("../")`, `\` -> `/` normalization, order-preserving dedupe, local `from pubrun.config import _section` with `expanduser`/`expandvars` and `try/except OSError`, `capture.output_base_dir` collection resolved against `probed_dir` with redaction-marker filtering, plus unit and preflight tests | Fixes `..runs` false skip, duplicate pathspecs, missing import, and relative `capture.output_base_dir` when `os.getcwd() != repo` (`PR-002`) |
| `E-05`, `## Project conventions`, `## Required tests / validation`, `V-01`..`V-05` | Omitted `mypy --python-version 3.10`, user-facing doc dash check, `<N>` re-derivation, and post-push 3-OS CI-matrix note; `V-01`..`V-04` treated existing test function names as binding bars | Added `mypy --python-version 3.10`, portable Python em/en-dash check on added lines of `docs/manifest.md` and `docs/configuration.md`, `<N>` re-derivation, and post-push CI-matrix note; rewrote `V-01`..`V-04` around pinned behaviors with non-binding test-name pointers | `.github/workflows/ci.yml:259-260`, `r2-executability.md`, and `AGENTS.md` (`PR-003`) |
| `## Approval and execution gate` (clause 5) | Did not explicitly forbid hand-rolled `git mv` | Added explicit `Never hand-roll git mv to executed/.` | Plan Review S7 execution contract (`PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-07-86nih-woc60-fix-crash-diagnosis-git-dirty-preflight-input-dedupe-and-pat.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:` (10 paths), and Set `a1130-bugs` orchestrator `37vip-xuh26`.
1. Yes. Changes `git.dirty` semantics and user-facing docs (`docs/manifest.md`, `docs/configuration.md`), adds public helper `src/pubrun/capture/git.py::dirty_status_args`, changes preflight `git_source` and `input:` comparison outcomes, changes crash diagnosis for negative top-level exit codes, and changes `path_split` diff output for duplicate `PATH` segments.
2. No. Does not touch secret redaction, commits, worktree isolation, merges to main, or sandbox policy.
3. Yes. Declares 10 `Scope-Paths` (advisory `IPD-Z603`, documented with `- Size assessment: exception`) across four subsystems (`report/crash_diag.py`, `capture/git.py`, `report/reproducibility.py`, `analysis/diff.py`), two docs, and four test files.
4. Yes. `- Scope-Paths:` lists all 10 files (`src/pubrun/report/crash_diag.py`, `src/pubrun/capture/git.py`, `src/pubrun/report/reproducibility.py`, `src/pubrun/analysis/diff.py`, `docs/manifest.md`, `docs/configuration.md`, `tests/test_crash_diag.py`, `tests/test_config_capture_modes.py`, `tests/test_reproducibility_preflight.py`, `tests/test_diff_regression.py`).
5. No. Each change is reversible, though a broken Git pathspec on Windows or outside-repository paths would silently degrade `git.dirty` to `null` and preflight `git_source` to `unknown`.

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/report/crash_diag.py` (`_eval_timeout`, `_eval_signal_abort`, `diagnose_run` lines 1940-1965, all `-9` and `exit_code` occurrences), `src/pubrun/capture/git.py` (full file), `src/pubrun/report/reproducibility.py` (`_preflight_source`, `_preflight_inputs`, `compare_with_current_environment`), `src/pubrun/analysis/diff.py` (`compare_manifests` lines 455-555), `src/pubrun/analysis/render.py` (`path_split` rendering), `src/pubrun/tracker.py` (`output_dir` resolution), `docs/manifest.md` (`dirty` row), `docs/configuration.md` (`check_dirty` row), `.github/workflows/ci.yml` (`typecheck`), `tests/test_crash_diag.py`, `tests/test_reproducibility_preflight.py`, `tests/test_capture_engines.py`, `tests/test_config_capture_modes.py`, `tests/test_cli_diff_bugs.py`, and `tests/test_quality.py`.
- Verified: every cited file, symbol, doc row, and existing test exists. Found two factual gaps: (1) `src/pubrun/report/crash_diag.py:1951` in `diagnose_run` also checks `exit_code in (137, -9)` when computing `is_abrupt_death`, which was missed by `E-01` (`PR-001`); (2) `src/pubrun/capture/git.py` does not currently import `_section` from `pubrun.config`, and `E-02` omitted `capture.output_base_dir` and relative path resolution against `probed_dir` (`PR-002`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 1 `IPD-Z603` info advisory for 10 `Scope-Paths`, documented in `- Size assessment: exception`), 1:1 E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), `- Scope-Paths:` (10 paths), `- Item-Dependencies: none`, runtime-demonstration reachability (all V-items demand diffs and test results), live-artifact/test-name convention, CI `typecheck` commands, and S7 execution contract.
- Found: `E-05`/`V-05` omitted `mypy --python-version 3.10`, the user-facing doc em/en-dash check, `<N>` re-derivation, and the post-push 3-OS CI-matrix note; `V-01`..`V-04` treated existing test function names as binding bars (`PR-003`); and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-004`).

### Step R3

- Checked: security and privacy across `E-01`..`E-05` (full form), including Git pathspec argument safety (`:(top,exclude,literal)` after `--` prevents flag/option or glob injection), redaction-marker handling in `_preflight_source`, and `os.path.realpath` symlink normalization.
- Found: filtering out redaction markers (`"<redacted>"`, `"[REDACTED]"`) in `_preflight_source` avoids treating placeholder strings as relative directory names inside `probed_dir` (`PR-002`). Using `:(top,exclude,literal)` after `--` safely treats arbitrary directory names as literals without shell or glob expansion. No secrets or trust boundaries are weakened.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync).
- Found: missed `exit_code in (137, -9)` in `diagnose_run` (`PR-001`); three `E-02` defects (`..runs` skip / duplicate pathspecs in `dirty_status_args`, missing `_section` import / `Path.cwd()` guard in `get_git`, and missing `capture.output_base_dir` / relative-path resolution / redaction filter in `_preflight_source`) (`PR-002`); and verification gaps in `E-05`/`V-01`..`V-05` (`PR-003`). Confirmed `E-03` (`rank = (digest_rank, src_rank)`) and `E-04` (`collections.Counter` multiset matching in `path_split`, with `src/pubrun/analysis/render.py` compatible without edits) are sound. Confirmed `docs/manifest.md` and `docs/configuration.md` are synced by `E-02`.

### Step R5

- Checked: all eight reviewer personas (`QA/QC`, `Testing and regression`, `UI/UX`, `Architect`, `Software engineer`, `Power user`, `Novice`, `Stakeholder`) per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`.
- Findings surfaced across personas: Software Engineer and QA/QC caught the missed `exit_code in (137, -9)` in `diagnose_run` (`PR-001`), the `rel.startswith("..")` bug on `..runs`, missing `_section` import, and missing `capture.output_base_dir` / `probed_dir`-relative resolution in `_preflight_source` (`PR-002`); Testing and Regression caught missing `mypy --python-version 3.10`, missing doc dash check, and test-name pinning in `V-01`..`V-04` (`PR-003`); Novice/UI-UX caught unexpanded acronyms and Mermaid HTML entities (`PR-004`).

### Step R6

- Checked: decomposition and splitting against `IPD-Z603` (5 E-items, 10 `Scope-Paths`, 4 task groups, `- Size assessment: exception`).
- Assessed: `86nih-woc60` is already Order 07 of Set `a1130-bugs` (orchestrator `37vip-xuh26`). `BUG-28` (`E-02`) must update both capture (`src/pubrun/capture/git.py`) and preflight (`src/pubrun/report/reproducibility.py`) atomically along with the two doc rows so recorded and current dirtiness agree; the remaining three bug fixes (`E-01`, `E-03`, `E-04`) are small, self-contained single-file fixes plus `E-05` validation. `- Size assessment: exception` with `- Cohesion rationale:` is justified; no split is recommended.

### Step R7

- Checked: Set `a1130-bugs` orchestrator `.aw/records/plans/pending/20261130-a1130-bugs-00-37vip-xuh26-fix-verified-correctness-bugs-found-by-the-2026-11-30-bugs-a.ipd.md` (child table row 07, completion criteria row 7, cross-IPD shared-file partitions for `src/pubrun/report/crash_diag.py` with `88pod-xeb14`, `src/pubrun/capture/git.py`/`tests/test_config_capture_modes.py`/`docs/configuration.md` with `20neg-kod87`, `docs/manifest.md` with `69wuq-teb39`/`61gob-gez53`/`88pod-xeb14`, and Order 08 `43qis-fus22` dependency `executed:86nih-woc60`).
- Verified: `86nih-woc60`'s added `diagnose_run` edit in `crash_diag.py` stays strictly disjoint from `88pod-xeb14`'s `_evaluate_applicability` edit; `get_git`'s local `from pubrun.config import _section` avoids depending on `20neg-kod87`; and all shared doc/test edits stay in disjoint rows/tests. Zero cross-plan conflicts.

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (both entries carry explicit `- Carrier-Declined:` declarations), and findings `PR-001`..`PR-004` (all Low Remediation Risk and fixed in place). Zero blocking open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | UNDER-SCOPE | `r4-engineering.md` A Correctness & D Anti-regression / `r5-personas.md` | `.aw/records/plans/pending/20261130-a1130-bugs-07-86nih-woc60-fix-crash-diagnosis-git-dirty-preflight-input-dedupe-and-pat.ipd.md:54-60` (`E-01`) vs `src/pubrun/report/crash_diag.py:1947-1954` (`diagnose_run`) | `E-01` fixed negative top-level exit codes in `_eval_signal_abort` and `_eval_timeout`, but missed `is_abrupt_death = (... or exit_code in (137, -9) ...)` in `diagnose_run`. A script calling `sys.exit(-9)` on a high-memory run still sets `is_abrupt_death = True` and triggers a false `host_oom` diagnosis. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Extended `E-01` (and `## Goal`, `## Findings`, `## Proposed changes`, `V-01`) to change `exit_code in (137, -9)` to `exit_code == 137` in `diagnose_run` (disjoint from sibling `88pod-xeb14`), and added a `-9` high-RSS test verifying neither `signal_abort` nor `host_oom` fires (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r4-engineering.md` A Correctness & C Operability / `r3-security.md` / `r5-personas.md` | `.aw/records/plans/pending/20261130-a1130-bugs-07-86nih-woc60-fix-crash-diagnosis-git-dirty-preflight-input-dedupe-and-pat.ipd.md:65-75` (`E-02`) vs `src/pubrun/capture/git.py:1-62` and `src/pubrun/report/reproducibility.py::_preflight_source` | Three `E-02` defects: (1) `dirty_status_args` checked `rel.startswith("..")` (wrongly skipping a valid directory named `..runs`), did not normalize `\` on Windows, and did not deduplicate identical `<rel>` entries; (2) `src/pubrun/capture/git.py` does not import `_section` (and `86nih-woc60` has no dependency on `20neg-kod87`) and `E-02` omitted `expanduser`/`expandvars` and `Path.cwd()` `OSError` guards; (3) `_preflight_source` omitted `capture.output_base_dir` (needed when filesystem capture is off or `manifest_path` is omitted), did not resolve relative candidates against `probed_dir` (breaking when `os.getcwd() != cwd`), and did not skip redaction markers (`"<redacted>"`, `"[REDACTED]"`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified `rel == ".." or rel.startswith("../")` with `/` normalization and order-preserving dedupe in `dirty_status_args`, local `from pubrun.config import _section` with `expanduser`/`expandvars` and `try/except OSError` in `get_git`, `capture.output_base_dir` + `probed_dir`-relative resolution + redaction-marker filtering in `_preflight_source`, and added unit and relative-`output_base_dir` preflight tests in `E-02`/`V-02` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing / `AGENTS.md` | `.aw/records/plans/pending/20261130-a1130-bugs-07-86nih-woc60-fix-crash-diagnosis-git-dirty-preflight-input-dedupe-and-pat.ipd.md:97-101,139-144,159-182` (`E-05`, `## Required tests / validation`, `V-01`..`V-05`) vs `.github/workflows/ci.yml:258-264`, `AGENTS.md#Agent execution contract`, `AGENTS.md#Matrix-validation discipline` | `E-05`/`V-05` omitted `mypy --python-version 3.10`, an automated zero-em/en-dash check on added lines of `docs/manifest.md` and `docs/configuration.md`, `<N>` re-derivation on `mypy` output, and the post-push 3-OS CI-matrix note; `V-01`..`V-04` treated existing test function names as binding bars instead of pinned behaviors re-derived at execution time. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `mypy --python-version 3.10`, a portable Python em/en-dash check on added lines of `docs/manifest.md` and `docs/configuration.md`, `<N>` re-derivation, and the post-push 3-OS CI-matrix note to `E-05`, `## Project conventions`, `## Required tests / validation`, and `V-05`; rewrote `V-01`..`V-04` around pinned behaviors with non-binding test-name pointers (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11, 12 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-a1130-bugs-07-86nih-woc60-fix-crash-diagnosis-git-dirty-preflight-input-dedupe-and-pat.ipd.md:18,34,36,105-118,149,194` | Line 18 carried legacy `.agents/workflows/` fallback boilerplate; the Mermaid diagram used HTML entities (`&lt;output dir&gt;`); `MD5`, `CI`, `QA`, `CLI`, and `RSS` were unexpanded on first prose use; line 109 recommended dotted `module.function` instead of `path::Symbol`; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 18, replaced Mermaid HTML entities with `output-dir`, expanded acronyms on first prose use, standardized code citations to `path::Symbol`, and added explicit prohibition of hand-rolled `git mv` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (`rel.startswith("..")`, missing `diagnose_run` `-9` fix, missing `capture.output_base_dir`, legacy `.agents/workflows/` boilerplate, Mermaid HTML entities, missing `mypy --python-version 3.10` and doc dash check) and zero new questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
