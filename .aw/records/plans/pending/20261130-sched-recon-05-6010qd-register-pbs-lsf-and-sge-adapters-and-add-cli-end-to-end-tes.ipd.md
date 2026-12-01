# IPD: Register PBS, LSF, and SGE adapters and add CLI end-to-end tests

- Date: 2026-11-30
- Kind: child
- Concern: The PBS (`hgfk8u`), LSF (`vz6eqy`), and SGE (`z4ubi0`) adapters do nothing for users until the default adapter registry loads them, and `pubrun status --help` still describes only local and Slurm reconciliation. No test yet drives the new adapters through the real command line.
- Scope: Register the three adapters in `src/pubrun/reconcile/base.py::_ensure_builtin_adapters_registered`, re-export them from `src/pubrun/reconcile/__init__.py`, update the `--reconcile` help text in `src/pubrun/__main__.py`, update the default-order assertions in `tests/test_reconcile_cli.py`, and add command-line end-to-end tests that use fake `qstat`, `bjobs`, and `qacct` executables. Documentation belongs to child `qdem95`.
- Scope-Paths: src/pubrun/reconcile/base.py, src/pubrun/reconcile/__init__.py, src/pubrun/__main__.py, tests/test_reconcile_cli.py
- Item-Dependencies: executed:hgfk8u, executed:vz6eqy, executed:z4ubi0
- Status: to-review
- Work-Kind: feature
- Priority: low
- From-Backlog: fw6yj1
- Set: sched-recon
- Order: 5
- Highest E allocated: 04
- Author: Claude Opus 5.5
- Id: 6010qd

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-12-01 to-review (aw set): status set to to-review
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Make `pubrun status --reconcile` use the PBS, LSF, and SGE adapters by default, in a fixed order, and prove through the real command line that each one writes a correct `reconciliation.json` and that `pubrun clean` still refuses to delete a remote-locked run on a `medium`-confidence verdict.

The default registry runs adapters in `(priority, name)` order. After this plan the order is:

```mermaid
flowchart LR
    S["slurm (10)"] --> P["pbs (11)"] --> L["lsf (12)"] --> G["sge (13)"] --> LO["local (20)"] --> EP["entry-point adapters (by priority)"]
```

Each adapter only takes candidates whose `scheduler.kind` matches its name (or, for `local`, runs on the current host). A run that one adapter leaves unresolved passes to the next. The scheduler adapters run before `local` for the same reason Slurm does: the scheduler knows why a job ended, while the local check only knows that a process is gone.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Registration and re-exports

- [ ] E-01 Register and re-export the three adapters:
  - In `src/pubrun/reconcile/base.py::_ensure_builtin_adapters_registered`, import `PbsReconciliationAdapter` from `pubrun.reconcile.pbs`, `LsfReconciliationAdapter` from `pubrun.reconcile.lsf`, and `SgeReconciliationAdapter` from `pubrun.reconcile.sge` inside the function, next to the existing local imports. Register them in the existing loop, in the order `Slurm, Pbs, Lsf, Sge, Local`. Keep the `if _DEFAULT_REGISTRY.get(adapter.name) is None` guard, so an adapter that a user registered first under the same name is kept. Update the docstring to name all five adapters.
  - In `src/pubrun/reconcile/__init__.py`, import the three classes and add `"LsfReconciliationAdapter"`, `"PbsReconciliationAdapter"`, and `"SgeReconciliationAdapter"` to `__all__` in alphabetical position.
  - Depends on: none
  - Expected outcome: `get_default_registry(include_entry_points=False).list_adapters()` returns `slurm` (10), `pbs` (11), `lsf` (12), `sge` (13), and `local` (20) in that order, and `import pubrun` still does not load `pubrun.reconcile`.
  - Execution state: pending

### Task group 2: Help text

- [ ] E-02 In `src/pubrun/__main__.py`, change the `help=` string of the `status_parser` `--reconcile` argument to: `"Perform out-of-band reconciliation for unfinalized runs (local PID/cgroup checks and batched Slurm, PBS, LSF, and SGE scheduler queries), writing immutable reconciliation.json sidecars without modifying manifest.json."`. Change nothing else in the file.
  - Depends on: none
  - Expected outcome: `pubrun status --help` lists `--reconcile` with the new text.
  - Execution state: pending

### Task group 3: Default-order test updates

- [ ] E-03 In `tests/test_reconcile_cli.py`, class `TestDefaultAdapterWiring`:
  - In `test_reconcile_package_reexports_builtin_adapters`, also assert that the three new names are in `reconcile_pkg.__all__`, that each re-exported class is the class from its module, and that each has the expected `name` and `priority` (`pbs` 11, `lsf` 12, `sge` 13).
  - In `test_default_registry_order_unregister_persistence_and_override`, replace `names[:2] == [("slurm", 10), ("local", 20)]` with `names[:5] == [("slurm", 10), ("pbs", 11), ("lsf", 12), ("sge", 13), ("local", 20)]`.
  - In `test_custom_override_registered_before_first_get_default_registry_preserved`, replace the `[:2]` assertion with `[:5] == [("slurm", 5), ("pbs", 11), ("lsf", 12), ("sge", 13), ("local", 20)]`.
  - Add `test_scheduler_adapters_skip_path_lookup_without_candidates`: in a fresh subprocess, monkeypatch `shutil.which` to raise `AssertionError`, run `reconcile_runs` on one local-only run directory, and assert that the subprocess exits 0. This proves the new adapters never search `PATH` when no run belongs to their scheduler.
  - Depends on: E-01
  - Expected outcome: The three updated tests and the new test pass.
  - Execution state: pending

### Task group 4: Command-line end-to-end tests

- [ ] E-04 Add class `TestSchedulerReconcileEndToEnd` to `tests/test_reconcile_cli.py`. Build runs with the existing `_make_lock_run` helper (with `with_running_manifest=True` and a remote `hostname`), install fake executables with the existing `_install_fake_bin` helper, and run the command line with the existing `_run_cli` and `_clean_cli_env` helpers. Each fake executable appends its arguments to a JSON Lines log and prints fixture output built from research `f13s5j`. Add:
  - `test_pbs_memory_kill_reconciles_through_cli`: one PBS run (`kind` `"pbs"`, `job_id` `"5001.pbs"`) and a fake `qstat` that prints a `Jobs` object with `job_state` `"F"` and `Exit_status` `-27`. Run `pubrun status --reconcile --dir <runs> --json`. Assert exit code 0, a `reconciliation.json` that validates against the schema with `adapter == "pbs"`, `status == "crashed"`, `reason == "oom_killed"`, and `confidence == "medium"`, `reconciliation_summary.reconciled == 1`, a logged `qstat` call containing `-x`, `-f`, `-F`, `json`, and `5001.pbs`, and an unchanged `manifest.json` hash.
  - `test_lsf_run_limit_reconciles_through_cli`: one LSF array run (`job_id` `"6001"`, `array_task_id` `"2"`) and a fake `bjobs` that prints one `RECORDS` entry with `STAT` `"EXIT"` and `EXIT_REASON` `"TERM_RUNLIMIT: job killed after reaching LSF run time limit"`. Assert `adapter == "lsf"`, `reason == "timeout"`, `confidence == "medium"`, and a logged call containing `6001[2]`.
  - `test_sge_completed_and_not_found_through_cli`: two SGE runs (`job_id` `"7001"` and `"7002"`) and a fake `qacct` that prints a `failed 0`, `exit_status 0` record for `7001` and prints `error: job id 7002 not found` to standard error with exit code 1 for `7002`. Assert one sidecar with `adapter == "sge"` and `status == "completed"`, no sidecar for `7002`, `reconciliation_summary.unresolved == 1`, and no warning that mentions `7002`.
  - `test_missing_scheduler_binaries_keep_runs_unresolved`: one run of each kind, with `PATH` set to an empty directory. Assert exit code 0, valid JSON on standard output, `reconciliation_summary.unresolved == 3`, no sidecar, and warnings on standard error that mention `qstat`, `bjobs`, and `qacct`.
  - `test_clean_refuses_medium_confidence_scheduler_verdict`: reuse the PBS fixture to reconcile a remote-locked run, then run `pubrun clean --dir <runs> -s crashed -y`. Assert the run directory still exists and the output reports a skipped remote-host lock. This shows that a `medium` verdict from a new adapter does not bypass `src/pubrun/status.py::_remote_lock_reconciled`.
  - Add no platform skip to these tests. `_install_fake_bin` already builds a Windows launcher, so they run on Linux, macOS, and Windows.
  - Depends on: E-01, E-03
  - Expected outcome: `python3 -m pytest tests/test_reconcile_cli.py -v` passes with zero failures.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/reconcile/base.py::_ensure_builtin_adapters_registered` imports the built-in adapters inside the function, so `import pubrun.reconcile.base` stays light. It registers each adapter only when no adapter with that name exists yet, which lets a user override a built-in adapter.
- `tests/test_reconcile_cli.py::TestDefaultAdapterWiring` asserts the default order as `names[:2] == [("slurm", 10), ("local", 20)]` in two tests. Adding priorities 11 to 13 breaks that assertion, so this plan updates it.
- `tests/test_reconcile_cli.py::TestSlurmReconcileEndToEnd` shows the fake-executable pattern: `_install_fake_bin` writes a Python shim (a native launcher on Windows), `_clean_cli_env(extra_path=...)` puts it first on `PATH`, and each shim logs its arguments to a JSON Lines file.
- `tests/test_reconciliation_downstream_use_cases.py::test_clean_and_delete_skip_medium_confidence_sidecar` already proves that a hand-written `medium` sidecar does not bypass a remote lock. The new `clean` test proves the same for a sidecar the PBS adapter wrote.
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

- User-facing documentation of the new adapters belongs to child `qdem95`.
  - Carrier: qdem95
- Running the tests against real `qstat`, `bjobs`, and `qacct` executables needs a live cluster.
  - Carrier: yxptdx

## Scope check

- Over-scope: none. Each edit is required for registration, help text, or tests.
- Under-scope: none for Order 5. Documentation belongs to `qdem95`.

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_cli.py -v`
2. `python3 -m pytest tests/test_reconcile_core.py tests/test_reconcile_slurm.py tests/test_reconcile_local.py tests/test_reconcile_scheduler_cli.py tests/test_reconcile_pbs.py tests/test_reconcile_lsf.py tests/test_reconcile_sge.py tests/test_reconciliation_downstream_use_cases.py tests/test_report_subpackage_integrity.py -v`
3. `for p in linux win32 darwin; do python3 -m mypy --platform "$p" || exit 1; done` (uses the `[tool.mypy]` `files` list in `pyproject.toml`, which covers `src/pubrun`).
4. `python3 -m pytest tests/ -p randomly -q`, the full suite, with zero failures.
5. Matrix validation: `AGENTS.md` requires the 3-OS by Python 3.8 to 3.14 continuous integration (CI) matrix for import and command-line entry-path changes. The executor does not push. The maintainer confirms the matrix after pushing.

## Spec / documentation sync

N/A for Order 5. No spec governs reconciliation. Child `qdem95` (Order 6) documents the registration order and the help text.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the output of `python3 -c "import pubrun.reconcile as r; print([(a.name, a.priority) for a in r.get_default_registry(include_entry_points=False).list_adapters()])"`, showing the five built-in adapters in the order `slurm`, `pbs`, `lsf`, `sge`, `local`. The output comes from `_ensure_builtin_adapters_registered`, changed by E-01. Paste the final summary line of `python3 -m pytest tests/test_report_subpackage_integrity.py -v` showing zero failed.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `--reconcile` lines of `python3 -m pubrun status --help`, showing the new text that names Slurm, PBS, LSF, and SGE. The text comes from the `status_parser` argument changed by E-02.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `PASSED` lines of `python3 -m pytest tests/test_reconcile_cli.py -v` for the three `TestDefaultAdapterWiring` tests and `test_scheduler_adapters_skip_path_lookup_without_candidates`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the `PASSED` lines for the five `TestSchedulerReconcileEndToEnd` tests and the final summary line of `python3 -m pytest tests/test_reconcile_cli.py -v`. Paste the final summary lines of required tests 2 and 4 with zero failed, and the three-platform `mypy` output showing `Success: no issues found` for `linux`, `win32`, and `darwin`. State that CI matrix confirmation is outstanding until the maintainer pushes.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** This plan has no open questions.
2. **Scope fence:** Edit only `src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/__init__.py`, `src/pubrun/__main__.py` (the one help string), and `tests/test_reconcile_cli.py`. Do not edit `pbs.py`, `lsf.py`, `sge.py`, or `_scheduler_cli.py`; if one has a defect, stop and report it. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit 6010qd -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize 6010qd --actor '<agent/model>' --message '<summary>' --apply`.
