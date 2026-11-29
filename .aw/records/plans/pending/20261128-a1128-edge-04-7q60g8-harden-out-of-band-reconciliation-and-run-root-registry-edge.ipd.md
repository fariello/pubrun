# IPD: Harden out-of-band reconciliation and run-root registry edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/reconcile/engine.py, src/pubrun/reconcile/sidecar.py, src/pubrun/reconcile/slurm.py, src/pubrun/reconcile/local.py, src/pubrun/roots.py, tests/test_reconcile_core.py, tests/test_reconcile_slurm.py, tests/test_roots.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 4
- Highest E allocated: 05
- Author: Antigravity
- Id: 7q60g8

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering out-of-band reconciliation and run-root registry boundaries.

## Goal

Prevent false immutable `reconciliation.json` sidecars on runs that finalized cleanly (with a lingering lock or during an in-band race), harden Slurm `squeue`/`sacct` decoding and aggregation, isolate non-JSON adapter evidence errors, tighten sidecar validation and local PID checks, and make `roots.register_root` symmetric with `remove_root`.

```mermaid
flowchart TD
    CAND[Inspect run_dir] --> FIN1{manifest.json already finalized?}
    FIN1 -->|Yes| SKIP[Skip as skipped_finalized even if .pubrun.lock lingers]
    FIN1 -->|No| ADAPTER[Run adapters in priority order]
    ADAPTER --> TERM{Terminal observation?}
    TERM -->|Yes| FIN2{Re-check manifest.json finalized?}
    FIN2 -->|Yes| SKIP2[Skip without writing reconciliation.json]
    FIN2 -->|No| WRITE[Write immutable reconciliation.json]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item covers one focused change and its matching `V-*` item verifies concrete pasted evidence. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Reconciliation engine and sidecar safety

- [ ] E-01 Close finalized-manifest races and isolate adapter `TypeError` serialization failures in `src/pubrun/reconcile/engine.py`.
  - Depends on: none
  - Expected outcome: `reconcile_runs` skips any run whose `manifest.json` already holds a finalized outcome regardless of a lingering `.pubrun.lock`, re-checks `manifest.json` immediately before calling `write_reconciliation()`, and catches `TypeError` alongside `(ReconciliationWriteError, OSError, ValueError)` per-run so one bad adapter observation never aborts the batch.
  - Execution state: pending

- [ ] E-02 Tighten `load_reconciliation` field validation and `observation.evidence` JSON normalization in `src/pubrun/reconcile/sidecar.py`.
  - Depends on: none
  - Expected outcome: `load_reconciliation` rejects sidecars missing or having non-string/invalid `adapter`, `reason`, `confidence`, or `detail` (matching `build_reconciliation_record`); `build_reconciliation_record` / `write_reconciliation` safely handle non-JSON objects and non-string/mixed-type dict keys in `evidence` without raising uncaught `TypeError`.
  - Execution state: pending

### Task group 2: Slurm, local adapter, and run-root registry boundaries

- [ ] E-03 Harden `SlurmReconciliationAdapter` decoding, `DerivedExitCode` / requeue aggregation, and `squeue` terminal fallback in `src/pubrun/reconcile/slurm.py`.
  - Depends on: none
  - Expected outcome: `_run_slurm_cmd` passes `encoding="utf-8", errors="replace"` so non-UTF-8 or `LC_ALL=C` output never aborts the batch; `_build_sacct_observation` selects the latest allocation row for requeued jobs and consults non-zero `DerivedExitCode` when allocation `ExitCode` is `0:0` (including step-OOM elevation); and `reconcile_batch` falls back to `squeue_terminal_fallbacks` when `_build_sacct_observation` returns `None`.
  - Execution state: pending

- [ ] E-04 Harden missing-start-time PID verification in `src/pubrun/reconcile/local.py` and path expansion/encoding in `src/pubrun/roots.py`.
  - Depends on: none
  - Expected outcome: When `started_at_utc` is missing but `raw_script` is present, `LocalReconciliationAdapter` still verifies script identity (or downgrades confidence when process identity cannot be confirmed); `roots.register_root` expands `~` and `$VAR` symmetrically with `remove_root`, rejects empty/whitespace manual paths, and hashes surrogate-escaped POSIX paths safely in `_marker_filename`.
  - Execution state: pending

### Task group 3: Behavior-based regression tests and validation

- [ ] E-05 Add behavior-based regression tests in `tests/test_reconcile_core.py`, `tests/test_reconcile_slurm.py`, and `tests/test_roots.py`, and run targeted `pytest` and `mypy`.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: Regression tests verify every reconciliation and roots boundary fix and pass alongside existing suites and `mypy`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/reconcile/` is CLI-only, Python 3.8+ standard-library-only, never imported on `import pubrun`, and must never mutate `manifest.json`.
- `src/pubrun/roots.py` is standard-library-only and lock-free.
- `tests/test_reconcile_local.py` explicitly tests that `LocalReconciliationAdapter.can_handle` accepts missing/blank `hostname`; preserve that contract here.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-23 | High | Low (functionality) | QA / Software Engineer | `src/pubrun/reconcile/engine.py` (`reconcile_runs`): skips finalized-manifest check when `.pubrun.lock` lingers and does not re-check `manifest.json` before `write_reconciliation()`, writing an immutable false `crashed` sidecar for cleanly completed runs. |
| EC-24 | High | Low (functionality) | QA Engineer | `src/pubrun/reconcile/slurm.py` (`SlurmReconciliationAdapter._run_slurm_cmd`): passes `text=True` without `encoding="utf-8", errors="replace"`, so any non-UTF-8 byte in `squeue`/`sacct` output raises `UnicodeDecodeError` and drops all Slurm observations for the entire batch. |
| EC-25 | High | Low-Medium (functionality) | QA / Software Engineer | `src/pubrun/reconcile/slurm.py` (`_build_sacct_observation`, `reconcile_batch`): `ExitCode=0:0` shadows non-zero `DerivedExitCode` (e.g. step-OOM `0:9` under `COMPLETED`), requeued jobs read the first/stale allocation row instead of the latest, and `.extern`-only `sacct` rows hit an unconditional `continue` that drops `squeue_terminal_fallbacks`. |
| EC-26 | Medium | Low (functionality) | QA Engineer | `src/pubrun/reconcile/engine.py` (`reconcile_runs`) and `src/pubrun/reconcile/sidecar.py` (`write_reconciliation`): non-JSON-serializable values or mixed-type dict keys in `observation.evidence` raise uncaught `TypeError` that aborts the entire reconciliation batch. |
| EC-27 | Low | Low (functionality) | Security / QA Engineer | `src/pubrun/reconcile/sidecar.py` (`load_reconciliation`): accepts tampered/corrupt sidecars with missing or non-string `adapter`, `reason`, `confidence`, or `detail`. |
| EC-28 | Low | Low (functionality) | QA Engineer | `src/pubrun/reconcile/local.py` (`LocalReconciliationAdapter.reconcile_batch`): skips `is_same_process` entirely when `started_at_utc` is missing, reporting `status="running", confidence="high"` for a recycled PID even when `raw_script` mismatches. |
| EC-29 | Medium | Low (functionality) | QA Engineer | `src/pubrun/roots.py` (`register_root`, `_marker_filename`): omits `_expand_path_str` (breaking symmetry with `remove_root("~/my_runs")`), accepts empty manual paths as CWD, and raises `UnicodeEncodeError` on surrogate-escaped POSIX paths. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/reconcile/engine.py` (`reconcile_runs`):** Inspect `manifest.json` for `_FINALIZED_MANIFEST_OUTCOMES` unconditionally (even when `.pubrun.lock` still exists) and re-check `manifest.json` immediately before `write_reconciliation()`. If the run finalized concurrently, record `action="skipped_finalized"` without writing a sidecar. Include `TypeError` in the per-run exception handler around `build_reconciliation_record`/`write_reconciliation`.
2. **`src/pubrun/reconcile/sidecar.py` (`load_reconciliation`, `build_reconciliation_record`, `write_reconciliation`):** Validate `adapter`, `reason`, `confidence`, and `detail` types/patterns in `load_reconciliation`. Normalize dict keys and unsupported values in `evidence` (or raise `ValueError`) so `json.dumps(..., sort_keys=True)` never throws an unhandled `TypeError`.
3. **`src/pubrun/reconcile/slurm.py` (`_run_slurm_cmd`, `_build_sacct_observation`, `reconcile_batch`):** Pass `encoding="utf-8", errors="replace"` in `_run_slurm_cmd`. Select the latest allocation row (last row with `step_suffix is None`, falling back to last `.batch` row) for requeued jobs. When `auth_exit` is `(0, None, None)` and `derived_exit` has a non-zero exit code or signal, use `derived_exit` so `COMPLETED` + step-OOM (`0:9`) elevates properly. Move `continue` inside `if obs is not None:` so `squeue_terminal_fallbacks` runs whenever `_build_sacct_observation` returns `None`.
4. **`src/pubrun/reconcile/local.py` & `src/pubrun/roots.py`:** In `LocalReconciliationAdapter.reconcile_batch`, when `cand_started is None` and `candidate.raw_script` is present, verify script match via `_is_same_process_fn` (or downgrade confidence to `"medium"`/`"low"` when neither start time nor script can confirm identity). In `roots.register_root`, expand `~`/`$VAR` with `_expand_path_str`, reject blank paths in manual mode, and encode `_path_key(canonical)` with `errors="surrogateescape"` / `"replace"` in `_marker_filename`.
5. **`tests/test_reconcile_core.py`, `tests/test_reconcile_slurm.py`, `tests/test_roots.py`:** Add targeted behavior-based regression tests for all fixes above.

## Deferred / out of scope (with reason)

- **`LocalReconciliationAdapter` refusing blank/missing `hostname` outright (EC-50):** Deferred (`Medium-High` Remediation Risk on `functionality`; tracked in orchestrator `q0ncqb`) because `tests/test_reconcile_local.py` intentionally tests missing-hostname local candidates.

## Scope check

- Over-scope: none.
- Under-scope: none for this subsystem.

## Required tests / validation

Run `python -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py tests/test_roots.py` and `mypy src/pubrun/reconcile/engine.py src/pubrun/reconcile/sidecar.py src/pubrun/reconcile/slurm.py src/pubrun/reconcile/local.py src/pubrun/roots.py`.

## Spec / documentation sync

N/A: changes align implementation with existing reconciliation and run-root contracts in `docs/architecture.md` and `schemas/reconciliation.schema.json`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/reconcile/engine.py` and pasted `pytest` output confirming finalized manifests with lingering `.pubrun.lock` or concurrent in-band finalization are skipped without writing `reconciliation.json`, and `TypeError` in one adapter observation is isolated per-run.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/reconcile/sidecar.py` and pasted `pytest` output confirming `load_reconciliation` rejects missing/non-string required fields and `evidence` with `Path`/mixed keys does not crash serialization.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/reconcile/slurm.py` and pasted `pytest` output confirming non-UTF-8 `squeue`/`sacct` output decodes cleanly, requeued jobs use the latest allocation row, `COMPLETED` + `ExitCode=0:0` + `DerivedExitCode=0:9` with step OOM elevates to `oom_killed`, and `.extern`-only `sacct` falls back to `squeue_terminal_fallbacks`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/reconcile/local.py src/pubrun/roots.py` and pasted `pytest` output confirming local missing-start-time handling and `register_root("~/my_runs")` / `remove_root("~/my_runs")` round-trip plus empty-path rejection and surrogate-escaped hashing.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted `pytest` and `mypy` runner output across all targeted test suites and modules showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan. Do not execute until `Status: approved` is set by a human reviewer. Upon execution, commit only scoped paths via `aw commit`, run all validations, and move this plan to `.aw/records/plans/executed/` as the post-gate lifecycle transition.
