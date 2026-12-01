# IPD: Batched LSF bjobs reconciliation adapter

- Date: 2026-11-30
- Kind: child
- Concern: A Load Sharing Facility (LSF) job killed for exceeding its memory or run-time limit exits without running `pubrun` finalization, so its run stays `running` in `pubrun status`. Backlog item `fw6yj1` asks for an out-of-band adapter that reads the outcome from `bjobs`.
- Scope: Add `LsfReconciliationAdapter` in `src/pubrun/reconcile/lsf.py`. It runs batched `bjobs -a -json -o "<fields>"` calls (at most 200 job IDs per call) through the shared helpers from `nayeq7`, maps `STAT`, `EXIT_CODE`, and the `EXIT_REASON` keyword to a reconciliation observation, and caps every terminal verdict at `medium` confidence. Add `tests/test_reconcile_lsf.py`, which drives the adapter with a fake `runner` and fixture output. Registration in the default registry belongs to child `6010qd`.
- Scope-Paths: src/pubrun/reconcile/lsf.py, tests/test_reconcile_lsf.py
- Item-Dependencies: executed:nayeq7
- Status: to-review
- Work-Kind: feature
- Priority: low
- From-Backlog: fw6yj1
- Set: sched-recon
- Order: 3
- Highest E allocated: 03
- Author: Claude Opus 5.5
- Id: vz6eqy

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): status set to to-review
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Let `pubrun status --reconcile` close out LSF runs that died without finalizing. The adapter reads `bjobs` records for IBM Spectrum LSF 10.1 and later, writes a `reconciliation.json` sidecar for each finished job, and leaves the run unresolved whenever the record is missing, unparseable, or ambiguous. `bjobs` keeps finished jobs only for the cluster's `CLEAN_PERIOD` (one hour by default), so runs older than that stay unresolved.

### LSF reconciliation flow

```mermaid
flowchart TD
    IN["Candidates with scheduler.kind == lsf"] --> ID{"Valid LSF query ID?"}
    ID -->|"No"| SKIP["Skip (can_handle is False)"]
    ID -->|"Yes"| BIN{"bjobs found?"}
    BIN -->|"No"| W1["One warning; leave all unresolved"]
    BIN -->|"Yes"| CALL["bjobs -a -json -o fields, at most 200 IDs per call, TZ=UTC, LC_ALL=C, LSB_DISPLAY_YEAR=Y"]
    CALL --> JSON{"stdout parses as JSON with a RECORDS list?"}
    JSON -->|"No"| W2["Bounded warning; leave chunk unresolved"]
    JSON -->|"Yes"| MATCH{"One non-ERROR record for the job and index?"}
    MATCH -->|"No"| UNR["Unresolved (not found, purged, or ambiguous)"]
    MATCH -->|"Yes"| GUARD{"Run start fits the job's start and finish times?"}
    GUARD -->|"No"| W3["Bounded warning; unresolved (reused job ID)"]
    GUARD -->|"Yes"| STATE{"STAT"}
    STATE -->|"PEND PSUSP USUSP SSUSP RUN WAIT PROV"| RUN["Not terminal: status running"]
    STATE -->|"DONE"| OK["completed; confidence medium"]
    STATE -->|"EXIT"| MAP["Map EXIT_REASON keyword, then EXIT_CODE; confidence medium"]
    STATE -->|"UNKWN ZOMBI other"| UNR
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: LSF ID, record, and state helpers

- [ ] E-01 Create `src/pubrun/reconcile/lsf.py` (standard library only, `from __future__ import annotations`) with these module-level helpers. Import shared helpers from `pubrun.reconcile._scheduler_cli` (added by `nayeq7`); do not copy them.
  - `_LSF_FIELDS = "jobid jobindex stat exit_code exit_reason start_time finish_time run_time max_mem"`.
  - `_LSF_JOB_ID_RE = re.compile(r"\A[0-9]{1,20}\Z")` and `_LSF_RECORD_ID_RE = re.compile(r"\A([0-9]{1,20})(?:\[([0-9]{1,10})\])?\Z")`.
  - `_lsf_query(candidate) -> Optional[Tuple[str, Optional[str]]]`. Call `scheduler_ids(candidate, "lsf")`. Return `None` when `job_id` does not match `_LSF_JOB_ID_RE`. When `array_task_id` is all digits and its integer value is greater than 0, return `(job_id, str(int(array_task_id)))`. Otherwise return `(job_id, None)`.
  - `_lsf_query_token(job_id, index) -> str`. Return `"<job_id>[<index>]"` for an array element and `job_id` otherwise. `bjobs` accepts both forms.
  - `_lsf_record_key(record) -> Optional[Tuple[str, Optional[str]]]`. Upper-case every key of the record first. Parse `JOBID` with `_LSF_RECORD_ID_RE`. Take the index from the bracket when present, otherwise from `JOBINDEX` when it is all digits and greater than 0. Return `None` when `JOBID` does not parse. This accepts both array shapes listed as unverified in research `f13s5j`: `JOBID "123"` with `JOBINDEX "4"`, and `JOBID "123[4]"`.
  - `_lsf_index_records(payload) -> Dict[Tuple[str, Optional[str]], Dict[str, Any]]`. Accept only a `dict` whose `RECORDS` (any key case) is a `list`. Skip a record that is not a `dict` or that carries a non-empty `ERROR` value, because LSF reports a job it cannot find that way. Index each remaining record under `_lsf_record_key`. When two records share a key, remove that key, so the run stays unresolved rather than taking a guess.
  - `_lsf_value(record, name) -> Optional[str]`. Return the stripped string value of an upper-case key, or `None` for a missing value, a non-string, `""`, or `"-"`.
  - `_lsf_exit_reason_keyword(raw) -> Optional[str]`. Return the first token matching `\bTERM_[A-Z_]{1,40}\b` in the sanitized text, or `None`.
  - Frozen sets `_LSF_ACTIVE_STATES = {"PEND", "PSUSP", "USUSP", "SSUSP", "RUN", "WAIT", "PROV"}`, `_LSF_MEMORY_REASONS = {"TERM_MEMLIMIT", "TERM_SWAP"}`, `_LSF_TIME_REASONS = {"TERM_RUNLIMIT", "TERM_CPULIMIT", "TERM_DEADLINE"}`, `_LSF_PREEMPT_REASONS = {"TERM_PREEMPT"}`, and `_LSF_CANCEL_REASONS = {"TERM_OWNER", "TERM_ADMIN", "TERM_FORCE_OWNER", "TERM_FORCE_ADMIN"}`.
  - `_map_lsf_outcome(stat: str, exit_code: Optional[int], keyword: Optional[str]) -> Tuple[bool, str, str, Optional[int], Optional[int], Optional[str]]`, returning `(terminal, status, reason, exit_code, signal, signal_name)`:
    - A state in `_LSF_ACTIVE_STATES` gives `(False, "running", "lsf_active", None, None, None)`.
    - `DONE` gives `(True, "completed", "completed", 0, None, None)`.
    - `EXIT` with a keyword in `_LSF_MEMORY_REASONS` gives `(True, "crashed", "oom_killed", exit_code, None, None)`.
    - `EXIT` with a keyword in `_LSF_TIME_REASONS` gives `(True, "crashed", "timeout", exit_code, None, None)`.
    - `EXIT` with a keyword in `_LSF_PREEMPT_REASONS` gives `(True, "interrupted", "preempted", exit_code, None, None)`.
    - `EXIT` with a keyword in `_LSF_CANCEL_REASONS` gives `(True, "interrupted", "cancelled", exit_code, None, None)`.
    - `EXIT` with any other keyword, or none, and an `exit_code` from 129 to 192 whose `signal_exit_fields(exit_code - 128)` is not `None`, gives `(True, "crashed", "failed", exit_code, sig, name)`.
    - `EXIT` otherwise gives `(True, "failed", "failed", exit_code, None, None)`. `exit_code` may be `None`.
    - Any other state, including `UNKWN` and `ZOMBI`, gives `(False, "unresolved", "lsf_unknown", None, None, None)`.
  - Depends on: none
  - Expected outcome: Each helper returns the stated value for each listed input.
  - Execution state: pending

### Task group 2: `LsfReconciliationAdapter`

- [ ] E-02 Add `class LsfReconciliationAdapter` to `src/pubrun/reconcile/lsf.py`, conforming to `pubrun.reconcile.base.ReconciliationAdapter`:
  - Class attributes `name: str = "lsf"` and `priority: int = 12`. The priority places LSF after `slurm` (10) and `pbs` (11) and before `local` (20).
  - Constructor `__init__(self, batch_size: int = SCHED_MAX_BATCH_SIZE, timeout_seconds: float = SCHED_DEFAULT_TIMEOUT_SECONDS, bjobs_bin: Optional[str] = None, runner: Optional[Callable[..., Any]] = None)`. Validate with `validate_batch_size` and `validate_timeout_seconds`. Default `runner` to `subprocess.run`.
  - `can_handle(candidate)` returns `_lsf_query(candidate) is not None`.
  - `reconcile_batch(candidates)`:
    1. Collect `(candidate, (job_id, index))` pairs. Return an empty `AdapterBatchResult` with no warning, and without searching `PATH`, when no candidate is eligible.
    2. Resolve `bjobs` with `resolve_binary(bjobs_bin, "bjobs")`. When it is `None`, return one warning: `"LSF bjobs was not found on PATH; skipping LSF reconciliation."`.
    3. Build the environment with `build_scheduler_env(strip_names=("LSB_BJOBS_FORMAT", "LSB_HMS_TIME_FORMAT"), overrides={"LSB_DISPLAY_YEAR": "Y"})`. Keep `LSF_ENVDIR` and every other `LSF_*` variable, because `bjobs` needs them to find the cluster.
    4. For each chunk from `chunk_ids(query_tokens, self.batch_size)`, run `[bjobs, "-a", "-json", "-o", _LSF_FIELDS, *chunk]` with `run_scheduler_cmd`.
       - On `FileNotFoundError` or `OSError`, add one warning and stop all remaining chunks.
       - On `subprocess.TimeoutExpired`, add one warning and continue with the next chunk.
       - Parse `stdout` with `json.loads(stdout, strict=False)`. When `stdout` is empty or does not parse, leave the chunk unresolved and add a warning, except when every non-empty `stderr` line contains `is not found` (case-insensitive).
       - Treat exit codes `0` and `255` the same way, because `LSB_BJOBS_CONSISTENT_EXIT_CODE=Y` makes `bjobs` exit `255` when some jobs are not found. Parse the records that are present.
       - Route every warning through one `BoundedWarnings("bjobs")`.
    5. Look up each pair by `(job_id, index)` in the index. Leave the run unresolved when the key is absent.
    6. Read `STAT` (upper-case), `EXIT_CODE`, `EXIT_REASON`, `START_TIME`, `FINISH_TIME`, `RUN_TIME`, and `MAX_MEM` with `_lsf_value`. Parse `EXIT_CODE` as a non-negative `int` or `None`. Convert the times with `parse_scheduler_timestamp_utc`, which returns `None` for an estimated time (one that ends in ` L`, ` E`, or ` X`). Convert `RUN_TIME` with `parse_duration_seconds` and `MAX_MEM` with `parse_memory_bytes`.
    7. When `start_time_matches(candidate.started_at_utc, start, finish)` is `False`, leave the run unresolved and add the warning `"LSF job <token> record does not match the run start time; the job ID may have been reused."`.
    8. Call `_map_lsf_outcome` with the keyword from `_lsf_exit_reason_keyword`. Emit an observation for `terminal=True` and for `status="running"`. Emit nothing for `unresolved`.
    9. Every emitted observation uses `adapter="lsf"` and `confidence="medium"`. Set `started_at_utc`, `ended_at_utc` (terminal records only), and `elapsed_seconds` (from `RUN_TIME`, otherwise `max(0.0, ended - started)` when both times exist).
    10. Build `evidence` only from this allowlist: `query_source` (`"bjobs"`), `job_id`, `job_index`, `stat`, `exit_code`, `exit_reason_keyword` (the `TERM_*` keyword only, never the free text that follows it), and `max_mem_bytes`. Never copy user names, host names, the command line, the job name, or any other field into evidence or detail.
    11. Build `detail` as `"LSF job <token>: STAT=<s>[, EXIT_CODE=<n>][, <keyword>]."` from sanitized values.
    12. Never raise. Malformed records, non-`dict` values, and unknown types leave the run unresolved.
  - Depends on: E-01
  - Expected outcome: The adapter turns each fixture `bjobs` response into the observation described above, with at most 200 IDs per call and no exception for any malformed input.
  - Execution state: pending

### Task group 3: Tests

- [ ] E-03 Create `tests/test_reconcile_lsf.py`. Model it on `tests/test_reconcile_slurm.py`: build `ReconciliationCandidate` values directly, pass a fake `runner` that records each command and environment and returns `subprocess.CompletedProcess`, and assert on observations, warnings, and recorded commands. Define the `bjobs` JSON fixtures in the test module from the format in research `f13s5j`, and say in a module comment that they are synthesized, not captured from a cluster. Cover:
  - Constructor validation for `batch_size` (1 and 200 accepted; 0, 201, and `True` rejected) and `timeout_seconds` (0, `NaN`, and `True` rejected).
  - `can_handle` accepts `"1234"` and `"1234"` with task `"7"`, and rejects `"-a"`, `"1234[7]"` as a `job_id`, `"12 34"`, a `job_id` of `True`, and `kind` `"pbs"`. A task of `"0"` queries the plain job ID.
  - Batching: 450 distinct IDs produce 3 calls of 200, 200, and 50 IDs. An array candidate sends `"1234[7]"`.
  - Every command is `[<bjobs>, "-a", "-json", "-o", _LSF_FIELDS, ...]`, and the recorded call uses `shell=False`, `TZ=UTC`, `LC_ALL=C`, and `LSB_DISPLAY_YEAR=Y`, and lacks an inherited `LSB_BJOBS_FORMAT`.
  - The `_map_lsf_outcome` rows in E-01, each through `reconcile_batch`: `DONE`; `EXIT` with `TERM_MEMLIMIT`, `TERM_SWAP`, `TERM_RUNLIMIT`, `TERM_CPULIMIT`, `TERM_DEADLINE`, `TERM_PREEMPT`, `TERM_OWNER`, and `TERM_FORCE_ADMIN`; `EXIT` with exit code 137 and no keyword (signal 9, `"SIGKILL"`); `EXIT` with exit code 3; `RUN` and `PEND` as running; `UNKWN` and `ZOMBI` as unresolved. Include one `EXIT_REASON` that carries a keyword followed by free text, and show that the free text is absent from `evidence` and `detail`.
  - Every terminal observation has `confidence == "medium"`.
  - Matching: both array shapes (`JOBID "1234"` with `JOBINDEX "7"`, and `JOBID "1234[7]"`) match task 7; an `ERROR` record leaves the run unresolved with no warning; two records with the same key leave the run unresolved; lower-case keys are accepted.
  - Times: `"Nov 30 10:00:00 2026"` and `"Nov 30 2026 10:00"` become the expected UTC epochs; a `FINISH_TIME` ending in ` L` gives `ended_at_utc is None`; `RUN_TIME` `"3600 second(s)"` and `"01:00:00"` both give 3600.0; `MAX_MEM` `"123 Mbytes"` gives 128974848.
  - The job-ID reuse guard: a run that started 2 hours after `FINISH_TIME` stays unresolved and produces the warning.
  - Failure handling: `bjobs_bin=""`; a monkeypatched `shutil.which` that returns `None`; `FileNotFoundError`; `subprocess.TimeoutExpired`; non-JSON `stdout`; `stderr` `"Job <1234> is not found"` with empty `stdout` (no warning); exit code 255 with valid partial JSON; and more than 5 failures (5 warnings plus one `Suppressed` line). No case raises.
  - End to end: `reconcile_runs` with an `AdapterRegistry` that holds only `LsfReconciliationAdapter` writes a `reconciliation.json` that validates against `schemas/reconciliation.schema.json` (with `jsonschema.Draft202012Validator`), and leaves `manifest.json` byte-for-byte unchanged.
  - Depends on: E-01, E-02
  - Expected outcome: `python3 -m pytest tests/test_reconcile_lsf.py -v` passes with zero failures and zero skips.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/capture/scheduler.py::get_scheduler_info` stores `LSB_JOBID` as `scheduler.job_id`. For an array element (`LSB_JOBINDEX` greater than 0) it also stores `array_job_id` (the same `LSB_JOBID`) and `array_task_id` (the index). So `job_id` is the array job number and the index is separate.
- `src/pubrun/reconcile/engine.py::reconcile_runs` writes a sidecar for `terminal=True`, reports `still_running` for `terminal=False` with `status="running"`, and passes any run without an observation to the next adapter.
- `src/pubrun/reconcile/slurm.py::_map_slurm_state` maps cancellation and preemption to `interrupted` and memory and time limits to `crashed`. This plan uses the same status for the same cause.
- `src/pubrun/status.py::_remote_lock_reconciled` lets `pubrun clean` and the Terminal User Interface (TUI) delete a remote-locked run without `--force-remote-locks` only for a `high`-confidence sidecar.
- `src/pubrun/report/crash_diag.py::_eval_reconciliation_candidate` turns the reasons `oom_killed`, `timeout`, `cancelled`, and `preempted` into crash diagnoses.
- `tests/conftest.py` removes ambient `LSB_*` variables, so the tests do not depend on the host.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `LSF-01` | functionality | Medium | Medium | Domain Expert | LSF memory and run-limit kills leave runs stuck in `running`. `bjobs` exposes `EXIT_REASON` keywords (`TERM_MEMLIMIT`, `TERM_RUNLIMIT`) that name the cause. |
| `LSF-02` | correctness | High | Low | Domain Expert | Without `LSB_DISPLAY_YEAR=Y`, `bjobs` omits the year from times. The adapter sets it and refuses to guess a year. |
| `LSF-03` | correctness | Medium | Low | Skeptic | The JSON shape of an array element is unverified. Accepting both shapes, and dropping duplicate keys, avoids a wrong match. |
| `LSF-04` | safety | High | Low | Skeptic | The formats were never checked on a live LSF cluster. A `medium` confidence cap stops `pubrun clean` from deleting a remote-locked run on this adapter's word alone. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/reconcile/lsf.py`): ID validation, record indexing and matching, and the `STAT`, `EXIT_REASON`, and `EXIT_CODE` mapping.
2. `E-02` (`src/pubrun/reconcile/lsf.py`): `LsfReconciliationAdapter` with batched `bjobs` calls, failure handling, the reuse guard, and allowlisted evidence.
3. `E-03` (`tests/test_reconcile_lsf.py`): behavior tests with a fake runner, plus an end-to-end schema check.

## Deferred / out of scope (with reason)

- A `bhist` or `bacct` fallback for jobs that ended more than `CLEAN_PERIOD` seconds ago is not part of this plan. Their text output wraps lines and needs a live cluster to parse safely. Such runs stay unresolved.
  - Carrier: yxptdx
- Registration in the default registry and the `--reconcile` help text belong to child `6010qd`.
  - Carrier: 6010qd
- Documenting the `CLEAN_PERIOD` limit belongs to child `qdem95`.
  - Carrier: qdem95
- Confirming the formats on a live LSF cluster, and deciding whether `DONE` and keyword-mapped `EXIT` records may report `high` confidence, are carried by backlog item `yxptdx`.
  - Carrier: yxptdx

## Scope check

- Over-scope: none. The plan adds one source file and one test file.
- Under-scope: none for Order 3. Registration, CLI tests, and documentation belong to `6010qd` and `qdem95`.

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_lsf.py -v`
2. `for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile/lsf.py || exit 1; done`

## Spec / documentation sync

N/A for Order 3. No spec governs reconciliation. Child `qdem95` (Order 6) documents the adapter.

## Open questions

### OQ-01: How does `bjobs -json` report an array element, and does `EXIT_CODE` carry `128 + signal` for a signal kill?

- Blocking: no
- Status: deferred
- Owner: maintainer
- Resolution or deferral rationale: Research `f13s5j` could not confirm either point. The plan accepts both array shapes and maps an `EXIT_CODE` from 129 to 192 to `failed` with the signal recorded, which is never a wrong cause, only a less specific one. A live-cluster check is needed to confirm the shapes.
- Carrier: yxptdx

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the `PASSED` lines of `python3 -m pytest tests/test_reconcile_lsf.py -v` for the `can_handle` tests, both array-shape matching tests, the `ERROR` record test, the duplicate-key test, and each `_map_lsf_outcome` row (`DONE`, the eight `TERM_*` keywords, exit code 137, exit code 3, `RUN`, `PEND`, `UNKWN`, and `ZOMBI`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `PASSED` lines for the batching test, the command and environment test, the time, run-time, and memory tests, the reuse-guard test, every failure-handling test, the free-text privacy test, and the `medium` confidence test. Paste the three-platform `mypy` output showing `Success: no issues found` for `linux`, `win32`, and `darwin`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `PASSED` line of the end-to-end schema test and the final summary line of `python3 -m pytest tests/test_reconcile_lsf.py -v`, showing zero failed and zero skipped.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** OQ-01 is deferred and non-blocking, and backlog item `yxptdx` carries it.
2. **Scope fence:** Edit only `src/pubrun/reconcile/lsf.py` and `tests/test_reconcile_lsf.py`. Do not register the adapter. If `src/pubrun/reconcile/_scheduler_cli.py` lacks a helper this plan needs, stop and report rather than editing it. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit vz6eqy -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize vz6eqy --actor '<agent/model>' --message '<summary>' --apply`.
