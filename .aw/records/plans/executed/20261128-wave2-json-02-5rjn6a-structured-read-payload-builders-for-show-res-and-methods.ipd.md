# IPD: Structured read payload builders for show, res, and methods

- Date: 2026-11-28
- Kind: child
- Concern: Three of the seven pubrun Command-Line Interface (CLI) read commands (`show`, `res`/`cpu`/`mem`, and `methods`) currently render only human text through `src/pubrun/report/diagnostics.py::print_report`, `src/pubrun/report/diagnostics.py::print_resources_report`, and `src/pubrun/report/methods.py::generate_report` / `generate_report_multi`, with no pure data builders separating structured payloads from terminal formatting and warnings.
- Scope: Add pure, unit-testable structured payload and JSON Lines (JSONL) record builders to `src/pubrun/report/diagnostics.py` (`build_show_payload`, `iter_show_section_jsonl`, `build_resources_payload`, `iter_resources_jsonl`) and `src/pubrun/report/methods.py` (`build_methods_payload`) that preserve existing human text output unchanged and return warnings separately for Standard Error (`stderr`) routing; add comprehensive unit tests in `tests/test_structured_read_builders.py`.
- Scope-Paths: src/pubrun/report/diagnostics.py, src/pubrun/report/methods.py, tests/test_structured_read_builders.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Short-Description: Add structured JSON and JSONL payload builders to pubrun.report.diagnostics and pubrun.report.methods with unit tests
- Work-Kind: feature
- Priority: medium
- From-Backlog: w5gpy9
- Set: wave2-json
- Order: 2
- Highest E allocated: 04
- Author: Antigravity
- Id: 5rjn6a

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 5rjn6a verified (set wave2-json, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006
- 2026-11-28 to-review (Antigravity): Authored review-ready child plan 02 for Set wave2-json from backlog item w5gpy9.
- 2026-11-28 draft (Antigravity): created.

## Goal

Extract pure, deterministic structured payload and record-stream builders for `show`, `res`/`cpu`/`mem`, and `methods` so Order 03 (`27ret4`) can emit strict JavaScript Object Notation (JSON) and JSONL on Standard Output (`stdout`) while routing all warnings and notices to `stderr`, without altering existing text rendering.

### Structured builder architecture

The diagram below maps the five structured diagnostics builders (`src/pubrun/report/diagnostics.py`) and the methods builder (`src/pubrun/report/methods.py`) to the payloads, JSONL record streams, and separate warning lists they return.

```mermaid
erDiagram
    DIAGNOSTICS ||--o{ SHOW_PAYLOAD : "build_show_payload"
    DIAGNOSTICS ||--o{ LOCK_ONLY_LOGS_PAYLOAD : "build_lock_only_logs_payload"
    DIAGNOSTICS ||--o{ SHOW_JSONL_RECORD : "iter_show_section_jsonl"
    DIAGNOSTICS ||--o{ RESOURCES_PAYLOAD : "build_resources_payload"
    DIAGNOSTICS ||--o{ RESOURCES_JSONL_RECORD : "iter_resources_jsonl"
    METHODS ||--o{ METHODS_PAYLOAD : "build_methods_payload"
    SHOW_PAYLOAD ||--|| WARNINGS_LIST : "returns_with"
    LOCK_ONLY_LOGS_PAYLOAD ||--|| WARNINGS_LIST : "returns_with"
    SHOW_JSONL_RECORD ||--|| WARNINGS_LIST : "returns_with"
    RESOURCES_PAYLOAD ||--|| WARNINGS_LIST : "returns_with"
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Diagnostics structured builders (`show` and `res`)

- [x] E-01 Add structured `show` and `res` payload and JSONL builders to `src/pubrun/report/diagnostics.py` without changing the observable output of `print_report` or `print_resources_report`:
  - Define constant `MAX_JSON_LOG_BYTES = 10 * 1024 * 1024` (10 mebibytes (MiB) per log stream) to bound in-memory `show logs --json` payloads while keeping `--jsonl` unbounded and O(1) memory.
  - Add `build_show_payload(manifest_path: str, depth: str = "standard", section: Optional[str] = None) -> Tuple[Dict[str, Any], List[str]]`:
    - Validate `depth in ("basic", "standard", "deep")`; raise `DiagnosticsError(f"Unknown depth '{depth}'. Valid depths: basic, standard, deep.", exit_code=2)` otherwise.
    - Validate `section` against `SHOW_SECTIONS` (`("logs", "env", "packages")`); raise `DiagnosticsError(..., exit_code=2)` on unknown section, matching `print_report`.
    - Load `manifest.json` (raising `DiagnosticsError` with exit code `1` on missing file or invalid JSON, matching `print_report`) and hydrate via `hydrate_manifest_with_report(manifest_path, manifest)`.
    - Collect hydration warnings plus any `config.notices` strings into an order-preserving deduplicated `warnings: List[str]` list returned as the second tuple element (never printing to `stdout`).
    - Compute `run_id` (`_as_dict(manifest.get("run")).get("run_id")`) and `run_dir = str(Path(manifest_path).parent)`.
    - When `section == "logs"`: read `stdout.log` and `stderr.log` in binary mode up to `MAX_JSON_LOG_BYTES + 1` bytes per stream (raising `DiagnosticsError(..., exit_code=1)` on `OSError`, matching `print_report`), decode the first `MAX_JSON_LOG_BYTES` bytes as UTF-8 with `errors="replace"`, and split lines while stripping only trailing `\r`/`\n` (`rstrip("\r\n")` / `splitlines()`, preserving leading indentation); return `mode: "section"`, `section: "logs"`, `run_id`, `run_dir`, `has_stdout`, `has_stderr`, `stdout` (`List[str]`), `stderr` (`List[str]`), and `truncated` (`bool`). If either stream exceeds `MAX_JSON_LOG_BYTES`, set `truncated = True` and append a warning recommending `--jsonl` for full streaming. If neither log file exists, append the existing console-capture hint to `warnings`.
    - When `section == "env"`: return `mode: "section"`, `section: "env"`, `run_id`, `run_dir`, `capture_state` (`_as_dict(manifest.get("environment")).get("capture_state")`), and `variables` (`_as_dict_list(env_sec.get("variables"))`).
    - When `section == "packages"`: return `mode: "section"`, `section: "packages"`, `run_id`, `run_dir`, `capture_state` (`_as_dict(manifest.get("packages")).get("capture_state")`), `records` (`_as_dict_list(pkg_sec.get("records"))`), and `unresolved` (`_as_dict_list(pkg_sec.get("unresolved"))`).
    - When `section is None` (full run report): return `mode: "run"`, `depth`, `run_id`, `run_dir`, `manifest_path: str(manifest_path)`, `manifest` (hydrated dict), `parent_metadata` (`hydration_report.to_dict()` when available else `None`), `failed_sections` (sorted list of `{"section": name, "detail": detail}`), `warnings` (copy of deduplicated warnings), `events_summary` (`{"present": bool, "total_events": int, "skipped_lines": int, "truncated": bool, "samples": List[Dict[str, Any]]}` computed via an O(1)-memory bounded scan of `events.jsonl` keeping oldest 10 + newest 10 events when `total_events > 20`, returning `present: False, total_events: 0, skipped_lines: 0, truncated: False, samples: []` when `events.jsonl` is absent, and appending a warning to `warnings` when `skipped_lines > 0` or `events.jsonl` is unreadable), `reproducibility` (for `depth in ("standard", "deep")`, lazily importing `pubrun.report.reproducibility.assess_run` and passing `current_hostname` inside a defensive `try/except`, matching `print_report` without importing `pubrun.report.checks`, else `None` for `"basic"`), and `resolved_config` (loaded from `config.resolved.json` when `depth == "deep"` and readable JSON dict, else `None`).
  - Add `build_lock_only_logs_payload(run_dir: Path, run_id: Optional[str] = None) -> Tuple[Dict[str, Any], List[str]]` and `iter_show_section_jsonl(manifest_path: Optional[str], section: str, *, run_dir: Optional[Path] = None, run_id: Optional[str] = None) -> Tuple[Iterator[Dict[str, Any]], List[str]]`:
    - `build_lock_only_logs_payload`: resolve `run_id` from `.pubrun.lock` on a best-effort basis when `run_id is None`, reuse the exact binary byte-capped reader and return schema of `build_show_payload(..., section="logs")` (`mode: "section"`, `section: "logs"`, `run_id`, `run_dir: str(run_dir)`, `has_stdout`, `has_stderr`, `stdout`, `stderr`, `truncated`), and append the console-capture hint to `warnings` when neither log exists.
    - `iter_show_section_jsonl`: eagerly validate `section` (raising `DiagnosticsError(..., exit_code=2)` if unknown), eagerly require `manifest_path` for `env`/`packages` (raising `DiagnosticsError(..., exit_code=1)` when absent), eagerly load/hydrate the manifest and check log file existence so `warnings` is fully populated BEFORE returning `(iterator, warnings)` (allowing callers to flush `warnings` to `stderr` before streaming records).
    - Support `section == "logs"` for both finalized runs (`manifest_path`) and lock-only running or crashed runs (`run_dir`), streaming `stdout.log` then `stderr.log` line-by-line inside `with open(..., encoding="utf-8", errors="replace")` blocks in O(1) memory with `line.rstrip("\r\n")` (preserving leading indentation) and fields `section: "logs"`, `run_id`, `run_dir`, `stream` (`"stdout"` or `"stderr"`), `line_number` (1-based per stream), and `line`.
    - Support `section == "env"` yielding one dict per environment variable (`section: "env"`, `run_id`, `run_dir`, `name`, `value`).
    - Support `section == "packages"` yielding one dict per package record (`{**entry, "section": "packages", "run_id": run_id, "run_dir": run_dir_str, "record_type": "package"}`) followed by unresolved entries (`{**entry, "section": "packages", "run_id": run_id, "run_dir": run_dir_str, "record_type": "unresolved"}`) so fixed metadata keys cannot be clobbered by entry keys.
  - Add `build_resources_payload(manifest_path: str, *, last: Optional[str] = None, metric: str = "all") -> Tuple[Dict[str, Any], List[str]]` and `iter_resources_jsonl(payload: Dict[str, Any]) -> Iterator[Dict[str, Any]]`:
    - Validate `last` via `parse_duration(last)` (raising `DiagnosticsError(f"Invalid duration for --last: {e}")` with exit code `1`, matching `print_resources_report`).
    - Validate `metric in ("all", "cpu", "mem")` (raising `DiagnosticsError(..., exit_code=2)` otherwise).
    - Load and hydrate `manifest.json` via `hydrate_manifest(manifest_path, manifest)`, collecting deduplicated `warnings` to return separately.
    - Reuse `read_resource_series(events_path)` and `_series_stats(...)` to compute full-run `summary` (matching `print_resources_report`, with `{"peak": float, "avg": Optional[float], "min": Optional[float]}` stat dicts falling back to manifest peaks with `avg: None, min: None` when no per-sample series exists):
      - `metric == "mem"`: `rss_main_bytes`, `end_rss_bytes`.
      - `metric == "cpu"`: `cpu_main_percent`.
      - `metric == "all"`: `rss_main_bytes`, `end_rss_bytes`, `cpu_main_percent`, `rss_tree_bytes`, `cpu_tree_percent`, `system_memory`, `load_average`, `system_iowait_pct`, `io_counters`.
    - Build time-windowed `samples` (filtering by `cutoff_time = timestamps[-1] - last_seconds` when `last` is provided, and finite numbers) with exact keys per sample: `"timestamp_utc"`, plus `"rss_bytes"` (and `"tree_rss_bytes"` only when `len(tree_rss) == len(timestamps)` and `metric in ("mem", "all")`) and `"cpu_percent"` (and `"tree_cpu_percent"` only when `len(tree_cpu) == len(timestamps)` and `metric in ("cpu", "all")`), matching `print_resources_report`'s alignment guard.
    - Include `run_id`, `run_dir`, `script`, `status`, `metric`, `scope`, `last`, `events_file_present`, `summary`, `sample_count`, and `samples`.
    - If `events.jsonl` is absent or yields zero samples, append a clear diagnostic notice to `warnings` (for `stderr`) while returning `sample_count: 0` and `samples: []`.
    - `iter_resources_jsonl(payload)` yields one flat record per sample carrying `run_id`, `run_dir`, `metric`, `scope`, and the sample fields (`{**sample, "run_id": ..., "run_dir": ..., "metric": ..., "scope": ...}`).
  - Depends on: none
  - Expected outcome: `src/pubrun/report/diagnostics.py` exposes all five builders (`build_show_payload`, `build_lock_only_logs_payload`, `iter_show_section_jsonl`, `build_resources_payload`, `iter_resources_jsonl`) with complete type annotations for three-platform `mypy` and zero changes to existing `print_report` / `print_resources_report` output.
  - Execution state: performed

### Task group 2: Methods structured builder

- [x] E-02 Add `build_methods_payload(...)` to `src/pubrun/report/methods.py` without changing `generate_report` or `generate_report_multi` text output:
  - Signature: `build_methods_payload(manifests: List[Dict[str, Any]], format_type: str = "markdown", *, run_refs: Optional[List[Dict[str, Any]]] = None, aggregate: bool = False, skipped_count: int = 0, warnings: Optional[List[str]] = None) -> Dict[str, Any]`.
  - Raise `ValueError` if `manifests` is empty or `format_type not in ("markdown", "latex")`.
  - Compute `is_aggregate = bool(aggregate or len(manifests) > 1)`.
  - Compute `text` via `generate_report_multi(manifests, format_type)` when `is_aggregate` is `True` and `generate_report(manifests[0], format_type)` otherwise.
  - Compute `variance: Dict[str, List[str]]` across `_VARIANCE_FIELDS` whenever `len(manifests) > 1` (mapping field label to sorted distinct values only for fields with `> 1` distinct value; `{}` for single or homogeneous runs).
  - Compute `failed_sections: List[str]` (sorted union of `_failed_sections(m)` across `manifests`).
  - Return a dictionary with keys: `mode` (`"aggregate"` if `is_aggregate` else `"single"`), `format` (`format_type`), `run_count` (`len(manifests)`), `skipped_count` (`int(skipped_count)`), `runs` (`[dict(r) for r in run_refs]` when `run_refs` is provided else `[]`), `text`, `variance`, `failed_sections`, and `warnings` (`list(warnings or [])`).
  - Depends on: none
  - Expected outcome: `src/pubrun/report/methods.py::build_methods_payload` returns complete structured single-run and aggregate methods payloads deterministically with zero changes to `generate_report` / `generate_report_multi`.
  - Execution state: performed

### Task group 3: Unit tests and targeted validation

- [x] E-03 Create `tests/test_structured_read_builders.py` covering observable behavior of all new builders:
  - `build_show_payload`:
    - Tests `"basic"`, `"standard"`, and `"deep"` depths (verifying `reproducibility` is `None` in `"basic"` and populated in `"standard"`/`"deep"` without importing `pubrun.report.checks`, and `resolved_config` is populated in `"deep"`), plus invalid `depth` raising `DiagnosticsError` with `exit_code == 2`.
    - Tests `events_summary` when `events.jsonl` is absent (`present=False`, `samples=[]`), when `> 20` events exist (oldest 10 + newest 10, `total_events`, `truncated=True`), and when corrupt lines exist (`skipped_lines > 0` plus warning in `warnings`).
    - Tests sections `"env"`, `"packages"` (including `unresolved`), and `"logs"` (present with leading indentation preserved, missing with stderr-routable hint in `warnings`, and over-cap binary byte truncation with `MAX_JSON_LOG_BYTES` monkeypatched to a small threshold including multi-byte UTF-8 boundary safety).
    - Tests hydration warnings and `config.notices` returned deduplicated in `warnings` without printing to `stdout`.
    - Tests unknown section raises `DiagnosticsError` with `exit_code == 2`, and corrupt/missing manifest raises `DiagnosticsError` with `exit_code == 1`.
  - `iter_show_section_jsonl` and `build_lock_only_logs_payload`:
    - Tests O(1) line-by-line streaming of `stdout.log` and `stderr.log` (preserving leading indentation) on finalized and lock-only runs (including `.pubrun.lock` `run_id` fallback and eager `warnings` population before iterating the returned generator), plus `env` and `packages` (records + unresolved, including metadata-key collision resistance) streaming, and `DiagnosticsError(exit_code=1)` when `manifest_path is None` for `env`/`packages`.
  - `build_resources_payload` and `iter_resources_jsonl`:
    - Tests `metric="all"`, `"cpu"`, and `"mem"` summary and sample scoping, `--last` window filtering (full-run `summary` vs windowed `samples`), manifest peak fallback when `events.jsonl` has no samples, aligned vs partial/misaligned process-tree Resident Set Size (RSS) and Central Processing Unit (CPU) series, non-finite sample filtering, missing/empty `events.jsonl` returning `sample_count == 0` with notice in `warnings`, invalid `--last` raising `DiagnosticsError(exit_code=1)`, and invalid `metric` raising `DiagnosticsError(exit_code=2)`.
  - `build_methods_payload`:
    - Tests single-run Markdown and LaTeX, aggregate homogeneous vs heterogeneous runs (`variance` populated only when fields differ), `len(manifests) > 1` with `aggregate=False` still setting `mode == "aggregate"`, `aggregate=True` with 1 manifest setting `mode == "aggregate"` with single-run text parity, `failed_sections`, `skipped_count`, `warnings` / `run_refs` copy isolation, and `ValueError` on empty manifests or unsupported format.
  - Depends on: E-01, E-02
  - Expected outcome: All unit tests in `tests/test_structured_read_builders.py` pass with zero failures and zero skips.
  - Execution state: performed

- [x] E-04 Run targeted pytest and three-platform `mypy` (`linux`, `win32`, `darwin`) validation covering new and existing diagnostics/methods tests.
  - Depends on: E-03
  - Expected outcome: All targeted test suites and three-platform `mypy` checks pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/report/diagnostics.py` defines `SHOW_SECTIONS = ("logs", "env", "packages")`, `DiagnosticsError(message, exit_code=1)`, `parse_duration`, `read_resource_series`, `_series_stats`, `_as_dict`, `_as_dict_list`, `_section_status`, `_section_detail`, `_bound_text`, `print_report`, and `print_resources_report`.
- `src/pubrun/report/methods.py` defines `generate_report`, `generate_report_multi`, `_VARIANCE_FIELDS`, and `_failed_sections`.
- `tests/test_show_sections.py`, `tests/test_methods_multi.py`, `tests/test_diagnostics_seams.py`, `tests/test_reports.py`, and `tests/test_templates.py` pin existing text behavior for `show`, `res`/`cpu`/`mem`, and `methods`.
- `AGENTS.md` forbids code-pinning tests (`inspect`/`ast`/regex on production source) and requires observable behavior assertions.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `BLD-01` | memory-safety; large-logs | Medium | Low (`bounded-read`) | Systems Engineer | Capping `show logs --json` at `MAX_JSON_LOG_BYTES` with an explicit `truncated` flag while streaming `show logs --jsonl` line-by-line prevents Out-of-Memory (OOM) failures on large console logs. |
| `BLD-02` | stream-hygiene; reuse | Medium | Low (`tuple-return`) | Architect | Returning `(payload, warnings)` from `build_show_payload` and `build_resources_payload` lets the CLI route every hydration warning and config notice to `stderr` while keeping `stdout` strictly RFC 8259 JSON/JSONL. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/report/diagnostics.py`): Add `MAX_JSON_LOG_BYTES`, `build_show_payload`, `build_lock_only_logs_payload`, `iter_show_section_jsonl`, `build_resources_payload`, and `iter_resources_jsonl`.
2. `E-02` (`src/pubrun/report/methods.py`): Add `build_methods_payload`.
3. `E-03` (`tests/test_structured_read_builders.py`): Add unit tests exercising all builders, edge cases, and error paths.
4. `E-04`: Run targeted `pytest` and three-platform `mypy` (`linux`, `win32`, `darwin`).

## Deferred / out of scope (with reason)

- Shared JSON/JSONL envelope wrapping (`schema_version`, `pubrun_version`) and RFC 8259 serialization live in child `hr8zi7` (Order 01).
  - Carrier: hr8zi7
- Wiring `--json` and `--jsonl` flags into `src/pubrun/__main__.py` lives in child `27ret4` (Order 03).
  - Carrier: 27ret4
- Documentation updates and whole-Set verification live in child `faez0s` (Order 04).
  - Carrier: faez0s

## Scope check

- Over-scope: none. Every change builds structured payloads for `show`, `res`/`cpu`/`mem`, and `methods` without altering existing text formatting.
- Under-scope: none. Every mode of `show` (full depths, `logs`/`env`/`packages`, lock-only logs), `res`/`cpu`/`mem` (`all`/`cpu`/`mem`, `--last`, tree scope), and `methods` (single and `--all`) is covered.

## Required tests / validation

1. `python3 -m pytest tests/test_structured_read_builders.py tests/test_show_sections.py tests/test_methods_multi.py tests/test_diagnostics_seams.py tests/test_reports.py tests/test_templates.py -v`
2. `python3 -m mypy src/pubrun/report/diagnostics.py src/pubrun/report/methods.py && python3 -m mypy --platform win32 src/pubrun/report/diagnostics.py src/pubrun/report/methods.py && python3 -m mypy --platform darwin src/pubrun/report/diagnostics.py src/pubrun/report/methods.py`

## Spec / documentation sync

N/A for Order 02; documentation sync is owned by child `faez0s` (Order 04).

## Open questions

None. All existing manifest fields, section names, `DiagnosticsError` exit codes, resource series helpers, and variance field definitions are verified in `src/pubrun/report/diagnostics.py` and `src/pubrun/report/methods.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `python3 -m mypy src/pubrun/report/diagnostics.py` output with 0 errors and pasted `python3 -m pytest tests/test_structured_read_builders.py tests/test_show_sections.py tests/test_diagnostics_seams.py -v` output confirming all `show` and `res` builder tests and existing diagnostics regressions pass with zero failures and zero skips.
  - Observed evidence: `python3 -m mypy src/pubrun/report/diagnostics.py` -> `Success: no issues found in 1 source file` (exit `0`); `python3 -m pytest tests/test_structured_read_builders.py tests/test_show_sections.py tests/test_diagnostics_seams.py -v` -> `collected 59 items ... 59 passed in 2.50s` (exit `0`, 0 failed, 0 skipped).
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `python3 -m mypy src/pubrun/report/methods.py` output with 0 errors and pasted `python3 -m pytest tests/test_structured_read_builders.py tests/test_methods_multi.py tests/test_reports.py tests/test_templates.py -v` output confirming all `methods` builder tests and existing methods/template regressions pass with zero failures and zero skips.
  - Observed evidence: `python3 -m mypy src/pubrun/report/methods.py` -> `Success: no issues found in 1 source file` (exit `0`); `python3 -m pytest tests/test_structured_read_builders.py tests/test_methods_multi.py tests/test_reports.py tests/test_templates.py -v` -> `collected 170 items ... 170 passed in 1.82s` (exit `0`, 0 failed, 0 skipped).
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `python3 -m pytest tests/test_structured_read_builders.py -v` output showing zero failures and zero skips.
  - Observed evidence: `python3 -m pytest tests/test_structured_read_builders.py -v` -> `collected 22 items ... 22 passed in 0.21s` (exit `0`, 0 failed, 0 skipped).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted outputs from both commands in `## Required tests / validation` (`pytest` across all six test modules and three-platform `mypy` on `linux`, `win32`, and `darwin` for `src/pubrun/report/diagnostics.py` and `src/pubrun/report/methods.py`) exiting `0`.
  - Observed evidence: Command 1 (`python3 -m pytest tests/test_structured_read_builders.py tests/test_show_sections.py tests/test_methods_multi.py tests/test_diagnostics_seams.py tests/test_reports.py tests/test_templates.py -v`) -> `collected 207 items ... 207 passed in 3.57s` (exit `0`); Command 2 (`python3 -m mypy src/pubrun/report/diagnostics.py src/pubrun/report/methods.py && python3 -m mypy --platform win32 src/pubrun/report/diagnostics.py src/pubrun/report/methods.py && python3 -m mypy --platform darwin src/pubrun/report/diagnostics.py src/pubrun/report/methods.py`) -> `Success: no issues found in 2 source files` x3 (exit `0`); additional isolation check (`python3 -m pytest tests/test_report_subpackage_integrity.py -v`) -> `13 passed in 4.05s` (exit `0`).
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Declared scope covers the three paths listed in `Scope-Paths` (`src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`, `tests/test_structured_read_builders.py`). If an additional path must be edited to complete the task correctly, make the edit and justify it via `--scope-reason` at finalization (and acknowledge any declared-but-unmodified path via `--scope-ack`); stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit 5rjn6a -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, in a managed lane report completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 5rjn6a`.
