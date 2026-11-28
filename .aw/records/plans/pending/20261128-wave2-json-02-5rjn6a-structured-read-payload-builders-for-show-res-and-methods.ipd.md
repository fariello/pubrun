# IPD: Structured read payload builders for show, res, and methods

- Date: 2026-11-28
- Kind: child
- Concern: Three of the seven pubrun Command-Line Interface (CLI) read commands (`show`, `res`/`cpu`/`mem`, and `methods`) currently render only human text through `src/pubrun/report/diagnostics.py::print_report`, `src/pubrun/report/diagnostics.py::print_resources_report`, and `src/pubrun/report/methods.py::generate_report` / `generate_report_multi`, with no pure data builders separating structured payloads from terminal formatting and warnings.
- Scope: Add pure, unit-testable structured payload and JSON Lines (JSONL) record builders to `src/pubrun/report/diagnostics.py` (`build_show_payload`, `iter_show_section_jsonl`, `build_resources_payload`, `iter_resources_jsonl`) and `src/pubrun/report/methods.py` (`build_methods_payload`) that preserve existing human text output unchanged and return warnings separately for Standard Error (`stderr`) routing; add comprehensive unit tests in `tests/test_structured_read_builders.py`.
- Scope-Paths: src/pubrun/report/diagnostics.py, src/pubrun/report/methods.py, tests/test_structured_read_builders.py
- Item-Dependencies: none
- Status: to-review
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

- 2026-11-28 to-review (Antigravity): Authored review-ready child plan 02 for Set wave2-json from backlog item w5gpy9.
- 2026-11-28 draft (Antigravity): created.

## Goal

Extract pure, deterministic structured payload and record-stream builders for `show`, `res`/`cpu`/`mem`, and `methods` so Order 03 (`27ret4`) can emit strict JavaScript Object Notation (JSON) and JSONL on Standard Output (`stdout`) while routing all warnings and notices to `stderr`, without altering existing text rendering.

### Structured builder architecture

```mermaid
erDiagram
    DIAGNOSTICS ||--o{ SHOW_PAYLOAD : "build_show_payload"
    DIAGNOSTICS ||--o{ SHOW_JSONL_RECORD : "iter_show_section_jsonl"
    DIAGNOSTICS ||--o{ RESOURCES_PAYLOAD : "build_resources_payload"
    DIAGNOSTICS ||--o{ RESOURCES_JSONL_RECORD : "iter_resources_jsonl"
    METHODS ||--o{ METHODS_PAYLOAD : "build_methods_payload"
    SHOW_PAYLOAD ||--|| WARNINGS_LIST : "returns_with"
    RESOURCES_PAYLOAD ||--|| WARNINGS_LIST : "returns_with"
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Diagnostics structured builders (`show` and `res`)

- [ ] E-01 Add structured `show` and `res` payload and JSONL builders to `src/pubrun/report/diagnostics.py` without changing the observable output of `print_report` or `print_resources_report`:
  - Define constant `MAX_JSON_LOG_BYTES = 10 * 1024 * 1024` (10 MiB per log stream) to bound in-memory `show logs --json` payloads while keeping `--jsonl` unbounded and O(1) memory.
  - Add `build_show_payload(manifest_path: str, depth: str = "standard", section: Optional[str] = None) -> Tuple[Dict[str, Any], List[str]]`:
    - Validate `section` against `SHOW_SECTIONS` (`("logs", "env", "packages")`); raise `DiagnosticsError(..., exit_code=2)` on unknown section, matching `print_report`.
    - Load `manifest.json` (raising `DiagnosticsError` with exit code `1` on missing file or invalid JSON, matching `print_report`) and hydrate via `hydrate_manifest_with_report(manifest_path, manifest)`.
    - Collect hydration warnings plus any `config.notices` strings into a deduplicated `warnings: List[str]` list returned as the second tuple element (never printing to `stdout`).
    - Compute `run_id` (`manifest.get("run", {}).get("run_id")`) and `run_dir = str(Path(manifest_path).parent)`.
    - When `section == "logs"`: read `stdout.log` and `stderr.log` up to `MAX_JSON_LOG_BYTES` per stream, returning `mode: "section"`, `section: "logs"`, `run_id`, `run_dir`, `has_stdout`, `has_stderr`, `stdout` (list of stripped lines), `stderr` (list of stripped lines), and `truncated` (`bool`). If a stream exceeds `MAX_JSON_LOG_BYTES`, set `truncated = True` and append a warning recommending `--jsonl` for full streaming. If neither log file exists, append the existing console-capture hint to `warnings`.
    - When `section == "env"`: return `mode: "section"`, `section: "env"`, `run_id`, `run_dir`, `capture_state` (`_as_dict(manifest.get("environment")).get("capture_state")`), and `variables` (`_as_dict_list(env_sec.get("variables"))`).
    - When `section == "packages"`: return `mode: "section"`, `section: "packages"`, `run_id`, `run_dir`, `capture_state` (`_as_dict(manifest.get("packages")).get("capture_state")`), `records` (`_as_dict_list(pkg_sec.get("records"))`), and `unresolved` (`_as_dict_list(pkg_sec.get("unresolved"))`).
    - When `section is None` (full run report): return `mode: "run"`, `depth`, `run_id`, `run_dir`, `manifest_path: str(manifest_path)`, `manifest` (hydrated dict), `parent_metadata` (`hydration_report.to_dict()` when available else `None`), `failed_sections` (sorted list of `{"section": name, "detail": detail}`), `warnings` (list of strings), `events_summary` (O(1)-memory bounded scan of `events.jsonl` giving `total_events`, `truncated`, and up to 20 sample events: oldest 10 + newest 10 when `total_events > 20`), `reproducibility` (for `depth in ("standard", "deep")`, calling `pubrun.report.checks.assess_run(manifest, manifest_path=manifest_path, hydration_report=hydration_report, preflight=False)` inside a defensive `try/except`, else `None` for `"basic"`), and `resolved_config` (loaded from `config.resolved.json` when `depth == "deep"` and readable JSON dict, else `None`).
  - Add `build_lock_only_logs_payload(run_dir: Path, run_id: Optional[str] = None) -> Tuple[Dict[str, Any], List[str]]` and `iter_show_section_jsonl(manifest_path: Optional[str], section: str, *, run_dir: Optional[Path] = None, run_id: Optional[str] = None) -> Tuple[Iterator[Dict[str, Any]], List[str]]`:
    - Support `section == "logs"` for both finalized runs (`manifest_path`) and lock-only running or crashed runs (`run_dir`), streaming `stdout.log` then `stderr.log` line-by-line in O(1) memory with fields `section: "logs"`, `run_id`, `run_dir`, `stream` (`"stdout"` or `"stderr"`), `line_number` (1-based per stream), and `line`.
    - Support `section == "env"` yielding one dict per environment variable (`section: "env"`, `run_id`, `run_dir`, `name`, `value`).
    - Support `section == "packages"` yielding one dict per package record (`section: "packages"`, `run_id`, `run_dir`, `record_type: "package"`, plus package fields) followed by unresolved entries (`record_type: "unresolved"`, plus entry fields).
  - Add `build_resources_payload(manifest_path: str, *, last: Optional[str] = None, metric: str = "all") -> Tuple[Dict[str, Any], List[str]]` and `iter_resources_jsonl(payload: Dict[str, Any]) -> Iterator[Dict[str, Any]]`:
    - Validate `last` via `parse_duration(last)` (raising `DiagnosticsError(f"Invalid duration for --last: {e}")` with exit code `1`, matching `print_resources_report`).
    - Validate `metric in ("all", "cpu", "mem")` (raising `DiagnosticsError(..., exit_code=2)` otherwise).
    - Load and hydrate `manifest.json` via `hydrate_manifest(manifest_path, manifest)`, collecting `warnings` to return separately.
    - Reuse `read_resource_series(events_path)` and `_series_stats(...)` to compute `summary` (`rss_main_bytes`, `cpu_main_percent`, `rss_tree_bytes`, `cpu_tree_percent`, `system_memory`, `load_average`, `system_iowait_pct`, `io_counters`, scoped cleanly by `metric` just like `print_resources_report`) and time-windowed `samples` (filtering by `last` cutoff and finite numbers).
    - Include `run_id`, `run_dir`, `script`, `status`, `metric`, `scope`, `last`, `events_file_present`, `summary`, `sample_count`, and `samples`.
    - If `events.jsonl` is absent or yields zero samples, append a clear diagnostic notice to `warnings` (for `stderr`) while returning `sample_count: 0` and `samples: []`.
    - `iter_resources_jsonl(payload)` yields one flat record per sample carrying `run_id`, `run_dir`, `metric`, `scope`, and the sample fields.
  - Depends on: none
  - Expected outcome: `src/pubrun/report/diagnostics.py` exposes all four builders with complete type annotations and zero changes to existing `print_report` / `print_resources_report` output.
  - Execution state: pending

### Task group 2: Methods structured builder

- [ ] E-02 Add `build_methods_payload(...)` to `src/pubrun/report/methods.py` without changing `generate_report` or `generate_report_multi` text output:
  - Signature: `build_methods_payload(manifests: List[Dict[str, Any]], format_type: str = "markdown", *, run_refs: Optional[List[Dict[str, Any]]] = None, aggregate: bool = False, skipped_count: int = 0, warnings: Optional[List[str]] = None) -> Dict[str, Any]`.
  - Raise `ValueError` if `manifests` is empty or `format_type not in ("markdown", "latex")`.
  - Compute `text` via `generate_report_multi(manifests, format_type)` when `aggregate` is `True` (or `len(manifests) > 1`) and `generate_report(manifests[0], format_type)` otherwise.
  - Compute `variance: Dict[str, List[str]]` across `_VARIANCE_FIELDS` whenever `len(manifests) > 1` (mapping field label to sorted distinct values only for fields with `> 1` distinct value; `{}` for single or homogeneous runs).
  - Compute `failed_sections: List[str]` (sorted union of `_failed_sections(m)` across `manifests`).
  - Return a dictionary with keys: `mode` (`"aggregate"` if `aggregate` else `"single"`), `format` (`format_type`), `run_count` (`len(manifests)`), `skipped_count` (`int(skipped_count)`), `runs` (`list(run_refs or [])`), `text`, `variance`, `failed_sections`, and `warnings` (`list(warnings or [])`).
  - Depends on: none
  - Expected outcome: `src/pubrun/report/methods.py::build_methods_payload` returns complete structured single-run and aggregate methods payloads deterministically.
  - Execution state: pending

### Task group 3: Unit tests and targeted validation

- [ ] E-03 Create `tests/test_structured_read_builders.py` covering observable behavior of all new builders:
  - `build_show_payload`:
    - Tests `"basic"`, `"standard"`, and `"deep"` depths (verifying `reproducibility` is `None` in `"basic"` and populated in `"standard"`/`"deep"`, and `resolved_config` is populated in `"deep"`).
    - Tests `events_summary` truncation with `> 20` events (oldest 10 + newest 10, `total_events`, `truncated=True`).
    - Tests sections `"env"`, `"packages"` (including `unresolved`), and `"logs"` (present, missing with stderr-routable hint in `warnings`, and over-cap truncation with `MAX_JSON_LOG_BYTES` monkeypatched to a small threshold).
    - Tests hydration warnings and `config.notices` returned in `warnings` without printing to stdout.
    - Tests unknown section raises `DiagnosticsError` with `exit_code == 2`, and corrupt/missing manifest raises `DiagnosticsError` with `exit_code == 1`.
  - `iter_show_section_jsonl` and `build_lock_only_logs_payload`:
    - Tests O(1) line-by-line streaming of `stdout.log` and `stderr.log` on finalized and lock-only runs, plus `env` and `packages` (records + unresolved) streaming.
  - `build_resources_payload` and `iter_resources_jsonl`:
    - Tests `metric="all"`, `"cpu"`, and `"mem"` scoping, `--last` window filtering, process-tree Resident Set Size (RSS) and CPU stats, non-finite sample filtering, missing/empty `events.jsonl` returning `sample_count == 0` with notice in `warnings`, and invalid `--last` raising `DiagnosticsError`.
  - `build_methods_payload`:
    - Tests single-run Markdown and LaTeX, aggregate homogeneous vs heterogeneous runs (`variance` populated only when fields differ), `failed_sections`, `skipped_count`, `warnings`, and `ValueError` on empty manifests or unsupported format.
  - Depends on: E-01, E-02
  - Expected outcome: All unit tests in `tests/test_structured_read_builders.py` pass with zero failures and zero skips.
  - Execution state: pending

- [ ] E-04 Run targeted pytest and `mypy` validation covering new and existing diagnostics/methods tests.
  - Depends on: E-03
  - Expected outcome: All targeted test suites and `mypy` pass with exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/report/diagnostics.py` defines `SHOW_SECTIONS = ("logs", "env", "packages")`, `DiagnosticsError(message, exit_code=1)`, `parse_duration`, `read_resource_series`, `_series_stats`, `_as_dict`, `_as_dict_list`, `_section_status`, `_section_detail`, `_bound_text`, `print_report`, and `print_resources_report`.
- `src/pubrun/report/methods.py` defines `generate_report`, `generate_report_multi`, `_VARIANCE_FIELDS`, and `_failed_sections`.
- `tests/test_show_sections.py`, `tests/test_methods_multi.py`, `tests/test_diagnostics_seams.py`, `tests/test_reports.py`, and `tests/test_templates.py` pin existing text behavior for `show`, `res`/`cpu`/`mem`, and `methods`.
- `AGENTS.md` forbids code-pinning tests (`inspect`/`ast`/regex on production source) and requires observable behavior assertions.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `BLD-01` | memory-safety; large-logs | Medium | Low (`bounded-read`) | Systems Engineer | Capping `show logs --json` at `MAX_JSON_LOG_BYTES` with an explicit `truncated` flag while streaming `show logs --jsonl` line-by-line prevents OOM on large console logs. |
| `BLD-02` | stream-hygiene; reuse | Medium | Low (`tuple-return`) | Architect | Returning `(payload, warnings)` from `build_show_payload` and `build_resources_payload` lets the CLI route every hydration warning and config notice to `stderr` while keeping `stdout` strictly RFC 8259 JSON/JSONL. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/report/diagnostics.py`): Add `MAX_JSON_LOG_BYTES`, `build_show_payload`, `build_lock_only_logs_payload`, `iter_show_section_jsonl`, `build_resources_payload`, and `iter_resources_jsonl`.
2. `E-02` (`src/pubrun/report/methods.py`): Add `build_methods_payload`.
3. `E-03` (`tests/test_structured_read_builders.py`): Add unit tests exercising all builders, edge cases, and error paths.
4. `E-04`: Run targeted `pytest` and `mypy`.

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
2. `python3 -m mypy src/pubrun/report/diagnostics.py src/pubrun/report/methods.py`

## Spec / documentation sync

N/A for Order 02; documentation sync is owned by child `faez0s` (Order 04).

## Open questions

None. All existing manifest fields, section names, `DiagnosticsError` exit codes, resource series helpers, and variance field definitions are verified in `src/pubrun/report/diagnostics.py` and `src/pubrun/report/methods.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `python3 -m mypy src/pubrun/report/diagnostics.py` output with 0 errors and pasted `python3 -m pytest tests/test_structured_read_builders.py -k "show or resource" -v` output confirming all `show` and `res` builder tests pass.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `python3 -m mypy src/pubrun/report/methods.py` output with 0 errors and pasted `python3 -m pytest tests/test_structured_read_builders.py -k "methods" -v` output confirming all `methods` builder tests pass.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `python3 -m pytest tests/test_structured_read_builders.py -v` output showing zero failures and zero skips.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted outputs from both commands in `## Required tests / validation` (`pytest` across all six test modules and `mypy` on `diagnostics.py` and `methods.py`) exiting `0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Modify only the three paths listed in `Scope-Paths` (`src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`, `tests/test_structured_read_builders.py`). Do not expand scope; if additional edits appear necessary, STOP and report.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit 5rjn6a -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, finalize the plan through `aw ipd finalize 5rjn6a` (or report completed work and evidence so the runner finalizes the transition in a managed lane).
