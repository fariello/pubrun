---
subject: 48cuf-zix64
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/48cuf-zix64.jsonl; use aw show 48cuf-zix64; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 48cuf-zix64

## Round 1

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` (Mermaid diagram) | Unquoted node labels containing `#`, `:`, `+`, `/` | Quoted all Mermaid node labels | Prevent Mermaid syntax errors (PR-004) |
| `## Detailed Implementation Checklist (TODO)` | No mention of sibling `70vug-war37` overlap on `details.py` empty-state widgets | Added sibling overlap rule referencing `70vug-war37` E-03 (`#pkg-empty-state`, `#sub-empty-state`) | Prevent duplicate empty-state widgets if `70vug-war37` executes first (PR-002) |
| `## Deferred / out of scope (with reason)` | Deferred `UX-17` bullet lacked `Carrier: 84hum-cob40` | Added `- Carrier: 84hum-cob40` | Satisfies `check.ipd-uncarried-obligation` (PR-001) |
| `## Approval and execution gate` | Omitted never-push rule, `--scope-reason`/`--scope-ack`, and conditional `aw ipd finalize` ownership | Expanded with full S7 execution contract | Satisfies Plan Review S7 execution contract (PR-003) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. No. Changes are confined to TUI widgets; no spec or public CLI/API/file-format contract changes.
2. No. Does not touch private-data guards, commit helpers, worktree isolation, or sandbox code.
3. Moderate. Touches 6 TUI widget files + 1 test file across 4 task groups (5 E-items) -> `standard` tier.
4. Yes. `- Scope-Paths:` lists all 7 files.
5. Moderate. Could regress TUI widget behavior or duplicate sibling `70vug-war37` empty-state widgets if not guarded.

### Step R1

- Checked: `src/pubrun/config.py::resolve_config_with_provenance`, `src/pubrun/report/crash_diag.py::diagnose_run`, `format_crash_banner`, `src/pubrun/analysis/regression.py::build_regression_deltas`, and all cited methods in `sidebar.py`, `details.py`, `diff.py`, `config.py`, `resources.py`, and `actions.py`.
- Verified: every cited symbol resolves cleanly.

### Step R2

- Checked: E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`), `- Scope-Paths:`, `- Item-Dependencies: executed:82vut-gez48`, deferred carrier (`PR-001`), and S7 execution contract (`PR-003`).

### Step R3

- Checked: security and privacy across all 5 E-items. Markup escaping (`rich.text.Text` / `_escape_markup`) prevents Rich/Textual markup injection; `ConfigPanel` avoids silently persisting `PUBRUN_*` env overrides into `.pubrun.toml`; no network calls, secrets, or privilege boundaries touched.

### Step R4

- Checked: architecture, anti-regression, testing, right-sizing, and cross-plan overlap with `70vug-war37` (`PR-002`). All 5 E-items reuse canonical modules (`crash_diag`, `regression`, `config.resolve_config_with_provenance`) and have behavioral pytest + mypy validation.

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (`UX-17` now carries `Carrier: 84hum-cob40`), and findings `PR-001`..`PR-004` (all fixed in place, Low Remediation Risk). Zero blocking open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | `check.ipd-uncarried-obligation` | `.aw/records/plans/pending/20261128-a1128-uiux-02-48cuf-zix64-improve-tui-empty-states-search-shortcuts-crash-diff-parity.ipd.md:112` (`## Deferred / out of scope (with reason)`) | Deferred `UX-17` bullet lacked a durable `- Carrier: 84hum-cob40` declaration, which fails `aw ipd lint --phase review-finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: 84hum-cob40` (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | R4 Sibling overlap | `.aw/records/plans/pending/20261128-a1128-uiux-02-48cuf-zix64-improve-tui-empty-states-search-shortcuts-crash-diff-parity.ipd.md:42` (`E-01`) vs `.aw/records/plans/pending/20261128-a1128-sdoc-03-70vug-war37-improve-tui-labels-archive-warning-empty-states-and-help.ipd.md:92` (`E-03`) | Both `48cuf-zix64` E-01 and sibling `70vug-war37` E-03 add empty-state `Static` banners for `#packages-table` and `#subprocesses-table` in `src/pubrun/tui/widgets/details.py`; `48cuf-zix64` lacked a sibling-overlap guard. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added sibling-overlap rule instructing the executor to reuse `#pkg-empty-state`/`#sub-empty-state` if `70vug-war37` already shipped them (recommendation strength: `strong`). |
| PR-003 | LOW | UNDER-SCOPE | Plan Review S7 execution contract | `.aw/records/plans/pending/20261128-a1128-uiux-02-48cuf-zix64-improve-tui-empty-states-search-shortcuts-crash-diff-parity.ipd.md:166` (`## Approval and execution gate`) | Execution gate omitted explicit never-push rule, `--scope-reason`/`--scope-ack` justification, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `## Approval and execution gate` with the complete S7 execution contract (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | Technical writing req. 12 (Mermaid) | `.aw/records/plans/pending/20261128-a1128-uiux-02-48cuf-zix64-improve-tui-empty-states-search-shortcuts-crash-diff-parity.ipd.md:28` (`## Goal`) | Mermaid node labels contained unquoted `#`, `:`, `+`, and `/` characters. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Quoted all Mermaid node labels (recommendation strength: `strong`). |


## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-uiux-02-48cuf-zix64-improve-tui-empty-states-search-shortcuts-crash-diff-parity.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`. The plan was tracked and unchanged (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 0`) before edits. Verified the Mermaid diagram in `Goal` matches the text (quoted labels, requirement 12), expanded `Continuous Integration (CI)`, tightened E-01..E-05 and V-01..V-05 to eliminate ambiguity and technical hazards, and structured the 5-point execution contract.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Sibling overlap rule & E-01 | Named only `70vug-war37` on `details.py`; omitted `no-tui` import guard, `Tree.select_node` selection mechanics, lock-only hide behavior, and markup-safe search-miss text | Notes `70vug-war37`, `54ves-jes61`, `66jeq-rop67`; requires keeping new `textual`/`rich` imports inside `details.py`'s `try`/`except ImportError:` block; standardizes `#pkg-empty-state`/`#sub-empty-state` (hidden on `on_mount`, `show_onboarding`, and lock-only runs, `Text(...)` for search queries); specifies `tree.move_cursor` + `tree.select_node` on `Input.Submitted` | PR-006; Requirements 5 and 6 |
| E-02 & Proposed change #2 | E-02 omitted `broken pipe` while Proposed change #2 included it | Unified on `(STATUS_FAILED, STATUS_CRASHED, STATUS_INTERRUPTED, STATUS_BROKEN_PIPE)` imported from `pubrun.status` with `run_ref=r.run_id or r.run_dir.name` | PR-007; Requirement 4 |
| E-03 & Proposed change #3 | Omitted backward-compatible `extensions=None` default, delta-only empty-summary guard, and Clear-button cache reset | Keeps `extensions: Optional[Dict[str, Any]] = None`, suppresses `"No differences detected..."` when active regression deltas exist, clears cached diff state on `#btn-clear-diff`, and initializes `#btn-toggle-diff-wrap` to `"Wrap: OFF"` | PR-007; Requirements 5 and 6 |
| E-04 & Proposed change #4 | Allowed `run_worker(..., thread=True)` for `run_bulk_prune`; did not detail `resolve_config_with_provenance` `"env"` layer or `RunResourcesView.clear()` | Requires `self.call_after_refresh(...)` only (forbidding `run_worker(..., thread=True)` due to `contextlib.redirect_stdout`/`redirect_stderr` thread-unsafety and `pilot.pause()` determinism) with input snapshots + `is_mounted`/request-counter guard; details `PUBRUN_OUTPUT_DIR` / `PUBRUN_IMPORT_MODE` and markup-safe `#cfg-env-notice`; wraps `RunResourcesView.clear()` too | PR-005, PR-008; Requirements 5 and 6 |
| Required tests, V-01..V-05, Gate | Omitted `-p randomly`, `test_package_lifecycle.py`, `test_timing_consumers.py`, `no-tui` import check, `V-04` deferred-loading check, three-platform `mypy`, and plan ID in gate | Added all missing test/import/mypy checks, deferred-loading check in `V-04`, and structured 5-point gate naming `aw commit 48cuf-zix64 -- <paths>` and `aw ipd finalize 48cuf-zix64` | PR-009; Requirements 2, 6, and 9 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| (none) | - | No unresolved ambiguities remain after in-place revisions. | None | None | very strong |

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-uiux`, `- Order: 2`, `- Item-Dependencies: executed:82vut-gez48`), seven Scope-Paths, five E-items across four task groups, and sibling plans `82vut-gez48` and `70vug-war37`.

1. No: changes are confined to optional TUI widgets and TUI tests; no spec, CLI option, manifest schema, or public API contract changes.
2. No: does not touch private-data bundle/redaction guards, commit helpers, worktree isolation, or sandbox code (`ConfigPanel` only surfaces provenance and avoids overwriting untouched local keys).
3. Yes, moderately: five E-items across four task groups touching six TUI widget modules and `tests/test_tui_widgets.py`.
4. Yes: `- Scope-Paths:` lists all seven files explicitly.
5. Yes, moderately: a mistake in `details.py` imports breaks `no-tui` CI, and using `run_worker(..., thread=True)` in `actions.py` races with `contextlib.redirect_stdout`/`redirect_stderr` and breaks existing tests.

AW-TIER: standard

### Step R1

- Checked: independently verified every cited file, symbol, and existing test against the repository tree: `src/pubrun/tui/widgets/sidebar.py:36-111` (`RunsSidebar._render_tree:73-107`, `on_input_changed:109-111`); `src/pubrun/tui/app.py:195-202,241-247` (`action_focus_search`, `on_tree_node_selected`); `src/pubrun/tui/widgets/details.py:10-27,206-511` (`try`/`except ImportError:` block, `RunDetailsView.compose`, `on_mount`, `show_onboarding`, `update_general_pane`, `update_packages_pane`, `update_subprocesses_pane`, `on_input_changed`); `src/pubrun/tui/widgets/diff.py:22-240` (`DiffView.compose`, `on_button_pressed`, `run_difference`, `render_diff_report`); `src/pubrun/tui/widgets/config.py:187-408` (`ConfigPanel.compose`, `load_settings`, `save_settings`); `src/pubrun/tui/widgets/resources.py:108-173` (`RunResourcesView.clear`, `display_run`); `src/pubrun/tui/widgets/actions.py:548-588` (`ActionsPanel.run_bulk_prune` using `contextlib.redirect_stdout`/`redirect_stderr`); `src/pubrun/config.py:323-416,512-540` (`_resolve_layers_with_anchor`, `resolve_config_with_provenance` `"env"` layer keys); `src/pubrun/report/crash_diag.py:1636,1996` (`diagnose_run`, `format_crash_banner`); `src/pubrun/analysis/regression.py:1470` (`build_regression_deltas`); `src/pubrun/status.py:37` (`STATUS_BROKEN_PIPE = "broken pipe"`); `tests/test_tui_bugs.py:239,264,389,427,907`; `tests/test_tui_widgets.py:343,889,906-911,944,977,991,999,2110-2262`.
- Found: `PR-005`..`PR-009`.

### Step R2

- Checked: `E-01`..`E-05` <-> `V-01`..`V-05` 1:1 bijection, `- Scope-Paths:` completeness, `- Item-Dependencies: executed:82vut-gez48`, deferred carrier (`Carrier: 84hum-cob40`), runtime-demonstration reachability via live `app.run_test(...)` tests, and 5-point execution contract. Caught missing `V-04` check for deferred loading paint and missing `no-tui` import / three-platform `mypy` checks in `V-01`/`V-05` (`PR-009`).

### Step R3

- Checked: full security and privacy rubric. Verified all dynamic/plain-text strings in `sidebar.py` (`Text(...)`), `details.py` (`_escape_markup` on `format_crash_banner`, `Text(...)` on `#pkg-empty-state`), `config.py` (`Text(...)` on `#cfg-env-notice`), and `resources.py` (`Text(...)` on `display_run`/`clear`) prevent Rich/Textual markup injection. Verified `ConfigPanel.save_settings()` avoids silently persisting `PUBRUN_OUTPUT_DIR` into `.pubrun.toml` unless explicitly edited. Verified removing `run_worker(..., thread=True)` prevents unsafe concurrent mutation of process-global `sys.stdout`/`sys.stderr` in `ActionsPanel.run_bulk_prune`.

### Step R4

- Checked: engineering rubric A (concurrency/thread-safety in `run_bulk_prune` -> `PR-005`, cache/state reset in `DiffView` -> `PR-007`), C (reuse of canonical `crash_diag`, `regression`, `resolve_config_with_provenance`), D (anti-regression on `no-tui` CI, `tests/test_tui_widgets.py:343,910,2224-2232`, `tests/test_tui_bugs.py:239,264,427,907`, `tests/test_package_lifecycle.py`, `tests/test_timing_consumers.py`), E (concrete randomized pytest + three-platform `mypy` + `no-tui` import check), F (KISS, UX, markup safety), right-sizing (5 focused items), and truthful `Spec / documentation sync`.

### Step R7

- Checked: Set `a1128-uiux` (`82vut-gez48` prerequisite `reviewed`, `93suc-fig51` CLI-only) and overlapping TUI plans (`70vug-war37` `reviewed` adds `#pkg-empty-state`/`#sub-empty-state` in `details.py` and hints in `config.py`/`actions.py`; `54ves-jes61` and `66jeq-rop67` harden markup escaping in `config.py`/`details.py`/`actions.py`). Aligned widget IDs (`#pkg-empty-state`, `#sub-empty-state`), lock-only hide behavior, and `no-tui` import guards with `70vug-war37` and expanded the sibling overlap rule.

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (`Carrier: 84hum-cob40`), and Round 2 findings `PR-005`..`PR-009`. All five findings had Low remediation risk and were fixed in place; all decisions are reversible (`Reversible: yes`). Zero open or blocking questions remain for the human.

### Step S6

- Checked: whether Round 2 edits require another pass. No `E-*` or `V-*` items were added or removed, `- Scope-Paths:` and `- Item-Dependencies:` did not change, every Round 2 fix was swept across `E-01`..`E-05`, `Project conventions`, `Proposed changes`, `Required tests / validation`, `V-01`..`V-05`, and `Approval and execution gate`, and no new ambiguities were introduced. `aw ipd lint --phase review-finalize --agent` will be verified before committing.

AW-REVIEW: DONE

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-005 | HIGH | IN-SCOPE | R4 A/D concurrency and test determinism | `48cuf-zix64:68,112`; `src/pubrun/tui/widgets/actions.py:567` (`contextlib.redirect_stdout`/`redirect_stderr`); `tests/test_tui_bugs.py:239,264,389,427`; `tests/test_tui_widgets.py:889,906-911,991,999` | Proposed change #4 allowed `run_worker(..., thread=True)` for `DiffView.run_difference()` and `ActionsPanel.run_bulk_prune()`. Running `contextlib.redirect_stdout`/`redirect_stderr` in a worker thread mutates process-global stdio concurrently with Textual's main loop, and `run_worker(..., thread=True)` does not finish under the single `await pilot.pause()` used by seven existing tests. Deferred callbacks also need input snapshots and `is_mounted`/request-counter guards. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-04 and Proposed change #4 to require `self.call_after_refresh(...)` on the main event loop (explicitly forbidding `run_worker(..., thread=True)` for `run_bulk_prune`), snapshot inputs at call time, guard callbacks with `self.is_mounted` + monotonic request counter, preserve line 0 error behavior (`tests/test_tui_widgets.py:910`), and add deferred-loading verification in V-04. Recommendation strength: very strong. |
| PR-006 | HIGH | UNDER-SCOPE | R4 D / R2 `no-tui` import safety and E-01 mechanics | `src/pubrun/tui/widgets/details.py:10-27`; `.github/workflows/ci.yml:69-88` (`no-tui`); `src/pubrun/tui/app.py:241-247` (`on_tree_node_selected`); `70vug-war37:97-105`; `48cuf-zix64:43,49,98-99` | E-01 did not require new `textual`/`rich` imports (`Key`, `Text`) to stay inside `details.py`'s `try`/`except ImportError:` block (breaking `no-tui` CI if imported at top level), did not require hiding `#pkg-empty-state`/`#sub-empty-state` on `on_mount`, `show_onboarding`, and lock-only runs or escaping bracketed search queries with `Text(...)`, and did not specify `tree.move_cursor` + `tree.select_node` in `RunsSidebar.on_input_submitted` so `Tree.NodeSelected` fires. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-01, Proposed change #1, Sibling overlap rule, and Project conventions to guard new `details.py` imports for `no-tui`, align `#pkg-empty-state`/`#sub-empty-state` lifecycle and `Text(...)` escaping with `70vug-war37`, specify `tree.move_cursor` + `tree.select_node` for `Input.Submitted`, and preserve `"No runs found"` on empty disk (`tests/test_tui_widgets.py:343`). Recommendation strength: very strong. |
| PR-007 | MEDIUM | IN-SCOPE | R4 A/D `DiffView` state and E-02 status parity | `src/pubrun/tui/widgets/diff.py:90-91,161,238-240`; `tests/test_tui_bugs.py:907`; `tests/test_tui_widgets.py:944,977`; `src/pubrun/status.py:37` (`STATUS_BROKEN_PIPE`); `48cuf-zix64:56,61,102,105-107` | `DiffView.render_diff_report` needs `extensions: Optional[Dict[str, Any]] = None` for existing callers, must suppress `"No differences detected..."` when active regression deltas exist, and `#btn-clear-diff` must clear the cached diff report so toggling wrap does not resurrect cleared output. E-02 omitted `STATUS_BROKEN_PIPE` (`"broken pipe"`) despite Proposed change #2 naming it. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Unified E-02 and Proposed change #2 on `(STATUS_FAILED, STATUS_CRASHED, STATUS_INTERRUPTED, STATUS_BROKEN_PIPE)` imported from `pubrun.status`, and updated E-03, Proposed change #3, and V-03 with optional `extensions=None`, delta-only summary guard, Clear-button cache reset, and `"Wrap: OFF"` initialization. Recommendation strength: strong. |
| PR-008 | MEDIUM | IN-SCOPE | R1 / R4 A `ConfigPanel` provenance and `RunResourcesView` | `src/pubrun/config.py:346-403`; `src/pubrun/tui/widgets/config.py:274-286,354-376`; `src/pubrun/tui/widgets/resources.py:120-125`; `tests/test_tui_widgets.py:2209-2235` | Among `ConfigPanel`'s nine form fields, `core.output_dir` (`PUBRUN_OUTPUT_DIR`) is the only field in `resolve_config_with_provenance()`'s `"env"` layer (while `PUBRUN_IMPORT_MODE` lives in `_config_boot`), and explicit edits to `#cfg-output-dir` must still save even when `PUBRUN_OUTPUT_DIR` is set (`tests/test_tui_widgets.py:2224-2232`); `#cfg-env-notice` also needs markup-safe `Text(...)` rendering and hidden-when-empty state, and `RunResourcesView.clear()` should match `display_run()`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Clarified E-04 and Proposed change #4 on `"env"`-layer provenance (`core.output_dir` / `PUBRUN_OUTPUT_DIR`, plus `PUBRUN_IMPORT_MODE`), markup-safe `#cfg-env-notice`, preserving explicit-edit saves, and wrapping `RunResourcesView.clear()` in `Text(...)`. Recommendation strength: strong. |
| PR-009 | MEDIUM | UNDER-SCOPE | R4 E / R2 CI validation and gate | `48cuf-zix64:127-128,158,163,172`; `.github/workflows/ci.yml:45,69-88,257-262` | Validation omitted `-p randomly`, `tests/test_package_lifecycle.py`, `tests/test_timing_consumers.py`, a `no-tui` import check for `details.py`, deferred-loading verification in `V-04`, and CI's three-platform `mypy` checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`); gate omitted `48cuf-zix64` in `aw commit` and `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `Required tests / validation`, `V-01`, `V-04`, `V-05`, and the 5-point `Approval and execution gate` with all missing checks and explicit `48cuf-zix64` commands. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | How should `DiffView.run_difference()` and `ActionsPanel.run_bulk_prune()` defer compute past loading paint? | `self.call_after_refresh(...)` on the main event loop with input snapshot and `is_mounted` + monotonic request counter | `run_worker(..., thread=True)` | `run_bulk_prune` uses process-global `contextlib.redirect_stdout`/`redirect_stderr` (unsafe in a thread) and seven existing tests assert after a single `await pilot.pause()` | yes |
| D-2 | Which statuses trigger `=== CRASH DIAGNOSIS ===` in `RunDetailsView.update_general_pane()`? | `(STATUS_FAILED, STATUS_CRASHED, STATUS_INTERRUPTED, STATUS_BROKEN_PIPE)` from `pubrun.status` | Omit `STATUS_BROKEN_PIPE` | Matches Proposed change #2 and `pubrun.report.crash_diag.diagnose_run()` applicability | yes |
| D-3 | Should `48cuf-zix64` reuse `70vug-war37`'s `#pkg-empty-state`/`#sub-empty-state` IDs and `no-tui` import guard in `details.py`? | Yes | Invent separate widget IDs or top-level `textual.events.Key` import | Prevents duplicate banners if `70vug-war37` lands first and preserves `no-tui` CI job (`.github/workflows/ci.yml:69-88`) | yes |
