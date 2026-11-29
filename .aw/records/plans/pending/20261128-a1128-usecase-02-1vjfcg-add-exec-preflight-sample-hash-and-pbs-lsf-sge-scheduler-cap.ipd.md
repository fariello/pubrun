# IPD: Add exec preflight, sample_hash, and PBS/LSF/SGE scheduler capture

- Date: 2026-11-28
- Kind: child
- Concern: use-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/__main__.py, src/pubrun/capture/scheduler.py, src/pubrun/report/reproducibility.py, docs/cli.md, docs/hpc.md, tests/test_exec_and_scheduler_parity.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: feature
- Priority: medium
- Set: a1128-usecase
- Order: 2
- Highest E allocated: 04
- Author: Antigravity
- Id: 1vjfcg

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 draft (Antigravity): created.
- 2026-11-28 /assess use-cases (Antigravity): assessed; proposed 4 changes closing UC-02, UC-03, and UC-04.

## Goal

Close three verified non-Python and multi-scheduler HPC use-case gaps: expose `sample_hash` on `pubrun exec --file-level`, verify recorded `invocation.executable` identity during `pubrun inspect --preflight` / `pubrun rerun --preflight` for `exec` runs, and capture PBS/Torque, LSF, and SGE environment metadata with zero subprocesses in `pubrun.capture.scheduler.get_scheduler_info`.

```mermaid
flowchart LR
    P["_preflight_source(manifest)"]
    E{"invocation.entrypoint_type"}
    P --> E
    E -->|script| S["Verify script path & SHA-256<br/>(entrypoint_script)"]
    E -->|exec| X["Verify executable path, executability,<br/>& SHA-256 vs recorded<br/>(entrypoint_executable)"]
    E -->|other| N["Emit not_checked<br/>(informational)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item is one focused step and its matching V-item requires pasted empirical output. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Complete `pubrun exec` and non-Slurm HPC scheduler parity

- [ ] E-01 Update `src/pubrun/__main__.py` (`exec_parser` `--file-level` argument) to include `"sample_hash"` alongside `["none", "name", "stat", "realpath", "hash"]` and verify `run_exec` passes `"sample_hash"` cleanly through to `register_file_provenance` (`sampled_3x1mib_v1` for large files and `dir_fingerprint_v1` for directory inputs/outputs).
  - Depends on: none
  - Expected outcome: `pubrun exec -i <large-file-or-dir> -o <out-file> --file-level sample_hash -- <cmd>` exits 0 and records `sampled_3x1mib_v1` / `dir_fingerprint_v1` provenance in `manifest.json` without hashing entire multi-GB files.
  - Execution state: pending

- [ ] E-02 Update `src/pubrun/report/reproducibility.py` (`_preflight_source`) so when `invocation.entrypoint_type == "exec"` and `invocation.executable` is present, preflight checks whether the recorded executable (`path` / `real_path` / `PATH` resolution) exists and is executable, and when `check_hashes=True` and `executable.sha256` was recorded, compares its current SHA-256 (bounded by `max_hash_bytes`), emitting an `entrypoint_executable` preflight check (`match`, `mismatch`, or `unknown`) and material findings (`preflight_executable_missing`, `preflight_executable_hash_mismatch`) that integrate with `--fail-on mismatch`.
  - Depends on: none
  - Expected outcome: Running `pubrun inspect <exec-run> --preflight --fail-on mismatch` or `pubrun rerun <exec-run> --preflight` returns `match` when the wrapped binary/script is unchanged, and returns a material `mismatch` (non-zero under `--fail-on mismatch`) when the wrapped executable is missing or modified.
  - Execution state: pending

- [ ] E-03 Update `src/pubrun/capture/scheduler.py` (`get_scheduler_info`) to detect and capture PBS/Torque (`PBS_JOBID`, `PBS_ARRAY_INDEX` or `PBS_ARRAYID`, `PBS_JOBNAME`, `PBS_QUEUE`), LSF (`LSB_JOBID`, `LSB_JOBINDEX`, `LSB_JOBNAME`, `LSB_QUEUE`), and SGE (`JOB_ID`, `SGE_TASK_ID`, `JOB_NAME`, `QUEUE`) strictly from `os.environ` with zero subprocesses, preserving Slurm precedence and returning schema-valid `scheduler` dicts (`kind`, `job_id`, `array_job_id`, `array_task_id`, `job_name`, `partition`, `env_vars`, `capture_state`) that satisfy `schemas/manifest.schema.json` and integrate with `status.py` array grouping and `--job` filtering.
  - Depends on: none
  - Expected outcome: Runs executed with PBS, LSF, or SGE scheduler env vars populate `manifest["scheduler"]` with `kind` in `{"pbs", "lsf", "sge"}`, validate against `schemas/manifest.schema.json`, group into array rollups in `pubrun status`, and filter via `pubrun status --job <ID>`.
  - Execution state: pending

### Task group 2: Update documentation and add end-to-end scenario tests

- [ ] E-04 Update `docs/cli.md` (`pubrun exec --file-level` and `pubrun inspect --preflight`) and `docs/hpc.md` (zero-subprocess Slurm/PBS/LSF/SGE metadata capture vs Slurm out-of-band reconciliation), and add behavior tests in `tests/test_exec_and_scheduler_parity.py` covering `exec --file-level sample_hash`, `exec` preflight match/missing/modified cases under `--fail-on mismatch`, and PBS/LSF/SGE capture + `status` array grouping + `--job` drilldown + JSON Schema validation.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: `pytest tests/test_exec_and_scheduler_parity.py` and the full `pytest` suite pass with zero failures, and `docs/cli.md` and `docs/hpc.md` accurately describe the supported behavior.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/core.py::_FILE_IO_LEVELS`, `src/pubrun/capture/file_io.py::register_file_provenance`, and `src/pubrun/capture/dir_fingerprint.py` already implement `"sample_hash"` (`sampled_3x1mib_v1` and `dir_fingerprint_v1`); only `src/pubrun/__main__.py` (`exec_parser --file-level`) omitted `"sample_hash"` from its CLI `choices`.
- `schemas/manifest.schema.json` (`$defs.scheduler_section.properties.kind`) already enumerates `["slurm", "pbs", "lsf", "sge", "unknown"]`, and `src/pubrun/status.py::_VALID_SCHEDULER_KINDS` already includes `"pbs"`, `"lsf"`, and `"sge"` for array rollups and `--job` filtering.
- `src/pubrun/capture/scheduler.py` must remain zero-subprocess and safe under arbitrary env var shapes (for example PBS array IDs like `12345[3].pbs-server` vs `PBS_ARRAY_INDEX=3`, LSF `LSB_JOBINDEX=0` for non-array jobs, SGE `SGE_TASK_ID=undefined` for non-array jobs).
- Tests must exercise real CLI/API/schema validation outcomes (no code-pinning via `inspect`, `ast`, or source regex).

## Findings

| Finding ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| UC-02 | Medium | Low | Researcher / Data Engineer | `src/pubrun/__main__.py` (`exec_parser --file-level`) accepts only `none, name, stat, realpath, hash`, omitting `sample_hash` even though `[capture.file_io].level` and `register_file_provenance` already implement bounded sampled hashing and directory fingerprinting. |
| UC-03 | Medium | Low | HPC Operator (PBS/LSF/SGE) | `src/pubrun/capture/scheduler.py::get_scheduler_info` only checks `SLURM_*` variables and returns `None` on PBS, LSF, and SGE even though `docs/hpc.md`, `schemas/manifest.schema.json`, `status.py::_VALID_SCHEDULER_KINDS`, and `pubrun bench` advertise all four schedulers. |
| UC-04 | Medium | Low | Integrator / Researcher | `src/pubrun/report/reproducibility.py::_preflight_source` returns `entrypoint_script: not_checked` whenever `entrypoint_type != "script"`, leaving `pubrun exec` runs without executable existence or SHA-256 verification under `inspect --preflight` and `rerun --preflight`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/__main__.py`**: Add `"sample_hash"` to `exec_parser.add_argument("--file-level", choices=["none", "name", "stat", "realpath", "sample_hash", "hash"])` and update its help text.
2. **`src/pubrun/report/reproducibility.py`**: In `_preflight_source`, add a dedicated `entrypoint_type == "exec"` branch checking `invocation.executable` (`path`, `real_path`, `sha256`, `size_bytes`) with safe path resolution (`cwd` + `shutil.which` fallback when bare command), emitting `entrypoint_executable` checks (`match`, `mismatch`, `unknown`) and material findings (`preflight_executable_missing`, `preflight_executable_hash_mismatch`) consistent with existing `entrypoint_script` semantics and respecting `check_hashes` and `max_hash_bytes`.
3. **`src/pubrun/capture/scheduler.py`**: Extend `get_scheduler_info` with helper detectors for PBS (`PBS_JOBID`, handling `12345[3]` bracketed array notation as well as `PBS_ARRAY_INDEX`/`PBS_ARRAYID`), LSF (`LSB_JOBID`, treating `LSB_JOBINDEX` > 0 as array task ID), and SGE (`JOB_ID`, treating `SGE_TASK_ID` not in `("", "undefined")` as array task ID), capturing bounded sanitized env vars without spawning any subprocesses and conforming to `schemas/manifest.schema.json`.
4. **`docs/cli.md`, `docs/hpc.md`, `tests/test_exec_and_scheduler_parity.py`**: Sync CLI/HPC documentation and add end-to-end tests.

## Deferred / out of scope (with reason)

- Out-of-band PBS/LSF/SGE accounting reconciliation adapters (`qstat`/`bjobs`/`qacct`) are deferred in orchestrator `vyqd2t` (UC-08, Remediation Risk: Medium-High on Complexity/Functionality).
- Remote container registry digest probing during preflight is out of scope because preflight is strictly local/offline (only local files/images on disk may be hashed).

## Scope check

- Over-scope: none. Focused cleanly on `exec` CLI/preflight parity and zero-subprocess PBS/LSF/SGE env capture.
- Under-scope: none. Covers all three findings (UC-02, UC-03, UC-04) with schema validation and end-to-end CLI assertions.

## Required tests / validation

- Run `pytest tests/test_exec_and_scheduler_parity.py tests/test_exec_foundation.py tests/test_reproducibility.py tests/test_scheduler.py` (or all existing scheduler/exec/reproducibility tests) and paste actual output.
- Run full test suite `pytest` and paste actual summary output.

## Spec / documentation sync

- Update `docs/cli.md` (`pubrun exec --file-level` choices and `pubrun inspect --preflight` executable verification).
- Update `docs/hpc.md` (clarify zero-subprocess metadata capture across Slurm, PBS, LSF, and SGE, while noting out-of-band `--reconcile` ships with a built-in Slurm adapter plus the `pubrun.reconcile_adapters` plugin interface).

## Open questions

None. All fields conform to existing `schemas/manifest.schema.json` definitions.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste `pytest` output for `tests/test_exec_and_scheduler_parity.py` verifying `src/pubrun/__main__.py` (`exec_parser --file-level sample_hash`) and `src/pubrun/exec_wrapper/runner.py` (`run_exec`) accept `--file-level sample_hash` for both a multi-MiB file (`sampled_3x1mib_v1`) and a directory (`dir_fingerprint_v1`) and write those provenance records to `manifest["data_files"]`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `pytest` output for `tests/test_exec_and_scheduler_parity.py` verifying `src/pubrun/report/reproducibility.py::_preflight_source` under `pubrun inspect <exec-run> --preflight --json --fail-on mismatch` and `pubrun rerun <exec-run> --preflight` across three cases: unchanged executable (exit 0, `entrypoint_executable: match`), modified executable (non-zero, `preflight_executable_hash_mismatch`), and missing executable (non-zero, `preflight_executable_missing`).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `pytest` output exercising PBS (including bracketed `12345[3]` and `PBS_ARRAY_INDEX`), LSF (array and non-array `LSB_JOBINDEX=0`), and SGE (array and non-array `SGE_TASK_ID=undefined`) runs, validating each produced `manifest.json` against `schemas/manifest.schema.json`, and asserting `pubrun status` array rollup grouping and `pubrun status --job <ID>` drilldown.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `git diff --stat` showing `docs/cli.md`, `docs/hpc.md`, and `tests/test_exec_and_scheduler_parity.py`, plus full `pytest` runner output with zero failures.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not execute until a human approves this plan (`- Status: approved`). Commit only the scoped paths via `aw commit 1vjfcg -- <paths>` after all `E-*` and `V-*` items pass with pasted empirical evidence, then perform the post-gate lifecycle transition to `.aw/records/plans/executed/`.
