# IPD: Manifest schema executable identity, target-PID tree resource watcher, and PUBRUN_PARENT_RUN_ID guard

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `knwww5` requires a `pubrun exec` wrapper for arbitrary non-Python executables that records a schema-valid manifest with executable identity, monitors process-tree Resident Set Size (RSS) and Central Processing Unit (CPU) usage of the wrapped command, and prevents double-tracking via `PUBRUN_PARENT_RUN_ID`. Today, `schemas/manifest.schema.json` has `additionalProperties: false` on `$defs.invocation` without an `executable` identity object or `"exec"` entrypoint type, `src/pubrun/capture/resources.py::ResourceWatcher` hardcodes `os.getpid()` (measuring the Python wrapper instead of the target executable tree), and `src/pubrun/core.py::_execute_boot_sequence` auto-starts a duplicate run even when `PUBRUN_PARENT_RUN_ID` is present in the environment.
- Scope: Extend `schemas/manifest.schema.json` with `"exec"` entrypoint type and `$defs.executable_identity`; parameterize `src/pubrun/capture/resources.py` and `src/pubrun/capture/system_metrics.py` for an optional target `root_pid` (with `rusage` peak floor for short-lived commands); implement the `PUBRUN_PARENT_RUN_ID` double-tracking guard in `src/pubrun/core.py` and `run.parent_run_id` recording in `src/pubrun/tracker.py`; and add unit and schema tests in `tests/test_manifest_schema.py` and `tests/test_exec_foundation.py`.
- Scope-Paths: schemas/manifest.schema.json, src/pubrun/capture/resources.py, src/pubrun/capture/system_metrics.py, src/pubrun/core.py, src/pubrun/tracker.py, tests/test_manifest_schema.py, tests/test_exec_foundation.py
- Item-Dependencies: none
- Status: to-review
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

- 2026-11-28 to-review (aw set): Authored review-ready child plan for Set wave2-exec from backlog item knwww5
- 2026-11-28 draft (Antigravity): created.

## Goal

Establish the schema contract, target Process Identifier (PID) process-tree resource monitoring, and `PUBRUN_PARENT_RUN_ID` double-tracking guard that both the `pubrun.exec_wrapper` runner (`0838pf`) and downstream manifest readers (`hnzvdb`) depend on.

### Component relationships

```mermaid
erDiagram
    MANIFEST_SCHEMA ||--o{ EXECUTABLE_IDENTITY : "validates invocation.executable"
    MANIFEST_SCHEMA ||--o| RUN_PARENT_ID : "validates run.parent_run_id"
    RESOURCE_WATCHER ||--|| TARGET_ROOT_PID : "polls process and tree RSS/CPU"
    RESOURCE_WATCHER ||--o| SYSTEM_METRICS : "reads /proc/<root_pid>/io"
    BOOT_SEQUENCE ||--|| PARENT_RUN_GUARD : "suppresses auto-start on PUBRUN_PARENT_RUN_ID"
    RUN_TRACKER ||--o| RUN_PARENT_ID : "records parent_run_id on explicit or nested start"
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Manifest schema extension for executable identity

- [ ] E-01 Extend `schemas/manifest.schema.json` to support `pubrun exec` manifests without breaking any existing manifest:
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
    - `container`: `anyOf` of `null` or `object` (`additionalProperties: false`, properties: `runtime`, `subcommand`, `image`, `image_path`, `image_size_bytes`, `image_mtime`, `image_sha256`, `image_sha256_skipped`).
    - `capture_state`: `$ref: "#/$defs/capture_state"`.
  - Add optional property `"executable": {"$ref": "#/$defs/executable_identity"}` to `$defs.invocation.properties` (never required, so all existing Python manifests stay valid).
  - Verify `schemas/manifest.schema.json` remains valid Draft 2020-12 JSON Schema.
  - Depends on: none
  - Expected outcome: `schemas/manifest.schema.json` validates existing manifests and `exec` manifests carrying `invocation.executable`, `run.parent_run_id`, and suppressed `python`/`packages` sections.
  - Execution state: pending

### Task group 2: Target-PID process and tree resource monitoring

- [ ] E-02 Parameterize `src/pubrun/capture/system_metrics.py` and `src/pubrun/capture/resources.py` to support monitoring a target `root_pid` and its descendant process tree:
  - In `src/pubrun/capture/system_metrics.py::get_proc_io`: add optional keyword parameter `pid: Optional[int] = None`; when `pid is not None` and `path == "/proc/self/io"`, read `f"/proc/{pid}/io"`, preserving exact default behavior for callers passing no `pid` or an explicit `path`.
  - In `src/pubrun/capture/resources.py`:
    - Add optional `pid: Optional[int] = None` (defaulting to `os.getpid()`) to `_get_rss_linux`, `_get_tree_rss_linux`, `_get_tree_cpu_jiffies_linux`, `_get_rss_darwin`, `_get_tree_rss_darwin`, and `_get_rss_windows`.
    - On Linux, read `/proc/{target_pid}/statm` in `_get_rss_linux`, start tree walks from `target_pid` in `_get_tree_rss_linux` and `_get_tree_cpu_jiffies_linux`, and add `_get_process_cpu_jiffies_linux(pid: int) -> int` reading fields `utime + stime` from `/proc/{pid}/stat` so target-PID CPU% measures the wrapped process rather than the idle Python wrapper's `os.times()`.
    - On macOS (`darwin`), pass `str(target_pid)` to `ps -o rss= -p` in `_get_rss_darwin`, start the `ps -eo pid,ppid,rss` tree walk from `target_pid` in `_get_tree_rss_darwin`, and add `_get_cpu_percent_darwin(pid: int) -> float` reading `ps -o %cpu= -p <pid>` when monitoring a foreign `root_pid`.
    - On Windows (`win32`), when `pid is not None and pid != os.getpid()`, query the target PID via `OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)` + `GetProcessMemoryInfo` (closing the handle in a `finally` block) with fallback to `wmic process where processid=<pid> get WorkingSetSize`, degrading cleanly to `-1` on permission or exit errors.
    - Add optional `root_pid: Optional[int] = None` to `ResourceWatcher.__init__` (default `None`, meaning `os.getpid()`). When `root_pid` is set:
      - Pass `pid=self._root_pid` to RSS, tree RSS, tree CPU, target CPU, and `system_metrics.get_proc_io(pid=self._root_pid)`.
      - Add `record_rusage_floor(self, *, max_rss_bytes: Optional[int] = None) -> None` (thread-safe under `self._lock`) so a caller holding Portable Operating System Interface (POSIX) `os.wait4` `ru_maxrss` can raise `peak_rss_bytes` (and `peak_tree_rss_bytes` when `scope == "tree"`) when a short-lived child exits before a polling tick.
      - Ensure that once at least one sample or `record_rusage_floor` reading has been recorded, unreadable polls caused by the target child exiting do not overwrite recorded peaks or flip `capture_state` to `"failed"`.
  - Preserve 100% backward compatibility for all existing callers and test monkeypatches when `root_pid` is omitted.
  - Depends on: none
  - Expected outcome: `ResourceWatcher(..., root_pid=child.pid, scope="tree")` accurately measures a child executable and its descendants' RSS, tree RSS, CPU%, tree CPU%, and `/proc/<child_pid>/io` without including the Python wrapper's own memory footprint, and `record_rusage_floor` captures short-lived child peak RSS.
  - Execution state: pending

### Task group 3: `PUBRUN_PARENT_RUN_ID` double-tracking guard and `parent_run_id` linkage

- [ ] E-03 Implement the `PUBRUN_PARENT_RUN_ID` double-tracking guard in `src/pubrun/core.py` and `parent_run_id` linkage in `src/pubrun/tracker.py`:
  - In `src/pubrun/core.py`:
    - Add `_has_parent_run_guard() -> bool` that returns `True` when `os.environ.get("PUBRUN_PARENT_RUN_ID", "").strip()` is non-empty and `os.environ.get("PUBRUN_ALLOW_NESTED", "").strip().lower()` is not in `{"1", "true", "yes", "on"}`.
    - In `_execute_boot_sequence`, before calling `start()`, check `_has_parent_run_guard()`. When `True`, skip auto-start (covering `import pubrun`, `pubrun.auto`, `pubrun.full`, `pubrun.nopatch`, and `pubrun.noconsole`) and log a single `INFO` message via `logging.getLogger("pubrun")` naming the parent run ID and noting that explicit `pubrun.start()` or `PUBRUN_ALLOW_NESTED=1` opts into a linked child run.
    - Do not block explicit `pubrun.start()` or `with pubrun.tracked_run():` calls; let them start a linked child run.
  - In `src/pubrun/tracker.py`:
    - In `Run.__init__`, capture `self.parent_run_id: Optional[str]` from `os.environ.get("PUBRUN_PARENT_RUN_ID", "").strip() or None` (and never mutate `os.environ`).
    - In `Run.to_manifest_dict`, emit `"parent_run_id": self.parent_run_id` inside `manifest["run"]` whenever `self.parent_run_id` is non-empty (already defined in `schemas/manifest.schema.json` under `$defs.run.properties.parent_run_id`).
    - In `Run._write_lock_file`, include `"parent_run_id": self.parent_run_id` when set.
  - Depends on: E-01
  - Expected outcome: Child Python scripts importing `pubrun` under `PUBRUN_PARENT_RUN_ID=<id>` do not double-track by auto-starting a duplicate run, while explicit `pubrun.start()` or `PUBRUN_ALLOW_NESTED=1` creates a linked child run with `manifest["run"]["parent_run_id"] == <id>`.
  - Execution state: pending

### Task group 4: Schema and foundation unit tests

- [ ] E-04 Extend `tests/test_manifest_schema.py` to test the new `exec` manifest contract:
  - Validate manifests with `invocation.entrypoint_type == "exec"`, populated `invocation.executable` (native Executable and Linkable Format (ELF)/Mach-O/Portable Executable (PE) binary, script with shebang, and container invocation with `.sif`/image metadata), `run.parent_run_id`, suppressed `python` and `packages` sections, `resources` with tree metrics, and `data_files` inputs/outputs against `schemas/manifest.schema.json`.
  - Assert that unknown keys inside `invocation.executable` or `invocation.executable.container` fail `jsonschema.validate` (`additionalProperties: false`).
  - Depends on: E-01
  - Expected outcome: All existing and new schema tests in `tests/test_manifest_schema.py` pass.
  - Execution state: pending

- [ ] E-05 Create `tests/test_exec_foundation.py` testing observable behavior of target-PID `ResourceWatcher`, `get_proc_io(pid=...)`, and the `PUBRUN_PARENT_RUN_ID` double-tracking guard:
  - Test `ResourceWatcher` with `root_pid=child.pid` and `scope="tree"` against a real spawned subprocess (and a parent subprocess that spawns a worker child allocating memory), verifying `peak_rss_bytes > 0`, `peak_tree_rss_bytes >= peak_rss_bytes`, `resources` manifest dict schema validity, and clean handling when the target process exits mid-poll.
  - Test `ResourceWatcher.record_rusage_floor(max_rss_bytes=...)` raises `peak_rss_bytes` and `peak_tree_rss_bytes` when polling missed a fast child, and does not lower an already higher observed peak.
  - Test `system_metrics.get_proc_io(pid=...)` on Linux (or with a temporary synthetic `/proc/<pid>/io` fixture for cross-platform coverage).
  - Test `PUBRUN_PARENT_RUN_ID` guard in fresh Python subprocesses across all auto-start import modes (`pubrun`, `pubrun.auto`, `pubrun.full`, `pubrun.nopatch`, `pubrun.noconsole`): verify zero run directories are created when `PUBRUN_PARENT_RUN_ID` is set; verify `PUBRUN_ALLOW_NESTED=1` allows auto-start and records `manifest["run"]["parent_run_id"]`; and verify explicit `pubrun.start()` under `PUBRUN_PARENT_RUN_ID` creates a child run whose `manifest["run"]["parent_run_id"]` matches the environment variable.
  - Depends on: E-02, E-03
  - Expected outcome: All tests in `tests/test_exec_foundation.py` pass with exit `0`.
  - Execution state: pending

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

- Executable identity inspection, TTY-safe signal forwarding, and `pubrun exec` runner orchestration are owned by Order 02 (`0838pf`).
  - Carrier: 0838pf
- Downstream `status`, `show`, `inspect`/reproducibility, and `methods` rendering of `entrypoint_type == "exec"` manifests is owned by Order 03 (`hnzvdb`).
  - Carrier: hnzvdb
- CLI wiring (`pubrun exec` in `src/pubrun/__main__.py`), documentation updates, and whole-Set verification are owned by Order 04 (`bfzzgp`).
  - Carrier: bfzzgp

## Scope check

- Over-scope: none. Every file directly establishes the schema, target-PID resource engine, or `PUBRUN_PARENT_RUN_ID` guard required by backlog item `knwww5`.
- Under-scope: none. All foundational primitives needed by `0838pf`, `hnzvdb`, and `bfzzgp` are included and tested.

## Required tests / validation

1. `python3 -m pytest tests/test_manifest_schema.py tests/test_exec_foundation.py tests/test_resources.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py -v`
2. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
3. `python3 scripts/sanitize_paths.py --check --all`

## Spec / documentation sync

- Schema contract updated in `E-01` (`schemas/manifest.schema.json`). User-facing and technical documentation (`docs/manifest.md`, `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) is synchronized in Order 04 (`bfzzgp`).

## Open questions

None. All manifest fields (`run.parent_run_id`, `timing.cpu_time_seconds`, `resources.peak_tree_*`), boot-sequence hooks, and Python 3.8+ standard-library constraints are verified in the current repository.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_manifest_schema.py -v` confirming Draft 2020-12 schema validity, existing manifest conformance, and acceptance of `entrypoint_type="exec"` + `invocation.executable` + `run.parent_run_id` with exit `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_resources.py tests/test_exec_foundation.py -k "resource or rusage or proc_io" -v` and Command 2 (three-platform `mypy`: `linux`, `win32`, `darwin`) exiting `0`, demonstrating `ResourceWatcher(..., root_pid=...)` (`src/pubrun/capture/resources.py::ResourceWatcher` wired in `E-02`) captures target child and tree RSS/CPU and `record_rusage_floor` cleanly.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_exec_foundation.py tests/test_import_modes.py -k "parent_run or guard or nested or mode" -v` exiting `0`, demonstrating `src/pubrun/core.py::_execute_boot_sequence` (`E-03`) suppresses auto-start under `PUBRUN_PARENT_RUN_ID` across all auto-start import modes and `src/pubrun/tracker.py::Run` records `manifest["run"]["parent_run_id"]` on nested or explicit runs.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted runner output of `python3 -m pytest tests/test_manifest_schema.py -v` showing all new `exec` manifest schema acceptance and `additionalProperties` rejection cases passing with exit `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted runner output of Commands 1, 2, and 3 from `## Required tests / validation` showing `tests/test_exec_foundation.py`, existing resource/import/subpackage regression suites, three-platform `mypy`, and `scripts/sanitize_paths.py --check --all` all exiting `0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until explicit human approval is recorded (`aw ipd set approved ue4o74 --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`schemas/manifest.schema.json`, `src/pubrun/capture/resources.py`, `src/pubrun/capture/system_metrics.py`, `src/pubrun/core.py`, `src/pubrun/tracker.py`, `tests/test_manifest_schema.py`, `tests/test_exec_foundation.py`). Keep changes within this scope; justify any delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit ue4o74 -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize ue4o74`; when executed manually outside a runner, run `aw ipd finalize ue4o74`.
