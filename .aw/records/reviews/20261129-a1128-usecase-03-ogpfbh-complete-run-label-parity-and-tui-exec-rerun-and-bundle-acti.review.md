# Review findings: plan ogpfbh

- Subject-Id: ogpfbh
- Subject-Type: plan
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `E-03` Expected outcome | Claimed `_build_rerun_command` returns a `List[str]` (`["./target/release/solver", "--iters", "100"]`) | Corrected to preserve `str` return type (`"./target/release/solver --iters 100"`, with `cd <cwd>` prefix when `cwd` is set) | Matches `src/pubrun/tui/widgets/actions.py::_build_rerun_command` (`-> str`) |
| `## Deferred / out of scope (with reason)` | Deferred `UC-10` and `UC-09` rows lacked durable carrier declarations | Added `Carrier-Declined:` for both rows | Satisfies `check.ipd-uncarried-obligation` |
| `## Approval and execution gate` | Brief gate without scope-fence justification, never-push, resolved-OQ prerequisite, or conditional runner/executor ownership | Full execution contract with resolved-OQ prerequisite, scope-fence justification (`--scope-reason`/`--scope-ack`), hard-MUST paste actual runner outputs, path-scoped `aw commit`, never-push, and conditional `aw ipd finalize` ownership | Satisfies plan-review S7 execution contract and technical writing standard reqs 5 and 7 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261128-a1128-usecase-03-ogpfbh-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md` front matter, E-01..E-05, and `- Scope-Paths:`.
1. Yes — adds `label` shortcut to `pubrun.start()`/`pubrun.tracked_run()`, adds `PUBRUN_LABEL` env var, adds `run_label` to `pubrun status --json` and `status -i`/`-v`, and adds an `Export Share-Safe Bundle` action to TUI `ActionsPanel`.
2. Yes — touches share-safe bundle export (`pubrun.bundle.export.export_bundle`) vs unredacted raw archive warning in `ActionsPanel`.
3. No — five cohesive execution items in three task groups across seven Scope-Paths.
4. Yes — `- Scope-Paths:` lists `src/pubrun/config.py, src/pubrun/tracker.py, src/pubrun/status.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/details.py, docs/api.md, tests/test_label_and_tui_parity.py`.
5. Yes — adds public config/env/JSON fields and touches share-safe bundle redaction UX.

Tier: `standard`

### Step R1

- Checked: `src/pubrun/config.py` (`_CORE_SHORTCUTS`, `_resolve_layers_with_anchor`), `src/pubrun/status.py` (`RunInfo`, `filter_runs`, `render_inspect`, `render_verbose_list`), `src/pubrun/tui/widgets/actions.py` (`_build_rerun_command`, `archive_selected_run`), `src/pubrun/tui/widgets/details.py` (`update_general_pane`), and `src/pubrun/bundle/export.py` (`export_bundle`).
- Verified: every cited symbol exists; caught and fixed `E-03`'s incorrect `List[str]` return-type description for `_build_rerun_command` (`PR-003`).

### Step R2

- Checked: `E-01`..`E-05` and `V-01`..`V-05` 1:1 mapping, dependency chain (`executed:ll3flk`, `E-02` depends on `E-01`, `E-04` depends on `E-01..E-02`, `E-05` depends on `E-01..E-04`), and concrete pasted evidence requirements. Fixed missing carrier declarations on deferred `UC-10`/`UC-09` (`PR-002`) and incomplete execution gate (`PR-001`).

### Step R3

- Checked: share-safe bundle export delegates to `pubrun.bundle.export.export_bundle` (which strips sensitive env vars), while raw local archive is explicitly labeled unredacted/not share-safe. `V-04` verifies secret stripping in the exported bundle.

### Step R4

- Checked: `label` / `PUBRUN_LABEL` follows the exact layer precedence of `group` / `PUBRUN_GROUP`, `docs/api.md` sync is included in `E-05`, and full `pytest` plus `tests/test_reconciliation_downstream_use_cases.py` is required in `V-05`.

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (`UC-10` and `UC-09` now carry `Carrier-Declined:`), and findings `PR-001`..`PR-003` (all fixed in place, Low Remediation Risk). Zero blocking open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | UNDER-SCOPE | Plan Review S7 execution contract | `.aw/records/plans/pending/20261128-a1128-usecase-03-ogpfbh-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md:143` (`## Approval and execution gate`) | Execution gate omitted scope-fence justification (`--scope-reason`/`--scope-ack`), explicit never-push rule, resolved-open-questions prerequisite, hard-MUST wording for pasting actual runner outputs, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded `## Approval and execution gate` with the full execution contract (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | `check.ipd-uncarried-obligation` | `.aw/records/plans/pending/20261128-a1128-usecase-03-ogpfbh-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md:88-89` (`## Deferred / out of scope (with reason)`) | Deferred rows for `UC-10` and `UC-09` had no durable carrier declarations (`Carrier:`, `Carrier-Evidence:`, or `Carrier-Declined:`), which fails `aw ipd lint --phase review-finalize` with `check.ipd-uncarried-obligation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `Carrier-Declined:` to both deferred rows; `aw ipd lint --phase review-finalize` exits `0` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | IN-SCOPE | Plan Review R1 / R2 | `.aw/records/plans/pending/20261128-a1128-usecase-03-ogpfbh-complete-run-label-parity-and-tui-exec-rerun-and-bundle-acti.ipd.md:49` (`E-03`), `src/pubrun/tui/widgets/actions.py:63` (`_build_rerun_command`) | `E-03` stated `_build_rerun_command` returns `["./target/release/solver", "--iters", "100"]` (`List[str]`), whereas `src/pubrun/tui/widgets/actions.py::_build_rerun_command` returns a shell-quoted `str`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-03` Expected outcome to preserve the `str` return type and specify the emitted shell command string (recommendation strength: `very strong`). |
