# IPD: Reduce CLI cold-start, run scanning, reconciliation, and TUI overhead

- Date: 2026-11-28
- Kind: child
- Concern: performance
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/status.py, src/pubrun/reconcile/engine.py, src/pubrun/__main__.py, src/pubrun/tui/widgets/diff.py, src/pubrun/tui/widgets/sidebar.py, src/pubrun/tui/widgets/details.py, tests/test_status.py, tests/test_tui_widgets.py
- Item-Dependencies: executed:8uh9hj, executed:d30p1u
- Status: to-review
- Work-Kind: chore
- Priority: medium
- Set: a1128-perf
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: 6i97se

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess performance (Antigravity): assessed; proposed 3 performance fixes (PERF-04, PERF-06, PERF-08) plus whole-Set validation in 5 execution steps.

## Goal

Eliminate avoidable per-run filesystem `stat` syscalls, O(E) legacy Slurm scans on non-HPC manifests, duplicate manifest reads during reconciliation, eager CLI startup imports, and synchronous TUI UI-thread I/O, then verify the combined `a1128-perf` Set end to end.

```mermaid
flowchart LR
    CLI["__main__.py: lazy subcommand & version imports"] --> ST["status.py: lazy artifact stats + fast legacy Slurm check + no tracker import"]
    CLI --> REC["reconcile/engine.py: pass parsed manifest once into candidate_from_run_dir"]
    ST --> TUI["TUI widgets: cached manifest flag (diff), debounced search (sidebar), off-thread live poll (details)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Run scanning and reconciliation I/O reduction (PERF-04)

- [ ] E-01 Make artifact size stats lazy and optimize legacy Slurm scanning and file checks in `src/pubrun/status.py`, with behavioral tests in `tests/test_status.py`
  - Depends on: none
  - Expected outcome: `src/pubrun/status.py::RunInfo` populates `event_count` and `console_log_size` lazily on first access (via properties backed by a one-time `_ensure_artifact_sizes()` call) instead of calling `_populate_artifact_sizes` unconditionally during `scan_runs()` (removing 3-4 `os.stat` syscalls per run on compact `pubrun status`, `find_run`, `filter_runs`, and TUI sidebar loads). `_extract_legacy_slurm_env` uses direct membership lookups on `environment.variables` with fast rejection when no Slurm env key is present, and `_classify`/`_load_from_manifest` avoid redundant `.exists()` pre-checks before opening `manifest.json`/sidecar files. Also remove the top-level `from pubrun.tracker import Run` import (used only for `Run.LOCK_FILENAME = ".pubrun.lock"`) in favor of a local constant `_LOCK_FILENAME = ".pubrun.lock"`.
  - Execution state: pending

- [ ] E-02 Eliminate duplicate `manifest.json` reads in `src/pubrun/reconcile/engine.py::reconcile_runs`
  - Depends on: none
  - Expected outcome: In `src/pubrun/reconcile/engine.py::reconcile_runs`, when `manifest_data` is already read via `_read_json_dict_readonly` for an unfinalized run without `.pubrun.lock`, pass `manifest_data` into `candidate_from_run_dir(run_dir, manifest_data=...)` (an optional keyword parameter defaulting to `None`) so `manifest.json` is opened and JSON-parsed once per candidate instead of twice. Add a behavioral test in `tests/test_status.py` (or exercise via `tests/test_reconcile_core.py`) confirming single-read reconciliation parity.
  - Execution state: pending

### Task group 2: CLI cold-start overhead (PERF-06)

- [ ] E-03 Defer heavy CLI imports in `src/pubrun/__main__.py` so `--help`, `--version`, and subcommand dispatch avoid eager loading
  - Depends on: E-01
  - Expected outcome: `src/pubrun/__main__.py` avoids importing `pubrun.status` (and other subcommand modules) until the matching subcommand actually executes, and defers `pubrun.__version__` lookup to `--version` handling instead of evaluating it during `argparse` setup for every CLI invocation (`--help`, `status`, `diff`, etc.). `python -m pubrun --help` and `python -m pubrun status --help` load fewer modules and start faster with identical CLI help, version, and exit-code behavior.
  - Execution state: pending

### Task group 3: TUI responsiveness and whole-Set verification (PERF-08)

- [ ] E-04 Remove per-run filesystem stats in `src/pubrun/tui/widgets/diff.py::populate_dropdowns` and debounce search filtering in `src/pubrun/tui/widgets/sidebar.py::on_input_changed`, with tests in `tests/test_tui_widgets.py`
  - Depends on: E-01
  - Expected outcome: `src/pubrun/tui/widgets/diff.py::populate_dropdowns` checks `RunInfo`'s already-classified manifest state (avoiding synchronous `(Path(r.run_dir) / "manifest.json").is_file()` for every run in `runs`), and `src/pubrun/tui/widgets/sidebar.py::on_input_changed` debounces `_render_tree` rebuilds (e.g., via a short Textual `set_timer` handle cancelled on subsequent keystrokes, while keeping programmatic `filter_text` updates deterministic for tests).
  - Execution state: pending

- [ ] E-05 Move periodic live-process polling off the main UI thread in `src/pubrun/tui/widgets/details.py::refresh_live_metrics` and run whole-Set validation for `a1128-perf`
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: `src/pubrun/tui/widgets/details.py::refresh_live_metrics` avoids synchronously constructing a full `RunInfo(run_dir)` and running `is_same_process`/`get_rss_bytes`/`get_cpu_percent` (which spawn `ps` subprocesses on macOS) directly on the Textual event-loop thread every 1.0 s; instead it offloads the liveness/metric probe to a background thread worker (`run_worker(..., thread=True, exclusive=True)`) and applies the snapshot back on the UI thread if the same run is still selected. Execute the whole-Set `pytest` suite and `benchmarks/scaling_bench.py --quick` covering all changes from `8uh9hj`, `d30p1u`, and `6i97se`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/status.py::RunInfo` exposes `event_count` and `console_log_size` as attributes read by `pubrun status -v`, `--json`, and `inspect`; preserving them as lazy properties keeps 100% API compatibility while skipping `stat` calls when unread.
- `src/pubrun/reconcile/engine.py::candidate_from_run_dir` is a public helper called by tests and external code; adding an optional keyword argument `manifest_data: Optional[Dict[str, Any]] = None` keeps full backwards compatibility.
- TUI widgets use Textual (`textual` optional extra); tests in `tests/test_tui_widgets.py` test widget behavior headlessly.

## Findings

| ID | Severity | Remediation Risk | Symbol / Location | Empirical Measurement (HEAD `43ca5b7f503e`) |
|---|---|---|---|---|
| PERF-04 | Medium | Low-Medium | `src/pubrun/status.py` (`scan_runs`, `_populate_artifact_sizes`, `_apply_scheduler_from_manifest`, `_extract_legacy_slurm_env`), `src/pubrun/reconcile/engine.py::reconcile_runs` | `scan_runs` on 500 realistic manifests (80 env vars, 50 packages) took 300.12 ms with 3,001 `posix.stat` syscalls (6/run): `_populate_artifact_sizes` took 62 ms (21%, 3-4 stats/run even when unread) and `_extract_legacy_slurm_env` took 54 ms (18%, scanning all env vars on every non-Slurm manifest). `reconcile_runs` reads and parses `manifest.json` twice for every unfinalized lockless run. |
| PERF-06 | Medium | Low | `src/pubrun/__main__.py`, `src/pubrun/status.py` (`from pubrun.tracker import Run`) | `python -m pubrun --version` median 127.19 ms, `--help` median 197.09 ms, `status --help` median 137.72 ms (`-X importtime` shows `pubrun.status` loaded even for `--version`/`--help`, `importlib.metadata` + `email.message` ~14 ms loaded eagerly, and `status.py` imports `pubrun.tracker` solely for `Run.LOCK_FILENAME`). |
| PERF-08 | Low-Medium | Low | `src/pubrun/tui/widgets/diff.py::populate_dropdowns`, `src/pubrun/tui/widgets/sidebar.py::on_input_changed`, `src/pubrun/tui/widgets/details.py::refresh_live_metrics` | `populate_dropdowns` performs O(N) synchronous `.is_file()` stats per run on mount/refresh; `on_input_changed` rebuilds the entire `Tree` synchronously on every keystroke; `refresh_live_metrics` instantiates full `RunInfo(run_dir)` and runs blocking liveness/RSS/CPU probes (`ps` on macOS) every 1.0 s on the UI event loop. |

## Proposed changes (ordered, validatable)

1. `src/pubrun/status.py`: Convert `event_count` and `console_log_size` on `RunInfo` to lazy properties populated once on first access via `_ensure_artifact_sizes()`, optimize `_extract_legacy_slurm_env` for non-Slurm manifests, replace `.exists()` + `open()` pairs with EAFP `open()`, and replace `from pubrun.tracker import Run` with `_LOCK_FILENAME = ".pubrun.lock"`.
2. `src/pubrun/reconcile/engine.py`: Add optional `manifest_data: Optional[Dict[str, Any]] = None` to `candidate_from_run_dir` and pass the already-parsed manifest from `reconcile_runs`.
3. `src/pubrun/__main__.py`: Move `pubrun.status` and subcommand imports inside dispatch handlers and resolve `pubrun.__version__` lazily via a custom `argparse` action or explicit `--version` handling so `--help` and subcommands do not pay `importlib.metadata` / `email.message` startup cost.
4. `src/pubrun/tui/widgets/diff.py` & `src/pubrun/tui/widgets/sidebar.py`: Use `RunInfo`'s already-loaded manifest flag in `populate_dropdowns` and debounce keystroke-driven `_render_tree` rebuilds in `sidebar.py`.
5. `src/pubrun/tui/widgets/details.py`: Offload `refresh_live_metrics` polling onto a cancellable/exclusive Textual thread worker so the UI event loop never blocks on filesystem or `ps` subprocess calls.

## Deferred / out of scope (with reason)

- Persistent on-disk run-index cache for `status.py::scan_runs` (PERF-11): deferred in orchestrator `9ptewu` (Medium-High Remediation Risk: `functionality`/`usability`).
- Startup package indexing, runtime hot paths, and bundle redaction: handled in sibling child IPDs `8uh9hj` and `d30p1u`.

## Scope check

- Over-scope: none. Every file in `Scope-Paths` directly implements or tests PERF-04, PERF-06, or PERF-08.
- Under-scope: none. Whole-Set cross-check validation (`V-05`) covers the combined effect of `8uh9hj`, `d30p1u`, and `6i97se`.

## Required tests / validation

- Targeted unit tests: `pytest tests/test_status.py tests/test_status_bugs.py tests/test_status_clean_table.py tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py tests/test_tui.py tests/test_tui_widgets.py tests/test_tui_bugs.py`
- Whole-Set validation (after `8uh9hj` and `d30p1u`): full `pytest` suite and `python3 benchmarks/scaling_bench.py --quick`, plus 500-manifest `scan_runs` profiling and `python3 -X importtime -m pubrun --help`.

## Spec / documentation sync

N/A with reason: CLI flags, JSON outputs, reconciliation sidecar format, and TUI user-visible behavior remain unchanged.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output of `pytest tests/test_status.py tests/test_status_bugs.py tests/test_status_clean_table.py` (all passing) AND pasted profiling output of `scan_runs` on 500 realistic manifests confirming >=35% wall-time reduction from the 300.12 ms baseline and reduced `posix.stat` count when `event_count`/`console_log_size` are not accessed, while still populating them accurately on access.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted output of `pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py` (all passing) AND test output verifying `reconcile_runs` parses `manifest.json` only once per unfinalized lockless run.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output of `python3 -m pubrun --version`, `python3 -m pubrun --help`, and `python3 -X importtime -m pubrun --help` confirming `pubrun.status` and `importlib.metadata` are not loaded for `--help` and median CLI startup time is reduced from the 197.09 ms (`--help`) baseline.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted output of `pytest tests/test_tui.py tests/test_tui_widgets.py tests/test_tui_bugs.py` (all passing) verifying `populate_dropdowns` performs zero extra `.is_file()` calls per run and `sidebar` debounces rapid keystrokes without dropping the final filter value.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted output of `pytest tests/test_tui_widgets.py` verifying non-blocking `refresh_live_metrics` behavior, PLUS pasted whole-Set `pytest` summary and `python3 benchmarks/scaling_bench.py --quick` output confirming all `a1128-perf` (`8uh9hj`, `d30p1u`, `6i97se`) optimizations pass together with zero regressions.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Requires explicit human approval (`- Status: approved`) before execution. Follow `AGENTS.md`: commit only listed `Scope-Paths` via `aw commit`, paste real runner output for every `V-*` item, move this plan to `.aw/records/plans/executed/` as a post-gate lifecycle transaction, and never tag or push without explicit human instruction.
