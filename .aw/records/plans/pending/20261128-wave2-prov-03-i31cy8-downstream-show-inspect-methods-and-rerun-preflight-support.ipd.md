# IPD: Downstream show, inspect, methods, and rerun preflight support for sampled digests and directory fingerprints

- Date: 2026-11-28
- Kind: child
- Concern: After `b1wbi4` (`sampled_3x1mib_v1`) and `x7p3mx` (`dir_fingerprint_v1`) record `hash_status = "sampled"`, `evidence_strength = "sampled_content"`, and `directory_fingerprint` metadata in `manifest.json`, downstream consumers in `src/pubrun/report/` must classify, display, summarize, and verify these records honestly rather than collapsing them into `"identified_only"` or treating them as unsupported digest algorithms. Today, `src/pubrun/report/file_evidence.py::_classify_file_record` has no `"sampled"` category, `src/pubrun/report/diagnostics.py` omits `"sampled"` from summary counts and Deep-view badges/digests, `src/pubrun/report/methods.py` has no `"sampled"` breakdown prose, `src/pubrun/report/reproducibility.py::_assess_inputs_outputs` lacks a sampled-evidence finding, and `src/pubrun/report/reproducibility.py::_preflight_inputs` rejects `sampled_3x1mib_v1` as an unsupported algorithm and skips `dir_fingerprint_v1` directories.
- Scope: Update `src/pubrun/report/file_evidence.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`, and `src/pubrun/report/reproducibility.py` to support `"sampled"` / `"sampled_content"` classification, display badges and dataset-format annotations, Markdown/LaTeX methods notes, reproducibility assessment findings, and `rerun --preflight` verification of `sampled_3x1mib_v1` files and `dir_fingerprint_v1` directories, verified by behavioral tests in `tests/test_sample_hash_and_dir_consumers.py`. Does not modify capture engines (`b1wbi4`, `x7p3mx`) or user documentation (`c80qz6`).
- Scope-Paths: src/pubrun/report/file_evidence.py, src/pubrun/report/diagnostics.py, src/pubrun/report/methods.py, src/pubrun/report/reproducibility.py, tests/test_sample_hash_and_dir_consumers.py
- Item-Dependencies: executed:b1wbi4, executed:x7p3mx
- Status: to-review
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

- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-prov from backlog item r5ywsa
- 2026-11-28 draft (Antigravity): created.

## Goal

Wire `sampled_3x1mib_v1` and `dir_fingerprint_v1` records through every downstream reporting and reproducibility consumer so `pubrun show`, `pubrun inspect`, `pubrun methods`, and `pubrun rerun --preflight` accurately distinguish bounded sampled evidence from full-file hashes and verify both large sampled files and copied dataset directories locally.

### Downstream evidence and preflight consumer flow

```mermaid
flowchart TD
    REC["manifest.data_files record (sampled_3x1mib_v1 or dir_fingerprint_v1)"] --> CLS["file_evidence._classify_file_record"]
    CLS -->|"non-empty digest"| SAMP["Category: sampled"]
    CLS -->|"empty or missing digest"| IDONLY["Category: identified_only"]
    SAMP --> DIAG["diagnostics.py: Standard summary + Deep [sampled] badge + dataset_format"]
    SAMP --> METH["methods.py: Honest Markdown/LaTeX sampled digest/fingerprint note"]
    SAMP --> ASS["reproducibility._assess_inputs_outputs: INFO file_provenance_sampled_only"]
    REC --> PRE["reproducibility._preflight_inputs"]
    PRE -->|"sampled_3x1mib_v1"| VERF["Lazy sample_hash_file_checked (ignores max_hash_bytes) -> match or preflight_input_hash_mismatch"]
    PRE -->|"dir_fingerprint_v1"| VERD["Lazy fingerprint_directory (using recorded bounds) -> match or preflight_input_hash_mismatch"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Canonical evidence classifier and show/methods formatters

- [ ] E-01 Update `src/pubrun/report/file_evidence.py::_classify_file_record` to classify sampled digests and directory fingerprints honestly:
  - Keep `src/pubrun/report/file_evidence.py` stdlib-only (no runtime import of `pubrun.capture.*`).
  - Place the `"sampled"` check after `"changed"`, `"failed"`, `"unavailable"`, and `"over_budget"`, and before `"completed"`/`"verified"`:
    - When `hash_status == "sampled"` or `evidence_strength == "sampled_content"`: return `"sampled"` if `_has_nonempty_digest_value(rec)` is True, otherwise `"identified_only"` (preserving the invariant that a record without a non-empty digest is never reported as having content evidence).
  - Keep all existing classifications (`"verified"`, `"asserted"`, `"identified_only"`, `"over_budget"`, `"pending"`, `"changed"`, `"failed"`, `"unavailable"`) unchanged for non-sampled records.
  - Depends on: none
  - Expected outcome: `_classify_file_record()` returns `"sampled"` for valid `sampled_3x1mib_v1` and `dir_fingerprint_v1` records and `"identified_only"` if a malformed `"sampled"` record lacks a non-empty digest value.
  - Execution state: pending

- [ ] E-02 Update `src/pubrun/report/diagnostics.py` to summarize and display `"sampled"` records and directory fingerprint metadata cleanly without `Colors.DIM`:
  - In `_classify_file_record_display(rec)`: return `"sampled"` when `_classify_file_record(rec) == "sampled"`.
  - In `_extract_display_digest(rec, badge)`: allow `badge == "sampled"` to return `<alg>:<prefix12>` from `rec["digest"]` (for example `sampled_3x1mib_v1:a1b2c3d4e5f6` or `dir_fingerprint_v1:a1b2c3d4e5f6`).
  - In `_summarize_data_files(data_files)` and `_format_data_files_summary_line(counts)`: add `"sampled": 0` to `counts`, increment it when `badge == "sampled"` so the sum of all category buckets continues to equal `counts["total"]`, and append `f"{counts['sampled']} sampled"` when positive.
  - In `_print_data_files_block(manifest, use_color, out=...)`:
    - Assign `"sampled": cyan` in `badge_colors` (never `Colors.DIM`).
    - When `rec.get("directory_fingerprint")` is a dict, append a concise sanitized tag such as `f"[dir:{fmt}, {file_count} files]"` (plus `, truncated` if `truncated` is True) to the Deep-view entry line.
    - When `badge == "sampled"` and `rec.get("hash_status_detail")` indicates an over-budget downgrade (non-empty string), append a bounded sanitized parenthetical note so the user sees why full hashing downgraded to `sampled_3x1mib_v1`.
  - Depends on: E-01
  - Expected outcome: `pubrun show` (Standard and Deep views) displays `"sampled"` counts, `[sampled]` badges, algorithm-prefixed digests, and directory dataset tags clearly and safely.
  - Execution state: pending

- [ ] E-03 Update `src/pubrun/report/methods.py` to report `"sampled"` records honestly in single-run and multi-run Markdown and LaTeX methods paragraphs:
  - In `_summarize_manifest_data_files(manifest)`: add `"sampled": 0` to `counts` and increment it when `_classify_file_record(rec) == "sampled"`.
  - In `_format_file_provenance_note(counts, format_type, ...)`: when `counts.get("sampled", 0) > 0`, append `f"{n} with bounded sampled digest{'s' if n != 1 else ''} or directory fingerprint{'s' if n != 1 else ''}"`, keeping sampled records distinct from `"with independently verified content digest(s)"`.
  - Verify multi-run aggregation sums `"sampled"` across manifests cleanly (check all callers of `_summarize_manifest_data_files` in `src/pubrun/report/methods.py`).
  - Depends on: E-01
  - Expected outcome: `methods.md` and `methods.tex` honestly distinguish full-file verified digests from bounded sampled digests and directory fingerprints across single-run and multi-run reports.
  - Execution state: pending

### Task group 2: Reproducibility assessment and `rerun --preflight` verification

- [ ] E-04 Update `src/pubrun/report/reproducibility.py` for sampled-evidence assessment and local preflight verification of `sampled_3x1mib_v1` and `dir_fingerprint_v1`:
  - In `_assess_inputs_outputs(manifest)`:
    - Track `sampled_count = 0` alongside `verified_count` and increment it when `_classify_file_record(rec) == "sampled"`.
    - When `sampled_count > 0`, emit an informational finding (`severity=INFO`, `code="file_provenance_sampled_only"`, `category="inputs_outputs"`, `evidence_status="observed"`, `impact="informational"`, `details={"count": sampled_count}`) explaining that `sampled_count` tracked file(s) or directory dataset(s) used bounded sampled digests (`sampled_3x1mib_v1`) or directory fingerprints (`dir_fingerprint_v1`) instead of full-file byte-for-byte hashes, with remediation noting how to set `[capture.file_io].level = "hash"` (and `on_over_budget = "skip"` or higher budgets) when full-file verification is required.
    - Update `cat_ev` logic so `verified_count > 0 or sampled_count > 0` sets `cat_ev = "observed"`.
  - In `_preflight_inputs(manifest_dict, *, cwd, check_hashes, max_hash_bytes)`:
    - For recorded directories (`rec.get("is_dir") is True or rec.get("entry_type") == "directory"`) when `stat.S_ISDIR(st.st_mode)`:
      - Check `(alg, expected_digest) = _extract_input_digest(rec)`.
      - If `alg == "dir_fingerprint_v1"` and `expected_digest`:
        - When `not check_hashes`: emit a `not_checked` check noting directory fingerprint verification was skipped (`--no-hash-check`).
        - When `check_hashes`: lazily import `DirectoryFingerprintConfig` and `fingerprint_directory` from `pubrun.capture.dir_fingerprint`, reconstruct `DirectoryFingerprintConfig` from `rec.get("directory_fingerprint", {}).get("bounds")` (falling back to defaults if absent), run `fingerprint_directory(resolved_path, config=dir_cfg)`, and compare `actual_digest.lower() == expected_digest.lower()`:
          - Match -> `comparison="match"`, `evidence_status=ev_status`, `severity=INFO`, message noting directory `dir_fingerprint_v1` matched.
          - Mismatch -> `comparison="mismatch"`, `evidence_status=ev_status`, `impact="material"`, `severity=WARN`, and emit finding `preflight_input_hash_mismatch` with `details` containing `path`, `resolved_path`, `algorithm`, `recorded_digest`, `current_digest`, and `evidence_basis`.
          - Non-sampled outcome (`over_budget`, `file_changed`, `failed`) -> emit `not_checked` or `mismatch` check honestly with the returned `hash_status_detail`.
      - If no `dir_fingerprint_v1` digest is recorded: preserve the exact existing `"exists locally, but directory contents are not hashed"` check.
    - For recorded regular files when `alg == "sampled_3x1mib_v1"` and `expected_digest` and `check_hashes`:
      - Do not skip based on `st.st_size > max_hash_bytes` because `sampled_3x1mib_v1` reads at most 3 MiB by design.
      - Lazily import `sample_hash_file_checked` from `pubrun.capture.file_io`, compute `res = sample_hash_file_checked(resolved_path)`, and emit the same `"match"` check or `"mismatch"` + `preflight_input_hash_mismatch` finding as full-file hashes (handling `over_budget`/`file_changed`/`failed` cleanly).
  - Depends on: E-01
  - Expected outcome: `assess_reproducibility()` classifies sampled records as observed informational evidence without mislabeling them as unverified paths, and `preflight_rerun()` verifies both `sampled_3x1mib_v1` files (even above `max_hash_bytes`) and `dir_fingerprint_v1` dataset directories (including mtime-shifted copies).
  - Execution state: pending

### Task group 3: Behavioral consumer tests and verification

- [ ] E-05 Create `tests/test_sample_hash_and_dir_consumers.py` and run targeted `pytest` and three-platform `mypy`:
  - Test `file_evidence._classify_file_record` on `sampled_3x1mib_v1`, `dir_fingerprint_v1`, malformed `hash_status="sampled"` with `digest=None` (must return `"identified_only"`), and precedence of `file_changed`/`failed` over `sampled`.
  - Test `diagnostics.print_report` at Standard and Deep depths with `sampled_3x1mib_v1` (direct and over-budget downgraded) and `dir_fingerprint_v1` (Hive Parquet, Zarr, truncated directory), asserting `"sampled"` count in Standard summary, `[sampled]` badge, `<alg>:<prefix12>`, dataset format tag, and zero ANSI `Colors.DIM` (`\x1b[2m`) sequences.
  - Test `methods.generate_methods_text` (single-run and multi-run, Markdown and LaTeX) asserting honest sampled-digest/directory-fingerprint wording distinct from verified full-file wording.
  - Test `reproducibility.assess_reproducibility` asserting `file_provenance_sampled_only` (`INFO`, `evidence_status="observed"`) and verifying sampled records do not emit `file_provenance_unverified_paths` or `file_provenance_over_budget`.
  - Test `reproducibility.preflight_rerun` end-to-end:
    - Large file (`> max_hash_bytes`) recorded with `sampled_3x1mib_v1`: matches when unchanged, emits `preflight_input_hash_mismatch` when a byte in the head, middle, or tail window changes.
    - Hive Parquet and Zarr directories recorded with `dir_fingerprint_v1`: matches after `shutil.copytree` + `os.utime` mtime shift (pointing cwd/path at the copy), emits `preflight_input_hash_mismatch` after editing `.zarray` or a Parquet file or renaming a partition, respects `check_hashes=False`, and preserves legacy `"directory contents are not hashed"` behavior for directories without `dir_fingerprint_v1`.
  - Run `pytest tests/test_sample_hash_and_dir_consumers.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_diagnostics_seams.py tests/test_methods_multi.py tests/test_reports.py tests/test_report_subpackage_integrity.py -v` and 3-platform `mypy` (`linux`, `win32`, `darwin`).
  - Depends on: E-01, E-02, E-03, E-04
  - Expected outcome: All consumer and regression tests plus three-platform `mypy` pass with exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/report/file_evidence.py` is the single shared classifier imported by `diagnostics.py`, `methods.py`, and `reproducibility.py`, and must stay stdlib-only because `methods.py` runs during `pubrun.stop()`.
- `src/pubrun/report/diagnostics.py::_print_data_files_block` must not use `Colors.DIM` (accessibility rule enforced by existing diagnostics tests).
- `src/pubrun/report/reproducibility.py::_preflight_inputs` emits `"preflight_input_hash_mismatch"` on digest mismatches and `"preflight_input_size_mismatch"` on size mismatches; preserving that finding code keeps `pubrun rerun --preflight` consumers consistent.
- `tests/test_reproducibility_assessment.py` checks that `hash_status="completed"` without a non-empty digest is never classified as `"verified"`; the same non-empty digest guard applies to `"sampled"`.

## Findings

- `file_evidence.py`, `diagnostics.py`, `methods.py`, and `reproducibility.py` currently recognize only full-file `"verified"`, `"asserted"`, `"identified_only"`, `"over_budget"`, `"pending"`, `"changed"`, `"failed"`, and `"unavailable"` outcomes.
- `_preflight_inputs()` checks `_SUPPORTED_PREFLIGHT_HASH_ALGS = ("sha256", "md5", "sha1", "sha512")` after gating on `st.st_size > max_hash_bytes` and treats all directories as unhashed, so neither `sampled_3x1mib_v1` nor `dir_fingerprint_v1` would verify during `pubrun rerun --preflight` without explicit support.

## Proposed changes (ordered, validatable)

1. Add `"sampled"` classification guarded by non-empty digest presence in `src/pubrun/report/file_evidence.py` (`E-01`).
2. Add `"sampled"` summary counts, Deep-view badges, algorithm-prefixed digests, and directory dataset tags in `src/pubrun/report/diagnostics.py` (`E-02`).
3. Add `"sampled"` single-run and multi-run Markdown/LaTeX provenance breakdown notes in `src/pubrun/report/methods.py` (`E-03`).
4. Add `file_provenance_sampled_only` assessment finding and lazy `sampled_3x1mib_v1` / `dir_fingerprint_v1` local preflight verification in `src/pubrun/report/reproducibility.py` (`E-04`).
5. Add comprehensive behavioral tests in `tests/test_sample_hash_and_dir_consumers.py` and run targeted regression tests and three-platform `mypy` (`E-05`).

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
- `pytest tests/test_sample_hash_and_dir_consumers.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_diagnostics_seams.py tests/test_methods_multi.py tests/test_reports.py tests/test_report_subpackage_integrity.py -v`
- `mypy --platform linux`
- `mypy --platform win32`
- `mypy --platform darwin`

## Spec / documentation sync

- User-facing documentation (`docs/configuration.md`, `docs/manifest.md`, `docs/api.md`, `docs/architecture.md`, `docs/functional_spec.md`) is synchronized in child `c80qz6`.

## Open questions

None. All classification rules, badge styles, finding codes, and preflight semantics follow established `src/pubrun/report/` contracts.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff src/pubrun/report/file_evidence.py` and pasted `pytest tests/test_sample_hash_and_dir_consumers.py -k "classify" -v` output exiting `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff src/pubrun/report/diagnostics.py` and pasted `pytest tests/test_sample_hash_and_dir_consumers.py tests/test_diagnostics_seams.py -k "diagnostics or show or data_file" -v` output exiting `0`, confirming `[sampled]` badge, dataset tag, and zero `Colors.DIM`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `git diff src/pubrun/report/methods.py` and pasted `pytest tests/test_sample_hash_and_dir_consumers.py tests/test_methods_multi.py -k "methods" -v` output exiting `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `git diff src/pubrun/report/reproducibility.py` and pasted `pytest tests/test_sample_hash_and_dir_consumers.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py -v` output exiting `0`, confirming `file_provenance_sampled_only` assessment and `rerun --preflight` match/mismatch on both `sampled_3x1mib_v1` files and mtime-shifted `dir_fingerprint_v1` directory copies.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted full output of `pytest tests/test_sample_hash_and_dir_consumers.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_diagnostics_seams.py tests/test_methods_multi.py tests/test_reports.py tests/test_report_subpackage_integrity.py -v` and `mypy --platform linux`, `mypy --platform win32`, and `mypy --platform darwin` all exiting `0`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. Execute only after prerequisites `b1wbi4` and `x7p3mx` reach `executed`.
2. Commit only the paths listed in `- Scope-Paths:` through `aw commit i31cy8 -- <paths>`.
3. Verify all `V-01`..`V-05` items with pasted output before running `aw ipd set executed i31cy8`.
