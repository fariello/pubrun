# IPD: Document Windows process-tree RSS and CPU sampling

- Date: 2026-11-30
- Kind: child
- Concern: After child `q5wb9o`, a Windows run with `[capture.resources].scope = "tree"` records tree RSS and tree CPU. Several documents still say that Windows records no tree values, that tree CPU is Linux-only, or that Windows falls back to process scope. Users reading them would not know that the values now exist on Windows.
- Scope: Update every statement about tree-scope platform support in `README.md`, `docs/configuration.md`, `docs/functional_spec.md`, `docs/manifest.md`, `docs/cli.md`, `docs/architecture.md`, and the `scope` comment in `src/pubrun/resources/default.toml`, and add a `CHANGELOG.md` entry. Keep every statement about the Windows limits that this Set does not remove.
- Scope-Paths: README.md, docs/configuration.md, docs/functional_spec.md, docs/manifest.md, docs/cli.md, docs/architecture.md, src/pubrun/resources/default.toml, CHANGELOG.md
- Item-Dependencies: executed:q5wb9o
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: feature
- Priority: low
- From-Backlog: nifmdx
- Set: win-tree
- Order: 3
- Highest E allocated: 04
- Author: Claude Opus 5.5
- Id: 20ickl

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 20ickl verified (set win-tree, attempt 1).
- 2026-12-01 approved (aw set): status set to approved
- 2026-12-01 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-004
- 2026-12-01 draft (Claude Opus 5.5): created.

## Goal

Make the documentation state the Resident Set Size (RSS) and Central Processing Unit (CPU) platform support that the code on disk has after child `q5wb9o`:

| Platform | Tree RSS | Tree CPU |
|---|---|---|
| Linux | measured (`/proc` walk) | measured (`/proc/<pid>/stat` CPU-time deltas) |
| macOS | measured (`ps -eo pid,ppid,rss`) | not measured |
| Windows | measured (Toolhelp32 snapshot and summed working sets) | measured (summed `GetProcessTimes` kernel and user time deltas) |

On every platform, a descendant whose parent exits before a sample is not counted. The `README.md` Windows support note keeps its other limits: no `uid` or `gid`, shell-string parsing for `os.system`, no system memory, load average, node iowait, or `io_counters`, no `SIGHUP`, `SIGPIPE`, `SIGUSR1`, or `SIGUSR2`, and no parent-directory `fsync` for `artifact_durability = "strict"`.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: User-facing support statements

- [x] E-01 Update `README.md` and `docs/configuration.md`.
  - `README.md`, the paragraph that starts with `> **Windows support**`: replace the sentence "Process-tree memory is not measured (only the main process is sampled)." with a sentence saying that `scope = "tree"` measures process-tree memory and CPU on Windows from a Toolhelp32 process snapshot. Keep every other sentence of the paragraph unchanged.
  - `docs/configuration.md`, the `scope` row of the `[capture.resources]` table: say that on Linux, macOS, and Windows `scope = "tree"` adds tree RSS, and that on Linux and Windows it also adds tree CPU. Replace "Windows records no tree values." with a sentence saying that macOS records no tree CPU. Keep the field names and the main-process CPU sentence unchanged.
  - Write no em or en dashes in new text; `AGENTS.md` forbids them in user-facing prose.
  - Depends on: none
  - Expected outcome: Neither file says that Windows has no tree values, and the other Windows limits in `README.md` are unchanged.
  - Execution state: performed

- [x] E-02 Update `docs/functional_spec.md`, `docs/manifest.md`, `docs/cli.md`, and `docs/architecture.md`.
  - `docs/functional_spec.md#16.2 Configuration`, the `scope` bullet: replace "(Windows falls back to process) and sums tree CPU on Linux only" with wording that says tree RSS is summed on Linux, macOS, and Windows and tree CPU on Linux and Windows.
  - `docs/functional_spec.md#16.3 Platform Support`: replace the Windows "RSS Source (tree)" cell "Not yet implemented (falls back to process)" with "`CreateToolhelp32Snapshot` parent walk with a creation-time guard, summing `WorkingSetSize` (`_sample_tree_windows`)". Change "Tree CPU (`_poll_tree_cpu`) is Linux-only" so that it names the Linux source and the Windows source (summed `GetProcessTimes` kernel and user time).
  - `docs/functional_spec.md#16.4 Output`: change "(Linux-only, `% of one core`, `null` where unmeasured)" to "(Linux and Windows, `% of one core`, `null` where unmeasured)".
  - `docs/manifest.md`, the `peak_tree_cpu_percent` row of the `resources` table: change "Linux-only" to "Linux and Windows".
  - `docs/cli.md`, the `pubrun res` description: change "Tree CPU is Linux-only; where unmeasured it is omitted." to say that tree CPU is measured on Linux and Windows and is omitted where unmeasured.
  - `docs/architecture.md#21. System Components`, the `Resource Tree Walker` bullet: add `_sample_tree_windows` to the list of tree helpers.
  - Write no em or en dashes in new text (`AGENTS.md#Agent execution contract`).
  - Depends on: none
  - Expected outcome: Each listed statement matches the table in the Goal section.
  - Execution state: performed

### Task group 2: Shipped comment and changelog

- [x] E-03 Update the `scope` comment in `src/pubrun/resources/default.toml` and add a `CHANGELOG.md` entry.
  - `src/pubrun/resources/default.toml`, the comment above `scope = "process"`: say that tree mode samples process-tree RSS on Linux, macOS, and Windows and process-tree CPU on Linux and Windows, and that macOS keeps process CPU. Remove "Windows falls back to process scope". Do not change any key or value. Do not write the text "Affects memory only", which `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active` forbids.
  - `CHANGELOG.md`, `## [Unreleased]`, `### Added`: add one bullet that says `[capture.resources].scope = "tree"` now records `peak_tree_rss_bytes`, `end_tree_rss_bytes`, `peak_tree_cpu_percent`, and the per-sample `tree_rss_bytes` and `tree_cpu_percent` on Windows, for `pubrun.start()` and `pubrun exec`, using a standard-library Toolhelp32 snapshot, and that a descendant whose parent exits is not counted. Use no em or en dashes.
  - Depends on: none
  - Expected outcome: `pubrun show default config` prints the new comment, and `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active` passes.
  - Execution state: performed

### Task group 3: Whole-Set check

- [x] E-04 Check the documentation against the code and run the whole-Set validation.
  - Run ``grep -rn -i -E 'windows records no tree|falls back to process|process-tree memory is not measured|tree cpu is linux-only|is linux-only and computes|on linux only|linux-only\)|linux-only, `%' README.md docs/ src/pubrun/resources/default.toml`` and fix every match in scope. Before this Set, the command matched nine lines: `README.md` (Windows support note), `docs/configuration.md` (`scope` row), `docs/manifest.md` (`peak_tree_cpu_percent` row), `docs/cli.md` (tree CPU sentence), `docs/functional_spec.md` (sections 16.2, 16.3 table, 16.3 tree CPU sentence, and 16.4), and `src/pubrun/resources/default.toml` (`scope` comment). After E-01 to E-03 the command must print nothing.
  - Confirm that no added line across the eight `- Scope-Paths:` files contains an em or en dash (`python3 -c "import subprocess; diff = subprocess.check_output(['git', 'diff', '-U0', '--', 'README.md', 'docs/configuration.md', 'docs/functional_spec.md', 'docs/manifest.md', 'docs/cli.md', 'docs/architecture.md', 'src/pubrun/resources/default.toml', 'CHANGELOG.md'], text=True); bad = [l for l in diff.splitlines() if l.startswith('+') and not l.startswith('+++') and (chr(0x2013) in l or chr(0x2014) in l)]; assert not bad, bad; print('NO_EM_EN_DASHES')"`).
  - Run `grep -n "_sample_tree_windows\|win32" src/pubrun/capture/resources.py` and confirm that `src/pubrun/capture/resources.py::ResourceWatcher._poll_tree_rss` and `src/pubrun/capture/resources.py::ResourceWatcher._poll_tree_cpu` both have a `win32` branch that uses `_sample_tree_windows`, so each new documentation claim matches the code.
  - Run the full suite, Python 3.10 and three-platform `mypy`, and the leak sanitizer (required tests 2 to 4).
  - Depends on: E-01, E-02, E-03
  - Expected outcome: The stale-statement `grep` prints nothing, the em/en-dash check prints `NO_EM_EN_DASHES`, the code `grep` shows both `win32` branches, and required tests 2 to 4 pass.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `AGENTS.md#Agent execution contract` forbids em and en dashes in user-facing prose such as `README.md`, `CHANGELOG.md`, and `docs/`.
- `AGENTS.md#Doc-sync discipline` asks for documentation to match the code after a user-visible change.
- `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active` runs `pubrun show default config` and checks the shipped `default.toml` comments.
- `CHANGELOG.md` follows Keep a Changelog, with an `## [Unreleased]` section that has `### Added`.
- The pending Set `a1130-docs` (orchestrator `236ru9`) also edits `README.md`, `docs/configuration.md`, `docs/functional_spec.md`, and `docs/architecture.md`, but not the tree-scope statements listed here. The runner integrates each lane through its merge-and-revalidate gate.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `WT-07` | documentation | Medium | Low | Naive User | Five documents and one shipped comment say that Windows has no tree values or that tree CPU is Linux-only, which becomes false after child `q5wb9o`. |

## Proposed changes (ordered, validatable)

1. `E-01` (`README.md`, `docs/configuration.md`): user-facing support statements.
2. `E-02` (`docs/functional_spec.md`, `docs/manifest.md`, `docs/cli.md`, `docs/architecture.md`): reference statements.
3. `E-03` (`src/pubrun/resources/default.toml`, `CHANGELOG.md`): shipped comment and changelog.
4. `E-04`: stale-statement check against the code, full suite, type checks, and leak sanitizer.

## Deferred / out of scope (with reason)

- Removing the other Windows limits from the `README.md` note (Unix-only signals, `/proc` metrics, `uid` and `gid`). Backlog item `nifmdx` (`.aw/records/backlog/graduated/20261129-a1128-usecase-01-nifmdx-windows-process-tree-sampling.backlog.md`) excludes the signals, and the other limits are separate features.
  - Carrier-Declined: outside backlog item `nifmdx`.

## Scope check

- Over-scope: none.
- Under-scope: none. Every statement found by the Step 0 search of `README.md`, `docs/`, and `src/pubrun/resources/default.toml` is listed in E-01 to E-03.

## Required tests / validation

1. `python3 -m pytest tests/test_cli.py -k "default_toml_comments" -v`
2. `python3 -m pytest tests/ -q -p no:randomly`
3. `python3 -m mypy --python-version 3.10` and `for p in linux win32 darwin; do python3 -m mypy --platform "$p" || exit 1; done`
4. `aw sanitize --agent`
5. Continuous Integration (CI) matrix: the executor does not push. The maintainer pushes and confirms that the `windows-latest` jobs in `.github/workflows/ci.yml` pass, including the two tree tests that child `q5wb9o` enabled.

## Spec / documentation sync

This plan is the documentation sync for the Set. No `.spec.md` governs resource sampling, so no spec is amended. `docs/functional_spec.md` is a reference document, not a lifecycle spec.

## Open questions

### OQ-01: Can the documentation claim Windows tree values before Windows CI passes?

- Blocking: no
- Status: resolved
- Owner: plan author
- Resolution or deferral rationale: Yes, with the CI gate recorded. The documentation describes code that child `q5wb9o` adds and tests with fakes on Linux. `V-04` records that the Windows CI confirmation is outstanding until the maintainer pushes. If Windows CI fails, the maintainer fixes it before release, as `AGENTS.md#Matrix-validation discipline` requires.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste `git diff -- README.md docs/configuration.md`, showing the changed sentences and the unchanged remainder of the `README.md` Windows support note.
  - Observed evidence:
    ```diff
    diff --git a/README.md b/README.md
    index e78e0c5..0c99fae 100644
    --- a/README.md
    +++ b/README.md
    @@ -202,7 +202,7 @@ pubrun methods --format markdown
     > [1] Fariello, G. (2026). pubrun: Low-friction execution provenance for Python research [Computer software]. https://github.com/fariello/pubrun. https://doi.org/10.5281/zenodo.20801582

     > [!NOTE]
    -> **Windows support**: `pubrun` works on Windows, but some capture engines have reduced functionality. Process `uid`/`gid` fields are not available, and `os.system` interception uses shell-string parsing rather than structured argument lists. Process-tree memory is not measured (only the main process is sampled). System memory, load average, node iowait (`system_iowait_pct`), and per-process I/O counters (`io_counters`) are not captured because they come from `/proc` or `os.getloadavg()`. The Unix-only signals `SIGHUP`, `SIGPIPE`, `SIGUSR1`, and `SIGUSR2` are not captured, and `artifact_durability = "strict"` skips the parent-directory `fsync`.
    +> **Windows support**: `pubrun` works on Windows, but some capture engines have reduced functionality. Process `uid`/`gid` fields are not available, and `os.system` interception uses shell-string parsing rather than structured argument lists. With `scope = "tree"`, `pubrun` measures process-tree memory and CPU on Windows from a Toolhelp32 process snapshot. System memory, load average, node iowait (`system_iowait_pct`), and per-process I/O counters (`io_counters`) are not captured because they come from `/proc` or `os.getloadavg()`. The Unix-only signals `SIGHUP`, `SIGPIPE`, `SIGUSR1`, and `SIGUSR2` are not captured, and `artifact_durability = "strict"` skips the parent-directory `fsync`.

     ---

    diff --git a/docs/configuration.md b/docs/configuration.md
    index ea1f862..cc46331 100644
    --- a/docs/configuration.md
    +++ b/docs/configuration.md
    @@ -226,7 +226,7 @@ When `mode` is not `"off"`, `pubrun` captures packages twice: a startup snapshot
     | Key | Type | Default | Description |
     |---|---|---|---|
     | `depth` | string | `"standard"` | Capture depth for background resource monitoring. |
    -| `scope` | string | `"process"` | What process scope to measure: `"process"` (main process only) or `"tree"` (main process plus all descendant processes). Tree mode is useful for multiprocessing, Dask, and Ray workloads where the main process is a thin orchestrator. On Linux and macOS, `scope = "tree"` adds tree RSS (`peak_tree_rss_bytes` and `end_tree_rss_bytes` in the manifest, and `tree_rss_bytes` per `resource_sample` event). On Linux only, `scope = "tree"` also adds tree CPU (`peak_tree_cpu_percent` in the manifest and `tree_cpu_percent` per `resource_sample` event). Main-process CPU counts only the main process's own user and system time and excludes children. Windows records no tree values. |
    +| `scope` | string | `"process"` | What process scope to measure: `"process"` (main process only) or `"tree"` (main process plus all descendant processes). Tree mode is useful for multiprocessing, Dask, and Ray workloads where the main process is a thin orchestrator. On Linux, macOS, and Windows, `scope = "tree"` adds tree RSS (`peak_tree_rss_bytes` and `end_tree_rss_bytes` in the manifest, and `tree_rss_bytes` per `resource_sample` event). On Linux and Windows, `scope = "tree"` also adds tree CPU (`peak_tree_cpu_percent` in the manifest and `tree_cpu_percent` per `resource_sample` event). Main-process CPU counts only the main process's own user and system time and excludes children. macOS records no tree CPU. |
     | `sample_interval_seconds` | int | `15` | How often the background thread samples CPU/memory. |
     | `max_consecutive_failures` | int | `3` | Kill the background thread after this many consecutive **unreadable** polls (errors/timeouts). A legitimate reading of 0 does not count, so a transient blip cannot permanently disable telemetry. |
     | `poll_timeout` | int | `3` | Per-poll timeout (seconds) for subprocess sampling fallbacks (macOS `ps`, and the legacy Windows `wmic` fallback when primary `ctypes` `K32GetProcessMemoryInfo` / `psapi.GetProcessMemoryInfo` probing fails). Bounds a hung tool so it cannot orphan the sampling thread. |
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste `git diff -- docs/functional_spec.md docs/manifest.md docs/cli.md docs/architecture.md`, showing each statement listed in E-02.
  - Observed evidence:
    ```diff
    diff --git a/docs/architecture.md b/docs/architecture.md
    index 410a65e..63f026c 100644
    --- a/docs/architecture.md
    +++ b/docs/architecture.md
    @@ -339,3 +339,3 @@ The execution engine is divided into these key systems:
     - **Console Manager** (`capture/console.py`): Tee-style wrapper around standard streams with tqdm-safe carriage return squashing. Includes `resolve_console_mode()` for context-aware mode selection (Jupyter detection, non-TTY override).
    -- **Resource Tree Walker** (`capture/resources.py`): Background resource sampling with optional process-tree scope (`_get_tree_rss_linux`, `_get_tree_rss_darwin`).
    +- **Resource Tree Walker** (`capture/resources.py`): Background resource sampling with optional process-tree scope (`_get_tree_rss_linux`, `_get_tree_rss_darwin`, `_sample_tree_windows`).
     - **Phase Profiler** (`core.py` phase hooks): Optional cProfile/yappi integration that profiles `pubrun.phase()` blocks and saves per-phase `.prof` files.
    diff --git a/docs/cli.md b/docs/cli.md
    index 5dd213d..1d87dcf 100644
    --- a/docs/cli.md
    +++ b/docs/cli.md
    @@ -951,3 +951,3 @@ to the recorded peak:
       across the tree and is labeled *"% of one core"* - it may legitimately exceed 100% on
    -  multiple cores (it is not clamped). Tree CPU is Linux-only; where unmeasured it is omitted.
    +  multiple cores (it is not clamped). Tree CPU is measured on Linux and Windows and is omitted where unmeasured.
     - **system memory**: available RAM at start and the lowest point during the run,
    diff --git a/docs/functional_spec.md b/docs/functional_spec.md
    index a4b3201..5df27b0 100644
    --- a/docs/functional_spec.md
    +++ b/docs/functional_spec.md
    @@ -929,3 +929,3 @@ If `[redaction].argv_enabled = true`, subprocess argument values matching the se

    -- `scope` (default `"process"`): `"process"` monitors only the main process; `"tree"` sums RSS across the entire process tree on Linux and macOS (Windows falls back to process) and sums tree CPU on Linux only.
    +- `scope` (default `"process"`): `"process"` monitors only the main process; `"tree"` sums RSS across the entire process tree on Linux, macOS, and Windows and sums tree CPU on Linux and Windows.
     - `sample_interval_seconds` (default `15`): How often the thread wakes to sample.
    @@ -941,5 +941,5 @@ If `[redaction].argv_enabled = true`, subprocess argument values matching the se
     | macOS | `ps -o rss= -p <pid>` | `ps -eo pid,ppid,rss` with in-Python tree walk |
    -| Windows | Win32 `K32GetProcessMemoryInfo` / `psapi.GetProcessMemoryInfo` via `ctypes`, with `wmic` subprocess fallback (`_get_rss_windows`) | Not yet implemented (falls back to process) |
    +| Windows | Win32 `K32GetProcessMemoryInfo` / `psapi.GetProcessMemoryInfo` via `ctypes`, with `wmic` subprocess fallback (`_get_rss_windows`) | `CreateToolhelp32Snapshot` parent walk with a creation-time guard, summing `WorkingSetSize` (`_sample_tree_windows`) |

    -Tree CPU (`_poll_tree_cpu`) is Linux-only and computes percentage utilization from `/proc/<pid>/stat` cumulative jiffy deltas across the process tree.
    +Tree CPU (`_poll_tree_cpu`) is measured on Linux (from `/proc/<pid>/stat` cumulative jiffy deltas across the process tree) and Windows (from summed `GetProcessTimes` kernel and user time deltas across the process tree via `_sample_tree_windows`), and is unmeasured on macOS.

    @@ -947,3 +947,3 @@ Tree CPU (`_poll_tree_cpu`) is Linux-only and computes percentage utilization fr

    -The `resources` manifest section contains: `scope`, `peak_rss_bytes`, `end_rss_bytes`, `peak_cpu_percent`, and `capture_state`. When `scope = "tree"`, it also includes `peak_tree_rss_bytes`, `end_tree_rss_bytes`, and `peak_tree_cpu_percent` (Linux-only, `% of one core`, `null` where unmeasured). When `system_metrics = true` and available on the host, it also includes:
    +The `resources` manifest section contains: `scope`, `peak_rss_bytes`, `end_rss_bytes`, `peak_cpu_percent`, and `capture_state`. When `scope = "tree"`, it also includes `peak_tree_rss_bytes`, `end_tree_rss_bytes`, and `peak_tree_cpu_percent` (Linux and Windows, `% of one core`, `null` where unmeasured). When `system_metrics = true` and available on the host, it also includes:

    diff --git a/docs/manifest.md b/docs/manifest.md
    index 3965e62..e2477cb 100644
    --- a/docs/manifest.md
    +++ b/docs/manifest.md
    @@ -482,3 +482,3 @@ Runtime resource utilization, sampled by a background thread.
     | `end_tree_rss_bytes` | int \| null | Tree RSS at finalization (only when `scope = "tree"`). |
    -| `peak_tree_cpu_percent` | float \| null | Peak CPU% summed across the process tree (only when `scope = "tree"`; Linux-only). Computed from summed CPU-time deltas over the sample interval - **"% of one core"**, so it may exceed 100% on multiple cores (not clamped). `null` where unmeasured. Per-sample `tree_cpu_percent` is also emitted to `events.jsonl` for avg/min/max. |
    +| `peak_tree_cpu_percent` | float \| null | Peak CPU% summed across the process tree (only when `scope = "tree"`; Linux and Windows). Computed from summed CPU-time deltas over the sample interval - **"% of one core"**, so it may exceed 100% on multiple cores (not clamped). `null` where unmeasured. Per-sample `tree_cpu_percent` is also emitted to `events.jsonl` for avg/min/max. |
     | `system_memory` | object \| absent | System-wide memory (Linux), present when `[capture.resources].system_metrics = true`. `{"start": {...}, "last": {...}, "min_available": {...}}`, each with `total_bytes`/`available_bytes`/`free_bytes`/`cached_bytes`. |
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste `git diff -- src/pubrun/resources/default.toml CHANGELOG.md` and the `PASSED` line of required test 1 pinning that `pubrun show default config` succeeds and prints accurate `[capture.resources].scope` comments without `"Affects memory only"` (non-binding pointer: `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active`, re-derived at execution time).
  - Observed evidence:
    ```diff
    diff --git a/CHANGELOG.md b/CHANGELOG.md
    index 8042c86..a015ca9 100644
    --- a/CHANGELOG.md
    +++ b/CHANGELOG.md
    @@ -9,6 +9,7 @@ The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
     ## [Unreleased]

     ### Added
    +- **Windows process-tree Resident Set Size (RSS) and Central Processing Unit (CPU) sampling.** `[capture.resources].scope = "tree"` now records `peak_tree_rss_bytes`, `end_tree_rss_bytes`, `peak_tree_cpu_percent`, and the per-sample `tree_rss_bytes` and `tree_cpu_percent` on Windows for `pubrun.start()` and `pubrun exec`, using a standard-library Toolhelp32 snapshot. A descendant whose parent exits before a sample is not counted.
     - **Wheel-packaged `pubrun bench` runtime (`src/pubrun/_bench/`).** The stdlib-only benchmark harness, scenarios, micro-workloads, structural share-safety validator, and HPC scheduler submit scripts (`Slurm`, `PBS`, `LSF`, `SGE`) now ship inside the wheel so `pubrun bench` works directly from a `pip install pubrun` installation in any working directory with no source checkout or extra dependencies. Default output resolves to `PUBRUN_RESULTS_DIR`, `benchmarks/results/` inside a source checkout, or `./pubrun-bench-results/` outside one. This lifts the 1.4.0 requirement that `pubrun bench` run from a source checkout.
     - **`PUBRUN_OUTPUT_DIR` environment variable and `--dir` parity across CLI commands.** `PUBRUN_OUTPUT_DIR` overrides `[core].output_dir` (expanding `$VAR` and `~`), and `--dir PATH` is now supported consistently across `status`, `show`, `diff`, `methods`, `inspect`, `rerun`, `res`/`cpu`/`mem`, `combined`, `clean`, and `ui`.
     - **Structured `pubrun status --json`, global `--color`/`--no-color`, and vibrant TTY tables.** `pubrun status --json` emits strict RFC 8259 JSON for both run listings and single-run inspection; global `--color` and `--no-color` flags (plus `NO_COLOR`, `FORCE_COLOR`, `PUBRUN_COLOR`, `PUBRUN_ICONS`, `PUBRUN_ELAPSED_FORMAT`, and `[display].color` / `[display].icons` / `[display].elapsed_format` in `.pubrun.toml`) control ANSI color, status icons (`▶` running, `✓` completed, `✗` failed, `✖` crashed, `■` interrupted, `⚠` broken pipe, `○` ghost), and elapsed duration formatting (`hms`, `units`, `compact`) with two-tone styling across CLI output; numeric table columns (`#`, `EXIT`, `ELAPSED`, `AGE`, `SIZE`) are right-aligned; module and package entrypoints resolve to `-m <module>` or `<pkg>/__main__.py` instead of bare `__main__.py`; and inline/stdin/interactive runs display `<python -c>` (with a redacted, bounded inline-code preview in `invocation.inline_code`), `<stdin>`, and `<interactive>` (plus any CLI arguments), with `rerun_command = null` for stdin runs and cleaner `inline`/`stdin`/module run directory names.
    diff --git a/src/pubrun/resources/default.toml b/src/pubrun/resources/default.toml
    index 8db6b2b..ccc5449 100644
    --- a/src/pubrun/resources/default.toml
    +++ b/src/pubrun/resources/default.toml
    @@ -354,9 +354,9 @@ depth = "standard"
     # Whether to measure the main process only ("process") or the entire process
     # tree ("tree": parent plus descendant processes, useful for multiprocessing,
     # Dask, and Ray workloads where the main process is a thin orchestrator).
    -# In "tree" mode, pubrun samples process-tree resident memory (RSS) on Linux
    -# and macOS and process-tree CPU on Linux (macOS retains process CPU; Windows
    -# falls back to process scope).
    +# In "tree" mode, pubrun samples process-tree resident memory (RSS) on Linux,
    +# macOS, and Windows and process-tree CPU on Linux and Windows (macOS keeps
    +# process CPU).
     # Values: "process" (default) | "tree"
     scope = "process"
    ```
    ```text
    # Required test 1: python3 -m pytest tests/test_cli.py -k "default_toml_comments" -v
    tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea::test_default_toml_comments_accuracy_and_gpu_clock_active PASSED [100%]
    ====================== 1 passed, 123 deselected in 1.69s =======================
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste the empty output of the stale-statement `grep`, the `NO_EM_EN_DASHES` output of the em/en-dash check, the output of the code `grep` showing both `win32` branches, the final summary line of required test 2 with zero failed, the output of required test 3 showing `Success: no issues found` for Python 3.10, `linux`, `win32`, and `darwin`, and the `result` record of required test 4 (`aw sanitize --agent`) showing `"outcome":"clean"`, `"findings":0`, and `"exit":0`. State that the Windows CI confirmation (required test 5) is outstanding until the maintainer pushes.
  - Observed evidence:
    ```text
    # Stale-statement grep:
    (no matches, exit=1)

    # Em/en-dash check across the eight Scope-Paths files:
    NO_EM_EN_DASHES

    # Code grep: grep -n "_sample_tree_windows\|win32" src/pubrun/capture/resources.py
    117:def _get_win32_rss_api() -> Tuple[Any, Any]:
    149:def _get_win32_foreign_rss_api() -> Tuple[Any, Any, Any]:
    186:def _get_win32_tree_api() -> Any:
    256:def _win32_snapshot_children(api: Any) -> Optional[Dict[int, List[int]]]:
    282:def _win32_read_process(api: Any, pid: int) -> Optional[Tuple[int, int, int]]:
    332:def _sample_tree_windows(pid: Optional[int] = None) -> Optional[_WinTreeSample]:
    338:        api = _get_win32_tree_api()
    343:        children_of = _win32_snapshot_children(api)
    346:        root_info = _win32_read_process(api, root)
    360:                candidate_info = _win32_read_process(api, candidate_pid)
    419:    if sys.platform == "win32":
    441:                    get_current_process, get_mem_info = _get_win32_rss_api()
    474:                    open_process, close_handle, get_mem_info = _get_win32_foreign_rss_api()
    896:        if self._sys_plat == "win32":
    967:            if self._sys_plat == "win32":
    1082:        elif self._sys_plat == "win32":
    1085:                    _sample_tree_windows(self._root_pid)
    1106:        (from 100 ns GetProcessTimes intervals via _sample_tree_windows). Stays unmeasured
    1111:        if self._sys_plat == "win32":
    1114:                    _sample_tree_windows(self._root_pid)
    1279:        if self._scope == "tree" and self._sys_plat == "win32":
    1288:                    win_sample = _sample_tree_windows(self._root_pid)

    # Required test 2 (full suite via aw suite --thorough):
    ================= 4604 passed, 3 skipped in 173.70s (0:02:53) ==================

    # Required test 3: mypy --python-version 3.10 and --platform linux/win32/darwin
    === MYPY 3.10 ===
    Success: no issues found in 98 source files
    === MYPY PLATFORMS ===
    --- platform: linux ---
    Success: no issues found in 98 source files
    --- platform: win32 ---
    Success: no issues found in 98 source files
    --- platform: darwin ---
    Success: no issues found in 98 source files

    # Required test 4: aw sanitize --agent
    {"schema":"aw.agent/v1","kind":"result","cmd":"check-local-leaks","outcome":"clean","exit":0,"verified":true,"complete":true,"checked":1421,"findings":0,"evidence":["leak-scan"],"next":null}
    ```
    Windows CI confirmation (required test 5: `windows-latest` jobs in `.github/workflows/ci.yml` running the two real-process tree tests enabled by child `q5wb9o`) is outstanding until the maintainer pushes. Real-Windows behavior is not verified locally on Linux.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves this plan):
1. **Open questions gate:** OQ-01 is resolved. No question blocks execution.
2. **Scope fence:** Edit only the eight files in `- Scope-Paths:`. Change only the statements named in E-01 to E-03 and any further stale tree-scope statement that the E-04 `grep` finds in those files. If the code on disk does not match the table in the Goal section, stop and report rather than documenting different behavior. If another path must change, justify it with `--scope-reason` at finalization; stop only for a genuinely unsafe condition.
3. **Honesty rule:** Paste actual command output in every `V-*` `Observed evidence:` field. Never claim that tests passed without running them, and never report the Windows CI result before it exists.
4. **Path-scoped commits:** Commit only this plan's files with `aw commit 20ickl -- <paths>`. Never use `git add -A`, and never push.
5. **Lifecycle transition:** After every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` conforms, report the result in a managed lane so the runner finalizes. Outside a managed lane, run `aw ipd finalize 20ickl --actor '<agent/model>' --message '<summary>' --apply`. Never hand-roll `git mv` to `executed/`.
