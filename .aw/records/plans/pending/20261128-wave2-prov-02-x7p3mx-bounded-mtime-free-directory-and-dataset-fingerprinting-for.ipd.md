# IPD: Bounded mtime-free directory and dataset fingerprinting for Hive Parquet, Zarr, and Arrow

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `r5ywsa` requires bounded directory and dataset fingerprinting for Hive-partitioned Parquet, Zarr, Apache Arrow, and general directories under `[capture.file_io]`, explicitly excluding `mtime_ns` (and other copy-volatile metadata) from the content digest so cross-machine matching survives file copies. Today, `src/pubrun/capture/file_io.py::_inspect_local_target` treats every directory target as `hash_status = "unavailable"` (`"cannot hash directory"`), providing no structural or content digest for directory-backed datasets registered with `pubrun.register_input()`, `pubrun.register_output()`, or `pubrun.register_file()`.
- Scope: Create the standard-library-only (stdlib-only) module `src/pubrun/capture/dir_fingerprint.py` implementing `dir_fingerprint_v1` (bounded sorted breadth-first search (BFS) walk, Hive Parquet / Parquet / Zarr / Arrow / directory format detection, deterministic priority-plus-stride `sampled_3x1mib_v1` file content sampling, and mtime-free/inode-free/root-path-free SHA-256 canonical tree hashing), wire it lazily into `src/pubrun/capture/file_io.py` for directory targets at `level in ("sample_hash", "hash")`, add behavioral tests in `tests/test_dir_fingerprint.py`, and update directory expectations in `tests/test_file_registration.py`. Does not modify downstream report/preflight consumers (`i31cy8`) or user docs (`c80qz6`).
- Scope-Paths: src/pubrun/capture/dir_fingerprint.py, src/pubrun/capture/file_io.py, tests/test_dir_fingerprint.py, tests/test_file_registration.py
- Item-Dependencies: executed:b1wbi4
- Status: to-review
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

- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-prov from backlog item r5ywsa
- 2026-11-28 draft (Antigravity): created.

## Goal

Implement bounded, deterministic, mtime-free directory and dataset fingerprinting (`dir_fingerprint_v1`) for Hive Parquet, Zarr, Apache Arrow, and general directories so dataset copies across machines and mount points produce identical content digests without unbounded traversal or reading non-regular files.

### Bounded mtime-free directory fingerprinting flow

```mermaid
flowchart TD
    ROOT["Directory target at level sample_hash or hash"] --> EN{"directory_fingerprint enabled and dir_max_entries > 0?"}
    EN -->|"No"| UNAVAIL["Record hash_status=unavailable, evidence_strength=metadata_only"]
    EN -->|"Yes"| WALK["Sorted BFS walk (bounded by dir_max_entries, dir_max_depth, dir_max_seconds)"]
    WALK --> TIME1{"Wall-clock cap exceeded?"}
    TIME1 -->|"Yes"| OVER["Record hash_status=over_budget, digest=null, sha256=null"]
    TIME1 -->|"No"| FMT["Detect dataset_format (zarr, hive_parquet, parquet, arrow, directory)"]
    FMT --> PICK["Select priority metadata files plus deterministic stride files (up to dir_max_content_files)"]
    PICK --> SAMPLE["Compute sampled_3x1mib_v1 per selected file within dir_max_hash_bytes and run caps"]
    SAMPLE --> RUNOK{"Run-wide cap or file change hit?"}
    RUNOK -->|"Over budget"| OVER
    RUNOK -->|"Changed or error"| CHG["Record hash_status=file_changed or failed, digest=null"]
    RUNOK -->|"OK"| HASH["Hash canonical POSIX rel_path, kind, size_bytes, and sample digest (no mtime_ns, inode, root path)"]
    HASH --> DONE["Record hash_status=sampled, digest=dir_fingerprint_v1, sha256=null, directory_fingerprint summary"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Bounded mtime-free directory fingerprinting engine

- [ ] E-01 Create `src/pubrun/capture/dir_fingerprint.py` using Python standard-library modules and `src/pubrun/capture/file_io.py` helpers only (Python `>=3.8`-compatible typing):
  - Define constants `DIR_FINGERPRINT_ALGORITHM = "dir_fingerprint_v1"`, `DATASET_FORMATS = ("hive_parquet", "parquet", "zarr", "arrow", "directory")`, `_ZARR_MARKERS = frozenset({".zgroup", ".zarray", ".zattrs", ".zmetadata", "zarr.json"})`, `_PARQUET_SUFFIXES = (".parquet", ".parq")`, `_PARQUET_META_NAMES = frozenset({"_metadata", "_common_metadata"})`, `_ARROW_SUFFIXES = (".arrow", ".ipc", ".feather")`, `_PRIORITY_META_NAMES = _ZARR_MARKERS | _PARQUET_META_NAMES | frozenset({"_SUCCESS", "dataset_info.json", "schema.json"})`, and `_HIVE_SEGMENT_RE = re.compile(r"^[^=./\\][^=/\\]*=[^/\\]+$")`.
  - Define immutable dataclass `DirectoryFingerprintConfig(max_entries=10000, max_depth=16, max_content_files=64, max_hash_bytes=67108864, max_seconds=5.0)` with helper `from_file_io_config(cfg: Dict[str, Any]) -> DirectoryFingerprintConfig`.
  - Implement `detect_dataset_format(entries: Sequence[_WalkEntry]) -> str`:
    - Return `"zarr"` if any entry basename is in `_ZARR_MARKERS`.
    - Else if any regular file ends with `_PARQUET_SUFFIXES` (case-insensitive) or any basename is in `_PARQUET_META_NAMES`: return `"hive_parquet"` when any entry's parent directory component matches `_HIVE_SEGMENT_RE`, otherwise `"parquet"`.
    - Else if any regular file ends with `_ARROW_SUFFIXES` (case-insensitive): return `"arrow"`.
    - Else return `"directory"`.
  - Implement deterministic bounded sorted breadth-first traversal (`_walk_directory_bounded(root_path, config, deadline_mono)`):
    - Never include `root_path`'s basename or absolute prefix in relative paths; construct Portable Operating System Interface (POSIX) forward-slash relative paths (`"/".join(parts)`) so Windows and POSIX produce identical strings.
    - Use `os.scandir()` sorted lexicographically by entry name (`name.encode("utf-8", "surrogateescape")`) at every directory level so walk order is independent of filesystem inode order.
    - Never follow symlinks (`entry.is_symlink()`): record symlinks as kind `"L"` with `_readlink_normalized(entry.path)` target and never recurse into symlinked directories (prevents symlink loops and root escapes).
    - Classify entries via `entry.stat(follow_symlinks=False)`: regular files (`"F"`, `size_bytes`), subdirectories (`"D"`), symlinks (`"L"`), and special files such as named pipes (FIFOs), sockets, and devices (`"S"`, never opened).
    - Enforce `max_entries` (setting `truncated = True`, `truncation_reason = "dir_max_entries"`), `max_depth` (setting `truncated = True`, `truncation_reason = "dir_max_depth"` when subdirectories exist beyond `max_depth`), and `max_seconds` (aborting immediately with `time_exceeded = True` because wall-clock truncation is machine-speed-dependent and must never produce a partial digest).
    - Sort all collected entries canonically by `rel_path.encode("utf-8", "surrogateescape")`.
  - Implement deterministic file selection (`_select_content_sample_files(regular_files, max_content_files)`):
    - Return `[]` when `max_content_files == 0` or `regular_files` is empty.
    - Select all entries whose basename is in `_PRIORITY_META_NAMES` first (in sorted `rel_path` order, capped at `max_content_files`).
    - Fill remaining slots `k` from remaining sorted regular files using evenly-spaced deterministic indices (`[others[(i * (n - 1)) // (k - 1)] for i in range(k)]` when `k > 1`, `[others[0]]` when `k == 1`, or all of `others` when `n <= k`).
  - Implement `fingerprint_directory(path, *, config=None, budget=None) -> Dict[str, Any]`:
    - Validate that `path` exists and is a directory before walking.
    - Check run-wide `budget` time/byte exhaustion before sampling; abort with `hash_status = "over_budget"`, `digest = None`, `sha256 = None`, `evidence_strength = "metadata_only"` whenever `dir_max_seconds` or run-wide `max_total_hash_bytes` / `max_total_hash_seconds` is exceeded (still attaching `directory_fingerprint` metadata with `truncated = True` and the truncation reason).
    - For each selected regular file (in canonical sorted `rel_path` order):
      - Enforce deterministic `config.max_hash_bytes` (`dir_bytes_hashed + planned_sample_bytes > config.max_hash_bytes` sets `content_truncated = True` and stops further file content sampling cleanly without aborting the deterministic tree hash).
      - Call `sample_hash_file_checked(abs_path, budget=budget, record_budget_outcome=False)` so bytes and time charge the shared `FileIoBudgetTracker` without inflating `files_sampled`.
      - If a sampled inner file returns `file_changed`, abort with `hash_status = "file_changed"`, `change_detected = True`, `evidence_strength = "changed_unverified"`, `digest = None`, `sha256 = None`.
      - If a sampled inner file returns `over_budget`, abort with `hash_status = "over_budget"`, `evidence_strength = "metadata_only"`, `digest = None`, `sha256 = None`.
      - If a sampled inner file returns `failed` or `unavailable`, abort with `hash_status = "failed"`, `evidence_strength = "metadata_only"`, `digest = None`, `sha256 = None`.
    - Compute the canonical SHA-256 digest over domain header (`pubrun:dir_fingerprint_v1\n`, `content_mode=...`, `truncated=...`, `truncation_reason=...`, `content_truncated=...`) and every sorted entry (`D\t{rel_path}\n`, `F\t{rel_path}\t{size_bytes}\t{sample_hex_or_dash}\n`, `L\t{rel_path}\t{target}\n`, `S\t{rel_path}\n`), strictly excluding `mtime_ns`, `mtime`, `ctime`, `inode`, `device`, `uid`, `gid`, mode bits, and absolute paths.
    - On success, call `budget.record_outcome("directory_fingerprinted")` when `budget is not None` and return `hash_status = "sampled"`, `hash_algorithm = "dir_fingerprint_v1"`, `digest = {"algorithm": "dir_fingerprint_v1", "value": digest_hex}`, `sha256 = None`, `evidence_source = "observed"`, `evidence_strength = "sampled_content"`, `hash_stats`, and the complete `directory_fingerprint` summary dict (including `excludes_mtime: True` and `bounds`).
  - Depends on: none
  - Expected outcome: `src/pubrun/capture/dir_fingerprint.py` produces deterministic, cross-machine, mtime-free `dir_fingerprint_v1` digests for Hive Parquet, Parquet, Zarr, Arrow, and general directories with strict bounds and safety against symlink loops and FIFOs.
  - Execution state: pending

### Task group 2: Integrate directory fingerprinting into `file_io.py`

- [ ] E-02 Wire lazy `fingerprint_directory()` dispatch into `src/pubrun/capture/file_io.py::_inspect_local_target`:
  - Keep `src/pubrun/capture/file_io.py::hash_file_checked` returning `unavailable` for directories (it remains the single-regular-file hashing primitive, preserving `tests/test_file_io_provenance.py::test_directory_and_missing_refuse_hashing_as_unavailable`).
  - In `_inspect_local_target()` when `entry_type == "directory"`:
    - At `effective_level in ("name", "stat", "realpath")`: preserve existing non-walking behavior (zero directory traversal on Network File System (NFS) mounts; when no caller digest, record `hash_status = "disabled"`, `evidence_strength = "metadata_only"` or `"path_only"` as appropriate, or keep `_populate_non_file_digest_fields` for asserted caller digests).
    - At `effective_level in ("sample_hash", "hash")`:
      - If `digest_val is not None and not verify_digest`: preserve existing caller-asserted digest behavior (`hash_status = "asserted"`, `sha256 = None`).
      - If `digest_val is not None and verify_digest`:
        - If `alg == "dir_fingerprint_v1"`: lazily import `fingerprint_directory` and `DirectoryFingerprintConfig` from `pubrun.capture.dir_fingerprint`, compute the fingerprint, and compare hex digests case-insensitively (match -> `hash_status = "sampled"`, `caller_digest.verified = True`, `evidence_strength = "sampled_content"`, `sha256 = None`, plus `directory_fingerprint`; mismatch -> `hash_status = "failed"`, `hash_status_detail = "caller_digest_mismatch"`, `caller_digest.verified = False`, `evidence_strength = "changed_unverified"`).
        - If `alg != "dir_fingerprint_v1"` (for example `sha256`): delegate to `_populate_non_file_digest_fields()` so single-file digest verification against a directory stays `hash_status = "unavailable"`.
      - If no caller digest:
        - Check `cfg["directory_fingerprint"]` and `cfg["dir_max_entries"] > 0`. When disabled, record `hash_status = "unavailable"`, `hash_status_detail = "directory fingerprinting disabled"`, `evidence_source = "observed"`, `evidence_strength = "metadata_only"`, `sha256 = None`, `digest = None`.
        - When enabled, lazily import `fingerprint_directory` and `DirectoryFingerprintConfig`, run `fingerprint_directory(path_str, config=dir_cfg, budget=budget)`, and populate `record` (`hash_status`, `hash_status_detail`, `hash_algorithm`, `digest`, `sha256 = None`, `change_detected`, `change_details`, `evidence_source`, `evidence_strength`, `observation_time = obs_time`, `hash_stats`, `directory_fingerprint`).
        - Do not skip re-fingerprinting a directory based solely on root-directory `mtime_ns` (because nested file edits do not update ancestor directory mtimes); let `append_or_deduplicate_record()` deduplicate identical results after fingerprinting.
        - Ensure deferred `register_output()` directories created during the run are fingerprinted automatically during `finalize_pending_registrations()`.
  - Depends on: E-01
  - Expected outcome: Registering a directory via `register_input()`, `register_output()` (immediate or deferred), or `register_file()` at `level in ("sample_hash", "hash")` records a schema-valid `dir_fingerprint_v1` entry with `sha256 = None`, while keeping `dir_fingerprint.py` lazily imported and `stat`/`realpath` zero-walk.
  - Execution state: pending

### Task group 3: Behavioral tests and registration test update

- [ ] E-03 Create `tests/test_dir_fingerprint.py` covering dataset formats, cross-machine mtime-free survival, bounds, safety, and manifest schema validation:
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
    - `directory_fingerprint = False` and `dir_max_entries = 0` return `hash_status == "unavailable"` with zero walk.
    - `level = "stat"` and `level = "realpath"` perform zero directory traversal (`dir_fingerprint` module remains unimported).
    - Deferred `pubrun.register_output(out_dir, level="sample_hash", defer=True)` created after registration is fingerprinted at `pubrun.stop()`.
    - `verify_digest=True` with `digest_algorithm="dir_fingerprint_v1"` verifies match and mismatch cleanly; `hashing_summary["directories_fingerprinted"] == 1` and `files_sampled == 0` when fingerprinting a multi-file directory; real manifests validate against `schemas/manifest.schema.json`.
  - Depends on: E-01, E-02
  - Expected outcome: All tests in `tests/test_dir_fingerprint.py` pass with exit `0`.
  - Execution state: pending

- [ ] E-04 Update `tests/test_file_registration.py::test_missing_directory_symlinks_special_and_permission_error` and run targeted `pytest` and three-platform `mypy`:
  - Update `dir_entry` assertions in `tests/test_file_registration.py::test_missing_directory_symlinks_special_and_permission_error` to assert default directory fingerprinting at `level = "hash"` (`entry_type == "directory"`, `hash_status == "sampled"`, `evidence_source == "observed"`, `evidence_strength == "sampled_content"`, `sha256 is None`, `digest["algorithm"] == "dir_fingerprint_v1"`, `directory_fingerprint["dataset_format"] == "directory"`), keep `dir_verify` (`digest_algorithm="sha256"`) asserting `hash_status == "unavailable"`, and add a companion assertion verifying `directory_fingerprint = False` yields `hash_status == "unavailable"` and `evidence_strength == "metadata_only"`.
  - Run `pytest tests/test_dir_fingerprint.py tests/test_sample_hash.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_manifest_schema.py tests/test_import_modes.py -v` and `mypy` on `linux`, `win32`, and `darwin`.
  - Depends on: E-02, E-03
  - Expected outcome: All targeted test suites and three-platform `mypy` pass with exit `0`.
  - Execution state: pending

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

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted summary of `src/pubrun/capture/dir_fingerprint.py` exports (`DIR_FINGERPRINT_ALGORITHM`, `DATASET_FORMATS`, `DirectoryFingerprintConfig`, `detect_dataset_format`, `fingerprint_directory`) and pasted `pytest tests/test_dir_fingerprint.py -k "format or copy or mtime or mutation or stride or bound or symlink or fifo" -v` output exiting `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/capture/file_io.py` showing lazy `fingerprint_directory` dispatch in `_inspect_local_target`, untouched `hash_file_checked` directory guard, and `verify_digest=True` handling for `dir_fingerprint_v1` vs `sha256`, plus pasted `pytest tests/test_dir_fingerprint.py -k "deferred or disabled or stat or verify or summary" -v` output exiting `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted full `pytest tests/test_dir_fingerprint.py -v` output exiting `0`, confirming cross-machine mtime-shifted copy digest equality for Hive Parquet, Zarr (v2 and v3), and Arrow, `sha256 is None`, deterministic bounds, symlink/FIFO safety, and `schemas/manifest.schema.json` conformance.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff tests/test_file_registration.py` and pasted full output of `pytest tests/test_dir_fingerprint.py tests/test_sample_hash.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_manifest_schema.py tests/test_import_modes.py -v` and `mypy --platform linux`, `mypy --platform win32`, and `mypy --platform darwin` all exiting `0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. Execute only after prerequisite `b1wbi4` reaches `executed`.
2. Commit only the paths listed in `- Scope-Paths:` through `aw commit x7p3mx -- <paths>`.
3. Verify all `V-01`..`V-04` items with pasted output before running `aw ipd set executed x7p3mx`.
