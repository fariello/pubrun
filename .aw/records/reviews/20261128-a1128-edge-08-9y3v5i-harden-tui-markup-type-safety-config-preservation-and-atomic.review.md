# Review findings: plan 9y3v5i

- Subject-Id: 9y3v5i
- Subject-Type: plan
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Proofreading

### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Approval and execution gate` | Brief hand-rolled move instruction without full execution contract | Added resolved-questions gate, scope fence, honesty rule, path-scoped commit/never-push, and conditional runner/executor `aw ipd finalize` obligation | PR-001: conform to plan-review execution-contract requirements |
| `E-04`, `## Proposed changes` item 4 | Coerced `r.run_id` to `str` only in `ConfirmDeleteModal.compose` | Added `ActionsPanel.handle_deletion_result` to `run_id` string coercion | PR-002: prevent `TypeError` when slicing non-string `run_id` during deletion |

### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. Yes: changes TUI widget rendering, malformed `.pubrun.toml` save refusal, and archive collision naming.
2. No: touches `src/pubrun/tui/widgets/` (not private-data redaction, commit, worktree, or sandbox guards).
3. No: 5 execution items across 3 task groups in cohesive TUI widget modules.
4. Yes: `- Scope-Paths:` lists `details.py`, `diff.py`, `viewer.py`, `actions.py`, `resources.py`, `config.py`, `sidebar.py`, and `tests/test_tui_bugs.py`.
5. Yes: `ConfigPanel.save_settings` and `ActionsPanel.archive_selected_run` write user configuration and archive files on disk.

### Step R1

- Checked: `src/pubrun/tui/widgets/details.py` (`update_packages_pane`, `update_subprocesses_pane`, `update_general_pane`), `diff.py` (`populate_dropdowns`), `viewer.py` (`display_run_logs`), `resources.py` (`display_run`), `sidebar.py` (`_render_tree`), `config.py` (`load_settings`, `save_settings`, `tomllib`/`tomli` import), and `actions.py` (`ConfirmDeleteModal`, `archive_selected_run`, `handle_deletion_result`). All cited symbols resolve and match the described defects.

### Step R2

- Checked: E/V 1:1 bijection (`E-01`..`E-05` to `V-01`..`V-05`), `- Scope-Paths:`, `- Item-Dependencies:`, concrete pasted evidence demands, execution contract in `## Approval and execution gate`, and `aw ipd lint --phase review-finalize --agent`. Fixed missing execution-contract clauses (PR-001).

### Step R3

- Checked: Rich/Textual markup neutralization, symlink-loop handling (`ELOOP`) in `archive_selected_run`, and strict TOML parsing before overwriting `.pubrun.toml`.

### Step R4

- Checked: atomicity, anti-regression invariants, testing/verification commands, KISS, right-sizing/conceptual density, and `## Spec / documentation sync`. Caught missed non-string `run_id` slice in `ActionsPanel.handle_deletion_result` (PR-002) and fixed it in place.

### Step S5

- Checked: open questions (`None`) and findings escalation (all findings `FIXED` in place; zero `OPEN` or `DEFERRED` findings).

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | Plan Executability (Rubric G / S7 gate) | `.aw/records/plans/pending/20261128-a1128-edge-08-9y3v5i-harden-tui-markup-type-safety-config-preservation-and-atomic.ipd.md:153` (`## Approval and execution gate`) | Gate omitted the resolved-questions prerequisite, scope-fence justification rule, hard-MUST honesty rule, never-push rule, and instructed a hand-rolled move to `executed/` instead of the conditional runner/executor `aw ipd finalize` obligation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with the full execution contract including conditional runner/executor `aw ipd finalize` ownership (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | Correctness (Rubric A / R4) | `src/pubrun/tui/widgets/actions.py:537` (`ActionsPanel.handle_deletion_result`), `.aw/records/plans/pending/20261128-a1128-edge-08-9y3v5i-harden-tui-markup-type-safety-config-preservation-and-atomic.ipd.md:62,95` (`E-04`, `Proposed changes`) | `ActionsPanel.handle_deletion_result` slices `(self.run_info.run_id or run_dir.name)[:8]` without coercing `run_id` to `str`, raising `TypeError` on non-string lock `run_id` (EC-61). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-04` and `## Proposed changes` item 4 to coerce `r.run_id` to `str` in `ActionsPanel.handle_deletion_result` alongside `ConfirmDeleteModal.compose` (recommendation strength: `very strong`). |
