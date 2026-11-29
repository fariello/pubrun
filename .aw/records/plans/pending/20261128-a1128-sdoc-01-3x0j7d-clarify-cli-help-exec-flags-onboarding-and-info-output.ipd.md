# IPD: Clarify CLI help, exec flags, onboarding, and info output

- Date: 2026-11-28
- Kind: child
- Concern: self-documentation
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/status.py, tests/test_exec_cli.py, tests/test_cli.py, tests/test_cli_negative_paths.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: feature
- Priority: high
- Set: a1128-sdoc
- Order: 1
- Highest E allocated: 04
- Author: Antigravity
- Id: 3x0j7d

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess self-documentation (Antigravity): assessed; proposed 4 changes (SD-01, SD-02, SD-03 CLI slice, SD-05)

## Goal

Fix inaccurate and incomplete Command-Line Interface (CLI) help text, enable the missing `sample_hash` choice on `pubrun exec --file-level`, include `pubrun exec` in CLI first-run onboarding surfaces, and clarify `pubrun --info` output so users can discover and understand CLI capabilities directly at the point of use.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item covers one cohesive change with behavioral validation. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: CLI help, onboarding, and diagnostic info clarity

- [ ] E-01 Update `pubrun exec` parser flags in `src/pubrun/__main__.py` and add behavioral coverage in `tests/test_exec_cli.py`
  - Depends on: none
  - Expected outcome: In `pubrun.__main__.main` (`exec_parser`), `--file-level` accepts `["none", "name", "stat", "realpath", "sample_hash", "hash"]` (matching `pubrun.capture.file_io.FILE_IO_LEVELS`) with a clear description of progressive levels, and `--dir` uses a write-oriented help message ("Override the output directory where the new run folder is written (default: configured output_dir, PUBRUN_OUTPUT_DIR, or ./runs).") instead of reusing `_DIR_HELP` ("...to scan"). `tests/test_exec_cli.py` verifies `pubrun exec --file-level sample_hash` succeeds and records a `sampled_3x1mib_v1` digest and `pubrun exec --help` reflects both updates.
  - Execution state: pending

- [ ] E-02 Clarify `diff`, `bench`, and `report` `--help` descriptions in `src/pubrun/__main__.py` and verify in `tests/test_cli.py`
  - Depends on: E-01
  - Expected outcome: In `pubrun.__main__.main`: (1) `diff_parser` states that `--wrap` is enabled by default (`[diff].wrap = true`) and that `--max-length` applies in inline mode only with `--no-wrap` (default 300 characters, or `[diff].max_string_length`); (2) `bench_parser` clearly distinguishes `--no-contribute` (still prints the share-safety summary block and respects `--prepare-submission`, skips GitHub publication) from `--no-submit` (suppresses both the summary block and GitHub publication offer, printing only output paths); (3) hidden `report_parser` description states it is a backward-compatible alias of `pubrun show`. Behavioral help checks in `tests/test_cli.py` pass.
  - Execution state: pending

- [ ] E-03 Align CLI first-run onboarding in `src/pubrun/__main__.py` and `src/pubrun/status.py` to include `pubrun exec`, with behavioral checks in `tests/test_cli.py` and `tests/test_cli_negative_paths.py`
  - Depends on: E-02
  - Expected outcome: Top-level `pubrun --help` Quick start epilog, bare `pubrun` empty-state guidance, `pubrun init` post-creation output in `src/pubrun/__main__.py`, and `_NO_RUNS_GUIDANCE` in `src/pubrun/status.py` all include `pubrun exec -- <command>` alongside `import pubrun` so non-Python users discover tracking immediately. Existing and new CLI tests in `tests/test_cli.py` and `tests/test_cli_negative_paths.py` pass.
  - Execution state: pending

- [ ] E-04 Clarify `pubrun --info` output in `src/pubrun/__main__.py` (`_show_info`) and add behavioral assertions in `tests/test_cli.py`
  - Depends on: E-03
  - Expected outcome: `pubrun.__main__._show_info` prints banner `"pubrun Environment & Hardware Diagnostics"`, annotates `patch_console` with the effective `[console].capture_mode` (making clear that `"auto"` permits console wrapping while `capture_mode = "off"` keeps it inactive by default), and labels the invocation section `"--- [ Live Probe Invocation ] ---"` so users do not mistake the `pubrun --info` invocation for a recorded user script. Behavioral assertions in `tests/test_cli.py` pass.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Core library stays Python standard-library-only on Python 3.11+ (`tomli` on 3.8-3.10); `pubrun.__main__` imports capture and report helpers lazily inside subcommand handlers.
- Tests must validate observable behavior (CLI stdout/stderr, exit codes, generated manifests) rather than inspecting production source text.
- Commits must be path-scoped via `aw commit`, and user-facing text avoids em/en dashes.
- Code references use module and symbol names rather than bare line numbers.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| SD-01 | High | Low (functionality) | Power user, Complete novice | `pubrun.__main__.main` (`exec_parser`) omits `"sample_hash"` from `--file-level` choices even though `pubrun.exec_wrapper.runner.run_exec` delegates to `pubrun.capture.file_io.register_file_provenance` (which supports `sample_hash`), and reuses `_DIR_HELP` ("Override the output directory to scan") on a write command. |
| SD-02 | Medium | Low (usability) | Complete novice, UI/UX engineer | `diff_parser` hides that `--wrap` is default-on so `--max-length` is ignored without `--no-wrap`; `bench_parser` gives near-identical descriptions to `--no-contribute` and `--no-submit`; hidden `report_parser` omits that it is an alias of `pubrun show`. |
| SD-03 | Medium | Low (usability) | Complete novice | CLI onboarding (`pubrun --help` Quick start, bare `pubrun` empty-state, `pubrun init`, and `pubrun.status._NO_RUNS_GUIDANCE`) mentions only `import pubrun` and omits `pubrun exec -- <command>`. |
| SD-05 | Medium | Low (usability) | Complete novice, UI/UX engineer | `pubrun.__main__._show_info` uses banner `"pubrun Hardware Diagnostics"`, shows `patch_console: True` without displaying effective `[console].capture_mode` (default `"off"`), and labels its own CLI argv as `"Invocation Details"`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/__main__.py` (`main`, `exec_parser`) - Remediation Risk: Low (functionality):**
   - Update `--file-level` `choices` from `["none", "name", "stat", "realpath", "hash"]` to `["none", "name", "stat", "realpath", "sample_hash", "hash"]` and note that `sample_hash` computes a bounded 3x1 MiB sampled digest.
   - Replace `_DIR_HELP` on `exec_parser`'s `--dir` option with a dedicated write-oriented help string.
2. **`src/pubrun/__main__.py` (`main`, `diff_parser`, `bench_parser`, `report_parser`) - Remediation Risk: Low (usability):**
   - Update `diff_parser`'s `--wrap`, `--no-wrap`, and `--max-length` help strings to state the default (`--wrap` on via `[diff].wrap`, `--max-length` default 300 chars and effective in inline mode only with `--no-wrap`).
   - Update `bench_parser`'s `--no-contribute` and `--no-submit` help strings to explain that `--no-contribute` still prints the share-safety summary block while `--no-submit` suppresses both the block and the contribution prompt.
   - Update `report_parser`'s description to begin with `"Backward-compatible alias of 'pubrun show'."`.
3. **`src/pubrun/__main__.py` (`main`) and `src/pubrun/status.py` (`_NO_RUNS_GUIDANCE`) - Remediation Risk: Low (usability):**
   - Add a `pubrun exec -- <command>` line to the top-level `--help` Quick start epilog, bare `pubrun` empty-state output, `pubrun init` next-steps output, and `status._NO_RUNS_GUIDANCE`.
4. **`src/pubrun/__main__.py` (`_show_info`) - Remediation Risk: Low (usability):**
   - Rename banner to `"pubrun Environment & Hardware Diagnostics"`, resolve and print effective `[console].capture_mode` alongside `patch_console` (with a one-line note that `patch_console: True` means permitted by mode, active only when `capture_mode != "off"`), and rename the invocation header to `"--- [ Live Probe Invocation ] ---"`.

## Deferred / out of scope (with reason)

- Actionable CLI error and empty-state paths (`SD-04`) are assigned to child plan `ykk38s`.
- TUI onboarding (`RunDetailsView.show_onboarding`) and TUI widget labels (`SD-06`, `SD-07`) are assigned to child plan `499yzi`.
- Public Python API docstrings (`SD-08`) are assigned to child plan `x4ggi3`; root `pubrun.report` binding (`SD-09`) is deferred in orchestrator `39h53h` (Medium-High Remediation Risk on `functionality`).

## Scope check

- Over-scope: none.
- Under-scope: none; all targeted CLI help, onboarding, and `--info` findings are covered with behavioral tests.

## Required tests / validation

- Run targeted suites: `python -m pytest tests/test_exec_cli.py tests/test_cli.py tests/test_cli_negative_paths.py tests/test_status.py`
- Verify CLI outputs directly via `python -m pubrun exec --help`, `python -m pubrun diff --help`, `python -m pubrun bench --help`, `python -m pubrun report --help`, `python -m pubrun --help`, and `python -m pubrun --info`.
- Run `mypy src/pubrun/__main__.py src/pubrun/status.py`.

## Spec / documentation sync

- N/A for external docs in this child plan; `docs/cli.md` can optionally mirror `--file-level sample_hash` in a documentation pass, while this plan keeps scope strictly inside shipped product code and tests.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Paste output of `python -m pubrun exec --help` showing `sample_hash` in `--file-level` and write-oriented `--dir` help, plus pasted `python -m pytest tests/test_exec_cli.py` output confirming a `pubrun exec --file-level sample_hash` run succeeds and writes a `sampled_3x1mib_v1` record in `manifest.json` (code path: `pubrun.__main__._run_exec` -> `pubrun.exec_wrapper.runner.run_exec` -> `pubrun.capture.file_io.register_file_provenance`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste relevant snippets of `python -m pubrun diff --help`, `python -m pubrun bench --help`, and `python -m pubrun report --help` showing the clarified `--max-length`/`--wrap`, `--no-contribute`/`--no-submit`, and alias descriptions, plus passing `python -m pytest tests/test_cli.py` output.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste output of `python -m pubrun --help`, bare `python -m pubrun` in a temporary empty runs dir, `python -m pubrun init` in a temp dir, and `python -m pubrun status` in an empty runs dir showing `pubrun exec`, plus passing `python -m pytest tests/test_cli.py tests/test_cli_negative_paths.py tests/test_status.py` output.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste output of `python -m pubrun --info` showing the updated banner, effective `[console].capture_mode` annotation, and live-probe invocation label, plus passing `python -m pytest tests/test_cli.py` and `mypy src/pubrun/__main__.py src/pubrun/status.py` output.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This plan must be reviewed and explicitly approved by a human (`Status: approved`) before execution. Do not auto-execute. When executed, commit only the scoped files via `aw commit`, paste actual validation output in `V-01` through `V-04`, and move this IPD to `.aw/records/plans/executed/` as a post-gate lifecycle step.
