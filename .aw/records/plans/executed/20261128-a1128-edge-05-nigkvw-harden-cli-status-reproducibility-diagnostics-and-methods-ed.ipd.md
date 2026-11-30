# IPD: Harden CLI status reproducibility diagnostics and methods edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/report/reproducibility.py, src/pubrun/status.py, src/pubrun/report/diagnostics.py, src/pubrun/report/methods.py, src/pubrun/report/utils.py, src/pubrun/__main__.py, docs/cli.md, docs/functional_spec.md, tests/test_status_bugs.py, tests/test_report_checks_bugs.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 5
- Highest E allocated: 05
- Author: Antigravity
- Id: nigkvw

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: nigkvw verified (set a1128-edge, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering CLI, status, reproducibility assessment, diagnostics, and methods edge cases.

## Goal

Harden eleven verified edge-case defects across the command-line interface (CLI), run status, reproducibility assessment, diagnostics, parent-metadata hydration, and methods utilities (`EC-30` through `EC-32`, `EC-34`, `EC-35`, and `EC-37` through `EC-42`):

1. Prevent fail-open reproducibility assessment on malformed `config.notices` or unexpected exceptions, and stop non-ASCII or huge-digit Python version strings from aborting runtime preflight (`EC-30`, `EC-34`).
2. Handle invalid UTF-8 bytes, non-string `RunInfo` fields, non-ASCII or huge-digit selectors and task IDs, negative `display_limit`, `bool` timestamps, non-finite elapsed durations, and Coordinated Universal Time (UTC) epoch `0.0` cleanly in `src/pubrun/status.py` (`EC-31`, `EC-32`, `EC-34`, `EC-40`, `EC-41`).
3. Guard diagnostics, hydration, and methods helpers against invalid UTF-8 manifests, named-pipe (FIFO) hangs via `stat.S_ISREG`, extreme-float arithmetic overflow, unbounded chart widths, negative `bytes_to_gb` values, swallowed `BrokenPipeError` during log streaming, and JavaScript Object Notation Lines (JSONL) `schema_version` spoofing (`EC-31`, `EC-37`, `EC-38`, `EC-41`, `EC-42`).
4. Resolve already-scanned `r.run_dir` paths directly in `pubrun show`, apply `--limit` before crashed-run auto-closeout in single-root `pubrun status`, handle broken pipes cleanly across all CLI text and JavaScript Object Notation (JSON) commands, reject `-n`/`--limit` without `--all` in `pubrun methods` (with matching documentation updates), validate `rerun_command` as a string before printing, align lock-only `inspect --json` finding keys with the reproducibility taxonomy, clamp negative lock-only elapsed times to `0.0`, and prevent `state_dir`/`schema_version` spoofing in `pubrun roots --jsonl` (`EC-35`, `EC-37`, `EC-38`, `EC-39`, `EC-41`, `EC-42`).

Sibling plan `jgjmr4` (Set `a1128-bugs`, Order 6) owns the two duplicate defects (`EC-33` / `BUG-40` for `methods.generate_report` `"unavailable"` slicing, and `EC-36` / `BUG-37` for misaligned process-tree resource samples in `diagnostics.py`), which are deferred to `jgjmr4` below.

```mermaid
flowchart TD
    ASSESS[assess_manifest_reproducibility] --> PARSE{config.notices is a list?}
    PARSE -->|No| EVAL[Skip config.notices and evaluate all 7 categories]
    PARSE -->|Yes| COERCE[Skip non-dict items; coerce non-string or blank code to config_notice and message to default]
    COERCE --> EVAL
    EVAL --> EXC{Unexpected assessment exception?}
    EXC -->|Yes| FAILCLOSED[Emit material WARN finding manifest_assessment_failed; capture_completeness status gaps]
    EXC -->|No| RETURN[Return structured assessment]
    FAILCLOSED --> RETURN
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Reproducibility and status boundary hardening

- [x] E-01 Harden `src/pubrun/report/reproducibility.py` against malformed `config.notices`, fail-open fallback assessment, and non-ASCII or huge-digit Python version strings, with regression tests in `tests/test_report_checks_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. In `src/pubrun/report/reproducibility.py::_assess_capture_completeness`, check `notices = cfg.get("notices")` and iterate only when `isinstance(notices, list)`. For each dict entry, coerce non-string or blank `notice.get("code")` to `"config_notice"` and non-string or blank `notice.get("message")` to `"a config setting was ignored or deprecated."`.
    2. In `src/pubrun/report/reproducibility.py::_finding_action_priority`, coerce non-string `code` to `""` before calling `startswith`, `endswith`, or returning the sort tuple so mixed or non-string codes never raise `AttributeError` or `TypeError`.
    3. In `src/pubrun/report/reproducibility.py::assess_manifest_reproducibility`, inside the `except Exception as exc:` fallback, emit a material `WARN` finding via `_make_finding` (`code="manifest_assessment_failed"`, `category="capture_completeness"`, `evidence_status="unavailable"`, `impact="material"`, `comparison=None`, `details={"error_type": type(exc).__name__}`) and update the `capture_completeness` entry in `fallback_categories` to `status="gaps"`, `finding_codes=["manifest_assessment_failed"]`, and `warn_count=1`, so `should_fail_strict` returns `True` for all three `fail_on` modes (`"warn"`, `"mismatch"`, `"unknown"`).
    4. In `src/pubrun/report/reproducibility.py::_PY_VERSION_RE` and `src/pubrun/report/reproducibility.py::_preflight_runtime`, compile `_PY_VERSION_RE` with `re.ASCII` and wrap `int(ver_match.group(...))` in `try/except ValueError`, falling through to the existing unparseable-version check (`comparison="unknown"`, `evidence_status="unavailable"`, `severity=INFO`) on overflow or digit-limit `ValueError`.
    5. Preserve any sibling edits from `jgjmr4`, `scycky`, `h3m06z`, or `1vjfcg` in `src/pubrun/report/reproducibility.py`. Add behavior tests in `tests/test_report_checks_bugs.py` covering non-list `config.notices` (for example `123`), non-string `notice["code"]`/`notice["message"]` preserving other findings, exception fallback emitting `manifest_assessment_failed` with `should_fail_strict` returning `True` across `"warn"`/`"mismatch"`/`"unknown"`, and `"².³"` plus a 4301-digit version string in `_preflight_runtime`.
  - Execution state: performed

- [x] E-02 Harden UTF-8 decoding, `RunInfo` field types, selector and task-ID digit parsing, `display_limit`, timestamp and elapsed formatting, and UTC epoch `0.0` handling in `src/pubrun/status.py`, with regression tests in `tests/test_status_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. Expand exception handlers in `src/pubrun/status.py::RunInfo.load_manifest`, `RunInfo._load_from_manifest`, `RunInfo._load_from_lock`, `can_safely_auto_close_crashed_run`, `close_out_crashed_run`, and `_inspect_run_lock` to catch `(OSError, json.JSONDecodeError, UnicodeDecodeError)` so invalid UTF-8 bytes degrade cleanly without raising.
    2. Add private coercion helpers (`_as_nonempty_str` and `_unwrap_hostname` accepting plain `str` or dict with `representation in (None, "plain")` and non-empty string `value`) and apply them in `RunInfo._load_from_manifest`, `RunInfo._load_from_lock`, and `RunInfo._enrich_from_manifest` for `run_id`, `git_commit`, `hostname`, `cwd`, and `outcome` (defaulting non-string `outcome` to `"unknown"`). Preserve existing `test_legacy_dict_hostname_unwrapped_on_load` and `test_legacy_unavailable_dict_hostname_becomes_none` behavior.
    3. In `src/pubrun/status.py::find_run` (both the fast-path `if not ...` guard and the recency-index check) and `src/pubrun/status.py::sort_job_tasks`, require `sel.isascii() and sel.isdigit()` (or `tid_raw.isascii() and tid_raw.isdigit()`) and wrap `int(...)` in `try/except ValueError` so superscripts like `"²"` and 4301-digit strings fall through to string lookup or non-numeric sort order.
    4. Call `_validate_limit(display_limit)` at the start of `src/pubrun/status.py::render_short_list` (before `if not runs:`) so negative or non-integer `display_limit` always raises `ValueError`.
    5. In `src/pubrun/status.py::_format_timestamp`, reject `isinstance(epoch, bool)` (and non-finite floats) by returning `"-"`. In `src/pubrun/status.py::_format_elapsed`, reject `isinstance(seconds, bool)` and non-finite floats (`not math.isfinite(seconds)`) by returning `"unknown"`.
    6. Replace truthiness checks on `started_at_utc` / `earliest` / `latest` with explicit `is not None` checks in `src/pubrun/status.py::_render_summary` and both age calculations in `src/pubrun/status.py::clean_runs` (table rendering and confirmation summary) so UTC epoch `0.0` is preserved.
    7. Preserve any sibling edits in `src/pubrun/status.py`. Add behavior tests in `tests/test_status_bugs.py` covering invalid UTF-8 manifest and lock files across `RunInfo`, `scan_runs`, `can_safely_auto_close_crashed_run`, `close_out_crashed_run`, and `_inspect_run_lock`; non-string `run_id`/`git_commit`/`hostname`/`cwd` across `filter_runs`, `find_run`, `render_short_list`, `render_verbose_list`, `ArrayGroup`, and `clean_runs`; `"²"` and 4301-digit selectors/task IDs; `render_short_list(..., display_limit=-1)`; `_format_timestamp(True)` and `_format_elapsed(float("inf"))`; and epoch `0.0` in `_render_summary` and `clean_runs`.
  - Execution state: performed

### Task group 2: Diagnostics, hydration, methods, and CLI boundaries

- [x] E-03 Harden diagnostics, parent-metadata hydration, and `bytes_to_gb` edge cases in `src/pubrun/report/diagnostics.py`, `src/pubrun/report/utils.py`, and `src/pubrun/report/methods.py`, with regression tests in `tests/test_report_checks_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. Import `stat` in `src/pubrun/report/utils.py` and `src/pubrun/report/diagnostics.py`. In `src/pubrun/report/utils.py::hydrate_manifest_with_report`, verify `stat.S_ISREG(meta_path.stat().st_mode)` after existence check and before `open()`, returning `HydrationReport(..., status="failed")` with a clear warning on non-regular files (preventing FIFO hangs); also set `age_seconds = raw_age if math.isfinite(raw_age) else None` when subtracting `child_started_at_utc - parent_started_at_utc`.
    2. In `src/pubrun/report/diagnostics.py`, expand manifest and lock readers (`print_report`, `print_resources_report`, `_load_and_hydrate_manifest_with_report`, `_read_lock_run_id`, `build_resources_payload`) to catch `UnicodeDecodeError` and `OSError` (converting manifest read errors to `DiagnosticsError(..., exit_code=1)` and lock errors to `None`), and verify `stat.S_ISREG` before opening `manifest_path`, `stdout.log`/`stderr.log` (in `print_report`, `_read_capped_log_lines`, `iter_show_section_jsonl`, raising `DiagnosticsError(..., exit_code=1)` on non-regular files), and `events.jsonl` (in `read_resource_series` and `_scan_events_summary`, treating non-regular files as unreadable/empty).
    3. In `src/pubrun/report/diagnostics.py::print_report`, re-raise broken-pipe `OSError` (checked via `pubrun.report.json_output._is_broken_pipe_error`) before the `except Exception` blocks around `shutil.copyfileobj` for `stdout.log` and `stderr.log`.
    4. In `src/pubrun/report/diagnostics.py`, define `_MAX_CHART_WIDTH = 1000` and `_MAX_CHART_HEIGHT = 200`; cap `width` and `height` in `draw_ascii_chart` (`min(_MAX_CHART_WIDTH, max(1, int(width)))`, `min(_MAX_CHART_HEIGHT, max(2, int(height)))`) and cap `chart_width` in `print_resources_report` (`min(_MAX_CHART_WIDTH, max(20, width))`). Guard extreme-float overflow in `draw_ascii_chart` (non-finite `t_end - t_start`, `t - t_start`, bin averages via scaled summation or finite fallback, `r / (height - 1)` ordering, and non-finite `duration` passed to `_format_elapsed`) and in `_sparkline` (non-finite `hi - lo` via halved scaling).
    5. In both `src/pubrun/report/methods.py::bytes_to_gb` and `src/pubrun/report/diagnostics.py::bytes_to_gb`, return `0.0` when `bytes_val <= 0` (rejecting negative byte counts without raising).
    6. In `src/pubrun/report/diagnostics.py::iter_show_section_jsonl`, exclude `"schema_version"` and `"pubrun_version"` from unpacked `**entry` dicts in `_stream_packages` so untrusted manifest package records cannot spoof the CLI JSONL envelope `schema_version`.
    7. Do not touch `read_resource_series`/`build_resources_payload` tree-series alignment (`EC-36` / `BUG-37`) or `methods.py::generate_report` `"unavailable"` slicing (`EC-33` / `BUG-40`), which belong to sibling plan `jgjmr4`; preserve any sibling edits in `diagnostics.py`, `utils.py`, and `methods.py`. Add behavior tests in `tests/test_report_checks_bugs.py` covering invalid UTF-8 manifests, POSIX FIFO (`os.mkfifo`, skipped on Windows) rejection in `hydrate_manifest_with_report`, `print_report`, `_read_capped_log_lines`, and `iter_show_section_jsonl`, extreme-float `1e308`/`-1e308` inputs to `draw_ascii_chart`, `_sparkline`, and `hydrate_manifest_with_report`, `width=10_000_000` capping, negative `bytes_to_gb` in both modules, and non-spoofable `schema_version` in `iter_show_section_jsonl` + `emit_jsonl`.
  - Execution state: performed

- [x] E-04 Harden CLI path resolution, `--limit` auto-closeout ordering, broken-pipe handling, `methods -n` validation, `rerun` string validation, lock-only `inspect`/`show` boundaries, and `roots` JSONL precedence in `src/pubrun/__main__.py`, synchronize `docs/cli.md` and `docs/functional_spec.md`, and add regression tests in `tests/test_report_checks_bugs.py`.
  - Depends on: E-03
  - Expected outcome:
    1. Import `stat` in `src/pubrun/__main__.py`. Add `_resolve_manifest_from_run_dir(run_dir_path: Path) -> str` (checking `manifest.json` then `.pubrun.lock`, never calling `find_run`), use it in `_run_report_multi`, and pass `resolved_run_dir=r.run_dir` into `_run_report` from `main` (keeping `_run_report`'s existing positional signature backward-compatible) so `pubrun show --dir .` never triggers false `AmbiguousRunSelectorError` or O(N^2) scans.
    2. In single-root `src/pubrun/__main__.py::_run_status`, move crashed-run auto-closeout after `--limit` slicing in all three output branches (`job_id is not None` using `ordered_tasks`, `eff_group_mode != "never"` using the runs inside `grouped_items[:limit]`, and ungrouped using `runs`), so `--limit 0` mutates zero run directories and runs beyond `limit` are untouched. Wrap auto-closeout in single-run `_run_status`, single-root `_run_status`, and `_run_status_cross_root` with `try/except (OSError, UnicodeDecodeError, ValueError): pass`.
    3. Re-raise broken-pipe `OSError` (checked via `pubrun.report.json_output._is_broken_pipe_error`) before every broad `except Exception` around stdout writes (`_run_methods`, `_run_rerun`, `_run_diff`, `_run_resources`, `_run_report`, `_run_report_multi`), and wrap command dispatch in `main()` so broken-pipe `OSError` calls `_neutralize_broken_stdout(sys.stdout)` and exits cleanly with status `0` and no error text on stderr.
    4. In `src/pubrun/__main__.py::_run_methods`, reject `limit is not None and not aggregate` before touching disk with `_print_error(f"-n/--limit requires --all (for example: pubrun methods --all -n {limit}).")` and `sys.exit(2)`, matching `_run_bundle`. Update `docs/cli.md#Standard run filters` (change `methods` to `methods` (with `--all`)), ``docs/cli.md#`methods`: Academic Methodology Writer`` (note `-n`/`--limit` requires `--all`), and ``docs/functional_spec.md#11.7 Academic Methodology Exporter (`methods`)`` (note `-n`/`--limit` requires `--all`), introducing zero em or en dashes in edited user-facing prose.
    5. In `src/pubrun/__main__.py::_run_rerun`, move `if not isinstance(rerun_cmd, str) or not rerun_cmd:` before `if not preflight:` so non-string `rerun_command` values exit `1` cleanly instead of printing Python `repr`.
    6. In `src/pubrun/__main__.py::_run_inspect` (lock-only branch), align the `run_not_finalized` finding with `reproducibility._make_finding` and `EVIDENCE_STATUSES`: set `"evidence_status": "unavailable"`, `"category": "capture_completeness"`, `"comparison": None`, and `"details": {"run_dir": crashed_run_dir.name}`.
    7. In `src/pubrun/__main__.py::_run_report` (lock-only branch), check `if run_info.started_at_utc is not None:`, clamp `elapsed = max(0.0, time.time() - run_info.started_at_utc)`, and guard `stat.S_ISREG` before opening `stdout.log`/`stderr.log` in both lock-only `section == "logs"` streaming and lock-only log tailing.
    8. In `src/pubrun/__main__.py::_run_roots` (`--jsonl`), strip `"schema_version"` and `"pubrun_version"` from `entry` and place `"state_dir": str(reg_dir)` after `**entry`.
    9. Preserve any sibling edits in `src/pubrun/__main__.py`, `docs/cli.md`, and `docs/functional_spec.md`. Add behavior tests in `tests/test_report_checks_bugs.py` covering `show --dir .` with prefix-overlapping directory names (`pubrun-a-1`, `pubrun-a-10`), `status --limit 0` and `--limit 1` non-mutation of unshown crashed runs, `BrokenPipeError` clean exit `0` with silent stderr on text commands (`methods`, `show`, `status`), `methods -n 5` exiting `2`, non-string `rerun_command` exiting `1`, lock-only `inspect --json` finding keys and `evidence_status == "unavailable"`, lock-only `_run_report` future `started_at_utc` clamping to `0d 00:00:00` and epoch `0.0`, and `roots --jsonl` preserving `"state_dir"` and `"schema_version": "1.0"`.
  - Execution state: performed

### Task group 3: Combined regression and cross-platform type validation

- [x] E-05 Run targeted `pytest` suites and cross-platform `mypy` checks across all modified modules.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: All targeted regression suites (`tests/test_status_bugs.py`, `tests/test_status.py`, `tests/test_report_checks_bugs.py`, `tests/test_reproducibility_assessment.py`, `tests/test_reports.py`, `tests/test_json_cli_output.py`, `tests/test_structured_read_builders.py`, `tests/test_cli_negative_paths.py`, `tests/test_diag_diff_cli.py`, `tests/test_methods_multi.py`) and all three Continuous Integration (CI) `mypy` platform forms (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) pass with exit code `0`, and `docs/cli.md` / `docs/functional_spec.md` diffs introduce zero em or en dashes.
  - Execution state: performed

## Project conventions discovered (Step 0)

- Wave 2 JSON/JSONL read commands route through `src/pubrun/report/json_output.py` (`emit_json`, `emit_jsonl`, `_is_broken_pipe_error`, `_neutralize_broken_stdout`). `build_json_envelope` preserves a non-empty string `payload["schema_version"]`, which is why untrusted `**entry` unpacking must exclude `"schema_version"`.
- `src/pubrun/report/reproducibility.py::EVIDENCE_STATUSES` is `("observed", "inferred", "asserted", "inherited", "unavailable", "not_checked")`; `"missing"` is out of taxonomy, and `_make_finding` always emits all nine keys (`severity`, `code`, `message`, `suggestion`, `category`, `evidence_status`, `impact`, `comparison`, `details`).
- `src/pubrun/__main__.py::_run_bundle` rejects `-n/--limit` without `--all` with exit code `2` before touching disk.
- `tests/test_status_bugs.py` pins legacy dict `host.hostname` unwrapping (`representation == "plain"` -> string, `representation == "unavailable"` -> `None`).
- `tests/test_structured_read_builders.py::TestBuildResourcesPayload::test_misaligned_tree_series_excluded_from_samples` currently pins the old misaligned-tree exclusion behavior and is owned by sibling plan `jgjmr4` E-02 (`BUG-37`).
- CI `.github/workflows/ci.yml` `typecheck` runs `mypy`, `mypy --platform win32`, and `mypy --platform darwin`; `AGENTS.md` Matrix-validation discipline requires noting that full 3-OS x Python 3.8-3.14 verification happens on CI.
- Tests exercise real functions and CLI invocations and assert observable outputs and exit codes; no code-pinning tests.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-30 | High | Low (functionality) | QA / Security Engineer | `src/pubrun/report/reproducibility.py` (`_assess_capture_completeness`, `_finding_action_priority`, `assess_manifest_reproducibility`): non-list `config.notices` or non-string `notice["code"]`/`notice["message"]` triggers the broad `except Exception` fallback, discarding all findings and making `should_fail_strict` / `--strict` / `--fail-on` fail open (exit 0). |
| EC-31 | High | Low (functionality) | QA Engineer | `src/pubrun/status.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/__main__.py`: manifest and lock readers catch `(OSError, json.JSONDecodeError)` (or omit `OSError`) without `UnicodeDecodeError` (`ValueError`), crashing `status`, `clean`, `methods --all`, and `diagnostics` on invalid UTF-8 bytes. |
| EC-32 | High | Low (functionality) | QA Engineer | `src/pubrun/status.py` (`RunInfo._load_from_manifest`, `_load_from_lock`, `_enrich_from_manifest`): non-string `run_id`, `git_commit`, `hostname`, `cwd`, or `outcome` in corrupt manifests/locks poison `RunInfo` and crash `filter_runs`, `find_run`, table/verbose rendering, `clean_runs`, and `ArrayGroup`. |
| EC-33 | Medium | Low (usability) | QA Engineer | `src/pubrun/report/methods.py::generate_report`: slices `"unavailable"` (`len >= 8`) to `"unavaila"` on every non-Git Python run. Deferred to sibling plan `jgjmr4` (`BUG-40`). |
| EC-34 | Medium | Low (functionality) | QA Engineer | `src/pubrun/status.py` (`find_run`, `sort_job_tasks`) and `src/pubrun/report/reproducibility.py` (`_PY_VERSION_RE`, `_preflight_runtime`): `str.isdigit()` and `\d` accept Unicode superscripts (`"²"`) and >4300-digit strings, crashing `int()` with `ValueError`. |
| EC-35 | Medium | Low (functionality) | QA Engineer | `src/pubrun/__main__.py` (`_run_report_multi`, `main`): re-routes already-resolved `str(r.run_dir)` through fuzzy `find_run`, causing false `AmbiguousRunSelectorError` under `--dir .` and O(N^2) lookups. |
| EC-36 | Medium | Low (functionality) | QA Engineer | `src/pubrun/report/diagnostics.py` (`read_resource_series`, `build_resources_payload`, `print_resources_report`): one missing `tree_rss_bytes`/`tree_cpu_percent` sample in `events.jsonl` misaligns lengths and silently drops process-tree samples. Deferred to sibling plan `jgjmr4` (`BUG-37`). |
| EC-37 | Medium | Low (functionality) | QA Engineer | `src/pubrun/__main__.py` (`_run_status`, `_run_methods`, `_run_rerun`, `_run_diff`, `_run_resources`, `_run_report`, `_run_report_multi`, `main`) and `src/pubrun/report/diagnostics.py::print_report`: single-root `_run_status` auto-closes crashed runs before `--limit` (mutating disk on `--limit 0`); broad `except Exception` handlers swallow `BrokenPipeError` into exit 1 error noise; `methods -n` silently ignores `--limit` without `--all`. |
| EC-38 | Medium | Low (security) | Security / QA Engineer | `src/pubrun/report/utils.py::hydrate_manifest_with_report`, `src/pubrun/report/diagnostics.py` (`print_report`, `_read_capped_log_lines`, `iter_show_section_jsonl`, `read_resource_series`, `_scan_events_summary`, manifest readers), and `src/pubrun/__main__.py::_run_report`: missing `stat.S_ISREG` checks before opening `meta_ref`, manifests, `events.jsonl`, and log files allow FIFO hangs. |
| EC-39 | Low-Medium | Low (functionality) | QA Engineer | `src/pubrun/__main__.py` (`_run_rerun`, `_run_inspect`): non-preflight `rerun` prints Python `repr` on non-string `rerun_command`; lock-only `inspect --json` emits out-of-taxonomy `evidence_status: "missing"` without `category`/`comparison`/`details`. |
| EC-40 | Low | Low (functionality) | QA Engineer | `src/pubrun/status.py::render_short_list`: negative `display_limit=-1` slices `items[:-1]` instead of raising `ValueError`. |
| EC-41 | Low | Low (functionality) | QA Engineer | Numeric, timestamp, and width boundaries: `status.py::_format_timestamp` accepts `bool`; `status.py::_format_elapsed` crashes on `inf`/`nan`; lock-only `__main__.py::_run_report` formats negative clock-skew elapsed as `"-1d 23:59:55"` and drops epoch `0.0`; `diagnostics.py::draw_ascii_chart`/`_sparkline` and `utils.py::hydrate_manifest_with_report` overflow on `1e308 - (-1e308)`; unbounded `--width` causes Out of Memory (OOM); truthiness drops epoch `0.0` in `_render_summary` and both `clean_runs` sites; `methods.py::bytes_to_gb` and `diagnostics.py::bytes_to_gb` return negative values on negative inputs. |
| EC-42 | Low | Low (security) | Security / QA Engineer | `src/pubrun/report/diagnostics.py::iter_show_section_jsonl` and `src/pubrun/__main__.py::_run_roots`: untrusted `**entry` unpacking can spoof CLI JSONL envelope `schema_version` or `state_dir`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/report/reproducibility.py` & `tests/test_report_checks_bugs.py` (E-01):** Validate `isinstance(notices, list)` and coerce non-string/blank `notice["code"]` and `notice["message"]` in `_assess_capture_completeness`; guard `isinstance(code, str)` in `_finding_action_priority`; emit a material `WARN` finding (`code="manifest_assessment_failed"`) and mark `capture_completeness` as `"gaps"` (`warn_count=1`) in `assess_manifest_reproducibility`'s exception fallback; add `re.ASCII` to `_PY_VERSION_RE` and `try/except ValueError` around `int()` in `_preflight_runtime` falling back to the unparseable-version check.
2. **`src/pubrun/status.py` & `tests/test_status_bugs.py` (E-02):** Expand manifest/lock exception handlers to catch `(OSError, json.JSONDecodeError, UnicodeDecodeError)`. Coerce `RunInfo` string fields (`run_id`, `git_commit`, `hostname`, `cwd`, `outcome`) via `_as_nonempty_str` and `_unwrap_hostname`. Require `isascii() and isdigit()` with `try/except ValueError` in `find_run` (both branches) and `sort_job_tasks`. Call `_validate_limit(display_limit)` at the top of `render_short_list`. Reject `bool` and non-finite inputs in `_format_timestamp` and `_format_elapsed`. Check `is not None` for epoch `0.0` in `_render_summary` and both `clean_runs` age sites.
3. **`src/pubrun/report/diagnostics.py`, `src/pubrun/report/utils.py`, `src/pubrun/report/methods.py`, & `tests/test_report_checks_bugs.py` (E-03):** Add `UnicodeDecodeError`/`OSError` catches and `stat.S_ISREG` guards before opening `meta_ref`, manifests, `events.jsonl`, and log files. Re-raise broken-pipe `OSError` in `diagnostics.py::print_report` log streaming. Guard extreme-float arithmetic in `draw_ascii_chart`, `_sparkline`, and `hydrate_manifest_with_report`, cap chart width at `1000` and height at `200`, return `0.0` for `bytes_val <= 0` in both `methods.py::bytes_to_gb` and `diagnostics.py::bytes_to_gb`, and strip `"schema_version"`/`"pubrun_version"` from unpacked `**entry` in `iter_show_section_jsonl`.
4. **`src/pubrun/__main__.py`, `docs/cli.md`, `docs/functional_spec.md`, & `tests/test_report_checks_bugs.py` (E-04):** Resolve manifest paths directly from `r.run_dir` in `_run_report_multi` and `main`. Move single-root `_run_status` crashed-run auto-closeout after `limit` slicing across all three branches (zero mutations on `--limit 0`) and guard `(OSError, UnicodeDecodeError, ValueError)`. Re-raise broken-pipe `OSError` past broad `except Exception` handlers and handle it once in `main()` via `_is_broken_pipe_error` + `_neutralize_broken_stdout`. Reject `-n/--limit` without `--all` in `_run_methods` (exit `2`) and sync `docs/cli.md` and `docs/functional_spec.md`. Validate `isinstance(rerun_cmd, str) and rerun_cmd` ahead of `if not preflight:` in `_run_rerun`. Align lock-only `inspect --json` finding with `evidence_status="unavailable"` and `category`/`comparison`/`details`. Guard `S_ISREG`, clamp negative elapsed time to `0.0`, and check `started_at_utc is not None` in lock-only `_run_report`. Strip `"schema_version"`/`"pubrun_version"` and place `"state_dir": str(reg_dir)` after `**entry` in `_run_roots`.
5. **Combined validation (E-05):** Run all ten targeted `pytest` suites and all three CI `mypy` platform checks.

## Deferred / out of scope (with reason)

- **`EC-33` (`src/pubrun/report/methods.py::generate_report` slicing `"unavailable"` to `"unavaila"`):** Duplicates `BUG-40` in sibling plan `jgjmr4` (E-04), which already owns the fix and regression tests.
  - Carrier: jgjmr4
- **`EC-36` (`src/pubrun/report/diagnostics.py` per-sample `tree_rss_bytes`/`tree_cpu_percent` alignment):** Duplicates `BUG-37` in sibling plan `jgjmr4` (E-02), which owns `read_resource_series`, `build_resources_payload`, and updating `tests/test_structured_read_builders.py::TestBuildResourcesPayload::test_misaligned_tree_series_excluded_from_samples`.
  - Carrier: jgjmr4
- **`CHANGELOG.md`:** Not edited in this child plan.
  - Carrier-Declined: release notes and changelog entries are drafted from executed plans at release time by `/release-notes`.

## Scope check

- Over-scope: none (`EC-33` and `EC-36` removed to avoid duplicating sibling plan `jgjmr4`).
- Under-scope: none for this subsystem (includes documentation synchronization for `methods -n/--limit` and cross-platform `mypy` checks).

## Required tests / validation

1. Targeted `pytest` suites:
   `python -m pytest tests/test_status_bugs.py tests/test_status.py tests/test_report_checks_bugs.py tests/test_reproducibility_assessment.py tests/test_reports.py tests/test_json_cli_output.py tests/test_structured_read_builders.py tests/test_cli_negative_paths.py tests/test_diag_diff_cli.py tests/test_methods_multi.py -v`
2. Cross-platform `mypy` checks (matching `.github/workflows/ci.yml`):
   - `mypy`
   - `mypy --platform win32`
   - `mypy --platform darwin`
3. User-facing documentation dash check: confirm `git diff docs/cli.md docs/functional_spec.md` introduces zero em dashes (`U+2014`) or en dashes (`U+2013`).
4. Skip reporting and CI matrix note: POSIX FIFO (`os.mkfifo`) tests are skipped on Windows and must be reported as skipped when executing on Windows. Full 3-OS x Python 3.8-3.14 confirmation comes from the CI `test` matrix (per `AGENTS.md` Matrix-validation discipline) and whole-Set verification in sibling plan `386ej4`.

## Spec / documentation sync

Required and owned by E-04. Rejecting `-n`/`--limit` without `--all` in `pubrun methods` (exit `2`, matching `pubrun bundle`) requires targeted additive updates to:
- `docs/cli.md#Standard run filters` (update `methods` to `methods` (with `--all`)).
- ``docs/cli.md#`methods`: Academic Methodology Writer`` (note that `-n`/`--limit` requires `--all`).
- ``docs/functional_spec.md#11.7 Academic Methodology Exporter (`methods`)`` (note that `-n`/`--limit` requires `--all`).

All other changes restore or enforce existing documented fail-closed and schema contracts in `docs/cli.md`, `docs/functional_spec.md`, and `docs/architecture.md`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/report/reproducibility.py` and pasted `python -m pytest tests/test_report_checks_bugs.py tests/test_reproducibility_assessment.py -v` output listing passing tests for (1) non-list `config.notices`, (2) non-string/blank `notice["code"]` and `notice["message"]` preserving other findings, (3) `assess_manifest_reproducibility` exception fallback emitting `manifest_assessment_failed` with `capture_completeness` status `"gaps"` and `should_fail_strict` returning `True` for `"warn"`, `"mismatch"`, and `"unknown"`, and (4) `_preflight_runtime` handling `"².³"` and a 4301-digit version string as `comparison="unknown"`.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/report/reproducibility.py b/src/pubrun/report/reproducibility.py
    index 4440119..b15394c 100644
    --- a/src/pubrun/report/reproducibility.py
    +++ b/src/pubrun/report/reproducibility.py
    @@ -98,7 +98,7 @@ _GIT_ENV_STRIP_KEYS: Tuple[str, ...] = (
         "GIT_COMMON_DIR",
         "GIT_INDEX_FILE",
     )
    -_PY_VERSION_RE = re.compile(r"^\s*(\d+)\.(\d+)(?:\.(\d+))?")
    +_PY_VERSION_RE = re.compile(r"^\s*(\d+)\.(\d+)(?:\.(\d+))?", re.ASCII)

     NON_GUARANTEE_DISCLAIMER: str = (
         "Recorded provenance and an absence of findings support reproduction analysis, "
    @@ -1417,20 +1417,34 @@ def _assess_capture_completeness(
         # 2. Recorded config notices (preserves checks.py).
         cfg = manifest.get("config")
         if isinstance(cfg, dict):
    -        for notice in cfg.get("notices", []) or []:
    -            if not isinstance(notice, dict):
    -                continue
    -            findings.append(
    -                _make_finding(
    -                    WARN,
    -                    notice.get("code", "config_notice"),
    -                    notice.get("message", "a config setting was ignored or deprecated."),
    -                    "Update your pubrun configuration; see docs/configuration.md.",
    -                    category="capture_completeness",
    -                    evidence_status="observed",
    -                    impact="informational",
    +        notices = cfg.get("notices")
    +        if isinstance(notices, list):
    +            for notice in notices:
    +                if not isinstance(notice, dict):
    +                    continue
    +                raw_code = notice.get("code")
    +                notice_code = (
    +                    raw_code.strip()
    +                    if isinstance(raw_code, str) and raw_code.strip()
    +                    else "config_notice"
    +                )
    +                raw_msg = notice.get("message")
    +                notice_msg = (
    +                    raw_msg.strip()
    +                    if isinstance(raw_msg, str) and raw_msg.strip()
    +                    else "a config setting was ignored or deprecated."
    +                )
    +                findings.append(
    +                    _make_finding(
    +                        WARN,
    +                        notice_code,
    +                        notice_msg,
    +                        "Update your pubrun configuration; see docs/configuration.md.",
    +                        category="capture_completeness",
    +                        evidence_status="observed",
    +                        impact="informational",
    +                    )
                     )
    -            )

         # 3. Recorded network-filesystem signals (preserves checks.py).
         fs_data = manifest.get("filesystem")
    @@ -2172,7 +2186,8 @@ def _finding_action_priority(finding: Dict[str, Any]) -> Tuple[int, int, str]:
         ev = finding.get("evidence_status", "")
         impact = finding.get("impact", "informational")
         comparison = finding.get("comparison")
    -    code = finding.get("code", "")
    +    raw_code = finding.get("code", "")
    +    code = raw_code if isinstance(raw_code, str) else ""
         category = finding.get("category", "")

         try:
    @@ -2418,7 +2433,17 @@ def _preflight_runtime(
         else:
             raw_ver = python_dict.get("version")
             ver_match = _PY_VERSION_RE.match(raw_ver) if isinstance(raw_ver, str) else None
    -        if ver_match is None:
    +        parsed_ver: Optional[Tuple[int, int, Optional[int]]] = None
    +        if ver_match is not None:
    +            try:
    +                parsed_ver = (
    +                    int(ver_match.group(1)),
    +                    int(ver_match.group(2)),
    +                    int(ver_match.group(3)) if ver_match.group(3) is not None else None,
    +                )
    +            except ValueError:
    +                parsed_ver = None
    +        if parsed_ver is None:
                 checks.append(
                     _make_preflight_check(
                         "python_version",
    @@ -2432,9 +2457,7 @@ def _preflight_runtime(
                     )
                 )
             else:
    -            rec_major = int(ver_match.group(1))
    -            rec_minor = int(ver_match.group(2))
    -            rec_patch = int(ver_match.group(3)) if ver_match.group(3) is not None else None
    +            rec_major, rec_minor, rec_patch = parsed_ver
                 rec_ver_str = (
                     f"{rec_major}.{rec_minor}.{rec_patch}"
                     if rec_patch is not None
    @@ -4978,16 +5001,31 @@ def assess_manifest_reproducibility(
                     "checks": [],
                 },
             }
    -    except Exception:
    +    except Exception as exc:
    +        fallback_finding = _make_finding(
    +            WARN,
    +            "manifest_assessment_failed",
    +            f"Manifest reproducibility assessment failed unexpectedly ({type(exc).__name__}).",
    +            "Validate that manifest.json is a well-formed pubrun manifest object.",
    +            category="capture_completeness",
    +            evidence_status="unavailable",
    +            impact="material",
    +            comparison=None,
    +            details={"error_type": type(exc).__name__},
    +        )
             fallback_categories = [
                 {
                     "name": name,
                     "label": CATEGORY_LABELS[name],
    -                "status": "uncertain",
    +                "status": "gaps" if name == "capture_completeness" else "uncertain",
                     "evidence_status": "unavailable",
                     "summary": "Assessment could not evaluate this category.",
    -                "finding_codes": [],
    -                "warn_count": 0,
    +                "finding_codes": (
    +                    ["manifest_assessment_failed"]
    +                    if name == "capture_completeness"
    +                    else []
    +                ),
    +                "warn_count": 1 if name == "capture_completeness" else 0,
                     "info_count": 0,
                 }
                 for name in CATEGORY_ORDER
    @@ -5002,7 +5040,7 @@ def assess_manifest_reproducibility(
                 ],
                 "disclaimer": NON_GUARANTEE_DISCLAIMER,
                 "categories": fallback_categories,
    -            "findings": [],
    +            "findings": [fallback_finding],
                 "parent_metadata": hydration_dict,
                 "preflight": {
                     "requested": False,
    ```
    `python3 -m pytest tests/test_report_checks_bugs.py tests/test_reproducibility_assessment.py -v`:
    ```text
    tests/test_report_checks_bugs.py::TestReproducibilityEdgeCases::test_non_list_config_notices_preserves_other_findings PASSED
    tests/test_report_checks_bugs.py::TestReproducibilityEdgeCases::test_non_string_or_blank_notice_fields_coerced_and_prioritized PASSED
    tests/test_report_checks_bugs.py::TestReproducibilityEdgeCases::test_unexpected_exception_fallback_fails_closed_for_all_strict_modes PASSED
    tests/test_report_checks_bugs.py::TestReproducibilityEdgeCases::test_preflight_runtime_handles_unicode_and_huge_digit_python_version[unicode-superscript] PASSED
    tests/test_report_checks_bugs.py::TestReproducibilityEdgeCases::test_preflight_runtime_handles_unicode_and_huge_digit_python_version[4301-digits] PASSED
    95 passed in 1.05s
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/status.py` and pasted `python -m pytest tests/test_status_bugs.py tests/test_status.py -v` output listing passing tests for (1) invalid UTF-8 manifest and lock files across `RunInfo`, `scan_runs`, `can_safely_auto_close_crashed_run`, `close_out_crashed_run`, and `_inspect_run_lock`, (2) non-string `run_id`/`git_commit`/`hostname`/`cwd`/`outcome` across `filter_runs`, `find_run`, table/verbose rendering, `ArrayGroup`, and `clean_runs`, (3) `"²"` and 4301-digit selectors/task IDs in `find_run` and `sort_job_tasks`, (4) `render_short_list(..., display_limit=-1)` raising `ValueError`, (5) `_format_timestamp(True)` returning `"-"` and `_format_elapsed(float("inf"))` returning `"unknown"`, and (6) UTC epoch `0.0` preserved in `_render_summary` and both `clean_runs` age sites.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/status.py b/src/pubrun/status.py
    index c7ed0a5..46e8b09 100644
    --- a/src/pubrun/status.py
    +++ b/src/pubrun/status.py
    @@ -261,6 +261,24 @@ def _as_int(value: Any) -> Optional[int]:
         return None


    +def _as_nonempty_str(value: Any) -> Optional[str]:
    +    """Return ``value`` if it is a non-empty string, else None."""
    +    return value if isinstance(value, str) and value else None
    +
    +
    +def _unwrap_hostname(value: Any) -> Optional[str]:
    +    """Return a non-empty hostname string from a plain string or legacy dict wrapper."""
    +    if isinstance(value, str):
    +        return value if value else None
    +    if isinstance(value, dict):
    +        rep = value.get("representation")
    +        if rep in (None, "plain"):
    +            raw = value.get("value")
    +            if isinstance(raw, str) and raw:
    +                return raw
    +    return None
    +
    +
     def _as_signal_list(value: Any) -> List[Dict[str, Any]]:
         """Coerce a ``signals_received`` value to a list of dicts, dropping junk.

    @@ -514,7 +532,7 @@ class RunInfo:
                 with open(manifest_path, "r", encoding="utf-8") as f:
                     data = json.load(f)
                 return data if isinstance(data, dict) else None
    -        except (OSError, json.JSONDecodeError):
    +        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
                 return None

         def _populate_artifact_sizes(self) -> None:
    @@ -574,14 +592,12 @@ class RunInfo:

                 git = _section(data, "git")
                 if not self.git_commit:
    -                self.git_commit = git.get("commit")
    +                self.git_commit = _as_nonempty_str(git.get("commit"))

                 host = _section(data, "host")
    -            hostname_val = host.get("hostname")
    -            if isinstance(hostname_val, dict):
    -                self.hostname = hostname_val.get("value") or self.hostname
    -            elif isinstance(hostname_val, str):
    -                self.hostname = hostname_val or self.hostname
    +            unwrapped_host = _unwrap_hostname(host.get("hostname"))
    +            if unwrapped_host:
    +                self.hostname = unwrapped_host

                 run_sec = _section(data, "run")
                 if not self.group_id:
    @@ -744,7 +760,7 @@ class RunInfo:
                 if self._keep_manifest:
                     self.manifest = data
                 run_sec = _section(data, "run")
    -            self.run_id = run_sec.get("run_id")
    +            self.run_id = _as_nonempty_str(run_sec.get("run_id"))
                 raw_gid = run_sec.get("group_id")
                 if isinstance(raw_gid, str) and raw_gid.strip():
                     self.group_id = raw_gid.strip()
    @@ -752,7 +768,10 @@ class RunInfo:
                 if isinstance(raw_parent_id, str) and raw_parent_id.strip():
                     self.parent_run_id = raw_parent_id.strip()
                 self._apply_scheduler_from_manifest(data, only_if_missing=False)
    -            self.outcome = _section(data, "status").get("outcome", "unknown")
    +            raw_outcome = _section(data, "status").get("outcome", "unknown")
    +            self.outcome = (
    +                raw_outcome if isinstance(raw_outcome, str) and raw_outcome else "unknown"
    +            )

                 timing = _section(data, "timing")
                 self.started_at_utc = _as_float(timing.get("started_at_utc"))
    @@ -779,7 +798,7 @@ class RunInfo:

                 # Git
                 git = _section(data, "git")
    -            self.git_commit = git.get("commit")
    +            self.git_commit = _as_nonempty_str(git.get("commit"))

                 # Invocation
                 invocation = _section(data, "invocation")
    @@ -843,10 +862,7 @@ class RunInfo:
                 # host.hostname is ``string | null`` per the schema; older crash
                 # closeouts wrote a ``{"representation": ..., "value": ...}`` dict.
                 host = _section(data, "host")
    -            hostname_val = host.get("hostname")
    -            if isinstance(hostname_val, dict):
    -                hostname_val = hostname_val.get("value")
    -            self.hostname = hostname_val if isinstance(hostname_val, str) and hostname_val else None
    +            self.hostname = _unwrap_hostname(host.get("hostname"))

                 # Status mapping
                 if self.outcome == "failed":
    @@ -884,7 +900,7 @@ class RunInfo:
                 self.timing_semantics = classify_timing_semantics(timing, status=self.status)
                 self._populate_artifact_sizes()

    -        except (json.JSONDecodeError, OSError):
    +        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
                 self._parse_dir_name()
                 self.status = STATUS_CRASHED
                 self.timing_semantics = classify_timing_semantics({}, status=self.status)
    @@ -909,10 +925,10 @@ class RunInfo:
                     data.get("sys_argv"),
                     module_name=lock_mod if isinstance(lock_mod, str) else None,
                 )
    -            self.run_id = data.get("run_id")
    -            self.hostname = data.get("hostname")
    -            self.git_commit = data.get("git_commit")
    -            self.cwd = data.get("cwd")
    +            self.run_id = _as_nonempty_str(data.get("run_id"))
    +            self.hostname = _unwrap_hostname(data.get("hostname"))
    +            self.git_commit = _as_nonempty_str(data.get("git_commit"))
    +            self.cwd = _as_nonempty_str(data.get("cwd"))
                 raw_gid = data.get("group_id")
                 if isinstance(raw_gid, str) and raw_gid.strip():
                     self.group_id = raw_gid.strip()
    @@ -968,7 +984,7 @@ class RunInfo:
                 self.timing_semantics = classify_timing_semantics({}, status=self.status)
                 self._populate_artifact_sizes()

    -        except (json.JSONDecodeError, OSError):
    +        except (json.JSONDecodeError, OSError, UnicodeDecodeError):
                 self._parse_dir_name()
                 self.status = STATUS_CRASHED
                 self.timing_semantics = classify_timing_semantics({}, status=self.status)
    @@ -1194,7 +1210,7 @@ def can_safely_auto_close_crashed_run(
         try:
             with open(lock_path, "r", encoding="utf-8") as f:
                 disk_lock = json.load(f)
    -    except (OSError, json.JSONDecodeError):
    +    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
             return False

         if not isinstance(disk_lock, dict):
    @@ -1249,7 +1265,7 @@ def close_out_crashed_run(run_dir: Path, lock_data: Optional[Dict[str, Any]]) ->
                         )
                     ):
                         return
    -        except (OSError, json.JSONDecodeError):
    +        except (OSError, json.JSONDecodeError, UnicodeDecodeError):
                 pass

         lock_data = lock_data or {}
    @@ -1598,7 +1614,7 @@ def find_run(
             # Fast path for non-digit full run IDs (>= 8 chars): scan directory names
             # without opening every manifest.json, falling back to full scan if ambiguous
             # or if the run uses a custom directory name.
    -        if not sel.isdigit() and len(sel) >= 8:
    +        if not (sel.isascii() and sel.isdigit()) and len(sel) >= 8:
                 base = _resolve_output_dir(output_dir)
                 if base.exists():
                     suffix = "-" + sel
    @@ -1632,8 +1648,11 @@ def find_run(

         # (1) Recency index: any bare positive integer 1 <= n <= len(all_runs) resolves
         # to all_runs[n - 1], with exact-ID collision guard.
    -    if sel.isdigit():
    -        n = int(sel)
    +    if sel.isascii() and sel.isdigit():
    +        try:
    +            n = int(sel)
    +        except ValueError:
    +            n = 0
             if n >= 1:
                 by_recency = all_runs[n - 1] if n <= len(all_runs) else None
                 exact_id = [r for r in all_runs if r.run_id == sel]
    @@ -1681,7 +1700,12 @@ def _format_elapsed(seconds: Optional[float], fmt: str = "hms") -> str:
         - ``"units"``: ``00h00m03s``, ``03h44m59s``, ``1d 03h44m59s``
         - ``"compact"``: ``0s``, ``3s``, ``4m 12s``, ``3h 44m 59s``, ``1d 3h 44m 59s``
         """
    -    if seconds is None:
    +    if (
    +        seconds is None
    +        or isinstance(seconds, bool)
    +        or not isinstance(seconds, (int, float))
    +        or not math.isfinite(seconds)
    +    ):
             return "unknown"

         is_negative = seconds < 0
    @@ -1798,7 +1822,12 @@ def _format_timestamp(epoch: Optional[float], utc: Optional[bool] = None) -> str
         / out-of-range epoch (from a malformed or foreign manifest) degrades to
         ``"-"`` rather than crashing the render. (IPD 20260705 EC-03/EC-17.)
         """
    -    if epoch is None or not isinstance(epoch, (int, float)):
    +    if (
    +        epoch is None
    +        or isinstance(epoch, bool)
    +        or not isinstance(epoch, (int, float))
    +        or not math.isfinite(epoch)
    +    ):
             return "-"
         use_utc = _DISPLAY_UTC if utc is None else utc
         try:
    @@ -1943,7 +1972,7 @@ def _render_summary(runs: List[RunInfo], *, color: Optional[bool] = None) -> str
                     latest = r.started_at_utc

         date_range = ""
    -    if earliest and latest:
    +    if earliest is not None and latest is not None:
             date_range = (
                 f" | {cyan}{_format_timestamp(earliest)}{reset} to "
                 f"{cyan}{_format_timestamp(latest)}{reset}"
    @@ -2085,8 +2114,11 @@ def sort_job_tasks(runs: List[RunInfo]) -> List[RunInfo]:
         def _task_key(r: RunInfo) -> Tuple[int, int, float, str]:
             tid_raw = r.array_task_id
             ts = -(float(r.started_at_utc)) if r.started_at_utc is not None else 0.0
    -        if isinstance(tid_raw, str) and tid_raw.isdigit():
    -            return (0, int(tid_raw), ts, r.run_id or "")
    +        if isinstance(tid_raw, str) and tid_raw.isascii() and tid_raw.isdigit():
    +            try:
    +                return (0, int(tid_raw), ts, r.run_id or "")
    +            except ValueError:
    +                pass
             return (1, 0, ts, r.run_id or "")

         return sorted(runs, key=_task_key)
    @@ -2410,6 +2442,7 @@ def render_short_list(
             job_id: When set, render an ungrouped ``--job <ID>`` drill-down with a ``TASK`` column.
             display_limit: Optional cap on top-level displayed rows (rollups + standalone runs).
         """
    +    _validate_limit(display_limit)
         if not runs:
             if job_id is not None:
                 clean_jid = _sanitize_terminal_text(job_id) or job_id
    @@ -2975,7 +3008,12 @@ def _dir_size(path: Path) -> int:

     def _format_age(seconds: Optional[float]) -> str:
         """Format age in human-friendly terms."""
    -    if seconds is None:
    +    if (
    +        seconds is None
    +        or isinstance(seconds, bool)
    +        or not isinstance(seconds, (int, float))
    +        or not math.isfinite(seconds)
    +    ):
             return "unknown"
         if seconds < 0:
             seconds = 0.0
    @@ -3011,7 +3049,7 @@ def _inspect_run_lock(run_dir: Path) -> Tuple[str, Optional[str]]:
         try:
             with open(lock_path, "r", encoding="utf-8") as f:
                 disk_lock = json.load(f)
    -    except (OSError, json.JSONDecodeError):
    +    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
             return "unreadable", None

         if not isinstance(disk_lock, dict):
    @@ -3325,7 +3363,7 @@ def clean_runs(
             status_cell = _status_marker(r.status, color=use_ansi, icons=show_icons) + " " * max(1, status_w - len(status_visible))
             exit_str = str(r.exit_code) if r.exit_code is not None else "-"
             exit_cell = _style_exit_code(exit_str, r.exit_code, 4, use_ansi) + "  "
    -        age_seconds = (now - r.started_at_utc) if r.started_at_utc else None
    +        age_seconds = (now - r.started_at_utc) if r.started_at_utc is not None else None
             age = _format_age(age_seconds)
             size = _format_bytes(_dir_size(r.run_dir))
             size_cell = _style(f"{size:>10}", "\033[36m", use_ansi)
    @@ -3403,7 +3441,7 @@ def clean_runs(
                 script_d = _truncate(script_with_args, script_max - 2)
                 status_d = r.status
                 exit_d = str(r.exit_code) if r.exit_code is not None else "-"
    -            age_s = (now - r.started_at_utc) if r.started_at_utc else None
    +            age_s = (now - r.started_at_utc) if r.started_at_utc is not None else None
                 age_d = _format_age(age_s)
                 size_d = _format_bytes(_dir_size(r.run_dir))
                 print(
    ```
    `python3 -m pytest tests/test_status_bugs.py tests/test_status.py -v`:
    ```text
    tests/test_status_bugs.py::TestStatusEdgeCaseHardening::test_invalid_utf8_manifest_and_lock_degrade_cleanly PASSED
    tests/test_status_bugs.py::TestStatusEdgeCaseHardening::test_non_string_run_info_fields_coerced_across_operations PASSED
    tests/test_status_bugs.py::TestStatusEdgeCaseHardening::test_unicode_superscript_and_huge_digit_selectors_and_task_ids PASSED
    tests/test_status_bugs.py::TestStatusEdgeCaseHardening::test_render_short_list_rejects_negative_or_bool_display_limit PASSED
    tests/test_status_bugs.py::TestStatusEdgeCaseHardening::test_format_timestamp_and_elapsed_reject_bool_and_non_finite PASSED
    tests/test_status_bugs.py::TestStatusEdgeCaseHardening::test_utc_epoch_zero_preserved_in_summary_and_clean_runs PASSED
    215 passed in 7.89s
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/report/diagnostics.py src/pubrun/report/utils.py src/pubrun/report/methods.py` and pasted `python -m pytest tests/test_report_checks_bugs.py tests/test_reports.py tests/test_structured_read_builders.py -v` output listing passing tests for (1) invalid UTF-8 manifest handling, (2) POSIX FIFO (`os.mkfifo`) rejection without hanging in `hydrate_manifest_with_report`, `print_report`, `_read_capped_log_lines`, and `iter_show_section_jsonl` (reported as skipped if run on Windows), (3) `1e308`/`-1e308` inputs to `draw_ascii_chart`, `_sparkline`, and `hydrate_manifest_with_report`, (4) `width=10_000_000` capped to `1000`, (5) negative `bytes_to_gb` returning `0.0` in both `methods.py` and `diagnostics.py`, and (6) untrusted package entry `"schema_version"` stripped in `iter_show_section_jsonl` + `emit_jsonl`.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/report/diagnostics.py b/src/pubrun/report/diagnostics.py
    index ad6ac83..7a9f00f 100644
    --- a/src/pubrun/report/diagnostics.py
    +++ b/src/pubrun/report/diagnostics.py
    @@ -5,6 +5,7 @@ import json
     import math
     import re
     import shutil
    +import stat
     from typing import Deque, Iterator, Optional, Dict, Any, List, TextIO, Tuple
     import os
     import sys
    @@ -32,6 +33,8 @@ _CONSOLE_CAPTURE_HINT = (

     _MAX_DIAGNOSTIC_DETAIL_LEN = 160
     _MAX_DISPLAYED_CAPTURE_ERRORS = 10
    +_MAX_CHART_WIDTH = 1000
    +_MAX_CHART_HEIGHT = 200


     def _is_finite_number(val: Any) -> bool:
    @@ -371,7 +374,7 @@ def _format_report_timestamp(ts: Any, utc: bool = False) -> str:


     def bytes_to_gb(bytes_val: Any) -> float:
    -    if not _is_finite_number(bytes_val) or not bytes_val:
    +    if not _is_finite_number(bytes_val) or bytes_val <= 0:
             return 0.0
         return round(float(bytes_val) / (1024 ** 3), 1)

    @@ -404,6 +407,55 @@ def _print_error(message: str) -> None:
         _out.error(message)


    +def _is_regular_file(path: Any) -> bool:
    +    """Return True only when ``path`` resolves to a regular file (never a FIFO/device/dir)."""
    +    try:
    +        return stat.S_ISREG(os.stat(path).st_mode)
    +    except OSError:
    +        return False
    +
    +
    +def _load_manifest_json(manifest_path: str) -> Any:
    +    """Read and parse a regular manifest JSON file, converting errors to DiagnosticsError."""
    +    try:
    +        st = os.stat(manifest_path)
    +    except FileNotFoundError as e:
    +        raise DiagnosticsError(
    +            f"Could not find manifest file at '{manifest_path}'.",
    +            exit_code=1,
    +        ) from e
    +    except OSError as e:
    +        raise DiagnosticsError(
    +            f"Failed to read manifest file at '{manifest_path}': {e}",
    +            exit_code=1,
    +        ) from e
    +
    +    if not stat.S_ISREG(st.st_mode):
    +        raise DiagnosticsError(
    +            f"Manifest path '{manifest_path}' is not a regular file.",
    +            exit_code=1,
    +        )
    +
    +    try:
    +        with open(manifest_path, "r", encoding="utf-8") as f:
    +            return json.load(f)
    +    except FileNotFoundError as e:
    +        raise DiagnosticsError(
    +            f"Could not find manifest file at '{manifest_path}'.",
    +            exit_code=1,
    +        ) from e
    +    except (json.JSONDecodeError, UnicodeDecodeError) as e:
    +        raise DiagnosticsError(
    +            f"The manifest file at '{manifest_path}' is corrupt or contains invalid JSON.",
    +            exit_code=1,
    +        ) from e
    +    except OSError as e:
    +        raise DiagnosticsError(
    +            f"Failed to read manifest file at '{manifest_path}': {e}",
    +            exit_code=1,
    +        ) from e
    +
    +
     def read_resource_series(events_path) -> Dict[str, Any]:
         """Read per-sample resource series from an events.jsonl.

    @@ -412,6 +464,8 @@ def read_resource_series(events_path) -> Dict[str, Any]:
         summary, the ASCII charts, and the TUI. Never raises; returns empty lists on any error.
         """
         out: Dict[str, List[Any]] = {"timestamps": [], "rss": [], "cpu": [], "tree_rss": [], "tree_cpu": []}
    +    if not _is_regular_file(events_path):
    +        return out
         try:
             with open(events_path, "r", encoding="utf-8", errors="replace") as ef:
                 for line in ef:
    @@ -450,7 +504,11 @@ def _series_stats(values):
         clean = [float(v) for v in (values or []) if _is_finite_number(v)]
         if not clean:
             return None
    -    return (max(clean), sum(clean) / len(clean), min(clean))
    +    n = len(clean)
    +    avg = math.fsum(v / n for v in clean)
    +    if not math.isfinite(avg):
    +        avg = max(clean)
    +    return (max(clean), avg, min(clean))


     def _sparkline(
    @@ -463,6 +521,7 @@ def _sparkline(
         """A tiny sparkline for a numeric series (no color, no deps). Empty or width < 1 -> ''."""
         if width < 1:
             return ""
    +    width = min(_MAX_CHART_WIDTH, int(width))
         clean = [float(v) for v in (values or []) if _is_finite_number(v)]
         if not clean:
             return ""
    @@ -477,7 +536,13 @@ def _sparkline(
         bars = ascii_bars if use_ascii else unicode_bars
         lo = min(clean)
         hi = max(clean)
    -    span = (hi - lo) or 1.0
    +    raw_span = hi - lo
    +    use_halved = not math.isfinite(raw_span)
    +    if use_halved:
    +        half_lo = lo * 0.5
    +        half_span = (hi * 0.5 - half_lo) or 1.0
    +    else:
    +        span = raw_span or 1.0
         # Downsample to width by simple bucketed max (keeps spikes visible).
         n = len(clean)
         if n > width:
    @@ -486,10 +551,17 @@ def _sparkline(
                        for i in range(width)]
         else:
             sampled = clean
    -    return "".join(
    -        bars[max(0, min(len(bars) - 1, int((v - lo) / span * (len(bars) - 1))))]
    -        for v in sampled
    -    )
    +    out_chars: List[str] = []
    +    max_bar = len(bars) - 1
    +    for v in sampled:
    +        if use_halved:
    +            ratio = ((v * 0.5) - half_lo) / half_span
    +        else:
    +            ratio = (v - lo) / span
    +        if not math.isfinite(ratio):
    +            ratio = 0.0
    +        out_chars.append(bars[max(0, min(max_bar, int(ratio * max_bar)))])
    +    return "".join(out_chars)


     def format_resource_digest(series, width: int = 40) -> str:
    @@ -695,15 +767,7 @@ def print_report(
                 exit_code=2,
             )

    -    try:
    -        with open(manifest_path, "r", encoding="utf-8") as f:
    -            manifest = json.load(f)
    -    except FileNotFoundError as e:
    -        raise DiagnosticsError(f"Could not find manifest file at '{manifest_path}'.") from e
    -    except json.JSONDecodeError as e:
    -        raise DiagnosticsError(
    -            f"The manifest file at '{manifest_path}' is corrupt or contains invalid JSON."
    -        ) from e
    +    manifest = _load_manifest_json(manifest_path)

         # Hydrate!
         if not isinstance(manifest, dict):
    @@ -713,6 +777,8 @@ def print_report(
             manifest = {}

         if section == "logs":
    +        from pubrun.report.json_output import _is_broken_pipe_error
    +
             run_dir = Path(manifest_path).parent
             stdout_path = run_dir / "stdout.log"
             stderr_path = run_dir / "stderr.log"
    @@ -727,14 +793,36 @@ def print_report(
                 return
             if stdout_path.exists():
                 try:
    +                if not stat.S_ISREG(stdout_path.stat().st_mode):
    +                    raise DiagnosticsError(
    +                        f"Failed to read stdout log: '{stdout_path}' is not a regular file.",
    +                        exit_code=1,
    +                    )
                     with open(stdout_path, "r", encoding="utf-8", errors="replace") as sf:
                         shutil.copyfileobj(sf, stream, length=65536)
    +            except DiagnosticsError:
    +                raise
    +            except OSError as e:
    +                if _is_broken_pipe_error(e):
    +                    raise
    +                raise DiagnosticsError(f"Failed to read stdout log: {e}") from e
                 except Exception as e:
                     raise DiagnosticsError(f"Failed to read stdout log: {e}") from e
             if stderr_path.exists():
                 try:
    +                if not stat.S_ISREG(stderr_path.stat().st_mode):
    +                    raise DiagnosticsError(
    +                        f"Failed to read stderr log: '{stderr_path}' is not a regular file.",
    +                        exit_code=1,
    +                    )
                     with open(stderr_path, "r", encoding="utf-8", errors="replace") as se:
                         shutil.copyfileobj(se, stream, length=65536)
    +            except DiagnosticsError:
    +                raise
    +            except OSError as e:
    +                if _is_broken_pipe_error(e):
    +                    raise
    +                raise DiagnosticsError(f"Failed to read stderr log: {e}") from e
                 except Exception as e:
                     raise DiagnosticsError(f"Failed to read stderr log: {e}") from e
             return
    @@ -995,53 +1083,56 @@ def print_report(
         events_path = Path(manifest_path).parent / "events.jsonl"
         if events_path.exists():
             print(f"\n{blue}{bold}--- Event Timeline ---{rst}", file=stream)
    -        try:
    -            head_events: List[Dict[str, Any]] = []
    -            tail_events: Deque[Dict[str, Any]] = collections.deque(maxlen=10)
    -            total_events = 0
    -            skipped_lines = 0
    -            with open(events_path, "r", encoding="utf-8", errors="replace") as ef:
    -                for raw_line in ef:
    -                    if not raw_line.strip():
    -                        continue
    -                    try:
    -                        parsed = json.loads(raw_line)
    -                    except json.JSONDecodeError:
    -                        skipped_lines += 1
    -                        continue
    -                    if not isinstance(parsed, dict):
    -                        skipped_lines += 1
    -                        continue
    -                    total_events += 1
    -                    if len(head_events) < 10:
    -                        head_events.append(parsed)
    -                    else:
    -                        tail_events.append(parsed)
    -
    -            def _print_ev(e: Dict[str, Any]) -> None:
    -                ts_str = _format_report_timestamp(e.get("timestamp_utc"), utc=utc)
    -                print(
    -                    f"  [{cyan}{ts_str}{rst}] {green}{e.get('type')}{rst}: "
    -                    f"{e.get('name', '')} {e.get('payload', '')}",
    -                    file=stream,
    -                )
    -
    -            for ev in head_events:
    -                _print_ev(ev)
    -
    -            if total_events > 20:
    -                print(f"  ... [ {total_events - 20} events truncated ] ...", file=stream)
    -
    -            for ev in tail_events:
    -                _print_ev(ev)
    -
    -            if skipped_lines > 0:
    -                print(
    -                    f"  {yellow}[WARN ] Skipped {skipped_lines} corrupt or non-object event line(s).{rst}",
    -                    file=stream,
    -                )
    -        except Exception:
    +        if not _is_regular_file(events_path):
                 print("  (Events file corrupt or unreadable)", file=stream)
    +        else:
    +            try:
    +                head_events: List[Dict[str, Any]] = []
    +                tail_events: Deque[Dict[str, Any]] = collections.deque(maxlen=10)
    +                total_events = 0
    +                skipped_lines = 0
    +                with open(events_path, "r", encoding="utf-8", errors="replace") as ef:
    +                    for raw_line in ef:
    +                        if not raw_line.strip():
    +                            continue
    +                        try:
    +                            parsed = json.loads(raw_line)
    +                        except json.JSONDecodeError:
    +                            skipped_lines += 1
    +                            continue
    +                        if not isinstance(parsed, dict):
    +                            skipped_lines += 1
    +                            continue
    +                        total_events += 1
    +                        if len(head_events) < 10:
    +                            head_events.append(parsed)
    +                        else:
    +                            tail_events.append(parsed)
    +
    +                def _print_ev(e: Dict[str, Any]) -> None:
    +                    ts_str = _format_report_timestamp(e.get("timestamp_utc"), utc=utc)
    +                    print(
    +                        f"  [{cyan}{ts_str}{rst}] {green}{e.get('type')}{rst}: "
    +                        f"{e.get('name', '')} {e.get('payload', '')}",
    +                        file=stream,
    +                    )
    +
    +                for ev in head_events:
    +                    _print_ev(ev)
    +
    +                if total_events > 20:
    +                    print(f"  ... [ {total_events - 20} events truncated ] ...", file=stream)
    +
    +                for ev in tail_events:
    +                    _print_ev(ev)
    +
    +                if skipped_lines > 0:
    +                    print(
    +                        f"  {yellow}[WARN ] Skipped {skipped_lines} corrupt or non-object event line(s).{rst}",
    +                        file=stream,
    +                    )
    +            except Exception:
    +                print("  (Events file corrupt or unreadable)", file=stream)

         if depth == "basic":
             print(file=stream)
    @@ -1266,7 +1357,7 @@ def print_report(

         # Read Config
         cfg_path = Path(manifest_path).parent / "config.resolved.json"
    -    if cfg_path.exists():
    +    if _is_regular_file(cfg_path):
             try:
                 with open(cfg_path, "r", encoding="utf-8") as cf:
                     cfg = _as_dict(json.load(cf))
    @@ -1415,8 +1506,8 @@ def draw_ascii_chart(

         timestamps = [p[0] for p in valid_pairs]
         data = [p[1] for p in valid_pairs]
    -    height = max(2, int(height))
    -    width = max(1, int(width))
    +    height = min(_MAX_CHART_HEIGHT, max(2, int(height)))
    +    width = min(_MAX_CHART_WIDTH, max(1, int(width)))

         min_val = 0.0
         max_val = max(0.1, max(data))
    @@ -1436,14 +1527,33 @@ def draw_ascii_chart(
             t_start = timestamps[0]
             t_end = timestamps[-1]
             total_time = t_end - t_start
    +        use_halved_time = not math.isfinite(total_time)
    +        half_t_start = t_start * 0.5
    +        half_total_time = (t_end * 0.5) - half_t_start

             # Initialize bins
             bins: List[List[Any]] = [[] for _ in range(width)]
             for i in range(n):
                 t = timestamps[i]
    -            if total_time > 0:
    -                pct = (t - t_start) / total_time
    -                bin_idx = int(pct * width)
    +            if not use_halved_time and total_time > 0:
    +                dt = t - t_start
    +                if math.isfinite(dt):
    +                    pct = dt / total_time
    +                elif half_total_time > 0 and math.isfinite(half_total_time):
    +                    pct = ((t * 0.5) - half_t_start) / half_total_time
    +                else:
    +                    pct = i / n
    +                if math.isfinite(pct):
    +                    bin_idx = int(pct * width)
    +                else:
    +                    bin_idx = int(i * width / n)
    +                bin_idx = max(0, min(width - 1, bin_idx))
    +            elif use_halved_time and half_total_time > 0 and math.isfinite(half_total_time):
    +                pct = ((t * 0.5) - half_t_start) / half_total_time
    +                if math.isfinite(pct):
    +                    bin_idx = int(pct * width)
    +                else:
    +                    bin_idx = int(i * width / n)
                     bin_idx = max(0, min(width - 1, bin_idx))
                 else:
                     bin_idx = 0
    @@ -1458,7 +1568,10 @@ def draw_ascii_chart(
                     val = data[idx]
                 else:
                     if average:
    -                    val = sum(bin_data) / len(bin_data)
    +                    count = len(bin_data)
    +                    val = math.fsum(v / count for v in bin_data)
    +                    if not math.isfinite(val):
    +                        val = max(bin_data)
                     else:
                         val = max(bin_data)
                 y_vals.append(val)
    @@ -1467,9 +1580,12 @@ def draw_ascii_chart(

         char = "█" if _supports_unicode(stream) else "#"

    +    val_range = max_val - min_val
         for x in range(width):
             y = y_vals[x]
    -        pct = (y - min_val) / (max_val - min_val)
    +        pct = (y - min_val) / val_range if (val_range > 0 and math.isfinite(val_range)) else 0.0
    +        if not math.isfinite(pct):
    +            pct = 0.0
             fill_height = int(round(pct * (height - 1)))
             fill_height = max(0, min(height - 1, fill_height))
             for r in range(height - 1, height - 1 - fill_height - 1, -1):
    @@ -1500,7 +1616,7 @@ def draw_ascii_chart(
         print(f"\n{bold}{title}{title_suffix}{rst}", file=stream)

         for r in range(height):
    -        val = max_val - r * (max_val - min_val) / (height - 1)
    +        val = max_val - (r / (height - 1)) * (max_val - min_val)
             label_str = f"{val:6.1f} {unit}".rjust(10)
             row_str = "".join(grid[r])
             if use_color and color:
    @@ -1538,7 +1654,10 @@ def draw_ascii_chart(
         end_time_str = _fmt_chart_ts(t_end)

         # Format elapsed durations
    -    duration = max(0.0, t_end - t_start)
    +    raw_duration = t_end - t_start
    +    duration: Optional[float] = (
    +        max(0.0, raw_duration) if math.isfinite(raw_duration) else None
    +    )
         elapsed_total_str = _format_elapsed(duration)
         start_elapsed_str = "0d 00:00:00" if "d " in elapsed_total_str else "00:00:00"

    @@ -1573,8 +1692,13 @@ def draw_ascii_chart(
         for idx in priority_order:
             if idx == 0:
                 lbl_str = start_elapsed_str
    +        elif duration is None:
    +            lbl_str = "unknown"
             else:
    -            lbl_str = _format_elapsed((idx / (width - 1)) * duration if width > 1 else 0.0)
    +            tick_elapsed = (idx / (width - 1)) * duration if width > 1 else 0.0
    +            lbl_str = _format_elapsed(
    +                tick_elapsed if math.isfinite(tick_elapsed) else None
    +            )

             L = len(lbl_str)
             if L > width:
    @@ -1637,15 +1761,7 @@ def print_resources_report(
             except ValueError as e:
                 raise DiagnosticsError(f"Invalid duration for --last: {e}") from e

    -    try:
    -        with open(manifest_path, "r", encoding="utf-8") as f:
    -            manifest = json.load(f)
    -    except FileNotFoundError as e:
    -        raise DiagnosticsError(f"Could not find manifest file at '{manifest_path}'.") from e
    -    except json.JSONDecodeError as e:
    -        raise DiagnosticsError(
    -            f"The manifest file at '{manifest_path}' is corrupt or contains invalid JSON."
    -        ) from e
    +    manifest = _load_manifest_json(manifest_path)

         # Hydrate!
         manifest = _as_dict(manifest)
    @@ -1874,13 +1990,13 @@ def print_resources_report(

         # Get terminal width for dynamic sizing
         if width is not None:
    -        chart_width = max(20, width)
    +        chart_width = min(_MAX_CHART_WIDTH, max(20, int(width)))
         else:
             try:
                 columns = os.get_terminal_size().columns
             except OSError:
                 columns = 80
    -        chart_width = max(20, columns - 20)
    +        chart_width = min(_MAX_CHART_WIDTH, max(20, columns - 20))

         # Scope label names the series actually plotted, so a reader isn't misled into
         # thinking a thin orchestrator's RSS is the whole tree (or vice versa).
    @@ -1971,24 +2087,7 @@ def _load_and_hydrate_manifest_with_report(
         manifest_path: str,
     ) -> Tuple[Dict[str, Any], List[str], Any]:
         """Load a manifest JSON file and hydrate any parent ``meta_ref`` snapshot."""
    -    try:
    -        with open(manifest_path, "r", encoding="utf-8") as f:
    -            manifest = json.load(f)
    -    except FileNotFoundError as e:
    -        raise DiagnosticsError(
    -            f"Could not find manifest file at '{manifest_path}'.",
    -            exit_code=1,
    -        ) from e
    -    except json.JSONDecodeError as e:
    -        raise DiagnosticsError(
    -            f"The manifest file at '{manifest_path}' is corrupt or contains invalid JSON.",
    -            exit_code=1,
    -        ) from e
    -    except OSError as e:
    -        raise DiagnosticsError(
    -            f"Failed to read manifest file at '{manifest_path}': {e}",
    -            exit_code=1,
    -        ) from e
    +    manifest = _load_manifest_json(manifest_path)

         if not isinstance(manifest, dict):
             manifest = {}
    @@ -2001,12 +2100,12 @@ def _load_and_hydrate_manifest_with_report(
     def _read_lock_run_id(run_dir: Path) -> Optional[str]:
         """Read ``run_id`` from ``.pubrun.lock`` on a best-effort basis."""
         lock_path = run_dir / ".pubrun.lock"
    -    if not lock_path.exists():
    +    if not _is_regular_file(lock_path):
             return None
         try:
             with open(lock_path, "r", encoding="utf-8") as f:
                 lock_data = json.load(f)
    -    except (OSError, json.JSONDecodeError):
    +    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
             return None
         if not isinstance(lock_data, dict):
             return None
    @@ -2023,8 +2122,15 @@ def _read_capped_log_lines(path: Path, stream_label: str) -> Tuple[List[str], bo
         """
         limit = max(0, int(MAX_JSON_LOG_BYTES))
         try:
    +        if not stat.S_ISREG(path.stat().st_mode):
    +            raise DiagnosticsError(
    +                f"Failed to read {stream_label} log: '{path}' is not a regular file.",
    +                exit_code=1,
    +            )
             with open(path, "rb") as handle:
                 raw = handle.read(limit + 1)
    +    except DiagnosticsError:
    +        raise
         except OSError as e:
             raise DiagnosticsError(
                 f"Failed to read {stream_label} log: {e}",
    @@ -2098,6 +2204,18 @@ def _scan_events_summary(events_path: Path) -> Tuple[Dict[str, Any], List[str]]:
                 [],
             )

    +    if not _is_regular_file(events_path):
    +        return (
    +            {
    +                "present": True,
    +                "total_events": 0,
    +                "skipped_lines": 0,
    +                "truncated": False,
    +                "samples": [],
    +            },
    +            [f"Events file '{events_path}' is not a regular file."],
    +        )
    +
         head_events: List[Dict[str, Any]] = []
         tail_events: Deque[Dict[str, Any]] = collections.deque(maxlen=10)
         total_events = 0
    @@ -2251,7 +2369,7 @@ def build_show_payload(
         resolved_config: Optional[Dict[str, Any]] = None
         if depth == "deep":
             cfg_path = run_dir_path / "config.resolved.json"
    -        if cfg_path.exists():
    +        if _is_regular_file(cfg_path):
                 try:
                     with open(cfg_path, "r", encoding="utf-8") as cf:
                         loaded_cfg = json.load(cf)
    @@ -2346,11 +2464,30 @@ def iter_show_section_jsonl(
                 warnings = _dedupe_warnings(warnings + [_CONSOLE_CAPTURE_HINT])
                 return iter(()), warnings

    +        for stream_name, path in (("stdout", stdout_path), ("stderr", stderr_path)):
    +            if path.exists():
    +                try:
    +                    if not stat.S_ISREG(path.stat().st_mode):
    +                        raise DiagnosticsError(
    +                            f"Failed to read {stream_name} log: '{path}' is not a regular file.",
    +                            exit_code=1,
    +                        )
    +                except OSError as e:
    +                    raise DiagnosticsError(
    +                        f"Failed to read {stream_name} log: {e}",
    +                        exit_code=1,
    +                    ) from e
    +
             def _stream_logs() -> Iterator[Dict[str, Any]]:
                 for stream_name, path in (("stdout", stdout_path), ("stderr", stderr_path)):
                     if not path.exists():
                         continue
                     try:
    +                    if not stat.S_ISREG(path.stat().st_mode):
    +                        raise DiagnosticsError(
    +                            f"Failed to read {stream_name} log: '{path}' is not a regular file.",
    +                            exit_code=1,
    +                        )
                         with open(path, "r", encoding="utf-8", errors="replace") as handle:
                             for line_number, raw_line in enumerate(handle, start=1):
                                 yield {
    @@ -2361,6 +2498,8 @@ def iter_show_section_jsonl(
                                     "line_number": line_number,
                                     "line": raw_line.rstrip("\r\n"),
                                 }
    +                except DiagnosticsError:
    +                    raise
                     except OSError as e:
                         raise DiagnosticsError(
                             f"Failed to read {stream_name} log: {e}",
    @@ -2390,16 +2529,26 @@ def iter_show_section_jsonl(

         def _stream_packages() -> Iterator[Dict[str, Any]]:
             for entry in pkg_records:
    +            safe_entry = {
    +                k: v
    +                for k, v in entry.items()
    +                if k not in ("schema_version", "pubrun_version")
    +            }
                 yield {
    -                **entry,
    +                **safe_entry,
                     "section": "packages",
                     "run_id": resolved_run_id,
                     "run_dir": run_dir_str,
                     "record_type": "package",
                 }
             for entry in pkg_unresolved:
    +            safe_entry = {
    +                k: v
    +                for k, v in entry.items()
    +                if k not in ("schema_version", "pubrun_version")
    +            }
                 yield {
    -                **entry,
    +                **safe_entry,
                     "section": "packages",
                     "run_id": resolved_run_id,
                     "run_dir": run_dir_str,
    @@ -2455,24 +2604,7 @@ def build_resources_payload(
                     exit_code=1,
                 ) from e

    -    try:
    -        with open(manifest_path, "r", encoding="utf-8") as f:
    -            raw_manifest = json.load(f)
    -    except FileNotFoundError as e:
    -        raise DiagnosticsError(
    -            f"Could not find manifest file at '{manifest_path}'.",
    -            exit_code=1,
    -        ) from e
    -    except json.JSONDecodeError as e:
    -        raise DiagnosticsError(
    -            f"The manifest file at '{manifest_path}' is corrupt or contains invalid JSON.",
    -            exit_code=1,
    -        ) from e
    -    except OSError as e:
    -        raise DiagnosticsError(
    -            f"Failed to read manifest file at '{manifest_path}': {e}",
    -            exit_code=1,
    -        ) from e
    +    raw_manifest = _load_manifest_json(manifest_path)

         manifest = _as_dict(raw_manifest)
         manifest, hydration_warnings = hydrate_manifest(manifest_path, manifest)
    diff --git a/src/pubrun/report/methods.py b/src/pubrun/report/methods.py
    index 7e85ea1..746988e 100644
    --- a/src/pubrun/report/methods.py
    +++ b/src/pubrun/report/methods.py
    @@ -216,7 +216,7 @@ def _format_file_provenance_note(
     def bytes_to_gb(bytes_val: Any) -> float:
         if isinstance(bytes_val, bool) or not isinstance(bytes_val, (int, float)):
             return 0.0
    -    if not math.isfinite(bytes_val) or not bytes_val:
    +    if not math.isfinite(bytes_val) or bytes_val <= 0:
             return 0.0
         return round(float(bytes_val) / (1024 ** 3), 1)

    diff --git a/src/pubrun/report/utils.py b/src/pubrun/report/utils.py
    index e5f4724..3b8c780 100644
    --- a/src/pubrun/report/utils.py
    +++ b/src/pubrun/report/utils.py
    @@ -5,6 +5,7 @@ from dataclasses import dataclass, field
     import json
     import logging
     import math
    +import stat
     from pathlib import Path
     from typing import Any, Dict, List, Optional, Tuple

    @@ -337,6 +338,22 @@ def hydrate_manifest_with_report(
                 )
                 return hydrated, warnings, report

    +        # 3b. Regular-file check (reject FIFOs, device nodes, and directories before open).
    +        if not stat.S_ISREG(meta_path.stat().st_mode):
    +            warnings.append(
    +                f"Parent meta snapshot '{meta_ref}' at {meta_path} is not a regular file; refused to open."
    +            )
    +            report = HydrationReport(
    +                meta_ref=meta_ref,
    +                resolved_path=resolved_path_str,
    +                status="failed",
    +                inherited_sections=[],
    +                direct_sections=direct_sections,
    +                child_started_at_utc=child_started_at_utc,
    +                warnings=list(warnings),
    +            )
    +            return hydrated, warnings, report
    +
             # 4. Load JSON.
             try:
                 with open(meta_path, "r", encoding="utf-8") as f:
    @@ -399,7 +416,8 @@ def hydrate_manifest_with_report(

             age_seconds: Optional[float] = None
             if child_started_at_utc is not None and parent_started_at_utc is not None:
    -            age_seconds = child_started_at_utc - parent_started_at_utc
    +            raw_age = child_started_at_utc - parent_started_at_utc
    +            age_seconds = raw_age if math.isfinite(raw_age) else None

             invocation = manifest.get("invocation")
             script = invocation.get("script") if isinstance(invocation, dict) else None
    ```
    `python3 -m pytest tests/test_report_checks_bugs.py tests/test_reports.py tests/test_structured_read_builders.py -v` (executed on Linux; POSIX FIFO test ran and passed with 0 skips):
    ```text
    tests/test_report_checks_bugs.py::TestDiagnosticsHydrationMethodsEdgeCases::test_invalid_utf8_manifest_and_lock_handled_cleanly PASSED
    tests/test_report_checks_bugs.py::TestDiagnosticsHydrationMethodsEdgeCases::test_fifo_rejected_without_hanging_across_hydration_and_diagnostics PASSED
    tests/test_report_checks_bugs.py::TestDiagnosticsHydrationMethodsEdgeCases::test_extreme_floats_in_charts_sparkline_and_hydration PASSED
    tests/test_report_checks_bugs.py::TestDiagnosticsHydrationMethodsEdgeCases::test_chart_width_capped_to_max_chart_width PASSED
    tests/test_report_checks_bugs.py::TestDiagnosticsHydrationMethodsEdgeCases::test_bytes_to_gb_returns_zero_on_negative_in_both_modules PASSED
    tests/test_report_checks_bugs.py::TestDiagnosticsHydrationMethodsEdgeCases::test_iter_show_section_jsonl_strips_spoofed_envelope_keys PASSED
    220 passed in 1.99s
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/__main__.py docs/cli.md docs/functional_spec.md` (with zero added em/en dashes in the doc hunks) and pasted `python -m pytest tests/test_report_checks_bugs.py tests/test_cli_negative_paths.py tests/test_diag_diff_cli.py tests/test_methods_multi.py tests/test_json_cli_output.py -v` output listing passing tests for (1) `show --dir .` direct `r.run_dir` resolution without false ambiguity, (2) single-root `status --limit 0` and `--limit 1` not closing out unshown crashed runs, (3) `BrokenPipeError` clean exit `0` and silent stderr on text commands (`methods`, `show`, `status`), (4) `methods -n 5` exiting `2`, (5) non-string `rerun_command` exiting `1`, (6) lock-only `inspect --json` emitting `evidence_status == "unavailable"` with `category`/`comparison`/`details`, (7) lock-only `_run_report` clamping future `started_at_utc` to `0d 00:00:00` and preserving epoch `0.0`, and (8) `roots --jsonl` preserving `"state_dir"` and `"schema_version": "1.0"`.
  - Observed evidence:
    ```diff
    diff --git a/docs/cli.md b/docs/cli.md
    index f895842..a651605 100644
    --- a/docs/cli.md
    +++ b/docs/cli.md
    @@ -87,7 +87,7 @@ Commands that scan or select runs share a common set of run-filter flags:
     | `--exit-code CODE` | Include only runs whose exit code equals the integer `CODE`. |
     | `-n N`, `--limit N` | Limit selection to the `N` most recent matching runs. |

    -`-n`/`--limit` is accepted only by `bundle` (with `--all`), `clean`, `combined`, `methods`, `show`/`report`, and `status`.
    +`-n`/`--limit` is accepted only by `bundle` (with `--all`), `clean`, `combined`, `methods` (with `--all`), `show`/`report`, and `status`.
     It is not accepted by `inspect`, `diff`, `rerun`, or `res`/`cpu`/`mem`.

     ---
    @@ -752,13 +752,13 @@ pubrun methods [RUN_DIR] [--dir PATH] [--format markdown|latex] [--all] [--json
     - Pass `--dir PATH` to scan a non-default output directory (defaults to configured `output_dir`, `PUBRUN_OUTPUT_DIR`, or `./runs`).
     - When `--format` is omitted, `pubrun methods` uses `[methods].format` from resolved configuration (defaulting to `markdown`). Decorative banners are printed to `stderr` so `stdout` stays pipe-clean Markdown or LaTeX.
     - Pass `--json` to emit one versioned strict JSON object on `stdout`, or `--jsonl` to emit the same payload as a single compact JSONL record on `stdout` (cannot be combined; exits `2`). Structured output suppresses decorative banners on `stdout` and includes the top-level keys `schema_version`, `pubrun_version`, `mode` (`"single"` or `"aggregate"`), `format`, `run_count`, `skipped_count`, `runs`, `text`, `variance`, `failed_sections`, and `warnings`. Hydration warnings and `--all` skip or large-set notes are routed to `stderr`.
    -- If `RUN_DIR` is omitted, automatically uses the **most recent** run in the output directory (the default, single-run behavior). Run filters (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`) still select the most-recent *matching* run.
    +- If `RUN_DIR` is omitted, automatically uses the **most recent** run in the output directory (the default, single-run behavior). Run filters (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`) still select the most-recent *matching* run; `-n`/`--limit` requires `--all` (exits `2` without `--all`).
     - If the manifest references a `meta_ref`, the parent context is hydrated before generating the output.
     - When a run (or aggregated `--all` set) records tracked `data_files`, `methods` adds a concise file-provenance evidence breakdown that distinguishes independently verified full-file content digests from bounded sampled digests (`sampled_3x1mib_v1`) and directory fingerprints (`dir_fingerprint_v1`), caller-asserted digests, path or stat-only identifications, over-budget skips, pending outputs, and changed or failed hashes. When no `data_files` are recorded, the output is unchanged.

     **Aggregating many runs (`--all`):** for a study run many times (sweeps, seeds, folds), `pubrun methods --all` aggregates the whole matching set into **one** representative paragraph plus a variance note listing only the fields that differ across runs (OS, CPU, RAM, Python, git commit, pubrun version, packages). If the runs are environment-homogeneous, the output reads like the single-run paragraph with "across N runs" added.

    -- Bound/curate the set with the shared run filters: `-n N` (most-recent N), `-f`/`-F` (include/exclude by script/args/**run-id**), `-s`/`-S` (by status). A differing git commit across the set is *disclosed as variance*, never an error.
    +- Bound/curate the set with the shared run filters: `-n N` (most-recent N; requires `--all`), `-f`/`-F` (include/exclude by script/args/**run-id**), `-s`/`-S` (by status). A differing git commit across the set is *disclosed as variance*, never an error.
     - When more than 25 runs are aggregated (the built-in threshold) or when at least one matching run had an unreadable or missing manifest and was skipped, `pubrun methods --all` prints a note to stderr, **clearly marked as not part of the methods section** (so it cannot be pasted into a paper). This note respects `NO_COLOR`.
     - **Note the difference from `show`:** bare `pubrun show` (no run dir, filter, or `-n`) reports only the single most recent run, and `pubrun show` with run filters or `-n` prints a *separate report per matching run*; `pubrun methods` stays single-run unless you pass `--all`, and then produces *one aggregated paragraph*. This is deliberate: a methods section is a single publication artifact, so aggregation is opt-in.

    diff --git a/docs/functional_spec.md b/docs/functional_spec.md
    index ae0d568..9949765 100644
    --- a/docs/functional_spec.md
    +++ b/docs/functional_spec.md
    @@ -518,7 +518,7 @@ pubrun methods [RUN_DIR] [--dir PATH] [--format markdown|latex] [--all] [--json
     - When `--format` is omitted, `pubrun methods` reads `[methods].format` from resolved configuration (defaulting to `markdown`), matching the auto-generated `methods.md` or `methods.tex` file written at run finalization (`src/pubrun/writer.py::ArtifactWriter.write_artifacts`).
     - `--all` aggregates all matching runs into one representative paragraph with a variance note where runs differ (cannot be combined with a positional `RUN_DIR`).
     - `--json` and `--jsonl` (mutually exclusive; exit `2`) emit one versioned strict RFC 8259 envelope (`schema_version`, `pubrun_version`, `mode`, `format`, `run_count`, `skipped_count`, `runs`, `text`, `variance`, `failed_sections`, `warnings`) on `stdout` without decorative banners, while routing hydration warnings and `--all` skip or large-set notes to `stderr`.
    -- Supports the shared run-filter options: `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`, and `-n`/`--limit`.
    +- Supports the shared run-filter options: `-f`/`--filter`, `-F`/`--not-filter`, `-s`/`--status`, `-S`/`--not-status`, `--older-than`, `--exit-code`, and `-n`/`--limit` (`-n`/`--limit` requires `--all`; exits `2` without `--all`).

     ### 11.8 Reproducibility Fetcher (`rerun`)

    diff --git a/src/pubrun/__main__.py b/src/pubrun/__main__.py
    index e27bbbd..7bf2819 100644
    --- a/src/pubrun/__main__.py
    +++ b/src/pubrun/__main__.py
    @@ -8,6 +8,7 @@ import re
     import json
     import math
     import shutil
    +import stat
     import time
     import tempfile
     import subprocess
    @@ -214,6 +215,19 @@ class RunInProgressOrCrashedError(Exception):
                 self.run_info = None


    +def _resolve_manifest_from_run_dir(run_dir_path: Path) -> str:
    +    """Resolve ``manifest.json`` or ``.pubrun.lock`` directly from an already-scanned run directory."""
    +    manifest_path = run_dir_path / "manifest.json"
    +    if manifest_path.exists():
    +        return str(manifest_path)
    +    lock_path = run_dir_path / ".pubrun.lock"
    +    if lock_path.exists():
    +        raise RunInProgressOrCrashedError(run_dir_path)
    +    raise FileNotFoundError(
    +        f"Run directory '{run_dir_path}' does not exist or does not contain a manifest.json."
    +    )
    +
    +
     def _get_manifest_path(
         run_dir: str,
         filter_str: Optional[str] = None,
    @@ -333,6 +347,11 @@ def _run_methods(
         representative paragraph plus a variance note (IPD 20260706-methods-multi-run).
         """
         out_fmt = _resolve_json_mode(as_json, as_jsonl)
    +    if limit is not None and not aggregate:
    +        _print_error(
    +            f"-n/--limit requires --all (for example: pubrun methods --all -n {limit})."
    +        )
    +        sys.exit(2)
         resolved_format = _resolve_methods_format(format_type)
         if aggregate:
             _run_methods_aggregate(
    @@ -400,6 +419,13 @@ def _run_methods(
         except FileNotFoundError as e:
             _print_error(str(e))
             sys.exit(1)
    +    except OSError as e:
    +        from pubrun.report.json_output import _is_broken_pipe_error
    +
    +        if _is_broken_pipe_error(e):
    +            raise
    +        _print_error(f"Failed to generate methods section: {e}")
    +        sys.exit(1)
         except Exception as e:
             _print_error(f"Failed to generate methods section: {e}")
             sys.exit(1)
    @@ -666,18 +692,14 @@ def _run_rerun(
             inv = manifest.get("invocation", {}) if isinstance(manifest, dict) else {}
             rerun_cmd = inv.get("rerun_command") if isinstance(inv, dict) else None

    -        if not preflight:
    -            if rerun_cmd:
    -                print(_format_rerun_cmd_for_platform(rerun_cmd))
    -            else:
    -                _print_error("Target manifest does not contain a valid 'rerun_command' payload.")
    -                sys.exit(1)
    -            return
    -
             if not isinstance(rerun_cmd, str) or not rerun_cmd:
                 _print_error("Target manifest does not contain a valid 'rerun_command' payload.")
                 sys.exit(1)

    +        if not preflight:
    +            print(_format_rerun_cmd_for_platform(rerun_cmd))
    +            return
    +
             rerun_cmd = _format_rerun_cmd_for_platform(rerun_cmd)

             from pubrun.report.utils import hydrate_manifest_with_report
    @@ -881,6 +903,13 @@ def _run_rerun(
             if strict_enabled:
                 sys.exit(1)
             print(rerun_cmd)
    +    except OSError as e:
    +        from pubrun.report.json_output import _is_broken_pipe_error
    +
    +        if _is_broken_pipe_error(e):
    +            raise
    +        _print_error(f"Failed to fetch rerun command: {e}")
    +        sys.exit(1)
         except Exception as e:
             _print_error(f"Failed to fetch rerun command: {e}")
             sys.exit(1)
    @@ -1171,6 +1200,13 @@ def _run_diff(
             status = e.run_info.status if e.run_info else "crashed/running"
             _print_error(f"Run '{e.run_dir.name}' is currently {status} and does not have a manifest.json.")
             sys.exit(1)
    +    except OSError as e:
    +        from pubrun.report.json_output import _is_broken_pipe_error
    +
    +        if _is_broken_pipe_error(e):
    +            raise
    +        _print_error(f"Failed to generate diff report: {e}")
    +        sys.exit(1)
         except Exception as e:
             _print_error(f"Failed to generate diff report: {e}")
             sys.exit(1)
    @@ -1247,6 +1283,13 @@ def _run_resources(
         except DiagnosticsError as e:
             _print_error(e.message)
             sys.exit(e.exit_code)
    +    except OSError as e:
    +        from pubrun.report.json_output import _is_broken_pipe_error
    +
    +        if _is_broken_pipe_error(e):
    +            raise
    +        _print_error(f"Failed to generate resources report: {e}")
    +        sys.exit(1)
         except Exception as e:
             _print_error(f"Failed to generate resources report: {e}")
             sys.exit(1)
    @@ -1491,6 +1534,8 @@ def _run_report(
         runs: Optional[List[Any]] = None,
         as_json: bool = False,
         as_jsonl: bool = False,
    +    *,
    +    resolved_run_dir: Optional[Path] = None,
     ) -> None:
         """Print a diagnostic report or structured JSON/JSONL for a recorded run."""
         out_fmt = _resolve_json_mode(as_json, as_jsonl)
    @@ -1512,7 +1557,11 @@ def _run_report(
                 )

             try:
    -            manifest_path = _get_manifest_path(run_dir, output_dir=output_dir, runs=runs)
    +            manifest_path = (
    +                _resolve_manifest_from_run_dir(resolved_run_dir)
    +                if resolved_run_dir is not None
    +                else _get_manifest_path(run_dir, output_dir=output_dir, runs=runs)
    +            )
                 if out_fmt in ("json", "jsonl"):
                     from pubrun.report.json_output import emit_json, emit_jsonl

    @@ -1567,19 +1616,35 @@ def _run_report(
                             emit_jsonl(records)
                         return

    +                from pubrun.report.json_output import _is_broken_pipe_error
    +
                     run_dir_path = e.run_dir
                     stdout_path = run_dir_path / "stdout.log"
                     stderr_path = run_dir_path / "stderr.log"
                     if stdout_path.exists():
                         try:
    -                        with open(stdout_path, "r", encoding="utf-8", errors="replace") as sf:
    -                            shutil.copyfileobj(sf, sys.stdout, length=65536)
    +                        if not stat.S_ISREG(stdout_path.stat().st_mode):
    +                            _print_error(f"Failed to read stdout log: '{stdout_path}' is not a regular file.")
    +                        else:
    +                            with open(stdout_path, "r", encoding="utf-8", errors="replace") as sf:
    +                                shutil.copyfileobj(sf, sys.stdout, length=65536)
    +                    except OSError as le:
    +                        if _is_broken_pipe_error(le):
    +                            raise
    +                        _print_error(f"Failed to read stdout log: {le}")
                         except Exception as le:
                             _print_error(f"Failed to read stdout log: {le}")
                     if stderr_path.exists():
                         try:
    -                        with open(stderr_path, "r", encoding="utf-8", errors="replace") as se:
    -                            shutil.copyfileobj(se, sys.stdout, length=65536)
    +                        if not stat.S_ISREG(stderr_path.stat().st_mode):
    +                            _print_error(f"Failed to read stderr log: '{stderr_path}' is not a regular file.")
    +                        else:
    +                            with open(stderr_path, "r", encoding="utf-8", errors="replace") as se:
    +                                shutil.copyfileobj(se, sys.stdout, length=65536)
    +                    except OSError as le:
    +                        if _is_broken_pipe_error(le):
    +                            raise
    +                        _print_error(f"Failed to read stderr log: {le}")
                         except Exception as le:
                             _print_error(f"Failed to read stderr log: {le}")
                     return
    @@ -1631,7 +1696,7 @@ def _run_report(
                     print(f"  - Arguments: {run_info.args}", file=sys.stderr)

                 started_str = "-"
    -            if run_info.started_at_utc:
    +            if run_info.started_at_utc is not None:
                     try:
                         if utc:
                             dt = datetime.fromtimestamp(run_info.started_at_utc, tz=timezone.utc)
    @@ -1640,7 +1705,7 @@ def _run_report(
                             dt = datetime.fromtimestamp(run_info.started_at_utc)
                             started_date_str = dt.strftime("%Y-%m-%d %H:%M:%S")

    -                    elapsed = time.time() - run_info.started_at_utc
    +                    elapsed = max(0.0, time.time() - run_info.started_at_utc)
                         days = int(elapsed // 86400)
                         rem = elapsed % 86400
                         hours = int(rem // 3600)
    @@ -1686,10 +1751,14 @@ def _run_report(
             stderr_path = run_dir_path / "stderr.log"
             stdout_path = run_dir_path / "stdout.log"
             try:
    -            if stderr_path.exists() and stderr_path.stat().st_size > 0:
    -                log_file = stderr_path
    -            elif stdout_path.exists() and stdout_path.stat().st_size > 0:
    -                log_file = stdout_path
    +            if stderr_path.exists():
    +                st = stderr_path.stat()
    +                if stat.S_ISREG(st.st_mode) and st.st_size > 0:
    +                    log_file = stderr_path
    +            if log_file is None and stdout_path.exists():
    +                st = stdout_path.stat()
    +                if stat.S_ISREG(st.st_mode) and st.st_size > 0:
    +                    log_file = stdout_path
             except OSError:
                 log_file = None

    @@ -1752,6 +1821,14 @@ def _run_report(
             _print_error(e.message)
             sys.exit(e.exit_code)

    +    except OSError as e:
    +        from pubrun.report.json_output import _is_broken_pipe_error
    +
    +        if _is_broken_pipe_error(e):
    +            raise
    +        _print_error(f"Failed to generate diagnostic report: {e}")
    +        sys.exit(1)
    +
         except Exception as e:
             _print_error(f"Failed to generate diagnostic report: {e}")
             sys.exit(1)
    @@ -1788,11 +1865,7 @@ def _run_report_multi(
         try:
             for r in matched:
                 try:
    -                manifest_path = _get_manifest_path(
    -                    str(r.run_dir),
    -                    output_dir=output_dir,
    -                    runs=runs,
    -                )
    +                manifest_path = _resolve_manifest_from_run_dir(r.run_dir)
                 except RunInProgressOrCrashedError as e:
                     if section == "logs":
                         lock_run_id = e.run_info.run_id if e.run_info else None
    @@ -1858,6 +1931,13 @@ def _run_report_multi(
             sys.exit(1)
         except SystemExit:
             raise
    +    except OSError as e:
    +        from pubrun.report.json_output import _is_broken_pipe_error
    +
    +        if _is_broken_pipe_error(e):
    +            raise
    +        _print_error(f"Failed to generate diagnostic report: {e}")
    +        sys.exit(1)
         except Exception as e:
             _print_error(f"Failed to generate diagnostic report: {e}")
             sys.exit(1)
    @@ -2167,14 +2247,17 @@ def _run_inspect(
                 "findings": [
                     {
                         "severity": "warn",
    -                    "impact": "material",
                         "code": "run_not_finalized",
    -                    "evidence_status": "missing",
                         "message": (
                             f"Run '{crashed_run_dir.name}' did not finalize (no manifest.json); "
                             "only lock, log, and event crash diagnostics are available."
                         ),
                         "suggestion": default_next,
    +                    "category": "capture_completeness",
    +                    "evidence_status": "unavailable",
    +                    "impact": "material",
    +                    "comparison": None,
    +                    "details": {"run_dir": crashed_run_dir.name},
                     }
                 ],
                 "parent_metadata": None,
    @@ -3255,7 +3338,19 @@ def _run_roots(
                         }
                     )
                 else:
    -                emit_jsonl([{"state_dir": str(reg_dir), **entry} for entry in entries])
    +                emit_jsonl(
    +                    [
    +                        {
    +                            **{
    +                                k: v
    +                                for k, v in entry.items()
    +                                if k not in ("schema_version", "pubrun_version")
    +                            },
    +                            "state_dir": str(reg_dir),
    +                        }
    +                        for entry in entries
    +                    ]
    +                )
             else:
                 print(render_roots_table(entries))
             return
    @@ -3502,7 +3597,7 @@ def _run_status_cross_root(
                         try:
                             if can_safely_auto_close_crashed_run(r.run_dir, r.lock_data):
                                 close_out_crashed_run(r.run_dir, r.lock_data)
    -                    except OSError:
    +                    except (OSError, UnicodeDecodeError, ValueError):
                             pass

         if out_fmt in ("json", "jsonl"):
    @@ -3705,10 +3800,12 @@ def _run_status(
                 run_info = RunInfo(run_info.run_dir, keep_manifest=False)
                 for warn_msg in rec_summary.warnings:
                     _print_warn(warn_msg)
    -        elif run_info.status == "crashed" and can_safely_auto_close_crashed_run(
    -            run_info.run_dir, run_info.lock_data
    -        ):
    -            close_out_crashed_run(run_info.run_dir, run_info.lock_data)
    +        elif run_info.status == "crashed":
    +            try:
    +                if can_safely_auto_close_crashed_run(run_info.run_dir, run_info.lock_data):
    +                    close_out_crashed_run(run_info.run_dir, run_info.lock_data)
    +            except (OSError, UnicodeDecodeError, ValueError):
    +                pass

             if out_fmt in ("json", "jsonl"):
                 from pubrun.report.json_output import emit_json, emit_jsonl
    @@ -3769,6 +3866,11 @@ def _run_status(
                             return
                 except SystemExit:
                     raise
    +            except OSError as exc:
    +                from pubrun.report.json_output import _is_broken_pipe_error
    +
    +                if _is_broken_pipe_error(exc):
    +                    raise
                 except Exception:
                     pass

    @@ -3810,19 +3912,22 @@ def _run_status(
                 _print_error(str(e))
                 sys.exit(1)

    -        # Auto-close crashed runs before building rollups so dead tasks count as crashed
    -        # (never mutate manifest.json during --reconcile).
    -        if not reconcile:
    -            for r in matched:
    -                if r.status == "crashed" and can_safely_auto_close_crashed_run(
    -                    r.run_dir, r.lock_data
    -                ):
    -                    close_out_crashed_run(r.run_dir, r.lock_data)
    +        def _auto_close_crashed_runs(target_runs: List[Any]) -> None:
    +            if reconcile:
    +                return
    +            for r in target_runs:
    +                if r.status == "crashed":
    +                    try:
    +                        if can_safely_auto_close_crashed_run(r.run_dir, r.lock_data):
    +                            close_out_crashed_run(r.run_dir, r.lock_data)
    +                    except (OSError, UnicodeDecodeError, ValueError):
    +                        pass

             if job_id is not None:
                 ordered_tasks = sort_job_tasks(matched)
                 if limit is not None:
                     ordered_tasks = [] if limit == 0 else ordered_tasks[:limit]
    +            _auto_close_crashed_runs(ordered_tasks)
                 if out_fmt in ("json", "jsonl"):
                     from pubrun.report.json_output import emit_json, emit_jsonl

    @@ -3855,18 +3960,19 @@ def _run_status(
                 grouped_items = group_array_runs(matched, mode=eff_group_mode)
                 if limit is not None:
                     grouped_items = [] if limit == 0 else grouped_items[:limit]
    +            selected_runs: List[Any] = []
    +            array_groups_json: List[Dict[str, Any]] = []
    +            for item in grouped_items:
    +                if isinstance(item, ArrayGroup):
    +                    array_groups_json.append(item.to_json_dict())
    +                    selected_runs.extend(item.runs)
    +                else:
    +                    selected_runs.append(item)
    +            _auto_close_crashed_runs(selected_runs)
                 if out_fmt in ("json", "jsonl"):
                     from pubrun.report.json_output import emit_json, emit_jsonl

                     index_map = {id(r): i for i, r in enumerate(all_runs, 1)}
    -                selected_runs: List[Any] = []
    -                array_groups_json: List[Dict[str, Any]] = []
    -                for item in grouped_items:
    -                    if isinstance(item, ArrayGroup):
    -                        array_groups_json.append(item.to_json_dict())
    -                        selected_runs.extend(item.runs)
    -                    else:
    -                        selected_runs.append(item)
                     if out_fmt == "json":
                         payload = {
                             "total_runs": len(all_runs),
    @@ -3897,6 +4003,7 @@ def _run_status(
                 return

             runs = ([] if limit == 0 else matched[:limit]) if limit is not None else matched
    +        _auto_close_crashed_runs(runs)
             if out_fmt in ("json", "jsonl"):
                 from pubrun.report.json_output import emit_json, emit_jsonl

    @@ -4878,6 +4985,22 @@ def main(argv: Optional[List[str]] = None) -> None:
         Args:
             argv: Full argument vector including the program name (defaults to ``sys.argv``).
         """
    +    try:
    +        _main_impl(argv)
    +    except OSError as exc:
    +        from pubrun.report.json_output import (
    +            _is_broken_pipe_error,
    +            _neutralize_broken_stdout,
    +        )
    +
    +        if _is_broken_pipe_error(exc):
    +            _neutralize_broken_stdout(sys.stdout)
    +            sys.exit(0)
    +        raise
    +
    +
    +def _main_impl(argv: Optional[List[str]] = None) -> None:
    +    """Internal implementation of the ``pubrun`` CLI entrypoint."""
         argv = list(sys.argv if argv is None else argv)
         raw_stem = Path(argv[0].replace("\\", "/")).stem.lower() if argv and argv[0] else "pubrun"
         prog_name = "pbr" if raw_stem == "pbr" else "pubrun"
    @@ -5813,6 +5936,7 @@ def main(argv: Optional[List[str]] = None) -> None:
                             utc=getattr(args, "utc", False),
                             output_dir=out_dir,
                             runs=all_runs,
    +                        resolved_run_dir=r.run_dir,
                         )
                 elif not is_multi_run:
                     _run_report(
    @@ -5824,6 +5948,7 @@ def main(argv: Optional[List[str]] = None) -> None:
                         runs=all_runs,
                         as_json=show_as_json,
                         as_jsonl=show_as_jsonl,
    +                    resolved_run_dir=matched[0].run_dir,
                     )
                 else:
                     _run_report_multi(
    @@ -6265,6 +6390,11 @@ def main(argv: Optional[List[str]] = None) -> None:
                     print("  1. Add 'import pubrun' at the top of your Python script.")
                     print(f"  2. Run your script, then inspect results with '{prog_name} status' or '{prog_name} show'.")
                     print(f"  3. Optional: run '{prog_name} init' to create a .pubrun.toml configuration file.")
    +        except OSError as exc:
    +            from pubrun.report.json_output import _is_broken_pipe_error
    +
    +            if _is_broken_pipe_error(exc):
    +                raise
             except Exception:
                 pass

    ```
    `python3 -m pytest tests/test_report_checks_bugs.py tests/test_cli_negative_paths.py tests/test_diag_diff_cli.py tests/test_methods_multi.py tests/test_json_cli_output.py -v`:
    ```text
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_show_dir_dot_prefix_overlapping_dirs_no_false_ambiguity PASSED
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_status_limit_zero_and_one_do_not_close_out_unshown_crashed_runs PASSED
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_broken_pipe_exits_zero_silently_on_text_commands[status] PASSED
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_broken_pipe_exits_zero_silently_on_text_commands[show] PASSED
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_broken_pipe_exits_zero_silently_on_text_commands[methods] PASSED
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_methods_limit_without_all_exits_2_before_touching_disk PASSED
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_rerun_non_string_rerun_command_exits_1_cleanly[int] PASSED
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_rerun_non_string_rerun_command_exits_1_cleanly[list] PASSED
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_rerun_non_string_rerun_command_exits_1_cleanly[dict] PASSED
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_lock_only_inspect_json_finding_matches_reproducibility_taxonomy PASSED
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_lock_only_run_report_clamps_future_elapsed_and_preserves_epoch_zero PASSED
    tests/test_report_checks_bugs.py::TestCliEdgeCaseHardening::test_roots_jsonl_preserves_state_dir_and_schema_version PASSED
    160 passed in 39.02s
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted runner output of the full 10-suite `pytest` command and all three `mypy` commands (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) showing exit code `0` (with any Windows-only FIFO test skips explicitly noted), plus a diff check confirming zero added em or en dashes in `docs/cli.md` and `docs/functional_spec.md`.
  - Observed evidence:
    10-suite `pytest` (`python3 -m pytest tests/test_status_bugs.py tests/test_status.py tests/test_report_checks_bugs.py tests/test_reproducibility_assessment.py tests/test_reports.py tests/test_json_cli_output.py tests/test_structured_read_builders.py tests/test_cli_negative_paths.py tests/test_diag_diff_cli.py tests/test_methods_multi.py -v`, Linux, 0 skips; POSIX FIFO test ran and passed; full 3-OS x Python 3.8-3.14 confirmation happens on CI and in sibling plan `386ej4`):
    ```text
    ============================= 552 passed in 48.91s =============================
    ```
    Three-platform `mypy` (`mypy`, `mypy --platform win32`, `mypy --platform darwin`):
    ```text
    Success: no issues found in 92 source files
    --- win32 ---
    Success: no issues found in 92 source files
    --- darwin ---
    Success: no issues found in 92 source files
    ```
    User-facing docs em/en dash check (`git diff docs/cli.md docs/functional_spec.md`):
    ```text
    Added doc lines: 4
    Added em/en dash lines: 0
    ```
    Full suite (`aw suite`):
    ```text
    ================= 3658 passed, 1 skipped in 188.80s (0:03:08) ==================
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human sets `- Status: approved`):
1. **Open questions gate:** All open questions are resolved (zero open questions). Human approval (`- Status: approved`) is required before executing this plan.
2. **Scope fence:** Declared scope is the ten paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** You MUST paste the actual runner output in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them, and explicitly report any skipped tests (such as POSIX FIFO tests on Windows).
4. **Path-scoped commits:** Commit only changed paths through `aw commit nigkvw -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human directive.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in direct execution outside a managed lane, run `aw ipd finalize nigkvw`.
