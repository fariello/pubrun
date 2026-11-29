# IPD: Fix out-of-band reconciliation engine, sidecar, and Slurm bugs

- Date: 2026-11-28
- Kind: child
- Concern: bugs
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/reconcile/engine.py, src/pubrun/reconcile/slurm.py, src/pubrun/reconcile/sidecar.py, src/pubrun/reconcile/base.py, tests/test_reconcile_core.py, tests/test_reconcile_slurm.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1128-bugs
- Order: 4
- Highest E allocated: 05
- Author: Antigravity
- Id: hm25wu

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess bugs (Antigravity): assessed; proposed 6 changes.

## Goal

Fix six verified correctness defects in out-of-band reconciliation (`BUG-25` through `BUG-30`), preventing bogus `crashed` sidecars on completed runs with stale locks or in-band completion races, isolating adapter serialization errors, fixing `pubrun exec` basename extraction, preserving Slurm `squeue` fallbacks and env hygiene, and tightening sidecar and registry validation.

```mermaid
flowchart TD
    D["Inspect run_dir"] --> S{"Valid reconciliation.json?"}
    S -->|Yes| AR["already_reconciled"]
    S -->|No| M{"Finalized manifest.json? (ignore stale lock)"}
    M -->|Yes| SF["skipped_finalized"]
    M -->|No| AD["Run adapters in priority order"]
    AD -->|Terminal obs| M2{"Re-check finalized manifest.json?"}
    M2 -->|Yes| SF
    M2 -->|No| WR["Write reconciliation.json (catch TypeError)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Engine finalized-manifest skip, TOCTOU guard, `TypeError` isolation, and `exec` script extraction

- [ ] E-01 Fix `reconcile_runs` and `_extract_raw_script` in `src/pubrun/reconcile/engine.py` (`BUG-25`, `BUG-26`, `BUG-27`), and add regression tests in `tests/test_reconcile_core.py`.
  - Depends on: none
  - Expected outcome: Finalized `manifest.json` skips reconciliation even when a stale `.pubrun.lock` remains; a second finalized-manifest check runs right before `write_reconciliation`; `TypeError` during sidecar serialization records `action="error"` without aborting the batch; and `_extract_raw_script` reads `invocation.executable.basename` before `argv[0]`.
  - Execution state: pending

### Task group 2: Slurm adapter `squeue` fallback and environment hygiene

- [ ] E-02 Fix `SlurmReconciliationAdapter.reconcile_batch` fallback control flow and `_run_slurm_cmd` environment sanitization in `src/pubrun/reconcile/slurm.py` (`BUG-28`, `BUG-29`), and add regression tests in `tests/test_reconcile_slurm.py`.
  - Depends on: none
  - Expected outcome: When `_build_sacct_observation` returns `None`, `reconcile_batch` falls through to `squeue_terminal_fallbacks`; and `_run_slurm_cmd` pins `SLURM_TIME_FORMAT="%Y-%m-%dT%H:%M:%S"` and strips `SQUEUE_STATES`, `SQUEUE_USERS`, `SQUEUE_PARTITION`, `SQUEUE_ACCOUNT`, `SQUEUE_QOS`, `SACCT_START`, and `SACCT_END`.
  - Execution state: pending

### Task group 3: Sidecar validation parity and registry concurrency lock

- [ ] E-03 Validate required `adapter` and `reason` tokens in `load_reconciliation` (`src/pubrun/reconcile/sidecar.py`) and acquire `_DEFAULT_REGISTRY_LOCK` in `register_adapter` (`src/pubrun/reconcile/base.py`) (`BUG-30`), with regression tests in `tests/test_reconcile_core.py`.
  - Depends on: none
  - Expected outcome: `load_reconciliation` rejects sidecars missing valid `adapter` or `reason` strings (matching `schemas/reconciliation.schema.json` and `status.py`), and concurrent `register_adapter()` + `get_default_registry()` calls never race into `ValueError`.
  - Execution state: pending

### Task group 4: Reconcile CLI and local adapter integration check

- [ ] E-04 Verify `reconcile_runs` interaction with `LocalReconciliationAdapter` and `pubrun reconcile` CLI tests after the engine/sidecar/Slurm changes.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: Existing local, Slurm, core, and CLI reconciliation suites pass alongside all new regression tests.
  - Execution state: pending

### Task group 5: Subsystem validation

- [ ] E-05 Run targeted `pytest` and `mypy` validation on all modified reconciliation files.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py` and `mypy` pass with zero errors.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pubrun.reconcile` is stdlib-only and must never import `pubrun.core` or trigger auto-start hooks.
- `reconciliation.json` is write-once and immutable, and reconciliation must never mutate `manifest.json`.

## Findings

| ID | Severity | Remediation Risk (Axis) | Persona | Symbol & Summary |
|---|---|---|---|---|
| BUG-25 | High | Low (Functionality) | Data Integrity | `src/pubrun/reconcile/engine.py` (`reconcile_runs`): gates finalized-manifest skip on `if not has_any_lock:` and does not re-check `manifest.json` before `write_reconciliation`, writing an immutable `crashed` sidecar onto a completed run when `.pubrun.lock` is stale or finalization finished during adapter execution. |
| BUG-26 | High | Low (Functionality) | QA Engineer | `src/pubrun/reconcile/engine.py` (`reconcile_runs`): `except (ReconciliationWriteError, OSError, ValueError)` omits `TypeError`, so one non-JSON-serializable `evidence` value (e.g. `Path`) aborts the entire batch. |
| BUG-27 | High | Low (Functionality) | Software Engineer | `src/pubrun/reconcile/engine.py` (`_extract_raw_script`): checks `invocation.script.basename` and falls back straight to `argv[0]`, omitting `invocation.executable.basename` used by `pubrun exec` manifests. |
| BUG-28 | High | Low (Functionality) | QA Engineer | `src/pubrun/reconcile/slurm.py` (`SlurmReconciliationAdapter.reconcile_batch`): `continue` is placed outside `if obs is not None:`, skipping `squeue_terminal_fallbacks` when `sacct` returns an unusable group (e.g. `.extern`-only row). |
| BUG-29 | High | Low (Functionality) | Software Engineer | `src/pubrun/reconcile/slurm.py` (`SlurmReconciliationAdapter._run_slurm_cmd`): inherits `SLURM_TIME_FORMAT` and `SQUEUE_*`/`SACCT_*` filter env vars, breaking ISO-8601 timestamp parsing and silently filtering queried jobs. |
| BUG-30 | Medium | Low (Functionality) | Data Integrity | `src/pubrun/reconcile/sidecar.py` (`load_reconciliation`) & `src/pubrun/reconcile/base.py` (`register_adapter`, `_ensure_builtin_adapters_registered`): `load_reconciliation` omits `adapter`/`reason` checks enforced by schema and `status.py`; `register_adapter` does not hold `_DEFAULT_REGISTRY_LOCK`, racing lazy default registration. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/reconcile/engine.py` (Remediation Risk: Low — Functionality):** Check finalized `manifest.json` unconditionally (regardless of `.pubrun.lock` presence) and re-check immediately before calling `write_reconciliation(cand.run_dir, record)` (converting to `skipped_finalized` if finalized in-band). Catch `TypeError` alongside `(ReconciliationWriteError, OSError, ValueError)` when building/writing sidecars. In `_extract_raw_script`, inspect `inv.get("executable", {}).get("basename")` after `script.basename` and before `argv[0]`.
2. **`src/pubrun/reconcile/slurm.py` (Remediation Risk: Low — Functionality):** Indent `continue` inside `if obs is not None:` so `None` from `_build_sacct_observation` falls through to `squeue_terminal_fallbacks`. In `_run_slurm_cmd`, set `env["SLURM_TIME_FORMAT"] = "%Y-%m-%dT%H:%M:%S"` and strip `SQUEUE_STATES`, `SQUEUE_USERS`, `SQUEUE_PARTITION`, `SQUEUE_ACCOUNT`, `SQUEUE_QOS`, `SACCT_START`, and `SACCT_END`.
3. **`src/pubrun/reconcile/sidecar.py` & `src/pubrun/reconcile/base.py` (Remediation Risk: Low — Functionality):** Validate non-empty pattern-matched `adapter` and `reason` strings in `load_reconciliation`. Acquire `_DEFAULT_REGISTRY_LOCK` in `register_adapter()`.

## Deferred / out of scope (with reason)

None in this child IPD.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Add regression tests in `tests/test_reconcile_core.py` for stale `.pubrun.lock` + completed `manifest.json`, in-band finalization during `reconcile_batch`, non-JSON-serializable `evidence` `Path` error isolation, `pubrun exec` manifest `executable.basename` extraction, missing `adapter`/`reason` in `load_reconciliation`, and concurrent `register_adapter` + `get_default_registry`.
- Add regression tests in `tests/test_reconcile_slurm.py` for `.extern`-only `sacct` falling back to `squeue` terminal state and stripping/pinning `SLURM_TIME_FORMAT` / `SQUEUE_STATES`.
- Run `python -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py` and `mypy`.

## Spec / documentation sync

N/A — aligns implementation with existing `schemas/reconciliation.schema.json` and reconciliation contracts.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `python -m pytest tests/test_reconcile_core.py -v` output showing passing tests for stale lock + finalized manifest, TOCTOU in-band finalization, `Path` evidence `TypeError` isolation, and `exec` `executable.basename`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `python -m pytest tests/test_reconcile_slurm.py -v` output showing passing tests for `squeue` fallback after `.extern`-only `sacct` and Slurm env sanitization.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `python -m pytest tests/test_reconcile_core.py -v` output showing passing tests for `load_reconciliation` rejecting missing `adapter`/`reason` and concurrent `register_adapter` safety.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `python -m pytest tests/test_reconcile_local.py tests/test_reconcile_cli.py -v` output showing zero failures.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste full output of `python -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py` and `mypy` showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`) is required before executing this plan. Commit only changed paths through `aw commit <plan> -- <paths>`, paste real runner output for every `V-*` item, and transition the plan to `.aw/records/plans/executed/` only after every `E-*` is `performed` and every `V-*` is `pass`.
