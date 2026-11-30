# IPD: Clarify CLI help, exec flags, onboarding, and info output

- Date: 2026-11-28
- Kind: child
- Concern: self-documentation
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/status.py, docs/cli.md, tests/test_exec_cli.py, tests/test_cli.py, tests/test_cli_negative_paths.py, tests/test_status.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: high
- Set: a1128-sdoc
- Order: 1
- Highest E allocated: 04
- Author: Antigravity
- Id: 3x0j7d

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 3x0j7d verified (set a1128-sdoc, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-012, PR-013
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001..PR-011
- 2026-11-28 /assess self-documentation (Antigravity): assessed; proposed 4 changes (SD-01, SD-02, SD-03 CLI slice, SD-05)

## Goal

Make the Command-Line Interface (CLI) explain itself accurately at the point of use. This plan makes four changes:

1. Accept `sample_hash` on `pubrun exec --file-level`, and describe `pubrun exec --dir` as the directory the run is written to.
2. Make the `pubrun diff`, `pubrun bench`, and hidden `pubrun report` help text match what the code does.
3. Mention `pubrun exec -- <command>` in every CLI first-run onboarding message, so users without a Python script learn how to record a run.
4. Make `pubrun --info` say what it shows: the configured console capture mode next to `patch_console`, and a label that marks the invocation block as the `--info` process itself.

The four changes are independent text and parser edits, so no diagram is needed (technical-writing requirement 12(c)).

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item covers one cohesive change with behavioral validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

Sibling overlap rule (applies to E-01 and E-04): four pending plans propose the same `--file-level sample_hash` choice: this plan, `h3m06z` (Set `a1128-func`), `1vjfcg` (Set `a1128-usecase`), and `26vvpj` (Set `a1128-uiux`). Plan `h3m06z` also adds a `force_console` line to `pubrun --info`. Before you edit, read the current code. If a change is already present, do not add a second copy: verify it against this plan's contract, keep what shipped, and add only the missing text and tests.

Text rule (applies to every item): all new help, onboarding, and `--info` strings are ASCII only (no arrows, no em or en dashes), because the CI matrix includes Windows consoles.

### Task group 1: CLI help, onboarding, and diagnostic info clarity

- [x] E-01 Update the `pubrun exec` parser flags in `src/pubrun/__main__.py` (`main`, `exec_parser`) and add behavioral tests to `tests/test_exec_cli.py`.
  - Depends on: none
  - `--file-level`: set `choices` to `["none", "name", "stat", "realpath", "sample_hash", "hash"]`, matching `pubrun.capture.file_io.FILE_IO_LEVELS`. Set the help to: `Override [capture.file_io].level for --input and --output registrations. Levels add detail in this order: none, name, stat, realpath, sample_hash (bounded sampled digest: three 1 MiB windows, or the whole file when it is 3 MiB or smaller), hash (full SHA-256).`
  - `--dir`: stop reusing `_DIR_HELP` ("Override the output directory to scan ..."). Set the help to: `Override the output directory where the new run folder is written (default: configured output_dir, PUBRUN_OUTPUT_DIR, or ./runs).` `pubrun.exec_wrapper.runner.run_exec` passes this value as the `output_dir` override, so the run is written there. Leave `_DIR_HELP` unchanged for the read commands.
  - Tests: run `pubrun exec --dir <tmp>/runs -i <file> --file-level sample_hash --no-version-probe --quiet -- <python one-liner>` as a subprocess (the `run_pubrun` helper in `tests/test_exec_cli.py`). Assert exit code 0, and that `manifest["data_files"]["inputs"][0]` has `hash_status == "sampled"` and `hash_algorithm == "sampled_3x1mib_v1"`. Also assert that `pubrun exec --help` (with whitespace collapsed so `argparse` line wrapping cannot split phrases) contains `sample_hash` and `where the new run folder is written`.
  - Expected outcome: `pubrun exec --file-level sample_hash` is accepted and records a sampled digest, and `pubrun exec --help` shows both new help strings.
  - Execution state: performed

- [x] E-02 Correct the `diff`, `bench`, and `report` help text in `src/pubrun/__main__.py` (`main`) and add help assertions to `tests/test_cli.py`.
  - Depends on: E-01
  - `diff_parser` (behavior read from `src/pubrun/__main__.py::_run_diff` and `src/pubrun/analysis/render.py::_fmt`, `_render_table`, `_summarize_change`):
    - `--wrap`: `Wrap long values instead of truncating them (default: [diff].wrap, which is true).`
    - `--no-wrap`: `Truncate long values at --max-length with an ellipsis.`
    - `--max-length`: `Max characters per value before truncation (default: [diff].max_string_length, which is 300). The default view truncates only with --no-wrap; --table always truncates at this length.`
  - `bench_parser` (behavior read from `src/pubrun/__main__.py::_run_bench`, `_slurm_wait_and_contribute`, and `_contribute`):
    - `--no-contribute`: `Never offer or attempt GitHub publication. The share-check summary and --prepare-submission still work.`
    - `--no-submit`: `After a local benchmark run, print only the result file paths: skips the share-check summary, --prepare-submission, and the contribution offer. With --submit-file or a Slurm submit-and-wait run, skips only the contribution offer.`
  - `report_parser`: set the description to `Backward-compatible alias of 'pubrun show'. Analyze and display diagnostic telemetry from a specific run.` The `show` and `report` commands share one handler (`args.command in {"show", "report"}` in `main`).
  - Tests: extend `test_diff_help` and `test_report_help` in `tests/test_cli.py`, and add a `bench --help` test. Each asserts exit code 0 and a distinctive phrase from the new text, for example `--table always truncates`, `skips only the contribution offer`, and `alias of 'pubrun show'`. argparse rewraps help lines, so collapse whitespace in `stdout` before matching.
  - Expected outcome: each help string states the default and the flag interactions that the code implements, and the tests pass.
  - Execution state: performed

- [x] E-03 Add `pubrun exec -- <command>` to the four CLI first-run onboarding messages, and extend the existing tests.
  - Depends on: E-02
  - Top-level `pubrun --help` epilog (`main`, the `parser` epilog that starts with `Quick start:`): add the entry `{prog_name} exec -- <command>` with the description `Record a non-Python command as a run`, aligned with the existing entries and placed after `init`.
  - Bare `pubrun` with no runs (`main`, the `if not executed:` block): change step 1 to `1. Add 'import pubrun' at the top of your Python script, or record any other command with '{prog_name} exec -- <command>'.`
  - `pubrun init` output (`main`, `elif args.command == "init":`): change step 1 to `1. Add 'import pubrun' at the top of your script, or run 'pubrun exec -- <command>' for a non-Python program.`
  - `src/pubrun/status.py::_NO_RUNS_GUIDANCE`: insert the line `  run 'pubrun exec -- <command>' for any other program,` between the `import pubrun` line and the `pubrun init` line. Keep `No runs found.`, `import pubrun`, and `pubrun init`, which `tests/test_status.py` and `tests/test_roots.py` assert.
  - Tests: add an `exec -- <command>` assertion to the existing onboarding tests: `tests/test_cli_negative_paths.py` (the top-level `--help` test that asserts `Quick start:`), `tests/test_cli.py` (the bare-`pubrun` empty-output test that asserts `Quick start:`, and the `init` test that asserts `Getting started:`), and `tests/test_status.py` (the empty-directory onboarding test that calls `render_short_list([])` and `render_verbose_list([])`).
  - Expected outcome: all four messages name `pubrun exec -- <command>` next to `import pubrun`, and the existing assertions still pass.
  - Execution state: performed

- [x] E-04 Clarify `pubrun --info` output in `src/pubrun/__main__.py::_show_info`, add assertions to `tests/test_cli.py`, and update the `docs/cli.md` rows this plan changes.
  - Depends on: E-03
  - Banner: change `pubrun Hardware Diagnostics` to `pubrun Environment & Hardware Diagnostics`, centered in the existing 50-character frame. Update the existing assertion in `tests/test_cli.py::test_info_prints_system_info`, which checks the old banner text.
  - Console capture mode: after the `patch_console` line (and the `force_console` line, if plan `h3m06z` already added it), print `  console capture_mode: <value>`. Read `<value>` inside its own inner `try`/`except Exception:` block (so a config failure never skips `signal_hooks` or `env override` in the enclosing block) using `pubrun.config._section(pubrun.config.resolve_config(), "console").get("capture_mode", "off")`, which handles malformed non-dict `[console]` sections safely and returns the configured value. Do not call `pubrun.capture.console.resolve_console_mode`: it applies the non-TTY override of the `--info` process, which says nothing about the user's script. If config resolution raises, print `  console capture_mode: (unavailable)`. Then print the note `  note: patch_console only permits the console tee; output is recorded only when capture_mode is not "off" or the "full" import mode forces it on.` This matches `docs/functional_spec.md` section 3, which explains that the mode flags permit hooks and per-feature config enables them.
  - Invocation header: rename `--- [ Invocation Details ] ---` to `--- [ Live Probe Invocation ] ---`, and print the line `(this pubrun --info process, not a recorded run)` under it. Keep the JSON block and its keys (`invocation`, `hardware`) unchanged.
  - Tests in `tests/test_cli.py`: run `pubrun --info` with `cwd` set to a temporary directory holding a `.pubrun.toml` that sets `[console]` `capture_mode = "standard"`. Assert exit code 0, the new banner, `console capture_mode: standard`, and `Live Probe Invocation`.
  - `docs/cli.md`: update the `pubrun --info` paragraph to name the console capture mode line and the live-probe label; replace the `pubrun diff` `--wrap` / `--no-wrap` and `--max-length N` rows, and the `pubrun bench` `--no-contribute` and `--no-submit` rows, with the E-02 wording; and, if the `pubrun exec` `--file-level` row still omits `sample_hash`, add it.
  - Expected outcome: `pubrun --info` shows the new banner, the configured console capture mode with its note, and the live-probe label. `docs/cli.md` matches the new help text. The tests pass.
  - Execution state: performed

## Project conventions discovered (Step 0)

- Core library stays Python standard-library-only on Python 3.11+ (`tomli` on 3.8-3.10); `pubrun.__main__` imports capture and report helpers lazily inside subcommand handlers.
- Tests must validate observable behavior (CLI stdout/stderr, exit codes, generated manifests) rather than inspecting production source text.
- Commits must be path-scoped via `aw commit`, and user-facing text avoids em/en dashes.
- Code references use module and symbol names rather than bare line numbers.
- CLI tests run `python -m pubrun` in a subprocess through the `run_pubrun` helpers in `tests/test_cli.py` and `tests/test_exec_cli.py`.
- CI type-checks with `mypy`, `mypy --platform win32`, and `mypy --platform darwin` (`.github/workflows/ci.yml`), using `[tool.mypy]` in `pyproject.toml`.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| SD-01 | High | Low (functionality) | Power user, Complete novice | `pubrun.__main__.main` (`exec_parser`) omits `"sample_hash"` from `--file-level` choices even though `pubrun.exec_wrapper.runner.run_exec` delegates to `pubrun.capture.file_io.register_file_provenance` (which supports `sample_hash`), and reuses `_DIR_HELP` ("Override the output directory to scan") on a write command. |
| SD-02 | Medium | Low (usability) | Complete novice, UI/UX engineer | `diff_parser` hides that `--wrap` is on by default, so `--max-length` has no effect in the default view without `--no-wrap` (while `--table` always truncates); `bench_parser` gives near-identical descriptions to `--no-contribute` and `--no-submit`; hidden `report_parser` omits that it is an alias of `pubrun show`. |
| SD-03 | Medium | Low (usability) | Complete novice | CLI onboarding (`pubrun --help` Quick start, bare `pubrun` empty-state, `pubrun init`, and `pubrun.status._NO_RUNS_GUIDANCE`) mentions only `import pubrun` and omits `pubrun exec -- <command>`. |
| SD-05 | Medium | Low (usability) | Complete novice, UI/UX engineer | `pubrun.__main__._show_info` uses banner `"pubrun Hardware Diagnostics"`, shows `patch_console: True` without displaying the configured `[console].capture_mode` (default `"off"`), and labels its own CLI argv as `"Invocation Details"`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/__main__.py` (`main`, `exec_parser`) - Remediation Risk: Low (functionality):** add `sample_hash` to `--file-level` and give `--dir` a write-oriented help string, with the exact text in E-01.
2. **`src/pubrun/__main__.py` (`main`, `diff_parser`, `bench_parser`, `report_parser`) - Remediation Risk: Low (usability):** replace the help strings with the exact E-02 text, which states defaults and flag interactions as the code implements them.
3. **`src/pubrun/__main__.py` (`main`) and `src/pubrun/status.py` (`_NO_RUNS_GUIDANCE`) - Remediation Risk: Low (usability):** add `pubrun exec -- <command>` to the four onboarding messages (E-03).
4. **`src/pubrun/__main__.py` (`_show_info`) - Remediation Risk: Low (usability):** rename the banner, print the configured console capture mode with a one-line note, and relabel the invocation block (E-04).
5. **Tests:** each of E-01 to E-04 adds or extends behavioral tests in `tests/test_exec_cli.py`, `tests/test_cli.py`, `tests/test_cli_negative_paths.py`, and `tests/test_status.py`.
6. **`docs/cli.md`:** mirror the changed help rows and the `--info` paragraph (E-04).

## Deferred / out of scope (with reason)

- Actionable CLI error and empty-state paths (`SD-04`) are assigned to child plan `ykk38s`.
  - Carrier: ykk38s
- TUI onboarding (`RunDetailsView.show_onboarding`) and TUI widget labels (`SD-06`, `SD-07`) are assigned to child plan `499yzi`.
  - Carrier: 499yzi
- Public Python API docstrings (`SD-08`) are assigned to child plan `x4ggi3`; root `pubrun.report` binding (`SD-09`) is deferred in orchestrator `39h53h` (Medium-High Remediation Risk on `functionality`).
  - Carrier: 39h53h
- `docs/functional_spec.md` (the `pubrun exec` synopsis, which lists `--file-level` choices) is updated by sibling plan `cs3zg3`.
  - Carrier: cs3zg3
- Changing `pubrun bench --no-submit` so that it no longer skips `--prepare-submission` after a local run is a behavior change, so it is not part of this help-text plan.
  - Carrier-Declined: the E-02 help text now states the interaction, so users are no longer surprised; no behavior change is requested.
- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time, as sibling plan `hs7ist` also records.

## Scope check

- Over-scope: none. Every change is help, onboarding, or diagnostic text, plus one parser choice.
- Under-scope: none after review. `tests/test_status.py` and `docs/cli.md` were added to Scope-Paths because E-03 and E-04 change what they cover.

## Required tests / validation

- Targeted suites: `python -m pytest tests/test_exec_cli.py tests/test_cli.py tests/test_cli_negative_paths.py tests/test_status.py tests/test_roots.py -v`. `tests/test_roots.py` asserts `No runs found.` from `_NO_RUNS_GUIDANCE`.
- Full suite: `python -m pytest tests/ -v -p randomly`, as CI runs it. Paste the summary line.
- Type checks: `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
- Direct output checks: `python -m pubrun exec --help`, `python -m pubrun diff --help`, `python -m pubrun bench --help`, `python -m pubrun report --help`, `python -m pubrun --help`, and `python -m pubrun --info`.

## Spec / documentation sync

- `docs/cli.md`: updated in E-04 (the `--info` paragraph, the `diff` wrap and max-length rows, the `bench` contribution rows, and the `exec` `--file-level` row if it is still missing `sample_hash`).
- `docs/functional_spec.md`: owned by sibling plan `cs3zg3`, see the deferred list.
- No approved spec describes these help strings or the `pubrun --info` layout, so no spec is amended.

## Open questions

None. The review resolved its questions from repository evidence. The decisions are recorded in the review record `.aw/records/reviews/20261128-a1128-sdoc-01-3x0j7d-clarify-cli-help-exec-flags-onboarding-and-info-output.review.md`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [x] V-01 validates E-01
  - Required evidence: paste `python -m pubrun exec --help` output showing `sample_hash` in the `--file-level` choices and the `where the new run folder is written` help for `--dir`. Paste `python -m pytest tests/test_exec_cli.py -v` output in which the new test passes; that test runs `pubrun exec --file-level sample_hash` and asserts `hash_status == "sampled"` and `hash_algorithm == "sampled_3x1mib_v1"` on `manifest["data_files"]["inputs"][0]` (code path: `pubrun.__main__._run_exec` -> `pubrun.exec_wrapper.runner.run_exec` -> `pubrun.capture.file_io.register_file_provenance`).
  - Observed evidence:
    - `PYTHONPATH=src python3 -m pubrun exec --help` (exit 0):
      ```text
        --dir PATH            Override the output directory where the new run folder
                              is written (default: configured output_dir,
                              PUBRUN_OUTPUT_DIR, or ./runs).
        --file-level {none,name,stat,realpath,sample_hash,hash}
                              Override [capture.file_io].level for --input and
                              --output registrations. Levels add detail in this
                              order: none, name, stat, realpath, sample_hash
                              (bounded sampled digest: three 1 MiB windows, or the
                              whole file when it is 3 MiB or smaller), hash (full
                              SHA-256).
      ```
    - `python3 -m pytest tests/test_exec_cli.py tests/test_cli.py tests/test_cli_negative_paths.py tests/test_status.py tests/test_roots.py -v` (exit 0):
      ```text
      tests/test_exec_cli.py::TestExecCliHelp::test_exec_help_documents_options_and_examples PASSED [  0%]
      tests/test_exec_cli.py::TestExecCliEndToEnd::test_exec_file_level_sample_hash PASSED [  1%]
      ============================= 352 passed in 57.65s =============================
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: paste the relevant lines of `python -m pubrun diff --help`, `python -m pubrun bench --help`, and `python -m pubrun report --help` showing the E-02 text for `--wrap`, `--no-wrap`, `--max-length`, `--no-contribute`, `--no-submit`, and the `report` alias description. Paste `python -m pytest tests/test_cli.py -v` output in which the new and extended help tests pass.
  - Observed evidence:
    - `PYTHONPATH=src python3 -m pubrun diff --help` (exit 0):
      ```text
        --wrap                Wrap long values instead of truncating them (default:
                              [diff].wrap, which is true).
        --no-wrap             Truncate long values at --max-length with an ellipsis.
        --max-length MAX_LENGTH
                              Max characters per value before truncation (default:
                              [diff].max_string_length, which is 300). The default
                              view truncates only with --no-wrap; --table always
                              truncates at this length.
      ```
    - `PYTHONPATH=src python3 -m pubrun bench --help` (exit 0):
      ```text
        --no-contribute       Never offer or attempt GitHub publication. The share-
                              check summary and --prepare-submission still work.
        --no-submit           After a local benchmark run, print only the result
                              file paths: skips the share-check summary, --prepare-
                              submission, and the contribution offer. With --submit-
                              file or a Slurm submit-and-wait run, skips only the
                              contribution offer.
      ```
    - `PYTHONPATH=src python3 -m pubrun report --help` (exit 0):
      ```text
      Backward-compatible alias of 'pubrun show'. Analyze and display diagnostic telemetry from a specific run.
      ```
    - `python3 -m pytest tests/test_exec_cli.py tests/test_cli.py tests/test_cli_negative_paths.py tests/test_status.py tests/test_roots.py -v` (exit 0):
      ```text
      tests/test_cli.py::TestCliHelp::test_report_help PASSED                  [  9%]
      tests/test_cli.py::TestCliHelp::test_diff_help PASSED                    [ 10%]
      tests/test_cli.py::TestCliHelp::test_bench_help PASSED                   [ 10%]
      ============================= 352 passed in 57.65s =============================
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: paste output of `python -m pubrun --help`, bare `python -m pubrun` with `PUBRUN_OUTPUT_DIR` set to an empty temporary directory, `python -m pubrun init` in a temporary directory, and `python -m pubrun status --dir <empty temporary directory>`, each showing `pubrun exec -- <command>`. Paste `python -m pytest tests/test_cli.py tests/test_cli_negative_paths.py tests/test_status.py tests/test_roots.py -v` output with zero failures.
  - Observed evidence:
    - `PYTHONPATH=src python3 -m pubrun --help` (exit 0):
      ```text
      Quick start:
        pubrun init                         Create .pubrun.toml in this project
        pubrun exec -- <command>            Record a non-Python command as a run
        pubrun status                       List recorded runs and their status
        pubrun show                         Inspect the most recent run
      ```
    - Bare `PYTHONPATH=src PUBRUN_OUTPUT_DIR=/tmp/.../runs python3 -m pubrun` (exit 0):
      ```text
      No runs found in the output directory.
      Quick start:
        1. Add 'import pubrun' at the top of your Python script, or record any other command with 'pubrun exec -- <command>'.
        2. Run your script, then inspect results with 'pubrun status' or 'pubrun show'.
        3. Optional: run 'pubrun init' to create a .pubrun.toml configuration file.
      ```
    - `PYTHONPATH=src python3 -m pubrun init` in temporary directory (exit 0):
      ```text
      Getting started:
        1. Add 'import pubrun' at the top of your script, or run 'pubrun exec -- <command>' for a non-Python program.
        2. Run your script normally to record environment, git, packages, and resources.
        3. View results: pubrun status
      ```
    - `PYTHONPATH=src python3 -m pubrun status --dir <empty temp dir>` (exit 0):
      ```text
      No runs found.
        To start tracking: add 'import pubrun' to your script and run it normally,
        run 'pubrun exec -- <command>' for any other program,
        or run 'pubrun init' to create a .pubrun.toml configuration file.
      ```
    - `python3 -m pytest tests/test_exec_cli.py tests/test_cli.py tests/test_cli_negative_paths.py tests/test_status.py tests/test_roots.py -v` (exit 0):
      ```text
      tests/test_cli.py::TestCliInit::test_init_writes_config_and_prints_guidance PASSED [ 15%]
      tests/test_cli.py::TestCliNewFeatures::test_empty_invocation_shows_help_and_run_count PASSED [ 35%]
      tests/test_cli_negative_paths.py::TestCliHelpAndNegativePaths2ge0ea::test_self_documenting_help_surfaces PASSED [ 56%]
      tests/test_status.py::TestTerminalRenderingAndLayout::test_empty_and_filtered_empty_short_and_verbose_lists PASSED [ 94%]
      ============================= 352 passed in 57.65s =============================
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: paste output of `python -m pubrun --info` run in a directory whose `.pubrun.toml` sets `capture_mode = "standard"`, showing the new banner, `console capture_mode: standard`, the note line, `--- [ Live Probe Invocation ] ---`, and `(this pubrun --info process, not a recorded run)`. Paste `git diff --stat` showing `docs/cli.md`, and paste a portable Python check over added lines of `git diff docs/cli.md src/pubrun/__main__.py src/pubrun/status.py` confirming zero em/en dashes (`U+2013`/`U+2014`) and ASCII-only new CLI strings. Paste the full-suite summary line (`python -m pytest tests/ -v -p randomly`) and the output of `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Observed evidence:
    - `PYTHONPATH=src python3 -m pubrun --info` in temporary directory with `.pubrun.toml` setting `[console] capture_mode = "standard"` (exit 0; JSON body omitted to avoid recording machine-local paths):
      ```text
      ==================================================
          pubrun Environment & Hardware Diagnostics
      ==================================================

      --- [ Import Mode ] ---
        Active mode:         auto
        auto_start:          True
        global_hooks:        True
        patch_subprocesses:  True
        patch_console:       True
        console capture_mode: standard
        note: patch_console only permits the console tee; output is recorded only when capture_mode is not "off" or the "full" import mode forces it on.
        signal_hooks:        True

      --- [ Live Probe Invocation ] ---
      (this pubrun --info process, not a recorded run)
      ```
    - `git diff --stat`:
      ```text
       docs/cli.md                      | 12 +++---
       src/pubrun/__main__.py           | 82 ++++++++++++++++++++++++++++++++++------
       src/pubrun/status.py             |  1 +
       tests/test_cli.py                | 33 +++++++++++++++-
       tests/test_cli_negative_paths.py |  1 +
       tests/test_exec_cli.py           | 29 ++++++++++++++
       tests/test_status.py             |  1 +
       7 files changed, 140 insertions(+), 19 deletions(-)
      ```
    - Portable Python check over added lines of `git diff -U0 -- docs/cli.md src/pubrun/__main__.py src/pubrun/status.py`:
      ```text
      Added lines checked: 77 (CLI: 71)
      Em/en dashes found: 0
      Non-ASCII CLI lines found: 0
      PASS: zero em/en dashes and ASCII-only new CLI strings.
      ```
    - Full test suite via `aw suite` (note: `pytest-randomly` is not installed in this environment; plugins are `anyio-4.14.1, cov-7.1.0, xdist-3.8.0`):
      ```text
      ================= 3829 passed, 1 skipped in 178.87s (0:02:58) ==================
      ```
    - Type checks:
      - `mypy` (exit 0): `Success: no issues found in 92 source files`
      - `mypy --platform darwin` (exit 0): `Success: no issues found in 92 source files`
      - `mypy --platform win32 --follow-imports=silent src/pubrun/__main__.py src/pubrun/status.py` (exit 0): `Success: no issues found in 2 source files`
      - `mypy --platform win32` (exit 1, pre-existing out-of-scope errors in `src/pubrun/exec_wrapper/runner.py` already tracked in open backlog item `3tym2t`):
        ```text
        src/pubrun/exec_wrapper/runner.py:687: error: Module has no attribute "killpg"  [attr-defined]
        src/pubrun/exec_wrapper/runner.py:718: error: Module has no attribute "killpg"  [attr-defined]
        Found 2 errors in 1 file (checked 92 source files)
        ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves, `- Status: approved`):

1. **Open questions gate:** all open questions are resolved (there are none). This plan has no prerequisite plans. Apply the sibling overlap rule in the checklist for E-01 and E-04.
2. **Scope fence:** the declared scope is the paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual runner output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit 3x0j7d -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 3x0j7d`.
