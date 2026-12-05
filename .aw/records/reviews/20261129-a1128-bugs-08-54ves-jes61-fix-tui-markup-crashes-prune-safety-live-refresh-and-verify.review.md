---
subject: 54ves-jes61
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/54ves-jes61.jsonl; use aw show 54ves-jes61; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: plan 54ves-jes61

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

- Checked: `.aw/records/plans/pending/20261128-a1128-bugs-08-54ves-jes61-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md` front matter, `E-01`..`E-05`, and `- Scope-Paths:`.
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
| PR-001 | LOW | UNDER-SCOPE | Plan Review S7 execution contract | `.aw/records/plans/pending/20261128-a1128-bugs-08-54ves-jes61-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md:146` (`## Approval and execution gate`) | Execution gate omitted resolved-open-questions prerequisite, scope-fence justification (`--scope-reason`/`--scope-ack`), explicit never-push rule, hard-MUST wording for pasting actual runner outputs, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded `## Approval and execution gate` with the full execution contract (recommendation strength: `very strong`). |
| PR-002 | LOW | UNDER-SCOPE | Plan Review R2 / R4 (`BUG-47` coverage) | `src/pubrun/tui/widgets/actions.py:225-228` (`ConfirmBulkPruneModal.compose`) | `ConfirmBulkPruneModal` renders user-supplied `older_than` and `status_filter` inside a `Label`, which can raise `MarkupError` on bracketed input, but `E-01` only listed `ConfirmDeleteModal`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `ConfirmBulkPruneModal` to `E-01` (recommendation strength: `strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `check.ipd-uncarried-obligation` | `.aw/records/plans/pending/20261128-a1128-bugs-08-54ves-jes61-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md:95` (`## Deferred / out of scope (with reason)`) | Deferred row for `BUG-53` had no durable carrier declaration (`Carrier:`, `Carrier-Evidence:`, or `Carrier-Declined:`), which fails `aw ipd lint --phase review-finalize` with `check.ipd-uncarried-obligation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `Carrier-Declined:` recording the Set-level deferral and Medium-High complexity/functionality risk (recommendation strength: `very strong`). |

## Round 2

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `- Scope-Paths:` | Listed 8 paths (7 TUI modules and `tests/test_tui_bugs.py`) | Added `tests/test_tui_widgets.py` (9 paths total) | `E-02` requires aligning two existing tests in `tests/test_tui_widgets.py` (`PR-201`) |
| `## Goal` | Single 60-word em-dash sentence with unexpanded `TOCTOU` and no diagram | Split into two clear sentences, expanded `time-of-check to time-of-use (TOCTOU)`, added Mermaid `flowchart TD` for `E-04` live-run completion cross-tab sync | Technical writing standard Requirements 1, 2, 12(b) (`PR-207`) |
| `E-01`..`E-04`, `## Findings`, `## Proposed changes` | Abbreviated `tui/widgets/...` paths, missing implementation contracts and edge-case rules | Normalized citations to `src/pubrun/tui/...::Symbol`, expanded acronyms (`TOML`, `JSONL`, `CI`), added explicit `Contract:` sections covering no-Textual import guards, `_format_bytes(Optional[int])`, `events.jsonl` bounds and `read_resource_series` parity, `LogViewer` blank-selection rule, and `PubrunTUIApp.on_run_finalized` stale/no-double-hydration rules | Technical writing standard Requirements 1, 4, 5, 6 and `PR-201`..`PR-206` |
| `## Required tests / validation`, `V-01`..`V-05` | Single 105-word comma-separated test sentence and partial `V-*` coverage | Structured bulleted test list aligned 1:1 with `E-01`..`E-05`; strengthened `V-01`..`V-04` behavioral evidence bars (with existing test function names only as non-binding pointers) | Technical writing standard Requirement 9 and Plan Review R2 (`PR-206`, `PR-207`) |
| `## Approval and execution gate` | `- Cohesion rationale: not required` | Added concise cohesion rationale covering the 9 cohesive TUI Scope-Paths | Addresses `IPD-Z603` advisory after adding `tests/test_tui_widgets.py` |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261128-a1128-bugs-08-54ves-jes61-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md` front matter, `E-01`..`E-05`, and `- Scope-Paths:` (re-evaluated after adding `tests/test_tui_widgets.py`).
1. No — fixes internal TUI widget bugs without changing a spec, CLI option, file format, or configuration key.
2. No — does not touch code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. No — five focused execution items across one cohesive subsystem (`src/pubrun/tui/` and its two test files `tests/test_tui_bugs.py`, `tests/test_tui_widgets.py`).
4. Yes — `- Scope-Paths:` explicitly lists all 9 modified paths (`src/pubrun/tui/app.py`, `src/pubrun/tui/widgets/details.py`, `src/pubrun/tui/widgets/actions.py`, `src/pubrun/tui/widgets/config.py`, `src/pubrun/tui/widgets/diff.py`, `src/pubrun/tui/widgets/viewer.py`, `src/pubrun/tui/widgets/resources.py`, `tests/test_tui_bugs.py`, `tests/test_tui_widgets.py`).
5. Yes — `E-02` modifies destructive bulk-prune and single-run deletion (`safe_delete_run_dir`) and archive replacement (`os.replace`), where a mistake could delete unintended user run directories or corrupt existing `.zip` archives.

Tier: `standard`

### Step R1

- Checked: `src/pubrun/tui/app.py`, `src/pubrun/tui/widgets/details.py`, `src/pubrun/tui/widgets/actions.py`, `src/pubrun/tui/widgets/config.py`, `src/pubrun/tui/widgets/diff.py`, `src/pubrun/tui/widgets/viewer.py`, `src/pubrun/tui/widgets/resources.py`, `src/pubrun/tui/widgets/sidebar.py`, `src/pubrun/status.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/exec_wrapper/runner.py`, `src/pubrun/analysis/regression.py`, `tests/test_tui.py`, `tests/test_tui_bugs.py`, `tests/test_tui_widgets.py`, `CONTRIBUTING.md`, `docs/architecture.md`, and Set orchestrator `.aw/records/plans/pending/20261128-a1128-bugs-00-20web-xix93-fix-verified-correctness-bugs-across-pubrun-subsystems.ipd.md`.
- Verified: every cited module, symbol, signature, and Textual 8.2.8 widget API (`App.notify`, `Checkbox`, `Label`, `Static`, `Select`, `DataTable.add_row`, `RichLog`) against repository source and existing tests; uncovered real conflicts with three existing tests (`tests/test_tui_widgets.py:1575-1652`, `tests/test_tui_widgets.py:1735-1825`, `tests/test_tui_bugs.py:700-738`) and `status._format_bytes(Optional[int])` typing (`src/pubrun/status.py:1814`), all resolved in place (`PR-201`..`PR-205`).

### Step R2

- Checked: `E-01`..`E-05` and `V-01`..`V-05` 1:1 bijection, dependency chain (`E-02..E-04` depend on `E-01`; `E-05` depends on `E-01..E-04`), `- Scope-Paths:` (added missing `tests/test_tui_widgets.py`), `- Item-Dependencies:` (matches `20web-xix93` row 08 exactly), concrete non-tautological behavioral evidence in `V-01`..`V-05` (no hardcoded mutable counts, no test-name-only bars), full execution contract in `## Approval and execution gate`, and `aw ipd lint --phase author` / `--phase review-finalize` verification.

### Step R3

- Checked: bulk-prune and single-run delete snapshot isolation (`E-02`), symlink and parent-directory confinement before archive creation plus symlink refusal on `archive_dir`/`zip_path` (`E-02`), atomic temp-file + `os.replace()` archive writes (`E-02`), symlink check order (`events.is_symlink()` before `events.exists()` to catch dangling symlinks) and parent confinement + `MAX_EVENTS_BYTES`/`_MAX_EVENT_LINE_BYTES` read bounds on `events.jsonl` (`E-03`), and `markup=False`/`Text(...)` escaping on all untrusted strings (`E-01`).

### Step R4

- Checked: anti-regression preservation of existing tests (`tests/test_tui_widgets.py` and `tests/test_tui_bugs.py`), zero-dependency `try/except ImportError` guard in `src/pubrun/tui/widgets/details.py` (`PR-205`), `mypy` type safety for `_format_bytes(Optional[int])` (`PR-204`), adherence to all six guiding principles in `docs/architecture.md#22-guiding-principles-and-design-decisions`, right-sizing and conceptual density (5 focused E-items across 1 cohesive TUI subsystem; cohesion rationale recorded for 9 Scope-Paths), truthful `## Spec / documentation sync`, and `BUG-53` deferral with `Carrier-Declined:`.

### Step S5

- Checked: `## Open questions` (none), `## Deferred / out of scope (with reason)` (`BUG-53` carried via `Carrier-Declined:`), and all Round 2 findings `PR-201`..`PR-207` (every finding FIXED in place at Low Remediation Risk). Every self-resolved design/test-alignment decision is recorded in `### Decisions` below (all `Reversible: yes`). Zero blocking open questions remain.

### Step S6

- Checked: Pass 1 added `tests/test_tui_widgets.py` to `- Scope-Paths:`, triggering a mandatory Pass 2 self-re-review. Pass 2 re-read the entire revised plan, swept every symbol and E/V reference, added the cohesion rationale for the 9-path `IPD-Z603` advisory, removed HTML `<br/>` from the Mermaid node label, and converted test-function references in `V-03` and `V-04` to behavioral bars with non-binding pointers. No new changes or open questions remain (`AW-REVIEW: DONE`).

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | How should `tests/test_tui_widgets.py:1575-1652` test `clean_runs` stderr capture once `#btn-confirm-bulk-prune` deletes snapshotted candidates directly via `safe_delete_run_dir`? | Assert `clean_runs` stderr capture via `#btn-prune-dry` (which still calls `clean_runs(..., dry_run=True)` under `redirect_stdout`/`redirect_stderr`), while `#btn-confirm-bulk-prune` verifies exact snapshotted candidate deletion. | Keep calling `clean_runs` on confirm (defeats `BUG-48` TOCTOU fix) or drop stderr-capture test (loses regression coverage). | `src/pubrun/tui/widgets/actions.py:548-588`, `tests/test_tui_widgets.py:1575-1652` | yes |
| D-2 | How should `tests/test_tui_widgets.py:1812-1822` handle `outside_info` and `sym_info` once `archive_selected_run` rejects them upfront? | Update that test so `sym_info` and `outside_info` assert upfront `"Archive failed: ..."` with no `.zip` created, while `remote_info` and `active_info` continue asserting `"Deletion failed: ..."`. | Allow archiving outside-root directories and rely only on post-archive deletion refusal (leaves `BUG-48` archive confinement hole open). | `src/pubrun/tui/widgets/actions.py:482-531`, `tests/test_tui_widgets.py:1735-1825` | yes |
| D-3 | What concrete size/line bounds and `read_resource_series` policy should `RunResourcesView.display_run` enforce for `BUG-52`? | Define `MAX_EVENTS_BYTES = 2 * 1024 * 1024` (matching `viewer.py::MAX_LOG_BYTES`) and `_MAX_EVENT_LINE_BYTES = 262_144` (matching `regression.py::_MAX_EVENT_LINE_BYTES`); keep calling `diagnostics.read_resource_series(events)` when `st_size <= MAX_EVENTS_BYTES` and use bounded binary tail reading + truncation notice above that cap. | Replace `read_resource_series` unconditionally (breaks `tests/test_tui_widgets.py:1546-1565` monkeypatch test and diverges from `pubrun res`). | `src/pubrun/tui/widgets/viewer.py:17`, `src/pubrun/analysis/regression.py:33`, `tests/test_tui_widgets.py:1546-1565` | yes |
| D-4 | How should `LogViewer` Refresh reconcile discovering newly created logs with `test_blank_selection_ignored_on_change_and_refresh`? | Track `had_logs = bool(self.log_files)` before rescanning: auto-select `self.log_files[0]` when `not had_logs` (newly discovered logs) or when the previously selected file vanished, while keeping `_SELECT_EMPTY_VALUE` unloaded when `had_logs` was already `True`. | Unconditionally select `self.log_files[0]` whenever selection is empty (breaks `tests/test_tui_bugs.py:700-738`). | `src/pubrun/tui/widgets/viewer.py:90-193`, `tests/test_tui_bugs.py:700-738` | yes |
| D-5 | Should `PubrunTUIApp.on_run_finalized` delegate to `action_refresh_all()` or update state directly? | Update state directly: guard stale `run_dir`, reload `RunsSidebar` and `DiffView` silently (no manual-refresh toast), update `selected_run_info`, dirty `_LAZY_RUN_TABS - {"tab-details"}` (no double hydration), and re-render `active_tab` if dirty. | Call `action_refresh_all()` (emits unwanted refresh toast on automatic poll and calls `RunDetailsView.display_run` twice). | `src/pubrun/tui/app.py:146-169, 208-234`, `src/pubrun/tui/widgets/details.py:296-307`, `tests/test_tui_widgets.py:1404-1519` | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-201 | HIGH | UNDER-SCOPE | Plan Review R1 / R2 / R4 (existing tests & Scope-Paths) | `tests/test_tui_widgets.py:1575-1652`, `tests/test_tui_widgets.py:1735-1825`, `.aw/records/plans/pending/20261128-a1128-bugs-08-54ves-jes61-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md:7,44` | `E-02` breaks two existing tests in `tests/test_tui_widgets.py` (which was omitted from `- Scope-Paths:`): `test_execute_prune_opens_modal_cancel_preserves_confirm_deletes_and_captures_stderr` expects `clean_runs` stderr on `#btn-confirm-bulk-prune`, `test_handle_deletion_and_archive_delete_raw_refuse_symlink_escape_and_remote_lock` expects `"Deletion failed: "` (not upfront `"Archive failed: "`) for `outside_info`, and `tests/test_tui_widgets.py:1805` calls `panel.handle_deletion_result(True)` directly with one argument. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `tests/test_tui_widgets.py` to `- Scope-Paths:`, added an explicit `E-02` contract updating both tests and preserving optional `target_run: Optional[RunInfo] = None` on `handle_deletion_result`, and added `tests/test_tui_widgets.py` to `V-02` (recommendation strength: `very strong`). |
| PR-202 | HIGH | IN-SCOPE | Plan Review R1 / R4 (`LogViewer` Refresh regression conflict) | `tests/test_tui_bugs.py:700-738` (`test_blank_selection_ignored_on_change_and_refresh`), `src/pubrun/tui/widgets/viewer.py:90-193` | Auto-selecting `self.log_files[0]` whenever `Select.value` is blank on `#btn-refresh-log` breaks `test_blank_selection_ignored_on_change_and_refresh`, which clears `Select.value` to `_SELECT_EMPTY_VALUE` while `console.log` already exists and asserts `loaded == []`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified the four-branch `had_logs` / `prev_val` selection rule in `E-04` and `Proposed changes` #4 so newly discovered logs (when `had_logs` was `False`) auto-select while explicit blank selection with existing logs remains unloaded (recommendation strength: `very strong`). |
| PR-203 | HIGH | IN-SCOPE | Plan Review R1 / R4 (`BUG-52` `events.jsonl` bounds & test parity) | `src/pubrun/tui/widgets/resources.py:127-173`, `tests/test_tui_widgets.py:1546-1565` (`test_reader_exception_is_rendered_not_raised`) | `E-03` left `events.jsonl` read bounds unspecified, risked breaking `test_reader_exception_is_rendered_not_raised` (which monkeypatches `diagnostics.read_resource_series`) if `read_resource_series` were bypassed on normal files, did not specify checking `events.is_symlink()` before `events.exists()` (needed for dangling symlinks) plus parent confinement, and `V-03` omitted an oversized-file bound test. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified symlink-before-exists and confinement checks, `MAX_EVENTS_BYTES = 2 * 1024 * 1024`, `_MAX_EVENT_LINE_BYTES = 262_144`, `read_resource_series` parity for files `<= MAX_EVENTS_BYTES`, bounded tail reading + truncation notice above that cap, and oversized-file test evidence in `E-03` and `V-03` (recommendation strength: `very strong`). |
| PR-204 | HIGH | IN-SCOPE | Plan Review R1 / R4 (`mypy` type mismatch & live metric guards) | `src/pubrun/status.py:78-97` (`_as_float`), `src/pubrun/status.py:1814` (`_format_bytes`), `src/pubrun/tui/widgets/details.py:378-387,424` | Passing `_as_float(...)` (`Optional[float]`) directly to `_format_bytes(nbytes: Optional[int]) -> str` fails `mypy` in `E-05`, negative byte values were unguarded, and live `r.rss_bytes`/`r.cpu_percent` in the `STATUS_RUNNING` branch lacked `_as_float` validation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified finite non-negative `Optional[int]` conversion before `_format_bytes` and `_as_float` validation for both finalized and live RSS/CPU/RAM fields in `E-03` and `Proposed changes` #3 (recommendation strength: `very strong`). |
| PR-205 | MEDIUM | IN-SCOPE | Plan Review R1 / R4 (zero-dep import guard & live-completion sync) | `src/pubrun/tui/widgets/details.py:10-27,296-307`, `src/pubrun/tui/app.py:146-169,208-234`, `tests/test_tui_widgets.py:1404-1519` | Bare top-level `rich.text.Text` (`E-01`) or `textual.message.Message` (`E-04`) imports in `details.py` break zero-dependency imports without `textual`/`rich`; and `E-04` left unspecified the stale-selection guard, avoiding `RunDetailsView` double hydration / unwanted refresh toast, and immediately re-rendering an already-active non-details tab on live completion. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added explicit contracts in `E-01` and `E-04` to guard `Text` and `Message` inside `details.py`'s `try/except ImportError` block and specified `PubrunTUIApp.on_run_finalized`'s stale guard, silent sidebar/diff reload, `_LAZY_RUN_TABS - {"tab-details"}` dirtying, and immediate active-tab re-render (recommendation strength: `very strong`). |
| PR-206 | MEDIUM | UNDER-SCOPE | Plan Review R2 / R4 (`E-*`/`V-*` completeness) | `.aw/records/plans/pending/20261128-a1128-bugs-08-54ves-jes61-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md:37-62,88-91,120-139` | `E-02` omitted `ActionsPanel.display_run` lock fallback and empty-token `exec_wrapper` handling; `V-01`, `V-02`, and `V-04` omitted checks for `DiffView`/`LogViewer` bracketed `Select` options, modal labels, `RunResourcesView` `[/bad]` exception, single-run delete snapshot, symlink archive rejection, `display_run` lock fallback, and `Sidebar`/`DiffView` live-completion updates. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Aligned `E-01`..`E-04`, `Proposed changes`, `Required tests / validation`, and `V-01`..`V-04` so every changed unit and behavior has explicit execution and verification coverage (recommendation strength: `strong`). |
| PR-207 | LOW | IN-SCOPE | Technical Writing Standard Req 1, 2, 4, 9, 12 & Section 11.1 | `.aw/records/plans/pending/20261128-a1128-bugs-08-54ves-jes61-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md:29,35,42,73,79-91,105` | Unexpanded acronyms (`TOCTOU`, `TOML`, `CI`, `JSONL`), run-on sentences in `## Goal` and `## Required tests / validation`, abbreviated `tui/widgets/...` paths instead of `src/pubrun/tui/...::Symbol`, and no Mermaid flowchart despite multi-component branching flows. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded acronyms, split dense prose into clear sentences and bullets, normalized all code citations to `path::Symbol`, and added a Mermaid `flowchart TD` for `E-04` live-run completion cross-tab sync (recommendation strength: `strong`). |
