# IPD: Fix analysis diff, regression, render, and benchmark harness bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/analysis/diff.py, src/pubrun/analysis/regression.py, src/pubrun/analysis/render.py, src/pubrun/_bench/harness.py, tests/test_cli_diff_bugs.py, tests/test_bench_command.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: medium
- Set: a1128-bugs
- Order: 7
- Highest E allocated: 05
- Author: Antigravity
- Id: d4fpad

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 5 changes.

## Goal

Fix five verified correctness defects across `pubrun.analysis` and `pubrun._bench` (`BUG-42` through `BUG-46`): Pass 0 baseline contamination on `file_read.py` scenarios, `HOME="/"` benchmark redaction corruption, hashed `*_PATH` sentinel splitting in `compare_manifests`, directory inode size comparison in `diff_data_files`, `_render_table` ignoring `wrap=True`, and unread `stderr=subprocess.PIPE` deadlock in `_stream_git_patch`.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Benchmark Pass 0 baseline isolation and `HOME="/"` redaction guard

- [ ] E-01 Fix `_run_baseline_pass` and `redact_result` in `src/pubrun/_bench/harness.py` (`BUG-42`, `BUG-43`), and add regression tests in `tests/test_bench_command.py`.
  - Depends on: none
  - Expected outcome: Pass 0 (`"uncaptured": True`) forces `PUBRUN_BENCH_FILE_MODE="baseline"` whenever present so `file_read.py` scenarios never import `pubrun` during baseline runs; and `redact_result` rejects degenerate `HOME` needles (`"/"`, `"\\"`, bare drive roots, `< 3` chars) so `/` in OS versions, Slurm partitions, and skip messages is never replaced with `<redacted>`.
  - Execution state: pending

### Task group 2: Guard hashed/redacted `*_PATH` sentinels in `compare_manifests`

- [ ] E-02 Fix `compare_manifests` in `src/pubrun/analysis/diff.py` (`BUG-44`) to skip `path_split` when either value is a `[HASHED:...]` or `[REDACTED]` sentinel, with a regression test in `tests/test_cli_diff_bugs.py`.
  - Depends on: none
  - Expected outcome: Comparing two manifests with hashed `SSL_KEY_PATH` (or any sensitive `*_PATH` env var) produces a `"standard"` scalar diff preserving the full `[HASHED:sha256:...]` strings rather than splitting on `":"`.
  - Execution state: pending

### Task group 3: Use `directory_fingerprint.total_size_bytes` in `diff_data_files` and avoid unread `stderr` pipe in `_stream_git_patch`

- [ ] E-03 Fix `diff_data_files` and `_stream_git_patch` in `src/pubrun/analysis/regression.py` (`BUG-45`, `BUG-46b`), with regression tests in `tests/test_cli_diff_bugs.py`.
  - Depends on: none
  - Expected outcome: Directory records in `diff_data_files` use `directory_fingerprint.total_size_bytes` (or `None` when absent) instead of filesystem inode `st_size`, preventing false cross-FS content-change diffs; and `_stream_git_patch` uses `stderr=subprocess.DEVNULL` so heavy git stderr output cannot deadlock into a spurious timeout.
  - Execution state: pending

### Task group 4: Honor `wrap=True` and clamp negative `max_length` in `_render_table`

- [ ] E-04 Fix `_cell`, `_summarize_change`, and `_render_table` in `src/pubrun/analysis/render.py` (`BUG-46a`), with a regression test in `tests/test_cli_diff_bugs.py`.
  - Depends on: none
  - Expected outcome: `print_diff(..., table=True, wrap=True, max_length=10)` prints full untruncated values matching `print_diff`'s docstring and default config, and negative `max_length` clamps to `0`.
  - Execution state: pending

### Task group 5: Subsystem validation

- [ ] E-05 Run targeted `pytest` and `mypy` validation on all modified analysis and benchmark harness files.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_cli_diff_bugs.py tests/test_diff_regression.py tests/test_diff_usability.py tests/test_render.py tests/test_bench_command.py tests/test_sample_hash_and_dir_consumers.py` and `mypy` pass with zero errors.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/_bench/harness.py` is tested via `tests/test_bench_command.py` and `benchmarks/test_benchmarks.py` (with `slow` marker for heavy multi-subprocess runs).
- `src/pubrun/bundle/share_safety.py` (`_clean_home_dir_candidates`) establishes the canonical degenerate-home filter (`"/"`, `"\\"`, bare drive roots, length `< 3`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-42 | High | Low (Functionality) | QA / Performance | `src/pubrun/_bench/harness.py` (`_run_baseline_pass`): copies `scn.env` verbatim including `PUBRUN_BENCH_FILE_MODE != "baseline"`, causing all five `file_read.py` scenarios to `import pubrun` and run full default tracking during Pass 0 (`"uncaptured": True`). |
| BUG-43 | High | Low (Functionality) | QA Engineer | `src/pubrun/_bench/harness.py` (`redact_result`): accepts `HOME="/"` (common in containers/CI/HPC) as a path needle and replaces every `/` character across benchmark JSON with `<redacted>`. |
| BUG-44 | High | Low (Functionality) | QA Engineer | `src/pubrun/analysis/diff.py` (`compare_manifests`): enters `path_split` for sensitive `*_PATH` env vars whose normalized value is `"[HASHED:sha256:...]"`, splitting the sentinel on `":"` into bogus path fragments. |
| BUG-45 | High | Low (Functionality) | Data Integrity | `src/pubrun/analysis/regression.py` (`diff_data_files`): reads directory `size_bytes` (POSIX inode block size, e.g. 4096 vs 64) instead of `directory_fingerprint.total_size_bytes`, causing false cross-FS `[CONTENT]` diffs and wrong displayed dataset sizes. |
| BUG-46 | Medium | Low (Functionality) | Software Engineer | `src/pubrun/analysis/render.py` (`_render_table`, `_summarize_change`) & `src/pubrun/analysis/regression.py` (`_stream_git_patch`): `_render_table` ignores `wrap=True` and slices negative `max_length` from the end; `_stream_git_patch` opens an unread `stderr=subprocess.PIPE` that can deadlock `git diff` on >64 KiB stderr output. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/_bench/harness.py` (Remediation Risk: Low — Functionality):** In `_run_baseline_pass`, if `"PUBRUN_BENCH_FILE_MODE"` is in `env`, set `env["PUBRUN_BENCH_FILE_MODE"] = "baseline"`. In `redact_result`, normalize `home = home.rstrip("/\\")` and reject empty, `"~"`, `"/"`, `"\\"`, bare Windows drive roots (`len == 2 and home[1] == ":"`), and `len(home) < 3`.
2. **`src/pubrun/analysis/diff.py` (Remediation Risk: Low — Functionality):** Skip the `path_split` branch in `compare_manifests` whenever `val_a` or `val_b` starts with `"[HASHED"` or equals `"[REDACTED]"`, falling through to `"standard"` scalar diff.
3. **`src/pubrun/analysis/regression.py` (Remediation Risk: Low — Functionality):** Add `_extract_effective_size_bytes(rec)` returning `directory_fingerprint.total_size_bytes` (or `None` when absent) for directory records (`entry_type == "directory"` or dict `directory_fingerprint`) and `size_bytes` for non-directory records. Pass `stderr=subprocess.DEVNULL` in `_stream_git_patch`.
4. **`src/pubrun/analysis/render.py` (Remediation Risk: Low — Functionality):** Pass `wrap` into `_cell` and `_summarize_change`, bypassing truncation when `wrap=True` and clamping `limit = max(0, max_length)` when `wrap=False`.

## Deferred / out of scope (with reason)

None in this child IPD.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Regression tests in `tests/test_bench_command.py` verifying Pass 0 sets `PUBRUN_BENCH_FILE_MODE="baseline"` (and creates no `pubrun` run directory) and `redact_result` preserves `/` when `HOME="/"`.
- Regression tests in `tests/test_cli_diff_bugs.py` verifying hashed `SSL_KEY_PATH` produces `"standard"` diff, directory records with differing inode `size_bytes` (4096 vs 64) and identical `directory_fingerprint.total_size_bytes` report no false `content_changed`, `print_diff(..., table=True, wrap=True, max_length=10)` does not truncate, and `_stream_git_patch` completes promptly when a subprocess writes >128 KiB to stderr.
- Run `python -m pytest tests/test_cli_diff_bugs.py tests/test_diff_regression.py tests/test_diff_usability.py tests/test_render.py tests/test_bench_command.py tests/test_sample_hash_and_dir_consumers.py` and `mypy`.

## Spec / documentation sync

N/A — fixes restore existing documented diff, render, and benchmark baseline contracts.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `python -m pytest tests/test_bench_command.py -v` output showing Pass 0 `PUBRUN_BENCH_FILE_MODE="baseline"` and `HOME="/"` redaction tests passing.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `python -m pytest tests/test_cli_diff_bugs.py -v` output showing hashed `SSL_KEY_PATH` scalar diff test passing.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `python -m pytest tests/test_cli_diff_bugs.py tests/test_diff_regression.py -v` output showing directory `total_size_bytes` diffing and >128 KiB stderr `_stream_git_patch` tests passing.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `python -m pytest tests/test_cli_diff_bugs.py tests/test_render.py -v` output showing `_render_table` `wrap=True` and negative `max_length` tests passing.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste full output of `python -m pytest tests/test_cli_diff_bugs.py tests/test_diff_regression.py tests/test_diff_usability.py tests/test_render.py tests/test_bench_command.py tests/test_sample_hash_and_dir_consumers.py` and `mypy` showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`) is required before executing this plan. Commit only changed paths through `aw commit <plan> -- <paths>`, paste real runner output for every `V-*` item, and transition the plan to `.aw/records/plans/executed/` only after every `E-*` is `performed` and every `V-*` is `pass`.
