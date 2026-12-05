---
id: 92kot-zeq60
status: executed
---
<!-- aw-managed: metadata lives in .aw/records/meta/92kot-zeq60.jsonl; use `aw show 92kot-zeq60`; agents read .aw/AGENT_QUICKSTART.md -->
# IPD: Windows process-tree RSS and CPU sampling

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Concern

On Windows, `[capture.resources].scope = "tree"` records no tree values. `ResourceWatcher._poll_tree_rss` in `src/pubrun/capture/resources.py` returns `0` ("Windows tree not yet implemented"), and `ResourceWatcher._poll_tree_cpu` measures only on Linux. `README.md` (Windows support note) and `docs/configuration.md` (`[capture.resources]` `scope` row) document this limit. Backlog item `36sek-roj63`, deferred from orchestrator `25wic-kaz36` finding UC-11, asks for native Windows process-tree Resident Set Size (RSS) and Central Processing Unit (CPU) sampling.

## Scope

Three child plans in Set `win-tree`: a standard-library Toolhelp32 tree sampler, its wiring into `ResourceWatcher`, and the documentation. This orchestrator edits no file; the list below is the union of the children's `- Scope-Paths:`.

## Goal

Make a Windows run with `scope = "tree"` record tree RSS (`peak_tree_rss_bytes`, `end_tree_rss_bytes`, per-sample `tree_rss_bytes`) and tree CPU (`peak_tree_cpu_percent`, per-sample `tree_cpu_percent`), for both `pubrun.start()` runs and `pubrun exec` runs, with the same meaning these fields have on Linux. Three child Implementation Plan Documents (IPDs) do the work:

1. `32weg-ved34`: `_sample_tree_windows`, which takes a Toolhelp32 process snapshot (`CreateToolhelp32Snapshot`), walks the parent IDs from the root with a creation-time guard against reused process IDs, and sums each member's working set and kernel plus user CPU time through `ctypes`.
2. `21civ-ton46`: one `_sample_tree_windows` call per sample in `ResourceWatcher`, Windows branches in `_poll_tree_rss` and `_poll_tree_cpu`, and Windows runs of the existing real-process tree tests.
3. `69tuy-don51`: the documentation, the shipped `default.toml` comment, the changelog, and the whole-Set validation.

The Set uses Toolhelp32 rather than a Job Object because Toolhelp32 only reads. A Job Object would require assigning the user's processes to a job, which changes the monitored program. Child `32weg-ved34` records this decision.

This orchestrator does no implementation work. The runner retires it once all three children are executed.

```mermaid
flowchart LR
    C1["32weg-ved34 (Order 1): Toolhelp32 tree sampler"]
    C2["21civ-ton46 (Order 2): ResourceWatcher wiring and tests"]
    C3["69tuy-don51 (Order 3): documentation and whole-Set validation"]
    O["92kot-zeq60 (Order 0): retired when all three are executed"]
    C1 -->|"executed:32weg-ved34"| C2
    C2 -->|"executed:21civ-ton46"| C3
    C3 --> O
```

## Detailed Implementation Checklist (TODO)


> Its own E-*/V-* items were NOT performed; the runner superseded them by enforcing the ordering, the isolation and the per-child merge gate.

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: this orchestrator owns no direct implementation work; every code, test, and documentation change is assigned to one of the three child IPDs below. Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Confirm child IPD completions

- [ ] E-01 CONFIRM 32weg-ved34 REACHED executed
  - Depends on: none
  - Expected outcome: Child IPD `32weg-ved34` (`20261130-win-tree-01-32weg-ved34-toolhelp32-process-tree-walker-and-per-tree-sampler-for-wind.ipd.md`) reaches terminal status `executed` with all `E-*` and `V-*` items passed and its test evidence recorded.
  - Execution state: pending

- [ ] E-02 CONFIRM 21civ-ton46 REACHED executed
  - Depends on: E-01
  - Expected outcome: Child IPD `21civ-ton46` (`20261130-win-tree-02-21civ-ton46-wire-windows-tree-rss-and-cpu-into-resourcewatcher.ipd.md`) reaches terminal status `executed` after `32weg-ved34`, with all `E-*` and `V-*` items passed and its test evidence recorded.
  - Execution state: pending

- [ ] E-03 CONFIRM 69tuy-don51 REACHED executed
  - Depends on: E-02
  - Expected outcome: Child IPD `69tuy-don51` (`20261130-win-tree-03-69tuy-don51-document-windows-process-tree-rss-and-cpu-sampling.ipd.md`) reaches terminal status `executed` after `21civ-ton46`, with all `E-*` and `V-*` items passed and its evidence recorded.
  - Execution state: pending

## Child IPDs, sequence, and dependencies

| Order | Id | File | What it does | Depends on |
|---|---|---|---|---|
| 01 | `32weg-ved34` | `20261130-win-tree-01-32weg-ved34-toolhelp32-process-tree-walker-and-per-tree-sampler-for-wind.ipd.md` | Adds `_PROCESSENTRY32W`, `_FILETIME`, `_get_win32_tree_api`, `_win32_snapshot_children`, `_win32_read_process`, `_WinTreeSample`, and `_sample_tree_windows` to `src/pubrun/capture/resources.py`, and fake-based tests in `tests/test_resources_windows_tree.py`. | none |
| 02 | `21civ-ton46` | `20261130-win-tree-02-21civ-ton46-wire-windows-tree-rss-and-cpu-into-resourcewatcher.ipd.md` | Adds Windows branches to `src/pubrun/capture/resources.py::ResourceWatcher._poll_tree_rss` and `ResourceWatcher._poll_tree_cpu`, one shared snapshot per sample in `ResourceWatcher._update_metrics`, watcher tests in `tests/test_resources_windows_tree.py`, and Windows runs of the two real-process tree tests in `tests/test_exec_foundation.py`. Runs the full suite and Python 3.10 plus three-platform `mypy`. | `executed:32weg-ved34` |
| 03 | `69tuy-don51` | `20261130-win-tree-03-69tuy-don51-document-windows-process-tree-rss-and-cpu-sampling.ipd.md` | Updates `README.md`, `docs/configuration.md`, `docs/functional_spec.md`, `docs/manifest.md`, `docs/cli.md`, `docs/architecture.md`, the `scope` comment in `src/pubrun/resources/default.toml`, and `CHANGELOG.md`; checks each claim against the code; runs the full suite, Python 3.10 plus three-platform `mypy`, and the leak sanitizer. | `executed:21civ-ton46` |

## Completion criteria (the whole Set is done only when)

- `src/pubrun/capture/resources.py::_sample_tree_windows` returns the root and its descendants with summed working set and CPU time, excludes a process whose reused parent ID predates it, skips unreadable processes, closes every handle, and returns `None` instead of raising on any failure or on a non-Windows host. It uses only the standard library and starts no subprocess. Owner: `32weg-ved34`.
- On Windows with `scope = "tree"`, `src/pubrun/capture/resources.py::ResourceWatcher` takes one snapshot per sample, records tree RSS and tree CPU (percentage of one core, not clamped, negative deltas floored at `0`), and writes them to `resource_sample` events and the `resources` manifest section in a form that validates against `schemas/manifest.schema.json`. Linux and macOS behavior is unchanged. Owner: `21civ-ton46`.
- `tests/test_exec_foundation.py::TestResourceWatcherTargetPid.test_target_pid_tree_monitors_real_subprocess_and_validates_schema` and `tests/test_exec_foundation.py::TestResourceWatcherTargetPid.test_target_pid_tree_includes_descendant_worker_memory` run on Windows instead of skipping. Owner: `21civ-ton46`.
- No document in `README.md`, `docs/`, or `src/pubrun/resources/default.toml` still says that Windows records no tree values or that tree CPU is Linux-only; the other Windows limits in the `README.md` note stay; `CHANGELOG.md` has an `Added` entry. Owner: `69tuy-don51`.

## Cross-IPD validation

- Child `21civ-ton46` calls the helpers from `32weg-ved34` (`src/pubrun/capture/resources.py::_sample_tree_windows` and `_WinTreeSample`) and does not re-implement them; both share `src/pubrun/capture/resources.py` and `tests/test_resources_windows_tree.py`, serialized by `executed:32weg-ved34`. `21civ-ton46`'s scope fence says to stop and report if `_sample_tree_windows` or `_WinTreeSample` is missing or has a different shape, and its `V-04` runs Python 3.10 and three-platform `mypy` against the real helper code. Owner: `21civ-ton46`.
- The documented platform table matches the code: child `69tuy-don51` greps `src/pubrun/capture/resources.py` for both `win32` branches and pastes the result in its `V-04`, and its scope fence says to stop if the code does not match. Cross-Set merges on `README.md`, `docs/configuration.md`, `docs/functional_spec.md`, and `docs/architecture.md` (with Set `a1130-docs`, orchestrator `63giz-fub32`, non-overlapping regions) return through the runner's merge-and-revalidate gate. Owner: `69tuy-don51`.
- The full suite passes with all three children applied: child `69tuy-don51` runs `python3 -m pytest tests/ -q -p no:randomly`, Python 3.10 and three-platform `mypy`, and `aw sanitize --agent` (its required tests 2 to 4 and `V-04`). Owner: `69tuy-don51`.
- The Continuous Integration (CI) matrix (3 operating systems by Python 3.8 to 3.14) is required by `AGENTS.md#Matrix-validation discipline` for behavior that varies by operating system, and only the `windows-latest` jobs exercise the real Toolhelp32 path. Children `21civ-ton46` and `69tuy-don51` each record in their `V-04` that this confirmation is outstanding until the maintainer pushes. Owners: `21civ-ton46`, `69tuy-don51`.

## Deferred / out of scope (with reason)

- The Unix-only signals listed in the `README.md` Windows support note (`SIGHUP`, `SIGPIPE`, `SIGUSR1`, `SIGUSR2`). Backlog item `36sek-roj63` (`.aw/records/backlog/graduated/20261129-a1128-usecase-01-36sek-roj63-windows-process-tree-sampling.backlog.md`) says they cannot be captured on Windows and are not part of the item.
  - Carrier-Declined: not possible on Windows.
- Job Object accounting, which would also count descendants whose parent has exited. It requires assigning the user's processes to a job.
  - Carrier-Declined: it changes the monitored program, which conflicts with principle 1 in `docs/architecture.md#22. Guiding Principles and Design Decisions`; the Linux walk has the same orphan limit.
- Tree CPU on macOS.
  - Carrier-Declined: outside backlog item `36sek-roj63`, which names Windows only.

## Scope check

- Over-scope: none. Every child serves the Windows tree sampling that backlog item `36sek-roj63` names, or the tests and documentation it needs.
- Under-scope: none. Every completion criterion and cross-IPD check names its owning child.

## Required tests / validation

This orchestrator runs no tests. Each child runs its own: `32weg-ved34` runs `tests/test_resources_windows_tree.py`, the existing resource tests, and Python 3.10 plus three-platform `mypy`; `21civ-ton46` runs the watcher tests, the existing resource and schema tests, the full suite, and Python 3.10 plus three-platform `mypy`, and records the outstanding Windows CI confirmation; `69tuy-don51` runs the `default.toml` comment test, the full suite, Python 3.10 plus three-platform `mypy`, and `aw sanitize --agent`, and records the outstanding Windows CI confirmation.

## Open questions

### OQ-01: Can the Set be called verified without a local Windows host?

- Blocking: no
- Status: resolved
- Owner: plan author
- Resolution or deferral rationale: Only after Windows CI passes. Locally, the children verify the Win32 logic with fake function sets on Linux. Child `21civ-ton46` enables two real-process tree tests on Windows, which the `windows-latest` CI jobs run after the maintainer pushes. Children `21civ-ton46` and `69tuy-don51` record this confirmation as outstanding, and no child may report real-Windows behavior as verified before it exists.

## Validation and cross-check (verify before reporting the Set complete)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 32weg-ved34` and of `grep -E "^- Status:" <that file>`, showing `20261130-win-tree-01-32weg-ved34-toolhelp32-process-tree-walker-and-per-tree-sampler-for-wind.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 21civ-ton46` and of `grep -E "^- Status:" <that file>`, showing `20261130-win-tree-02-21civ-ton46-wire-windows-tree-rss-and-cpu-into-resourcewatcher.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Paste the output of `ls .aw/records/plans/executed/ | grep 69tuy-don51` and of `grep -E "^- Status:" <that file>`, showing `20261130-win-tree-03-69tuy-don51-document-windows-process-tree-rss-and-cpu-sampling.ipd.md` in `.aw/records/plans/executed/` with `- Status: executed`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan and each child):
1. **Open questions gate:** OQ-01 is resolved. No child has an open blocking question. Children run in the dependency order shown in the child table.
2. **Scope fence:** This orchestrator edits no files. Each child declares its own `- Scope-Paths:`; the list above is their union, for reference.
3. **Honesty rule:** Each child MUST paste its actual runner output in its `V-*` items. The `V-*` items above MUST paste the actual directory listing and status lines. No one may report real-Windows behavior as verified before Windows CI passes.
4. **Path-scoped commits:** Each child commits only its own files with `aw commit <child-id6> -- <paths>`, and nobody pushes or tags without an explicit human request.
5. **Lifecycle transition:** This orchestrator is not agent-executed. Once all three children are `executed` on disk, the runner retires `92kot-zeq60` to `executed`; outside a runner, a maintainer runs `aw ipd finalize 92kot-zeq60`. Never hand-roll `git mv` to `executed/`.
