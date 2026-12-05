---
subject: 88pod-xeb14
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/88pod-xeb14.jsonl; use aw show 88pod-xeb14; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 88pod-xeb14

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-05-88pod-xeb14-fix-exec-liveness-stale-remote-lock-close-out-elapsed-and-ex.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 18 carried legacy `.agents/workflows/` fallback boilerplate; key acronyms (`TUI`, `CRLF`, `TOCTOU`, `POSIX`, `CI`, `QA`, `CLI`) were unexpanded on first prose use; line 114 recommended dotted `module.function` citations instead of `path::Symbol`; and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-004`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 18 | Included legacy `.agents/workflows/` fallback path parenthetical | Clean technical-writing standard pointer | Remove unnecessary boilerplate (`PR-004`) |
| `## Goal`, `E-01`..`E-05`, `## Project conventions`, `## Findings`, `## Deferred`, `## Spec / documentation sync` | Unexpanded `TUI`, `CRLF`, `TOCTOU`, `POSIX`, `CI`, `QA`, `CLI`; dotted `module.function` citations | Expanded acronyms on first prose use; standardized code citations to `path::Symbol` | `p-proofread.md` Section 11.1 and technical writing Reqs 1, 11 (`PR-004`) |
| `E-01`, `V-01`, `## Proposed changes` | Updated only the `manifest is None` branch of `crash_diag.py::_evaluate_applicability`; omitted `bool` rejection for `wrapper_pid` and `wrapper_pid != pid` in `reconcile/local.py`; subprocess test used `sleep 3` with fixed 0.5 s delay and no `try/finally` cleanup | Extended `crash_diag.py::_evaluate_applicability` fix to the `outcome == "running"` startup-manifest branch (with `invocation.executable.basename` / `lock_data["script"]` fallback) and added test; enforced non-`bool` positive `wrapper_pid != pid` across all consumers; hardened subprocess test with `sleep 5`, `<ready>` polling, and `try/finally` cleanup | Fixes live-exec startup-manifest false crash diagnosis (`PR-001`) and prevents PID-1 bool probe and CI subprocess flakiness (`PR-002`) |
| `E-03`, `V-03`, `## Proposed changes` | Claimed unknown-start branch already writes `ended_at_utc = null` (at HEAD line 1479 sets a float unconditionally before the branch); did not specify `os.lstat`/`S_ISREG` or numeric `fallback_start` preservation | Explicitly moved `timing["ended_at_utc"]` inside the branches so both no-artifact-after-start and unknown-start cases write `None`, kept numeric `fallback_start` for schema-valid `started_at_utc`, and specified `os.lstat` + `stat.S_ISREG` + `math.isfinite` | Prevents stale non-null `ended_at_utc` or null `started_at_utc` and closes symlink TOCTOU (`PR-002`) |
| `E-04`, `V-04` | Did not specify early return when stripping trailing `\r` empties a lone `"\r"` chunk, or clearing `_pending_cr` after EOF append | Specified early return on empty post-strip text, explicit `_pending_cr = ""` reset at EOF, and lone `b"\r"` + `b"\n"` test case | Handles lone `\r` chunk boundary cleanly (`PR-002`) |
| `E-05`, `## Required tests / validation`, `V-01`..`V-05` | Omitted `mypy --python-version 3.10`, `docs/manifest.md` zero-em/en-dash check, `<N>` re-derivation, and post-push 3-OS CI-matrix note; `V-01`..`V-04` treated existing test function names as binding bars | Added `mypy --python-version 3.10`, portable Python dash check on added lines of `docs/manifest.md`, `<N>` re-derivation, and post-push CI-matrix note; rewrote `V-01`..`V-04` around pinned behaviors with non-binding test-name pointers | `.github/workflows/ci.yml:259-260`, `r2-executability.md`, and `AGENTS.md` (`PR-003`) |
| `## Approval and execution gate` (clause 5) | Did not explicitly forbid hand-rolled `git mv` | Added explicit `Never hand-roll git mv to executed/.` | Plan Review S7 execution contract (`PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-05-88pod-xeb14-fix-exec-liveness-stale-remote-lock-close-out-elapsed-and-ex.ipd.md` front matter, `E-01`..`E-05`, `- Scope-Paths:` (12 paths), and Set `a1130-bugs` orchestrator `37vip-xuh26`.
1. Yes. Changes `RunInfo` classification semantics (finalized manifest overrides any remote lock; remote lock without `started_at_utc` ages by mtime), persisted `manifest.json` timing written by `close_out_crashed_run` (with `docs/manifest.md` sync), and adds `wrapper_pid: Optional[int] = None` to `ReconciliationCandidate`.
2. No. Does not touch secret redaction, commits, worktree isolation, merges to main, or sandbox policy.
3. Yes. Declares 12 `Scope-Paths` (advisory `IPD-Z603`, documented with `- Size assessment: exception`) across `status.py`, `report/crash_diag.py`, three `reconcile/` modules, `exec_wrapper/runner.py`, `docs/manifest.md`, and 5 test files.
4. Yes. `- Scope-Paths:` lists all 12 files (`src/pubrun/status.py`, `src/pubrun/report/crash_diag.py`, `src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/engine.py`, `src/pubrun/reconcile/local.py`, `src/pubrun/exec_wrapper/runner.py`, `docs/manifest.md`, `tests/test_status_bugs.py`, `tests/test_exec_runner.py`, `tests/test_reconcile_local.py`, `tests/test_crash_diag.py`, `tests/test_timing_consumers.py`).
5. Yes. A liveness mistake in `_lock_owner_alive` or `_inspect_run_lock` can cause `pubrun clean` to delete a live run's logs or directory, or cause `close_out_crashed_run` to overwrite a live run's manifest and delete its lock; a closeout timing mistake persists bad data to `manifest.json` after removing `.pubrun.lock`.

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/status.py` (`_as_int`, `RunInfo._classify`, `RunInfo._load_from_manifest`, `RunInfo._load_from_lock`, `can_safely_auto_close_crashed_run`, `close_out_crashed_run`, `_inspect_run_lock`, `safe_delete_run_dir`, `clean_runs`), `src/pubrun/report/crash_diag.py` (`_check_local_process_alive`, `_evaluate_applicability`, `is_crash_diagnostic_applicable`, `diagnose_run`), `src/pubrun/reconcile/base.py` (`ReconciliationCandidate`), `src/pubrun/reconcile/engine.py` (`candidate_from_run_dir`, `reconcile_runs`), `src/pubrun/reconcile/local.py` (`_valid_pid`, `_can_handle_with_hostname`, `reconcile_batch`), `src/pubrun/exec_wrapper/runner.py` (`_PipeTeeThread`, `_write_exec_lock_file`, `run_exec` lines 960-1095), `src/pubrun/capture/liveness.py` (`is_same_process`), `docs/manifest.md` ("Legacy and estimated timing"), `docs/architecture.md` ("Duration Format"), `.github/workflows/ci.yml` (`typecheck`), `.aw/records/plans/pending/20261130-pubrunlabelc-01-56wiw-saj81-honor-pubrun-label-and-core-label-in-pubrun-exec-and-write-r.ipd.md` (`E-03` carrier for `BUG-22`), `tests/test_timing_consumers.py`, `tests/test_exec_consumers.py`, `tests/test_exec_runner.py`, `tests/test_status.py`, and `tests/test_reconcile_local.py`.
- Verified: every cited file, symbol, doc paragraph, carrier (`56wiw-saj81` E-03), and existing test exists. Found two factual discrepancies: (1) `run_exec` writes BOTH `.pubrun.lock` and a startup `manifest.json` (`outcome: "running"`), so `crash_diag.py::_evaluate_applicability` enters the `outcome == "running"` branch when `manifest` is present (`PR-001`); (2) in `close_out_crashed_run` (`src/pubrun/status.py:1479`), `timing["ended_at_utc"] = ended_at` is set before the `if started_at_val is not None:` branch, so the unknown-start branch does NOT currently write `ended_at_utc = None` (`PR-002`).

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, 1 `IPD-Z603` info advisory for 12 `Scope-Paths`, documented in `- Size assessment: exception`), 1:1 E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), `- Scope-Paths:` (12 paths), `- Item-Dependencies: none`, runtime-demonstration reachability (`V-01` names `src/pubrun/exec_wrapper/runner.py::run_exec` via `src/pubrun/__main__.py::_run_exec`), live-artifact/test-name convention, CI `typecheck` commands, and S7 execution contract.
- Found: `E-05`/`V-05` omitted `mypy --python-version 3.10`, the `docs/manifest.md` zero-em/en-dash check, `<N>` re-derivation, and the post-push 3-OS CI-matrix note; `V-01`..`V-04` treated existing test function names as binding bars (`PR-003`); and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-004`).

### Step R3

- Checked: security and privacy across `E-01`..`E-05` (full form), including symlink safety in `close_out_crashed_run`, PID-1 probe protection on malformed `bool` `wrapper_pid`, and preservation of remote-lock deletion safeguards in `clean_runs` / `safe_delete_run_dir`.
- Found: specifying `os.lstat` + `stat.S_ISREG` closes symlink TOCTOU when inspecting run artifacts for mtime estimation, and rejecting `bool` for `wrapper_pid` prevents a malformed `"wrapper_pid": true` lock from probing PID 1 (`PR-002`). No secrets or privilege boundaries are weakened.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync).
- Found: missing `outcome == "running"` branch in `crash_diag.py::_evaluate_applicability` (`PR-001`), four edge-case defects in `E-01`/`E-03`/`E-04` (`PR-002`), and verification gaps in `E-05`/`V-01`..`V-05` (`PR-003`). All fixed in place. Confirmed `docs/manifest.md` ("Legacy and estimated timing") is synced by `E-03`, `docs/architecture.md` ("Duration Format") remains accurate, and `schemas/manifest.schema.json` already permits `null` for `ended_at_utc`, `elapsed_seconds`, `duration_clock`, and `elapsed_basis`.

### Step R5

- Checked: all eight reviewer personas (`QA/QC`, `Testing and regression`, `UI/UX`, `Architect`, `Software engineer`, `Power user`, `Novice`, `Stakeholder`) per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`.
- Findings surfaced across personas: Software Engineer and QA/QC caught the live-exec startup-manifest gap in `crash_diag.py::_evaluate_applicability` (`PR-001`), the `status.py:1479` unknown-start `ended_at_utc` bug, the `bool` `wrapper_pid` PID-1 hazard, and the lone `"\r"` chunk handling in `_PipeTeeThread` (`PR-002`); Testing and Regression caught subprocess test flakiness/cleanup on slow macOS CI, missing `mypy --python-version 3.10`, missing `docs/manifest.md` dash check, and test-name pinning in `V-01`..`V-04` (`PR-002`, `PR-003`).

### Step R6

- Checked: decomposition and splitting against `IPD-Z603` (5 E-items, 12 `Scope-Paths`, 3 task groups, `- Size assessment: exception`).
- Assessed: `88pod-xeb14` is already Order 05 of Set `a1130-bugs` (orchestrator `37vip-xuh26`). `BUG-18` is a single liveness invariant that must land atomically across `status.py`, `crash_diag.py`, and `reconcile/` so consumers do not disagree about live `exec` runs; `E-02`, `E-03`, and `E-04` are small, cohesive fixes in the same lock/closeout/exec-runner subsystem, followed by `E-05` validation. `- Size assessment: exception` with `- Cohesion rationale:` is justified; no split is recommended.

### Step R7

- Checked: Set `a1130-bugs` orchestrator `.aw/records/plans/pending/20261130-a1130-bugs-00-37vip-xuh26-fix-verified-correctness-bugs-found-by-the-2026-11-30-bugs-a.ipd.md` (child table row 05, completion criteria row 5, cross-IPD shared-file partitions for `src/pubrun/report/crash_diag.py` and `docs/manifest.md` with `86nih-woc60`/`69wuq-teb39`/`61gob-gez53`, and Order 08 `43qis-fus22` dependency `executed:88pod-xeb14`) and carrier plan `56wiw-saj81` (Set `38haw-sed13`, E-03 for `BUG-22`).
- Verified: `88pod-xeb14` edits only `_evaluate_applicability` in `crash_diag.py` (disjoint from `86nih-woc60`'s `_eval_signal_abort`/`_eval_timeout`) and only the "Legacy and estimated timing" paragraph in `docs/manifest.md`; `56wiw-saj81` E-03 cleanly carries `BUG-22`. Zero cross-plan conflicts.

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (`BUG-22` carries `- Carrier: 56wiw-saj81` and `- Carrier-Evidence:`; the remaining three entries carry explicit `- Carrier-Declined:` declarations), and findings `PR-001`..`PR-004` (all Low Remediation Risk and fixed in place). Zero blocking open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | UNDER-SCOPE | `r4-engineering.md` A Correctness & D Anti-regression / `r5-personas.md` | `.aw/records/plans/pending/20261130-a1130-bugs-05-88pod-xeb14-fix-exec-liveness-stale-remote-lock-close-out-elapsed-and-ex.ipd.md:58` (`E-01` Change 3) vs `src/pubrun/report/crash_diag.py:627-649` and `src/pubrun/exec_wrapper/runner.py:1087-1088` | `pubrun exec` writes both `.pubrun.lock` and a startup `manifest.json` (`status.outcome == "running"`), so callers passing `(startup_manifest, lock_data=exec_lock)` to `is_crash_diagnostic_applicable` or `diagnose_run` enter the `outcome == "running"` branch of `_evaluate_applicability` rather than the `manifest is None` branch. `E-01` Change 3 only updated the `manifest is None` branch, leaving the `outcome == "running"` branch checking only `manifest.process.pid` and `invocation.script.basename` (empty for exec runs) without checking `wrapper_pid` from `lock_data`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Extended `E-01` Change 3 to also update the `outcome == "running"` branch of `src/pubrun/report/crash_diag.py::_evaluate_applicability` (falling back from `invocation.script.basename` to `invocation.executable.basename` and `lock_data.get("script")`, and checking `wrapper_pid` when `lock_data` is an exec lock), and added a startup-manifest regression test in `tests/test_crash_diag.py` (`E-01`/`V-01`) (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | `r4-engineering.md` A Correctness / `r3-security.md` / `r5-personas.md` | `.aw/records/plans/pending/20261130-a1130-bugs-05-88pod-xeb14-fix-exec-liveness-stale-remote-lock-close-out-elapsed-and-ex.ipd.md:56,59,61,83,93` (`E-01`, `E-03`, `E-04`) vs `src/pubrun/status.py:1469-1504`, `src/pubrun/reconcile/local.py:401-443`, `src/pubrun/exec_wrapper/runner.py:129-152` | Four edge-case gaps: (1) `E-01` did not explicitly reject `bool` for `wrapper_pid` (`True == 1` probes PID 1) in `_lock_owner_alive` or guard `wrapper_pid != pid` in `reconcile/local.py`; (2) `E-03` stated the unknown-start branch of `close_out_crashed_run` already writes `ended_at_utc = null`, whereas `status.py:1479` sets `timing["ended_at_utc"] = ended_at` unconditionally before the branch (and `fallback_start` depended on `ended_at`), and `E-03` did not specify `os.lstat` + `stat.S_ISREG` + `math.isfinite` for symlink-safe mtime probing; (3) `E-04` did not specify returning early when stripping a lone `"\r"` chunk empties `text` or clearing `_pending_cr` on EOF; and (4) `E-01`'s subprocess test used `sleep 3` with a fixed 0.5 s delay and no `try/finally` process cleanup, risking macOS CI flakes and leaked processes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required `_as_int` / `_valid_pid` non-`bool` positive `wrapper_pid != pid` checks (with a `bool` guard test); moved `timing["ended_at_utc"]` inside the branches in `E-03` with numeric `fallback_start` preserved and `os.lstat` + `stat.S_ISREG` + `math.isfinite`; specified lone `"\r"` early return, EOF reset, and test in `E-04`; and hardened the subprocess test with `sleep 5`, `<ready>` polling, and `try/finally` cleanup in `E-01` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing / `AGENTS.md` | `.aw/records/plans/pending/20261130-a1130-bugs-05-88pod-xeb14-fix-exec-liveness-stale-remote-lock-close-out-elapsed-and-ex.ipd.md:102-106,156,171-194` (`E-05`, `## Required tests / validation`, `V-01`..`V-05`) vs `.github/workflows/ci.yml:258-264`, `AGENTS.md#Agent execution contract`, `AGENTS.md#Matrix-validation discipline` | `E-05`/`V-05` omitted `mypy --python-version 3.10`, an automated zero-em/en-dash check on added lines of `docs/manifest.md`, `<N>` re-derivation on `mypy` output, and the post-push 3-OS CI-matrix note; `V-01`..`V-04` treated existing test function names as binding bars instead of pinned behaviors re-derived at execution time. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `mypy --python-version 3.10`, a portable Python em/en-dash check on added lines of `docs/manifest.md`, `<N>` re-derivation, and the post-push 3-OS CI-matrix note to `E-05`, `## Required tests / validation`, `V-03`, and `V-05`; rewrote `V-01`..`V-04` around pinned behaviors with non-binding test-name pointers (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-a1130-bugs-05-88pod-xeb14-fix-exec-liveness-stale-remote-lock-close-out-elapsed-and-ex.ipd.md:18,27-32,57,110,114,121,161,206` | Line 18 carried legacy `.agents/workflows/` fallback boilerplate; `TUI`, `CRLF`, `TOCTOU`, `POSIX`, `CI`, `QA`, and `CLI` were unexpanded at first prose use; line 114 recommended dotted `module.function` instead of `path::Symbol`; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 18, expanded acronyms on first prose use, standardized code citations to `path::Symbol`, and added explicit prohibition of hand-rolled `git mv` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (unknown-start `ended_at_utc` claim, `manifest is None`-only `crash_diag.py` update, legacy `.agents/workflows/` boilerplate, missing `mypy --python-version 3.10` and dash check) and zero new questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
