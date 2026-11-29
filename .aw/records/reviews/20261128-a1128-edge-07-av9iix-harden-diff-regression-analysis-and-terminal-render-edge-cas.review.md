# Review findings: plan av9iix

- Subject-Id: av9iix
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
| `E-03`, `## Proposed changes` item 3 | Applied `_sanitize_untrusted_text` directly in `_fmt` and guarded `None` buckets only in `_render_inline` | Preserved multi-line JSON indentation in `_fmt` via line-by-line ANSI/control stripping and guarded `None`/non-dict buckets in both `_render_inline` and `_render_table` | PR-002: prevent flattening pretty-printed JSON and cover `_render_table` `None`-bucket crash |

### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. Yes: changes `pubrun diff` diffing, regression analysis, and terminal rendering sanitization contracts.
2. No: touches `src/pubrun/analysis/` (not private-data redaction, commit, worktree, or sandbox guards, though it adds terminal escape sanitization).
3. No: 4 execution items across 2 task groups in 3 cohesive modules under `src/pubrun/analysis/`.
4. Yes: `- Scope-Paths:` lists `src/pubrun/analysis/diff.py`, `src/pubrun/analysis/regression.py`, `src/pubrun/analysis/render.py`, `tests/test_cli_diff_bugs.py`, and `tests/test_diff_regression.py`.
5. Yes: a mistake in diffing or rendering could break `pubrun diff` output or existing test contracts.

### Step R1

- Checked: `src/pubrun/analysis/diff.py` (`_format_epoch`, `_normalize_manifest`, `compare_manifests`), `src/pubrun/analysis/regression.py` (`_open_regular_file_binary`, `diff_phase_timings`, `_extract_canonical_digest`, `_stream_git_patch`), and `src/pubrun/analysis/render.py` (`_format_array_diff`, `_fmt`, `_sanitize_untrusted_text`, `_render_inline`, `_summarize_change`, `_render_table`). All cited symbols resolve and match the described defects.

### Step R2

- Checked: E/V 1:1 bijection (`E-01`..`E-04` to `V-01`..`V-04`), `- Scope-Paths:`, `- Item-Dependencies:`, concrete pasted evidence demands, execution contract in `## Approval and execution gate`, and `aw ipd lint --phase review-finalize --agent`. Fixed missing execution-contract clauses (PR-001).

### Step R3

- Checked: ANSI OSC/CSI terminal escape sanitization in `render.py` and subprocess pipe-deadlock / NUL-byte / CWD-read boundaries in `regression.py`.

### Step R4

- Checked: correctness/data integrity, anti-regression invariants, testing/verification commands, KISS, right-sizing/conceptual density, and `## Spec / documentation sync`. Caught `_fmt` newline flattening risk and `_render_table` `None`-bucket gap (PR-002) and fixed both in place.

### Step S5

- Checked: open questions (`None`) and findings escalation (all findings `FIXED` in place; zero `OPEN` or `DEFERRED` findings).

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | Plan Executability (Rubric G / S7 gate) | `.aw/records/plans/pending/20261128-a1128-edge-07-av9iix-harden-diff-regression-analysis-and-terminal-render-edge-cas.ipd.md:129` (`## Approval and execution gate`) | Gate omitted the resolved-questions prerequisite, scope-fence justification rule, hard-MUST honesty rule, never-push rule, and instructed a hand-rolled move to `executed/` instead of the conditional runner/executor `aw ipd finalize` obligation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with the full execution contract including conditional runner/executor `aw ipd finalize` ownership (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | Anti-Regression (Rubric D / R4) | `src/pubrun/analysis/render.py:171-193,784-792` (`_fmt`, `_sanitize_untrusted_text`, `_render_table`), `.aw/records/plans/pending/20261128-a1128-edge-07-av9iix-harden-diff-regression-analysis-and-terminal-render-edge-cas.ipd.md:46,76` (`E-03`, `Proposed changes`) | Calling `_sanitize_untrusted_text` directly inside `_fmt` collapses newlines (`" ".join(cleaned.split())`), which would flatten `json.dumps(val, indent=2)` output for `dict`/`list` values; `_render_table` also calls `diff_report.get("<bucket>", {}).items()` without guarding `None`/non-dict buckets. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-03` and `## Proposed changes` item 3 to preserve multi-line JSON formatting via line-by-line ANSI/control stripping in `_fmt` and guard `None`/non-dict buckets in both `_render_inline` and `_render_table` (recommendation strength: `very strong`). |
