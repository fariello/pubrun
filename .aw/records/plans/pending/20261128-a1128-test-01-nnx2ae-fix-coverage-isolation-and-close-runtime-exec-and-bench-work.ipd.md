# IPD: Fix coverage isolation and close runtime exec and bench workload test gaps

- Date: 2026-11-28
- Kind: child
- Concern: testing
- Scope: whole project (pubrun)
- Scope-Paths: tests/test_import_modes.py, tests/test_invocation.py, tests/test_exec_runner.py, tests/test_bench_command.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: chore
- Priority: high
- Set: a1128-test
- Order: 1
- Highest E allocated: 05
- Author: Antigravity
- Id: nnx2ae

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess testing (Antigravity): assessed; proposed 5 changes covering TEST-01, TEST-02, TEST-03, TEST-04, and TEST-06

## Goal

Prevent subprocess `--cov` tests from clobbering the parent session's `COVERAGE_FILE`, and add deterministic behavioral tests for uncovered cross-platform and failure paths in `pubrun.capture.invocation`, `pubrun.exec_wrapper`, `pubrun.__main__` Slurm wait helpers, and `pubrun._bench.workloads.file_read`.

```mermaid
erDiagram
    TEST_IMPORT_MODES ||--o{ SUBPROC_PYTEST_COV : isolates
    TEST_INVOCATION ||--o{ CAPTURE_INVOCATION : exercises
    TEST_EXEC_RUNNER ||--o{ EXEC_WRAPPER_RUNNER : exercises
    TEST_EXEC_RUNNER ||--o{ EXEC_WRAPPER_SIGNALS : exercises
    TEST_BENCH_COMMAND ||--o{ MAIN_SLURM_WAIT : exercises
    TEST_BENCH_COMMAND ||--o{ BENCH_FILE_READ_WORKLOAD : exercises
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Test isolation and runtime/exec/benchmark coverage

- [ ] E-01 Isolate `COVERAGE_FILE`, `COV_CORE_*`, and pytest `cache_dir` in `tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_pytest_randomly_cov_submodule_collect_clean` and add a regression test proving an ambient parent `COVERAGE_FILE` is untouched.
  - Depends on: none
  - Expected outcome: The child `pytest --cov` subprocess writes its coverage data and pytest cache strictly inside `tmp_path`, leaving any parent `COVERAGE_FILE` unmodified.
  - Execution state: pending

- [ ] E-02 Add cross-platform unit tests in `tests/test_invocation.py` for `pubrun.capture.invocation._get_orig_argv` and `_extract_inline_code` edge/redaction paths.
  - Depends on: none
  - Expected outcome: Deterministic tests exercise `_get_orig_argv` when `sys.orig_argv` is absent on simulated `linux` (`/proc/self/cmdline` NUL parsing and `OSError`), `win32` (mocked `ctypes.windll` `GetCommandLineW`, `CommandLineToArgvW`, and `LocalFree` cleanup in `finally`), and `darwin` (mocked `ctypes.CDLL` `_NSGetArgc`/`_NSGetArgv` decoding and exception fallback), plus `_extract_inline_code` attached `-c<code>`, combined `-uc<code>`, whitespace-only code, and redaction-error fail-closed `[REDACTED]`.
  - Execution state: pending

- [ ] E-03 Add negative, passthrough, and cross-platform signal-forwarding tests in `tests/test_exec_runner.py` for `pubrun.exec_wrapper.runner._passthrough_exec`, `run_exec`, and `pubrun.exec_wrapper.signals.ExecSignalForwarder`.
  - Depends on: none
  - Expected outcome: Deterministic tests cover `_passthrough_exec` (`0`, non-zero, `PermissionError`->`126`, `FileNotFoundError`->`127`, `OSError`->`126`), `run_exec` console log open `OSError` degradation and spawn `PermissionError`/`OSError` exit codes, and `ExecSignalForwarder` Windows `SIGTERM`/`SIGBREAK` termination, `os.killpg` error fallback to `proc.send_signal`, `wait_child` `KeyboardInterrupt` forwarding during `wait4`, `darwin` vs `linux` `ru_maxrss` byte scaling, and non-`wait4` wait loop.
  - Execution state: pending

- [ ] E-04 Add deterministic unit tests in `tests/test_bench_command.py` for `pubrun.__main__._slurm_job_state`, `_slurm_wait_and_contribute`, and `_print_slurm_finish_later`.
  - Depends on: none
  - Expected outcome: Unit tests mocking `shutil.which`, `subprocess.run`, `time.monotonic`, and `time.sleep` verify `RUNNING`, `COMPLETED`, `FAILED` (`FAILED`/`CANCELLED`/`TIMEOUT`/`OUT_OF_MEMORY`), mixed `sacct` states, and `None` return values from `_slurm_job_state`, plus `_slurm_wait_and_contribute` completion with artifact present, completion with missing artifact, job failure, timeout expiry, `KeyboardInterrupt`, and tool-absent artifact appearance.
  - Execution state: pending

- [ ] E-05 Add fast behavioral tests in `tests/test_bench_command.py` for `pubrun._bench.workloads.file_read`.
  - Depends on: none
  - Expected outcome: Fast tests (with `PUBRUN_BENCH_FILE_BYTES=4096`) verify `level_for`, `_mode` invalid-mode `SystemExit`, `_size` invalid-int fallback, and `measure_detail` across `baseline`, `open-stat`, `open-hash-stream` (`extra_read_bytes == 0`), `open-hash-fallback` (`extra_read_bytes > 0`), `register-stat`, and `register-hash`, confirming temporary files and run directories are cleaned up.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Test isolation is enforced via `tests/conftest.py` (`isolated_cwd`, `clean_active_run`, `pubrun_state_isolation`), and CI runs every suite with `pytest -v -p randomly` (`.github/workflows/ci.yml`).
- All tests must assert observable behavior, outputs, exit codes, and side effects; code-pinning tests (`inspect.getsource`, `ast.parse`, source text regexes) are prohibited (`AGENTS.md`).
- Tests must avoid host-specific paths, real sleeps where mocks suffice, or uncleaned files in the working tree (`CONTRIBUTING.md`).
- Baseline evidence at HEAD `6da3dff` / `43ca5b7`: `pytest tests/ -v -p randomly --cov=src` passed `3404 passed, 0 failed, 0 skipped` (83% overall coverage); `pytest tests/test_invocation.py --cov=pubrun.capture.invocation` reported 73% coverage with `_get_orig_argv` OS fallbacks at 0%; `exec_wrapper/runner.py` reported 76%, `exec_wrapper/signals.py` 78%, `_slurm_job_state` 4.3%, `_slurm_wait_and_contribute` 3.2%, and `_bench/workloads/file_read.py` 0%.

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence |
|---|---|---|---|---|
| TEST-01 | High | Low (Functionality) | Testing / QA | `tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety._clean_env` does not strip `COVERAGE_FILE` or `COV_CORE_*`, so `test_pytest_randomly_cov_submodule_collect_clean` writes into the parent session's coverage DB when `COVERAGE_FILE` is set. |
| TEST-02 | High | Low (Functionality) | Testing / QA | `pubrun.capture.invocation._get_orig_argv` OS-specific fallbacks (Linux `/proc/self/cmdline`, Win32 `ctypes.windll`, Darwin `_NSGetArgc`/`_NSGetArgv`) added in `6da3dff` have 0% coverage in `tests/test_invocation.py`. |
| TEST-03 | High | Low (Functionality) | Testing / QA | `pubrun.exec_wrapper.runner._passthrough_exec` error codes, `run_exec` console/spawn `OSError` paths, and `ExecSignalForwarder` Windows `SIGBREAK`, `killpg` fallback, `wait4` `KeyboardInterrupt`, and Darwin `ru_maxrss` paths lack direct tests. |
| TEST-04 | Medium | Low (Functionality) | QA / SWE | `pubrun.__main__._slurm_job_state` and `_slurm_wait_and_contribute` have zero test references across all 116 test files. |
| TEST-06 | Medium | Low (Functionality) | QA / SWE | Packaged wheel module `pubrun._bench.workloads.file_read` (`measure_detail`, 6 modes) has 0/129 statements covered and zero direct tests. |

## Proposed changes (ordered, validatable)

1. **`tests/test_import_modes.py`** (`TEST-01`, Remediation Risk: Low): In `TestSpecProbeAndBackgroundImportLockSafety.test_pytest_randomly_cov_submodule_collect_clean`, build a child environment that strips `COV_CORE_*`, sets `COVERAGE_FILE` to `str(tmp_path / ".coverage.subproc")`, and passes `-o cache_dir=<tmp_path>/.pytest_cache`. Add a test case that sets an ambient `COVERAGE_FILE` sentinel file in `tmp_path` before calling the subprocess and asserts its bytes and mtime remain unchanged afterward.
2. **`tests/test_invocation.py`** (`TEST-02`, Remediation Risk: Low): Add a `TestOrigArgvFallbacksAndInlineEdgeCases` class covering `_get_orig_argv` (with `sys.orig_argv` deleted via `monkeypatch`) for simulated `linux` (reading `/proc/self/cmdline` and `OSError`), `win32` (mocked `ctypes.windll` returning command line and verifying `LocalFree` runs even on exception), and `darwin` (mocked `ctypes.CDLL` `_NSGetArgc`/`_NSGetArgv` and exception fallback), plus `_extract_inline_code` attached `-c<code>`, combined `-uc<code>`, blank code returning `None`, and redaction helper failure failing closed to `[REDACTED]`.
3. **`tests/test_exec_runner.py`** (`TEST-03`, Remediation Risk: Low): Add tests for `_passthrough_exec` (success, non-zero exit, `PermissionError`->`126`, `FileNotFoundError`->`127`, generic `OSError`->`126`), `run_exec` console open `OSError` (marks console section failed and still runs child) and spawn `PermissionError`/`OSError`, plus `ExecSignalForwarder` unit tests for Windows `SIGTERM`/`SIGBREAK` forwarding, `os.killpg` `ProcessLookupError` fallback to `proc.send_signal`, `wait_child` catching `KeyboardInterrupt` and forwarding `SIGINT`, `darwin` vs `linux` `ru_maxrss` scaling, and the non-`wait4` polling branch.
4. **`tests/test_bench_command.py`** (`TEST-04`, Remediation Risk: Low): Add `TestSlurmWaitAndContribute` unit tests exercising `_slurm_job_state` across `squeue` active, `sacct` `COMPLETED`, `sacct` failure states (`FAILED`, `TIMEOUT`, `OUT_OF_MEMORY`, `CANCELLED`), mixed `sacct` states (`RUNNING`), and missing tools (`None`), plus `_slurm_wait_and_contribute` for completed+file, completed+missing-file, failed state, timeout expiry, `KeyboardInterrupt`, and `state is None` with artifact appearing on disk.
5. **`tests/test_bench_command.py`** (`TEST-06`, Remediation Risk: Low): Add `TestFileReadWorkload` tests covering `file_read.level_for`, `_mode` invalid-value `SystemExit`, `_size` fallback, and `measure_detail` for all 6 modes with `PUBRUN_BENCH_FILE_BYTES=4096`.

## Deferred / out of scope (with reason)

- Bundle, reconcile, JSON broken-pipe, and `benchmarks/plot.py` test gaps are handled by sibling child `8h0pq4` (Order 02).
- `jsonschema` `importorskip` consistency is handled by sibling child `z1mzab` (Order 03).
- CI coverage gate tightening and `hatch_build.py` mypy inclusion are handled by sibling child `vslh3s` (Order 04).
- Subprocess `.pth` coverage injection and `pytest-xdist` adoption (`TEST-10`) are deferred at the Set level (`q2nrrq`) with Remediation Risk Medium-High on Complexity and Functionality.

## Scope check

- Over-scope: none. Only test files are modified; production code under `src/` is untouched.
- Under-scope: none. Each test gap in `TEST-01`, `TEST-02`, `TEST-03`, `TEST-04`, and `TEST-06` maps 1:1 to an E-item and V-item.

## Required tests / validation

Run the four modified test files under randomized order with isolated coverage output, verifying zero failures and measurable coverage gains on each target module:

```bash
COVERAGE_FILE=/tmp/.coverage_nnx2ae pytest tests/test_import_modes.py tests/test_invocation.py tests/test_exec_runner.py tests/test_bench_command.py -v -p randomly --cov=pubrun.capture.invocation --cov=pubrun.exec_wrapper.runner --cov=pubrun.exec_wrapper.signals --cov=pubrun._bench.workloads.file_read --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_nnx2ae
```

## Spec / documentation sync

N/A: This plan adds behavioral tests and test-isolation guards without changing public APIs, CLI flags, schemas, or user-facing behavior.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste output of `COVERAGE_FILE=/tmp/.coverage_v01 pytest tests/test_import_modes.py -k "cov_submodule or coverage_file" -v -p randomly` showing all parametrized cases and the new `COVERAGE_FILE` preservation test pass with exit code 0, and confirm the parent sentinel file is unmodified.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste output of `COVERAGE_FILE=/tmp/.coverage_v02 pytest tests/test_invocation.py -v -p randomly --cov=pubrun.capture.invocation --cov-report=term-missing` showing exit code 0, all new `_get_orig_argv` and `_extract_inline_code` tests passing, and `src/pubrun/capture/invocation.py` coverage increased above the 73% baseline with `_get_orig_argv` Linux/Win32/Darwin paths covered.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste output of `COVERAGE_FILE=/tmp/.coverage_v03 pytest tests/test_exec_runner.py -v -p randomly --cov=pubrun.exec_wrapper.runner --cov=pubrun.exec_wrapper.signals --cov-report=term-missing` showing exit code 0, all new `_passthrough_exec`, `run_exec` error, and `ExecSignalForwarder` cross-platform tests passing, and coverage increased above the 76% (`runner.py`) and 78% (`signals.py`) baselines.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste output of `pytest tests/test_bench_command.py -k "TestSlurmWaitAndContribute or slurm" -v -p randomly` showing exit code 0 and all `_slurm_job_state` and `_slurm_wait_and_contribute` state/timeout/interrupt tests passing.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste output of `COVERAGE_FILE=/tmp/.coverage_v05 pytest tests/test_bench_command.py -k "TestFileReadWorkload or file_read" -v -p randomly --cov=pubrun._bench.workloads.file_read --cov-report=term-missing` showing exit code 0, all 6 workload modes passing, and `src/pubrun/_bench/workloads/file_read.py` coverage increased from 0% to >= 80%.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This plan must be reviewed (optionally via `/plan-review`) and explicitly approved by a human before execution. When executing after approval, commit only the paths listed in `Scope-Paths` via `aw commit`, paste real runner outputs into `V-01` through `V-05`, and move this IPD to `.aw/records/plans/executed/` only after all gates pass per `ipd-lifecycle`.
