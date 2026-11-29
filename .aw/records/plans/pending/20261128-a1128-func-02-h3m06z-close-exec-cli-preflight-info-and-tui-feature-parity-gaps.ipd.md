# IPD: Close exec CLI, preflight, info, and TUI feature parity gaps

- Date: 2026-11-28
- Kind: child
- Concern: functionality
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/report/reproducibility.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/diff.py, tests/test_exec_consumers.py, tests/test_tui.py
- Item-Dependencies: executed:scycky
- Status: to-review
- Review-Depth: standard
- Work-Kind: feature
- Priority: medium
- Set: a1128-func
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: h3m06z

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess functionality (Antigravity): assessed; proposed 4 changes (`FUNC-02`, `FUNC-03`, `FUNC-04`, `FUNC-08`).

## Goal

Close four shipped-feature parity gaps across `pubrun exec`, offline preflight, `--info`, and the Terminal User Interface (TUI): expose `sample_hash` on `pubrun exec --file-level`, verify `exec` executables and local container images during `pubrun inspect --preflight`, report `force_console` in `pubrun --info`, and bring TUI rerun, details, and diff panels into parity with Command-Line Interface (CLI) capabilities.

### Parity scope diagram

```mermaid
flowchart LR
    CLI["pubrun exec --file-level sample_hash + pubrun --info"] --> FIO["file_io.register_file_provenance() / imports.IMPORT_MODES"]
    PRE["pubrun inspect --preflight"] --> EX["reproducibility._preflight_source() -> invocation.executable + container.image_path"]
    TUI_A["TUI ActionsPanel._build_rerun_command()"] -->|"exec_wrapper in .pubrun.lock"| NR["Direct non-Python rerun command"]
    TUI_D["TUI RunDetailsView"] --> META["Reconciliation + exec executable/container + data_files"]
    TUI_F["TUI DiffView"] --> REG["analysis.regression.build_regression_deltas()"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: CLI parity (`pubrun exec --file-level` and `pubrun --info`)

- [ ] E-01 Add `"sample_hash"` to `pubrun exec --file-level` choices and include `force_console` in `pubrun --info` inside `src/pubrun/__main__.py`
  - Depends on: none
  - Expected outcome: `pubrun exec --file-level sample_hash --input <path> -- <cmd>` is accepted by the argument parser (matching `FILE_IO_LEVELS`) and records `sampled_3x1mib_v1` digests for regular files and `dir_fingerprint_v1` fingerprints for directory datasets; `pubrun --info` displays the `force_console` flag alongside `auto_start`, `global_hooks`, `patch_subprocesses`, `patch_console`, and `signal_hooks`.
  - Execution state: pending

### Task group 2: Offline preflight verification for `pubrun exec` runs

- [ ] E-02 Extend `_preflight_source` in `src/pubrun/report/reproducibility.py` to verify recorded `invocation.executable` and local container image identity when `entrypoint_type == "exec"`
  - Depends on: none
  - Expected outcome: When `assess_run(..., preflight=True)` inspects an `entrypoint_type == "exec"` manifest, `_preflight_source` emits an `entrypoint_executable` preflight check that verifies executable presence on disk and (when `check_hashes=True` and within `max_hash_bytes`) compares its current Secure Hash Algorithm 256-bit (SHA-256) digest against `invocation.executable.sha256`, emitting `match` or `mismatch` (with actionable finding) instead of returning `not_checked`; when `invocation.executable.container.image_path` is a local regular file with `image_sha256`, it also verifies the local container image similarly.
  - Execution state: pending

### Task group 3: TUI parity (`actions.py`, `details.py`, `diff.py`)

- [ ] E-03 Fix `_build_rerun_command` in `src/pubrun/tui/widgets/actions.py` to honor `exec_wrapper` in `.pubrun.lock`
  - Depends on: none
  - Expected outcome: For lock-only `pubrun exec` runs (`lock_data.get("exec_wrapper")` is truthy), `_build_rerun_command` constructs the direct non-Python rerun command without prepending `"python"` (matching `src/pubrun/__main__.py::_run_rerun`), while preserving existing Python rerun formatting for Python runs on both Portable Operating System Interface (POSIX) and Windows.
  - Execution state: pending
- [ ] E-04 Update `src/pubrun/tui/widgets/details.py` (`RunDetailsView`) and `src/pubrun/tui/widgets/diff.py` (`DiffView`) to surface reconciliation metadata, `exec` executable/container info, `data_files` summary, and regression deltas
  - Depends on: none
  - Expected outcome: `RunDetailsView` renders reconciliation details (`adapter`, `reason`, `confidence`, `detail`) when `run_info.reconciled` is true, renders `invocation.executable` (path, format, version, container runtime/image) for `exec` runs, and renders a concise `data_files` provenance count/status summary; `DiffView.run_difference` computes and renders `build_regression_deltas` (phase timing deltas, semantic `data_files` digest diffs, and resource/contention deltas) in the TUI diff pane alongside `compare_manifests` output. All rendered external strings remain markup-escaped via `_escape_markup`.
  - Execution state: pending

### Task group 4: Behavioral tests and cross-IPD regression validation

- [ ] E-05 Add behavioral tests in `tests/test_exec_consumers.py` and `tests/test_tui.py` and run combined regression tests across `scycky` and `h3m06z`
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: New tests verify `pubrun exec --file-level sample_hash` (file and directory), `pubrun --info` displaying `force_console`, `assess_run(..., preflight=True)` for matching/modified/missing `exec` binaries and local container images, TUI `_build_rerun_command` on `exec_wrapper` lock files, TUI detail formatting helpers for reconciliation/`exec`/`data_files`, and TUI diff regression rendering; the combined regression suite for reconciliation, `exec`, reproducibility, and TUI passes with zero errors.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Cite code by symbol (`module.function`) or quoted content string, never bare line numbers (`IPD-C801`).
- TUI pure helpers in `src/pubrun/tui/widgets/` (e.g., `_build_rerun_command`, `_filter_package_rows`, `_format_subprocess_rows`) should remain importable and testable even when optional `textual` dependencies are absent or mocked.
- All user-controlled text displayed in Textual/Rich panes must pass through `_escape_markup` (no raw unescaped bracket markup).
- Preflight checks in `src/pubrun/report/reproducibility.py` must be strictly read-only, offline, and bounded by `max_hash_bytes` (`_stream_file_digest`).
- Tests must assert observable behavior and outcomes only; never write code-pinning tests.

## Findings

| ID | Severity | Remediation Risk | Summary |
|---|---|---|---|
| `FUNC-02` | Medium | Low (`functionality`) | `pubrun exec --file-level` omits `"sample_hash"` from CLI `choices`, blocking CLI access to `sampled_3x1mib_v1` and `dir_fingerprint_v1` that `runner.py` already supports. |
| `FUNC-03` | Medium | Low (`functionality`) | `pubrun inspect --preflight` (`_preflight_source`) short-circuits on `entrypoint_type != "script"` and never verifies `invocation.executable` or local container images for `exec` runs. |
| `FUNC-04` | Medium | Low (`functionality`) | TUI `_build_rerun_command` unconditionally prepends `"python"` for lock-only `exec` runs; `RunDetailsView` omits reconciliation, `exec` executable/container, and `data_files`; `DiffView` omits `build_regression_deltas`. |
| `FUNC-08` | Low | Low (`functionality`) | `pubrun --info` (`_show_info`) omits `force_console` from reported import-mode behavior flags. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/__main__.py` (`exec_parser`, `_show_info`)**: Add `"sample_hash"` to `--file-level` `choices` (between `"realpath"` and `"hash"`, matching `FILE_IO_LEVELS`) and update its help string; print `force_console` in `_show_info`.
2. **`src/pubrun/report/reproducibility.py` (`_preflight_source`)**: When `entrypoint_type == "exec"`, inspect `invocation.executable` (`path`/`real_path`, `sha256`) using the same read-only stat + bounded `_stream_file_digest` logic as `entrypoint_script`, emitting `entrypoint_executable` check outcomes (`match`, `mismatch`, `unknown`, `not_checked`) and actionable findings (`preflight_executable_missing`, `preflight_executable_changed`). When `invocation.executable.container` specifies a local `image_path` and `image_sha256`, emit an `entrypoint_container_image` check with the same read-only bounded verification.
3. **`src/pubrun/tui/widgets/actions.py` (`_build_rerun_command`)**: Check `bool(lock_data.get("exec_wrapper"))`; when true, set `cmd_tokens = tokens` instead of `["python"] + tokens`, keeping empty-token guards safe.
4. **`src/pubrun/tui/widgets/details.py` (`RunDetailsView`) and `src/pubrun/tui/widgets/diff.py` (`DiffView`)**: Add pure formatting helpers (callable without Textual) for reconciliation summary, `invocation.executable` / container metadata, and `data_files` provenance summary, and render them in `RunDetailsView.update_general_pane`. In `DiffView.run_difference` and `render_diff_report`, invoke `build_regression_deltas(manifest_a, manifest_b, run_dir_a=Path(str(run_dir_a)), run_dir_b=Path(str(run_dir_b)))` and render non-empty phase, data-file, and contention sections cleanly.
5. **`tests/test_exec_consumers.py` and `tests/test_tui.py`**: Add unit and subprocess CLI behavioral tests for every change above and run the cross-IPD regression suite covering both `scycky` and `h3m06z` targets.

## Deferred / out of scope (with reason)

- Documentation updates for `pubrun exec --file-level sample_hash` (`docs/cli.md`, `docs/functional_spec.md`) are owned by child IPD `cs3zg3` (`Order 03`).
  - Carrier: cs3zg3
- Replacing TUI's local raw ZIP archive action with full `pubrun bundle` export options is out of scope unless requested as a dedicated TUI enhancement.
  - Carrier-Declined: out of scope for this functionality parity pass; no current requirement to replace TUI raw ZIP archiving with `pubrun bundle`.

## Scope check

- Over-scope: none. Only the four verified Low-risk functionality gaps (`FUNC-02`, `FUNC-03`, `FUNC-04`, `FUNC-08`) and their tests are included.
- Under-scope: none. All CLI, preflight, and TUI code paths and cross-IPD merge tests with `scycky` are covered.

## Required tests / validation

Run `pytest tests/test_exec_cli.py tests/test_exec_consumers.py tests/test_exec_runner.py tests/test_tui.py tests/test_reproducibility.py tests/test_reconcile_consumers.py tests/test_reconcile_cli.py` and paste actual runner output.

## Spec / documentation sync

Documentation updates for `pubrun exec --file-level sample_hash` are scheduled in sibling child IPD `cs3zg3` (`Order 03`, depending on `executed:h3m06z`).

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `pytest` output exercising `python -m pubrun exec --file-level sample_hash` on a regular file and a directory (verifying `sampled_3x1mib_v1` and `dir_fingerprint_v1` in the resulting manifest) and `python -m pubrun --info` (verifying `force_console` appears in output) (code paths: `src/pubrun/__main__.py::main` and `_show_info`).
  - Observed evidence:
  - Result: pending
- [ ] V-02 validates E-02
  - Required evidence: Pasted `pytest` output from `tests/test_exec_consumers.py` exercising `assess_run(..., preflight=True)` on `exec` manifests with matching binary, modified binary (`mismatch`), missing binary (`mismatch`), and local container image hash match/mismatch (code path: `src/pubrun/report/reproducibility.py::_preflight_source`).
  - Observed evidence:
  - Result: pending
- [ ] V-03 validates E-03
  - Required evidence: Pasted `pytest` output from `tests/test_tui.py` demonstrating `_build_rerun_command` returns a direct non-Python command (no `"python"` prefix) when `exec_wrapper` is true in `.pubrun.lock`, and keeps `"python"` for standard Python locks (code path: `src/pubrun/tui/widgets/actions.py::_build_rerun_command`).
  - Observed evidence:
  - Result: pending
- [ ] V-04 validates E-04
  - Required evidence: Pasted `pytest` output from `tests/test_tui.py` verifying `RunDetailsView` renders reconciliation metadata, `exec` executable/container info, and `data_files` summary, and `DiffView` renders regression/data-file deltas from `build_regression_deltas` (code paths: `src/pubrun/tui/widgets/details.py`, `src/pubrun/tui/widgets/diff.py`).
  - Observed evidence:
  - Result: pending
- [ ] V-05 validates E-05
  - Required evidence: Pasted combined `pytest` summary output for `tests/test_exec_cli.py tests/test_exec_consumers.py tests/test_exec_runner.py tests/test_tui.py tests/test_reproducibility.py tests/test_reconcile_consumers.py tests/test_reconcile_cli.py` with zero failures and zero errors (confirming no merge regressions across `scycky` and `h3m06z`).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`), resolution of all blocking open questions, and completion of child IPD `scycky` (`executed`) are required before executing this plan. Scope fence: edits are declared by `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified at finalize time (`--scope-reason` / `--scope-ack`). You MUST paste the actual runner output for every `V-*` item (never claim un-run success), write only observable behavior tests, commit only changed paths through `aw commit <plan> -- <paths>`, and never push without explicit human instruction. Lifecycle transition: once every `E-*` is `performed` and every `V-*` is `pass`, finalize via `aw ipd finalize` (owned by the runner when run by a runner, or by the executor when run standalone; never hand-roll `git mv` to `executed/`).
