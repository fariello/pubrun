# IPD: Fix exec liveness, stale remote lock, close-out elapsed, and exec log bugs

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/status.py, src/pubrun/report/crash_diag.py, src/pubrun/reconcile/base.py, src/pubrun/reconcile/engine.py, src/pubrun/reconcile/local.py, src/pubrun/exec_wrapper/runner.py, docs/manifest.md, tests/test_status_bugs.py, tests/test_exec_runner.py, tests/test_reconcile_local.py, tests/test_crash_diag.py, tests/test_timing_consumers.py
- Scope-Exceeded: tests/test_tui_bugs.py (Update two TUI test fixtures to set status.outcome=running so they model active runs rather than relying on BUG-19); tests/test_tui_widgets.py (Update one TUI test fixture to set status.outcome=running so it models an active run rather than relying on BUG-19)
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 5
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: pug9c6

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: pug9c6 verified (set a1130-bugs, attempt 1). [Scope reconciliation - out-of-scope tests/test_tui_bugs.py: Update two TUI test fixtures to set status.outcome=running so they model active runs rather than relying on BUG-19; out-of-scope tests/test_tui_widgets.py: Update one TUI test fixture to set status.outcome=running so it models an active run rather than relying on BUG-19]
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-004
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 4 changes

## Goal

While a run is live, pubrun keeps a `.pubrun.lock` file in its run directory that records the owning process ID (PID), host, start time, and script name. `pubrun status`, `show`, `inspect`, `clean`, the Terminal User Interface (TUI), crash diagnosis, and `pubrun reconcile` all decide whether a run is still alive by passing that PID and script name to `src/pubrun/capture/liveness.py::is_same_process`. When a run looks dead, `pubrun status` closes it out (`src/pubrun/status.py::close_out_crashed_run`): it rewrites `manifest.json` as `crashed` and deletes the lock. `pubrun exec` (`src/pubrun/exec_wrapper/runner.py`) wraps a non-Python command: it writes the lock itself and tees the child's output into `stdout.log` and `stderr.log`. This plan fixes four defects in that machinery, each reproduced at HEAD `2d7c8c3`, and records a fifth that plan `ev5v7m` already fixes:

1. `BUG-18` (High): a live `pubrun exec` run is reported as `crashed`, and `pubrun clean` deletes its logs, when the wrapped command replaces itself with another program (`exec` at the end of a shell script, `nice`, `env`, `timeout`, `srun`, `apptainer exec`). The exec lock stores the child PID as `pid` and the wrapped command's basename as `script`. After the child calls `execve`, its command line no longer names that script, so `is_same_process` returns False, which consumers read as "dead". Measured: with `run_model.sh` ending in `exec sleep 4`, `pubrun clean -s crashed --yes` printed `Deleted 1 run(s).` while the wrapper was alive, and `stdout.log`, `stderr.log`, and `events.jsonl` were gone when the run finished `completed`. With `pubrun exec -- nice -n 1 sleep 8`, `pubrun status` printed `Closed out crashed run ... (process dead)` 2 s into the run. The lock also stores `wrapper_pid`, the `pubrun exec` process, whose command line does contain the script name, but no consumer reads it.
2. `BUG-19` (Medium): a lock left by another host overrides a finalized `manifest.json`. Measured: a run directory with a `completed` manifest and a lock from `other-node.invalid` started 60 s ago gives `RunInfo.status == "running"` and `outcome is None`, and `clean_runs(dry_run=True, force_remote_locks=True)` prints `No runs match the cleanup criteria.` A remote lock with no `started_at_utc` reads `running` forever, even at a 400-day-old mtime. `src/pubrun/status.py::RunInfo._classify` trusts a terminal manifest only when the lock-derived status is `crashed`, and the remote branch of `src/pubrun/status.py::RunInfo._load_from_lock` treats a missing start time as age `0.0`.
3. `BUG-20` (Medium): a crashed run's close-out records an elapsed time of about 0 s. Measured: a run that printed one line per second for 6 s and then called `os._exit(9)` was closed out with `elapsed_seconds: 0.0298` and `elapsed_basis: crashed_estimate`, although `stdout.log` was last written 5.1 s after the start. The existing-manifest branch of `src/pubrun/status.py::close_out_crashed_run` takes `ended_at_utc` from the lock's mtime, and the lock is written once at startup. The wrong value is persisted, and the lock it came from is deleted.
4. `BUG-21` (Low): a Carriage Return + Line Feed (CRLF) pair that straddles an 8 KiB pipe read leaves a stray `\r` in `stdout.log` or `stderr.log`. Measured: a child writing `b"x"*8191 + b"\r\n" + b"y\n"` produced a log ending `b'xxxxxx\r\ny\n'`; with 100 `x` bytes the CRLF was normalized. `src/pubrun/exec_wrapper/runner.py::_PipeTeeThread._process_decoded_text` normalizes each decoded chunk independently.
5. `BUG-22` (Low, carried by `ev5v7m`, not changed here): the exec lock omits `run_label`. Measured mid-run with `pubrun exec --label nightly-ingest -- sleep 3`: `.pubrun.lock` has no `run_label` key, while the Python tracker's lock has `run_label: nightly-ingest`. `src/pubrun/exec_wrapper/runner.py::_write_exec_lock_file` copies `group_id` and `parent_run_id` but not `run_label`, so a crash close-out from the lock loses the label too. Pending plan `ev5v7m` (Set `uu8jmp`, E-03) adds exactly this line, so this plan does not repeat it.

```mermaid
flowchart TD
    L[".pubrun.lock: pid (child), wrapper_pid, script"] --> A{"E-01: child OR wrapper is the same process?"}
    A -->|"yes"| R["running: status, clean, crash diagnosis, reconcile leave it alone"]
    A -->|"no"| D["crashed: close_out_crashed_run"]
    M["manifest.json outcome"] --> T{"E-02: terminal outcome?"}
    T -->|"yes, whatever the lock host"| F["finalized status from manifest"]
    T -->|"no"| L
    D --> E["E-03: ended_at_utc = latest artifact mtime, else null"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test rule for every E-item: tests build run directories on disk and call `RunInfo`, `clean_runs`, `close_out_crashed_run`, `is_crash_diagnostic_applicable`, `reconcile_runs`, or `run_exec`, or start `python -m pubrun exec` in a subprocess, and assert on status, return values, and files. Liveness is faked only through the existing seams (`pubrun.status.is_same_process`, `pubrun.capture.liveness.is_same_process`, and the `is_same_process_fn` argument of `LocalReconciliationAdapter`). No test may read production source. Each test below states the value HEAD produces, so it must fail before the fix.

### Task group 1: Liveness and classification (`BUG-18`, `BUG-19`)

- [x] E-01 Treat an exec run as alive when either the child PID or the lock's `wrapper_pid` is the same process, in `src/pubrun/status.py`, `src/pubrun/report/crash_diag.py`, and `src/pubrun/reconcile/` (`BUG-18`), with tests in `tests/test_status_bugs.py`, `tests/test_exec_runner.py`, `tests/test_crash_diag.py`, and `tests/test_reconcile_local.py`.
  - Depends on: none
  - Change 1 (`src/pubrun/status.py`): add `_lock_owner_alive(pid, started_at_utc, script, lock)` that returns True when `is_same_process(pid, started_at_utc, expected_script=script)` is True, or when `lock.get("exec_wrapper") is True`, `_as_int(lock.get("wrapper_pid"))` is a positive non-`bool` integer other than `pid` (rejecting `bool`, since `True == 1` would probe PID 1), and `is_same_process(wrapper_pid, started_at_utc, expected_script=script)` is True. Check the child first, so a live child costs one call as it does today. Call the module-level name `is_same_process`, which existing tests patch as `pubrun.status.is_same_process`.
  - Change 2 (`src/pubrun/status.py`): use `_lock_owner_alive` at the four lock-based call sites: the local branch of `RunInfo._load_from_lock`, `can_safely_auto_close_crashed_run`, the Time-of-Check to Time-of-Use (TOCTOU) re-check at the top of `close_out_crashed_run`, and `_inspect_run_lock`. The manifest-only branch of `_load_from_manifest` is unchanged (see Deferred).
  - Change 3 (`src/pubrun/report/crash_diag.py::_evaluate_applicability`): update BOTH the `manifest is None` lock branch AND the `outcome == "running"` startup-manifest branch (since `pubrun exec` writes both `.pubrun.lock` and a startup `manifest.json` with `status.outcome == "running"`). In the `outcome == "running"` branch, fall back from `invocation.script.basename` to `invocation.executable.basename` and then `lock_data.get("script")` (when `isinstance(lock_data, dict)`) for `expected_script`. In both branches, when the child check does not return True and `isinstance(lock_data, dict)` with `lock_data.get("exec_wrapper") is True` and `_as_int(lock_data.get("wrapper_pid"))` is a positive non-`bool` integer other than `pid`, call `_check_local_process_alive` again with the wrapper PID (using `expected_script` or `lock_data.get("script")`); the run is alive (crash diagnosis not applicable) if either call returns True.
  - Change 4 (`src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/engine.py`, `src/pubrun/reconcile/local.py`): add `wrapper_pid: Optional[int] = None` to `ReconciliationCandidate`; set it in `candidate_from_run_dir` from `_as_optional_int(lock_data.get("wrapper_pid"))` when `lock_data.get("exec_wrapper") is True` (accepting only positive ints); in `LocalReconciliationAdapter.reconcile_batch`, when the child PID is dead or not the same process and `wrapper_pid = _valid_pid(candidate.wrapper_pid)` is not None and `wrapper_pid != pid`, apply the same `is_pid_alive_fn` and `is_same_process_fn` checks to the wrapper and emit the existing non-terminal `running` / `process_alive` observation if it passes. Keep `evidence.pid` as the child PID.
  - Tests to add:
    - `tests/test_exec_runner.py` (Portable Operating System Interface (POSIX) only, `skipif(os.name == "nt")`), parametrized over a script `run_model.sh` containing `echo $$ > <ready>` then `exec sleep 5`, and over `nice -n 1 sleep 5`: start `python -m pubrun exec --dir <runs> -- <cmd>` with `subprocess.Popen`, `PUBRUN_AUTO_START=false`, and `PYTHONPATH` set to `src`, as `tests/test_cli_negative_paths.py` does, inside a `try/finally` block that terminates and waits on the subprocess on any failure. Poll with a bounded deadline (10 s) for `.pubrun.lock` (and for `<ready>` in the `run_model.sh` case) plus a short settle pause for the `exec` hop; then assert `RunInfo(run_dir).status == STATUS_RUNNING`, `clean_runs(output_dir=<runs>, status_filter="crashed", yes=True) == 0`, and `.pubrun.lock` still exists. Wait for the process to exit (`proc.wait(timeout=15)`) and assert `stdout.log` exists and the manifest outcome is `completed`. HEAD: status `crashed`, `clean_runs` returns `1`, and the run directory is gone.
    - `tests/test_status_bugs.py`: with `pubrun.status.get_hostname` patched to `"local-host"` and `pubrun.status.is_same_process` patched to `lambda pid, *a, **kw: pid == 8887`, a lock `{"pid": 8888, "wrapper_pid": 8887, "exec_wrapper": True, "hostname": "local-host", "script": "run_model.sh", ...}` gives `RunInfo(...).status == STATUS_RUNNING`, `can_safely_auto_close_crashed_run(run_dir, lock) is False`, and `close_out_crashed_run(run_dir, lock)` leaves the lock in place and writes no manifest. HEAD: `crashed`, `True`, and the lock deleted. Also verify two negative guards: a lock without `exec_wrapper: True` stays `crashed`, and a lock with `"wrapper_pid": True` (bool) does not probe PID 1 and stays `crashed`.
    - `tests/test_crash_diag.py`: with `pubrun.capture.liveness.get_hostname` patched to `"node01"` and `pubrun.capture.liveness.is_same_process` patched to return `pid == 8887`, assert both `is_crash_diagnostic_applicable(None, lock_data={"pid": 8888, "wrapper_pid": 8887, "exec_wrapper": True, "hostname": "node01", "started_at_utc": ..., "script": "run_model.sh"}) is False` AND `is_crash_diagnostic_applicable(running_exec_manifest, lock_data=...) is False` (where `running_exec_manifest` has `status.outcome == "running"`, `process.pid == 8888`, `invocation.script == {}`, `invocation.executable.basename == "run_model.sh"`). HEAD: `True` for both.
    - `tests/test_reconcile_local.py`: a lock with `pid: 8888`, `wrapper_pid: 8887`, and `exec_wrapper: True`, reconciled through `reconcile_runs` with `_make_adapter(tmp_path, alive=True, is_same_process_fn=lambda pid, st, expected_script=None: pid == 8887)`, gives `summary.still_running == 1`, `summary.reconciled == 0`, and no `reconciliation.json`. HEAD (measured): `still_running == 0`, `reconciled == 1`, and a sidecar written.
  - Expected outcome: the new tests pass, and existing live exec lock/RunInfo tracking, single-liveness-call lock enrichment, crash closeout exec/parent_run_id preservation, and live matching-process reconciliation behaviors (currently covered by tests such as `test_live_lock_file_and_run_info_while_child_running`, `test_run_info_from_lock_and_enrich_from_manifest`, `test_close_out_crashed_run_preserves_exec_and_parent_run_id`, and `test_live_matching_process_emits_non_terminal_and_writes_no_sidecar`) continue to pass.
  - Execution state: performed

- [x] E-02 Trust a terminal manifest over any lock, and age a remote lock with no start time by its mtime, in `src/pubrun/status.py::RunInfo` (`BUG-19`), with tests in `tests/test_status_bugs.py`.
  - Depends on: E-01
  - Change 1 (`src/pubrun/status.py::RunInfo._classify`): when both the lock and the manifest exist, read the manifest's `status.outcome` before trusting the lock. If it is `completed`, `failed`, `interrupted`, or `ghost`, call `_load_from_manifest` and skip the lock-derived status, whatever the lock's host or liveness; otherwise keep today's `_load_from_lock` then `_enrich_from_manifest` order. A manifest that cannot be read or parsed falls back to today's behavior.
  - Change 2 (`src/pubrun/status.py::RunInfo._load_from_lock`, remote branch): when `started_at_utc` is None, compute the age from `lock_path.stat().st_mtime` (an `OSError` keeps the current `0.0`), so a 48-hour-old remote lock without a start time reads `crashed`.
  - Tests to add (`tests/test_status_bugs.py`):
    - A run directory with a lock `{"hostname": "other-node.invalid", "started_at_utc": now - 60, ...}` and a manifest with `status.outcome: "completed"` and `signals.exit_code: 0` gives `status == STATUS_COMPLETED`, `outcome == "completed"`, and `exit_code == 0`, and `clean_runs(output_dir=..., dry_run=True, force_remote_locks=True)` prints `1 run(s) eligible for removal.` HEAD (measured): `running`, `None`, `None`, and `No runs match the cleanup criteria.`
    - A remote lock with no `started_at_utc`, no manifest, and an mtime 400 days old (`os.utime`) gives `status == STATUS_CRASHED`. HEAD (measured): `running`.
    - The same finalized manifest beside a reconciliation sidecar with `status: "failed"` keeps `status == STATUS_COMPLETED` and `reconciled is False`. HEAD: `failed` and `reconciled is True`.
  - Expected outcome: the new tests pass, and existing remote-lock age classification, remote-lock `clean_runs` exclusion/override, and finalized-manifest preservation over lingering locks (currently covered by tests such as `tests/test_status.py::test_scan_remote_crashed_run_by_age`, `test_clean_runs_remote_locks_excluded_by_default_and_overridden_with_force`, and `test_finalized_manifest_preserved_when_stale_lock_lingers`) continue to pass.
  - Execution state: performed

### Task group 2: Close-out timing and exec logs (`BUG-20`, `BUG-21`)

- [x] E-03 Estimate a crashed run's end time from the latest run-artifact mtime in `src/pubrun/status.py::close_out_crashed_run`, and update `docs/manifest.md` (`BUG-20`), with tests in `tests/test_status_bugs.py` and `tests/test_timing_consumers.py`.
  - Depends on: E-02
  - Change 1 (`src/pubrun/status.py::close_out_crashed_run`): in the existing-manifest branch, before rewriting `manifest.json`, inspect `events.jsonl`, `stdout.log`, `stderr.log`, `console.log`, `manifest.json`, and `.pubrun.lock` in the run directory using `os.lstat` (accepting only regular non-symlink files via `stat.S_ISREG(st.st_mode)` with finite `st.st_mtime`) and take the largest `st_mtime`. When `started_at_val` is known and that maximum mtime is strictly greater than `started_at_val`, persist it as `ended_at_utc` with `elapsed_seconds = ended_at - started_at_val`, `duration_clock = "wall_clock_estimated"`, and `elapsed_basis = "crashed_estimate"`. Otherwise (no valid artifact, none modified after `started_at_val`, or `started_at_val` unknown) explicitly set `ended_at_utc`, `elapsed_seconds`, `duration_clock`, and `elapsed_basis` to `None` (at HEAD, `timing["ended_at_utc"]` is set before the `started_at_val` branch, so move that assignment inside the branches; in the unknown-start `else` branch, keep a numeric `fallback_start` from `lock_path`/`run_dir` mtime or `time.time()` so `timing.started_at_utc` remains schema-valid). The lock-only fallback branch is unchanged.
  - Change 2 (`docs/manifest.md`, "Legacy and estimated timing" paragraph): replace "it sets `ended_at_utc` from the lock file's modification time, estimates `elapsed_seconds` by wall-clock subtraction (clamped to be nonnegative)" with text stating that it sets `ended_at_utc` from the latest modification time of the run's log, event, manifest, and lock files, estimates `elapsed_seconds` by wall-clock subtraction, and leaves both null when no file was modified after the start. No em or en dashes.
  - Tests to add:
    - `tests/test_status_bugs.py`: a run directory with a startup manifest (`status.outcome: "running"`, `timing.started_at_utc: T` where `T = 1_700_000_000.0`), a lock, and `stdout.log` and `events.jsonl`; `os.utime` sets the lock and manifest to `T` and the two artifacts to `T + 600`. After `close_out_crashed_run(run_dir, lock)`, `timing.ended_at_utc == pytest.approx(T + 600)`, `timing.elapsed_seconds == pytest.approx(600.0)`, and `elapsed_basis == "crashed_estimate"`. HEAD: `ended_at_utc == T` and `elapsed_seconds == 0.0`.
    - `tests/test_timing_consumers.py`: update `test_crashed_closeout_backward_mtime_clamps_and_preserves_workload_none`, which pins the defect. Set the manifest mtime as well as the lock mtime to `1500.0` (before the start, `2000.0`), and assert `ended_at_utc is None`, `elapsed_seconds is None`, `duration_clock is None`, `elapsed_basis is None`, `workload_seconds is None`, `interval_scope == "tracked_interval"`, and `RunInfo(run_dir).elapsed is None`. Today it asserts `ended_at_utc == 1500.0` and `elapsed_seconds == 0.0`. Rename it `test_crashed_closeout_no_artifact_after_start_leaves_timing_unknown`.
  - Expected outcome: the new and updated tests pass, and existing crashed-closeout unknown-start degradation, lock-only fallback timing, and unknown crashed elapsed-time behaviors (currently covered by tests such as `test_crashed_closeout_missing_or_corrupt_started_at_degrades_to_none`, `test_crashed_closeout_lock_only_fallback_sets_timing_fields`, and `tests/test_status.py::test_crashed_run_elapsed_time_unknown`) continue to pass.
  - Execution state: performed

- [x] E-04 Carry a trailing `\r` across reads in `src/pubrun/exec_wrapper/runner.py::_PipeTeeThread` (`BUG-21`), with tests in `tests/test_exec_runner.py`.
  - Depends on: E-01
  - Change (`src/pubrun/exec_wrapper/runner.py::_PipeTeeThread`): add `self._pending_cr: str = ""` in `__init__`. In `_process_decoded_text`, after the existing `if not text: return`, prepend `self._pending_cr` to `text` and clear `self._pending_cr = ""`; if `text.endswith("\r")`, store `self._pending_cr = "\r"`, strip that trailing character (`text = text[:-1]`), and return early if `not text` (handles a lone `"\r"` chunk before `"\n"`). In `run()`, after the final decoder flush and before the trailing `_line_buffer` emit, if `self._pending_cr`, append `self._pending_cr` to `self._line_buffer` and clear `self._pending_cr = ""`, so a lone `\r` at end of stream is logged exactly as HEAD logs it.
  - Tests to add (`tests/test_exec_runner.py`):
    - A fake pipe whose `read1` returns `b"a" * 10 + b"\r"`, then `b"\nb\n"`, then `b""`, with a no-op `close`, fed to `exec_runner._PipeTeeThread(pipe, sink, log_fh, timestamped=False, name="t")` and driven by calling `tee.run()` on the test thread. The log, opened with `newline="\n"` so Windows does not translate line ends, reads `"a" * 10 + "\nb\n"`, and `tee.lines_captured == 2`. HEAD: `"a" * 10 + "\r\nb\n"`.
    - Also cover a lone `b"\r"` chunk followed by `b"\n"` (normalizes cleanly to `"\n"` with `lines_captured == 1`) and the end-of-stream guard (`b"x\r"` then `b""` logs `"x\r\n"`, matching HEAD).
  - Expected outcome: the new tests pass, and the existing `_PipeTeeThread` log-detach behavior continues to pass.
  - Execution state: performed

### Task group 3: Child validation

- [x] E-05 Run the affected test files, full `mypy` type-check commands (matching `.github/workflows/ci.yml` `typecheck`), and a zero-em/en-dash check on added lines of `docs/manifest.md`.
  - Depends on: E-01, E-02, E-03, E-04
  - Commands: `python -m pytest tests/test_status_bugs.py tests/test_status.py tests/test_exec_runner.py tests/test_exec_consumers.py tests/test_crash_diag.py tests/test_reconcile_local.py tests/test_reconcile_core.py tests/test_timing_consumers.py tests/test_liveness.py -v --no-cov -p randomly`, then `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`, plus `python -c "import subprocess, sys; diff = subprocess.check_output(['git', 'diff', '-U0', '--', 'docs/manifest.md'], text=True); bad = [l for l in diff.splitlines() if l.startswith('+') and not l.startswith('+++') and ('\u2014' in l or '\u2013' in l)]; assert not bad, bad; print('OK: zero em/en dashes in docs/manifest.md diff')"`.
  - Expected outcome: every command exits `0` with zero failures, `Success: no issues found in <N> source files` (re-derived at execution time), and zero em/en dashes in added lines of `docs/manifest.md`. Post-push note (`AGENTS.md#Matrix-validation discipline`): cross-platform liveness, lock-mtime, and CRLF pipe-tee behavior must also be validated on the full 3-OS x Python 3.8 to 3.14 Continuous Integration (CI) matrix after push.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems, and `.github/workflows/ci.yml` (`typecheck`) runs `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`. Targeted commands here add `--no-cov -p randomly`.
- `tests/conftest.py` imports `pubrun.noauto`. A test that needs a real `pubrun exec` wrapper process with its own command line must start it in a subprocess; an in-process `run_exec` makes the pytest process the wrapper, which is why E-01 keeps the child check and adds the wrapper check rather than replacing it.
- Existing tests fake liveness by patching `pubrun.status.is_same_process`, `pubrun.capture.liveness.is_same_process`, or the `is_same_process_fn` adapter argument; new helpers must keep calling those names.
- `src/pubrun/report/crash_diag.py` and `tests/test_crash_diag.py` are also edited by sibling `d8nsud` (Order 07, `_eval_signal_abort` and `_eval_timeout`); this plan touches only `_evaluate_applicability`.
- Cite code by `path::Symbol` (or by a quoted content string), with a line number only appended to an anchor as a hint and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-18 | High | Medium (Functionality) | Software Engineer | `src/pubrun/exec_wrapper/runner.py::_write_exec_lock_file` with `src/pubrun/status.py`, `src/pubrun/report/crash_diag.py`, and `src/pubrun/reconcile/local.py` liveness checks: an `exec` hop in the wrapped command makes a live run look crashed, and `clean` deletes its logs. Reproduced at HEAD. |
| BUG-19 | Medium | Low (Functionality) | Quality Assurance (QA) Engineer | `src/pubrun/status.py::RunInfo._classify`, `src/pubrun/status.py::RunInfo._load_from_lock`: a remote lock hides a finalized manifest, and a remote lock without a start time reads `running` forever. Reproduced at HEAD. |
| BUG-20 | Medium | Low-Medium (Persisted data) | Data Integrity | `src/pubrun/status.py::close_out_crashed_run`: the crash close-out persists an end time equal to the startup lock mtime, so elapsed is about 0 s. Reproduced at HEAD. |
| BUG-21 | Low | Low (Functionality) | QA Engineer | `src/pubrun/exec_wrapper/runner.py::_PipeTeeThread._process_decoded_text`: a CRLF split across reads leaves `\r` in the log. Reproduced at HEAD. |
| BUG-22 | Low | Low (Functionality) | Software Engineer | `src/pubrun/exec_wrapper/runner.py::_write_exec_lock_file`: the exec lock omits `run_label`. Reproduced at HEAD. Carried by `ev5v7m` (E-03); not changed here. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/status.py`, `src/pubrun/report/crash_diag.py`, `src/pubrun/reconcile/` (E-01, Remediation Risk: Medium, Functionality):** an exec run is alive if its child or its non-`bool` positive `wrapper_pid` is the same process across status, clean, both lock and startup-manifest branches of crash diagnosis, and local reconciliation.
2. **`src/pubrun/status.py` (E-02, Remediation Risk: Low, Functionality):** a terminal manifest wins over any lock; a remote lock without a start time ages by mtime.
3. **`src/pubrun/status.py`, `docs/manifest.md` (E-03, Remediation Risk: Low-Medium, Persisted data):** the crash close-out end time comes from the latest regular-file artifact mtime after start, or is explicitly null when unknown or no artifact post-dates start.
4. **`src/pubrun/exec_wrapper/runner.py` (E-04, Remediation Risk: Low, Functionality):** a split CRLF (including a lone `\r` chunk) is normalized without altering end-of-stream `\r`.

## Deferred / out of scope (with reason)

- `BUG-22`: writing `run_label` into the exec lock (`src/pubrun/exec_wrapper/runner.py::_write_exec_lock_file`).
  - Carrier: ev5v7m
  - Carrier-Evidence: .aw/records/plans/pending/20261130-uu8jmp-01-ev5v7m-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md
- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- The manifest-only liveness branch of `src/pubrun/status.py::RunInfo._load_from_manifest` (a `running` manifest with no lock) still checks only `process.pid`.
  - Carrier-Declined: no reproduction; `pubrun exec` writes the lock before the startup manifest and removes it only at finalization, so a live exec run always has a lock.
- Default `pubrun clean` (without `--force-remote-locks`) still skips a finalized run whose stale lock names another host.
  - Carrier-Declined: that skip is the documented remote-lock rule in `docs/cli.md` and `docs/functional_spec.md`; E-02 makes the run eligible with `--force-remote-locks` or a matching `high`-confidence sidecar, as those documents state.

## Scope check

- Over-scope: none. `src/pubrun/reconcile/base.py` and `src/pubrun/reconcile/engine.py` change only to carry `wrapper_pid` to the local adapter.
- Under-scope: none. `tests/test_status.py`, `tests/test_exec_consumers.py`, `tests/test_reconcile_core.py`, and `tests/test_liveness.py` are run by E-05 but not edited.

## Required tests / validation

- `tests/test_exec_runner.py`: the E-01 subprocess test and the E-04 tee tests.
- `tests/test_status_bugs.py`: the E-01, E-02, and E-03 tests.
- `tests/test_crash_diag.py` and `tests/test_reconcile_local.py`: the E-01 tests.
- `tests/test_timing_consumers.py`: the E-03 updated test.
- E-05: the nine-file `pytest` run, `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`, and the zero-em/en-dash check on added lines of `docs/manifest.md` (plus post-push 3-OS x Python 3.8 to 3.14 CI matrix verification per `AGENTS.md#Matrix-validation discipline`).

## Spec / documentation sync

- `docs/manifest.md`, "Legacy and estimated timing" paragraph: E-03 replaces the lock-mtime sentence. `docs/architecture.md` (Duration Format) says only that the close-out estimates from wall-clock values, which stays true.
- No `.spec.md`, schema, Command-Line Interface (CLI) option, or config key changes. `schemas/manifest.schema.json` already allows `null` for `ended_at_utc`, `elapsed_seconds`, `duration_clock`, and `elapsed_basis`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `git diff` hunks for `_lock_owner_alive` and its four call sites in `src/pubrun/status.py`, both lock and `outcome == "running"` branches of `_evaluate_applicability` in `src/pubrun/report/crash_diag.py`, and the `wrapper_pid` hunks in `src/pubrun/reconcile/`. Paste `pytest` output with exit code `0`, confirming at execution time that both parametrized cases of the `python -m pubrun exec` subprocess test (the observation is produced by `src/pubrun/exec_wrapper/runner.py::run_exec` through `src/pubrun/__main__.py::_run_exec`, which E-01's test starts), the status (including non-`exec_wrapper` and `bool` `wrapper_pid` guards), crash-diagnosis (both `manifest is None` and `outcome == "running"` startup-manifest cases), and reconcile tests pass alongside existing live exec lock/RunInfo, single-call lock enrichment, crash closeout exec/parent_run_id, and live matching-process reconciliation behaviors (non-binding pointers in E-01).
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/status.py b/src/pubrun/status.py
    @@ -254,6 +255,22 @@ def _as_int(value: Any) -> Optional[int]:

    +def _lock_owner_alive(
    +    pid: int,
    +    started_at_utc: float,
    +    script: Optional[str],
    +    lock: Dict[str, Any],
    +) -> bool:
    +    """Return True if the lock's PID or (for exec wrappers) wrapper_pid is the same process."""
    +    if is_same_process(pid, started_at_utc, expected_script=script):
    +        return True
    +    if lock.get("exec_wrapper") is True:
    +        wrapper_pid = _as_int(lock.get("wrapper_pid"))
    +        if wrapper_pid is not None and wrapper_pid > 0 and wrapper_pid != pid:
    +            return is_same_process(wrapper_pid, started_at_utc, expected_script=script)
    +    return False
    @@ -1007,7 +1031,7 @@ class RunInfo:
    -                if is_same_process(self.pid, self.started_at_utc, expected_script=expected_script):
    +                if _lock_owner_alive(self.pid, self.started_at_utc, expected_script, data):
    @@ -1268,10 +1292,11 @@ def can_safely_auto_close_crashed_run(
    -    return not is_same_process(
    +    return not _lock_owner_alive(
             pid,
             started_at,
    -        expected_script=script if isinstance(script, str) else None,
    +        script if isinstance(script, str) else None,
    +        disk_lock,
         )
    @@ -1300,10 +1325,11 @@ def close_out_crashed_run(run_dir: Path, lock_data: Optional[Dict[str, Any]]) ->
    -                    and is_same_process(
    +                    and _lock_owner_alive(
                             l_pid,
                             l_start,
    -                        expected_script=l_script if isinstance(l_script, str) else None,
    +                        l_script if isinstance(l_script, str) else None,
    +                        disk_lock,
                         )
    @@ -3117,10 +3164,11 @@ def _inspect_run_lock(run_dir: Path) -> Tuple[str, Optional[str]]:
    -    if is_same_process(
    +    if _lock_owner_alive(
             pid,
             started_at,
    -        expected_script=script if isinstance(script, str) else None,
    +        script if isinstance(script, str) else None,
    +        disk_lock,
         ):
    diff --git a/src/pubrun/report/crash_diag.py b/src/pubrun/report/crash_diag.py
    @@ -608,6 +608,14 @@ def _evaluate_applicability(
                 alive = _check_local_process_alive(
                     pid, hostname, started_at, expected_script
                 )
    +            if alive is not True and lock_data.get("exec_wrapper") is True:
    +                wrapper_pid = _as_int(lock_data.get("wrapper_pid"))
    +                if wrapper_pid is not None and wrapper_pid > 0 and wrapper_pid != pid:
    +                    wrapper_alive = _check_local_process_alive(
    +                        wrapper_pid, hostname, started_at, expected_script
    +                    )
    +                    if wrapper_alive is True:
    +                        alive = True
    @@ -630,19 +638,46 @@ def _evaluate_applicability(
             script_sec = _as_dict(inv_sec.get("script"))
    +        exec_sec = _as_dict(inv_sec.get("executable"))
             raw_script = script_sec.get("basename")
    +        if not (isinstance(raw_script, str) and raw_script.strip()):
    +            raw_script = exec_sec.get("basename")
    +        lock_script: Optional[str] = None
    +        if isinstance(lock_data, dict):
    +            raw_lock_script = lock_data.get("script")
    +            if isinstance(raw_lock_script, str) and raw_lock_script.strip():
    +                lock_script = raw_lock_script.strip()
             expected_script = (
                 raw_script.strip()
                 if isinstance(raw_script, str) and raw_script.strip()
    -            else None
    +            else lock_script
             )
             alive = _check_local_process_alive(
                 pid, hostname, started_at, expected_script
             )
    +        if (
    +            alive is not True
    +            and isinstance(lock_data, dict)
    +            and lock_data.get("exec_wrapper") is True
    +        ):
    +            wrapper_pid = _as_int(lock_data.get("wrapper_pid"))
    +            if wrapper_pid is not None and wrapper_pid > 0 and wrapper_pid != pid:
    +                wrapper_host = hostname or _unwrap_hostname(lock_data.get("hostname"))
    +                wrapper_start = (
    +                    started_at
    +                    if started_at is not None
    +                    else _as_finite_float(lock_data.get("started_at_utc"))
    +                )
    +                wrapper_script = expected_script or lock_script
    +                wrapper_alive = _check_local_process_alive(
    +                    wrapper_pid, wrapper_host, wrapper_start, wrapper_script
    +                )
    +                if wrapper_alive is True:
    +                    alive = True
    diff --git a/src/pubrun/reconcile/base.py b/src/pubrun/reconcile/base.py
    @@ -47,6 +47,7 @@ class ReconciliationCandidate:
         scheduler: Optional[Dict[str, Any]] = None
    +    wrapper_pid: Optional[int] = None
    diff --git a/src/pubrun/reconcile/engine.py b/src/pubrun/reconcile/engine.py
    @@ -311,8 +311,13 @@ def candidate_from_run_dir(
         pid: Optional[int] = None
    +    wrapper_pid: Optional[int] = None
         if isinstance(lock_data, dict):
             pid = _as_optional_int(lock_data.get("pid"))
    +        if lock_data.get("exec_wrapper") is True:
    +            raw_wrapper_pid = _as_optional_int(lock_data.get("wrapper_pid"))
    +            if raw_wrapper_pid is not None and raw_wrapper_pid > 0:
    +                wrapper_pid = raw_wrapper_pid
    @@ -367,6 +372,7 @@ def candidate_from_run_dir(
             scheduler=scheduler,
    +        wrapper_pid=wrapper_pid,
         )
    diff --git a/src/pubrun/reconcile/local.py b/src/pubrun/reconcile/local.py
    @@ -413,7 +413,25 @@ class LocalReconciliationAdapter:
    -            if pid_alive and same_process:
    +            wrapper_alive_and_same = False
    +            if not (pid_alive and same_process):
    +                wrapper_pid = _valid_pid(candidate.wrapper_pid)
    +                if wrapper_pid is not None and wrapper_pid != pid:
    +                    wrapper_pid_alive = bool(self._is_pid_alive_fn(wrapper_pid))
    +                    if wrapper_pid_alive:
    +                        if cand_started is not None:
    +                            wrapper_same = bool(
    +                                self._is_same_process_fn(
    +                                    wrapper_pid,
    +                                    cand_started,
    +                                    expected_script=candidate.raw_script,
    +                                )
    +                            )
    +                        else:
    +                            wrapper_same = True
    +                        wrapper_alive_and_same = wrapper_same
    +
    +            if (pid_alive and same_process) or wrapper_alive_and_same:
    ```
    Pytest output (exit code `0`, `--randomly-seed=1595628188`):
    ```text
    tests/test_exec_consumers.py::TestStatusExecSupport::test_close_out_crashed_run_preserves_exec_and_parent_run_id PASSED [  0%]
    tests/test_exec_consumers.py::TestStatusExecSupport::test_run_info_from_lock_and_enrich_from_manifest PASSED [  1%]
    tests/test_exec_runner.py::TestExecWrapperLivenessAcrossExecHop::test_live_exec_run_survives_child_exec_hop[nice_exec] PASSED [ 19%]
    tests/test_exec_runner.py::TestExecWrapperLivenessAcrossExecHop::test_live_exec_run_survives_child_exec_hop[shell_exec] PASSED [ 19%]
    tests/test_exec_runner.py::TestRunExecEndToEnd::test_live_lock_file_and_run_info_while_child_running PASSED [ 20%]
    tests/test_crash_diag.py::TestPrintReportCrashBanner::test_exec_wrapper_alive_via_wrapper_pid_not_applicable PASSED [ 71%]
    tests/test_status_bugs.py::TestBug18ExecWrapperLiveness::test_exec_wrapper_alive_via_wrapper_pid_protects_status_and_closeout PASSED [ 80%]
    tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_live_matching_process_emits_non_terminal_and_writes_no_sidecar PASSED [ 96%]
    tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_live_exec_wrapper_pid_emits_non_terminal_and_writes_no_sidecar PASSED [ 96%]
    ======================= 481 passed, 1 skipped in 29.50s ========================
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunks for `RunInfo._classify` and the remote branch of `RunInfo._load_from_lock` in `src/pubrun/status.py`. Paste `pytest` output with exit code `0`, confirming at execution time that the finalized-manifest, no-start-time, and sidecar tests pass alongside existing remote-lock age classification, remote-lock `clean_runs` exclusion/override, and finalized-manifest preservation behaviors (non-binding pointers in E-02).
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/status.py b/src/pubrun/status.py
    @@ -694,28 +711,29 @@ class RunInfo:
             if has_lock:
    -            self._load_from_lock(lock_path)
    +            loaded_terminal = False
                 if has_manifest:
    -                loaded_terminal = False
    -                if self.status == STATUS_CRASHED:
    -                    try:
    -                        with open(manifest_path, "r", encoding="utf-8") as f:
    -                            mdata = json.load(f)
    -                        if isinstance(mdata, dict):
    -                            m_outcome = (
    -                                mdata.get("status", {}).get("outcome")
    -                                if isinstance(mdata.get("status"), dict)
    -                                else None
    -                            )
    -                            if m_outcome in ("completed", "failed", "interrupted", "ghost"):
    -                                self._load_from_manifest(manifest_path)
    -                                loaded_terminal = True
    -                    except Exception:
    -                        pass
    -                if not loaded_terminal:
    +                try:
    +                    with open(manifest_path, "r", encoding="utf-8") as f:
    +                        mdata = json.load(f)
    +                    if isinstance(mdata, dict):
    +                        m_outcome = (
    +                            mdata.get("status", {}).get("outcome")
    +                            if isinstance(mdata.get("status"), dict)
    +                            else None
    +                        )
    +                        if m_outcome in ("completed", "failed", "interrupted", "ghost"):
    +                            self._load_from_manifest(manifest_path)
    +                            loaded_terminal = True
    +                except Exception:
    +                    pass
    +            if not loaded_terminal:
    +                self._load_from_lock(lock_path)
    +                if has_manifest:
                         self._enrich_from_manifest(manifest_path)
    @@ -993,7 +1011,13 @@ class RunInfo:
                 if self.hostname and self.hostname != current_host:
    -                age = time.time() - self.started_at_utc if self.started_at_utc is not None else 0.0
    +                if self.started_at_utc is not None:
    +                    age = time.time() - self.started_at_utc
    +                else:
    +                    try:
    +                        age = time.time() - lock_path.stat().st_mtime
    +                    except OSError:
    +                        age = 0.0
    ```
    Pytest output (exit code `0`, `--randomly-seed=1595628188`):
    ```text
    tests/test_status.py::TestTerminalRenderingAndLayout::test_finalized_manifest_preserved_when_stale_lock_lingers PASSED [ 32%]
    tests/test_status.py::TestSafeDeleteAndRemoteLocks::test_clean_runs_remote_locks_excluded_by_default_and_overridden_with_force PASSED [ 41%]
    tests/test_status.py::TestStatusFormattingHelpers::test_scan_remote_crashed_run_by_age PASSED [ 42%]
    tests/test_status_bugs.py::TestBug19RemoteLockAndTerminalManifest::test_remote_lock_without_started_at_ages_by_mtime PASSED [ 78%]
    tests/test_status_bugs.py::TestBug19RemoteLockAndTerminalManifest::test_finalized_manifest_wins_over_fresh_remote_lock_and_sidecar PASSED [ 78%]
    ======================= 481 passed, 1 skipped in 29.50s ========================
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunks for `close_out_crashed_run` in `src/pubrun/status.py` (confirming `os.lstat` regular-file mtime scan, explicit `None` for `ended_at_utc` when no artifact post-dates start or start is unknown, and numeric `fallback_start`) and the `docs/manifest.md` paragraph (zero em/en dashes in added lines). Paste `pytest` output with exit code `0`, confirming at execution time that the 600-second artifact-mtime test and the renamed no-artifact-after-start test pass alongside existing unknown-start degradation, lock-only fallback timing, and unknown crashed elapsed-time behaviors (non-binding pointers in E-03).
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/status.py b/src/pubrun/status.py
    @@ -1466,27 +1492,45 @@ def close_out_crashed_run(run_dir: Path, lock_data: Optional[Dict[str, Any]]) ->
    +        latest_mtime: Optional[float] = None
    +        for artifact_name in (
    +            "events.jsonl",
    +            "stdout.log",
    +            "stderr.log",
    +            "console.log",
    +            "manifest.json",
    +            _LOCK_FILENAME,
    +        ):
    +            artifact_path = run_dir / artifact_name
                 try:
    -                ended_at = lock_path.stat().st_mtime
    +                st = os.lstat(artifact_path)
                 except OSError:
    -                pass
    +                continue
    +            if stat.S_ISREG(st.st_mode) and math.isfinite(st.st_mtime):
    +                if latest_mtime is None or st.st_mtime > latest_mtime:
    +                    latest_mtime = float(st.st_mtime)
             raw_timing = manifest.get("timing")
             timing = raw_timing if isinstance(raw_timing, dict) else {}
    -        timing["ended_at_utc"] = ended_at
             started_at_val = _as_float(timing.get("started_at_utc"))
             if started_at_val is None:
                 started_at_val = _as_float(started_at)
             if started_at_val is not None:
                 timing["started_at_utc"] = started_at_val
    -            timing["elapsed_seconds"] = max(0.0, ended_at - started_at_val)
    -            timing["duration_clock"] = "wall_clock_estimated"
    -            timing["elapsed_basis"] = "crashed_estimate"
    +            if latest_mtime is not None and latest_mtime > started_at_val:
    +                timing["ended_at_utc"] = latest_mtime
    +                timing["elapsed_seconds"] = latest_mtime - started_at_val
    +                timing["duration_clock"] = "wall_clock_estimated"
    +                timing["elapsed_basis"] = "crashed_estimate"
    +            else:
    +                timing["ended_at_utc"] = None
    +                timing["elapsed_seconds"] = None
    +                timing["duration_clock"] = None
    +                timing["elapsed_basis"] = None
             else:
    -            fallback_start = ended_at
    +            fallback_start: Optional[float] = None
                 for probe in (lock_path, run_dir):
                     try:
                         if probe.exists():
                             fallback_start = float(probe.stat().st_mtime)
                             break
                     except OSError:
                         pass
    +            if fallback_start is None:
    +                fallback_start = time.time()
                 timing["started_at_utc"] = fallback_start
    +            timing["ended_at_utc"] = None
                 timing["elapsed_seconds"] = None
                 timing["duration_clock"] = None
                 timing["elapsed_basis"] = None
    diff --git a/docs/manifest.md b/docs/manifest.md
    @@ -86,7 +86,7 @@
    -**Legacy and estimated timing.** ... When `pubrun status` closes out a crashed run (its process died before finalization), it sets `ended_at_utc` from the lock file's modification time, estimates `elapsed_seconds` by wall-clock subtraction (clamped to be nonnegative), and records `duration_clock = "wall_clock_estimated"`, `elapsed_basis = "crashed_estimate"`, and `capture_state.status = "partial"`.
    +**Legacy and estimated timing.** ... When `pubrun status` closes out a crashed run (its process died before finalization), it sets `ended_at_utc` from the latest modification time of the run's log, event, manifest, and lock files, estimates `elapsed_seconds` by wall-clock subtraction, and records `duration_clock = "wall_clock_estimated"`, `elapsed_basis = "crashed_estimate"`, and `capture_state.status = "partial"`. When no file was modified after the start or the start time is unknown, it leaves `ended_at_utc`, `elapsed_seconds`, `duration_clock`, and `elapsed_basis` as `null`.
    ```
    Pytest output (exit code `0`, `--randomly-seed=1595628188`):
    ```text
    tests/test_status.py::TestStatusFormattingHelpers::test_crashed_run_elapsed_time_unknown PASSED [ 42%]
    tests/test_timing_consumers.py::TestLiveRunningAndCrashedCloseout::test_crashed_closeout_lock_only_fallback_sets_timing_fields PASSED [ 73%]
    tests/test_timing_consumers.py::TestLiveRunningAndCrashedCloseout::test_crashed_closeout_missing_or_corrupt_started_at_degrades_to_none PASSED [ 74%]
    tests/test_timing_consumers.py::TestLiveRunningAndCrashedCloseout::test_crashed_closeout_no_artifact_after_start_leaves_timing_unknown PASSED [ 74%]
    tests/test_status_bugs.py::TestBug20CrashedCloseoutArtifactMtime::test_close_out_uses_latest_artifact_mtime_instead_of_startup_lock PASSED [ 82%]
    ======================= 481 passed, 1 skipped in 29.50s ========================
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the `git diff` hunk for `_PipeTeeThread` in `src/pubrun/exec_wrapper/runner.py`. Paste `pytest` output with exit code `0`, confirming at execution time that the split-CRLF test, lone `\r` chunk test, and end-of-stream `\r` guard pass alongside existing `_PipeTeeThread` detach behavior.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/exec_wrapper/runner.py b/src/pubrun/exec_wrapper/runner.py
    @@ -99,6 +99,7 @@ class _PipeTeeThread(threading.Thread):
             self._line_buffer: str = ""
    +        self._pending_cr: str = ""
    @@ -130,6 +131,14 @@ class _PipeTeeThread(threading.Thread):
             if not text:
                 return
    +        if self._pending_cr:
    +            text = self._pending_cr + text
    +            self._pending_cr = ""
    +        if text.endswith("\r"):
    +            self._pending_cr = "\r"
    +            text = text[:-1]
    +            if not text:
    +                return
             normalized = text.replace("\r\n", "\n")
    @@ -196,6 +205,9 @@ class _PipeTeeThread(threading.Thread):
                 tail = decoder.decode(b"", final=True)
                 if tail:
                     self._process_decoded_text(tail)
    +            if self._pending_cr:
    +                self._line_buffer += self._pending_cr
    +                self._pending_cr = ""
                 if self._line_buffer:
    ```
    Pytest output (exit code `0`, `--randomly-seed=1595628188`):
    ```text
    tests/test_exec_runner.py::TestExecLifecycleCleanupAndSignalSafety::test_pipe_tee_normalizes_split_crlf_and_preserves_eof_cr[lone-cr-then-lf] PASSED [ 21%]
    tests/test_exec_runner.py::TestExecLifecycleCleanupAndSignalSafety::test_pipe_tee_thread_detach_log_file_prevents_close_race PASSED [ 21%]
    tests/test_exec_runner.py::TestExecLifecycleCleanupAndSignalSafety::test_pipe_tee_normalizes_split_crlf_and_preserves_eof_cr[trailing-cr-eof] PASSED [ 21%]
    tests/test_exec_runner.py::TestExecLifecycleCleanupAndSignalSafety::test_pipe_tee_normalizes_split_crlf_and_preserves_eof_cr[split-crlf] PASSED [ 22%]
    ======================= 481 passed, 1 skipped in 29.50s ========================
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste the output and exit code of every E-05 command: the nine-file `pytest` run (exit `0`, zero failures), all four `mypy` runs (`mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`, each exiting `0` with `Success: no issues found in <N> source files`, re-derived at execution time), and the `docs/manifest.md` zero-em/en-dash check (exit `0`).
  - Observed evidence:
    1. `python -m pytest tests/test_status_bugs.py tests/test_status.py tests/test_exec_runner.py tests/test_exec_consumers.py tests/test_crash_diag.py tests/test_reconcile_local.py tests/test_reconcile_core.py tests/test_timing_consumers.py tests/test_liveness.py -v --no-cov -p randomly` (exit code `0`):
       ```text
       platform linux -- Python 3.14.6, pytest-8.2.2, pluggy-1.6.0
       Using --randomly-seed=1595628188
       collected 482 items
       Skipped: tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_norm_nonresolving_native_windows_case_and_separators SKIPPED (Windows-only)
       ======================= 481 passed, 1 skipped in 29.50s ========================
       ```
    2. `mypy && mypy --python-version 3.10 && mypy --platform win32 && mypy --platform darwin` (each exit code `0`):
       ```text
       Success: no issues found in 94 source files
       Success: no issues found in 94 source files
       Success: no issues found in 94 source files
       Success: no issues found in 94 source files
       ```
    3. Zero-em/en-dash check on added lines of `docs/manifest.md` (exit code `0`):
       ```text
       OK: zero em/en dashes in docs/manifest.md diff
       ```
    4. Full core test suite (`aw suite`, exit code `0`, after fixing 3 TUI test fixtures in `tests/test_tui_bugs.py` and `tests/test_tui_widgets.py` that defaulted to `status.outcome="completed"` while constructing live/remote-lock active-run fixtures):
       ```text
       6 workers [4192 items]
       ================= 4190 passed, 2 skipped in 163.05s (0:02:43) ==================
       ```
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: the plan has 5 E-items but declares 12 Scope-Paths against the 8-path guidance (`IPD-Z603` advisory). `BUG-18` is one liveness rule that must change at once in every consumer that reads the lock (`status.py`, `crash_diag.py`, and the three `reconcile/` modules), or the consumers disagree about the same run; splitting it would leave one consumer still deleting live logs. The other paths are the test files that already hold each consumer's tests and the one documentation paragraph `BUG-20` changes.

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the twelve paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit pug9c6 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize pug9c6`. Never hand-roll `git mv` to `executed/`.
