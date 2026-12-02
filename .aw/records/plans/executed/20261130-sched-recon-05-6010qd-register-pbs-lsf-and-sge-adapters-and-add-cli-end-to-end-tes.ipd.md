# IPD: Register PBS, LSF, and SGE adapters and add CLI end-to-end tests

- Date: 2026-11-30
- Kind: child
- Concern: The PBS (`hgfk8u`), LSF (`vz6eqy`), and SGE (`z4ubi0`) adapters do nothing for users until the default adapter registry loads them, and `pubrun status --help` still describes only local and Slurm reconciliation. No test yet drives the new adapters through the real command line.
- Scope: Register the three adapters in `src/pubrun/reconcile/base.py::_ensure_builtin_adapters_registered`, re-export them from `src/pubrun/reconcile/__init__.py`, update the `--reconcile` help text in `src/pubrun/__main__.py`, update the default-order assertions in `tests/test_reconcile_cli.py`, and add command-line end-to-end tests that use fake `qstat`, `bjobs`, and `qacct` executables. Documentation belongs to child `qdem95`.
- Scope-Paths: src/pubrun/reconcile/base.py, src/pubrun/reconcile/__init__.py, src/pubrun/__main__.py, tests/test_reconcile_cli.py
- Item-Dependencies: executed:hgfk8u, executed:vz6eqy, executed:z4ubi0
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: low
- From-Backlog: fw6yj1
- Set: sched-recon
- Order: 5
- Highest E allocated: 04
- Author: Claude Opus 5.5
- Id: 6010qd

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 6010qd verified (set sched-recon, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-005
- 2026-12-01 to-review (aw set): status set to to-review
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Make `pubrun status --reconcile` use the Portable Batch System (PBS), Load Sharing Facility (LSF), and Sun Grid Engine (SGE) adapters by default, in a fixed order, and prove through the real Command-Line Interface (CLI) that each one writes a correct `reconciliation.json` and that `pubrun clean` still refuses to delete a remote-locked run on a `medium`-confidence verdict.

The default registry runs adapters in `(priority, name)` order. After this plan, the built-in adapter order is:

```mermaid
flowchart LR
    S["slurm (10)"] --> P["pbs (11)"] --> L["lsf (12)"] --> G["sge (13)"] --> LO["local (20)"]
```

Entry-point adapters loaded from `pubrun.reconcile_adapters` sort into this chain by their own `(priority, name)` rather than always running after `local`. Each adapter only takes candidates whose `scheduler.kind` matches its name (or, for `local`, runs on the current host). A run that one adapter leaves unresolved passes to the next. The scheduler adapters run before `local` for the same reason Slurm does: the scheduler knows why a job ended, while the local check only knows that a process is gone.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Registration and re-exports

- [x] E-01 Register and re-export the three adapters:
  - In `src/pubrun/reconcile/base.py::_ensure_builtin_adapters_registered`, import `src/pubrun/reconcile/pbs.py::PbsReconciliationAdapter` (`from pubrun.reconcile.pbs import PbsReconciliationAdapter`), `src/pubrun/reconcile/lsf.py::LsfReconciliationAdapter` (`from pubrun.reconcile.lsf import LsfReconciliationAdapter`), and `src/pubrun/reconcile/sge.py::SgeReconciliationAdapter` (`from pubrun.reconcile.sge import SgeReconciliationAdapter`) inside the function, next to the existing local imports. Register them in the existing loop, in the order `Slurm, Pbs, Lsf, Sge, Local`. Keep the `if _DEFAULT_REGISTRY.get(adapter.name) is None` guard, so an adapter that a user registered first under the same name is kept. Update the docstring to name all five adapters.
  - In `src/pubrun/reconcile/__init__.py`, import the three classes and add `"LsfReconciliationAdapter"`, `"PbsReconciliationAdapter"`, and `"SgeReconciliationAdapter"` to `__all__` in alphabetical position.
  - Depends on: none
  - Expected outcome: `get_default_registry(include_entry_points=False).list_adapters()` returns `slurm` (10), `pbs` (11), `lsf` (12), `sge` (13), and `local` (20) in that order, and `import pubrun` still does not load `pubrun.reconcile`.
  - Execution state: performed

### Task group 2: Help text

- [x] E-02 In `src/pubrun/__main__.py`, change the `help=` string of the `status_parser` `--reconcile` argument to: `"Perform out-of-band reconciliation for unfinalized runs (local PID/cgroup checks and Slurm, PBS, LSF, and SGE scheduler queries), writing immutable reconciliation.json sidecars without modifying manifest.json."`. Change nothing else in the file.
  - Depends on: none
  - Expected outcome: `pubrun status --help` lists `--reconcile` with the new text.
  - Execution state: performed

### Task group 3: Default-order test updates

- [x] E-03 In `tests/test_reconcile_cli.py`, class `TestDefaultAdapterWiring`:
  - In `test_reconcile_package_reexports_builtin_adapters`, also assert that the three new names are in `reconcile_pkg.__all__`, that each re-exported class is the class from its defining module (`pubrun.reconcile.pbs`, `pubrun.reconcile.lsf`, `pubrun.reconcile.sge`), and that each has the expected `name` and `priority` (`pbs` 11, `lsf` 12, `sge` 13).
  - In `test_default_registry_order_unregister_persistence_and_override`, replace `names[:2] == [("slurm", 10), ("local", 20)]` with `names[:5] == [("slurm", 10), ("pbs", 11), ("lsf", 12), ("sge", 13), ("local", 20)]`.
  - In `test_custom_override_registered_before_first_get_default_registry_preserved`, replace the `[:2]` assertion with `[:5] == [("slurm", 5), ("pbs", 11), ("lsf", 12), ("sge", 13), ("local", 20)]`.
  - Add `test_scheduler_adapters_skip_path_lookup_without_candidates`: in a fresh subprocess (using `_clean_cli_env(tmp_path)`), import `pubrun.noauto` before `pubrun.reconcile`, replace `shutil.which` with a helper that records every call and raises `AssertionError`, run `reconcile_runs([run_dir], registry=get_default_registry(include_entry_points=False))` on one dead local-only run directory, and assert inside the subprocess that the recorded `shutil.which` call list is empty, `summary.warnings == ()`, `summary.reconciled == 1`, and `summary.adapters_used == ("local",)` (not just exit code 0, because `src/pubrun/reconcile/engine.py::reconcile_runs` catches `Exception` from `can_handle`/`reconcile_batch` into `summary.warnings`), and assert outside that the subprocess exits 0. This proves the new adapters never search `PATH` when no run belongs to their scheduler.
  - Depends on: E-01
  - Expected outcome: The three updated tests and the new test pass.
  - Execution state: performed

### Task group 4: Command-line end-to-end tests

- [x] E-04 Add class `TestSchedulerReconcileEndToEnd` to `tests/test_reconcile_cli.py`. Build runs with the existing `_make_lock_run` helper (with `with_running_manifest=True`, a remote `hostname`, and a recent Coordinated Universal Time (UTC) `started_at_utc` such as `now - 120.0`, under 48 hours old so remote locks start as `running` before reconciliation), install fake executables with the existing `_install_fake_bin` helper, and run the command line with the existing `_run_cli` and `_clean_cli_env` helpers. Each fake executable appends its arguments to a JavaScript Object Notation (JSON) Lines log and prints fixture output built from research `f13s5j` (`.aw/records/research/20261130-sched-recon-01-f13s5j-pbs-lsf-sge-accounting-cli-formats.claude-opus.findings.md`), with fixture UTC timestamps (`stime`/`obittime`, `START_TIME`/`FINISH_TIME`, `start_time`/`end_time`) derived from each run's `started_at_utc` within `START_SKEW_SECONDS` (300 seconds) so every adapter's `start_time_matches` reuse guard succeeds. Add:
  - `test_pbs_memory_kill_reconciles_through_cli`: one PBS run (`kind` `"pbs"`, `job_id` `"5001.pbs"`) and a fake `qstat` that prints a `Jobs` object with `job_state` `"F"`, `Exit_status` `-27`, and aligned UTC `stime`/`obittime`. Run `pubrun status --reconcile --dir <runs> --json`. Assert exit code 0, a `reconciliation.json` that validates against `schemas/reconciliation.schema.json` with `adapter == "pbs"`, `status == "crashed"`, `reason == "oom_killed"`, and `confidence == "medium"`, `reconciliation_summary.reconciled == 1`, a logged `qstat` call containing `-x`, `-f`, `-F`, `json`, and `5001.pbs`, and an unchanged `manifest.json` hash.
  - `test_lsf_run_limit_reconciles_through_cli`: one LSF array run (`kind` `"lsf"`, `job_id` `"6001"`, `array_job_id` `"6001"`, `array_task_id` `"2"`) and a fake `bjobs` that prints one `RECORDS` entry with `JOBID` `"6001"`, `JOBINDEX` `"2"`, `STAT` `"EXIT"`, `EXIT_REASON` `"TERM_RUNLIMIT: job killed after reaching LSF run time limit"`, and aligned UTC `START_TIME`/`FINISH_TIME`. Run `pubrun status --reconcile --dir <runs> --json`. Assert exit code 0, a `reconciliation.json` that validates against `schemas/reconciliation.schema.json` with `adapter == "lsf"`, `status == "crashed"`, `reason == "timeout"`, and `confidence == "medium"`, `reconciliation_summary.reconciled == 1`, a logged `bjobs` call containing `-a`, `-json`, `-o`, and `6001[2]`, and an unchanged `manifest.json` hash.
  - `test_sge_completed_and_not_found_through_cli`: two SGE runs (`kind` `"sge"`, `job_id` `"7001"` and `"7002"`) and a fake `qacct` that prints a `jobnumber 7001`, `taskid undefined`, `failed 0`, `exit_status 0` record with aligned UTC `start_time`/`end_time` for `7001` and prints `error: job id 7002 not found` to standard error with exit code 1 for `7002`. Run `pubrun status --reconcile --dir <runs> --json`. Assert exit code 0, one schema-valid `reconciliation.json` for `7001` with `adapter == "sge"`, `status == "completed"`, `reason == "completed"`, and `confidence == "medium"`, `reconciliation_summary.reconciled == 1`, an unchanged `manifest.json` hash for `7001`, logged `qacct` calls containing `-j` for `7001` and `7002`, no sidecar for `7002`, `reconciliation_summary.unresolved == 1`, and no warning mentioning `7002` in either `reconciliation_summary.warnings` or standard error.
  - `test_missing_scheduler_binaries_keep_runs_unresolved`: one run of each kind (`pbs`, `lsf`, `sge`), with `PATH` set to an empty directory (`override_path=str(empty_bin)`). Assert exit code 0, valid JSON on standard output, `reconciliation_summary.unresolved == 3`, no sidecar written, and warnings mentioning `qstat`, `bjobs`, and `qacct` in both `reconciliation_summary.warnings` and standard error.
  - `test_clean_refuses_medium_confidence_scheduler_verdict`: reuse the PBS fixture (with recent `started_at_utc` under 48 hours old so the run starts as `running` and flips to `crashed` via the PBS `medium`-confidence sidecar) to reconcile a remote-locked run, then run `pubrun clean --dir <runs> -s crashed -y`. Assert exit code 0, the run directory still exists, and standard output reports a skipped remote-host lock (`"unverified remote-host lock"`). This shows that a `medium` verdict from a new adapter does not bypass `src/pubrun/status.py::_remote_lock_reconciled`.
  - Add no platform skip to these tests. `_install_fake_bin` already builds a Windows launcher, so they run on Linux, macOS, and Windows.
  - Depends on: E-01, E-03
  - Expected outcome: `python3 -m pytest tests/test_reconcile_cli.py -v` passes with zero failures.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/reconcile/base.py::_ensure_builtin_adapters_registered` imports the built-in adapters inside the function, so `import pubrun.reconcile.base` stays light. It registers each adapter only when no adapter with that name exists yet, which lets a user override a built-in adapter.
- `tests/test_reconcile_cli.py::TestDefaultAdapterWiring` asserts the default order as `names[:2] == [("slurm", 10), ("local", 20)]` in two tests. Adding priorities 11 to 13 breaks that assertion, so this plan updates it.
- `tests/test_reconcile_cli.py::TestSlurmReconcileEndToEnd` shows the fake-executable pattern: `_install_fake_bin` writes a Python shim (a native launcher on Windows), `_clean_cli_env(extra_path=...)` puts it first on `PATH`, and each shim logs its arguments to a JSON Lines file.
- `tests/test_reconciliation_downstream_use_cases.py::TestCleanDeleteAndPruneReconciliation.test_clean_and_delete_skip_medium_confidence_sidecar` already proves that a hand-written `medium` sidecar does not bypass a remote lock. The new `clean` test proves the same for a sidecar the PBS adapter wrote.
- `tests/test_report_subpackage_integrity.py` checks that `import pubrun` does not load `pubrun.reconcile` in all six import modes.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `REG-01` | functionality | Medium | Low | Domain Expert | Unregistered adapters do nothing for users. Registration makes `--reconcile` handle PBS, LSF, and SGE runs by default. |
| `REG-02` | compatibility | Low | Low | Architect | Two tests pin the first two default adapters. The new order keeps `slurm` first and `local` last among built-ins, and the tests are updated to the full list. |
| `REG-03` | safety | High | Low | Skeptic | Unit tests use a fake runner. A command-line test with fake executables shows the real path, including `pubrun clean` refusing a `medium` verdict. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/__init__.py`): register and re-export the three adapters.
2. `E-02` (`src/pubrun/__main__.py`): update the `--reconcile` help text.
3. `E-03` (`tests/test_reconcile_cli.py`): update the default-order assertions and add the no-`PATH`-lookup test.
4. `E-04` (`tests/test_reconcile_cli.py`): add command-line end-to-end tests for PBS, LSF, SGE, missing executables, and `pubrun clean`.

## Deferred / out of scope (with reason)

- User-facing documentation of the new adapters belongs to child `qdem95` (`.aw/records/plans/pending/20261130-sched-recon-06-qdem95-document-pbs-lsf-and-sge-out-of-band-reconciliation.ipd.md`).
  - Carrier: qdem95
- Running the tests against real `qstat`, `bjobs`, and `qacct` executables needs a live cluster and is carried by backlog item `yxptdx` (`.aw/records/backlog/blocked/20261130-sched-recon-01-yxptdx-validate-pbs-lsf-and-sge-reconciliation-adapters-o.backlog.md`).
  - Carrier: yxptdx

## Scope check

- Over-scope: none. Each edit is required for registration, help text, or tests.
- Under-scope: none for Order 5. Documentation belongs to child `qdem95`.

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_cli.py -v`
2. `python3 -m pytest tests/test_reconcile_core.py tests/test_reconcile_slurm.py tests/test_reconcile_local.py tests/test_reconcile_scheduler_cli.py tests/test_reconcile_pbs.py tests/test_reconcile_lsf.py tests/test_reconcile_sge.py tests/test_reconcile_consumers.py tests/test_reconciliation_downstream_use_cases.py tests/test_report_subpackage_integrity.py -v`
3. `python3 -m mypy --python-version 3.10` and `for p in linux win32 darwin; do python3 -m mypy --platform "$p" || exit 1; done` (uses the `[tool.mypy]` `files` list in `pyproject.toml`, which covers `src/pubrun`, matching `.github/workflows/ci.yml` `typecheck`).
4. `python3 -m pytest tests/ -p randomly -q`, the full suite, with zero failures.
5. Matrix validation: `AGENTS.md` requires the 3-OS by Python 3.8 to 3.14 continuous integration (CI) matrix for import and command-line entry-path changes. The executor does not push. The maintainer confirms the matrix after pushing.

## Spec / documentation sync

Not applicable for Order 5. No spec governs reconciliation. Child `qdem95` (Order 6) documents the registration order and the help text.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the output of `PYTHONPATH=src python3 -c "import pubrun.noauto; import pubrun.reconcile as r; print([(a.name, a.priority) for a in r.get_default_registry(include_entry_points=False).list_adapters()])"` (importing `pubrun.noauto` first avoids auto-starting a stray run directory in the working tree, and `PYTHONPATH=src` ensures the current checkout is imported), showing the five built-in adapters in the order `slurm` (10), `pbs` (11), `lsf` (12), `sge` (13), `local` (20). The output comes from `src/pubrun/reconcile/base.py::_ensure_builtin_adapters_registered`, changed by E-01. Paste the final summary line of `python3 -m pytest tests/test_report_subpackage_integrity.py -v` showing zero failed.
  - Observed evidence:
    ```text
    [('slurm', 10), ('pbs', 11), ('lsf', 12), ('sge', 13), ('local', 20)]
    ============================== 14 passed in 3.70s ==============================
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `--reconcile` lines of `PYTHONPATH=src python3 -m pubrun status --help`, showing the new text that names local PID/cgroup checks and Slurm, PBS, LSF, and SGE scheduler queries (without the inaccurate "batched" qualifier before SGE). The text comes from the `status_parser` argument in `src/pubrun/__main__.py`, changed by E-02.
  - Observed evidence:
    ```text
      --reconcile           Perform out-of-band reconciliation for unfinalized
                            runs (local PID/cgroup checks and Slurm, PBS, LSF, and
                            SGE scheduler queries), writing immutable
                            reconciliation.json sidecars without modifying
                            manifest.json.
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `PASSED` lines of `python3 -m pytest tests/test_reconcile_cli.py -v` pinning the four default-wiring behaviors (re-export identity and `(name, priority)` for all five built-in adapters, default registry order and unregister persistence, pre-registration custom override preservation, and zero `shutil.which` calls with zero warnings and local reconciliation on a local-only run; non-binding pointers: `TestDefaultAdapterWiring::test_reconcile_package_reexports_builtin_adapters`, `test_default_registry_order_unregister_persistence_and_override`, `test_custom_override_registered_before_first_get_default_registry_preserved`, and `test_scheduler_adapters_skip_path_lookup_without_candidates`), re-derived at execution time.
  - Observed evidence:
    ```text
    tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_reconcile_package_reexports_builtin_adapters PASSED [  4%]
    tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_default_registry_order_unregister_persistence_and_override PASSED [  8%]
    tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_custom_override_registered_before_first_get_default_registry_preserved PASSED [ 13%]
    tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_scheduler_adapters_skip_path_lookup_without_candidates PASSED [ 17%]
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the `PASSED` lines of `python3 -m pytest tests/test_reconcile_cli.py -v` pinning all five end-to-end behaviors (PBS memory kill with schema validation and immutable `manifest.json`, LSF array run limit with `6001[2]` query, SGE completed + not-found without warning, missing scheduler binaries keeping runs unresolved with warnings on stderr, and `pubrun clean` refusing a `medium`-confidence remote-locked run; non-binding pointers: the five `TestSchedulerReconcileEndToEnd` tests, zero failed and zero skipped for those tests) and the final summary line of `tests/test_reconcile_cli.py` showing zero failed. Paste the final summary lines of required tests 2 and 4 with zero failed, and the `mypy` output showing `Success: no issues found` for Python 3.10, `linux`, `win32`, and `darwin`. State that CI matrix confirmation is outstanding until the maintainer pushes.
  - Observed evidence:
    ```text
    tests/test_reconcile_cli.py::TestSchedulerReconcileEndToEnd::test_pbs_memory_kill_reconciles_through_cli PASSED [ 82%]
    tests/test_reconcile_cli.py::TestSchedulerReconcileEndToEnd::test_lsf_run_limit_reconciles_through_cli PASSED [ 86%]
    tests/test_reconcile_cli.py::TestSchedulerReconcileEndToEnd::test_sge_completed_and_not_found_through_cli PASSED [ 91%]
    tests/test_reconcile_cli.py::TestSchedulerReconcileEndToEnd::test_missing_scheduler_binaries_keep_runs_unresolved PASSED [ 95%]
    tests/test_reconcile_cli.py::TestSchedulerReconcileEndToEnd::test_clean_refuses_medium_confidence_scheduler_verdict PASSED [100%]
    ============================== 23 passed in 5.35s ==============================

    Required test 2 (all reconciliation, downstream, and subpackage integrity suites):
    ======================= 537 passed, 1 skipped in 10.44s ========================

    Required test 3 (mypy):
    mypy --python-version 3.10: Success: no issues found in 98 source files
    mypy --platform linux: Success: no issues found in 98 source files
    mypy --platform win32: Success: no issues found in 98 source files
    mypy --platform darwin: Success: no issues found in 98 source files

    Required test 4 (full suite via python3 -m pytest tests/ -p randomly -q -n 6 and aw suite --thorough):
    4604 passed, 3 skipped in 137.77s (0:02:17)
    ================= 4604 passed, 3 skipped in 173.02s (0:02:53) ==================
    ```
    Continuous integration (CI) matrix confirmation (3 operating systems by Python 3.8 to 3.14) is outstanding until the maintainer pushes.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** This plan has no open questions.
2. **Scope fence:** Edit only `src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/__init__.py`, `src/pubrun/__main__.py` (the one help string), and `tests/test_reconcile_cli.py`. Do not edit `pbs.py`, `lsf.py`, `sge.py`, or `_scheduler_cli.py`; if one has a defect, stop and report it. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit 6010qd -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize 6010qd --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
