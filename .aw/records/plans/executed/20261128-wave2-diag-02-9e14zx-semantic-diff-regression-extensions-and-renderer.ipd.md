# IPD: Semantic diff regression extensions and renderer

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `89rslf` requires extending `pubrun diff` with regression-focused deltas for phase timing (`events.jsonl`), `data_files` provenance changes, node/resource contention shifts, and opt-in `--git-diff` source code deltas between two runs.
- Scope: Build a Python standard-library-only regression diff module in `src/pubrun/analysis/regression.py` implementing phase timing, semantic path-keyed `data_files`, resource/node contention, and safe read-only `--git-diff` analyzers; update `src/pubrun/analysis/diff.py::_normalize_manifest` to prevent noisy index-based `data_files` explosion below `--deep`; extend `src/pubrun/analysis/render.py` to render regression sections cleanly in inline and `--table` views; and add comprehensive unit and renderer tests in `tests/test_diff_regression.py`.
- Scope-Paths: src/pubrun/analysis/regression.py, src/pubrun/analysis/diff.py, src/pubrun/analysis/render.py, tests/test_diff_regression.py
- Scope-Exceeded: .aw/records/backlog/open/20261128-3uoyb4-01-3uoyb4-run-write-lock-file-raises-attributeerror-when-inv.backlog.md (Filed defect backlog item 3uoyb4 per driver defect-report contract for pre-existing Run._write_lock_file AttributeError discovered during full suite run)
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Short-Description: Add phase timing, data_files, contention, and read-only git-diff regression analyzers and inline/table rendering to pubrun.analysis
- Work-Kind: feature
- Priority: high
- From-Backlog: 89rslf
- Set: wave2-diag
- Order: 2
- Highest E allocated: 04
- Author: Antigravity
- Id: 9e14zx

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 9e14zx verified (set wave2-diag, attempt 1). [Scope reconciliation - out-of-scope .aw/records/backlog/open/20261128-3uoyb4-01-3uoyb4-run-write-lock-file-raises-attributeerror-when-inv.backlog.md: Filed defect backlog item 3uoyb4 per driver defect-report contract for pre-existing Run._write_lock_file AttributeError discovered during full suite run]
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006
- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-diag from backlog item 89rslf
- 2026-11-28 draft (Antigravity): created.

## Goal

Extend `pubrun.analysis` with four structured regression delta analyzers (phase timing, semantic `data_files`, contention/resource pressure, and opt-in read-only `--git-diff`) plus inline and table rendering, while keeping `compare_manifests()` pure, fast, and backward-compatible for all existing callers.

### Diff regression analysis and rendering flow

```mermaid
flowchart TD
    IN["Manifest A/B + optional run dirs A/B"] --> BASE["compare_manifests(A, B, ignores, depth) (diff.py)"]
    IN --> PH["diff_phase_timings(run_dir_a, run_dir_b)"]
    IN --> DF["diff_data_files(manifest_a, manifest_b)"]
    IN --> CT["diff_contention(manifest_a, manifest_b)"]
    IN --> GDOPT{"--git-diff requested?"}
    GDOPT -->|"No"| MERGE["Assemble RFC 8259 JSON-safe regression extensions dict"]
    GDOPT -->|"Yes"| GD["compute_git_diff(manifest_a, manifest_b) (safe argv, validated SHAs, streamed bounded patch)"]
    GD --> MERGE
    PH --> MERGE
    DF --> MERGE
    CT --> MERGE
    BASE --> RENDER["print_diff(..., table=...) (render.py) or --json"]
    MERGE --> RENDER
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Regression delta analyzers

- [x] E-01 Create `src/pubrun/analysis/regression.py` using only the Python standard library and existing `pubrun.report.file_evidence._classify_file_record`, `pubrun.analysis.diff._sanitize_json_floats`, and `pubrun.status.classify_timing_semantics` helpers (Command-Line Interface (CLI)/analysis-only; never imported by `import pubrun`):
  - **Phase timing delta analyzer**:
    - `read_phase_timings(events_path: Optional[Union[str, Path]]) -> Dict[str, Dict[str, Any]]`: verify via `lstat` that `events_path` is a non-symlink regular file (`stat.S_ISREG`), then stream `events.jsonl` in O(1) memory per phase (skipping lines exceeding 262,144 bytes as corrupt and capping per-phase open stacks at 256), pairing `phase_start` and `phase_end` by phase name using a per-name stack (tolerating nested/repeated phases, missing `events.jsonl`, and corrupt JSON Lines (JSONL) records). Guard all numeric timestamps and durations against `bool`, `NaN`, and `Inf`. Prefer finite non-negative `payload.elapsed_seconds` (`duration_clock = payload.get("duration_clock") or "monotonic"`); fall back to `max(0.0, end_ts - start_ts)` with `duration_clock = "wall_clock"` for legacy events without `payload.elapsed_seconds`. Record per phase: `total_seconds` (`None` when `count == 0` and only unclosed starts exist, never fabricating `0.0`), `count`, `error_count`, `unclosed_count`, and `duration_clock` (`"mixed"` when both monotonic and wall-clock completions occur).
    - `diff_phase_timings(run_dir_a: Optional[Union[str, Path]], run_dir_b: Optional[Union[str, Path]]) -> Dict[str, Any]`: compare phase dictionaries from `run_dir_a / "events.jsonl"` and `run_dir_b / "events.jsonl"`. Return `{"available": bool, "phases": [...], "has_changes": bool}` where each entry has `name`, `status` (`"added"` | `"removed"` | `"changed"` | `"unchanged"`, marking `"changed"` when `old_seconds`/`new_seconds` differ by `> 1e-9` or `None`-ness differs, or when `count`, `error_count`, `unclosed_count`, or `duration_clock` changed), `old_seconds`, `new_seconds`, `delta_seconds`, `pct_change` (`None` when `old_seconds` is `None` or `<= 0` or `new_seconds` is `None`), `old_count`, `new_count`, `old_error_count`, `new_error_count`, `old_unclosed`, `new_unclosed`, `clock_changed`, and optional `note`.
  - **Semantic `data_files` delta analyzer**:
    - `diff_data_files(manifest_a: Dict[str, Any], manifest_b: Dict[str, Any]) -> Dict[str, Any]`: index valid dict records with non-empty string `path` across `inputs` (role `"input"`), `outputs` (role `"output"`), and `mixed` (role `"mixed"`, normalizing `"input_output"` to `"mixed"`) by `(role, path)` (deterministic last-wins on duplicate keys, reusing `pubrun.report.file_evidence._classify_file_record` for evidence badge classification and extracting canonical digest `(algorithm, value)` from `digest`, `sha256`, `md5`, or `caller_digest`).
    - Classify differences into explicit, deterministic lists sorted by `(role, path)`:
      - `added`: entries present only in B (`role`, `path`, `badge`, `size_bytes`, `digest_prefix`, `label`).
      - `removed`: entries present only in A.
      - `content_changed`: same `(role, path)` where EITHER both records carry a digest with the **same** algorithm and differing values, OR neither has a same-algorithm digest pair and both carry finite non-null `size_bytes` with `old_size != new_size`. Never misclassify a coverage drop (`verified` -> `over_budget` / `identified_only` with same `size_bytes`) or an algorithm switch (`sha256` -> `sha512`) as `content_changed`.
      - `evidence_changed`: same `(role, path)` with changed evidence badge, changed `hash_status`, or changed digest algorithm (for example `verified` -> `over_budget`, `failed`, `changed`, or `identified_only`).
      - `metadata_only_changed`: same `(role, path)` not in `content_changed` and not in `evidence_changed`, where only `mtime`, `mtime_ns`, `inode`, or `mode` changed.
      - `records_truncated`: compare positive-int `data_files.records_truncated` (guarding `bool` / non-int) as `{"old": ..., "new": ...}`; set `has_changes = True` whenever any list above is non-empty OR `records_truncated["old"] != records_truncated["new"]`.
    - Return `{"available": bool, "has_changes": bool, "added": [...], "removed": [...], "content_changed": [...], "evidence_changed": [...], "metadata_only_changed": [...], "records_truncated": {"old": ..., "new": ...}}`.
  - **Contention and resource-pressure delta analyzer**:
    - `diff_contention(manifest_a: Dict[str, Any], manifest_b: Dict[str, Any]) -> Dict[str, Any]`: compare finite numeric (excluding `bool`, `NaN`, `Inf`) resource, timing, and filesystem-locality signals without fabricating absent values:
      - Workload elapsed time (`timing.workload_seconds` falling back to `timing.elapsed_seconds`, annotating clock/basis drift via `classify_timing_semantics`).
      - Peak main and tree Resident Set Size (RSS) (`resources.peak_rss_bytes`, `resources.peak_tree_rss_bytes`) and peak Central Processing Unit (CPU) (`resources.peak_cpu_percent`, `resources.peak_tree_cpu_percent`).
      - System memory headroom (`resources.system_memory.min_available.available_bytes` and available fraction of positive finite `total_bytes`, plus `start.available_bytes`).
      - Load average (`resources.load_average.max_1min` and `start.1min`, plus `load_per_core` when `hardware.cpu.logical_cores` is a positive integer excluding `bool`).
      - Node-wide input/output (I/O) wait (`resources.system_iowait_pct.max` and `last`), ALWAYS carrying `"indicative_only": True` and `"note": "node-wide counter, indicative only"`.
      - Process I/O byte volume (`resources.io_counters.delta.read_bytes`, `write_bytes`).
      - Filesystem locality shifts across `run_dir`, `output_dir`, `tmpdir`, and any other dict-valued subsection under `filesystem` carrying `fstype` or `is_network` (excluding `capture_state`), recording `fstype` and `is_network` transitions (for example `ext4` -> `nfs4`).
    - Return `{"available": bool, "has_changes": bool, "metrics": [...], "filesystem_shifts": [...], "highlights": [...]}` where each metric entry carries `metric`, `label`, `unit`, `old`, `new`, `delta`, `pct_change`, `indicative_only`, and `note`; set `has_changes = True` ONLY when at least one metric has a non-zero finite delta (or changed availability) or `filesystem_shifts` is non-empty (so identical manifests return `has_changes = False`).
  - **Opt-in read-only `--git-diff` analyzer**:
    - `compute_git_diff(manifest_a: Dict[str, Any], manifest_b: Dict[str, Any], *, cwd: Optional[Union[str, Path]] = None, timeout: float = 5.0, max_patch_lines: int = 200, max_patch_bytes: int = 65_536) -> Dict[str, Any]`:
      - Validate both `commit_a` and `commit_b` against strict hexadecimal Secure Hash Algorithm (SHA) pattern `^[0-9a-fA-F]{7,64}$` (covering both SHA-1 and SHA-256 Git repos) so untrusted manifest values can never be interpreted as `git` flags.
      - Resolve ordered, deduplicated candidate repo directories from `manifest_b.git.repo_root`, then `manifest_a.git.repo_root`, then `cwd` (skipping redacted placeholders `"<redacted>"`/`"[REDACTED]"`, normalizing with `os.path.abspath`, and checking directory existence). Try candidates in order until one resolves both commits locally (or return `status="unavailable"`).
      - Handle missing commits, invalid SHAs, `commit_a == commit_b` (`status="same_commit"`), missing `git` binary, missing repo dir, timeout, or commits absent from local object store cleanly with `status="unavailable"` and a clear safe `reason` (never raise).
      - When commits differ, enforce a single monotonic wall-clock deadline (`deadline = time.monotonic() + timeout`) across all `git` subprocess calls, invoking `git` with an explicit argv list (`shell=False`), `-c core.fsmonitor=false`, `--no-color`, `--no-ext-diff`, `--no-textconv`, `--` separator, stripped `GIT_DIR`/`GIT_WORK_TREE`/`GIT_COMMON_DIR`/`GIT_INDEX_FILE`, `LC_ALL=C`, `GIT_OPTIONAL_LOCKS=0`, and disabled subprocess spy if loaded:
        1. `git -C <repo> diff --numstat --no-color --no-ext-diff --no-textconv <commit_a> <commit_b> --` for per-file `insertions`, `deletions`, `binary` (parsing `-\t-\t<path>` as `binary=True` without `ValueError`), and totals (`files_changed`, `insertions`, `deletions`).
        2. Stream `git -C <repo> diff --no-color --no-ext-diff --no-textconv <commit_a> <commit_b> --` incrementally via `subprocess.Popen` (reading at most `max_patch_lines` / `max_patch_bytes` and terminating the subprocess early on truncation rather than buffering unbounded diffs in RAM, cleaning up pipes/process in `finally`), setting `patch_truncated: bool`.
      - Include `dirty_a`, `dirty_b`, and an explicit dirty-tree warning whenever `dirty_a is True` or `dirty_b is True`.
  - **Unified builder**:
    - `build_regression_deltas(manifest_a, manifest_b, *, run_dir_a=None, run_dir_b=None, include_git_diff=False, cwd=None) -> Dict[str, Any]`: assemble `{"phase_timing": ..., "data_files": ..., "contention": ...}` plus `"git_diff"` when `include_git_diff=True`. Sanitize the returned dict via `pubrun.analysis.diff._sanitize_json_floats` so all values are strictly Request for Comments (RFC) 8259 JSON-safe (no `NaN`/`Inf`).
  - Depends on: none
  - Expected outcome: `src/pubrun/analysis/regression.py` cleanly implements all four regression analyzers with bounded regular-file I/O, streamed git patch caps, strict git security hygiene, and honest node-wide `iowait` caveats.
  - Execution state: performed

### Task group 2: Manifest diff normalization and rendering

- [x] E-02 Update `src/pubrun/analysis/diff.py::_normalize_manifest` to prevent fragile index-based `data_files` leaf explosion below `--deep`:
  - Mirror the existing `subprocesses` summarization pattern in `_normalize_manifest`:
    - Always append `"data_files"` to `_handled_top` when `depth != "deep"` (matching `subprocesses` at `src/pubrun/analysis/diff.py:282-283`) so `_recruit` does not flatten `data_files.inputs.0.*` or noisy `hashing_summary` leaves at `--basic` or `--standard`.
    - When `depth != "deep"` and `data_files` is a `dict` and not ignored by `_should_ignore("data_files")`: count valid dict entries across `inputs`, `outputs`, and `mixed`, plus positive-int `records_truncated` (excluding `bool`). ONLY when `total > 0` or `records_truncated > 0`, emit compact summary keys `data_files.count`, non-zero per-role counts (`data_files.inputs.count`, `data_files.outputs.count`, `data_files.mixed.count`), and non-zero `data_files.records_truncated` (each respecting `_should_ignore`). When `total == 0` and `records_truncated == 0`, emit no keys so empty `data_files` never creates spurious diffs against older manifests lacking `data_files`.
    - At `depth == "deep"`, keep full element-by-element flattening unchanged.
  - Keep `compare_manifests(...)` signature and return structure (`added`, `removed`, `modified`, `same`) 100% backward-compatible for all existing callers (including `pubrun.diff()`, Textual User Interface (TUI) `DiffView`, and all existing tests).
  - Depends on: none
  - Expected outcome: At `--basic` and `--standard`, empty `data_files` emits zero noise and non-empty reordered or extended `data_files` lists do not flood diff output with index-shifted leaf noise, while `--deep` retains full element-by-element detail.
  - Execution state: performed

- [x] E-03 Update `src/pubrun/analysis/render.py` to render optional `diff_report["extensions"]` regression sections in both inline and `--table` views:
  - Compute `has_ext_output` from `diff_report.get("extensions")` (`True` when any of `phase_timing`, `data_files`, `contention` has `has_changes is True`, OR `git_diff` is present as a dict).
  - When `diff_report.get("extensions")` is absent or `has_ext_output` is `False`, keep `_render_inline` and `_render_table` output 100% identical to existing behavior.
  - Print `(no differences)` ONLY when BOTH base diff keys (`added`/`removed`/`modified`) are empty AND `has_ext_output` is `False`. In `_render_table`, do NOT return early on `if not rows:` before rendering active regression sections (fixes the early-return drop at `src/pubrun/analysis/render.py:336-337` when base diff keys are empty at `--basic` but `extensions` has changes or `--git-diff` was requested).
  - Add clean, pure-ASCII, American National Standards Institute (ANSI)-sanitized, color-respecting (no `Colors.DIM`, honors `no_color` / `NO_COLOR`, strips untrusted ANSI/control escapes from phase names, paths, labels, and git patch lines) section renderers appended after the main diff keys (before `--- Unchanged ---` in `_render_inline`, and after the table rows or header in `_render_table`):
    - **`--- Phase Timing Deltas ---`**: render each changed/added/removed phase with `old -> new (delta, pct%)`, error/unclosed markers, and clock-change notes when `phase_timing["has_changes"]` is `True`.
    - **`--- Data Files Deltas ---`**: render `added`, `removed`, `content_changed`, `evidence_changed`, `records_truncated` delta when changed, and a concise count/summary of `metadata_only_changed` entries (with role, path, badge, and digest prefixes) when `data_files["has_changes"]` is `True`.
    - **`--- Contention & Resource Deltas ---`**: render changed resource/contention metrics with units, deltas, filesystem locality shifts (`ext4 -> nfs4`), highlights, and explicit `(node-wide, indicative only)` labels on `system_iowait_pct` when `contention["has_changes"]` is `True`.
    - **`--- Git Code Diff ---`**: render commit range (`<sha_a[:8]>..<sha_b[:8]>`), dirty-tree warning when applicable, file stat summary (`N files changed, +X / -Y`), sanitized bounded patch lines (with truncation notice if `patch_truncated`), or clear `same_commit` / `unavailable` reason when `git_diff` is present in `extensions`.
  - Support both inline (`_render_inline`) and `--table` (`_render_table`) modes cleanly without breaking existing table column formatting.
  - Depends on: E-01
  - Expected outcome: `print_diff` renders all four regression sections clearly in both inline and `--table` modes (including when base diff keys are empty), sanitizes untrusted escapes, and preserves existing output unchanged when `extensions` is omitted.
  - Execution state: performed

### Task group 3: Unit and renderer tests

- [x] E-04 Create `tests/test_diff_regression.py` testing all four analyzers, `diff.py` `data_files` summarization, and `render.py` inline/table output:
  - **Phase timing tests**: monotonic `phase_end.payload.elapsed_seconds` deltas, legacy wall-clock fallback (`phase_end.timestamp_utc - phase_start.timestamp_utc`), repeated phase aggregation, mixed clocks, added/removed phases, unclosed crashed phase detection (`total_seconds is None`), error-count change marked `"changed"`, symlink rejection, corrupt/oversized JSONL line tolerance, and missing `events.jsonl`.
  - **`data_files` tests**: reordered inputs produce zero false `content_changed` diffs; same-algorithm digest change triggers `content_changed`; `verified` -> `over_budget` / `failed` / `identified_only` (same `size_bytes`) and algorithm change (`sha256` -> `sha512`) trigger `evidence_changed` and NOT `content_changed`; `mtime_ns`/`inode`-only change triggers `metadata_only_changed`; `"input_output"` role in `mixed` normalizes to `"mixed"`; added/removed files across `inputs`, `outputs`, `mixed`; `records_truncated` delta sets `has_changes=True`; and `_normalize_manifest` emits zero keys for empty `data_files` (matching older manifests) and avoids `data_files.inputs.0.*` explosion at `--basic`/`--standard` while preserving full flattening at `--deep`.
  - **Contention tests**: load average jump + `load_per_core` (with `logical_cores=0` / `bool` guard), `system_memory.min_available` drop, `system_iowait_pct` shift asserting `indicative_only is True` and node-wide wording, `peak_rss_bytes` / `io_counters.delta`, local-to-Network File System (NFS) `filesystem` shift (`ext4` -> `nfs4`), identical manifests producing `has_changes is False`, and graceful handling of sparse manifests with missing fields (no fabricated zeros).
  - **`--git-diff` tests**: real temporary `git init` repository with two commits (including a binary file testing `-\t-\t` `--numstat` parsing) verifying exact `files_changed`, `insertions`, `deletions`, and patch content; `patch_truncated=True` when `max_patch_lines` or `max_patch_bytes` is small; fallback across candidate repo dirs when `manifest_b.git.repo_root == "<redacted>"`; `same_commit` status + dirty-tree warning when `dirty=True`; `unavailable` status on missing commits, missing repo dir, and rejected flag-injection commit strings (for example `--output=/tmp/pwned`).
  - **Renderer tests**: `print_diff` inline and `--table` output with `extensions` populated (including when `added`/`removed`/`modified`/`same` are all empty so `_render_table` does NOT early-return before rendering extensions!) and with `extensions` omitted, verifying `(no differences)` behavior, ANSI escape stripping in git patch/phase strings, `no_color=True`, zero ANSI `DIM` (`\033[2m`), node-wide `iowait` caveat visibility, and strict RFC 8259 `json.dumps(..., allow_nan=False)` round-trip of `build_regression_deltas(...)`.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: All tests in `tests/test_diff_regression.py` pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/analysis/diff.py::_normalize_manifest` summarizes `subprocesses` at `depth != "deep"` (and adds `"subprocesses"` to `_handled_top`) while keeping full flattening at `--deep`; `tests/test_diff_usability.py` verifies this pattern and `IgnoreMonotonicity`.
- `src/pubrun/core.py::phase.__exit__` writes `phase_end` events with `payload = {"elapsed_seconds": ..., "duration_clock": "monotonic"}` (plus optional `"error"`).
- `src/pubrun/report/file_evidence.py::_classify_file_record` is the single stdlib-only source of truth for classifying `manifest.data_files` records.
- `src/pubrun/capture/git.py` invokes `git` with explicit argv lists, `LC_ALL=C`, `GIT_OPTIONAL_LOCKS=0`, disabled subprocess spy, and bounded timeouts; `src/pubrun/report/reproducibility.py` additionally strips `GIT_DIR`, `GIT_WORK_TREE`, `GIT_COMMON_DIR`, and `GIT_INDEX_FILE`.
- `src/pubrun/analysis/render.py::print_diff` supports inline (`_render_inline`) and `--table` (`_render_table`) rendering, honors `NO_COLOR`, returns early on `if not rows:` in `_render_table` (line 336-337, which `E-03` must guard so regression sections still render when base diff keys are empty), and is tested by `tests/test_render.py`, `tests/test_diff_usability.py`, and `tests/test_cli_diff_bugs.py`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `DIFF-01` | signal-to-noise; usability | High | Low (`normalization`) | Domain Expert | Flattening `manifest.data_files` by array index at `--standard` produces false diffs whenever file open order changes or an input is inserted; keying semantic deltas by `(role, path)` eliminates order noise. |
| `DIFF-02` | security; subprocess-hygiene | High | Low (`validation`) | Red-Teamer | Untrusted manifests passed to `pubrun diff --git-diff` could supply flag-like commit strings (for example `--ext-diff` or `--output=...`); strict hex SHA regex validation plus `--no-color --no-ext-diff --no-textconv --` prevents option injection and ANSI pollution. |
| `DIFF-03` | honesty; telemetry-caveats | Medium | Low (`labeling`) | Skeptic | `resources.system_iowait_pct` is a node-wide counter; contention deltas must mark it `indicative_only: true` and render `(node-wide, indicative only)` so users do not mistake cluster load for process causation. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/analysis/regression.py`): Create the stdlib-only phase timing, `data_files`, contention, and safe read-only `--git-diff` analyzers (with regular-file/symlink guards, streamed patch truncation, and strict RFC 8259 JSON safety) and unified `build_regression_deltas` facade.
2. `E-02` (`src/pubrun/analysis/diff.py`): Summarize non-empty `data_files` below `--deep` in `_normalize_manifest` (always skipping `_recruit` flattening below `--deep` and emitting zero keys for empty `data_files`) while preserving full `--deep` flattening and `compare_manifests` compatibility.
3. `E-03` (`src/pubrun/analysis/render.py`): Render optional `diff_report["extensions"]` regression sections in both inline and `--table` views (including when base diff rows are empty) with ANSI escape sanitization, while keeping non-extension output unchanged.
4. `E-04` (`tests/test_diff_regression.py`): Add comprehensive unit, real-git-repo (including binary `--numstat`), security-hygiene, and renderer tests for all four extensions.

## Deferred / out of scope (with reason)

- Wiring `--git-diff` and `build_regression_deltas` into `src/pubrun/__main__.py::_run_diff`, synchronizing docs, and running whole-Set CLI verification is handled by child `bq9ba7` (Order 03) to keep Scope-Paths disjoint.
  - Carrier: bq9ba7
- Adding interactive regression delta panels inside the TUI `src/pubrun/tui/widgets/diff.py` is excluded to stay within backlog item `89rslf` CLI scope.
  - Carrier-Declined: Backlog item `89rslf` specifies extending `pubrun diff` CLI analysis rather than TUI widgets.
- Standardizing top-level `schema_version` / `pubrun_version` `--json` envelopes across all read commands is tracked separately by backlog item `w5gpy9`.
  - Carrier: w5gpy9

## Scope check

- Over-scope: none. Every listed file directly builds, renders, or tests the four `pubrun diff` regression extensions required by backlog item `89rslf`.
- Under-scope: none for Order 02. CLI wiring (`--git-diff` flag, `_run_diff` JSON/text integration), crash diagnostics, docs sync, and whole-Set verification are assigned to sibling children `iagh4m` (Order 01) and `bq9ba7` (Order 03).

## Required tests / validation

1. `python3 -m pytest tests/test_diff_regression.py tests/test_diff_usability.py tests/test_cli_diff_bugs.py tests/test_render.py tests/test_timing_consumers.py -v`
2. `python3 -m mypy src/pubrun/analysis/regression.py src/pubrun/analysis/diff.py src/pubrun/analysis/render.py && python3 -m mypy --platform win32 src/pubrun/analysis/regression.py src/pubrun/analysis/diff.py src/pubrun/analysis/render.py && python3 -m mypy --platform darwin src/pubrun/analysis/regression.py src/pubrun/analysis/diff.py src/pubrun/analysis/render.py`

## Spec / documentation sync

N/A for Order 02. Documentation (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) is synchronized once CLI integration lands in child `bq9ba7` (Order 03).

## Open questions

None. All phase event schemas (`src/pubrun/core.py::phase`), `data_files` fields (`schemas/manifest.schema.json`, `src/pubrun/report/file_evidence.py`), resource/contention fields (`src/pubrun/capture/resources.py`), and git invocation safeguards (`src/pubrun/capture/git.py`, `src/pubrun/report/reproducibility.py`) are verified in the repository.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `python3 -m pytest tests/test_diff_regression.py -v` output confirming phase timing (including symlink rejection and unclosed phases), semantic `data_files` (including same-algorithm digest rule and `verified -> over_budget` as `evidence_changed` only), contention (with node-wide `iowait` caveat), strict RFC 8259 JSON safety, and real-git `--git-diff` (including SHA validation, binary `--numstat`, dirty warning, and streamed patch truncation) tests pass, plus pasted 3-platform `mypy` (`linux`, `win32`, `darwin`) output on `src/pubrun/analysis/regression.py` with 0 errors.
  - Observed evidence: `python3 -m pytest tests/test_diff_regression.py -v` -> `collected 22 items` ... `22 passed in 0.36s` (covering `TestPhaseTimingDeltas`, `TestDataFilesDeltasAndNormalization`, `TestContentionDeltas`, `TestComputeGitDiff`, `TestRegressionRenderingAndJsonSafety`). Three-platform mypy on `src/pubrun/analysis/regression.py` (`linux`, `--platform win32`, `--platform darwin`): `Success: no issues found in 1 source file` (x3, exit 0). Host-path import isolation check (`import pubrun`): `ISOLATED_OK` (`pubrun.analysis.regression` not in `sys.modules`).
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_diff_regression.py tests/test_diff_usability.py tests/test_cli_diff_bugs.py tests/test_timing_consumers.py -v` output confirming non-empty `data_files` summarization and zero-key empty `data_files` below `--deep`, preserved `--deep` flattening, and zero regressions in existing diff tests, plus pasted 3-platform `mypy` (`linux`, `win32`, `darwin`) output on `src/pubrun/analysis/diff.py` with 0 errors.
  - Observed evidence: `python3 -m pytest tests/test_diff_regression.py tests/test_diff_usability.py tests/test_cli_diff_bugs.py tests/test_timing_consumers.py -v --tb=short -q` -> `collected 125 items` ... `125 passed in 6.31s`. Three-platform mypy on `src/pubrun/analysis/diff.py` (`linux`, `--platform win32`, `--platform darwin`): `Success: no issues found in 1 source file` (x3, exit 0).
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `python3 -m pytest tests/test_diff_regression.py tests/test_render.py tests/test_diff_usability.py -v` output confirming inline and `--table` rendering of all four regression sections (including when base diff rows are empty), ANSI escape sanitization, and unchanged output when `extensions` is omitted, plus pasted 3-platform `mypy` (`linux`, `win32`, `darwin`) output on `src/pubrun/analysis/render.py` with 0 errors.
  - Observed evidence: `python3 -m pytest tests/test_diff_regression.py tests/test_render.py tests/test_diff_usability.py -v --tb=short -q` -> `collected 63 items` ... `63 passed in 0.39s`. Combined required bundle (`tests/test_diff_regression.py tests/test_diff_usability.py tests/test_cli_diff_bugs.py tests/test_render.py tests/test_timing_consumers.py`) -> `154 passed in 6.28s`. Three-platform mypy on `src/pubrun/analysis/render.py` (`linux`, `--platform win32`, `--platform darwin`): `Success: no issues found in 1 source file` (x3, exit 0).
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `python3 -m pytest tests/test_diff_regression.py -v` summary showing zero failures and zero skips across all analyzer, normalization, security-hygiene, and rendering tests (and `-p randomly` when `pytest-randomly` is installed).
  - Observed evidence: `python3 -m pytest tests/test_diff_regression.py -v` -> `22 passed in 0.36s` (0 failed, 0 skipped). `python3 -m pytest tests/test_diff_regression.py -v -p randomly` (`Using --randomly-seed=282014629`, `plugins: randomly-4.1.0`) -> `22 passed in 0.79s` (0 failed, 0 skipped). Full 3-platform `mypy src/pubrun` (`linux`, `win32`, `darwin`): `Success: no issues found in 74 source files` (x3, exit 0). `python3 scripts/sanitize_paths.py --check --all`: exit 0.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until explicit human approval is recorded (`aw ipd set approved 9e14zx --by-human`). All open questions are resolved (zero open questions).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan creates or modifies (`src/pubrun/analysis/regression.py`, `src/pubrun/analysis/diff.py`, `src/pubrun/analysis/render.py`, `tests/test_diff_regression.py`). Keep changes within this scope; if execution genuinely requires an additional file or leaving a declared file untouched, justify the delta at finalization with `--scope-reason` or `--scope-ack`.
3. **Validation honesty (hard requirement):** Paste actual command outputs from this workspace in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Commits and push policy:** Commit only this plan's changed files via `aw commit 9e14zx -- <paths>`. Never use `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`, never commit unrelated files, and never push, tag, or publish.
5. **Lifecycle finalization:** Finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize 9e14zx`; when executed manually outside a runner, run `aw ipd finalize 9e14zx` after `aw ipd lint --phase pre-transition` passes.
