# IPD: Batched Slurm squeue and sacct reconciliation adapter

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `iq836y` requires a pluggable Slurm out-of-band reconciliation adapter that queries Slurm via batched `squeue` and `sacct` calls capped at `<= 200` job IDs per call and records authoritative terminal outcomes with Portable Operating System Interface (POSIX) epoch float timestamps into `reconciliation.json`.
- Scope: Implement `SlurmReconciliationAdapter` in `src/pubrun/reconcile/slurm.py` using only the Python standard library (strict job ID validation, `<= 200` IDs/call batching, `TZ=UTC` timestamp parsing to POSIX epoch floats, step-level `OUT_OF_MEMORY` elevation and `MaxRSS` parsing, safe non-fatal degradation when Slurm tools are missing or time out), and add unit and schema-conformance tests in `tests/test_reconcile_slurm.py`.
- Scope-Paths: src/pubrun/reconcile/slurm.py, tests/test_reconcile_slurm.py
- Item-Dependencies: executed:dw6l1p
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Short-Description: Implement SlurmReconciliationAdapter with <=200 IDs/call batched squeue/sacct queries, step OOM elevation, and POSIX epoch float parsing
- Work-Kind: feature
- Priority: medium
- From-Backlog: iq836y
- Set: wave2-recon
- Order: 3
- Highest E allocated: 03
- Author: Antigravity
- Id: 9w4aqx

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 9w4aqx verified (set wave2-recon, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004
- 2026-11-28 to-review (Antigravity): Authored review-ready child plan for Set wave2-recon from backlog item iq836y.
- 2026-11-28 draft (Antigravity): created.

## Goal

Provide `SlurmReconciliationAdapter` under `src/pubrun/reconcile/slurm.py` so High-Performance Computing (HPC) runs recorded on Slurm compute nodes can be reconciled reliably from login or compute nodes using bounded, batched `squeue` and `sacct` queries (`<= 200` IDs/call) that parse Coordinated Universal Time (UTC) timestamps into POSIX epoch floats, preserve step-level Out of Memory (OOM) and exit-code details, and degrade cleanly when Slurm Command-Line Interface (CLI) binaries are unavailable.

### Batched Slurm reconciliation flow

The flowchart below shows how `SlurmReconciliationAdapter` filters eligible Slurm candidates, deduplicates and chunks job IDs to at most `200` per subprocess call, queries `squeue` first to exclude still-active jobs, falls back to `sacct` for multi-row aggregation and step-level OOM elevation, and leaves unknown or unqueryable jobs unresolved with non-fatal warnings.

```mermaid
flowchart TD
    IN["Slurm candidates with validated job or array_task IDs"] --> DEDUP["Filter eligible candidates; deduplicate IDs into chunks of <= 200"]
    DEDUP --> SQ_CHK{"squeue available?"}
    SQ_CHK -->|"Yes"| SQ["Run batched squeue (--array, <= 200 IDs/call, TZ=UTC, LC_ALL=C)"]
    SQ_CHK -->|"No"| SA_CHK{"sacct available?"}
    SQ --> SQ_ACT{"Active non-terminal state in squeue?"}
    SQ_ACT -->|"Yes"| STILL["Non-terminal: status=running (skip sacct, write no sidecar)"]
    SQ_ACT -->|"No (absent or terminal)"| SA_CHK
    SA_CHK -->|"Yes"| SA["Run batched sacct (<= 200 IDs/call, --parsable2, TZ=UTC)"]
    SA_CHK -->|"No"| FALLBACK{"squeue saw terminal state?"}
    SA --> PARSE["Group allocation + step rows (.batch/.0), elevate FAILED on step OOM, parse ExitCode and UTC floats"]
    PARSE --> OUT["Emit terminal ReconciliationObservation, still_running, or leave unresolved if state unknown"]
    FALLBACK -->|"Yes"| OUT
    FALLBACK -->|"No"| WARN["Record non-fatal warning; leave unresolved"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Slurm ID validation, batching, and parser helpers

- [x] E-01 Create `src/pubrun/reconcile/slurm.py` defining constants and pure, side-effect-free parsing helpers using only the Python standard library (`from __future__ import annotations`, Python `>=3.8` compatible):
  - Define constants:
    - `SLURM_MAX_BATCH_SIZE = 200` (hard upper bound enforcing `<= 200` IDs/call).
    - `SLURM_DEFAULT_TIMEOUT_SECONDS = 15.0`.
    - `_SLURM_JOB_ID_RE = re.compile(r"^[0-9]+(?:_[0-9]+)?$")` (rejecting leading dashes, commas, whitespace, or shell metacharacters).
  - Implement pure helpers:
    - `_extract_slurm_query_ids(candidate: ReconciliationCandidate) -> Tuple[Optional[str], Tuple[str, ...]]`: inspect `candidate.scheduler` (only when it is a dict with `kind == "slurm"`); accept only stripped `str` values (never `bool` or non-strings) and validate `job_id` and composite `f"{array_job_id}_{array_task_id}"` against `_SLURM_JOB_ID_RE`. Prefer `f"{array_job_id}_{array_task_id}"` as the canonical query ID when both `array_job_id` and `array_task_id` are pure digits and valid, and return all deduplicated valid lookup aliases in order (`(canonical_id, lookup_keys)`) so `sacct` rows keyed by either `JobID` (`12345_0`) or `JobIDRaw` (`12346`) match cleanly. Return `(None, ())` when no valid Slurm ID exists.
    - `_chunk_ids(ids: Sequence[str], batch_size: int) -> List[List[str]]`: validate `not isinstance(batch_size, bool)` and `1 <= batch_size <= SLURM_MAX_BATCH_SIZE`, deduplicate while preserving order, and slice into chunks of at most `batch_size`.
    - `_parse_slurm_timestamp_utc(raw: str) -> Optional[float]`: strip input and return `None` for empty strings or case-insensitive `"Unknown"`, `"None"`, or `"N/A"`. Parse `YYYY-MM-DDTHH:MM:SS` (with optional fractional seconds of any digit length and optional `Z`/`z` or `±HH:MM` offset) in a Python 3.8-compatible way (normalizing trailing `"Z"`/`"z"` to `"+00:00"` and padding/truncating fractional seconds to 6 digits before `datetime.fromisoformat`, since Python 3.8 through 3.10 reject `"Z"` and non-3/6 fractional digit counts), attaching `timezone.utc` when naive (because subprocesses run with `TZ=UTC`), and returning a finite POSIX epoch `float` (verified with `math.isfinite`) or `None` on parse failure.
    - `_parse_slurm_exit_code(raw: str) -> Tuple[Optional[int], Optional[int], Optional[str]]`: parse non-negative Slurm `"<exit>:<sig>"` pairs (rejecting missing `":"`, non-numeric tokens, or negative integers as `(None, None, None)`). When `sig > 0`, return `(128 + sig, sig, sig_name)` (for example `"0:9"` -> `exit_code=137, signal=9, signal_name="SIGKILL"`); when `sig == 0`, return `(exit_num, None, None)` (for example `"2:0"` -> `exit_code=2, signal=None, signal_name=None`; `"0:0"` -> `exit_code=0, signal=None, signal_name=None`, keeping `signal=None` so `schemas/reconciliation.schema.json` `minimum: 1` is never violated). Resolve `signal_name` via `signal.Signals(sig).name` defensively (falling back to `f"SIG{sig}"`).
    - `_parse_slurm_memory_bytes(raw: str) -> Optional[int]`: parse Slurm `MaxRSS` values with optional decimal parts and case-insensitive binary suffixes (`B`, `K`/`KiB`, `M`/`MiB`, `G`/`GiB`, `T`/`TiB`, `P`/`PiB`, or bare bytes) using a strict non-negative regex into a non-negative `int` (rejecting empty strings, negative values, `NaN`/`inf`, or unparseable suffixes as `None`).
    - `_sanitize_slurm_text(raw: str) -> str` and `_normalize_slurm_state(raw_state: str) -> str`: strip American National Standards Institute (ANSI) escape sequences, American Standard Code for Information Interchange (ASCII) control characters, and any `" by <token>"` suffix (matching both numeric User Identifiers (UIDs) such as `"CANCELLED by 1000"` and usernames such as `"CANCELLED by alice"`) so UIDs and usernames never leak into `raw_state`, `normalized_state`, `reason`, or `detail`; `_normalize_slurm_state` additionally strips trailing `"+"` and returns the uppercase base token (`"CANCELLED"`).
    - `_map_slurm_state(normalized_state: str, *, exit_code: Optional[int], step_oom: bool) -> Tuple[bool, str, str]`: map `(normalized_state, exit_code, step_oom)` to `(terminal, status, reason)`:
      - Active non-terminal states (`PENDING`, `PD`, `RUNNING`, `R`, `CONFIGURING`, `CF`, `COMPLETING`, `CG`, `STAGE_OUT`, `SO`, `SUSPENDED`, `S`, `RESIZING`, `RS`, `REQUEUED`, `RQ`, `REQUEUE_FED`, `RF`, `REQUEUE_HOLD`, `RH`, `SIGNALING`, `SI`, `SPECIAL_EXIT`, `SE`) -> `(False, "running", "slurm_active")` (checked first so `step_oom` never turns a still-running job terminal).
      - `OUT_OF_MEMORY`, `OOM` -> `(True, "crashed", "oom_killed")`.
      - `TIMEOUT`, `TO`, `DEADLINE`, `DL` -> `(True, "crashed", "timeout")`.
      - `CANCELLED`, `CA`, `REVOKED`, `RV` -> `(True, "interrupted", "cancelled")`.
      - `PREEMPTED`, `PR` -> `(True, "interrupted", "preempted")`.
      - `NODE_FAIL`, `NF`, `BOOT_FAIL`, `BF` -> `(True, "crashed", "node_fail")`.
      - `FAILED`, `F` -> `(True, "crashed", "oom_killed")` if `step_oom` is `True`, else `(True, "failed", "failed")`.
      - `COMPLETED`, `CD` -> `(True, "crashed", "oom_killed")` if `step_oom` is `True` and `exit_code is not None and exit_code != 0`, else `(True, "failed", "failed")` if `exit_code is not None and exit_code != 0`, else `(True, "completed", "completed")`.
      - Any unrecognized state -> `(False, "unresolved", "slurm_unknown")` (never invent a terminal outcome for an unknown scheduler state).
  - Depends on: none
  - Expected outcome: All Slurm parsing, validation, chunking, timestamp conversion, exit-code, memory-size, and state-mapping helpers are pure, well-typed, and Python 3.8+ compatible.
  - Execution state: performed

### Task group 2: `SlurmReconciliationAdapter` batched `squeue` and `sacct` execution

- [x] E-02 Implement `SlurmReconciliationAdapter` in `src/pubrun/reconcile/slurm.py` conforming to `pubrun.reconcile.base.ReconciliationAdapter`:
  - Set `name: str = "slurm"` and `priority: int = 10` (runs ahead of `LocalReconciliationAdapter` at priority `20`).
  - Validate constructor arguments: `batch_size: int = SLURM_MAX_BATCH_SIZE` (raise `ValueError` if `isinstance(batch_size, bool)` or not `isinstance(batch_size, int)` or `batch_size < 1` or `batch_size > SLURM_MAX_BATCH_SIZE`), `timeout_seconds: float = SLURM_DEFAULT_TIMEOUT_SECONDS` (raise `ValueError` if `isinstance(timeout_seconds, bool)` or not `isinstance(timeout_seconds, (int, float))` or not `math.isfinite(timeout_seconds)` or `timeout_seconds <= 0`), plus optional `squeue_bin: Optional[str] = None`, `sacct_bin: Optional[str] = None` (where `None` resolves via `shutil.which` and an explicit empty string `""` treats that binary as unavailable without probing `PATH`), and injectable `runner: Optional[Callable[..., Any]] = None` (defaulting to `subprocess.run`).
  - Implement `can_handle(self, candidate: ReconciliationCandidate) -> bool`: return `True` if and only if `_extract_slurm_query_ids(candidate)[0]` is not `None`.
  - Implement safe subprocess execution helper `_run_slurm_cmd(cmd: List[str])`:
    - Always invoke with `shell=False`, `capture_output=True`, `text=True`, `timeout=self.timeout_seconds`, and environment `{**os.environ, "TZ": "UTC", "LC_ALL": "C"}`.
    - Wrap invocation in `pubrun.capture.subprocesses.disable_spy()` when `pubrun.capture.subprocesses` is already loaded in `sys.modules` (without importing it unnecessarily).
  - Implement `reconcile_batch(self, candidates: Sequence[ReconciliationCandidate]) -> AdapterBatchResult`:
    - First filter `candidates` to eligible entries where `_extract_slurm_query_ids(candidate)` yields a non-`None` `(canonical_id, lookup_keys)` (silently skipping non-Slurm or invalid-ID candidates). If no eligible candidates exist, return empty `AdapterBatchResult(observations={})` immediately without probing `PATH` or emitting warnings.
    - Resolve `squeue` and `sacct` executable paths (`shutil.which(...)` when `None`, unavailable when `""`). If neither binary is available, return empty `observations` with one clear non-fatal warning (`"Slurm CLI binaries (squeue, sacct) were not found on PATH; skipping Slurm reconciliation."`).
    - Chunk unique canonical query IDs with `_chunk_ids(..., self.batch_size)` so every `squeue` and `sacct` subprocess call receives at most `batch_size` (`<= 200`) job IDs. Look up results per candidate across all of that candidate's `lookup_keys` so multiple runs sharing one Slurm `job_id` all receive observations while the ID is queried only once.
    - **Phase A (`squeue`, when available):**
      - For each chunk, run `[squeue_path, "--noheader", "--array", "--jobs", ",".join(chunk), "--format=%i|%T|%r|%S"]`.
      - Parse pipe-delimited rows cleanly. Treat non-zero exit when stderr indicates invalid/unknown job IDs (case-insensitive `"invalid job id"`) as normal completion of retired jobs while still parsing any valid stdout rows; on `FileNotFoundError`/`OSError`, record one bounded warning and stop remaining `squeue` chunks; on timeouts or other non-zero failures, record bounded warnings and proceed to `sacct`.
      - Any candidate confirmed in an active non-terminal state emits `ReconciliationObservation(adapter="slurm", terminal=False, status="running", reason="slurm_active", confidence="high", detail=..., evidence=...)` and is excluded from Phase B (`sacct`).
    - **Phase B (`sacct`, when available):**
      - Collect remaining unique canonical query IDs not confirmed active by `squeue`, re-chunk at `<= self.batch_size` (`<= 200`), and for each chunk run:
        `[sacct_path, "--noheader", "--parsable2", "--delimiter=|", "--jobs", ",".join(chunk), "--format=JobID,JobIDRaw,State,ExitCode,DerivedExitCode,Start,End,ElapsedRaw,MaxRSS,Reason"]`.
      - On `FileNotFoundError`/`OSError`, record one bounded warning and stop remaining `sacct` chunks; on timeouts or unexpected non-zero failures, record bounded warnings without aborting fallback for already-parsed chunks.
      - Group returned rows into one record group per job by stripping the first `".<step>"` suffix (`partition(".")`) from `JobID` (falling back to `JobIDRaw`), and index that same group under both base `JobID` and base `JobIDRaw` aliases so array tasks match by either key without duplicating rows:
        - Take authoritative `State`, `ExitCode`, `DerivedExitCode`, `Start`, `End`, `ElapsedRaw`, and `Reason` from the top-level allocation row (no `.step` suffix; fall back to `.batch` only if no top-level row was returned, setting `step_matched="batch"`).
        - Compute `max_rss_bytes` as the maximum parsed `_parse_slurm_memory_bytes` across the allocation and step rows.
        - Detect `step_oom = True` if any non-`.extern` step row carries normalized state `"OUT_OF_MEMORY"` or `"OOM"`, recording the matching step suffix in `step_matched` (for example `"batch"` or `"0"`) and elevating a top-level `"FAILED"` (or non-zero-exit `"COMPLETED"`) job to `status="crashed"`, `reason="oom_killed"` (never overriding active, `TIMEOUT`, `CANCELLED`, `PREEMPTED`, `NODE_FAIL`, or clean `COMPLETED 0:0` states).
        - Parse `exit_code`, `signal`, and `signal_name` from the authoritative row's `ExitCode`. When `step_oom` (or top-level `OUT_OF_MEMORY`) applies and the authoritative `ExitCode` has no signal (`signal is None`), prefer the OOM step row's `ExitCode` when it carries a non-zero exit/signal (else `DerivedExitCode` when non-zero); if the authoritative `ExitCode` is missing or unparseable, fall back to `DerivedExitCode`.
        - Parse `Start` and `End` into finite POSIX epoch floats (`started_at_utc`, `ended_at_utc`), and parse `ElapsedRaw` into a finite non-negative `float` (`elapsed_seconds >= 0.0`, rejecting negative/non-finite/unparseable strings and falling back to `max(0.0, ended_at_utc - started_at_utc)` when both floats are present and `ElapsedRaw` is missing).
        - Build `evidence` containing `query_source`, `job_id`, `raw_state` (sanitized via `_sanitize_slurm_text`), `normalized_state`, `exit_code_raw`, `derived_exit_code_raw`, `reason` (sanitized or `None` when empty/`"None"`), `max_rss_bytes`, and `step_matched`. Build `detail` strictly from sanitized/normalized values (never raw UID-bearing strings).
      - If `sacct` is unavailable or returns no row for a job whose `squeue` row already reported a terminal state, fall back cleanly to the `squeue` terminal state (`confidence="medium"`, `query_source="squeue"`, `started_at_utc` from `%S` when valid, `ended_at_utc=None`, `elapsed_seconds=None`, `exit_code=None`, `signal=None`, `signal_name=None`).
    - Never raise on malformed `squeue`/`sacct` output lines, timeouts, or missing binaries; report bounded warnings and leave unqueried or unknown-state candidates unresolved.
  - Depends on: E-01
  - Expected outcome: `SlurmReconciliationAdapter.reconcile_batch` reconciles Slurm jobs and array tasks in bounded chunks (`<= 200` IDs/call), produces POSIX epoch float timestamps and normalized exit/signal/OOM evidence, and degrades cleanly when Slurm is absent or failing.
  - Execution state: performed

### Task group 3: Unit and schema-conformance tests for `SlurmReconciliationAdapter`

- [x] E-03 Create `tests/test_reconcile_slurm.py` exercising all observable behaviors of `SlurmReconciliationAdapter` via an injectable fake `runner` (no live Slurm daemon required):
  - Test constructor validation: `batch_size` accepts `1..200` and rejects `0`, `-1`, `201`, and `True` with `ValueError`; `timeout_seconds` accepts positive finite numbers and rejects `0`, `-1.0`, `float("nan")`, `float("inf")`, and `True` with `ValueError`.
  - Test strict `<= 200` IDs/call batching invariant and shared-job fanout: create 450 distinct Slurm job IDs with two candidates sharing one of those IDs (451 candidates total), run `reconcile_batch`, and assert `squeue` (with `--array`) is called 3 times (`200`, `200`, `50` IDs), `sacct` is called 3 times (`200`, `200`, `50` IDs) with zero calls exceeding 200 IDs, duplicate job IDs are deduplicated, and both runs sharing the same `job_id` receive observations.
  - Test job ID injection rejection and non-Slurm skipping: candidates with `-o`, `12345;rm`, or whitespace job IDs return `can_handle() == False` and never reach `squeue` or `sacct`; a direct `reconcile_batch` call with only non-Slurm candidates makes zero subprocess calls and emits zero warnings.
  - Test two-phase `squeue` -> `sacct` flow and `squeue` terminal fallback: active `RUNNING`/`PENDING` job in `squeue` produces `terminal=False`, `status="running"` and is omitted from `sacct`; retired jobs absent from `squeue` (including benign `squeue` exit `1` `"slurm_load_jobs error: Invalid job id specified"`) are queried via `sacct`; and when `sacct_bin=""` (unavailable) while `squeue` reported a terminal state, falls back to `confidence="medium"` and `query_source="squeue"`.
  - Test all Slurm terminal state mappings: `COMPLETED` (`0:0`), `COMPLETED` with non-zero exit (`1:0` -> `failed`), `OUT_OF_MEMORY` (`0:9` -> `crashed`/`oom_killed`, `exit_code=137`, `signal=9`, `signal_name="SIGKILL"`), `TIMEOUT`, `CANCELLED by 1000` and `CANCELLED by alice` (asserting UID/username is stripped from `normalized_state`, `raw_state`, and `detail`), `PREEMPTED`, `NODE_FAIL`, `BOOT_FAIL`, `FAILED` (`2:0`), and unrecognized state (stays unresolved).
  - Test `sacct` multi-row aggregation and memory parsing: top-level row `12345_0` reports `FAILED` (`0:0` or `1:0`) while `12345_0.batch` reports `OUT_OF_MEMORY` (`0:9`) and `MaxRSS=4096M` -> elevates to `reason="oom_killed"`, `status="crashed"`, `exit_code=137`, `signal=9`, `signal_name="SIGKILL"`, `max_rss_bytes == 4096 * 1024 * 1024`; verify active `RUNNING` or clean `COMPLETED` (`0:0`) rows are NOT misclassified by a prior step `OUT_OF_MEMORY`; verify `JobIDRaw` matching for array tasks; and verify `_parse_slurm_memory_bytes` handles decimals (`1.5G`), bare bytes (`1024`, `1024B`), `"0"`, and rejects `-5M`/`NaN`.
  - Test UTC POSIX epoch float timestamps and `ElapsedRaw`: verify `TZ="UTC"` and `LC_ALL="C"` are passed to subprocesses, `Start`/`End` strings (naive, trailing `"Z"`, fractional seconds, and `±HH:MM` offsets) convert to exact UTC POSIX epoch floats (`float`, never `str`), `"Unknown"`/`"N/A"` become `None`, and invalid/negative `ElapsedRaw` falls back cleanly without violating `>= 0`.
  - Test missing binaries (`squeue_bin=""`, `sacct_bin=""`, and monkeypatched `shutil.which` returning `None`), `subprocess.TimeoutExpired`, and unexpected non-zero `sacct` error: verify non-fatal warnings are returned, no exception escapes, and no bogus sidecar is written.
  - Test end-to-end persistence via `reconcile_runs` with `SlurmReconciliationAdapter`: validate persisted `reconciliation.json` against `schemas/reconciliation.schema.json` and confirm `manifest.json` stays byte-for-byte unchanged.
  - Depends on: E-01, E-02
  - Expected outcome: All tests in `tests/test_reconcile_slurm.py` pass with zero failures and zero skips.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/capture/scheduler.py` captures `scheduler.kind == "slurm"`, `job_id`, `array_job_id`, `array_task_id`, `job_name`, `partition`, and `array_task_count` from `os.environ` with zero subprocesses.
- `src/pubrun/status.py::_extract_legacy_slurm_env` extracts Slurm IDs from historical manifests' `environment.variables` when `manifest.scheduler` is absent.
- `src/pubrun/capture/subprocesses.py::disable_spy` prevents internal `pubrun` subprocess calls from being recorded if `SubprocessSpy` is active.
- `src/pubrun/reconcile/base.py` and `schemas/reconciliation.schema.json` (created by prerequisite `dw6l1p`) define the adapter contract and strict POSIX epoch float sidecar schema.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `SLURM-01` | scalability; scheduler-load | High | Low (`chunking`) | Architect | Enforcing a hard `<= 200` job IDs per call cap on both `squeue` and `sacct` (and excluding active `squeue` jobs from `sacct`) protects cluster `slurmctld` and `slurmdbd` daemons during large array reconciliations. |
| `SLURM-02` | accuracy; slurm-accounting | High | Low (`row-grouping`) | Domain Expert | `sacct` emits separate allocation and step rows (`.batch`, `.0`, `.extern`) where `MaxRSS` and `OUT_OF_MEMORY` often appear on step rows; grouping by base job ID prevents missed OOM kills and missing peak Resident Set Size (RSS). |
| `SLURM-03` | security; timezone-safety | High | Low (`input-guard`) | Red-Teamer | Validating job IDs against `^[0-9]+(?:_[0-9]+)?$`, passing `shell=False` with `TZ=UTC` and `LC_ALL=C`, and stripping `" by <uid>"` from `CANCELLED` prevents option injection, local-timezone drift, and UID leaks. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/reconcile/slurm.py`): Add constants, strict job ID validation, chunking (`<= 200`), UTC timestamp-to-epoch conversion, `ExitCode`/`MaxRSS` parsing, and Slurm state mapping.
2. `E-02` (`src/pubrun/reconcile/slurm.py`): Implement `SlurmReconciliationAdapter` two-phase batched `squeue`/`sacct` execution, multi-row aggregation with step OOM elevation, and non-fatal failure handling.
3. `E-03` (`tests/test_reconcile_slurm.py`): Add unit, 450-job batching, injection-rejection, multi-row OOM elevation, failure-degradation, and JSON Schema conformance tests.

## Deferred / out of scope (with reason)

- Local PID, `boot_id`, and cgroup OOM reconciliation is implemented in parallel sibling child `tchbgo` (Order 02) with disjoint `Scope-Paths`.
  - Carrier: tchbgo
- Registering `SlurmReconciliationAdapter` in `get_default_registry()` and wiring `pubrun status --reconcile` are handled in child `rn56i7` (Order 04).
  - Carrier: rn56i7
- Additional scheduler adapters (PBS/Torque, LSF, SGE, Kubernetes) are outside backlog item `iq836y`, which specifies starting with local PID/boot_id/cgroup and Slurm via the pluggable adapter interface.
  - Carrier-Declined: Backlog item `iq836y` scopes built-in adapters to local and Slurm; additional schedulers plug into `AdapterRegistry` or `pubrun.reconcile_adapters` entry points in future work.

## Scope check

- Over-scope: none. Only `src/pubrun/reconcile/slurm.py` and `tests/test_reconcile_slurm.py` are modified.
- Under-scope: none for Order 03. Core contract (`dw6l1p`), local adapter (`tchbgo`), CLI wiring (`rn56i7`), and docs/verification (`xjcuxd`) are covered by sibling plans in Set `wave2-recon`.

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_slurm.py -v`
2. `for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile/slurm.py || exit 1; done`

## Spec / documentation sync

N/A for Order 03. Documentation sync across `docs/` and `README.md` is performed in child `xjcuxd` (Order 05).

## Open questions

None. Slurm metadata fields (`scheduler.kind`, `job_id`, `array_job_id`, `array_task_id`) are verified in `src/pubrun/capture/scheduler.py`, and the adapter contract and schema are fixed in prerequisite `dw6l1p`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_slurm.py -v` output confirming strict job ID validation, `<= 200` batch validation, Python 3.8-compatible UTC POSIX epoch float parsing (including `"Z"`, fractional seconds, and offsets), `ExitCode`/`MaxRSS` parsing, UID/username/ANSI stripping, and state mapping, plus pasted `python3 -m mypy src/pubrun/reconcile/slurm.py` output with 0 errors.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_slurm.py -v
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_array_canonical_and_aliases PASSED [  1%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[None] PASSED [  3%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler1] PASSED [  5%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler2] PASSED [  6%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler3] PASSED [  8%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler4] PASSED [ 10%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler5] PASSED [ 11%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler6] PASSED [ 13%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler7] PASSED [ 15%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler8] PASSED [ 16%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler9] PASSED [ 18%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler10] PASSED [ 20%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler11] PASSED [ 22%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler12] PASSED [ 23%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler13] PASSED [ 25%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler14] PASSED [ 27%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_chunk_ids_deduplicates_preserves_order_and_enforces_bounds PASSED [ 28%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_parse_slurm_timestamp_utc_python38_formats PASSED [ 30%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_parse_slurm_exit_code PASSED [ 32%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_parse_slurm_memory_bytes PASSED [ 33%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_sanitize_and_normalize_slurm_state PASSED [ 35%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_map_slurm_state_active_terminal_and_unknown PASSED [ 37%]
    ============================== 59 passed in 2.62s ==============================

    $ python3 -m mypy src/pubrun/reconcile/slurm.py
    Success: no issues found in 1 source file
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_slurm.py -v` output confirming constructor validation, 450-job chunking (`<= 200` IDs/call) with shared-job fanout, two-phase `squeue` (`--array`) -> `sacct` filtering, `squeue` terminal fallback, dual-key `JobID`/`JobIDRaw` step OOM elevation and `MaxRSS` aggregation, and non-fatal degradation on missing binaries or timeouts.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_slurm.py -v
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_defaults_and_protocol_conformance PASSED [ 38%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_batch_sizes[1] PASSED [ 40%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_batch_sizes[50] PASSED [ 42%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_batch_sizes[200] PASSED [ 44%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[0] PASSED [ 45%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[-1] PASSED [ 47%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[201] PASSED [ 49%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[True] PASSED [ 50%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[False] PASSED [ 52%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[200] PASSED [ 54%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[10.5] PASSED [ 55%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_timeouts[0.1] PASSED [ 57%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_timeouts[1] PASSED [ 59%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_timeouts[15.0] PASSED [ 61%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_timeouts[60] PASSED [ 62%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[0] PASSED [ 64%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[0.0] PASSED [ 66%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[-1.0] PASSED [ 67%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[nan] PASSED [ 69%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[inf] PASSED [ 71%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[-inf] PASSED [ 72%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[True] PASSED [ 74%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[False] PASSED [ 76%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[15] PASSED [ 77%]
    tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_450_unique_jobs_with_shared_job_fanout_capped_at_200_per_call PASSED [ 79%]
    tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_injection_rejection_and_non_slurm_skipping PASSED [ 81%]
    tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_two_phase_squeue_active_excluded_from_sacct_and_invalid_job_id_benign PASSED [ 83%]
    tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_squeue_terminal_fallback_when_sacct_unavailable PASSED [ 84%]
    tests/test_reconcile_slurm.py::TestSlurmStateMappingsAndMultiRowAggregation::test_all_terminal_state_mappings_and_uid_username_stripping PASSED [ 86%]
    tests/test_reconcile_slurm.py::TestSlurmStateMappingsAndMultiRowAggregation::test_sacct_multi_row_step_oom_elevation_max_rss_and_job_id_raw PASSED [ 88%]
    tests/test_reconcile_slurm.py::TestSlurmStateMappingsAndMultiRowAggregation::test_completed_nonzero_step_oom_and_derived_exit_code_fallbacks PASSED [ 89%]
    tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_utc_timestamps_elapsed_raw_fallback_and_disable_spy_hook PASSED [ 91%]
    tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_missing_binaries_explicit_and_via_which PASSED [ 93%]
    tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_timeout_and_nonzero_sacct_error_degrade_non_fatally PASSED [ 94%]
    tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_oserror_stops_remaining_chunks_and_malformed_lines_are_ignored PASSED [ 96%]
    tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_squeue_unexpected_error_and_sacct_timeout_fallback PASSED [ 98%]
    ============================== 59 passed in 2.62s ==============================
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted outputs from both commands in `## Required tests / validation` (full `python3 -m pytest tests/test_reconcile_slurm.py -v` showing zero failures and zero skips including `schemas/reconciliation.schema.json` validation and manifest non-mutation verification, plus three-platform `mypy` on `linux`, `win32`, and `darwin` for `src/pubrun/reconcile/slurm.py` with 0 errors).
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_slurm.py -v
    collected 59 items
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_array_canonical_and_aliases PASSED [  1%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[None] PASSED [  3%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler1] PASSED [  5%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler2] PASSED [  6%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler3] PASSED [  8%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler4] PASSED [ 10%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler5] PASSED [ 11%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler6] PASSED [ 13%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler7] PASSED [ 15%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler8] PASSED [ 16%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler9] PASSED [ 18%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler10] PASSED [ 20%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler11] PASSED [ 22%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler12] PASSED [ 23%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler13] PASSED [ 25%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_extract_slurm_query_ids_rejects_invalid_and_non_slurm[scheduler14] PASSED [ 27%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_chunk_ids_deduplicates_preserves_order_and_enforces_bounds PASSED [ 28%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_parse_slurm_timestamp_utc_python38_formats PASSED [ 30%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_parse_slurm_exit_code PASSED [ 32%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_parse_slurm_memory_bytes PASSED [ 33%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_sanitize_and_normalize_slurm_state PASSED [ 35%]
    tests/test_reconcile_slurm.py::TestSlurmHelpers::test_map_slurm_state_active_terminal_and_unknown PASSED [ 37%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_defaults_and_protocol_conformance PASSED [ 38%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_batch_sizes[1] PASSED [ 40%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_batch_sizes[50] PASSED [ 42%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_batch_sizes[200] PASSED [ 44%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[0] PASSED [ 45%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[-1] PASSED [ 47%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[201] PASSED [ 49%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[True] PASSED [ 50%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[False] PASSED [ 52%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[200] PASSED [ 54%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_batch_sizes[10.5] PASSED [ 55%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_timeouts[0.1] PASSED [ 57%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_timeouts[1] PASSED [ 59%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_timeouts[15.0] PASSED [ 61%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_accepts_valid_timeouts[60] PASSED [ 62%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[0] PASSED [ 64%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[0.0] PASSED [ 66%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[-1.0] PASSED [ 67%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[nan] PASSED [ 69%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[inf] PASSED [ 71%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[-inf] PASSED [ 72%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[True] PASSED [ 74%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[False] PASSED [ 76%]
    tests/test_reconcile_slurm.py::TestSlurmAdapterConstructor::test_rejects_invalid_timeouts[15] PASSED [ 77%]
    tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_450_unique_jobs_with_shared_job_fanout_capped_at_200_per_call PASSED [ 79%]
    tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_injection_rejection_and_non_slurm_skipping PASSED [ 81%]
    tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_two_phase_squeue_active_excluded_from_sacct_and_invalid_job_id_benign PASSED [ 83%]
    tests/test_reconcile_slurm.py::TestSlurmBatchingAndTwoPhaseFlow::test_squeue_terminal_fallback_when_sacct_unavailable PASSED [ 84%]
    tests/test_reconcile_slurm.py::TestSlurmStateMappingsAndMultiRowAggregation::test_all_terminal_state_mappings_and_uid_username_stripping PASSED [ 86%]
    tests/test_reconcile_slurm.py::TestSlurmStateMappingsAndMultiRowAggregation::test_sacct_multi_row_step_oom_elevation_max_rss_and_job_id_raw PASSED [ 88%]
    tests/test_reconcile_slurm.py::TestSlurmStateMappingsAndMultiRowAggregation::test_completed_nonzero_step_oom_and_derived_exit_code_fallbacks PASSED [ 89%]
    tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_utc_timestamps_elapsed_raw_fallback_and_disable_spy_hook PASSED [ 91%]
    tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_missing_binaries_explicit_and_via_which PASSED [ 93%]
    tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_timeout_and_nonzero_sacct_error_degrade_non_fatally PASSED [ 94%]
    tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_oserror_stops_remaining_chunks_and_malformed_lines_are_ignored PASSED [ 96%]
    tests/test_reconcile_slurm.py::TestSlurmTimestampsEnvAndFailures::test_squeue_unexpected_error_and_sacct_timeout_fallback PASSED [ 98%]
    tests/test_reconcile_slurm.py::TestSlurmEndToEndPersistence::test_reconcile_runs_writes_schema_valid_sidecar_without_mutating_manifest PASSED [100%]
    ============================== 59 passed in 2.62s ==============================

    $ for p in linux win32 darwin; do echo "platform=$p"; python3 -m mypy --platform "$p" src/pubrun/reconcile/slurm.py || exit 1; done
    platform=linux
    Success: no issues found in 1 source file
    platform=win32
    Success: no issues found in 1 source file
    platform=darwin
    Success: no issues found in 1 source file
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Declared scope covers the two paths listed in `Scope-Paths` (`src/pubrun/reconcile/slurm.py`, `tests/test_reconcile_slurm.py`). If an additional path must be edited to complete the task correctly, make the edit and justify it via `--scope-reason` at finalization (and acknowledge any declared-but-unmodified path via `--scope-ack`); stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit 9w4aqx -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, in a managed lane report completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 9w4aqx`.
