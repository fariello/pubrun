# IPD: Close bundle reconcile json broken-pipe and plot.py test gaps

- Date: 2026-11-28
- Kind: child
- Concern: testing
- Scope: whole project (pubrun)
- Scope-Paths: tests/test_bundle_export.py, tests/test_bundle_rocrate.py, tests/test_reconcile_core.py, tests/test_json_output.py, benchmarks/test_plot.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: medium
- Set: a1128-test
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: 8h0pq4

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 8h0pq4 verified (set a1128-test, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-011, PR-012, PR-013
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010
- 2026-11-28 /assess testing (Antigravity): assessed; proposed 5 changes covering TEST-05 and TEST-08

## Goal

Add behavioral tests for code paths that no test reaches today:

1. `.tar.gz` bundle verification rejections in `src/pubrun/bundle/export.py` that the existing tar test does not cover.
2. RO-Crate run-ID derivation and de-duplication for a list of manifests in `src/pubrun/bundle/rocrate.py`, plus the structural `validate_rocrate_graph` rejections not yet tested.
3. Slurm job metadata read from the environment variables of older manifests (manifests with no `scheduler` section) in `src/pubrun/reconcile/engine.py`.
4. Broken-pipe detection and standard-output neutralization in `src/pubrun/report/json_output.py`.
5. Figure rendering in `benchmarks/plot.py`, which today is only run with `--help`.

Only test files change. No production code changes.

```mermaid
flowchart LR
    E1["E-01 tests/test_bundle_export.py"] --> M1["bundle/export.py: _inspect_gzip_header, _read_targz_in_memory via verify_bundle"]
    E2["E-02 tests/test_bundle_rocrate.py"] --> M2["bundle/rocrate.py: _normalize_redacted_runs via build_rocrate_metadata; validate_rocrate_graph"]
    E3["E-03 tests/test_reconcile_core.py"] --> M3["reconcile/engine.py: _extract_legacy_slurm_env, _extract_scheduler via candidate_from_run_dir"]
    E4["E-04 tests/test_json_output.py"] --> M4["report/json_output.py: _is_broken_pipe_error, _neutralize_broken_stdout"]
    E5["E-05 benchmarks/test_plot.py (new)"] --> M5["benchmarks/plot.py: _fnum, plot_group, main"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Bundle, reconcile, JSON output, and benchmark plotting tests

- [x] E-01 Add `.tar.gz` rejection tests to `tests/test_bundle_export.py` for the `verify_bundle` paths in `_inspect_gzip_header` and `_read_targz_in_memory` that no test reaches today.
  - Depends on: none
  - Expected outcome:
    - Do not duplicate cases already in `test_verify_bundle_detects_tar_and_gzip_header_and_link_violations`: symlink, hardlink, non-empty `uname`/`gname`, non-zero `uid`/`gid`, gzip `FNAME`, decompression bomb, and PAX `uname`. Reuse that test's archive-building approach (`gzip.GzipFile(filename="", mtime=0)` wrapping `tarfile.open(mode="w", format=tarfile.PAX_FORMAT)`), as a module-level helper or a local copy.
    - Add one test (a parametrized test or one test with numbered cases) where each case builds an archive in `tmp_path`, calls `verify_bundle(path)`, and asserts `result.valid is False` and that `result.errors` contains the substring below. The result field is `valid`; `BundleVerifyResult` has no `ok` field.
      - A file named `bad.tar.gz` holding non-gzip bytes (for example `b"not gzip at all"`): `"Invalid gzip header in .tar.gz archive"`. The name matters: without gzip magic bytes, the `.tar.gz` suffix is what selects the tar reader.
      - A valid archive with byte 2 of the file (the gzip compression-method byte) changed from `8` to `7`: `"Unsupported gzip compression method: 7"`.
      - A valid archive truncated to its first 30 bytes: `"Corrupt or unreadable tar.gz archive"`.
      - A `tarfile.DIRTYPE` member and, in a second archive, a `tarfile.FIFOTYPE` member: `"Tar non-regular member is not allowed"`.
      - Two regular members with the same name: `"Duplicate archive member name"`.
      - A member with `pax_headers={"uid": "1000"}`: `"carries PAX uid identity override"`.
      - Members named `../evil.json` and `/abs.json`: `"unsafe path segment"` and `"must not be absolute"`.
      - Two members with `verify_bundle(path, max_members=1)`: `"Archive member count exceeds max_members (1)"`.
    - After all cases, the set of entries in `tmp_path` equals the set of archive files the test wrote. This shows that verification extracted nothing to disk.
    - The streamed-decompression cap (`_DecompressionLimitError`) is not required here, because reaching it needs more than 1 MiB of tar headers.
  - Execution state: performed

- [x] E-02 Add run-ID derivation, de-duplication, and graph-rejection tests to `tests/test_bundle_rocrate.py` for `_normalize_redacted_runs` (through `build_rocrate_metadata`) and `validate_rocrate_graph`.
  - Depends on: none
  - Expected outcome:
    - Existing tests pass manifests only as a `{run_id: manifest}` mapping or as `(run_id, manifest)` pairs, so the list-of-manifests branch and the collision suffixing are untested. Build manifests with the file's `_sample_redacted_manifest` helper, call `build_rocrate_metadata(bundle_manifest, manifests, [], created_at_utc=1732800000.0)`, and assert on the list of graph `@id` values that start with `#run-`. A review probe gave these results:
      - `bundle_manifest["runs"]` = `[{"run_id": "r1", "archive_dir": "runs/dirA"}, {"run_id": "r2", "archive_dir": "other/x"}, {"run_id": ""}]`, with four manifests whose `run.run_id` values are `ma`, `mb`, `mc`, `md`: `["#run-dirA", "#run-r2", "#run-mc", "#run-md"]`. This shows the order of precedence: an `archive_dir` under `runs/`, then the bundle `run_id`, then the manifest `run.run_id`.
      - `{"runs": []}` with three manifests whose `run` section is `{}`: `["#run-run-1", "#run-run-2", "#run-run-3"]`.
      - Three `("same", manifest)` pairs: `["#run-same", "#run-same-2", "#run-same-3"]`, and `validate_rocrate_graph(doc)` returns `(True, [])`.
    - Extend the negative cases with inputs that `test_validate_rocrate_graph_negative_cases` does not cover. Each returns `ok is False` and an error containing the quoted substring:
      - A list instead of a dict: `"must be a JSON object"`.
      - `"@graph": []`: `"@graph must be a non-empty list"`.
      - A non-dict graph entry: `"must be a JSON object"` with its index.
      - A node with no `@id`: `"must have a non-empty string @id"`.
      - A node with `"@type": ""`: `"must have a non-empty @type"`.
      - The metadata descriptor without `conformsTo`: `"conformsTo must reference"`.
      - The metadata descriptor with `about` changed: `"about must reference"`.
      - The root `./` node removed: `"Missing RO-Crate Root Data Entity"`.
      - A reference `{"@id": ""}`: `"must have a non-empty string @id"`.
  - Execution state: performed

- [x] E-03 Add tests to `tests/test_reconcile_core.py` for Slurm metadata read from older manifests through `candidate_from_run_dir`, covering `_extract_legacy_slurm_env` and the precedence rules in `_extract_scheduler`.
  - Depends on: none
  - Expected outcome:
    - `test_candidate_from_run_dir_extracts_lock_manifest_and_legacy_slurm` already covers the list form with `{"representation": "plain"}` values. Do not repeat it.
    - Each new case writes `manifest.json` with `run`, `status`, and `environment.variables` (and no `scheduler` section unless the case says otherwise) to its own directory under `tmp_path`, using the file's `_write_json` helper. It then asserts on `candidate_from_run_dir(run_dir).scheduler`. A review probe gave these results:
      - Dict form `{"SLURM_JOB_ID": "777", "SLURM_JOB_PARTITION": {"representation": "plain", "value": "gpu"}, "HOME": "/x"}`: `{"job_id": "777", "partition": "gpu", "kind": "slurm"}`.
      - Dict form `{"SLURM_ARRAY_JOB_ID": " 55 "}`: `{"array_job_id": "55", "kind": "slurm"}`. Values are stripped, and an array job ID alone is enough.
      - List form `["junk", {"name": "SLURM_JOB_ID", "value": {"representation": "redacted"}}, {"name": "SLURM_JOB_NAME", "value": "train"}]`: `None`. A redacted job ID is ignored, a non-dict entry is skipped, and a job name without a job ID is not a Slurm match.
      - List form `[{"name": "SLURM_JOB_ID", "value": "   "}]`: `None`.
      - `environment.variables` given as a string: `None`.
      - A manifest that has `"scheduler": {"kind": "slurm", "job_id": "1"}` and also dict-form `SLURM_JOB_ID` `"2"`: `{"kind": "slurm", "job_id": "1"}`. The `scheduler` section wins.
      - A lock file with `"scheduler": {"kind": "slurm", "job_id": "9"}` and a manifest with dict-form `SLURM_JOB_ID` `"2"` and no `scheduler`: `{"kind": "slurm", "job_id": "9"}`. Environment variables are read only when neither file has a `scheduler` section.
  - Execution state: performed

- [x] E-04 Add broken-pipe tests to `tests/test_json_output.py` for `_is_broken_pipe_error` and `_neutralize_broken_stdout`, with the platform fixed in every case so the results are the same on Linux, macOS, and Windows CI.
  - Depends on: none
  - Expected outcome:
    - `_is_broken_pipe_error` cases. Set the platform with `monkeypatch.setattr(sys, "platform", ...)` in every case that depends on it:
      - `BrokenPipeError()` gives `True`.
      - An `OSError` whose `errno` is `EPIPE` but whose type is not `BrokenPipeError` gives `True`. Build it as `exc = OSError("x"); exc.errno = errno.EPIPE`. `OSError(errno.EPIPE, "x")` cannot be used: Python constructs it as a `BrokenPipeError`, so it would test the first branch again.
      - `OSError(errno.EINVAL, "x")` gives `True` with the platform set to `"win32"` and `False` with it set to `"linux"`.
      - `OSError(errno.EACCES, "x")` gives `False` on both platforms.
    - `_neutralize_broken_stdout` cases. Each case first installs its stream with `monkeypatch.setattr(sys, "stdout", ...)`, so that monkeypatch restores the real `sys.stdout` afterwards even when the function replaces it. Never pass the process's real standard output: the function calls `os.dup2` on the stream's file descriptor, and on descriptor `1` it would silence the pytest session's own output.
      - A stream that is not `sys.stdout` (an `io.StringIO`) is left unchanged, and `sys.stdout` is unchanged.
      - A `sys.stdout` whose `fileno()` raises `io.UnsupportedOperation` (an `io.StringIO`) is left in place.
      - A real file opened on `tmp_path / "out.txt"` (closed in a `with` or `finally` block so no file descriptor leaks on Windows or POSIX), with the platform set to `"linux"`: write `"before"` and flush, call the function, then write `"after"` and flush. `sys.stdout` is still the same file object, and the file contains exactly `"before"`, because the descriptor now points at `os.devnull`.
      - The same file with the platform set to `"win32"`: after the call, `sys.stdout` is a new `io.StringIO`, and the file object is closed.
      - A small wrapper class whose `fileno()` returns the descriptor of a `tmp_path` file and whose `flush()` raises `BrokenPipeError`, with the platform set to `"linux"` (closing the underlying file in `wrapper.close()` or `finally`): after the call, `sys.stdout` is a new `io.StringIO`, and the wrapper's `close()` was called.
  - Execution state: performed

- [x] E-05 Create `benchmarks/test_plot.py` with tests of `benchmarks/plot.py` (`_fnum`, `plot_group`, and `main`).
  - Depends on: none
  - Expected outcome:
    - Load `benchmarks/plot.py` with `importlib.util.spec_from_file_location`, as `benchmarks/test_benchmarks.py` does. `benchmarks/` is not a package.
    - Do not call `pytest.importorskip("matplotlib")` at module level, because the missing-CSV and missing-`matplotlib` tests must run without `matplotlib`. Call it inside each test that renders a figure.
    - Call `main()` with `monkeypatch.setattr(sys, "argv", ["plot.py", <csv>, "--out", str(tmp_path / "out")])`. Always pass `--out`; the default output directory is `benchmarks/results/` in the repository. Read messages from `capsys.readouterr().err`.
    - Cases:
      - `_fnum("1.5") == 1.5`; `_fnum("")`, `_fnum("abc")`, and `_fnum(None)` return `None`.
      - Rendering (needs `matplotlib`): a synthetic CSV with columns `group,scenario,overhead_ms` and numeric rows for `startup`, `feature`, and `hotpath` makes `main()` write `overhead-startup.png`, `overhead-feature.png`, and `overhead-hotpath.png`. Each file is non-empty and starts with `b"\x89PNG\r\n\x1a\n"`. stderr contains `"Wrote:"`.
      - Rendering from the tracked `benchmarks/data/summary.csv` resolved via `Path(__file__).resolve().parents[1] / "benchmarks" / "data" / "summary.csv"` (needs `matplotlib`) writes the same three files regardless of working directory. A review run produced all three.
      - `plot_group(None, rows, "startup", tmp_path)` returns `None` and writes no file when every `startup` row has a blank or non-numeric `overhead_ms` (passing `None` for `plt` lets this test run without `matplotlib`, because `plot_group` returns early before using `plt`).
      - A CSV with only blank or non-numeric `overhead_ms` values: `main()` returns normally, stderr contains `"No plottable rows found in the CSV."`, and no PNG is written.
      - A CSV path that does not exist: `main()` raises `SystemExit` with code `1`, and stderr contains `"No such CSV"`.
      - `matplotlib` cannot be imported: with `monkeypatch.setitem(sys.modules, "matplotlib", None)` and a CSV that exists, `main()` raises `SystemExit` with code `2`, and stderr contains `"matplotlib is required for plotting"`. The CSV must exist because `main()` checks the path before it imports `matplotlib`.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `.github/workflows/ci.yml` job `extra-suites` (`ubuntu-latest`, Python 3.12, `pip install -e ".[dev,bench]"`) runs `pytest .github/scripts/ benchmarks/test_*.py tests/test_compatibility.py -v -p randomly`, and `tox.ini` `[testenv:extra]` runs the same paths. A new `benchmarks/test_plot.py` is therefore collected by both, with `matplotlib` installed. The main test job runs `pytest tests/` and does not collect `benchmarks/`.
- `pyproject.toml` sets `addopts = "-p no:randomly"`. CI adds `-p randomly`, so tests must not depend on order.
- `AGENTS.md` forbids tests that read production source. Every case above calls the code and asserts on its return value, its error text, its files, or its exit code.
- Coverage measured by this review at HEAD `edc0ea6` with the four `tests/` files together: `bundle/export.py` 84% (121 lines missed), `bundle/rocrate.py` 84% (60), `reconcile/engine.py` 88% (41), `report/json_output.py` 85% (29). `benchmarks/plot.py` has no test.
- Target lines missed at HEAD `edc0ea6`, which the V-items check:
  - `src/pubrun/bundle/export.py`: 1061, 1063, 1095-1099, 1108-1111, 1115-1116, 1119-1120, 1141, 1173-1174.
  - `src/pubrun/bundle/rocrate.py`: 146-158, 167-168, 522, 529-530, 535-536, 539-540, 542, 565, 570, 575, 588-589.
  - `src/pubrun/reconcile/engine.py`: 173-174, 190, 196-201, 216, 220.
  - `src/pubrun/report/json_output.py`: 187-191, 205-227.
  - If another plan has edited these modules first, the numbers move. Map them to the same branches by function name.
- Other pending plans edit the modules these tests exercise: `wr3nlm` (Set `a1128-edge`) changes `_read_targz_in_memory` error handling, `hm25wu` (Set `a1128-bugs`) changes `reconcile/engine.py`, and `6i97se` (Set `a1128-perf`) changes `reconcile/engine.py`. If one of them has run first, assert that plan's behavior where it differs and record the difference in the V-item evidence. The runner isolates file overlap.

## Findings

| ID | Severity | Remediation Risk | Persona | Evidence |
|---|---|---|---|---|
| TEST-05 | Medium | Low (Functionality) | QA / SWE | `benchmarks/plot.py` is only run as `python benchmarks/plot.py --help` in `.github/workflows/ci.yml` and `tox.ini`; no test calls `plot_group()` or `main()` on a CSV. |
| TEST-08 | Medium | Low (Functionality) | Testing / Security | Rejection and edge paths in `bundle/export.py` (`.tar.gz` invalid header, unsupported method, non-regular, duplicate, unsafe-path, PAX `uid`, member-count members), `bundle/rocrate.py` (`_normalize_redacted_runs` list-of-manifests and suffixing, structural graph checks), `reconcile/engine.py` (`_extract_legacy_slurm_env` dict form and rejections, `_extract_scheduler` precedence), and `report/json_output.py` (`_is_broken_pipe_error` errno and Windows `EINVAL` branches, `_neutralize_broken_stdout`) are not reached by any test. |

## Proposed changes (ordered, validatable)

1. **`tests/test_bundle_export.py`** (`TEST-08`, Remediation Risk: Low): E-01 adds `.tar.gz` rejection cases not yet covered and checks that verification writes nothing to disk.
2. **`tests/test_bundle_rocrate.py`** (`TEST-08`, Remediation Risk: Low): E-02 pins run-ID precedence, the `run-<N>` fallback, `-2`/`-3` suffixing, and nine structural rejections.
3. **`tests/test_reconcile_core.py`** (`TEST-08`, Remediation Risk: Low): E-03 pins the dict form, redacted and blank values, a non-list value, and the precedence between lock, manifest `scheduler`, and environment variables.
4. **`tests/test_json_output.py`** (`TEST-08`, Remediation Risk: Low): E-04 pins every branch of both helpers with an explicit platform, using only streams the test owns.
5. **`benchmarks/test_plot.py`** (`TEST-05`, Remediation Risk: Low): E-05 creates the file, with rendering tests skipped without `matplotlib` and exit-code tests that always run.

## Deferred / out of scope (with reason)

- Updating `CONTRIBUTING.md` to list `benchmarks/test_plot.py` (or `benchmarks/test_*.py`) belongs to sibling child `vslh3s` (Order 04, its E-03).
  - Carrier: vslh3s
- Guarding `import jsonschema` with `pytest.importorskip` in `tests/test_bundle_export.py` and `tests/test_reconcile_core.py` belongs to sibling child `z1mzab` (Order 03), which depends on this plan (`executed:8h0pq4`) so the edits do not overlap.
  - Carrier: z1mzab
- The `.tar.gz` streamed-decompression cap (`_DecompressionLimitError`) is not tested here; reaching it needs more than 1 MiB of tar headers.
  - Carrier-Declined: the member-size bomb case already in `tests/test_bundle_export.py` covers the size limit; the stream cap is a backstop with a large fixed floor.

## Scope check

- Over-scope: none. Only test files are created or updated.
- Under-scope: none. Every gap in `TEST-05` and `TEST-08` has an E-item and a V-item. `CONTRIBUTING.md` is carried by `vslh3s`.

## Required tests / validation

Run the changed test files together, in random order, with coverage of the target modules. `COVERAGE_FILE` and `cache_dir` keep the run out of the repository's `.coverage` and `.pytest_cache`:

```bash
COVERAGE_FILE=/tmp/.coverage_8h0pq4 python -m pytest tests/test_bundle_export.py tests/test_bundle_rocrate.py tests/test_reconcile_core.py tests/test_json_output.py benchmarks/test_plot.py -v -p randomly --cov=pubrun.bundle.export --cov=pubrun.bundle.rocrate --cov=pubrun.reconcile.engine --cov=pubrun.report.json_output --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4
```

`vslh3s` (Order 04) runs the whole-Set validation, including the CI coverage gate.

## Spec / documentation sync

No spec or user documentation changes: only tests are added. `CONTRIBUTING.md` is carried by `vslh3s` (Order 04).

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the output and exit code of `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v1 python -m pytest tests/test_bundle_export.py -v -p randomly --cov=pubrun.bundle.export --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4`. It must show exit code `0`, each new case (invalid header, method `7`, truncated, directory, FIFO, duplicate, PAX `uid`, `../` path, absolute path, `max_members`) passing, and a `Missing` column for `export.py` that no longer lists lines 1061, 1063, 1095-1099, 1108-1111, 1115-1116, 1119-1120, 1141, or 1173-1174 (or the same branches after a source move). Quote the assertion that compares the `tmp_path` entries with the archives written.
  - Observed evidence: 54 passed (exit code `0`); all 10 new `.tar.gz` rejection cases passed and none of the target branches in `src/pubrun/bundle/export.py` remain missing.
    - Command: `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v1 python -m pytest tests/test_bundle_export.py -v -p randomly --cov=pubrun.bundle.export --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4` (exit code `0`, `--randomly-seed=35570132`):
      ```text
      collected 54 items

      tests/test_bundle_export.py::test_fail_closed_gate_refuses_injected_leak_and_writes_zero_files[token] PASSED [  1%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[False-max_uncompressed_bytes] PASSED [  3%]
      tests/test_bundle_export.py::test_export_refuses_dangling_symlink_at_explicit_and_default_output_paths PASSED [  5%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[-1-max_uncompressed_bytes] PASSED [  7%]
      tests/test_bundle_export.py::test_single_run_export_and_verify_roundtrip[True-zip] PASSED [  9%]
      tests/test_bundle_export.py::test_allowlist_rejects_symlink_escape_and_oversized_logs PASSED [ 11%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[1.5-max_events_bytes] PASSED [ 12%]
      tests/test_bundle_export.py::test_export_bundle_enforces_pass1_and_pass34_max_uncompressed_bytes PASSED [ 14%]
      tests/test_bundle_export.py::test_export_targz_clamps_mtime_above_uint32_and_rejects_extreme_timestamp PASSED [ 16%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[1.5-max_uncompressed_bytes] PASSED [ 18%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[-1-max_events_bytes] PASSED [ 20%]
      tests/test_bundle_export.py::test_fail_closed_gate_refuses_injected_leak_and_writes_zero_files[home_path] PASSED [ 22%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[dotdot_path] PASSED [ 24%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[1.5-max_log_bytes] PASSED [ 25%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[-1-max_log_bytes] PASSED [ 27%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[directory] PASSED [ 29%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[pax_uid] PASSED [ 31%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[True-max_log_bytes] PASSED [ 33%]
      tests/test_bundle_export.py::test_export_strips_full_pem_private_key_block_from_stdout_log PASSED [ 35%]
      tests/test_bundle_export.py::test_verify_bundle_handles_nul_byte_path_without_raising PASSED [ 37%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[False-max_log_bytes] PASSED [ 38%]
      tests/test_bundle_export.py::test_export_bundle_enforces_max_events_bytes_and_writes_zero_files PASSED [ 40%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[method_7] PASSED [ 42%]
      tests/test_bundle_export.py::test_verify_bundle_detects_tar_and_gzip_header_and_link_violations PASSED [ 44%]
      tests/test_bundle_export.py::test_multi_run_colliding_run_id_and_no_events_option PASSED [ 46%]
      tests/test_bundle_export.py::test_verify_rejects_tampered_uppercase_manifest_member PASSED [ 48%]
      tests/test_bundle_export.py::test_single_run_export_and_verify_roundtrip[False-tar.gz] PASSED [ 50%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[1024-max_events_bytes] PASSED [ 51%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[truncated] PASSED [ 53%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[1024-max_log_bytes] PASSED [ 55%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[False-max_events_bytes] PASSED [ 57%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[absolute_path] PASSED [ 59%]
      tests/test_bundle_export.py::test_verify_rejects_tampered_hashed_custom_env_var_without_integrity_error PASSED [ 61%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[True-max_uncompressed_bytes] PASSED [ 62%]
      tests/test_bundle_export.py::test_verify_bundle_catches_corrupt_deflate_zlib_error PASSED [ 64%]
      tests/test_bundle_export.py::test_verify_bundle_detects_integrity_rocrate_and_security_failures PASSED [ 66%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[invalid_header] PASSED [ 68%]
      tests/test_bundle_export.py::test_single_run_export_and_verify_roundtrip[False-zip] PASSED [ 70%]
      tests/test_bundle_export.py::test_export_bundle_releases_collected_run_raw_buffers PASSED [ 72%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[duplicate] PASSED [ 74%]
      tests/test_bundle_export.py::test_parent_meta_ref_hydration_strips_is_hydrated_and_scrubs_both_hosts PASSED [ 75%]
      tests/test_bundle_export.py::test_degenerate_mismatch_hostnames_do_not_poison_identity_context PASSED [ 77%]
      tests/test_bundle_export.py::test_export_redacts_empty_password_uri_in_stdout_log PASSED [ 79%]
      tests/test_bundle_export.py::test_custom_redaction_literals_patterns_and_result_to_dict PASSED [ 81%]
      tests/test_bundle_export.py::test_overwrite_protection_format_inference_and_default_filename PASSED [ 83%]
      tests/test_bundle_export.py::test_verify_rejects_tampered_pem_end_only_stdout_log PASSED [ 85%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[max_members] PASSED [ 87%]
      tests/test_bundle_export.py::test_single_run_export_and_verify_roundtrip[True-tar.gz] PASSED [ 88%]
      tests/test_bundle_export.py::test_export_with_remote_url_sensitive_keys_regex_succeeds_and_validates_schema PASSED [ 90%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[True-max_events_bytes] PASSED [ 92%]
      tests/test_bundle_export.py::test_export_bundle_rejects_invalid_size_limit_options[1024-max_uncompressed_bytes] PASSED [ 94%]
      tests/test_bundle_export.py::test_policy_blocked_external_meta_ref_is_not_read_and_stays_share_safe PASSED [ 96%]
      tests/test_bundle_export.py::test_verify_bundle_rejects_concatenated_gzip_fname_in_member_two_and_bounds_bomb PASSED [ 98%]
      tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction[fifo] PASSED [100%]

      Name                          Stmts   Miss  Cover   Missing
      -----------------------------------------------------------
      src/pubrun/bundle/export.py     888    110    88%   96, 196, 207, 248, 265, 299, 301-302, 307, 312-313, 324-325, 330, 336, 343-346, 383, 385, 445, 453-456, 460-462, 496, 569, 578, 591-592, 595-596, 598, 627-628, 630, 645-646, 662-663, 676-677, 690-691, 787-792, 832-833, 966, 1017, 1019, 1027, 1050, 1052, 1057, 1060, 1088-1089, 1101, 1133-1134, 1143-1146, 1226-1228, 1231-1232, 1235-1238, 1260, 1288-1291, 1296-1298, 1302-1303, 1389-1390, 1394-1395, 1410-1414, 1461, 1463, 1477, 1505-1506, 1509-1510, 1548-1549, 1554-1557, 1559-1562, 1570-1574, 1576-1580, 1607-1609, 1614-1615
      -----------------------------------------------------------
      TOTAL                           888    110    88%
      ============================== 54 passed in 3.23s ==============================
      ```
    - Branch line-number shift note (executed plan `wr3nlm` edited `src/pubrun/bundle/export.py`): target branches moved to `_inspect_gzip_header` lines `1215` (invalid header) and `1242` (method `7`), and `_read_targz_in_memory` lines `1338-1342` (`max_members`), `1351-1354` (non-regular), `1358-1359` (unsafe path), `1362-1363` (duplicate member), `1384-1386` (PAX `uid`), and `1423-1424` (corrupt/unreadable tar.gz). None of these lines appear in `Missing`.
    - Quoted assertion comparing `tmp_path` entries with the written archive(s) in `tests/test_bundle_export.py::test_verify_bundle_targz_rejections_and_no_disk_extraction`:
      ```python
      written_archives = {archive_path.name}
      ...
      assert {p.name for p in tmp_path.iterdir()} == written_archives
      ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the output and exit code of `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v2 python -m pytest tests/test_bundle_rocrate.py -v -p randomly --cov=pubrun.bundle.rocrate --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4`. It must show exit code `0`, the three derivation cases and the nine rejection cases passing, and a `Missing` column for `rocrate.py` that no longer lists lines 146-158, 167-168, 522, 529-530, 535-536, 539-540, 542, 565, 570, 575, or 588-589 (or the same branches after a source move). Quote the three expected `#run-` lists from the test.
  - Observed evidence: 48 passed (exit code `0`); all 3 derivation cases and all 9 structural rejection cases passed and none of the target branches in `src/pubrun/bundle/rocrate.py` remain missing.
    - Command: `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v2 python -m pytest tests/test_bundle_rocrate.py -v -p randomly --cov=pubrun.bundle.rocrate --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4` (exit code `0`, `--randomly-seed=3852480018`):
      ```text
      collected 48 items

      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_redacted_bracket] PASSED [  2%]
      tests/test_bundle_rocrate.py::test_action_status_mapping_covers_all_outcomes[partial-https://schema.org/PotentialActionStatus] PASSED [  4%]
      tests/test_bundle_rocrate.py::test_validate_rocrate_graph_structural_rejections[descriptor_missing_conforms_to] PASSED [  6%]
      tests/test_bundle_rocrate.py::test_action_status_mapping_covers_all_outcomes[unknown-https://schema.org/PotentialActionStatus] PASSED [  8%]
      tests/test_bundle_rocrate.py::test_normalize_redacted_runs_derivation_and_deduplication[fallback_run_index_without_run_ids] PASSED [ 10%]
      tests/test_bundle_rocrate.py::test_action_status_mapping_covers_all_outcomes[completed-https://schema.org/CompletedActionStatus] PASSED [ 12%]
      tests/test_bundle_rocrate.py::test_validate_rocrate_graph_structural_rejections[node_missing_id] PASSED [ 14%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[path_dotdot_slash] PASSED [ 16%]
      tests/test_bundle_rocrate.py::test_non_finite_bool_and_invalid_timestamps_are_omitted_safely[not-a-num] PASSED [ 18%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_dotdot] PASSED [ 20%]
      tests/test_bundle_rocrate.py::test_normalize_redacted_runs_derivation_and_deduplication[collision_suffixing_for_duplicate_pairs] PASSED [ 22%]
      tests/test_bundle_rocrate.py::test_validate_rocrate_graph_structural_rejections[missing_root_entity] PASSED [ 25%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_redacted_angle] PASSED [ 27%]
      tests/test_bundle_rocrate.py::test_action_status_mapping_covers_all_outcomes[crashed-https://schema.org/FailedActionStatus] PASSED [ 29%]
      tests/test_bundle_rocrate.py::test_action_status_mapping_covers_all_outcomes[ghost-https://schema.org/PotentialActionStatus] PASSED [ 31%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[path_dot] PASSED [ 33%]
      tests/test_bundle_rocrate.py::test_single_run_rocrate_metadata_validates_and_links_all_entities PASSED [ 35%]
      tests/test_bundle_rocrate.py::test_action_status_mapping_covers_all_outcomes[failed-https://schema.org/FailedActionStatus] PASSED [ 37%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_home_dot_slash] PASSED [ 39%]
      tests/test_bundle_rocrate.py::test_multi_run_rocrate_and_collision_safe_ids PASSED [ 41%]
      tests/test_bundle_rocrate.py::test_action_status_mapping_covers_all_outcomes[unexpected_value-https://schema.org/PotentialActionStatus] PASSED [ 43%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[path_dotdot] PASSED [ 45%]
      tests/test_bundle_rocrate.py::test_action_status_mapping_covers_all_outcomes[interrupted-https://schema.org/FailedActionStatus] PASSED [ 47%]
      tests/test_bundle_rocrate.py::test_validate_rocrate_graph_structural_rejections[non_dict_graph_entry] PASSED [ 50%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_strips_drive_prefix_on_valid_label PASSED [ 52%]
      tests/test_bundle_rocrate.py::test_rocrate_from_redacted_manifest_is_share_safe PASSED [ 54%]
      tests/test_bundle_rocrate.py::test_validate_rocrate_graph_structural_rejections[non_dict_doc] PASSED [ 56%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[path_win_dot] PASSED [ 58%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_dot] PASSED [ 60%]
      tests/test_bundle_rocrate.py::test_non_finite_bool_and_invalid_timestamps_are_omitted_safely[False] PASSED [ 62%]
      tests/test_bundle_rocrate.py::test_validate_rocrate_graph_structural_rejections[descriptor_wrong_about] PASSED [ 64%]
      tests/test_bundle_rocrate.py::test_validate_rocrate_graph_structural_rejections[node_empty_type] PASSED [ 66%]
      tests/test_bundle_rocrate.py::test_non_finite_bool_and_invalid_timestamps_are_omitted_safely[inf] PASSED [ 68%]
      tests/test_bundle_rocrate.py::test_non_finite_bool_and_invalid_timestamps_are_omitted_safely[-inf] PASSED [ 70%]
      tests/test_bundle_rocrate.py::test_validate_rocrate_graph_structural_rejections[empty_graph] PASSED [ 72%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_win_dotdot] PASSED [ 75%]
      tests/test_bundle_rocrate.py::test_non_finite_bool_and_invalid_timestamps_are_omitted_safely[1e+30] PASSED [ 77%]
      tests/test_bundle_rocrate.py::test_license_id_omitted_url_and_spdx_forms PASSED [ 79%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[path_dot_slash] PASSED [ 81%]
      tests/test_bundle_rocrate.py::test_validate_rocrate_graph_structural_rejections[empty_reference_id] PASSED [ 83%]
      tests/test_bundle_rocrate.py::test_action_status_mapping_covers_all_outcomes[running-https://schema.org/ActiveActionStatus] PASSED [ 85%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_win_drive_dot] PASSED [ 87%]
      tests/test_bundle_rocrate.py::test_non_finite_bool_and_invalid_timestamps_are_omitted_safely[True] PASSED [ 89%]
      tests/test_bundle_rocrate.py::test_normalize_redacted_runs_derivation_and_deduplication[precedence_archive_dir_bundle_manifest] PASSED [ 91%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_home_dot] PASSED [ 93%]
      tests/test_bundle_rocrate.py::test_contextual_file_name_rejects_dot_segments_and_unsafe_labels[label_var_secret_dotdot] PASSED [ 95%]
      tests/test_bundle_rocrate.py::test_validate_rocrate_graph_negative_cases PASSED [ 97%]
      tests/test_bundle_rocrate.py::test_non_finite_bool_and_invalid_timestamps_are_omitted_safely[nan] PASSED [100%]

      Name                           Stmts   Miss  Cover   Missing
      ------------------------------------------------------------
      src/pubrun/bundle/rocrate.py     394     34    91%   50, 70-71, 107, 110, 115, 117, 135, 211, 238, 242, 251, 254, 257, 275, 403-405, 443, 490-492, 498-500, 521, 533-535, 585, 591, 608, 631, 640
      ------------------------------------------------------------
      TOTAL                            394     34    91%
      ============================== 48 passed in 0.42s ==============================
      ```
    - Branch line-number shift note (executed plan `wr3nlm` added safe contextual-file helpers above `_normalize_redacted_runs`): target branches moved to `_normalize_redacted_runs` lines `177-189` and `198-199`, and `validate_rocrate_graph` lines `553`, `560-561`, `566-567`, `570-571`, `573`, `596`, `601`, `606`, and `619-620`. None of these lines appear in `Missing`.
    - Quoted expected `#run-` lists from `tests/test_bundle_rocrate.py::test_normalize_redacted_runs_derivation_and_deduplication`:
      ```python
      expected_ids = ["#run-dirA", "#run-r2", "#run-mc", "#run-md"]
      expected_ids = ["#run-run-1", "#run-run-2", "#run-run-3"]
      expected_ids = ["#run-same", "#run-same-2", "#run-same-3"]
      ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the output and exit code of `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v3 python -m pytest tests/test_reconcile_core.py -v -p randomly --cov=pubrun.reconcile.engine --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4`. It must show exit code `0`, all seven new cases passing, and a `Missing` column for `engine.py` that no longer lists lines 173-174, 190, 196-201, 216, or 220 (or the same branches after a source move).
  - Observed evidence: 55 passed (exit code `0`); all 7 new legacy Slurm environment and scheduler precedence cases passed and none of lines 173-174, 190, 196-201, 216, or 220 in `src/pubrun/reconcile/engine.py` remain missing.
    - Command: `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v3 python -m pytest tests/test_reconcile_core.py -v -p randomly --cov=pubrun.reconcile.engine --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4` (exit code `0`, `--randomly-seed=3122741811`):
      ```text
      collected 55 items

      tests/test_reconcile_core.py::TestHostPathImportIsolation::test_bare_import_pubrun_never_imports_pubrun_reconcile PASSED [  1%]
      tests/test_reconcile_core.py::TestHostPathImportIsolation::test_register_adapter_holds_default_registry_lock PASSED [  3%]
      tests/test_reconcile_core.py::TestHostPathImportIsolation::test_reconcile_subpackage_exports_expected_public_api PASSED [  5%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_exclusive_fallback_cleans_up_partial_file_on_write_error PASSED [  7%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_rejects_non_dict_and_non_directory PASSED [  9%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_falls_back_to_o_creat_o_excl_when_os_link_unsupported[1] PASSED [ 10%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_and_load_refuse_symlinks_and_dangling_symlinks PASSED [ 12%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_load_reconciliation_rejects_missing_or_malformed_adapter_and_reason PASSED [ 14%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_load_reconciliation_rejects_missing_or_invalid_confidence_and_detail PASSED [ 16%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_once_immutability_and_load_roundtrip PASSED [ 18%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_write_falls_back_to_o_creat_o_excl_when_os_link_unsupported[18] PASSED [ 20%]
      tests/test_reconcile_core.py::TestSidecarWriteOnceAndSymlinks::test_load_reconciliation_rejects_invalid_payloads_safely PASSED [ 21%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>8] PASSED [ 23%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>9] PASSED [ 25%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>3] PASSED [ 27%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>2] PASSED [ 29%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_builder_rejects_bools_ranges_non_terminal_and_non_dict_evidence PASSED [ 30%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>0] PASSED [ 32%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>1] PASSED [ 34%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>4] PASSED [ 36%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>5] PASSED [ 38%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_is_valid_draft_2020_12_and_accepts_local_and_slurm_records PASSED [ 40%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_builder_normalizes_non_json_evidence_values_and_mixed_keys PASSED [ 41%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>7] PASSED [ 43%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_schema_rejects_invalid_records[<lambda>6] PASSED [ 45%]
      tests/test_reconcile_core.py::TestReconciliationSchemaAndBuilder::test_builder_strips_ansi_control_redacts_secrets_and_caps_detail_after_redaction PASSED [ 47%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_refuses_sidecar_missing_adapter_without_calling_adapters PASSED [ 49%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[list_form_non_dict_redacted_and_name_only] PASSED [ 50%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[lock_scheduler_precedence_over_env] PASSED [ 52%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_handles_concurrent_file_exists_race_valid_and_invalid PASSED [ 54%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[manifest_scheduler_precedence_over_env] PASSED [ 56%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_isolates_adapter_exceptions_without_aborting PASSED [ 58%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_handles_symlinked_run_dir_dangling_and_malformed_sidecars PASSED [ 60%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[dict_form_array_job_id_stripped] PASSED [ 61%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_registry_validation_replace_unregister_and_entry_points PASSED [ 63%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_unserializable_evidence_type_error_is_isolated_per_run PASSED [ 65%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[list_form_whitespace_job_id] PASSED [ 67%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_extracts_exec_executable_basename PASSED [ 69%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[variables_as_string] PASSED [ 70%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_extracts_lock_manifest_and_legacy_slurm PASSED [ 72%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_in_band_finalization_during_adapter_work_skips_sidecar_write PASSED [ 74%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_engine_refuses_sidecar_with_invalid_confidence_without_overwriting PASSED [ 76%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_priority_dispatch_fallthrough_still_running_and_adapters_used PASSED [ 78%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_stale_lock_with_finalized_manifest_skips_reconciliation PASSED [ 80%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_candidate_from_run_dir_legacy_slurm_env_and_scheduler_precedence[dict_form_plain_and_wrapped] PASSED [ 81%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_manifest_never_mutated_and_lock_only_creates_no_manifest PASSED [ 83%]
      tests/test_reconcile_core.py::TestReconciliationEngineAndRegistry::test_already_reconciled_finalized_and_empty_dirs_make_zero_adapter_calls PASSED [ 85%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_cgroup_v1_and_hybrid_v1_v2_fallback PASSED [ 87%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_non_linux_platforms_return_empty_dict[darwin] PASSED [ 89%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_path_traversal_and_nul_bytes_are_rejected PASSED [ 90%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_non_linux_platforms_return_empty_dict[win32] PASSED [ 92%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_cgroup_v2_without_readable_counters_still_records_path PASSED [ 94%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_cgroup_v2_and_boot_id_capture_with_leading_slash PASSED [ 96%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_run_lock_captures_linux_identity_and_never_writes_to_manifest PASSED [ 98%]
      tests/test_reconcile_core.py::TestLinuxLockIdentityCapture::test_mountinfo_fallback_for_non_default_cgroup2_mount PASSED [100%]

      Name                             Stmts   Miss  Cover   Missing
      --------------------------------------------------------------
      src/pubrun/reconcile/engine.py     356     16    96%   132-133, 149, 168, 243, 282, 307, 501-502, 504-505, 509-512, 535-536, 626
      --------------------------------------------------------------
      TOTAL                              356     16    96%
      ============================== 55 passed in 2.41s ==============================
      ```
    - None of target lines `173-174`, `190`, `196-201`, `216`, or `220` appear in `Missing`.
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the output and exit code of `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v4 python -m pytest tests/test_json_output.py -v -p randomly --cov=pubrun.report.json_output --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4`. It must show exit code `0`, each `_is_broken_pipe_error` and `_neutralize_broken_stdout` case passing, and a `Missing` column for `json_output.py` that no longer lists lines 187-191 or 205-227 (or the same branches after a source move). Quote the line that builds the non-`BrokenPipeError` `EPIPE` error.
  - Observed evidence: 54 passed (exit code `0`); all `_is_broken_pipe_error` and `_neutralize_broken_stdout` cases passed and none of lines 187-191 or 205-227 in `src/pubrun/report/json_output.py` remain missing.
    - Command: `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v4 python -m pytest tests/test_json_output.py -v -p randomly --cov=pubrun.report.json_output --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4` (exit code `0`, `--randomly-seed=3841713162`):
      ```text
      collected 54 items

      tests/test_json_output.py::TestSanitizeAndDumpsStrictJson::test_rejects_circular_references PASSED [  1%]
      tests/test_json_output.py::TestSanitizeAndDumpsStrictJson::test_dumps_strict_json_uses_default_str_fallback PASSED [  3%]
      tests/test_json_output.py::TestSanitizeAndDumpsStrictJson::test_allows_shared_non_circular_dag_references PASSED [  5%]
      tests/test_json_output.py::TestSanitizeAndDumpsStrictJson::test_sanitizes_non_finite_floats_paths_tuples_and_bools PASSED [  7%]
      tests/test_json_output.py::TestStdlibOnlyImportIsolation::test_import_and_use_do_not_load_writer_capture_or_tui PASSED [  9%]
      tests/test_json_output.py::TestResolveOutputFormat::test_rejects_combined_json_and_jsonl PASSED [ 11%]
      tests/test_json_output.py::TestResolveOutputFormat::test_returns_none_json_or_jsonl PASSED [ 12%]
      tests/test_json_output.py::TestEmitJsonAndJsonl::test_emit_jsonl_stops_consuming_generator_on_broken_pipe PASSED [ 14%]
      tests/test_json_output.py::TestEmitJsonAndJsonl::test_emit_jsonl_empty_iterable_writes_zero_bytes PASSED [ 16%]
      tests/test_json_output.py::TestEmitJsonAndJsonl::test_emit_json_handles_broken_pipe_cleanly PASSED [ 18%]
      tests/test_json_output.py::TestEmitJsonAndJsonl::test_emit_jsonl_streams_versioned_single_lines PASSED [ 20%]
      tests/test_json_output.py::TestEmitJsonAndJsonl::test_dumps_strict_jsonl_line_escapes_newlines_separators_and_unicode PASSED [ 22%]
      tests/test_json_output.py::TestEmitJsonAndJsonl::test_emit_json_writes_indented_trailing_newline_to_stream PASSED [ 24%]
      tests/test_json_output.py::TestEmitJsonAndJsonl::test_emit_jsonl_real_stdout_broken_pipe_has_clean_stderr PASSED [ 25%]
      tests/test_json_output.py::TestEmitJsonAndJsonl::test_emit_json_defaults_to_sys_stdout PASSED [ 27%]
      tests/test_json_output.py::TestFlattenConfigRecords::test_rejects_non_dict_config PASSED [ 29%]
      tests/test_json_output.py::TestFlattenConfigRecords::test_lexicographic_order_empty_dicts_omitted_and_optional_fields PASSED [ 31%]
      tests/test_json_output.py::TestFlattenConfigRecords::test_shared_dag_allowed_and_circular_config_rejected PASSED [ 33%]
      tests/test_json_output.py::TestFlattenConfigRecords::test_omits_run_dir_and_finalized_when_none_and_attaches_provenance PASSED [ 35%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_is_broken_pipe_error_non_broken_pipe_epipe_oserror[linux] PASSED [ 37%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_is_broken_pipe_error_non_broken_pipe_epipe_oserror[win32] PASSED [ 38%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_neutralize_broken_stdout_tolerates_dup2_devnull_close_and_stream_close_errors PASSED [ 40%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_neutralize_broken_stdout_closes_and_replaces_stdout_on_win32 PASSED [ 42%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_neutralize_broken_stdout_redirects_fd_to_devnull_on_linux PASSED [ 44%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_neutralize_broken_stdout_ignores_non_stdout_stream PASSED [ 46%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_neutralize_broken_stdout_replaces_stdout_when_flush_fails_on_linux PASSED [ 48%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_is_broken_pipe_error_eacces_false[linux] PASSED [ 50%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_neutralize_broken_stdout_leaves_stream_without_fileno_in_place PASSED [ 51%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_is_broken_pipe_error_eacces_false[win32] PASSED [ 53%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_is_broken_pipe_error_broken_pipe_instance[linux] PASSED [ 55%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_is_broken_pipe_error_einval_platform_specific[win32-True] PASSED [ 57%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_is_broken_pipe_error_broken_pipe_instance[win32] PASSED [ 59%]
      tests/test_json_output.py::TestBrokenPipeHelpers::test_is_broken_pipe_error_einval_platform_specific[linux-False] PASSED [ 61%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_rejects_non_dict_payload[text] PASSED [ 62%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_explicit_keyword_overrides PASSED [ 64%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_rejects_non_dict_payload[bad_payload1] PASSED [ 66%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_rejects_non_dict_payload[bad_payload2] PASSED [ 68%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_payload_pubrun_version_cannot_overwrite_resolved_header[0.0.0-spoofed] PASSED [ 70%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_rejects_non_dict_payload[42] PASSED [ 72%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_ignores_null_empty_whitespace_or_non_string_schema_version[   ] PASSED [ 74%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_preserves_valid_existing_schema_version PASSED [ 75%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_payload_pubrun_version_cannot_overwrite_resolved_header[   ] PASSED [ 77%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_payload_pubrun_version_cannot_overwrite_resolved_header[] PASSED [ 79%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_rejects_non_dict_payload[bad_payload5] PASSED [ 81%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_payload_pubrun_version_cannot_overwrite_resolved_header[None] PASSED [ 83%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_injects_headers_first_without_mutating_input PASSED [ 85%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_ignores_null_empty_whitespace_or_non_string_schema_version[\t\n] PASSED [ 87%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_rejects_non_dict_payload[None] PASSED [ 88%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_ignores_null_empty_whitespace_or_non_string_schema_version[None] PASSED [ 90%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_ignores_null_empty_whitespace_or_non_string_schema_version[bad_schema5] PASSED [ 92%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_ignores_null_empty_whitespace_or_non_string_schema_version[123] PASSED [ 94%]
      tests/test_json_output.py::TestBuildJsonEnvelope::test_ignores_null_empty_whitespace_or_non_string_schema_version[] PASSED [ 96%]
      tests/test_json_output.py::TestIterDiffJsonlRecords::test_skips_missing_or_non_dict_buckets_and_works_with_compare_manifests PASSED [ 98%]
      tests/test_json_output.py::TestIterDiffJsonlRecords::test_deterministic_bucket_and_key_order_all_detail_kinds PASSED [100%]

      Name                               Stmts   Miss  Cover   Missing
      ----------------------------------------------------------------
      src/pubrun/report/json_output.py     188      2    99%   251, 283
      ----------------------------------------------------------------
      TOTAL                                188      2    99%
      ============================== 54 passed in 0.93s ==============================
      ```
    - None of lines `187-191` or `205-227` appear in `Missing`.
    - Quoted non-`BrokenPipeError` `EPIPE` error construction in `tests/test_json_output.py::TestBrokenPipeHelpers::test_is_broken_pipe_error_non_broken_pipe_epipe_oserror`:
      ```python
      exc = OSError("x")
      exc.errno = errno.EPIPE
      ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste the output and exit code of `python -m pytest benchmarks/test_plot.py -v -p randomly -o cache_dir=/tmp/pytest_cache_8h0pq4` with `matplotlib` installed, showing exit code `0` and each case passing: `_fnum`, synthetic-CSV rendering, `summary.csv` rendering, `plot_group` returning `None`, no plottable rows, missing CSV exit `1`, and missing `matplotlib` exit `2`. Report any skipped test with its reason. After E-01 through E-05 are all performed, also paste the summary line and exit code (`0`) of the combined five-file random-order command under `Required tests / validation`.
  - Observed evidence: 7 passed, 0 skipped (exit code `0`) with `matplotlib` `3.11.0`, and combined five-file random-order run passed with 218 passed (exit code `0`).
    - Command: `python -m pytest benchmarks/test_plot.py -v -p randomly -o cache_dir=/tmp/pytest_cache_8h0pq4` with `matplotlib` `3.11.0` installed (exit code `0`, `--randomly-seed=3671480753`, 0 skipped):
      ```text
      collected 7 items

      benchmarks/test_plot.py::test_main_renders_synthetic_csv_pngs PASSED     [ 14%]
      benchmarks/test_plot.py::test_main_renders_tracked_summary_csv_from_any_working_directory PASSED [ 28%]
      benchmarks/test_plot.py::test_main_exits_2_when_matplotlib_cannot_be_imported PASSED [ 42%]
      benchmarks/test_plot.py::test_main_exits_1_when_csv_does_not_exist PASSED [ 57%]
      benchmarks/test_plot.py::test_main_reports_no_plottable_rows_and_writes_no_png PASSED [ 71%]
      benchmarks/test_plot.py::test_fnum_parses_numbers_and_rejects_blank_invalid_and_none PASSED [ 85%]
      benchmarks/test_plot.py::test_plot_group_returns_none_without_matplotlib_when_no_numeric_rows PASSED [100%]

      ============================== 7 passed in 1.14s ===============================
      ```
    - Combined five-file random-order validation (`COVERAGE_FILE=/tmp/.coverage_8h0pq4 python -m pytest tests/test_bundle_export.py tests/test_bundle_rocrate.py tests/test_reconcile_core.py tests/test_json_output.py benchmarks/test_plot.py -v -p randomly --cov=pubrun.bundle.export --cov=pubrun.bundle.rocrate --cov=pubrun.reconcile.engine --cov=pubrun.report.json_output --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4`, exit code `0`, `--randomly-seed=2415868672`):
      ```text
      Name                               Stmts   Miss  Cover   Missing
      ----------------------------------------------------------------
      src/pubrun/bundle/export.py          888    110    88%   96, 196, 207, 248, 265, 299, 301-302, 307, 312-313, 324-325, 330, 336, 343-346, 383, 385, 445, 453-456, 460-462, 496, 569, 578, 591-592, 595-596, 598, 627-628, 630, 645-646, 662-663, 676-677, 690-691, 787-792, 832-833, 966, 1017, 1019, 1027, 1050, 1052, 1057, 1060, 1088-1089, 1101, 1133-1134, 1143-1146, 1226-1228, 1231-1232, 1235-1238, 1260, 1288-1291, 1296-1298, 1302-1303, 1389-1390, 1394-1395, 1410-1414, 1461, 1463, 1477, 1505-1506, 1509-1510, 1548-1549, 1554-1557, 1559-1562, 1570-1574, 1576-1580, 1607-1609, 1614-1615
      src/pubrun/bundle/rocrate.py         394     33    92%   50, 70-71, 107, 110, 115, 117, 135, 211, 238, 242, 251, 254, 257, 403-405, 443, 490-492, 498-500, 521, 533-535, 585, 591, 608, 631, 640
      src/pubrun/reconcile/engine.py       356     16    96%   132-133, 149, 168, 243, 282, 307, 501-502, 504-505, 509-512, 535-536, 626
      src/pubrun/report/json_output.py     188      2    99%   251, 283
      ----------------------------------------------------------------
      TOTAL                               1826    161    91%
      ============================= 218 passed in 5.88s ==============================
      ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans. Read the cross-plan note under Project conventions before editing.
2. **Scope fence:** Declared scope is the five paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Do not edit production code under `src/` or `benchmarks/plot.py`. If a planned assertion fails because the code behaves differently, record the observed behavior in the V-item and report it; do not change the code to match the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit 8h0pq4 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 8h0pq4`.
