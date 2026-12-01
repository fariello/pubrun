# IPD: Fix CLI reference non-interactive, filter, show, exit-code, and default-value drift

- Date: 2026-11-30
- Kind: child
- Concern: `docs/cli.md` omits that `clean`, `combined`, and `--create-config` refuse to prompt on a non-interactive stream (exit 1); describes `-f`/`-F` as a plain substring match when it is a case-insensitive regular expression that also matches the run label; claims `show` rejects any unknown or second section with exit 2 when a section after a run selector is silently ignored; attributes exit `126` unconditionally to `pubrun run`; and omits several error exits, the `diff --export` file names, the `cite` default style, the unknown-command suggestion, and the recency-index range.
- Scope: `docs/cli.md`.
- Scope-Paths: docs/cli.md
- Scope-Exceeded: .aw/records/backlog/open/20261201-93rlo1-01-93rlo1-fix-stale-ezehkk-carrier-evidence-in-236ru9.backlog.md (Filed defect-report backlog item 93rlo1 for stale pending Carrier-Evidence path in orchestrator 236ru9 per driver defect-report contract)
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: medium
- Set: a1130-docs
- Order: 2
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: 0q73e8

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 0q73e8 verified (set a1130-docs, attempt 1). [Scope reconciliation - out-of-scope .aw/records/backlog/open/20261201-93rlo1-01-93rlo1-fix-stale-ezehkk-carrier-evidence-in-236ru9.backlog.md: Filed defect-report backlog item 93rlo1 for stale pending Carrier-Evidence path in orchestrator 236ru9 per driver defect-report contract]
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-004
- 2026-12-01 to-review (aw set): Authored from /assess documentation
- 2026-11-30 /assess documentation (OpenCode Claude Opus 5.5): assessed; proposed 5 documentation fixes for 11 verified findings in `docs/cli.md`.
- 2026-11-30 draft (OpenCode Claude Opus 5.5): created.

## Goal

Make `docs/cli.md` describe what the Command-Line Interface (CLI) does when it cannot prompt, how run filters match, how `show` treats extra arguments, and which exit code each failure returns, so that scripts and Continuous Integration (CI) jobs written from the reference behave as documented.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Fix `docs/cli.md`

Invariant for every E-item in this plan: do not add, remove, or change any Markdown heading line (`#` to `######`) in `docs/cli.md`. Several headings contain an em dash or a colon, and other files link to their anchors (for example `cli.md#inspect-post-hoc-run-diagnosis` and `cli.md#show-config-inspect-resolved-configuration`). Add no em dash (U+2014) or en dash (U+2013) to any added or edited line; `AGENTS.md` forbids them in user-facing prose.

- [x] E-01 Document non-interactive refusals in `docs/cli.md`:
  - **`### \`clean\`: Run Cleanup`**, after the `**Interactive mode** (default)` paragraph: state that when stdin is not a terminal and neither `--yes` nor `--dry-run` is given, `clean` prints "Refusing to run interactive cleanup on a non-interactive stream" and exits `1` without deleting anything (`src/pubrun/__main__.py::_run_clean`, which calls `src/pubrun/__main__.py::_is_non_interactive_stdin`).
  - **`### \`combined\`: Log Interleaver`**: state that above 250 MB of combined logs `combined` asks for confirmation unless `-y`/`--yes` is given, and on a non-interactive stream without `-y`/`--yes` it exits `1`; above 500 MB it exits `1` unless `--force` is given, and because the 250 MB confirmation check still runs afterward, non-interactive runs above 500 MB require both `--force` and `-y`/`--yes` (`src/pubrun/__main__.py::_run_combined`).
  - **`### \`--create-config [DEST]\``**: state that with no `DEST` on a non-interactive stream it exits `1` instead of prompting, so scripts must pass `DEST` (`src/pubrun/__main__.py::_main_impl`; observed: `pubrun --create-config </dev/null` exits `1`).
  - Depends on: none
  - Expected outcome: The three sections state the non-interactive exit-1 behavior that `_run_clean`, `_run_combined`, and `--create-config` implement.
  - Execution state: performed

- [x] E-02 Fix the `### Standard run filters` table and `### Selecting a run` table in `docs/cli.md`:
  - **`-f QUERY` and `-F QUERY` rows**: state that `QUERY` is a case-insensitive regular expression searched in the script name, arguments, run id, and run label; if `QUERY` is not a valid regular expression it falls back to a case-insensitive substring match (`src/pubrun/status.py::filter_runs`: `re.compile(filter_str, re.IGNORECASE)`, `except re.error`). Add one sentence telling users to escape regex metacharacters such as `.` or `+` when they mean them literally.
  - **`-s`, `-S`, `-n`, and `--older-than` rows**: state that an unknown status in `-s`/`--status` or `-S`/`--not-status`, a negative `-n`/`--limit`, or an unparseable/negative `AGE` exits `1` (`src/pubrun/status.py::filter_runs`, `_validate_status_tokens`, `_validate_limit`, `_parse_older_than_days`; observed: `pubrun status -s bogus`, `pubrun status -n -1`, and `pubrun status --older-than xx` each exit `1`).
  - **`**Recency index**` row**: replace "A bare positive integer (<= 999)." with "A bare positive integer up to the number of runs found." `src/pubrun/status.py::find_run` accepts any `n` with `1 <= n <= len(all_runs)` and has no 999 cap.
  - Depends on: E-01
  - Expected outcome: The filter and selector rows match `filter_runs`, `find_run`, and the observed exit codes.
  - Execution state: performed

- [x] E-03 Fix the `show` section-extract bullet in `### \`show\`: Diagnostic Viewer`:
  - At execution time, first run the four-command probe in `## Required tests / validation` against a temporary output directory with one run in it and record each exit code: `pubrun show 1 bogus`, `pubrun show 1 env packages`, `pubrun show 1 env bogus`, `pubrun show env packages`. At assessment time they returned `2`, `0`, `0`, and `2`: after an explicit run selector plus one section, any further token is silently ignored.
  - Rewrite the sentence "Passing an unknown section or two section keywords exits `2`." to match the exit codes you observed. If they still match the assessment, say that a single unknown word after `RUN_DIR`, or two section keywords with no `RUN_DIR`, exits `2`, while extra words after `RUN_DIR SECTION` are ignored. If sibling Set `a1130-bugs` plan `ezehkk` ("Fix CLI broken-pipe exit, choice errors, show arguments, and self-check config") has landed and all four now exit `2`, leave the sentence as it is and record that in the V-item.
  - Depends on: E-02
  - Expected outcome: The section-extract bullet matches the exit codes observed on the code being documented.
  - Execution state: performed

- [x] E-04 Fix the `## Exit Codes` table in `docs/cli.md`:
  - **`126` row**: lead with `For \`pubrun exec\`,` stating that `pubrun exec` returns `126` when the target path is a directory or lacks execute permission (`src/pubrun/exec_wrapper/identity.py::resolve_executable`), and add that `pubrun run` returns `126` only when `subprocess.Popen` raises `IsADirectoryError` (`src/pubrun/__main__.py::_main_impl`, `except IsADirectoryError`); when `subprocess.Popen` raises `PermissionError` (`EACCES`, which occurs on Linux and macOS for non-executable files and directories), `pubrun run` exits `127` instead (observed: `pubrun run ./noexec.sh` exits `127`, `pubrun exec ./noexec.sh` exits `126`).
  - **`127` row**: keep it, and clarify that in `pubrun run` `PermissionError` from `subprocess.Popen` exits `127` for both a non-executable file and (on platforms such as Linux where `execve` reports `EACCES`) a directory target (`src/pubrun/__main__.py::_main_impl`, `except (FileNotFoundError, PermissionError)`).
  - **`1` row**: add `pubrun run` with no command after `--`, a non-interactive `clean`/`combined`/`--create-config` refusal or `combined` exceeding 500 MB without `--force` (E-01), and an invalid `-s`/`-S`, negative `-n`, or bad `--older-than` (E-02).
  - **`2` row**: add an unknown subcommand, and state that the error message ends with a "Did you mean: ...?" suggestion when a close match exists (`src/pubrun/__main__.py::_main_impl`, `_SubcommandAwareArgumentParser.error`; observed: `pubrun stauts` prints "Did you mean: status?" and exits `2`).
  - Depends on: E-03
  - Expected outcome: Each exit-code row matches `src/pubrun/__main__.py::_main_impl` and `src/pubrun/exec_wrapper/identity.py::resolve_executable`.
  - Execution state: performed

- [x] E-05 Document defaults in `### \`diff\`: Semantic Comparison` and `### \`cite\`: Academic Citation`:
  - **`--export [txt\|json]` row**: state that it writes two files, `.pubrun_diff_A_<run>_clean.<fmt>` and `.pubrun_diff_B_<run>_clean.<fmt>`, into the current directory, and that the format defaults to `[diff].export_format` (default `txt`) (`src/pubrun/__main__.py::_run_diff`; `pubrun diff --help` says the same).
  - **`cite` synopsis**: add that `--style` defaults to `apa` (`src/pubrun/__main__.py::_main_impl`, `cite_parser` `default="apa"`).
  - Depends on: E-04
  - Expected outcome: The `--export` row names the output files and default format, and `cite` names its default style.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `AGENTS.md` forbids em and en dashes (U+2014, U+2013) in user-facing prose.
- Executed plan `pqcx6o` established the invariant that existing heading lines in `docs/cli.md` stay unchanged so cross-file anchors keep resolving, and wrote the shared `### Standard run filters` table that E-02 corrects.
- This plan updates `docs/cli.md` only and changes no CLI `--help` text.
- No test under `tests/` reads `docs/cli.md`.
- Sibling Set `a1130-bugs` plan `ezehkk` ("Fix CLI broken-pipe exit, choice errors, show arguments, and self-check config") may change the `show` argument behavior E-03 documents; E-03 therefore documents observed behavior at execution time.
- Cite code by `path::Symbol`, Markdown headings by `path#Heading text`, or quoted text by `` `path` "text" ``, with a line number appended only as a hint and never alone (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence | Finding |
|---|---|---|---|---|---|
| CLI-02 | Medium | Low | CI operator | `docs/cli.md#clean: Run Cleanup` vs `src/pubrun/__main__.py::_run_clean` | A cron or CI job running `pubrun clean` without `--yes` exits `1`; the docs say nothing about non-interactive use. |
| CLI-03 | Medium | Low | Operator | `docs/cli.md#Standard run filters` vs `src/pubrun/status.py::filter_runs` | `-f`/`-F` is documented as substring "contain"; it is a case-insensitive regex that also searches `run_label`, so `-f train.v2` also matches `trainXv2`. |
| CLI-04 | Medium | Low | Operator | `docs/cli.md#show: Diagnostic Viewer` vs `src/pubrun/__main__.py::_main_impl` | Docs say an unknown or second section exits `2`; after a run selector, `pubrun show 1 env bogus` exits `0` and ignores `bogus` (until `ezehkk` lands). |
| CLI-05 | Medium | Low | Operator | `docs/cli.md#Exit Codes` `126` row vs `src/pubrun/__main__.py::_main_impl`, `src/pubrun/exec_wrapper/identity.py::resolve_executable` | `126` is attributed unconditionally to both `pubrun run` and `pubrun exec`; `pubrun run` exits `126` only on `IsADirectoryError` and exits `127` on `PermissionError` (non-executable files and directories where `execve` reports `EACCES`), and `run` with no command exits `1`. |
| CLI-06 | Low | Low | CI operator | `docs/cli.md#--create-config [DEST]` vs `src/pubrun/__main__.py::_main_impl` | No `DEST` on a non-interactive stream exits `1`; undocumented. |
| CLI-07 | Low | Low | Operator | `docs/cli.md#combined: Log Interleaver` vs `src/pubrun/__main__.py::_run_combined` | The 250 MB prompt refuses on a non-teletype (non-TTY) stream without `-y`/`--yes`, and over 500 MB without `--force` (plus `-y`/`--yes` non-interactively) exits `1`; undocumented. |
| CLI-08 | Low | Low | Novice | `docs/cli.md#Exit Codes` `2` row vs `src/pubrun/__main__.py::_main_impl` | An unknown command exits `2` with a "Did you mean" suggestion; not listed. |
| CLI-09 | Low | Low | Operator | `docs/cli.md#Selecting a run` `**Recency index**` row vs `src/pubrun/status.py::find_run` | States a 999 cap that the code does not have. |
| CLI-10 | Low | Low | Operator | `docs/cli.md#Exit Codes` `1` row vs `src/pubrun/status.py::filter_runs` | Invalid `-s`/`-S`, negative `-n`, and bad `--older-than` exit `1`; not listed. |
| CLI-11 | Low | Low | Operator | `docs/cli.md#diff: Semantic Comparison` `--export` row vs `src/pubrun/__main__.py::_run_diff` | Does not name the two files written to the current directory or the `txt` default. |
| CLI-12 | Low | Low | Researcher | `docs/cli.md#cite: Academic Citation` vs `src/pubrun/__main__.py::_main_impl` (`cite_parser`) | Does not state the `apa` default. |

## Proposed changes (ordered, validatable)

1. Document non-interactive refusals for `clean`, `combined`, and `--create-config` (E-01; Remediation Risk: Low).
2. Fix the `-f`/`-F` matching rule, invalid-filter exits, and recency-index range (E-02; Remediation Risk: Low).
3. Fix the `show` section-extract bullet to match observed behavior (E-03; Remediation Risk: Low).
4. Fix the `126`, `127`, `1`, and `2` exit-code rows (E-04; Remediation Risk: Low).
5. Document the `diff --export` output files and the `cite` default style (E-05; Remediation Risk: Low).

## Deferred / out of scope (with reason)

- Making `pubrun show RUN SECTION EXTRA` reject the extra word with exit `2`, and making an invalid option value such as `pubrun cite --style foo` report the bad option instead of "unknown command 'foo'": Remediation Risk Medium-High on Functionality, because both change CLI exit behavior. Carried by sibling Set `a1130-bugs`.
  - Carrier: ezehkk
  - Carrier-Evidence: .aw/records/plans/executed/20261130-a1130-bugs-06-ezehkk-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md

## Scope check

- Over-scope: none. Only `docs/cli.md` changes.
- Under-scope: none. `README.md` CLI statements are owned by sibling `wjwssz`.
- No other plan in Set `a1130-docs` declares `docs/cli.md`.
- Diagram (technical-writing requirement 12): not added. The steps are independent row and sentence edits with no flow or relationship to depict.

## Required tests / validation

- Diff inspection of `docs/cli.md`.
- Behavior probe for E-03 and the V-items. Run in a throwaway output directory and paste the output (`PUBRUN_IMPORT_MODE=auto` ensures a run is created regardless of any user config):

  ```sh
  export PUBRUN_OUTPUT_DIR="$(mktemp -d)"; PUBRUN_IMPORT_MODE=auto PYTHONPATH=src python3 -c 'import pubrun'
  for a in "1 bogus" "1 env packages" "1 env bogus" "env packages"; do PYTHONPATH=src NO_COLOR=1 python3 -m pubrun show $a >/dev/null 2>&1; echo "show $a -> $?"; done
  rm -rf "$PUBRUN_OUTPUT_DIR"; unset PUBRUN_OUTPUT_DIR
  ```

- Non-interactive `clean` probe (for V-01, code path `src/pubrun/__main__.py::_run_clean`). Must print `clean=1`:

  ```sh
  D="$(mktemp -d)"; PUBRUN_OUTPUT_DIR="$D" PYTHONPATH=src python3 -m pubrun clean </dev/null >/dev/null 2>&1; echo "clean=$?"; rm -rf "$D"
  ```

- Dash check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- docs/cli.md | grep '^+' | grep -v '^+++' | grep -nP '[\x{2013}\x{2014}]'; echo "exit=$?"
  ```

- Heading check. The command must print nothing and report `exit=1`:

  ```sh
  git diff -U0 -- docs/cli.md | grep -E '^[-+]#{1,6} '; echo "exit=$?"
  ```

- Table check (from executed plan `pqcx6o`). The command must print `mismatched=0`:

  ```sh
  python3 - docs/cli.md <<'PY'
  import re, sys, pathlib
  bad = 0
  for f in sys.argv[1:]:
      lines = re.sub(r"```.*?```", lambda m: "\n" * m.group(0).count("\n"), pathlib.Path(f).read_text(encoding="utf-8"), flags=re.S).split("\n")
      width = None
      for n, line in enumerate(lines, 1):
          s = line.strip()
          if not s.startswith("|"):
              width = None; continue
          cells = len(re.split(r"(?<!\\)\|", re.sub(r"`[^`]*`", "x", s).strip("|")))
          if width is None:
              width = cells
          elif cells != width:
              bad += 1; print("MISMATCH %s:%d header=%d row=%d" % (f, n, width, cells))
  print("mismatched=%d" % bad)
  PY
  ```

- Link and anchor check (from executed plan `pqcx6o`). The command must print `broken=0`:

  ```sh
  python3 - README.md docs/*.md <<'PY'
  import re, sys, pathlib
  def load(p):
      body = re.sub(r"```.*?```", "", p.read_text(encoding="utf-8"), flags=re.S)
      return body, {re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-") for h in re.findall(r"^#{1,6} +(.+?) *$", body, flags=re.M)}
  bad = 0
  for f in sys.argv[1:]:
      p = pathlib.Path(f); body, own = load(p)
      for t in re.findall(r"\]\(([^)\s]+)\)", body):
          if t.startswith(("http://", "https://", "mailto:")):
              continue
          path, _, anchor = t.partition("#")
          target = p.parent / path if path else p
          if path.startswith("file:") or not target.exists():
              bad += 1; print("BROKEN", f, t); continue
          if anchor and target.suffix == ".md" and anchor not in (own if not path else load(target)[1]):
              bad += 1; print("BROKEN", f, t)
  print("broken=%d" % bad)
  PY
  ```

- `python3 scripts/sanitize_paths.py --check --all` exits 0.

## Spec / documentation sync

- Pure documentation synchronization with shipped code; no runtime behavior changes. `docs/functional_spec.md` does not describe these exit codes. Sibling `wjwssz` fixes the `README.md` `clean` comment and selector paragraph with the same facts.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff -- docs/cli.md` hunks in the `clean`, `combined` (including the `> 500 MB` non-interactive `--force` + `-y`/`--yes` requirement), and `--create-config` sections, each stating the non-interactive exit `1`. Pasted output `clean=1` from the non-interactive `clean` probe in `## Required tests / validation` (code path `src/pubrun/__main__.py::_run_clean`).
  - Observed evidence:
    ```diff
    @@ -572,2 +574,4 @@ Running processes are never deleted, even if explicitly included in `--status`.

    +**Non-interactive mode:** when standard input (`stdin`) is not a terminal and neither `--yes` nor `--dry-run` is given, `clean` prints `"Refusing to run interactive cleanup on a non-interactive stream"` and exits `1` without deleting anything. Pass `--yes` to delete without prompting, or `--dry-run` to preview candidates.
    +
     **Example:**
    @@ -605,2 +609,3 @@ pubrun combined [RUN_ID ...] [--dir PATH] [--output FILE] [-y|--yes] [--force] [
     - If the logs lack timestamps (captured with `"basic"` console mode), it falls back to sequential concatenation and prints a warning.
    +- **Large log size thresholds and non-interactive streams:** when the combined logs exceed 250 MB, `combined` asks for confirmation unless `-y`/`--yes` is given, and on a non-interactive stream without `-y`/`--yes` it exits `1`. When the combined logs exceed 500 MB, `combined` exits `1` unless `--force` is given; because the 250 MB confirmation check still runs afterward, non-interactive runs above 500 MB require both `--force` and `-y`/`--yes`.

    @@ -1199,2 +1204,3 @@ pubrun --create-config .pubrun.toml       # Direct: writes to specified path
     - If no destination is given, an interactive prompt offers Local (`./.pubrun.toml`) or Global (`~/.config/pubrun/config.toml`).
    +- If no `DEST` is given on a non-interactive stream, `--create-config` exits `1` instead of prompting; scripts must pass `DEST` explicitly.
     - Refuses to overwrite an existing file.
    ```
    ```text
    $ D="$(mktemp -d)"; PUBRUN_OUTPUT_DIR="$D" PYTHONPATH=src python3 -m pubrun clean </dev/null >/dev/null 2>&1; echo "clean=$?"; rm -rf "$D"
    clean=1
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff -- docs/cli.md` hunks for the `-f`/`-F` rows (naming regex, case-insensitive, run label, and the substring fallback), the invalid-filter exit `1` documentation covering `-s`/`--status`, `-S`/`--not-status`, `-n`/`--limit`, and `--older-than`, and the recency-index row. Pasted output of `grep -n "<= 999" docs/cli.md; echo "exit=$?"` showing `exit=1`.
  - Observed evidence:
    ```diff
    @@ -56,3 +56,3 @@ Every command that takes a run (`show`/`report`, `res`/`cpu`/`mem`, `methods`, `
     |---|---|---|
    -| **Recency index** | `pubrun show 1` | `1` = most recent run, `2` = second most recent, and so on (1-based). A bare positive integer (<= 999). |
    +| **Recency index** | `pubrun show 1` | `1` = most recent run, `2` = second most recent, and so on (1-based). A bare positive integer up to the number of runs found. |
     | **Run id / prefix** | `pubrun show 8b9dc889` | The full run id or a unique leading prefix. |
    @@ -81,9 +81,9 @@ Commands that scan or select runs share a common set of run-filter flags:
     |---|---|
    -| `-f QUERY`, `--filter QUERY` | Include only runs whose script name, arguments, or run id contain `QUERY`. |
    -| `-F QUERY`, `--not-filter QUERY` | Exclude runs whose script name, arguments, or run id contain `QUERY`. |
    -| `-s STATUS`, `--status STATUS` | Include only runs with one of the comma-separated statuses (for example `completed,failed`). |
    -| `-S STATUS`, `--not-status STATUS` | Exclude runs with one of the comma-separated statuses. |
    -| `--older-than AGE` | Include only runs older than `AGE` (for example `7d`, `24h`, `30m`, `90s`, or `30` for 30 days). |
    +| `-f QUERY`, `--filter QUERY` | Include only runs where the case-insensitive regular expression (regex) `QUERY` matches the script name, arguments, run id, or run label. If `QUERY` is not a valid regex, `pubrun` falls back to a case-insensitive substring match. Escape regex metacharacters such as `.` or `+` when you mean them literally. |
    +| `-F QUERY`, `--not-filter QUERY` | Exclude runs where the case-insensitive regular expression (regex) `QUERY` matches the script name, arguments, run id, or run label. If `QUERY` is not a valid regex, `pubrun` falls back to a case-insensitive substring match. Escape regex metacharacters such as `.` or `+` when you mean them literally. |
    +| `-s STATUS`, `--status STATUS` | Include only runs with one of the comma-separated statuses (for example `completed,failed`). Passing an unknown status exits `1`. |
    +| `-S STATUS`, `--not-status STATUS` | Exclude runs with one of the comma-separated statuses. Passing an unknown status exits `1`. |
    +| `--older-than AGE` | Include only runs older than `AGE` (for example `7d`, `24h`, `30m`, `90s`, or `30` for 30 days). Passing an unparseable or negative `AGE` exits `1`. |
     | `--exit-code CODE` | Include only runs whose exit code equals the integer `CODE`. |
    -| `-n N`, `--limit N` | Limit selection to the `N` most recent matching runs. |
    +| `-n N`, `--limit N` | Limit selection to the `N` most recent matching runs. Passing a negative `N` exits `1`. |
    ```
    ```text
    $ grep -n "<= 999" docs/cli.md; echo "exit=$?"
    exit=1
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted output of the behavior probe in `## Required tests / validation` (code path `src/pubrun/__main__.py::_main_impl`), and the pasted `git diff -- docs/cli.md` hunk for the section-extract bullet; or, if all four probes print `2`, a statement that the sentence was left unchanged with the probe output as proof.
  - Observed evidence: Sibling Set `a1130-bugs` plan `ezehkk` has landed (in `.aw/records/plans/executed/`), and all four `show` behavior probes now exit `2`. Per E-03, the sentence `"Passing an unknown section or two section keywords exits \`2\`."` in `docs/cli.md` was left unchanged because it matches the observed behavior.
    ```text
    show 1 bogus -> 2
    show 1 env packages -> 2
    show 1 env bogus -> 2
    show env packages -> 2
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff -- docs/cli.md` hunk for `## Exit Codes` showing the `126` row leading with `pubrun exec` and noting `pubrun run` returns `126` only on `IsADirectoryError`, the `127` row clarifying `pubrun run` `PermissionError` (including directories where `execve` reports `EACCES`), and the added `1` and `2` row entries. Pasted output of `grep -n "| \`126\` | For \`pubrun run\`" docs/cli.md; echo "exit=$?"` showing `exit=1`.
  - Observed evidence:
    ```diff
    @@ -1239,7 +1245,7 @@ All seven read commands (`status`, `show`/`report`, `inspect`, `diff`, `methods`
     | `0` | Success (including valid zero-record `--jsonl` streams that write zero bytes to `stdout`) |
    -| `1` | Operational or data error (missing or corrupt manifest, invalid path, lock-only non-logs run, invalid `res --last` duration, config already exists, etc.), or a triggered `--strict` / `--fail-on` threshold on `inspect`, `rerun --preflight`, or `self-check` |
    -| `2` | Invalid command-line arguments or an unsupported flag combination: `--json` combined with `--jsonl`, `diff --json`/`--jsonl`/`--git-diff` with `--export`, `roots --json`/`--jsonl` with `add`/`remove`/`prune`, unknown or multiple `show` sections, `inspect --last-failed` with `RUN_DIR` or `-s`/`-S`, `status --all-roots` with `--dir` or `RUN_ID`, `status --job` with `RUN_ID`, a positional `RUN` selector combined with run-filter flags (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`, `-n`) on `status`, `show`/`report`, `inspect`, `rerun`, `methods`, or `res`/`resources`/`cpu`/`mem`, `rerun --strict`/`--fail-on`/`--json` without `--preflight`, or `pubrun exec` with a missing command, blank `--input`/`--output`, or invalid `--sample-interval` |
    +| `1` | Operational or data error (missing or corrupt manifest, invalid path, lock-only non-logs run, invalid `res --last` duration, config already exists, `pubrun run` with no command after `--`, non-interactive `clean`/`combined`/`--create-config` refusal, `combined` exceeding 500 MB without `--force`, or an invalid `-s`/`-S` status, negative `-n`/`--limit`, or unparseable/negative `--older-than`), or a triggered `--strict` / `--fail-on` threshold on `inspect`, `rerun --preflight`, or `self-check` |
    +| `2` | Invalid command-line arguments, an unknown subcommand (the error message ends with a `"Did you mean: ...?"` suggestion when a close match exists), or an unsupported flag combination: `--json` combined with `--jsonl`, `diff --json`/`--jsonl`/`--git-diff` with `--export`, `roots --json`/`--jsonl` with `add`/`remove`/`prune`, unknown or multiple `show` sections, `inspect --last-failed` with `RUN_DIR` or `-s`/`-S`, `status --all-roots` with `--dir` or `RUN_ID`, `status --job` with `RUN_ID`, a positional `RUN` selector combined with run-filter flags (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`, `-n`) on `status`, `show`/`report`, `inspect`, `rerun`, `methods`, or `res`/`resources`/`cpu`/`mem`, `rerun --strict`/`--fail-on`/`--json` without `--preflight`, or `pubrun exec` with a missing command, blank `--input`/`--output`, or invalid `--sample-interval` |
     | child exit code | For `pubrun run` and `pubrun exec`, returns the child process's exit code directly |
    -| `126` | For `pubrun run` and `pubrun exec`, the target path is a directory or lacks execute permission (non-executable) |
    -| `127` | For `pubrun run` and `pubrun exec`, the target command could not be found (or permission denied in `pubrun run`) |
    +| `126` | For `pubrun exec`, the target path is a directory or lacks execute permission (non-executable). `pubrun run` returns `126` only when `subprocess.Popen` raises `IsADirectoryError`; when `subprocess.Popen` raises `PermissionError` (`EACCES`, which occurs on Linux and macOS for non-executable files and directories), `pubrun run` exits `127` instead |
    +| `127` | For `pubrun run` and `pubrun exec`, the target command could not be found. In `pubrun run`, `PermissionError` from `subprocess.Popen` also exits `127` for both a non-executable file and (on platforms such as Linux where `execve` reports `EACCES`) a directory target |
     | `128+N` | For `pubrun run` and `pubrun exec`, the child process was terminated by POSIX signal `N` (for example `143` for `SIGTERM`, signal 15) |
    ```
    ```text
    $ grep -n '| `126` | For `pubrun run`' docs/cli.md; echo "exit=$?"
    exit=1
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted `git diff -- docs/cli.md` hunks for the `--export` row (both file names and the `txt` default) and the `cite` default. Pasted dash-check `exit=1`, heading-check `exit=1`, `mismatched=0`, `broken=0`, and `python3 scripts/sanitize_paths.py --check --all; echo "exit=$?"` showing `exit=0`.
  - Observed evidence:
    ```diff
    @@ -151,2 +151,4 @@ pubrun cite [--style apa|mla|chicago|bibtex]

    +When `--style` is omitted, it defaults to `apa`.
    +
     **Example:**
    @@ -644,3 +649,3 @@ pubrun diff [RUN_DIR_A [RUN_DIR_B]] [--dir PATH] [--json | --jsonl] [OPTIONS]
     | `--color` / `--no-color` | Force or disable ANSI color output |
    -| `--export [txt\|json]` | Export flattened key-value output for external diff tools (e.g., `meld`, VS Code); cannot be combined with `--json`, `--jsonl`, or `--git-diff` (exits `2`) |
    +| `--export [txt\|json]` | Export flattened key-value output for external diff tools (for example `meld` or VS Code) by writing `.pubrun_diff_A_<run>_clean.<fmt>` and `.pubrun_diff_B_<run>_clean.<fmt>` into the current directory. The format defaults to `[diff].export_format` (default `txt`). Cannot be combined with `--json`, `--jsonl`, or `--git-diff` (exits `2`). |
     | `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code` | Standard run filters. When run directories are omitted, the auto-selected pair is drawn from the runs matching these filters (with no filters, from all runs - the historical behavior) |
    ```
    ```text
    === dash check ===
    exit=1
    === heading check ===
    exit=1
    === table check ===
    mismatched=0
    === link check ===
    broken=0
    === sanitize_paths ===
    exit=0
    ```
  - Result: pass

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
