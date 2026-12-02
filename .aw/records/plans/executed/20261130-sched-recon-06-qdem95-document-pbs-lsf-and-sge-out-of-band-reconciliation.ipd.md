# IPD: Document PBS, LSF, and SGE out-of-band reconciliation

- Date: 2026-11-30
- Kind: child
- Concern: After children `hgfk8u`, `vz6eqy`, `z4ubi0`, and `6010qd` land, `docs/hpc.md` still says that `pubrun status --reconcile` ships only the Slurm and local adapters, and the other documents name only those two. Users on Portable Batch System (PBS), Load Sharing Facility (LSF), and Sun Grid Engine (SGE) clusters would not learn that the feature exists, what it needs from the cluster, or why its verdicts carry `medium` confidence.
- Scope: Update the reconciliation text in `docs/hpc.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/architecture.md`, `docs/manifest.md`, and `README.md`, and add a `CHANGELOG.md` `[Unreleased]` `Added` entry. Change no code and no test.
- Scope-Paths: docs/hpc.md, docs/cli.md, docs/functional_spec.md, docs/architecture.md, docs/manifest.md, README.md, CHANGELOG.md
- Item-Dependencies: executed:6010qd
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: low
- From-Backlog: fw6yj1
- Set: sched-recon
- Order: 6
- Highest E allocated: 03
- Author: Claude Opus 5.5
- Id: qdem95

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: qdem95 verified (set sched-recon, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-004
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Make every user-facing document that describes Command-Line Interface (CLI) `pubrun status --reconcile` match the code after Set `sched-recon`: five built-in adapters in a fixed order, the cluster settings each scheduler adapter needs, the cases that stay unresolved, and the `medium` confidence cap that keeps `pubrun clean` from deleting a remote-locked run on these adapters' word alone.

Each document is written for a different reader, so each gets a different amount of detail:

```mermaid
flowchart LR
    CODE["Adapters and registration (hgfk8u, vz6eqy, z4ubi0, 6010qd)"] --> HPC["docs/hpc.md: full user guide per scheduler"]
    CODE --> CLI["docs/cli.md: flag and command tables"]
    CODE --> FS["docs/functional_spec.md: behavior rules"]
    CODE --> ARCH["docs/architecture.md: package file list and order"]
    CODE --> MAN["docs/manifest.md: adapter name examples"]
    CODE --> RM["README.md: one-line example and summary"]
    CODE --> CL["CHANGELOG.md: Unreleased Added entry"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Before writing, read `src/pubrun/reconcile/_scheduler_cli.py`, `src/pubrun/reconcile/pbs.py`, `src/pubrun/reconcile/lsf.py`, `src/pubrun/reconcile/sge.py`, and `src/pubrun/reconcile/base.py::_ensure_builtin_adapters_registered` as they exist on disk, and document what the code does. When the code and this plan differ, the code wins; note the difference in the `V-*` evidence. User-facing prose in this plan's files must contain no em or en dashes (`AGENTS.md` execution contract).

### Task group 1: HPC guide

- [x] E-01 Update the "Out-of-band reconciliation (`pubrun status --reconcile`)" section of `docs/hpc.md`:
  - In the opening paragraph, replace the sentence that says `--reconcile` "ships only the built-in Slurm and local adapters" with a sentence that names the five built-in adapters (Slurm, PBS, LSF, SGE, and local) and keeps the mention of the `pubrun.reconcile_adapters` plugin interface.
  - After the "Batched Slurm queries" bullet, add one bullet per scheduler. Each bullet states the command, the batch or call limit, the Coordinated Universal Time (UTC) and locale environment settings, the status and reason mapping in one sentence, what stays unresolved, and the cluster requirement:
    - **PBS (`qstat`):** `qstat -x -f -F json`, at most 200 IDs per call, `TZ=UTC` and `LC_ALL=C`. Requires OpenPBS or PBS Professional with `job_history_enable=true` on the server; TORQUE is not supported. Memory kills (`Exit_status` `-27` and `-26`) map to `oom_killed`, wall-time and CPU-time kills (`-29` and `-28`) map to `timeout`, and a signal kill (`256 + N`) maps to `failed` with the signal recorded. Unknown or purged job IDs stay unresolved.
    - **LSF (`bjobs`):** `bjobs -a -json -o "<fields>"`, at most 200 IDs per call, `TZ=UTC`, `LC_ALL=C`, and `LSB_DISPLAY_YEAR=Y`, with inherited `LSB_BJOBS_FORMAT` and `LSB_HMS_TIME_FORMAT` removed. Requires LSF 10.1 or later. `TERM_MEMLIMIT` and `TERM_SWAP` map to `oom_killed`, `TERM_RUNLIMIT`, `TERM_CPULIMIT`, and `TERM_DEADLINE` map to `timeout`, `TERM_PREEMPT` maps to `preempted`, and `TERM_OWNER` and `TERM_ADMIN` (and their `FORCE` forms) map to `cancelled`. `bjobs` keeps finished jobs only for `CLEAN_PERIOD` seconds (one hour by default), so older runs stay unresolved.
    - **SGE (`qacct`):** one `qacct -j <job>` call per distinct job number, at most 200 calls per pass, stopping after the first timeout, `TZ=UTC` and `LC_ALL=C`. `qacct` scans the whole accounting file on each call, so large accounting files make each call slow. A running task has no accounting record and stays unresolved, as does a task that SGE will run again (`failed` 24 or 25). `failed` 37 and 100 map to `crashed` with reason `failed`, because `qacct` does not say which limit stopped the job.
  - Add one bullet titled **Confidence and cleanup for PBS, LSF, and SGE** that says: every verdict from these three adapters has `medium` confidence because their output formats are tested against recorded examples, not against live clusters; `pubrun clean` and the Terminal User Interface (TUI) therefore still require `--force-remote-locks` to delete a remote-locked run that one of these adapters reconciled; and each adapter rejects a scheduler record whose times do not fit the run's start time, which protects against reused job IDs.
  - Add `pubrun status --reconcile --job 5001 -s crashed   # Works the same for PBS, LSF, and SGE job IDs` to the example block, aligned with the existing comments.
  - Depends on: none
  - Expected outcome: `docs/hpc.md` describes all five adapters and no longer says that only Slurm and local ship.
  - Execution state: performed

### Task group 2: Reference documents

- [x] E-02 Update the reference documents:
  - `docs/cli.md`:
    - In the `pubrun status --reconcile` row of the command table, replace "batched Slurm `squeue`/`sacct` queries (`<= 200` job IDs per call)" with "batched Slurm `squeue`/`sacct`, PBS `qstat`, and LSF `bjobs` queries (`<= 200` job IDs per call) and per-job SGE `qacct` queries (`<= 200` calls per pass)".
    - In the `--reconcile` row of the flag table, replace "built-in Slurm and local PID/`boot_id`/cgroup adapters" with "built-in Slurm, PBS, LSF, SGE, and local Process Identifier (PID)/`boot_id`/cgroup adapters" (or keep `PID` where already expanded in the section).
    - In the "Out-of-band reconciliation (`--reconcile`)" paragraph, change "such as missing Slurm binaries or timeouts" to "such as a missing `squeue`, `qstat`, `bjobs`, or `qacct` binary, or a timeout", and add one sentence: "PBS, LSF, and SGE verdicts carry `medium` confidence, so `pubrun clean` still requires `--force-remote-locks` for those runs when the lock belongs to another host; see [HPC](hpc.md)."
  - `docs/functional_spec.md#Out-of-Band Reconciliation (--reconcile)`:
    - In the "Pluggable adapters and priority order" bullet, state the order `slurm` (`10`), `pbs` (`11`), `lsf` (`12`), `sge` (`13`), then `local` (`20`).
    - After the "Batched Slurm" bullet, add one bullet named "PBS `qstat`, LSF `bjobs`, and SGE `qacct` rules" that states the commands, the 200 limits, the fail-safe rule (not-found IDs, unknown states, rescheduled SGE tasks, ambiguous or duplicate records, and unparseable output leave a run unresolved, while estimated LSF timestamps ending in ` L`, ` E`, or ` X` are discarded rather than treated as recorded end times), the job-ID reuse check against the run start time with a 300-second tolerance, the evidence allowlist (no user, host, job name, or environment fields), and the `medium` confidence cap.
  - `docs/architecture.md#21. System Components`, "Out-of-Band Reconciliation Package" bullet: add `_scheduler_cli.py`, `pbs.py`, `lsf.py`, and `sge.py` to the file list, and replace the sentence on built-in adapter order with one that lists `slurm` (10), `pbs` (11, batched `qstat`), `lsf` (12, batched `bjobs`), `sge` (13, per-job `qacct`), and `local` (20), noting that the three new adapters share private helpers in `_scheduler_cli.py` and cap confidence at `medium`.
  - `docs/manifest.md#Reconciliation Sidecar (reconciliation.json)`, `reconciliation.json` field table: in the `adapter` row, change the examples to `"slurm"`, `"pbs"`, `"lsf"`, `"sge"`, or `"local"`.
  - Depends on: none
  - Expected outcome: Each reference document names the five adapters and matches the code.
  - Execution state: performed

### Task group 3: README and changelog

- [x] E-03 Update `README.md` and `CHANGELOG.md`:
  - `README.md`:
    - In `README.md#pubrun status`, change "for unfinalized local or Slurm runs" to "for unfinalized local, Slurm, PBS, LSF, or SGE runs".
    - In the `pubrun status` example block, change the comment `# Reconcile unfinalized local/Slurm runs into reconciliation.json` to `# Reconcile unfinalized local, Slurm, PBS, LSF, and SGE runs`, keeping the column alignment of the block.
    - In the paragraph that starts "For unfinalized runs that died silently", change "Slurm compute-node timeouts and preemptions" to "Slurm, PBS, LSF, or SGE limit kills, timeouts, and preemptions".
  - `CHANGELOG.md`: add one bullet at the end of `## [Unreleased]` `### Added`: "**PBS, LSF, and SGE out-of-band reconciliation.** `pubrun status --reconcile` now reconciles unfinalized PBS (`qstat -x -f -F json`), LSF (`bjobs -a -json`), and SGE (`qacct -j`) runs into `reconciliation.json`, mapping memory kills, run-time limits, preemption, and cancellation onto the existing reason tokens. Verdicts from these adapters carry `medium` confidence until they are checked on live clusters, so `pubrun clean` still requires `--force-remote-locks` for remote-locked runs. See [HPC](docs/hpc.md)."
  - Depends on: none
  - Expected outcome: The README and the changelog mention the new adapters, with no remaining Slurm-only reconciliation statement in `README.md`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `docs/hpc.md#Out-of-band reconciliation (pubrun status --reconcile)` currently says that `--reconcile` "ships only the built-in Slurm and local adapters plus the `pubrun.reconcile_adapters` plugin interface".
- `docs/cli.md#status: Run Monitoring` describes `--reconcile` in the `status` command table, the `status` flag table, and the "Out-of-band reconciliation (`--reconcile`)" paragraph.
- `docs/functional_spec.md#Out-of-Band Reconciliation (--reconcile)` states the adapter priority order in the "Pluggable adapters and priority order" bullet, and `docs/architecture.md#21. System Components` lists the package files in the "Out-of-Band Reconciliation Package" bullet.
- `docs/manifest.md#Reconciliation Sidecar (reconciliation.json)` gives `"slurm"` and `"local"` as example adapter names in the `reconciliation.json` field table.
- `README.md#pubrun status` says "for unfinalized local or Slurm runs", has the example comment `# Reconcile unfinalized local/Slurm runs into reconciliation.json`, and later mentions "Slurm compute-node timeouts and preemptions".
- `CHANGELOG.md` has an `## [Unreleased]` section with an `### Added` list.
- `AGENTS.md#Doc-sync discipline` asks for `/assess documentation` after a change to user-visible behavior; the `V-*` items below perform the cross-check that the lens requires (every claim compared with the code).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `DOC-01` | documentation | Medium | Low | Naive User | `docs/hpc.md` says only Slurm and local reconciliation ship. That becomes false once Set `sched-recon` lands. |
| `DOC-02` | documentation; safety | Medium | Low | Skeptic | Users need to know why PBS, LSF, and SGE verdicts do not unlock `pubrun clean`, or they will read it as a defect. |
| `DOC-03` | documentation | Low | Low | Domain Expert | The adapters need cluster settings (`job_history_enable`, `CLEAN_PERIOD`, accounting file size). Without them, an unresolved run looks like a failure of `pubrun`. |

## Proposed changes (ordered, validatable)

1. `E-01` (`docs/hpc.md`): per-scheduler bullets, the confidence and cleanup bullet, and one example line.
2. `E-02` (`docs/cli.md`, `docs/functional_spec.md`, `docs/architecture.md`, `docs/manifest.md`): adapter lists, order, and rules.
3. `E-03` (`README.md`, `CHANGELOG.md`): `pubrun status` description, example comment, summary sentence, and changelog entry.

## Deferred / out of scope (with reason)

- A documented procedure for checking the adapters on a live cluster belongs with the live-cluster work in backlog item `yxptdx` (`.aw/records/backlog/blocked/20261130-sched-recon-01-yxptdx-validate-pbs-lsf-and-sge-reconciliation-adapters-o.backlog.md`).
  - Carrier: yxptdx
- `docs/api.md` documents the public Python Application Programming Interface (API) and mentions `reconciliation.json` only as a reserved filename for `pubrun.report()` and `pubrun.artifact()`; it has no reconciliation section to update.
  - Carrier-Declined: `docs/api.md` has no reconciliation section to update.

## Scope check

- Over-scope: none. Only documentation and the changelog change.
- Under-scope: none. The documents listed are every user-facing document that describes the reconciliation adapters (`grep -rln -i "reconcil" docs README.md`, excluding `docs/api.md` which lists `reconciliation.json` only as a reserved filename).

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_cli.py -v`, to confirm that no documentation edit was needed by a test and that `PYTHONPATH=src python3 -m pubrun status --help` still matches `docs/cli.md`.
2. `grep -rn -i -E 'ships only the built-in slurm|unfinalized local or slurm|local/slurm runs|built-in slurm and local|missing slurm binaries' docs/hpc.md docs/cli.md README.md`, which must print nothing.
3. `grep -n -i -E '\bpbs\b|qstat' docs/hpc.md docs/cli.md docs/functional_spec.md docs/architecture.md docs/manifest.md README.md CHANGELOG.md`, which must show at least one matching line in each of the seven files.
4. `python3 -c "import subprocess; diff = subprocess.check_output(['git', 'diff', '-U0', '--', 'docs/hpc.md', 'docs/cli.md', 'docs/functional_spec.md', 'docs/architecture.md', 'docs/manifest.md', 'README.md', 'CHANGELOG.md'], text=True); bad = [l for l in diff.splitlines() if l.startswith('+') and not l.startswith('+++') and (chr(0x2013) in l or chr(0x2014) in l)]; assert not bad, bad; print('NO_EM_EN_DASHES')"`, which must print `NO_EM_EN_DASHES` (no new em or en dashes in any changed user-facing file).

## Spec / documentation sync

This plan is the documentation sync for Set `sched-recon`. No spec governs reconciliation, so no spec changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste `git diff -- docs/hpc.md`. Paste the empty output of required test 2. For each claim in the new PBS, LSF, and SGE bullets (command, limit, environment, mapping, unresolved cases, and confidence), paste the matching lines from `src/pubrun/reconcile/_scheduler_cli.py`, `src/pubrun/reconcile/pbs.py`, `src/pubrun/reconcile/lsf.py`, and `src/pubrun/reconcile/sge.py` (for example from `grep -n "SCHED_MAX_BATCH_SIZE\|START_SKEW_SECONDS\|priority\|confidence=\|LSB_DISPLAY_YEAR\|\"-x\"" src/pubrun/reconcile/*.py`).
  - Observed evidence:
    1. `git diff -U0 -- docs/hpc.md`:
    ```diff
    diff --git a/docs/hpc.md b/docs/hpc.md
    index f406b64..4862e4f 100644
    --- a/docs/hpc.md
    +++ b/docs/hpc.md
    @@ -224 +224 @@ All four schedulers group and drill down identically in `pubrun status`:
    -Compute-node jobs killed by an Out of Memory (OOM) event, walltime timeout, preemption, node failure, or host reboot often exit without running Python finalization hooks, leaving `.pubrun.lock` behind on shared storage. Plain `pubrun status` refuses to guess about locks created on another host, so those runs appear stuck in `running`. While zero-subprocess metadata capture covers Slurm, PBS, LSF, and SGE, out-of-band `pubrun status --reconcile` ships only the built-in Slurm and local adapters plus the `pubrun.reconcile_adapters` plugin interface for site-specific scheduler adapters. Run `pubrun status --reconcile` from a login or compute node to resolve unfinalized runs out of band:
    +Compute-node jobs killed by an Out of Memory (OOM) event, walltime timeout, preemption, node failure, or host reboot often exit without running Python finalization hooks, leaving `.pubrun.lock` behind on shared storage. Plain `pubrun status` refuses to guess about locks created on another host, so those runs appear stuck in `running`. Out-of-band `pubrun status --reconcile` ships five built-in adapters (Slurm, PBS, LSF, SGE, and local) plus the `pubrun.reconcile_adapters` plugin interface for site-specific scheduler adapters. Run `pubrun status --reconcile` from a login or compute node to resolve unfinalized runs out of band:
    @@ -226,0 +227,4 @@ Compute-node jobs killed by an Out of Memory (OOM) event, walltime timeout, pree
    +- **Batched PBS queries (`qstat`, `<= 200` IDs per call):** The built-in PBS adapter runs `qstat -x -f -F json` for at most 200 job IDs per call with `TZ=UTC` (Coordinated Universal Time) and `LC_ALL=C`. It requires OpenPBS or PBS Professional with `job_history_enable=true` on the server; TORQUE is not supported. For finished jobs, memory kills (`Exit_status` `-27` and `-26`) map to `crashed` with reason `oom_killed`, wall-time and CPU-time kills (`-29` and `-28`) map to `crashed` with reason `timeout`, signal kills (`256 + N`) map to `crashed` with reason `failed` with the signal recorded, `Exit_status` `0` maps to `completed`, other negative codes map to `crashed` with reason `failed`, and other non-zero codes map to `failed`. Unknown or purged job IDs, unknown states, finished records without `Exit_status`, and colliding aliases stay unresolved.
    +- **Batched LSF queries (`bjobs`, `<= 200` IDs per call):** The built-in LSF adapter runs `bjobs -a -json -o "<fields>"` for at most 200 job IDs per call with `TZ=UTC`, `LC_ALL=C`, and `LSB_DISPLAY_YEAR=Y`, with inherited `LSB_BJOBS_FORMAT` and `LSB_HMS_TIME_FORMAT` removed. It requires LSF 10.1 or later. `DONE` maps to `completed`, `TERM_MEMLIMIT` and `TERM_SWAP` map to `crashed` with reason `oom_killed`, `TERM_RUNLIMIT`, `TERM_CPULIMIT`, and `TERM_DEADLINE` map to `crashed` with reason `timeout`, `TERM_PREEMPT` maps to `interrupted` with reason `preempted`, `TERM_OWNER` and `TERM_ADMIN` (and their `FORCE` forms `TERM_FORCE_OWNER` and `TERM_FORCE_ADMIN`) map to `interrupted` with reason `cancelled`, signal exit codes (`129` to `192`) map to `crashed` with reason `failed` with the signal recorded, and other `EXIT` jobs map to `failed`. `bjobs` keeps finished jobs only for `CLEAN_PERIOD` seconds (one hour by default), so older runs, unknown states, and duplicate records stay unresolved.
    +- **Per-job SGE queries (`qacct`, `<= 200` calls per pass):** The built-in SGE adapter runs one `qacct -j <job>` call per distinct job number, capped at 200 calls per reconciliation pass and stopping after the first timeout, with `TZ=UTC` and `LC_ALL=C` (preserving `SGE_ROOT` and `SGE_CELL`). `qacct` scans the whole accounting file on each call, so large accounting files make each call slow. `failed` `0` with `exit_status` `0` maps to `completed`, signal exit codes (`129` to `192`) map to `crashed` with reason `failed` with the signal recorded, `failed` `37` and `100` map to `crashed` with reason `failed` (because `qacct` does not say which limit stopped the job), and other non-zero outcomes map to `failed`. A running task has no accounting record and stays unresolved, as do a task that SGE will run again (`failed` `24` or `25`), a record missing `failed`, and ambiguous duplicate records.
    +- **Confidence and cleanup for PBS, LSF, and SGE:** Every verdict from the PBS, LSF, and SGE adapters carries `medium` confidence because their output formats are tested against recorded examples, not against live clusters. `pubrun clean` and the Terminal User Interface (TUI) therefore still require `--force-remote-locks` to delete a remote-locked run that one of these adapters reconciled. Each adapter also rejects a scheduler record whose start or end time does not fit the run's start time (within a 300-second tolerance), which protects against reused job IDs.
    @@ -233,0 +238 @@ pubrun status --reconcile --job 42000 -s crashed   # Reconcile an array and show
    +pubrun status --reconcile --job 5001 -s crashed    # Works the same for PBS, LSF, and SGE job IDs
    ```
    2. Required test 2 (`grep -rn -i -E 'ships only the built-in slurm|unfinalized local or slurm|local/slurm runs|built-in slurm and local|missing slurm binaries' docs/hpc.md docs/cli.md README.md`): printed no lines (`EXIT=1`).
    3. Code cross-check (`grep -n ... src/pubrun/reconcile/_scheduler_cli.py src/pubrun/reconcile/pbs.py src/pubrun/reconcile/lsf.py src/pubrun/reconcile/sge.py`):
    ```text
    src/pubrun/reconcile/_scheduler_cli.py:63:SCHED_MAX_BATCH_SIZE: int = 200
    src/pubrun/reconcile/_scheduler_cli.py:67:START_SKEW_SECONDS: float = 300.0
    src/pubrun/reconcile/_scheduler_cli.py:254:    env["TZ"] = "UTC"
    src/pubrun/reconcile/_scheduler_cli.py:255:    env["LC_ALL"] = "C"
    src/pubrun/reconcile/pbs.py:195:    if exit_status in (-27, -26):
    src/pubrun/reconcile/pbs.py:197:    if exit_status in (-29, -28):
    src/pubrun/reconcile/pbs.py:201:    if 257 <= exit_status <= 320:
    src/pubrun/reconcile/pbs.py:223:    priority: int = 11
    src/pubrun/reconcile/pbs.py:227:        batch_size: int = SCHED_MAX_BATCH_SIZE,
    src/pubrun/reconcile/pbs.py:271:            cmd = [qstat_path, "-x", "-f", "-F", "json", *chunk]
    src/pubrun/reconcile/pbs.py:453:                confidence="medium",
    src/pubrun/reconcile/lsf.py:69:_LSF_MEMORY_REASONS: FrozenSet[str] = frozenset({"TERM_MEMLIMIT", "TERM_SWAP"})
    src/pubrun/reconcile/lsf.py:70:_LSF_TIME_REASONS: FrozenSet[str] = frozenset(
    src/pubrun/reconcile/lsf.py:73:_LSF_PREEMPT_REASONS: FrozenSet[str] = frozenset({"TERM_PREEMPT"})
    src/pubrun/reconcile/lsf.py:74:_LSF_CANCEL_REASONS: FrozenSet[str] = frozenset(
    src/pubrun/reconcile/lsf.py:312:    priority: int = 12
    src/pubrun/reconcile/lsf.py:316:        batch_size: int = SCHED_MAX_BATCH_SIZE,
    src/pubrun/reconcile/lsf.py:355:            strip_names=("LSB_BJOBS_FORMAT", "LSB_HMS_TIME_FORMAT"),
    src/pubrun/reconcile/lsf.py:356:            overrides={"LSB_DISPLAY_YEAR": "Y"},
    src/pubrun/reconcile/lsf.py:366:            cmd = [bjobs_path, "-a", "-json", "-o", _LSF_FIELDS, *chunk]
    src/pubrun/reconcile/lsf.py:521:                confidence="medium",
    src/pubrun/reconcile/sge.py:58:_SGE_RERUN_FAILED_CODES: FrozenSet[int] = frozenset({24, 25})
    src/pubrun/reconcile/sge.py:59:_SGE_LIMIT_FAILED_CODE: int = 37
    src/pubrun/reconcile/sge.py:247:    if norm_failed in _SGE_RERUN_FAILED_CODES:
    src/pubrun/reconcile/sge.py:262:    if norm_failed in (_SGE_LIMIT_FAILED_CODE, 100):
    src/pubrun/reconcile/sge.py:271:    priority: int = 13
    src/pubrun/reconcile/sge.py:275:        max_queries: int = SCHED_MAX_BATCH_SIZE,
    src/pubrun/reconcile/sge.py:330:            cmd = [qacct_path, "-j", job_number]
    src/pubrun/reconcile/sge.py:343:            except subprocess.TimeoutExpired:
    src/pubrun/reconcile/sge.py:456:                confidence="medium",
    ```
    No code-versus-plan discrepancies found (clarified in `docs/hpc.md` that PBS signal kills `256 + N` produce status `crashed` with reason `failed` and signal recorded, matching `pbs.py:205`).
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste `git diff -- docs/cli.md docs/functional_spec.md docs/architecture.md docs/manifest.md`. Paste the output of `PYTHONPATH=src python3 -c "import pubrun.noauto; import pubrun.reconcile as r; print([(a.name, a.priority) for a in r.get_default_registry(include_entry_points=False).list_adapters()])"` (importing `pubrun.noauto` first avoids auto-starting a stray run directory in the working tree, and `PYTHONPATH=src` ensures the current checkout is imported) and show that it matches the order stated in `docs/functional_spec.md` and `docs/architecture.md`. Paste the `--reconcile` lines of `PYTHONPATH=src python3 -m pubrun status --help` showing parity with `docs/cli.md`.
  - Observed evidence:
    1. `git diff -- docs/cli.md docs/functional_spec.md docs/architecture.md docs/manifest.md`:
    ```diff
    diff --git a/docs/architecture.md b/docs/architecture.md
    --- a/docs/architecture.md
    +++ b/docs/architecture.md
    @@ -343,7 +343,7 @@
    -- **Out-of-Band Reconciliation Package** (`src/pubrun/reconcile/`): CLI-only, Python standard-library-only subpackage (`__init__.py`, `base.py`, `sidecar.py`, `engine.py`, `local.py`, `slurm.py`) with strict host-path import isolation (never imported by `import pubrun` or any of the six import modes, and never importing `pubrun.core`). Defines the pluggable `ReconciliationAdapter` protocol, thread-safe `AdapterRegistry` (with programmatic `register_adapter()` and `pubrun.reconcile_adapters` Python entry-point discovery), atomic write-once `reconciliation.json` sidecar I/O (`schemas/reconciliation.schema.json`, POSIX epoch floats, symlink refusal, zero `manifest.json` mutation), and the batch orchestration engine (`reconcile_runs()`). Built-in adapters run in deterministic `(priority, name)` order with `SlurmReconciliationAdapter` (`slurm`, priority `10`, batched `squeue`/`sacct` queries capped at `<= 200` job IDs per call) ahead of `LocalReconciliationAdapter` (`local`, priority `20`, same-host `boot_id`/`btime`, PID liveness/recycling, and path-confined Linux cgroup v1/v2 OOM detection).
    +- **Out-of-Band Reconciliation Package** (`src/pubrun/reconcile/`): CLI-only, Python standard-library-only subpackage (`__init__.py`, `base.py`, `sidecar.py`, `engine.py`, `local.py`, `slurm.py`, `_scheduler_cli.py`, `pbs.py`, `lsf.py`, `sge.py`) with strict host-path import isolation (never imported by `import pubrun` or any of the six import modes, and never importing `pubrun.core`). Defines the pluggable `ReconciliationAdapter` protocol, thread-safe `AdapterRegistry` (with programmatic `register_adapter()` and `pubrun.reconcile_adapters` Python entry-point discovery), atomic write-once `reconciliation.json` sidecar I/O (`schemas/reconciliation.schema.json`, POSIX epoch floats, symlink refusal, zero `manifest.json` mutation), and the batch orchestration engine (`reconcile_runs()`). Built-in adapters run in deterministic `(priority, name)` order: `SlurmReconciliationAdapter` (`slurm`, priority `10`, batched `squeue`/`sacct` queries capped at `<= 200` job IDs per call), `PbsReconciliationAdapter` (`pbs`, priority `11`, batched `qstat`), `LsfReconciliationAdapter` (`lsf`, priority `12`, batched `bjobs`), `SgeReconciliationAdapter` (`sge`, priority `13`, per-job `qacct`), and `LocalReconciliationAdapter` (`local`, priority `20`, same-host `boot_id`/`btime`, PID liveness/recycling, and path-confined Linux cgroup v1/v2 OOM detection). The PBS, LSF, and SGE adapters share private helpers in `_scheduler_cli.py` and cap every verdict at `medium` confidence.
    diff --git a/docs/cli.md b/docs/cli.md
    --- a/docs/cli.md
    +++ b/docs/cli.md
    @@ -1080,7 +1080,7 @@
    -| `pubrun status --reconcile` | Command-Line Interface (CLI)-only out-of-band reconciliation for unfinalized runs using local PID/`boot_id`/Linux control group (cgroup) OOM checks and batched Slurm `squeue`/`sacct` queries (`<= 200` job IDs per call), writing immutable write-once `reconciliation.json` sidecars without mutating `manifest.json`. |
    +| `pubrun status --reconcile` | Command-Line Interface (CLI)-only out-of-band reconciliation for unfinalized runs using local PID/`boot_id`/Linux control group (cgroup) OOM checks, batched Slurm `squeue`/`sacct`, PBS `qstat`, and LSF `bjobs` queries (`<= 200` job IDs per call) and per-job SGE `qacct` queries (`<= 200` calls per pass), writing immutable write-once `reconciliation.json` sidecars without mutating `manifest.json`. |
    @@ -1094,7 +1094,7 @@
    -| `--reconcile` | Reconcile unfinalized runs out of band via pluggable adapters (built-in Slurm and local PID/`boot_id`/cgroup adapters) and persist immutable write-once `reconciliation.json` sidecars (Portable Operating System Interface (POSIX) epoch floats) without mutating `manifest.json`. CLI-only: never runs during `import pubrun` or plain `pubrun status`. Validates CLI filter and limit arguments fail-closed before running adapters or writing any sidecar, suppresses implicit empty-local `fallback_on_empty` (use `--all-roots` explicitly to reconcile across registered roots), routes adapter warnings to Standard Error (`stderr`), and composes with `<RUN_ID>`, `--dir`, `--all-roots`, `--job`, `--group`/`--no-group`, `-s`/`-S`, `-v`, `--json`, and `--jsonl`. |
    +| `--reconcile` | Reconcile unfinalized runs out of band via pluggable adapters (built-in Slurm, PBS, LSF, SGE, and local PID/`boot_id`/cgroup adapters) and persist immutable write-once `reconciliation.json` sidecars (Portable Operating System Interface (POSIX) epoch floats) without mutating `manifest.json`. CLI-only: never runs during `import pubrun` or plain `pubrun status`. Validates CLI filter and limit arguments fail-closed before running adapters or writing any sidecar, suppresses implicit empty-local `fallback_on_empty` (use `--all-roots` explicitly to reconcile across registered roots), routes adapter warnings to Standard Error (`stderr`), and composes with `<RUN_ID>`, `--dir`, `--all-roots`, `--job`, `--group`/`--no-group`, `-s`/`-S`, `-v`, `--json`, and `--jsonl`. |
    @@ -1103,7 +1103,7 @@
    -`pubrun status --reconcile` runs strictly from the CLI; neither `import pubrun` nor plain `pubrun status` ever invokes reconciliation adapters. Before inspecting or querying any run, `--reconcile` validates all CLI filters and limits fail-closed so an invalid option exits non-zero without querying external schedulers or writing any sidecar. For each unfinalized run in scope that resolves to a terminal state, `pubrun` writes `reconciliation.json` once atomically (never overwriting an existing sidecar, refusing symlinks, storing timestamps as finite POSIX epoch floats, and never modifying `manifest.json`). Adapter warnings (such as missing Slurm binaries or timeouts) go to `stderr` so `--json` and `--jsonl` `stdout` stay valid JSON, while text mode appends a one-line `Reconciliation:` summary footer.
    +`pubrun status --reconcile` runs strictly from the CLI; neither `import pubrun` nor plain `pubrun status` ever invokes reconciliation adapters. Before inspecting or querying any run, `--reconcile` validates all CLI filters and limits fail-closed so an invalid option exits non-zero without querying external schedulers or writing any sidecar. For each unfinalized run in scope that resolves to a terminal state, `pubrun` writes `reconciliation.json` once atomically (never overwriting an existing sidecar, refusing symlinks, storing timestamps as finite POSIX epoch floats, and never modifying `manifest.json`). Adapter warnings (such as a missing `squeue`, `qstat`, `bjobs`, or `qacct` binary, or a timeout) go to `stderr` so `--json` and `--jsonl` `stdout` stay valid JSON, while text mode appends a one-line `Reconciliation:` summary footer. PBS, LSF, and SGE verdicts carry `medium` confidence, so `pubrun clean` still requires `--force-remote-locks` for those runs when the lock belongs to another host; see [HPC](hpc.md).
    diff --git a/docs/functional_spec.md b/docs/functional_spec.md
    --- a/docs/functional_spec.md
    +++ b/docs/functional_spec.md
    @@ -595,6 +595,7 @@
    -- **Pluggable adapters and priority order:** Registered adapters execute in deterministic `(priority, name)` order via `AdapterRegistry` (with programmatic registration and `pubrun.reconcile_adapters` entry-point discovery), with built-in `slurm` (priority `10`) running ahead of `local` (priority `20`). Adapter warnings route to Standard Error (`stderr`).
    +- **Pluggable adapters and priority order:** Registered adapters execute in deterministic `(priority, name)` order via `AdapterRegistry` (with programmatic registration and `pubrun.reconcile_adapters` entry-point discovery), with built-in adapters running in the order `slurm` (priority `10`), `pbs` (priority `11`), `lsf` (priority `12`), `sge` (priority `13`), then `local` (priority `20`). Adapter warnings route to Standard Error (`stderr`).
    +- **PBS `qstat`, LSF `bjobs`, and SGE `qacct` rules:** The built-in `pbs`, `lsf`, and `sge` adapters run `qstat -x -f -F json` (at most 200 job IDs per call), `bjobs -a -json -o "<fields>"` (at most 200 job IDs per call, with `LSB_DISPLAY_YEAR=Y` and inherited `LSB_BJOBS_FORMAT` and `LSB_HMS_TIME_FORMAT` removed), and one `qacct -j <job>` call per distinct job number (at most 200 calls per pass, stopping after the first timeout), all with `TZ=UTC` and `LC_ALL=C`. All three fail safe: not-found job IDs, unknown states, rescheduled SGE tasks (`failed` `24` or `25`), ambiguous or duplicate records, and unparseable output leave a run unresolved, while estimated LSF timestamps ending in ` L`, ` E`, or ` X` are discarded rather than treated as recorded end times. Each adapter rejects scheduler records whose start or end time does not fit the run start time within a 300-second tolerance (guarding against reused job IDs), writes only an allowlisted set of evidence fields (omitting user, host, job name, and environment fields), and caps every verdict at `medium` confidence.
    diff --git a/docs/manifest.md b/docs/manifest.md
    --- a/docs/manifest.md
    +++ b/docs/manifest.md
    @@ -787,7 +787,7 @@
    -| `adapter` | string | Yes | Registered reconciliation adapter name (`^[a-z][a-z0-9_-]{0,63}$`, for example `"slurm"` or `"local"`). |
    +| `adapter` | string | Yes | Registered reconciliation adapter name (`^[a-z][a-z0-9_-]{0,63}$`, for example `"slurm"`, `"pbs"`, `"lsf"`, `"sge"`, or `"local"`). |
    ```
    2. Default registry order (`PYTHONPATH=src python3 -c "import pubrun.noauto; import pubrun.reconcile as r; print([(a.name, a.priority) for a in r.get_default_registry(include_entry_points=False).list_adapters()])"`):
    ```text
    [('slurm', 10), ('pbs', 11), ('lsf', 12), ('sge', 13), ('local', 20)]
    ```
    Matches `docs/functional_spec.md` and `docs/architecture.md` exactly.
    3. `--reconcile` lines of `PYTHONPATH=src python3 -m pubrun status --help` (matches `docs/cli.md`):
    ```text
      --reconcile           Perform out-of-band reconciliation for unfinalized
                            runs (local PID/cgroup checks and Slurm, PBS, LSF, and
                            SGE scheduler queries), writing immutable
                            reconciliation.json sidecars without modifying
                            manifest.json.
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste `git diff -- README.md CHANGELOG.md` (showing all three `README.md` reconciliation updates and the `CHANGELOG.md` `[Unreleased]` `Added` entry), the output of required test 3 showing at least one match in each of the seven files, the `NO_EM_EN_DASHES` output of required test 4, and the final summary line of required test 1 (`tests/test_reconcile_cli.py`) showing zero failed.
  - Observed evidence:
    1. `git diff -U0 -- README.md CHANGELOG.md`:
    ```diff
    diff --git a/CHANGELOG.md b/CHANGELOG.md
    index a015ca9..d27bf60 100644
    --- a/CHANGELOG.md
    +++ b/CHANGELOG.md
    @@ -18,0 +19 @@ The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
    +- **PBS, LSF, and SGE out-of-band reconciliation.** `pubrun status --reconcile` now reconciles unfinalized PBS (`qstat -x -f -F json`), LSF (`bjobs -a -json`), and SGE (`qacct -j`) runs into `reconciliation.json`, mapping memory kills, run-time limits, preemption, and cancellation onto the existing reason tokens. Verdicts from these adapters carry `medium` confidence until they are checked on live clusters, so `pubrun clean` still requires `--force-remote-locks` for remote-locked runs. See [HPC](docs/hpc.md).
    diff --git a/README.md b/README.md
    index 0c99fae..579fecb 100644
    --- a/README.md
    +++ b/README.md
    @@ -382 +382 @@ pubrun roots prune --dry-run  # Preview stale markers for missing directories (-
    -Lists all runs with their current status (completed, failed, interrupted, broken pipe, running, crashed, ghost), or inspects a specific run in detail. Detects active processes via cross-platform PID liveness checks, supports multi-root scanning (`--all-roots`), scheduler array and `group_id` rollup grouping (`--group` / `--no-group`) with per-job task drill-down (`--job JOB_ID`), supports `--json` / `--jsonl` for versioned machine-readable output, and supports Command-Line Interface (CLI)-only out-of-band reconciliation (`--reconcile`) for unfinalized local or Slurm runs via immutable write-once `reconciliation.json` sidecars that never modify `manifest.json`.
    +Lists all runs with their current status (completed, failed, interrupted, broken pipe, running, crashed, ghost), or inspects a specific run in detail. Detects active processes via cross-platform PID liveness checks, supports multi-root scanning (`--all-roots`), scheduler array and `group_id` rollup grouping (`--group` / `--no-group`) with per-job task drill-down (`--job JOB_ID`), supports `--json` / `--jsonl` for versioned machine-readable output, and supports Command-Line Interface (CLI)-only out-of-band reconciliation (`--reconcile`) for unfinalized local, Slurm, PBS, LSF, or SGE runs via immutable write-once `reconciliation.json` sidecars that never modify `manifest.json`.
    @@ -392 +392 @@ pubrun status --dir /path      # Scan a non-default output directory
    -pubrun status --reconcile      # Reconcile unfinalized local/Slurm runs into reconciliation.json
    +pubrun status --reconcile      # Reconcile unfinalized local, Slurm, PBS, LSF, and SGE runs
    @@ -439 +439 @@ If a process is killed (`SIGKILL`, OOM, power loss), the lock file persists. `pu
    -For unfinalized runs that died silently (such as Linux OOM kills, host reboots, or Slurm compute-node timeouts and preemptions), run `pubrun status --reconcile` to classify terminal status out of band and persist an optional immutable `reconciliation.json` sidecar without mutating `manifest.json`.
    +For unfinalized runs that died silently (such as Linux OOM kills, host reboots, or Slurm, PBS, LSF, or SGE limit kills, timeouts, and preemptions), run `pubrun status --reconcile` to classify terminal status out of band and persist an optional immutable `reconciliation.json` sidecar without mutating `manifest.json`.
    ```
    2. Required test 3 match counts (`grep -c -i -E '\bpbs\b|qstat' ...`, at least one reconciliation match in all 7 files):
    ```text
    docs/hpc.md:11
    docs/cli.md:9
    docs/functional_spec.md:4
    docs/architecture.md:3
    docs/manifest.md:9
    README.md:6
    CHANGELOG.md:6
    ```
    Representative reconciliation lines: `docs/hpc.md:227`, `docs/cli.md:1083`, `docs/functional_spec.md:601`, `docs/architecture.md:346`, `docs/manifest.md:790`, `README.md:382`, `CHANGELOG.md:19`.
    3. Required test 4 (em/en-dash check):
    ```text
    NO_EM_EN_DASHES
    ```
    4. Required test 1 (`python3 -m pytest tests/test_reconcile_cli.py -v`):
    ```text
    ============================== 23 passed in 5.20s ==============================
    ```
    Additional checks: `python3 -m pytest tests/test_reconcile_cli.py tests/test_quality.py tests/test_sanitize_paths.py -v` -> `94 passed in 5.64s`; `aw sanitize --agent` -> `outcome: clean, findings: 0`.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** This plan has no open questions.
2. **Scope fence:** Edit only `docs/hpc.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/architecture.md`, `docs/manifest.md`, `README.md`, and `CHANGELOG.md`. Do not edit code or tests; if the code does not match this plan, document the code and record the difference. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit qdem95 -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize qdem95 --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
