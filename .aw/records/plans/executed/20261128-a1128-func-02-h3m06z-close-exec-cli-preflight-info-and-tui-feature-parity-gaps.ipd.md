# IPD: Close exec CLI, preflight, info, and TUI feature parity gaps

- Date: 2026-11-28
- Kind: child
- Concern: functionality
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/report/reproducibility.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/diff.py, tests/test_exec_consumers.py, tests/test_tui.py
- Item-Dependencies: executed:scycky
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: feature
- Priority: medium
- Set: a1128-func
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: h3m06z

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: h3m06z verified (set a1128-func, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-003, PR-004, PR-005, PR-006, PR-007, PR-008
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess functionality (Antigravity): assessed; proposed 4 changes (`FUNC-02`, `FUNC-03`, `FUNC-04`, `FUNC-08`).

## Goal

Close four shipped-feature parity gaps across `pubrun exec`, offline preflight, `--info`, and the Terminal User Interface (TUI): expose `sample_hash` on `pubrun exec --file-level`, verify `exec` executables and local container images during `pubrun inspect --preflight` and `pubrun rerun --preflight`, report `force_console` in `pubrun --info`, and bring TUI rerun, details, and diff panels into parity with Command-Line Interface (CLI) capabilities.

### Parity scope diagram

```mermaid
flowchart LR
    CLI["pubrun exec --file-level sample_hash + pubrun --info"] --> FIO["file_io.register_file_provenance() / _modes.MODES"]
    PRE["pubrun inspect/rerun --preflight"] --> EX["reproducibility._preflight_source() -> entrypoint_executable + entrypoint_container_image"]
    TUI_A["TUI ActionsPanel._build_rerun_command()"] -->|"exec_wrapper in .pubrun.lock"| NR["Direct non-Python rerun command"]
    TUI_D["TUI RunDetailsView"] --> META["Reconciliation + exec executable/container + data_files"]
    TUI_F["TUI DiffView"] --> REG["analysis.regression.build_regression_deltas()"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Cross-Set sibling overlap rule (applies to `E-01` through `E-05`): pending plans `1vjfcg` (Set `a1128-usecase`, Order 2: `--file-level sample_hash` and `_preflight_source` `entrypoint_executable`), `ogpfbh` (Set `a1128-usecase`, Order 3: `_build_rerun_command` and `RunDetailsView` executable metadata), `ll3flk` (Set `a1128-usecase`, Order 1: `RunDetailsView` reconciliation metadata), and `ycln5u` (Set `a1128-uiux`, Order 2: `DiffView` `build_regression_deltas`) overlap files and behaviors in this plan. Before editing any file, inspect the current code; if a sibling already landed an equivalent option, check, finding code, or helper, keep the shipped check/finding/helper names without duplicating them, verify them against this plan's contract, and add only the remaining behavior (such as `force_console`, container-image preflight, `data_files` summary, and empty-token guards) and tests.

### Task group 1: CLI parity (`pubrun exec --file-level` and `pubrun --info`)

- [x] E-01 Add `"sample_hash"` to `pubrun exec --file-level` choices and include `force_console` in `pubrun --info` inside `src/pubrun/__main__.py`
  - Depends on: none
  - Expected outcome: `pubrun exec --file-level sample_hash --input <path> -- <cmd>` is accepted by the argument parser in `src/pubrun/__main__.py` (choices ordered as `["none", "name", "stat", "realpath", "sample_hash", "hash"]`, matching `src/pubrun/capture/file_io.py::FILE_IO_LEVELS`, with updated help text) and records `sampled_3x1mib_v1` digests (`hash_status == "sampled"`, `bytes_hashed == 3145728`) for regular files larger than 3 mebibytes (MiB) and `dir_fingerprint_v1` fingerprints for directory datasets. `src/pubrun/__main__.py::_show_info` includes `"force_console": False` in its fallback behavior dictionary and prints `force_console` using `bool(behavior.get("force_console", False))` (so non-`full` modes display `False` rather than `None`, and `full` displays `True`) alongside `auto_start`, `global_hooks`, `patch_subprocesses`, `patch_console`, and `signal_hooks`.
  - Execution state: performed

### Task group 2: Offline preflight verification for `pubrun exec` runs

- [x] E-02 Extend `src/pubrun/report/reproducibility.py::_preflight_source` to verify recorded `invocation.executable` and local container image identity when `entrypoint_type == "exec"`
  - Depends on: none
  - Expected outcome: When `assess_run(..., preflight=True)` or `compare_with_current_environment(...)` inspects an `entrypoint_type == "exec"` manifest, `_preflight_source` runs a dedicated `exec` branch before the `entrypoint_script` fallback (emitting `entrypoint_executable`, and NOT `entrypoint_script`, while leaving non-`exec` entrypoints unchanged):
    - Missing identity: if `invocation.executable` is absent/non-dict or records neither `path` nor `real_path`, emit `entrypoint_executable` with `comparison="not_checked"`, `evidence_status="not_checked"`, `impact="informational"`.
    - Path and permission verification: resolve relative `path` against `Path(cwd) if cwd is not None else Path.cwd()`, falling back to `real_path` (matching the script branch). If missing or not a regular file, emit `comparison="mismatch"` with `WARN`, `impact="material"`, and finding `preflight_executable_missing` (optionally including `shutil.which` basename hint in `details`). On Portable Operating System Interface (POSIX) (`os.name != "nt"`), if the resolved regular file lacks execute permission (`not os.access(resolved, os.X_OK)`), emit `comparison="mismatch"` with `WARN`, `impact="material"`, and finding `preflight_executable_not_executable`.
    - Digest and size verification (strictly read-only, offline, never executing the binary or probing `--version`): when `check_hashes=True` and `invocation.executable.sha256` is recorded, check `st.st_size > max_hash_bytes` (`not_checked`), catch `OSError` during `_stream_file_digest` (`mismatch` + `preflight_executable_missing`), and emit `match` on digest equality or `mismatch` with `WARN`, `impact="material"`, and finding `preflight_executable_hash_mismatch` on difference. When `check_hashes=False` or `sha256` is absent, compare `invocation.executable.size_bytes` (strict non-boolean integer) if recorded, emitting `mismatch` with finding `preflight_executable_size_mismatch` on difference or `unknown`/`not_checked` otherwise.
    - Local container image verification: when `invocation.executable.container` is a dict with a non-empty local `image_path` string (leaving remote registry references where `image_path` is `None` untouched), emit `entrypoint_container_image` using the same read-only stat + `max_hash_bytes`-bounded `_stream_file_digest` logic against `image_sha256` and `image_size_bytes` (with findings `preflight_container_image_missing`, `preflight_container_image_hash_mismatch`, and `preflight_container_image_size_mismatch`).
  - Execution state: performed

### Task group 3: TUI parity (`actions.py`, `details.py`, `diff.py`)

- [x] E-03 Fix `src/pubrun/tui/widgets/actions.py::_build_rerun_command` to honor `exec_wrapper` in `.pubrun.lock`, handle empty tokens safely, and guard optional `textual` imports
  - Depends on: none
  - Expected outcome: For lock-only `pubrun exec` runs (`bool(lock_data.get("exec_wrapper"))` is true), `_build_rerun_command` constructs the direct non-Python rerun command without prepending `"python"` (matching `src/pubrun/exec_wrapper/identity.py::build_exec_invocation` on both POSIX and Windows), and returns `"-"` when `tokens` is empty (preventing malformed `"cd <cwd> && "` strings and matching `ActionsPanel.display_run`'s sentinel). Standard Python runs keep existing `"python"` formatting. Optional `textual`/`rich` imports in `src/pubrun/tui/widgets/actions.py` use a `try/except ImportError` guard (matching `src/pubrun/tui/widgets/details.py`) so pure helpers like `_build_rerun_command` remain importable and testable in `no-tui` environments.
  - Execution state: performed
- [x] E-04 Update `src/pubrun/tui/widgets/details.py` (`RunDetailsView`) and `src/pubrun/tui/widgets/diff.py` (`DiffView`) to surface reconciliation metadata, `exec` executable/container info, `data_files` summary, and regression deltas
  - Depends on: none
  - Expected outcome:
    - `src/pubrun/tui/widgets/details.py` adds pure, Textual-free formatting helpers (sanitizing control/ANSI characters and escaping markup via `_escape_markup`, while tolerating non-dict/malformed sections): (1) reconciliation summary reading `run_info.reconciliation` dict (`adapter`, `status`, `reason`, `confidence`, `detail`, falling back to `run_info.reconciliation_adapter`/`reconciliation_reason`) when `run_info.reconciled` is true; (2) `invocation.executable` summary (`path`/`real_path`, `format`, `version`, and `container` runtime/image when present) for `exec` runs; and (3) concise `data_files` provenance summary (counts of `inputs`, `outputs`, `mixed`, plus `records_truncated` or `capture_state.status` when non-complete). `RunDetailsView.update_general_pane` renders all three sections when present.
    - `src/pubrun/tui/widgets/diff.py` guards optional `textual`/`rich` imports with `try/except ImportError` (matching `details.py`), adds a pure Textual-free helper formatting non-empty `phase_timing`, `data_files`, and `contention` regression deltas (sanitizing control/ANSI characters via `src/pubrun/analysis/render.py::_sanitize_untrusted_text`), calls `build_regression_deltas(manifest_a, manifest_b, run_dir_a=Path(str(run_dir_a)), run_dir_b=Path(str(run_dir_b)), include_git_diff=False)` inside a defensive `try/except` in `DiffView.run_difference`, and accepts optional `regression_deltas: Optional[Dict[str, Any]] = None` in `DiffView.render_diff_report` so active regression sections render via `rich.text.Text` and the `"No differences detected between the selected runs."` fallback fires only when both manifest diffs and regression deltas are empty.
  - Execution state: performed

### Task group 4: Behavioral tests and cross-IPD regression validation

- [x] E-05 Add behavioral tests in `tests/test_exec_consumers.py` and `tests/test_tui.py` and run combined regression tests and `mypy` across `scycky` and `h3m06z`
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: New behavioral tests verify: (1) `python -m pubrun exec --file-level sample_hash` with a regular file larger than 3 MiB (`sampled_3x1mib_v1`, `hash_status == "sampled"`, `bytes_hashed == 3145728`) and a directory (`dir_fingerprint_v1`), and `python -m pubrun --info` reporting `force_console` as `False` under default/non-`full` mode and `True` under `PUBRUN_IMPORT_MODE=full`; (2) `assess_run(..., preflight=True)` for matching, hash-modified, size-modified (`check_hashes=False`), missing, non-executable (POSIX), missing-identity, and `max_hash_bytes`-exceeding `exec` binaries plus local container image match/mismatch/missing and remote image (`image_path: None`) pass-through; (3) TUI `_build_rerun_command` on `exec_wrapper` lock files (POSIX, Windows, and empty tokens returning `"-"`) and standard Python locks without requiring `textual`; (4) TUI detail formatting helpers (including ANSI/markup-injection payloads and malformed sections) for reconciliation, `exec` executable/container, and `data_files`; and (5) TUI diff regression rendering (including phase-only regression where manifest diff is empty). The combined regression suite and `mypy` pass with zero failures and zero errors.
  - Execution state: performed

## Project conventions discovered (Step 0)

- Cite code by symbol (`path::Symbol`) or quoted content string, never bare line numbers (`IPD-C801`).
- TUI pure helpers in `src/pubrun/tui/widgets/` (such as `_build_rerun_command`, `_filter_package_rows`, `_format_subprocess_rows`, and the new details/diff formatters) must remain importable and testable even when optional `textual` dependencies are absent (CI runs a `no-tui` job without `textual`).
- All user-controlled text displayed in Textual/Rich panes must strip ANSI/control characters and escape markup (`_escape_markup` for `Static.update(str)` or `rich.text.Text` for `RichLog.write`).
- Preflight checks in `src/pubrun/report/reproducibility.py` must be strictly read-only, offline, never execute wrapped binaries, and enforce `max_hash_bytes` via `_stream_file_digest`.
- Tests must assert observable behavior and outcomes only; never write code-pinning tests.

## Findings

| ID | Severity | Remediation Risk | Summary |
|---|---|---|---|
| `FUNC-02` | Medium | Low (`functionality`) | `src/pubrun/__main__.py::main` (`exec_parser` `--file-level`) omits `"sample_hash"` from CLI `choices`, blocking CLI access to `sampled_3x1mib_v1` and `dir_fingerprint_v1` that `src/pubrun/exec_wrapper/runner.py::run_exec` and `src/pubrun/capture/file_io.py::FILE_IO_LEVELS` already support. |
| `FUNC-03` | Medium | Low (`functionality`) | `src/pubrun/report/reproducibility.py::_preflight_source` short-circuits on `entrypoint_type != "script"` and never verifies `invocation.executable` or local `invocation.executable.container.image_path` for `exec` runs. |
| `FUNC-04` | Medium | Low (`functionality`) | `src/pubrun/tui/widgets/actions.py::_build_rerun_command` unconditionally prepends `"python"` for lock-only `exec` runs; `src/pubrun/tui/widgets/details.py::RunDetailsView` omits reconciliation, `exec` executable/container, and `data_files`; `src/pubrun/tui/widgets/diff.py::DiffView` omits `src/pubrun/analysis/regression.py::build_regression_deltas`. |
| `FUNC-08` | Low | Low (`functionality`) | `src/pubrun/__main__.py::_show_info` omits `force_console` from reported import-mode behavior flags (and `src/pubrun/_modes.py::MODES` defines `"force_console"` only on `"full"`). |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/__main__.py` (`exec_parser`, `_show_info`)**: Add `"sample_hash"` to `--file-level` `choices` between `"realpath"` and `"hash"` (matching `src/pubrun/capture/file_io.py::FILE_IO_LEVELS`) and update its help string; add `"force_console": False` to `_show_info`'s fallback dict and print `bool(behavior.get("force_console", False))`.
2. **`src/pubrun/report/reproducibility.py::_preflight_source`**: Before the `entrypoint_script` fallback, add an `entrypoint_type == "exec"` branch that inspects `invocation.executable` (`path`/`real_path`, `sha256`, `size_bytes`) with read-only stat, POSIX `os.X_OK` check, and `max_hash_bytes`-bounded `_stream_file_digest`, emitting `entrypoint_executable` (and no `entrypoint_script`) with findings `preflight_executable_missing`, `preflight_executable_not_executable`, `preflight_executable_hash_mismatch`, and `preflight_executable_size_mismatch`. When `invocation.executable.container` specifies a local `image_path`, emit `entrypoint_container_image` using the same bounded read-only verification against `image_sha256` and `image_size_bytes` (`preflight_container_image_missing`, `preflight_container_image_hash_mismatch`, `preflight_container_image_size_mismatch`).
3. **`src/pubrun/tui/widgets/actions.py` (`_build_rerun_command`, imports)**: Wrap optional `textual`/`rich` imports in `try/except ImportError` (matching `src/pubrun/tui/widgets/details.py`); when `bool(lock_data.get("exec_wrapper"))` is true, return `"-"` if `tokens` is empty and otherwise set `cmd_tokens = tokens` (matching `src/pubrun/exec_wrapper/identity.py::build_exec_invocation` across POSIX and Windows).
4. **`src/pubrun/tui/widgets/details.py` (`RunDetailsView`) and `src/pubrun/tui/widgets/diff.py` (`DiffView`)**: Add Textual-free, sanitized formatting helpers in `details.py` for reconciliation (`run_info.reconciliation` dict + `reconciliation_adapter`/`reconciliation_reason` fallbacks), `invocation.executable`/container metadata, and `data_files` summary, and render them in `RunDetailsView.update_general_pane`. In `diff.py`, wrap optional `textual`/`rich` imports in `try/except ImportError`, add a Textual-free regression-delta line formatter, invoke `build_regression_deltas(manifest_a, manifest_b, run_dir_a=Path(str(run_dir_a)), run_dir_b=Path(str(run_dir_b)), include_git_diff=False)` inside a defensive `try/except` in `DiffView.run_difference`, pass optional `regression_deltas` to `render_diff_report`, render non-empty sections via `rich.text.Text`, and suppress the `"No differences detected..."` line when regression deltas are present.
5. **`tests/test_exec_consumers.py` and `tests/test_tui.py`**: Add unit and subprocess CLI behavioral tests for every change above (keeping pure helper tests runnable without `textual`) and run the cross-IPD regression suite and `mypy`.

## Deferred / out of scope (with reason)

- Documentation updates for `pubrun exec --file-level sample_hash` (`docs/cli.md`, `docs/functional_spec.md`) are owned by child IPD `cs3zg3` (`Order 03`).
  - Carrier: cs3zg3
- Replacing TUI's local raw ZIP archive action with full `pubrun bundle` export options is out of scope unless requested as a dedicated TUI enhancement.
  - Carrier-Declined: out of scope for this functionality parity pass; no current requirement to replace TUI raw ZIP archiving with `pubrun bundle`.

## Scope check

- Over-scope: none. Only the four verified Low-risk functionality gaps (`FUNC-02`, `FUNC-03`, `FUNC-04`, `FUNC-08`) and their tests are included.
- Under-scope: none. All CLI, preflight, and TUI code paths, `no-tui` import safety, cross-Set overlap rules, and cross-IPD merge tests with `scycky` are covered.

## Required tests / validation

Run `python -m pytest tests/test_exec_cli.py tests/test_exec_consumers.py tests/test_exec_runner.py tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_reproducibility_e2e.py tests/test_reconcile_consumers.py tests/test_reconcile_cli.py` and `mypy`, and paste actual runner output.

## Spec / documentation sync

Documentation updates for `pubrun exec --file-level sample_hash` are scheduled in sibling child IPD `cs3zg3` (`Order 03`, depending on `executed:h3m06z`).

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `pytest` output exercising `python -m pubrun exec --file-level sample_hash` on a regular file larger than 3 MiB (verifying `sampled_3x1mib_v1`, `hash_status == "sampled"`, and `bytes_hashed == 3145728`) and a directory (verifying `dir_fingerprint_v1`), and `python -m pubrun --info` verifying `force_console` prints `False` by default and `True` under `PUBRUN_IMPORT_MODE=full` (code paths: `src/pubrun/__main__.py::main` and `src/pubrun/__main__.py::_show_info`).
  - Observed evidence: `python3 -m pytest tests/test_exec_consumers.py::TestExecCliAndInfoParity -v` -> `tests/test_exec_consumers.py::TestExecCliAndInfoParity::test_exec_cli_file_level_sample_hash_large_file_and_directory PASSED [ 50%]`, `tests/test_exec_consumers.py::TestExecCliAndInfoParity::test_info_reports_force_console_false_by_default_and_true_under_full_mode PASSED [100%]`, `2 passed in 0.90s` (exit 0); also `python3 -m pytest tests/test_cli.py -q` -> `124 passed in 39.37s` (exit 0). Verified `exec_parser` `--file-level` accepts `sample_hash` (shipped in `FILE_IO_LEVELS` order by sibling `1vjfcg` and verified here) and `_show_info` prints `force_console:       False` by default and `force_console:       True` under `PUBRUN_IMPORT_MODE=full`.
  - Result: pass
- [x] V-02 validates E-02
  - Required evidence: Pasted `pytest` output from `tests/test_exec_consumers.py` exercising `assess_run(..., preflight=True)` on `exec` manifests with matching binary, hash-modified binary (`preflight_executable_hash_mismatch`), size-modified binary with `check_hashes=False` (`preflight_executable_size_mismatch`), missing binary (`preflight_executable_missing`), non-executable POSIX binary (`preflight_executable_not_executable`), missing identity (`not_checked`), `max_hash_bytes`-exceeding binary (`not_checked`), local container image match/mismatch/missing, and remote container image (`image_path: None`) pass-through (code path: `src/pubrun/report/reproducibility.py::_preflight_source`).
  - Observed evidence: `python3 -m pytest tests/test_exec_consumers.py::TestExecAndContainerPreflight -v` -> `tests/test_exec_consumers.py::TestExecAndContainerPreflight::test_exec_binary_preflight_all_states_and_never_executes_binary PASSED [ 50%]`, `tests/test_exec_consumers.py::TestExecAndContainerPreflight::test_local_container_image_preflight_and_remote_passthrough PASSED [100%]`, `2 passed in 1.20s` (exit 0); also `python3 -m pytest tests/test_exec_and_scheduler_parity.py tests/test_reconciliation_downstream_use_cases.py -q` -> `31 passed in 8.65s` (exit 0). Verified `_preflight_source` (via `_preflight_exec_executable` and `_preflight_exec_container_image`) checks executable and local container image identity read-only without emitting `entrypoint_script` or executing the binary, and leaves remote registry references (`image_path: None`) untouched.
  - Result: pass
- [x] V-03 validates E-03
  - Required evidence: Pasted `pytest` output from `tests/test_tui.py` demonstrating `_build_rerun_command` returns a direct non-Python command (no `"python"` prefix) on POSIX and Windows when `exec_wrapper` is true in `.pubrun.lock`, returns `"-"` when `exec_wrapper` is true and tokens are empty, keeps `"python"` for standard Python locks, and imports cleanly without `textual` (code path: `src/pubrun/tui/widgets/actions.py::_build_rerun_command`).
  - Observed evidence: `python3 -m pytest tests/test_tui.py::TestBuildRerunCommand tests/test_tui.py::TestTuiParityPureHelpers::test_build_rerun_command_exec_wrapper_posix_windows_empty_and_python tests/test_tui.py::TestTuiParityPureHelpers::test_actions_details_and_diff_helpers_import_without_textual_or_rich -v` -> `4 passed in 0.75s` (exit 0). Verified POSIX and Windows `exec_wrapper` direct commands, empty-token `"-"` sentinel, preserved Python lock formatting, and clean import in an isolated subprocess blocking both `textual` and `rich`.
  - Result: pass
- [x] V-04 validates E-04
  - Required evidence: Pasted `pytest` output from `tests/test_tui.py` verifying `RunDetailsView` and its pure helpers render sanitized, markup-escaped reconciliation metadata (`run_info.reconciliation`), `exec` executable/container info, and `data_files` summary (tolerating malformed sections), and verifying `DiffView` and its pure formatter render `build_regression_deltas` sections (including suppressing `"No differences detected..."` when only phase timing deltas exist) (code paths: `src/pubrun/tui/widgets/details.py`, `src/pubrun/tui/widgets/diff.py`).
  - Observed evidence: `python3 -m pytest tests/test_tui.py::TestTuiParityPureHelpers::test_details_pure_helpers_reconciliation_exec_data_files_sanitization_and_malformed tests/test_tui.py::TestTuiParityPureHelpers::test_diff_regression_delta_formatter_pure_python_and_sanitization tests/test_tui.py::TestTuiParityPilotRendering -v` -> `3 passed in 1.34s` (exit 0). Verified pure Textual-free helpers (`_format_reconciliation_lines`, `_format_exec_executable_lines`, `_format_data_files_lines`, `_format_regression_delta_lines`), ANSI/markup sanitization, malformed-section tolerance, and live Textual Pilot rendering in `RunDetailsView` and `DiffView` (including suppressing `"No differences detected between the selected runs."` on a phase-only regression).
  - Result: pass
- [x] V-05 validates E-05
  - Required evidence: Pasted combined runner outputs for `python -m pytest tests/test_exec_cli.py tests/test_exec_consumers.py tests/test_exec_runner.py tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_reproducibility_e2e.py tests/test_reconcile_consumers.py tests/test_reconcile_cli.py` and `mypy`, both exiting with code 0 (confirming zero merge regressions across `scycky` and `h3m06z`).
  - Observed evidence: `python3 -m pytest tests/test_exec_cli.py tests/test_exec_consumers.py tests/test_exec_runner.py tests/test_tui.py tests/test_tui_bugs.py tests/test_tui_widgets.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_reproducibility_e2e.py tests/test_reconcile_consumers.py tests/test_reconcile_cli.py` -> `393 passed in 210.13s (0:03:30)` (exit 0); `mypy` -> `Success: no issues found in 92 source files` (exit 0).
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`), resolution of all blocking open questions, and completion of child IPD `scycky` (`executed`) are required before executing this plan. Scope fence: edits are declared by `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified at finalize time (`--scope-reason` / `--scope-ack`). You MUST paste the actual runner output for every `V-*` item (never claim un-run success), write only observable behavior tests, commit only changed paths through `aw commit <plan> -- <paths>`, and never push without explicit human instruction. Lifecycle transition: once every `E-*` is `performed` and every `V-*` is `pass`, finalize via `aw ipd finalize` (owned by the runner when run by a runner, or by the executor when run standalone; never hand-roll `git mv` to `executed/`).
