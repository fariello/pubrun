# IPD: Propagate reconciliation sidecars to inspect, show, clean, and ui

- Date: 2026-11-28
- Kind: child
- Concern: use-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/report/crash_diag.py, src/pubrun/report/diagnostics.py, src/pubrun/status.py, src/pubrun/tui/widgets/details.py, docs/hpc.md, tests/test_reconciliation_downstream_use_cases.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: bug
- Priority: high
- Set: a1128-usecase
- Order: 1
- Highest E allocated: 05
- Author: Antigravity
- Id: ll3flk

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 draft (Antigravity): created.
- 2026-11-28 /assess use-cases (Antigravity): assessed; proposed 5 changes closing UC-01.

## Goal

Make out-of-band reconciled HPC runs (`reconciliation.json`) work end-to-end across all post-hoc `pubrun` consumers (`pubrun inspect`, `pubrun show`, `pubrun clean`, and `pubrun ui`) without violating the write-once immutability of startup `manifest.json` or `.pubrun.lock`.

```mermaid
flowchart TD
    R["pubrun status --reconcile<br/>writes immutable reconciliation.json"]
    L["reconcile.sidecar.read_reconciliation_sidecar()"]
    R --> L
    L --> I["pubrun inspect<br/>crash_diag.diagnose_run()<br/>applicable=True + observed OOM/timeout/cancel"]
    L --> S["pubrun show<br/>diagnostics.print_report() & build_show_payload()<br/>effective status + CRASH banner + verdict"]
    L --> C["pubrun clean<br/>status.safe_delete_run_dir()<br/>authorizes remote-locked reconciled cleanup"]
    L --> U["pubrun ui<br/>RunDetailsView.update_general_pane()<br/>reconciliation metadata + crash summary"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item is one focused step and its matching V-item requires pasted empirical output. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Propagate `reconciliation.json` into crash diagnosis, `show`, `clean`, and TUI

- [ ] E-01 Update `src/pubrun/report/crash_diag.py` (`_evaluate_applicability`, `diagnose_run`, and candidate evaluators) to load validated `reconciliation.json` via `pubrun.reconcile.sidecar.read_reconciliation_sidecar`, treat reconciled terminal non-completed runs as applicable, and emit high-confidence observed diagnosis candidates (`oom_killed`, `timeout`, `cancelled`, `node_fail`, `preempted`, `failed`) citing `reconciliation.json` alongside any local log/RSS evidence.
  - Depends on: none
  - Expected outcome: Running `pubrun inspect --last-failed` or `pubrun inspect <run-id> --json` on a Slurm-reconciled run whose startup `manifest.json` still records `status.outcome == "running"` and a remote `hostname` returns `applicable: true` with an observed root cause reflecting `reconciliation.json` (for example `host_oom` for `oom_killed` or `timeout` for `timeout`).
  - Execution state: pending

- [ ] E-02 Update `src/pubrun/report/diagnostics.py` (`print_report` and `build_show_payload`) to read validated `reconciliation.json` sidecars without mutating `manifest.json`, display effective reconciled status and a `[CRASH ]` banner for reconciled `crashed`/`failed` runs, render reconciliation adapter/reason/raw state/timestamp in text output, and expose `reconciliation` and effective status in `build_show_payload`.
  - Depends on: none
  - Expected outcome: `pubrun show <reconciled-run>` displays the reconciled status (`crashed` / `failed` / `interrupted`) rather than stale `running`, prints the reconciliation adapter and reason, and `pubrun show --json` includes the validated `reconciliation` record while leaving `manifest.json` unchanged on disk.
  - Execution state: pending

- [ ] E-03 Update `src/pubrun/status.py` (`safe_delete_run_dir` and `clean_runs`) so a validated terminal `reconciliation.json` sidecar authorizes deleting a run directory whose `.pubrun.lock` belongs to a remote host without requiring `--force-remote-locks`, while preserving all fail-closed guards for symlinks, directory confinement, unreadable/corrupt locks, active local PIDs, and un-reconciled remote locks.
  - Depends on: none
  - Expected outcome: `pubrun clean --status crashed --yes` deletes a remote-locked run that carries a valid terminal `reconciliation.json` sidecar without `--force-remote-locks`, while continuing to refuse deletion of un-reconciled remote-locked runs, symlinked locks/sidecars, corrupt locks, and active local runs.
  - Execution state: pending

- [ ] E-04 Update `src/pubrun/tui/widgets/details.py` (`RunDetailsView.update_general_pane`) to render reconciliation adapter, reason, raw state, and timestamp when `run.reconciled` is true, and show the top crash-diagnosis summary when the run is failed, crashed, or reconciled-terminal.
  - Depends on: E-01
  - Expected outcome: Opening a reconciled run in `RunDetailsView` renders its reconciliation adapter, reason, and observed crash summary rather than hiding the sidecar verdict.
  - Execution state: pending

### Task group 2: Document and test end-to-end reconciliation downstream workflows

- [ ] E-05 Update `docs/hpc.md` to document how `reconciliation.json` flows into `pubrun inspect`, `pubrun show`, `pubrun clean`, and `pubrun ui`, and add end-to-end behavior tests in `tests/test_reconciliation_downstream_use_cases.py` covering reconciled OOM/timeout/cancelled runs across CLI `inspect`, `show`, `clean`, and TUI details rendering plus fail-closed guard cases (symlinked/corrupt sidecars, un-reconciled remote locks).
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `pytest tests/test_reconciliation_downstream_use_cases.py` and the full `pytest` suite pass with zero regressions, and `docs/hpc.md` accurately describes reconciled run inspection and cleanup.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Write-once immutability (`src/pubrun/reconcile/sidecar.py::write_reconciliation_sidecar`, `src/pubrun/status.py::can_safely_auto_close_crashed_run`): out-of-band reconciliation NEVER mutates `manifest.json` or removes `.pubrun.lock`; all consumers must read `reconciliation.json` strictly read-only via `pubrun.reconcile.sidecar.read_reconciliation_sidecar` (rejecting symlinks and invalid schemas fail-closed).
- `src/pubrun/status.py::RunInfo._apply_reconciliation_sidecar` already applies validated `reconciliation.json` overlays to `RunInfo.status`, `RunInfo.reconciled`, `RunInfo.reconciled_adapter`, `RunInfo.reconciled_reason`, and `RunInfo.reconciled_raw_state` when `manifest.json` is unfinalized (`running` or absent).
- Test convention: tests must exercise real CLI/API/widget behavior and assert on actual outputs, JSON payloads, exit codes, and filesystem side effects (never code-pinning via `inspect`, `ast`, or source regex).

## Findings

| Finding ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| UC-01 | High | Low-Medium | HPC Operator | After `pubrun status --reconcile` writes `reconciliation.json` for a Slurm OOM/timeout job on a remote compute node, downstream consumers ignore the sidecar: `src/pubrun/report/crash_diag.py::_evaluate_applicability` returns `(False, False)` because startup `manifest.json` still has `outcome: "running"` and a remote hostname (even when `pubrun inspect --last-failed` selects that run); `src/pubrun/report/diagnostics.py::print_report` and `build_show_payload` still display `Status: running` with no crash banner or reconciliation metadata; `src/pubrun/status.py::safe_delete_run_dir` refuses to clean the dead run as an unverified remote lock unless `--force-remote-locks` is forced; `src/pubrun/tui/widgets/details.py::RunDetailsView.update_general_pane` hides the reconciliation adapter/reason and crash diagnosis. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/report/crash_diag.py`**: Read `reconciliation.json` via `read_reconciliation_sidecar(run_dir)` inside `diagnose_run` and pass it into `_evaluate_applicability` and the rule evaluators. When a valid terminal non-completed reconciliation sidecar exists (and `manifest.json` has not already been finalized to `completed`), set `applicable = True`, treat `oom_killed` as an observed `host_oom` candidate, `timeout` as an observed `timeout` candidate, and `cancelled` / `preempted` / `node_fail` / `failed` as observed `signal_abort` or `scheduler_termination` candidates with `source="reconciliation.json"` evidence, and expose a `reconciliation` summary dictionary in the returned payload.
2. **`src/pubrun/report/diagnostics.py`**: Read `reconciliation.json` via `read_reconciliation_sidecar(run_dir_path)` in `print_report` and `build_show_payload` when `manifest.json` outcome is unfinalized (`running` or missing). Compute effective outcome without modifying `manifest.json`, emit `[CRASH ]` banner for reconciled `crashed`/`failed` runs, display `Reconciled  : <outcome> via <adapter> (<reason>, raw=<raw_state>, at <reconciled_at>)`, and include `effective_status` and `reconciliation` in `build_show_payload`.
3. **`src/pubrun/status.py`**: In `safe_delete_run_dir`, when `_inspect_run_lock(run_dir)` returns `("remote", lock_host)` and `force_remote_locks` is `False`, check `read_reconciliation_sidecar(run_dir)`: if it returns a valid non-None terminal reconciliation record (with `reconciliation.json` not a symlink), permit deletion because the scheduler has authoritatively confirmed the job is terminal. Preserve refusal for symlinked sidecars, invalid/corrupt sidecars, un-reconciled remote locks, symlinked/unreadable locks, and active local PIDs. Ensure `clean_runs` candidate filtering and dry-run/interactive messaging reflect the same rule.
4. **`src/pubrun/tui/widgets/details.py`**: In `RunDetailsView.update_general_pane`, render the reconciliation verdict (adapter, reason, raw state, timestamp) whenever `run.reconciled` is true, and display the primary crash diagnosis summary (calling `diagnose_run`) for failed/crashed/reconciled-terminal runs.
5. **`docs/hpc.md` & `tests/test_reconciliation_downstream_use_cases.py`**: Document reconciled run workflows across `inspect`, `show`, `clean`, and `ui`, and add comprehensive end-to-end tests.

## Deferred / out of scope (with reason)

- Rewriting `manifest.json` or removing `.pubrun.lock` during reconciliation is explicitly out of scope; immutability is a core invariant in `docs/architecture.md` and `src/pubrun/reconcile/sidecar.py`.
- Non-Slurm reconciliation adapters (`qstat`/`bjobs`/`qacct`) are deferred in orchestrator `vyqd2t` (UC-08, Remediation Risk: Medium-High on Complexity/Functionality).

## Scope check

- Over-scope: none. Only touches the four post-hoc consumers of `reconciliation.json`, `docs/hpc.md`, and a dedicated behavior test file.
- Under-scope: none. Covers CLI `inspect` (text + JSON + `--last-failed`), CLI `show` (text + JSON), CLI `clean` (dry-run + delete + fail-closed guards), and TUI `RunDetailsView`.

## Required tests / validation

- Run `pytest tests/test_reconciliation_downstream_use_cases.py tests/test_reconcile_cli.py tests/test_crash_diag.py tests/test_clean_runs.py tests/test_tui_logic.py` and paste actual output.
- Run full test suite `pytest` and paste actual summary output.

## Spec / documentation sync

- Update `docs/hpc.md` (reconciliation section) to explain that `pubrun inspect`, `pubrun show`, `pubrun clean`, and `pubrun ui` consume `reconciliation.json` read-only while preserving startup `manifest.json` and `.pubrun.lock` immutability.

## Open questions

None. All behavior follows the validated `reconciliation.json` schema in `src/pubrun/reconcile/sidecar.py` and the existing `RunInfo._apply_reconciliation_sidecar` overlay contract.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste `pytest` output for reconciled OOM, timeout, and cancelled runs under `pubrun inspect --last-failed` and `pubrun inspect <run-id> --json` proving `applicable: true`, expected primary `rule_id` (`host_oom`, `timeout`, etc.), `evidence_basis: "observed"`, and `reconciliation.json` citation, plus proof that symlinked or corrupt `reconciliation.json` fails closed.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `pytest` output and captured `pubrun show` / `pubrun show --json` output on a reconciled crashed run proving effective status is `crashed`, reconciliation adapter/reason appear, `[CRASH ]` banner renders, and `manifest.json` bytes on disk remain unmodified.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `pytest` output proving `pubrun clean --status crashed --yes` deletes a remote-locked run with a valid terminal `reconciliation.json` without `--force-remote-locks`, while refusing un-reconciled remote-locked runs, symlinked `reconciliation.json`, and active local runs.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste `pytest` output exercising `RunDetailsView.update_general_pane` on a reconciled crashed run proving the rendered pane text includes reconciliation adapter/reason and crash diagnosis summary.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the `git diff --stat` showing `docs/hpc.md` and `tests/test_reconciliation_downstream_use_cases.py`, plus full `pytest` runner output showing zero failures.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not execute until a human approves this plan (`- Status: approved`). Commit only the scoped paths via `aw commit ll3flk -- <paths>` after all `E-*` and `V-*` items pass with pasted empirical evidence, then perform the post-gate lifecycle transition to `.aw/records/plans/executed/`.
