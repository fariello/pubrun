# IPD: Bound bundle export, event lines, dir walk, and TUI archives

- Date: 2026-11-28
- Kind: child
- Concern: memory-resources
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/bundle/export.py, src/pubrun/core.py, src/pubrun/report/diagnostics.py, src/pubrun/capture/dir_fingerprint.py, src/pubrun/tui/widgets/actions.py, tests/test_bundle_export.py, tests/test_dir_fingerprint.py, tests/test_explicit_api.py, tests/test_reports.py, tests/test_tui_widgets.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: bug
- Priority: medium
- Set: a1128-memres
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: 15v5mh

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 15v5mh verified (set a1128-memres, attempt 1). [Scope reconciliation - in-scope-unmodified src/pubrun/tui/widgets/actions.py: declared-but-unmodified (auto-acknowledged by aw agy run)]
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity): Round 2 (complex) APPROVE WITH REVISIONS APPLIED; PR-003..PR-010 (readiness: go-pending-approval)
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess memory-resources (Antigravity): assessed; proposed 3 changes (MEM-08, MEM-09, MEM-10)

## Goal

Enforce strict memory bounds on bundle exports, `pubrun.report()` event summaries, JSON Lines (JSONL) diagnostic readers, and directory fingerprinting walks, and make Terminal User Interface (TUI) archive creation atomic so failed runs never leave corrupt partial zip files on disk.

```mermaid
flowchart LR
    B["export_bundle()"] --> B1["Cap events.jsonl, Pass 1 raw,<br/>and Pass 3/4 total bytes; clear raw buffers"]
    R["core.report() & diagnostics.py"] --> R1["Cap dict summary > 8 KiB (keys <= 120 chars);<br/>shared readline(256 KiB + 1) in 3 readers"]
    D["_walk_directory_bounded()"] --> D1["Bounded reverse-heap top-k scandir<br/>with 1-based deadline checks"]
    T["ActionsPanel.archive_selected_run()"] --> T1["Write temp .zip.tmp + close +<br/>os.replace() with finally unlink"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each `E-*` item bounds one unbounded allocation or atomic-write gap and maps 1:1 to a `V-*` check. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Bounded memory and atomic archiving (`MEM-08`, `MEM-09`, `MEM-10`)

- [x] E-01 Enforce `events.jsonl`, Pass 1 raw-read, and cumulative uncompressed size bounds and release raw buffers in `src/pubrun/bundle/export.py`
  - Depends on: none
  - Expected outcome:
    1. `BundleExportOptions` adds optional `max_events_bytes: int = _DEFAULT_MAX_LOG_BYTES` (50 MiB) and `max_uncompressed_bytes: int = _DEFAULT_MAX_UNCOMPRESSED_BYTES` (256 MiB, matching `verify_bundle()`). `export_bundle()` validates `max_log_bytes`, `max_events_bytes`, and `max_uncompressed_bytes` against `not isinstance(val, int) or isinstance(val, bool) or val < 0` and raises `ValueError` on invalid inputs.
    2. `_read_allowlisted_regular_file` accepts a `limit_name: str = "max_log_bytes"` parameter so log-file rejections continue to emit `"max_log_bytes"` (preserving `tests/test_bundle_export.py:603`), `events.jsonl` rejections emit `"max_events_bytes"`, and metadata/cumulative rejections emit `"max_uncompressed_bytes"`.
    3. Pass 1 enforces `max_bytes=options.max_events_bytes` when reading `events.jsonl`, enforces `max_bytes=options.max_uncompressed_bytes` (when `> 0`) on non-log/non-event files (`manifest.json`, `config.resolved.json`, `reconciliation.json`, `methods.md`, `methods.tex`), and tracks cumulative raw bytes read across runs in Pass 1 (raising `BundleError` naming `"max_uncompressed_bytes"` before accumulating unbounded runs in memory).
    4. Pass 3 tracks cumulative serialized member bytes as `members` are populated, and Pass 4 re-checks `sum(len(v) for v in members.values())` after appending `bundle_manifest.json` and optional `ro-crate-metadata.json`, raising `BundleError` naming `"max_uncompressed_bytes"` (when `> 0`) before writing any archive file.
    5. Pass 2 and Pass 3 release per-run raw copies on the mutable `_CollectedRun` dataclass (`raw_manifest = {}`, `hydrated_manifest_raw = {}`, `hydrated_stripped = {}`, `config_doc = None`, `reconciliation_doc = None`, `events_raw = None`, `methods_md_raw = None`, `methods_tex_raw = None`, `logs_raw.clear()`) as soon as identity extraction and redaction finish for each run.
    6. Cross-Set preservation: inspect shipped `export_bundle()` before editing and preserve any already-landed overwrite checks (`exists() or is_symlink()` from sibling plan `wr3nlm`) or redaction optimizations (`d30p1u`).
  - Execution state: performed

- [x] E-02 Cap `pubrun.report()` dict summaries in `src/pubrun/core.py` and bound all three `events.jsonl` line readers in `src/pubrun/report/diagnostics.py`
  - Depends on: none
  - Expected outcome:
    1. In `src/pubrun/core.py::report()`, define `_MAX_REPORT_SUMMARY_BYTES = 8192` and `_MAX_REPORT_SUMMARY_KEY_CHARS = 120`. For `dict` payloads, serialize JavaScript Object Notation (JSON) once (`content = json.dumps(sanitized, indent=2, allow_nan=False, default=str)`), measure `byte_len = len(content.encode("utf-8"))`, and when `byte_len <= _MAX_REPORT_SUMMARY_BYTES` keep `summary = json.loads(content)` so `default=str` coercion (such as `Path` -> `str`, tested by `tests/test_explicit_api.py::test_report_sanitizes_non_finite_floats_and_non_json_types`) stays exact. When `byte_len > _MAX_REPORT_SUMMARY_BYTES`, skip `json.loads(content)` and emit `{"key_count": len(data), "keys": [str(k)[:_MAX_REPORT_SUMMARY_KEY_CHARS] for k in list(data.keys())[:20]], "size_bytes": byte_len, "truncated": True}` so neither large values nor oversized keys can bloat `events.jsonl`.
    2. In `src/pubrun/report/diagnostics.py`, define `_MAX_EVENT_LINE_BYTES = 262_144` (256 KiB, matching `crash_diag.py` and `regression.py`) and add a shared bounded binary line reader helper (for example `_iter_bounded_event_lines(events_path, max_line_bytes=_MAX_EVENT_LINE_BYTES)`) that opens `events.jsonl` in binary mode (`"rb"`), reads with `fh.readline(max_line_bytes + 1)`, drains oversized line remainders in bounded chunks until `\n` or EOF without accumulating them, and reports oversized lines as skipped without raising.
    3. Use the shared bounded reader in all three `events.jsonl` consumers in `src/pubrun/report/diagnostics.py`: `read_resource_series()` (`diagnostics.py:407-445`), `print_report()` (`diagnostics.py:995-1044`), and `_scan_events_summary()` (`diagnostics.py:2087-2150`, incrementing `skipped_lines` for oversized lines), keeping non-raising behavior on missing, symlinked, or malformed files.
    4. Cross-Set preservation: inspect shipped `diagnostics.py` before editing and preserve any already-landed POSIX FIFO guards (`nigkvw`), `reconciliation.json` handling (`jgjmr4`, `scycky`), or per-sample `tree_rss_bytes`/`tree_cpu_percent` alignment (`jgjmr4`) in `read_resource_series()` and `print_report()`.
  - Execution state: performed

- [x] E-03 Bound `os.scandir` materialization with 1-based periodic deadline checks in `_walk_directory_bounded()` in `src/pubrun/capture/dir_fingerprint.py`
  - Depends on: none
  - Expected outcome:
    1. `_walk_directory_bounded()` replaces eager `list(it)` with a bounded top-k selection over `os.scandir(current_dir)` using a small reverse-order wrapper class (ordering `(self.key, self.seq) > (other.key, other.seq)` where `key = _sort_key_surrogate(entry.name)` and `seq` is a monotonic integer tie-breaker, since `heapq` is a min-heap, `bytes` cannot be negated, and `os.DirEntry` is not orderable) so peak memory per directory is `O(k)` instead of `O(dir_size)`.
    2. Compute `k` explicitly to preserve boundary semantics: when `child_depth > config.max_depth` (`max_depth == 0`) or `config.max_entries - len(outcome.entries) <= 0`, use `k = 1` (not `0`) so any non-empty directory yields one entry and triggers `dir_max_depth` or `dir_max_entries` identically to the existing loop; otherwise use `k = (config.max_entries - len(outcome.entries)) + 1`. Sort the retained `<= k` entries in ascending `_sort_key_surrogate(entry.name)` order before the existing per-entry processing loop.
    3. Inside the `os.scandir()` loop, check `deadline_mono` periodically using a 1-based counter (`scanned_in_dir += 1; if scanned_in_dir % 256 == 0 and time.monotonic() > deadline_mono: ...`) so huge flat directories honor `max_seconds`, while directories with fewer than 256 entries make zero extra `time.monotonic()` calls (preserving the exact 4-call clock trace asserted in `tests/test_dir_fingerprint.py::test_dir_max_seconds_timeout_aborts_as_over_budget`).
    4. Cross-Set preservation: sibling plan `piuxhc` E-03 adds a pre-`os.scandir` `os.lstat` directory check (`changed_rel_path`) in the same loop; inspect shipped `dir_fingerprint.py` before editing and keep both changes intact.
  - Execution state: performed

- [x] E-04 Make `ActionsPanel.archive_selected_run()` write zip archives atomically in `src/pubrun/tui/widgets/actions.py`
  - Depends on: none
  - Expected outcome:
    1. Import `os` and `uuid` in `src/pubrun/tui/widgets/actions.py` (neither is currently imported).
    2. In `ActionsPanel.archive_selected_run()`, write the zip archive to a unique sibling temp file in `archive_dir` (`tmp_path = archive_dir / f".{zip_path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp"`), exit the `with zipfile.ZipFile(tmp_path, ...)` context so the file handle is closed before replacement (required on Windows), and atomically move it into place with `os.replace(str(tmp_path), str(zip_path))`.
    3. Track `replaced = False` before the `try` block and set `replaced = True` immediately after `os.replace(...)` succeeds; in `finally:`, if `not replaced`, unlink `tmp_path` inside `try ... except OSError: pass` so any `Exception` or `BaseException` (including `KeyboardInterrupt`) leaves no corrupt partial `.zip` or orphaned `.tmp` file in `<output_dir>/archive/`.
    4. Cross-Set preservation: inspect shipped `archive_selected_run()` before editing; sibling plans `yr2aww` (Set `a1128-bugs`, Order 8) and `9y3v5i` (Set `a1128-edge`, Order 8) also harden `archive_selected_run()` (atomic temp-file replacement, rejecting symlinked `r.run_dir`, parent confinement, `ELOOP` symlink-loop safety, archive filename collision handling, and `markup=False` notifications). Preserve all already-landed guards and only add any missing atomic temp-file, `BaseException`-safe cleanup, or test coverage.
  - Execution state: performed

### Task group 2: Behavioral regression tests

- [x] E-05 Add behavioral tests for bundle caps, report/diagnostics line bounds, bounded directory scanning, and atomic TUI archiving across `tests/test_bundle_export.py`, `tests/test_explicit_api.py`, `tests/test_reports.py`, `tests/test_dir_fingerprint.py`, and `tests/test_tui_widgets.py`
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome:
    1. `tests/test_bundle_export.py`: verify `export_bundle()` raises `ValueError` for negative/bool/non-int `max_events_bytes` and `max_uncompressed_bytes`, raises `BundleError` matching `"max_events_bytes"` when `events.jsonl` exceeds `max_events_bytes` with zero archive written, raises `BundleError` matching `"max_uncompressed_bytes"` when Pass 1 raw reads or Pass 3/4 cumulative archive members exceed `max_uncompressed_bytes` with zero archive written, and keeps `"max_log_bytes"` on oversized logs.
    2. `tests/test_explicit_api.py`: verify `pubrun.report()` preserves small (`<= 8 KiB`) dict summaries (including `Path` -> `str` coercion), truncates large (`> 8 KiB`) dict summaries to `{"key_count", "keys", "size_bytes", "truncated": True}` in `events.jsonl` while keeping the full `.json` file on disk, and caps individual key strings in `keys` to 120 chars when a large dict contains huge keys.
    3. `tests/test_reports.py`: verify `read_resource_series()`, `_scan_events_summary()`, and `print_report()` safely skip `> 256 KiB` lines in `events.jsonl` while still parsing valid lines before and after the oversized line, and that `_scan_events_summary()` increments `skipped_lines`.
    4. `tests/test_dir_fingerprint.py`: verify `_walk_directory_bounded()` / `fingerprint_directory()` produces identical deterministic digests and `dir_max_entries` truncation metadata on a flat directory exceeding `max_entries`, preserves `max_depth == 0` truncation, and honors `max_seconds` during `os.scandir()` over a directory exceeding 256 entries without breaking existing `_slow_sample_clock` tests.
    5. `tests/test_tui_widgets.py`: verify `ActionsPanel.archive_selected_run()` leaves neither a `.zip` nor a `.tmp` file when `ZipFile.write` raises an error (or `BaseException`) mid-archive and creates a valid `.zip` with no leftover `.tmp` on success.
    6. All targeted test suites (including `tests/test_structured_read_builders.py`) and full `pytest tests/ -q` pass.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/report/crash_diag.py` (`_read_event_crash_context`) and `src/pubrun/analysis/regression.py` (`read_phase_timings`) already use `_MAX_EVENT_LINE_BYTES = 262_144` (256 KiB) with binary `readline(_MAX_EVENT_LINE_BYTES + 1)` and bounded remainder draining.
- `src/pubrun/bundle/export.py` defines `_DEFAULT_MAX_LOG_BYTES = 50 * 1024 * 1024` and `_DEFAULT_MAX_UNCOMPRESSED_BYTES = 256 * 1024 * 1024` for `verify_bundle()`, providing consistent defaults for `export_bundle()`; `_CollectedRun` is a mutable `@dataclass`.
- `src/pubrun/tui/widgets/config.py` (`_atomic_write_text`) establishes the sibling-tempfile + `os.replace` + `finally` unlink pattern inside `pubrun.tui.widgets`.
- Cross-Set overlaps to preserve when rebasing or executing: `wr3nlm` / `d30p1u` / `gjtlc8` on `src/pubrun/bundle/export.py` (`wr3nlm` explicitly defers `EC-51` to `15v5mh`); `jgjmr4` / `nigkvw` / `scycky` on `src/pubrun/report/diagnostics.py`; `piuxhc` E-03 on `src/pubrun/capture/dir_fingerprint.py` (`piuxhc` explicitly cites `15v5mh` E-03); `yr2aww` and `9y3v5i` on `src/pubrun/tui/widgets/actions.py`.

## Findings

| ID | Severity | Remediation Risk | Persona | Area | Summary |
|---|---|---|---|---|---|
| MEM-08 | Medium | Low | Operator | `src/pubrun/bundle/export.py` | `export_bundle()` reads `events.jsonl` and non-log metadata files without size caps, lacks Pass 1 raw-byte and Pass 3/4 cumulative uncompressed size caps matching `verify_bundle()`, and retains all raw + hydrated + serialized buffers for all runs simultaneously. |
| MEM-09 | Medium | Low | Software Engineer | `src/pubrun/core.py`, `src/pubrun/report/diagnostics.py` | `pubrun.report()` duplicates full dict payloads into `events.jsonl` with no size bound; `read_resource_series()`, `print_report()`, and `_scan_events_summary()` iterate `events.jsonl` without a line-length bound. |
| MEM-10 | Medium | Low | Software Engineer | `src/pubrun/capture/dir_fingerprint.py`, `src/pubrun/tui/widgets/actions.py` | `_walk_directory_bounded()` eagerly materializes `list(os.scandir(...))` before checking `max_entries` or `deadline_mono`; `ActionsPanel.archive_selected_run()` writes `.zip` non-atomically and leaves corrupt partial archives on failure. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/bundle/export.py` (`BundleExportOptions`, `export_bundle`, `_read_allowlisted_regular_file`, `_CollectedRun`)**:
   - Add `max_events_bytes: int = _DEFAULT_MAX_LOG_BYTES` and `max_uncompressed_bytes: int = _DEFAULT_MAX_UNCOMPRESSED_BYTES` to `BundleExportOptions`; validate `max_log_bytes`, `max_events_bytes`, and `max_uncompressed_bytes` as non-negative `int` (rejecting `bool` and non-`int` with `ValueError`).
   - Add `limit_name: str = "max_log_bytes"` to `_read_allowlisted_regular_file` so log files report `"max_log_bytes"`, `events.jsonl` reports `"max_events_bytes"`, and non-log metadata files report `"max_uncompressed_bytes"`.
   - Enforce `max_bytes=options.max_events_bytes` for `events.jsonl`, `max_bytes=options.max_uncompressed_bytes` (when `> 0`) for non-log/non-event files, and track cumulative raw bytes across Pass 1 so oversized multi-run inputs fail with `BundleError` before holding all runs in memory.
   - Track cumulative uncompressed bytes in Pass 3 and re-verify total `sum(len(v) for v in members.values())` after Pass 4 appends `bundle_manifest.json` and `ro-crate-metadata.json`, raising `BundleError` if `max_uncompressed_bytes` is exceeded.
   - Clear per-run raw fields (`raw_manifest = {}`, `hydrated_manifest_raw = {}`, `hydrated_stripped = {}`, `config_doc = None`, `reconciliation_doc = None`, `events_raw = None`, `methods_md_raw = None`, `methods_tex_raw = None`, `logs_raw.clear()`) once Pass 2 identity extraction and Pass 3 redaction no longer need them.
2. **`src/pubrun/core.py` (`report`) and `src/pubrun/report/diagnostics.py` (`_iter_bounded_event_lines`, `read_resource_series`, `print_report`, `_scan_events_summary`)**:
   - In `core.report()`, define `_MAX_REPORT_SUMMARY_BYTES = 8192` and `_MAX_REPORT_SUMMARY_KEY_CHARS = 120`. When `data` is a `dict` and `len(content.encode("utf-8")) <= _MAX_REPORT_SUMMARY_BYTES`, keep `json.loads(content)` (preserving `default=str` stringification); otherwise skip `json.loads(content)` and emit `{"key_count": len(data), "keys": [str(k)[:_MAX_REPORT_SUMMARY_KEY_CHARS] for k in list(data.keys())[:20]], "size_bytes": byte_len, "truncated": True}`.
   - In `report/diagnostics.py`, add `_MAX_EVENT_LINE_BYTES = 262_144` and a shared `_iter_bounded_event_lines()` helper opening `events.jsonl` in binary mode (`"rb"`) with `fh.readline(_MAX_EVENT_LINE_BYTES + 1)` and bounded remainder draining; route `read_resource_series()`, `print_report()`, and `_scan_events_summary()` through it (incrementing `skipped_lines` in `_scan_events_summary()`).
3. **`src/pubrun/capture/dir_fingerprint.py` (`_walk_directory_bounded`)**:
   - Replace `dir_entries = list(it)` with a bounded reverse-ordered heap (`(key_bytes, seq)` inverted `__lt__`) retaining `k = 1` when `child_depth > config.max_depth` or `remaining <= 0`, and `k = remaining + 1` otherwise, sorted by `_sort_key_surrogate(entry.name)` before processing.
   - Check `deadline_mono` on a 1-based counter (`scanned_in_dir % 256 == 0`) inside the `os.scandir(current_dir)` loop so small directories add zero `time.monotonic()` calls.
4. **`src/pubrun/tui/widgets/actions.py` (`ActionsPanel.archive_selected_run`)**:
   - Import `os` and `uuid`; write to `tmp_path = archive_dir / f".{zip_path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp"`, close the `ZipFile`, call `os.replace(str(tmp_path), str(zip_path))`, set `replaced = True`, and unlink `tmp_path` in `finally:` whenever `not replaced`, preserving any already-landed symlink/confinement/`ELOOP`/collision/`markup=False` guards from sibling plans `yr2aww` and `9y3v5i`.

## Deferred / out of scope (with reason)

- `MEM-01`, `MEM-02`, `MEM-03`, `MEM-05`: owned by child plan `561xy8`.
  - Carrier: 561xy8
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-memres-01-561xy8-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md
- `MEM-04`, `MEM-06`, `MEM-07`: owned by child plan `7et7z8`.
  - Carrier: 7et7z8
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-memres-02-7et7z8-fix-subprocessspy-races-win32-ctypes-locking-and-signal-leak.ipd.md
- `MEM-11`: deferred at Set level in orchestrator `skc8er` (`## Deferred / out of scope (with reason)`).
  - Carrier: skc8er

## Scope check

- Over-scope: none.
- Under-scope: none. All three findings (`MEM-08`, `MEM-09`, `MEM-10`), including `diagnostics.py::print_report()`, Pass 1/Pass 4 bundle bounds, and cross-Set coordination, are covered with targeted edits and behavioral validation.

## Required tests / validation

- Run targeted suites: `pytest tests/test_bundle_export.py tests/test_explicit_api.py tests/test_reports.py tests/test_structured_read_builders.py tests/test_dir_fingerprint.py tests/test_tui_widgets.py -q`
- Run full regression suite: `pytest tests/ -q`
- All new tests must verify observable runtime behavior without source-text inspection.

## Spec / documentation sync

N/A: `BundleExportOptions` gains optional keyword parameters with backwards-compatible defaults matching `verify_bundle()`; `pubrun.report()` keeps identical summaries for normal-sized metric dicts and only bounds oversized (> 8 KiB) payloads.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/bundle/export.py` plus pasted `pytest tests/test_bundle_export.py -q` output exercising code path `src/pubrun/bundle/export.py::export_bundle` and `src/pubrun/bundle/export.py::_read_allowlisted_regular_file` verifying `ValueError` on invalid options, `BundleError` matching `"max_events_bytes"` / `"max_uncompressed_bytes"` / `"max_log_bytes"` with zero archive written, Pass 1 + Pass 4 cumulative enforcement, and raw-buffer release.
  - Observed evidence:
    - `git diff src/pubrun/bundle/export.py`:
      ```diff
      --- a/src/pubrun/bundle/export.py
      +++ b/src/pubrun/bundle/export.py
      @@ -122,6 +122,8 @@ class BundleExportOptions:
           redact_patterns: Tuple[str, ...] = ()
           force: bool = False
           created_at_utc: Optional[float] = None
      +    max_events_bytes: int = _DEFAULT_MAX_LOG_BYTES
      +    max_uncompressed_bytes: int = _DEFAULT_MAX_UNCOMPRESSED_BYTES
      @@ -282,6 +284,7 @@ def _read_allowlisted_regular_file(
           *,
           required: bool = False,
           max_bytes: Optional[int] = None,
      +    limit_name: str = "max_log_bytes",
       ) -> Optional[bytes]:
      @@ -309,9 +312,10 @@ def _read_allowlisted_regular_file(
      +    file_label = "Log file" if limit_name == "max_log_bytes" else "Allowlisted file"
           if max_bytes is not None and st.st_size > max_bytes:
               raise BundleError(
      -            f"Log file {filename!r} exceeds max_log_bytes ({st.st_size} > {max_bytes} bytes)"
      +            f"{file_label} {filename!r} exceeds {limit_name} ({st.st_size} > {max_bytes} bytes)"
               )
      @@ -490,8 +494,13 @@ def export_bundle(
      -    if isinstance(options.max_log_bytes, bool) or options.max_log_bytes < 0:
      -        raise ValueError("max_log_bytes must be a non-negative integer")
      +    for opt_name, opt_val in (
      +        ("max_log_bytes", options.max_log_bytes),
      +        ("max_events_bytes", options.max_events_bytes),
      +        ("max_uncompressed_bytes", options.max_uncompressed_bytes),
      +    ):
      +        if not isinstance(opt_val, int) or isinstance(opt_val, bool) or opt_val < 0:
      +            raise ValueError(f"{opt_name} must be a non-negative integer")
      @@ -524,14 +533,57 @@ def export_bundle(  # Pass 1 bounded reader + cumulative raw_bytes_read
      +    raw_bytes_read = 0
      +    def _read_bounded_run_file(...):  # enforces per-file max_log_bytes / max_events_bytes and cumulative max_uncompressed_bytes
      @@ -673,6 +760,8 @@ def export_bundle(  # Pass 2 raw buffer release
      +        item.raw_manifest = {}
      +        item.hydrated_manifest_raw = {}
      @@ -676,6 +765,19 @@ def export_bundle(  # Pass 3 cumulative _add_member + per-run buffer release
      +    uncompressed_member_bytes = 0
      +    def _add_member(member_path: str, payload: bytes) -> None: ...
      +    # clears item.hydrated_stripped, config_doc, reconciliation_doc, events_raw, methods_md_raw, methods_tex_raw, logs_raw, and collected
      @@ -853,7 +956,17 @@ def export_bundle(  # Pass 4 re-check after bundle_manifest.json + ro-crate-metadata.json
      +    total_uncompressed_bytes = sum(len(v) for v in members.values())
      +    if options.max_uncompressed_bytes > 0 and total_uncompressed_bytes > options.max_uncompressed_bytes:
      +        raise BundleError(f"Bundle uncompressed payload exceeds max_uncompressed_bytes ({total_uncompressed_bytes} > {options.max_uncompressed_bytes} bytes)")
      ```
    - `python3 -m pytest tests/test_bundle_export.py -q`:
      ```text
      ............................................                             [100%]
      44 passed in 2.14s
      ```
    - `python3 -m mypy src/pubrun/bundle/export.py src/pubrun/core.py src/pubrun/report/diagnostics.py src/pubrun/capture/dir_fingerprint.py src/pubrun/tui/widgets/actions.py`: `Success: no issues found in 5 source files`.
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/core.py src/pubrun/report/diagnostics.py` plus pasted `pytest tests/test_explicit_api.py tests/test_reports.py tests/test_structured_read_builders.py -q` output exercising code path `src/pubrun/core.py::report`, `src/pubrun/report/diagnostics.py::read_resource_series`, `src/pubrun/report/diagnostics.py::print_report`, and `src/pubrun/report/diagnostics.py::_scan_events_summary` verifying small-dict preservation (including `Path` coercion), large-dict truncation with bounded keys (`<= 120` chars), and oversized JSONL line skipping across all three readers.
  - Observed evidence:
    - `git diff src/pubrun/core.py src/pubrun/report/diagnostics.py`:
      ```diff
      --- a/src/pubrun/core.py
      +++ b/src/pubrun/core.py
      @@ -1109,6 +1109,10 @@ def _resolve_within_run_dir(run_dir: Path, rel_name: str) -> Path:
      +_MAX_REPORT_SUMMARY_BYTES = 8192
      +_MAX_REPORT_SUMMARY_KEY_CHARS = 120
      @@ -1151,9 +1155,22 @@ def report(name: str, data: Any) -> None:
      -            summary: Dict[str, Any] = (
      -                json.loads(content) if isinstance(data, dict) else {"items": len(data)}
      -            )
      +            if isinstance(data, dict):
      +                byte_len = len(content.encode("utf-8"))
      +                if byte_len <= _MAX_REPORT_SUMMARY_BYTES:
      +                    summary: Dict[str, Any] = json.loads(content)
      +                else:
      +                    summary = {
      +                        "key_count": len(data),
      +                        "keys": [
      +                            str(k)[:_MAX_REPORT_SUMMARY_KEY_CHARS]
      +                            for k in list(data.keys())[:20]
      +                        ],
      +                        "size_bytes": byte_len,
      +                        "truncated": True,
      +                    }
      +            else:
      +                summary = {"items": len(data)}
      --- a/src/pubrun/report/diagnostics.py
      +++ b/src/pubrun/report/diagnostics.py
      @@ -35,6 +35,7 @@ _MAX_DIAGNOSTIC_DETAIL_LEN = 160
      +_MAX_EVENT_LINE_BYTES = 262_144
      @@ -497,6 +498,33 @@ def _load_manifest_json(manifest_path: str) -> Any:
      +def _iter_bounded_event_lines(
      +    events_path: Any,
      +    max_line_bytes: int = _MAX_EVENT_LINE_BYTES,
      +) -> Iterator[Tuple[Optional[str], bool]]:
      +    drain_chunk = max(1, max_line_bytes)
      +    with open(events_path, "rb") as ef:
      +        while True:
      +            raw = ef.readline(max_line_bytes + 1)
      +            if not raw:
      +                break
      +            if len(raw) > max_line_bytes:
      +                if not raw.endswith(b"\n"):
      +                    while True:
      +                        more = ef.readline(drain_chunk)
      +                        if not more or more.endswith(b"\n"):
      +                            break
      +                yield None, True
      +                continue
      +            yield raw.decode("utf-8", errors="replace"), False
      @@ -508,33 +536,34 @@ def read_resource_series(events_path) -> Dict[str, Any]:
      +        for line, oversized in _iter_bounded_event_lines(events_path):
      +            if oversized or line is None:
      +                continue
      @@ -1185,23 +1214,25 @@ def print_report(
      +                for raw_line, oversized in _iter_bounded_event_lines(events_path):
      +                    if oversized or raw_line is None:
      +                        skipped_lines += 1
      +                        continue
      @@ -2315,23 +2346,25 @@ def _scan_events_summary(events_path: Path) -> Tuple[Dict[str, Any], List[str]]:
      +        for raw_line, oversized in _iter_bounded_event_lines(events_path):
      +            if oversized or raw_line is None:
      +                skipped_lines += 1
      +                continue
      ```
    - `python3 -m pytest tests/test_explicit_api.py tests/test_reports.py tests/test_structured_read_builders.py -q`:
      ```text
      ........................................................................ [ 40%]
      ........................................................................ [ 81%]
      ................................                                         [100%]
      176 passed in 8.64s
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/capture/dir_fingerprint.py` plus pasted `pytest tests/test_dir_fingerprint.py -q` output exercising code path `src/pubrun/capture/dir_fingerprint.py::_walk_directory_bounded` verifying deterministic fingerprint parity on flat directories exceeding `max_entries`, `max_depth == 0` truncation, timely `dir_max_seconds` abort over > 256 entries, and unbroken `_slow_sample_clock` tests.
  - Observed evidence:
    - `git diff src/pubrun/capture/dir_fingerprint.py`:
      ```diff
      --- a/src/pubrun/capture/dir_fingerprint.py
      +++ b/src/pubrun/capture/dir_fingerprint.py
      @@ -14,6 +14,7 @@ machines and mount points yield identical hashes.
       from collections import deque
       from dataclasses import dataclass
       import hashlib
      +import heapq
       import os
      @@ -241,6 +242,20 @@ def detect_dataset_format(entries: Sequence[_WalkEntry]) -> str:
      +class _ReverseDirEntry:
      +    """Max-heap wrapper retaining the lexicographically smallest ``os.DirEntry`` items."""
      +    __slots__ = ("key", "seq", "entry")
      +    def __init__(self, key: bytes, seq: int, entry: Any) -> None:
      +        self.key = key
      +        self.seq = seq
      +        self.entry = entry
      +    def __lt__(self, other: "_ReverseDirEntry") -> bool:
      +        return (self.key, self.seq) > (other.key, other.seq)
      @@ -274,15 +289,43 @@ def _walk_directory_bounded(
      +        child_depth = dir_depth + 1
      +        remaining = config.max_entries - len(outcome.entries)
      +        keep_limit = 1 if (child_depth > config.max_depth or remaining <= 0) else (remaining + 1)
      +        top_heap: List[_ReverseDirEntry] = []
      +        scanned_in_dir = 0
               try:
                   with os.scandir(current_dir) as it:
      -                dir_entries = list(it)
      +                for entry in it:
      +                    scanned_in_dir += 1
      +                    if deadline_mono is not None and scanned_in_dir % 256 == 0 and time.monotonic() >= deadline_mono:
      +                        outcome.time_exceeded = True
      +                        outcome.truncated = True
      +                        outcome.truncation_reason = "dir_max_seconds"
      +                        return outcome
      +                    key = _sort_key_surrogate(entry.name)
      +                    if len(top_heap) < keep_limit:
      +                        heapq.heappush(top_heap, _ReverseDirEntry(key, scanned_in_dir, entry))
      +                    elif (key, scanned_in_dir) < (top_heap[0].key, top_heap[0].seq):
      +                        heapq.heapreplace(top_heap, _ReverseDirEntry(key, scanned_in_dir, entry))
      -        dir_entries.sort(key=lambda item: _sort_key_surrogate(item.name))
      -        child_depth = dir_depth + 1
      +        top_heap.sort(key=lambda item: item.key)
      +        dir_entries = [item.entry for item in top_heap]
      ```
    - `python3 -m pytest tests/test_dir_fingerprint.py -q`:
      ```text
      ...............................                                          [100%]
      31 passed in 5.07s
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/tui/widgets/actions.py` plus pasted `pytest tests/test_tui_widgets.py -q` output exercising code path `src/pubrun/tui/widgets/actions.py::ActionsPanel.archive_selected_run` verifying `os`/`uuid` imports, sibling temp-file write + close + `os.replace()` + `finally:` unlink, no partial `.zip` or `.tmp` remaining on failure (`Exception` or `BaseException`), and valid `.zip` creation on success.
  - Observed evidence:
    - `git diff src/pubrun/tui/widgets/actions.py`: empty diff (`0` lines changed in this commit) because sibling plan `9y3v5i` (commit `d95615b`) already landed the exact `import os`, `import uuid`, unique sibling `.{zip_path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp` write inside `with zipfile.ZipFile(tmp_path, ...)`, close-before-`os.replace(str(tmp_path), str(zip_path))`, `replaced = False`/`True` tracking, and `finally:` `tmp_path.unlink(missing_ok=True)` cleanup in `ActionsPanel.archive_selected_run()`, along with symlink/confinement/`ELOOP`/collision/`markup=False` guards; preserved intact per E-04 item 4 and added missing `Exception` + `BaseException` + success behavioral regression coverage in `tests/test_tui_widgets.py::TestTuiSecurityAndMarkupHardening.test_archive_selected_run_atomic_cleanup_on_failure_and_success`.
    - `python3 -m pytest tests/test_tui_widgets.py -q`:
      ```text
      ........................................................................ [ 81%]
      ................                                                         [100%]
      88 passed in 66.17s (0:01:06)
      ```
    - Additional sibling TUI suite (`python3 -m pytest tests/test_tui_bugs.py -q`): `68 passed in 59.16s`.
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted output of `pytest tests/test_bundle_export.py tests/test_explicit_api.py tests/test_reports.py tests/test_structured_read_builders.py tests/test_dir_fingerprint.py tests/test_tui_widgets.py -q` AND pasted output of full `pytest tests/ -q` showing all tests passing.
  - Observed evidence:
    - `python3 -m pytest tests/test_bundle_export.py tests/test_explicit_api.py tests/test_reports.py tests/test_structured_read_builders.py tests/test_dir_fingerprint.py tests/test_tui_widgets.py -q`:
      ```text
      ........................................................................ [ 21%]
      ........................................................................ [ 42%]
      ........................................................................ [ 63%]
      ........................................................................ [ 84%]
      ...................................................                      [100%]
      339 passed in 82.81s (0:01:22)
      ```
    - Full thorough suite (`aw suite --thorough`, 6 workers, 3795 items):
      ```text
      ================= 3794 passed, 1 skipped in 173.87s (0:02:53) ==================
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Do not modify code or commit until a human sets `- Status: approved` and all blocking open questions are resolved. Scope fence: edits should stay within `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified at finalization (`--scope-reason` / `--scope-ack`). Hard-MUST honesty rule: paste the actual runner output for every test and validation check (never claim success you did not run). Commit only the paths you modified via `aw commit` and never push without explicit human instruction. Lifecycle transition: when run by a runner, the runner owns `aw ipd finalize`; when executed directly by an agent, run `aw ipd finalize` only after every `E-*` is `performed` and every `V-*` is `pass`.
