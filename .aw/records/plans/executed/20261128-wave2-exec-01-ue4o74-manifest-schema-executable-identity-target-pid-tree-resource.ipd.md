# IPD: Manifest schema executable identity, target-PID tree resource watcher, and PUBRUN_PARENT_RUN_ID guard

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `knwww5` requires a `pubrun exec` wrapper for arbitrary non-Python executables that records a schema-valid manifest with executable identity, monitors process-tree Resident Set Size (RSS) and Central Processing Unit (CPU) usage of the wrapped command, and prevents double-tracking via `PUBRUN_PARENT_RUN_ID`. Today, `schemas/manifest.schema.json` has `additionalProperties: false` on `$defs.invocation` without an `executable` identity object or `"exec"` entrypoint type, `src/pubrun/capture/resources.py::ResourceWatcher` hardcodes `os.getpid()` (measuring the Python wrapper instead of the target executable tree), and `src/pubrun/core.py::_execute_boot_sequence` auto-starts a duplicate run even when `PUBRUN_PARENT_RUN_ID` is present in the environment.
- Scope: Extend `schemas/manifest.schema.json` with `"exec"` entrypoint type and `$defs.executable_identity`; parameterize `src/pubrun/capture/resources.py` and `src/pubrun/capture/system_metrics.py` for an optional target `root_pid` (with `rusage` peak floor for short-lived commands); implement the `PUBRUN_PARENT_RUN_ID` double-tracking guard in `src/pubrun/core.py` and `run.parent_run_id` recording in `src/pubrun/tracker.py`; and add unit and schema tests in `tests/test_manifest_schema.py` and `tests/test_exec_foundation.py`.
- Scope-Paths: schemas/manifest.schema.json, src/pubrun/capture/resources.py, src/pubrun/capture/system_metrics.py, src/pubrun/core.py, src/pubrun/tracker.py, tests/test_manifest_schema.py, tests/test_exec_foundation.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Short-Description: Extend manifest schema for exec identity, add target-PID tree RSS/CPU polling to ResourceWatcher, and add PUBRUN_PARENT_RUN_ID double-tracking guard
- Work-Kind: feature
- Priority: high
- From-Backlog: knwww5
- Set: wave2-exec
- Order: 1
- Highest E allocated: 05
- Author: Antigravity
- Id: ue4o74

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: ue4o74 verified (set wave2-exec, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 reviewed (/plan-review): Round 1 complex review applied 7 low-risk revisions (zero-argument monkeypatch and Win32 _WIN_RSS_API compatibility, post-stop record_rusage_floor and capture_state invariants, container sub-property schema types, PID validation and platform CPU/fallback fixes, Ghost Mode parent_run_id and lock-file test coverage, broadened regression validation commands, and technical-writing/IPD-C802 polish); Verdict: APPROVE WITH REVISIONS APPLIED; Readiness: go-pending-approval.
- 2026-11-28 to-review (aw set): Authored review-ready child plan for Set wave2-exec from backlog item knwww5
- 2026-11-28 draft (Antigravity): created.

## Goal

Establish the schema contract, target Process Identifier (PID) process-tree resource monitoring, and `PUBRUN_PARENT_RUN_ID` double-tracking guard that both the `pubrun.exec_wrapper` runner (`0838pf`) and downstream manifest readers (`hnzvdb`) depend on.

### Component relationships

The diagram below maps the three foundational contracts created by this plan (`schemas/manifest.schema.json`, target-PID `ResourceWatcher` with `system_metrics.get_proc_io`, and the `_execute_boot_sequence` guard paired with `Run` parent-run tracking).

```mermaid
erDiagram
    MANIFEST_SCHEMA ||--o| EXECUTABLE_IDENTITY : "validates optional invocation.executable"
    MANIFEST_SCHEMA ||--o| RUN_SECTION : "validates existing run.parent_run_id"
    RESOURCE_WATCHER ||--|| TARGET_PROCESS_TREE : "polls root_pid and descendant RSS/CPU"
    RESOURCE_WATCHER ||--o| SYSTEM_METRICS : "reads /proc/<root_pid>/io"
    BOOT_SEQUENCE ||--|| PARENT_RUN_GUARD : "suppresses auto-start on PUBRUN_PARENT_RUN_ID"
    RUN_TRACKER ||--o| RUN_SECTION : "records parent_run_id in manifest and lock file"
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Manifest schema extension for executable identity

- [x] E-01 Extend `schemas/manifest.schema.json` to support `pubrun exec` manifests without breaking any existing manifest:
  - Add `"exec"` to `$defs.invocation.properties.entrypoint_type.enum` alongside `"script"`, `"module"`, `"interactive"`, `"notebook"`, `"packaged_binary"`, `"unknown"`, and `null`.
  - Add `$defs.executable_identity` (`type: "object"`, `additionalProperties: false`, `required: ["capture_state"]`) with properties:
    - `invoked`: `["string", "null"]` (redacted `argv[0]` token as passed to `pubrun exec`).
    - `path`: `["string", "null"]` (resolved executable path from `PATH` lookup or filesystem path).
    - `real_path`: `["string", "null"]` (symlink-resolved canonical path).
    - `basename`: `["string", "null"]` (executable filename).
    - `size_bytes`: `["integer", "null"]`, `minimum: 0`.
    - `mtime`: `["number", "null"]`.
    - `ctime`: `["number", "null"]`.
    - `sha256`: `["string", "null"]` (lowercase hexadecimal Secure Hash Algorithm 256-bit (SHA-256) digest when computed).
    - `sha256_skipped`: `["string", "null"]` (reason hashing was skipped, such as exceeding the size cap).
    - `format`: `["string", "null"]`, `enum: ["elf", "mach-o", "pe", "script", "unknown", null]`.
    - `shebang`: `["string", "null"]` (redacted first-line `#!` interpreter directive for scripts).
    - `version`: `["string", "null"]` (bounded first line from allowlisted read-only version probe).
    - `container`: `anyOf` of `{"type": "null"}` or `{"type": "object", "additionalProperties": false, "properties": {...}}` with explicit sub-property schemas:
      - `runtime`: `["string", "null"]`
      - `subcommand`: `["string", "null"]`
      - `image`: `["string", "null"]`
      - `image_path`: `["string", "null"]`
      - `image_size_bytes`: `["integer", "null"]`, `minimum: 0`
      - `image_mtime`: `["number", "null"]`
      - `image_sha256`: `["string", "null"]`
      - `image_sha256_skipped`: `["string", "null"]`
    - `capture_state`: `$ref: "#/$defs/capture_state"`.
  - Add optional property `"executable": {"$ref": "#/$defs/executable_identity"}` to `$defs.invocation.properties` (never required, so all existing Python manifests stay valid).
  - Verify `schemas/manifest.schema.json` remains valid Draft 2020-12 JavaScript Object Notation (JSON) Schema.
  - Depends on: none
  - Expected outcome: `schemas/manifest.schema.json` validates existing manifests and `exec` manifests carrying `invocation.executable`, `run.parent_run_id`, and suppressed `python`/`packages` sections.
  - Execution state: performed

### Task group 2: Target-PID process and tree resource monitoring

- [x] E-02 Parameterize `src/pubrun/capture/system_metrics.py` and `src/pubrun/capture/resources.py` to support monitoring a target `root_pid` and its descendant process tree:
  - In `src/pubrun/capture/system_metrics.py::get_proc_io`: add optional keyword parameter `pid: Optional[int] = None`; when `pid is not None`, reject `bool`, non-`int`, or `pid <= 0` by returning `None`, and when `path == "/proc/self/io"`, read `f"/proc/{pid}/io"` (logging the resolved path on debug failure), preserving exact default behavior for callers passing no `pid` or an explicit `path`.
  - In `src/pubrun/capture/resources.py`:
    - Add optional `pid: Optional[int] = None` (defaulting to `os.getpid()`) to `_get_rss_linux`, `_get_tree_rss_linux`, `_get_tree_cpu_jiffies_linux`, `_get_rss_darwin`, `_get_tree_rss_darwin`, and `_get_rss_windows`. When a non-`None` `pid` is provided, validate `isinstance(pid, int) and not isinstance(pid, bool) and pid > 0` (and `pid <= 0xFFFFFFFF` on Windows), degrading cleanly (`-1` for RSS/jiffies helpers, `0` for tree RSS, `0.0` for CPU%) without spawning subprocesses or calling `OpenProcess`.
    - On Linux, read `/proc/{target_pid}/statm` in `_get_rss_linux`, start tree walks from `target_pid` in `_get_tree_rss_linux` and `_get_tree_cpu_jiffies_linux`, and add `_get_process_cpu_jiffies_linux(pid: int) -> int` reading fields `utime` (`fields[11]`) and `stime` (`fields[12]`) after `data.rfind(")")` in `/proc/{pid}/stat` (matching `_get_tree_cpu_jiffies_linux` so `comm` values containing spaces or parentheses parse safely, returning `-1` on unreadable or malformed data).
    - On macOS (`darwin`), pass `str(target_pid)` to `ps -o rss= -p` in `_get_rss_darwin`, start the `ps -eo pid,ppid,rss` tree walk from `target_pid` in `_get_tree_rss_darwin` (passing `pid=pid` when `pid is not None` to its `_get_rss_darwin` error fallback so failures never fall back to wrapper RSS), and add `_get_cpu_percent_darwin(pid: int) -> float` reading `ps -o %cpu= -p <pid>` under `_disable_spy_if_loaded()` with `timeout=_poll_timeout` (clamped to `[0.0, 100.0 * (os.cpu_count() or 1)]`, returning `0.0` on error).
    - On Windows (`win32`), keep `_get_win32_rss_api()` unchanged for the self-PID path (`pid is None or pid == os.getpid()`) so existing `ctypes.windll`/`ctypes.WinDLL` test doubles without `OpenProcess`/`CloseHandle` in `tests/test_platform_capture_seams.py` and `tests/test_runtime_safety.py` remain unaffected. For a foreign `pid` (`pid is not None and pid != os.getpid()`), query via `OpenProcess` (`PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_VM_READ`, falling back to `PROCESS_QUERY_LIMITED_INFORMATION`) + `GetProcessMemoryInfo` (closing the handle in a `finally` block), falling back to `wmic process where processid=<pid> get WorkingSetSize` under `_disable_spy_if_loaded()` and `timeout=_poll_timeout`, degrading cleanly to `-1` on permission or exit errors.
    - Add optional `root_pid: Optional[int] = None` to `ResourceWatcher.__init__` (storing `self._root_pid: Optional[int] = None` when omitted, and logging a warning + falling back to `None` on invalid `bool`/non-`int`/`<= 0` values).
      - **Zero-argument monkeypatch compatibility:** when `self._root_pid is None`, invoke `_get_rss_*()`, `_get_tree_*()`, and `_sm.get_proc_io()` with **zero arguments** (preserving existing zero-arg lambda monkeypatches in `tests/test_resources.py`, `tests/test_capture.py`, `tests/test_env_capture.py`, and `tests/test_platform_capture_seams.py`). Only pass `pid=self._root_pid` when `self._root_pid is not None`.
      - In `_poll_cpu()`, when `self._root_pid is not None and self._root_pid != os.getpid()`: on Linux compute CPU% from `_get_process_cpu_jiffies_linux(self._root_pid)` deltas over `time.perf_counter()` using dedicated `_last_proc_jiffies` / `_last_proc_clock` state (clamped to `[0.0, 100.0 * (os.cpu_count() or 1)]`, rounded to 1 decimal place); on macOS call `_get_cpu_percent_darwin(self._root_pid)`; on Windows return `0.0` (never falling through to wrapper `os.times()`).
      - Add `record_rusage_floor(self, *, max_rss_bytes: Optional[int] = None) -> None` validating positive non-`bool` `int` under `finalization_lock(self._lock, 0.25)` so a caller holding Portable Operating System Interface (POSIX) `os.wait4` `ru_maxrss` can raise `peak_rss_bytes` (and `peak_tree_rss_bytes` when `self._scope == "tree"`) and mark `self._rusage_floor_recorded = True` whether called before or after `stop()`.
      - In `to_manifest_dict()`, when `self._root_pid is not None` and (`self._successful_samples > 0` or `self._rusage_floor_recorded`), ensure unreadable polls caused by the target child exiting never overwrite recorded peaks and never flip `capture_state` to `"failed"` (at worst `"partial"` if `_aborted_due_to_failures`, or `"complete"` otherwise).
  - Preserve 100% backward compatibility for all existing callers and test monkeypatches when `root_pid` is omitted.
  - Depends on: none
  - Expected outcome: `ResourceWatcher(..., root_pid=child.pid, scope="tree")` accurately measures a child executable and its descendants' RSS, tree RSS, CPU%, tree CPU%, and `/proc/<child_pid>/io` without including the Python wrapper's own memory footprint, `record_rusage_floor` captures short-lived child peak RSS even after `stop()`, and all existing zero-arg monkeypatch tests stay green.
  - Execution state: performed

### Task group 3: `PUBRUN_PARENT_RUN_ID` double-tracking guard and `parent_run_id` linkage

- [x] E-03 Implement the `PUBRUN_PARENT_RUN_ID` double-tracking guard in `src/pubrun/core.py` and `parent_run_id` linkage in `src/pubrun/tracker.py`:
  - In `src/pubrun/core.py`:
    - Add `_has_parent_run_guard() -> bool` that returns `True` when `os.environ.get("PUBRUN_PARENT_RUN_ID", "").strip()` is non-empty and `os.environ.get("PUBRUN_ALLOW_NESTED", "").strip().lower()` is not in `{"1", "true", "yes", "on"}`.
    - In `_execute_boot_sequence`, inside `if _should_auto and not get_current_run():` before calling `start()`, check `_has_parent_run_guard()`. When `True`, skip auto-start (covering `import pubrun`, `pubrun.auto`, `pubrun.full`, `pubrun.nopatch`, and `pubrun.noconsole`) and log a single `INFO` message via `logging.getLogger("pubrun")` naming the parent run ID (formatted safely with `%r` or sanitized of control characters to avoid log injection) and noting that explicit `pubrun.start()` or `PUBRUN_ALLOW_NESTED=1` opts into a linked child run.
    - Do not block explicit `pubrun.start()`, `with pubrun.tracked_run():`, or `@pubrun.audit_run` calls; let them start a linked child run.
  - In `src/pubrun/tracker.py`:
    - In `Run.__init__`, initialize `self.parent_run_id: Optional[str] = os.environ.get("PUBRUN_PARENT_RUN_ID", "").strip() or None` before `run_dir` creation and the Ghost Mode early return (alongside `self.group_id`), never mutating `os.environ`.
    - In `Run.to_manifest_dict`, read `getattr(self, "parent_run_id", None)` defensively and emit `"parent_run_id"` inside `manifest["run"]` whenever it is a non-empty string (already defined in `schemas/manifest.schema.json` under `$defs.run.properties.parent_run_id`).
    - In `Run._write_lock_file`, read `getattr(self, "parent_run_id", None)` defensively and include `"parent_run_id"` when non-empty.
  - Depends on: none
  - Expected outcome: Child Python scripts importing `pubrun` under `PUBRUN_PARENT_RUN_ID=<id>` do not double-track by auto-starting a duplicate run, while explicit `pubrun.start()` or `PUBRUN_ALLOW_NESTED=1` creates a linked child run with `manifest["run"]["parent_run_id"] == <id>` and `"parent_run_id"` present in `.pubrun.lock`.
  - Execution state: performed

### Task group 4: Schema and foundation unit tests

- [x] E-04 Extend `tests/test_manifest_schema.py` to test the new `exec` manifest contract:
  - Validate manifests with `invocation.entrypoint_type == "exec"`, populated `invocation.executable` (native Executable and Linkable Format (ELF)/Mach-O/Portable Executable (PE) binary, script with shebang, and container invocation with `.sif`/image metadata), `run.parent_run_id`, suppressed `python` and `packages` sections, `resources` with tree metrics, and `data_files` inputs/outputs against `schemas/manifest.schema.json`.
  - Assert that unknown keys (`additionalProperties: false`) and invalid field values (such as negative `size_bytes` or `image_size_bytes`) inside `invocation.executable` or `invocation.executable.container` fail `jsonschema.validate`.
  - Depends on: E-01
  - Expected outcome: All existing and new schema tests in `tests/test_manifest_schema.py` pass.
  - Execution state: performed

- [x] E-05 Create `tests/test_exec_foundation.py` testing observable behavior of target-PID `ResourceWatcher`, `get_proc_io(pid=...)`, and the `PUBRUN_PARENT_RUN_ID` double-tracking guard:
  - Test `ResourceWatcher` with `root_pid=child.pid` and `scope="tree"` against a real spawned subprocess (and a parent subprocess that spawns a worker child allocating memory), verifying `peak_rss_bytes > 0`, `peak_tree_rss_bytes >= peak_rss_bytes`, `resources` manifest dict schema validity, and clean handling when the target process exits mid-poll.
  - Test `ResourceWatcher.record_rusage_floor(max_rss_bytes=...)` (both before and after `stop()`) raises `peak_rss_bytes` and `peak_tree_rss_bytes` when polling missed a fast child, prevents `capture_state.status == "failed"` even if earlier polls returned `-1`, ignores invalid/non-positive/`bool` inputs, and does not lower an already higher observed peak.
  - Test `system_metrics.get_proc_io(pid=...)`: verify real `get_proc_io(pid=os.getpid())` on Linux, invalid `pid` (`0`, `-1`, `True`) returns `None`, and an explicit `path` argument (using a temporary synthetic file) takes precedence over `pid` on cross-platform runs.
  - Test `PUBRUN_PARENT_RUN_ID` guard in fresh Python subprocesses (explicitly controlling `PUBRUN_PARENT_RUN_ID` and `PUBRUN_ALLOW_NESTED` in the child `env` dict for ambient isolation) across all auto-start import modes (`pubrun`, `pubrun.auto`, `pubrun.full`, `pubrun.nopatch`, `pubrun.noconsole`): verify zero run directories are created when `PUBRUN_PARENT_RUN_ID` is set; verify `PUBRUN_ALLOW_NESTED=1` allows auto-start and records `manifest["run"]["parent_run_id"]`; and verify explicit `pubrun.start()` under `PUBRUN_PARENT_RUN_ID` records `"parent_run_id"` in `.pubrun.lock` while active and in `manifest["run"]["parent_run_id"]` on stop.
  - Depends on: E-02, E-03
  - Expected outcome: All tests in `tests/test_exec_foundation.py` pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `schemas/manifest.schema.json` enforces `additionalProperties: false` on root and `$defs.invocation`, already defines `$defs.run.properties.parent_run_id`, `$defs.run.properties.run_label`, and `$defs.timing.properties.cpu_time_seconds`, and is hard-gated by `tests/test_manifest_schema.py`.
- `src/pubrun/core.py::_execute_boot_sequence` is the single auto-start gate shared by `import pubrun`, `pubrun.auto`, `pubrun.full`, `pubrun.nopatch`, and `pubrun.noconsole`.
- `src/pubrun/capture/resources.py::ResourceWatcher` uses only the Python standard library (Python 3.8+), guards shared state with `finalization_lock`, and must pass three-platform `mypy` (`linux`, `win32`, `darwin`).
- `src/pubrun/capture/system_metrics.py::get_proc_io` already accepts `path: str = "/proc/self/io"`, making optional `pid` support additive and zero-risk.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `EX-01` | schema; compatibility | High | Low (`additive-schema`) | Architect | `schemas/manifest.schema.json` forbids additional properties on `invocation`; adding optional `invocation.executable` and `"exec"` entrypoint type keeps all existing manifests valid while giving `pubrun exec` a first-class schema contract. |
| `EX-02` | telemetry-accuracy | High | Low (`parameterized-pid`) | Performance Engineer | `ResourceWatcher` currently hardcodes `os.getpid()`, which would measure the Python wrapper (~30 MB) instead of the wrapped non-Python executable tree; parameterizing `root_pid` and supporting a POSIX `wait4` `rusage` floor solves both tree attribution and sub-interval short commands. |
| `EX-03` | double-tracking; isolation | High | Low (`boot-guard`) | Reliability Engineer | Wrapping a Python script (or a shell pipeline invoking Python scripts) with `pubrun exec` would double-track without a `PUBRUN_PARENT_RUN_ID` guard in `_execute_boot_sequence`; linking explicit/nested runs via `run.parent_run_id` preserves provenance without mutating host `os.environ`. |

## Proposed changes (ordered, validatable)

1. `E-01` (`schemas/manifest.schema.json`): Add `"exec"` entrypoint type and optional `$defs.executable_identity` on `$defs.invocation`.
2. `E-02` (`src/pubrun/capture/system_metrics.py`, `src/pubrun/capture/resources.py`): Add optional `pid` / `root_pid` targeting for process and tree RSS/CPU and `/proc/<pid>/io`, plus `record_rusage_floor`.
3. `E-03` (`src/pubrun/core.py`, `src/pubrun/tracker.py`): Suppress auto-start in `_execute_boot_sequence` when `PUBRUN_PARENT_RUN_ID` is set (unless `PUBRUN_ALLOW_NESTED` is truthy), and record `run.parent_run_id` in `Run`.
4. `E-04` (`tests/test_manifest_schema.py`): Add schema validation tests for `exec` manifests and `invocation.executable`.
5. `E-05` (`tests/test_exec_foundation.py`): Add behavioral unit and subprocess tests for target-PID resource polling and the `PUBRUN_PARENT_RUN_ID` double-tracking guard.

## Deferred / out of scope (with reason)

- Executable identity inspection, Teletypewriter (TTY)-safe signal forwarding, and `pubrun exec` runner orchestration are owned by Order 02 (`0838pf`).
  - Carrier: 0838pf
- Downstream `status`, `show`, `inspect`/reproducibility, and `methods` rendering of `entrypoint_type == "exec"` manifests is owned by Order 03 (`hnzvdb`).
  - Carrier: hnzvdb
- Command-Line Interface (CLI) wiring (`pubrun exec` in `src/pubrun/__main__.py`), documentation updates, and whole-Set verification are owned by Order 04 (`bfzzgp`).
  - Carrier: bfzzgp

## Scope check

- Over-scope: none. Every file directly establishes the schema, target-PID resource engine, or `PUBRUN_PARENT_RUN_ID` guard required by backlog item `knwww5`.
- Under-scope: none. All foundational primitives needed by `0838pf`, `hnzvdb`, and `bfzzgp` are included and tested.

## Required tests / validation

1. `python3 -m pytest tests/test_manifest_schema.py tests/test_exec_foundation.py tests/test_resources.py tests/test_capture.py tests/test_env_capture.py tests/test_platform_capture_seams.py tests/test_runtime_safety.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py -v`
2. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
3. `python3 scripts/sanitize_paths.py --check --all`

## Spec / documentation sync

- Schema contract updated in `E-01` (`schemas/manifest.schema.json`). User-facing and technical documentation (`docs/manifest.md`, `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) is synchronized in Order 04 (`bfzzgp`).

## Open questions

None. All manifest fields (`run.parent_run_id`, `timing.cpu_time_seconds`, `resources.peak_tree_*`, and `executable_identity.container` sub-properties), zero-argument test monkeypatch seams, boot-sequence hooks, and Python 3.8+ standard-library constraints are verified in the current repository.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_manifest_schema.py -v` confirming Draft 2020-12 schema validity, existing manifest conformance, and acceptance of `entrypoint_type="exec"` + `invocation.executable` (including `container` sub-property types) + `run.parent_run_id` with exit `0`.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_manifest_schema.py -v
    collected 78 items
    tests/test_manifest_schema.py::test_schema_is_valid_draft PASSED         [  3%]
    tests/test_manifest_schema.py::test_full_manifest_conforms_to_schema PASSED [  5%]
    tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[native-elf] PASSED [ 83%]
    tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[native-mach-o-skipped-hash] PASSED [ 84%]
    tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[native-pe] PASSED [ 85%]
    tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[script-with-shebang] PASSED [ 87%]
    tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[container-apptainer-sif] PASSED [ 88%]
    tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[container-docker-image] PASSED [ 89%]
    ============================= 78 passed in 24.93s ==============================
    exit 0
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_resources.py tests/test_platform_capture_seams.py tests/test_exec_foundation.py -v` and `python3 -m pytest tests/test_capture.py tests/test_env_capture.py tests/test_runtime_safety.py -k "tree_cpu or TreeCpu or rss" -v` plus Command 2 (three-platform `mypy`: `linux`, `win32`, `darwin`) exiting `0`, demonstrating `ResourceWatcher(..., root_pid=...)` (`src/pubrun/capture/resources.py::ResourceWatcher` wired in `E-02`) captures target child and tree RSS/CPU and `record_rusage_floor` cleanly while keeping all existing zero-argument monkeypatch and Win32 `_WIN_RSS_API` tests green.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_resources.py tests/test_platform_capture_seams.py tests/test_exec_foundation.py -v
    collected 54 items
    tests/test_platform_capture_seams.py::TestResourcesSystemMetricsAndPlatformRss::test_get_rss_windows_ctypes_and_wmic_fallback PASSED [ 50%]
    tests/test_exec_foundation.py::TestResourceWatcherTargetPid::test_target_pid_tree_monitors_real_subprocess_and_validates_schema PASSED [ 55%]
    tests/test_exec_foundation.py::TestResourceWatcherTargetPid::test_target_pid_tree_includes_descendant_worker_memory PASSED [ 57%]
    tests/test_exec_foundation.py::TestResourceWatcherTargetPid::test_target_pid_handles_child_exit_mid_poll_without_losing_peaks PASSED [ 59%]
    tests/test_exec_foundation.py::TestRecordRusageFloor::test_rusage_floor_before_and_after_stop_and_capture_state_invariant PASSED [ 74%]
    tests/test_exec_foundation.py::TestGetProcIoPid::test_get_proc_io_real_linux_invalid_pid_and_explicit_path_precedence PASSED [ 77%]
    ============================== 54 passed in 6.13s ==============================
    exit 0

    $ python3 -m pytest tests/test_capture.py tests/test_env_capture.py tests/test_runtime_safety.py -k "tree_cpu or TreeCpu or rss" -v
    collected 99 items / 96 deselected / 3 selected
    tests/test_capture.py::TestResourceWatcherMonotonicSampling::test_poll_tree_cpu_unaffected_by_backward_wall_clock_jump_linux PASSED [ 33%]
    tests/test_env_capture.py::TestTreeCpuCapture::test_tree_cpu_computed_from_time_deltas PASSED [ 66%]
    tests/test_env_capture.py::TestTreeCpuCapture::test_tree_cpu_can_exceed_100_and_is_not_clamped PASSED [100%]
    ======================= 3 passed, 96 deselected in 1.12s =======================
    exit 0

    $ python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun
    Success: no issues found in 79 source files
    Success: no issues found in 79 source files
    Success: no issues found in 79 source files
    exit 0
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_foundation.py tests/test_import_modes.py -v` exiting `0`, demonstrating `src/pubrun/core.py::_execute_boot_sequence` (`E-03`) suppresses auto-start under `PUBRUN_PARENT_RUN_ID` across all auto-start import modes and `src/pubrun/tracker.py::Run` records `parent_run_id` in `.pubrun.lock` and `manifest["run"]["parent_run_id"]` on nested or explicit runs.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_exec_foundation.py tests/test_import_modes.py -v
    collected 141 items
    tests/test_exec_foundation.py::TestParentRunIdGuardAndLinkage::test_parent_run_id_suppresses_auto_start_across_all_auto_modes[pubrun] PASSED [  9%]
    tests/test_exec_foundation.py::TestParentRunIdGuardAndLinkage::test_parent_run_id_suppresses_auto_start_across_all_auto_modes[pubrun.auto] PASSED [ 10%]
    tests/test_exec_foundation.py::TestParentRunIdGuardAndLinkage::test_parent_run_id_suppresses_auto_start_across_all_auto_modes[pubrun.full] PASSED [ 11%]
    tests/test_exec_foundation.py::TestParentRunIdGuardAndLinkage::test_parent_run_id_suppresses_auto_start_across_all_auto_modes[pubrun.nopatch] PASSED [ 12%]
    tests/test_exec_foundation.py::TestParentRunIdGuardAndLinkage::test_parent_run_id_suppresses_auto_start_across_all_auto_modes[pubrun.noconsole] PASSED [ 12%]
    tests/test_exec_foundation.py::TestParentRunIdGuardAndLinkage::test_parent_run_id_info_log_sanitizes_control_characters PASSED [ 13%]
    tests/test_exec_foundation.py::TestParentRunIdGuardAndLinkage::test_allow_nested_permits_auto_start_and_records_parent_run_id[1] PASSED [ 14%]
    tests/test_exec_foundation.py::TestParentRunIdGuardAndLinkage::test_allow_nested_permits_auto_start_and_records_parent_run_id[true] PASSED [ 14%]
    tests/test_exec_foundation.py::TestParentRunIdGuardAndLinkage::test_allow_nested_permits_auto_start_and_records_parent_run_id[yes] PASSED [ 15%]
    tests/test_exec_foundation.py::TestParentRunIdGuardAndLinkage::test_allow_nested_permits_auto_start_and_records_parent_run_id[on] PASSED [ 16%]
    tests/test_exec_foundation.py::TestParentRunIdGuardAndLinkage::test_explicit_start_tracked_run_and_audit_run_record_parent_run_id PASSED [ 17%]
    tests/test_exec_foundation.py::TestParentRunIdGuardAndLinkage::test_ghost_mode_preserves_parent_run_id_without_mutating_environ PASSED [ 17%]
    ============================= 141 passed in 26.93s =============================
    exit 0
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_manifest_schema.py -v` showing all new `exec` manifest schema acceptance, invalid-value rejection, and `additionalProperties` rejection cases passing with exit `0`.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_manifest_schema.py -v
    tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[native-elf] PASSED [ 83%]
    tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[native-mach-o-skipped-hash] PASSED [ 84%]
    tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[native-pe] PASSED [ 85%]
    tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[script-with-shebang] PASSED [ 87%]
    tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[container-apptainer-sif] PASSED [ 88%]
    tests/test_manifest_schema.py::test_exec_manifest_contract_conforms_to_schema[container-docker-image] PASSED [ 89%]
    tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[unknown-executable-key] PASSED [ 91%]
    tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[unknown-container-key] PASSED [ 92%]
    tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[negative-size-bytes] PASSED [ 93%]
    tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[negative-container-image-size-bytes] PASSED [ 94%]
    tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[invalid-format-enum] PASSED [ 96%]
    tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[missing-executable-capture-state] PASSED [ 97%]
    tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[non-object-container] PASSED [ 98%]
    tests/test_manifest_schema.py::test_exec_manifest_schema_rejects_unknown_keys_and_invalid_values[non-integer-image-size-bytes] PASSED [100%]
    ============================= 78 passed in 24.93s ==============================
    exit 0
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted runner output of Commands 1, 2, and 3 from `## Required tests / validation` showing `tests/test_exec_foundation.py`, existing resource/capture/platform-seam/runtime-safety/import/subpackage regression suites, three-platform `mypy`, and `scripts/sanitize_paths.py --check --all` all exiting `0`.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_manifest_schema.py tests/test_exec_foundation.py tests/test_resources.py tests/test_capture.py tests/test_env_capture.py tests/test_platform_capture_seams.py tests/test_runtime_safety.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py -v
    collected 361 items
    ======================== 361 passed in 73.94s (0:01:13) ========================
    exit 0

    $ python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun
    Success: no issues found in 79 source files
    Success: no issues found in 79 source files
    Success: no issues found in 79 source files
    exit 0

    $ python3 scripts/sanitize_paths.py --check --all
    (no findings; exit 0)
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until explicit human approval is recorded (`aw ipd set approved ue4o74 --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`schemas/manifest.schema.json`, `src/pubrun/capture/resources.py`, `src/pubrun/capture/system_metrics.py`, `src/pubrun/core.py`, `src/pubrun/tracker.py`, `tests/test_manifest_schema.py`, `tests/test_exec_foundation.py`). Keep changes within this scope; justify any delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit ue4o74 -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize ue4o74`; when executed manually outside a runner, run `aw ipd finalize ue4o74`.
