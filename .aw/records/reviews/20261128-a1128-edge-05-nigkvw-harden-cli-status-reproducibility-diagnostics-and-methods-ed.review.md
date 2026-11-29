# Review findings: ipd nigkvw

- Subject-Id: nigkvw
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-edge-05-nigkvw-harden-cli-status-reproducibility-diagnostics-and-methods-ed.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 0`). Confirmed clear, concise, active wording and verified the `flowchart TD` diagram in `## Goal` matches `E-01` and Proposed changes item 1. No proofreading-only revisions were needed.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: a1128-edge`, `- Order: 5`, `- Scope-Paths:` (8 files: `src/pubrun/report/reproducibility.py`, `src/pubrun/status.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`, `src/pubrun/report/utils.py`, `src/pubrun/__main__.py`, `tests/test_status_bugs.py`, `tests/test_report_checks_bugs.py`), `- Item-Dependencies: none`, 5 E-items in 3 task groups.

1. No: aligns CLI, status, reproducibility, diagnostics, and methods edge cases with existing fail-closed and schema contracts in `docs/cli.md` and `docs/architecture.md`.
2. No: touches CLI/status/report modules only; does not touch secret-redaction, commit, worktree-isolation, merge, or sandbox code.
3. Yes: 5 E-items in 3 task groups across 6 production modules and 2 test files covering 13 edge-case findings (`EC-30`..`EC-42`).
4. Yes: `- Scope-Paths:` explicitly lists all 8 modified files.
5. Yes: regressions in `assess_manifest_reproducibility` (`--strict`/`--fail-on`), `status` crashed-run auto-closeout, or `diagnostics` JSONL emission could cause fail-open strict checks, unintended disk mutation on `--limit 0`, or broken report output.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/report/reproducibility.py` (`assess_manifest_reproducibility`, `_assess_capture_completeness`, `_finding_action_priority`, `should_fail_strict`, `_preflight_runtime`), `src/pubrun/status.py` (`RunInfo`, `load_manifest`, `_load_from_manifest`, `_load_from_lock`, `_enrich_from_manifest`, `can_safely_auto_close_crashed_run`, `close_out_crashed_run`, `_inspect_run_lock`, `find_run`, `sort_job_tasks`, `render_short_list`, `_validate_limit`, `_format_timestamp`, `_render_summary`, `clean_runs`), `src/pubrun/report/diagnostics.py` (`read_resource_series`, `build_resources_payload`, `print_resources_report`, `print_report`, `_read_capped_log_lines`, `iter_show_section_jsonl`, `draw_ascii_chart`), `src/pubrun/report/utils.py` (`hydrate_manifest_with_report`), `src/pubrun/report/methods.py` (`generate_report`), `src/pubrun/__main__.py` (`_run_report_multi`, `main`, `_run_status`, `_run_methods`, `_run_rerun`, `_run_inspect`, `_run_report`, `_run_roots`), `src/pubrun/report/json_output.py` (`emit_json`, `emit_jsonl`, `_neutralize_broken_stdout`), and all eight test files.
- Verified: all cited modules, symbols, and test files resolve accurately against the current workspace.

### Step R2

- Checked: E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`), `- Scope-Paths:` fence, `- Item-Dependencies: none`, concrete non-tautological evidence in every `V-*`, runtime-demonstration reachability, and `## Approval and execution gate`.
- Found: `## Approval and execution gate` omitted the never-push rule, the explicit scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, the hard-MUST paste-actual-runner-output rule, and conditional runner/executor ownership of `aw ipd finalize`. Recorded as `PR-001` and fixed in place.

### Step R3

- Checked: security and privacy implications across `stat.S_ISREG` FIFO guards, fail-closed `manifest_assessment_failed` in `reproducibility.py`, and non-spoofable `schema_version`/`state_dir` envelope keys.
- Verified: all changes strictly strengthen fail-closed and DoS/spoofing resistance.

### Step R4

- Checked: correctness and data integrity (UTF-8 error handling, `RunInfo` type validation, ASCII digit checks, epoch `0.0` preservation, finite float bounds, `--limit 0` non-mutation), architecture (reuses `_validate_limit` and `_neutralize_broken_stdout`), anti-regression behavioral tests in `tests/test_status_bugs.py` and `tests/test_report_checks_bugs.py`, exact validation commands (`pytest` + `mypy`), right-sizing (5 E-items, 8 Scope-Paths), and `## Spec / documentation sync` truthfulness.
- Verified: no additional actionable defects found.

### Step S5

- Checked: `## Open questions` contains `None.`. `PR-001` was fixed in place (Low remediation risk). Zero open or deferred items remain, and zero human decisions are needed. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | R2 / Plan executability | `.aw/records/plans/pending/20261128-a1128-edge-05-nigkvw-harden-cli-status-reproducibility-diagnostics-and-methods-ed.ipd.md#Approval and execution gate` | `## Approval and execution gate` omitted the never-push rule, the scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, the hard-MUST paste-actual-runner-output rule, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added all missing execution-contract clauses in place (recommendation strength: very strong). |
