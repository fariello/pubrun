# IPD: Batched PBS qstat reconciliation adapter

- Date: 2026-11-30
- Kind: child
- Concern: A Portable Batch System (PBS) job killed for exceeding its memory or wall-time limit exits without running `pubrun` finalization, so its run stays `running` in `pubrun status`. Backlog item `fw6yj1` asks for an out-of-band adapter that reads the outcome from `qstat`.
- Scope: Add `PbsReconciliationAdapter` in `src/pubrun/reconcile/pbs.py`. It runs batched `qstat -x -f -F json` calls (at most 200 job IDs per call) through the shared helpers from `nayeq7`, maps `job_state` and `Exit_status` to a reconciliation observation, and caps every terminal verdict at `medium` confidence. Add `tests/test_reconcile_pbs.py`, which drives the adapter with a fake `runner` and fixture output. Registration in the default registry belongs to child `6010qd`.
- Scope-Paths: src/pubrun/reconcile/pbs.py, tests/test_reconcile_pbs.py
- Item-Dependencies: executed:nayeq7
- Status: to-review
- Work-Kind: feature
- Priority: low
- From-Backlog: fw6yj1
- Set: sched-recon
- Order: 2
- Highest E allocated: 03
- Author: Claude Opus 5.5
- Id: hgfk8u

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): status set to to-review
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Let `pubrun status --reconcile` close out PBS runs that died without finalizing. The adapter reads `qstat` history records for OpenPBS and PBS Professional, writes a `reconciliation.json` sidecar for each finished job, and leaves the run unresolved whenever the record is missing, unparseable, or ambiguous.

### PBS reconciliation flow

```mermaid
flowchart TD
    IN["Candidates with scheduler.kind == pbs"] --> ID{"Valid PBS query ID?"}
    ID -->|"No"| SKIP["Skip (can_handle is False)"]
    ID -->|"Yes"| BIN{"qstat found?"}
    BIN -->|"No"| W1["One warning; leave all unresolved"]
    BIN -->|"Yes"| CALL["qstat -x -f -F json, at most 200 IDs per call, TZ=UTC, LC_ALL=C"]
    CALL --> JSON{"stdout parses as JSON with a Jobs object?"}
    JSON -->|"No"| W2["Bounded warning; leave chunk unresolved"]
    JSON -->|"Yes"| MATCH{"Record found for the query ID?"}
    MATCH -->|"No"| UNR["Unresolved (unknown or purged job)"]
    MATCH -->|"Yes"| GUARD{"Run start fits the job's stime and obittime?"}
    GUARD -->|"No"| W3["Bounded warning; unresolved (reused job ID)"]
    GUARD -->|"Yes"| STATE{"job_state"}
    STATE -->|"Q H W T R E B S U"| RUN["Not terminal: status running"]
    STATE -->|"F or X"| MAP["Map Exit_status to status and reason; confidence medium"]
    STATE -->|"Other"| UNR
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: PBS ID, record, and state helpers

- [ ] E-01 Create `src/pubrun/reconcile/pbs.py` (standard library only, `from __future__ import annotations`) with these module-level helpers. Import shared helpers from `pubrun.reconcile._scheduler_cli` (added by `nayeq7`); do not copy them.
  - `_PBS_JOB_ID_RE = re.compile(r"\A[0-9]+(?:\[[0-9]*\])?(?:\.[A-Za-z0-9][A-Za-z0-9._-]{0,252})?\Z")`. It rejects a leading `-`, whitespace, commas, and shell characters.
  - `_pbs_query_id(candidate) -> Optional[str]`. Call `scheduler_ids(candidate, "pbs")`. Validate `job_id` with `_PBS_JOB_ID_RE`. When `job_id` contains `[]` and `array_task_id` is all digits, return `job_id` with `[]` replaced by `[<array_task_id>]`, for example `"1234[].srv"` with task `"5"` gives `"1234[5].srv"`. Otherwise return `job_id`. Return `None` for an invalid or missing ID.
  - `_pbs_match_key(job_id: str) -> Tuple[str, Optional[str]]`. Return the leading digits and the bracket index, if any, so that `"1234[5].srv"` and `"1234[5].srv.example.org"` both give `("1234", "5")`.
  - `_pbs_index_jobs(payload: Any) -> Dict[str, Dict[str, Any]]`. Accept only a `dict` whose `"Jobs"` value is a `dict`. Index each job record that is a `dict` under its exact key. Also index it under `_pbs_match_key(key)` rendered as a string, but only when exactly one record in the payload has that match key; a second record with the same match key removes that alias.
  - `_pbs_attr(record, name)`. Read an attribute such as `resources_used.walltime` from either the nested form (`record["resources_used"]["walltime"]`) or the flat form (`record["resources_used.walltime"]`).
  - `_parse_pbs_exit_status(raw: Any) -> Optional[int]`. Accept a non-`bool` `int`, or a string of optional `-` and digits. Return `None` otherwise.
  - Frozen sets `_PBS_ACTIVE_STATES = {"Q", "H", "W", "T", "R", "E", "B", "S", "U"}` and `_PBS_TERMINAL_STATES = {"F", "X"}`.
  - `_map_pbs_outcome(job_state: str, exit_status: Optional[int]) -> Tuple[bool, str, str, Optional[int], Optional[int], Optional[str]]`, returning `(terminal, status, reason, exit_code, signal, signal_name)`:
    - A state in `_PBS_ACTIVE_STATES` gives `(False, "running", "pbs_active", None, None, None)`.
    - A state that is neither active nor terminal gives `(False, "unresolved", "pbs_unknown", None, None, None)`.
    - A terminal state with `exit_status is None` gives `(False, "unresolved", "pbs_no_exit_status", None, None, None)`.
    - `0` gives `(True, "completed", "completed", 0, None, None)`.
    - `-27` (`JOB_EXEC_KILL_MEM`) and `-26` (`JOB_EXEC_KILL_VMEM`) give `(True, "crashed", "oom_killed", None, None, None)`.
    - `-29` (`JOB_EXEC_KILL_WALLTIME`) and `-28` (`JOB_EXEC_KILL_CPUT`) give `(True, "crashed", "timeout", None, None, None)`.
    - Any other negative value gives `(True, "crashed", "failed", None, None, None)`.
    - A value from 257 to 320 whose `signal_exit_fields(value - 256)` is not `None` gives `(True, "crashed", "failed", 128 + sig, sig, name)`. PBS records a kill by signal `N` as `256 + N`. The cause (for example `qdel`, an administrator, or the kernel out-of-memory killer) is not known, so the reason stays `failed`.
    - Any other positive value gives `(True, "failed", "failed", value, None, None)`.
  - `_PBS_EXEC_CODE_NAMES`: a dictionary from the negative codes in research `f13s5j` (`-1`, `-2`, `-3`, `-4`, `-24` to `-29`) to their `job.h` names, used only in `detail` and `evidence`.
  - Depends on: none
  - Expected outcome: Each helper returns the stated value for each listed input.
  - Execution state: pending

### Task group 2: `PbsReconciliationAdapter`

- [ ] E-02 Add `class PbsReconciliationAdapter` to `src/pubrun/reconcile/pbs.py`, conforming to `pubrun.reconcile.base.ReconciliationAdapter`:
  - Class attributes `name: str = "pbs"` and `priority: int = 11`. The priority places PBS after `slurm` (10) and before `local` (20), so a PBS run on the current host is judged by the scheduler before the local PID check.
  - Constructor `__init__(self, batch_size: int = SCHED_MAX_BATCH_SIZE, timeout_seconds: float = SCHED_DEFAULT_TIMEOUT_SECONDS, qstat_bin: Optional[str] = None, runner: Optional[Callable[..., Any]] = None)`. Validate with `validate_batch_size` and `validate_timeout_seconds`. Default `runner` to `subprocess.run`.
  - `can_handle(candidate)` returns `_pbs_query_id(candidate) is not None`.
  - `reconcile_batch(candidates)`:
    1. Collect `(candidate, query_id)` pairs. Return an empty `AdapterBatchResult` with no warning, and without searching `PATH`, when no candidate is eligible.
    2. Resolve `qstat` with `resolve_binary(qstat_bin, "qstat")`. When it is `None`, return one warning: `"PBS qstat was not found on PATH; skipping PBS reconciliation."`.
    3. Build the environment with `build_scheduler_env()`. Strip no `PBS_*` variable, because `PBS_SERVER` and `PBS_CONF_FILE` tell `qstat` which server to ask.
    4. For each chunk from `chunk_ids(query_ids, self.batch_size)`, run `[qstat, "-x", "-f", "-F", "json", *chunk]` with `run_scheduler_cmd`.
       - On `FileNotFoundError` or `OSError`, add one warning and stop all remaining chunks.
       - On `subprocess.TimeoutExpired`, add one warning and continue with the next chunk.
       - Parse `stdout` with `json.loads(stdout, strict=False)`, because some PBS versions emit raw control characters inside string values. When `stdout` is empty or does not parse, leave the chunk unresolved and add a warning, except when every non-empty `stderr` line contains `Unknown Job Id` (case-insensitive). That message is the normal answer for a purged job.
       - A non-zero exit code with parseable `stdout` is normal when some IDs are unknown. Parse the records that are present.
       - Route every warning through one `BoundedWarnings("qstat")`.
    5. For each pair, look up the record by exact `query_id`, then by the `_pbs_match_key` alias. Leave the run unresolved when neither exists.
    6. Read `job_state` (stripped, upper-case), `Exit_status`, `stime`, `obittime`, `resources_used.walltime`, `resources_used.mem`, and `substate`. Convert the times with `parse_scheduler_timestamp_utc`, the wall time with `parse_duration_seconds`, and the memory with `parse_memory_bytes`.
    7. When `start_time_matches(candidate.started_at_utc, stime, obittime)` is `False`, leave the run unresolved and add the warning `"PBS job <query_id> record does not match the run start time; the job ID may have been reused."`.
    8. Call `_map_pbs_outcome`. Emit an observation for `terminal=True` and for `status="running"`. Emit nothing for `unresolved`.
    9. Every emitted observation uses `adapter="pbs"` and `confidence="medium"`. Set `started_at_utc` from `stime`, `ended_at_utc` from `obittime` (otherwise `None`), and `elapsed_seconds` from the wall time. When the wall time is missing and both times exist, use `max(0.0, ended - started)`.
    10. Build `evidence` only from this allowlist: `query_source` (`"qstat"`), `job_id` (the matched record key, sanitized), `job_state`, `substate` (an `int` or `None`), `exit_status`, `exec_code_name` (from `_PBS_EXEC_CODE_NAMES`, or `None`), and `max_mem_bytes`. Never copy `Job_Owner`, `euser`, `egroup`, `exec_host`, `Variable_List`, `Output_Path`, `Error_Path`, or any other attribute into evidence or detail.
    11. Build `detail` as `"PBS job <id>: job_state=<s>, Exit_status=<n>[ (<exec code name>)]."` from sanitized values.
    12. Never raise. Malformed records, non-`dict` values, and unknown types leave the run unresolved.
  - Depends on: E-01
  - Expected outcome: The adapter turns each fixture `qstat` response into the observation described above, with at most 200 IDs per call and no exception for any malformed input.
  - Execution state: pending

### Task group 3: Tests

- [ ] E-03 Create `tests/test_reconcile_pbs.py`. Model it on `tests/test_reconcile_slurm.py`: build `ReconciliationCandidate` values directly, pass a fake `runner` that records each command and returns `subprocess.CompletedProcess`, and assert on observations, warnings, and recorded commands. Define the `qstat` JSON fixtures in the test module from the format in research `f13s5j`, and say in a module comment that they are synthesized, not captured from a cluster. Cover:
  - Constructor validation for `batch_size` (1 and 200 accepted; 0, 201, and `True` rejected) and `timeout_seconds` (0, `NaN`, and `True` rejected).
  - `can_handle` accepts `"1234.srv"`, `"1234[5].srv"`, and `"1234[].srv"` with task `"5"`, and rejects `"-x"`, `"1234;rm"`, `"12 34"`, a `job_id` of `True`, and `kind` `"slurm"`.
  - Batching: 450 distinct IDs plus two candidates that share one ID produce 3 calls of 200, 200, and 50 IDs, and both sharing candidates receive an observation.
  - Every command is `[<qstat>, "-x", "-f", "-F", "json", ...]`, and the recorded call uses `shell=False`, `TZ=UTC`, and `LC_ALL=C`.
  - The `_map_pbs_outcome` rows in E-01, each through `reconcile_batch`: `F` with 0, 3, -27, -26, -29, -28, -1, and 271 (signal 15 gives `exit_code` 143 and `signal_name` `"SIGTERM"`); `X` with 0; `R` and `Q` as running; `M` and a missing `Exit_status` as unresolved.
  - Every terminal observation has `confidence == "medium"`.
  - Matching: a record keyed `"1234.srv.example.org"` matches query `"1234.srv"`; two records with the same match key match neither; a subjob key `"1234[5].srv"` matches task 5 only.
  - `stime` and `obittime` in `ctime` form become the expected UTC epochs, and a numeric value is accepted. `resources_used` works in both nested and flat forms.
  - The job-ID reuse guard: a run that started 2 hours after `obittime` stays unresolved and produces the warning.
  - Failure handling: `qstat_bin=""`; a monkeypatched `shutil.which` that returns `None`; `FileNotFoundError`; `subprocess.TimeoutExpired`; non-JSON `stdout`; `stderr` `"qstat: Unknown Job Id 1234.srv"` with empty `stdout` (no warning); a non-zero exit with valid partial JSON; and more than 5 failures (5 warnings plus one `Suppressed` line). No case raises.
  - Privacy: a record that carries `Job_Owner`, `euser`, `exec_host`, and `Variable_List` with marker strings produces an observation whose `evidence` and `detail` contain none of those markers.
  - End to end: `reconcile_runs` with an `AdapterRegistry` that holds only `PbsReconciliationAdapter` writes a `reconciliation.json` that validates against `schemas/reconciliation.schema.json` (with `jsonschema.Draft202012Validator`), and leaves `manifest.json` byte-for-byte unchanged.
  - Depends on: E-01, E-02
  - Expected outcome: `python3 -m pytest tests/test_reconcile_pbs.py -v` passes with zero failures and zero skips.
  - Execution state: pending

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
  - Carrier-Declined: TORQUE has no JSON output, and parsing its text or XML format is a separate feature that no user has asked for.
- Servers with `job_history_enable=false` return no record for finished jobs, so those runs stay unresolved. The documentation child `qdem95` states this requirement.
  - Carrier: qdem95
- Registration in the default registry and the `--reconcile` help text belong to child `6010qd`.
  - Carrier: 6010qd
- Confirming the formats on a live PBS server, and deciding whether the `F` branch may report `high` confidence, are carried by backlog item `yxptdx`.
  - Carrier: yxptdx

## Scope check

- Over-scope: none. The plan adds one source file and one test file.
- Under-scope: none for Order 2. Registration, CLI tests, and documentation belong to `6010qd` and `qdem95`.

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_pbs.py -v`
2. `for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile/pbs.py || exit 1; done`

## Spec / documentation sync

N/A for Order 2. No spec governs reconciliation. Child `qdem95` (Order 6) documents the adapter.

## Open questions

### OQ-01: Does every PBS version report a wall-time kill as `-29`?

- Blocking: no
- Status: deferred
- Owner: maintainer
- Resolution or deferral rationale: Research `f13s5j` found `JOB_EXEC_KILL_WALLTIME = -29` in OpenPBS `job.h`. Some sites may instead see `256 + 15` when the job shell receives `SIGTERM`. The plan maps `-29` to `timeout` and maps `256 + N` to `failed` with the signal recorded, so neither case produces a wrong reason. A live-cluster check is needed to learn which form a given server uses.
- Carrier: yxptdx

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the `PASSED` lines of `python3 -m pytest tests/test_reconcile_pbs.py -v` for the `can_handle` tests, the matching tests, and each `_map_pbs_outcome` row (0, 3, -27, -26, -29, -28, -1, 271, `R`, `Q`, `M`, and missing `Exit_status`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `PASSED` lines for the batching test (3 calls of 200, 200, and 50), the command and environment test, the reuse-guard test, every failure-handling test, the privacy test, and the `medium` confidence test. Paste the three-platform `mypy` output showing `Success: no issues found` for `linux`, `win32`, and `darwin`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `PASSED` line of the end-to-end schema test and the final summary line of `python3 -m pytest tests/test_reconcile_pbs.py -v`, showing zero failed and zero skipped.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** OQ-01 is deferred and non-blocking, and backlog item `yxptdx` carries it.
2. **Scope fence:** Edit only `src/pubrun/reconcile/pbs.py` and `tests/test_reconcile_pbs.py`. Do not register the adapter. If `src/pubrun/reconcile/_scheduler_cli.py` lacks a helper this plan needs, stop and report rather than editing it. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit hgfk8u -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize hgfk8u --actor '<agent/model>' --message '<summary>' --apply`.
