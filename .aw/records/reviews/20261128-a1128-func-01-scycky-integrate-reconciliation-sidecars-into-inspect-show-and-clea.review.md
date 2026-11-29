# Review findings: plan scycky

- Subject-Id: scycky
- Subject-Type: plan
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Proofreading

### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Approval and execution gate` | Brief gate paragraph missing resolved-questions, scope-fence justification, never-push, and conditional finalize ownership | Replaced with full execution contract including conditional runner/executor `aw ipd finalize` ownership | PR-001: conform to plan-review execution-contract requirements |
| `## Deferred / out of scope (with reason)` | Deferred items named `cs3zg3` and `h3m06z` only in prose | Added `- Carrier: cs3zg3` and `- Carrier: h3m06z` | PR-002: satisfy `check.ipd-uncarried-obligation` |

### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. Yes: changes `pubrun inspect`, `pubrun show`, `pubrun show --json`, `assess_run`, and `pubrun clean` behavior and contracts.
2. No: touches `src/pubrun/report/`, `src/pubrun/__main__.py`, and `src/pubrun/status.py`.
3. No: 4 execution items across 3 task groups, 6 Scope-Paths.
4. Yes: `- Scope-Paths:` lists `crash_diag.py`, `diagnostics.py`, `reproducibility.py`, `__main__.py`, `status.py`, and `tests/test_reconcile_consumers.py`.
5. Yes: `safe_delete_run_dir` and `clean_runs` delete run directories; a bug in remote-lock verification could delete an active remote HPC run.

### Step R1

- Checked: `src/pubrun/report/crash_diag.py` (`diagnose_run`, `_evaluate_applicability`), `src/pubrun/report/diagnostics.py` (`print_report`, `build_show_payload`), `src/pubrun/report/reproducibility.py` (`_assess_capture_completeness`, `assess_run`), `src/pubrun/__main__.py` (`_run_inspect`), `src/pubrun/status.py` (`_inspect_run_lock`, `safe_delete_run_dir`, `clean_runs`), and `src/pubrun/reconcile/sidecar.py` (`load_reconciliation`). All cited symbols resolve.

### Step R2

- Checked: E/V 1:1 bijection (`E-01`..`E-04` to `V-01`..`V-04`), `- Scope-Paths:`, `- Item-Dependencies:`, concrete pasted evidence demands, runtime-demonstration reachability, execution contract in `## Approval and execution gate`, and `aw ipd lint --phase review-finalize --agent`. Fixed gate contract (PR-001) and deferred obligation carriers (PR-002).

### Step R3

- Checked: fail-closed remote-lock deletion rules (only valid, non-symlink, schema-valid, terminal `reconciliation.json` with `confidence == "authoritative"`), `manifest.json` immutability, and ANSI/control-character sanitization of external scheduler strings.

### Step R4

- Checked: correctness/data integrity, anti-regression invariants, testing/verification commands, KISS, right-sizing/conceptual density, and `## Spec / documentation sync` (delegated to sibling `cs3zg3`).

### Step S5

- Checked: open questions (`None`), findings escalation (all findings `FIXED` in place; zero `OPEN` or `DEFERRED` findings), and deferred obligation carriers (`cs3zg3`, `h3m06z`).

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | Plan Executability (Rubric G / S7 gate) | `.aw/records/plans/pending/20261128-a1128-func-01-scycky-integrate-reconciliation-sidecars-into-inspect-show-and-clea.ipd.md:152` (`## Approval and execution gate`) | Gate omitted the resolved-questions prerequisite, scope-fence justification rule, never-push rule, and conditional runner/executor `aw ipd finalize` ownership. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with the full execution contract including conditional runner/executor `aw ipd finalize` ownership (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | Structural Lint (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-func-01-scycky-integrate-reconciliation-sidecars-into-inspect-show-and-clea.ipd.md:106-107` (`## Deferred / out of scope (with reason)`) | Deferred items referenced sibling IPDs `cs3zg3` and `h3m06z` only in prose without typed `- Carrier: <id6>` lines required by `check.ipd-uncarried-obligation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: cs3zg3` and `- Carrier: h3m06z` under the two deferred bullets; `aw ipd lint --phase review-finalize --agent` exits `0` (`clean`) (recommendation strength: `very strong`). |
