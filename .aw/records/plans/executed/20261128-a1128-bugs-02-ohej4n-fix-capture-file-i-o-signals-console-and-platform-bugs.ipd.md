# IPD: Fix capture file I/O, signals, console, and platform bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/file_io.py, src/pubrun/capture/signals.py, src/pubrun/capture/console.py, src/pubrun/capture/resources.py, src/pubrun/capture/liveness.py, tests/test_capture_engine_bugs.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-bugs
- Order: 2
- Highest E allocated: 09
- Author: Antigravity
- Id: ohej4n

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: ohej4n verified (set a1128-bugs, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-003, PR-004, PR-005, PR-006, PR-007, PR-008
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 8 changes.

## Goal

Fix eight verified correctness defects (`BUG-09` through `BUG-16`) across `pubrun`'s file I/O provenance anchoring and digest-verification budget accounting, signal handler preservation and thread-scoped `finalization_lock`, console `None`-stream safety and shutdown trailing-`\r` flushing, macOS locale-safe CPU polling, and cross-platform Windows `wmic` command-line parsing, with behavioral regression tests.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: File I/O provenance anchoring and digest-verification budget accounting

- [x] E-01 Fix `os.chdir()`-sensitive relative path handling in `src/pubrun/capture/file_io.py::_inspect_local_target` and `src/pubrun/capture/file_io.py::ProvenanceFileProxy` (`BUG-09`), with behavioral regression tests in `tests/test_capture_engine_bugs.py`.
  - Depends on: none
  - Expected outcome: In `_inspect_local_target`, keep `record["path"] = path_str if effective_level == "name" else normalized_path` (preserving `item.path_str` at `level="name"` even when `verify_digest=True`), and perform every filesystem operation (`os.lstat`, `_readlink_normalized`, `os.stat`, `os.path.realpath`, `fingerprint_directory`, `sample_hash_file_checked`, and `hash_file_checked`) on `normalized_path` so deferred registrations finalized in `finalize_pending_registrations` always inspect the registration-time anchored path. In `ProvenanceFileProxy.__init__`, anchor `self._abs_path` via `os.path.normpath(os.path.abspath(self._raw_path))` (falling back to `self._raw_path` on `OSError`), and use `self._abs_path` for `record["path"]` (unless `level == "name"`), `FileIdentity.from_path`, `os.path.realpath`, `os.lstat`, `_readlink_normalized`, `sample_hash_file_checked`, and `hash_file_checked`. Two-directory `os.chdir()` tests verify both deferred outputs and `pubrun.open()` proxies hash the original directory's file (and preserve `path_str` at `level="name"`).
  - Execution state: performed

- [x] E-02 Fix `verify_digest=True` budget accounting in `src/pubrun/capture/file_io.py::hash_file_checked` and `src/pubrun/capture/file_io.py::_inspect_local_target` (`BUG-13`), with behavioral regression tests in `tests/test_capture_engine_bugs.py`.
  - Depends on: E-01
  - Expected outcome: Add `record_budget_outcome: bool = True` to `hash_file_checked` and gate all eleven `budget.record_outcome(...)` call sites through a local `_record_outcome(status)` helper (matching `sample_hash_file_checked`). In `_inspect_local_target`'s regular-file `verify_digest=True` branch, pass `record_budget_outcome=False` to `hash_file_checked(...)` and call `budget.record_outcome("completed")` on digest match, `budget.record_outcome("failed")` on `caller_digest_mismatch`, and `budget.record_outcome(res["hash_status"])` otherwise. Calling `register_input(..., verify_digest=True)` with a mismatched digest records `hashing_summary.files_failed == 1` and `files_hashed == 0` (and a matching digest records `files_hashed == 1` and `files_failed == 0`).
  - Execution state: performed

### Task group 2: Signal handler preservation and thread-scoped finalization lock

- [x] E-03 Skip overwriting non-Python C-level signal handlers (`signal.getsignal(signum) is None`) in `src/pubrun/capture/signals.py::SignalExitCapture._install_signal_handlers` (`BUG-10`), with behavioral regression tests in `tests/test_capture_engine_bugs.py`.
  - Depends on: none
  - Expected outcome: In `_install_signal_handlers`, check `if previous is None: continue` (with a debug log) before installing a shim so native C-level handlers are left untouched and `uninstall()` never calls `signal.signal(signum, None)`. Track `OSError`/`ValueError` rejections separately from `previous is None` skips so `_signals_unavailable = True` ("not running on the main thread") is set only when installation actually failed with `OSError`/`ValueError`, never solely because target signals had C-level handlers.
  - Execution state: performed

- [x] E-04 Scope `in_signal_finalization()` and `finalization_lock` to the finalizing thread and PID (with POSIX fork reset and legacy test compatibility) in `src/pubrun/capture/signals.py` (`BUG-11`), with behavioral regression tests in `tests/test_capture_engine_bugs.py`.
  - Depends on: none
  - Expected outcome: Keep `_finalizing_active_run: bool = False` alongside `_finalizing_thread_ident: Optional[int] = None` and `_finalizing_pid: Optional[int] = None`. Inside `_finalize_active_run()`, guard re-entry with `if _finalizing_active_run and _finalizing_pid in (None, os.getpid()): return`, set `_finalizing_active_run = True`, `_finalizing_thread_ident = threading.get_ident()`, and `_finalizing_pid = os.getpid()`, and clear `_timed_out_locks`, `_finalizing_thread_ident`, `_finalizing_pid`, and `_finalizing_active_run` in `finally:`. Register a POSIX `os.register_at_fork(after_in_child=...)` helper in `signals.py` that resets all four variables in forked children. Update `in_signal_finalization()` to return `False` when `not _finalizing_active_run` or `_finalizing_pid not in (None, os.getpid())`, return `threading.get_ident() == _finalizing_thread_ident` when `_finalizing_thread_ident is not None`, and return `True` when `_finalizing_thread_ident is None` (preserving existing tests in `tests/test_signals.py` that set `_finalizing_active_run = True` directly). Have `finalization_lock.__enter__()` call `in_signal_finalization()`. Non-finalizing worker threads block normally on `finalization_lock` during `_finalize_active_run()` without bypassing locks or mutating `_timed_out_locks`, while existing `tests/test_signals.py` tests pass unchanged.
  - Execution state: performed

### Task group 3: Console `None`-stream safety and shutdown trailing-`\r` flush

- [x] E-05 Guard `self.original_stream is not None` in `src/pubrun/capture/console.py::TqdmSafeTee` (`BUG-12`), with behavioral regression tests in `tests/test_capture_engine_bugs.py`.
  - Depends on: none
  - Expected outcome: Annotate `TqdmSafeTee.__init__(..., original_stream: Optional[TextIO], ...)` for strict cross-platform `mypy`. In `TqdmSafeTee.write` and `TqdmSafeTee.flush`, guard `if self.original_stream is not None:` (returning `len(data)` from `write` when `original_stream is None`), and define `def isatty(self) -> bool:` returning `bool(self.original_stream.isatty())` when `self.original_stream is not None` else `False`. With `sys.stdout = None` / `sys.stderr = None` (windowless `pythonw.exe`), `ConsoleInterceptor.start()`, `print()`, `sys.stdout.flush()`, `sys.stdout.isatty()`, and `ConsoleInterceptor.stop()` succeed without `AttributeError`, log output to `stdout.log`/`stderr.log`, and restore `sys.stdout`/`sys.stderr` to `None`.
  - Execution state: performed

- [x] E-06 Add shutdown-only final `\r` flushing via `flush(self, *, final: bool = False)` in `src/pubrun/capture/console.py::TqdmSafeTee.flush` and `src/pubrun/capture/console.py::ConsoleInterceptor._cleanup_resources` (`BUG-15`), with behavioral regression tests in `tests/test_capture_engine_bugs.py`.
  - Depends on: E-05
  - Expected outcome: Extend `TqdmSafeTee.flush(self, *, final: bool = False)` so mid-run `flush()` (`final=False`, including `suspend_for_migration()`) preserves existing `_pending_cr` and `_tee_paused()` deferral, whereas shutdown `flush(final=True)` (invoked from `ConsoleInterceptor._cleanup_resources()`) flushes any non-empty `_current_buffer` even when `_pending_cr` is `True` (and even if paused at shutdown), clears `_pending_cr = False` and `_current_buffer = ""`, and emits no blank line when `_current_buffer` is empty. `ConsoleInterceptor.stop()` captures a final `\r`-terminated status line in `stdout.log` while mid-run `flush()` still suppresses intermediate redraws.
  - Execution state: performed

### Task group 4: macOS locale-safe CPU polling and cross-platform Windows `wmic` command matching

- [x] E-07 Pass `env={**os.environ, "LC_ALL": "C"}` to BSD `ps` in `src/pubrun/capture/resources.py::_get_cpu_percent_darwin` (`BUG-14`), with behavioral regression tests in `tests/test_capture_engine_bugs.py`.
  - Depends on: none
  - Expected outcome: `_get_cpu_percent_darwin` passes `env={**os.environ, "LC_ALL": "C"}` to `subprocess.check_output(["ps", "-o", "%cpu=", "-p", str(pid)], ...)` (matching `src/pubrun/capture/liveness.py::_get_cpu_macos`), so comma-decimal locales never cause `float("12,5")` `ValueError` / `0.0` fallback.
  - Execution state: performed

- [x] E-08 Tokenize quoted Win32 command lines and extract Windows basenames in `src/pubrun/capture/liveness.py::_check_command_windows`, `_script_name_forms`, and `_match_script_in_tokens` (`BUG-16`), with behavioral regression tests in `tests/test_capture_engine_bugs.py`.
  - Depends on: none
  - Expected outcome: Add `_split_windows_cmdline(cmdline: str) -> List[str]` in `src/pubrun/capture/liveness.py` that splits on unquoted whitespace, strips surrounding/embedded `"` while preserving Windows backslashes, and degrades safely on unmatched quotes. Add keyword parameter `windows: bool = False` to `_script_name_forms` and `_match_script_in_tokens` so `windows=True` extracts basenames via `PureWindowsPath(tok).name` (working identically on Linux, macOS, and Windows without changing POSIX `windows=False` handling), and have `_check_command_windows` call `_match_script_in_tokens(expected_script, _split_windows_cmdline(cmdline), windows=True)`. On every OS, `_check_command_windows` matches `"C:\work\my train.py"` (quoted with spaces) and `"C:\work\train.py"` (quoted without spaces) against `"my train.py"`, `"my_train"`, and `"train.py"`, and returns `False` for an unrelated script.
  - Execution state: performed

### Task group 5: Subsystem validation

- [x] E-09 Run targeted randomized `pytest` and three-platform `mypy` validation on all modified and directly coupled capture suites.
  - Depends on: E-01, E-02, E-03, E-04, E-05, E-06, E-07, E-08
  - Expected outcome: `python -m pytest tests/test_capture_engine_bugs.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_signals.py tests/test_resources.py tests/test_liveness.py tests/test_capture.py tests/test_exec_foundation.py tests/test_hook_ownership_rollback.py tests/test_runtime_safety.py --no-cov -p randomly` and `mypy`, `mypy --platform win32`, and `mypy --platform darwin` all pass with exit code `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- Capture modules must respect pubrun's Golden Rule (never crash host code) and zero-dependency Python `>=3.8` compatibility.
- CI runs `pytest` with `-p randomly` and three-platform static type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) across all `src/pubrun/` modules (`CONTRIBUTING.md`, `pyproject.toml`).
- Cite code in `path::Symbol` form per spec Section 11.1 rather than bare line numbers.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-09 | Blocker | Low (Functionality) | Data Integrity | `src/pubrun/capture/file_io.py::_inspect_local_target`, `src/pubrun/capture/file_io.py::finalize_pending_registrations`, & `src/pubrun/capture/file_io.py::ProvenanceFileProxy`: inspects/hashes unanchored relative `path_str` / `self._raw_path` after `os.chdir()`, silently hashing a different file in the new cwd under the original path or falsely reporting existing files missing. |
| BUG-10 | High | Low (Functionality) | Software Engineer | `src/pubrun/capture/signals.py::SignalExitCapture._install_signal_handlers`, `_make_handler`, & `_restore_signal_handlers`: overwrites C-level signal handlers (`signal.getsignal(signum) is None`, common in CUDA/MPI/OpenMP), turning lethal signals into no-ops and failing `signal.signal(signum, None)` with `TypeError` on `uninstall()`. |
| BUG-11 | High | Medium (Functionality) | QA / Concurrency | `src/pubrun/capture/signals.py::finalization_lock`, `in_signal_finalization`, & `_finalize_active_run`: checks process-global `_finalizing_active_run` instead of the finalizing thread ID and PID, letting concurrent worker threads bypass locks and poison `_timed_out_locks`. |
| BUG-12 | High | Low (Functionality) | QA Engineer | `src/pubrun/capture/console.py::TqdmSafeTee.write`, `TqdmSafeTee.flush`, `TqdmSafeTee.__getattr__`, & `ConsoleInterceptor.start`: wraps `sys.stdout = None` / `sys.stderr = None` (Windows `pythonw.exe`) and calls `None.write(...)` / `None.flush()` / `None.isatty()`, crashing host code with `AttributeError`. |
| BUG-13 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/capture/file_io.py::hash_file_checked` & `_inspect_local_target`: `hash_file_checked` lacks `record_budget_outcome: bool = True` and unconditionally increments `files_hashed`, so `verify_digest=True` mismatches report `files_hashed == 1, files_failed == 0`. |
| BUG-14 | Medium | Low (Functionality) | Software Engineer | `src/pubrun/capture/resources.py::_get_cpu_percent_darwin`: omits `LC_ALL=C` when calling BSD `ps`, causing `float("12,5")` to fail under comma-decimal locales and silently return `0.0`. |
| BUG-15 | Medium | Low (Functionality) | QA Engineer | `src/pubrun/capture/console.py::TqdmSafeTee.flush` & `ConsoleInterceptor._cleanup_resources`: shutdown calls mid-run `flush()` which intentionally skips `_current_buffer` when `_pending_cr` is `True`, discarding a final `\r`-terminated output line. |
| BUG-16 | Medium | Low (Functionality) | Software Engineer | `src/pubrun/capture/liveness.py::_check_command_windows` & `_script_name_forms`: splits `wmic` `CommandLine` with `.split()` without stripping double quotes (and `_script_name_forms` uses host `PurePath`, failing to extract Windows basenames on POSIX), so quoted Windows paths fail exact script matching. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/file_io.py::_inspect_local_target` & `ProvenanceFileProxy` (Remediation Risk: Low — Functionality):** In `_inspect_local_target`, keep `record["path"] = path_str if effective_level == "name" else normalized_path` and perform all filesystem calls (`os.lstat`, `_readlink_normalized`, `os.stat`, `os.path.realpath`, `fingerprint_directory`, `sample_hash_file_checked`, `hash_file_checked`) on `normalized_path`. In `ProvenanceFileProxy.__init__`, anchor `self._abs_path = os.path.normpath(os.path.abspath(self._raw_path))` (with `OSError` fallback to `self._raw_path`) and use `self._abs_path` for `record["path"]` (unless `level == "name"`), `FileIdentity.from_path`, `os.path.realpath`, `os.lstat`, `_readlink_normalized`, `sample_hash_file_checked`, and `hash_file_checked`.
2. **`src/pubrun/capture/file_io.py::hash_file_checked` & `_inspect_local_target` (Remediation Risk: Low — Functionality):** Add `record_budget_outcome: bool = True` to `hash_file_checked` and gate all eleven `budget.record_outcome(...)` call sites through `_record_outcome(status)` (matching `sample_hash_file_checked`). Pass `record_budget_outcome=False` from `_inspect_local_target`'s regular-file `verify_digest=True` branch and record `"completed"` on match, `"failed"` on `caller_digest_mismatch`, and `res["hash_status"]` otherwise.
3. **`src/pubrun/capture/signals.py::SignalExitCapture._install_signal_handlers` (Remediation Risk: Low — Functionality):** Skip installing a shim when `previous is None` (with debug log), and track `OSError`/`ValueError` install rejections separately so `_signals_unavailable` is not falsely set when only C-level handlers were skipped.
4. **`src/pubrun/capture/signals.py::in_signal_finalization`, `finalization_lock`, & `_finalize_active_run` (Remediation Risk: Medium — Functionality):** Keep `_finalizing_active_run: bool = False` alongside `_finalizing_thread_ident: Optional[int] = None` and `_finalizing_pid: Optional[int] = None`; set/reset all three (plus `_timed_out_locks.clear()`) in `_finalize_active_run()`'s `try`/`finally` and in a POSIX `os.register_at_fork(after_in_child=...)` hook in `signals.py`. Implement thread- and PID-scoped `in_signal_finalization()` (falling back to `True` when `_finalizing_active_run` is `True` and `_finalizing_thread_ident is None` for direct legacy tests in `tests/test_signals.py`), and delegate `finalization_lock.__enter__()` to `in_signal_finalization()`.
5. **`src/pubrun/capture/console.py::TqdmSafeTee` (Remediation Risk: Low — Functionality):** Annotate `original_stream: Optional[TextIO]`, guard `if self.original_stream is not None:` in `write` (returning `len(data)`) and `flush`, and define `isatty(self) -> bool` returning `False` when `self.original_stream is None`.
6. **`src/pubrun/capture/console.py::TqdmSafeTee.flush` & `ConsoleInterceptor._cleanup_resources` (Remediation Risk: Low — Functionality):** Add keyword parameter `final: bool = False` to `TqdmSafeTee.flush` so `final=True` (invoked only from `_cleanup_resources`) flushes non-empty `_current_buffer` regardless of `_pending_cr` or `_tee_paused()`, clears `_pending_cr = False`, and emits no blank line when `_current_buffer` is empty.
7. **`src/pubrun/capture/resources.py::_get_cpu_percent_darwin` (Remediation Risk: Low — Functionality):** Pass `env={**os.environ, "LC_ALL": "C"}` to `subprocess.check_output` (matching `src/pubrun/capture/liveness.py::_get_cpu_macos`).
8. **`src/pubrun/capture/liveness.py::_check_command_windows`, `_script_name_forms`, & `_match_script_in_tokens` (Remediation Risk: Low — Functionality):** Add `_split_windows_cmdline(cmdline: str) -> List[str]` preserving Windows backslashes while stripping quotes and handling spaces/unmatched quotes; add `windows: bool = False` to `_script_name_forms` and `_match_script_in_tokens` (using `PureWindowsPath(tok).name` when `windows=True`); and call `_match_script_in_tokens(expected_script, _split_windows_cmdline(cmdline), windows=True)` from `_check_command_windows`.

## Deferred / out of scope (with reason)

None in this child IPD.

## Scope check

- Over-scope: none.
- Under-scope: none. All eight capture defects have single-concern E-items and cross-platform behavioral tests. Cross-Set neighbors `piuxhc` (`a1128-edge`, deferring `EC-19` to `ohej4n`), `kvwplo` (`a1128-edge`, deferring `EC-17` and trailing `\r` flush to `ohej4n`), and `mcm1er` (`a1128-compat`, adding the same `LC_ALL=C` env override and a native `QueryFullProcessImageNameW` pre-check before the `wmic` fallback) are compatible and composable in either merge order.

## Required tests / validation

- Add behavioral regression tests to `tests/test_capture_engine_bugs.py` covering all eight fixes:
  - `BUG-09`: two-directory `os.chdir()` repro verifying deferred output registration (including `level="name"` path preservation) and `ProvenanceFileProxy` (`pubrun.open()`, including symlinked relative paths) hash and inspect `dir_a`'s file rather than `dir_b`'s.
  - `BUG-13`: `register_input(..., verify_digest=True)` mismatch recording `files_failed == 1, files_hashed == 0`, and match recording `files_hashed == 1, files_failed == 0`.
  - `BUG-10`: `signal.getsignal() -> None` leaving C-level handler untouched (`signal.signal` not called on install or uninstall) and not falsely setting `_signals_unavailable` on main thread.
  - `BUG-11`: worker thread blocking normally on `finalization_lock` during `_finalize_active_run()` without bypassing or mutating `_timed_out_locks`, finalizing thread still timing out boundedly, and fork-reset clearing state.
  - `BUG-12`: `ConsoleInterceptor` with `sys.stdout = None` and `sys.stderr = None` supporting `print()`, `flush()`, `isatty() is False`, writing logs, and restoring `None` on `stop()`.
  - `BUG-15`: trailing `\r`-terminated output preserved on `ConsoleInterceptor.stop()`, mid-run `flush()` still squashing intermediate redraws, and empty buffer with `_pending_cr = True` writing no blank line.
  - `BUG-14`: `_get_cpu_percent_darwin` passing `env["LC_ALL"] == "C"` to `subprocess.check_output` and parsing `"12.5"` -> `12.5`.
  - `BUG-16`: `_check_command_windows` matching quoted `"C:\work\my train.py"` against `"my train.py"` and `"my_train"`, matching quoted `"C:\work\train.py"` against `"train.py"`, handling unmatched quotes safely, and returning `False` for an unrelated script (verified on Linux/macOS/Windows via `PureWindowsPath`).
- Run `python -m pytest tests/test_capture_engine_bugs.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_signals.py tests/test_resources.py tests/test_liveness.py tests/test_capture.py tests/test_exec_foundation.py tests/test_hook_ownership_rollback.py tests/test_runtime_safety.py --no-cov -p randomly` plus `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

N/A — internal capture correctness fixes preserving existing manifest schema and public APIs.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste `git diff src/pubrun/capture/file_io.py` for `_inspect_local_target` and `ProvenanceFileProxy` anchored-path handling and `python -m pytest tests/test_capture_engine_bugs.py tests/test_file_registration.py tests/test_file_io_provenance.py -v --no-cov -p randomly` output (exit code `0`) showing passing two-directory `os.chdir()` tests for deferred outputs, `level="name"` preservation, and `ProvenanceFileProxy` (including symlinks).
  - Observed evidence:
    - `git diff src/pubrun/capture/file_io.py`: kept `record["path"] = path_str if effective_level == "name" else normalized_path` in `_inspect_local_target`, switched all filesystem calls (`os.lstat`, `_readlink_normalized`, `os.stat`, `os.path.realpath`, `fingerprint_directory`, `sample_hash_file_checked`, `hash_file_checked`) in `_inspect_local_target` to `normalized_path`, anchored `self._abs_path = os.path.normpath(os.path.abspath(self._raw_path))` (with `OSError` fallback) in `ProvenanceFileProxy.__init__`, and used `self._abs_path` for non-`"name"` `record["path"]`, `FileIdentity.from_path`, `os.path.realpath`, `os.lstat`, `_readlink_normalized`, `sample_hash_file_checked`, and `hash_file_checked`.
    - `python3 -m pytest tests/test_capture_engine_bugs.py tests/test_file_registration.py tests/test_file_io_provenance.py --no-cov -p randomly` (exit code `0`, 159 passed in 13.74s; verbose targeted verification exit code `0`, seed `640748137`):
      ```text
      tests/test_capture_engine_bugs.py::TestFileIoChdirAnchoring::test_provenance_file_proxy_symlink_anchored_across_chdir PASSED [ 62%]
      tests/test_capture_engine_bugs.py::TestFileIoChdirAnchoring::test_deferred_output_level_name_preserves_relative_path_and_verifies_anchored_file PASSED [ 75%]
      tests/test_capture_engine_bugs.py::TestFileIoChdirAnchoring::test_provenance_file_proxy_anchors_path_across_chdir PASSED [ 87%]
      tests/test_capture_engine_bugs.py::TestFileIoChdirAnchoring::test_deferred_output_hashes_registration_dir_after_chdir PASSED [100%]
      159 passed in 13.74s
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste `git diff src/pubrun/capture/file_io.py` for `hash_file_checked(..., record_budget_outcome=True)` and `_inspect_local_target`'s verify branch, plus `python -m pytest tests/test_capture_engine_bugs.py tests/test_file_registration.py -v --no-cov -p randomly` output (exit code `0`) showing passing tests for `verify_digest=True` mismatch (`files_failed == 1, files_hashed == 0`) and match (`files_hashed == 1, files_failed == 0`).
  - Observed evidence:
    - `git diff src/pubrun/capture/file_io.py`: added `record_budget_outcome: bool = True` to `hash_file_checked`, gated all 11 `budget.record_outcome(...)` sites through `_record_outcome(status)`, passed `record_budget_outcome=False` from `_inspect_local_target`'s regular-file `verify_digest=True` branch, and called `budget.record_outcome("completed")` on match, `budget.record_outcome("failed")` on `caller_digest_mismatch`, and `budget.record_outcome(res["hash_status"])` otherwise.
    - `python3 -m pytest tests/test_capture_engine_bugs.py tests/test_file_registration.py --no-cov -p randomly` (exit code `0`, 108 passed in 6.19s; verbose targeted verification exit code `0`, seed `640748137`):
      ```text
      tests/test_capture_engine_bugs.py::TestVerifyDigestBudgetAccounting::test_verify_digest_mismatch_records_failed_not_hashed PASSED [ 25%]
      tests/test_capture_engine_bugs.py::TestVerifyDigestBudgetAccounting::test_hash_file_checked_respects_record_budget_outcome_flag PASSED [ 37%]
      tests/test_capture_engine_bugs.py::TestVerifyDigestBudgetAccounting::test_verify_digest_match_records_hashed_not_failed PASSED [ 50%]
      108 passed in 6.19s
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste `git diff src/pubrun/capture/signals.py` for `_install_signal_handlers` C-level skip and `_signals_unavailable` guard, plus `python -m pytest tests/test_capture_engine_bugs.py tests/test_signals.py tests/test_hook_ownership_rollback.py -v --no-cov -p randomly` output (exit code `0`) showing passing tests for `signal.getsignal() -> None` preservation and main-thread `_signals_unavailable` accuracy.
  - Observed evidence:
    - `git diff src/pubrun/capture/signals.py`: checked `if previous is None:` with debug logging and `continue` before installing a shim in `_install_signal_handlers`, tracked `OSError`/`ValueError` failures separately via `install_failed = True`, and gated `self._signals_unavailable = True` on `if install_failed and not self._previous_handlers:`.
    - `python3 -m pytest tests/test_capture_engine_bugs.py tests/test_signals.py tests/test_hook_ownership_rollback.py --no-cov -p randomly` (exit code `0`, 164 passed in 15.07s; verbose targeted verification exit code `0`, seed `1609361514`):
      ```text
      tests/test_capture_engine_bugs.py::TestNativeCLevelSignalPreservation::test_skips_native_c_handler_on_install_and_uninstall PASSED [ 10%]
      tests/test_capture_engine_bugs.py::TestNativeCLevelSignalPreservation::test_all_c_level_handlers_do_not_set_signals_unavailable PASSED [ 20%]
      tests/test_signals.py::TestSignalNonMainThread::test_warns_on_non_main_thread PASSED [100%]
      164 passed in 15.07s
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste `git diff src/pubrun/capture/signals.py` for thread-/PID-scoped `in_signal_finalization()`, `finalization_lock`, `_finalize_active_run`, and POSIX fork reset, plus `python -m pytest tests/test_capture_engine_bugs.py tests/test_signals.py tests/test_runtime_safety.py -v --no-cov -p randomly` output (exit code `0`) showing worker-thread blocking during `_finalize_active_run()`, finalizing-thread bounded timeout, fork-reset behavior, and existing `tests/test_signals.py` suites passing unchanged.
  - Observed evidence:
    - `git diff src/pubrun/capture/signals.py`: added `_finalizing_thread_ident: Optional[int] = None` and `_finalizing_pid: Optional[int] = None` alongside `_finalizing_active_run: bool = False`, registered `_reset_finalization_state_in_child` via `os.register_at_fork(after_in_child=...)` on POSIX, scoped `in_signal_finalization()` to finalizing PID and thread (with fallback to `True` when `_finalizing_thread_ident is None` for direct legacy tests), delegated `finalization_lock.__enter__()` to `in_signal_finalization()`, and updated `_finalize_active_run()` re-entry guard and `finally:` cleanup.
    - `python3 -m pytest tests/test_capture_engine_bugs.py tests/test_signals.py tests/test_runtime_safety.py --no-cov -p randomly` (exit code `0`, 152 passed in 18.06s; verbose targeted verification exit code `0`, seed `1609361514`):
      ```text
      tests/test_capture_engine_bugs.py::TestThreadScopedFinalizationLock::test_worker_thread_blocks_normally_during_signal_finalization PASSED [ 30%]
      tests/test_capture_engine_bugs.py::TestThreadScopedFinalizationLock::test_pid_mismatch_and_fork_reset_clear_finalization_state PASSED [ 40%]
      tests/test_signals.py::TestFinalizationLock::test_finalize_active_run_clears_timed_out_locks PASSED [ 60%]
      tests/test_signals.py::TestFinalizationLock::test_blocks_normally_outside_signal_finalization PASSED [ 70%]
      tests/test_signals.py::TestFinalizationLock::test_skips_wait_for_lock_that_already_timed_out PASSED [ 80%]
      tests/test_signals.py::TestFinalizationLock::test_gives_up_within_bound_during_signal_finalization PASSED [ 90%]
      152 passed in 18.06s
      ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste `git diff src/pubrun/capture/console.py` for `Optional[TextIO]`, `original_stream is not None` guards, and `TqdmSafeTee.isatty`, plus `python -m pytest tests/test_capture_engine_bugs.py tests/test_capture.py -v --no-cov -p randomly` output (exit code `0`) showing passing tests for `sys.stdout = None` / `sys.stderr = None` `print()`, `flush()`, `isatty()`, logging, and restoration.
  - Observed evidence:
    - `git diff src/pubrun/capture/console.py`: annotated `TqdmSafeTee.__init__(..., original_stream: Optional[TextIO], ...)`, guarded `if self.original_stream is not None:` in `TqdmSafeTee.write` (returning `len(data)` when `None`) and `TqdmSafeTee.flush`, and defined `TqdmSafeTee.isatty(self) -> bool` returning `False` when `self.original_stream is None`.
    - `python3 -m pytest tests/test_capture_engine_bugs.py tests/test_capture.py --no-cov -p randomly` (exit code `0`, 124 passed in 4.52s; verbose targeted verification exit code `0`, seed `2065155507`):
      ```text
      tests/test_capture_engine_bugs.py::TestConsoleNoneStreams::test_console_interceptor_with_none_streams PASSED [ 15%]
      tests/test_capture_engine_bugs.py::TestConsoleNoneStreams::test_tee_with_none_original_stream_returns_len PASSED [ 23%]
      124 passed in 4.52s
      ```
  - Result: pass

- [x] V-06 validates E-06
  - Required evidence: Paste `git diff src/pubrun/capture/console.py` for `TqdmSafeTee.flush(self, *, final: bool = False)` and `ConsoleInterceptor._cleanup_resources`, plus `python -m pytest tests/test_capture_engine_bugs.py tests/test_capture.py tests/test_hook_ownership_rollback.py -v --no-cov -p randomly` output (exit code `0`) showing passing tests for final `\r` shutdown flush, mid-run redraw squashing, and no blank line on empty `_current_buffer`.
  - Observed evidence:
    - `git diff src/pubrun/capture/console.py`: extended `TqdmSafeTee.flush(self, *, final: bool = False)` so mid-run `flush()` keeps `_tee_paused()` and `_pending_cr` deferral while `final=True` flushes non-empty `_current_buffer`, clears `_pending_cr = False`, and writes no blank line on empty buffer; invoked shutdown final flush from `ConsoleInterceptor._cleanup_resources()` via `_flush_tee_final()` (preserving compatibility with 0-arg `flush` overrides in `tests/test_hook_ownership_rollback.py`).
    - `python3 -m pytest tests/test_capture_engine_bugs.py tests/test_capture.py tests/test_hook_ownership_rollback.py --no-cov -p randomly` (exit code `0`, 163 passed in 5.17s; verbose targeted verification exit code `0`, seeds `1609361514` & `2065155507`):
      ```text
      tests/test_capture_engine_bugs.py::TestConsoleShutdownTrailingCrFlush::test_final_flush_clears_pending_cr_and_works_when_paused PASSED [ 84%]
      tests/test_capture_engine_bugs.py::TestConsoleShutdownTrailingCrFlush::test_shutdown_flushes_final_cr_line_while_mid_run_flush_still_squashes PASSED [ 92%]
      tests/test_capture_engine_bugs.py::TestConsoleShutdownTrailingCrFlush::test_shutdown_empty_buffer_with_pending_cr_emits_no_blank_line PASSED [100%]
      tests/test_hook_ownership_rollback.py::TestConsoleInterceptorOwnershipRollback::test_stop_runs_cleanup_independently_and_is_idempotent PASSED [ 50%]
      163 passed in 5.17s
      ```
  - Result: pass

- [x] V-07 validates E-07
  - Required evidence: Paste `git diff src/pubrun/capture/resources.py` for `_get_cpu_percent_darwin` `LC_ALL=C` env override, plus `python -m pytest tests/test_capture_engine_bugs.py tests/test_resources.py tests/test_exec_foundation.py -v --no-cov -p randomly` output (exit code `0`) showing passing tests verifying `env["LC_ALL"] == "C"` and float parsing.
  - Observed evidence:
    - `git diff src/pubrun/capture/resources.py`: passed `env={**os.environ, "LC_ALL": "C"}` to `subprocess.check_output` in `_get_cpu_percent_darwin`.
    - `python3 -m pytest tests/test_capture_engine_bugs.py tests/test_resources.py tests/test_exec_foundation.py --no-cov -p randomly` (exit code `0`, 121 passed in 7.18s; verbose targeted verification exit code `0`, seed `2065155507`):
      ```text
      tests/test_capture_engine_bugs.py::TestDarwinCpuPercentLocale::test_darwin_cpu_percent_passes_lc_all_c_and_parses_float PASSED [  7%]
      121 passed in 7.18s
      ```
  - Result: pass

- [x] V-08 validates E-08
  - Required evidence: Paste `git diff src/pubrun/capture/liveness.py` for `_split_windows_cmdline`, `_script_name_forms(..., windows=...)`, `_match_script_in_tokens(..., windows=...)`, and `_check_command_windows`, plus `python -m pytest tests/test_capture_engine_bugs.py tests/test_liveness.py -v --no-cov -p randomly` output (exit code `0`) showing passing tests for quoted Windows paths with and without spaces, unmatched quotes, and unrelated-script mismatch.
  - Observed evidence:
    - `git diff src/pubrun/capture/liveness.py`: added `_split_windows_cmdline(cmdline: str) -> List[str]` preserving backslashes while stripping quotes on unquoted-whitespace splits and tolerating unmatched quotes; added `windows: bool = False` to `_script_name_forms` and `_match_script_in_tokens` using `PureWindowsPath(tok).name` when `windows=True`; updated `_check_command_windows` to call `_match_script_in_tokens(expected_script, _split_windows_cmdline(cmdline), windows=True)`.
    - `python3 -m pytest tests/test_capture_engine_bugs.py tests/test_liveness.py --no-cov -p randomly` (exit code `0`, 117 passed in 2.31s; verbose targeted verification exit code `0`, seed `2065155507`):
      ```text
      tests/test_capture_engine_bugs.py::TestWindowsWmicCommandQuoting::test_check_command_windows_quoted_paths_cross_platform[python.exe "C:\\work\\other.py"-train.py-False] PASSED [ 38%]
      tests/test_capture_engine_bugs.py::TestWindowsWmicCommandQuoting::test_check_command_windows_quoted_paths_cross_platform[python.exe "C:\\work\\my train.py" --epochs 5-my_train-True] PASSED [ 46%]
      tests/test_capture_engine_bugs.py::TestWindowsWmicCommandQuoting::test_check_command_windows_quoted_paths_cross_platform["C:\\Program Files\\Python\\python.exe" "C:\\work\\train.py"-train.py-True] PASSED [ 53%]
      tests/test_capture_engine_bugs.py::TestWindowsWmicCommandQuoting::test_check_command_windows_quoted_paths_cross_platform[python.exe "C:\\work\\my train.py-my train.py-True] PASSED [ 61%]
      tests/test_capture_engine_bugs.py::TestWindowsWmicCommandQuoting::test_check_command_windows_quoted_paths_cross_platform[python.exe "C:\\work\\my train.py" --epochs 5-my train.py-True] PASSED [ 69%]
      tests/test_capture_engine_bugs.py::TestWindowsWmicCommandQuoting::test_split_windows_cmdline_preserves_backslashes_and_handles_quotes PASSED [ 76%]
      117 passed in 2.31s
      ```
  - Result: pass

- [x] V-09 validates E-09
  - Required evidence: Paste full summary output (exit code `0`) of `python -m pytest tests/test_capture_engine_bugs.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_signals.py tests/test_resources.py tests/test_liveness.py tests/test_capture.py tests/test_exec_foundation.py tests/test_hook_ownership_rollback.py tests/test_runtime_safety.py --no-cov -p randomly` and full output (exit code `0`, `Success: no issues found`) of `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Observed evidence:
    - `python3 -m pytest tests/test_capture_engine_bugs.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_signals.py tests/test_resources.py tests/test_liveness.py tests/test_capture.py tests/test_exec_foundation.py tests/test_hook_ownership_rollback.py tests/test_runtime_safety.py --no-cov -p randomly` (exit code `0`, seed `4011176324`):
      ```text
      ============================= 380 passed in 42.44s =============================
      ```
    - `mypy && mypy --platform win32 && mypy --platform darwin` (exit code `0`):
      ```text
      Success: no issues found in 92 source files
      Success: no issues found in 92 source files
      Success: no issues found in 92 source files
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: Nine single-concern E-items (eight capture bug fixes plus one subsystem validation pass) across five task groups and six Scope-Paths in child IPD `ohej4n` (Order 02 of Set `a1128-bugs`); splitting further into separate child IPDs would fragment Set `a1128-bugs` without reducing file contention or review surface.

Human approval (`- Status: approved`) and resolution of all blocking open questions are required before executing this plan. Stay within the declared `- Scope-Paths:` fence (any out-of-scope edit must be justified via `--scope-reason` and any unmodified declared path via `--scope-ack`), commit only changed paths through `aw commit <plan> -- <paths>`, and never push without an explicit human directive. You MUST paste the actual runner output for every `V-*` item (never claim tests passed without running them). After every `E-*` is `performed` and every `V-*` is `pass`, complete the lifecycle transition to `.aw/records/plans/executed/` via `aw ipd finalize` when executing directly (or leave finalization to the runner when executing in an automated lane).
