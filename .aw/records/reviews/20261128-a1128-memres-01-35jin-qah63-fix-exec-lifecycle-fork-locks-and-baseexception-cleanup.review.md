---
subject: 35jin-qah63
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/35jin-qah63.jsonl; use aw show 35jin-qah63; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 35jin-qah63

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261128-a1128-memres-01-35jin-qah63-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` (including requirement 12 diagrams) and Check P structural preservation constraints.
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
| PR-001 | MEDIUM | UNDER-SCOPE | R2 / Plan Executability (G) | `.aw/records/plans/pending/20261128-a1128-memres-01-35jin-qah63-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md:169` (`## Approval and execution gate`) | Execution gate instructed a hand-rolled move to `.aw/records/plans/executed/` instead of conditional runner/executor `aw ipd finalize` ownership, and omitted the hard-MUST honesty rule (paste actual runner output), never-push rule, resolved blocking open questions precondition, and `--scope-reason`/`--scope-ack` fence wording. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with the full conforming execution contract (recommendation strength: `very strong`). |
| PR-002 | LOW | IN-SCOPE | R4 / Testing Consistency (E) | `.aw/records/plans/pending/20261128-a1128-memres-01-35jin-qah63-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md:71` (`E-05`) | `E-05` item (d) listed `_CACHED_INDEX._files_lock`, `_live_probe_sem`, `resource_watcher._lock`, and `_file_io_budget._lock` but omitted `pubrun.reconcile.base` registry locks (`_DEFAULT_REGISTRY_LOCK`, `_DEFAULT_REGISTRY._lock`), which are required by `E-03` and `V-03`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `pubrun.reconcile.base` registry locks (`_DEFAULT_REGISTRY_LOCK`, `_DEFAULT_REGISTRY._lock`) to `E-05` (d) so `E-03`, `E-05`, and `V-03` align (recommendation strength: `very strong`). |
| PR-003 | HIGH | IN-SCOPE | R2 / Structural Lint (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-memres-01-35jin-qah63-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md:112-114` (`## Deferred / out of scope (with reason)`) | `aw ipd lint --phase review-finalize` failed with `check.ipd-uncarried-obligation` because the three deferred rows named child plans/orchestrator in prose without structured `- Carrier: <id6>` sub-bullets. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: 77cuv-sah50`, `- Carrier: 94wej-gim89`, and `- Carrier: 72miz-xif46` sub-bullets; `aw ipd lint --phase review-finalize --agent` now exits 0 (`clean`) (recommendation strength: `very strong`). |


## Round 2

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` & Mermaid diagram | Unexpanded `FD`, `POSIX`, `rusage`, `CLI` acronyms; linear flowchart omitting spawn/pre-wait failure and post-wait finalization branches | Expanded acronyms on first use and redrew Mermaid flowchart with explicit spawn-failure, pre-wait-exception, and post-wait-finalization branches matching `E-01` | PR-006, PR-009 |
| `## Detailed Implementation Checklist (TODO)` & `## Proposed changes` | Direct `proc.returncode` access (breaks `_AliveProc`), `.set()` on inherited `threading.Event`, unguarded `flush()` and post-wait finalization in `run_exec`, unguarded `register_root()`/`atexit` in `Run.__init__`, missing `69qas-zes57` overlap note | Fixed `getattr(proc, "returncode", None)`, replaced `threading.Event` before `.set()`, guarded `_PipeTeeThread` flush and `run_exec` post-wait finalization, extended `Run.__init__` rollback through `_active_run = self` with `unregister_atexit()`, and added `69qas-zes57` cross-Set overlap rule | PR-004, PR-005, PR-006, PR-007, PR-008 |
| `## Deferred / out of scope (with reason)` & `## Validation and cross-check` | Broken `MEM-11` path to nonexistent `.aw/workflow-artifacts/.../decisions.md`; `V-01`..`V-04` lacked explicit `code path:` symbol citations | Pointed `MEM-11` to orchestrator `72miz-xif46` `## Deferred / out of scope (with reason)` and added explicit `path::Symbol` code-path citations and `tests/test_reconcile_cli.py` isolation check | PR-008, PR-009 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. No: internal resource cleanup, signal handling, fork safety, and `BaseException` rollback; no spec, CLI flag, config key, or manifest schema changes.
2. No: does not touch private-data guards, commit helpers, worktree isolation, merges to main, or the sandbox.
3. Yes: cross-cutting across 5 core runtime/exec modules (`runner.py`, `signals.py`, `tracker.py`, `writer.py`, `console.py`) and 3 test modules, part of 3-child Set `a1128-memres` with cross-Set overlap with `69qas-zes57` (`a1128-bugs`).
4. Yes: `- Scope-Paths:` explicitly lists all 8 files.
5. Yes: defects in `run_exec` teardown, signal forwarding, `_after_fork_in_child()`, or `BaseException` rollback can deadlock forked children, orphan child/grandchild processes, lose `rusage`, or break existing duck-typed signal tests.

Tier: `complex`.

### Step R1

- Checked: `src/pubrun/exec_wrapper/runner.py` (`_PipeTeeThread`, `_passthrough_exec`, `run_exec`), `src/pubrun/exec_wrapper/signals.py` (`ExecSignalForwarder._forward_signal_to_child`, `_on_signal`, `restore`, `wait_child`), `src/pubrun/tracker.py` (`_after_fork_in_child`, `Run.__init__`, `_rollback_owned_hooks`), `src/pubrun/writer.py` (`_atomic_json_write`), `src/pubrun/capture/console.py` (`ConsoleInterceptor._cleanup_resources`, `start`), `src/pubrun/capture/packages.py` (`_CACHED_INDEX`, `_CACHED_FINGERPRINT`, `_CACHED_PROVIDER`, `_CACHE_LOCK`, `_files_lock`), `src/pubrun/capture/filesystem.py` (`_live_probe_sem`, `_MAX_LIVE_PROBES`), `src/pubrun/capture/resources.py` (`_stop_event`, `_lock`), `src/pubrun/capture/file_io.py` (`FileIoBudgetTracker._lock`), `src/pubrun/reconcile/base.py` (`_DEFAULT_REGISTRY_LOCK`, `_DEFAULT_REGISTRY`), `tests/test_exec_runner.py` (`_AliveProc`), `tests/test_runtime_safety.py`, `tests/test_reconcile_cli.py`, and `.aw/workflow-artifacts/assess-memory-resources/20261128-230700/decisions.md` (missing on disk). Found breaking `_AliveProc` regression (`PR-004`), fork deadlock on inherited `threading.Event` (`PR-005`), unguarded `flush()` and post-wait cleanup (`PR-006`), incomplete `Run.__init__` rollback (`PR-007`), and broken `MEM-11` path plus `REV-M102` header (`PR-008`).

### Step R2

- Checked: E/V 1:1 bijection (`E-01`..`E-05` to `V-01`..`V-05`), `- Scope-Paths:`, `- Item-Dependencies:`, concrete pasted evidence demands, runtime-demonstration reachability (`code path:` citations added to `V-01`..`V-04`), execution contract in `## Approval and execution gate`, deferred obligation carriers (`77cuv-sah50`, `94wej-gim89`, `72miz-xif46`), and `aw ipd lint --phase review-finalize --agent`.

### Step R3

- Checked: security and privacy lens across `runner.py`, `signals.py`, `tracker.py`, `writer.py`, and `console.py`. Process-group termination (`os.killpg`) is restricted to `forwarder.use_new_session` (non-TTY batch sessions), `BaseException` cleanup prevents orphaned `.tmp` files and leaked FDs, and `_after_fork_in_child()` uses `sys.modules.get` without importing `pubrun.reconcile`.

### Step R4

- Checked: concurrency/locking (`_PipeTeeThread._log_lock`, inherited `threading.Event._cond._lock` fork deadlock hazard, `Run.__init__` `_run_lock` + `unregister_atexit`), anti-regression (`tests/test_exec_runner.py::_AliveProc`, `tests/test_reconcile_cli.py` import isolation), behavioral test requirements, right-sizing (5 focused E-items, 8 Scope-Paths), and `## Spec / documentation sync` (N/A substantiated).

### Step R5

- Checked: all eight reviewer personas per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`. Surfaced duck-typed `Popen` compatibility (`_AliveProc`), fork-time `threading.Event` deadlock risk, batch grandchild process-group reaping, post-wait `KeyboardInterrupt` lock/stream leaks, `atexit` rollback completeness, and cross-Set merge safety with `69qas-zes57`.

### Step R6

- Checked: decomposition boundaries. `35jin-qah63` is Order 01 child of Set `a1128-memres` with 5 E-items and 8 `Scope-Paths`, while `MEM-04`/`06`/`07` (`77cuv-sah50`) and `MEM-08`/`09`/`10` (`94wej-gim89`) are already factored into disjoint siblings. No further plan split is needed.

### Step R7

- Checked: alignment within Set `a1128-memres` (`72miz-xif46`, `77cuv-sah50`, `94wej-gim89`) and cross-Set overlap with pending plan `69qas-zes57` (Set `a1128-bugs`, Order 1). All three children of `a1128-memres` remain strictly disjoint; added cross-Set coordination guidance for `69qas-zes57` (`writer._atomic_json_write` and `tracker.py` finalization fields) and repaired `MEM-11` reference to `72miz-xif46`.

### Step S5

- Checked: open questions (`None`), findings escalation (all 6 Round 2 findings `PR-004`..`PR-009` fixed in place; zero `OPEN` or `DEFERRED` findings), and deferred obligation carriers (`77cuv-sah50`, `94wej-gim89`, `72miz-xif46`).

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | How should `ExecSignalForwarder._forward_signal_to_child` check process exit state without calling `proc.poll()` while keeping existing duck-typed tests green? | Use `getattr(proc, "returncode", None) is not None` and remove the redundant second check on repeated `SIGINT`. | Access `proc.returncode` directly and modify `_AliveProc` in `tests/test_exec_runner.py`. | `tests/test_exec_runner.py:366-374` (`_AliveProc` omits `returncode`); defensive `getattr` preserves backwards compatibility for any duck-typed caller or test double without weakening the `poll()` removal. | yes |
| D-2 | Should `E-04` stay a single E-item covering `writer.py`, `tracker.py`, and `console.py` or be split into three E-items? | Keep `E-04` as one cohesive `MEM-05` item with explicit numbered per-file sub-steps and per-unit `V-04` verification. | Split `E-04` into 3 separate E-items (bringing the plan to 7 E-items and tripping `IPD-Z603`). | Each `BaseException` edit is a small 5-10 line localized block sharing one pattern (`KeyboardInterrupt` rollback) and test surface (`test_writer.py`, `test_runtime_safety.py`); keeping 5 E-items stays within right-sizing guidance. | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-004 | BLOCKER | IN-SCOPE | Anti-Regression & Compatibility (R1 / R4) | `tests/test_exec_runner.py:363-393` (`test_interactive_tty_sigint_and_sigterm_never_call_killpg`, `_AliveProc` lines 366-374); `src/pubrun/exec_wrapper/signals.py:129-176, 214-222` (`ExecSignalForwarder`) | `E-02` instructed replacing `proc.poll()` with direct `proc.returncode` access, which raises `AttributeError` against existing duck-typed `_AliveProc` in `tests/test_exec_runner.py` (which omits `returncode`). Also `restore()` did not specify handler-restore-first ordering or clearing `_pending_signals` when `spawn()` fails before `attach_process()`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-02`, `Proposed changes #2`, and `V-02` to use `getattr(proc, "returncode", None) is not None`, remove the redundant second check on repeated `SIGINT`, and clear `self._proc = None` and `self._pending_signals.clear()` after restoring handlers in `restore()` (recommendation strength: `very strong`). |
| PR-005 | HIGH | IN-SCOPE | Concurrency & Fork-Safety (R4) | `src/pubrun/capture/resources.py:591-592` (`ResourceWatcher.__init__`); `src/pubrun/tracker.py:164-344, 1285` (`_after_fork_in_child`, `_hardware_future_done`); `src/pubrun/capture/packages.py:152-157, 742-771`; `tests/test_reconcile_cli.py:594` | Calling `watcher._stop_event.set()` on an inherited `threading.Event` in `_after_fork_in_child()` can deadlock on its internal `_cond._lock` if held at fork time; clearing `_CACHED_INDEX` left `_CACHED_FINGERPRINT`/`_CACHED_PROVIDER` and any retained `old_index._files_lock` stale/locked; `run._hardware_future_done` (a `threading.Event`) was omitted; and `E-03` did not explicitly require `sys.modules.get("pubrun.reconcile.base")` to prevent importing `pubrun.reconcile`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-03`, `Proposed changes #3`, and `V-03` to replace `watcher._stop_event` and `_hardware_future_done` with fresh `threading.Event()` instances BEFORE calling `.set()`, reset `old_index._files_lock` and clear `_CACHED_FINGERPRINT`/`_CACHED_PROVIDER`, and strictly use `sys.modules.get(...)` with an import-isolation check (recommendation strength: `very strong`). |
| PR-006 | HIGH | UNDER-SCOPE | Resource Lifetime & Concurrency (R4) | `src/pubrun/exec_wrapper/runner.py:100-196` (`_PipeTeeThread._emit_log_line`, `run` lines 186-190), `932-1129` (`run_exec` `finally:` and post-wait finalization) | `_PipeTeeThread.run()` calls `self._log_file.flush()` outside `_emit_log_line()`, so locking only writes still races `close()` after a join timeout; `run_exec` post-wait finalization (lines 1071-1129) sat outside `try...finally`, leaking `event_stream` and `.pubrun.lock` on `KeyboardInterrupt` during `--output` hashing; and unawaited-child cleanup omitted process-group termination (`os.killpg`) for `use_new_session` batch jobs with grandchildren holding pipes open. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01`, `Proposed changes #1`, `V-01`, and the Mermaid flowchart to guard both writes and `flush()` under `_PipeTeeThread._log_lock` (flushing in `detach_log_file()`), use process-group SIGTERM->SIGKILL with fallback to `proc.terminate()`/`proc.kill()` + reap, and wrap post-wait finalization in `try...finally` closing `event_stream` and removing `.pubrun.lock` (recommendation strength: `very strong`). |
| PR-007 | MEDIUM | UNDER-SCOPE | BaseException Rollback Completeness (R4) | `src/pubrun/tracker.py:775-839` (`Run.__init__`, `register_atexit` line 824, `register_root` line 829), `1778-1931` (`_rollback_owned_hooks`) | `E-04` guarded `_bootstrap_engines()` and `write_startup_manifest()` against `BaseException`, leaving `register_atexit()` through `_active_run = self` (including `register_root()`) unguarded, and `_rollback_owned_hooks` does not call `self.writer.unregister_atexit()`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Extended `E-04`, `Proposed changes #4`, and `V-04` so the outer `BaseException` handler in `Run.__init__` covers Phase 3 through `_active_run = self` and calls `self.writer.unregister_atexit()` when `self.writer is not None` before `_rollback_owned_hooks(stage="rollback")` (recommendation strength: `very strong`). |
| PR-008 | MEDIUM | IN-SCOPE | References & Cross-Plan Consistency (R1 / R7) | Plan `35jin-qah63` line 119 (nonexistent `.aw/workflow-artifacts/assess-memory-resources/20261128-230700/decisions.md`); `.aw/records/plans/pending/20261128-a1128-bugs-01-69qas-zes57-fix-core-bootstrap-finalization-config-and-writer-bugs.ipd.md:145-159`; review record line 4 (`- Subject-Type: plan`, `REV-M102`) | `MEM-11` cited a nonexistent artifact path; `35jin-qah63` omitted cross-Set overlap guidance for `69qas-zes57` (which also modifies `writer._atomic_json_write` and `tracker.py`); and the Round 1 review record header used `- Subject-Type: plan` (`REV-M102`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Pointed `MEM-11` to `72miz-xif46` `## Deferred / out of scope (with reason)`, added cross-Set overlap rule for `69qas-zes57`, and fixed review record `- Subject-Type: ipd` (recommendation strength: `very strong`). |
| PR-009 | LOW | IN-SCOPE | Technical Writing, Diagram & Citations (Check P / R2) | Plan `35jin-qah63` lines 29, 31-40, 55, 67, 74, 82, 91, 135, 143-168 | Unexpanded acronyms on first use (`FD`, `POSIX`, `rusage`, `CLI`), linear Mermaid diagram omitting pre-wait failure and post-wait finalization branches (Req 12(b)/(d)), and `V-01`..`V-04` lacking explicit `path::Symbol` code-path citations. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded acronyms on first use, redrew Mermaid flowchart with explicit lifecycle branches, qualified code citations, and added `code path:` citations to `V-01`..`V-04` (recommendation strength: `strong`). |
