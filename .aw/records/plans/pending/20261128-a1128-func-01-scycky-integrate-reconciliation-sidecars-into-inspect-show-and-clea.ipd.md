# IPD: Integrate reconciliation sidecars into inspect, show, and clean

- Date: 2026-11-28
- Kind: child
- Concern: functionality
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/report/crash_diag.py, src/pubrun/report/diagnostics.py, src/pubrun/report/reproducibility.py, src/pubrun/__main__.py, src/pubrun/status.py, tests/test_reconcile_consumers.py
- Item-Dependencies: none
- Status: to-review
- Review-Depth: standard
- Work-Kind: feature
- Priority: high
- Set: a1128-func
- Order: 1
- Highest E allocated: 04
- Author: Antigravity
- Id: scycky

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess functionality (Antigravity): assessed; proposed 2 changes (`FUNC-01`, `FUNC-05`).

## Goal

Make downstream read and maintenance workflows (`pubrun inspect`, `pubrun inspect --last-failed`, `pubrun show`, `assess_run`, and `pubrun clean`) honor write-once `reconciliation.json` sidecars without mutating `manifest.json`, so High-Performance Computing (HPC) and local out-of-band crashes are diagnosed, reported, and cleaned consistently with `pubrun status`.

### Data flow diagram

```mermaid
flowchart TD
    M["manifest.json (immutable: status.outcome = running)"]
    R["reconciliation.json (write-once sidecar: status, reason, exit_code, signal_name, confidence)"]
    L[".pubrun.lock (remote or local host PID)"]

    M --> CD["crash_diag.diagnose_run()"]
    R --> CD
    CD --> INS["pubrun inspect / --last-failed"]
    CD --> SH["pubrun show (banner + status + JSON)"]

    M --> REP["reproducibility.assess_run()"]
    R --> REP
    REP --> INS
    REP --> SH

    R --> CLN["status.clean_runs() / safe_delete_run_dir()"]
    L --> CLN
    CLN -->|"authoritative terminal sidecar"| DEL["Eligible for clean without --force-remote-locks"]
    CLN -->|"no authoritative sidecar"| SKIP["Refused unless --force-remote-locks"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Crash diagnostics, show, and reproducibility sidecar support

- [ ] E-01 Teach `src/pubrun/report/crash_diag.py` (`diagnose_run` and `_evaluate_applicability`) to load `reconciliation.json` via `pubrun.reconcile.sidecar.load_reconciliation(run_dir)` and synthesize structured crash root-cause candidates from reconciliation records
  - Depends on: none
  - Expected outcome: When a run directory contains a valid `reconciliation.json` with a terminal failure/crash status (`crashed`, `failed`, `interrupted`, `broken_pipe`), `diagnose_run` returns `applicable: True` even when `manifest.json` still records `status.outcome == "running"` on a remote hostname; includes `"reconciliation.json"` in `evidence_sources_checked`; and classifies authoritative reconciliation reasons (`oom_killed`, `timeout`, `cancelled`/`preempted`/`node_fail`, `signal_name`, `exit_code`, `process_missing`/`boot_changed`) into appropriate root-cause candidates rather than returning `not_applicable` or `unknown_crash`. `manifest.json` is never mutated.
  - Execution state: pending
- [ ] E-02 Teach `src/pubrun/report/diagnostics.py` (`print_report`, `build_show_payload`), `src/pubrun/report/reproducibility.py` (`_assess_capture_completeness`), and `src/pubrun/__main__.py` (`_run_inspect`) to surface `reconciliation.json` terminal status, exit code, and reconciliation summary consistently
  - Depends on: E-01
  - Expected outcome: `pubrun show <run>` displays the reconciled terminal status (instead of `running`), displays the `[CRASH ]` banner for reconciled remote or local crashes, prints a compact `Reconciled` summary line (adapter, reason, confidence, detail), and includes a `"reconciliation"` object (or `null`) in `build_show_payload` without mutating `manifest.json`; `assess_run` reports the reconciled terminal outcome and reason in `run_outcome_incomplete` (instead of reporting `"running"`); and `_run_inspect` passes or preserves reconciliation context cleanly for both manifest-bearing and lock-only runs selected directly or via `--last-failed`.
  - Execution state: pending

### Task group 2: Reconciled remote-lock handling in `pubrun clean`

- [ ] E-03 Update `src/pubrun/status.py` (`_inspect_run_lock`, `safe_delete_run_dir`, `clean_runs`) so runs with a valid, non-symlink, schema-valid `reconciliation.json` carrying a terminal status and `confidence == "authoritative"` are distinguished from unverified remote-host locks
  - Depends on: none
  - Expected outcome: `clean_runs` no longer labels authoritatively reconciled remote runs as having an "unverified remote-host lock" and allows deleting them without requiring `--force-remote-locks`, while still strictly refusing deletion of symlinked locks, corrupt/unreadable locks, active local Process Identifiers (PIDs), non-authoritative/corrupt/symlinked `reconciliation.json` files, and unreconciled remote-host locks (unless `--force-remote-locks` is explicitly passed).
  - Execution state: pending

### Task group 3: End-to-end outcome tests

- [ ] E-04 Add behavioral outcome tests in `tests/test_reconcile_consumers.py` covering `inspect`, `show`, `assess_run`, and `clean` with `reconciliation.json` sidecars
  - Depends on: E-01, E-02, E-03
  - Expected outcome: New tests exercise real CLI invocations (`python -m pubrun inspect --last-failed`, `inspect --json`, `show`, `show --json`, `clean --status crashed --yes`) and library calls (`diagnose_run`, `assess_run`, `safe_delete_run_dir`) against both remote Slurm-reconciled OOM/timeout runs and local cgroup-OOM runs, verifying `manifest.json` bytes remain unchanged (SHA-256 identical) and verifying fail-closed refusal for unverified remote locks and symlinked/non-authoritative sidecars.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Cite code by symbol (`module.function`) or quoted content string, with a line number only appended to one of those and never alone (`IPD-C801`).
- `reconciliation.json` is an immutable, write-once sidecar validated by `schemas/reconciliation.schema.json` and read via `pubrun.reconcile.sidecar.load_reconciliation(run_dir)`; downstream consumers MUST NEVER mutate `manifest.json`.
- All CLI `--json` outputs must remain strict Request for Comments (RFC) 8259 JavaScript Object Notation (JSON) (`allow_nan=False`), routing warnings to `stderr`.
- All terminal strings rendered from untrusted/external scheduler fields must be ANSI/control-character sanitized using existing helpers (`_sanitize_inline` / `_sanitize_terminal_text`).
- Tests must test observable outcomes and CLI/function behavior only; never write code-pinning tests (`inspect`, `ast`, regex over source).

## Findings

| ID | Severity | Remediation Risk | Summary |
|---|---|---|---|
| `FUNC-01` | High | Low (`functionality`) | `pubrun inspect` (including `--last-failed`), `pubrun show`, and `assess_run` ignore `reconciliation.json` sidecars; remote Slurm OOM/timeout crashes return `crash_diagnosis.applicable = false` and `pubrun show` reports `Status : running`. |
| `FUNC-05` | Medium | Medium (`usability`) | `pubrun clean` treats authoritatively reconciled remote Slurm runs as "unverified remote-host lock" and skips them unless `--force-remote-locks` is passed, forcing a blunt override flag after `pubrun status --reconcile`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/report/crash_diag.py` (`diagnose_run`, `_evaluate_applicability`)**: Load `reconciliation.json` via `load_reconciliation(run_dir)` when `run_dir` is provided. If a valid terminal failure/crash reconciliation record exists, treat the run as applicable even when `manifest.json` says `status.outcome == "running"` on a remote host, append `"reconciliation.json"` to `evidence_sources_checked`, and synthesize root-cause candidates from `reason` (`oom_killed` -> OOM candidate, `timeout` -> walltime timeout candidate, `cancelled`/`preempted`/`node_fail` -> scheduler termination candidate, `signal_name`/`exit_code` -> signal/exit candidate) alongside log/resource evidence.
2. **`src/pubrun/report/diagnostics.py` (`print_report`, `build_show_payload`)**: Load `reconciliation.json` from `Path(manifest_path).parent` (read-only). When present and valid, render the reconciled status and exit code in `print_report` (preserving `manifest.json` untouched), display a sanitized `Reconciled` metadata block, let the crash banner render from reconciled diagnosis, and expose `"reconciliation"` in `build_show_payload`.
3. **`src/pubrun/report/reproducibility.py` (`_assess_capture_completeness`) and `src/pubrun/__main__.py` (`_run_inspect`)**: When `manifest_path` is provided and `reconciliation.json` exists in its parent directory, report the reconciled terminal status and reason in `run_outcome_incomplete` (noting the outcome came from `reconciliation.json` rather than claiming the run is still `"running"`). Ensure `_run_inspect` surfaces reconciled diagnosis consistently for both `--last-failed` and direct run selection.
4. **`src/pubrun/status.py` (`safe_delete_run_dir`, `clean_runs`)**: Add a read-only check using `load_reconciliation(run_dir)` (which already rejects symlinks and malformed records) when `_inspect_run_lock(run_dir)` returns `"remote"`. Only when `reconciliation.json` is valid, terminal, and has `confidence == "authoritative"` (e.g., Slurm `sacct` confirmed termination) should `clean_runs` / `safe_delete_run_dir` treat the remote lock as verified-dead and eligible for cleanup without `--force-remote-locks`. Non-authoritative (`"inferred"`/`"heuristic"`), missing, corrupt, or symlinked sidecars must continue to require `--force-remote-locks`.
5. **`tests/test_reconcile_consumers.py`**: Add behavioral and subprocess CLI tests covering all four areas above plus `manifest.json` immutability checks and security/safety negative tests.

## Deferred / out of scope (with reason)

- Documentation updates for `pubrun clean` reconciliation semantics are owned by child IPD `cs3zg3` (`Order 03`) so docs stay synchronized after all code changes land.
  - Carrier: cs3zg3
- TUI display of `reconciliation.json` metadata is owned by child IPD `h3m06z` (`Order 02`) to keep each child IPD within right-sizing limits (`<= 8` Scope-Paths).
  - Carrier: h3m06z

## Scope check

- Over-scope: none. Only reconciliation read/cleanup consumers and their tests are modified.
- Under-scope: none. Both `FUNC-01` and `FUNC-05` code paths and tests are covered end-to-end.

## Required tests / validation

Run `pytest tests/test_reconcile_consumers.py tests/test_reconcile_cli.py tests/test_reconcile_core.py tests/test_reconcile_slurm.py tests/test_reconcile_local.py tests/test_crash_diag.py tests/test_status.py` and paste actual runner output.

## Spec / documentation sync

Documentation updates for `docs/cli.md`, `docs/functional_spec.md`, and `docs/hpc.md` are scheduled in sibling child IPD `cs3zg3` (`Order 03`, depending on `executed:scycky`).

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `pytest` output from `tests/test_reconcile_consumers.py` and `tests/test_crash_diag.py` demonstrating that `diagnose_run` on a remote Slurm OOM-killed or timed-out run (with `manifest.json` still `status.outcome == "running"` and `reconciliation.json` present) returns `applicable == True`, includes `"reconciliation.json"` in `evidence_sources_checked`, identifies OOM/timeout as `top_cause`, and leaves `manifest.json` SHA-256 unchanged (code path: `src/pubrun/report/crash_diag.py::diagnose_run`).
  - Observed evidence:
  - Result: pending
- [ ] V-02 validates E-02
  - Required evidence: Pasted `pytest` output from `tests/test_reconcile_consumers.py` exercising `python -m pubrun inspect --last-failed --json`, `python -m pubrun show <id>`, `python -m pubrun show <id> --json`, and `assess_run` on a reconciled remote Slurm crash, confirming reconciled status/crash banner/reconciliation metadata appear and `manifest.json` bytes are unchanged (code paths: `src/pubrun/__main__.py::_run_inspect`, `src/pubrun/report/diagnostics.py::print_report` and `build_show_payload`, `src/pubrun/report/reproducibility.py::_assess_capture_completeness`).
  - Observed evidence:
  - Result: pending
- [ ] V-03 validates E-03
  - Required evidence: Pasted `pytest` output from `tests/test_reconcile_consumers.py` and `tests/test_status.py` demonstrating that `pubrun clean --status crashed --yes` deletes an authoritatively reconciled remote Slurm run without `--force-remote-locks`, while refusing to delete an unreconciled remote-locked run, a `confidence == "heuristic"`/`"inferred"` remote-locked run, and a run with a symlinked `reconciliation.json` (code paths: `src/pubrun/status.py::clean_runs` and `safe_delete_run_dir`).
  - Observed evidence:
  - Result: pending
- [ ] V-04 validates E-04
  - Required evidence: Pasted full `pytest` summary output for `tests/test_reconcile_consumers.py tests/test_reconcile_cli.py tests/test_reconcile_core.py tests/test_reconcile_slurm.py tests/test_reconcile_local.py tests/test_crash_diag.py tests/test_status.py` with zero failures and zero errors.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan. Do not execute until `Status: approved` is set by a human reviewer and all blocking open questions are resolved.

Execution contract:
- Scope fence: edits are declared under `- Scope-Paths:`; any out-of-scope file modified or declared file left unmodified must be justified at finalize with `--scope-reason` or `--scope-ack`.
- Honesty rule: you MUST run every required test and check and paste the actual runner output into `Observed evidence:`; never claim tests or checks passed without running them.
- Commits and push: commit only the paths you modified via `aw commit <plan> -- <paths>`; never push without an explicit human directive.
- Lifecycle transition: once all `E-*` items are `performed` and all `V-*` items are `pass`, the plan must be finalized to `.aw/records/plans/executed/` via `aw ipd finalize`. When executed by a runner, the runner owns `aw ipd finalize`; when executed manually, the executor runs `aw ipd finalize`.
