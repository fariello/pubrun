# IPD: Harden TUI markup type safety config preservation and atomic archiving

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/diff.py, src/pubrun/tui/widgets/viewer.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/resources.py, src/pubrun/tui/widgets/config.py, src/pubrun/tui/widgets/sidebar.py, tests/test_tui_bugs.py
- Item-Dependencies: none
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 8
- Highest E allocated: 05
- Author: Antigravity
- Id: 9y3v5i
- Approval: 2026-11-30, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity (Gemini 4 Neon (High))): APPROVE WITH REVISIONS APPLIED; PR-003..PR-009 (aligned cross-Set overlap composability with yr2aww and 15v5mh; guarded optional rich.text.Text import and reused _as_float across all five numeric fields in details.py; coerced all four RunInfo string fields in sidebar.py and both fields in diff.py; wrapped all plain-text updates in resources.py; failed closed on symlinks/directories/UTF-8/TOML errors in config.py save_settings with markup=False notifications; added Python 3.8+ RuntimeError symlink-loop guard, symlinked run_dir rejection, collision disambiguation only on existing paths, BaseException cleanup, and markup=False notifications in actions.py; co-located tests in E-01..E-04 and added 3-platform mypy in E-05).
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering Textual/Rich markup injection, widget type safety, malformed `.pubrun.toml` preservation, and atomic symlink-safe archiving.

## Goal

Harden Textual User Interface (TUI) widgets against Rich/Textual `MarkupError` startup and render crashes on valid filenames, command arguments, and error text containing brackets (`[/]`, `[gpu=0:1]`), guard widgets against non-string lock fields (`run_id`, `script`, `args`, `status`, `hostname`) and non-numeric manifest fields, stop `ConfigPanel.save_settings` from silently overwriting malformed Tom's Obvious, Minimal Language (TOML) files (`.pubrun.toml`), and make `ActionsPanel.archive_selected_run` atomic, symlink-safe across symlink loops (`ELOOP`), and resilient to archive filename collisions.

```mermaid
flowchart TD
    SAVE["ConfigPanel.save_settings"] --> EXISTS{"target_path exists or is symlink?"}
    EXISTS -->|"No"| WRITE["Merge and write atomically via _atomic_write_text"]
    EXISTS -->|"Yes"| FILE{"Regular file and tomllib.load succeeds?"}
    FILE -->|"No (dir, symlink, OSError, UTF-8, or TOML error)"| ABORT["Notify error (markup=False) and abort without overwrite"]
    FILE -->|"Yes"| WRITE
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item covers one focused change and its matching `V-*` item verifies concrete pasted evidence. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Markup injection and widget type-safety hardening

- [ ] E-01 Neutralize Rich/Textual markup in `DataTable` cells and harden numeric and string coercion in `src/pubrun/tui/widgets/details.py`, with behavior-based regression tests in `tests/test_tui_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. Import `Text` from `rich.text` inside the existing `try: ... except ImportError:` block (`src/pubrun/tui/widgets/details.py:10-27`) with a safe fallback stub when optional `[tui]` dependencies are absent, keeping pure helpers importable without `textual`/`rich`.
    2. `update_packages_pane` (`details.py:492`) and `update_subprocesses_pane` (`details.py:507`) wrap every untrusted cell string in `Text(...)` so `[/]` or `[red]` never triggers `MarkupError` or styling injection.
    3. `update_general_pane` (`details.py:321,376-388,412-413,424`) routes all five numeric resource/hardware fields (`r.rss_bytes`, `r.cpu_percent`, `peak_rss_bytes`, `peak_cpu_percent`, and `memory_total_bytes`) through the already-imported `pubrun.status._as_float` (rejecting strings, booleans, dicts, `NaN`, and `Inf`, passing `int(val)` to `_format_bytes` only when non-negative), escapes/coerces `r.pid` and `r.status` safely, and coerces non-string `hostname_val` (`hostname_val not in (None, "")`) to `str` before `_escape_markup`.
    4. Regression tests in `tests/test_tui_bugs.py` verify `[/]` and `[red]` in package/subprocess cells render literally without `MarkupError`, and non-numeric `peak_rss_bytes`/`peak_cpu_percent`/`memory_total_bytes`/`rss_bytes`/`cpu_percent` plus non-string lock `hostname` render safely in `update_general_pane`.
  - Execution state: pending

- [ ] E-02 Neutralize Textual markup and non-string `RunInfo` field crashes across `src/pubrun/tui/widgets/diff.py`, `src/pubrun/tui/widgets/viewer.py`, `src/pubrun/tui/widgets/resources.py`, and `src/pubrun/tui/widgets/sidebar.py`, with behavior-based regression tests in `tests/test_tui_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. `DiffView.populate_dropdowns` (`src/pubrun/tui/widgets/diff.py:61-64`) coerces both `r.script` and `r.run_id` safely to `str` before slicing `[:8]` and passes `Text(...)` labels to `Select` options so scripts/IDs like `train[gpu=0:1].py` or `[/]` never crash startup.
    2. `LogViewer.display_run_logs` (`src/pubrun/tui/widgets/viewer.py:10-16,139`) imports `Text` from `rich.text` and passes `Text(f.name)` labels to `Select` options so log filenames like `[rank=0:1].log` or `[/].log` never raise `MarkupError`.
    3. `RunResourcesView.display_run` (`src/pubrun/tui/widgets/resources.py:13-17,148-173`) imports `Text` from `rich.text` and wraps all plain-text `body.update(Text(...))` calls (including the exception fallback at line 173) so brackets in exception messages or resource text never trigger `MarkupError`.
    4. `RunsSidebar._render_tree` (`src/pubrun/tui/widgets/sidebar.py:73-107`) coerces all four `RunInfo` display/search fields (`r.run_id`, `r.script`, `r.args`, and `r.status`) safely to `str` before `.lower()`, `[:8]`, `Text(...)`, and `.upper()`.
    5. Regression tests in `tests/test_tui_bugs.py` verify `[gpu=0:1].py`, `[rank=0:1].log`, `[/]` exception text in `RunResourcesView`, and non-string `run_id`/`script`/`args`/`status` render and filter cleanly across all four widgets.
  - Execution state: pending

### Task group 2: Config preservation and atomic archiving

- [ ] E-03 Guard `ConfigPanel.load_settings` against non-string `sensitive_keys_regex`, refuse to overwrite malformed `.pubrun.toml` in `ConfigPanel.save_settings`, and disable markup parsing on dynamic notifications in `src/pubrun/tui/widgets/config.py`, with behavior-based regression tests in `tests/test_tui_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. `ConfigPanel.load_settings` (`src/pubrun/tui/widgets/config.py:311`) validates `isinstance(raw_regex, str)` before assigning `#cfg-sensitive-regex` (defaulting to `""` and warning cleanly with `markup=False` when non-string and non-`None`) so a TOML list or integer never crashes `ConfigPanel.on_mount()`.
    2. `ConfigPanel.save_settings` (`src/pubrun/tui/widgets/config.py:345-389`) resolves `target_path = self._target_path()` before writing; when `target_path.exists() or target_path.is_symlink()`, it verifies `target_path.is_file()` and strictly parses it with `tomllib.load` in binary mode (catching `OSError`, `UnicodeDecodeError`, and `tomllib.TOMLDecodeError`), notifying the user with `markup=False` and aborting without modifying disk if reading or parsing fails.
    3. Dynamic `self.app.notify(...)` calls in `config.py` (`_set_select` line 252, deprecated `core.profile` line 270, invalid regex line 331, TOML serialization error line 382, and the new malformed-file refusal) pass `markup=False` so bracketed `[section]` or regex error text cannot crash `Toast.render()`.
    4. Regression tests in `tests/test_tui_bugs.py` verify non-string `sensitive_keys_regex` loads without crashing and `save_settings` preserves malformed/non-UTF-8 `.pubrun.toml` files verbatim on disk while surfacing an error notification under `run_test(notifications=True)`.
  - Execution state: pending

- [ ] E-04 Neutralize `ConfirmDeleteModal` markup, coerce non-string `run_id`, and make `ActionsPanel.archive_selected_run` atomic, symlink-loop-safe, and collision-safe in `src/pubrun/tui/widgets/actions.py`, with behavior-based regression tests in `tests/test_tui_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. Import `os` and `uuid` in `src/pubrun/tui/widgets/actions.py`.
    2. `ConfirmDeleteModal.compose` (`actions.py:167-181`) coerces `self.run_id` safely to `str` before `[:8]` and passes `Text(...)` to the confirmation `Label` so bracketed IDs like `[a=b:c]` or `[/]` never raise `MarkupError`; `ActionsPanel.on_button_pressed` (`actions.py:436`) and `ActionsPanel.handle_deletion_result` (`actions.py:537`) coerce `self.run_info.run_id` safely to `str` before passing or slicing `[:8]`.
    3. `ActionsPanel.archive_selected_run` (`actions.py:482-531`) rejects a symlinked `r.run_dir` (`r.run_dir.is_symlink()`), walks regular files safely without following directory symlinks (guarding `is_symlink()`, `is_file()`, and `file_p.resolve().relative_to(resolved_run_dir)` against `(OSError, ValueError, RuntimeError)` so symlink loops survive on Python 3.8 through 3.14), writes to a unique sibling temp file in `archive_dir` (`BaseException`-safe cleanup in `finally:` before `os.replace`), and disambiguates colliding `safe_stem` archive paths ONLY when `zip_path.exists() or zip_path.is_symlink()` (trying `{safe_stem}-2.zip`, `{safe_stem}-3.zip`, ... with a bounded ceiling and `resolved_zip.parent == resolved_archive` check so first-time archives keep `{safe_stem}.zip`).
    4. Dynamic `self.app.notify(...)` calls in `archive_selected_run` (`lines 488, 515, 527, 530`) and `handle_deletion_result` (`lines 541, 546`) pass `markup=False`.
    5. Regression tests in `tests/test_tui_bugs.py` verify `[a=b:c]` and non-string `run_id` in `ConfirmDeleteModal` and `handle_deletion_result`, atomic temp-file archive creation with zero partial `.zip`/`.tmp` left on write error, symlink-loop survival (skipping cleanly on Operating Systems (OSes) that disallow symlink creation), and collision disambiguation preserving an earlier run's archive.
  - Execution state: pending

### Task group 3: Combined TUI regression and cross-platform type-check gate

- [ ] E-05 Run all targeted TUI `pytest` suites and 3-platform `mypy` type checks across `src/pubrun/tui/`.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py` and 3-platform `mypy` (`mypy src/pubrun/tui/`, `mypy --platform win32 src/pubrun/tui/`, `mypy --platform darwin src/pubrun/tui/`) all exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/tui/` is an optional extra (`textual>=0.80.0`, `rich>=13.0.0`, installed via `pip install -e ".[tui]"`). TUI tests use `pytest.importorskip("textual")` and `run_test(notifications=True)` when exercising `Toast.render()` markup safety; `App.notify(..., markup=False)` is supported in `textual>=0.80.0` and forwarded by `tests/test_tui_widgets.py::_capture_notifications`.
- `src/pubrun/tui/widgets/details.py` intentionally guards `textual`/`rich` imports in `try: ... except ImportError:` so pure helpers stay importable without `[tui]`.
- `src/pubrun/tui/widgets/config.py::_atomic_write_text` establishes the sibling-tempfile + `os.replace` + `finally:` unlink pattern for TUI disk writes.
- Cross-Set overlap note: unreviewed sibling plans `yr2aww` (`Set: a1128-bugs`, Order 8) and `15v5mh` (`Set: a1128-memres`, Order 3) also touch TUI markup (`BUG-47`), numeric metrics / `sensitive_keys_regex` (`BUG-50`), and atomic archiving (`BUG-48`, `MEM-10`). `9y3v5i` retains its full scope so Set `a1128-edge` remains self-contained (`q0ncqb` `E-08`), and aligns its atomic-archive, symlinked-`run_dir`, and first-archive filename (`{safe_stem}.zip`) contracts so execution in either order composes cleanly without breaking `tests/test_tui_widgets.py::TestActionsArchive`.
- `.github/workflows/ci.yml` runs `mypy` on the host platform plus `--platform win32` and `--platform darwin`; validate all three platforms in `E-05`.
- Tests exercise observable widget behavior and file outputs; no code-pinning tests.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-58 | High | Low (usability) | QA / Security Engineer | `src/pubrun/tui/widgets/details.py` (`update_packages_pane`, `update_subprocesses_pane`): raw strings containing `[/]` (e.g., `grep '[/]'`) crash the TUI event loop with `rich.errors.MarkupError` in `DataTable.add_row`. |
| EC-59 | High | Low (usability) | QA / Security Engineer | `src/pubrun/tui/widgets/diff.py`, `viewer.py`, `actions.py`, `resources.py`, `config.py`: valid filenames, run IDs, or error text containing `[gpu=0:1]` or `[/]` crash `Select`, `Label`, `Static.update`, and dynamic `app.notify` toasts with `MarkupError` (including immediately on TUI mount in `DiffView.populate_dropdowns`). |
| EC-60 | High | Low (functionality) | QA Engineer | `src/pubrun/tui/widgets/details.py` (`update_general_pane`): non-numeric `rss_bytes`/`cpu_percent`/`peak_rss_bytes`/`peak_cpu_percent`/`memory_total_bytes` or non-string lock `hostname`/`pid`/`status` raise `TypeError`/`ValueError`, crashing the TUI when viewing the run. |
| EC-61 | High | Low (functionality) | QA Engineer | `src/pubrun/tui/widgets/sidebar.py`, `diff.py`, `actions.py`: non-string lock fields (`run_id`, `script`, `args`, `status`) crash `RunsSidebar.on_mount()`, search filtering, diff dropdowns, delete modal, and deletion handler with `TypeError`/`AttributeError`. |
| EC-62 | High | Low (functionality) | QA Engineer | `src/pubrun/tui/widgets/config.py` (`ConfigPanel.save_settings`): when `.pubrun.toml` has a syntax error, invalid UTF-8, or is a non-regular file/symlink, `load_local_config()` returns `None` and `save_settings` silently overwrites `.pubrun.toml` with only 5 TUI sections, wiping all other user configuration. |
| EC-63 | Medium | Low (functionality) | QA Engineer | `src/pubrun/tui/widgets/config.py` (`ConfigPanel.load_settings`): non-string `redaction.sensitive_keys_regex` crashes `ConfigPanel.on_mount()` with `AttributeError`. |
| EC-64 | Medium | Low (functionality) | QA Engineer | `src/pubrun/tui/widgets/actions.py` (`ActionsPanel.archive_selected_run`): writes `.zip` non-atomically (leaving truncated zips on failure), allows symlinked `run_dir`, silently overwrites colliding `safe_stem` archives, and catches only `ValueError` instead of `(OSError, ValueError, RuntimeError)` on symlink loops (`ELOOP`). |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/tui/widgets/details.py` and `tests/test_tui_bugs.py` (`E-01`):** Import `rich.text.Text` inside the guarded `try`/`except ImportError` block with a fallback stub. Wrap cell values in `Text(...)` inside `update_packages_pane` and `update_subprocesses_pane`. Route `r.rss_bytes`, `r.cpu_percent`, `peak_rss_bytes`, `peak_cpu_percent`, and `memory_total_bytes` through `pubrun.status._as_float` (passing `int(val)` to `_format_bytes` when non-negative), guard `r.pid` and `r.status`, and coerce non-string `hostname_val` to `str` before `_escape_markup`. Add regression tests in `tests/test_tui_bugs.py`.
2. **`src/pubrun/tui/widgets/{diff,viewer,resources,sidebar}.py` and `tests/test_tui_bugs.py` (`E-02`):** Import `Text` in `viewer.py` and `resources.py`. Pass `Text(...)` labels to `Select` options in `DiffView.populate_dropdowns` and `LogViewer.display_run_logs`, coercing `r.script` and `r.run_id` safely in `diff.py`. Wrap all plain-text `body.update(Text(...))` calls in `RunResourcesView.display_run`. Coerce `r.run_id`, `r.script`, `r.args`, and `r.status` safely to `str` in `RunsSidebar._render_tree`. Add regression tests in `tests/test_tui_bugs.py`.
3. **`src/pubrun/tui/widgets/config.py` and `tests/test_tui_bugs.py` (`E-03`):** Validate `isinstance(raw_regex, str)` in `ConfigPanel.load_settings` (warning with `markup=False` when non-string and non-`None`). In `ConfigPanel.save_settings`, if `target_path.exists() or target_path.is_symlink()`, require `target_path.is_file()` and parse strictly with `tomllib.load`; on non-file, `OSError`, `UnicodeDecodeError`, or `tomllib.TOMLDecodeError`, notify the user with `markup=False` and return without modifying disk. Pass `markup=False` on dynamic `app.notify(...)` calls in `config.py`. Add regression tests in `tests/test_tui_bugs.py`.
4. **`src/pubrun/tui/widgets/actions.py` and `tests/test_tui_bugs.py` (`E-04`):** Import `os` and `uuid`. Coerce `run_id` to `str` in `ConfirmDeleteModal.compose`, `ActionsPanel.on_button_pressed`, and `ActionsPanel.handle_deletion_result`, and pass `Text(...)` to `ConfirmDeleteModal`'s confirmation `Label`. In `archive_selected_run`, reject symlinked `r.run_dir`, walk regular files without following directory symlinks while catching `(OSError, ValueError, RuntimeError)` around `is_symlink()`/`is_file()`/`resolve()`, write to a unique sibling temp file in `archive_dir` with `BaseException`-safe cleanup in `finally:` before `os.replace`, disambiguate colliding `safe_stem` archive paths only when `zip_path.exists() or zip_path.is_symlink()`, and pass `markup=False` on dynamic `app.notify(...)` calls. Add regression tests in `tests/test_tui_bugs.py`.
5. **Combined TUI regression and cross-platform type-check gate (`E-05`):** Run all three TUI `pytest` suites and 3-platform `mypy`.

## Deferred / out of scope (with reason)

- `CHANGELOG.md` update: internal TUI bug/hardening fixes are summarized at release time via `/release-notes` rather than per-IPD changelog edits.
  - Carrier-Declined: handled by `/release-notes` at release time per repository convention.

## Scope check

- Over-scope: none.
- Under-scope: none for this subsystem.

## Required tests / validation

Run:
1. `python -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py`
2. `mypy src/pubrun/tui/`
3. `mypy --platform win32 src/pubrun/tui/`
4. `mypy --platform darwin src/pubrun/tui/`

## Spec / documentation sync

N/A: changes fix widget crash, markup-injection, and data-loss edge cases within existing TUI behavior.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/tui/widgets/details.py tests/test_tui_bugs.py` and pasted `python -m pytest tests/test_tui_bugs.py -v` output (exit code `0`) confirming `[/]` and `[red]` in subprocess/package cells render literally without `MarkupError`, non-numeric resource/hardware fields and non-string lock `hostname`/`pid`/`status` do not crash `update_general_pane`, and `details.py` pure helpers remain importable without `textual`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/tui/widgets/diff.py src/pubrun/tui/widgets/viewer.py src/pubrun/tui/widgets/resources.py src/pubrun/tui/widgets/sidebar.py tests/test_tui_bugs.py` and pasted `python -m pytest tests/test_tui_bugs.py -v` output (exit code `0`) confirming `[gpu=0:1].py`, `[rank=0:1].log`, `[/]` exception text in `RunResourcesView`, and non-string `run_id`/`script`/`args`/`status` render and filter cleanly without crashing.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/tui/widgets/config.py tests/test_tui_bugs.py` and pasted `python -m pytest tests/test_tui_bugs.py -v` output (exit code `0`) confirming non-string `sensitive_keys_regex` loads cleanly, `save_settings` preserves malformed/non-UTF-8 `.pubrun.toml` on disk, and bracketed TOML/regex error notifications render safely under `run_test(notifications=True)`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/tui/widgets/actions.py tests/test_tui_bugs.py` and pasted `python -m pytest tests/test_tui_bugs.py -v` output (exit code `0`) confirming `[a=b:c]` and non-string `run_id` in `ConfirmDeleteModal`/`handle_deletion_result`, atomic temp-file archive creation with cleanup on error, symlinked `run_dir` rejection and symlink-loop survival, and collision disambiguation preserving existing archives while keeping `{safe_stem}.zip` on first archive.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted runner output showing exit code `0` for `python -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py` and all three `mypy` commands (`mypy src/pubrun/tui/`, `mypy --platform win32 src/pubrun/tui/`, `mypy --platform darwin src/pubrun/tui/`).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan. Do not execute until `Status: approved` is set by a human reviewer and all blocking open questions are resolved.

Execution contract:
- Scope fence: edits are declared under `- Scope-Paths:`; any out-of-scope file modified or declared file left unmodified must be justified at finalize with `--scope-reason` or `--scope-ack`.
- Honesty rule: you MUST run every required test and check and paste the actual runner output into `Observed evidence:`; never claim tests or checks passed without running them.
- Commits and push: commit only the paths you modified via `aw commit <plan> -- <paths>`; never push without an explicit human directive.
- Lifecycle transition: once all `E-*` items are `performed` and all `V-*` items are `pass`, the plan must be finalized to `.aw/records/plans/executed/` via `aw ipd finalize`. When executed by a runner, the runner owns `aw ipd finalize`; when executed manually, the executor runs `aw ipd finalize`.
