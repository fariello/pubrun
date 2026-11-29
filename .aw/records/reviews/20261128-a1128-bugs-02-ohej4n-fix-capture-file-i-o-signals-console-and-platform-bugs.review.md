# Review findings: ipd ohej4n

- Subject-Id: ohej4n
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-02-ohej4n-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 7`, `error: 0`, `warning: 0`, `info: 7` `IPD-C802`). Clear, concise, active wording; no diagram required under Requirement 12(c) because the plan fixes independent local capture defects rather than introducing a multi-step branching lifecycle or three-entity schema.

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
| PR-002 | MEDIUM | UNDER-SCOPE | R2 / Plan executability | `.aw/records/plans/pending/20261128-a1128-bugs-02-ohej4n-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md#Approval and execution gate` | `## Approval and execution gate` omitted the never-push rule, the scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added all missing execution-contract clauses in place (recommendation strength: very strong). |
