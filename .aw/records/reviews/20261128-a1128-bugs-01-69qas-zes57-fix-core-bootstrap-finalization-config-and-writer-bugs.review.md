---
subject: 69qas-zes57
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/69qas-zes57.jsonl; use aw show 69qas-zes57; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 69qas-zes57

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-01-69qas-zes57-fix-core-bootstrap-finalization-config-and-writer-bugs.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 7`, `error: 0`, `warning: 0`, `info: 7` `IPD-C802`). Confirmed clear, concise, active wording and verified the `flowchart TD` diagram in `## Goal` matches the finalization state machine described in `E-02` and Proposed changes item 2. No proofreading-only revisions were needed.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: a1128-bugs`, `- Order: 1`, `- Scope-Paths:` (7 files: `src/pubrun/_bootstrap.py`, `src/pubrun/core.py`, `src/pubrun/tracker.py`, `src/pubrun/writer.py`, `src/pubrun/roots.py`, `tests/test_core_lifecycle_bugs.py`, `tests/test_import_modes.py`), `- Item-Dependencies: none`, 5 E-items in 5 task groups.

1. No: restores existing documented runtime contracts (bootstrap mode selection, finalization synchronization, active-run `annotate`/`phase` guards, `paused()` subprocess wrappers, atomic writes, `output_dir` migration rollback, and `registry.enabled` boolean parsing) without altering CLI flags, config keys, or manifest schema.
2. No: touches `pubrun` core runtime/lifecycle modules only; does not touch secret-redaction, commit, worktree-isolation, merge, or sandbox code.
3. Yes: 5 E-items in 5 task groups across 5 production modules and 2 test files fixing 8 bugs.
4. Yes: `- Scope-Paths:` explicitly lists all 7 modified files.
5. Yes: defects in run finalization, atomic JSON writing, `output_dir` migration (`shutil.move`), or import-time bootstrap could corrupt manifests/artifacts, lose `stdout.log`/`methods.*`, or break `import pubrun`.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/_bootstrap.py::is_mode_submodule_import_in_progress`, `src/pubrun/core.py::annotate`, `src/pubrun/core.py::start`, `src/pubrun/core.py::phase.__enter__`, `src/pubrun/core.py::_PubrunSubprocessNamespace.run`, `src/pubrun/core.py::_PubrunSubprocessNamespace.Popen`, `src/pubrun/core.py::popen`, `src/pubrun/tracker.py::Run._bootstrap_engines`, `src/pubrun/tracker.py::Run._merge_and_migrate`, `src/pubrun/tracker.py::Run._finalize_state`, `src/pubrun/writer.py::_atomic_json_write`, `src/pubrun/writer.py::ArtifactWriter.write_artifacts`, `src/pubrun/roots.py::_is_auto_registration_enabled`, and existence of all six test files (`tests/test_core_lifecycle_bugs.py`, `tests/test_import_modes.py`, `tests/test_tracker.py`, `tests/test_writer.py`, `tests/test_roots.py`, `tests/test_pause_resume.py`).
- Verified: every cited file, symbol, and defect claim resolves accurately against the current workspace.

### Step R2

- Checked: E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`), `- Scope-Paths:` fence, `- Item-Dependencies: none`, concrete non-tautological evidence in every `V-*`, runtime-demonstration reachability, and `## Approval and execution gate`.
- Found: `## Approval and execution gate` omitted the never-push rule, the explicit scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, and conditional runner/executor ownership of `aw ipd finalize`. Recorded as `PR-001` and fixed in place.

### Step R3

- Checked: security and privacy implications across bootstrap frame inspection, atomic file writing, `output_dir` migration, and registry boolean parsing.
- Verified: restricting frame inspection to `importlib._bootstrap`/`_frozen_importlib` prevents user locals from spoofing mode selection; `BaseException` cleanup and temp-file + `os.replace()` prevent partial-write artifacts and `.tmp` leaks; strict boolean parsing prevents `"false"`/`"0"`/`"no"`/`"off"` from enabling registry writes.

### Step R4

- Checked: correctness and data integrity (atomic writes, lock ordering, finalization barrier, migration rollback), architecture (reuses existing `_BOOL_TRUE`/`_BOOL_FALSE`, `finalization_lock`, `disable_spy`/`_spy_bypassed`, `resolve_import_mode`), anti-regression behavioral tests in `tests/test_core_lifecycle_bugs.py` and `tests/test_import_modes.py`, exact validation commands (`pytest` + `mypy`), right-sizing (5 E-items, 7 Scope-Paths), and `## Spec / documentation sync` truthfulness.
- Verified: no additional actionable defects found.

### Step S5

- Checked: `## Open questions` contains `None.`. `PR-001` was fixed in place (Low remediation risk). Zero open or deferred items remain, and zero human decisions are needed. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | R2 / Plan executability | `.aw/records/plans/pending/20261128-a1128-bugs-01-69qas-zes57-fix-core-bootstrap-finalization-config-and-writer-bugs.ipd.md#Approval and execution gate` | `## Approval and execution gate` omitted the never-push rule, the scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added all missing execution-contract clauses in place (recommendation strength: very strong). |


## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-01-69qas-zes57-fix-core-bootstrap-finalization-config-and-writer-bugs.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 (including requirement 12(d) diagram alignment) and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` before revisions exited `0` (`outcome: clean`, `error: 0`, `warning: 0`, `info: 7` `IPD-C802`). Found diagram contradiction with normative prose (edge `G --> H` claimed same-thread signal re-entry froze timing, omitting already-finalized fast return and bounded cross-thread signal timeout fallback) and non-canonical code citations (recorded under `PR-010`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` diagram | Edge `G --> H` claimed same-thread signal re-entry froze timing; omitted already-finalized fast return and signal-timeout branch | Separate emergency-write node `L` without freezing timing or latching `_artifacts_written`; added `_finalized` fast return, bounded cross-thread signal wait timeout, and post-`_write_lock` `_active_run` clearing | `PR-010`, technical-writing requirement 12(d) |
| `## Detailed Implementation Checklist`, `## Findings`, `## Proposed changes` | Four bundled E-items covering two bugs each; prose citations without `path::Symbol` | Nine single-concern E-items (`E-01`..`E-09`) across 5 task groups with `path::Symbol` citations and explicit concurrency/lock-order/edge-case contracts | `PR-002`..`PR-010`, spec Section 11.1 |
| `## Validation and cross-check` | Five V-items omitting `test_capture_isolation.py`, `test_api.py`, `test_explicit_api.py`, `test_signals.py`, `-p randomly`, and win32/darwin `mypy` | Nine 1:1 V-items (`V-01`..`V-09`) demanding pasted diffs, randomized `pytest` across all ten affected suites, and three-platform `mypy` | `PR-002`, `PR-009`, `PR-010` |
| `## Approval and execution gate` | `- Size assessment: standard` / `Cohesion rationale: not required` | `- Size assessment: exception` with explicit cohesion rationale for 9 single-concern E-items across 5 task groups and 7 Scope-Paths | `PR-009` |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-bugs`, `- Order: 1`, `- Scope-Paths:` 7 files: `src/pubrun/_bootstrap.py`, `src/pubrun/core.py`, `src/pubrun/tracker.py`, `src/pubrun/writer.py`, `src/pubrun/roots.py`, `tests/test_core_lifecycle_bugs.py`, `tests/test_import_modes.py`; `- Item-Dependencies: none`), 8 bugs across 5 production modules in a Set with downstream dependent `54ves-jes61` and orchestrator `20web-xix93`.

1. No: restores existing documented runtime contracts (`docs/api.md`, `docs/architecture.md`, `docs/configuration.md`, `docs/functional_spec.md`) without changing CLI options, config keys, or manifest schema.
2. No: touches `pubrun` core runtime/lifecycle modules, not private-data/commit/worktree/sandbox guardrails.
3. Yes: fixes eight distinct correctness defects across five production modules and two test files inside Set `a1128-bugs` (reorganized into 9 single-concern E-items across 5 task groups).
4. Yes: `- Scope-Paths:` explicitly lists all 7 modified files.
5. Yes: defects in run finalization synchronization, signal re-entrancy, lock ordering (`_run_lock`, `_write_lock`, non-reentrant `_print_log_lock`), atomic writes, or `event_stream` teardown can deadlock processes, corrupt `manifest.json`, lose logs/methods, or break existing tests (`tests/test_capture_isolation.py`).

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/_bootstrap.py` (`is_mode_submodule_import_in_progress`:307-335, `is_spec_probe_in_progress`:338-370, `select_mode`:176-305); `src/pubrun/__init__.py` (target-aware routing :522-579); `src/pubrun/_config_boot.py` (`resolve_import_mode`:267-301); `src/pubrun/core.py` (`annotate`:210-234, `start`:281-353, `phase`:627-868, `_execute_boot_sequence`:1005-1057, `report`:1103-1161, `artifact`:1163-1201, `_get_print_log_lock`:1203-1212, `_close_print_log_handle`:1215-1246, `print`:1270-1360, `_PubrunSubprocessNamespace`:1735-1932, `popen`:1935-2058); `src/pubrun/tracker.py` (`_after_fork_in_child`:164-344, `Run.__init__`:556-839, `_write_lock_file`:994-1081, `_bootstrap_engines`:1194-1523, `_merge_and_migrate`:1524-1777, `_rollback_owned_hooks`:1778-1948, `_finalize_state`:1949-2068, `_outcome_from_signal_capture`:2069-2095, `_build_timing_dict`:2179-2248, `stop`:2250-2305, `to_manifest_dict`:2316-2559); `src/pubrun/writer.py` (`_atomic_json_write`:139-187, `ArtifactWriter.write_artifacts`:333-438); `src/pubrun/roots.py` (`_BOOL_TRUE`/`_BOOL_FALSE`:30-31, `is_ephemeral_root`:102-138, `_is_auto_registration_enabled`:141-158, `register_root`:202-252); `src/pubrun/capture/signals.py` (`in_signal_finalization`:58-60, `finalization_lock`:63-100, `_finalize_active_run`:121-147, `SignalExitCapture`:150-548); `src/pubrun/capture/subprocesses.py` (`_spy_bypassed`:23-25, `_patched_popen_init`:313-322); `src/pubrun/capture/console.py` (`TqdmSafeTee.flush`:299); `src/pubrun/events.py` (`EventStream.close`:171-185); `tests/test_capture_isolation.py` (:640-757); `tests/test_writer.py` (:1-295); `tests/test_import_modes.py` (:1606-1770); `tests/test_roots.py` (:161-290); `tests/test_pause_resume.py` (:1-120); `CONTRIBUTING.md`; `pyproject.toml`; `docs/api.md`; `docs/architecture.md`; `docs/configuration.md`; `docs/functional_spec.md`.
- Found: `BUG-03` row cited unmodified `src/pubrun/__init__.py` while omitting `src/pubrun/core.py::start`; `BUG-04` proposed clearing `self.event_stream = None` in `Run._rollback_owned_hooks`, which directly contradicts `tests/test_capture_isolation.py:694` and `tests/test_capture_isolation.py:752` (`assert run.event_stream._file is None`); `EventStream` exposes `close()`, not `flush()`. All repaired in place (`PR-002`, `PR-005`, `PR-007`).

### Step R2

- Checked: E/V bijection (`E-01`..`E-09` <-> `V-01`..`V-09`), `- Scope-Paths:` fence (7 paths, all edited and no undeclared paths), `- Item-Dependencies: none`, `- Highest E allocated: 09`, concrete non-tautological evidence in every `V-*`, runtime-demonstration reachability (all V-items demand diffs and test output, reachable by construction), and `## Approval and execution gate` (complete five-point execution contract).
- Verified: `aw ipd lint --phase review-finalize --agent` after revisions exited `0` (`outcome: clean`, `error: 0`, `warning: 0`).

### Step R3

- Checked: security and privacy implications across bootstrap frame inspection, atomic file writing, `output_dir` migration, and registry boolean parsing.
- Verified: restricting `is_mode_submodule_import_in_progress` to `importlib._bootstrap`/`_frozen_importlib` prevents user locals from spoofing mode selection; `BaseException` cleanup and atomic temp-file + `os.replace()` prevent partial artifacts and `.tmp` leaks; strict boolean parsing prevents `"false"`/`"0"`/`"no"`/`"off"` from enabling registry writes; tests operate under `tmp_path` and isolated subprocesses without touching user home directories or secrets.

### Step R4

- Checked: A (correctness and data integrity), C (architecture and operability), D (anti-regression and domain invariants), E (testing and verification), F (KISS, principles, UX), right-sizing and conceptual density, and `## Spec / documentation sync`.
- Found and fixed:
  - `PR-002` (BLOCKER): `Run._rollback_owned_hooks` setting `self.event_stream = None` would break `tests/test_capture_isolation.py:694, 752`; replaced with `is_active` guards in `core.py::annotate`/`phase` and added missing coupled test suites to validation.
  - `PR-003` (BLOCKER): holding non-reentrant `threading.Lock` `_get_print_log_lock(self)` around `_close_print_log_handle(self)` in `Run._merge_and_migrate` would self-deadlock on every migration; fixed via unlocked `_close_print_log_handle_locked(run)` and strict lock ordering `_run_lock -> writer._write_lock -> _print_log_lock`.
  - `PR-004` (HIGH): clearing `tracker._active_run` inside `ArtifactWriter.write_artifacts` without specifying post-`_write_lock` ordering risked AB-BA deadlock with `pubrun-hw` (`src/pubrun/writer.py:349-360`); fixed to clear after releasing `_write_lock`, gated on `_finalized` and identity `tracker_mod._active_run is self.run`.
  - `PR-005` (HIGH): `BUG-02` omitted six required synchronization/re-entry mechanics (`fatal_signal_name()` classification, bounded `_finalization_done.wait` + `finally: set()`, `Run.stop()` `_finalization_started` guard, conditional `_artifacts_written` latch, fork/ghost state init, and `EventStream.close()` + `stdout_tee`/`stderr_tee.flush()` via lazy signals lookup); all specified explicitly in `E-03`.
  - `PR-006` (MEDIUM): `BUG-07` rollback omitted popping absent prior `core.output_dir` from `accumulated` to avoid shadowing `.pubrun.toml`; fixed in `E-07`.
  - `PR-007` (MEDIUM): `BUG-03` omitted `selected_by="pubrun"`, fail-safe error handling, and calling mode resolution before `self._write_lock_file()` in `Run._bootstrap_engines()`; `BUG-01` benefited from `range(64)` frame walk; fixed in `E-01` and `E-02`.
  - `PR-008` (MEDIUM): `BUG-05` exception paths and launch-time `Popen`/`popen` pause latching, `BUG-06` keeping `methods.{ext}` off `_atomic_json_write` spies, and `BUG-08` unrecognized-string fallback plus positive-control test against `is_ephemeral_root()` were underspecified; fixed in `E-04`, `E-06`, and `E-08`.
  - `PR-009` (MEDIUM): bundled two-bug E-items split into 9 single-concern E-items (`E-01`..`E-09`) across 5 task groups.
  - `PR-010` (MEDIUM): diagram contradiction fixed, citations normalized, and `E-09`/`V-09` aligned with CI (`--no-cov -p randomly` and three-platform `mypy`).
- Verified `## Spec / documentation sync`: truthful (`N/A`); all eight fixes restore already-documented runtime contracts in `docs/api.md`, `docs/architecture.md`, `docs/configuration.md`, and `docs/functional_spec.md`.

### Step R5

- Checked: all eight reviewer personas per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas` (QA/QC, Testing and regression, UI/UX, Architect, Software engineer, Power user, Novice, Stakeholder).
- QA/QC and Testing: caught the `tests/test_capture_isolation.py` regression (`PR-002`), vacuous `is_ephemeral_root()` test hazard (`PR-008`), missing `-p randomly` and coupled test suites (`PR-010`), and surviving-process emergency-write `_artifacts_written` latch (`PR-005`).
- Architect and Software engineer: caught the `_print_log_lock` non-reentrant self-deadlock (`PR-003`), `_write_lock -> _run_lock` AB-BA deadlock hazard (`PR-004`), `_write_lock_file()` ordering ahead of mode resolution (`PR-007`), and `EventStream` lacking `flush()` (`PR-005`).
- Power user, Novice, UI/UX, Stakeholder: verified that `pubrun.annotate()`/`phase()`/`report()`/`artifact()` no longer raise spurious `RuntimeError` when `[events].enabled = false`, `pubrun.paused()` honors explicit subprocess wrappers consistently with `SubprocessSpy`, and failed `output_dir` migration preserves other valid `start()` overrides without repeating failures.

### Step R6

- Checked: decomposition and splitting suitability.
- Assessed: `69qas-zes57` is already a scoped child IPD (Order 01 of 8) inside Set `a1128-bugs` (`20web-xix93`), covering 7 `- Scope-Paths:` (5 tightly coupled core/lifecycle/writer/roots files + 2 test files). Splitting the four bundled E-items into 9 focused single-concern E-items (`E-01`..`E-09`) across 5 task groups resolves conceptual density in place without fragmenting Set `a1128-bugs` or forcing a Set re-split. Recorded `- Size assessment: exception` with cohesion rationale in `## Approval and execution gate`.

### Step R7

- Checked: cross-plan consistency with Set `a1128-bugs` orchestrator `20web-xix93` and siblings `67bev-pux26` (Order 02), `76joj-xun68` (Order 03), `38poh-hub60` (Order 04), `36gib-den99` (Order 05), `30duh-qaz42` (Order 06), `28pox-fod77` (Order 07), and `54ves-jes61` (Order 08), plus cross-Set neighbors `87toy-yow49` (`a1128-edge`), `35jin-qah63` (`a1128-memres`), `23yug-gek29` (`a1128-edge`), and `23gew-hof80` (`a1128-perf`).
- Verified:
  - All eight children of Set `a1128-bugs` remain strictly disjoint on `src/` modules; `20web-xix93` and `54ves-jes61` depend on `69qas-zes57` by plan ID and bug IDs (`BUG-01`..`BUG-08`), not internal `E-*` numbers.
  - `69qas-zes57` calls `src/pubrun/capture/signals.py::in_signal_finalization()` (via `sys.modules.get`), remaining fully compatible with `67bev-pux26` E-02's thread-scoped `_finalizing_thread_ident` refactor in either execution order.
  - Cross-Set neighbors `87toy-yow49` (which also edits `src/pubrun/roots.py`) and `35jin-qah63` (which makes the identical `except BaseException:` change in `src/pubrun/writer.py::_atomic_json_write`) are compatible and composable in either merge order.

### Step S5

- Checked: `## Open questions` contains `None.`. All nine Round 2 findings (`PR-002` through `PR-010`) had Low remediation risk and were fixed in place from repository evidence. Zero open or deferred items remain, and zero human decisions are needed. The lane outcome JSON records `"questions": []`.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Where should fail-safe lazy mode selection (`BUG-03`) live and what `selected_by` should it record? | Add `ensure_mode_selected(selected_by: str = "pubrun")` in `src/pubrun/_bootstrap.py`, called by `core.start()` before `Run(...)` and by `Run._bootstrap_engines()` before `_write_lock_file()`. | Duplicating resolution blocks in `core.py` and `tracker.py`, or passing `selected_by="pubrun.start"`. | `src/pubrun/_bootstrap.py:137` already lazy-imports `_config_boot`; `src/pubrun/core.py:1005` uses `selected_by="pubrun"`; `src/pubrun/tracker.py:1007,1239` reads `get_selected_mode()` in `_write_lock_file()`. | yes |
| D-2 | How should `BUG-04` prevent post-finalization event emits without breaking existing tests? | Keep `self.event_stream` intact on normal finalization (clearing only on rollback as HEAD does), guard `annotate` and `phase` (`__enter__`, `__exit__`, `_emit_profile_saved`) on `is_active`, and clear `tracker._active_run` after `_write_lock` in `ArtifactWriter.write_artifacts`. | Setting `self.event_stream = None` during normal finalization and rewriting `tests/test_capture_isolation.py`. | `tests/test_capture_isolation.py:694,752` assert `run.event_stream._file is None` after `run.stop()`; `src/pubrun/tracker.py:1852,1870,1922` intentionally retain handles on normal finalization; `src/pubrun/writer.py:349-360` mandates `_run_lock -> _write_lock` order. | yes |
| D-3 | Should `69qas-zes57` be split into multiple child IPDs or kept as one child IPD with single-concern E-items? | Keep `69qas-zes57` as Order 01 of Set `a1128-bugs` with 9 single-concern E-items across 5 task groups and 7 Scope-Paths (`- Size assessment: exception`). | Splitting `69qas-zes57` into two child IPDs (forcing `no-go` and editing orchestrator `20web-xix93` and `54ves-jes61`). | `69qas-zes57` is already a 7-path child plan in Set `a1128-bugs` matching sibling children (`38poh-hub60`, `76joj-xun68`, `36gib-den99`, `28pox-fod77`), and 9 single-concern E-items satisfy `steps/r4-engineering.md` conceptual density. | yes |
| D-4 | How should `src/pubrun/roots.py::_is_auto_registration_enabled` handle unrecognized strings or `None` in `registry.enabled`? | Fall through to `PUBRUN_REGISTER_ROOT` and then default `True` (while handling `bool`, `_BOOL_TRUE`/`_BOOL_FALSE` strings, and `int` `0`/`1`). | Treating unrecognized strings as `True` via `bool(val)` or raising `ValueError`. | `src/pubrun/roots.py:150-157` and `src/pubrun/config.py:386-398` ignore unrecognized `PUBRUN_REGISTER_ROOT` strings and fall through safely without crashing host code. | yes |

### Step S6

- Checked: Because `E-01`..`E-05` were decomposed into `E-01`..`E-09` (`- Highest E allocated: 09`), performed a full second-pass re-review sweep across the entire revised plan (`lines 1-237`), verifying 1:1 `E-01`..`E-09` <-> `V-01`..`V-09` bijection, zero stale references to superseded numbering or `self.event_stream = None`, Mermaid diagram alignment with `E-03`/`E-05`, Scope-Paths accuracy (all 7 paths touched, zero undeclared paths), and `aw ipd lint --phase review-finalize --agent` exit `0` (`outcome: clean`, `0` errors, `0` warnings). No further edits or passes needed (`AW-REVIEW: DONE`).

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-002 | BLOCKER | IN-SCOPE | R4 / Anti-regression | `src/pubrun/tracker.py:1870-1871` (`Run._rollback_owned_hooks`), `tests/test_capture_isolation.py:694,752` (`assert run.event_stream._file is None`) | `E-03` and Proposed changes #3 instructed setting `self.event_stream = None` during normal finalization, which breaks existing assertions in `tests/test_capture_isolation.py` (`AttributeError: 'NoneType' object has no attribute '_file'`), and `E-05` omitted `tests/test_capture_isolation.py` from validation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed `self.event_stream = None` on normal finalization; guarded `core.py::annotate`, `phase.__enter__`, `phase.__exit__`, and `phase._emit_profile_saved` on `is_active` (`E-05`), and added `tests/test_capture_isolation.py`, `tests/test_api.py`, `tests/test_explicit_api.py`, and `tests/test_signals.py` to `E-09`/`V-09` (recommendation strength: very strong). |
| PR-003 | BLOCKER | IN-SCOPE | R4 / Concurrency | `src/pubrun/core.py:1203-1246` (`_get_print_log_lock`, `_close_print_log_handle`), `src/pubrun/tracker.py:1643` (`Run._merge_and_migrate`) | `E-04` and Proposed changes #4 instructed holding `_get_print_log_lock(self)` (a non-reentrant `threading.Lock`) across closing the print log handle and `shutil.move()`, which deadlocks immediately if `_close_print_log_handle(self)` is called while holding that same lock. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified extracting unlocked helper `src/pubrun/core.py::_close_print_log_handle_locked(run)` shared by `_close_print_log_handle` and `Run._merge_and_migrate`, preserving strict lock order `_run_lock -> writer._write_lock -> _print_log_lock` with zero re-entrant deadlock (`E-07`; recommendation strength: very strong). |
| PR-004 | HIGH | IN-SCOPE | R4 / Concurrency | `src/pubrun/writer.py:349-360` (`ArtifactWriter.write_artifacts`), `src/pubrun/tracker.py:1488-1496` (`_collect_hardware`) | `E-03` and Proposed changes #3 instructed clearing `tracker._active_run` when `write_artifacts()` finishes without specifying post-`_write_lock` ordering, `_finalized` gating, or identity check, risking AB-BA deadlock with `pubrun-hw` or clobbering a newer run. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified clearing `tracker._active_run` in `ArtifactWriter.write_artifacts()` AFTER releasing `self._write_lock`, gated on `getattr(self.run, "_finalized", False)`, under `finalization_lock(_run_lock, 2.0)` with identity check `tracker_mod._active_run is self.run` (`E-05`; recommendation strength: very strong). |
| PR-005 | HIGH | IN-SCOPE | R4 / Concurrency & Correctness | `src/pubrun/tracker.py:1949-2095,2274,258,783,817,945` (`Run._finalize_state`, `_outcome_from_signal_capture`, `Run.stop`, `_after_fork_in_child`), `src/pubrun/writer.py:391` (`ArtifactWriter.write_artifacts`), `src/pubrun/events.py:171` (`EventStream.close`) | `BUG-02` omitted six required mechanics: `_outcome_from_signal_capture` does not check `fatal_signal_name()` (leaving lethal signals classified as `"completed"`); `_finalization_done.wait(...)` had no signal-timeout bound or `finally: set()` guarantee; `Run.stop()` could overwrite `_outcome` while `_finalization_started` is `True`; `write_artifacts()` latched `_artifacts_written = True` unconditionally even on incomplete signal re-entry; fork/ghost paths lacked state init; and `EventStream` has `close()`, not `flush()`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified all six mechanics explicitly in `E-03` and Proposed changes #3, with targeted behavioral tests in `V-03` (recommendation strength: very strong). |
| PR-006 | MEDIUM | IN-SCOPE | R4 / Correctness | `src/pubrun/tracker.py:590-596,1582-1586,1718-1725` (`Run._merge_and_migrate`) | `BUG-07` rollback instructed restoring prior `core.output_dir` in `accumulated` without handling when prior `self._api_overrides` lacked `core.output_dir`, which would write `""` into `_api_overrides` and shadow `.pubrun.toml` on later `resolve_config` calls. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified popping `accumulated["core"]["output_dir"]` (and empty `"core"`) when absent from prior `_api_overrides`, restoring prior `self.config["core"]["output_dir"]` in `merged`, and preserving sibling overrides (`E-07`; recommendation strength: strong). |
| PR-007 | MEDIUM | IN-SCOPE | R4 / Correctness & R1 / References | `src/pubrun/_bootstrap.py:307-370` (`is_mode_submodule_import_in_progress`, `is_spec_probe_in_progress`), `src/pubrun/tracker.py:1007,1239,1301` (`_write_lock_file`, `_bootstrap_engines`), `src/pubrun/core.py:1005` (`_execute_boot_sequence`) | `BUG-03` omitted `selected_by`, fail-safe exception handling, and ordering before `self._write_lock_file()` (so direct `Run()` left `.pubrun.lock` with `import_mode: None`), cited unmodified `src/pubrun/__init__.py` while omitting `core.py::start`, and `BUG-01` left frame walk at `range(20)` vs `range(64)`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Defined shared fail-safe `src/pubrun/_bootstrap.py::ensure_mode_selected(selected_by="pubrun")`, wired into `core.start()` and top of `Run._bootstrap_engines()` before `_write_lock_file()`, aligned `BUG-03` citation, and bumped `BUG-01` walk to `range(64)` (`E-01`, `E-02`; recommendation strength: strong). |
| PR-008 | MEDIUM | IN-SCOPE | R4 / Correctness & Testing | `src/pubrun/core.py:1765-2035` (`_PubrunSubprocessNamespace`, `popen`), `tests/test_writer.py:190-195,291`, `src/pubrun/roots.py:141-158,221` (`_is_auto_registration_enabled`, `is_ephemeral_root`) | Three edge cases were underspecified: `BUG-05` did not cover exception paths or launch-time `Popen`/`popen` pause latching; `BUG-06` did not keep `methods.{ext}` separate from `_atomic_json_write` (which `tests/test_writer.py` spies on); `BUG-08` omitted unrecognized-string fallback and a positive-control test against `is_ephemeral_root()` under `PYTEST_CURRENT_TEST`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified all three edge cases and positive-control test explicitly in `E-04`, `E-06`, and `E-08` (recommendation strength: strong). |
| PR-009 | MEDIUM | UNDER-SCOPE | R4 / Right-sizing | `.aw/records/plans/pending/20261128-a1128-bugs-01-69qas-zes57-fix-core-bootstrap-finalization-config-and-writer-bugs.ipd.md#Detailed Implementation Checklist (TODO)` | Original `E-01`..`E-04` each bundled two distinct bugs (including unrelated modules `tracker.py` and `roots.py` in `E-04`, and complex finalization synchronization with writer cleanup in `E-02`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Decomposed into nine single-concern E-items (`E-01`..`E-09`) across 5 task groups with 1:1 `V-01`..`V-09`, `- Highest E allocated: 09`, and `- Size assessment: exception` cohesion rationale (recommendation strength: strong). |
| PR-010 | MEDIUM | IN-SCOPE | Check P / Technical Writing & Diagram, R4 / Validation | `.aw/records/plans/pending/20261128-a1128-bugs-01-69qas-zes57-fix-core-bootstrap-finalization-config-and-writer-bugs.ipd.md#Goal`, `CONTRIBUTING.md:23-49` | Goal Mermaid diagram contradicted prose (connecting same-thread signal re-entry to timing freeze and omitting fast-return/timeout branches); citations omitted `path::Symbol`; validation omitted `-p randomly --no-cov` and win32/darwin `mypy`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Repaired Mermaid diagram to match normative prose, normalized citations to `path::Symbol`, and updated `E-09`/`V-09` to run randomized `pytest` and three-platform `mypy` (recommendation strength: very strong). |
