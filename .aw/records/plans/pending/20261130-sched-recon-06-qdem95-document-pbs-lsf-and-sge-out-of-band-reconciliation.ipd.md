# IPD: Document PBS, LSF, and SGE out-of-band reconciliation

- Date: 2026-11-30
- Kind: child
- Concern: After children `hgfk8u`, `vz6eqy`, `z4ubi0`, and `6010qd` land, `docs/hpc.md` still says that `pubrun status --reconcile` ships only the Slurm and local adapters, and the other documents name only those two. Users on Portable Batch System (PBS), Load Sharing Facility (LSF), and Sun Grid Engine (SGE) clusters would not learn that the feature exists, what it needs from the cluster, or why its verdicts carry `medium` confidence.
- Scope: Update the reconciliation text in `docs/hpc.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/architecture.md`, `docs/manifest.md`, and `README.md`, and add a `CHANGELOG.md` `[Unreleased]` `Added` entry. Change no code and no test.
- Scope-Paths: docs/hpc.md, docs/cli.md, docs/functional_spec.md, docs/architecture.md, docs/manifest.md, README.md, CHANGELOG.md
- Item-Dependencies: executed:6010qd
- Status: to-review
- Work-Kind: feature
- Priority: low
- From-Backlog: fw6yj1
- Set: sched-recon
- Order: 6
- Highest E allocated: 03
- Author: Claude Opus 5.5
- Id: qdem95

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): status set to to-review
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Make every user-facing document that describes `pubrun status --reconcile` match the code after Set `sched-recon`: five built-in adapters in a fixed order, the cluster settings each scheduler adapter needs, the cases that stay unresolved, and the `medium` confidence cap that keeps `pubrun clean` from deleting a remote-locked run on these adapters' word alone.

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

Before writing, read `src/pubrun/reconcile/pbs.py`, `lsf.py`, `sge.py`, and `base.py::_ensure_builtin_adapters_registered` as they exist on disk, and document what the code does. When the code and this plan differ, the code wins; note the difference in the `V-*` evidence. User-facing prose in this plan's files must contain no em or en dashes (`AGENTS.md` execution contract).

### Task group 1: HPC guide

- [ ] E-01 Update the "Out-of-band reconciliation (`pubrun status --reconcile`)" section of `docs/hpc.md`:
  - In the opening paragraph, replace the sentence that says `--reconcile` "ships only the built-in Slurm and local adapters" with a sentence that names the five built-in adapters (Slurm, PBS, LSF, SGE, and local) and keeps the mention of the `pubrun.reconcile_adapters` plugin interface.
  - After the "Batched Slurm queries" bullet, add one bullet per scheduler. Each bullet states the command, the batch or call limit, the environment settings, the status and reason mapping in one sentence, what stays unresolved, and the cluster requirement:
    - **PBS (`qstat`):** `qstat -x -f -F json`, at most 200 IDs per call, `TZ=UTC` and `LC_ALL=C`. Requires OpenPBS or PBS Professional with `job_history_enable=true` on the server; TORQUE is not supported. Memory kills (`Exit_status` `-27` and `-26`) map to `oom_killed`, wall-time and CPU-time kills (`-29` and `-28`) map to `timeout`, and a signal kill (`256 + N`) maps to `failed` with the signal recorded. Unknown or purged job IDs stay unresolved.
    - **LSF (`bjobs`):** `bjobs -a -json -o "<fields>"`, at most 200 IDs per call, `TZ=UTC`, `LC_ALL=C`, and `LSB_DISPLAY_YEAR=Y`, with inherited `LSB_BJOBS_FORMAT` and `LSB_HMS_TIME_FORMAT` removed. Requires LSF 10.1 or later. `TERM_MEMLIMIT` and `TERM_SWAP` map to `oom_killed`, `TERM_RUNLIMIT`, `TERM_CPULIMIT`, and `TERM_DEADLINE` map to `timeout`, `TERM_PREEMPT` maps to `preempted`, and `TERM_OWNER` and `TERM_ADMIN` (and their `FORCE` forms) map to `cancelled`. `bjobs` keeps finished jobs only for `CLEAN_PERIOD` seconds (one hour by default), so older runs stay unresolved.
    - **SGE (`qacct`):** one `qacct -j <job>` call per distinct job number, at most 200 calls per pass, stopping after the first timeout, `TZ=UTC` and `LC_ALL=C`. `qacct` scans the whole accounting file on each call, so large accounting files make each call slow. A running task has no accounting record and stays unresolved, as does a task that SGE will run again (`failed` 24 or 25). `failed` 37 and 100 map to `crashed` with reason `failed`, because `qacct` does not say which limit stopped the job.
  - Add one bullet titled **Confidence and cleanup for PBS, LSF, and SGE** that says: every verdict from these three adapters has `medium` confidence because their output formats are tested against recorded examples, not against live clusters; `pubrun clean` and the Terminal User Interface (TUI) therefore still require `--force-remote-locks` to delete a remote-locked run that one of these adapters reconciled; and each adapter rejects a scheduler record whose times do not fit the run's start time, which protects against reused job IDs.
  - Add `pubrun status --reconcile --job 5001 -s crashed   # Works the same for PBS, LSF, and SGE job IDs` to the example block, aligned with the existing comments.
  - Depends on: none
  - Expected outcome: `docs/hpc.md` describes all five adapters and no longer says that only Slurm and local ship.
  - Execution state: pending

### Task group 2: Reference documents

- [ ] E-02 Update the reference documents:
  - `docs/cli.md`:
    - In the `pubrun status --reconcile` row of the command table, replace "batched Slurm `squeue`/`sacct` queries (`<= 200` job IDs per call)" with "batched Slurm `squeue`/`sacct`, PBS `qstat`, and LSF `bjobs` queries (`<= 200` job IDs per call) and per-job SGE `qacct` queries (`<= 200` calls per pass)".
    - In the `--reconcile` row of the flag table, replace "built-in Slurm and local PID/`boot_id`/cgroup adapters" with "built-in Slurm, PBS, LSF, SGE, and local PID/`boot_id`/cgroup adapters".
    - In the "Out-of-band reconciliation (`--reconcile`)" paragraph, change "such as missing Slurm binaries or timeouts" to "such as a missing `squeue`, `qstat`, `bjobs`, or `qacct` binary, or a timeout", and add one sentence: "PBS, LSF, and SGE verdicts carry `medium` confidence, so `pubrun clean` still requires `--force-remote-locks` for those runs when the lock belongs to another host; see [HPC](hpc.md)."
  - `docs/functional_spec.md`, section "Out-of-Band Reconciliation (`--reconcile`)":
    - In the "Pluggable adapters and priority order" bullet, state the order `slurm` (`10`), `pbs` (`11`), `lsf` (`12`), `sge` (`13`), then `local` (`20`).
    - After the "Batched Slurm" bullet, add one bullet named "PBS `qstat`, LSF `bjobs`, and SGE `qacct` rules" that states the commands, the 200 limits, the fail-safe rule (not-found IDs, unknown states, rescheduled SGE tasks, estimated LSF times, and unparseable output leave a run unresolved), the job-ID reuse check against the run start time with a 300-second tolerance, the evidence allowlist (no user, host, job name, or environment fields), and the `medium` confidence cap.
  - `docs/architecture.md`, "Out-of-Band Reconciliation Package" bullet: add `_scheduler_cli.py`, `pbs.py`, `lsf.py`, and `sge.py` to the file list, and replace the sentence on built-in adapter order with one that lists `slurm` (10), `pbs` (11, batched `qstat`), `lsf` (12, batched `bjobs`), `sge` (13, per-job `qacct`), and `local` (20), noting that the three new adapters share private helpers in `_scheduler_cli.py` and cap confidence at `medium`.
  - `docs/manifest.md`, `reconciliation.json` field table: in the `adapter` row, change the examples to `"slurm"`, `"pbs"`, `"lsf"`, `"sge"`, or `"local"`.
  - Depends on: none
  - Expected outcome: Each reference document names the five adapters and matches the code.
  - Execution state: pending

### Task group 3: README and changelog

- [ ] E-03 Update `README.md` and `CHANGELOG.md`:
  - `README.md`: change the example comment `# Reconcile unfinalized local/Slurm runs into reconciliation.json` to `# Reconcile unfinalized local, Slurm, PBS, LSF, and SGE runs`, keeping the column alignment of the block. In the paragraph that starts "For unfinalized runs that died silently", change "Slurm compute-node timeouts and preemptions" to "Slurm, PBS, LSF, or SGE limit kills, timeouts, and preemptions".
  - `CHANGELOG.md`: add one bullet at the end of `## [Unreleased]` `### Added`: "**PBS, LSF, and SGE out-of-band reconciliation.** `pubrun status --reconcile` now reconciles unfinalized PBS (`qstat -x -f -F json`), LSF (`bjobs -a -json`), and SGE (`qacct -j`) runs into `reconciliation.json`, mapping memory kills, run-time limits, preemption, and cancellation onto the existing reason tokens. Verdicts from these adapters carry `medium` confidence until they are checked on live clusters, so `pubrun clean` still requires `--force-remote-locks` for remote-locked runs. See [HPC](docs/hpc.md)."
  - Depends on: none
  - Expected outcome: The README and the changelog mention the new adapters.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `docs/hpc.md` line 224 currently says that `--reconcile` "ships only the built-in Slurm and local adapters plus the `pubrun.reconcile_adapters` plugin interface".
- `docs/cli.md` describes `--reconcile` in the `status` command table, the `status` flag table, and the "Out-of-band reconciliation (`--reconcile`)" paragraph.
- `docs/functional_spec.md` states the adapter priority order in the "Pluggable adapters and priority order" bullet, and `docs/architecture.md` lists the package files in the "Out-of-Band Reconciliation Package" bullet.
- `docs/manifest.md` gives `"slurm"` and `"local"` as example adapter names in the `reconciliation.json` field table.
- `README.md` line 388 has the example comment `# Reconcile unfinalized local/Slurm runs into reconciliation.json`.
- `CHANGELOG.md` has an `## [Unreleased]` section with an `### Added` list.
- `AGENTS.md` "Doc-sync discipline" asks for `/assess documentation` after a change to user-visible behavior; the `V-*` items below perform the cross-check that the lens requires (every claim compared with the code).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `DOC-01` | documentation | Medium | Low | Naive User | `docs/hpc.md` says only Slurm and local reconciliation ship. That becomes false once Set `sched-recon` lands. |
| `DOC-02` | documentation; safety | Medium | Low | Skeptic | Users need to know why PBS, LSF, and SGE verdicts do not unlock `pubrun clean`, or they will read it as a defect. |
| `DOC-03` | documentation | Low | Low | Domain Expert | The adapters need cluster settings (`job_history_enable`, `CLEAN_PERIOD`, accounting file size). Without them, an unresolved run looks like a failure of `pubrun`. |

## Proposed changes (ordered, validatable)

1. `E-01` (`docs/hpc.md`): per-scheduler bullets, the confidence and cleanup bullet, and one example line.
2. `E-02` (`docs/cli.md`, `docs/functional_spec.md`, `docs/architecture.md`, `docs/manifest.md`): adapter lists, order, and rules.
3. `E-03` (`README.md`, `CHANGELOG.md`): example comment, summary sentence, and changelog entry.

## Deferred / out of scope (with reason)

- A documented procedure for checking the adapters on a live cluster belongs with the live-cluster work.
  - Carrier: yxptdx
- `docs/api.md` documents the public Python Application Programming Interface (API) and does not cover the reconciliation package, which is command-line only. It needs no change.
  - Carrier-Declined: `docs/api.md` has no reconciliation section to update.

## Scope check

- Over-scope: none. Only documentation and the changelog change.
- Under-scope: none. The documents listed are every user-facing document that names the reconciliation adapters (`grep -rln -i "reconcil" docs README.md`).

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_cli.py -v`, to confirm that no documentation edit was needed by a test and that the help text in `src/pubrun/__main__.py` still matches `docs/cli.md`.
2. `grep -n -i "ships only the built-in Slurm" docs/hpc.md`, which must print nothing.
3. `grep -n "\"pbs\"\|pbs\b.*11\|qstat" docs/hpc.md docs/cli.md docs/functional_spec.md docs/architecture.md docs/manifest.md README.md CHANGELOG.md`, which must show at least one line in each file.
4. `grep -n -P "[\x{2013}\x{2014}]" <each changed file>` on the changed lines only (compare with `git diff -U0`), which must show no new em or en dash.

## Spec / documentation sync

This plan is the documentation sync for Set `sched-recon`. No spec governs reconciliation, so no spec changes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff -- docs/hpc.md`. Paste the empty output of required test 2. For each claim in the new PBS, LSF, and SGE bullets (command, limit, environment, mapping, unresolved cases, and confidence), paste the matching line from `src/pubrun/reconcile/pbs.py`, `lsf.py`, or `sge.py` (for example from `grep -n "priority\|confidence=\|LSB_DISPLAY_YEAR\|\"-x\"" src/pubrun/reconcile/*.py`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `git diff -- docs/cli.md docs/functional_spec.md docs/architecture.md docs/manifest.md`. Paste the output of `python3 -c "import pubrun.reconcile as r; print([(a.name, a.priority) for a in r.get_default_registry(include_entry_points=False).list_adapters()])"` and show that it matches the order stated in `docs/functional_spec.md` and `docs/architecture.md`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `git diff -- README.md CHANGELOG.md`, the output of required test 3 showing a match in each of the seven files, the empty output of required test 4, and the final summary line of required test 1 showing zero failed.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** This plan has no open questions.
2. **Scope fence:** Edit only `docs/hpc.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/architecture.md`, `docs/manifest.md`, `README.md`, and `CHANGELOG.md`. Do not edit code or tests; if the code does not match this plan, document the code and record the difference. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit qdem95 -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize qdem95 --actor '<agent/model>' --message '<summary>' --apply`.
