# IPD: Local PID, boot_id, and Linux cgroup OOM reconciliation adapter

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `iq836y` requires a pluggable local reconciliation adapter that verifies same-host Process Identifier (PID) liveness, detects host reboots via Linux `boot_id` (with `/proc/stat` `btime` fallback), and detects Linux control group (cgroup) Out of Memory (OOM) kills without mutating `manifest.json` or guessing about remote hosts.
- Scope: Implement `LocalReconciliationAdapter` in `src/pubrun/reconcile/local.py` using only the Python standard library and `pubrun.capture.liveness`, and add cross-platform behavioral unit tests in `tests/test_reconcile_local.py`.
- Scope-Paths: src/pubrun/reconcile/local.py, tests/test_reconcile_local.py
- Item-Dependencies: executed:dw6l1p
- Status: to-review
- Short-Description: Implement LocalReconciliationAdapter detecting host reboots, dead/recycled PIDs, and Linux cgroup v1/v2 OOM kills with unit tests
- Work-Kind: feature
- Priority: medium
- From-Backlog: iq836y
- Set: wave2-recon
- Order: 2
- Highest E allocated: 03
- Author: Antigravity
- Id: tchbgo

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (Antigravity): Authored review-ready child plan for Set wave2-recon from backlog item iq836y.
- 2026-11-28 draft (Antigravity): created.

## Goal

Provide `LocalReconciliationAdapter` under `src/pubrun/reconcile/local.py` so same-host unfinalized runs are reconciled accurately across live processes, host reboots (`boot_id` and `btime`), dead or recycled PIDs, and Linux cgroup v1/v2 OOM events, while refusing to guess on remote-host runs and never leaking raw host Universally Unique Identifiers (UUIDs) or User Identifier (UID)-bearing cgroup paths into `reconciliation.json`.

### Local reconciliation decision flow

```mermaid
flowchart TD
    IN["Candidate on current host"] --> BOOT{"Linux boot_id mismatch or started_at_utc < btime - 5s?"}
    BOOT -->|"Yes"| REBOOT["Terminal: status=crashed, reason=host_rebooted"]
    BOOT -->|"No / unavailable"| PID{"is_same_process(pid, started_at_utc, raw_script)?"}
    PID -->|"Alive and matched"| RUN["Non-terminal: status=running, reason=process_alive (no sidecar)"]
    PID -->|"Dead or recycled PID"| CG{"Safe Linux cgroup_path available?"}
    CG -->|"Yes"| OOM{"cgroup oom_kill delta > 0 (or > 0 without baseline)?"}
    CG -->|"No / cgroup missing"| MISS["Terminal: status=crashed, reason=process_missing"]
    OOM -->|"Delta > 0"| OOM_HI["Terminal: status=crashed, reason=oom_killed, confidence=high, exit=137, signal=9"]
    OOM -->|"No baseline and count > 0"| OOM_MED["Terminal: status=crashed, reason=oom_killed, confidence=medium, shared_caveat=True"]
    OOM -->|"No OOM increase"| MISS
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Local PID, `boot_id`, and cgroup OOM adapter

- [ ] E-01 Create `src/pubrun/reconcile/local.py` implementing `LocalReconciliationAdapter` conforming to `pubrun.reconcile.base.ReconciliationAdapter`:
  - Use `from __future__ import annotations`, Python `>=3.8` stdlib typing, and zero third-party dependencies.
  - Set `name: str = "local"` and `priority: int = 20` (so `SlurmReconciliationAdapter` at priority `10` takes precedence when both apply).
  - Accept injectable dependencies in `__init__` for deterministic cross-platform testing:
    - `proc_root: Path = Path("/proc")`
    - `cgroup_v2_root: Path = Path("/sys/fs/cgroup")`
    - `cgroup_v1_memory_root: Path = Path("/sys/fs/cgroup/memory")`
    - `hostname_fn: Callable[[], str] = get_hostname`
    - `is_pid_alive_fn: Callable[[int], bool] = is_pid_alive`
    - `is_same_process_fn: Callable[..., bool] = is_same_process`
    - `platform_name: Optional[str] = None` (defaults to `sys.platform`)
  - Implement `can_handle(self, candidate: ReconciliationCandidate) -> bool`:
    - Return `False` when `candidate.hostname` is non-empty and differs from `self._hostname_fn()` (never guess about remote-host PIDs or cgroups).
    - Return `True` when the host matches (or `candidate.hostname` is empty/None) AND (`candidate.pid` is a positive integer OR `candidate.boot_id` is non-empty).
  - Implement Linux boot-identity helpers (read-only, zero subprocesses):
    - `_read_current_boot_id() -> Optional[str]`: read `<proc_root>/sys/kernel/random/boot_id` when running on `"linux"`, returning stripped non-empty text or `None` on `OSError`.
    - `_read_current_boot_time_utc() -> Optional[float]`: scan `<proc_root>/stat` for `btime <seconds>` on `"linux"`, returning a finite Portable Operating System Interface (POSIX) epoch float or `None`.
  - Implement safe Linux cgroup OOM counter readers (read-only, zero subprocesses):
    - `_resolve_confined_cgroup_dir(root: Path, rel_path: str) -> Optional[Path]`: strip leading `/`, reject `..` components and NUL bytes, resolve target relative to `root.resolve()`, and verify confinement with `os.path.commonpath([str(root_resolved), str(target_resolved)]) == str(root_resolved)` (Python 3.8 compatible; returns `None` on escape or `OSError`).
    - `_read_cgroup_oom_counters(cgroup_version: Optional[int], cgroup_path: Optional[str]) -> Optional[Dict[str, Optional[int]]]`:
      - For cgroup v2 (`cgroup_version in (2, None)`): read `<dir>/memory.events` (checking default `cgroup_v2_root`, plus `<proc_root>/self/mountinfo` fallback when `cgroup_v2_root` does not contain the file) and parse integer `oom`, `oom_kill`, and `oom_group_kill`.
      - For cgroup v1 (`cgroup_version == 1`): read `<dir>/memory.oom_control` under `cgroup_v1_memory_root` (with `mountinfo` fallback) and parse integer `oom_kill`.
      - Return `None` when the cgroup path is missing, already deleted, unreadable, or outside the mount root (never raise).
  - Depends on: none
  - Expected outcome: `src/pubrun/reconcile/local.py` implements `LocalReconciliationAdapter` with host filtering, boot-identity helpers, and path-confined cgroup v1/v2 OOM readers.
  - Execution state: pending

- [ ] E-02 Implement `LocalReconciliationAdapter.reconcile_batch(self, candidates: Sequence[ReconciliationCandidate]) -> AdapterBatchResult` in `src/pubrun/reconcile/local.py`:
  - Read `current_boot_id` and `current_boot_time_utc` at most once per batch call to avoid redundant `/proc` opens across many candidates.
  - Evaluate each candidate in deterministic order:
    1. **Host reboot detection (before PID check, defeating PID recycling across reboots):**
       - If both `candidate.boot_id` and `current_boot_id` are present and `candidate.boot_id != current_boot_id`: emit `ReconciliationObservation(adapter="local", terminal=True, status="crashed", reason="host_rebooted", confidence="high", detail="Host rebooted since the run started (Linux boot_id changed).", ended_at_utc=None, evidence={...})`.
       - Else if `candidate.boot_id` is absent, `current_boot_time_utc` is present, `candidate.started_at_utc` is present, and `candidate.started_at_utc < current_boot_time_utc - 5.0`: emit `ReconciliationObservation(adapter="local", terminal=True, status="crashed", reason="host_rebooted", confidence="medium", detail="Host boot time is later than run start time (boot_id was not recorded in lock file).", ended_at_utc=None, evidence={...})`.
    2. **Same-host PID liveness and PID-recycling check:**
       - When `candidate.pid` is a positive integer:
         - Compute `pid_alive = bool(self._is_pid_alive_fn(candidate.pid))`.
         - If `pid_alive` and `candidate.started_at_utc is not None`: call `same = bool(self._is_same_process_fn(candidate.pid, candidate.started_at_utc, expected_script=candidate.raw_script))`; if `candidate.started_at_utc is None`, treat `same = pid_alive` conservatively.
         - If `pid_alive` and `same`: emit non-terminal `ReconciliationObservation(adapter="local", terminal=False, status="running", reason="process_alive", confidence="high", detail="Local process is still running on this host.", evidence={...})` so the engine writes no sidecar.
       - If `candidate.pid` is absent or non-positive (and reboot was not proved): leave candidate out of `observations` (unresolved) and append a clear warning.
    3. **Dead or recycled PID -> Linux cgroup OOM classification:**
       - Attempt `_read_cgroup_oom_counters(candidate.cgroup_version, candidate.cgroup_path)` when on `"linux"` and `candidate.cgroup_path` is present.
       - If baseline `candidate.cgroup_oom_kill_start` is present and `current_oom_kill - candidate.cgroup_oom_kill_start > 0` (or `cgroup_oom_group_kill_start` is present and `current_oom_group_kill - candidate.cgroup_oom_group_kill_start > 0`):
         - Emit terminal `status="crashed"`, `reason="oom_killed"`, `confidence="high"`, `exit_code=137`, `signal=9`, `signal_name="SIGKILL"`, `ended_at_utc=None`, with `cgroup_shared_caveat=False` and recorded start/end/delta counters in `evidence`.
       - Else if baseline is absent (`candidate.cgroup_oom_kill_start is None`) and `current_oom_kill > 0`:
         - Emit terminal `status="crashed"`, `reason="oom_killed"`, `confidence="medium"`, `exit_code=None`, `signal=None`, `ended_at_utc=None`, with `cgroup_shared_caveat=True` and explicit detail stating that no startup baseline count was recorded so a shared cgroup may reflect an earlier OOM event.
       - Else (no cgroup available, cgroup removed, non-Linux host, or no OOM counter increase):
         - Emit terminal `status="crashed"`, `reason="process_missing"`, `confidence="high"`, `ended_at_utc=None`, noting whether the PID was absent or recycled.
  - Enforce privacy hygiene in `evidence`: store only structured booleans and counts (`pid`, `pid_alive`, `same_process`, `host_matched`, `boot_id_checked`, `boot_id_matched`, `boot_time_after_start`, `cgroup_version`, `cgroup_oom_checked`, `cgroup_oom_detected`, `cgroup_oom_kill_start`, `cgroup_oom_kill_end`, `cgroup_oom_kill_delta`, `cgroup_oom_group_kill_delta`, `cgroup_shared_caveat`). Never write raw `boot_id` UUID strings or raw UID-bearing `cgroup_path` strings into `evidence` or `detail`.
  - Depends on: E-01
  - Expected outcome: `LocalReconciliationAdapter.reconcile_batch` classifies reboots, live processes, recycled PIDs, cgroup v1/v2 OOM kills (both delta-confirmed and baseline-less shared-cgroup caveat), and dead processes deterministically without fabricating death timestamps or leaking host UUIDs or cgroup paths.
  - Execution state: pending

### Task group 2: Cross-platform unit tests for `LocalReconciliationAdapter`

- [ ] E-03 Create `tests/test_reconcile_local.py` exercising all observable behaviors of `LocalReconciliationAdapter` (including integration with `reconcile_runs` and JSON Schema validation against `schemas/reconciliation.schema.json`):
  - Test `can_handle`: accepts matching hostname or empty hostname with positive PID; rejects mismatched remote hostname; rejects missing PID without `boot_id`.
  - Test Linux `boot_id` mismatch: even if `is_pid_alive_fn` and `is_same_process_fn` would return `True` (PID recycled after reboot), `boot_id` mismatch emits terminal `status="crashed"`, `reason="host_rebooted"`, `confidence="high"`, and omits the raw `boot_id` UUID from `evidence` and `detail`.
  - Test Linux `/proc/stat` `btime` fallback when `boot_id` is absent from a legacy `.pubrun.lock`: emits `reason="host_rebooted"`, `confidence="medium"` when `started_at_utc < btime - 5.0`, and does not trigger within the 5-second jitter window.
  - Test live process (`is_pid_alive=True`, `is_same_process=True`): returns `terminal=False`, `status="running"`, and `reconcile_runs` writes no `reconciliation.json`.
  - Test recycled PID (`is_pid_alive=True`, `is_same_process=False`): returns terminal `status="crashed"`, `reason="process_missing"`.
  - Test Linux cgroup v2 `memory.events` OOM delta (`cgroup_oom_kill_start=0`, current `oom_kill=1`): returns terminal `status="crashed"`, `reason="oom_killed"`, `confidence="high"`, `exit_code=137`, `signal=9`, `signal_name="SIGKILL"`, `cgroup_oom_kill_delta=1`, `cgroup_shared_caveat=False`, and omits the raw `cgroup_path` string from `evidence` and `detail`.
  - Test Linux cgroup v2 `oom_group_kill` delta (`cgroup_oom_group_kill_start=0`, current `oom_group_kill=1`): emits high-confidence `oom_killed`.
  - Test Linux cgroup v2 without baseline (`cgroup_oom_kill_start=None`, current `oom_kill=2`): emits `reason="oom_killed"`, `confidence="medium"`, `cgroup_shared_caveat=True`.
  - Test Linux cgroup v1 `memory.oom_control` (`oom_kill 1` vs baseline `0`): emits high-confidence `oom_killed`.
  - Test cgroup path-traversal rejection (`../../etc/passwd`) and missing/deleted transient cgroup directory: degrades safely to `reason="process_missing"` without reading outside the cgroup mount root.
  - Test non-Linux (`platform_name="darwin"` and `"win32"`): skips `/proc` and cgroup reads cleanly and classifies dead local PID as `reason="process_missing"`.
  - Test end-to-end persistence through `reconcile_runs` with a registry containing `LocalReconciliationAdapter`: verify written `reconciliation.json` validates against `schemas/reconciliation.schema.json`, contains finite POSIX epoch floats, and leaves `manifest.json` unchanged.
  - Depends on: E-01, E-02
  - Expected outcome: All tests in `tests/test_reconcile_local.py` pass with zero failures and zero skips on Linux, macOS, and Windows.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/capture/liveness.py` provides `is_pid_alive`, `is_same_process`, and `get_hostname` across Linux, macOS, and Windows using only the Python standard library.
- `src/pubrun/reconcile/base.py` (created by prerequisite `dw6l1p`) defines `ReconciliationCandidate`, `ReconciliationObservation`, `AdapterBatchResult`, and `ReconciliationAdapter`.
- `schemas/reconciliation.schema.json` (created by prerequisite `dw6l1p`) requires finite POSIX epoch floats for timestamps and forbids non-terminal writes (`final: true`).
- `pubrun` requires Python `>=3.8` compatibility (avoiding Python 3.9+ `Path.is_relative_to` in favor of `os.path.commonpath`).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `LOCAL-01` | correctness; pid-recycling | High | Low (`check-order`) | Skeptic | Checking `boot_id` (and `/proc/stat` `btime` fallback) before PID liveness prevents false `"running"` verdicts when a PID is recycled after a machine reboot. |
| `LOCAL-02` | accuracy; cgroup-oom | Medium | Low (`delta-check`) | Architect | Comparing current cgroup `memory.events` / `memory.oom_control` `oom_kill` against the `.pubrun.lock` startup baseline distinguishes an OOM during this run (`high`) from a pre-existing OOM in a shared cgroup (`medium` with explicit caveat). |
| `LOCAL-03` | security; privacy | Medium | Low (`path-confinement`) | Red-Teamer | Confining `cgroup_path` inside the cgroup mount root blocks traversal from forged lock files, and omitting raw `boot_id` UUIDs and UID-bearing cgroup paths from `reconciliation.json` keeps sidecars share-safe. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/reconcile/local.py`): Implement `LocalReconciliationAdapter` structure, host filtering, Linux `boot_id`/`btime` readers, and path-confined cgroup v1/v2 OOM readers.
2. `E-02` (`src/pubrun/reconcile/local.py`): Implement `reconcile_batch` decision logic (reboot -> liveness -> cgroup OOM -> dead/missing) with privacy-clean evidence.
3. `E-03` (`tests/test_reconcile_local.py`): Add comprehensive cross-platform unit and schema-validated integration tests.

## Deferred / out of scope (with reason)

- Batched Slurm `squeue`/`sacct` reconciliation is implemented in parallel sibling child `9w4aqx` (Order 03) with disjoint `Scope-Paths`.
  - Carrier: 9w4aqx
- Registering `LocalReconciliationAdapter` in `get_default_registry()` and wiring `pubrun status --reconcile` are handled in child `rn56i7` (Order 04) once both adapters land.
  - Carrier: rn56i7
- Documentation updates and whole-Set verification are handled in child `xjcuxd` (Order 05).
  - Carrier: xjcuxd

## Scope check

- Over-scope: none. Only `src/pubrun/reconcile/local.py` and `tests/test_reconcile_local.py` are modified.
- Under-scope: none for Order 02. Core contract (`dw6l1p`), Slurm adapter (`9w4aqx`), CLI integration (`rn56i7`), and docs/verification (`xjcuxd`) are covered by sibling plans in Set `wave2-recon`.

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_local.py -v`
2. `python3 -m mypy src/pubrun/reconcile/local.py`

## Spec / documentation sync

N/A for Order 02. Documentation sync across `docs/` and `README.md` is performed in child `xjcuxd` (Order 05).

## Open questions

None. Local liveness semantics (`is_pid_alive`, `is_same_process`, `get_hostname`) are verified in `src/pubrun/capture/liveness.py`, and the adapter contract and lock fields are fixed in prerequisite `dw6l1p`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_local.py -k "can_handle or traversal or non_linux" -v` output confirming host filtering, cgroup path confinement, and non-Linux safety, plus pasted `python3 -m mypy src/pubrun/reconcile/local.py` output with 0 errors.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_local.py -k "boot_id or btime or alive or recycled or oom" -v` output confirming reboot detection, live-process non-persistence, recycled-PID detection, cgroup v1/v2 OOM delta and shared-cgroup caveat classification, and absence of raw `boot_id`/cgroup paths in emitted evidence.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_local.py -v` full run output showing zero failures and zero skips, including schema validation of persisted `reconciliation.json` sidecars against `schemas/reconciliation.schema.json`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Modify only the two paths listed in `Scope-Paths` (`src/pubrun/reconcile/local.py`, `tests/test_reconcile_local.py`). Do not expand scope; if additional edits appear necessary, STOP and report.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit tchbgo -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, finalize the plan through `aw ipd finalize tchbgo` (or report completed work and evidence so the runner finalizes the transition in a managed lane).
