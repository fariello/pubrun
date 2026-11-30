# IPD: Accelerate startup package indexing and runtime hot paths

- Date: 2026-11-28
- Kind: child
- Concern: performance
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/capture/packages.py, src/pubrun/core.py, src/pubrun/events.py, src/pubrun/capture/file_io.py, src/pubrun/capture/resources.py, tests/test_package_resolution.py, tests/test_config.py, tests/test_events.py, tests/test_file_registration.py, tests/test_resources.py, tests/conftest.py
- Item-Dependencies: none
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: complex
- Work-Kind: chore
- Priority: high
- Set: a1128-perf
- Order: 1
- Highest E allocated: 05
- Author: Antigravity
- Id: 8uh9hj
- Approval: 2026-11-30, recorded via aw ipd set: status set to approved

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-015..PR-020
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001..PR-014
- 2026-11-28 /assess performance (Antigravity): assessed; proposed 4 performance fixes (PERF-01, PERF-03, PERF-05, PERF-07) in 5 execution steps.

## Goal

Cut the time `pubrun` spends at startup and on frequently called runtime paths, without changing any output, manifest field, or configuration rule:

1. Build the installed-package index (`packages._build_distribution_index`) from the header block of each `METADATA` file instead of a full `email` parse of the whole file, and compute each distribution's top-level import names only when a caller reads them.
2. Make the no-active-run configuration check (`core._inactive_policy`, called by every inactive `pubrun.annotate()` and `pubrun.phase()`) cheaper by replacing the `pathlib` ancestor walk in its cache signature with a string-and-`os.stat` probe that sees the same files.
3. Serialize ordinary event records in `EventStream.emit` with one strict JSON encode, and use the existing sanitizer only for records that need it.
4. Stop re-validating the `[capture.file_io]` configuration on every file registration, and stop calling `os.stat` a second time when `os.lstat` already showed a path is not a symlink.
5. Walk the Linux process tree once per resource sample instead of twice when `[resources] scope = "tree"`.

```mermaid
flowchart TD
    S["import pubrun / runtime call"] --> P["E-01 packages._build_distribution_index: header-only METADATA, lazy top_levels"]
    S --> A["E-02 core._inactive_policy: string/os.stat probe signature"]
    S --> E["E-03 events.EventStream.emit: shallow-record strict encode, sanitizer fallback"]
    S --> F["E-04 file_io: cached resolved config, lstat reuse for non-symlinks"]
    S --> R["E-05 resources: one child-PID walk per tree sample"]
    P --> O["Unchanged manifest, events.jsonl, and config behavior"]
    A --> O
    E --> O
    F --> O
    R --> O
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check. Accepted execution states: blocked, failed, pending, performed; terminal gate demands `performed`.

Sibling overlap rule (applies to every item): other pending plans edit the same modules.

- `8g5pa9` (Set `a1128-edge`) E-03 adds a `RecursionError` guard to `EventStream.emit` in `src/pubrun/events.py`.
- `ohej4n` (Set `a1128-bugs`) edits `hash_file_checked` and `_inspect_local_target` in `src/pubrun/capture/file_io.py` and also edits `src/pubrun/capture/resources.py`.
- `kvwplo` changes the `-1` failure return of the Linux tree helpers in `src/pubrun/capture/resources.py`.
- `piuxhc`, `hs7ist` (E-06), `skc8er`, `1vjfcg`, and `u658v4` edit `src/pubrun/capture/file_io.py`; `7et7z8`, `mcm1er`, and `u658v4` edit `src/pubrun/capture/resources.py`.
- `cs3zg3`, `ycln5u`, `vyqd2t`, and `ogpfbh` edit `src/pubrun/config.py`. This plan does not edit `config.py`; E-02 mirrors its walk inside `core.py`.

Before you edit a function, read the current code. If a sibling already changed the same lines, merge with its change instead of overwriting it, and keep both behaviors and both sets of tests.

Behavior rule (applies to every item): every change is a pure speedup. Manifest records, `events.jsonl` lines, warning text, and configuration results must be identical before and after. Do not remove or rename any function that a test imports or monkeypatches; the items below name those functions.

### Task group 1: Startup package indexing (PERF-01)

- [ ] E-01 Parse only the `METADATA` header block in `_build_distribution_index` and compute `top_levels` lazily, in `src/pubrun/capture/packages.py`, with behavioral tests in `tests/test_package_resolution.py`
  - Depends on: none
  - Header-only parsing: when `type(dist).metadata is importlib.metadata.Distribution.metadata` (the distribution does not override the `metadata` property), read metadata through a private header-only `importlib.metadata.Distribution` subclass that wraps `dist`. Implement both `read_text(self, filename)` and `locate_file(self, path)` (delegating `locate_file` to `dist.locate_file(path)`) so the subclass satisfies the abstract base class on Python 3.8 through 3.11 and `mypy` stubs. For `METADATA`, `PKG-INFO`, and `""` (single-file `.egg-info`), cut `dist.read_text(name)` at the first blank line (regex `\n\r?\n`) by slicing to `match.start() + 1` (keeping the trailing `\n`) so a leading blank line (`\n\nName: ...`) stays truthy and does not fall through to `PKG-INFO` or `""` inside `Distribution.metadata`; pass every other filename through unchanged. Call the inherited `metadata` property on that wrapper so the standard library still parses headers, folded continuation lines, and encodings. Any distribution that overrides `metadata`, or any exception from the wrapper, falls back to the current `dist.metadata` read with the current error handling.
  - Preserve: the existing `has_get_all` branch, `Requires-Dist` absent giving `()` for `.dist-info` and `None` otherwise, the version fallback, and the `missing_metadata` error records. Read `METADATA` at most once per distribution, so `tests/test_package_resolution.py::_CountingPathDistribution` (which overrides `metadata` and `read_text` and asserts `sum(metadata_reads.values()) == 8`) still passes.
  - Lazy top levels: stop calling `_extract_top_levels` for every distribution during the index build. Compute `_DistInfo.top_levels` (catching exceptions and returning `()` safely), `_DistributionIndex.module_to_dists`, and `_DistributionIndex.error_by_module` on first access and cache them, guarded by a dedicated per-index lock (never acquire the non-reentrant module-level `_CACHE_LOCK` inside both `_DistributionIndex` and `_DistInfo.top_levels`, which would deadlock). Retain all non-deduplicated `_DistInfo` objects built during `_build_distribution_index` (not only `by_normalized_name.values()`, because `setdefault` drops duplicate normalized names that `module_to_dists` keeps) and all `(dist_obj, err_entry)` error pairs on `_DistributionIndex` so lazy construction of `module_to_dists` and `error_by_module` matches eager construction. Keep `metadata_errors` and `error_by_dist_name` eagerly populated during `_build_distribution_index` so `full-environment` and `top-level-installed` modes observe them without triggering `_extract_top_levels`. Do not gate this by package mode: the index is cached by environment fingerprint and shared across modes, and the default mode `imported-only` reads the mapping.
  - Tests: add tests that build `.dist-info` fixtures with `_write_dist` and assert identical `name`, `version`, `requires`, and `top_levels` for: a long README body after the headers, a folded `Requires-Dist`, carriage-return line-feed (`CRLF`) line endings, a leading blank line (`\n\nName: ...`) with a sibling `PKG-INFO` file present, a header line without a colon, a distribution whose class overrides `metadata`, a missing `Name` header, and two shadowed distributions sharing the same normalized name across two site directories.
  - Expected outcome: `_build_distribution_index` returns the same names, versions, requirements, module mapping, and errors as before for every distribution, and its median wall time on the ambient environment is at least 25 percent lower than the pre-change median measured in the same session.
  - Execution state: pending

### Task group 2: Inactive hot-path policy caching (PERF-03)

- [ ] E-02 Replace the `pathlib` walk in the `_inactive_policy` cache signature with a string and `os.stat` probe, in `src/pubrun/core.py`, with invalidation tests in `tests/test_config.py`
  - Depends on: none
  - Details: `_inactive_policy` currently calls `config.find_local_config_dir(cwd)` on every call to build its cache signature. Add a private helper in `core.py` that walks the same ancestors with `os.path` strings and `os.stat`, and returns a tuple of `(candidate path, stat identity or None)` probes plus the stop reason. Use this fast probe only when `_config.find_local_config_dir` is the unmodified `pubrun.config.find_local_config_dir` (checking `__module__` and `__qualname__` so `core.py` does not import `pubrun.config` at module import time); otherwise fall back to calling `find_local(cwd)` as today so callers or tests that monkeypatch `config.find_local_config_dir` still drive `_inactive_policy`. Keep calling `Path.cwd()` and `_config._safe_home_dir()` (which wraps `Path.home()`), so the tests that monkeypatch `Path.cwd` (`tests/test_config.py::TestConfigPrecedence.test_inactive_policy_cache_invalidates_on_ancestor_config_change`, `tests/test_edge_cases.py::TestEdgeCases.test_deleted_cwd_degrades_safely_in_config_and_inactive_policy`) and `Path.home` still drive it.
  - Preserve the walk and load rules from `src/pubrun/config.py::find_local_config_dir` and `src/pubrun/config.py::_load_local_config_from_dir`: `_MAX_CONFIG_WALK_STEPS` (64), `PUBRUN_NO_CONFIG_WALK` (checking only the starting directory when truthy, without needing an `initial_dev` stat), the `st_dev` filesystem boundary and POSIX world-writable (`S_IWOTH`) stop for `step > 0` only, the exclusion of the home directory and the global `.config` directory for `.config/pubrun/config.toml`, and the `.git` stop (for both a `.git` directory and a worktree `.git` file). Require `stat.S_ISREG(st.st_mode)` to treat `.pubrun.toml` or `.config/pubrun/config.toml` as a matching config file (matching `Path.is_file()` so a directory named `.pubrun.toml` does not stop the walk). When a directory matches, record the stat identities of BOTH `.pubrun.toml` and (when allowed) `.config/pubrun/config.toml` in that matched directory before stopping, so editing `.config/pubrun/config.toml` while `.pubrun.toml` exists still invalidates the cache. Do not edit `src/pubrun/config.py`. On a cache miss, keep resolving the policy through the existing config path.
  - If you add a module-level memo, add its reset to the autouse fixture in `tests/conftest.py` next to `_INACTIVE_POLICY_CACHE`, `_USER_CONFIG_PATH_MEMO`, and `_LOCAL_CONFIG_PATHS_MEMO`.
  - Tests: add tests that assert `_inactive_policy()` changes on the next call after creating, editing, and deleting `.pubrun.toml` in the working directory and in an ancestor, after creating or editing `.config/pubrun/config.toml` in a directory that already contains `.pubrun.toml`, after a `.git` directory or file appears between them, after an ancestor becomes world-writable, after `PUBRUN_NO_CONFIG_WALK` is set, when a directory named `.pubrun.toml` exists in the working directory while an ancestor has a regular `.pubrun.toml`, and when `config.find_local_config_dir` is monkeypatched.
  - Expected outcome: every existing and new `_inactive_policy` test passes, and the median `inactive_hot_path` `annotate` time from `benchmarks/scaling_bench.py --quick` is at least 30 percent lower than the pre-change median measured in the same session.
  - Execution state: pending

### Task group 3: Runtime event stream and file provenance hot paths (PERF-05)

- [ ] E-03 Add a guarded strict-encoder fast path to `EventStream.emit` in `src/pubrun/events.py`, with tests in `tests/test_events.py`
  - Depends on: none
  - Details: add a module-level `json.JSONEncoder(allow_nan=False)` instance. In `emit`, use it only when the record is shallow: `event_type` and `name` are not containers (`dict`, `list`, or `tuple`), `payload` is `None` or a `dict`, and no `dict`, `list`, or `tuple` value inside `payload` contains another `dict`, `list`, or `tuple`. Otherwise, or when the encode raises `ValueError` (NaN, infinity, or a non-finite float dict key), use the current `json.dumps(_sanitize_json_value(record), allow_nan=False)` path. Keep the current `except` handler (currently `(TypeError, ValueError, OverflowError)`, or including `RecursionError` if sibling `8g5pa9` E-03 has already landed) and its warning and drop behavior.
  - Why the guard: an unguarded encoder writes payloads nested thousands of levels deep that `_sanitize_json_value` rejects today, and `src/pubrun/bundle/redact.py::redact_events_jsonl_for_bundle` then fails on them with `RecursionError`. The shallow check keeps today's sanitizer path for every deep or non-dict payload.
  - Tests: assert byte-identical `events.jsonl` lines from the fast path and the sanitizer path for a shallow record with strings, ints, finite floats, `None`, and booleans; assert that NaN and infinity become `null`; assert that a circular payload still logs `Circular reference detected` and is dropped; assert that a non-dict `payload` (for example a nested list) falls back cleanly without raising `AttributeError`; and assert that a payload nested 2000 levels deep writes zero lines to `events.jsonl` and preserves the sanitizer-path outcome (raising `RecursionError` before `8g5pa9` E-03 lands, or logging the drop warning if `8g5pa9` E-03 has already landed).
  - Expected outcome: `events.jsonl` content is identical to the current output for every record, and the median time to emit 10,000 shallow records is at least 30 percent lower than the pre-change median measured in the same session.
  - Execution state: pending

- [ ] E-04 Cache the resolved `[capture.file_io]` config per run and reuse `os.lstat` for non-symlinks in `src/pubrun/capture/file_io.py`, with regression tests in `tests/test_file_registration.py`
  - Depends on: none
  - Config cache: in `resolve_file_io_config`, cache one immutable tuple `(raw, tuple(raw.items()), resolved)` on the run instance (atomic attribute swap so concurrent readers always observe a consistent triple) holding a reference to the raw section dictionary returned by `_raw_file_io_config`. Reuse the cached result only when the raw dictionary is the same object (`is`) and its `tuple(raw.items())` snapshot compares equal; do not key on `id()`, which can be reused after garbage collection. Fall back to resolving every time when the run is `None` or cannot store the attribute. Invalid values must still log their warning the first time they are resolved, so `tests/test_sample_hash.py` and `tests/test_file_io_provenance.py` warning tests still pass. Always return a shallow copy (`dict(resolved)`) so no caller can mutate the cached dictionary.
  - Stat reuse: in `hash_file_checked`, `sample_hash_file_checked`, and `_inspect_local_target`, set `st = lst` when `os.lstat` showed the path is not a symlink, and call `os.stat` only for symlinks. Keep the `FileNotFoundError` branch that reports `broken symlink` for symlinks.
  - Tests: add tests that count `os.stat` calls (wrapping the real function) and assert: zero `os.stat` calls for a regular file via `register_input` at `level="stat"` and `level="hash"`, and directly via `hash_file_checked` and `sample_hash_file_checked`; one `os.stat` call for a symlink at `level="stat"` and directly via `hash_file_checked` and `sample_hash_file_checked` (two via `register_input` at `level="hash"`, one in `_inspect_local_target` and one in `hash_file_checked`); and the same manifest records as before for a regular file, a symlink, a broken symlink, and a directory. Add tests that change `[capture.file_io]` mid-run, once by replacing `run.config` (as `src/pubrun/tracker.py::Run._merge_and_migrate` does when `pubrun.start(...)` merges overrides into an active run) and once by editing the raw section dictionary in place, and assert that the next registration uses the new value, and that mutating the dict returned by `resolve_file_io_config` does not poison subsequent calls. Existing tests that patch both `os.stat` and `os.lstat` (`tests/test_file_registration.py::test_name_level_skips_stat_and_omits_size_bytes`, `tests/test_file_io_provenance.py`) must pass unchanged.
  - Expected outcome: registration records are identical, and the median `file_io` `register_input` time from `benchmarks/scaling_bench.py --quick` is lower than the pre-change median measured in the same session.
  - Execution state: pending

### Task group 4: Resource watcher tree polling (PERF-07)

- [ ] E-05 Walk the Linux child-PID tree once per sample in `src/pubrun/capture/resources.py`, with tests in `tests/test_resources.py`
  - Depends on: none
  - Details: read `SC_PAGE_SIZE` once per `_get_tree_rss_linux` call instead of once per process ID (`PID`), inside the existing `try` (Windows `os.sysconf` is missing, so do not read it at import). Add a private helper (calling `_get_linux_child_pids` so tests patching `_get_linux_child_pids`, such as `tests/test_runtime_safety.py`, still drive it) to collect the root and descendant PIDs in one walk. Give `_poll_tree_rss`, `_poll_tree_cpu`, `_get_tree_rss_linux`, and `_get_tree_cpu_jiffies_linux` an optional keyword argument (for example `tree_pids: Optional[Sequence[int]] = None`) while keeping all of them callable with no arguments. In `ResourceWatcher._update_metrics`, when `self._scope == "tree"` on Linux, check whether `self._poll_tree_rss` and `self._poll_tree_cpu` are still the unmodified default methods (comparing `getattr(bound_method, "__func__", None)` against the class's original function handles both class-level patches in `tests/test_new_features.py::TestResourceWatcherTreeScope.test_tree_scope_manifest_fields` and instance-level lambdas in `tests/test_exec_foundation.py`). Collect the tree PIDs once only when at least one of those methods is unmodified, and pass `tree_pids` only to unmodified methods (calling any patched method with no arguments). Inside `_poll_tree_rss` and `_poll_tree_cpu`, pass `tree_pids` to `_get_tree_rss_linux` and `_get_tree_cpu_jiffies_linux` only when the module global is still the unmodified default function, so zero-argument lambda patches in `tests/test_capture.py` and `tests/test_env_capture.py` continue to work.
  - Tests: add a test with a mocked `/proc` tree that counts reads of `/proc/<pid>/task/*/children` during one `scope="tree"` sample and asserts one walk, and that the resident set size (`RSS`) and CPU values equal those from the two separate helpers.
  - Expected outcome: one child-PID walk per tree sample on Linux, identical RSS and CPU values, and no change for `scope="process"` (the default) or non-Linux platforms.
  - Execution state: pending

## Project conventions discovered (Step 0)

- The core package supports Python 3.8 and later (`pyproject.toml`: `requires-python = ">=3.8"`) and has one conditional dependency, `tomli>=1.1.0; python_version < '3.11'`. Do not add dependencies; use only the standard library.
- `docs/performance.md` records benchmark results from `benchmarks/scaling_bench.py` and `benchmarks/package_capture_bench.py`, including the earlier inactive-policy cache change. Its numbers are refreshed only by a maintainer running the full benchmark harness.
- `benchmarks/scaling_bench.py` accepts `--quick`, `--workdir`, and `--json-out` (no `--only` flag at this plan's base). Its `inactive_hot_path` row times inactive `annotate` and `print`; its `file_io` row times `open` and `register_input`.
- `tests/conftest.py` resets the module-level config memos before each test; a new memo must be added there.
- CI runs `pytest tests/ -v -p randomly`, `mypy`, `mypy --platform win32`, and `mypy --platform darwin` on 3 operating systems and Python 3.8 through 3.14 (`AGENTS.md` matrix-validation discipline).
- Tests must exercise behavior and outputs; no test may read source code or pin code structure (`AGENTS.md`).

## Findings

The assessment measured these at commit `43ca5b7f503e` on the author's machine. The review re-measured some of them at `aa58f60` on a different machine (CPython 3.14, 215 to 217 distributions); both sets are listed because the E-item targets are relative to a same-session baseline, not to these numbers.

| ID | Severity | Remediation Risk | Symbol / Location | Measurement |
|---|---|---|---|---|
| PERF-01 | High | Low-Medium | `src/pubrun/capture/packages.py::_build_distribution_index` | Author: 369.69 ms for 217 distributions, 69 percent in `dist.metadata` (full `email.feedparser` parse including README bodies) and 18 percent in `_extract_top_levels`. Review: 128 ms median index build; `dist.metadata` 82 ms versus 49 ms for a header-only `Distribution` wrapper, with 0 of 217 mismatches. |
| PERF-03 | High | Low | `src/pubrun/core.py::_inactive_policy` | Author: 129.42 us per inactive `annotate` in `scaling_bench.py --quick`. Review: policy check 129 to 142 us at depth 1 and 453 us at 8 levels deep; a string/`os.stat` probe of the same files took 18 us and 99 us. |
| PERF-05 | Medium | Low | `src/pubrun/events.py::EventStream.emit`; `src/pubrun/capture/file_io.py` (`resolve_file_io_config`, `hash_file_checked`, `sample_hash_file_checked`, `_inspect_local_target`) | Author: sanitizer plus `json.dumps` 109.57 ms per 10,000 events versus 39.32 ms with a strict encoder. Review: guarded fast path 7.7 us versus 21.1 us per record with identical output; `resolve_file_io_config` 3.0 us per call; each non-symlink registration issues both `os.lstat` and `os.stat` (about 2.9 us each). |
| PERF-07 | Low | Low | `src/pubrun/capture/resources.py` (`_get_tree_rss_linux`, `_get_tree_cpu_jiffies_linux`, `ResourceWatcher._update_metrics`) | Review: with 8 children, two walks took 1311 us versus 840 us with one walk, once per sample. The default is `scope = "process"` and `sample_interval_seconds = 15`, so the gain applies only to tree scope. |

## Proposed changes (ordered, validatable)

1. `src/pubrun/capture/packages.py` (E-01): header-only metadata through a `Distribution` wrapper, with full-parse fallback, and lazy `top_levels` and module mapping. Tests in `tests/test_package_resolution.py`.
2. `src/pubrun/core.py` (E-02): string/`os.stat` probe tuple as the `_inactive_policy` cache signature. Tests in `tests/test_config.py`; memo reset in `tests/conftest.py` if a memo is added.
3. `src/pubrun/events.py` (E-03): strict-encoder fast path for shallow records, sanitizer path otherwise. Tests in `tests/test_events.py`.
4. `src/pubrun/capture/file_io.py` (E-04): per-run cache of the resolved config validated against the raw section, and `st = lst` for non-symlinks. Tests in `tests/test_file_registration.py`.
5. `src/pubrun/capture/resources.py` (E-05): one child-PID walk per tree sample and one page-size read per call. Tests in `tests/test_resources.py`.

## Deferred / out of scope (with reason)

- Bundle redaction and share-safety regex speedups (PERF-02, PERF-09) and the `--only` row filter for `benchmarks/scaling_bench.py` are owned by sibling `d30p1u`. This plan's V-items run the whole `--quick` sweep instead of depending on that flag.
  - Carrier: d30p1u
- CLI cold start, `status.py::scan_runs`, `reconcile/engine.py`, and TUI speedups (PERF-04, PERF-06, PERF-08), plus the combined Set benchmark sweep, are owned by sibling `6i97se`.
  - Carrier: 6i97se
- Dropping deep event payloads with a warning instead of raising `RecursionError` to host code is owned by sibling `8g5pa9` E-03. E-03 here only keeps today's behavior for deep payloads.
  - Carrier: 8g5pa9
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-edge-01-8g5pa9-harden-runtime-lifecycle-signals-events-and-exec-wrapper-edg.ipd.md
- The `-1` failure return of the Linux tree helpers is changed by sibling `kvwplo`. E-05 keeps whatever return contract is current when it runs.
  - Carrier: kvwplo
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-edge-03-kvwplo-harden-console-resource-polling-liveness-hardware-and-filesy.ipd.md
- Fixing hashing and byte counting in `hash_file_checked` and `_inspect_local_target` (`BUG-09`, `BUG-13`) is owned by sibling `ohej4n`.
  - Carrier: ohej4n
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-02-ohej4n-fix-capture-file-i-o-signals-console-and-platform-bugs.ipd.md
- Open-file identity checks between `lstat`, `stat`, and `open` (the deferred time-of-check race) stay with `skc8er`. E-04 removes one `stat` call but does not change the race handling.
  - Carrier: skc8er
- Further `file_io` registration changes by sibling `piuxhc`.
  - Carrier: piuxhc
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-edge-02-piuxhc-harden-capture-redaction-file-provenance-dir-fingerprint-and.ipd.md
- Refreshing the numbers in `docs/performance.md`.
  - Carrier-Declined: the file is refreshed only when a maintainer runs the full multi-pass harness; the V-items record same-session before and after numbers in this plan instead.

## Scope check

- Over-scope: none.
- Under-scope: none after review. The review added `tests/test_events.py`, `tests/test_resources.py`, and `tests/conftest.py` to Scope-Paths because E-03, E-05, and E-02 put tests or memo resets there. Other suites listed below are run, not edited.

## Required tests / validation

- Baseline first: before editing any file, run `python3 benchmarks/scaling_bench.py --quick --json-out /tmp/8uh9hj-before.json`, the index-parity and build-timing script in V-01, and the 10,000-emit timing script in V-03, and keep their outputs for the V-items.
- Targeted suites: `python -m pytest tests/test_package_resolution.py tests/test_package_transitive.py tests/test_package_lifecycle.py tests/test_package_benchmark.py tests/test_config.py tests/test_config_boot.py tests/test_edge_cases.py tests/test_api.py tests/test_events.py tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_sample_hash.py tests/test_resources.py tests/test_capture.py tests/test_env_capture.py tests/test_new_features.py tests/test_runtime_safety.py tests/test_platform_type_guards.py tests/test_capture_engine_bugs.py tests/test_exec_foundation.py -v`.
- Full suite: `python -m pytest tests/ -v -p randomly`, as CI runs it.
- Type checks: `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
- CI matrix: this change touches capture-engine behavior that varies by platform (`resources.py`, `file_io.py` symlink handling). The executor does not push. After the maintainer pushes, confirm the 3-OS by Python 3.8 to 3.14 matrix is green; until then, record in V-05 that the matrix check is outstanding.

## Spec / documentation sync

N/A. These are internal speedups. No public API, manifest field, event format, or configuration key changes, and no approved spec describes these internals. `docs/performance.md` is not updated by this plan (see Deferred).

## Open questions

None. The review resolved its questions from repository evidence. The decisions are recorded in the review record `.aw/records/reviews/20261128-a1128-perf-01-8uh9hj-accelerate-startup-package-indexing-and-runtime-hot-paths.review.md`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands `pass`. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: paste `python -m pytest tests/test_package_resolution.py tests/test_package_transitive.py tests/test_package_lifecycle.py tests/test_package_benchmark.py -v` output in which the new header-parsing, leading-blank-line, shadowed-distribution, and `_CountingPathDistribution` tests pass. Paste the output, before and after the change, of a script that calls `pubrun.capture.packages._build_distribution_index(pubrun.capture.packages._environment_fingerprint())`, dumps `(name, version, requires, top_levels)` for every `by_normalized_name` entry plus the sorted `module_to_dists` mapping (`module -> [d.normalized_name ...]`), `error_by_module` mapping (`module -> [e["reason"] ...]`), and `metadata_errors` reasons as JSON, and prints its sha256 digest and the median of 5 build times; the two digests must be equal and the after median at least 25 percent lower (code path: `_build_distribution_index`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: paste `python -m pytest tests/test_config.py tests/test_config_boot.py tests/test_edge_cases.py tests/test_api.py -v` output in which `test_inactive_policy_cache_invalidates_on_ancestor_config_change`, `test_deleted_cwd_degrades_safely_in_config_and_inactive_policy`, and the new invalidation tests (including dual-file `.pubrun.toml` + `.config/pubrun/config.toml`, directory named `.pubrun.toml`, and monkeypatched `find_local_config_dir`) pass. Paste the `inactive_hot_path` row of `python3 benchmarks/scaling_bench.py --quick` before and after, with the after `annotate` median at least 30 percent lower (code path: `core.annotate` with no active run calling `_inactive_policy`).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: paste `python -m pytest tests/test_events.py tests/test_edge_cases.py -v` output in which the new byte-identity, NaN, cycle, non-dict payload fallback, and 2000-level deep-payload tests (zero lines written and sanitizer-path behavior preserved) and `test_strict_json_sanitization_and_cycles_in_events_and_writer` pass. Paste the before and after output of a script that times 10,000 `EventStream.emit` calls with a shallow record into a temporary file, with the after median at least 30 percent lower (code path: `EventStream.emit`).
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: paste `python -m pytest tests/test_file_registration.py tests/test_file_io_provenance.py tests/test_sample_hash.py -v` output in which the new stat-count tests (covering `register_input`, `hash_file_checked`, and `sample_hash_file_checked`), symlink, broken-symlink, directory, returned-dict mutation safety, and mid-run config-change tests pass. Paste the `file_io` row of `python3 benchmarks/scaling_bench.py --quick` before and after, with a lower after `register_input` median (code path: `pubrun.register_input` calling `_inspect_local_target` and `resolve_file_io_config`).
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: paste `python -m pytest tests/test_resources.py tests/test_capture.py tests/test_env_capture.py tests/test_new_features.py tests/test_runtime_safety.py tests/test_platform_type_guards.py tests/test_capture_engine_bugs.py tests/test_exec_foundation.py -v` output in which the new single-walk test and existing monkeypatch tests (`test_new_features.py`, `test_exec_foundation.py`, `test_capture.py`, `test_env_capture.py`, `test_runtime_safety.py`) pass. Paste the summary line of `python -m pytest tests/ -v -p randomly` and the output of `mypy`, `mypy --platform win32`, and `mypy --platform darwin`, each with zero failures or errors. State that the CI matrix check is outstanding until the maintainer pushes.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves, `- Status: approved`):

1. **Open questions gate:** all open questions are resolved (there are none). This plan has no prerequisite plans. Sibling `6i97se` depends on this plan, and orchestrator `9ptewu` waits for it. Apply the sibling overlap rule in the checklist.
2. **Scope fence:** the declared scope is the paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path (for example `tests/conftest.py` when E-02 adds no memo) with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual runner output in every `V-*` `Observed evidence:` field, including the before and after benchmark numbers. Never claim that tests, type checks, or speedups passed without running them. If a speedup target is missed while parity holds, record the measured numbers and mark that V-item `failed` rather than relaxing the target.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit 8uh9hj -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize 8uh9hj`.
