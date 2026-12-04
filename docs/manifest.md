[README](../README.md) | [Architecture](architecture.md) | [Functional Spec](functional_spec.md) | [API](api.md) | [CLI](cli.md) | [Configuration](configuration.md) | [Manifest](manifest.md) | [Performance](performance.md) | [Research Use](research-use.md) | [HPC](hpc.md) | [Changelog](../CHANGELOG.md)

# pubrun Manifest Reference

Every `pubrun` run produces a `manifest.json` file containing structured metadata about the execution. This document defines every field in the manifest.

The formal JSON Schema is at [`schemas/manifest.schema.json`](../schemas/manifest.schema.json).

---

## Top-Level Fields

| Field | Type | Description |
|---|---|---|
| `schema_version` | string | Always `"1.0"`. |
| `manifest_type` | string | Always `"pubrun-manifest"`. Distinguishes from `"pubrun-meta-snapshot"`. |
| `meta_ref` | string \| null | Path to a parent `meta.json` for HPC hydration. `null` if not used. |

Phase profiling (`[capture.profiling].enabled`) adds no top-level key to `manifest.json`. Each profiled phase writes `profile-<phase>.prof` in the run directory and emits a `profile_saved` event with the file name in `events.jsonl`.

The JSON Schema also defines `artifacts`, `determinism`, and `extensions`. `pubrun` writes `extensions` only when a run calls `register_metadata()` and writes `determinism` only when a run calls `register_seed()`; a run that calls neither omits both keys. `pubrun` never writes `artifacts`, and `[capture.determinism]` stays reserved. Every top-level key that `pubrun` can write has its own section below.

---

## `run`

Run identity.

| Field | Type | Description |
|---|---|---|
| `run_id` | string | 8-character hex identifier (e.g., `"a1b2c3d4"`). |
| `parent_run_id` | string \| null | Optional parent run identifier populated when a child run is explicitly recorded under an active `PUBRUN_PARENT_RUN_ID` (for example `pubrun exec --nested` or `PUBRUN_ALLOW_NESTED=1`). Omitted when unset. |
| `group_id` | string \| null | Optional user-supplied run group identifier (`pubrun.start(group=...)`, `pubrun exec --group`, `PUBRUN_GROUP`, or `[core].group`). Omitted when unset. |
| `run_label` | string \| null | Optional user-supplied human-readable label for the run (for example `pubrun exec --label`). Omitted when unset. |
| `library_version` | string \| null | Installed or active `pubrun` package version string, resolved from `importlib.metadata`, a verified source checkout's `pyproject.toml`, or packaged `_build_meta.json`, falling back to `"0.0.0+unknown"` when metadata is unavailable. |
| `library_commit` | string \| null | 40- or 64-character hex commit Secure Hash Algorithm (SHA) identifying the `pubrun` library itself, or `null` when unknown, timed out, nested, or stale. |
| `capture_state` | object | See [Capture State](#capture-state). |

`schemas/manifest.schema.json` (`$defs.run`) also defines `session_id` and `profile` as schema-reserved optional fields (not populated by current runtime capture).

**`library_commit` resolution semantics:** `pubrun.__commit__` resolves lazily through Python Enhancement Proposal 562 (PEP 562) module `__getattr__` and caches the result under a lock on first access, so importing `pubrun.minimal` or `pubrun.noauto` spawns zero `git` processes. Resolution follows two strict paths:

- **Installed package (wheel or `site-packages`):** Never spawns `git`. Reads packaged `_build_meta.json` and accepts its commit only when the file parses as a JSON object with a valid 40- or 64-character hex SHA and a non-empty `version` matching `pubrun.__version__`. Falls back to a legacy packaged `COMMIT` file only when `_build_meta.json` is absent (never when `_build_meta.json` is malformed or version-mismatched).
- **Verified `pubrun` source checkout:** Applies only when `src/pubrun` resides inside a repository root containing both `.git` and a `pyproject.toml` declaring `[project].name = "pubrun"`. Runs one bounded `git -C <repo_root> rev-parse --show-toplevel HEAD` call with a `1.0`s timeout, stripped `GIT_*` override variables (`GIT_DIR`, `GIT_WORK_TREE`, `GIT_COMMON_DIR`, `GIT_INDEX_FILE`), and `SubprocessSpy` disabled if already loaded. Accepts `HEAD` only when the reported top-level directory matches the checkout root; never falls back to an on-disk `COMMIT` file.
- **Unknown cases:** Returns `null` when Git is missing, times out, fails, detects a nested-repository ownership mismatch, or when packaged metadata is missing, malformed, or stale.

---

## `timing`

Execution chronology and durations. The section uses two clocks for two different jobs:

- **Chronology (when something happened):** every `*_at_utc` field is a Portable Operating System Interface (POSIX) epoch float in Coordinated Universal Time (UTC) from `time.time()`, not an ISO 8601 string. These values place the run on the calendar and order it against other runs, but they can jump if the system clock is adjusted (for example by the Network Time Protocol (NTP) or a manual change).
- **Durations (how long something took):** every `*_seconds` field is computed from the difference of two in-memory monotonic clock readings (`time.perf_counter()`). A monotonic clock never goes backwards, so these durations stay nonnegative and correct across wall-clock jumps. The raw monotonic counter values are process-local and are **never** written to the manifest; only the derived durations are.

Durations are therefore **not** recomputed as `ended_at_utc - started_at_utc`. Subtracting the UTC fields gives an approximate wall-clock span that can disagree with the monotonic durations when the clock was adjusted during the run.

| Field | Type | Description |
|---|---|---|
| `started_at_utc` | float | When tracking began (`Run` construction: `start()`, or `import pubrun` in auto mode). Required. |
| `workload_started_at_utc` | float \| null | When synchronous startup capture finished and your code resumed. `null` if startup never completed (ghost mode). |
| `ended_at_utc` | float \| null | When the tracked workload ended: the moment finalization began (`stop()`, the end of `tracked_run()` / `audit_run()`, or the `atexit` safety net), before `pubrun` waits for background hardware capture. |
| `finalized_at_utc` | float \| null | When pre-manifest finalization finished, just before the final `manifest.json` is built and written. |
| `elapsed_seconds` | float \| null | The headline duration. For new manifests it equals `workload_seconds` (see `elapsed_basis`). `null` while the run is in progress or if timing is incomplete. |
| `workload_seconds` | float \| null | Monotonic duration of the observed tracked workload, from `workload_started_at_utc` to `ended_at_utc`. Excludes `pubrun`'s own startup and finalization work. |
| `startup_overhead_seconds` | float \| null | Monotonic duration of synchronous startup capture, from `started_at_utc` to `workload_started_at_utc`. |
| `finalization_overhead_seconds` | float \| null | Monotonic duration of pre-manifest finalization, from `ended_at_utc` to `finalized_at_utc`. Includes waiting for hardware capture, engine teardown, the package refresh, and writing `config.resolved.json`. Excludes the final atomic write of `manifest.json` itself, because the value must be known before that file is written. |
| `session_seconds` | float \| null | Monotonic duration from `started_at_utc` to `finalized_at_utc`. Equals `startup_overhead_seconds + workload_seconds + finalization_overhead_seconds` (within floating-point rounding). |
| `hardware_wait_seconds` | float \| null \| absent | Time finalization spent waiting (up to 2 s) for background hardware capture to finish. A sub-interval of `finalization_overhead_seconds`; do not add it to that value. Absent on `pubrun exec` runs, which capture hardware synchronously before spawning the child. |
| `background_hardware_seconds` | float \| null \| absent | How long the background hardware, host, and filesystem capture took. It runs concurrently with your code, so it **overlaps** `workload_seconds` and must not be added to it. `0.0` when `[capture.hardware].depth = "off"` (collected synchronously during startup instead). Absent on `pubrun exec` runs, which capture hardware synchronously before spawning the child. |
| `duration_clock` | string \| null | Which clock produced the durations: `"monotonic"` for new manifests, `"wall_clock"` for legacy semantics, `"wall_clock_estimated"` for a crashed-run closeout estimate. `null` when no duration is available (ghost mode). |
| `elapsed_basis` | string \| null | What `elapsed_seconds` measures: `"workload"` (new manifests), `"session"`, `"wall_clock_legacy"`, or `"crashed_estimate"`. `null` when no duration is available. |
| `interval_scope` | string \| null | Always `"tracked_interval"`: the durations cover only the interval `pubrun` tracked, never the whole process lifetime. |
| `cpu_time_seconds` | float \| null | Total user plus system CPU time in seconds. Populated on POSIX `pubrun exec` runs from `os.wait4` `rusage` (`ru_utime + ru_stime`); `null` on Windows or in-process Python runs. |
| `capture_state` | object | `"complete"` once finalized timing is frozen, `"partial"` in the startup manifest, in ghost mode, and in crashed-run closeouts. See [Capture State](#capture-state). |

**Disjoint versus overlapping intervals.** `startup_overhead_seconds`, `workload_seconds`, and `finalization_overhead_seconds` are disjoint and consecutive, so they add up to `session_seconds`. `background_hardware_seconds` overlaps the workload and `hardware_wait_seconds` lies inside finalization overhead; summing either with the three disjoint intervals double-counts time.

```text
started_at_utc   workload_started_at_utc            ended_at_utc   finalized_at_utc
     |----------------------|----------------------------|----------------|-> manifest.json write
       startup_overhead           workload_seconds          finalization
                                                              overhead
     |<------------------------- session_seconds ------------------------>|
                         |<- background_hardware ->|        |<- hw wait ->|
                            (overlaps workload)              (inside finalization)
```

**Tracked interval, not process lifetime.** Tracking starts when the `Run` is created. If `pubrun` is imported halfway through a script (or `start()` is called late), everything before that point is outside the measured interval. Likewise, anything the interpreter does after finalization (later `atexit` handlers, interpreter teardown) is not measured.

**Legacy and estimated timing.** Manifests written before monotonic timing (schema `1.0` without `duration_clock` or `elapsed_basis`) remain valid and readable. Consumers (`pubrun status`, `inspect`, `report`, `diff`, and the TUI) classify a manifest that has `elapsed_seconds` but neither field as legacy wall-clock timing (`duration_clock = "wall_clock"`, `elapsed_basis = "wall_clock_legacy"`) and label it as such, because its `elapsed_seconds` was `ended_at_utc - started_at_utc` and includes `pubrun`'s own capture overhead. When `pubrun status` closes out a crashed run (its process died before finalization), it sets `ended_at_utc` from the latest modification time of the run's log, event, manifest, and lock files, estimates `elapsed_seconds` by wall-clock subtraction, and records `duration_clock = "wall_clock_estimated"`, `elapsed_basis = "crashed_estimate"`, and `capture_state.status = "partial"`. When no file was modified after the start or the start time is unknown, it leaves `ended_at_utc`, `elapsed_seconds`, `duration_clock`, and `elapsed_basis` as `null`.

> [!NOTE]
> **Why floats?** POSIX epoch floats provide sub-second precision, timezone-agnostic storage, and deterministic serialization. They are used for chronology only; durations come from the monotonic clock. See [Architecture](architecture.md) for full rationale.

---

## `invocation`

What was run and how.

| Field | Type | Description |
|---|---|---|
| `argv` | list[string] | Command argument vector at invocation time (`sys.argv` for Python runs, wrapped command and arguments for `pubrun exec`). Sensitive values may be redacted. |
| `command_line` | string | Joined `argv` string. |
| `rerun_command` | string \| null | Shell command to reproduce the run. For Python runs, uses the quoted Python executable (`sys.executable`, or `python` when empty), including `-m <module>` for module runs (for example `cd /path && /path/to/python script.py`), and is `null` for `-c`, `-` (stdin), interactive, and notebook runs. For `pubrun exec` runs, reconstructs the non-Python command directly without prepending `python ` (for example `cd /path && ./solver --threads 8`). |
| `entrypoint_type` | string | `"script"`, `"module"`, `"interactive"`, `"notebook"`, `"packaged_binary"`, `"exec"`, or `"unknown"`. |
| `module_name` | string \| null | Optional. Resolved Python module or package name when executed via `python -m <module>` (for example `"pytest"` or `"mypkg.train"`). |
| `inline_code` | string \| null | Optional. Whitespace-collapsed, bounded (up to 200 characters), and redacted preview of inline code passed via `python -c`. When `argv_enabled = true`, the snippet is replaced with `"[REDACTED]"` if it matches `[redaction].sensitive_keys_regex`, and embedded URI credentials and API key values are redacted by the same value heuristics as `argv`. |
| `script` | object | Script file metadata for Python runs (see below); `{}` for `pubrun exec` runs. |
| `executable` | object | Optional. Non-Python executable identity populated on `pubrun exec` runs (see [`invocation.executable`](#invocationexecutable) below). |
| `working_directory` | object | `{"path": "/abs/path", "real_path": "/resolved/path"}`. |
| `inputs` | list[object] | Detected input files from `argv`, including unredacted `--flag=path` values (path, size, mtime, optional `md5`, or `md5_skipped` when `[capture.inputs].compute_md5` skips a file exceeding `max_md5_bytes`). Redacted arguments and Jupyter kernel launcher/connection files are not recorded. |
| `capture_state` | object | See [Capture State](#capture-state). |

### `invocation.script`

When `sys.argv[0]` is not an existing file (for example `python -c` or `pubrun exec`), `script` is `{}`. Otherwise:

| Field | Type | Description |
|---|---|---|
| `path` | string | Entry-point script path from `sys.argv[0]` as given (may be relative). |
| `real_path` | string | Resolved absolute path to the entry-point script. |
| `basename` | string | Filename only. |
| `size` | int | File size in bytes. |
| `mtime` | float | Last modification time (POSIX epoch float). |
| `ctime` | float | Metadata change or creation time (POSIX epoch float). |
| `sha256` | string | SHA-256 hash of the file contents, computed only for scripts up to 1,048,576 bytes. Omitted for larger scripts. |
| `sha256_skipped` | string | Present only when the script exceeds 1,048,576 bytes, set to `"file exceeds 1MB"` instead of `sha256`. |

### `invocation.executable`

Populated on `pubrun exec` runs (`$defs.executable_identity` in `schemas/manifest.schema.json`).

| Field | Type | Description |
|---|---|---|
| `invoked` | string \| null | Redacted `argv[0]` token as passed to `pubrun exec`. |
| `path` | string \| null | Resolved executable path from `PATH` lookup or filesystem path. |
| `real_path` | string \| null | Symlink-resolved canonical executable path. |
| `basename` | string \| null | Executable filename from the resolved path (preserves symlink names such as `sh` or `singularity`). |
| `size_bytes` | int \| null | Executable file size in bytes. |
| `mtime` | float \| null | Last modification time (POSIX epoch float). |
| `ctime` | float \| null | Metadata change or creation time (POSIX epoch float). |
| `sha256` | string \| null | Lowercase hexadecimal SHA-256 digest of the executable when computed within `[capture.exec].max_executable_hash_bytes` (default 64 MiB). |
| `sha256_skipped` | string \| null | Reason executable hashing was skipped (for example exceeding the byte cap or non-regular file). |
| `format` | string \| null | Detected binary or script format from magic bytes: `"elf"`, `"mach-o"`, `"pe"`, `"script"`, `"unknown"`, or `null`. |
| `shebang` | string \| null | Redacted, bounded first-line `#!` interpreter directive when `format` is `"script"`. |
| `version` | string \| null | Redacted, bounded first line from an allowlisted read-only `--version` probe (or `null` when the binary is not allowlisted or `--no-version-probe` is set). |
| `container` | object \| null | Container invocation details when the executable is `docker`, `podman`, `apptainer`, or `singularity`, else `null`. When present, contains eight fields: `runtime` (string \| null), `subcommand` (string \| null), `image` (string \| null), `image_path` (string \| null, absolute path when `image` is a local regular file), `image_size_bytes` (int \| null), `image_mtime` (float \| null), `image_sha256` (string \| null), and `image_sha256_skipped` (string \| null). |
| `capture_state` | object | See [Capture State](#capture-state). |

---

## `console`

Console capture metadata.

| Field | Type | Description |
|---|---|---|
| `capture_mode` | string | `"off"`, `"basic"`, `"standard"`, or `"deep"`. |
| `stdout` | object \| absent | `{"captured": bool, "path": string \| null, "lines_captured": int \| null}`. On `pubrun exec` runs with active console capture (`"basic"`, `"standard"`, or `"deep"`) when log setup succeeds, also includes `encoding` (always `"utf-8"`) and `line_timestamps` (`bool`: `true` for `"standard"` and `"deep"`, `false` for `"basic"`). |
| `stderr` | object \| absent | `{"captured": bool, "path": string \| null, "lines_captured": int \| null}`. On `pubrun exec` runs with active console capture (`"basic"`, `"standard"`, or `"deep"`) when log setup succeeds, also includes `encoding` (always `"utf-8"`) and `line_timestamps` (`bool`: `true` for `"standard"` and `"deep"`, `false` for `"basic"`). |
| `combined` | object \| absent | `{"captured": bool, "path": string \| null, "lines_captured": int \| null}`. Always `{"captured": false, "path": null, "lines_captured": null}` when present, because `pubrun` writes only the split logs. |
| `capture_state` | object | See [Capture State](#capture-state). |

In the startup manifest (written before the run finishes) the `console` section is already
self-describing: it carries the resolved `capture_mode` plus `capture_state.status = "pending"`. When
the run finishes, `capture_state.status` is updated to `"complete"`, `"partial"` (with detail
`"console log write failed during execution"`), `"unavailable"` (with detail
`"console interceptor was not started"`, when a `ConsoleInterceptor` is stopped without being
started), or `"failed"` (when the interceptor could not start).
For `pubrun exec`, when `capture_mode` is `"off"`, the section contains only `capture_mode` and
`capture_state: {"status": "suppressed"}` (`stdout`, `stderr`, and `combined` are omitted). When
`pubrun exec` log setup fails, `capture_state.status` is `"failed"` and `stdout` and `stderr` omit
`encoding` and `line_timestamps`. If a background process still holds the stdout or stderr pipe
after the tee join timeout, `pubrun exec` writes `capture_state.status = "partial"` with detail
`"console capture stopped before a background process closed stdout or stderr"`, and the logs end
where capture stopped. If both a log write failure and a lingering pipe occur, the two detail
messages are joined with `"; "`. It is never emitted as an empty object, so a consumer reading a run
before it finishes can tell "not finalized yet" (`pending`) from a genuine `"off"` result.

---

## `subprocesses`

Array of subprocess records. Each element:

| Field | Type | Description |
|---|---|---|
| `argv` | list[string] | Command and arguments. Sensitive values may be redacted. |
| `started_at_utc` | float | Start time (POSIX epoch float). |
| `ended_at_utc` | float \| null | End time, or `null` when `pubrun` did not observe the process end by finalization. |
| `elapsed_seconds` | float \| null | Optional. Nonnegative monotonic duration (`time.perf_counter()`) from launch until `pubrun` observed the process finish (`wait()`, `communicate()`, a completed `poll()`, `Popen.__del__`, `os.system` returning, or pipe close for `pubrun.popen()`), or until the launch attempt failed. For a child whose exit `pubrun` first observed at the next `Popen` launch or at finalization, the duration ends at that observation. For a child still unobserved at finalization, the duration ends at finalization. Not derived from the UTC fields. |
| `duration_clock` | string \| null | Optional. `"monotonic"` when `elapsed_seconds` is present. Absent on records written before monotonic subprocess timing. |
| `pid` | int \| null | Optional. Written by the explicit wrappers only: the process ID for `pubrun.subprocess.Popen`, `null` for `pubrun.subprocess.run()`, `pubrun.popen()`, and failed launches. |
| `error` | string \| null | Optional. Bounded, redacted error detail when an explicit wrapper's launch failed. |
| `cwd` | string \| null | Working directory passed to the subprocess. The global spy records the `cwd=` argument passed to `subprocess.Popen` (else `null`) and `null` for `os.system`; the explicit `pubrun.subprocess` and `pubrun.popen` wrappers omit this key. |
| `exit_code` | int \| null | Exit code, or `null` when `pubrun` did not observe the exit. |
| `resolved_executable` | string \| null | Schema-reserved optional field (not populated by current runtime capture). |
| `capture_state` | object | `"complete"` for exit code 0, `"failed"` for a nonzero exit code or a failed launch (with a redacted `detail`), and `"partial"` with a `detail` while the process runs, when `pubrun` did not observe its exit by finalization, or when its exit status is unavailable. See [Capture State](#capture-state). |

---

## `process`

Process-level metadata.

| Field | Type | Description |
|---|---|---|
| `pid` | int | Process ID. |
| `ppid` | int | Parent process ID. |
| `user` | object | User identity (see below). |
| `capture_state` | object | See [Capture State](#capture-state). |

### `process.user`

| Field | Type | Description |
|---|---|---|
| `username` | object | `{"representation": "plain", "value": "username"}`. May be `"redacted"`. |
| `uid` | int \| null | User ID (Unix only; `null` on Windows). |
| `gid` | int \| null | Group ID (Unix only; `null` on Windows). |

---

## `python`

Python runtime environment. On `pubrun exec` runs, this section is suppressed (`{"capture_state": {"status": "suppressed", "detail": "non-Python exec wrapper"}}`) because the wrapped process is not an in-process Python run.

| Field | Type | Description |
|---|---|---|
| `executable` | string | Path to the Python binary. |
| `version` | string | Full version string from `sys.version`. |
| `implementation` | string | `"cpython"`, `"pypy"`, etc. |
| `prefix` | string | `sys.prefix`. |
| `base_prefix` | string | `sys.base_prefix`. Differs from `prefix` inside a virtual environment. |
| `virtual_env` | string \| null | Literal string `"venv"` when Python runs in a virtual environment (`sys.prefix` differs from `sys.base_prefix`, or `sys.real_prefix` exists), else `null`; it never holds a path. Use `prefix` for the path, and `environment_kind` and `in_venv` for environment classification. |
| `sys_path` | list[string] | The Python module search path. |
| `environment_kind` | string | `"venv"`, `"conda"`, `"virtualenv"`, `"system"`, or `"frozen"` - a non-identifying classification (no path). |
| `in_venv` | bool | Whether `sys.prefix != sys.base_prefix` (PEP 405). |
| `sys_path_len` | int | `len(sys.path)` - import time scales with it. |
| `pyenv` | bool | Whether the interpreter appears pyenv-managed (orthogonal modifier). |
| `capture_state` | object | See [Capture State](#capture-state). |

> `environment_kind`, `in_venv`, `sys_path_len`, and `pyenv` are deliberately non-identifying
> (they expose no path, username, or home dir) so they **survive the benchmark share-redaction**
> that masks `executable`/`prefix`/`virtual_env`/`sys_path`.

---

## `packages`

Tracked Python dependencies. Import-based modes (`imported-only`, `imported-transitive`) take a startup snapshot and, at finalization, refresh it and merge the two, so the final manifest contains distributions imported at startup, during the run, or both. When `[capture.packages].mode = "off"`, the section is exactly `{"capture_state": {"status": "suppressed"}}` and `mode` is omitted. On `pubrun exec` runs, this section is likewise suppressed (`{"capture_state": {"status": "suppressed", "detail": "non-Python exec wrapper"}}`).

| Field | Type | Description |
|---|---|---|
| `mode` | string \| null | `"imported-only"`, `"imported-transitive"`, `"top-level-installed"`, or `"full-environment"`. Omitted when capture is off. |
| `snapshot_stage` | string \| null | `"startup"` for the startup snapshot (what a crashed run keeps), `"final"` for the merged startup-plus-finalization snapshot, or `"single"` for a standalone capture outside a run lifecycle. |
| `records` | list[object] | Package records (see below). |
| `unresolved` | list[object] | Modules or dependencies that could not be mapped to exactly one installed distribution (see below). Default `[]`. |
| `local_modules` | list[string] | Sorted top-level names of loaded modules that live outside `site-packages` (for example the project's own modules). Default `[]`. |
| `coverage_notes` | list[string] | Factual notes on what this snapshot could not observe. For import-based modes at finalization this states the no-import-hook limitation described below. Default `[]`. |
| `capture_state` | object | See [Capture State](#capture-state). |

`capture_state.status` is `"partial"` when `unresolved` is non-empty, when a distribution's version changed between the startup and finalization snapshots (a warning names it), or when the startup snapshot, the finalization refresh, or the transitive closure reported an error; the error text is kept in `capture_state.detail`. If the finalization refresh itself raises, the startup snapshot's records are kept and the status is `"partial"`, or `"failed"` when the startup snapshot had also failed.

Limitation: `pubrun` does not install a global import hook. A module imported after startup and removed from `sys.modules` before finalization is not observed, so its distribution is absent from `records`.

### `packages.records[]`

| Field | Type | Description |
|---|---|---|
| `name` | string | Package name. |
| `version` | string \| null | Installed version, or `null` when the distribution metadata has no version. |
| `location` | string \| null | Install location path, if available. |
| `editable` | bool \| null | Whether the package is installed in editable (development) mode. |
| `source` | string \| null | How the record was discovered (e.g. `"imported"`, `"transitive"`). |
| `required_by` | list[string] \| null | In `imported-transitive` mode, the imported packages that require this (transitive) dependency. Absent/`null` for non-transitive records. |
| `import_names` | list[string] \| null | Sorted import names observed in `sys.modules` that map to this distribution (for example `yaml` for `PyYAML`). `null` for records that were not discovered through imports. |
| `observed_at` | string \| null | For imported records, when the import was seen: `"startup"`, `"final"`, or `"startup_and_final"`. `null` for records not discovered through imports. |

### `packages.unresolved[]`

| Field | Type | Description |
|---|---|---|
| `module` | string | Import name, dependency name, or distribution hint that could not be resolved. |
| `reason` | string | One of `"ambiguous"` (several installed distributions provide the module), `"unmapped_site_package"` (a module under `site-packages` matches no distribution), `"missing_metadata"` (distribution metadata lacks a valid `Name`), `"metadata_error"` (reading the metadata raised an error), `"missing_transitive_dependency"` (a declared dependency is not installed), or `"unparseable_marker"` (a dependency's PEP 508 marker could not be evaluated). |
| `candidates` | list[string] | Candidate distribution names, when known (for `"ambiguous"`). Default `[]`. |
| `observed_at` | string \| null | `"startup"`, `"final"`, `"startup_and_final"`, or `null`. |
| `detail` | string \| null | Short human-readable explanation. |

---

## `environment`

Captured environment variables.

| Field | Type | Description |
|---|---|---|
| `mode` | string | `"allowlist"`, `"filtered"`, or `"full"`. |
| `variables` | list[object] | Variable records (see below). Sorted by name. |
| `capture_state` | object | See [Capture State](#capture-state). |

### `environment.variables[]`

| Field | Type | Description |
|---|---|---|
| `name` | string | Variable name (e.g., `"PATH"`). |
| `value` | object | A `redacted_value` object (see [Redacted Values](#redacted-values)). |
| `source` | string | Origin of the variable (e.g., `"process"`). |

---

## `git`

Git repository state.

| Field | Type | Description |
|---|---|---|
| `repo_root` | string \| null | Absolute path to the git repository root directory, or `null` when unavailable. |
| `commit` | string \| null | Full 40-character SHA-1 commit hash, or `null` when unavailable. |
| `branch` | string \| null | Active branch name (for example `"main"`), or `null` when unavailable or detached. |
| `dirty` | bool \| null | Whether there are uncommitted changes (excluding pubrun's own output directory), or `null` when unavailable or skipped. |
| `remote_url` | object | A `redacted_value` object containing the remote URL. |
| `capture_state` | object | See [Capture State](#capture-state). Records `"timeout"` when `[capture.git].timeout` or `[capture.git].total_timeout` expires before `repo_root` is determined, or `"partial"` when a subsequent query (`HEAD`, branch, `status --porcelain`, or `remote get-url origin`) times out or is skipped after budget exhaustion. |

---

## `errors`

Captured errors during the run, including isolated capture and cleanup failures.

| Field | Type | Description |
|---|---|---|
| `records` | list[object] | Structured error records (see `errors.records[]` below). Empty if no errors occurred. Capped at `MAX_CAPTURE_ERRORS = 50` entries per run. |
| `capture_state` | object | See [Capture State](#capture-state). Reports `{"status": "complete"}` when all errors fit within the cap, or `{"status": "partial", "detail": "<N> additional capture error(s) omitted"}` when more than 50 capture errors occurred. |

### `errors.records[]`

Each entry conforms to `$defs.error_record` in `schemas/manifest.schema.json`:

| Field | Type | Required | Description |
|---|---|---|---|
| `kind` | string | Yes | One of `"exception"`, `"warning"`, `"capture-error"`, `"signal"`, or `"other"`. Isolated engine and cleanup failures record `"capture-error"`. |
| `type` | string \| null | No | Exception class name (for example `"RuntimeError"`), or `null`. |
| `message` | string \| null | No | Single-line, redacted, length-bounded detail string (at most 240 characters, formatted by `format_safe_error_detail()`). Sensitive values (Uniform Resource Identifier (URI) credentials, `Bearer` tokens, `sk-...` keys, `key=value`, `key: value`, `--flag=value`, and `--flag value` pairs matching the configured secret pattern) are replaced with `[REDACTED]`. Falls back to default secret patterns and then to the exception type name if redaction fails. |
| `traceback` | string \| null | No | Always `null` for `"capture-error"` records (no traceback dumps are written into manifests). |
| `section` | string \| null | No | Optional manifest section or subsystem name where the failure occurred (for example `"git"`, `"packages"`, `"console"`, `"subprocesses"`, `"resources"`, `"signals"`, `"events"`, `"hardware"`, `"host"`, `"filesystem"`, or `"writer"`). |
| `stage` | string \| null | No | Optional lifecycle stage where the failure occurred (`"bootstrap"`, `"runtime"`, `"finalization"`, `"rollback"`, or `"writer"`). |

When an individual capture engine fails, its own manifest section records `capture_state: {"status": "failed", "detail": "<bounded redacted detail>"}` (distinct from `"suppressed"`, which indicates the section was disabled by configuration).

---

## `signals`

OS signals received during execution and the process exit code. This section is populated by the signal capture engine, which installs non-intrusive shim handlers that chain to any pre-existing handlers without disrupting the importing script's behavior.

| Field | Type | Description |
|---|---|---|
| `signals_received` | list[object] | Signals received during execution, capped at 1,000 entries per run. Each entry has `signal` (int), `signal_name` (string), and `timestamp_utc` (float). |
| `signals_truncated` | int \| absent | Number of additional signals omitted after the 1,000-entry cap was reached. Present only when greater than `0`; `capture_state` also becomes `partial` when not already `failed` or unavailable. |
| `exit_code` | int \| null | Process exit code at finalization. Records codes from `sys.exit()`, `exit()`, `quit()`, and unhandled exceptions (`1`). At interpreter-exit finalization, records `0` only when the main module finished normally, records `raise SystemExit(N)` in the main module on Python 3.12 and later, and leaves `exit_code` as `null` otherwise. On `pubrun exec` runs, records the wrapped command's exit code, or `128 + N` when terminated by POSIX signal `N` (for example `143` for `SIGTERM`, signal 15). |
| `exit_exception` | string \| null | String representation of the exit-causing exception (e.g., `"SystemExit(42)"`), or null. |
| `capture_state` | object | See [Capture State](#capture-state). |

**Example:**
```json
{
  "signals_received": [
    {"signal": 2, "signal_name": "SIGINT", "timestamp_utc": 1780250544.068}
  ],
  "exit_code": 0,
  "exit_exception": null,
  "capture_state": {"status": "complete"}
}
```

Configurable via `[capture.signals].enabled` in `.pubrun.toml`. When disabled, the manifest contains `{"capture_state": {"status": "suppressed"}}`.

---

## `config`

Configuration provenance.

| Field | Type | Description |
|---|---|---|
| `resolved_config_path` | string | Filename of the resolved config snapshot (e.g., `"config.resolved.json"`). Written atomically at startup and rewritten only when effective configuration changes, `run_dir` migrates via mid-run overrides, or the file is missing (under `[core].artifact_durability = "finalize"`, an unchanged startup snapshot is synchronized in place via `os.fsync()` at finalization without rewriting). |
| `sources_path` | string \| null | Filename of config source tracking, if generated. |
| `source_files` | list[object] | Config files that contributed to the resolved config, each `{"path": string, "hash"?: object}`. **Currently always empty** (`[]`): pubrun does not yet record per-file config provenance in the manifest, so `source_files` and `sources_path` are reserved and unpopulated today. |
| `notices` | list[object] | Non-disruptive config notices recorded at run time (never raised into the host; surfaced by `pubrun status`/`inspect`/`show`). Each: `{"code", "setting", "value", "message"}`. Currently emitted for a deprecated, inert `core.profile` set to a non-default value. Empty list when none. |
| `capture_state` | object | See [Capture State](#capture-state). |

---

## `hardware`

Physical hardware details.

| Field | Type | Description |
|---|---|---|
| `cpu` | object | CPU metadata (see below). |
| `memory_total_bytes` | int | Total system RAM in bytes. |
| `gpus` | list[object] | Detected GPU devices. |
| `capture_state` | object | See [Capture State](#capture-state). Records `"timeout"` when `[capture.hardware].timeout` or `[capture.hardware].total_timeout` expires and zero probed fields succeeded, or `"partial"` when at least one probed field succeeded before timeout or budget exhaustion. |

### `hardware.cpu`

| Field | Type | Description |
|---|---|---|
| `model` | string | CPU model string (e.g., `"Intel(R) Core(TM) i7-12700H"`). |
| `logical_cores` | int | Number of logical CPU cores. |
| `architecture` | string | CPU architecture (e.g., `"x86_64"`, `"aarch64"`). |

`schemas/manifest.schema.json` (`$defs.cpu_record`) also defines `physical_cores`, `clock_speed_mhz`, and `floating_point_precision` as schema-reserved optional fields (not populated by current runtime capture).

### `hardware.gpus[]`

| Field | Type | Description |
|---|---|---|
| `vendor` | string | `"NVIDIA"` from `nvidia-smi`, `"AMD"` from Linux `amd-smi` or `rocm-smi`, `"Generic"` from Windows registry/`EnumDisplayDevicesW`/WMI, or `"Apple / Generic"` from macOS `system_profiler`. |
| `model` | string \| null | GPU model name. |
| `memory_total_bytes` | int \| null | Dedicated GPU memory in bytes (including binary 1024-based `VRAM (Total):` values parsed on macOS); `null` when unavailable or when macOS reports only dynamic VRAM. |
| `driver_version` | string \| null | GPU driver version string; absent on macOS. |
| `clock_speed_mhz` | int | Present for `nvidia-smi` only when `[capture.hardware].capture_gpu_clock_speed = true`. |

`schemas/manifest.schema.json` (`$defs.gpu_record`) also defines `floating_point_precision`, which `pubrun` never writes.

---

## `host`

Operating system and host identity.

| Field | Type | Description |
|---|---|---|
| `os_name` | string | Operating system name (e.g., `"Linux"`, `"Windows"`, `"Darwin"`). |
| `os_version` | string | Kernel or OS version string. |
| `os_release` | string | OS release details. |
| `hostname` | string | Machine hostname. |
| `capture_state` | object | See [Capture State](#capture-state). |

---

## `filesystem`

Filesystem type of run-relevant paths, so a later `pubrun inspect` can flag when a run
lived on a slow **network filesystem** (NFS/Lustre/GPFS/CIFS) - a common cause of inflated
I/O on HPC clusters. Classified by parsing `/proc/self/mountinfo` (preferred) or
`/proc/mounts` (Linux), the `mount` table (macOS), or `GetVolumeInformationW` (Windows);
**never** by `statvfs`/`df`/`stat` on the target, so it cannot hang on a wedged network
mount. Each entry keyed by path label (`output_dir`, `run_dir`, `tmpdir`):

| Field | Type | Description |
|---|---|---|
| `<label>.path` | string | The path that was classified. |
| `<label>.mount_point` | string | The mount point backing the path (longest-prefix match; symlinks in the path are resolved before matching on POSIX). |
| `<label>.fstype` | string | Filesystem type (`ext4`, `xfs`, `tmpfs`, `nfs4`, `lustre`, …). |
| `<label>.is_network` | bool | Whether the filesystem is a network/remote filesystem. |
| `capture_state` | object | See [Capture State](#capture-state). `suppressed`/`failed` when unavailable. |

> **Live capacity/health metrics (`<label>.live`) do NOT appear in the normal run manifest.**
> The blocking `statvfs` probe that produces free-space/inode/read-only data and the
> hung/slow status is **diagnostic-only** - it runs solely for `pubrun bench` and
> `pubrun self-check`, never during a tracked run - so those fields surface only in the
> benchmark result JSON and `self-check` output, keeping the always-on capture path
> non-blocking.

---

## `resources`

Runtime resource utilization, sampled by a background thread.

| Field | Type | Description |
|---|---|---|
| `scope` | string | `"process"` or `"tree"`. Indicates measurement scope. |
| `peak_rss_bytes` | int \| null | Peak resident set size (RAM) of the main process in bytes, or `null` when no positive sample was taken. |
| `end_rss_bytes` | int \| null | RSS of the main process at finalization, or `null` when no positive sample was taken. |
| `peak_cpu_percent` | float \| null | Peak CPU utilization percentage, or `null` when no positive sample was taken. |
| `peak_tree_rss_bytes` | int \| null | Peak RSS summed across the process tree (only when `scope = "tree"`). |
| `end_tree_rss_bytes` | int \| null | Tree RSS at finalization (only when `scope = "tree"`). |
| `peak_tree_cpu_percent` | float \| null | Peak CPU% summed across the process tree (only when `scope = "tree"`; Linux and Windows). Computed from summed CPU-time deltas over the sample interval - **"% of one core"**, so it may exceed 100% on multiple cores (not clamped). `null` where unmeasured. Per-sample `tree_cpu_percent` is also emitted to `events.jsonl` for avg/min/max. |
| `system_memory` | object \| absent | System-wide memory (Linux), present when `[capture.resources].system_metrics = true`. `{"start": {...}, "last": {...}, "min_available": {...}}`, each with `total_bytes`/`available_bytes`/`free_bytes`/`cached_bytes`. |
| `load_average` | object \| absent | `{"start": {...}, "last": {...}, "max_1min": float}`, each of start/last being `{"1min","5min","15min"}`. |
| `system_iowait_pct` | object \| absent | `{"last": float, "max": float}`. **NODE-WIDE, indicative only** - `/proc/stat` iowait is a system-wide counter, not run-scoped, and is unreliable on shared/multi-core nodes. A hint that the *node* was I/O-bound, not a per-run measurement. |
| `io_counters` | object \| absent | Per-**process** cumulative input/output (I/O) counters from Linux `/proc/<pid>/io` (`/proc/self/io` for in-process runs), present when `system_metrics` is on. `{"start": {...}, "last": {...}, "delta": {...}}`: `start` and `last` include `rchar`/`wchar` (bytes through `read()`/`write()`, including cache), `read_bytes`/`write_bytes` (bytes to/from storage), and `syscr`/`syscw` (read and write system-call counts), whereas `delta` contains only the four byte counters `rchar`, `wchar`, `read_bytes`, and `write_bytes` (this run's I/O volume). Linux-only; omitted elsewhere. |
| `capture_state` | object | See [Capture State](#capture-state). |

The `system_memory`/`load_average`/`system_iowait_pct` sections are omitted on platforms
where they cannot be read cheaply (e.g. non-Linux for memory/iowait) rather than reporting
misleading nulls.

---

## `data_files`

Provenance-tracked files: files opened through `pubrun.open()` and files recorded with
`pubrun.register_file()`, `pubrun.register_input()`, or `pubrun.register_output()`. Files
written into the run directory with `pubrun.artifact()` are part of the run itself and are
not listed here.

| Field | Type | Description |
|---|---|---|
| `inputs` | list[object] | Files read (`role = "input"`). Each entry is a file provenance record (below). |
| `outputs` | list[object] | Files written (`role = "output"`). |
| `mixed` | list[object] | Files both read and written (`role = "input_output"`, for example a `"r+"` open or `register_file(..., role="input_output")`). |
| `records_truncated` | int \| absent | Number of additional file provenance records omitted after `[capture.file_io].max_tracked_files` was reached. Present only when greater than `0`. |
| `hashing_summary` | object \| null | Run-wide hashing budget and outcome counters: `max_hash_bytes`, `max_total_hash_bytes`, `max_total_hash_seconds`, `hash_algorithm`, `on_over_budget`, `total_bytes_hashed`, `total_hash_seconds`, `files_hashed`, `files_sampled`, `directories_fingerprinted`, `files_skipped_over_budget`, `files_changed`, `files_failed`. Present whenever the run uses its hashing budget (including `hash`, `sample_hash`, verified caller digests, and directory fingerprinting); otherwise absent. |

### File provenance record (`$defs.file_provenance_record`)

Which fields appear depends on the effective `[capture.file_io].level`: `name` records the
path as given; `stat` and above add the absolute path and `fstat`/`stat` metadata
(`size_bytes`, `mtime`, `ctime`, `mtime_ns`, `inode`, `device`); `realpath` and above add
`realpath`, `is_symlink`, and `symlink_target`; `sample_hash` adds a bounded deterministic
sampled digest (`sampled_3x1mib_v1`) for regular files and a bounded `mtime`-free directory
fingerprint (`dir_fingerprint_v1`) for directories; `hash` adds a full-file content digest
for regular files (or downgrades to `sampled_3x1mib_v1` when over budget with
`on_over_budget = "sample_hash"`) and `dir_fingerprint_v1` for directories. `sha256` is
present at every level, but is strictly `null` unless a full-file SHA-256 digest was
observed: `sampled_3x1mib_v1` and `dir_fingerprint_v1` never populate `sha256`.

| Field | Type | Description |
|---|---|---|
| `path` | string | Absolute path (the path as given at `name` level). Required. |
| `role` | string | `input` \| `output` \| `input_output`. |
| `label` | string \| null | Caller-supplied logical name. |
| `mode` | string \| null | The `open()` mode string (`pubrun.open()` records only). |
| `open_disposition` | string \| null | `read` \| `write` \| `append` \| `exclusive_create` \| `read_write`, derived from the open mode. |
| `registration_source` | string \| null | `pubrun.open` \| `register_file` \| `register_input` \| `register_output`. |
| `entry_type` | string \| null | `file` \| `directory` \| `symlink` \| `special` \| `missing` \| `unsupported_remote_uri`. |
| `hash_status` | string \| null | `completed` (full-file digest observed by pubrun) \| `sampled` (bounded `sampled_3x1mib_v1` file digest or `dir_fingerprint_v1` directory fingerprint observed by pubrun) \| `disabled` (level below `sample_hash`) \| `over_budget` \| `unavailable` (missing file, remote URI, special file, or a directory when directory fingerprinting is disabled or passed to a single-file hash primitive) \| `failed` (read error or `caller_digest_mismatch`) \| `file_changed` (changed while observed) \| `asserted` (caller-supplied digest, not read) \| `pending` (output registered before creation). |
| `hash_status_detail` | string \| null | Human-readable reason for a non-`completed` status (including over-budget downgrade notes when `on_over_budget = "sample_hash"` downgrades a file at `level = "hash"`). |
| `hash_algorithm` | string \| null | Algorithm of `digest` (for example `sha256`, `sampled_3x1mib_v1`, or `dir_fingerprint_v1`), or `null` when there is none. |
| `digest` | object \| null | `{algorithm, value}` of the digest pubrun observed (full-file, `sampled_3x1mib_v1`, or `dir_fingerprint_v1`), or of an asserted digest when `hash_status = "asserted"`. For `sampled_3x1mib_v1` and `dir_fingerprint_v1`, `sha256` is always `null`. |
| `caller_digest` | object \| null | `{algorithm, value, verified}` as supplied by the caller. `verified` is `true`/`false` after `verify_digest=True`, else `null`. |
| `evidence_source` | string \| null | `observed` (pubrun looked at the file or directory) \| `asserted` (taken from the caller) \| `none`. |
| `evidence_strength` | string \| null | `verified_content` \| `sampled_content` \| `asserted_content` \| `metadata_only` \| `path_only` \| `changed_unverified` \| `unavailable`. Read this before trusting a digest. |
| `observation_time` | string \| null | When the evidence was gathered: `during_stream` \| `at_close` \| `at_registration` \| `at_finalization` \| `caller_supplied` \| `not_observed`. |
| `change_detected` | bool | `true` when the file's identity (size, mtime, and inode/device where reported) changed while pubrun observed it. |
| `change_details` | object \| null | Before/after identity fields that differed. |
| `access_observations` | object \| null | `pubrun.open()` only: `bytes_read`, `bytes_written`, `read_calls`, `write_calls`, `seek_used`, `truncate_used`, `eof_reached`, `raw_or_buffer_accessed`, plus `chars_read` and `chars_written` for text-mode opens (where `bytes_read` and `bytes_written` are `null`). |
| `hash_stats` | object \| null | `bytes_hashed`, `extra_read_bytes` (bytes pubrun read beyond what the caller read; `0` for a streamed digest), `hash_duration_seconds`, and optional `sampled_windows` (list of `[offset, length]` byte windows read by `sampled_3x1mib_v1`). |
| `directory_fingerprint` | object \| null | Structured summary for `dir_fingerprint_v1` directory records (`$defs.directory_fingerprint_summary`, see below); `null` or absent for non-directory records. |
| `registration_count` | int | Number of registrations merged into this record (>= 1). |
| `registered_before_creation` | bool | `true` when an output was registered before it existed. |
| `metadata` | object \| null | Caller-supplied JSON metadata from `register_file(..., metadata=...)`. |
| `accessed_at_utc` / `modified_at_utc` | number \| null | POSIX time of the read or write observation. |
| `registered_at_utc` / `last_observed_at_utc` | number \| null | POSIX time of first registration and of the latest observation. |

#### Directory fingerprint summary (`$defs.directory_fingerprint_summary`)

Attached under `directory_fingerprint` on directory records fingerprinted with `dir_fingerprint_v1`:

| Field | Type | Description |
|---|---|---|
| `algorithm` | string | Always `"dir_fingerprint_v1"`. |
| `dataset_format` | string | Detected layout: `"hive_parquet"`, `"parquet"`, `"zarr"`, `"arrow"`, or `"directory"`. |
| `excludes_mtime` | bool | Always `true` (confirms modification times, inodes, devices, and absolute root paths were excluded from the digest). |
| `file_count` | int | Regular files visited within bounds. |
| `dir_count` | int | Subdirectories visited within bounds. |
| `symlink_count` | int | Symlinks observed without following targets. |
| `special_count` | int | Special entries (for example FIFOs, sockets, device nodes) observed without opening. |
| `total_size_bytes` | int | Sum of `size_bytes` across visited regular files. |
| `content_sampled_files` | int | Number of regular files content-sampled with `sampled_3x1mib_v1`. `0` with a nonzero `file_count` means the digest covers structure only and the record reports `evidence_strength = "metadata_only"`. |
| `content_bytes_hashed` | int | Total content bytes hashed across sampled files in this directory. |
| `max_depth_observed` | int | Maximum traversal depth observed below the directory root. |
| `truncated` | bool | `true` when the walk hit `dir_max_entries`, `dir_max_depth`, or `dir_max_seconds`. |
| `truncation_reason` | string \| null | Limit name that triggered walk truncation (for example `"dir_max_entries"`, `"dir_max_depth"`, or `"dir_max_seconds"`), or `null`. |
| `content_truncated` | bool | `true` when content sampling stopped early due to `dir_max_hash_bytes`, `dir_max_seconds`, or run-wide budget exhaustion. |
| `bounds` | object | Bounds applied during fingerprinting, used for local preflight verification: `max_entries`, `max_depth`, `max_content_files`, `max_hash_bytes`, and `max_seconds`. |

**Race limits.** Identity checks compare `fstat`/`stat` snapshots, so they narrow but
cannot close every race: a writer that restores size and mtime exactly, coarse filesystem
timestamps, or a change after pubrun's last observation goes undetected.
`verified_content` means "these were the bytes when pubrun observed them", as stated by
`observation_time`; it is not a guarantee about the file at any later time.

> The default `[capture.file_io].level` is `stat` (metadata, no hashing). See
> [Configuration](configuration.md) → `[capture.file_io]` and the API docs for
> `pubrun.open()` and `pubrun.register_file()`.

---

## `capture`

Run-level capture metadata.

| Field | Type | Description |
|---|---|---|
| `output_base_dir` | string | Base output directory, following the configured `output_dir`: relative when `output_dir` is relative (for example `"out"` under `PUBRUN_OUTPUT_DIR=./out`), or absolute when `output_dir` is absolute or defaulted to `<cwd>/runs`. |
| `run_dir` | string | Path to this run's directory, as configured: relative when `output_dir` is relative (for example `out/pubrun-...` under `PUBRUN_OUTPUT_DIR=./out`), or absolute when `output_dir` is absolute or defaulted. |
| `event_stream_enabled` | bool | Whether `events.jsonl` was active. |
| `console_capture_mode` | string | The configured `[console].capture_mode` (default `"off"`), normalized to lower case, read before import-mode forcing (`full`, `noconsole`) and the Jupyter and non-TTY guards. An unrecognized configured value (or a non-table `[console]` section) is recorded as `"off"`. The mode actually used is `console.capture_mode`. |
| `subprocesses_enabled` | bool | Whether the subprocess spy was installed for this run. Lets tooling distinguish "subprocess tracking was OFF" from "on but no subprocesses ran" (an empty `subprocesses` list is otherwise ambiguous). |
| `file_provenance_available` | bool | Whether file-open provenance was available (a run was active and `pubrun.open` was importable). `data_files` is filled only by `pubrun.open()`, `pubrun.register_file()`, `pubrun.register_input()`, and `pubrun.register_output()`; an empty `data_files` section means none of those APIs were used, not that provenance was unavailable. |
| `capture_state` | object | See [Capture State](#capture-state). Reports `{"status": "complete"}` when every enabled section succeeded, or `{"status": "partial", "detail": "capture degraded in: <sorted failed sections>"}` whenever any section failed (covering both escaping exceptions recorded in `errors.records` and self-caught engine returns whose own `capture_state.status` is `"failed"`). |

---

## `pubrun_imports`

Import-mode provenance metadata. Records how pubrun was imported, which mode was selected, and whether any conflicts occurred. Absent on `pubrun exec` manifests, because no Python import selects a mode in the wrapper process.

| Field | Type | Description |
|---|---|---|
| `selected_mode` | string \| null | The effective import mode: `"auto"`, `"noauto"`, `"nopatch"`, `"noconsole"`, `"minimal"`, or `"full"`. |
| `selected_behavior` | object \| null | Effective behavior flags: `{"auto_start": bool, "global_hooks": bool, "patch_subprocesses": bool, "patch_console": bool, "signal_hooks": bool}`. Includes `"force_console": true` only for `"full"`. |
| `selected_by` | string \| null | Who selected the mode (for example `"pubrun"`, `"pubrun.<mode>"` such as `"pubrun.noauto"` or `"pubrun.minimal"`, or `"cli:pubrun run --mode"`). |
| `selected_source` | string \| null | Where the selection came from: `"cli:pubrun run --mode"`, `"default"`, `"explicit"` (a `pubrun.<mode>` import), `"env:PUBRUN_IMPORT_MODE"`, `"env:PUBRUN_AUTO_START"`, `"config:[imports].mode"`, or `"config:[core].auto_start"`. |
| `selected_at_utc` | float \| null | Timestamp when the mode was selected. |
| `core_loaded` | bool | Whether `pubrun.core` was loaded (irreversible work started). |
| `conflict_policy` | string \| null | The active conflict policy: `null` until a conflicting import-mode request occurs, then `"warn"`, `"error"`, or `"ignore"`. |
| `conflicts_detected` | int | Number of conflicting import-mode requests observed. |
| `requests` | list[object] | History of import-mode selection requests (at most 50 requests are recorded; see below). |

### `pubrun_imports.requests[]`

| Field | Type | Description |
|---|---|---|
| `timestamp_utc` | float | When this request was made. |
| `requested_mode` | string | The mode that was requested. |
| `selected_by` | string | Identifier for the requester. |
| `effective_behavior` | object | Behavior flags for the requested mode: `{"auto_start": bool, "global_hooks": bool, "patch_subprocesses": bool, "patch_console": bool, "signal_hooks": bool}`. Includes `"force_console": true` only for `"full"`. |
| `selected` | bool | Whether this request won (first request always wins). |
| `conflict` | bool | Whether this request conflicted with the already-selected mode. |
| `core_loaded_at_request` | bool | Whether `pubrun.core` was already loaded when this request arrived. |
| `caller` | object \| null | Optional caller provenance: `{"filename": str, "line_number": int, "function": str}`. |

---

## `status`

Run outcome.

| Field | Type | Description |
|---|---|---|
| `outcome` | string | Values written by `pubrun`: `"running"` (startup and in-progress manifests), `"completed"`, `"failed"`, `"interrupted"`, `"crashed"`, and `"ghost"`. Plain `pubrun status` and `pubrun show` write `"crashed"` into a run directory when they close out a confirmed dead local lock file, unless a `reconciliation.json` sidecar (or symlink) is already present. Once a run directory carries `reconciliation.json`, `pubrun status` never overwrites `manifest.json`. `"partial"` and `"unknown"` are in the schema enum, though `pubrun` does not write them directly; readers display `"unknown"` when the field is missing. See [`pubrun.stop()`](api.md#pubrunstop) for the outcome classification rules. |
| `exit_code` | int \| null \| absent | Present on `pubrun exec` runs: `null` in the startup manifest before the wrapped command exits, then the wrapped command's exit code once finalized (including `128 + N` when terminated by signal `N`). Absent on in-process Python runs. |
| `signal` | int \| null \| absent | Present on `pubrun exec` runs: the positive Portable Operating System Interface (POSIX) signal number that terminated the wrapped command, else `null`. Absent on in-process Python runs. |
| `capture_state` | object | See [Capture State](#capture-state). |

> [!NOTE]
> `pubrun status` displays a `broken pipe` status (yellow) for runs that completed but received SIGPIPE. This is a **display-level classification only** - the manifest outcome remains `"completed"` and the exit code is unchanged. Check the `signals.signals_received` array for the raw SIGPIPE record.

---

## Common Objects

### Capture State

Every manifest section includes a `capture_state` object indicating the status of that capture.

| Field | Type | Description |
|---|---|---|
| `status` | string | `"complete"`, `"partial"`, `"unavailable"`, `"suppressed"`, `"failed"`, `"pending"`, or `"timeout"`. |
| `detail` | string | Optional single-line diagnostic context. For `"failed"` sections and capture errors, `detail` is bounded to at most 240 characters and redacted via `format_safe_error_detail()`. |
| `warnings` | list[string] | Optional list of non-fatal warning strings associated with the section. |

- `complete`: Data captured successfully.
- `partial`: Some data captured, but errors occurred.
- `unavailable`: The data source was not accessible (e.g., no git repo).
- `suppressed`: Capture was disabled by configuration (a `capture.*` `depth`/`mode` set to `off`).
- `failed`: Capture attempted but failed entirely.
- `pending`: Transient: the section is captured asynchronously by the background hardware thread and had not completed when the manifest was written. Seen in the **startup manifest** (written at `start()`) and therefore in a run that **crashed before finalizing** - the `hardware`/`host`/`filesystem` sections are `pending` until the thread fills them in. A normally-finalized manifest never leaves a section `pending`.
- `timeout`: The capture's external tool did not respond within its configured timeout or total budget (e.g. `git` on a slow/large repository, or a hung GPU query). Distinct from `unavailable` so a slow repo is never mislabeled as "not a git repository". See `[capture.git].timeout`, `[capture.git].total_timeout`, `[capture.hardware].timeout`, and `[capture.hardware].total_timeout`.

### Redacted Values

Sensitive values use a standard `redacted_value` object:

**Plain (not redacted):**
```json
{"representation": "plain", "value": "/home/user"}
```

**Redacted:**
```json
{"representation": "redacted"}
```

**Hashed (when `[redaction].representation = "hashed"`):**
```json
{"representation": "hashed", "hash_algorithm": "sha256", "hash_value": "<64 hex characters>"}
```

**Unavailable (when no value exists, for example `git.remote_url` with no remote):**
```json
{"representation": "unavailable"}
```

`schemas/manifest.schema.json` (`$defs.redacted_value`) also allows `"suppressed"` and accepts both the flat runtime hashed representation (`hash_algorithm` and `hash_value`) and the nested `hash: {"algorithm": "...", "value": "..."}` object for interoperability.

---

## Lock File (`.pubrun.lock`)

While a run is active, a `.pubrun.lock` JSON file exists in the run directory. It is removed on normal finalization. If the process is killed without cleanup (SIGKILL, OOM, power loss), the lock file persists and is used by `pubrun status` to detect crashed/orphaned runs.

| Field | Type | Description |
|---|---|---|
| `pid` | int | Process Identifier (PID) of the running script on in-process Python runs, or of the wrapped child process on `pubrun exec` runs. |
| `wrapper_pid` | int | Present on `pubrun exec` runs only: PID of the `pubrun exec` wrapper process, while `pid` holds the wrapped child's PID. |
| `started_at_utc` | float | POSIX epoch timestamp of when the run started. Used with PID to detect PID recycling. |
| `script` | string | Script name (stem of `sys.argv[0]`). |
| `run_id` | string | 8-character hex run ID. |
| `hostname` | string | Machine hostname. |
| `git_commit` | string \| null | Git commit hash at start, or `null` if not in a repo. |
| `cwd` | string | Working directory of the process. |
| `argv` | list[string] | Command-line arguments (excluding `sys.argv[0]`). Sensitive values are redacted. |
| `sys_argv` | list[string] | Full `sys.argv` list (including `sys.argv[0]`). Sensitive values are redacted. Used when reconstructing invocation commands from a lock file (for example during crashed-run closeout or `pubrun rerun`). |
| `import_mode` | string \| null | The active import mode (`"auto"`, `"noauto"`, `"nopatch"`, `"noconsole"`, `"minimal"`, or `"full"`). Omitted on `pubrun exec` runs. |
| `import_selected_by` | string \| null | Who selected the mode (e.g., `"pubrun"`, `"pubrun.noauto"`). Omitted on `pubrun exec` runs. |
| `exec_wrapper` | bool | `true` on `pubrun exec` runs; absent on in-process Python runs. |
| `module_name` | string | Optional resolved Python module or package name when executed via `python -m <module>`; omitted otherwise. |
| `inline_code` | string | Optional whitespace-collapsed, bounded (up to 200 characters), and redacted preview of inline code passed via `python -c`; omitted otherwise. |
| `scheduler` | object | Optional compact scheduler subset (`kind`, `job_id`, `array_job_id`, `array_task_id`, `job_name`, omitting absent keys) captured from `os.environ` before writing `.pubrun.lock` so live and crashed scheduler tasks group in `pubrun status`. Omitted outside a detected scheduler allocation. |
| `group_id` | string | Optional user-supplied run group identifier (`PUBRUN_GROUP` / `pubrun.start(group=...)`), preserved on crash closeout. Omitted when unset. |
| `run_label` | string | Optional user-supplied human-readable label for the run, omitted when unset; written by both in-process Python and `pubrun exec` runs. |
| `parent_run_id` | string | Optional parent run identifier when explicitly recorded under an active `PUBRUN_PARENT_RUN_ID`, omitted when unset; written by both in-process Python and `pubrun exec` runs. |
| `boot_id` | string | Optional Linux-only kernel boot Universally Unique Identifier (UUID) read from `/proc/sys/kernel/random/boot_id` with zero subprocesses. Stored solely in ephemeral `.pubrun.lock` (never written into `manifest.json` or `reconciliation.json`) so local reconciliation can detect host reboots before checking Process Identifier (PID) liveness. |
| `cgroup_version` | int | Optional Linux-only control group (cgroup) hierarchy version (`1` or `2`) read from `/proc/self/cgroup` with zero subprocesses. Stored solely in ephemeral `.pubrun.lock` (never in `manifest.json`). |
| `cgroup_path` | string | Optional Linux-only relative cgroup path validated against traversal. Stored solely in ephemeral `.pubrun.lock` (never written into `manifest.json` or `reconciliation.json`). |
| `cgroup_oom_kill_start` | int | Optional Linux-only startup baseline `oom_kill` counter read from cgroup v2 `memory.events` or cgroup v1 `memory.oom_control` (with `/proc/self/mountinfo` mount lookup fallback). Stored solely in ephemeral `.pubrun.lock` (never in `manifest.json`). |
| `cgroup_oom_group_kill_start` | int | Optional Linux-only startup baseline `oom_group_kill` counter read from cgroup v2 `memory.events`. Stored solely in ephemeral `.pubrun.lock` (never in `manifest.json`). |

**Example:**
```json
{
  "pid": 12345,
  "started_at_utc": 1780250544.068,
  "script": "train",
  "run_id": "a1b2c3d4",
  "hostname": "gpu-node-07",
  "git_commit": "3df16cf",
  "cwd": "/home/user/project",
  "argv": ["--epochs", "100", "--lr", "0.001"],
  "sys_argv": ["train.py", "--epochs", "100", "--lr", "0.001"],
  "import_mode": "auto",
  "import_selected_by": "pubrun"
}
```

---

## `extensions` (optional)

Present only when the run called `pubrun.register_metadata()` with at least one key-value pair. Omitted completely when no metadata was registered.

| Field | Type | Description |
|---|---|---|
| `metadata` | object | User-supplied top-level key-value map populated by `pubrun.register_metadata(data=None, **fields)`. Repeated calls merge by top-level key (later values replace earlier values for the same key). All values are strict RFC 8259 JSON without `NaN` or `Infinity`. |

**Example:**
```json
{
  "metadata": {
    "dataset": "v3",
    "lr": 0.005,
    "batch_size": 64
  }
}
```

When exporting a portable bundle, `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens inside `extensions.metadata` while keeping non-identifying values.

---

## `determinism` (optional)

Present only when the run called `pubrun.register_seed()`. Omitted completely when no seeds were registered. `[capture.determinism]` stays reserved (no automatic seed capture is implemented).

| Field | Type | Description |
|---|---|---|
| `registered_seeds` | list[object] | Ordered list of seeds recorded via `pubrun.register_seed(value, name="seed")`. Re-registering the same whitespace-stripped `name` replaces its value in place while preserving list order. |
| `capture_state` | object | Always `{"status": "complete"}` when seeds are recorded. See [Capture State](#capture-state). |

### `determinism.registered_seeds[]`

| Field | Type | Description |
|---|---|---|
| `name` | string | Non-empty seed label with leading and trailing whitespace stripped (defaults to `"seed"`). |
| `value` | any JSON value | Strict RFC 8259 JSON seed value (never `null`, `NaN`, or `Infinity`). |

`schemas/manifest.schema.json` (`$defs.determinism_section`) also defines `determinism.python_hash_seed`; `pubrun` never writes this field.

**Example:**
```json
{
  "registered_seeds": [
    {"name": "seed", "value": 42},
    {"name": "numpy", "value": 7}
  ],
  "capture_state": {"status": "complete"}
}
```

`pubrun inspect` counts entries in `determinism.registered_seeds` alongside `events.jsonl` seed annotations and suggests `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) when none are recorded. When exporting a portable bundle, `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens inside `determinism.registered_seeds` while keeping non-identifying values.

---

## `scheduler` (optional)

Present only when a supported batch scheduler environment is detected from `os.environ` with zero subprocess calls, checked in precedence order: Slurm (`SLURM_JOB_ID` or `SLURM_ARRAY_JOB_ID`), Portable Batch System (PBS, including Torque: `PBS_JOBID`), Load Sharing Facility (LSF: `LSB_JOBID`), and Sun Grid Engine (SGE: `JOB_ID` together with at least one SGE marker `SGE_TASK_ID`, `SGE_ROOT`, or `SGE_O_HOST`). Omitted completely on non-HPC runs.

| Field | Type | Description |
|---|---|---|
| `kind` | string | Scheduler kind: `"slurm"`, `"pbs"`, `"lsf"`, or `"sge"` (schema also permits `"unknown"`). |
| `job_id` | string \| null | Trimmed job identifier: `SLURM_JOB_ID` (Slurm), `PBS_JOBID` (PBS), `LSB_JOBID` (LSF), or `JOB_ID` (SGE). |
| `array_job_id` | string \| null | Array parent identifier when the run is an array task: `SLURM_ARRAY_JOB_ID` (Slurm); prefix before `[` in `PBS_JOBID` or full `PBS_JOBID` when an array index is present (PBS); `LSB_JOBID` when `LSB_JOBINDEX > 0` (LSF); or `JOB_ID` when `SGE_TASK_ID` is non-empty and not `"undefined"` (SGE). Omitted for non-array jobs. |
| `array_task_id` | string \| null | Array task index when the run is an array task: `SLURM_ARRAY_TASK_ID` (Slurm); first non-empty of `PBS_ARRAY_INDEX`, `PBS_ARRAYID`, or bracketed digits in `PBS_JOBID` (PBS); positive integer string from `LSB_JOBINDEX` (LSF); or non-`"undefined"` `SGE_TASK_ID` (SGE). Omitted for non-array jobs. |
| `array_task_count` | integer \| null | Non-negative integer parsed from `SLURM_ARRAY_TASK_COUNT` (Slurm only; omitted when malformed, negative, or for PBS, LSF, and SGE). |
| `job_name` | string \| null | Trimmed job name from `SLURM_JOB_NAME` (Slurm), `PBS_JOBNAME` (PBS), `LSB_JOBNAME` (LSF), or `JOB_NAME` (SGE), passed through secret heuristics redaction when `[redaction].env_enabled` is `true`. |
| `partition` | string \| null | Trimmed partition or queue name from `SLURM_JOB_PARTITION` (Slurm), `PBS_QUEUE` (PBS), `LSB_QUEUE` (LSF), or `QUEUE` (SGE). |
| `capture_state` | object | `{"status": "complete"}` for live capture, or `{"status": "partial"}` when preserved by crashed-run closeout from `.pubrun.lock`. |

**Example:**
```json
{
  "kind": "slurm",
  "job_id": "2352979_42",
  "array_job_id": "2352979",
  "array_task_id": "42",
  "array_task_count": 500,
  "job_name": "train-sweep",
  "partition": "gpu",
  "capture_state": {"status": "complete"}
}
```

---

## Reconciliation Sidecar (`reconciliation.json`)

When a user runs Command-Line Interface (CLI)-only `pubrun status --reconcile`, terminal out-of-band verdicts for unfinalized runs are persisted to an optional, immutable, write-once `reconciliation.json` sidecar inside the run directory. Reconciliation **never** creates, modifies, or overwrites `manifest.json`.

The formal JSON Schema is at [`schemas/reconciliation.schema.json`](../schemas/reconciliation.schema.json) (`additionalProperties: false`, strict RFC 8259 JSON with `allow_nan=False`).

| Field | Type | Required | Description |
|---|---|---|---|
| `schema_version` | string | Yes | Always `"1.0"`. |
| `record_type` | string | Yes | Always `"pubrun-reconciliation"`. |
| `run_id` | string \| null | Yes | Identifier of the reconciled run, or `null` when unavailable from lock and manifest metadata. |
| `reconciled_at_utc` | float | Yes | Coordinated Universal Time (UTC) timestamp when reconciliation produced this record, stored as a finite Portable Operating System Interface (POSIX) epoch float (never an ISO 8601 string). |
| `adapter` | string | Yes | Registered reconciliation adapter name (`^[a-z][a-z0-9_-]{0,63}$`, for example `"slurm"`, `"pbs"`, `"lsf"`, `"sge"`, or `"local"`). |
| `status` | string | Yes | Terminal run status determined out of band: `"completed"`, `"failed"`, `"interrupted"`, or `"crashed"`. |
| `reason` | string | Yes | Machine-readable terminal reason token (`^[a-z][a-z0-9_]{0,63}$`). Canonical built-in tokens: `completed`, `oom_killed`, `timeout`, `cancelled`, `preempted`, `node_fail`, `host_rebooted`, `failed`, and `process_missing`. |
| `confidence` | string | Yes | Adapter confidence level: `"high"`, `"medium"`, or `"low"`. |
| `final` | bool | Yes | Always `true`; non-terminal states (such as still-running jobs) are never written to `reconciliation.json`. |
| `detail` | string | Yes | Single-line, ANSI-stripped, heuristically redacted human-readable explanation capped at 500 characters. |
| `exit_code` | int \| null | No | Observed process or scheduler exit code when known, otherwise `null`. |
| `signal` | int \| null | No | Positive POSIX signal number (`>= 1`) when termination by signal is known, otherwise `null`. |
| `signal_name` | string \| null | No | Symbolic signal name (for example `"SIGKILL"`) when termination by signal is known, otherwise `null`. |
| `started_at_utc` | float \| null | No | Run start time as a finite POSIX epoch float, or `null` when unavailable. |
| `ended_at_utc` | float \| null | No | Observed terminal end time as a finite POSIX epoch float, or `null` when not reliably known. |
| `elapsed_seconds` | float \| null | No | Observed non-negative elapsed duration in seconds, or `null` when unavailable. |
| `evidence` | object | Yes | Adapter-specific structured evidence supporting the classification. Evidence keys are always stored as strings, and any value that JSON cannot represent is stored as its string form. Built-in adapters omit raw host `boot_id` UUIDs, omit User Identifier (UID)-bearing cgroup paths, and strip trailing `by <uid|username>` suffixes from Slurm `CANCELLED` states. |

**Sidecar invariants:**

- **POSIX epoch floats only:** `reconciled_at_utc`, `started_at_utc`, and `ended_at_utc` follow the repository timestamp rule (finite POSIX epoch floats from `time.time()` or UTC-parsed scheduler timestamps, never ISO 8601 strings).
- **Write-once immutability:** `write_reconciliation()` writes to a temporary file with `os.fsync()` and publishes it race-free via `os.link()` (falling back to `os.open()` with `O_CREAT | O_EXCL | O_NOFOLLOW` when the filesystem rejects hard links) followed by parent-directory `fsync`. Existing valid or malformed `reconciliation.json` files are never overwritten.
- **Symlink refusal:** Both `load_reconciliation()` and `write_reconciliation()` refuse symlinked run directories and symlinked `reconciliation.json` targets.
- **Zero `manifest.json` mutation:** Reconciliation never touches `manifest.json`, and once `reconciliation.json` exists in a run directory, subsequent `pubrun status` calls skip crashed-run `manifest.json` closeout for that run.

---

## Meta Snapshot

The `pubrun meta` command generates a similar JSON structure, with `manifest_type` set to `"pubrun-meta-snapshot"` instead of `"pubrun-manifest"`. A snapshot holds `manifest_type`, `timing.started_at_utc` (used for the parent-age check during hydration), `hardware`, `python`, `packages`, `git`, `environment`, and `host`, and omits `schema_version`, `process`, `invocation`, `status`, `console`, and `resources`.

### Inheritance from a parent snapshot (`meta_ref`)

A child manifest's top-level `meta_ref` names a parent snapshot, resolved relative to the
child's run directory. Report and analysis callers (`pubrun show` and its hidden alias `report`,
`pubrun inspect`, `pubrun methods`, `pubrun rerun --preflight`, `pubrun diff`, `pubrun bundle`,
`pubrun res`, `pubrun cpu`, `pubrun mem`, the TUI, and `pubrun.diff()`) apply the parent at **report time**:

- **No change on disk:** hydration builds an in-memory copy. `manifest.json` is never
  rewritten, so the recorded file always shows what the child itself captured.
- **What is filled:** the hydrable sections `hardware`, `host`, `process`, `python`, `packages`,
  `environment`, and `git`, and only when the child section is missing or its capture status is
  `suppressed`, `off`, `unavailable`, `unknown`, or `partial`. A section the child captured
  directly is never replaced.
- **`is_hydrated`:** each filled section is a copy of the parent section with
  `"is_hydrated": true` added. The key appears only in the hydrated view, never in a written
  manifest.
- **Evidence status:** the reproducibility assessment classifies filled sections as
  `inherited`, distinct from `observed` data the child recorded directly.
- **Snapshot checks:** the assessment reports a parent that is missing, blocked by the
  `[report].allow_external_meta_ref` / `[report].meta_ref_allowed_dirs` policy, not a `.json`
  file, malformed, or not a `"pubrun-meta-snapshot"`. It also reports a parent whose
  `timing.started_at_utc` is more than one day before the child run or later than it, and a
  parent whose `host.hostname`, `host.os_name`, `python.version`, or `git.commit` differs from
  the child's directly observed value.
- **Script modification time:** when `invocation.script.mtime` is later than the parent
  snapshot, the assessment flags script drift. The reverse does not hold: an unchanged script
  modification time does not prove the child ran with the parent's dependencies, because
  packages can change without the script changing.

---

[README](../README.md) | [Architecture](architecture.md) | [Functional Spec](functional_spec.md) | [API](api.md) | [CLI](cli.md) | [Configuration](configuration.md) | [Manifest](manifest.md) | [Performance](performance.md) | [Research Use](research-use.md) | [HPC](hpc.md) | [Changelog](../CHANGELOG.md)
