# IPD: Documentation synchronization and whole-Set verification for sample_hash and directory fingerprinting

- Date: 2026-11-28
- Kind: child
- Concern: After children `b1wbi4`, `x7p3mx`, and `i31cy8` implement `level = "sample_hash"`, `on_over_budget = "sample_hash"`, `sampled_3x1mib_v1`, bounded mtime-free `dir_fingerprint_v1` (Hive Parquet, Zarr, Arrow, and general directories), and downstream reporting/preflight support, repository documentation must match shipped behavior accurately with zero added Unicode em or en dashes, and the full Set must pass whole-repository regression, coverage, three-platform type checking, leak-sanitization, and wheel-packaging gates.
- Scope: Synchronize `docs/configuration.md`, `docs/api.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` with the implemented `[capture.file_io]` features from `b1wbi4`, `x7p3mx`, and `i31cy8`, and execute the whole-Set verification suite for Set `wave2-prov`. Modifies no Python source or test files.
- Scope-Paths: docs/configuration.md, docs/api.md, docs/manifest.md, docs/architecture.md, docs/functional_spec.md
- Item-Dependencies: executed:b1wbi4, executed:x7p3mx, executed:i31cy8
- Status: to-review
- Short-Description: Synchronize configuration, manifest, API, architecture, and functional spec docs and run whole-Set verification for wave2-prov
- Work-Kind: feature
- Priority: high
- From-Backlog: r5ywsa
- Set: wave2-prov
- Order: 4
- Highest E allocated: 04
- Author: Antigravity
- Id: c80qz6

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-prov from backlog item r5ywsa
- 2026-11-28 draft (Antigravity): created.

## Goal

Update all five affected reference documents to accurately describe `level = "sample_hash"`, `on_over_budget = "sample_hash"`, `sampled_3x1mib_v1`, and bounded mtime-free `dir_fingerprint_v1` directory/dataset fingerprinting, and validate the complete `wave2-prov` Set against every repository quality gate.

### Documentation sync and verification flow

```mermaid
flowchart TD
    CODE["Executed children: b1wbi4, x7p3mx, i31cy8"] --> DOC1["Update docs/configuration.md and docs/api.md"]
    CODE --> DOC2["Update docs/manifest.md, docs/architecture.md, and docs/functional_spec.md"]
    DOC1 --> CHECK1["Verify zero added em/en dashes and run sanitize_paths.py --check --all"]
    DOC2 --> CHECK1
    CHECK1 --> FULL["Run full pytest (--cov=src --cov-fail-under=78), 3-platform mypy, import-mode and wheel checks"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Reference documentation synchronization

- [ ] E-01 Update `docs/configuration.md` and `docs/api.md` for `[capture.file_io]` sampled hashing and directory fingerprinting (using zero Unicode em or en dashes in all added or edited user-facing text):
  - In `docs/configuration.md` under `### [capture.file_io]`:
    - Update the `level` progression row to `none | name | stat | realpath | sample_hash | hash`, explaining that `sample_hash` resolves symlinks like `realpath` and computes a deterministic 3x1 MiB sampled digest (`sampled_3x1mib_v1`, never stored in `sha256`) for regular files and a bounded mtime-free directory fingerprint (`dir_fingerprint_v1`) for directories.
    - Add rows for `on_over_budget` (`"skip"` default vs `"sample_hash"`), `directory_fingerprint` (`true` default), `dir_max_entries` (`10000`), `dir_max_depth` (`16`), `dir_max_content_files` (`64`), `dir_max_hash_bytes` (`67108864`), and `dir_max_seconds` (`5.0`), matching the exact keys and defaults in `src/pubrun/resources/default.toml`.
  - In `docs/api.md` under `pubrun.open()` and `pubrun.register_file()` / `register_input()` / `register_output()`:
    - Add the `sample_hash` row to the `[capture.file_io].level` table (between `realpath` and `hash`).
    - Document `sampled_3x1mib_v1` semantics (head/middle/tail 1 MiB windows, single-window for files `<= 3 MiB`, domain-separated, never populating `sha256`, and `on_over_budget = "sample_hash"` downgrade).
    - Document registering directory datasets (Hive-partitioned Parquet, Parquet, Zarr v2/v3, Apache Arrow, and general directories) with `pubrun.register_input()` / `register_output()` (including deferred output directories) at `level = "sample_hash"` or `level = "hash"`, highlighting that `dir_fingerprint_v1` excludes `mtime_ns`, inode, device, and absolute root paths so cross-machine copies match.
  - Depends on: none
  - Expected outcome: `docs/configuration.md` and `docs/api.md` accurately describe all new `[capture.file_io]` settings and API behaviors with zero added em or en dashes.
  - Execution state: pending

- [ ] E-02 Update `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` to reflect the updated manifest schema, evidence states, and subsystem layout (using zero Unicode em or en dashes in all added or edited user-facing text):
  - In `docs/manifest.md` under `## data_files`:
    - Update `hashing_summary` description to list `on_over_budget`, `files_sampled`, and `directories_fingerprinted`.
    - Update `### File provenance record` to include `hash_status = "sampled"`, `evidence_strength = "sampled_content"`, the hard invariant that `sha256` is always `null` for `sampled_3x1mib_v1` and `dir_fingerprint_v1`, and a table row plus concise field breakdown for `directory_fingerprint` (`algorithm`, `dataset_format`, `excludes_mtime`, counts, `truncated`, `truncation_reason`, `content_truncated`, `bounds`).
  - In `docs/architecture.md`:
    - Update the `File I/O` table row (`[capture.file_io].level`) to list `none`, `name`, `stat` (default), `realpath`, `sample_hash`, `hash`, and mention `src/pubrun/capture/dir_fingerprint.py` alongside `src/pubrun/capture/file_io.py` as lazily loaded stdlib-only capture modules.
  - In `docs/functional_spec.md`:
    - Update the `Data files` row (`[capture.file_io]`) to list `none`, `name`, `stat`, `realpath`, `sample_hash`, `hash`, and update the `open()` / `register_*()` summary to reflect `sampled_3x1mib_v1`, `on_over_budget = "sample_hash"`, and bounded mtime-free `dir_fingerprint_v1` directory/dataset fingerprinting plus `pubrun rerun --preflight` verification.
  - Depends on: none
  - Expected outcome: `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` match `schemas/manifest.schema.json` and shipped code across `b1wbi4`, `x7p3mx`, and `i31cy8` with zero added em or en dashes.
  - Execution state: pending

### Task group 2: Hygiene and whole-Set verification

- [ ] E-03 Verify prose hygiene and leak-sanitization across all five documentation files:
  - Check `git diff` across `docs/configuration.md`, `docs/api.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` for zero added Unicode em dashes (`U+2014`) or en dashes (`U+2013`).
  - Run `python scripts/sanitize_paths.py --check --all` and confirm exit `0`.
  - Cross-check every documented config key, default value, enum value, and algorithm name against `src/pubrun/resources/default.toml`, `schemas/manifest.schema.json`, `src/pubrun/capture/file_io.py`, and `src/pubrun/capture/dir_fingerprint.py`.
  - Depends on: E-01, E-02
  - Expected outcome: Zero em/en dashes introduced in user-facing docs, `scripts/sanitize_paths.py --check --all` exits `0`, and zero doc-to-code drift exists.
  - Execution state: pending

- [ ] E-04 Run the full whole-Set acceptance, coverage, three-platform type checking, lazy-import, and wheel-packaging verification suite:
  - Run `pytest tests/test_sample_hash.py tests/test_dir_fingerprint.py tests/test_sample_hash_and_dir_consumers.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_manifest_schema.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py -v`.
  - Run the full repository test suite with the Continuous Integration (CI) coverage gate: `pytest tests/ -m "not slow" --cov=src --cov-report=term-missing --cov-fail-under=78`.
  - Run three-platform static type checking: `mypy --platform linux`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Build a wheel into a temporary directory (`python -m build --wheel --outdir <tmpdir> .` or `pip wheel --no-deps --no-build-isolation -w <tmpdir> .`) and inspect the wheel listing to confirm `pubrun/capture/dir_fingerprint.py`, `pubrun/capture/file_io.py`, and updated `pubrun/resources/default.toml` are packaged cleanly (and delete the temporary directory afterward so no build artifacts remain in the working tree).
  - Depends on: E-03
  - Expected outcome: Every targeted test, full `pytest` (`>= 78%` coverage), three-platform `mypy`, lazy-import check, and wheel-packaging check passes with exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- User-facing prose in `docs/` must contain zero Unicode em dashes (`\u2014`) or en dashes (`\u2013`), per `AGENTS.md` (Agent execution contract).
- CI enforces `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=78` (`.github/workflows/ci.yml`), three-platform `mypy` (`pyproject.toml` `[tool.mypy]`), and `scripts/sanitize_paths.py --check --all`.
- `pyproject.toml` packages `src/pubrun` via `hatchling` (`packages = ["src/pubrun"]`), so new modules under `src/pubrun/capture/` (such as `dir_fingerprint.py`) are automatically included in built wheels and verified in `E-04`.

## Findings

- Five documentation files reference `[capture.file_io]` or `data_files`: `docs/configuration.md`, `docs/api.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md`.
- None of the five currently mention `level = "sample_hash"`, `on_over_budget`, `sampled_3x1mib_v1`, `dir_fingerprint_v1`, `hash_status = "sampled"`, `evidence_strength = "sampled_content"`, or `directory_fingerprint`.

## Proposed changes (ordered, validatable)

1. Update `docs/configuration.md` and `docs/api.md` (`E-01`).
2. Update `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` (`E-02`).
3. Run dash-hygiene and `scripts/sanitize_paths.py --check --all` checks (`E-03`).
4. Run the whole-Set test, coverage, three-platform `mypy`, and wheel-inclusion verification suite (`E-04`).

## Deferred / out of scope (with reason)

- Updating `CHANGELOG.md` or bumping package versions is excluded from feature IPDs and belongs to release preparation (`/release-notes`).
  - Carrier-Declined: Release notes and version bumps happen at release time, not inside feature IPDs.
- Adding a new standalone runnable file under `examples/` is excluded because `examples/12_external_file_provenance.py` already demonstrates external file registration and `r5ywsa` does not request a new example script.
  - Carrier-Declined: Not requested by backlog item `r5ywsa`.

## Scope check

- Over-scope: none. Every edit synchronizes documentation directly affected by Set `wave2-prov`, and `E-04` runs the required whole-Set validation suite.
- Under-scope: none. Every affected reference document and repository CI gate is covered.

## Required tests / validation

Run during `E-03` and `E-04`:
- Added-line Unicode em/en dash check on `docs/`
- `python scripts/sanitize_paths.py --check --all`
- `pytest tests/test_sample_hash.py tests/test_dir_fingerprint.py tests/test_sample_hash_and_dir_consumers.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_manifest_schema.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py -v`
- `pytest tests/ -m "not slow" --cov=src --cov-report=term-missing --cov-fail-under=78`
- `mypy --platform linux`
- `mypy --platform win32`
- `mypy --platform darwin`
- Wheel-inclusion check confirming `pubrun/capture/dir_fingerprint.py` and `pubrun/resources/default.toml` are present in the built wheel

## Spec / documentation sync

This plan performs the documentation synchronization for Set `wave2-prov` across `docs/configuration.md`, `docs/api.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md`.

## Open questions

None. All documented behavior is grounded in the executed code from `b1wbi4`, `x7p3mx`, and `i31cy8`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff docs/configuration.md docs/api.md` confirming all new `[capture.file_io]` keys, defaults, `sample_hash` level, `on_over_budget`, and `dir_fingerprint_v1` directory registration documentation match `src/pubrun/resources/default.toml` and `src/pubrun/capture/file_io.py`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff docs/manifest.md docs/architecture.md docs/functional_spec.md` confirming `hash_status = "sampled"`, `evidence_strength = "sampled_content"`, `directory_fingerprint`, `hashing_summary` additions, `dir_fingerprint.py`, and preflight support match `schemas/manifest.schema.json` and implemented code.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output of the Unicode em/en dash check on the `docs/` diff showing zero matches and pasted output of `python scripts/sanitize_paths.py --check --all` exiting `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted output of the targeted `wave2-prov` `pytest` run, full `pytest tests/ -m "not slow" --cov=src --cov-report=term-missing --cov-fail-under=78` showing coverage `>= 78%` and zero failures, `mypy --platform linux`, `mypy --platform win32`, and `mypy --platform darwin` exiting `0`, and wheel-listing output confirming `pubrun/capture/dir_fingerprint.py` and `pubrun/resources/default.toml` are packaged (with temporary build directory removed).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. Execute only after prerequisites `b1wbi4`, `x7p3mx`, and `i31cy8` reach `executed`.
2. Commit only the paths listed in `- Scope-Paths:` through `aw commit c80qz6 -- <paths>`.
3. Verify all `V-01`..`V-04` items with pasted output before running `aw ipd set executed c80qz6`.
