# IPD: Close bundle reconcile json broken-pipe and plot.py test gaps

- Date: 2026-11-28
- Kind: child
- Concern: testing
- Scope: whole project (pubrun)
- Scope-Paths: tests/test_bundle_export.py, tests/test_bundle_rocrate.py, tests/test_reconcile_core.py, tests/test_json_output.py, benchmarks/test_plot.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: chore
- Priority: medium
- Set: a1128-test
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: 8h0pq4

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess testing (Antigravity): assessed; proposed 5 changes covering TEST-05 and TEST-08

## Goal

Add targeted negative and edge-case behavioral tests for `.tar.gz` bundle verification, RO-Crate run normalization, legacy Slurm reconciliation extraction, JSON broken-pipe error handling, and `benchmarks/plot.py` figure generation.

```mermaid
erDiagram
    TEST_BUNDLE_EXPORT ||--o{ BUNDLE_EXPORT : validates_targz_errors
    TEST_BUNDLE_ROCRATE ||--o{ BUNDLE_ROCRATE : validates_run_normalization
    TEST_RECONCILE_CORE ||--o{ RECONCILE_ENGINE : validates_legacy_slurm_env
    TEST_JSON_OUTPUT ||--o{ REPORT_JSON_OUTPUT : validates_broken_pipe_helpers
    BENCH_TEST_PLOT ||--o{ BENCHMARKS_PLOT : validates_png_generation
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Bundle, reconcile, JSON output, and benchmark plotting tests

- [ ] E-01 Add `.tar.gz` archive negative verification tests in `tests/test_bundle_export.py` covering `pubrun.bundle.export._inspect_gzip_header` and `_read_targz_in_memory`.
  - Depends on: none
  - Expected outcome: `verify_bundle` rejects corrupt gzip bytes (`BadGzipFile`/invalid magic), unsupported gzip compression methods, tar symlinks/hardlinks, non-regular tar members (directories/FIFOs), duplicate tar member names, and PAX header `uid`/`gid`/`uname`/`gname` identity overrides with clear error messages and zero disk extraction.
  - Execution state: pending

- [ ] E-02 Add run-normalization and deduplication tests in `tests/test_bundle_rocrate.py` covering `pubrun.bundle.rocrate._normalize_redacted_runs` and `validate_rocrate_graph`.
  - Depends on: none
  - Expected outcome: Tests exercise `build_rocrate_metadata` with sequence-of-mapping `redacted_manifests` (matching `bundle_manifest["runs"][idx]["archive_dir"]`, `run_id`, manifest `run.run_id`, and fallback `run-<N>`), duplicate `safe_run_id` collision suffixing (`-2`, `-3`), and negative `validate_rocrate_graph` error cases.
  - Execution state: pending

- [ ] E-03 Add legacy Slurm environment extraction tests in `tests/test_reconcile_core.py` covering `pubrun.reconcile.engine._extract_legacy_slurm_env` and `_extract_scheduler`.
  - Depends on: none
  - Expected outcome: `candidate_from_run_dir` extracts Slurm job metadata from legacy manifests without a top-level `scheduler` section when `environment.variables` is either a list of `{"name", "value"}` entries or a legacy dict mapping, and ignores redacted or non-plain values.
  - Execution state: pending

- [ ] E-04 Add cross-platform broken-pipe unit tests in `tests/test_json_output.py` covering `pubrun.report.json_output._is_broken_pipe_error` and `_neutralize_broken_stdout`.
  - Depends on: none
  - Expected outcome: Unit tests verify `_is_broken_pipe_error` returns `True` for `BrokenPipeError`, `OSError(errno.EPIPE, ...)`, and `OSError(errno.EINVAL, ...)` on simulated `win32` (and `False` for `EINVAL` on Linux and unrelated `OSError`), and verify `_neutralize_broken_stdout` leaves non-`sys.stdout` streams untouched, redirects a real file-backed `sys.stdout` descriptor to `os.devnull`, and replaces `sys.stdout` with `io.StringIO()` on flush failure or simulated `win32`.
  - Execution state: pending

- [ ] E-05 Create `benchmarks/test_plot.py` testing `benchmarks/plot.py` (`plot_group`, `_read_rows`, `_fnum`, and `main`) against valid, empty, and missing CSV inputs.
  - Depends on: none
  - Expected outcome: `benchmarks/test_plot.py` skips cleanly via `pytest.importorskip("matplotlib")` when `[bench]` is absent; when `matplotlib` is installed, it verifies `main()` renders non-empty valid PNG files (starting with `\x89PNG\r\n\x1a\n`) for `startup`, `feature`, and `hotpath` groups from a synthetic CSV (and from `benchmarks/data/summary.csv` when present), reports `"No plottable rows found"` on empty/non-numeric CSVs, exits `1` on a missing CSV path, and exits `2` when `matplotlib` import fails.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `.github/workflows/ci.yml` (`extra-suites` job) and `tox.ini` (`[testenv:extra]`) already run `pytest .github/scripts/ benchmarks/test_*.py tests/test_compatibility.py`, so creating `benchmarks/test_plot.py` automatically wires it into both CI and `tox -e extra`.
- All tests assert observable behavior and outputs; no code-pinning tests are permitted (`AGENTS.md`).
- Baseline coverage evidence at HEAD `6da3dff` / `43ca5b7`: `bundle/export.py` 84% (121 missed), `bundle/rocrate.py` 84% (60 missed), `reconcile/engine.py` 89% (37 missed), `report/json_output.py` 85% (29 missed, including `_is_broken_pipe_error` at 37.5% and `_neutralize_broken_stdout` at 24.1% after commit `ceaefd6`), and `benchmarks/plot.py` 0% (only `--help` smoke-checked in CI).

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence |
|---|---|---|---|---|
| TEST-05 | Medium | Low (Functionality) | QA / SWE | `benchmarks/plot.py` is only checked via `python benchmarks/plot.py --help` in `.github/workflows/ci.yml` and `tox.ini`; zero tests call `plot_group()` or `main()` on a CSV. |
| TEST-08 | Medium | Low (Functionality) | Testing / Security | Negative/edge paths in `bundle/export.py` (`.tar.gz` corrupt header, non-regular/symlink/PAX members), `bundle/rocrate.py` (`_normalize_redacted_runs` sequence-of-mappings & dedup), `reconcile/engine.py` (`_extract_legacy_slurm_env`), and `report/json_output.py` (`_is_broken_pipe_error` Win32 `EINVAL`, `_neutralize_broken_stdout`) lack direct unit tests. |

## Proposed changes (ordered, validatable)

1. **`tests/test_bundle_export.py`** (`TEST-08`, Remediation Risk: Low): Add negative `verify_bundle` tests constructing malformed `.tar.gz` archives in `tmp_path` (invalid gzip magic, unsupported gzip method byte, tar symlink member, tar directory member, duplicate tar member names, and PAX header identity override) and asserting `result.ok is False` with matching error messages.
2. **`tests/test_bundle_rocrate.py`** (`TEST-08`, Remediation Risk: Low): Add tests passing sequence-of-mapping `redacted_manifests` (including colliding `run_id` values) to `build_rocrate_metadata` and asserting deterministic unique `@id` suffixes, plus malformed graph inputs to `validate_rocrate_graph`.
3. **`tests/test_reconcile_core.py`** (`TEST-08`, Remediation Risk: Low): Add tests for `candidate_from_run_dir` with legacy manifests that omit `scheduler` and carry `SLURM_JOB_ID`/`SLURM_ARRAY_JOB_ID` in `environment.variables` (list form, dict form, and redacted-value ignored form).
4. **`tests/test_json_output.py`** (`TEST-08`, Remediation Risk: Low): Add tests for `_is_broken_pipe_error` (`BrokenPipeError`, `EPIPE`, Win32 `EINVAL`, Linux `EINVAL`, `EACCES`) and `_neutralize_broken_stdout` (non-stdout ignored, file-backed `sys.stdout` redirected to `os.devnull`, flush failure / simulated `win32` replacing `sys.stdout` with `io.StringIO()`).
5. **`benchmarks/test_plot.py`** (`TEST-05`, Remediation Risk: Low): Create a new test file covering `plot_group()` and `main()` on valid CSV input (checking generated PNG files and PNG signatures), empty/non-numeric CSV input, missing CSV (exit 1), and missing `matplotlib` fallback (exit 2).

## Deferred / out of scope (with reason)

- Updating `CONTRIBUTING.md` to list `benchmarks/test_plot.py` (or `benchmarks/test_*.py`) is owned by sibling child `vslh3s` (Order 04).
- Guarding `import jsonschema` with `pytest.importorskip` in `tests/test_bundle_export.py` and `tests/test_reconcile_core.py` is owned by sibling child `z1mzab` (Order 03), which depends on this plan (`executed:8h0pq4`) to avoid overlapping edits.

## Scope check

- Over-scope: none. Only test files are created or updated.
- Under-scope: none. Every gap in `TEST-05` and `TEST-08` has an explicit E-item and V-item.

## Required tests / validation

Run the modified test files and `benchmarks/test_plot.py` under randomized order with coverage on the target modules:

```bash
COVERAGE_FILE=/tmp/.coverage_8h0pq4 pytest tests/test_bundle_export.py tests/test_bundle_rocrate.py tests/test_reconcile_core.py tests/test_json_output.py benchmarks/test_plot.py -v -p randomly --cov=pubrun.bundle.export --cov=pubrun.bundle.rocrate --cov=pubrun.reconcile.engine --cov=pubrun.report.json_output --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4
```

## Spec / documentation sync

Documentation sync for `CONTRIBUTING.md` (documenting `benchmarks/test_*.py` or `benchmarks/test_plot.py`) is performed in child plan `vslh3s` (Order 04).

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste output of `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v1 pytest tests/test_bundle_export.py -v -p randomly --cov=pubrun.bundle.export --cov-report=term-missing` showing exit code 0, all new `.tar.gz` negative tests passing, and coverage of `_inspect_gzip_header` and `_read_targz_in_memory` increased above the 84% file baseline.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste output of `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v2 pytest tests/test_bundle_rocrate.py -v -p randomly --cov=pubrun.bundle.rocrate --cov-report=term-missing` showing exit code 0, all new normalization/deduplication/validation tests passing, and `src/pubrun/bundle/rocrate.py` coverage increased above the 84% baseline.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste output of `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v3 pytest tests/test_reconcile_core.py -v -p randomly --cov=pubrun.reconcile.engine --cov-report=term-missing` showing exit code 0, all legacy Slurm env extraction tests passing, and `_extract_legacy_slurm_env` covered.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste output of `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v4 pytest tests/test_json_output.py -v -p randomly --cov=pubrun.report.json_output --cov-report=term-missing` showing exit code 0, all broken-pipe and stdout-neutralization tests passing, and `src/pubrun/report/json_output.py` coverage increased above the 85% baseline.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste output of `pytest benchmarks/test_plot.py -v -p randomly` showing exit code 0 with all `plot_group` and `main` tests passing (valid PNG generation, empty CSV, missing CSV exit 1, missing matplotlib exit 2).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This plan must be reviewed (optionally via `/plan-review`) and explicitly approved by a human before execution. When executing after approval, commit only the paths listed in `Scope-Paths` via `aw commit`, paste real runner outputs into `V-01` through `V-05`, and move this IPD to `.aw/records/plans/executed/` only after all gates pass per `ipd-lifecycle`.
