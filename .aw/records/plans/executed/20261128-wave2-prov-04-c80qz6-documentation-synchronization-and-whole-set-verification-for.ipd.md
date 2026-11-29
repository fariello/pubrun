# IPD: Documentation synchronization and whole-Set verification for sample_hash and directory fingerprinting

- Date: 2026-11-28
- Kind: child
- Concern: After children `b1wbi4`, `x7p3mx`, and `i31cy8` implement `level = "sample_hash"`, `on_over_budget = "sample_hash"`, `sampled_3x1mib_v1`, bounded modification-time (`mtime`)-free `dir_fingerprint_v1` (Hive Parquet, Zarr, Apache Arrow, and general directories), and downstream reporting/preflight support (including `file_provenance_sampled_only`), repository documentation must match shipped behavior accurately with zero added Unicode em or en dashes, and the full Set must pass whole-repository regression, coverage, three-platform type checking, leak-sanitization, lazy-import, and wheel-packaging gates.
- Scope: Synchronize `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` with the implemented `[capture.file_io]` and downstream reporting/preflight features from `b1wbi4`, `x7p3mx`, and `i31cy8`, and execute the whole-Set verification suite for Set `wave2-prov`. Modifies no Python source or test files.
- Scope-Paths: docs/configuration.md, docs/api.md, docs/cli.md, docs/manifest.md, docs/architecture.md, docs/functional_spec.md
- Item-Dependencies: executed:b1wbi4, executed:x7p3mx, executed:i31cy8
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Short-Description: Synchronize configuration, API, CLI, manifest, architecture, and functional spec docs and run whole-Set verification for wave2-prov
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

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: c80qz6 verified (set wave2-prov, attempt 1).
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005
- 2026-11-28 to-review (aw set): Authored review-ready child plans for Set wave2-prov from backlog item r5ywsa
- 2026-11-28 draft (Antigravity): created.

## Goal

Update all six affected reference documents (`docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md`) to accurately describe `level = "sample_hash"`, `on_over_budget = "sample_hash"`, `sampled_3x1mib_v1`, bounded `mtime`-free `dir_fingerprint_v1` directory/dataset fingerprinting, `file_provenance_sampled_only`, and preflight verification, and validate the complete `wave2-prov` Set against every repository quality gate.

### Documentation sync and verification flow

The flowchart below shows how `E-01` and `E-02` synchronize all six documentation files after `b1wbi4`, `x7p3mx`, and `i31cy8` complete, before `E-03` checks prose hygiene and leak sanitization and `E-04` runs the whole-Set verification gates.

```mermaid
flowchart TD
    CODE["Executed children: b1wbi4, x7p3mx, i31cy8"] --> E01["E-01: Update docs/configuration.md, docs/api.md, and docs/cli.md"]
    CODE --> E02["E-02: Update docs/manifest.md, docs/architecture.md, and docs/functional_spec.md"]
    E01 --> E03["E-03: Check zero em/en dashes, sanitize_paths.py, and documentation-to-code parity"]
    E02 --> E03
    E03 --> E04["E-04: Run targeted and full pytest (>=78% cov), 3-platform mypy, lazy-import, and wheel checks"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Reference documentation synchronization

- [x] E-01 Update `docs/configuration.md`, `docs/api.md`, and `docs/cli.md` for `[capture.file_io]` sampled hashing, directory fingerprinting, and downstream assessment/preflight behavior (using zero Unicode em or en dashes in all added or edited user-facing text):
  - In `docs/configuration.md` under `### [capture.file_io]`:
    - Update the `level` progression row to `none | name | stat | realpath | sample_hash | hash`, explaining that `sample_hash` resolves symlinks like `realpath` and computes a deterministic 3x1 mebibytes (MiB) sampled digest (`sampled_3x1mib_v1`, never stored in `sha256`) for regular files and a bounded `mtime`-free directory fingerprint (`dir_fingerprint_v1`) for directories.
    - Update the `max_hash_bytes`, `max_total_hash_bytes`, and `max_total_hash_seconds` descriptions to note that when `on_over_budget = "sample_hash"` is configured, files exceeding per-file `max_hash_bytes` (or full-file `max_total_hash_bytes` while remaining within run-wide caps) downgrade to `sampled_3x1mib_v1` instead of skipping as `over_budget`.
    - Add rows for `on_over_budget` (`"skip"` default vs `"sample_hash"`), `directory_fingerprint` (`true` default), `dir_max_entries` (`10000`; `0` disables directory fingerprinting), `dir_max_depth` (`16`), `dir_max_content_files` (`64`; `0` hashes directory structure only), `dir_max_hash_bytes` (`67108864`; `0` = unlimited), and `dir_max_seconds` (`5.0`; `0.0` = unlimited), matching the exact keys and defaults in `src/pubrun/resources/default.toml`.
  - In `docs/api.md` under `pubrun.open()`, `pubrun.register_file()` / `register_input()` / `register_output()`, and `pubrun.report.checks.assess_run()`:
    - Add the `sample_hash` row to the `[capture.file_io].level` table (between `realpath` and `hash`) and update the `Changed in 1.4.0:` note so it accurately reflects `sample_hash` (`sha256` stays `null`, digest stored in `digest`) and `on_over_budget = "sample_hash"`.
    - Document `sampled_3x1mib_v1` semantics (head/middle/tail 1 MiB windows, single-window for files `<= 3 MiB`, domain-separated, never populating `sha256`, and `on_over_budget = "sample_hash"` downgrade).
    - Document `verify_digest=True` for `digest_algorithm="sampled_3x1mib_v1"` and `"dir_fingerprint_v1"` (match yields `hash_status = "sampled"`, `evidence_strength = "sampled_content"`, `sha256 = null`, and `caller_digest.verified = true`, working at any level including default `stat` when directory fingerprinting is enabled).
    - Document registering directory datasets (Hive-partitioned Parquet, Parquet, Zarr v2/v3, Apache Arrow, and general directories) with `pubrun.register_input()` / `register_output()` (including deferred output directories) at `level = "sample_hash"` or `level = "hash"`, highlighting that `dir_fingerprint_v1` excludes `mtime_ns`, inode, device, and absolute root paths so cross-machine copies match.
    - Under `### pubrun.report.checks.assess_run(...)`, update the `file_provenance_*` finding count from five to **six** by adding `file_provenance_sampled_only` (`INFO`), and note that `preflight=True` verifies `sampled_3x1mib_v1` inputs regardless of `max_hash_bytes` (reading at most 3 MiB) and locally verifies `dir_fingerprint_v1` directories using their recorded bounds.
  - In `docs/cli.md` under `### inspect` (`**File-provenance findings:**`):
    - Add `file_provenance_sampled_only` to the `INFO` findings list (bounded sampled digests or directory fingerprints instead of full-file byte-for-byte hashes; does not fail `--strict`).
    - Note that `pubrun inspect --preflight` (and `pubrun rerun --preflight`, which shares the same comparison) verifies both `sampled_3x1mib_v1` files (even above `max_hash_bytes`) and `dir_fingerprint_v1` directory copies locally.
  - Depends on: none
  - Expected outcome: `docs/configuration.md`, `docs/api.md`, and `docs/cli.md` accurately describe all new `[capture.file_io]` settings, Application Programming Interface (API) behaviors, `file_provenance_sampled_only`, and preflight verification with zero added em or en dashes.
  - Execution state: performed

- [x] E-02 Update `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` to reflect the updated manifest schema, evidence states, and subsystem layout (using zero Unicode em or en dashes in all added or edited user-facing text):
  - In `docs/manifest.md` under `## data_files`:
    - Update `hashing_summary` description to list `on_over_budget`, `files_sampled`, and `directories_fingerprinted` and note that it is present whenever the run uses its hashing budget (including `sample_hash` and directory fingerprinting).
    - Update `### File provenance record` intro prose and field table to include `sample_hash` in the level progression, `hash_status = "sampled"` (and clarify `disabled` applies below `sample_hash`, while `unavailable` for directories applies when directory fingerprinting is disabled or on single-file hash primitives), `evidence_strength = "sampled_content"`, optional `sampled_windows` in `hash_stats`, the hard invariant that `sha256` is always `null` for `sampled_3x1mib_v1` and `dir_fingerprint_v1`, and a table row plus concise field breakdown for `directory_fingerprint` (`algorithm`, `dataset_format`, `excludes_mtime`, `file_count`, `dir_count`, `symlink_count`, `special_count`, `total_size_bytes`, `content_sampled_files`, `content_bytes_hashed`, `max_depth_observed`, `truncated`, `truncation_reason`, `content_truncated`, and `bounds` (`max_entries`, `max_depth`, `max_content_files`, `max_hash_bytes`, `max_seconds`)).
  - In `docs/architecture.md`:
    - Update the Section 10 `File I/O` table row (`[capture.file_io].level`) to list `none`, `name`, `stat` (default), `realpath`, `sample_hash`, `hash`.
    - In `## 21. System Components`, document `src/pubrun/capture/file_io.py` and `src/pubrun/capture/dir_fingerprint.py` as lazily loaded Python standard-library-only capture modules (never loaded on `import pubrun`).
  - In `docs/functional_spec.md`:
    - Update Section 5.1's `Data files` row (`[capture.file_io]`) to list `none`, `name`, `stat`, `realpath`, `sample_hash`, `hash`.
    - Update Section 11.16 (`inspect`) and Section 14.1 (`open()`, `register_file()`, `register_input()`, `register_output()`) summaries to reflect `sampled_3x1mib_v1`, `on_over_budget = "sample_hash"`, bounded `mtime`-free `dir_fingerprint_v1` directory/dataset fingerprinting, `file_provenance_sampled_only`, and `inspect --preflight` / `rerun --preflight` verification.
  - Depends on: none
  - Expected outcome: `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` match `schemas/manifest.schema.json` and shipped code across `b1wbi4`, `x7p3mx`, and `i31cy8` with zero added em or en dashes.
  - Execution state: performed

### Task group 2: Hygiene and whole-Set verification

- [x] E-03 Verify prose hygiene, leak-sanitization, and documentation-to-code parity across all six documentation files:
  - Run the concrete Python Unicode em/en dash check in `## Required tests / validation` across `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` verifying zero added Unicode em dashes (`U+2014`) or en dashes (`U+2013`).
  - Run `python3 scripts/sanitize_paths.py --check --all` and confirm exit `0`.
  - Cross-check every documented config key, default value, enum value, finding code, and algorithm name against `src/pubrun/resources/default.toml`, `schemas/manifest.schema.json`, `src/pubrun/capture/file_io.py`, `src/pubrun/capture/dir_fingerprint.py`, and `src/pubrun/report/reproducibility.py`.
  - Depends on: E-01, E-02
  - Expected outcome: Zero em/en dashes introduced in user-facing documentation, `scripts/sanitize_paths.py --check --all` exits `0`, and zero documentation-to-code drift exists.
  - Execution state: performed

- [x] E-04 Run the full whole-Set acceptance, coverage, three-platform type checking, isolated lazy-import, and wheel-packaging verification suite:
  - Run the targeted Set `wave2-prov` and downstream regression suite (strict superset of `b1wbi4`, `x7p3mx`, and `i31cy8`): `python3 -m pytest tests/test_sample_hash.py tests/test_dir_fingerprint.py tests/test_sample_hash_and_dir_consumers.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_manifest_schema.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_checks_commands.py tests/test_diagnostics_seams.py tests/test_methods_multi.py tests/test_reports.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py -v`.
  - Run the full repository test suite with the Continuous Integration (CI) coverage gate: `python3 -m pytest tests/ -m "not slow" --cov=src --cov-report=term-missing --cov-fail-under=78` (also run with `-p randomly` when `pytest-randomly` is installed).
  - Run three-platform static type checking: `python3 -m mypy --platform linux`, `python3 -m mypy --platform win32`, and `python3 -m mypy --platform darwin`.
  - Run an isolated fresh-subprocess host-path lazy-import check (with `PYTHONPATH=src`, stripped `PUBRUN_*` environment, and a temporary `PUBRUN_OUTPUT_DIR` cleaned up afterward) confirming bare `import pubrun` leaves `pubrun.capture.file_io` and `pubrun.capture.dir_fingerprint` absent from `sys.modules`.
  - Verify wheel packaging: when `hatchling` is installed (or build isolation is reachable), build a wheel into a temporary directory (`python3 -m build --wheel --outdir <tmpdir> .` or `python3 -m pip wheel --no-deps --no-build-isolation -w <tmpdir> .`), inspect `python3 -m zipfile -l <whl>` to confirm `pubrun/capture/dir_fingerprint.py`, `pubrun/capture/file_io.py`, and `pubrun/resources/default.toml` are packaged, and remove `<tmpdir>`; always also run the offline `pyproject.toml` wheel-inclusion check in `## Required tests / validation` (which serves as the authoritative fallback in offline lanes without `hatchling`, recording why the live wheel build could not run).
  - Depends on: E-03
  - Expected outcome: Every targeted test, full `pytest` (`>= 78%` coverage), three-platform `mypy`, isolated lazy-import check, and wheel-packaging verification passes with exit `0`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- User-facing prose in `docs/` must contain zero Unicode em dashes (`\u2014`) or en dashes (`\u2013`), per `AGENTS.md` (Agent execution contract).
- CI enforces `pytest tests/ -v -p randomly --cov=src --cov-report=term-missing --cov-fail-under=78` (`.github/workflows/ci.yml`), three-platform `mypy` (`pyproject.toml` `[tool.mypy]`), and `scripts/sanitize_paths.py --check --all`.
- `docs/cli.md` (`### inspect`, `**File-provenance findings:**`) and `docs/api.md` (`### pubrun.report.checks.assess_run`) both enumerate every `file_provenance_*` finding code (`INFO`/`WARN`), so adding `file_provenance_sampled_only` in `i31cy8` requires synchronizing both files alongside `docs/configuration.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md`.
- `pyproject.toml` packages `src/pubrun` via `hatchling` (`packages = ["src/pubrun"]`, `exclude = ["src/pubrun/COMMIT", "src/pubrun/_build_meta.json"]`), so new modules under `src/pubrun/capture/` (such as `dir_fingerprint.py`) are included in built wheels; because some offline execution environments lack `hatchling` locally, `E-04` runs both a temporary-directory wheel build when `hatchling`/network is available and a deterministic offline `pyproject.toml` wheel-inclusion check.

## Findings

- Six documentation files reference `[capture.file_io]`, `data_files`, or `file_provenance_*` finding codes: `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md`.
- None of the six currently document `level = "sample_hash"`, `on_over_budget = "sample_hash"`, `sampled_3x1mib_v1`, `dir_fingerprint_v1`, `hash_status = "sampled"`, `evidence_strength = "sampled_content"`, `directory_fingerprint`, `file_provenance_sampled_only`, or preflight verification of sampled files and dataset directories.

## Proposed changes (ordered, validatable)

1. Update `docs/configuration.md`, `docs/api.md`, and `docs/cli.md` (`E-01`).
2. Update `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` (`E-02`).
3. Run concrete dash-hygiene, `scripts/sanitize_paths.py --check --all`, and documentation-to-code parity checks (`E-03`).
4. Run the whole-Set targeted and full `pytest` (`>= 78%` coverage), three-platform `mypy`, isolated lazy-import, and wheel-packaging verification suite (`E-04`).

## Deferred / out of scope (with reason)

- Updating `CHANGELOG.md` or bumping package versions is excluded from feature IPDs and belongs to release preparation (`/release-notes`).
  - Carrier-Declined: Release notes and version bumps happen at release time, not inside feature IPDs.
- Adding a new standalone runnable file under `examples/` is excluded because `examples/12_external_file_provenance.py` already demonstrates external file registration and `r5ywsa` does not request a new example script.
  - Carrier-Declined: Not requested by backlog item `r5ywsa`.

## Scope check

- Over-scope: none. Every edit synchronizes documentation directly affected by Set `wave2-prov`, and `E-04` runs the required whole-Set validation suite.
- Under-scope: none. Every affected reference document (including `docs/cli.md` for `file_provenance_sampled_only` and preflight verification) and every repository CI gate is covered.

## Required tests / validation

Run during `E-03` and `E-04`:
1. Added-line Unicode em/en dash check across all six edited documentation files:
   `python3 -c "import subprocess; diff = subprocess.check_output(['git', 'diff', '-U0', '--', 'docs/configuration.md', 'docs/api.md', 'docs/cli.md', 'docs/manifest.md', 'docs/architecture.md', 'docs/functional_spec.md'], text=True); bad = [l for l in diff.splitlines() if l.startswith('+') and not l.startswith('+++') and ('\u2014' in l or '\u2013' in l)]; assert not bad, f'Found em/en dashes: {bad}'; print('DASH_CHECK_OK')"`
2. Path-leak check:
   `python3 scripts/sanitize_paths.py --check --all`
3. Targeted Set `wave2-prov` and downstream regression suites:
   `python3 -m pytest tests/test_sample_hash.py tests/test_dir_fingerprint.py tests/test_sample_hash_and_dir_consumers.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_manifest_schema.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_checks_commands.py tests/test_diagnostics_seams.py tests/test_methods_multi.py tests/test_reports.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py -v`
4. Full repository test suite with coverage gate:
   `python3 -m pytest tests/ -m "not slow" --cov=src --cov-report=term-missing --cov-fail-under=78` (plus `-p randomly` when `pytest-randomly` is installed)
5. Three-platform static type checking:
   `python3 -m mypy --platform linux && python3 -m mypy --platform win32 && python3 -m mypy --platform darwin`
6. Isolated fresh-subprocess host-path lazy-import check:
   `python3 -c "import os, subprocess, sys, tempfile; td = tempfile.TemporaryDirectory(); env = {k: v for k, v in os.environ.items() if not k.startswith('PUBRUN_')}; env['PYTHONPATH'] = 'src'; env['PUBRUN_OUTPUT_DIR'] = td.name; code = \"import pubrun, sys; pubrun.stop(); bad = [m for m in ('pubrun.capture.file_io', 'pubrun.capture.dir_fingerprint') if m in sys.modules]; assert not bad, bad; print('ISOLATED_OK')\"; out = subprocess.check_output([sys.executable, '-c', code], env=env, text=True); td.cleanup(); print(out.strip())"`
7. Wheel-inclusion verification:
   - Offline `pyproject.toml` wheel-path check (always run):
     `python3 -c "from pathlib import Path; text = Path('pyproject.toml').read_text(encoding='utf-8'); assert 'packages = [\"src/pubrun\"]' in text; missing = [p for p in ('src/pubrun/capture/dir_fingerprint.py', 'src/pubrun/capture/file_io.py', 'src/pubrun/resources/default.toml') if not Path(p).is_file()]; assert not missing, missing; print('WHEEL_PATH_OK')"`
   - Live wheel build and listing check when `hatchling` or network build isolation is available (using a temporary directory removed in `finally`, verifying `pubrun/capture/dir_fingerprint.py`, `pubrun/capture/file_io.py`, and `pubrun/resources/default.toml` via `python3 -m zipfile -l <whl>`).

## Spec / documentation sync

This plan performs the documentation synchronization for Set `wave2-prov` across `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md`.

## Open questions

None. All documented behavior is grounded in the executed code from `b1wbi4`, `x7p3mx`, and `i31cy8`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `git diff docs/configuration.md docs/api.md docs/cli.md` confirming all new `[capture.file_io]` keys, defaults, `sample_hash` level, `on_over_budget`, `verify_digest=True` sampled/directory rules, `dir_fingerprint_v1` directory registration, `file_provenance_sampled_only` (six `file_provenance_*` codes in `docs/api.md` and updated `INFO` list in `docs/cli.md`), and preflight verification documentation match `src/pubrun/resources/default.toml`, `src/pubrun/capture/file_io.py`, and `src/pubrun/report/reproducibility.py`.
  - Observed evidence:
    - `git diff -U1 docs/configuration.md docs/api.md docs/cli.md` (+114/-49 lines):
      ```diff
      diff --git a/docs/api.md b/docs/api.md
      index 9292c9f..361003e 100644
      --- a/docs/api.md
      +++ b/docs/api.md
      @@ -365,3 +365,4 @@ the ones before it):
       | `realpath` | + the symlink-resolved canonical path | higher - walks every path component; **noticeably costlier on NFS/Lustre** |
      -| `hash` | + SHA-256 of the file contents | highest - reads every byte |
      +| `sample_hash` | + deterministic 3x1 MiB sampled digest (`sampled_3x1mib_v1`, stored in `digest` with `sha256 = null`) for regular files and bounded `mtime`-free directory fingerprint (`dir_fingerprint_v1`) for registered directories | bounded - reads at most 3 MiB per regular file |
      +| `hash` | + full-file digest of file contents (default `sha256`) and bounded `mtime`-free directory fingerprint (`dir_fingerprint_v1`) for registered directories | highest - reads every byte of regular files |

      @@ -378,9 +379,13 @@ with pubrun.open("results/output.json", "w") as f:
       > **Changed in 1.4.0:** the default level is now `stat` (metadata only). Previously
      -> `pubrun.open()` always computed a SHA-256 hash. To restore content hashing, set
      +> `pubrun.open()` always computed a SHA-256 hash. To restore full-file content hashing, set
       > `[capture.file_io].level = "hash"` (or `capture={"file_io": {"level": "hash"}}` at
      -> `pubrun.start(...)`). The `data_files` record shape is unchanged; `sha256` is `null`
      -> unless the level is `hash`. Hashing is also skipped for files larger than
      -> `[capture.file_io].max_hash_bytes` (0 = no cap).
      +> `pubrun.start(...)`). Use `level = "sample_hash"` for bounded sampled digests and
      +> directory fingerprints (`sha256` stays `null` and the digest is stored in `digest`). At
      +> `level = "hash"`, files larger than `[capture.file_io].max_hash_bytes` (`0` = no cap) or
      +> exceeding full-file `max_total_hash_bytes` are skipped as `over_budget` by default
      +> (`on_over_budget = "skip"`), or downgrade to `sampled_3x1mib_v1` when
      +> `on_over_budget = "sample_hash"` is configured and the bounded sample fits within the
      +> run-wide byte and time caps.

      -#### How `pubrun.open()` hashes: streaming versus fallback
      +#### How `pubrun.open()` hashes: streaming, fallback, and `sampled_3x1mib_v1`

      @@ -399,3 +404,13 @@ already reads, so hashing costs no extra I/O:

      -Either way the digest describes the on-disk bytes, never a guess from a partial stream.
      +Either way, a full-file digest describes the on-disk bytes, never a guess from a partial stream.
      +
      +At `level = "sample_hash"` (or at `level = "hash"` when `on_over_budget = "sample_hash"`
      +downgrades an over-budget regular file that still fits within run-wide
      +`max_total_hash_bytes` and `max_total_hash_seconds`), pubrun computes a deterministic
      +`sampled_3x1mib_v1` digest after verifying file identity:
      +
      +- Files up to 3 mebibytes (MiB) are read in a single window covering the full file (`[(0, size_bytes)]`).
      +- Files larger than 3 MiB are read in three non-overlapping 1 MiB windows at the head, middle, and tail (at most 3 MiB read per file).
      +- The digest uses domain-separated SHA-256 framing over the file size and each window's offset, length, and bytes.
      +- Records carry `hash_status = "sampled"`, `evidence_strength = "sampled_content"`, `digest = {"algorithm": "sampled_3x1mib_v1", "value": "..."}`, and `sha256 = null` (sampled digests never populate the full-file `sha256` field).

      @@ -405,8 +420,9 @@ pubrun compares the open-fd `fstat` identity (device, inode, size, mtime) taken
       with the one taken just before close. If a file read through `pubrun.open()` changed in
      -between, the record has `change_detected = true`, `change_details`, and, at `hash`,
      -`hash_status = "file_changed"` with `evidence_strength = "changed_unverified"` and no
      -digest. A fallback hash also re-checks identity around the re-read. These checks narrow
      -but cannot close every race: a writer that restores size and mtime exactly, a change on a
      -filesystem with coarse timestamps, or a change after pubrun's last observation is not
      -detectable. Treat `verified_content` as "these were the bytes at observation time".
      +between, the record has `change_detected = true`, `change_details`, and, at `sample_hash`
      +or `hash`, `hash_status = "file_changed"` with `evidence_strength = "changed_unverified"`
      +and no digest. A fallback or sampled hash also re-checks identity around the read. These
      +checks narrow but cannot close every race: a writer that restores size and mtime exactly,
      +a change on a filesystem with coarse timestamps, or a change after pubrun's last
      +observation is not detectable. Treat `verified_content` as "these were the bytes at
      +observation time".

      @@ -414,10 +430,10 @@ detectable. Treat `verified_content` as "these were the bytes at observation tim

      -Records provenance for a file that your code, or a library you cannot modify (pandas,
      -PyArrow, NumPy, a C extension), reads or writes itself. It does **not** wrap or patch any
      -reader or writer and does not patch `builtins.open`. The record goes into
      -`data_files.inputs`, `data_files.outputs`, or `data_files.mixed` by `role`.
      +Records provenance for a file or directory dataset that your code, or a library you cannot
      +modify (pandas, PyArrow, NumPy, Zarr, a C extension), reads or writes itself. It does
      +**not** wrap or patch any reader or writer and does not patch `builtins.open`. The record
      +goes into `data_files.inputs`, `data_files.outputs`, or `data_files.mixed` by `role`.

       *   **Arguments**:
      -    *   `path`: local path (`str` or `os.PathLike`). Remote object-store URIs (for
      -        example `s3://...`) are recorded as `entry_type = "unsupported_remote_uri"`
      +    *   `path`: local file or directory path (`str` or `os.PathLike`). Remote object-store
      +        URIs (for example `s3://...`) are recorded as `entry_type = "unsupported_remote_uri"`
               without network access.
      @@ -429,8 +445,17 @@ reader or writer and does not patch `builtins.open`. The record goes into
               pubrun did not read the bytes.
      -    *   `verify_digest`: if `True`, pubrun hashes the file and compares.
      -        A match gives `verified_content` and `caller_digest.verified = true`; a mismatch
      -        gives `hash_status = "failed"`, `hash_status_detail = "caller_digest_mismatch"`.
      +    *   `verify_digest`: if `True`, pubrun computes the on-disk digest and compares it with
      +        `digest`. For full-file algorithms (`sha256`, `sha512`, `sha1`, `md5`), a match
      +        gives `hash_status = "completed"`, `evidence_strength = "verified_content"`, and
      +        `caller_digest.verified = true`. For `digest_algorithm = "sampled_3x1mib_v1"` (on a
      +        regular file) or `digest_algorithm = "dir_fingerprint_v1"` (on a directory, when
      +        directory fingerprinting is enabled), a match gives `hash_status = "sampled"`,
      +        `evidence_strength = "sampled_content"`, `sha256 = null`, and
      +        `caller_digest.verified = true`; this works at any `[capture.file_io].level`,
      +        including default `stat`. A mismatch gives `hash_status = "failed"`,
      +        `hash_status_detail = "caller_digest_mismatch"`, and
      +        `caller_digest.verified = false`.
           *   `level`: per-call override of `[capture.file_io].level`.
      -    *   `defer`: for outputs, record a `pending` entry now and inspect the file later
      -        (on a post-creation registration or at run finalization).
      +    *   `defer`: for outputs (including deferred output directories), record a `pending`
      +        entry now and inspect the path later (on a post-creation registration or at run
      +        finalization).
           *   `metadata`: optional JSON-serializable dict stored on the record.
      @@ -442,3 +467,3 @@ reader or writer and does not patch `builtins.open`. The record goes into

      -Registering an output that does not exist yet is allowed and records
      +Registering an output file or directory that does not exist yet is allowed and records
       `registered_before_creation = true` with `hash_status = "pending"`; the entry is completed
      @@ -446,2 +471,19 @@ automatically when the run finalizes (`observation_time = "at_finalization"`).

      +#### Registering directory datasets (`dir_fingerprint_v1`)
      +
      +`pubrun.register_input()`, `pubrun.register_output()` (including deferred outputs created
      +later in the run), and `pubrun.register_file()` accept directory paths such as
      +Hive-partitioned Parquet tables (`hive_parquet`), Parquet directories (`parquet`), Zarr v2
      +and v3 stores (`zarr`), Apache Arrow IPC/Feather directories (`arrow`), and general
      +directories (`directory`). At `level = "sample_hash"` or `level = "hash"` (when
      +`[capture.file_io].directory_fingerprint = true` and `dir_max_entries > 0`), pubrun
      +computes a bounded `dir_fingerprint_v1` digest and attaches a `directory_fingerprint`
      +summary to the record (with `hash_status = "sampled"`,
      +`evidence_strength = "sampled_content"`, and `sha256 = null`).
      +
      +`dir_fingerprint_v1` hashes canonical relative paths, entry types, file sizes, symlink
      +targets (without following symlinks), and bounded `sampled_3x1mib_v1` digests of selected
      +files. It intentionally excludes `mtime_ns`, inode, device, permissions, ownership, and
      +absolute root paths so identical dataset copies match across machines and mount points.
      +
       ### `pubrun.register_input(path, *, label=None, digest=None, ...)` / `pubrun.register_output(path, *, label=None, digest=None, ..., defer=False)`
      @@ -559,13 +601,16 @@ different-host finding.
       With `preflight=True`, it also compares recorded evidence with the current machine. That
      -comparison is read-only and offline: it reads files (for digests, inputs up to 100 MiB by
      -default) and runs local `git` queries relative to `cwd`, but it never runs the recorded
      -command, installs or fetches anything, or changes files, environment variables, or random
      -seeds. `check_hashes=False` skips file digests. The function never raises on malformed input;
      -it reports what it could not evaluate.
      -
      -`assess_run()` itself reports the five `file_provenance_*` finding codes
      -(`file_provenance_changed`, `file_provenance_hash_failed`, `file_provenance_over_budget`,
      -`file_provenance_asserted_only`, and `file_provenance_unverified_paths`) in the
      -`inputs_outputs` category. `pubrun inspect --json` calls the same assessment function, so
      -both return the same findings for the same inputs.
      +comparison is read-only and offline: it reads files (for full-file digests, inputs up to
      +100 MiB by default; `sampled_3x1mib_v1` inputs are verified regardless of `max_hash_bytes`
      +because each check reads at most 3 MiB, and `dir_fingerprint_v1` directories are verified
      +locally using their recorded `directory_fingerprint.bounds`) and runs local `git` queries
      +relative to `cwd`, but it never runs the recorded command, installs or fetches anything, or
      +changes files, environment variables, or random seeds. `check_hashes=False` skips file and
      +directory digests. The function never raises on malformed input; it reports what it could
      +not evaluate.
      +
      +`assess_run()` itself reports the six `file_provenance_*` finding codes
      +(`file_provenance_changed`, `file_provenance_hash_failed`, `file_provenance_sampled_only`,
      +`file_provenance_over_budget`, `file_provenance_asserted_only`, and
      +`file_provenance_unverified_paths`) in the `inputs_outputs` category. `pubrun inspect --json`
      +calls the same assessment function, so both return the same findings for the same inputs.

      diff --git a/docs/cli.md b/docs/cli.md
      index 6e2aa8c..4c9ea0b 100644
      --- a/docs/cli.md
      +++ b/docs/cli.md
      @@ -264,9 +264,13 @@ verified.
       It checks Python version and implementation, platform, recorded package versions, source
      -state (Git commit, dirty tree, script digest), accessible input files (existence, size, and
      -digest when one was recorded), the working directory, and command redaction. Each check is
      -`match`, `mismatch`, `portability_diff` (an expected difference such as a different hostname
      -or a newer Python patch release), `unknown`, or `not_checked`. Preflight is read-only and
      -offline: it never runs the recorded command, never installs or fetches anything, never
      -contacts the network, and never changes files, environment variables, or random seeds. It
      -only reads files and runs local `git` queries.
      +state (Git commit, dirty tree, script digest), accessible input files and directories
      +(existence, size, and digest when one was recorded), the working directory, and command
      +redaction. Both `pubrun inspect --preflight` and `pubrun rerun --preflight` share this
      +comparison and verify `sampled_3x1mib_v1` files (even when larger than `max_hash_bytes`,
      +because sampling reads at most 3 MiB) and `dir_fingerprint_v1` directory copies locally
      +using their recorded `directory_fingerprint.bounds`. Each check is `match`, `mismatch`,
      +`portability_diff` (an expected difference such as a different hostname or a newer Python
      +patch release), `unknown`, or `not_checked`. Preflight is read-only and offline: it never
      +runs the recorded command, never installs or fetches anything, never contacts the network,
      +and never changes files, environment variables, or random seeds. It only reads files and
      +runs local `git` queries.

      @@ -322,3 +326,3 @@ unchanged script modification time does not prove the dependencies matched. See
       - **`WARN` findings (fail `--strict`):** `file_provenance_changed` (a tracked file changed between access and hashing) and `file_provenance_hash_failed` (content hashing failed, a target was unavailable, or a verified caller-supplied digest did not match).
      -- **`INFO` findings (do not fail `--strict`):** `no_file_provenance` (no files were recorded), `file_provenance_unverified_paths` (files recorded by path/stat metadata only or pending outputs without content hashes), `file_provenance_asserted_only` (caller-asserted digests not independently verified by pubrun), and `file_provenance_over_budget` (files skipped because hashing size or time budgets were exceeded).
      +- **`INFO` findings (do not fail `--strict`):** `no_file_provenance` (no files were recorded), `file_provenance_sampled_only` (tracked files or directory datasets used bounded sampled digests (`sampled_3x1mib_v1`) or directory fingerprints (`dir_fingerprint_v1`) instead of full-file byte-for-byte hashes), `file_provenance_unverified_paths` (files recorded by path/stat metadata only or pending outputs without content hashes), `file_provenance_asserted_only` (caller-asserted digests not independently verified by pubrun), and `file_provenance_over_budget` (files skipped because hashing size or time budgets were exceeded).

      @@ -614,3 +618,3 @@ pubrun methods [RUN_DIR] [--dir PATH] [--format markdown|latex] [--all] [-n N] [
       - If the manifest references a `meta_ref`, the parent context is hydrated before generating the output.
      -- When a run (or aggregated `--all` set) records tracked `data_files`, `methods` adds a concise file-provenance evidence breakdown that distinguishes independently verified content digests from caller-asserted digests, path or stat-only identifications, over-budget skips, pending outputs, and changed or failed hashes. When no `data_files` are recorded, the output is unchanged.
      +- When a run (or aggregated `--all` set) records tracked `data_files`, `methods` adds a concise file-provenance evidence breakdown that distinguishes independently verified full-file content digests from bounded sampled digests (`sampled_3x1mib_v1`) and directory fingerprints (`dir_fingerprint_v1`), caller-asserted digests, path or stat-only identifications, over-budget skips, pending outputs, and changed or failed hashes. When no `data_files` are recorded, the output is unchanged.

      @@ -663,3 +667,3 @@ pubrun show config [--all] | show run config [<id>] [--dir PATH] [--all] | show
       | `--standard` | Hardware, Git, Python, dependency summary, and `Data Files` evidence-category counts when tracked files exist (default) |
      -| `--deep` | Full environment variables, complete package list, subprocesses, and `[ Data Files ]` per-file listing with evidence badges (`[verified]`, `[asserted]`, `[metadata-only]`, `[path-only]`, `[over-budget]`, `[pending]`, `[changed]`, `[unavailable]`, `[failed]`), abbreviated digests, and anomaly details |
      +| `--deep` | Full environment variables, complete package list, subprocesses, and `[ Data Files ]` per-file listing with evidence badges (`[verified]`, `[sampled]`, `[asserted]`, `[metadata-only]`, `[path-only]`, `[over-budget]`, `[pending]`, `[changed]`, `[unavailable]`, `[failed]`), abbreviated digests, dataset-format annotations, and anomaly details |

      diff --git a/docs/configuration.md b/docs/configuration.md
      index 97a23f8..a3d9548 100644
      --- a/docs/configuration.md
      +++ b/docs/configuration.md
      @@ -268,8 +268,15 @@ register.
       |---|---|---|---|
      -| `level` | string | `"stat"` | Progressive detail level: `none` \| `name` \| `stat` \| `realpath` \| `hash`. `stat` records size, mtime, ctime, inode and device via `fstat` on the already-open file descriptor (for `pubrun.open()`; a path `stat` for registration), plus the absolute path; it reads no file content. `realpath` adds symlink resolution (**costlier on NFS/Lustre**: walks every path component). `hash` adds a content digest (see `hash_algorithm`); `pubrun.open()` computes it from the bytes you read when it can, otherwise it re-reads the file. `none` disables recording. |
      +| `level` | string | `"stat"` | Progressive detail level: `none` \| `name` \| `stat` \| `realpath` \| `sample_hash` \| `hash`. `stat` records size, mtime, ctime, inode and device via `fstat` on the already-open file descriptor (for `pubrun.open()`; a path `stat` for registration), plus the absolute path; it reads no file content. `realpath` adds symlink resolution (**costlier on NFS/Lustre**: walks every path component). `sample_hash` resolves symlinks like `realpath` and computes a deterministic 3x1 mebibytes (MiB) sampled digest (`sampled_3x1mib_v1`, never stored in `sha256`) for regular files and a bounded `mtime`-free directory fingerprint (`dir_fingerprint_v1`) for directories. `hash` adds a full-file content digest (see `hash_algorithm`) for regular files and a bounded `mtime`-free directory fingerprint (`dir_fingerprint_v1`) for directories; `pubrun.open()` computes full-file hashes from the bytes you read when it can, otherwise it re-reads the file. `none` disables recording. |
       | `max_tracked_files` | int | `5000` | Maximum total file provenance records retained across `inputs`, `outputs`, and `mixed` per run (including pending deferred outputs). Deduplication updates and in-place pending-output upgrades still succeed at the cap; additional new files are omitted and counted in `data_files.records_truncated`. `0` disables file provenance recording (stores 0 records and skips hashing, matching `[capture.subprocesses].max_tracked_commands` and unlike `max_hash_bytes = 0`, which means no byte cap). Negative, boolean, or invalid values fall back to `5000`. |
      -| `max_hash_bytes` | int | `0` | At `level = "hash"`, do not hash a single file larger than this many bytes; the record gets `hash_status = "over_budget"` (`0` = no cap). |
      -| `max_total_hash_bytes` | int | `0` | Run-wide cap on bytes hashed across all files. Once reached, later files get `hash_status = "over_budget"` (`0` = no cap). |
      -| `max_total_hash_seconds` | float | `0.0` | Run-wide cap on time spent hashing. Once reached, later files get `hash_status = "over_budget"` (`0.0` = no cap). |
      -| `hash_algorithm` | string | `"sha256"` | Digest algorithm: `sha256`, `sha512`, `sha1`, or `md5`. An unsupported value logs a warning and falls back to `sha256`. The `sha256` record field is filled only when the algorithm is `sha256`; `digest` always names the algorithm. |
      +| `max_hash_bytes` | int | `0` | At `level = "hash"`, do not full-file hash a single regular file larger than this many bytes (`0` = no cap). When `on_over_budget = "skip"` (default), the record gets `hash_status = "over_budget"` with zero content reads; when `on_over_budget = "sample_hash"`, the file downgrades to `sampled_3x1mib_v1` if it still fits within run-wide `max_total_hash_bytes` and `max_total_hash_seconds`. |
      +| `max_total_hash_bytes` | int | `0` | At `level = "hash"` or `level = "sample_hash"`, run-wide cap on bytes hashed across all files and directories (`0` = no cap). Once reached, later files get `hash_status = "over_budget"`; at `level = "hash"` with `on_over_budget = "sample_hash"`, a file whose full size would exceed this cap downgrades to `sampled_3x1mib_v1` if its bounded sample fits within the remaining run-wide byte and time caps. |
      +| `max_total_hash_seconds` | float | `0.0` | At `level = "hash"` or `level = "sample_hash"`, run-wide cap on wall-clock seconds spent hashing (`0.0` = no cap). Once reached, later files and directories (including `on_over_budget = "sample_hash"` downgrades) get `hash_status = "over_budget"`. |
      +| `hash_algorithm` | string | `"sha256"` | Digest algorithm at `level = "hash"`: `sha256`, `sha512`, `sha1`, or `md5`. An unsupported value logs a warning and falls back to `sha256`. The `sha256` record field is filled only when a full-file `sha256` digest is observed (never for `sampled_3x1mib_v1` or `dir_fingerprint_v1`); `digest` always names the algorithm. |
      +| `on_over_budget` | string | `"skip"` | Policy at `level = "hash"` when a regular file exceeds `max_hash_bytes` or full-file `max_total_hash_bytes`: `"skip"` (default, records `hash_status = "over_budget"` with zero content reads) or `"sample_hash"` (downgrades to the deterministic 3x1 MiB `sampled_3x1mib_v1` digest when the bounded sample fits within run-wide `max_total_hash_bytes` and `max_total_hash_seconds`, leaving `sha256` as `null`). Unsupported values log a warning and fall back to `"skip"`. |
      +| `directory_fingerprint` | bool | `true` | Enable bounded, `mtime`-free directory and dataset fingerprinting (`dir_fingerprint_v1`) for directory targets registered at `level = "sample_hash"` or `level = "hash"`. Set to `false` to record directories with `hash_status = "unavailable"`. |
      +| `dir_max_entries` | int | `10000` | Maximum filesystem entries visited during a single directory fingerprint walk. Set to `0` to disable directory fingerprinting. |
      +| `dir_max_depth` | int | `16` | Maximum traversal depth below the registered directory root (depth `0`). |
      +| `dir_max_content_files` | int | `64` | Maximum regular files content-sampled with `sampled_3x1mib_v1` per directory fingerprint. Set to `0` to hash directory structure only (relative paths and sizes, without reading file contents). |
      +| `dir_max_hash_bytes` | int | `67108864` | Maximum total content bytes hashed across sampled files within one directory fingerprint (`64 MiB` default; `0` = unlimited). |
      +| `dir_max_seconds` | float | `5.0` | Maximum wall-clock seconds spent fingerprinting a single directory (`0.0` = unlimited). |

      @@ -278,4 +285,7 @@ Budget use is reported per run in the manifest's `data_files.hashing_summary`.
       > **Changed in 1.4.0:** the default level is `stat` (metadata only). Previously
      -> `pubrun.open()` always hashed; set `level = "hash"` to restore that. A recorded hash
      -> always describes the on-disk bytes, whether it came from the read stream or a re-read.
      +> `pubrun.open()` always hashed; set `level = "hash"` for full-file digests or
      +> `level = "sample_hash"` for bounded sampled digests and directory fingerprints. A
      +> recorded full-file hash always describes the on-disk bytes, whether it came from the read
      +> stream or a re-read, while `sampled_3x1mib_v1` and `dir_fingerprint_v1` are stored only
      +> in `digest` (leaving `sha256` as `null`).
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `git diff docs/manifest.md docs/architecture.md docs/functional_spec.md` confirming `hash_status = "sampled"`, `evidence_strength = "sampled_content"`, `sampled_windows`, full `directory_fingerprint` field breakdown, `hashing_summary` additions, `dir_fingerprint.py` in `## 21. System Components`, updated Section 5.1/11.16/14.1 functional-spec summaries, and preflight support match `schemas/manifest.schema.json` and implemented code.
  - Observed evidence:
    - `git diff -U1 docs/manifest.md docs/architecture.md docs/functional_spec.md` (+45/-21 lines):
      ```diff
      diff --git a/docs/architecture.md b/docs/architecture.md
      index fba8e33..78b69d5 100644
      --- a/docs/architecture.md
      +++ b/docs/architecture.md
      @@ -172,3 +172,3 @@ Each capture category is a modular sub-engine responsible for one section of the
       | Inputs | `invocation.inputs` | `enabled = true/false` |
      -| File I/O | `data_files` | `[capture.file_io].level`: `none`, `name`, `stat` (default), `realpath`, `hash` |
      +| File I/O | `data_files` | `[capture.file_io].level`: `none`, `name`, `stat` (default), `realpath`, `sample_hash`, `hash` |
       | Profiling | none (writes `profile-<phase>.prof` files and `profile_saved` events) | `[capture.profiling].enabled` with backend `cprofile` or `yappi` |
      @@ -338,2 +338,4 @@ The execution engine is divided into these key systems:
       - **Scheduler Metadata Capture** (`capture/scheduler.py`): Standard-library-only, zero-subprocess environment capture of Slurm job/array identifiers into `.pubrun.lock` and optional `manifest["scheduler"]`.
      +- **File Provenance Engine** (`src/pubrun/capture/file_io.py`): Lazily loaded Python standard-library-only capture module (never loaded on `import pubrun`) implementing `pubrun.open()`, `register_file()` / `register_input()` / `register_output()`, `FileIoBudgetTracker`, full-file streaming/fallback hashing, and deterministic 3x1 MiB `sampled_3x1mib_v1` hashing with `on_over_budget = "sample_hash"` downgrade.
      +- **Directory Fingerprinting Engine** (`src/pubrun/capture/dir_fingerprint.py`): Lazily loaded Python standard-library-only capture module (never loaded on `import pubrun`) implementing bounded, `mtime`-free `dir_fingerprint_v1` directory and dataset fingerprinting across Hive Parquet, Parquet, Zarr (v2/v3), Apache Arrow, and general directories.
       - **Diff Engine Package** (`analysis/`): Implements structural manifest diffing (`analysis/diff.py`), inline/table rendering (`analysis/render.py`), and regression delta analyzers (`analysis/regression.py`: phase timing from `events.jsonl`, path-keyed semantic `data_files`, resource/node contention, and opt-in read-only `--git-diff`; CLI/analysis-only and never imported on `import pubrun`).
      diff --git a/docs/functional_spec.md b/docs/functional_spec.md
      index 1640c3d..d9cce4b 100644
      --- a/docs/functional_spec.md
      +++ b/docs/functional_spec.md
      @@ -219,3 +219,3 @@ Each category corresponds to a modular capture engine and a top-level manifest s
       | Filesystem | `filesystem` | None | Always captured |
      -| Data files | `data_files` | `[capture.file_io]` | `none`, `name`, `stat`, `realpath`, `hash` |
      +| Data files | `data_files` | `[capture.file_io]` | `none`, `name`, `stat`, `realpath`, `sample_hash`, `hash` |
       | Import provenance | `pubrun_imports` | `[imports]` | Always captured |
      @@ -644,3 +644,3 @@ pubrun inspect [RUN_DIR] [--dir PATH] [--last-failed] [-v|--show-suggestions] [-

      -- Read-only and offline: evaluates recorded network filesystems, capture completeness, parent-snapshot checks, and optional `--preflight` comparisons against the current host.
      +- Read-only and offline: evaluates recorded network filesystems, capture completeness, file provenance (including `file_provenance_sampled_only` at `INFO` severity when tracked files or directory datasets use bounded `sampled_3x1mib_v1` digests or `dir_fingerprint_v1` directory fingerprints instead of full-file hashes), parent-snapshot checks, and optional `--preflight` comparisons against the current host. Both `pubrun inspect --preflight` and `pubrun rerun --preflight` verify `sampled_3x1mib_v1` inputs regardless of `max_hash_bytes` (reading at most 3 MiB) and locally verify `dir_fingerprint_v1` directory copies using their recorded `directory_fingerprint.bounds`.
       - For failed, crashed, interrupted, broken-pipe, or non-zero-exit runs (finalized manifests or dead-PID/corrupt lock-only crashed runs), ranks candidate root causes across `gpu_oom`, `host_oom`, `disk_space_or_quota`, `timeout`, `signal_abort`, `network_iowait` (marking `system_iowait_pct` as node-wide and indicative only), plus `python_exception` and `unknown_crash` fallbacks. Live `running` lock-only runs continue to exit 1 without being misdiagnosed as crashed.
      @@ -783,8 +783,8 @@ Replay is **advisory, not guaranteed**. Environment differences between the orig
       | `print(*args, **kwargs)` | Returns `None` | Calls the builtin `print()` and appends the text to `stdout.log`, skipping direct append when `file=` is not `sys.stdout`, inside `pubrun.paused()`, or when the run's active console tee on `sys.stdout` already records stdout (`src/pubrun/core.py::_should_log_pubrun_print`). |
      -| `open(file, mode="r", **kwargs)` | Returns a file object | Wraps `builtins.open()` for that one file and records a `data_files` entry at `[capture.file_io].level`. Never patches the global `open()`. At `hash`, a sequential binary read or write is hashed as it streams; otherwise the file is re-read at close. |
      +| `open(file, mode="r", **kwargs)` | Returns a file object | Wraps `builtins.open()` for that one file and records a `data_files` entry at `[capture.file_io].level`. Never patches the global `open()`. At `sample_hash`, computes a deterministic 3x1 MiB `sampled_3x1mib_v1` digest (leaving `sha256 = null`). At `hash`, a sequential binary read or write is hashed as it streams and other modes re-read at close; when `on_over_budget = "sample_hash"` is configured, over-budget regular files within run-wide caps downgrade to `sampled_3x1mib_v1` instead of skipping as `over_budget`. |
       | `subprocess.run(...)` / `subprocess.Popen(...)` | As `subprocess` | Explicit subprocess wrappers that record argv, timing, and exit code without the global spy. |
       | `popen(cmd, mode="r", bufsize=-1)` | As `os.popen` | Tracked `os.popen()` replacement. |
      -| `register_file(path, role="input", *, label, digest, digest_algorithm, level, verify_digest, defer, metadata)` | Returns `dict \| None` | Records an external file read or written by other code (for example a library) into `data_files.inputs`, `outputs`, or `mixed` without wrapping its I/O. Accepts `role="input" \| "output" \| "input_output"` (`"input_output"` records into `data_files.mixed`). A caller digest is recorded as asserted unless `verify_digest=True`. Outputs may be registered before they exist and are completed at finalization. Subject to `[events].on_inactive_annotate` when no run is active; returns `None` with no active run or at level `none`. |
      -| `register_input(path, ...)` | Returns `dict \| None` | `register_file(path, role="input", ...)`. Subject to `[events].on_inactive_annotate` when no run is active. |
      -| `register_output(path, ..., defer=False)` | Returns `dict \| None` | `register_file(path, role="output", ...)`. Subject to `[events].on_inactive_annotate` when no run is active. |
      +| `register_file(path, role="input", *, label, digest, digest_algorithm, level, verify_digest, defer, metadata)` | Returns `dict \| None` | Records an external file or directory dataset read or written by other code (for example a library) into `data_files.inputs`, `outputs`, or `mixed` without wrapping its I/O. Accepts `role="input" \| "output" \| "input_output"` (`"input_output"` records into `data_files.mixed`). At `sample_hash` or `hash`, regular files use `sampled_3x1mib_v1` or full-file hashing (with `on_over_budget = "sample_hash"` downgrade), and directories use bounded `mtime`-free `dir_fingerprint_v1` (Hive Parquet, Parquet, Zarr v2/v3, Apache Arrow, and general directories; `sha256 = null`). A caller digest is recorded as asserted unless `verify_digest=True` (which supports full-file hashes as well as `sampled_3x1mib_v1` and `dir_fingerprint_v1`). Outputs (including output directories) may be registered before they exist and are completed at finalization. Subject to `[events].on_inactive_annotate` when no run is active; returns `None` with no active run or at level `none`. |
      +| `register_input(path, ...)` | Returns `dict \| None` | `register_file(path, role="input", ...)`, supporting both files and directory datasets. Subject to `[events].on_inactive_annotate` when no run is active. |
      +| `register_output(path, ..., defer=False)` | Returns `dict \| None` | `register_file(path, role="output", ...)`, supporting both files and directory datasets (including deferred outputs). Subject to `[events].on_inactive_annotate` when no run is active. |

      diff --git a/docs/manifest.md b/docs/manifest.md
      index c25f5b6..6adac29 100644
      --- a/docs/manifest.md
      +++ b/docs/manifest.md
      @@ -471,3 +471,3 @@ not listed here.
       | `records_truncated` | int \| absent | Number of additional file provenance records omitted after `[capture.file_io].max_tracked_files` was reached. Present only when greater than `0`. |
      -| `hashing_summary` | object \| null | Run-wide hashing budget and outcome counters: `max_hash_bytes`, `max_total_hash_bytes`, `max_total_hash_seconds`, `hash_algorithm`, `total_bytes_hashed`, `total_hash_seconds`, `files_hashed`, `files_skipped_over_budget`, `files_changed`, `files_failed`. Present once the run has used its hashing budget (for example a file handled at `hash` level); otherwise absent. |
      +| `hashing_summary` | object \| null | Run-wide hashing budget and outcome counters: `max_hash_bytes`, `max_total_hash_bytes`, `max_total_hash_seconds`, `hash_algorithm`, `on_over_budget`, `total_bytes_hashed`, `total_hash_seconds`, `files_hashed`, `files_sampled`, `directories_fingerprinted`, `files_skipped_over_budget`, `files_changed`, `files_failed`. Present whenever the run uses its hashing budget (including `hash`, `sample_hash`, verified caller digests, and directory fingerprinting); otherwise absent. |

      @@ -478,4 +478,9 @@ path as given; `stat` and above add the absolute path and `fstat`/`stat` metadat
       (`size_bytes`, `mtime`, `ctime`, `mtime_ns`, `inode`, `device`); `realpath` and above add
      -`realpath`, `is_symlink`, and `symlink_target`; `hash` adds a content digest. `sha256` is
      -present at every level but is `null` unless a SHA-256 digest was observed.
      +`realpath`, `is_symlink`, and `symlink_target`; `sample_hash` adds a bounded deterministic
      +sampled digest (`sampled_3x1mib_v1`) for regular files and a bounded `mtime`-free directory
      +fingerprint (`dir_fingerprint_v1`) for directories; `hash` adds a full-file content digest
      +for regular files (or downgrades to `sampled_3x1mib_v1` when over budget with
      +`on_over_budget = "sample_hash"`) and `dir_fingerprint_v1` for directories. `sha256` is
      +present at every level, but is strictly `null` unless a full-file SHA-256 digest was
      +observed: `sampled_3x1mib_v1` and `dir_fingerprint_v1` never populate `sha256`.

      @@ -490,9 +495,9 @@ present at every level but is `null` unless a SHA-256 digest was observed.
       | `entry_type` | string \| null | `file` \| `directory` \| `symlink` \| `special` \| `missing` \| `unsupported_remote_uri`. |
      -| `hash_status` | string \| null | `completed` (digest observed by pubrun) \| `disabled` (level below `hash`) \| `over_budget` \| `unavailable` (missing file, directory, remote URI) \| `failed` (read error or `caller_digest_mismatch`) \| `file_changed` (changed while observed) \| `asserted` (caller-supplied digest, not read) \| `pending` (output registered before creation). |
      -| `hash_status_detail` | string \| null | Human-readable reason for a non-`completed` status. |
      -| `hash_algorithm` | string \| null | Algorithm of `digest`, or `null` when there is none. |
      -| `digest` | object \| null | `{algorithm, value}` of the digest pubrun observed, or of an asserted digest when `hash_status = "asserted"`. |
      +| `hash_status` | string \| null | `completed` (full-file digest observed by pubrun) \| `sampled` (bounded `sampled_3x1mib_v1` file digest or `dir_fingerprint_v1` directory fingerprint observed by pubrun) \| `disabled` (level below `sample_hash`) \| `over_budget` \| `unavailable` (missing file, remote URI, special file, or a directory when directory fingerprinting is disabled or passed to a single-file hash primitive) \| `failed` (read error or `caller_digest_mismatch`) \| `file_changed` (changed while observed) \| `asserted` (caller-supplied digest, not read) \| `pending` (output registered before creation). |
      +| `hash_status_detail` | string \| null | Human-readable reason for a non-`completed` status (including over-budget downgrade notes when `on_over_budget = "sample_hash"` downgrades a file at `level = "hash"`). |
      +| `hash_algorithm` | string \| null | Algorithm of `digest` (for example `sha256`, `sampled_3x1mib_v1`, or `dir_fingerprint_v1`), or `null` when there is none. |
      +| `digest` | object \| null | `{algorithm, value}` of the digest pubrun observed (full-file, `sampled_3x1mib_v1`, or `dir_fingerprint_v1`), or of an asserted digest when `hash_status = "asserted"`. For `sampled_3x1mib_v1` and `dir_fingerprint_v1`, `sha256` is always `null`. |
       | `caller_digest` | object \| null | `{algorithm, value, verified}` as supplied by the caller. `verified` is `true`/`false` after `verify_digest=True`, else `null`. |
      -| `evidence_source` | string \| null | `observed` (pubrun looked at the file) \| `asserted` (taken from the caller) \| `none`. |
      -| `evidence_strength` | string \| null | `verified_content` \| `asserted_content` \| `metadata_only` \| `path_only` \| `changed_unverified` \| `unavailable`. Read this before trusting a digest. |
      +| `evidence_source` | string \| null | `observed` (pubrun looked at the file or directory) \| `asserted` (taken from the caller) \| `none`. |
      +| `evidence_strength` | string \| null | `verified_content` \| `sampled_content` \| `asserted_content` \| `metadata_only` \| `path_only` \| `changed_unverified` \| `unavailable`. Read this before trusting a digest. |
       | `observation_time` | string \| null | When the evidence was gathered: `during_stream` \| `at_close` \| `at_registration` \| `at_finalization` \| `caller_supplied` \| `not_observed`. |
      @@ -501,3 +506,4 @@ present at every level but is `null` unless a SHA-256 digest was observed.
       | `access_observations` | object \| null | `pubrun.open()` only: `bytes_read`, `bytes_written`, `read_calls`, `write_calls`, `seek_used`, `truncate_used`, `eof_reached`, `raw_or_buffer_accessed`. |
      -| `hash_stats` | object \| null | `bytes_hashed`, `extra_read_bytes` (bytes pubrun read beyond what the caller read; `0` for a streamed digest), `hash_duration_seconds`. |
      +| `hash_stats` | object \| null | `bytes_hashed`, `extra_read_bytes` (bytes pubrun read beyond what the caller read; `0` for a streamed digest), `hash_duration_seconds`, and optional `sampled_windows` (list of `[offset, length]` byte windows read by `sampled_3x1mib_v1`). |
      +| `directory_fingerprint` | object \| null | Structured summary for `dir_fingerprint_v1` directory records (`$defs.directory_fingerprint_summary`, see below); `null` or absent for non-directory records. |
       | `registration_count` | int | Number of registrations merged into this record (>= 1). |
      @@ -508,2 +514,24 @@ present at every level but is `null` unless a SHA-256 digest was observed.

      +#### Directory fingerprint summary (`$defs.directory_fingerprint_summary`)
      +
      +Attached under `directory_fingerprint` on directory records fingerprinted with `dir_fingerprint_v1`:
      +
      +| Field | Type | Description |
      +|---|---|---|
      +| `algorithm` | string | Always `"dir_fingerprint_v1"`. |
      +| `dataset_format` | string | Detected layout: `"hive_parquet"`, `"parquet"`, `"zarr"`, `"arrow"`, or `"directory"`. |
      +| `excludes_mtime` | bool | Always `true` (confirms modification times, inodes, devices, and absolute root paths were excluded from the digest). |
      +| `file_count` | int | Regular files visited within bounds. |
      +| `dir_count` | int | Subdirectories visited within bounds. |
      +| `symlink_count` | int | Symlinks observed without following targets. |
      +| `special_count` | int | Special entries (for example FIFOs, sockets, device nodes) observed without opening. |
      +| `total_size_bytes` | int | Sum of `size_bytes` across visited regular files. |
      +| `content_sampled_files` | int | Number of regular files content-sampled with `sampled_3x1mib_v1`. |
      +| `content_bytes_hashed` | int | Total content bytes hashed across sampled files in this directory. |
      +| `max_depth_observed` | int | Maximum traversal depth observed below the directory root. |
      +| `truncated` | bool | `true` when the walk hit `dir_max_entries`, `dir_max_depth`, or `dir_max_seconds`. |
      +| `truncation_reason` | string \| null | Limit name that triggered walk truncation (for example `"dir_max_entries"`, `"dir_max_depth"`, or `"dir_max_seconds"`), or `null`. |
      +| `content_truncated` | bool | `true` when content sampling stopped early due to `dir_max_hash_bytes`, `dir_max_seconds`, or run-wide budget exhaustion. |
      +| `bounds` | object | Bounds applied during fingerprinting, used for local preflight verification: `max_entries`, `max_depth`, `max_content_files`, `max_hash_bytes`, and `max_seconds`. |
      +
       **Race limits.** Identity checks compare `fstat`/`stat` snapshots, so they narrow but
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted output of Command 1 (`DASH_CHECK_OK`) showing zero `\u2014`/`\u2013` matches across all six edited documentation diffs and pasted output of Command 2 (`python3 scripts/sanitize_paths.py --check --all`) exiting `0`.
  - Observed evidence:
    - Command 1 (added-line Unicode em/en dash check across all six edited docs, exit `0`):
      ```text
      DASH_CHECK_OK
      ```
    - Command 2 (`python3 scripts/sanitize_paths.py --check --all`, exit `0`):
      ```text
      (no output; exit 0)
      ```
    - Additional leak check (`aw sanitize --agent`, exit `0`):
      ```text
      {"schema":"aw.agent/v1","kind":"result","cmd":"check-local-leaks","outcome":"clean","exit":0,"verified":true,"complete":true,"checked":1198,"findings":0,"evidence":["leak-scan"],"next":null}
      ```
    - Programmatic documentation-to-code parity cross-check against `src/pubrun/resources/default.toml` and `schemas/manifest.schema.json` (exit `0`):
      ```text
      DOC_PARITY_OK
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted outputs of Command 3 (all 14 targeted `wave2-prov` and downstream regression suites), Command 4 (full `pytest tests/ -m "not slow" --cov=src --cov-report=term-missing --cov-fail-under=78`, plus `-p randomly` when installed, showing coverage `>= 78%` and zero failures), Command 5 (`mypy` on `linux`, `win32`, and `darwin` exiting `0`), Command 6 (`ISOLATED_OK`), and Command 7 (`WHEEL_PATH_OK`, plus temporary-directory wheel `zipfile -l` listing confirming `pubrun/capture/dir_fingerprint.py`, `pubrun/capture/file_io.py`, and `pubrun/resources/default.toml` when `hatchling`/network build isolation is available, or a recorded offline explanation if unavailable, with no leftover build artifacts).
  - Observed evidence:
    - Command 3 (14 targeted `wave2-prov` and downstream regression suites, exit `0`):
      ```text
      python3 -m pytest tests/test_sample_hash.py tests/test_dir_fingerprint.py tests/test_sample_hash_and_dir_consumers.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_manifest_schema.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_checks_commands.py tests/test_diagnostics_seams.py tests/test_methods_multi.py tests/test_reports.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py -v
      collected 616 items
      ======================== 616 passed in 85.73s (0:01:25) ========================
      ```
    - Command 4 (full non-slow test suite with `-p randomly` and `--cov-fail-under=78`, exit `0`):
      ```text
      python3 -m pytest tests/ -m "not slow" -p randomly --cov=src --cov-report=term-missing --cov-fail-under=78
      Using --randomly-seed=3878846105
      collected 3274 items / 15 deselected / 3259 selected
      src/pubrun/capture/dir_fingerprint.py         294     33    89%
      src/pubrun/capture/file_io.py                1966    263    87%
      src/pubrun/report/diagnostics.py             1655    125    92%
      src/pubrun/report/file_evidence.py             50      0   100%
      src/pubrun/report/methods.py                  473     27    94%
      src/pubrun/report/reproducibility.py         1681    131    92%
      -------------------------------------------------------------------------
      TOTAL                                       31608   4951    84%
      Required test coverage of 78% reached. Total coverage: 84.34%
      =============== 3259 passed, 15 deselected in 629.80s (0:10:29) ================
      ```
    - Command 5 (three-platform static type checking, exit `0`):
      ```text
      python3 -m mypy --platform linux && python3 -m mypy --platform win32 && python3 -m mypy --platform darwin
      Success: no issues found in 91 source files
      Success: no issues found in 91 source files
      Success: no issues found in 91 source files
      ```
    - Command 6 (isolated fresh-subprocess host-path lazy-import check, exit `0`):
      ```text
      ISOLATED_OK
      ```
    - Command 7 (offline `pyproject.toml` wheel-path check + live isolated temporary-directory wheel build and `zipfile -l` inspection with cleanup, exit `0`):
      ```text
      WHEEL_PATH_OK
      BUILD_RC: 0
      pubrun/capture/dir_fingerprint.py              2020-02-02 00:00:00        30200
      pubrun/capture/file_io.py                      2020-02-02 00:00:00       154092
      pubrun/resources/default.toml                  2020-02-02 00:00:00        31299
      LIVE_WHEEL_OK
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions). Execute only after prerequisites `b1wbi4`, `x7p3mx`, and `i31cy8` reach `executed`.
2. **Scope fence:** Declared scope covers the six documentation paths listed in `- Scope-Paths:` (`docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`). If an additional path must be edited to complete the task correctly, make the edit and justify it via `--scope-reason` at finalization (and acknowledge any declared-but-unmodified path via `--scope-ack`); stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Prose hygiene invariant:** Zero Unicode em dashes (`\u2014`) or en dashes (`\u2013`) in any added or modified line across the six documentation files.
4. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests, type checks, or packaging checks passed without running them.
5. **Path-scoped commits:** Commit only this plan's changed files via `aw commit c80qz6 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
6. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, in a managed lane report completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize c80qz6`.
