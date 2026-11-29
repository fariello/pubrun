# IPD: Downstream show, inspect, methods, and rerun preflight support for sampled digests and directory fingerprints

- Date: 2026-11-28
- Kind: child
- Concern: After `b1wbi4` (`sampled_3x1mib_v1`) and `x7p3mx` (`dir_fingerprint_v1`) record `hash_status = "sampled"`, `evidence_strength = "sampled_content"`, and `directory_fingerprint` metadata in `manifest.json`, downstream consumers in `src/pubrun/report/` must classify, display, summarize, and verify these records honestly rather than collapsing them into `"identified_only"` or treating them as unsupported digest algorithms. Today, `src/pubrun/report/file_evidence.py::_classify_file_record` has no `"sampled"` category, `src/pubrun/report/diagnostics.py` omits `"sampled"` from summary counts and Deep-view badges/digests, `src/pubrun/report/methods.py` has no `"sampled"` breakdown prose or multi-run aggregation key, `src/pubrun/report/reproducibility.py::_assess_inputs_outputs` lacks a sampled-evidence finding and summary branch, and `src/pubrun/report/reproducibility.py::_preflight_inputs` rejects `sampled_3x1mib_v1` as an unsupported algorithm and skips `dir_fingerprint_v1` directories.
- Scope: Update `src/pubrun/report/file_evidence.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`, and `src/pubrun/report/reproducibility.py` to support `"sampled"` / `"sampled_content"` classification, display badges and dataset-format annotations, Markdown/LaTeX methods notes, reproducibility assessment findings, and `inspect --preflight` / `rerun --preflight` verification of `sampled_3x1mib_v1` files and `dir_fingerprint_v1` directories, verified by behavioral tests in `tests/test_sample_hash_and_dir_consumers.py` and the updated `_summarize_data_files()` expectation in `tests/test_reports.py`. Does not modify capture engines (`b1wbi4`, `x7p3mx`) or user documentation (`c80qz6`).
- Scope-Paths: src/pubrun/report/file_evidence.py, src/pubrun/report/diagnostics.py, src/pubrun/report/methods.py, src/pubrun/report/reproducibility.py, tests/test_sample_hash_and_dir_consumers.py, tests/test_reports.py
- Item-Dependencies: executed:b1wbi4, executed:x7p3mx
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Short-Description: Support sampled_content evidence, badges, methods notes, inspect findings, and rerun preflight verification for sampled_3x1mib_v1 and dir_fingerprint_v1
- Work-Kind: feature
- Priority: high
- From-Backlog: r5ywsa
- Set: wave2-prov
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: i31cy8

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: i31cy8 verified (set wave2-prov, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006
- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-prov from backlog item r5ywsa
- 2026-11-28 draft (Antigravity): created.

## Goal

Wire `sampled_3x1mib_v1` and `dir_fingerprint_v1` records through every downstream reporting and reproducibility consumer so `pubrun show`, `pubrun inspect`, `pubrun methods`, `pubrun inspect --preflight`, and `pubrun rerun --preflight` accurately distinguish bounded sampled evidence from full-file hashes and verify both large sampled files and copied dataset directories locally.

### Downstream evidence and preflight consumer flow

The flowchart below shows how `src/pubrun/report/` classifies `sampled_3x1mib_v1` and `dir_fingerprint_v1` records in `file_evidence.py`, renders them in `diagnostics.py` and `methods.py`, assesses them in `reproducibility.py::_assess_inputs_outputs`, and verifies them locally in `reproducibility.py::_preflight_inputs`.

```mermaid
flowchart TD
    REC["manifest.data_files record (sampled_3x1mib_v1 or dir_fingerprint_v1)"] --> CLS["file_evidence._classify_file_record"]
    CLS -->|"non-empty digest"| SAMP["Category: sampled"]
    CLS -->|"empty or missing digest"| IDONLY["Category: identified_only"]
    SAMP --> DIAG["diagnostics.py: Standard summary + Deep [sampled] badge + dataset_format tag"]
    SAMP --> METH["methods.py: Single-run and multi-run Markdown/LaTeX sampled digest/fingerprint note"]
    SAMP --> ASS["reproducibility._assess_inputs_outputs: INFO file_provenance_sampled_only"]
    REC --> PRE["reproducibility._preflight_inputs"]
    PRE -->|"check_hashes=False"| SKIP["Comparison: not_checked (hashing disabled)"]
    PRE -->|"dir without dir_fingerprint_v1"| UNHASHDIR["Comparison: unknown (directory contents not hashed)"]
    PRE -->|"sampled_3x1mib_v1 + check_hashes"| VERF["Lazy sample_hash_file_checked (ignores max_hash_bytes)"]
    PRE -->|"dir_fingerprint_v1 + check_hashes"| VERD["Lazy fingerprint_directory (bounds via DirectoryFingerprintConfig.from_bounds)"]
    VERF --> OUT{"Outcome?"}
    VERD --> OUT
    OUT -->|"sampled + digest matches"| MATCH["Comparison: match (INFO)"]
    OUT -->|"sampled + digest differs"| MISM["Comparison: mismatch (WARN + preflight_input_hash_mismatch)"]
    OUT -->|"over_budget"| OVER["Comparison: not_checked (INFO)"]
    OUT -->|"file_changed"| CHG["Comparison: unknown (WARN, material)"]
    OUT -->|"failed or unavailable"| FAIL["Comparison: mismatch (WARN + preflight_input_missing)"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Canonical evidence classifier and show/methods formatters

- [x] E-01 Update `src/pubrun/report/file_evidence.py::_classify_file_record` to classify sampled digests and directory fingerprints honestly:
  - Keep `src/pubrun/report/file_evidence.py` standard-library-only (stdlib-only, no runtime import of `pubrun.capture.*`, Python `>=3.8`-compatible typing).
  - Place the `"sampled"` check after `"changed"`, `"failed"`, `"unavailable"`, and `"over_budget"`, and before `"completed"`/`"verified"`:
    - When `hash_status == "sampled"` or `evidence_strength == "sampled_content"`: return `"sampled"` if `_has_nonempty_digest_value(rec)` is True, otherwise `"identified_only"` (preserving the invariant that a record without a non-empty digest is never reported as having content evidence).
  - Keep all existing classifications (`"verified"`, `"asserted"`, `"identified_only"`, `"over_budget"`, `"pending"`, `"changed"`, `"failed"`, `"unavailable"`) unchanged for non-sampled records.
  - Depends on: none
  - Expected outcome: `_classify_file_record()` returns `"sampled"` for valid `sampled_3x1mib_v1` and `dir_fingerprint_v1` records and `"identified_only"` if a malformed `"sampled"` record lacks a non-empty digest value.
  - Execution state: performed

- [x] E-02 Update `src/pubrun/report/diagnostics.py` to summarize and display `"sampled"` records and directory fingerprint metadata cleanly without `Colors.DIM`:
  - Confirm `_classify_file_record_display(rec)` returns `"sampled"` when `_classify_file_record(rec) == "sampled"`.
  - In `_extract_display_digest(rec, badge)`: add a `badge == "sampled"` branch (updating the docstring to cover verified/sampled/asserted) that reads ONLY `rec["digest"]` (never falling back to `rec["sha256"]` or `rec["md5"]`) and returns `<alg>:<prefix12>` using `raw_alg = digest.get("algorithm") or rec.get("hash_algorithm") or "sampled"` (never defaulting to `"sha256"`), sanitized via `_sanitize_inline(..., max_len=32)` and `_sanitize_inline(..., max_len=128)` (for example `sampled_3x1mib_v1:a1b2c3d4e5f6` or `dir_fingerprint_v1:a1b2c3d4e5f6`).
  - In `_summarize_data_files(data_files)` and `_format_data_files_summary_line(counts)`: add `"sampled": 0` to `counts`, increment it when `badge == "sampled"` so the sum of all category buckets continues to equal `counts["total"]`, and append `f"{counts['sampled']} sampled"` when `counts.get("sampled", 0) > 0` (placed after `"verified"` and before `"asserted"`).
  - In `_print_data_files_block(manifest, use_color, out=...)`:
    - Assign `"sampled": cyan` in `badge_colors` (never `Colors.DIM`).
    - When `isinstance(rec.get("directory_fingerprint"), dict)`: sanitize `fmt = _sanitize_inline(df_meta.get("dataset_format"), max_len=32) or "directory"`, guard `raw_fc = df_meta.get("file_count")` with `isinstance(raw_fc, int) and not isinstance(raw_fc, bool) and raw_fc >= 0` (formatting `{raw_fc} file` for `1` or `{raw_fc} files` otherwise, omitting the count if invalid), append `, truncated` when `df_meta.get("truncated") is True` and `, content-truncated` when `df_meta.get("content_truncated") is True`, and append the tag `f"[dir:{...}]"` to the Deep-view entry line.
    - When `badge == "sampled"` and `rec.get("hash_status_detail")` is non-empty (for example an `on_over_budget = "sample_hash"` downgrade reason), sanitize it via `_sanitize_inline(rec.get("hash_status_detail"), max_len=120)` and append `f"({detail_txt})"` (sharing the existing `anomaly_badges` detail-rendering path via `badge in anomaly_badges or badge == "sampled"`).
  - Depends on: E-01
  - Expected outcome: `pubrun show` (Standard and Deep views) displays `"sampled"` counts, `[sampled]` badges, algorithm-prefixed digests, sanitized directory dataset tags, and downgrade detail notes clearly and safely without `Colors.DIM`.
  - Execution state: performed

- [x] E-03 Update `src/pubrun/report/methods.py` to report `"sampled"` records honestly in single-run and multi-run Markdown and LaTeX methods paragraphs:
  - In `_summarize_manifest_data_files(manifest)`: add `"sampled": 0` to `counts` and increment it when `_classify_file_record(rec) == "sampled"`.
  - In `_format_file_provenance_note(counts, format_type, ...)`: when `counts.get("sampled", 0) > 0`, append `f"{n} with bounded sampled digest{'s' if n != 1 else ''} or directory fingerprint{'s' if n != 1 else ''}"` (placed after `"verified"` and before `"asserted"`), keeping sampled records distinct from `"with independently verified content digest(s)"`.
  - In `src/pubrun/report/methods.py::generate_report_multi`: add `"sampled"` to the hardcoded `agg_fp` key tuple so multi-run aggregation sums `"sampled"` across all manifests cleanly.
  - Keep `src/pubrun/report/methods.py` free of `pubrun.report.reproducibility` or `pubrun.capture.*` imports (Python `>=3.8`-compatible typing).
  - Depends on: E-01
  - Expected outcome: `methods.md` and `methods.tex` honestly distinguish full-file verified digests from bounded sampled digests and directory fingerprints across both `generate_report()` and `generate_report_multi()`.
  - Execution state: performed

### Task group 2: Reproducibility assessment and `inspect --preflight` / `rerun --preflight` verification

- [x] E-04 Update `src/pubrun/report/reproducibility.py` for sampled-evidence assessment and local preflight verification of `sampled_3x1mib_v1` and `dir_fingerprint_v1` (Python `>=3.8`-compatible typing):
  - In `_assess_inputs_outputs(manifest)`:
    - Track `sampled_count = 0` alongside `verified_count`, update `is_unverified_asserted` so `rec.get("hash_status") not in ("completed", "sampled")`, and increment `sampled_count` when `_classify_file_record(rec) == "sampled"`.
    - When `sampled_count > 0`, emit an informational finding (`severity=INFO`, `code="file_provenance_sampled_only"`, `category="inputs_outputs"`, `evidence_status="observed"`, `impact="informational"`, `details={"count": sampled_count}`) explaining that `sampled_count` tracked file(s) or directory dataset(s) used bounded sampled digests (`sampled_3x1mib_v1`) or directory fingerprints (`dir_fingerprint_v1`) instead of full-file byte-for-byte hashes, with remediation noting how to set `[capture.file_io].level = "hash"` (and `on_over_budget = "skip"` or higher budgets) when full-file verification is required.
    - Update `cat_ev` logic so `verified_count > 0 or sampled_count > 0` sets `cat_ev = "observed"`.
    - Update `cat_summary` logic so `asserted_count > 0 and verified_count == 0 and sampled_count == 0` handles asserted-only manifests, and a sampled-only (or verified+sampled with zero unhashed/asserted) manifest reports an accurate sampled-provenance summary instead of falling into `"Tracked file provenance is partially unhashed (stat-only, pending, or over-budget)."`
  - In `_preflight_inputs(manifest_dict, *, cwd, check_hashes, max_hash_bytes)`:
    - Define shared local-verification outcome handling for both `sampled_3x1mib_v1` and `dir_fingerprint_v1` (`ev_status = "asserted" if basis == "asserted" else "observed"`, `basis_note = " (verified against caller-asserted digest)" if basis == "asserted" else ""`):
      - `res.get("hash_status") == "sampled"` with non-empty `actual_digest` (`res.get("digest", {}).get("value")`):
        - Match (`actual_digest.lower() == expected_digest.lower()`): emit check with `comparison="match"`, `evidence_status=ev_status`, `impact="informational"`, `severity=INFO`, and `details` (`path`, `resolved_path`, `algorithm`, `recorded_digest`, `current_digest`, `evidence_basis`, plus `is_dir: True` for directories).
        - Mismatch: emit check with `comparison="mismatch"`, `evidence_status=ev_status`, `impact="material"`, `severity=WARN`, and emit finding `preflight_input_hash_mismatch` (`severity=WARN`, `category="inputs_outputs"`, `evidence_status=ev_status`, `impact="material"`, `comparison="mismatch"`, same `details`).
      - `res.get("hash_status") == "over_budget"`: emit check with `comparison="not_checked"`, `evidence_status="not_checked"`, `impact="informational"`, `severity=INFO`, including `hash_status` and `hash_status_detail` in `details` (matching `max_hash_bytes` skip semantics).
      - `res.get("hash_status") == "file_changed"`: emit check with `comparison="unknown"`, `evidence_status="unavailable"`, `impact="material"`, `severity=WARN`, noting the target mutated while preflight read it and including `hash_status` and `hash_status_detail` in `details`.
      - `res.get("hash_status") in ("failed", "unavailable")` (or missing/empty digest on `"sampled"`): emit check with `comparison="mismatch"`, `evidence_status="unavailable"`, `impact="material"`, `severity=WARN` and finding `preflight_input_missing` (`comparison="mismatch"`, `evidence_status="unavailable"`, `impact="material"`, `severity=WARN`), matching existing regular-file `OSError` read-failure semantics.
    - For recorded directories (`rec.get("is_dir") is True or rec.get("entry_type") == "directory"`) when `stat.S_ISDIR(st.st_mode)`:
      - Check `(alg, expected_digest) = _extract_input_digest(rec)`.
      - If `alg == "dir_fingerprint_v1"` and `expected_digest`:
        - When `not check_hashes`: emit a `not_checked` check (`evidence_status="not_checked"`, `impact="informational"`, `severity=INFO`, `details` including `is_dir: True`, `algorithm: alg`, `check_hashes: False`, `evidence_basis: basis`) noting directory fingerprint verification was skipped (`check_hashes=False`).
        - When `check_hashes`: lazily import `DirectoryFingerprintConfig` and `fingerprint_directory` from `pubrun.capture.dir_fingerprint`, extract `df_meta = rec.get("directory_fingerprint"); raw_bounds = df_meta.get("bounds") if isinstance(df_meta, dict) else None`, build `dir_cfg = DirectoryFingerprintConfig.from_bounds(raw_bounds)`, run `res = fingerprint_directory(str(resolved_path), config=dir_cfg)`, and apply the shared outcome handling above.
      - If no `dir_fingerprint_v1` digest is recorded: preserve the exact existing `"exists locally, but directory contents are not hashed"` check.
    - For recorded regular files when `alg == "sampled_3x1mib_v1"` and `expected_digest` and `check_hashes`:
      - Handle `alg == "sampled_3x1mib_v1"` BEFORE the `st.st_size > max_hash_bytes` check because `sampled_3x1mib_v1` reads at most 3 mebibytes (MiB) by design.
      - Lazily import `sample_hash_file_checked` from `pubrun.capture.file_io`, compute `res = sample_hash_file_checked(str(resolved_path))`, and apply the shared outcome handling above.
  - Depends on: E-01
  - Expected outcome: `assess_manifest_reproducibility()` and `assess_run()` classify sampled records as observed informational evidence with accurate category summaries, and `compare_with_current_environment()` / `assess_run(..., preflight=True)` verify both `sampled_3x1mib_v1` files (even above `max_hash_bytes`) and `dir_fingerprint_v1` dataset directories (including modification-time (`mtime`)-shifted copies).
  - Execution state: performed

### Task group 3: Behavioral consumer tests and verification

- [x] E-05 Create `tests/test_sample_hash_and_dir_consumers.py`, update `tests/test_reports.py`, and run targeted `pytest` and three-platform `mypy`:
  - In `tests/test_reports.py::TestDiagnosticsDataFilesDisplay.test_summarize_and_print_data_files_block_require_nonempty_digest`: add `"sampled": 0` to the expected `_summarize_data_files()` dictionary assertion.
  - In `tests/test_sample_hash_and_dir_consumers.py`, test observable behavior (no code-pinning):
    - `file_evidence._classify_file_record` on `sampled_3x1mib_v1`, `dir_fingerprint_v1`, malformed `hash_status="sampled"` with `digest=None` or whitespace-only digest (must return `"identified_only"`), unverified caller-asserted `sampled_3x1mib_v1` (must return `"asserted"`), and precedence of `file_changed`/`failed`/caller-digest mismatch over `sampled`.
    - `diagnostics.print_report` (and `_summarize_data_files`, `_extract_display_digest`, `_print_data_files_block`) at Standard and Deep depths with `sampled_3x1mib_v1` (direct and over-budget downgraded) and `dir_fingerprint_v1` (Hive Parquet, Zarr, truncated and content-truncated directories, malformed `file_count=True`, and American National Standards Institute (`ANSI`) escape injection in `dataset_format`/`hash_status_detail`), asserting `"sampled"` count in Standard summary, `[sampled]` badge, `<alg>:<prefix12>` (never `sha256:` when algorithm omitted), sanitized dataset format tag, downgrade parenthetical note, and zero ANSI `Colors.DIM` (`\x1b[2m`) sequences.
    - `methods.generate_report` and `methods.generate_report_multi` (Markdown and LaTeX, including multi-run sets where only later manifests have sampled records) asserting honest sampled-digest/directory-fingerprint wording distinct from `"independently verified content digest"`, plus a fresh-subprocess test confirming `pubrun.stop()` with sampled records writes honest `methods.md` without importing `pubrun.report.reproducibility`.
    - `reproducibility.assess_manifest_reproducibility`, `reproducibility.assess_run`, and `reproducibility.should_fail_strict`: asserting `file_provenance_sampled_only` (`INFO`, `evidence_status="observed"`), accurate `inputs_outputs` category summary (not `"partially unhashed"`), absence of `file_provenance_unverified_paths`/`file_provenance_over_budget`/`file_provenance_asserted_only`, `should_fail_strict(..., fail_on="warn")` and `fail_on="mismatch"` returning `False`, and lazy-import isolation (fresh subprocess confirming `assess_manifest_reproducibility` does not import `pubrun.capture.dir_fingerprint`).
    - `reproducibility.compare_with_current_environment` and `reproducibility.assess_run(..., preflight=True)` end-to-end (exercising the code path used by `pubrun inspect --preflight` and `pubrun rerun --preflight`):
      - Large file (`> 3 MiB` and `> max_hash_bytes`) recorded with `sampled_3x1mib_v1`: matches when unchanged (`comparison="match"`), emits `preflight_input_hash_mismatch` (`comparison="mismatch"`, trips `should_fail_strict(..., fail_on="mismatch")`) when a byte in the head, middle, or tail 1 MiB window changes, and respects `check_hashes=False`.
      - Hive Parquet and Zarr directories recorded with `dir_fingerprint_v1`: matches after `shutil.copytree` + `os.utime` `mtime` shift (relocated with nonexistent original `realpath` and relative `path` under current working directory (`cwd`)), matches when `directory_fingerprint` is `None` (default bounds fallback), emits `preflight_input_hash_mismatch` after editing `.zarray` or a Parquet file or renaming a partition, respects `check_hashes=False`, preserves legacy `"directory contents are not hashed"` behavior for directories without `dir_fingerprint_v1`, and maps non-sampled outcomes (`over_budget`, `file_changed`, `failed`) to `not_checked` / `unknown` (WARN) / `mismatch` (`preflight_input_missing`) cleanly.
  - Run `pytest tests/test_sample_hash_and_dir_consumers.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_checks_commands.py tests/test_diagnostics_seams.py tests/test_methods_multi.py tests/test_reports.py tests/test_report_subpackage_integrity.py -v` and 3-platform `mypy` (`linux`, `win32`, `darwin`).
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: All consumer and regression tests plus three-platform `mypy` pass with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/report/file_evidence.py` is the single shared classifier imported by `diagnostics.py`, `methods.py`, and `reproducibility.py`, and must stay stdlib-only because `methods.py` runs during `pubrun.stop()` (`tests/test_reports.py::TestMethodsFileProvenanceDistinction.test_run_stop_writes_verified_methods_without_loading_reproducibility`).
- `src/pubrun/report/diagnostics.py::_print_data_files_block` must not use `Colors.DIM` (accessibility rule enforced by `tests/test_diagnostics_seams.py`) and must sanitize manifest strings via `_sanitize_inline()`.
- `tests/test_reports.py::TestDiagnosticsDataFilesDisplay.test_summarize_and_print_data_files_block_require_nonempty_digest` asserts exact dict equality on `_summarize_data_files()` output and must include `"sampled": 0` when the new bucket is added.
- `src/pubrun/report/reproducibility.py::_preflight_inputs` emits `"preflight_input_hash_mismatch"` (with `comparison="mismatch"`) on digest mismatches, `"preflight_input_size_mismatch"` on size mismatches, and `"preflight_input_missing"` on missing or unreadable targets; preserving those codes and `comparison` values keeps `pubrun inspect --preflight`, `pubrun rerun --preflight`, and `should_fail_strict()` consistent.
- `tests/test_reproducibility_assessment.py` checks that `hash_status="completed"` without a non-empty digest is never classified as `"verified"`; the same non-empty digest guard applies to `"sampled"`.

## Findings

- `file_evidence.py`, `diagnostics.py`, `methods.py`, and `reproducibility.py` currently recognize only full-file `"verified"`, `"asserted"`, `"identified_only"`, `"over_budget"`, `"pending"`, `"changed"`, `"failed"`, and `"unavailable"` outcomes.
- `methods.py::generate_report_multi` hardcodes the 8-key aggregation tuple for `agg_fp`, so `"sampled"` must be added there in addition to `_summarize_manifest_data_files()` and `_format_file_provenance_note()`.
- `_assess_inputs_outputs()` currently checks `hash_status != "completed"` for `is_unverified_asserted` and falls back to `"Tracked file provenance is partially unhashed (stat-only, pending, or over-budget)."` for non-adequate non-warning manifests, which would misdescribe sampled-only manifests.
- `_preflight_inputs()` checks `_SUPPORTED_PREFLIGHT_HASH_ALGS = ("sha256", "md5", "sha1", "sha512")` after gating on `st.st_size > max_hash_bytes` and treats all directories as unhashed, so neither `sampled_3x1mib_v1` nor `dir_fingerprint_v1` would verify during `pubrun inspect --preflight` or `pubrun rerun --preflight` without explicit support.

## Proposed changes (ordered, validatable)

1. Add `"sampled"` classification guarded by non-empty digest presence in `src/pubrun/report/file_evidence.py` (`E-01`).
2. Add `"sampled"` summary counts, Deep-view badges, sanitized algorithm-prefixed digests, downgrade notes, and directory dataset tags in `src/pubrun/report/diagnostics.py` (`E-02`).
3. Add `"sampled"` single-run and multi-run Markdown/LaTeX provenance breakdown notes (including `generate_report_multi` aggregation) in `src/pubrun/report/methods.py` (`E-03`).
4. Add `file_provenance_sampled_only` assessment finding, accurate sampled category summaries, and lazy `sampled_3x1mib_v1` / `dir_fingerprint_v1` local preflight verification in `src/pubrun/report/reproducibility.py` (`E-04`).
5. Add comprehensive behavioral tests in `tests/test_sample_hash_and_dir_consumers.py`, update `tests/test_reports.py`, and run targeted regression tests and three-platform `mypy` (`E-05`).

## Deferred / out of scope (with reason)

- Documentation updates across `docs/` and whole-Set acceptance validation are handled in child `c80qz6`.
  - Carrier: c80qz6
- Interactive Textual User Interface (TUI) `pubrun ui` display changes are excluded because `pubrun ui` does not currently render a dedicated `data_files` evidence breakdown table.
  - Carrier-Declined: Not requested by backlog item `r5ywsa`.

## Scope check

- Over-scope: none. Every change directly integrates `sampled_3x1mib_v1` and `dir_fingerprint_v1` into existing `data_files` consumers so recorded provenance is surfaced and verifiable end-to-end.
- Under-scope: none for Order 03. Capture foundations are in `b1wbi4` and `x7p3mx`; documentation and whole-Set verification are in `c80qz6`.

## Required tests / validation

Run during `E-05`:
- `pytest tests/test_sample_hash_and_dir_consumers.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_checks_commands.py tests/test_diagnostics_seams.py tests/test_methods_multi.py tests/test_reports.py tests/test_report_subpackage_integrity.py -v`
- `mypy --platform linux`
- `mypy --platform win32`
- `mypy --platform darwin`

## Spec / documentation sync

- User-facing documentation (`docs/configuration.md`, `docs/manifest.md`, `docs/api.md`, `docs/architecture.md`, `docs/functional_spec.md`) is synchronized in child `c80qz6`.

## Open questions

None. All classification rules, badge styles, finding codes, and preflight semantics follow established `src/pubrun/report/` contracts and sibling plans `b1wbi4` and `x7p3mx`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/report/file_evidence.py` and pasted `pytest tests/test_sample_hash_and_dir_consumers.py tests/test_reports.py -v` output exiting `0`, confirming `_classify_file_record` classification for valid/malformed sampled records and unchanged stdlib-only imports.
  - Observed evidence:
    - `git diff src/pubrun/report/file_evidence.py`:
      ```diff
      diff --git a/src/pubrun/report/file_evidence.py b/src/pubrun/report/file_evidence.py
      index 153b542..23af578 100644
      --- a/src/pubrun/report/file_evidence.py
      +++ b/src/pubrun/report/file_evidence.py
      @@ -48,6 +48,8 @@ def _classify_file_record(rec: Dict[str, Any]) -> str:
               return "unavailable"
           if hash_status == "over_budget":
               return "over_budget"
      +    if hash_status == "sampled" or evidence_strength == "sampled_content":
      +        return "sampled" if _has_nonempty_digest_value(rec) else "identified_only"
           if hash_status == "completed" or evidence_strength == "verified_content":
               return "verified" if _has_nonempty_digest_value(rec) else "identified_only"
           if (
      ```
    - `python3 -m pytest tests/test_sample_hash_and_dir_consumers.py tests/test_reports.py -q` (exit `0`, 160 passed; verified in verbose 8-file run too):
      ```text
      tests/test_sample_hash_and_dir_consumers.py (31 passed, including TestFileEvidenceSampledClassification 15/15 and test_file_evidence_remains_stdlib_only PASSED)
      tests/test_reports.py (129 passed)
      160 passed in 2.79s
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/report/diagnostics.py` and pasted `pytest tests/test_sample_hash_and_dir_consumers.py tests/test_diagnostics_seams.py tests/test_reports.py -v` output exiting `0`, confirming `"sampled"` summary counts, `[sampled]` badge, algorithm-prefixed digest (never defaulting to `sha256:`), sanitized dataset tag, downgrade detail note, and zero `Colors.DIM`.
  - Observed evidence:
    - `git diff src/pubrun/report/diagnostics.py`:
      ```diff
      diff --git a/src/pubrun/report/diagnostics.py b/src/pubrun/report/diagnostics.py
      index 2f97af9..0d15896 100644
      --- a/src/pubrun/report/diagnostics.py
      +++ b/src/pubrun/report/diagnostics.py
      @@ -151,7 +151,7 @@ def _classify_file_record_display(rec: Dict[str, Any]) -> str:


       def _extract_display_digest(rec: Dict[str, Any], badge: str) -> Optional[str]:
      -    """Return ``<alg>:<prefix12>`` for verified/asserted records only; ``None`` otherwise."""
      +    """Return ``<alg>:<prefix12>`` for verified, sampled, or asserted records; ``None`` otherwise."""
           if badge == "verified":
               digest = rec.get("digest")
               if isinstance(digest, dict):
      @@ -174,6 +174,18 @@ def _extract_display_digest(rec: Dict[str, Any], badge: str) -> Optional[str]:
                       return f"md5:{val[:12]}"
               return None

      +    if badge == "sampled":
      +        digest = rec.get("digest")
      +        if isinstance(digest, dict):
      +            raw_val = digest.get("value")
      +            if isinstance(raw_val, str) and raw_val.strip():
      +                raw_alg = digest.get("algorithm") or rec.get("hash_algorithm") or "sampled"
      +                alg = _sanitize_inline(raw_alg, max_len=32) or "sampled"
      +                val = _sanitize_inline(raw_val, max_len=128)
      +                if val:
      +                    return f"{alg}:{val[:12]}"
      +        return None
      +
           if badge == "asserted":
               for key in ("caller_digest", "digest"):
                   obj = rec.get(key)
      @@ -195,6 +207,7 @@ def _summarize_data_files(data_files: Any) -> Dict[str, int]:
           counts: Dict[str, int] = {
               "total": 0,
               "verified": 0,
      +        "sampled": 0,
               "asserted": 0,
               "identified_only": 0,
               "over_budget": 0,
      @@ -207,6 +220,8 @@ def _summarize_data_files(data_files: Any) -> Dict[str, int]:
               counts["total"] += 1
               if badge == "verified":
                   counts["verified"] += 1
      +        elif badge == "sampled":
      +            counts["sampled"] += 1
               elif badge == "asserted":
                   counts["asserted"] += 1
               elif badge in ("metadata-only", "path-only"):
      @@ -229,6 +244,8 @@ def _format_data_files_summary_line(counts: Dict[str, int]) -> str:
           parts: List[str] = []
           if counts["verified"] > 0:
               parts.append(f"{counts['verified']} verified")
      +    if counts.get("sampled", 0) > 0:
      +        parts.append(f"{counts['sampled']} sampled")
           if counts["asserted"] > 0:
               parts.append(f"{counts['asserted']} asserted")
           if counts["identified_only"] > 0:
      @@ -267,6 +284,7 @@ def _print_data_files_block(

           badge_colors = {
               "verified": green,
      +        "sampled": cyan,
               "asserted": yellow,
               "metadata-only": cyan,
               "path-only": cyan,
      @@ -298,7 +316,20 @@ def _print_data_files_block(
               if digest_txt:
                   pieces.append(digest_txt)

      -        if badge in anomaly_badges:
      +        df_meta = rec.get("directory_fingerprint")
      +        if isinstance(df_meta, dict):
      +            fmt = _sanitize_inline(df_meta.get("dataset_format"), max_len=32) or "directory"
      +            dir_parts: List[str] = [fmt]
      +            raw_fc = df_meta.get("file_count")
      +            if isinstance(raw_fc, int) and not isinstance(raw_fc, bool) and raw_fc >= 0:
      +                dir_parts.append(f"{raw_fc} file" if raw_fc == 1 else f"{raw_fc} files")
      +            if df_meta.get("truncated") is True:
      +                dir_parts.append("truncated")
      +            if df_meta.get("content_truncated") is True:
      +                dir_parts.append("content-truncated")
      +            pieces.append(f"[dir:{', '.join(dir_parts)}]")
      +
      +        if badge in anomaly_badges or badge == "sampled":
                   detail_txt = _sanitize_inline(rec.get("hash_status_detail"), max_len=120)
                   if detail_txt:
                       pieces.append(f"({detail_txt})")
      ```
    - `python3 -m pytest tests/test_sample_hash_and_dir_consumers.py tests/test_diagnostics_seams.py tests/test_reports.py -q` (exit `0`, 182 passed):
      ```text
      tests/test_sample_hash_and_dir_consumers.py (31 passed, including TestDiagnosticsSampledAndDirDisplay 3/3 PASSED)
      tests/test_diagnostics_seams.py (22 passed)
      tests/test_reports.py (129 passed)
      182 passed in 3.38s
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/report/methods.py` and pasted `pytest tests/test_sample_hash_and_dir_consumers.py tests/test_methods_multi.py tests/test_reports.py -v` output exiting `0`, confirming single-run and multi-run Markdown/LaTeX sampled notes and `pubrun.stop()` lazy-import isolation.
  - Observed evidence:
    - `git diff src/pubrun/report/methods.py`:
      ```diff
      diff --git a/src/pubrun/report/methods.py b/src/pubrun/report/methods.py
      index 2888f21..4e036c5 100644
      --- a/src/pubrun/report/methods.py
      +++ b/src/pubrun/report/methods.py
      @@ -110,6 +110,7 @@ def _summarize_manifest_data_files(manifest: Any) -> Dict[str, int]:
           counts: Dict[str, int] = {
               "total": 0,
               "verified": 0,
      +        "sampled": 0,
               "asserted": 0,
               "identified_only": 0,
               "over_budget": 0,
      @@ -133,6 +134,8 @@ def _summarize_manifest_data_files(manifest: Any) -> Dict[str, int]:
                   counts["total"] += 1
                   if cls == "verified":
                       counts["verified"] += 1
      +            elif cls == "sampled":
      +                counts["sampled"] += 1
                   elif cls == "asserted":
                       counts["asserted"] += 1
                   elif cls == "identified_only":
      @@ -166,6 +169,12 @@ def _format_file_provenance_note(
           if counts.get("verified", 0) > 0:
               n = counts["verified"]
               parts.append(f"{n} with independently verified content digest{'s' if n != 1 else ''}")
      +    if counts.get("sampled", 0) > 0:
      +        n = counts["sampled"]
      +        parts.append(
      +            f"{n} with bounded sampled digest{'s' if n != 1 else ''} "
      +            f"or directory fingerprint{'s' if n != 1 else ''}"
      +        )
           if counts.get("asserted", 0) > 0:
               n = counts["asserted"]
               parts.append(f"{n} with caller-asserted digest{'s' if n != 1 else ''} (unverified)")
      @@ -492,6 +501,7 @@ def generate_report_multi(manifests: List[Dict[str, Any]], format_type: str = "m
               for key in (
                   "total",
                   "verified",
      +            "sampled",
                   "asserted",
                   "identified_only",
                   "over_budget",
      ```
    - `python3 -m pytest tests/test_sample_hash_and_dir_consumers.py tests/test_methods_multi.py tests/test_reports.py -q` (exit `0`, 174 passed):
      ```text
      tests/test_sample_hash_and_dir_consumers.py (31 passed, including TestMethodsSampledReporting 3/3 PASSED)
      tests/test_methods_multi.py (14 passed)
      tests/test_reports.py (129 passed)
      174 passed in 4.34s
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/report/reproducibility.py` and pasted `pytest tests/test_sample_hash_and_dir_consumers.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_checks_commands.py -v` output exiting `0`, confirming `file_provenance_sampled_only` assessment, accurate category summaries, and `compare_with_current_environment()` / `assess_run(..., preflight=True)` match, mismatch, `check_hashes=False`, and abort handling on both `sampled_3x1mib_v1` files and relocated `mtime`-shifted `dir_fingerprint_v1` directory copies.
  - Observed evidence:
    - `git diff src/pubrun/report/reproducibility.py` (+282/-20 lines across `_assess_inputs_outputs`, new `_record_sampled_preflight_outcome`, and `_preflight_inputs`):
      ```diff
      diff --git a/src/pubrun/report/reproducibility.py b/src/pubrun/report/reproducibility.py
      index 8d92aa7..b02a744 100644
      --- a/src/pubrun/report/reproducibility.py
      +++ b/src/pubrun/report/reproducibility.py
      @@ -910,6 +910,7 @@ def _assess_inputs_outputs(
               }

           verified_count = 0
      +    sampled_count = 0
           changed_count = 0
           failed_count = 0
           unavailable_count = 0
      @@ -955,11 +956,13 @@ def _assess_inputs_outputs(
                       cls == "asserted"
                       or (
                           rec.get("evidence_source") == "asserted"
      -                    and rec.get("hash_status") != "completed"
      +                    and rec.get("hash_status") not in ("completed", "sampled")
                       )
                   )
                   if cls == "verified":
                       verified_count += 1
      +            elif cls == "sampled":
      +                sampled_count += 1
                   elif cls == "changed":
                       changed_count += 1
                   elif cls == "failed":
      @@ -1017,6 +1020,20 @@ def _assess_inputs_outputs(
                       )
                   )

      +        if sampled_count > 0:
      +            findings.append(
      +                _make_finding(
      +                    INFO,
      +                    "file_provenance_sampled_only",
      +                    f"{sampled_count} tracked file(s) or directory dataset(s) used bounded sampled digests (`sampled_3x1mib_v1`) or directory fingerprints (`dir_fingerprint_v1`) instead of full-file byte-for-byte hashes.",
      +                    'Set `[capture.file_io].level = "hash"` (and `on_over_budget = "skip"` or higher budget limits) if full-file byte-for-byte verification is required.',
      +                    category="inputs_outputs",
      +                    evidence_status="observed",
      +                    impact="informational",
      +                    details={"count": sampled_count},
      +                )
      +            )
      +
               if over_budget_count > 0:
                   findings.append(
                       _make_finding(
      @@ -1091,7 +1108,7 @@ def _assess_inputs_outputs(
               cat_status = "adequate"

           failed_hash_count = failed_count + unavailable_count
      -    if verified_count > 0:
      +    if verified_count > 0 or sampled_count > 0:
               cat_ev = "observed"
           elif asserted_count > 0:
               cat_ev = "asserted"
      @@ -1110,8 +1127,25 @@ def _assess_inputs_outputs(
               cat_summary = "One or more tracked files had hashing failures or concurrent modifications."
           elif not all_df and inv_inputs:
               cat_summary = f"Only argv-inferred paths ({len(inv_inputs)}) were recorded without `pubrun.open()` provenance."
      -    elif asserted_count > 0 and verified_count == 0:
      +    elif asserted_count > 0 and verified_count == 0 and sampled_count == 0:
               cat_summary = f"{asserted_count} file(s) carry caller-asserted digests rather than observed hashes."
      +    elif (
      +        sampled_count > 0
      +        and over_budget_count == 0
      +        and asserted_count == 0
      +        and identified_only_count == 0
      +        and pending_unverified_count == 0
      +    ):
      +        if verified_count > 0:
      +            cat_summary = (
      +                f"Observed content digests recorded for {verified_count} tracked file(s) "
      +                f"and bounded sampled digests or directory fingerprints for {sampled_count} tracked entry(ies)."
      +            )
      +        else:
      +            cat_summary = (
      +                f"Bounded sampled digests or directory fingerprints recorded for "
      +                f"{sampled_count} tracked file(s) or directory dataset(s)."
      +            )
           else:
               cat_summary = "Tracked file provenance is partially unhashed (stat-only, pending, or over-budget)."
      @@ -3840,6 +3874,169 @@ def _resolve_input_local_path(
      +def _record_sampled_preflight_outcome(...) -> None:
      +    # Maps sampled match/mismatch (preflight_input_hash_mismatch), over_budget (not_checked),
      +    # file_changed (unknown/WARN), and failed/unavailable (mismatch/preflight_input_missing).
      @@ -3983,23 +4180,70 @@ def _preflight_inputs(
      +                alg, expected_digest = _extract_input_digest(rec)
      +                if alg == "dir_fingerprint_v1" and expected_digest:
      +                    if not check_hashes:
      +                        ... # emits not_checked with is_dir=True, algorithm=alg, check_hashes=False
      +                    else:
      +                        from pubrun.capture.dir_fingerprint import (
      +                            DirectoryFingerprintConfig,
      +                            fingerprint_directory,
      +                        )
      +                        df_meta = rec.get("directory_fingerprint")
      +                        raw_bounds = df_meta.get("bounds") if isinstance(df_meta, dict) else None
      +                        dir_cfg = DirectoryFingerprintConfig.from_bounds(raw_bounds)
      +                        res = fingerprint_directory(str(resolved_path), config=dir_cfg)
      +                        _record_sampled_preflight_outcome(..., is_dir=True, ...)
      @@ -4066,6 +4310,24 @@ def _preflight_inputs(
      +            if alg == "sampled_3x1mib_v1":
      +                from pubrun.capture.file_io import sample_hash_file_checked
      +                res = sample_hash_file_checked(str(resolved_path))
      +                _record_sampled_preflight_outcome(..., is_dir=False, ...)
      +                continue
      ```
    - `python3 -m pytest tests/test_sample_hash_and_dir_consumers.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_checks_commands.py -q` (exit `0`, 120 passed):
      ```text
      tests/test_sample_hash_and_dir_consumers.py (31 passed, including TestReproducibilityAssessmentSampled 3/3 and TestPreflightSampledFileAndDirVerification 7/7 PASSED)
      tests/test_reproducibility_assessment.py (26 passed)
      tests/test_reproducibility_preflight.py (13 passed)
      tests/test_checks_commands.py (50 passed)
      120 passed in 17.56s
      ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted `git diff tests/test_reports.py` and pasted full output of `pytest tests/test_sample_hash_and_dir_consumers.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_checks_commands.py tests/test_diagnostics_seams.py tests/test_methods_multi.py tests/test_reports.py tests/test_report_subpackage_integrity.py -v` and `mypy --platform linux`, `mypy --platform win32`, and `mypy --platform darwin` all exiting `0` with zero failures or errors.
  - Observed evidence:
    - `git diff tests/test_reports.py`:
      ```diff
      diff --git a/tests/test_reports.py b/tests/test_reports.py
      index 3a247d1..6ffa154 100644
      --- a/tests/test_reports.py
      +++ b/tests/test_reports.py
      @@ -1160,6 +1160,7 @@ class TestDiagnosticsDataFilesDisplay:
               assert counts == {
                   "total": 12,
                   "verified": 3,
      +            "sampled": 0,
                   "asserted": 1,
                   "identified_only": 3,
                   "over_budget": 1,
      ```
    - `python3 -m pytest tests/test_sample_hash_and_dir_consumers.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_checks_commands.py tests/test_diagnostics_seams.py tests/test_methods_multi.py tests/test_reports.py tests/test_report_subpackage_integrity.py -v` (exit `0`, 299 passed, 0 failures, 0 skips):
      ```text
      collected 299 items
      tests/test_sample_hash_and_dir_consumers.py (31 passed)
      tests/test_reproducibility_assessment.py (26 passed)
      tests/test_reproducibility_preflight.py (13 passed)
      tests/test_checks_commands.py (50 passed)
      tests/test_diagnostics_seams.py (22 passed)
      tests/test_methods_multi.py (14 passed)
      tests/test_reports.py (129 passed)
      tests/test_report_subpackage_integrity.py (14 passed)
      ============================= 299 passed in 22.67s =============================
      ```
    - Three-platform `mypy` (all exit `0`):
      ```text
      === python3 -m mypy --platform linux ===
      Success: no issues found in 89 source files
      === python3 -m mypy --platform win32 ===
      Success: no issues found in 89 source files
      === python3 -m mypy --platform darwin ===
      Success: no issues found in 89 source files
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions). Execute only after prerequisites `b1wbi4` and `x7p3mx` reach `executed`.
2. **Scope fence:** Declared scope covers the six paths listed in `- Scope-Paths:` (`src/pubrun/report/file_evidence.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`, `src/pubrun/report/reproducibility.py`, `tests/test_sample_hash_and_dir_consumers.py`, `tests/test_reports.py`). If an additional path must be edited to complete the task correctly, make the edit and justify it via `--scope-reason` at finalization (and acknowledge any declared-but-unmodified path via `--scope-ack`); stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Behavioral invariants:** Keep `src/pubrun/report/file_evidence.py` stdlib-only, keep `pubrun.capture.*` imports lazy inside `_preflight_inputs()`, never use `Colors.DIM` in `diagnostics.py`, sanitize all manifest-derived display strings via `_sanitize_inline()`, and never mislabel sampled digests as full-file `sha256` digests.
4. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
5. **Path-scoped commits:** Commit only this plan's changed files via `aw commit i31cy8 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
6. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, in a managed lane report completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize i31cy8`.
