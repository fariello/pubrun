---
subject: 58pox-xop41
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/58pox-xop41.jsonl; use aw show 58pox-xop41; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 58pox-xop41

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-usecase-01-58pox-xop41-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The Goal assumed the reader knew what a reconciliation sidecar is and used "validated" without saying who validates. Each E-item packed four or five changes into one sentence. The diagram named a function that does not exist and had no branch for the cleanup decision. The revision defines "valid sidecar", "unfinalized manifest" and "remote lock" in the Goal, gives each E-item ordered steps, and redraws the diagram with the real functions and both decision branches.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence listing four consumers | What reconciliation is, a numbered list of the four consumers, three defined terms, a corrected flowchart | Requirements 1, 2, 9, 12; PR-001 |
| Checklist preamble | Execution-state rule only | Five rules: one validator, lazy import, read only, sanitize, sibling overlap | PR-002, PR-012, PR-015 |
| E-01 to E-04 | One sentence each | Ordered steps with real symbols, the reason-to-rule mapping, and the confidence rule | Requirements 2, 3, 6; PR-001, PR-003, PR-004, PR-006, PR-007 |
| E-03 | Any valid sidecar authorizes deletion | Precondition on OQ-01; steps written for the recommended answer; TUI prune included | PR-005, PR-008 |
| E-05 | Docs and tests in one item | E-05 (four documents) and E-06 (tests) | PR-010 |
| Conventions | Wrong function and attribute names | Both readers named, real `RunInfo` attributes, adapter reasons, CI extras | PR-001, PR-003 |
| Findings UC-01 | Mechanism asserted | Reproduced symptoms quoted | Requirement 6 |
| Deferred | Two items, no carriers | Four items, each with a carrier line | PR-011, PR-013 |
| Open questions | "None" | OQ-01 (blocking) on the deletion rule | PR-005 |
| V-01 to V-06 | "paste pytest output" | Named commands, fields, test names and hash checks | PR-010 |
| Gate | Commit then unconditional transition | Five-point execution contract | PR-013 |

#### Issues
| Location | Issue | Disposition |
|---|---|---|
| Goal, E-01, E-02, E-03 | `read_reconciliation_sidecar` does not exist | Fixed (PR-001) |
| Conventions | `reconciled_adapter`, `reconciled_reason`, `reconciled_raw_state` do not exist | Fixed (PR-003) |
| Proposed change 1 | `scheduler_termination` is not a rule id | Fixed (PR-006) |
| Required tests | `tests/test_clean_runs.py` and `tests/test_tui_logic.py` do not exist | Fixed (PR-010) |
| E-03 | Deletion rule is the maintainer's decision | Open (PR-005, OQ-01). Recommendation strength: strong. |

### Step T

1. Yes. `pubrun show --json` gains two keys, `pubrun clean` and the TUI delete actions change which runs they delete without `--force-remote-locks`, and `pubrun inspect --json` changes `crash_diagnosis` for reconciled runs.
2. Yes, in part. E-03 changes a guard that protects user data from deletion (`pubrun.status.safe_delete_run_dir`). It is not one of the listed sandbox or commit modules, but the guard exists to stop deleting a run whose job may still be running on another host.
3. Yes. Six items in two task groups across four modules (`report/crash_diag.py`, `report/diagnostics.py`, `status.py`, two TUI widgets), four documents and one test file.
4. Yes. `- Scope-Paths:` is present; the review added `src/pubrun/tui/widgets/actions.py`, `docs/cli.md`, `docs/functional_spec.md` and `CHANGELOG.md`.
5. Yes. A wrong cleanup rule deletes run directories, which cannot be undone, and a wrong import breaks the documented rule that `pubrun.reconcile` stays unloaded outside `pubrun status --reconcile`.

AW-TIER: complex

### Step R1

- Checked: every symbol, attribute, file and rule id the plan names, against the tree at HEAD `9cb69aa`. `pubrun.reconcile.sidecar` defines `load_reconciliation` and `write_reconciliation`; `read_reconciliation_sidecar` and `write_reconciliation_sidecar` do not exist. `pubrun.status._load_reconciliation_sidecar` is a second, stricter reader that also requires a non-empty `adapter` and `reason`. `pubrun.status.RunInfo._apply_reconciliation_sidecar` sets `reconciled`, `reconciliation`, `reconciliation_adapter` and `reconciliation_reason`; no `raw_state` attribute exists, and only the Slurm adapter writes `evidence.raw_state`. `pubrun.report.crash_diag.RULE_IDS` has eight ids and no `scheduler_termination`. The built-in reasons are in `pubrun.reconcile.slurm._map_slurm_state` and `pubrun.reconcile.local` (`host_rebooted`, `oom_killed`, `process_missing`). `tests/test_clean_runs.py` and `tests/test_tui_logic.py` do not exist; remote-lock tests live in `tests/test_status.py` and `tests/test_runtime_safety.py`, and TUI details tests in `tests/test_tui_widgets.py`. Callers of `safe_delete_run_dir` and `_inspect_run_lock`: `pubrun.status.clean_runs` and `src/pubrun/tui/widgets/actions.py` (`ActionsPanel._preview_prune_candidates` and the delete and archive handlers).

### Step R2

- Checked: whether a modest executor can carry out each item and produce its evidence. I built a scratch run under `tmp/` (gitignored): startup manifest `running`, hostname `remote-node-07`, lock with the same `run_id`, and a valid sidecar `crashed` / `oom_killed` / `high`. Observed at HEAD: `status --json` gave `crashed oom_killed`; `inspect --last-failed --json` gave `applicable: False`; `show` printed `Status      : running`; `show --json` had no `reconciliation` key; `clean -s crashed --yes` printed the "skipped 1 run with an unverified remote-host lock" note and deleted nothing. Then I called `diagnose_run(d, m, run_status=<sidecar status>)`: it returned `applicable: True` but `status: inconclusive`, candidates `['unknown_crash']`, sources `['manifest']`, and `pubrun.reconcile` stayed unloaded. So passing the status is necessary but not enough; E-01 now also adds the reconciliation candidate and the evidence source. The lock-only callers in `src/pubrun/__main__.py` (`_emit_lock_only_crash_banner` and the lock-only branch of `_run_inspect`) pass `run_status="crashed"`, so a `completed` sidecar would be misdiagnosed unless the sidecar status wins, which E-01 step 1 now requires.

### Step R3

- Checked: the deletion guard, the sidecar as untrusted input, and output safety. The sidecar is a plain JSON file in a shared run directory. Neither reader checks that its `run_id` matches the run, so a copied or forged sidecar passes validation. Adapters write `medium` confidence for the Slurm `squeue` fallback, a cgroup without a startup baseline, and a host reboot detected only by boot time. Letting any valid sidecar replace `--force-remote-locks` (the original E-03) therefore deletes on weaker evidence than the explicit flag; deletion cannot be undone. The review hardened the steps (high confidence plus `run_id` match) and raised the rule as blocking OQ-01 (PR-005). The symlink, confinement, symlinked-lock, unreadable-lock and active-local guards stay first and unchanged. Sidecar text reaches the terminal and Textual markup; rule 4 names the existing sanitizers. `pubrun.report.json_output.dumps_strict_json` already maps non-finite numbers to `null` (a scratch sidecar with `NaN` evidence emitted cleanly), so JSON safety needs no new code.

### Step R4

- Checked: correctness, contracts and regression risk. One validator: `status._load_reconciliation_sidecar` is already the reader `pubrun status` trusts; importing `pubrun.reconcile.sidecar` loads all six `pubrun.reconcile` modules and costs 11 to 25 ms after `pubrun.status` (three timed runs), and would break the isolation that `tests/test_reconcile_cli.py::test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar` enforces if placed at module level in `status.py`. Rule ids: `docs/cli.md` documents the eight ids, so the mapping reuses them. Confidence: copying the sidecar's value keeps the badge honest. `show --json`: the original exposed the whole record, which would make adapter-specific `evidence` part of the contract; E-02 now emits the same seven-key subset as `pubrun.__main__._serialize_run_info`. A finalized manifest wins over a sidecar, matching `RunInfo._apply_reconciliation_sidecar` and `tests/test_reconcile_cli.py::test_inband_finalized_manifest_wins_over_sidecar`. Existing tests that must still pass are named in V-03.

### Step R5

- Checked: the plan through the eight reviewer personas. QA: each consumer now has a stated expected output and a negative case. Testing: V-items name test selections, fields and existing guard tests; TUI tests skip without Textual so the `.[dev]` CI job still runs the rest. UI/UX: `show` marks the status `(reconciled)` so the user can tell it did not come from the manifest; `clean` prints a note when it includes a reconciled run. Architect: one validator, lazy imports, no new rule ids. Software engineer: real symbols and caller list. Power user: `--force-remote-locks` keeps working unchanged. Novice: the Goal defines the terms. Stakeholder (HPC operator): the reproduced symptoms are the ones UC-01 describes, and each is covered.

### Step R6

- Checked: whether the plan should become a Set. It has six items and ten work Scope-Paths, which trips the two `IPD-Z603` advisories (guidance, not caps). The items share one validator, one test file and one data fixture, and sibling `85bad-mux86` depends on `executed:58pox-xop41` for its `status.py` and `details.py` changes, so a split would re-point that edge for little gain. Splitting E-03 out would let E-01, E-02 and E-04 run before OQ-01 is answered; that is a maintainer's call and is offered in the OQ-01 question, not recommended as a split. No split recommended.

### Step R7

- Checked: Set `a1128-usecase` and other Sets that edit the same files. Orchestrator `25wic-kaz36` lists `58pox-xop41` at Order 01; its Scope-Paths already include `actions.py`, `docs/cli.md` and the test file, but not `docs/functional_spec.md` or `CHANGELOG.md` (PR-014). `85bad-mux86` edits `status.py`, `actions.py` and `details.py` after `58pox-xop41`. Three plans in other Sets propose parts of this change: `53yep-dov19` (Set `a1128-func`, Order 1) for diagnosis, `show`, `assess_run` and `clean`; `30duh-qaz42` E-03 (Set `a1128-bugs`) for diagnosis; `72bop-ruw96` E-04 (Set `a1128-func`) for the TUI block. `53yep-dov19` E-03 gates cleanup on `confidence == "authoritative"`, a value the schema does not allow (`schemas/reconciliation.schema.json` permits `high`, `medium`, `low`); that is a finding for `53yep-dov19`'s own review, and the OQ-01 answer should govern both plans. `48cuf-zix64` E-02 (Set `a1128-uiux`) owns a TUI crash-diagnosis block, so this plan's TUI crash summary moved to Deferred (PR-011). Checklist rule 5 tells the executor to check for shipped sibling changes first. Worktree isolation and the merge gate handle same-file edits.

### Step S5

- Checked: open questions (the plan said "None"), questions created by findings, and instruction conflicts. All but one question were answered from the repository or by a scratch run; each is a Decisions row. The cleanup rule (PR-005) decides which user data is deleted without an explicit override and cannot be undone, so it is the maintainer's: it is raised as OQ-01 with `- Blocking: yes`, `- Finding: PR-005` and `- Carrier: 25wic-kaz36`. The run is non-interactive, so OQ-01 stays open and readiness is `no-go`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R1 accuracy | `src/pubrun/reconcile/sidecar.py` defines `load_reconciliation` and `write_reconciliation` only | The plan's reader `read_reconciliation_sidecar` and writer `write_reconciliation_sidecar` do not exist; every E-item called the missing reader. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | All items use `pubrun.status._load_reconciliation_sidecar`; conventions name both real readers. Recommendation strength: very strong. |
| PR-002 | HIGH | IN-SCOPE | R4 architecture | `tests/test_reconcile_cli.py::test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar`; `docs/architecture.md` "Out-of-Band Reconciliation Package" | Reading through `pubrun.reconcile` from `status.py` would load the CLI-only package in plain `pubrun status`, and a second validator would let the commands disagree on what is valid. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Rules 1 and 2: one validator, imported lazily; E-06 asserts `pubrun.reconcile` stays unloaded after `show` and `inspect`. Recommendation strength: strong. |
| PR-003 | MEDIUM | IN-SCOPE | R1 accuracy | `src/pubrun/status.py` `RunInfo._apply_reconciliation_sidecar` sets `reconciliation_adapter`, `reconciliation_reason` | Attributes `reconciled_adapter`, `reconciled_reason` and `reconciled_raw_state` do not exist; raw state is Slurm-only evidence. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Conventions list the real attributes; E-04 renders fields from `r.reconciliation`, without raw state. Recommendation strength: strong. |
| PR-004 | HIGH | IN-SCOPE | R2 mechanism | `src/pubrun/__main__.py` `_emit_lock_only_crash_banner` passes `run_status="crashed"`; scratch `diagnose_run(d, m, run_status="crashed")` gave `unknown_crash` with sources `['manifest']` | The plan did not say where applicability fails (callers pass no status, or a hard-coded `crashed`), and passing a status alone yields an inconclusive diagnosis; a `completed` sidecar on a lock-only run would be called a crash. | C:Low; U:Low; S:Low; F:Medium; Overall:Medium | FIXED | E-01 steps 1 to 3: `diagnose_run` loads the sidecar, its status wins, its exit code and signal feed the evaluators, and the evidence source is listed. Recommendation strength: strong. |
| PR-005 | HIGH | IN-SCOPE | R3 data safety | `src/pubrun/status.py` `safe_delete_run_dir` guard 4; `_load_reconciliation_sidecar` has no `run_id` check; `src/pubrun/reconcile/slurm.py` squeue fallback `confidence="medium"` | Original E-03 let any valid sidecar replace `--force-remote-locks`. A copied, forged or medium-confidence sidecar would authorize an irreversible delete of a run that may still be running. | C:Low; U:Medium; S:Medium-High; F:Medium; Overall:Medium-High | OPEN | Raised as blocking OQ-01. Axis: security and functionality; deletion cannot be undone and the rule is user-visible policy. Needs the maintainer's choice of rule. Until then E-03 must not start. Recommended: high confidence plus `run_id` match. Recommendation strength: strong. |
| PR-006 | MEDIUM | IN-SCOPE | R1 contract | `src/pubrun/report/crash_diag.py` `RULE_IDS`; `docs/cli.md` inspect crash-diagnosis table | The plan invented rule id `scheduler_termination` and ignored reasons `host_rebooted` and `process_missing`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 step 4 maps every built-in reason onto existing ids or the fallback. Recommendation strength: strong. |
| PR-007 | MEDIUM | IN-SCOPE | R4 correctness | `src/pubrun/reconcile/local.py` `oom_killed` with `confidence="medium"` (no cgroup baseline) | The plan claimed every reconciliation candidate is high confidence. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 step 5 copies the sidecar confidence; E-06 tests a `medium` case. Recommendation strength: strong. |
| PR-008 | MEDIUM | UNDER-SCOPE | R1 scope | `src/pubrun/tui/widgets/actions.py` `ActionsPanel._preview_prune_candidates` skips `lock_state == "remote"` | The TUI bulk prune repeats the remote pre-filter; changing only `clean_runs` makes the TUI and CLI disagree. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added the path and E-03 step 4. Recommendation strength: strong. |
| PR-009 | MEDIUM | UNDER-SCOPE | R1 docs | `docs/cli.md` `--force-remote-locks` row and `show --json` key list; `docs/functional_spec.md` `pubrun clean` bullet | Three more documents state the remote-lock rule or the `show --json` keys. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `docs/cli.md`, `docs/functional_spec.md`, `CHANGELOG.md`; E-05 names each edit. Recommendation strength: strong. |
| PR-010 | MEDIUM | IN-SCOPE | R2 validation | Original "Required tests" cites `tests/test_clean_runs.py`, `tests/test_tui_logic.py` | Two test files do not exist, V-items said only "paste pytest output", and E-05 mixed docs with tests. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Split into E-05 and E-06; V-01 to V-06 name selections, fields, test names and hash checks. Recommendation strength: strong. |
| PR-011 | MEDIUM | OVER-SCOPE | R7 duplication | `48cuf-zix64` E-02 adds `=== CRASH DIAGNOSIS ===` to `RunDetailsView.update_general_pane` | The TUI crash summary duplicates another Set's planned block in the same function. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed from E-04; Deferred row with `Carrier: 48cuf-zix64`. Recommendation strength: medium. |
| PR-012 | MEDIUM | IN-SCOPE | R7 cross-plan | `53yep-dov19` E-01 to E-03; `30duh-qaz42` E-03; `72bop-ruw96` E-04 | Three plans in other Sets propose parts of the same change, so a second copy could land. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Checklist rule 5: check shipped code first, keep shipped names, add only what is missing. Recommendation strength: strong. |
| PR-013 | MEDIUM | IN-SCOPE | S7 gate | Original gate: commit then "perform the post-gate lifecycle transition"; Deferred items had no carrier; diagram named the missing reader | No scope fence, honesty rule or conditional lifecycle owner; deferred work had no carrier. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract; carrier lines on all four Deferred items; diagram redrawn. Recommendation strength: strong. |
| PR-014 | LOW | IN-SCOPE | R7 cross-plan | Orchestrator `25wic-kaz36` `- Scope-Paths:` | The orchestrator's union lacks `docs/functional_spec.md` and `CHANGELOG.md`, which this review added. This review may edit only `58pox-xop41`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | DEFERRED | The orchestrator's own review adds the two paths. Below the gate threshold; does not affect execution of `58pox-xop41`. Carrier: 25wic-kaz36. Recommendation strength: medium. |
| PR-015 | MEDIUM | IN-SCOPE | R4 API design | `src/pubrun/__main__.py` `_serialize_run_info` emits a seven-key `reconciliation` subset | Original E-02 exposed the whole sidecar record in `show --json`, making adapter-specific `evidence` a public contract and diverging from `status --json`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 emits `effective_status` and the same seven-key subset. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `58pox-xop41` | `complex` | `standard` | Tier Q1, Q2, Q3, Q5 yes | yes |
| D-2 | Which sidecar reader? | `pubrun.status._load_reconciliation_sidecar`, imported lazily | `pubrun.reconcile.sidecar.load_reconciliation` | `tests/test_reconcile_cli.py::test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar`; measured six-module load | yes |
| D-3 | Does the sidecar status override the caller's `run_status`? | Yes, when the manifest is unfinalized | Keep caller status | `src/pubrun/__main__.py` `_emit_lock_only_crash_banner` hard-codes `crashed`; scratch `diagnose_run` run | yes |
| D-4 | How do reasons map to rule ids? | Existing ids; no new id; unmapped reasons use the fallback | New `scheduler_termination` rule | `src/pubrun/report/crash_diag.py` `RULE_IDS`; `docs/cli.md` table | yes |
| D-5 | What does `show --json` expose? | `effective_status` plus the seven-key subset from `status --json` | Whole record | `src/pubrun/__main__.py` `_serialize_run_info`; `CHANGELOG.md` `[Unreleased]`, so changeable before release | yes |
| D-6 | Who owns a TUI crash-diagnosis block? | `48cuf-zix64` E-02 | Keep it in E-04 | `48cuf-zix64` E-02 Expected outcome | yes |
| D-7 | Split the plan (R6)? | No | Split E-03 into its own plan | Shared validator, fixture and test file; `85bad-mux86` `executed:58pox-xop41` edge | yes |
| D-8 | Cleanup rule for reconciled remote locks | Not decided; escalated with recommendation option 1 | Options 2 to 4 in OQ-01 | Deletion is irreversible; raised as blocking OQ-01 in the plan and as a gating question in the run outcome | no |
| D-9 | Carrier for OQ-01 | `25wic-kaz36` | File a backlog item | Lane may edit only the plan and this record; `25wic-kaz36` owns the Set | yes |

### Step S6

- Checked: whether the review's edits need another pass. E-05 was split (`- Highest E allocated:` advanced to 06, V-06 written), four Scope-Paths were added, OQ-01 was added, and E-01 to E-04 were rewritten, so another pass was required. I re-read the revised plan against R1 to R4 and R7, confirmed each V-item maps to exactly one E-item, and corrected one rationale I had written wrongly (non-finite numbers in JSON are already sanitized by `dumps_strict_json`, so E-02's subset is justified by contract shape, not by a crash). `aw ipd lint --phase review-finalize` reports only `IPD-Q501` for the intentionally open blocking OQ-01, plus two `IPD-Z603` advisories (6 E-items, 10 Scope-Paths) addressed in Step R6. No further finding.

AW-REVIEW: DONE

## Round 2

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
| --- | -------- | ----- | ---- | -------- | ------- | ---------------- | -------- | ---------- |
| PR-005 | high | IN-SCOPE | R3 data safety | `src/pubrun/status.py` `safe_delete_run_dir` guard 4; `_load_reconciliation_sidecar` has no `run_id` check; `src/pubrun/reconcile/slurm.py` squeue fallback `confidence="medium"` | Original E-03 let any valid sidecar replace `--force-remote-locks`. A copied, forged or medium-confidence sidecar would authorize an irreversible delete of a run that may still be running. | C:Low; U:Medium; S:Medium-High; F:Medium; Overall:Medium-High | fixed | STALE ESCALATION CLOSED 2026-11-29 by Antigravity. The question this finding was escalated as (OQ-01) is `- Status: resolved`, so the finding it gated on has been answered and the record is caught up. NO FINDING WAS RE-DERIVED and no plan content was re-critiqued: the match was made on the question's declared `- Finding: PR-005` back-reference, not on a judgement about what the question was about. Previous decision: open. |
| PR-014 | low | IN-SCOPE | R7 cross-plan | Orchestrator `25wic-kaz36` `- Scope-Paths:` | The orchestrator's union lacks `docs/functional_spec.md` and `CHANGELOG.md`, which this review added. This review may edit only `58pox-xop41`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | deferred | The orchestrator's own review adds the two paths. Below the gate threshold; does not affect execution of `58pox-xop41`. Carrier: 25wic-kaz36. Recommendation strength: medium. |

## Round 3

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-usecase-01-58pox-xop41-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 (including the Mermaid `flowchart TD` in Goal). The plan was tracked and unchanged (`git status --short` empty at HEAD `80a19c3`), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, 0 errors, 0 warnings, 2 `IPD-Z603` info advisories).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| E-01 steps 3, 4, 6 | Added raw `(signal, signal_name)` to `signal_events`; appended evidence on same-`rule_id` merge without upgrading `rank_score`, `evidence_basis`, or `confidence`; omitted optional `reconciliation_evidence` arg for `_eval_unknown_crash_fallback` | Normalizes `(_as_int(sidecar.get("signal")), sidecar_sig_name.strip().upper())`, upgrades merged candidate's `rank_score`, `evidence_basis`, and `confidence`, and names optional `reconciliation_evidence` parameter | PR-016, requirements 5 and 6 |
| E-03 step 1 | Did not state symlink checks or whitespace stripping when reading `run_id` from `.pubrun.lock` or `manifest.json` | Requires non-symlinked `.pubrun.lock`/`manifest.json` and stripped non-empty string equality for `run_id` | PR-017, requirement 5 |
| Required tests, V-06, Approval gate | Omitted `-p randomly`, `-o cache_dir`, and 3-platform `mypy`; gate said `Size assessment: standard` despite two `IPD-Z603` advisories | Added `-p randomly`, `-o cache_dir=/tmp/pytest_cache_ll3flk`, and 3-platform `mypy`; set `Size assessment: exception` with cohesion rationale | PR-018, requirements 5 and 6 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-usecase`, `- Order: 1`, `- Scope-Paths:` 10 files, `- Item-Dependencies: none`), all six E-items, resolved blocking `OQ-01`, and orchestrator `25wic-kaz36`.

1. Yes: adds `effective_status` and `reconciliation` to `pubrun show --json`, changes `pubrun clean` and TUI prune/delete behavior for reconciled remote-locked runs, and updates `pubrun inspect --json` `crash_diagnosis`.
2. Yes: modifies `pubrun.status.safe_delete_run_dir` guard 4 protecting remote-locked user run directories from deletion.
3. Yes: 6 E-items across 5 Python modules, 4 documentation files, and 1 new test file.
4. Yes: `- Scope-Paths:` declares all 10 files.
5. Yes: an incorrect deletion guard loses user run data irreversibly, and an eager import would violate `pubrun.reconcile` isolation.

AW-TIER: complex

### Step R1

- Checked: every cited file, symbol, and existing test against HEAD `80a19c3`:
  - `src/pubrun/report/crash_diag.py` (`RULE_IDS:29`, `CONFIDENCE_LEVELS:40`, `_RANK_HOST_OOM_OBSERVED:61`, `_RANK_TIMEOUT_OBSERVED:63`, `_RANK_SIGNAL_TERMINATION:69`, `_extract_signal_info:512-552` using `(Optional[int], str)` uppercase signal names, `_evaluate_applicability:582-660`, `_eval_unknown_crash_fallback:1585-1633`, `diagnose_run:1636-1841`).
  - `src/pubrun/report/diagnostics.py` (`_sanitize_inline:104`, `print_report:673-965`, `build_show_payload:2153-2281`).
  - `src/pubrun/status.py` (`_sanitize_terminal_text:360`, `_load_reconciliation_sidecar:409-443`, `RunInfo._apply_reconciliation_sidecar:681-724`, `_inspect_run_lock:2994`, `safe_delete_run_dir:3039-3081`, `clean_runs:3146-3320`).
  - `src/pubrun/__main__.py` (`_serialize_run_info:73-117`, confirming exact 7 keys for `reconciliation`).
  - `src/pubrun/tui/widgets/details.py` (`_escape_markup:39`, `update_general_pane:309-380`) and `src/pubrun/tui/widgets/actions.py` (`_preview_prune_candidates:361-379`).
  - `tests/test_structured_read_builders.py:135-185` (confirmed no exact top-level key-set assertion on `build_show_payload` breaks when adding `effective_status` and `reconciliation`).
  - `.aw/records/plans/pending/20261128-a1128-usecase-00-25wic-kaz36-close-use-case-gaps-across-hpc-exec-labels-tui-and-examples.ipd.md:7` (verified `docs/functional_spec.md` and `CHANGELOG.md` are now both present in `25wic-kaz36`'s `- Scope-Paths:`, clearing Round 1's `PR-014`).

### Step R2

- Checked: E/V bijection (`E-01`..`E-06` <-> `V-01`..`V-06`), dependencies (`E-02` on `E-01`, `E-05`/`E-06` on `E-01..E-04`), `- Scope-Paths:`, execution contract in gate, resolved `OQ-01`, and reachability (every V-item demands test outputs, CLI outputs, hashes, or diffs, all reachable by construction).
- Found and fixed: `Size assessment: standard` vs two `IPD-Z603` advisories and missing `-p randomly` / `cache_dir` / 3-platform `mypy` in Required tests and V-06 (PR-018).

### Step R3

- Checked: full security and privacy rubric. Human resolved `OQ-01` with Option 1 (`high`-confidence valid sidecar with matching `run_id`). Hardened E-03 step 1 so `_remote_lock_reconciled` also rejects symlinked `.pubrun.lock` and `manifest.json` before reading `run_id` and compares stripped non-empty strings (PR-017). All prior guards (symlink `run_dir`, confinement, symlinked/unreadable/active-local lock) stay ahead of guard 4 and remain unbypassable. All displayed sidecar strings pass through `_sanitize_inline` or `_sanitize_terminal_text` + `_escape_markup`.

### Step R4

- Checked: A, C, D, E, F, right-sizing, and `Spec / documentation sync`.
- Found and fixed: E-01 candidate merge when an existing evaluator already produced an inferred candidate with the same `rule_id` must upgrade `rank_score`, `evidence_basis`, and `confidence` alongside appending sidecar evidence, and `signal_events` must normalize `(_as_int(signal), signal_name.strip().upper())` (PR-016).
- Verified `pubrun.reconcile` stays unloaded outside `pubrun status --reconcile`, `manifest.json` stays byte-for-byte unchanged, and `docs/hpc.md`, `docs/cli.md`, `docs/functional_spec.md`, and `CHANGELOG.md` are synced in E-05.

### Step R5

- Checked: the plan against the eight reviewer personas (`.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`).
  1. QA / QC: candidate merge upgrade and symlinked lock/manifest checks close subtle failure modes (PR-016, PR-017).
  2. Testing and regression: `-p randomly`, isolated `cache_dir`, 3-platform `mypy`, and existing guard tests in V-03/V-06 prevent regressions (PR-018).
  3. UI / UX: `show` labels reconciled status explicitly, `clean` prints an inclusion note, and `RunDetailsView` escapes markup.
  4. Architect: single validator (`pubrun.status._load_reconciliation_sidecar`), lazy imports, no new rule IDs, matching 7-key `reconciliation` JSON contract.
  5. Software engineer: exact symbol contracts, `_as_int` + uppercase signal normalization, and explicit sibling-overlap rule.
  6. Power user: `--force-remote-locks` remains intact and high-confidence reconciled jobs clean cleanly without manual overrides.
  7. Novice: Goal defines valid sidecar, unfinalized manifest, and remote lock before use.
  8. Stakeholder: closes UC-01 across all four downstream consumers under the human-chosen OQ-01 Option 1 policy.

### Step R6

- Checked: decomposition and splitting. Six E-items across 10 Scope-Paths trip both `IPD-Z603` advisories, but all four code items share one validator (`_load_reconciliation_sidecar`), one downstream test file, and one contract, and `85bad-mux86` depends on `executed:58pox-xop41`. No split recommended; documented as `- Size assessment: exception` with explicit cohesion rationale in the gate (PR-018).

### Step R7

- Checked: Set `a1128-usecase` (`25wic-kaz36`, `58pox-xop41`, `68wih-fot15`, `85bad-mux86`, `18suh-gin43`) and cross-Set overlaps (`53yep-dov19`, `30duh-qaz42`, `72bop-ruw96`, `48cuf-zix64`). Verified `25wic-kaz36` now includes `docs/functional_spec.md` and `CHANGELOG.md` in its `- Scope-Paths:` (closing `PR-014`). `85bad-mux86` cleanly waits on `executed:58pox-xop41`. Checklist rule 5 governs cross-Set overlaps without duplicating shipped code.

### Step S5

- Checked: `OQ-01` (resolved by the user on 2026-11-29 via `/askme` with Option 1), Round 1/2 `PR-014` (now verified fixed in `25wic-kaz36`), all Round 3 findings (`PR-016`..`PR-018`, all Low remediation risk and fixed in place), and carriers on all Deferred items (`Carrier-Declined:`, `25wic-kaz36`, `48cuf-zix64`, `53yep-dov19`). Zero open or blocking questions remain for the human.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-014 | LOW | IN-SCOPE | R7 cross-plan | `.aw/records/plans/pending/20261128-a1128-usecase-00-25wic-kaz36-close-use-case-gaps-across-hpc-exec-labels-tui-and-examples.ipd.md:7` | Round 1 deferred `PR-014` because `25wic-kaz36`'s `- Scope-Paths:` lacked `docs/functional_spec.md` and `CHANGELOG.md`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Verified both `docs/functional_spec.md` and `CHANGELOG.md` are now present in `25wic-kaz36:7`; closed in Round 3. Recommendation strength: very strong. |
| PR-016 | HIGH | IN-SCOPE | R4/R2 E-01 candidate merge & signal normalization | `src/pubrun/report/crash_diag.py::_extract_signal_info:531-551`, `diagnose_run:1771-1818`, `_eval_unknown_crash_fallback:1585-1633`; `58pox-xop41:81,86-89` | E-01 step 6 appended sidecar evidence onto an existing same-`rule_id` candidate without upgrading its `rank_score`, `evidence_basis`, and `confidence`, so an earlier inferred `medium` heuristic could override an observed `high` sidecar; step 3 did not normalize `signal` via `_as_int` or uppercase `signal_name`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-01 step 3 to normalize `(_as_int(sidecar.get("signal")), sidecar_sig_name.strip().upper())`, updated step 6 to upgrade merged `rank_score`, `evidence_basis="observed"`, and stronger `confidence` per `_CONFIDENCE_ORDER`, and noted optional `reconciliation_evidence` on `_eval_unknown_crash_fallback`. Recommendation strength: very strong. |
| PR-017 | MEDIUM | IN-SCOPE | R4/R3 E-03 symlink and string guard in `_remote_lock_reconciled` | `src/pubrun/status.py::_load_reconciliation_sidecar:416-420`, `safe_delete_run_dir:3055-3075`; `58pox-xop41:107` | E-03 step 1 did not specify rejecting symlinked `.pubrun.lock` / `manifest.json` before reading `run_id` or comparing stripped non-empty strings inside `_remote_lock_reconciled`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Clarified in E-03 step 1 that `_remote_lock_reconciled` rejects symlinked `.pubrun.lock`/`manifest.json` and compares stripped non-empty string `run_id` values. Recommendation strength: strong. |
| PR-018 | LOW | IN-SCOPE | R2/S7 gate size assessment and CI validation parity | `aw ipd lint --phase author --agent` (2 `IPD-Z603` advisories); `58pox-xop41:187-189,243-252` | Gate still said `Size assessment: standard` despite 6 E-items / 10 Scope-Paths tripping `IPD-Z603`, and `Required tests / validation` and `V-06` omitted `-p randomly`, isolated `cache_dir`, and 3-platform `mypy`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Set `Size assessment: exception` with cohesion rationale in the gate, and added `-p randomly`, `-o cache_dir=/tmp/pytest_cache_ll3flk`, and 3-platform `mypy` to Required tests and V-06. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-10 | How to merge a reconciliation candidate into an existing same-`rule_id` candidate | Append evidence and upgrade `rank_score`, `evidence_basis="observed"`, and stronger `confidence` (`_CONFIDENCE_ORDER`) | Append evidence only, or keep two candidates | Ensures observed high-confidence reconciliation evidence satisfies E-01's Expected outcome even when an inferred heuristic also fired (`src/pubrun/report/crash_diag.py:1771-1818`) | yes |
| D-11 | Gate `Size assessment` for 6 E-items and 10 Scope-Paths | `exception` with cohesion rationale | Keep `standard` or split into multiple plans | Matches `IPD-Z603` advisories and Step R6 decision (shared validator, fixture, and `85bad-mux86` dependency) | yes |

### Step S6

- Checked: Whether Round 3 edits require another pass. No `E-*` or `V-*` items were added or removed, `- Scope-Paths:` and `- Item-Dependencies:` did not change, `PR-014` and `PR-016`..`PR-018` are all `FIXED` and swept across E-01, E-03, Required tests, V-06, and the gate, and `aw ipd lint --phase review-finalize --agent` will be verified before committing.

AW-REVIEW: DONE
