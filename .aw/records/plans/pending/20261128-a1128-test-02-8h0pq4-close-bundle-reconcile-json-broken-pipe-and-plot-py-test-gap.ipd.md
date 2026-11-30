# IPD: Close bundle reconcile json broken-pipe and plot.py test gaps

- Date: 2026-11-28
- Kind: child
- Concern: testing
- Scope: whole project (pubrun)
- Scope-Paths: tests/test_bundle_export.py, tests/test_bundle_rocrate.py, tests/test_reconcile_core.py, tests/test_json_output.py, benchmarks/test_plot.py
- Item-Dependencies: none
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: medium
- Set: a1128-test
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: 8h0pq4
- Approval: 2026-11-30, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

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

- [ ] E-01 Add `.tar.gz` rejection tests to `tests/test_bundle_export.py` for the `verify_bundle` paths in `_inspect_gzip_header` and `_read_targz_in_memory` that no test reaches today.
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
  - Execution state: pending

- [ ] E-02 Add run-ID derivation, de-duplication, and graph-rejection tests to `tests/test_bundle_rocrate.py` for `_normalize_redacted_runs` (through `build_rocrate_metadata`) and `validate_rocrate_graph`.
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
  - Execution state: pending

- [ ] E-03 Add tests to `tests/test_reconcile_core.py` for Slurm metadata read from older manifests through `candidate_from_run_dir`, covering `_extract_legacy_slurm_env` and the precedence rules in `_extract_scheduler`.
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
  - Execution state: pending

- [ ] E-04 Add broken-pipe tests to `tests/test_json_output.py` for `_is_broken_pipe_error` and `_neutralize_broken_stdout`, with the platform fixed in every case so the results are the same on Linux, macOS, and Windows CI.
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
  - Execution state: pending

- [ ] E-05 Create `benchmarks/test_plot.py` with tests of `benchmarks/plot.py` (`_fnum`, `plot_group`, and `main`).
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
  - Execution state: pending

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

- [ ] V-01 validates E-01
  - Required evidence: Paste the output and exit code of `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v1 python -m pytest tests/test_bundle_export.py -v -p randomly --cov=pubrun.bundle.export --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4`. It must show exit code `0`, each new case (invalid header, method `7`, truncated, directory, FIFO, duplicate, PAX `uid`, `../` path, absolute path, `max_members`) passing, and a `Missing` column for `export.py` that no longer lists lines 1061, 1063, 1095-1099, 1108-1111, 1115-1116, 1119-1120, 1141, or 1173-1174 (or the same branches after a source move). Quote the assertion that compares the `tmp_path` entries with the archives written.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the output and exit code of `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v2 python -m pytest tests/test_bundle_rocrate.py -v -p randomly --cov=pubrun.bundle.rocrate --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4`. It must show exit code `0`, the three derivation cases and the nine rejection cases passing, and a `Missing` column for `rocrate.py` that no longer lists lines 146-158, 167-168, 522, 529-530, 535-536, 539-540, 542, 565, 570, 575, or 588-589 (or the same branches after a source move). Quote the three expected `#run-` lists from the test.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the output and exit code of `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v3 python -m pytest tests/test_reconcile_core.py -v -p randomly --cov=pubrun.reconcile.engine --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4`. It must show exit code `0`, all seven new cases passing, and a `Missing` column for `engine.py` that no longer lists lines 173-174, 190, 196-201, 216, or 220 (or the same branches after a source move).
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the output and exit code of `COVERAGE_FILE=/tmp/.coverage_8h0pq4_v4 python -m pytest tests/test_json_output.py -v -p randomly --cov=pubrun.report.json_output --cov-report=term-missing -o cache_dir=/tmp/pytest_cache_8h0pq4`. It must show exit code `0`, each `_is_broken_pipe_error` and `_neutralize_broken_stdout` case passing, and a `Missing` column for `json_output.py` that no longer lists lines 187-191 or 205-227 (or the same branches after a source move). Quote the line that builds the non-`BrokenPipeError` `EPIPE` error.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste the output and exit code of `python -m pytest benchmarks/test_plot.py -v -p randomly -o cache_dir=/tmp/pytest_cache_8h0pq4` with `matplotlib` installed, showing exit code `0` and each case passing: `_fnum`, synthetic-CSV rendering, `summary.csv` rendering, `plot_group` returning `None`, no plottable rows, missing CSV exit `1`, and missing `matplotlib` exit `2`. Report any skipped test with its reason. After E-01 through E-05 are all performed, also paste the summary line and exit code (`0`) of the combined five-file random-order command under `Required tests / validation`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). This plan has no prerequisite plans. Read the cross-plan note under Project conventions before editing.
2. **Scope fence:** Declared scope is the five paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Do not edit production code under `src/` or `benchmarks/plot.py`. If a planned assertion fails because the code behaves differently, record the observed behavior in the V-item and report it; do not change the code to match the test.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit 8h0pq4 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 8h0pq4`.
