---
subject: 77cuv-sah50
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/77cuv-sah50.jsonl; use aw show 77cuv-sah50; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 77cuv-sah50

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261128-a1128-memres-02-77cuv-sah50-fix-subprocessspy-races-win32-ctypes-locking-and-signal-leak.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` (including requirement 12 diagrams) and Check P structural preservation constraints.
- Verified: active voice, consistent terminology, valid Mermaid `flowchart LR` matching the three concurrency/retention fixes, and no unresolved ambiguities.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| (none) | — | — | No proofreading-only prose rewrites required; substantive fixes recorded in Findings. |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. No: internal concurrency and object-retention hardening; no spec, CLI flag, config key, or manifest schema changes.
2. No: does not touch private-data guards, commit helpers, worktree isolation, merges to main, or the sandbox.
3. Moderate: 4 execution items across 2 task groups touching 3 production modules and 3 test modules.
4. Yes: `- Scope-Paths:` explicitly lists all 6 target files.
5. Yes: a mistake in `SubprocessSpy` locking, Win32 `ctypes` initialization, or `SignalExitCapture` hook delegation could deadlock subprocesses, corrupt signal handling, or lose exit records.

### Step R1

- Checked: `src/pubrun/capture/subprocesses.py` (`SubprocessSpy._patched_popen_init`, `_patched_os_system`, `_drain`, `uninstall`, `_disarm_in_child`, `_pending_exits`, `_pending_running`, `_max_records`, `_config`), `src/pubrun/capture/hardware.py` (`_WIN_MEMORYSTATUSEX`, `_WIN_KERNEL32`, `_WIN_DISPLAY_DEVICEW`, `_WIN_USER32`, `_get_win_memorystatusex_cls`, `_get_win_display_devicew_cls`, `_get_windows_memory_bytes_native`, `_get_windows_gpus_native`), and `src/pubrun/capture/signals.py` (`SignalExitCapture.install`, `uninstall`, `get_records`, `_config`, `_signals_received`).
- Verified: every cited file, symbol, and concurrency/retention defect exists as described in the plan.

### Step R2

- Checked: structural preflight (`aw ipd lint --phase author --agent` exited 0), `E-*`/`V-*` 1:1 bijection, `- Scope-Paths:`, `- Item-Dependencies:`, `## Deferred / out of scope (with reason)` carriers, `## Approval and execution gate` execution contract, and post-revision `aw ipd lint --phase review-finalize --agent` (exited 0 after fixing PR-002).

### Step R3

- Checked: security and privacy lens across `subprocesses.py`, `hardware.py`, and `signals.py`. No hardcoded secrets, no new trust-boundary inputs, and bounded queues + config release reduce memory-exhaustion and retention risk.

### Step R4

- Checked: correctness, concurrency/locking (lock-free signal handler constraint preserved), anti-regression invariants, behavioral test requirements (no code-pinning), right-sizing (each `E-*` item targets one module cleanly), and `## Spec / documentation sync` (N/A substantiated).

### Step S5

- Checked: open questions (`None.`), escalation rules, and carrier rules. Both findings were Low-risk and fixed in place; zero open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | R2 / Plan Executability (G) | `.aw/records/plans/pending/20261128-a1128-memres-02-77cuv-sah50-fix-subprocessspy-races-win32-ctypes-locking-and-signal-leak.ipd.md:145` (`## Approval and execution gate`) | Execution gate instructed a hand-rolled move to `.aw/records/plans/executed/` instead of conditional runner/executor `aw ipd finalize` ownership, and omitted the hard-MUST honesty rule (paste actual runner output), never-push rule, resolved blocking open questions precondition, and `--scope-reason`/`--scope-ack` fence wording. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with the full conforming execution contract (recommendation strength: `very strong`). |
| PR-002 | HIGH | IN-SCOPE | R2 / Structural Lint (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-memres-02-77cuv-sah50-fix-subprocessspy-races-win32-ctypes-locking-and-signal-leak.ipd.md:93-95` (`## Deferred / out of scope (with reason)`) | The three deferred rows named sibling plans/orchestrator in prose without structured `- Carrier: <id6>` sub-bullets, failing `check.ipd-uncarried-obligation` at `review-finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: 35jin-qah63`, `- Carrier: 94wej-gim89`, and `- Carrier: 72miz-xif46` sub-bullets; `aw ipd lint --phase review-finalize --agent` exits 0 (`clean`) (recommendation strength: `very strong`). |


## Round 2

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` & Mermaid diagram | Diagram referenced single process-level trampoline (`O(1) chain depth`) and did not distinguish non-nested locking | Updated Mermaid diagram to reflect weakref-backed shims with in-place top reuse and cycle-free chaining, non-nested `_WIN_HW_LOCK`, and guarded drain/uninstall sync | PR-003, PR-005, PR-007 |
| `## Detailed Implementation Checklist (TODO)` & `## Proposed changes` | Single-trampoline wording risking `RecursionError` over third-party wrapper; unspecified invalid `max_records` handling and uncapped queue `maxlen`; unguarded `acquired` in `_drain()` and post-call mutation in `_patched_os_system`; missing `import threading` and non-nested lock rule in `hardware.py`; missing `23yug-gek29` overlap rule | Replaced with cycle-free weakref-backed shims + in-place top reuse; specified `max_records` fallback to `5000`, capped `maxlen`, `recorded` flag, `acquired and state["active"]`, `install()` rollback `_config = None`, `import threading` + non-nested `_WIN_HW_LOCK`, and `23yug-gek29` cross-Set coordination rule | PR-003, PR-004, PR-005, PR-006 |
| `## Deferred / out of scope`, `## Required tests`, & `## Validation and cross-check` | Broken `MEM-11` path to nonexistent `.aw/workflow-artifacts/.../decisions.md`; omitted `test_capture.py` and `test_runtime_safety.py`; unexpanded `TOCTOU`/`OS`/`API`/`CLI`; missing `code path:` citations in `V-01`..`V-03` | Pointed `MEM-11` to `72miz-xif46`, added `tests/test_capture.py` and `tests/test_runtime_safety.py`, expanded acronyms on first use, and added explicit `path::Symbol` `code path:` citations | PR-006, PR-007 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. No: internal concurrency and object-retention hardening; no spec, CLI flag, config key, or manifest schema changes.
2. No: does not touch private-data guards, commit helpers, worktree isolation, merges to main, or the sandbox.
3. Yes: cross-cutting across 3 core capture engines (`subprocesses.py`, `hardware.py`, `signals.py`) and 3 test modules, part of 3-child Set `a1128-memres` with cross-Set overlap in `signals.py` (`23yug-gek29`).
4. Yes: `- Scope-Paths:` explicitly lists all 6 target files.
5. Yes: defects in `SubprocessSpy` locking, Win32 `ctypes` double-checked locking, or `SignalExitCapture` hook chaining can cause `RecursionError`, self-deadlocks, or corrupted signal/subprocess capture.

Tier: `complex`.

### Step R1

- Checked: `src/pubrun/capture/subprocesses.py` (`SubprocessSpy.install`, `_drain`, `_patched_popen_init`, `_patched_os_system`, `uninstall`, `_disarm_in_child`, `finalize_all`), `src/pubrun/capture/hardware.py` (imports, `_WIN_MEMORYSTATUSEX`, `_WIN_DISPLAY_DEVICEW`, `_WIN_KERNEL32`, `_WIN_USER32`, `_get_win_memorystatusex_cls`, `_get_win_display_devicew_cls`, `_get_windows_memory_bytes_native`, `_get_windows_gpus_native`), `src/pubrun/capture/signals.py` (`SignalExitCapture.install`, `uninstall`, `_make_handler`, `_install_excepthook`, `_install_sys_exit`, `_restore_*`, `_finalize_active_run`), `tests/test_capture.py`, `tests/test_capture_engine_bugs.py`, `tests/test_hardware.py`, `tests/test_signals.py`, `tests/test_runtime_safety.py`, and `.aw/workflow-artifacts/assess-memory-resources/20261128-230700/decisions.md` (missing on disk). Found `RecursionError` hazard in single-trampoline proposal (`PR-003`), `SubprocessSpy` `max_records`/`_drain`/`_patched_os_system`/`install` rollback gaps (`PR-004`), missing `import threading` and lock-nesting requirement in `hardware.py` (`PR-005`), and broken `MEM-11` path + `23yug-gek29` overlap + `REV-M102` header (`PR-006`).

### Step R2

- Checked: E/V 1:1 bijection (`E-01`..`E-04` to `V-01`..`V-04`), `- Scope-Paths:`, `- Item-Dependencies:`, concrete pasted evidence demands, runtime-demonstration reachability (`code path:` citations added to `V-01`..`V-03`), execution contract in `## Approval and execution gate`, deferred obligation carriers (`35jin-qah63`, `94wej-gim89`, `72miz-xif46`), and `aw ipd lint --phase review-finalize --agent`.

### Step R3

- Checked: security and privacy lens across `subprocesses.py`, `hardware.py`, and `signals.py`. Bounded `maxlen` cap (`<= 65536`) prevents memory exhaustion from oversized `max_records`; clearing `_config` and weakref-backed shims prevent long-lived retention of resolved config objects.

### Step R4

- Checked: concurrency/locking (non-nested `_WIN_HW_LOCK`, `acquired and state["active"]` in `_drain()`, lock-free signal handler invariant, cycle-free weakref-backed hook shims), anti-regression (`tests/test_capture.py`, `tests/test_runtime_safety.py`, `tests/test_signals.py`), behavioral test requirements, right-sizing (4 focused single-module E-items, 6 Scope-Paths), and `## Spec / documentation sync` (N/A substantiated).

### Step R5

- Checked: all eight reviewer personas per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`. Surfaced the third-party-wrapper `RecursionError` cycle bug in naive single-trampoline reuse, signal-finalization lock-timeout race in `_drain()`, non-reentrant lock self-deadlock guard in `hardware.py`, runtime error isolation for invalid `max_records`, and cross-Set safety with `23yug-gek29`.

### Step R6

- Checked: decomposition boundaries. `77cuv-sah50` is Order 02 child of Set `a1128-memres` with 4 single-module E-items and 6 `Scope-Paths`; `MEM-01`/`02`/`03`/`05` (`35jin-qah63`) and `MEM-08`/`09`/`10` (`94wej-gim89`) live in disjoint siblings. No further plan split is needed.

### Step R7

- Checked: alignment within Set `a1128-memres` (`72miz-xif46`, `35jin-qah63`, `94wej-gim89`) and cross-Set overlap with pending plan `23yug-gek29` E-01 (Set `a1128-edge`, Order 1). Added cross-Set coordination rule for `23yug-gek29` in `src/pubrun/capture/signals.py` and fixed `MEM-11` reference to `72miz-xif46`.

### Step S5

- Checked: open questions (`None`), findings escalation (all 5 Round 2 findings `PR-003`..`PR-007` fixed in place; zero `OPEN` or `DEFERRED` findings), and deferred obligation carriers (`35jin-qah63`, `94wej-gim89`, `72miz-xif46`).

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | How should `SignalExitCapture` prevent retention leaks and redundant wrapper stacking without risking `RecursionError` when a third-party wrapper wraps a hook? | Weakref-backed shims with a cleared mutable weakref slot on `uninstall()` plus in-place rebind when a `pubrun` shim is at top of stack, and fresh thin weakref shim when a third-party hook sits on top. | Single process-level trampoline per hook (risks `TRAMPOLINE -> TP -> TRAMPOLINE` infinite recursion if re-wrapped, or silent loss of capture if `TP` replaced rather than wrapped). | `src/pubrun/capture/signals.py:344-548` hook chaining and identity-guarded restoration contract (`IPD 20260705 EC-15`). | yes |
| D-2 | How should `SubprocessSpy.install()` handle invalid `max_records` (`bool`, non-`int`, or `< 0`)? | Normalize invalid values to default `5000` without raising into host code, and cap pending deque `maxlen` at `65536`. | Raise `ValueError` from `SubprocessSpy.install()`. | Repository runtime error-isolation invariant (`pubrun` capture configuration issues must never crash the host script). | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-003 | BLOCKER | IN-SCOPE | Concurrency & Recursion Safety (R4) | `src/pubrun/capture/signals.py:344-548` (`_install_signal_handlers`, `_make_handler`, `_install_excepthook`, `_install_sys_exit`, `_restore_*`); plan `77cuv-sah50` lines 35, 56, 92, 137 | `E-03` proposed reusing a single process-level trampoline per hook. When a third-party wrapper `TP` wraps Run 1's trampoline (`TP -> TRAMPOLINE -> orig`) and Run 1 uninstalls, Run 2 re-installing `TRAMPOLINE` with `next = TP` creates an infinite recursion loop (`TRAMPOLINE -> TP -> TRAMPOLINE -> RecursionError`), whereas skipping installation silently breaks capture if `TP` replaced rather than wrapped the hook. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced single-trampoline wording in `E-03`, `Proposed changes #3`, `V-03`, and the Mermaid diagram with cycle-free weakref-backed shims plus in-place top-of-stack reuse (cleared on `uninstall()`) and added an explicit third-party-wrapper non-recursion + GC test in `E-04`/`V-03` (recommendation strength: `very strong`). |
| PR-004 | HIGH | IN-SCOPE | Correctness & Signal-Finalization Race (R4) | `src/pubrun/capture/subprocesses.py:176-225` (`install`), `264-301` (`_drain`), `361-396` (`_patched_popen_init`), `476-523` (`_patched_os_system`), `546-565` (`install` rollback) | `E-01` did not specify invalid `max_records` fallback vs raise or cap huge `maxlen`; omitted `recorded` flag in `_patched_os_system` and unattached skip in `_patched_popen_init` on cap re-check; omitted checking `acquired` from `finalization_lock(cls._lock, 0.25)` in `_drain()` (re-extending on timeout races `uninstall()`); and omitted `cls._config = None` in `install()` failure rollback. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified fallback to `5000`, capped `maxlen = min(max(1024, max_records * 2), 65536)`, `recorded` guard and unattached skip, `if acquired and state["active"]:` in `_drain()`, and `cls._config = None` in both `uninstall()` and `install()` rollback (recommendation strength: `very strong`). |
| PR-005 | MEDIUM | IN-SCOPE | Lock Ordering & Missing Import (R1 / R4) | `src/pubrun/capture/hardware.py:1-12` (no `import threading`), `67-149`, `251-277` | `src/pubrun/capture/hardware.py` does not currently import `threading`, and `E-02` did not require calling `_get_win_memorystatusex_cls()` / `_get_win_display_devicew_cls()` outside the `_WIN_KERNEL32` / `_WIN_USER32` `with _WIN_HW_LOCK:` blocks to prevent non-reentrant self-deadlock. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required `import threading` and non-nested `_WIN_HW_LOCK` critical sections in `E-02`, `Proposed changes #2`, and `V-02` (recommendation strength: `very strong`). |
| PR-006 | MEDIUM | IN-SCOPE | References, Cross-Plan Overlap & Testing (R1 / R4 / R7) | Plan `77cuv-sah50` line 100 (nonexistent `.aw/workflow-artifacts/assess-memory-resources/20261128-230700/decisions.md`); `.aw/records/plans/pending/20261128-a1128-edge-01-23yug-gek29-harden-runtime-lifecycle-signals-events-and-exec-wrapper-edg.ipd.md:80,184`; `tests/test_capture.py`, `tests/test_runtime_safety.py`; review record line 4 (`REV-M102`) | `MEM-11` cited a nonexistent artifact path; `77cuv-sah50` omitted cross-Set overlap guidance for `23yug-gek29` E-01 in `src/pubrun/capture/signals.py`; targeted validation omitted `tests/test_capture.py` and `tests/test_runtime_safety.py`; and Round 1 review record used `- Subject-Type: plan` (`REV-M102`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Pointed `MEM-11` to `72miz-xif46`, added `23yug-gek29` cross-Set coordination rule, added `tests/test_capture.py` and `tests/test_runtime_safety.py` to validation, and fixed `- Subject-Type: ipd` in the review record header (recommendation strength: `very strong`). |
| PR-007 | LOW | IN-SCOPE | Technical Writing & Citations (Check P / R2) | Plan `77cuv-sah50` lines 29, 31-36, 44, 56, 63, 116, 124-144 | Unexpanded acronyms on first use (`TOCTOU`, `OS`, `API`, `CLI`), diagram label citing single trampoline, and `V-01`..`V-03` missing explicit `code path:` `path::Symbol` citations. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded acronyms on first use, synchronized the Mermaid diagram, qualified code citations, and added `code path:` citations to `V-01`..`V-03` (recommendation strength: `strong`). |
