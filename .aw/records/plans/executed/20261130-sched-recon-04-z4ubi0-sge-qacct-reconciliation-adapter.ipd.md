# IPD: SGE qacct reconciliation adapter

- Date: 2026-11-30
- Kind: child
- Concern: A Sun Grid Engine (SGE) job killed by a resource limit or by `qdel` exits without running `pubrun` finalization, so its run stays `running` in `pubrun status`. Backlog item `fw6yj1` asks for an out-of-band adapter that reads the outcome from `qacct`.
- Scope: Add `SgeReconciliationAdapter` in `src/pubrun/reconcile/sge.py`. It runs one `qacct -j <job_number>` call per distinct job number (at most 200 calls per reconciliation pass) through the shared helpers from `nayeq7`, parses the accounting records, maps `failed` and `exit_status` to a reconciliation observation, and caps every terminal verdict at `medium` confidence. Add `tests/test_reconcile_sge.py`, which drives the adapter with a fake `runner` and fixture output. Registration in the default registry belongs to child `6010qd`.
- Scope-Paths: src/pubrun/reconcile/sge.py, tests/test_reconcile_sge.py
- Item-Dependencies: executed:nayeq7
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: low
- From-Backlog: fw6yj1
- Set: sched-recon
- Order: 4
- Highest E allocated: 03
- Author: Claude Opus 5.5
- Id: z4ubi0

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: z4ubi0 verified (set sched-recon, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-005
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Let `pubrun status --reconcile` close out SGE runs that died without finalizing. The adapter reads `qacct` accounting records in Coordinated Universal Time (UTC) for Son of Grid Engine, Open Grid Scheduler, and Univa or Altair Grid Engine, writes a `reconciliation.json` sidecar for each finished task, and leaves the run unresolved whenever the record is missing, ambiguous, or describes a task that SGE will run again.

`qacct` differs from `qstat` and `bjobs` in three ways that shape this plan:

- It accepts one job number per call and scans the whole accounting file each time. The adapter therefore makes one call per distinct job number, caps the number of calls, and stops after the first timeout.
- It records a task only after the task ends. A running task has no record, so the adapter leaves it unresolved instead of reporting `running`.
- One job number can have several records: one per array task, one per rerun, and records from an older job with a reused number.

### SGE reconciliation flow

```mermaid
flowchart TD
    IN["Candidates with scheduler.kind == sge"] --> ID{"Valid SGE job number?"}
    ID -->|"No"| SKIP["Skip (can_handle is False)"]
    ID -->|"Yes"| BIN{"qacct found?"}
    BIN -->|"No"| W1["One warning; leave all unresolved"]
    BIN -->|"Yes"| CAP{"Distinct job numbers within max_queries?"}
    CAP -->|"Over the cap"| W4["One warning; extra jobs unresolved"]
    CAP -->|"Within the cap"| CALL["qacct -j number, one call per job number, TZ=UTC, LC_ALL=C"]
    CALL -->|"Timeout or OSError"| W5["Bounded warning; stop; remaining jobs unresolved"]
    CALL -->|"Non-zero error (not 'not found')"| W6["Bounded warning; leave job unresolved"]
    CALL -->|"job id not found"| UNR["Unresolved (running, not yet accounted, or purged)"]
    CALL -->|"Records"| PICK{"Select task record fitting run start time"}
    PICK -->|"All fail start-time guard"| W7["Bounded reuse warning; unresolved"]
    PICK -->|"None, tied, or missing end_time"| UNR
    PICK -->|"Unique or latest by end_time"| RERUN{"failed is 24 or 25, or missing required fields?"}
    RERUN -->|"Yes"| UNR2["Unresolved (rescheduled or incomplete record)"]
    RERUN -->|"No"| MAP["Map failed and exit_status; confidence medium"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: SGE ID, record parsing, and state helpers

- [x] E-01 Create `src/pubrun/reconcile/sge.py` (module docstring, `from __future__ import annotations`, standard library only, Python 3.8 compatible typing, never importing `pubrun.core`) with these module-level helpers. Import shared helpers from `src/pubrun/reconcile/_scheduler_cli.py` (added by `nayeq7`); do not copy them.
  - `_SGE_JOB_ID_RE = re.compile(r"\A[0-9]{1,20}\Z")`, `_SGE_TASK_ID_RE = re.compile(r"\A[0-9]{1,10}\Z")`, and `_SGE_LEADING_INT_RE = re.compile(r"\A([0-9]{1,10})(?:\Z|[\s:])")`.
  - `_sge_query(candidate) -> Optional[Tuple[str, Optional[str]]]`. Call `scheduler_ids(candidate, "sge")`. Return `None` when `job_id` does not match `_SGE_JOB_ID_RE`. Return `(job_id, str(int(array_task_id)))` when `array_task_id` matches `_SGE_TASK_ID_RE` (American Standard Code for Information Interchange (ASCII) digits only), otherwise `(job_id, None)`.
  - `_parse_qacct_records(stdout: str) -> List[Dict[str, str]]`. Return `[]` if `stdout` is not a `str`. Split the text into lines. Treat a line that, after stripping, is 3 or more characters long and consists only of `=` as a record separator (flushing the current record if non-empty). For each other non-empty stripped line, split at most once on whitespace (`stripped.split(None, 1)`) into a lower-case key and a stripped value (treating a single-token blank-value line as `""`, never raising `ValueError`). Keep the first value when a key repeats inside one record. Flush the final record at end of input, and return the records that contain a non-empty `jobnumber` key, in output order.
  - `_parse_sge_int(raw: Any) -> Optional[int]`. Return `None` when `raw` is not a `str`. Strip `raw` and match `_SGE_LEADING_INT_RE` to return the leading non-negative integer of text such as `"100 : assumedly after job"`, `"100: assumedly after job"`, or `"0"`, rejecting negative numbers, leading `+`, trailing letters (`"100abc"`), and non-ASCII digits. Return `None` when it does not match.
  - `_is_not_found_only_stderr(stderr: str) -> bool`. Collect non-empty stripped lines of `stderr` and return `bool(lines) and all("not found" in line.lower() for line in lines)` (never `True` on empty `stderr` or on a multi-line fatal error that also contains a non-matching line).
  - `_sge_record_task(record: Mapping[str, Any]) -> Optional[str]`. Return `"invalid"` if `record` is not a `Mapping`. Read `record.get("taskid")`. Return `None` when `taskid` is `None` or is a string whose stripped value is `"undefined"` (any case). When it is a string whose stripped value matches `_SGE_TASK_ID_RE`, return `str(int(stripped))`. Return the sentinel string `"invalid"` otherwise, so the record never matches.
  - `_select_sge_record(records, job_id, task_id, started_at_utc) -> Tuple[Optional[Dict[str, str]], Optional[str]]`, returning `(record, warning)`:
    1. Keep records whose stripped `jobnumber` equals `job_id` and whose `_sge_record_task` equals `task_id`.
    2. Drop records for which `start_time_matches(started_at_utc, start, end)` is `False`, using `parse_scheduler_timestamp_utc` on `start_time` and `end_time`. When this removes every record and at least one was removed, return `(None, "SGE job <job_id> accounting does not match the run start time; the job ID may have been reused.")`.
    3. Return `(remaining[0], None)` when one record is left. When several are left, parse `end_time` on each: return `(None, None)` if any remaining record has no parsable `end_time`, or if more than one record shares the greatest parsed `end_time`; otherwise return `(latest_record, None)`.
  - `_SGE_RERUN_FAILED_CODES = frozenset({24, 25})`, `_SGE_LIMIT_FAILED_CODE = 37`, and `_SGE_FAILED_DESCRIPTIONS`, a dictionary of the `failed` codes listed in research `f13s5j` to short descriptions, used only in `detail`.
  - `_map_sge_outcome(failed: Optional[int], exit_status: Optional[int]) -> Tuple[bool, str, str, Optional[int], Optional[int], Optional[str]]`, returning `(terminal, status, reason, exit_code, signal, signal_name)`:
    - Treat any `bool` value for `failed` or `exit_status` as `None`.
    - `failed is None` gives `(False, "unresolved", "sge_no_failed_field", None, None, None)`.
    - `failed` in `_SGE_RERUN_FAILED_CODES` gives `(False, "unresolved", "sge_rescheduled", None, None, None)`.
    - `failed == 0` and `exit_status == 0` gives `(True, "completed", "completed", 0, None, None)`.
    - `failed == 0` and `exit_status is None` gives `(False, "unresolved", "sge_no_exit_status", None, None, None)`.
    - For any other case, compute `fields = signal_exit_fields(exit_status - 128)` when `exit_status` is a non-`bool` `int` from 129 to 192, else `None`:
      - When `fields` is not `None`, return `(True, "crashed", "failed", exit_status, sig, name)`.
      - When `failed` is `37` or `100`, return `(True, "crashed", "failed", exit_status, None, None)`. These codes mean the job was stopped after it started, but `qacct` does not say whether a memory limit, a run-time limit, or `qdel` stopped it.
      - Otherwise return `(True, "failed", "failed", exit_status, None, None)`.
  - Depends on: none
  - Expected outcome: Each helper returns the stated value for each listed input.
  - Execution state: performed

### Task group 2: `SgeReconciliationAdapter`

- [x] E-02 Add `class SgeReconciliationAdapter` to `src/pubrun/reconcile/sge.py`, conforming to `src/pubrun/reconcile/base.py::ReconciliationAdapter`:
  - Class attributes `name: str = "sge"` and `priority: int = 13`. The priority places SGE after `slurm` (10), `pbs` (11), and `lsf` (12) and before `local` (20).
  - Constructor `__init__(self, max_queries: int = SCHED_MAX_BATCH_SIZE, timeout_seconds: float = SCHED_DEFAULT_TIMEOUT_SECONDS, qacct_bin: Optional[str] = None, runner: Optional[Callable[..., Any]] = None)`. Validate `max_queries` with `validate_batch_size` and `timeout_seconds` with `validate_timeout_seconds`, storing `self.max_queries` and `self.timeout_seconds`. Default `runner` to `subprocess.run`.
  - `can_handle(candidate)` returns `_sge_query(candidate) is not None`.
  - `reconcile_batch(candidates)`:
    1. Collect `(candidate, (job_id, task_id))` pairs. Return an empty `AdapterBatchResult` with no warning, and without searching `PATH`, when no candidate is eligible.
    2. Resolve `qacct` with `resolve_binary(qacct_bin, "qacct")`. When it is `None`, return one warning: `"SGE qacct was not found on PATH; skipping SGE reconciliation."`.
    3. Build the environment with `build_scheduler_env()`. Strip no `SGE_*` variable, because `SGE_ROOT` and `SGE_CELL` tell `qacct` where the accounting file is.
    4. Create one `warnings = BoundedWarnings("qacct")` for the entire batch (routing every cap, subprocess, and record-selection warning through it). Take the distinct job numbers in first-seen order with `list(dict.fromkeys(job_ids))`. Query at most `self.max_queries` of them. When there are more, add one warning `"Skipped <N> SGE job(s) beyond the limit of <max_queries> qacct calls per reconciliation pass."` and leave those runs unresolved.
    5. Initialize `records_by_job: Dict[str, List[Dict[str, str]]] = {}`. For each job number up to `self.max_queries`, run `[qacct, "-j", job_number]` with `run_scheduler_cmd`:
       - On `OSError` (including `FileNotFoundError`), add one sanitized warning and stop all remaining queries.
       - On `subprocess.TimeoutExpired`, add one warning naming the timeout and stop all remaining queries. A slow call means a large accounting file, so later calls would be slow too.
       - Coerce non-string `stdout` or `stderr` attributes on the returned process object to `""`.
       - When `returncode` is not `0` and `_is_not_found_only_stderr(stderr)` is `True`, leave the job's runs unresolved with no warning. A running task, a task not yet written to the accounting file, and a purged job all look like this.
       - When `returncode` is not `0` for any other reason, add a warning naming `job_number` and `returncode` (plus `truncate_snippet(stderr)` when non-empty) and leave the job's runs unresolved.
       - When `returncode == 0`, store `records_by_job[job_number] = _parse_qacct_records(stdout)`.
    6. For each pair whose `job_id` is in `records_by_job`, call `_select_sge_record`. Add any warning it returns to `warnings`. Leave the run unresolved when it returns no record.
    7. Read `failed` and `exit_status` with `_parse_sge_int`, the times with `parse_scheduler_timestamp_utc`, `ru_wallclock` with `parse_duration_seconds`, and `maxvmem` with `parse_memory_bytes`.
    8. Call `_map_sge_outcome`. Emit an observation only for `terminal=True`. Emit nothing for `unresolved`.
    9. Every emitted observation uses `adapter="sge"` and `confidence="medium"`, with `exit_code`, `signal`, and `signal_name` from `_map_sge_outcome`. Set `started_at_utc`, `ended_at_utc`, and `elapsed_seconds` (from `ru_wallclock`, otherwise `max(0.0, diff)` where `diff = ended_at_utc - started_at_utc` when both times exist and `math.isfinite(diff)` is `True`).
    10. Build `evidence` only from this allowlist: `query_source` (`"qacct"`), `job_id` (`str`), `task_id` (`Optional[str]`), `failed_code` (`int`), `exit_status` (`Optional[int]`), and `max_vmem_bytes` (`Optional[int]`). Never copy `owner`, `group`, `hostname`, `qname`, `jobname`, `account`, `project`, `department`, or any other field into evidence or detail.
    11. Build `detail` from sanitized values as `"SGE job <job_id>[.<task_id>]: failed=<n>[ (<description>)][, exit_status=<n>]."`, omitting `, exit_status=<n>` when `exit_status is None` (never emitting `exit_status=None`), and cap it at 500 characters with `truncate_snippet(..., 500)`.
    12. Never raise. Malformed records and unexpected types leave the run unresolved. Return `AdapterBatchResult(observations=observations, warnings=tuple(warnings.finish()))`.
  - Depends on: E-01
  - Expected outcome: The adapter turns each fixture `qacct` response into the observation described above, with one call per distinct job number, at most `max_queries` calls, and no exception for any malformed input.
  - Execution state: performed

### Task group 3: Tests

- [x] E-03 Create `tests/test_reconcile_sge.py`. Model it on `tests/test_reconcile_slurm.py`: build `ReconciliationCandidate` values directly, pass a fake `runner` that records each command and environment and returns `subprocess.CompletedProcess`, and assert on observations, warnings, and recorded commands. Define the `qacct` fixtures in the test module from the format in research `f13s5j`, in both the `ctime` and the `MM/DD/YYYY HH:MM:SS.fff` time forms, and say in a module comment that they are synthesized, not captured from a cluster. Cover:
  - Constructor validation for `max_queries` (1 and 200 accepted; 0, 201, and `True` rejected) and `timeout_seconds` (0, `NaN`, and `True` rejected).
  - `can_handle` accepts `"4321"` and `"4321"` with task `"3"`, normalizes leading-zero task `"03"` to `"3"`, treats `"undefined"` task as non-array, and rejects `"-j"`, `"4321.3"`, `"43 21"`, a `job_id` of `True`, and `kind` `"lsf"`.
  - Call pattern: three array tasks of one job make exactly one `qacct -j <n>` call; 205 distinct job numbers with `max_queries=200` make 200 calls and produce the `Skipped 5` warning; an empty or non-SGE candidate list makes zero `shutil.which` calls and returns empty observations with no warnings. Each recorded call uses `shell=False`, `TZ=UTC`, and `LC_ALL=C`, and preserves `SGE_ROOT` and `SGE_CELL`.
  - Parsing: a three-record output (tasks 1, 2, and 3) gives three records; a non-array record with `taskid undefined` matches a candidate without a task; a value with spaces (`failed 100 : assumedly after job`) keeps the whole text; a single-token blank-value line (such as `department`) does not raise; and a repeated key inside one record keeps the first value.
  - All `_map_sge_outcome` rows in E-01, each through `reconcile_batch`: `failed 0` with `exit_status 0`, `3`, `137` (signal 9, `"SIGKILL"`), boundary values `128` and `193`, and missing `exit_status` (`unresolved`); `failed 37` with `exit_status 0` and with `exit_status 137`; `failed 100` with `exit_status 1`; `failed 1` with `exit_status 0` and with missing `exit_status` (verifying `detail` omits `exit_status=None`); `failed 24`; `failed 25`; and a record with no `failed` line.
  - Record selection: a rerun pair (an earlier `failed 25` record and a later `failed 0` record) gives `completed`; a reversed pair (earlier `failed 0`, later `failed 25`) stays unresolved; two records with the same `end_time`, or two records where one has `end_time -/-`, stay unresolved; a record from an older job that ended 2 hours before the run started stays unresolved and produces the reuse warning through `BoundedWarnings("qacct")`.
  - Times: both time forms become the expected UTC epochs; `-/-` gives `None`; `ru_wallclock` `"3600"` and `"3600s"` both give 3600.0; absent/`"-/-"` `ru_wallclock` falls back to `ended_at_utc - started_at_utc`; `maxvmem` `"1.500G"` gives 1610612736.
  - Every terminal observation has `confidence == "medium"`, and no observation has `status == "running"`.
  - Failure handling: `qacct_bin=""`; a monkeypatched `shutil.which` that returns `None`; `FileNotFoundError` / `OSError` on the first of three jobs (one call made, one warning, all three unresolved); `subprocess.TimeoutExpired` on the first of three jobs (one call made, one warning, all three unresolved); exit 1 with `"error: job id 4321 not found"` (no warning); exit 1 with empty `stderr` or another error (one warning naming job number and exit code); and more than 5 failing jobs (5 warnings plus one `Suppressed` line). No case raises.
  - Privacy: a record that carries `owner`, `hostname`, `jobname`, `account`, and `project` with marker strings produces an observation whose `evidence` and `detail` contain none of those markers.
  - End to end: `reconcile_runs` with an `AdapterRegistry` that holds only `SgeReconciliationAdapter` writes a `reconciliation.json` that validates against `schemas/reconciliation.schema.json` (with `jsonschema.Draft202012Validator`), and leaves `manifest.json` byte-for-byte unchanged.
  - Depends on: E-01, E-02
  - Expected outcome: `python3 -m pytest tests/test_reconcile_sge.py -v` passes with zero failures and zero skips.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/capture/scheduler.py::get_scheduler_info` records SGE only when `JOB_ID` is set together with `SGE_TASK_ID`, `SGE_ROOT`, or `SGE_O_HOST`. It stores `JOB_ID` as `scheduler.job_id` and, when `SGE_TASK_ID` is not `undefined`, stores it as `array_task_id`.
- `src/pubrun/reconcile/engine.py::reconcile_runs` writes a sidecar for `terminal=True`, reports `still_running` for `terminal=False` with `status="running"`, and passes any run without an observation to the next adapter. Because a running SGE task has no `qacct` record, an SGE run that is still running falls through to the `local` adapter, which only judges runs on the current host.
- `src/pubrun/status.py::_remote_lock_reconciled` lets `pubrun clean` and the Terminal User Interface (TUI) delete a remote-locked run without `--force-remote-locks` only for a `high`-confidence sidecar.
- `src/pubrun/reconcile/slurm.py::_parse_slurm_exit_code` records a signal kill as exit code `128 + signal` with `signal` and `signal_name` set. This plan does the same.
- `tests/conftest.py` removes ambient `SGE_*` variables, so the tests do not depend on the host.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `SGE-01` | functionality | Medium | Medium | Domain Expert | SGE limit kills and `qdel` leave runs stuck in `running`. `qacct` records `failed` and `exit_status` for every finished task. |
| `SGE-02` | performance | Medium | Low | Architect | `qacct` scans the whole accounting file once per call. One call per distinct job number, a call cap, and stop-on-first-timeout bound the cost. |
| `SGE-03` | correctness | High | Low | Red-Teamer | A rescheduled task (`failed` 24 or 25) will run again, and a reused job number can match an old record. Both leave the run unresolved instead of guessing. |
| `SGE-04` | safety | High | Low | Skeptic | The formats were never checked on a live SGE cluster. A `medium` confidence cap stops `pubrun clean` from deleting a remote-locked run on this adapter's word alone. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/reconcile/sge.py`): ID validation, `qacct` record parsing, record selection, and the `failed` and `exit_status` mapping.
2. `E-02` (`src/pubrun/reconcile/sge.py`): `SgeReconciliationAdapter` with one call per job number, a call cap, failure handling, and allowlisted evidence.
3. `E-03` (`tests/test_reconcile_sge.py`): behavior tests with a fake runner, plus an end-to-end schema check.

## Deferred / out of scope (with reason)

- Reporting a running SGE task as `still_running` would need a second command (`qstat`), whose output differs between SGE variants. The adapter leaves such runs unresolved instead.
  - Carrier-Declined: an unresolved result is already safe and correct; `pubrun status` shows the run as it did before.
- Telling a memory-limit kill from a run-time-limit kill under `failed 37` needs a live cluster to learn whether any field separates them.
  - Carrier: yxptdx
- Registration in the default registry and the `--reconcile` help text belong to child `6010qd`.
  - Carrier: 6010qd
- Documenting the per-call cost of `qacct` and the call cap belongs to child `qdem95`.
  - Carrier: qdem95
- Confirming the formats on a live SGE cluster, and deciding whether any branch may report `high` confidence, are carried by backlog item `yxptdx` (`.aw/records/backlog/blocked/20261130-sched-recon-01-yxptdx-validate-pbs-lsf-and-sge-reconciliation-adapters-o.backlog.md`).
  - Carrier: yxptdx

## Scope check

- Over-scope: none. The plan adds one source file and one test file.
- Under-scope: none for Order 4. Registration, Command-Line Interface (CLI) tests, and documentation belong to `6010qd` and `qdem95`.

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_sge.py -v`
2. `python3 -m mypy --python-version 3.10 src/pubrun/reconcile/sge.py` and `for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile/sge.py || exit 1; done`

## Spec / documentation sync

Not applicable for Order 4. No spec governs reconciliation. Child `qdem95` (Order 6) documents the adapter.

## Open questions

### OQ-01: Can any `qacct` field separate a memory-limit kill from a run-time-limit kill?

- Blocking: no
- Status: deferred
- Owner: maintainer
- Resolution or deferral rationale: Research `f13s5j` (`.aw/records/research/20261130-sched-recon-01-f13s5j-pbs-lsf-sge-accounting-cli-formats.claude-opus.findings.md`) found that `failed 37` covers `h_rt`, `h_cpu`, and `h_vmem` enforcement alike. The plan maps it to `crashed` with reason `failed`, which is never a wrong cause, only a less specific one. A live-cluster check (tracked in backlog item `yxptdx`) may find a field (for example `maxvmem` against the requested limit) that separates the cases.
- Carrier: yxptdx

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `PASSED` lines of `python3 -m pytest tests/test_reconcile_sge.py -v` for the `can_handle` tests (including leading-zero and `"undefined"` task handling), the parsing tests (including single-token blank-value lines and repeated-key first-value-wins), the record-selection tests (including tied and missing `end_time`, rerun ordering, and reuse guard), and each `_map_sge_outcome` row (`failed 0` with `0`, `3`, `128`, `137`, `193`, and missing `exit_status`; `failed 37` with `0` and `137`; `failed 100`; `failed 1` with `0` and missing `exit_status`; `failed 24`; `failed 25`; and the missing `failed` line).
  - Observed evidence:
    ```text
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_accepts_valid_sge_ids_and_normalizes_task PASSED [  1%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_sge[None] PASSED [  3%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_sge[scheduler1] PASSED [  4%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_sge[scheduler2] PASSED [  6%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_sge[scheduler3] PASSED [  8%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_sge[scheduler4] PASSED [  9%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_sge[scheduler5] PASSED [ 11%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_sge[scheduler6] PASSED [ 12%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_sge[scheduler7] PASSED [ 14%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_sge[scheduler8] PASSED [ 16%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_sge[scheduler9] PASSED [ 17%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_sge[scheduler10] PASSED [ 19%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_sge[scheduler11] PASSED [ 20%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_sge[scheduler12] PASSED [ 22%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_parse_qacct_records_multi_record_blank_values_and_repeated_keys PASSED [ 24%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_parse_sge_int_record_task_and_not_found_stderr PASSED [ 25%]
    tests/test_reconcile_sge.py::TestSgeHelpersAndCanHandle::test_map_sge_outcome_rejects_booleans PASSED [ 27%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[failed_0_exit_0-0-0-True-completed-completed-0-None-None] PASSED [ 56%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[failed_0_exit_3-0-3-True-failed-failed-3-None-None] PASSED [ 58%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[failed_0_exit_137-0-137-True-crashed-failed-137-9-SIGKILL] PASSED [ 59%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[failed_0_exit_128-0-128-True-failed-failed-128-None-None] PASSED [ 61%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[failed_0_exit_193-0-193-True-failed-failed-193-None-None] PASSED [ 62%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[failed_0_missing_exit-0-None-False-None-None-None-None-None] PASSED [ 64%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[failed_37_exit_0-37 : qmaster enforced h_rt limit-0-True-crashed-failed-0-None-None] PASSED [ 66%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[failed_37_exit_137-37 : qmaster enforced h_vmem limit-137-True-crashed-failed-137-9-SIGKILL] PASSED [ 67%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[failed_100_exit_1-100 : assumedly after job-1-True-crashed-failed-1-None-None] PASSED [ 69%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[failed_1_exit_0-1 : assumedly before job-0-True-failed-failed-0-None-None] PASSED [ 70%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[failed_1_missing_exit-1 : assumedly before job-None-True-failed-failed-None-None-None] PASSED [ 72%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[failed_24_migrating-24 : migrating-0-False-None-None-None-None-None] PASSED [ 74%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[failed_25_rescheduling-25 : rescheduling-0-False-None-None-None-None-None] PASSED [ 75%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_outcome_mapping_row_via_reconcile_batch[missing_failed_line-None-0-False-None-None-None-None-None] PASSED [ 77%]
    tests/test_reconcile_sge.py::TestSgeRecordSelection::test_rerun_pair_earlier_failed_25_later_failed_0_completes PASSED [ 80%]
    tests/test_reconcile_sge.py::TestSgeRecordSelection::test_rerun_pair_reversed_earlier_failed_0_later_failed_25_stays_unresolved PASSED [ 82%]
    tests/test_reconcile_sge.py::TestSgeRecordSelection::test_tied_end_time_and_missing_end_time_stay_unresolved PASSED [ 83%]
    tests/test_reconcile_sge.py::TestSgeRecordSelection::test_reused_job_id_older_record_warns_through_bounded_warnings PASSED [ 85%]
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `PASSED` lines for the constructor validation tests, the call-pattern tests (one call for three tasks, `Skipped 5` cap, no-`PATH`-lookup on ineligible candidates, and `SGE_ROOT`/`SGE_CELL` preservation), the time, wall-clock, elapsed-fallback, and memory tests, every failure-handling test (including `OSError` stop, stop-on-first-timeout, `not found` suppression, and non-zero exit with empty `stderr`), the privacy test, and the `medium` confidence test. Paste the output of `python3 -m mypy --python-version 3.10 src/pubrun/reconcile/sge.py` and the three-platform `mypy` loop showing `Success: no issues found` for Python 3.10, `linux`, `win32`, and `darwin`.
  - Observed evidence:
    ```text
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_accepts_valid_max_queries[1] PASSED [ 29%]
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_accepts_valid_max_queries[200] PASSED [ 30%]
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_rejects_invalid_max_queries[0] PASSED [ 32%]
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_rejects_invalid_max_queries[-1] PASSED [ 33%]
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_rejects_invalid_max_queries[201] PASSED [ 35%]
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_rejects_invalid_max_queries[True] PASSED [ 37%]
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_rejects_invalid_max_queries[False] PASSED [ 38%]
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_rejects_invalid_max_queries[10] PASSED [ 40%]
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_rejects_invalid_timeout_seconds[0] PASSED [ 41%]
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_rejects_invalid_timeout_seconds[-5.0] PASSED [ 43%]
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_rejects_invalid_timeout_seconds[nan] PASSED [ 45%]
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_rejects_invalid_timeout_seconds[inf] PASSED [ 46%]
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_rejects_invalid_timeout_seconds[-inf] PASSED [ 48%]
    tests/test_reconcile_sge.py::TestSgeConstructorValidation::test_constructor_rejects_invalid_timeout_seconds[True] PASSED [ 50%]
    tests/test_reconcile_sge.py::TestSgeCallPatternAndEnvironment::test_three_array_tasks_make_one_qacct_call_and_preserve_sge_env PASSED [ 51%]
    tests/test_reconcile_sge.py::TestSgeCallPatternAndEnvironment::test_max_queries_cap_limits_calls_and_warns_skipped_five PASSED [ 53%]
    tests/test_reconcile_sge.py::TestSgeCallPatternAndEnvironment::test_empty_or_non_sge_candidates_skip_path_lookup PASSED [ 54%]
    tests/test_reconcile_sge.py::TestSgeOutcomeMapping::test_every_terminal_observation_has_medium_confidence_and_never_running PASSED [ 79%]
    tests/test_reconcile_sge.py::TestSgeTimesAndResources::test_ctime_and_uge_timestamps_unset_wallclock_fallback_and_maxvmem PASSED [ 87%]
    tests/test_reconcile_sge.py::TestSgeFailureHandling::test_empty_qacct_bin_skips_path_and_warns_once PASSED [ 88%]
    tests/test_reconcile_sge.py::TestSgeFailureHandling::test_missing_qacct_on_path_warns_once PASSED [ 90%]
    tests/test_reconcile_sge.py::TestSgeFailureHandling::test_oserror_on_first_job_stops_remaining_queries PASSED [ 91%]
    tests/test_reconcile_sge.py::TestSgeFailureHandling::test_timeout_on_first_job_stops_remaining_queries PASSED [ 93%]
    tests/test_reconcile_sge.py::TestSgeFailureHandling::test_not_found_stderr_suppressed_and_other_errors_warn PASSED [ 95%]
    tests/test_reconcile_sge.py::TestSgeFailureHandling::test_more_than_five_failing_jobs_bounded_with_suppressed_line PASSED [ 96%]
    tests/test_reconcile_sge.py::TestSgePrivacyAllowlist::test_evidence_and_detail_exclude_non_allowlisted_fields PASSED [ 98%]

    $ python3 -m mypy --python-version 3.10 src/pubrun/reconcile/sge.py && for p in linux win32 darwin; do echo "=== platform=$p ==="; python3 -m mypy --platform "$p" src/pubrun/reconcile/sge.py || exit 1; done
    Success: no issues found in 1 source file
    === platform=linux ===
    Success: no issues found in 1 source file
    === platform=win32 ===
    Success: no issues found in 1 source file
    === platform=darwin ===
    Success: no issues found in 1 source file
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `PASSED` line of the end-to-end schema test and the final summary line of `python3 -m pytest tests/test_reconcile_sge.py -v`, showing zero failed and zero skipped.
  - Observed evidence:
    ```text
    tests/test_reconcile_sge.py::TestSgeEndToEndSchema::test_reconcile_runs_writes_schema_valid_sidecar_and_preserves_manifest PASSED [100%]

    ============================== 62 passed in 0.25s ==============================
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** OQ-01 is deferred and non-blocking, and backlog item `yxptdx` carries it.
2. **Scope fence:** Edit only `src/pubrun/reconcile/sge.py` and `tests/test_reconcile_sge.py`. Do not register the adapter. If `src/pubrun/reconcile/_scheduler_cli.py` lacks a helper this plan needs, stop and report rather than editing it. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit z4ubi0 -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize z4ubi0 --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
