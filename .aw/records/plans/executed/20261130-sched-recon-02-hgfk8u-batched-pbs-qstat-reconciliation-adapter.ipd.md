# IPD: Batched PBS qstat reconciliation adapter

- Date: 2026-11-30
- Kind: child
- Concern: A Portable Batch System (PBS) job killed for exceeding its memory or wall-time limit exits without running `pubrun` finalization, so its run stays `running` in `pubrun status`. Backlog item `fw6yj1` asks for an out-of-band adapter that reads the outcome from `qstat`.
- Scope: Add `PbsReconciliationAdapter` in `src/pubrun/reconcile/pbs.py`. It runs batched `qstat -x -f -F json` calls (at most 200 job IDs per call) through the shared helpers from `nayeq7`, maps `job_state` and `Exit_status` to a reconciliation observation, and caps every terminal verdict at `medium` confidence. Add `tests/test_reconcile_pbs.py`, which drives the adapter with a fake `runner` and fixture output. Registration in the default registry belongs to child `6010qd`.
- Scope-Paths: src/pubrun/reconcile/pbs.py, tests/test_reconcile_pbs.py
- Item-Dependencies: executed:nayeq7
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: low
- From-Backlog: fw6yj1
- Set: sched-recon
- Order: 2
- Highest E allocated: 03
- Author: Claude Opus 5.5
- Id: hgfk8u

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: hgfk8u verified (set sched-recon, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-005
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Let `pubrun status --reconcile` close out PBS runs that died without finalizing. The adapter reads JavaScript Object Notation (JSON) history records from `qstat` in Coordinated Universal Time (UTC) for OpenPBS and PBS Professional, writes a `reconciliation.json` sidecar for each finished job, and leaves the run unresolved whenever the record is missing, unparseable, or ambiguous.

### PBS reconciliation flow

```mermaid
flowchart TD
    IN["Candidates with scheduler.kind == pbs"] --> ID{"Valid PBS query ID?"}
    ID -->|"No"| SKIP["Skip (can_handle is False)"]
    ID -->|"Yes"| BIN{"qstat found?"}
    BIN -->|"No"| W1["One warning; leave all unresolved"]
    BIN -->|"Yes"| CALL["qstat -x -f -F json, at most 200 IDs per call, TZ=UTC, LC_ALL=C"]
    CALL --> JSON{"stdout parses as JSON with a Jobs object?"}
    JSON -->|"No"| W2["Bounded warning (unless stderr is only Unknown Job Id); leave chunk unresolved"]
    JSON -->|"Yes"| MATCH{"Record found for the query ID?"}
    MATCH -->|"No"| UNR["Unresolved (unknown or purged job)"]
    MATCH -->|"Yes"| GUARD{"Run start fits the job's stime and obittime?"}
    GUARD -->|"No"| W3["Bounded warning; unresolved (reused job ID)"]
    GUARD -->|"Yes"| STATE{"job_state"}
    STATE -->|"Q H W T R E B S U"| RUN["Not terminal: status running"]
    STATE -->|"F or X"| MAP["Map Exit_status to status and reason; confidence medium (or unresolved if Exit_status missing)"]
    STATE -->|"Other"| UNR
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: PBS ID, record, and state helpers

- [x] E-01 Create `src/pubrun/reconcile/pbs.py` (standard library only, `from __future__ import annotations`, Python 3.8 compatible typing) with these module-level helpers. Import shared helpers from `src/pubrun/reconcile/_scheduler_cli.py` (`pubrun.reconcile._scheduler_cli`, added by `nayeq7`); do not copy them.
  - `_PBS_JOB_ID_RE = re.compile(r"\A[0-9]+(?:\[[0-9]*\])?(?:\.[A-Za-z0-9][A-Za-z0-9._-]{0,252})?\Z")`. It rejects a leading `-`, whitespace, commas, and shell characters.
  - `_pbs_query_id(candidate: ReconciliationCandidate) -> Optional[str]`. Call `scheduler_ids(candidate, "pbs")`. Validate `job_id` with `_PBS_JOB_ID_RE`. When `job_id` contains `[]` and `array_task_id` is non-empty American Standard Code for Information Interchange (ASCII) digits (`re.fullmatch(r"[0-9]+", array_task_id)`), return `job_id` with `[]` replaced by `[<array_task_id>]`, for example `"1234[].srv"` with task `"5"` gives `"1234[5].srv"`. Otherwise return `job_id`. Return `None` for an invalid or missing ID.
  - `_pbs_match_key(job_id: str) -> Optional[Tuple[str, Optional[str]]]`. Match leading ASCII digits plus an optional bracketed index (`[digits]` or `[]`) followed by end-of-string or `.`. Return `(digits, index)` so that `"1234[5].srv"` and `"1234[5].srv.example.org"` both give `("1234", "5")`, `"1234[].srv"` gives `("1234", "")` (distinct from non-array `"1234.srv"`, which gives `("1234", None)`), and non-matching keys return `None`.
  - `_pbs_index_jobs(payload: Any) -> Tuple[Dict[str, Dict[str, Any]], Dict[Tuple[str, Optional[str]], Tuple[str, Dict[str, Any]]]]`. Accept only a `dict` whose `"Jobs"` value is a `dict` (returning `({}, {})` otherwise). Build `exact` mapping each string key whose value is a `dict` to that record. Separately build `aliases` mapping `_pbs_match_key(key)` (when not `None`) to `(key, record)` only when exactly one `dict` record in the payload has that match key; track colliding match keys in a `collisions` set and remove them from `aliases` without modifying `exact`.
  - `_pbs_attr(record: Any, name: str) -> Any`. Return `None` when `record` is not a `dict`. Return `record[name]` when the flat key `name` is present in `record`. Otherwise, if `"." in name`, split on the first `"."`, check that `record.get(prefix)` is a `dict`, and return `nested.get(suffix)` (ignoring non-`dict` intermediate values safely). This reads attributes such as `resources_used.walltime` from either nested or flat form.
  - `_parse_pbs_exit_status(raw: Any) -> Optional[int]`. Accept a non-`bool` `int`, or a string that after `.strip()` matches `\A-?[0-9]+\Z` (ASCII digits only). Return `None` otherwise. Use the same parser for `substate` so `bool` and non-integer JSON values become `None`.
  - Frozen sets `_PBS_ACTIVE_STATES = frozenset({"Q", "H", "W", "T", "R", "E", "B", "S", "U"})` and `_PBS_TERMINAL_STATES = frozenset({"F", "X"})`.
  - `_map_pbs_outcome(job_state: str, exit_status: Optional[int]) -> Tuple[bool, str, str, Optional[int], Optional[int], Optional[str]]`, returning `(terminal, status, reason, exit_code, signal, signal_name)`:
    - A state in `_PBS_ACTIVE_STATES` gives `(False, "running", "pbs_active", None, None, None)`.
    - A state that is neither active nor terminal gives `(False, "unresolved", "pbs_unknown", None, None, None)`.
    - A terminal state with `exit_status is None` gives `(False, "unresolved", "pbs_no_exit_status", None, None, None)`.
    - `0` gives `(True, "completed", "completed", 0, None, None)`.
    - `-27` (`JOB_EXEC_KILL_MEM`) and `-26` (`JOB_EXEC_KILL_VMEM`) give `(True, "crashed", "oom_killed", None, None, None)`.
    - `-29` (`JOB_EXEC_KILL_WALLTIME`) and `-28` (`JOB_EXEC_KILL_CPUT`) give `(True, "crashed", "timeout", None, None, None)`.
    - Any other negative value gives `(True, "crashed", "failed", None, None, None)`.
    - A value from 257 to 320 whose `signal_exit_fields(value - 256)` is not `None` gives `(True, "crashed", "failed", 128 + sig, sig, name)`. PBS records a kill by signal `N` as `256 + N`. The cause (for example `qdel`, an administrator, or the kernel out-of-memory killer) is not known, so the reason stays `failed`.
    - Any other positive value (`1` to `256`, or above `320`) gives `(True, "failed", "failed", value, None, None)`.
  - `_PBS_EXEC_CODE_NAMES`: a dictionary from the negative codes in research `f13s5j` (`-1`, `-2`, `-3`, `-4`, `-24` to `-29`) to their `job.h` names, used only in `detail` and `evidence`.
  - Depends on: none
  - Expected outcome: Each helper returns the stated value for each listed input.
  - Execution state: performed

### Task group 2: `PbsReconciliationAdapter`

- [x] E-02 Add `class PbsReconciliationAdapter` to `src/pubrun/reconcile/pbs.py`, conforming to `src/pubrun/reconcile/base.py::ReconciliationAdapter`:
  - Class attributes `name: str = "pbs"` and `priority: int = 11`. The priority places PBS after `slurm` (10) and before `local` (20), so a PBS run on the current host is judged by the scheduler before the local process identifier (PID) check.
  - Constructor `__init__(self, batch_size: int = SCHED_MAX_BATCH_SIZE, timeout_seconds: float = SCHED_DEFAULT_TIMEOUT_SECONDS, qstat_bin: Optional[str] = None, runner: Optional[Callable[..., Any]] = None)`. Validate with `validate_batch_size` and `validate_timeout_seconds`. Default `runner` to `subprocess.run`.
  - `can_handle(candidate)` returns `_pbs_query_id(candidate) is not None`.
  - `reconcile_batch(candidates)`:
    1. Collect `(candidate, query_id)` pairs. Return an empty `AdapterBatchResult` with no warning, and without searching `PATH`, when no candidate is eligible.
    2. Resolve `qstat` with `resolve_binary(qstat_bin, "qstat")`. When it is `None`, return one warning: `"PBS qstat was not found on PATH; skipping PBS reconciliation."`.
    3. Build the environment with `build_scheduler_env()`. Strip no `PBS_*` variable, because `PBS_SERVER` and `PBS_CONF_FILE` tell `qstat` which server to ask.
    4. Create one `BoundedWarnings("qstat")` instance for the batch, and accumulate parsed job records into a combined `all_jobs: Dict[str, Dict[str, Any]]` dict across chunks. For each chunk from `chunk_ids(query_ids, self.batch_size)`, run `[qstat, "-x", "-f", "-F", "json", *chunk]` with `run_scheduler_cmd`:
       - On `FileNotFoundError` or `OSError`, add one sanitized warning (using `truncate_snippet(str(exc))`) and stop all remaining chunks (`break`).
       - On `subprocess.TimeoutExpired`, add one warning and continue with the next chunk.
       - Coerce non-string `stdout` and `stderr` attributes on the returned process object to `""`. Define `_is_unknown_job_only_stderr(stderr)` to return `True` only when `stderr` has at least one non-empty line and every non-empty line contains `Unknown Job Id` (case-insensitive); empty `stderr` returns `False`.
       - When `stdout.strip()` is non-empty, parse `stdout` with `json.loads(stdout, strict=False)`, because some PBS versions emit raw control characters inside string values. Check that the parsed value is a `dict` whose `"Jobs"` value is a `dict`.
       - When `stdout.strip()` is empty, `json.loads` fails, or the parsed payload is not a `dict` with a `dict` `"Jobs"` value, leave the chunk unresolved and add a bounded warning (including `truncate_snippet(stderr)` when present), except when `_is_unknown_job_only_stderr(stderr)` is `True` (the normal answer for purged jobs).
       - When `"Jobs"` is a `dict`, merge every string-keyed `dict` record into `all_jobs`. If `returncode != 0`, `"Jobs"` has no valid records, and `_is_unknown_job_only_stderr(stderr)` is `False`, add a bounded warning with `truncate_snippet(stderr)`. A non-zero exit code with parseable records in `"Jobs"` is normal when some IDs in the chunk are unknown; keep the records that are present.
       - Route every warning from steps 4 and 7 through that single `BoundedWarnings("qstat")`.
    5. Build `(exact, aliases) = _pbs_index_jobs({"Jobs": all_jobs})`. For each `(candidate, query_id)` pair, look up `(matched_key, record)` first in `exact` (`(query_id, exact[query_id])`), then by `_pbs_match_key(query_id)` in `aliases` (`(record_key, record)`). Leave the run unresolved when neither exists.
    6. Read `job_state` (stripped, upper-case when `isinstance(..., str)`, else `""`), `Exit_status` (with `_parse_pbs_exit_status`), `stime`, `obittime`, `resources_used.walltime`, `resources_used.mem`, and `substate` (with `_parse_pbs_exit_status`, rejecting `bool` so it is strictly a non-`bool` `int` or `None`). Convert the times with `parse_scheduler_timestamp_utc`, the wall time with `parse_duration_seconds`, and the memory with `parse_memory_bytes`.
    7. When `start_time_matches(candidate.started_at_utc, stime, obittime)` is `False`, leave the run unresolved and record the warning `"PBS job <query_id> record does not match the run start time; the job ID may have been reused."` via the same `BoundedWarnings("qstat")` instance.
    8. Call `_map_pbs_outcome`. Record an observation under `observations[candidate.run_dir]` for `terminal=True` and for `status="running"`. Emit nothing for `unresolved`. Return `AdapterBatchResult(observations=observations, warnings=tuple(warnings.finish()))`.
    9. Every emitted observation uses `adapter="pbs"` and `confidence="medium"`. Set `started_at_utc` from `stime`, `ended_at_utc` from `obittime` when `terminal` is `True` (and `None` when `terminal` is `False`), and `elapsed_seconds` from the wall time. When the wall time is missing and both `started_at_utc` and `ended_at_utc` exist, compute `diff = ended_at_utc - started_at_utc` and set `elapsed_seconds = max(0.0, diff)` when `math.isfinite(diff)`.
    10. Build `evidence` only from this allowlist: `query_source` (`"qstat"`), `job_id` (`sanitize_text(matched_key)`), `job_state`, `substate` (a non-`bool` `int` or `None`), `exit_status`, `exec_code_name` (from `_PBS_EXEC_CODE_NAMES`, or `None`), and `max_mem_bytes`. Never copy `Job_Owner`, `euser`, `egroup`, `exec_host`, `Variable_List`, `Output_Path`, `Error_Path`, or any other attribute into evidence or detail.
    11. Build `detail` from sanitized values: when `exit_status is not None`, `"PBS job <id>: job_state=<s>, Exit_status=<n>[ (<exec code name>)]."` (omitting ` (<exec code name>)` when `exec_code_name` is `None`); when `exit_status is None` (active jobs), `"PBS job <id>: job_state=<s>."`. Cap `detail` with `truncate_snippet(..., 500)` so both terminal and non-terminal observations stay single-line and within 500 characters.
    12. Never raise. Malformed records, non-`dict` values, and unknown types leave the run unresolved.
  - Depends on: E-01
  - Expected outcome: The adapter turns each fixture `qstat` response into the observation described above, with at most 200 IDs per call and no exception for any malformed input.
  - Execution state: performed

### Task group 3: Tests

- [x] E-03 Create `tests/test_reconcile_pbs.py`. Model it on `tests/test_reconcile_slurm.py`: build `src/pubrun/reconcile/base.py::ReconciliationCandidate` values directly, pass a fake `runner` that records each command and returns `subprocess.CompletedProcess`, and assert on observations, warnings, and recorded commands. Define the `qstat` JSON fixtures in the test module from the format in research `f13s5j`, and say in a module comment that they are synthesized, not captured from a cluster. Cover:
  - Constructor validation for `batch_size` (1 and 200 accepted; 0, 201, and `True` rejected) and `timeout_seconds` (0, `NaN`, and `True` rejected).
  - `can_handle` accepts `"1234.srv"`, `"1234[5].srv"`, and `"1234[].srv"` with task `"5"`, and rejects `"-x"`, `"1234;rm"`, `"12 34"`, a `job_id` of `True`, and `kind` `"slurm"`; verify `"1234[].srv"` with non-ASCII digit `array_task_id` (such as `"²"`) does not substitute the non-ASCII digit.
  - Batching: 450 distinct IDs plus two candidates that share one ID produce 3 calls of 200, 200, and 50 IDs, and both sharing candidates receive an observation.
  - Every command is `[<qstat>, "-x", "-f", "-F", "json", ...]`, and the recorded call uses `shell=False`, `TZ=UTC`, `LC_ALL=C`, and preserves a monkeypatched `PBS_SERVER` environment variable.
  - The `_map_pbs_outcome` rows in E-01, each through `reconcile_batch`: `F` with `0`, `3`, `256` (normal exit code, `signal=None`), `321` (above signal range, `failed`, `exit_code=321`, `signal=None`), `-27`, `"-27"` (string form), `-26`, `-29`, `-28`, `-1`, and `271` (signal 15 gives `exit_code` `143` and `signal_name` `"SIGTERM"`); `X` with `0`; `R` and `Q` as running (asserting `ended_at_utc is None` and `detail` omits `Exit_status=None`); `M`, missing `Exit_status`, and `Exit_status=True` as unresolved; `substate=True` yielding `evidence["substate"] is None`.
  - Every terminal observation has `confidence == "medium"`.
  - Matching: a record keyed `"1234.srv.example.org"` matches query `"1234.srv"` and records `"1234.srv.example.org"` in `evidence["job_id"]`; an exact match `"1234.srv"` still succeeds when `"1234.other"` is also present; two non-exact records with the same match key match neither; `"1234[].srv"` does not alias `"1234.srv"`; a subjob key `"1234[5].srv"` matches task 5 only.
  - `stime` and `obittime` in `ctime` form become the expected UTC epochs, a numeric value is accepted, `resources_used` works in both nested and flat forms, and omitting `resources_used.walltime` falls back to `max(0.0, ended - started)` for `elapsed_seconds`.
  - The job-ID reuse guard: a run that started 2 hours after `obittime` stays unresolved and produces the warning.
  - Failure handling: `qstat_bin=""`; a monkeypatched `shutil.which` that returns `None`; `FileNotFoundError` / `OSError` on chunk 1 stops remaining chunks (only 1 call made for 250 IDs); `subprocess.TimeoutExpired` on chunk 1 continues to chunk 2; non-JSON `stdout`; valid JSON missing a `dict` `"Jobs"` (such as `[]` or `{"Jobs": "bad"}`); empty `stdout` with empty `stderr` (emits a warning, not silently suppressed); `stderr` `"qstat: Unknown Job Id 1234.srv"` with empty `stdout` (no warning); a non-zero exit with valid partial JSON; and more than 5 failures (5 warnings plus one `Suppressed` line). No case raises.
  - Privacy: a record that carries `Job_Owner`, `euser`, `exec_host`, and `Variable_List` with marker strings produces an observation whose `evidence` and `detail` contain none of those markers.
  - End to end: `src/pubrun/reconcile/engine.py::reconcile_runs` with a `src/pubrun/reconcile/base.py::AdapterRegistry` that holds only `PbsReconciliationAdapter` writes a `reconciliation.json` that validates against `schemas/reconciliation.schema.json` (with `jsonschema.Draft202012Validator`), and leaves `manifest.json` byte-for-byte unchanged.
  - Depends on: E-01, E-02
  - Expected outcome: `python3 -m pytest tests/test_reconcile_pbs.py -v` passes with zero failures and zero skips.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/capture/scheduler.py::get_scheduler_info` stores `PBS_JOBID` as `scheduler.job_id`. For an array subjob it stores the text before `[` as `array_job_id` and `PBS_ARRAY_INDEX`, `PBS_ARRAYID`, or the bracket digits as `array_task_id`.
- `src/pubrun/exec_wrapper/runner.py` and `src/pubrun/tracker.py` copy `kind`, `job_id`, `array_job_id`, `array_task_id`, and `job_name` into `.pubrun.lock`. `src/pubrun/reconcile/engine.py::_extract_scheduler` merges the lock and manifest values into `ReconciliationCandidate.scheduler`.
- `src/pubrun/reconcile/engine.py::reconcile_runs` writes a sidecar for `terminal=True`, reports `still_running` for `terminal=False` with `status="running"`, and passes any run without an observation to the next adapter.
- `src/pubrun/status.py::_remote_lock_reconciled` lets `pubrun clean` and the Terminal User Interface (TUI) delete a remote-locked run without `--force-remote-locks` only for a `high`-confidence sidecar.
- `src/pubrun/report/crash_diag.py::_eval_reconciliation_candidate` turns the reasons `oom_killed`, `timeout`, `cancelled`, and `preempted` into crash diagnoses. `schemas/reconciliation.schema.json` accepts any reason matching `^[a-z][a-z0-9_]{0,63}$`.
- `tests/conftest.py` removes ambient `PBS_*` variables, so the tests do not depend on the host.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `PBS-01` | functionality | Medium | Medium | Domain Expert | PBS memory and wall-time kills leave runs stuck in `running`. `qstat -x` history exposes `Exit_status` codes (`-27`, `-29`) that name the cause. |
| `PBS-02` | correctness | High | Low | Red-Teamer | Job numbers wrap and are reused. A start-time check rejects a history record from an older job. |
| `PBS-03` | privacy | Medium | Low | Red-Teamer | A full `qstat -f` record holds the user name, execution hosts, and the job's environment (`Variable_List`). An explicit evidence allowlist keeps them out of the sidecar. |
| `PBS-04` | safety | High | Low | Skeptic | The formats were never checked on a live PBS server. A `medium` confidence cap stops `pubrun clean` from deleting a remote-locked run on this adapter's word alone. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/reconcile/pbs.py`): ID validation, record indexing and matching, attribute access, and the `job_state` and `Exit_status` mapping.
2. `E-02` (`src/pubrun/reconcile/pbs.py`): `PbsReconciliationAdapter` with batched `qstat` calls, failure handling, the reuse guard, and allowlisted evidence.
3. `E-03` (`tests/test_reconcile_pbs.py`): behavior tests with a fake runner, plus an end-to-end schema check.

## Deferred / out of scope (with reason)

- TORQUE, which has no `qstat -F json` and reports finished jobs as `C`, is not supported. On TORQUE the `qstat` call fails, the adapter warns, and runs stay unresolved.
  - Carrier-Declined: TORQUE has no JSON output, and parsing its text or Extensible Markup Language (XML) format is a separate feature that no user has asked for.
- Servers with `job_history_enable=false` return no record for finished jobs, so those runs stay unresolved. The documentation child `qdem95` states this requirement.
  - Carrier: qdem95
- Registration in the default registry and the `--reconcile` help text belong to child `6010qd`.
  - Carrier: 6010qd
- Confirming the formats on a live PBS server, and deciding whether the `F` branch may report `high` confidence, are carried by backlog item `yxptdx` (`.aw/records/backlog/blocked/20261130-sched-recon-01-yxptdx-validate-pbs-lsf-and-sge-reconciliation-adapters-o.backlog.md`).
  - Carrier: yxptdx

## Scope check

- Over-scope: none. The plan adds one source file and one test file.
- Under-scope: none for Order 2. Registration, Command-Line Interface (CLI) tests, and documentation belong to `6010qd` and `qdem95`.

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_pbs.py -v`
2. `python3 -m mypy --python-version 3.10 src/pubrun/reconcile/pbs.py` and `for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile/pbs.py || exit 1; done`

## Spec / documentation sync

Not applicable for Order 2. No spec governs reconciliation. Child `qdem95` (Order 6) documents the adapter.

## Open questions

### OQ-01: Does every PBS version report a wall-time kill as `-29`?

- Blocking: no
- Status: deferred
- Owner: maintainer
- Resolution or deferral rationale: Research `f13s5j` found `JOB_EXEC_KILL_WALLTIME = -29` in OpenPBS `job.h`. Some sites may instead see `256 + 15` when the job shell receives `SIGTERM`. The plan maps `-29` to `timeout` and maps `256 + N` to `failed` with the signal recorded, so neither case produces a wrong reason. A live-cluster check is needed to learn which form a given server uses.
- Carrier: yxptdx

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `PASSED` lines of `python3 -m pytest tests/test_reconcile_pbs.py -v` for the `can_handle` tests, the matching tests (including alias `evidence["job_id"]`, exact-vs-collision isolation, and `[]` non-aliasing), the attribute/timestamp/`elapsed_seconds`-fallback tests, and each `_map_pbs_outcome` row (`F` with `0`, `3`, `256`, `321`, `-27`, `"-27"`, `-26`, `-29`, `-28`, `-1`, `271`; `X` with `0`; `R` and `Q` with `ended_at_utc is None`; `M`, missing `Exit_status`, and `bool` `Exit_status`/`substate`).
  - Observed evidence:
    ```text
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_can_handle_accepts_valid_pbs_ids_and_array_substitution PASSED [  1%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_pbs[None] PASSED [  3%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_pbs[scheduler1] PASSED [  5%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_pbs[scheduler2] PASSED [  7%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_pbs[scheduler3] PASSED [  9%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_pbs[scheduler4] PASSED [ 11%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_pbs[scheduler5] PASSED [ 13%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_pbs[scheduler6] PASSED [ 15%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_pbs[scheduler7] PASSED [ 17%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_pbs[scheduler8] PASSED [ 19%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_pbs[scheduler9] PASSED [ 21%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_pbs[scheduler10] PASSED [ 23%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_pbs[scheduler11] PASSED [ 25%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_pbs_match_key_and_index_jobs PASSED [ 27%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_pbs_attr_and_parse_pbs_exit_status PASSED [ 29%]
    tests/test_reconcile_pbs.py::TestPbsHelpersAndCanHandle::test_is_unknown_job_only_stderr PASSED [ 31%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[F_0-F-0-completed-completed-0-None-None-None] PASSED [ 39%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[F_3-F-3-failed-failed-3-None-None-None] PASSED [ 41%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[F_256-F-256-failed-failed-256-None-None-None] PASSED [ 43%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[F_321-F-321-failed-failed-321-None-None-None] PASSED [ 45%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[F_neg27_oom-F--27-crashed-oom_killed-None-None-None-JOB_EXEC_KILL_MEM] PASSED [ 47%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[F_str_neg27_oom-F--27-crashed-oom_killed-None-None-None-JOB_EXEC_KILL_MEM] PASSED [ 49%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[F_neg26_vmem-F--26-crashed-oom_killed-None-None-None-JOB_EXEC_KILL_VMEM] PASSED [ 50%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[F_neg29_walltime-F--29-crashed-timeout-None-None-None-JOB_EXEC_KILL_WALLTIME] PASSED [ 52%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[F_neg28_cput-F--28-crashed-timeout-None-None-None-JOB_EXEC_KILL_CPUT] PASSED [ 54%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[F_neg1_fail1-F--1-crashed-failed-None-None-None-JOB_EXEC_FAIL1] PASSED [ 56%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[F_271_sigterm-F-271-crashed-failed-143-15-SIGTERM-None] PASSED [ 58%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[X_0_subjob-X-0-completed-completed-0-None-None-None] PASSED [ 60%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_active_states_running_without_ended_at_or_exit_status_none[R] PASSED [ 62%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_active_states_running_without_ended_at_or_exit_status_none[Q] PASSED [ 64%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_unresolved_states_missing_exit_status_and_bool_coercion PASSED [ 66%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_matching_alias_fqdn_exact_vs_collision_brackets_and_subjob PASSED [ 68%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_timestamps_ctime_numeric_resources_nested_flat_and_elapsed_fallback PASSED [ 70%]
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `PASSED` lines for constructor validation, the batching test (3 calls of 200, 200, and 50), the command and environment test (including `PBS_SERVER` preservation), the reuse-guard test, every failure-handling test (including `OSError` chunk abort, `TimeoutExpired` continuation, empty `stdout`+`stderr` warning, and non-`dict` `"Jobs"` handling), the privacy test, and the `medium` confidence test. Paste the output of `python3 -m mypy --python-version 3.10 src/pubrun/reconcile/pbs.py` and the three-platform `mypy` loop showing `Success: no issues found` for Python 3.10, `linux`, `win32`, and `darwin`.
  - Observed evidence:
    ```text
    tests/test_reconcile_pbs.py::TestPbsConstructorBatchingAndEnv::test_constructor_validation_batch_size_and_timeout PASSED [ 33%]
    tests/test_reconcile_pbs.py::TestPbsConstructorBatchingAndEnv::test_batching_450_distinct_ids_plus_shared_id PASSED [ 35%]
    tests/test_reconcile_pbs.py::TestPbsConstructorBatchingAndEnv::test_command_flags_shell_false_and_env_preserves_pbs_server PASSED [ 37%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[F_0-F-0-completed-completed-0-None-None-None] PASSED [ 39%]
    tests/test_reconcile_pbs.py::TestPbsOutcomeMappingMatchingAndTimestamps::test_job_id_reuse_guard_rejects_mismatched_start_time PASSED [ 72%]
    tests/test_reconcile_pbs.py::TestPbsFailureHandlingAndPrivacy::test_no_eligible_candidates_skips_path_lookup PASSED [ 74%]
    tests/test_reconcile_pbs.py::TestPbsFailureHandlingAndPrivacy::test_missing_qstat_binary_empty_string_and_which_none PASSED [ 76%]
    tests/test_reconcile_pbs.py::TestPbsFailureHandlingAndPrivacy::test_oserror_aborts_remaining_chunks PASSED [ 78%]
    tests/test_reconcile_pbs.py::TestPbsFailureHandlingAndPrivacy::test_timeout_on_chunk1_continues_to_chunk2 PASSED [ 80%]
    tests/test_reconcile_pbs.py::TestPbsFailureHandlingAndPrivacy::test_malformed_empty_and_unknown_job_outputs[non_json-not-json{{{-qstat: syntax error-1-True] PASSED [ 82%]
    tests/test_reconcile_pbs.py::TestPbsFailureHandlingAndPrivacy::test_malformed_empty_and_unknown_job_outputs[json_list-[]--0-True] PASSED [ 84%]
    tests/test_reconcile_pbs.py::TestPbsFailureHandlingAndPrivacy::test_malformed_empty_and_unknown_job_outputs[jobs_not_dict-{"Jobs": "bad"}--0-True] PASSED [ 86%]
    tests/test_reconcile_pbs.py::TestPbsFailureHandlingAndPrivacy::test_malformed_empty_and_unknown_job_outputs[empty_both---0-True] PASSED [ 88%]
    tests/test_reconcile_pbs.py::TestPbsFailureHandlingAndPrivacy::test_malformed_empty_and_unknown_job_outputs[non_str_outputs-None-None-0-True] PASSED [ 90%]
    tests/test_reconcile_pbs.py::TestPbsFailureHandlingAndPrivacy::test_malformed_empty_and_unknown_job_outputs[unknown_job_only--qstat: Unknown Job Id 1234.srv\n-153-False] PASSED [ 92%]
    tests/test_reconcile_pbs.py::TestPbsFailureHandlingAndPrivacy::test_nonzero_exit_with_valid_partial_json_and_raw_control_chars PASSED [ 94%]
    tests/test_reconcile_pbs.py::TestPbsFailureHandlingAndPrivacy::test_bounded_warnings_more_than_five_failures PASSED [ 96%]
    tests/test_reconcile_pbs.py::TestPbsFailureHandlingAndPrivacy::test_privacy_allowlist_strips_sensitive_pbs_attributes PASSED [ 98%]

    $ python3 -m mypy --python-version 3.10 src/pubrun/reconcile/pbs.py && for p in linux win32 darwin; do echo "platform=$p"; python3 -m mypy --platform "$p" src/pubrun/reconcile/pbs.py || exit 1; done
    Success: no issues found in 1 source file
    platform=linux
    Success: no issues found in 1 source file
    platform=win32
    Success: no issues found in 1 source file
    platform=darwin
    Success: no issues found in 1 source file
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `PASSED` line of the end-to-end schema test and the final summary line of `python3 -m pytest tests/test_reconcile_pbs.py -v`, showing zero failed and zero skipped.
  - Observed evidence:
    ```text
    tests/test_reconcile_pbs.py::TestPbsEndToEndPersistence::test_reconcile_runs_writes_schema_valid_sidecar_without_mutating_manifest PASSED [100%]

    ============================== 51 passed in 0.33s ==============================
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** OQ-01 is deferred and non-blocking, and backlog item `yxptdx` carries it.
2. **Scope fence:** Edit only `src/pubrun/reconcile/pbs.py` and `tests/test_reconcile_pbs.py`. Do not register the adapter. If `src/pubrun/reconcile/_scheduler_cli.py` lacks a helper this plan needs, stop and report rather than editing it. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit hgfk8u -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize hgfk8u --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
