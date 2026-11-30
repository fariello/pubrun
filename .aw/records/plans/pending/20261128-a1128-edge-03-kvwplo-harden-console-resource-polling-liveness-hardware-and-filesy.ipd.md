# IPD: Harden console resource polling liveness hardware and filesystem edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/console.py, src/pubrun/tracker.py, src/pubrun/capture/resources.py, src/pubrun/capture/liveness.py, src/pubrun/capture/hardware.py, src/pubrun/capture/filesystem.py, docs/configuration.md, docs/manifest.md, tests/test_capture.py, tests/test_new_features.py, tests/test_exec_runner.py, tests/test_env_capture.py, tests/test_runtime_safety.py, tests/test_liveness.py, tests/test_hardware.py
- Item-Dependencies: none
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: medium
- Set: a1128-edge
- Order: 3
- Highest E allocated: 08
- Author: Antigravity
- Id: kvwplo
- Approval: 2026-11-30, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-017, PR-018, PR-019, PR-020, PR-021
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (OpenCode / Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010, PR-011, PR-012, PR-013, PR-014, PR-015, PR-016
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering console interception, resource polling, PID liveness, hardware, and filesystem capture boundaries.

## Goal

Close the edge cases where console capture, resource polling, PID liveness, and hardware or filesystem probes crash, misreport a process, or record a schema-invalid or misleading value. After this plan:

1. A second `ConsoleInterceptor.start()` changes nothing, so `stop()` restores the real `sys.stdout` and `sys.stderr`. `stop()` on an interceptor that never started reports nothing captured.
2. A failed console log write on one thread no longer drops terminal output written by other threads.
3. A `[console]` value that is not a table, or a console mode value that `pubrun` does not recognize, no longer crashes `pubrun exec` and no longer produces a manifest that fails `schemas/manifest.schema.json`. Mode values are case-insensitive; an unrecognized value means `"off"` and logs a warning.
4. One tree CPU sample whose `/proc/<pid>/stat` files are all unreadable no longer produces a false `peak_tree_cpu_percent` spike on the next sample.
5. On Linux, an exited process that its parent has not yet reaped (a zombie) is reported as not alive. A non-finite recorded start time or tolerance is inconclusive rather than "dead". The PID helpers reject the string `"self"` and other non-integer PIDs.
6. Non-UTF-8 bytes in hardware probe output (`nvidia-smi`, `wmic`, `sysctl`, `system_profiler`) or in macOS `mount` output no longer discard the whole probe result.

Sibling plans own two related fixes: `ohej4n` E-06 (`BUG-15`) flushes a trailing `\r`-terminated console line at teardown, and `mcm1er` E-06 (with `ohej4n` E-07, `BUG-14`) runs macOS `ps` under `LC_ALL=C`. This plan does not repeat them (see Deferred).

PID liveness and same-process decision after E-03 (used by `pubrun status`, `pubrun status --reconcile`, and crash diagnostics):

```mermaid
flowchart TD
    START["is_same_process(pid, expected_start, script, tolerance)"] --> VALID{"pid is a positive non-bool int?"}
    VALID -->|No| DEAD["not alive: return False"]
    VALID -->|Yes| KILL{"os.kill(pid, 0) succeeds or raises PermissionError?"}
    KILL -->|No| DEAD
    KILL -->|Yes| ZOMBIE{"Linux, stat state Z or X, and num_threads <= 1?"}
    ZOMBIE -->|Yes| DEAD
    ZOMBIE -->|"No, or stat unreadable"| SCRIPT{"expected script given?"}
    SCRIPT -->|confirmed match| SAME["same process: return True"]
    SCRIPT -->|confirmed absent| DIFF["recycled PID: return False"]
    SCRIPT -->|inconclusive or not given| READ{"actual start time readable?"}
    READ -->|No| SAME
    READ -->|Yes| FINITE{"actual_start, expected_start, and tolerance finite?"}
    FINITE -->|No| SAME
    FINITE -->|Yes| CMP{"absolute difference below tolerance?"}
    CMP -->|Yes| SAME
    CMP -->|No| DIFF
```

Console mode resolution in `resolve_console_mode` after E-07:

```mermaid
flowchart TD
    CFG["config"] --> SEC{"console section is a dict?"}
    SEC -->|No| EMPTY["treat it as an empty table"]
    SEC -->|Yes| BASE
    EMPTY --> BASE["base = force_base or capture_mode, stripped and lower-cased"]
    BASE --> KNOWN{"base in off, basic, standard, deep?"}
    KNOWN -->|No| WARN["log one warning, return off"]
    KNOWN -->|off| OFF["return off"]
    KNOWN -->|"basic, standard, deep"| JUP{"Jupyter kernel?"}
    JUP -->|Yes| JM{"jupyter_mode normalized is a known mode?"}
    JM -->|Yes| RJ["return jupyter_mode"]
    JM -->|No| WARN
    JUP -->|No| TTY{"stdout is not a TTY?"}
    TTY -->|No| RB["return base"]
    TTY -->|Yes| NT{"non_tty_mode normalized"}
    NT -->|inherit| RB
    NT -->|a known mode| RN["return non_tty_mode"]
    NT -->|anything else| WARN
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Console capture

- [ ] E-01 Make `ConsoleInterceptor.start()` and `stop()` safe to call out of order, and make the `TqdmSafeTee` error-log guard thread-local, in `src/pubrun/capture/console.py`; add regression tests to `tests/test_capture.py`.
  - Depends on: none
  - Expected outcome:
    1. `ConsoleInterceptor.start()` returns `True` immediately when `self._started` is already `True`, before it resets any state or reads `sys.stdout`. Place the check after the existing `if self.mode == "off": return True`. A review probe showed that today a second `start()` stores the first tee as `original_stdout`, opens a second pair of log files, and leaves `sys.stdout` as a `TqdmSafeTee` after `stop()`. Sibling plan `561xy8` E-04 changes the `except` clause of the same function to `BaseException`; keep both changes.
    2. `ConsoleInterceptor.stop()` reads `was_started = self._started` after the cached-result check and before `_cleanup_resources()`. When `self._failed_detail is None`, `self.mode != "off"`, and `was_started` is `False`, it returns `capture_mode = self.mode`, `stdout`, `stderr`, and `combined` each `{"captured": False, "path": None, "lines_captured": None}`, and `capture_state = {"status": "unavailable", "detail": "console interceptor was not started"}`. Today it returns `captured: True` and `status: "complete"`. The failed-start and `mode == "off"` results stay as they are. `Run` never calls `stop()` without `start()` (`src/pubrun/tracker.py` `_bootstrap_engines`), so only direct users of the class see this result.
    3. `TqdmSafeTee.__init__` creates `self._error_guard = threading.local()` and removes the instance boolean `self._in_error_log`. `_handle_log_error`, `write`, and `flush` read the guard with `getattr(self._error_guard, "active", False)` and set `self._error_guard.active`. Create the attribute in `__init__`, because `TqdmSafeTee.__getattr__` forwards any missing attribute to the original stream. A review probe showed that today, while one thread is inside `_handle_log_error`, a `write()` from another thread is dropped even from the terminal.
    4. Tests in `tests/test_capture.py`:
       - Two `start()` calls followed by `stop()` leave `sys.stdout` and `sys.stderr` identical (`is`) to the objects that were current before the first `start()`, and the second `start()` leaves `interceptor.stdout_log` as the same object.
       - `ConsoleInterceptor(tmp_path, "basic").stop()` without `start()` returns `stdout["captured"] is False` and `capture_state["status"] == "unavailable"`, and creates no `stdout.log`.
       - A tee whose log file raises `OSError` on `write`, with `pubrun.capture.console.logger.debug` replaced by a function that starts a second thread, has it call `tee.write("other-thread\n")`, and joins it: the original stream (an `io.StringIO`) contains `"other-thread"`.
  - Execution state: pending

- [ ] E-07 Make console mode resolution tolerate a non-table `[console]` section and unrecognized mode values in `src/pubrun/capture/console.py` (`resolve_console_mode`) and `src/pubrun/tracker.py` (`Run.to_manifest_dict`); add regression tests to `tests/test_new_features.py`, `tests/test_capture.py`, and `tests/test_exec_runner.py`.
  - Depends on: none
  - Expected outcome:
    1. `resolve_console_mode` reads the section with `pubrun.config._section(config, "console")` (already loaded by `import pubrun`, using only standard-library modules plus the conditional `tomli` dependency on Python `< 3.11`). Import `from pubrun.config import _section` at module level in `console.py`. A `[console]` value that is not a table is treated as an empty table. Today `.pubrun.toml` containing `console = "standard"` makes `pubrun exec -- python -c "print(1)"` exit `1` with `AttributeError: 'str' object has no attribute 'get'`, raised from the unguarded `effective_console_mode = resolve_console_mode(config)` line in `src/pubrun/exec_wrapper/runner.py` (`run_exec`). That call site needs no change once `resolve_console_mode` cannot raise on configuration shape.
    2. A new module-level helper in `console.py`, `_normalize_console_mode(value, allowed)`, returns `value.strip().lower()` when `value` is a string whose normalized form is in `allowed`, and `None` otherwise. `resolve_console_mode` applies it to the base mode (`force_base if force_base else console_cfg.get("capture_mode", "off")`) and to `jupyter_mode` with `allowed = ("off", "basic", "standard", "deep")`, and to `non_tty_mode` with `allowed = ("inherit", "off", "basic", "standard", "deep")`. The non-TTY set keeps `"standard"` and `"deep"`, which the code accepts today although `docs/configuration.md` lists only `"inherit"`, `"off"`, and `"basic"`.
    3. When a value that `resolve_console_mode` reads is not recognized, it logs one `logger.warning` naming the key and the value, and returns `"off"`. The decision paths are those in the second diagram in the Goal. Recognized values behave as today, apart from case and surrounding spaces.
    4. In `Run.to_manifest_dict`, resolve `pubrun.capture.console` through the house `sys.modules.get("pubrun.capture.console")` fast path (falling back to `from pubrun.capture import console as console_mod`) and add `"pubrun.capture.console"` to the `_preload_mod` tuple in `Run._bootstrap_engines` before `pubrun-hw` starts, so the background `pubrun-hw` manifest refresh (`writer.write_startup_manifest(is_refresh=True)` under `_run_lock`) never acquires Python's global import lock. Set `capture.console_capture_mode` to `console_mod._normalize_console_mode(console_cfg.get("capture_mode", "off"), ("off", "basic", "standard", "deep")) or "off"`. Review probes showed that `capture_mode = "bogus"` or `"Basic"` produces a manifest that fails `jsonschema` validation on `capture.console_capture_mode` through both `pubrun.start()` and `run_exec`; the `run_exec` copy comes from `effective_console_mode`, which item 2 already normalizes.
    5. Tests:
       - `tests/test_new_features.py` `TestResolveConsoleMode`: `{"console": "standard"}` and `{"console": None}` return `"off"`; `{"console": {"capture_mode": "Standard "}}` returns `"standard"` with a TTY; `capture_mode = "bogus"`, `jupyter_mode = "bogus"` in Jupyter, and `non_tty_mode = "bogus"` without a TTY each return `"off"` and log a warning that `caplog` captures; `non_tty_mode = "standard"` without a TTY still returns `"standard"`. Patch Jupyter and TTY detection as the existing tests in that class do.
       - `tests/test_capture.py`: `start(console={"capture_mode": "bogus"})` then `stop()` writes a manifest that passes `jsonschema.validate` against `schemas/manifest.schema.json` with `capture.console_capture_mode == "off"` and `console.capture_mode == "off"`; `capture_mode = "Basic"` records `"basic"` and writes `stdout.log`.
       - `tests/test_exec_runner.py`, following `test_allow_nested_env_and_suppressed_resources_depth` (it writes `.pubrun.toml` under `tmp_path` and calls `run_exec`): `console = "standard"` returns the child's exit code `0` and a schema-valid manifest with `console.capture_mode == "off"`; `[console]` with `capture_mode = "bogus"` gives a schema-valid manifest with `capture.console_capture_mode == "off"`.
  - Execution state: pending

### Task group 2: Resource polling and PID liveness

- [ ] E-02 Report an all-unreadable Linux tree CPU sample as unavailable in `src/pubrun/capture/resources.py` (`_get_tree_cpu_jiffies_linux`); add regression tests to `tests/test_env_capture.py` and update `tests/test_runtime_safety.py`.
  - Depends on: none
  - Expected outcome:
    1. `_get_tree_cpu_jiffies_linux` sets `parsed_any = True` each time it adds a `utime + stime` pair, and returns `total if parsed_any else -1`. `_poll_tree_cpu` already ignores negative samples (`if jiffies >= 0:` guards both the percentage and the baseline update), so the baseline from the last readable sample is kept. A review probe showed that today an all-unreadable sample returns `0`, which resets `_last_tree_jiffies` to `0`, and the next readable sample reported `28.0` percent for an idle tree.
    2. A sample in which the root `stat` file parses but a child's does not still returns the partial sum, as today.
    3. Sibling plan `8uh9hj` E-05 collects Linux child PIDs once per sample and passes them into `_get_tree_cpu_jiffies_linux` via an optional keyword argument (keeping zero-argument calls intact); if that change has already landed at execution time, preserve its optional keyword parameter and apply the same `parsed_any` / `-1` rule on both the pre-collected and discovered-tree paths.
    4. Tests in `tests/test_env_capture.py` `TestTreeCpuCapture` (Linux-only, like the existing tests there): samples `1000`, `-1`, `1100` with `perf_counter` at `10.0`, `11.0`, `12.0` and `_clk_tck = 100` return `0.0`, `0.0`, `50.0` (100 jiffies over 2 seconds). A direct test with `builtins.open` raising `OSError` for every `/proc/.../stat` path asserts `_get_tree_cpu_jiffies_linux() == -1`.
    5. In `tests/test_runtime_safety.py` `test_resource_watcher_bounds_linux_rparen_and_windows_ctypes_cache`, step 4 (a `stat` file with no `)`) changes its expected value from `0` to `-1`, because that sample parses nothing. The test still proves the malformed file is skipped without raising.
  - Execution state: pending

- [ ] E-03 Detect Linux zombies, treat non-finite timestamps as inconclusive, and validate PIDs in `src/pubrun/capture/liveness.py`; add regression tests to `tests/test_liveness.py`.
  - Depends on: none
  - Expected outcome:
    1. A new helper `_is_linux_zombie(pid)` opens `/proc/<pid>/stat` with `encoding="utf-8", errors="replace"` (so non-UTF-8 bytes in `comm` never raise `UnicodeDecodeError`), splits after the last `)`, and returns `True` only when field 0 (state) is `"Z"` or `"X"` and field 17 (`num_threads`) parses to an integer at most `1`. It returns `False` on any read or parse error. `is_pid_alive` calls it on Linux only, after `os.kill(pid, 0)` succeeds or raises `PermissionError`, and returns `False` when it is `True`. The thread-count test matters: a review probe showed that when the main thread of a multithreaded process exits while other threads run, `/proc/<pid>/stat` already reports state `Z` with `num_threads` `2`, and that process is still running. A plain state check would let `pubrun status` close out a live run. A real zombie reported `Z` with `num_threads` `1`.
    2. Effect on callers: `is_same_process`, `src/pubrun/status.py`, `src/pubrun/reconcile/local.py` (`is_pid_alive_fn`), and `src/pubrun/report/crash_diag.py` now see an unreaped exited process as dead, which is the correct state for crash classification. Sibling plan `4bmoz0` reasons about zombies only through `os.kill` in `exec_wrapper/signals.py`, which this item does not change.
    3. Add `import math` to `src/pubrun/capture/liveness.py`. In `is_same_process`, inside the existing `try`, return `True` (inconclusive) when `math.isfinite(actual_start)`, `math.isfinite(expected_start_utc)`, or `math.isfinite(tolerance)` is `False`, before the `abs(...) < tolerance` comparison. The existing `except (TypeError, ValueError): return True` keeps covering non-numeric values. Every in-repository caller already filters non-finite start times (`status._as_float`, `crash_diag._as_finite_float`, `reconcile/local._valid_finite_float`), so this protects direct callers only.
    4. A module-level `_is_valid_pid(pid: Any) -> bool` (positive `int` that is not `bool`, the same rule `is_pid_alive` and `resources._is_valid_pid` use) guards `is_pid_alive`, `get_process_start_time`, `get_rss_bytes`, and `get_cpu_percent`, returning `False` for `is_pid_alive` and `None` for the three sampling helpers on an invalid PID. A review probe showed that `get_rss_bytes("self")` on Linux reads `/proc/self/status` and returns the caller's RSS; `-1`, `0`, and `True` already return `None`.
    5. Tests in `tests/test_liveness.py`:
       - Linux only: spawn a short-lived child with `subprocess.Popen([sys.executable, "-c", "pass"])` (avoiding `os.fork()` in a potentially multithreaded `pytest -p randomly` process on Python 3.12+), wait without calling `poll()`/`wait()` until its `/proc/<pid>/stat` state is `Z` (at most 5 seconds), assert `is_pid_alive(proc.pid) is False` and `is_same_process(proc.pid, time.time()) is False`, and reap it in a `finally:` block with `proc.wait(timeout=5)`.
       - Any platform: with `liveness._PLATFORM` set to `"linux"`, `os.kill` patched to return `None`, and `builtins.open` patched to return a `stat` line, state `Z` with `num_threads` `1` gives `is_pid_alive(12345) is False`, and state `Z` with `num_threads` `2` gives `True`.
       - With `is_pid_alive` and `get_process_start_time` patched as in `test_nonnumeric_expected_start_stays_conservative`: `is_same_process(12345, float("nan"))`, `is_same_process(12345, float("inf"))`, and `is_same_process(12345, 0.0, tolerance=float("nan"))` each return `True`.
       - `get_rss_bytes`, `get_cpu_percent`, and `get_process_start_time` each return `None` for `"self"`, `-1`, `0`, and `True`.
  - Execution state: pending

### Task group 3: Hardware and filesystem probes

- [ ] E-04 Decode hardware probe output with `errors="replace"` and guard the `[capture.hardware]` section in `src/pubrun/capture/hardware.py`; add regression tests to `tests/test_hardware.py`.
  - Depends on: none
  - Expected outcome:
    1. Every `subprocess.check_output(..., text=True, ...)` call in `_get_cpu_model`, `_get_total_memory_bytes`, and `_get_gpus` that does not already pass `errors=` gains `errors="replace"`: the two `wmic` calls (`cpu get Name`, `OS get TotalVisibleMemorySize`), the two `sysctl` calls, the `nvidia-smi` call (`cmd, text=True, stderr=subprocess.DEVNULL, timeout=nvidia_timeout`), the `wmic path win32_VideoController` call, and the `system_profiler SPDisplaysDataType` call. Do not add `encoding="utf-8"` to them: `wmic` writes in the Windows code page, and forcing UTF-8 would change how its output is decoded today. The `lscpu`, `amd-smi`, and `rocm-smi` calls already pass `encoding="utf-8", errors="replace"` and stay as they are. A review probe with a fake `nvidia-smi` that printed byte `0xff` showed that `_get_gpus({})` returns `[]` today and returns the GPU with `"GPU \ufffdX"` as its model once `errors="replace"` is passed.
    2. Import `from pubrun.config import _section` at module level in `src/pubrun/capture/hardware.py` (never inline inside `get_hardware`, because `get_hardware` runs inside the background `pubrun-hw` thread and must not acquire Python's import lock). Have `get_hardware` read its section as `_section(_section(config, "capture"), "hardware")`, so a `capture` or `capture.hardware` value that is not a table means default settings. Today `[capture]` with `hardware = "x"` makes the section `failed` with `AttributeError`.
    3. Tests in `tests/test_hardware.py`, using the `fake_check_output(cmd, **kwargs)` pattern already in that file: a fake that decodes `b"GPU \xffX, 1024, 535.1\n"` with the passed `errors` value (and raises `UnicodeDecodeError` when `errors` is absent) yields one NVIDIA GPU whose model contains `"\ufffd"`; `get_hardware({"capture": "x"})` and `get_hardware({"capture": {"hardware": "x"}})` return a `capture_state` whose status is not `"failed"` (patch `_get_cpu_model`, `_get_total_memory_bytes`, and `_get_gpus` as the existing tests do, so no real command runs).
  - Execution state: pending

- [ ] E-06 Decode macOS `mount` output with `errors="replace"` in `src/pubrun/capture/filesystem.py` (`_mac_mount_table`); add a regression test to `tests/test_env_capture.py`.
  - Depends on: none
  - Expected outcome:
    1. The `subprocess.check_output(["mount"], text=True, ...)` call in `_mac_mount_table` gains `errors="replace"`. A review probe with a fake `mount` printing byte `0xff` in one mount point showed that today `_mac_mount_table` raises `UnicodeDecodeError`, which `get_filesystem` turns into a `failed` section for every path; with the change it returned `[("/", "apfs"), ("/Volumes/\ufffdx", "msdos")]`.
    2. `get_filesystem` reads no configuration, so no section guard is needed in this module.
    3. Test in `tests/test_env_capture.py`, next to `test_mac_mount_table_bypasses_active_subprocess_spy_and_handles_missing_module`: patch `subprocess.check_output` with a fake that decodes `b"/dev/disk1s1 on / (apfs, local)\n/dev/disk2 on /Volumes/\xffx (msdos, local)\n"` with the passed `errors` value (raising `UnicodeDecodeError` when `errors` is absent) and assert `_mac_mount_table()` returns both entries with `("/", "apfs")` first.
  - Execution state: pending

### Task group 4: Documentation and validation

- [ ] E-08 Update the documented contracts in `docs/configuration.md` and `docs/manifest.md`.
  - Depends on: E-01, E-07
  - Expected outcome:
    1. `docs/configuration.md` `[console]` table: mode values are case-insensitive; an unrecognized `capture_mode`, `jupyter_mode`, or `non_tty_mode` value turns console capture off and logs a warning; a `[console]` value that is not a table is ignored. In the `non_tty_mode` row, list `"standard"` and `"deep"` as accepted values beside `"inherit"`, `"off"`, and `"basic"`, matching the code.
    2. `docs/manifest.md` `console` section, the paragraph after the field table: add `"unavailable"` with detail `"console interceptor was not started"` for an interceptor stopped without being started.
    3. `docs/manifest.md` `capture` table, `console_capture_mode` row: the recorded value is lower-cased, and an unrecognized configured value is recorded as `"off"`.
    4. Write no em or en dashes (`—`, `–`) in any line added to `docs/configuration.md` or `docs/manifest.md` (user-facing prose contract).
    5. No change to `docs/cli.md` (`status`: "via lock-file Process Identifier (PID) liveness checks") or `docs/functional_spec.md`: both describe liveness at a level that already covers zombie detection. No change to the `peak_tree_cpu_percent` row in `docs/manifest.md`: an unreadable sample was never documented.
  - Execution state: pending

- [ ] E-05 Run the targeted randomized test suites and the three `mypy` platform checks.
  - Depends on: E-01, E-02, E-03, E-04, E-06, E-07, E-08
  - Expected outcome: `python -m pytest tests/test_capture.py tests/test_resources.py tests/test_runtime_safety.py tests/test_liveness.py tests/test_env_capture.py tests/test_hardware.py tests/test_exec_runner.py tests/test_capture_engines.py tests/test_capture_engine_bugs.py tests/test_platform_capture_seams.py tests/test_tracker_console_migration.py tests/test_hook_ownership_rollback.py tests/test_quality.py tests/test_status.py tests/test_reconcile_local.py tests/test_crash_diag.py tests/test_capture_isolation.py tests/test_full_mode.py tests/test_new_features.py tests/test_manifest_schema.py tests/test_tracker.py --no-cov -p randomly` exits `0`, and `mypy`, `mypy --platform win32`, and `mypy --platform darwin` each exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- All modules in `src/pubrun/capture/` are Python 3.8+ standard-library-only and run inside failure-isolated guards (`_safe_capture` in `src/pubrun/exec_wrapper/runner.py`, `try` blocks in `Run._bootstrap_engines`).
- `pubrun.config._section(cfg, key)` is the house guard for configuration sections that may not be tables; `Run.to_manifest_dict` already uses it for `console`.
- `src/pubrun/capture/liveness.py` stays conservative: a start time it cannot read, or a value it cannot compare, means "same process", because a false "dead" makes `pubrun status` close out a live run.
- `.github/workflows/ci.yml` runs `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
- Tests assert observable behavior and return values without code-pinning.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-15 | Low | Low (functionality) | QA / Software Engineer | `src/pubrun/capture/console.py` (`ConsoleInterceptor.start`, `stop`): a second `start()` opens a second pair of log files and stores the first tee as `original_stdout`, so after `stop()` `sys.stdout` is still a `TqdmSafeTee` (reproduced in review). `stop()` without `start()` reports `stdout.captured = True, status = "complete"`. Low because only direct users of the internal class reach it; `Run` starts once and stops after starting. |
| EC-16 | Medium | Low (functionality) | QA Engineer | `src/pubrun/capture/resources.py` (`_get_tree_cpu_jiffies_linux`): returns `0` instead of `-1` when no `/proc/<pid>/stat` parses, resetting `_last_tree_jiffies` to `0`, so the next sample spikes `peak_tree_cpu_percent` (reproduced in review: `28.0` for an idle tree). |
| EC-17 | Medium | Low (functionality) | QA Engineer | `src/pubrun/capture/resources.py` (`_get_cpu_percent_darwin`): omits `LC_ALL=C` when invoking `ps`. Owned by `mcm1er` E-06 (`COMPAT-05`) and `ohej4n` E-07 (`BUG-14`); not fixed here. |
| EC-18b | Medium | Low (functionality) | QA / Security Engineer | `src/pubrun/capture/liveness.py`: a Linux zombie passes `is_pid_alive` and `is_same_process` (reproduced in review; Medium). `is_same_process` with a `NaN` start time or tolerance returns `False`, a false "dead", but every in-repository caller filters non-finite values first (Low). `get_rss_bytes("self")` returns the caller's RSS; `-1`, `0`, and `True` already return `None` (Low). |
| EC-20 | Low | Low (functionality) | QA Engineer | `src/pubrun/capture/hardware.py` (seven `check_output(..., text=True)` calls in `_get_cpu_model`, `_get_total_memory_bytes`, `_get_gpus`) and `src/pubrun/capture/filesystem.py` (`_mac_mount_table`) decode with the strict locale codec, so one non-decodable byte discards the GPU list or fails the whole `filesystem` section (both reproduced in review). |
| EC-21 | Medium | Low (functionality) | QA Engineer | `src/pubrun/capture/console.py` (`resolve_console_mode`) chains `config.get("console", {}).get(...)`: `console = "standard"` in `.pubrun.toml` makes `pubrun exec` exit `1` with `AttributeError` (reproduced in review). An unrecognized mode value such as `"bogus"` or `"Basic"` produces a schema-invalid `capture.console_capture_mode` through both `pubrun.start()` and `run_exec` (reproduced in review). `src/pubrun/capture/hardware.py` (`get_hardware`) fails its section on a non-table `[capture.hardware]`. Sibling modules with the same chain are covered in Deferred. |
| EC-22 | Low | Low (functionality) | Software Engineer | `src/pubrun/capture/console.py` (`TqdmSafeTee`): the instance boolean `_in_error_log` drops other threads' `write()` calls, including the terminal passthrough, while one thread logs a log-write error (reproduced in review). The trailing `\r` teardown flush is owned by `ohej4n` E-06 (`BUG-15`). |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/capture/console.py` lifecycle (E-01):** return early from a repeated `start()`; report `unavailable` from `stop()` without `start()`; make the error-log guard thread-local.
2. **`src/pubrun/capture/console.py` and `src/pubrun/tracker.py` mode resolution (E-07):** read `[console]` through `_section`; normalize and validate the three mode keys; warn and use `"off"` for unknown values; record a schema-valid `capture.console_capture_mode`.
3. **`src/pubrun/capture/resources.py` (E-02):** return `-1` when no tree `stat` file parsed; update the one existing assertion that expected `0`.
4. **`src/pubrun/capture/liveness.py` (E-03):** treat Linux zombies (state `Z` or `X` with at most one thread) as dead; treat non-finite timestamps as inconclusive; validate PIDs in the three sampling helpers.
5. **`src/pubrun/capture/hardware.py` (E-04):** add `errors="replace"` to every strict `text=True` probe call; guard the configuration section.
6. **`src/pubrun/capture/filesystem.py` (E-06):** add `errors="replace"` to `_mac_mount_table`.
7. **Documentation (E-08):** update `docs/configuration.md` and `docs/manifest.md`.
8. **Validation (E-05):** run the twenty-one randomized test suites and three `mypy` platforms.

## Deferred / out of scope (with reason)

- **macOS `ps` under `LC_ALL=C` in `_get_cpu_percent_darwin` (`EC-17`):** not fixed here. Sibling plan `mcm1er` E-06 (`COMPAT-05`) makes exactly this change, and `ohej4n` E-07 (`BUG-14`) also lists it.
  - Carrier: mcm1er
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-compat-02-mcm1er-fix-windows-and-macos-capture-liveness-and-exec-resolution.ipd.md
- **Flushing a trailing `\r`-terminated console line at teardown (`EC-22` part):** not fixed here. Sibling plan `ohej4n` E-06 (`BUG-15`) adds a final-flush path used by `ConsoleInterceptor._cleanup_resources`.
  - Carrier: ohej4n
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-02-ohej4n-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md
- **Non-table `[capture]` subsections read by `git.py`, `host.py`, `process.py`, `python_runtime.py`, and `invocation.py` (`input_cfg`) (`EC-21` part):**
  - Carrier-Declined: no crash and no wrong record. A review probe with `capture = "x"` in `.pubrun.toml` gave `pubrun exec` exit code `0`; each affected engine raised `AttributeError` inside `_safe_capture` or the `Run._bootstrap_engines` guards and its section was recorded as `failed (bootstrap)`, which tells the user the configuration is wrong. Adding five more modules would push this plan well past the `IPD-Z603` size guidance. `environment.py` is owned by `piuxhc` E-04.
- **macOS zombie detection:**
  - Carrier-Declined: macOS has no `/proc`; reading the process state needs one `ps` subprocess per liveness check, which `pubrun status` runs for every listed run. On macOS a zombie keeps today's behavior (alive until its parent reaps it).
- **`CHANGELOG.md` is not edited here.**
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time, as sibling plans `hs7ist` and `piuxhc` also record.

## Scope check

- Over-scope: none. Each E-item traces to one finding row (EC-15 and EC-22 to E-01, EC-21 to E-07 and E-04, EC-16 to E-02, EC-18b to E-03, EC-20 to E-04 and E-06) or to the documentation they change (E-08).
- Under-scope: none after review. Review added `src/pubrun/tracker.py` (the recorded `console_capture_mode`), the two documents (E-08), and the domain test files; it removed the `LC_ALL` and trailing-`\r` work, carried by `mcm1er` and `ohej4n`, and `tests/test_resources.py` from Scope-Paths (that suite still runs in E-05, but the tree CPU tests live in `tests/test_env_capture.py`).

## Required tests / validation

1. Add the regression tests named in each E-item to its test file: E-01 to `tests/test_capture.py`; E-07 to `tests/test_new_features.py`, `tests/test_capture.py`, and `tests/test_exec_runner.py`; E-02 to `tests/test_env_capture.py` with the one-value change in `tests/test_runtime_safety.py`; E-03 to `tests/test_liveness.py`; E-04 to `tests/test_hardware.py`; E-06 to `tests/test_env_capture.py`. Every test calls the code and asserts returned values, stream identity, manifest fields validated against the schema, or log records.
2. Run the `python -m pytest` command in E-05.
3. Run `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
4. Report every skipped test as skipped, not as passed. The real-zombie test and the tree CPU tests are Linux-only.
5. Matrix validation: E-03 and E-06 are platform-dependent, and E-07 changes a manifest field value. The executor does not push. After a human pushes the Set, the CI matrix must pass before the Set is complete. Child `386ej4` owns whole-Set verification.

## Spec / documentation sync

E-08 changes two user-facing documents:

- `docs/configuration.md`: the `[console]` table (case-insensitive values, unknown values mean `"off"`, `non_tty_mode` accepted values).
- `docs/manifest.md`: the `console` section paragraph (`"unavailable"` for a never-started interceptor) and the `console_capture_mode` row.

`docs/cli.md`, `docs/functional_spec.md`, and the `peak_tree_cpu_percent` row need no change (E-08 item 5). The schema enums for `capture_mode` and `capture_state.status` do not change: every value this plan records is already in them. No `.spec.md` file is amended.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: pasted `git diff src/pubrun/capture/console.py` limited to the E-01 hunks, and pasted `pytest` output for the E-01 tests with test names showing: (1) double `start()` then `stop()` restores the original streams; (2) `stop()` without `start()` returns `captured False` and `"unavailable"`; (3) the other thread's write reaches the original stream while the first thread is inside `_handle_log_error`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: pasted `git diff src/pubrun/capture/resources.py tests/test_runtime_safety.py`, and pasted `pytest` output showing the new `TestTreeCpuCapture` test returns `0.0`, `0.0`, `50.0`, the all-unreadable direct test returns `-1`, and `test_resource_watcher_bounds_linux_rparen_and_windows_ctypes_cache` passes (or each test's skip line on a non-Linux host).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: pasted `git diff src/pubrun/capture/liveness.py`, and pasted `pytest` output for the E-03 tests showing: (1) the real zombie is reported not alive (or its skip line off Linux); (2) the faked `stat` line with state `Z` gives `False` for one thread and `True` for two; (3) `NaN` and infinite start time or tolerance return `True`; (4) the three helpers return `None` for `"self"`, `-1`, `0`, and `True`. Also paste the passing result line for `test_nonnumeric_expected_start_stays_conservative`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: pasted `git diff src/pubrun/capture/hardware.py`, and pasted `pytest` output for the E-04 tests showing the non-UTF-8 `nvidia-smi` fake yields one GPU whose model contains `"\ufffd"`, and both non-table configurations return a non-`failed` `capture_state`. Also paste the command `grep -n -A 2 "text=True" src/pubrun/capture/hardware.py` with its output showing `errors="replace"` on every `text=True` call.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: pasted final summary line (including randomized seed) of the `python -m pytest ... --no-cov -p randomly` command in E-05 with exit code `0` and the passed and skipped counts, plus the skip list; and the pasted final line of each of `mypy`, `mypy --platform win32`, and `mypy --platform darwin` with exit code `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: pasted `git diff src/pubrun/capture/filesystem.py`, and pasted `pytest` output showing the non-UTF-8 `mount` test returns both entries, plus the passing result line for `test_mac_mount_table_bypasses_active_subprocess_spy_and_handles_missing_module`.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: pasted `git diff src/pubrun/capture/console.py src/pubrun/tracker.py` limited to the E-07 hunks (showing `_preload_mod` and `sys.modules.get("pubrun.capture.console")` in `tracker.py`), and pasted `pytest` output for the E-07 tests showing: (1) non-table `[console]` resolves to `"off"`; (2) `"Standard "` resolves to `"standard"`; (3) each unknown key value resolves to `"off"` with a captured warning; (4) `non_tty_mode = "standard"` still resolves to `"standard"`; (5) the `pubrun.start()` manifests for `"bogus"` and `"Basic"` pass schema validation with the expected values; (6) `run_exec` with `console = "standard"` returns `0` and a schema-valid manifest. Also paste the passing result lines for the existing tests in `TestResolveConsoleMode` and `tests/test_full_mode.py`.
  - Observed evidence:
  - Result: pending

- [ ] V-08 validates E-08
  - Required evidence: pasted `git diff docs/configuration.md docs/manifest.md` showing the three changes listed in E-08 items 1 to 3. Also paste the command `git diff docs/configuration.md docs/manifest.md | grep -n "^+.*[–—]"` (or against `HEAD~1` after committing) showing empty output (exit code `1`), confirming no added line contains an em or en dash.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: Already scoped as Order 03 of Set `a1128-edge` (referenced by orchestrator `q0ncqb` and whole-Set verifier `386ej4`); 9 of 15 Scope-Paths are test and doc files, every E-item maps cleanly to one module or one doc/validation pass, and splitting would add coordination overhead across Set `a1128-edge` without improving clarity.

Execution contract (applies once a human approves):

1. **Open questions gate:** all open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** the declared scope is the fifteen paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization. Acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them. Report tests skipped on a platform as skipped.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit kvwplo -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize kvwplo`.
