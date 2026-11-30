# IPD: Reduce CLI cold-start, run scanning, reconciliation, and TUI overhead

- Date: 2026-11-28
- Kind: child
- Concern: performance
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/status.py, src/pubrun/_status_labels.py, src/pubrun/reconcile/engine.py, src/pubrun/__main__.py, src/pubrun/tui/widgets/diff.py, src/pubrun/tui/widgets/sidebar.py, src/pubrun/tui/widgets/details.py, tests/test_status.py, tests/test_reconcile_core.py, tests/test_tui_widgets.py
- Item-Dependencies: executed:8uh9hj, executed:d30p1u
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: chore
- Priority: medium
- Set: a1128-perf
- Order: 3
- Highest E allocated: 06
- Author: Antigravity
- Id: 6i97se

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 6i97se verified (set a1128-perf, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-013, PR-014, PR-015, PR-016, PR-017, PR-018, PR-019
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010, PR-011, PR-012
- 2026-11-28 /assess performance (Antigravity): assessed; proposed 3 performance fixes (PERF-04, PERF-06, PERF-08) plus whole-Set validation in 5 execution steps.

## Goal

Remove avoidable work from four command-line interface (CLI) and terminal user interface (TUI) paths that users wait on, then verify the whole `a1128-perf` Set (this implementation plan document (IPD) and its siblings `8uh9hj` and `d30p1u`) end to end:

1. **Run scanning (`pubrun status`, `find_run`, the TUI sidebar).** Every `RunInfo` that `src/pubrun/status.py::RunInfo._classify` loads from a manifest or lock file calls `RunInfo._populate_artifact_sizes`, which makes 3 to 4 `os.stat` calls per run even when no caller reads `event_count` or `console_log_size`. E-01 makes those two values lazy.
2. **Reconciliation (`pubrun reconcile`).** `src/pubrun/reconcile/engine.py::reconcile_runs` reads and parses JavaScript Object Notation (JSON) from `manifest.json` for every unfinalized run without a lock file, then `candidate_from_run_dir` reads and parses the same file again. E-02 passes the first result through.
3. **CLI cold start.** Every `pubrun` invocation, including `--help` and `--version`, imports `pubrun.status` while it builds the argument parser (`src/pubrun/__main__.py::_add_run_filter_args` imports `VALID_STATUSES`), and `pubrun.status` imports `pubrun.tracker` only for the lock file name. The module also resolves `pubrun.__version__` at import time and `pubrun.__commit__` during parser construction. E-03 removes these imports and lookups from the startup path.
4. **TUI responsiveness.** `DiffView.populate_dropdowns` checks `manifest.json` on disk for every run, `RunsSidebar.on_input_changed` rebuilds the run tree on every keystroke, and `RunDetailsView.refresh_live_metrics` builds a full `RunInfo` (including process liveness probes that run `ps` on macOS) on the user interface (UI) event-loop thread every second. E-04 and E-06 fix these.

```mermaid
flowchart LR
    E01["E-01 status.py: lazy artifact sizes + RunInfo.has_manifest"] --> E03["E-03 cold start: _status_labels.py, lock name constant, lazy version"]
    E01 --> E04["E-04 diff.py uses has_manifest; sidebar.py debounced search"]
    E02["E-02 reconcile/engine.py: one manifest read per candidate"] --> E05["E-05 whole-Set validation"]
    E03 --> E05
    E04 --> E05
    E06["E-06 details.py: live probe in a thread worker"] --> E05
    E01 --> E05
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Sibling overlap rule (applies to every item): pending plans outside Set `a1128-perf` edit some of the same modules (`ycln5u` adds `Escape`/`Enter` handling and zero-match search text in `sidebar.py`; `9y3v5i` adds markup-safe label coercion in `diff.py::populate_dropdowns` and `sidebar.py::_render_tree`; `yr2aww` posts a run-finalized message in `details.py::refresh_live_metrics` and tests it in `tests/test_tui_bugs.py`; `h3m06z` edits `__main__.py`, `diff.py`, and `details.py`; `hm25wu` and `hs7ist` edit `reconcile/engine.py`; `8h0pq4` tests `candidate_from_run_dir`). Before editing a function, read the live code and merge with any already-landed sibling change instead of overwriting it, keeping both behaviors and both sets of tests.

### Task group 1: Run scanning and reconciliation I/O reduction (PERF-04)

- [x] E-01 Make `RunInfo` artifact sizes lazy and record manifest presence in `src/pubrun/status.py`, with behavioral tests in `tests/test_status.py`
  - Depends on: none
  - Expected outcome:
    1. **Baseline first.** Before editing, run the scan timing script described in V-01 on the unchanged tree and keep its output for V-01.
    2. **Lazy sizes.** `RunInfo.event_count` and `RunInfo.console_log_size` become properties with setters backed by private attributes (`_event_count`, `_console_log_size`). The two places that call `self._populate_artifact_sizes()` today (the success paths of `RunInfo._load_from_manifest` and `RunInfo._load_from_lock`) instead mark the run as eligible for size lookup. The first read of either property on an eligible run calls `_populate_artifact_sizes()` once; `_populate_artifact_sizes()` clears the pending-lookup flag unconditionally at entry, guards `self.run_dir is None`, and assigns the backing private attributes so a run with no artifact files (both values remaining `None`) never re-stats on later reads. A run that was never eligible (no manifest and no lock, a JSON or `OSError` failure path, or a `RunInfo._make_degraded` result) keeps returning `None` without any `stat` call, as today. A setter call stores the value and suppresses the lazy lookup. The values on first access equal what `_populate_artifact_sizes` computes today; for a still-running run they reflect the files at first access instead of at construction.
    3. **Manifest presence flag.** `RunInfo.__init__` sets a public `has_manifest: bool = False`. `RunInfo._classify` replaces `manifest_path.exists()` with `manifest_path.is_file()` and stores the result in `self.has_manifest`; the classification branches and their order stay unchanged. `RunInfo._make_degraded` sets `has_manifest` from one `(run_dir / "manifest.json").is_file()` probe wrapped in its own inner `try ... except OSError: info.has_manifest = False` (matching the existing `info.run_id` guard) so an unreadable directory still returns the degraded `RunInfo` instead of `None`, while keeping today's diff dropdown behavior for readable degraded runs.
    4. **Tests in `tests/test_status.py`:** (a) constructing `RunInfo` and calling `scan_runs(..., keep_manifest=False)` makes no `os.stat` call on `events.jsonl`, `stdout.log`, `stderr.log`, or `console.log` until a caller reads `event_count` or `console_log_size`, and reading both properties a second time (including on a run with no artifact files) makes zero additional `os.stat` calls (count calls by wrapping `pubrun.status.os.stat` and filtering on those file names); (b) the existing `TestScalableScanningAndSelectors.test_completed_run_populates_event_count_and_console_log_size` values still hold on first access; (c) a run directory with neither manifest nor lock, and a `RunInfo._make_degraded` result (including when `is_file()` raises `OSError`), report `None` for both properties and return a non-`None` degraded `RunInfo` with `has_manifest is False`; (d) `has_manifest` is `True` for a run with a regular `manifest.json` (completed run, and lock plus manifest) and `False` for a lock-only run and for a run whose `manifest.json` is a directory (that run's `status` stays `crashed`, as today).
    5. Do not change `_extract_legacy_slurm_env`, `_load_reconciliation_sidecar`, or the lock and manifest classification order. See Deferred for the reasons.
  - Execution state: performed

- [x] E-02 Eliminate the duplicate `manifest.json` read in `src/pubrun/reconcile/engine.py::reconcile_runs`, with a behavioral test in `tests/test_reconcile_core.py`
  - Depends on: none
  - Expected outcome: `candidate_from_run_dir(run_dir, manifest_data: Optional[Dict[str, Any]] = None)` gains an optional keyword argument. The function keeps its existing `has_lock` and `has_manifest` filesystem probes unchanged. When `has_manifest` is `True` and the caller supplied a dict, the function uses that dict instead of calling `_read_json_dict_readonly(manifest_path)`; in every other case it behaves exactly as today. In `reconcile_runs`, initialize `prefetched_manifest: Optional[Dict[str, Any]] = None` at the start of every `for run_dir` iteration before `if not has_any_lock:` so a previous iteration's dict can never leak into a subsequent locked run; in the lockless branch, assign `prefetched_manifest = manifest_data` only when `_read_json_dict_readonly` returned a dict (that helper refuses symlinks and non-regular files, so the passed data has the same trust as a fresh read) and pass `manifest_data=prefetched_manifest` to `candidate_from_run_dir`. A new test in `tests/test_reconcile_core.py` wraps `pubrun.reconcile.engine._read_json_dict_readonly` with a call counter, runs `reconcile_runs` on a batch containing an unfinalized lockless run directory with `manifest.json` followed by a locked run directory with its own distinct `manifest.json`, and asserts that the lockless run's manifest path was read exactly once, that the lockless candidate has the same field values as `candidate_from_run_dir(run_dir)` called without `manifest_data`, and that the following locked run's candidate carries its own manifest fields rather than the preceding run's.
  - Execution state: performed

### Task group 2: CLI cold-start overhead (PERF-06)

- [x] E-03 Keep `pubrun.status`, `pubrun.tracker`, and version resolution off the CLI startup path (`src/pubrun/__main__.py`, `src/pubrun/status.py`, new `src/pubrun/_status_labels.py`)
  - Depends on: E-01
  - Expected outcome:
    1. **Baseline first.** Before editing, capture on the unchanged tree: the stdout and exit code of `python3 -m pubrun --version`, `python3 -m pubrun --help`, and `python3 -m pubrun status --help`, and the median of 5 wall-clock runs of `python3 -m pubrun --help`. Keep them for V-03.
    2. **Status labels module.** New module `src/pubrun/_status_labels.py` holds the seven `STATUS_*` string constants and the `VALID_STATUSES` tuple, and imports nothing from `pubrun`. `src/pubrun/status.py` imports these names from it, so `pubrun.status.VALID_STATUSES` and every `pubrun.status.STATUS_*` name remain importable and are the same objects. `_add_run_filter_args` in `__main__.py` imports `VALID_STATUSES` from `pubrun._status_labels`.
    3. **Lock name constant.** `src/pubrun/status.py` removes `from pubrun.tracker import Run` and uses a module constant `_LOCK_FILENAME = ".pubrun.lock"` at all four former `Run.LOCK_FILENAME` sites (`RunInfo._classify`, `can_safely_auto_close_crashed_run`, `close_out_crashed_run`, and `_inspect_run_lock`). `src/pubrun/reconcile/engine.py::_LOCK_FILENAME` is the existing precedent.
    4. **Lazy version.** `__main__.py` removes the module-level `from pubrun import __version__`. The `--version` option uses a custom `argparse.Action` subclass with `nargs=0`, `default=argparse.SUPPRESS`, and `help="show program's version number and exit"` (preserving `argparse._VersionAction` help text, namespace omission, and Python 3.8+ / `mypy` `__call__` typing). Its `__call__` resolves `pubrun.__version__` and `pubrun.__commit__` only when `--version` is given, writes the exact same three-line text with a single trailing newline to `sys.stdout` (via `parser._print_message(..., sys.stdout)` or `sys.stdout.write`), and calls `parser.exit()`. The two `"pubrun_version": __version__` payload fields in `__main__.py::_run_bundle` read the version through a local import inside that function. `main()` no longer reads `pubrun.__commit__` while building the parser.
    5. **Tests in `tests/test_status.py`:** assert `pubrun.status.VALID_STATUSES is pubrun._status_labels.VALID_STATUSES` and `pubrun.status._LOCK_FILENAME == pubrun.tracker.Run.LOCK_FILENAME`. Existing `tests/test_cli.py` version tests cover the `--version` text.
  - Execution state: performed

### Task group 3: TUI responsiveness and whole-Set verification (PERF-08)

- [x] E-04 Use `RunInfo.has_manifest` in `src/pubrun/tui/widgets/diff.py::DiffView.populate_dropdowns` and debounce search in `src/pubrun/tui/widgets/sidebar.py::RunsSidebar.on_input_changed`, with tests in `tests/test_tui_widgets.py`
  - Depends on: E-01
  - Expected outcome:
    1. `populate_dropdowns` selects comparable runs with `getattr(r, "has_manifest", False)` instead of `(Path(r.run_dir) / "manifest.json").is_file()`, so it makes no filesystem call per run. The option labels, values, and selection rules stay unchanged (preserving any sibling markup-safety coercion if `9y3v5i` has landed).
    2. `on_input_changed` for `#runs-search` cancels any pending search timer and starts a new one with `self.set_timer(_SEARCH_DEBOUNCE_SECONDS, ...)`, where `_SEARCH_DEBOUNCE_SECONDS` is a module constant (for example 0.15 seconds). When the timer fires, it clears its handle, checks `self.is_mounted`, and calls `_render_tree` with the current `#runs-search` value read at that moment, so the last value typed always wins and unmounted teardowns never raise. `load_runs(filter_text)` cancels any pending search timer and renders immediately, so a stale timer can never overwrite a fresh scan or error leaf. If sibling `ycln5u`'s `Input.Submitted` handler is present on `#runs-search`, flush any pending debounce timer before selecting the first match.
    3. Tests: existing sidebar search tests (`TestRunsSidebar.test_search_filters_by_script_and_run_id_case_insensitively` and the search test that counts `scan_runs` calls) change only how long they wait after setting `search.value` (for example `await pilot.pause(_SEARCH_DEBOUNCE_SECONDS * 2)`); their assertions stay unchanged. New tests: (a) three rapid `search.value` changes followed by one wait produce exactly one tree rebuild, showing the final filter (count rebuilds by wrapping `RunsSidebar._render_tree`), and calling `load_runs()` while a search timer is pending cancels that timer so no second rebuild fires; (b) `populate_dropdowns` makes zero `Path.is_file` calls on `manifest.json` paths (count by wrapping `pathlib.Path.is_file`) and excludes a run whose `has_manifest` is `False`.
  - Execution state: performed

- [x] E-06 Move the live-run probe in `src/pubrun/tui/widgets/details.py::RunDetailsView.refresh_live_metrics` off the UI event-loop thread, with tests in `tests/test_tui_widgets.py`
  - Depends on: none
  - Expected outcome:
    1. `refresh_live_metrics` stays the 1.0-second interval callback. It returns at once when `self.run_info` is `None`, the selected run is not running, or a probe started earlier has not finished.
    2. Otherwise it sets the in-flight marker and starts `self.run_worker(<probe>, thread=True, exclusive=True, group="live-metrics")`. The probe builds `RunInfo(run_dir, keep_manifest=False)` in the worker thread (same call and arguments as today) and swallows exceptions, as today, so a transient error keeps the last view.
    3. The probe hands the result to the UI thread (for example with `self.app.call_from_thread`), wrapping `call_from_thread` in `try ... except Exception` so an app shutdown or unmounted widget while the probe is running never surfaces an unhandled worker exception. On the UI thread, the result is applied only if `self.is_mounted`, `self.run_info is not None`, and `self.run_info.run_dir == probed_run_dir` (stale-selection and teardown guard). Applying keeps today's branches: a run that is no longer running goes to `self.display_run(refreshed)`; a running run replaces `self.run_info` and calls `self.update_general_pane()`. Any notification added to the finished branch (sibling plan `yr2aww` E-04 adds one) therefore still runs on the UI thread; if `yr2aww` has already landed, preserve its message post inside this branch.
    4. The worker clears the in-flight marker in a `finally:` block after `call_from_thread` finishes or fails, so the marker is always cleared whether the probe succeeded, failed, was discarded by the guard, or hit teardown.
    5. Tests: the two existing `refresh_live_metrics` tests in `tests/test_tui_widgets.py` change only by waiting for the worker (for example `await app.workers.wait_for_complete()` followed by `await pilot.pause()`) before each assertion; their assertions stay unchanged (if `yr2aww` E-04's test in `tests/test_tui_bugs.py` has landed and calls `refresh_live_metrics()`, add the same wait there and record it with `--scope-reason`). New tests: (a) a wrapped `pubrun.tui.widgets.details.RunInfo` records `threading.get_ident()` and the test asserts that it differs from the event-loop thread; (b) selecting a different run while a probe is blocked (the wrapper waits on a `threading.Event`) leaves the newly selected run displayed after the probe completes.
  - Execution state: performed

- [x] E-05 Run whole-Set validation for `a1128-perf`
  - Depends on: E-01, E-02, E-03, E-04, E-06
  - Expected outcome: after `8uh9hj` and `d30p1u` are in `.aw/records/plans/executed/` and E-01 to E-04 and E-06 are performed, the full randomized test suite (`python3 -m pytest tests/ -p randomly`), benchmark and compatibility tests (`python3 -m pytest benchmarks/test_*.py tests/test_compatibility.py -p randomly`), cross-platform static type checks (`mypy`, `mypy --platform win32`, `mypy --platform darwin`), and `python3 benchmarks/scaling_bench.py --quick` run on the combined tree and complete with zero failures and zero errors.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/status.py::RunInfo` exposes `event_count` and `console_log_size` as attributes read by `src/pubrun/status.py::render_verbose_list` (`pubrun status -v`), `src/pubrun/__main__.py::_serialize_run_info` (JSON output, via `getattr`), and `src/pubrun/status.py::render_inspect`. Properties with setters keep these reads working while skipping `stat` calls when no caller reads them.
- `src/pubrun/status.py::RunInfo._populate_artifact_sizes` is called from the success paths of `RunInfo._load_from_manifest` and `RunInfo._load_from_lock`, that is, during `RunInfo` construction, not in `scan_runs` itself.
- `src/pubrun/reconcile/engine.py::candidate_from_run_dir` is a public helper called by tests and by sibling plan `8h0pq4`'s new tests; adding an optional keyword argument keeps every existing call valid.
- `src/pubrun/reconcile/engine.py::_LOCK_FILENAME` already duplicates `pubrun.tracker.Run.LOCK_FILENAME` to avoid importing the tracker; E-03 follows that precedent and adds a parity test.
- `src/pubrun/core.py` imports `pubrun.tracker` only under `TYPE_CHECKING`, so `pubrun.status` is what pulls the tracker into CLI startup (measured at review: `pubrun.tracker` 26 ms cumulative inside `pubrun.status` 75 ms cumulative for `python3 -m pubrun --version`).
- TUI widgets use Textual (`textual>=0.80.0`, optional extra); `tests/test_tui_widgets.py` drives widgets headlessly with `pilot`. No widget in `details.py` uses Textual workers today.
- `capture/environment.py` writes `environment.variables` as a list sorted by name, and `capture/scheduler.py` writes a `scheduler` section only inside a Slurm allocation, so a non-high-performance-computing (HPC) manifest always reaches the list scan in `_extract_legacy_slurm_env`.
- Continuous integration (CI) runs `pytest tests/ -v -p randomly`, `pytest .github/scripts/ benchmarks/test_*.py tests/test_compatibility.py -v -p randomly`, and `mypy`, `mypy --platform win32`, and `mypy --platform darwin` over `src/pubrun` (`.github/workflows/ci.yml:45, 61, 257-262`). `pyproject.toml` sets `packages = ["src/pubrun"]`, so `src/pubrun/_status_labels.py` is packaged automatically and checked by `mypy`.

## Findings

| ID | Severity | Remediation Risk | Symbol / Location | Empirical Measurement (HEAD `43ca5b7f503e`) |
|---|---|---|---|---|
| PERF-04 | Medium | Low-Medium | `src/pubrun/status.py` (`scan_runs`, `_populate_artifact_sizes`, `_apply_scheduler_from_manifest`, `_extract_legacy_slurm_env`), `src/pubrun/reconcile/engine.py::reconcile_runs` | `scan_runs` on 500 realistic manifests (80 env vars, 50 packages) took 300.12 ms with 3,001 `posix.stat` syscalls (6/run): `_populate_artifact_sizes` took 62 ms (21%, 3-4 stats/run even when unread) and `_extract_legacy_slurm_env` took 54 ms (18%, scanning all env vars on every non-Slurm manifest). `reconcile_runs` reads and parses `manifest.json` twice for every unfinalized lockless run. Review re-measurement on 2026-11-29 without a profiler (500 local runs, median of 7 scans, 99.7 ms): disabling `_populate_artifact_sizes` saved 21.0%; disabling `_extract_legacy_slurm_env` saved 7.2%, so the 18% figure was inflated by profiler overhead. |
| PERF-06 | Medium | Low | `src/pubrun/__main__.py`, `src/pubrun/status.py` (`from pubrun.tracker import Run`) | `python -m pubrun --version` median 127.19 ms, `--help` median 197.09 ms, `status --help` median 137.72 ms (`-X importtime` shows `pubrun.status` loaded even for `--version`/`--help`, `importlib.metadata` + `email.message` ~14 ms loaded eagerly, and `status.py` imports `pubrun.tracker` solely for `Run.LOCK_FILENAME`). Review trace on 2026-11-29: the `pubrun.status` import comes from `__main__.py::_add_run_filter_args` (`from pubrun.status import VALID_STATUSES`) while `main()` builds the `inspect` subparser; the subcommand handlers already import `pubrun.status` lazily. |
| PERF-08 | Low-Medium | Low | `src/pubrun/tui/widgets/diff.py::populate_dropdowns`, `src/pubrun/tui/widgets/sidebar.py::on_input_changed`, `src/pubrun/tui/widgets/details.py::refresh_live_metrics` | `populate_dropdowns` performs O(N) synchronous `.is_file()` stats per run on mount/refresh; `on_input_changed` rebuilds the entire `Tree` synchronously on every keystroke; `refresh_live_metrics` instantiates full `RunInfo(run_dir)` and runs blocking liveness/RSS/CPU probes (`ps` on macOS) every 1.0 s on the UI event loop. |

## Proposed changes (ordered, validatable)

1. `src/pubrun/status.py` (E-01): make `event_count` and `console_log_size` lazy properties for eligible runs, and record `RunInfo.has_manifest` from the existing manifest probe.
2. `src/pubrun/reconcile/engine.py` (E-02): add optional `manifest_data` to `candidate_from_run_dir` and pass the dict that `reconcile_runs` already read.
3. `src/pubrun/_status_labels.py`, `src/pubrun/status.py`, `src/pubrun/__main__.py` (E-03): move the status label constants to a dependency-free module, replace the tracker import with `_LOCK_FILENAME`, and resolve `__version__` and `__commit__` only when needed.
4. `src/pubrun/tui/widgets/diff.py` and `src/pubrun/tui/widgets/sidebar.py` (E-04): use `RunInfo.has_manifest` in `populate_dropdowns` and debounce keystroke-driven `_render_tree` rebuilds.
5. `src/pubrun/tui/widgets/details.py` (E-06): run the `refresh_live_metrics` probe in a Textual thread worker with a stale-selection guard.
6. Whole-Set validation (E-05).

## Deferred / out of scope (with reason)

- Persistent on-disk run-index cache for `status.py::scan_runs` (PERF-11): deferred in orchestrator `9ptewu` (Medium-High Remediation Risk: `functionality`/`usability`).
  - Carrier: 9ptewu
- Startup package indexing and runtime hot paths (PERF-01, PERF-03, PERF-05, PERF-07): handled in sibling child IPD `8uh9hj`.
  - Carrier: 8uh9hj
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-perf-01-8uh9hj-accelerate-startup-package-indexing-and-runtime-hot-paths.ipd.md
- Bundle redaction and share-safety scanning (PERF-02, PERF-09): handled in sibling child IPD `d30p1u`.
  - Carrier: d30p1u
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-perf-02-d30p1u-optimize-bundle-redaction-and-share-safety-scanning.ipd.md
- Faster `_extract_legacy_slurm_env` scanning (part of PERF-04 as assessed). The list format that `capture/environment.py` writes needs a full scan to prove that no Slurm variable is present, and manifests carry no marker that shows whether a `scheduler` section would have been written. A review probe of a micro-optimized loop with identical results was 21% slower than the current function (10.5 versus 8.7 microseconds per 80-variable manifest), and the whole scan is 7.2% of `scan_runs` time without a profiler.
  - Carrier-Declined: no mechanism with identical results was demonstrated, and the measured share is small; reopen only with a demonstrated mechanism.
- Replacing the `.exists()` checks in `RunInfo._classify` with try-and-open logic, and touching the symlink and `is_file` guards in `_load_reconciliation_sidecar`. The guards enforce the read-only, no-symlink sidecar rule, and restructuring the lock and manifest branches risks wrong run status for at most one saved `stat` call per run. E-01 keeps one probe and records it as `has_manifest`.
  - Carrier-Declined: the saving is at most one `stat` call per run and the classification and symlink guards are correctness rules.
- Moving the other synchronous TUI calls (`copy_to_clipboard`, `archive_selected_run`, `run_bulk_prune`, `read_resource_series`) to thread workers is part of `BUG-53`, which sibling plan `yr2aww` (Set `a1128-bugs`) defers with Medium-High risk. E-06 covers only `refresh_live_metrics`, with the guards that deferral names (stale-selection check and test waiting rules).
  - Carrier: yr2aww

## Scope check

- Over-scope: none after review. The legacy Slurm scan change and the `_classify` try-and-open rewrite were removed (see Deferred).
- Under-scope: none. `tests/test_reconcile_core.py` was added for the E-02 test, and `src/pubrun/_status_labels.py` was added because the startup import of `pubrun.status` comes from parser construction, not from command handlers. Whole-Set validation (E-05, V-05) covers the combined effect of `8uh9hj`, `d30p1u`, and `6i97se`.

## Required tests / validation

- Targeted unit tests: `python3 -m pytest tests/test_status.py tests/test_status_bugs.py tests/test_status_clean_table.py tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py tests/test_cli.py tests/test_cli_negative_paths.py tests/test_tui.py tests/test_tui_widgets.py tests/test_tui_bugs.py`
- Startup checks: `python3 -X importtime -m pubrun --help`, `python3 -X importtime -m pubrun --version`, and before and after output comparisons (V-03).
- Type checks: `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
- Whole-Set validation (after `8uh9hj` and `d30p1u`): `python3 -m pytest tests/ -p randomly`, `python3 -m pytest benchmarks/test_*.py tests/test_compatibility.py -p randomly`, all three `mypy` commands, and `python3 benchmarks/scaling_bench.py --quick`. The 3-OS by Python 3.8 to 3.14 CI matrix runs only after a maintainer pushes; record it as outstanding in V-05 and do not claim it.

## Spec / documentation sync

N/A with reason: CLI flags, help and version text, JSON outputs, and the reconciliation sidecar format stay unchanged. `RunInfo.has_manifest` and the `candidate_from_run_dir` keyword are additive. The only user-visible change is that TUI search results update after a short pause in typing (E-04); no document under `docs/` or `README.md` describes search timing (checked at review with a search for `runs-search`, `scan_runs`, and startup timing in `docs/`).

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: (1) Pasted output of `python3 -m pytest tests/test_status.py tests/test_status_bugs.py tests/test_status_clean_table.py -v` with every test passing, including the four E-01 test groups (artifact files not stat-ed before access and not re-stat-ed on repeat reads even when missing; values on first access; `None` for ineligible and degraded runs including when `is_file()` raises `OSError`; `has_manifest` cases). (2) Pasted output of a throwaway timing script kept outside the repository (not committed) that builds 500 completed run directories, each with `manifest.json`, `events.jsonl`, `stdout.log`, and `stderr.log`, and prints the median of 7 `pubrun.status.scan_runs(<dir>, keep_manifest=False)` timings plus the number of `os.stat` calls on the four artifact file names during one scan. Paste the run on the unchanged tree (captured before editing, E-01 step 1) and the run after E-01 on the same machine: the after artifact-file `stat` count must be 0 (before: 3 or 4 per run), and the after median must be lower than the before median (code path: `scan_runs` -> `RunInfo._classify` -> `RunInfo._load_from_manifest`).
  - Observed evidence:
    ```text
    # (1) python3 -m pytest tests/test_status.py tests/test_status_bugs.py tests/test_status_clean_table.py -v
    tests/test_status.py::TestScalableScanningAndSelectors::test_completed_run_populates_event_count_and_console_log_size PASSED
    tests/test_status.py::TestScalableScanningAndSelectors::test_keep_manifest_false_and_load_manifest_on_demand PASSED
    tests/test_status.py::TestScalableScanningAndSelectors::test_find_run_with_runs_arg_fast_path_and_recency_1000 PASSED
    tests/test_status.py::TestScalableScanningAndSelectors::test_lazy_artifact_sizes_defer_and_cache_stat_calls PASSED
    tests/test_status.py::TestScalableScanningAndSelectors::test_ineligible_and_degraded_runs_skip_artifact_stats_and_set_has_manifest PASSED
    tests/test_status.py::TestScalableScanningAndSelectors::test_has_manifest_cases PASSED
    tests/test_status.py::TestScalableScanningAndSelectors::test_status_labels_identity_and_lock_filename_parity PASSED
    ============================= 220 passed in 7.46s ==============================

    # (2) Throwaway 500-run scan benchmark (before E-01 vs after E-01 on same machine, PYTHONPATH=src)
    # Before E-01 (unchanged tree d80ce30):
    runs=500 artifact_stat_calls=1500 timings_ms=[120.05, 144.0, 137.74, 126.27, 116.92, 122.92, 115.18] median_ms=122.92
    # After E-01:
    runs=500 artifact_stat_calls=0 timings_ms=[108.42, 114.09, 102.06, 83.48, 86.13, 97.41, 91.15] median_ms=97.41
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted output of `python3 -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py -v` with every test passing, including the E-02 test that asserts exactly one `_read_json_dict_readonly` call on the `manifest.json` path of an unfinalized lockless run during `reconcile_runs`, field equality with `candidate_from_run_dir(run_dir)` called without `manifest_data`, and no cross-run `manifest_data` leakage into a subsequent locked run in the same batch.
  - Observed evidence:
    ```text
    # python3 -m pytest tests/test_reconcile_core.py tests/test_reconcile_local.py tests/test_reconcile_slurm.py tests/test_reconcile_cli.py -v
    tests/test_reconcile_core.py::TestManifestPrefetchDeduplication::test_reconcile_runs_reads_unfinalized_manifest_once_and_isolates_subsequent_locked_run PASSED
    ======================== 167 passed, 1 skipped in 8.58s ========================
    # Skipped (1): TestWindowsCaseInsensitiveRunDirKeys::test_norm_nonresolving_native_windows_case_and_separators (native Windows only; running on Linux).
    ```
    Note: sibling plan `hm25wu` already removed the `if not has_any_lock:` guard in `reconcile_runs` so `manifest.json` is read once up front for every run directory; `reconcile_runs` now initializes `prefetched_manifest = None` on each loop iteration and passes the validated dict to `candidate_from_run_dir(run_dir, manifest_data=prefetched_manifest)`, eliminating the duplicate read for both lockless and locked runs while preserving `hm25wu`'s post-adapter terminal TOCTOU re-check.
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: (1) Pasted output of `python3 -X importtime -m pubrun --help 2>&1 >/dev/null | grep -E "pubrun\.(status|tracker)$|importlib\.metadata$"` and of the same command for `status --help`, both printing nothing. (2) Pasted output of `python3 -X importtime -m pubrun --version 2>&1 >/dev/null | grep -E "pubrun\.(status|tracker)$"` printing nothing. (3) A pasted `diff` of the before (E-03 step 1) and after stdout of `python3 -m pubrun --version`, `python3 -m pubrun --help`, and `python3 -m pubrun status --help`, showing no difference, with exit code 0 for each. (4) The before and after medians of 5 runs of `python3 -m pubrun --help`; the after median must be lower. (5) Pasted output of `python3 -m pytest tests/test_cli.py tests/test_cli_negative_paths.py tests/test_status.py -v` with every test passing, including the E-03 identity and lock-name parity tests (code path: `__main__.main` -> `_add_run_filter_args`).
  - Observed evidence:
    ```text
    # (1)-(4) Cold-start importtime, stdout diff, and wall-clock median (PYTHONPATH=src)
    === importtime --help ===
    (no matches)
    === importtime status --help ===
    (no matches)
    === importtime --version ===
    (no matches)
    === stdout & exit code diffs ===
    before_version_rc=0  after_version_rc=0  version_diff=clean
    before_help_rc=0     after_help_rc=0     help_diff=clean
    before_status_help_rc=0  after_status_help_rc=0  status_help_diff=clean
    === timing before vs after (5 runs of python3 -m pubrun --help) ===
    before_help_ms=[129.9, 127.52, 139.63, 129.8, 135.81] median_ms=129.90
    after_help_ms=[108.45, 103.33, 105.95, 120.16, 105.44] median_ms=105.95

    # (5) python3 -m pytest tests/test_cli.py tests/test_cli_negative_paths.py tests/test_status.py -v
    tests/test_cli.py::TestCliHelp::test_version_exits_zero PASSED
    tests/test_cli.py::TestCliHelp::test_version_prints_version_string PASSED
    tests/test_cli.py::TestCliHelp::test_version_includes_commit_when_available PASSED
    tests/test_status.py::TestScalableScanningAndSelectors::test_status_labels_identity_and_lock_filename_parity PASSED
    ============================= 313 passed in 52.00s =============================
    ```
    Note: `src/pubrun/status.py` replaced all 5 `Run.LOCK_FILENAME` occurrences with `_LOCK_FILENAME` (including `_remote_lock_reconciled`, added by a landed sibling plan).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted output of `python3 -m pytest tests/test_tui.py tests/test_tui_widgets.py tests/test_tui_bugs.py -v` with every test passing (skips reported as skips), including the E-04 tests: one tree rebuild showing the final filter after rapid typing, pending search timer cancellation when `load_runs()` runs, and zero `Path.is_file` calls on `manifest.json` paths in `populate_dropdowns`. Also paste the diff of the changed existing sidebar tests, showing that only their wait calls changed.
  - Observed evidence:
    ```text
    # python3 -m pytest tests/test_tui.py tests/test_tui_widgets.py tests/test_tui_bugs.py -v
    tests/test_tui_widgets.py::TestRunsSidebar::test_search_filters_by_script_and_run_id_case_insensitively PASSED
    tests/test_tui_widgets.py::TestRunsSidebar::test_rapid_search_typing_debounces_to_single_tree_rebuild_and_load_runs_cancels_timer PASSED
    tests/test_tui_widgets.py::TestDiffViewStates::test_populate_dropdowns_uses_has_manifest_without_filesystem_stat PASSED
    ======================= 197 passed in 177.08s (0:02:57) ========================
    # Skipped: 0

    # Diff of the two changed existing sidebar tests (wait calls only):
    @@ -335,25 +335,25 @@ class TestRunsSidebar:
                 search = app.query_one("#runs-search", Input)

                 search.value = "TRAIN"
    -            await pilot.pause()
    +            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
                 assert _tree_labels(app) == ["train.py [aaaa1111] • COMPLETED"]

                 search.value = "bbbb"
    -            await pilot.pause()
    +            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
                 assert _tree_labels(app) == ["eval.py [bbbb2222] • COMPLETED"]

                 search.value = "zzz"
    -            await pilot.pause()
    +            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
                 assert _tree_labels(app) == ["No runs found"]
                 tree = app.query_one("#runs-tree", Tree)
                 assert tree.root.children[0].data is None

                 search.value = ""
    -            await pilot.pause()
    +            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
                 assert len(_tree_labels(app)) == 2

    @@ -2045,15 +2136,15 @@ class TestHydrationSidebarLazyAndKeybindings:
                 search = app.query_one("#runs-search", Input)
                 search.value = "resnet"
    -            await pilot.pause()
    +            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
                 assert _tree_labels(app) == ["train.py [srch0001] • COMPLETED"]

                 search.value = "FAILED"
    -            await pilot.pause()
    +            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
                 assert _tree_labels(app) == ["eval.py [srch0002] • FAILED"]

                 search.value = ""
    -            await pilot.pause()
    +            await pilot.pause(sidebar_mod._SEARCH_DEBOUNCE_SECONDS * 2)
                 assert len(_tree_labels(app)) == 2
    ```
  - Result: pass

- [x] V-06 validates E-06
  - Required evidence: Pasted output of `python3 -m pytest tests/test_tui_widgets.py tests/test_tui_bugs.py -v -k "refresh_live_metrics or live_probe"` (or the names the executor gives the new tests) with every test passing, including the E-06 tests: the probe ran on a thread other than the event-loop thread, and a selection change during a blocked probe left the newly selected run displayed. Also paste the diff of the two changed existing `refresh_live_metrics` tests, showing that only their wait calls changed.
  - Observed evidence:
    ```text
    # python3 -m pytest tests/test_tui_widgets.py tests/test_tui_bugs.py -v -k "refresh_live_metrics or live_probe"
    tests/test_tui_widgets.py::TestRunDetailsStates::test_refresh_live_metrics_reloads_running_run_only PASSED [ 25%]
    tests/test_tui_widgets.py::TestRunDetailsStates::test_refresh_live_metrics_hydrates_finalized_manifest_on_running_to_completed_transition PASSED [ 50%]
    tests/test_tui_widgets.py::TestRunDetailsStates::test_refresh_live_metrics_live_probe_runs_off_event_loop_thread PASSED [ 75%]
    tests/test_tui_widgets.py::TestRunDetailsStates::test_refresh_live_metrics_live_probe_stale_selection_keeps_new_run PASSED [100%]
    ====================== 4 passed, 172 deselected in 3.35s =======================

    # Diff of the two changed existing refresh_live_metrics tests (wait calls only):
    @@ -1396,6 +1487,7 @@ class TestRunDetailsStates:
                 lock_payload["argv"] = ["--step", "2"]
                 lock_path.write_text(json.dumps(lock_payload), encoding="utf-8")
                 details.refresh_live_metrics()
    +            await app.workers.wait_for_complete()
                 await pilot.pause()
                 assert "  Arguments:     --step 2" in _general_text(app).splitlines()

    @@ -1407,6 +1499,7 @@ class TestRunDetailsStates:
                 monkeypatch.setattr(details_mod, "RunInfo", _fail_run_info)
                 details.refresh_live_metrics()
    +            await app.workers.wait_for_complete()
                 await pilot.pause()
                 assert seen == [(live_dir, {"keep_manifest": False})]
                 assert "  Arguments:     --step 2" in _general_text(app).splitlines()
    @@ -1414,6 +1507,7 @@ class TestRunDetailsStates:
                 seen.clear()
                 details.run_info = RunInfo(done_dir)
                 details.refresh_live_metrics()
    +            await app.workers.wait_for_complete()
                 await pilot.pause()
                 assert seen == []

    @@ -1519,6 +1613,7 @@ class TestRunDetailsStates:
                 details.refresh_live_metrics()
    +            await app.workers.wait_for_complete()
                 await pilot.pause()
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: (1) Pasted `ls .aw/records/plans/executed/ | grep -E "8uh9hj|d30p1u"` output showing both siblings executed. (2) The pasted summary lines of `python3 -m pytest tests/ -p randomly` and `python3 -m pytest benchmarks/test_*.py tests/test_compatibility.py -p randomly` on the combined tree with zero failures and zero errors (skips listed as skips). (3) Pasted output of `mypy`, `mypy --platform win32`, and `mypy --platform darwin` with zero errors. (4) Pasted `python3 benchmarks/scaling_bench.py --quick` output with exit code 0 and every scenario row present, including `run_scan_lookup` and the `bundle_redact_and_verify` row that `d30p1u` adds. (5) State explicitly that the 3-OS by Python 3.8 to 3.14 CI matrix check is outstanding until the maintainer pushes.
  - Observed evidence:
    ```text
    # (1) ls .aw/records/plans/executed/ | grep -E "8uh9hj|d30p1u"
    20261128-a1128-perf-01-8uh9hj-accelerate-startup-package-indexing-and-runtime-hot-paths.ipd.md
    20261128-a1128-perf-02-d30p1u-optimize-bundle-redaction-and-share-safety-scanning.ipd.md

    # (2) Randomized test suites on combined tree
    # python3 -m pytest tests/ -p randomly -n 4
    Using --randomly-seed=3114216646
    ================= 4038 passed, 2 skipped in 214.19s (0:03:34) ==================
    # python3 -m pytest benchmarks/test_*.py tests/test_compatibility.py -p randomly
    Using --randomly-seed=311634907
    ================== 98 passed, 3 skipped, 1 warning in 35.23s ===================

    # (3) Cross-platform mypy
    === mypy ===
    Success: no issues found in 93 source files
    === mypy --platform win32 ===
    Success: no issues found in 93 source files
    === mypy --platform darwin ===
    Success: no issues found in 93 source files

    # (4) PYTHONPATH=src python3 benchmarks/scaling_bench.py --quick (exit 0)
    | scenario | scale | median (ms) | throughput / detail |
    |---|---|---|---|
    | file_io (open) | 200 files (stat) | 18.230 | 91.150 ms / 1,000 files |
    | file_io (register_input) | 200 files (stat) | 9.759 | 48.795 ms / 1,000 files |
    | run_scan_lookup (scan_runs) | 100 runs | 10.064 | 100.640 ms / 1,000 runs (parses: 100) |
    | run_scan_lookup (find_run) | 100 runs | 0.042 | recency=0.010 ms, direct=0.257 ms (parses: cached=0, direct=1) |
    | inactive_hot_path (annotate) | 1000 calls | 52.529 | 52.529 us / call |
    | inactive_hot_path (print) | 1000 calls | 1.681 | 1.681 us / call |
    | large_manifest_diff (standard) | 100 pkgs, 100 env, 200 array | 1.278 | changes=21 |
    | large_manifest_diff (deep) | 100 pkgs, 100 env, 200 array | 0.957 | changes=24 |
    | large_manifest_diff (_format_array_diff) | 200 elems | 0.576 | 2.880 us / elem |
    | bundle_redact_and_verify (few_needles, redact_manifest) | 1 manifest | 16.193 | digest=6578ea9d42de |
    | bundle_redact_and_verify (few_needles, redact_events) | 100 events | 11.981 | digest=1cc95a8301b3 |
    | bundle_redact_and_verify (few_needles, redact_text) | 500 lines | 31.318 | digest=409ecb33f358 |
    | bundle_redact_and_verify (few_needles, check_manifest) | 1 manifest | 13.199 | safe=True, digest=fd15d6375ef7 |
    | bundle_redact_and_verify (few_needles, check_text) | 500 lines | 15.697 | safe=True, digest=fd15d6375ef7 |
    | bundle_redact_and_verify (many_needles, redact_manifest) | 1 manifest | 19.254 | digest=6578ea9d42de |
    | bundle_redact_and_verify (many_needles, redact_events) | 100 events | 13.235 | digest=1cc95a8301b3 |
    | bundle_redact_and_verify (many_needles, redact_text) | 500 lines | 33.801 | digest=409ecb33f358 |
    | bundle_redact_and_verify (many_needles, check_manifest) | 1 manifest | 14.914 | safe=True, digest=fd15d6375ef7 |
    | bundle_redact_and_verify (many_needles, check_text) | 500 lines | 16.811 | safe=True, digest=fd15d6375ef7 |
    ```
    (5) Outstanding check: the full 3-OS by Python 3.8 to 3.14 CI matrix check remains outstanding until a maintainer pushes.
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: 6 E-items and 10 Scope-Paths exceed the 5-item and 8-path guidance (`IPD-Z603` advisory). Review split the original E-05 so that the TUI worker change (E-06) and the whole-Set validation (E-05) are separate steps, and E-03 needs the new `src/pubrun/_status_labels.py`. Orchestrator `9ptewu` assigns PERF-04, PERF-06, PERF-08, and the whole-Set check to this plan as one row (Order 03), and its completion criteria cite this plan's V-05. Each E-item touches one subsystem.

Execution contract (applies once a human approves):
1. **Open questions gate:** This plan has zero open questions. Do not start until `8uh9hj` and `d30p1u` are executed (`- Item-Dependencies:`).
2. **Scope fence:** Declared scope is the ten paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. If a planned assertion fails because the code behaves differently than this plan states, record the observed behavior in the V-item and report it rather than weakening the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit 6i97se -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push or tag without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 6i97se`.
