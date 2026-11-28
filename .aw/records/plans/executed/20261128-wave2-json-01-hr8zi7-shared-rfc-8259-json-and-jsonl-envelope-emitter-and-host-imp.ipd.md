# IPD: Shared RFC 8259 JSON and JSONL envelope emitter and host-import isolation guard

- Date: 2026-11-28
- Kind: child
- Concern: Existing pubrun Command-Line Interface (CLI) read commands (`status`, `inspect`, `diff`, `roots`) serialize JavaScript Object Notation (JSON) inline via `src/pubrun/__main__.py::_dump_strict_json` without a shared versioned envelope (`schema_version` and `pubrun_version`), lack JSON Lines (JSONL) streaming helpers, and lack a single validation helper for `--json` versus `--jsonl` mutual exclusion.
- Scope: Create a Python standard-library-only `src/pubrun/report/json_output.py` module providing strict Request for Comments (RFC) 8259 JSON and JSONL envelope builders, non-finite float sanitization, broken-pipe-safe streaming emission, and reusable diff/config JSONL record iterators; list the new submodule in `src/pubrun/report/__init__.py`; add host-path import-isolation guards in `tests/test_report_subpackage_integrity.py`; and add unit tests in `tests/test_json_output.py`.
- Scope-Paths: src/pubrun/report/json_output.py, src/pubrun/report/__init__.py, tests/test_report_subpackage_integrity.py, tests/test_json_output.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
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

- 2026-11-28 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: hr8zi7 verified (set wave2-json, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006
- 2026-11-28 to-review (Antigravity): Authored review-ready child plan 01 for Set wave2-json from backlog item w5gpy9.
- 2026-11-28 draft (Antigravity): created.

## Goal

Provide one Python standard-library-only, lazily imported envelope and serialization module (`src/pubrun/report/json_output.py`) that guarantees strict RFC 8259 JSON and JSONL output with top-level `schema_version` and `pubrun_version` fields on Standard Output (`stdout`) across all pubrun read commands without adding import cost to `import pubrun`.

### Output format resolution and serialization flow

The diagram below shows how `pubrun.report.json_output` resolves CLI format flags, wraps payloads in the versioned envelope, sanitizes values, and writes strict RFC 8259 JSON or JSONL to `stdout` while routing flag-conflict errors to Standard Error (`stderr`).

```mermaid
flowchart TD
    IN["CLI flags: as_json, as_jsonl"] --> RES["resolve_output_format(as_json, as_jsonl)"]
    RES -->|"Both True"| ERR["Raise ValueError (CLI writes to stderr, exits 2)"]
    RES -->|"None"| TEXT["Human text path (unchanged)"]
    RES -->|"json"| ENV1["build_json_envelope(payload)"]
    ENV1 --> SAN1["sanitize_strict_json (NaN/Inf -> null; Path -> str; cycle check)"]
    SAN1 --> OUT1["dumps_strict_json -> emit_json -> stdout (BrokenPipeError-safe)"]
    RES -->|"jsonl"| ITER["Iterate records"]
    ITER --> ENV2["build_json_envelope(record) per line"]
    ENV2 --> SAN2["sanitize_strict_json"]
    SAN2 --> OUT2["dumps_strict_jsonl_line -> emit_jsonl -> stdout (BrokenPipeError-safe)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Shared JSON and JSONL envelope module

- [x] E-01 Create `src/pubrun/report/json_output.py` using only the Python standard library (zero top-level imports of `pubrun.core`, `pubrun.writer`, `pubrun.capture`, or `pubrun.tui`), and update the module docstring in `src/pubrun/report/__init__.py` to list `pubrun.report.json_output`:
  - Define `CLI_JSON_SCHEMA_VERSION = "1.0"` as the single schema version constant for versioned CLI JSON and JSONL output.
  - Define `resolve_output_format(as_json: bool, as_jsonl: bool) -> Optional[str]`:
    - When both `as_json` and `as_jsonl` are `True`, raise `ValueError("--json and --jsonl cannot be combined.")`.
    - Return `"json"` when `as_json` is `True`, `"jsonl"` when `as_jsonl` is `True`, and `None` otherwise.
  - Define `sanitize_strict_json(value: Any, _seen: Optional[Set[int]] = None) -> Any`:
    - Recursively replace non-finite `float` values (Not-a-Number (`NaN`), Infinity (`Inf`), and `-Inf`) with `None`, while preserving `bool` and finite numbers unchanged.
    - Convert `pathlib.PurePath` and `os.PathLike` values via `os.fspath(value)` (converting bytes paths via `os.fsdecode` if present, so all path values become `str`).
    - Traverse `dict`, `list`, and `tuple` (returning lists for tuples) while tracking active container IDs in `_seen` and removing each ID in a `finally` block so shared non-circular directed-acyclic-graph (DAG) references succeed while circular references raise `ValueError("Circular reference detected")`.
    - Normalize `dict` keys before recursion: map non-finite `float` keys to `"null"` and convert `pathlib.PurePath` / `os.PathLike` keys to `str` (`os.fspath`) so strict RFC 8259 serialization never fails with `TypeError` on path keys.
  - Define `build_json_envelope(payload: Dict[str, Any], *, schema_version: str = CLI_JSON_SCHEMA_VERSION, pubrun_version: Optional[str] = None) -> Dict[str, Any]`:
    - Raise `TypeError` if `payload` is not a `dict`.
    - Return a new dictionary without mutating `payload`.
    - Place `"schema_version"` first (preserving `payload["schema_version"]` only when it is a non-empty, non-whitespace string `isinstance(v, str) and bool(v.strip())`, otherwise using `schema_version`) and `"pubrun_version"` second (defaulting to lazy `pubrun.__version__` lookup when `pubrun_version` is `None`).
    - Copy all remaining key-value pairs from `payload` in insertion order while skipping `"schema_version"` and `"pubrun_version"` so null or empty header values inside `payload` cannot overwrite the resolved envelope fields, while additive keys from sibling features (such as `crash_diagnosis` on `inspect` or `extensions` on `diff`) pass through unchanged.
  - Define `dumps_strict_json(payload: Any, *, indent: Optional[int] = 2) -> str` and `dumps_strict_jsonl_line(payload: Any) -> str`:
    - Call `json.dumps(sanitize_strict_json(payload), indent=indent, allow_nan=False, default=str)` for `dumps_strict_json`.
    - Call `json.dumps(sanitize_strict_json(payload), indent=None, separators=(",", ":"), allow_nan=False, default=str)` for `dumps_strict_jsonl_line` (relying on Python's default `ensure_ascii=True`) so every record occupies exactly one physical ASCII-safe line with no unescaped `\n`, `\r`, `\u2028`, or `\u2029` characters.
  - Define `emit_json(payload: Dict[str, Any], *, stream: Optional[TextIO] = None, schema_version: str = CLI_JSON_SCHEMA_VERSION, pubrun_version: Optional[str] = None, indent: Optional[int] = 2) -> None` and `emit_jsonl(records: Iterable[Dict[str, Any]], *, stream: Optional[TextIO] = None, schema_version: str = CLI_JSON_SCHEMA_VERSION, pubrun_version: Optional[str] = None) -> None`:
    - Resolve `out = sys.stdout if stream is None else stream` at call time.
    - In `emit_json`, build the envelope, write `dumps_strict_json(envelope, indent=indent) + "\n"`, and call `out.flush()` inside `try ... except BrokenPipeError:`.
    - In `emit_jsonl`, resolve `pubrun_version` once before the loop; emit zero bytes (making zero writes) when `records` is empty; otherwise write `dumps_strict_jsonl_line(envelope) + "\n"` per record and call `out.flush()` inside `try ... except BrokenPipeError:`, stopping iteration immediately on `BrokenPipeError`.
    - On `BrokenPipeError`, return cleanly without printing a traceback; when `out is sys.stdout`, defensively neutralize the broken stdout file descriptor via `os.open(os.devnull, os.O_WRONLY)` and `os.dup2` inside `try ... except (OSError, ValueError, AttributeError)` (closing the temporary descriptor in `finally`) so interpreter shutdown does not emit `Exception ignored` noise on `stderr`, while leaving caller-supplied or non-fd streams untouched.
  - Define two pure record-iteration helpers used by Order 03 (`27ret4`):
    - `iter_diff_jsonl_records(diff_report: Dict[str, Any], *, run_a: str, run_b: str, depth: str, show_same: bool = False) -> Iterator[Dict[str, Any]]`:
      - Iterate buckets in deterministic order `("added", "removed", "modified")` plus `"same"` when `show_same` is `True`, skipping any missing or non-`dict` bucket and sorting keys lexicographically (`sorted(bucket.keys(), key=str)`) within each bucket.
      - Yield exact record shapes per change kind:
        - `"added"`: `{"run_a": run_a, "run_b": run_b, "depth": depth, "change": "added", "field": field, "new": value}`
        - `"removed"`: `{"run_a": run_a, "run_b": run_b, "depth": depth, "change": "removed", "field": field, "old": value}`
        - `"modified"`: `{"run_a": run_a, "run_b": run_b, "depth": depth, "change": "modified", "field": field, "old": detail.get("old"), "new": detail.get("new"), "detail": detail}` when `isinstance(detail, dict)` (preserving `type`, `added`, `removed`, `order_changed`, and optional `note` from `src/pubrun/analysis/diff.py::compare_manifests`), or `{"run_a": run_a, "run_b": run_b, "depth": depth, "change": "modified", "field": field, "detail": detail}` when `detail` is not a `dict`.
        - `"same"` (only when `show_same` is `True`): `{"run_a": run_a, "run_b": run_b, "depth": depth, "change": "same", "field": field, "value": value}`.
    - `flatten_config_records(config: Dict[str, Any], *, config_source: str, provenance: Optional[Dict[str, Any]] = None, run_dir: Optional[str] = None, finalized: Optional[bool] = None) -> List[Dict[str, Any]]`:
      - Recursively collect all leaf (non-`dict`) entries as `(dotted_key, value)` pairs while tracking active `dict` IDs to raise `ValueError("Circular reference detected")` on cycles (matching `src/pubrun/config.py::_flatten_leaves`, so empty nested dicts emit no records), then sort all collected entries lexicographically by `dotted_key`.
      - Emit each record with `"config_source": config_source`, `"key": dotted_key`, `"value": value`; include `"run_dir": run_dir` when `run_dir is not None` and `"finalized": finalized` when `finalized is not None`; and when `isinstance(provenance, dict)` and `isinstance(provenance.get(dotted_key), dict)`, attach `"layer": info.get("layer")` and `"overrides": list(info.get("overrides") or [])`.
  - Depends on: none
  - Expected outcome: `src/pubrun/report/json_output.py` exists, is fully typed for three-platform `mypy`, uses only the Python standard library plus lazy `pubrun.__version__` lookup, and `src/pubrun/report/__init__.py` documents the submodule.
  - Execution state: performed

### Task group 2: Host-path import isolation and unit tests

- [x] E-02 Update `tests/test_report_subpackage_integrity.py` to include `"json_output"` in `_REPORT_SUBMODULES` and `"pubrun.report.json_output"` in `_REPORT_ONLY_MODULES`, add a fresh-subprocess assertion that bare `import pubrun` (the root-import branch in `src/pubrun/__init__.py`) leaves `_REPORT_ONLY_MODULES` unloaded, and assert in `test_report_call_and_submodule_coexist_same_process` that `pubrun.report.json_output` remains importable after a full `pubrun.start()` / `pubrun.report()` / `pubrun.stop()` cycle so tests verify across bare `import pubrun` and all six import modes (`auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal`) that `pubrun.report.json_output` is never loaded on host import and coexists with callable `pubrun.report()`.
  - Depends on: E-01
  - Expected outcome: `tests/test_report_subpackage_integrity.py` enforces host-path isolation (bare `import pubrun` and all six mode imports) and callable-subpackage coexistence for `pubrun.report.json_output`.
  - Execution state: performed

- [x] E-03 Create `tests/test_json_output.py` testing observable behavior of every public function in `pubrun.report.json_output`:
  - `resolve_output_format`: returns `None`, `"json"`, `"jsonl"`, and raises `ValueError` when both flags are `True`.
  - `build_json_envelope`: injects `schema_version == "1.0"` and `pubrun_version == pubrun.__version__` at the top level without mutating the input dict, preserves an existing non-empty non-whitespace `schema_version`, prevents `None`/empty/whitespace `schema_version` or `pubrun_version` in `payload` from overwriting the resolved headers, passes unknown additive keys through verbatim, and raises `TypeError` for non-dict `payload`.
  - `sanitize_strict_json` and `dumps_strict_json`: converts `float("nan")`, `float("inf")`, `float("-inf")` (including nested dicts, lists, tuples, and float keys) into JSON `null`, converts `Path` / `PurePath` values and dict keys to strings, preserves `bool` values, converts tuples to lists, allows shared non-circular DAG references without false cycle errors, rejects circular references with `ValueError`, and produces output parseable by `json.loads(..., parse_constant=...)` that rejects non-standard constants.
  - `emit_json`, `dumps_strict_jsonl_line`, and `emit_jsonl`: `emit_json` writes indented strict JSON with a trailing newline to `stream` (and `sys.stdout` by default) and handles `BrokenPipeError` cleanly; `emit_jsonl` emits one physical line per record even when string values contain embedded `\n`, `\r`, `\u2028`, `\u2029`, and Unicode characters, injects `schema_version` and `pubrun_version` on every line, writes zero bytes for an empty iterable, and stops consuming a generator immediately on `BrokenPipeError` without raising.
  - `iter_diff_jsonl_records`: deterministic bucket order (`added`, `removed`, `modified`, optional `same`) and sorted keys across `standard`, `list_diff`, `path_split` (including optional `note`), non-dict detail fallback, missing/non-dict buckets, and `show_same=False` omitting `same`.
  - `flatten_config_records`: deterministic lexicographic dotted-key ordering, empty nested dicts omitted, conditional `run_dir` and `finalized` fields, provenance `layer` and `overrides` attached when present (ignoring malformed non-dict provenance entries safely), and circular config dicts raising `ValueError`.
  - Standard-library-only import behavior: fresh subprocess after `import pubrun.noauto` importing `pubrun.report.json_output` verifies `pubrun.writer`, `pubrun.capture`, and `pubrun.tui` are not loaded into `sys.modules`.
  - Depends on: E-01
  - Expected outcome: `tests/test_json_output.py` passes with zero failures and zero code-pinning checks.
  - Execution state: performed

- [x] E-04 Run targeted pytest and three-platform `mypy` verification for this child plan (`tests/test_json_output.py`, `tests/test_report_subpackage_integrity.py`, and `mypy` on `linux`, `win32`, and `darwin` for `src/pubrun/report/json_output.py` and `src/pubrun/report/__init__.py`).
  - Depends on: E-02, E-03
  - Expected outcome: All targeted tests and three-platform `mypy` checks pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/report/__init__.py` defines `CallableModule` so `pubrun.report` works both as a callable `pubrun.report(name, data)` and as a subpackage exposing lazily imported submodules (`output`, `checks`, `diagnostics`, `methods`, `utils`, `reproducibility`).
- `tests/test_report_subpackage_integrity.py` checks `_REPORT_SUBMODULES` and `_REPORT_ONLY_MODULES` in fresh subprocesses across all six import modes (`auto`, `noauto`, `full`, `nopatch`, `noconsole`, `minimal`).
- `src/pubrun/writer.py::_sanitize_json_value` implements cycle-safe non-finite float sanitization; keeping an equivalent Python standard-library-only sanitizer in `src/pubrun/report/json_output.py` avoids importing `pubrun.writer` (which imports `pubrun.capture.signals` and `pubrun.config`) on CLI read paths.
- `src/pubrun/__init__.py` exposes `__version__`, and `schemas/manifest.schema.json` plus `src/pubrun/report/reproducibility.py::assess_run` (via `assess_manifest_reproducibility`) use `"schema_version": "1.0"`.
- `pyproject.toml` requires Python `>= 3.8` compatibility (avoid `list[str]` runtime annotations unless `from __future__ import annotations` is present; prefer `typing` imports compatible with Python 3.8 through 3.14 and `mypy`).

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `JSON-01` | schema-consistency; compatibility | High | Low (`new-module`) | Architect | Centralizing `schema_version` and `pubrun_version` wrapping in `pubrun.report.json_output` prevents per-command drift and preserves additive keys from sibling Wave 2 sets such as `wave2-diag`. |
| `JSON-02` | startup-isolation; zero-deps | Medium | Low (`lazy-import`) | Performance Engineer | Keeping `pubrun.report.json_output` Python standard-library-only and guarded in `tests/test_report_subpackage_integrity.py` guarantees zero startup latency impact on `import pubrun`. |

## Proposed changes (ordered, validatable)

1. `E-01`: Add `src/pubrun/report/json_output.py` and update `src/pubrun/report/__init__.py` docstring.
2. `E-02`: Register `json_output` in `tests/test_report_subpackage_integrity.py` (`_REPORT_SUBMODULES`, `_REPORT_ONLY_MODULES`, bare `import pubrun` isolation check, and same-process coexistence).
3. `E-03`: Add unit tests in `tests/test_json_output.py`.
4. `E-04`: Run targeted `pytest` and three-platform `mypy` (`linux`, `win32`, `darwin`).

## Deferred / out of scope (with reason)

- Structured payload builders for `show`, `res`, and `methods` live in child `5rjn6a` (Order 02) so Orders 01 and 02 have disjoint `Scope-Paths`.
  - Carrier: 5rjn6a
  - Carrier-Evidence: .aw/records/plans/executed/20261128-wave2-json-02-5rjn6a-structured-read-payload-builders-for-show-res-and-methods.ipd.md
- CLI subcommand wiring and exit-code enforcement live in child `27ret4` (Order 03).
  - Carrier: 27ret4
- User-facing documentation updates and whole-Set verification live in child `faez0s` (Order 04).
  - Carrier: faez0s

## Scope check

- Over-scope: none. Every file directly implements or verifies the shared RFC 8259 JSON and JSONL envelope module and its host-path isolation.
- Under-scope: none. All envelope, sanitization, streaming, diff-JSONL, and config-JSONL primitives needed by Order 03 (`27ret4`) are specified here.

## Required tests / validation

1. `python3 -m pytest tests/test_json_output.py tests/test_report_subpackage_integrity.py -v`
2. `python3 -m mypy src/pubrun/report/json_output.py src/pubrun/report/__init__.py && python3 -m mypy --platform win32 src/pubrun/report/json_output.py src/pubrun/report/__init__.py && python3 -m mypy --platform darwin src/pubrun/report/json_output.py src/pubrun/report/__init__.py`

## Spec / documentation sync

N/A for Order 01; documentation updates for `pubrun.report.json_output` and CLI JSON/JSONL contracts are owned by child `faez0s` (Order 04).

## Open questions

None. All JSON strictness rules, `schema_version` value (`"1.0"`), Python 3.8+ typing constraints, and callable-subpackage isolation requirements are verified in `pyproject.toml`, `src/pubrun/writer.py`, `src/pubrun/report/__init__.py`, and `tests/test_report_subpackage_integrity.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `python3 -m mypy src/pubrun/report/json_output.py src/pubrun/report/__init__.py` output with 0 errors and pasted `PYTHONPATH=src python3 -c "import pubrun.noauto, sys, pubrun; from pubrun.report.json_output import CLI_JSON_SCHEMA_VERSION, resolve_output_format, sanitize_strict_json, build_json_envelope, dumps_strict_json, dumps_strict_jsonl_line, emit_json, emit_jsonl, iter_diff_jsonl_records, flatten_config_records; assert pubrun.get_current_run() is None; assert not ({'pubrun.writer', 'pubrun.capture', 'pubrun.tui'} & set(sys.modules)); print('EXPORTS_OK', CLI_JSON_SCHEMA_VERSION)"` output confirming all 10 public exports work without starting a run or loading heavy capture/writer/tui modules.
  - Observed evidence: `python3 -m mypy src/pubrun/report/json_output.py src/pubrun/report/__init__.py` -> `Success: no issues found in 2 source files` (exit `0`); `PYTHONPATH=src python3 -c "import pubrun.noauto, sys, pubrun; from pubrun.report.json_output import CLI_JSON_SCHEMA_VERSION, resolve_output_format, sanitize_strict_json, build_json_envelope, dumps_strict_json, dumps_strict_jsonl_line, emit_json, emit_jsonl, iter_diff_jsonl_records, flatten_config_records; assert pubrun.get_current_run() is None; assert not ({'pubrun.writer', 'pubrun.capture', 'pubrun.tui'} & set(sys.modules)); print('EXPORTS_OK', CLI_JSON_SCHEMA_VERSION)"` -> `EXPORTS_OK 1.0` (exit `0`).
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_report_subpackage_integrity.py -v` output confirming bare `import pubrun`, all six import modes, and same-process coexistence pass with `pubrun.report.json_output` isolated from host import and importable alongside callable `pubrun.report()`.
  - Observed evidence: `python3 -m pytest tests/test_report_subpackage_integrity.py -v` -> `collected 14 items ... 14 passed in 7.50s` (exit `0`, 0 failed, 0 skipped; covers `test_report_is_callable_and_subpackage_under_every_mode[auto|noauto|full|nopatch|noconsole|minimal]`, `test_no_mode_module_shadows_a_pubrun_subpackage[auto|noauto|full|nopatch|noconsole|minimal]`, `test_bare_import_pubrun_isolates_report_only_modules`, and `test_report_call_and_submodule_coexist_same_process`).
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `python3 -m pytest tests/test_json_output.py -v` output showing all unit tests pass with zero failures and zero skips.
  - Observed evidence: `python3 -m pytest tests/test_json_output.py -v` -> `collected 40 items ... 40 passed in 0.97s` (exit `0`, 0 failed, 0 skipped).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted outputs from both commands in `## Required tests / validation` (`pytest` across `tests/test_json_output.py` and `tests/test_report_subpackage_integrity.py`, plus three-platform `mypy` on `linux`, `win32`, and `darwin` for `src/pubrun/report/json_output.py` and `src/pubrun/report/__init__.py`) exiting `0`.
  - Observed evidence: Command 1 (`python3 -m pytest tests/test_json_output.py tests/test_report_subpackage_integrity.py -v`) -> `collected 54 items ... 54 passed in 9.55s` (exit `0`, 0 failed, 0 skipped); Command 2 (`python3 -m mypy src/pubrun/report/json_output.py src/pubrun/report/__init__.py && python3 -m mypy --platform win32 src/pubrun/report/json_output.py src/pubrun/report/__init__.py && python3 -m mypy --platform darwin src/pubrun/report/json_output.py src/pubrun/report/__init__.py`) -> `Success: no issues found in 2 source files` x3 (exit `0`).
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Declared scope covers the four paths listed in `Scope-Paths` (`src/pubrun/report/json_output.py`, `src/pubrun/report/__init__.py`, `tests/test_report_subpackage_integrity.py`, `tests/test_json_output.py`). If an additional path must be edited to complete the task correctly, make the edit and justify it via `--scope-reason` at finalization (and acknowledge any declared-but-unmodified path via `--scope-ack`); stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit hr8zi7 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, in a managed lane report completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize hr8zi7`.
