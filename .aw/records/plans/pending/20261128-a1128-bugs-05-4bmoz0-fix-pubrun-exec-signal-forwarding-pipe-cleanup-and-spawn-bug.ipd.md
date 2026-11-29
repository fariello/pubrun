# IPD: Fix pubrun exec signal forwarding, pipe cleanup, and spawn bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/exec_wrapper/signals.py, src/pubrun/exec_wrapper/runner.py, src/pubrun/exec_wrapper/identity.py, tests/test_exec_runner.py, tests/test_exec_identity.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1128-bugs
- Order: 5
- Highest E allocated: 05
- Author: Antigravity
- Id: 4bmoz0

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 5 changes.

## Goal

Fix five verified correctness defects in `pubrun exec` (`BUG-31` through `BUG-35`): an indefinite `BufferedReader.close()` hang when a grandchild holds stdout/stderr open, dropped buffered `SIGINT` in interactive TTY mode, premature `proc.poll()` reaping out from under `os.wait4`, orphan `run_dir` leaks on spawn failure, missing `SIGHUP` (`129`) mapping, and Windows `PATHEXT` resolution on path-qualified commands.

```mermaid
flowchart TD
    S["forwarder.install()"] --> SP["forwarder.spawn()"]
    SP -->|OSError / ENOEXEC| CL["Close logs and remove empty run_dir"]
    SP -->|Started| FL["attach_process(): flush buffered signals (from_buffer=True)"]
    FL --> W["wait_child(): os.wait4() collects exit + rusage"]
    W --> T["Join tee threads up to timeout"]
    T -->|Thread exited| C1["Close pipe and log handle"]
    T -->|Thread still alive| C2["Skip blocking pipe.close(); mark console partial"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Signal forwarding, non-reaping guard, and `SIGHUP` status translation

- [ ] E-01 Fix `ExecSignalForwarder` in `src/pubrun/exec_wrapper/signals.py` (`BUG-32`, `BUG-33`, `BUG-35a`), and add regression tests in `tests/test_exec_runner.py`.
  - Depends on: none
  - Expected outcome: `attach_process` forwards buffered `SIGINT` in interactive TTY mode (`from_buffer=True` bypasses the first-SIGINT suppression); `_forward_signal_to_child` checks `proc.returncode is not None` instead of calling `proc.poll()` so `os.wait4` retains `rusage`; and `_translate_status` maps positive `128 + signum` for all `_interrupt_signal_numbers()` (including `SIGHUP` `129`) to `"interrupted"`.
  - Execution state: pending

### Task group 2: Non-blocking pipe teardown with lingering grandchildren

- [ ] E-02 Fix `run_exec` `finally:` pipe and log cleanup in `src/pubrun/exec_wrapper/runner.py` (`BUG-31`), and add a regression test in `tests/test_exec_runner.py`.
  - Depends on: none
  - Expected outcome: When a background grandchild inherits stdout/stderr and `_PipeTeeThread.join(timeout=...)` times out with `tee_thread.is_alive() == True`, `run_exec` does not call blocking `pipe.close()` or race-close the log handle, marks console `capture_state` as `"partial"`, finalizes `manifest.json`, and returns promptly.
  - Execution state: pending

### Task group 3: Clean up orphan `run_dir` when `forwarder.spawn()` fails

- [ ] E-03 Fix `run_exec` in `src/pubrun/exec_wrapper/runner.py` to remove the newly created `run_dir` when `forwarder.spawn()` raises `PermissionError`, `FileNotFoundError`, or `OSError` (`BUG-34`), and add a regression test in `tests/test_exec_runner.py`.
  - Depends on: E-02
  - Expected outcome: When `resolve_executable()` succeeds but `execve()` fails (broken `#!` shebang or `ENOEXEC`), `run_exec` returns 127/126 and leaves zero orphan `pubrun-*` directories under `output_dir`.
  - Execution state: pending

### Task group 4: Windows `PATHEXT` resolution for path-qualified executables

- [ ] E-04 Fix `resolve_executable` in `src/pubrun/exec_wrapper/identity.py` to fall back to `shutil.which(cmd0)` on Windows (`os.name == "nt"`) when `cmd0` includes a path separator and `not os.path.exists(cmd0)` (`BUG-35b`), and add a regression test in `tests/test_exec_identity.py`.
  - Depends on: none
  - Expected outcome: On Windows, path-qualified commands omitting `.exe`/`.cmd`/`.bat` (such as `.\bin\solver`) resolve via `PATHEXT` instead of failing preflight with exit 127.
  - Execution state: pending

### Task group 5: Subsystem validation

- [ ] E-05 Run targeted `pytest` and `mypy` validation on all modified `exec_wrapper` files.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_exec_runner.py tests/test_exec_identity.py tests/test_exec_cli.py tests/test_exec_consumers.py tests/test_exec_foundation.py` and `mypy` pass with zero errors.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pubrun exec` must remain TTY-safe on interactive terminals (`start_new_session=False`) and process-group-safe in batch/HPC runs (`start_new_session=True`), with deterministic POSIX exit-code passthrough (`126`/`127`/`128+sig`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-31 | High | Medium (Functionality) | QA / Reliability | `src/pubrun/exec_wrapper/runner.py` (`run_exec`): `finally:` calls `pipe.close()` (`io.BufferedReader.close()`) after `tee_thread.join` times out, blocking forever on CPython's internal reader lock when a background grandchild holds stdout/stderr open and defeating `_TEE_JOIN_TIMEOUT_SECONDS`. |
| BUG-32 | High | Low (Functionality) | Software Engineer | `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder._on_signal`, `attach_process`, `_forward_signal_to_child`): a `SIGINT` arriving during `spawn()` in interactive TTY mode sets `_sigint_count = 1` and is silently dropped when `attach_process` flushes `_pending_signals`. |
| BUG-33 | High | Low (Functionality) | Software Engineer | `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder._forward_signal_to_child`, `wait_child`): calling `proc.poll()` inside `_on_signal` invokes `os.waitpid(..., WNOHANG)`, reaping an exited child out from under `os.wait4` and discarding `rusage` (`max_rss_bytes`, `cpu_time_seconds`). |
| BUG-34 | High | Low (Functionality) | Data Integrity | `src/pubrun/exec_wrapper/runner.py` (`run_exec`): creates `run_dir` before `forwarder.spawn()`, and on `FileNotFoundError`/`PermissionError`/`OSError` returns 126/127 without removing `run_dir`, leaving a phantom `crashed` directory for `pubrun status`. |
| BUG-35 | Medium | Low (Functionality) | Software Engineer | `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder._translate_status`) & `src/pubrun/exec_wrapper/identity.py` (`resolve_executable`): `_translate_status` hardcodes only `130`/`143` (omitting `SIGHUP` `129`); and `resolve_executable` skips `shutil.which` / `PATHEXT` on Windows when `cmd0` contains a path separator. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/exec_wrapper/signals.py` (Remediation Risk: Low — Functionality):** Add `from_buffer: bool = False` to `_forward_signal_to_child` (passed as `True` by `attach_process`) so buffered TTY `SIGINT` is never suppressed. Replace `proc.poll() is not None` in `_forward_signal_to_child` with `proc.returncode is not None` so signal handlers never reap the child before `os.wait4`. Generalize the positive-exit interrupt check in `_translate_status` to `any(returncode == 128 + s and s in received_sigs for s in interrupt_sigs)`.
2. **`src/pubrun/exec_wrapper/runner.py` (Remediation Risk: Medium — Functionality):** Only close `proc.stdout`/`proc.stderr` and their log file handles in `finally:` when the corresponding tee thread is `None` or `not tee_thread.is_alive()`; when a tee thread times out still alive, record console `capture_state` as `"partial"` with detail noting lingering pipe holders. Track whether this call created `run_dir` and remove it with `shutil.rmtree(run_dir, ignore_errors=True)` in `finally:` (after closing handles) when `proc is None`.
3. **`src/pubrun/exec_wrapper/identity.py` (Remediation Risk: Low — Functionality):** Inside the `_has_path_separator(cmd0)` branch of `resolve_executable`, on `os.name == "nt"` when `not os.path.exists(cmd0)`, attempt `shutil.which(cmd0)` before returning exit 127.

## Deferred / out of scope (with reason)

None in this child IPD.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Regression tests in `tests/test_exec_runner.py` covering buffered TTY `SIGINT` forwarding, non-reaping `_forward_signal_to_child` preserving `wait4` `rusage`, `SIGHUP` `129` -> `"interrupted"`, `bash -c 'echo ok; sleep 15 &'` with `--console basic` completing promptly under a small patched `_TEE_JOIN_TIMEOUT_SECONDS`, and broken-shebang / empty `ENOEXEC` scripts leaving zero orphan `run_dir` folders.
- Regression test in `tests/test_exec_identity.py` verifying Windows `PATHEXT` resolution for path-qualified commands.
- Run `python -m pytest tests/test_exec_runner.py tests/test_exec_identity.py tests/test_exec_cli.py tests/test_exec_consumers.py tests/test_exec_foundation.py` and `mypy`.

## Spec / documentation sync

N/A — fixes internal wrapper correctness bugs without changing CLI flags or manifest schema.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `python -m pytest tests/test_exec_runner.py -v` output showing passing tests for buffered TTY `SIGINT`, non-reaping `_forward_signal_to_child` preserving `wait4` `rusage`, and `SIGHUP` (`129`) -> `"interrupted"`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `python -m pytest tests/test_exec_runner.py -v` output showing the lingering-grandchild `--console basic` test completing promptly with a finalized `manifest.json`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `python -m pytest tests/test_exec_runner.py -v` output showing broken-shebang and `ENOEXEC` spawn failures leaving zero orphan `pubrun-*` directories.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `python -m pytest tests/test_exec_identity.py -v` output showing the Windows path-qualified `PATHEXT` test passing.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste full output of `python -m pytest tests/test_exec_runner.py tests/test_exec_identity.py tests/test_exec_cli.py tests/test_exec_consumers.py tests/test_exec_foundation.py` and `mypy` showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`) is required before executing this plan. Commit only changed paths through `aw commit <plan> -- <paths>`, paste real runner output for every `V-*` item, and transition the plan to `.aw/records/plans/executed/` only after every `E-*` is `performed` and every `V-*` is `pass`.
