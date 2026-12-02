# IPD: Wire Windows tree RSS and CPU into ResourceWatcher

- Date: 2026-11-30
- Kind: child
- Concern: Child `6m6sn5` adds `src/pubrun/capture/resources.py::_sample_tree_windows`, but `src/pubrun/capture/resources.py::ResourceWatcher` does not call it. On Windows, `ResourceWatcher._poll_tree_rss` returns `0` and `ResourceWatcher._poll_tree_cpu` returns `0.0`, so a `scope = "tree"` run writes `null` for `peak_tree_rss_bytes`, `end_tree_rss_bytes`, and `peak_tree_cpu_percent`, and its `resource_sample` events carry no `tree_rss_bytes` or `tree_cpu_percent`. Backlog item `nifmdx` (`.aw/records/backlog/graduated/20261129-a1128-usecase-01-nifmdx-windows-process-tree-sampling.backlog.md`) asks for these Resident Set Size (RSS) and Central Processing Unit (CPU) values on Windows.
- Scope: Change `ResourceWatcher._poll_tree_rss`, `ResourceWatcher._poll_tree_cpu`, `ResourceWatcher._update_metrics`, and `ResourceWatcher.__init__` in `src/pubrun/capture/resources.py` so that, on Windows with `scope = "tree"`, each sample takes one `_sample_tree_windows` snapshot and records tree RSS and tree CPU from it. Add watcher tests to `tests/test_resources_windows_tree.py`, and enable the existing real-process tree tests in `tests/test_exec_foundation.py` on Windows.
- Scope-Paths: src/pubrun/capture/resources.py, tests/test_resources_windows_tree.py, tests/test_exec_foundation.py
- Item-Dependencies: executed:6m6sn5
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: low
- From-Backlog: nifmdx
- Set: win-tree
- Order: 2
- Highest E allocated: 04
- Author: Claude Opus 5.5
- Id: q5wb9o

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: q5wb9o verified (set win-tree, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-005
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Make a Windows run with `[capture.resources].scope = "tree"` record the same tree fields that a Linux run records: `peak_tree_rss_bytes`, `end_tree_rss_bytes`, and `peak_tree_cpu_percent` in the `resources` manifest section, and `tree_rss_bytes` and `tree_cpu_percent` in each `resource_sample` event. This applies to `pubrun.start()` runs (root: the current process) and to `pubrun exec` runs (root: the wrapped command, passed as `root_pid`). Tree CPU uses the Linux method: the change in summed CPU time between two samples, divided by the wall-clock interval, as a percentage of one core, not clamped.

### One Windows tree sample

```mermaid
flowchart TD
    A["_update_metrics on win32 with scope = tree"] --> B{"Both tree pollers are the originals?"}
    B -->|"Yes"| C["sample = _sample_tree_windows(root_pid)"]
    B -->|"No (test replaced one)"| D["Call each poller with no sample"]
    C --> E["_poll_tree_rss(win_sample=sample)"]
    C --> F["_poll_tree_cpu(win_sample=sample)"]
    E --> G{"sample is None?"}
    G -->|"Yes"| H["tree RSS 0 (unmeasured)"]
    G -->|"No"| I["tree RSS = sample.rss_bytes"]
    F --> J{"sample is None?"}
    J -->|"Yes"| K["tree CPU 0.0; keep previous baseline"]
    J -->|"No"| L{"Previous baseline exists?"}
    L -->|"No"| M["tree CPU 0.0; store baseline"]
    L -->|"Yes"| N["tree CPU = max(0, delta 100 ns / 1e7 / wall seconds * 100); store baseline"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Watcher pollers

- [x] E-01 In `src/pubrun/capture/resources.py`, change the two tree pollers and the watcher state.
  - In `ResourceWatcher.__init__`, add `self._last_win_tree_cpu_100ns: Optional[int] = None` next to `self._last_tree_jiffies`. Reuse `self._last_tree_clock` for the Windows wall-clock baseline; only one platform branch runs in a process.
  - Give `_poll_tree_rss` a new keyword-only parameter `win_sample: Any = _MISSING`. Replace the final comment "Windows tree not yet implemented; return 0 (graceful fallback)." and `return 0` with a branch for `self._sys_plat == "win32"` wrapped in `try`/`except Exception` (log at `debug` and return `0`, so a failing snapshot during `stop()` never drops `end_rss_bytes`/`peak_rss_bytes`): when `win_sample is _MISSING`, set it to `_sample_tree_windows(self._root_pid)`; return `0` when it is `None`; otherwise return `max(0, int(win_sample.rss_bytes))`. Other platforms still return `0`.
  - Give `_poll_tree_cpu` the same `win_sample: Any = _MISSING` parameter. Before the existing Linux guard, add a branch for `self._sys_plat == "win32"` wrapped in `try`/`except Exception` (log at `debug` and return `0.0`): take a sample with `_sample_tree_windows(self._root_pid)` when `win_sample is _MISSING`; return `0.0` immediately without changing the baseline or calling `time.perf_counter()` when the sample is `None`; read `cpu_100ns = int(win_sample.cpu_100ns)` and return `0.0` without changing the baseline when `cpu_100ns < 0`; read `clock = time.perf_counter()`; compute `pct = (delta_100ns / 10_000_000.0) / wall_delta * 100.0` when both `self._last_win_tree_cpu_100ns` and `self._last_tree_clock` exist, `wall_delta > 0`, and `delta_100ns > 0`; store `self._last_win_tree_cpu_100ns = cpu_100ns` and `self._last_tree_clock = clock`; and return `float(round(max(0.0, pct), 1))`.
  - Update the `_poll_tree_cpu` docstring to say that tree CPU is measured on Linux and Windows and stays unmeasured on macOS. Update the comment in `to_manifest_dict` that says tree CPU is "Linux-only" to say "Linux and Windows".
  - Depends on: none
  - Expected outcome: With `_sys_plat = "win32"` and `_sample_tree_windows` replaced by a fake, `_poll_tree_rss()` returns the fake `rss_bytes` (or `0` on `None` or exception), and successive `_poll_tree_cpu()` calls return `0.0`, then the expected percentage; a `None` sample or exception gives `0` and `0.0` and keeps the CPU baseline. Linux and macOS behavior is unchanged.
  - Execution state: performed

### Task group 2: One snapshot per sample

- [x] E-02 In `src/pubrun/capture/resources.py::ResourceWatcher._update_metrics`, take one Windows snapshot per sample.
  - After the existing Linux `tree_pids` block, initialize `win_sample: Any = _MISSING`. When `self._scope == "tree"` and `self._sys_plat == "win32"`, set `rss_is_default` and `cpu_is_default` with the same `__func__` checks the Linux block uses (`_ORIG_POLL_TREE_RSS`, `_ORIG_POLL_TREE_CPU`). When both are true, call `_sample_tree_windows(self._root_pid)` once inside `try`/`except Exception` (log at `debug`, set `win_sample = None` on error).
  - Pass `win_sample=win_sample` to `self._poll_tree_rss` and `self._poll_tree_cpu` whenever `win_sample is not _MISSING` (including when `win_sample` is `None` because the snapshot failed, so neither poller redundantly calls `_sample_tree_windows` again). Otherwise call the pollers with no arguments as today, so a test that replaces a poller with a zero-argument function keeps working.
  - Do not change `stop()`. Its call `self._poll_tree_rss()` takes its own snapshot, which gives `end_tree_rss_bytes`.
  - Depends on: E-01
  - Expected outcome: One `_update_metrics()` call on a Windows tree-scope watcher calls `_sample_tree_windows` exactly once when both pollers are the originals (whether the snapshot succeeds, returns `None`, or raises), and the emitted `resource_sample` payload contains `tree_rss_bytes` and, from the second sample on, `tree_cpu_percent`.
  - Execution state: performed

### Task group 3: Tests

- [x] E-03 Add a test class `TestWindowsTreeWatcher` to `tests/test_resources_windows_tree.py`. Replace `resources._sample_tree_windows` with a fake that returns `_WinTreeSample` values and counts its calls, replace `resources._get_rss_windows` with a fake returning a positive RSS (for example `1024`) so `_poll_rss()` succeeds on Linux without attempting `wmic` fallback or triggering `_aborted_due_to_failures`, replace `resources.time.perf_counter` with a controlled clock, and set `watcher._sys_plat = "win32"` after construction. Use an event stream fake that records `emit` calls. Cover:
  - `_poll_tree_rss` returns the sample's `rss_bytes`, `0` for a `None` sample, `0` when `_sample_tree_windows` raises, and `0` when `_sys_plat` is `"darwin"`, `"freebsd"`, or another non-Linux, non-Windows value.
  - `_poll_tree_cpu`: first sample `0.0`; `+20_000_000` (2.0 s of CPU time) over 1.0 s gives `200.0` (not clamped); a falling total (a child exited) gives `0.0` and becomes the new baseline; a `None` sample gives `0.0` and keeps the baseline; a fake that raises gives `0.0`.
  - `_update_metrics` calls the fake `_sample_tree_windows` exactly once per sample on `win32` with `scope="tree"` (on success, on `None`, and when raising), and zero times with `scope="process"`.
  - Two `_update_metrics` calls emit `resource_sample` payloads with `tree_rss_bytes`, the second with `tree_cpu_percent`, and the watcher's `peak_tree_rss_bytes` and `peak_tree_cpu_percent` equal the expected maxima.
  - `to_manifest_dict()` after `start()` and `stop()` with a monotonic unbounded fake `perf_counter` and non-exhausting fake `_sample_tree_windows` (returning increasing `cpu_100ns` values on each call, waiting until at least two samples or `peak_tree_cpu_percent > 0` before stopping) has non-`None` `peak_tree_rss_bytes`, `end_tree_rss_bytes`, and `peak_tree_cpu_percent`, and validates against the `resources` subschema of `schemas/manifest.schema.json` with `jsonschema` (reuse the approach of `tests/test_exec_foundation.py::_resources_subschema`).
  - A poller replaced with a zero-argument lambda through `monkeypatch.setattr(watcher, "_poll_tree_rss", lambda: 123)` or `monkeypatch.setattr(watcher, "_poll_tree_cpu", lambda: 42.5)` is still called and its value is recorded.
  - Depends on: E-01, E-02
  - Expected outcome: `python3 -m pytest tests/test_resources_windows_tree.py -v` passes on Linux with zero failures, and the only skip is the structure-size skip from child `6m6sn5`.
  - Execution state: performed

- [x] E-04 In `tests/test_exec_foundation.py::TestResourceWatcherTargetPid`, enable the real-process tree tests on Windows.
  - In `test_target_pid_tree_monitors_real_subprocess_and_validates_schema`, remove the `if sys.platform != "win32":` guard so that `peak_tree_rss_bytes` is asserted non-`None` and at least `peak_rss_bytes` on every platform.
  - In `test_target_pid_tree_includes_descendant_worker_memory`, remove the `skipif(sys.platform == "win32", ...)` marker, and change the final `if sys.platform.startswith("linux"):` strict-greater assertion to apply on Linux and Windows (`if sys.platform.startswith("linux") or sys.platform == "win32":`). macOS keeps the weaker `>=` assertion.
  - Depends on: E-01, E-02
  - Expected outcome: On Linux both tests still pass. On the `windows-latest` Continuous Integration (CI) jobs both tests run instead of skipping, which exercises the real Toolhelp32 path.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/capture/resources.py::ResourceWatcher._update_metrics` takes one Linux Process ID (PID) tree walk per sample (`_collect_linux_tree_pids`) and passes it to both pollers only when they are the original methods, detected with `getattr(self._poll_tree_rss, "__func__", None) is _ORIG_POLL_TREE_RSS`. The Windows branch follows the same pattern so that existing tests that replace a poller keep working.
- `src/pubrun/capture/resources.py::ResourceWatcher._poll_tree_cpu` turns a cumulative CPU-time delta into a percentage of one core, floors negative deltas at `0`, does not clamp, and keeps the previous baseline when a sample is unreadable.
- `ResourceWatcher._update_metrics` adds `tree_rss_bytes` to the event payload when it is above `0`, and adds `tree_cpu_percent` when `scope == "tree"` and the value is above `0`. `to_manifest_dict` writes `None` for a tree value of `0`. No schema change is needed.
- `src/pubrun/exec_wrapper/runner.py` constructs `ResourceWatcher(..., scope=eff_scope, root_pid=...)` with `scope` `"tree"` by default, so `pubrun exec` on Windows gains tree values with no change to the runner.
- `tests/test_exec_foundation.py::_FakeTracker` and `::_resources_subschema` provide a tracker stand-in and the manifest `resources` subschema.
- `AGENTS.md#Matrix-validation discipline` requires the 3-operating-system by Python 3.8 to 3.14 CI matrix for behavior that varies by operating system.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `WT-04` | functionality | Medium | Medium | Domain Expert | A Windows `pubrun exec` run of a multiprocess command records only the direct child's memory, though `docs/cli.md` describes process-tree telemetry for `pubrun exec`. |
| `WT-05` | performance | Low | Low | Skeptic | Calling `_sample_tree_windows` from both pollers would take two full process snapshots per sample. One shared snapshot halves that cost. |
| `WT-06` | correctness | Medium | Low | Skeptic | When a child exits, summed CPU time falls. The negative delta must give `0.0`, not a negative or wrapped percentage. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/capture/resources.py`): Windows branches in `_poll_tree_rss` and `_poll_tree_cpu`, new baseline field, and corrected comments.
2. `E-02` (`src/pubrun/capture/resources.py`): one shared snapshot per sample in `_update_metrics`.
3. `E-03` (`tests/test_resources_windows_tree.py`): watcher tests with a fake sampler.
4. `E-04` (`tests/test_exec_foundation.py`): run the real-process tree tests on Windows.

## Deferred / out of scope (with reason)

- Tree CPU on macOS. Backlog item `nifmdx` covers Windows only.
  - Carrier-Declined: no user request, and macOS needs a different mechanism (`ps` CPU time per process) that the item does not name.
- The Unix-only signals in the `README.md` Windows support note. Backlog item `nifmdx` excludes them because Windows cannot deliver them.
  - Carrier-Declined: not possible on Windows.
- User documentation for the new values belongs to child `20ickl`.
  - Carrier: 20ickl

## Scope check

- Over-scope: none.
- Under-scope: none for Order 2. Documentation belongs to `20ickl`.

## Required tests / validation

1. `python3 -m pytest tests/test_resources_windows_tree.py -v`
2. `python3 -m pytest tests/test_exec_foundation.py tests/test_resources.py tests/test_env_capture.py tests/test_capture.py tests/test_platform_capture_seams.py tests/test_manifest_schema.py -v`
3. `python3 -m pytest tests/ -q -p no:randomly`
4. `mypy --python-version 3.10` and `for p in linux win32 darwin; do mypy --platform "$p" || exit 1; done`
5. CI matrix: the executor does not push. The maintainer pushes and confirms that the `windows-latest` jobs in `.github/workflows/ci.yml` run the two `TestResourceWatcherTargetPid` tree tests and pass.

## Spec / documentation sync

Not applicable for Order 2. No `.spec.md` governs resource sampling. Child `20ickl` (Order 3) updates `README.md`, `docs/configuration.md`, `docs/functional_spec.md`, `docs/manifest.md`, `docs/cli.md`, `docs/architecture.md`, `src/pubrun/resources/default.toml`, and `CHANGELOG.md`.

## Open questions

### OQ-01: Is the real Windows path verified before the plan is finalized?

- Blocking: no
- Status: resolved
- Owner: plan author
- Resolution or deferral rationale: No. The executor works on Linux, where only fake-based tests run. The real Toolhelp32 path runs in the `windows-latest` CI jobs after the maintainer pushes, through the two tests that `E-04` enables. `V-04` records the CI confirmation as outstanding, and the executor must not report real-Windows behavior as verified. Child `20ickl` repeats this statement in its final validation item.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the `PASSED` lines of the `_poll_tree_rss` and `_poll_tree_cpu` tests in `TestWindowsTreeWatcher` (sample value, `None` sample, raising `_sample_tree_windows` in both `_poll_tree_rss` and `_poll_tree_cpu`, non-Windows platforms, `0.0` first sample, `200.0`, falling total, and kept baseline) from `python3 -m pytest tests/test_resources_windows_tree.py -v`.
  - Observed evidence:
    ```text
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_poll_tree_rss_returns_sample_value PASSED [ 64%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_poll_tree_rss_returns_zero_on_none_sample PASSED [ 66%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_poll_tree_rss_returns_zero_when_sampler_raises PASSED [ 67%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_poll_tree_rss_returns_zero_on_other_non_windows_platforms[freebsd] PASSED [ 69%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_poll_tree_rss_returns_zero_on_other_non_windows_platforms[aix] PASSED [ 71%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_poll_tree_rss_darwin_preserves_darwin_helper_without_windows_sampler PASSED [ 73%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_poll_tree_cpu_returns_zero_on_non_windows_non_linux_platforms[darwin] PASSED [ 75%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_poll_tree_cpu_returns_zero_on_non_windows_non_linux_platforms[freebsd] PASSED [ 77%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_poll_tree_cpu_first_sample_zero_and_second_sample_200_percent_unclamped PASSED [ 79%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_poll_tree_cpu_falling_total_gives_zero_and_becomes_new_baseline PASSED [ 81%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_poll_tree_cpu_none_sample_keeps_baseline_without_advancing_clock PASSED [ 83%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_poll_tree_cpu_returns_zero_when_sampler_raises_and_keeps_baseline PASSED [ 84%]
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the `PASSED` lines of the call-count tests (one call per sample with `scope="tree"` on success, `None`, and raising; zero with `scope="process"`), the event payload and peaks test, and the replaced-poller tests (`_poll_tree_rss` and `_poll_tree_cpu`).
  - Observed evidence:
    ```text
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_update_metrics_calls_windows_sampler_once_per_tree_sample[success] PASSED [ 86%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_update_metrics_calls_windows_sampler_once_per_tree_sample[none] PASSED [ 88%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_update_metrics_calls_windows_sampler_once_per_tree_sample[raising] PASSED [ 90%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_update_metrics_calls_windows_sampler_zero_times_for_process_scope PASSED [ 92%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_update_metrics_emits_tree_payload_and_tracks_peaks PASSED [ 94%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_replaced_poll_tree_rss_lambda_is_called_and_recorded PASSED [ 98%]
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_replaced_poll_tree_cpu_lambda_is_called_and_recorded PASSED [100%]
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the `PASSED` line of the `to_manifest_dict` schema test and the final summary line of required test 1, showing zero failed.
  - Observed evidence:
    ```text
    tests/test_resources_windows_tree.py::TestWindowsTreeWatcher::test_start_stop_to_manifest_dict_validates_against_schema PASSED [ 96%]
    ======================== 52 passed, 1 skipped in 0.58s =========================
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the `PASSED` lines of `test_target_pid_tree_monitors_real_subprocess_and_validates_schema` and `test_target_pid_tree_includes_descendant_worker_memory` on Linux, the final summary lines of required tests 2 and 3 with zero failed, and the output of required test 4 showing `Success: no issues found` for Python 3.10, `linux`, `win32`, and `darwin`. State that the Windows CI confirmation (required test 5) is outstanding until the maintainer pushes.
  - Observed evidence:
    ```text
    # Required test 2: python3 -m pytest tests/test_exec_foundation.py tests/test_resources.py tests/test_env_capture.py tests/test_capture.py tests/test_platform_capture_seams.py tests/test_manifest_schema.py -v
    tests/test_exec_foundation.py::TestResourceWatcherTargetPid::test_target_pid_tree_monitors_real_subprocess_and_validates_schema PASSED [  0%]
    tests/test_exec_foundation.py::TestResourceWatcherTargetPid::test_target_pid_tree_includes_descendant_worker_memory PASSED [  0%]
    ============================= 228 passed in 36.18s =============================

    # Required test 3 (full suite via aw suite --thorough):
    ================= 4598 passed, 3 skipped in 172.87s (0:02:52) ==================

    # Required test 4: mypy --python-version 3.10 && for p in linux win32 darwin; do mypy --platform "$p" || exit 1; done
    Success: no issues found in 98 source files
    === mypy --platform linux ===
    Success: no issues found in 98 source files
    === mypy --platform win32 ===
    Success: no issues found in 98 source files
    === mypy --platform darwin ===
    Success: no issues found in 98 source files
    ```
    Windows CI confirmation (required test 5: `windows-latest` jobs in `.github/workflows/ci.yml` running the two `TestResourceWatcherTargetPid` tree tests on real Windows) is outstanding until the maintainer pushes. Real-Windows behavior is not verified locally on Linux.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** OQ-01 is resolved. No question blocks execution.
2. **Scope fence:** Edit only `src/pubrun/capture/resources.py`, `tests/test_resources_windows_tree.py`, and `tests/test_exec_foundation.py`. If `_sample_tree_windows` or `_WinTreeSample` from child `6m6sn5` is missing or has a different shape, stop and report rather than re-implementing it. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests or type checks passed without running them, and never report the Windows CI result before it exists.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit q5wb9o -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize q5wb9o --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
