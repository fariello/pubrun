# Review findings: plan 561xy8

- Subject-Id: 561xy8
- Subject-Type: plan
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261128-a1128-memres-01-561xy8-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` (including requirement 12 diagrams) and Check P structural preservation constraints.
- Verified: active voice, consistent terminology, valid Mermaid `flowchart TD` matching the `run_exec()` lifecycle prose, and no unresolved ambiguities.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| (none) | — | — | No proofreading-only prose rewrites required; substantive fixes recorded in Findings. |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. No: internal resource cleanup, signal handling, and fork-safety fixes; no spec, CLI flag, config key, or manifest schema changes.
2. No: does not touch private-data guards, commit helpers, worktree isolation, merges to main, or the sandbox.
3. Moderate: 5 execution items across 3 task groups touching 5 production modules and 3 test modules.
4. Yes: `- Scope-Paths:` explicitly lists all 8 target files.
5. Yes: a mistake in `run_exec` teardown, signal forwarding, `_after_fork_in_child()`, or `BaseException` rollback could orphan child processes, deadlock forked children, or lose startup/run state.

### Step R1

- Checked: `src/pubrun/exec_wrapper/runner.py` (`_PipeTeeThread`, `run_exec`), `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder._forward_signal_to_child`, `_on_signal`, `restore`, `wait_child`, `MAX_SIGNALS_RECORDED`), `src/pubrun/tracker.py` (`_after_fork_in_child`, `Run.__init__`, `_bootstrap_engines`, `_rollback_owned_hooks`), `src/pubrun/writer.py` (`_atomic_json_write`), `src/pubrun/capture/console.py` (`ConsoleInterceptor.start`), `src/pubrun/capture/packages.py` (`_CACHED_INDEX`, `_CACHE_LOCK`, `_files_lock`), `src/pubrun/capture/filesystem.py` (`_live_probe_sem`, `_MAX_LIVE_PROBES`), `src/pubrun/capture/resources.py` (`_stop_event`, `_lock`), `src/pubrun/capture/file_io.py` (`_lock`), and `src/pubrun/reconcile/base.py` (`_DEFAULT_REGISTRY_LOCK`, `_DEFAULT_REGISTRY`, `_lock`).
- Verified: every cited file, symbol, and defect exists as described in the plan.

### Step R2

- Checked: structural preflight (`aw ipd lint --phase author --agent` exited 0), `E-*`/`V-*` 1:1 bijection, `- Scope-Paths:`, `- Item-Dependencies:`, `## Deferred / out of scope (with reason)` carriers, `## Approval and execution gate` execution contract, and post-revision `aw ipd lint --phase review-finalize --agent` (exited 0 after fixing PR-003).

### Step R3

- Checked: security and privacy lens across `runner.py`, `signals.py`, `tracker.py`, `writer.py`, and `console.py`. No hardcoded secrets, no new trust-boundary inputs, and `BaseException` cleanup prevents orphaned temp files and leaked file descriptors.

### Step R4

- Checked: correctness, concurrency/locking, anti-regression invariants, behavioral test requirements (no code-pinning), right-sizing (each `E-*` item is cohesive and focused), and `## Spec / documentation sync` (N/A substantiated).

### Step S5

- Checked: open questions (`None.`), escalation rules, and carrier rules. All three findings were Low-risk and fixed in place; zero open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | R2 / Plan Executability (G) | `.aw/records/plans/pending/20261128-a1128-memres-01-561xy8-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md:169` (`## Approval and execution gate`) | Execution gate instructed a hand-rolled move to `.aw/records/plans/executed/` instead of conditional runner/executor `aw ipd finalize` ownership, and omitted the hard-MUST honesty rule (paste actual runner output), never-push rule, resolved blocking open questions precondition, and `--scope-reason`/`--scope-ack` fence wording. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with the full conforming execution contract (recommendation strength: `very strong`). |
| PR-002 | LOW | IN-SCOPE | R4 / Testing Consistency (E) | `.aw/records/plans/pending/20261128-a1128-memres-01-561xy8-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md:71` (`E-05`) | `E-05` item (d) listed `_CACHED_INDEX._files_lock`, `_live_probe_sem`, `resource_watcher._lock`, and `_file_io_budget._lock` but omitted `pubrun.reconcile.base` registry locks (`_DEFAULT_REGISTRY_LOCK`, `_DEFAULT_REGISTRY._lock`), which are required by `E-03` and `V-03`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `pubrun.reconcile.base` registry locks (`_DEFAULT_REGISTRY_LOCK`, `_DEFAULT_REGISTRY._lock`) to `E-05` (d) so `E-03`, `E-05`, and `V-03` align (recommendation strength: `very strong`). |
| PR-003 | HIGH | IN-SCOPE | R2 / Structural Lint (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-memres-01-561xy8-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md:112-114` (`## Deferred / out of scope (with reason)`) | `aw ipd lint --phase review-finalize` failed with `check.ipd-uncarried-obligation` because the three deferred rows named child plans/orchestrator in prose without structured `- Carrier: <id6>` sub-bullets. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: 7et7z8`, `- Carrier: 15v5mh`, and `- Carrier: skc8er` sub-bullets; `aw ipd lint --phase review-finalize --agent` now exits 0 (`clean`) (recommendation strength: `very strong`). |
