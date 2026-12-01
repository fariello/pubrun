# IPD: Fix CLI reference non-interactive, filter, show, exit-code, and default-value drift

- Date: 2026-11-30
- Kind: child
- Concern: `docs/cli.md` omits that `clean`, `combined`, and `--create-config` refuse to prompt on a non-interactive stream (exit 1); describes `-f`/`-F` as a plain substring match when it is a case-insensitive regular expression that also matches the run label; claims `show` rejects any unknown or second section with exit 2 when a section after a run selector is silently ignored; attributes exit `126` to `pubrun run`; and omits several error exits, the `diff --export` file names, the `cite` default style, the unknown-command suggestion, and the recency-index range.
- Scope: `docs/cli.md`.
- Scope-Paths: docs/cli.md
- Item-Dependencies: none
- Status: to-review
- Work-Kind: chore
- Priority: medium
- Set: a1130-docs
- Order: 2
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: 0q73e8

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): Authored from /assess documentation
- 2026-11-30 /assess documentation (OpenCode Claude Opus 5.5): assessed; proposed 5 documentation fixes for 11 verified findings in `docs/cli.md`.
- 2026-11-30 draft (OpenCode Claude Opus 5.5): created.

## Goal

Make `docs/cli.md` describe what the CLI does when it cannot prompt, how run filters match, how `show` treats extra arguments, and which exit code each failure returns, so that scripts and CI jobs written from the reference behave as documented.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Fix `docs/cli.md`

Invariant for every E-item in this plan: do not add, remove, or change any Markdown heading line (`#` to `######`) in `docs/cli.md`. Several headings contain an em dash or a colon, and other files link to their anchors (for example `cli.md#inspect-post-hoc-run-diagnosis` and `cli.md#show-config-inspect-resolved-configuration`). Add no em dash (U+2014) or en dash (U+2013) to any added or edited line; `AGENTS.md` forbids them in user-facing prose.

- [ ] E-01 Document non-interactive refusals in `docs/cli.md`:
  - **`### \`clean\`: Run Cleanup`**, after the `**Interactive mode** (default)` paragraph: state that when stdin is not a terminal and neither `--yes` nor `--dry-run` is given, `clean` prints "Refusing to run interactive cleanup on a non-interactive stream" and exits `1` without deleting anything (`src/pubrun/__main__.py::_run_clean`, which calls `_is_non_interactive_stdin`).
  - **`### \`combined\`: Log Interleaver`**: state that above 250 MB of combined logs `combined` asks for confirmation unless `-y`/`--yes` is given, and on a non-interactive stream without `-y` it exits `1`; above 500 MB it exits `1` unless `--force` is given (`src/pubrun/__main__.py::_run_combined`).
  - **`### \`--create-config [DEST]\``**: state that with no `DEST` on a non-interactive stream it exits `1` instead of prompting, so scripts must pass `DEST` (observed: `pubrun --create-config </dev/null` exits `1`).
  - Depends on: none
  - Expected outcome: The three sections state the non-interactive exit-1 behavior that `_run_clean`, `_run_combined`, and `--create-config` show.
  - Execution state: pending

- [ ] E-02 Fix the `### Standard run filters` table and `### Selecting a run` table in `docs/cli.md`:
  - **`-f QUERY` and `-F QUERY` rows**: state that `QUERY` is a case-insensitive regular expression searched in the script name, arguments, run id, and run label; if `QUERY` is not a valid regular expression it falls back to a case-insensitive substring match (`src/pubrun/status.py::filter_runs`: `re.compile(filter_str, re.IGNORECASE)`, `except re.error`). Add one sentence telling users to escape regex metacharacters such as `.` or `+` when they mean them literally.
  - **`-s`, `-n`, and `--older-than` rows**: state that an unknown status, a negative `-n`, or an unparseable `AGE` exits `1` (observed: `pubrun status -s bogus`, `pubrun status -n -1`, and `pubrun status --older-than xx` each exit `1`).
  - **`**Recency index**` row**: replace "A bare positive integer (<= 999)." with "A bare positive integer up to the number of runs found." `src/pubrun/status.py::find_run` accepts any `n` with `1 <= n <= len(all_runs)` and has no 999 cap.
  - Depends on: E-01
  - Expected outcome: The filter and selector rows match `filter_runs`, `find_run`, and the observed exit codes.
  - Execution state: pending

- [ ] E-03 Fix the `show` section-extract bullet in `### \`show\`: Diagnostic Viewer`:
  - At execution time, first run these against a temporary output directory with one run in it and record each exit code: `pubrun show 1 bogus`, `pubrun show 1 env packages`, `pubrun show 1 env bogus`, `pubrun show env packages`. At assessment time they returned `2`, `0`, `0`, and `2`: after an explicit run selector plus one section, any further token is silently ignored.
  - Rewrite the sentence "Passing an unknown section or two section keywords exits `2`." to match the exit codes you observed. If they still match the assessment, say that a single unknown word after `RUN_DIR`, or two section keywords with no `RUN_DIR`, exits `2`, while extra words after `RUN_DIR SECTION` are ignored. If sibling Set `a1130-bugs` plan `ezehkk` ("show arguments") has landed and all four now exit `2`, leave the sentence as it is and record that in the V-item.
  - Depends on: E-02
  - Expected outcome: The section-extract bullet matches the exit codes observed on the code being documented.
  - Execution state: pending

- [ ] E-04 Fix the `## Exit Codes` table in `docs/cli.md`:
  - **`126` row**: change "For `pubrun run` and `pubrun exec`" to "For `pubrun exec`": `src/pubrun/exec_wrapper/identity.py` returns `126` for a directory or a file without execute permission, while `pubrun run` (`src/pubrun/__main__.py::_main_impl`, the `except (FileNotFoundError, PermissionError)` branch) exits `127` for both. Observed: `pubrun run ./noexec.sh` exits `127`, `pubrun exec ./noexec.sh` exits `126`.
  - **`127` row**: keep it, and add that `pubrun run` also returns `127` for a directory target.
  - **`1` row**: add `pubrun run` with no command after `--`, a non-interactive `clean`/`combined`/`--create-config` refusal (E-01), and an invalid `-s`, negative `-n`, or bad `--older-than` (E-02).
  - **`2` row**: add an unknown subcommand, and state that the error message ends with a "Did you mean: ...?" suggestion when a close match exists (observed: `pubrun stauts` prints "Did you mean: status?" and exits `2`).
  - Depends on: E-03
  - Expected outcome: Each exit-code row lists only the commands that return it, matching `_main_impl` and `identity.py`.
  - Execution state: pending

- [ ] E-05 Document defaults in `### \`diff\`: Semantic Comparison` and `### \`cite\`: Academic Citation`:
  - **`--export [txt\|json]` row**: state that it writes two files, `.pubrun_diff_A_<run>_clean.<fmt>` and `.pubrun_diff_B_<run>_clean.<fmt>`, into the current directory, and that the format defaults to `[diff].export_format` (default `txt`) (`src/pubrun/__main__.py::_run_diff`; `pubrun diff --help` says the same).
  - **`cite` synopsis**: add that `--style` defaults to `apa` (`cite_parser` `default="apa"`).
  - Depends on: E-04
  - Expected outcome: The `--export` row names the output files and default format, and `cite` names its default style.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids em and en dashes (U+2014, U+2013) in user-facing prose.
- Executed plan `pqcx6o` established the invariant that existing heading lines in `docs/cli.md` stay unchanged so cross-file anchors keep resolving, and wrote the shared `### Standard run filters` table that E-02 corrects.
- Every `--help` text matches `docs/cli.md` at assessment time; this plan changes only behavior the help text does not cover.
- No test under `tests/` reads `docs/cli.md`.
- Sibling Set `a1130-bugs` plan `ezehkk` ("Fix CLI broken-pipe exit, choice errors, show arguments, and self-check config") may change the `show` argument behavior E-03 documents; E-03 therefore documents observed behavior at execution time.
- Cite code by SYMBOL (`module.function`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Finding |
|---|---|---|---|---|---|
| CLI-02 | Medium | Low | CI operator | `docs/cli.md` `clean` vs `src/pubrun/__main__.py::_run_clean` | A cron or CI job running `pubrun clean` without `--yes` exits `1`; the docs say nothing about non-interactive use. |
| CLI-03 | Medium | Low | Operator | `### Standard run filters` vs `src/pubrun/status.py::filter_runs` | `-f`/`-F` is documented as substring "contain"; it is a case-insensitive regex that also searches `run_label`, so `-f train.v2` also matches `trainXv2`. |
| CLI-04 | Medium | Low | Operator | `show` section-extract bullet vs observed exit codes | Docs say an unknown or second section exits `2`; after a run selector, `pubrun show 1 env bogus` exits `0` and ignores `bogus`. |
| CLI-05 | Medium | Low | Operator | `## Exit Codes` `126` row vs `_main_impl` and `exec_wrapper/identity.py` | `126` is attributed to `pubrun run`; `run` returns `127` for a non-executable file or directory, and `run` with no command exits `1`. |
| CLI-06 | Low | Low | CI operator | `--create-config` section | No `DEST` on a non-interactive stream exits `1`; undocumented. |
| CLI-07 | Low | Low | Operator | `combined` section vs `_run_combined` | The 250 MB prompt refuses on non-TTY without `-y`, and over 500 MB without `--force` exits `1`; undocumented. |
| CLI-08 | Low | Low | Novice | `## Exit Codes` `2` row | An unknown command exits `2` with a "Did you mean" suggestion; not listed. |
| CLI-09 | Low | Low | Operator | `**Recency index**` row vs `find_run` | States a 999 cap that the code does not have. |
| CLI-10 | Low | Low | Operator | `## Exit Codes` `1` row | Invalid `-s`, negative `-n`, and bad `--older-than` exit `1`; not listed. |
| CLI-11 | Low | Low | Operator | `diff --export` row vs `_run_diff` | Does not name the two files written to the current directory or the `txt` default. |
| CLI-12 | Low | Low | Researcher | `cite` synopsis vs `cite_parser` | Does not state the `apa` default. |

## Proposed changes (ordered, validatable)

1. Document non-interactive refusals for `clean`, `combined`, and `--create-config` (E-01; Remediation Risk: Low).
2. Fix the `-f`/`-F` matching rule, invalid-filter exits, and recency-index range (E-02; Remediation Risk: Low).
3. Fix the `show` section-extract bullet to match observed behavior (E-03; Remediation Risk: Low).
4. Fix the `126`, `127`, `1`, and `2` exit-code rows (E-04; Remediation Risk: Low).
5. Document the `diff --export` output files and the `cite` default style (E-05; Remediation Risk: Low).

## Deferred / out of scope (with reason)

- Making `pubrun show RUN SECTION EXTRA` reject the extra word with exit `2`, and making an invalid option value such as `pubrun cite --style foo` report the bad option instead of "unknown command 'foo'": Remediation Risk Medium-High on Functionality, because both change CLI exit behavior. Carried by sibling Set `a1130-bugs`.
  - Carrier: ezehkk
  - Carrier-Evidence: .aw/records/plans/pending/20261130-a1130-bugs-06-ezehkk-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md

## Scope check

- Over-scope: none. Only `docs/cli.md` changes.
- Under-scope: none. `README.md` CLI statements are owned by sibling `wjwssz`.
- No other plan in Set `a1130-docs` declares `docs/cli.md`.
- Diagram (technical-writing requirement 12): not added. The steps are independent row and sentence edits with no flow or relationship to depict.

## Required tests / validation

- Diff inspection of `docs/cli.md`.
- Behavior probe for E-03 and the V-items. Run in a throwaway output directory and paste the output:

  ```sh
  export PUBRUN_OUTPUT_DIR="$(mktemp -d)"; PYTHONPATH=src python3 -c 'import pubrun'
  for a in "1 bogus" "1 env packages" "1 env bogus" "env packages"; do PYTHONPATH=src NO_COLOR=1 python3 -m pubrun show $a >/dev/null 2>&1; echo "show $a -> $?"; done
  rm -rf "$PUBRUN_OUTPUT_DIR"; unset PUBRUN_OUTPUT_DIR
  ```

- Dash check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- docs/cli.md | grep '^+' | grep -v '^+++' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?"
  ```

- Heading check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- docs/cli.md | grep -E '^[-+]#{1,6} '; echo "exit=$?"
  ```

- Table check. Reuse the table-width script from executed plan `pqcx6o` `## Required tests / validation` on `docs/cli.md`; it must print `mismatched=0`.
- Link and anchor check. Reuse the link script from executed plan `pqcx6o` on `README.md docs/*.md`; it must print `broken=0`.
- `python3 scripts/sanitize_paths.py --check --all` exits 0.

## Spec / documentation sync

- Pure documentation synchronization with shipped code; no runtime behavior changes. `docs/functional_spec.md` does not describe these exit codes. Sibling `wjwssz` fixes the README `clean` comment and selector paragraph with the same facts.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff -- docs/cli.md` hunks in the `clean`, `combined`, and `--create-config` sections, each stating the non-interactive exit `1`. Pasted output of `PYTHONPATH=src python3 -m pubrun clean </dev/null >/dev/null 2>&1; echo "clean=$?"` showing `clean=1`, run with `PUBRUN_OUTPUT_DIR` set to an empty temporary directory (code path `_run_clean`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff -- docs/cli.md` hunks for the `-f`/`-F` rows (naming regex, case-insensitive, run label, and the substring fallback), the invalid-filter exit sentence, and the recency-index row. Pasted output of `grep -n "<= 999" docs/cli.md; echo "exit=$?"` showing `exit=1`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output of the behavior probe in `## Required tests / validation` (code path `_main_impl` `show` handling), and the pasted `git diff -- docs/cli.md` hunk for the section-extract bullet; or, if all four probes print `2`, a statement that the sentence was left unchanged with the probe output as proof.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff -- docs/cli.md` hunk for `## Exit Codes` showing the `126` row limited to `pubrun exec`, the `127` row naming the `run` directory case, and the added `1` and `2` row entries. Pasted output of `grep -n "| \`126\` | For \`pubrun run\`" docs/cli.md; echo "exit=$?"` showing `exit=1`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted `git diff -- docs/cli.md` hunks for the `--export` row (both file names and the `txt` default) and the `cite` default. Pasted dash-check `exit=1`, heading-check `exit=1`, `mismatched=0`, `broken=0`, and `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` showing `exit=0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution begins only after a human approves this plan (`- Status: approved`). This assessment workflow does not execute the plan.

Execution contract:
1. Precondition: wait for human approval (`- Status: approved`). No blocking open questions exist.
2. Scope declaration: `- Scope-Paths:` declares the one path this plan changes. If an out-of-scope edit proves necessary, make it and justify it at finalize (`--scope-reason <path>=<why>`); acknowledge any declared path left unmodified (`--scope-ack`).
3. Validation honesty: run every command in `## Required tests / validation` after the final edit and paste the actual output into each `V-*` item. Never claim a check passed without pasting its output.
4. Commit discipline: commit through `aw commit 0q73e8 -- docs/cli.md`. Never use `git add -A` or raw `git commit`, and never push without explicit human instruction.
5. Lifecycle transition: the plan reaches `executed/` through `aw ipd finalize 0q73e8`, never a hand-run `git mv`. When a runner (`aw oc run` or `aw agy run`) drives execution, the runner finalizes; otherwise the executor runs it. Finalize only once every `E-*` is `performed`, every `V-*` is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`.
