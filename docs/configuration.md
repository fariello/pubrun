[README](../README.md) | [Architecture](architecture.md) | [Functional Spec](functional_spec.md) | [API](api.md) | [CLI](cli.md) | [Configuration](configuration.md) | [Manifest](manifest.md) | [Performance](performance.md) | [Research Use](research-use.md) | [HPC](hpc.md) | [Changelog](../CHANGELOG.md)

# pubrun Configuration Reference

`pubrun` uses a hierarchical TOML configuration system. Every setting has a sensible default - you only need a config file if you want to change something.

---

## Configuration Discovery

`pubrun` looks for configuration in these locations, applied in this precedence order (highest to lowest):

| Priority | Source | Example |
|---|---|---|
| 1 (highest) | API overrides | `pubrun.start(output_dir="./my_runs")` |
| 2 | Environment variables | `PUBRUN_OUTPUT_DIR=/scratch/runs` |
| 3 | Local project config | Nearest ancestor `.pubrun.toml` and/or `.config/pubrun/config.toml` (walking up from CWD up to 64 levels, stopping at `.git`, `Path.home()`, mount boundaries, or POSIX world-writable ancestors; disable walking with `PUBRUN_NO_CONFIG_WALK=1`) |
| 4 | User home config | `$XDG_CONFIG_HOME/pubrun/config.toml`, else `~/.config/pubrun/config.toml` (`%APPDATA%/pubrun/config.toml` on Windows); an empty `XDG_CONFIG_HOME` or `APPDATA` is treated as unset |
| 5 (lowest) | Built-in defaults | `default.toml` (shipped with the library) |

The local project config is a **single precedence tier** (both `.pubrun.toml` and `.config/pubrun/config.toml` inside the nearest matched project directory are merged into one layer; configs from higher ancestors are never merged). When both files exist in that directory, `.pubrun.toml` takes precedence (it is applied last). Upward discovery stops after inspecting a directory containing `.git` (directory or file) or `Path.home()` (never treating `~/.config/pubrun/config.toml` as local), stops before any POSIX world-writable ancestor (`S_IWOTH`, such as `/tmp`) or mount-boundary change, and can be restricted to CWD only by setting `PUBRUN_NO_CONFIG_WALK=1`.

The import mode chosen at `import pubrun` time (`[imports].mode` or `[core].auto_start`) and the import-conflict policy `[imports].on_conflict` use the same upward discovery and boundary rules, checking the matched project directory's `.pubrun.toml`, then its `.config/pubrun/config.toml`, then the user home config. The first file that sets a valid value decides, `[imports].mode` wins over `[core].auto_start` within one file, and `PUBRUN_IMPORT_CONFLICT` overrides all files.

> **See what actually resolved:** `pubrun show config` prints the fully-resolved configuration and
> annotates any key that a higher-precedence layer overrode (e.g. a local `.pubrun.toml` value that
> shadowed a built-in default), so you can see not just the effective value but *why*. Use
> `pubrun show run config [<id>]` for the exact config a past run used, or `pubrun show default config`
> for the built-in defaults. See the [CLI reference](cli.md#show-config-inspect-resolved-configuration).

### Generating a Configuration File

```bash
pubrun init                               # Create .pubrun.toml in the current project
pubrun --create-config                    # Interactive prompt (project or user-global)
pubrun --create-config .pubrun.toml       # Write to specific path
```

### Viewing the Default Configuration

```bash
pubrun show default config
```

---

## Configuration Sections

### `[core]`

Core behaviors governing run initialization and storage.

| Key | Type | Default | Description |
|---|---|---|---|
| `profile` | string | `"default"` | **Deprecated and inert.** Accepts `"minimal"`/`"default"`/`"deep"` but has **no effect** - `profile` never controlled capture depth and is not wired to any capture engine. Setting it to a non-default value records a deprecation notice in the run manifest (surfaced by `pubrun status`/`inspect`/`show`). To control capture depth, set the specific `capture.*` keys (e.g. `[capture.hardware].depth`, `[capture.packages].mode`). |
| `output_dir` | string | `""` | Base directory for run output. An empty or whitespace-only value defaults to `./runs/` in the current working directory. Supports `$VAR`, `${VAR}`, `${VAR:-default}` fallback, and `~` home expansion (logging a warning if an unexpanded `$VAR` remains). A relative path declared in a local project config (`.pubrun.toml` or `.config/pubrun/config.toml`) anchors to that project's root directory; relative paths from user config, `PUBRUN_OUTPUT_DIR`, or API `pubrun.start(output_dir=...)` remain CWD-relative. Overridden by `PUBRUN_OUTPUT_DIR` (above `.pubrun.toml`) or by explicit `pubrun.start(output_dir=...)` / CLI `--dir`. |
| `group` | string | `""` | Optional user-supplied run group identifier (for example a sweep or study name) recorded in `manifest["run"]["group_id"]` and collapsed into a rollup row in `pubrun status`. Overridden by `PUBRUN_GROUP` or `pubrun.start(group="...")`. |
| `label` | string | `""` | Optional user-supplied human-readable run label recorded in `manifest["run"]["run_label"]` and `.pubrun.lock["run_label"]` (trimmed and sanitized; blank values are omitted). Overridden by `PUBRUN_LABEL`, `pubrun.start(label="...")`, or `pubrun exec --label`. |
| `auto_start` | bool | `true` | If `true`, `import pubrun` automatically starts a trace. If `false`, you must call `pubrun.start()` explicitly. This key is consulted only when the same config file does not also set `[imports].mode`, because `[imports].mode` wins within one file. A file written by `pubrun init` or `pubrun --create-config` copies `default.toml` and sets `[imports].mode = "auto"`, so set `[imports].mode = "noauto"` in those files to disable auto-start. |
| `artifact_durability` | string | `"fsync"` | Explicit disk-synchronization policy for `manifest.json` and `config.resolved.json`, separate from atomic visibility. Valid values: `"fsync"` (default), `"finalize"`, `"atomic"`, `"strict"`. Invalid values log one warning per distinct value and fall back to `"fsync"`. See [Artifact durability policy](#artifact-durability-policy) below. |
| `meta_ref` | string | *(none)* | Path to a parent `meta.json` snapshot for HPC hydration. Also set by `PUBRUN_META_REF` or `pubrun.start(meta_ref=...)`. |

#### Artifact durability policy

Atomic visibility is always active under every policy: `pubrun` writes `manifest.json` and `config.resolved.json` to a unique temporary file, calls `flush()`, and swaps the file into place with `os.replace()` so concurrent readers (such as `pubrun status`) never observe truncated JSON. The `[core].artifact_durability` setting controls whether `pubrun` also forces operating-system synchronization:

- `"fsync"` (default): Calls file `os.fsync()` before `os.replace()` on every startup, refresh, and finalized write. Preserves file crash durability without synchronizing the parent directory.
- `"finalize"`: Skips `os.fsync()` on intermediate startup and refresh snapshots while keeping atomic visibility. Calls file `os.fsync()` on finalized artifacts during `write_artifacts()`. When `config.resolved.json` did not change after startup, `pubrun` synchronizes the existing file in place (`open(..., "r+b")` followed by `os.fsync()`) without rewriting it, falling back to an atomic rewrite only on `OSError`.
- `"atomic"`: Uses unique temporary files, `flush()`, and `os.replace()` with zero `os.fsync()` calls. Preserves atomic visibility for concurrent readers while delegating disk flush timing to the operating system.
- `"strict"`: Calls file `os.fsync()` before `os.replace()` and then runs a best-effort Portable Operating System Interface (POSIX) parent-directory `os.fsync()` (opened with `O_DIRECTORY` and `O_CLOEXEC`) after `os.replace()`.

Platform and filesystem limits:

- **Linux:** Uses POSIX `fsync(2)` on files, and on parent directories in `"strict"` mode.
- **macOS:** Uses POSIX `fsync(2)`, not `F_FULLFSYNC`, so drive-level write caches are not guaranteed to flush to physical media.
- **Windows:** Uses `FlushFileBuffers` on files only. Parent-directory synchronization is unsupported and skipped cleanly in `"strict"` mode.
- **Shared or network filesystems (NFS, Lustre):** Each `fsync` triggers synchronous network writeback and remote procedure call (RPC) round trips, which increases latency. Parent-directory `fsync` in `"strict"` mode falls back cleanly if the filesystem rejects directory sync with `OSError`. See [HPC](hpc.md#the-most-common-pitfall-pubrun-or-your-runs-on-a-network-filesystem) and [Durability Trade-offs](performance.md#durability-trade-offs-and-local-versus-shared-storage-nfs--lustre).

### `[imports]`

Controls import-time behavior. These settings determine what happens when `import pubrun` is executed.

| Key | Type | Default | Description |
|---|---|---|---|
| `mode` | string | `"auto"` | Import behavior preset: `"auto"` (start tracking on import), `"full"` (start tracking and force console capture on - the opposite of `"noconsole"`), `"noauto"` (load API only, start manually), `"nopatch"` (start tracking but skip global hooks), `"noconsole"` (start tracking, skip console wrapping), `"minimal"` (load API only, no hooks). An in-code `import pubrun.<mode>` overrides this key and any env var; only `pubrun run --mode` overrides the in-code import. |
| `on_conflict` | string | `"warn"` | What to do if a later import requests a different mode: `"ignore"`, `"warn"`, or `"error"`. |
| `record_provenance` | bool | `true` | **Reserved (currently without effect).** Intended to toggle import-mode provenance recording. Regardless of this setting, `pubrun` always records the caller's file name exactly as Python reports it (often an absolute path), its line number, and its function name. While walking the call stack, `pubrun` skips any frame whose file path contains `pubrun`, `importlib`, or `<frozen`, so a script stored under a directory whose name contains `pubrun` is recorded as the next outer frame, or as no caller. |
| `provenance_depth` | int | `3` | **Reserved (currently without effect).** Intended to set the number of external caller frames captured for diagnostics. |
| `provenance_path_mode` | string | `"relative"` | **Reserved (currently without effect).** Intended to control how caller paths appear in provenance (`"absolute"`, `"relative"`, `"basename"`, or `"redacted"`). Regardless of this setting, `pubrun` records the caller's file name exactly as Python reports it (often an absolute path), its line number, and its function name. While walking the call stack, `pubrun` skips any frame whose file path contains `pubrun`, `importlib`, or `<frozen`, so a script stored under a directory whose name contains `pubrun` is recorded as the next outer frame, or as no caller. |
| `max_requests` | int | `50` | **Reserved (currently without effect).** Intended to configure the maximum number of import-mode requests retained in metadata. Currently, at most 50 requests are kept (hard-coded). |

> [!NOTE]
> You can also use namespaced imports as an alternative to config:
> ```python
> import pubrun.full as pubrun     # Equivalent to mode = "full"
> import pubrun.noauto as pubrun   # Equivalent to mode = "noauto"
> import pubrun.nopatch as pubrun  # Equivalent to mode = "nopatch"
> import pubrun.noconsole as pubrun # Equivalent to mode = "noconsole"
> import pubrun.minimal as pubrun  # Equivalent to mode = "minimal"
> ```
> An in-code import mode overrides this config key and env vars; only
> `pubrun run --mode` overrides the in-code import.

### `[console]`

Controls interception and logging of stdout and stderr. Mode values are case-insensitive (leading and trailing whitespace is ignored). An unrecognized `capture_mode`, `non_tty_mode`, or `jupyter_mode` value logs a warning and turns console capture off (`"off"`). If `[console]` is not a TOML table, it is ignored and console capture stays `"off"`.

| Key | Type | Default | Description |
|---|---|---|---|
| `capture_mode` | string | `"off"` | `"off"` - no capture (default, zero-footprint); `"basic"` - tee stdout/stderr to text files; `"standard"` - tee with timestamps on each line; `"deep"` - reserved for future structured capture (currently same as standard). Values are case-insensitive; an unrecognized value logs a warning and resolves to `"off"`. |
| `non_tty_mode` | string | `"inherit"` | Override capture behavior when stdout is not a TTY (piped or redirected): `"inherit"` (use the base mode as-is), `"off"`, `"basic"`, `"standard"`, or `"deep"`. Values are case-insensitive; an unrecognized value logs a warning and resolves to `"off"`. Applies only when the base capture mode is not `"off"` (that is, `capture_mode` is not `"off"`, or `import pubrun.full` forces the base mode to `"standard"`). |
| `jupyter_mode` | string | `"off"` | Override capture behavior when running inside Jupyter/IPython: `"off"`, `"basic"`, `"standard"`, or `"deep"`. Default `"off"` auto-disables capture in notebooks; set to `"standard"` to keep capture active in Jupyter. Values are case-insensitive; an unrecognized value logs a warning and resolves to `"off"`. Applies only when the base capture mode is not `"off"` (that is, `capture_mode` is not `"off"`, or `import pubrun.full` forces the base mode to `"standard"`). |

### `[events]`

Controls the real-time `events.jsonl` stream.

| Key | Type | Default | Description |
|---|---|---|---|
| `enabled` | bool | `true` | Whether to write events (phases, annotations) to `events.jsonl`. |
| `max_tracked_events` | int | `1000000` | Maximum number of regular events written per run. When exhausted, non-critical events are silently dropped. Critical events (annotations, phases) bypass this limit up to a secondary cap of 10x this value (minimum 10,000). |
| `flush_interval_events` | int | `100` | Number of non-critical events to buffer before flushing to disk. Higher values improve throughput but increase data-loss window on hard crashes. Critical events (annotations, phases) always flush immediately regardless. |
| `on_inactive_annotate` | string | `"ignore"` | Behavior when an active-run API function is called with no active run: `"ignore"`, `"warn"`, or `"error"`. Applies to `annotate()`, `phase()`, `report()`, `artifact()`, `register_file()`, `register_input()`, `register_output()`, `register_metadata()`, and `register_seed()`. |

### `[redaction]`

Security policies for preventing secret leakage into manifest files.

| Key | Type | Default | Description |
|---|---|---|---|
| `sensitive_keys_regex` | string | *(see below)* | Regex pattern for detecting sensitive variable names. |
| `representation` | string | `"redacted"` | How detected sensitive environment-variable values are masked: `"redacted"` (destructive) or `"hashed"` (SHA-256). Applies to environment-variable values only; a sensitive command-line value is always replaced by the literal string `"[REDACTED]"` regardless of this setting. Any value other than `"hashed"` is treated as `"redacted"`. |
| `env_enabled` | bool | `true` | Whether to redact matching environment variable values. |
| `argv_enabled` | bool | `true` | Whether to redact matching CLI argument values in `sys.argv` and subprocess records. |

**Default sensitive_keys_regex:**
```
(?i)(password|secret|token|api_key|key|auth|cred|private|conn_str|connection_string|database_url|dsn|signing|bearer)
```

When `[redaction].env_enabled = true` (the default; skipped when `env_enabled = false`), `pubrun` still scans the value of every environment variable whose name does not match `sensitive_keys_regex`. In those values, credentials in `scheme://user:pass@host` and `scheme://token@host` Uniform Resource Identifiers (URIs), `sk-` prefixed Application Programming Interface (API) keys, `Authorization` or `Proxy-Authorization` header credentials, and the word after `bearer`, `token`, or `auth` are replaced with `[REDACTED]`. A value that parses as JavaScript Object Notation (JSON) is redacted key by key.

> [!IMPORTANT]
> Redaction is **destructive by default**. Sensitive environment-variable values are replaced with `{"representation": "redacted"}` (the environment-variable form; sensitive command-line values always become the literal string `"[REDACTED]"`) and no hashes are generated, to prevent brute-force rainbow table attacks. Switch to `representation = "hashed"` only if you need to verify whether a secret changed across runs.

---

### `[capture.environment]`

| Key | Type | Default | Description |
|---|---|---|---|
| `mode` | string | `"filtered"` | `"off"`: suppress the section (`capture_state.status = "suppressed"`); `"allowlist"`: capture only variables matching `allowlist`; `"filtered"`: capture all variables; `"full"`: capture all variables. Values are case-insensitive (leading and trailing whitespace is ignored), and a missing value means `"filtered"`. Any other value, or a non-table `[capture.environment]` section, captures no variables and records `capture_state.status = "failed"`. `"filtered"`, `"full"`, and `"allowlist"` all pass values through the secret redaction controlled by `[redaction].env_enabled`, so `"full"` and `"filtered"` currently produce the same values. |
| `depth` | string | `"standard"` | Capture depth for this category. `"off"` suppresses the section (`capture_state.status = "suppressed"`) without reading the environment. |
| `allowlist` | list | `[]` | Variable names captured when `mode = "allowlist"`. Each entry is an exact name or a shell-style glob matched with `fnmatch.fnmatchcase` (for example `["PATH", "SLURM_*"]`). Matching is case-insensitive on Windows (`win32`) and case-sensitive on POSIX systems. An empty or missing list captures no variables. Secret redaction from `[redaction]` still applies to matched variables, so `SLURM_API_TOKEN` matched by `SLURM_*` is still redacted. Ignored in other modes. |

### `[capture.packages]`

| Key | Type | Default | Description |
|---|---|---|---|
| `mode` | string | `"imported-only"` | `"off"`: disable package capture (the `packages` section records `capture_state.status = "suppressed"` and omits `mode`). `"imported-only"`: resolve modules loaded in `sys.modules` to their installed distributions. `"imported-transitive"`: imported distributions plus the recursive, cycle-safe closure of their declared dependencies whose Python Enhancement Proposal (PEP) 508 markers apply; optional extras of imported distributions are not guessed, and extras a parent requests (`pkg[extra]`) are followed. `"top-level-installed"`: installed distributions that no other installed distribution requires. `"full-environment"`: every installed distribution in the environment. All modes read metadata through `importlib.metadata` (offline, no subprocesses). An unrecognized value is treated as `"full-environment"`, recorded as `"full-environment"` in `packages.mode`, and noted in `packages.capture_state.warnings`. |
| `depth` | string | `"standard"` | **Reserved (currently without effect).** Use `mode` above to control package capture. |

When `mode` is not `"off"`, `pubrun` captures packages twice: a startup snapshot while the run initializes (so a crashed run still records what was loaded), and a refresh at finalization that is merged with the startup snapshot so imports made during the run are recorded too. No global import hook is installed, so a module imported after startup and removed from `sys.modules` before finalization is not observed; the manifest states this in `packages.coverage_notes`. See [Manifest: `packages`](manifest.md#packages) for the recorded fields and [Performance](performance.md#package-capture-startup-and-finalization-overhead-single-machine-local-measurements) for measured cost.

### `[capture.subprocesses]`

| Key | Type | Default | Description |
|---|---|---|---|
| `enabled` | bool | `true` | Whether to intercept `subprocess.Popen` and `os.system` calls. |
| `depth` | string | `"basic"` | **Reserved (currently without effect).** Use `enabled` above to control subprocess capture. |
| `max_tracked_commands` | int | `5000` | Stop recording after this many subprocesses to prevent OOM. |

### `[capture.process]`

| Key | Type | Default | Description |
|---|---|---|---|
| `enabled` | bool | `true` | Set to `false` to suppress the section (`capture_state.status = "suppressed"`), like `depth = "off"`. Not listed in `default.toml`, so it defaults to `true`. |
| `depth` | string | `"standard"` | Only `"off"` changes behavior, suppressing process metadata (PID, user, etc.) with `capture_state.status = "suppressed"`; every other value captures the same fields. |

### `[capture.host]`

| Key | Type | Default | Description |
|---|---|---|---|
| `enabled` | bool | `true` | Set to `false` to suppress the section (`capture_state.status = "suppressed"`), like `depth = "off"`. Not listed in `default.toml`, so it defaults to `true`. |
| `depth` | string | `"standard"` | Only `"off"` changes behavior, suppressing OS-level machine details with `capture_state.status = "suppressed"`; every other value captures the same fields. |

### `[capture.python]`

| Key | Type | Default | Description |
|---|---|---|---|
| `enabled` | bool | `true` | Set to `false` to suppress the section (`capture_state.status = "suppressed"`), like `depth = "off"`. Not listed in `default.toml`, so it defaults to `true`. |
| `depth` | string | `"standard"` | Only `"off"` changes behavior, suppressing Python runtime details with `capture_state.status = "suppressed"`; every other value captures the same fields. |

### `[capture.git]`

| Key | Type | Default | Description |
|---|---|---|---|
| `enabled` | bool | `true` | Set to `false` to suppress the section (`capture_state.status = "suppressed"`), like `depth = "off"`. Not listed in `default.toml`, so it defaults to `true`. |
| `depth` | string | `"standard"` | Only `"off"` changes behavior, suppressing Git repository state with `capture_state.status = "suppressed"`; every other value captures the same fields. |
| `check_dirty` | bool | `true` | Whether to run `git status --porcelain` to detect uncommitted changes (pubrun's own output directory is not counted as a change). Set to `false` for faster startup on large or network-mounted repos (see [HPC](hpc.md#the-most-common-pitfall-pubrun-or-your-runs-on-a-network-filesystem)). |
| `timeout` | int | `5` | Per-command timeout (seconds) for every git invocation, including repository detection. A timeout is recorded as `capture_state.status = "timeout"` (distinct from "not a git repository"), so a slow/large repo is never mislabeled as "not a repo". |
| `total_timeout` | number | `5` | Total monotonic wall-clock budget (seconds) across all Git subprocess calls in a single capture (defaults to `timeout` if omitted or invalid; accepts finite non-negative numbers). If the budget expires before `repo_root` is determined, `capture_state.status` is `"timeout"`; if a later query (`HEAD`, branch, `status --porcelain`, or `remote get-url origin`) times out or is skipped after budget exhaustion, `capture_state.status` is `"partial"`. |

### `[capture.inputs]`

| Key | Type | Default | Description |
|---|---|---|---|
| `enabled` | bool | `true` | Whether to scan `sys.argv` (including unredacted `--flag=path` tokens) for input file paths. |
| `ignore_extensions` | list | `[]` | File extensions to skip (for example `["pyc", "log"]`). |
| `compute_md5` | bool | `false` | If `true`, hash detected regular input files up to `max_md5_bytes` (larger files record `md5_skipped` without hashing). If `false`, record only size and timestamps. |
| `max_md5_bytes` | int | `104857600` | Maximum file size in bytes (default `100 MiB`) hashed when `compute_md5 = true`. Set to `0` to disable the size cap (matching `[capture.file_io].max_hash_bytes`). Negative, boolean, or invalid values fall back to `104857600`. |

### `[capture.hardware]`

| Key | Type | Default | Description |
|---|---|---|---|
| `depth` | string | `"basic"` | Capture depth for hardware introspection. Uses `/proc` and bounded `lscpu` fallback on Linux, `sysctl` and `system_profiler` on macOS, `ctypes` and `winreg` (with legacy `wmic` fallback) on Windows, and `nvidia-smi` plus Linux `amd-smi`/`rocm-smi` for GPUs. |
| `capture_gpu_clock_speed` | bool | `false` | Add `clocks.max.sm` to the `nvidia-smi` query to record maximum GPU SM clock speeds (does not use NVML). |
| `capture_gpu_fp_precision` | bool | `false` | **Reserved (currently without effect).** Intended to query GPU floating-point precision support. |
| `capture_cpu_clock_speed` | bool | `false` | **Reserved (currently without effect).** Intended to query CPU clock speeds. |
| `capture_cpu_fp_precision` | bool | `false` | **Reserved (currently without effect).** Intended to query CPU floating-point precision support. |
| `timeout` | int | `10` | Per-command timeout (seconds) for hardware-inspection subprocesses (`nvidia-smi`, `amd-smi`, `rocm-smi`, `lscpu`, `system_profiler`, `sysctl`, and legacy `wmic`). Bounds a hung tool (for example a wedged GPU driver) so it cannot orphan the background hardware thread. |
| `total_timeout` | number | `10` | Total monotonic wall-clock budget (seconds) across all hardware-inspection subprocess probes in a single capture (defaults to `timeout` if omitted or invalid; accepts finite non-negative numbers). Once the budget expires, remaining subprocess probes are skipped; if any probe timed out or the budget expired, `capture_state.status` is recorded as `"timeout"` if zero probed fields succeeded (`cpu.model`, `memory_total_bytes`, and `gpus` are all absent or empty) or `"partial"` if at least one probed field succeeded. |

### `[capture.resources]`

| Key | Type | Default | Description |
|---|---|---|---|
| `depth` | string | `"standard"` | Capture depth for background resource monitoring. |
| `scope` | string | `"process"` | What process scope to measure: `"process"` (main process only) or `"tree"` (main process plus all descendant processes). Tree mode is useful for multiprocessing, Dask, and Ray workloads where the main process is a thin orchestrator. On Linux, macOS, and Windows, `scope = "tree"` adds tree RSS (`peak_tree_rss_bytes` and `end_tree_rss_bytes` in the manifest, and `tree_rss_bytes` per `resource_sample` event). On Linux and Windows, `scope = "tree"` also adds tree CPU (`peak_tree_cpu_percent` in the manifest and `tree_cpu_percent` per `resource_sample` event). Main-process CPU counts only the main process's own user and system time and excludes children. macOS records no tree CPU. On Windows (Toolhelp32 snapshots), a descendant whose parent exits before a sample is not counted. |
| `sample_interval_seconds` | int | `15` | How often the background thread samples CPU/memory. |
| `max_consecutive_failures` | int | `3` | Kill the background thread after this many consecutive **unreadable** polls (errors/timeouts). A legitimate reading of 0 does not count, so a transient blip cannot permanently disable telemetry. |
| `poll_timeout` | int | `3` | Per-poll timeout (seconds) for subprocess sampling fallbacks (macOS `ps`, and the legacy Windows `wmic` fallback when primary `ctypes` `K32GetProcessMemoryInfo` / `psapi.GetProcessMemoryInfo` probing fails). Bounds a hung tool so it cannot orphan the sampling thread. |
| `system_metrics` | bool | `true` | Also sample **system-wide** dynamic metrics and per-process I/O counters alongside per-process RSS/CPU: available memory, load average, and (Linux only) node iowait and cumulative I/O bytes from `/proc/self/io`. These make post-hoc I/O and contention diagnosis possible (for example whether a run was starved for RAM or on a busy node). Cheap (single `/proc` reads) and only sampled when the watcher is running (`depth != "off"`). Adds `system_memory`, `load_average`, `system_iowait_pct`, and (Linux only) `io_counters` to the `resources` manifest section. Note: `system_iowait_pct` is **node-wide, indicative only** (not run-scoped). Set `false` to omit. |

#### Enabling process-tree memory capture

`scope` is a nested key, so set it in a config file or pass it as a nested dict to the
API (there is no environment-variable shortcut for nested `capture.*` keys - only
`PUBRUN_OUTPUT_DIR`, `PUBRUN_PROFILE`, `PUBRUN_META_REF`, `PUBRUN_GROUP`, `PUBRUN_LABEL`,
the `[display]`/`[registry]` variables, and the import-mode variables are wired to env). On Windows, process memory capture uses `ctypes` (`K32GetProcessMemoryInfo` / `psapi.GetProcessMemoryInfo`) as primary with a legacy `wmic` fallback only if the Win32 call fails.

**For a whole project** - add to the project's `.pubrun.toml` (or
`.config/pubrun/config.toml`):

```toml
[capture.resources]
scope = "tree"
```

**For your user account (all projects)** - the same stanza in
`~/.config/pubrun/config.toml`.

**For a single script (via the API)** - pass the nested section to `start()`:

```python
import pubrun.noauto as pubrun

pubrun.start(capture={"resources": {"scope": "tree"}})
# ... your work ...
pubrun.stop()
```

`pubrun.start()` flattens six `[core]` shortcut keys: `profile`, `output_dir`,
`auto_start`, `meta_ref`, `group`, and `label`. Other `[core]` keys such as
`artifact_durability` must be passed as `core={"artifact_durability": ...}`, and every
`[capture.*]` setting must be passed as the nested dict shown above.

### `[capture.file_io]`

Controls how much detail `pubrun.open(...)` records for files it wraps, and the default
level for `pubrun.register_file()`/`register_input()`/`register_output()` (each accepts a
per-call `level=` override). This does **not** globally intercept `open()`: pubrun never
patches the builtin; it only governs files you explicitly route through `pubrun.open()` or
register.

| Key | Type | Default | Description |
|---|---|---|---|
| `level` | string | `"stat"` | Progressive detail level: `none` \| `name` \| `stat` \| `realpath` \| `sample_hash` \| `hash`. `stat` records size, mtime, ctime, inode and device via `fstat` on the already-open file descriptor (for `pubrun.open()`; a path `stat` for registration), plus the absolute path; it reads no file content. `realpath` adds symlink resolution (**costlier on NFS/Lustre**: walks every path component; see [HPC](hpc.md#the-most-common-pitfall-pubrun-or-your-runs-on-a-network-filesystem)). `sample_hash` resolves symlinks like `realpath` and computes a deterministic 3x1 mebibytes (MiB) sampled digest (`sampled_3x1mib_v1`, never stored in `sha256`) for regular files and a bounded `mtime`-free directory fingerprint (`dir_fingerprint_v1`) for directories. `hash` adds a full-file content digest (see `hash_algorithm`) for regular files and a bounded `mtime`-free directory fingerprint (`dir_fingerprint_v1`) for directories; `pubrun.open()` computes full-file hashes from the bytes you read when it can, otherwise it re-reads the file. `none` disables recording. |
| `max_tracked_files` | int | `5000` | Maximum total file provenance records retained across `inputs`, `outputs`, and `mixed` per run (including pending deferred outputs). Deduplication updates and in-place pending-output upgrades still succeed at the cap; additional new files are omitted and counted in `data_files.records_truncated`. `0` disables file provenance recording (stores 0 records and skips hashing, matching `[capture.subprocesses].max_tracked_commands` and unlike `max_hash_bytes = 0`, which means no byte cap). Negative, boolean, or invalid values fall back to `5000`. |
| `max_hash_bytes` | int | `0` | At `level = "hash"`, do not full-file hash a single regular file larger than this many bytes (`0` = no cap). When `on_over_budget = "skip"` (default), the record gets `hash_status = "over_budget"` with zero content reads; when `on_over_budget = "sample_hash"`, the file downgrades to `sampled_3x1mib_v1` if it still fits within run-wide `max_total_hash_bytes` and `max_total_hash_seconds`. |
| `max_total_hash_bytes` | int | `0` | At `level = "hash"` or `level = "sample_hash"`, run-wide cap on bytes hashed across all files and directories (`0` = no cap). Once reached, later files get `hash_status = "over_budget"`; at `level = "hash"` with `on_over_budget = "sample_hash"`, a file whose full size would exceed this cap downgrades to `sampled_3x1mib_v1` if its bounded sample fits within the remaining run-wide byte and time caps. |
| `max_total_hash_seconds` | float | `0.0` | At `level = "hash"` or `level = "sample_hash"`, run-wide cap on wall-clock seconds spent hashing (`0.0` = no cap). Once reached, later files and directories (including `on_over_budget = "sample_hash"` downgrades) get `hash_status = "over_budget"`. |
| `hash_algorithm` | string | `"sha256"` | Digest algorithm at `level = "hash"`: `sha256`, `sha512`, `sha1`, or `md5`. An unsupported value logs a warning and falls back to `sha256`. The `sha256` record field is filled only when a full-file `sha256` digest is observed (never for `sampled_3x1mib_v1` or `dir_fingerprint_v1`); `digest` always names the algorithm. |
| `on_over_budget` | string | `"skip"` | Policy at `level = "hash"` when a regular file exceeds `max_hash_bytes` or full-file `max_total_hash_bytes`: `"skip"` (default, records `hash_status = "over_budget"` with zero content reads) or `"sample_hash"` (downgrades to the deterministic 3x1 MiB `sampled_3x1mib_v1` digest when the bounded sample fits within run-wide `max_total_hash_bytes` and `max_total_hash_seconds`, leaving `sha256` as `null`). Unsupported values log a warning and fall back to `"skip"`. |
| `directory_fingerprint` | bool | `true` | Enable bounded, `mtime`-free directory and dataset fingerprinting (`dir_fingerprint_v1`) for directory targets registered at `level = "sample_hash"` or `level = "hash"`. Set to `false` to record directories with `hash_status = "unavailable"`. |
| `dir_max_entries` | int | `10000` | Maximum filesystem entries visited during a single directory fingerprint walk. Set to `0` to disable directory fingerprinting. |
| `dir_max_depth` | int | `16` | Maximum traversal depth below the registered directory root (depth `0`). |
| `dir_max_content_files` | int | `64` | Maximum regular files content-sampled with `sampled_3x1mib_v1` per directory fingerprint. Set to `0` to hash directory structure only (relative paths and sizes, without reading file contents); when the directory contains regular files, the record reports `evidence_strength = "metadata_only"`. |
| `dir_max_hash_bytes` | int | `67108864` | Maximum total content bytes hashed across sampled files within one directory fingerprint (`64 MiB` default; `0` = unlimited). |
| `dir_max_seconds` | float | `5.0` | Maximum wall-clock seconds spent fingerprinting a single directory (`0.0` = unlimited). |

Budget use is reported per run in the manifest's `data_files.hashing_summary`.

> **Changed in 1.4.0:** the default level is `stat` (metadata only). Previously
> `pubrun.open()` always hashed; set `level = "hash"` for full-file digests or
> `level = "sample_hash"` for bounded sampled digests and directory fingerprints. A
> recorded full-file hash always describes the on-disk bytes, whether it came from the read
> stream or a re-read, while `sampled_3x1mib_v1` and `dir_fingerprint_v1` are stored only
> in `digest` (leaving `sha256` as `null`).

### `[capture.profiling]`

Phase-scoped profiling (opt-in). When enabled, `pubrun.phase()` blocks are profiled and stats saved to the run directory.

| Key | Type | Default | Description |
|---|---|---|---|
| `enabled` | bool | `false` | Master switch for profiling. Must be explicitly enabled. |
| `backend` | string | `"cprofile"` | `"cprofile"` - stdlib cProfile (zero dependencies, ~30-50% overhead within phase); `"yappi"` - requires `pip install yappi` (~10-20% overhead). If the selected backend is unavailable, logs a warning and skips. |

When enabled, each `pubrun.phase("name")` block saves a `profile-<name>.prof` file (pstats-compatible) to the run directory. Load with `snakeviz`, `pstats`, or `flameprof`.

### `[capture.signals]`

| Key | Type | Default | Description |
|---|---|---|---|
| `enabled` | bool | `true` | Install non-intrusive signal handlers (`SIGINT`, `SIGTERM`, `SIGHUP`, `SIGPIPE`, `SIGUSR1`, `SIGUSR2`, `SIGBREAK` where available) that record received signals and the process exit code. Handlers chain to any pre-existing handlers without disrupting the importing script. Disable to skip the `"signals"` manifest section entirely. |

### `[capture.exec]`

Controls executable and local container-image inspection defaults for `pubrun exec`.

| Key | Type | Default | Description |
|---|---|---|---|
| `max_executable_hash_bytes` | int | `67108864` | Maximum executable or local container-image size in bytes hashed with Secure Hash Algorithm 256-bit (SHA-256) during `pubrun exec` identity inspection. Larger files record `sha256_skipped` instead of hashing. Default is `64 MiB` (`67108864` bytes); `0` disables the size cap. |
| `probe_version` | bool | `true` | Whether `pubrun exec` may run `<executable> --version` for executables on the static allowlist of known read-only runtimes (`Rscript`, `duckdb`, `julia`, `docker`, and similar). Arbitrary user binaries are never executed during inspection. Overridden per invocation by `pubrun exec --no-version-probe`. |

### `[capture.determinism]`

| Key | Type | Default | Description |
|---|---|---|---|
| `depth` | string | `"off"` | **Reserved (currently without effect).** Intended to track or lock pseudorandom seeds automatically (Python `random`, numpy). Explicit seed recording through `pubrun.register_seed()` works regardless of this key. |

---

### `[report]`

Controls `meta_ref` parent-snapshot hydration in every command and API that hydrates a manifest: `show`/`report`, `methods`, `inspect`, `rerun --preflight`, `diff`, `bundle`, `res`/`cpu`/`mem`, `ui`, and the `pubrun.diff()` API.

| Key | Type | Default | Description |
|---|---|---|---|
| `allow_external_meta_ref` | bool | `false` | When hydrating a manifest via `meta_ref`, allow the referenced file to live outside the manifest's parent directory. When `false` (default), external paths are rejected to prevent arbitrary file reads from tampered manifests. |
| `meta_ref_allowed_dirs` | list | `[]` | Allowlist of absolute directory paths permitted as sources for `meta_ref` files. Only consulted when `allow_external_meta_ref` is `false`. Example: `["/scratch/projects/myproject"]`. |

---

### `[display]`

Controls CLI color and status-icon rendering across commands.

| Key | Type | Default | Description |
|---|---|---|---|
| `color` | string | `"auto"` | ANSI color policy: `"auto"` (colorize when attached to a TTY), `"always"` (emit ANSI color even when piped), or `"never"` (disable ANSI color). Precedence (highest to lowest): CLI `--no-color` / `--color` (last flag wins) > `NO_COLOR` > `FORCE_COLOR` > `PUBRUN_COLOR` > `[display].color` > TTY detection. |
| `icons` | string | `"auto"` | Status-icon policy for `status` and `clean` tables (`▶` running, `✓` completed, `✗` failed, `✖` crashed, `■` interrupted, `⚠` broken pipe, `○` ghost): `"auto"` (show icons on UTF-8 TTYs or when color is forced; plain ASCII when piped), `"always"` (always show icons), or `"never"` (plain text only). Overridden by `PUBRUN_ICONS`. |
| `elapsed_format` | string | `"hms"` | Elapsed duration format in `pubrun status` tables: `"hms"` (default: `00:00:03`, `03:44:59`, `1d 03:44:59`), `"units"` (`00h00m03s`, `03h44m59s`, `1d 03h44m59s`), or `"compact"` (`0s`, `3s`, `4m 12s`, `3h 44m 59s`). On TTYs, active digits are highlighted in cyan while leading zero groups stay muted gray and unit letters (`d`/`h`/`m`/`s`) stay regular foreground. Overridden by `PUBRUN_ELAPSED_FORMAT`. |
| `group_arrays` | string | `"auto"` | Controls scheduler array and `group_id` rollup grouping in `pubrun status`: `"auto"` (default: collapse groups with 2 or more matching runs), `"always"` (collapse any run carrying an `array_job_id` or `group_id`), or `"never"` (flat table). Overridden by `PUBRUN_GROUP_ARRAYS` and CLI `--group`/`--no-group`. |

### `[logging]`

| Key | Type | Default | Description |
|---|---|---|---|
| `write_summary` | bool | `false` | Reserved for future use. Intended to generate a `summary.txt` in the run directory. Not yet implemented. |

### `[methods]`

| Key | Type | Default | Description |
|---|---|---|---|
| `format` | string | `"markdown"` | Default output format (`"markdown"` or `"latex"`) for the `methods.md` or `methods.tex` file written when a run finalizes, and for the `pubrun methods` CLI command when `--format` is omitted. Passing `--format markdown` or `--format latex` on the CLI overrides this key. |

### `[diff]`

Configuration for the `pubrun diff` engine. The three ignore lists control how much each
depth level hides; they are nested by intent - **`--basic` hides the most, `--deep` hides
nothing**:

- **`ignore_basic`**: hides everything `--standard` hides, PLUS the high-volume, low-signal
  sections (`process`, `hardware`, `resources`, `environment`, `subprocesses`, `packages`) so
  `--basic` shows only the user-facing changes (script/argv, python, git, config).
- **`ignore_standard`**: hides volatile or always-different fields, including timestamps
  (`*_utc`), run ids, PIDs, per-run absolute paths (`filesystem.*.path`/`mount_point`,
  `capture.run_dir`), and import-request timestamps, while keeping meaningful signals such as
  `fstype` and `is_network`. At `--standard`, `subprocesses` is **summarized** (count and
  command identities) rather than diffed element-by-element, while `packages` is compared per
  package name at every depth that shows it (`--standard` and `--deep`).
- **`ignore_deep`**: empty; `--deep` compares everything, element by element.

The authoritative default lists live in the shipped `default.toml` `[diff]` section (they are
long); override any of them in your `.pubrun.toml`.

| Key | Type | Default | Description |
|---|---|---|---|
| `ignore_basic` | list | see `default.toml` | Keys ignored at `--basic` depth (see above; the largest list). |
| `ignore_standard` | list | see `default.toml` | Keys ignored at `--standard` depth (see above). |
| `ignore_deep` | list | `[]` | Keys ignored at `--deep` depth. |
| `show_same` | bool | `false` | Show unchanged values in diff output. |
| `export_format` | string | `"txt"` | Output format for `--export`: `"txt"` or `"json"`. |
| `wrap` | bool | `true` | Wrap long strings instead of truncating with ellipsis. |
| `max_string_length` | int | `300` | Maximum characters per value before wrapping or truncation. |

---

### `[registry]`

Controls the lock-free user-level run-root registry (`pubrun roots` and `pubrun status --all-roots`).

| Key | Type | Default | Description |
|---|---|---|---|
| `enabled` | bool | `true` | Automatically register non-ephemeral run root directories on first run startup and after mid-run `output_dir` migration. Skips `/tmp`, `/var/tmp`, `$TMPDIR`, `pytest-*` paths, and runs with `PYTEST_CURRENT_TEST` set. Overridden by `PUBRUN_REGISTER_ROOT`. |
| `fallback_on_empty` | bool | `true` | When `true`, bare `pubrun status` in text mode falls back to registered roots if the local output directory is missing or empty. Never triggers when `--dir`, `PUBRUN_OUTPUT_DIR`, or `--json` is supplied without `--all-roots`. |
| `state_dir` | string | `""` | Override the state directory whose `roots/` subdirectory stores per-root marker files. Empty string uses `$XDG_STATE_HOME/pubrun` (or `~/.local/state/pubrun`) on POSIX and `%LOCALAPPDATA%\pubrun` on Windows. Expands `~` and `$VAR`; overridden by `PUBRUN_STATE_DIR`. |

---

## Environment Variables

| Variable | Description |
|---|---|
| `PUBRUN_RUN_MODE_OVERRIDE` | Launch-time import-mode override: `auto`, `noauto`, `nopatch`, `noconsole`, `minimal`, or `full`. Takes precedence over explicit in-code `import pubrun.<mode>` imports, `PUBRUN_IMPORT_MODE`, `PUBRUN_AUTO_START`, and config files (`[imports].mode`, `[core].auto_start`). `pubrun run --mode` sets it alongside `PUBRUN_IMPORT_MODE` in the child process. It records `"cli:pubrun run --mode"` as manifest provenance and suppresses import-mode conflicts under `[imports].on_conflict` and `PUBRUN_IMPORT_CONFLICT`. Matching ignores case and surrounding whitespace; any other value is ignored. Consumed during the boot sequence (not in `resolve_config()`). |
| `PUBRUN_IMPORT_MODE` | Canonical import mode: `auto`, `noauto`, `nopatch`, `noconsole`, `minimal`, or `full`. Overrides `PUBRUN_AUTO_START` and config files (`[imports].mode`, `[core].auto_start`). `PUBRUN_RUN_MODE_OVERRIDE` and explicit in-code `import pubrun.<mode>` imports take precedence over it. Matching ignores case and surrounding whitespace; any other value is ignored. Consumed during the boot sequence (not in `resolve_config()`). |
| `PUBRUN_PROFILE` | **Deprecated and inert.** Sets `[core].profile`, which has no effect on capture (see the `[core]` table). Use the `capture.*` keys instead. |
| `PUBRUN_AUTO_START` | Legacy alias for import mode. `"1"`, `"true"`, `"yes"`, or `"on"` maps to `auto`; `"0"`, `"false"`, `"no"`, or `"off"` maps to `noauto` (case-insensitive). Other values are ignored. |
| `PUBRUN_OUTPUT_DIR` | Override `[core].output_dir`. Surrounding whitespace is stripped (blank values are treated as unset) and `$VAR` / `${VAR:-default}` / `~` paths are expanded. Takes precedence above `.pubrun.toml` and user config, and below explicit API `pubrun.start(output_dir=...)` or CLI `--dir`. |
| `PUBRUN_NO_CONFIG_WALK` | When set to `"1"`, `"true"`, `"yes"`, or `"on"` (case-insensitive), restricts local project config discovery to the current working directory only instead of walking upward toward the repository root. |
| `PUBRUN_REGISTER_ROOT` | Override `[registry].enabled`: `"1"`, `"true"`, `"yes"`, or `"on"` enables auto-registration; `"0"`, `"false"`, `"no"`, or `"off"` disables it (case-insensitive). Unrecognized non-empty values log a warning and fall back to the lower config layer. |
| `PUBRUN_STATE_DIR` | Override `[registry].state_dir` (the state directory whose `roots/` subdirectory holds per-root registry markers). Expands `~` and `$VAR`. |
| `PUBRUN_META_REF` | Path to a parent `meta.json` for HPC hydration. Child runs will reference this. |
| `PUBRUN_IMPORT_CONFLICT` | Override `[imports].on_conflict`. Set to `"ignore"`, `"warn"`, or `"error"`. |
| `PUBRUN_DEBUG` | Any non-empty value shows `[DEBUG]` CLI diagnostic lines. |
| `NO_COLOR` | Any non-empty value disables ANSI color output across CLI commands. Passing `--no-color` sets this variable internally. |
| `FORCE_COLOR` | Any non-empty value (other than `"0"`) forces ANSI color output even when stdout is not a TTY (overridden by `--no-color` or `NO_COLOR`). |
| `PUBRUN_COLOR` | Override `[display].color` (`"auto"`, `"always"`, or `"never"`). Also accepts `1`/`true`/`yes`/`on`/`force` (as `"always"`) and `0`/`false`/`no`/`off` (as `"never"`), case-insensitive. An unrecognized non-empty value overwrites the config-file layer and falls back to `"auto"`, even when a config file sets a different value. Overridden by CLI `--color`/`--no-color`, `NO_COLOR`, and `FORCE_COLOR`. |
| `PUBRUN_ICONS` | Override `[display].icons` (`"auto"`, `"always"`, or `"never"`) for status icons in `status` and `clean` tables. Also accepts `1`/`true`/`yes`/`on`/`force` (as `"always"`) and `0`/`false`/`no`/`off` (as `"never"`), case-insensitive. An unrecognized non-empty value overwrites the config-file layer and falls back to `"auto"`, even when a config file sets a different value. |
| `PUBRUN_ELAPSED_FORMAT` | Override `[display].elapsed_format` (`"hms"`, `"units"`, or `"compact"`) for elapsed durations in `pubrun status`. An unrecognized non-empty value overwrites the config-file layer and falls back to `"hms"`, even when a config file sets a different value. |
| `PUBRUN_GROUP_ARRAYS` | Override `[display].group_arrays` (`"auto"`, `"always"`, or `"never"`) for scheduler array and `group_id` rollup grouping in `pubrun status`. Invalid values log a warning and fall back cleanly. |
| `PUBRUN_GROUP` | Set optional user-supplied `run.group_id` (`[core].group`) to group non-Slurm sweeps or parameter grids in `pubrun status`. Overridden by `pubrun.start(group="...")`. |
| `PUBRUN_LABEL` | Set optional user-supplied `run.run_label` (`[core].label`) for human-readable run labeling. Overridden by `pubrun.start(label="...")` or `pubrun exec --label`. |
| `PUBRUN_PARENT_RUN_ID` | Set automatically by `pubrun exec` in the child process environment to the parent run's `run_id`. Prevents double-tracking: a child Python script calling `import pubrun` skips auto-starting a duplicate run, and a nested `pubrun exec` prints a warning and runs in passthrough mode unless `--nested` or `PUBRUN_ALLOW_NESTED=1` is active (in which case the child records `run.parent_run_id`). |
| `PUBRUN_ALLOW_NESTED` | When set to `"1"`, `"true"`, `"yes"`, or `"on"` (case-insensitive), overrides the `PUBRUN_PARENT_RUN_ID` double-tracking guard so a nested `pubrun exec` or child `import pubrun` run records a linked child run with `run.parent_run_id` set. |
| `PUBRUN_RESULTS_DIR` | Override the default output directory for `pubrun bench` and packaged HPC benchmark scripts (takes precedence over `benchmarks/results/` inside a checkout and `./pubrun-bench-results/` outside one). |

The benchmark and batch-submission scripts read their own environment variables (`PUBRUN_UNREDACTED`, `PUBRUN_REDACTED_OUT`, `PUBRUN_PY`, `PUBRUN_REPO`, `PUBRUN_BENCH_ARGS`, the `PUBRUN_BENCH_FILE_*` and `PUBRUN_BENCH_IO_TARGET` workload variables, and the scheduler options `PUBRUN_PARTITION`, `PUBRUN_ACCOUNT`, `PUBRUN_EXCLUDE`, `PUBRUN_QUEUE`, `PUBRUN_PROJECT`, `PUBRUN_PE`); see the [Benchmarks README](../benchmarks/README.md) and the [HPC guide](hpc.md) for details.

---

## Example: Minimal `.pubrun.toml`

```toml
[imports]
mode = "noauto"

[console]
capture_mode = "off"

[events]
enabled = true

# To reduce capture depth, set the specific capture.* keys (NOT the deprecated
# core.profile, which has no effect):
[capture.hardware]
depth = "off"

[capture.packages]
mode = "off"
```

---

[README](../README.md) | [Architecture](architecture.md) | [Functional Spec](functional_spec.md) | [API](api.md) | [CLI](cli.md) | [Configuration](configuration.md) | [Manifest](manifest.md) | [Performance](performance.md) | [Research Use](research-use.md) | [HPC](hpc.md) | [Changelog](../CHANGELOG.md)
