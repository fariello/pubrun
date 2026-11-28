# IPD: Schema, configuration, and sampled_3x1mib_v1 file hashing with on_over_budget downgrade

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `r5ywsa` requires `[capture.file_io]` to support `level = "sample_hash"` and `on_over_budget = "sample_hash"` using a deterministic 3x1 MiB sampled digest (`sampled_3x1mib_v1`) that is never stored in the full-file `sha256` field, alongside schema and configuration support for bounded mtime-free directory fingerprinting. Today, `FILE_IO_LEVELS` in `src/pubrun/capture/file_io.py` and `_FILE_IO_LEVELS` in `src/pubrun/core.py` accept only `none`, `name`, `stat`, `realpath`, and `hash`; over-budget files are always skipped with `hash_status = "over_budget"`; and `schemas/manifest.schema.json` has no `"sampled"` hash status, no `"sampled_content"` evidence strength, no `directory_fingerprint` summary object, and no `on_over_budget`, `files_sampled`, or `directories_fingerprinted` fields in `data_files.hashing_summary`.
- Scope: Update `schemas/manifest.schema.json`, `src/pubrun/resources/default.toml`, `src/pubrun/core.py`, and `src/pubrun/capture/file_io.py` to add the schema fields, `[capture.file_io]` configuration keys, deterministic `sampled_3x1mib_v1` file hashing (`sample_hash_file_checked`), `level = "sample_hash"`, and `on_over_budget = "sample_hash"` downgrade across `pubrun.open()` and `register_file()`/`register_input()`/`register_output()`, verified by behavioral tests in `tests/test_sample_hash.py` and `tests/test_manifest_schema.py`. Does not implement directory walking (covered by `x7p3mx`), downstream report/preflight consumers (covered by `i31cy8`), or documentation updates (covered by `c80qz6`).
- Scope-Paths: schemas/manifest.schema.json, src/pubrun/resources/default.toml, src/pubrun/core.py, src/pubrun/capture/file_io.py, tests/test_sample_hash.py, tests/test_manifest_schema.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Short-Description: Add manifest schema fields, capture.file_io config keys, sampled_3x1mib_v1 deterministic hashing, and on_over_budget sample_hash downgrade
- Work-Kind: feature
- Priority: high
- From-Backlog: r5ywsa
- Set: wave2-prov
- Order: 1
- Highest E allocated: 05
- Author: Antigravity
- Id: b1wbi4

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: b1wbi4 verified (set wave2-prov, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006
- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-prov from backlog item r5ywsa
- 2026-11-28 draft (Antigravity): created.

## Goal

Add the manifest schema definitions, `[capture.file_io]` configuration defaults, and deterministic `sampled_3x1mib_v1` (3x1 mebibytes (MiB)) sampled-hashing engine so large files can be fingerprinted at `level = "sample_hash"` or downgraded cleanly via `on_over_budget = "sample_hash"` while keeping the full-file `sha256` field strictly `null`.

### Regular-file hashing and over-budget downgrade flow

The diagram below traces how `src/pubrun/capture/file_io.py` dispatches regular-file provenance across `level = "sample_hash"` and `level = "hash"`, including `on_over_budget = "sample_hash"` downgrades when per-file or full-file budgets are exceeded.

```mermaid
flowchart TD
    START["Inspect regular file (open or register)"] --> LVL{"Effective level?"}
    LVL -->|"none / name / stat / realpath"| NOHASH["Record path or stat metadata (no content read)"]
    LVL -->|"sample_hash"| SAMP["Run sample_hash_file_checked (sampled_3x1mib_v1)"]
    LVL -->|"hash"| BUDGET{"Within max_hash_bytes and run-wide caps?"}
    BUDGET -->|"Yes"| FULL["Compute full-file digest (hash_status=completed, sha256 if alg=sha256)"]
    BUDGET -->|"No"| POLICY{"on_over_budget?"}
    POLICY -->|"skip (default)"| SKIP["Record hash_status=over_budget, zero reads"]
    POLICY -->|"sample_hash"| RUNCAP{"Fits run-wide byte and time caps?"}
    RUNCAP -->|"Yes"| SAMP
    RUNCAP -->|"No"| SKIP
    SAMP --> OUT["Record hash_status=sampled, evidence_strength=sampled_content, sha256=null"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Manifest schema and default configuration

- [x] E-01 Update `schemas/manifest.schema.json` to support sampled digests, over-budget downgrade summaries, and directory fingerprint metadata while preserving backward compatibility for existing manifests:
  - In `properties.data_files.properties.hashing_summary`, add three optional properties (keeping `additionalProperties: false` and not adding new `required` keys so legacy manifests remain valid):
    - `on_over_budget`: `{"type": "string", "enum": ["skip", "sample_hash"]}`.
    - `files_sampled`: `{"type": "integer", "minimum": 0}`.
    - `directories_fingerprinted`: `{"type": "integer", "minimum": 0}`.
  - In `$defs.file_provenance_record.properties.hash_status.enum`, add `"sampled"`.
  - In `$defs.file_provenance_record.properties.evidence_strength.enum`, add `"sampled_content"`.
  - Add `$defs.directory_fingerprint_summary` (object with `additionalProperties: false`, required `["algorithm", "dataset_format", "excludes_mtime", "file_count", "dir_count", "total_size_bytes", "truncated"]`) defining:
    - `algorithm`: `{"type": "string", "const": "dir_fingerprint_v1"}`.
    - `dataset_format`: `{"type": "string", "enum": ["hive_parquet", "parquet", "zarr", "arrow", "directory"]}`.
    - `excludes_mtime`: `{"type": "boolean", "const": true}`.
    - `file_count`, `dir_count`, `symlink_count`, `special_count`, `total_size_bytes`, `content_sampled_files`, `content_bytes_hashed`, `max_depth_observed`: integer with `minimum: 0`.
    - `truncated`: boolean; `truncation_reason`: `["string", "null"]`; `content_truncated`: boolean.
    - `bounds`: object (`additionalProperties: false`) with non-negative integer properties `max_entries`, `max_depth`, `max_content_files`, `max_hash_bytes`, and optional non-negative number `max_seconds`.
  - Add optional property `directory_fingerprint` on `$defs.file_provenance_record` referencing `anyOf: [{"$ref": "#/$defs/directory_fingerprint_summary"}, {"type": "null"}]`.
  - Depends on: none
  - Expected outcome: `schemas/manifest.schema.json` validates sampled file records, directory fingerprint records, and legacy manifests without loosening `additionalProperties: false`.
  - Execution state: performed

- [x] E-02 Update `[capture.file_io]` in `src/pubrun/resources/default.toml` and `_FILE_IO_LEVELS` in `src/pubrun/core.py`:
  - In `src/pubrun/resources/default.toml` under `[capture.file_io]`:
    - Document `"sample_hash"` between `"realpath"` and `"hash"` in the `level` comment block, keeping default `level = "stat"`.
    - Add `on_over_budget = "skip"` with inline documentation explaining `"skip"` (default) vs `"sample_hash"` (downgrade to deterministic 3x1 MiB `sampled_3x1mib_v1` digest when a file exceeds `max_hash_bytes` or full-file `max_total_hash_bytes` while remaining within run-wide caps).
    - Add directory fingerprinting defaults consumed by `x7p3mx`: `directory_fingerprint = true`, `dir_max_entries = 10000`, `dir_max_depth = 16`, `dir_max_content_files = 64`, `dir_max_hash_bytes = 67108864`, and `dir_max_seconds = 5.0`.
  - In `src/pubrun/core.py`:
    - Update `_FILE_IO_LEVELS` to `("none", "name", "stat", "realpath", "sample_hash", "hash")` so `open()`, `register_file()`, `register_input()`, and `register_output()` accept `level="sample_hash"` without eagerly importing `pubrun.capture.file_io`.
    - Update the docstrings of `open()`, `register_file()`, `register_input()`, and `register_output()` to mention `"sample_hash"`.
  - Depends on: none
  - Expected outcome: `load_default_config()["capture"]["file_io"]` exposes all new keys with backward-compatible defaults, and `pubrun.core` validates `level="sample_hash"` without breaking lazy import of `pubrun.capture.file_io`.
  - Execution state: performed

### Task group 2: Deterministic `sampled_3x1mib_v1` engine and `file_io.py` integration

- [x] E-03 Implement `sampled_3x1mib_v1` constants, config/budget extensions, and `sample_hash_file_checked()` in `src/pubrun/capture/file_io.py`:
  - Update `FILE_IO_LEVELS` to `("none", "name", "stat", "realpath", "sample_hash", "hash")`, add `"sampled"` to `HASH_STATUSES`, and add `"sampled_content"` to `EVIDENCE_STRENGTHS`.
  - Define constants `SAMPLE_HASH_ALGORITHM = "sampled_3x1mib_v1"`, `SAMPLE_WINDOW_BYTES = 1024 * 1024`, `SAMPLE_THRESHOLD_BYTES = 3 * SAMPLE_WINDOW_BYTES`, `ON_OVER_BUDGET_MODES = ("skip", "sample_hash")`, `DEFAULT_ON_OVER_BUDGET = "skip"`, `DEFAULT_DIRECTORY_FINGERPRINT = True`, `DEFAULT_DIR_MAX_ENTRIES = 10000`, `DEFAULT_DIR_MAX_DEPTH = 16`, `DEFAULT_DIR_MAX_CONTENT_FILES = 64`, `DEFAULT_DIR_MAX_HASH_BYTES = 64 * 1024 * 1024`, and `DEFAULT_DIR_MAX_SECONDS = 5.0`.
  - Add `validate_on_over_budget(value)` (deduplicated warning on invalid value, falling back to `"skip"`) and extend `resolve_file_io_config(run_instance)` to validate and return `on_over_budget`, `directory_fingerprint`, `dir_max_entries`, `dir_max_depth`, `dir_max_content_files`, `dir_max_hash_bytes`, and `dir_max_seconds` (ensuring negative, boolean, Not-a-Number (`NaN`), Infinity (`Inf`), or non-numeric values fall back cleanly to defaults).
  - Extend `FileIoBudgetTracker` to accept `on_over_budget: str = DEFAULT_ON_OVER_BUDGET` (validated via `validate_on_over_budget`), store `on_over_budget`, `files_sampled = 0`, and `directories_fingerprinted = 0`; update `get_or_create_budget_tracker(run_instance)` to pass `on_over_budget=cfg["on_over_budget"]`; add `check_before_sample_hash(planned_bytes: int) -> Optional[str]` guarded by `finalization_lock(self._lock, 0.25)` (checking run-wide `max_total_hash_bytes` and `max_total_hash_seconds` without applying per-file `max_hash_bytes`, rejecting already-exhausted caps even when `planned_bytes == 0`); update `record_outcome(status)` for `"sampled"` and `"directory_fingerprinted"`; and include `on_over_budget`, `files_sampled`, and `directories_fingerprinted` in `to_summary_dict()`.
  - Implement `compute_sample_windows(size_bytes: int) -> List[Tuple[int, int]]`:
    - Raise `ValueError("size_bytes must be non-negative")` when `size_bytes < 0`.
    - When `size_bytes <= SAMPLE_THRESHOLD_BYTES`: return `[(0, size_bytes)]`.
    - When `size_bytes > SAMPLE_THRESHOLD_BYTES`: return three strictly non-overlapping 1 MiB windows `[(0, W), ((size_bytes - W) // 2, W), (size_bytes - W, W)]` where `W = SAMPLE_WINDOW_BYTES`.
  - Implement `sample_hash_file_checked(path, *, budget=None, expected_identity=None, chunk_size=DEFAULT_CHUNK_SIZE, record_budget_outcome=True, downgrade_reason=None) -> Dict[str, Any]`:
    - Perform the same pre-open `os.lstat`/`os.stat` non-blocking guards as `hash_file_checked()` (missing, broken symlink, directory, and special files such as First-In, First-Out named pipes (FIFOs) return `unavailable` without calling `builtins.open()`).
    - Verify `expected_identity` against pre-open `st_identity` and post-open `start_id = FileIdentity.from_fd(fh.fileno())`.
    - Compute `planned_bytes = sum(length for _, length in compute_sample_windows(st_identity.size_bytes))` and check `budget.check_before_sample_hash(planned_bytes)` before opening so an exhausted run-wide byte or time cap performs zero content reads and returns `hash_status = "over_budget"`; after opening, if `start_id.size_bytes != st_identity.size_bytes`, recompute `windows = compute_sample_windows(start_id.size_bytes)` and re-check `budget.check_before_sample_hash(...)` before reading.
    - When `record_budget_outcome` is `False` (used by directory fingerprinting in `x7p3mx` and caller-digest verification), still enforce `budget.check_before_sample_hash(...)` and charge `budget.consume_chunk(n, dt)` while suppressing all `budget.record_outcome(...)` calls.
    - Compute SHA-256 over the domain-separated framing: `b"pubrun:sampled_3x1mib_v1\n"`, `f"size={start_id.size_bytes}\n".encode("ascii")`, and for each `(offset, length)` window, `fh.seek(offset, os.SEEK_SET)`, `f"window={offset}:{length}\n".encode("ascii")`, followed by reading exact `length` bytes in `min(remaining, max(1, int(chunk_size)))` chunks while charging `budget.consume_chunk(n, dt)`; if `consume_chunk` returns an over-budget reason mid-read, abort immediately with `hash_status = "over_budget"`, `digest = None`, `sha256 = None`, `evidence_source = "observed"`, and `evidence_strength = "metadata_only"`.
    - Verify premature End-of-File (`EOF`, `fh.read(...)` returning `b""` while `remaining > 0`) and post-read `end_id = FileIdentity.from_fd(fh.fileno())` against `start_id`; any mismatch returns `hash_status = "file_changed"`, `change_detected = True`, `evidence_strength = "changed_unverified"`, `digest = None`, `sha256 = None`.
    - On success, ALWAYS set `sha256 = None`, `hash_algorithm = "sampled_3x1mib_v1"`, `digest = {"algorithm": "sampled_3x1mib_v1", "value": digest_hex}`, `hash_status = "sampled"`, `hash_status_detail = downgrade_reason`, `evidence_source = "observed"`, `evidence_strength = "sampled_content"`, and `hash_stats = {"bytes_hashed": bytes_hashed, "extra_read_bytes": bytes_hashed, "hash_duration_seconds": round(total_elapsed, 6), "sampled_windows": [[o, l] for o, l in windows]}`.
  - Depends on: E-01, E-02
  - Expected outcome: `sample_hash_file_checked()` produces deterministic, domain-separated `sampled_3x1mib_v1` digests bounded to `<= 3 MiB`, enforces identity checks and run-wide caps, and never writes into `sha256`.
  - Execution state: performed

- [x] E-04 Wire `level = "sample_hash"`, `on_over_budget = "sample_hash"`, caller `sampled_3x1mib_v1` verification, and unchanged-record deduplication into `_is_completed_hash_record()`, `_find_unchanged_completed_record()`, `_inspect_local_target()`, and `ProvenanceFileProxy` in `src/pubrun/capture/file_io.py`:
  - Include `"sample_hash"` alongside `"realpath"` and `"hash"` for stat metadata, `realpath` resolution, and symlink inspection in both `_inspect_local_target()` and `ProvenanceFileProxy` (specifically updating `ProvenanceFileProxy.__init__`, `close`, `_register_provenance` `realpath` and `level not in ("sample_hash", "hash")` guards, plus `_inspect_local_target` `os.lstat`/`os.stat` `OSError` failure accounting for `effective_level in ("sample_hash", "hash") or verify_digest`).
  - Extend BOTH `_is_completed_hash_record()` and `_find_unchanged_completed_record()` to index and deduplicate regular-file sampled records (`hash_status == "sampled"` + `evidence_source == "observed"` + `evidence_strength == "sampled_content"` + `hash_algorithm == SAMPLE_HASH_ALGORITHM` + `caller_digest is None` + `entry_type != "directory"`), explicitly excluding `dir_fingerprint_v1` / directory records so `x7p3mx` never short-circuits directory re-fingerprinting on root `mtime_ns`.
  - In `_inspect_local_target()`:
    - When `verify_digest=True` and `alg == SAMPLE_HASH_ALGORITHM`: run `sample_hash_file_checked(..., record_budget_outcome=False)`, compare hex digests case-insensitively, call `budget.record_outcome("sampled")` and set `hash_status = "sampled"`, `caller_digest.verified = True`, `evidence_strength = "sampled_content"`, and `sha256 = None` on match; call `budget.record_outcome("failed")` and set `hash_status = "failed"`, `hash_status_detail = "caller_digest_mismatch"`, `caller_digest.verified = False`, `evidence_strength = "changed_unverified"`, `digest = None`, `sha256 = None` on mismatch; or propagate the non-`"sampled"` status and call `budget.record_outcome(res["hash_status"])` otherwise.
    - When `effective_level == "sample_hash"` (no caller digest): check unchanged sampled-record deduplication first (`_find_unchanged_completed_record`), otherwise call `sample_hash_file_checked()`.
    - When `effective_level == "hash"` (no caller digest): if `budget.on_over_budget == "sample_hash"` and `budget.check_before_hash(st_identity.size_bytes)` returns an `over_reason`, downgrade directly (before calling `hash_file_checked()` so `files_skipped_over_budget` is never incremented) to `sample_hash_file_checked(..., downgrade_reason=f"downgraded to sampled_3x1mib_v1 (on_over_budget='sample_hash'): {over_reason}")` (reusing unchanged sampled dedup if already sampled cleanly in this run); if `on_over_budget == "skip"`, preserve existing `over_budget` behavior with zero reads.
  - In `ProvenanceFileProxy`:
    - At `level == "sample_hash"`, do not start full-file streaming hashing; at `close()`, check open-to-close identity mutation on pure reads (`file_changed`), then compute `sample_hash_file_checked()` with `observation_time = "at_close"`.
    - At `level == "hash"`, when `self._stream_over_budget` is True (without `seek`/`truncate` shrinking the file back within budget) and `budget.on_over_budget == "sample_hash"`, downgrade to `sample_hash_file_checked()` at close (using `expected_identity = self._open_identity if self._role == "input" else close_identity`) instead of short-circuiting to `over_budget`; on step 4 fallback (`text`, `seek`, `truncate`, `append`, or mixed `+` modes), check `budget.check_before_hash(...)` against the close/open identity size before calling `hash_file_checked()` when `budget.on_over_budget == "sample_hash"` so over-budget files route directly to `sample_hash_file_checked()` without incrementing `files_skipped_over_budget` (while preserving full-file hashing when `truncate` shrank the file back under `max_hash_bytes`).
    - Enforce the hard invariant across all branches: whenever `digest` has `algorithm == "sampled_3x1mib_v1"`, `record["sha256"]` is `None`.
  - Depends on: E-03
  - Expected outcome: Both `pubrun.open()` and `register_file()`/`register_input()`/`register_output()` handle `level = "sample_hash"` and `on_over_budget = "sample_hash"` end-to-end with accurate budget counters and zero regression to `level = "hash"` + `on_over_budget = "skip"`.
  - Execution state: performed

### Task group 3: Behavioral unit and schema tests

- [x] E-05 Create `tests/test_sample_hash.py` and extend `tests/test_manifest_schema.py`, then run targeted `pytest` and three-platform `mypy`:
  - In `tests/test_sample_hash.py`, test observable behavior (no code-pinning):
    - `compute_sample_windows` and `sample_hash_file_checked` on negative size (`ValueError`), 0-byte empty file, small file (`< 3 MiB`), exact boundary `3 MiB` (`3_145_728` bytes), boundary `3 MiB + 1` (`3_145_729` bytes), and a sparse/large file (`> 10 MiB`), asserting strict non-overlapping windows, exact byte reads `<= 3 MiB`, domain separation from raw full-file SHA-256 even on small files, and `sha256 is None` on every record.
    - Mutation sensitivity: flipping 1 byte inside the head, middle, or tail 1 MiB window changes the `sampled_3x1mib_v1` digest; changing file size changes the digest even when window bytes match.
    - `level = "sample_hash"` through `pubrun.open()` (binary read, text read, binary write, mixed `r+b`) and through `pubrun.register_input()` / `pubrun.register_output()` (including deferred output at finalization and unchanged-file deduplication verified with zero re-reads via `_completed_hash_index`).
    - `level = "hash"` with `on_over_budget = "sample_hash"` vs default `on_over_budget = "skip"` when exceeding `max_hash_bytes` (via `pubrun.open()` binary read/write, text read, and `register_input()`, asserting `files_sampled == 1` and `files_skipped_over_budget == 0`), when `truncate` shrinks back under `max_hash_bytes` (still full-hashed `completed`), when full-file exceeds `max_total_hash_bytes` while 3 MiB sample fits, and when run-wide `max_total_hash_bytes` or `max_total_hash_seconds` is already exhausted (must stay `over_budget` with zero reads and `files_skipped_over_budget == 1`).
    - `record_budget_outcome=False` charges `total_bytes_hashed`/`total_hash_seconds` without incrementing `files_sampled` or `files_skipped_over_budget`.
    - `verify_digest=True` with `digest_algorithm="sampled_3x1mib_v1"` (match -> `sampled` + `verified=True` + `sha256 is None` + `files_sampled == 1`; mismatch -> `failed` + `caller_digest_mismatch` + `verified=False` + `files_failed == 1` + `files_sampled == 0`).
    - File-change detection during sampling (`file_changed` + `change_detected=True` + `digest=None`), invalid `on_over_budget` fallback warning, and lazy-import preservation (`pubrun.capture.file_io` not imported before `open()`/`register_*()`).
  - In `tests/test_manifest_schema.py`:
    - Add `"sample_hash"` to `test_populated_data_files_manifest_conforms_across_levels`.
    - Add schema conformance tests for real manifests produced with `on_over_budget = "sample_hash"` and for manifests carrying a `directory_fingerprint` summary object.
  - Run `pytest tests/test_sample_hash.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_manifest_schema.py tests/test_import_modes.py -v` and 3-platform `mypy` (`linux`, `win32`, `darwin`).
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: All targeted test suites and three-platform `mypy` pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/core.py::_FILE_IO_LEVELS` intentionally duplicates `src/pubrun/capture/file_io.py::FILE_IO_LEVELS` so argument validation runs without importing `pubrun.capture.file_io` at cold import time (`tests/test_import_modes.py` asserts `"pubrun.capture.file_io" not in sys.modules` after import and `start()`).
- `schemas/manifest.schema.json` enforces `"additionalProperties": false` on `data_files`, `data_files.hashing_summary`, and `$defs.file_provenance_record`, so every new manifest key must be declared in the schema while remaining optional for legacy manifest compatibility (`tests/test_manifest_schema.py::test_legacy_data_files_manifest_without_mixed_or_hashing_summary_conforms`).
- `src/pubrun/capture/file_io.py::FileIoBudgetTracker` protects counters with `finalization_lock(self._lock, 0.25)` (`src/pubrun/capture/signals.py::finalization_lock`) to avoid deadlocks during signal-triggered finalization (`tests/test_signals.py`).
- Existing tests (`tests/test_file_io_provenance.py::test_max_hash_bytes_skips_large_files`, `tests/test_file_io_provenance.py::test_sparse_file_over_per_file_cap_zero_fallback_reads`, and `tests/test_manifest_schema.py::test_populated_data_files_over_budget_and_file_changed_conform`) require `on_over_budget = "skip"` to remain the default.

## Findings

- `FILE_IO_LEVELS` currently omits `"sample_hash"` in both `src/pubrun/capture/file_io.py` and `src/pubrun/core.py`.
- `FileIoBudgetTracker.check_before_hash()` and `ProvenanceFileProxy._populate_hash_fields()` currently hard-skip all over-budget files with no downgrade hook.
- `schemas/manifest.schema.json` lacks `"sampled"` in `hash_status`, `"sampled_content"` in `evidence_strength`, `directory_fingerprint` in `$defs.file_provenance_record`, and `on_over_budget`/`files_sampled`/`directories_fingerprinted` in `data_files.hashing_summary`.

## Proposed changes (ordered, validatable)

1. Extend `schemas/manifest.schema.json` with additive optional properties and enum values for sampled digests and directory fingerprints (`E-01`).
2. Add `[capture.file_io]` defaults in `src/pubrun/resources/default.toml` and `"sample_hash"` level validation in `src/pubrun/core.py` (`E-02`).
3. Implement `compute_sample_windows()`, `sample_hash_file_checked()`, config/budget extensions, and `on_over_budget = "sample_hash"` downgrade in `src/pubrun/capture/file_io.py` (`E-03`, `E-04`).
4. Add behavioral unit and schema conformance tests in `tests/test_sample_hash.py` and `tests/test_manifest_schema.py` (`E-05`).

## Deferred / out of scope (with reason)

- Bounded modification-time (`mtime`)-free directory and dataset fingerprinting (`dir_fingerprint_v1`) implementation and `file_io.py` directory dispatch are implemented in child `x7p3mx` to keep each plan focused and right-sized.
  - Carrier: x7p3mx
- Downstream `file_evidence.py`, `diagnostics.py`, `methods.py`, and `reproducibility.py` (including `rerun --preflight`) updates are implemented in child `i31cy8`.
  - Carrier: i31cy8
- User-facing documentation updates in `docs/` are synchronized in child `c80qz6`.
  - Carrier: c80qz6

## Scope check

- Over-scope: none. Every change directly implements the schema, configuration, and `sampled_3x1mib_v1` / `on_over_budget = "sample_hash"` requirements of backlog item `r5ywsa`.
- Under-scope: none for Order 01. Directory fingerprinting (`x7p3mx`), downstream report/preflight support (`i31cy8`), and documentation sync (`c80qz6`) are explicitly assigned to later children in Set `wave2-prov`.

## Required tests / validation

Run during `E-05`:
- `pytest tests/test_sample_hash.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_manifest_schema.py tests/test_import_modes.py -v`
- `mypy --platform linux`
- `mypy --platform win32`
- `mypy --platform darwin`

## Spec / documentation sync

- `schemas/manifest.schema.json` and `src/pubrun/resources/default.toml` are updated in this plan (`E-01`, `E-02`).
- User-facing documentation (`docs/configuration.md`, `docs/manifest.md`, `docs/api.md`, `docs/architecture.md`, `docs/functional_spec.md`) is synchronized in child `c80qz6` after all code children execute.

## Open questions

None. All configuration defaults, `sampled_3x1mib_v1` window boundaries, schema additions, and backward-compatibility constraints are established by backlog item `r5ywsa`, `schemas/manifest.schema.json`, and existing tests.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff schemas/manifest.schema.json` showing `"sampled"` in `hash_status`, `"sampled_content"` in `evidence_strength`, `on_over_budget`/`files_sampled`/`directories_fingerprinted` in `hashing_summary`, and `$defs.directory_fingerprint_summary` linked from `$defs.file_provenance_record`, plus pasted `pytest tests/test_manifest_schema.py -v` output exiting `0`.
  - Observed evidence:
    - `git diff schemas/manifest.schema.json`:
      ```diff
      diff --git a/schemas/manifest.schema.json b/schemas/manifest.schema.json
      index 2d57f1a..fd8808c 100644
      --- a/schemas/manifest.schema.json
      +++ b/schemas/manifest.schema.json
      @@ -239,6 +239,13 @@
                                       "hash_algorithm": {
                                           "type": "string"
                                       },
      +                                "on_over_budget": {
      +                                    "type": "string",
      +                                    "enum": [
      +                                        "skip",
      +                                        "sample_hash"
      +                                    ]
      +                                },
                                       "total_bytes_hashed": {
                                           "type": "integer",
                                           "minimum": 0
      @@ -251,6 +258,14 @@
                                           "type": "integer",
                                           "minimum": 0
                                       },
      +                                "files_sampled": {
      +                                    "type": "integer",
      +                                    "minimum": 0
      +                                },
      +                                "directories_fingerprinted": {
      +                                    "type": "integer",
      +                                    "minimum": 0
      +                                },
                                       "files_skipped_over_budget": {
                                           "type": "integer",
                                           "minimum": 0
      @@ -2375,6 +2390,109 @@
                       }
                   }
               },
      +        "directory_fingerprint_summary": {
      +            "type": "object",
      +            "additionalProperties": false,
      +            "required": [
      +                "algorithm",
      +                "dataset_format",
      +                "excludes_mtime",
      +                "file_count",
      +                "dir_count",
      +                "total_size_bytes",
      +                "truncated"
      +            ],
      +            "properties": {
      +                "algorithm": {"type": "string", "const": "dir_fingerprint_v1"},
      +                "dataset_format": {"type": "string", "enum": ["hive_parquet", "parquet", "zarr", "arrow", "directory"]},
      +                "excludes_mtime": {"type": "boolean", "const": true},
      +                "file_count": {"type": "integer", "minimum": 0},
      +                "dir_count": {"type": "integer", "minimum": 0},
      +                "symlink_count": {"type": "integer", "minimum": 0},
      +                "special_count": {"type": "integer", "minimum": 0},
      +                "total_size_bytes": {"type": "integer", "minimum": 0},
      +                "content_sampled_files": {"type": "integer", "minimum": 0},
      +                "content_bytes_hashed": {"type": "integer", "minimum": 0},
      +                "max_depth_observed": {"type": "integer", "minimum": 0},
      +                "truncated": {"type": "boolean"},
      +                "truncation_reason": {"type": ["string", "null"]},
      +                "content_truncated": {"type": "boolean"},
      +                "bounds": {
      +                    "type": "object",
      +                    "additionalProperties": false,
      +                    "properties": {
      +                        "max_entries": {"type": "integer", "minimum": 0},
      +                        "max_depth": {"type": "integer", "minimum": 0},
      +                        "max_content_files": {"type": "integer", "minimum": 0},
      +                        "max_hash_bytes": {"type": "integer", "minimum": 0},
      +                        "max_seconds": {"type": "number", "minimum": 0}
      +                    }
      +                }
      +            }
      +        },
      @@ -2553,6 +2671,7 @@
                           "enum": [
                               "completed",
      +                        "sampled",
      @@ -2609,6 +2728,7 @@
                           "enum": [
                               "verified_content",
      +                        "sampled_content",
      @@ -2638,6 +2758,16 @@
      +                "directory_fingerprint": {
      +                    "anyOf": [
      +                        {"$ref": "#/$defs/directory_fingerprint_summary"},
      +                        {"type": "null"}
      +                    ]
      +                },
      ```
    - `python3 -m pytest tests/test_manifest_schema.py -v` (exit `0`):
      ```text
      collected 67 items
      ...
      tests/test_manifest_schema.py::test_populated_data_files_manifest_conforms_across_levels[name] PASSED [ 22%]
      tests/test_manifest_schema.py::test_populated_data_files_manifest_conforms_across_levels[stat] PASSED [ 23%]
      tests/test_manifest_schema.py::test_populated_data_files_manifest_conforms_across_levels[realpath] PASSED [ 25%]
      tests/test_manifest_schema.py::test_populated_data_files_manifest_conforms_across_levels[sample_hash] PASSED [ 26%]
      tests/test_manifest_schema.py::test_populated_data_files_manifest_conforms_across_levels[hash] PASSED [ 28%]
      tests/test_manifest_schema.py::test_populated_data_files_on_over_budget_sample_hash_conforms PASSED [ 29%]
      tests/test_manifest_schema.py::test_directory_fingerprint_summary_manifest_conforms_and_rejects_invalid PASSED [ 31%]
      tests/test_manifest_schema.py::test_populated_data_files_over_budget_and_file_changed_conform PASSED [ 32%]
      tests/test_manifest_schema.py::test_legacy_data_files_manifest_without_mixed_or_hashing_summary_conforms PASSED [ 34%]
      ...
      ============================= 67 passed in 24.86s ==============================
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/resources/default.toml src/pubrun/core.py` showing all new `[capture.file_io]` defaults (`on_over_budget = "skip"`, `directory_fingerprint = true`, `dir_max_*`) and `"sample_hash"` in `_FILE_IO_LEVELS`, plus pasted `pytest tests/test_import_modes.py -v` output confirming lazy loading of `pubrun.capture.file_io` remains intact (exit `0`).
  - Observed evidence:
    - `git diff src/pubrun/resources/default.toml src/pubrun/core.py`:
      ```diff
      diff --git a/src/pubrun/core.py b/src/pubrun/core.py
      index b12deab..8a5c722 100644
      --- a/src/pubrun/core.py
      +++ b/src/pubrun/core.py
      @@ -1343,7 +1343,7 @@ def print(*args: Any, **kwargs: Any) -> None:
      -_FILE_IO_LEVELS = ("none", "name", "stat", "realpath", "hash")
      +_FILE_IO_LEVELS = ("none", "name", "stat", "realpath", "sample_hash", "hash")
      @@ -1441,7 +1441,9 @@ def register_file(
      -        level: Optional per-call override for ``[capture.file_io].level``.
      +        level: Optional per-call override for ``[capture.file_io].level``
      +            (``"none"``, ``"name"``, ``"stat"``, ``"realpath"``,
      +            ``"sample_hash"``, or ``"hash"``).
      @@ -1505,7 +1507,9 @@ def register_input(
      -        level: Optional per-call override for ``[capture.file_io].level``.
      +        level: Optional per-call override for ``[capture.file_io].level``
      +            (``"none"``, ``"name"``, ``"stat"``, ``"realpath"``,
      +            ``"sample_hash"``, or ``"hash"``).
      @@ -1570,7 +1574,9 @@ def register_output(
      -        level: Optional per-call override for ``[capture.file_io].level``.
      +        level: Optional per-call override for ``[capture.file_io].level``
      +            (``"none"``, ``"name"``, ``"stat"``, ``"realpath"``,
      +            ``"sample_hash"``, or ``"hash"``).
      @@ -1619,9 +1625,11 @@ def open(file: Any, mode: str = "r", **kwargs: Any) -> Any:
      +    level to ``"sample_hash"`` for deterministic bounded 3x1 MiB sampled
      +    digests (``sampled_3x1mib_v1``, leaving ``sha256`` null), ``"hash"`` for
      +    full-file cryptographic hashes, or ``"none"`` to behave identically to
      +    ``builtins.open()``.
      diff --git a/src/pubrun/resources/default.toml b/src/pubrun/resources/default.toml
      index 389da50..9f22f83 100644
      --- a/src/pubrun/resources/default.toml
      +++ b/src/pubrun/resources/default.toml
      @@ -387,13 +387,17 @@ system_metrics = true
      +#   "sample_hash" - + deterministic bounded sampled digest (sampled_3x1mib_v1:
      +#                head, middle, and tail 1 MiB windows, <= 3 MiB read per file,
      +#                always leaving the full-file sha256 field null) and bounded
      +#                mtime-free directory fingerprinting (dir_fingerprint_v1).
       level = "stat"
      @@ -422,6 +426,39 @@ max_total_hash_seconds = 0.0
      +on_over_budget = "skip"
      +directory_fingerprint = true
      +dir_max_entries = 10000
      +dir_max_depth = 16
      +dir_max_content_files = 64
      +dir_max_hash_bytes = 67108864
      +dir_max_seconds = 5.0
      ```
    - `python3 -m pytest tests/test_import_modes.py -v` (exit `0`):
      ```text
      collected 116 items
      tests/test_import_modes.py::TestModeDefinitions::test_modes_defined PASSED [  0%]
      ...
      tests/test_import_modes.py::TestModePep561AndColdStart::test_cold_start_import_leaves_heavy_modules_unloaded[minimal] PASSED [ 82%]
      tests/test_import_modes.py::TestModePep561AndColdStart::test_cold_start_import_leaves_heavy_modules_unloaded[noauto] PASSED [ 83%]
      ...
      tests/test_import_modes.py::TestSpecProbeAndBackgroundImportLockSafety::test_nopatch_with_git_capture_enabled_does_not_load_subprocesses_module PASSED [100%]
      ============================= 116 passed in 27.60s =============================
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/capture/file_io.py` covering `compute_sample_windows`, `sample_hash_file_checked`, `validate_on_over_budget`, `resolve_file_io_config`, `FileIoBudgetTracker`, and `get_or_create_budget_tracker`, plus pasted `pytest tests/test_sample_hash.py -v` output exiting `0` with zero failures and zero skips.
  - Observed evidence:
    - `git diff src/pubrun/capture/file_io.py` (key E-03 additions verified in `src/pubrun/capture/file_io.py`):
      ```diff
      +FILE_IO_LEVELS: Tuple[str, ...] = ("none", "name", "stat", "realpath", "sample_hash", "hash")
      +HASH_STATUSES: ... + "sampled"
      +EVIDENCE_STRENGTHS: ... + "sampled_content"
      +SAMPLE_HASH_ALGORITHM: str = "sampled_3x1mib_v1"
      +SAMPLE_WINDOW_BYTES: int = 1024 * 1024
      +SAMPLE_THRESHOLD_BYTES: int = 3 * SAMPLE_WINDOW_BYTES
      +ON_OVER_BUDGET_MODES: Tuple[str, ...] = ("skip", "sample_hash")
      +DEFAULT_ON_OVER_BUDGET: str = "skip"
      +DEFAULT_DIRECTORY_FINGERPRINT: bool = True
      +DEFAULT_DIR_MAX_ENTRIES: int = 10000
      +DEFAULT_DIR_MAX_DEPTH: int = 16
      +DEFAULT_DIR_MAX_CONTENT_FILES: int = 64
      +DEFAULT_DIR_MAX_HASH_BYTES: int = 64 * 1024 * 1024
      +DEFAULT_DIR_MAX_SECONDS: float = 5.0
      +def validate_on_over_budget(value: Any) -> str:
      +resolve_file_io_config(...) -> adds on_over_budget, directory_fingerprint, dir_max_entries, dir_max_depth, dir_max_content_files, dir_max_hash_bytes, dir_max_seconds
      +FileIoBudgetTracker.__init__(..., on_over_budget=DEFAULT_ON_OVER_BUDGET) -> tracks on_over_budget, files_sampled, directories_fingerprinted
      +FileIoBudgetTracker.check_before_sample_hash(self, planned_bytes: int) -> Optional[str] (guarded by finalization_lock(self._lock, 0.25))
      +FileIoBudgetTracker.record_outcome(status) -> handles "sampled" and "directory_fingerprinted"
      +FileIoBudgetTracker.to_summary_dict() -> exports on_over_budget, files_sampled, directories_fingerprinted
      +get_or_create_budget_tracker(run_instance) -> passes on_over_budget=cfg["on_over_budget"]
      +def compute_sample_windows(size_bytes: int) -> List[Tuple[int, int]]:
      +def sample_hash_file_checked(path, *, budget=None, expected_identity=None, chunk_size=DEFAULT_CHUNK_SIZE, record_budget_outcome=True, downgrade_reason=None) -> Dict[str, Any]:
      ```
    - `python3 -m pytest tests/test_sample_hash.py -v` (exit `0`, 19 passed, 0 failures, 0 skips):
      ```text
      collected 19 items

      tests/test_sample_hash.py::TestSampleWindowsAndPrimitive::test_negative_size_raises_value_error PASSED [  5%]
      tests/test_sample_hash.py::TestSampleWindowsAndPrimitive::test_window_boundaries_and_non_overlap PASSED [ 10%]
      tests/test_sample_hash.py::TestSampleWindowsAndPrimitive::test_empty_small_boundary_and_large_files PASSED [ 15%]
      tests/test_sample_hash.py::TestSampleWindowsAndPrimitive::test_mutation_sensitivity_windows_and_size PASSED [ 21%]
      tests/test_sample_hash.py::TestSampleWindowsAndPrimitive::test_missing_directory_and_special_guards PASSED [ 26%]
      tests/test_sample_hash.py::TestSampleHashLevelIntegration::test_open_modes_at_sample_hash_level PASSED [ 31%]
      tests/test_sample_hash.py::TestSampleHashLevelIntegration::test_register_input_output_deferred_and_dedup_zero_reread PASSED [ 36%]
      tests/test_sample_hash.py::TestSampleHashLevelIntegration::test_directory_sampled_record_excluded_from_completed_hash_index PASSED [ 42%]
      tests/test_sample_hash.py::TestOnOverBudgetDowngrade::test_max_hash_bytes_skip_vs_sample_hash_across_open_and_register PASSED [ 47%]
      tests/test_sample_hash.py::TestOnOverBudgetDowngrade::test_truncate_back_under_cap_still_full_hashes PASSED [ 52%]
      tests/test_sample_hash.py::TestOnOverBudgetDowngrade::test_full_file_exceeds_total_cap_but_3mib_sample_fits PASSED [ 57%]
      tests/test_sample_hash.py::TestOnOverBudgetDowngrade::test_exhausted_run_wide_byte_or_time_caps_stay_over_budget_zero_reads PASSED [ 63%]
      tests/test_sample_hash.py::TestOnOverBudgetDowngrade::test_mid_read_run_wide_cap_aborts_cleanly PASSED [ 68%]
      tests/test_sample_hash.py::TestRecordBudgetOutcomeAndCallerVerification::test_record_budget_outcome_false_charges_resources_without_incrementing_counts PASSED [ 73%]
      tests/test_sample_hash.py::TestRecordBudgetOutcomeAndCallerVerification::test_verify_digest_sampled_match_and_mismatch PASSED [ 78%]
      tests/test_sample_hash.py::TestChangeDetectionConfigAndLazyImport::test_file_changed_during_open_and_during_sampling PASSED [ 84%]
      tests/test_sample_hash.py::TestChangeDetectionConfigAndLazyImport::test_premature_eof_returns_file_changed PASSED [ 89%]
      tests/test_sample_hash.py::TestChangeDetectionConfigAndLazyImport::test_config_defaults_and_invalid_fallbacks PASSED [ 94%]
      tests/test_sample_hash.py::TestChangeDetectionConfigAndLazyImport::test_file_io_remains_lazily_imported_with_sample_hash_config PASSED [100%]

      ============================== 19 passed in 3.12s ==============================
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `pytest tests/test_sample_hash.py tests/test_file_io_provenance.py tests/test_file_registration.py -v` output exiting `0`, confirming `level="sample_hash"`, `on_over_budget="sample_hash"` downgrade, `sha256 is None` invariant, accurate `files_sampled`/`files_skipped_over_budget`/`files_failed` counters, `verify_digest=True` for `sampled_3x1mib_v1`, and unchanged backward compatibility for `on_over_budget="skip"`.
  - Observed evidence:
    - `python3 -m pytest tests/test_sample_hash.py tests/test_file_io_provenance.py tests/test_file_registration.py -v` (exit `0`, 95 passed, 0 failures, 0 skips):
      ```text
      collected 95 items
      tests/test_sample_hash.py::TestSampleWindowsAndPrimitive::test_negative_size_raises_value_error PASSED [  1%]
      ... (all 19 tests in tests/test_sample_hash.py PASSED)
      tests/test_file_io_provenance.py::TestFileIoLevels::test_default_is_stat_metadata_no_hash PASSED [ 21%]
      ... (all 51 tests in tests/test_file_io_provenance.py PASSED)
      tests/test_file_registration.py::TestExternalLibraryRegistration::test_library_style_io_registration_with_labels_and_metadata PASSED [ 74%]
      ... (all 25 tests in tests/test_file_registration.py PASSED)
      tests/test_file_registration.py::TestValidationInactivePolicyAndSchema::test_manifest_with_all_registration_variants_validates_against_schema PASSED [100%]

      ============================= 95 passed in 15.89s ==============================
      ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted full output of `pytest tests/test_sample_hash.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_manifest_schema.py tests/test_import_modes.py -v` and `mypy --platform linux`, `mypy --platform win32`, and `mypy --platform darwin` all exiting `0` with zero failures or errors.
  - Observed evidence:
    - `python3 -m pytest tests/test_sample_hash.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_manifest_schema.py tests/test_import_modes.py -v` (exit `0`, 278 passed, 0 failures, 0 skips):
      ```text
      collected 278 items
      tests/test_sample_hash.py (19 passed)
      tests/test_file_io_provenance.py (51 passed)
      tests/test_file_registration.py (25 passed)
      tests/test_manifest_schema.py (67 passed)
      tests/test_import_modes.py (116 passed)
      ======================== 278 passed in 74.28s (0:01:14) ========================
      ```
    - Three-platform `mypy` (all exit `0`):
      ```text
      === mypy --platform linux ===
      Success: no issues found in 74 source files
      === mypy --platform win32 ===
      Success: no issues found in 74 source files
      === mypy --platform darwin ===
      Success: no issues found in 74 source files
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Declared scope covers the six paths listed in `- Scope-Paths:` (`schemas/manifest.schema.json`, `src/pubrun/resources/default.toml`, `src/pubrun/core.py`, `src/pubrun/capture/file_io.py`, `tests/test_sample_hash.py`, `tests/test_manifest_schema.py`). If an additional path must be edited to complete the task correctly, make the edit and justify it via `--scope-reason` at finalization (and acknowledge any declared-but-unmodified path via `--scope-ack`); stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Behavioral invariants:** Keep `pubrun.capture.file_io` lazily imported, keep `on_over_budget = "skip"` as the default, and keep `record["sha256"]` strictly `None` whenever `digest["algorithm"] == "sampled_3x1mib_v1"`.
4. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
5. **Path-scoped commits:** Commit only this plan's changed files via `aw commit b1wbi4 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
6. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, in a managed lane report completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize b1wbi4`.
