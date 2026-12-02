# IPD: Export register_metadata and register_seed from every import mode

- Date: 2026-11-30
- Kind: child
- Concern: After child `7322ph`, `register_metadata` and `register_seed` exist only in `pubrun.core`. `import pubrun` and the six import-mode modules (`pubrun.auto`, `pubrun.full`, `pubrun.noauto`, `pubrun.nopatch`, `pubrun.noconsole`, `pubrun.minimal`) each list the public names separately, so a user writing `pubrun.register_seed(42)` would get `AttributeError`.
- Scope: Add both names to the root package's lazy-export table, root import, `__all__`, and docstring in `src/pubrun/__init__.py`, and to the `__all__`, core import, and `_pkg.<name> = <name>` assignments in each of the six mode modules. Update the export tests in `tests/test_import_modes.py`.
- Scope-Paths: src/pubrun/__init__.py, src/pubrun/auto.py, src/pubrun/full.py, src/pubrun/noauto.py, src/pubrun/nopatch.py, src/pubrun/noconsole.py, src/pubrun/minimal.py, tests/test_import_modes.py
- Item-Dependencies: executed:7322ph
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: feature
- Priority: low
- From-Backlog: nwua8b
- Set: reg-meta
- Order: 2
- Highest E allocated: 04
- Author: Claude Opus 5.5
- Id: uf51ef
- Approval: 2026-12-02, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-002
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Make `pubrun.register_metadata` and `pubrun.register_seed` available, as the same function objects defined in `src/pubrun/core.py`, through every public Application Programming Interface (API) import path:

- `import pubrun` (root import, which binds names from `src/pubrun/core.py` directly).
- Attribute access that reaches the Python Enhancement Proposal (PEP) 562 module `src/pubrun/__init__.py::__getattr__` (the lazy path through `src/pubrun/__init__.py::_CORE_EXPORT_NAMES` and `src/pubrun/__init__.py::_load_core_exports`).
- `import pubrun.<mode> as pubrun` for each of the six modes, which also bind the names onto the parent `pubrun` package.

`pubrun.__all__` and every mode's `__all__` grow from 20 to 22 names.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Root package

- [ ] E-01 Export both names from `src/pubrun/__init__.py`.
  - Add `"register_metadata"` and `"register_seed"` after `"register_output"` in `src/pubrun/__init__.py::_CORE_EXPORT_NAMES`, in the `from pubrun.core import (...)` list and the `g[...] = ...` assignments inside `src/pubrun/__init__.py::_load_core_exports`, in `src/pubrun/__init__.py::__all__`, and in the root-import `from pubrun.core import (...)` list.
  - In the module docstring, change `Public API (``__all__``, 20 symbols)` to `22 symbols` (and lengthen its underline to match) and add two bullets after the `register_output` bullet: ``register_metadata(data, **fields)``: record structured metadata in ``manifest.json`` (``extensions.metadata``), and ``register_seed(value, name)``: record a random seed in ``manifest.json`` (``determinism.registered_seeds``); it does not seed any generator.
  - Depends on: none
  - Expected outcome: `PYTHONPATH=src PUBRUN_IMPORT_MODE=noauto python3 -c "import pubrun, pubrun.core as c; print(len(pubrun.__all__), pubrun.register_metadata is c.register_metadata, pubrun.register_seed is c.register_seed)"` prints `22 True True` without creating a stray `runs/` directory.
  - Execution state: pending

### Task group 2: Import-mode modules

- [ ] E-02 Export both names from the six mode modules: `src/pubrun/auto.py`, `src/pubrun/full.py`, `src/pubrun/noauto.py`, `src/pubrun/nopatch.py`, `src/pubrun/noconsole.py`, and `src/pubrun/minimal.py`.
  - In each file, add both names after `"register_output"` in `__all__` and in the `from pubrun.core import (...)` list, and add `_pkg.register_metadata = register_metadata` and `_pkg.register_seed = register_seed` after `_pkg.register_output = register_output`.
  - Depends on: E-01
  - Expected outcome: Each of the six files lists both names in `__all__`, in `from pubrun.core import (...)`, and in the parent-package `_pkg.*` bindings.
  - Execution state: pending

### Task group 3: Tests

- [ ] E-03 Update the export tests in `tests/test_import_modes.py`.
  - `tests/test_import_modes.py::TestModeAliasApiParity`: add `"register_metadata"` and `"register_seed"` to `_PUBLIC`, so `test_mode_alias_exposes_full_api` checks both names on every mode alias and on the parent package.
  - `tests/test_import_modes.py::TestModePep561AndColdStart::test_mode_submodules_all_dir_version_commit_parity`: change the asserts `data["base_all_len"] == 20` and `data["mod_all_len"] == 20` to `22`.
  - Add one test to `tests/test_import_modes.py::TestModeAliasApiParity` that runs, in a subprocess with `self._clean_env()` and `cwd=str(tmp_path)`, `import pubrun.noauto as pubrun`, `pubrun.start()`, `pubrun.register_metadata(model="resnet50")`, `pubrun.register_seed(42)`, `pubrun.stop()`, and prints the run directory; the test then reads `manifest.json` and asserts `extensions.metadata == {"model": "resnet50"}` and `determinism.registered_seeds == [{"name": "seed", "value": 42}]`. This proves that the exported name reaches the real function, not only that the attribute exists.
  - Add one subprocess test (in `TestModeAliasApiParity` or `TestModePep561AndColdStart`, with `self._clean_env()` and `cwd=str(tmp_path)`) exercising the lazy PEP 562 `__getattr__` path after `importlib.util.find_spec("pubrun")` defers core loading (or clearing `register_metadata`/`register_seed` through `_load_core_exports`), asserting `pubrun.register_metadata is pubrun.core.register_metadata` and `pubrun.register_seed is pubrun.core.register_seed`.
  - Depends on: E-02
  - Expected outcome: The tests verify both names across root import, lazy `__getattr__`, all six import modes, parent-package rebinding, and one end-to-end run.
  - Execution state: pending

- [ ] E-04 Run the required tests 1 to 4.
  - The existing `tests/test_api.py::TestPublicApiRuntimeHelp::test_public_api_symbols_expose_runtime_help_and_examples` iterates over `pubrun.__all__`, so it now also checks that both new docstrings exist and contain an example (child `7322ph` E-03 wrote them). If it fails, stop and report; the docstrings belong to `7322ph`.
  - Depends on: E-03
  - Expected outcome: All four commands pass (collected test counts and `mypy` source-file counts re-derived at execution time).
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/__init__.py` defers core loading when a mode submodule or a spec probe is being imported (`src/pubrun/_bootstrap.py::is_mode_submodule_import_in_progress`, `src/pubrun/_bootstrap.py::is_spec_probe_in_progress`), and otherwise binds the names directly. Both paths must list the same names, and `src/pubrun/__init__.py::_CORE_EXPORT_NAMES` drives the lazy `__getattr__` path.
- Each mode module binds its names onto the parent package because `src/pubrun/__init__.py` deferred, per the comment "Populate the parent pubrun namespace so `from pubrun import X` works".
- `tests/test_import_modes.py` runs import checks in subprocesses because the import mode is process-global.
- `AGENTS.md#Agent execution contract` forbids tests that read source code; the tests here check attributes, identities, `__all__` contents, and a written manifest.
- Pending Set `a1130-bugs` child `92iawz` also edits `src/pubrun/__init__.py` (in the spec-probe boot path, disjoint from the export lists). The runner integrates each lane through its merge-and-revalidate gate.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `RM-03` | api-design | Low | Low | Naive User | Without this plan the two new functions are reachable only as `pubrun.core.register_metadata` and `pubrun.core.register_seed`, not through `pubrun` or any import mode. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/__init__.py`): root exports, lazy `__getattr__` table, and docstring.
2. `E-02` (six mode modules): mode exports and parent-package bindings.
3. `E-03` (`tests/test_import_modes.py`): export tests, lazy `__getattr__` test, and one end-to-end run.
4. `E-04`: required tests and PEP 561 / multi-platform `mypy` checks.

## Deferred / out of scope (with reason)

- none.

## Scope check

- Over-scope: none.
- Under-scope: none. The Scope-Paths are the seven files that list the public names, plus their test file `tests/test_import_modes.py`. The seven were found by `grep -rln "register_output" src/pubrun` during authoring (`src/pubrun/capture/file_io.py`, `src/pubrun/exec_wrapper/runner.py`, and `src/pubrun/report/reproducibility.py` also match, but only as a `registration_source` value, not as an export list).

## Required tests / validation

1. `python3 -m pytest tests/test_import_modes.py tests/test_api.py -v --no-cov -p randomly`
2. `PYTHONPATH=src PUBRUN_IMPORT_MODE=noauto python3 -c "import pubrun, pubrun.core as c; print(len(pubrun.__all__), pubrun.register_metadata is c.register_metadata, pubrun.register_seed is c.register_seed)"`
3. `python3 -m pytest tests/ -q --no-cov -p randomly`
4. All Continuous Integration (CI) `typecheck` commands from `.github/workflows/ci.yml#typecheck`:
   - `mypy && mypy --python-version 3.10 && mypy --platform win32 && mypy --platform darwin`
   - `MYPYPATH=src python3 -m mypy --config-file /dev/null --strict --no-implicit-reexport --follow-imports=silent -c "from typing import Optional; import pubrun.auto, pubrun.full, pubrun.noauto, pubrun.nopatch, pubrun.noconsole, pubrun.minimal; v1: str = pubrun.auto.__version__; c1: Optional[str] = pubrun.auto.__commit__; v2: str = pubrun.full.__version__; c2: Optional[str] = pubrun.full.__commit__; v3: str = pubrun.noauto.__version__; c3: Optional[str] = pubrun.noauto.__commit__; v4: str = pubrun.nopatch.__version__; c4: Optional[str] = pubrun.nopatch.__commit__; v5: str = pubrun.noconsole.__version__; c5: Optional[str] = pubrun.noconsole.__commit__; v6: str = pubrun.minimal.__version__; c6: Optional[str] = pubrun.minimal.__commit__; pubrun.noauto.start(); pubrun.noauto.register_metadata(a=1); pubrun.noauto.register_seed(42); pubrun.noauto.stop()"`
5. CI matrix: import paths are listed in `AGENTS.md#Matrix-validation discipline` as needing the full matrix (3 operating systems by Python 3.8 to 3.14). The executor does not push; the maintainer pushes and confirms the matrix.

## Spec / documentation sync

No `.spec.md` governs the export list. The `src/pubrun/__init__.py` docstring is updated here; the reference docs are child `1t6oy6`.

## Open questions

- none.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste `git diff -- src/pubrun/__init__.py` and the output of required test 2, which must be `22 True True` (without creating a `runs/` directory in the repository root).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `git diff -- src/pubrun/auto.py src/pubrun/full.py src/pubrun/noauto.py src/pubrun/nopatch.py src/pubrun/noconsole.py src/pubrun/minimal.py` showing both names added to `__all__`, `from pubrun.core import (...)`, and `_pkg.*` bindings in all six files, plus the `PASSED` lines from required test 1 covering mode-alias API parity across all six modes.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `git diff -- tests/test_import_modes.py` and the `PASSED` lines from required test 1 covering all six mode `__all__`/dir/version/commit parity tests, `tests/test_api.py::TestModuleExports` (`__all__` completeness), the lazy PEP 562 `__getattr__` test, and the new `pubrun.noauto` end-to-end test (which starts and stops its own run in a subprocess created by E-03).
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste the `PASSED` line covering runtime help/docstring examples from required test 1, the final summary line of required test 3 (re-derived count, zero failed), and the outputs (`Success: no issues found in <N> source files`, `<N>` re-derived at execution time) and exit codes `0` of all five `mypy` runs in required test 4 (default, `--python-version 3.10`, `--platform win32`, `--platform darwin`, and the PEP 561 `--strict --no-implicit-reexport` mode-submodule check). State that the CI matrix confirmation (required test 5) is outstanding until the maintainer pushes.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** No open questions.
2. **Scope fence:** Edit only the eight files in `- Scope-Paths:`. Do not change `src/pubrun/core.py`; if `pubrun.core.register_metadata` or `pubrun.core.register_seed` is missing or its docstring lacks an example, stop and report, because child `7322ph` owns them. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and never report the CI matrix result before it exists.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit uf51ef -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize uf51ef --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
