# IPD: Complete public Python API docstrings and validate set

- Date: 2026-11-28
- Kind: child
- Concern: self-documentation
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/core.py, src/pubrun/tracker.py, src/pubrun/noconsole.py, src/pubrun/report/__init__.py, tests/test_api.py
- Item-Dependencies: executed:3x0j7d, executed:ykk38s, executed:499yzi
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: low
- Set: a1128-sdoc
- Order: 4
- Highest E allocated: 05
- Author: Antigravity
- Id: x4ggi3

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: x4ggi3 verified (set a1128-sdoc, attempt 1).
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-30 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-003..PR-006
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess self-documentation (Antigravity): assessed; proposed 5 changes (SD-08, SD-09 safe docstring mitigation, and whole-Set validation)

## Goal

Complete point-of-use docstrings and worked examples across the remaining sparse public Python Application Programming Interface (API) symbols (`get_current_run`, `print`, `stop`, `subprocess`, `Run`, `pubrun.noconsole`, and `pubrun.report`), add runtime introspection tests, and run whole-Set validation (tests, type checks, and onboarding parity across the command-line interface (CLI) and terminal user interface (TUI)) on the integrated repository.

E-01 through E-03 are independent docstring updates feeding E-04 and E-05 with no multi-entity schema or branching lifecycle, so no diagram is needed (technical-writing requirement 12(c)).

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item covers one cohesive module or validation step without altering runtime behavior. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

Sibling overlap rule (applies to E-01, E-02, and E-04): other pending plans edit `src/pubrun/core.py`, `src/pubrun/tracker.py`, and `tests/test_api.py` (for example `8uh9hj`, `t2hiym`, `8g5pa9`, `561xy8`, `ogpfbh`). Read each live file before editing; modify only the target docstrings and append new test functions without reverting any already-landed sibling changes.

### Task group 1: Public Python API docstrings and whole-Set validation

- [x] E-01 Expand `get_current_run`, `print`, `stop`, and `_PubrunSubprocessNamespace` (`pubrun.subprocess`) docstrings in `src/pubrun/core.py`
  - Depends on: none
  - Expected outcome: `src/pubrun/core.py::get_current_run` documents useful `Run` attributes (`run_dir`, `run_id`, `config`, `is_active`, `started_at_utc`), a `Returns:` section, and a worked `Example:`; `src/pubrun/core.py::print` includes `Args:`, `Returns:`, and `Example:` sections; `src/pubrun/core.py::stop` (which takes no parameters) includes `Returns:` and `Example:` sections; `src/pubrun/core.py::_PubrunSubprocessNamespace` explains when to use `pubrun.subprocess.run` and `pubrun.subprocess.Popen` (explicit subprocess tracking in `nopatch` or `minimal` modes without monkey-patching) with a worked `Example:`. No function signatures or runtime logic change.
  - Execution state: performed

- [x] E-02 Expand `Run` and `Run.stop` docstrings in `src/pubrun/tracker.py`
  - Depends on: none
  - Expected outcome: `src/pubrun/tracker.py::Run` class docstring lists its public attributes (`run_dir`, `run_id`, `config`, `is_active`, `started_at_utc`) and methods (`stop()`, `to_manifest_dict()`) and includes a worked `Example:` (for example reading `run_id`/`run_dir` from `pubrun.get_current_run()` or calling `run.stop()`); `src/pubrun/tracker.py::Run.stop` docstring accurately lists `"completed"`, `"failed"`, and `"interrupted"` as accepted outcome labels (matching `src/pubrun/core.py::_classify_exit_outcome`), while preserving the existing sticky `"failed"`/`"ghost"` and reference-count behavior notes.
  - Execution state: performed

- [x] E-03 Expand `src/pubrun/noconsole.py` and `src/pubrun/report/__init__.py` module docstrings
  - Depends on: none
  - Expected outcome: `src/pubrun/noconsole.py` explains how `noconsole` relates to `auto`, `full`, `noauto`, `nopatch`, and `minimal` (auto-start with subprocess and signal hooks active, while forbidding console stream wrapping regardless of `[console].capture_mode`), uses ASCII punctuation (replacing the existing em dash with `-`), and notes that `pubrun.print()` still appends to `stdout.log` without wrapping console streams. `src/pubrun/report/__init__.py` module docstring includes a worked `Example:` for `pubrun.report("eval_metrics", {"accuracy": 0.942})` directly in the module docstring so `pydoc.render_doc(pubrun.report, renderer=pydoc.plaintext)` shows a point-of-use example in the top `DESCRIPTION` section when `pubrun.report` is the `CallableModule` subpackage (safe partial mitigation for deferred SD-09).
  - Execution state: performed

- [x] E-04 Add runtime docstring/help discoverability tests in `tests/test_api.py`
  - Depends on: E-01, E-02, E-03
  - Expected outcome: Behavioral runtime-help tests in `tests/test_api.py` use `inspect.getdoc` and `pydoc.render_doc(..., renderer=pydoc.plaintext)` on live imported public API objects (never reading production source files via `inspect.getsource`, `ast`, or file reads) to confirm: (1) every callable and namespace in `pubrun.__all__` (skipping string metadata `__version__` and `__commit__`), plus `pubrun.tracker.Run` and `pubrun.tracker.Run.stop`, exposes non-empty documentation and a worked example (`"Example:"`, `">>>"`, or `"with pubrun.paused():"` for `pubrun.paused`), including the new `get_current_run`/`Run` attributes, `"interrupted"` in `Run.stop`, and `pubrun.subprocess.run`/`Popen` usage; (2) the root `pubrun.report` attribute (`import pubrun; pubrun.report`, asserting `type(pubrun.report).__name__ == "CallableModule"`) exposes `pubrun.report("eval_metrics", ...)` in the top `DESCRIPTION` of `pydoc.render_doc(pubrun.report, renderer=pydoc.plaintext)`; and (3) `pubrun.noconsole` is tested in a fresh subprocess with `cwd=tmp_path` (calling `pubrun.stop()` before exit so no stray `runs/` folder is created and no `PubrunImportModeConflictWarning` is emitted in the test process), confirming exit code `0`, no conflict warning, `pubrun.print()`, mode comparison, and `Usage::` example in `pydoc.render_doc(pubrun.noconsole, renderer=pydoc.plaintext)`.
  - Execution state: performed

- [x] E-05 Run whole-Set validation (`pytest` and three-platform `mypy`) and cross-check onboarding consistency
  - Depends on: E-04
  - Expected outcome: After `3x0j7d`, `ykk38s`, and `499yzi` reside in `.aw/records/plans/executed/`, the randomized full repository test suite (`python -m pytest tests/ -p randomly`) and all three continuous integration (CI) type-check platforms (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) pass with zero failures or errors (skips reported honestly), and CLI (`pubrun --help`, `pubrun status`, `pubrun init`, bare `pubrun` with no runs) plus TUI (`RunDetailsView.show_onboarding`) onboarding tests/outputs consistently include both `import pubrun` and `pubrun exec -- <command>`. Record that the post-push 3-OS by Python 3.8 to 3.14 CI matrix check (`AGENTS.md` Matrix-validation discipline) remains outstanding until a maintainer pushes.
  - Execution state: performed

## Project conventions discovered (Step 0)

- Public symbols are listed in `pubrun.__all__` (18 callables/namespaces plus 2 lazy string metadata attributes `__version__` and `__commit__`) and re-exported across all six mode submodules (`auto`, `full`, `noauto`, `nopatch`, `noconsole`, `minimal`).
- `pubrun.core` and `pubrun.__init__` preserve strict lazy-import boundaries so `import pubrun.minimal` and `import pubrun.noauto` stay lightweight.
- Importing `pubrun.noconsole` after `tests/conftest.py` has already imported `pubrun.noauto` emits `PubrunImportModeConflictWarning`, and importing `pubrun.noconsole` in a fresh process auto-starts a run in `cwd/runs/`; tests and verification commands that import `pubrun.noconsole` must run in a subprocess with an isolated temporary working directory.
- `import pubrun.noauto as pubrun` binds `pubrun.report` to the plain function `pubrun.core.report`, whereas the top-level package attribute (`import pubrun.noauto; import pubrun; pubrun.report`) is the `CallableModule` subpackage from `src/pubrun/report/__init__.py`.
- Tests must test observable runtime behavior (`inspect.getdoc`/`pydoc.render_doc` on live imported objects, CLI runs, widget runs) and must never read production source files with `inspect.getsource`/`ast`/regex/substring search.
- Code references use repo-relative `path::Symbol` citations rather than bare line numbers.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| SD-08 | Low | Low (usability) | Power user, Complete novice | `pubrun.get_current_run`, `pubrun.print`, `pubrun.stop`, `pubrun.subprocess`, `pubrun.tracker.Run`, `pubrun.noconsole`, and `pubrun.report/__init__.py` have sparse or incomplete docstrings lacking worked examples or complete attribute/outcome lists. |
| SD-09 (mitigation) | Low | Medium-High (functionality) | Complete novice, Power user | Root `import pubrun` binds `pubrun.report` to `core.report` while submodule imports bind `CallableModule`. Unifying the import binding is deferred; adding a worked `Example:` to `src/pubrun/report/__init__.py` provides Low-risk discoverability parity in `help(pubrun.report)`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/core.py` (`get_current_run`, `print`, `stop`, `_PubrunSubprocessNamespace`) - Remediation Risk: Low (usability):**
   - Add concise `Returns:` and `Example:` sections to `get_current_run` (with `Run` attributes) and `stop`, `Args:`/`Returns:`/`Example:` to `print`, and mode guidance plus `Example:` to `_PubrunSubprocessNamespace`.
2. **`src/pubrun/tracker.py` (`Run`, `Run.stop`) - Remediation Risk: Low (usability):**
   - Document public attributes, methods, and a worked `Example:` on `Run`, and include `"interrupted"` alongside `"completed"` and `"failed"` in `Run.stop` docstring while preserving sticky-outcome and ref-count notes.
3. **`src/pubrun/noconsole.py` and `src/pubrun/report/__init__.py` - Remediation Risk: Low (usability):**
   - Match `pubrun.noconsole` module docstring detail to `auto.py`/`nopatch.py` (including `pubrun.print()` and ASCII punctuation), and add a worked `Example:` block to `src/pubrun/report/__init__.py`.
4. **`tests/test_api.py` - Remediation Risk: Low (functionality):**
   - Add runtime `inspect.getdoc` and `pydoc.render_doc(..., renderer=pydoc.plaintext)` tests verifying public API help output (including root `pubrun.report` `CallableModule` and subprocess-isolated `pubrun.noconsole`).
5. **Whole-Set validation - Remediation Risk: Low (functionality):**
   - Verify prerequisites `3x0j7d`, `ykk38s`, and `499yzi` are executed; run `python -m pytest tests/ -p randomly`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin`; and cross-check CLI and TUI onboarding parity on the integrated Set.

## Deferred / out of scope (with reason)

- **SD-09 (unifying root `import pubrun` vs mode-submodule `pubrun.report` binding in `src/pubrun/__init__.py`)**: Deferred due to **Medium-High** Remediation Risk on **functionality** (cold-import latency and import-isolation constraints). Mitigated via E-03 docstring improvement in `src/pubrun/report/__init__.py`.
  - Carrier-Declined: mitigated via E-03 docstring improvement in `src/pubrun/report/__init__.py`; unifying root vs submodule binding is declined due to cold-import latency and import-isolation constraints.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Targeted API suite: `python -m pytest tests/test_api.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py -v`
- Whole-Set validation (owned by this child plan on behalf of orchestrator `39h53h`):
  - `python -m pytest tests/ -p randomly`
  - `mypy`
  - `mypy --platform win32`
  - `mypy --platform darwin`
  - Onboarding parity check across `3x0j7d`, `ykk38s`, and `499yzi` (`tests/test_cli.py`, `tests/test_cli_negative_paths.py`, `tests/test_status.py`, `tests/test_tui_widgets.py`)
  - Post-push 3-OS by Python 3.8 to 3.14 CI matrix check (`AGENTS.md` Matrix-validation discipline) recorded as outstanding until a maintainer pushes.

## Spec / documentation sync

- N/A: docstring-only improvements keep all public signatures, types, and runtime behaviors unchanged. Verified against `docs/api.md`, which already documents `pubrun.noconsole`, `pubrun.stop()`, `pubrun.get_current_run()`, `pubrun.print()`, `pubrun.subprocess.run`/`Popen`, and the `"interrupted"`/`"ghost"` run outcomes.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [x] V-01 validates E-01
  - Required evidence: Paste `pydoc.render_doc(..., renderer=pydoc.plaintext)` output for `pubrun.get_current_run`, `pubrun.print`, `pubrun.stop`, and `pubrun.subprocess` (after `import pubrun.noauto as pubrun`) confirming `Returns:`/`Example:` on all four, `Run` attributes on `get_current_run`, `Args:` on `print`, and `pubrun.subprocess.run`/`Popen` guidance on `pubrun.subprocess`.
  - Observed evidence:
    `PYTHONPATH=src python -c 'import pydoc, pubrun.noauto as pubrun; ...'` (exit 0):
    ```text
    === pubrun.get_current_run ===
    Python Library Documentation: function get_current_run in module pubrun.core

    get_current_run() -> Optional['Run']
        Return the active ``Run`` instance, or ``None`` if no run is active.

        Does not eagerly import ``pubrun.tracker`` when tracking has not started.
        Safe to call from any thread.

        Returns:
            The active ``Run`` instance, or ``None`` when no run is active.
            Useful attributes on the returned ``Run``:

            - ``run.run_dir`` (``Path``): directory where run artifacts are written.
            - ``run.run_id`` (``str``): 8-character hexadecimal identifier for the run.
            - ``run.config`` (``dict``): resolved configuration dictionary.
            - ``run.is_active`` (``bool``): whether the run is still collecting data.
            - ``run.started_at_utc`` (``float``): POSIX start timestamp in UTC.

        Example:
            >>> run = pubrun.get_current_run()
            >>> if run is not None:
            ...     print(run.run_id, run.run_dir)

    === pubrun.print ===
    Python Library Documentation: function print in module pubrun.core

    print(*args: Any, **kwargs: Any) -> None
        Drop-in ``print`` replacement that logs to ``stdout.log`` in the active run directory.

        Forwards all arguments to built-in ``print`` and appends the formatted text
        to ``stdout.log`` when a run is active. Output sent to another stream with
        ``file=``, output inside ``pubrun.paused()``, and output already recorded by
        active console capture is not logged again. Reuses one lock-guarded, flushed
        append handle per active run until run stop or directory migration.

        Args:
            *args: Objects to format and write, forwarded to built-in ``print``.
            **kwargs: Standard ``print`` keyword arguments (``sep``, ``end``,
                ``file``, ``flush``).

        Returns:
            None.

        Example:
            >>> pubrun.print("Epoch 1 complete", "loss=0.142", sep=" | ")

    === pubrun.stop ===
    Python Library Documentation: function stop in module pubrun.core

    stop() -> None
        Stop the active tracking session and write artifacts to disk.

        Flushes all capture engines, closes cached log handles, and writes
        ``manifest.json`` and ``config.resolved.json`` once the active run's
        reference count reaches zero. Called automatically at interpreter exit
        when auto-start is enabled. Safe to call when no run is active.

        Returns:
            None.

        Example:
            >>> pubrun.start()
            >>> pubrun.annotate("training complete")
            >>> pubrun.stop()

    === pubrun.subprocess ===
    Python Library Documentation: _PubrunSubprocessNamespace in module pubrun.core object

    class _PubrunSubprocessNamespace(builtins.object)
     |  Namespace of explicit subprocess tracking wrappers (``pubrun.subprocess``).
     |
     |  Use ``pubrun.subprocess.run`` and ``pubrun.subprocess.Popen`` to record
     |  child commands on the active run without global monkey-patching. These
     |  wrappers are intended for ``pubrun.nopatch`` and ``pubrun.minimal`` modes
     |  (where ``SubprocessSpy`` is disabled) or for explicit per-call tracking in
     |  any mode.
     |
     |  Example:
     |      >>> import pubrun.nopatch as pubrun
     |      >>> res = pubrun.subprocess.run(["python", "step.py"], check=True)
     |      >>> proc = pubrun.subprocess.Popen(["python", "worker.py"])
     |      >>> proc.wait()
     |
     |  Static methods defined here:
     |
     |  run(*args: Any, **kwargs: Any) -> _subprocess.CompletedProcess
     |      ...
     |      Returns:
     |          The ``subprocess.CompletedProcess`` instance from ``subprocess.run()``.
     |      Example:
     |          >>> res = pubrun.subprocess.run(["python", "step.py"], check=True)
     |
     |  Data and other attributes defined here:
     |
     |  Popen = <class 'pubrun.core._PubrunSubprocessNamespace.Popen'>
     |      ...
     |      Returns:
     |          A ``Popen`` instance representing the spawned process.
     |      Example:
     |          >>> proc = pubrun.subprocess.Popen(["python", "worker.py"])
     |          >>> proc.wait()
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste `pydoc.render_doc(..., renderer=pydoc.plaintext)` output for `pubrun.tracker.Run` and `pubrun.tracker.Run.stop` confirming public attributes (`run_dir`, `run_id`, `config`, `is_active`, `started_at_utc`), methods (`stop()`, `to_manifest_dict()`), worked `Example:`, and `"completed"`, `"failed"`, `"interrupted"` outcomes (with sticky `"failed"`/`"ghost"` preserved).
  - Observed evidence:
    `PYTHONPATH=src python -c 'import pydoc; from pubrun.tracker import Run; ...'` (exit 0):
    ```text
    === pubrun.tracker.Run ===
    Python Library Documentation: class Run in module pubrun.tracker

    class Run(builtins.object)
     |  Run(overrides: Optional[Dict[str, Any]] = None) -> None
     |
     |  Active provenance tracking session that collects metadata and writes artifacts.
     |
     |  Instances are normally created via ``pubrun.start()`` or auto-start on
     |  import and retrieved with ``pubrun.get_current_run()``.
     |
     |  Attributes:
     |      run_dir (Path): Directory where run artifacts are written.
     |      run_id (str): 8-character hexadecimal identifier for this run.
     |      config (dict): Resolved configuration dictionary for this run.
     |      is_active (bool): Whether the run is currently collecting data.
     |      started_at_utc (float): POSIX start timestamp in UTC.
     |
     |  Public methods:
     |      - ``stop(outcome="completed")``: Decrement the reference count, finalize
     |        capture engines, and write artifacts when the count reaches zero.
     |      - ``to_manifest_dict()``: Build and return the ``manifest.json``
     |        dictionary for this run.
     |
     |  Example:
     |      >>> run = pubrun.get_current_run()
     |      >>> if run is not None:
     |      ...     print(run.run_id, run.run_dir)
     |      ...     run.stop()

    === pubrun.tracker.Run.stop ===
    Python Library Documentation: function stop in module pubrun.tracker

    stop(self, outcome: str = 'completed') -> None
        Stop tracking, finalize capture engines, and write artifacts.

        Decrements the reference count. Artifacts are written only when the
        count reaches zero.

        Args:
            outcome: Run outcome label: ``"completed"``, ``"interrupted"``, or
                ``"failed"`` (matching ``pubrun.core._classify_exit_outcome``).
                An inner ``stop(outcome="completed")`` while outer references
                remain does not record ``"completed"``. Once recorded, an
                outcome is replaced only by a higher-ranked one
                (``"completed"`` < ``"interrupted"`` < ``"failed"``), so
                ``"failed"`` is sticky and ``"ghost"`` is never replaced.

        Returns:
            None.

        Example:
            >>> run = pubrun.start()
            >>> run.stop(outcome="completed")
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste (1) `pydoc.render_doc(pubrun.noconsole, renderer=pydoc.plaintext)` from an isolated subprocess with a temporary working directory (calling `pubrun.stop()`, zero `PubrunImportModeConflictWarning`) confirming the mode comparison, `pubrun.print()` mention, ASCII punctuation, and `Usage::` block; and (2) `pydoc.render_doc(pubrun.report, renderer=pydoc.plaintext)` on the root package attribute (`import pubrun.noauto; import pubrun`, asserting `type(pubrun.report).__name__ == "CallableModule"`) confirming the worked `pubrun.report("eval_metrics", ...)` example appears in the top `DESCRIPTION`.
  - Observed evidence:
    - (1) Isolated subprocess (`cwd=tempfile.TemporaryDirectory()`, `PYTHONPATH="$PWD/src"`, `-W default`, `pubrun.stop()` in `finally:`, exit 0):
      ```text
      === stderr: '' ===
      Python Library Documentation: module pubrun.noconsole in pubrun

      NAME
          pubrun.noconsole - pubrun.noconsole - Auto-start tracking while forbidding console stream wrapping.

      DESCRIPTION
          Usage::

              import pubrun.noconsole as pubrun

              # Telemetry tracking starts automatically; stdout and stderr stay unwrapped.
              pubrun.print("Logged explicitly to stdout.log without wrapping sys.stdout")

          Starts tracking automatically on import with subprocess interception, signal
          handlers, and background resource monitoring active, while forbidding console
          stream wrapping regardless of ``[console].capture_mode``.

          How ``noconsole`` compares with the other import modes:

          - ``auto`` (default ``import pubrun``): auto-starts and permits console stream
            wrapping when ``[console].capture_mode`` is configured.
          - ``full``: auto-starts and forces console stream wrapping on.
          - ``noauto``: loads the API without auto-starting; permits console wrapping once
            ``pubrun.start()`` is called.
          - ``nopatch``: auto-starts while skipping both subprocess and console patches
            (keeps signal handlers active).
          - ``minimal``: disables auto-start, subprocess, console, and signal hooks.

          Even though ``sys.stdout`` and ``sys.stderr`` are never wrapped in this mode,
          ``pubrun.print()`` still appends to ``stdout.log`` in the active run directory.
      ```
    - (2) Root package `pubrun.report` (`import pubrun.noauto; import pubrun; assert type(pubrun.report).__name__ == "CallableModule"`, exit 0):
      ```text
      === pubrun.report type: CallableModule ===
      Python Library Documentation: package pubrun.report in pubrun

      NAME
          pubrun.report - Reporting subpackage and callable ``pubrun.report(name, data)`` entry point.

      DESCRIPTION
          Calling ``pubrun.report(name, data)`` saves a structured custom report
          (``{name}.json`` for a ``dict`` or ``list``, or ``{name}.txt`` otherwise)
          inside the active run directory and emits an annotation event visible in
          ``pubrun show``.

          Example:
              >>> pubrun.report("eval_metrics", {"accuracy": 0.942})

          Submodules (``pubrun.report.checks``, ``pubrun.report.diagnostics``,
          ``pubrun.report.json_output``, ``pubrun.report.methods``,
          ``pubrun.report.output``, ``pubrun.report.reproducibility``,
          ``pubrun.report.utils``) remain lazily importable without eagerly loading
          ``pubrun.core``.
      ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste passing output of `python -m pytest tests/test_api.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py -v` showing the new runtime-help tests (including the root `CallableModule` `pubrun.report` check and the subprocess-isolated `pubrun.noconsole` check) pass with zero `PubrunImportModeConflictWarning`.
  - Observed evidence:
    `python -m pytest tests/test_api.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py -v` (exit 0):
    ```text
    tests/test_api.py::TestPublicApiRuntimeHelp::test_public_api_symbols_expose_runtime_help_and_examples PASSED [ 25%]
    tests/test_api.py::TestPublicApiRuntimeHelp::test_root_report_callable_module_help_includes_example_in_description PASSED [ 26%]
    tests/test_api.py::TestPublicApiRuntimeHelp::test_noconsole_module_help_in_isolated_subprocess PASSED [ 26%]
    tests/test_report_subpackage_integrity.py::test_report_call_and_submodule_coexist_same_process PASSED [100%]
    ============================= 191 passed in 32.74s =============================
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste (1) `ls .aw/records/plans/executed/ | grep -E "3x0j7d|ykk38s|499yzi"` confirming all three sibling plans reached `executed`; (2) the summary output of `python -m pytest tests/ -p randomly` (zero failures or errors; skips reported as skips) plus `mypy`, `mypy --platform win32`, and `mypy --platform darwin` (zero errors) on the integrated HEAD; (3) targeted CLI and TUI onboarding test output (`python -m pytest tests/test_cli.py tests/test_cli_negative_paths.py tests/test_status.py tests/test_tui_widgets.py -v -k "onboarding or no_runs or quick_start or empty_dir or init"`, reporting skips honestly if optional `textual` is absent) confirming `import pubrun` and `pubrun exec -- <command>` parity; and (4) an explicit statement that the 3-OS by Python 3.8 to 3.14 CI matrix check is outstanding until a maintainer pushes.
  - Observed evidence:
    - (1) `ls .aw/records/plans/executed/ | grep -E "3x0j7d|ykk38s|499yzi"` (exit 0):
      ```text
      20261128-a1128-sdoc-01-3x0j7d-clarify-cli-help-exec-flags-onboarding-and-info-output.ipd.md
      20261128-a1128-sdoc-02-ykk38s-make-cli-error-and-empty-state-messages-actionable.ipd.md
      20261128-a1128-sdoc-03-499yzi-improve-tui-labels-archive-warning-empty-states-and-help.ipd.md
      ```
    - (2) Full randomized test suite (`python -m pytest tests/ -p randomly`, exit 0, `--randomly-seed=155914099`; 2 skips in `tests/test_exec_identity.py` and `tests/test_reconcile_core.py`):
      ```text
      Using --randomly-seed=155914099
      collected 4077 items
      ================= 4075 passed, 2 skipped in 767.71s (0:12:47) ==================
      ```
      Three-platform type checks (`mypy && mypy --platform win32 && mypy --platform darwin`, exit 0):
      ```text
      Success: no issues found in 93 source files
      Success: no issues found in 93 source files
      Success: no issues found in 93 source files
      ```
    - (3) Targeted CLI and TUI onboarding parity suite (`python -m pytest tests/test_cli.py tests/test_cli_negative_paths.py tests/test_status.py tests/test_tui_widgets.py -v -k "onboarding or no_runs or quick_start or empty_dir or init"`, exit 0; optional `textual` installed):
      ```text
      tests/test_cli.py::TestCliInit::test_init_writes_config_and_prints_guidance PASSED [ 11%]
      tests/test_cli.py::TestCliInit::test_init_refuses_to_overwrite_existing_config PASSED [ 22%]
      tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea::test_pbr_exe_help_and_init_copy PASSED [ 33%]
      tests/test_cli_negative_paths.py::TestDiagnosticsNegativePaths::test_empty_dir_vs_zero_match_messages PASSED [ 44%]
      tests/test_status.py::TestStatusScan::test_scan_empty_directory PASSED   [ 55%]
      tests/test_status.py::TestStatusRendering::test_render_short_list_no_runs PASSED [ 66%]
      tests/test_status.py::TestStatusCli::test_status_no_runs PASSED          [ 77%]
      tests/test_tui_widgets.py::TestHydrationSidebarLazyAndKeybindings::test_in_memory_search_zero_scans_args_status_leaf_nodes_and_onboarding PASSED [ 88%]
      tests/test_tui_widgets.py::TestTuiSelfDocumentation::test_details_onboarding_and_table_empty_states PASSED [100%]
      ====================== 9 passed, 420 deselected in 6.83s =======================
      ```
      Direct CLI and TUI onboarding probe (isolated `XDG_CONFIG_HOME` / `XDG_STATE_HOME` / `cwd`): `pubrun status` (no runs), `pubrun init`, bare `pubrun` (no runs), and `RunDetailsView.show_onboarding` all include both `import pubrun` and `pubrun exec -- <command>`, and `pubrun --help` Quick start includes `pubrun exec -- <command>`.
    - (4) CI matrix status: The post-push 3-OS by Python 3.8 to 3.14 CI matrix check (`AGENTS.md` Matrix-validation discipline) remains outstanding until a maintainer pushes.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves `- Status: approved`):

1. **Open questions gate:** All open questions are resolved (there are none). Do not start until `3x0j7d`, `ykk38s`, and `499yzi` reach `executed` (`- Item-Dependencies:`). Apply the sibling overlap rule in the checklist.
2. **Scope fence:** Declared scope is the five paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** Paste the actual command output in every `V-01` through `V-05` `Observed evidence:` field; never claim tests, type checks, or onboarding checks passed without running them, and report skipped tests as skipped.
4. **Path-scoped commits:** Commit only the files changed by this plan via `aw commit x4ggi3 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push or tag without an explicit human request.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: leave lifecycle finalization (`aw ipd finalize`) to the runner when executing in a managed lane, or run `aw ipd finalize x4ggi3` as a post-gate step when executing standalone.
