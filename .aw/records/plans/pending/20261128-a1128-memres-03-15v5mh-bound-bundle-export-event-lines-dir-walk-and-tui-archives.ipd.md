# IPD: Bound bundle export, event lines, dir walk, and TUI archives

- Date: 2026-11-28
- Kind: child
- Concern: memory-resources
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/bundle/export.py, src/pubrun/core.py, src/pubrun/report/diagnostics.py, src/pubrun/capture/dir_fingerprint.py, src/pubrun/tui/widgets/actions.py, tests/test_bundle_export.py, tests/test_dir_fingerprint.py, tests/test_tui_widgets.py
- Item-Dependencies: none
- Status: to-review
- Review-Depth: standard
- Work-Kind: bug
- Priority: medium
- Set: a1128-memres
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: 15v5mh

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess memory-resources (Antigravity): assessed; proposed 3 changes (MEM-08, MEM-09, MEM-10)

## Goal

Enforce strict memory bounds on bundle exports, `pubrun.report()` event summaries, `events.jsonl` diagnostic readers, and directory fingerprinting walks, and make TUI archive creation atomic so failed runs never leave corrupt partial zip files on disk.

```mermaid
flowchart LR
    B["export_bundle()"] --> B1["Cap events.jsonl & total bytes;<br/>release raw buffers after redaction"]
    R["core.report() & diagnostics.py"] --> R1["Cap dict summary > 8 KiB;<br/>readline(256 KiB + 1) in readers"]
    D["_walk_directory_bounded()"] --> D1["Bounded top-k scandir<br/>with deadline checks"]
    T["ActionsPanel.archive_selected_run()"] --> T1["Write temp .zip.tmp +<br/>os.replace() with cleanup"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item bounds one unbounded allocation or atomic-write gap and maps 1:1 to a `V-*` check. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Bounded memory and atomic archiving (`MEM-08`, `MEM-09`, `MEM-10`)

- [ ] E-01 Enforce `events.jsonl` and cumulative uncompressed size bounds and release raw buffers in `src/pubrun/bundle/export.py`
  - Depends on: none
  - Expected outcome: `BundleExportOptions` supports `max_events_bytes` (defaulting to `_DEFAULT_MAX_LOG_BYTES`, 50 MiB, or configurable) and `max_uncompressed_bytes` (defaulting to `_DEFAULT_MAX_UNCOMPRESSED_BYTES`, 256 MiB, matching `verify_bundle()`), validated as non-negative ints; `_read_allowlisted_regular_file` enforces `max_events_bytes` when reading `events.jsonl` (raising `BundleError` with a clear message when exceeded rather than loading unbounded files); `export_bundle()` rejects bundles whose cumulative uncompressed member bytes exceed `max_uncompressed_bytes`; Pass 2/Pass 3 release per-run raw copies (`raw_manifest`, `hydrated_manifest_raw`, `events_raw`, `logs_raw`) as soon as identity extraction and redaction finish for each run.
  - Execution state: pending

- [ ] E-02 Cap `pubrun.report()` dict summaries in `src/pubrun/core.py` and bound `events.jsonl` line reads in `src/pubrun/report/diagnostics.py`
  - Depends on: none
  - Expected outcome: In `core.report()`, dict payloads whose serialized JSON fits within a small threshold (8 KiB) preserve the exact existing summary payload (avoiding the redundant `json.loads(content)` round-trip when feasible), while larger dicts emit a bounded summary (`{"keys": [...first 20...], "key_count": N, "size_bytes": M, "truncated": True}`) so `events.jsonl` lines stay bounded; in `src/pubrun/report/diagnostics.py`, `read_resource_series()` and `_scan_events_summary()` stream `events.jsonl` using bounded `readline(_MAX_EVENT_LINE_BYTES + 1)` (256 KiB, matching `crash_diag.py` and `regression.py`), draining and skipping oversized lines without unbounded memory allocation.
  - Execution state: pending

- [ ] E-03 Bound `os.scandir` materialization with deadline checks in `_walk_directory_bounded()` in `src/pubrun/capture/dir_fingerprint.py`
  - Depends on: none
  - Expected outcome: `_walk_directory_bounded()` no longer calls eager `list(it)` over an entire flat directory; instead it maintains a bounded top-k selection of size `(config.max_entries - len(outcome.entries)) + 1` in deterministic `_sort_key_surrogate(entry.name)` order (for example via a bounded max-heap over `DirEntry` objects) while checking `deadline_mono` periodically during scanning, preserving identical sorted output and exact `truncated` / `dir_max_entries` / `dir_max_seconds` semantics in O(`max_entries`) peak memory.
  - Execution state: pending

- [ ] E-04 Make `ActionsPanel.archive_selected_run()` write zip archives atomically in `src/pubrun/tui/widgets/actions.py`
  - Depends on: none
  - Expected outcome: `archive_selected_run()` writes the zip archive to a unique sibling temp file in `archive_dir` (e.g., `.{zip_path.name}.{os.getpid()}.{uuid}.tmp`), closes it cleanly, and atomically moves it into place with `os.replace(tmp_path, zip_path)`; on any `BaseException`, the temp file is unlinked so failed or cancelled archive runs never leave a partial corrupt `.zip` in `<output_dir>/archive/`.
  - Execution state: pending

### Task group 2: Behavioral regression tests

- [ ] E-05 Add behavioral tests for bundle caps, report/diagnostics line bounds, bounded directory scanning, and atomic TUI archiving in `tests/test_bundle_export.py`, `tests/test_dir_fingerprint.py`, and `tests/test_tui_widgets.py`
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: Observable tests verify (a) `export_bundle()` raises `BundleError` when `events.jsonl` exceeds `max_events_bytes` or total members exceed `max_uncompressed_bytes` without writing any archive, (b) `pubrun.report()` preserves small dict summaries and truncates large (> 8 KiB) dict summaries in `events.jsonl`, and `read_resource_series()`/`_scan_events_summary()` safely skip > 256 KiB lines while still reading valid subsequent lines, (c) `_walk_directory_bounded()` produces identical deterministic fingerprints and truncation metadata when a single flat directory exceeds `max_entries`, and respects `max_seconds` during scan, and (d) `ActionsPanel.archive_selected_run()` leaves no `.zip` or `.tmp` file when `ZipFile.write` fails mid-archive and creates a valid `.zip` on success. Targeted tests and full `pytest tests/ -q` pass.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/report/crash_diag.py` (`_read_event_crash_context`) and `src/pubrun/analysis/regression.py` (`read_phase_timings`) already use `_MAX_EVENT_LINE_BYTES = 262_144` (256 KiB) with `readline(_MAX_EVENT_LINE_BYTES + 1)` and bounded remainder draining.
- `src/pubrun/bundle/export.py` defines `_DEFAULT_MAX_LOG_BYTES = 50 * 1024 * 1024` and `_DEFAULT_MAX_UNCOMPRESSED_BYTES = 256 * 1024 * 1024` for `verify_bundle()`, providing natural defaults for `export_bundle()`.
- `src/pubrun/tui/widgets/config.py` (`_atomic_write_text`) establishes the sibling-tempfile + `os.replace` + `finally` unlink pattern inside `pubrun.tui.widgets`.

## Findings

| ID | Severity | Remediation Risk | Persona | Area | Summary |
|---|---|---|---|---|---|
| MEM-08 | Medium | Low | Operator | `src/pubrun/bundle/export.py` | `export_bundle()` reads `events.jsonl` without a size cap, lacks a cumulative uncompressed size cap matching `verify_bundle()`, and retains all raw + hydrated + serialized buffers for all runs simultaneously. |
| MEM-09 | Medium | Low | Software Engineer | `src/pubrun/core.py`, `src/pubrun/report/diagnostics.py` | `pubrun.report()` duplicates full dict payloads into `events.jsonl` with no size bound; `read_resource_series()` and `_scan_events_summary()` iterate `events.jsonl` without a line-length bound. |
| MEM-10 | Medium | Low | Software Engineer | `src/pubrun/capture/dir_fingerprint.py`, `src/pubrun/tui/widgets/actions.py` | `_walk_directory_bounded()` eagerly materializes `list(os.scandir(...))` before checking `max_entries` or `deadline_mono`; `ActionsPanel.archive_selected_run()` writes `.zip` non-atomically and leaves corrupt partial archives on failure. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/bundle/export.py` (`BundleExportOptions`, `export_bundle`, `_read_allowlisted_regular_file`)**:
   - Add `max_events_bytes: int = _DEFAULT_MAX_LOG_BYTES` and `max_uncompressed_bytes: int = _DEFAULT_MAX_UNCOMPRESSED_BYTES` to `BundleExportOptions` with non-negative int validation.
   - Pass `max_bytes=options.max_events_bytes` when reading `events.jsonl` and update `_read_allowlisted_regular_file` error wording so oversized non-log files report the accurate filename and byte cap.
   - Track cumulative uncompressed bytes as `members` are populated and fail with `BundleError` if `max_uncompressed_bytes` is exceeded.
   - Clear per-run raw fields (`raw_manifest`, `hydrated_manifest_raw`, `events_raw`, `logs_raw`) once Pass 2 identity extraction and Pass 3 redaction no longer need them.
2. **`src/pubrun/core.py` (`report`) and `src/pubrun/report/diagnostics.py` (`read_resource_series`, `_scan_events_summary`)**:
   - In `core.report()`, define `_MAX_REPORT_SUMMARY_BYTES = 8192`. When `data` is a `dict` and `len(content.encode("utf-8")) <= _MAX_REPORT_SUMMARY_BYTES`, emit the existing JSON-safe dict summary; otherwise emit `{"key_count": len(data), "keys": [str(k) for k in list(data.keys())[:20]], "size_bytes": byte_len, "truncated": True}`.
   - In `report/diagnostics.py`, add `_MAX_EVENT_LINE_BYTES = 262_144` and stream `events.jsonl` in binary mode using `fh.readline(_MAX_EVENT_LINE_BYTES + 1)` with bounded remainder draining in both `read_resource_series()` and `_scan_events_summary()` (incrementing `skipped_lines` for oversized lines in `_scan_events_summary()`).
3. **`src/pubrun/capture/dir_fingerprint.py` (`_walk_directory_bounded`)**:
   - Replace `dir_entries = list(it)` with a bounded top-k selection keeping at most `(config.max_entries - len(outcome.entries)) + 1` smallest entries by `_sort_key_surrogate(entry.name)`, checking `deadline_mono` periodically (e.g., every 1024 entries) while iterating `os.scandir(current_dir)`.
4. **`src/pubrun/tui/widgets/actions.py` (`ActionsPanel.archive_selected_run`)**:
   - Write to `tmp_path = archive_dir / f".{zip_path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp"`, replace via `os.replace(str(tmp_path), str(zip_path))`, and unlink `tmp_path` in `finally:` if replacement did not succeed.

## Deferred / out of scope (with reason)

- `MEM-01`, `MEM-02`, `MEM-03`, `MEM-05`: owned by child plan `561xy8`.
  - Carrier: 561xy8
- `MEM-04`, `MEM-06`, `MEM-07`: owned by child plan `7et7z8`.
  - Carrier: 7et7z8
- `MEM-11`: deferred at Set level in orchestrator `skc8er` (see `.aw/workflow-artifacts/assess-memory-resources/20261128-230700/decisions.md`).
  - Carrier: skc8er

## Scope check

- Over-scope: none.
- Under-scope: none. All three findings (`MEM-08`, `MEM-09`, `MEM-10`) are covered with targeted edits and behavioral validation.

## Required tests / validation

- Run targeted suites: `pytest tests/test_bundle_export.py tests/test_dir_fingerprint.py tests/test_tui_widgets.py -q`
- Run full regression suite: `pytest tests/ -q`
- All new tests must verify observable runtime behavior without source-text inspection.

## Spec / documentation sync

N/A: `BundleExportOptions` gains optional keyword parameters with backwards-compatible defaults matching `verify_bundle()`; `pubrun.report()` keeps identical summaries for normal-sized metric dicts and only bounds oversized (> 8 KiB) payloads.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/bundle/export.py` showing `max_events_bytes`, `max_uncompressed_bytes`, and buffer release, plus pasted `pytest tests/test_bundle_export.py -q` output verifying oversized `events.jsonl` and oversized multi-run bundles raise `BundleError` with zero archive written.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/core.py src/pubrun/report/diagnostics.py` showing bounded `report()` summaries and bounded `readline` in `read_resource_series()` / `_scan_events_summary()`, plus pasted `pytest tests/test_bundle_export.py tests/test_tui_widgets.py -q` (or targeted report/diagnostics test run) verifying small dict preservation, large dict truncation, and oversized JSONL line skipping.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/capture/dir_fingerprint.py` showing bounded top-k `os.scandir` selection and periodic deadline checks, plus pasted `pytest tests/test_dir_fingerprint.py -q` output verifying deterministic fingerprint parity on flat directories exceeding `max_entries` and timely truncation on `max_seconds`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/tui/widgets/actions.py` showing sibling temp-file write + `os.replace()` + `finally:` unlink, plus pasted `pytest tests/test_tui_widgets.py -q` output verifying no partial `.zip` or `.tmp` remains when archiving fails mid-write and valid `.zip` is created on success.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted output of `pytest tests/test_bundle_export.py tests/test_dir_fingerprint.py tests/test_tui_widgets.py -q` AND pasted output of full `pytest tests/ -q` showing all tests passing.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not modify code or commit until a human sets `- Status: approved` and all blocking open questions are resolved. Scope fence: edits should stay within `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified at finalization (`--scope-reason` / `--scope-ack`). Hard-MUST honesty rule: paste the actual runner output for every test and validation check (never claim success you did not run). Commit only the paths you modified via `aw commit` and never push without explicit human instruction. Lifecycle transition: when run by a runner, the runner owns `aw ipd finalize`; when executed directly by an agent, run `aw ipd finalize` only after every `E-*` is `performed` and every `V-*` is `pass`.
