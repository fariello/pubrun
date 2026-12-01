# IPD: Batched LSF bjobs reconciliation adapter

- Date: 2026-11-30
- Kind: child
- Concern: A Load Sharing Facility (LSF) job killed for exceeding its memory or run-time limit exits without running `pubrun` finalization, so its run stays `running` in `pubrun status`. Backlog item `fw6yj1` asks for an out-of-band adapter that reads the outcome from `bjobs`.
- Scope: Add `LsfReconciliationAdapter` in `src/pubrun/reconcile/lsf.py`. It runs batched `bjobs -a -json -o "<fields>"` calls (at most 200 job IDs per call) through the shared helpers from `nayeq7`, maps `STAT`, `EXIT_CODE`, and the `EXIT_REASON` keyword to a reconciliation observation, and caps every terminal verdict at `medium` confidence. Add `tests/test_reconcile_lsf.py`, which drives the adapter with a fake `runner` and fixture output. Registration in the default registry belongs to child `6010qd`.
- Scope-Paths: src/pubrun/reconcile/lsf.py, tests/test_reconcile_lsf.py
- Item-Dependencies: executed:nayeq7
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: low
- From-Backlog: fw6yj1
- Set: sched-recon
- Order: 3
- Highest E allocated: 03
- Author: Claude Opus 5.5
- Id: vz6eqy

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: vz6eqy verified (set sched-recon, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-005
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Let `pubrun status --reconcile` close out LSF runs that died without finalizing. The adapter reads `bjobs` JavaScript Object Notation (JSON) records for IBM Spectrum LSF 10.1 and later in Coordinated Universal Time (UTC), writes a `reconciliation.json` sidecar for each finished job, and leaves the run unresolved whenever the record is missing, unparseable, or ambiguous. `bjobs` keeps finished jobs only for the cluster's `CLEAN_PERIOD` (one hour by default), so runs older than that stay unresolved.

### LSF reconciliation flow

```mermaid
flowchart TD
    IN["Candidates with scheduler.kind == lsf"] --> ID{"Valid LSF query ID?"}
    ID -->|"No"| SKIP["Skip (can_handle is False)"]
    ID -->|"Yes"| BIN{"bjobs found?"}
    BIN -->|"No"| W1["One warning; leave all unresolved"]
    BIN -->|"Yes"| CALL["bjobs -a -json -o fields, at most 200 IDs per call, TZ=UTC, LC_ALL=C, LSB_DISPLAY_YEAR=Y"]
    CALL --> JSON{"stdout parses as JSON with a RECORDS list?"}
    JSON -->|"No"| W2["Bounded warning (unless stderr reports only not-found); leave chunk unresolved"]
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

- [x] E-01 Create `src/pubrun/reconcile/lsf.py` (module docstring, `from __future__ import annotations`, standard library only, Python 3.8 compatible typing, never importing `pubrun.core`) with these module-level helpers. Import shared helpers from `src/pubrun/reconcile/_scheduler_cli.py` (added by `nayeq7`); do not copy them.
  - `_LSF_FIELDS = "jobid jobindex stat exit_code exit_reason start_time finish_time run_time max_mem"`.
  - `_LSF_JOB_ID_RE = re.compile(r"\A[0-9]{1,20}\Z")`, `_LSF_INDEX_RE = re.compile(r"\A[0-9]{1,10}\Z")`, and `_LSF_RECORD_ID_RE = re.compile(r"\A([0-9]{1,20})(?:\[([0-9]{1,10})\])?\Z")`.
  - `_lsf_query(candidate) -> Optional[Tuple[str, Optional[str]]]`. Call `scheduler_ids(candidate, "lsf")`. Return `None` when `job_id` does not match `_LSF_JOB_ID_RE`. When `array_task_id` matches `_LSF_INDEX_RE` (American Standard Code for Information Interchange (ASCII) digits only; do not use `str.isdigit()`) and its integer value is greater than 0, return `(job_id, str(int(array_task_id)))`. Otherwise return `(job_id, None)`.
  - `_lsf_query_token(job_id, index) -> str`. Return `"<job_id>[<index>]"` for an array element and `job_id` otherwise. `bjobs` accepts both forms.
  - `_lsf_record_key(record) -> Optional[Tuple[str, Optional[str]]]`. Require a `dict` and upper-case only its `str` keys first. Read raw `JOBID` (accept a stripped `str`, or `str(val)` for a non-`bool` non-negative `int`) and parse with `_LSF_RECORD_ID_RE`. When the bracket group is present, convert it to an integer and normalize to `str(int(bracket))` if greater than 0, or `None` if 0. Also read raw `JOBINDEX` (accept a non-`bool` `int > 0`, or a stripped `str` matching `_LSF_INDEX_RE` with `int > 0`, normalized to `str(int(...))`). Return `None` when both a positive bracket index and a positive `JOBINDEX` are present and disagree (ambiguous). Otherwise take the positive bracket index when present, else the positive `JOBINDEX`, else `None`. Return `None` when `JOBID` does not parse. This accepts both array shapes listed as unverified in research `f13s5j`: `JOBID "123"` with `JOBINDEX "4"`, and `JOBID "123[4]"`.
  - `_lsf_index_records(payload, *, indexed: Optional[Dict[Tuple[str, Optional[str]], Dict[str, Any]]] = None, duplicates: Optional[Set[Tuple[str, Optional[str]]]] = None) -> Dict[Tuple[str, Optional[str]], Dict[str, Any]]`. Accept only a `dict` whose `RECORDS` (any key case) is a `list`. For each element, skip if not a `dict`, normalize its `str` keys to upper case into a new `dict`, and skip if `"ERROR"` carries a non-empty value (any non-`None` value other than a string whose stripped value is `""` or `"-"`), because LSF reports a job it cannot find that way. Index each remaining normalized record under `_lsf_record_key`. Track colliding keys in `duplicates`: when a key is already in `duplicates`, skip it; when a key is already in `indexed`, remove it from `indexed` and add it to `duplicates` so neither a third record nor a later chunk can re-insert it.
  - `_lsf_value(record, name) -> Optional[str]`. Require a `dict`, read `record.get(name.upper())` (falling back to a case-insensitive key match if `record` was not normalized), and return the stripped string value, or `None` for a missing value, a non-string, `""`, or `"-"`.
  - `_parse_lsf_exit_code(raw: Any) -> Optional[int]`. Return `raw` for a non-`bool` `int >= 0`; for a `str`, strip and return `int(stripped)` when it matches `_LSF_INDEX_RE`; return `None` otherwise.
  - `_is_not_found_only_stderr(stderr: str) -> bool`. Collect non-empty stripped lines of `stderr` and return `bool(lines) and all("is not found" in line.lower() for line in lines)` (never `True` on empty `stderr`).
  - `_lsf_exit_reason_keyword(raw) -> Optional[str]`. Return the first token matching `\bTERM_[A-Z_]{1,40}\b` in the sanitized text from `sanitize_text(raw)`, or `None`.
  - Frozen sets `_LSF_ACTIVE_STATES = {"PEND", "PSUSP", "USUSP", "SSUSP", "RUN", "WAIT", "PROV"}`, `_LSF_MEMORY_REASONS = {"TERM_MEMLIMIT", "TERM_SWAP"}`, `_LSF_TIME_REASONS = {"TERM_RUNLIMIT", "TERM_CPULIMIT", "TERM_DEADLINE"}`, `_LSF_PREEMPT_REASONS = {"TERM_PREEMPT"}`, and `_LSF_CANCEL_REASONS = {"TERM_OWNER", "TERM_ADMIN", "TERM_FORCE_OWNER", "TERM_FORCE_ADMIN"}`.
  - `_map_lsf_outcome(stat: str, exit_code: Optional[int], keyword: Optional[str]) -> Tuple[bool, str, str, Optional[int], Optional[int], Optional[str]]`, returning `(terminal, status, reason, exit_code, signal, signal_name)`:
    - A state in `_LSF_ACTIVE_STATES` gives `(False, "running", "lsf_active", None, None, None)`.
    - `DONE` gives `(True, "completed", "completed", 0, None, None)`.
    - `EXIT` with a keyword in `_LSF_MEMORY_REASONS` gives `(True, "crashed", "oom_killed", exit_code, None, None)`.
    - `EXIT` with a keyword in `_LSF_TIME_REASONS` gives `(True, "crashed", "timeout", exit_code, None, None)`.
    - `EXIT` with a keyword in `_LSF_PREEMPT_REASONS` gives `(True, "interrupted", "preempted", exit_code, None, None)`.
    - `EXIT` with a keyword in `_LSF_CANCEL_REASONS` gives `(True, "interrupted", "cancelled", exit_code, None, None)`.
    - `EXIT` with any other keyword, or none, and a non-`bool` `int` `exit_code` from 129 to 192 whose `signal_exit_fields(exit_code - 128)` is not `None`, gives `(True, "crashed", "failed", exit_code, sig, name)`.
    - `EXIT` otherwise gives `(True, "failed", "failed", exit_code, None, None)`. `exit_code` may be `None`.
    - Any other state, including `UNKWN` and `ZOMBI`, gives `(False, "unresolved", "lsf_unknown", None, None, None)`.
  - Depends on: none
  - Expected outcome: Each helper returns the stated value for each listed input.
  - Execution state: performed

### Task group 2: `LsfReconciliationAdapter`

- [x] E-02 Add `class LsfReconciliationAdapter` to `src/pubrun/reconcile/lsf.py`, conforming to `src/pubrun/reconcile/base.py::ReconciliationAdapter`:
  - Class attributes `name: str = "lsf"` and `priority: int = 12`. The priority places LSF after `slurm` (10) and `pbs` (11) and before `local` (20).
  - Constructor `__init__(self, batch_size: int = SCHED_MAX_BATCH_SIZE, timeout_seconds: float = SCHED_DEFAULT_TIMEOUT_SECONDS, bjobs_bin: Optional[str] = None, runner: Optional[Callable[..., Any]] = None)`. Validate with `validate_batch_size` and `validate_timeout_seconds`. Default `runner` to `subprocess.run`.
  - `can_handle(candidate)` returns `_lsf_query(candidate) is not None`.
  - `reconcile_batch(candidates)`:
    1. Collect `(candidate, (job_id, index))` pairs. Return an empty `AdapterBatchResult` with no warning, and without searching `PATH`, when no candidate is eligible.
    2. Resolve `bjobs` with `resolve_binary(bjobs_bin, "bjobs")`. When it is `None`, return one warning: `"LSF bjobs was not found on PATH; skipping LSF reconciliation."`.
    3. Build the environment with `build_scheduler_env(strip_names=("LSB_BJOBS_FORMAT", "LSB_HMS_TIME_FORMAT"), overrides={"LSB_DISPLAY_YEAR": "Y"})`. Keep `LSF_ENVDIR` and every other `LSF_*` variable, because `bjobs` needs them to find the cluster.
    4. Create one `warnings = BoundedWarnings("bjobs")`, one `indexed: Dict[Tuple[str, Optional[str]], Dict[str, Any]] = {}`, and one `duplicates: Set[Tuple[str, Optional[str]]] = set()` for the batch. For each chunk from `chunk_ids(query_tokens, self.batch_size)`, run `[bjobs, "-a", "-json", "-o", _LSF_FIELDS, *chunk]` with `run_scheduler_cmd`.
       - On `OSError` (including `FileNotFoundError`), add one sanitized warning and stop all remaining chunks.
       - On `subprocess.TimeoutExpired`, add one warning and continue with the next chunk.
       - Coerce non-string `stdout` or `stderr` attributes on the returned process object to `""`.
       - Parse `stdout` with `json.loads(stdout, strict=False)`. Require a `dict` payload whose `RECORDS` (any key case) is a `list`. When `stdout` is blank, fails to parse, or does not have that shape, leave the chunk unresolved and add a warning (including `truncate_snippet(stderr)` when `stderr` is non-empty), except when `_is_not_found_only_stderr(stderr)` is `True`.
       - Treat exit codes `0` and `255` the same way, because `LSB_BJOBS_CONSISTENT_EXIT_CODE=Y` makes `bjobs` exit `255` when some jobs are not found. Merge parsed records into `indexed` and `duplicates` via `_lsf_index_records(payload, indexed=indexed, duplicates=duplicates)`. When `returncode` is neither `0` nor `255` and `RECORDS` is empty (and `_is_not_found_only_stderr(stderr)` is `False`), add a bounded warning with `returncode` and `truncate_snippet(stderr)`.
       - Route every batch and per-candidate warning through the single `BoundedWarnings("bjobs")` instance.
    5. Look up each pair by `(job_id, index)` in `indexed`. Leave the run unresolved when the key is absent.
    6. Read `STAT` (upper-case, defaulting to `""` when `None`), `EXIT_REASON`, `START_TIME`, `FINISH_TIME`, `RUN_TIME`, and `MAX_MEM` with `_lsf_value`. Parse `EXIT_CODE` with `_parse_lsf_exit_code(record.get("EXIT_CODE"))` (accepting both string and JSON integer values, rejecting `bool` and negative integers). Convert the times with `parse_scheduler_timestamp_utc`, which returns `None` for an estimated time (one that ends in ` L`, ` E`, or ` X`). Convert `RUN_TIME` with `parse_duration_seconds` and `MAX_MEM` with `parse_memory_bytes`.
    7. When `start_time_matches(candidate.started_at_utc, start, finish)` is `False`, leave the run unresolved and add the warning `"LSF job <token> record does not match the run start time; the job ID may have been reused."` through the same `BoundedWarnings("bjobs")` instance.
    8. Call `_map_lsf_outcome` with the keyword from `_lsf_exit_reason_keyword`. Emit an observation for `terminal=True` and for `status="running"`. Emit nothing for `unresolved`.
    9. Every emitted observation uses `adapter="lsf"` and `confidence="medium"`, with `exit_code`, `signal`, and `signal_name` from `_map_lsf_outcome` (all `None` for active states). Set `started_at_utc`, `ended_at_utc` (terminal records only; `None` for active states), and `elapsed_seconds` (from `RUN_TIME`, otherwise `max(0.0, diff)` where `diff = ended_at_utc - started_at_utc` when both exist and `math.isfinite(diff)` is `True`).
    10. Build `evidence` only from this allowlist: `query_source` (`"bjobs"`), `job_id` (`str`), `job_index` (`Optional[str]`), `stat`, `exit_code` (the mapped `exit_code`: `0` for `DONE`, parsed `int` or `None` for `EXIT`, `None` for active states), `exit_reason_keyword` (the `TERM_*` keyword only, never the free text that follows it), and `max_mem_bytes`. Never copy user names, host names, the command line, the job name, or any other field into evidence or detail.
    11. Build `detail` from sanitized values as `"LSF job <token>: STAT=<s>[, EXIT_CODE=<n>][, <keyword>]."`, including `EXIT_CODE=<n>` only when `terminal and mapped_exit_code is not None` and `<keyword>` only when `terminal and keyword is not None` (never emitting `EXIT_CODE=None` for active jobs), and cap it at 500 characters with `truncate_snippet(..., 500)`.
    12. Never raise. Malformed records, non-`dict` values, and unknown types leave the run unresolved. Return `AdapterBatchResult(observations=observations, warnings=tuple(warnings.finish()))`.
  - Depends on: E-01
  - Expected outcome: The adapter turns each fixture `bjobs` response into the observation described above, with at most 200 IDs per call and no exception for any malformed input.
  - Execution state: performed

### Task group 3: Tests

- [x] E-03 Create `tests/test_reconcile_lsf.py`. Model it on `tests/test_reconcile_slurm.py`: build `ReconciliationCandidate` values directly, pass a fake `runner` that records each command and environment and returns `subprocess.CompletedProcess`, and assert on observations, warnings, and recorded commands. Define the `bjobs` JSON fixtures in the test module from the format in research `f13s5j`, and say in a module comment that they are synthesized, not captured from a cluster. Cover:
  - Constructor validation for `batch_size` (1 and 200 accepted; 0, 201, and `True` rejected) and `timeout_seconds` (0, `NaN`, and `True` rejected).
  - `can_handle` accepts `"1234"` and `"1234"` with task `"7"`, and rejects `"-a"`, `"1234[7]"` as a `job_id`, `"12 34"`, a `job_id` of `True`, and `kind` `"pbs"`. A task of `"0"` or a Unicode superscript digit `"²"` queries the plain job ID without raising; leading-zero task `"07"` normalizes to `"1234[7]"`.
  - Batching: 450 distinct IDs produce 3 calls of 200, 200, and 50 IDs. An array candidate sends `"1234[7]"`. An empty or non-LSF candidate list makes zero `shutil.which` calls and returns empty observations with no warnings.
  - Every command is `[<bjobs>, "-a", "-json", "-o", _LSF_FIELDS, ...]`, and the recorded call uses `shell=False`, `TZ=UTC`, `LC_ALL=C`, and `LSB_DISPLAY_YEAR=Y`, removes inherited `LSB_BJOBS_FORMAT` and `LSB_HMS_TIME_FORMAT`, and preserves `LSF_ENVDIR`.
  - All `_map_lsf_outcome` rows in E-01, each through `reconcile_batch`: `DONE`; `EXIT` with all ten `TERM_*` keywords (`TERM_MEMLIMIT`, `TERM_SWAP`, `TERM_RUNLIMIT`, `TERM_CPULIMIT`, `TERM_DEADLINE`, `TERM_PREEMPT`, `TERM_OWNER`, `TERM_ADMIN`, `TERM_FORCE_OWNER`, `TERM_FORCE_ADMIN`); `EXIT` with exit code 137 (string and JSON int) and no keyword (signal 9, `"SIGKILL"`); `EXIT` with boundary exit codes 128 and 193, exit code 3, missing/`"-"` exit code (`exit_code is None`), and unrecognized keyword `TERM_LOAD` falling through to signal or `failed`; `RUN` and `PEND` as running (with `ended_at_utc is None` and `detail` omitting `EXIT_CODE`); `UNKWN` and `ZOMBI` as unresolved. Include one `EXIT_REASON` that carries a keyword followed by free text, and show that the free text is absent from `evidence` and `detail`.
  - Every terminal observation has `confidence == "medium"`.
  - Matching: both array shapes (`JOBID "1234"` with `JOBINDEX "7"`, JSON int `JOBINDEX 7`, and `JOBID "1234[7]"`) match task 7; conflicting bracket index vs `JOBINDEX` stays unresolved; a non-empty `ERROR` record leaves the run unresolved with no warning while `"ERROR": ""` or `"-"` is kept; two or three records with the same key all stay unresolved; lower-case keys are accepted.
  - Times: `"Nov 30 10:00:00 2026"` and `"Nov 30 2026 10:00"` become the expected UTC epochs; a `FINISH_TIME` ending in ` L` gives `ended_at_utc is None`; `RUN_TIME` `"3600 second(s)"` and `"01:00:00"` both give 3600.0; absent `RUN_TIME` falls back to `ended_at_utc - started_at_utc`; `MAX_MEM` `"123 Mbytes"` gives 128974848.
  - The job-ID reuse guard: a run that started 2 hours after `FINISH_TIME` stays unresolved and produces the warning through `BoundedWarnings("bjobs")`.
  - Failure handling: `bjobs_bin=""`; a monkeypatched `shutil.which` that returns `None`; `FileNotFoundError` / `OSError` (stops remaining chunks); `subprocess.TimeoutExpired` (continues to the next chunk); non-JSON `stdout`; empty `stdout` with empty `stderr` (produces a warning); valid JSON that is not a `dict` or lacks a `list` `RECORDS` value (produces a warning); `stderr` `"Job <1234> is not found"` with empty `stdout` (no warning); exit code 255 with valid partial JSON; exit code 1 with empty `RECORDS` and real `stderr` (produces a warning); and more than 5 failures (5 warnings plus one `Suppressed` line). No case raises.
  - End to end: `reconcile_runs` with an `AdapterRegistry` that holds only `LsfReconciliationAdapter` writes a `reconciliation.json` that validates against `schemas/reconciliation.schema.json` (with `jsonschema.Draft202012Validator`), and leaves `manifest.json` byte-for-byte unchanged.
  - Depends on: E-01, E-02
  - Expected outcome: `python3 -m pytest tests/test_reconcile_lsf.py -v` passes with zero failures and zero skips.
  - Execution state: performed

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
- Confirming the formats on a live LSF cluster, and deciding whether `DONE` and keyword-mapped `EXIT` records may report `high` confidence, are carried by backlog item `yxptdx` (`.aw/records/backlog/blocked/20261130-sched-recon-01-yxptdx-validate-pbs-lsf-and-sge-reconciliation-adapters-o.backlog.md`).
  - Carrier: yxptdx

## Scope check

- Over-scope: none. The plan adds one source file and one test file.
- Under-scope: none for Order 3. Registration, Command-Line Interface (CLI) tests, and documentation belong to `6010qd` and `qdem95`.

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_lsf.py -v`
2. `python3 -m mypy --python-version 3.10 src/pubrun/reconcile/lsf.py` and `for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile/lsf.py || exit 1; done`

## Spec / documentation sync

Not applicable for Order 3. No spec governs reconciliation. Child `qdem95` (Order 6) documents the adapter.

## Open questions

### OQ-01: How does `bjobs -json` report an array element, and does `EXIT_CODE` carry `128 + signal` for a signal kill?

- Blocking: no
- Status: deferred
- Owner: maintainer
- Resolution or deferral rationale: Research `f13s5j` (`.aw/records/research/20261130-sched-recon-01-f13s5j-pbs-lsf-sge-accounting-cli-formats.claude-opus.findings.md`) could not confirm either point. The plan accepts both array shapes and maps an `EXIT_CODE` from 129 to 192 to `failed` with the signal recorded, which is never a wrong cause, only a less specific one. A live-cluster check (tracked in backlog item `yxptdx`) is needed to confirm the shapes.
- Carrier: yxptdx

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `PASSED` lines of `python3 -m pytest tests/test_reconcile_lsf.py -v` for the `can_handle` tests (including Unicode superscript digit and leading-zero normalization), both array-shape matching tests (plus conflicting bracket/`JOBINDEX` rejection), the `ERROR` record tests (non-empty vs blank/`"-"`), the 2- and 3-record duplicate-key tests, and each `_map_lsf_outcome` row (`DONE`, all ten `TERM_*` keywords, exit code 137 as string and JSON integer, boundary exit codes 128 and 193, exit code 3, missing exit code, unrecognized `TERM_LOAD`, `RUN`, `PEND`, `UNKWN`, and `ZOMBI`).
  - Observed evidence:
    ```text
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_can_handle_accepts_valid_lsf_ids_and_normalizes_task PASSED [  1%]
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_lsf[None] PASSED [  3%]
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_lsf[scheduler1] PASSED [  5%]
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_lsf[scheduler2] PASSED [  6%]
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_lsf[scheduler3] PASSED [  8%]
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_lsf[scheduler4] PASSED [ 10%]
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_lsf[scheduler5] PASSED [ 11%]
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_lsf[scheduler6] PASSED [ 13%]
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_lsf[scheduler7] PASSED [ 15%]
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_lsf[scheduler8] PASSED [ 16%]
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_lsf[scheduler9] PASSED [ 18%]
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_lsf[scheduler10] PASSED [ 20%]
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_can_handle_rejects_invalid_and_non_lsf[scheduler11] PASSED [ 22%]
    tests/test_reconcile_lsf.py::TestLsfHelpersAndCanHandle::test_record_key_value_exit_code_stderr_and_keyword_helpers PASSED [ 23%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[DONE-DONE-----completed-completed-0-None-None-None] PASSED [ 30%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[TERM_MEMLIMIT-EXIT-137-TERM_MEMLIMIT: job killed after reaching LSF memory usage limit-crashed-oom_killed-137-None-None-TERM_MEMLIMIT] PASSED [ 32%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[TERM_SWAP-EXIT-137-TERM_SWAP-crashed-oom_killed-137-None-None-TERM_SWAP] PASSED [ 33%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[TERM_RUNLIMIT-EXIT-140-TERM_RUNLIMIT: job killed after reaching LSF run time limit-crashed-timeout-140-None-None-TERM_RUNLIMIT] PASSED [ 35%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[TERM_CPULIMIT-EXIT-152-TERM_CPULIMIT-crashed-timeout-152-None-None-TERM_CPULIMIT] PASSED [ 37%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[TERM_DEADLINE-EXIT-140-TERM_DEADLINE-crashed-timeout-140-None-None-TERM_DEADLINE] PASSED [ 38%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[TERM_PREEMPT-EXIT-143-TERM_PREEMPT-interrupted-preempted-143-None-None-TERM_PREEMPT] PASSED [ 40%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[TERM_OWNER-EXIT-143-TERM_OWNER: job killed by owner-interrupted-cancelled-143-None-None-TERM_OWNER] PASSED [ 42%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[TERM_ADMIN-EXIT-143-TERM_ADMIN-interrupted-cancelled-143-None-None-TERM_ADMIN] PASSED [ 44%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[TERM_FORCE_OWNER-EXIT-137-TERM_FORCE_OWNER-interrupted-cancelled-137-None-None-TERM_FORCE_OWNER] PASSED [ 45%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[TERM_FORCE_ADMIN-EXIT-137-TERM_FORCE_ADMIN-interrupted-cancelled-137-None-None-TERM_FORCE_ADMIN] PASSED [ 47%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[EXIT_137_str-EXIT-137---crashed-failed-137-9-SIGKILL-None] PASSED [ 49%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[EXIT_137_int-EXIT-137---crashed-failed-137-9-SIGKILL-None] PASSED [ 50%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[EXIT_128_boundary-EXIT-128---failed-failed-128-None-None-None] PASSED [ 52%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[EXIT_193_boundary-EXIT-193---failed-failed-193-None-None-None] PASSED [ 54%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[EXIT_3-EXIT-3---failed-failed-3-None-None-None] PASSED [ 55%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[EXIT_missing-EXIT-----failed-failed-None-None-None-None] PASSED [ 57%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[EXIT_TERM_LOAD_signal-EXIT-137-TERM_LOAD-crashed-failed-137-9-SIGKILL-TERM_LOAD] PASSED [ 59%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[EXIT_TERM_LOAD_failed-EXIT-3-TERM_LOAD-failed-failed-3-None-None-TERM_LOAD] PASSED [ 61%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_active_states_running_without_ended_at_or_exit_code_in_detail[RUN] PASSED [ 62%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_active_states_running_without_ended_at_or_exit_code_in_detail[PEND] PASSED [ 64%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_unknown_and_zombi_states_stay_unresolved[UNKWN] PASSED [ 66%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_unknown_and_zombi_states_stay_unresolved[ZOMBI] PASSED [ 67%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_matching_array_shapes_conflicts_lowercase_and_error_records PASSED [ 69%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_duplicate_records_two_and_three_occurrences_stay_unresolved PASSED [ 71%]
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `PASSED` lines for the constructor validation tests, the batching and no-`PATH`-lookup tests, the command and environment test (including `LSB_HMS_TIME_FORMAT` stripping and `LSF_ENVDIR` preservation), the time, run-time, elapsed-fallback, and memory tests, the active-job `ended_at_utc is None` and `detail` test, the reuse-guard test, every failure-handling test (including empty-`stdout`/empty-`stderr`, malformed `RECORDS`, unexpected non-0/non-255 exit code, `OSError` chunk abort, and `TimeoutExpired` continuation), the free-text privacy test, and the `medium` confidence test. Paste the output of `python3 -m mypy --python-version 3.10 src/pubrun/reconcile/lsf.py` and the three-platform `mypy` loop showing `Success: no issues found` for Python 3.10, `linux`, `win32`, and `darwin`.
  - Observed evidence:
    ```text
    tests/test_reconcile_lsf.py::TestLsfConstructorBatchingAndEnv::test_constructor_validation_batch_size_and_timeout PASSED [ 25%]
    tests/test_reconcile_lsf.py::TestLsfConstructorBatchingAndEnv::test_batching_450_distinct_ids_array_token_and_no_path_lookup_when_empty PASSED [ 27%]
    tests/test_reconcile_lsf.py::TestLsfConstructorBatchingAndEnv::test_command_flags_shell_false_and_env_overrides_and_stripping PASSED [ 28%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_terminal_outcome_mapping_and_medium_confidence[DONE-DONE-----completed-completed-0-None-None-None] PASSED [ 30%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_active_states_running_without_ended_at_or_exit_code_in_detail[RUN] PASSED [ 62%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_active_states_running_without_ended_at_or_exit_code_in_detail[PEND] PASSED [ 64%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_times_estimated_finish_runtime_fallback_and_memory PASSED [ 72%]
    tests/test_reconcile_lsf.py::TestLsfOutcomeMappingMatchingAndTimestamps::test_job_id_reuse_guard_rejects_mismatched_start_time PASSED [ 74%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_missing_bjobs_binary_empty_string_and_which_none PASSED [ 76%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_oserror_aborts_remaining_chunks PASSED [ 77%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_timeout_on_chunk1_continues_to_chunk2 PASSED [ 79%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_malformed_empty_not_found_and_unexpected_exit_outputs[non_json-not-json{{{-bjobs: syntax error-1-True] PASSED [ 81%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_malformed_empty_not_found_and_unexpected_exit_outputs[empty_stdout_empty_stderr---0-True] PASSED [ 83%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_malformed_empty_not_found_and_unexpected_exit_outputs[non_str_outputs-None-None-0-True] PASSED [ 84%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_malformed_empty_not_found_and_unexpected_exit_outputs[json_list_not_dict-[]--0-True] PASSED [ 86%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_malformed_empty_not_found_and_unexpected_exit_outputs[records_not_list-{"RECORDS": "bad"}--0-True] PASSED [ 88%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_malformed_empty_not_found_and_unexpected_exit_outputs[missing_records_key-{"COMMAND": "bjobs"}--0-True] PASSED [ 89%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_malformed_empty_not_found_and_unexpected_exit_outputs[not_found_only_stderr--Job <1234> is not found\n-255-False] PASSED [ 91%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_malformed_empty_not_found_and_unexpected_exit_outputs[exit_code_1_empty_records-{"COMMAND": "bjobs", "JOBS": 0, "RECORDS": []}-Cannot contact mbatchd on host master01\n-1-True] PASSED [ 93%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_exit_code_255_with_valid_partial_json_and_raw_control_chars PASSED [ 94%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_bounded_warnings_more_than_five_failures PASSED [ 96%]
    tests/test_reconcile_lsf.py::TestLsfFailureHandlingAndPrivacy::test_privacy_allowlist_strips_exit_reason_free_text_and_sensitive_fields PASSED [ 98%]

    $ python3 -m mypy --python-version 3.10 src/pubrun/reconcile/lsf.py && for p in linux win32 darwin; do echo "platform=$p"; python3 -m mypy --platform "$p" src/pubrun/reconcile/lsf.py || exit 1; done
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
  - Required evidence: Paste the `PASSED` line of the end-to-end schema test and the final summary line of `python3 -m pytest tests/test_reconcile_lsf.py -v`, showing zero failed and zero skipped.
  - Observed evidence:
    ```text
    tests/test_reconcile_lsf.py::TestLsfEndToEndPersistence::test_reconcile_runs_writes_schema_valid_sidecar_without_mutating_manifest PASSED [100%]

    ============================== 59 passed in 0.42s ==============================
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** OQ-01 is deferred and non-blocking, and backlog item `yxptdx` carries it.
2. **Scope fence:** Edit only `src/pubrun/reconcile/lsf.py` and `tests/test_reconcile_lsf.py`. Do not register the adapter. If `src/pubrun/reconcile/_scheduler_cli.py` lacks a helper this plan needs, stop and report rather than editing it. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit vz6eqy -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize vz6eqy --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
