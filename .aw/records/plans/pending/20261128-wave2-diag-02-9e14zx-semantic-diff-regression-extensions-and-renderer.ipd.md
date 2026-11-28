# IPD: Semantic diff regression extensions and renderer

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `89rslf` requires extending `pubrun diff` with regression-focused deltas for phase timing (`events.jsonl`), `data_files` provenance changes, node/resource contention shifts, and opt-in `--git-diff` source code deltas between two runs.
- Scope: Build a Python standard-library-only regression diff module in `src/pubrun/analysis/regression.py` implementing phase timing, semantic path-keyed `data_files`, resource/node contention, and safe read-only `--git-diff` analyzers; update `src/pubrun/analysis/diff.py::_normalize_manifest` to prevent noisy index-based `data_files` explosion below `--deep`; extend `src/pubrun/analysis/render.py` to render regression sections cleanly in inline and `--table` views; and add comprehensive unit and renderer tests in `tests/test_diff_regression.py`.
- Scope-Paths: src/pubrun/analysis/regression.py, src/pubrun/analysis/diff.py, src/pubrun/analysis/render.py, tests/test_diff_regression.py
- Item-Dependencies: none
- Status: to-review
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

- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-diag from backlog item 89rslf
- 2026-11-28 draft (Antigravity): created.

## Goal

Extend `pubrun.analysis` with four structured regression delta analyzers (phase timing, semantic `data_files`, contention/resource pressure, and opt-in read-only `--git-diff`) plus inline and table rendering, while keeping `compare_manifests()` pure, fast, and backward-compatible for all existing callers.

### Diff regression analysis and rendering flow

```mermaid
flowchart TD
    IN["Manifest A/B + optional run dirs A/B"] --> BASE["compare_manifests(A, B, ignores, depth) (diff.py)"]
    IN --> PH["diff_phase_timings(events_a, events_b)"]
    IN --> DF["diff_data_files(manifest_a, manifest_b)"]
    IN --> CT["diff_contention(manifest_a, manifest_b)"]
    IN --> GDOPT{"--git-diff requested?"}
    GDOPT -->|"No"| MERGE["Assemble regression extensions dict"]
    GDOPT -->|"Yes"| GD["compute_git_diff(manifest_a, manifest_b) (safe argv, validated SHAs, bounded patch)"]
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

- [ ] E-01 Create `src/pubrun/analysis/regression.py` using only the Python standard library and existing `pubrun.report.file_evidence._classify_file_record` / `pubrun.status.classify_timing_semantics` helpers (CLI/analysis-only; never imported by `import pubrun`):
  - **Phase timing delta analyzer**:
    - `read_phase_timings(events_path: Optional[Union[str, Path]]) -> Dict[str, Dict[str, Any]]`: stream `events.jsonl` in O(1) memory per phase, pairing `phase_start` and `phase_end` by phase name using a per-name stack (tolerating nested/repeated phases, missing `events.jsonl`, and corrupt JSON Lines (JSONL) records). Prefer finite `payload.elapsed_seconds` (`duration_clock = payload.get("duration_clock") or "monotonic"`); fall back to `max(0.0, end_ts - start_ts)` with `duration_clock = "wall_clock"` for legacy events without `payload.elapsed_seconds`. Record per phase: `total_seconds`, `count`, `error_count`, `unclosed_count`, `duration_clock`.
    - `diff_phase_timings(run_dir_a: Optional[Union[str, Path]], run_dir_b: Optional[Union[str, Path]]) -> Dict[str, Any]`: compare phase dictionaries from `run_dir_a / "events.jsonl"` and `run_dir_b / "events.jsonl"`. Return `{"available": bool, "phases": [...], "has_changes": bool}` where each entry has `name`, `status` (`"added"` | `"removed"` | `"changed"` | `"unchanged"`), `old_seconds`, `new_seconds`, `delta_seconds`, `pct_change` (`None` when `old_seconds` is `None` or `<= 0`), `old_count`, `new_count`, `old_unclosed`, `new_unclosed`, `clock_changed`, and optional `note`.
  - **Semantic `data_files` delta analyzer**:
    - `diff_data_files(manifest_a: Dict[str, Any], manifest_b: Dict[str, Any]) -> Dict[str, Any]`: index records across `inputs`, `outputs`, and `mixed` by `(role, path)` (reusing `pubrun.report.file_evidence._classify_file_record` for evidence badge classification and extracting canonical digest `(algorithm, value)` from `digest`, `sha256`, `md5`, or `caller_digest`).
    - Classify differences into explicit, deterministic lists sorted by `(role, path)`:
      - `added`: entries present only in B (`role`, `path`, `badge`, `size_bytes`, `digest_prefix`, `label`).
      - `removed`: entries present only in A.
      - `content_changed`: same `(role, path)` with changed verified/asserted digest OR (when unhashed) changed `size_bytes`.
      - `evidence_changed`: same `(role, path)` with changed evidence badge or `hash_status` (for example `verified` -> `over_budget`, `failed`, `changed`, or `identified_only`).
      - `metadata_only_changed`: same `(role, path)` with unchanged content digest (or same unhashed size) and unchanged evidence badge, where only `mtime`, `mtime_ns`, `inode`, or `mode` changed.
      - `truncation_changed`: report changes in `data_files.records_truncated` if either manifest truncated records.
    - Return `{"available": bool, "has_changes": bool, "added": [...], "removed": [...], "content_changed": [...], "evidence_changed": [...], "metadata_only_changed": [...], "records_truncated": {"old": ..., "new": ...}}`.
  - **Contention and resource-pressure delta analyzer**:
    - `diff_contention(manifest_a: Dict[str, Any], manifest_b: Dict[str, Any]) -> Dict[str, Any]`: compare finite numeric resource, timing, and filesystem-locality signals without fabricating absent values:
      - Workload elapsed time (`timing.workload_seconds` falling back to `timing.elapsed_seconds`, annotating clock/basis drift via `classify_timing_semantics`).
      - Peak main and tree Resident Set Size (RSS) (`resources.peak_rss_bytes`, `resources.peak_tree_rss_bytes`) and peak CPU (`resources.peak_cpu_percent`, `resources.peak_tree_cpu_percent`).
      - System memory headroom (`resources.system_memory.min_available.available_bytes` and available fraction of `total_bytes`, plus `start.available_bytes`).
      - Load average (`resources.load_average.max_1min` and `start.1min`, plus `load_per_core` when `hardware.cpu.logical_cores` is recorded).
      - Node-wide I/O wait (`resources.system_iowait_pct.max` and `last`), ALWAYS carrying `"indicative_only": True` and `"note": "node-wide counter, indicative only"`.
      - Process I/O byte volume (`resources.io_counters.delta.read_bytes`, `write_bytes`).
      - Filesystem locality shifts across `run_dir`, `output_dir`, and `tmpdir` (`fstype` and `is_network` transitions, for example `ext4` -> `nfs4`).
    - Return `{"available": bool, "has_changes": bool, "metrics": [...], "filesystem_shifts": [...], "highlights": [...]}` where each metric entry carries `metric`, `label`, `unit`, `old`, `new`, `delta`, `pct_change`, `indicative_only`, and `note`.
  - **Opt-in read-only `--git-diff` analyzer**:
    - `compute_git_diff(manifest_a: Dict[str, Any], manifest_b: Dict[str, Any], *, cwd: Optional[Union[str, Path]] = None, timeout: float = 5.0, max_patch_lines: int = 200, max_patch_bytes: int = 65_536) -> Dict[str, Any]`:
      - Validate both `commit_a` and `commit_b` against strict hexadecimal Secure Hash Algorithm (SHA) pattern `^[0-9a-fA-F]{7,40}$` so untrusted manifest values can never be interpreted as `git` flags.
      - Resolve candidate repo directory from `manifest_b.git.repo_root`, then `manifest_a.git.repo_root`, then `cwd` (checking directory existence).
      - Handle missing commits, invalid SHAs, `commit_a == commit_b` (`status="same_commit"`), missing `git` binary, missing repo dir, timeout, or commits absent from local object store cleanly with `status="unavailable"` and a clear safe `reason` (never raise).
      - When commits differ and both exist locally, run `git` with an explicit argv list (`shell=False`), `--no-ext-diff`, `--no-textconv`, `--` separator, stripped `GIT_DIR`/`GIT_WORK_TREE`/`GIT_COMMON_DIR`/`GIT_INDEX_FILE`, `LC_ALL=C`, `GIT_OPTIONAL_LOCKS=0`, disabled subprocess spy if loaded, and bounded `timeout`:
        1. `git -C <repo> diff --numstat --no-ext-diff --no-textconv <commit_a> <commit_b> --` for per-file `insertions`, `deletions`, `binary`, and totals (`files_changed`, `insertions`, `deletions`).
        2. `git -C <repo> diff --no-ext-diff --no-textconv <commit_a> <commit_b> --` truncated deterministically at `max_patch_lines` / `max_patch_bytes` with `patch_truncated: bool`.
      - Include `dirty_a`, `dirty_b`, and an explicit dirty-tree warning whenever `dirty_a is True` or `dirty_b is True`.
  - **Unified builder**:
    - `build_regression_deltas(manifest_a, manifest_b, *, run_dir_a=None, run_dir_b=None, include_git_diff=False, cwd=None) -> Dict[str, Any]`: assemble `{"phase_timing": ..., "data_files": ..., "contention": ...}` plus `"git_diff"` when `include_git_diff=True`. Ensure all values are strictly RFC 8259 JSON-safe (no `NaN`/`Inf`).
  - Depends on: none
  - Expected outcome: `src/pubrun/analysis/regression.py` cleanly implements all four regression analyzers with bounded I/O, strict git security hygiene, and honest node-wide `iowait` caveats.
  - Execution state: pending

### Task group 2: Manifest diff normalization and rendering

- [ ] E-02 Update `src/pubrun/analysis/diff.py::_normalize_manifest` to prevent fragile index-based `data_files` leaf explosion below `--deep`:
  - Mirror the existing `subprocesses` summarization pattern in `_normalize_manifest`: when `depth != "deep"` and `data_files` is a non-empty dict and not ignored by `_should_ignore("data_files")`:
    - Add `"data_files"` to `_handled_top` so `_recruit` does not flatten `data_files.inputs.0.*` element-by-element at `--basic` or `--standard`.
    - Emit compact summary keys `data_files.count` (total tracked records across `inputs`, `outputs`, `mixed`) and, when non-zero, `data_files.records_truncated`, plus per-role counts (`data_files.inputs.count`, `data_files.outputs.count`, `data_files.mixed.count`) only when non-zero (respecting `_should_ignore`).
    - At `depth == "deep"`, keep full element-by-element flattening unchanged.
  - Keep `compare_manifests(...)` signature and return structure (`added`, `removed`, `modified`, `same`) 100% backward-compatible for all existing callers (including `pubrun.diff()`, TUI `DiffView`, and all existing tests).
  - Depends on: none
  - Expected outcome: At `--basic` and `--standard`, reordered or extended `data_files` lists do not flood diff output with index-shifted leaf noise, while `--deep` retains full element-by-element detail.
  - Execution state: pending

- [ ] E-03 Update `src/pubrun/analysis/render.py` to render optional `diff_report["extensions"]` regression sections in both inline and `--table` views:
  - When `diff_report.get("extensions")` is absent or empty, keep `_render_inline` and `_render_table` output 100% identical to existing behavior (including printing `(no differences)` only when neither base diff keys nor regression sections have changes!).
  - Add clean, color-respecting (no `Colors.DIM`, honors `no_color` / `NO_COLOR`) section renderers appended after the main diff keys (and before `--- Unchanged ---`):
    - **`--- Phase Timing Deltas ---`**: render each changed/added/removed phase with `old -> new (delta, pct%)`, error/unclosed markers, and clock-change notes when `phase_timing["has_changes"]` is `True`.
    - **`--- Data Files Deltas ---`**: render `added`, `removed`, `content_changed`, `evidence_changed`, and a concise count/summary of `metadata_only_changed` entries (with role, path, badge, and digest prefixes) when `data_files["has_changes"]` is `True`.
    - **`--- Contention & Resource Deltas ---`**: render changed resource/contention metrics with units, deltas, filesystem locality shifts (`ext4 -> nfs4`), highlights, and explicit `(node-wide, indicative only)` labels on `system_iowait_pct` when `contention["has_changes"]` is `True`.
    - **`--- Git Code Diff ---`**: render commit range (`<sha_a[:8]>..<sha_b[:8]>`), dirty-tree warning when applicable, file stat summary (`N files changed, +X / -Y`), bounded patch lines (with truncation notice if `patch_truncated`), or clear `same_commit` / `unavailable` reason when `git_diff` is present in `extensions`.
  - Support both inline (`_render_inline`) and `--table` (`_render_table`) modes cleanly without breaking existing table column formatting.
  - Depends on: E-01
  - Expected outcome: `print_diff` renders all four regression sections clearly in both inline and `--table` modes when present, and preserves existing output unchanged when `extensions` is omitted.
  - Execution state: pending

### Task group 3: Unit and renderer tests

- [ ] E-04 Create `tests/test_diff_regression.py` testing all four analyzers, `diff.py` `data_files` summarization, and `render.py` inline/table output:
  - **Phase timing tests**: monotonic `phase_end.payload.elapsed_seconds` deltas, legacy wall-clock fallback (`phase_end.timestamp_utc - phase_start.timestamp_utc`), repeated phase aggregation, added/removed phases, unclosed crashed phase detection, corrupt JSONL line tolerance, and missing `events.jsonl`.
  - **`data_files` tests**: reordered inputs produce zero false `content_changed` diffs; digest change triggers `content_changed`; `verified` -> `over_budget` / `failed` triggers `evidence_changed`; `mtime_ns`/`inode`-only change triggers `metadata_only_changed` (never `content_changed`); added/removed files across `inputs`, `outputs`, `mixed`; `records_truncated` delta; and `_normalize_manifest` avoids `data_files.inputs.0.*` explosion at `--basic`/`--standard` while preserving it at `--deep`.
  - **Contention tests**: load average jump + `load_per_core`, `system_memory.min_available` drop, `system_iowait_pct` shift asserting `indicative_only is True` and node-wide wording, `peak_rss_bytes` / `io_counters.delta`, local-to-NFS `filesystem` shift (`ext4` -> `nfs4`), and graceful handling of sparse manifests with missing fields (no fabricated zeros).
  - **`--git-diff` tests**: real temporary `git init` repository with two commits verifying exact `files_changed`, `insertions`, `deletions`, and patch content; `patch_truncated=True` when `max_patch_lines` is small; `same_commit` status + dirty-tree warning when `dirty=True`; `unavailable` status on missing commits, missing repo dir, and rejected flag-injection commit strings (for example `--output=/tmp/pwned`).
  - **Renderer tests**: `print_diff` inline and `--table` output with `extensions` populated and with `extensions` omitted, verifying `(no differences)` behavior, `no_color=True`, zero ANSI `DIM` (`\033[2m`), and node-wide `iowait` caveat visibility.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: All tests in `tests/test_diff_regression.py` pass with exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/analysis/diff.py::_normalize_manifest` summarizes `subprocesses` at `depth != "deep"` (and adds `"subprocesses"` to `_handled_top`) while keeping full flattening at `--deep`; `tests/test_diff_usability.py` verifies this pattern and `IgnoreMonotonicity`.
- `src/pubrun/core.py::phase.__exit__` writes `phase_end` events with `payload = {"elapsed_seconds": ..., "duration_clock": "monotonic"}` (plus optional `"error"`).
- `src/pubrun/report/file_evidence.py::_classify_file_record` is the single stdlib-only source of truth for classifying `manifest.data_files` records.
- `src/pubrun/capture/git.py` invokes `git` with explicit argv lists, `LC_ALL=C`, `GIT_OPTIONAL_LOCKS=0`, disabled subprocess spy, and bounded timeouts; `src/pubrun/report/reproducibility.py` additionally strips `GIT_DIR`, `GIT_WORK_TREE`, `GIT_COMMON_DIR`, and `GIT_INDEX_FILE`.
- `src/pubrun/analysis/render.py::print_diff` supports inline (`_render_inline`) and `--table` (`_render_table`) rendering, honors `NO_COLOR`, and is tested by `tests/test_render.py`, `tests/test_diff_usability.py`, and `tests/test_cli_diff_bugs.py`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `DIFF-01` | signal-to-noise; usability | High | Low (`normalization`) | Domain Expert | Flattening `manifest.data_files` by array index at `--standard` produces false diffs whenever file open order changes or an input is inserted; keying semantic deltas by `(role, path)` eliminates order noise. |
| `DIFF-02` | security; subprocess-hygiene | High | Low (`validation`) | Red-Teamer | Untrusted manifests passed to `pubrun diff --git-diff` could supply flag-like commit strings (for example `--ext-diff` or `--output=...`); strict hex SHA regex validation plus `--no-ext-diff --no-textconv --` prevents option injection. |
| `DIFF-03` | honesty; telemetry-caveats | Medium | Low (`labeling`) | Skeptic | `resources.system_iowait_pct` is a node-wide counter; contention deltas must mark it `indicative_only: true` and render `(node-wide, indicative only)` so users do not mistake cluster load for process causation. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/analysis/regression.py`): Create the stdlib-only phase timing, `data_files`, contention, and safe read-only `--git-diff` analyzers and unified `build_regression_deltas` facade.
2. `E-02` (`src/pubrun/analysis/diff.py`): Summarize `data_files` below `--deep` in `_normalize_manifest` to avoid index-based leaf noise while preserving full `--deep` flattening and `compare_manifests` compatibility.
3. `E-03` (`src/pubrun/analysis/render.py`): Render optional `diff_report["extensions"]` regression sections in both inline and `--table` views while keeping non-extension output unchanged.
4. `E-04` (`tests/test_diff_regression.py`): Add comprehensive unit, real-git-repo, security-hygiene, and renderer tests for all four extensions.

## Deferred / out of scope (with reason)

- Wiring `--git-diff` and `build_regression_deltas` into `src/pubrun/__main__.py::_run_diff`, synchronizing docs, and running whole-Set CLI verification is handled by child `bq9ba7` (Order 03) to keep Scope-Paths disjoint.
  - Carrier: bq9ba7
- Adding interactive regression delta panels inside the Textual User Interface (TUI) `src/pubrun/tui/widgets/diff.py` is excluded to stay within backlog item `89rslf` CLI scope.
  - Carrier-Declined: Backlog item `89rslf` specifies extending `pubrun diff` CLI analysis rather than TUI widgets.
- Standardizing top-level `schema_version` / `pubrun_version` `--json` envelopes across all read commands is tracked separately by backlog item `w5gpy9`.
  - Carrier: w5gpy9

## Scope check

- Over-scope: none. Every listed file directly builds, renders, or tests the four `pubrun diff` regression extensions required by backlog item `89rslf`.
- Under-scope: none for Order 02. CLI wiring (`--git-diff` flag, `_run_diff` JSON/text integration), crash diagnostics, docs sync, and whole-Set verification are assigned to sibling children `iagh4m` (Order 01) and `bq9ba7` (Order 03).

## Required tests / validation

1. `python3 -m pytest tests/test_diff_regression.py tests/test_diff_usability.py tests/test_cli_diff_bugs.py tests/test_render.py tests/test_timing_consumers.py -v`
2. `python3 -m mypy src/pubrun/analysis/regression.py src/pubrun/analysis/diff.py src/pubrun/analysis/render.py`

## Spec / documentation sync

N/A for Order 02. Documentation (`docs/cli.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) is synchronized once CLI integration lands in child `bq9ba7` (Order 03).

## Open questions

None. All phase event schemas (`src/pubrun/core.py::phase`), `data_files` fields (`schemas/manifest.schema.json`, `src/pubrun/report/file_evidence.py`), resource/contention fields (`src/pubrun/capture/resources.py`), and git invocation safeguards (`src/pubrun/capture/git.py`, `src/pubrun/report/reproducibility.py`) are verified in the repository.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `python3 -m pytest tests/test_diff_regression.py -v` output confirming phase timing, semantic `data_files`, contention (with node-wide `iowait` caveat), and real-git `--git-diff` (including SHA validation, dirty warning, and patch truncation) tests pass, plus pasted `python3 -m mypy src/pubrun/analysis/regression.py` output with 0 errors.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_diff_regression.py tests/test_diff_usability.py tests/test_cli_diff_bugs.py tests/test_timing_consumers.py -v` output confirming `data_files` summarization below `--deep`, preserved `--deep` flattening, and zero regressions in existing diff tests, plus pasted `python3 -m mypy src/pubrun/analysis/diff.py` output with 0 errors.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `python3 -m pytest tests/test_diff_regression.py tests/test_render.py tests/test_diff_usability.py -v` output confirming inline and `--table` rendering of all four regression sections and unchanged output when `extensions` is omitted, plus pasted `python3 -m mypy src/pubrun/analysis/render.py` output with 0 errors.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `python3 -m pytest tests/test_diff_regression.py -v` summary showing zero failures and zero skips across all analyzer, normalization, security-hygiene, and rendering tests.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Modify only the four paths listed in `Scope-Paths` (`src/pubrun/analysis/regression.py`, `src/pubrun/analysis/diff.py`, `src/pubrun/analysis/render.py`, `tests/test_diff_regression.py`). Do not expand scope; if additional edits appear necessary, STOP and report.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit 9e14zx -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, finalize the plan through `aw ipd finalize 9e14zx` (or report completed work and evidence so the runner finalizes the transition in a managed lane).
