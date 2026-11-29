# IPD: Fix capture file I/O, signals, console, and platform bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/file_io.py, src/pubrun/capture/signals.py, src/pubrun/capture/console.py, src/pubrun/capture/resources.py, src/pubrun/capture/liveness.py, tests/test_capture_engine_bugs.py
- Item-Dependencies: none
- Status: to-review
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-bugs
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: ohej4n

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 8 changes.

## Goal

Fix eight verified correctness defects across `pubrun`'s file I/O provenance, signal handling, console teeing, macOS CPU polling, and Windows liveness verification (`BUG-09` through `BUG-16`), with behavioral regression tests.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: File I/O provenance anchoring and digest-verification budget accounting

- [ ] E-01 Fix `os.chdir()`-sensitive relative path handling in `finalize_pending_registrations` and `ProvenanceFileProxy` and fix `verify_digest=True` budget accounting in `hash_file_checked` / `_inspect_local_target` in `src/pubrun/capture/file_io.py` (`BUG-09`, `BUG-13`), with regression tests in `tests/test_capture_engine_bugs.py`.
  - Depends on: none
  - Expected outcome: Deferred registrations and open `ProvenanceFileProxy` instances inspect and hash the anchored open/registration-time absolute path even after `os.chdir()`; and `register_input(..., verify_digest=True)` with a mismatched digest increments `hashing_summary.files_failed` instead of `files_hashed`.
  - Execution state: pending

### Task group 2: Signal handler preservation and thread-scoped finalization lock

- [ ] E-02 Skip overwriting non-Python C-level signal handlers (`signal.getsignal(signum) is None`) in `SignalExitCapture._install_signal_handlers` and scope `finalization_lock` to the finalizing thread ID (`_finalizing_thread_ident`) in `src/pubrun/capture/signals.py` (`BUG-10`, `BUG-11`), with regression tests in `tests/test_capture_engine_bugs.py`.
  - Depends on: none
  - Expected outcome: `SignalExitCapture` leaves C-level signal handlers untouched rather than installing an unchainable, unrestorable shim; and non-finalizing worker threads block normally on `finalization_lock` during lethal-signal finalization without bypassing locks or poisoning `_timed_out_locks`.
  - Execution state: pending

### Task group 3: Console `None` stream guard and final `\r` shutdown flush

- [ ] E-03 Guard `self.original_stream is not None` in `TqdmSafeTee.write` and `TqdmSafeTee.flush` and add a final-flush path used by `ConsoleInterceptor._cleanup_resources` for trailing `\r`-buffered lines in `src/pubrun/capture/console.py` (`BUG-12`, `BUG-15`), with regression tests in `tests/test_capture_engine_bugs.py`.
  - Depends on: none
  - Expected outcome: `print()` and `flush()` succeed without raising `AttributeError` when `sys.stdout` or `sys.stderr` is `None` (windowless `pythonw.exe`); and `ConsoleInterceptor.stop()` flushes a final `\r`-terminated buffered line into the log file without emitting intermediate redraws during mid-run `flush()`.
  - Execution state: pending

### Task group 4: macOS locale-safe CPU polling and Windows `wmic` quote parsing

- [ ] E-04 Pass `env={**os.environ, "LC_ALL": "C"}` in `_get_cpu_percent_darwin` (`src/pubrun/capture/resources.py`) and tokenize quoted Windows command lines in `_check_command_windows` (`src/pubrun/capture/liveness.py`) (`BUG-14`, `BUG-16`), with regression tests in `tests/test_capture_engine_bugs.py`.
  - Depends on: none
  - Expected outcome: `_get_cpu_percent_darwin` always invokes BSD `ps` under `LC_ALL=C` so comma-decimal locales do not produce `ValueError` / `0.0`; and `_check_command_windows` strips quotes and splits Win32 command lines accurately so quoted paths like `"C:\work\my train.py"` match `"my train.py"` and `"my_train"`.
  - Execution state: pending

### Task group 5: Subsystem validation

- [ ] E-05 Run targeted `pytest` and `mypy` validation on all modified capture modules.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_capture_engine_bugs.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_signals.py tests/test_resources.py tests/test_liveness.py` and `mypy` pass with zero errors.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Capture modules must respect pubrun's Golden Rule (never crash host code) and zero-dependency Python `>=3.8` compatibility.
- Cross-platform `mypy` (`linux`, `win32`, `darwin`) runs in CI on all `src/pubrun/capture/` modules.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-09 | Blocker | Low (Functionality) | Data Integrity | `src/pubrun/capture/file_io.py` (`finalize_pending_registrations`, `ProvenanceFileProxy`): passes unanchored relative `item.path_str` / `self._raw_path` to stat/hash helpers after `os.chdir()`, silently hashing a different file in the new cwd under the original directory's path or falsely marking existing files missing. |
| BUG-10 | High | Low (Functionality) | Software Engineer | `src/pubrun/capture/signals.py` (`SignalExitCapture._install_signal_handlers`, `_make_handler`, `_restore_signal_handlers`): overwrites C-level signal handlers (`getsignal() is None`, common in CUDA/MPI/OpenMP), turning lethal signals into no-ops and failing `signal.signal(signum, None)` with `TypeError` on `uninstall()`. |
| BUG-11 | High | Medium (Functionality) | QA / Concurrency | `src/pubrun/capture/signals.py` (`finalization_lock`, `_finalize_active_run`): checks process-global `_finalizing_active_run` instead of the finalizing thread ID, letting concurrent worker threads bypass locks and insert lock IDs into `_timed_out_locks`. |
| BUG-12 | High | Low (Functionality) | QA Engineer | `src/pubrun/capture/console.py` (`TqdmSafeTee.write`, `TqdmSafeTee.flush`, `ConsoleInterceptor.start`): wraps `sys.stdout = None` / `sys.stderr = None` (Windows `pythonw.exe`) and calls `None.write(...)`, crashing host `print()` with `AttributeError`. |
| BUG-13 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/capture/file_io.py` (`hash_file_checked`, `_inspect_local_target`): `hash_file_checked` lacks `record_budget_outcome: bool = True` and unconditionally increments `files_hashed`, so `verify_digest=True` mismatches report `files_hashed == 1, files_failed == 0`. |
| BUG-14 | Medium | Low (Functionality) | Software Engineer | `src/pubrun/capture/resources.py` (`_get_cpu_percent_darwin`): omits `LC_ALL=C` when calling BSD `ps`, causing `float("12,5")` to fail under comma-decimal locales and silently return `0.0`. |
| BUG-15 | Medium | Low (Functionality) | QA Engineer | `src/pubrun/capture/console.py` (`TqdmSafeTee.flush`, `ConsoleInterceptor._cleanup_resources`): shutdown calls mid-run `flush()` which intentionally skips `_current_buffer` when `_pending_cr` is `True`, discarding a final `\r`-terminated output line. |
| BUG-16 | Medium | Low (Functionality) | Software Engineer | `src/pubrun/capture/liveness.py` (`_check_command_windows`): splits `wmic` `CommandLine` with `.split()` without stripping double quotes, leaving trailing `"` attached to script basenames so exact script matching fails on Windows. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/file_io.py` (Remediation Risk: Low — Functionality):** In `finalize_pending_registrations`, pass `path_str=item.normalized_path` to `_inspect_local_target` (preserving `item.path_str` only for `record["path"]` when `effective_level == "name"`). In `ProvenanceFileProxy.__init__`, capture `self._abs_path = os.path.normpath(os.path.abspath(self._raw_path))` at open time and use `self._abs_path` for `record["path"]` (unless `level == "name"`), `realpath`, `lstat`, `FileIdentity.from_path`, `sample_hash_file_checked`, and `hash_file_checked`. Add `record_budget_outcome: bool = True` to `hash_file_checked`, pass `record_budget_outcome=False` from the `verify_digest=True` branch of `_inspect_local_target`, and record `"completed"` on match, `"failed"` on `caller_digest_mismatch`, and `res["hash_status"]` otherwise.
2. **`src/pubrun/capture/signals.py` (Remediation Risk: Medium — Functionality):** In `SignalExitCapture._install_signal_handlers`, check `if previous is None: continue` before installing a shim. Replace the boolean `_finalizing_active_run` check in `finalization_lock.__enter__` with `_finalizing_thread_ident: Optional[int] = None` set to `threading.get_ident()` inside `_finalize_active_run` (reset in the `finally:` block of `_finalize_active_run`) so only the finalizing thread uses bounded/lock-free acquisition.
3. **`src/pubrun/capture/console.py` (Remediation Risk: Low — Functionality):** Guard `if self.original_stream is not None:` in `TqdmSafeTee.write` and `TqdmSafeTee.flush` (returning `len(data)` when `original_stream is None`). Add `_flush_final()` (or `flush(final=True)`) on `TqdmSafeTee` and invoke it from `ConsoleInterceptor._cleanup_resources()` so any remaining `_current_buffer` with `_pending_cr == True` is written at shutdown.
4. **`src/pubrun/capture/resources.py` & `src/pubrun/capture/liveness.py` (Remediation Risk: Low — Functionality):** Pass `env={**os.environ, "LC_ALL": "C"}` to `subprocess.check_output` in `_get_cpu_percent_darwin`. Parse Win32 quoted tokens in `_check_command_windows` (handling quoted paths with spaces and stripping surrounding `"` before `_match_script_in_tokens`).

## Deferred / out of scope (with reason)

None in this child IPD.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Add behavioral regression tests to `tests/test_capture_engine_bugs.py` covering all eight fixes (including the two-directory `os.chdir()` repro verifying `dir_a/out.bin` gets `dir_a`'s digest, `verify_digest=True` mismatch counters, `signal.getsignal() -> None`, worker-thread blocking during `finalization_lock`, `sys.stdout = None` `ConsoleInterceptor`, trailing `\r` shutdown flush, `LC_ALL=C` in `_get_cpu_percent_darwin`, and quoted `wmic` paths with spaces).
- Run `python -m pytest tests/test_capture_engine_bugs.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_signals.py tests/test_resources.py tests/test_liveness.py` and `mypy`.

## Spec / documentation sync

N/A — internal capture correctness fixes preserving existing manifest schema and public APIs.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `python -m pytest tests/test_capture_engine_bugs.py tests/test_file_registration.py -v` output showing passing tests for `os.chdir()` deferred output + `ProvenanceFileProxy` hashing and `verify_digest=True` mismatch `files_failed == 1, files_hashed == 0`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `python -m pytest tests/test_capture_engine_bugs.py tests/test_signals.py -v` output showing passing tests for C-level `getsignal() is None` preservation and worker-thread blocking under `finalization_lock`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `python -m pytest tests/test_capture_engine_bugs.py -k "console or stdout_none or trailing_cr" -v` output showing passing tests for `sys.stdout = None` and final `\r` shutdown flush.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `python -m pytest tests/test_capture_engine_bugs.py tests/test_resources.py tests/test_liveness.py -v` output showing passing tests for `LC_ALL=C` in `_get_cpu_percent_darwin` and quoted Windows `wmic` script matching.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste full output of `python -m pytest tests/test_capture_engine_bugs.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_signals.py tests/test_resources.py tests/test_liveness.py` and `mypy` showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`) and resolution of all blocking open questions are required before executing this plan. Stay within the declared `- Scope-Paths:` fence (any out-of-scope edit must be justified via `--scope-reason` and any unmodified declared path via `--scope-ack`), commit only changed paths through `aw commit <plan> -- <paths>`, and never push without an explicit human directive. You MUST paste the actual runner output for every `V-*` item (never claim tests passed without running them). After every `E-*` is `performed` and every `V-*` is `pass`, complete the lifecycle transition to `.aw/records/plans/executed/` via `aw ipd finalize` when executing directly (or leave finalization to the runner when executing in an automated lane).
