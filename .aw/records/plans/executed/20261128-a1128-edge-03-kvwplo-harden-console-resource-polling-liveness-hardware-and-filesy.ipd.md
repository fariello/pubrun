# IPD: Harden console resource polling liveness hardware and filesystem edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/console.py, src/pubrun/tracker.py, src/pubrun/capture/resources.py, src/pubrun/capture/liveness.py, src/pubrun/capture/hardware.py, src/pubrun/capture/filesystem.py, docs/configuration.md, docs/manifest.md, tests/test_capture.py, tests/test_new_features.py, tests/test_exec_runner.py, tests/test_env_capture.py, tests/test_runtime_safety.py, tests/test_liveness.py, tests/test_hardware.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: medium
- Set: a1128-edge
- Order: 3
- Highest E allocated: 08
- Author: Antigravity
- Id: kvwplo

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: kvwplo verified (set a1128-edge, attempt 1).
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

- [x] E-01 Make `ConsoleInterceptor.start()` and `stop()` safe to call out of order, and make the `TqdmSafeTee` error-log guard thread-local, in `src/pubrun/capture/console.py`; add regression tests to `tests/test_capture.py`.
  - Depends on: none
  - Expected outcome:
    1. `ConsoleInterceptor.start()` returns `True` immediately when `self._started` is already `True`, before it resets any state or reads `sys.stdout`. Place the check after the existing `if self.mode == "off": return True`. A review probe showed that today a second `start()` stores the first tee as `original_stdout`, opens a second pair of log files, and leaves `sys.stdout` as a `TqdmSafeTee` after `stop()`. Sibling plan `561xy8` E-04 changes the `except` clause of the same function to `BaseException`; keep both changes.
    2. `ConsoleInterceptor.stop()` reads `was_started = self._started` after the cached-result check and before `_cleanup_resources()`. When `self._failed_detail is None`, `self.mode != "off"`, and `was_started` is `False`, it returns `capture_mode = self.mode`, `stdout`, `stderr`, and `combined` each `{"captured": False, "path": None, "lines_captured": None}`, and `capture_state = {"status": "unavailable", "detail": "console interceptor was not started"}`. Today it returns `captured: True` and `status: "complete"`. The failed-start and `mode == "off"` results stay as they are. `Run` never calls `stop()` without `start()` (`src/pubrun/tracker.py` `_bootstrap_engines`), so only direct users of the class see this result.
    3. `TqdmSafeTee.__init__` creates `self._error_guard = threading.local()` and removes the instance boolean `self._in_error_log`. `_handle_log_error`, `write`, and `flush` read the guard with `getattr(self._error_guard, "active", False)` and set `self._error_guard.active`. Create the attribute in `__init__`, because `TqdmSafeTee.__getattr__` forwards any missing attribute to the original stream. A review probe showed that today, while one thread is inside `_handle_log_error`, a `write()` from another thread is dropped even from the terminal.
    4. Tests in `tests/test_capture.py`:
       - Two `start()` calls followed by `stop()` leave `sys.stdout` and `sys.stderr` identical (`is`) to the objects that were current before the first `start()`, and the second `start()` leaves `interceptor.stdout_log` as the same object.
       - `ConsoleInterceptor(tmp_path, "basic").stop()` without `start()` returns `stdout["captured"] is False` and `capture_state["status"] == "unavailable"`, and creates no `stdout.log`.
       - A tee whose log file raises `OSError` on `write`, with `pubrun.capture.console.logger.debug` replaced by a function that starts a second thread, has it call `tee.write("other-thread\n")`, and joins it: the original stream (an `io.StringIO`) contains `"other-thread"`.
  - Execution state: performed

- [x] E-07 Make console mode resolution tolerate a non-table `[console]` section and unrecognized mode values in `src/pubrun/capture/console.py` (`resolve_console_mode`) and `src/pubrun/tracker.py` (`Run.to_manifest_dict`); add regression tests to `tests/test_new_features.py`, `tests/test_capture.py`, and `tests/test_exec_runner.py`.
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
  - Execution state: performed

### Task group 2: Resource polling and PID liveness

- [x] E-02 Report an all-unreadable Linux tree CPU sample as unavailable in `src/pubrun/capture/resources.py` (`_get_tree_cpu_jiffies_linux`); add regression tests to `tests/test_env_capture.py` and update `tests/test_runtime_safety.py`.
  - Depends on: none
  - Expected outcome:
    1. `_get_tree_cpu_jiffies_linux` sets `parsed_any = True` each time it adds a `utime + stime` pair, and returns `total if parsed_any else -1`. `_poll_tree_cpu` already ignores negative samples (`if jiffies >= 0:` guards both the percentage and the baseline update), so the baseline from the last readable sample is kept. A review probe showed that today an all-unreadable sample returns `0`, which resets `_last_tree_jiffies` to `0`, and the next readable sample reported `28.0` percent for an idle tree.
    2. A sample in which the root `stat` file parses but a child's does not still returns the partial sum, as today.
    3. Sibling plan `8uh9hj` E-05 collects Linux child PIDs once per sample and passes them into `_get_tree_cpu_jiffies_linux` via an optional keyword argument (keeping zero-argument calls intact); if that change has already landed at execution time, preserve its optional keyword parameter and apply the same `parsed_any` / `-1` rule on both the pre-collected and discovered-tree paths.
    4. Tests in `tests/test_env_capture.py` `TestTreeCpuCapture` (Linux-only, like the existing tests there): samples `1000`, `-1`, `1100` with `perf_counter` at `10.0`, `11.0`, `12.0` and `_clk_tck = 100` return `0.0`, `0.0`, `50.0` (100 jiffies over 2 seconds). A direct test with `builtins.open` raising `OSError` for every `/proc/.../stat` path asserts `_get_tree_cpu_jiffies_linux() == -1`.
    5. In `tests/test_runtime_safety.py` `test_resource_watcher_bounds_linux_rparen_and_windows_ctypes_cache`, step 4 (a `stat` file with no `)`) changes its expected value from `0` to `-1`, because that sample parses nothing. The test still proves the malformed file is skipped without raising.
  - Execution state: performed

- [x] E-03 Detect Linux zombies, treat non-finite timestamps as inconclusive, and validate PIDs in `src/pubrun/capture/liveness.py`; add regression tests to `tests/test_liveness.py`.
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
  - Execution state: performed

### Task group 3: Hardware and filesystem probes

- [x] E-04 Decode hardware probe output with `errors="replace"` and guard the `[capture.hardware]` section in `src/pubrun/capture/hardware.py`; add regression tests to `tests/test_hardware.py`.
  - Depends on: none
  - Expected outcome:
    1. Every `subprocess.check_output(..., text=True, ...)` call in `_get_cpu_model`, `_get_total_memory_bytes`, and `_get_gpus` that does not already pass `errors=` gains `errors="replace"`: the two `wmic` calls (`cpu get Name`, `OS get TotalVisibleMemorySize`), the two `sysctl` calls, the `nvidia-smi` call (`cmd, text=True, stderr=subprocess.DEVNULL, timeout=nvidia_timeout`), the `wmic path win32_VideoController` call, and the `system_profiler SPDisplaysDataType` call. Do not add `encoding="utf-8"` to them: `wmic` writes in the Windows code page, and forcing UTF-8 would change how its output is decoded today. The `lscpu`, `amd-smi`, and `rocm-smi` calls already pass `encoding="utf-8", errors="replace"` and stay as they are. A review probe with a fake `nvidia-smi` that printed byte `0xff` showed that `_get_gpus({})` returns `[]` today and returns the GPU with `"GPU \ufffdX"` as its model once `errors="replace"` is passed.
    2. Import `from pubrun.config import _section` at module level in `src/pubrun/capture/hardware.py` (never inline inside `get_hardware`, because `get_hardware` runs inside the background `pubrun-hw` thread and must not acquire Python's import lock). Have `get_hardware` read its section as `_section(_section(config, "capture"), "hardware")`, so a `capture` or `capture.hardware` value that is not a table means default settings. Today `[capture]` with `hardware = "x"` makes the section `failed` with `AttributeError`.
    3. Tests in `tests/test_hardware.py`, using the `fake_check_output(cmd, **kwargs)` pattern already in that file: a fake that decodes `b"GPU \xffX, 1024, 535.1\n"` with the passed `errors` value (and raises `UnicodeDecodeError` when `errors` is absent) yields one NVIDIA GPU whose model contains `"\ufffd"`; `get_hardware({"capture": "x"})` and `get_hardware({"capture": {"hardware": "x"}})` return a `capture_state` whose status is not `"failed"` (patch `_get_cpu_model`, `_get_total_memory_bytes`, and `_get_gpus` as the existing tests do, so no real command runs).
  - Execution state: performed

- [x] E-06 Decode macOS `mount` output with `errors="replace"` in `src/pubrun/capture/filesystem.py` (`_mac_mount_table`); add a regression test to `tests/test_env_capture.py`.
  - Depends on: none
  - Expected outcome:
    1. The `subprocess.check_output(["mount"], text=True, ...)` call in `_mac_mount_table` gains `errors="replace"`. A review probe with a fake `mount` printing byte `0xff` in one mount point showed that today `_mac_mount_table` raises `UnicodeDecodeError`, which `get_filesystem` turns into a `failed` section for every path; with the change it returned `[("/", "apfs"), ("/Volumes/\ufffdx", "msdos")]`.
    2. `get_filesystem` reads no configuration, so no section guard is needed in this module.
    3. Test in `tests/test_env_capture.py`, next to `test_mac_mount_table_bypasses_active_subprocess_spy_and_handles_missing_module`: patch `subprocess.check_output` with a fake that decodes `b"/dev/disk1s1 on / (apfs, local)\n/dev/disk2 on /Volumes/\xffx (msdos, local)\n"` with the passed `errors` value (raising `UnicodeDecodeError` when `errors` is absent) and assert `_mac_mount_table()` returns both entries with `("/", "apfs")` first.
  - Execution state: performed

### Task group 4: Documentation and validation

- [x] E-08 Update the documented contracts in `docs/configuration.md` and `docs/manifest.md`.
  - Depends on: E-01, E-07
  - Expected outcome:
    1. `docs/configuration.md` `[console]` table: mode values are case-insensitive; an unrecognized `capture_mode`, `jupyter_mode`, or `non_tty_mode` value turns console capture off and logs a warning; a `[console]` value that is not a table is ignored. In the `non_tty_mode` row, list `"standard"` and `"deep"` as accepted values beside `"inherit"`, `"off"`, and `"basic"`, matching the code.
    2. `docs/manifest.md` `console` section, the paragraph after the field table: add `"unavailable"` with detail `"console interceptor was not started"` for an interceptor stopped without being started.
    3. `docs/manifest.md` `capture` table, `console_capture_mode` row: the recorded value is lower-cased, and an unrecognized configured value is recorded as `"off"`.
    4. Write no em or en dashes (`—`, `–`) in any line added to `docs/configuration.md` or `docs/manifest.md` (user-facing prose contract).
    5. No change to `docs/cli.md` (`status`: "via lock-file Process Identifier (PID) liveness checks") or `docs/functional_spec.md`: both describe liveness at a level that already covers zombie detection. No change to the `peak_tree_cpu_percent` row in `docs/manifest.md`: an unreadable sample was never documented.
  - Execution state: performed

- [x] E-05 Run the targeted randomized test suites and the three `mypy` platform checks.
  - Depends on: E-01, E-02, E-03, E-04, E-06, E-07, E-08
  - Expected outcome: `python -m pytest tests/test_capture.py tests/test_resources.py tests/test_runtime_safety.py tests/test_liveness.py tests/test_env_capture.py tests/test_hardware.py tests/test_exec_runner.py tests/test_capture_engines.py tests/test_capture_engine_bugs.py tests/test_platform_capture_seams.py tests/test_tracker_console_migration.py tests/test_hook_ownership_rollback.py tests/test_quality.py tests/test_status.py tests/test_reconcile_local.py tests/test_crash_diag.py tests/test_capture_isolation.py tests/test_full_mode.py tests/test_new_features.py tests/test_manifest_schema.py tests/test_tracker.py --no-cov -p randomly` exits `0`, and `mypy`, `mypy --platform win32`, and `mypy --platform darwin` each exit `0`.
  - Execution state: performed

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

- [x] V-01 validates E-01
  - Required evidence: pasted `git diff src/pubrun/capture/console.py` limited to the E-01 hunks, and pasted `pytest` output for the E-01 tests with test names showing: (1) double `start()` then `stop()` restores the original streams; (2) `stop()` without `start()` returns `captured False` and `"unavailable"`; (3) the other thread's write reaches the original stream while the first thread is inside `_handle_log_error`.
  - Observed evidence:
    ```diff
    --- a/src/pubrun/capture/console.py
    +++ b/src/pubrun/capture/console.py
    @@ -109,15 +146,15 @@ class TqdmSafeTee:
             # (for example a logging handler bound to this stream) cannot deadlock.
             self._lock = threading.RLock()
             self._log_write_failed = False
    -        self._in_error_log = False
    +        self._error_guard = threading.local()

         def _handle_log_error(self, exc: BaseException) -> None:
             """Detach a failing log handle once and emit at most one bounded debug message."""
             was_failed = self._log_write_failed
             self._log_write_failed = True
             self.log_file = None
    -        if not was_failed and not self._in_error_log:
    -            self._in_error_log = True
    +        if not was_failed and not getattr(self._error_guard, "active", False):
    +            self._error_guard.active = True
                 try:
                     from pubrun.capture.redaction import format_safe_error_detail
                     logger.debug(
    @@ -127,7 +164,7 @@ class TqdmSafeTee:
                 except Exception:
                     pass
                 finally:
    -                self._in_error_log = False
    +                self._error_guard.active = False

         def write(self, data: str) -> int:
             """Write data to the original stream and the log file.
    @@ -135,7 +172,7 @@ class TqdmSafeTee:
             Carriage returns (``\r``) trigger a buffer squash to prevent
             progress bar redraws from bloating the log file.
             """
    -        if self._in_error_log:
    +        if getattr(self._error_guard, "active", False):
                 return len(data)
    @@ -306,7 +343,7 @@ class TqdmSafeTee:
             even when it ended with a deferred carriage return (``_pending_cr``) or
             when console recording is paused on the calling thread.
             """
    -        if self._in_error_log:
    +        if getattr(self._error_guard, "active", False):
                 return
    @@ -608,6 +645,8 @@ class ConsoleInterceptor:
             """
             if self.mode == "off":
                 return True
    +        if self._started:
    +            return True
    @@ -664,6 +703,7 @@ class ConsoleInterceptor:
             if self._cached_result is not None:
                 return copy.deepcopy(self._cached_result)

    +        was_started = self._started
             lines_out, lines_err, out_failed, err_failed = self._cleanup_resources()
             self._started = False
    @@ -699,6 +739,25 @@ class ConsoleInterceptor:
                     "combined": {"captured": False, "path": None, "lines_captured": None},
                     "capture_state": {"status": "complete"},
                 }
    +        elif not was_started:
    +            result = {
    +                "capture_mode": self.mode,
    +                "stdout": {
    +                    "captured": False,
    +                    "path": None,
    +                    "lines_captured": None,
    +                },
    +                "stderr": {
    +                    "captured": False,
    +                    "path": None,
    +                    "lines_captured": None,
    +                },
    +                "combined": {"captured": False, "path": None, "lines_captured": None},
    +                "capture_state": {
    +                    "status": "unavailable",
    +                    "detail": "console interceptor was not started",
    +                },
    +            }
             else:
    ```
    ```text
    tests/test_capture.py::TestConsoleInterceptor::test_double_start_then_stop_restores_original_streams PASSED [  8%]
    tests/test_capture.py::TestConsoleInterceptor::test_stop_without_start_reports_unavailable PASSED [ 10%]
    tests/test_capture.py::TestConsoleInterceptor::test_tee_error_log_guard_is_thread_local PASSED [ 11%]
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: pasted `git diff src/pubrun/capture/resources.py tests/test_runtime_safety.py`, and pasted `pytest` output showing the new `TestTreeCpuCapture` test returns `0.0`, `0.0`, `50.0`, the all-unreadable direct test returns `-1`, and `test_resource_watcher_bounds_linux_rparen_and_windows_ctypes_cache` passes (or each test's skip line on a non-Linux host).
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/capture/resources.py b/src/pubrun/capture/resources.py
    index 07b8193..4df9d4a 100644
    --- a/src/pubrun/capture/resources.py
    +++ b/src/pubrun/capture/resources.py
    @@ -495,6 +495,7 @@ def _get_tree_cpu_jiffies_linux(pid: Optional[int] = None) -> int:
         try:
             target_pid = os.getpid() if pid is None else pid
             total = 0
    +        parsed_any = False
             to_visit = [target_pid]
             visited = set()
             while to_visit:
    @@ -514,10 +515,11 @@ def _get_tree_cpu_jiffies_linux(pid: Optional[int] = None) -> int:
                         utime = int(fields[11])
                         stime = int(fields[12])
                         total += utime + stime
    +                    parsed_any = True
                 except (OSError, IndexError, ValueError):
                     continue
                 to_visit.extend(_get_linux_child_pids(p))
    -        return total
    +        return total if parsed_any else -1
         except Exception as e:
             logger.debug(f"pubrun failed Linux tree CPU poll: {e}")
             return -1
    diff --git a/tests/test_runtime_safety.py b/tests/test_runtime_safety.py
    index 8bc1784..e1281f1 100644
    --- a/tests/test_runtime_safety.py
    +++ b/tests/test_runtime_safety.py
    @@ -1205,7 +1205,7 @@ def test_resource_watcher_bounds_linux_rparen_and_windows_ctypes_cache(

         monkeypatch.setattr("builtins.open", _fake_open)
         monkeypatch.setattr(resources_mod, "_get_linux_child_pids", lambda pid: [])
    -    assert resources_mod._get_tree_cpu_jiffies_linux() == 0
    +    assert resources_mod._get_tree_cpu_jiffies_linux() == -1
    ```
    ```text
    tests/test_env_capture.py::TestTreeCpuCapture::test_tree_cpu_unreadable_sample_preserves_baseline PASSED [ 33%]
    tests/test_env_capture.py::TestTreeCpuCapture::test_tree_cpu_jiffies_all_unreadable_returns_minus_one PASSED [ 35%]
    tests/test_runtime_safety.py::test_resource_watcher_bounds_linux_rparen_and_windows_ctypes_cache PASSED [ 40%]
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: pasted `git diff src/pubrun/capture/liveness.py`, and pasted `pytest` output for the E-03 tests showing: (1) the real zombie is reported not alive (or its skip line off Linux); (2) the faked `stat` line with state `Z` gives `False` for one thread and `True` for two; (3) `NaN` and infinite start time or tolerance return `True`; (4) the three helpers return `None` for `"self"`, `-1`, `0`, and `True`. Also paste the passing result line for `test_nonnumeric_expected_start_stays_conservative`.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/capture/liveness.py b/src/pubrun/capture/liveness.py
    index b177c67..bcb15b9 100644
    --- a/src/pubrun/capture/liveness.py
    +++ b/src/pubrun/capture/liveness.py
    @@ -4,6 +4,7 @@ Cross-platform process liveness checking, RSS, and CPU queries.
     All functions use only the Python standard library.  Platform-specific
     branches handle Linux (/proc), macOS (ps), and Windows (ctypes/wmic).
     """
    +import math
     import ntpath
     import os
     import platform
    @@ -31,6 +32,27 @@ def _sysconf(name: str) -> int:
     # PID liveness
     # --------------------------------------------------------------------------

    +def _is_valid_pid(pid: Any) -> bool:
    +    """Return True if ``pid`` is a positive non-bool integer."""
    +    return isinstance(pid, int) and not isinstance(pid, bool) and pid > 0
    +
    +
    +def _is_linux_zombie(pid: int) -> bool:
    +    """Return True when ``/proc/<pid>/stat`` reports state Z/X with at most 1 thread."""
    +    try:
    +        with open(f"/proc/{pid}/stat", "r", encoding="utf-8", errors="replace") as f:
    +            stat_line = f.read()
    +        right_paren = stat_line.rfind(")")
    +        if right_paren == -1:
    +            return False
    +        fields = stat_line[right_paren + 2:].split()
    +        state = fields[0]
    +        num_threads = int(fields[17])
    +        return state in ("Z", "X") and num_threads <= 1
    +    except (OSError, IndexError, ValueError):
    +        return False
    +
    +
     def is_pid_alive(pid: int) -> bool:
         """Check if a process with the given PID exists.

    @@ -42,7 +64,7 @@ def is_pid_alive(pid: int) -> bool:
         # process the user can reach -- both return without raising, which would be
         # a false "alive" verdict. None/non-positive PIDs come from malformed or
         # foreign lock/manifest files. (IPD 20260705 EC-05.)
    -    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
    +    if not _is_valid_pid(pid):
             return False
         if _PLATFORM == "win32":
             return _is_pid_alive_windows(pid)
    @@ -50,15 +72,17 @@ def is_pid_alive(pid: int) -> bool:
             # Unix (Linux + macOS): signal 0 checks existence without killing.
             try:
                 os.kill(pid, 0)
    -            return True
             except ProcessLookupError:
                 return False
             except PermissionError:
    -            # Process exists but we don't own it -- still alive.
    -            return True
    +            # Process exists but we don't own it -- still alive unless zombie.
    +            pass
             except (OSError, OverflowError):
                 # OverflowError: an absurdly large PID from a corrupt dir name.
                 return False
    +        if _PLATFORM == "linux" and _is_linux_zombie(pid):
    +            return False
    +        return True


     def get_process_start_time(pid: int) -> Optional[float]:
    @@ -67,6 +91,8 @@ def get_process_start_time(pid: int) -> Optional[float]:
         Used to detect PID recycling: if the recorded start time doesn't match
         the actual process creation time, the PID was reused.
         """
    +    if not _is_valid_pid(pid):
    +        return None
         if _PLATFORM == "linux":
             return _get_start_time_linux(pid)
         elif _PLATFORM == "darwin":
    @@ -344,6 +370,12 @@ def is_same_process(
         # Only a readable start time that DIFFERS beyond tolerance is positive
         # mismatch evidence.
         try:
    +        if not (
    +            math.isfinite(actual_start)
    +            and math.isfinite(expected_start_utc)
    +            and math.isfinite(tolerance)
    +        ):
    +            return True
             return abs(actual_start - expected_start_utc) < tolerance
         except (TypeError, ValueError):
             # expected_start_utc was non-numeric (foreign/edited lock) -> can't
    @@ -357,6 +389,8 @@ def is_same_process(

     def get_rss_bytes(pid: int) -> Optional[int]:
         """Return current RSS (Resident Set Size) in bytes for the given PID."""
    +    if not _is_valid_pid(pid):
    +        return None
         if _PLATFORM == "linux":
             return _get_rss_linux(pid)
         elif _PLATFORM == "darwin":
    @@ -379,6 +413,8 @@ def get_cpu_percent(pid: int) -> Optional[float]:

         Note: This is a point-in-time estimate, not a sampled interval.
         """
    +    if not _is_valid_pid(pid):
    +        return None
         if _PLATFORM == "linux":
             return _get_cpu_linux(pid)
         elif _PLATFORM == "darwin":
    ```
    ```text
    tests/test_liveness.py::TestLivenessHardening::test_nonnumeric_expected_start_stays_conservative PASSED [ 52%]
    tests/test_liveness.py::TestLivenessHardening::test_nonfinite_timestamps_and_tolerance_stay_conservative PASSED [ 54%]
    tests/test_liveness.py::TestLivenessHardening::test_sampling_helpers_reject_invalid_pids PASSED [ 55%]
    tests/test_liveness.py::TestLivenessHardening::test_linux_zombie_stat_requires_single_thread PASSED [ 57%]
    tests/test_liveness.py::TestLivenessHardening::test_real_linux_zombie_is_reported_not_alive PASSED [ 59%]
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: pasted `git diff src/pubrun/capture/hardware.py`, and pasted `pytest` output for the E-04 tests showing the non-UTF-8 `nvidia-smi` fake yields one GPU whose model contains `"\ufffd"`, and both non-table configurations return a non-`failed` `capture_state`. Also paste the command `grep -n -A 2 "text=True" src/pubrun/capture/hardware.py` with its output showing `errors="replace"` on every `text=True` call.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/capture/hardware.py b/src/pubrun/capture/hardware.py
    index 3d4f1d8..c0bee20 100644
    --- a/src/pubrun/capture/hardware.py
    +++ b/src/pubrun/capture/hardware.py
    @@ -10,6 +10,8 @@ import sys
     import time
     from typing import Any, Dict, List, Optional

    +from pubrun.config import _section
    +
     logger = logging.getLogger("pubrun")

     _SYS_MODULES = sys.modules
    @@ -505,6 +507,7 @@ def _get_cpu_model(
                             out = subprocess.check_output(
                                 ["wmic", "cpu", "get", "Name"],
                                 text=True,
    +                            errors="replace",
                                 stderr=subprocess.DEVNULL,
                                 timeout=cmd_timeout,
                             )
    @@ -530,6 +533,7 @@ def _get_cpu_model(
                     out = subprocess.check_output(
                         ["sysctl", "-n", "machdep.cpu.brand_string"],
                         text=True,
    +                    errors="replace",
                         stderr=subprocess.DEVNULL,
                         timeout=cmd_timeout,
                     )
    @@ -612,6 +616,7 @@ def _get_total_memory_bytes(
                     out = subprocess.check_output(
                         ["wmic", "OS", "get", "TotalVisibleMemorySize"],
                         text=True,
    +                    errors="replace",
                         stderr=subprocess.DEVNULL,
                         timeout=cmd_timeout,
                     )
    @@ -626,6 +631,7 @@ def _get_total_memory_bytes(
                     out = subprocess.check_output(
                         ["sysctl", "-n", "hw.memsize"],
                         text=True,
    +                    errors="replace",
                         stderr=subprocess.DEVNULL,
                         timeout=cmd_timeout,
                     )
    @@ -669,7 +675,11 @@ def _get_gpus(

                 with _disable_spy_if_loaded():
                     out = subprocess.check_output(
    -                    cmd, text=True, stderr=subprocess.DEVNULL, timeout=nvidia_timeout
    +                    cmd,
    +                    text=True,
    +                    errors="replace",
    +                    stderr=subprocess.DEVNULL,
    +                    timeout=nvidia_timeout,
                     )

                 for line in out.splitlines():
    @@ -769,6 +779,7 @@ def _get_gpus(
                                     "/format:csv",
                                 ],
                                 text=True,
    +                            errors="replace",
                                 stderr=subprocess.DEVNULL,
                                 timeout=fallback_timeout,
                             )
    @@ -796,6 +807,7 @@ def _get_gpus(
                             out = subprocess.check_output(
                                 ["system_profiler", "SPDisplaysDataType"],
                                 text=True,
    +                            errors="replace",
                                 stderr=subprocess.DEVNULL,
                                 timeout=fallback_timeout,
                             )
    @@ -837,7 +849,7 @@ def get_hardware(config: Dict[str, Any]) -> Dict[str, Any]:
         Args:
             config: Resolved pubrun configuration.
         """
    -    hw_config_root = config.get("capture", {}).get("hardware", {})
    +    hw_config_root = _section(_section(config, "capture"), "hardware")
         depth = hw_config_root.get("depth", "basic")
    ```
    ```text
    tests/test_hardware.py::test_get_gpus_nvidia_replaces_non_utf8_bytes PASSED [ 61%]
    tests/test_hardware.py::test_get_hardware_tolerates_non_table_config_sections[cfg0] PASSED [ 62%]
    tests/test_hardware.py::test_get_hardware_tolerates_non_table_config_sections[cfg1] PASSED [ 64%]
    ```
    ```text
    $ grep -n -A 2 "text=True" src/pubrun/capture/hardware.py
    509:                            text=True,
    510-                            errors="replace",
    511-                            stderr=subprocess.DEVNULL,
    --
    535:                    text=True,
    536-                    errors="replace",
    537-                    stderr=subprocess.DEVNULL,
    --
    580:                    text=True,
    581-                    encoding="utf-8",
    582-                    errors="replace",
    --
    618:                    text=True,
    619-                    errors="replace",
    620-                    stderr=subprocess.DEVNULL,
    --
    633:                    text=True,
    634-                    errors="replace",
    635-                    stderr=subprocess.DEVNULL,
    --
    679:                    text=True,
    680-                    errors="replace",
    681-                    stderr=subprocess.DEVNULL,
    --
    718:                        text=True,
    719-                        encoding="utf-8",
    720-                        errors="replace",
    --
    746:                            text=True,
    747-                            encoding="utf-8",
    748-                            errors="replace",
    --
    781:                            text=True,
    782-                            errors="replace",
    783-                            stderr=subprocess.DEVNULL,
    --
    809:                            text=True,
    810-                            errors="replace",
    811-                            stderr=subprocess.DEVNULL,
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: pasted final summary line (including randomized seed) of the `python -m pytest ... --no-cov -p randomly` command in E-05 with exit code `0` and the passed and skipped counts, plus the skip list; and the pasted final line of each of `mypy`, `mypy --platform win32`, and `mypy --platform darwin` with exit code `0`.
  - Observed evidence:
    ```text
    $ python -m pytest tests/test_capture.py tests/test_resources.py tests/test_runtime_safety.py tests/test_liveness.py tests/test_env_capture.py tests/test_hardware.py tests/test_exec_runner.py tests/test_capture_engines.py tests/test_capture_engine_bugs.py tests/test_platform_capture_seams.py tests/test_tracker_console_migration.py tests/test_hook_ownership_rollback.py tests/test_quality.py tests/test_status.py tests/test_reconcile_local.py tests/test_crash_diag.py tests/test_capture_isolation.py tests/test_full_mode.py tests/test_new_features.py tests/test_manifest_schema.py tests/test_tracker.py --no-cov -p randomly -rs
    Using --randomly-seed=3207065872
    collected 835 items
    ======================== 835 passed in 78.29s (0:01:18) ========================
    (exit 0; 0 skipped on Linux, skip list empty)

    $ mypy
    Success: no issues found in 92 source files
    (exit 0)

    $ mypy --platform win32
    Success: no issues found in 92 source files
    (exit 0)

    $ mypy --platform darwin
    Success: no issues found in 92 source files
    (exit 0)
    ```
  - Result: pass

- [x] V-06 validates E-06
  - Required evidence: pasted `git diff src/pubrun/capture/filesystem.py`, and pasted `pytest` output showing the non-UTF-8 `mount` test returns both entries, plus the passing result line for `test_mac_mount_table_bypasses_active_subprocess_spy_and_handles_missing_module`.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/capture/filesystem.py b/src/pubrun/capture/filesystem.py
    index 419b420..e8c32b4 100644
    --- a/src/pubrun/capture/filesystem.py
    +++ b/src/pubrun/capture/filesystem.py
    @@ -239,7 +239,13 @@ def _mac_mount_table(timeout: float = 2.0) -> List[Tuple[str, str]]:
         import subprocess
         entries: List[Tuple[str, str]] = []
         with _disable_spy_if_loaded():
    -        out = subprocess.check_output(["mount"], text=True, stderr=subprocess.DEVNULL, timeout=timeout)
    +        out = subprocess.check_output(
    +            ["mount"],
    +            text=True,
    +            errors="replace",
    +            stderr=subprocess.DEVNULL,
    +            timeout=timeout,
    +        )
         for line in out.splitlines():
             # e.g. "/dev/disk1s1 on / (apfs, local, journaled)"
             if " on " not in line or "(" not in line:
    ```
    ```text
    tests/test_env_capture.py::test_mac_mount_table_bypasses_active_subprocess_spy_and_handles_missing_module PASSED [ 37%]
    tests/test_env_capture.py::test_mac_mount_table_replaces_non_utf8_bytes PASSED [ 38%]
    ```
  - Result: pass

- [x] V-07 validates E-07
  - Required evidence: pasted `git diff src/pubrun/capture/console.py src/pubrun/tracker.py` limited to the E-07 hunks (showing `_preload_mod` and `sys.modules.get("pubrun.capture.console")` in `tracker.py`), and pasted `pytest` output for the E-07 tests showing: (1) non-table `[console]` resolves to `"off"`; (2) `"Standard "` resolves to `"standard"`; (3) each unknown key value resolves to `"off"` with a captured warning; (4) `non_tty_mode = "standard"` still resolves to `"standard"`; (5) the `pubrun.start()` manifests for `"bogus"` and `"Basic"` pass schema validation with the expected values; (6) `run_exec` with `console = "standard"` returns `0` and a schema-valid manifest. Also paste the passing result lines for the existing tests in `TestResolveConsoleMode` and `tests/test_full_mode.py`.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/capture/console.py b/src/pubrun/capture/console.py
    index 68c7a58..1887064 100644
    --- a/src/pubrun/capture/console.py
    +++ b/src/pubrun/capture/console.py
    @@ -2,13 +2,17 @@ import sys
     import logging
     import threading
     from datetime import datetime, timezone
    -from typing import Iterable, TextIO, Dict, Any, Optional
    +from typing import Any, Collection, Dict, Iterable, Optional, TextIO
     from pathlib import Path

     from pubrun.capture.signals import finalization_lock
    +from pubrun.config import _section

     logger = logging.getLogger("pubrun")

    +_CONSOLE_MODES = ("off", "basic", "standard", "deep")
    +_NON_TTY_MODES = ("inherit", "off", "basic", "standard", "deep")
    +
    @@ -51,6 +55,15 @@ def _is_jupyter_kernel() -> bool:
             return False


    +def _normalize_console_mode(value: Any, allowed: Collection[str]) -> Optional[str]:
    +    """Return stripped, lower-cased ``value`` when it is a string in ``allowed``, else ``None``."""
    +    if isinstance(value, str):
    +        normalized = value.strip().lower()
    +        if normalized in allowed:
    +            return normalized
    +    return None
    +
    +
     def resolve_console_mode(config: Dict[str, Any], force_base: Optional[str] = None) -> str:
    @@ -66,24 +79,48 @@ def resolve_console_mode(config: Dict[str, Any], force_base: Optional[str] = Non
         Returns:
             The effective capture mode string ("off", "basic", "standard", "deep").
         """
    -    base_mode = force_base if force_base else config.get("console", {}).get("capture_mode", "off")
    +    console_cfg = _section(config, "console")
    +    raw_base = force_base if force_base else console_cfg.get("capture_mode", "off")
    +    base_mode = _normalize_console_mode(raw_base, _CONSOLE_MODES)
    +    if base_mode is None:
    +        logger.warning(
    +            "pubrun: unrecognized [console].capture_mode %r; falling back to 'off'",
    +            raw_base,
    +        )
    +        return "off"

         if base_mode == "off":
             return "off"

         # Jupyter override
         if _is_jupyter_kernel():
    -        jupyter_mode = config.get("console", {}).get("jupyter_mode", "off")
    +        raw_jupyter_mode = console_cfg.get("jupyter_mode", "off")
    +        jupyter_mode = _normalize_console_mode(raw_jupyter_mode, _CONSOLE_MODES)
    +        if jupyter_mode is None:
    +            logger.warning(
    +                "pubrun: unrecognized [console].jupyter_mode %r; falling back to 'off'",
    +                raw_jupyter_mode,
    +            )
    +            return "off"
             return jupyter_mode

         # Non-TTY override
         try:
    -        if not sys.stdout.isatty():
    -            non_tty_mode = config.get("console", {}).get("non_tty_mode", "inherit")
    -            if non_tty_mode != "inherit":
    -                return non_tty_mode
    +        is_non_tty = not sys.stdout.isatty()
         except Exception:
    -        pass  # isatty() can fail on broken streams; ignore
    +        is_non_tty = False  # isatty() can fail on broken streams; ignore
    +
    +    if is_non_tty:
    +        raw_non_tty_mode = console_cfg.get("non_tty_mode", "inherit")
    +        non_tty_mode = _normalize_console_mode(raw_non_tty_mode, _NON_TTY_MODES)
    +        if non_tty_mode is None:
    +            logger.warning(
    +                "pubrun: unrecognized [console].non_tty_mode %r; falling back to 'off'",
    +                raw_non_tty_mode,
    +            )
    +            return "off"
    +        if non_tty_mode != "inherit":
    +            return non_tty_mode

         return base_mode
    diff --git a/src/pubrun/tracker.py b/src/pubrun/tracker.py
    index 40fd9b5..adc2f34 100644
    --- a/src/pubrun/tracker.py
    +++ b/src/pubrun/tracker.py
    @@ -1477,6 +1477,7 @@ class Run:
                     import importlib as _importlib
                     for _preload_mod in (
                         "pubrun.core",
    +                    "pubrun.capture.console",
                         "pubrun.capture.redaction",
                         "pubrun.capture.signals",
                         "pubrun.capture.filesystem",
    @@ -2657,6 +2658,16 @@ class Run:
             core_cfg = _section(self.config, "core")
             events_cfg = _section(self.config, "events")
             console_cfg = _section(self.config, "console")
    +        console_mod: Any = sys.modules.get("pubrun.capture.console")
    +        if console_mod is None:
    +            from pubrun.capture import console as console_mod
    +        normalized_console_mode = (
    +            console_mod._normalize_console_mode(
    +                console_cfg.get("capture_mode", "off"),
    +                ("off", "basic", "standard", "deep"),
    +            )
    +            or "off"
    +        )
    @@ -2711,7 +2722,7 @@ class Run:
                     "output_base_dir": str(self.run_dir.parent),
                     "run_dir": str(self.run_dir),
                     "event_stream_enabled": events_cfg.get("enabled", False),
    -                "console_capture_mode": console_cfg.get("capture_mode", "off"),
    +                "console_capture_mode": normalized_console_mode,
    ```
    ```text
    tests/test_capture.py::TestConsoleInterceptor::test_unrecognized_and_mixed_case_console_capture_mode_manifests_pass_schema PASSED [ 13%]
    tests/test_new_features.py::TestResolveConsoleMode::test_jupyter_detected_returns_jupyter_mode PASSED [ 15%]
    tests/test_new_features.py::TestResolveConsoleMode::test_jupyter_override_to_standard PASSED [ 16%]
    tests/test_new_features.py::TestResolveConsoleMode::test_non_tty_override PASSED [ 18%]
    tests/test_new_features.py::TestResolveConsoleMode::test_non_tty_inherit PASSED [ 20%]
    tests/test_new_features.py::TestResolveConsoleMode::test_non_table_console_section_returns_off PASSED [ 22%]
    tests/test_new_features.py::TestResolveConsoleMode::test_case_insensitive_capture_mode_with_tty PASSED [ 23%]
    tests/test_new_features.py::TestResolveConsoleMode::test_unrecognized_console_modes_warn_and_return_off PASSED [ 25%]
    tests/test_new_features.py::TestResolveConsoleMode::test_non_tty_mode_standard_is_preserved PASSED [ 27%]
    tests/test_exec_runner.py::TestConsoleTeeGhostModeAndErrorCodes::test_non_table_console_and_bogus_capture_mode_produce_schema_valid_manifests PASSED [ 28%]
    tests/test_full_mode.py::TestConsoleModeCharacterization::test_default_off_is_off PASSED [ 66%]
    tests/test_full_mode.py::TestConsoleModeCharacterization::test_empty_config_is_off PASSED [ 67%]
    tests/test_full_mode.py::TestConsoleModeCharacterization::test_explicit_standard_is_standard PASSED [ 69%]
    tests/test_full_mode.py::TestConsoleModeCharacterization::test_standard_in_jupyter_downgrades PASSED [ 71%]
    tests/test_full_mode.py::TestConsoleModeCharacterization::test_standard_non_tty_inherit_stays_standard PASSED [ 72%]
    tests/test_full_mode.py::TestConsoleModeCharacterization::test_standard_non_tty_off_downgrades PASSED [ 74%]
    tests/test_full_mode.py::TestExistingModesConsoleOff::test_mode_default_console_off[auto] PASSED [ 76%]
    tests/test_full_mode.py::TestExistingModesConsoleOff::test_mode_default_console_off[noauto] PASSED [ 77%]
    tests/test_full_mode.py::TestExistingModesConsoleOff::test_mode_default_console_off[nopatch] PASSED [ 79%]
    tests/test_full_mode.py::TestExistingModesConsoleOff::test_mode_default_console_off[noconsole] PASSED [ 81%]
    tests/test_full_mode.py::TestExistingModesConsoleOff::test_mode_default_console_off[minimal] PASSED [ 83%]
    tests/test_full_mode.py::TestExistingModesConsoleOff::test_startup_console_section_is_pending_then_complete PASSED [ 84%]
    tests/test_full_mode.py::TestFullModeBehavior::test_mode_defined_with_force_console PASSED [ 86%]
    tests/test_full_mode.py::TestFullModeBehavior::test_force_base_forces_standard_over_config_off PASSED [ 88%]
    tests/test_full_mode.py::TestFullModeBehavior::test_force_base_still_respects_jupyter_guard PASSED [ 89%]
    tests/test_full_mode.py::TestFullModeBehavior::test_force_base_non_tty_off_downgrades PASSED [ 91%]
    tests/test_full_mode.py::TestFullModeBehavior::test_full_alias_exposes_full_api PASSED [ 93%]
    tests/test_full_mode.py::TestFullModeBehavior::test_full_wraps_console_end_to_end PASSED [ 94%]
    tests/test_full_mode.py::TestFullModeBehavior::test_env_selects_full PASSED [ 96%]
    tests/test_full_mode.py::TestFullModeBehavior::test_run_mode_full_wraps_child_console PASSED [ 98%]
    tests/test_full_mode.py::TestFullModeBehavior::test_run_mode_full_overrides_explicit_pubrun_minimal PASSED [100%]
    ```
  - Result: pass

- [x] V-08 validates E-08
  - Required evidence: pasted `git diff docs/configuration.md docs/manifest.md` showing the three changes listed in E-08 items 1 to 3. Also paste the command `git diff docs/configuration.md docs/manifest.md | grep -n "^+.*[–—]"` (or against `HEAD~1` after committing) showing empty output (exit code `1`), confirming no added line contains an em or en dash.
  - Observed evidence:
    ```diff
    diff --git a/docs/configuration.md b/docs/configuration.md
    index 50de01c..9449b77 100644
    --- a/docs/configuration.md
    +++ b/docs/configuration.md
    @@ -100,13 +100,13 @@ Controls import-time behavior. These settings determine what happens when `impor

     ### `[console]`

    -Controls interception and logging of stdout/stderr.
    +Controls interception and logging of stdout and stderr. Mode values are case-insensitive (leading and trailing whitespace is ignored). An unrecognized `capture_mode`, `non_tty_mode`, or `jupyter_mode` value logs a warning and turns console capture off (`"off"`). If `[console]` is not a TOML table, it is ignored and console capture stays `"off"`.

     | Key | Type | Default | Description |
     |---|---|---|---|
    -| `capture_mode` | string | `"off"` | `"off"` - no capture (default, zero-footprint); `"basic"` - tee stdout/stderr to text files; `"standard"` - tee with timestamps on each line; `"deep"` - reserved for future structured capture (currently same as standard). |
    -| `non_tty_mode` | string | `"inherit"` | Override capture behavior when stdout is not a TTY (piped or redirected): `"inherit"` (use the base mode as-is), `"off"`, or `"basic"`. Applies only when the base capture mode is not `"off"` (that is, `capture_mode` is not `"off"`, or `import pubrun.full` forces the base mode to `"standard"`). |
    -| `jupyter_mode` | string | `"off"` | Override capture behavior when running inside Jupyter/IPython. Default `"off"` auto-disables capture in notebooks; set to `"standard"` to keep capture active in Jupyter. Applies only when the base capture mode is not `"off"` (that is, `capture_mode` is not `"off"`, or `import pubrun.full` forces the base mode to `"standard"`). |
    +| `capture_mode` | string | `"off"` | `"off"` - no capture (default, zero-footprint); `"basic"` - tee stdout/stderr to text files; `"standard"` - tee with timestamps on each line; `"deep"` - reserved for future structured capture (currently same as standard). Values are case-insensitive; an unrecognized value logs a warning and resolves to `"off"`. |
    +| `non_tty_mode` | string | `"inherit"` | Override capture behavior when stdout is not a TTY (piped or redirected): `"inherit"` (use the base mode as-is), `"off"`, `"basic"`, `"standard"`, or `"deep"`. Values are case-insensitive; an unrecognized value logs a warning and resolves to `"off"`. Applies only when the base capture mode is not `"off"` (that is, `capture_mode` is not `"off"`, or `import pubrun.full` forces the base mode to `"standard"`). |
    +| `jupyter_mode` | string | `"off"` | Override capture behavior when running inside Jupyter/IPython: `"off"`, `"basic"`, `"standard"`, or `"deep"`. Default `"off"` auto-disables capture in notebooks; set to `"standard"` to keep capture active in Jupyter. Values are case-insensitive; an unrecognized value logs a warning and resolves to `"off"`. Applies only when the base capture mode is not `"off"` (that is, `capture_mode` is not `"off"`, or `import pubrun.full` forces the base mode to `"standard"`). |
    diff --git a/docs/manifest.md b/docs/manifest.md
    index f5a48f5..9dffd2b 100644
    --- a/docs/manifest.md
    +++ b/docs/manifest.md
    @@ -164,7 +164,9 @@ Console capture metadata.
     In the startup manifest (written before the run finishes) the `console` section is already
     self-describing: it carries the resolved `capture_mode` plus `capture_state.status = "pending"`. When
     the run finishes, `capture_state.status` is updated to `"complete"`, `"partial"` (with detail
    -`"console log write failed during execution"`), or `"failed"` (when the interceptor could not start).
    +`"console log write failed during execution"`), `"unavailable"` (with detail
    +`"console interceptor was not started"`, when a `ConsoleInterceptor` is stopped without being
    +started), or `"failed"` (when the interceptor could not start).
    @@ -583,7 +585,7 @@ Run-level capture metadata.
     | `output_base_dir` | string | The base output directory (e.g., `"./runs"`). |
     | `run_dir` | string | Full path to this run's directory. |
     | `event_stream_enabled` | bool | Whether `events.jsonl` was active. |
    -| `console_capture_mode` | string | The configured `[console].capture_mode` (default `"off"`), read before import-mode forcing (`full`, `noconsole`) and the Jupyter and non-TTY guards. The mode actually used is `console.capture_mode`. |
    +| `console_capture_mode` | string | The configured `[console].capture_mode` (default `"off"`), normalized to lower case, read before import-mode forcing (`full`, `noconsole`) and the Jupyter and non-TTY guards. An unrecognized configured value (or a non-table `[console]` section) is recorded as `"off"`. The mode actually used is `console.capture_mode`. |
    ```
    ```text
    $ git diff docs/configuration.md docs/manifest.md | grep -n "^+.*[–—]"
    (empty output; exit code 1)
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: Already scoped as Order 03 of Set `a1128-edge` (referenced by orchestrator `q0ncqb` and whole-Set verifier `386ej4`); 9 of 15 Scope-Paths are test and doc files, every E-item maps cleanly to one module or one doc/validation pass, and splitting would add coordination overhead across Set `a1128-edge` without improving clarity.

Execution contract (applies once a human approves):

1. **Open questions gate:** all open questions are resolved (zero open questions). This plan has no prerequisite plans.
2. **Scope fence:** the declared scope is the fifteen paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization. Acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them. Report tests skipped on a platform as skipped.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit kvwplo -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize kvwplo`.
