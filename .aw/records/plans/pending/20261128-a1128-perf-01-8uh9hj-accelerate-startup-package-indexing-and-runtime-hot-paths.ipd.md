# IPD: Accelerate startup package indexing and runtime hot paths

- Date: 2026-11-28
- Kind: child
- Concern: performance
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/packages.py, src/pubrun/core.py, src/pubrun/events.py, src/pubrun/capture/file_io.py, src/pubrun/capture/resources.py, tests/test_package_resolution.py, tests/test_config.py, tests/test_file_registration.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: chore
- Priority: high
- Set: a1128-perf
- Order: 1
- Highest E allocated: 05
- Author: Antigravity
- Id: 8uh9hj

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess performance (Antigravity): assessed; proposed 4 performance fixes (PERF-01, PERF-03, PERF-05, PERF-07) in 5 execution steps.

## Goal

Cut `pubrun` startup overhead and per-call runtime hot-path latency by replacing full-body `email.feedparser` package metadata parsing with RFC 822 header-only parsing, eliminating repeated directory walks on inactive `annotate()`/`phase()` calls, using a strict `JSONEncoder` fast path in `EventStream.emit`, removing redundant config parsing and duplicate `stat` syscalls in `file_io`, and consolidating Linux process-tree `/proc` walks in `ResourceWatcher`.

```mermaid
flowchart TD
    S["import pubrun / runtime call"] --> P["packages._build_distribution_index: header-only METADATA + lazy top_levels"]
    S --> A["core._inactive_policy: cached ancestor path list + direct os.stat"]
    S --> E["events.EventStream.emit: strict JSONEncoder fast path + ValueError fallback"]
    S --> F["file_io: cached FileIOConfig + reuse lstat when not symlink"]
    S --> R["resources.ResourceWatcher: single Linux /proc tree walk per sample"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Startup package indexing (PERF-01)

- [ ] E-01 Implement RFC 822 header-only `METADATA`/`PKG-INFO` parsing and conditional `top_levels` extraction in `src/pubrun/capture/packages.py`, with behavioral tests in `tests/test_package_resolution.py`
  - Depends on: none
  - Expected outcome: In `src/pubrun/capture/packages.py::_build_distribution_index`, standard `importlib.metadata.PathDistribution` objects parse only the RFC 822 header block up to the blank-line separator (`\n\n` or `\r\n\r\n`, handling folded continuation lines and extracting `Name`, `Version`, and `Requires-Dist`), falling back to `dist.metadata` for custom/non-path distributions, unreadable files, or malformed headers. `_extract_top_levels` is skipped when the caller mode (`full-environment`, `top-level-installed`) does not require module-to-distribution mapping, or built lazily only when `imported-only`/`imported-transitive` queries it. Output JSON matches existing `capture_packages` semantics across all modes, and `_build_distribution_index` wall time drops substantially (from ~370 ms baseline on 217 packages).
  - Execution state: pending

### Task group 2: Inactive hot-path policy caching (PERF-03)

- [ ] E-02 Optimize `src/pubrun/core.py::_inactive_policy` to cache ancestor candidate config paths per `(cwd, home, no_walk)` and use direct string `os.stat` checks, with invalidation tests in `tests/test_config.py`
  - Depends on: none
  - Expected outcome: `src/pubrun/core.py::_inactive_policy` avoids constructing `Path` objects, calling `os.path.expanduser`, and running full `config.find_local_config_dir` ancestor walks on every inactive `annotate()`/`phase()` call when `os.getcwd()` and relevant env vars (`PUBRUN_CONFIG`, `PUBRUN_NO_CONFIG_WALK`, `XDG_CONFIG_HOME`, `HOME`) are unchanged. Instead it caches the ordered ancestor candidate `.pubrun.toml` path strings (plus `.git` stop-boundary check) and stats them directly via `os.stat(str)` so creating, editing, or deleting `.pubrun.toml` in `cwd` or any ancestor invalidates immediately on the next call (preserving `test_inactive_policy_cache_invalidates_on_ancestor_config_change` and deleted-CWD safety) while reducing inactive `annotate()` latency well below the 129 us/call baseline.
  - Execution state: pending

### Task group 3: Runtime event stream and file provenance hot paths (PERF-05)

- [ ] E-03 Add a module-level strict `JSONEncoder(allow_nan=False)` fast path in `src/pubrun/events.py::EventStream.emit`
  - Depends on: none
  - Expected outcome: `src/pubrun/events.py::EventStream.emit` encodes `record` directly with a module-level `_STRICT_JSON_ENCODER = json.JSONEncoder(allow_nan=False)` and only invokes `_sanitize_json_value(record)` when `ValueError` is raised (non-finite `NaN`/`Inf` floats), preserving identical RFC 8259 JSON output and `TypeError`/`OverflowError` warning handling while eliminating recursive dict/list cloning on the finite-float fast path.
  - Execution state: pending

- [ ] E-04 Cache resolved `FileIOConfig` per `Run` and reuse `os.lstat` results on non-symlinks in `src/pubrun/capture/file_io.py`, with regression tests in `tests/test_file_registration.py`
  - Depends on: E-03
  - Expected outcome: `src/pubrun/capture/file_io.py::resolve_file_io_config` caches its resolved dictionary on the `Run` instance keyed by the config object identity (invalidating cleanly if `run.config` is replaced or mutated via a helper), and `_inspect_local_target`, `hash_file`, and `sample_hash_file` assign `st = lst` directly when `not is_symlink` instead of issuing a second redundant `os.stat()` syscall for regular files. Symlink handling (`is_symlink=True`, broken symlinks, `symlink_target`) remains unchanged.
  - Execution state: pending

### Task group 4: Resource watcher tree polling (PERF-07)

- [ ] E-05 Consolidate Linux `scope="tree"` `/proc` traversal and cache page size in `src/pubrun/capture/resources.py`
  - Depends on: none
  - Expected outcome: `src/pubrun/capture/resources.py` caches `_sysconf("SC_PAGE_SIZE")` once (instead of calling `os.sysconf` per PID inside the loop) and adds a single-pass helper `_get_tree_rss_and_cpu_jiffies_linux(pid)` used by `ResourceWatcher` when `scope="tree"` on Linux so `/proc/<pid>/task/*/children` is walked once per sample interval instead of twice, while keeping `_get_tree_rss_linux` and `_get_tree_cpu_jiffies_linux` intact for existing callers and tests.
  - Execution state: pending

## Project conventions discovered (Step 0)

- Pure Python stdlib-only core (`pyproject.toml`: `dependencies = []`, Python >= 3.9); no third-party dependencies may be introduced in `src/pubrun/`.
- `docs/performance.md` documents the `importlib.metadata` startup gap (~70% of default `import pubrun`) and tracks scaling via `benchmarks/scaling_bench.py`.
- `tests/test_config.py::test_inactive_policy_cache_invalidates_on_ancestor_config_change` requires immediate invalidation when `.pubrun.toml` is created or deleted in an ancestor directory between consecutive `_inactive_policy()` calls.
- All code citations use symbols or quoted strings rather than bare line numbers, and all added tests exercise observable behavior and outputs (no source-inspecting or code-pinning tests).

## Findings

| ID | Severity | Remediation Risk | Symbol / Location | Empirical Measurement (HEAD `43ca5b7f503e`) |
|---|---|---|---|---|
| PERF-01 | High | Low-Medium | `src/pubrun/capture/packages.py::_build_distribution_index` | 369.69 ms across 217 distributions: 256 ms (69%) in `dist.metadata` (`email.feedparser`, 65,911 `readline` calls reading full README bodies) + 65 ms (18%) in `_extract_top_levels` (1.54 MB of `RECORD` read for 87 dists); header-only prototype measured 9.93 ms (~25x faster). |
| PERF-03 | High | Low | `src/pubrun/core.py::_inactive_policy` | 129.42 us/call in `benchmarks/scaling_bench.py --quick` (75x slower than inactive `pubrun.print` at 1.73 us/call); 376.9 us/call under cProfile (5,197 `posix.stat` syscalls across 500 calls, >10 stats/call). |
| PERF-05 | Medium | Low | `src/pubrun/events.py::EventStream.emit`, `src/pubrun/capture/file_io.py` (`resolve_file_io_config`, `_inspect_local_target`, `hash_file`, `sample_hash_file`) | 500 `register_input` calls = 151.40 ms (302.8 us/call); 500 `pubrun.open` calls = 246.53 ms (493.1 us/call). `_sanitize_json_value` + `json.dumps(..., allow_nan=False)` took 109.57 ms / 10k events vs 39.32 ms with `JSONEncoder(allow_nan=False).encode` (2.8x faster). `resolve_file_io_config` re-ran 500 times (15 ms); `os.lstat` + `os.stat` both executed on every non-symlink file. |
| PERF-07 | Low-Medium | Low | `src/pubrun/capture/resources.py` (`_get_tree_rss_linux`, `_get_tree_cpu_jiffies_linux`, `ResourceWatcher`) | Walks `/proc/<pid>/task/*/children` twice per sample in `scope="tree"` and calls `_sysconf("SC_PAGE_SIZE")` per PID; scales linearly with child worker count. |

## Proposed changes (ordered, validatable)

1. `src/pubrun/capture/packages.py`: Add `_read_dist_header_fields(dist)` to read only the RFC 822 header section of `METADATA`/`PKG-INFO` for `PathDistribution` (with `dist.metadata` fallback on folded/non-UTF-8/custom dists), and gate `_extract_top_levels` so non-import modes do not scan `RECORD` files. Add unit tests in `tests/test_package_resolution.py` covering header-only parsing, multiline/folded headers, custom distribution fallback, and mode parity.
2. `src/pubrun/core.py`: Cache resolved ancestor candidate `.pubrun.toml` path tuples for `(cwd_str, home_str, no_walk_str)` in `_inactive_policy` and probe them via `os.stat` directly without `Path` allocations or repeated `find_local_config_dir` walks. Add unit tests in `tests/test_config.py` covering ancestor create/modify/delete, `cwd` change, and env var toggling.
3. `src/pubrun/events.py`: Introduce module-level `_STRICT_JSON_ENCODER = json.JSONEncoder(allow_nan=False)` in `EventStream.emit`, falling back to `_sanitize_json_value(record)` on `ValueError`.
4. `src/pubrun/capture/file_io.py`: Memoize `resolve_file_io_config` on `run_instance` keyed by `id(run_instance.config)` (with safe fallback when `run_instance` is `None` or lacks `__dict__`), and reuse `st = lst` when `not is_symlink` in `_inspect_local_target`, `hash_file`, and `sample_hash_file`. Add behavioral tests in `tests/test_file_registration.py` verifying regular-file and symlink registration parity and single-stat behavior via monkeypatched `os.stat` call count on non-symlinks.
5. `src/pubrun/capture/resources.py`: Cache page size at module/watcher level and combine Linux tree PID collection for RSS and CPU jiffies in `ResourceWatcher`.

## Deferred / out of scope (with reason)

- Bundle redaction and share-safety regex optimization (PERF-02, PERF-09): handled in sibling child IPD `d30p1u`.
- CLI cold-start, `status.py::scan_runs`, `reconcile/engine.py`, and TUI optimizations (PERF-04, PERF-06, PERF-08): handled in sibling child IPD `6i97se`.

## Scope check

- Over-scope: none. Every file in `Scope-Paths` directly implements or tests PERF-01, PERF-03, PERF-05, or PERF-07.
- Under-scope: none. All five execution steps map cleanly to testable runtime outcomes and benchmark scenarios.

## Required tests / validation

- Targeted unit tests: `pytest tests/test_package_resolution.py tests/test_package_transitive.py tests/test_package_lifecycle.py tests/test_config.py tests/test_api.py tests/test_events.py tests/test_file_registration.py tests/test_resources.py`
- Benchmark verification: `python3 benchmarks/scaling_bench.py --quick` comparing `inactive_hot_path (annotate)`, `file_io (open)`, and `file_io (register_input)` against baseline, plus timing `packages._build_distribution_index` on the ambient Python environment.

## Spec / documentation sync

N/A with reason: internal implementation optimizations preserve all documented public APIs, manifest schemas, and config contracts; `docs/performance.md` benchmark snapshots are refreshed only when a maintainer runs the full multi-pass benchmark harness.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output of `pytest tests/test_package_resolution.py tests/test_package_transitive.py tests/test_package_lifecycle.py` (all passing) AND pasted timing output from invoking `pubrun.capture.packages._build_distribution_index` (in `imported-only` and `full-environment` modes) showing >3x reduction from the 369.69 ms ambient baseline while returning identical package names, versions, and `Requires-Dist` entries.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted output of `pytest tests/test_config.py tests/test_api.py tests/test_edge_cases.py` (all passing, including `test_inactive_policy_cache_invalidates_on_ancestor_config_change`) AND pasted output of `python3 benchmarks/scaling_bench.py --quick --only inactive_hot_path` showing `annotate` latency materially reduced from the 129.42 us/call baseline.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output of `pytest tests/test_events.py` (all passing, including `NaN`/`Inf` sanitization and non-serializable payload warning tests) AND pasted microbenchmark output comparing `EventStream.emit` serialization throughput on 10,000 finite records against the 109.57 ms baseline.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted output of `pytest tests/test_file_registration.py` (all passing, including regular-file, symlink, broken-symlink, and `pubrun.open` tests) AND pasted output of `python3 benchmarks/scaling_bench.py --quick --only file_io` showing reduced `register_input` / `open` latency and confirmed single `lstat` (zero extra `os.stat`) on non-symlink files.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted output of `pytest tests/test_resources.py` (all passing, including `scope="tree"` RSS and CPU sampling tests) verifying single-pass Linux tree traversal in `ResourceWatcher` and preserved `_get_tree_rss_linux`/`_get_tree_cpu_jiffies_linux` behavior.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Requires explicit human approval (`- Status: approved`) before execution. Follow `AGENTS.md`: commit only listed `Scope-Paths` via `aw commit`, paste real runner output for every `V-*` item, move this plan to `.aw/records/plans/executed/` as a post-gate lifecycle transaction, and never tag or push without explicit human instruction.
