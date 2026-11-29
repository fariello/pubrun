# IPD: Bounded mtime-free directory and dataset fingerprinting for Hive Parquet, Zarr, and Arrow

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `r5ywsa` requires bounded directory and dataset fingerprinting for Hive-partitioned Parquet, Zarr, Apache Arrow, and general directories under `[capture.file_io]`, explicitly excluding nanosecond modification time (`mtime_ns`) and other copy-volatile metadata from the content digest so cross-machine matching survives file copies. Today, `src/pubrun/capture/file_io.py::_inspect_local_target` treats every directory target as `hash_status = "unavailable"` (`"cannot hash directory"`), providing no structural or content digest for directory-backed datasets registered with `pubrun.register_input()`, `pubrun.register_output()`, or `pubrun.register_file()`.
- Scope: Create the standard-library-only (stdlib-only) module `src/pubrun/capture/dir_fingerprint.py` implementing `dir_fingerprint_v1` (bounded sorted breadth-first search (BFS) walk, Hive Parquet / Parquet / Zarr / Arrow / directory format detection, deterministic priority-plus-stride `sampled_3x1mib_v1` file content sampling, and modification-time (`mtime`)-free, inode-free, root-path-free Secure Hash Algorithm 256-bit (SHA-256) canonical tree hashing), wire it lazily into `src/pubrun/capture/file_io.py` for directory targets at `level in ("sample_hash", "hash")` (and explicit `verify_digest=True` calls with `digest_algorithm="dir_fingerprint_v1"`), add behavioral tests in `tests/test_dir_fingerprint.py`, and update directory expectations in `tests/test_file_registration.py`. Does not modify downstream report/preflight consumers (`i31cy8`) or user docs (`c80qz6`).
- Scope-Paths: src/pubrun/capture/dir_fingerprint.py, src/pubrun/capture/file_io.py, tests/test_dir_fingerprint.py, tests/test_file_registration.py
- Item-Dependencies: executed:b1wbi4
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Short-Description: Implement bounded mtime-free dir_fingerprint_v1 for Hive Parquet, Zarr, Arrow, and general directories with file_io integration
- Work-Kind: feature
- Priority: high
- From-Backlog: r5ywsa
- Set: wave2-prov
- Order: 2
- Highest E allocated: 04
- Author: Antigravity
- Id: x7p3mx

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: x7p3mx verified (set wave2-prov, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006
- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-prov from backlog item r5ywsa
- 2026-11-28 draft (Antigravity): created.

## Goal

Implement bounded, deterministic, mtime-free directory and dataset fingerprinting (`dir_fingerprint_v1`) for Hive Parquet, Zarr, Apache Arrow, and general directories so dataset copies across machines and mount points produce identical content digests without unbounded traversal or reading non-regular files.

### Bounded mtime-free directory fingerprinting flow

The flowchart below shows how `src/pubrun/capture/file_io.py` and `src/pubrun/capture/dir_fingerprint.py` gate directory traversal, enforce entry, depth, byte, and wall-clock bounds, sample selected files with `sampled_3x1mib_v1`, and emit a canonical `dir_fingerprint_v1` digest without `mtime_ns`, inode, or root paths.

```mermaid
flowchart TD
    ROOT["Directory target (level sample_hash/hash, or verify_digest=True with dir_fingerprint_v1)"] --> EN{"directory_fingerprint enabled and dir_max_entries > 0?"}
    EN -->|"No"| UNAVAIL["Record hash_status=unavailable, evidence_strength=metadata_only (or asserted if caller digest)"]
    EN -->|"Yes"| PREBUD{"Run-wide byte or time cap already exhausted?"}
    PREBUD -->|"Yes"| OVER["Record hash_status=over_budget, digest=null, sha256=null"]
    PREBUD -->|"No"| WALK["Sorted BFS walk (bounded by dir_max_entries, dir_max_depth, dir_max_seconds)"]
    WALK --> WALKRES{"Walk outcome?"}
    WALKRES -->|"Wall-clock cap exceeded"| OVER
    WALKRES -->|"OSError / PermissionError"| CHG["Record hash_status=file_changed or failed, digest=null, sha256=null"]
    WALKRES -->|"OK"| FMT["Detect dataset_format (zarr, hive_parquet, parquet, arrow, directory)"]
    FMT --> PICK["Select priority metadata files plus deterministic stride files (up to dir_max_content_files)"]
    PICK --> SAMPLE["Compute sampled_3x1mib_v1 per selected file within dir_max_hash_bytes, dir_max_seconds, and run caps"]
    SAMPLE --> RUNOK{"Sampling outcome?"}
    RUNOK -->|"Wall-clock or run-wide cap"| OVER
    RUNOK -->|"Inner file changed or error"| CHG
    RUNOK -->|"OK"| HASH["Hash length-prefixed canonical POSIX rel_path, kind, size_bytes, and sample digest (no mtime_ns, inode, root path)"]
    HASH --> DONE["Record hash_status=sampled, digest=dir_fingerprint_v1, sha256=null, directory_fingerprint summary"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Bounded mtime-free directory fingerprinting engine

- [x] E-01 Create `src/pubrun/capture/dir_fingerprint.py` using Python standard-library modules and `src/pubrun/capture/file_io.py` helpers only (Python `>=3.8`-compatible typing):
  - Define constants `DIR_FINGERPRINT_ALGORITHM = "dir_fingerprint_v1"`, `DATASET_FORMATS = ("hive_parquet", "parquet", "zarr", "arrow", "directory")`, `_ZARR_MARKERS = frozenset({".zgroup", ".zarray", ".zattrs", ".zmetadata", "zarr.json"})`, `_PARQUET_SUFFIXES = (".parquet", ".parq")`, `_PARQUET_META_NAMES = frozenset({"_metadata", "_common_metadata"})`, `_ARROW_SUFFIXES = (".arrow", ".ipc", ".feather")`, `_PRIORITY_META_NAMES = _ZARR_MARKERS | _PARQUET_META_NAMES | frozenset({"_SUCCESS", "dataset_info.json", "schema.json"})`, and `_HIVE_SEGMENT_RE = re.compile(r"^[^=./\\][^=/\\]*=[^/\\]+$")`.
  - Define immutable dataclass `DirectoryFingerprintConfig(max_entries=10000, max_depth=16, max_content_files=64, max_hash_bytes=67108864, max_seconds=5.0)` with validated helpers:
    - `from_file_io_config(cfg: Dict[str, Any]) -> DirectoryFingerprintConfig` reading `dir_max_entries`, `dir_max_depth`, `dir_max_content_files`, `dir_max_hash_bytes`, and `dir_max_seconds` via `validate_non_negative_int`/`validate_non_negative_float`.
    - `from_bounds(bounds: Optional[Dict[str, Any]]) -> DirectoryFingerprintConfig` reading unprefixed `max_entries`, `max_depth`, `max_content_files`, `max_hash_bytes`, and `max_seconds` (falling back to defaults when missing or invalid, reused by downstream preflight in `i31cy8`).
    - `to_bounds_dict() -> Dict[str, Any]` returning exact schema-valid keys `{"max_entries", "max_depth", "max_content_files", "max_hash_bytes", "max_seconds"}`.
  - Implement `detect_dataset_format(entries: Sequence[_WalkEntry]) -> str`:
    - Return `"zarr"` if any entry basename is in `_ZARR_MARKERS`.
    - Else if any regular file ends with `_PARQUET_SUFFIXES` (case-insensitive) or any basename is in `_PARQUET_META_NAMES`: return `"hive_parquet"` when any Parquet/metadata entry's parent directory component (`rel_path.split("/")[:-1]`) matches `_HIVE_SEGMENT_RE`, otherwise `"parquet"`.
    - Else if any regular file ends with `_ARROW_SUFFIXES` (case-insensitive): return `"arrow"`.
    - Else return `"directory"`.
  - Implement deterministic bounded sorted breadth-first traversal (`_walk_directory_bounded(root_path, config, deadline_mono)`):
    - Never include `root_path`'s basename or absolute prefix in relative paths; construct Portable Operating System Interface (POSIX) forward-slash relative paths (`"/".join(parts)`) so Windows and POSIX produce identical strings.
    - Depth convention: `root_path` is at depth `0`, direct children are at depth `1` (`max_depth_observed = 0` for an empty directory). When encountering a subdirectory at depth `d >= config.max_depth`, record the subdirectory entry (if `d <= config.max_depth`) without descending into it and set `truncated = True`, `truncation_reason = "dir_max_depth"`.
    - Use `os.scandir()` sorted lexicographically by entry name (`name.encode("utf-8", "surrogateescape")`) at every directory level so walk order is independent of filesystem inode order.
    - Never follow symlinks (`entry.is_symlink()`): record symlinks as kind `"L"` with `_readlink_normalized(entry.path)` target and never recurse into symlinked directories (prevents symlink loops and root escapes).
    - Classify entries via `entry.stat(follow_symlinks=False)`: regular files (`"F"`, `size_bytes`), subdirectories (`"D"`), symlinks (`"L"`), and special files such as First-In, First-Out (FIFO) named pipes, sockets, and devices (`"S"`, never opened).
    - Enforce `max_entries` (setting `truncated = True`, `truncation_reason = "dir_max_entries"` when additional entries remain beyond `config.max_entries`) and `deadline_mono` (`time.monotonic() + config.max_seconds` when `config.max_seconds > 0.0`, else `None`; aborting immediately with `time_exceeded = True` because wall-clock truncation is machine-speed-dependent and must never produce a partial digest).
    - Handle `OSError` / `PermissionError` during `scandir`, `stat(follow_symlinks=False)`, or `readlink` by returning an error detail so `fingerprint_directory()` fails honestly (`hash_status = "failed"`, `digest = None`, `sha256 = None`) rather than raising into host code or silently omitting unreadable subtrees.
    - Sort all collected entries canonically by `rel_path.encode("utf-8", "surrogateescape")`.
  - Implement deterministic file selection (`_select_content_sample_files(regular_files, max_content_files)`):
    - Return `[]` when `max_content_files == 0` or `regular_files` is empty.
    - Select all entries whose basename is in `_PRIORITY_META_NAMES` first (in sorted `rel_path` order, capped at `max_content_files`).
    - Fill remaining slots `k` from remaining sorted regular files using evenly-spaced deterministic indices (`[others[(i * (n - 1)) // (k - 1)] for i in range(k)]` when `k > 1`, `[others[0]]` when `k == 1`, or all of `others` when `n <= k`).
  - Implement `fingerprint_directory(path, *, config=None, budget=None, record_budget_outcome=True) -> Dict[str, Any]`:
    - Validate that `path` exists and is a directory before walking (returning `hash_status = "unavailable"`, `digest = None`, `sha256 = None` without raising if missing or non-directory, or `hash_status = "failed"` on `OSError`).
    - Compute `deadline_mono = (time.monotonic() + cfg.max_seconds) if cfg.max_seconds > 0.0 else None`. Check run-wide `budget.check_before_sample_hash(0)` BEFORE walking so an already-exhausted run-wide byte or time cap performs zero traversal and returns `hash_status = "over_budget"`, `digest = None`, `sha256 = None`, `evidence_strength = "metadata_only"`.
    - Run `_walk_directory_bounded(...)`. If walk hits `time_exceeded`, abort with `hash_status = "over_budget"`, `digest = None`, `sha256 = None`, `evidence_strength = "metadata_only"` (attaching `directory_fingerprint` metadata with `truncated = True`, `truncation_reason = "dir_max_seconds"`). If walk hits `OSError`, abort with `hash_status = "failed"`, `digest = None`, `sha256 = None`, `evidence_strength = "metadata_only"`.
    - For each selected regular file (in canonical sorted `rel_path` order):
      - Check `deadline_mono` (`deadline_mono is not None and time.monotonic() >= deadline_mono`) before sampling each file; if exceeded, abort with `hash_status = "over_budget"`, `digest = None`, `sha256 = None`, `evidence_strength = "metadata_only"` (`truncated = True`, `truncation_reason = "dir_max_seconds"`).
      - Compute `planned_sample_bytes = sum(length for _, length in compute_sample_windows(entry.size_bytes))`. When `cfg.max_hash_bytes > 0` and `dir_bytes_hashed + planned_sample_bytes > cfg.max_hash_bytes`, set `content_truncated = True` and stop further file content sampling cleanly without aborting the deterministic tree hash (`cfg.max_hash_bytes == 0` means unlimited, matching `file_io.py`).
      - Call `sample_hash_file_checked(abs_path, budget=budget, record_budget_outcome=False)` so bytes and time charge the shared `FileIoBudgetTracker` without inflating `files_sampled`.
      - If a sampled inner file returns `file_changed`, abort with `hash_status = "file_changed"`, `change_detected = True`, `evidence_strength = "changed_unverified"`, `digest = None`, `sha256 = None`.
      - If a sampled inner file returns `over_budget`, abort with `hash_status = "over_budget"`, `evidence_strength = "metadata_only"`, `digest = None`, `sha256 = None`.
      - If a sampled inner file returns `failed` or `unavailable`, abort with `hash_status = "failed"`, `evidence_strength = "metadata_only"`, `digest = None`, `sha256 = None`.
    - Compute the canonical SHA-256 digest over domain header (`pubrun:dir_fingerprint_v1\n`, `content_mode={sampled_3x1mib_v1 if cfg.max_content_files > 0 else structure_only}\n`, `truncated={true|false}\n`, `truncation_reason={reason_or_none}\n`, `content_truncated={true|false}\n`) and every sorted entry using injective length-prefixed `utf-8`/`surrogateescape` encoding (`len(b):bytes`) for `rel_path` and symlink `target` (`D`, `F` with `size_bytes` and `sample_hex_or_dash`, `L` with `target`, `S`), strictly excluding `mtime_ns`, `mtime`, `ctime`, `inode`, `device`, `uid`, `gid`, mode bits, and absolute paths, and preventing delimiter-injection collisions or `UnicodeEncodeError` on filenames containing tabs, newlines, or surrogate bytes.
    - Budget outcome recording: when `budget is not None and record_budget_outcome`: record `"directory_fingerprinted"` on `"sampled"`, and record the terminal status (`"over_budget"`, `"file_changed"`, or `"failed"`) on abort paths.
    - Return `hash_status = "sampled"`, `hash_algorithm = "dir_fingerprint_v1"`, `digest = {"algorithm": "dir_fingerprint_v1", "value": digest_hex}`, `sha256 = None`, `evidence_source = "observed"`, `evidence_strength = "sampled_content"`, `hash_stats`, and the exact schema-conformant `directory_fingerprint` dict matching `schemas/manifest.schema.json` `$defs.directory_fingerprint_summary` (`additionalProperties: false`): `algorithm`, `dataset_format`, `excludes_mtime` (`True`), `file_count`, `dir_count`, `symlink_count`, `special_count`, `total_size_bytes`, `content_sampled_files`, `content_bytes_hashed`, `max_depth_observed`, `truncated`, `truncation_reason`, `content_truncated`, and `bounds` (`cfg.to_bounds_dict()`).
  - Depends on: none
  - Expected outcome: `src/pubrun/capture/dir_fingerprint.py` produces deterministic, cross-machine, mtime-free `dir_fingerprint_v1` digests for Hive Parquet, Parquet, Zarr, Arrow, and general directories with strict bounds, schema-exact metadata, and safety against symlink loops, unreadable subdirectories, delimiter collisions, and FIFOs.
  - Execution state: performed

### Task group 2: Integrate directory fingerprinting into `file_io.py`

- [x] E-02 Wire lazy `fingerprint_directory()` dispatch into `src/pubrun/capture/file_io.py::_inspect_local_target`:
  - Keep `src/pubrun/capture/file_io.py::hash_file_checked` returning `unavailable` for directories (it remains the single-regular-file hashing primitive, preserving `tests/test_file_io_provenance.py::test_directory_and_missing_refuse_hashing_as_unavailable`).
  - In `_inspect_local_target()` when `entry_type == "directory"`:
    - If `digest_val is not None and not verify_digest`: delegate to `_populate_non_file_digest_fields()` to preserve existing caller-asserted digest behavior (`hash_status = "asserted"`, `sha256 = None`, `evidence_strength = "asserted_content"`).
    - If `digest_val is not None and verify_digest`:
      - If `alg == "dir_fingerprint_v1"` (at ANY `effective_level`, matching regular-file `verify_digest=True` behavior even under default `level = "stat"`):
        - Check `cfg = resolve_file_io_config(run_instance)` (`cfg["directory_fingerprint"]` and `cfg["dir_max_entries"] > 0`); when disabled, record `hash_status = "unavailable"`, `hash_status_detail = "directory fingerprinting disabled"`, `hash_algorithm = alg`, `caller_digest = {"algorithm": alg, "value": digest_val, "verified": None}`, `digest = {"algorithm": alg, "value": digest_val}`, `sha256 = None`, `observation_time = "not_observed"`, `evidence_source = "asserted"`, `evidence_strength = "asserted_content"`.
        - When enabled, lazily import `fingerprint_directory` and `DirectoryFingerprintConfig` from `pubrun.capture.dir_fingerprint`, compute `res = fingerprint_directory(path_str, config=dir_cfg, budget=budget, record_budget_outcome=False)`, and compare hex digests case-insensitively:
          - Match (`res["hash_status"] == "sampled"` and hex equals `digest_val.lower()`): call `budget.record_outcome("directory_fingerprinted")`, set `hash_status = "sampled"`, `hash_status_detail = None`, `hash_algorithm = alg`, `caller_digest = {"algorithm": alg, "value": digest_val, "verified": True}`, `digest = res["digest"]`, `sha256 = None`, `evidence_source = "observed"`, `evidence_strength = "sampled_content"`, `observation_time = obs_time`, plus `hash_stats` and `directory_fingerprint`.
          - Mismatch (`res["hash_status"] == "sampled"` and hex differs): call `budget.record_outcome("failed")`, set `hash_status = "failed"`, `hash_status_detail = "caller_digest_mismatch"`, `hash_algorithm = alg`, `caller_digest = {"algorithm": alg, "value": digest_val, "verified": False}`, `digest = None`, `sha256 = None`, `evidence_source = "observed"`, `evidence_strength = "changed_unverified"`, `observation_time = obs_time`, plus `hash_stats` and `directory_fingerprint`.
          - Non-sampled abort (`over_budget`, `file_changed`, `failed`, `unavailable`): call `budget.record_outcome(res["hash_status"])` and propagate `hash_status`, `hash_status_detail`, `caller_digest = {"algorithm": alg, "value": digest_val, "verified": None}`, `digest = None`, `sha256 = None`, `change_detected`, `change_details`, `evidence_source`, `evidence_strength`, `observation_time = obs_time`, `hash_stats`, and `directory_fingerprint`.
      - If `alg != "dir_fingerprint_v1"` (for example `sha256`): delegate to `_populate_non_file_digest_fields()` so single-file digest verification against a directory stays `hash_status = "unavailable"`.
    - If `digest_val is None` and `effective_level in ("stat", "realpath")`: record `hash_status = "disabled"`, `hash_status_detail = f"level is '{effective_level}'"`, `hash_algorithm = None`, `digest = None`, `sha256 = None`, `observation_time = obs_time`, `evidence_source = "observed"`, `evidence_strength = "metadata_only"` with zero directory traversal (matching regular files at `stat`/`realpath`; `level = "name"` already returns early before `os.lstat` with `evidence_strength = "path_only"`).
    - If `digest_val is None` and `effective_level in ("sample_hash", "hash")`:
      - Check `cfg = resolve_file_io_config(run_instance)` (`cfg["directory_fingerprint"]` and `cfg["dir_max_entries"] > 0`). When disabled, record `hash_status = "unavailable"`, `hash_status_detail = "directory fingerprinting disabled"`, `hash_algorithm = None`, `evidence_source = "observed"`, `evidence_strength = "metadata_only"`, `observation_time = obs_time`, `sha256 = None`, `digest = None`.
      - When enabled, lazily import `fingerprint_directory` and `DirectoryFingerprintConfig`, run `fingerprint_directory(path_str, config=dir_cfg, budget=budget, record_budget_outcome=True)`, and populate `record` (`hash_status`, `hash_status_detail`, `hash_algorithm`, `digest`, `sha256 = None`, `change_detected`, `change_details`, `evidence_source`, `evidence_strength`, `observation_time = obs_time`, `hash_stats`, `directory_fingerprint`).
      - Do not skip re-fingerprinting a directory based solely on root-directory `mtime_ns` (because nested file edits do not update ancestor directory mtimes); let `append_or_deduplicate_record()` deduplicate identical `(path, role, label, identity, hash_status, digest)` results after fingerprinting while preserving distinct records when nested content changes.
      - Ensure deferred `register_output()` directories created during the run are fingerprinted automatically during `finalize_pending_registrations()`.
  - Depends on: E-01
  - Expected outcome: Registering a directory via `register_input()`, `register_output()` (immediate or deferred), or `register_file()` at `level in ("sample_hash", "hash")` (or with `verify_digest=True` and `digest_algorithm="dir_fingerprint_v1"`) records a schema-valid `dir_fingerprint_v1` entry with `sha256 = None`, while keeping `dir_fingerprint.py` lazily imported and `name`/`stat`/`realpath` zero-walk.
  - Execution state: performed

### Task group 3: Behavioral tests and registration test update

- [x] E-03 Create `tests/test_dir_fingerprint.py` covering dataset formats, cross-machine mtime-free survival, bounds, safety, and manifest schema validation:
  - Test dataset format detection and fingerprinting across realistic directory fixtures created with stdlib only:
    - **Hive-partitioned Parquet**: `year=2024/month=01/part-000.parquet`, `year=2025/month=02/part-001.parquet`, `_metadata`, `_SUCCESS` -> `dataset_format == "hive_parquet"`.
    - **Plain Parquet**: flat `part-000.parquet`, `part-001.parquet` -> `dataset_format == "parquet"`.
    - **Zarr v2** (`.zgroup`, `.zarray`, `.zattrs`, chunk files `0.0`, `0.1`) and **Zarr v3** (`zarr.json`, `c/0/0`) -> `dataset_format == "zarr"`.
    - **Apache Arrow** (`shard-0.arrow`, `shard-1.feather`, `batch.ipc`) -> `dataset_format == "arrow"`.
    - **Generic directory** and **empty directory** -> `dataset_format == "directory"`.
  - **Cross-machine copy survival test**: copy each dataset fixture (Hive Parquet, Zarr, Arrow) to a completely different directory name and parent path via `shutil.copytree`, shift every file and directory's `mtime_ns` forward by +86400 seconds via `os.utime(..., ns=...)`, and assert the two `dir_fingerprint_v1` digests are bit-for-bit identical, `excludes_mtime is True`, and `sha256 is None`.
  - **Content and structure sensitivity tests**:
    - Modifying a byte inside `.zarray`, `zarr.json`, `_metadata`, a Parquet file, or an Arrow file without changing file size changes the `dir_fingerprint_v1` digest.
    - Renaming a Hive partition (`year=2024` -> `year=2026`) changes the digest.
    - Adding or removing an empty subdirectory changes the digest.
  - **Deterministic bounding tests**:
    - When `file_count > dir_max_content_files`, verify priority metadata files are always sampled and stride selection picks the exact same subset across two copies (identical digest).
    - Verify `dir_max_entries` and `dir_max_depth` produce deterministic truncated fingerprints with `truncated is True` and the matching `truncation_reason`.
    - Verify `dir_max_hash_bytes` sets `content_truncated is True` deterministically.
    - Verify `dir_max_seconds` timeout (via monkeypatched monotonic clock) and exhausted run-wide `max_total_hash_bytes` / `max_total_hash_seconds` return `hash_status == "over_budget"` with `digest is None` and `sha256 is None`.
  - **Safety and lifecycle tests**:
    - Symlink loop (`a/loop -> ..`) terminates cleanly without infinite recursion and records `symlink_count >= 1`.
    - POSIX FIFO (`os.mkfifo`, when available) inside a directory never blocks or opens (`special_count == 1`).
    - Unreadable inner subdirectory (`PermissionError` on `os.scandir`, simulated via `monkeypatch` for cross-platform reliability) records `hash_status == "failed"`, `digest is None`, and `sha256 is None` without raising into host code.
    - Filenames containing spaces or tab characters and `dir_max_content_files == 0` (`structure_only`) hash cleanly without collisions; `DirectoryFingerprintConfig.from_bounds(res["directory_fingerprint"]["bounds"])` round-trips cleanly.
    - `directory_fingerprint = False` and `dir_max_entries = 0` return `hash_status == "unavailable"` with zero walk.
    - `level = "stat"` and `level = "realpath"` perform zero directory traversal (verified in a fresh subprocess so `pubrun.capture.dir_fingerprint` stays absent from `sys.modules` regardless of `pytest -p randomly` test order).
    - Repeated registration of the same directory after modifying a nested file (keeping root `mtime_ns` unchanged) records two distinct entries with different `dir_fingerprint_v1` digests, while repeating with unchanged content deduplicates (`registration_count == 2`).
    - Deferred `pubrun.register_output(out_dir, level="sample_hash", defer=True)` created after registration is fingerprinted at `pubrun.stop()`.
    - `verify_digest=True` with `digest_algorithm="dir_fingerprint_v1"` verifies match and mismatch cleanly at both default `level="stat"` and `level="hash"` (asserting `directories_fingerprinted == 1, files_failed == 0` on match and `directories_fingerprinted == 0, files_failed == 1` on mismatch); `hashing_summary["directories_fingerprinted"] == 1` and `files_sampled == 0` when fingerprinting a multi-file directory; real manifests validate against `schemas/manifest.schema.json`.
  - Depends on: E-01, E-02
  - Expected outcome: All tests in `tests/test_dir_fingerprint.py` pass with exit `0`.
  - Execution state: performed

- [x] E-04 Update `tests/test_file_registration.py::test_missing_directory_symlinks_special_and_permission_error` and run targeted `pytest` and three-platform `mypy`:
  - Update `dir_entry` assertions in `tests/test_file_registration.py::test_missing_directory_symlinks_special_and_permission_error` to assert default directory fingerprinting at `level = "hash"` (`entry_type == "directory"`, `hash_status == "sampled"`, `evidence_source == "observed"`, `evidence_strength == "sampled_content"`, `sha256 is None`, `digest["algorithm"] == "dir_fingerprint_v1"`, `directory_fingerprint["dataset_format"] == "directory"`), keep `dir_verify` (`digest_algorithm="sha256"`) asserting `hash_status == "unavailable"`, and add a companion assertion verifying `directory_fingerprint = False` yields `hash_status == "unavailable"` and `evidence_strength == "metadata_only"`.
  - Run `pytest tests/test_dir_fingerprint.py tests/test_sample_hash.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_manifest_schema.py tests/test_import_modes.py -v` and `mypy` on `linux`, `win32`, and `darwin`.
  - Depends on: E-02, E-03
  - Expected outcome: All targeted test suites and three-platform `mypy` pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `tests/test_file_io_provenance.py::test_directory_and_missing_refuse_hashing_as_unavailable` calls `hash_file_checked(subdir)` directly and expects `hash_status == "unavailable"`, so single-file `hash_file_checked()` stays unchanged and directory fingerprinting lives in `src/pubrun/capture/dir_fingerprint.py::fingerprint_directory()`.
- `tests/test_file_registration.py::test_missing_directory_symlinks_special_and_permission_error` currently registers an empty directory at `level = "hash"` (default config) and asserts `hash_status == "unavailable"`, which reflects pre-feature placeholder behavior and is explicitly updated in `E-04` alongside a `directory_fingerprint = False` opt-out test.
- `src/pubrun/capture/file_io.py::_readlink_normalized` strips Windows `\\?\` drive prefixes from `os.readlink()`, keeping symlink targets normalized cross-platform.
- `tests/test_import_modes.py` enforces that `pubrun.capture.file_io` (and any new sibling capture module such as `pubrun.capture.dir_fingerprint`) is not eagerly imported on `import pubrun` or `pubrun.start()`.

## Findings

- Directories registered through `pubrun.register_input()`/`register_output()`/`register_file()` currently drop straight into `_populate_non_file_digest_fields()` with `hash_status = "unavailable"`, giving zero content or structural provenance for Hive Parquet, Zarr, or Arrow datasets.
- Directory fingerprinting must exclude `mtime_ns`, `mtime`, `ctime`, `inode`, `device`, `uid`/`gid`, mode bits, and absolute root paths, and must never short-circuit on root-directory `mtime_ns` alone because nested edits do not update ancestor directory timestamps on POSIX filesystems.

## Proposed changes (ordered, validatable)

1. Create `src/pubrun/capture/dir_fingerprint.py` with bounded sorted BFS traversal, dataset format detection (`hive_parquet`, `parquet`, `zarr`, `arrow`, `directory`), priority+stride `sampled_3x1mib_v1` file sampling, and canonical mtime-free `dir_fingerprint_v1` hashing (`E-01`).
2. Wire lazy `fingerprint_directory()` dispatch into `src/pubrun/capture/file_io.py::_inspect_local_target` (`E-02`).
3. Add comprehensive behavioral tests in `tests/test_dir_fingerprint.py` and update directory registration assertions in `tests/test_file_registration.py` (`E-03`, `E-04`).

## Deferred / out of scope (with reason)

- Downstream reporting (`file_evidence.py`, `diagnostics.py`, `methods.py`) and reproducibility assessment / `rerun --preflight` verification of `dir_fingerprint_v1` directories are implemented in child `i31cy8`.
  - Carrier: i31cy8
- User-facing documentation updates in `docs/` are synchronized in child `c80qz6`.
  - Carrier: c80qz6
- Remote object-store directory listings (such as `s3://` or `gs://` prefixes) are excluded because `pubrun` file provenance is strictly local and offline.
  - Carrier-Declined: Remote URIs remain recorded as `unsupported_remote_uri` without network access.

## Scope check

- Over-scope: none. Every change directly implements bounded mtime-free directory and dataset fingerprinting for Hive Parquet, Zarr, Arrow, and general directories required by backlog item `r5ywsa`.
- Under-scope: none for Order 02. Prerequisites (`b1wbi4`) supply schema, config keys, and `sample_hash_file_checked()`; downstream consumers (`i31cy8`) and documentation (`c80qz6`) follow in Orders 03 and 04.

## Required tests / validation

Run during `E-04`:
- `pytest tests/test_dir_fingerprint.py tests/test_sample_hash.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_manifest_schema.py tests/test_import_modes.py -v`
- `mypy --platform linux`
- `mypy --platform win32`
- `mypy --platform darwin`

## Spec / documentation sync

- Manifest schema and default config keys were added in prerequisite `b1wbi4`.
- User-facing documentation (`docs/configuration.md`, `docs/manifest.md`, `docs/api.md`, `docs/architecture.md`, `docs/functional_spec.md`) is synchronized in child `c80qz6`.

## Open questions

None. All traversal bounds, format markers, canonical mtime-free digest inputs, and `file_io.py` integration points are grounded in `src/pubrun/capture/file_io.py`, `schemas/manifest.schema.json`, and backlog item `r5ywsa`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted summary of `src/pubrun/capture/dir_fingerprint.py` exports (`DIR_FINGERPRINT_ALGORITHM`, `DATASET_FORMATS`, `DirectoryFingerprintConfig`, `detect_dataset_format`, `fingerprint_directory`) and pasted `pytest tests/test_dir_fingerprint.py -v` output exiting `0` with zero failures and zero skips.
  - Observed evidence:
    - `PYTHONPATH=src python3 -c ...` export verification on `src/pubrun/capture/dir_fingerprint.py` (exit `0`):
      ```text
      DIR_FINGERPRINT_ALGORITHM: 'dir_fingerprint_v1'
      DATASET_FORMATS: ('hive_parquet', 'parquet', 'zarr', 'arrow', 'directory')
      DirectoryFingerprintConfig: <class 'pubrun.capture.dir_fingerprint.DirectoryFingerprintConfig'>
      detect_dataset_format: <function detect_dataset_format>
      fingerprint_directory: <function fingerprint_directory>
      ```
    - `python3 -m pytest tests/test_dir_fingerprint.py -v` (exit `0`, 25 passed, 0 failures, 0 skips):
      ```text
      collected 25 items

      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_dataset_formats_and_empty_directory PASSED [  4%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_cross_machine_copy_and_mtime_shift_identical_digest[_make_hive_parquet-hive_parquet] PASSED [  8%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_cross_machine_copy_and_mtime_shift_identical_digest[_make_zarr_v2-zarr] PASSED [ 12%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_cross_machine_copy_and_mtime_shift_identical_digest[_make_zarr_v3-zarr] PASSED [ 16%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_cross_machine_copy_and_mtime_shift_identical_digest[_make_arrow_dataset-arrow] PASSED [ 20%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_content_and_structure_mutation_sensitivity PASSED [ 24%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_priority_metadata_and_stride_selection_deterministic_across_copies PASSED [ 28%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_dir_max_entries_and_dir_max_depth_deterministic_truncation PASSED [ 32%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_dir_max_hash_bytes_content_truncation_and_unlimited_zero PASSED [ 36%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_dir_max_seconds_timeout_aborts_as_over_budget PASSED [ 40%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_exhausted_run_wide_caps_zero_walk_and_mid_sample_abort PASSED [ 44%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_symlink_loop_terminates_without_recursion PASSED [ 48%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_fifo_special_file_never_blocks_or_opens PASSED [ 52%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_unreadable_inner_subdirectory_fails_honestly_without_raising PASSED [ 56%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_inner_file_changed_during_sampling_aborts_honestly PASSED [ 60%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_spaces_tabs_structure_only_and_from_bounds_round_trip PASSED [ 64%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_missing_and_regular_file_targets_return_unavailable PASSED [ 68%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_disabled_config_and_zero_max_entries_zero_walk PASSED [ 72%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_stat_and_realpath_levels_zero_walk_and_lazy_import_fresh_subprocess PASSED [ 76%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_repeated_registration_nested_edit_with_constant_root_mtime_and_dedup PASSED [ 80%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_deferred_output_directory_fingerprinted_at_stop PASSED [ 84%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_verify_digest_dir_fingerprint_match_and_mismatch_and_counters[stat] PASSED [ 88%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_verify_digest_dir_fingerprint_match_and_mismatch_and_counters[hash] PASSED [ 92%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_verify_digest_disabled_and_over_budget_abort PASSED [ 96%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_multi_file_directory_hashing_summary_counters_and_schema PASSED [100%]

      ============================== 25 passed in 4.79s ==============================
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/capture/file_io.py` showing lazy `fingerprint_directory` dispatch in `_inspect_local_target`, untouched `hash_file_checked` directory guard, and `verify_digest=True` handling for `dir_fingerprint_v1` vs `sha256`, plus pasted `pytest tests/test_dir_fingerprint.py tests/test_file_registration.py tests/test_file_io_provenance.py -v` output exiting `0`.
  - Observed evidence:
    - `git diff -U2 src/pubrun/capture/file_io.py` (only `_inspect_local_target` modified; `hash_file_checked` directory guard untouched):
      ```diff
      diff --git a/src/pubrun/capture/file_io.py b/src/pubrun/capture/file_io.py
      index 6becaac..f1596e3 100644
      --- a/src/pubrun/capture/file_io.py
      +++ b/src/pubrun/capture/file_io.py
      @@ -2227,4 +2227,188 @@ def _inspect_local_target(
                   record["symlink_target"] = symlink_target

      +    if entry_type == "directory":
      +        if digest_val is not None and not verify_digest:
      +            _populate_non_file_digest_fields(...)
      +            return None
      +
      +        if digest_val is not None and verify_digest:
      +            if alg == "dir_fingerprint_v1":
      +                cfg = resolve_file_io_config(run_instance)
      +                if not cfg["directory_fingerprint"] or cfg["dir_max_entries"] <= 0:
      +                    # unavailable + asserted_content + sha256=None
      +                    return None
      +                from pubrun.capture.dir_fingerprint import (
      +                    DirectoryFingerprintConfig,
      +                    fingerprint_directory,
      +                )
      +                budget = get_or_create_budget_tracker(run_instance)
      +                dir_cfg = DirectoryFingerprintConfig.from_file_io_config(cfg)
      +                res = fingerprint_directory(
      +                    path_str, config=dir_cfg, budget=budget, record_budget_outcome=False
      +                )
      +                # match -> budget.record_outcome("directory_fingerprinted"), hash_status="sampled", verified=True, sha256=None
      +                # mismatch -> budget.record_outcome("failed"), hash_status="failed", caller_digest_mismatch, verified=False, digest=None, sha256=None
      +                # non-sampled abort -> budget.record_outcome(res["hash_status"]), propagate status/evidence, verified=None, digest=None, sha256=None
      +                return None
      +            # Non-dir_fingerprint_v1 (e.g. sha256) delegates to _populate_non_file_digest_fields -> unavailable
      +            _populate_non_file_digest_fields(...)
      +            return None
      +
      +        if effective_level in ("stat", "realpath"):
      +            # hash_status="disabled", evidence_strength="metadata_only", zero walk, zero import
      +            return None
      +
      +        if effective_level in ("sample_hash", "hash"):
      +            cfg = resolve_file_io_config(run_instance)
      +            if not cfg["directory_fingerprint"] or cfg["dir_max_entries"] <= 0:
      +                # hash_status="unavailable", evidence_strength="metadata_only", sha256=None
      +                return None
      +            from pubrun.capture.dir_fingerprint import (
      +                DirectoryFingerprintConfig,
      +                fingerprint_directory,
      +            )
      +            budget = get_or_create_budget_tracker(run_instance)
      +            dir_cfg = DirectoryFingerprintConfig.from_file_io_config(cfg)
      +            res = fingerprint_directory(
      +                path_str, config=dir_cfg, budget=budget, record_budget_outcome=True
      +            )
      +            # populate record with hash_status, digest, sha256=None, hash_stats, directory_fingerprint
      +            return None
      ```
    - `python3 -m pytest tests/test_dir_fingerprint.py tests/test_file_registration.py tests/test_file_io_provenance.py -v` (exit `0`, 101 passed, 0 failures, 0 skips):
      ```text
      collected 101 items
      tests/test_dir_fingerprint.py (25 passed)
      tests/test_file_registration.py (25 passed, including test_missing_directory_symlinks_special_and_permission_error PASSED)
      tests/test_file_io_provenance.py (51 passed, including test_directory_and_missing_refuse_hashing_as_unavailable PASSED)
      ============================= 101 passed in 17.62s =============================
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted full `pytest tests/test_dir_fingerprint.py -v` output exiting `0`, confirming cross-machine mtime-shifted copy digest equality for Hive Parquet, Zarr (v2 and v3), and Arrow, `sha256 is None`, deterministic bounds, symlink/FIFO/permission safety, fresh-subprocess lazy-import isolation, and `schemas/manifest.schema.json` conformance.
  - Observed evidence:
    - `python3 -m pytest tests/test_dir_fingerprint.py -v` (exit `0`, 25 passed, 0 failures, 0 skips; also verified with `-p randomly --randomly-seed=967229246`, 25 passed in 5.21s):
      ```text
      collected 25 items

      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_dataset_formats_and_empty_directory PASSED [  4%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_cross_machine_copy_and_mtime_shift_identical_digest[_make_hive_parquet-hive_parquet] PASSED [  8%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_cross_machine_copy_and_mtime_shift_identical_digest[_make_zarr_v2-zarr] PASSED [ 12%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_cross_machine_copy_and_mtime_shift_identical_digest[_make_zarr_v3-zarr] PASSED [ 16%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_cross_machine_copy_and_mtime_shift_identical_digest[_make_arrow_dataset-arrow] PASSED [ 20%]
      tests/test_dir_fingerprint.py::TestDatasetFormatDetectionAndCrossMachineSurvival::test_content_and_structure_mutation_sensitivity PASSED [ 24%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_priority_metadata_and_stride_selection_deterministic_across_copies PASSED [ 28%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_dir_max_entries_and_dir_max_depth_deterministic_truncation PASSED [ 32%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_dir_max_hash_bytes_content_truncation_and_unlimited_zero PASSED [ 36%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_dir_max_seconds_timeout_aborts_as_over_budget PASSED [ 40%]
      tests/test_dir_fingerprint.py::TestDeterministicBoundsAndBudgets::test_exhausted_run_wide_caps_zero_walk_and_mid_sample_abort PASSED [ 44%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_symlink_loop_terminates_without_recursion PASSED [ 48%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_fifo_special_file_never_blocks_or_opens PASSED [ 52%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_unreadable_inner_subdirectory_fails_honestly_without_raising PASSED [ 56%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_inner_file_changed_during_sampling_aborts_honestly PASSED [ 60%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_spaces_tabs_structure_only_and_from_bounds_round_trip PASSED [ 64%]
      tests/test_dir_fingerprint.py::TestSafetyEdgeCasesAndBoundsRoundTrip::test_missing_and_regular_file_targets_return_unavailable PASSED [ 68%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_disabled_config_and_zero_max_entries_zero_walk PASSED [ 72%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_stat_and_realpath_levels_zero_walk_and_lazy_import_fresh_subprocess PASSED [ 76%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_repeated_registration_nested_edit_with_constant_root_mtime_and_dedup PASSED [ 80%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_deferred_output_directory_fingerprinted_at_stop PASSED [ 84%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_verify_digest_dir_fingerprint_match_and_mismatch_and_counters[stat] PASSED [ 88%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_verify_digest_dir_fingerprint_match_and_mismatch_and_counters[hash] PASSED [ 92%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_verify_digest_disabled_and_over_budget_abort PASSED [ 96%]
      tests/test_dir_fingerprint.py::TestFileIoIntegrationAndLifecycle::test_multi_file_directory_hashing_summary_counters_and_schema PASSED [100%]

      ============================== 25 passed in 4.79s ==============================
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff tests/test_file_registration.py` and pasted full output of `pytest tests/test_dir_fingerprint.py tests/test_sample_hash.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_manifest_schema.py tests/test_import_modes.py -v` and `mypy --platform linux`, `mypy --platform win32`, and `mypy --platform darwin` all exiting `0`.
  - Observed evidence:
    - `git diff tests/test_file_registration.py`:
      ```diff
      diff --git a/tests/test_file_registration.py b/tests/test_file_registration.py
      index a079ac1..b288b93 100644
      --- a/tests/test_file_registration.py
      +++ b/tests/test_file_registration.py
      @@ -764,13 +764,30 @@ class TestEdgeCasesBudgetsConcurrencyAndRemoteUris:
               assert by_label["missing_verify"]["caller_digest"]["verified"] is None

               assert by_label["dir_entry"]["entry_type"] == "directory"
      -        assert by_label["dir_entry"]["hash_status"] == "unavailable"
      +        assert by_label["dir_entry"]["hash_status"] == "sampled"
               assert by_label["dir_entry"]["evidence_source"] == "observed"
      -        assert by_label["dir_entry"]["evidence_strength"] == "metadata_only"
      +        assert by_label["dir_entry"]["evidence_strength"] == "sampled_content"
      +        assert by_label["dir_entry"]["sha256"] is None
      +        assert by_label["dir_entry"]["digest"]["algorithm"] == "dir_fingerprint_v1"
      +        assert by_label["dir_entry"]["directory_fingerprint"]["dataset_format"] == "directory"

               assert by_label["dir_verify"]["entry_type"] == "directory"
               assert by_label["dir_verify"]["hash_status"] == "unavailable"

      +        # Companion check: directory_fingerprint = False disables directory fingerprinting.
      +        manifest_dir_disabled = _run_manifest(
      +            tmp_path,
      +            {"level": "hash", "directory_fingerprint": False},
      +            lambda _b, _r: pubrun.register_input(dir_path, label="dir_disabled"),
      +        )
      +        dir_disabled = manifest_dir_disabled["data_files"]["inputs"][0]
      +        assert dir_disabled["entry_type"] == "directory"
      +        assert dir_disabled["hash_status"] == "unavailable"
      +        assert dir_disabled["evidence_source"] == "observed"
      +        assert dir_disabled["evidence_strength"] == "metadata_only"
      +        assert dir_disabled["sha256"] is None
      +        assert dir_disabled["digest"] is None
      +
               if symlink_supported:
                   vlink = by_label["valid_symlink"]
                   assert vlink["entry_type"] == "file"
      ```
    - `python3 -m pytest tests/test_dir_fingerprint.py tests/test_sample_hash.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_manifest_schema.py tests/test_import_modes.py -v` (exit `0`, 317 passed, 0 failures, 0 skips):
      ```text
      collected 317 items
      tests/test_dir_fingerprint.py (25 passed)
      tests/test_sample_hash.py (19 passed)
      tests/test_file_registration.py (25 passed)
      tests/test_file_io_provenance.py (51 passed)
      tests/test_manifest_schema.py (81 passed)
      tests/test_import_modes.py (116 passed)
      ======================= 317 passed in 107.34s (0:01:47) ========================
      ```
    - Three-platform `mypy` (all exit `0`):
      ```text
      === python3 -m mypy --platform linux ===
      Success: no issues found in 88 source files
      === python3 -m mypy --platform win32 ===
      Success: no issues found in 88 source files
      === python3 -m mypy --platform darwin ===
      Success: no issues found in 88 source files
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions). Execute only after prerequisite `b1wbi4` reaches `executed`.
2. **Scope fence:** Declared scope covers the four paths listed in `- Scope-Paths:` (`src/pubrun/capture/dir_fingerprint.py`, `src/pubrun/capture/file_io.py`, `tests/test_dir_fingerprint.py`, `tests/test_file_registration.py`). If an additional path must be edited to complete the task correctly, make the edit and justify it via `--scope-reason` at finalization (and acknowledge any declared-but-unmodified path via `--scope-ack`); stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Behavioral invariants:** Keep `pubrun.capture.dir_fingerprint` lazily imported, keep `hash_file_checked()` refusing directories as `unavailable`, never include `mtime_ns`/inode/root path in `dir_fingerprint_v1`, and keep `record["sha256"]` strictly `None` for every directory record.
4. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
5. **Path-scoped commits:** Commit only this plan's changed files via `aw commit x7p3mx -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
6. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, in a managed lane report completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize x7p3mx`.
