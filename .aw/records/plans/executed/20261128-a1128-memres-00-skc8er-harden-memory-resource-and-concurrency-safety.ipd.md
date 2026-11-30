# IPD: Harden memory, resource, and concurrency safety

- Date: 2026-11-28
- Kind: orchestrator
- Concern: memory-resources
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/exec_wrapper/runner.py, src/pubrun/exec_wrapper/signals.py, src/pubrun/tracker.py, src/pubrun/writer.py, src/pubrun/capture/console.py, src/pubrun/capture/subprocesses.py, src/pubrun/capture/hardware.py, src/pubrun/capture/signals.py, src/pubrun/bundle/export.py, src/pubrun/core.py, src/pubrun/report/diagnostics.py, src/pubrun/capture/dir_fingerprint.py, src/pubrun/tui/widgets/actions.py, tests/test_exec_runner.py, tests/test_runtime_safety.py, tests/test_writer.py, tests/test_capture_engine_bugs.py, tests/test_hardware.py, tests/test_signals.py, tests/test_bundle_export.py, tests/test_dir_fingerprint.py, tests/test_explicit_api.py, tests/test_reports.py, tests/test_tui_widgets.py
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: orchestrator
- Coverage: pass
- Coverage-Fingerprint: f16e195b036561b998e48a985d69d2819ab4712b8b3bdaecc438ef5d65cb2ce3
- Coverage-Checked: 2026-11-30 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: bug
- Priority: high
- Set: a1128-memres
- Order: 0
- Highest E allocated: 03
- Author: Antigravity
- Id: skc8er

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): RETIRED as the orchestrator rollup step of a runner Set completion, not executed by an agent: every child of Set a1128-memres reached executed, so the runner (run run-20261130T045423Z-3023925) retired this Order-0 plan as bookkeeping. Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate. Justifying children: 561xy8, 7et7z8, 15v5mh.
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-30 coverage pass (aw oc run): fingerprint f16e195b0365, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-003, PR-004, PR-005
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-29 coverage pass (aw oc run): fingerprint 06cc92df87c2, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-28 /assess memory-resources (Antigravity): assessed; proposed 10 changes across 3 child IPDs (561xy8, 7et7z8, 15v5mh)

## Goal

Close all 10 low-risk memory, resource-lifetime, signal-safety, fork-safety, and concurrency defects found by the `memory-resources` assessment of `pubrun` at HEAD `43ca5b7` across three disjoint, parallelizable child Implementation Plan Documents (IPDs) (`561xy8`, `7et7z8`, and `15v5mh`).

```mermaid
flowchart LR
    Orch["Orchestrator skc8er<br/>Set a1128-memres"]
    C1["Order 01 (561xy8)<br/>Exec lifecycle, fork locks,<br/>BaseException cleanup"]
    C2["Order 02 (7et7z8)<br/>SubprocessSpy races,<br/>Win32 ctypes lock, signal leaks"]
    C3["Order 03 (15v5mh)<br/>Bundle & event bounds,<br/>dir walk, atomic TUI zip"]
    Orch --> C1
    Orch --> C2
    Orch --> C3
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: this orchestrator delegates all implementation and test execution to its three right-sized child plans (`561xy8`, `7et7z8`, and `15v5mh`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child plans executed

- [ ] E-01 CONFIRM 561xy8 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `561xy8` (`20261128-a1128-memres-01-561xy8-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md`) reaches `Status: executed` in `.aw/records/plans/executed/` with all `E-*` performed and all `V-*` passed.
  - Execution state: pending

- [ ] E-02 CONFIRM 7et7z8 REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `7et7z8` (`20261128-a1128-memres-02-7et7z8-fix-subprocessspy-races-win32-ctypes-locking-and-signal-leak.ipd.md`) reaches `Status: executed` in `.aw/records/plans/executed/` with all `E-*` performed and all `V-*` passed.
  - Execution state: pending

- [ ] E-03 CONFIRM 15v5mh REACHED executed
  - Depends on: none
  - Expected outcome: Child plan `15v5mh` (`20261128-a1128-memres-03-15v5mh-bound-bundle-export-event-lines-dir-walk-and-tui-archives.ipd.md`) reaches `Status: executed` in `.aw/records/plans/executed/` with all `E-*` performed and all `V-*` passed.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

All three child plans modify disjoint source and test files, so they have no cross-child ordering dependencies and may execute in any order or in parallel. Each child plan carries its own cross-Set coordination rule for shared modules touched by sibling Sets (`t2hiym` on `writer.py`/`tracker.py`, `8g5pa9` on `signals.py`, and `wr3nlm`/`d30p1u`/`jgjmr4`/`nigkvw`/`scycky`/`piuxhc`/`yr2aww`/`9y3v5i` on `15v5mh` targets).

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `561xy8` | `20261128-a1128-memres-01-561xy8-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md` | Fixes `MEM-01`, `MEM-02`, `MEM-03`, and `MEM-05`: `pubrun exec` file-descriptor (FD)/child/tee lifecycle, signal-handler `proc.poll()` removal and `_pending_signals` cap, Portable Operating System Interface (POSIX) `_after_fork_in_child()` lock/semaphore resets, and `BaseException` cleanup/rollback. | none |
| 02 | `7et7z8` | `20261128-a1128-memres-02-7et7z8-fix-subprocessspy-races-win32-ctypes-locking-and-signal-leak.ipd.md` | Fixes `MEM-04`, `MEM-06`, and `MEM-07`: `SubprocessSpy` Time-of-Check to Time-of-Use (TOCTOU) cap bypass and `_drain()`/`uninstall()` races, Win32 `ctypes` singleton locking in `hardware.py`, and `SignalExitCapture` cycle-free weakref shims and `_config` release. | none |
| 03 | `15v5mh` | `20261128-a1128-memres-03-15v5mh-bound-bundle-export-event-lines-dir-walk-and-tui-archives.ipd.md` | Fixes `MEM-08`, `MEM-09`, and `MEM-10`: `export_bundle()` memory and `events.jsonl` bounds, `core.report()` summary bounds and `diagnostics.py` line caps across all three readers, bounded `os.scandir` top-k selection in `dir_fingerprint.py`, and atomic zip writing in Terminal User Interface (TUI) `ActionsPanel`. | none |

## Completion criteria (the whole Set is done only when)

- `pubrun exec` closes all log and event handles on early failure, terminates and reaps child processes on unexpected exceptions, synchronizes `_PipeTeeThread` log detachment before close, removes `proc.poll()` from `src/pubrun/exec_wrapper/signals.py::ExecSignalForwarder._forward_signal_to_child` (while capping `_pending_signals` and clearing state in `restore()`), completes POSIX `_after_fork_in_child()` lock/semaphore resets, and cleans up temp files, `atexit` handlers, and hooks on `BaseException`. Owner: `561xy8`.
- `SubprocessSpy` normalizes invalid `max_records`, enforces `max_records` without TOCTOU overshoot, synchronizes `_drain()` with `uninstall()`, bounds pending exit/running deques, and clears `_config` on uninstall and rollback; `src/pubrun/capture/hardware.py` guards Win32 `ctypes` singletons with a non-nested module lock; and `SignalExitCapture` uses cycle-free weakref-backed shims with in-place top-of-stack reuse and clears `_config` on uninstall. Owner: `7et7z8`.
- `export_bundle()` bounds `events.jsonl`, Pass 1 raw reads, and Pass 3/4 cumulative uncompressed payload size and releases raw buffers after redaction; `src/pubrun/core.py::report()` caps large dict summaries (`> 8 KiB`, keys `<= 120` chars) in `events.jsonl`; `src/pubrun/report/diagnostics.py` bounds `events.jsonl` line reads across `read_resource_series()`, `print_report()`, and `_scan_events_summary()`; `_walk_directory_bounded()` bounds `os.scandir` memory with 1-based periodic deadline checks; and `ActionsPanel.archive_selected_run()` writes zip archives atomically. Owner: `15v5mh`.

## Cross-IPD validation

- Full test suite passes after `exec_wrapper`, fork-safety, writer, and console changes without regressions in runtime safety, reconciliation import isolation, or lifecycle suites. Owner: `561xy8`.
- Full test suite passes after `SubprocessSpy`, `hardware.py`, and `SignalExitCapture` changes without regressions in signal, subprocess, or hardware suites. Owner: `7et7z8`.
- Full test suite passes after bundle export, core report, diagnostics, directory fingerprint, and TUI archive changes without regressions in bundle, TUI, or report suites. Owner: `15v5mh`.

## Deferred / out of scope (with reason)

- `MEM-11` (`src/pubrun/capture/file_io.py::hash_file_checked`, `src/pubrun/capture/file_io.py::sample_hash_file_checked`): TOCTOU window between `os.stat()` regular-file check and `builtins.open()` where a concurrent actor replacing a regular file with a POSIX first-in, first-out (FIFO) named pipe could block hashing. Deferred because Remediation Risk is Medium-High on Complexity and Functionality: switching from `builtins.open()` to `os.open(O_RDONLY | O_NONBLOCK)` plus `fstat` and `fcntl(F_SETFL)` breaks callers and tests that patch `builtins.open`, adds POSIX-only `fcntl` branching, and introduces cross-platform edge cases for an adversarial local-race scenario (originally logged in local-only assessment run `20261128-230700`).
  - Carrier-Declined: deferred due to Medium-High Complexity and Functionality Remediation Risk (breaking `builtins.open` patching and adding POSIX-only `fcntl` branching for an adversarial local-race scenario); self-contained rationale recorded above.

## Scope check

- Over-scope: none. Every finding belongs to `memory-resources` in current `pubrun` source and test files at HEAD `43ca5b7`.
- Under-scope: none. All 10 proposed findings (`MEM-01` through `MEM-10`) are assigned to child plans `561xy8`, `7et7z8`, and `15v5mh`, and `MEM-11` is explicitly deferred with its Remediation-Risk axis and rationale.

## Required tests / validation

This orchestrator executes no code or tests directly. Each child plan runs its targeted behavioral regression tests plus the full repository suite (`python -m pytest tests/ -q`):
- `561xy8` runs `python -m pytest tests/test_exec_runner.py tests/test_runtime_safety.py tests/test_writer.py tests/test_reconcile_cli.py -q --no-cov` and `python -m pytest tests/ -q`.
- `7et7z8` runs `python -m pytest tests/test_capture_engine_bugs.py tests/test_capture.py tests/test_runtime_safety.py tests/test_hardware.py tests/test_signals.py -q --no-cov` and `python -m pytest tests/ -q`.
- `15v5mh` runs `pytest tests/test_bundle_export.py tests/test_explicit_api.py tests/test_reports.py tests/test_structured_read_builders.py tests/test_dir_fingerprint.py tests/test_tui_widgets.py -q` and `pytest tests/ -q`.

## Open questions

None. All 10 proposed changes are localized bug fixes and resource-bound hardenings that preserve public API contracts; `MEM-11` is explicitly deferred.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'.

- [ ] V-01 validates E-01
  - Required evidence: Confirmed path `.aw/records/plans/executed/20261128-a1128-memres-01-561xy8-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md` with `- Status: executed` and passing `aw ipd lint --phase post-transition` output.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Confirmed path `.aw/records/plans/executed/20261128-a1128-memres-02-7et7z8-fix-subprocessspy-races-win32-ctypes-locking-and-signal-leak.ipd.md` with `- Status: executed` and passing `aw ipd lint --phase post-transition` output.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Confirmed path `.aw/records/plans/executed/20261128-a1128-memres-03-15v5mh-bound-bundle-export-event-lines-dir-walk-and-tui-archives.ipd.md` with `- Status: executed` and passing `aw ipd lint --phase post-transition` output.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Human approval (`- Status: approved`) and resolution of all blocking open questions are required before executing any child plan (`561xy8`, `7et7z8`, `15v5mh`). Scope fence: child edits are declared by each child's `- Scope-Paths:`; any out-of-scope edit or unmodified declared path must be justified at finalize time (`--scope-reason` / `--scope-ack`). Executors MUST paste actual runner outputs for every `V-*` item, commit only changed paths through `aw commit <plan> -- <paths>`, and never push without explicit human instruction. Lifecycle transition: once all three children reach `executed` on disk, finalize this orchestrator via `aw ipd finalize` (owned by the runner when run by a runner, or by the executor when run standalone; never hand-roll `git mv` to `executed/`).
