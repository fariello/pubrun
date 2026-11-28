# IPD: Reconciliation adapter contract, immutable sidecar, schema, engine, and lock identity

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `iq836y` requires a Command-Line Interface (CLI)-only out-of-band reconciliation system (`pubrun status --reconcile`) built on a pluggable adapter interface that writes an immutable `reconciliation.json` sidecar using Portable Operating System Interface (POSIX) epoch floats and never mutates `manifest.json`, together with local `boot_id` and Linux control group (cgroup) Out of Memory (OOM) baseline capture.
- Scope: Create the formal JavaScript Object Notation (JSON) Schema in `schemas/reconciliation.schema.json`, implement the Python standard-library-only `src/pubrun/reconcile/` core package (`__init__.py`, `base.py`, `sidecar.py`, `engine.py`) with zero host-path imports, add zero-subprocess Linux `boot_id` and cgroup OOM baseline capture to `.pubrun.lock` in `src/pubrun/tracker.py::Run._write_lock_file`, guard host-path import isolation across all six import modes in `tests/test_report_subpackage_integrity.py`, and add unit and schema-conformance tests in `tests/test_reconcile_core.py`.
- Scope-Paths: schemas/reconciliation.schema.json, src/pubrun/reconcile/__init__.py, src/pubrun/reconcile/base.py, src/pubrun/reconcile/sidecar.py, src/pubrun/reconcile/engine.py, src/pubrun/tracker.py, tests/test_reconcile_core.py, tests/test_report_subpackage_integrity.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Short-Description: Define reconciliation.json JSON Schema, pluggable adapter registry, write-once sidecar I/O, orchestration engine, and Linux lock boot_id/cgroup capture
- Work-Kind: feature
- Priority: medium
- From-Backlog: iq836y
- Set: wave2-recon
- Order: 1
- Highest E allocated: 05
- Author: Antigravity
- Id: dw6l1p

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: dw6l1p verified (set wave2-recon, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005
- 2026-11-28 to-review (Antigravity): Authored review-ready child plan for Set wave2-recon from backlog item iq836y.
- 2026-11-28 draft (Antigravity): created.

## Goal

Establish the schema-validated, write-once `reconciliation.json` sidecar format (strict Request for Comments (RFC) 8259 JSON with Coordinated Universal Time (UTC) POSIX epoch floats and zero `manifest.json` mutation), the pluggable `ReconciliationAdapter` contract and `AdapterRegistry`, the batch reconciliation engine, and lightweight Linux `boot_id` and cgroup baseline recording in `.pubrun.lock` so local and Slurm adapters can build cleanly in parallel.

### Core reconciliation components and data model

The entity-relationship diagram below shows how each run directory, immutable `manifest.json`, `.pubrun.lock`, write-once `reconciliation.json`, `AdapterRegistry`, `ReconciliationAdapter`, and `ReconciliationEngine` relate.

```mermaid
erDiagram
    RUN_DIR ||--o| MANIFEST_JSON : contains_immutable
    RUN_DIR ||--o| PUBRUN_LOCK : records_runtime_identity
    RUN_DIR ||--o| RECONCILIATION_JSON : writes_once
    ADAPTER_REGISTRY ||--|{ RECONCILIATION_ADAPTER : dispatches_by_priority
    RECONCILIATION_ENGINE ||--o{ RECONCILIATION_CANDIDATE : inspects
    RECONCILIATION_ADAPTER ||--o{ RECONCILIATION_OBSERVATION : returns
    RECONCILIATION_ENGINE ||--|| ADAPTER_REGISTRY : uses
    RECONCILIATION_ENGINE ||--|| RECONCILIATION_JSON : writes_terminal_only
```

### Reconciliation engine decision flow

The flowchart below traces how `reconcile_runs` classifies each run directory, refuses to overwrite valid or malformed sidecars, skips finalized manifests, and dispatches remaining candidates across registered adapters in `(priority, name)` order.

```mermaid
flowchart TD
    IN["Run directory"] --> HAS_SIDECAR{"reconciliation.json present or symlinked?"}
    HAS_SIDECAR -->|"Valid regular file"| SKIP_IMMUT["Action: already_reconciled (never overwrite)"]
    HAS_SIDECAR -->|"Symlink or malformed"| ERR_SIDECAR["Action: error (never overwrite; emit warning)"]
    HAS_SIDECAR -->|"No"| FINALIZED{"In-band finalized manifest (completed, failed, interrupted, ghost) and no lock?"}
    FINALIZED -->|"Yes"| SKIP_FIN["Action: skipped_finalized"]
    FINALIZED -->|"No"| ELIG["Build ReconciliationCandidate (read-only; None -> unresolved)"]
    ELIG --> LOOP["Dispatch remaining eligible candidates to next adapter by (priority, name)"]
    LOOP --> OBS{"Observation returned?"}
    OBS -->|"terminal=True"| WRITE["Build record and write-once reconciliation.json (never mutate manifest.json)"]
    OBS -->|"terminal=False and status=running"| ALIVE["Action: still_running (write no sidecar)"]
    OBS -->|"No observation or unresolved"| NEXT{"More adapters?"}
    NEXT -->|"Yes"| LOOP
    NEXT -->|"No"| UNRES["Action: unresolved (write no sidecar)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Formal `reconciliation.json` JSON Schema

- [x] E-01 Create `schemas/reconciliation.schema.json` using JSON Schema Draft 2020-12 (matching `schemas/manifest.schema.json` conventions):
  - Set `"additionalProperties": false` on the top-level object.
  - Define `$defs.utc_datetime` as `{"type": "number"}` documenting that every timestamp must be a finite POSIX epoch float (never an International Organization for Standardization (ISO) 8601 string).
  - Require top-level properties:
    - `schema_version`: `{"const": "1.0"}`
    - `record_type`: `{"const": "pubrun-reconciliation"}`
    - `run_id`: `{"type": ["string", "null"]}`
    - `reconciled_at_utc`: `{"$ref": "#/$defs/utc_datetime"}`
    - `adapter`: `{"type": "string", "pattern": "^[a-z][a-z0-9_-]{0,63}$"}`
    - `status`: `{"type": "string", "enum": ["completed", "failed", "interrupted", "crashed"]}`
    - `reason`: `{"type": "string", "pattern": "^[a-z][a-z0-9_]{0,63}$"}` (documenting canonical built-in reasons: `"completed"`, `"oom_killed"`, `"timeout"`, `"cancelled"`, `"preempted"`, `"node_fail"`, `"host_rebooted"`, `"failed"`, `"process_missing"`)
    - `confidence`: `{"type": "string", "enum": ["high", "medium", "low"]}`
    - `final`: `{"const": true}`
    - `detail`: `{"type": "string", "maxLength": 500}`
    - `evidence`: `{"type": "object"}`
  - Define nullable optional top-level properties:
    - `exit_code`: `{"type": ["integer", "null"]}`
    - `signal`: `{"type": ["integer", "null"], "minimum": 1}`
    - `signal_name`: `{"type": ["string", "null"]}`
    - `started_at_utc`: `{"oneOf": [{"$ref": "#/$defs/utc_datetime"}, {"type": "null"}]}`
    - `ended_at_utc`: `{"oneOf": [{"$ref": "#/$defs/utc_datetime"}, {"type": "null"}]}`
    - `elapsed_seconds`: `{"type": ["number", "null"], "minimum": 0}`
  - Depends on: none
  - Expected outcome: `schemas/reconciliation.schema.json` parses as valid JSON Schema Draft 2020-12 and validates well-formed reconciliation records while rejecting ISO string timestamps, non-terminal statuses, `final: false`, or unknown top-level keys.
  - Execution state: performed

### Task group 2: Pluggable adapter contract and immutable sidecar Input/Output (I/O)

- [x] E-02 Create `src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/sidecar.py`, and `src/pubrun/reconcile/__init__.py` using only the Python standard library (Python `>=3.8` typing compatibility via `from __future__ import annotations`, zero third-party dependencies, and zero imports of `pubrun.core` or auto-start hooks):
  - In `src/pubrun/reconcile/base.py`:
    - Define constants `RECONCILIATION_SCHEMA_VERSION = "1.0"`, `RECONCILIATION_RECORD_TYPE = "pubrun-reconciliation"`, `TERMINAL_RECONCILIATION_STATUSES = ("completed", "failed", "interrupted", "crashed")`, `CONFIDENCE_LEVELS = ("high", "medium", "low")`, and `ADAPTER_ENTRY_POINT_GROUP = "pubrun.reconcile_adapters"`.
    - Define frozen dataclasses:
      - `ReconciliationCandidate(run_dir, run_id, current_status, manifest_outcome, has_manifest, has_lock, pid, hostname, started_at_utc, raw_script, boot_id, cgroup_version, cgroup_path, cgroup_oom_kill_start, cgroup_oom_group_kill_start, scheduler)`
      - `ReconciliationObservation(adapter, terminal, status, reason, confidence, detail, exit_code=None, signal=None, signal_name=None, started_at_utc=None, ended_at_utc=None, elapsed_seconds=None, evidence: Dict[str, Any] = field(default_factory=dict), warnings: Tuple[str, ...] = ())`
      - `AdapterBatchResult(observations, warnings=(), errors=())` where `observations` maps `Path` (`run_dir`) to `ReconciliationObservation`.
    - Define `@runtime_checkable class ReconciliationAdapter(Protocol)` requiring attributes `name: str` and `priority: int` and methods `can_handle(self, candidate: ReconciliationCandidate) -> bool` and `reconcile_batch(self, candidates: Sequence[ReconciliationCandidate]) -> AdapterBatchResult`.
    - Implement `AdapterRegistry` with `register(adapter, *, replace=False)`, `unregister(name)`, `get(name)`, `list_adapters()` (deterministic sort by `(adapter.priority, adapter.name)`), and `load_entry_points(group=ADAPTER_ENTRY_POINT_GROUP)` using Python 3.8 through 3.14 safe `entry_points()` selection (`eps = importlib.metadata.entry_points(); group_eps = eps.select(group=group) if hasattr(eps, "select") else eps.get(group, ())`, catching plugin load and registration errors as warning strings without raising). Validate adapter names against `^[a-z][a-z0-9_-]{0,63}$` and reject duplicate names unless `replace=True`.
    - Provide module-level helpers `register_adapter(adapter, *, replace=False)` and `get_default_registry(*, include_entry_points=True)` backed by a default registry instance (populated with built-in Slurm and local adapters in child `rn56i7`).
  - In `src/pubrun/reconcile/sidecar.py`:
    - Define `RECONCILIATION_FILENAME = "reconciliation.json"` and `class ReconciliationWriteError(OSError)`.
    - Implement `build_reconciliation_record(candidate, observation, *, reconciled_at_utc=None) -> Dict[str, Any]`:
      - Require `observation.terminal is True`, `observation.status in TERMINAL_RECONCILIATION_STATUSES`, `observation.confidence in CONFIDENCE_LEVELS`, valid adapter name (`^[a-z][a-z0-9_-]{0,63}$`) and reason token (`^[a-z][a-z0-9_]{0,63}$`), and finite numeric (rejecting Python `bool`, non-finite floats, and strings with `ValueError`) POSIX epoch float timestamps (`reconciled_at_utc` defaults to `float(time.time())`; `started_at_utc` uses `observation.started_at_utc` when present or falls back to finite numeric `candidate.started_at_utc`, else `None`; `ended_at_utc` validates finite numeric or `None`).
      - Validate optional numeric fields and schema bounds (rejecting Python `bool` with `ValueError`): `exit_code` is `int` or `None`; `signal` is `int >= 1` or `None`; `elapsed_seconds` is finite `int`/`float` `>= 0` (serialized as `float`) or `None`; and `observation.evidence` is a `dict` (rejecting non-dict evidence with `ValueError`).
      - Strip American National Standards Institute (ANSI) escape sequences and American Standard Code for Information Interchange (ASCII) control characters from `detail`, apply `pubrun.capture.redaction._redact_value_string_heuristics` defensively, and then cap the redacted `detail` at 500 characters (truncating after redaction so `[REDACTED]` substitutions can never exceed schema `maxLength: 500`).
      - Sanitize `evidence` recursively through `pubrun.writer._sanitize_json_value` so non-finite floats never enter the sidecar.
      - Emit all schema-defined keys with `final: True`.
    - Implement `load_reconciliation(run_dir: Path) -> Optional[Dict[str, Any]]`:
      - Return `None` without raising when `run_dir` or `run_dir / "reconciliation.json"` is missing, is a symlink, cannot be read, is invalid JSON, is not a dict, lacks `record_type == "pubrun-reconciliation"`, lacks `status in TERMINAL_RECONCILIATION_STATUSES`, lacks `final is True`, or lacks a finite numeric (non-`bool`) `reconciled_at_utc`.
    - Implement write-once `write_reconciliation(run_dir: Path, record: Dict[str, Any]) -> Path`:
      - Validate `isinstance(record, dict)` (raise `ValueError` otherwise).
      - Reject symlinked or non-directory `run_dir` and symlinked target `reconciliation.json` with `ReconciliationWriteError`.
      - Refuse to overwrite an existing `reconciliation.json` by raising `FileExistsError`.
      - Serialize strict RFC 8259 JSON (`indent=2`, `sort_keys=True`, `allow_nan=False`, trailing newline) via `pubrun.writer._sanitize_json_value`.
      - Write to a unique sibling temporary file `.reconciliation.<pid>.<uuid8>.tmp`, call `f.flush()` and `os.fsync(f.fileno())`, and link it atomically to `reconciliation.json` via `os.link(str(tmp_path), str(dest_path))` (always unlinking `tmp_path` in `finally`). If `os.link` raises `FileExistsError` and `dest_path.is_symlink()` is `True` (a raced dangling symlink), raise `ReconciliationWriteError`; otherwise propagate `FileExistsError`. If `os.link` raises an unsupported-hardlink `OSError` (other than `FileExistsError`, such as `EPERM`, `EXDEV`, `ENOSYS`, or `EOPNOTSUPP`), fall back to exclusive creation via `os.open(str(dest_path), os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0), 0o644)` plus write and `os.fsync` (mapping `ELOOP` or a raced `dest_path.is_symlink()` on `FileExistsError` to `ReconciliationWriteError`). Perform best-effort POSIX parent-directory fsync via `pubrun.writer._fsync_directory`. Never open, modify, or create `manifest.json`.
  - In `src/pubrun/reconcile/__init__.py`: export the public symbols via `__all__` cleanly without importing `pubrun.core` or triggering auto-start.
  - Depends on: E-01
  - Expected outcome: `src/pubrun/reconcile/` exposes the complete pluggable adapter contract, registry, and race-free write-once sidecar I/O with strict RFC 8259 POSIX epoch float serialization.
  - Execution state: performed

### Task group 3: Reconciliation orchestration engine

- [x] E-03 Create `src/pubrun/reconcile/engine.py` and re-export `RunReconciliationOutcome`, `ReconciliationSummary`, `candidate_from_run_dir`, and `reconcile_runs` from `src/pubrun/reconcile/__init__.py`:
  - Define frozen dataclasses:
    - `RunReconciliationOutcome(run_dir, run_id, action, adapter=None, status=None, reason=None, record=None, detail=None)` where `action` is one of `"reconciled"`, `"already_reconciled"`, `"still_running"`, `"unresolved"`, `"skipped_finalized"`, or `"error"`.
    - `ReconciliationSummary(inspected, reconciled, already_reconciled, still_running, unresolved, skipped_finalized, errors, adapters_used, warnings, outcomes)` with `to_json_dict() -> Dict[str, Any]` producing a strict JSON summary (counts, `adapters_used`, `warnings`).
  - Implement `candidate_from_run_dir(run_dir: Path) -> Optional[ReconciliationCandidate]`:
    - Return `None` if `run_dir` is a symlink, does not exist, is not a directory, or has neither `.pubrun.lock` nor `manifest.json`.
    - Read `.pubrun.lock` and `manifest.json` strictly read-only (rejecting symlinked files inside `run_dir` safely and never mutating either file).
    - Extract `run_id`, `pid`, `hostname`, `started_at_utc`, raw script name (from `.pubrun.lock["script"]` or `manifest.invocation.script.basename` / `argv[0]`), Linux lock identity fields (`boot_id`, `cgroup_version`, `cgroup_path`, `cgroup_oom_kill_start`, `cgroup_oom_group_kill_start`), and `scheduler` metadata (from `manifest.scheduler`, `.pubrun.lock["scheduler"]`, or legacy `manifest.environment.variables` `SLURM_*` entries).
  - Implement `reconcile_runs(run_dirs: Sequence[Path], *, registry: Optional[AdapterRegistry] = None, now_utc: Optional[float] = None) -> ReconciliationSummary`:
    - Deduplicate `run_dirs` while preserving order using normalized non-resolving paths (`os.path.normpath(os.path.abspath(str(p)))` rather than `.resolve()`, so symlinked run directories are preserved for rejection instead of dereferenced).
    - Classify each directory before adapter dispatch:
      - Symlinked or non-directory `run_dir` -> `error` (never dereference or write; emit clear warning).
      - Symlinked `reconciliation.json` (checked via `sidecar_path.is_symlink()` BEFORE `exists()`, because a dangling symlink returns `exists() == False`) or existing regular file that fails `load_reconciliation(run_dir)` -> `error` (never overwrite; emit clear warning).
      - Existing valid `reconciliation.json` -> `already_reconciled` (immutable; zero adapter calls).
      - Finalized in-band `manifest.json` (checking `manifest.get("status", {}).get("outcome") or manifest.get("run", {}).get("outcome")` in `("completed", "failed", "interrupted", "ghost")` and no `.pubrun.lock`) -> `skipped_finalized` (zero adapter calls).
      - All other runs: build `candidate = candidate_from_run_dir(run_dir)`. If `candidate is None` (for example, an empty directory with neither `.pubrun.lock` nor `manifest.json`), record `unresolved` (zero adapter calls); otherwise add to the eligible candidate pool (lock-only runs, `outcome == "running"`, or `outcome == "crashed"` without `reconciliation.json`).
    - Iterate adapters from `(registry or get_default_registry()).list_adapters()` in `(priority, name)` order:
      - Select remaining eligible candidates where `adapter.can_handle(candidate)` is `True` (guarding `can_handle` exceptions into warnings). Skip `reconcile_batch` and omit the adapter from `adapters_used` when `handled` is empty.
      - Record `adapter.name` in `adapters_used` only when `adapter.reconcile_batch(handled)` is actually invoked, wrapping the call in a defensive `try/except` block (recording unexpected exceptions as non-fatal adapter errors/warnings without aborting remaining adapters or runs).
      - For each observation:
        - `terminal=True`: build the sidecar via `build_reconciliation_record(..., reconciled_at_utc=now_utc)` and persist via `write_reconciliation`. On `FileExistsError` (concurrent reconciler race), reload via `load_reconciliation(run_dir)`: if valid, record `already_reconciled`; if `None`, record `error` + warning without overwriting. Map `ReconciliationWriteError`, other `OSError`, or `ValueError` to `error` + warning. Remove the run from the remaining pool.
        - `terminal=False` and `status == "running"`: record `still_running` (write no sidecar) and remove from the remaining pool.
        - Otherwise: leave in the remaining pool so lower-priority adapters may resolve it.
    - Mark any candidate still remaining after all adapters as `unresolved` (write no sidecar).
  - Depends on: E-02
  - Expected outcome: `reconcile_runs` dispatches eligible runs across registered adapters in priority order, writes immutable `reconciliation.json` only for terminal outcomes, never mutates `manifest.json`, and degrades gracefully on adapter failures.
  - Execution state: performed

### Task group 4: Lightweight Linux `boot_id` and cgroup OOM baseline capture in `.pubrun.lock`

- [x] E-04 Add a lightweight, zero-subprocess Linux identity helper `_read_linux_lock_identity` to `src/pubrun/tracker.py` and invoke it from `Run._write_lock_file`:
  - Define module-level helper `_read_linux_lock_identity(proc_root: Path = Path("/proc"), cgroup_v2_root: Path = Path("/sys/fs/cgroup"), cgroup_v1_memory_root: Path = Path("/sys/fs/cgroup/memory"), *, platform_name: Optional[str] = None) -> Dict[str, Any]` using only modules already imported by `src/pubrun/tracker.py` (`os`, `sys`, `Path`) with zero subprocesses:
    - Return `{}` immediately when `(platform_name or sys.platform) != "linux"`.
    - Read `<proc_root>/sys/kernel/random/boot_id` (stripped non-empty string) into `"boot_id"`.
    - Parse `<proc_root>/self/cgroup` and validate every parsed relative cgroup path safely before joining: reject NUL bytes (`"\x00"`), reject any `".."` path component, strip leading `"/"` (`rel = raw_path.lstrip("/")`) so `Path(root) / rel` never discards `root`, and verify confinement with Python 3.8-compatible `os.path.commonpath([str(resolved_root), str(resolved_target)]) == str(resolved_root)`:
      - Prefer the cgroup v2 unified line (`0::<path>`): locate `<cgroup_v2_root>/<rel>/memory.events` (confined inside `cgroup_v2_root`, falling back to `<proc_root>/self/mountinfo` for a non-default `cgroup2` mount point if needed) and, when readable, record `"cgroup_version": 2`, `"cgroup_path": raw_path`, and parse integer `oom_kill` (`"cgroup_oom_kill_start"`) and `oom_group_kill` (`"cgroup_oom_group_kill_start"`).
      - Support hybrid cgroup v1+v2 Linux hosts: if no readable cgroup v2 `memory.events` was found (either because `0::` is absent or because memory accounting is mounted under cgroup v1), check the cgroup v1 `memory` controller line (`<id>:<controllers>:<path>` where `"memory"` is in `controllers.split(",")`), locate `<cgroup_v1_memory_root>/<rel>/memory.oom_control` (confined inside the mount root), and record `"cgroup_version": 1`, `"cgroup_path": raw_path`, and integer `oom_kill` (`"cgroup_oom_kill_start"`). If neither counter file is readable but `0::<path>` was parsed cleanly, still record `"cgroup_version": 2` and `"cgroup_path": raw_path` without counters.
    - Wrap all filesystem reads in defensive `try/except Exception` so unavailable or restricted `/proc` or `/sys/fs/cgroup` paths never raise or affect run startup.
  - In `Run._write_lock_file`, merge any keys returned by `_read_linux_lock_identity()` into `lock_data` before calling `_atomic_json_write`. Do NOT add `boot_id` or `cgroup_*` to `manifest.json`.
  - Depends on: none
  - Expected outcome: Linux runs record `boot_id` and cgroup OOM baseline counters in `.pubrun.lock` with zero subprocesses, zero new imports, and zero changes to `manifest.json`; macOS and Windows runs omit these fields cleanly.
  - Execution state: performed

### Task group 5: Core unit tests, schema conformance, and host-path import isolation

- [x] E-05 Create `tests/test_reconcile_core.py` and update `tests/test_report_subpackage_integrity.py`:
  - In `tests/test_report_subpackage_integrity.py`: add `"pubrun.reconcile"` to `_REPORT_ONLY_MODULES` so all six import modes (`auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal`) verify in fresh subprocesses that `import pubrun.<mode>` never imports `pubrun.reconcile` and never shadows the `pubrun.reconcile` subpackage.
  - In `tests/test_reconcile_core.py`, test observable behavior across all core invariants:
    - JSON Schema conformance and record builder validation: validate generated `reconciliation.json` records (both local-style and Slurm-style) against `schemas/reconciliation.schema.json` using `jsonschema.Draft202012Validator`; verify schema rejection of ISO string timestamps, `final: false`, unknown statuses, and unexpected top-level keys; and verify `build_reconciliation_record` rejects Python `bool` numeric values, `signal < 1`, `elapsed_seconds < 0`, non-dict `evidence`, falls back `started_at_utc` to `candidate.started_at_utc`, strips ANSI/control characters, applies heuristic secret redaction, and caps `detail` at `<= 500` characters even after `[REDACTED]` expansion.
    - Write-once immutability and symlink refusal: verify `write_reconciliation` creates `reconciliation.json` atomically, raises `FileExistsError` on a second write leaving original bytes untouched, rejects non-dict records with `ValueError`, rejects symlinked `reconciliation.json` (including dangling symlinks) and symlinked `run_dir` with `ReconciliationWriteError`, and falls back to `O_CREAT | O_EXCL` when `os.link` raises `EPERM`/`EXDEV`.
    - Non-mutation of `manifest.json` and engine edge cases: verify `reconcile_runs` leaves `manifest.json` Secure Hash Algorithm 256 (SHA-256) digest and bytes unchanged (and creates no `manifest.json` on lock-only runs), handles dangling symlinked `reconciliation.json` and symlinked `run_dir` as `error`, handles empty run directories (neither lock nor manifest) as `unresolved` with zero adapter calls, recognizes both `manifest["status"]["outcome"]` and `manifest["run"]["outcome"]` for `skipped_finalized`, and handles concurrent `FileExistsError` races (both valid reload -> `already_reconciled` and invalid reload -> `error`).
    - Pluggable adapter interface and priority dispatch: register two custom adapters with distinct priorities (`5` vs `15`), verify higher-priority adapter wins when it returns a terminal observation, verify fallthrough when it returns unresolved, verify `still_running` writes no sidecar, verify already-reconciled and in-band finalized runs make zero adapter calls, verify `adapters_used` lists only adapters whose `reconcile_batch` was invoked, verify adapter exceptions degrade to warnings without aborting other runs, and verify `load_entry_points` discovers a fake entry point and tolerates a broken entry point safely.
    - Startup `.pubrun.lock` Linux identity capture: using synthetic `proc_root` and `cgroup_v2_root` / `cgroup_v1_memory_root` trees under `tmp_path`, verify `_read_linux_lock_identity` extracts `boot_id`, cgroup v2 `memory.events` counters (with leading `/` in `/proc/self/cgroup`), cgroup v1 `memory.oom_control` counters, and hybrid cgroup v1+v2 fallback, rejects `..` path traversal and NUL bytes, returns `{}` on non-Linux platforms, and verifies `Run().stop()` never writes `boot_id` or `cgroup_*` into `manifest.json`.
    - Bare `import pubrun` host-path isolation: run a fresh subprocess executing `import pubrun; assert "pubrun.reconcile" not in sys.modules` (covering the root-import branch in `src/pubrun/__init__.py` alongside the six explicit mode imports in `tests/test_report_subpackage_integrity.py`).
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `tests/test_reconcile_core.py` and `tests/test_report_subpackage_integrity.py` pass with zero failures and zero skips.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `schemas/manifest.schema.json` uses JSON Schema Draft 2020-12 and defines `$defs.utc_datetime` as `{"type": "number"}` (POSIX epoch floats from `time.time()`).
- `src/pubrun/writer.py::_sanitize_json_value` and `_fsync_directory` provide strict RFC 8259 non-finite float sanitization and best-effort POSIX parent-directory fsync.
- `src/pubrun/capture/redaction.py::_redact_value_string_heuristics` provides standard-library heuristic redaction for free-text detail strings.
- `src/pubrun/tracker.py::Run._write_lock_file` writes `.pubrun.lock` atomically via `_atomic_json_write(..., durability="atomic")` at run startup without touching `manifest.json`.
- `tests/test_report_subpackage_integrity.py` enforces in fresh subprocesses across all six import modes (`auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal`) that CLI/report-only modules listed in `_REPORT_ONLY_MODULES` are never imported by `import pubrun.<mode>` and that every real subpackage under `pubrun/` remains importable as a module.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `RECON-01` | immutability; concurrency | High | Low (`new-module`) | Architect | Using write-once temp-file + `os.fsync` + `os.link` (with `O_CREAT \| O_EXCL` fallback) guarantees both atomic visibility and race-free immutability for `reconciliation.json` without ever touching `manifest.json`. |
| `RECON-02` | startup-overhead; privacy | Medium | Low (`lock-only`) | Red-Teamer | Recording `boot_id` and cgroup baseline counters in ephemeral `.pubrun.lock` (not `manifest.json`) avoids manifest schema churn, keeps `manifest.json` free of host/User Identifier (UID) cgroup paths, and adds zero subprocesses or imports on startup. |
| `RECON-03` | host-isolation | Medium | Low (`test-guard`) | Staff Engineer | Guarding `pubrun.reconcile` in `tests/test_report_subpackage_integrity.py::_REPORT_ONLY_MODULES` guarantees CLI-only reconciliation code never leaks onto the `import pubrun` runtime host path. |

## Proposed changes (ordered, validatable)

1. `E-01` (`schemas/reconciliation.schema.json`): Add the strict Draft 2020-12 JSON Schema for immutable `reconciliation.json` sidecars using POSIX epoch floats.
2. `E-02` (`src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/sidecar.py`, `src/pubrun/reconcile/__init__.py`): Implement the pluggable `ReconciliationAdapter` protocol, `AdapterRegistry` with entry-point discovery, and race-free write-once sidecar serialization/loading.
3. `E-03` (`src/pubrun/reconcile/engine.py`, `src/pubrun/reconcile/__init__.py`): Implement `candidate_from_run_dir` and `reconcile_runs` priority batch dispatch and `ReconciliationSummary`.
4. `E-04` (`src/pubrun/tracker.py`): Record optional zero-subprocess Linux `boot_id` and cgroup v1/v2 OOM baseline counters in `.pubrun.lock` only.
5. `E-05` (`tests/test_reconcile_core.py`, `tests/test_report_subpackage_integrity.py`): Add core contract, immutability, schema conformance, lock identity, and six-mode host-import isolation tests.

## Deferred / out of scope (with reason)

- Concrete `LocalReconciliationAdapter` (local Process Identifier (PID), `boot_id`, and Linux cgroup v1/v2 OOM evaluation) is implemented in sibling child `tchbgo` (Order 02) so local and Slurm adapters execute in parallel with disjoint `Scope-Paths`.
  - Carrier: tchbgo
- Concrete `SlurmReconciliationAdapter` (batched `squeue`/`sacct` `<= 200` IDs/call) is implemented in sibling child `9w4aqx` (Order 03) in parallel with `tchbgo`.
  - Carrier: 9w4aqx
- Wiring default adapters into `get_default_registry`, loading `reconciliation.json` in `src/pubrun/status.py`, and adding `pubrun status --reconcile` in `src/pubrun/__main__.py` are handled in child `rn56i7` (Order 04).
  - Carrier: rn56i7
- User-facing documentation updates and whole-Set verification are handled in child `xjcuxd` (Order 05).
  - Carrier: xjcuxd

## Scope check

- Over-scope: none. Every listed file directly delivers the core reconciliation contract, schema, immutable sidecar I/O, orchestration engine, Linux lock identity capture, or host-path isolation tests required by backlog item `iq836y`.
- Under-scope: none for Order 01. Built-in local and Slurm adapters, CLI integration, documentation sync, and whole-Set verification are explicitly assigned to children `tchbgo`, `9w4aqx`, `rn56i7`, and `xjcuxd`.

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_core.py tests/test_report_subpackage_integrity.py tests/test_status.py::TestLockFile -v`
2. `for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile src/pubrun/tracker.py || exit 1; done`

## Spec / documentation sync

N/A for Order 01. User-facing and technical documentation (`docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) is synchronized in child `xjcuxd` (Order 05) after CLI integration lands.

## Open questions

None. All JSON Schema conventions, atomic write helpers, redaction utilities, `.pubrun.lock` fields, and host-path import isolation rules are verified directly in `schemas/manifest.schema.json`, `src/pubrun/writer.py`, `src/pubrun/capture/redaction.py`, `src/pubrun/tracker.py`, and `tests/test_report_subpackage_integrity.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_core.py -v` output (including the schema conformance tests) confirming `schemas/reconciliation.schema.json` loads under `Draft202012Validator`, accepts valid local and Slurm records with POSIX epoch floats, and rejects ISO string timestamps, `final: false`, unknown statuses, and extra top-level keys.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_core.py tests/test_report_subpackage_integrity.py tests/test_status.py::TestLockFile -v
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_is_valid_draft_2020_12_and_accepts_local_and_slurm_records PASSED [  1%]
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>0] PASSED [  3%]
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>1] PASSED [  5%]
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>2] PASSED [  7%]
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>3] PASSED [  8%]
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>4] PASSED [ 10%]
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>5] PASSED [ 12%]
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>6] PASSED [ 14%]
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>7] PASSED [ 15%]
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>8] PASSED [ 17%]
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>9] PASSED [ 19%]
    ============================== 57 passed in 6.13s ==============================
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_core.py -v` output (including the sidecar, registry, immutability, and symlink tests) confirming write-once immutability (`FileExistsError` on duplicate write), symlink and dangling-symlink refusal, `O_CREAT | O_EXCL` fallback, bool/range validation, ANSI/secret redaction capped at `<= 500` characters, and `AdapterRegistry` priority sorting and entry-point discovery, plus pasted `python3 -m mypy src/pubrun/reconcile/base.py src/pubrun/reconcile/sidecar.py src/pubrun/reconcile/__init__.py` output with 0 errors.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_core.py tests/test_report_subpackage_integrity.py tests/test_status.py::TestLockFile -v
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_builder_rejects_bools_ranges_non_terminal_and_non_dict_evidence PASSED [ 21%]
    tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_builder_strips_ansi_control_redacts_secrets_and_caps_detail_after_redaction PASSED [ 22%]
    tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_once_immutability_and_load_roundtrip PASSED [ 24%]
    tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_rejects_non_dict_and_non_directory PASSED [ 26%]
    tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_and_load_refuse_symlinks_and_dangling_symlinks PASSED [ 28%]
    tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_falls_back_to_o_creat_o_excl_when_os_link_unsupported[1] PASSED [ 29%]
    tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_falls_back_to_o_creat_o_excl_when_os_link_unsupported[18] PASSED [ 31%]
    tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_load_reconciliation_rejects_invalid_payloads_safely PASSED [ 33%]
    tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_registry_validation_replace_unregister_and_entry_points PASSED [ 47%]
    ============================== 57 passed in 6.13s ==============================

    $ python3 -m mypy src/pubrun/reconcile/base.py src/pubrun/reconcile/sidecar.py src/pubrun/reconcile/__init__.py
    Success: no issues found in 3 source files
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_core.py -v` output (including the engine and `reconcile_runs` tests) confirming priority dispatch, fallthrough on unresolved, zero sidecar write on `still_running`, zero adapter calls on already-reconciled, in-band finalized (`status.outcome` and `run.outcome`), or empty directories, dangling-symlink and symlinked `run_dir` error handling, `FileExistsError` race reload handling, invoked-only `adapters_used`, graceful adapter error isolation, and zero `manifest.json` mutation, plus pasted `python3 -m mypy src/pubrun/reconcile/engine.py` output with 0 errors.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_core.py tests/test_report_subpackage_integrity.py tests/test_status.py::TestLockFile -v
    tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_manifest_never_mutated_and_lock_only_creates_no_manifest PASSED [ 35%]
    tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_priority_dispatch_fallthrough_still_running_and_adapters_used PASSED [ 36%]
    tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_already_reconciled_finalized_and_empty_dirs_make_zero_adapter_calls PASSED [ 38%]
    tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_handles_symlinked_run_dir_dangling_and_malformed_sidecars PASSED [ 40%]
    tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_handles_concurrent_file_exists_race_valid_and_invalid PASSED [ 42%]
    tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_isolates_adapter_exceptions_without_aborting PASSED [ 43%]
    tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_extracts_lock_manifest_and_legacy_slurm PASSED [ 45%]
    ============================== 57 passed in 6.13s ==============================

    $ python3 -m mypy src/pubrun/reconcile/engine.py
    Success: no issues found in 1 source file
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_core.py tests/test_status.py::TestLockFile -v` output (including the lock identity tests) confirming `.pubrun.lock` captures `boot_id` and cgroup v1/v2 (including hybrid v1+v2) OOM baseline counters on Linux with leading-`/` handling, path-traversal/NUL protection, and zero `manifest.json` changes, plus pasted `python3 -m mypy src/pubrun/tracker.py` output with 0 errors.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_core.py tests/test_report_subpackage_integrity.py tests/test_status.py::TestLockFile -v
    tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_cgroup_v2_and_boot_id_capture_with_leading_slash PASSED [ 49%]
    tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_cgroup_v1_and_hybrid_v1_v2_fallback PASSED [ 50%]
    tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_cgroup_v2_without_readable_counters_still_records_path PASSED [ 52%]
    tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_mountinfo_fallback_for_non_default_cgroup2_mount PASSED [ 54%]
    tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_path_traversal_and_nul_bytes_are_rejected PASSED [ 56%]
    tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_non_linux_platforms_return_empty_dict[darwin] PASSED [ 57%]
    tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_non_linux_platforms_return_empty_dict[win32] PASSED [ 59%]
    tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_run_lock_captures_linux_identity_and_never_writes_to_manifest PASSED [ 61%]
    tests/test_status.py::TestLockFile::test_lock_file_created_on_start PASSED [ 89%]
    tests/test_status.py::TestLockFile::test_lock_file_contains_expected_fields PASSED [ 91%]
    tests/test_status.py::TestLockFile::test_lock_file_removed_on_stop PASSED [ 92%]
    tests/test_status.py::TestLockFile::test_lock_file_removed_on_atexit_finalization PASSED [ 94%]
    tests/test_status.py::TestLockFile::test_lock_file_argv_is_redacted PASSED [ 96%]
    tests/test_status.py::TestLockFile::test_run_dir_created_with_0o700 PASSED [ 98%]
    tests/test_status.py::TestLockFile::test_ghost_mode_no_lock_file PASSED [100%]
    ============================== 57 passed in 6.13s ==============================

    $ python3 -m mypy src/pubrun/tracker.py
    Success: no issues found in 1 source file
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_core.py tests/test_report_subpackage_integrity.py -v` output showing zero failures and zero skips across all core tests (including the bare `import pubrun` subprocess isolation check) and all six import-mode host-path isolation checks, plus pasted `for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile src/pubrun/tracker.py || exit 1; done` output showing 0 errors across all three platforms.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_core.py tests/test_report_subpackage_integrity.py tests/test_status.py::TestLockFile -v
    tests/test_reconcile_core.py::TestHostPathImportIsolation::test_bare_import_pubrun_never_imports_pubrun_reconcile PASSED [ 63%]
    tests/test_reconcile_core.py::TestHostPathImportIsolation::test_reconcile_subpackage_exports_expected_public_api PASSED [ 64%]
    tests/test_report_subpackage_integrity.py::test_report_is_callable_and_subpackage_under_every_mode[auto] PASSED [ 66%]
    tests/test_report_subpackage_integrity.py::test_report_is_callable_and_subpackage_under_every_mode[noauto] PASSED [ 68%]
    tests/test_report_subpackage_integrity.py::test_report_is_callable_and_subpackage_under_every_mode[full] PASSED [ 70%]
    tests/test_report_subpackage_integrity.py::test_report_is_callable_and_subpackage_under_every_mode[nopatch] PASSED [ 71%]
    tests/test_report_subpackage_integrity.py::test_report_is_callable_and_subpackage_under_every_mode[noconsole] PASSED [ 73%]
    tests/test_report_subpackage_integrity.py::test_report_is_callable_and_subpackage_under_every_mode[minimal] PASSED [ 75%]
    tests/test_report_subpackage_integrity.py::test_no_mode_module_shadows_a_pubrun_subpackage[auto] PASSED [ 77%]
    tests/test_report_subpackage_integrity.py::test_no_mode_module_shadows_a_pubrun_subpackage[noauto] PASSED [ 78%]
    tests/test_report_subpackage_integrity.py::test_no_mode_module_shadows_a_pubrun_subpackage[full] PASSED [ 80%]
    tests/test_report_subpackage_integrity.py::test_no_mode_module_shadows_a_pubrun_subpackage[nopatch] PASSED [ 82%]
    tests/test_report_subpackage_integrity.py::test_no_mode_module_shadows_a_pubrun_subpackage[noconsole] PASSED [ 84%]
    tests/test_report_subpackage_integrity.py::test_no_mode_module_shadows_a_pubrun_subpackage[minimal] PASSED [ 85%]
    tests/test_report_subpackage_integrity.py::test_report_call_and_submodule_coexist_same_process PASSED [ 87%]
    ============================== 57 passed in 6.13s ==============================

    $ for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile src/pubrun/tracker.py || exit 1; done
    === mypy --platform linux ===
    Success: no issues found in 5 source files
    === mypy --platform win32 ===
    Success: no issues found in 5 source files
    === mypy --platform darwin ===
    Success: no issues found in 5 source files
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Modify only the eight paths listed in `Scope-Paths` (`schemas/reconciliation.schema.json`, `src/pubrun/reconcile/__init__.py`, `src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/sidecar.py`, `src/pubrun/reconcile/engine.py`, `src/pubrun/tracker.py`, `tests/test_reconcile_core.py`, `tests/test_report_subpackage_integrity.py`). Before any commit that touches a path outside `Scope-Paths`, pass `--scope-reason "<why>"` and `--scope-ack` (or `aw ipd amend-scope`) to declare the justified scope change rather than silently expanding scope.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit dw6l1p -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, run `aw ipd finalize dw6l1p` when executing directly in the main checkout; in a managed lane, leave finalization to the driver and report the completed work and evidence.
