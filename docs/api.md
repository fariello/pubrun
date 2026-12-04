[README](../README.md) | [Architecture](architecture.md) | [Functional Spec](functional_spec.md) | [API](api.md) | [CLI](cli.md) | [Configuration](configuration.md) | [Manifest](manifest.md) | [Performance](performance.md) | [Research Use](research-use.md) | [HPC](hpc.md) | [Changelog](../CHANGELOG.md)

# pubrun Python API

`pubrun` provides a minimal Python API for execution tracing. Most users only need `import pubrun`. For deeper control, the API offers explicit start/stop, custom annotations, phase timing, and semantic diffing.

---

## 1. Zero-Friction Invocation

By default, simply importing the module starts a standard trace automatically.

```python
import pubrun

# Your code is already being tracked.
print("Training model...")
```

> [!NOTE]
> By default, `pubrun` does NOT capture stdout/stderr (the default `capture_mode` is `"off"`). To enable output logging, set `capture_mode = "standard"` in `.pubrun.toml`, or use `import pubrun.noauto as pubrun` followed by `pubrun.start(console={"capture_mode": "standard"})`. Passing `console=` to a run that is already active (for example after a plain `import pubrun`) does not turn console capture on. See [Configuration Reference](configuration.md) for all console options including Jupyter auto-detection and non-TTY overrides.

### Import Modes

Use namespaced imports to control import-time behavior without config files:

```python
import pubrun.auto as pubrun     # Explicit form of the default `import pubrun` (auto-start).
import pubrun.full as pubrun     # Auto-start and FORCE console capture on (capture everything).
import pubrun.noauto as pubrun   # Load API only. Start manually later.
import pubrun.nopatch as pubrun  # Auto-start, skip subprocess/console patches, keep signal hooks.
import pubrun.noconsole as pubrun # Auto-start, skip console patch, keep subprocess/signal hooks.
import pubrun.minimal as pubrun  # API only. No auto-start, all hooks/patches disabled.
```

| Mode | Auto-start | Global hooks/patches | Use case |
|------|-----------|-------------|----------|
| `auto` | Yes | Yes (permitted) | Default. Auto-start on import. Console tee is permitted but off unless `capture_mode` is set (see note above). |
| `full` | Yes | Yes; **console forced on** | One-import "capture everything," including console output. Forces the console tee on regardless of `capture_mode` (the opposite of `noconsole`), still respecting the Jupyter/non-TTY safety guards. |
| `noauto` | No | Yes | Libraries or scripts that start tracking explicitly. |
| `nopatch` | Yes | No patches (signals active) | When monkey-patching conflicts with other tools (debuggers, profilers). |
| `noconsole` | Yes | Subprocesses/signals active | When stdout/stderr console wrapping is undesirable but subprocesses/signals tracking is needed. |
| `minimal` | No | No | Shared library code that may or may not want tracking. |

> **Import mode is absolute.** An in-code `import pubrun.<mode>` overrides env vars and config files for the scope/hooks it dictates; only the launch-time `pubrun run --mode <mode>` overrides the in-code import. So `full` forces console capture even if config sets `capture_mode = "off"`, and `noconsole` forbids it even if config sets `"standard"`.

Alternatively, configure project-wide:

```toml
[imports]
mode = "noauto"
```

Or use the CLI wrapper:

```bash
pubrun run --mode minimal -- python script.py
```

Legacy approaches still work with one caveat: `PUBRUN_AUTO_START=false` disables auto-start at import time, while `[core].auto_start = false` takes effect only in a config file that does not also set `[imports].mode` (because `[imports].mode` wins within one file). Files written by `pubrun init` or `pubrun --create-config` set `[imports].mode = "auto"`, so set `[imports].mode = "noauto"` in those files instead.

---

## 2. Explicit Tracking Control

When auto-start is disabled (for example with `import pubrun.noauto as pubrun`), you control the run lifecycle manually. Under the default `auto` mode, `import pubrun` already starts a run and holds one reference to it. Calling `start()` then joins that active run and merges overrides into it, and the matching `stop()` only decrements the reference count back to `1`, so the run is finalized at interpreter exit rather than at `stop()`.

### `pubrun.start(**overrides) → Run`

Begins tracking. Returns the active `Run` instance. API overrides always take the highest precedence over any config file.

```python
import pubrun.noauto as pubrun

tracker = pubrun.start(output_dir="./custom_storage", console={"capture_mode": "standard"})

# ... do work ...

pubrun.stop()
```

**Override syntax:** For convenience, common `[core]` keys can be passed as flat kwargs:

```python
pubrun.start(output_dir="./runs")                      # Equivalent to core={"output_dir": "./runs"}
pubrun.start(group="sweep-1")                          # Equivalent to core={"group": "sweep-1"}
pubrun.start(label="baseline-lr1e-3")                  # Equivalent to core={"label": "baseline-lr1e-3"}
pubrun.start(core={"output_dir": "./runs"})            # Explicit nested form also works
pubrun.start(capture={"file_io": {"level": "hash"}})   # Any other section uses a nested dict
```

**Timing:** `start()` creates the `Run`, which records `started_at_utc` and begins timing `pubrun`'s own startup capture. When startup capture and the startup manifest write finish, the run records `workload_started_at_utc`; the gap is reported as `timing.startup_overhead_seconds`. Everything your code does from that point until `stop()` is the tracked workload (`timing.workload_seconds`). Durations are measured with the monotonic clock `time.perf_counter()`, so they stay correct if the system clock changes during the run.

> [!IMPORTANT]
> `pubrun` measures the **tracked interval**, not the whole process lifetime. If you import `pubrun` (auto mode) or call `start()` partway through a script, any work done before that point, including interpreter startup and earlier imports, is not included in any `timing` duration. Each manifest records this as `timing.interval_scope = "tracked_interval"`.

Flat shortcuts: `profile`, `output_dir`, `auto_start`, `meta_ref`, `group`, and `label` (matching `src/pubrun/config.py::_CORE_SHORTCUTS`). `group` records an optional user-supplied group identifier in `manifest["run"]["group_id"]` for rollup grouping in `pubrun status` (also configurable via the `PUBRUN_GROUP` environment variable or `[core].group`). `label` records a trimmed, sanitized non-empty human-readable label in `manifest["run"]["run_label"]` and `.pubrun.lock["run_label"]` (also configurable via the `PUBRUN_LABEL` environment variable or `[core].label`, with API overrides taking precedence over `PUBRUN_LABEL`, local config, and user config). `profile` is accepted only for compatibility, changes nothing, and records a `profile_deprecated` entry in the manifest's `config.notices` when set to a non-default value (it is never raised). All other overrides use nested dicts matching the TOML structure (for example `console={"capture_mode": "off"}`).

If you pass an unrecognized top-level keyword argument to `start()`, `pubrun` logs a warning on the `pubrun` logger (including a close-match suggestion when one exists) and passes the key through unchanged without raising, so custom metadata keys remain backward-compatible.

> [!NOTE]
> If both flat and nested forms are passed for the same key, the flat shortcut wins: `start(core={"output_dir": "./a"}, output_dir="./b")` results in `output_dir = "./b"`.

**Partial capture versus narrow ghost mode:**
- If an individual capture engine fails during `start()`, `pubrun` isolates that failure to the affected section (`capture_state.status = "failed"` with a bounded redacted `detail`), appends a `"capture-error"` entry to `errors.records` (up to `MAX_CAPTURE_ERRORS = 50`), sets `capture.capture_state.status = "partial"`, and keeps all other capture active without affecting host execution.
- Ghost mode (`outcome = "ghost"`, `is_active = False`, `writer = None`) activates only when run output itself is unusable at startup (`run_dir` creation or initial startup manifest write fails, such as on read-only storage). If output fails after hooks were installed, `start()` rolls back every hook, thread, open handle, and lock file owned by that run before returning the ghost `Run` instance.
- Calling `start(**overrides)` while a ghost run is active increments `ref_count` and returns the ghost run without running `_merge_and_migrate()`. Calling `start(**overrides)` while a healthy run is active merges overrides and respects the active import mode's `patch_subprocesses` permission before installing `SubprocessSpy` mid-run.

### `pubrun.stop()`

Finalizes the active run: writes the manifest, closes log files, and resets internal state. Safe to call even if no run is active.

`stop()` decrements `ref_count` and finalizes only when `ref_count` reaches zero. Repeated `stop()` calls (and the `atexit` safety net) are idempotent and never rewrite already-finalized artifacts. Every teardown step runs independently so a failure in one cleanup step never skips restoring other hooks, unregistering `atexit`, writing artifacts, or clearing `get_current_run()`. Calling `stop()` on a ghost run preserves `outcome = "ghost"` and clears the active run reference when `ref_count` reaches zero.

The run outcome depends on how the run ends:
- **Explicit `pubrun.stop()`:** records `"completed"` only when the final outer reference closes (an inner `stop()` that completes normally does not record `"completed"` while outer references remain). Once an outcome is recorded, it is replaced only by a higher-ranked outcome (`"completed"` < `"interrupted"` < `"failed"`); `"ghost"` is never replaced. Calling the final `pubrun.stop()` inside an `except` block still records `"completed"` if no higher-ranked outcome was already recorded.
- **`tracked_run()` and `audit_run()`:** classify the exception leaving the block or call. No exception, `SystemExit(0)`, or `SystemExit(None)` gives `"completed"`; `KeyboardInterrupt` gives `"interrupted"`; any other exception or non-zero `SystemExit` (including `SystemExit(True)`) gives `"failed"`.
- **Interpreter-exit finalization (no explicit stop):** classifies the recorded exit. Builtin `exit()` and `quit()` are recorded like `sys.exit()`. A `KeyboardInterrupt` gives `"interrupted"`; a non-zero exit code (for example `sys.exit(3)`, `exit(4)`, or `quit(4)`) or an unhandled exception other than `SystemExit` gives `"failed"`; anything else gives `"completed"`. At interpreter-exit finalization, `signals.exit_code` is recorded as `0` only when the main module finished normally; a `raise SystemExit(N)` in the main module is recorded on Python 3.12 and later (classifying non-zero `N` as `"failed"`); otherwise `exit_code` remains `null`.
- **Signal override:** after classification, a `"completed"` run that received `SIGINT`, `SIGTERM`, or `SIGHUP` becomes `"interrupted"`.
- `"ghost"`: The run entered ghost mode because run output was unusable at startup.

```python
pubrun.stop()
```

**Timing:** when the reference count reaches zero, `stop()` first marks the end of the tracked workload (`timing.ended_at_utc`) and only then waits (up to 2 s) for background hardware capture, tears down capture engines, refreshes package data, and writes `config.resolved.json`. That finalization work is reported separately as `timing.finalization_overhead_seconds` (with the hardware wait also shown on its own as `timing.hardware_wait_seconds`), so it never inflates `timing.workload_seconds`. The final atomic `manifest.json` write happens after the timing section is frozen, so it is not included in any persisted duration. `timing.elapsed_seconds` equals `timing.workload_seconds` (`timing.elapsed_basis = "workload"`). A nested `stop()` that only decrements the reference count does not end the workload.

```python
import json
import pubrun.noauto as pubrun

run = pubrun.start()
do_work()
pubrun.stop()

timing = json.load(open(run.run_dir / "manifest.json"))["timing"]
print(timing["workload_seconds"])          # your code only
print(timing["startup_overhead_seconds"])  # pubrun startup capture
print(timing["finalization_overhead_seconds"])  # pubrun finalization, before manifest.json
```

### `pubrun.get_current_run() → Run | None`

Returns the active `Run` tracker instance, or `None` if no run is active. Useful for conditional logic or accessing the `run_dir` path.

```python
run = pubrun.get_current_run()
if run:
    print(f"Artifacts will be saved to {run.run_dir}")
```

---

## 3. Custom Annotations

Record custom runtime data during an active run. `annotate()` writes timestamped events to `events.jsonl`, while `register_metadata()` and `register_seed()` write run-level data into `manifest.json`.

### `pubrun.annotate(message=None, **payload)`

```python
import pubrun

def process_chunk(matrix):
    pubrun.annotate("chunk_evaluation", shape=str(matrix.shape), loss=0.54)
```

If no run is active, `annotate()` silently does nothing (by default). This behavior is configurable:

```toml
[events]
enabled = true

# What happens if annotate() is called with no active run?
# "ignore" (default, safest) | "warn" | "error" (raises RuntimeError)
on_inactive_annotate = "ignore"
```

Despite its name, `on_inactive_annotate` governs all nine functions that handle inactive calls: `annotate()`, `phase()`, `report()`, `artifact()`, `register_file()`, `register_input()`, `register_output()`, `register_metadata()`, and `register_seed()`.

### `pubrun.register_metadata(data=None, **fields)`

Records structured run-level metadata in `manifest.json` under `extensions.metadata`.

*   **Arguments**:
    *   `data`: Optional `Mapping` (for example a `dict`) of non-empty string keys to JavaScript Object Notation (JSON)-serializable values, or `None`.
    *   `**fields`: Additional JSON-serializable key-value pairs merged on top of `data`.
*   **Merge rule**: Merges top-level keys from `data` and `fields` into `extensions.metadata`. When a key appears in both `data` and `fields`, `fields` wins. Repeated calls merge by top-level key, so a later call replaces an earlier value for the same key and keeps other keys. Values are copied via JSON serialization on registration, so later mutations to caller objects do not change the recorded manifest. An empty call (`pubrun.register_metadata()`, `pubrun.register_metadata({})`, or `pubrun.register_metadata(None)`) is a valid no-op and leaves `extensions` absent from `manifest.json` if nothing else is registered.
*   **Errors**: Argument validation runs before the active-run check, so invalid arguments raise even when no run is active. Raises `TypeError` if `data` is neither `None` nor a `Mapping` or if any top-level key is not a `str`. Raises `ValueError` if any top-level key is empty or whitespace-only, or if any value is not JSON-serializable without `NaN` or `Infinity`. Raises `RuntimeError` if no run is active and `[events].on_inactive_annotate` is `"error"`.
*   **Inactive-run behavior**: When no run is active (including in ghost mode), follows `[events].on_inactive_annotate` (`"ignore"`, `"warn"`, or `"error"`).
*   **Manifest location and safety**: Written to `extensions.metadata` in `manifest.json` when the run finalizes; a run that registers no metadata omits `extensions`. Safe from any thread and across `os.fork()`. `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens in `extensions.metadata` while keeping non-identifying values.
*   **Return value**: `None`.
*   **Example**:
    ```python
    import pubrun

    pubrun.register_metadata({"dataset": "v3", "split": "train"}, lr=0.01)
    pubrun.register_metadata(lr=0.005, batch_size=64)  # replaces lr, keeps dataset and split
    ```

### `pubrun.register_seed(value, name="seed")`

Records a random seed in `manifest.json` under `determinism.registered_seeds`. This function records the supplied value only: it does not call `random.seed()` or seed any library random number generator. Automatic seed detection and seed locking are intentionally excluded so `pubrun` stays an observer that never mutates program state (see [Guiding Principles and Design Decisions](architecture.md#22-guiding-principles-and-design-decisions)).

*   **Arguments**:
    *   `value`: JSON-serializable seed value (must not be `None`, `NaN`, or `Infinity`).
    *   `name`: Non-empty string identifying the generator or subsystem (default `"seed"`). Leading and trailing whitespace is stripped before matching and storage.
*   **Replacement rule**: Appends `{"name": <stripped name>, "value": <value>}` to `determinism.registered_seeds`. Registering the same stripped `name` again replaces its recorded value in place while keeping its position in the list. Values are copied via JSON serialization on registration, so later mutations to caller objects do not change the recorded manifest.
*   **Errors**: Argument validation runs before the active-run check, so invalid arguments raise even when no run is active. Raises `TypeError` if `name` is not a `str`. Raises `ValueError` if `name` is empty or whitespace-only, if `value` is `None`, or if `value` is not JSON-serializable without `NaN` or `Infinity`. Raises `RuntimeError` if no run is active and `[events].on_inactive_annotate` is `"error"`.
*   **Inactive-run behavior**: When no run is active (including in ghost mode), follows `[events].on_inactive_annotate` (`"ignore"`, `"warn"`, or `"error"`).
*   **Manifest location and safety**: Written to `determinism.registered_seeds` in `manifest.json` alongside `determinism.capture_state = {"status": "complete"}`; a run that registers no seeds omits `determinism`. Safe from any thread and across `os.fork()`. `pubrun inspect` counts registered seeds alongside `events.jsonl` seed annotations and suggests `pubrun.register_seed(...)` (or `pubrun.annotate(seed=...)`) when none are recorded. `pubrun bundle` scrubs home paths, usernames, secret-key values, and tokens in `determinism.registered_seeds` while keeping non-identifying values.
*   **Return value**: `None`.
*   **Example**:
    ```python
    import random
    import pubrun

    random.seed(42)
    pubrun.register_seed(42)
    pubrun.register_seed(7, name="numpy")
    ```

---

## 4. Phase Timing

Delimit named timing regions around sections of your code.

### `pubrun.phase(name) → ContextManager`

```python
import pubrun

with pubrun.phase("gradient_descent"):
    model.backward()
    optimizer.step()
```

This emits `phase_start` and `phase_end` events with timing metadata. The `phase_end` payload carries `elapsed_seconds`, the nonnegative duration of the `with` body measured with the monotonic clock, and `duration_clock: "monotonic"`. When phase profiling is enabled (`[capture.profiling].enabled`), the profiler's setup and the writing of its `.prof` file are excluded from `elapsed_seconds`, so the value reflects only your code. If an exception occurs inside the phase, the `phase_end` payload also records the error type (`error`).

```json
{"timestamp_utc": 1780250544.21, "type": "phase_end", "name": "gradient_descent",
 "payload": {"elapsed_seconds": 0.0123, "duration_clock": "monotonic"}}
```

Phase durations are measured inside the tracked workload; they are not subtracted from or added to `timing.workload_seconds`.

Without an active run, `phase()` times nothing and writes no event. Entering the block follows `[events].on_inactive_annotate`: `"ignore"` (default) does nothing, `"warn"` logs a warning, and `"error"` raises `RuntimeError`.

### `pubrun.paused() → ContextManager`

Suspend pubrun's **recording** for a block - useful when a section prints noisy
output or spawns helper processes you don't want in the record:

```python
import pubrun   # capturing stdout, subprocesses, ...

do_work()                    # captured
with pubrun.paused():
    call_something_noisy()   # runs and prints normally, but NOT recorded
resume_work()                # captured again
```

Semantics:

- **Mute, not unpatch.** Output still goes to your terminal and subprocesses
  still run; only *recording* is suspended - the console tee stops writing to
  `stdout.log`/`stderr.log` and the subprocess spy stops recording spawned
  processes for the duration of the block.
- **Thread-local.** Only the calling thread's recording is suspended; other
  threads keep being captured. (There is one `sys.stdout`, so terminal output
  still appears for all threads - only the recording decision is per-thread.)
- **Nestable and exception-safe.** Nested `paused()` blocks compose; recording
  resumes only when the outermost block exits, and always resumes even if the
  block raises (it is a context manager for exactly this reason - there is no
  bare `pause()`/`resume()`).
- **Does NOT pause:** your explicit `annotate()`/`phase()` markers (they still
  fire) or background resource sampling (RAM/CPU are process-wide and still
  counted - the noisy subprocess still used real memory).

Safe in any import mode and even with no active run (a no-op on uninstalled
engines).

---

## 5. Lifecycle Wrappers

### `pubrun.tracked_run(**overrides) → ContextManager`

A context manager that wraps `start()` and `stop()` for you. When the block exits, the run outcome follows the classification rules under [`pubrun.stop()`](#pubrunstop).

The context object exposes pass-through properties (`run_dir`, `run_id`, `config`, `is_active`, and `started_at_utc`) that delegate to `ctx.run_tracker`. Before entering the `with` block, `is_active` returns `False` and the remaining properties return `None`. `ctx.run_tracker` remains available for full `Run` access.

```python
from pubrun.noauto import tracked_run

with tracked_run(label="baseline-lr1e-3", events={"enabled": True}) as ctx:
    print(ctx.run_id, ctx.run_dir)  # pass-through properties on the active Run
    train_model()
```

### `pubrun.audit_run(**overrides) → Decorator`

A decorator that wraps an entire function in a tracked run. The function's return value is preserved.

```python
from pubrun.noauto import audit_run

@audit_run(console={"capture_mode": "standard"})
def entrypoint():
    train_model()
    return results
```

The decorator also works bare without parentheses, using the resolved configuration:

```python
@audit_run
def entrypoint(): ...
```

> [!NOTE]
> Both `tracked_run()` and `audit_run()` accept the same override parameters as `start()`, including flat `[core]` shortcuts such as `label` and `group`. If no overrides are passed, they fall back to environment variables (such as `PUBRUN_LABEL` and `PUBRUN_GROUP`), `.pubrun.toml`, and defaults.

**Timing:** both wrappers follow the same timing rules as `start()` and `stop()`. The tracked workload covers the body of the `with` block or the decorated function call (from the end of startup capture to the moment the block or call exits, including when it raises). Startup and finalization capture are reported separately as `timing.startup_overhead_seconds` and `timing.finalization_overhead_seconds`. When a wrapper is nested inside an already active run, it shares that run and its exit does not end the outer workload.

---

## 6. Semantic Diffing

### `pubrun.diff(run_dir_a, run_dir_b, ignores=None, *, depth="standard", show_same=False) → dict`

Compare two runs programmatically. Returns a dictionary with `added`, `removed`, `modified`, and `same` keys.

*   `run_dir_a`, `run_dir_b`: Paths (`str` or `os.PathLike`, such as `pathlib.Path`) pointing either to a run directory or directly to its `manifest.json` file. Raises `FileNotFoundError` when either path has no `manifest.json`.
*   `ignores`: List of manifest key prefixes or glob patterns to exclude. When `None`, `diff()` reads `[diff].ignore_{depth}` from the resolved configuration (falling back to legacy `[diff].ignore` when `depth="standard"`).
*   `depth`: Comparison depth level: `"basic"`, `"standard"` (default), or `"deep"`. Any other value raises `ValueError`.
*   `show_same`: When `True`, populates the `same` key with identical fields (default `False`).

**Return shape:**

*   `added` and `removed`: Dictionaries mapping each flattened dotted key to its value in the second or first manifest, respectively.
*   `modified`: Dictionary mapping each changed dotted key to a dictionary with `type` (`"standard"`, `"list_diff"`, or `"path_split"`), `old`, and `new`. Entries with `type` `"list_diff"` or `"path_split"` also include `added`, `removed`, and `order_changed`. An entry may also carry an optional `note` key (for example on `timing.elapsed_seconds`; see **Timing comparisons** below).
*   `same`: Dictionary mapping identical flattened dotted keys to their values; populated only when `show_same=True` (otherwise `{}`).

```python
import pubrun

result = pubrun.diff(
    "./runs/pubrun-A",
    "./runs/pubrun-B",
    depth="basic",
    show_same=True,
)
for key, detail in result["modified"].items():
    print(f"Changed: {key}")
```

**Timing comparisons:** `timing` is ignored by default (it differs on every run). When you compare it (pass an `ignores` list that does not exclude `timing`), `diff()` normalizes legacy manifests so the definition change is visible: a manifest that has `timing.elapsed_seconds` but no `duration_clock` or `elapsed_basis` is reported with `timing.duration_clock = "wall_clock"` and `timing.elapsed_basis = "wall_clock_legacy"`. If `timing.elapsed_seconds` differs and the two runs measured it differently, the modified entry carries a `note` such as `"timing definition changed (wall_clock_legacy/wall_clock -> workload/monotonic)"`, because a legacy wall-clock value includes `pubrun`'s capture overhead and a monotonic workload value does not.

```python
result = pubrun.diff("./runs/old-run", "./runs/new-run", ignores=[])
change = result["modified"].get("timing.elapsed_seconds")
if change and "note" in change:
    print(change["note"])
```

---

## 7. Custom Artifacts and Reports

### `pubrun.report(name: str, data: Any)`
Saves a structured custom report directly to the run directory.
*   **Arguments**:
    *   `name`: The base filename (without extension). Must be a non-empty relative path inside the run directory.
    *   `data`: The payload to write. If `data` is a `dict` or `list`, it is serialized as strict RFC 8259 JSON (`{name}.json`, converting `NaN`, `Inf`, and `-Inf` to `null` and stringifying unknown types via `default=str`). Otherwise, it is written as plain text (`{name}.txt`).
*   **Reserved filename protection**: Blank names, path escapes, and case-insensitive collisions with reserved top-level run files (`manifest.json`, `config.resolved.json`, `.pubrun.lock`, `events.jsonl`, `stdout.log`, `stderr.log`, `reconciliation.json`, `methods.md`, `methods.tex`) are rejected with a warning without raising.
*   **Return value**: None.
*   **Example**:
    ```python
    import pubrun
    pubrun.report("eval_metrics", {"accuracy": 0.942, "loss": 0.108})
    ```

### `pubrun.artifact(filename: str, content: Any)`
Writes a raw artifact file (such as CSV data, text, or binary bytes) directly to the active run directory.
*   **Arguments**:
    *   `filename`: The output filename (including extension, e.g., `"data.csv"`). Must be a non-empty relative path inside the run directory.
    *   `content`: The file content. If `content` is `bytes`, it is written using binary mode; otherwise, it is cast to `str` and written as UTF-8 text.
*   **Reserved filename protection**: Blank names, path escapes, and case-insensitive collisions with reserved top-level run files (`manifest.json`, `config.resolved.json`, `.pubrun.lock`, `events.jsonl`, `stdout.log`, `stderr.log`, `reconciliation.json`, `methods.md`, `methods.tex`) are rejected with a warning without raising.
*   **Return value**: None.
*   **Example**:
    ```python
    import pubrun
    pubrun.artifact("predictions.csv", "id,pred\n1,0.94\n2,0.12")
    ```

---

## 8. Provenance-Tracked I/O

These APIs are drop-in replacements for standard Python I/O functions that automatically track file and subprocess provenance in the run manifest.

### `pubrun.open(file, mode="r", **kwargs)`

Drop-in replacement for `builtins.open()`. When a run is active, records provenance for the
opened file in the manifest's `data_files` section. **pubrun never patches the global
`open()`** - only files you route through `pubrun.open()` are recorded.

The detail recorded is controlled by `[capture.file_io].level` (progressive; each includes
the ones before it):

| Level | Records | Cost |
|---|---|---|
| `none` | nothing (behaves exactly like `builtins.open`) | - |
| `name` | the path as given | trivial |
| `stat` **(default)** | + size, mtime, ctime (via `fstat` on the open fd) and the absolute path | ~free, incl. on NFS |
| `realpath` | + the symlink-resolved canonical path | higher - walks every path component; **noticeably costlier on NFS/Lustre** |
| `sample_hash` | + deterministic 3x1 MiB sampled digest (`sampled_3x1mib_v1`, stored in `digest` with `sha256 = null`) for regular files and bounded `mtime`-free directory fingerprint (`dir_fingerprint_v1`) for registered directories | bounded - reads at most 3 MiB per regular file |
| `hash` | + full-file digest of file contents (default `sha256`) and bounded `mtime`-free directory fingerprint (`dir_fingerprint_v1`) for registered directories | highest - reads every byte of regular files |

```python
import pubrun

with pubrun.open("data/input.csv", "r") as f:   # recorded at the configured level
    df = process(f.read())

with pubrun.open("results/output.json", "w") as f:
    f.write(json.dumps(results))
```

> **Changed in 1.4.0:** the default level is now `stat` (metadata only). Previously
> `pubrun.open()` always computed a SHA-256 hash. To restore full-file content hashing, set
> `[capture.file_io].level = "hash"` (or `capture={"file_io": {"level": "hash"}}` at
> `pubrun.start(...)`). Use `level = "sample_hash"` for bounded sampled digests and
> directory fingerprints (`sha256` stays `null` and the digest is stored in `digest`). At
> `level = "hash"`, files larger than `[capture.file_io].max_hash_bytes` (`0` = no cap) or
> exceeding full-file `max_total_hash_bytes` are skipped as `over_budget` by default
> (`on_over_budget = "skip"`), or downgrade to `sampled_3x1mib_v1` when
> `on_over_budget = "sample_hash"` is configured and the bounded sample fits within the
> run-wide byte and time caps.

#### How `pubrun.open()` hashes: streaming, fallback, and `sampled_3x1mib_v1`

At `level = "hash"`, `pubrun.open()` tries to compute the digest from the bytes your code
already reads, so hashing costs no extra I/O:

- **Streaming (single pass).** A binary read (`"rb"`) of a regular file that reads
  sequentially from the start to the end, or a binary write/exclusive create (`"wb"`,
  `"xb"`), is hashed as the bytes pass through. The record has
  `observation_time = "during_stream"` and `hash_stats.extra_read_bytes = 0`.
- **Fallback (re-read at close).** Text mode, a partial read, any `seek()` or
  `truncate()`, access to the underlying `.raw`/`.buffer`, or append and `+` modes make
  the streamed bytes unusable as a whole-file digest. pubrun then re-reads the file from
  disk after close and records `observation_time = "at_close"`, with
  `hash_stats.extra_read_bytes` equal to the bytes it re-read.

Either way, a full-file digest describes the on-disk bytes, never a guess from a partial stream. When flushing or closing an output (`"output"` or `"input_output"`) fails, the record has `hash_status = "failed"`, `evidence_strength = "unavailable"`, `observation_time = "at_close"`, and `digest = null`, and any `close()` error still reaches the caller.

At `level = "sample_hash"` (or at `level = "hash"` when `on_over_budget = "sample_hash"`
downgrades an over-budget regular file that still fits within run-wide
`max_total_hash_bytes` and `max_total_hash_seconds`), pubrun computes a deterministic
`sampled_3x1mib_v1` digest after verifying file identity:

- Files up to 3 mebibytes (MiB) are read in a single window covering the full file (`[(0, size_bytes)]`).
- Files larger than 3 MiB are read in three non-overlapping 1 MiB windows at the head, middle, and tail (at most 3 MiB read per file).
- The digest uses domain-separated SHA-256 framing over the file size and each window's offset, length, and bytes.
- Records carry `hash_status = "sampled"`, `evidence_strength = "sampled_content"`, `digest = {"algorithm": "sampled_3x1mib_v1", "value": "..."}`, and `sha256 = null` (sampled digests never populate the full-file `sha256` field).

#### File-change detection and race limits

pubrun compares the open-fd `fstat` identity (device, inode, size, mtime) taken at open
with the one taken just before close. If a file read through `pubrun.open()` changed in
between, the record has `change_detected = true`, `change_details`, and, at `sample_hash`
or `hash`, `hash_status = "file_changed"` with `evidence_strength = "changed_unverified"`
and no digest. A fallback or sampled hash also re-checks identity around the read. These
checks narrow but cannot close every race: a writer that restores size and mtime exactly,
a change on a filesystem with coarse timestamps, or a change after pubrun's last
observation is not detectable. Treat `verified_content` as "these were the bytes at
observation time".

### `pubrun.register_file(path, role="input", *, label=None, digest=None, digest_algorithm="sha256", level=None, verify_digest=False, defer=False, metadata=None)`

Records provenance for a file or directory dataset that your code, or a library you cannot
modify (pandas, PyArrow, NumPy, Zarr, a C extension), reads or writes itself. It does
**not** wrap or patch any reader or writer and does not patch `builtins.open`. The record
goes into `data_files.inputs`, `data_files.outputs`, or `data_files.mixed` by `role`.

*   **Arguments**:
    *   `path`: local file or directory path (`str` or `os.PathLike`). Remote object-store
        URIs (for example `s3://...`) are recorded as `entry_type = "unsupported_remote_uri"`
        without network access.
    *   `role`: `"input"`, `"output"`, or `"input_output"`.
    *   `label`: optional logical name (for example `"training_data"`).
    *   `digest` / `digest_algorithm`: a digest you already know. Without
        `verify_digest`, it is recorded as **asserted** evidence
        (`hash_status = "asserted"`, `evidence_source = "asserted"`, `sha256 = null`):
        pubrun did not read the bytes.
    *   `verify_digest`: if `True`, pubrun computes the on-disk digest and compares it with
        `digest`. For full-file algorithms (`sha256`, `sha512`, `sha1`, `md5`), a match
        gives `hash_status = "completed"`, `evidence_strength = "verified_content"`, and
        `caller_digest.verified = true`. For `digest_algorithm = "sampled_3x1mib_v1"` (on a
        regular file) or `digest_algorithm = "dir_fingerprint_v1"` (on a directory, when
        directory fingerprinting is enabled), a match gives `hash_status = "sampled"`,
        `sha256 = null`, and `caller_digest.verified = true`; `evidence_strength` is
        `"sampled_content"` when file content was sampled (or for an empty directory) and
        `"metadata_only"` when a directory has regular files but none was sampled. This
        works at any `[capture.file_io].level`, including default `stat`. A mismatch gives
        `hash_status = "failed"`,
        `hash_status_detail = "caller_digest_mismatch"`, and
        `caller_digest.verified = false`.
    *   `level`: per-call override of `[capture.file_io].level`.
    *   `defer`: for outputs (including deferred output directories), record a `pending`
        entry now and inspect the path later (on a post-creation registration or at run
        finalization).
    *   `metadata`: optional JSON-serializable dict stored on the record.
*   **Return value**: the recorded provenance dict, or `None` when the effective level is
    `"none"` or when no run is active under `"ignore"` or `"warn"`. A call without an active
    run follows `[events].on_inactive_annotate`, so `"warn"` logs a warning before returning
    `None` and `"error"` raises `RuntimeError` instead of returning `None`. Invalid arguments
    raise `ValueError`/`TypeError` even without an active run.

Registering an output file or directory that does not exist yet is allowed and records
`registered_before_creation = true` with `hash_status = "pending"`; the entry is completed
automatically when the run finalizes (`observation_time = "at_finalization"`).

#### Registering directory datasets (`dir_fingerprint_v1`)

`pubrun.register_input()`, `pubrun.register_output()` (including deferred outputs created
later in the run), and `pubrun.register_file()` accept directory paths such as
Hive-partitioned Parquet tables (`hive_parquet`), Parquet directories (`parquet`), Zarr v2
and v3 stores (`zarr`), Apache Arrow IPC/Feather directories (`arrow`), and general
directories (`directory`). At `level = "sample_hash"` or `level = "hash"` (when
`[capture.file_io].directory_fingerprint = true` and `dir_max_entries > 0`), pubrun
computes a bounded `dir_fingerprint_v1` digest and attaches a `directory_fingerprint`
summary to the record (with `hash_status = "sampled"` and `sha256 = null`).
`evidence_strength` is `"sampled_content"` when file content was sampled (or for an empty
directory) and `"metadata_only"` when the directory has regular files but none was
sampled. If a walked subdirectory or sampled file changes into a symlink during
fingerprinting, the record reports `hash_status = "file_changed"` with
`evidence_strength = "changed_unverified"` and `digest = null`.

`dir_fingerprint_v1` hashes canonical relative paths, entry types, file sizes, symlink
targets (without following symlinks), and bounded `sampled_3x1mib_v1` digests of selected
files. It intentionally excludes `mtime_ns`, inode, device, permissions, ownership, and
absolute root paths so identical dataset copies match across machines and mount points.

### `pubrun.register_input(path, *, label=None, digest=None, ...)` / `pubrun.register_output(path, *, label=None, digest=None, ..., defer=False)`

Convenience wrappers for `register_file(path, role="input")` and
`register_file(path, role="output")` with the same keyword arguments
(`register_input` has no `defer`).

```python
import pubrun
import pandas as pd

pubrun.register_input("data/raw.parquet", label="raw", level="hash")    # verified
pubrun.register_input("data/ref.csv", digest=known_sha256)              # asserted
pubrun.register_output("results/summary.csv", label="summary", level="hash")  # before creation
df = pd.read_parquet("data/raw.parquet")
df.describe().to_csv("results/summary.csv")   # hashed when the run finalizes
```

A runnable, dependency-free version is `examples/12_external_file_provenance.py`.

#### Which file API to use

| You want to | Use |
|---|---|
| Write a file **into the run directory** (it becomes part of the run record) | `pubrun.artifact()` |
| Read or write an external file **through your own code**, with provenance | `pubrun.open()` |
| Record an external file that **a library reads or writes** | `pubrun.register_input()` / `register_output()` / `register_file()` |

### `pubrun.print(*args, **kwargs)`

Drop-in replacement for `builtins.print()`. Calls the real `print()` AND appends the output to `stdout.log` in the run directory, **independently of console-stream wrapping**. It only needs an active run.

This is the recommended way to capture output when the console tee is NOT active - any mode with `capture_mode = "off"` (the default), or the `noconsole`/`nopatch`/`minimal` modes. It records output without monkeypatching `sys.stdout`/`sys.stderr`, and is available via every import mode alias.

```python
import pubrun.noconsole as pubrun   # streams are not wrapped

pubrun.print("Epoch 1 complete", flush=True)  # still recorded to stdout.log
```

### `pubrun.subprocess.run(*args, **kwargs)` / `pubrun.subprocess.Popen(...)`

Explicit subprocess tracking wrappers. Records argv, timing, and exit code without relying on the global subprocess spy (useful in `nopatch` mode).

```python
import pubrun
result = pubrun.subprocess.run(["python", "preprocess.py", "--input", "data.csv"])
```

**Timing and status:** each wrapper appends one record to `subprocesses` with UTC `started_at_utc` / `ended_at_utc` for chronology and `elapsed_seconds` measured with the monotonic clock (`duration_clock: "monotonic"`). For `run()`, the duration covers the whole call. For `Popen`, it runs from construction until the first `wait()`, `communicate()`, or `poll()` that sees the process finished, and the record includes `pid`. `capture_state.status` is `"complete"` for exit code 0 and `"failed"` otherwise. If the launch itself raises (for example, the executable is missing), the wrapper records `exit_code` (if any), a redacted `error`, and `capture_state = {"status": "failed", "detail": ...}`, then re-raises the original exception unchanged. Records are kept only while a run is active.

### `pubrun.popen(cmd, mode="r", bufsize=-1)`

Drop-in replacement for `os.popen()` with provenance tracking. The record is written when the returned pipe is closed: `elapsed_seconds` (monotonic) covers launch to `close()`, `exit_code` is decoded from the close status, and `capture_state.status` is `"complete"` for exit code 0 and `"failed"` otherwise. A failed launch is recorded the same way as for `pubrun.subprocess.run()` before the exception is re-raised.

### Third-Party Hook Ownership Rules

When global hooks are permitted by the active import mode and enabled in configuration, `pubrun` enforces strict ownership rules so third-party wrappers installed before or after `pubrun.start()` are preserved:

| Global Hook | Install Behavior | Teardown / Rollback Behavior |
|---|---|---|
| `sys.stdout` and `sys.stderr` (`ConsoleInterceptor`) | Snapshots live streams at `start()` and wraps them in `TqdmSafeTee`. Rolls back streams and opened log files if setup fails. | Restores each stream only when `sys.stdout` or `sys.stderr` is still `pubrun`'s tee. If a third-party wrapper sits outside `pubrun`, leaves that wrapper intact and detaches `log_file = None` so `pubrun`'s tee becomes a passive passthrough. |
| `faulthandler` (`ConsoleInterceptor`) | Checks `faulthandler.is_enabled()` before touching it; enables `faulthandler` on `stderr.log` only when previously disabled. | Calls `faulthandler.disable()` (before closing `stderr.log`) only when `pubrun` enabled it. A pre-existing user or test-runner `faulthandler` remains enabled. |
| OS signal handlers (`SignalExitCapture`) | Records each installed shim and chains to the prior handler. Rolls back registered shims on unexpected install errors. | Restores each signal only when `signal.getsignal(signum)` is still `pubrun`'s shim. Deactivated shims left under a later third-party handler pass signals through passively without recording or calling `_finalize_active_run()`. |
| `sys.excepthook` (`SignalExitCapture`) | Captures the prior `sys.excepthook` in a local closure and redacts sensitive values in captured exception messages. | Restores `sys.excepthook` only when it is still `pubrun`'s wrapper. If a third-party hook wraps `pubrun`, `pubrun`'s deactivated wrapper forwards passively to the closure-captured prior hook. |
| `sys.exit` (`SignalExitCapture`) | Wraps the current `sys.exit` and chains to it. Records the exit code and `SystemExit` only on the main thread; recording never changes how the process exits. | Restores the previous `sys.exit` only when `sys.exit` is still `pubrun`'s wrapper. |
| `subprocess.Popen.__init__`, `subprocess.Popen.wait`, `subprocess.Popen.poll`, `subprocess.Popen.__del__`, and `os.system` (`SubprocessSpy`) | Snapshots live targets at `install()`, chains to pre-existing wrappers, tags spawned processes with install-generation state, and rolls back already-patched targets if a later patch fails. | Verifies caller ownership token when set, marks the generation inactive first, and restores each target independently only when it still matches `pubrun`'s installed wrapper. Any wrapper left beneath a later third-party wrapper passes calls through passively without recording. |

---

## 9. Post-hoc Reproducibility Diagnostics

These helpers back `pubrun inspect`, `pubrun rerun --preflight`, `pubrun show`, and the TUI.
They read a finished run's manifest; they do not track anything. They live in the
`pubrun.report` subpackage, which `import pubrun` never loads, so using them adds nothing to
your tracked script's startup. Import them explicitly:

```python
import json
from pubrun.report.utils import hydrate_manifest_with_report
from pubrun.report.checks import assess_run, should_fail_strict

path = "runs/pubrun-XYZ/manifest.json"
with open(path, encoding="utf-8") as fh:
    manifest = json.load(fh)

hydrated, warnings, hydration = hydrate_manifest_with_report(path, manifest)
assessment = assess_run(hydrated, manifest_path=path, hydration_report=hydration, preflight=True)
print(assessment["summary"])
print(assessment["next_action"])
if should_fail_strict(assessment, fail_on="mismatch"):
    raise SystemExit(1)
```

### `pubrun.report.utils.hydrate_manifest_with_report(manifest_path, manifest) → (hydrated, warnings, report)`

Fills sections the child did not capture from the parent snapshot named in `meta_ref`, as
described in [Manifest: Meta Snapshot](manifest.md#meta-snapshot). It returns a new dict and
does not modify `manifest` or any file. `warnings` is a list of human-readable strings.
`report` is a `HydrationReport` whose attributes and `to_dict()` keys are `meta_ref`,
`resolved_path`, `status` (`none`, `hydrated`, `missing`, `blocked_by_policy`,
`invalid_extension`, `invalid_json`, `invalid_type`, or `failed`), `inherited_sections`,
`direct_sections`, `parent_started_at_utc`, `child_started_at_utc`, `age_seconds`,
`script_modified_after_parent`, `identity_mismatches`, and `warnings`.

### `pubrun.report.checks.assess_run(manifest, *, manifest_path=None, hydration_report=None, current_hostname=None, preflight=False, cwd=None, check_hashes=True, ...) → dict`

Returns the ten-key assessment documented for
[`pubrun inspect --json`](cli.md#inspect-post-hoc-run-diagnosis): seven evidence categories,
findings with evidence statuses, prioritized next actions, the parent snapshot report, and the
non-guarantee `disclaimer`. Pass the `hydration_report` from `hydrate_manifest_with_report` so
inherited sections are classified as `inherited`. Pass `current_hostname` to enable the
different-host finding. Additional keyword arguments are `stale_parent_seconds=86400.0` (age
threshold in seconds before a hydrated parent snapshot emits a staleness finding, or `None` to
disable the check), `max_hash_bytes=104857600` (100 mebibytes (MiB), per-file byte limit for
full-file preflight digest checks), and `git_timeout=5.0` (timeout in seconds for local `git`
preflight queries).

With `preflight=True`, it also compares recorded evidence with the current machine. That
comparison is read-only and offline: it reads files (for full-file digests, inputs up to
100 MiB by default; `sampled_3x1mib_v1` inputs are verified regardless of `max_hash_bytes`
because each check reads at most 3 MiB, and `dir_fingerprint_v1` directories are verified
locally using their recorded `directory_fingerprint.bounds`) and runs local `git` queries
relative to `cwd`, but it never runs the recorded command, installs or fetches anything, or
changes files, environment variables, or random seeds. `check_hashes=False` skips file and
directory digests. The function never raises on malformed input; it reports what it could
not evaluate.

`assess_run()` itself reports the six `file_provenance_*` finding codes
(`file_provenance_changed`, `file_provenance_hash_failed`, `file_provenance_sampled_only`,
`file_provenance_over_budget`, `file_provenance_asserted_only`, and
`file_provenance_unverified_paths`) in the `inputs_outputs` category. `pubrun inspect --json`
calls the same assessment function, so both return the same findings for the same inputs.

### `pubrun.report.checks.should_fail_strict(assessment, *, fail_on="warn") → bool`

Applies the `--strict` / `--fail-on` thresholds (`"warn"`, `"mismatch"`, or `"unknown"`, as
described in [CLI: inspect](cli.md#inspect-post-hoc-run-diagnosis)) to an assessment. Any
other `fail_on` value raises `ValueError`.

> A clean assessment is not a guarantee: recorded provenance and an absence of findings support
> reproduction analysis, but they do not guarantee equivalent scientific or bitwise results.

---

## API Summary

| Function | Purpose | Safe without active run? |
|---|---|---|
| `start(**overrides)` | Begin tracking | N/A (creates run) |
| `stop()` | Finalize active run | Yes (silent no-op) |
| `get_current_run()` | Access active `Run` instance | Yes (returns `None`) |
| `annotate(msg, **kw)` | Inject custom events | Yes (configurable) |
| `phase(name)` | Time a named code region | Yes (configurable) |
| `paused()` | Suspend recording in the calling thread | Yes (no-op) |
| `report(name, data)` | Save structured custom report | Yes (configurable) |
| `artifact(filename, content)` | Save a file inside the run directory | Yes (configurable) |
| `print(*args, **kw)` | Print + log to stdout.log | Yes (falls back to print) |
| `open(file, mode, **kw)` | File I/O with provenance | Yes (falls back to open) |
| `register_file(path, role, ...)` | Record an external file read or written elsewhere | Yes (configurable; returns `None`) |
| `register_input(path, ...)` | `register_file` with `role="input"` | Yes (configurable; returns `None`) |
| `register_output(path, ...)` | `register_file` with `role="output"` | Yes (configurable; returns `None`) |
| `register_metadata(data=None, **fields)` | Record structured run-level metadata in `manifest.json` (`extensions.metadata`) | Yes (configurable) |
| `register_seed(value, name="seed")` | Record a random seed in `manifest.json` (`determinism.registered_seeds`) | Yes (configurable) |
| `subprocess.run(...)` / `subprocess.Popen(...)` | Tracked subprocess execution | Yes (falls back to subprocess) |
| `popen(cmd)` | Tracked os.popen replacement | Yes (falls back to popen) |
| `tracked_run(**kw)` | Context manager lifecycle | N/A (creates run) |
| `audit_run(**kw)` | Decorator lifecycle | N/A (creates run) |
| `diff(a, b, ignores, *, depth, show_same)` | Compare two runs | N/A (reads files) |
| `__version__` | Installed package version string | N/A (attribute) |
| `__commit__` | Commit SHA of the running build, read from packaged build metadata or live `HEAD` of a verified `pubrun` source checkout, or `None` when unknown (resolved on first access) | N/A (attribute) |
| `report.checks.assess_run(manifest, ...)` | Post-hoc reproducibility assessment (optional offline preflight) | N/A (reads a manifest) |
| `report.checks.should_fail_strict(a, *, fail_on="warn")` | Apply `--strict` / `--fail-on` thresholds | N/A (pure function) |
| `report.utils.hydrate_manifest_with_report(path, m)` | In-memory `meta_ref` parent hydration with a report | N/A (reads files) |

---

## Threading Model

`pubrun` is designed for single-threaded lifecycle control with safe multi-threaded data capture.

| Function | Thread safety |
|---|---|
| `start()` | **Main thread only.** Creates the run and installs signal handlers (which require the main thread). |
| `stop()` | **Main thread only.** Finalizes engines and writes artifacts. |
| `annotate()` | Safe from any thread. |
| `phase()` | Safe from any thread. |
| `paused()` | Safe from any thread; suspends recording only in the calling thread. |
| `report()` | Safe from any thread. |
| `artifact()` | Safe from any thread. |
| `register_metadata()` | Safe from any thread. |
| `register_seed()` | Safe from any thread. |
| `get_current_run()` | Safe from any thread (read-only). |
| `tracked_run` / `audit_run` | Should wrap main-thread code. |

Signal capture (`SIGINT`, `SIGTERM`, etc.) requires main-thread installation. If `start()` is called from a non-main thread, signal handlers cannot be registered and a warning is emitted. All other capture engines (subprocess spy, console tee, resource watcher, event stream) function normally regardless of which thread calls `start()`.

Internal state mutations (`ref_count`) are protected by a lock to prevent corruption from accidental concurrent `start()`/`stop()` calls.

---

[README](../README.md) | [Architecture](architecture.md) | [Functional Spec](functional_spec.md) | [API](api.md) | [CLI](cli.md) | [Configuration](configuration.md) | [Manifest](manifest.md) | [Performance](performance.md) | [Research Use](research-use.md) | [HPC](hpc.md) | [Changelog](../CHANGELOG.md)
