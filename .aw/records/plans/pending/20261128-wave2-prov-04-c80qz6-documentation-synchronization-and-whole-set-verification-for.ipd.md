# IPD: Documentation synchronization and whole-Set verification for sample_hash and directory fingerprinting

- Date: 2026-11-28
- Kind: child
- Concern: After children `b1wbi4`, `x7p3mx`, and `i31cy8` implement `level = "sample_hash"`, `on_over_budget = "sample_hash"`, `sampled_3x1mib_v1`, bounded modification-time (`mtime`)-free `dir_fingerprint_v1` (Hive Parquet, Zarr, Apache Arrow, and general directories), and downstream reporting/preflight support (including `file_provenance_sampled_only`), repository documentation must match shipped behavior accurately with zero added Unicode em or en dashes, and the full Set must pass whole-repository regression, coverage, three-platform type checking, leak-sanitization, lazy-import, and wheel-packaging gates.
- Scope: Synchronize `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` with the implemented `[capture.file_io]` and downstream reporting/preflight features from `b1wbi4`, `x7p3mx`, and `i31cy8`, and execute the whole-Set verification suite for Set `wave2-prov`. Modifies no Python source or test files.
- Scope-Paths: docs/configuration.md, docs/api.md, docs/cli.md, docs/manifest.md, docs/architecture.md, docs/functional_spec.md
- Item-Dependencies: executed:b1wbi4, executed:x7p3mx, executed:i31cy8
- Status: approved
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
- Approval: 2026-11-28, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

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

- [ ] E-01 Update `docs/configuration.md`, `docs/api.md`, and `docs/cli.md` for `[capture.file_io]` sampled hashing, directory fingerprinting, and downstream assessment/preflight behavior (using zero Unicode em or en dashes in all added or edited user-facing text):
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
  - Execution state: pending

- [ ] E-02 Update `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` to reflect the updated manifest schema, evidence states, and subsystem layout (using zero Unicode em or en dashes in all added or edited user-facing text):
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
  - Execution state: pending

### Task group 2: Hygiene and whole-Set verification

- [ ] E-03 Verify prose hygiene, leak-sanitization, and documentation-to-code parity across all six documentation files:
  - Run the concrete Python Unicode em/en dash check in `## Required tests / validation` across `docs/configuration.md`, `docs/api.md`, `docs/cli.md`, `docs/manifest.md`, `docs/architecture.md`, and `docs/functional_spec.md` verifying zero added Unicode em dashes (`U+2014`) or en dashes (`U+2013`).
  - Run `python3 scripts/sanitize_paths.py --check --all` and confirm exit `0`.
  - Cross-check every documented config key, default value, enum value, finding code, and algorithm name against `src/pubrun/resources/default.toml`, `schemas/manifest.schema.json`, `src/pubrun/capture/file_io.py`, `src/pubrun/capture/dir_fingerprint.py`, and `src/pubrun/report/reproducibility.py`.
  - Depends on: E-01, E-02
  - Expected outcome: Zero em/en dashes introduced in user-facing documentation, `scripts/sanitize_paths.py --check --all` exits `0`, and zero documentation-to-code drift exists.
  - Execution state: pending

- [ ] E-04 Run the full whole-Set acceptance, coverage, three-platform type checking, isolated lazy-import, and wheel-packaging verification suite:
  - Run the targeted Set `wave2-prov` and downstream regression suite (strict superset of `b1wbi4`, `x7p3mx`, and `i31cy8`): `python3 -m pytest tests/test_sample_hash.py tests/test_dir_fingerprint.py tests/test_sample_hash_and_dir_consumers.py tests/test_file_io_provenance.py tests/test_file_registration.py tests/test_manifest_schema.py tests/test_reproducibility_assessment.py tests/test_reproducibility_preflight.py tests/test_checks_commands.py tests/test_diagnostics_seams.py tests/test_methods_multi.py tests/test_reports.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py -v`.
  - Run the full repository test suite with the Continuous Integration (CI) coverage gate: `python3 -m pytest tests/ -m "not slow" --cov=src --cov-report=term-missing --cov-fail-under=78` (also run with `-p randomly` when `pytest-randomly` is installed).
  - Run three-platform static type checking: `python3 -m mypy --platform linux`, `python3 -m mypy --platform win32`, and `python3 -m mypy --platform darwin`.
  - Run an isolated fresh-subprocess host-path lazy-import check (with `PYTHONPATH=src`, stripped `PUBRUN_*` environment, and a temporary `PUBRUN_OUTPUT_DIR` cleaned up afterward) confirming bare `import pubrun` leaves `pubrun.capture.file_io` and `pubrun.capture.dir_fingerprint` absent from `sys.modules`.
  - Verify wheel packaging: when `hatchling` is installed (or build isolation is reachable), build a wheel into a temporary directory (`python3 -m build --wheel --outdir <tmpdir> .` or `python3 -m pip wheel --no-deps --no-build-isolation -w <tmpdir> .`), inspect `python3 -m zipfile -l <whl>` to confirm `pubrun/capture/dir_fingerprint.py`, `pubrun/capture/file_io.py`, and `pubrun/resources/default.toml` are packaged, and remove `<tmpdir>`; always also run the offline `pyproject.toml` wheel-inclusion check in `## Required tests / validation` (which serves as the authoritative fallback in offline lanes without `hatchling`, recording why the live wheel build could not run).
  - Depends on: E-03
  - Expected outcome: Every targeted test, full `pytest` (`>= 78%` coverage), three-platform `mypy`, isolated lazy-import check, and wheel-packaging verification passes with exit `0`.
  - Execution state: pending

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

- [ ] V-01 validates E-01
  - Required evidence: Pasted `git diff docs/configuration.md docs/api.md docs/cli.md` confirming all new `[capture.file_io]` keys, defaults, `sample_hash` level, `on_over_budget`, `verify_digest=True` sampled/directory rules, `dir_fingerprint_v1` directory registration, `file_provenance_sampled_only` (six `file_provenance_*` codes in `docs/api.md` and updated `INFO` list in `docs/cli.md`), and preflight verification documentation match `src/pubrun/resources/default.toml`, `src/pubrun/capture/file_io.py`, and `src/pubrun/report/reproducibility.py`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `git diff docs/manifest.md docs/architecture.md docs/functional_spec.md` confirming `hash_status = "sampled"`, `evidence_strength = "sampled_content"`, `sampled_windows`, full `directory_fingerprint` field breakdown, `hashing_summary` additions, `dir_fingerprint.py` in `## 21. System Components`, updated Section 5.1/11.16/14.1 functional-spec summaries, and preflight support match `schemas/manifest.schema.json` and implemented code.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output of Command 1 (`DASH_CHECK_OK`) showing zero `\u2014`/`\u2013` matches across all six edited documentation diffs and pasted output of Command 2 (`python3 scripts/sanitize_paths.py --check --all`) exiting `0`.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted outputs of Command 3 (all 14 targeted `wave2-prov` and downstream regression suites), Command 4 (full `pytest tests/ -m "not slow" --cov=src --cov-report=term-missing --cov-fail-under=78`, plus `-p randomly` when installed, showing coverage `>= 78%` and zero failures), Command 5 (`mypy` on `linux`, `win32`, and `darwin` exiting `0`), Command 6 (`ISOLATED_OK`), and Command 7 (`WHEEL_PATH_OK`, plus temporary-directory wheel `zipfile -l` listing confirming `pubrun/capture/dir_fingerprint.py`, `pubrun/capture/file_io.py`, and `pubrun/resources/default.toml` when `hatchling`/network build isolation is available, or a recorded offline explanation if unavailable, with no leftover build artifacts).
  - Observed evidence:
  - Result: pending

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
