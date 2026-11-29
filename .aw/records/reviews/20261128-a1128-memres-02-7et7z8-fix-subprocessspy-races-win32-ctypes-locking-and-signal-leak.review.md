# Review findings: plan 7et7z8

- Subject-Id: 7et7z8
- Subject-Type: plan
- Reviewed-At: 2026-11-29
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261128-a1128-memres-02-7et7z8-fix-subprocessspy-races-win32-ctypes-locking-and-signal-leak.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` (including requirement 12 diagrams) and Check P structural preservation constraints.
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
| PR-001 | MEDIUM | UNDER-SCOPE | R2 / Plan Executability (G) | `.aw/records/plans/pending/20261128-a1128-memres-02-7et7z8-fix-subprocessspy-races-win32-ctypes-locking-and-signal-leak.ipd.md:145` (`## Approval and execution gate`) | Execution gate instructed a hand-rolled move to `.aw/records/plans/executed/` instead of conditional runner/executor `aw ipd finalize` ownership, and omitted the hard-MUST honesty rule (paste actual runner output), never-push rule, resolved blocking open questions precondition, and `--scope-reason`/`--scope-ack` fence wording. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with the full conforming execution contract (recommendation strength: `very strong`). |
| PR-002 | HIGH | IN-SCOPE | R2 / Structural Lint (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-memres-02-7et7z8-fix-subprocessspy-races-win32-ctypes-locking-and-signal-leak.ipd.md:93-95` (`## Deferred / out of scope (with reason)`) | The three deferred rows named sibling plans/orchestrator in prose without structured `- Carrier: <id6>` sub-bullets, failing `check.ipd-uncarried-obligation` at `review-finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: 561xy8`, `- Carrier: 15v5mh`, and `- Carrier: skc8er` sub-bullets; `aw ipd lint --phase review-finalize --agent` exits 0 (`clean`) (recommendation strength: `very strong`). |
