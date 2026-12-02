# IPD: Export register_metadata and register_seed from every import mode

- Date: 2026-11-30
- Kind: child
- Concern: After child `7322ph`, `register_metadata` and `register_seed` exist only in `pubrun.core`. `import pubrun` and the six import-mode modules (`pubrun.auto`, `pubrun.full`, `pubrun.noauto`, `pubrun.nopatch`, `pubrun.noconsole`, `pubrun.minimal`) each list the public names separately, so a user writing `pubrun.register_seed(42)` would get `AttributeError`.
- Scope: Add both names to the root package's lazy-export table, root import, `__all__`, and docstring in `src/pubrun/__init__.py`, and to the `__all__`, core import, and `_pkg.<name> = <name>` assignments in each of the six mode modules. Update the export tests in `tests/test_import_modes.py`.
- Scope-Paths: src/pubrun/__init__.py, src/pubrun/auto.py, src/pubrun/full.py, src/pubrun/noauto.py, src/pubrun/nopatch.py, src/pubrun/noconsole.py, src/pubrun/minimal.py, tests/test_import_modes.py
- Item-Dependencies: executed:7322ph
- Status: executed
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

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: uf51ef verified (set reg-meta, attempt 1).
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

- [x] E-01 Export both names from `src/pubrun/__init__.py`.
  - Add `"register_metadata"` and `"register_seed"` after `"register_output"` in `src/pubrun/__init__.py::_CORE_EXPORT_NAMES`, in the `from pubrun.core import (...)` list and the `g[...] = ...` assignments inside `src/pubrun/__init__.py::_load_core_exports`, in `src/pubrun/__init__.py::__all__`, and in the root-import `from pubrun.core import (...)` list.
  - In the module docstring, change `Public API (``__all__``, 20 symbols)` to `22 symbols` (and lengthen its underline to match) and add two bullets after the `register_output` bullet: ``register_metadata(data, **fields)``: record structured metadata in ``manifest.json`` (``extensions.metadata``), and ``register_seed(value, name)``: record a random seed in ``manifest.json`` (``determinism.registered_seeds``); it does not seed any generator.
  - Depends on: none
  - Expected outcome: `PYTHONPATH=src PUBRUN_IMPORT_MODE=noauto python3 -c "import pubrun, pubrun.core as c; print(len(pubrun.__all__), pubrun.register_metadata is c.register_metadata, pubrun.register_seed is c.register_seed)"` prints `22 True True` without creating a stray `runs/` directory.
  - Execution state: performed

### Task group 2: Import-mode modules

- [x] E-02 Export both names from the six mode modules: `src/pubrun/auto.py`, `src/pubrun/full.py`, `src/pubrun/noauto.py`, `src/pubrun/nopatch.py`, `src/pubrun/noconsole.py`, and `src/pubrun/minimal.py`.
  - In each file, add both names after `"register_output"` in `__all__` and in the `from pubrun.core import (...)` list, and add `_pkg.register_metadata = register_metadata` and `_pkg.register_seed = register_seed` after `_pkg.register_output = register_output`.
  - Depends on: E-01
  - Expected outcome: Each of the six files lists both names in `__all__`, in `from pubrun.core import (...)`, and in the parent-package `_pkg.*` bindings.
  - Execution state: performed

### Task group 3: Tests

- [x] E-03 Update the export tests in `tests/test_import_modes.py`.
  - `tests/test_import_modes.py::TestModeAliasApiParity`: add `"register_metadata"` and `"register_seed"` to `_PUBLIC`, so `test_mode_alias_exposes_full_api` checks both names on every mode alias and on the parent package.
  - `tests/test_import_modes.py::TestModePep561AndColdStart::test_mode_submodules_all_dir_version_commit_parity`: change the asserts `data["base_all_len"] == 20` and `data["mod_all_len"] == 20` to `22`.
  - Add one test to `tests/test_import_modes.py::TestModeAliasApiParity` that runs, in a subprocess with `self._clean_env()` and `cwd=str(tmp_path)`, `import pubrun.noauto as pubrun`, `pubrun.start()`, `pubrun.register_metadata(model="resnet50")`, `pubrun.register_seed(42)`, `pubrun.stop()`, and prints the run directory; the test then reads `manifest.json` and asserts `extensions.metadata == {"model": "resnet50"}` and `determinism.registered_seeds == [{"name": "seed", "value": 42}]`. This proves that the exported name reaches the real function, not only that the attribute exists.
  - Add one subprocess test (in `TestModeAliasApiParity` or `TestModePep561AndColdStart`, with `self._clean_env()` and `cwd=str(tmp_path)`) exercising the lazy PEP 562 `__getattr__` path after `importlib.util.find_spec("pubrun")` defers core loading (or clearing `register_metadata`/`register_seed` through `_load_core_exports`), asserting `pubrun.register_metadata is pubrun.core.register_metadata` and `pubrun.register_seed is pubrun.core.register_seed`.
  - Depends on: E-02
  - Expected outcome: The tests verify both names across root import, lazy `__getattr__`, all six import modes, parent-package rebinding, and one end-to-end run.
  - Execution state: performed

- [x] E-04 Run the required tests 1 to 4.
  - The existing `tests/test_api.py::TestPublicApiRuntimeHelp::test_public_api_symbols_expose_runtime_help_and_examples` iterates over `pubrun.__all__`, so it now also checks that both new docstrings exist and contain an example (child `7322ph` E-03 wrote them). If it fails, stop and report; the docstrings belong to `7322ph`.
  - Depends on: E-03
  - Expected outcome: All four commands pass (collected test counts and `mypy` source-file counts re-derived at execution time).
  - Execution state: performed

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

- [x] V-01 validates E-01
  - Required evidence: Paste `git diff -- src/pubrun/__init__.py` and the output of required test 2, which must be `22 True True` (without creating a `runs/` directory in the repository root).
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/__init__.py b/src/pubrun/__init__.py
    index ad1d63d..4817c66 100644
    --- a/src/pubrun/__init__.py
    +++ b/src/pubrun/__init__.py
    @@ -34,7 +34,7 @@ Usage
         import pubrun.noconsole as pubrun # Auto-start; skip console wrapping.
         import pubrun.minimal as pubrun   # No auto-start, no subprocess/console/signal hooks.

    -Public API (``__all__``, 20 symbols)
    +Public API (``__all__``, 22 symbols)
     ------------------------------------
     - ``start(**kwargs)``: Start a tracking run (or merge overrides into the active run).
     - ``stop()``: Stop the active run and write artifacts.
    @@ -52,6 +52,8 @@ Public API (``__all__``, 20 symbols)
     - ``register_file(path, role, ...)``: Register an external input, output, or mixed file.
     - ``register_input(path, ...)``: Register an external input file.
     - ``register_output(path, ...)``: Register an external output file.
    +- ``register_metadata(data, **fields)``: Record structured metadata in ``manifest.json`` (``extensions.metadata``).
    +- ``register_seed(value, name)``: Record a random seed in ``manifest.json`` (``determinism.registered_seeds``); it does not seed any generator.
     - ``subprocess``: Explicit ``subprocess.run`` / ``subprocess.Popen`` provenance wrappers.
     - ``popen(cmd, ...)``: Explicit ``os.popen`` provenance wrapper.
     - ``__version__``: Package version string (lazily resolved via PEP 562).
    @@ -419,6 +421,8 @@ _CORE_EXPORT_NAMES = frozenset({
         "register_file",
         "register_input",
         "register_output",
    +    "register_metadata",
    +    "register_seed",
         "subprocess",
         "popen",
         "_run_lock",
    @@ -447,6 +451,8 @@ def _load_core_exports() -> None:
                 register_file,
                 register_input,
                 register_output,
    +            register_metadata,
    +            register_seed,
                 subprocess,
                 popen,
                 _run_lock,
    @@ -472,6 +478,8 @@ def _load_core_exports() -> None:
             g["register_file"] = register_file
             g["register_input"] = register_input
             g["register_output"] = register_output
    +        g["register_metadata"] = register_metadata
    +        g["register_seed"] = register_seed
             g["subprocess"] = subprocess
             g["popen"] = popen
             g["_run_lock"] = _run_lock
    @@ -515,6 +523,8 @@ __all__ = [
         "register_file",
         "register_input",
         "register_output",
    +    "register_metadata",
    +    "register_seed",
         "subprocess",
         "popen",
         "__version__",
    @@ -613,6 +623,8 @@ elif not _is_mode_import():
             register_file,
             register_input,
             register_output,
    +        register_metadata,
    +        register_seed,
             subprocess,
             popen,
             _run_lock,
    ```
    ```text
    # Required test 2:
    # PYTHONPATH=src PUBRUN_IMPORT_MODE=noauto python3 -c "import pubrun, pubrun.core as c; print(len(pubrun.__all__), pubrun.register_metadata is c.register_metadata, pubrun.register_seed is c.register_seed)" && test ! -e runs && echo "runs_absent=true"
    22 True True
    runs_absent=true
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste `git diff -- src/pubrun/auto.py src/pubrun/full.py src/pubrun/noauto.py src/pubrun/nopatch.py src/pubrun/noconsole.py src/pubrun/minimal.py` showing both names added to `__all__`, `from pubrun.core import (...)`, and `_pkg.*` bindings in all six files, plus the `PASSED` lines from required test 1 covering mode-alias API parity across all six modes.
  - Observed evidence:
    ```diff
    diff --git a/src/pubrun/auto.py b/src/pubrun/auto.py
    index 9500e92..db10e6c 100644
    --- a/src/pubrun/auto.py
    +++ b/src/pubrun/auto.py
    @@ -37,6 +37,8 @@ __all__ = [
         "register_file",
         "register_input",
         "register_output",
    +    "register_metadata",
    +    "register_seed",
         "subprocess",
         "popen",
         "__version__",
    @@ -64,6 +66,8 @@ from pubrun.core import (  # noqa: F401, E402
         register_file,
         register_input,
         register_output,
    +    register_metadata,
    +    register_seed,
         subprocess,
         popen,
         _run_lock,
    @@ -98,6 +102,8 @@ _pkg.open = open
     _pkg.register_file = register_file
     _pkg.register_input = register_input
     _pkg.register_output = register_output
    +_pkg.register_metadata = register_metadata
    +_pkg.register_seed = register_seed
     _pkg.subprocess = subprocess
     _pkg.popen = popen
     _pkg._run_lock = _run_lock
    diff --git a/src/pubrun/full.py b/src/pubrun/full.py
    index bce0ab8..f5e8bce 100644
    --- a/src/pubrun/full.py
    +++ b/src/pubrun/full.py
    @@ -42,6 +42,8 @@ __all__ = [
         "register_file",
         "register_input",
         "register_output",
    +    "register_metadata",
    +    "register_seed",
         "subprocess",
         "popen",
         "__version__",
    @@ -69,6 +71,8 @@ from pubrun.core import (  # noqa: F401, E402
         register_file,
         register_input,
         register_output,
    +    register_metadata,
    +    register_seed,
         subprocess,
         popen,
         _run_lock,
    @@ -103,6 +107,8 @@ _pkg.open = open
     _pkg.register_file = register_file
     _pkg.register_input = register_input
     _pkg.register_output = register_output
    +_pkg.register_metadata = register_metadata
    +_pkg.register_seed = register_seed
     _pkg.subprocess = subprocess
     _pkg.popen = popen
     _pkg._run_lock = _run_lock
    diff --git a/src/pubrun/minimal.py b/src/pubrun/minimal.py
    index 3bb2a76..43e9c2a 100644
    --- a/src/pubrun/minimal.py
    +++ b/src/pubrun/minimal.py
    @@ -37,6 +37,8 @@ __all__ = [
         "register_file",
         "register_input",
         "register_output",
    +    "register_metadata",
    +    "register_seed",
         "subprocess",
         "popen",
         "__version__",
    @@ -64,6 +66,8 @@ from pubrun.core import (  # noqa: F401, E402
         register_file,
         register_input,
         register_output,
    +    register_metadata,
    +    register_seed,
         subprocess,
         popen,
         _run_lock,
    @@ -98,6 +102,8 @@ _pkg.open = open
     _pkg.register_file = register_file
     _pkg.register_input = register_input
     _pkg.register_output = register_output
    +_pkg.register_metadata = register_metadata
    +_pkg.register_seed = register_seed
     _pkg.subprocess = subprocess
     _pkg.popen = popen
     _pkg._run_lock = _run_lock
    diff --git a/src/pubrun/noauto.py b/src/pubrun/noauto.py
    index f764be0..132b3f5 100644
    --- a/src/pubrun/noauto.py
    +++ b/src/pubrun/noauto.py
    @@ -39,6 +39,8 @@ __all__ = [
         "register_file",
         "register_input",
         "register_output",
    +    "register_metadata",
    +    "register_seed",
         "subprocess",
         "popen",
         "__version__",
    @@ -66,6 +68,8 @@ from pubrun.core import (  # noqa: F401, E402
         register_file,
         register_input,
         register_output,
    +    register_metadata,
    +    register_seed,
         subprocess,
         popen,
         _run_lock,
    @@ -101,6 +105,8 @@ _pkg.open = open
     _pkg.register_file = register_file
     _pkg.register_input = register_input
     _pkg.register_output = register_output
    +_pkg.register_metadata = register_metadata
    +_pkg.register_seed = register_seed
     _pkg.subprocess = subprocess
     _pkg.popen = popen
     _pkg._run_lock = _run_lock
    diff --git a/src/pubrun/noconsole.py b/src/pubrun/noconsole.py
    index 8f82b6c..aa5301d 100644
    --- a/src/pubrun/noconsole.py
    +++ b/src/pubrun/noconsole.py
    @@ -50,6 +50,8 @@ __all__ = [
         "register_file",
         "register_input",
         "register_output",
    +    "register_metadata",
    +    "register_seed",
         "subprocess",
         "popen",
         "__version__",
    @@ -78,6 +80,8 @@ from pubrun.core import (  # noqa: F401, E402
         register_file,
         register_input,
         register_output,
    +    register_metadata,
    +    register_seed,
         subprocess,
         popen,
         _run_lock,
    @@ -112,6 +116,8 @@ _pkg.open = open
     _pkg.register_file = register_file
     _pkg.register_input = register_input
     _pkg.register_output = register_output
    +_pkg.register_metadata = register_metadata
    +_pkg.register_seed = register_seed
     _pkg.subprocess = subprocess
     _pkg.popen = popen
     _pkg._run_lock = _run_lock
    diff --git a/src/pubrun/nopatch.py b/src/pubrun/nopatch.py
    index 5cf8227..6a85555 100644
    --- a/src/pubrun/nopatch.py
    +++ b/src/pubrun/nopatch.py
    @@ -36,6 +36,8 @@ __all__ = [
         "register_file",
         "register_input",
         "register_output",
    +    "register_metadata",
    +    "register_seed",
         "subprocess",
         "popen",
         "__version__",
    @@ -63,6 +65,8 @@ from pubrun.core import (  # noqa: F401, E402
         register_file,
         register_input,
         register_output,
    +    register_metadata,
    +    register_seed,
         subprocess,
         popen,
         _run_lock,
    @@ -97,6 +101,8 @@ _pkg.open = open
     _pkg.register_file = register_file
     _pkg.register_input = register_input
     _pkg.register_output = register_output
    +_pkg.register_metadata = register_metadata
    +_pkg.register_seed = register_seed
     _pkg.subprocess = subprocess
     _pkg.popen = popen
     _pkg._run_lock = _run_lock
    ```
    ```text
    tests/test_import_modes.py::TestModeAliasApiParity::test_mode_alias_exposes_full_api[noconsole] PASSED [ 10%]
    tests/test_import_modes.py::TestModeAliasApiParity::test_mode_alias_exposes_full_api[full] PASSED [ 12%]
    tests/test_import_modes.py::TestModeAliasApiParity::test_mode_alias_exposes_full_api[minimal] PASSED [ 12%]
    tests/test_import_modes.py::TestModeAliasApiParity::test_mode_alias_exposes_full_api[noauto] PASSED [ 14%]
    tests/test_import_modes.py::TestModeAliasApiParity::test_mode_alias_exposes_full_api[nopatch] PASSED [ 14%]
    tests/test_import_modes.py::TestModeAliasApiParity::test_mode_alias_exposes_full_api[auto] PASSED [ 15%]
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste `git diff -- tests/test_import_modes.py` and the `PASSED` lines from required test 1 covering all six mode `__all__`/dir/version/commit parity tests, `tests/test_api.py::TestModuleExports` (`__all__` completeness), the lazy PEP 562 `__getattr__` test, and the new `pubrun.noauto` end-to-end test (which starts and stops its own run in a subprocess created by E-03).
  - Observed evidence:
    ```diff
    diff --git a/tests/test_import_modes.py b/tests/test_import_modes.py
    index 188f017..2aaf500 100644
    --- a/tests/test_import_modes.py
    +++ b/tests/test_import_modes.py
    @@ -1073,6 +1073,7 @@ class TestModeAliasApiParity:
             "start", "stop", "annotate", "phase", "diff", "audit_run",
             "tracked_run", "get_current_run", "report", "artifact",
             "print", "open", "register_file", "register_input", "register_output",
    +        "register_metadata", "register_seed",
             "subprocess", "popen",
         ]

    @@ -1278,6 +1279,28 @@ print(json.dumps({{
             assert data["outputs"][0]["registered_before_creation"] is True
             assert data["outputs"][0]["path"] == os.path.abspath(str(out_path))

    +    def test_noauto_alias_register_metadata_and_seed_end_to_end(self, tmp_path):
    +        """pubrun.noauto exports reach the real register_metadata and register_seed functions."""
    +        script = """
    +import pubrun.noauto as pubrun
    +
    +run = pubrun.start()
    +pubrun.register_metadata(model="resnet50")
    +pubrun.register_seed(42)
    +pubrun.stop()
    +print(run.run_dir)
    +"""
    +        result = subprocess.run(
    +            [PYTHON, "-c", script],
    +            capture_output=True, text=True, timeout=20, cwd=str(tmp_path),
    +            env=self._clean_env(),
    +        )
    +        assert result.returncode == 0, f"stderr: {result.stderr}"
    +        run_dir = pathlib.Path(result.stdout.strip().splitlines()[-1])
    +        manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    +        assert manifest["extensions"]["metadata"] == {"model": "resnet50"}
    +        assert manifest["determinism"]["registered_seeds"] == [{"name": "seed", "value": 42}]
    +

     class TestModeModuleBackgroundCapture:
         """Every import mode completes hardware, host, and filesystem capture.
    @@ -1440,8 +1463,8 @@ if mod.get_current_run() is not None:
             )
             assert result.returncode == 0, f"stderr: {result.stderr}"
             data = json.loads(result.stdout.strip().splitlines()[-1])
    -        assert data["base_all_len"] == 20
    -        assert data["mod_all_len"] == 20
    +        assert data["base_all_len"] == 22
    +        assert data["mod_all_len"] == 22
             assert data["all_equal"] is True
             assert data["paused_in_all"] is True
             assert data["all_in_dir"] is True
    @@ -1453,6 +1476,57 @@ if mod.get_current_run() is not None:
             assert data["commit_in_dict"] is False
             assert data["unknown_raised"] is True

    +    def test_lazy_pep562_getattr_resolves_register_metadata_and_seed(self, tmp_path):
    +        """Deferred core loading resolves register_metadata and register_seed via PEP 562 __getattr__."""
    +        script = """
    +import importlib.util, json, sys
    +
    +spec = importlib.util.find_spec("pubrun.tracker")
    +assert spec is not None
    +
    +pubrun_mod = sys.modules["pubrun"]
    +meta_in_dict_before = "register_metadata" in pubrun_mod.__dict__
    +seed_in_dict_before = "register_seed" in pubrun_mod.__dict__
    +
    +rm = pubrun_mod.register_metadata
    +meta_in_dict_after = "register_metadata" in pubrun_mod.__dict__
    +seed_in_dict_after_first = "register_seed" in pubrun_mod.__dict__
    +
    +# Clear register_seed from the module dict so register_seed also exercises __getattr__ -> _load_core_exports directly.
    +del pubrun_mod.__dict__["register_seed"]
    +seed_in_dict_after_clear = "register_seed" in pubrun_mod.__dict__
    +rs = pubrun_mod.register_seed
    +seed_in_dict_after_second = "register_seed" in pubrun_mod.__dict__
    +
    +import pubrun.core as core
    +print(json.dumps({
    +    "meta_in_dict_before": meta_in_dict_before,
    +    "seed_in_dict_before": seed_in_dict_before,
    +    "meta_in_dict_after": meta_in_dict_after,
    +    "seed_in_dict_after_first": seed_in_dict_after_first,
    +    "seed_in_dict_after_clear": seed_in_dict_after_clear,
    +    "seed_in_dict_after_second": seed_in_dict_after_second,
    +    "meta_is_core": rm is core.register_metadata,
    +    "seed_is_core": rs is core.register_seed,
    +}))
    +"""
    +        result = subprocess.run(
    +            [PYTHON, "-c", script],
    +            capture_output=True, text=True, timeout=20,
    +            cwd=str(tmp_path), env=self._clean_env(),
    +        )
    +        assert result.returncode == 0, f"stderr: {result.stderr}"
    +        data = json.loads(result.stdout.strip().splitlines()[-1])
    +        assert data["meta_in_dict_before"] is False
    +        assert data["seed_in_dict_before"] is False
    +        assert data["meta_in_dict_after"] is True
    +        assert data["seed_in_dict_after_first"] is True
    +        assert data["seed_in_dict_after_clear"] is False
    +        assert data["seed_in_dict_after_second"] is True
    +        assert data["meta_is_core"] is True
    +        assert data["seed_is_core"] is True
    +        assert not (tmp_path / "runs").exists()
    +
         @pytest.mark.parametrize("mode", ["minimal", "noauto"])
         def test_cold_start_import_leaves_heavy_modules_unloaded(self, mode, tmp_path):
             script = f"""
    ```
    ```text
    tests/test_import_modes.py::TestModePep561AndColdStart::test_mode_submodules_all_dir_version_commit_parity[noauto] PASSED [  4%]
    tests/test_import_modes.py::TestModePep561AndColdStart::test_mode_submodules_all_dir_version_commit_parity[minimal] PASSED [  5%]
    tests/test_import_modes.py::TestModePep561AndColdStart::test_mode_submodules_all_dir_version_commit_parity[full] PASSED [  6%]
    tests/test_import_modes.py::TestModePep561AndColdStart::test_mode_submodules_all_dir_version_commit_parity[nopatch] PASSED [  8%]
    tests/test_import_modes.py::TestModePep561AndColdStart::test_lazy_pep562_getattr_resolves_register_metadata_and_seed PASSED [  8%]
    tests/test_import_modes.py::TestModePep561AndColdStart::test_mode_submodules_all_dir_version_commit_parity[auto] PASSED [  9%]
    tests/test_import_modes.py::TestModePep561AndColdStart::test_mode_submodules_all_dir_version_commit_parity[noconsole] PASSED [ 10%]
    tests/test_import_modes.py::TestModeAliasApiParity::test_noauto_alias_register_metadata_and_seed_end_to_end PASSED [ 13%]
    tests/test_api.py::TestModuleExports::test_all_symbols_exist PASSED      [ 75%]
    tests/test_api.py::TestModuleExports::test_all_contains_expected_api PASSED [ 76%]
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the `PASSED` line covering runtime help/docstring examples from required test 1, the final summary line of required test 3 (re-derived count, zero failed), and the outputs (`Success: no issues found in <N> source files`, `<N>` re-derived at execution time) and exit codes `0` of all five `mypy` runs in required test 4 (default, `--python-version 3.10`, `--platform win32`, `--platform darwin`, and the PEP 561 `--strict --no-implicit-reexport` mode-submodule check). State that the CI matrix confirmation (required test 5) is outstanding until the maintainer pushes.
  - Observed evidence:
    ```text
    # Required test 1 (python3 -m pytest tests/test_import_modes.py tests/test_api.py -v --no-cov -p randomly):
    tests/test_api.py::TestPublicApiRuntimeHelp::test_public_api_symbols_expose_runtime_help_and_examples PASSED [ 99%]
    ============================= 182 passed in 28.66s =============================

    # Required test 3 (full suite via aw suite --thorough):
    ================= 4633 passed, 3 skipped in 167.36s (0:02:47) ==================

    # Required test 4 (all five mypy runs):
    # 1. mypy (exit 0)
    Success: no issues found in 98 source files
    # 2. mypy --python-version 3.10 (exit 0)
    Success: no issues found in 98 source files
    # 3. mypy --platform win32 (exit 0)
    Success: no issues found in 98 source files
    # 4. mypy --platform darwin (exit 0)
    Success: no issues found in 98 source files
    # 5. MYPYPATH=src python3 -m mypy --config-file /dev/null --strict --no-implicit-reexport --follow-imports=silent -c "..." (exit 0)
    /dev/null: No [mypy] section in config file
    Success: no issues found in 1 source file
    ```
    Continuous Integration (CI) matrix confirmation (required test 5: 3 operating systems by Python 3.8 to 3.14) is outstanding until the maintainer pushes.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** No open questions.
2. **Scope fence:** Edit only the eight files in `- Scope-Paths:`. Do not change `src/pubrun/core.py`; if `pubrun.core.register_metadata` or `pubrun.core.register_seed` is missing or its docstring lacks an example, stop and report, because child `7322ph` owns them. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and never report the CI matrix result before it exists.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit uf51ef -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize uf51ef --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
