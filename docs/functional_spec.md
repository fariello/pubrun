[README](../README.md) | [Architecture](architecture.md) | [Functional Spec](functional_spec.md) | [API](api.md) | [CLI](cli.md) | [Configuration](configuration.md) | [Manifest](manifest.md) | [Performance](performance.md) | [Research Use](research-use.md) | [HPC](hpc.md) | [Changelog](../CHANGELOG.md)

# pubrun Functional Specification

> Status: Current (schema v1.0)
> Purpose: Defines functional requirements aligned with implementation.
> Audience: Developers and contributors.

---

## 1. Purpose and Scope

`pubrun` captures execution context for reproducibility, troubleshooting, and comparison of Python runs.

The library supports a low-friction user model. Useful behavior is available with minimal ceremony:

```python
import pubrun
```

Deeper, explicit control is available when desired:

```python
from pubrun import start, tracked_run, audit_run
```

### 1.1 Non-Goals

pubrun is not:

- A workflow engine or DAG scheduler
- An experiment tracking platform (no server, no hosted web dashboard)
- A data versioning tool
- A replacement for proper version control

---

## 2. Core Model

- **Manifest-first design**: Each run produces a `manifest.json` as its canonical output.
- **Optional event stream**: Structured JSONL events may be written to `events.jsonl`.
- **Optional console capture**: Tee-style interception of stdout/stderr.
- **Hierarchical configuration**: Defaults composed from built-in, user, local, environment, and API sources.
- **Explicit APIs**: `start()`, `stop()`, `annotate()`, `phase()`, `paused()`, `tracked_run()`, `audit_run()`, `diff()`.

---

## 3. Import and Activation Model

### 3.1 Import Compatibility

The package MUST support standard Python import patterns:

```python
import pubrun
from pubrun import start, stop, annotate, phase, tracked_run, audit_run, diff
from pubrun import get_current_run
```

### 3.2 Lightweight Import Requirement

Importing `pubrun` MUST NOT:

- significantly slow startup
- fail if optional dependencies are unavailable
- wrap stdout/stderr unless configured to do so
- write output unless configured to do so

The boot sequence is wrapped in `try/except`. A malformed, unreadable, or missing config file does not raise an exception: the boot resolver skips it and continues with the next file. If an exception is raised during mode resolution or selection (`src/pubrun/core.py::_execute_boot_sequence`), the import still succeeds: `pubrun` logs a warning on the `pubrun` logger and disables tracking.

To keep import and startup overhead bounded:

- **Lazy commit identity:** `pubrun.__commit__` resolves lazily via Python Enhancement Proposal 562 (PEP 562) module `__getattr__` and caches under a lock. Importing `pubrun.minimal` or `pubrun.noauto`, or importing an installed wheel, spawns zero `git` processes. Installed packages read version-checked `_build_meta.json` (falling back to legacy `COMMIT` only when `_build_meta.json` is absent) and never launch `git`. Verified `pubrun` source checkouts run one bounded (`1.0`s timeout) `git -C <repo_root> rev-parse --show-toplevel HEAD` call with `GIT_*` override variables stripped and `SubprocessSpy` disabled when loaded, returning `None` on missing Git, timeout, error, or ownership mismatch without falling back to an on-disk `COMMIT` file.
- **Single-read boot configuration:** `src/pubrun/_config_boot.py::resolve_import_mode` discovers the nearest ancestor project directory `D` (walking up from `Path.cwd()` up to 64 levels, stopping at `.git`, `Path.home()`, mount boundaries, or POSIX world-writable ancestors, unless `PUBRUN_NO_CONFIG_WALK` is truthy) and searches `D/.pubrun.toml`, `D/.config/pubrun/config.toml` (skipped when `D` is `Path.home()` or matches the user global config), and the user config `config.toml` (`%APPDATA%/pubrun/config.toml` on Windows when `APPDATA` is set and non-empty, else `$XDG_CONFIG_HOME/pubrun/config.toml` or `~/.config/pubrun/config.toml`). It opens and parses each file at most once per lookup without importing `pubrun.config`, and the first file that sets a valid `[imports].mode` or a recognized `[core].auto_start` value decides. Within one file, `[imports].mode` wins over `[core].auto_start`. The import-conflict policy `[imports].on_conflict` is read from the same files in the same order.
- **Bounded capture budgets:** Git and script source-state capture stay synchronous before user code runs so user modifications cannot invalidate captured state. `get_git()` combines `--show-toplevel`, `HEAD`, and `--abbrev-ref HEAD` into one `git rev-parse` subprocess call on normal repositories and enforces `[capture.git].total_timeout` (default `5`s), reporting `capture_state.status` `"timeout"` or `"partial"` when the budget expires. Hardware inspection runs in the background `pubrun-hw` thread within `[capture.hardware].total_timeout` (default `10`s), reporting `"timeout"` when zero probed fields succeed or `"partial"` when at least one succeeds; when `[capture.hardware].depth == "off"`, hardware, host, and filesystem run synchronously in separate failure-isolated guards with no background thread spawn.

### 3.3 Auto-Start Behavior

When `auto_start = true` (the default), `import pubrun` automatically calls `start()`. This is suppressed when:

- The `PUBRUN_AUTO_START` environment variable is set to `"0"`, `"false"`, `"no"`, or `"off"`.
- The `PUBRUN_IMPORT_MODE` environment variable is set to `"noauto"` or `"minimal"`.
- The `[imports].mode` config is set to `"noauto"` or `"minimal"`.
- The process is running the `pubrun` CLI itself (`src/pubrun/core.py::_is_pubrun_cli_invocation`): `sys.argv[0]` basename is `pubrun`, `pubrun.exe`, `pbr`, or `pbr.exe`; `pubrun.__main__` is already imported in `sys.modules`; `__main__.__spec__.name` is `"pubrun"` or `"pubrun.__main__"`; or `python -m pubrun` is detected via `runpy` stack frames (`mod_name == "pubrun"` or starting with `"pubrun."`).

For `PUBRUN_AUTO_START`, `"1"`, `"true"`, `"yes"`, and `"on"` enable auto-start (`auto` mode), and `"0"`, `"false"`, `"no"`, and `"off"` disable it (`noauto` mode). Matching ignores case and surrounding whitespace, and `[core].auto_start` accepts the same values (including TOML booleans `true` and `false`). Any other value is ignored and falls through to the next configuration source. `PUBRUN_IMPORT_MODE` takes precedence over `PUBRUN_AUTO_START` when set to a valid import mode.

### 3.4 Import Modes

The library supports six import modes. A script selects a mode with a submodule import:

```python
import pubrun                    # Default: auto mode
import pubrun.auto as pubrun     # Explicit auto (same as above)
import pubrun.noauto as pubrun   # Load API, start later manually
import pubrun.nopatch as pubrun  # Auto-start, skip subprocess/console patching, signal hooks active
import pubrun.noconsole as pubrun # Auto-start, skip console patching, subprocess spying and signals active
import pubrun.minimal as pubrun  # API only, no auto-start, all patches and hooks disabled
import pubrun.full as pubrun     # Auto-start, all hooks, and FORCE the console tee on
```

| Mode | auto_start | patch_subprocesses | patch_console | signal_hooks | force_console | Meaning |
| --- | --- | --- | --- | --- | --- | --- |
| `auto` | `true` | `true` | `true` | `true` | `false` | Default. Auto-start on import. |
| `full` | `true` | `true` | `true` | `true` | `true` | Auto-start + all hooks + console tee FORCED on (overrides `capture_mode`; still subject to Jupyter/non-TTY guards). The opposite of `noconsole`. |
| `noauto` | `false` | `true` | `true` | `true` | `false` | Delay tracking until explicit `start()` call. |
| `nopatch` | `true` | `false` | `false` | `true` | `false` | Start tracking, but skip subprocess and console monkey-patching. Signal handlers remain active. |
| `noconsole` | `true` | `true` | `false` | `true` | `false` | Start tracking, patch subprocesses and signals, but skip stdout/stderr console wrapping. |
| `minimal` | `false` | `false` | `false` | `false` | `false` | Load API only. No auto-start, no patches, no signal hooks. |

The `PUBRUN_IMPORT_MODE` environment variable and the `[imports].mode` config key accept the same six mode names (see Section 10.3). Matching ignores case and surrounding whitespace. An unrecognized name is ignored, and the boot resolver continues with the next source.

These flags express what each mode **permits**, not what is active. Two layers gate
actual capture:

1. **The mode flag** (above) - whether the hook is permitted at all.
2. **Per-feature config** - whether the permitted hook is turned on.

The most important consequence: `patch_console = true` in `auto`/`noauto` only *permits*
the console tee; it does **not** wrap stdout/stderr by default, because
`[console].capture_mode` defaults to `"off"`. The tee activates only when
`capture_mode` is `"basic"`/`"standard"`/`"deep"`. Similarly, `patch_subprocesses`/
`signal_hooks` are permitted-and-on-by-default via `[capture.subprocesses].enabled` /
`[capture.signals].enabled` (both default `true`).

The exception is `force_console` (only `full`): it does not merely *permit* the tee, it
**forces** it on regardless of `capture_mode` (subject only to the Jupyter/non-TTY
safety guards). An in-code `import pubrun.<mode>` is thus an absolute imperative that
overrides env/config for the scope it dictates - `full` forces console on even against
`capture_mode = "off"`, and `noconsole` forces it off even against `"standard"`. Only
the launch-time `pubrun run --mode <mode>` overrides the in-code import.

When patching or signal hooks are disabled (by mode or config), the corresponding side
effects (`subprocess.Popen` interception, stdout/stderr wrapping, signal handler
registration) are suppressed. Static capture (hardware, packages, git, environment,
host, process, python) and background resource monitoring are **not gated by import
mode** and remain active in every mode whenever a run is running.

### 3.5 Explicit Activation

The library MUST support explicit activation via:

```python
pubrun.start()                        # Manual start
with pubrun.tracked_run():            # Context manager
    ...
@pubrun.audit_run(output_dir="./audit_runs")     # Decorator
def my_func(): ...
```

---

## 4. Required Artifacts

Each run MUST produce:

- `manifest.json`: The canonical structured metadata record. Schema version `"1.0"`.
- `config.resolved.json`: The fully resolved configuration used for the run.

The manifest MUST be usable without requiring event replay. It MUST strictly adhere to the JSON Schema defined in `schemas/manifest.schema.json`.

### 4.1 Timestamp Format

All timestamps in the manifest, event stream, and subprocess records MUST be stored as **POSIX epoch floats** (`time.time()`). ISO 8601 strings MUST NOT be used.

Rationale:

- Sub-second precision via IEEE 754 without truncation.
- Timezone-agnostic: eliminates locale-dependent formatting and parsing.
- Native compatibility with `time.time()`, `os.stat().st_mtime`, etc.
- Compact and deterministic serialization.

Timestamps establish absolute chronology only. Durations MUST NOT be computed by subtracting timestamps, because the system clock can jump during a run.

### 4.1.1 Duration Format

- Every persisted duration (`timing.*_seconds`, `phase_end` payload `elapsed_seconds`, and subprocess record `elapsed_seconds`) MUST be a nonnegative float in seconds computed from the difference of two monotonic `time.perf_counter()` readings, and MUST be labeled `duration_clock: "monotonic"`.
- Raw monotonic counter readings MUST NOT be serialized.
- Run durations are split into three disjoint, consecutive intervals: `startup_overhead_seconds` (`started_at_utc` to `workload_started_at_utc`), `workload_seconds` (`workload_started_at_utc` to `ended_at_utc`), and `finalization_overhead_seconds` (`ended_at_utc` to `finalized_at_utc`), which sum to `session_seconds`. `elapsed_seconds` equals `workload_seconds` with `elapsed_basis: "workload"`.
- `background_hardware_seconds` overlaps `workload_seconds` and `hardware_wait_seconds` is contained in `finalization_overhead_seconds`; neither may be summed with the disjoint intervals.
- `finalization_overhead_seconds` excludes the final atomic write of `manifest.json`.
- `interval_scope` is `"tracked_interval"`: durations cover only the interval from `Run` construction to finalization, so a late `import pubrun` or `start()` does not measure the whole process lifetime.
- Legacy v1.0 manifests whose `timing` has `elapsed_seconds` but neither `duration_clock` nor `elapsed_basis` MUST remain readable and MUST be labeled as legacy wall-clock timing (`wall_clock` / `wall_clock_legacy`) by consumers. Crashed-run closeouts record `duration_clock: "wall_clock_estimated"`, `elapsed_basis: "crashed_estimate"`, and `capture_state.status: "partial"`.
- Ghost-mode runs record `workload_seconds`, `elapsed_seconds`, `duration_clock`, and `elapsed_basis` as `null` with `capture_state.status: "partial"`.

See [Manifest Reference](manifest.md#timing) for the full field table.

### 4.2 Optional Artifacts

Depending on configuration and API or CLI usage, a run directory may also contain:

- `.pubrun.lock`: Ephemeral lock file for live process tracking (present while the run is active; removed on normal finalization)
- `reconciliation.json`: Immutable write-once sidecar (written by `pubrun status --reconcile` for unfinalized runs)
- `stdout.log`: Captured standard output (if console capture enabled)
- `stderr.log`: Captured standard error (if console capture enabled)
- `events.jsonl`: Structured event stream (if events enabled)
- `methods.md` or `methods.tex`: Auto-generated methodology paragraph (if methods generation enabled)
- `profile-<phase>.prof`: Phase profiler dump (one per profiled phase when `[capture.profiling].enabled = true`)
- `<name>.json` or `<name>.txt`: Structured or plain-text report file (written by `pubrun.report()`)
- `<filename>`: Raw text or binary artifact file saved in the run directory (written by `pubrun.artifact()`)

---

## 5. Capture Categories

### 5.1 Implemented Categories

Each category corresponds to a modular capture engine and a top-level manifest section.

| Category | Manifest Key | Config Section | Modes / Depth |
|---|---|---|---|
| Run identity | `run` | - | Always captured |
| Timing | `timing` | - | Always captured |
| Invocation | `invocation` | `[capture.inputs]` | `enabled`, `compute_md5` |
| Console | `console` | `[console]` | `off`, `basic`, `standard`, `deep` |
| Subprocesses | `subprocesses` | `[capture.subprocesses]` | `enabled = true/false` |
| Process | `process` | `[capture.process]` | depth-based |
| Host | `host` | `[capture.host]` | depth-based |
| Python | `python` | `[capture.python]` | depth-based |
| Packages | `packages` | `[capture.packages]` | `off`, `imported-only`, `imported-transitive`, `top-level-installed`, `full-environment` |
| Environment | `environment` | `[capture.environment]` | `off`, `allowlist`, `filtered`, `full` |
| Git | `git` | `[capture.git]` | depth-based |
| Hardware | `hardware` | `[capture.hardware]` | depth-based, explicit GPU/CPU flags |
| Filesystem | `filesystem` | None | Always captured |
| Data files | `data_files` | `[capture.file_io]` | `none`, `name`, `stat`, `realpath`, `sample_hash`, `hash` |
| Import provenance | `pubrun_imports` | `[imports]` | Always captured |
| Profiling | None (writes `profile-<phase>.prof` files and emits `profile_saved` events) | `[capture.profiling]` | `enabled`, `backend` |
| Resources | `resources` | `[capture.resources]` | depth-based, background thread |
| Signals | `signals` | `[capture.signals]` | `enabled = true/false` |
| Errors | `errors` | None | Always captured |
| Config | `config` | None | Always captured |
| Capture metadata | `capture` | None | Always captured |
| Scheduler metadata | `scheduler` (optional) | None | Zero-subprocess Slurm/PBS/LSF/SGE env capture |
| Extensions / user metadata | `extensions` (optional) | None | `pubrun.register_metadata()` and plugin namespaces |
| Executable wrapper | `invocation.executable` (optional) | `[capture.exec]` | `pubrun exec` executable identity and container metadata |
| Status | `status` | None | Always captured |

### 5.2 Configured but Not Yet Implemented

| Category | Config Section | Status |
|---|---|---|
| Determinism | `[capture.determinism]` | Config key exists (`depth = "off"`). No automatic capture engine is implemented; explicit seed recording uses `pubrun.register_seed()`. |

### 5.3 Deferred (Future Work)

The following category is planned but has no code or config:

- **Extensions**: Framework plugin model for custom capture engines.

File tracking is implemented via `data_files`, `pubrun.artifact()`, `pubrun.open()`, `pubrun.register_input()`, `pubrun.register_output()`, and `pubrun.register_file()`.

Each category MUST be independently configurable.

---

## 6. Profiles

`[core].profile` and `PUBRUN_PROFILE` are **deprecated and inert**. Accepted legacy values (`minimal`, `default`, `deep`) remain valid for backward compatibility so existing configurations and scripts do not break, but `profile` never controls capture depth.

When `[core].profile` (or `PUBRUN_PROFILE`) is set to any value other than `"default"`, `pubrun` records a `profile_deprecated` notice in `config.notices` (`src/pubrun/config.py::profile_deprecation_notice`) without raising or disrupting the host script.

To control capture behavior, configure per-category `depth` or `mode` settings under `[capture.*]`:

- `off`: Category disabled.
- `basic`: Fast, lightweight capture.
- `standard`: Comprehensive capture without significant overhead.
- `deep`: Maximum information gathering (may include slow system calls).

---

## 7. Events

Optional JSONL event stream written to `events.jsonl`.

### 7.1 Implemented Event Types

- `phase_start`: Emitted when entering a `pubrun.phase()` context.
- `phase_end`: Emitted when exiting a `pubrun.phase()` context. The payload includes `elapsed_seconds` (nonnegative monotonic duration of the phase body, excluding optional profiler setup and profile dump I/O) and `duration_clock: "monotonic"`, plus `error` (the exception type name) if an exception occurred.
- `annotation`: Emitted by `pubrun.annotate()`.
- `resource_sample`: Emitted by `ResourceWatcher` (`src/pubrun/capture/resources.py::ResourceWatcher._update_metrics`) on each resource sample with `rss_bytes`, `cpu_percent`, and (when `scope = "tree"`) `tree_rss_bytes` and `tree_cpu_percent`.
- `profile_saved`: Emitted when a profiled `pubrun.phase()` saves a `profile-<phase>.prof` file (`src/pubrun/core.py::phase._emit_profile_saved`).
- `input_dataset`, `output_artifact`, and `mixed_dataset`: Emitted by `pubrun.open()` (`ProvenanceFileProxy`) and `pubrun.register_file()`, `pubrun.register_input()`, and `pubrun.register_output()` according to file role (`src/pubrun/capture/file_io.py::_event_type_for_role`).
- `warning`: Emitted by `Run` (`src/pubrun/tracker.py`) on mid-run storage directory migration when a re-entrant `start(output_dir=...)` moves the run directory.

### 7.2 Event Record Format

```json
{
  "timestamp_utc": 1715290800.123,
  "type": "annotation",
  "name": "checkpoint",
  "payload": {"loss": 0.54}
}
```

`name` and `payload` are optional fields.

### 7.3 Throttling

Events are subject to a configurable budget (`max_tracked_events`, default 1,000,000). When the budget is exhausted, non-critical events are silently dropped.

**Critical events** (`phase_start`, `phase_end`, `annotation`) bypass the regular throttle. However, to prevent unbounded disk writes from scripts calling `annotate()` in tight loops, critical events are subject to a secondary cap of 10x `max_tracked_events` (minimum 10,000). Once this secondary cap is reached, all events - including critical ones - are dropped.

### 7.4 Thread Safety

Event writes are protected by a single `threading.Lock` covering both the budget check and the file I/O, preventing out-of-order writes and count overruns.

---

## 8. Console Capture

Supports tee-style capture of `stdout` and `stderr` via `TqdmSafeTee`.

Modes: `off`, `basic`, `standard`, `deep`.

Produces: `stdout.log` and `stderr.log`.

### 8.1 Carriage Return Squashing

The tee implementation detects carriage return (`\r`) sequences - common in progress bars (tqdm, rich) - and squashes redraws, keeping only the final state of each line. This prevents log files from growing to gigabytes during long training loops.

### 8.2 Behavioral Guarantee

Console capture MUST preserve normal console behavior. The user MUST see the same output they would see without pubrun installed.

---

## 9. Completeness, Redaction, and Security

### 9.1 Capture State

Each manifest section MUST include a `capture_state` object recording the status:

- `complete`: Data captured successfully.
- `partial`: Some data captured, or errors occurred.
- `unavailable`: Data source not accessible (e.g., no git repo).
- `suppressed`: Capture disabled by configuration.
- `failed`: Capture attempted but failed entirely.
- `timeout`: Capture exceeded its configured time budget.
- `pending`: Asynchronous capture started and not yet finalized (for example, background hardware inspection in a startup manifest).

If a capture section partially fails, the host script MUST NOT crash.

### 9.2 Redaction Engine

The system MUST support:

- **Regex-based detection** of sensitive variable names.
- **Destructive redaction** (default): values replaced with `{"representation": "redacted"}`.
- **Hashed redaction** (opt-in): values replaced with `{"representation": "hashed", "hash_algorithm": "sha256", "hash_value": "..."}`.

Default sensitive key regex:
```
(?i)(password|secret|token|api_key|key|auth|cred|private|conn_str|connection_string|database_url|dsn|signing|bearer)
```

### 9.3 Redaction Targets

Redaction applies to two independently configurable targets:

| Target | Config Key | Default | Mechanism |
|---|---|---|---|
| Environment variables | `[redaction].env_enabled` | `true` | Values of matching env var names are redacted |
| CLI arguments | `[redaction].argv_enabled` | `true` | `--flag=value` and `--flag VALUE` patterns where the flag name matches |

### 9.4 Security Requirements

- Secrets MUST NOT be captured by default.
- Unsalted hashes MUST NOT be computed unless explicitly configured.
- Redacted fields MUST emit a standard `redacted_value` object, not simply omit the key.

---

## 10. Configuration System

### 10.1 Purpose

Users MUST be able to define default behavior without modifying every script.

### 10.2 Configuration Discovery

Supported locations, applied in precedence order (lowest to highest):

| Priority | Source | Path |
|---|---|---|
| 1 (lowest) | Built-in defaults | `default.toml` (shipped with the library) |
| 2 | User home config | `$XDG_CONFIG_HOME/pubrun/config.toml`, else `~/.config/pubrun/config.toml` (`%APPDATA%/pubrun/config.toml` on Windows when `APPDATA` is set) |
| 3 | Local deep config | `<project_root>/.config/pubrun/config.toml` (nearest ancestor directory via `find_local_config_dir`) |
| 4 | Local root config | `<project_root>/.pubrun.toml` |
| 5 | Environment variables | `PUBRUN_OUTPUT_DIR`, `PUBRUN_META_REF`, `PUBRUN_LABEL`, `PUBRUN_GROUP`, `PUBRUN_COLOR`, `PUBRUN_ICONS`, `PUBRUN_ELAPSED_FORMAT`, `PUBRUN_GROUP_ARRAYS`, `PUBRUN_REGISTER_ROOT`, `PUBRUN_STATE_DIR`, `PUBRUN_PROFILE` (deprecated, inert) |
| 6 (highest) | API overrides | `pubrun.start(output_dir="./runs", console={"capture_mode": "standard"})` |

When both `.pubrun.toml` and `.config/pubrun/config.toml` exist in the matched project directory `D`, `.pubrun.toml` takes precedence (it is applied last). A non-empty relative `[core].output_dir` declared in the local project layer expands `${VAR:-default}`, `$VAR`, and `~`, and anchors to `D`; relative paths from user config, `PUBRUN_OUTPUT_DIR`, or API overrides remain CWD-relative. Upward discovery stops at `.git`, `Path.home()`, mount boundaries, POSIX world-writable ancestors, or 64 parent levels, and can be disabled with `PUBRUN_NO_CONFIG_WALK=1`.

An empty or whitespace-only `XDG_CONFIG_HOME` or `APPDATA` is treated as unset. On Windows, when `APPDATA` is unset, the user home config follows the `XDG_CONFIG_HOME` rule. The boot resolver (Section 3.2) uses the same user home config path.

`PUBRUN_RUN_MODE_OVERRIDE`, `PUBRUN_IMPORT_MODE`, `PUBRUN_AUTO_START`, and `PUBRUN_IMPORT_CONFLICT` are not part of this merge. The boot sequence reads them during import-mode resolution, selection, and conflict handling (Sections 3.2, 3.3, and 3.4), so they do not change the values recorded in `config.resolved.json`.

### 10.3 Supported Environment Variables

| Variable | Effect |
|---|---|
| `PUBRUN_RUN_MODE_OVERRIDE` | Launch-time import-mode override: `auto`, `noauto`, `nopatch`, `noconsole`, `minimal`, or `full`. Takes precedence over explicit in-code submodule imports (such as `import pubrun.full`), `PUBRUN_IMPORT_MODE`, `PUBRUN_AUTO_START`, and config files (`[imports].mode`, `[core].auto_start`). Records `"cli:pubrun run --mode"` as `selected_by` and `selected_source` in `manifest.json` and suppresses import-mode conflicts under `[imports].on_conflict` and `PUBRUN_IMPORT_CONFLICT` for overridden and subsequent imports. Matching ignores case and surrounding whitespace; any other value is ignored. `pubrun run --mode` sets it alongside `PUBRUN_IMPORT_MODE` in the child process (Section 11.13). Consumed in the boot sequence (`select_mode`, not in `resolve_config()`). |
| `PUBRUN_IMPORT_MODE` | Selects the import mode: `auto`, `noauto`, `nopatch`, `noconsole`, `minimal`, or `full`. Overrides `PUBRUN_AUTO_START` and config files (`[imports].mode`, `[core].auto_start`). `PUBRUN_RUN_MODE_OVERRIDE` and explicit submodule imports such as `import pubrun.noauto` take precedence over it (Section 3.4). Matching ignores case and surrounding whitespace; any other value is ignored. `pubrun run --mode` sets it alongside `PUBRUN_RUN_MODE_OVERRIDE` in the child process (Section 11.13). Consumed in the boot sequence (not in `resolve_config()`). |
| `PUBRUN_PROFILE` | Deprecated and inert. Sets `[core].profile` in `resolve_config()` between local config and API overrides, records a `profile_deprecated` notice in `config.notices` when set to any value other than `"default"`, and never controls capture depth. |
| `PUBRUN_AUTO_START` | Overrides `[core].auto_start`. `"1"`, `"true"`, `"yes"`, and `"on"` select `auto` mode; `"0"`, `"false"`, `"no"`, and `"off"` select `noauto` mode (Section 3.3). Used only when `PUBRUN_IMPORT_MODE` is unset or invalid. Consumed in the boot sequence (not in `resolve_config`). |
| `PUBRUN_OUTPUT_DIR` | Sets `[core].output_dir` in `resolve_config()` between local config and API overrides. Whitespace is stripped (blank is treated as unset), and `${VAR:-default}` / `$VAR` / `~` paths are expanded. Overridden by explicit `pubrun.start(output_dir=...)` or CLI `--dir`. |
| `PUBRUN_NO_CONFIG_WALK` | When set to `"1"`, `"true"`, `"yes"`, or `"on"` (case-insensitive), restricts local project config discovery in both `config.py` and `_config_boot.py` to `start_dir` (`Path.cwd()`) only. |
| `PUBRUN_REGISTER_ROOT` | Overrides `[registry].enabled` in `resolve_config()` (`1`/`true`/`yes`/`on` -> `true`; `0`/`false`/`no`/`off` -> `false`). Unrecognized non-empty values log a warning and fall back to the lower layer. |
| `PUBRUN_STATE_DIR` | Overrides `[registry].state_dir` (expanded with `~` and `$VAR`) for user-level run-root markers under `<state_dir>/roots`. |
| `PUBRUN_GROUP` | Sets optional `[core].group` (`run.group_id`) for grouping sweeps in `pubrun status`. Overridden by `pubrun.start(group="...")`. |
| `PUBRUN_LABEL` | Sets optional `[core].label` (`run.run_label`) for human-readable run labels in `pubrun status` and `pubrun exec`. Overridden by `pubrun.start(label="...")` or `pubrun exec --label`. |
| `PUBRUN_COLOR` | Overrides `[display].color` (`"auto"`, `"always"`, or `"never"`) for CLI color output. Overridden by `--color`/`--no-color` and `NO_COLOR`. |
| `PUBRUN_ICONS` | Overrides `[display].icons` (`"auto"`, `"always"`, or `"never"`) for CLI Unicode status icons. |
| `PUBRUN_ELAPSED_FORMAT` | Overrides `[display].elapsed_format` (`"hms"`, `"units"`, or `"compact"`) for elapsed durations in CLI output. |
| `PUBRUN_GROUP_ARRAYS` | Overrides `[display].group_arrays` (`"auto"`, `"always"`, or `"never"`) for scheduler array and `group_id` rollup grouping in `pubrun status`. |
| `XDG_STATE_HOME` | POSIX default parent for the user-level run-root registry (`$XDG_STATE_HOME/pubrun/roots`, else `~/.local/state/pubrun/roots`). |
| `LOCALAPPDATA` | Windows default parent for the user-level run-root registry (`%LOCALAPPDATA%\pubrun\roots`, else `~/.local/state/pubrun/roots`). |
| `PUBRUN_META_REF` | Sets `[core].meta_ref`. Consumed in `resolve_config()` between local config and API overrides. |
| `PUBRUN_PARENT_RUN_ID` | Set by `pubrun exec` in the child environment to the parent run's `run_id`. Prevents double-tracking: a child Python process calling `import pubrun` suppresses auto-start, and a nested `pubrun exec` warns and runs in passthrough mode unless `--nested` or `PUBRUN_ALLOW_NESTED=1` is active (in which case the child records `run.parent_run_id`). |
| `PUBRUN_ALLOW_NESTED` | When set to `"1"`, `"true"`, `"yes"`, or `"on"` (case-insensitive), overrides the `PUBRUN_PARENT_RUN_ID` double-tracking guard so nested `pubrun exec` or child `import pubrun` runs record a linked child run with `run.parent_run_id` set. |
| `PUBRUN_IMPORT_CONFLICT` | Overrides `[imports].on_conflict`: `ignore`, `warn`, or `error`. Matching ignores case and surrounding whitespace; any other value is ignored. Applies when two imports request different modes. Consumed in the boot sequence (not in `resolve_config`). |
| `XDG_CONFIG_HOME` | Base directory of the user home config (Section 10.2) when not on Windows, or on Windows when `APPDATA` is unset. Empty or whitespace-only means unset, and the base directory is then `~/.config`. Read by both the boot sequence and `resolve_config()`. |
| `APPDATA` | Windows only. Base directory of the user home config when set. Empty or whitespace-only means unset. Read by both the boot sequence and `resolve_config()`. |
| `NO_COLOR` | Disables ANSI color output in CLI, report, diff, and status renderers when set to a non-empty value. Read by CLI and report modules (not `resolve_config()`). |
| `FORCE_COLOR` | Forces ANSI color output even when stdout is not a TTY (overridden by `NO_COLOR` or `--no-color`). Read by CLI and report modules (not `resolve_config()`). |
| `PUBRUN_RESULTS_DIR` | Overrides the default writable results directory for `pubrun bench` and packaged HPC submit scripts (takes precedence over `benchmarks/results/` in a checkout and `./pubrun-bench-results/` outside one). |
| `PUBRUN_DEBUG` | Enables `[DEBUG]` diagnostic output in CLI and report output helpers when set to a non-empty value (`src/pubrun/report/output.py::debug_enabled`). Not read by `resolve_config()`. |

### 10.4 Configuration Contents

The configuration MUST support defaults for:

- Deprecated compatibility key `[core].profile` (inert; actual capture depths are set under `[capture.*]`)
- Output base directory (`[core]`)
- Auto-start behavior (`[core]`)
- Import mode and conflict policy (`[imports]`)
- Console capture mode (`[console]`)
- Event capture enablement (`[events]`)
- Redaction policy (`[redaction]`)
- All capture category settings (`[capture.*]`)
- Diff engine configuration (`[diff]`)
- Methods format (`[methods]`)
- Report and hydration policy (`[report]`: `allow_external_meta_ref`, `meta_ref_allowed_dirs`)
- Display preferences (`[display]`: `color`, `icons`, `elapsed_format`, `group_arrays`)
- User-level run-root registry (`[registry]`: `enabled`, `fallback_on_empty`, `state_dir`)
- Logging (`[logging]`: `write_summary` is reserved and not yet implemented)

### 10.5 Configuration Format

TOML is the required format, leveraging Python 3.11+ `tomllib` (with `tomli` fallback for Python 3.8-3.10).

### 10.6 Configuration Logging

Each run MUST produce a `config.resolved.json` containing the fully resolved configuration snapshot.

### 10.7 Deep Merge Semantics

Configuration layers are merged recursively. Dictionary values are deeply merged; non-dictionary values (including lists) are overwritten by higher-precedence sources. The merge function uses `copy.deepcopy()` to prevent reference sharing.

---

## 11. CLI Tools

The CLI is accessible via `pubrun <command>`, `pbr <command>` (console script alias), or `python -m pubrun <command>`.

### 11.1 Config Generation (`--create-config`)

Bootstraps a fully commented `.pubrun.toml` file.

Requirements:
- MUST include all major configurable options with default values already set.
- MUST be suitable for immediate user editing.
- MUST refuse to overwrite an existing file.
- If no destination is specified, an interactive prompt offers Local (`./.pubrun.toml`) or Global (`~/.config/pubrun/config.toml`).

### 11.2 Config Display (`--show-config`)

Hidden (`argparse.SUPPRESS`) and deprecated diagnostic flag. At runtime, it emits a deprecation warning to stderr pointing to `pubrun show default config`, while continuing to print the raw `default.toml` text to stdout.

### 11.3 System Info (`--info`)

Displays active import-mode flags (`auto_start`, `global_hooks`, `patch_subprocesses`, `patch_console`, `force_console` (`True` in `full` mode, `False` otherwise), configured `[console].capture_mode`, and `signal_hooks`, plus `PUBRUN_IMPORT_MODE` when set) and JSON for `invocation` and `hardware` (`src/pubrun/__main__.py::_show_info`). It does not print the `pubrun` version (use `--version`) or general environment variables.

### 11.4 Self-Test (`--run-tests`)

Runs an embedded end-to-end mock script in a temporary directory to verify runtime capture and manifest generation (`src/pubrun/__main__.py::_run_tests`). When executed inside a source checkout (`tests/` and `tox.ini` present), it also runs `pytest tests/ -q`.

### 11.5 Global Context Generation (`meta`)

Captures a standalone environment snapshot for HPC parent-child hydration.

```
pubrun meta [--out PATH] [--basic|--standard|--deep]
```

- Default depth is `--deep` (captures full virtual environment).
- If `--out` is omitted, defaults to `./runs/meta.json`.
- Generates a JSON snapshot with `manifest_type = "pubrun-meta-snapshot"`.

### 11.6 Run Diagnostics (`show`)

Compiles execution metrics into a human-readable diagnostic summary, extracts specific run sections, displays resolved configuration, or emits versioned structured JSON/JSONL output.

```
pubrun show [RUN_DIR] [logs|env|packages] [--dir PATH] [--basic|--standard|--deep] [--utc] [--json | --jsonl] [FILTERS]
pubrun show [logs|env|packages] [RUN_DIR] [--dir PATH] [--utc] [--json | --jsonl]
pubrun show config [--all] [--json | --jsonl]
pubrun show default config [--json | --jsonl]
pubrun show run config [RUN_ID] [--dir PATH] [--all] [--json | --jsonl]
```

- Accepts an optional single `RUN_DIR` (or recency index, ID prefix, or path) and an optional section (`logs`, `env`, or `packages`), in either `<RUN_DIR> <section>` or `<section> [RUN_DIR]` order; a bare section name without `RUN_DIR` applies to the selected run. Passing an unknown section or multiple sections exits `2`. `--dir PATH` overrides the run directory to scan.
- Supports filter-based multi-run display when `RUN_DIR` is omitted: `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`, and `-n`/`--limit`. With no `RUN_DIR`, filters, or `-n`, defaults to the single most recent run.
- `--utc` formats displayed timestamps in UTC instead of local time.
- `--json` and `--jsonl` (mutually exclusive; exit `2`) emit strict RFC 8259 output with top-level `schema_version` (`"1.0"`) and `pubrun_version` on `stdout`, routing all hydration, config, and missing-log warnings to `stderr`: single-run reports emit `mode: "run"` (one line in `--jsonl`) including additive `"effective_status"` (reconciled sidecar status when applied to an unfinalized manifest, else `manifest.status.outcome` or `null`) and `"reconciliation"` (`null` when not applied, or the 7-key summary `adapter`, `status`, `reason`, `confidence`, `reconciled_at_utc`, `detail`, and `"sidecar": "reconciliation.json"` matching `pubrun status --json`, leaving `payload["manifest"]` and on-disk `manifest.json` untouched); multi-run filtered reports emit `mode: "runs"` in `--json` (one record per run or section item in `--jsonl`); section extracts emit `mode: "section"` in `--json` (including lock-only `logs` runs without `manifest.json`); and `show config` forms emit `mode: "config"` in `--json` or sorted dotted-key leaf records in `--jsonl`. In `show logs --json`, each stream is capped at 10 MiB (`MAX_JSON_LOG_BYTES`, setting `truncated: true` and warning on `stderr`), whereas `show logs --jsonl` streams unbounded lines in O(1) memory.
- Config subforms display the current resolved config (`show config`), shipped defaults (`show default config`), or a recorded run's resolved config (`show run config [RUN_ID]`); `--all` annotates every key with its source layer instead of only overridden keys.
- Supports parent-child manifest hydration (Section 18) and detects script drift against the parent snapshot timestamp.
- For unfinalized manifests with a valid `reconciliation.json` sidecar, `show` reads the sidecar read-only without mutating `manifest.json` (finalized manifests ignore any stray sidecar): text mode displays `<status> (reconciled)`, surfaces the reconciled exit code when the manifest lacks one, and prints a sanitized `Reconciled` summary line (`adapter`, `reason`, `confidence`, timestamp, and `detail`). On lock-only runs with a valid sidecar, `show` displays the actual reconciled status (instead of unconditionally printing `Status: CRASHED`) along with sanitized reconciliation details.
- For failed, crashed, or interrupted full reports (finalized manifests, unfinalized manifests reconciled as failed, crashed, or interrupted, and lock-only crashed runs without a `manifest.json`), renders a compact `[CRASH ]` root-cause banner pointing to `pubrun inspect <run> -v` (above `--- Basic Information ---` for manifest-bearing runs; on stderr after the status line and before auto-closeout and log tail for lock-only runs). The banner is omitted on completed runs (including unfinalized runs reconciled as `completed`) and on `logs`, `env`, and `packages` section extracts.
- `report` remains a hidden compatibility alias for `show` and accepts the same arguments and flags, including `--all`, `--json`, `--jsonl`, and the optional third positional `RUN_ID` in `report run config [<id>]`.

### 11.7 Academic Methodology Exporter (`methods`)

Compiles execution provenance into a publication-ready "Computational Methods" paragraph or versioned structured JSON/JSONL output.

```
pubrun methods [RUN_DIR] [--dir PATH] [--format markdown|latex] [--all] [--json | --jsonl] [FILTERS]
```

- Hydrates the manifest with any linked parent `meta.json` before generating output.
- If `RUN_DIR` is omitted, auto-detects the most recent matching run (`--dir PATH` overrides the runs directory).
- When `--format` is omitted, `pubrun methods` reads `[methods].format` from resolved configuration (defaulting to `markdown`), matching the auto-generated `methods.md` or `methods.tex` file written at run finalization (`src/pubrun/writer.py::ArtifactWriter.write_artifacts`).
- `--all` aggregates all matching runs into one representative paragraph with a variance note where runs differ (cannot be combined with a positional `RUN_DIR`).
- `--json` and `--jsonl` (mutually exclusive; exit `2`) emit one versioned strict RFC 8259 envelope (`schema_version`, `pubrun_version`, `mode`, `format`, `run_count`, `skipped_count`, `runs`, `text`, `variance`, `failed_sections`, `warnings`) on `stdout` without decorative banners, while routing hydration warnings and `--all` skip or large-set notes to `stderr`.
- Supports the shared run-filter options: `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`, and `-n`/`--limit` (`-n`/`--limit` requires `--all`; exits `2` without `--all`).

### 11.8 Reproducibility Fetcher (`rerun`)

Extracts the shell command needed to re-execute a recorded run, with optional read-only offline preflight checks.

```
pubrun rerun [RUN_DIR] [--dir PATH] [--preflight] [--strict] [--fail-on warn|mismatch|unknown] [--json] [FILTERS]
```

- Reads `invocation.rerun_command` from the manifest (or reconstructs it from `.pubrun.lock` when a run has no manifest yet) and prints it to stdout. `--dir PATH` overrides the runs directory.
- `--preflight` hydrates any linked parent `meta_ref` and runs the same read-only offline comparison against the current environment as `pubrun inspect --preflight` (including `entrypoint_executable` and local `entrypoint_container_image` checks for `pubrun exec` runs, without executing the recorded command or binary). In human mode, preflight diagnostics go to stderr so stdout stays clean for piping (`pubrun rerun --preflight | bash`).
- `--strict`, `--fail-on {warn,mismatch,unknown}`, and `--json` all require `--preflight`. `--strict` (default threshold `warn`) or `--fail-on` exits 1 and suppresses stdout when the threshold triggers.
- Supports shared run-filter options (`-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`; does not accept `-n`/`--limit`).

### 11.9 Semantic Differ (`diff`)

Generates a structural comparison between two execution traces.

```
pubrun diff [RUN_DIR_A] [RUN_DIR_B] [--dir PATH] [OPTIONS]
```

- Accepts 0, 1, or 2 positional run directories: 0 compares the last two matching runs, 1 compares that run against the most recent other matching run, and passing more than two positional run directories exits with status 2. `--dir PATH` overrides the runs directory.
- Hydrates both manifests before comparing.

Options:
- `--basic` / `--standard` (default) / `--deep`: Controls filtering via `[diff].ignore_*` lists. Below `--deep`, `data_files` is summarized semantically rather than diffed by list index.
- `--same` / `--no-same`: Show or hide unchanged values.
- `--wrap` / `--no-wrap`: Wrap long strings or truncate with ellipsis.
- `--max-length N`: Maximum character length before truncation.
- `--table`: Render a compact aligned table instead of the default git-style `+`/`-`/`~` lines.
- `--no-color`: Disable ANSI color output.
- `--json`: Emit strict RFC 8259 versioned JSON (`schema_version`, `pubrun_version`, `run_a`, `run_b`, `depth`, `diff`, `extensions`) on `stdout` with warnings/notices on `stderr`; cannot be combined with `--jsonl` or `--export` (exit `2`).
- `--jsonl`: Emit strict RFC 8259 versioned JSONL on `stdout`, one change record per line (`added`, `removed`, `modified`, plus `same` when `--same` is enabled; empty `stdout` when zero differences exist and `--same` is off), with warnings/notices on `stderr`; cannot be combined with `--json` or `--export` (exit `2`).
- `--git-diff`: Opt in to a read-only `git` diff summary and bounded patch between the two runs' recorded commits (cannot be combined with `--export`, exit `2`). Without `--git-diff`, `git_diff` is omitted and no `git` diff subprocess is invoked.
- `--export [txt|json]`: Export flattened output for external diff tools (cannot be combined with `--json`, `--jsonl`, or `--git-diff`, exit `2`).
- Shared run-filter options (`-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`; does not accept `-n`/`--limit`) narrow auto-selection when fewer than two positionals are given.

Terminal output uses the built-in inline or `--table` ANSI renderer with color, truncation, wrapping, path-split diffs, and regression delta sections for phase timings (`events.jsonl`), semantic path-keyed `data_files` changes, resource and node contention deltas (explicitly noting that `system_iowait_pct` is a node-wide counter, indicative only), and opt-in `--git-diff` code diffs.

### 11.10 Academic Citation (`cite`)

Generates a formatted citation for crediting `pubrun`.

```
pubrun cite [--style apa|mla|chicago|bibtex]
```

### 11.11 Run Monitoring (`status`)

Lists all runs with their current status or inspects a specific run in detail.

```
pubrun status [RUN_ID] [--dir PATH | --all-roots] [--job JOB_ID] [--group | --no-group] [--reconcile] [-v|--verbose] [--utc] [--json | --jsonl] [FILTERS]
```

- Classifies runs as completed, failed, interrupted, broken pipe, running, crashed, or ghost via lock-file Process Identifier (PID) liveness checks, signal analysis, and any existing `reconciliation.json` sidecar.
- Shows script name with command-line arguments when terminal width permits.
- Supports scheduler array and `run.group_id` rollup grouping (`--group`/`--no-group`), per-job drilldown (`--job JOB_ID`), and cross-root scanning (`--all-roots`).
- Verbose mode (`-v`) includes PID, hostname, scheduler details, RSS, CPU, events, signals, and reconciliation summary when reconciled.
- `--utc` displays timestamps in Coordinated Universal Time (UTC) instead of local time.
- `--json` and `--jsonl` (mutually exclusive; exit `2`) emit strict RFC 8259 versioned output with `schema_version` (`"1.0"`) and `pubrun_version` on `stdout`: `--json` emits `{"schema_version", "pubrun_version", "total_runs", "matched_runs", "runs", ["array_groups"], ["reconciliation_summary"]}` for single-root listings, adds `"roots"` and per-run `"root"` under `--all-roots`, or emits `{"schema_version", "pubrun_version", "run": {...}, ["reconciliation_summary"]}` for a single run; `--jsonl` emits one per-run record (`"record_type": "run"`, preserving `"index"` on single-run lookups and `"root"` under `--all-roots`, writing empty `stdout` when zero runs match). Reconciled runs include an additive `"reconciliation"` object (`adapter`, `status`, `reason`, `confidence`, `reconciled_at_utc`, `detail`, `sidecar`). Bare `pubrun status --json` and `pubrun status --jsonl` stay strictly local without cross-root fallback.
- Inspect mode (`pubrun status <id>`) shows full detail for a single run, including reconciliation metadata when `reconciliation.json` is present.
- Supports shared run-filter options: `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`, and `-n`/`--limit`.

#### Out-of-Band Reconciliation (`--reconcile`)

- **CLI-only invocation:** Reconciliation runs only when the user passes `pubrun status --reconcile`. Neither `import pubrun` (across bare import and all six import modes) nor plain `pubrun status` loads `pubrun.reconcile` or invokes adapters.
- **Fail-closed filter validation and scope:** Before running adapters or writing any sidecar, `--reconcile` validates all CLI filter and limit options fail-closed, exiting non-zero on invalid flags without side effects. It suppresses implicit empty-local `fallback_on_empty` (requiring explicit `--all-roots` to reconcile across registered roots), applies scope filters (`-f`, `-F`, `--older-than`, `--job`) before reconciliation, and applies outcome filters (`-s`, `-S`, `--exit-code`) and `-n` after reloading reconciled runs.
- **Write-once sidecar immutability and zero `manifest.json` mutation:** Terminal verdicts are persisted once atomically to `reconciliation.json` conforming to `schemas/reconciliation.schema.json` (finite Portable Operating System Interface (POSIX) epoch float timestamps, 500-character ANSI-stripped redacted `detail`, symlink refusal, never overwriting existing valid or malformed sidecars). Reconciliation MUST NOT mutate `manifest.json`, and `pubrun status --reconcile` skips crashed-run `manifest.json` closeout; once a run carries `reconciliation.json`, subsequent `pubrun status` calls also skip crashed-run `manifest.json` closeout.
- **Pluggable adapters and priority order:** Registered adapters execute in deterministic `(priority, name)` order via `AdapterRegistry` (with programmatic registration and `pubrun.reconcile_adapters` entry-point discovery), with built-in adapters running in the order `slurm` (priority `10`), `pbs` (priority `11`), `lsf` (priority `12`), `sge` (priority `13`), then `local` (priority `20`). Adapter warnings route to Standard Error (`stderr`).
- **Local PID, `boot_id`, and Linux control group (cgroup) v1/v2 Out of Memory (OOM) rules:** The built-in `local` adapter inspects only same-host runs (refusing to guess about remote hostnames), checks Linux `boot_id` (from `.pubrun.lock`) and `/proc/stat` `btime` reboot signals before PID liveness to defeat post-reboot PID recycling, verifies live PID identity, and classifies dead or recycled local processes via path-confined Linux cgroup v1 (`memory.oom_control` exact `oom_kill`) and v2 (`memory.events` `oom_kill` and `oom_group_kill`, with `/proc/self/mountinfo` mount fallback) counters against `.pubrun.lock` startup baselines without leaking raw host Universally Unique Identifiers (UUIDs) or User Identifier (UID)-bearing cgroup paths.
- **Batched Slurm `squeue`/`sacct` rules (`<= 200` IDs per call):** The built-in `slurm` adapter validates Slurm job and array task IDs strictly, executes two-phase batched `squeue` then `sacct` queries capped at `<= 200` IDs per subprocess call under `TZ=UTC`, `LC_ALL=C`, and `SLURM_TIME_FORMAT=%Y-%m-%dT%H:%M:%S` (ISO 8601) with inherited `SQUEUE_*` and `SACCT_*` environment variables removed so shell settings cannot hide jobs or change timestamps, elevates step-level `OUT_OF_MEMORY` (excluding `.extern`) and aggregates peak `MaxRSS`, falls back to terminal `squeue` states with medium confidence when `sacct` is unavailable, returns no row, or returns no usable allocation or `batch` row (for example only `.extern` rows), strips trailing `by <uid|username>` suffixes on `CANCELLED`, and degrades non-fatally with bounded `stderr` warnings when Slurm tools are absent, fail, or time out.
- **PBS `qstat`, LSF `bjobs`, and SGE `qacct` rules:** The built-in `pbs`, `lsf`, and `sge` adapters run `qstat -x -f -F json` (at most 200 job IDs per call), `bjobs -a -json -o "<fields>"` (at most 200 job IDs per call, with `LSB_DISPLAY_YEAR=Y` and inherited `LSB_BJOBS_FORMAT` and `LSB_HMS_TIME_FORMAT` removed), and one `qacct -j <job>` call per distinct job number (at most 200 calls per pass, stopping after the first timeout), all with `TZ=UTC` and `LC_ALL=C`. All three fail safe: not-found job IDs, unknown states, rescheduled SGE tasks (`failed` `24` or `25`), ambiguous or duplicate records, and unparseable output leave a run unresolved, while estimated LSF timestamps ending in ` L`, ` E`, or ` X` are discarded rather than treated as recorded end times. Each adapter rejects scheduler records whose start or end time does not fit the run start time within a 300-second tolerance (guarding against reused job IDs), writes only an allowlisted set of evidence fields (omitting user, host, job name, and environment fields), and caps every verdict at `medium` confidence.

### 11.12 Run Cleanup (`clean`)

Interactively delete old run directories.

```
pubrun clean [--dir PATH] [-y|--yes] [--dry-run] [--force-remote-locks] [FILTERS]
```

- Lists candidates with age and size before prompting for confirmation.
- Interactive mode: requires explicit selection by number, range (e.g. `1-3,5`), or `all`. Shows a confirmation table of selected runs before final `y/N` prompt. Nothing is deleted without explicit confirmation.
- Running processes are never deleted regardless of filters. Runs holding a lock from a different remote hostname are skipped unless `--force-remote-locks` is explicitly passed or a valid `high`-confidence `reconciliation.json` sidecar has a non-empty `run_id` matching `.pubrun.lock` (or `manifest.json` when the lock omits `run_id`), in which case `clean` emits an informational note that those runs were included via `reconciliation.json`; `medium`-confidence and `low`-confidence sidecars, missing or mismatched `run_id` values, and unverified remote locks still require `--force-remote-locks`. Non-bypassable guards remain strictly enforced even with `--force-remote-locks`: symlinked run directories, path escapes, symlinked locks, unreadable or corrupt locks, and active local Process Identifiers (PIDs) are always refused.
- Supports shared run-filter options: `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`, and `-n`/`--limit`.
- `--older-than` accepts days (`7d`), hours (`24h`), minutes (`30m`), seconds (`90s`), or bare numbers (days). Invalid, empty, non-finite, or negative values are rejected with an error and no runs are deleted.
- `--status` accepts comma-separated values (e.g. `completed,failed`). Default: all non-running.

### 11.13 Import Mode Wrapper (`run`)

Spawns a child process with `PUBRUN_RUN_MODE_OVERRIDE` and `PUBRUN_IMPORT_MODE` set in the environment.

```
pubrun run [--mode MODE] -- COMMAND [ARGS...]
```

- Sets `PUBRUN_RUN_MODE_OVERRIDE` alongside `PUBRUN_IMPORT_MODE` in the child process environment so the launch-time mode overrides explicit in-code `import pubrun.<mode>` imports (while plain `PUBRUN_IMPORT_MODE` still yields to explicit submodule imports).
- Returns the child process exit code.
- Does not create a run in the wrapper process itself.
- The double dash (`--`) separates pubrun wrapper options from the target command.

Use cases: CI pipelines, shell scripts, Slurm submission scripts, and any case where source code should remain unchanged but import behavior needs control.

### 11.14 Log Interleaving (`combined`)

Post-execution command that chronologically interleaves stdout and stderr logs from one or more runs.

```
pubrun combined [RUN_IDS ...] [--dir PATH] [--output FILE] [-y|--yes] [--force] [FILTERS]
```

- Accepts one or more run IDs. If omitted, selects matching runs (defaulting to the most recent run in `./runs/` when no filters are supplied).
- Parses ISO 8601 timestamps written in standard/deep console modes to chronological order.
- Prefixes each line with stream origin: `[stdout]` / `[stderr]` (and run ID if multiple runs).
- Size thresholds: warns at 250 MB (skipped via `--yes`), aborts at 500 MB (overridden via `--force`; `-f` is `--filter QUERY`, not force).
- Supports shared run-filter options: `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`, and `-n`/`--limit`.
- If logs lack timestamps, falls back to sequential concatenation.

### 11.15 Project Initialization (`init`)

Bootstraps a project configuration file and prints getting-started guidance.

```
pubrun init [DEST]
```

- Writes the annotated default configuration to `DEST` (default `./.pubrun.toml`) and refuses to overwrite an existing file.
- Prints next-step instructions for adding `import pubrun` and viewing runs with `pubrun status`.

### 11.16 Post-Hoc Reproducibility Assessment (`inspect`)

Evaluates a run's reproducibility evidence (with parent `meta_ref` hydration), ranks crash root causes for failed or crashed runs (including lock-only crashes), and runs optional offline preflight checks. No separate `diagnose` subcommand is defined.

```
pubrun inspect [RUN_DIR] [--dir PATH] [--last-failed] [-v|--show-suggestions] [--preflight] [--json | --jsonl] [--strict] [--fail-on warn|mismatch|unknown] [FILTERS]
```

- Read-only and offline: evaluates recorded network filesystems, capture completeness, file provenance (including `file_provenance_sampled_only` at `INFO` severity when tracked files or directory datasets use bounded `sampled_3x1mib_v1` digests or `dir_fingerprint_v1` directory fingerprints instead of full-file hashes), parent-snapshot checks, and optional `--preflight` comparisons against the current host. Both `pubrun inspect --preflight` and `pubrun rerun --preflight` verify `sampled_3x1mib_v1` inputs regardless of `max_hash_bytes` (reading at most 3 MiB), locally verify `dir_fingerprint_v1` directory copies using their recorded `directory_fingerprint.bounds`, and for `pubrun exec` runs verify `invocation.executable` (`entrypoint_executable`: path, POSIX execute permission, and `max_hash_bytes`-bounded SHA-256 digest or file size) and local `invocation.executable.container.image_path` files (`entrypoint_container_image`, leaving remote registry references with `image_path: null` untouched) strictly read-only without executing the binary or probing `--version`.
- Reconciliation sidecar support: for unfinalized manifests and lock-only runs, `inspect` and `assess_run` read valid `reconciliation.json` sidecars read-only without mutating `manifest.json` (finalized manifests ignore stray sidecars). When a valid sidecar applies, `"reconciliation.json"` is appended to `evidence_sources_checked`, `run_outcome_incomplete` reports the reconciled status, adapter, and reason, and unfinalized or lock-only runs reconciled as `completed` return `crash_diagnosis.applicable: false` instead of being mislabeled as crashed.
- For failed, crashed, interrupted, broken-pipe, or non-zero-exit runs (finalized manifests, dead-PID or corrupt lock-only crashed runs, or unfinalized runs with a valid non-`completed` `reconciliation.json` sidecar), ranks candidate root causes across `gpu_oom`, `host_oom`, `disk_space_or_quota`, `timeout`, `signal_abort`, `network_iowait` (marking `system_iowait_pct` as node-wide and indicative only), plus `python_exception` and `unknown_crash` fallbacks. Live `running` lock-only runs continue to exit 1 without being misdiagnosed as crashed.
- `--last-failed` selects the most recent failed or crashed run (skipping newer completed runs, including runs reconciled as `completed`, while honoring valid non-`completed` `reconciliation.json` sidecars) while honoring `-f`, `-F`, `--older-than`, and `--exit-code`. Exits 1 when no failed run matches or `--dir` is missing; exits 2 when combined with positional `RUN_DIR`, `-s`/`--status`, or `-S`/`--not-status`.
- Prints a prominent banner when the inspecting host differs from the host where the run executed.
- `--show-suggestions` (`-v`) prints per-category status, preflight checks, full itemized crash evidence, and per-finding remediation steps; `--json` and `--jsonl` (mutually exclusive; exit `2`) emit the versioned strict RFC 8259 assessment envelope (`schema_version`, `pubrun_version`, the nine remaining `assess_run()` keys, and additive `crash_diagnosis`, plus a `run_not_finalized` material warning on lock-only crashes; `--jsonl` emits one compact line) while routing hydration and auto-detection notices/warnings to `stderr`.
- `--strict` (default threshold `warn`) and `--fail-on {warn,mismatch,unknown}` exit `1` when findings meet the threshold (including `run_not_finalized` on lock-only crashes), after emitting JSON or JSONL when `--json` or `--jsonl` is active.
- Supports shared run-filter options (`-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`; does not accept `-n`/`--limit`).

### 11.17 Live Machine Health Check (`self-check`)

Inspects the current machine for configuration, install, and filesystem pitfalls without modifying any files.

```
pubrun self-check [-v|--show-suggestions] [--json] [--strict] [-q|--quiet]
```

- Evaluates live host filesystems (flagging network mounts such as NFS/Lustre), available memory, load average, `pubrun` import location, config validity, output-directory writability, Git availability, and Python version.
- `--show-suggestions` (`-v`) shows per-item detail and remedies; `--json` emits findings as JSON; `--strict` exits non-zero on any warning; `--quiet` (`-q`) prints only a one-line verdict.

### 11.18 Overhead Benchmarks (`bench`)

Front-end over the packaged standard-library overhead benchmark runtime under `src/pubrun/_bench/` (with source-checkout shims under `benchmarks/`). Works directly from a `pip`-installed wheel in any working directory with no extra runtime dependencies.

```
pubrun bench [--quick|--full|--rigorous] [--no-baseline] [--iterations N] [--passes N] [--local|--submit] [--scheduler auto|slurm|pbs|lsf|sge|local] [-y|--yes] [--unredacted] [--json] [--contribute|--no-contribute] [--prepare-submission] [--submit-file FILE] [--wait-timeout SECONDS] [--no-submit] [--gh-repo OWNER/NAME]
```

- Resolves the default writable results directory to `PUBRUN_RESULTS_DIR` when set in the environment, `benchmarks/results/` inside a `pubrun` source checkout, or `./pubrun-bench-results/` under the current working directory outside a checkout.
- Runs locally by default or auto-detects high-performance computing (HPC) schedulers (Slurm, PBS, LSF, SGE) and offers to submit to a compute node using packaged scripts under `src/pubrun/_bench/scripts/` (never submitting without confirmation unless `--submit` or `-y`/`--yes` is passed).
- Writes only a redacted, share-safe result JSON by default (`--unredacted` also writes the identifying copy) and validates it with the packaged `pubrun._bench.share_safety` validator.
- On Slurm login nodes, supports submit-and-wait polling controlled by `--wait-timeout` (default about 1800s; `0` waits indefinitely), and `--submit-file FILE` contributes an existing redacted result without running benchmarks.

### 11.19 Resource Utilization Charts (`res`, `cpu`, `mem`)

Renders resource utilization summaries and ASCII charts over a run's lifecycle (hydrating any linked parent `meta_ref`), or emits structured resource payloads as JSON/JSONL.

```
pubrun res [RUN_DIR] [--dir PATH] [--utc] [--average] [-l|--last WINDOW] [-w|--width COLS] [--json | --jsonl] [FILTERS]
pubrun cpu [RUN_DIR] [--dir PATH] [--utc] [--average] [-l|--last WINDOW] [-w|--width COLS] [--json | --jsonl] [FILTERS]
pubrun mem [RUN_DIR] [--dir PATH] [--utc] [--average] [-l|--last WINDOW] [-w|--width COLS] [--json | --jsonl] [FILTERS]
```

- `res` (alias `resources`) renders both memory and CPU charts plus recorded `system_memory`, `load_average`, `system_iowait_pct` (node-wide, indicative only), and per-process `io_counters`.
- `cpu` renders the CPU chart only; `mem` renders the memory chart only.
- `--average` plots bucket means instead of maximums; `-l`/`--last` restricts the chart or sample window (e.g., `10m`, `2h`, `30s`; invalid durations exit `1`); `-w`/`--width` overrides chart width in columns.
- `--json` and `--jsonl` (mutually exclusive; exit `2`) emit strict RFC 8259 versioned output (`schema_version`, `pubrun_version`) on `stdout` with hydration and missing-sample warnings routed to `stderr`: `--json` emits `run_id`, `run_dir`, `script`, `status`, `metric`, `scope`, `last`, `events_file_present`, full-run `summary`, `sample_count`, and `--last`-windowed `samples`; `--jsonl` streams one flat record per sample and writes empty `stdout` (with a notice on `stderr`) when no samples exist.
- Supports shared run-filter options (`-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`; does not accept `-n`/`--limit`).

### 11.20 Interactive Dashboard (`ui`)

Launches the interactive Textual terminal dashboard (aliases `tui`, `gui`).

```
pubrun ui [--dir PATH]
```

- Requires the optional `pubrun[tui]` extra (`textual` and `rich`); exits 1 with installation instructions when those dependencies are absent.
- `--dir PATH` overrides the run directory to scan (default: configured `[core].output_dir` or `./runs`).

### 11.21 Issue Reporting and Feedback (`report-bug`, `feedback`)

Issue-reporting subcommand (`report-bug`) with `feedback` as an alias sharing the same handler.

```
pubrun report-bug [--no-browser]
pubrun feedback [--no-browser]
```

- Prints copy-ready environment diagnostics (`pubrun` version, Python version, platform, machine, processor, and system time) and, on an interactive local graphical session unless `--no-browser` is passed, opens the GitHub issue tracker URL (`https://github.com/fariello/pubrun/issues/new`) in the default browser (or prints the URL on headless/non-TTY/SSH sessions).

### 11.21a Shell Tab Completion (`completion`)

Zero-dependency shell tab-completion generator and opt-in installer (`src/pubrun/completion.py`) for `pubrun` and its `pbr` alias across `bash`, `zsh`, `fish`, and `powershell`.

```
pubrun completion <bash|zsh|fish|powershell> [--install [--dest PATH]]
```

- Introspects the live CLI `argparse.ArgumentParser` to emit up-to-date completions for top-level commands, global options, per-command options, choice lists, and nested subcommands (omitting suppressed deprecated flags such as `--show-config`).
- With `--install`, writes the completion script atomically to the shell's standard user completion directory (or `--dest PATH`), refusing symlinks and directory targets, and never modifying shell rc files automatically. Exits `2` if `--dest` is passed without `--install` or an unsupported shell is named; exits `1` on filesystem write errors.

### 11.22 Non-Python Executable Wrapper (`exec`)

Wraps an arbitrary non-Python or external executable (Rust, C++, R, DuckDB, shell scripts, or container runtimes) and records a schema-valid manifest without modifying the target binary or injecting `pubrun` into Python imports (`pubrun run` remains the Python import-mode override wrapper).

```
pubrun exec [-i PATH ...] [-o PATH ...] [--dir PATH] [--group GROUP_ID] [--label LABEL] [--console off|basic|standard|deep] [--resource-scope tree|process] [--sample-interval SECONDS] [--file-level none|name|stat|realpath|sample_hash|hash] [--nested] [--no-version-probe] [-q|--quiet] -- COMMAND [ARGS...]
```

- Resolves the target executable before creating any run directory, exiting `127` when missing and `126` when a directory or non-executable file. Exits `2` on missing command, blank `--input`/`--output`, or non-finite/non-positive `--sample-interval`.
- Records `invocation.entrypoint_type = "exec"`, `invocation.executable` (resolved path, canonical `real_path`, magic-byte format, bounded SHA-256, optional container runtime/image metadata, and allowlisted read-only `--version` probe unless `--no-version-probe` is set), a non-Python `invocation.rerun_command`, and suppressed `python`/`packages` sections.
- Registers `--input` files before execution and deferred `--output` files after execution using `[capture.file_io].level`, overridable via `--file-level` across all six progressive levels (`none`, `name`, `stat`, `realpath`, `sample_hash`, `hash`), where `sample_hash` records bounded `sampled_3x1mib_v1` digests for regular files and `dir_fingerprint_v1` fingerprints for directory targets.
- Monitors the target child process tree (`--resource-scope tree`, default) or direct child (`--resource-scope process`) with `ResourceWatcher(root_pid=...)` and records POSIX `os.wait4` `rusage` peak RSS floor and `timing.cpu_time_seconds`.
- Exports `PUBRUN_PARENT_RUN_ID` to the child environment to prevent double-tracking; passing `--nested` or setting `PUBRUN_ALLOW_NESTED=1` records a linked child run with `run.parent_run_id`.
- Preserves interactive TTY ownership (`start_new_session=False` on interactive TTYs) while using process-group session isolation (`start_new_session=True` + `os.killpg`) on non-TTY POSIX runs, returning the child exit code or `128+N` on signal termination.

### 11.23 Portable Provenance Bundle Export (`bundle`)

Exports one or more tracked runs into a portable `.zip` or `.tar.gz` provenance bundle guarded by a fail-closed share-safety validator, or verifies an existing archive purely in memory.

```
pubrun bundle [RUN ...] [--dir PATH] [-o|--output PATH] [--format zip|tar.gz]
              [--ro-crate] [--license ID] [--include-logs] [--no-events]
              [--all] [--redact-literal TEXT ...] [--redact-pattern REGEX ...]
              [--force] [--json]
              [-f QUERY] [-F QUERY] [-s STATUS] [-S STATUS]
              [--older-than AGE] [--exit-code CODE] [-n LIMIT]

pubrun bundle --verify ARCHIVE [--json]
```

- **Selection:** Accepts zero (latest matching run), one, or multiple run selectors (deduplicating repeated selectors pointing to the same canonical run directory with a stderr warning), or `--all` combined with standard run filters and optional `-n/--limit`. Every selected run must contain a regular `manifest.json`; lock-only running or crashed runs are rejected with exit `1`.
- **Allowlisted artifacts and hydration:** Collects only allowlisted regular files (`manifest.json`, `config.resolved.json`, `reconciliation.json`, `events.jsonl` unless `--no-events`, `methods.md`/`methods.tex` with automatic `methods.md` synthesis when absent, and `stdout.log`/`stderr.log`/`console.log` when `--include-logs` is set). Parent `meta_ref` hydration runs under the directory policy of Section 18.5, and transient `is_hydrated` markers are stripped so bundled manifests remain valid against `schemas/manifest.schema.json`.
- **Fail-closed share-safety contract:** Redacts every member via union-normalized secret rules, home/user-profile path scrubbing, observed and live username/hostname masking, and caller-supplied `--redact-literal`/`--redact-pattern` needles (rejecting empty literals and invalid or empty-matching regular expressions with exit `2`). Validates every archive member in memory before writing; on any finding, refuses export with zero archive files written, emits non-echoing finding records to stderr, and exits `1`. Writes archives atomically with deterministic zip permissions (`0o100644`) and scrubbed tar/gzip identity headers (`uid=0`, `gid=0`, `uname=""`, `gname=""`, no gzip FNAME).
- **Optional RO-Crate 1.1:** `--ro-crate` emits `ro-crate-metadata.json` at the archive root covering `bundle_manifest.json` and all bundled run files, with optional `--license ID` (SPDX identifier or URL, requiring `--ro-crate`).
- **Standalone verification (`--verify`):** Inspects `.zip` and `.tar.gz` archives purely in memory with bounded decompression limits, verifying archive member safety, scrubbed headers, `bundle_manifest.json` SHA-256 inventory, RO-Crate 1.1 graph validity when present, and share-safety rules. Exits `0` when valid and `1` otherwise.
- **Machine-readable output (`--json`):** Emits strict RFC 8259 JSON (`schema_version`, `pubrun_version`, `mode`, plus export or verification details) to stdout while routing notices, warnings, and errors to stderr.

### 11.24 Run-Root Registry (`roots`)

Inspects and curates the user-level run-root registry (lock-free per-root JSON markers stored under `$XDG_STATE_HOME/pubrun/roots`, `~/.local/state/pubrun/roots`, `%LOCALAPPDATA%\pubrun\roots`, or `PUBRUN_STATE_DIR`). Manages registry markers only and never deletes run directories on disk.

```
pubrun roots [list] [--json | --jsonl] [--utc]
pubrun roots add PATH
pubrun roots remove PATH
pubrun roots prune [--dry-run] [-y|--yes]
```

- `list` (default action) lists registered roots sorted by state tier (`ok`, `empty`, `unreadable`, `missing`) with run counts, latest activity (`--utc` formats in UTC), and source (`auto`/`manual`).
- `--json` and `--jsonl` (mutually exclusive; exit `2`) are supported only on `list`: `--json` emits `{"schema_version": "1.0", "pubrun_version": "...", "state_dir": "...", "roots": [...]}` on `stdout`, and `--jsonl` emits one versioned record per registered root (empty `stdout` when no roots are registered). Passing `--json` or `--jsonl` to `add`, `remove`, or `prune` exits `2`.
- `add PATH` registers an existing directory (`source = "manual"`; exits `1` if missing or not a directory). `remove PATH` removes a registered marker (exits `1` if not registered). `prune` removes only markers whose target directory is confirmed `missing` (interactive `[y/N]` prompt on TTY; requires `--yes` on non-TTY streams, exiting `1` without it).

### 11.25 Global CLI Options and Aliases

- `--version`: Prints the `pubrun` version (with commit identifier when available), original author attribution, and Apache-2.0 `NOTICE` reminder, then exits.
- `--no-color`: Disables ANSI color output globally by setting `NO_COLOR=1`. Accepted anywhere on the command line except after `pubrun run` or `pubrun exec` (where arguments belong to the target command).
- `help` translation: `pubrun help`, `pubrun help <command>`, and `pubrun <command> help` translate to `--help`.
- Run-selector reordering: placing a run ID, prefix, or path before a subcommand (for example `pubrun 16528343 cpu`) is rewritten to `pubrun <command> <selector>`.
- Console script alias: `pbr` invokes the same CLI entrypoint as `pubrun` and `python -m pubrun`.
- Uniform machine-readable read output and exit codes: all seven read commands (`status`, `show`/`report`, `inspect`, `diff`, `methods`, `roots`, and `res`/`resources`/`cpu`/`mem`) share a strict RFC 8259 `--json`/`--jsonl` envelope (`schema_version: "1.0"`, `pubrun_version`) with zero ANSI color escapes on `stdout`, all warnings and notices routed to `stderr`, empty `stdout` for zero-record `--jsonl` streams, and a deterministic `0`/`1`/`2` exit-code contract (`0` success, `1` operational/data error or strict threshold trigger, `2` invalid arguments or incompatible flag combinations such as `--json` with `--jsonl`).

---

## 12. Run Directory

### 12.1 Naming Convention

```
<output_dir>/pubrun-<script>-<timestamp>-<pid>-<run_id>/
```

`<output_dir>` is `[core].output_dir` (defaulting to `./runs` when empty, per `src/pubrun/tracker.py::Run.__init__`).

Example:
```
./runs/pubrun-train-20260509T120000Z-12345-a1b2c3d4/
```

### 12.2 Requirements

- Each run directory name MUST include a UTC timestamp, script identifier, PID, and 8-character hex run ID.
- Directory creation MUST be race-safe (uses `mkdir(parents=True, exist_ok=True)`).
- Run directory names MUST be globally unique within the base directory.

### 12.3 Contents

Required: `manifest.json`, `config.resolved.json`.

Optional: `reconciliation.json` (write-once immutable out-of-band reconciliation sidecar written by `pubrun status --reconcile`, conforming to `schemas/reconciliation.schema.json`; never mutates `manifest.json`), `stdout.log`, `stderr.log`, `events.jsonl`, `methods.md`/`methods.tex`, `profile-<phase>.prof` (when `[capture.profiling].enabled = true`), files written by `pubrun.report()` and `pubrun.artifact()`, and transient `.pubrun.lock` during active execution (which stores optional Linux-only `boot_id` and cgroup OOM baseline counters solely in the ephemeral lock file).

---

## 13. Replay and Comparison

The manifest MUST support:

- `pubrun diff`: Semantic comparison between two run manifests.
- `pubrun rerun`: Extraction of the exact replay command.

To support this, the manifest MUST include structured and normalized information about: command line, working directory, Python executable, package versions, environment hints, git state, and output locations.

Replay is **advisory, not guaranteed**. Environment differences between the original and replay machine may cause divergent behavior.

---

## 14. Public API

### 14.1 Implemented Functions

| Function | Signature | Behavior |
|---|---|---|
| `start(**overrides)` | Returns `Run` | Begins tracking. If a run is already active, increments `ref_count` and merges overrides (re-entrant). |
| `stop()` | Returns `None` | Finalizes the active run. Decrements `ref_count`; only writes artifacts when count reaches zero. Safe to call with no active run. |
| `get_current_run()` | Returns `Run \| None` | Returns the active singleton tracker, or `None`. |
| `annotate(message=None, **kwargs)` | Returns `None` | Emits an `annotation` event (`message` is optional). When no run is active, `[events].on_inactive_annotate` (`ignore` default, `warn`, or `error`) governs behavior across all nine inactive-guarded functions: `annotate()`, `phase()`, `report()`, `artifact()`, `register_file()`, `register_input()`, `register_output()`, `register_metadata()`, and `register_seed()` (`src/pubrun/core.py::_handle_inactive`). |
| `phase(name)` | Context manager | Emits `phase_start`/`phase_end` events; `phase_end` carries a monotonic `elapsed_seconds` and `duration_clock: "monotonic"`. Records error type in payload if an exception occurs. Subject to `[events].on_inactive_annotate` when no run is active. |
| `paused()` | Context manager | Suspends *recording* (console tee + subprocess spy) on the calling thread for the block: output still prints, subprocesses still run, but are not recorded. Thread-local, ref-counted/nestable, resumes on exception. Does not pause `annotate()`/`phase()` or resource sampling. |
| `tracked_run(**overrides)` | Context manager | Wraps `start()`/`stop()`. Exit outcome (`_classify_exit_outcome`, `_stop_for_exit`): `KeyboardInterrupt` sets `"interrupted"`, `SystemExit(0)` or `SystemExit(None)` sets `"completed"`, and other exceptions or non-zero `SystemExit` set `"failed"`; `SystemExit` also records its exit code on signal capture. |
| `audit_run(func=None, **overrides)` | Decorator | Wraps a function in `start()`/`stop()` and preserves return value. Applies the same exit-outcome rules as `tracked_run()` (`KeyboardInterrupt` -> `"interrupted"`, `SystemExit(0)` or `SystemExit(None)` -> `"completed"`, other exceptions or non-zero `SystemExit` -> `"failed"`, recording `SystemExit` exit code on signal capture), then re-raises. |
| `diff(run_dir_a, run_dir_b, ignores=None, *, depth="standard", show_same=False)` | Returns `dict` | Compares two run directories after hydrating both manifests (`src/pubrun/core.py::diff`). `depth` (`"basic"`, `"standard"`, or `"deep"`) selects the default `[diff].ignore_*` list when `ignores` is `None`; `show_same=True` includes unchanged keys. Returns `{"added": ..., "removed": ..., "modified": ..., "same": ...}`. |
| `report(name, data)` | Returns `None` | Writes a JSON (`dict`/`list`) or text report into the run directory and emits an annotation. Subject to `[events].on_inactive_annotate` when no run is active. |
| `artifact(filename, content)` | Returns `None` | Writes a text or bytes file into the run directory (run-internal output) and emits an annotation. Subject to `[events].on_inactive_annotate` when no run is active. |
| `print(*args, **kwargs)` | Returns `None` | Calls the builtin `print()` and appends the text to `stdout.log`, skipping direct append when `file=` is not `sys.stdout`, inside `pubrun.paused()`, or when the run's active console tee on `sys.stdout` already records stdout (`src/pubrun/core.py::_should_log_pubrun_print`). |
| `open(file, mode="r", **kwargs)` | Returns a file object | Wraps `builtins.open()` for that one file and records a `data_files` entry at `[capture.file_io].level`. Never patches the global `open()`. At `sample_hash`, computes a deterministic 3x1 MiB `sampled_3x1mib_v1` digest (leaving `sha256 = null`). At `hash`, a sequential binary read or write is hashed as it streams and other modes re-read at close; when `on_over_budget = "sample_hash"` is configured, over-budget regular files within run-wide caps downgrade to `sampled_3x1mib_v1` instead of skipping as `over_budget`. |
| `subprocess.run(...)` / `subprocess.Popen(...)` | As `subprocess` | Explicit subprocess wrappers that record argv, timing, and exit code without the global spy. |
| `popen(cmd, mode="r", bufsize=-1)` | As `os.popen` | Tracked `os.popen()` replacement. |
| `register_file(path, role="input", *, label, digest, digest_algorithm, level, verify_digest, defer, metadata)` | Returns `dict \| None` | Records an external file or directory dataset read or written by other code (for example a library) into `data_files.inputs`, `outputs`, or `mixed` without wrapping its I/O. Accepts `role="input" \| "output" \| "input_output"` (`"input_output"` records into `data_files.mixed`). At `sample_hash` or `hash`, regular files use `sampled_3x1mib_v1` or full-file hashing (with `on_over_budget = "sample_hash"` downgrade), and directories use bounded `mtime`-free `dir_fingerprint_v1` (Hive Parquet, Parquet, Zarr v2/v3, Apache Arrow, and general directories; `sha256 = null`). A caller digest is recorded as asserted unless `verify_digest=True` (which supports full-file hashes as well as `sampled_3x1mib_v1` and `dir_fingerprint_v1`). Outputs (including output directories) may be registered before they exist and are completed at finalization. Subject to `[events].on_inactive_annotate` when no run is active; returns `None` with no active run or at level `none`. |
| `register_input(path, ...)` | Returns `dict \| None` | `register_file(path, role="input", ...)`, supporting both files and directory datasets. Subject to `[events].on_inactive_annotate` when no run is active. |
| `register_output(path, ..., defer=False)` | Returns `dict \| None` | `register_file(path, role="output", ...)`, supporting both files and directory datasets (including deferred outputs). Subject to `[events].on_inactive_annotate` when no run is active. |
| `register_metadata(data=None, **fields)` | Returns `None` | Merges top-level keys from `data` (an optional `Mapping`) and `fields` (`fields` wins over `data`) into `manifest.json` under `extensions.metadata`; repeated calls replace earlier values by top-level key and preserve other keys. Empty calls are valid no-ops that leave `extensions` absent when nothing else is registered. Validates arguments before the active-run check (`TypeError` for non-mapping `data` or non-`str` keys; `ValueError` for blank keys or non-JSON-serializable, `NaN`, or `Infinity` values) and follows `[events].on_inactive_annotate` when no run is active. Thread-safe and fork-safe. |
| `register_seed(value, name="seed")` | Returns `None` | Records `{"name": <stripped name>, "value": <value>}` in `manifest.json` under `determinism.registered_seeds` (alongside `determinism.capture_state = {"status": "complete"}`); registering the same stripped `name` again replaces its value in place while keeping its position. Records only and never seeds any generator. Validates arguments before the active-run check (`TypeError` for non-`str` `name`; `ValueError` for blank `name`, `None` value, or non-JSON-serializable, `NaN`, or `Infinity` values) and follows `[events].on_inactive_annotate` when no run is active. Thread-safe and fork-safe. |

### 14.2 Re-Entrant Start Behavior

If `start()` is called while a run is already active:
1. The existing run's `ref_count` is incremented.
2. If the override includes a new `output_dir`, the run directory is migrated via `shutil.move()`.
3. The existing `Run` instance is returned (not a new one).

### 14.3 Retired APIs

The previously planned `register_artifact()` is retired and will not be added: use
`pubrun.artifact()` to write a file into the run directory, and
`pubrun.register_output()` or `pubrun.register_file()` to record an external file
produced elsewhere (see 14.1).

---

## 15. Subprocess Spy

### 15.1 Mechanism

`SubprocessSpy` monkey-patches `subprocess.Popen.__init__`, `subprocess.Popen.wait`, `subprocess.Popen.poll`, `subprocess.Popen.__del__`, and `os.system` to transparently record spawned process metadata.

### 15.2 Recorded Fields

Each subprocess record includes: `argv`, `started_at_utc`, `ended_at_utc`, `cwd`, `exit_code`, and `capture_state`. Once the process is observed to finish (or the launch fails, or finalization closes an unwaited record), the record also carries `elapsed_seconds` (nonnegative monotonic duration) and `duration_clock: "monotonic"`. Monotonic start readings are held in an internal map keyed by record identity and are never serialized. At finalization, `SubprocessSpy` records the exit of an unwaited child when `pubrun` can observe it (through `Popen.__del__`, `subprocess._cleanup()` on a later `Popen` launch, or a non-blocking `poll()`), and otherwise leaves `exit_code` and `ended_at_utc` as `null` and marks `capture_state` as `"partial"` with a `detail`. The explicit wrappers (`pubrun.subprocess.run`, `pubrun.subprocess.Popen`, `pubrun.popen`) record the same timing fields plus `pid`, and on a failed launch record `error` and `capture_state: {"status": "failed", "detail": ...}` before re-raising.

### 15.3 Memory Safety

Recording stops after `max_tracked_commands` (default 5000) to prevent OOM in long-running loops.

### 15.4 Thread Safety

Record mutations are protected by `threading.Lock`.

### 15.5 Internal Bypass

Internal `pubrun` subprocess calls (e.g., `git` queries) use the `disable_spy()` context manager to prevent circular logging.

### 15.6 Argv Redaction

If `[redaction].argv_enabled = true`, subprocess argument values matching the sensitive key regex are replaced with `[REDACTED]` before recording.

### 15.7 OS System Interception

`os.system(cmd)` calls are intercepted. The command string is parsed via `shlex.split()` with a fallback for unterminated quotes.

**Windows limitation**: `os.system` interception uses shell-string parsing rather than structured argument lists.

---

## 16. Resource Watcher

### 16.1 Mechanism

`ResourceWatcher` is a daemon thread that periodically samples process memory (RSS) and CPU utilization.

### 16.2 Configuration

- `scope` (default `"process"`): `"process"` monitors only the main process; `"tree"` sums RSS across the entire process tree on Linux, macOS, and Windows and sums tree CPU on Linux and Windows.
- `sample_interval_seconds` (default `15`): How often the thread wakes to sample.
- `max_consecutive_failures` (default `3`): The thread self-terminates after this many consecutive read failures.
- `poll_timeout` (default `3`s): Per-poll timeout in seconds for macOS/Windows sampling subprocesses (`ps` and `wmic`).
- `system_metrics` (default `true`): When enabled (and `[capture.resources].depth != "off"`), also samples host `system_memory`, `load_average`, Linux node-wide `system_iowait_pct`, and Linux per-process `io_counters`.

### 16.3 Platform Support

| Platform | RSS Source (process) | RSS Source (tree) |
|---|---|---|
| Linux | `/proc/self/statm` | `/proc/<pid>/task/<tid>/children` recursive walk across all threads (`_get_linux_child_pids`) |
| macOS | `ps -o rss= -p <pid>` | `ps -eo pid,ppid,rss` with in-Python tree walk |
| Windows | Win32 `K32GetProcessMemoryInfo` / `psapi.GetProcessMemoryInfo` via `ctypes`, with `wmic` subprocess fallback (`_get_rss_windows`) | `CreateToolhelp32Snapshot` parent walk with a creation-time guard, summing `WorkingSetSize` (`_sample_tree_windows`) |

Tree CPU (`_poll_tree_cpu`) is measured on Linux (from `/proc/<pid>/stat` cumulative jiffy deltas across the process tree) and Windows (from summed `GetProcessTimes` kernel and user time deltas across the process tree via `_sample_tree_windows`), and is unmeasured on macOS.

### 16.4 Output

The `resources` manifest section contains: `scope`, `peak_rss_bytes`, `end_rss_bytes`, `peak_cpu_percent`, and `capture_state`. When `scope = "tree"`, it also includes `peak_tree_rss_bytes`, `end_tree_rss_bytes`, and `peak_tree_cpu_percent` (Linux and Windows, `% of one core`, `null` where unmeasured). When `system_metrics = true` and available on the host, it also includes:

- `system_memory`: `start`, `last`, and `min_available` host memory snapshots.
- `load_average`: `start`, `last`, and `max_1min` load averages.
- `system_iowait_pct`: `last` and `max` Linux node-wide iowait percentages (indicative only).
- `io_counters`: Linux `/proc/self/io` per-process `start`, `last`, and `delta` byte counters.

---

## 16b. Phase-Scoped Profiling

### 16b.1 Mechanism

When `[capture.profiling].enabled = true`, `pubrun.phase()` blocks are profiled using the configured backend. A `profile-<phase_name>.prof` file is saved to the run directory for each phase.

### 16b.2 Configuration

- `enabled` (default `false`): Must be explicitly opted in.
- `backend` (default `"cprofile"`): `"cprofile"` uses stdlib (zero dependencies); `"yappi"` requires user installation.

### 16b.3 Output

Each profiled phase produces a pstats-compatible `.prof` file. A `profile_saved` event is emitted to `events.jsonl` for discoverability.

---

## 17. Ghost Mode

Ghost mode activates strictly when run output is unusable at startup: either `run_dir.mkdir()` fails or the initial `ArtifactWriter.write_startup_manifest()` fails (for example, on a read-only filesystem or unavailable storage). A failure inside an individual capture engine MUST NOT trigger ghost mode; it degrades only that section into a partial manifest.

When startup output fails:

1. If any hooks, background workers, file handles, or `.pubrun.lock` were already created by the failing run, `Run` latches `_finalized = True`, `_hardware_write_closed = True`, and `is_active = False` under `_run_lock`, then calls `_rollback_owned_hooks(stage="rollback")` to tear down only resources owned by this run while leaving pre-existing and later third-party wrappers intact.
2. `atexit` registration is skipped (or unregistered).
3. `writer` is cleared to `None`, `is_active` is set to `False`, `status.outcome` is set to `"ghost"`, and `_active_run` is published so nested `start()` calls increment `ref_count` without running `_merge_and_migrate()`.
4. One bounded, redacted warning is printed to `sys.stderr` (never raw exception tracebacks or sensitive values).
5. The host script continues execution unaffected. Calling `stop()` on a ghost run preserves `outcome = "ghost"` and clears `_active_run` when `ref_count` reaches zero.

Ghost mode MUST never crash the host script.

---

## 18. HPC Parent-Child Hydration

### 18.1 Purpose

In large cluster deployments, child runs can skip heavy capture (packages, hardware, environment) and inherit it from a shared parent snapshot.

### 18.2 Workflow

1. **Parent**: `pubrun meta --out /shared/proj/meta.json --deep`
2. **Allowlist configuration**: add `[report].meta_ref_allowed_dirs = ["/shared/proj"]` (or `[report].allow_external_meta_ref = true`) to `.pubrun.toml` (see Section 18.5).
3. **Children**: `export PUBRUN_META_REF=/shared/proj/meta.json && python script.py`

### 18.3 Hydration Rules

When `meta_ref` is set and any hydrating caller runs (`pubrun show` and hidden alias `report`, `pubrun res`/`resources`/`cpu`/`mem`, `pubrun methods` including `--all`, `pubrun bundle`, `pubrun inspect`, `pubrun rerun --preflight`, `pubrun diff`, Python `pubrun.diff()`, and the TUI `pubrun ui`/`tui`/`gui`):

- The hydrator resolves `meta_ref` against `Path(manifest_path).parent`, checks the `.json` extension and directory policy (Section 18.5) before probing file existence, and loads the referenced `meta.json`.
- For each of the 7 sections in `HYDRABLE_SECTIONS` (`[hardware, process, python, packages, environment, git, host]`): if the child section is missing or has `capture_state.status` in `[suppressed, off, unavailable, unknown, partial]`, it is replaced in memory with the parent section when present. Note that `pubrun meta` captures 6 sections (`hardware`, `python`, `packages`, `git`, `environment`, `host`); it does not capture `process`.
- Hydrated sections are marked with `is_hydrated = true` in memory (`pubrun bundle` strips this transient marker before writing bundled manifests so they conform to `schemas/manifest.schema.json`).

### 18.4 Drift Detection

The hydrator compares the child script's `mtime` against the parent snapshot's `started_at_utc`. If the script was modified after the parent snapshot, a drift warning is emitted.

### 18.5 Security

The `meta_ref` path MUST end with `.json`. If it resolves outside the manifest's parent directory, it is **rejected by default** to prevent arbitrary file reads from tampered manifests. This behavior is controlled by `[report].allow_external_meta_ref` (bool, default `false`) and `[report].meta_ref_allowed_dirs` (list of permitted absolute paths). HPC workflows that legitimately reference shared files should add the shared directory to the allowlist.

---

## 19. Writer and Finalization

### 19.1 Artifact Writer

The `ArtifactWriter` serializes run state to disk and reports write outcomes without raising into the host script.

Artifacts written:
1. `manifest.json`: Written atomically via `Run.to_manifest_dict()` at startup (`write_startup_manifest()`, returning `True` on success or `False` on failure while recording a bounded redacted `last_error`), optionally refreshed once when background hardware finishes (if initial startup did not already include completed hardware and the run is still active and unfinalized), and written once at finalization (`write_artifacts()`, returning `True` when `manifest.json` wrote atomically or was already written for a finalized run, and `False` on failure).
2. `config.resolved.json`: Written atomically at startup with the resolved configuration dictionary. `ArtifactWriter` tracks `(target_path, sha256_digest, durability_rank)` over canonical sorted JSON so unchanged configuration skips redundant rewrites during hardware refreshes and finalization. Mid-run configuration changes or `run_dir` migrations via `Run._merge_and_migrate()` persist updated `config.resolved.json` immediately through `sync_config_if_changed()`. At finalization, `config.resolved.json` writes are guarded separately so a config write failure logs at most one bounded redacted warning and never prevents writing `manifest.json`.
3. `methods.md` or `methods.tex`: Auto-generated methodology paragraph written at finalization. A failure in methods generation is non-fatal and MUST NOT cause `write_artifacts()` to return `False`.

When `write_artifacts()` fails to write `manifest.json`, it records a bounded redacted `last_error` and emits at most one bounded redacted warning (`_write_failure_warned`) without dumping tracebacks or configuration dictionaries. `ArtifactWriter.unregister_atexit()` removes the registered `atexit` callback cleanly during normal `stop()` or ghost rollback.

### 19.2 Finalization Lifecycle

1. `stop()` updates `_outcome` by escalation only: an inner `stop()` that completes normally does not record `"completed"` while outer references remain, an existing outcome is replaced only by a higher-ranked one (`"completed"` < `"interrupted"` < `"failed"`), and `"ghost"` is never replaced (nor is `_outcome` changed once finalization has started or finished). It then decrements `ref_count`, and when `ref_count` reaches zero calls `_finalize_state()` and `write_artifacts()` inside `try ... finally:`. The `finally` block always removes `.pubrun.lock` when `writer is None`, unregisters `atexit` when a writer exists, and clears `_active_run` if it still points to this run.
2. `_finalize_state()` is **idempotent** (guarded by `_finalized` under `_run_lock`). It:
   - Uses the workload-end anchor `t2` (`ended_at_utc` plus an in-memory monotonic reading) read before `_run_lock` is acquired (by `stop()` when it is called, otherwise by `_finalize_state()` itself), so neither waiting for `_run_lock` (for example behind a background hardware manifest refresh) nor teardown latency inflates `workload_seconds`. `_finalized = True` is still latched under `_run_lock`, before waiting for background hardware.
   - Runs every pre-teardown step independently in its own `try/except` guard: waiting up to `2.0`s for background hardware completion (then closing `_hardware_write_closed = True` under `_run_lock`), checking `signal_capture.get_records()` for interruption signals (`SIGINT`, `SIGTERM`, `SIGHUP`), and recording the process exit code.
   - Runs every teardown step independently via `_rollback_owned_hooks(stage="finalization")` so a first or second cleanup failure never blocks remaining steps: (a) `SubprocessSpy.finalize_all()`, record snapshot, and `SubprocessSpy.uninstall(owner=...)` in separate guards; (b) `ConsoleInterceptor.stop()` (marking `console` `"failed"` instead of `"pending"` if teardown raises); (c) `ResourceWatcher.stop()` and `to_manifest_dict()` in separate guards; (d) pending deferred file registrations; (e) `EventStream.close()`; (f) disabling active profilers individually; (g) `SignalExitCapture.get_records()` and `uninstall()` in separate guards. `.pubrun.lock` stays intact across `stage="finalization"` teardown and package refresh (ghost rollback via `stage="rollback"` removes `.pubrun.lock` immediately).
   - Refreshes and merges finalization package snapshots safely without losing startup package data if refresh fails.
3. `write_artifacts()` calls `_finalize_state()` before acquiring reentrant `_write_lock` (preserving `_run_lock` before `_write_lock` lock ordering to prevent deadlock with `pubrun-hw`), checks `_artifacts_written` for idempotency, persists or durability-upgrades `config.resolved.json` if needed, records the finalization-end anchor `t3` (`finalized_at_utc`), builds the manifest (which freezes the finalized `timing` section on first build so it is never recomputed), writes final `manifest.json` once atomically, sets `_artifacts_written = True`, removes `.pubrun.lock` only after `manifest.json` is written (preserving `.pubrun.lock` if writing `manifest.json` fails so dead-PID crash detection still works), and writes `methods.{md,tex}` non-fatally.
4. The `atexit` handler calls `write_artifacts()` as a safety net (unregistered after normal `stop()`; if invoked after finalization, `_artifacts_written` returns `True` immediately without rewriting finalized artifacts).
5. During active execution, if `EventStream.emit()` encounters a disk write or flush error, it closes and detaches `self._file = None` and clears its buffer under `self._lock` (preventing repeated failing writes) and emits at most one bounded redacted warning outside `self._lock` per failure episode.

### 19.3 Atomic Visibility, Explicit Durability Policy, and Platform Limits

Atomic visibility is always enforced regardless of durability policy: every write to `manifest.json` and `config.resolved.json` uses a unique temporary file, `flush()`, and `os.replace()`, ensuring concurrent readers never observe partial JSON and cleaning up temporary files on error.

Explicit disk synchronization is configured separately via `[core].artifact_durability` (default `"fsync"`):

- `"fsync"` (default): Calls file `os.fsync()` before `os.replace()` on startup, refresh, and finalized writes (no parent-directory sync).
- `"finalize"`: Omits `os.fsync()` on intermediate startup and refresh snapshots while preserving atomic visibility; applies file `os.fsync()` on finalization in `write_artifacts()`, upgrading an unchanged startup `config.resolved.json` in place (`open(..., "r+b")` + `os.fsync()`) without rewriting it (falling back to atomic rewrite on `OSError`).
- `"atomic"`: Atomic temporary file and `os.replace()` with zero `os.fsync()` calls.
- `"strict"`: File `os.fsync()` before `os.replace()` plus best-effort Portable Operating System Interface (POSIX) parent-directory `os.fsync()` (`O_DIRECTORY | O_CLOEXEC`) after `os.replace()`.
- Invalid values log one bounded warning per distinct invalid value and fall back safely to `"fsync"`.

Platform limits: Linux uses POSIX `fsync(2)`; macOS uses POSIX `fsync(2)` rather than `F_FULLFSYNC`; Windows uses `FlushFileBuffers` on files only (parent-directory sync is unsupported and skipped cleanly in `"strict"` mode); Network File System (NFS) and Lustre incur synchronous remote procedure call (RPC) and writeback overhead on `fsync` and skip unsupported directory sync cleanly on `OSError`.

### 19.4 Golden Rule

The writer MUST catch all exceptions. pubrun MUST NEVER crash the host script due to serialization failure.

---

## 20. Failure Behavior

The system MUST:

- Never crash the host script due solely to capture, cleanup, or serialization failure.
- Isolate every capture engine (`invocation`, `git`, `process`, `python`, `packages`, `environment`, `hardware`, `host`, `filesystem`, `subprocesses`, `console`, `events`, `resources`, and `signals`) inside its own failure guard (`hardware`, `host`, and `filesystem` each isolated separately) so an error in one engine preserves unrelated healthy sections and the host script's normal return value and exit code.
- Mark each failed section with `capture_state.status = "failed"` and a single-line, redacted, length-bounded `detail` string (`<= 240` characters via `format_safe_error_detail()`, with no tracebacks or leaked secrets).
- Set `capture.capture_state.status = "partial"` (naming the degraded sections in `detail`) whenever any section failed, covering both escaping exceptions and self-caught failed returns, while keeping `status.outcome` accurate to the host script's execution outcome.
- Record structured `capture-error` entries (`kind = "capture-error"`, `type`, bounded redacted `message`, `traceback = null`, optional `section`, optional `stage`) in `errors.records` under `_errors_lock`, capped at `MAX_CAPTURE_ERRORS = 50`. When additional errors exceed the cap, set `errors.capture_state.status = "partial"` with the omitted count.
- Emit bounded runtime warnings without traceback spam: at most one warning per `(section, stage)` in `Run`, at most one per write-failure episode in `EventStream` (outside its lock), and at most one on finalization write failure in `ArtifactWriter`.
- Enforce transactional installation, prior `faulthandler.is_enabled()` preservation, identity-guarded restoration, and passive passthrough across all process-global hooks (`sys.stdout`/`sys.stderr`, `faulthandler`, signal handlers, `sys.excepthook`, `subprocess.Popen.__init__`, `subprocess.Popen.wait`, `subprocess.Popen.poll`, `subprocess.Popen.__del__`, `os.system`) so later third-party wrappers are never overwritten.
- Surface partial manifests honestly in downstream consumers without crashing on `null` or malformed fields:
  - `pubrun report` (across `basic`, `standard`, `deep`, and `section="env"`/`"packages"` extracts, respecting `NO_COLOR`) renders a bounded `[WARN ]` summary of failed sections and up to 10 `capture-error` records (with overflow and truncation detail) and displays `capture failed` instead of misleading empty counts.
  - `pubrun inspect` emits `WARN` findings (`{section}_capture_failed`, deduplicated `capture_error_{section}`, and `errors_capture_partial` truncation notices) distinct from `"suppressed"` (`*_off`).
  - `pubrun methods` (both single-run and multi-run across all manifests in scope) states explicitly when package capture failed or was disabled rather than claiming standard-library-only dependencies, and appends a partial-provenance disclosure (escaping underscores in LaTeX) while leaving healthy complete manifests unchanged.

---

## 21. Acceptance Criteria

A valid implementation must satisfy all of the following:

1. `import pubrun` works cleanly.
2. `from pubrun import start` works cleanly.
3. Plain import is lightweight and safe (boot failure does not crash; `importlib.util.find_spec` module discovery defers auto-start so the probe itself never starts a run or deadlocks under the import lock, and the first later `import pubrun` runs the normal boot sequence).
4. Configuration is discovered from home and local locations.
5. `pubrun --create-config` creates a fully commented default config.
6. `pubrun --show-config` displays the default config (deprecated hidden compatibility flag; prefer `pubrun show default config`).
7. `pubrun --info` displays system capabilities.
8. `pubrun --run-tests` executes the self-test suite.
9. One-line explicit usage (`pubrun.start()` / `pubrun.stop()`) works.
10. A manifest is produced for tracked runs.
11. Failures are captured without breaking the host script.
12. Console teeing is configurable and preserves normal output.
13. Output is deterministic enough for comparison tooling.
14. Sensitive values are redacted by default.
15. Environment variable `PUBRUN_META_REF` sets `core.meta_ref`.
16. Environment variable `PUBRUN_AUTO_START` overrides auto-start.
17. Environment variable `PUBRUN_PROFILE` sets `core.profile` (deprecated and inert; retained for 1.x compatibility with a `profile_deprecated` config notice).
18. Phase and annotation events bypass event throttling.

---

## 22. Summary

`pubrun` provides structured, low-friction run provenance with optional depth and extensibility.

It supports both explicit activation and configuration-driven automatic behavior, including standard import patterns, discoverable configuration files, and generation of a fully commented default configuration file.

---

[README](../README.md) | [Architecture](architecture.md) | [Functional Spec](functional_spec.md) | [API](api.md) | [CLI](cli.md) | [Configuration](configuration.md) | [Manifest](manifest.md) | [Performance](performance.md) | [Research Use](research-use.md) | [HPC](hpc.md) | [Changelog](../CHANGELOG.md)
