# IPD: Shared RFC 8259 JSON and JSONL envelope emitter and host-import isolation guard

- Date: 2026-11-28
- Kind: child
- Concern: Existing pubrun Command-Line Interface (CLI) read commands (`status`, `inspect`, `diff`, `roots`) serialize JavaScript Object Notation (JSON) inline via `src/pubrun/__main__.py::_dump_strict_json` without a shared versioned envelope (`schema_version` and `pubrun_version`), lack JSON Lines (JSONL) streaming helpers, and lack a single validation helper for `--json` versus `--jsonl` mutual exclusion.
- Scope: Create a Python standard-library-only `src/pubrun/report/json_output.py` module providing strict Request for Comments (RFC) 8259 JSON and JSONL envelope builders, non-finite float sanitization, broken-pipe-safe streaming emission, and reusable diff/config JSONL record iterators; list the new submodule in `src/pubrun/report/__init__.py`; add host-path import-isolation guards in `tests/test_report_subpackage_integrity.py`; and add unit tests in `tests/test_json_output.py`.
- Scope-Paths: src/pubrun/report/json_output.py, src/pubrun/report/__init__.py, tests/test_report_subpackage_integrity.py, tests/test_json_output.py
- Item-Dependencies: none
- Status: to-review
- Short-Description: Create stdlib-only pubrun.report.json_output envelope serializer and guard host-path import isolation
- Work-Kind: feature
- Priority: medium
- From-Backlog: w5gpy9
- Set: wave2-json
- Order: 1
- Highest E allocated: 04
- Author: Antigravity
- Id: hr8zi7

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (Antigravity): Authored review-ready child plan 01 for Set wave2-json from backlog item w5gpy9.
- 2026-11-28 draft (Antigravity): created.

## Goal

Provide one Python standard-library-only, lazily imported envelope and serialization module (`src/pubrun/report/json_output.py`) that guarantees strict RFC 8259 JSON and JSONL output with top-level `schema_version` and `pubrun_version` fields across all pubrun read commands without adding import cost to `import pubrun`.

### Output format resolution and serialization flow

```mermaid
flowchart TD
    IN["CLI flags: as_json, as_jsonl"] --> CHK{"Both as_json and as_jsonl?"}
    CHK -->|"Yes"| ERR["Raise ValueError (CLI exits 2 on stderr)"]
    CHK -->|"No"| MODE{"Selected output mode?"}
    MODE -->|"None"| TEXT["Human text path (unchanged)"]
    MODE -->|"json"| ENV1["build_json_envelope(payload)"]
    ENV1 --> SAN1["sanitize_strict_json (NaN/Inf -> null; cycle check)"]
    SAN1 --> OUT1["dumps_strict_json(indent=2, allow_nan=False) -> stdout"]
    MODE -->|"jsonl"| ITER["Iterate records"]
    ITER --> ENV2["build_json_envelope(record) per line"]
    ENV2 --> SAN2["sanitize_strict_json"]
    SAN2 --> OUT2["dumps_strict_jsonl_line(indent=None) -> stdout (BrokenPipe-safe)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Shared JSON and JSONL envelope module

- [ ] E-01 Create `src/pubrun/report/json_output.py` using only the Python standard library (zero imports of `pubrun.core`, `pubrun.writer`, `pubrun.capture`, or `pubrun.tui`), and update the module docstring in `src/pubrun/report/__init__.py` to list `pubrun.report.json_output`:
  - Define `CLI_JSON_SCHEMA_VERSION = "1.0"` as the single schema version constant for versioned CLI JSON and JSONL output.
  - Define `resolve_output_format(as_json: bool, as_jsonl: bool) -> Optional[str]`:
    - When both `as_json` and `as_jsonl` are `True`, raise `ValueError("--json and --jsonl cannot be combined.")`.
    - Return `"json"` when `as_json` is `True`, `"jsonl"` when `as_jsonl` is `True`, and `None` otherwise.
  - Define `sanitize_strict_json(value: Any, _seen: Optional[Set[int]] = None) -> Any`:
    - Recursively replace non-finite `float` values (`NaN`, `Inf`, `-Inf`) with `None`.
    - Convert `pathlib.Path` objects to `str(value)`.
    - Traverse `dict`, `list`, and `tuple` (returning lists for tuples) while tracking active container IDs so circular references raise `ValueError("Circular reference detected")`.
    - Normalize non-finite float dict keys to `"null"` before serialization so strict RFC 8259 parsing succeeds.
  - Define `build_json_envelope(payload: Dict[str, Any], *, schema_version: str = CLI_JSON_SCHEMA_VERSION, pubrun_version: Optional[str] = None) -> Dict[str, Any]`:
    - Return a new dictionary without mutating `payload`.
    - Place `"schema_version"` first (preserving `payload["schema_version"]` when it is already a non-empty string, otherwise using `schema_version`) and `"pubrun_version"` second (defaulting to `pubrun.__version__` when `pubrun_version` is `None`).
    - Copy all remaining key-value pairs from `payload` in insertion order so additive keys from sibling features (such as `crash_diagnosis` on `inspect` or `extensions` on `diff`) pass through unchanged.
  - Define `dumps_strict_json(payload: Any, *, indent: Optional[int] = 2) -> str` and `dumps_strict_jsonl_line(payload: Any) -> str`:
    - Call `json.dumps(sanitize_strict_json(payload), indent=indent, allow_nan=False, default=str)` for `dumps_strict_json`.
    - Call `json.dumps(sanitize_strict_json(payload), indent=None, separators=(",", ":"), allow_nan=False, default=str)` for `dumps_strict_jsonl_line` so every record occupies exactly one physical line with no unescaped newline or carriage-return characters.
  - Define `emit_json(payload: Dict[str, Any], *, stream: Optional[TextIO] = None, schema_version: str = CLI_JSON_SCHEMA_VERSION, pubrun_version: Optional[str] = None, indent: Optional[int] = 2) -> None` and `emit_jsonl(records: Iterable[Dict[str, Any]], *, stream: Optional[TextIO] = None, schema_version: str = CLI_JSON_SCHEMA_VERSION, pubrun_version: Optional[str] = None) -> None`:
    - Write strict JSON or one compact JSON line per record to `stream` (defaulting to `sys.stdout` at call time).
    - Emit zero bytes when `records` is empty in `emit_jsonl`.
    - Catch `BrokenPipeError` cleanly without printing a traceback.
  - Define two pure record-iteration helpers used by Order 03 (`27ret4`):
    - `iter_diff_jsonl_records(diff_report: Dict[str, Any], *, run_a: str, run_b: str, depth: str, show_same: bool = False) -> Iterator[Dict[str, Any]]`: yield deterministic sorted records for `added`, `removed`, `modified`, and (when `show_same` is `True`) `same`, each carrying `run_a`, `run_b`, `depth`, `change`, `field`, and the value/detail fields (`new`, `old`, `detail`, or `value`).
    - `flatten_config_records(config: Dict[str, Any], *, config_source: str, provenance: Optional[Dict[str, Any]] = None, run_dir: Optional[str] = None, finalized: Optional[bool] = None) -> List[Dict[str, Any]]`: flatten nested config mappings into dotted keys sorted lexicographically, attaching `layer` and `overrides` when `provenance` contains an entry for that dotted key.
  - Depends on: none
  - Expected outcome: `src/pubrun/report/json_output.py` exists, is fully typed for `mypy`, uses only the Python standard library plus lazy `pubrun.__version__` lookup, and `src/pubrun/report/__init__.py` documents the submodule.
  - Execution state: pending

### Task group 2: Host-path import isolation and unit tests

- [ ] E-02 Update `tests/test_report_subpackage_integrity.py` to include `"json_output"` in `_REPORT_SUBMODULES` and `"pubrun.report.json_output"` in `_REPORT_ONLY_MODULES` so fresh-subprocess tests verify across all six import modes (`auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal`) that `pubrun.report.json_output` is never loaded on `import pubrun.<mode>` and remains importable alongside callable `pubrun.report()`.
  - Depends on: E-01
  - Expected outcome: `tests/test_report_subpackage_integrity.py` enforces host-path isolation and callable-subpackage coexistence for `pubrun.report.json_output`.
  - Execution state: pending

- [ ] E-03 Create `tests/test_json_output.py` testing observable behavior of every public function in `pubrun.report.json_output`:
  - `resolve_output_format`: returns `None`, `"json"`, `"jsonl"`, and raises `ValueError` when both flags are `True`.
  - `build_json_envelope`: injects `schema_version == "1.0"` and `pubrun_version == pubrun.__version__` at the top level without mutating the input dict, preserves an existing non-empty `schema_version`, and passes unknown additive keys through verbatim.
  - `sanitize_strict_json` and `dumps_strict_json`: converts `float("nan")`, `float("inf")`, `float("-inf")` (including nested dicts, lists, tuples, and float keys) into JSON `null`, converts `Path` values to strings, rejects circular references with `ValueError`, and produces output parseable by `json.loads(..., parse_constant=...)` that rejects non-standard constants.
  - `dumps_strict_jsonl_line` and `emit_jsonl`: emits one physical line per record even when string values contain embedded `\n`, `\r`, and Unicode characters; emits every line with `schema_version` and `pubrun_version`; emits empty output for an empty iterable; handles `BrokenPipeError` without raising.
  - `iter_diff_jsonl_records` and `flatten_config_records`: deterministic ordering across `added`/`removed`/`modified`/`same` (and `show_same=False` omitting `same`), and deterministic dotted-key config flattening with and without provenance metadata.
  - Depends on: E-01
  - Expected outcome: `tests/test_json_output.py` passes with zero failures and zero code-pinning checks.
  - Execution state: pending

- [ ] E-04 Run targeted pytest and `mypy` verification for this child plan (`tests/test_json_output.py`, `tests/test_report_subpackage_integrity.py`, and `mypy` on `src/pubrun/report/json_output.py` and `src/pubrun/report/__init__.py`).
  - Depends on: E-02, E-03
  - Expected outcome: All targeted tests and `mypy` pass with exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/report/__init__.py` defines `CallableModule` so `pubrun.report` works both as a callable `pubrun.report(name, data)` and as a subpackage exposing lazily imported submodules (`output`, `checks`, `diagnostics`, `methods`, `utils`, `reproducibility`).
- `tests/test_report_subpackage_integrity.py` checks `_REPORT_SUBMODULES` and `_REPORT_ONLY_MODULES` in fresh subprocesses across all six import modes (`auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal`).
- `src/pubrun/writer.py::_sanitize_json_value` implements cycle-safe non-finite float sanitization; keeping an equivalent pure-stdlib sanitizer in `src/pubrun/report/json_output.py` avoids importing `pubrun.writer` (which imports `pubrun.capture.signals` and `pubrun.config`) on CLI read paths.
- `src/pubrun/__init__.py` exposes `__version__`, and `schemas/manifest.schema.json` plus `src/pubrun/report/reproducibility.py::assess_run` use `"schema_version": "1.0"`.
- `pyproject.toml` requires Python `>= 3.8` compatibility (avoid `list[str]` runtime annotations unless `from __future__ import annotations` is present; prefer `typing` imports compatible with Python 3.8 through 3.14 and `mypy`).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `JSON-01` | schema-consistency; compatibility | High | Low (`new-module`) | Architect | Centralizing `schema_version` and `pubrun_version` wrapping in `pubrun.report.json_output` prevents per-command drift and preserves additive keys from sibling Wave 2 sets such as `wave2-diag`. |
| `JSON-02` | startup-isolation; zero-deps | Medium | Low (`lazy-import`) | Performance Engineer | Keeping `pubrun.report.json_output` stdlib-only and guarded in `tests/test_report_subpackage_integrity.py` guarantees zero startup latency impact on `import pubrun`. |

## Proposed changes (ordered, validatable)

1. `E-01`: Add `src/pubrun/report/json_output.py` and update `src/pubrun/report/__init__.py` docstring.
2. `E-02`: Register `json_output` in `tests/test_report_subpackage_integrity.py` (`_REPORT_SUBMODULES` and `_REPORT_ONLY_MODULES`).
3. `E-03`: Add unit tests in `tests/test_json_output.py`.
4. `E-04`: Run targeted `pytest` and `mypy`.

## Deferred / out of scope (with reason)

- Structured payload builders for `show`, `res`, and `methods` live in child `5rjn6a` (Order 02) so Orders 01 and 02 have disjoint `Scope-Paths`.
  - Carrier: 5rjn6a
- CLI subcommand wiring and exit-code enforcement live in child `27ret4` (Order 03).
  - Carrier: 27ret4
- User-facing documentation updates and whole-Set verification live in child `faez0s` (Order 04).
  - Carrier: faez0s

## Scope check

- Over-scope: none. Every file directly implements or verifies the shared RFC 8259 JSON and JSONL envelope module and its host-path isolation.
- Under-scope: none. All envelope, sanitization, streaming, diff-JSONL, and config-JSONL primitives needed by Order 03 (`27ret4`) are specified here.

## Required tests / validation

1. `python3 -m pytest tests/test_json_output.py tests/test_report_subpackage_integrity.py -v`
2. `python3 -m mypy src/pubrun/report/json_output.py src/pubrun/report/__init__.py`

## Spec / documentation sync

N/A for Order 01; documentation updates for `pubrun.report.json_output` and CLI JSON/JSONL contracts are owned by child `faez0s` (Order 04).

## Open questions

None. All JSON strictness rules, `schema_version` value (`"1.0"`), Python 3.8+ typing constraints, and callable-subpackage isolation requirements are verified in `pyproject.toml`, `src/pubrun/writer.py`, `src/pubrun/report/__init__.py`, and `tests/test_report_subpackage_integrity.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `python3 -m mypy src/pubrun/report/json_output.py src/pubrun/report/__init__.py` output with 0 errors and pasted `python3 -c` check confirming `build_json_envelope`, `dumps_strict_json`, `dumps_strict_jsonl_line`, `emit_json`, `emit_jsonl`, `resolve_output_format`, `iter_diff_jsonl_records`, and `flatten_config_records` are importable from `pubrun.report.json_output`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_report_subpackage_integrity.py -v` output confirming all six import modes pass with `pubrun.report.json_output` isolated from host import and importable alongside callable `pubrun.report()`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `python3 -m pytest tests/test_json_output.py -v` output showing all unit tests pass with zero failures and zero skips.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted combined output of `python3 -m pytest tests/test_json_output.py tests/test_report_subpackage_integrity.py -v` and `python3 -m mypy src/pubrun/report/json_output.py src/pubrun/report/__init__.py` exiting `0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Modify only the four paths listed in `Scope-Paths` (`src/pubrun/report/json_output.py`, `src/pubrun/report/__init__.py`, `tests/test_report_subpackage_integrity.py`, `tests/test_json_output.py`). Do not expand scope; if additional edits appear necessary, STOP and report.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit hr8zi7 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, finalize the plan through `aw ipd finalize hr8zi7` (or report completed work and evidence so the runner finalizes the transition in a managed lane).
