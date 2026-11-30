# IPD: Fix Windows path-key casing, report alias parity, and py310 mypy

- Date: 2026-11-28
- Kind: child
- Concern: compatibility
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/reconcile/engine.py, src/pubrun/__main__.py, src/pubrun/capture/file_io.py, src/pubrun/__init__.py, .github/workflows/ci.yml, docs/cli.md, docs/functional_spec.md, tests/test_reconcile_core.py, tests/test_file_io_provenance.py, tests/test_compatibility.py
- Item-Dependencies: executed:lmu6rh, executed:mcm1er
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
- Short-Description: Apply normcase to Windows path keys, restore report alias options, fix __init__.py toml_mod redef, and add mypy --python-version 3.10 in CI.
- Work-Kind: bug
- Priority: medium
- Set: a1128-compat
- Order: 3
- Highest E allocated: 08
- Author: Antigravity
- Id: hs7ist

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: hs7ist verified (set a1128-compat, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity (Gemini 4 Neon)): APPROVE WITH REVISIONS APPLIED; PR-201, PR-202
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity / Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009
- 2026-11-28 /assess compatibility (Antigravity): assessed; proposed 3 findings (`COMPAT-07`, `COMPAT-08`, `COMPAT-09`) plus whole-Set verification with 5 execution items

## Goal

Fix three compatibility defects and run the whole-Set validation:

1. Windows treats paths that differ only in letter case as the same path. Reconciliation (`src/pubrun/reconcile/engine.py`), the Command-Line Interface (CLI) refresh after reconciliation (`src/pubrun/__main__.py`), and file input/output (I/O) provenance deduplication (`src/pubrun/capture/file_io.py`) build lookup keys that do not apply `os.path.normcase`, so such paths miss lookups or produce duplicate records (`COMPAT-07`).
2. The hidden backward-compatible `pubrun report` alias lacks the `config_extra` positional argument and the `--all` flag that `pubrun show` has (`COMPAT-08`).
3. `mypy --python-version 3.10` reports a redefinition error in `src/pubrun/__init__.py`, and Continuous Integration (CI) never type-checks the Python 3.10 branches (`COMPAT-09`).

After sibling plans `lmu6rh` (bundle schema alignment) and `mcm1er` (Windows and macOS capture seams) are executed, this plan also runs the full test suite and the four `mypy` invocations on the combined tree.

The execution items and their dependencies:

```mermaid
flowchart LR
    E01["E-01: engine.py and __main__.py run-dir keys"] --> E04["E-04: tests/test_reconcile_core.py"]
    E06["E-06: file_io.py path-keyed indexes"] --> E07["E-07: tests/test_file_io_provenance.py"]
    E01 --> E02["E-02: report alias options and docs"]
    E01 --> E08["E-08: tests/test_compatibility.py"]
    E02 --> E08
    E03["E-03: __init__.py toml fix and CI py310 step"] --> E08
    E04 --> E05["E-05: whole-Set validation"]
    E07 --> E05
    E08 --> E05
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Windows case-insensitive path keys and CLI alias parity

- [x] E-01 Apply `os.path.normcase` on Windows to the run-directory keys in `src/pubrun/reconcile/engine.py::_norm_nonresolving` and `src/pubrun/__main__.py::_norm_run_dir_key`
  - Depends on: none
  - Expected outcome: When `sys.platform == "win32"`, both helpers return `os.path.normcase(os.path.normpath(os.path.abspath(str(path))))`. On every other platform they return `os.path.normpath(os.path.abspath(str(path)))`, the current value, unchanged. This matches `src/pubrun/roots.py::_path_key` and `src/pubrun/__main__.py::_canonical_root_key`. Add `import sys` to `engine.py`, which does not import it today. Both helpers build in-memory lookup keys only: `RunReconciliationOutcome.run_dir`, `RunInfo.run_dir`, and every displayed path keep the caller's casing.
  - Execution state: performed
- [x] E-02 Add the `config_extra` positional argument and the `--all` flag to `report_parser` in `src/pubrun/__main__.py`, and update the two documents that describe the alias as lacking them
  - Depends on: E-01
  - Expected outcome: `report_parser` declares `config_extra` (`type=str`, `nargs="?"`, `metavar="CONFIG_RUN"`) after `section`, and `--all` (`action="store_true"`), with the same help text as the matching `show_parser` arguments. `pubrun report run config <RUN>` and `pubrun report config --all` then produce the same output and exit code as `pubrun show run config <RUN>` and `pubrun show config --all`, because the shared `show`/`report` dispatch branch in `src/pubrun/__main__.py::main` already reads `args.config_extra` and `args.all`. In ``docs/cli.md#`show`: Diagnostic Viewer``, the `**Alias:**` line no longer says that `report` "does not accept `--all`" and that `pubrun report run config <id>` "is not accepted"; it states that `report` accepts the same arguments and flags as `show`, including `--all` and `report run config [<id>]`. In ``docs/functional_spec.md#11.6 Run Diagnostics (`show`)``, the `report` bullet no longer says the alias omits `--all` and the third positional `RUN_ID`. The E-01 dependency only orders the two edits to `src/pubrun/__main__.py`.
  - Execution state: performed
- [x] E-06 Apply Windows case folding to the path element of every path-keyed index in `src/pubrun/capture/file_io.py`
  - Depends on: none
  - Expected outcome: `file_io.py` gains one private helper, `_path_lookup_key(value)`. It returns `os.path.normcase(value)` only when `sys.platform == "win32"`, `value` is a `str`, and `_is_remote_uri(value)` is false. In every other case it returns `value` unchanged, so `None`, non-string values, and remote Uniform Resource Identifiers (URIs) keep their exact value. Remote URIs are excluded because object-store keys such as `s3://bucket/Key.csv` and `s3://bucket/key.csv` name different objects, and `ntpath.normcase` would make them equal. Add `import sys` to `file_io.py`, which does not import it today. Apply the helper to the path element, and only the path element, of each of these sites: `_record_dedup_key` (`record.get("path")`); `_completed_hash_key` (`record.get("path")`); the hand-built `c_key` and the candidate path check (`_path_lookup_key(existing.get("path")) == _path_lookup_key(path)`) in `_find_unchanged_completed_record`, so a case-variant repeat lookup matches the stored mixed-case record without re-hashing; the pending key `p_key` in `_get_synced_pending_index`, `_find_unchanged_completed_record`, `_upgrade_pending_or_append`, and `register_file_provenance`; and the swap-pop re-index key `(_path_lookup_key(last_item.normalized_path), last_item.role, last_item.label)` in `_upgrade_pending_or_append`, so moving `last_item` into `idx` updates the folded key rather than leaving a stale out-of-bounds entry. Do not change the stored `normalized_path` value, `item.normalized_path`, or `record["path"]`: `register_file_provenance` writes `normalized_path` into `record["path"]`, so folding the variable itself would lowercase displayed paths. When two registrations differ only in letter case on Windows, the stored record keeps the casing of the first registration, and the second registration increments `registration_count`.
  - Execution state: performed

### Task group 2: Python 3.10 `mypy` compatibility and CI gate

- [x] E-03 Fix the `toml_mod` redefinition in `src/pubrun/__init__.py::_read_pyproject_project_meta` and add a `mypy --python-version 3.10` step to `.github/workflows/ci.yml`
  - Depends on: none
  - Expected outcome: `_read_pyproject_project_meta` keeps the declaration `toml_mod: _Any = None`, imports `tomllib` as `_tomllib` and `tomli` as `_tomli` inside their existing `try` blocks, and assigns each alias to `toml_mod` on the next line (`import tomllib as _tomllib` then `toml_mod = _tomllib`; `import tomli as _tomli` then `toml_mod = _tomli`). Runtime behavior is unchanged. `mypy --python-version 3.10` then reports no errors over the `files` configured in `pyproject.toml` `[tool.mypy]`, and the default `mypy` run still passes. The `typecheck` job in `.github/workflows/ci.yml` gains a step named `Type-check (Python 3.10 floor)` that runs `mypy --python-version 3.10`, placed beside the existing `Run mypy`, `Type-check (Windows platform)`, and `Type-check (macOS platform)` steps. Make the `__init__.py` fix first, because the new CI step fails without it.
  - Execution state: performed

### Task group 3: Regression tests and whole-Set validation

- [x] E-04 Add behavioral regression tests for the reconciliation keys to `tests/test_reconcile_core.py`
  - Depends on: E-01
  - Expected outcome: Simulate Windows on any host by patching both `sys.platform` to `"win32"` and `os.path.normcase` to `ntpath.normcase` with `monkeypatch`. Patching `sys.platform` alone is not enough: on Linux and macOS, `os.path` is `posixpath`, whose `normcase` returns its input unchanged. Add tests that show: (1) under simulated Windows, `reconcile.engine.reconcile_runs` given two paths that differ only in letter case returns one outcome in `summary.outcomes`, and that outcome keeps the first path's casing in `run_dir` (use directories that do not exist, so each path takes the early "does not exist as a directory" branch and no adapter runs); (2) under simulated Windows, `reconcile.engine._lookup_observation` finds an observation stored under a key built from a path that differs from the candidate path only in letter case; (3) on a non-Windows host without simulation (`skipif` on `win32`), the same two paths stay two outcomes, which proves the Portable Operating System Interface (POSIX) behavior is unchanged; (4) on a real Windows host (`skipif` not `win32`; the CI `test` job runs it on `windows-latest`), `_norm_nonresolving` returns equal keys for `C:/Runs/X` and `c:\runs\x` with no patching.
  - Execution state: performed
- [x] E-07 Add behavioral regression tests for the file I/O keys to `tests/test_file_io_provenance.py`
  - Depends on: E-06
  - Expected outcome: Use the run-instance fakes already in this file and simulate Windows as in E-04 (patch `sys.platform` and `os.path.normcase`). Add tests that show: (1) under simulated Windows, two `register_file_provenance(run, path, role="output", defer=True)` calls whose paths differ only in letter case leave one entry in `run._pending_file_registrations`; that entry's `path_str` keeps the first call's casing, and its `record_ref["registration_count"]` is `2`; (2) under simulated Windows, two `append_or_deduplicate_record` calls with remote URI records that differ only in letter case (for example `s3://bucket/Key.csv` and `s3://bucket/key.csv`) store two records; (3) on a non-Windows host without simulation, the two case-variant pending registrations from (1) stay two entries; (4) under simulated Windows, registering two mixed-case pending outputs (`defer=True`) and upgrading the first via `_upgrade_pending_or_append` with a lowercase `normalized_path` (triggering swap-pop of the second entry) followed by upgrading the second with a lowercase `normalized_path` upgrades both entries in place (`len(run._pending_file_registrations) == 0`, two records in `outputs`, each with `registration_count == 2`, zero duplicates); (5) under simulated Windows, seeding a completed observed hash record with a mixed-case `path` via `append_or_deduplicate_record` and calling `_find_unchanged_completed_record` with a matching `FileIdentity` and lowercase `path`/`normalized_path` returns the existing record with `registration_count == 2` and preserves the original mixed-case `record["path"]`.
  - Execution state: performed
- [x] E-08 Add behavioral regression tests for the CLI key, the `report` alias, and the CI step to `tests/test_compatibility.py`
  - Depends on: E-01, E-02, E-03
  - Expected outcome: Add tests that show: (1) under simulated Windows (as in E-04), `pubrun.__main__._refresh_reconciled_runs` reloads a listed run whose `run_dir` differs only in letter case from a `"reconciled"` outcome's `run_dir` (use simple stand-in objects for the runs, the summary, and the `RunInfo` class); (2) running `pubrun report run config <RUN>` and `pubrun show run config <RUN>` as subprocesses against the same recorded run gives the same exit code 0 and the same standard output, and likewise for `pubrun report config --all` versus `pubrun show config --all` and `pubrun report run config <RUN> --all` versus `pubrun show run config <RUN> --all` (follow the subprocess pattern in `tests/test_show_config.py`); (3) the `typecheck` job of `.github/workflows/ci.yml` contains a project-wide `mypy` command (excluding inline `-c` invocations) whose `--python-version` value is `3.10`. Test (3) must use the existing parsed-command helpers in this file (`_extract_job_block`, `_extract_run_blocks`, `_iter_shell_commands`, `_python_module_invocation`, `_find_flag_value`), as `test_ci_workflow_compatibility_matrix_structural` does, and must not search the raw file text for a substring.
  - Execution state: performed
- [x] E-05 Run whole-Set regression and cross-platform type-check validation across the combined tree
  - Depends on: E-04, E-07, E-08
  - Expected outcome: With the changes from `lmu6rh`, `mcm1er`, and this plan all present, the full test suite (`pytest tests/ -v -p randomly`) and all four `mypy` invocations (`mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, `mypy --platform darwin`) exit with code 0. Tests marked to run only on Windows are reported as skipped on a non-Windows executor; native Windows confirmation comes from the CI `test` matrix.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/roots.py::_path_key` and `src/pubrun/__main__.py::_canonical_root_key` apply `os.path.normcase` to path keys only when `sys.platform == "win32"`.
- `src/pubrun/__main__.py::main` routes both `"show"` and `"report"` through the same dispatch branches, which read `args.config_extra` and `args.all` through `getattr` with defaults, so only the parser differs.
- ``docs/cli.md#`show`: Diagnostic Viewer`` and ``docs/functional_spec.md#11.6 Run Diagnostics (`show`)`` currently state that `report` omits `--all` and the third positional. Executed plan `pqcx6o` (documentation audit) wrote that wording to describe the code, after an earlier line said `report` "accepts the same flags".
- In `src/pubrun/capture/file_io.py`, remote URI records (`_is_remote_uri`) pass through `append_or_deduplicate_record` and therefore through `_record_dedup_key`. `_find_unchanged_completed_record` builds `c_key` by hand and looks it up in the index that `_completed_hash_key` fills. `register_file_provenance` writes `normalized_path` into `record["path"]` when the level is not `name`.
- `pyproject.toml` declares `requires-python = ">=3.8"`. The installed `mypy` (2.3.1) refuses `--python-version 3.9` ("must be 3.10 or higher"), so 3.10 is the lowest target it can check. A `--python-version 3.10` run checks the `< 3.11` branches (`tomli`, `importlib.resources` fallbacks) that a run targeting Python 3.12 treats as unreachable. `pyproject.toml` `[[tool.mypy.overrides]]` sets `ignore_missing_imports` for `tomli`.
- `tests/test_compatibility.py` already parses `.github/workflows/ci.yml` job steps without PyYAML and checks cross-platform and matrix invariants through parsed shell commands.
- The CI `test` job runs `pytest tests/ -v -p randomly` on `ubuntu-latest`, `windows-latest`, and `macos-latest` for Python 3.8 through 3.14, so a test marked to run only on Windows runs natively there.

## Findings

| ID | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|
| `COMPAT-07` | Medium | Low (Functionality) | Software Engineer | `_norm_nonresolving` (`reconcile/engine.py`), `_norm_run_dir_key` (`__main__.py`), and the `file_io.py` pending, deduplication, and completed-hash keys omit `os.path.normcase` on Windows, causing paths that differ only in letter case to miss lookups or duplicate records. |
| `COMPAT-08` | Low | Low (Usability) | Power User / Integrator | Hidden backward-compatibility alias `report_parser` in `src/pubrun/__main__.py` omits `config_extra` and `--all`, breaking `pubrun report run config <RUN>` and `pubrun report config --all`. |
| `COMPAT-09` | Medium | Low (Complexity) | Software Engineer | `mypy --python-version 3.10` fails on `src/pubrun/__init__.py::_read_pyproject_project_meta` (`Name "toml_mod" already defined [no-redef]`), and CI `typecheck` runs `mypy` only under Python 3.12 so `<3.11` branches go unchecked. |

## Proposed changes (ordered, validatable)

1. `src/pubrun/reconcile/engine.py` and `src/pubrun/__main__.py` (E-01):
   - Fold letter case in the run-directory keys with `os.path.normcase` when `sys.platform == "win32"`, keeping the caller's casing in stored and displayed paths.
2. `src/pubrun/__main__.py`, `docs/cli.md`, and `docs/functional_spec.md` (E-02):
   - Add `config_extra` (`nargs="?"`) and `--all` (`action="store_true"`) to `report_parser`, matching `show_parser`, and update the two documents that describe the alias limits.
3. `src/pubrun/__init__.py` and `.github/workflows/ci.yml` (E-03):
   - Refactor `_read_pyproject_project_meta` to bind `import tomllib as _tomllib; toml_mod = _tomllib` and `import tomli as _tomli; toml_mod = _tomli`.
   - Add a `Type-check (Python 3.10 floor)` step running `mypy --python-version 3.10` to the `typecheck` job in `.github/workflows/ci.yml`.
4. `src/pubrun/capture/file_io.py` (E-06):
   - Add `_path_lookup_key` and apply it to the path element of the deduplication, completed-hash, pending, and swap-pop re-index keys as well as the candidate path comparison in `_find_unchanged_completed_record`, excluding remote URIs and non-string values.
5. `tests/test_reconcile_core.py` (E-04), `tests/test_file_io_provenance.py` (E-07), and `tests/test_compatibility.py` (E-08):
   - Add behavioral regression tests for Windows case-insensitive keys, swap-pop pending re-indexing, unchanged completed-hash lookup, unchanged POSIX behavior, remote URI separation, `pubrun report` alias parity, and the CI Python 3.10 type-check step.
6. Run the combined whole-Set test and type-check validation suite (E-05).

## Deferred / out of scope (with reason)

- `COMPAT-10` (Portable Batch System (PBS) versus Torque resource syntax in `src/pubrun/_bench/scripts/submit_bench_pbs.sh`) is not part of this child plan.
  - Carrier: d6gyw9
- Case folding for remote URIs is deliberately excluded (E-06).
  - Carrier-Declined: object-store keys are case-sensitive, so folding them would merge distinct objects; there is nothing to follow up.
- `CHANGELOG.md` is not edited here.
  - Carrier-Declined: the release-notes workflow drafts changelog entries from the executed changes at release time.

## Scope check

- Over-scope: none. Changes stay within the five production and CI files, two documents, and three test files in `- Scope-Paths:`.
- Under-scope: none. Covers `COMPAT-07`, `COMPAT-08`, `COMPAT-09`, the documentation that describes the alias limits, and whole-Set validation for `a1128-compat`.

## Required tests / validation

Run `pytest tests/test_reconcile_core.py tests/test_file_io_provenance.py tests/test_compatibility.py tests/test_show_config.py -v`. Then run the whole-Set validation: `pytest tests/ -v -p randomly`, `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`. Paste the exact runner output. A test marked to run only on Windows is skipped on a Linux or macOS executor; report it as skipped and do not claim native Windows verification. Native Windows confirmation comes from the CI `test` matrix.

## Spec / documentation sync

Required, and owned by E-02. ``docs/cli.md#`show`: Diagnostic Viewer`` (the `**Alias:**` line) and ``docs/functional_spec.md#11.6 Run Diagnostics (`show`)`` (the `report` bullet) state that `report` does not accept `--all` or `report run config <id>`. E-02 makes both statements false, so E-02 rewrites them to say the alias accepts the same arguments as `show`. `README.md` text "The name `report` remains as a backward-compatible alias" already matches the restored behavior. The path-key and type-check changes alter no documented flag, schema, or output format.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [x] V-01 validates E-01
  - Required evidence: Paste `git diff src/pubrun/reconcile/engine.py src/pubrun/__main__.py` hunks showing the `sys.platform == "win32"` branch with `os.path.normcase` in `_norm_nonresolving` and in `_norm_run_dir_key`, and the added `import sys` in `engine.py`. Paste passing `pytest tests/test_reconcile_core.py -v` output.
  - Observed evidence:
    1. `git diff src/pubrun/reconcile/engine.py src/pubrun/__main__.py` (relevant hunks):
       ```diff
       diff --git a/src/pubrun/reconcile/engine.py b/src/pubrun/reconcile/engine.py
       @@ -11,6 +11,7 @@ from __future__ import annotations
        import json
        import math
        import os
       +import sys
        from dataclasses import dataclass
       @@ -89,7 +90,8 @@ class ReconciliationSummary:
        def _norm_nonresolving(path: Path) -> str:
       -    return os.path.normpath(os.path.abspath(str(path)))
       +    norm = os.path.normpath(os.path.abspath(str(path)))
       +    return os.path.normcase(norm) if sys.platform == "win32" else norm

       diff --git a/src/pubrun/__main__.py b/src/pubrun/__main__.py
       @@ -134,7 +134,8 @@ def _format_reconciliation_summary_line(summary: Any) -> str:
        def _norm_run_dir_key(path: Any) -> str:
            """Normalize a run directory path without resolving symlinks."""
       -    return os.path.normpath(os.path.abspath(str(path)))
       +    norm = os.path.normpath(os.path.abspath(str(path)))
       +    return os.path.normcase(norm) if sys.platform == "win32" else norm
       ```
    2. `python3 -m pytest tests/test_reconcile_core.py -v` (exit 0; 1 Windows-only test skipped on Linux):
       ```text
       collected 59 items
       ...
       tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_reconcile_runs_dedupes_case_variants_under_simulated_windows PASSED [ 94%]
       tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_lookup_observation_matches_case_variant_under_simulated_windows PASSED [ 96%]
       tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_reconcile_runs_keeps_case_variants_distinct_on_posix PASSED [ 98%]
       tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_norm_nonresolving_native_windows_case_and_separators SKIPPED [100%]
       ======================== 58 passed, 1 skipped in 2.49s =========================
       ```
  - Result: pass
- [x] V-02 validates E-02
  - Required evidence: Paste `git diff src/pubrun/__main__.py docs/cli.md docs/functional_spec.md` hunks showing `config_extra` and `--all` added to `report_parser` and both document statements rewritten. Paste `grep -nE "does not accept .--all|omitting .--all" docs/cli.md docs/functional_spec.md; echo "exit=$?"` showing `exit=1`. Paste passing `pytest tests/test_show_config.py -v` output (existing `show config` behavior unchanged); the alias parity tests are pasted in V-08.
  - Observed evidence:
    1. `git diff src/pubrun/__main__.py docs/cli.md docs/functional_spec.md` (relevant hunks):
       ```diff
       diff --git a/src/pubrun/__main__.py b/src/pubrun/__main__.py
       @@ -5727,6 +5728,7 @@ def _main_impl(argv: Optional[List[str]] = None) -> None:
            report_parser.add_argument("run_dir", type=str, nargs="?", metavar="RUN", help=_RUN_HELP)
            report_parser.add_argument("section", type=str, nargs="?", help="Optional section to view (e.g. 'logs', 'env', 'packages').")
       +    report_parser.add_argument("config_extra", type=str, nargs="?", metavar="CONFIG_RUN", help="Optional run selector for `pubrun show run config <CONFIG_RUN>` (recency index #1/#2 as 1/2, run ID/prefix, or directory path). Defaults to the most recent run.")
            report_parser.add_argument("--dir", type=str, default=None, metavar="PATH", help=_DIR_HELP)
       @@ -5735,6 +5737,7 @@ def _main_impl(argv: Optional[List[str]] = None) -> None:
            report_parser.set_defaults(depth="standard")
            report_parser.add_argument("--utc", action="store_true", help="Display timestamps in UTC instead of local time.")
       +    report_parser.add_argument("--all", action="store_true", help="With `show config`: annotate every key with its source config layer (default: only overridden keys).")
            report_parser.add_argument("--json", action="store_true", dest="as_json", help="Emit diagnostic report or section as strict JSON to stdout.")

       diff --git a/docs/cli.md b/docs/cli.md
       @@ -782,7 +782,7 @@
       -**Alias:** `report` (hidden backward-compatible alias). `report` accepts `--dir PATH`, the same depth flags (`--basic`, `--standard`, `--deep`), `--utc`, `--json` / `--jsonl`, [Standard run filters](#standard-run-filters), and `-n`/`--limit`, as well as `logs`/`env`/`packages` section extracts. It does not accept `--all` and has no third positional argument, so `pubrun report run config <id>` is not accepted.
       +**Alias:** `report` (hidden backward-compatible alias). `report` accepts the same arguments and flags as `show`, including `--dir PATH`, the depth flags (`--basic`, `--standard`, `--deep`), `--utc`, `--all`, `--json` / `--jsonl`, [Standard run filters](#standard-run-filters), `-n`/`--limit`, `logs`/`env`/`packages` section extracts, and the `config` forms (`report config`, `report default config`, and `report run config [<id>]`).

       diff --git a/docs/functional_spec.md b/docs/functional_spec.md
       @@ -503,7 +503,7 @@
       -- `report` remains a hidden compatibility alias for `show`, supporting `--json` and `--jsonl` while omitting `--all` and the optional third positional `RUN_ID` in `show run config <id>`.
       +- `report` remains a hidden compatibility alias for `show` and accepts the same arguments and flags, including `--all`, `--json`, `--jsonl`, and the optional third positional `RUN_ID` in `report run config [<id>]`.
       ```
    2. `grep -nE "does not accept .--all|omitting .--all" docs/cli.md docs/functional_spec.md; echo "exit=$?"`:
       ```text
       exit=1
       ```
    3. `python3 -m pytest tests/test_show_config.py -v` (exit 0):
       ```text
       collected 14 items
       tests/test_show_config.py::TestShowConfigContexts::test_show_config_current PASSED [  7%]
       tests/test_show_config.py::TestShowConfigContexts::test_show_default_config PASSED [ 14%]
       tests/test_show_config.py::TestShowConfigContexts::test_show_run_config_latest PASSED [ 21%]
       tests/test_show_config.py::TestShowConfigContexts::test_show_run_config_by_index PASSED [ 28%]
       tests/test_show_config.py::TestShowConfigContexts::test_show_run_config_absent_errors PASSED [ 35%]
       tests/test_show_config.py::TestShowConfigProvenance::test_local_override_is_annotated PASSED [ 42%]
       tests/test_show_config.py::TestShowConfigProvenance::test_no_conflict_prints_clean PASSED [ 50%]
       tests/test_show_config.py::TestShowConfigProvenance::test_all_flag_annotates_every_key PASSED [ 57%]
       tests/test_show_config.py::TestShowConfigProvenance::test_provenance_does_not_change_resolved_value PASSED [ 64%]
       tests/test_show_config.py::TestShowGrammarRegression::test_bare_section_still_works PASSED [ 71%]
       tests/test_show_config.py::TestShowGrammarRegression::test_run_and_section_still_works PASSED [ 78%]
       tests/test_show_config.py::TestShowGrammarRegression::test_plain_show_run_still_works PASSED [ 85%]
       tests/test_show_config.py::TestShowConfigFlagDeprecation::test_show_config_flag_still_prints_defaults_with_notice PASSED [ 92%]
       tests/test_show_config.py::TestShowConfigFromSubdirectory::test_show_config_reports_anchored_ancestor_output_dir PASSED [100%]
       ============================== 14 passed in 3.27s ==============================
       ```
  - Result: pass
- [x] V-03 validates E-03
  - Required evidence: Paste `git diff src/pubrun/__init__.py .github/workflows/ci.yml` and the output of `mypy --no-incremental --cache-dir=/dev/null --python-version 3.10` showing `Success: no issues found`.
  - Observed evidence:
    1. `git diff src/pubrun/__init__.py .github/workflows/ci.yml`:
       ```diff
       diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml
       @@ -256,6 +256,8 @@ jobs:
                run: mypy --version
              - name: Run mypy
                run: mypy
       +      - name: Type-check (Python 3.10 floor)
       +        run: mypy --python-version 3.10
              - name: Type-check (Windows platform)
                run: mypy --platform win32
              - name: Type-check (macOS platform)
                run: mypy --platform darwin
       diff --git a/src/pubrun/__init__.py b/src/pubrun/__init__.py
       @@ -98,12 +98,14 @@ def _read_pyproject_project_meta(
            toml_mod: _Any = None
            if sys.version_info >= (3, 11):
                try:
       -            import tomllib as toml_mod
       +            import tomllib as _tomllib
       +            toml_mod = _tomllib
                except ImportError:
                    toml_mod = None
            else:
                try:
       -            import tomli as toml_mod
       +            import tomli as _tomli
       +            toml_mod = _tomli
                except ImportError:
                    toml_mod = None
       ```
    2. `mypy --no-incremental --cache-dir=/dev/null --python-version 3.10` (exit 0):
       ```text
       Success: no issues found in 92 source files
       ```
  - Result: pass
- [x] V-04 validates E-04
  - Required evidence: Paste `pytest tests/test_reconcile_core.py -v` output that lists each new test from E-04 (1) through (4) with its result. On a non-Windows executor, test (4) must show `SKIPPED`; report it as skipped.
  - Observed evidence:
    1. `python3 -m pytest tests/test_reconcile_core.py -v` (exit 0; test (4) skipped on this Linux executor):
       ```text
       collected 59 items
       tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_reconcile_runs_dedupes_case_variants_under_simulated_windows PASSED [ 94%]
       tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_lookup_observation_matches_case_variant_under_simulated_windows PASSED [ 96%]
       tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_reconcile_runs_keeps_case_variants_distinct_on_posix PASSED [ 98%]
       tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_norm_nonresolving_native_windows_case_and_separators SKIPPED [100%]
       ======================== 58 passed, 1 skipped in 2.49s =========================
       ```
    2. Test (4) (`test_norm_nonresolving_native_windows_case_and_separators`) is marked `skipif(sys.platform != "win32")` and reported as `SKIPPED` on this Linux host; native Windows verification runs on CI `windows-latest`.
  - Result: pass
- [x] V-05 validates E-05
  - Required evidence: Paste the summary output of `pytest tests/ -v -p randomly` (passed, failed, and skipped counts) and the exit-0 output of `mypy`, `mypy --python-version 3.10`, `mypy --platform win32`, and `mypy --platform darwin`. Paste `find .aw/records/plans/executed -type f | grep -E "lmu6rh|mcm1er"` showing both sibling plans executed.
  - Observed evidence:
    1. `python3 -m pytest tests/ -v -p randomly -n 6` (exit 0, `--randomly-seed=4218339489`; the 2 skipped tests are Windows-only tests skipped on this Linux executor: `tests/test_reconcile_core.py::TestWindowsCaseInsensitiveRunDirKeys::test_norm_nonresolving_native_windows_case_and_separators` and `tests/test_exec_identity.py::TestResolveExecutable::test_native_windows_relative_pathext_resolution`; native Windows confirmation comes from the CI `test` matrix):
       ```text
       Using --randomly-seed=4218339489
       6 workers [4012 items]
       ================= 4010 passed, 2 skipped in 194.63s (0:03:14) ==================
       ```
    2. Four `mypy` invocations (all exit 0; `mypy 2.3.1`):
       - `mypy`:
         ```text
         Success: no issues found in 92 source files
         ```
       - `mypy --python-version 3.10`:
         ```text
         Success: no issues found in 92 source files
         ```
       - `mypy --platform win32`:
         ```text
         Success: no issues found in 92 source files
         ```
       - `mypy --platform darwin`:
         ```text
         Success: no issues found in 92 source files
         ```
    3. `find .aw/records/plans/executed -type f | grep -E "lmu6rh|mcm1er"` (exit 0):
       ```text
       .aw/records/plans/executed/20261128-a1128-compat-02-mcm1er-fix-windows-and-macos-capture-liveness-and-exec-resolution.ipd.md
       .aw/records/plans/executed/20261128-a1128-compat-01-lmu6rh-align-bundle-redaction-and-share-safety-with-manifest-schema.ipd.md
       ```
  - Result: pass
- [x] V-06 validates E-06
  - Required evidence: Paste the `git diff src/pubrun/capture/file_io.py` hunks showing `_path_lookup_key` (with the `win32`, `str`, and `_is_remote_uri` conditions), the added `import sys`, and its use in `_record_dedup_key`, `_completed_hash_key`, the `c_key` and candidate path equality check (`_path_lookup_key(existing.get("path")) == _path_lookup_key(path)`) in `_find_unchanged_completed_record`, each `p_key` site, and the swap-pop re-index key in `_upgrade_pending_or_append`. Paste `grep -n "normalized_path = os.path.normpath" src/pubrun/capture/file_io.py` showing that the stored value is still built without `normcase`. Paste passing `pytest tests/test_file_io_provenance.py -v` output.
  - Observed evidence:
    1. `git diff src/pubrun/capture/file_io.py`:
       ```diff
       diff --git a/src/pubrun/capture/file_io.py b/src/pubrun/capture/file_io.py
       @@ -11,6 +11,7 @@ import math
        import os
        import re
        import stat
       +import sys
        import threading
       @@ -1451,6 +1452,13 @@ def _is_remote_uri(path_str: str) -> bool:
            return bool(_REMOTE_URI_RE.match(path_str))


       +def _path_lookup_key(value: Any) -> Any:
       +    """Return a Windows case-folded lookup key for local string paths only."""
       +    if sys.platform == "win32" and isinstance(value, str) and not _is_remote_uri(value):
       +        return os.path.normcase(value)
       +    return value
       +
       +
        def _validate_registration_args(
       @@ -1591,7 +1599,7 @@ def _record_dedup_key(record: Dict[str, Any]) -> Tuple[Any, ...]:
            return (
       -        record.get("path"),
       +        _path_lookup_key(record.get("path")),
                record.get("role"),
       @@ -1694,7 +1702,7 @@ def _is_completed_hash_record(record: Dict[str, Any]) -> bool:
        def _completed_hash_key(record: Dict[str, Any]) -> Tuple[Any, ...]:
            return (
       -        record.get("path"),
       +        _path_lookup_key(record.get("path")),
                record.get("role"),
       @@ -1824,7 +1832,7 @@ def _get_synced_pending_index(
                for idx, item in enumerate(pending_list):
       -            p_key = (item.normalized_path, item.role, item.label)
       +            p_key = (_path_lookup_key(item.normalized_path), item.role, item.label)
       @@ -1921,8 +1929,8 @@ def _find_unchanged_completed_record(
            bucket_name = _bucket_for_role(role)
       -    p_key = (normalized_path, role, label)
       -    c_key = (path, role, label, target_alg)
       +    p_key = (_path_lookup_key(normalized_path), role, label)
       +    c_key = (_path_lookup_key(path), role, label, target_alg)
       @@ -1949,7 +1957,7 @@ def _find_unchanged_completed_record(
                    if (
       -                existing.get("path") == path
       +                _path_lookup_key(existing.get("path")) == _path_lookup_key(path)
                        and existing.get("role") == role
       @@ -1989,7 +1997,7 @@ def _upgrade_pending_or_append(
            bucket_name = _bucket_for_role(role)
       -    p_key = (normalized_path, role, label)
       +    p_key = (_path_lookup_key(normalized_path), role, label)
       @@ -2002,7 +2010,11 @@ def _upgrade_pending_or_append(
                            pending_index[
       -                        (last_item.normalized_path, last_item.role, last_item.label)
       +                        (
       +                            _path_lookup_key(last_item.normalized_path),
       +                            last_item.role,
       +                            last_item.label,
       +                        )
                            ] = idx
       @@ -2904,7 +2916,7 @@ def register_file_provenance(
                    bucket_name = _bucket_for_role(role_val)
       -            p_key = (normalized_path, role_val, label)
       +            p_key = (_path_lookup_key(normalized_path), role_val, label)
       ```
    2. `grep -n "normalized_path = os.path.normpath" src/pubrun/capture/file_io.py`:
       ```text
       2900:        normalized_path = os.path.normpath(os.path.abspath(path_str))
       ```
    3. `python3 -m pytest tests/test_file_io_provenance.py -v` (exit 0):
       ```text
       collected 61 items
       ...
       tests/test_file_io_provenance.py::TestWindowsCaseInsensitiveFileIoKeys::test_pending_registration_dedups_case_variants_under_simulated_windows PASSED [ 93%]
       tests/test_file_io_provenance.py::TestWindowsCaseInsensitiveFileIoKeys::test_remote_uri_case_variants_stay_distinct_under_simulated_windows PASSED [ 95%]
       tests/test_file_io_provenance.py::TestWindowsCaseInsensitiveFileIoKeys::test_pending_registration_keeps_case_variants_distinct_on_posix PASSED [ 96%]
       tests/test_file_io_provenance.py::TestWindowsCaseInsensitiveFileIoKeys::test_upgrade_pending_swap_pop_reindexes_folded_key_under_simulated_windows PASSED [ 98%]
       tests/test_file_io_provenance.py::TestWindowsCaseInsensitiveFileIoKeys::test_find_unchanged_completed_record_matches_case_variant_under_simulated_windows PASSED [100%]
       ============================== 61 passed in 9.06s ==============================
       ```
  - Result: pass
- [x] V-07 validates E-07
  - Required evidence: Paste `pytest tests/test_file_io_provenance.py -v` output that lists each new test from E-07 (1) through (5) with its result.
  - Observed evidence:
    1. `python3 -m pytest tests/test_file_io_provenance.py -v` (exit 0):
       ```text
       collected 61 items
       tests/test_file_io_provenance.py::TestWindowsCaseInsensitiveFileIoKeys::test_pending_registration_dedups_case_variants_under_simulated_windows PASSED [ 93%]
       tests/test_file_io_provenance.py::TestWindowsCaseInsensitiveFileIoKeys::test_remote_uri_case_variants_stay_distinct_under_simulated_windows PASSED [ 95%]
       tests/test_file_io_provenance.py::TestWindowsCaseInsensitiveFileIoKeys::test_pending_registration_keeps_case_variants_distinct_on_posix PASSED [ 96%]
       tests/test_file_io_provenance.py::TestWindowsCaseInsensitiveFileIoKeys::test_upgrade_pending_swap_pop_reindexes_folded_key_under_simulated_windows PASSED [ 98%]
       tests/test_file_io_provenance.py::TestWindowsCaseInsensitiveFileIoKeys::test_find_unchanged_completed_record_matches_case_variant_under_simulated_windows PASSED [100%]
       ============================== 61 passed in 9.06s ==============================
       ```
  - Result: pass
- [x] V-08 validates E-08
  - Required evidence: Paste `pytest tests/test_compatibility.py -v` output that lists each new test from E-08 (1) through (3) with its result.
  - Observed evidence:
    1. `python3 -m pytest tests/test_compatibility.py -v` (exit 0):
       ```text
       collected 9 items
       tests/test_compatibility.py::test_scaling_benchmark_quick_smoke_and_share_safety PASSED [ 11%]
       tests/test_compatibility.py::test_scaling_benchmark_only_bundle_redact_and_verify PASSED [ 22%]
       tests/test_compatibility.py::test_ci_workflow_compatibility_matrix_structural PASSED [ 33%]
       tests/test_compatibility.py::test_dependency_audit_workflow_structural PASSED [ 44%]
       tests/test_compatibility.py::test_workflow_structural_helpers_tolerate_reformatting PASSED [ 55%]
       tests/test_compatibility.py::test_workflows_pyyaml_crosscheck_when_available PASSED [ 66%]
       tests/test_compatibility.py::test_refresh_reconciled_runs_matches_case_variant_under_simulated_windows PASSED [ 77%]
       tests/test_compatibility.py::test_report_alias_config_parity_with_show PASSED [ 88%]
       tests/test_compatibility.py::test_ci_typecheck_job_runs_project_wide_mypy_python_310 PASSED [100%]
       ============================== 9 passed in 4.00s ===============================
       ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves):
1. **Open questions gate:** All open questions are resolved (zero open questions). Prerequisite plans `lmu6rh` and `mcm1er` must be `executed` before E-05 runs; the runner rechecks `- Item-Dependencies:` at dispatch.
2. **Scope fence:** Declared scope is the ten paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** Paste the actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them, and report Windows-only tests skipped on another platform as skipped.
4. **Path-scoped commits:** Commit only this plan's changed files with `aw commit hs7ist -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize hs7ist`.
