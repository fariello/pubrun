# IPD: CLI integration for inspect crash diagnostics, --last-failed, and diff extensions with docs and verification

- Date: 2026-11-28
- Kind: child
- Concern: Orders 01 (`iagh4m`) and 02 (`9e14zx`) build the crash diagnostics engine (`src/pubrun/report/crash_diag.py`), compact `print_report` banner, and `pubrun.analysis` regression delta analyzers and renderers, but `pubrun inspect` does not yet expose crash diagnostics or `--last-failed`, `pubrun show` does not yet render a compact banner on lock-only crashed runs, `pubrun diff` does not yet wire regression deltas or `--git-diff`, and documentation plus whole-Set verification remain to be updated.
- Scope: Wire ranked crash diagnostics, `--last-failed`, and lock-only crashed-run handling into `pubrun inspect` (without adding a duplicate `diagnose` verb), wire the compact crash banner into `pubrun show`'s lock-only crash path, wire phase timing, `data_files`, contention, and opt-in `--git-diff` into `pubrun diff` in `src/pubrun/__main__.py`; add end-to-end Command-Line Interface (CLI) tests in `tests/test_diag_diff_cli.py`; synchronize `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`; and execute the whole-Set test, coverage, three-platform `mypy`, leak-sanitization, and host-import isolation verification suite for Set `wave2-diag`.
- Scope-Paths: src/pubrun/__main__.py, tests/test_diag_diff_cli.py, docs/cli.md, docs/architecture.md, docs/functional_spec.md, README.md
- Scope-Exceeded: tests/test_reproducibility_e2e.py (Update pre-existing exact-key inspect --json assertion for additive crash_diagnosis key required by bq9ba7 E-01/E-02)
- Item-Dependencies: executed:iagh4m, executed:9e14zx
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Short-Description: Wire crash diagnostics, --last-failed, lock-only crash banner, and diff regression extensions into CLI, sync docs, and run whole-Set verification
- Work-Kind: feature
- Priority: high
- From-Backlog: 89rslf
- Set: wave2-diag
- Order: 3
- Highest E allocated: 04
- Author: Antigravity
- Id: bq9ba7

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: bq9ba7 verified (set wave2-diag, attempt 1). [Scope reconciliation - out-of-scope tests/test_reproducibility_e2e.py: Update pre-existing exact-key inspect --json assertion for additive crash_diagnosis key required by bq9ba7 E-01/E-02]
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006
- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-diag from backlog item 89rslf
- 2026-11-28 draft (Antigravity): created.

## Goal

Integrate crash root-cause diagnostics and `--last-failed` into `pubrun inspect`, surface the compact crash banner on lock-only crashed runs in `pubrun show`, expose phase timing, `data_files`, contention, and `--git-diff` regression deltas in `pubrun diff`, synchronize all affected documentation, and verify the complete `wave2-diag` Set end-to-end.

### CLI dispatch flow for inspect, show, and diff extensions

```mermaid
flowchart TD
    CMD["pubrun CLI subcommand"] --> SUB{"Subcommand?"}
    SUB -->|"inspect"| IVAL{"--last-failed combined with RUN or -s/-S?"}
    IVAL -->|"Yes"| EXIT2["Print usage error to stderr; exit 2"]
    IVAL -->|"No"| ISEL["Resolve RUN, --last-failed, or latest filtered run"]
    ISEL --> IMATCH{"Matching run found?"}
    IMATCH -->|"No"| EXIT1["Print error to stderr; exit 1"]
    IMATCH -->|"Yes"| ILOCK{"Manifest present or crashed lock-only?"}
    ILOCK -->|"Live running without manifest"| EXIT1
    ILOCK -->|"Manifest or crashed lock-only"| IDIAG["assess_run (or degraded lock-only) + diagnose_run (iagh4m); emit terse, -v, or --json; apply --strict/--fail-on"]
    SUB -->|"show"| SLOCK{"Manifest present?"}
    SLOCK -->|"Yes"| SREP["print_report with compact crash banner when section is None (iagh4m)"]
    SLOCK -->|"No (crashed lock-only)"| SBAN["Print lock details + compact crash banner when section is None (before auto-closeout) + log tail on stderr"]
    SUB -->|"diff"| DVAL{"--git-diff combined with --export?"}
    DVAL -->|"Yes"| EXIT2
    DVAL -->|"No"| DRUN["compare_manifests + build_regression_deltas (9e14zx); render inline, --table, or --json"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: CLI wiring in `src/pubrun/__main__.py`

- [x] E-01 Wire crash diagnostics, `--last-failed`, lock-only crash handling, and `pubrun diff` regression extensions into `src/pubrun/__main__.py` (using lazy imports of `pubrun.report.crash_diag` and `pubrun.analysis.regression` so unrelated commands and `import pubrun` incur zero extra import cost, and adding NO duplicate `diagnose` subcommand):
  - **`pubrun inspect` parser and `_run_inspect`**:
    - Add `--last-failed` (`action="store_true"`) to `inspect_parser`, update its description and epilog examples to document crash diagnostics and `--last-failed`, and pass `last_failed=getattr(args, "last_failed", False)` in `main()`.
    - Validate `--last-failed` flag conflicts up front (exit `2` on stderr before scanning):
      - Reject `--last-failed` combined with a positional `run_dir`.
      - Reject `--last-failed` combined with `-s`/`--status` or `-S`/`--not-status`.
    - When `last_failed=True`:
      - Resolve `runs_dir = _resolve_output_base_dir(output_dir)` and fail with stderr error + exit `1` if `runs_dir` does not exist or is not a directory (matching `_get_manifest_path`).
      - Scan runs via `scan_runs(str(runs_dir), keep_manifest=False)`, apply remaining run filters (`filter_str`, `not_filter_str`, `older_than`, `exit_code`) catching `ValueError` (printing error to stderr and exiting `1`), and select the most recent run whose `status in (STATUS_FAILED, STATUS_CRASHED, STATUS_INTERRUPTED, STATUS_BROKEN_PIPE)` or `(exit_code is not None and exit_code != 0)`.
      - Note that a remote-host lock younger than 48 hours is classified `STATUS_RUNNING` by `RunInfo._load_from_lock` (`src/pubrun/status.py:811-825`), so it is never misselected as crashed.
      - If no run matches, print a clear error to stderr (`"No failed or crashed runs found..."`) and exit `1`. When a run matches, emit `_out.info(...)` (which writes to `stderr`, keeping `--json` stdout clean).
    - Support lock-only crashed runs cleanly:
      - When `_get_manifest_path` raises `RunInProgressOrCrashedError` (or when `--last-failed` selects a run lacking `manifest.json`), inspect `run_info.status`. If `run_info is not None and run_info.status == "running"`, keep the existing error message on stderr and exit `1`.
      - Otherwise (crashed lock-only run), call `diagnose_run(run_dir_path, manifest=None, lock_data=(run_info.lock_data if run_info else None), run_status="crashed")` and build a degraded lock-only assessment preserving all 10 existing keys (`schema_version`, `mode` as `"preflight"` if `preflight` else `"manifest"`, `summary`, `next_action`, `next_actions`, `disclaimer` set to `NON_GUARANTEE_DISCLAIMER`, `categories: []`, `findings` carrying a `run_not_finalized` finding with `"severity": "warn"`, `"impact": "material"`, `"code": "run_not_finalized"`, `"evidence_status": "missing"`, `"message"`, and `"suggestion"`, `parent_metadata`, and `preflight` carrying `{"requested": bool(preflight), "status": "not_checked", "counts": {"match": 0, "mismatch": 0, "portability_diff": 0, "unknown": 0, "not_checked": 0}, "checks": []}`) plus `"crash_diagnosis"`.
    - For manifest-bearing runs, compute `crash_diagnosis = diagnose_run(Path(manifest_path).parent, hydrated)` and attach `"crash_diagnosis": crash_diagnosis` to the `pubrun inspect --json` payload (preserving all 10 existing keys unchanged so existing schema and cross-surface checks pass).
    - In human text mode (`not as_json`), whenever `crash_diagnosis.get("applicable")` is `True`, print `format_crash_diagnosis_detail(crash_diagnosis, use_color=use_color)` when `show_suggestions` is `True` or `format_crash_diagnosis_terse(crash_diagnosis, use_color=use_color)` when `show_suggestions` is `False`, right after any different-host banner and header (and before the reproducibility summary). When `crash_diagnosis.get("applicable")` is `False` (healthy completed runs), keep `pubrun inspect` human output completely unchanged.
    - Keep `--strict` / `--fail-on` behavior consistent: crashed/failed runs fail `--strict`, `--fail-on warn`, and `--fail-on mismatch` via `run_outcome_incomplete` on manifest-bearing runs or `run_not_finalized` (`severity="warn"`, `impact="material"`, required by `src/pubrun/report/reproducibility.py::should_fail_strict`) on lock-only crashes, while healthy completed runs remain unaffected.
  - **`pubrun show` lock-only crash path in `_run_report`**:
    - Inside `except RunInProgressOrCrashedError as e:` in `_run_report`, when `status != "running"` and `section is None` (never emitting a crash banner for `logs`, `env`, or `packages` section extracts):
      - Lazily call `diagnose_run(run_dir_path, manifest=None, lock_data=(run_info.lock_data if run_info else None), run_status="crashed")` and `format_crash_banner(diagnosis, run_ref=(run_info.run_id if run_info and run_info.run_id else run_dir_path.name), use_color=_out.use_color(sys.stderr))` inside a defensive `try/except`.
      - Print the compact banner to `sys.stderr` right after `Status: CRASHED` (handling both `run_info is not None` and corrupt-lock `run_info is None`) and **BEFORE** `can_safely_auto_close_crashed_run` / `close_out_crashed_run` mutates disk state (and before the log tail).
  - **`pubrun diff` parser and `_run_diff`**:
    - Add `--git-diff` (`action="store_true"`) to `diff_parser`, update its help/examples, and pass `git_diff=getattr(args, "git_diff", False)` in `main()`.
    - Reject `--git-diff` combined with `--export` with a clear stderr message and exit `2` (matching `--json` + `--export`).
    - In `_run_diff` (for both text and `--json` paths, skipping `--export` which stays clean manifest key-value export), lazily import `build_regression_deltas` from `pubrun.analysis.regression` and call:
      `extensions = build_regression_deltas(manifest_a, manifest_b, run_dir_a=Path(manifest_path_a).parent, run_dir_b=Path(manifest_path_b).parent, include_git_diff=git_diff, cwd=os.getcwd())`.
    - In `--json` mode, include `"extensions": extensions` alongside existing `"run_a"`, `"run_b"`, `"depth"`, and `"diff"` keys in `_dump_strict_json(payload, indent=2)`.
    - In text mode (`print_diff`), attach `"extensions": extensions` to the dict passed to `print_diff(...)` whenever any of `phase_timing`, `data_files`, or `contention` has `has_changes is True` OR `git_diff` is `True`, so both inline and `--table` renderers display `Phase Timing Deltas`, `Data Files Deltas`, `Contention & Resource Deltas`, and (when `--git-diff` is passed) `Git Code Diff`.
  - Depends on: none
  - Expected outcome: `pubrun inspect` (`--last-failed`, crash diagnosis terse/`-v`/`--json`, lock-only crash support), `pubrun show` (compact banner on finalized and lock-only crashed runs), and `pubrun diff` (phase timing, `data_files`, contention, `--git-diff`) work cleanly through `src/pubrun/__main__.py`, and no `diagnose` subcommand exists.
  - Execution state: performed

### Task group 2: End-to-end CLI tests and documentation sync

- [x] E-02 Create `tests/test_diag_diff_cli.py` verifying observable CLI execution end-to-end in fresh subprocesses (`sys.executable -m pubrun ...`):
  - **No duplicate `diagnose` verb**: confirm `pubrun diagnose` fails with an unrecognized-command error (exit `2`) and `pubrun --help` does not list `diagnose`.
  - **`pubrun inspect` crash diagnostics & `--last-failed`**:
    - Run `pubrun inspect` on finalized failed/crashed runs covering Graphics Processing Unit (GPU) Out of Memory (OOM), host OOM, `ENOSPC`, timeout, signal abort, and network `iowait`; verify terse mode prints the top ranked cause, `-v`/`--show-suggestions` prints full itemized evidence and suggestions, and `--json` emits strict Request for Comments (RFC) 8259 JavaScript Object Notation (JSON) containing all 10 existing keys plus `"crash_diagnosis"` with ranked `candidates`.
    - Run `pubrun inspect --last-failed` in a runs directory containing a newer completed run and an older failed/crashed run; verify it skips the completed run and diagnoses the most recent failed/crashed run (both finalized and lock-only dead Process Identifier (PID) crashes, verifying `--json` stdout stays pure JSON with `--last-failed`, and `--strict` / `--fail-on mismatch` exit `1` on lock-only crashes).
    - Verify `--last-failed` combined with `-f <query>` narrows to matching failed runs, exits `1` when zero failed runs match or when `--dir` points to a non-existent directory, and exits `2` when combined with a positional `RUN` or with `-s`/`-S`.
    - Verify a live lock-only `running` run (using current test PID or spawned sleeping child PID) still exits `1` cleanly without misdiagnosing as crashed.
    - Verify a healthy `completed` run emits `crash_diagnosis.applicable == False` in `--json` and zero crash section in text output.
  - **`pubrun show` compact crash banner**:
    - Verify `pubrun show <failed_run>` prints the compact `[CRASH ]` banner before `--- Basic Information ---` (honoring `NO_COLOR` and emitting zero American National Standards Institute (ANSI) `DIM`), while `pubrun show <completed_run>` and `pubrun show <failed_run> logs|env|packages` emit zero crash banner lines.
    - Verify `pubrun show <lock_only_crashed_run>` prints the compact `[CRASH ]` banner on stderr alongside lock details and log tail (and emits zero crash banner lines for `pubrun show <lock_only_crashed_run> env|packages`).
  - **`pubrun diff` regression extensions & `--git-diff`**:
    - Create two run directories with `events.jsonl` phases, `data_files` (reordered inputs + modified digest + metadata-only change), `resources` (`load_average`, `system_memory`, `system_iowait_pct`), `filesystem` (`ext4` -> `nfs4`), and real temporary git commits.
    - Verify `pubrun diff A B`, `pubrun diff A B --table`, `pubrun diff A B --git-diff`, and `pubrun diff A B --git-diff --json` render phase timing deltas, `data_files` deltas, contention deltas (including node-wide `iowait` caveat), and real git diff stats/patch cleanly; verify `--git-diff --export` exits `2`; and verify `pubrun diff` without `--git-diff` omits `git_diff` from `extensions` and makes zero `git` subprocess calls (tested behaviorally by shadowing `git` with a failing stub on `PATH`, not by inspecting source code).
  - Depends on: E-01
  - Expected outcome: All end-to-end CLI tests in `tests/test_diag_diff_cli.py` pass with exit `0`.
  - Execution state: performed

- [x] E-03 Synchronize user-facing and technical documentation with zero added or modified Unicode em (`\u2014`) or en (`\u2013`) dashes:
  - Update `docs/cli.md`:
    - Under `docs/cli.md#inspect: Post-hoc Run Diagnosis`, document ranked crash root-cause diagnostics (`gpu_oom`, `host_oom`, `disk_space_or_quota`, `timeout`, `signal_abort`, `network_iowait`, plus fallback handling), lock-only crashed-run support, `--last-failed` (and its flag rules), `crash_diagnosis` in `--json`, and concrete examples.
    - Under `docs/cli.md#show: Diagnostic Viewer`, document the compact crash banner rendered on failed, crashed, or interrupted full reports (omitted on completed runs and `logs`/`env`/`packages` section extracts).
    - Under `docs/cli.md#diff: Semantic Comparison`, document phase timing (`events.jsonl`), semantic `data_files`, contention/resource pressure (noting `system_iowait_pct` is node-wide and indicative only), and opt-in `--git-diff` deltas (plus `extensions` in `--json` and `--git-diff` incompatibility with `--export`).
  - Update `docs/architecture.md#21. System Components` to document `report/crash_diag.py` and `analysis/regression.py` and update the `pubrun inspect`, `pubrun show`, and `pubrun diff` component entries.
  - Update `docs/functional_spec.md#11.6 Run Diagnostics (show)`, `docs/functional_spec.md#11.9 Semantic Differ (diff)`, and `docs/functional_spec.md#11.16 Post-Hoc Reproducibility Assessment (inspect)` to describe crash root-cause diagnostics, `--last-failed`, the compact `show` banner, and `diff` regression extensions.
  - Update `README.md` CLI command summaries for `inspect` and `diff` concisely.
  - Depends on: E-01
  - Expected outcome: All four documentation files accurately reflect the new capabilities with zero added Unicode em or en dashes.
  - Execution state: performed

### Task group 3: Whole-Set acceptance and regression verification

- [x] E-04 Execute whole-Set acceptance, full-suite regression, coverage, three-platform `mypy`, leak-sanitization, documentation dash check, and host-path import isolation verification across Set `wave2-diag` (`iagh4m`, `9e14zx`, `bq9ba7`):
  - Run Commands 1 through 5 in `## Required tests / validation`:
    1. Targeted Set and related test suites (`tests/test_crash_diag.py`, `tests/test_diff_regression.py`, `tests/test_diag_diff_cli.py`, `tests/test_checks_commands.py`, `tests/test_diff_usability.py`, `tests/test_cli_diff_bugs.py`, `tests/test_cli_negative_paths.py`, `tests/test_show_sections.py`, `tests/test_render.py`, `tests/test_report_subpackage_integrity.py`, `tests/test_reproducibility_assessment.py`).
    2. Full test suite with coverage threshold (`python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78`, plus `-p randomly` when `pytest-randomly` is installed).
    3. Three-platform `mypy` (`linux`, `win32`, `darwin`).
    4. Path-leak check (`python3 scripts/sanitize_paths.py --check --all`) and Unicode em/en dash check on all added/modified lines in `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`.
    5. Fresh-subprocess host-path isolation check confirming `import pubrun` loads neither `pubrun.report.crash_diag` nor `pubrun.analysis.regression`, plus wheel-packaging check confirming both new modules reside under `src/pubrun/` included by `[tool.hatch.build.targets.wheel] packages = ["src/pubrun"]`.
  - Depends on: E-02, E-03
  - Expected outcome: Every targeted suite, full suite, coverage gate (`>= 78%`), three-platform `mypy` run, leak check, dash check, and import-isolation check exits `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/__main__.py` wires subcommands inside `main()`, attaches shared run filters via `_add_run_filter_args(...)`, handles lock-only runs via `RunInProgressOrCrashedError`, uses `_dump_strict_json(...)` for RFC 8259 JSON output, and keeps CLI/report modules lazily imported inside `_run_*` handlers.
- `tests/test_checks_commands.py::test_inspect_json_ten_key_schema_and_preflight_mode` verifies that `pubrun inspect --json` contains the 10-key subset (`schema_version`, `mode`, `summary`, `next_action`, `next_actions`, `disclaimer`, `categories`, `findings`, `parent_metadata`, `preflight`) and cross-surface tests compare `categories`, `findings`, `next_action`, and `preflight` between `inspect` and `rerun --preflight`.
- `src/pubrun/status.py` defines `STATUS_FAILED`, `STATUS_CRASHED`, `STATUS_INTERRUPTED`, `STATUS_BROKEN_PIPE`, `STATUS_RUNNING`, `STATUS_COMPLETED`, and `STATUS_GHOST`.
- `AGENTS.md` prohibits Unicode em (`\u2014`) and en (`\u2013`) dashes in user-facing prose (`README.md`, `docs/*.md`), forbids code-pinning tests (`inspect`/`ast`/regex on production source), and mandates pasted actual runner output for every validation claim.
- `pyproject.toml` packages `src/pubrun` into wheels via `hatchling` (`packages = ["src/pubrun"]`) and configures `mypy` over `src/pubrun` and `pytest` over `tests/`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `CLI-01` | crash-usability; edge-case | High | Low (`fallback-path`) | Domain Expert | Real OOM and `SIGKILL` runs frequently die before writing a finalized `manifest.json`, leaving only `.pubrun.lock`, `events.jsonl`, and logs; handling dead-PID lock-only crashes in `_run_inspect` and `_run_report` ensures `--last-failed` works on hard crashes. |
| `CLI-02` | cli-compatibility; json-stability | Medium | Low (`additive-keys`) | Architect | Adding `"crash_diagnosis"` to `inspect --json` and `"extensions"` to `diff --json` preserves every pre-existing top-level key and cross-surface invariant without breaking existing scripts or tests. |
| `CLI-03` | documentation; prose-hygiene | Low | Low (`docs-sync`) | Newcomer | Updating `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` alongside CLI wiring keeps command discovery accurate while enforcing zero em/en dashes in user-facing docs. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/__main__.py`): Add `--last-failed`, crash diagnostics text/JSON rendering, and lock-only crash handling to `inspect`; add lock-only compact crash banner to `show`; add `--git-diff` and regression `extensions` wiring to `diff`.
2. `E-02` (`tests/test_diag_diff_cli.py`): Add end-to-end subprocess CLI tests covering `inspect`, `show`, `diff`, `--last-failed`, `--git-diff`, exit codes, and absence of a duplicate `diagnose` verb.
3. `E-03` (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`): Synchronize user-facing and technical documentation with zero added Unicode em or en dashes.
4. `E-04`: Run the whole-Set verification suite across `iagh4m`, `9e14zx`, and `bq9ba7`.

## Deferred / out of scope (with reason)

- Standardizing top-level `schema_version` / `pubrun_version` `--json` / `--jsonl` envelopes across all pre-existing read commands (`status`, `show`, `inspect`, `diff`, `methods`, `roots`, `res`) is tracked separately by backlog item `w5gpy9`.
  - Carrier: w5gpy9
- Out-of-band local cgroup/PID and Slurm `squeue`/`sacct` reconciliation (`pubrun status --reconcile` writing `reconciliation.json`) is tracked separately by backlog item `iq836y`.
  - Carrier: iq836y
- Adding a separate `pubrun diagnose` subcommand is explicitly excluded by backlog item `89rslf`.
  - Carrier-Declined: Backlog item `89rslf` folds crash diagnostics into `pubrun inspect` and `pubrun show` rather than adding a duplicate `diagnose` verb.

## Scope check

- Over-scope: none. Every listed file directly wires, tests, or documents backlog item `89rslf` or verifies the completed `wave2-diag` Set.
- Under-scope: none. Together with `iagh4m` (Order 01) and `9e14zx` (Order 02), every requirement of backlog item `89rslf` is implemented, documented, and verified end-to-end.

## Required tests / validation

1. `python3 -m pytest tests/test_crash_diag.py tests/test_diff_regression.py tests/test_diag_diff_cli.py tests/test_checks_commands.py tests/test_diff_usability.py tests/test_cli_diff_bugs.py tests/test_cli_negative_paths.py tests/test_show_sections.py tests/test_render.py tests/test_report_subpackage_integrity.py tests/test_reproducibility_assessment.py -v`
2. `python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78` (plus `-p randomly` when `pytest-randomly` is installed)
3. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`
4. `python3 scripts/sanitize_paths.py --check --all` and Unicode em/en dash check (`\u2014`, `\u2013`) on added/modified lines of `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md`
5. Fresh-subprocess host-path import isolation check (with `PYTHONPATH=src` and a temporary `PUBRUN_OUTPUT_DIR` so default `auto` mode exercises workspace source without leaving `./runs/` in the repo): `PYTHONPATH=src python3 -c "import os, sys, tempfile; td = tempfile.TemporaryDirectory(); os.environ['PUBRUN_OUTPUT_DIR'] = td.name; import pubrun; assert 'pubrun.report.crash_diag' not in sys.modules and 'pubrun.analysis.regression' not in sys.modules; pubrun.stop(); td.cleanup(); print('ISOLATED_OK')"`

## Spec / documentation sync

Updates `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, and `README.md` in `E-03` with zero added Unicode em or en dashes.

## Open questions

None. All CLI selector precedence, exit-code conventions (`0`/`1`/`2`), JSON payload compatibility requirements, and lock-only crash handling patterns are verified in `src/pubrun/__main__.py`, `src/pubrun/status.py`, `src/pubrun/report/reproducibility.py`, and `tests/test_checks_commands.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `python3 -m pytest tests/test_diag_diff_cli.py tests/test_checks_commands.py tests/test_cli_diff_bugs.py tests/test_cli_negative_paths.py -v` output confirming `inspect` crash diagnostics, `--last-failed`, lock-only crash handling (including `--strict` and `--fail-on mismatch`), `show` lock-only banner, `diff` regression sections, `--git-diff`, exit codes, and absence of `diagnose` verb, plus pasted 3-platform `mypy` (`linux`, `win32`, `darwin`) output on `src/pubrun/__main__.py` with 0 errors.
  - Observed evidence: `python3 -m pytest tests/test_diag_diff_cli.py tests/test_checks_commands.py tests/test_cli_diff_bugs.py tests/test_cli_negative_paths.py -v` -> `collected 179 items` ... `179 passed in 27.58s` (0 failed, 0 skipped). Three-platform `mypy` on `src/pubrun/__main__.py` (`python3 -m mypy src/pubrun/__main__.py && python3 -m mypy --platform win32 src/pubrun/__main__.py && python3 -m mypy --platform darwin src/pubrun/__main__.py`): `Success: no issues found in 1 source file` (x3, exit 0). Also updated pre-existing exact-key assertion in `tests/test_reproducibility_e2e.py::test_adequate_evidence_still_carries_non_guarantee_disclaimer` for the additive `crash_diagnosis` key (`10 passed in 13.23s`).
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_diag_diff_cli.py -v` output (and `-p randomly` when `pytest-randomly` is installed) showing zero failures and zero skips across all subprocess end-to-end CLI tests.
  - Observed evidence: `python3 -m pytest tests/test_diag_diff_cli.py -v` -> `collected 16 items` ... `16 passed in 7.89s` (0 failed, 0 skipped). `python3 -m pytest tests/test_diag_diff_cli.py -v -p randomly` (`Using --randomly-seed=530447208`, `plugins: randomly-4.1.0`) -> `collected 16 items` ... `16 passed in 7.92s` (0 failed, 0 skipped).
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff --stat -- docs/cli.md docs/architecture.md docs/functional_spec.md README.md` plus pasted Python Unicode em/en dash check command output confirming zero `\u2014` or `\u2013` characters in added lines across all four documentation files.
  - Observed evidence: `git diff --stat -- docs/cli.md docs/architecture.md docs/functional_spec.md README.md` -> `README.md | 6 +++--`, `docs/architecture.md | 10 ++++----`, `docs/cli.md | 63 ++++++++++++++++++++++++++++++++++++++++---------`, `docs/functional_spec.md | 17 ++++++++-----`, `4 files changed, 72 insertions(+), 24 deletions(-)`. Unicode em/en dash check on added lines across all four files -> `EM_EN_DASH_VIOLATIONS=0` (exit 0).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted outputs from all five validation commands in `## Required tests / validation` (targeted test suites, full `pytest` with coverage `>= 78%`, three-platform `mypy` on `linux`/`win32`/`darwin` with 0 errors, `scripts/sanitize_paths.py --check --all` passing, and fresh-subprocess `ISOLATED_OK` import check).
  - Observed evidence: (1) Targeted 11-file suite (`tests/test_crash_diag.py tests/test_diff_regression.py tests/test_diag_diff_cli.py tests/test_checks_commands.py tests/test_diff_usability.py tests/test_cli_diff_bugs.py tests/test_cli_negative_paths.py tests/test_show_sections.py tests/test_render.py tests/test_report_subpackage_integrity.py tests/test_reproducibility_assessment.py -v`) -> `collected 322 items` ... `322 passed in 34.35s`. (2) Full suite with coverage and `pytest-randomly` (`python3 -m pytest tests/ -m "not slow" --cov=src --cov-fail-under=78 -p randomly -n 4`, `Using --randomly-seed=866387596`) -> `3028 passed in 155.67s (0:02:35)`, `Required test coverage of 78% reached. Total coverage: 84.57%` (exit 0). (3) Three-platform `mypy src/pubrun` (`linux`, `--platform win32`, `--platform darwin`) -> `Success: no issues found in 83 source files` (x3, exit 0). (4) `python3 scripts/sanitize_paths.py --check --all` -> exit 0; doc dash check -> `EM_EN_DASH_VIOLATIONS=0`. (5) Fresh-subprocess host-path import isolation check -> `ISOLATED_OK` (and all 6 modes `auto`/`noauto`/`full`/`nopatch`/`noconsole`/`minimal` confirmed `OK` for both `pubrun.report.crash_diag` and `pubrun.analysis.regression`); wheel-packaging check -> `WHEEL_PACKAGING_OK ['src/pubrun']`.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until `iagh4m` and `9e14zx` are executed and explicit human approval is recorded (`aw ipd set approved bq9ba7 --by-human`). All open questions are resolved (zero open questions).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/__main__.py`, `tests/test_diag_diff_cli.py`, `docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`). Keep changes within this scope; if execution genuinely requires an additional file or leaving a declared file untouched, justify the delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Paste actual command outputs from this workspace in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Commits and push policy:** Commit only this plan's changed files via `aw commit bq9ba7 -- <paths>`. Never use `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`, never commit unrelated files, and never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize bq9ba7`; when executed manually outside a runner, run `aw ipd finalize bq9ba7` after `aw ipd lint --phase pre-transition` passes.
