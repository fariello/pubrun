# IPD: Fix out-of-band reconciliation engine, sidecar, and Slurm bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/reconcile/engine.py, src/pubrun/reconcile/slurm.py, src/pubrun/reconcile/sidecar.py, src/pubrun/reconcile/base.py, tests/test_reconcile_core.py, tests/test_reconcile_slurm.py, docs/hpc.md, docs/functional_spec.md
- Item-Dependencies: none
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-bugs
- Order: 4
- Highest E allocated: 07
- Author: Antigravity
- Id: hm25wu
- Approval: 2026-11-30, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-013, PR-014, PR-015
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010, PR-011, PR-012
- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 6 changes.

## Goal

`pubrun status --reconcile` inspects runs that never finalized (their `manifest.json` is not in a terminal state, or only `.pubrun.lock` exists). It asks adapters (the built-in Slurm and local adapters, or a registered custom one) what happened to each run, and writes the answer once to an immutable `reconciliation.json` sidecar file in the run directory. It must never write a sidecar for a run that finalized itself, and one bad run must not stop the rest of the batch.

This plan fixes six defects, each measured at HEAD `ab8363e`:

1. `BUG-25`: a run whose `manifest.json` says `completed` but whose `.pubrun.lock` was left behind gets a permanent `crashed` sidecar. A run that finalizes while the adapters are running gets one too.
2. `BUG-26`: one adapter observation whose `evidence` holds a value JSON cannot encode (for example a `Path`) raises `TypeError` out of `reconcile_runs`, and the whole batch is lost.
3. `BUG-27`: for a `pubrun exec` manifest, the engine takes the script name from `argv[0]` (`/usr/bin/env`) instead of `invocation.executable.basename` (`env`), unlike `src/pubrun/status.py`.
4. `BUG-28`: when `sacct` returns only rows it cannot use (for example only a `.extern` step), the Slurm adapter drops the terminal state that `squeue` already reported, so the run stays unresolved.
5. `BUG-29`: the Slurm adapter passes the user's `SQUEUE_*`, `SACCT_*`, and `SLURM_TIME_FORMAT` variables to `squeue` and `sacct`. These can hide the queried jobs or change the timestamp format the parser needs.
6. `BUG-30`: `load_reconciliation` accepts a sidecar with a missing or malformed `adapter` or `reason`, and `register_adapter` does not take the lock that guards lazy built-in registration, so a concurrent `get_default_registry` can fail with `ValueError`.

```mermaid
flowchart TD
    D["reconcile_runs: inspect run_dir"] --> S{"Valid reconciliation.json? (E-03 adds adapter and reason checks)"}
    S -->|Yes| AR["already_reconciled"]
    S -->|"Present but invalid"| ER["error: refuse to overwrite"]
    S -->|No| M{"Finalized manifest.json? (E-01: checked even with a stale lock)"}
    M -->|Yes| SF["skipped_finalized"]
    M -->|No| AD["Adapters in priority order (E-06: registry lock; E-02: Slurm env and fallback)"]
    AD -->|"Non-terminal observation"| SR["still_running"]
    AD -->|"No observation from any adapter"| UN["unresolved"]
    AD -->|"Terminal observation"| M2{"E-01: finalized manifest.json now?"}
    M2 -->|Yes| SF
    M2 -->|No| WR["Build and write reconciliation.json"]
    WR -->|Written| RC["reconciled"]
    WR -->|"TypeError, OSError, ValueError, write error (E-01)"| ER
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Test rule for every E-item: build each run directory under `tmp_path` with the `_write_json` helper of the test file. Use the `_StubAdapter` helper (`tests/test_reconcile_core.py`) or a `fake_runner` (`tests/test_reconcile_slurm.py`); no test may call a real `squeue` or `sacct`. Each test below states the value HEAD produces, so it must fail before the fix.

### Task group 1: Engine finalized-manifest skip, write-time re-check, `TypeError` isolation, and `exec` script extraction

- [ ] E-01 Fix `reconcile_runs` and `_extract_raw_script` in `src/pubrun/reconcile/engine.py` (`BUG-25`, `BUG-26`, `BUG-27`), with tests in `tests/test_reconcile_core.py` class `TestReconciliationEngineAndRegistry`.
  - Depends on: none
  - Change 1 (`BUG-25`, stale lock): in the per-directory loop (lines 442 to 454), remove the `if not has_any_lock:` condition so the finalized check always runs: read `manifest.json` with `_read_json_dict_readonly`, take `_extract_manifest_outcome`, and when it is in `_FINALIZED_MANIFEST_OUTCOMES` record `action="skipped_finalized"` and `continue`. Delete the now-unused `lock_path` and `has_any_lock` locals. This matches `src/pubrun/status.py` (lines 648 to 690 and 1268 to 1283), which trusts a finalized manifest over a leftover lock.
  - Change 2 (`BUG-25`, in-band finalization during adapter work): in the terminal-observation branch, immediately before `build_reconciliation_record` and `write_reconciliation` (lines 538 to 542), read `cand.run_dir / _MANIFEST_FILENAME` again the same way. If the outcome is finalized, record `action="skipped_finalized"` with `run_id=_extract_run_id(None, manifest_data) or cand.run_id` and `status=<outcome>`, and write no sidecar. `key` is already in `resolved_keys` at that point, so the run is not passed to a lower-priority adapter.
  - Change 3 (`BUG-26`): add `TypeError` to the `except (ReconciliationWriteError, OSError, ValueError)` clause (line 569), so the run gets `action="error"` with the existing "Failed to write" message and the loop continues. `json.dumps` in `write_reconciliation` raises before any temporary file exists, so nothing is left behind. Do not add evidence normalization here (see Deferred).
  - Change 4 (`BUG-27`): in `_extract_raw_script` (lines 249 to 270), after the `invocation.script.basename` step and before `argv[0]`, return `_as_optional_str(inv["executable"].get("basename"))` when `invocation.executable` is a dict and that value is not `None`. The lock `script` stays first. The order then matches `src/pubrun/status.py` lines 819 to 827.
  - Tests to add:
    - Stale lock: a directory with `.pubrun.lock` `{"run_id": "st1", "pid": 4242}` and `manifest.json` `{"run": {"run_id": "st1"}, "status": {"outcome": "completed"}}`, and a `_StubAdapter` that returns a terminal `crashed` observation. Expect outcome `action == "skipped_finalized"`, `status == "completed"`, `summary.skipped_finalized == 1`, `adapter.batch_calls == []`, and no `reconciliation.json`. HEAD writes the sidecar.
    - Finalization during adapter work: a lock and a `running` manifest; the stub's `batch_fn` overwrites `manifest.json` with outcome `completed` and then returns a terminal `crashed` observation. Expect `action == "skipped_finalized"`, `summary.reconciled == 0`, no `reconciliation.json`, and `manifest.json` bytes equal to what `batch_fn` wrote. HEAD writes the sidecar.
    - `TypeError` isolation: three lock-only directories `a`, `bad`, `c` passed in that order; the stub returns `evidence={"p": Path("x")}` for `bad`, `evidence={1: "a", "b": 2}` for `c`, and `{}` for `a`. Expect `a` reconciled with a valid sidecar, `bad` and `c` with `action == "error"` and "Failed to write" in `detail`, `summary.errors == 2`, `summary.warnings` naming both directories, and `sorted(p.name for p in bad.iterdir()) == [".pubrun.lock"]`. HEAD raises `TypeError` from `reconcile_runs`.
    - `exec` script name: `candidate_from_run_dir` on a directory whose `manifest.json` has `invocation` `{"argv": ["/usr/bin/env", "python3", "x.py"], "script": {}, "executable": {"basename": "env"}}` returns `raw_script == "env"` (HEAD: `"/usr/bin/env"`). With a lock carrying `"script": "train.py"` it returns `"train.py"`. With `"executable": {"basename": "  "}` it returns `"/usr/bin/env"`.
  - Expected outcome: every test above passes, and the existing engine tests (including `test_already_reconciled_finalized_and_empty_dirs_make_zero_adapter_calls` and `test_engine_handles_concurrent_file_exists_race_valid_and_invalid`) still pass.
  - Execution state: pending

### Task group 2: Slurm adapter `squeue` fallback and environment hygiene

- [ ] E-02 Fix the `squeue` fallback in `SlurmReconciliationAdapter.reconcile_batch` and the environment built by `_run_slurm_cmd` in `src/pubrun/reconcile/slurm.py` (`BUG-28`, `BUG-29`), with tests in `tests/test_reconcile_slurm.py`.
  - Depends on: none
  - Change 1 (`BUG-28`): in the observation loop (lines 968 to 972), move `continue` inside `if obs is not None:`. When `_build_sacct_observation` returns `None` (no allocation row and no `batch` row), control then reaches the `squeue_terminal_fallbacks` lookup, as the comment above the loop already says.
  - Change 2 (`BUG-29`): in `_run_slurm_cmd` (line 729), build the environment as every `os.environ` entry whose key does not start with `SQUEUE_` or `SACCT_`, then set `TZ=UTC`, `LC_ALL=C`, and `SLURM_TIME_FORMAT=%Y-%m-%dT%H:%M:%S`. Dropping by prefix removes every documented filter variable (for example `SQUEUE_STATES`, `SQUEUE_USERS`, `SQUEUE_PARTITION`, `SQUEUE_ACCOUNT`, `SQUEUE_QOS`, `SQUEUE_NAMES`, `SQUEUE_ALL`, `SQUEUE_FEDERATION`, `SACCT_FEDERATION`, `SACCT_LOCAL`) and the format variables, which the explicit `--format` options already override. Keep `SLURM_CONF` and `SLURM_CLUSTERS`, which select the cluster to query. `SACCT_START` and `SACCT_END` are not Slurm variables, so do not name them.
  - Tests to add:
    - `.extern`-only fallback (class `TestSlurmBatchingAndTwoPhaseFlow`, beside `test_squeue_terminal_fallback_when_sacct_unavailable`): candidate job `40001`; `squeue` returns `40001|CANCELLED by 1000|None|2026-11-28T11:00:00`; `sacct` returns only `_sacct_line("40001.extern", "40001.extern", "COMPLETED")`. Expect one terminal observation with `status == "interrupted"`, `reason == "cancelled"`, `confidence == "medium"`, and `evidence["query_source"] == "squeue"`. HEAD returns no observation.
    - `.extern`-only with no `squeue` row: `squeue` returns no row and `sacct` returns only the `.extern` row. Expect no observation for the candidate and no warning.
    - Environment (class `TestSlurmTimestampsEnvAndFailures`): with `monkeypatch.setenv` for `SQUEUE_STATES=RUNNING`, `SQUEUE_USERS=bob`, `SACCT_FEDERATION=1`, `SACCT_FORMAT=JobID`, `SLURM_TIME_FORMAT=relative`, and `SLURM_CONF=/etc/slurm/test.conf`, a `fake_runner` that records `kwargs["env"]` for both the `squeue` and the `sacct` call. Expect, in both, no key starting with `SQUEUE_` or `SACCT_`, `SLURM_TIME_FORMAT == "%Y-%m-%dT%H:%M:%S"`, `TZ == "UTC"`, `LC_ALL == "C"`, and `SLURM_CONF == "/etc/slurm/test.conf"`. HEAD passes all six variables through unchanged.
  - Expected outcome: every test above passes, and the existing tests that assert `kwargs["env"]` (for example the batching test at lines 386 to 409) still pass.
  - Execution state: pending

### Task group 3: Sidecar load validation

- [ ] E-03 Validate `adapter` and `reason` in `load_reconciliation` in `src/pubrun/reconcile/sidecar.py` (`BUG-30`, part 1), with tests in `tests/test_reconcile_core.py`.
  - Depends on: none
  - Change 1: after the `reconciled_at_utc` check (line 249), return `None` unless `data.get("adapter")` is a `str` matching `_ADAPTER_NAME_RE` and `data.get("reason")` is a `str` matching `_REASON_TOKEN_RE`. Both regexes are already imported (lines 26 and 27) and are the schema patterns that `build_reconciliation_record` enforces, so every sidecar pubrun writes still loads.
  - Tests to add:
    - In class `TestSidecarWriteOnceAndSymlinks`: start from a record built by `build_reconciliation_record`, write variants with `adapter` removed, `adapter` set to `5`, `""`, and `"Bad Name"`, and `reason` removed or set to `"OOM-Killed"`. `load_reconciliation` returns `None` for each, and the unmodified record still loads. HEAD loads every variant.
    - In class `TestReconciliationEngineAndRegistry`: a lock-only directory whose sidecar lacks `adapter`. `reconcile_runs` records `action == "error"` with "malformed or invalid" in `detail`, the sidecar bytes are unchanged, and the stub adapter is never called. HEAD records `already_reconciled`.
  - Expected outcome: every test above passes, and `test_load_reconciliation_rejects_invalid_payloads_safely` and `test_write_once_immutability_and_load_roundtrip` still pass.
  - Execution state: pending

### Task group 4: Reconcile CLI and local adapter integration check

- [ ] E-04 Run the local-adapter and CLI reconciliation suites after the engine, sidecar, registry, and Slurm changes.
  - Depends on: E-01, E-02, E-03, E-06
  - Command: `python -m pytest tests/test_reconcile_local.py tests/test_reconcile_cli.py -v --no-cov -p randomly`.
  - Expected outcome: exit code `0` with zero failures. These files are not edited; if a test fails because it pinned the old behavior, record the test name and observed behavior in V-04 and report it (see the execution contract).
  - Execution state: pending

### Task group 5: Subsystem validation

- [ ] E-05 Run the four reconciliation test files and three-platform `mypy`.
  - Depends on: E-01, E-02, E-03, E-04, E-06
  - Commands: `python -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py --no-cov -p randomly`, then `mypy`, `mypy --platform win32`, and `mypy --platform darwin` (matching the CI `typecheck` job in `CONTRIBUTING.md` lines 43 to 49, checking `src/pubrun` via `[tool.mypy]` in `pyproject.toml`).
  - Expected outcome: all four commands exit `0` with zero test failures and zero `mypy` errors.
  - Execution state: pending

### Task group 6: Default registry lock

- [ ] E-06 Take `_DEFAULT_REGISTRY_LOCK` in `register_adapter` in `src/pubrun/reconcile/base.py` (`BUG-30`, part 2), with a test in `tests/test_reconcile_core.py`.
  - Depends on: none
  - Change 1: wrap the body of `register_adapter` (lines 215 to 219) in `with _DEFAULT_REGISTRY_LOCK:`. The lock is a `threading.RLock` (line 198), so a call made while the same thread holds it (for example from an entry-point loader) cannot deadlock. The race it closes: `_ensure_builtin_adapters_registered` (lines 201 to 212) checks `_DEFAULT_REGISTRY.get(name) is None` and then calls `register(..., replace=False)`; a `register_adapter` call from another thread between those two steps makes that `register` raise `ValueError`.
  - Test to add, named `test_register_adapter_holds_default_registry_lock` (class `TestHostPathImportIsolation`, run in a fresh `sys.executable -c` subprocess built like `test_bare_import_pubrun_never_imports_pubrun_reconcile`, because the default registry is process-global): the child script replaces the instance attribute `pubrun.reconcile.base._DEFAULT_REGISTRY.get` with a wrapper that, on its first call for `"slurm"`, first computes the real result (`None`), then starts a thread calling `register_adapter(custom_slurm, replace=True)` (recording any exception raised in the thread), joins it with a 0.5 second timeout, and returns that saved result. After `get_default_registry(include_entry_points=False)` returns, the script joins the thread with a 5 second timeout, asserts `not thread.is_alive()` and that the thread recorded no exception, and prints `OK` when no `ValueError` was raised and `get("slurm") is custom_slurm`. The test asserts exit code `0` and `OK` in stdout. HEAD: the thread registers first and `get_default_registry` raises `ValueError`.
  - Expected outcome: the test passes, and `tests/test_reconcile_cli.py` registry tests (including `test_custom_override_registered_before_first_get_default_registry_preserved`) still pass in E-04.
  - Execution state: pending

### Task group 7: Documentation sync

- [ ] E-07 Update the Slurm adapter descriptions in `docs/hpc.md` (line 220) and `docs/functional_spec.md` (line 594).
  - Depends on: E-02
  - Change 1: where each file says the queries run under `TZ=UTC` and `LC_ALL=C`, add that `SLURM_TIME_FORMAT` is pinned to ISO 8601 and that inherited `SQUEUE_*` and `SACCT_*` variables are removed, so a user's shell settings cannot hide jobs or change timestamps.
  - Change 2: where each file says terminal `squeue` states are the fallback when `sacct` is unavailable (or returns no row), extend it to also cover a `sacct` result with no usable allocation or `batch` row (for example only `.extern`).
  - Write no em or en dashes; these are user-facing docs.
  - Expected outcome: both paragraphs describe the code after E-02.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pubrun.reconcile` uses only the standard library and must never import `pubrun.core` or start auto-start hooks (`tests/test_reconcile_core.py` `test_bare_import_pubrun_never_imports_pubrun_reconcile`).
- `reconciliation.json` is written once and never changed, and reconciliation never changes `manifest.json`. Every new engine test checks that no sidecar appears where none is expected.
- `src/pubrun/status.py` `_load_reconciliation_sidecar` (line 409) accepts any non-empty `adapter` and `reason` string. After E-03 the engine's `load_reconciliation` is stricter. Every sidecar pubrun writes satisfies both, so only a hand-edited sidecar is affected; `status.py` is not changed here.
- `pyproject.toml` sets `addopts = "-p no:randomly"`, and CI adds `-p randomly`, so the plan's commands pass `-p randomly` and new tests must not depend on order.
- `AGENTS.md` forbids tests that read production source. Every test above calls the code and asserts on outcomes, files, environment passed to the runner, or exit codes.
- Duplicate work: pending plan `7q60g8` (Set `a1128-edge`, Order 4) proposes the same fixes as `BUG-25` (its `EC-23`), `BUG-26` (`EC-26`), and `BUG-30` part 1 (`EC-27`), and also edits the `squeue` fallback in `reconcile_batch`. If one of these fixes is already present when this plan runs, confirm it with this plan's tests, add only the missing tests, and record that in the V-item. The runner handles file overlap.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-25 | High | Low (Functionality) | Data Integrity | `src/pubrun/reconcile/engine.py` (`reconcile_runs`): gates the finalized-manifest skip on `if not has_any_lock:` and does not re-check `manifest.json` before `write_reconciliation`, writing an immutable `crashed` sidecar onto a completed run when `.pubrun.lock` is stale or finalization finished during adapter execution. Reproduced at HEAD. |
| BUG-26 | High | Low (Functionality) | QA Engineer | `src/pubrun/reconcile/engine.py` (`reconcile_runs`): `except (ReconciliationWriteError, OSError, ValueError)` omits `TypeError`, so one `evidence` value JSON cannot encode (a `Path`, or a dict with mixed `int` and `str` keys under `sort_keys=True`) aborts the entire batch. Reproduced at HEAD. |
| BUG-27 | High | Low (Functionality) | Software Engineer | `src/pubrun/reconcile/engine.py` (`_extract_raw_script`): checks `invocation.script.basename` and falls back straight to `argv[0]`, omitting `invocation.executable.basename` used by `pubrun exec` manifests. Reproduced at HEAD. |
| BUG-28 | High | Low (Functionality) | QA Engineer | `src/pubrun/reconcile/slurm.py` (`SlurmReconciliationAdapter.reconcile_batch`): `continue` is placed outside `if obs is not None:`, skipping `squeue_terminal_fallbacks` when `sacct` returns an unusable group (for example a `.extern`-only row). Reproduced at HEAD. |
| BUG-29 | High | Low (Functionality) | Software Engineer | `src/pubrun/reconcile/slurm.py` (`SlurmReconciliationAdapter._run_slurm_cmd`): inherits `SLURM_TIME_FORMAT` and `SQUEUE_*`/`SACCT_*` filter variables, breaking ISO 8601 timestamp parsing and silently filtering queried jobs. |
| BUG-30 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/reconcile/sidecar.py` (`load_reconciliation`) and `src/pubrun/reconcile/base.py` (`register_adapter`, `_ensure_builtin_adapters_registered`): `load_reconciliation` omits the `adapter`/`reason` checks the schema enforces; `register_adapter` does not hold `_DEFAULT_REGISTRY_LOCK`, racing lazy default registration. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/reconcile/engine.py` (E-01, Remediation Risk: Low, Functionality):** Check for a finalized `manifest.json` whether or not `.pubrun.lock` exists, and again immediately before writing the sidecar, recording `skipped_finalized` in both cases. Catch `TypeError` with the other write errors. In `_extract_raw_script`, use `invocation.executable.basename` after `script.basename` and before `argv[0]`.
2. **`src/pubrun/reconcile/slurm.py` (E-02, Remediation Risk: Low, Functionality):** Move `continue` inside `if obs is not None:` so an unusable `sacct` group falls through to the `squeue` terminal fallback. In `_run_slurm_cmd`, drop every inherited `SQUEUE_*` and `SACCT_*` variable and pin `SLURM_TIME_FORMAT=%Y-%m-%dT%H:%M:%S` beside `TZ=UTC` and `LC_ALL=C`.
3. **`src/pubrun/reconcile/sidecar.py` (E-03, Remediation Risk: Low, Functionality):** In `load_reconciliation`, require `adapter` to match `_ADAPTER_NAME_RE` and `reason` to match `_REASON_TOKEN_RE`, the schema patterns.
4. **`src/pubrun/reconcile/base.py` (E-06, Remediation Risk: Low, Functionality):** Hold `_DEFAULT_REGISTRY_LOCK` in `register_adapter`.
5. **`docs/hpc.md` and `docs/functional_spec.md` (E-07, Remediation Risk: Low, Documentation):** Describe the pinned Slurm environment and the widened `squeue` fallback.

## Deferred / out of scope (with reason)

- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.
- Converting `evidence` values JSON cannot encode (instead of recording an error) belongs to `7q60g8` E-02 (`EC-26`). This plan only stops one bad record from aborting the batch.
  - Carrier: 7q60g8
- Making `src/pubrun/status.py` `_load_reconciliation_sidecar` apply the same `adapter` and `reason` patterns is not needed for correctness, since pubrun only writes conforming sidecars.
  - Carrier-Declined: `status.py` already shows such a sidecar safely (`test_ansi_stripping_and_zero_dim_in_verbose_and_inspect`), and pubrun never writes a non-conforming one.

## Scope check

- Over-scope: none. The two docs files are edited because E-02 changes behavior they describe.
- Under-scope: none. `tests/test_reconcile_local.py` and `tests/test_reconcile_cli.py` exercise the changed modules, so E-04 runs them; they are not edited. The E-06 test lives in `tests/test_reconcile_core.py` because it runs in its own subprocess.

## Required tests / validation

- `tests/test_reconcile_core.py`: the E-01 tests (stale lock, finalization during adapter work, `TypeError` isolation, `exec` script name), the E-03 tests (sidecar variants, engine refusal), and the E-06 subprocess registry test.
- `tests/test_reconcile_slurm.py`: the E-02 tests (`.extern`-only fallback with and without a `squeue` row, and the environment test).
- E-04: `python -m pytest tests/test_reconcile_local.py tests/test_reconcile_cli.py -v --no-cov -p randomly`.
- E-05: `python -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py --no-cov -p randomly`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
- The CI matrix covers Windows and macOS; the environment test uses `monkeypatch.setenv` and the registry test uses `sys.executable`, so both run there.

## Spec / documentation sync

- `docs/hpc.md` line 220 and `docs/functional_spec.md` line 594 describe the Slurm query environment as `TZ=UTC` and `LC_ALL=C` and the `squeue` fallback as covering only an unavailable `sacct`. E-07 updates both to match E-02.
- No spec (`.spec.md`), schema, CLI option, or output format changes. `schemas/reconciliation.schema.json` already requires the `adapter` and `reason` patterns that E-03 enforces on load.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the `git diff src/pubrun/reconcile/engine.py` hunks for the finalized check, the write-time re-check, the `except` clause, and `_extract_raw_script`. Paste `python -m pytest tests/test_reconcile_core.py -v --no-cov -p randomly` output with exit code `0`, showing each new test passing by name: stale lock, finalization during adapter work, `TypeError` isolation, and `exec` script name.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the `git diff src/pubrun/reconcile/slurm.py` hunks for the moved `continue` and `_run_slurm_cmd`. Paste `python -m pytest tests/test_reconcile_slurm.py -v --no-cov -p randomly` output with exit code `0`, showing the two `.extern`-only tests and the environment test passing by name.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the `git diff src/pubrun/reconcile/sidecar.py` hunk. Paste `python -m pytest tests/test_reconcile_core.py -v --no-cov -p randomly` output with exit code `0`, showing the sidecar-variant test and the engine-refusal test passing by name.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `python -m pytest tests/test_reconcile_local.py tests/test_reconcile_cli.py -v --no-cov -p randomly` output with exit code `0` and zero failures, or the name and observed behavior of each failing test.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the summary line of `python -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py --no-cov -p randomly` with exit code `0`, and the full output of `mypy`, `mypy --platform win32`, and `mypy --platform darwin`, each exiting `0` and ending in `Success: no issues found`.
  - Observed evidence:
  - Result: pending

- [ ] V-06 validates E-06
  - Required evidence: Paste the `git diff src/pubrun/reconcile/base.py` hunk. Paste `python -m pytest tests/test_reconcile_core.py -v --no-cov -p randomly -k registry` output with exit code `0`, showing the new subprocess registry test passing by name.
  - Observed evidence:
  - Result: pending

- [ ] V-07 validates E-07
  - Required evidence: Paste the `git diff docs/hpc.md docs/functional_spec.md` hunks showing the pinned environment and the widened fallback in both files, and state that the added lines contain no em or en dash.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: 7 E-items exceed the 5-item guidance (`IPD-Z603` advisory); Scope-Paths is at the 8-path guidance. Five E-items each edit one file, and two (E-04, E-05) only run checks. The plan has one subject: the six reconciliation defects that orchestrator `u658v4` assigns to this plan as one row (Order 04), all on the path from `reconcile_runs` to the sidecar. Splitting would add Set members and change the orchestrator's child table, which this plan cannot do. An engine-and-sidecar plan (E-01, E-03, E-06) and a Slurm plan (E-02, E-07) remain a valid split if the human prefers it.

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans. Read the `7q60g8` duplicate-work note under Project conventions before editing.
2. **Scope fence:** Declared scope is the eight paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit hm25wu -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize hm25wu`.
