# IPD: Harden console resource polling liveness hardware and filesystem edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/console.py, src/pubrun/capture/resources.py, src/pubrun/capture/liveness.py, src/pubrun/capture/filesystem.py, src/pubrun/capture/hardware.py, tests/test_resources.py, tests/test_liveness.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: medium
- Set: a1128-edge
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: kvwplo

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering console interception, resource polling, PID liveness, hardware, and filesystem capture boundaries.

## Goal

Fix state, numeric, locale, and encoding edge cases in console capture, Linux/macOS resource polling, PID liveness verification, and hardware/filesystem subprocess probes so transient read failures, comma-decimal locales, zombie processes, `NaN` timestamps, and non-UTF-8 outputs never leak FDs, drop output, or corrupt telemetry.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item covers one focused change and its matching `V-*` item verifies concrete pasted evidence. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Console, resource polling, and liveness boundaries

- [ ] E-01 Harden `ConsoleInterceptor` lifecycle idempotency and `TqdmSafeTee` thread-local error guard and teardown flush in `src/pubrun/capture/console.py`.
  - Depends on: none
  - Expected outcome: Calling `ConsoleInterceptor.start()` twice returns `True` without overwriting `original_stdout`/`original_stderr` or leaking FDs; calling `stop()` without prior `start()` reports `captured=False`; `TqdmSafeTee._in_error_log` uses `threading.local()` so another thread's writes are never dropped; and teardown flushes a trailing `\r`-terminated `_current_buffer`.
  - Execution state: pending

- [ ] E-02 Fix Linux tree CPU unreadable sentinel and macOS `LC_ALL=C` locale in `src/pubrun/capture/resources.py`.
  - Depends on: none
  - Expected outcome: `_get_tree_cpu_jiffies_linux` tracks `read_any` and returns `-1` when no `/proc/<pid>/stat` file was readable so `_poll_tree_cpu` never resets `_last_tree_jiffies` to `0` and spikes `peak_tree_cpu_percent`; `_get_cpu_percent_darwin` passes `env={**os.environ, "LC_ALL": "C"}` so comma-decimal locales parse cleanly.
  - Execution state: pending

- [ ] E-03 Harden `is_same_process`, zombie detection, and PID validation in `src/pubrun/capture/liveness.py`.
  - Depends on: none
  - Expected outcome: `is_same_process` checks `math.isfinite` on `expected_start_utc` and `tolerance` before comparison (falling back conservatively on non-finite values); Linux `/proc/<pid>/stat` state `'Z'` is treated as dead/not-same-process; and `get_process_start_time`, `get_rss_bytes`, and `get_cpu_percent` validate positive non-`bool` integer `pid` values.
  - Execution state: pending

### Task group 2: Subprocess UTF-8 resilience, config guards, and tests

- [ ] E-04 Add `encoding="utf-8", errors="replace"` to subprocess calls and guard non-dict nested config sections in `src/pubrun/capture/filesystem.py` and `src/pubrun/capture/hardware.py`.
  - Depends on: none
  - Expected outcome: `_mac_mount_table` and `_get_gpus` survive non-UTF-8 bytes in command output without raising `UnicodeDecodeError`, and non-dict `config.get("capture")` or sub-section values do not raise `AttributeError`.
  - Execution state: pending

- [ ] E-05 Add behavior-based regression tests in `tests/test_resources.py` and `tests/test_liveness.py` and run targeted `pytest` and `mypy`.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: Regression tests verify every fix in this child plan and pass alongside existing suites and `mypy`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- All modules in `src/pubrun/capture/` are Python 3.8+ standard-library-only and run inside failure-isolated guards.
- `src/pubrun/capture/liveness.py` enforces conservative fallback when start time is genuinely unreadable, but must reject invalid PIDs and detect zombies accurately.
- Tests assert observable behavior and return values without code-pinning.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-15 | Medium | Low (functionality) | QA / Software Engineer | `src/pubrun/capture/console.py` (`ConsoleInterceptor.start`, `stop`): repeat `start()` leaks log FDs and traps `original_stdout` as a `TqdmSafeTee`; `stop()` without `start()` falsely reports `stdout.captured=True, status="complete"`. |
| EC-16 | Medium | Low (functionality) | QA Engineer | `src/pubrun/capture/resources.py` (`_get_tree_cpu_jiffies_linux`): returns `0` instead of `-1` when all `/proc/<p>/stat` reads fail, resetting `_last_tree_jiffies` to `0` and causing massive spurious `peak_tree_cpu_percent` spikes on the next tick. |
| EC-17 | Medium | Low (functionality) | QA Engineer | `src/pubrun/capture/resources.py` (`_get_cpu_percent_darwin`): omits `LC_ALL=C` when invoking `ps`, silently returning `0.0` on comma-decimal locales (`"12,5"`). |
| EC-18b | Medium | Low (functionality) | QA / Security Engineer | `src/pubrun/capture/liveness.py` (`is_same_process`, `get_process_start_time`, `get_rss_bytes`, `get_cpu_percent`): `NaN` timestamps evaluate `abs(...) < tolerance` to `False` (falsely declaring a live run dead), Linux zombies (`State: Z`) pass as alive/same process, and Linux/macOS helpers do not validate `pid` (`"self"`, `-1`, `True`). |
| EC-20 | Low | Low (functionality) | QA Engineer | `src/pubrun/capture/filesystem.py` (`_mac_mount_table`) and `src/pubrun/capture/hardware.py` (`_get_gpus`): `subprocess.check_output(..., text=True)` lacks `encoding="utf-8", errors="replace"`, aborting detection on non-UTF-8 output. |
| EC-21 | Low | Low (functionality) | QA Engineer | `src/pubrun/capture/hardware.py`, `console.py`, and sibling capture modules do chained `config.get("capture", {}).get(..., {})`, raising `AttributeError` on explicit `None` sections. |
| EC-22 | Low | Low (functionality) | Software Engineer | `src/pubrun/capture/console.py` (`TqdmSafeTee.write`, `flush`): non-thread-local `_in_error_log` drops concurrent threads' output on log error, and final `\r`-terminated `_current_buffer` is discarded on teardown. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/console.py`:** Add `if self._started: return True` at the start of `ConsoleInterceptor.start()`, track whether interception ever started so `stop()` returns `captured=False` when never started, guard `config.get("console")` with `isinstance(..., dict)`, replace instance bool `_in_error_log` with `threading.local()`, and flush remaining `_current_buffer` during teardown even when `_pending_cr` is `True`.
2. **`src/pubrun/capture/resources.py`:** Track `read_any = False` in `_get_tree_cpu_jiffies_linux` and return `total if read_any else -1`. Pass `env={**os.environ, "LC_ALL": "C"}` to `subprocess.check_output` in `_get_cpu_percent_darwin`.
3. **`src/pubrun/capture/liveness.py`:** Add a shared `_is_valid_pid(pid)` check to `get_process_start_time`, `get_rss_bytes`, and `get_cpu_percent`; reject Linux `/proc/<pid>/stat` state `'Z'` in `is_pid_alive` / `is_same_process`; check `math.isfinite(expected_start_utc) and math.isfinite(tolerance)` before comparing in `is_same_process`.
4. **`src/pubrun/capture/filesystem.py` & `src/pubrun/capture/hardware.py`:** Pass `encoding="utf-8", errors="replace"` in `_mac_mount_table` and `_get_gpus`, and guard nested config dict reads with `isinstance(..., dict)`.
5. **`tests/test_resources.py` & `tests/test_liveness.py`:** Add targeted regression tests for each change above.

## Deferred / out of scope (with reason)

None.

## Scope check

- Over-scope: none.
- Under-scope: none for this subsystem.

## Required tests / validation

Run `python -m pytest tests/test_resources.py tests/test_liveness.py tests/test_hardware.py tests/test_capture.py tests/test_capture_engines.py` and `mypy src/pubrun/capture/console.py src/pubrun/capture/resources.py src/pubrun/capture/liveness.py src/pubrun/capture/filesystem.py src/pubrun/capture/hardware.py`.

## Spec / documentation sync

N/A: changes preserve documented telemetry and liveness contracts in `docs/architecture.md`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/capture/console.py` and pasted `pytest` output verifying idempotent `start()`, unstarted `stop()`, thread-local `_in_error_log`, and trailing `\r` flush on teardown.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/capture/resources.py` and pasted `pytest` output verifying `-1` return on unreadable `/proc` tree stat and `LC_ALL=C` in `_get_cpu_percent_darwin`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/capture/liveness.py` and pasted `pytest` output verifying `NaN` timestamp fallback, zombie `'Z'` rejection, and invalid `pid` handling across `get_process_start_time`, `get_rss_bytes`, and `get_cpu_percent`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/capture/filesystem.py src/pubrun/capture/hardware.py` and pasted `pytest` output verifying non-UTF-8 subprocess output resilience and `None` config section safety.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted `pytest` and `mypy` runner output across all targeted suites and files showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan. Do not execute until `Status: approved` is set by a human reviewer. Upon execution, commit only scoped paths via `aw commit`, run all validations, and move this plan to `.aw/records/plans/executed/` as the post-gate lifecycle transition.
