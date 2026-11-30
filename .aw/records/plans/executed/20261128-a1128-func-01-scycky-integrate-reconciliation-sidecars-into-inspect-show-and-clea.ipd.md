# IPD: Integrate reconciliation sidecars into inspect, show, and clean

- Date: 2026-11-28
- Kind: child
- Concern: functionality
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/report/crash_diag.py, src/pubrun/report/diagnostics.py, src/pubrun/report/reproducibility.py, src/pubrun/__main__.py, src/pubrun/status.py, tests/test_reconcile_consumers.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: feature
- Priority: high
- Set: a1128-func
- Order: 1
- Highest E allocated: 06
- Author: Antigravity
- Id: scycky

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: scycky verified (set a1128-func, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010; review record `.aw/records/reviews/20261128-a1128-func-01-scycky-integrate-reconciliation-sidecars-into-inspect-show-and-clea.review.md`
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess functionality (Antigravity): assessed; proposed 2 changes (`FUNC-01`, `FUNC-05`).

## Goal

Make downstream read and maintenance workflows (`pubrun inspect`, `pubrun inspect --last-failed`, `pubrun show`, `pubrun.report.reproducibility.assess_run`, and `pubrun clean`) honor write-once `reconciliation.json` sidecars without mutating `manifest.json`, so High-Performance Computing (HPC) and local out-of-band crashes are diagnosed, reported, and cleaned consistently with `pubrun status`.

Terms used in this Implementation Plan Document (IPD):

- **Valid sidecar:** a non-symlink `reconciliation.json` inside a non-symlink run directory accepted by `src/pubrun/status.py::_load_reconciliation_sidecar` (`record_type == "pubrun-reconciliation"`, `final is True`, `status` in `("completed", "failed", "interrupted", "crashed")`, non-empty `adapter` and `reason`, and finite `reconciled_at_utc`).
- **Unfinalized manifest:** absent `manifest.json`, or a `manifest.json` whose `status.outcome` is not in `("completed", "failed", "interrupted", "ghost")` (matching `src/pubrun/status.py::RunInfo._apply_reconciliation_sidecar`).
- **Remote-host lock:** a `.pubrun.lock` file for which `src/pubrun/status.py::_inspect_run_lock` returns `"remote"` because its recorded hostname differs from the current host.

### Data flow diagram

```mermaid
flowchart TD
    M["manifest.json (immutable)"]
    R["reconciliation.json (write-once sidecar)"]
    L[".pubrun.lock (remote or local host PID)"]

    R --> V["status._load_reconciliation_sidecar()"]
    V --> U{"Manifest unfinalized?"}
    U -->|"No"| IGN["Ignore sidecar; manifest outcome wins"]
    U -->|"Yes"| CD["crash_diag.diagnose_run()"]
    U -->|"Yes"| REP["reproducibility._assess_capture_completeness()"]
    U -->|"Yes"| SH["diagnostics.print_report() / build_show_payload()"]

    M --> CD
    M --> REP
    M --> SH
    CD --> INS["__main__._run_inspect() / _run_report()"]
    REP --> INS
    SH --> INS

    V --> CHK{"_remote_lock_reconciled(): high confidence + matching run_id?"}
    L --> CHK
    CHK -->|"Yes"| DEL["clean_runs() / safe_delete_run_dir() eligible without --force-remote-locks"]
    CHK -->|"No"| SKIP["Refused unless --force-remote-locks"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Cross-cutting rules for every E-item:

1. **Single canonical validator and import isolation:** read `reconciliation.json` only through `src/pubrun/status.py::_load_reconciliation_sidecar` (imported lazily inside functions in report modules). Never import `pubrun.reconcile` or `pubrun.reconcile.sidecar` in `src/pubrun/status.py`, `src/pubrun/report/`, or non-`--reconcile` CLI paths so `pubrun.reconcile` stays absent from `sys.modules` outside `pubrun status --reconcile` (`docs/functional_spec.md` "Out-of-Band Reconciliation (`--reconcile`)"; `tests/test_reconcile_cli.py::test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar`).
2. **Unfinalized-only precedence:** never override a finalized `manifest.json` (`status.outcome in ("completed", "failed", "interrupted", "ghost")`) with `reconciliation.json`.
3. **Read-only preservation:** never create, modify, rename, or remove `manifest.json`, `.pubrun.lock`, or `reconciliation.json` outside an authorized whole-directory deletion in `safe_delete_run_dir`.
4. **Sanitize untrusted strings:** pass every sidecar string through existing helpers (`src/pubrun/report/diagnostics.py::_sanitize_inline`, `src/pubrun/report/crash_diag.py::_sanitize_excerpt`, or `src/pubrun/status.py::_sanitize_terminal_text`) before display and treat non-string text fields as missing.
5. **Cross-Set sibling overlap:** pending plans `ll3flk` (Set `a1128-usecase`, Order 1) and `jgjmr4` E-03 (Set `a1128-bugs`, Order 6) propose overlapping edits in `crash_diag.py`, `diagnostics.py`, `status.py`, and `__main__.py`. Before executing each E-item, inspect the current code; if a sibling already landed an equivalent helper or contract, keep shipped helper and key names, do not duplicate them, and add only missing behavior and tests.

### Task group 1: Crash diagnostics and reproducibility sidecar support

- [x] E-01 Teach `src/pubrun/report/crash_diag.py` (`diagnose_run`, `_evaluate_applicability`, candidate evaluators, and `_eval_unknown_crash_fallback`) to load `reconciliation.json` lazily via `src/pubrun/status.py::_load_reconciliation_sidecar` and incorporate reconciliation facts into applicability and ranked crash candidates
  - Depends on: none
  - Expected outcome: When `run_dir` is provided and the manifest is unfinalized (or `None`), `diagnose_run` loads `reconciliation.json` via `pubrun.status._load_reconciliation_sidecar(run_dir)`. When a valid sidecar exists, its terminal `status` (`"completed"`, `"failed"`, `"interrupted"`, or `"crashed"`) overrides caller-supplied `run_status` before `_evaluate_applicability`: a `"completed"` sidecar returns `applicable: False` (`not_applicable`), whereas `"crashed"`, `"failed"`, or `"interrupted"` returns `applicable: True` even when startup `manifest.json` records `status.outcome == "running"` on a remote hostname. `"reconciliation.json"` is appended to `evidence_sources_checked`. Missing `exit_code` (strict non-boolean integer) and `signal`/`signal_name` are populated from the sidecar for existing evaluators, and `is_abrupt_death` is `True` when reconciled `status == "crashed"`. Canonical reasons map strictly onto existing `RULE_IDS` (no new rule IDs): `"oom_killed"` -> `"host_oom"`, `"timeout"` -> `"timeout"`, and `"cancelled"`/`"preempted"` -> `"signal_abort"`, using `evidence_basis="observed"`, the rule's observed rank constant, and the sidecar's own `confidence` when in `CONFIDENCE_LEVELS` (else `"low"`), deduplicating so at most one candidate exists per `rule_id` (merging sidecar evidence into an existing candidate of the same `rule_id`). Reasons `"failed"`, `"node_fail"`, `"host_rebooted"`, `"process_missing"`, or unknown tokens do not fabricate a primary rule; existing evaluators run and `_eval_unknown_crash_fallback` attaches a sanitized `reconciliation.json` evidence entry when falling back. A finalized manifest (`status.outcome` in `("completed", "failed", "interrupted", "ghost")`), invalid sidecar, or symlinked sidecar leaves existing behavior unchanged, and `manifest.json` is never mutated.
  - Execution state: performed

- [x] E-02 Teach `src/pubrun/report/reproducibility.py` (`_assess_capture_completeness`) to read `reconciliation.json` lazily via `src/pubrun/status.py::_load_reconciliation_sidecar` when assessing an unfinalized manifest
  - Depends on: none
  - Expected outcome: When `manifest_path` is provided and `manifest.json` carries an unfinalized `status.outcome` (such as `"running"`), `_assess_capture_completeness` loads `reconciliation.json` from `Path(manifest_path).parent`. When a valid sidecar is present, `run_outcome_incomplete` reports the reconciled terminal status, adapter, and reason (and reconciled `exit_code` when the manifest lacks one) in its message and `details` dict (`reconciled: True`, `reconciliation_status`, `reconciliation_reason`, `reconciliation_adapter`) instead of reporting that the run is still `"running"`; if the sidecar records `"completed"` on an unfinalized manifest, `run_outcome_incomplete` still warns that `manifest.json` was never finalized (noting out-of-band reconciliation reported `"completed"`). Finalized manifests and invalid or symlinked sidecars leave existing behavior unchanged, and `manifest.json` is never mutated.
  - Execution state: performed

### Task group 2: Reconciled remote-lock cleanup, `show`, and CLI consumers

- [x] E-03 Update `src/pubrun/status.py` (`_remote_lock_reconciled`, `safe_delete_run_dir`, and `clean_runs`) so a remote-locked run with a valid `high`-confidence `reconciliation.json` whose `run_id` matches `.pubrun.lock` (or `manifest.json`) is eligible for cleanup without `--force-remote-locks` (per human decision `ll3flk` OQ-01 Option 1)
  - Depends on: none
  - Expected outcome: Add `_remote_lock_reconciled(run_dir: Path) -> bool` using `_load_reconciliation_sidecar(run_dir)` (never importing `pubrun.reconcile`), returning `True` only when the sidecar is valid, `confidence == "high"`, and its non-empty string `run_id` equals the `run_id` in `.pubrun.lock` (or `run.run_id` in `manifest.json` when `.pubrun.lock` omits `run_id`); any read error returns `False`. `safe_delete_run_dir` and `clean_runs` treat a `"remote"` lock as eligible when `force_remote_locks=True` or `_remote_lock_reconciled(run_dir)` is `True`, emit a note when remote-locked runs are included via `reconciliation.json` (`Note: included N remote-locked run(s) because reconciliation.json confirms the job ended.`), and keep the existing skip note for remaining unverified remote-locked runs. Deletion remains strictly refused for symlinked run directories, path escapes, symlinked locks, unreadable/corrupt locks, active local Process Identifiers (PIDs), missing/corrupt/symlinked sidecars, `confidence` of `"medium"` or `"low"`, missing or mismatched `run_id`, and unreconciled remote-host locks (unless `--force-remote-locks` is passed).
  - Execution state: performed

- [x] E-04 Teach `src/pubrun/report/diagnostics.py` (`print_report` and `build_show_payload`) to surface `reconciliation.json` terminal status, exit code, and reconciliation summary consistently without mutating `manifest.json`
  - Depends on: E-01, E-02
  - Expected outcome: In `print_report`, when the manifest is unfinalized and `_load_reconciliation_sidecar(Path(manifest_path).parent)` returns a valid sidecar, display the reconciled status (`<sidecar status> (reconciled)`) with existing outcome colors and reconciled exit code (when the manifest has none), print a sanitized `Reconciled` summary line (`adapter`, `reason`, `confidence`, timestamp, and sanitized `detail`), and render the `[CRASH ]` banner from `diagnose_run`. In `build_show_payload` (`mode == "run"` only, not section mode), add `"effective_status"` (sidecar `status` when applied, else manifest `status.outcome` or `None`) and `"reconciliation"` (`None` when not applied, or the bounded 7-key summary matching `src/pubrun/__main__.py::_serialize_run_info`: `adapter`, `status`, `reason`, `confidence`, `reconciled_at_utc`, `detail`, `"sidecar": "reconciliation.json"`, normalizing non-string text fields to `None` and enforcing strict Request for Comments (RFC) 8259 JavaScript Object Notation (JSON) safety). Leave `payload["manifest"]` and on-disk `manifest.json` untouched.
  - Execution state: performed

- [x] E-05 Update `src/pubrun/__main__.py` (`_run_inspect` and `_run_report` lock-only branch) so lock-only and manifest-bearing reconciled runs pass actual reconciled status and render reconciliation metadata cleanly
  - Depends on: E-01, E-02, E-04
  - Expected outcome: In `_run_inspect`, pass the run's actual reconciled status (never hardcoded `"crashed"`) to `diagnose_run` in the lock-only branch so a lock-only run reconciled as `"completed"` returns `crash_diagnosis.applicable == False` and is not mislabeled as `"crashed"`, while reconciled failures (`"crashed"`, `"failed"`, `"interrupted"`) diagnose consistently whether selected via `--last-failed` or directly. In `_run_report`'s `RunInProgressOrCrashedError` lock-only branch, pass `run_info.status` (not hardcoded `"crashed"`) to `diagnose_run`, display the actual reconciled status (instead of unconditionally printing `Status: CRASHED`), and print sanitized reconciliation details (`adapter`, `reason`, `confidence`, `detail`) when `run_info.reconciled` is true.
  - Execution state: performed

### Task group 3: End-to-end outcome tests and regression validation

- [x] E-06 Add behavioral outcome tests in `tests/test_reconcile_consumers.py` covering `inspect`, `show`, `assess_run`, `clean`, import isolation, and fail-closed safety, then run the full targeted regression suite
  - Depends on: E-01, E-02, E-03, E-04, E-05
  - Expected outcome: New behavioral tests exercise real Command-Line Interface (CLI) subprocesses (`python -m pubrun inspect --last-failed --json`, `inspect <run> --json`, `show <run>`, `show <run> --json`, `clean --status crashed --yes`) and library calls (`diagnose_run`, `assess_run`, `build_show_payload`, `print_report`, `safe_delete_run_dir`, `clean_runs`) against remote Slurm-reconciled Out of Memory (OOM), timeout, `medium`-confidence `squeue`-fallback, `completed`, and local cgroup-OOM runs (both startup-manifest and lock-only); assert `manifest.json` bytes are unchanged (Secure Hash Algorithm 256-bit (SHA-256) identical); assert `pubrun.reconcile` is not in `sys.modules` after plain `status`, `show`, `inspect`, and `clean`; assert finalized manifests ignore stray sidecars; and assert fail-closed refusal for unverified remote locks, `medium`/`low` confidence, missing or mismatched `run_id`, malformed JSON, and symlinked sidecars.
  - Execution state: performed

## Project conventions discovered (Step 0)

- Cite code by symbol (`path::Symbol`) or quoted content string, with a line number only appended to one of those and never alone (`IPD-C801`).
- `reconciliation.json` is an immutable, write-once sidecar validated against `schemas/reconciliation.schema.json`: `status` is strictly one of `("completed", "failed", "interrupted", "crashed")`, `confidence` is strictly one of `("high", "medium", "low")`, and canonical built-in reasons are `completed`, `oom_killed`, `timeout`, `cancelled`, `preempted`, `node_fail`, `host_rebooted`, `failed`, and `process_missing`. Downstream consumers MUST NEVER mutate `manifest.json`.
- Single canonical consumer validator: `src/pubrun/status.py::_load_reconciliation_sidecar` (validates non-symlink directory/file, `record_type`, `final is True`, terminal `status`, non-empty `adapter` and `reason`, finite `reconciled_at_utc`) keeps `pubrun.reconcile` unloaded outside `pubrun status --reconcile`, preserving the CLI-only isolation invariant enforced by `tests/test_reconcile_cli.py::test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar`.
- Crash diagnosis `RULE_IDS` (`src/pubrun/report/crash_diag.py::RULE_IDS`) is a closed 8-rule public set documented in `docs/cli.md` and asserted by `tests/test_crash_diag.py::_assert_rfc8259_json_safe`.
- Remote-lock cleanup policy: resolved by the human maintainer on 2026-11-29 in `.aw/records/plans/pending/20261128-a1128-usecase-01-ll3flk-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md` (`OQ-01`, Option 1): only a valid `high`-confidence sidecar whose `run_id` matches `.pubrun.lock` (or `manifest.json` `run.run_id`) may override remote-lock refusal without `--force-remote-locks`.
- All CLI `--json` outputs must remain strict RFC 8259 JSON (`allow_nan=False`), routing warnings to `stderr`.
- All terminal strings rendered from untrusted or external scheduler fields must be American National Standards Institute (ANSI) escape-sequence and control-character sanitized using existing helpers (`src/pubrun/report/diagnostics.py::_sanitize_inline`, `src/pubrun/report/crash_diag.py::_sanitize_excerpt`, `src/pubrun/status.py::_sanitize_terminal_text`).
- Tests must assert observable behavior and outcomes only; never write code-pinning tests (`inspect`, `ast`, regex over source).

## Findings

| ID | Severity | Remediation Risk | Summary |
|---|---|---|---|
| `FUNC-01` | High | Low (`functionality`) | `pubrun inspect` (including `--last-failed`), `pubrun show`, and `assess_run` ignore `reconciliation.json` sidecars; remote Slurm OOM/timeout crashes return `crash_diagnosis.applicable = false` and `pubrun show` reports `Status : running`. |
| `FUNC-05` | Medium | Medium (`usability`) | `pubrun clean` treats `high`-confidence reconciled remote Slurm runs as "unverified remote-host lock" and skips them unless `--force-remote-locks` is passed, forcing a blunt override flag after `pubrun status --reconcile`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/report/crash_diag.py` (`diagnose_run`, `_evaluate_applicability`, candidate evaluators, `_eval_unknown_crash_fallback`) (E-01):** Lazily load `reconciliation.json` via `pubrun.status._load_reconciliation_sidecar(run_dir)` when `run_dir` is provided and the manifest is unfinalized. Let a valid sidecar's `status` override caller `run_status`, append `"reconciliation.json"` to `evidence_sources_checked`, fill missing `exit_code` and `signal_name`, set `is_abrupt_death=True` for reconciled `"crashed"`, map `"oom_killed"` -> `"host_oom"`, `"timeout"` -> `"timeout"`, `"cancelled"`/`"preempted"` -> `"signal_abort"` at the sidecar's own confidence without duplicating `rule_id`s, and include sanitized sidecar evidence in `_eval_unknown_crash_fallback` for non-specific reasons (`"failed"`, `"node_fail"`, `"host_rebooted"`, `"process_missing"`).
2. **`src/pubrun/report/reproducibility.py` (`_assess_capture_completeness`) (E-02):** When `manifest_path` is provided and `manifest.json` is unfinalized, lazily read `reconciliation.json` via `pubrun.status._load_reconciliation_sidecar` and report the reconciled terminal status, adapter, reason, and exit code in `run_outcome_incomplete` (while still warning when a reconciled `"completed"` run left `manifest.json` unfinalized).
3. **`src/pubrun/status.py` (`_remote_lock_reconciled`, `safe_delete_run_dir`, `clean_runs`) (E-03):** Add `_remote_lock_reconciled(run_dir)` using `_load_reconciliation_sidecar(run_dir)` (never importing `pubrun.reconcile`) enforcing `ll3flk` OQ-01 Option 1 (`confidence == "high"` and non-empty `run_id` matching `.pubrun.lock` or `manifest.json`). Allow `clean_runs` and `safe_delete_run_dir` to delete a remote-locked run when `force_remote_locks=True` or `_remote_lock_reconciled(run_dir)` is `True`, emitting an inclusion note while keeping every other guard and refusal intact for `"medium"`/`"low"`, mismatched `run_id`, missing, corrupt, or symlinked sidecars.
4. **`src/pubrun/report/diagnostics.py` (`print_report`, `build_show_payload`) (E-04):** Lazily load `reconciliation.json` via `pubrun.status._load_reconciliation_sidecar(Path(manifest_path).parent)` when the manifest is unfinalized. Render `<status> (reconciled)` (with reconciled exit code when absent in manifest), a sanitized `Reconciled` summary line, and the `[CRASH ]` banner in `print_report`; expose additive `"effective_status"` and the bounded 7-key `"reconciliation"` object (or `null`, strict RFC 8259 safe) in `build_show_payload` (`mode == "run"`) without mutating `manifest` or `manifest.json`.
5. **`src/pubrun/__main__.py` (`_run_inspect`, `_run_report`) (E-05):** Pass actual reconciled `status` (never hardcoded `"crashed"`) to `diagnose_run` in both lock-only branches (`_run_inspect` and `_run_report`), avoid mislabeling lock-only reconciled `"completed"` runs as `"crashed"`, and surface sanitized reconciliation details in `_run_report`'s lock-only output.
6. **`tests/test_reconcile_consumers.py` (E-06):** Add behavioral and subprocess CLI tests covering `E-01` through `E-05`, `manifest.json` SHA-256 immutability, `pubrun.reconcile` import isolation, finalized-manifest precedence, and fail-closed deletion refusals, then run the full neighboring regression suite.

## Deferred / out of scope (with reason)

- Documentation updates for `pubrun inspect`, `pubrun show`, and `pubrun clean` reconciliation semantics are owned by child IPD `cs3zg3` (`Order 03`) so docs stay synchronized after all code changes land.
  - Carrier: cs3zg3
- Terminal User Interface (TUI) `RunDetailsView` display of `reconciliation.json` metadata is owned by child IPD `h3m06z` (`Order 02`) to keep each child IPD within right-sizing limits (`<= 8` Scope-Paths).
  - Carrier: h3m06z
- TUI `ActionsPanel._preview_prune_candidates` reconciled remote-lock parity is owned by pending plan `ll3flk` (Set `a1128-usecase`, Order 1) to keep `scycky` within its declared `Scope-Paths`.
  - Carrier: ll3flk

## Scope check

- Over-scope: none. Only reconciliation read/cleanup consumers and their behavioral tests are modified.
- Under-scope: none. Both `FUNC-01` and `FUNC-05` code paths (including lock-only `show`/`inspect`, `reproducibility.assess_run`, `run_id`-verified remote-lock cleanup, import isolation, and neighboring regression suites) are covered end-to-end.

## Required tests / validation

Run `python -m pytest tests/test_reconcile_consumers.py tests/test_reconcile_cli.py tests/test_reconcile_core.py tests/test_reconcile_slurm.py tests/test_reconcile_local.py tests/test_crash_diag.py tests/test_status.py tests/test_runtime_safety.py tests/test_reproducibility_assessment.py tests/test_structured_read_builders.py tests/test_diag_diff_cli.py -q --no-cov` and paste actual runner output.

## Spec / documentation sync

Documentation updates for `docs/cli.md`, `docs/functional_spec.md`, and `docs/hpc.md` are scheduled in sibling child IPD `cs3zg3` (`Order 03`, depending on `executed:scycky`). Overlapping plan `ll3flk` (Set `a1128-usecase`) also updates those docs if executed first.

## Open questions

None. The remote-lock deletion rule for `pubrun clean` was resolved by the human maintainer on 2026-11-29 in `.aw/records/plans/pending/20261128-a1128-usecase-01-ll3flk-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md` (`OQ-01`, Option 1: valid `high`-confidence sidecar with matching `run_id`).

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition) (as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `pytest` output from `tests/test_reconcile_consumers.py` and `tests/test_crash_diag.py` demonstrating that `diagnose_run` on a remote Slurm `oom_killed` or `timeout` run (startup `manifest.json` with `status.outcome == "running"` and valid `reconciliation.json`) returns `applicable == True`, includes `"reconciliation.json"` in `evidence_sources_checked`, emits at most one candidate per `rule_id` in `RULE_IDS` (`host_oom` / `timeout`), preserves `"medium"` confidence for `squeue`-fallback sidecars, returns `applicable == False` for a reconciled `"completed"` sidecar, ignores a stray sidecar on a finalized manifest, and leaves `manifest.json` SHA-256 unchanged (code paths: `src/pubrun/report/crash_diag.py::diagnose_run` and `src/pubrun/report/crash_diag.py::_evaluate_applicability`).
  - Observed evidence: `python3 -m pytest tests/test_reconcile_consumers.py::TestCrashDiagReconciliation tests/test_crash_diag.py -q --no-cov` -> `...................................... [100%]` / `38 passed in 0.37s` (exit 0). Verified `src/pubrun/report/crash_diag.py::diagnose_run`, `_evaluate_applicability`, `_eval_reconciliation_candidate`, and `_eval_unknown_crash_fallback` pass all 13 reconciliation cases plus 25 existing crash-diag tests with zero manifest mutations.
  - Result: pass
- [x] V-02 validates E-02
  - Required evidence: Pasted `pytest` output from `tests/test_reconcile_consumers.py` and `tests/test_reproducibility_assessment.py` demonstrating that `assess_run` on an unfinalized run with a valid `reconciliation.json` reports the reconciled terminal status, adapter, reason, and exit code in `run_outcome_incomplete` (including warning on a reconciled `"completed"` unfinalized manifest), ignores stray sidecars on finalized manifests, and leaves `manifest.json` SHA-256 unchanged (code path: `src/pubrun/report/reproducibility.py::_assess_capture_completeness`).
  - Observed evidence: `python3 -m pytest tests/test_reconcile_consumers.py::TestReproducibilityReconciliation tests/test_reproducibility_assessment.py -q --no-cov` -> `............................. [100%]` / `29 passed in 0.47s` (exit 0). Verified `src/pubrun/report/reproducibility.py::_assess_capture_completeness` emits reconciled status/adapter/reason/exit_code details on unfinalized manifests, warns on reconciled `"completed"` unfinalized manifests, ignores stray/symlinked sidecars on finalized manifests, and preserves `manifest.json` SHA-256.
  - Result: pass
- [x] V-03 validates E-03
  - Required evidence: Pasted `pytest` output from `tests/test_reconcile_consumers.py`, `tests/test_status.py`, and `tests/test_runtime_safety.py` demonstrating that `pubrun clean --status crashed --yes` and `safe_delete_run_dir` delete a remote-locked run with a valid `high`-confidence `reconciliation.json` whose `run_id` matches `.pubrun.lock` (or `manifest.json`) without `--force-remote-locks` and print the inclusion note, while refusing deletion for an unreconciled remote lock, a `"medium"` or `"low"` confidence sidecar, a missing or mismatched `run_id`, a malformed or symlinked `reconciliation.json`, and all non-bypassable guards (symlinked dir/lock, path escape, unreadable lock, active local PID) (code paths: `src/pubrun/status.py::_remote_lock_reconciled`, `src/pubrun/status.py::clean_runs`, and `src/pubrun/status.py::safe_delete_run_dir`).
  - Observed evidence: `python3 -m pytest tests/test_reconcile_consumers.py::TestCleanReconciledRemoteLocks tests/test_status.py tests/test_runtime_safety.py -q --no-cov` -> `169 passed in 11.75s` (exit 0). Verified `src/pubrun/status.py::_remote_lock_reconciled`, `safe_delete_run_dir`, and `clean_runs` delete high-confidence run_id-matched remote-locked runs with the exact inclusion note and fail closed on every medium/low/mismatched/corrupt/symlink/guard case.
  - Result: pass
- [x] V-04 validates E-04
  - Required evidence: Pasted `pytest` output from `tests/test_reconcile_consumers.py` and `tests/test_structured_read_builders.py` exercising `python -m pubrun show <run>` and `python -m pubrun show <run> --json` on a reconciled remote Slurm crash and an unreconciled run, confirming `<status> (reconciled)`, the sanitized `Reconciled` line, the `[CRASH ]` banner, `"effective_status"`, the bounded 7-key `"reconciliation"` object (or `null`), strict RFC 8259 JSON validity, and unchanged `manifest.json` SHA-256 (code paths: `src/pubrun/report/diagnostics.py::print_report` and `src/pubrun/report/diagnostics.py::build_show_payload`).
  - Observed evidence: `python3 -m pytest tests/test_reconcile_consumers.py::TestShowReconciliation tests/test_structured_read_builders.py -q --no-cov` -> `........................ [100%]` / `24 passed in 0.42s` (exit 0). Verified `src/pubrun/report/diagnostics.py::print_report` and `build_show_payload` (and `python -m pubrun show` / `show --json`) render `<status> (reconciled)`, sanitized `Reconciled` metadata, `[CRASH ]` banner, `"effective_status"`, bounded 7-key RFC 8259 `"reconciliation"` summary (or `null`), section-mode exclusion, and unchanged `manifest.json` SHA-256.
  - Result: pass
- [x] V-05 validates E-05
  - Required evidence: Pasted `pytest` output from `tests/test_reconcile_consumers.py` and `tests/test_diag_diff_cli.py` exercising `python -m pubrun inspect --last-failed --json`, `python -m pubrun inspect <run> --json`, and `python -m pubrun show <run>` on both startup-manifest and lock-only reconciled runs (including a lock-only reconciled `"completed"` run confirming `crash_diagnosis.applicable == False` and no false `CRASHED` label, plus sanitized reconciliation details in lock-only `show`) (code paths: `src/pubrun/__main__.py::_run_inspect` and `src/pubrun/__main__.py::_run_report`).
  - Observed evidence: `python3 -m pytest tests/test_reconcile_consumers.py::TestCliInspectAndLockOnlyReconciliation tests/test_diag_diff_cli.py -q --no-cov` -> `.................. [100%]` / `18 passed in 10.49s` (exit 0); also `python3 -m pytest tests/test_report_checks_bugs.py tests/test_reconcile_consumers.py -q --no-cov` -> `95 passed in 2.66s` (exit 0). Verified `src/pubrun/__main__.py::_run_inspect` and `_run_report` pass actual reconciled status, preserve unreconciled lock-only finding details, omit `[CRASH ]` and `CRASHED` labels on lock-only reconciled `"completed"` runs, and print sanitized reconciliation details in lock-only `show`.
  - Result: pass
- [x] V-06 validates E-06
  - Required evidence: Pasted full `pytest` summary output for `python -m pytest tests/test_reconcile_consumers.py tests/test_reconcile_cli.py tests/test_reconcile_core.py tests/test_reconcile_slurm.py tests/test_reconcile_local.py tests/test_crash_diag.py tests/test_status.py tests/test_runtime_safety.py tests/test_reproducibility_assessment.py tests/test_structured_read_builders.py tests/test_diag_diff_cli.py -q --no-cov` with zero failures and zero errors, including confirmation that `pubrun.reconcile` stays absent from `sys.modules` during plain `status`, `show`, `inspect`, and `clean`.
  - Observed evidence: `python3 -m pytest tests/test_reconcile_consumers.py tests/test_reconcile_cli.py tests/test_reconcile_core.py tests/test_reconcile_slurm.py tests/test_reconcile_local.py tests/test_crash_diag.py tests/test_status.py tests/test_runtime_safety.py tests/test_reproducibility_assessment.py tests/test_structured_read_builders.py tests/test_diag_diff_cli.py -q --no-cov` -> `435 passed in 34.33s` (exit 0), including `TestReconcileImportIsolation::test_plain_status_show_inspect_and_clean_never_import_reconcile` confirming `pubrun.reconcile` remains absent from `sys.modules`. Full suite `aw suite` -> `3741 passed, 1 skipped in 179.95s (0:02:59)` (exit 0). Type check `python3 -m mypy src/pubrun/report/crash_diag.py src/pubrun/report/reproducibility.py src/pubrun/report/diagnostics.py src/pubrun/status.py src/pubrun/__main__.py tests/test_reconcile_consumers.py` -> `Success: no issues found in 6 source files`.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan. Do not execute until `Status: approved` is set by a human reviewer and all blocking open questions are resolved.

Execution contract:
- Scope fence: edits are declared under `- Scope-Paths:`; any out-of-scope file modified or declared file left unmodified must be justified at finalize with `--scope-reason` or `--scope-ack`.
- Honesty rule: you MUST run every required test and check and paste the actual runner output into `Observed evidence:`; never claim tests or checks passed without running them.
- Commits and push: commit only the paths you modified via `aw commit <plan> -- <paths>`; never push without an explicit human directive.
- Lifecycle transition: once all `E-*` items are `performed` and all `V-*` items are `pass`, the plan must be finalized to `.aw/records/plans/executed/` via `aw ipd finalize`. When executed by a runner, the runner owns `aw ipd finalize`; when executed manually, the executor runs `aw ipd finalize`.
