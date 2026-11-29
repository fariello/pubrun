# Review findings: ipd t2hiym

- Subject-Id: t2hiym
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-01-t2hiym-fix-core-bootstrap-finalization-config-and-writer-bugs.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 7`, `error: 0`, `warning: 0`, `info: 7` `IPD-C802`). Confirmed clear, concise, active wording and verified the `flowchart TD` diagram in `## Goal` matches the finalization state machine described in `E-02` and Proposed changes item 2. No proofreading-only revisions were needed.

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
| PR-001 | MEDIUM | UNDER-SCOPE | R2 / Plan executability | `.aw/records/plans/pending/20261128-a1128-bugs-01-t2hiym-fix-core-bootstrap-finalization-config-and-writer-bugs.ipd.md#Approval and execution gate` | `## Approval and execution gate` omitted the never-push rule, the scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added all missing execution-contract clauses in place (recommendation strength: very strong). |
