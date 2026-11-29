# IPD: Fix Windows path-key casing, report alias parity, and py310 mypy

- Date: 2026-11-28
- Kind: child
- Concern: compatibility
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/reconcile/engine.py, src/pubrun/__main__.py, src/pubrun/capture/file_io.py, src/pubrun/__init__.py, .github/workflows/ci.yml, tests/test_reconcile_core.py, tests/test_compatibility.py
- Item-Dependencies: executed:lmu6rh, executed:mcm1er
- Status: to-review
- Short-Description: Apply normcase to Windows path keys, restore report alias options, fix __init__.py toml_mod redef, and add mypy --python-version 3.10 in CI.
- Work-Kind: bug
- Priority: medium
- Set: a1128-compat
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: hs7ist

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess compatibility (Antigravity): assessed; proposed 3 findings (`COMPAT-07`, `COMPAT-08`, `COMPAT-09`) plus whole-Set verification with 5 execution items

## Goal

Fix Windows case-insensitive path-key mismatches in reconciliation, CLI refresh, and file I/O deduplication, restore full CLI option parity on the hidden `pubrun report` alias, resolve the `mypy --python-version 3.10` redefinition error in `src/pubrun/__init__.py` while adding a Python 3.10 typecheck gate to CI, and execute whole-Set validation after `lmu6rh` and `mcm1er`.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Windows case-insensitive path keys and CLI alias parity

- [ ] E-01 Apply `os.path.normcase` to Windows path lookup and deduplication keys in `src/pubrun/reconcile/engine.py`, `src/pubrun/__main__.py`, and `src/pubrun/capture/file_io.py`
  - Depends on: none
  - Expected outcome: `_norm_nonresolving` in `src/pubrun/reconcile/engine.py` and `_norm_run_dir_key` in `src/pubrun/__main__.py` return `os.path.normcase(os.path.normpath(os.path.abspath(str(path))))` on Windows (consistent with `_canonical_root_key` and `roots._path_key`); `_record_dedup_key` and pending-registration key construction (`p_key`) in `src/pubrun/capture/file_io.py` apply `os.path.normcase` to the path component on `win32` while preserving original display casing in the serialized `record["path"]`.
  - Execution state: pending
- [ ] E-02 Add `config_extra` positional argument and `--all` flag to `report_parser` in `src/pubrun/__main__.py`
  - Depends on: E-01
  - Expected outcome: The hidden backward-compatibility `pubrun report` subcommand accepts `pubrun report run config <RUN>` and `pubrun report config --all` identically to `pubrun show`.
  - Execution state: pending

### Task group 2: Python 3.10 `mypy` compatibility and CI gate

- [ ] E-03 Fix `toml_mod` redefinition in `src/pubrun/__init__.py::_read_pyproject_project_meta` and add a `mypy --python-version 3.10` step to `.github/workflows/ci.yml`
  - Depends on: none
  - Expected outcome: `_read_pyproject_project_meta` imports `tomllib` / `tomli` into distinct local aliases (`_tomllib` / `_tomli`) before assigning to `toml_mod` so `mypy --python-version 3.10` passes with 0 errors across all source files, and `.github/workflows/ci.yml` `typecheck` job runs `mypy --python-version 3.10` alongside the existing Linux, Windows, and macOS typecheck steps.
  - Execution state: pending

### Task group 3: Regression tests and whole-Set validation

- [ ] E-04 Add behavioral regression tests in `tests/test_reconcile_core.py` and `tests/test_compatibility.py`
  - Depends on: E-01, E-02, E-03
  - Expected outcome: `tests/test_reconcile_core.py` verifies case-insensitive run-dir deduplication and observation lookup under Windows `normcase` semantics; `tests/test_compatibility.py` verifies Windows case-insensitive `file_io` pending/dedup matching and CLI `_norm_run_dir_key`, `pubrun report run config <RUN>` and `pubrun report config --all` CLI parity, and the presence of the `mypy --python-version 3.10` step in `.github/workflows/ci.yml`.
  - Execution state: pending
- [ ] E-05 Run whole-Set regression and cross-platform typecheck validation across the combined tree
  - Depends on: E-04
  - Expected outcome: Full test suite (`pytest tests/ -v -p randomly`) and all four `mypy` invocations (`mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`) pass with exit code 0 after `lmu6rh`, `mcm1er`, and `hs7ist` changes are all present.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/roots.py::_path_key` and `src/pubrun/__main__.py::_canonical_root_key` normalize path keys with `os.path.normcase` on `sys.platform == "win32"`.
- `src/pubrun/__main__.py` routes both `"show"` and `"report"` through the same dispatch branch reading `args.config_extra` and `args.all`.
- `pyproject.toml` declares `requires-python = ">=3.8"`, while installed `mypy` 2.x supports `--python-version 3.10` as its lowest target floor, catching `<3.11` type-checking branches (`tomli`, `importlib.resources` fallbacks) that Python 3.12 `mypy` treats as unreachable.
- `tests/test_compatibility.py` already parses `.github/workflows/ci.yml` job steps without PyYAML and verifies cross-platform/matrix invariants.

## Findings

| ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| `COMPAT-07` | Medium | Low (Functionality) | Software Engineer | `_norm_nonresolving` (`reconcile/engine.py`), `_norm_run_dir_key` (`__main__.py`), and `file_io.py` pending/dedup keys omit `os.path.normcase` on Windows, causing mixed-case equivalent paths to miss lookups or duplicate records. |
| `COMPAT-08` | Low | Low (Usability) | Power User / Integrator | Hidden backward-compatibility alias `report_parser` in `src/pubrun/__main__.py` omits `config_extra` and `--all`, breaking `pubrun report run config <RUN>` and `pubrun report config --all`. |
| `COMPAT-09` | Medium | Low (Complexity) | Software Engineer | `mypy --python-version 3.10` fails on `src/pubrun/__init__.py::_read_pyproject_project_meta` (`Name "toml_mod" already defined [no-redef]`), and CI `typecheck` runs `mypy` only under Python 3.12 so `<3.11` branches go unchecked. |

## Proposed changes (ordered, validatable)

1. `src/pubrun/reconcile/engine.py`, `src/pubrun/__main__.py`, and `src/pubrun/capture/file_io.py`:
   - Normalize lookup/deduplication keys with `os.path.normcase` when `sys.platform == "win32"` (preserving original casing in stored manifest/display paths).
2. `src/pubrun/__main__.py`:
   - Add `config_extra` (`nargs="?"`) and `--all` (`action="store_true"`) to `report_parser`, matching `show_parser`.
3. `src/pubrun/__init__.py` and `.github/workflows/ci.yml`:
   - Refactor `_read_pyproject_project_meta` to bind `import tomllib as _tomllib; toml_mod = _tomllib` and `import tomli as _tomli; toml_mod = _tomli`.
   - Add a `Type-check (Python 3.10 floor)` step running `mypy --python-version 3.10` to the `typecheck` job in `.github/workflows/ci.yml`.
4. `tests/test_reconcile_core.py` and `tests/test_compatibility.py`:
   - Add behavioral regression tests for Windows case-insensitive keys, `pubrun report` alias parity, and CI `typecheck` Python 3.10 coverage.
5. Run the combined whole-Set test and typecheck validation suite.

## Deferred / out of scope (with reason)

None in this child plan; `COMPAT-10` is documented in the orchestrator (`d6gyw9`).

## Scope check

- Over-scope: none. Changes stay within the 5 targeted production/CI files and 2 test files.
- Under-scope: none. Covers `COMPAT-07`, `COMPAT-08`, `COMPAT-09`, and whole-Set validation for `a1128-compat`.

## Required tests / validation

Run `pytest tests/test_reconcile_core.py tests/test_compatibility.py tests/test_file_io_provenance.py tests/test_show_config.py -v`, then whole-Set validation: `pytest tests/ -v -p randomly`, `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`.

## Spec / documentation sync

N/A: no public API, schema version, or documented flag contract changes; this restores documented parity and CI typecheck coverage.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff src/pubrun/reconcile/engine.py src/pubrun/__main__.py src/pubrun/capture/file_io.py` showing `os.path.normcase` on Windows lookup/dedup keys, plus passing `pytest tests/test_reconcile_core.py tests/test_file_io_provenance.py -v` output.
  - Observed evidence:
  - Result: pending
- [ ] V-02 validates E-02
  - Required evidence: Paste `git diff src/pubrun/__main__.py` showing `config_extra` and `--all` added to `report_parser`, plus passing `pytest tests/test_show_config.py tests/test_compatibility.py -v` output covering `pubrun report run config` and `pubrun report config --all`.
  - Observed evidence:
  - Result: pending
- [ ] V-03 validates E-03
  - Required evidence: Paste `git diff src/pubrun/__init__.py .github/workflows/ci.yml` and the pasted output of `mypy --no-incremental --cache-dir=/dev/null --python-version 3.10` showing `Success: no issues found`.
  - Observed evidence:
  - Result: pending
- [ ] V-04 validates E-04
  - Required evidence: Paste `pytest tests/test_reconcile_core.py tests/test_compatibility.py -v` output listing the newly added tests passing.
  - Observed evidence:
  - Result: pending
- [ ] V-05 validates E-05
  - Required evidence: Paste the summary output of `pytest tests/ -v -p randomly` and the exit-0 output of `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution requires human approval. Commit only modified Scope-Paths through `aw commit`, paste actual test runner output in Observed evidence, and transition this IPD to `.aw/records/plans/executed/` only after all `E-*` and `V-*` gates pass.
