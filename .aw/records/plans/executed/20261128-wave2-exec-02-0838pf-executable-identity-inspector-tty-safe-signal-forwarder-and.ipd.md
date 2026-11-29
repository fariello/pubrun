# IPD: Executable identity inspector, TTY-safe signal forwarder, and pubrun exec runner engine

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `knwww5` requires a wrapper engine for arbitrary non-Python executables (Rust, C++, R, DuckDB, containers, and shell pipelines) that records a schema-valid manifest, captures executable identity, monitors process-tree Resident Set Size (RSS) and Central Processing Unit (CPU) usage, registers `--input` and `--output` files, enforces the `PUBRUN_PARENT_RUN_ID` double-tracking guard, and performs Teletypewriter (TTY)-safe signal forwarding without calling `start_new_session=True` on interactive TTYs. Order 01 (`ue4o74`) provides the schema contract, target Process Identifier (PID) `ResourceWatcher`, and Python boot guard, but no `pubrun.exec_wrapper` engine exists yet.
- Scope: Create the Python standard-library-only `src/pubrun/exec_wrapper/` package (`__init__.py`, `identity.py`, `signals.py`, `runner.py`), add `[capture.exec]` defaults and `PUBRUN_PARENT_RUN_ID` documentation to `src/pubrun/resources/default.toml`, and add behavioral unit and integration tests in `tests/test_exec_identity.py` and `tests/test_exec_runner.py`.
- Scope-Paths: src/pubrun/exec_wrapper/__init__.py, src/pubrun/exec_wrapper/identity.py, src/pubrun/exec_wrapper/signals.py, src/pubrun/exec_wrapper/runner.py, src/pubrun/resources/default.toml, tests/test_exec_identity.py, tests/test_exec_runner.py
- Item-Dependencies: executed:ue4o74
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Short-Description: Build stdlib-only pubrun.exec_wrapper engine with executable identity, container detection, TTY-safe signal forwarding, wait4 rusage floor, and --input/--output registration
- Work-Kind: feature
- Priority: high
- From-Backlog: knwww5
- Set: wave2-exec
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: 0838pf

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 0838pf verified (set wave2-exec, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006
- 2026-11-28 to-review (aw set): Authored review-ready child plan for Set wave2-exec from backlog item knwww5
- 2026-11-28 draft (Antigravity): created.

## Goal

Implement the complete, standard-library-only `pubrun.exec_wrapper` runtime engine so any non-Python or external command executes with accurate executable identity, target process-tree resource telemetry, `--input`/`--output` file provenance, `PUBRUN_PARENT_RUN_ID` double-tracking protection, and TTY-safe signal forwarding.

### Exec lifecycle and signal-forwarding flow

```mermaid
flowchart TD
    START["run_exec(command_args, inputs, outputs, ...)"] --> PREFLIGHT{"Executable resolved and runnable?"}
    PREFLIGHT -->|"Missing"| EXIT127["Print stderr error; return 127 (no run dir)"]
    PREFLIGHT -->|"No exec permission or dir"| EXIT126["Print stderr error; return 126 (no run dir)"]
    PREFLIGHT -->|"Yes"| GUARD{"PUBRUN_PARENT_RUN_ID set and not nested?"}
    GUARD -->|"Yes"| PASSTHRU["Warn to stderr; run via ExecSignalForwarder without duplicate run"]
    GUARD -->|"No"| SETUP["Create run dir (or Ghost Mode fallback on OSError), capture git/env/scheduler/identity, register --input and deferred --output"]
    SETUP --> SIGHAND["Install signal handlers before spawn"]
    SIGHAND --> TTY{"Interactive TTY?"}
    TTY -->|"Yes"| SPAWN_TTY["Spawn child with start_new_session=False and PUBRUN_PARENT_RUN_ID=<run_id>"]
    TTY -->|"No"| SPAWN_BATCH["Spawn child with start_new_session=True (POSIX) and PUBRUN_PARENT_RUN_ID=<run_id>"]
    SPAWN_TTY --> MONITOR["Start console tee threads (if enabled); write .pubrun.lock + startup manifest; start ResourceWatcher(root_pid=child.pid, scope=tree)"]
    SPAWN_BATCH --> MONITOR
    MONITOR --> WAIT["Wait via POSIX wait4 / Windows wait; forward signals safely; restore handlers in finally"]
    WAIT --> FINALIZE["Stop ResourceWatcher + rusage floor; join tee threads; finalize deferred outputs; write manifest.json; remove lock"]
    FINALIZE --> RETURN["Return child exit code (or 128 + signal)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Executable identity and container inspector

- [x] E-01 Create `src/pubrun/exec_wrapper/__init__.py` and `src/pubrun/exec_wrapper/identity.py` using only the Python standard library (Python 3.8+) and existing `pubrun.capture` helpers:
  - Implement `resolve_executable(cmd0: str) -> Tuple[Optional[str], Optional[int], Optional[str]]`:
    - Reject empty or whitespace-only `cmd0` with exit `127`.
    - When `cmd0` contains a path separator (`os.sep`, `os.altsep`, `/`, or `\`), inspect the filesystem path directly: return exit `127` if it does not exist, exit `126` if it is a directory or (on Portable Operating System Interface (POSIX)) lacks execute permission (`not os.access(path, os.X_OK)`), else return `(os.path.abspath(cmd0), None, None)`.
    - Otherwise resolve via `shutil.which(cmd0)`; when `None`, check `PATH` entries for a matching non-executable file or directory (returning exit `126` if found, else exit `127`).
  - Implement `inspect_executable(command_args: Sequence[str], config: Optional[Dict[str, Any]] = None, *, probe_version: bool = True) -> Dict[str, Any]` producing a schema-valid `$defs.executable_identity` dict (`ue4o74`, `additionalProperties: false`, `required: ["capture_state"]`):
    - Redact `command_args` first via `pubrun.capture.redaction.redact_argv`, and sanitize any extracted free-form strings (`shebang`, `version`, `container.image`) via `pubrun.capture.redaction._redact_diagnostic_message` (stripping control characters and bounding length to 200 characters) so no secret token ever reaches `invoked`, `shebang`, `version`, or `container`.
    - Record `invoked`, `path`, `real_path` (`os.path.realpath`), `basename` (`os.path.basename(resolved_path)` so symlinks such as `sh -> dash` or `singularity -> apptainer` keep their invoked command name for matching), `size_bytes`, `mtime`, and `ctime`.
    - Stream Secure Hash Algorithm 256-bit (SHA-256) in 64 kibibyte (KiB) chunks bounded by `[capture.exec].max_executable_hash_bytes` (default `67_108_864`, 64 mebibytes (MiB); `0` = uncapped); record `sha256_skipped` if the file exceeds the cap or is not a regular file.
    - Detect `format` from the first 256 bytes: `\x7fELF` -> `"elf"` (Executable and Linkable Format), Mach-O magic (`\xfe\xed\xfa\xce`, `\xfe\xed\xfa\xcf`, `\xce\xfa\xed\xfe`, `\xcf\xfa\xed\xfe`, `\xca\xfe\xba\xbe`) -> `"mach-o"`, `MZ` -> `"pe"` (Portable Executable), `#!` -> `"script"` (capturing trimmed, bounded, redacted `shebang`), else `"unknown"`.
    - Detect container invocations when `basename` (lowercased, `.exe` stripped) is in `{"docker", "podman", "apptainer", "singularity"}`: emit a schema-valid `container` dict matching `$defs.executable_identity.properties.container` (`runtime`, `subcommand`, `image`, `image_path`, `image_size_bytes`, `image_mtime`, `image_sha256`, `image_sha256_skipped`; `additionalProperties: false`). Parse `subcommand` (`run`, `exec`, `shell`, `instance`) and `image` from redacted `argv` (skipping known value-taking container flags such as `-e`, `--env`, `-v`, `--volume`, `-w`, `--workdir`, `--mount`, `--bind`, `-B`, `--name`, `--user`, `-u`, `-p`, `--publish`, `--network`, `--platform`, `--gpus`, `--entrypoint`); when `image` references an existing local regular file (such as an Apptainer `.sif` image), record `image_path`, `image_size_bytes`, `image_mtime`, and bounded `image_sha256` / `image_sha256_skipped`.
    - When `probe_version` is `True` and `[capture.exec].probe_version` is not `False`, run `[resolved_path, "--version"]` with `stdin=subprocess.DEVNULL`, `capture_output=True`, `timeout=2.0`, `LC_ALL=C`, and disabled `SubprocessSpy` if loaded **only** when the lowercased `basename` (`.exe` stripped) is in an explicit static allowlist of known read-only runtimes (`rscript`, `r`, `duckdb`, `julia`, `node`, `rustc`, `cargo`, `gcc`, `g++`, `clang`, `clang++`, `gfortran`, `docker`, `podman`, `apptainer`, `singularity`, `bash`, `zsh`, `sh`, `perl`, `ruby`, `java`, `go`, `python`, `python3`, `awk`, `gawk`, `make`, `cmake`, `snakemake`, `nextflow`). Never execute arbitrary user binaries during inspection. Decode output with `errors="replace"`, store the first non-empty stdout/stderr line (bounded to 200 characters and redacted), and degrade cleanly to `version = None` on `OSError`, `TimeoutExpired`, or empty output.
  - Implement `build_exec_invocation(command_args: Sequence[str], executable_info: Dict[str, Any], config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]` producing a schema-valid `$defs.invocation` dict with `entrypoint_type: "exec"`, redacted `argv`, `command_line`, `rerun_command` (`cd <shlex.quote(cwd)> && <shlex-quoted redacted_argv>` on POSIX or `cd <cwd>\n<subprocess.list2cmdline(redacted_argv)>` on Windows, with no `python` prefix), `working_directory`, `script: {}`, `executable: executable_info`, `inputs` (discovered from non-`[REDACTED]` tokens of `redacted_argv[1:]` honoring `[capture.inputs]`, matching `src/pubrun/capture/invocation.py` so secret flag values are never probed or leaked), and `capture_state`.
  - Keep `src/pubrun/exec_wrapper/__init__.py` lightweight and never imported from `pubrun/__init__.py` or import-mode modules so `import pubrun` pays zero import cost.
  - Depends on: none
  - Expected outcome: `inspect_executable` and `build_exec_invocation` produce schema-valid `invocation` and `executable` dicts for native binaries, scripts, R/DuckDB/Julia runtimes, and containers without executing arbitrary binaries.
  - Execution state: performed

### Task group 2: TTY-safe signal forwarding and POSIX `wait4` reaping

- [x] E-02 Create `src/pubrun/exec_wrapper/signals.py` implementing TTY-safe process spawning, signal forwarding, and child reaping:
  - Implement `is_interactive_tty() -> bool` checking `sys.stdin`, `sys.stdout`, and `sys.stderr` `.isatty()` defensively (returning `True` if any standard stream is an interactive TTY, handling closed or replaced streams without raising).
  - Implement `ExecSignalForwarder`:
    - Decide session isolation from `is_interactive_tty()` and `sys.platform`:
      - On POSIX when `is_interactive_tty()` is `True`: spawn with `start_new_session=False` so the child remains attached to the controlling terminal and foreground process group (preserving interactive prompts, `SIGWINCH`, Ctrl+Z job control, and native Ctrl+C delivery).
      - On POSIX when `is_interactive_tty()` is `False` (pipes, batch jobs, High-Performance Computing (HPC) schedulers): spawn with `start_new_session=True` so the child leads its own process group (`pgid == child.pid`) and signals reach its entire worker tree.
      - On Windows (`sys.platform == "win32"`): never pass `start_new_session=True`.
    - Install signal handlers on the main thread **BEFORE** calling `subprocess.Popen(...)` (avoiding a spawn-to-handler race window; buffering any signal received during spawn to forward once the child handle exists; tolerating `ValueError` when called off the main thread in tests) for available signals (`SIGINT`, `SIGTERM`, `SIGHUP`, `SIGUSR1`, `SIGUSR2` on POSIX; `SIGINT`, `SIGTERM`, `SIGBREAK` on Windows), and always restore every previous handler in a `finally` block.
    - Record every received signal (`signal`, `signal_name`, `timestamp_utc`, capped at `MAX_SIGNALS_RECORDED = 1000` with `signals_truncated`) into a schema-valid `signals_section` dict.
    - Signal forwarding behavior:
      - In POSIX own-session mode (`start_new_session=True`): forward every recorded signal (`SIGINT`, `SIGTERM`, `SIGHUP`, `SIGUSR1`, `SIGUSR2`) to the child process group via `os.killpg(child.pid, signum)` (falling back to `child.send_signal(signum)` on `ProcessLookupError`/`PermissionError`).
      - In POSIX interactive TTY mode (`start_new_session=False`):
        - For `SIGTERM`, `SIGHUP`, `SIGUSR1`, `SIGUSR2`: forward directly to `child.send_signal(signum)` (never `os.killpg` on the shared caller process group).
        - For `SIGINT`: on the first `SIGINT`, record it and let native foreground-group Ctrl+C delivery reach the child without sending a duplicate immediate `SIGINT`; on a second or subsequent `SIGINT` while the child is still alive, forward `SIGINT` to `child.send_signal(signal.SIGINT)`.
      - On Windows: forward `SIGTERM`/`SIGBREAK` via `child.terminate()` (without `CREATE_NEW_PROCESS_GROUP` so interactive Ctrl+C remains intact) and handle `KeyboardInterrupt` cleanly while waiting.
      - Never prematurely `SIGKILL` a child on `SIGUSR1`/`SIGUSR2` or a single `SIGTERM`, allowing HPC checkpoint handlers to finish cleanly.
    - Implement `wait_child(proc) -> ExecWaitResult`:
      - On POSIX (`hasattr(os, "wait4")`), if `proc.returncode is None`, reap `proc.pid` with `os.wait4(proc.pid, 0)` retrying on `InterruptedError` (`EINTR`) and falling back to `proc.wait()` (with `max_rss_bytes=None`, `cpu_time_seconds=None`) on `ChildProcessError` (`ECHILD`). Decode wait status with `os.WIFSIGNALED`/`os.WTERMSIG` (`-sig`) and `os.WIFEXITED`/`os.WEXITSTATUS` (`code`) (Python 3.8+ compatible), assign `proc.returncode` so `subprocess.Popen.__del__` emits zero warnings, and extract exact `max_rss_bytes` (`ru_maxrss * 1024` on Linux, `ru_maxrss` bytes on macOS) and `cpu_time_seconds` (`ru_utime + ru_stime`).
      - On Windows, call `proc.wait()` and return `max_rss_bytes=None`, `cpu_time_seconds=None`.
    - Translate wait status into `(exit_code, outcome, terminating_signal)`:
      - `returncode == 0`: `exit_code=0`, `outcome="completed"`, `terminating_signal=None`.
      - `returncode > 0`: `exit_code=returncode`, `outcome="interrupted"` if `(returncode == 130 and SIGINT received)` or `(returncode == 143 and SIGTERM received)` else `"failed"`, `terminating_signal=None`.
      - `returncode < 0` (POSIX signal `S = -returncode`): `terminating_signal=S`, `exit_code=128 + S`, `outcome="interrupted"` if `S` in `{SIGINT, SIGTERM, SIGHUP}` else `"failed"` (so `SIGKILL`/`SIGSEGV`/`SIGABRT`/`SIGPIPE` record `"failed"` for crash diagnostics), and append signal `S` to `signals_received` if not already recorded.
  - Depends on: none
  - Expected outcome: `ExecSignalForwarder` installs handlers before spawn, avoids `start_new_session=True` on interactive TTYs, forwards signals cleanly in both TTY and non-TTY modes, restores handlers deterministically, and returns exact POSIX `wait4` `rusage` and `128+N` exit codes.
  - Execution state: performed

### Task group 3: `pubrun exec` runner orchestration and default config

- [x] E-03 Create `src/pubrun/exec_wrapper/runner.py` and document `[capture.exec]` and `PUBRUN_PARENT_RUN_ID` in `src/pubrun/resources/default.toml`:
  - In `src/pubrun/resources/default.toml`:
    - List `PUBRUN_PARENT_RUN_ID` and `PUBRUN_ALLOW_NESTED` in the top environment-variable header comment.
    - Add `[capture.exec]` section with documented defaults: `max_executable_hash_bytes = 67108864` (64 MiB; `0` = uncapped) and `probe_version = true`.
  - In `src/pubrun/exec_wrapper/runner.py`, implement `run_exec(command_args: Sequence[str], *, inputs: Sequence[str] = (), outputs: Sequence[str] = (), output_dir: Optional[str] = None, group: Optional[str] = None, label: Optional[str] = None, console_mode: Optional[str] = None, resource_scope: str = "tree", sample_interval: Optional[float] = None, file_level: Optional[str] = None, nested: bool = False, probe_version: bool = True, quiet: bool = False) -> int` (aligned directly with `bfzzgp` Order 04):
    - Validate `command_args` is non-empty and run `resolve_executable(command_args[0])` before creating any run directory; print an error via `pubrun.report.output.error` and return `127` (not found) or `126` (permission denied / directory) without creating a run directory.
    - Check `parent_run_id = os.environ.get("PUBRUN_PARENT_RUN_ID", "").strip() or None`. When `parent_run_id` is set and neither `nested=True` nor truthy `PUBRUN_ALLOW_NESTED` is active: emit a stderr warning (unless `quiet=True`) naming `parent_run_id` and explaining `--nested`, then execute the command directly through `ExecSignalForwarder` (preserving TTY-safe signal forwarding and exact exit code) without creating a duplicate run directory.
    - Resolve configuration via `resolve_config(overrides)` applying explicit overrides (`core.output_dir`, `core.group`, `console.capture_mode`, `capture.resources.scope` defaulting to `"tree"`, `capture.resources.sample_interval_seconds`, `capture.file_io.level`, `capture.exec.probe_version`).
    - Construct a lightweight `_ExecRunRecord` object implementing the interface expected by `ArtifactWriter`, `ResourceWatcher`, `EventStream`, and `pubrun.capture.file_io`:
      - Keep `self.pid = os.getpid()` (the wrapper's PID, required by `src/pubrun/writer.py::ArtifactWriter.write_artifacts:341` fork guard so `write_artifacts()` does not silently return `False`), store the wrapped process PID separately in `self.child_pid: Optional[int] = None`, and initialize `_finalized = False`, `writer_overhead_seconds = 0.0`, `run_id`, `run_dir`, `output_base_dir`, `config`, `data_files`, `_data_files_lock`, `_pending_file_registrations`, `_pending_file_index`, `event_stream`, `to_manifest_dict()`, `_finalize_state()`, `_mark_finalization_end()`, and `_remove_lock_file()`.
      - Create `run_dir = base_dir / f"pubrun-{sanitized_exe}-{timestamp}-{wrapper_pid}-{run_id}"` with mode `0o700`; on unwritable directory (`OSError`), warn to stderr (Ghost Mode) and execute the child command directly via `ExecSignalForwarder` without crashing.
      - Capture static metadata reusing existing isolated engines: `get_git(config)`, `get_scheduler_info(config)`, `get_environment(config)`, `get_host(config)`, `get_hardware(config)`, `get_process_info(config)` (overriding `pid=self.child_pid`, `ppid=os.getpid()` once spawned so `process.user` and `capture_state` stay schema-valid), `get_filesystem(config, {"run_dir": str(run_dir), "output_dir": str(base_dir), "tmpdir": tempfile.gettempdir()})`, and `inspect_executable` + `build_exec_invocation`.
      - Set `manifest["python"]` and `manifest["packages"]` to `{"capture_state": {"status": "suppressed", "detail": "non-Python exec wrapper"}}` (never attributing the wrapper's Python interpreter or packages to the wrapped executable).
      - Populate schema-valid `run` (`run_id`, optional `parent_run_id` when nested, `group_id`, optional `run_label`, `library_version`, `library_commit`, `capture_state`) and `timing` (`started_at_utc`, `workload_started_at_utc`, `ended_at_utc`, `finalized_at_utc`, `workload_seconds`, `elapsed_seconds`, `startup_overhead_seconds`, `finalization_overhead_seconds`, `session_seconds`, `duration_clock="monotonic"`, `elapsed_basis="workload"`, `interval_scope="tracked_interval"`, `cpu_time_seconds` from POSIX `wait4` `rusage` when available, `capture_state`).
      - Register each `--input` path via `register_file_provenance(run_rec, path, role="input", level=file_level, registration_source="register_input")` before spawn, and each `--output` path via `register_file_provenance(run_rec, path, role="output", defer=True, level=file_level, registration_source="register_output")` before spawn so outputs are inspected and hashed post-execution.
      - Build `child_env = dict(os.environ)` with `child_env["PUBRUN_PARENT_RUN_ID"] = run_rec.run_id` (never mutating wrapper's `os.environ`).
      - Console capture: resolve effective mode via `resolve_console_mode(config)`. When `"off"` (default), spawn with `stdout=None, stderr=None, stdin=None` (direct file descriptor (FD) inheritance for transparent interactive TTYs) and record `console: {"capture_mode": "off", "capture_state": {"status": "suppressed"}}`. When `"basic"`, `"standard"`, or `"deep"`, spawn with `stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=None`, start both daemon tee threads **immediately after spawn (before `wait_child`)** to avoid pipe-buffer deadlocks, copy to `sys.stdout.buffer` / `sys.stderr.buffer` AND `stdout.log` / `stderr.log` (with `[YYYY-MM-DDTHH:MM:SS.mmmZ] ` line timestamps for `"standard"` / `"deep"`), join both reader threads with a bounded timeout after child exit, and record schema-valid `console` (`capture_mode`, `stdout`, `stderr` with bare filenames `"stdout.log"`/`"stderr.log"`, `encoding`, `line_timestamps`, `lines_captured`, and `capture_state`).
      - Spawn child via `ExecSignalForwarder` (with signal handlers installed before spawn), set `run_rec.child_pid = child.pid`, write `.pubrun.lock` atomically carrying every field required by `RunInfo._load_from_lock` (`pid=child.pid`, `wrapper_pid=os.getpid()`, `started_at_utc`, `script=executable_info["basename"]`, `run_id`, `hostname=platform.node()`, `git_commit`, `cwd`, redacted `argv=redacted_argv[1:]`, redacted `sys_argv=redacted_argv`, `exec_wrapper=True`, plus optional `scheduler`, `group_id`, `parent_run_id`) and startup `manifest.json` + `config.resolved.json`, register run root via `register_root(base_dir, source="auto", config=config)`, and start `ResourceWatcher(run_rec, ..., root_pid=child.pid, scope=resource_scope)` immediately after spawn (unless `[capture.resources].depth == "off"`, in which case record `resources: {"capture_state": {"status": "suppressed"}}`).
      - On child exit: record workload end anchor `t2`, stop `ResourceWatcher`, apply `record_rusage_floor(max_rss_bytes=wait_res.max_rss_bytes)`, join console tee threads (closing pipes in `finally`), call `finalize_pending_registrations(run_rec)`, close `EventStream`, write finalized `manifest.json` atomically via `ArtifactWriter` (which removes `.pubrun.lock`), and return `wait_res.exit_code`.
  - Depends on: E-01, E-02
  - Expected outcome: `run_exec` executes arbitrary commands end-to-end and writes a complete, schema-valid `manifest.json`, `config.resolved.json`, `events.jsonl`, and optional console logs with accurate exit codes.
  - Execution state: performed

### Task group 4: Behavioral unit and integration tests

- [x] E-04 Create `tests/test_exec_identity.py` testing executable identity inspection and invocation building:
  - Test `resolve_executable` for missing executable (`127`), directory or non-executable file (`126`), relative/absolute path, and `PATH` lookup.
  - Test binary format magic detection (`elf`, `mach-o`, `pe`, `script` with `#!` shebang, and `unknown`) using real temporary files in `tmp_path`.
  - Test SHA-256 digest computation and `sha256_skipped` when file size exceeds `[capture.exec].max_executable_hash_bytes`.
  - Test container invocation parsing for `docker run`, `podman run`, `apptainer exec`, and `singularity run` (including flags with values, secret `--env` redaction, credentialed image ref redaction, and local `.sif` file statting/hashing) validated against `schemas/manifest.schema.json`.
  - Test allowlisted `--version` probe (for example `python3` or `sh`) vs a custom executable script in `tmp_path` whose body writes a side-effect marker file: prove the arbitrary executable is **never** executed during `inspect_executable`.
  - Test `build_exec_invocation` produces `entrypoint_type="exec"`, redacted `argv`, redacted `inputs` (proving secret flag paths redacted to `[REDACTED]` are never leaked into `invocation.inputs`), non-Python `rerun_command`, and schema-valid output.
  - Depends on: E-01
  - Expected outcome: All tests in `tests/test_exec_identity.py` pass with exit `0`.
  - Execution state: performed

- [x] E-05 Create `tests/test_exec_runner.py` testing observable `run_exec` execution, resource tree telemetry, file registration, double-tracking guard, and TTY-safe signal forwarding:
  - Execute a real non-Python command (for example `/bin/sh -c ...` or compiled/script executable) via `run_exec`, validate the resulting `manifest.json` against `schemas/manifest.schema.json`, and assert `invocation.entrypoint_type == "exec"`, `invocation.executable.sha256` populated, `process.pid != os.getpid()`, `process.ppid == os.getpid()`, `python.capture_state.status == "suppressed"`, `packages.capture_state.status == "suppressed"`, and `status.outcome == "completed"` with `exit_code == 0` (proving `ArtifactWriter` fork guard did not suppress manifest writing).
  - Verify live `.pubrun.lock` contents while a child is running: inspect the lock file during execution and assert `pid == child_pid`, `wrapper_pid == os.getpid()`, `started_at_utc` numeric, `script` non-empty, `run_id`, `hostname`, `exec_wrapper is True`, redacted `argv`/`sys_argv`, and `RunInfo(run_dir).status == "running"`.
  - Verify process-tree RSS/CPU monitoring (`resources.scope == "tree"`, `peak_tree_rss_bytes >= peak_rss_bytes > 0`) on a command that spawns a child worker process, and verify `wait4` `rusage` floor + `timing.cpu_time_seconds` on a fast short-lived command (POSIX).
  - Verify `--input` and `--output` registration (`file_level="hash"`): pre-run input SHA-256 recorded in `data_files.inputs`, post-run newly created and overwritten output SHA-256 recorded in `data_files.outputs`, and missing output recorded honestly as `entry_type == "missing"`.
  - Verify `PUBRUN_PARENT_RUN_ID` double-tracking guard:
    - Wrapping a Python script containing `import pubrun` produces **exactly one** run directory (from `run_exec`, zero duplicate auto-started runs), while the child sees `PUBRUN_PARENT_RUN_ID == <parent_run_id>`.
    - Calling `run_exec` when `PUBRUN_PARENT_RUN_ID` is already set warns and executes without creating a duplicate run; passing `nested=True` creates a second run with `manifest["run"]["parent_run_id"] == <outer_run_id>`.
  - Verify TTY-safe signal forwarding:
    - Assert `start_new_session=False` is passed to `subprocess.Popen` when `is_interactive_tty()` returns `True`, and `start_new_session=True` on POSIX when `is_interactive_tty()` returns `False`.
    - Run a real subprocess in non-TTY mode, send `SIGTERM` and `SIGUSR1` (POSIX), verify forwarding reaches the child (and its descendant in the process group), verify `signals.signals_received` records the signal, verify `status.outcome` and `128+N` exit code, and verify previous signal handlers are restored afterward.
  - Verify console capture `off` (default, no log files) vs `standard` (tees high-volume > 128 KiB stdout/stderr without deadlocking and writes timestamped `stdout.log`/`stderr.log`), Ghost Mode fallback on unwritable `output_dir`, and exit codes `127` / `126` for missing / non-executable commands with zero run directories created.
  - Depends on: E-03
  - Expected outcome: All tests in `tests/test_exec_runner.py` pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/capture/file_io.py::register_file_provenance` and `finalize_pending_registrations` already support `role="input"`, `role="output"` with `defer=True`, hashing budgets, and remote URIs, and enforce `registration_source` values matching `schemas/manifest.schema.json`.
- `src/pubrun/writer.py::ArtifactWriter` enforces a fork guard (`getattr(self.run, "pid", os.getpid()) != os.getpid()`) before writing artifacts, handles atomic JSON writes, durability policies, `config.resolved.json` serialization, and `.pubrun.lock` removal after `manifest.json` lands on disk; `_ExecRunRecord.pid` must therefore stay `os.getpid()` while recording `child_pid` into `manifest["process"]["pid"]` and `.pubrun.lock`.
- `src/pubrun/status.py::RunInfo._load_from_lock` requires `pid`, `started_at_utc`, `script`, `run_id`, `hostname`, `git_commit`, `cwd`, `argv`, and `sys_argv` in `.pubrun.lock` to classify live running processes accurately (missing `started_at_utc` forces `STATUS_CRASHED`).
- `src/pubrun/capture/console.py::resolve_console_mode` resolves `[console].capture_mode` with non-TTY and Jupyter safety overrides, and `TqdmSafeTee` formats standard-mode UTC line timestamps as `[YYYY-MM-DDTHH:MM:SS.mmmZ] `.
- `tests/test_report_subpackage_integrity.py` asserts every top-level subpackage under `src/pubrun/` is importable across all six import modes and that non-host modules are not eagerly imported on `import pubrun`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `EX-04` | tty-safety; signal-handling | High | Medium (`process-group-semantics`) | Systems Engineer | Using `start_new_session=True` unconditionally breaks interactive TTY programs (`duckdb`, `R`, `docker -it`, prompts) via `SIGTTIN`/`SIGTTOU` and detached foreground groups; branching on `is_interactive_tty()` preserves interactive TTYs while keeping process-group signal forwarding on batch/HPC runs. |
| `EX-05` | safety; executable-probing | High | Low (`static-allowlist`) | Security Engineer | Running `<cmd> --version` against an unknown user binary can trigger unintended side effects or hangs; restricting version probes to a static allowlist of known read-only runtimes plus magic-byte/SHA-256 inspection keeps inspection completely side-effect-free. |
| `EX-06` | provenance-honesty | Medium | Low (`suppressed-sections`) | Researcher | Recording the wrapper's own Python runtime and packages in a `pubrun exec` manifest would misattribute dependencies to Rust/C++/R/DuckDB workloads; marking `python` and `packages` as `suppressed` keeps provenance truthful. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/exec_wrapper/__init__.py`, `src/pubrun/exec_wrapper/identity.py`): Build executable resolution, magic-byte format detection, bounded SHA-256 hashing, container metadata parsing, allowlisted version probing, and `invocation` construction.
2. `E-02` (`src/pubrun/exec_wrapper/signals.py`): Build TTY-aware `ExecSignalForwarder` (`start_new_session=False` on interactive TTYs, `start_new_session=True` + `os.killpg` on POSIX non-TTY), POSIX `os.wait4` reaping, and `128+N` exit-status mapping.
3. `E-03` (`src/pubrun/exec_wrapper/runner.py`, `src/pubrun/resources/default.toml`): Build `run_exec` integrating `ResourceWatcher(root_pid=...)`, `--input`/`--output` registration, `PUBRUN_PARENT_RUN_ID` propagation and guard, optional console teeing, and `ArtifactWriter`, plus `[capture.exec]` defaults.
4. `E-04` (`tests/test_exec_identity.py`): Add unit tests for executable identity, container parsing, allowlisted probing, and redaction.
5. `E-05` (`tests/test_exec_runner.py`): Add integration tests for `run_exec`, schema conformance, tree RSS/CPU, file registration, double-tracking guard, and TTY-safe signal forwarding.

## Deferred / out of scope (with reason)

- Downstream `status`, `show`, `inspect`/reproducibility, and `methods` display updates for `entrypoint_type == "exec"` manifests are owned by Order 03 (`hnzvdb`).
  - Carrier: hnzvdb
- CLI subcommand registration (`pubrun exec` in `src/pubrun/__main__.py`), documentation updates, and whole-Set verification are owned by Order 04 (`bfzzgp`).
  - Carrier: bfzzgp
- Intercepting file opens inside non-Python binaries via `strace`, `ptrace`, or `LD_PRELOAD` is excluded because backlog item `knwww5` specifies explicit `--input`/`--output` registration and zero-privilege portability.
  - Carrier-Declined: Privilege, portability, and performance constraints exclude `ptrace`/`LD_PRELOAD` interception; explicit `--input`/`--output` registration satisfies `knwww5`.

## Scope check

- Over-scope: none. Every module and test directly implements the `pubrun exec` wrapper engine required by backlog item `knwww5`.
- Under-scope: none. Manifest recording, executable identity, tree RSS/CPU, `--input`/`--output` registration, `PUBRUN_PARENT_RUN_ID` double-tracking guard, and TTY-safe signal forwarding are all implemented and verified.

## Required tests / validation

1. `python3 -m pytest tests/test_exec_identity.py tests/test_exec_runner.py tests/test_exec_foundation.py tests/test_manifest_schema.py tests/test_config.py tests/test_report_subpackage_integrity.py -v` (plus `-p randomly` on `tests/test_exec_identity.py tests/test_exec_runner.py` when `pytest-randomly` is installed)
2. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
3. `python3 scripts/sanitize_paths.py --check --all`

## Spec / documentation sync

- Default configuration template updated in `E-03` (`src/pubrun/resources/default.toml`). User-facing and technical documentation (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `docs/manifest.md`, `README.md`) is updated in Order 04 (`bfzzgp`).

## Open questions

None. All file registration, atomic writer, lock-file, redaction, schema, and configuration contracts are verified in the repository and Order 01 (`ue4o74`).

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_identity.py -v` exiting `0`, demonstrating `src/pubrun/exec_wrapper/identity.py::resolve_executable`, `inspect_executable`, and `build_exec_invocation` (`E-01`) handle magic-byte detection, bounded SHA-256, container parsing, allowlisted-only version probes, and secret redaction (including `invocation.inputs`).
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_exec_identity.py -v
    collected 27 items
    tests/test_exec_identity.py::TestResolveExecutable::test_empty_and_whitespace_return_127 PASSED [  3%]
    tests/test_exec_identity.py::TestResolveExecutable::test_missing_path_returns_127 PASSED [  7%]
    tests/test_exec_identity.py::TestResolveExecutable::test_directory_path_returns_126 PASSED [ 11%]
    tests/test_exec_identity.py::TestResolveExecutable::test_non_executable_file_path_returns_126 PASSED [ 14%]
    tests/test_exec_identity.py::TestResolveExecutable::test_relative_and_absolute_executable_paths PASSED [ 18%]
    tests/test_exec_identity.py::TestResolveExecutable::test_path_lookup_success_and_missing PASSED [ 22%]
    tests/test_exec_identity.py::TestResolveExecutable::test_path_lookup_non_executable_returns_126 PASSED [ 25%]
    tests/test_exec_identity.py::TestInspectExecutableFormatsAndHashing::test_script_shebang_detection_and_redaction PASSED [ 59%]
    tests/test_exec_identity.py::TestInspectExecutableFormatsAndHashing::test_sha256_cap_skips_oversized_binary_and_zero_uncaps PASSED [ 62%]
    tests/test_exec_identity.py::TestInspectExecutableFormatsAndHashing::test_symlink_preserves_invoked_basename_while_resolving_real_path PASSED [ 66%]
    tests/test_exec_identity.py::TestContainerInspection::test_docker_run_skips_value_flags_and_redacts_secrets PASSED [ 70%]
    tests/test_exec_identity.py::TestContainerInspection::test_podman_run_redacts_credentialed_image_ref PASSED [ 74%]
    tests/test_exec_identity.py::TestContainerInspection::test_apptainer_exec_local_sif_file_stat_and_hash PASSED [ 77%]
    tests/test_exec_identity.py::TestVersionProbingSafety::test_allowlisted_runtime_version_probe_succeeds PASSED [ 81%]
    tests/test_exec_identity.py::TestVersionProbingSafety::test_arbitrary_user_binary_is_never_executed_during_inspection PASSED [ 85%]
    tests/test_exec_identity.py::TestBuildExecInvocation::test_build_exec_invocation_schema_redaction_and_inputs PASSED [ 88%]
    tests/test_exec_identity.py::TestBuildExecInvocation::test_empty_and_unresolved_commands_degrade_to_schema_valid_dicts PASSED [ 92%]
    tests/test_exec_identity.py::TestBuildExecInvocation::test_container_instance_start_and_double_dash_parsing PASSED [ 96%]
    tests/test_exec_identity.py::TestBuildExecInvocation::test_build_exec_invocation_honors_input_md5_cap_and_ignore_extensions PASSED [100%]
    ============================== 27 passed in 4.73s ==============================
    exit 0
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_runner.py -v` and Command 2 (three-platform `mypy`) exiting `0`, demonstrating `src/pubrun/exec_wrapper/signals.py::ExecSignalForwarder` (`E-02`) installs handlers before spawn, avoids `start_new_session=True` on interactive TTYs, forwards signals cleanly in non-TTY and TTY modes, restores handlers, and reaps via POSIX `wait4`.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_exec_runner.py -v
    collected 19 items
    tests/test_exec_runner.py::TestTtySafeSignalForwarding::test_start_new_session_branches_on_is_interactive_tty PASSED [ 42%]
    tests/test_exec_runner.py::TestTtySafeSignalForwarding::test_interactive_tty_sigint_and_sigterm_never_call_killpg PASSED [ 47%]
    tests/test_exec_runner.py::TestTtySafeSignalForwarding::test_non_tty_sigusr1_and_sigterm_forward_to_process_group_and_restore_handlers PASSED [ 52%]
    tests/test_exec_runner.py::TestSignalForwarderEdgeCases::test_is_interactive_tty_handles_true_false_and_broken_streams PASSED [ 84%]
    tests/test_exec_runner.py::TestSignalForwarderEdgeCases::test_buffered_signals_during_spawn_and_status_translation PASSED [ 89%]
    tests/test_exec_runner.py::TestSignalForwarderEdgeCases::test_wait_child_retries_eintr_and_falls_back_on_echild PASSED [ 94%]
    tests/test_exec_runner.py::TestSignalForwarderEdgeCases::test_signals_truncation_respects_cap PASSED [100%]
    ============================== 19 passed in 4.06s ==============================
    exit 0

    $ python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun
    Success: no issues found in 86 source files
    Success: no issues found in 86 source files
    Success: no issues found in 86 source files
    exit 0
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_runner.py tests/test_config.py -v` exiting `0`, demonstrating `src/pubrun/exec_wrapper/runner.py::run_exec` (`E-03`) writes schema-valid manifests (with `ArtifactWriter` fork guard satisfied and complete live `.pubrun.lock` fields), tree RSS/CPU, `--input`/`--output` provenance, `PUBRUN_PARENT_RUN_ID` guard, deadlock-free console teeing, and `[capture.exec]` defaults in `src/pubrun/resources/default.toml`.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_exec_runner.py tests/test_config.py -v
    collected 62 items
    tests/test_exec_runner.py::TestDefaultConfigExecSection::test_capture_exec_defaults PASSED [  1%]
    tests/test_exec_runner.py::TestRunExecEndToEnd::test_real_non_python_command_produces_schema_valid_manifest PASSED [  3%]
    tests/test_exec_runner.py::TestRunExecEndToEnd::test_live_lock_file_and_run_info_while_child_running PASSED [  4%]
    tests/test_exec_runner.py::TestRunExecEndToEnd::test_tree_rss_monitoring_and_fast_command_wait4_rusage_floor PASSED [  6%]
    tests/test_exec_runner.py::TestRunExecEndToEnd::test_input_and_deferred_output_file_provenance_registration PASSED [  8%]
    tests/test_exec_runner.py::TestParentRunDoubleTrackingGuard::test_wrapping_python_script_with_import_pubrun_creates_single_run PASSED [  9%]
    tests/test_exec_runner.py::TestParentRunDoubleTrackingGuard::test_run_exec_passthrough_when_parent_set_and_nested_override PASSED [ 11%]
    tests/test_exec_runner.py::TestConsoleTeeGhostModeAndErrorCodes::test_console_standard_tees_high_volume_stdout_and_stderr_without_deadlock PASSED [ 17%]
    tests/test_exec_runner.py::TestConsoleTeeGhostModeAndErrorCodes::test_ghost_mode_fallback_on_unwritable_output_dir PASSED [ 19%]
    tests/test_exec_runner.py::TestConsoleTeeGhostModeAndErrorCodes::test_missing_and_non_executable_commands_return_127_and_126_with_zero_runs PASSED [ 20%]
    tests/test_exec_runner.py::TestConsoleTeeGhostModeAndErrorCodes::test_empty_command_returns_127_and_basic_console_has_no_timestamps PASSED [ 22%]
    tests/test_exec_runner.py::TestConsoleTeeGhostModeAndErrorCodes::test_allow_nested_env_and_suppressed_resources_depth PASSED [ 24%]
    ============================== 62 passed in 4.04s ==============================
    exit 0
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_identity.py -v` (and `-p randomly` when `pytest-randomly` is installed) confirming every identity, container, redaction, and non-execution safety test passes with exit `0`.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_exec_identity.py -v
    collected 27 items
    ============================== 27 passed in 4.73s ==============================
    exit 0

    $ python3 -m pytest tests/test_exec_identity.py tests/test_exec_runner.py -v -p randomly --cov=src/pubrun/exec_wrapper --cov-report=term-missing
    Using --randomly-seed=1240630082
    collected 46 items
    TOTAL 1171 251 79%
    ============================== 46 passed in 7.16s ==============================
    exit 0
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted runner output of Commands 1, 2, and 3 from `## Required tests / validation` confirming `tests/test_exec_runner.py`, `tests/test_report_subpackage_integrity.py`, three-platform `mypy`, and `scripts/sanitize_paths.py --check --all` all exit `0`.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_exec_identity.py tests/test_exec_runner.py tests/test_exec_foundation.py tests/test_manifest_schema.py tests/test_config.py tests/test_report_subpackage_integrity.py -v
    collected 209 items
    ============================= 209 passed in 43.76s =============================
    exit 0

    $ python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun
    Success: no issues found in 86 source files
    Success: no issues found in 86 source files
    Success: no issues found in 86 source files
    exit 0

    $ python3 scripts/sanitize_paths.py --check --all
    exit 0
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until `ue4o74` is executed and explicit human approval is recorded (`aw ipd set approved 0838pf --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/exec_wrapper/__init__.py`, `src/pubrun/exec_wrapper/identity.py`, `src/pubrun/exec_wrapper/signals.py`, `src/pubrun/exec_wrapper/runner.py`, `src/pubrun/resources/default.toml`, `tests/test_exec_identity.py`, `tests/test_exec_runner.py`). Keep changes within this scope; justify any delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit 0838pf -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize 0838pf`; when executed manually outside a runner, run `aw ipd finalize 0838pf`.
