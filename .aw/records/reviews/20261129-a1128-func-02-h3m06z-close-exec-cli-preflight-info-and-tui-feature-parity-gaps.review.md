# Review findings: plan h3m06z

- Subject-Id: h3m06z
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Deferred / out of scope (with reason)` | Deferred rows lacked explicit `Carrier:` / `Carrier-Declined:` lines | Added `Carrier: cs3zg3` for doc updates and `Carrier-Declined:` for TUI `pubrun bundle` replacement | Satisfies `check.ipd-uncarried-obligation` |
| `## Approval and execution gate` | Brief gate without resolved-OQ prerequisite, scope-fence justification, never-push rule, or conditional runner/executor `aw ipd finalize` ownership | Full execution contract with resolved-OQ prerequisite, scope-fence justification (`--scope-reason`/`--scope-ack`), hard-MUST paste actual runner outputs, path-scoped `aw commit`, never-push, and conditional `aw ipd finalize` ownership | Satisfies plan-review S7 execution contract |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261128-a1128-func-02-h3m06z-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md` front matter, `E-01`..`E-05`, and `- Scope-Paths:`.
1. Yes — adds `"sample_hash"` to `pubrun exec --file-level` CLI choices, adds `force_console` to `pubrun --info`, and adds `entrypoint_executable` / `entrypoint_container_image` preflight check outcomes.
2. No — does not touch code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. No — five cohesive execution items in four task groups across CLI, reproducibility, and TUI widgets.
4. Yes — `- Scope-Paths:` lists `src/pubrun/__main__.py, src/pubrun/report/reproducibility.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/diff.py, tests/test_exec_consumers.py, tests/test_tui.py`.
5. No — additive CLI/preflight/TUI parity changes; no destructive file operations or migrations.

Tier: `standard`

### Step R1

- Checked: `src/pubrun/__main__.py` (`exec_parser`, `_show_info`), `src/pubrun/report/reproducibility.py` (`_preflight_source`), `src/pubrun/analysis/regression.py` (`build_regression_deltas`), `src/pubrun/tui/widgets/actions.py` (`_build_rerun_command`), `src/pubrun/tui/widgets/details.py` (`RunDetailsView`), and `src/pubrun/tui/widgets/diff.py` (`DiffView`).
- Verified: every cited symbol and parity gap (`FUNC-02`, `FUNC-03`, `FUNC-04`, `FUNC-08`) matches the repository source.

### Step R2

- Checked: `E-01`..`E-05` and `V-01`..`V-05` 1:1 bijection, dependency chain (`E-05` depends on `E-01..E-04`; plan depends on `executed:scycky`), `- Scope-Paths:`, and concrete pasted evidence requirements. Fixed missing carrier declarations on deferred items (`PR-002`) and incomplete execution contract in `## Approval and execution gate` (`PR-001`).

### Step R3

- Checked: offline, read-only, `max_hash_bytes`-bounded preflight verification in `_preflight_source`; `_escape_markup` escaping for all external strings rendered in `RunDetailsView` and `DiffView`. No security or privacy regressions introduced.

### Step R4

- Checked: right-sizing (5 focused E-items, 7 Scope-Paths), pure TUI formatting helpers testable without optional `textual`, behavioral regression tests (no code-pinning), and doc sync tracked in sibling child IPD `cs3zg3`.

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (both rows now carry explicit `Carrier:` / `Carrier-Declined:`), and findings `PR-001`..`PR-002` (both fixed in place, Low Remediation Risk). Zero blocking open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | UNDER-SCOPE | Plan Review S7 execution contract | `.aw/records/plans/pending/20261128-a1128-func-02-h3m06z-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md:152` (`## Approval and execution gate`) | Execution gate omitted resolved-open-questions prerequisite, scope-fence justification (`--scope-reason`/`--scope-ack`), explicit never-push rule, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded `## Approval and execution gate` with the full execution contract (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | `check.ipd-uncarried-obligation` | `.aw/records/plans/pending/20261128-a1128-func-02-h3m06z-close-exec-cli-preflight-info-and-tui-feature-parity-gaps.ipd.md:102-103` (`## Deferred / out of scope (with reason)`) | Deferred rows lacked explicit `Carrier:` / `Carrier-Declined:` declarations, which fails `aw ipd lint --phase review-finalize` with `check.ipd-uncarried-obligation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `Carrier: cs3zg3` for doc updates and `Carrier-Declined:` for TUI `pubrun bundle` replacement (recommendation strength: `very strong`). |
