---
subject: 69wuq-teb39
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/69wuq-teb39.jsonl; use aw show 69wuq-teb39; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 69wuq-teb39

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-01-69wuq-teb39-fix-systemexit-exit-code-capture-and-reserved-methods-filena.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 18 carried legacy `.agents/workflows/` fallback boilerplate; first-use acronyms (`API`, `CI`, `OS`) were unexpanded; line 118 recommended dotted `module.function` citations instead of `path::Symbol`; Mermaid diagram nodes `C` and `D` needed alignment with the tightened `RAISE_VARARGS` and no-saved-frame logic; and clause 5 of `## Approval and execution gate` omitted an explicit prohibition against hand-rolled `git mv` (`PR-005`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 18 | Included legacy `.agents/workflows/` fallback path parenthetical | Clean technical-writing standard pointer | Remove unnecessary boilerplate (`PR-005`) |
| `## Goal`, Mermaid flowchart, `E-02`..`E-05`, `## Project conventions`, `## Findings` | Unexpanded `CI`, `API`, `OS`; dotted `module.function` citations; Mermaid `C`/`D` omitted no-saved-frame and `RAISE_VARARGS` check | Expanded acronyms on first prose use; standardized key citations to `path::Symbol`; aligned Mermaid `B`/`C`/`D` labels with tightened `E-02` logic | `p-proofread.md` Section 11.1 and technical writing Reqs 1 and 12 (`PR-001`, `PR-005`) |
| `E-01`, `V-01` | `_build_builtin_exit_shim` used `prev(*args)` without specifying a callable class for `__repr__`/`__str__` | Specified a callable class accepting `*args, **kwargs` (handling `code=N`) with `__repr__`/`__str__` forwarding and an `exit(code=4)` test | Correctness for `site.Quitter` contract (`PR-002`) |
| `E-02`, `V-02` | `Run._finalize_state` step 3 omitted checking existing `exit_code is not None`; `main_frame_exit_evidence` matched any non-return opcode; `sys.monitoring` callback lacked `isinstance(..., type)`, `weakref`, thread/error guards, and `uninstall()`/rollback cleanup | Required existing-`exit_code` precedence, `opname == "RAISE_VARARGS"`, lazy `dis` import, `isinstance(callable_obj, type) and issubclass(...)`, `weakref.ref(self)`, main-thread and `try/except` guards, full `uninstall()`/rollback cleanup, and two regression tests | Prevents outcome corruption, false exit-code attribution, callback `TypeError` crashes, and frame/tool-id leaks (`PR-001`) |
| `E-03`, `V-02`..`V-05` | `E-03` mentioned `pytest.warns`; `V-02`..`V-04` pinned test function names as binding bars; `E-05`/`V-05` omitted `mypy --python-version 3.10`, docs dash check, and post-push CI-matrix note | Specified `caplog` in `E-03`; framed test names as non-binding pointers to pinned behaviors re-derived at execution time; added `mypy --python-version 3.10`, added-line dash check, and post-push 3-OS CI-matrix note | `r2-executability.md`, `.github/workflows/ci.yml:260`, and `AGENTS.md` (`PR-004`) |
| `E-04` | Omitted thread-safety lock, `try/except` around frame inspection, and lazy `types`/`dis` imports on the `__spec__` hook | Required lazy `types`/`dis` imports, `try/except Exception` around frame/bytecode lookup, and thread-safe one-shot `__class__` restoration under `_core_export_lock` | Prevents concurrent double-boot, non-CPython breakage, and import overhead (`PR-003`) |
| `## Approval and execution gate` (clause 5) | Did not explicitly forbid hand-rolled `git mv` | Added explicit `Never hand-roll git mv to executed/.` | Plan Review S7 execution contract (`PR-005`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-01-69wuq-teb39-fix-systemexit-exit-code-capture-and-reserved-methods-filena.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:` (10 paths), and Set `a1130-bugs` orchestrator `37vip-xuh26`.
1. Yes. Changes documented public behavior across `manifest.json` `signals.exit_code` and `status.outcome` at implicit finalization (`docs/manifest.md`, `docs/api.md`), refuses `methods.md`/`methods.tex` in `pubrun.artifact()` (`docs/api.md`), and changes `import pubrun` bootstrap behavior after `importlib.util.find_spec` (`docs/functional_spec.md`).
2. No. Does not touch code guarding private data, commits, worktree isolation, merges to main, or sandbox policy.
3. Yes. Declares 10 `Scope-Paths` (`IPD-Z603` advisory) across 4 core modules (`signals.py`, `tracker.py`, `core.py`, `__init__.py`), 3 test files, and 3 docs files spanning three distinct defects (`BUG-01`..`BUG-03`).
4. Yes. `- Scope-Paths:` lists all 10 files (`src/pubrun/capture/signals.py`, `src/pubrun/tracker.py`, `src/pubrun/core.py`, `src/pubrun/__init__.py`, `tests/test_core_lifecycle_bugs.py`, `tests/test_explicit_api.py`, `tests/test_import_modes.py`, `docs/api.md`, `docs/manifest.md`, `docs/functional_spec.md`).
5. Yes. Defects in `src/pubrun/__init__.py` (`__class__` mutation + `__getattribute__`) or `src/pubrun/capture/signals.py` (`builtins.exit`/`quit` shims, `sys.monitoring` `CALL` callbacks, main-frame retention) can break `import pubrun`, crash user scripts on function calls, leak frames/tool ids, or misclassify exit codes across Python 3.8 to 3.14.

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/capture/signals.py` (`SignalExitCapture`, `_install_sys_exit`, `_restore_sys_exit`, `_build_sys_exit_shim`, `_set_exit`, `_exit_details`, `record_exit_code`, `clear_stale_sys_exit`), `src/pubrun/tracker.py` (`Run._finalize_state` step 3 lines 2366-2385, `_stop_anchor`, `Run.stop`), `src/pubrun/core.py` (`_execute_boot_sequence`, `_RESERVED_RUN_FILES`, `_resolve_within_run_dir`, `_mark_run_activity`), `src/pubrun/__init__.py` (`_core_export_lock`, `if _is_spec_probe():`), `src/pubrun/_bootstrap.py` (`is_mode_selected`, `get_import_metadata`), `src/pubrun/writer.py:453-463` (`methods.md`/`methods.tex` generation), `docs/manifest.md:357`, `docs/api.md:118,327,340`, `docs/functional_spec.md:1084`, `schemas/manifest.schema.json:2424-2430` (`exit_code: ["integer", "null"]`), `tests/test_core_lifecycle_bugs.py`, `tests/test_signals.py`, `tests/test_explicit_api.py`, `tests/test_import_modes.py`, and commit `2d7c8c3`.
- Verified: every referenced file, symbol, doc anchor, schema type, test class/function, and git commit exists and matches the plan's claims. Empirically verified on Python 3.14.6: (a) cached `import` / `from ... import` reads `__spec__` from caller bytecode `IMPORT_NAME`, whereas plain attribute access reads on `LOAD_ATTR` and `importlib.import_module` reads from `_find_and_load`; (b) module-level `raise SystemExit(3)` stops on `RAISE_VARARGS`, whereas caught `raise SystemExit(5)` followed by a helper `deep()` raising `SystemExit(7)` stops `<module>` on `CALL` (establishing `PR-001`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, 1 `IPD-Z603` info advisory for 10 `Scope-Paths`, documented in `- Size assessment: exception`), 1:1 E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), `- Scope-Paths:` (10 paths), `- Item-Dependencies: none`, live-artifact/test-name convention, CI `typecheck` commands, and S7 execution contract.
- Found: `E-05`/`V-05` omitted `mypy --python-version 3.10` (`.github/workflows/ci.yml:260`), a mechanical zero-em/en-dash check on added lines of the three user-facing doc files, and the post-push 3-OS CI-matrix note; `V-02`..`V-04` treated test function names as binding bars; `E-03` suggested `pytest.warns` instead of `caplog`; and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-004`, `PR-005`).

### Step R3

- Checked: security and privacy across `E-01`..`E-05` (full form).
- Verified: `builtins.exit`/`quit` shims and `main_frame_exit_evidence()` both route arbitrary `SystemExit` arguments through `_exit_details(..., owner._config)` -> `format_safe_error_detail` (redacting non-integer messages); `PR-001` ensures raw `SystemExit` arguments and the saved `__main__` frame are cleared on `uninstall()` and rollback so sensitive objects are not retained past finalization; `_RESERVED_RUN_FILES` adds integrity protection against overwriting generated `methods.md`/`methods.tex`; and the `E-04` hook isolates boot errors without crashing host imports.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync).
- Found: three correctness/lifetime gaps in `E-02` (`PR-001`), callable-class and `code=` kwarg gaps in `E-01` (`PR-002`), thread-safety/exception/lazy-import gaps in `E-04` (`PR-003`), and verification gaps in `E-03`/`E-05`/`V-02`..`V-05` (`PR-004`). All fixed in place. Spec/doc sync (`docs/manifest.md`, `docs/api.md`, `docs/functional_spec.md`) is complete and `schemas/manifest.schema.json` already allows `exit_code: ["integer", "null"]`.

### Step R5

- Checked: all eight reviewer personas (`QA/QC`, `Testing and regression`, `UI/UX`, `Architect`, `Software engineer`, `Power user`, `Novice`, `Stakeholder`) per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`.
- Findings surfaced across personas: QA/QC and Software Engineer caught the `sys.exit(0)` outcome-clobbering bug, the caught-`SystemExit(5)`-then-`deep()` false attribution bug, and the `issubclass` `TypeError` crash on non-type callables (`PR-001`); Power User / Interactive REPL caught `exit(code=4)` and callable-class `__repr__`/`__str__` requirements (`PR-002`); Architect caught concurrent-thread import races and lazy `dis`/`types` imports on `__init__.py` (`PR-003`); Testing/Regression caught missing `mypy --python-version 3.10` and `caplog` vs `pytest.warns` (`PR-004`).

### Step R6

- Checked: decomposition and splitting against `IPD-Z603` (10 `Scope-Paths`, 5 `E-*` items across 4 task groups).
- Assessed: `69wuq-teb39` is already Order 01 of Set `a1130-bugs` (orchestrator `37vip-xuh26`). Each `E-*` item has a single focused concern executable in one pass (`E-01` builtin exit shims, `E-02` implicit-finalization frame evidence + `sys.monitoring`, `E-03` 2-item frozenset + doc bullets, `E-04` spec-probe deferred boot hook, `E-05` targeted validation); 3 of the 10 paths are 1-to-2-line doc syncs kept with the code edits that change documented behavior. No split is recommended; `- Size assessment: exception` with `- Cohesion rationale:` is justified.

### Step R7

- Checked: Set `a1130-bugs` orchestrator `.aw/records/plans/pending/20261130-a1130-bugs-00-37vip-xuh26-fix-verified-correctness-bugs-found-by-the-2026-11-30-bugs-a.ipd.md` (child table row 01, completion criteria row 1, cross-IPD validation shared-file partitions for `src/pubrun/tracker.py` and `docs/manifest.md`, deferred `BUG-34`, and Order 08 `43qis-fus22` dependency `executed:69wuq-teb39`).
- Verified: `69wuq-teb39` aligns cleanly with `37vip-xuh26` and sibling plans with zero interface, scope-partition, or ordering conflicts.

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (all three entries carry explicit `- Carrier-Declined:` declarations matching `37vip-xuh26`), and findings `PR-001`..`PR-005` (all Low Remediation Risk and fixed in place). Zero blocking open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r4-engineering.md` A Correctness & D Anti-regression / `r5-personas.md` | `.aw/records/plans/pending/20261130-a1130-bugs-01-69wuq-teb39-fix-systemexit-exit-code-capture-and-reserved-methods-filena.ipd.md:35-44,62-77` (`E-02` Changes 1-4, Mermaid flowchart) vs `src/pubrun/tracker.py:2366-2385` (`Run._finalize_state`) | `E-02` had three runtime/correctness defects: (1) `Run._finalize_state` step 3 omitted checking whether `signal_capture` already recorded an `exit_code` before calling `main_frame_exit_evidence()` and mutating `_outcome = "failed"`, corrupting `sys.exit(0)` after a caught `raise SystemExit(5)` (contradicting Mermaid node `B -> R1`); (2) `main_frame_exit_evidence()` returned `("raised", code)` for any non-return opcode, misattributing an earlier caught `SystemExit(5)` when a helper `deep()` later raised `SystemExit(7)` (`f_lasti` is `CALL`, not `RAISE_VARARGS`); and (3) the `sys.monitoring` `CALL` callback omitted `isinstance(callable_obj, type)` (causing `TypeError` crashes on function calls), `weakref.ref(self)`, main-thread and `try/except` guards, lazy `dis` import, and `uninstall()`/rollback cleanup of `_main_frame`, stored arg, local events, callback, and tool id. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Tightened `E-02` Changes 1-4, Mermaid diagram, `## Proposed changes`, and `V-02` to check existing `exit_code is not None` first, require `opname == "RAISE_VARARGS"`, import `dis` lazily, guard `isinstance(callable_obj, type) and issubclass(...)` with `weakref.ref(self)`, main-thread check, and `try/except Exception`, clean up all frame/monitoring state in `uninstall()` and rollback, and add regression tests for both caught-then-`sys.exit(0)` and caught-then-`deep()` (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r4-engineering.md` A Correctness & D Anti-regression | `.aw/records/plans/pending/20261130-a1130-bugs-01-69wuq-teb39-fix-systemexit-exit-code-capture-and-reserved-methods-filena.ipd.md:54-60` (`E-01` Change 1) | `E-01` asked `_build_builtin_exit_shim` to forward `__repr__`/`__str__` and call `prev(*args)` without specifying a callable class (special methods resolve on the type, not a function instance's `__dict__`) and without accepting `**kwargs` (breaking `exit(code=4)` on `site.Quitter.__call__(self, code=None)`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01`, `## Proposed changes`, and `V-01` to specify a small callable class implementing `__call__(self, *args, **kwargs)` (handling 0/1 positional arg or single `code=` keyword arg while always delegating `prev(*args, **kwargs)`), `__repr__`, and `__str__`, plus an `exit(code=4)` subprocess test (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | IN-SCOPE | `r4-engineering.md` A Correctness & C Operability | `.aw/records/plans/pending/20261130-a1130-bugs-01-69wuq-teb39-fix-systemexit-exit-code-capture-and-reserved-methods-filena.ipd.md:91-101` (`E-04` Changes 1-2) vs `src/pubrun/__init__.py:404,533-536` (`_core_export_lock`, `if _is_spec_probe():`) | `E-04` left concurrent-thread double-boot protection, `try/except Exception` around `sys._getframe(1)`/`dis.get_instructions`, and lazy `types`/`dis` imports unspecified on the `__spec__` hook in `src/pubrun/__init__.py`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-04` Changes 1-2 and `## Proposed changes` to require lazy `types` and `dis` imports, `try/except Exception` around frame/bytecode lookup, and serialized one-shot `__class__` restoration via `object.__setattr__(self, "__class__", types.ModuleType)` under `_core_export_lock` (also restoring `__class__` immediately whenever `is_mode_selected()` is true) (recommendation strength: `very strong`). |
| PR-004 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing / `AGENTS.md` | `.aw/records/plans/pending/20261130-a1130-bugs-01-69wuq-teb39-fix-systemexit-exit-code-capture-and-reserved-methods-filena.ipd.md:85,105-109,154,171-195` (`E-03`, `E-05`, `## Required tests / validation`, `V-02`..`V-05`) vs `.github/workflows/ci.yml:259-260`, `tests/test_explicit_api.py:602,621-626`, `AGENTS.md#Matrix-validation discipline` | `E-05`/`V-05` omitted `mypy --python-version 3.10` (critical for `E-02`'s Python 3.12+ `sys.monitoring` code), a zero-em/en-dash check on added lines of the three edited user-facing docs, and the outstanding post-push 3-OS CI-matrix confirmation note; `E-03` mentioned `pytest.warns` even though `pubrun.artifact()` logs via `logging` (`caplog`); and `V-02`..`V-04` treated test function names as binding bars instead of pinned behaviors re-derived at execution time. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `mypy --python-version 3.10`, a portable Python em/en-dash check on added doc lines, and the post-push 3-OS CI-matrix note to `E-05`, `## Required tests / validation`, and `V-05`; specified `caplog` in `E-03`; and rewrote `V-02`..`V-04` to state pinned behaviors with test names as non-binding pointers re-derived at execution time (recommendation strength: `very strong`). |
| PR-005 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11, 12 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-a1130-bugs-01-69wuq-teb39-fix-systemexit-exit-code-capture-and-reserved-methods-filena.ipd.md:18,27,33-44,113,118,206` | Line 18 carried legacy `.agents/workflows/` fallback boilerplate; `API`, `CI`, and `OS` were unexpanded at first prose use; line 118 recommended dotted `module.function` instead of `path::Symbol`; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 18, expanded acronyms on first prose use, updated line 118 and key citations to `path::Symbol`, aligned Mermaid labels, and added explicit prohibition of hand-rolled `git mv` in gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (`prev(*args)`, `pytest.warns`, legacy `.agents/workflows/` boilerplate, missing `mypy --python-version 3.10`, inconsistent Mermaid `C`/`D` labels) and zero new questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
