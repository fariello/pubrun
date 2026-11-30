# IPD: Fix pubrun exec signal forwarding, pipe cleanup, and spawn bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/exec_wrapper/signals.py, src/pubrun/exec_wrapper/runner.py, tests/test_exec_runner.py, docs/manifest.md
- Item-Dependencies: none
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-bugs
- Order: 5
- Highest E allocated: 08
- Author: Antigravity
- Id: 4bmoz0
- Approval: 2026-11-30, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-201, PR-202, PR-203, PR-204, PR-205, PR-206, PR-207
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010, PR-011, PR-012, PR-013, PR-014
- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 5 changes.

## Goal

Fix five verified correctness defects in `pubrun exec`, the command that runs an arbitrary executable under `pubrun` provenance tracking. The five defects are:

1. `BUG-31`: the wrapper hangs in `BufferedReader.close()` until a background grandchild process closes the inherited stdout or stderr pipe.
2. `BUG-32`: a `SIGINT` (Ctrl+C) that arrives while the child is being spawned in interactive terminal (TTY) mode is dropped.
3. `BUG-33`: signal forwarding reaps an exited child before `os.wait4` can collect its resource usage (`rusage`), so the manifest loses `max_rss_bytes` and `cpu_time_seconds`.
4. `BUG-34`: a spawn failure after the run directory was created leaves an orphan `pubrun-*` directory that `pubrun status` reports as `crashed`.
5. `BUG-35a`: exit code `129` after a received `SIGHUP` is classified as `"failed"` instead of `"interrupted"`.

`BUG-35b` (Windows `PATHEXT` resolution of path-qualified commands) is not fixed here. Plan `mcm1er` (Set `a1128-compat`, E-02) fixes it with a mechanism that works on Python 3.8 through 3.14 (see Deferred).

```mermaid
flowchart TD
    S["forwarder.install()"] --> SP["forwarder.spawn()"]
    SP -->|"FileNotFoundError / PermissionError / OSError (E-03)"| CL["Close log and event handles, delete the files run_exec created, rmdir run_dir, return 127 or 126"]
    SP -->|Started| FL["attach_process(): forward buffered signals, including the first TTY SIGINT (E-06)"]
    FL --> W["wait_child(): os.wait4() collects exit status and rusage; forwarding never reaps (E-01)"]
    W --> TR["_translate_status(): 128+N for a received SIGINT, SIGTERM, or SIGHUP is interrupted (E-07)"]
    TR --> T["Join each tee thread up to _TEE_JOIN_TIMEOUT_SECONDS"]
    T -->|Thread exited| C1["Close pipe and log handle"]
    T -->|"Thread still alive (E-02)"| C2["Do not close the pipe; detach and close, or flush, the log handle; console capture_state partial"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Signal forwarding and status translation in `src/pubrun/exec_wrapper/signals.py`

- [ ] E-01 Make `ExecSignalForwarder._forward_signal_to_child` in `src/pubrun/exec_wrapper/signals.py` non-reaping (`BUG-33`), and update and add tests in `tests/test_exec_runner.py`.
  - Depends on: none
  - Expected outcome:
    - The first check in `_forward_signal_to_child` is `if proc.returncode is not None: return`. The method never calls `proc.poll()`.
    - On POSIX, every `proc.send_signal(...)` call in the method is replaced by `os.kill(proc.pid, signum)` inside `try`/`except (ProcessLookupError, PermissionError, OSError): pass`. This covers the `use_new_session` fallback after `os.killpg` fails, the second-`SIGINT` branch, and the final TTY branch. Reason: CPython 3.9 and later `subprocess.Popen.send_signal` calls `self.poll()` itself (bpo-38630), so keeping `send_signal` still reaps the child. Python 3.8 `send_signal` does not poll, and `os.kill` is equivalent there.
    - The second-`SIGINT` branch checks `proc.returncode is None` instead of `proc.poll() is None`.
    - The Windows branch (`proc.terminate()` for `SIGTERM`/`SIGBREAK`) is unchanged.
    - Residual risk, accepted: an unreaped exited child stays a zombie, which keeps its PID reserved, so `os.kill` before `os.wait4` cannot hit a recycled PID. The only remaining window is between `os.wait4` returning and `wait_child` assigning `proc.returncode`. The `os.killpg` path already has the same window.
    - Existing tests are updated so that they still pass and never signal a real process:
      - In `TestTtySafeSignalForwarding.test_interactive_tty_sigint_and_sigterm_never_call_killpg`, `_AliveProc` gains `returncode = None`. The test monkeypatches `os.kill` with a recorder and asserts on the recorded `(pid, signal)` pairs instead of on `send_signal` calls.
      - `test_buffered_signals_during_spawn_and_status_translation` also monkeypatches `os.kill` with a recorder. Without it, the forwarded `SIGTERM` would be sent to the real PID `99999`. This test runs on every platform. On POSIX it asserts on the `os.kill` recorder. On Windows the forwarder still calls `proc.terminate()`, so the existing `forwarded == [SIGTERM]` assertion stays for that platform.
    - New test (POSIX only, `skipif(sys.platform == "win32")`): a fake process has `pid = 4242`, `returncode = None`, and `poll()` and `send_signal()` that raise `AssertionError`. With recorders on `os.kill` and `os.killpg`, the test asserts:
      - TTY mode, `SIGTERM`: one `os.kill(4242, SIGTERM)` call and no `os.killpg` call.
      - New-session mode with `os.killpg` raising `ProcessLookupError`: the code falls back to `os.kill(4242, SIGTERM)`.
      - `returncode = 0`: neither recorder is called.
    - New test (POSIX only, also `skipif(not hasattr(os, "waitid") or not hasattr(os, "WNOWAIT"))`): `ExecSignalForwarder(interactive_tty=True).spawn([sys.executable, "-c", "x = bytearray(30 * 1024 * 1024)"])` starts a real child. The test waits for the child to exit without reaping it, using `os.waitid(os.P_PID, proc.pid, os.WEXITED | os.WNOWAIT)`. It then calls `fwd._forward_signal_to_child(proc, int(signal.SIGTERM))` and `fwd.wait_child(proc)`. It asserts that `max_rss_bytes` and `cpu_time_seconds` are not `None` and that `exit_code == 0`. Before this fix, a review probe measured `max_rss_bytes is None` for this sequence on Python 3.14.
  - Execution state: pending

- [ ] E-06 Forward a `SIGINT` buffered during `spawn()` in interactive TTY mode in `src/pubrun/exec_wrapper/signals.py` (`BUG-32`), and add a test in `tests/test_exec_runner.py`.
  - Depends on: E-01
  - Expected outcome:
    - `_forward_signal_to_child` gains a keyword-only parameter `from_buffer: bool = False`. `attach_process` passes `from_buffer=True` for each buffered signal. `_on_signal` and `wait_child` keep the default.
    - In the TTY `SIGINT` branch, the first-`SIGINT` suppression becomes `if self._sigint_count <= 1 and not from_buffer: return`. A buffered `SIGINT` is then sent with the same `os.kill` call as E-01.
    - Trade-off, accepted and to be stated in a code comment at the branch: a buffered `SIGINT` was received while `_proc` was `None`. If it arrived before the child called `exec`, the child never received it, and forwarding is the only delivery. If it arrived after `exec` but before `Popen` returned, the terminal already delivered it to the child through the shared foreground process group, and forwarding sends a second `SIGINT`. Both windows are short. A lost Ctrl+C silently ignores the user, which is worse than a rare duplicate. New-session mode is not affected, because the child is not in the terminal's foreground process group.
    - New test (POSIX only, `skipif(sys.platform == "win32")`, because `_forward_signal_to_child` takes the Windows early-return branch and never calls `os.kill` or forwards `SIGINT` on `win32`): `ExecSignalForwarder(interactive_tty=True)` receives `_on_signal(int(signal.SIGINT), None)` before `attach_process`. With an `os.kill` recorder and a fake process (`pid = 4243`, `returncode = None`), `attach_process` produces exactly one `(4243, SIGINT)` call. A following live `_on_signal(SIGINT)` is also forwarded, because `_sigint_count` is then `2`. A separate case shows that a first live `SIGINT` after `attach_process` is still not forwarded.
  - Execution state: pending

- [ ] E-07 Classify a positive `128 + N` exit code as `"interrupted"` for every received interrupt signal in `ExecSignalForwarder._translate_status` in `src/pubrun/exec_wrapper/signals.py` (`BUG-35a`), and add a test in `tests/test_exec_runner.py`.
  - Depends on: none
  - Expected outcome:
    - The positive-exit branch returns `(returncode, "interrupted", None)` when `any(returncode == 128 + s and s in received_sigs for s in interrupt_sigs)`, where `interrupt_sigs` comes from `_interrupt_signal_numbers()` (`SIGINT`, `SIGTERM`, and `SIGHUP` where defined). Remove the now-unused `sigint_num` and `sigterm_num` local variables. If sibling plan `8g5pa9` E-08 has already landed and builds `received_sigs` from `self._seen_signal_numbers`, keep that source intact instead of reverting to `self._signals_received`. Otherwise return `(returncode, "failed", None)` as before.
    - New test (`skipif(not hasattr(signal, "SIGHUP"))`): after `fwd._record_signal(int(signal.SIGHUP))`, `fwd._translate_status(129) == (129, "interrupted", None)`. A fresh forwarder with no received signal returns `(129, "failed", None)`. The existing `143` and `130` assertions in `test_buffered_signals_during_spawn_and_status_translation` still pass unchanged.
  - Execution state: pending

### Task group 2: Non-blocking pipe teardown with lingering grandchildren

- [ ] E-02 Stop `run_exec` in `src/pubrun/exec_wrapper/runner.py` from blocking on `pipe.close()` when a tee thread is still alive (`BUG-31`), and add a regression test in `tests/test_exec_runner.py`.
  - Depends on: none
  - Expected outcome:
    - Background: each `_PipeTeeThread` reads its pipe with `read1()`, which holds the `BufferedReader` lock while it waits for data. When a background grandchild inherits the pipe, the read does not return after the child exits. `tee_thread.join(timeout=_TEE_JOIN_TIMEOUT_SECONDS)` returns with the thread alive. The main thread's `pipe.close()` then waits for that lock until the grandchild closes the pipe. A review probe measured a 3.5 s block with a 4 s background `sleep`, so a long-running daemon blocks the wrapper indefinitely.
    - In the `finally:` block, after the joins, record `stdout_lingering` and `stderr_lingering` as `tee_thread is not None and tee_thread.is_alive()`.
    - For a lingering stream, do not call `pipe.close()` on its pipe. The tee thread closes the pipe itself in its own `finally` when the read ends. Process exit also releases it.
    - For a lingering stream's log handle:
      - If `_PipeTeeThread` exposes a lock-guarded `detach_log_file()` method (plan `561xy8` E-01 adds one), look it up dynamically with `detach = getattr(tee_thread, "detach_log_file", None)` and `if callable(detach):` so `mypy` passes even when `561xy8` has not yet landed, call `detach()` inside `try`/`except Exception: pass`, and then close the handle normally.
      - Otherwise, call `fh.flush()` inside `try`/`except Exception: pass` and do not close the handle. The flush is required: a review probe showed that the buffered lines are lost from `stdout.log` if the handle is neither flushed nor closed. The tee thread is blocked in its read at this point, so it writes to the handle concurrently only if new data arrives during the flush. Accept this narrow race when `detach_log_file()` is not available.
    - A stream whose tee thread exited keeps the current close order: pipe, then log handle.
    - After the `finally:` block, where `console_cs` is built from `out_failed`/`err_failed`, the console state is `{"status": "partial", "detail": ...}` when either stream lingered or a log write failed. The detail is the `"; "`-joined list of the applicable messages, in this order: `"console log write failed during execution"` and `"console capture stopped before a background process closed stdout or stderr"`. With neither condition it stays `{"status": "complete"}`. Setting the flag earlier is not enough, because this block rebuilds `run_rec.console_data` afterwards.
    - New test (POSIX only, `skipif(sys.platform == "win32")`): monkeypatch `runner._TEE_JOIN_TIMEOUT_SECONDS` to `0.5`. Call `run_exec` with `output_dir=str(tmp_path / "runs")`, `console_mode="basic"`, and `probe_version=False` on a child script that spawns a `time.sleep(6)` grandchild (writing the grandchild's PID to a file in `tmp_path`) and runs `print('ok', flush=True)`. Assert that `run_exec` returns `0` in under 3 s (measured with `time.monotonic()`), that `manifest.json` validates against the schema, that `manifest["console"]["capture_state"]` is `{"status": "partial", "detail": "console capture stopped before a background process closed stdout or stderr"}`, and that `stdout.log` contains `ok`. In a `finally:` block, terminate (`SIGKILL`) the recorded grandchild PID if still alive so no background process lingers past the test. Before the fix, the same call takes about 6 s.
  - Execution state: pending

- [ ] E-08 Document the new console `capture_state` detail in `docs/manifest.md`.
  - Depends on: E-02
  - Expected outcome: The paragraph after the `console` table (it lists `"complete"`, `"partial"` with detail `"console log write failed during execution"`, and `"failed"`) also states that `pubrun exec` writes `"partial"` with detail `"console capture stopped before a background process closed stdout or stderr"` when a background process still held the output pipe after the tee join timeout, and that the logs then end where capture stopped. Write no em or en dashes in this user-facing document.
  - Execution state: pending

### Task group 3: Clean up the orphan run directory when `forwarder.spawn()` fails

- [ ] E-03 Remove the run directory that `run_exec` created in `src/pubrun/exec_wrapper/runner.py` when `forwarder.spawn()` raises `PermissionError`, `FileNotFoundError`, or `OSError` (`BUG-34`), and add a regression test in `tests/test_exec_runner.py`.
  - Depends on: E-02
  - Expected outcome:
    - Background: by the time `spawn()` runs, `run_exec` has already created `run_dir`, opened `stdout.log` and `stderr.log` when console capture is on, and opened `events.jsonl` when events are enabled. So `run_dir` is not empty. The lock file and the startup manifest are written only after a successful spawn.
    - Each of the three `except` branches sets a local `spawn_failed = True` before its `return`. The existing error messages and the exit codes (`126` for `PermissionError` and other `OSError`, `127` for `FileNotFoundError`) are unchanged.
    - At the end of the `finally:` block, after the log handles and `run_rec.event_stream` are closed and the lock file removal has run, when `spawn_failed` is true: call `unlink(missing_ok=True)` (available on Python 3.8) on `stdout.log`, `stderr.log`, `events.jsonl`, and `.pubrun.lock` in `run_dir`, then call `run_dir.rmdir()`. Catch `OSError` around each step and log at debug level.
    - Do not use `shutil.rmtree`. A non-recursive `rmdir` fails safely if the directory holds anything this call did not create. The parent `output_dir` is never removed.
    - A `KeyboardInterrupt` or other exception during `spawn()` does not set `spawn_failed`. Its cleanup is outside this plan.
    - New tests, with `output_dir=str(tmp_path / "runs")`, `console_mode="basic"`, and `probe_version=False`:
      - POSIX only (`skipif(sys.platform == "win32")`): an executable file whose content is `#!/nonexistent/interp\n` makes `Popen` raise `FileNotFoundError` (`run_exec` returns `127`), and an empty executable file makes `Popen` raise `OSError` with `errno.ENOEXEC` (`run_exec` returns `126`).
      - All platforms: monkeypatching `subprocess.Popen` to raise `PermissionError` for a resolved executable (such as `[sys.executable, "-c", "pass"]`) exercises the `PermissionError` branch (`run_exec` returns `126`).
      - After each call, no `pubrun-*` directory exists under `tmp_path / "runs"`.
  - Execution state: pending

### Task group 4: Subsystem validation

- [ ] E-05 Run the targeted test and type-check commands for the changed `exec_wrapper` modules.
  - Depends on: E-01, E-02, E-03, E-06, E-07, E-08
  - Expected outcome:
    - `python -m pytest tests/test_exec_runner.py tests/test_exec_identity.py tests/test_exec_cli.py tests/test_exec_consumers.py tests/test_exec_foundation.py tests/test_signals.py -v` exits `0`.
    - `python -m mypy src/pubrun/exec_wrapper/`, `python -m mypy --platform win32 src/pubrun/exec_wrapper/`, and `python -m mypy --platform darwin src/pubrun/exec_wrapper/` each exit `0`, matching CI's three-platform typecheck matrix (`signals.py` has both `win32` and `darwin` branches). All three commands reported no issues at review time.
    - Tests skipped on the executor's platform are reported as skipped, not as passed.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pubrun exec` must remain TTY-safe on interactive terminals (`start_new_session=False`) and process-group-safe in batch and High-Performance Computing (HPC) runs (`start_new_session=True`), with deterministic POSIX exit-code passthrough (`126`/`127`/`128+N`).
- `docs/cli.md` already states that `SIGHUP` makes a run `interrupted` and that `127` is returned "without creating a run directory". E-07 and E-03 bring the code in line with these statements.
- `src/pubrun/status.py` (`RunInfo._classify`) classifies a `pubrun-*` directory with no manifest and no lock as `crashed`. That is why the orphan directory in `BUG-34` is visible to users.
- `src/pubrun/exec_wrapper/runner.py` rebuilds `run_rec.console_data` after the `finally:` block from the tee threads' `log_failed` flags. Any console state set earlier is overwritten there.
- Existing fake-process tests in `tests/test_exec_runner.py` record forwarded signals through `send_signal`. After E-01 they must record through a monkeypatched `os.kill`.
- CI runs `ubuntu-latest`, `windows-latest`, and `macos-latest` on Python 3.8 through 3.14 (`.github/workflows/ci.yml`). Signal and `rusage` behavior varies by platform.
- Cross-plan overlap. Other pending plans also edit these lines. The runner isolates file overlap, but the executor must not apply the same change twice or apply a weaker version:
  - Plan `561xy8` (Set `a1128-memres`, E-02) also replaces `proc.poll()` with `proc.returncode` checks in `_forward_signal_to_child`, but keeps `proc.send_signal`, which still reaps on Python 3.9 and later. Its E-01 adds `_PipeTeeThread.detach_log_file()`.
  - Plan `8g5pa9` (Set `a1128-edge`) deferred the `pipe.close()` hang (`EC-05`) and `proc.poll()` (`EC-06a`) to this plan, while its E-08 edits `ExecSignalForwarder._translate_status` to build `received_sigs` from `self._seen_signal_numbers` so signal truncation does not drop interrupt classification. If `8g5pa9` E-08 has already landed, E-07 must keep `self._seen_signal_numbers`.
  - If a change is already present when this plan executes, verify that it meets this plan's expected outcome (in particular `os.kill` instead of `send_signal`, and preserving `_seen_signal_numbers` in `_translate_status`) and complete only what is missing.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-31 | High | Medium (Functionality) | QA / Reliability | `src/pubrun/exec_wrapper/runner.py` (`run_exec`): `finally:` calls `pipe.close()` (`io.BufferedReader.close()`) after `tee_thread.join` times out. The close waits on the reader lock that the blocked tee thread holds, until a background grandchild that inherited stdout or stderr closes it, which defeats `_TEE_JOIN_TIMEOUT_SECONDS`. |
| BUG-32 | High | Low (Functionality) | Software Engineer | `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder._on_signal`, `attach_process`, `_forward_signal_to_child`): a `SIGINT` arriving during `spawn()` in interactive TTY mode sets `_sigint_count = 1` and is silently dropped when `attach_process` flushes `_pending_signals`. |
| BUG-33 | High | Low (Functionality) | Software Engineer | `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder._forward_signal_to_child`, `wait_child`): `proc.poll()`, and on Python 3.9 and later also `proc.send_signal()`, call `os.waitpid(..., WNOHANG)` inside the signal handler. This reaps an exited child out from under `os.wait4` and discards `rusage` (`max_rss_bytes`, `cpu_time_seconds`). |
| BUG-34 | High | Low (Functionality) | Data Integrity | `src/pubrun/exec_wrapper/runner.py` (`run_exec`): creates `run_dir` before `forwarder.spawn()`, and on `FileNotFoundError`/`PermissionError`/`OSError` returns 127/126 without removing `run_dir`, leaving a phantom `crashed` directory for `pubrun status`. |
| BUG-35 | Medium | Low (Functionality) | Software Engineer | (a) `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder._translate_status`) handles only `130`/`143` and omits `SIGHUP` `129`. (b) `src/pubrun/exec_wrapper/identity.py` (`resolve_executable`) skips `PATHEXT` on Windows when `cmd0` contains a path separator; deferred to `mcm1er`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/exec_wrapper/signals.py` (Remediation Risk: Low, Functionality):**
   - E-01: guard on `proc.returncode`, and signal with `os.kill(proc.pid, signum)` instead of `proc.send_signal`, so a signal handler never reaps the child before `os.wait4`.
   - E-06: add `from_buffer` so `attach_process` forwards a buffered TTY `SIGINT`.
   - E-07: generalize the positive-exit interrupt check in `_translate_status` to every signal in `_interrupt_signal_numbers()`.
2. **`src/pubrun/exec_wrapper/runner.py` (Remediation Risk: Medium, Functionality):**
   - E-02: in `finally:`, skip `pipe.close()` for a still-alive tee thread, flush or detach its log handle, and mark console capture `"partial"` where `console_cs` is built.
   - E-03: on a spawn failure, delete the files `run_exec` created in `run_dir` and remove the directory with a non-recursive `rmdir`, after the handles are closed.
3. **`docs/manifest.md` (Remediation Risk: Low, Usability):** E-08 documents the new `"partial"` detail.

## Deferred / out of scope (with reason)

- `BUG-35b` (Windows `PATHEXT` for path-qualified commands in `resolve_executable`) is removed from this plan. Plan `mcm1er` E-02 implements the same fix with an explicit `PATHEXT` loop. This plan's original `shutil.which(cmd0)` fallback would not work on Python 3.8 through 3.11, where `shutil.which` checks a token with a directory part verbatim and never applies `PATHEXT`.
  - Carrier: mcm1er
- Orchestrator `u658v4`'s Goal, Child IPDs table, Completion criteria, and Deferred section already assign `BUG-35b` to `mcm1er`, but its E-05 outcome still reads "verified tests for `BUG-31` through `BUG-35`". That item should name `BUG-31` through `BUG-35a`.
  - Carrier: u658v4
- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.

## Scope check

- Over-scope: none. `identity.py` and `tests/test_exec_identity.py` left the scope with `BUG-35b`. `tests/test_exec_identity.py` is still run in E-05 as a regression check.
- Under-scope: none. `docs/manifest.md` was added for the new console detail (E-08). The existing fake-process tests that E-01 changes are covered by E-01.
- Boundary: E-02 does not stop or kill the lingering grandchild. It only stops the wrapper from waiting for it. Console output written after the timeout is not captured.

## Required tests / validation

- `tests/test_exec_runner.py` regression tests, one per behavior:
  - E-01: non-reaping forwarding (fake process whose `poll` and `send_signal` raise, and a real child whose `rusage` survives forwarding after exit).
  - E-06: buffered TTY `SIGINT` forwarded exactly once.
  - E-07: `129` after `SIGHUP` is `"interrupted"`.
  - E-02: lingering grandchild returns promptly with `partial` console state and a flushed `stdout.log`.
  - E-03: broken-shebang (`127`), `ENOEXEC` (`126`), and `PermissionError` (`126`) spawn failures leave no `pubrun-*` directory.
- Commands are listed in E-05.
- CI matrix: AGENTS.md requires the full CI matrix for behavior that varies by OS. The executor must not push without an explicit human request. If the human has directed a push, push and wait for green CI before finalizing. Otherwise record in V-05 that the CI matrix has not run.

## Spec / documentation sync

- `docs/manifest.md`: updated by E-08 for the new console `capture_state` detail.
- `docs/cli.md`: no change. It already documents `SIGHUP` as `interrupted` and `127` "without creating a run directory".
- No CLI flag, configuration key, or manifest schema change. `"partial"` is already a valid `capture_state.status` value in `schemas/manifest.schema.json`, and `detail` is a free string.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff src/pubrun/exec_wrapper/signals.py` hunks showing that `_forward_signal_to_child` contains no `proc.poll()` and no `proc.send_signal(` call, and uses `os.kill(proc.pid, ...)` on POSIX. Paste `python -m pytest tests/test_exec_runner.py -v` (or a `-k` filter covering all four tests) output showing the updated `test_interactive_tty_sigint_and_sigterm_never_call_killpg`, the updated `test_buffered_signals_during_spawn_and_status_translation`, the new fake-process test (TTY `os.kill`, new-session fallback, and no call when `returncode = 0`), and the new real-child `rusage` test passing.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `git diff src/pubrun/exec_wrapper/runner.py` hunks for the `finally:` block (including mypy-safe `getattr(tee_thread, "detach_log_file", None)` lookup) and the `console_cs` construction. Paste `python -m pytest tests/test_exec_runner.py -v -k lingering` (or the new test's name) output showing the test passing, and state the elapsed time the test asserted against, the `capture_state` it checked, and confirmation that `manifest.json` validated against the schema and `stdout.log` contained `ok`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `git diff src/pubrun/exec_wrapper/runner.py` hunk showing `spawn_failed` on all three spawn `except` branches, the per-file unlinks, and `run_dir.rmdir()` with no `shutil.rmtree`. Paste `python -m pytest tests/test_exec_runner.py -v` output showing the broken-shebang (`127`), `ENOEXEC` (`126`), and `PermissionError` (`126`) cases passing with no `pubrun-*` directory left, and the existing `test_missing_and_non_executable_commands_return_127_and_126_with_zero_runs` still passing.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the full output and exit code of `python -m pytest tests/test_exec_runner.py tests/test_exec_identity.py tests/test_exec_cli.py tests/test_exec_consumers.py tests/test_exec_foundation.py tests/test_signals.py -v`, `python -m mypy src/pubrun/exec_wrapper/`, `python -m mypy --platform win32 src/pubrun/exec_wrapper/`, and `python -m mypy --platform darwin src/pubrun/exec_wrapper/`. List every skipped test with its skip reason. State whether the CI matrix ran, with the run URL if it did.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Paste the `git diff src/pubrun/exec_wrapper/signals.py` hunks showing the `from_buffer` parameter, `attach_process` passing `from_buffer=True`, the `not from_buffer` condition, and the trade-off comment. Paste `python -m pytest tests/test_exec_runner.py -v -k buffered` output showing the new POSIX-only (`skipif(sys.platform == "win32")`) test passing: exactly one recorded `SIGINT` from `attach_process`, a forwarded second live `SIGINT`, and no forwarding of a first live `SIGINT` after attach.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: Paste the `git diff src/pubrun/exec_wrapper/signals.py` hunk for `_translate_status`. Paste `python -m pytest tests/test_exec_runner.py -v -k translat` (or the new test's name) output showing `(129, "interrupted", None)` after a recorded `SIGHUP`, `(129, "failed", None)` without one, and the existing `130`/`143` assertions passing.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: Paste the `git diff docs/manifest.md` hunk showing the new detail string, which must match the string written by E-02 character for character and contain no em or en dashes.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans. Read the cross-plan overlap note under Project conventions before editing.
2. **Scope fence:** Declared scope is the four paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them, and report platform-skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit 4bmoz0 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 4bmoz0`.
