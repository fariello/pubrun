# IPD: Fix exec liveness, stale remote lock, close-out elapsed, and exec log bugs

- Date: 2026-11-30
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/status.py, src/pubrun/report/crash_diag.py, src/pubrun/reconcile/base.py, src/pubrun/reconcile/engine.py, src/pubrun/reconcile/local.py, src/pubrun/exec_wrapper/runner.py, docs/manifest.md, tests/test_status_bugs.py, tests/test_exec_runner.py, tests/test_reconcile_local.py, tests/test_crash_diag.py, tests/test_timing_consumers.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1130-bugs
- Order: 5
- Highest E allocated: 05
- Author: OpenCode Claude Opus 5.5
- Id: pug9c6

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): status set to to-review
- 2026-11-30 /assess bugs (OpenCode Claude Opus 5.5): assessed; proposed 4 changes

## Goal

While a run is live, pubrun keeps a `.pubrun.lock` file in its run directory that records the owning process ID (PID), host, start time, and script name. `pubrun status`, `show`, `inspect`, `clean`, the TUI, crash diagnosis, and `pubrun reconcile` all decide whether a run is still alive by passing that PID and script name to `is_same_process` (`src/pubrun/capture/liveness.py`). When a run looks dead, `pubrun status` closes it out (`close_out_crashed_run` in `src/pubrun/status.py`): it rewrites `manifest.json` as `crashed` and deletes the lock. `pubrun exec` (`src/pubrun/exec_wrapper/runner.py`) wraps a non-Python command: it writes the lock itself and tees the child's output into `stdout.log` and `stderr.log`. This plan fixes four defects in that machinery, each reproduced at HEAD `2d7c8c3`, and records a fifth that plan `ev5v7m` already fixes:

1. `BUG-18` (High): a live `pubrun exec` run is reported as `crashed`, and `pubrun clean` deletes its logs, when the wrapped command replaces itself with another program (`exec` at the end of a shell script, `nice`, `env`, `timeout`, `srun`, `apptainer exec`). The exec lock stores the child PID as `pid` and the wrapped command's basename as `script`. After the child calls `execve`, its command line no longer names that script, so `is_same_process` returns False, which consumers read as "dead". Measured: with `run_model.sh` ending in `exec sleep 4`, `pubrun clean -s crashed --yes` printed `Deleted 1 run(s).` while the wrapper was alive, and `stdout.log`, `stderr.log`, and `events.jsonl` were gone when the run finished `completed`. With `pubrun exec -- nice -n 1 sleep 8`, `pubrun status` printed `Closed out crashed run ... (process dead)` 2 s into the run. The lock also stores `wrapper_pid`, the `pubrun exec` process, whose command line does contain the script name, but no consumer reads it.
2. `BUG-19` (Medium): a lock left by another host overrides a finalized `manifest.json`. Measured: a run directory with a `completed` manifest and a lock from `other-node.invalid` started 60 s ago gives `RunInfo.status == "running"` and `outcome is None`, and `clean_runs(dry_run=True, force_remote_locks=True)` prints `No runs match the cleanup criteria.` A remote lock with no `started_at_utc` reads `running` forever, even at a 400-day-old mtime. `RunInfo._classify` trusts a terminal manifest only when the lock-derived status is `crashed`, and the remote branch of `_load_from_lock` treats a missing start time as age `0.0`.
3. `BUG-20` (Medium): a crashed run's close-out records an elapsed time of about 0 s. Measured: a run that printed one line per second for 6 s and then called `os._exit(9)` was closed out with `elapsed_seconds: 0.0298` and `elapsed_basis: crashed_estimate`, although `stdout.log` was last written 5.1 s after the start. The existing-manifest branch of `close_out_crashed_run` takes `ended_at_utc` from the lock's mtime, and the lock is written once at startup. The wrong value is persisted, and the lock it came from is deleted.
4. `BUG-21` (Low): a CRLF pair that straddles an 8 KiB pipe read leaves a stray `\r` in `stdout.log` or `stderr.log`. Measured: a child writing `b"x"*8191 + b"\r\n" + b"y\n"` produced a log ending `b'xxxxxx\r\ny\n'`; with 100 `x` bytes the CRLF was normalized. `_PipeTeeThread._process_decoded_text` normalizes each decoded chunk independently.
5. `BUG-22` (Low, carried by `ev5v7m`, not changed here): the exec lock omits `run_label`. Measured mid-run with `pubrun exec --label nightly-ingest -- sleep 3`: `.pubrun.lock` has no `run_label` key, while the Python tracker's lock has `run_label: nightly-ingest`. `_write_exec_lock_file` copies `group_id` and `parent_run_id` but not `run_label`, so a crash close-out from the lock loses the label too. Pending plan `ev5v7m` (Set `uu8jmp`, E-03) adds exactly this line, so this plan does not repeat it.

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

- [ ] E-01 Treat an exec run as alive when either the child PID or the lock's `wrapper_pid` is the same process, in `src/pubrun/status.py`, `src/pubrun/report/crash_diag.py`, and `src/pubrun/reconcile/` (`BUG-18`), with tests in `tests/test_status_bugs.py`, `tests/test_exec_runner.py`, `tests/test_crash_diag.py`, and `tests/test_reconcile_local.py`.
  - Depends on: none
  - Change 1 (`status.py`): add `_lock_owner_alive(pid, started_at_utc, script, lock)` that returns True when `is_same_process(pid, started_at_utc, expected_script=script)` is True, or when `lock.get("exec_wrapper") is True`, `lock["wrapper_pid"]` is a positive int other than `pid`, and `is_same_process(wrapper_pid, started_at_utc, expected_script=script)` is True. Check the child first, so a live child costs one call as it does today. Call the module-level name `is_same_process`, which existing tests patch as `pubrun.status.is_same_process`.
  - Change 2 (`status.py`): use `_lock_owner_alive` at the four lock-based call sites: the local branch of `RunInfo._load_from_lock`, `can_safely_auto_close_crashed_run`, the TOCTOU re-check at the top of `close_out_crashed_run`, and `_inspect_run_lock`. The manifest-only branch of `_load_from_manifest` is unchanged (see Deferred).
  - Change 3 (`crash_diag.py`, `_evaluate_applicability`, `manifest is None` lock branch): when the child check does not return True and the lock is an exec lock with a valid `wrapper_pid`, call `_check_local_process_alive` again with the wrapper PID; the run is alive if either call returns True.
  - Change 4 (`reconcile/base.py`, `reconcile/engine.py`, `reconcile/local.py`): add `wrapper_pid: Optional[int] = None` to `ReconciliationCandidate`; set it in `candidate_from_run_dir` from the lock when `exec_wrapper is True`; in `LocalReconciliationAdapter`, when the child PID is dead or not the same process and `wrapper_pid` is valid, apply the same `is_pid_alive_fn` and `is_same_process_fn` checks to the wrapper and emit the existing non-terminal `running` / `process_alive` observation if it passes. Keep `evidence.pid` as the child PID.
  - Tests to add:
    - `tests/test_exec_runner.py` (POSIX only, `skipif(os.name == "nt")`), parametrized over a script `run_model.sh` containing `echo $$ > <ready>` then `exec sleep 3`, and over `nice -n 1 sleep 3`: start `python -m pubrun exec --dir <runs> -- <cmd>` with `subprocess.Popen`, `PUBRUN_AUTO_START=false`, and `PYTHONPATH` set to `src`, as `tests/test_cli_negative_paths.py` does; wait until the lock exists and 0.5 s more for the `exec` hop; then assert `RunInfo(run_dir).status == STATUS_RUNNING`, `clean_runs(output_dir=<runs>, status_filter="crashed", yes=True) == 0`, and `.pubrun.lock` still exists. After the process exits, `stdout.log` exists and the manifest outcome is `completed`. HEAD: status `crashed`, `clean_runs` returns `1`, and the run directory is gone.
    - `tests/test_status_bugs.py`: with `pubrun.status.get_hostname` patched to `"local-host"` and `pubrun.status.is_same_process` patched to `lambda pid, *a, **kw: pid == 8887`, a lock `{"pid": 8888, "wrapper_pid": 8887, "exec_wrapper": True, "hostname": "local-host", "script": "run_model.sh", ...}` gives `RunInfo(...).status == STATUS_RUNNING`, `can_safely_auto_close_crashed_run(run_dir, lock) is False`, and `close_out_crashed_run(run_dir, lock)` leaves the lock in place and writes no manifest. HEAD: `crashed`, `True`, and the lock deleted. A second case without `exec_wrapper` but with the same `wrapper_pid` stays `crashed`.
    - `tests/test_crash_diag.py`: with `pubrun.capture.liveness.get_hostname` patched to `"node01"` and `pubrun.capture.liveness.is_same_process` patched to return `pid == 8887`, `is_crash_diagnostic_applicable(None, lock_data={"pid": 8888, "wrapper_pid": 8887, "exec_wrapper": True, "hostname": "node01", "started_at_utc": ..., "script": "run_model.sh"}) is False`. HEAD: `True`.
    - `tests/test_reconcile_local.py`: a lock with `pid: 8888`, `wrapper_pid: 8887`, and `exec_wrapper: True`, reconciled through `reconcile_runs` with `_make_adapter(tmp_path, alive=True, is_same_process_fn=lambda pid, st, expected_script=None: pid == 8887)`, gives `summary.still_running == 1`, `summary.reconciled == 0`, and no `reconciliation.json`. HEAD (measured): `still_running == 0`, `reconciled == 1`, and a sidecar written.
  - Expected outcome: the new tests pass, and `test_live_lock_file_and_run_info_while_child_running`, `test_run_info_from_lock_and_enrich_from_manifest` (asserts one liveness call, `["duckdb"]`), `test_close_out_crashed_run_preserves_exec_and_parent_run_id`, and `test_live_matching_process_emits_non_terminal_and_writes_no_sidecar` still pass.
  - Execution state: pending

- [ ] E-02 Trust a terminal manifest over any lock, and age a remote lock with no start time by its mtime, in `RunInfo` in `src/pubrun/status.py` (`BUG-19`), with tests in `tests/test_status_bugs.py`.
  - Depends on: E-01
  - Change 1 (`RunInfo._classify`): when both the lock and the manifest exist, read the manifest's `status.outcome` before trusting the lock. If it is `completed`, `failed`, `interrupted`, or `ghost`, call `_load_from_manifest` and skip the lock-derived status, whatever the lock's host or liveness; otherwise keep today's `_load_from_lock` then `_enrich_from_manifest` order. A manifest that cannot be read or parsed falls back to today's behavior.
  - Change 2 (`RunInfo._load_from_lock`, remote branch): when `started_at_utc` is None, compute the age from `lock_path.stat().st_mtime` (an `OSError` keeps the current `0.0`), so a 48-hour-old remote lock without a start time reads `crashed`.
  - Tests to add (`tests/test_status_bugs.py`):
    - A run directory with a lock `{"hostname": "other-node.invalid", "started_at_utc": now - 60, ...}` and a manifest with `status.outcome: "completed"` and `signals.exit_code: 0` gives `status == STATUS_COMPLETED`, `outcome == "completed"`, and `exit_code == 0`, and `clean_runs(output_dir=..., dry_run=True, force_remote_locks=True)` prints `1 run(s) eligible for removal.` HEAD (measured): `running`, `None`, `None`, and `No runs match the cleanup criteria.`
    - A remote lock with no `started_at_utc`, no manifest, and an mtime 400 days old (`os.utime`) gives `status == STATUS_CRASHED`. HEAD (measured): `running`.
    - The same finalized manifest beside a reconciliation sidecar with `status: "failed"` keeps `status == STATUS_COMPLETED` and `reconciled is False`. HEAD: `failed` and `reconciled is True`.
  - Expected outcome: the new tests pass, and `tests/test_status.py` `test_scan_remote_crashed_run_by_age`, `test_clean_runs_remote_locks_excluded_by_default_and_overridden_with_force`, and `test_finalized_manifest_preserved_when_stale_lock_lingers` still pass.
  - Execution state: pending

### Task group 2: Close-out timing and exec logs (`BUG-20`, `BUG-21`)

- [ ] E-03 Estimate a crashed run's end time from the latest run-artifact mtime in `close_out_crashed_run` in `src/pubrun/status.py`, and update `docs/manifest.md` (`BUG-20`), with tests in `tests/test_status_bugs.py` and `tests/test_timing_consumers.py`.
  - Depends on: E-02
  - Change 1: in the existing-manifest branch, before rewriting `manifest.json`, take the largest `st_mtime` among the non-symlink files `events.jsonl`, `stdout.log`, `stderr.log`, `console.log`, `manifest.json`, and `.pubrun.lock` in the run directory. When the start time is known and that value is greater than it, persist it as `ended_at_utc` with `elapsed_seconds = ended - started`, `duration_clock = "wall_clock_estimated"`, and `elapsed_basis = "crashed_estimate"`. Otherwise (no artifact, or none later than the start) persist `ended_at_utc`, `elapsed_seconds`, `duration_clock`, and `elapsed_basis` as `null`, which is what the unknown-start branch already writes. The lock-only fallback branch is unchanged.
  - Change 2 (`docs/manifest.md`, "Legacy and estimated timing" paragraph): replace "it sets `ended_at_utc` from the lock file's modification time, estimates `elapsed_seconds` by wall-clock subtraction (clamped to be nonnegative)" with text stating that it sets `ended_at_utc` from the latest modification time of the run's log, event, manifest, and lock files, estimates `elapsed_seconds` by wall-clock subtraction, and leaves both null when no file was modified after the start. No em or en dashes.
  - Tests to add:
    - `tests/test_status_bugs.py`: a run directory with a startup manifest (`status.outcome: "running"`, `timing.started_at_utc: T` where `T = 1_700_000_000.0`), a lock, and `stdout.log` and `events.jsonl`; `os.utime` sets the lock and manifest to `T` and the two artifacts to `T + 600`. After `close_out_crashed_run(run_dir, lock)`, `timing.ended_at_utc == pytest.approx(T + 600)`, `timing.elapsed_seconds == pytest.approx(600.0)`, and `elapsed_basis == "crashed_estimate"`. HEAD: `ended_at_utc == T` and `elapsed_seconds == 0.0`.
    - `tests/test_timing_consumers.py`: update `test_crashed_closeout_backward_mtime_clamps_and_preserves_workload_none`, which pins the defect. Set the manifest mtime as well as the lock mtime to `1500.0` (before the start, `2000.0`), and assert `ended_at_utc is None`, `elapsed_seconds is None`, `duration_clock is None`, `elapsed_basis is None`, `workload_seconds is None`, `interval_scope == "tracked_interval"`, and `RunInfo(run_dir).elapsed is None`. Today it asserts `ended_at_utc == 1500.0` and `elapsed_seconds == 0.0`. Rename it `test_crashed_closeout_no_artifact_after_start_leaves_timing_unknown`.
  - Expected outcome: the new and updated tests pass, and `test_crashed_closeout_missing_or_corrupt_started_at_degrades_to_none`, `test_crashed_closeout_lock_only_fallback_sets_timing_fields`, and `tests/test_status.py` `test_crashed_run_elapsed_time_unknown` still pass.
  - Execution state: pending

- [ ] E-04 Carry a trailing `\r` across reads in `_PipeTeeThread` in `src/pubrun/exec_wrapper/runner.py` (`BUG-21`), with tests in `tests/test_exec_runner.py`.
  - Depends on: E-01
  - Change (`_PipeTeeThread`): add `self._pending_cr = ""` in `__init__`. At the top of `_process_decoded_text`, prepend `_pending_cr` to the text and clear it; if the text then ends with `\r`, store that `\r` back in `_pending_cr` and drop it from the text before normalizing `\r\n`. In `run()`, after the final decoder flush and before the trailing line-buffer emit, append any pending `\r` to `_line_buffer`, so a lone `\r` at end of stream is logged exactly as HEAD logs it.
  - Tests to add (`tests/test_exec_runner.py`):
    - A fake pipe whose `read1` returns `b"a" * 10 + b"\r"`, then `b"\nb\n"`, then `b""`, with a no-op `close`, fed to `exec_runner._PipeTeeThread(pipe, sink, log_fh, timestamped=False, name="t")` and driven by calling `tee.run()` on the test thread. The log, opened with `newline="\n"` so Windows does not translate line ends, reads `"a" * 10 + "\nb\n"`, and `tee.lines_captured == 2`. HEAD: `"a" * 10 + "\r\nb\n"`.
    - Guard: chunks `b"x\r"` then `b""` log `"x\r\n"`, the HEAD output. Must keep passing.
  - Expected outcome: the new tests pass, and the existing `_PipeTeeThread` detach test still passes.
  - Execution state: pending

### Task group 3: Child validation

- [ ] E-05 Run the affected test files and three-platform `mypy`.
  - Depends on: E-01, E-02, E-03, E-04
  - Commands: `python -m pytest tests/test_status_bugs.py tests/test_status.py tests/test_exec_runner.py tests/test_exec_consumers.py tests/test_crash_diag.py tests/test_reconcile_local.py tests/test_reconcile_core.py tests/test_timing_consumers.py tests/test_liveness.py -v --no-cov -p randomly`, then `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Expected outcome: every command exits `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pyproject.toml` sets `addopts = "-p no:randomly"`; CI runs `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=82` on Python 3.8 to 3.14 and three operating systems. Targeted commands here add `--no-cov -p randomly`.
- `tests/conftest.py` imports `pubrun.noauto`. A test that needs a real `pubrun exec` wrapper process with its own command line must start it in a subprocess; an in-process `run_exec` makes the pytest process the wrapper, which is why E-01 keeps the child check and adds the wrapper check rather than replacing it.
- Existing tests fake liveness by patching `pubrun.status.is_same_process`, `pubrun.capture.liveness.is_same_process`, or the `is_same_process_fn` adapter argument; new helpers must keep calling those names.
- `crash_diag.py` and `tests/test_crash_diag.py` are also edited by sibling `d8nsud` (Order 07, `_eval_signal_abort` and `_eval_timeout`); this plan touches only `_evaluate_applicability`.
- Cite code by SYMBOL (`module.function`) or by a quoted content string, with a line number only appended to one of those and never alone: an offset expires before this plan executes (advisory `IPD-C801`).

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-18 | High | Medium (Functionality) | Software Engineer | `src/pubrun/exec_wrapper/runner.py` (`_write_exec_lock_file`) with `status.py`, `crash_diag.py`, and `reconcile/local.py` liveness checks: an `exec` hop in the wrapped command makes a live run look crashed, and `clean` deletes its logs. Reproduced at HEAD. |
| BUG-19 | Medium | Low (Functionality) | QA Engineer | `src/pubrun/status.py` (`RunInfo._classify`, `RunInfo._load_from_lock`): a remote lock hides a finalized manifest, and a remote lock without a start time reads `running` forever. Reproduced at HEAD. |
| BUG-20 | Medium | Low-Medium (Persisted data) | Data Integrity | `src/pubrun/status.py` (`close_out_crashed_run`): the crash close-out persists an end time equal to the startup lock mtime, so elapsed is about 0 s. Reproduced at HEAD. |
| BUG-21 | Low | Low (Functionality) | QA Engineer | `src/pubrun/exec_wrapper/runner.py` (`_PipeTeeThread._process_decoded_text`): a CRLF split across reads leaves `\r` in the log. Reproduced at HEAD. |
| BUG-22 | Low | Low (Functionality) | Software Engineer | `src/pubrun/exec_wrapper/runner.py` (`_write_exec_lock_file`): the exec lock omits `run_label`. Reproduced at HEAD. Carried by `ev5v7m` (E-03); not changed here. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/status.py`, `src/pubrun/report/crash_diag.py`, `src/pubrun/reconcile/` (E-01, Remediation Risk: Medium, Functionality):** an exec run is alive if its child or its wrapper is the same process.
2. **`src/pubrun/status.py` (E-02, Remediation Risk: Low, Functionality):** a terminal manifest wins over any lock; a remote lock without a start time ages by mtime.
3. **`src/pubrun/status.py`, `docs/manifest.md` (E-03, Remediation Risk: Low-Medium, Persisted data):** the crash close-out end time comes from the latest artifact mtime, or is null.
4. **`src/pubrun/exec_wrapper/runner.py` (E-04, Remediation Risk: Low, Functionality):** a split CRLF is normalized.

## Deferred / out of scope (with reason)

- `BUG-22`: writing `run_label` into the exec lock (`_write_exec_lock_file`).
  - Carrier: ev5v7m
  - Carrier-Evidence: .aw/records/plans/pending/20261130-uu8jmp-01-ev5v7m-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md
- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- The manifest-only liveness branch of `RunInfo._load_from_manifest` (a `running` manifest with no lock) still checks only `process.pid`.
  - Carrier-Declined: no reproduction; `pubrun exec` writes the lock before the startup manifest and removes it only at finalization, so a live exec run always has a lock.
- Default `pubrun clean` (without `--force-remote-locks`) still skips a finalized run whose stale lock names another host.
  - Carrier-Declined: that skip is the documented remote-lock rule in `docs/cli.md` and `docs/functional_spec.md`; E-02 makes the run eligible with `--force-remote-locks` or a matching `high`-confidence sidecar, as those documents state.

## Scope check

- Over-scope: none. `reconcile/base.py` and `reconcile/engine.py` change only to carry `wrapper_pid` to the local adapter.
- Under-scope: none. `tests/test_status.py`, `tests/test_exec_consumers.py`, `tests/test_reconcile_core.py`, and `tests/test_liveness.py` are run by E-05 but not edited.

## Required tests / validation

- `tests/test_exec_runner.py`: the E-01 subprocess test and the E-04 tee tests.
- `tests/test_status_bugs.py`: the E-01, E-02, and E-03 tests.
- `tests/test_crash_diag.py` and `tests/test_reconcile_local.py`: the E-01 tests.
- `tests/test_timing_consumers.py`: the E-03 updated test.
- E-05: the nine-file `pytest` run, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

- `docs/manifest.md`, "Legacy and estimated timing" paragraph: E-03 replaces the lock-mtime sentence. `docs/architecture.md` (Duration Format) says only that the close-out estimates from wall-clock values, which stays true.
- No `.spec.md`, schema, CLI option, or config key changes. `manifest.schema.json` already allows `null` for `ended_at_utc`, `elapsed_seconds`, `duration_clock`, and `elapsed_basis`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the `git diff` hunks for `_lock_owner_alive` and its four call sites in `src/pubrun/status.py`, the `_evaluate_applicability` hunk in `src/pubrun/report/crash_diag.py`, and the `wrapper_pid` hunks in `src/pubrun/reconcile/`. Paste `pytest` output with exit code `0`, showing both parametrized cases of the `python -m pubrun exec` subprocess test (the observation is produced by `run_exec` through `__main__._run_exec`, which E-01's test starts), the status, crash-diagnosis, and reconcile tests, and the four existing tests named in E-01 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `git diff` hunks for `RunInfo._classify` and the remote branch of `RunInfo._load_from_lock`. Paste `pytest` output with exit code `0`, showing the finalized-manifest, no-start-time, and sidecar tests and the three existing `tests/test_status.py` tests named in E-02 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `git diff` hunks for `close_out_crashed_run` and the `docs/manifest.md` paragraph. Paste `pytest` output with exit code `0`, showing the 600-second test, the renamed `test_crashed_closeout_no_artifact_after_start_leaves_timing_unknown`, and the three existing tests named in E-03 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the `git diff` hunk for `_PipeTeeThread`. Paste `pytest` output with exit code `0`, showing the split-CRLF test, the end-of-stream `\r` guard, and the existing test named in E-04 passing.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the output and exit code of every E-05 command: the nine-file `pytest` run (exit `0`) and each `mypy` run (`Success: no issues found`).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: the plan has 5 E-items but declares 12 Scope-Paths against the 8-path guidance (`IPD-Z603` advisory). `BUG-18` is one liveness rule that must change at once in every consumer that reads the lock (`status.py`, `crash_diag.py`, and the three `reconcile/` modules), or the consumers disagree about the same run; splitting it would leave one consumer still deleting live logs. The other paths are the test files that already hold each consumer's tests and the one documentation paragraph `BUG-20` changes.

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** Declared scope is the twelve paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit pug9c6 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize pug9c6`.
