---
subject: 86bab-bax99
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/86bab-bax99.jsonl; use aw show 86bab-bax99; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 86bab-bax99

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-docs-02-86bab-bax99-fix-cli-reference-non-interactive-filter-show-exit-code-and.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 18 carried legacy `.agents/workflows/` fallback boilerplate; line 81 contradicted `E-05` by claiming the plan changes only behavior `--help` does not cover; line 84 recommended dotted `module.function` citations instead of `path::Symbol`; `CLI`, `CI`, and `TTY` were unexpanded at first prose use; and several citations in `E-04`, `E-05`, `## Findings`, `V-01`, and `V-03` used bare names instead of `path::Symbol` (`PR-004`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 18 (now line 20) | Included legacy `.agents/workflows/` fallback parenthetical | Clean technical-writing standard pointer | Remove unnecessary boilerplate (`PR-004`) |
| `## Goal`, `E-01`..`E-05`, `## Project conventions discovered`, `## Findings`, `V-01`, `V-03` | Unexpanded `CLI`, `CI`, `TTY`; line 81 contradicted `E-05`; line 84 recommended `module.function`; bare symbol citations | Expanded acronyms on first prose use; clarified line 81 (`docs/cli.md` only, no `--help` edits); standardized citations to `path::Symbol` and `path#Heading text` | `p-proofread.md` Section 11.1 and technical writing Reqs 1, 11 (`PR-004`) |
| `## Concern`, `E-04`, `## Findings` (`CLI-05`), `V-04` | Claimed exit `126` applies only to `pubrun exec` and that `pubrun run` always exits `127` for non-executable files and directories | Documented `pubrun exec` (`resolve_executable` always exits `126`) vs `pubrun run` (`except IsADirectoryError:` exits `126`; `except (FileNotFoundError, PermissionError):` exits `127`, covering non-executable files and directories on platforms such as Linux where `execve` reports `EACCES`) | Match `src/pubrun/__main__.py::_main_impl:6636-6641` and `src/pubrun/exec_wrapper/identity.py::resolve_executable:272-331` (`PR-001`) |
| `E-01`, `E-02`, `E-04`, `## Findings` (`CLI-07`, `CLI-10`), `V-01`, `V-02` | Omitted that `combined` > 500 MB on a non-interactive stream requires both `--force` and `-y`/`--yes`; omitted `-S`/`--not-status` invalid-status exit `1` | Added the `> 500 MB` non-interactive `--force` + `-y`/`--yes` note to `E-01`/`V-01` and added `-S`/`--not-status` to `E-02`, `E-04`, `CLI-10`, and `V-02` | Match `src/pubrun/__main__.py::_run_combined:4420-4433` and `src/pubrun/status.py::filter_runs:1112-1115` (`PR-002`) |
| `## Required tests / validation`, `V-01` | `E-03` probe lacked `PUBRUN_IMPORT_MODE=auto`; table and link checks referenced `51wep-ros36` instead of being runnable inline; `V-01` described temp-dir probe in prose | Added `PUBRUN_IMPORT_MODE=auto` to the `E-03` probe; inlined the verified `51wep-ros36` table (`mismatched=0`) and link (`broken=0`) scripts; added a self-contained non-interactive `clean` probe command with cleanup | Prevent user-config interference and make validation self-contained (`PR-003`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-a1130-docs-02-86bab-bax99-fix-cli-reference-non-interactive-filter-show-exit-code-and.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:` (1 path), and Set `a1130-docs` orchestrator `63giz-fub32`.
1. No. Updates `docs/cli.md` only to match shipped CLI behavior; no spec, CLI option, output format, or configuration key changes.
2. No. Touches no code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. No. Contains 5 E-items in 1 task group and 1 `Scope-Path` (`Size assessment: standard`).
4. Yes. `- Scope-Paths:` lists `docs/cli.md`.
5. Yes (bounded). Incorrect exit codes, non-interactive refusal rules, or regex filter rules in `docs/cli.md` break CI pipelines and scripts written against the CLI reference.

AW-TIER: standard

### Step R1

- Checked: `docs/cli.md` (`### Selecting a run` lines 50-75, `### Standard run filters` lines 76-92, `### \`cite\`` lines 142-158, `### \`clean\`` lines 549-582, `### \`combined\`` lines 583-614, `### \`diff\`` lines 615-678, `### \`show\`` lines 779-868, `### \`run\`` lines 1008-1035, `### \`--create-config [DEST]\`` lines 1190-1201, `## Exit Codes` lines 1233-1252), `src/pubrun/__main__.py` (`_is_non_interactive_stdin` line 68, `_run_diff` lines 1200-1310, `_run_clean` lines 4288-4328, `_run_combined` lines 4345-4480, `_SubcommandAwareArgumentParser.error` lines 5315-5350, `cite_parser` lines 5414-5425, `show` routing lines 6165-6260, `run` exit codes lines 6597-6665, `--create-config` lines 6679-6688), `src/pubrun/status.py` (`_validate_status_tokens` lines 50-58, `_validate_limit` lines 62-68, `_parse_older_than_days` lines 1058-1066, `filter_runs` lines 1092-1209, `find_run` lines 1622-1710), `src/pubrun/exec_wrapper/identity.py` (`resolve_executable` lines 272-331), executed plan `51wep-ros36` (lines 186-230), orchestrator `63giz-fub32`, sibling `84qof-dak40`, and Set `a1130-bugs` plan `35ges-qow43`.
- Found: `E-04` missed the `except IsADirectoryError: sys.exit(126)` branch in `src/pubrun/__main__.py::_main_impl:6639-6641` (`PR-001`), and `E-01`/`E-02` omitted the `combined` > 500 MB `--force` + `-y` interaction and `-S`/`--not-status` invalid-status exit `1` (`PR-002`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, exit 0, 2 info-only `IPD-C802` advisories on standard boilerplate line 160), 1:1 E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), `- Scope-Paths:` (`docs/cli.md`), `- Item-Dependencies: none`, runtime-demonstration reachability (`V-01` cites `src/pubrun/__main__.py::_run_clean`, `V-03` cites `src/pubrun/__main__.py::_main_impl`, both reachable by construction), table-width script (`mismatched=0` on `docs/cli.md`), link-and-anchor script (`broken=0` on `README.md docs/*.md`), and S7 execution contract (all 5 clauses present and compliant).
- Found: `E-03` probe lacked `PUBRUN_IMPORT_MODE=auto` against user-config interference, table/link scripts were not inlined, and `V-01`'s `clean` probe was described in prose rather than a self-contained command (`PR-003`).

### Step R3

- Checked: security and privacy across `E-01`..`E-05` (full form).
- Verified: plan edits `docs/cli.md` only; documenting fail-closed non-interactive refusals (`clean`, `combined`, `--create-config`) prevents accidental destructive runs or hung CI jobs; `V-05` runs `python3 scripts/sanitize_paths.py --check --all` to guard against machine-local path or hostname leaks.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync) plus Set `a1130-docs` orchestrator `63giz-fub32`, sibling `84qof-dak40`, and cross-set coordination with `35ges-qow43` (`E-03` cleanly handles both pre- and post-`35ges-qow43` execution via live probe).
- Verified: all 5 E-items are right-sized, cohesive, and executable in focused passes without splitting; zero file overlap with any sibling plan.

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (carries `- Carrier: 35ges-qow43` and `- Carrier-Evidence:`), and findings `PR-001`..`PR-004` (all Low Remediation Risk and fixed in place). Zero blocking open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | `r1-references.md` / `r4-engineering.md` A Correctness | `.aw/records/plans/pending/20261130-a1130-docs-02-86bab-bax99-fix-cli-reference-non-interactive-filter-show-exit-code-and.ipd.md:62-63,93,178` (`E-04`, `## Findings` `CLI-05`, `V-04`) vs `src/pubrun/__main__.py::_main_impl:6636-6641` and `src/pubrun/exec_wrapper/identity.py::resolve_executable:272-331` | `E-04` and `V-04` claimed exit `126` applies only to `pubrun exec` and that `pubrun run` exits `127` for both non-executable files and directories. In fact, `_main_impl` has an explicit `except IsADirectoryError: sys.exit(126)` branch at lines 6639-6641 alongside `except (FileNotFoundError, PermissionError): sys.exit(127)` at lines 6636-6638 (POSIX `execve` raises `PermissionError`/`EACCES` on Linux/macOS for both non-executable files and directories). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `- Concern:`, `E-04` (`126` and `127` rows), `## Findings` (`CLI-05`), and `V-04` so `126` leads with `pubrun exec` (`resolve_executable`) and accurately documents `pubrun run`'s `IsADirectoryError` (`126`) vs `PermissionError` (`127`, including Linux directories) behavior (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r1-references.md` / `r4-engineering.md` A Correctness | `.aw/records/plans/pending/20261130-a1130-docs-02-86bab-bax99-fix-cli-reference-non-interactive-filter-show-exit-code-and.ipd.md:40,48,64` (`E-01`, `E-02`, `E-04`) vs `src/pubrun/__main__.py::_run_combined:4420-4433` and `src/pubrun/status.py::filter_runs:1104-1120` | Two behavioral omissions: (1) in `_run_combined`, the `> 500 MB` (`--force`) check runs before the `> 250 MB` (`-y`/`--yes` / non-interactive refusal) check, so non-interactive runs above 500 MB require both `--force` and `-y`/`--yes` (`--force` alone still exits `1`); (2) `filter_runs` validates `-S`/`--not-status` with `_validate_status_tokens` too (exiting `1` on an unknown status), but `E-02` and `E-04` named only `-s`, `-n`, and `--older-than`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added the `> 500 MB` non-interactive `--force` + `-y`/`--yes` requirement to `E-01`/`V-01`/`CLI-07`, and added `-S`/`--not-status` alongside `-s`/`--status` in `E-02`, `E-04`, `CLI-10`, and `V-02` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing | `.aw/records/plans/pending/20261130-a1130-docs-02-86bab-bax99-fix-cli-reference-non-interactive-filter-show-exit-code-and.ipd.md:128-132,146-147,163` (`## Required tests / validation`, `V-01`) | Three validation gaps: (1) the `E-03` probe ran `python3 -c 'import pubrun'` without `PUBRUN_IMPORT_MODE=auto`, so a user config setting `[imports].mode = "noauto"` prevents run creation and breaks all four probes; (2) the table-width and link-check items referenced `51wep-ros36` instead of providing inline runnable commands; (3) `V-01`'s non-interactive `clean` probe described its temp directory in prose rather than a self-contained command with cleanup. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `PUBRUN_IMPORT_MODE=auto` to the `E-03` probe, inlined the verified `51wep-ros36` table-width (`mismatched=0`) and link-check (`broken=0`) scripts in `## Required tests / validation`, and added a self-contained `clean` probe command with cleanup for `V-01` (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 | `.aw/records/plans/pending/20261130-a1130-docs-02-86bab-bax99-fix-cli-reference-non-interactive-filter-show-exit-code-and.ipd.md:18,28,40,62,72,81,84,93,95,97,99,100,163,173` | Line 18 carried legacy `.agents/workflows/` boilerplate; line 81 contradicted `E-05` (`pubrun diff --help` and `cite_parser` defaults); line 84 recommended dotted `module.function` instead of `path::Symbol`; `CLI`, `CI`, and `TTY` were unexpanded on first prose use; and several citations used bare names instead of `path::Symbol`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 18, rewrote line 81 accurately, updated line 84 to `path::Symbol` / `path#Heading text` / `` `path` "text" ``, expanded acronyms on first prose use, and standardized all code citations throughout the plan (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan (lines 1-252) and confirmed zero stale wording (no unqualified `126` exclusion of `pubrun run`, no missing `> 500 MB` `-y` note or `-S` filter validation, no legacy `.agents/workflows/` boilerplate, no contradictory line 81 claim) and zero new open questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
