---
subject: 66jeq-rop67
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/66jeq-rop67.jsonl; use aw show 66jeq-rop67; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 66jeq-rop67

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
| PR-001 | MEDIUM | IN-SCOPE | Plan Executability (Rubric G / S7 gate) | `.aw/records/plans/pending/20261128-a1128-edge-08-66jeq-rop67-harden-tui-markup-type-safety-config-preservation-and-atomic.ipd.md:153` (`## Approval and execution gate`) | Gate omitted the resolved-questions prerequisite, scope-fence justification rule, hard-MUST honesty rule, never-push rule, and instructed a hand-rolled move to `executed/` instead of the conditional runner/executor `aw ipd finalize` obligation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with the full execution contract including conditional runner/executor `aw ipd finalize` ownership (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | UNDER-SCOPE | Correctness (Rubric A / R4) | `src/pubrun/tui/widgets/actions.py:537` (`ActionsPanel.handle_deletion_result`), `.aw/records/plans/pending/20261128-a1128-edge-08-66jeq-rop67-harden-tui-markup-type-safety-config-preservation-and-atomic.ipd.md:62,95` (`E-04`, `Proposed changes`) | `ActionsPanel.handle_deletion_result` slices `(self.run_info.run_id or run_dir.name)[:8]` without coercing `run_id` to `str`, raising `TypeError` on non-string lock `run_id` (EC-61). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-04` and `## Proposed changes` item 4 to coerce `r.run_id` to `str` in `ActionsPanel.handle_deletion_result` alongside `ConfirmDeleteModal.compose` (recommendation strength: `very strong`). |

## Round 2

### Proofreading

### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Header, `## Goal`, Mermaid diagram, `## Deferred / out of scope` | `- Review-Depth: standard`, unquoted Mermaid labels, unexpanded abbreviations (`TUI`, `TOML`, `OS`), `Deferred: None.` | Set `- Review-Depth: complex`, quoted Mermaid node labels, expanded abbreviations on first use, and added `CHANGELOG.md` `- Carrier-Declined:` | PR-009: conform to technical writing standard (including requirement 12) and lifecycle metadata |
| `E-01`, `V-01`, `## Proposed changes` item 1 | Unspecified `Text` import in guarded block, invented duplicate float helper, covered only 3 of 5 numeric fields, omitted `r.pid`/`r.status`, deferred tests to `E-05` | Specified guarded `rich.text.Text` import + fallback stub, reused `pubrun.status._as_float` across all 5 numeric fields with non-negative `int(...)` for `_format_bytes`, guarded `r.pid`/`r.status` and `hostname_val`, and co-located tests in `tests/test_tui_bugs.py` | PR-004, PR-008: preserve optional-extra importability, close missed numeric/markup crashes, and eliminate test-ordering inversion |
| `E-02`, `V-02`, `## Proposed changes` item 2 | Coerced only `r.run_id` in `sidebar.py`/`diff.py`, omitted `Text` imports in `viewer.py`/`resources.py`, wrapped only exception fallback in `resources.py` | Coerced all 4 `RunInfo` string fields (`run_id`, `script`, `args`, `status`) in `sidebar.py` and both `script`/`run_id` in `diff.py`, imported `Text` in `viewer.py`/`resources.py`, wrapped all plain-text `body.update(Text(...))` calls in `resources.py`, and co-located tests | PR-005, PR-008: close missed non-string and `Static` markup crash paths |
| `E-03`, `V-03`, `## Proposed changes` item 3 | Checked only `target_path.is_file()` with `tomllib.loads` and omitted `markup=False` on dynamic `app.notify(...)` calls | Checked `target_path.exists() or target_path.is_symlink()` via `target_path.is_file()` + `tomllib.load` failing closed on non-file/`OSError`/`UnicodeDecodeError`/`TOMLDecodeError`, passed `markup=False` on dynamic `app.notify` calls, and co-located tests under `run_test(notifications=True)` | PR-006, PR-008: prevent dangling-symlink/directory overwrites and toast `MarkupError` on bracketed TOML/regex errors |
| `E-04`, `V-04`, `## Proposed changes` item 4 | Omitted `os`/`uuid` imports, symlinked `run_dir` guard, Python 3.8-3.9 `RuntimeError` on symlink loops, `BaseException` cleanup, first-archive filename preservation, and `markup=False` notifications | Added `os`/`uuid` imports, `r.run_dir.is_symlink()` rejection, `(OSError, ValueError, RuntimeError)` symlink-loop guards, `BaseException` temp-file cleanup, collision disambiguation only when `zip_path.exists() or zip_path.is_symlink()`, `markup=False` on dynamic notifications, and OS-guarded symlink tests | PR-003, PR-007, PR-008: align with `54ves-jes61`/`94wej-gim89` and `tests/test_tui_widgets.py::TestActionsArchive` and ensure Python 3.8+ / Windows safety |
| `E-05`, `V-05`, `## Project conventions`, `## Required tests / validation` | Bundled all test authoring into `E-05`, ran host-only `mypy`, omitted cross-Set overlap note | Repurposed `E-05`/`V-05` as combined 3-suite TUI `pytest` + 3-platform `mypy` gate (`mypy`, `--platform win32`, `--platform darwin`), and documented cross-Set composability with `54ves-jes61` and `94wej-gim89` | PR-003, PR-008: match `.github/workflows/ci.yml` 3-platform `mypy` gate and document cross-Set composability |

### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step P

- Checked `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 against the complete IPD text. Expanded abbreviations on first use (TUI, TOML, OS), quoted Mermaid flowchart labels with special characters, verified exact file/symbol/line references, and verified zero em/en dashes.

### Step T

1. Yes: modifies TUI widget rendering, malformed `.pubrun.toml` save refusal, and archive collision naming across 7 widget modules.
2. Yes: hardens Rich/Textual markup injection across `DataTable`, `Select`, `Label`, `Static`, and dynamic `app.notify` toasts, plus symlink confinement in `archive_selected_run` and `.pubrun.toml` overwrite protection.
3. Yes: shares cross-Set overlap on `src/pubrun/tui/widgets/` with unreviewed sibling plans `54ves-jes61` (`a1128-bugs` Order 8) and `94wej-gim89` (`a1128-memres` Order 3).
4. Yes: touches 8 files under `- Scope-Paths:` (`details.py`, `diff.py`, `viewer.py`, `actions.py`, `resources.py`, `config.py`, `sidebar.py`, `tests/test_tui_bugs.py`).
5. Yes: writes `.pubrun.toml` and `.zip` archive files on disk.
- Tier: `complex` (`- Review-Depth: complex`).

### Step R1

- Verified all cited symbols, imports, and line numbers against current worktree HEAD:
  - `src/pubrun/tui/widgets/details.py`: guarded `textual`/`rich` import block (10-27; missing `Text`), `_as_float` import (31), `update_general_pane` (321, 376-388, 412-413, 424), `update_packages_pane` (492), `update_subprocesses_pane` (507).
  - `src/pubrun/tui/widgets/diff.py`: `populate_dropdowns` (54-86; line 62 raw `r.script` and `r.run_id`).
  - `src/pubrun/tui/widgets/viewer.py`: imports (10-16; missing `Text`), `display_run_logs` (139).
  - `src/pubrun/tui/widgets/resources.py`: imports (13-17; missing `Text`), `display_run` (127-173); verified `src/pubrun/report/diagnostics.py:495-525` (`format_resource_digest`) returns pure plain text with zero Rich markup.
  - `src/pubrun/tui/widgets/sidebar.py`: `_render_tree` (73-107; lines 80-86 and 95-103 unguarded `run_id`, `script`, `args`, `status`).
  - `src/pubrun/tui/widgets/config.py`: `_set_select` (252), `load_settings` (270, 311), `save_settings` (323-390), `_atomic_write_text` (161-184); verified `src/pubrun/config.py:170-189` (`_dir_has_local_config`) checks `.pubrun.toml` existence so `_target_path()` resolves to malformed `.pubrun.toml`.
  - `src/pubrun/tui/widgets/actions.py`: imports (1-16; missing `os`, `uuid`), `ConfirmDeleteModal.compose` (167-181), `on_button_pressed` (436), `archive_selected_run` (482-531), `handle_deletion_result` (532-547).
  - `pyproject.toml:15,62-64` (`requires-python = ">=3.8"`, `textual>=0.80.0`, `rich>=13.0.0`).
  - `tests/test_tui_widgets.py:76-86,374-514` (`_capture_notifications`, `TestActionsArchive`).
- Verified via `python -m pytest --collect-only -q tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py` (156 tests collected, exit `0`) and verified mounted Textual 8.2.8 `Select`, `Label`, `Static`, `DataTable` with `rich.text.Text` plus `App.notify(..., markup=False)`.

### Step R2

- Verified `E-01`..`E-05` to `V-01`..`V-05` 1:1 bijection, concrete pasted evidence demands, 8-file `- Scope-Paths:` parity, co-located tests resolving the `E-05` ordering inversion (PR-008), 5-clause execution contract in `## Approval and execution gate`, and `aw ipd lint --phase author --agent` preflight (`outcome: clean`, exit `0`).

### Step R3

- Verified Rich/Textual markup neutralization across `DataTable`, `Select`, `Label`, `Static`, and dynamic `app.notify(..., markup=False)` toasts (PR-006, PR-007). Verified fail-closed `.pubrun.toml` parsing on regular files, symlinks, directories, UTF-8 errors, and TOML syntax errors (PR-006). Verified `archive_selected_run` symlinked `run_dir` rejection, non-following walk + `(OSError, ValueError, RuntimeError)` loop survival, `BaseException`-safe atomic sibling tempfile + `os.replace`, and collision disambiguation confined to `archive_dir` (PR-007).

### Step R4

- Caught and fixed five engineering gaps in place:
  - Missing guarded `rich.text.Text` import in `details.py`, duplicate float helper instead of `pubrun.status._as_float`, and missed `r.rss_bytes`/`r.cpu_percent`/`r.pid`/`r.status` fields (PR-004).
  - Missed non-string `r.script`/`r.args`/`r.status` in `sidebar.py`, missing `Text` imports in `viewer.py`/`resources.py`, and unwrapped `Static` updates in `resources.py` (PR-005).
  - Dangling-symlink/directory gap and missing `markup=False` on dynamic `app.notify` calls in `config.py` (PR-006).
  - Missing `os`/`uuid` imports, Python 3.8-3.9 `RuntimeError` symlink-loop crash, missing symlinked `run_dir` guard, and `markup=False` toast gap in `actions.py` (PR-007).
  - Test-authoring ordering inversion (`E-05` vs `V-01`..`V-04`) and host-only `mypy` instead of CI's 3-platform `mypy` matrix (PR-008).

### Step R5

- **Security:** Closed Rich/Textual markup injection across widgets and toast notifications, prevented silent config destruction on malformed/symlinked `.pubrun.toml`, and hardened archive creation against symlinked run dirs, symlink loops, and overwrites.
- **QA / Compatibility:** Preserved optional-extra importability of `details.py` without `textual`, preserved `arch0001.zip`/`escape.zip` expectations in `tests/test_tui_widgets.py`, covered Python 3.8-3.14 (`RuntimeError` + `OSError`), and guarded symlink tests on Windows.
- **Maintainability:** Reused `pubrun.status._as_float` and mirrored `config.py::_atomic_write_text` without introducing dependencies.

### Step R6

- Single cohesive child IPD (5 execution items across 3 task groups, 8 scoped files across `src/pubrun/tui/widgets/` and `tests/test_tui_bugs.py`). Size assessment `standard`; within right-sizing limits.

### Step R7

- Audited orchestrator `16mer-gug58` (`Set: a1128-edge`, Order 0) and all pending plans overlapping `src/pubrun/tui/`.
- Found overlapping fixes in two currently `to-review` plans from separate Sets: `54ves-jes61` (`a1128-bugs` Order 8: `BUG-47` markup, `BUG-48` atomic archive + symlinked `run_dir`, `BUG-50` `sensitive_keys_regex` & numeric metrics) and `94wej-gim89` (`a1128-memres` Order 3: `MEM-10` atomic archive temp file + `os.replace`).
- Retained `66jeq-rop67`'s full scope so Set `a1128-edge` stays self-contained (never deferring to unreviewed plans in other Sets) while aligning atomic archive, symlinked `run_dir`, and first-archive filename contracts so execution in any order composes cleanly without regressions (PR-003).

### Step S5

- Checked open questions (`None`) and evaluated all Round 2 findings (`PR-003`..`PR-009`) under the askme three-way sort: every decision is settled directly by repository code, existing test contracts, CI configuration, and Set `a1128-edge` orchestrator `16mer-gug58`; zero human-owned decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-003 | HIGH | IN-SCOPE | Cross-Plan Overlap / Composable Contracts (Step R7 / Rubric D) | `.aw/records/plans/pending/20261128-a1128-bugs-08-54ves-jes61-fix-tui-markup-crashes-prune-safety-live-refresh-and-verify.ipd.md` (`E-01`..`E-03`; `to-review`), `.aw/records/plans/pending/20261128-a1128-memres-03-94wej-gim89-bound-bundle-export-event-lines-dir-walk-and-tui-archives.ipd.md` (`E-04`; `to-review`), `tests/test_tui_widgets.py:374-514` | `66jeq-rop67` overlaps unreviewed plans `54ves-jes61` and `94wej-gim89` on TUI markup, `sensitive_keys_regex`/numeric guards, and atomic archiving; uncoordinated collision naming or omitted symlinked `run_dir` guard would break `tests/test_tui_widgets.py::TestActionsArchive` or diverge from `54ves-jes61`/`94wej-gim89`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Kept `66jeq-rop67` self-contained for `16mer-gug58` (`a1128-edge`), documented the cross-Set overlaps in Step 0, and aligned `E-04` with `54ves-jes61`/`94wej-gim89` (`r.run_dir.is_symlink()`, atomic temp file + `os.replace`, disambiguating only when `zip_path.exists() or zip_path.is_symlink()`) (recommendation strength: `very strong`). |
| PR-004 | HIGH | IN-SCOPE | Correctness / Optional-Extra Safety (Step R1, R4 / Rubric B, D) | `src/pubrun/tui/widgets/details.py:10-27,31,321,376-388,412-413,424`, `src/pubrun/status.py:78-97,1814-1826` | `details.py` lacked `rich.text.Text` inside its guarded `try`/`except ImportError` block, proposed a duplicate float helper despite importing `pubrun.status._as_float`, omitted `r.rss_bytes`, `r.cpu_percent`, `r.pid`, and `r.status` guards, and omitted `int(...)` conversion for `_format_bytes`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01`/`V-01` to add guarded `Text` import + fallback stub, reuse `_as_float` across all 5 numeric fields with non-negative `int(...)` for `_format_bytes`, and guard `r.pid`, `r.status`, and `hostname_val` (recommendation strength: `very strong`). |
| PR-005 | HIGH | IN-SCOPE | Correctness / Completeness (Step R4 / Rubric B) | `src/pubrun/tui/widgets/sidebar.py:73-107`, `src/pubrun/tui/widgets/diff.py:61-64`, `src/pubrun/tui/widgets/viewer.py:10-16,139`, `src/pubrun/tui/widgets/resources.py:13-17,148-173` | `E-02` coerced only `r.run_id` in `sidebar.py` and `diff.py` (missing non-string `script`, `args`, and `status`), omitted `Text` imports in `viewer.py` and `resources.py`, and wrapped only the exception fallback in `RunResourcesView.display_run` instead of all plain-text `Static.update` calls. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-02`/`V-02` to coerce all four `RunInfo` string fields in `sidebar.py` and both in `diff.py`, import `Text` in `viewer.py`/`resources.py`, and wrap all plain-text `body.update(Text(...))` calls in `resources.py` (recommendation strength: `very strong`). |
| PR-006 | HIGH | IN-SCOPE | Security / Data Integrity (Step R3, R4 / Rubric B, C) | `src/pubrun/tui/widgets/config.py:252-255,270-273,311,323-390`, `src/pubrun/config.py:170-189` | Checking only `target_path.is_file()` in `save_settings` missed dangling symlinks or directories at `target_path`, and dynamic `app.notify(...)` calls formatting TOML/regex errors or config values lacked `markup=False`, allowing bracketed error messages to raise `MarkupError` in `Toast.render()`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-03`/`V-03` to check `target_path.exists() or target_path.is_symlink()`, require `target_path.is_file()` + strict `tomllib.load` failing closed on non-file/`OSError`/`UnicodeDecodeError`/`TOMLDecodeError`, and pass `markup=False` to dynamic `app.notify(...)` calls (recommendation strength: `very strong`). |
| PR-007 | MEDIUM | IN-SCOPE | Security / Cross-Platform Compatibility (Step R3, R4 / Rubric B, C) | `src/pubrun/tui/widgets/actions.py:1-16,167-181,436,482-547`, `pyproject.toml:15` (`requires-python = ">=3.8"`) | `E-04` omitted `os`/`uuid` imports, symlinked `run_dir` rejection, Python 3.8-3.9 `RuntimeError` on symlink loops (`ELOOP`), `BaseException`-safe temp-file cleanup, `markup=False` on dynamic notifications, and OS-skip guards for symlink tests. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-04`/`V-04` with `os`/`uuid` imports, `r.run_dir.is_symlink()` check, non-following walk + `(OSError, ValueError, RuntimeError)` guards, `BaseException` cleanup, `markup=False` notifications, and OS-guarded symlink tests (recommendation strength: `very strong`). |
| PR-008 | MEDIUM | IN-SCOPE | Plan Executability / Testing & CI Parity (Step R2, R4 / Rubric E, G) | `.github/workflows/ci.yml`, `66jeq-rop67` (`E-01`..`E-05`, `V-01`..`V-05`, `## Required tests / validation`) | `V-01`..`V-04` demanded pasted `pytest` output before `E-05` authored tests, and `## Required tests / validation` ran host-only `mypy` instead of CI's 3-platform `mypy` check (`mypy`, `--platform win32`, `--platform darwin`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Co-located regression tests in `tests/test_tui_bugs.py` into `E-01`..`E-04` and repurposed `E-05`/`V-05` as the combined 3-suite TUI `pytest` plus 3-platform `mypy` gate (recommendation strength: `very strong`). |
| PR-009 | LOW | IN-SCOPE | Technical Writing / Lifecycle Metadata (Step P, R2) | `66jeq-rop67` header (`- Review-Depth: standard`, Mermaid diagram, `## Deferred / out of scope`), review header (`# Review findings: plan 66jeq-rop67`, `- Subject-Type: plan`), `aw check plans` | Plan metadata listed `standard` depth instead of `complex`, Mermaid labels were unquoted, abbreviations were unexpanded, `CHANGELOG.md` `- Carrier-Declined:` was missing, and the Round 1 review record header used `- Subject-Type: plan` triggering `REV-P001`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Set `- Review-Depth: complex`, quoted Mermaid labels, expanded abbreviations, added `CHANGELOG.md` `- Carrier-Declined:`, and updated review record header to `# Review findings: ipd 66jeq-rop67`, `- Subject-Type: ipd`, and `- Reviewer: Antigravity (Gemini 4 Neon (High))` (recommendation strength: `very strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Should `66jeq-rop67` defer overlapping TUI markup, config/metric, and atomic-archive fixes to `54ves-jes61` / `94wej-gim89` or keep its full scope? | Keep `66jeq-rop67`'s full scope for Set `a1128-edge` independence while aligning all overlapping contracts so execution in either order composes cleanly. | Defer overlapping fixes to `54ves-jes61` and `94wej-gim89` (both are currently unreviewed `to-review` plans in other Sets, creating a mutual-deferral and coverage-drop risk if `a1128-edge` executes independently). | `16mer-gug58` (`E-08`); `54ves-jes61` (`- Status: to-review`); `94wej-gim89` (`- Status: to-review`) | yes |
| D-2 | When should `archive_selected_run` append a collision disambiguation suffix? | Only when `{safe_stem}.zip` already exists or is a symlink (`zip_path.exists() or zip_path.is_symlink()`), keeping `{safe_stem}.zip` for first-time archives. | Always append a hash or counter to every archive filename (breaks `tests/test_tui_widgets.py:393,509` asserting `arch0001.zip` and `escape.zip`). | `tests/test_tui_widgets.py:374-514` (`TestActionsArchive`) | yes |
| D-3 | Should `ConfigPanel` and `ActionsPanel` pass `markup=False` to dynamic `app.notify(...)` calls? | Yes, pass `markup=False` to all dynamic notifications interpolating error messages, regexes, config values, run IDs, or filenames. | Leave default `markup=True` (allows bracketed TOML `[section]` or regex `[/` errors to crash `Toast.render()` with `MarkupError`). | `pyproject.toml:63` (`textual>=0.80.0`); `tests/test_tui_widgets.py:80`; verified `App.notify` signature | yes |

### Step S6

- Checked: `steps/s6-rereview.md` trigger rules against Round 2 edits. Revision materially updated checklist items `E-01`..`E-05` and `V-01`..`V-05`; running post-revision verification sweep in Round 3.

AW-REVIEW: AGAIN

## Round 3

### Step P

- Re-read the revised IPD in full against `.aw/system/workflows/technical-writing/technical-writing.md` (requirements 1 through 12): abbreviations are expanded on first use, the Mermaid flowchart uses quoted labels and valid `flowchart TD` syntax with no HTML tags, zero em/en dashes appear in prose, and every requirement is concrete and testable.

### Step R1

- Checked: every cited file, symbol, and line range (`details.py:10-27,31,321,376-388,412-413,424,492,507`; `diff.py:61-64`; `viewer.py:10-16,139`; `resources.py:13-17,148-173`; `sidebar.py:73-107`; `config.py:194-196,252,270,311,323-390`; `actions.py:167-181,436,482-547`; `tests/test_tui_bugs.py`, `tests/test_tui_widgets.py`) matches current HEAD.

### Step R2

- Checked: `E-01`..`E-05` and `V-01`..`V-05` maintain strict 1:1 bijection, `- Highest E allocated: 05`, 8-path `- Scope-Paths:` matches all modified files, `## Deferred / out of scope` carries `- Carrier-Declined:` for `CHANGELOG.md`, and all 5 execution-contract clauses are present.

### Step R7

- Checked: aligned with orchestrator `16mer-gug58` (`E-08`), whole-Set verifier `56yej-vod44`, and overlapping unreviewed sibling plans `54ves-jes61` and `94wej-gim89` with composable contracts.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Step S6

- Checked: Round 3 sweep confirmed zero new findings, zero changes to `E-*`/`V-*`, `- Scope-Paths:`, or `- Item-Dependencies:` in Round 3, and full cross-section consistency.

AW-REVIEW: DONE
