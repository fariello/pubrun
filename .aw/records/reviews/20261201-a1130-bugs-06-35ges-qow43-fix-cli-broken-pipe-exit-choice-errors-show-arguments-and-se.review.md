---
subject: 35ges-qow43
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/35ges-qow43.jsonl; use aw show 35ges-qow43; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 35ges-qow43

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-06-35ges-qow43-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 18 carried legacy `.agents/workflows/` fallback boilerplate; key acronyms (`CLI`, `POSIX`, `UX`, `CI`, `QA`) were unexpanded on first prose use; line 104 recommended dotted `module.function` citations instead of `path::Symbol`; and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-004`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 18 | Included legacy `.agents/workflows/` fallback path parenthetical | Clean technical-writing standard pointer | Remove unnecessary boilerplate (`PR-004`) |
| `## Goal`, `E-01`..`E-05`, `## Project conventions`, `## Findings`, `## Proposed changes` | Unexpanded `CLI`, `POSIX`, `UX`, `CI`, `QA`; dotted `module.function` citations | Expanded acronyms on first prose use; standardized code citations to `path::Symbol` | `p-proofread.md` Section 11.1 and technical writing Reqs 1, 11 (`PR-004`) |
| `E-01`, `V-01`, `## Proposed changes` | Inner `finally` flushed `sys.stdout` whenever `sys.stdout is not None` without checking `closed` | Added `not getattr(sys.stdout, "closed", False)` guard | Prevents `ValueError` on an already-closed stream from masking an exit (`PR-002`) |
| `E-03`, `V-03`, `## Proposed changes` | Printed `Multiple sections specified: '<first>' and '<extra>'` whenever `config_extra in SHOW_SECTIONS` even if neither `run_dir` nor `section` was a section keyword; hardcoded section list string | Computed `_first_sec` and required `_extra in SHOW_SECTIONS and _first_sec is not None` (formatting `', '.join(SHOW_SECTIONS)` dynamically), falling through to `Unexpected extra argument` otherwise; added `show 1 bogus logs` test | Prevents bogus `'None'` section error on inputs like `show 1 bogus logs` (`PR-001`) |
| `E-04`, `V-04`, `## Required tests / validation` | Left unused `from pathlib import Path` import unmentioned; tests only covered `find_local_config_dir() is None`, not `_allow_dotconfig_in_dir(...) is False` when `home/.pubrun.toml` exists | Noted dropping unused `from pathlib import Path` import and added test with valid `home/.pubrun.toml` + malformed `home/.config/pubrun/config.toml` | Ensures clean imports and covers both branches of `_config_file_findings` (`PR-002`) |
| `E-05`, `## Required tests / validation`, `V-01`..`V-05` | Omitted `mypy --python-version 3.10`, `<N>` re-derivation, and post-push 3-OS CI-matrix note; `V-01`..`V-04` treated existing test function names as binding bars | Added `mypy --python-version 3.10`, `<N>` re-derivation, and post-push CI-matrix note; rewrote `V-01`..`V-04` around pinned behaviors with non-binding test-name pointers | `.github/workflows/ci.yml:259-260`, `r2-executability.md`, and `AGENTS.md` (`PR-003`) |
| `## Approval and execution gate` (clause 5) | Did not explicitly forbid hand-rolled `git mv` | Added explicit `Never hand-roll git mv to executed/.` | Plan Review S7 execution contract (`PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-06-35ges-qow43-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:` (4 paths), and Set `a1130-bugs` orchestrator `37vip-xuh26`.
1. Yes. Changes public CLI exit codes and error messages for text commands on closed stdout pipes (`120` -> `0`), invalid `choices=` subparser options, extra third positionals to `pubrun show`/`report` (`0` -> `2`), and `pubrun self-check --strict` config findings when `cwd == HOME` with `XDG_CONFIG_HOME` elsewhere.
2. No. Does not touch secret redaction, commits, worktree isolation, merges to main, or sandbox policy.
3. No. Contains 5 E-items across 3 task groups and 4 `Scope-Paths` (`Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists all 4 files (`src/pubrun/__main__.py`, `src/pubrun/report/checks.py`, `tests/test_cli_negative_paths.py`, `tests/test_checks_commands.py`).
5. No. Each change is localized and cleanly reversible, with strong regression coverage across CLI negative-path and self-check tests.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/__main__.py` (`main`, `_main_impl`, `_SubcommandAwareArgumentParser.error`, all `add_subparsers` and `choices=` definitions, `show`/`report` `config_extra` routing lines 6160-6300), `src/pubrun/report/json_output.py` (`_is_broken_pipe_error`, `_neutralize_broken_stdout`, `emit_json`), `src/pubrun/report/checks.py` (`_config_file_findings`, `_install_health_findings`), `src/pubrun/config.py` (`get_global_config_dir`, `_safe_home_dir`, `_allow_dotconfig_in_dir`, `_dir_has_local_config`, `find_local_config_dir`, `_load_local_config_from_dir`), `docs/cli.md:798`, `.github/workflows/ci.yml:258-264`, `tests/test_cli_negative_paths.py`, `tests/test_checks_commands.py`, `tests/test_report_checks_bugs.py`, and `tests/test_cli_diff_bugs.py`.
- Verified: every cited file, symbol, doc quote, and existing test exists and matches the plan's description. Confirmed `_neutralize_broken_stdout` leaves `sys.stdout` flushable (redirected to `os.devnull` or `io.StringIO()`), confirmed all `choices=` arguments live on subparsers and only `roots` has nested subparsers (`metavar="<action>"`), and confirmed `get_global_config_dir()` honors `APPDATA` on Windows and `XDG_CONFIG_HOME` on Linux/macOS.

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 0 findings), 1:1 E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), `- Scope-Paths:` (4 paths), `- Item-Dependencies: none`, runtime-demonstration reachability (`V-01` names `src/pubrun/__main__.py::main`), live-artifact/test-name convention, CI `typecheck` commands, and S7 execution contract.
- Found: `E-05`/`V-05` omitted `mypy --python-version 3.10`, `<N>` re-derivation, and the post-push 3-OS CI-matrix note; `V-01`..`V-04` treated existing test function names as binding bars (`PR-003`); and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-004`).

### Step R3

- Checked: security and privacy across `E-01`..`E-05` (full form).
- Verified: `E-04` aligns `self-check` with `config.py`'s home-directory boundary guard (`_allow_dotconfig_in_dir`), preventing spurious reads of `~/.config/pubrun/config.toml` as local project config; `E-01`..`E-03` touch CLI argument parsing and stdout flushing only without exposing secrets or weakening trust boundaries.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync) plus Set `a1130-bugs` orchestrator `37vip-xuh26` alignment (zero file overlap with siblings; Order 08 `43qis-fus22` depends on `executed:35ges-qow43`).
- Found: `E-03` `'None'` section-message bug on `show 1 bogus logs` (`PR-001`), `E-01` closed-stdout guard and `E-04` unused `Path` import / missing `_allow_dotconfig_in_dir` branch test (`PR-002`), and `E-05`/`V-01`..`V-05` verification gaps (`PR-003`). All fixed in place. Confirmed `docs/cli.md:798` already promises exit `2` for unknown or duplicate sections, so no doc change is required.

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (both entries carry explicit `- Carrier-Declined:` declarations), and findings `PR-001`..`PR-004` (all Low Remediation Risk and fixed in place). Zero blocking open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r4-engineering.md` A Correctness & D Anti-regression | `.aw/records/plans/pending/20261130-a1130-bugs-06-35ges-qow43-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md:71` (`E-03`) vs `src/pubrun/__main__.py:6177-6242` | `E-03` branched on `if config_extra in SHOW_SECTIONS:` to print `Multiple sections specified: '<first>' and '<extra>'` without verifying that either `run_dir` or `section` is in `SHOW_SECTIONS`. For inputs like `show 1 bogus logs` or `show config default logs`, `<first>` is `None`, emitting a bogus `Multiple sections specified: 'None' and 'logs'` error even though only one section keyword was passed. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required computing `_first_sec = _rd if _rd in SHOW_SECTIONS else (_sec if _sec in SHOW_SECTIONS else None)` and emitting `Multiple sections specified` only when `_extra in SHOW_SECTIONS and _first_sec is not None` (with dynamic `', '.join(SHOW_SECTIONS)`), falling through to `Unexpected extra argument` otherwise; added `show 1 bogus logs` to `E-03` and `V-03` (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r4-engineering.md` A Correctness & E Testing | `.aw/records/plans/pending/20261130-a1130-bugs-06-35ges-qow43-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md:53,83-86` (`E-01`, `E-04`) vs `src/pubrun/__main__.py:5282-5300` and `src/pubrun/report/checks.py:121-158` | Two gaps: (1) `E-01` flushed `sys.stdout` in `main()`'s `finally` whenever `sys.stdout is not None` without checking `not getattr(sys.stdout, "closed", False)`, risking `ValueError` on an already-closed stream masking an exit; (2) `E-04` dropped `Path.cwd()` without noting removal of the now-unused `from pathlib import Path` import, and its tests only covered `find_local_config_dir() is None`, never exercising `_allow_dotconfig_in_dir(...) is False` when a valid `home/.pubrun.toml` exists alongside a malformed `home/.config/pubrun/config.toml`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added the `not getattr(sys.stdout, "closed", False)` guard in `E-01`/`V-01`, noted removing unused `from pathlib import Path` in `E-04`, and added the valid `home/.pubrun.toml` + malformed `home/.config/pubrun/config.toml` test case in `E-04`/`V-04` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing / `AGENTS.md` | `.aw/records/plans/pending/20261130-a1130-bugs-06-35ges-qow43-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md:92-96,138,153-176` (`E-05`, `## Required tests / validation`, `V-01`..`V-05`) vs `.github/workflows/ci.yml:258-264` and `AGENTS.md#Matrix-validation discipline` | `E-05`/`V-05` omitted `mypy --python-version 3.10`, `<N>` re-derivation on `mypy` output, and the post-push 3-OS CI-matrix note, and `V-01`..`V-04` treated existing test function names as binding bars instead of pinned behaviors re-derived at execution time. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `mypy --python-version 3.10`, `<N>` re-derivation, and the post-push 3-OS CI-matrix note to `E-05`, `## Required tests / validation`, and `V-05`, and rewrote `V-01`..`V-04` around pinned behaviors with non-binding test-name pointers (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-a1130-bugs-06-35ges-qow43-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md:18,27-32,54,61,100,104,110,188` | Line 18 carried legacy `.agents/workflows/` fallback boilerplate; `CLI`, `POSIX`, `UX`, `CI`, and `QA` were unexpanded at first prose use; line 104 recommended dotted `module.function` instead of `path::Symbol`; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 18, expanded acronyms on first prose use, standardized code citations to `path::Symbol`, and added explicit prohibition of hand-rolled `git mv` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (unguarded `config_extra in SHOW_SECTIONS`, missing `closed` guard, legacy `.agents/workflows/` boilerplate, missing `mypy --python-version 3.10`) and zero new questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
