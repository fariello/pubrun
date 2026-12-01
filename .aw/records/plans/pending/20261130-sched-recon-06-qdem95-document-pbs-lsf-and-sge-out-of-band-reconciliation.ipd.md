# IPD: Document PBS, LSF, and SGE out-of-band reconciliation

- Date: 2026-11-30
- Kind: child
- Concern: After children `hgfk8u`, `vz6eqy`, `z4ubi0`, and `6010qd` land, `docs/hpc.md` still says that `pubrun status --reconcile` ships only the Slurm and local adapters, and the other documents name only those two. Users on Portable Batch System (PBS), Load Sharing Facility (LSF), and Sun Grid Engine (SGE) clusters would not learn that the feature exists, what it needs from the cluster, or why its verdicts carry `medium` confidence.
- Scope: Update the reconciliation text in `docs/hpc.md`, `docs/cli.md`, `docs/functional_spec.md`, `docs/architecture.md`, `docs/manifest.md`, and `README.md`, and add a `CHANGELOG.md` `[Unreleased]` `Added` entry. Change no code and no test.
- Scope-Paths: docs/hpc.md, docs/cli.md, docs/functional_spec.md, docs/architecture.md, docs/manifest.md, README.md, CHANGELOG.md
- Item-Dependencies: executed:6010qd
- Status: approved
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
- Approval: 2026-12-01, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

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

- [ ] E-01 Update the "Out-of-band reconciliation (`pubrun status --reconcile`)" section of `docs/hpc.md`:
  - In the opening paragraph, replace the sentence that says `--reconcile` "ships only the built-in Slurm and local adapters" with a sentence that names the five built-in adapters (Slurm, PBS, LSF, SGE, and local) and keeps the mention of the `pubrun.reconcile_adapters` plugin interface.
  - After the "Batched Slurm queries" bullet, add one bullet per scheduler. Each bullet states the command, the batch or call limit, the Coordinated Universal Time (UTC) and locale environment settings, the status and reason mapping in one sentence, what stays unresolved, and the cluster requirement:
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
    - In the `--reconcile` row of the flag table, replace "built-in Slurm and local PID/`boot_id`/cgroup adapters" with "built-in Slurm, PBS, LSF, SGE, and local Process Identifier (PID)/`boot_id`/cgroup adapters" (or keep `PID` where already expanded in the section).
    - In the "Out-of-band reconciliation (`--reconcile`)" paragraph, change "such as missing Slurm binaries or timeouts" to "such as a missing `squeue`, `qstat`, `bjobs`, or `qacct` binary, or a timeout", and add one sentence: "PBS, LSF, and SGE verdicts carry `medium` confidence, so `pubrun clean` still requires `--force-remote-locks` for those runs when the lock belongs to another host; see [HPC](hpc.md)."
  - `docs/functional_spec.md#Out-of-Band Reconciliation (--reconcile)`:
    - In the "Pluggable adapters and priority order" bullet, state the order `slurm` (`10`), `pbs` (`11`), `lsf` (`12`), `sge` (`13`), then `local` (`20`).
    - After the "Batched Slurm" bullet, add one bullet named "PBS `qstat`, LSF `bjobs`, and SGE `qacct` rules" that states the commands, the 200 limits, the fail-safe rule (not-found IDs, unknown states, rescheduled SGE tasks, ambiguous or duplicate records, and unparseable output leave a run unresolved, while estimated LSF timestamps ending in ` L`, ` E`, or ` X` are discarded rather than treated as recorded end times), the job-ID reuse check against the run start time with a 300-second tolerance, the evidence allowlist (no user, host, job name, or environment fields), and the `medium` confidence cap.
  - `docs/architecture.md#21. System Components`, "Out-of-Band Reconciliation Package" bullet: add `_scheduler_cli.py`, `pbs.py`, `lsf.py`, and `sge.py` to the file list, and replace the sentence on built-in adapter order with one that lists `slurm` (10), `pbs` (11, batched `qstat`), `lsf` (12, batched `bjobs`), `sge` (13, per-job `qacct`), and `local` (20), noting that the three new adapters share private helpers in `_scheduler_cli.py` and cap confidence at `medium`.
  - `docs/manifest.md#Reconciliation Sidecar (reconciliation.json)`, `reconciliation.json` field table: in the `adapter` row, change the examples to `"slurm"`, `"pbs"`, `"lsf"`, `"sge"`, or `"local"`.
  - Depends on: none
  - Expected outcome: Each reference document names the five adapters and matches the code.
  - Execution state: pending

### Task group 3: README and changelog

- [ ] E-03 Update `README.md` and `CHANGELOG.md`:
  - `README.md`:
    - In `README.md#pubrun status`, change "for unfinalized local or Slurm runs" to "for unfinalized local, Slurm, PBS, LSF, or SGE runs".
    - In the `pubrun status` example block, change the comment `# Reconcile unfinalized local/Slurm runs into reconciliation.json` to `# Reconcile unfinalized local, Slurm, PBS, LSF, and SGE runs`, keeping the column alignment of the block.
    - In the paragraph that starts "For unfinalized runs that died silently", change "Slurm compute-node timeouts and preemptions" to "Slurm, PBS, LSF, or SGE limit kills, timeouts, and preemptions".
  - `CHANGELOG.md`: add one bullet at the end of `## [Unreleased]` `### Added`: "**PBS, LSF, and SGE out-of-band reconciliation.** `pubrun status --reconcile` now reconciles unfinalized PBS (`qstat -x -f -F json`), LSF (`bjobs -a -json`), and SGE (`qacct -j`) runs into `reconciliation.json`, mapping memory kills, run-time limits, preemption, and cancellation onto the existing reason tokens. Verdicts from these adapters carry `medium` confidence until they are checked on live clusters, so `pubrun clean` still requires `--force-remote-locks` for remote-locked runs. See [HPC](docs/hpc.md)."
  - Depends on: none
  - Expected outcome: The README and the changelog mention the new adapters, with no remaining Slurm-only reconciliation statement in `README.md`.
  - Execution state: pending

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

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff -- docs/hpc.md`. Paste the empty output of required test 2. For each claim in the new PBS, LSF, and SGE bullets (command, limit, environment, mapping, unresolved cases, and confidence), paste the matching lines from `src/pubrun/reconcile/_scheduler_cli.py`, `src/pubrun/reconcile/pbs.py`, `src/pubrun/reconcile/lsf.py`, and `src/pubrun/reconcile/sge.py` (for example from `grep -n "SCHED_MAX_BATCH_SIZE\|START_SKEW_SECONDS\|priority\|confidence=\|LSB_DISPLAY_YEAR\|\"-x\"" src/pubrun/reconcile/*.py`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `git diff -- docs/cli.md docs/functional_spec.md docs/architecture.md docs/manifest.md`. Paste the output of `PYTHONPATH=src python3 -c "import pubrun.noauto; import pubrun.reconcile as r; print([(a.name, a.priority) for a in r.get_default_registry(include_entry_points=False).list_adapters()])"` (importing `pubrun.noauto` first avoids auto-starting a stray run directory in the working tree, and `PYTHONPATH=src` ensures the current checkout is imported) and show that it matches the order stated in `docs/functional_spec.md` and `docs/architecture.md`. Paste the `--reconcile` lines of `PYTHONPATH=src python3 -m pubrun status --help` showing parity with `docs/cli.md`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `git diff -- README.md CHANGELOG.md` (showing all three `README.md` reconciliation updates and the `CHANGELOG.md` `[Unreleased]` `Added` entry), the output of required test 3 showing at least one match in each of the seven files, the `NO_EM_EN_DASHES` output of required test 4, and the final summary line of required test 1 (`tests/test_reconcile_cli.py`) showing zero failed.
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
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize qdem95 --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
