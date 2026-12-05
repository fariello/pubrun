---
subject: 67bev-pux26
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/67bev-pux26.jsonl; use aw show 67bev-pux26; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 67bev-pux26

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-02-67bev-pux26-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 7`, `error: 0`, `warning: 0`, `info: 7` `IPD-C802`). Clear, concise, active wording; no diagram required under Requirement 12(c) because the plan fixes independent local capture defects rather than introducing a multi-step branching lifecycle or three-entity schema.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: a1128-bugs`, `- Order: 2`, `- Scope-Paths:` (6 files: `src/pubrun/capture/file_io.py`, `src/pubrun/capture/signals.py`, `src/pubrun/capture/console.py`, `src/pubrun/capture/resources.py`, `src/pubrun/capture/liveness.py`, `tests/test_capture_engine_bugs.py`), `- Item-Dependencies: none`, 5 E-items in 5 task groups.

1. No: internal capture correctness fixes preserving existing manifest schema and public APIs.
2. No: touches `pubrun` capture modules only; does not touch secret-redaction, commit, worktree-isolation, merge, or sandbox code.
3. Yes: 5 E-items in 5 task groups across 5 capture modules and 1 test file fixing 8 bugs.
4. Yes: `- Scope-Paths:` explicitly lists all 6 modified files.
5. Yes: defects in file I/O hashing, signal handler restoration, `finalization_lock`, or console teeing can corrupt provenance hashes, swallow lethal signals, deadlock/bypass locks, or crash host `print()`.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/capture/file_io.py` (`finalize_pending_registrations`, `ProvenanceFileProxy`, `hash_file_checked`, `_inspect_local_target`), `src/pubrun/capture/signals.py` (`SignalExitCapture`, `_install_signal_handlers`, `_make_handler`, `_restore_signal_handlers`, `finalization_lock`, `_finalize_active_run`), `src/pubrun/capture/console.py` (`TqdmSafeTee`, `ConsoleInterceptor`, `_cleanup_resources`), `src/pubrun/capture/resources.py` (`_get_cpu_percent_darwin`), `src/pubrun/capture/liveness.py` (`_check_command_windows`, `_match_script_in_tokens`), and all six test files (`tests/test_capture_engine_bugs.py`, `tests/test_file_registration.py`, `tests/test_file_io_provenance.py`, `tests/test_signals.py`, `tests/test_resources.py`, `tests/test_liveness.py`).
- Found: `Proposed changes` item 2 cited `_after_fork_in_child()` in `src/pubrun/capture/signals.py`, which does not exist in that module (only the `finally:` block of `_finalize_active_run` resets `_finalizing_active_run`). Recorded as `PR-001` and fixed in place.

### Step R2

- Checked: E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`), `- Scope-Paths:` fence, `- Item-Dependencies: none`, concrete non-tautological evidence in every `V-*`, runtime-demonstration reachability, and `## Approval and execution gate`.
- Found: `## Approval and execution gate` omitted the never-push rule, the explicit scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, and conditional runner/executor ownership of `aw ipd finalize`. Recorded as `PR-002` and fixed in place.

### Step R3

- Checked: security and privacy implications across file I/O path anchoring, signal handler preservation, console stream guards, and subprocess/command-line parsing.
- Verified: anchoring relative paths at open/registration time prevents hashing unintended files after `os.chdir()`; skipping C-level signal handlers avoids breaking native runtime signal semantics; passing `LC_ALL=C` to BSD `ps` and tokenizing quoted Windows command lines introduce no injection or privilege surface.

### Step R4

- Checked: correctness and data integrity (anchored paths, digest mismatch accounting, thread-scoped `finalization_lock`, `None` stream guard, final `\r` flush, `LC_ALL=C`, Win32 quote parsing), architecture (minimal local fixes reusing existing helpers), anti-regression behavioral tests in `tests/test_capture_engine_bugs.py`, exact validation commands (`pytest` + `mypy`), right-sizing (5 E-items, 6 Scope-Paths), and `## Spec / documentation sync` truthfulness.
- Verified: no additional actionable defects found.

### Step S5

- Checked: `## Open questions` contains `None.`. `PR-001` and `PR-002` were fixed in place (both Low remediation risk). Zero open or deferred items remain, and zero human decisions are needed. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | LOW | IN-SCOPE | R1 / References | `src/pubrun/capture/signals.py` (`_finalize_active_run`:129-147) | `Proposed changes` item 2 cited `_after_fork_in_child()` in `src/pubrun/capture/signals.py`, which does not exist; `_finalizing_active_run` is reset only in the `finally:` block of `_finalize_active_run`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced `(reset in finally: and _after_fork_in_child())` with `(reset in the finally: block of _finalize_active_run)` (recommendation strength: very strong). |
| PR-002 | MEDIUM | UNDER-SCOPE | R2 / Plan executability | `.aw/records/plans/pending/20261128-a1128-bugs-02-67bev-pux26-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md#Approval and execution gate` | `## Approval and execution gate` omitted the never-push rule, the scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added all missing execution-contract clauses in place (recommendation strength: very strong). |


## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-02-67bev-pux26-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` before revisions exited `0` (`outcome: clean`, `error: 0`, `warning: 0`, `info: 7` `IPD-C802`). No Mermaid diagram is required under Requirement 12(c) because the plan fixes eight localized, independent capture defects rather than introducing a three-entity schema or multi-step branching lifecycle. Normalized all code citations to `path::Symbol` and replaced the fragile `-k` filter in `V-03` (`PR-008`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Detailed Implementation Checklist`, `## Findings`, `## Proposed changes` | Four bundled E-items covering two bugs each; prose citations without `path::Symbol` | Nine single-concern E-items (`E-01`..`E-09`) across 5 task groups with `path::Symbol` citations and explicit compatibility, fork-safety, typing, and cross-platform mechanics | `PR-003`..`PR-008`, spec Section 11.1 |
| `## Validation and cross-check` | Five V-items with fragile `-k` filter, omitting `test_capture.py`, `test_exec_foundation.py`, `test_hook_ownership_rollback.py`, `test_runtime_safety.py`, `-p randomly`, and win32/darwin `mypy` | Nine 1:1 V-items (`V-01`..`V-09`) demanding pasted diffs, randomized `pytest` across all ten affected suites, and three-platform `mypy` | `PR-007`, `PR-008` |
| `## Approval and execution gate` | `- Size assessment: standard` / `Cohesion rationale: not required` | `- Size assessment: exception` with explicit cohesion rationale for 9 single-concern E-items across 5 task groups and 6 Scope-Paths | `PR-007` |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-bugs`, `- Order: 2`, `- Scope-Paths:` 6 files: `src/pubrun/capture/file_io.py`, `src/pubrun/capture/signals.py`, `src/pubrun/capture/console.py`, `src/pubrun/capture/resources.py`, `src/pubrun/capture/liveness.py`, `tests/test_capture_engine_bugs.py`; `- Item-Dependencies: none`), 8 bugs across 5 capture modules in Set `a1128-bugs` with orchestrator `20web-xix93`, downstream dependent `54ves-jes61`, and cross-Set dependents `50daq-yum47`, `25tut-jev33`, and `20sik-maj10`.

1. No: internal capture correctness fixes preserving existing manifest schema and public APIs.
2. No: touches `pubrun` capture modules only, not private-data/commit/worktree/sandbox guardrails.
3. Yes: fixes eight distinct correctness defects across five capture modules and one test file inside Set `a1128-bugs` (reorganized into 9 single-concern E-items across 5 task groups).
4. Yes: `- Scope-Paths:` explicitly lists all 6 modified files.
5. Yes: defects in `finalization_lock` / `_finalizing_active_run` compatibility, POSIX fork reset, file provenance anchoring, signal handler preservation, console `None`-stream wrapping, or Windows `wmic` matching can deadlock tests/processes, corrupt provenance hashes, swallow signals, or fail cross-platform CI.

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/capture/file_io.py` (`hash_file_checked`:628-992, `sample_hash_file_checked`:1014-1045, `_PendingRegistration`:1492-1532, `_inspect_local_target`:2083-2580, `register_file_provenance`:2720-2960, `finalize_pending_registrations`:3022-3112, `ProvenanceFileProxy`:3114-3810); `src/pubrun/capture/signals.py` (`_finalizing_active_run`, `in_signal_finalization`, `finalization_lock`, `_finalize_active_run`, `SignalExitCapture`:49-548); `src/pubrun/tracker.py` (`_after_fork_in_child`:194-202); `src/pubrun/capture/console.py` (`TqdmSafeTee`:90-338, `ConsoleInterceptor`:341-694); `src/pubrun/capture/resources.py` (`_get_cpu_percent_darwin`:326-350, `in_signal_finalization` usage :950); `src/pubrun/capture/liveness.py` (`_script_name_forms`:109-126, `_match_script_in_tokens`:138-165, `_check_command_windows`:200-218, `_get_cpu_macos`:466-482); `tests/test_signals.py` (:414, 543-653); `tests/conftest.py` (:217); `tests/test_capture.py` (:301-425); `tests/test_exec_foundation.py` (:290-345); `tests/test_liveness.py` (:395-515); `CONTRIBUTING.md`; `pyproject.toml`.
- Found: Round 1 `PR-001` mistakenly removed fork-safety reset because `_after_fork_in_child()` lives in `src/pubrun/tracker.py:194-202` rather than `signals.py`; `tests/test_signals.py:414,543-653` and `tests/conftest.py:217` directly access `signals_mod._finalizing_active_run`; `src/pubrun/capture/liveness.py:118` uses host `PurePath(tok).name` which fails on Windows backslash paths under Linux/macOS; `src/pubrun/capture/file_io.py:3541` `_readlink_normalized(self._raw_path)` was missed; and `src/pubrun/capture/console.py:98` types `original_stream: TextIO` instead of `Optional[TextIO]`. All repaired in place (`PR-003`..`PR-006`).

### Step R2

- Checked: E/V bijection (`E-01`..`E-09` <-> `V-01`..`V-09`), `- Scope-Paths:` fence (6 paths, all edited and zero undeclared paths), `- Item-Dependencies: none`, `- Highest E allocated: 09`, concrete non-tautological evidence in every `V-*`, runtime-demonstration reachability (all V-items demand diffs and test output, reachable by construction), and `## Approval and execution gate` (complete five-point execution contract).
- Verified: `aw ipd lint --phase review-finalize --agent` after revisions exited `0` (`outcome: clean`, `error: 0`, `warning: 0`).

### Step R3

- Checked: security and privacy implications across file I/O path anchoring, signal handler preservation, console `None`-stream safety, BSD `ps` env isolation, and Win32 command-line tokenization.
- Verified: anchoring relative paths at open/registration time prevents inspecting or hashing unintended files after `os.chdir()`; leaving C-level signal handlers intact avoids breaking native runtime safety; `LC_ALL=C` and pure-Python Win32 tokenization introduce zero shell/injection surface; tests stay confined to `tmp_path` and mocks.

### Step R4

- Checked: A (correctness and data integrity), C (architecture and operability), D (anti-regression and domain invariants), E (testing and verification), F (KISS, principles, UX), right-sizing and conceptual density, and `## Spec / documentation sync`.
- Found and fixed:
  - `PR-003` (BLOCKER): replacing `_finalizing_active_run` with `_finalizing_thread_ident` would break/deadlock `tests/test_signals.py:414,543-653`, break `tests/conftest.py:217`, omit thread-scoping of `in_signal_finalization()`, and drop POSIX fork-safety after Round 1 `PR-001`; fixed with backward-compatible `_finalizing_active_run` + `_finalizing_thread_ident` + `_finalizing_pid`, `in_signal_finalization()` delegation, and self-contained `os.register_at_fork` in `signals.py` (`E-04`).
  - `PR-004` (BLOCKER): `src/pubrun/capture/liveness.py:118` (`_script_name_forms`) uses host `PurePath(tok).name`, which fails to extract `"my train.py"` from `"C:\work\my train.py"` on Linux/macOS CI; fixed via `_split_windows_cmdline` plus `windows: bool = False` (`PureWindowsPath` when `True`) in `_script_name_forms` and `_match_script_in_tokens` (`E-08`).
  - `PR-005` (HIGH): `BUG-09` passing `path_str=item.normalized_path` overwrote `record["path"]` at `level="name"` (`file_io.py:2107,2128`), missed `_readlink_normalized(self._raw_path)` (`file_io.py:3541`) and `OSError` fallback in `ProvenanceFileProxy.__init__`, and `BUG-13` must gate all 11 `budget.record_outcome(...)` call sites in `hash_file_checked`; fixed in `E-01` and `E-02`.
  - `PR-006` (MEDIUM): `BUG-10` could falsely set `_signals_unavailable = True` ("not running on the main thread") if all target signals had C-level handlers; `BUG-12` needed `Optional[TextIO]` typing and `TqdmSafeTee.isatty()` returning `False` for `None`; `BUG-15` needed `flush(self, *, final: bool = False)` bypassing `_tee_paused()` on shutdown, clearing `_pending_cr = False`, and emitting no blank line on empty buffer; fixed in `E-03`, `E-05`, and `E-06`.
  - `PR-007` (MEDIUM): four bundled two-bug E-items decomposed into nine single-concern E-items (`E-01`..`E-09`) across 5 task groups with `- Size assessment: exception` cohesion rationale.
  - `PR-008` (MEDIUM): normalized citations to `path::Symbol`, replaced brittle `-k` filter, and expanded validation to all ten coupled test suites with `--no-cov -p randomly` plus three-platform `mypy`.
- Verified `## Spec / documentation sync`: truthful (`N/A`); all eight fixes are internal capture correctness fixes preserving existing manifest schema and public APIs.

### Step R5

- Checked: all eight reviewer personas per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas` (QA/QC, Testing and regression, UI/UX, Architect, Software engineer, Power user, Novice, Stakeholder).
- QA/QC and Testing: caught the `tests/test_signals.py` deadlock/breakage (`PR-003`), POSIX failure of `PurePath` on Windows `wmic` paths (`PR-004`), all 11 `budget.record_outcome` sites in `hash_file_checked` (`PR-005`), and missing coupled test suites + `-p randomly` + 3-platform `mypy` (`PR-008`).
- Architect and Software engineer: caught the dropped POSIX fork reset (`PR-003`), `_readlink_normalized` omission (`PR-005`), `_signals_unavailable` false-positive on all-C-handler environments (`PR-006`), `Optional[TextIO]` + `isatty()` on `TqdmSafeTee` (`PR-006`), and shutdown `_tee_paused()` / empty-buffer edge cases (`PR-006`).
- Power user, Novice, UI/UX, Stakeholder: verified CUDA/MPI/OpenMP native signal handlers stay intact, `pythonw.exe` users do not hit `AttributeError` on `print()`/`isatty()`, final progress-bar lines survive shutdown, and cross-locale macOS CPU polling works cleanly.

### Step R6

- Checked: decomposition and splitting suitability.
- Assessed: `67bev-pux26` is already a scoped child IPD (Order 02 of 8) inside Set `a1128-bugs` (`20web-xix93`), covering 6 `- Scope-Paths:` (5 capture modules + 1 test file). Decomposing the four bundled E-items into nine single-concern E-items (`E-01`..`E-09`) across 5 task groups resolves conceptual density in place without fragmenting Set `a1128-bugs`. Recorded `- Size assessment: exception` with cohesion rationale in `## Approval and execution gate`.

### Step R7

- Checked: cross-plan consistency with Set `a1128-bugs` orchestrator `20web-xix93` and siblings `69qas-zes57` (Order 01) through `54ves-jes61` (Order 08), plus cross-Set neighbors `50daq-yum47` (`a1128-edge`), `25tut-jev33` (`a1128-edge`), and `20sik-maj10` (`a1128-compat`).
- Verified:
  - All eight children of Set `a1128-bugs` keep strictly disjoint `src/` modules; `20web-xix93` and `54ves-jes61` reference `67bev-pux26` by plan ID and `BUG-09`..`BUG-16`, not internal `E-*` numbers.
  - `67bev-pux26` E-04's thread-/PID-scoped `in_signal_finalization()` aligns directly with `69qas-zes57` E-03 (`BUG-02`), which calls `in_signal_finalization()` rather than reading `_finalizing_active_run` directly, and keeps `67bev-pux26` disjoint from `tracker.py` via its own `os.register_at_fork` hook.
  - Cross-Set neighbors `50daq-yum47` (deferring `EC-19` to `67bev-pux26`), `25tut-jev33` (deferring `EC-17` and trailing `\r` flush to `67bev-pux26`), and `20sik-maj10` (identical `LC_ALL=C` change + native `QueryFullProcessImageNameW` before the `wmic` fallback) are fully compatible and composable in either merge order.

### Step S5

- Checked: `## Open questions` contains `None.`. All six Round 2 findings (`PR-003` through `PR-008`) had Low remediation risk and were fixed in place from repository evidence. Zero open or deferred items remain, and zero human decisions are needed. The lane outcome JSON records `"questions": []`.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | How should `BUG-11` thread-scope `finalization_lock` and `in_signal_finalization()` while preserving existing `tests/test_signals.py` and POSIX fork safety without editing `tracker.py`? | Keep `_finalizing_active_run` alongside `_finalizing_thread_ident` and `_finalizing_pid`, treat `_finalizing_active_run=True` with `_finalizing_thread_ident=None` as active for legacy tests, delegate `finalization_lock.__enter__` to `in_signal_finalization()`, and register `os.register_at_fork` directly in `signals.py`. | Deleting `_finalizing_active_run` and rewriting `tests/test_signals.py`, `tests/conftest.py`, and `src/pubrun/tracker.py`. | `tests/test_signals.py:414,543-653`, `tests/conftest.py:217`, `src/pubrun/tracker.py:197`, and Set `a1128-bugs` disjoint-`src/` partition with `69qas-zes57`. | yes |
| D-2 | How should `BUG-16` make Windows backslash path matching work identically on Linux/macOS CI and Windows? | Add `windows: bool = False` to `_script_name_forms` and `_match_script_in_tokens` (using `PureWindowsPath(tok).name` when `True`) and pass `windows=True` from `_check_command_windows`. | Switching `_script_name_forms` unconditionally to `PureWindowsPath` (which would split literal backslashes in POSIX filenames) or skipping the test on non-Windows. | `src/pubrun/capture/liveness.py:117-165` and `CONTRIBUTING.md` cross-platform test expectations. | yes |
| D-3 | Should `67bev-pux26` be split into multiple child IPDs or kept as Order 02 of Set `a1128-bugs` with 9 single-concern E-items? | Keep `67bev-pux26` as Order 02 of Set `a1128-bugs` with 9 single-concern E-items across 5 task groups and 6 Scope-Paths (`- Size assessment: exception`). | Splitting `67bev-pux26` into two child IPDs (forcing `no-go` and changing `20web-xix93`/`54ves-jes61`). | `67bev-pux26` is already a 6-path child plan matching Set `a1128-bugs` siblings, and 9 single-concern E-items satisfy `steps/r4-engineering.md` conceptual density. | yes |

### Step S6

- Checked: Because `E-01`..`E-05` were decomposed into `E-01`..`E-09` (`- Highest E allocated: 09`), performed a full second-pass re-review sweep across the entire revised plan (`lines 1-206`), verifying 1:1 `E-01`..`E-09` <-> `V-01`..`V-09` bijection, zero stale references to superseded numbering or deleted `_finalizing_active_run`, Scope-Paths accuracy (all 6 paths touched, zero undeclared paths), and `aw ipd lint --phase review-finalize --agent` exit `0` (`outcome: clean`, `0` errors, `0` warnings). No further edits or passes needed (`AW-REVIEW: DONE`).

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-003 | BLOCKER | IN-SCOPE | R4 / Anti-regression & Concurrency | `src/pubrun/capture/signals.py:49-148`, `tests/test_signals.py:414,543-653`, `tests/conftest.py:217`, `src/pubrun/tracker.py:197` | Replacing `_finalizing_active_run` with `_finalizing_thread_ident` would crash/deadlock `tests/test_signals.py` (`_finalizing_active_run = True` without thread ident), break `tests/conftest.py:217`, leave `in_signal_finalization()` unscoped, and drop POSIX fork-safety after Round 1 `PR-001`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Kept `_finalizing_active_run` alongside `_finalizing_thread_ident` and `_finalizing_pid`, scoped `in_signal_finalization()` with legacy fallback when `_finalizing_thread_ident is None`, delegated `finalization_lock.__enter__()` to `in_signal_finalization()`, and added self-contained `os.register_at_fork` reset in `signals.py` (`E-04`; recommendation strength: very strong). |
| PR-004 | BLOCKER | IN-SCOPE | R4 / Correctness & Cross-Platform | `src/pubrun/capture/liveness.py:117-165,200-218` (`_script_name_forms`, `_match_script_in_tokens`, `_check_command_windows`) | `_script_name_forms` uses host `PurePath(tok).name`, which on Linux/macOS returns `"C:\\work\\my train.py"` instead of `"my train.py"`, making `_check_command_windows` return `None` instead of `True` and failing `E-04`'s own test on every non-Windows runner. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `_split_windows_cmdline` and `windows: bool = False` (`PureWindowsPath(tok).name` when `True`) to `_script_name_forms` and `_match_script_in_tokens`, passed `windows=True` from `_check_command_windows` (`E-08`; recommendation strength: very strong). |
| PR-005 | HIGH | IN-SCOPE | R4 / Correctness | `src/pubrun/capture/file_io.py:628-992,2106-2569,3063-3078,3524-3545` (`hash_file_checked`, `_inspect_local_target`, `finalize_pending_registrations`, `ProvenanceFileProxy`) | Passing `path_str=item.normalized_path` overwrote `record["path"]` at `level="name"`; `ProvenanceFileProxy` omitted `_readlink_normalized(self._raw_path)` (`file_io.py:3541`) and `OSError` fallback in `__init__`; and `hash_file_checked` has 11 `budget.record_outcome(...)` call sites that must all be gated by `record_budget_outcome`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01` so `_inspect_local_target` uses `normalized_path` for filesystem I/O while preserving `path_str` at `level="name"`, anchored `_readlink_normalized` with `OSError` fallback in `ProvenanceFileProxy`, and updated `E-02` to gate all 11 `budget.record_outcome` call sites in `hash_file_checked` (recommendation strength: very strong). |
| PR-006 | MEDIUM | IN-SCOPE | R4 / Correctness & Typing | `src/pubrun/capture/signals.py:344-373`, `src/pubrun/capture/console.py:98,143,299-338,396-441,489-497` | `BUG-10` could falsely set `_signals_unavailable = True` ("not running on the main thread") if all signals had C-level handlers; `BUG-12` left `original_stream: TextIO` (breaking strict `mypy`) and `isatty()` crashing on `None`; `BUG-15` did not address `_tee_paused()` during shutdown, clearing `_pending_cr`, or empty-buffer no-blank-line handling. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified `OSError`/`ValueError`-only `_signals_unavailable` tracking (`E-03`), `Optional[TextIO]` + `TqdmSafeTee.isatty()` (`E-05`), and `TqdmSafeTee.flush(self, *, final: bool = False)` shutdown semantics (`E-06`; recommendation strength: strong). |
| PR-007 | MEDIUM | UNDER-SCOPE | R4 / Right-sizing | `.aw/records/plans/pending/20261128-a1128-bugs-02-67bev-pux26-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md#Detailed Implementation Checklist (TODO)` | Original `E-01`..`E-04` each bundled two distinct bugs (including unrelated `resources.py` macOS CPU polling and `liveness.py` Windows `wmic` parsing in `E-04`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Decomposed into nine single-concern E-items (`E-01`..`E-09`) across 5 task groups with 1:1 `V-01`..`V-09`, `- Highest E allocated: 09`, and `- Size assessment: exception` cohesion rationale (recommendation strength: strong). |
| PR-008 | MEDIUM | IN-SCOPE | Check P / Technical Writing & R4 / Validation | `.aw/records/plans/pending/20261128-a1128-bugs-02-67bev-pux26-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md#Validation and cross-check (verify before reporting done)`, `CONTRIBUTING.md:23-49` | Citations omitted `path::Symbol`; `V-03` used a fragile `-k` filter; and `E-05`/`V-05` omitted coupled test suites (`test_capture.py`, `test_exec_foundation.py`, `test_hook_ownership_rollback.py`, `test_runtime_safety.py`), `--no-cov -p randomly`, and win32/darwin `mypy`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Normalized citations to `path::Symbol`, replaced `-k` filter, and expanded `E-09`/`V-09` to all ten coupled suites with `--no-cov -p randomly` and three-platform `mypy` (recommendation strength: very strong). |
