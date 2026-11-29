# Review findings: plan yr2aww

- Subject-Id: yr2aww
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `E-01` | Listed `ConfirmDeleteModal` in `actions.py` but omitted `ConfirmBulkPruneModal` | Added `ConfirmBulkPruneModal` to `E-01` | `ConfirmBulkPruneModal` renders user-supplied `older_than` and `status_filter` in a `Label` (`actions.py:225-228`) and is vulnerable to `MarkupError` |
| `## Approval and execution gate` | Brief gate without resolved-OQ prerequisite, scope-fence justification, never-push rule, or conditional runner/executor `aw ipd finalize` ownership | Full execution contract with resolved-OQ prerequisite, scope-fence justification (`--scope-reason`/`--scope-ack`), hard-MUST paste actual runner outputs, path-scoped `aw commit`, never-push, and conditional `aw ipd finalize` ownership | Satisfies plan-review S7 execution contract |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261128-a1128-bugs-08-yr2aww-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md` front matter, `E-01`..`E-05`, and `- Scope-Paths:`.
1. No — fixes internal TUI widget bugs without changing a spec, CLI option, file format, or public contract.
2. No — does not touch code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. No — five cohesive execution items across seven TUI modules and one TUI test file.
4. Yes — `- Scope-Paths:` lists `src/pubrun/tui/app.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/config.py, src/pubrun/tui/widgets/diff.py, src/pubrun/tui/widgets/viewer.py, src/pubrun/tui/widgets/resources.py, tests/test_tui_bugs.py`.
5. Yes — touches destructive bulk-prune/delete flows and archive writes (`E-02`), where a mistake could lose run data.

Tier: `standard`

### Step R1

- Checked: `src/pubrun/tui/app.py`, `src/pubrun/tui/widgets/details.py`, `src/pubrun/tui/widgets/actions.py`, `src/pubrun/tui/widgets/config.py`, `src/pubrun/tui/widgets/diff.py`, `src/pubrun/tui/widgets/viewer.py`, and `src/pubrun/tui/widgets/resources.py`.
- Verified: every cited class, method, widget ID, and defect (`BUG-47` through `BUG-52`) matches the repository source.

### Step R2

- Checked: `E-01`..`E-05` and `V-01`..`V-05` 1:1 bijection, dependency chain (`E-02..E-04` depend on `E-01`; `E-05` depends on `E-01..E-04`), `- Scope-Paths:`, `- Item-Dependencies:`, and concrete pasted evidence requirements. Fixed missing `ConfirmBulkPruneModal` in `E-01` (`PR-002`) and incomplete execution contract in `## Approval and execution gate` (`PR-001`).

### Step R3

- Checked: destructive bulk-prune/delete TOCTOU mitigation (`E-02`), atomic archive write with symlink and parent confinement (`E-02`), and symlink + read-bound guard on `events.jsonl` in `RunResourcesView` (`E-03`). All changes strengthen safety and prevent data loss or symlink traversal.

### Step R4

- Checked: right-sizing (5 focused E-items, 8 Scope-Paths), behavioral Textual `run_test()` regression coverage (no code-pinning), deferral of `BUG-53` (Medium-High complexity/functionality risk), and whole-Set `pytest` + three-platform `mypy` verification (`E-05`/`V-05`).

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (`BUG-53`), and findings `PR-001`..`PR-002` (both fixed in place, Low Remediation Risk). Zero blocking open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | UNDER-SCOPE | Plan Review S7 execution contract | `.aw/records/plans/pending/20261128-a1128-bugs-08-yr2aww-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md:146` (`## Approval and execution gate`) | Execution gate omitted resolved-open-questions prerequisite, scope-fence justification (`--scope-reason`/`--scope-ack`), explicit never-push rule, hard-MUST wording for pasting actual runner outputs, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded `## Approval and execution gate` with the full execution contract (recommendation strength: `very strong`). |
| PR-002 | LOW | UNDER-SCOPE | Plan Review R2 / R4 (`BUG-47` coverage) | `src/pubrun/tui/widgets/actions.py:225-228` (`ConfirmBulkPruneModal.compose`) | `ConfirmBulkPruneModal` renders user-supplied `older_than` and `status_filter` inside a `Label`, which can raise `MarkupError` on bracketed input, but `E-01` only listed `ConfirmDeleteModal`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `ConfirmBulkPruneModal` to `E-01` (recommendation strength: `strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `check.ipd-uncarried-obligation` | `.aw/records/plans/pending/20261128-a1128-bugs-08-yr2aww-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md:95` (`## Deferred / out of scope (with reason)`) | Deferred row for `BUG-53` had no durable carrier declaration (`Carrier:`, `Carrier-Evidence:`, or `Carrier-Declined:`), which fails `aw ipd lint --phase review-finalize` with `check.ipd-uncarried-obligation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `Carrier-Declined:` recording the Set-level deferral and Medium-High complexity/functionality risk (recommendation strength: `very strong`). |
