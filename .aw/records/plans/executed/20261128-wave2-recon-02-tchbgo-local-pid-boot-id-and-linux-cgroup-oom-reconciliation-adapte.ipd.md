# IPD: Local PID, boot_id, and Linux cgroup OOM reconciliation adapter

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `iq836y` requires a pluggable local reconciliation adapter that verifies same-host Process Identifier (PID) liveness, detects host reboots via Linux `boot_id` (with `/proc/stat` `btime` fallback), and detects Linux control group (cgroup) Out of Memory (OOM) kills without mutating `manifest.json` or guessing about remote hosts.
- Scope: Implement `LocalReconciliationAdapter` in `src/pubrun/reconcile/local.py` using only the Python standard library and `pubrun.capture.liveness`, and add cross-platform behavioral unit tests in `tests/test_reconcile_local.py`.
- Scope-Paths: src/pubrun/reconcile/local.py, tests/test_reconcile_local.py
- Item-Dependencies: executed:dw6l1p
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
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

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: tchbgo verified (set wave2-recon, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004
- 2026-11-28 to-review (Antigravity): Authored review-ready child plan for Set wave2-recon from backlog item iq836y.
- 2026-11-28 draft (Antigravity): created.

## Goal

Provide `LocalReconciliationAdapter` under `src/pubrun/reconcile/local.py` so same-host unfinalized runs are reconciled accurately across live processes, host reboots (`boot_id` and `btime`), dead or recycled PIDs, and Linux cgroup v1/v2 OOM events, while refusing to guess on remote-host runs and never leaking raw host Universally Unique Identifiers (UUIDs) or User Identifier (UID)-bearing cgroup paths into `reconciliation.json`.

### Local reconciliation decision flow

The flowchart below shows how `LocalReconciliationAdapter` filters remote hosts, checks Linux `boot_id` and `/proc/stat` `btime` before PID liveness, distinguishes live processes from dead or recycled PIDs, and classifies Linux cgroup v1/v2 OOM kills while omitting raw UUIDs and cgroup paths.

```mermaid
flowchart TD
    IN["Candidate on current host"] --> BOOT{"Linux boot_id mismatch or started_at_utc < btime - 5s?"}
    BOOT -->|"Yes"| REBOOT["Terminal: status=crashed, reason=host_rebooted"]
    BOOT -->|"No / unavailable"| HASPID{"Valid positive integer PID (non-bool)?"}
    HASPID -->|"No"| UNRES["Unresolved (leave out of observations; emit warning)"]
    HASPID -->|"Yes"| PID{"is_pid_alive and is_same_process(pid, started_at_utc, raw_script)?"}
    PID -->|"Alive and matched"| RUN["Non-terminal: status=running, reason=process_alive (no sidecar)"]
    PID -->|"Dead or recycled PID"| CG{"Safe Linux cgroup_path available?"}
    CG -->|"Yes"| OOM{"cgroup oom_kill / oom_group_kill delta > 0 (or > 0 without baseline)?"}
    CG -->|"No / cgroup missing"| MISS["Terminal: status=crashed, reason=process_missing"]
    OOM -->|"Delta > 0"| OOM_HI["Terminal: status=crashed, reason=oom_killed, confidence=high, exit=137, signal=9"]
    OOM -->|"No baseline and count > 0"| OOM_MED["Terminal: status=crashed, reason=oom_killed, confidence=medium, exit=null, shared_caveat=True"]
    OOM -->|"No OOM increase"| MISS
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Local PID, `boot_id`, and cgroup OOM adapter

- [x] E-01 Create `src/pubrun/reconcile/local.py` implementing `LocalReconciliationAdapter` conforming to `pubrun.reconcile.base.ReconciliationAdapter`:
  - Use `from __future__ import annotations`, Python `>=3.8` standard-library typing, and zero third-party dependencies.
  - Set `name: str = "local"` and `priority: int = 20` (so `SlurmReconciliationAdapter` at priority `10` takes precedence when both apply).
  - Accept injectable dependencies in `__init__` for deterministic cross-platform testing:
    - `proc_root: Path = Path("/proc")`
    - `cgroup_v2_root: Path = Path("/sys/fs/cgroup")`
    - `cgroup_v1_memory_root: Path = Path("/sys/fs/cgroup/memory")`
    - `hostname_fn: Callable[[], str] = get_hostname`
    - `is_pid_alive_fn: Callable[[int], bool] = is_pid_alive`
    - `is_same_process_fn: Callable[..., bool] = is_same_process`
    - `platform_name: Optional[str] = None` (defaults to `sys.platform`)
  - Add small type-safe helpers `_valid_pid(pid: Any) -> Optional[int]` (returning `pid` only when `isinstance(pid, int) and not isinstance(pid, bool) and pid > 0`), `_valid_nonneg_int(value: Any) -> Optional[int]` (rejecting `bool` and negative values), and `_valid_finite_float(value: Any) -> Optional[float]` (rejecting `bool`, strings, and non-finite floats).
  - Implement `can_handle(self, candidate: ReconciliationCandidate) -> bool`:
    - Strip `candidate.hostname` when it is a string; return `False` when `candidate.hostname` is non-empty and differs from `(self._hostname_fn() or "").strip()` (never guess about remote-host PIDs or cgroups).
    - Return `True` when the host matches (or `candidate.hostname` is empty/`None`) AND (`_valid_pid(candidate.pid)` is not `None` OR `isinstance(candidate.boot_id, str) and bool(candidate.boot_id.strip())`).
  - Implement Linux boot-identity helpers (read-only, zero subprocesses):
    - `_read_current_boot_id() -> Optional[str]`: read `<proc_root>/sys/kernel/random/boot_id` when running on `"linux"`, returning stripped non-empty text or `None` on `OSError`.
    - `_read_current_boot_time_utc() -> Optional[float]`: scan `<proc_root>/stat` for `btime <seconds>` on `"linux"`, returning a finite Portable Operating System Interface (POSIX) epoch float or `None`.
  - Implement safe Linux cgroup OOM counter readers (read-only, zero subprocesses):
    - `_resolve_confined_cgroup_dir(root: Path, rel_path: str) -> Optional[Path]`: reject null bytes (`"\x00"`), backslashes (`"\\"`), and any `".."` path component; strip leading `"/"` (mapping root cgroup `"/"` or `""` cleanly to `root.resolve()`); resolve target relative to `root.resolve()`; and verify confinement with `os.path.commonpath([str(root_resolved), str(target_resolved)]) == str(root_resolved)` catching `(OSError, ValueError)` (Python 3.8 compatible; returns `None` on escape, different drive, or `OSError`).
    - `_find_cgroup_mount_from_mountinfo(cgroup_version: int) -> Optional[Path]`: parse `<proc_root>/self/mountinfo` by splitting each line on the `" - "` optional-fields separator (avoiding mis-indexing variable optional fields), unescaping `\040` spaces in the mount point (`pre_fields[4]`), and matching `post_fields[0] == "cgroup2"` (for v2) or `post_fields[0] == "cgroup"` with `"memory"` in `post_fields[2].split(",")` (for v1).
    - `_read_cgroup_oom_counters(cgroup_version: Optional[int], cgroup_path: Optional[str]) -> Optional[Dict[str, Optional[int]]]`:
      - Before opening any counter file (`memory.events` or `memory.oom_control`), verify `not counter_path.is_symlink()` and `counter_path.is_file()` so a symlinked counter file cannot escape the cgroup mount root.
      - Parse counter lines by exact whitespace-split key equality (`parts = line.split(); key = parts[0]`, never `startswith(...)`, so cgroup v1 `oom_kill_disable 1` is never misread as `oom_kill 1`).
      - For cgroup v2 (`cgroup_version in (2, None)`): read `<dir>/memory.events` under `cgroup_v2_root` (falling back to `_find_cgroup_mount_from_mountinfo(2)` when not found) and parse non-negative integer `oom`, `oom_kill`, and `oom_group_kill`.
      - For cgroup v1 (`cgroup_version == 1`): read `<dir>/memory.oom_control` under `cgroup_v1_memory_root` (falling back to `_find_cgroup_mount_from_mountinfo(1)` when not found) and parse exact key `oom_kill`.
      - Return `None` when the cgroup path is missing, already deleted, unreadable, or outside the mount root (never raise).
  - Depends on: none
  - Expected outcome: `src/pubrun/reconcile/local.py` implements `LocalReconciliationAdapter` with host filtering, `bool`-safe validation, boot-identity helpers, and path-confined cgroup v1/v2 OOM readers.
  - Execution state: performed

- [x] E-02 Implement `LocalReconciliationAdapter.reconcile_batch(self, candidates: Sequence[ReconciliationCandidate]) -> AdapterBatchResult` in `src/pubrun/reconcile/local.py`:
  - Read `current_hostname`, `current_boot_id`, and `current_boot_time_utc` at most once per batch call to avoid redundant `/proc` opens across many candidates.
  - Evaluate each candidate in deterministic order:
    0. **Direct-call host guard:** if `not self.can_handle(candidate)` (for example when a caller invokes `reconcile_batch` directly without pre-filtering), skip the candidate without touching local PIDs or cgroups.
    1. **Host reboot detection (before PID check, defeating PID recycling across reboots):**
       - Normalize `cand_boot_id = candidate.boot_id.strip() if isinstance(candidate.boot_id, str) and candidate.boot_id.strip() else None` and `cand_started = _valid_finite_float(candidate.started_at_utc)`.
       - If both `cand_boot_id` and `current_boot_id` are present and `cand_boot_id != current_boot_id`: emit `ReconciliationObservation(adapter="local", terminal=True, status="crashed", reason="host_rebooted", confidence="high", detail="Host rebooted since the run started (Linux boot_id changed).", ended_at_utc=None, evidence={...})`.
       - Else if (`cand_boot_id is None` or `current_boot_id is None`), `current_boot_time_utc is not None`, `cand_started is not None`, and `cand_started < current_boot_time_utc - 5.0`: emit `ReconciliationObservation(adapter="local", terminal=True, status="crashed", reason="host_rebooted", confidence="medium", detail="Host boot time is later than run start time (boot_id comparison unavailable).", ended_at_utc=None, evidence={...})`.
    2. **Same-host PID liveness and PID-recycling check:**
       - Resolve `pid = _valid_pid(candidate.pid)`. If `pid is None` (and reboot was not proved): leave candidate out of `observations` (unresolved) and append a clear warning.
       - Compute `pid_alive = bool(self._is_pid_alive_fn(pid))`.
       - If `pid_alive` and `cand_started is not None`: call `same = bool(self._is_same_process_fn(pid, cand_started, expected_script=candidate.raw_script))`; if `pid_alive` and `cand_started is None`, treat `same = True` conservatively; if `not pid_alive`, set `same = False` without calling `is_same_process_fn`.
       - If `pid_alive` and `same`: emit non-terminal `ReconciliationObservation(adapter="local", terminal=False, status="running", reason="process_alive", confidence="high", detail="Local process is still running on this host.", evidence={...})` so the engine writes no sidecar.
    3. **Dead or recycled PID -> Linux cgroup OOM classification:**
       - Attempt `_read_cgroup_oom_counters(candidate.cgroup_version, candidate.cgroup_path)` when on `"linux"` and `candidate.cgroup_path` is present.
       - Parse `start_kill = _valid_nonneg_int(candidate.cgroup_oom_kill_start)` and `start_group = _valid_nonneg_int(candidate.cgroup_oom_group_kill_start)`.
       - Compute `delta_kill = (current_oom_kill - start_kill) if (start_kill is not None and current_oom_kill is not None) else None` and `delta_group = (current_oom_group_kill - start_group) if (start_group is not None and current_oom_group_kill is not None) else None`.
       - If `(delta_kill is not None and delta_kill > 0)` or `(delta_group is not None and delta_group > 0)`:
         - Emit terminal `status="crashed"`, `reason="oom_killed"`, `confidence="high"`, `exit_code=137`, `signal=9`, `signal_name="SIGKILL"`, `ended_at_utc=None`, with `cgroup_shared_caveat=False` and recorded start/end/delta counters in `evidence`.
       - Else if `start_kill is None and start_group is None` and (`(current_oom_kill or 0) > 0` or `(current_oom_group_kill or 0) > 0`):
         - Emit terminal `status="crashed"`, `reason="oom_killed"`, `confidence="medium"`, `exit_code=None`, `signal=None`, `ended_at_utc=None`, with `cgroup_shared_caveat=True` and explicit detail stating that no startup baseline count was recorded so a shared cgroup may reflect an earlier OOM event.
       - Else (no cgroup available, cgroup removed, non-Linux host, or no OOM counter increase):
         - Emit terminal `status="crashed"`, `reason="process_missing"`, `confidence="high"`, `ended_at_utc=None`, noting whether the PID was absent or recycled.
  - Enforce privacy hygiene in `evidence`: store only structured booleans and counts (`pid`, `pid_alive`, `same_process`, `host_matched`, `boot_id_checked`, `boot_id_matched`, `boot_time_after_start`, `cgroup_version`, `cgroup_oom_checked`, `cgroup_oom_detected`, `cgroup_oom_kill_start`, `cgroup_oom_kill_end`, `cgroup_oom_kill_delta`, `cgroup_oom_group_kill_delta`, `cgroup_shared_caveat`). Never write raw `boot_id` UUID strings or raw UID-bearing `cgroup_path` strings into `evidence` or `detail`.
  - Depends on: E-01
  - Expected outcome: `LocalReconciliationAdapter.reconcile_batch` classifies reboots, live processes, recycled PIDs, cgroup v1/v2 OOM kills (both delta-confirmed and baseline-less shared-cgroup caveat), and dead processes deterministically without fabricating death timestamps or leaking host UUIDs or cgroup paths.
  - Execution state: performed

### Task group 2: Cross-platform unit tests for `LocalReconciliationAdapter`

- [x] E-03 Create `tests/test_reconcile_local.py` exercising all observable behaviors of `LocalReconciliationAdapter` (including integration with `reconcile_runs` and JSON Schema validation against `schemas/reconciliation.schema.json`):
  - Test `can_handle` and direct `reconcile_batch` guard: accepts matching hostname or empty hostname with positive non-`bool` PID; rejects mismatched remote hostname (both in `can_handle` and when passed directly to `reconcile_batch`); rejects missing/non-positive/`bool` PID (`pid=True`) without `boot_id`; leaves `pid=None` with matching `boot_id` unresolved with a warning.
  - Test Linux `boot_id` mismatch: even if `is_pid_alive_fn` and `is_same_process_fn` would return `True` (PID recycled after reboot), `boot_id` mismatch emits terminal `status="crashed"`, `reason="host_rebooted"`, `confidence="high"`, and omits the raw `boot_id` UUID from `evidence` and `detail`.
  - Test Linux `/proc/stat` `btime` fallback when `boot_id` is absent from a legacy `.pubrun.lock` (or unreadable in `proc_root`): emits `reason="host_rebooted"`, `confidence="medium"` when `started_at_utc < btime - 5.0`, does not trigger within the 5-second jitter window, and ignores non-finite/`bool` `started_at_utc` safely.
  - Test live process (`is_pid_alive=True`, `is_same_process=True`): returns `terminal=False`, `status="running"`, and `reconcile_runs` writes no `reconciliation.json`.
  - Test recycled PID (`is_pid_alive=True`, `is_same_process=False`): returns terminal `status="crashed"`, `reason="process_missing"` (or `oom_killed` if cgroup OOM delta > 0).
  - Test Linux cgroup v2 `memory.events` OOM delta (`cgroup_oom_kill_start=0`, current `oom_kill=1`): returns terminal `status="crashed"`, `reason="oom_killed"`, `confidence="high"`, `exit_code=137`, `signal=9`, `signal_name="SIGKILL"`, `cgroup_oom_kill_delta=1`, `cgroup_shared_caveat=False`, and omits the raw `cgroup_path` string from `evidence` and `detail`.
  - Test Linux cgroup v2 `oom_group_kill` delta (`cgroup_oom_group_kill_start=0`, current `oom_group_kill=1`): emits high-confidence `oom_killed`.
  - Test Linux cgroup v2 without baseline (`cgroup_oom_kill_start=None`, current `oom_kill=2`, and `oom_group_kill=1` alone): emits `reason="oom_killed"`, `confidence="medium"`, `exit_code=None`, `cgroup_shared_caveat=True`.
  - Test Linux cgroup v1 `memory.oom_control` (`oom_kill 1` vs baseline `0`): emits high-confidence `oom_killed`; also verify `oom_kill_disable 1` with `oom_kill 0` does NOT false-positive as `oom_killed`.
  - Test `/proc/self/mountinfo` non-default mount fallback (including variable optional fields before `" - "` and `\040`-escaped spaces).
  - Test cgroup path-traversal rejection (`../../etc/passwd`, null byte, backslash, symlinked `memory.events`) and missing/deleted transient cgroup directory: degrades safely to `reason="process_missing"` without reading outside the cgroup mount root.
  - Test non-Linux (`platform_name="darwin"` and `"win32"`): skips `/proc` and cgroup reads cleanly and classifies dead local PID as `reason="process_missing"`.
  - Test end-to-end persistence through `reconcile_runs` with a registry containing `LocalReconciliationAdapter`: verify written `reconciliation.json` validates against `schemas/reconciliation.schema.json`, contains finite POSIX epoch floats, and leaves `manifest.json` unchanged.
  - Depends on: E-01, E-02
  - Expected outcome: All tests in `tests/test_reconcile_local.py` pass with zero failures and zero skips on Linux, macOS, and Windows.
  - Execution state: performed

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
  - Carrier-Evidence: .aw/records/plans/executed/20261128-wave2-recon-03-9w4aqx-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md
- Registering `LocalReconciliationAdapter` in `get_default_registry()` and wiring `pubrun status --reconcile` are handled in child `rn56i7` (Order 04) once both adapters land.
  - Carrier: rn56i7
- Documentation updates and whole-Set verification are handled in child `xjcuxd` (Order 05).
  - Carrier: xjcuxd

## Scope check

- Over-scope: none. Only `src/pubrun/reconcile/local.py` and `tests/test_reconcile_local.py` are modified.
- Under-scope: none for Order 02. Core contract (`dw6l1p`), Slurm adapter (`9w4aqx`), CLI integration (`rn56i7`), and docs/verification (`xjcuxd`) are covered by sibling plans in Set `wave2-recon`.

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_local.py -v`
2. `for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile/local.py || exit 1; done`

## Spec / documentation sync

N/A for Order 02. Documentation sync across `docs/` and `README.md` is performed in child `xjcuxd` (Order 05).

## Open questions

None. Local liveness semantics (`is_pid_alive`, `is_same_process`, `get_hostname`) are verified in `src/pubrun/capture/liveness.py`, and the adapter contract and lock fields are fixed in prerequisite `dw6l1p`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_local.py -v` output confirming host filtering, `bool`/non-finite validation, cgroup path/symlink confinement, `mountinfo` fallback, exact v1 `oom_kill` parsing, and non-Linux safety, plus pasted `python3 -m mypy src/pubrun/reconcile/local.py` output with 0 errors.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_local.py -v
    collected 27 items
    tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_protocol_compliance_and_priority PASSED [  3%]
    tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_scalar_validators_reject_bools_and_non_finite PASSED [  7%]
    tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_can_handle_host_and_identity_rules PASSED [ 11%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v1_oom_control_exact_key_matching PASSED [ 70%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_mountinfo_fallback_with_optional_fields_and_escaped_spaces PASSED [ 74%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_root_cgroup_path_resolves_to_mount_root PASSED [ 77%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_traversal_symlinks_and_deleted_dir_degrade_safely PASSED [ 81%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_bool_cgroup_version_does_not_alias_cgroup_v1 PASSED [ 85%]
    tests/test_reconcile_local.py::TestNonLinuxPlatforms::test_non_linux_skips_proc_and_cgroup_reads[darwin] PASSED [ 88%]
    tests/test_reconcile_local.py::TestNonLinuxPlatforms::test_non_linux_skips_proc_and_cgroup_reads[win32] PASSED [ 92%]
    ============================== 27 passed in 2.66s ==============================

    $ python3 -m mypy src/pubrun/reconcile/local.py
    Success: no issues found in 1 source file
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_local.py -v` output confirming reboot detection (`boot_id` and `btime`), live-process non-persistence, recycled-PID detection, cgroup v1/v2 OOM delta and shared-cgroup caveat classification, direct `reconcile_batch` host guarding, and absence of raw `boot_id`/cgroup paths in emitted evidence.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_local.py -v
    collected 27 items
    tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_direct_reconcile_batch_guard_skips_remote_host PASSED [ 14%]
    tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_missing_pid_with_matching_boot_id_leaves_unresolved_with_warning PASSED [ 18%]
    tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_empty_batch_skips_hostname_lookup PASSED [ 22%]
    tests/test_reconcile_local.py::TestHostRebootDetection::test_boot_id_mismatch_beats_recycled_live_pid_and_hides_uuid PASSED [ 25%]
    tests/test_reconcile_local.py::TestHostRebootDetection::test_boot_id_mismatch_succeeds_even_without_pid PASSED [ 29%]
    tests/test_reconcile_local.py::TestHostRebootDetection::test_btime_fallback_triggers_outside_jitter_and_respects_5s_window PASSED [ 33%]
    tests/test_reconcile_local.py::TestHostRebootDetection::test_btime_fallback_when_proc_boot_id_unreadable PASSED [ 37%]
    tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_live_matching_process_emits_non_terminal_and_writes_no_sidecar PASSED [ 40%]
    tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_recycled_pid_without_oom_classifies_process_missing PASSED [ 44%]
    tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_recycled_pid_with_cgroup_oom_delta_classifies_oom_killed PASSED [ 48%]
    tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_dead_pid_does_not_call_is_same_process PASSED [ 51%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v2_oom_kill_delta_and_privacy_hygiene PASSED [ 55%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v2_oom_group_kill_delta_emits_high_confidence PASSED [ 59%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v2_without_baseline_emits_medium_confidence_with_caveat[oom 2\noom_kill 2\noom_group_kill 0\n] PASSED [ 62%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v2_without_baseline_emits_medium_confidence_with_caveat[oom 1\noom_kill 0\noom_group_kill 1\n] PASSED [ 66%]
    ============================== 27 passed in 2.66s ==============================
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted outputs from both commands in `## Required tests / validation` (full `python3 -m pytest tests/test_reconcile_local.py -v` showing zero failures and zero skips including schema validation of persisted `reconciliation.json` sidecars against `schemas/reconciliation.schema.json`, plus three-platform `mypy` on `linux`, `win32`, and `darwin` for `src/pubrun/reconcile/local.py` with 0 errors).
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_local.py -v
    collected 27 items
    tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_protocol_compliance_and_priority PASSED [  3%]
    tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_scalar_validators_reject_bools_and_non_finite PASSED [  7%]
    tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_can_handle_host_and_identity_rules PASSED [ 11%]
    tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_direct_reconcile_batch_guard_skips_remote_host PASSED [ 14%]
    tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_missing_pid_with_matching_boot_id_leaves_unresolved_with_warning PASSED [ 18%]
    tests/test_reconcile_local.py::TestProtocolAndHostFiltering::test_empty_batch_skips_hostname_lookup PASSED [ 22%]
    tests/test_reconcile_local.py::TestHostRebootDetection::test_boot_id_mismatch_beats_recycled_live_pid_and_hides_uuid PASSED [ 25%]
    tests/test_reconcile_local.py::TestHostRebootDetection::test_boot_id_mismatch_succeeds_even_without_pid PASSED [ 29%]
    tests/test_reconcile_local.py::TestHostRebootDetection::test_btime_fallback_triggers_outside_jitter_and_respects_5s_window PASSED [ 33%]
    tests/test_reconcile_local.py::TestHostRebootDetection::test_btime_fallback_when_proc_boot_id_unreadable PASSED [ 37%]
    tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_live_matching_process_emits_non_terminal_and_writes_no_sidecar PASSED [ 40%]
    tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_recycled_pid_without_oom_classifies_process_missing PASSED [ 44%]
    tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_recycled_pid_with_cgroup_oom_delta_classifies_oom_killed PASSED [ 48%]
    tests/test_reconcile_local.py::TestLivenessAndPidRecycling::test_dead_pid_does_not_call_is_same_process PASSED [ 51%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v2_oom_kill_delta_and_privacy_hygiene PASSED [ 55%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v2_oom_group_kill_delta_emits_high_confidence PASSED [ 59%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v2_without_baseline_emits_medium_confidence_with_caveat[oom 2\noom_kill 2\noom_group_kill 0\n] PASSED [ 62%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v2_without_baseline_emits_medium_confidence_with_caveat[oom 1\noom_kill 0\noom_group_kill 1\n] PASSED [ 66%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_v1_oom_control_exact_key_matching PASSED [ 70%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_mountinfo_fallback_with_optional_fields_and_escaped_spaces PASSED [ 74%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_root_cgroup_path_resolves_to_mount_root PASSED [ 77%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_cgroup_traversal_symlinks_and_deleted_dir_degrade_safely PASSED [ 81%]
    tests/test_reconcile_local.py::TestLinuxCgroupOomDetection::test_bool_cgroup_version_does_not_alias_cgroup_v1 PASSED [ 85%]
    tests/test_reconcile_local.py::TestNonLinuxPlatforms::test_non_linux_skips_proc_and_cgroup_reads[darwin] PASSED [ 88%]
    tests/test_reconcile_local.py::TestNonLinuxPlatforms::test_non_linux_skips_proc_and_cgroup_reads[win32] PASSED [ 92%]
    tests/test_reconcile_local.py::TestEndToEndPersistenceAndIsolation::test_reconcile_runs_persists_schema_valid_sidecars_and_preserves_manifest PASSED [ 96%]
    tests/test_reconcile_local.py::TestEndToEndPersistenceAndIsolation::test_host_path_import_isolation_and_no_autostart PASSED [100%]
    ============================== 27 passed in 2.66s ==============================

    $ for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile/local.py || exit 1; done
    Success: no issues found in 1 source file
    Success: no issues found in 1 source file
    Success: no issues found in 1 source file

    $ aw suite
    6 workers [3250 items]
    ======================= 3250 passed in 264.99s (0:04:24) =======================
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Declared scope covers the two paths listed in `Scope-Paths` (`src/pubrun/reconcile/local.py`, `tests/test_reconcile_local.py`). If an additional path must be edited to complete the task correctly, make the edit and justify it via `--scope-reason` at finalization (and acknowledge any declared-but-unmodified path via `--scope-ack`); stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit tchbgo -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, in a managed lane report completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize tchbgo`.
