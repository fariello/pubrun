---
subject: 20neg-kod87
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/20neg-kod87.jsonl; use aw show 20neg-kod87; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 20neg-kod87

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-03-20neg-kod87-fix-static-capture-invocation-config-packages-iowait-and-mar.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 18 carried legacy `.agents/workflows/` fallback boilerplate; key acronyms (`PEP`, `CPU`, `POSIX`, `CI`, `OS`) were unexpanded on first prose use; line 116 recommended dotted `module.function` citations instead of `path::Symbol`; and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-004`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 18 | Included legacy `.agents/workflows/` fallback path parenthetical | Clean technical-writing standard pointer | Remove unnecessary boilerplate (`PR-004`) |
| `## Goal`, `E-01`..`E-06`, `## Project conventions`, `## Findings` | Unexpanded `PEP`, `CPU`, `POSIX`, `CI`, `OS`; dotted `module.function` citations | Expanded acronyms on first prose use; standardized key citations to `path::Symbol` | `p-proofread.md` Section 11.1 and technical writing Req 1 (`PR-004`) |
| `E-01` | Skipped combined short flags without checking trailing `m` (e.g. `-um mypkg`) or stopping on `--` | Added combined short-flag `m` handling and `--` termination plus `-um mypkg` test coverage | Symmetry with `_extract_inline_code` (`PR-002`) |
| `E-03`, `V-03` | Wrapped `repr(value)` inside single quotes (`''bogus''`); omitted `_section` read and merge-time warning append to `non_import_warnings`; `V-03` omitted start/stop merged-manifest check | Formatted `repr(raw_mode)[:80]` without outer single quotes; used `_section` and included merge-time warnings; added merged-manifest check to `V-03` | Prevents doubled quotes and dropped warnings (`PR-002`, `PR-003`) |
| `E-04`, `V-04` | Guest-time test omitted monkeypatching `sys.platform` to `"linux"` | Required `sys.platform = "linux"` monkeypatch so test passes on macOS and Windows CI | Cross-platform test correctness (`PR-002`) |
| `E-05`, `V-05` | Exclusive `>` compared `lhs.base_key == rhs.base_key` without `pre`, wrongly returning `False` for `3.10.0.post1 > "3.10.0a1"` | Added `pre` to `_Pep440Version`, compared `(base_key, pre)` on `>`, and added three post-vs-pre test cases verified against `packaging` 26.2 | Exact PEP 440 / `packaging` parity (`PR-001`) |
| `E-06`, `## Required tests / validation`, `V-01`, `V-04`, `V-05`, `V-06` | Omitted `mypy --python-version 3.10`, `docs/configuration.md` dash check, `<N>` re-derivation, and post-push 3-OS CI-matrix note; pinned test names as binding bars | Added `mypy --python-version 3.10`, added-line dash check, `<N>` re-derivation, and CI-matrix note; rewrote `V-01`, `V-04`, and `V-05` around pinned behaviors with non-binding test-name pointers | `r2-executability.md`, `.github/workflows/ci.yml:260`, and `AGENTS.md` (`PR-003`) |
| `## Approval and execution gate` (clause 5) | Did not explicitly forbid hand-rolled `git mv` | Added explicit `Never hand-roll git mv to executed/.` | Plan Review S7 execution contract (`PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-03-20neg-kod87-fix-static-capture-invocation-config-packages-iowait-and-mar.ipd.md` front matter, `E-01`..`E-06`, `- Scope-Paths:` (10 paths), and Set `a1130-bugs` orchestrator `37vip-xuh26`.
1. Yes. Changes `manifest.json` `packages.mode` and `capture_state.warnings` for unrecognized modes (`docs/configuration.md`), `invocation.module_name` and `rerun_command` (nullable when module name is unknown), scalar `[capture] git = false` / `inputs = false` semantics, and PEP 508/440 marker evaluation in `src/pubrun/capture/_markers.py`.
2. No. Does not touch code guarding private data, commits, worktree isolation, merges to main, or sandbox policy.
3. Yes. Declares 6 E-items and 10 `Scope-Paths` (both `IPD-Z603` advisories, documented with `- Size assessment: exception`) across 5 capture modules (`invocation.py`, `git.py`, `packages.py`, `system_metrics.py`, `_markers.py`), 4 test files, and `docs/configuration.md`.
4. Yes. `- Scope-Paths:` lists all 10 files (`src/pubrun/capture/invocation.py`, `src/pubrun/capture/git.py`, `src/pubrun/capture/packages.py`, `src/pubrun/capture/system_metrics.py`, `src/pubrun/capture/_markers.py`, `tests/test_invocation.py`, `tests/test_config_capture_modes.py`, `tests/test_platform_capture_seams.py`, `tests/test_package_transitive.py`, `docs/configuration.md`).
5. No. Each fix is local and reversible, though an incorrect PEP 440 exclusive-ordering check or rerun construction bug would silently mis-capture transitive dependencies or rerun commands.

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/capture/invocation.py` (`_PYTHON_OPTS_WITH_ARG`, `_get_orig_argv`, `_extract_inline_code` lines 81-135, `get_invocation` lines 265-345 and 420-470), `src/pubrun/capture/git.py` (`get_git` lines 48-85), `src/pubrun/capture/packages.py` (`resolve_packages_snapshot` lines 1672-1790, `merge_package_snapshots` lines 1792-2087), `src/pubrun/capture/system_metrics.py` (`read_proc_stat_cpu_times` lines 58-79, `iowait_pct_between` lines 122-135), `src/pubrun/capture/_markers.py` (`_Pep440Version`, `_parse_pep440_version`, `_compare_versions` lines 176-184 and 366-500), `schemas/manifest.schema.json:1324-1359` (`$defs.packages_section`), `docs/configuration.md:157`, and `tests/test_package_transitive.py:201-249`.
- Verified: every cited file, symbol, doc row, schema enum, and test function exists. Empirically verified against `packaging 26.2`: `Marker('python_full_version > "3.10.0a1"').evaluate({'python_full_version': '3.10.0.post1'})` is `True`, whereas `3.10.0a1.post1 > "3.10.0a1"` is `False` and `3.10.0a2.post1 > "3.10.0a1"` is `True`, proving `PR-001`.

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, 2 `IPD-Z603` info advisories for 6 E-items and 10 `Scope-Paths`, documented in `- Size assessment: exception`), 1:1 E/V bijection (`E-01`..`E-06` <-> `V-01`..`V-06`, `Highest E allocated: 06`), `- Scope-Paths:` (10 paths), `- Item-Dependencies: none`, live-artifact/test-name convention, CI `typecheck` commands, and S7 execution contract.
- Found: `E-06`/`V-06` omitted `mypy --python-version 3.10`, a zero-em/en-dash check on added lines of `docs/configuration.md`, `<N>` re-derivation on `mypy` output, and the post-push 3-OS CI-matrix note; `V-03` omitted the start/stop merged-manifest check; `V-01`, `V-04`, and `V-05` pinned test names as binding bars; and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-003`, `PR-004`).

### Step R3

- Checked: security and privacy across `E-01`..`E-06` (full form).
- Verified: `E-01` preserves argv redaction (`redacted_argv`) in rerun command reconstruction; `E-03` truncates `repr(raw_mode)` to 80 characters in `capture_state.warnings` to prevent log/manifest bloat from malformed config values; `E-05` uses stdlib-only parsing without `eval` or external `packaging` dependency; no secrets or privilege boundaries are affected.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync).
- Found: PEP 440 `>` post-vs-pre defect in `E-05` (`PR-001`), `-um` / `--` handling in `E-01`, doubled-quote warning and `_section`/merge-warning handling in `E-03`, missing `sys.platform = "linux"` monkeypatch in `E-04` (`PR-002`), and verification gaps in `E-06`/`V-01`..`V-06` (`PR-003`). All fixed in place. `docs/configuration.md` sync is complete and `schemas/manifest.schema.json` already allows `rerun_command: null` and `packages.mode` enum values.

### Step R5

- Checked: all eight reviewer personas (`QA/QC`, `Testing and regression`, `UI/UX`, `Architect`, `Software engineer`, `Power user`, `Novice`, `Stakeholder`) per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`.
- Findings surfaced across personas: Software Engineer and QA/QC caught the `3.10.0.post1 > "3.10.0a1"` PEP 440 exclusive-ordering bug (`PR-001`), the `-um mypkg` combined short-flag gap and doubled quotes in `packages` warnings (`PR-002`); Testing/Regression caught the missing `sys.platform = "linux"` monkeypatch on `E-04` (which would fail on macOS/Windows CI) and missing `mypy --python-version 3.10` / dash check (`PR-002`, `PR-003`).

### Step R6

- Checked: decomposition and splitting against `IPD-Z603` (6 E-items, 10 `Scope-Paths`, 3 task groups).
- Assessed: `20neg-kod87` is already Order 03 of Set `a1130-bugs` (orchestrator `37vip-xuh26`). Each of the five implementation items (`E-01`..`E-05`) is a small, localized fix in a startup capture module under `src/pubrun/capture/` with its own test file, plus one validation item (`E-06`) and a single-sentence doc sync in `docs/configuration.md`. Each E-item addresses one concern executable in one focused pass; `- Size assessment: exception` with `- Cohesion rationale:` is justified. No split is recommended.

### Step R7

- Checked: Set `a1130-bugs` orchestrator `.aw/records/plans/pending/20261130-a1130-bugs-00-37vip-xuh26-fix-verified-correctness-bugs-found-by-the-2026-11-30-bugs-a.ipd.md` (child table row 03, completion criteria row 3, cross-IPD validation shared-file partitions for `src/pubrun/capture/git.py`, `docs/configuration.md`, and `tests/test_config_capture_modes.py` with `86nih-woc60`, and Order 08 `43qis-fus22` dependency `executed:20neg-kod87`).
- Verified: `20neg-kod87` aligns cleanly with `37vip-xuh26` and sibling plans with zero interface, scope-partition, or ordering conflicts.

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (both entries carry explicit `- Carrier-Declined:` declarations), and findings `PR-001`..`PR-004` (all Low Remediation Risk and fixed in place). Zero blocking open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r4-engineering.md` A Correctness & D Anti-regression / `r5-personas.md` | `.aw/records/plans/pending/20261130-a1130-bugs-03-20neg-kod87-fix-static-capture-invocation-config-packages-iowait-and-mar.ipd.md:92-99` (`E-05` Changes 1-2) vs `src/pubrun/capture/_markers.py:366-411,476-483` and `packaging` 26.2 | `E-05` Change 2 checked `lhs.base_key == rhs.base_key` on `>` without comparing the pre-release segment, falsely evaluating `3.10.0.post1 > "3.10.0a1"` as `False` (`packaging` 26.2 evaluates it to `True` because `3.10.0.post1` is a post-release of final `3.10.0`, not of `3.10.0a1`, while `3.10.0a1.post1 > "3.10.0a1"` is `False`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `pre` to `_Pep440Version` in `E-05` Change 1, updated the `>` rule in Change 2 to check `(lhs.base_key, lhs.pre) == (rhs.base_key, rhs.pre)`, and added `3.10.0.post1 > "3.10.0a1"` (`True`), `3.10.0a1.post1 > "3.10.0a1"` (`False`), and `3.10.0a2.post1 > "3.10.0a1"` (`True`) to `E-05`/`V-05` (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r4-engineering.md` A Correctness & D Anti-regression | `.aw/records/plans/pending/20261130-a1130-bugs-03-20neg-kod87-fix-static-capture-invocation-config-packages-iowait-and-mar.ipd.md:52-61,76-83,85-90` (`E-01` Change 1, `E-03` Changes 1-2, `E-04` test) vs `src/pubrun/capture/invocation.py:103-113`, `src/pubrun/capture/packages.py:1686,1806-1814,2052`, `src/pubrun/capture/system_metrics.py:64` | Three edge-case gaps: (1) `E-01` skipped combined short flags without checking for a trailing `m` (missing `python -um mypkg`, symmetric to `-uc` in `_extract_inline_code`) or stopping on `--`; (2) `E-03` wrapped `repr(value)` inside extra single quotes (`''bogus''`) and omitted reading `capture.packages` via `_section` and appending merge-time mode warnings to `non_import_warnings`; and (3) `E-04`'s guest-time test did not monkeypatch `sys.platform` to `"linux"`, so it would return `None` on macOS/Windows CI. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added combined short-flag `m` and `--` handling plus a `-um mypkg` test in `E-01`; removed extra outer quotes around `repr(raw_mode)[:80]`, added `_section` reads and merge-time warning preservation in `E-03`; and required monkeypatching `sys.platform` to `"linux"` in `E-04` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing / `AGENTS.md` | `.aw/records/plans/pending/20261130-a1130-bugs-03-20neg-kod87-fix-static-capture-invocation-config-packages-iowait-and-mar.ipd.md:103-107,154,169-197` (`E-06`, `## Required tests / validation`, `V-01`, `V-03`, `V-04`, `V-05`, `V-06`) vs `.github/workflows/ci.yml:259-260`, `AGENTS.md#Matrix-validation discipline` | `E-06`/`V-06` omitted `mypy --python-version 3.10`, a zero-em/en-dash check on added lines of `docs/configuration.md`, `<N>` re-derivation on `mypy` output, and the post-push 3-OS CI-matrix note; `V-03` omitted the start/stop merged-manifest check; and `V-01`, `V-04`, and `V-05` treated existing test function names as binding bars instead of pinned behaviors re-derived at execution time. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `mypy --python-version 3.10`, a portable Python em/en-dash check on added lines of `docs/configuration.md`, `<N>` re-derivation, and the post-push 3-OS CI-matrix note to `E-06`, `## Required tests / validation`, and `V-06`; added the start/stop merged-manifest check to `V-03`; and rewrote `V-01`, `V-04`, and `V-05` around pinned behaviors with non-binding test-name pointers (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-a1130-bugs-03-20neg-kod87-fix-static-capture-invocation-config-packages-iowait-and-mar.ipd.md:18,27,32-33,111,116,209` | Line 18 carried legacy `.agents/workflows/` fallback boilerplate; `PEP`, `CPU`, `POSIX`, `CI`, and `OS` were unexpanded at first prose use; line 116 recommended dotted `module.function` instead of `path::Symbol`; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 18, expanded key acronyms on first prose use, updated line 116 and key citations to `path::Symbol`, and added explicit prohibition of hand-rolled `git mv` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (`'<value>'` around `repr`, `lhs.base_key == rhs.base_key` on `>`, legacy `.agents/workflows/` boilerplate, missing `mypy --python-version 3.10`) and zero new questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
