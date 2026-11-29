# IPD: Harden CLI status reproducibility diagnostics and methods edge cases

- Date: 2026-11-28
- Kind: child
- Concern: edge-cases
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/report/reproducibility.py, src/pubrun/status.py, src/pubrun/report/diagnostics.py, src/pubrun/report/methods.py, src/pubrun/report/utils.py, src/pubrun/__main__.py, tests/test_status_bugs.py, tests/test_report_checks_bugs.py
- Item-Dependencies: none
- Status: to-review
- Review-Depth: standard
- Work-Kind: bug
- Priority: high
- Set: a1128-edge
- Order: 5
- Highest E allocated: 05
- Author: Antigravity
- Id: nigkvw

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001
- 2026-11-28 /assess edge-cases (Antigravity): assessed; proposed 5 changes covering CLI, status, reproducibility assessment, diagnostics, and methods edge cases.

## Goal

Eliminate fail-open reproducibility assessment on malformed `config.notices`, uncaught `UnicodeDecodeError` and non-string field crashes on corrupt manifests and lock files, Unicode digit selector crashes, FIFO hangs, broken-pipe noise, process-tree sample drops, and CLI boundary inconsistencies across `status`, `show`, `inspect`, `methods`, `res`, `rerun`, and `roots`.

```mermaid
flowchart TD
    ASSESS[assess_manifest_reproducibility] --> PARSE{Valid notices list and string codes?}
    PARSE -->|Yes| EVAL[Evaluate all 7 categories and keep findings]
    PARSE -->|Malformed entry| COERCE[Skip non-dict notices; coerce non-string code to config_notice]
    COERCE --> EVAL
    EVAL --> EXC{Unexpected assessment exception?}
    EXC -->|Yes| FAILCLOSED[Emit material WARN finding manifest_assessment_failed]
    EXC -->|No| RETURN[Return structured assessment]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item covers one focused change and its matching `V-*` item verifies concrete pasted evidence. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Reproducibility and status boundary hardening

- [ ] E-01 Harden `reproducibility.py` against malformed `config.notices`, fail-open fallback assessment, and Unicode/huge-digit Python version strings in `src/pubrun/report/reproducibility.py`.
  - Depends on: none
  - Expected outcome: `_assess_capture_completeness` verifies `isinstance(notices, list)` and coerces non-string `notice["code"]` to `"config_notice"`; `assess_manifest_reproducibility`'s exception fallback emits a material `WARN` finding (`manifest_assessment_failed`) so `should_fail_strict` / `--strict` / `--fail-on` fails closed; and `_preflight_runtime` uses `re.ASCII` and catches `ValueError` around `int()`.
  - Execution state: pending

- [ ] E-02 Harden UTF-8 decoding, `RunInfo` field types, selector digit parsing, limits, and timestamp boundaries in `src/pubrun/status.py`.
  - Depends on: none
  - Expected outcome: All manifest and lock readers (`RunInfo.load_manifest`, `_load_from_manifest`, `_load_from_lock`, `can_safely_auto_close_crashed_run`, `close_out_crashed_run`, `_inspect_run_lock`) catch `(OSError, json.JSONDecodeError, UnicodeDecodeError)`; `RunInfo` enforces `isinstance(..., str)` on `run_id`, `git_commit`, `hostname` (unwrapping plain dict where applicable), and `cwd`; `find_run` and `sort_job_tasks` require `isascii() and isdigit()` with `try/except ValueError`; `render_short_list` validates `display_limit` via `_validate_limit`; `_format_timestamp` rejects `bool`; and `_render_summary`/`clean_runs` check `is not None` so epoch `0.0` is preserved.
  - Execution state: pending

### Task group 2: Diagnostics, hydration, methods, and CLI boundaries

- [ ] E-03 Harden diagnostics, hydration, and methods edge cases in `src/pubrun/report/diagnostics.py`, `src/pubrun/report/utils.py`, and `src/pubrun/report/methods.py`.
  - Depends on: none
  - Expected outcome: `diagnostics.py` and `utils.py` catch `UnicodeDecodeError`/`OSError` and verify `stat.S_ISREG` before opening `meta_ref` and log files (preventing FIFO hangs); `build_resources_payload` and `print_resources_report` preserve per-timestamp alignment so one missing `tree_rss_bytes`/`tree_cpu_percent` sample does not drop all process-tree samples; `draw_ascii_chart` and `hydrate_manifest_with_report` guard extreme-float subtraction overflow, cap `chart_width`, and reject negative `bytes_to_gb`; `iter_show_section_jsonl` prevents untrusted `**entry` from overriding `schema_version`; and `methods.generate_report` preserves `"unavailable"` and `"unknown"` without slicing `"unavailable"` to `"unavaila"`.
  - Execution state: pending

- [ ] E-04 Harden CLI path resolution, `--limit` ordering, broken-pipe handling, and subcommand input validation in `src/pubrun/__main__.py`.
  - Depends on: none
  - Expected outcome: `_run_report_multi` and `main` resolve already-scanned `r.run_dir` directly instead of re-routing through fuzzy `find_run`; single-root `_run_status` applies `--limit` before auto-closing crashed runs (never mutating disk on `--limit 0`) and guards `OSError`/`UnicodeDecodeError`; CLI entrypoints handle `BrokenPipeError` cleanly with `_neutralize_broken_stdout`; `_run_methods` validates/rejects `-n/--limit` without `--all`; `_run_rerun` checks `isinstance(rerun_cmd, str)` before non-preflight printing; lock-only `_run_inspect --json` emits valid `reproducibility` finding keys (`evidence_status="unavailable"`, `category`, `comparison`, `details`); lock-only `_run_report` clamps negative clock-skew elapsed time to `0`; and `_run_roots` places `"state_dir"` after `**entry`.
  - Execution state: pending

### Task group 3: Behavior-based regression tests and validation

- [ ] E-05 Add behavior-based regression tests in `tests/test_status_bugs.py` and `tests/test_report_checks_bugs.py` and run targeted `pytest` and `mypy`.
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: Regression tests verify every CLI, status, reproducibility, diagnostics, and methods edge case and pass alongside existing suites and `mypy`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Wave 2 JSON/JSONL read commands route through `src/pubrun/report/json_output.py` (`emit_json`, `emit_jsonl`, `_neutralize_broken_stdout`).
- `tests/test_reports.py` checks `"unavaila" in result`, which remains satisfied by `"unavailable"`.
- Tests exercise real functions and CLI invocations and assert observable outputs and exit codes; no code-pinning tests.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| EC-30 | High | Low (functionality) | QA / Security Engineer | `src/pubrun/report/reproducibility.py` (`_assess_capture_completeness`, `_finding_action_priority`, `assess_manifest_reproducibility`): non-list `config.notices` or non-string `notice["code"]` triggers the broad `except Exception` fallback, discarding all findings and making `should_fail_strict` / `--strict` fail open (exit 0). |
| EC-31 | High | Low (functionality) | QA Engineer | `src/pubrun/status.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/__main__.py`: manifest and lock readers catch `(OSError, json.JSONDecodeError)` but not `UnicodeDecodeError` (`ValueError`), crashing `status`, `clean`, `methods --all`, and `diagnostics` on invalid UTF-8 bytes. |
| EC-32 | High | Low (functionality) | QA Engineer | `src/pubrun/status.py` (`RunInfo._load_from_manifest`, `_load_from_lock`, `_enrich_from_manifest`): non-string `run_id`, `git_commit`, or `hostname` in corrupt manifests/locks poison `RunInfo` and crash `filter_runs`, `find_run`, table/verbose rendering, `clean_runs`, and `ArrayGroup`. |
| EC-33 | Medium | Low (usability) | QA Engineer | `src/pubrun/report/methods.py` (`generate_report`): slices `"unavailable"` (`len >= 8`) to `"unavaila"` on every non-Git Python run. |
| EC-34 | Medium | Low (functionality) | QA Engineer | `src/pubrun/status.py` (`find_run`, `sort_job_tasks`) and `src/pubrun/report/reproducibility.py` (`_preflight_runtime`): `str.isdigit()` and `\d` accept Unicode superscripts (`"²"`) and >4300-digit strings, crashing `int()` with `ValueError`. |
| EC-35 | Medium | Low (functionality) | QA Engineer | `src/pubrun/__main__.py` (`_run_report_multi`, `main`): re-routes already-resolved `str(r.run_dir)` through fuzzy `find_run`, causing false `AmbiguousRunSelectorError` under `--dir .` and O(N^2) lookups. |
| EC-36 | Medium | Medium (functionality) | QA Engineer | `src/pubrun/report/diagnostics.py` (`read_resource_series`, `build_resources_payload`, `print_resources_report`): one missing `tree_rss_bytes`/`tree_cpu_percent` sample in `events.jsonl` misaligns lengths and silently drops all process-tree samples from JSON/JSONL and plots. |
| EC-37 | Medium | Low (functionality) | QA Engineer | `src/pubrun/__main__.py` (`_run_status`, `_run_methods`, `_run_rerun`, `_run_inspect`, CLI emitters): single-root `_run_status` auto-closes crashed runs before `--limit` (mutating disk on `--limit 0`); non-wave2 JSON and text commands crash or emit error noise on `BrokenPipeError`; `methods -n` ignores `--limit` without `--all`. |
| EC-38 | Medium | Low (security) | Security / QA Engineer | `src/pubrun/report/utils.py` (`hydrate_manifest_with_report`) and `src/pubrun/report/diagnostics.py` (`print_report`, `_read_capped_log_lines`, `iter_show_section_jsonl`): missing `stat.S_ISREG` checks before opening `meta_ref` and log files allow FIFO hangs. |
| EC-39 | Low-Medium | Low (functionality) | QA Engineer | `src/pubrun/__main__.py` (`_run_rerun`, `_run_inspect`): non-preflight `rerun` prints Python repr on non-string `rerun_command`; lock-only `inspect --json` emits out-of-taxonomy `evidence_status: "missing"` without `category`/`comparison`/`details`. |
| EC-40 | Low | Low (functionality) | QA Engineer | `src/pubrun/status.py` (`render_short_list`): negative `display_limit=-1` slices `items[:-1]` instead of raising `ValueError`. |
| EC-41 | Low | Low (functionality) | QA Engineer | Numeric/timestamp/width boundaries: `_format_timestamp` accepts `bool`; lock-only `_run_report` formats negative clock-skew elapsed as `"-1d 23:59:55"`; `draw_ascii_chart`/`hydrate_manifest_with_report` overflow on `1e308 - (-1e308)`; unbounded `--width` OOMs; truthiness drops epoch `0.0`; negative `bytes_to_gb`. |
| EC-42 | Low | Low (security) | Security / QA Engineer | `src/pubrun/report/diagnostics.py` (`iter_show_section_jsonl`) and `src/pubrun/__main__.py` (`_run_roots`): untrusted `**entry` unpacking can spoof CLI JSONL envelope `schema_version` or `state_dir`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/report/reproducibility.py`:** Validate `isinstance(notices, list)` and coerce non-string `notice["code"]` to `"config_notice"` in `_assess_capture_completeness`; guard `isinstance(code, str)` in `_finding_action_priority`; emit a material `WARN` finding (`code="manifest_assessment_failed"`) in `assess_manifest_reproducibility`'s exception fallback; and add `re.ASCII` plus `try/except ValueError` on `int()` in `_preflight_runtime`.
2. **`src/pubrun/status.py`:** Expand manifest/lock exception handlers to catch `(OSError, json.JSONDecodeError, UnicodeDecodeError)` (or `ValueError`). Coerce/validate `RunInfo` string fields (`run_id`, `git_commit`, `hostname`, `cwd`) to `Optional[str]` (unwrapping plain dict for `hostname`). Guard `sel.isascii() and sel.isdigit()` with `try/except ValueError` in `find_run` and `sort_job_tasks`. Call `_validate_limit(display_limit)` in `render_short_list`. Reject `isinstance(epoch, bool)` in `_format_timestamp` and check `is not None` for epoch `0.0` in `_render_summary` and `clean_runs`.
3. **`src/pubrun/report/diagnostics.py`, `src/pubrun/report/utils.py`, `src/pubrun/report/methods.py`:** Add `UnicodeDecodeError`/`OSError` and `stat.S_ISREG` guards before opening `meta_ref` and log files. Keep an aligned per-sample tree series (preserving existing float-only `read_resource_series` contract or adding aligned parallel storage) so one missing tree metric only omits that single sample in `build_resources_payload` and `print_resources_report`. Guard finite float subtraction in `draw_ascii_chart` and `hydrate_manifest_with_report`, cap `chart_width` (e.g. `<= 1000`), reject negative `bytes_to_gb`, strip/exclude `schema_version` from unpacked `**entry` in `iter_show_section_jsonl`, and do not slice `"unknown"`/`"unavailable"` in `methods.generate_report`.
4. **`src/pubrun/__main__.py`:** Resolve manifest paths directly from `r.run_dir` in `_run_report_multi` and `main`. Defer single-root crashed-run auto-closeout until after `limit` slicing (skipping on `limit == 0`) and wrap in `try/except (OSError, UnicodeDecodeError, ValueError)`. Catch `BrokenPipeError` cleanly at the CLI dispatch/output boundary and call `_neutralize_broken_stdout`. Validate `-n/--limit` in `_run_methods` (reject when `--all` is omitted, matching `bundle`). Move `isinstance(rerun_cmd, str)` ahead of `if not preflight:` in `_run_rerun`. Align lock-only `inspect --json` finding with `evidence_status="unavailable"` and `category`/`comparison`/`details`. Clamp negative lock-only elapsed time to `0.0`. Place `"state_dir": str(reg_dir)` after `**entry` in `_run_roots`.
5. **`tests/test_status_bugs.py` & `tests/test_report_checks_bugs.py`:** Add targeted regression tests covering every defect above.

## Deferred / out of scope (with reason)

None.

## Scope check

- Over-scope: none.
- Under-scope: none for this subsystem.

## Required tests / validation

Run `python -m pytest tests/test_status_bugs.py tests/test_status.py tests/test_report_checks_bugs.py tests/test_reproducibility_assessment.py tests/test_reports.py tests/test_json_cli_output.py tests/test_structured_read_builders.py tests/test_cli_negative_paths.py` and `mypy src/pubrun/report/reproducibility.py src/pubrun/status.py src/pubrun/report/diagnostics.py src/pubrun/report/methods.py src/pubrun/report/utils.py src/pubrun/__main__.py`.

## Spec / documentation sync

N/A: changes align CLI and reporting behavior with existing fail-closed and schema contracts in `docs/cli.md` and `docs/architecture.md`.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/report/reproducibility.py` and pasted `pytest` output confirming malformed `config.notices` preserves other findings, exception fallback emits `manifest_assessment_failed` so `should_fail_strict` returns `True`, and Unicode/huge-digit Python version strings do not abort `_preflight_runtime`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/status.py` and pasted `pytest` output confirming invalid UTF-8 manifests/locks, non-string `RunInfo` fields, `"²"` / 4301-digit selectors, `display_limit=-1`, `bool` timestamps, and epoch `0.0` are handled cleanly.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff` for `diagnostics.py`, `utils.py`, and `methods.py`, plus pasted `pytest` output confirming `S_ISREG` guards, per-sample tree alignment, finite chart/hydration bounds, non-spoofable `schema_version`, and `"unavailable"` preservation in `methods`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/__main__.py` and pasted `pytest` output confirming direct `r.run_dir` resolution under `--dir .`, `--limit 0` non-mutation, `BrokenPipeError` clean exit, `methods -n` validation, `rerun` string check, lock-only `inspect --json` schema, clamped negative elapsed, and `roots` `state_dir` precedence.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted `pytest` and `mypy` runner output across all targeted suites and modules showing exit code 0.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`) and resolution of all blocking open questions are required before executing this plan. Stay within the declared `- Scope-Paths:` fence (any out-of-scope edit must be justified via `--scope-reason` and any unmodified declared path via `--scope-ack`), commit only changed paths through `aw commit <plan> -- <paths>`, and never push without an explicit human directive. You MUST paste the actual runner output for every `V-*` item (never claim tests passed without running them). After every `E-*` is `performed` and every `V-*` is `pass`, complete the lifecycle transition to `.aw/records/plans/executed/` via `aw ipd finalize` when executing directly (or leave finalization to the runner when executing in an automated lane).
