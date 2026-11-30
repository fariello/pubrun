# IPD: Make CLI error and empty-state messages actionable

- Date: 2026-11-28
- Kind: child
- Concern: self-documentation
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/report/diagnostics.py, tests/test_cli_negative_paths.py, tests/test_bundle_cli.py, tests/test_cli_diff_bugs.py, tests/test_reports.py
- Item-Dependencies: executed:3x0j7d
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: medium
- Set: a1128-sdoc
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: ykk38s

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: ykk38s verified (set a1128-sdoc, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-010, PR-011, PR-012, PR-013, PR-014
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009
- 2026-11-28 /assess self-documentation (Antigravity): assessed; proposed 5 changes (SD-04)

## Goal

Make five command-line interface (CLI) error and empty-state messages tell the user what happened and which command or flag to use next. Exit codes, stdout content, and JSON output stay unchanged. Each new hint is appended after the existing first sentence, so existing tests that match that sentence keep passing. The five messages are:

1. The "no runs" error that `show`, `combined`, `methods --all`, `bundle`, and other read commands print through `src/pubrun/__main__.py::_format_no_runs_error`.
2. The `pubrun diff` errors for fewer than two comparable runs when no filter option is given (`src/pubrun/__main__.py::_run_diff`).
3. The `pubrun show <selector>` error for a selector that matches no run, which today is wrapped as `Failed to generate diagnostic report: ...` (`src/pubrun/__main__.py::_run_report`).
4. The `pubrun bundle` refusal by the share-safety gate (`BundleShareSafetyError` in `src/pubrun/__main__.py::_run_bundle`).
5. The `pubrun res`, `cpu`, and `mem` text notices for a run with no `events.jsonl` or no resource samples (`src/pubrun/report/diagnostics.py::print_resources_report`).

The sixth message the assessment found (unknown-command errors in `_SubcommandAwareArgumentParser.error`) is owned by sibling plan `26vvpj`; see Deferred. The remaining five messages are independent text updates across two modules with no multi-entity schema or branching lifecycle, so no diagram is needed (technical-writing requirement 12(c)).

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item updates one cohesive error/empty-state surface, adds its own tests, and is validated with observable CLI behavior. Text rule: all new user-facing error and notice strings must be ASCII only (no arrows, no em or en dashes), matching Windows console compatibility and sibling `3x0j7d`. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Actionable CLI errors and empty-state guidance

- [x] E-01 Add recovery hints to `_format_no_runs_error` and to the unfiltered `_run_diff` insufficient-runs errors in `src/pubrun/__main__.py`, with tests in `tests/test_cli_negative_paths.py` and `tests/test_cli_diff_bugs.py`
  - Depends on: none
  - Expected outcome:
    1. `_format_no_runs_error(0, ...)` keeps `No runs found in '<dir>'.` and appends a hint that names all three recovery paths: record a run (add `import pubrun` to a Python script, or run `pubrun exec -- <command>`, the wording sibling `3x0j7d` E-03 adds to `pubrun.status._NO_RUNS_GUIDANCE`), or point to another runs directory with `--dir <PATH>`. Every command that calls this function accepts `--dir`.
    2. `_format_no_runs_error(n, ...)` for `n > 0` keeps `0 of <n> runs matched the filter criteria.` and appends `Run 'pubrun status' to list all runs, or relax the filter options.` The first part matches the filtered empty-state text that `pubrun.status` already prints.
    3. In `_run_diff`, the two messages printed when no filter option is given gain a hint: (a) 1-positional-run branch (`Only one run was provided, and no other runs with a manifest.json were found to compare against.`) appends a hint to record another run or pass a second run directory; (b) 0-positional-run branch (`Need at least 2 runs with manifest.json to perform default diff (found <n>).`) appends a hint to record another run, pass two run directories explicitly, or point to another runs directory with `--dir <PATH>`. The two filtered messages already contain a hint and stay unchanged. Exit code stays `1`.
    4. Tests: extend `TestDiagnosticsNegativePaths.test_empty_dir_vs_zero_match_messages` in `tests/test_cli_negative_paths.py` to assert exit code `1`, the original sentence, and the tokens `import pubrun`, `pubrun exec`, and `--dir` in the empty-directory case, and `pubrun status` in the zero-match case. In `tests/test_cli_diff_bugs.py`, cover both unfiltered `_run_diff` branches: (i) add a test running `pubrun diff --dir <dir>` against a directory with zero runs and with one run, asserting exit code `1`, `Need at least 2 runs with manifest.json`, `--dir`, and the explicit run-directories hint; and (ii) extend `TestDiffManifestPath.test_single_manifest_path_alone_exits_1` (or add a companion CLI test passing one positional run against a one-run directory) to assert exit code `1`, `Only one run was provided, and no other runs with a manifest.json were found to compare against.`, and the second-run-directory hint.
  - Execution state: performed

- [x] E-02 Report a missing run selector cleanly in `src/pubrun/__main__.py::_run_report`, with a test in `tests/test_cli_negative_paths.py`
  - Depends on: E-01
  - Expected outcome: `_run_report` adds `except FileNotFoundError as e:` before its final `except Exception as e:` handler. The new handler prints `str(e)` through `_print_error` without the `Failed to generate diagnostic report:` prefix, then the hint `Use 'pubrun status' to list available runs, or pass a valid section (<sections>) or 'config'.`, where `<sections>` is built from `pubrun.report.diagnostics.SHOW_SECTIONS` (today `logs, env, packages`). Exit code stays `1`, and stdout stays empty (including with `--json` and `--jsonl`). The `DiagnosticsError` and generic handlers are unchanged. A test in `tests/test_cli_negative_paths.py` runs `pubrun show bogus_token` with `--dir` pointing at a runs directory that holds one run across default, `--json`, and `--jsonl` modes, and asserts exit code `1`, empty stdout (`res.stdout == ""`), the text `does not exist or does not contain a manifest.json`, the absence of `Failed to generate diagnostic report`, and the presence of `pubrun status` and `logs, env, packages` on stderr.
  - Execution state: performed

- [x] E-03 Add recovery hints to the `BundleShareSafetyError` refusal in `src/pubrun/__main__.py::_run_bundle`, with tests in `tests/test_bundle_cli.py`
  - Depends on: E-02
  - Expected outcome: after the existing refusal line and the per-finding lines, `_run_bundle` prints to stderr (deduplicated so each hint prints at most once across all findings): (a) always, one line suggesting `--redact-literal TEXT` or `--redact-pattern REGEX` to scrub a project-specific sensitive string; (b) only when `--include-logs` was given and at least one finding's member basename (`PurePosixPath(finding.member).name`) is in `pubrun.bundle.export._LOG_FILENAMES` (`stdout.log`, `stderr.log`, `console.log`), one line suggesting to rerun without `--include-logs`; (c) only when `--no-events` was not given and at least one finding's member basename is `"events.jsonl"`, one line suggesting `--no-events`. The hint lines are static text and print no finding value, path, username, or hostname. Exit code stays `1`, zero archive files are written, and stdout stays empty in both human and `--json` modes. Tests in `tests/test_bundle_cli.py`: (1) extend `test_real_gate_share_safety_refusal_in_process` to assert that stderr contains `--redact-literal` and `--redact-pattern` in both modes, does not contain `--no-events` or `--include-logs` for its manifest-only finding, and still does not contain the injected secret or home path; (2) add behavioral tests covering a log-file finding with `include_logs=True` (asserting exit code `1`, zero archive files, empty stdout, `--redact-literal`, `--redact-pattern`, and `--include-logs` in stderr, `--no-events` absent, and no leaked value echoed) and an `events.jsonl` finding (asserting exit code `1`, zero archive files, empty stdout, `--redact-literal`, `--redact-pattern`, and `--no-events` in stderr, `--include-logs` absent, and no leaked value echoed).
  - Execution state: performed

- [x] E-05 Explain empty resource data in `src/pubrun/report/diagnostics.py::print_resources_report`, with tests in `tests/test_reports.py` and `tests/test_cli_negative_paths.py`
  - Depends on: E-03
  - Expected outcome: the text notices `No events.jsonl file found. Cannot generate utilization graphs.` and `No resource samples found in events.jsonl.` (both sites) keep their first sentence and gain the likely causes: the run ended before the first sample (`[capture.resources].sample_interval_seconds`, default 15 seconds in `src/pubrun/resources/default.toml`), sampling was off (`[capture.resources].depth = "off"`), or events were off (`[events].enabled = false`). The notice suggests lowering `sample_interval_seconds` in `.pubrun.toml` (or `pubrun exec --sample-interval` for an `exec` run). The notices still go to the same stream, and the command still exits `0`. The JSON warnings that `build_resources_payload` returns stay unchanged. Tests: extend `tests/test_reports.py::TestResourceMonitoring.test_print_resources_report_no_samples` (the `print_resources_report` test that writes a manifest without `events.jsonl`) and `tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths.test_resource_commands_empty_events_jsonl` (for `res`, `cpu`, and `mem`) to assert the original sentence, `sample_interval_seconds`, `depth`, `[events].enabled`, and `--sample-interval`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- CLI errors go to stderr through `pubrun.report.output.error` (`src/pubrun/__main__.py::_print_error`). Exit codes are `1` for runtime and missing-data errors and `2` for CLI usage and flag errors.
- `pubrun.bundle.share_safety` errors must never echo raw leaked secrets, home paths, usernames, or hostnames (`tests/test_bundle_cli.py::test_real_gate_share_safety_refusal_in_process`).
- Tests exercise CLI commands and assert on real outputs and exit codes; no code-pinning tests.
- Existing tests match the current messages as substrings (`tests/test_cli_negative_paths.py`, `tests/test_cli.py`, `tests/test_reports.py`, `tests/test_json_cli_output.py`), so appending a hint after the first sentence keeps them passing.
- `pubrun.status._NO_RUNS_GUIDANCE` and the filtered empty-state text in `pubrun.status` are the existing onboarding vocabulary; sibling `3x0j7d` (this plan's prerequisite) adds `pubrun exec -- <command>` to it.
- Code references use module and symbol names rather than bare line numbers.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| SD-04 | Medium | Low (usability) | Complete novice, UI/UX engineer | Six CLI error and empty-state messages fail to guide recovery: `_format_no_runs_error`, `_run_diff` (\< 2 runs), `_run_report` missing-run `FileNotFoundError`, `_run_bundle` `BundleShareSafetyError`, `_SubcommandAwareArgumentParser.error` unsorted commands without typo suggestion, and `diagnostics.print_resources_report` bare no-samples notices. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/__main__.py` (`_format_no_runs_error`, `_run_diff`) - Remediation Risk: Low (usability):** append recovery hints to the empty-directory, zero-match, and unfiltered insufficient-runs messages (E-01).
2. **`src/pubrun/__main__.py` (`_run_report`) - Remediation Risk: Low (usability):** handle `FileNotFoundError` before the generic handler and point to `pubrun status` and the valid sections from `SHOW_SECTIONS` (E-02).
3. **`src/pubrun/__main__.py` (`_run_bundle`) - Remediation Risk: Low (usability):** after the non-echoing findings, print the redaction-flag hint and, at most once each when a finding's member basename matches `_LOG_FILENAMES` (with `--include-logs`) or `events.jsonl` (without `--no-events`), the logs and events hints (E-03).
4. **`src/pubrun/report/diagnostics.py` (`print_resources_report`) - Remediation Risk: Low (usability):** explain the sampling interval, `depth`, and `[events].enabled` causes in the two text notices (E-05).

Each item adds its own tests in the files named in that item.

## Deferred / out of scope (with reason)

- Sorting `_PRIMARY_COMMANDS` and adding close-match suggestions to `_SubcommandAwareArgumentParser.error` (part of SD-04 as assessed). Sibling plan `26vvpj` (Set `a1128-uiux`, finding `UX-12`) E-01 makes the same change with different output (`Did you mean: <up to 3 matches>?`), and neither plan depends on the other. Keeping both would make whichever runs second rewrite or contradict the first. `26vvpj` owns it. Its executor must also update `tests/test_cli_negative_paths.py` and `tests/test_cli_seams.py`, which assert the current unsorted order (`choose from: init, report-bug,` and `choose from: init,`).
  - Carrier: 26vvpj
- The same `Failed to generate diagnostic report:` wrapper in `_run_report_multi`. That path receives runs that `filter_runs` already resolved, so a missing selector does not reach it.
  - Carrier-Declined: no missing-selector path reaches `_run_report_multi`.
- The Terminal User Interface (TUI) resources-tab empty message (`src/pubrun/tui/widgets/resources.py`) and the JSON warnings of `build_resources_payload`. Changing those would affect the TUI and machine-read output, which this plan keeps unchanged.
  - Carrier-Declined: outside this plan's CLI text scope; no defect was reported for them.

## Scope check

- Over-scope: none after review. The unknown-command change was removed as a duplicate of `26vvpj` E-01.
- Under-scope: none. Each E-item now names its own tests.

## Required tests / validation

- Run: `python -m pytest tests/test_cli_negative_paths.py tests/test_bundle_cli.py tests/test_cli_diff_bugs.py tests/test_reports.py tests/test_cli.py tests/test_json_cli_output.py -v`
- Run `mypy`, `mypy --platform win32`, and `mypy --platform darwin` (the Continuous Integration (CI) type-check commands configured by `[tool.mypy]` in `pyproject.toml`).

## Spec / documentation sync

- N/A: the changes append guidance text to stderr errors and to text-mode notices. CLI flags, exit codes, stdout content, and JSON schemas stay unchanged. No document under `docs/` or `README.md` quotes these messages verbatim (checked at review for `No runs found in`, `Failed to generate diagnostic report`, and `No resource samples found`; `docs/cli.md` "**Fail-closed share-safety gate:**" describes the gate and its exit code `1` but not the refusal text).

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting, name the code path that produces the observation or the sibling `E-*` that creates it.

- [x] V-01 validates E-01
  - Required evidence: (1) Pasted stderr and exit codes of `python -m pubrun show --dir <empty_dir>` and `python -m pubrun diff --dir <empty_dir>`, run in a temporary directory where `<empty_dir>` exists and holds no runs, each showing exit code `1`, the original first sentence, and the recovery hint (`import pubrun`, `pubrun exec`, `--dir` for `show`; `--dir` and explicit run directories for `diff`; code paths: `main` show branch -> `_format_no_runs_error`; `_run_diff` unfiltered 0-arg branch). (2) The same for `python -m pubrun show --dir <dir_with_one_run> -f nomatch`, showing `0 of 1 runs matched the filter criteria.` and `pubrun status`, and for `python -m pubrun diff <run_dir> --dir <dir_with_one_run>` (code path: `_run_diff` unfiltered 1-arg branch), showing `Only one run was provided, and no other runs with a manifest.json were found to compare against.` and its recovery hint. (3) Pasted output of `python -m pytest tests/test_cli_negative_paths.py tests/test_cli_diff_bugs.py -v` with the E-01 tests passing.
  - Observed evidence:
    ```text
    === CMD: python -m pubrun show --dir /tmp/tmpdap1nkvl/empty_dir ===
    EXIT: 1
    STDOUT: ''
    STDERR: "[ERROR] No runs found in '/tmp/tmpdap1nkvl/empty_dir'. Record a run by adding 'import pubrun' to a Python script or running 'pubrun exec -- <command>', or pass --dir <PATH> to inspect another runs directory.\n"
    === CMD: python -m pubrun diff --dir /tmp/tmpdap1nkvl/empty_dir ===
    EXIT: 1
    STDOUT: ''
    STDERR: '[ERROR] Need at least 2 runs with manifest.json to perform default diff (found 0). Record another run, pass two run directories explicitly, or pass --dir <PATH> to inspect another runs directory.\n'
    === CMD: python -m pubrun show --dir /tmp/tmpdap1nkvl/one_run_dir -f nomatch ===
    EXIT: 1
    STDOUT: ''
    STDERR: "[ERROR] 0 of 1 runs matched the filter criteria. Run 'pubrun status' to list all runs, or relax the filter options.\n"
    === CMD: python -m pubrun diff /tmp/tmpdap1nkvl/one_run_dir/pubrun-20261130-120000-abc12345 --dir /tmp/tmpdap1nkvl/one_run_dir ===
    EXIT: 1
    STDOUT: ''
    STDERR: '[ERROR] Only one run was provided, and no other runs with a manifest.json were found to compare against. Record another run or pass a second run directory.\n'

    python3 -m pytest tests/test_cli_negative_paths.py tests/test_cli_diff_bugs.py -v:
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_empty_dir_vs_zero_match_messages PASSED [ 15%]
    tests/test_cli_diff_bugs.py::TestDiffManifestPath::test_single_manifest_path_alone_exits_1 PASSED [ 49%]
    tests/test_cli_diff_bugs.py::TestDiffManifestPath::test_unfiltered_default_diff_fewer_than_two_runs_hints PASSED [ 50%]
    ============================= 125 passed in 11.82s =============================
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted stderr, stdout, and exit code of `python -m pubrun show bogus_token --dir <dir_with_one_run>` (code path: `_run_report` -> `_get_manifest_path` raises `FileNotFoundError`), showing exit code `1`, empty stdout, no `Failed to generate diagnostic report:` text, and the `pubrun status` and `logs, env, packages` hint. Also paste the passing E-02 test from `python -m pytest tests/test_cli_negative_paths.py -v` verifying default, `--json`, and `--jsonl` modes all exit `1` with empty stdout and the clean stderr hint.
  - Observed evidence:
    ```text
    === CMD: python -m pubrun show bogus_token --dir /tmp/tmpdap1nkvl/one_run_dir ===
    EXIT: 1
    STDOUT: ''
    STDERR: "[ERROR] Run directory 'bogus_token' does not exist or does not contain a manifest.json. Use 'pubrun status' to list available runs, or pass a valid section (logs, env, packages) or 'config'.\n"

    python3 -m pytest tests/test_cli_negative_paths.py tests/test_cli_diff_bugs.py -v:
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_show_missing_run_selector_exits_1_with_actionable_hint[default] PASSED [ 16%]
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_show_missing_run_selector_exits_1_with_actionable_hint[json] PASSED [ 16%]
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_show_missing_run_selector_exits_1_with_actionable_hint[jsonl] PASSED [ 17%]
    ============================= 125 passed in 11.82s =============================
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted output of `python -m pytest tests/test_bundle_cli.py -v` showing passing tests for all three refusal hint shapes: (1) manifest-only refusal (`test_real_gate_share_safety_refusal_in_process`) with `--redact-literal` and `--redact-pattern` present in stderr in human and `--json` modes and neither `--no-events` nor `--include-logs` printed; (2) log-file finding with `include_logs=True` showing `--include-logs` present and `--no-events` absent; (3) `events.jsonl` finding showing `--no-events` present and `--include-logs` absent; all three asserting exit code `1`, zero archive files written, empty stdout, and no leaked secret or home path echoed in either stream.
  - Observed evidence:
    ```text
    python3 -m pytest tests/test_bundle_cli.py -v:
    tests/test_bundle_cli.py::test_real_gate_share_safety_refusal_in_process PASSED [ 93%]
    tests/test_bundle_cli.py::test_real_gate_share_safety_refusal_log_finding_hints PASSED [ 96%]
    tests/test_bundle_cli.py::test_real_gate_share_safety_refusal_events_finding_hints PASSED [100%]
    ============================= 29 passed in 11.07s ==============================
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: (1) Pasted stdout and exit code of `python -m pubrun res <run_dir>` for a run whose `events.jsonl` is empty (code path: `_run_resources` -> `print_resources_report`), showing exit code `0`, `No resource samples found in events.jsonl.`, `sample_interval_seconds`, `depth`, `[events].enabled`, and `--sample-interval`. (2) Pasted output of a portable Python check over added lines of `git diff src/pubrun/__main__.py src/pubrun/report/diagnostics.py` confirming ASCII-only new CLI strings and zero em/en dashes (`U+2013`/`U+2014`). (3) Pasted output of `python -m pytest tests/test_cli_negative_paths.py tests/test_bundle_cli.py tests/test_cli_diff_bugs.py tests/test_reports.py tests/test_cli.py tests/test_json_cli_output.py -v` with every test passing (skips reported as skips). (4) Pasted output of `mypy`, `mypy --platform win32`, and `mypy --platform darwin` with no errors.
  - Observed evidence:
    ```text
    === CMD: python -m pubrun res /tmp/tmpdap1nkvl/one_run_dir/pubrun-20261130-120000-abc12345 ===
    EXIT: 0
    STDOUT:
    =================================================
                   RESOURCE MONITORING
    =================================================
    Run ID      : abc12345
    Script      : train.py
    Status      : completed
    RSS (main)   : peak 10.00 MB
    CPU (main)   : peak 12.5%

    No resource samples found in events.jsonl.
    Likely causes: the run ended before the first sample ([capture.resources].sample_interval_seconds defaults to 15 seconds), resource sampling was off ([capture.resources].depth = "off"), or event logging was off ([events].enabled = false). Lower sample_interval_seconds in .pubrun.toml (or pass pubrun exec --sample-interval for an exec run).

    ASCII check over git diff -U0 src/pubrun/__main__.py src/pubrun/report/diagnostics.py:
    added_lines=69 non_ascii=0 em_or_en_dashes=0
    OK: all added lines in src/pubrun/__main__.py and src/pubrun/report/diagnostics.py are ASCII-only with zero em/en dashes.

    python3 -m pytest tests/test_cli_negative_paths.py tests/test_bundle_cli.py tests/test_cli_diff_bugs.py tests/test_reports.py tests/test_cli.py tests/test_json_cli_output.py -v:
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_resource_commands_empty_events_jsonl[res] PASSED [  3%]
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_resource_commands_empty_events_jsonl[cpu] PASSED [  3%]
    tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_resource_commands_empty_events_jsonl[mem] PASSED [  3%]
    tests/test_reports.py::TestResourceMonitoring::test_print_resources_report_no_samples PASSED [ 47%]
    ======================== 421 passed in 90.18s (0:01:30) ========================

    mypy && mypy --platform win32 && mypy --platform darwin:
    Success: no issues found in 93 source files
    Success: no issues found in 93 source files
    Success: no issues found in 93 source files

    Full suite (aw suite):
    ================= 4044 passed, 2 skipped in 193.97s (0:03:13) ==================
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** This plan has zero open questions. Do not start until `3x0j7d` is executed (`- Item-Dependencies:`), so the `pubrun exec -- <command>` onboarding wording already exists.
2. **Scope fence:** Declared scope is the six paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit ykk38s -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push or tag without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize ykk38s`.
