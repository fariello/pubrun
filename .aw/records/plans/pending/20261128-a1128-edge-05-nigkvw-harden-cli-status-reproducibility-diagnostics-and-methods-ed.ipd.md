# IPD: Harden CLI status reproducibility diagnostics and methods edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/report/reproducibility.py, src/pubrun/status.py, src/pubrun/report/diagnostics.py, src/pubrun/report/methods.py, src/pubrun/report/utils.py, src/pubrun/__main__.py, docs/cli.md, docs/functional_spec.md, tests/test_status_bugs.py, tests/test_report_checks_bugs.py
- Item-Dependencies: none
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 5
- Highest E allocated: 05
- Author: Antigravity
- Id: nigkvw
- Approval: 2026-11-30, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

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

- [ ] E-01 Harden `src/pubrun/report/reproducibility.py` against malformed `config.notices`, fail-open fallback assessment, and non-ASCII or huge-digit Python version strings, with regression tests in `tests/test_report_checks_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. In `src/pubrun/report/reproducibility.py::_assess_capture_completeness`, check `notices = cfg.get("notices")` and iterate only when `isinstance(notices, list)`. For each dict entry, coerce non-string or blank `notice.get("code")` to `"config_notice"` and non-string or blank `notice.get("message")` to `"a config setting was ignored or deprecated."`.
    2. In `src/pubrun/report/reproducibility.py::_finding_action_priority`, coerce non-string `code` to `""` before calling `startswith`, `endswith`, or returning the sort tuple so mixed or non-string codes never raise `AttributeError` or `TypeError`.
    3. In `src/pubrun/report/reproducibility.py::assess_manifest_reproducibility`, inside the `except Exception as exc:` fallback, emit a material `WARN` finding via `_make_finding` (`code="manifest_assessment_failed"`, `category="capture_completeness"`, `evidence_status="unavailable"`, `impact="material"`, `comparison=None`, `details={"error_type": type(exc).__name__}`) and update the `capture_completeness` entry in `fallback_categories` to `status="gaps"`, `finding_codes=["manifest_assessment_failed"]`, and `warn_count=1`, so `should_fail_strict` returns `True` for all three `fail_on` modes (`"warn"`, `"mismatch"`, `"unknown"`).
    4. In `src/pubrun/report/reproducibility.py::_PY_VERSION_RE` and `src/pubrun/report/reproducibility.py::_preflight_runtime`, compile `_PY_VERSION_RE` with `re.ASCII` and wrap `int(ver_match.group(...))` in `try/except ValueError`, falling through to the existing unparseable-version check (`comparison="unknown"`, `evidence_status="unavailable"`, `severity=INFO`) on overflow or digit-limit `ValueError`.
    5. Preserve any sibling edits from `jgjmr4`, `scycky`, `h3m06z`, or `1vjfcg` in `src/pubrun/report/reproducibility.py`. Add behavior tests in `tests/test_report_checks_bugs.py` covering non-list `config.notices` (for example `123`), non-string `notice["code"]`/`notice["message"]` preserving other findings, exception fallback emitting `manifest_assessment_failed` with `should_fail_strict` returning `True` across `"warn"`/`"mismatch"`/`"unknown"`, and `"².³"` plus a 4301-digit version string in `_preflight_runtime`.
  - Execution state: pending

- [ ] E-02 Harden UTF-8 decoding, `RunInfo` field types, selector and task-ID digit parsing, `display_limit`, timestamp and elapsed formatting, and UTC epoch `0.0` handling in `src/pubrun/status.py`, with regression tests in `tests/test_status_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. Expand exception handlers in `src/pubrun/status.py::RunInfo.load_manifest`, `RunInfo._load_from_manifest`, `RunInfo._load_from_lock`, `can_safely_auto_close_crashed_run`, `close_out_crashed_run`, and `_inspect_run_lock` to catch `(OSError, json.JSONDecodeError, UnicodeDecodeError)` so invalid UTF-8 bytes degrade cleanly without raising.
    2. Add private coercion helpers (`_as_nonempty_str` and `_unwrap_hostname` accepting plain `str` or dict with `representation in (None, "plain")` and non-empty string `value`) and apply them in `RunInfo._load_from_manifest`, `RunInfo._load_from_lock`, and `RunInfo._enrich_from_manifest` for `run_id`, `git_commit`, `hostname`, `cwd`, and `outcome` (defaulting non-string `outcome` to `"unknown"`). Preserve existing `test_legacy_dict_hostname_unwrapped_on_load` and `test_legacy_unavailable_dict_hostname_becomes_none` behavior.
    3. In `src/pubrun/status.py::find_run` (both the fast-path `if not ...` guard and the recency-index check) and `src/pubrun/status.py::sort_job_tasks`, require `sel.isascii() and sel.isdigit()` (or `tid_raw.isascii() and tid_raw.isdigit()`) and wrap `int(...)` in `try/except ValueError` so superscripts like `"²"` and 4301-digit strings fall through to string lookup or non-numeric sort order.
    4. Call `_validate_limit(display_limit)` at the start of `src/pubrun/status.py::render_short_list` (before `if not runs:`) so negative or non-integer `display_limit` always raises `ValueError`.
    5. In `src/pubrun/status.py::_format_timestamp`, reject `isinstance(epoch, bool)` (and non-finite floats) by returning `"-"`. In `src/pubrun/status.py::_format_elapsed`, reject `isinstance(seconds, bool)` and non-finite floats (`not math.isfinite(seconds)`) by returning `"unknown"`.
    6. Replace truthiness checks on `started_at_utc` / `earliest` / `latest` with explicit `is not None` checks in `src/pubrun/status.py::_render_summary` and both age calculations in `src/pubrun/status.py::clean_runs` (table rendering and confirmation summary) so UTC epoch `0.0` is preserved.
    7. Preserve any sibling edits in `src/pubrun/status.py`. Add behavior tests in `tests/test_status_bugs.py` covering invalid UTF-8 manifest and lock files across `RunInfo`, `scan_runs`, `can_safely_auto_close_crashed_run`, `close_out_crashed_run`, and `_inspect_run_lock`; non-string `run_id`/`git_commit`/`hostname`/`cwd` across `filter_runs`, `find_run`, `render_short_list`, `render_verbose_list`, `ArrayGroup`, and `clean_runs`; `"²"` and 4301-digit selectors/task IDs; `render_short_list(..., display_limit=-1)`; `_format_timestamp(True)` and `_format_elapsed(float("inf"))`; and epoch `0.0` in `_render_summary` and `clean_runs`.
  - Execution state: pending

### Task group 2: Diagnostics, hydration, methods, and CLI boundaries

- [ ] E-03 Harden diagnostics, parent-metadata hydration, and `bytes_to_gb` edge cases in `src/pubrun/report/diagnostics.py`, `src/pubrun/report/utils.py`, and `src/pubrun/report/methods.py`, with regression tests in `tests/test_report_checks_bugs.py`.
  - Depends on: none
  - Expected outcome:
    1. Import `stat` in `src/pubrun/report/utils.py` and `src/pubrun/report/diagnostics.py`. In `src/pubrun/report/utils.py::hydrate_manifest_with_report`, verify `stat.S_ISREG(meta_path.stat().st_mode)` after existence check and before `open()`, returning `HydrationReport(..., status="failed")` with a clear warning on non-regular files (preventing FIFO hangs); also set `age_seconds = raw_age if math.isfinite(raw_age) else None` when subtracting `child_started_at_utc - parent_started_at_utc`.
    2. In `src/pubrun/report/diagnostics.py`, expand manifest and lock readers (`print_report`, `print_resources_report`, `_load_and_hydrate_manifest_with_report`, `_read_lock_run_id`, `build_resources_payload`) to catch `UnicodeDecodeError` and `OSError` (converting manifest read errors to `DiagnosticsError(..., exit_code=1)` and lock errors to `None`), and verify `stat.S_ISREG` before opening `manifest_path`, `stdout.log`/`stderr.log` (in `print_report`, `_read_capped_log_lines`, `iter_show_section_jsonl`, raising `DiagnosticsError(..., exit_code=1)` on non-regular files), and `events.jsonl` (in `read_resource_series` and `_scan_events_summary`, treating non-regular files as unreadable/empty).
    3. In `src/pubrun/report/diagnostics.py::print_report`, re-raise broken-pipe `OSError` (checked via `pubrun.report.json_output._is_broken_pipe_error`) before the `except Exception` blocks around `shutil.copyfileobj` for `stdout.log` and `stderr.log`.
    4. In `src/pubrun/report/diagnostics.py`, define `_MAX_CHART_WIDTH = 1000` and `_MAX_CHART_HEIGHT = 200`; cap `width` and `height` in `draw_ascii_chart` (`min(_MAX_CHART_WIDTH, max(1, int(width)))`, `min(_MAX_CHART_HEIGHT, max(2, int(height)))`) and cap `chart_width` in `print_resources_report` (`min(_MAX_CHART_WIDTH, max(20, width))`). Guard extreme-float overflow in `draw_ascii_chart` (non-finite `t_end - t_start`, `t - t_start`, bin averages via scaled summation or finite fallback, `r / (height - 1)` ordering, and non-finite `duration` passed to `_format_elapsed`) and in `_sparkline` (non-finite `hi - lo` via halved scaling).
    5. In both `src/pubrun/report/methods.py::bytes_to_gb` and `src/pubrun/report/diagnostics.py::bytes_to_gb`, return `0.0` when `bytes_val <= 0` (rejecting negative byte counts without raising).
    6. In `src/pubrun/report/diagnostics.py::iter_show_section_jsonl`, exclude `"schema_version"` and `"pubrun_version"` from unpacked `**entry` dicts in `_stream_packages` so untrusted manifest package records cannot spoof the CLI JSONL envelope `schema_version`.
    7. Do not touch `read_resource_series`/`build_resources_payload` tree-series alignment (`EC-36` / `BUG-37`) or `methods.py::generate_report` `"unavailable"` slicing (`EC-33` / `BUG-40`), which belong to sibling plan `jgjmr4`; preserve any sibling edits in `diagnostics.py`, `utils.py`, and `methods.py`. Add behavior tests in `tests/test_report_checks_bugs.py` covering invalid UTF-8 manifests, POSIX FIFO (`os.mkfifo`, skipped on Windows) rejection in `hydrate_manifest_with_report`, `print_report`, `_read_capped_log_lines`, and `iter_show_section_jsonl`, extreme-float `1e308`/`-1e308` inputs to `draw_ascii_chart`, `_sparkline`, and `hydrate_manifest_with_report`, `width=10_000_000` capping, negative `bytes_to_gb` in both modules, and non-spoofable `schema_version` in `iter_show_section_jsonl` + `emit_jsonl`.
  - Execution state: pending

- [ ] E-04 Harden CLI path resolution, `--limit` auto-closeout ordering, broken-pipe handling, `methods -n` validation, `rerun` string validation, lock-only `inspect`/`show` boundaries, and `roots` JSONL precedence in `src/pubrun/__main__.py`, synchronize `docs/cli.md` and `docs/functional_spec.md`, and add regression tests in `tests/test_report_checks_bugs.py`.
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
  - Execution state: pending

### Task group 3: Combined regression and cross-platform type validation

- [ ] E-05 Run targeted `pytest` suites and cross-platform `mypy` checks across all modified modules.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: All targeted regression suites (`tests/test_status_bugs.py`, `tests/test_status.py`, `tests/test_report_checks_bugs.py`, `tests/test_reproducibility_assessment.py`, `tests/test_reports.py`, `tests/test_json_cli_output.py`, `tests/test_structured_read_builders.py`, `tests/test_cli_negative_paths.py`, `tests/test_diag_diff_cli.py`, `tests/test_methods_multi.py`) and all three Continuous Integration (CI) `mypy` platform forms (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) pass with exit code `0`, and `docs/cli.md` / `docs/functional_spec.md` diffs introduce zero em or en dashes.
  - Execution state: pending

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

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/report/reproducibility.py` and pasted `python -m pytest tests/test_report_checks_bugs.py tests/test_reproducibility_assessment.py -v` output listing passing tests for (1) non-list `config.notices`, (2) non-string/blank `notice["code"]` and `notice["message"]` preserving other findings, (3) `assess_manifest_reproducibility` exception fallback emitting `manifest_assessment_failed` with `capture_completeness` status `"gaps"` and `should_fail_strict` returning `True` for `"warn"`, `"mismatch"`, and `"unknown"`, and (4) `_preflight_runtime` handling `"².³"` and a 4301-digit version string as `comparison="unknown"`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/status.py` and pasted `python -m pytest tests/test_status_bugs.py tests/test_status.py -v` output listing passing tests for (1) invalid UTF-8 manifest and lock files across `RunInfo`, `scan_runs`, `can_safely_auto_close_crashed_run`, `close_out_crashed_run`, and `_inspect_run_lock`, (2) non-string `run_id`/`git_commit`/`hostname`/`cwd`/`outcome` across `filter_runs`, `find_run`, table/verbose rendering, `ArrayGroup`, and `clean_runs`, (3) `"²"` and 4301-digit selectors/task IDs in `find_run` and `sort_job_tasks`, (4) `render_short_list(..., display_limit=-1)` raising `ValueError`, (5) `_format_timestamp(True)` returning `"-"` and `_format_elapsed(float("inf"))` returning `"unknown"`, and (6) UTC epoch `0.0` preserved in `_render_summary` and both `clean_runs` age sites.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/report/diagnostics.py src/pubrun/report/utils.py src/pubrun/report/methods.py` and pasted `python -m pytest tests/test_report_checks_bugs.py tests/test_reports.py tests/test_structured_read_builders.py -v` output listing passing tests for (1) invalid UTF-8 manifest handling, (2) POSIX FIFO (`os.mkfifo`) rejection without hanging in `hydrate_manifest_with_report`, `print_report`, `_read_capped_log_lines`, and `iter_show_section_jsonl` (reported as skipped if run on Windows), (3) `1e308`/`-1e308` inputs to `draw_ascii_chart`, `_sparkline`, and `hydrate_manifest_with_report`, (4) `width=10_000_000` capped to `1000`, (5) negative `bytes_to_gb` returning `0.0` in both `methods.py` and `diagnostics.py`, and (6) untrusted package entry `"schema_version"` stripped in `iter_show_section_jsonl` + `emit_jsonl`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/__main__.py docs/cli.md docs/functional_spec.md` (with zero added em/en dashes in the doc hunks) and pasted `python -m pytest tests/test_report_checks_bugs.py tests/test_cli_negative_paths.py tests/test_diag_diff_cli.py tests/test_methods_multi.py tests/test_json_cli_output.py -v` output listing passing tests for (1) `show --dir .` direct `r.run_dir` resolution without false ambiguity, (2) single-root `status --limit 0` and `--limit 1` not closing out unshown crashed runs, (3) `BrokenPipeError` clean exit `0` and silent stderr on text commands (`methods`, `show`, `status`), (4) `methods -n 5` exiting `2`, (5) non-string `rerun_command` exiting `1`, (6) lock-only `inspect --json` emitting `evidence_status == "unavailable"` with `category`/`comparison`/`details`, (7) lock-only `_run_report` clamping future `started_at_utc` to `0d 00:00:00` and preserving epoch `0.0`, and (8) `roots --jsonl` preserving `"state_dir"` and `"schema_version": "1.0"`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted runner output of the full 10-suite `pytest` command and all three `mypy` commands (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) showing exit code `0` (with any Windows-only FIFO test skips explicitly noted), plus a diff check confirming zero added em or en dashes in `docs/cli.md` and `docs/functional_spec.md`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human sets `- Status: approved`):
1. **Open questions gate:** All open questions are resolved (zero open questions). Human approval (`- Status: approved`) is required before executing this plan.
2. **Scope fence:** Declared scope is the ten paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** You MUST paste the actual runner output in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them, and explicitly report any skipped tests (such as POSIX FIFO tests on Windows).
4. **Path-scoped commits:** Commit only changed paths through `aw commit nigkvw -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human directive.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` reports `conforming`: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in direct execution outside a managed lane, run `aw ipd finalize nigkvw`.
