---
subject: 43qis-fus22
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/43qis-fus22.jsonl; use aw show 43qis-fus22; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 43qis-fus22

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-08-43qis-fus22-fix-tui-config-save-path-sanitizer-and-run-whole-set-verific.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 18 carried legacy `.agents/workflows/` fallback boilerplate; first prose uses of `TUI`, `CI`, `IP`, `IPD`, `CRLF`, `LF`, `URL`, `CLI`, `OS`, and `QA` were unexpanded; line 110 recommended dotted `module.function` citations instead of `path::Symbol` (and citations across the plan did not consistently use `path::Symbol`); the Goal Mermaid diagram omitted `home-user` from the E-03 label; E-05 item 3 made a logically false claim about `--check --all` proving true-positive detection; and gate clause 5 did not explicitly forbid hand-rolled `git mv` (`PR-003`, `PR-004`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 18 (now line 20) | Included legacy `.agents/workflows/` fallback path parenthetical | Clean technical-writing standard pointer | Remove unnecessary boilerplate (`PR-004`) |
| `## Goal` Mermaid diagram | E-03 edge label read `anchored home-any and hostname rules` | Updated to `anchored home-any, home-user, and hostname rules` | Technical writing Req 12(e): diagram must match E-03 text (`PR-002`, `PR-004`) |
| `## Goal`, `E-01`..`E-05`, `## Project conventions`, `## Findings`, `## Spec / documentation sync`, `## Approval and execution gate` | Unexpanded `TUI`, `CI`, `IP`, `IPD`, `CRLF`, `LF`, `URL`, `CLI`, `OS`, `QA`, `PEP`; dotted `module.function` citations | Expanded acronyms on first prose use; standardized code citations to `path::Symbol` | `p-proofread.md` Section 11.1 and technical writing Reqs 1, 11 (`PR-004`) |
| `E-01`, `## Project conventions`, `## Required tests / validation`, `V-01` | Placed `_dotconfig_keys` computation "after `resolve_config_with_provenance()`" (before `_initial_field_values` exists); omitted `Set` typing import, `_flatten_leaves` reuse, symlink/`OSError` guards, Python 3.8–3.10 `tomllib`/`tomli` test guard, and existing-`.pubrun.toml` test | Placed `_dotconfig_keys` computation after `self._initial_field_values` is populated at the end of `load_settings`; reused `src/pubrun/config.py::_flatten_leaves` with `not is_symlink() and is_file()` and `OSError`/`TOMLDecodeError` guards; added `Set` typing import, Python 3.8–3.10 `tomllib`/`tomli` test import, and existing-`.pubrun.toml` + `.config/pubrun/config.toml` test case | Prevents initial-mount empty `_dotconfig_keys` bug, Python 3.8–3.10 CI test crash, and untested Change 2 branch (`PR-001`) |
| `E-03`, `## Proposed changes`, `## Required tests / validation`, `V-03` | Tested only `home-any` and `hostname`; omitted `home-user` left-boundary test and hyphenated hostname negative case | Added `home-user` negative/positive left-boundary test (`HOME=/home/tester`) and hyphenated/delimited hostname assertions (`pre-build`, `build-server`, `user@node1.example.org`) | Ensures all three anchored rules (`home-any`, `home-user`, `hostname`) are behaviorally verified (`PR-002`) |
| `E-05`, `## Project conventions`, `## Required tests / validation`, `V-01`..`V-05` | Omitted `mypy --python-version 3.10` and PEP 561 `--strict --no-implicit-reexport` CI checks; falsely claimed `--check --all` proves E-03 still detects true positives; `V-01`..`V-03` pinned existing test names and counts as binding bars | Added both missing CI `mypy` checks; corrected `--check --all` wording to state accurately what it verifies; rewrote `V-01`..`V-03` and `E-05`/`V-05` around pinned behaviors with non-binding test pointers and execution-time count re-derivation | `.github/workflows/ci.yml:257-268`, `r2-executability.md`, and technical writing Req 11 (`PR-003`) |
| `## Approval and execution gate` (clause 5) | Did not explicitly forbid hand-rolled `git mv` | Added explicit `Never hand-roll git mv to executed/.` | Plan Review S7 execution contract (`PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-08-43qis-fus22-fix-tui-config-save-path-sanitizer-and-run-whole-set-verific.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:` (4 paths), and Set `a1130-bugs` orchestrator `37vip-xuh26`.
1. Yes. Changes what `ConfigPanel.save_settings` writes to `.pubrun.toml` when `.config/pubrun/config.toml` exists, changes `scripts/sanitize_paths.py`'s match boundaries and `--fix` line-ending contract used by `.pre-commit-config.yaml` and `.github/workflows/secret-scan.yml`, and serves as the whole-Set verification gate (`E-05`) for Set `a1130-bugs`.
2. Yes. Modifies `scripts/sanitize_paths.py`, which guards against leaking home-directory paths and machine hostnames in committed files and CI (`secret-scan.yml`).
3. Yes (moderately cross-cutting). Spans 5 execution items across 3 task groups and two unrelated subsystems (`src/pubrun/tui/widgets/config.py` and `scripts/sanitize_paths.py`) plus whole-Set verification across all eight `a1130-bugs` children, while staying within standard size thresholds (4 `Scope-Paths`, 5 E-items).
4. Yes. `- Scope-Paths:` lists all 4 files (`src/pubrun/tui/widgets/config.py`, `scripts/sanitize_paths.py`, `tests/test_tui_bugs.py`, `tests/test_sanitize_paths.py`).
5. Yes. Over-broad lookarounds in `scripts/sanitize_paths.py` could let real home paths or hostnames bypass the pre-commit/CI leak gate into public git history (hard to undo), and a broken `ConfigPanel.save_settings` could corrupt or drop user `.pubrun.toml` configuration.

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/tui/widgets/config.py` (full file, lines 1-603), `src/pubrun/config.py` (full file, lines 1-605), `src/pubrun/resources/default.toml` (`[imports]`), `scripts/sanitize_paths.py` (full file, lines 1-532), `src/pubrun/_bench/harness.py::_scrub_pii_substrings`, `.sanitize-allow.toml`, `.pre-commit-config.yaml`, `.github/workflows/ci.yml`, `.github/workflows/secret-scan.yml`, `pyproject.toml`, `docs/configuration.md`, `CONTRIBUTING.md`, `tests/conftest.py`, `tests/test_tui_bugs.py`, `tests/test_tui_widgets.py`, `tests/test_sanitize_paths.py`, git commit `2d7c8c3`, and Set `a1130-bugs` orchestrator `37vip-xuh26` plus siblings `69wuq-teb39`..`86nih-woc60`.
- Verified: every cited file, symbol, doc section, commit ref `2d7c8c3`, and existing test exists. Found two factual/reference gaps: (1) in `src/pubrun/tui/widgets/config.py::ConfigPanel.load_settings`, `resolve_config_with_provenance()` is at line 323 while `self._initial_field_values` is not assigned until lines 419-429, and `tests/test_tui_bugs.py` has no `tomllib`/`tomli` import for Python 3.8–3.10 (`PR-001`); (2) `.github/workflows/ci.yml:257-268` runs five `mypy` checks (including `--python-version 3.10` and PEP 561 mode submodules), not three (`PR-003`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), 1:1 E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), `- Scope-Paths:` (4 paths), `- Item-Dependencies:` (all 7 siblings `executed:69wuq-teb39`..`executed:86nih-woc60`), runtime-demonstration reachability (all V-items demand diffs and test/tool outputs), live-artifact/test-name convention, CI `typecheck` commands, carrier declarations on all 3 deferred items, and S7 execution contract.
- Found: `E-05`/`V-05` omitted two CI `mypy` checks and had a false claim about `--check --all` proving true-positive detection; `V-01`..`V-03` treated existing test function names/counts as binding bars (`PR-003`); and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-004`).

### Step R3

- Checked: security and privacy across `E-01`..`E-05` (full form), including `scripts/sanitize_paths.py` leak-gate regex boundaries (`_HOME_ANY_RE`, `home-user`, `hostname`) for false negatives/bypasses, `.sanitize-allow.toml` whitelist regex interaction (`^(?:/home|/Users)/...` unaffected by zero-width lookbehind), symlink/non-regular file handling in `ConfigPanel.load_settings` and `save_settings`, and staged-mode `--fix` preservation of unstaged edits and symlink refusal.
- Found: `ConfigPanel.load_settings` should check `not target_path.is_symlink() and target_path.is_file()` inside `try/except OSError` to match `save_settings`'s symlink safety (`PR-001`); `home-user` runs before `home-any` in `DEFAULT_RULESETS` and needed explicit boundary tests alongside hyphenated hostname checks to guard both false positives and false negatives (`PR-002`). Verified zero-width lookbehind `(?<![A-Za-z0-9_.~-])` still catches `file:///home/...`, `(/home/...)`, `` `/home/...` ``, `"/home/..."`, `HOME=/home/...`, and `PATH=...:/home/...`, while rejecting URLs and deeper paths. No secrets or trust boundaries are weakened.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync).
- Found: `E-01` `load_settings` ordering trap, missing Python 3.8–3.10 `tomllib`/`tomli` import in `tests/test_tui_bugs.py`, missing reuse of `src/pubrun/config.py::_flatten_leaves` and `Set` typing import, and untested existing-`.pubrun.toml` branch (`PR-001`); missing `home-user` and hyphenated hostname boundary tests in `E-03` (`PR-002`); and missing CI `mypy` checks, false `--check --all` claim, and test-name pinning in `E-05`/`V-01`..`V-05` (`PR-003`). Confirmed `E-02` (`open(..., newline="")` for Python 3.8+ compatibility, dropping `.replace` in `_read_worktree`/`_read_staged`, `splitlines(keepends=True)` preserving per-line endings, `core.autocrlf false` in staged test) is sound. Confirmed `## Spec / documentation sync` (`N/A`) is truthful against `docs/configuration.md` and `CONTRIBUTING.md`.

### Step R5

- Checked: all eight reviewer personas (`QA/QC`, `Testing and regression`, `UI/UX`, `Architect`, `Software engineer`, `Power user`, `Novice`, `Stakeholder`) per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`.
- Findings surfaced across personas: Software Engineer and Architect caught the `load_settings` `_initial_field_values` ordering trap, missing `Set` import, symlink guard, and canonical `_flatten_leaves` reuse (`PR-001`); Testing and Regression and QA/QC caught the Python 3.8–3.10 `tomllib` test crash and untested existing-`.pubrun.toml` branch (`PR-001`), missing `home-user` and hyphenated hostname boundary tests (`PR-002`), and missing CI `mypy` checks, false `--check --all` claim, and test-name pinning (`PR-003`); Novice/UI-UX caught unexpanded acronyms and diagram/text drift (`PR-004`).

### Step R6

- Checked: decomposition and splitting against `IPD-Z603` (5 E-items, 4 `Scope-Paths`, 3 task groups, `- Size assessment: standard`).
- Assessed: `43qis-fus22` is already Order 08 (final child) of Set `a1130-bugs` (orchestrator `37vip-xuh26`). Each E-item is one focused, right-sized pass (E-01 TUI config save, E-02 sanitizer line endings, E-03 sanitizer regex boundaries, E-04 targeted tests, E-05 whole-Set verification). No split is needed or recommended.

### Step R7

- Checked: Set `a1130-bugs` orchestrator `.aw/records/plans/pending/20261130-a1130-bugs-00-37vip-xuh26-fix-verified-correctness-bugs-found-by-the-2026-11-30-bugs-a.ipd.md` (child table row 08, completion criteria row 8, cross-IPD validation, union `Scope-Paths`) and sibling plans `69wuq-teb39`, `61gob-gez53`, `20neg-kod87`, `69reg-tof18`, `88pod-xeb14`, `35ges-qow43`, and `86nih-woc60` (all `reviewed` / `go-pending-approval`).
- Verified: `43qis-fus22`'s `- Scope-Paths:` (4 files) are strictly disjoint from all 7 siblings and match the final 4 paths in `37vip-xuh26`'s union; `- Item-Dependencies:` matches row 08 of `37vip-xuh26` verbatim; and adding `mypy --python-version 3.10` and the CI PEP 561 check to `E-05` is a strict superset consistent with `37vip-xuh26`'s whole-Set verification contract. Zero cross-plan conflicts.

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (all three entries carry explicit `- Carrier-Declined:` declarations), and findings `PR-001`..`PR-004` (all Low Remediation Risk and fixed in place from repository evidence). Zero blocking open questions, zero irreversible self-resolved decisions, and zero human escalations remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r4-engineering.md` A Correctness & E Testing / `r1-references.md` / `r5-personas.md` | `.aw/records/plans/pending/20261130-a1130-bugs-08-43qis-fus22-fix-tui-config-save-path-sanitizer-and-run-whole-set-verific.ipd.md:53-58` (`E-01`) vs `src/pubrun/tui/widgets/config.py:13,208-209,323,419-429,463-507`, `src/pubrun/config.py:311` (`_flatten_leaves`), `tests/test_tui_bugs.py:1-25` | Four `E-01` defects: (1) Change 2 instructed computing `self._dotconfig_keys` "after `resolve_config_with_provenance()`" using the keys of `_initial_field_values`, but `_initial_field_values` is empty until lines 419-429 (end of `load_settings`), which would leave `_dotconfig_keys` empty on initial mount; (2) E-01's test parsed `.pubrun.toml` with `tomllib`, but `tests/test_tui_bugs.py` lacks a Python 3.8–3.10 `tomli` fallback import (crashing CI on 3.8–3.10); (3) Change 2 omitted `not target_path.is_symlink()` and `OSError` guards, canonical `_flatten_leaves` reuse, and `Set` typing import; (4) no test covered an existing `.pubrun.toml` alongside `.config/pubrun/config.toml`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Revised `E-01`, `## Project conventions`, `## Required tests / validation`, and `V-01` to compute `self._dotconfig_keys` after `self._initial_field_values` is assigned at the end of `load_settings`, reuse `src/pubrun/config.py::_flatten_leaves` with symlink/`OSError`/`TOMLDecodeError` guards, import `Set` from `typing`, add the Python 3.8–3.10 `tomllib`/`tomli` import in `tests/test_tui_bugs.py`, and add the existing-`.pubrun.toml` + `.config/pubrun/config.toml` Save test (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | `r3-security.md` / `r4-engineering.md` E Testing / `r5-personas.md` | `.aw/records/plans/pending/20261130-a1130-bugs-08-43qis-fus22-fix-tui-config-save-path-sanitizer-and-run-whole-set-verific.ipd.md:74-83,170-173` (`E-03`, `V-03`) vs `scripts/sanitize_paths.py:245-261` (`build_rules`) | `E-03` anchors `home-user` in `build_rules` (which runs before `home-any` in `DEFAULT_RULESETS`) and adds `-` to hostname lookarounds, yet its planned tests exercised only `home-any` and non-hyphenated hostname tokens. A missed lookbehind on `home-user` or a broken `-` boundary would pass every E-03 test. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `home-user` negative/positive left-boundary tests (`HOME=/home/tester` against URL/deeper-path negatives and `(/home/tester/x)` / `file:///home/tester/x` positives) and hyphenated/delimited hostname assertions (`pre-build`, `build-server`, `user@node1.example.org`) to `E-03`, `## Required tests / validation`, and `V-03`, and updated the Goal Mermaid label to include `home-user` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing / `r7-cross-plan.md` | `.aw/records/plans/pending/20261130-a1130-bugs-08-43qis-fus22-fix-tui-config-save-path-sanitizer-and-run-whole-set-verific.ipd.md:93-101,141-147,160-184` (`E-05`, `## Required tests / validation`, `V-01`..`V-05`) vs `.github/workflows/ci.yml:257-268` | Three verification gaps: (1) `E-05` omitted `mypy --python-version 3.10` and the CI PEP 561 `--strict --no-implicit-reexport` mode-submodule check; (2) `E-05` item 3 falsely claimed `--check --all` exiting 0 proves E-03 did not stop rules from finding real leaks (it proves zero false positives/errors on tracked files; unit tests prove positive detection); (3) `V-01`..`V-03` treated exact existing test function names and counts as binding bars, and `E-05`/`V-05` lacked explicit execution-time re-derivation for test and `mypy` file counts. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added both missing CI `mypy` checks to `E-05`, `## Project conventions`, `## Required tests / validation`, and `V-05`; corrected the `--check --all` wording; and rewrote `V-01`..`V-03` and `E-05`/`V-05` around pinned behaviors with non-binding test pointers and execution-time count re-derivation (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11, 12 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-a1130-bugs-08-43qis-fus22-fix-tui-config-save-path-sanitizer-and-run-whole-set-verific.ipd.md:18,27-41,98-99,110,118,195` | Line 18 carried legacy `.agents/workflows/` fallback boilerplate; `TUI`, `CI`, `IP`, `IPD`, `CRLF`, `LF`, `URL`, `CLI`, `OS`, and `QA` were unexpanded on first prose use; line 110 recommended dotted `module.function` instead of `path::Symbol`; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 18, expanded acronyms on first prose use, standardized code citations to `path::Symbol`, aligned the Mermaid diagram E-03 label, and added `Never hand-roll git mv to executed/.` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (`after resolve_config_with_provenance()` ordering trap, bare `tomllib` import, untested `home-user` boundary, missing CI `mypy` checks, false `--check --all` claim, legacy `.agents/workflows/` boilerplate, dotted `module.function` guidance) and zero new questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
