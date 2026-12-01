---
id: f13s5j
created: 20261130
set: sched-recon
order: 01
topic: [reconciliation, hpc]
model: claude-opus
kind: findings
status: todo
outcome: none-yet
summary: PBS qstat, LSF bjobs, and SGE qacct output formats and exit semantics for reconciliation adapters
consumed-by: []
short-description: PBS qstat, LSF bjobs, and SGE qacct output formats and exit semantics for reconciliation adapters
---

# PBS qstat, LSF bjobs, and SGE qacct formats for out-of-band reconciliation

## Purpose and provenance

This document records the scheduler command-line formats and exit semantics that the Set `sched-recon` plans (orchestrator `yln0d9`, graduating backlog item `fw6yj1`) rely on. It was compiled on 2026-11-30 from web searches of vendor documentation, man pages, and site user guides (IBM documentation for Load Sharing Facility (LSF), the OpenPBS `src/include/job.h` header as quoted by search results, `sge_status(5)` and `accounting(5)` for Grid Engine, and university High-Performance Computing (HPC) user guides).

**Verification limit.** No statement here was checked against a live Portable Batch System (PBS), LSF, or Sun Grid Engine (SGE) cluster. No such cluster exists in this repository's Continuous Integration (CI). The search tool returned summaries, not the primary pages, and direct page fetches were refused in this session. Treat every format below as a fixture assumption to be confirmed later. Backlog item `fw6yj1` itself says to reopen the work "when a maintainer can test against a real PBS, LSF, or SGE cluster". The plans therefore cap every verdict at `medium` confidence (see "Design consequences").

## PBS (OpenPBS and PBS Professional)

- **Query command.** `qstat -x -f -F json <id> [<id> ...]`. `-x` includes finished (history) jobs, which requires the server setting `job_history_enable=true`. `-F json` exists in OpenPBS and PBS Professional; it does not exist in TORQUE, where `-x` means Extensible Markup Language (XML) output instead.
- **Output shape.** A top-level object with `timestamp`, `pbs_version`, `pbs_server`, and `Jobs`, where `Jobs` maps the full job ID (for example `"1234.server"` or `"1234[5].server"`) to an attribute object.
- **Attributes used.** `job_state` (single letter), `Exit_status` (integer), `stime` (start time), `obittime` (end time, present on newer versions only), `resources_used.walltime` (`HH:MM:SS`), and `resources_used.mem` (for example `"1048576kb"`).
- **Timestamps.** `stime` and `obittime` are C `ctime` strings such as `"Mon Nov 30 10:00:00 2026"`, rendered in the time zone of the `qstat` process. Running `qstat` with `TZ=UTC` makes them UTC.
- **Unknown IDs.** `qstat` prints `qstat: Unknown Job Id <id>` on standard error and exits non-zero, while still printing the jobs it did find.
- **Job states.** Active: `Q` (queued), `H` (held), `W` (waiting), `T` (transit), `R` (running), `E` (exiting), `B` (array begun), `S` (suspended), `U` (user-suspended). Terminal: `F` (finished) and `X` (finished array subjob). `M` (moved to another server) is neither.
- **`Exit_status` values.**
  - `0`: success.
  - Positive values up to 256: the exit code of the job script.
  - Values above 256: the top job shell was killed by signal `Exit_status - 256` (for example `271` is signal 15, `SIGTERM`, commonly from `qdel`).
  - Negative values are PBS execution codes from `job.h`: `-1` `JOB_EXEC_FAIL1`, `-2` `JOB_EXEC_FAIL2`, `-3` `JOB_EXEC_RETRY`, `-4` `JOB_EXEC_INITABT`, `-24` `JOB_EXEC_KILL_NCPUS_BURST`, `-25` `JOB_EXEC_KILL_NCPUS_SUM`, `-26` `JOB_EXEC_KILL_VMEM`, `-27` `JOB_EXEC_KILL_MEM`, `-28` `JOB_EXEC_KILL_CPUT`, `-29` `JOB_EXEC_KILL_WALLTIME`.
- **Unverified.** Whether every PBS version reports a walltime kill as `-29` rather than as `256 + 15`. Whether `qstat -x -f -F json` accepts a subjob ID such as `1234[5].server` without `-t`. Whether the `Jobs` keys always repeat the exact ID string captured in `PBS_JOBID`.

## LSF (IBM Spectrum LSF 10.1 and later)

- **Query command.** `bjobs -a -json -o "jobid jobindex stat exit_code exit_reason start_time finish_time run_time max_mem" <id> [<id> ...]`. `-json` requires `-o` and exists from LSF 10.1 (fix pack level unverified).
- **Output shape.** `{"COMMAND": "bjobs", "JOBS": <n>, "RECORDS": [ {...}, ... ]}`. Record keys are the upper-case field names (`JOBID`, `STAT`, and so on). A job that LSF cannot find appears as a record carrying an `ERROR` value such as `"Job <123> is not found"`.
- **Retention.** `bjobs` shows finished jobs only for `CLEAN_PERIOD` seconds after they end (default 3600). Older jobs require `bhist` or `bacct`, whose text output wraps lines and is hard to parse.
- **Job states.** Active: `PEND`, `PSUSP`, `USUSP`, `SSUSP`, `RUN`, `WAIT`, `PROV`. Terminal: `DONE` (exit code 0) and `EXIT` (non-zero exit or killed). `UNKWN` and `ZOMBI` are neither.
- **Exit reasons.** `exit_reason` carries a keyword, sometimes followed by a description: `TERM_MEMLIMIT`, `TERM_SWAP`, `TERM_RUNLIMIT`, `TERM_CPULIMIT`, `TERM_DEADLINE`, `TERM_PREEMPT`, `TERM_OWNER`, `TERM_ADMIN`, `TERM_FORCE_OWNER`, `TERM_FORCE_ADMIN`, `TERM_LOAD`, `TERM_UNKNOWN`, and others.
- **Timestamps.** `start_time` and `finish_time` omit the year unless `LSB_DISPLAY_YEAR=Y` is set, for example `"Nov 30 10:00:00 2026"`. A running job's `finish_time` is an estimate followed by ` L`, ` E`, or ` X`.
- **Run time and memory.** `run_time` prints as `"3600 second(s)"`, or as `HH:MM:SS` when `LSB_HMS_TIME_FORMAT=Y`. `max_mem` prints as, for example, `"123 Mbytes"`.
- **Exit status of `bjobs`.** A not-found job exits `0` by default, or `255` when `LSB_BJOBS_CONSISTENT_EXIT_CODE=Y`.
- **Unverified.** Exact JSON key case on every 10.1 fix pack. Whether `exit_reason` is a valid `-o` field before 10.1 fix pack 4. How an array element reports `JOBID` (`"123"` with `JOBINDEX "4"`, or `"123[4]"`).

## SGE (Son of Grid Engine, Open Grid Scheduler, Univa and Altair Grid Engine)

- **Query command.** `qacct -j <job_id>`. It accepts one job ID per call and scans the whole accounting file each time, so its cost grows with the cluster's accounting history. It prints one record per finished task. A job with no record prints `error: job id <id> not found` and exits `1`.
- **Running jobs.** `qacct` records a task only after the task ends, so a running task has no record.
- **Record format.** Records are separated by a line of `=` characters. Each line is `<key> <value>` separated by whitespace. Keys used: `jobnumber`, `taskid` (`undefined` for non-array jobs), `failed`, `exit_status`, `start_time`, `end_time`, `ru_wallclock`, `maxvmem`.
- **Timestamps.** Son of Grid Engine prints `ctime` strings (`"Mon Nov 30 10:00:00 2026"`). Univa and Altair Grid Engine print `"11/30/2026 10:00:00.123"`. An unset time prints `-/-`. `TZ=UTC` makes either form UTC.
- **`failed` field.** An integer, optionally followed by `: <description>`. `0` means no failure. Codes `1` to `11` and `26` mean the job failed before the user script ran. `24` (migrating) and `25` (rescheduling) mean the task will run again. `37` means the qmaster enforced an `h_rt`, `h_cpu`, or `h_vmem` limit. `100` means "assumedly after job" (the job was killed after it started).
- **`exit_status`.** The script exit code. A task killed by a signal reports `128 + signal` (for example `137` for `SIGKILL`).
- **Unverified.** Whether `failed 37` distinguishes a run-time limit from a memory limit in any field. Whether `ru_wallclock` carries an `s` suffix on every variant. Whether `maxvmem` units are binary.

## Design consequences adopted by Set `sched-recon`

1. Every observation that the PBS, LSF, and SGE adapters emit carries `confidence="medium"`. `pubrun clean` and the Terminal User Interface (TUI) bypass a remote lock only for `high`-confidence sidecars (`src/pubrun/status.py::_remote_lock_reconciled`), so a misread format cannot let `clean` delete a run that is still alive.
2. An ID that the scheduler cannot find, an unknown state, a rescheduled SGE task, and any output that does not parse all leave the run unresolved. Absence is never treated as a terminal outcome.
3. The adapters reuse the existing canonical reason tokens (`completed`, `failed`, `oom_killed`, `timeout`, `cancelled`, `preempted`), so `schemas/reconciliation.schema.json` and `src/pubrun/report/crash_diag.py` need no change.
4. Live-cluster validation, raising confidence to `high`, and an LSF `bhist` fallback for jobs older than `CLEAN_PERIOD` are carried by a follow-up backlog item.
