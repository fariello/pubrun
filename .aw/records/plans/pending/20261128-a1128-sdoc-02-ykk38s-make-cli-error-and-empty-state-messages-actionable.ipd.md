# IPD: Make CLI error and empty-state messages actionable

- Date: 2026-11-28
- Kind: child
- Concern: self-documentation
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/report/diagnostics.py, tests/test_cli_negative_paths.py, tests/test_bundle_cli.py, tests/test_cli_diff_bugs.py, tests/test_reports.py
- Item-Dependencies: executed:3x0j7d
- Status: to-review
- Work-Kind: feature
- Priority: medium
- Set: a1128-sdoc
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: ykk38s

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess self-documentation (Antigravity): assessed; proposed 5 changes (SD-04)

## Goal

Upgrade six Command-Line Interface (CLI) error and empty-state paths so every failure or empty-data message explains what happened and tells the user the exact next command or flag to recover, without altering exit codes or JSON output contracts.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item updates one cohesive error/empty-state surface and is validated with observable CLI behavior. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Actionable CLI errors and empty-state guidance

- [ ] E-01 Enrich `_format_no_runs_error` and `_run_diff` insufficient-runs errors in `src/pubrun/__main__.py`
  - Depends on: none
  - Expected outcome: `_format_no_runs_error` appends actionable recovery hints (when 0 total runs: suggest running a tracked script, `pubrun exec -- <command>`, or `--dir <PATH>`; when 0 matched filters: suggest `pubrun status` or relaxing filter flags). `_run_diff` when fewer than 2 runs exist includes the same recovery hint or passing two explicit run paths. Existing exit codes remain unchanged.
  - Execution state: pending

- [ ] E-02 Handle `FileNotFoundError` explicitly in `pubrun.__main__._run_report`
  - Depends on: E-01
  - Expected outcome: `_run_report` catches `FileNotFoundError` separately from generic `Exception` so missing run selectors no longer print `"Failed to generate diagnostic report: ..."` and instead print the clean error plus guidance: `"Use 'pubrun status' to list available runs, or pass a valid section (logs, env, packages) or 'config'."`.
  - Execution state: pending

- [ ] E-03 Add recovery hints to `BundleShareSafetyError` output in `pubrun.__main__._run_bundle`
  - Depends on: E-02
  - Expected outcome: When `pubrun bundle` refuses export due to `BundleShareSafetyError`, stderr prints a concise recovery hint after listing the non-echoing findings: suggest passing `--redact-literal TEXT` or `--redact-pattern REGEX` for custom sensitive strings, or omitting `--include-logs` / passing `--no-events` if leaks originated in console logs or events.
  - Execution state: pending

- [ ] E-04 Sort `_PRIMARY_COMMANDS` and add close-match suggestions in `_SubcommandAwareArgumentParser.error` (`src/pubrun/__main__.py`)
  - Depends on: E-03
  - Expected outcome: Unknown-command errors list primary commands in alphabetical order (matching `pubrun --help`) and include `did you mean '<match>'?` via `difflib.get_close_matches` when a close match exists (for example, `pubrun stats` suggests `status`). Exit code remains `2`.
  - Execution state: pending

- [ ] E-05 Enrich empty resource-sample guidance in `src/pubrun/report/diagnostics.py` (`print_resources_report`) and add behavioral tests across CLI test modules
  - Depends on: E-04
  - Expected outcome: When `events.jsonl` is absent or contains zero resource samples in `pubrun res`, `pubrun cpu`, or `pubrun mem`, `print_resources_report` explains likely causes (the run completed faster than `[capture.resources].sample_interval_seconds`, `[capture.resources].depth = "off"`, or `[events].enabled = false`) and suggests lowering `sample_interval_seconds` in `.pubrun.toml`. Behavioral tests in `tests/test_cli_negative_paths.py`, `tests/test_bundle_cli.py`, `tests/test_cli_diff_bugs.py`, and `tests/test_reports.py` cover all five items.
  - Execution state: pending

## Project conventions discovered (Step 0)

- CLI errors route to stderr through `pubrun.report.output.error` (`_print_error`) and preserve deterministic exit codes (`1` for runtime/missing-data errors, `2` for CLI usage/flag errors).
- `pubrun.bundle.share_safety` errors must never echo raw leaked secrets, home paths, usernames, or hostnames.
- Tests exercise CLI commands and assert on real outputs and exit codes; no code-pinning tests.
- Code references use module and symbol names rather than bare line numbers.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| SD-04 | Medium | Low (usability) | Complete novice, UI/UX engineer | Six CLI error and empty-state messages fail to guide recovery: `_format_no_runs_error`, `_run_diff` (< 2 runs), `_run_report` missing-run `FileNotFoundError`, `_run_bundle` `BundleShareSafetyError`, `_SubcommandAwareArgumentParser.error` unsorted commands without typo suggestion, and `diagnostics.print_resources_report` bare no-samples notices. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/__main__.py` (`_format_no_runs_error`, `_run_diff`) - Remediation Risk: Low (usability):**
   - Update `_format_no_runs_error` so empty-directory errors suggest recording a run or passing `--dir`, and zero-match filter errors suggest `pubrun status` or widening filters.
   - Update `_run_diff` insufficient-runs error messages to suggest recording another run, passing `--dir`, or providing explicit run paths.
2. **`src/pubrun/__main__.py` (`_run_report`) - Remediation Risk: Low (usability):**
   - Add `except FileNotFoundError as e:` before `except Exception as e:` in `_run_report`, emitting the error cleanly with a pointer to `pubrun status` and valid section keywords (`logs`, `env`, `packages`, `config`).
3. **`src/pubrun/__main__.py` (`_run_bundle`) - Remediation Risk: Low (usability):**
   - After printing the structured non-echoing `BundleShareSafetyError` findings, emit one hint line pointing to `--redact-literal`, `--redact-pattern`, and `--no-events` / omitting `--include-logs`.
4. **`src/pubrun/__main__.py` (`main`, `_SubcommandAwareArgumentParser.error`) - Remediation Risk: Low (usability):**
   - Sort `_PRIMARY_COMMANDS` alphabetically and use `difflib.get_close_matches(bad_cmd, _PRIMARY_COMMANDS, n=1, cutoff=0.6)` to prepend `did you mean '<match>'?` when a close match is found.
5. **`src/pubrun/report/diagnostics.py` (`print_resources_report`) - Remediation Risk: Low (usability):**
   - Expand the missing-`events.jsonl` and zero-sample messages to explain short-run vs `[capture.resources].sample_interval_seconds` (default 15s) and `[capture.resources].depth` / `[events].enabled`.
6. **Tests (`tests/test_cli_negative_paths.py`, `tests/test_bundle_cli.py`, `tests/test_cli_diff_bugs.py`, `tests/test_reports.py`) - Remediation Risk: Low (functionality):**
   - Add behavioral assertions for each updated error/empty-state path while confirming existing exit codes and non-echoing share-safety invariants remain intact.

## Deferred / out of scope (with reason)

- None within SD-04; all six error/empty-state surfaces carry Low Remediation Risk and are proposed in full.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Run: `python -m pytest tests/test_cli_negative_paths.py tests/test_bundle_cli.py tests/test_cli_diff_bugs.py tests/test_reports.py tests/test_cli.py`
- Run `mypy src/pubrun/__main__.py src/pubrun/report/diagnostics.py`.

## Spec / documentation sync

- N/A: error/empty-state text improvements preserve all CLI flags, exit codes, and JSON schemas.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Paste stderr and exit codes from running `python -m pubrun show` and `python -m pubrun diff` against an empty `PUBRUN_OUTPUT_DIR` (code path: `pubrun.__main__._format_no_runs_error` and `pubrun.__main__._run_diff`), confirming actionable recovery hints and exit code `1`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste stderr and exit code from `python -m pubrun show bogus_token` (code path: `pubrun.__main__._run_report`), confirming no `"Failed to generate diagnostic report:"` wrapper and presence of `pubrun status` and valid section hints.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste passing `python -m pytest tests/test_bundle_cli.py` output including a test asserting that `BundleShareSafetyError` CLI output displays recovery flags (`--redact-literal` / `--redact-pattern`) without echoing any leaked value.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste stderr and exit code `2` from `python -m pubrun stats` (code path: `_SubcommandAwareArgumentParser.error`), confirming `did you mean 'status'?` and alphabetically sorted primary command choices.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste passing output of `python -m pytest tests/test_cli_negative_paths.py tests/test_bundle_cli.py tests/test_cli_diff_bugs.py tests/test_reports.py` and `mypy src/pubrun/__main__.py src/pubrun/report/diagnostics.py`, including behavioral verification of empty resource-sample guidance in `print_resources_report`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This plan must be reviewed and explicitly approved by a human (`Status: approved`) before execution, and executes after `3x0j7d` reaches `executed`. Do not auto-execute. When executed, commit only the scoped files via `aw commit`, paste real validation output in `V-01` through `V-05`, and move this IPD to `.aw/records/plans/executed/` as a post-gate lifecycle step.
