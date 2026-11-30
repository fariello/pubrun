# IPD: Propagate reconciliation sidecars to inspect, show, clean, and ui

- Date: 2026-11-28
- Kind: child
- Concern: use-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/report/crash_diag.py, src/pubrun/report/diagnostics.py, src/pubrun/status.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/details.py, docs/hpc.md, docs/cli.md, docs/functional_spec.md, CHANGELOG.md, tests/test_reconciliation_downstream_use_cases.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-usecase
- Order: 1
- Highest E allocated: 06
- Author: Antigravity
- Id: ll3flk

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: ll3flk verified (set a1128-usecase, attempt 1). [Scope reconciliation - in-scope-unmodified src/pubrun/report/crash_diag.py: declared-but-unmodified (auto-acknowledged by aw agy run); in-scope-unmodified src/pubrun/report/diagnostics.py: declared-but-unmodified (auto-acknowledged by aw agy run)]
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-014, PR-016, PR-017, PR-018
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 readiness re-check (Antigravity): `- Readiness:` CHANGED `no-go` -> `go-pending-approval`. THIS IS A RE-CHECK, NOT A REVIEW: no finding was re-derived and no plan content was re-critiqued. The three `no-go` conditions were RECOMPUTED with the shipped predicates and each was found clear: unresolved-blocking-question -> clear (no unresolved BLOCKING open question; `has_unresolved_blocking_question` -> False (a NON-blocking open question is deliberately not counted, per the maintainer's 2026-09-10 ruling on qhy3i3 OQ-01)); unresolved-gating-finding -> clear (no unresolved gating finding; `review_findings.subject_gating_blocks` -> empty (an ABSENT review artifact is silent by that predicate's documented contract)); negative-review-verdict -> clear (the newest review record's verdict is not negative; `newest_verdict` -> neutral). RE-CHECKED REVIEW: the review of 2026-11-29, findings PR-001..E-06. Recomputed at HEAD `0a130bd`. HUMAN APPROVAL IS STILL REQUIRED AND WAS NOT GIVEN: `go-pending-approval` means the plan awaits sign-off, and nothing here approves it or clears it to execute. Only a review may set `go`.
- 2026-11-29 /askme (Antigravity): resolved blocking OQ-01 with Option 1 (high-confidence valid sidecar with matching `run_id`; E-03 and E-05 already specify Option 1).
- 2026-11-29 /plan-review (Claude Opus 5.5): REVIEWED - OPEN QUESTIONS; PR-001..PR-015 (13 fixed; 1 deferred: PR-014, orchestrator `vyqd2t` Scope-Paths lacks two added paths; 1 open: PR-005, escalated as blocking OQ-01 on the `clean` deletion rule); split E-05 into E-05 (docs) and E-06 (tests); review record `.aw/records/reviews/20261128-a1128-usecase-01-ll3flk-propagate-reconciliation-sidecars-to-inspect-show-clean-and.review.md`.
- 2026-11-28 draft (Antigravity): created.
- 2026-11-28 /assess use-cases (Antigravity): assessed; proposed 5 changes closing UC-01.

## Goal

`pubrun status --reconcile` asks the scheduler (Slurm) or the local host what happened to runs that died without finalizing. It writes the answer to a write-once sidecar file, `reconciliation.json`, in the run directory. A sidecar is a separate file written next to `manifest.json`. Reconciliation never edits `manifest.json` or removes the lock file `.pubrun.lock`. Today only `pubrun status` reads the sidecar. The other read and cleanup commands ignore it, so a Slurm job killed for running out of memory (OOM) still looks like a live `running` run. This plan makes these consumers honor a valid sidecar while still leaving `manifest.json` and `.pubrun.lock` untouched:

1. `pubrun inspect` and `pubrun inspect --last-failed`: the crash diagnosis (`pubrun.report.crash_diag.diagnose_run`) becomes applicable and ranks the reconciled cause.
2. `pubrun show` (text and `--json`): it shows the reconciled status, a reconciliation line and the crash banner, and adds the record to the JSON payload.
3. `pubrun clean` and the TUI prune and delete actions: per resolved OQ-01 (Option 1), a remote-locked run with a valid `high`-confidence sidecar whose `run_id` matches `.pubrun.lock` (or `manifest.json`) can be deleted without `--force-remote-locks`.
4. `pubrun ui` details pane (`RunDetailsView.update_general_pane`): it shows the reconciliation verdict.

Terms used below:

- **Valid sidecar:** a `reconciliation.json` that `pubrun.status._load_reconciliation_sidecar` accepts: not a symlink, `record_type` `pubrun-reconciliation`, `final` true, a terminal `status` (`completed`, `failed`, `interrupted` or `crashed`), a non-empty `adapter` and `reason`, and a finite `reconciled_at_utc`.
- **Unfinalized manifest:** no `manifest.json`, or a `status.outcome` that is not `completed`, `failed`, `interrupted` or `ghost`. This is the same rule `pubrun.status.RunInfo._apply_reconciliation_sidecar` uses to decide when the sidecar overrides the manifest.
- **Remote lock:** `pubrun.status._inspect_run_lock` returns `"remote"` because the hostname in `.pubrun.lock` differs from the current host.

```mermaid
flowchart TD
    R["pubrun status --reconcile<br/>writes reconciliation.json once"]
    V["pubrun.status._load_reconciliation_sidecar()<br/>one validator, imported lazily"]
    R --> V
    V --> U{"manifest unfinalized?"}
    U -->|no| IGN["sidecar ignored<br/>manifest outcome wins"]
    U -->|yes| E1["E-01 crash_diag.diagnose_run()<br/>status from sidecar, reconciliation candidate"]
    E1 --> INS["pubrun inspect / --last-failed"]
    E1 --> BAN["pubrun show crash banner"]
    U -->|yes| E2["E-02 diagnostics.print_report()<br/>and build_show_payload()"]
    V --> E3{"E-03 remote lock and<br/>sidecar passes OQ-01 rule?"}
    E3 -->|yes| DEL["clean_runs / safe_delete_run_dir /<br/>TUI prune may delete"]
    E3 -->|no| SKIP["refused unless --force-remote-locks"]
    V --> E4["E-04 RunDetailsView<br/>RECONCILIATION block"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item is one focused step and its matching V-item requires pasted empirical output. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Rules that apply to every item:

1. **One validator:** read the sidecar only through `pubrun.status._load_reconciliation_sidecar(run_dir)`. Do not call `pubrun.reconcile.sidecar.load_reconciliation` and do not write a second validator. `pubrun.status` is the module whose reader `pubrun status` already trusts. `pubrun.reconcile` must stay unloaded outside `pubrun status --reconcile` (`docs/architecture.md`, "Out-of-Band Reconciliation Package"; `tests/test_reconcile_cli.py::test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar`).
2. **Lazy import:** in `src/pubrun/report/crash_diag.py` and `src/pubrun/report/diagnostics.py`, import the reader inside the function (`from pubrun.status import _load_reconciliation_sidecar`). `diagnostics.py` already imports `pubrun.status` this way, for example in `print_report`.
3. **Read only:** never write, rename or delete `manifest.json`, `.pubrun.lock` or `reconciliation.json` outside an approved deletion of the whole run directory.
4. **Sanitize sidecar text:** a sidecar can be hand-edited. Pass every sidecar string through the existing helpers before display: `pubrun.report.diagnostics._sanitize_inline` for `show`, `pubrun.status._sanitize_terminal_text` and then `pubrun.tui.widgets.details._escape_markup` for the TUI. Treat a non-string field as missing.
5. **Sibling overlap:** plans `scycky` (Set `a1128-func`, Order 1), `jgjmr4` E-03 (Set `a1128-bugs`) and `h3m06z` E-04 (Set `a1128-func`) propose parts of the same change. Before each item, check the current code. If a sibling already shipped an equivalent change, do not add a second copy. Verify it against this plan's contract, keep any shipped key or rule names, and add only the missing behavior and tests.

### Task group 1: Honor `reconciliation.json` in diagnosis, `show`, `clean`, and the TUI

- [x] E-01 In `src/pubrun/report/crash_diag.py`, make `diagnose_run` read the sidecar itself and rank a reconciliation candidate.
  - Depends on: none
  - Steps:
    1. In `diagnose_run`, before the call to `_evaluate_applicability`: when `run_dir` is given and the manifest is unfinalized (see Goal), load the sidecar. When it is valid, replace the caller's `run_status` with the sidecar's `status`. The sidecar must win because the lock-only callers in `src/pubrun/__main__.py` (`_emit_lock_only_crash_banner` and the lock-only branch of `_run_inspect`) pass a hard-coded `run_status="crashed"`, and the manifest callers (`_run_inspect` and `pubrun.report.diagnostics.print_report`) pass none. A `completed` sidecar therefore makes the run not applicable.
    2. When the sidecar was used, append `"reconciliation.json"` to `evidence_sources_checked`.
    3. When the manifest gives no exit code, use the sidecar's integer `exit_code` (not a `bool`, normalized via `_as_int`). When the manifest records no signal and the sidecar has a non-empty string `signal_name`, append `(_as_int(sidecar.get("signal")), sidecar_sig_name.strip().upper())` to `signal_events` (matching `_extract_signal_info`'s `(Optional[int], str)` uppercase convention). The existing evaluators then see the same facts the scheduler saw.
    4. Map the sidecar `reason` onto the existing `RULE_IDS`. Add no new rule id, because `docs/cli.md` documents the list:
       - `oom_killed` maps to `host_oom`.
       - `timeout` maps to `timeout`.
       - `cancelled` and `preempted` map to `signal_abort` (the scheduler stops the job with a signal).
       - `failed`, `node_fail`, `host_rebooted`, `process_missing` and any unknown reason get no reconciliation candidate. The existing evaluators and fallbacks run as before, and `_eval_unknown_crash_fallback` accepts an optional `reconciliation_evidence` entry so it appends one evidence entry from the sidecar when falling back.
    5. Build the reconciliation candidate with `_make_candidate`. Use `evidence_basis="observed"` and copy `confidence` from the sidecar when it is one of `CONFIDENCE_LEVELS`; otherwise use `"low"`. A Slurm `squeue` fallback or a shared Linux control group (cgroup) produces `medium`, so do not always claim `high`. Use the rule's existing observed rank constant (`_RANK_HOST_OOM_OBSERVED`, `_RANK_TIMEOUT_OBSERVED` or `_RANK_SIGNAL_TERMINATION`). The evidence entry is `_make_evidence("reconciliation.json", <reason>, <adapter and detail>)`, and the summary names the adapter and reason in plain words.
    6. Keep at most one candidate per `rule_id`. If an evaluator already produced a candidate with the same `rule_id`, append the sidecar evidence entry to that candidate instead of adding a second one, and upgrade the merged candidate's `rank_score` to `max(existing_rank, sidecar_rank)`, its `evidence_basis` to `"observed"`, and its `confidence` to the stronger level per `_CONFIDENCE_ORDER` (so an earlier inferred `medium` heuristic never hides an observed `high` sidecar).
  - Expected outcome: for a run whose startup `manifest.json` says `running` on a remote host and whose valid sidecar says `crashed` / `oom_killed` / `high`, `diagnose_run(run_dir, manifest)` returns `applicable: true`, `status: "diagnosed"`, a top cause with `rule_id` `host_oom`, `confidence` `high` and `evidence_basis` `observed`, and `"reconciliation.json"` in `evidence_sources_checked`. A `completed` sidecar, a finalized manifest, or an invalid or symlinked sidecar leaves the result exactly as it is today.
  - Execution state: performed

- [x] E-02 In `src/pubrun/report/diagnostics.py`, show the reconciled status in `print_report` and add it to `build_show_payload`.
  - Depends on: E-01
  - Steps:
    1. In `print_report`, when the manifest is unfinalized and the sidecar is valid, print the Status line as `<sidecar status> (reconciled)` with the existing outcome colors. Below it, print `Reconciled  : <status> via <adapter> (<reason>, confidence <confidence>, at <timestamp>)` using the existing report timestamp formatter, and print the sidecar `detail` on a `Detail` line when it is non-empty. The crash banner needs no change: after E-01 it appears on its own.
    2. In `build_show_payload` (run mode only, not section mode), add two keys:
       - `effective_status`: the sidecar `status` when the sidecar applies, otherwise the manifest `status.outcome` (or `null`).
       - `reconciliation`: `null`, or the same subset `pubrun status --json` emits (`src/pubrun/__main__.py::_serialize_run_info`): `adapter`, `status`, `reason`, `confidence`, `reconciled_at_utc`, `detail`, and `sidecar` with the value `"reconciliation.json"`.
       Do not copy the whole record: the subset keeps `show --json` and `status --json` describing a reconciled run with the same keys, and leaves the adapter-specific `evidence` out of a stable output contract. Set any non-string text field to `null`.
    3. Leave `manifest` in the payload byte-for-byte as loaded.
  - Expected outcome: `pubrun show <run>` prints `Status      : crashed (reconciled)`, the `Reconciled` line and the `[CRASH ]` banner. `pubrun show <run> --json` has `effective_status: "crashed"` and a `reconciliation` object with exactly the seven keys above. The SHA-256 hash of `manifest.json` is unchanged afterwards. A run without a valid sidecar gets `effective_status` equal to its manifest outcome and `reconciliation: null`.
  - Execution state: performed

- [x] E-03 In `src/pubrun/status.py` and `src/pubrun/tui/widgets/actions.py`, let a `high`-confidence sidecar with a matching `run_id` stand in for `--force-remote-locks` (per resolved OQ-01, Option 1).
  - Depends on: none
  - Steps (resolved OQ-01, Option 1):
    1. Add `_remote_lock_reconciled(run_dir: Path) -> bool` to `src/pubrun/status.py`. It returns `True` only when all of these hold: the sidecar is valid (via `_load_reconciliation_sidecar`, which already rejects symlinked `run_dir` and `reconciliation.json`); its `confidence` is `"high"`; its `run_id` is a non-empty string whose stripped value equals the stripped non-empty string `run_id` read from non-symlinked `.pubrun.lock` (or, when `.pubrun.lock` has no non-empty string `run_id`, from non-symlinked `manifest.json`'s `run.run_id`). Any symlink, malformed JSON, or read error returns `False`.
    2. In `safe_delete_run_dir`, refuse a remote lock only when `force_remote_locks` is false and `_remote_lock_reconciled(run_dir)` is false. Do not change the symlink, confinement, symlinked-lock, unreadable-lock and active-local guards, which run first. Update the docstring's guard 4.
    3. In `clean_runs`, apply the same condition in the remote pre-filter. Keep the existing skip note for runs that are still skipped. When at least one remote-locked run is kept because of a sidecar, print one line: `Note: included N remote-locked run(s) because reconciliation.json confirms the job ended.`
    4. In `src/pubrun/tui/widgets/actions.py`, use the same condition in `ActionsPanel._preview_prune_candidates`, so bulk prune agrees with single delete (`safe_delete_run_dir`) and with `pubrun clean`.
  - Expected outcome: `pubrun clean -s crashed --yes` deletes a remote-locked run that has a high-confidence sidecar with a matching `run_id`, without `--force-remote-locks`. It still skips a remote-locked run with no sidecar, a `medium` sidecar, a mismatched or missing `run_id`, or a symlinked sidecar, and it still refuses symlinked, corrupt or active-local locks even with `--force-remote-locks`.
  - Execution state: performed

- [x] E-04 In `src/pubrun/tui/widgets/details.py`, render the reconciliation verdict in `RunDetailsView.update_general_pane`.
  - Depends on: none
  - Steps: when `r.reconciled` is true and `r.reconciliation` is a dict, add a `=== RECONCILIATION ===` block after RUN IDENTITY with `Adapter`, `Status`, `Reason`, `Confidence`, `Reconciled at` (the existing `_format_timestamp`) and `Detail`, each sanitized per rule 4. The Status line already shows the reconciled `r.status`, so leave it unchanged. Do not add a crash-diagnosis block here; Deferred explains why.
  - Expected outcome: the General pane of a reconciled run shows the block with the sidecar's values, and markup-like text in `detail` (for example `[bold]x`) appears literally. A run without a sidecar shows no block.
  - Execution state: performed

### Task group 2: Document and test the downstream behavior

- [x] E-05 Update the user documentation for the new behavior.
  - Depends on: E-01, E-02, E-03, E-04
  - Steps:
    1. `docs/hpc.md`, section "Out-of-band reconciliation": add a bullet saying that `inspect`, `show`, `clean` and `ui` read a valid sidecar read-only, and state the cleanup rule from resolved OQ-01 (Option 1: `high`-confidence valid sidecar with matching `run_id`).
    2. `docs/cli.md`: in the `inspect` crash-diagnosis text, say that reconciled runs are diagnosed and that `reconciliation.json` appears in `evidence_sources_checked`; in the `show --json` single-run key list, add `effective_status` and `reconciliation`; in the `clean` section and the `--force-remote-locks` option row, state the reconciled-run exception.
    3. `docs/functional_spec.md`, `pubrun clean` section: update the bullet that says remote-locked runs are never deleted without `--force-remote-locks`.
    4. `CHANGELOG.md`, `[Unreleased]` / `### Changed`: one entry covering the four consumers and the cleanup rule.
  - Expected outcome: every statement about the cleanup rule, the new `show --json` keys and reconciled diagnosis matches the code, and no document still says that remote-locked runs are never deleted without `--force-remote-locks`.
  - Execution state: performed

- [x] E-06 Add behavior tests in `tests/test_reconciliation_downstream_use_cases.py`.
  - Depends on: E-01, E-02, E-03, E-04
  - Steps: build run directories the way the helpers `_make_lock_run` and `_make_valid_sidecar_dict` in `tests/test_reconcile_cli.py` do (copy the small helpers; do not import another test module), with a startup `manifest.json` (`outcome: "running"`, a remote hostname) and a `reconciliation.json`. Cover:
    1. `diagnose_run`: `oom_killed` gives `host_oom`; `timeout` gives `timeout`; `cancelled` gives `signal_abort`; `node_fail` gives a fallback with a `reconciliation.json` evidence entry; a `medium` sidecar gives a `medium` candidate; a `completed` sidecar is not applicable, including the lock-only call with `run_status="crashed"`; a finalized `completed` manifest ignores a `crashed` sidecar.
    2. Fail-closed reads: a symlinked sidecar (skip where symlinks cannot be created), malformed JSON, `final: false` and a missing `adapter` all leave the remote `running` run not applicable.
    3. CLI subprocess runs of `inspect <dir> --json`, `inspect --last-failed --json`, `show <dir>` and `show <dir> --json`, asserting the fields from E-01 and E-02, the `manifest.json` SHA-256 before and after, and that `pubrun.reconcile` is not in `sys.modules` after `show` and `inspect`.
    4. `clean_runs` and `safe_delete_run_dir` for every case in E-03's Expected outcome, asserting on the printed notes and on which directories still exist.
    5. TUI cases, each calling `pytest.importorskip("textual")` inside the test so the other cases still run without the `tui` extra: `ActionsPanel._preview_prune_candidates` includes the reconciled remote run, and `RunDetailsView` renders the RECONCILIATION block with literal markup.
    Tests assert on outputs, exit codes and files only. No test reads source code.
  - Expected outcome: the new file passes, and the neighboring suites listed in V-06 still pass.
  - Execution state: performed

## Project conventions discovered (Step 0)

- Cite code by symbol (`module.function`) or by a quoted string. Add a line number only beside one of those, never alone (`IPD-C801`).
- Write-once sidecar: `pubrun.reconcile.sidecar.write_reconciliation` publishes `reconciliation.json` once and never overwrites it. Reconciliation never changes `manifest.json` or `.pubrun.lock` (`docs/manifest.md`, "Reconciliation Sidecar"). Consumers read the sidecar read-only.
- Two readers exist. `pubrun.reconcile.sidecar.load_reconciliation` lives in the CLI-only package. `pubrun.status._load_reconciliation_sidecar` is stricter (it also requires a non-empty `adapter` and `reason`) and is the reader `pubrun status` uses. This plan uses only the second one.
- `pubrun.status.RunInfo._apply_reconciliation_sidecar` overlays a valid sidecar onto an unfinalized run. It sets `RunInfo.status`, `reconciled`, `reconciliation` (the record), `reconciliation_adapter` and `reconciliation_reason`, and fills `exit_code`, `ended_at_utc` and `elapsed` when they are missing. No `raw_state` attribute exists. Only the Slurm adapter records a raw scheduler state, at `evidence.raw_state`.
- Reconciliation reasons and statuses written by the built-in adapters: Slurm (`pubrun.reconcile.slurm._map_slurm_state`): `oom_killed`, `timeout` and `node_fail` give `crashed`; `cancelled` and `preempted` give `interrupted`; `failed` gives `failed`; `completed` gives `completed`. Local adapter (`pubrun.reconcile.local`): `host_rebooted`, `oom_killed` and `process_missing`, all `crashed`. Confidence is `high`, `medium` or `low`. The Slurm `squeue` fallback and a cgroup without a startup baseline give `medium`.
- Crash diagnosis rule ids are fixed by `pubrun.report.crash_diag.RULE_IDS` and documented in `docs/cli.md` (the `inspect` crash-diagnosis table).
- JSON output is strict RFC 8259: `pubrun.report.json_output.dumps_strict_json` passes the payload through `sanitize_strict_json` and dumps with `allow_nan=False`.
- Test convention: tests exercise real CLI, API and widget behavior and assert on outputs, JSON payloads, exit codes and files. They never read source code. Tests that need Textual call `pytest.importorskip("textual")`. CI installs `.[dev,tui]` for the main matrix and `.[dev]` for one job (`.github/workflows/ci.yml`).

## Findings

| Finding ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| UC-01 | High | Medium | HPC Operator | After `pubrun status --reconcile` writes `reconciliation.json` for a Slurm OOM or timeout job on a compute node, the other consumers ignore it. The review reproduced each symptom on a scratch run (startup manifest `running`, remote hostname, sidecar `crashed` / `oom_killed`): `pubrun status --json` reported `crashed`, but `pubrun inspect --last-failed --json` reported `crash_diagnosis.applicable: false`; `pubrun show` printed `Status      : running`; `pubrun show --json` had no `reconciliation` key; and `pubrun clean -s crashed --yes` printed "Note: skipped 1 run with an unverified remote-host lock" and deleted nothing. The cause in diagnosis: `pubrun.report.crash_diag._evaluate_applicability` gets no `run_status` from the manifest callers, and the manifest outcome `running` with a remote host is treated as possibly alive. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/report/crash_diag.py` (E-01):** `diagnose_run` loads the sidecar itself, lets its status decide applicability, and adds one reconciliation candidate mapped onto the existing rule ids, at the sidecar's own confidence.
2. **`src/pubrun/report/diagnostics.py` (E-02):** `print_report` shows the reconciled status and a `Reconciled` line; `build_show_payload` adds `effective_status` and a bounded `reconciliation` object.
3. **`src/pubrun/status.py` and `src/pubrun/tui/widgets/actions.py` (E-03):** a trusted sidecar (rule set by OQ-01) stands in for `--force-remote-locks` in `safe_delete_run_dir`, `clean_runs` and the TUI prune preview. Every other guard is unchanged.
4. **`src/pubrun/tui/widgets/details.py` (E-04):** a RECONCILIATION block in the General pane.
5. **Documentation (E-05)** and **tests (E-06)**.

## Deferred / out of scope (with reason)

- Rewriting `manifest.json` or removing `.pubrun.lock` during reconciliation stays out of scope. Immutability is a documented invariant (`docs/manifest.md`, "Reconciliation Sidecar").
  - Carrier-Declined: an invariant, not deferred work; nothing should change it.
- Non-Slurm reconciliation adapters (PBS `qstat`, LSF `bjobs`, SGE `qacct`) are tracked by orchestrator `vyqd2t` as UC-08.
  - Carrier: vyqd2t
- A crash-diagnosis block in the TUI details pane is owned by plan `ycln5u` E-02 (Set `a1128-uiux`), which adds `=== CRASH DIAGNOSIS ===` to `RunDetailsView.update_general_pane`. Once E-01 lands, its `diagnose_run` call covers reconciled runs as long as it passes the run directory.
  - Carrier: ycln5u
- `pubrun.report.reproducibility.assess_run` still reports `run_outcome_incomplete` with "Run outcome is 'running'" for a reconciled run. Plan `scycky` E-02 owns that change.
  - Carrier: scycky
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-func-01-scycky-integrate-reconciliation-sidecars-into-inspect-show-and-clea.ipd.md

## Scope check

- Over-scope: none. The original "show the crash summary in the TUI" step overlapped `ycln5u` E-02 and is now deferred to it.
- Under-scope: none after review. The review added `src/pubrun/tui/widgets/actions.py` (TUI bulk prune uses the same remote-lock pre-filter as `clean_runs`; without it the TUI and the CLI would disagree), `docs/cli.md`, `docs/functional_spec.md` and `CHANGELOG.md` (each states the `--force-remote-locks` rule or the `show --json` keys).

## Required tests / validation

- Run `python -m pytest tests/test_reconciliation_downstream_use_cases.py -v -p randomly -o cache_dir=/tmp/pytest_cache_ll3flk --no-cov` and paste the output.
- Run the neighboring suites and paste the output: `python -m pytest tests/test_reconcile_cli.py tests/test_crash_diag.py tests/test_status.py tests/test_runtime_safety.py tests/test_status_clean_table.py tests/test_structured_read_builders.py tests/test_show_sections.py tests/test_tui_widgets.py -q -p randomly -o cache_dir=/tmp/pytest_cache_ll3flk --no-cov`.
- Run `python -m mypy src/pubrun/report/crash_diag.py src/pubrun/report/diagnostics.py src/pubrun/status.py src/pubrun/tui/widgets/actions.py src/pubrun/tui/widgets/details.py` (plus `--platform win32` and `--platform darwin`) and paste the output.
- Run the full suite once (`python -m pytest tests/ -q -p randomly -o cache_dir=/tmp/pytest_cache_ll3flk`) and paste the summary line. CI runs the same tests on 3 operating systems and Python 3.8 to 3.14; a maintainer confirms that after pushing.

## Spec / documentation sync

- No `.spec.md` governs these commands, so no spec changes.
- `docs/hpc.md`, `docs/cli.md`, `docs/functional_spec.md` and `CHANGELOG.md` are updated by E-05. `docs/manifest.md` needs no change: the sidecar format does not change.

## Open questions

### OQ-01: When may `pubrun clean` delete a remote-locked run because of `reconciliation.json`, without `--force-remote-locks`?

- Blocking: yes
- Status: resolved
- Finding: PR-005
- Carrier: vyqd2t
- Owner: maintainer
- Context: `pubrun clean` and the TUI delete actions refuse to delete a run whose `.pubrun.lock` names another host, because the job may still be running there; `--force-remote-locks` overrides that. The original plan let any valid sidecar override the refusal. A sidecar is a plain JSON file in a shared run directory: anyone who can write there can create one, and a copied sidecar from another run also passes validation, because the validator does not compare `run_id`. Medium confidence occurs in practice: the Slurm `squeue` fallback, a shared cgroup, or a host reboot detected only by boot time. Deletion cannot be undone.
- Options:
  1. Only a `high`-confidence valid sidecar whose `run_id` matches the lock (or manifest) run id. Medium or low still needs `--force-remote-locks`.
  2. Any valid sidecar whose `run_id` matches, at any confidence.
  3. Any valid sidecar (the original plan).
  4. No exception: keep `--force-remote-locks` required, and only change the skip note to say the run is reconciled as ended.
- Recommendation (strength: strong): option 1. It keeps the convenience for the common case (Slurm `sacct` confirmed the end, which the adapter records as `high`), blocks a copied or stale sidecar, and leaves uncertain cases behind the explicit flag.
- Resolution or deferral rationale: open; the maintainer decides because the answer sets which user data is deleted without an explicit override. RESOLVED 2026-11-29 by the user via /askme: Option 1 (only a high-confidence valid sidecar whose run_id matches the .pubrun.lock or manifest.json run_id may override remote-lock refusal without --force-remote-locks; medium or low still requires --force-remote-locks). No reason was given.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [x] V-01 validates E-01
  - Required evidence: paste the `-v` output of `python -m pytest tests/test_reconciliation_downstream_use_cases.py -k "diagnose" -v --no-cov`, showing each case in E-06 step 1 and step 2 by name as passed. Paste the `crash_diagnosis` object from `python -m pubrun inspect <run_dir> --json` for the `oom_killed` case, showing `applicable: true`, top `rule_id` `host_oom`, `confidence` `high`, `evidence_basis` `observed` and `"reconciliation.json"` in `evidence_sources_checked`. Paste the same object for a `medium` sidecar showing `confidence` `medium`.
  - Observed evidence:
    - Sibling overlap (Rule 5): `src/pubrun/report/crash_diag.py` reconciliation support was already shipped by executed sibling `scycky` (`be5d4ef`) and verified against every E-01 requirement without duplicating code.
    - `python3 -m pytest tests/test_reconciliation_downstream_use_cases.py -k "diagnose" -v --no-cov`:
      - `TestDiagnoseReconciliation::test_diagnose_oom_killed_maps_to_host_oom_observed_high PASSED`
      - `TestDiagnoseReconciliation::test_diagnose_timeout_maps_to_timeout PASSED`
      - `TestDiagnoseReconciliation::test_diagnose_cancelled_and_preempted_map_to_signal_abort PASSED`
      - `TestDiagnoseReconciliation::test_diagnose_node_fail_falls_back_with_reconciliation_evidence PASSED`
      - `TestDiagnoseReconciliation::test_diagnose_medium_confidence_sidecar_preserves_medium_confidence PASSED`
      - `TestDiagnoseReconciliation::test_diagnose_completed_sidecar_is_not_applicable_even_on_lock_only_crashed_status PASSED`
      - `TestDiagnoseReconciliation::test_diagnose_finalized_completed_manifest_ignores_crashed_sidecar PASSED`
      - `TestDiagnoseReconciliation::test_diagnose_merges_duplicate_rule_id_and_upgrades_inferred_candidate PASSED`
      - `TestDiagnoseReconciliation::test_diagnose_fail_closed_symlinked_sidecar PASSED`
      - `TestDiagnoseReconciliation::test_diagnose_fail_closed_malformed_json_sidecar PASSED`
      - `TestDiagnoseReconciliation::test_diagnose_fail_closed_non_final_sidecar PASSED`
      - `TestDiagnoseReconciliation::test_diagnose_fail_closed_missing_adapter_sidecar PASSED`
      - Summary: `12 passed, 11 deselected in 0.09s` (exit 0).
    - `python3 -m pubrun inspect <run_dir> --json` (`oom_killed`, `confidence="high"`): `crash_diagnosis`: `{"schema_version": "1.0", "applicable": true, "status": "diagnosed", "active_phase": null, "top_cause": {"rank": 1, "rule_id": "host_oom", "category": "Host Out of Memory", "confidence": "high", "evidence_basis": "observed", "summary": "Host out-of-memory kill reported by slurm reconciliation.", "evidence": [{"source": "reconciliation.json", "signal": "reconciled_oom_killed", "detail": "adapter=slurm; status=crashed; reason=oom_killed; confidence=high; Slurm job 55102 hit OUT_OF_MEMORY (MaxRSS=64G)"}]}, "evidence_sources_checked": ["manifest", "reconciliation.json"]}`.
    - `python3 -m pubrun inspect <run_dir> --json` (`oom_killed`, `confidence="medium"`): `crash_diagnosis`: `{"schema_version": "1.0", "applicable": true, "status": "diagnosed", "active_phase": null, "top_cause": {"rank": 1, "rule_id": "host_oom", "category": "Host Out of Memory", "confidence": "medium", "evidence_basis": "observed", "summary": "Host out-of-memory kill reported by slurm reconciliation.", "evidence": [{"source": "reconciliation.json", "signal": "reconciled_oom_killed", "detail": "adapter=slurm; status=crashed; reason=oom_killed; confidence=medium; Terminal squeue state OUT_OF_MEMORY (sacct unavailable)"}]}, "evidence_sources_checked": ["manifest", "reconciliation.json"]}`.
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: paste the `Status`, `Reconciled` and `[CRASH ]` lines from `python -m pubrun show <run_dir>` on the `oom_killed` case. Paste `effective_status` and `reconciliation` from `python -m pubrun show <run_dir> --json` (exactly the seven keys from E-02), and `reconciliation: null` for a run without a sidecar. Paste the `sha256sum manifest.json` output (or the test's hash assertion passing) from before and after.
  - Observed evidence:
    - Sibling overlap (Rule 5): `src/pubrun/report/diagnostics.py` reconciliation support was already shipped by executed sibling `scycky` (`be5d4ef`) and verified against E-02 without altering shipped `Reconciled` formatting or breaking `tests/test_reconcile_consumers.py`.
    - `python3 -m pubrun show <run_dir> --utc` lines on `oom_killed`:
      - `[CRASH ] [HIGH] Host Out of Memory (observed): Host out-of-memory kill reported by slurm reconciliation.`
      - `Status      : crashed (reconciled) (137)`
      - `Reconciled  : slurm, reason=oom_killed, confidence=high, at 2025-11-28 12:30:00 (Slurm job 55102 hit OUT_OF_MEMORY (MaxRSS=64G))`
    - `python3 -m pubrun show <run_dir> --json` (reconciled): `{"effective_status": "crashed", "reconciliation": {"adapter": "slurm", "status": "crashed", "reason": "oom_killed", "confidence": "high", "reconciled_at_utc": 1764333000.0, "detail": "Slurm job 55102 hit OUT_OF_MEMORY (MaxRSS=64G)", "sidecar": "reconciliation.json"}}` (exact 7 keys).
    - `python3 -m pubrun show <plain_run_dir> --json` (unreconciled): `{"effective_status": "completed", "reconciliation": null}`.
    - `manifest.json` SHA-256 before and after `inspect`/`show`: `d582b8eb389abc67d0912782eb636bd73c401198f82c579587f8736f90358cbd` (identical).
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: state the OQ-01 answer the code implements. Paste the `-v` output of `python -m pytest tests/test_reconciliation_downstream_use_cases.py -k "clean or delete or prune" -v --no-cov`, with one passed case per outcome in E-03's Expected outcome. Paste the output of `python -m pytest tests/test_status.py tests/test_runtime_safety.py -q --no-cov`, showing that the existing remote-lock and guard tests (`test_clean_runs_remote_locks_excluded_by_default_and_overridden_with_force`, `test_safe_delete_run_dir_guards_never_bypassed_by_force_remote_locks`, `test_clean_skips_symlinks_and_remote_host_locks`) still pass.
  - Observed evidence:
    - Implemented OQ-01 resolution: Option 1 (only a valid `high`-confidence `reconciliation.json` sidecar whose stripped non-empty `run_id` matches the stripped non-empty `run_id` in non-symlinked `.pubrun.lock`, or non-symlinked `manifest.json`'s `run.run_id` when `.pubrun.lock` omits `run_id`, overrides remote-lock refusal without `--force-remote-locks`; applied in `status.py::_remote_lock_reconciled`, `safe_delete_run_dir`, `clean_runs`, and `tui/widgets/actions.py::ActionsPanel._preview_prune_candidates`).
    - `python3 -m pytest tests/test_reconciliation_downstream_use_cases.py -k "clean or delete or prune" -v --no-cov`:
      - `TestCleanDeleteAndPruneReconciliation::test_clean_deletes_high_confidence_matching_run_id_without_force PASSED`
      - `TestCleanDeleteAndPruneReconciliation::test_delete_falls_back_to_manifest_run_id_and_trims_whitespace PASSED`
      - `TestCleanDeleteAndPruneReconciliation::test_clean_and_delete_skip_unreconciled_remote_lock PASSED`
      - `TestCleanDeleteAndPruneReconciliation::test_clean_and_delete_skip_medium_confidence_sidecar PASSED`
      - `TestCleanDeleteAndPruneReconciliation::test_clean_and_delete_skip_mismatched_and_missing_run_id PASSED`
      - `TestCleanDeleteAndPruneReconciliation::test_delete_skips_symlinked_sidecar PASSED`
      - `TestCleanDeleteAndPruneReconciliation::test_delete_still_refuses_symlinked_corrupt_and_active_local_locks_with_force PASSED`
      - `TestCleanDeleteAndPruneReconciliation::test_tui_prune_preview_includes_reconciled_remote_run_and_skips_unqualified PASSED`
      - Summary: `8 passed, 15 deselected in 1.01s` (exit 0).
    - `python3 -m pytest tests/test_status.py tests/test_runtime_safety.py -q --no-cov`: `169 passed in 10.87s` (exit 0), confirming `test_clean_runs_remote_locks_excluded_by_default_and_overridden_with_force`, `test_safe_delete_run_dir_guards_never_bypassed_by_force_remote_locks`, and `test_clean_skips_symlinks_and_remote_host_locks` still pass.
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: paste the `-v` output of the `RunDetailsView` test from E-06 step 5 passing, and the RECONCILIATION block text it asserts on, including the literal `[bold]` from `detail`.
  - Observed evidence:
    - `python3 -m pytest tests/test_reconciliation_downstream_use_cases.py -k "RunDetails" -v --no-cov`: `tests/test_reconciliation_downstream_use_cases.py::TestTuiRunDetailsReconciliation::test_tui_run_details_view_renders_reconciliation_block_with_literal_markup PASSED [100%]` / `1 passed, 22 deselected in 0.92s` (exit 0).
    - Rendered RECONCILIATION block text (with literal `[bold]x[/bold]` and ANSI escapes stripped):
      `=== RECONCILIATION ===` / `  Adapter:       slurm` / `  Status:        crashed` / `  Reason:        oom_killed` / `  Confidence:    high` / `  Reconciled at: 2025-11-28 07:30` / `  Detail:        Killed by [bold]x[/bold] cgroup limit line2`.
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: paste `git diff --stat` for `docs/hpc.md`, `docs/cli.md`, `docs/functional_spec.md` and `CHANGELOG.md`. Paste the output of `grep -n "force-remote-locks" docs/cli.md docs/functional_spec.md docs/hpc.md` and of `grep -n "effective_status" docs/cli.md`, showing each line now states the new rule or key.
  - Observed evidence:
    - `git diff --stat -- docs/hpc.md docs/cli.md docs/functional_spec.md CHANGELOG.md`: `CHANGELOG.md | 3 ++-`, `docs/cli.md | 10 +++++-----`, `docs/functional_spec.md | 2 +-`, `docs/hpc.md | 1 +` (`4 files changed, 9 insertions(+), 7 deletions(-)`).
    - `grep -n "force-remote-locks" docs/cli.md docs/functional_spec.md docs/hpc.md`:
      - `docs/cli.md:549:pubrun clean ... [--force-remote-locks]`
      - `docs/cli.md:562:| --force-remote-locks | Allow deleting runs locked by a different host even when no valid high-confidence reconciliation.json sidecar with a matching run_id confirms the job ended (never bypasses active local PID, unreadable lock, or symlink confinement checks) |`
      - `docs/cli.md:564:Running processes are never deleted, even if explicitly included in --status. Runs holding a remote-host lock are skipped unless --force-remote-locks is passed or a valid high-confidence reconciliation.json sidecar has a run_id matching .pubrun.lock (or manifest.json when the lock omits run_id). Runs with medium-confidence or low-confidence sidecars, missing or mismatched run_id values, or unreconciled remote locks still require --force-remote-locks.`
      - `docs/functional_spec.md:601:pubrun clean ... [--force-remote-locks] [FILTERS]`
      - `docs/functional_spec.md:606:- Running processes are never deleted regardless of filters. Runs holding a lock from a different remote hostname are skipped unless --force-remote-locks is explicitly passed or a valid high-confidence reconciliation.json sidecar has a run_id matching .pubrun.lock (or manifest.json when the lock omits run_id); medium-confidence and low-confidence sidecars, missing or mismatched run_id values, and unreconciled remote locks still require --force-remote-locks.`
      - `docs/hpc.md:223:- Downstream read and cleanup consumers: ... allow deleting a remote-locked run without --force-remote-locks only when a valid high-confidence reconciliation.json sidecar has a run_id matching .pubrun.lock (or manifest.json when the lock omits run_id). Runs with medium-confidence or low-confidence sidecars, missing or mismatched run_id values, or unreconciled remote locks still require --force-remote-locks.`
    - `grep -n "effective_status" docs/cli.md`: `795:  - **Single-run report:** --json emits mode: "run" with schema_version, pubrun_version, depth, run_id, run_dir, manifest_path, effective_status, reconciliation (null when no valid sidecar applies to an unfinalized manifest, or a 7-key summary matching pubrun status --json: adapter, status, reason, confidence, reconciled_at_utc, detail, and sidecar), ...`.
  - Result: pass

- [x] V-06 validates E-06
  - Required evidence: paste the full output of `python -m pytest tests/test_reconciliation_downstream_use_cases.py -v -p randomly -o cache_dir=/tmp/pytest_cache_ll3flk --no-cov`, the neighboring-suite command, and the three `mypy` platform checks in "Required tests / validation", each exiting `0` with zero failures or errors. Paste the summary line of `python -m pytest tests/ -q -p randomly -o cache_dir=/tmp/pytest_cache_ll3flk`. State that the CI matrix confirmation is outstanding until a maintainer pushes.
  - Observed evidence:
    - `python3 -m pytest tests/test_reconciliation_downstream_use_cases.py -v -p randomly -o cache_dir=/tmp/pytest_cache_ll3flk --no-cov` (seed `3810210196`): all 23 tests PASSED (`23 passed in 2.21s`, exit 0), covering `TestDiagnoseReconciliation` (12), `TestCliInspectShowAndIsolation` (2, including `pubrun.reconcile` import isolation and `manifest.json` SHA-256 immutability), `TestCleanDeleteAndPruneReconciliation` (8, including TUI `ActionsPanel._preview_prune_candidates`), and `TestTuiRunDetailsReconciliation` (1).
    - Neighboring suites `python3 -m pytest tests/test_reconcile_cli.py tests/test_reconcile_consumers.py tests/test_crash_diag.py tests/test_status.py tests/test_runtime_safety.py tests/test_status_clean_table.py tests/test_structured_read_builders.py tests/test_show_sections.py tests/test_tui_widgets.py -q -p randomly -o cache_dir=/tmp/pytest_cache_ll3flk --no-cov`: `377 passed in 120.12s (0:02:00)` (exit 0).
    - Three-platform `mypy` on `src/pubrun/report/crash_diag.py src/pubrun/report/diagnostics.py src/pubrun/status.py src/pubrun/tui/widgets/actions.py src/pubrun/tui/widgets/details.py` (Linux default, `--platform win32`, `--platform darwin`): `Success: no issues found in 5 source files` (all 3 exit 0); plus `python3 -m mypy tests/test_reconciliation_downstream_use_cases.py`: `Success: no issues found in 1 source file` (exit 0).
    - Full test suite via `aw suite` (6 workers, 3979 items): `3978 passed, 1 skipped in 203.03s (0:03:23)` (exit 0).
    - Leak sanitizer (`aw sanitize --agent`): `outcome=clean, checked=1325, findings=0` (exit 0); `python3 scripts/sanitize_paths.py --check` on all changed files exited `0`.
    - CI matrix confirmation across 3 operating systems and Python 3.8 to 3.14 remains outstanding until a maintainer pushes.
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: 6 E-items and 10 Scope-Paths slightly exceed the 5-item / 8-path guidance (`IPD-Z603` advisory). All four code items share one validator (`pubrun.status._load_reconciliation_sidecar`), one test fixture (`tests/test_reconciliation_downstream_use_cases.py`), and one user-facing reconciliation contract, and sibling `ogpfbh` depends on `executed:ll3flk` for its `status.py` and `details.py` changes. E-05 updates four docs for the same contract and E-06 validates all four consumers together.

Execution contract (applies once a human approves, `- Status: approved`):

1. **Open questions gate:** OQ-01 is resolved (Option 1: `high`-confidence valid sidecar with matching `run_id`); apply that rule in E-03 and E-05. This plan has no prerequisite plans. Sibling `ogpfbh` waits for it (`executed:ll3flk`). Siblings `scycky`, `jgjmr4` and `h3m06z` overlap; follow checklist rule 5.
2. **Scope fence:** the declared scope is the paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual runner output in every `V-*` `Observed evidence:` field. Never claim a test or command passed without running it. If a check fails because the code behaves differently than this plan states, mark the item `failed` and report it rather than weakening the check.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit ll3flk -- <paths>`. Never use `git add -A`, never commit scratch run directories, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize ll3flk`.
