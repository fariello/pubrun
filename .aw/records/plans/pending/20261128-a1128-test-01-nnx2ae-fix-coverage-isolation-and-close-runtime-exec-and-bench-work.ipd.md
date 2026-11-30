# IPD: Fix coverage isolation and close runtime exec and bench workload test gaps

- Date: 2026-11-28
- Kind: child
- Concern: testing
- Scope: whole project (pubrun)
- Scope-Paths: tests/test_import_modes.py, tests/test_invocation.py, tests/test_exec_runner.py, tests/test_bench_command.py
- Item-Dependencies: none
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: high
- Set: a1128-test
- Order: 1
- Highest E allocated: 07
- Author: Antigravity
- Id: nnx2ae
- Approval: 2026-11-30, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-012, PR-013, PR-014, PR-015
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010, PR-011
- 2026-11-28 /assess testing (Antigravity): assessed; proposed 5 changes covering TEST-01, TEST-02, TEST-03, TEST-04, and TEST-06

## Goal

This plan changes test files only. It fixes one test that damages the developer's coverage data, and adds tests for code paths that no test reaches today.

1. `TEST-01`: `tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_pytest_randomly_cov_submodule_collect_clean` starts a child `pytest --cov` process with the parent's full environment. Measured at HEAD `7c3629f`: when the parent sets `COVERAGE_FILE` (the path where `coverage` writes its data file), the child overwrites that file with its own SQLite database, and it creates `.pytest_cache/` in the repository root. Whether the parent's final coverage report then loses data was not measured.
2. `TEST-02`: `pubrun.capture.invocation._get_orig_argv` reads the interpreter's original command line from `/proc/self/cmdline` (Linux), the Win32 API (Windows), or `_NSGetArgv` (macOS) when `sys.orig_argv` is missing (Python 3.8 and 3.9). No test reaches those fallbacks, and a few `_extract_inline_code` input forms are untested.
3. `TEST-03`: the exit codes `pubrun exec` returns when it cannot start the child (`126`, `127`), and its fallback when it cannot open the console log files, have no test.
4. `TEST-03`: the Windows, `os.killpg` failure, Ctrl+C during `os.wait4`, macOS memory-unit, and non-`wait4` branches of `pubrun.exec_wrapper.signals.ExecSignalForwarder` have no test.
5. `TEST-04`: no test calls `pubrun.__main__._slurm_job_state`, `_slurm_wait_and_contribute`, or `_print_slurm_finish_later`, which wait for a `pubrun bench` Slurm job and then offer to contribute its result.
6. `TEST-06`: no test runs the packaged benchmark workload `pubrun._bench.workloads.file_read`.

```mermaid
flowchart LR
    E1["E-01 tests/test_import_modes.py"] --> C1["child pytest --cov: COVERAGE_FILE and cache_dir under tmp_path"]
    E2["E-02 tests/test_invocation.py"] --> C2["capture/invocation.py: _get_orig_argv, _extract_inline_code"]
    E3["E-03 tests/test_exec_runner.py"] --> C3["exec_wrapper/runner.py: _passthrough_exec, run_exec error paths"]
    E6["E-06 tests/test_exec_runner.py"] --> C6["exec_wrapper/signals.py: ExecSignalForwarder branches"]
    E4["E-04 tests/test_bench_command.py"] --> C4["__main__.py: Slurm wait helpers"]
    E5["E-05 tests/test_bench_command.py"] --> C5["_bench/workloads/file_read.py"]
    C1 --> E7["E-07 all four files together, random order"]
    C2 --> E7
    C3 --> E7
    C6 --> E7
    C4 --> E7
    C5 --> E7
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Rules for every new test: use `monkeypatch` for every patch and environment change, and `tmp_path` for every file. No test may call a real `squeue`, `sacct`, or `time.sleep`, or depend on the host OS unless it carries a `skipif`. Write Python 3.8 compatible code (no `list[str]` annotations, no `str.removeprefix`). Assert outcomes only (return values, exit codes, files, output, recorded calls), never production source text.

### Task group 1: Coverage isolation

- [ ] E-01 Give the child `pytest --cov` process its own coverage file and cache directory in `tests/test_import_modes.py`, and add a regression test.
  - Depends on: none
  - Change 1: in class `TestSpecProbeAndBackgroundImportLockSafety` (line 1606), add a static method `_cov_child_env(tmp_path)` that starts from `_clean_env()` (line 1610), drops every key starting with `COVERAGE_` or `COV_CORE_`, and then sets `COVERAGE_FILE` to `str(tmp_path / ".coverage.child")`. Dropping the `COVERAGE_` prefix also removes `COVERAGE_PROCESS_START` and `COVERAGE_PROCESS_CONFIG`, which the installed `coverage` startup hook reads. Leave `_clean_env()` unchanged, because nine other call sites in the class use it.
  - Change 2: in `test_pytest_randomly_cov_submodule_collect_clean` (line 1843), pass `env=self._cov_child_env(tmp_path)` and add `"-o", f"cache_dir={tmp_path / '.pytest_cache'}"` to the child command. Keep every existing assertion.
  - Test to add, `test_pytest_cov_child_leaves_parent_coverage_file_untouched`, in the same class: create `parent_dir = tmp_path / "parent"` and `work = tmp_path / "work"` with `mkdir()`, write `b"SENTINEL"` to `parent = parent_dir / ".coverage.parent"`, and set `monkeypatch.setenv("COVERAGE_FILE", str(parent))`. Run the same child command as Change 2 with `--cov=pubrun.config`, `env=self._cov_child_env(work)`, `"-o", f"cache_dir={work / '.pytest_cache'}"`, and `cwd=str(work)`. Assert exit code `0`, `parent.read_bytes() == b"SENTINEL"`, `sorted(p.name for p in parent_dir.iterdir()) == [".coverage.parent"]`, and that `(work / ".pytest_cache").exists()`. Use the same three `importorskip` calls as the existing test. Measured at HEAD with `_clean_env()`, the sentinel became a file starting `b"SQLite format 3"`. With the planned environment, it stayed `b"SENTINEL"`, and the child wrote `.coverage.child` and `.pytest_cache` under its own directory.
  - Expected outcome: the three parametrized cases and the new test pass, and running the file leaves no `.pytest_cache/` in the repository root.
  - Execution state: pending

### Task group 2: Invocation fallbacks

- [ ] E-02 Add class `TestOrigArgvFallbacksAndInlineEdgeCases` to `tests/test_invocation.py` for `_get_orig_argv` (lines 18 to 78 of `src/pubrun/capture/invocation.py`) and `_extract_inline_code`.
  - Depends on: none
  - Setup for every `_get_orig_argv` test: `monkeypatch.delattr(sys, "orig_argv", raising=False)` and `monkeypatch.setattr(sys, "platform", "<name>")`, then call `_get_orig_argv()` directly. Each test runs on every CI OS, because every OS call is replaced by a fake.
  - Linux tests: replace `pubrun.capture.invocation.Path` with a fake class whose `read_bytes()` returns a set value or raises, so the test does not depend on the real `/proc`. Expect `b"python3\x00-c\x00print(1)\x00"` to give `["python3", "-c", "print(1)"]`, and `b""` to give `[]`. Expect `OSError` to give `[]`.
  - Windows tests: `monkeypatch.setattr(ctypes, "windll", fake, raising=False)`, because `ctypes.windll` exists only on Windows. `from ctypes import wintypes` imports on every OS from Python 3.8.7 and 3.9.1 (bpo-16396). The fake has these parts:
    - `kernel32.GetCommandLineW`, a callable that accepts a `restype` attribute and returns `"python3 -c x"`.
    - `shell32.CommandLineToArgvW`, which sets `argc_ref._obj.value = 3` on its second argument and returns `["python3", "-c", "x"]`. The code passes a real `ctypes.byref(c_int)`, whose `_obj` attribute is that `c_int` (checked on Python 3.14).
    - `kernel32.LocalFree`, which records each argument it receives.
    - The code assigns `restype` and `argtypes` on each of the three functions, so each fake must accept attribute assignment (a plain function or a small class instance).
  - Windows expected results:
    - The call returns `["python3", "-c", "x"]`, and `LocalFree` is called once with the returned list object.
    - When `CommandLineToArgvW` returns an object whose `__getitem__` raises `RuntimeError`, the call returns `[]` and `LocalFree` is still called once.
    - When `GetCommandLineW` returns `None`, the call returns `[]` and `LocalFree` is never called.
  - macOS tests: `monkeypatch.setattr(ctypes, "CDLL", fake_cdll)`, where `fake_cdll(None)` returns an object with `_NSGetArgc` and `_NSGetArgv` callables that accept `.restype` attribute assignment (plain functions or callable class instances, not bound methods, because `_get_orig_argv` sets `.restype` on both and silently swallows `AttributeError`). `_NSGetArgc().contents.value` is `2`, and `_NSGetArgv().contents` is `[b"python3", b"-c"]`. Expect `["python3", "-c"]`. When `fake_cdll` raises `OSError`, expect `[]`.
  - `_extract_inline_code` tests: set `sys.orig_argv` with `monkeypatch.setattr(sys, "orig_argv", [...], raising=False)`, as the test at line 304 does. Expected results:
    - `["python3", "-cprint(1)"]` gives `"print(1)"`.
    - `["python3", "-ucprint(2)"]` gives `"print(2)"`.
    - `["python3", "-c", "   \n  "]` gives `None`.
    - `["python3"]` gives `None`.
    - With `pubrun.capture.redaction.is_secret_key` patched to raise `RuntimeError`, `["python3", "-c", "print(3)"]` gives `"[REDACTED]"`.
  - Expected outcome: every test above passes on Linux, and none needs a `skipif`.
  - Execution state: pending

### Task group 3: `pubrun exec` exit codes and console fallback

- [ ] E-03 Add class `TestPassthroughAndSpawnFailureExitCodes` to `tests/test_exec_runner.py` for `_passthrough_exec` (`src/pubrun/exec_wrapper/runner.py` lines 526 to 545) and the `run_exec` console-open and spawn-failure branches (lines 865 to 915 and 945 to 953).
  - Depends on: none
  - `_passthrough_exec` tests:
    - With the real child `[sys.executable, "-c", "import sys; sys.exit(N)"]`, the function returns `0` for `N=0` and `5` for `N=5`.
    - `signal.getsignal(signal.SIGINT)` is the same before and after the call.
  - `_passthrough_exec` failure tests: patch `ExecSignalForwarder.spawn` with `monkeypatch.setattr` to raise each error below, and assert the return value and the `capsys` stderr text:
    - `PermissionError("denied")` returns `126`, with "permission denied executing" in stderr.
    - `FileNotFoundError("gone")` returns `127`, with "executable not found".
    - `OSError("boom")` returns `126`, with "failed to execute".
  - `run_exec` spawn-failure tests: patch `spawn` the same way, then call `run_exec([sys.executable, "-c", "pass"], output_dir=str(tmp_path / "runs"), probe_version=False, quiet=True)`. Expect the same three exit codes and messages. Do not assert whether a run directory remains, because plan `4bmoz0` E-03 (`BUG-34`) removes it.
  - `run_exec` console-open test: patch `pubrun.exec_wrapper.runner.open` with `raising=False` (it then shadows the built-in `open` for that module only). The fake raises `OSError("disk full")` when `Path(file).name == "stdout.log"` (so the check stays portable across Windows and POSIX paths) and calls the real `open` for every other path. Run `run_exec([sys.executable, "-c", "import sys; print('hi'); sys.exit(4)"], output_dir=..., console_mode="standard", probe_version=False, quiet=True)`. Expected results, measured at HEAD:
    - The return value is `4`, and `capfd` shows `hi` on stdout.
    - The run directory holds `manifest.json` and no `stdout.log`.
    - The manifest `console` section has `capture_state.status == "failed"`, "disk full" in `capture_state.detail`, and `stdout.captured is False`.
    - `errors.records` contains a record with `section == "console"`, `stage == "startup"`, and `type == "OSError"`.
  - Expected outcome: every test above passes on all CI OSes.
  - Execution state: pending

### Task group 4: Slurm wait helpers

- [ ] E-04 Add class `TestSlurmWaitAndContribute` to `tests/test_bench_command.py` for `_slurm_job_state`, `_slurm_wait_and_contribute`, and `_print_slurm_finish_later` (`src/pubrun/__main__.py` lines 2876 to 2960).
  - Depends on: none
  - `_slurm_job_state` imports `shutil` and `subprocess` inside the function, so patch `shutil.which` and `subprocess.run` on those modules. The fake `run` returns a `subprocess.CompletedProcess` keyed on `argv[0]` and records each command. Cases:
    - `squeue` stdout `"RUNNING\n"` gives `"RUNNING"`, and the recorded `squeue` command contains `"-j"` and the job id.
    - Empty `squeue` stdout with `sacct` `"COMPLETED\nCOMPLETED\n"` gives `"COMPLETED"`.
    - `sacct` with any of `"FAILED"`, `"CANCELLED by 1000"`, `"TIMEOUT"`, `"OUT_OF_MEMORY"`, or `"COMPLETED\nFAILED"` gives `"FAILED"` (parametrize).
    - `sacct` `"COMPLETED\nRUNNING"` or `"PENDING"` gives `"RUNNING"`.
    - Neither tool on `PATH`, `sacct` returning code `1`, or `squeue` raising `subprocess.TimeoutExpired` with no `sacct` all give `None`.
  - `_slurm_wait_and_contribute` setup:
    - Replace `pubrun.__main__._slurm_job_state` with a function that returns values from a list.
    - Replace `_print_safe_file_block` and `_contribute` with recorders.
    - Patch `time.sleep` with a recorder; the function imports `time` locally.
    - Pass `redacted_target=tmp_path / "result.redacted.json"`.
  - `_slurm_wait_and_contribute` cases and expected results:
    - `["RUNNING", "COMPLETED"]` with the file present: one sleep of `10`, then `_contribute` called once with `str(target)`.
    - `["COMPLETED"]` with no file: stderr contains "expected redacted result was not found" and `pubrun bench --submit-file "<target>"`, and `_contribute` is not called.
    - `["FAILED"]`: stderr contains "did not complete successfully" and the `--submit-file` line, and nothing sleeps.
    - Always `"RUNNING"`, with `wait_timeout=60` and `time.monotonic` patched to return `0.0`, then `30.0`, then `61.0` for every later call (for example `itertools.chain([0.0, 30.0], itertools.repeat(61.0))`, because other code may also call `time.monotonic`): stderr contains "Stopped waiting after ~1 min", and exactly one sleep was recorded.
    - `["COMPLETED"]` with the file present and `wait_timeout=0`: stderr contains "no timeout".
    - The state function raises `KeyboardInterrupt`: the call returns normally, and stderr contains "Stopped waiting." and the `--submit-file` line.
    - `[None, None]`, where the fake sleep creates the target file: `_contribute` is called once.
  - Flag cases, with `["COMPLETED"]` and the file present:
    - `contribute=True` gives `consented=True, no_submit=False`.
    - `contribute=False` gives `consented=False, no_submit=True`.
    - `contribute=None, no_submit=True` gives `consented=False, no_submit=True`.
  - `_print_slurm_finish_later(target)` writes both lines to stderr.
  - Expected outcome: every test above passes in under one second in total.
  - Execution state: pending

### Task group 5: `file_read` benchmark workload

- [ ] E-05 Add class `TestFileReadWorkload` to `tests/test_bench_command.py` for `src/pubrun/_bench/workloads/file_read.py`.
  - Depends on: none
  - Setup: `monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))`, so every temporary file and directory the workload makes lands in `tmp_path`. Also `monkeypatch.setenv("PUBRUN_BENCH_FILE_BYTES", "4096")` and `monkeypatch.setenv("PUBRUN_AUTO_START", "false")`. `measure_detail` calls `os.environ.setdefault("PUBRUN_AUTO_START", "false")`; setting the variable through `monkeypatch` first keeps the test self-contained even without relying on `tests/conftest.py::pubrun_state_isolation` to restore `os.environ`. Unset `PUBRUN_BENCH_FILE_MODE` with `monkeypatch.delenv(..., raising=False)` unless a test sets it.
  - Helper tests:
    - `level_for` gives `"none"` for `baseline`, `"stat"` for `open-stat` and `register-stat`, and `"hash"` for the other three modes.
    - With `PUBRUN_BENCH_FILE_MODE=bogus`, `_mode()` raises `SystemExit` whose message contains "unknown PUBRUN_BENCH_FILE_MODE".
    - `_size()` gives `8388608` for `"abc"`, and `1` for `"0"` and for `"-5"`.
  - `measure_detail(mode)`, parametrized over `MODES`. Each call returns `mode`, `level == level_for(mode)`, and `file_bytes == 4096`, and afterwards `list(tmp_path.iterdir()) == []`. Values measured at HEAD under this repository's `conftest.py`:

    | Mode | `extra_read_bytes` | `hash_status` | `observation_time` |
    |---|---|---|---|
    | `baseline` | `0` | `None` | `None` |
    | `open-stat` | `0` | `"disabled"` | `"at_close"` |
    | `open-hash-stream` | `0` | `"completed"` | `"during_stream"` |
    | `open-hash-fallback` | `4096` | `"completed"` | `"at_close"` |
    | `register-stat` | `0` | `"disabled"` | `"at_registration"` |
    | `register-hash` | `4096` | `"completed"` | `"at_registration"` |

  - `main` tests: `main(["--measure-detail"])` with `PUBRUN_BENCH_FILE_MODE=baseline` returns `0` and prints one JSON line whose `mode` is `"baseline"`. `main([])` returns `0`. Both leave `tmp_path` empty.
  - Expected outcome: every test above passes. A probe of the parametrized `measure_detail` design passed 6 of 6 under `-p randomly`.
  - Execution state: pending

### Task group 6: Signal forwarder branches

- [ ] E-06 Add class `TestSignalForwarderPlatformBranches` to `tests/test_exec_runner.py` for `ExecSignalForwarder._forward_signal_to_child` (`src/pubrun/exec_wrapper/signals.py` lines 129 to 175) and `wait_child` (lines 264 to 341).
  - Depends on: none
  - Every fake process has `pid = 4242`, `returncode = None`, and a `poll()` that returns `None`. Pending plans `4bmoz0` E-01 and `561xy8` replace the `poll()` check with a `returncode` check, and the fakes work with both.
  - Windows branch, on every OS:
    - Setup: patch `sys.platform` to `"win32"`, set `signal.SIGBREAK` to `21` with `raising=False`, and patch `os.killpg` (`raising=False`) and the fake's `send_signal` to raise `AssertionError`.
    - After `attach_process(fake)`, `_on_signal(SIGTERM, None)` calls `terminate()` once, and `_on_signal(21, None)` calls it a second time. `_on_signal(SIGINT, None)` does not call it.
    - When `terminate()` raises `OSError`, `_on_signal(SIGTERM, None)` raises nothing.
  - `os.killpg` failure, POSIX only (`skipif(sys.platform == "win32")`):
    - Spawn a real child `[sys.executable, "-c", "import time; time.sleep(30)"]` with `ExecSignalForwarder(interactive_tty=False).spawn(...)`, and patch `os.killpg` to record its call and raise `ProcessLookupError`.
    - After `_on_signal(signal.SIGTERM, None)`, expect `proc.wait(timeout=10) == -signal.SIGTERM` and one recorded `os.killpg` call. Kill the child in `finally` if it is still alive.
    - The test asserts only that the signal reached the child. HEAD delivers it with `proc.send_signal`, and `4bmoz0` E-01 changes that to `os.kill`.
  - Ctrl+C during `os.wait4`, POSIX only:
    - Setup: patch `os.killpg` with a recorder. Patch `os.wait4` to raise `KeyboardInterrupt` on the first call and then return `(4242, 0, SimpleNamespace(ru_maxrss=2048, ru_utime=0.25, ru_stime=0.5))`.
    - `ExecSignalForwarder(interactive_tty=False)` with the fake attached returns `exit_code == 0` and `outcome == "completed"`.
    - `os.killpg` was called once with `(4242, signal.SIGINT)`.
    - `to_signals_section(exit_code=0)["signals_received"]` has one entry for `SIGINT`.
  - Memory units, POSIX only: with the same `os.wait4` fake minus the interrupt, `sys.platform` set to `"linux"` gives `max_rss_bytes == 2048 * 1024`, and `"darwin"` gives `2048`. Both give `cpu_time_seconds == 0.75`.
  - Non-`wait4` loop, on every OS:
    - Setup: patch `sys.platform` to `"win32"`. The fake's `wait()` raises `KeyboardInterrupt` once, then sets `returncode = 0` and returns `0`.
    - Expected: `exit_code == 0`, `max_rss_bytes is None`, `cpu_time_seconds is None`, and one `SIGINT` entry in `signals_received`.
  - Expected outcome: every test above passes. The POSIX-only tests are reported as skipped on Windows.
  - Execution state: pending

### Task group 7: Combined random-order run

- [ ] E-07 Run the four edited files together under random order with coverage of the five target modules.
  - Depends on: E-01, E-02, E-03, E-04, E-05, E-06
  - Command: `COVERAGE_FILE=/tmp/.coverage_nnx2ae python -m pytest tests/test_import_modes.py tests/test_invocation.py tests/test_exec_runner.py tests/test_bench_command.py -p randomly -o cache_dir=/tmp/pytest_cache_nnx2ae --cov=pubrun.capture.invocation --cov=pubrun.exec_wrapper.runner --cov=pubrun.exec_wrapper.signals --cov=pubrun.__main__ --cov=pubrun._bench.workloads.file_read --cov-report=term-missing`.
  - Expected outcome: exit code `0` with zero failures. New tests patch `sys.platform`, `tempfile.tempdir`, and `os` functions, so this run is the check that none of them leaks into another test. In the `term-missing` table:
    - No line in the body of `_get_orig_argv` in `invocation.py` (lines 20 to 78 at HEAD `aab6994`) is listed as missing.
    - `file_read.py` is above `80%`.
    - In `runner.py`, no line of `_passthrough_exec`, of the console-open `except OSError` block, or of the three spawn `except` blocks in `run_exec` is listed as missing.
    - In `signals.py`, no line of the `win32` branch of `_forward_signal_to_child`, of either `except KeyboardInterrupt` block in `wait_child`, or of the `darwin` memory-unit branch is listed as missing.
    - In `__main__.py`, no line of `_slurm_wait_and_contribute` or `_print_slurm_finish_later`, and no `squeue` or non-exception `sacct` branch in `_slurm_job_state`, is listed as missing.
    - This run covers four test files, not the whole suite, so its percentages for `runner.py`, `signals.py`, and `__main__.py` are not comparable with the full-suite baseline under Project conventions and are not a pass criterion.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Test isolation is enforced by autouse fixtures in `tests/conftest.py` (`isolated_cwd`, `clean_active_run`, `pubrun_state_isolation`). `conftest.py` imports `pubrun.noauto` first, so importing `pubrun` inside a test does not start a run. `pyproject.toml` sets `addopts = "-p no:randomly"`, and CI adds `-p randomly` (`.github/workflows/ci.yml` line 48), so this plan's commands pass `-p randomly`.
- All tests must assert observable behavior, outputs, exit codes, and side effects. Code-pinning tests (`inspect.getsource`, `ast.parse`, source text regexes) are prohibited (`AGENTS.md`).
- Tests must avoid host-specific paths, real sleeps where mocks suffice, or uncleaned files in the working tree (`CONTRIBUTING.md`).
- Installed tool versions in the review environment: `pytest` 8.2.2, `pytest-cov` 7.1.0, `coverage` 7.15.0. `pytest-cov` 7 sets no `COV_CORE_*` variables; subprocess coverage comes from the `coverage` startup hook, which reads `COVERAGE_PROCESS_START` or `COVERAGE_PROCESS_CONFIG`. E-01 drops both prefixes anyway, to cover older versions.
- Other pending plans change code these tests reach. Tests here must assert only outcomes that stay true after those plans land:
  - `4bmoz0` (Set `a1128-bugs`, Order 5, `reviewed`) changes `_forward_signal_to_child` to use `os.kill` and `returncode`, and removes the run directory after a spawn failure.
  - `561xy8` (Set `a1128-memres`) and `8g5pa9` (Set `a1128-edge`) change `run_exec` cleanup and run-directory fallback.
  - `gjtlc8` (Set `a1128-bugs`, Order 3) adds value redaction to `_extract_inline_code`; the snippets in E-02 contain no secret-like text.
  - If a test written to this plan fails after one of those plans has landed, record the observed behavior in the V-item and report it (see the execution contract). The runner handles file overlap.
- Baseline evidence reported by the plan author at HEAD `6da3dff` / `43ca5b7`, not re-measured in review:
  - `pytest tests/ -v -p randomly --cov=src` reported `3404 passed`, with 83% total coverage.
  - Per module: `capture/invocation.py` 73% (no `_get_orig_argv` fallback line covered), `exec_wrapper/runner.py` 76%, `exec_wrapper/signals.py` 78%, `_bench/workloads/file_read.py` 0%.
  - The review confirmed with `grep` that no file in `tests/` refers to `_slurm_job_state`, `_slurm_wait_and_contribute`, `_print_slurm_finish_later`, `_get_orig_argv`, or `_passthrough_exec`.

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence |
|---|---|---|---|---|
| TEST-01 | High | Low (Functionality) | Testing / QA | `tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety._clean_env` passes `COVERAGE_FILE` and the `coverage` startup variables to the child, so `test_pytest_randomly_cov_submodule_collect_clean` overwrites the parent's coverage file and writes `.pytest_cache/` in the repository root. Reproduced at HEAD `7c3629f`. |
| TEST-02 | High | Low (Functionality) | Testing / QA | `pubrun.capture.invocation._get_orig_argv` OS-specific fallbacks (Linux `/proc/self/cmdline`, Win32 `ctypes.windll`, Darwin `_NSGetArgc`/`_NSGetArgv`) added in `6da3dff` have 0% coverage in `tests/test_invocation.py`. |
| TEST-03 | High | Low (Functionality) | Testing / QA | `pubrun.exec_wrapper.runner._passthrough_exec` error codes, `run_exec` console/spawn `OSError` paths, and `ExecSignalForwarder` Windows `SIGBREAK`, `killpg` fallback, `wait4` `KeyboardInterrupt`, and Darwin `ru_maxrss` paths lack direct tests. |
| TEST-04 | Medium | Low (Functionality) | QA / SWE | No file in `tests/` refers to `pubrun.__main__._slurm_job_state` or `_slurm_wait_and_contribute`. |
| TEST-06 | Medium | Low (Functionality) | QA / SWE | Packaged wheel module `pubrun._bench.workloads.file_read` (`measure_detail`, 6 modes) has 0/129 statements covered and zero direct tests. |

## Proposed changes (ordered, validatable)

1. **`tests/test_import_modes.py`** (`TEST-01`, E-01, Remediation Risk: Low): Give the child `pytest --cov` process a `COVERAGE_FILE` and `cache_dir` under `tmp_path`, with no inherited `COVERAGE_*` or `COV_CORE_*` variables, and add a test proving the parent's coverage file is untouched.
2. **`tests/test_invocation.py`** (`TEST-02`, E-02, Remediation Risk: Low): Add `TestOrigArgvFallbacksAndInlineEdgeCases`, with faked Linux, Windows, and macOS command-line sources and five `_extract_inline_code` edge cases.
3. **`tests/test_exec_runner.py`** (`TEST-03`, E-03, Remediation Risk: Low): Add `TestPassthroughAndSpawnFailureExitCodes` for `_passthrough_exec` and `run_exec` exit codes `126` and `127`, and for the console-log open failure.
4. **`tests/test_bench_command.py`** (`TEST-04`, E-04, Remediation Risk: Low): Add `TestSlurmWaitAndContribute` for every return value of `_slurm_job_state` and every exit path of `_slurm_wait_and_contribute`.
5. **`tests/test_bench_command.py`** (`TEST-06`, E-05, Remediation Risk: Low): Add `TestFileReadWorkload` for the helpers, all six `measure_detail` modes with measured expected values, and `main`.
6. **`tests/test_exec_runner.py`** (`TEST-03`, E-06, Remediation Risk: Low): Add `TestSignalForwarderPlatformBranches` for the Windows, `os.killpg` failure, Ctrl+C during `os.wait4`, memory-unit, and non-`wait4` branches.
7. **All four files** (E-07, Remediation Risk: Low): Run them together under random order with coverage.

## Deferred / out of scope (with reason)

- Bundle, reconcile, JSON broken-pipe, and `benchmarks/plot.py` test gaps are handled by sibling child `8h0pq4` (Order 02).
  - Carrier: 8h0pq4
- `jsonschema` `importorskip` consistency is handled by sibling child `z1mzab` (Order 03).
  - Carrier: z1mzab
- CI coverage gate tightening and `hatch_build.py` mypy inclusion are handled by sibling child `vslh3s` (Order 04).
  - Carrier: vslh3s
- Subprocess `.pth` coverage injection and `pytest-xdist` adoption (`TEST-10`) are deferred at the Set level with Remediation Risk Medium-High on Complexity and Functionality. The orchestrator records that deferral.
  - Carrier: q2nrrq
- Tests for the run directory left behind after a spawn failure belong to `4bmoz0` E-03 (`BUG-34`), which changes that behavior.
  - Carrier: 4bmoz0
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-05-4bmoz0-fix-pubrun-exec-signal-forwarding-pipe-cleanup-and-spawn-bug.ipd.md

## Scope check

- Over-scope: none. Only test files are modified; production code under `src/` is untouched.
- Under-scope: none. Each of `TEST-01`, `TEST-02`, `TEST-04`, and `TEST-06` maps to one E-item, and `TEST-03` maps to E-03 (`runner.py`) and E-06 (`signals.py`).

## Required tests / validation

- E-01: `test_pytest_randomly_cov_submodule_collect_clean` (3 cases) and `test_pytest_cov_child_leaves_parent_coverage_file_untouched`.
- E-02: class `TestOrigArgvFallbacksAndInlineEdgeCases` in `tests/test_invocation.py`.
- E-03: class `TestPassthroughAndSpawnFailureExitCodes` in `tests/test_exec_runner.py`.
- E-04: class `TestSlurmWaitAndContribute` in `tests/test_bench_command.py`.
- E-05: class `TestFileReadWorkload` in `tests/test_bench_command.py`.
- E-06: class `TestSignalForwarderPlatformBranches` in `tests/test_exec_runner.py`.
- E-07: the combined command in E-07.
- The CI matrix (Linux, Windows, macOS; Python 3.8 to 3.14) runs every new test. Tests that need POSIX `os.wait4`, `os.killpg`, or `os.WIFEXITED` carry `skipif(sys.platform == "win32")`; every other test fakes its OS calls and runs everywhere.

## Spec / documentation sync

N/A: This plan adds behavioral tests and test-isolation guards without changing public APIs, CLI flags, schemas, or user-facing behavior.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the `git diff tests/test_import_modes.py` hunks for `_cov_child_env`, the changed child command, and the new test. Paste `python -m pytest tests/test_import_modes.py -v -p randomly -o cache_dir=/tmp/pytest_cache_nnx2ae -k "cov_submodule_collect_clean or parent_coverage_file_untouched"` output with exit code `0`, showing all four tests passing by name. For the repository-root `.pytest_cache`: if it exists before the command, paste `ls -la --time-style=full-iso .pytest_cache` before and after, showing no new entry and unchanged times; if it does not exist, paste `ls -d .pytest_cache` after the command, showing that it still does not exist.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `python -m pytest tests/test_invocation.py -v -p randomly -o cache_dir=/tmp/pytest_cache_nnx2ae -k TestOrigArgvFallbacksAndInlineEdgeCases` output with exit code `0`, showing each Linux, Windows, macOS, and `_extract_inline_code` test passing by name, with none skipped.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `python -m pytest tests/test_exec_runner.py -v -p randomly -o cache_dir=/tmp/pytest_cache_nnx2ae -k TestPassthroughAndSpawnFailureExitCodes` output with exit code `0`, showing the `_passthrough_exec` success and failure tests, the `run_exec` spawn-failure tests, and the console-open test passing by name.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `python -m pytest tests/test_bench_command.py -v -p randomly -o cache_dir=/tmp/pytest_cache_nnx2ae -k TestSlurmWaitAndContribute` output with exit code `0`, showing each `_slurm_job_state` case, each `_slurm_wait_and_contribute` exit path, each flag case, and the `_print_slurm_finish_later` test passing by name, with a total time under one second.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste `python -m pytest tests/test_bench_command.py -v -p randomly -o cache_dir=/tmp/pytest_cache_nnx2ae -k TestFileReadWorkload` output with exit code `0`, showing the helper tests, all six `measure_detail` modes, and the `main` tests passing by name.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Paste `python -m pytest tests/test_exec_runner.py -v -p randomly -o cache_dir=/tmp/pytest_cache_nnx2ae -k TestSignalForwarderPlatformBranches` output with exit code `0`, showing the Windows, `os.killpg` failure, Ctrl+C during `os.wait4`, memory-unit, and non-`wait4` tests passing by name. On Linux, none is skipped.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: Paste the summary line and the `term-missing` rows for the five target modules from the E-07 command, with exit code `0`. For each line-range condition in the E-07 expected outcome, name the function or block and its line range in the executed tree, and show that no pasted missing range overlaps it. Show that `file_read.py` is above `80%`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: 7 E-items exceed the 5-item guidance (`IPD-Z603` advisory), and Scope-Paths is 4 paths. Each of E-01 to E-06 adds tests for one production module in one test file, and E-07 only runs checks. The `TEST-03` work was split into E-03 (`runner.py`) and E-06 (`signals.py`), so that each item has one concern. Orchestrator `q2nrrq` assigns all five findings to this plan as one row (Order 01), and this plan cannot change that table. A split into an isolation-and-invocation plan (E-01, E-02) and an exec-and-bench plan (E-03 to E-06) remains valid if the human prefers it.

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans. Read the pending-plan note under Project conventions before writing the E-03 and E-06 tests.
2. **Scope fence:** Declared scope is the four paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Do not edit production code under `src/`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit nnx2ae -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize nnx2ae`.
