# Review findings: ipd jgjmr4

- Subject-Id: jgjmr4
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-06-jgjmr4-fix-cli-selector-report-diagnostics-hydration-and-methods-bu.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 7`, `error: 0`, `warning: 0`, `info: 7` `IPD-C802`). Clear, concise, active wording; no diagram required under Requirement 12(c).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: a1128-bugs`, `- Order: 6`, `- Scope-Paths:` (8 files: `src/pubrun/__main__.py`, `src/pubrun/report/crash_diag.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`, `src/pubrun/report/utils.py`, `src/pubrun/report/reproducibility.py`, `tests/test_report_checks_bugs.py`, `tests/test_structured_read_builders.py`), `- Item-Dependencies: executed:hm25wu`, 5 E-items in 5 task groups.

1. No: restores existing documented CLI, report, and hydration behavior without introducing new CLI flags, config keys, or manifest schema changes.
2. No: touches CLI/report modules only; does not touch secret-redaction, commit, worktree-isolation, merge, or sandbox code.
3. Yes: 5 E-items in 5 task groups across 6 production modules and 2 test files fixing 6 bugs.
4. Yes: `- Scope-Paths:` explicitly lists all 8 modified files.
5. Yes: regressions in `_get_manifest_path`, `build_resources_payload`, `diagnose_run`, or `hydrate_manifest_with_report` could misdirect `pubrun show` crash closeout, corrupt JSONL resource series, or alter exported bundles.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/__main__.py` (`_get_manifest_path`, `_resolve_direct_manifest_path`, `_run_inspect`), `src/pubrun/report/crash_diag.py` (`diagnose_run`, `_evaluate_applicability`), `src/pubrun/report/diagnostics.py` (`read_resource_series`, `build_resources_payload`, `iter_resources_jsonl`, `print_report`, `print_resources_report`, `format_resource_digest`), `src/pubrun/report/methods.py` (`generate_report`), `src/pubrun/report/utils.py` (`hydrate_manifest_with_report`), `src/pubrun/report/reproducibility.py` (`format_reproducibility_detail`), `src/pubrun/report/output.py` (`get_color_mode`, `set_color_mode`), `src/pubrun/reconcile/sidecar.py` (`load_reconciliation`), `tests/test_structured_read_builders.py` (`test_misaligned_tree_series_excluded_from_samples`), all seven test files, and prerequisite plan `hm25wu` (`.aw/records/plans/pending/20261128-a1128-bugs-04-hm25wu-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md`).
- Verified: every cited file, symbol, and dependency resolves accurately against the current workspace.

### Step R2

- Checked: E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`), `- Scope-Paths:` fence, `- Item-Dependencies: executed:hm25wu`, concrete non-tautological evidence in every `V-*`, runtime-demonstration reachability, and `## Approval and execution gate`.
- Found: `## Approval and execution gate` omitted the never-push rule, the explicit scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, and conditional runner/executor ownership of `aw ipd finalize`. Recorded as `PR-001` and fixed in place.

### Step R3

- Checked: security and privacy implications across `.pubrun.lock` parent fallback restriction, `reconciliation.json` sidecar reading, `exec` hydration suppression preservation, and color mode handling.
- Verified: restricting `.pubrun.lock` parent fallback prevents unintended mutation (`close_out_crashed_run`) of an unrelated parent run; reading `reconciliation.json` depends on `executed:hm25wu` for validated `adapter`/`reason` fields; preserving suppressed `python`/`packages` prevents leaking parent environment metadata into `exec` bundles.

### Step R4

- Checked: correctness and data integrity, architecture (reuses `load_reconciliation`, `hydrate_manifest_with_report`, and `get_color_mode`), anti-regression behavioral tests in `tests/test_report_checks_bugs.py` and `tests/test_structured_read_builders.py`, exact validation commands (`pytest` + `mypy`), right-sizing (5 E-items, 8 Scope-Paths), and `## Spec / documentation sync` truthfulness.
- Verified: no additional actionable defects found.

### Step S5

- Checked: `## Open questions` contains `None.`. `PR-001` was fixed in place (Low remediation risk). Zero open or deferred items remain, and zero human decisions are needed. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | R2 / Plan executability | `.aw/records/plans/pending/20261128-a1128-bugs-06-jgjmr4-fix-cli-selector-report-diagnostics-hydration-and-methods-bu.ipd.md#Approval and execution gate` | `## Approval and execution gate` omitted the never-push rule, the scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added all missing execution-contract clauses in place (recommendation strength: very strong). |
