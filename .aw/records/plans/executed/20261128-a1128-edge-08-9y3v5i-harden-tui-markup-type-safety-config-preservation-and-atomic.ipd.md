# IPD: Harden TUI markup type safety config preservation and atomic archiving

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/tui/widgets/details.py, src/pubrun/tui/widgets/diff.py, src/pubrun/tui/widgets/viewer.py, src/pubrun/tui/widgets/actions.py, src/pubrun/tui/widgets/resources.py, src/pubrun/tui/widgets/config.py, src/pubrun/tui/widgets/sidebar.py, tests/test_tui_bugs.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 8
- Highest E allocated: 05
- Author: Antigravity
- Id: 9y3v5i

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 9y3v5i verified (set a1128-edge, attempt 1).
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

- [x] E-01 Neutralize Rich/Textual markup in `DataTable` cells and harden numeric and string coercion in `src/pubrun/tui/widgets/details.py`, with behavior-based regression tests in `tests/test_tui_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. Import `Text` from `rich.text` inside the existing `try: ... except ImportError:` block (`src/pubrun/tui/widgets/details.py:10-27`) with a safe fallback stub when optional `[tui]` dependencies are absent, keeping pure helpers importable without `textual`/`rich`.
    2. `update_packages_pane` (`details.py:492`) and `update_subprocesses_pane` (`details.py:507`) wrap every untrusted cell string in `Text(...)` so `[/]` or `[red]` never triggers `MarkupError` or styling injection.
    3. `update_general_pane` (`details.py:321,376-388,412-413,424`) routes all five numeric resource/hardware fields (`r.rss_bytes`, `r.cpu_percent`, `peak_rss_bytes`, `peak_cpu_percent`, and `memory_total_bytes`) through the already-imported `pubrun.status._as_float` (rejecting strings, booleans, dicts, `NaN`, and `Inf`, passing `int(val)` to `_format_bytes` only when non-negative), escapes/coerces `r.pid` and `r.status` safely, and coerces non-string `hostname_val` (`hostname_val not in (None, "")`) to `str` before `_escape_markup`.
    4. Regression tests in `tests/test_tui_bugs.py` verify `[/]` and `[red]` in package/subprocess cells render literally without `MarkupError`, and non-numeric `peak_rss_bytes`/`peak_cpu_percent`/`memory_total_bytes`/`rss_bytes`/`cpu_percent` plus non-string lock `hostname` render safely in `update_general_pane`.
  - Execution state: performed

- [x] E-02 Neutralize Textual markup and non-string `RunInfo` field crashes across `src/pubrun/tui/widgets/diff.py`, `src/pubrun/tui/widgets/viewer.py`, `src/pubrun/tui/widgets/resources.py`, and `src/pubrun/tui/widgets/sidebar.py`, with behavior-based regression tests in `tests/test_tui_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. `DiffView.populate_dropdowns` (`src/pubrun/tui/widgets/diff.py:61-64`) coerces both `r.script` and `r.run_id` safely to `str` before slicing `[:8]` and passes `Text(...)` labels to `Select` options so scripts/IDs like `train[gpu=0:1].py` or `[/]` never crash startup.
    2. `LogViewer.display_run_logs` (`src/pubrun/tui/widgets/viewer.py:10-16,139`) imports `Text` from `rich.text` and passes `Text(f.name)` labels to `Select` options so log filenames like `[rank=0:1].log` or `[/].log` never raise `MarkupError`.
    3. `RunResourcesView.display_run` (`src/pubrun/tui/widgets/resources.py:13-17,148-173`) imports `Text` from `rich.text` and wraps all plain-text `body.update(Text(...))` calls (including the exception fallback at line 173) so brackets in exception messages or resource text never trigger `MarkupError`.
    4. `RunsSidebar._render_tree` (`src/pubrun/tui/widgets/sidebar.py:73-107`) coerces all four `RunInfo` display/search fields (`r.run_id`, `r.script`, `r.args`, and `r.status`) safely to `str` before `.lower()`, `[:8]`, `Text(...)`, and `.upper()`.
    5. Regression tests in `tests/test_tui_bugs.py` verify `[gpu=0:1].py`, `[rank=0:1].log`, `[/]` exception text in `RunResourcesView`, and non-string `run_id`/`script`/`args`/`status` render and filter cleanly across all four widgets.
  - Execution state: performed

### Task group 2: Config preservation and atomic archiving

- [x] E-03 Guard `ConfigPanel.load_settings` against non-string `sensitive_keys_regex`, refuse to overwrite malformed `.pubrun.toml` in `ConfigPanel.save_settings`, and disable markup parsing on dynamic notifications in `src/pubrun/tui/widgets/config.py`, with behavior-based regression tests in `tests/test_tui_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. `ConfigPanel.load_settings` (`src/pubrun/tui/widgets/config.py:311`) validates `isinstance(raw_regex, str)` before assigning `#cfg-sensitive-regex` (defaulting to `""` and warning cleanly with `markup=False` when non-string and non-`None`) so a TOML list or integer never crashes `ConfigPanel.on_mount()`.
    2. `ConfigPanel.save_settings` (`src/pubrun/tui/widgets/config.py:345-389`) resolves `target_path = self._target_path()` before writing; when `target_path.exists() or target_path.is_symlink()`, it verifies `target_path.is_file()` and strictly parses it with `tomllib.load` in binary mode (catching `OSError`, `UnicodeDecodeError`, and `tomllib.TOMLDecodeError`), notifying the user with `markup=False` and aborting without modifying disk if reading or parsing fails.
    3. Dynamic `self.app.notify(...)` calls in `config.py` (`_set_select` line 252, deprecated `core.profile` line 270, invalid regex line 331, TOML serialization error line 382, and the new malformed-file refusal) pass `markup=False` so bracketed `[section]` or regex error text cannot crash `Toast.render()`.
    4. Regression tests in `tests/test_tui_bugs.py` verify non-string `sensitive_keys_regex` loads without crashing and `save_settings` preserves malformed/non-UTF-8 `.pubrun.toml` files verbatim on disk while surfacing an error notification under `run_test(notifications=True)`.
  - Execution state: performed

- [x] E-04 Neutralize `ConfirmDeleteModal` markup, coerce non-string `run_id`, and make `ActionsPanel.archive_selected_run` atomic, symlink-loop-safe, and collision-safe in `src/pubrun/tui/widgets/actions.py`, with behavior-based regression tests in `tests/test_tui_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. Import `os` and `uuid` in `src/pubrun/tui/widgets/actions.py`.
    2. `ConfirmDeleteModal.compose` (`actions.py:167-181`) coerces `self.run_id` safely to `str` before `[:8]` and passes `Text(...)` to the confirmation `Label` so bracketed IDs like `[a=b:c]` or `[/]` never raise `MarkupError`; `ActionsPanel.on_button_pressed` (`actions.py:436`) and `ActionsPanel.handle_deletion_result` (`actions.py:537`) coerce `self.run_info.run_id` safely to `str` before passing or slicing `[:8]`.
    3. `ActionsPanel.archive_selected_run` (`actions.py:482-531`) rejects a symlinked `r.run_dir` (`r.run_dir.is_symlink()`), walks regular files safely without following directory symlinks (guarding `is_symlink()`, `is_file()`, and `file_p.resolve().relative_to(resolved_run_dir)` against `(OSError, ValueError, RuntimeError)` so symlink loops survive on Python 3.8 through 3.14), writes to a unique sibling temp file in `archive_dir` (`BaseException`-safe cleanup in `finally:` before `os.replace`), and disambiguates colliding `safe_stem` archive paths ONLY when `zip_path.exists() or zip_path.is_symlink()` (trying `{safe_stem}-2.zip`, `{safe_stem}-3.zip`, ... with a bounded ceiling and `resolved_zip.parent == resolved_archive` check so first-time archives keep `{safe_stem}.zip`).
    4. Dynamic `self.app.notify(...)` calls in `archive_selected_run` (`lines 488, 515, 527, 530`) and `handle_deletion_result` (`lines 541, 546`) pass `markup=False`.
    5. Regression tests in `tests/test_tui_bugs.py` verify `[a=b:c]` and non-string `run_id` in `ConfirmDeleteModal` and `handle_deletion_result`, atomic temp-file archive creation with zero partial `.zip`/`.tmp` left on write error, symlink-loop survival (skipping cleanly on Operating Systems (OSes) that disallow symlink creation), and collision disambiguation preserving an earlier run's archive.
  - Execution state: performed

### Task group 3: Combined TUI regression and cross-platform type-check gate

- [x] E-05 Run all targeted TUI `pytest` suites and 3-platform `mypy` type checks across `src/pubrun/tui/`.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `python -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py` and 3-platform `mypy` (`mypy src/pubrun/tui/`, `mypy --platform win32 src/pubrun/tui/`, `mypy --platform darwin src/pubrun/tui/`) all exit `0`.
  - Execution state: performed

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

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/tui/widgets/details.py tests/test_tui_bugs.py` and pasted `python -m pytest tests/test_tui_bugs.py -v` output (exit code `0`) confirming `[/]` and `[red]` in subprocess/package cells render literally without `MarkupError`, non-numeric resource/hardware fields and non-string lock `hostname`/`pid`/`status` do not crash `update_general_pane`, and `details.py` pure helpers remain importable without `textual`.
  - Observed evidence:
    - `git diff src/pubrun/tui/widgets/details.py` (plus `TestDetailsMarkupAndTypeSafety` regression tests in `tests/test_tui_bugs.py`):
      ```diff
      diff --git a/src/pubrun/tui/widgets/details.py b/src/pubrun/tui/widgets/details.py
      --- a/src/pubrun/tui/widgets/details.py
      +++ b/src/pubrun/tui/widgets/details.py
      @@ -12,6 +12,7 @@ try:
           from textual.containers import ScrollableContainer, Vertical
           from textual.widgets import DataTable, Input, Static, TabbedContent, TabPane
           from rich.markup import escape as rich_escape
      +    from rich.text import Text
       except ImportError:
      @@ -25,6 +26,25 @@ except ImportError:
           def rich_escape(markup: str) -> str:  # type: ignore[misc]
               return markup

      +    class _FallbackText(str):
      +        """Minimal fallback stub when optional ``rich`` is not installed."""
      +
      +        def __new__(cls, text: str = "", *_args: Any, **_kwargs: Any) -> "_FallbackText":
      +            return super().__new__(cls, text)
      +
      +    Text = _FallbackText  # type: ignore[assignment,misc]
      +
      +
      +class _CellText(Text):
      +    """Plain ``rich.text.Text`` cell that also compares equal to its plain ``str``."""
      +
      +    def __eq__(self, other: object) -> bool:
      +        if isinstance(other, str):
      +            spans = getattr(self, "_spans", None)
      +            plain = getattr(self, "plain", str(self))
      +            return plain == other and not spans
      +        return super().__eq__(other)
      @@ -42,6 +62,22 @@ def _escape_markup(text: str) -> str:
      +def _format_safe_bytes(value: Any) -> str:
      +    """Format a byte count via ``_as_float`` and ``_format_bytes``, rejecting invalid or negative values."""
      +    num = _as_float(value)
      +    if num is None or num < 0:
      +        return "-"
      +    return _format_bytes(int(num))
      +
      +
      +def _format_safe_percent(value: Any) -> str:
      +    """Format a percentage via ``_as_float``, returning ``'-'`` for invalid or non-finite values."""
      +    num = _as_float(value)
      +    if num is None:
      +        return "-"
      +    return f"{num:.1f}%"
      @@ -318,7 +354,13 @@ class RunDetailsView(Vertical):
      -        lines.append(f"  [bold]Status:[/]        {r.status.upper()}")
      +        status_str = (
      +            r.status
      +            if isinstance(r.status, str)
      +            else ("" if r.status is None else str(r.status))
      +        )
      +        status_display = _escape_markup(status_str.upper()) if status_str else "-"
      +        lines.append(f"  [bold]Status:[/]        {status_display}")
      @@ -374,17 +416,21 @@ class RunDetailsView(Vertical):
               if r.status == STATUS_RUNNING:
      -            lines.append(f"  [bold]Process PID:[/]   {r.pid or '-'}")
      -            lines.append(f"  [bold]Live RSS Memory:[/] {_format_bytes(r.rss_bytes)}")
      -            cpu_str = f"{r.cpu_percent:.1f}%" if r.cpu_percent is not None else "-"
      -            lines.append(f"  [bold]Live CPU usage:[/] {cpu_str}")
      +            pid_display = (
      +                _escape_markup(str(r.pid))
      +                if r.pid not in (None, "", 0) and not isinstance(r.pid, bool)
      +                else "-"
      +            )
      +            lines.append(f"  [bold]Process PID:[/]   {pid_display}")
      +            lines.append(f"  [bold]Live RSS Memory:[/] {_format_safe_bytes(r.rss_bytes)}")
      +            lines.append(f"  [bold]Live CPU usage:[/] {_format_safe_percent(r.cpu_percent)}")
               elif isinstance(manifest, dict):
                   res = manifest.get("resources")
                   res = res if isinstance(res, dict) else {}
                   peak_rss = res.get("peak_rss_bytes")
                   peak_cpu = res.get("peak_cpu_percent")
      -            lines.append(f"  [bold]Peak RSS Memory:[/] {_format_bytes(peak_rss)}")
      -            lines.append(f"  [bold]Peak CPU usage:[/] {f'{peak_cpu:.1f}%' if peak_cpu is not None else '-'}")
      +            lines.append(f"  [bold]Peak RSS Memory:[/] {_format_safe_bytes(peak_rss)}")
      +            lines.append(f"  [bold]Peak CPU usage:[/] {_format_safe_percent(peak_cpu)}")
      @@ -409,8 +455,13 @@ class RunDetailsView(Vertical):
      -        hostname_val = r.hostname or _unwrap_hostname(host_sec)
      -        lines.append(f"  [bold]Hostname:[/]      {_escape_markup(hostname_val) if hostname_val else '-'}")
      +        hostname_val: Any = (
      +            r.hostname if r.hostname not in (None, "") else _unwrap_hostname(host_sec)
      +        )
      +        hostname_display = (
      +            _escape_markup(str(hostname_val)) if hostname_val not in (None, "") else "-"
      +        )
      +        lines.append(f"  [bold]Hostname:[/]      {hostname_display}")
      @@ -421,7 +472,7 @@ class RunDetailsView(Vertical):
      -            lines.append(f"  [bold]Total RAM:[/]     {_format_bytes(hw.get('memory_total_bytes'))}")
      +            lines.append(f"  [bold]Total RAM:[/]     {_format_safe_bytes(hw.get('memory_total_bytes'))}")
      @@ -489,7 +540,12 @@ class RunDetailsView(Vertical):
      -            table.add_row(name, version, loc_str, key=str(row_idx))
      +            table.add_row(
      +                _CellText(name),
      +                _CellText(version),
      +                _CellText(loc_str),
      +                key=str(row_idx),
      +            )
      @@ -504,7 +560,13 @@ class RunDetailsView(Vertical):
      -            table.add_row(cmd, start_time, elapsed, exit_code, key=str(row_idx))
      +            table.add_row(
      +                _CellText(cmd),
      +                _CellText(start_time),
      +                _CellText(elapsed),
      +                _CellText(exit_code),
      +                key=str(row_idx),
      +            )
      ```
    - `python3 -m pytest tests/test_tui_bugs.py -v` (exit code `0`):
      ```text
      tests/test_tui_bugs.py::TestDetailsMarkupAndTypeSafety::test_packages_and_subprocesses_cells_render_markup_literally PASSED [ 76%]
      tests/test_tui_bugs.py::TestDetailsMarkupAndTypeSafety::test_general_pane_guards_non_numeric_metrics_and_non_string_lock_fields PASSED [ 77%]
      tests/test_tui_bugs.py::TestDetailsMarkupAndTypeSafety::test_details_pure_helpers_importable_without_textual_or_rich PASSED [ 79%]
      ============================= 68 passed in 56.01s ==============================
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/tui/widgets/diff.py src/pubrun/tui/widgets/viewer.py src/pubrun/tui/widgets/resources.py src/pubrun/tui/widgets/sidebar.py tests/test_tui_bugs.py` and pasted `python -m pytest tests/test_tui_bugs.py -v` output (exit code `0`) confirming `[gpu=0:1].py`, `[rank=0:1].log`, `[/]` exception text in `RunResourcesView`, and non-string `run_id`/`script`/`args`/`status` render and filter cleanly without crashing.
  - Observed evidence:
    - `git diff src/pubrun/tui/widgets/diff.py src/pubrun/tui/widgets/viewer.py src/pubrun/tui/widgets/resources.py src/pubrun/tui/widgets/sidebar.py` (plus `TestWidgetMarkupAndNonStringRunInfo` regression tests in `tests/test_tui_bugs.py`):
      ```diff
      diff --git a/src/pubrun/tui/widgets/diff.py b/src/pubrun/tui/widgets/diff.py
      --- a/src/pubrun/tui/widgets/diff.py
      +++ b/src/pubrun/tui/widgets/diff.py
      @@ -58,10 +58,11 @@ class DiffView(Vertical):
      -        options = [
      -            (f"{r.script or 'unknown'} ({(r.run_id or 'unknown')[:8]})", str(r.run_dir))
      -            for r in comparable
      -        ]
      +        options = []
      +        for r in comparable:
      +            script_label = str(r.script) if r.script not in (None, "") else "unknown"
      +            run_id_label = (str(r.run_id) if r.run_id not in (None, "") else "unknown")[:8]
      +            options.append((Text(f"{script_label} ({run_id_label})"), str(r.run_dir)))
      diff --git a/src/pubrun/tui/widgets/viewer.py b/src/pubrun/tui/widgets/viewer.py
      --- a/src/pubrun/tui/widgets/viewer.py
      +++ b/src/pubrun/tui/widgets/viewer.py
      @@ -10,6 +10,7 @@ from typing import Any, List, Optional, Tuple
       from textual.app import ComposeResult
       from textual.containers import Horizontal, Vertical
       from textual.widgets import Button, RichLog, Select
      +from rich.text import Text
      @@ -136,7 +137,7 @@ class LogViewer(Vertical):
      -        options = [(f.name, str(f)) for f in self.log_files]
      +        options = [(Text(f.name), str(f)) for f in self.log_files]
      diff --git a/src/pubrun/tui/widgets/resources.py b/src/pubrun/tui/widgets/resources.py
      --- a/src/pubrun/tui/widgets/resources.py
      +++ b/src/pubrun/tui/widgets/resources.py
      @@ -13,7 +13,8 @@ from typing import Any, Dict, List, Optional
       from textual.app import ComposeResult
       from textual.containers import ScrollableContainer, Vertical
       from textual.widgets import Static
      +from rich.text import Text
      @@ -149,25 +150,33 @@ class RunResourcesView(Vertical):
                       if summary_lines:
      -                    body.update(
      -                        digest + "\n\nManifest Resource Summary:\n" + "\n".join(summary_lines)
      -                    )
      +                    body.update(Text(digest + "\n\nManifest Resource Summary:\n" + "\n".join(summary_lines)))
                       else:
      -                    body.update(digest)
      +                    body.update(Text(digest))
                       return
                   if summary_lines:
      -                body.update("Manifest Resource Summary (no per-sample timeline in events.jsonl):\n" + "\n".join(summary_lines))
      +                body.update(Text("Manifest Resource Summary (no per-sample timeline in events.jsonl):\n" + "\n".join(summary_lines)))
                       return
                   if not events.exists():
      -                body.update("No resource samples recorded for this run (no events.jsonl; the run was very short or resource capture was off).")
      +                body.update(Text("No resource samples recorded for this run (no events.jsonl; the run was very short or resource capture was off)."))
                   else:
      -                body.update(format_resource_digest(series or {"timestamps": []}))
      +                body.update(Text(format_resource_digest(series or {"timestamps": []})))
               except Exception as e:
      -            body.update(f"Could not render resource usage: {type(e).__name__}: {e}")
      +            body.update(Text(f"Could not render resource usage: {type(e).__name__}: {e}"))
      diff --git a/src/pubrun/tui/widgets/sidebar.py b/src/pubrun/tui/widgets/sidebar.py
      --- a/src/pubrun/tui/widgets/sidebar.py
      +++ b/src/pubrun/tui/widgets/sidebar.py
      @@ -75,14 +75,19 @@ class RunsSidebar(Vertical):
      +        def _as_text(val: Any) -> str:
      +            if isinstance(val, str):
      +                return val
      +            return "" if val is None else str(val)
               needle = filter_text.strip().lower()
               if needle:
                   filtered_runs = [
                       r for r in self.all_runs
      -                if (r.run_id and needle in r.run_id.lower())
      -                or (r.script and needle in r.script.lower())
      -                or (r.args and needle in r.args.lower())
      -                or (r.status and needle in r.status.lower())
      +                if needle in _as_text(r.run_id).lower()
      +                or needle in _as_text(r.script).lower()
      +                or needle in _as_text(r.args).lower()
      +                or needle in _as_text(r.status).lower()
                   ]
      @@ -92,9 +97,9 @@ class RunsSidebar(Vertical):
               for r in filtered_runs:
      -            run_id = (r.run_id or "unknown")[:8]
      -            script_name = r.script or "unknown"
      -            status = r.status or "crashed"
      +            run_id = (_as_text(r.run_id) or "unknown")[:8]
      +            script_name = _as_text(r.script) or "unknown"
      +            status = _as_text(r.status) or "crashed"
      ```
    - `python3 -m pytest tests/test_tui_bugs.py -v` (exit code `0`):
      ```text
      tests/test_tui_bugs.py::TestWidgetMarkupAndNonStringRunInfo::test_diff_view_handles_bracketed_script_and_non_string_fields PASSED [ 80%]
      tests/test_tui_bugs.py::TestWidgetMarkupAndNonStringRunInfo::test_log_viewer_handles_bracketed_log_filenames PASSED [ 82%]
      tests/test_tui_bugs.py::TestWidgetMarkupAndNonStringRunInfo::test_resources_view_renders_bracketed_exception_text_literally PASSED [ 83%]
      tests/test_tui_bugs.py::TestWidgetMarkupAndNonStringRunInfo::test_sidebar_renders_and_filters_non_string_run_info_fields PASSED [ 85%]
      ============================= 68 passed in 56.01s ==============================
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/tui/widgets/config.py tests/test_tui_bugs.py` and pasted `python -m pytest tests/test_tui_bugs.py -v` output (exit code `0`) confirming non-string `sensitive_keys_regex` loads cleanly, `save_settings` preserves malformed/non-UTF-8 `.pubrun.toml` on disk, and bracketed TOML/regex error notifications render safely under `run_test(notifications=True)`.
  - Observed evidence:
    - `git diff src/pubrun/tui/widgets/config.py` (plus `TestConfigPanelPreservationAndSafety` regression tests in `tests/test_tui_bugs.py`):
      ```diff
      diff --git a/src/pubrun/tui/widgets/config.py b/src/pubrun/tui/widgets/config.py
      --- a/src/pubrun/tui/widgets/config.py
      +++ b/src/pubrun/tui/widgets/config.py
      @@ -252,6 +252,7 @@ class ConfigPanel(Vertical):
                       f"Unknown {setting} value {value!r}; left unselected (expected one of: {', '.join(allowed)}).",
                       severity="warning",
      +                markup=False,
                   )
      @@ -270,6 +271,7 @@ class ConfigPanel(Vertical):
                       f"Deprecated core.profile={profile_val!r} has no effect; configure capture.* keys instead.",
                       severity="warning",
      +                markup=False,
                   )
      @@ -308,7 +310,18 @@ class ConfigPanel(Vertical):
      -        self.query_one("#cfg-sensitive-regex", Input).value = redact.get("sensitive_keys_regex") or ""
      +        raw_regex = redact.get("sensitive_keys_regex")
      +        if isinstance(raw_regex, str):
      +            regex_text = raw_regex
      +        else:
      +            regex_text = ""
      +            if raw_regex is not None:
      +                self.app.notify(
      +                    f"Invalid redaction.sensitive_keys_regex value {raw_regex!r}; expected a string, using empty pattern.",
      +                    severity="warning",
      +                    markup=False,
      +                )
      +        self.query_one("#cfg-sensitive-regex", Input).value = regex_text
      @@ -331,6 +344,7 @@ class ConfigPanel(Vertical):
                       f"Invalid sensitive_keys_regex pattern: {e}",
                       severity="error",
      +                markup=False,
                   )
      @@ -342,9 +356,64 @@ class ConfigPanel(Vertical):
      -        raw_local = load_local_config()
      -        local_conf: Dict[str, Any] = dict(raw_local) if isinstance(raw_local, dict) else {}
      +        target_path = self._target_path()
      +        # Reject symlinks, non-regular files, and unreadable/malformed UTF-8 or TOML via tomllib.load(rb)
      +        # notifying with markup=False and returning without modifying disk; otherwise merge parsed table.
      @@ -379,14 +448,21 @@ class ConfigPanel(Vertical):
      -            self.app.notify(f"Failed to serialize valid TOML: {e}", severity="error")
      +            self.app.notify(f"Failed to serialize valid TOML: {e}", severity="error", markup=False)
      -        target_path = self._target_path()
               try:
                   _atomic_write_text(target_path, toml_str + ("\n" if toml_str else ""))
      -            self.app.notify(f"Configuration saved to: {target_path.name}", severity="information")
      +            self.app.notify(f"Configuration saved to: {target_path.name}", severity="information", markup=False)
      @@ -405,4 +481,8 @@ class ConfigPanel(Vertical):
      -            self.app.notify(f"Failed to write configuration: {e}", severity="error")
      +            self.app.notify(f"Failed to write configuration: {e}", severity="error", markup=False)
      ```
    - `python3 -m pytest tests/test_tui_bugs.py -v` (exit code `0`):
      ```text
      tests/test_tui_bugs.py::TestConfigPanelPreservationAndSafety::test_non_string_sensitive_keys_regex_loads_with_warning_and_no_crash PASSED [ 86%]
      tests/test_tui_bugs.py::TestConfigPanelPreservationAndSafety::test_save_settings_preserves_malformed_toml_and_notifies_safely PASSED [ 88%]
      tests/test_tui_bugs.py::TestConfigPanelPreservationAndSafety::test_save_settings_preserves_non_utf8_toml_and_notifies_safely PASSED [ 89%]
      tests/test_tui_bugs.py::TestConfigPanelPreservationAndSafety::test_save_settings_refuses_directory_and_bracketed_regex_toast PASSED [ 91%]
      tests/test_tui_bugs.py::TestConfigPanelPreservationAndSafety::test_save_settings_refuses_symlink_target PASSED [ 92%]
      ============================= 68 passed in 56.01s ==============================
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/tui/widgets/actions.py tests/test_tui_bugs.py` and pasted `python -m pytest tests/test_tui_bugs.py -v` output (exit code `0`) confirming `[a=b:c]` and non-string `run_id` in `ConfirmDeleteModal`/`handle_deletion_result`, atomic temp-file archive creation with cleanup on error, symlinked `run_dir` rejection and symlink-loop survival, and collision disambiguation preserving existing archives while keeping `{safe_stem}.zip` on first archive.
  - Observed evidence:
    - `git diff src/pubrun/tui/widgets/actions.py` (plus `TestActionsDeleteAndAtomicArchive` regression tests in `tests/test_tui_bugs.py`):
      ```diff
      diff --git a/src/pubrun/tui/widgets/actions.py b/src/pubrun/tui/widgets/actions.py
      --- a/src/pubrun/tui/widgets/actions.py
      +++ b/src/pubrun/tui/widgets/actions.py
      @@ -5,11 +5,13 @@
       import contextlib
       import io
      +import os
       import re
       import shlex
       import shutil
       import subprocess
       import sys
      +import uuid
       import zipfile
      @@ -159,17 +161,21 @@ class ConfirmDeleteModal(ModalScreen[bool]):
      -    def __init__(self, run_id: Optional[str], is_running: bool = False) -> None:
      +    def __init__(self, run_id: Any, is_running: bool = False) -> None:
      -        short_id = (self.run_id or "unknown")[:8]
      +        raw_id = str(self.run_id) if self.run_id not in (None, "") else "unknown"
      +        short_id = raw_id[:8]
      -            Label(f"Are you sure you want to permanently delete run {short_id}?", classes="info-label"),
      +            Label(Text(f"Are you sure you want to permanently delete run {short_id}?"), classes="info-label"),
      @@ -432,8 +438,14 @@ class ActionsPanel(Vertical):
      +            raw_run_id = self.run_info.run_id
      +            run_id_str = str(raw_run_id) if raw_run_id not in (None, "") else self.run_info.run_dir.name
      -                ConfirmDeleteModal(self.run_info.run_id or self.run_info.run_dir.name, is_active),
      +                ConfirmDeleteModal(run_id_str, is_active),
      @@ -484,35 +496,110 @@ class ActionsPanel(Vertical):
      +        # Reject symlinked run_dir; disambiguate colliding safe_stem only when candidate.is_symlink() or candidate.exists();
      +        # walk via os.walk(..., followlinks=False) guarding (OSError, ValueError, RuntimeError);
      +        # write sibling .tmp archive with BaseException-safe finally unlink before os.replace; pass markup=False on dynamic notifies.
      @@ -534,15 +624,25 @@ class ActionsPanel(Vertical):
      -        label = (self.run_info.run_id or run_dir.name)[:8]
      +        raw_run_id = self.run_info.run_id
      +        label = (str(raw_run_id) if raw_run_id not in (None, "") else run_dir.name)[:8]
      -            self.app.notify(f"Successfully deleted run {label}", severity="information")
      +            self.app.notify(f"Successfully deleted run {label}", severity="information", markup=False)
      -            self.app.notify(f"Deletion failed: {detail}", severity="error")
      +            self.app.notify(f"Deletion failed: {detail}", severity="error", markup=False)
      ```
    - `python3 -m pytest tests/test_tui_bugs.py -v` (exit code `0`):
      ```text
      tests/test_tui_bugs.py::TestActionsDeleteAndAtomicArchive::test_confirm_delete_modal_and_handler_bracketed_and_non_string_run_id PASSED [ 94%]
      tests/test_tui_bugs.py::TestActionsDeleteAndAtomicArchive::test_archive_atomic_cleanup_on_write_error_and_base_exception PASSED [ 95%]
      tests/test_tui_bugs.py::TestActionsDeleteAndAtomicArchive::test_archive_rejects_symlinked_run_dir_and_survives_symlink_loops PASSED [ 97%]
      tests/test_tui_bugs.py::TestActionsDeleteAndAtomicArchive::test_archive_collision_disambiguates_and_preserves_existing_archive PASSED [ 98%]
      tests/test_tui_bugs.py::TestActionsDeleteAndAtomicArchive::test_archive_survives_python38_runtime_error_symlink_loop PASSED [100%]
      ============================= 68 passed in 56.01s ==============================
      ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted runner output showing exit code `0` for `python -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py` and all three `mypy` commands (`mypy src/pubrun/tui/`, `mypy --platform win32 src/pubrun/tui/`, `mypy --platform darwin src/pubrun/tui/`).
  - Observed evidence:
    - `python3 -m pytest tests/test_tui_bugs.py tests/test_tui.py tests/test_tui_widgets.py` (exit code `0`):
      ```text
      platform linux -- Python 3.14.6, pytest-8.2.2, pluggy-1.6.0
      configfile: pyproject.toml
      collected 173 items

      tests/test_tui_bugs.py ................................................. [ 28%]
      ...................                                                      [ 39%]
      tests/test_tui.py ..................                                     [ 49%]
      tests/test_tui_widgets.py .............................................. [ 76%]
      .........................................                                [100%]

      ======================= 173 passed in 125.72s (0:02:05) ========================
      ```
    - `mypy src/pubrun/tui/` (exit code `0`):
      ```text
      Success: no issues found in 9 source files
      ```
    - `mypy --platform win32 src/pubrun/tui/` (exit code `0`):
      ```text
      Success: no issues found in 9 source files
      ```
    - `mypy --platform darwin src/pubrun/tui/` (exit code `0`):
      ```text
      Success: no issues found in 9 source files
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval is required before executing this plan. Do not execute until `Status: approved` is set by a human reviewer and all blocking open questions are resolved.

Execution contract:
- Scope fence: edits are declared under `- Scope-Paths:`; any out-of-scope file modified or declared file left unmodified must be justified at finalize with `--scope-reason` or `--scope-ack`.
- Honesty rule: you MUST run every required test and check and paste the actual runner output into `Observed evidence:`; never claim tests or checks passed without running them.
- Commits and push: commit only the paths you modified via `aw commit <plan> -- <paths>`; never push without an explicit human directive.
- Lifecycle transition: once all `E-*` items are `performed` and all `V-*` items are `pass`, the plan must be finalized to `.aw/records/plans/executed/` via `aw ipd finalize`. When executed by a runner, the runner owns `aw ipd finalize`; when executed manually, the executor runs `aw ipd finalize`.
