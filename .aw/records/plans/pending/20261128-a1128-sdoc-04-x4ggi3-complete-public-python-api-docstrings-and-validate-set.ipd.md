# IPD: Complete public Python API docstrings and validate set

- Date: 2026-11-28
- Kind: child
- Concern: self-documentation
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/core.py, src/pubrun/tracker.py, src/pubrun/noconsole.py, src/pubrun/report/__init__.py, tests/test_api.py
- Item-Dependencies: executed:3x0j7d, executed:ykk38s, executed:499yzi
- Status: to-review
- Review-Depth: simple
- Work-Kind: feature
- Priority: low
- Set: a1128-sdoc
- Order: 4
- Highest E allocated: 05
- Author: Antigravity
- Id: x4ggi3

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-28 /assess self-documentation (Antigravity): assessed; proposed 5 changes (SD-08, SD-09 safe docstring mitigation, and whole-Set validation)

## Goal

Complete point-of-use docstrings and worked examples across the remaining sparse public Python Application Programming Interface (API) symbols (`get_current_run`, `print`, `stop`, `subprocess`, `Run`, `pubrun.noconsole`, and `pubrun.report`), add runtime introspection tests, and run the whole-Set test and typecheck validation across the integrated repository.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: each E-item covers one cohesive module or validation step without altering runtime behavior. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

### Task group 1: Public Python API docstrings and whole-Set validation

- [ ] E-01 Expand `get_current_run`, `print`, `stop`, and `_PubrunSubprocessNamespace` (`pubrun.subprocess`) docstrings in `src/pubrun/core.py`
  - Depends on: none
  - Expected outcome: `pubrun.core.get_current_run` documents useful `Run` attributes (`run_dir`, `run_id`, `config`, `is_active`, `started_at_utc`) and includes a worked `Example:`; `pubrun.core.print` and `pubrun.core.stop` include `Args:`/`Returns:` and `Example:` sections; `_PubrunSubprocessNamespace` explains when to use `pubrun.subprocess.run` / `pubrun.subprocess.Popen` (explicit tracking in `nopatch`/`minimal` modes without monkey-patching) with a worked `Example:`. No function signatures or runtime logic change.
  - Execution state: pending

- [ ] E-02 Expand `Run` and `Run.stop` docstrings in `src/pubrun/tracker.py`
  - Depends on: none
  - Expected outcome: `pubrun.tracker.Run` class docstring lists its public attributes (`run_dir`, `run_id`, `config`, `is_active`, `started_at_utc`) and methods (`stop()`, `to_manifest_dict()`); `Run.stop` docstring accurately lists `"completed"`, `"failed"`, and `"interrupted"` as accepted outcome labels (matching `pubrun.core._classify_exit_outcome`).
  - Execution state: pending

- [ ] E-03 Expand `src/pubrun/noconsole.py` and `src/pubrun/report/__init__.py` module docstrings
  - Depends on: none
  - Expected outcome: `src/pubrun/noconsole.py` explains how `noconsole` relates to `auto`, `full`, `nopatch`, and `minimal` and notes that `pubrun.print()` still appends to `stdout.log` without wrapping console streams. `src/pubrun/report/__init__.py` module docstring includes a worked `Example:` for `pubrun.report("eval_metrics", {"accuracy": 0.942})` so `help(pubrun.report)` shows a point-of-use example immediately even when `pubrun.report` is the `CallableModule` subpackage (safe partial mitigation for deferred SD-09).
  - Execution state: pending

- [ ] E-04 Add runtime docstring/help discoverability tests in `tests/test_api.py`
  - Depends on: E-01, E-02, E-03
  - Expected outcome: Behavioral introspection tests in `tests/test_api.py` use `inspect.getdoc` and `pydoc.render_doc` on the imported public API symbols (never reading source files) to confirm every callable and namespace in `pubrun.__all__` plus `Run` and `pubrun.noconsole` expose non-empty documentation and worked examples in `help(...)`.
  - Execution state: pending

- [ ] E-05 Run whole-Set validation (`pytest` and three-platform `mypy`) and cross-check onboarding consistency
  - Depends on: E-04
  - Expected outcome: After `3x0j7d`, `ykk38s`, and `499yzi` are executed, the full repository test suite (`python -m pytest`) and all three CI typecheck platforms (`mypy`, `mypy --platform win32`, `mypy --platform darwin`) pass with zero errors, and CLI (`pubrun status`, `pubrun init`, `pubrun --help`) plus TUI (`RunDetailsView.show_onboarding`) onboarding outputs consistently include both `import pubrun` and `pubrun exec`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Public symbols are listed in `pubrun.__all__` and re-exported across all six mode submodules (`auto`, `full`, `noauto`, `nopatch`, `noconsole`, `minimal`).
- `pubrun.core` and `pubrun.__init__` preserve strict lazy-import boundaries so `import pubrun.minimal` and `import pubrun.noauto` stay lightweight.
- Tests must test observable runtime behavior (`inspect`/`pydoc` on imported objects, CLI runs, widget runs) and must never read production source files with `ast`/regex/substring search.
- Code references use module and symbol names rather than bare line numbers.

## Findings

| ID | Severity | Remediation Risk | Persona | Finding |
|---|---|---|---|---|
| SD-08 | Low | Low (usability) | Power user, Complete novice | `pubrun.get_current_run`, `pubrun.print`, `pubrun.stop`, `pubrun.subprocess`, `pubrun.tracker.Run`, `pubrun.noconsole`, and `pubrun.report/__init__.py` have sparse or incomplete docstrings lacking worked examples or complete attribute/outcome lists. |
| SD-09 (mitigation) | Low | Medium-High (functionality) | Complete novice, Power user | Root `import pubrun` binds `pubrun.report` to `core.report` while submodule imports bind `CallableModule`. Unifying the import binding is deferred; adding a worked `Example:` to `src/pubrun/report/__init__.py` provides Low-risk discoverability parity in `help(pubrun.report)`. |

## Proposed changes (ordered, validatable)

1. **`src/pubrun/core.py` (`get_current_run`, `print`, `stop`, `_PubrunSubprocessNamespace`) - Remediation Risk: Low (usability):**
   - Add concise `Args:`, `Returns:`, and `Example:` sections to `get_current_run`, `print`, `stop`, and `_PubrunSubprocessNamespace`.
2. **`src/pubrun/tracker.py` (`Run`, `Run.stop`) - Remediation Risk: Low (usability):**
   - Document public attributes and methods on `Run` and include `"interrupted"` in `Run.stop` docstring.
3. **`src/pubrun/noconsole.py` and `src/pubrun/report/__init__.py` - Remediation Risk: Low (usability):**
   - Match `pubrun.noconsole` module docstring detail to `auto.py`/`nopatch.py` (including `pubrun.print()`), and add a worked `Example:` block to `src/pubrun/report/__init__.py`.
4. **`tests/test_api.py` - Remediation Risk: Low (functionality):**
   - Add runtime `inspect.getdoc` / `pydoc.render_doc` tests verifying public API help output.
5. **Whole-Set validation - Remediation Risk: Low (functionality):**
   - Run `python -m pytest` and `mypy`, `mypy --platform win32`, `mypy --platform darwin` on the integrated Set.

## Deferred / out of scope (with reason)

- **SD-09 (unifying root `import pubrun` vs mode-submodule `pubrun.report` binding in `src/pubrun/__init__.py`)**: Deferred due to **Medium-High** Remediation Risk on **functionality** (cold-import latency and import-isolation constraints). Mitigated via E-03 docstring improvement in `src/pubrun/report/__init__.py`.
  - Carrier-Declined: mitigated via E-03 docstring improvement in `src/pubrun/report/__init__.py`; unifying root vs submodule binding is declined due to cold-import latency and import-isolation constraints.

## Scope check

- Over-scope: none.
- Under-scope: none.

## Required tests / validation

- Targeted API suite: `python -m pytest tests/test_api.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py`
- Whole-Set validation (owned by this child plan on behalf of orchestrator `39h53h`):
  - `python -m pytest`
  - `mypy`
  - `mypy --platform win32`
  - `mypy --platform darwin`

## Spec / documentation sync

- N/A: docstring-only improvements keep all public signatures, types, and runtime behaviors unchanged.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`.

- [ ] V-01 validates E-01
  - Required evidence: Paste `pydoc.render_doc` output for `pubrun.get_current_run`, `pubrun.print`, `pubrun.stop`, and `pubrun.subprocess` confirming Args/Returns/Attributes and worked `Example:` snippets appear at runtime.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste `pydoc.render_doc` output for `pubrun.tracker.Run` and `pubrun.tracker.Run.stop` confirming public attributes and `"interrupted"` outcome are documented.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste `pydoc.render_doc` output for `pubrun.noconsole` and `pubrun.report` (after `import pubrun.noauto as pubrun`) confirming the hook summary, `pubrun.print()` mention, and worked `pubrun.report(...)` example.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Paste passing output of `python -m pytest tests/test_api.py tests/test_import_modes.py tests/test_report_subpackage_integrity.py`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Paste passing output of full `python -m pytest` plus `mypy`, `mypy --platform win32`, and `mypy --platform darwin` on the integrated HEAD, and confirm onboarding parity (`pubrun exec` present in both CLI and TUI onboarding tests).
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

This plan must be reviewed, have all blocking open questions resolved, and be explicitly approved by a human (`Status: approved`) before execution, and runs after `3x0j7d`, `ykk38s`, and `499yzi` reach `executed`. Do not auto-execute. When executed: stay within `- Scope-Paths:` (if an out-of-scope edit is required or a declared path is unmodified, justify it via `--scope-reason` or `--scope-ack` at finalize); you MUST paste the actual runner output in `V-01` through `V-05` (never claim un-run success); commit only the files you changed via path-scoped `aw commit` and never push without an explicit human request; and leave lifecycle finalization (`aw ipd finalize`) to the runner when executing in a runner lane, or run `aw ipd finalize` as a post-gate step when executing standalone.
