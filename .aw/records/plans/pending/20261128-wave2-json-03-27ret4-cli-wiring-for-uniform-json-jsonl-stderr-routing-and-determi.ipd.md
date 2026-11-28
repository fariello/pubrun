# IPD: CLI wiring for uniform --json, --jsonl, stderr routing, and deterministic exit codes

- Date: 2026-11-28
- Kind: child
- Concern: Orders 01 (`hr8zi7`) and 02 (`5rjn6a`) provide the shared Request for Comments (RFC) 8259 JavaScript Object Notation (JSON) and JSON Lines (JSONL) envelope emitter (`src/pubrun/report/json_output.py`) and structured payload builders (`show`, `res`, `methods`), but `src/pubrun/__main__.py` does not yet expose `--json` and `--jsonl` uniformly with `schema_version` and `pubrun_version` across all seven pubrun read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`), route all warnings and notices to Standard Error (`stderr`), or enforce consistent `0`/`1`/`2` exit codes on JSON/JSONL flag conflicts.
- Scope: Wire `--json` and `--jsonl` (using lazy imports of `pubrun.report.json_output`) across `status`, `show` (and hidden alias `report`), `inspect`, `diff`, `methods`, `roots`, and `res` (and aliases `resources`, `cpu`, `mem`) in `src/pubrun/__main__.py`; update the two existing exact-key assertions in `tests/test_roots.py` and `tests/test_reproducibility_e2e.py` to recognize the versioned envelope fields; and add comprehensive end-to-end subprocess Command-Line Interface (CLI) tests in `tests/test_json_cli_output.py`.
- Scope-Paths: src/pubrun/__main__.py, tests/test_roots.py, tests/test_reproducibility_e2e.py, tests/test_json_cli_output.py
- Item-Dependencies: executed:hr8zi7, executed:5rjn6a
- Status: to-review
- Short-Description: Wire --json/--jsonl, versioned envelopes, stderr warning routing, and 0/1/2 exit codes across all seven read commands in __main__.py
- Work-Kind: feature
- Priority: medium
- From-Backlog: w5gpy9
- Set: wave2-json
- Order: 3
- Highest E allocated: 04
- Author: Antigravity
- Id: 27ret4

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (Antigravity): Authored review-ready child plan 03 for Set wave2-json from backlog item w5gpy9.
- 2026-11-28 draft (Antigravity): created.

## Goal

Ensure all seven pubrun CLI read commands (`status`, `show`/`report`, `inspect`, `diff`, `methods`, `roots`, `res`/`resources`/`cpu`/`mem`) emit strict RFC 8259 JSON or JSONL containing `schema_version` and `pubrun_version` on Standard Output (`stdout`), route every warning, notice, and banner to `stderr`, and enforce deterministic `0`/`1`/`2` exit codes.

### CLI read-command output and exit-code dispatch

```mermaid
flowchart TD
    CMD["Read command (status, show, inspect, diff, methods, roots, res)"] --> VAL{"Invalid flags (--json + --jsonl, diff + --export, roots write + --json)?"}
    VAL -->|"Yes"| E2["Write error to stderr; stdout empty; exit 2"]
    VAL -->|"No"| EXEC["Resolve runs / load manifests / hydrate"]
    EXEC --> ERR{"Missing run, corrupt manifest, lock-only error, or invalid filter?"}
    ERR -->|"Yes"| E1["Write error to stderr; stdout empty; exit 1"]
    ERR -->|"No"| WARN["Route all hydration warnings and notices to stderr"]
    WARN --> FMT{"Output mode?"}
    FMT -->|"text"| TXT["Existing human output on stdout; exit 0 (or 1 on inspect --strict)"]
    FMT -->|"json"| JOUT["emit_json with schema_version + pubrun_version on stdout; exit 0 (or 1 on inspect --strict)"]
    FMT -->|"jsonl"| JLOUT["emit_jsonl (1 compact RFC 8259 JSON object/line) on stdout; exit 0 (or 1 on inspect --strict)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Wire `status`, `roots`, `diff`, and `inspect` in `src/pubrun/__main__.py`

- [ ] E-01 Standardize `--json` and add `--jsonl` on `status`, `roots`, `diff`, and `inspect` in `src/pubrun/__main__.py` using lazy imports of `pubrun.report.json_output` (`resolve_output_format`, `emit_json`, `emit_jsonl`, `iter_diff_jsonl_records`):
  - Add a shared CLI helper `_resolve_json_mode(as_json: bool, as_jsonl: bool) -> Optional[str]` in `src/pubrun/__main__.py` that delegates to `pubrun.report.json_output.resolve_output_format` and on `ValueError` prints the error to `stderr` via `_print_error` and exits `2`.
  - **`pubrun status`**:
    - Add `--jsonl` (`action="store_true"`, `dest="as_jsonl"`) to `status_parser`, pass `as_jsonl=getattr(args, "as_jsonl", False)` into `_run_status` and `_run_status_cross_root`, and call `_resolve_json_mode(as_json, as_jsonl)` up front before scanning so `--json --jsonl` exits `2`.
    - Replace all five `_dump_strict_json` emissions in `_run_status` and `_run_status_cross_root` with `emit_json(...)` so single-run (`{"schema_version", "pubrun_version", "run"}`), single-root listing (`{"schema_version", "pubrun_version", "total_runs", "matched_runs", "runs", ["array_groups"]}`), `--job` listing, and `--all-roots` listing (`{"schema_version", "pubrun_version", "total_runs", "matched_runs", "roots", "runs", ["array_groups"]}`) all carry `schema_version: "1.0"` and `pubrun_version: __version__` while preserving every existing key.
    - Under `--jsonl`, call `emit_jsonl(...)` yielding one record per run (`{**_serialize_run_info(...), "record_type": "run"}`, preserving `"root"` under `--all-roots`), or zero lines when zero runs match.
    - Gate the text-only empty-local fallback in `_run_status` on `not as_json and not as_jsonl` so bare `pubrun status --jsonl` stays strictly local just like `pubrun status --json`.
  - **`pubrun roots`**:
    - Add `--jsonl` (`action="store_true"`, `dest="as_jsonl"`) to `roots_parser` and (with `default=argparse.SUPPRESS`) to `roots_list_parser`, matching `--json`, and pass `as_jsonl=getattr(args, "as_jsonl", False)` to `_run_roots`.
    - Call `_resolve_json_mode(as_json, as_jsonl)` at the top of `_run_roots` (exiting `2` on `--json --jsonl`).
    - Reject `--json` or `--jsonl` when `sub != "list"` (`add`, `remove`, `prune`) with `_print_error("--json and --jsonl are only supported for 'pubrun roots list'.")` and `sys.exit(2)`.
    - In `sub == "list"`: under `--json`, call `emit_json({"state_dir": str(reg_dir), "roots": entries})`; under `--jsonl`, call `emit_jsonl([{"state_dir": str(reg_dir), **entry} for entry in entries])` (emitting zero lines when empty).
  - **`pubrun diff`**:
    - Add `--jsonl` (`action="store_true"`, `dest="as_jsonl"`) to `diff_parser` and pass `as_jsonl=getattr(args, "as_jsonl", False)` to `_run_diff`.
    - Validate up front: `_resolve_json_mode(as_json, as_jsonl)` (exit `2` on conflict), reject `(as_json or as_jsonl) and export_format` with `_print_error` and `sys.exit(2)` (matching existing `--json --export` exit `2`).
    - Under `--json`: emit `emit_json(payload)` preserving `run_a`, `run_b`, `depth`, `diff` (and any additive sibling keys such as `extensions` if present) with `schema_version` and `pubrun_version`.
    - Under `--jsonl`: emit `emit_jsonl(iter_diff_jsonl_records(diff_report, run_a=name_a, run_b=name_b, depth=depth, show_same=ss_target))`.
  - **`pubrun inspect`**:
    - Add `--jsonl` (`action="store_true"`, `dest="as_jsonl"`) to `inspect_parser` and pass `as_jsonl=getattr(args, "as_jsonl", False)` to `_run_inspect`.
    - Validate `_resolve_json_mode(as_json, as_jsonl)` up front (exit `2` on conflict).
    - When `out_fmt in ("json", "jsonl")`: route any non-empty `_hydration_warnings` from `hydrate_manifest_with_report` to `stderr` via `_out.warn(w)`; emit via `emit_json(assessment)` for `--json` or `emit_jsonl([assessment])` for `--jsonl` (preserving all 10 existing assessment keys plus any additive keys such as `crash_diagnosis`, while never mutating `assess_run()`'s return dict).
    - Preserve `--strict` and `--fail-on` exit `1` behavior after emitting JSON/JSONL on stdout.
  - Depends on: none
  - Expected outcome: `status`, `roots`, `diff`, and `inspect` emit strict versioned RFC 8259 JSON and JSONL on `stdout`, route warnings/notices to `stderr`, and exit `0`/`1`/`2` deterministically.
  - Execution state: pending

### Task group 2: Wire `show`/`report`, `methods`, and `res`/`resources`/`cpu`/`mem` in `src/pubrun/__main__.py`

- [ ] E-02 Add `--json` and `--jsonl` support and stderr warning routing to `show` (plus hidden alias `report`), `methods`, and `res` (plus aliases `resources`, `cpu`, `mem`) in `src/pubrun/__main__.py`:
  - **`pubrun show` and hidden alias `pubrun report`**:
    - Add `--json` (`action="store_true"`, `dest="as_json"`) and `--jsonl` (`action="store_true"`, `dest="as_jsonl"`) to both `show_parser` and `report_parser`.
    - Validate `_resolve_json_mode(as_json, as_jsonl)` immediately upon entering `show`/`report` dispatch (before config or run resolution) so `--json --jsonl` always exits `2` on `stderr`.
    - Wire `_run_show_config(..., as_json=False, as_jsonl=False)`:
      - For `mode == "default"`: load dict via `pubrun.config.load_default_config()`; emit `emit_json({"mode": "config", "config_source": "default", "config": cfg, "provenance": None, "run_dir": None, "finalized": None})` or `emit_jsonl(flatten_config_records(cfg, config_source="default"))`.
      - For `mode == "current"`: resolve `(resolved, provenance)` via `resolve_config_with_provenance()`; emit `emit_json({"mode": "config", "config_source": "current", "config": resolved, "provenance": provenance, "run_dir": None, "finalized": None})` or `emit_jsonl(flatten_config_records(resolved, config_source="current", provenance=provenance))`.
      - For `mode == "run"`: load `config.resolved.json` and `finalized` boolean (keeping existing `_out.info` on `stderr` when `show_all` is set); emit `emit_json({"mode": "config", "config_source": "run", "config": resolved, "provenance": None, "run_dir": str(run_path_obj), "finalized": finalized})` or `emit_jsonl(flatten_config_records(resolved, config_source="run", run_dir=str(run_path_obj), finalized=finalized))`.
    - Wire `_run_report` and multi-run `show` dispatch for `--json` and `--jsonl` using `pubrun.report.diagnostics` builders (`build_show_payload`, `build_lock_only_logs_payload`, `iter_show_section_jsonl`):
      - Single-run (`RUN` provided, OR bare `show` without filters or `-n`):
        - Under `--json`: call `build_show_payload` (or `build_lock_only_logs_payload` when `RunInProgressOrCrashedError` occurs with `section == "logs"`), route every warning in `warnings` to `stderr` via `_out.warn(w)`, and emit via `emit_json(payload)`.
        - Under `--jsonl`: for `section is None`, emit `emit_jsonl([payload])`; for `section in SHOW_SECTIONS`, call `iter_show_section_jsonl(...)`, route `warnings` to `stderr`, and stream via `emit_jsonl(records)`.
      - Multi-run (`RUN` omitted AND filters or `-n` provided):
        - Under `--json`: collect all per-run payloads first (routing each run's `warnings` to `stderr`) so a failing/lock-only run exits `1` cleanly without writing partial JSON to `stdout`, then emit `emit_json({"mode": "runs", "depth": args.depth, "section": section, "matched_runs": len(items), "runs": items})`.
        - Under `--jsonl`: for `section is None`, stream one line per matched run via `emit_jsonl`; for `section in SHOW_SECTIONS`, stream section records across matched runs (each tagged with its `run_id` and `run_dir`).
      - Preserve exit `2` for unknown section or multiple sections, exit `1` for missing/corrupt/lock-only non-logs runs, and keep existing text mode byte-compatible.
  - **`pubrun methods`**:
    - Add `--json` (`action="store_true"`, `dest="as_json"`) and `--jsonl` (`action="store_true"`, `dest="as_jsonl"`) to `methods_parser`, passing both to `_run_methods` and `_run_methods_aggregate`.
    - Validate `_resolve_json_mode(as_json, as_jsonl)` up front (exit `2` on conflict).
    - In single-run and `--all` aggregate paths, route hydration warnings to `stderr` via `_out.warn(w)` (fixing `_run_methods_aggregate` where hydration warnings were previously discarded), suppress the decorative `--- Generated Computational Methods Section ---` banners in JSON/JSONL mode (keeping real notes such as skipped-corrupt-runs and large-set notices on `stderr`), build payload via `pubrun.report.methods.build_methods_payload(...)`, and emit via `emit_json(payload)` or `emit_jsonl([payload])`.
  - **`pubrun res` (aliases `resources`, `cpu`, `mem`)**:
    - Add `--json` (`action="store_true"`, `dest="as_json"`) and `--jsonl` (`action="store_true"`, `dest="as_jsonl"`) to `res_parser`, `cpu_parser`, and `mem_parser`, passing both into `_run_resources`.
    - Validate `_resolve_json_mode(as_json, as_jsonl)` up front (exit `2` on conflict).
    - In `_run_resources`, when `out_fmt in ("json", "jsonl")`, call `build_resources_payload(manifest_path, last=last, metric=metric)`, route every warning/notice in `warnings` to `stderr` via `_out.warn(w)`, and emit via `emit_json(payload)` or `emit_jsonl(iter_resources_jsonl(payload))`.
    - Keep `DiagnosticsError` exit codes (`1` for corrupt manifest or invalid `--last`, preserving existing tests) and `RunInProgressOrCrashedError` exit `1` on `stderr` with empty `stdout`.
  - Depends on: E-01
  - Expected outcome: `show`/`report`, `methods`, and `res`/`resources`/`cpu`/`mem` all emit strict versioned RFC 8259 JSON and JSONL on `stdout`, route all warnings/notices to `stderr`, and follow deterministic `0`/`1`/`2` exit codes.
  - Execution state: pending

### Task group 3: Update exact-key assertions and add end-to-end CLI test matrix

- [ ] E-03 Update the two existing exact-key assertions that pin pre-versioned JSON shapes and create `tests/test_json_cli_output.py`:
  - Update `tests/test_roots.py::TestRootsCLIAndCrossRootStatus.test_status_all_roots_global_limit_json_and_fallback` where bare `pubrun status --json` checked `assert local_json == {"total_runs": 0, "matched_runs": 0, "runs": []}`: assert `local_json["schema_version"] == "1.0"`, `local_json["pubrun_version"] == pubrun.__version__`, `local_json["total_runs"] == 0`, `local_json["matched_runs"] == 0`, `local_json["runs"] == []`, and `"roots" not in local_json`.
  - Update `tests/test_reproducibility_e2e.py::test_adequate_evidence_still_carries_non_guarantee_disclaimer` where `inspect --json` checked `assert set(a) == _EXPECTED_KEYS`: assert `_EXPECTED_KEYS.issubset(set(a))`, `a["schema_version"] == "1.0"`, and `a["pubrun_version"] == pubrun.__version__` (leaving `rerun --preflight --json`'s `j["assessment"]` check unchanged because `assess_run()` is not mutated).
  - Create `tests/test_json_cli_output.py` executing fresh subprocesses (`sys.executable -m pubrun ...`) across all seven read commands plus aliases (`status`, `show`, `report`, `inspect`, `diff`, `methods`, `roots`, `res`, `resources`, `cpu`, `mem`):
    - **Strict RFC 8259 & versioned envelope check**: parse every `--json` stdout and every line of `--jsonl` stdout with `json.loads(..., parse_constant=_reject_nonstandard)` and assert `"schema_version" == "1.0"` and `"pubrun_version" == pubrun.__version__`.
    - **All 7 commands + modes**:
      - `status`: list, single run, `--all-roots`, `--job`, empty local `--jsonl` (verifying no cross-root fallback and empty stdout with exit `0`).
      - `show` & `report`: full report (`--basic`, `--standard`, `--deep`), multi-run (`-n 2`), sections (`env`, `packages`, `logs` including lock-only logs and missing logs), and `show config`, `show run config`, `show default config` under both `--json` and `--jsonl`.
      - `inspect`: manifest mode, `--preflight`, `--strict` (exit `1` with valid JSON/JSONL still emitted on stdout), and hydration warning routed to `stderr`.
      - `diff`: 2-run diff, `--same`, identical runs (`--jsonl` emits 0 lines, exit `0`), hydration warnings routed to `stderr`.
      - `methods`: single run (`markdown` and `latex`) and `--all` aggregate (homogeneous and heterogeneous variance, corrupt-manifest skip notice on `stderr`, zero banner on `stdout`).
      - `roots`: empty registry (`--json` empty list, `--jsonl` empty stdout), populated registry (`roots --json`, `roots list --json`, `roots --jsonl`, `roots list --jsonl`).
      - `res`, `resources`, `cpu`, `mem`: samples present, `--last` window, missing `events.jsonl` (`sample_count == 0` in `--json`, empty stdout in `--jsonl`, notice on `stderr`, exit `0`).
    - **Non-finite float & ANSI-escape hygiene**: test runs with `FORCE_COLOR=1` and `--color` combined with `--json` and `--jsonl`, asserting zero `\033[` escape bytes on `stdout` and valid RFC 8259 JSON; test manifests/events with warnings/notices confirming warnings appear on `stderr` only and never contaminate `stdout`.
    - **Deterministic `0`/`1`/`2` exit-code matrix**:
      - Exit `0`: valid read invocations across all 7 commands.
      - Exit `1`: missing run, corrupt manifest, lock-only running/crashed run (non-logs), `inspect --strict` warning trigger, `res --last bogus`, empty `show`/`diff`/`methods` dir — confirming empty `stdout` on error (except `inspect --strict`).
      - Exit `2`: `--json --jsonl` on EVERY one of the 7 read commands (+ `report`, `resources`, `cpu`, `mem`), `diff --jsonl --export`, `diff --json --export`, `roots --json add <dir>`, `roots --jsonl remove <dir>`, `roots --json prune`, `show <run> bogus_section`, `status --all-roots --dir <dir>`, `status --job 1 1` — confirming error on `stderr` and empty `stdout`.
  - Depends on: E-01, E-02
  - Expected outcome: Updated tests and new end-to-end `tests/test_json_cli_output.py` pass with zero failures and zero skips.
  - Execution state: pending

- [ ] E-04 Run targeted pytest suites across all affected CLI test files and `mypy` on `src/pubrun/__main__.py`.
  - Depends on: E-03
  - Expected outcome: All targeted CLI test suites and `mypy` pass with exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/__main__.py` lazily imports report/analysis/status modules inside `_run_*` handlers and uses `_print_error` / `_out.warn` / `_out.info` (which default to `sys.stderr`) for diagnostics.
- `tests/test_roots.py::TestRootsCLIAndCrossRootStatus.test_status_all_roots_global_limit_json_and_fallback` pins bare `pubrun status --json` with exact equality (`== {"total_runs": 0, "matched_runs": 0, "runs": []}`), and `tests/test_reproducibility_e2e.py::test_adequate_evidence_still_carries_non_guarantee_disclaimer` pins `inspect --json` keys with `set(a) == _EXPECTED_KEYS`; both must be updated to accept the additive versioned envelope fields while `tests/test_reproducibility_assessment.py` and `rerun --preflight --json` remain unchanged because `assess_run()` is not mutated.
- `tests/test_cli_negative_paths.py` pins exit `1` for `res --last=bogus`, `methods --all <run_dir>`, corrupt manifests, and missing/zero-match runs, and pins exit `2` for `diff` with `> 2` runs, `diff --json --export`, and `show` unknown sections.
- `src/pubrun/__main__.py::_preprocess_argv_with_color` strips `--color` / `--no-color` globally before subcommand parsing; JSON/JSONL emitters must produce zero ANSI escapes even when `FORCE_COLOR=1` or `--color` is active.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `CLI-01` | backwards-compat; tests | High | Low (`targeted-update`) | Skeptic | Updating only the two exact-equality assertions in `tests/test_roots.py` and `tests/test_reproducibility_e2e.py` while keeping `assess_run()` unmutated preserves all existing `rerun`, `status`, `diff`, `roots`, and `inspect` contracts. |
| `CLI-02` | stream-hygiene; piping | High | Low (`stderr-only`) | Domain Expert | Suppressing decorative banners in `methods --json`/`--jsonl`, routing hydration warnings and config notices to `stderr`, and buffering multi-run `show --json` payloads before emitting prevents corrupt stdout in pipelines. |
| `CLI-03` | exit-codes; fail-closed | Medium | Low (`flag-check`) | Architect | Rejecting `--json --jsonl` on all seven read commands, `diff --jsonl --export`, and `roots --json/--jsonl` on mutating actions (`add`/`remove`/`prune`) with exit `2` closes silent flag-ignore gaps without breaking existing exit `1` tests. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/__main__.py`): Wire `--json`/`--jsonl`, versioned envelopes, stderr warning routing, and exit `2` conflict checks on `status`, `roots`, `diff`, and `inspect`.
2. `E-02` (`src/pubrun/__main__.py`): Wire `--json`/`--jsonl`, versioned envelopes, and stderr warning routing on `show`/`report`, `methods`, and `res`/`resources`/`cpu`/`mem`.
3. `E-03` (`tests/test_roots.py`, `tests/test_reproducibility_e2e.py`, `tests/test_json_cli_output.py`): Update the two exact-key assertions and add the end-to-end subprocess test matrix for all seven read commands and aliases.
4. `E-04`: Run targeted `pytest` and `mypy` verification.

## Deferred / out of scope (with reason)

- Non-read or specialized commands (`rerun`, `self-check`, `bench`, `clean`, `combined`, `meta`, `run`, `init`, `cite`, `ui`) are outside the seven read commands named by backlog item `w5gpy9`; preserving `rerun --preflight --json` keeps `tests/test_reproducibility_e2e.py` intact.
  - Carrier-Declined: Backlog item `w5gpy9` scopes explicitly to `status`, `show`, `inspect`, `diff`, `methods`, `roots`, and `res`.
- User-facing and technical documentation updates plus whole-Set verification are owned by child `faez0s` (Order 04).
  - Carrier: faez0s

## Scope check

- Over-scope: none. Every edit directly wires or tests the seven read commands (and their aliases) specified by backlog item `w5gpy9`.
- Under-scope: none. Every read command, sub-mode (`show config`, `show logs/env/packages`, `methods --all`, `status --all-roots/--job`, `roots list`, `res`/`cpu`/`mem`), stderr routing path, and `0`/`1`/`2` exit-code rule is covered.

## Required tests / validation

1. `python3 -m pytest tests/test_json_cli_output.py tests/test_roots.py tests/test_reproducibility_e2e.py tests/test_checks_commands.py tests/test_cli.py tests/test_cli_negative_paths.py tests/test_cli_diff_bugs.py tests/test_cli_seams.py tests/test_slurm_grouping.py tests/test_show_config.py tests/test_show_sections.py tests/test_methods_multi.py -v`
2. `python3 -m mypy src/pubrun/__main__.py`

## Spec / documentation sync

N/A for Order 03; documentation sync across `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` is owned by child `faez0s` (Order 04).

## Open questions

None. Every CLI parser definition, existing JSON key contract, exact-equality test, and exit-code expectation was verified directly in `src/pubrun/__main__.py`, `tests/test_roots.py`, `tests/test_reproducibility_e2e.py`, `tests/test_cli_negative_paths.py`, and `tests/test_checks_commands.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `python3 -m pytest tests/test_json_cli_output.py -k "status or roots or diff or inspect" -v` output confirming strict versioned `--json`/`--jsonl`, stderr warning routing, and `0`/`1`/`2` exit codes across `status`, `roots`, `diff`, and `inspect`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_json_cli_output.py -k "show or report or methods or res or cpu or mem" -v` output confirming strict versioned `--json`/`--jsonl`, stderr warning routing, and `0`/`1`/`2` exit codes across `show`/`report`, `methods`, and `res`/`resources`/`cpu`/`mem`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `python3 -m pytest tests/test_json_cli_output.py tests/test_roots.py tests/test_reproducibility_e2e.py -v` output showing zero failures and zero skips.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted outputs from both commands in `## Required tests / validation` (all 12 CLI test suites and `mypy src/pubrun/__main__.py` with 0 errors) exiting `0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Modify only the four paths listed in `Scope-Paths` (`src/pubrun/__main__.py`, `tests/test_roots.py`, `tests/test_reproducibility_e2e.py`, `tests/test_json_cli_output.py`). Do not expand scope; if additional edits appear necessary, STOP and report.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit 27ret4 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, finalize the plan through `aw ipd finalize 27ret4` (or report completed work and evidence so the runner finalizes the transition in a managed lane).
