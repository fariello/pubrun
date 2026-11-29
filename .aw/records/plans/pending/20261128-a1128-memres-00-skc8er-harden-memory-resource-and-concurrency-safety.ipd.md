# IPD: Harden memory, resource, and concurrency safety

- Date: 2026-11-28
- Kind: orchestrator
- Concern: memory-resources
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/exec_wrapper/runner.py, src/pubrun/exec_wrapper/signals.py, src/pubrun/tracker.py, src/pubrun/writer.py, src/pubrun/capture/console.py, src/pubrun/capture/subprocesses.py, src/pubrun/capture/hardware.py, src/pubrun/capture/signals.py, src/pubrun/bundle/export.py, src/pubrun/core.py, src/pubrun/report/diagnostics.py, src/pubrun/capture/dir_fingerprint.py, src/pubrun/tui/widgets/actions.py, tests/test_exec_runner.py, tests/test_runtime_safety.py, tests/test_writer.py, tests/test_capture_engine_bugs.py, tests/test_hardware.py, tests/test_signals.py, tests/test_bundle_export.py, tests/test_dir_fingerprint.py, tests/test_tui_widgets.py
- Item-Dependencies: none
- Status: to-review
- Coverage: pass
- Coverage-Fingerprint: 06cc92df87c264445a2c623e7d6639a5023fe0026cf2b09ea701cca6ff867c10
- Coverage-Checked: 2026-11-29 by uri/its_direct/pt3-claude-opus-5.5-1m-us
- Work-Kind: bug
- Priority: high
- Set: a1128-memres
- Order: 0
- Highest E allocated: 03
- Author: Antigravity
- Id: skc8er

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002
- 2026-11-29 coverage pass (aw oc run): fingerprint 06cc92df87c2, model uri/its_direct/pt3-claude-opus-5.5-1m-us
- 2026-11-28 /assess memory-resources (Antigravity): assessed; proposed 10 changes across 3 child IPDs (561xy8, 7et7z8, 15v5mh)

## Goal

Close all 10 low-risk memory, resource-lifetime, signal-safety, fork-safety, and concurrency defects found by the `memory-resources` assessment of `pubrun` at HEAD `43ca5b7` across three disjoint, parallelizable child plans (`561xy8`, `7et7z8`, and `15v5mh`).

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

All three child plans modify disjoint source and test files, so they have no cross-child ordering dependencies and may execute in any order or in parallel.

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `561xy8` | `20261128-a1128-memres-01-561xy8-fix-exec-lifecycle-fork-locks-and-baseexception-cleanup.ipd.md` | Fixes `MEM-01`, `MEM-02`, `MEM-03`, and `MEM-05`: `pubrun exec` FD/child/tee lifecycle, signal-handler `proc.poll()` removal, POSIX `_after_fork_in_child()` lock/semaphore resets, and `BaseException` cleanup/rollback. | none |
| 02 | `7et7z8` | `20261128-a1128-memres-02-7et7z8-fix-subprocessspy-races-win32-ctypes-locking-and-signal-leak.ipd.md` | Fixes `MEM-04`, `MEM-06`, and `MEM-07`: `SubprocessSpy` TOCTOU cap bypass and `_drain()`/`uninstall()` races, Win32 `ctypes` singleton locking in `hardware.py`, and `SignalExitCapture` wrapper-chain and `_config` retention. | none |
| 03 | `15v5mh` | `20261128-a1128-memres-03-15v5mh-bound-bundle-export-event-lines-dir-walk-and-tui-archives.ipd.md` | Fixes `MEM-08`, `MEM-09`, and `MEM-10`: `export_bundle()` memory and `events.jsonl` bounds, `core.report()` summary bounds and `diagnostics.py` line caps, bounded `os.scandir` top-k selection in `dir_fingerprint.py`, and atomic zip writing in TUI `ActionsPanel`. | none |

## Completion criteria (the whole Set is done only when)

- `pubrun exec` closes all log/event handles on early failure, terminates and reaps child processes on unexpected exceptions, synchronizes `_PipeTeeThread` log detachment before close, removes `proc.poll()` from `ExecSignalForwarder._forward_signal_to_child`, completes POSIX `_after_fork_in_child()` lock/semaphore resets, and cleans up tempfiles/hooks on `BaseException`. Owner: `561xy8`.
- `SubprocessSpy` enforces `max_records` without TOCTOU overshoot, synchronizes `_drain()` with `uninstall()`, bounds pending exit/running deques, clears `_config` on uninstall, `hardware.py` guards Win32 `ctypes` singletons with a module lock, and `SignalExitCapture` prevents unbounded wrapper chains and clears `_config` on uninstall. Owner: `7et7z8`.
- `export_bundle()` bounds `events.jsonl` and cumulative uncompressed payload size and releases raw buffers after redaction, `core.report()` caps large dict summaries in `events.jsonl`, `diagnostics.py` bounds `events.jsonl` line reads, `_walk_directory_bounded()` bounds `os.scandir` memory with deadline checks, and `ActionsPanel.archive_selected_run()` writes zip archives atomically. Owner: `15v5mh`.

## Cross-IPD validation

- Full test suite passes after `exec_wrapper`, fork-safety, writer, and console changes without regressions in runtime safety or lifecycle suites. Owner: `561xy8`.
- Full test suite passes after `SubprocessSpy`, `hardware.py`, and `SignalExitCapture` changes without regressions in signal, subprocess, or hardware suites. Owner: `7et7z8`.
- Full test suite passes after bundle export, core report, diagnostics, directory fingerprint, and TUI archive changes without regressions in bundle, TUI, or report suites. Owner: `15v5mh`.

## Deferred / out of scope (with reason)

- `MEM-11` (`src/pubrun/capture/file_io.py`, `hash_file_checked` / `sample_hash_file_checked`): TOCTOU window between `os.stat()` regular-file check and `builtins.open()` where a concurrent actor replacing a regular file with a POSIX FIFO could block hashing. Deferred because Remediation Risk is Medium-High on Complexity and Functionality: switching from `builtins.open()` to `os.open(O_RDONLY | O_NONBLOCK)` plus `fstat` and `fcntl(F_SETFL)` breaks callers and tests that patch `builtins.open`, adds POSIX-only `fcntl` branching, and introduces cross-platform edge cases for an adversarial local-race scenario. See `.aw/workflow-artifacts/assess-memory-resources/20261128-230700/decisions.md`.
  - Carrier-Declined: deferred due to Medium-High Complexity and Functionality Remediation Risk (breaking `builtins.open` patching and adding POSIX-only `fcntl` branching for an adversarial local-race scenario); documented in `.aw/workflow-artifacts/assess-memory-resources/20261128-230700/decisions.md`.

## Scope check

- Over-scope: none. Every finding belongs to `memory-resources` in current `pubrun` source and test files at HEAD `43ca5b7`.
- Under-scope: none. All 10 proposed findings (`MEM-01` through `MEM-10`) are assigned to child plans `561xy8`, `7et7z8`, and `15v5mh`, and `MEM-11` is explicitly deferred with its Remediation-Risk axis and rationale.

## Required tests / validation

This orchestrator executes no code or tests directly. Each child plan runs its targeted behavioral regression tests plus the full repository suite (`pytest tests/ -q`):
- `561xy8` runs `pytest tests/test_exec_runner.py tests/test_runtime_safety.py tests/test_writer.py -q` and `pytest tests/ -q`.
- `7et7z8` runs `pytest tests/test_capture_engine_bugs.py tests/test_hardware.py tests/test_signals.py -q` and `pytest tests/ -q`.
- `15v5mh` runs `pytest tests/test_bundle_export.py tests/test_dir_fingerprint.py tests/test_tui_widgets.py -q` and `pytest tests/ -q`.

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
