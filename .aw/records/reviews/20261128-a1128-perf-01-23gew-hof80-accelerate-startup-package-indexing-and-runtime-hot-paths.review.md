---
subject: 23gew-hof80
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/23gew-hof80.jsonl; use aw show 23gew-hof80; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 23gew-hof80

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-perf-01-23gew-hof80-accelerate-startup-package-indexing-and-runtime-hot-paths.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan packed each item into one long expected-outcome sentence, used unmeasurable targets ("substantially", "materially reduced", "well below"), contradicted itself on folded headers, and cited two functions by names that do not exist. The Goal was one sentence listing five deliverables. The diagram was kept and extended to show that every path must leave output unchanged.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | One sentence, five deliverables | Numbered list, one speedup per item, plus the no-output-change constraint | Requirements 2 and 3 |
| Diagram | Five boxes from one start node | Same boxes labeled by E-item, joined to an "unchanged output" node | Requirement 12 |
| E-01 to E-05 | One expected-outcome sentence each | Sub-bullets: details, preserved behavior, tests, measurable outcome | Requirements 2 and 3 |
| Checklist preamble | Right-sizing rule only | Sibling overlap rule and behavior rule added | PR-013 |
| Findings | Author numbers only, mislabeled as HEAD | Author and review numbers, each labeled with commit and machine | PR-009 |
| Conventions | Python >= 3.9, `dependencies = []`, "~70%" claim | Python >= 3.8, conditional `tomli`, accurate benchmark flags | PR-012 |
| Deferred list | Two items, no carriers | Eight items, each with `Carrier` or `Carrier-Declined` | PR-013 |
| Gate | One-paragraph instruction | Five-point execution contract | PR-014 |

#### Issues
| Location | Issue | Disposition |
|---|---|---|
| E-01 | "handling folded continuation lines" and "fallback on folded" conflict | Fixed (PR-002) |
| E-04 | `hash_file` and `sample_hash_file` do not exist | Fixed (PR-005) |
| E-02 | `PUBRUN_CONFIG` is not an environment variable pubrun reads | Fixed (PR-007) |
| V-01 to V-05 | Targets not checkable on a different machine | Fixed (PR-009) |

### Step T

1. No. No spec, CLI option, output format, file format, or configuration key changes. Every item is required to leave manifest, `events.jsonl`, and configuration results identical.
2. No. No code that guards private data, commits, worktree isolation, merges, or the sandbox. E-03 touches the event writer, whose output the bundle redactor reads later; PR-003 covers that interaction.
3. Yes. Five unrelated modules: package capture, core policy, events, file provenance, and resource sampling.
4. Yes. `- Scope-Paths:` is present; the review added three test files.
5. Yes. The package index feeds every manifest's package section, `_inactive_policy` decides whether inactive calls warn, the event writer feeds `events.jsonl` and bundle redaction, and file registration feeds provenance records. A wrong cache would silently produce stale or wrong records.

AW-TIER: complex

### Step R1

- Checked: every cited symbol against the tree at HEAD `aa58f60`. `src/pubrun/capture/packages.py`: `_build_distribution_index(fingerprint)` reads `dist.metadata` once per distribution and calls `_extract_top_levels` for every distribution; `_get_distribution_index` caches one index per `_environment_fingerprint()` under `_CACHE_LOCK`, shared by every mode; `dist.metadata` is also read in the import-resolution and name-lookup paths. `src/pubrun/core.py::_inactive_policy` builds its signature from `_USER_CONFIG_ENV_VARS`, `Path.cwd()`, `_safe_home_dir()`, and `config.find_local_config_dir(cwd)`. `src/pubrun/events.py::EventStream.emit` runs `json.dumps(_sanitize_json_value(record), allow_nan=False)` and catches `(TypeError, ValueError, OverflowError)`. `src/pubrun/capture/file_io.py`: `resolve_file_io_config`, `_raw_file_io_config`, `hash_file_checked`, `sample_hash_file_checked`, and `_inspect_local_target` each pair `os.lstat` with `os.stat`; no `hash_file` or `sample_hash_file` exists (PR-005). `src/pubrun/capture/resources.py`: `_get_linux_child_pids`, `_get_tree_rss_linux` (calls `_sysconf("SC_PAGE_SIZE")` per PID), `_get_tree_cpu_jiffies_linux`, `_poll_tree_rss`, `_poll_tree_cpu`, and `_update_metrics`. `benchmarks/scaling_bench.py` accepts only `--quick`, `--workdir`, and `--json-out` (PR-008). `pyproject.toml` declares `requires-python = ">=3.8"` and `tomli>=1.1.0; python_version < '3.11'` (PR-012). No env var `PUBRUN_CONFIG` is read under `src/pubrun` (PR-007).

### Step R2

- Checked: whether a modest executor can perform each item and produce each V-item's evidence. V-02 and V-04 called `scaling_bench.py --only`, which does not exist at this plan's base; it is added by sibling `10gah-mar92` E-04, on which this plan does not depend (PR-008). V-01 asked to run `_build_distribution_index` "in modes", but the function takes only a fingerprint (PR-008). The targets compared against numbers measured on another machine at another commit (PR-009). E-04's false dependency on E-03 would have serialized unrelated items (PR-005). The executor needs explicit lists of tests that monkeypatch these functions, because the obvious refactors break them: `_CountingPathDistribution` in `tests/test_package_resolution.py` overrides `metadata`; tests patch `Path.cwd` and `Path.home` for `_inactive_policy`; tests patch both `os.stat` and `os.lstat` in `tests/test_file_registration.py` and `tests/test_file_io_provenance.py`; tests replace `_get_tree_cpu_jiffies_linux` with a zero-argument lambda in `tests/test_capture.py` and `tests/test_env_capture.py` (PR-006, PR-011). The revised items name each one.

### Step R3

- Checked: safety and data-integrity effects. E-03 as written would have let the strict encoder write payloads nested 1100 to 20000 levels deep that the sanitizer rejects today; `bundle/redact.py::redact_events_jsonl_for_bundle` then fails on them with `RecursionError`, so a speedup would have broken bundle export for those runs (PR-003). E-04's `id(run.config)` key could return a stale config after garbage collection reuses an id, or after in-place edits (PR-004). E-04's `st = lst` change keeps the symlink branch and the `broken symlink` detail; the deferred time-of-check race stays with `72miz-xif46`. No item changes redaction rules, file contents read, or what is written.

### Step R4

- Checked: whether each design delivers its claimed gain without changing output. Direct measurements on this machine (CPython 3.14): `dist.metadata` for 217 distributions took 82 ms; a header-only `importlib.metadata.Distribution` wrapper took 49 ms with 0 of 217 field mismatches, and matched the full parse for a leading blank line, a whitespace-only line, a header line without a colon, and a CRLF folded `Requires-Dist`. Gating `top_levels` by mode would save nothing, because the cached index is shared by every mode and the default `imported-only` mode reads the module mapping (PR-001). The `_inactive_policy` check took 129 to 142 us at depth 1 and 453 us at 8 levels; a string/`os.stat` probe of the same files took 18 us and 99 us with parity on create, `.git`, world-writable, and restore. A per-`(cwd, home)` cached ancestor list, as originally proposed, would miss a `.git` directory or a world-writable ancestor appearing later (PR-007). The guarded encoder took 7.7 us versus 21.1 us per record with identical output, and NaN, infinity, and NaN dict keys still became `null` through the fallback. `resolve_file_io_config` took 3.0 us per call. With 8 children, two tree walks took 1311 us versus 840 us with one; the default `scope = "process"` and 15-second interval keep this gain small (Findings PERF-07 severity lowered to Low).

### Step R5

- Checked: the plan through the eight reviewer personas in `.aw/system/workflows/release-review/00-run-protocol.md` (Review mindset). QA / QC: the encoder and cache designs could produce wrong or stale output (PR-003, PR-004). Testing expert: no V-item proved output parity, and suites that monkeypatch the changed functions were not run (PR-008, PR-011). UI / UX: no user-facing text changes; warning text is required to stay identical. Architect: E-02 mirrors the config walk inside `core.py` rather than editing `config.py`, which four other plans edit; the duplication is recorded as a decision (D-5). Software engineer: wrong function names, a false dependency, and an incompatible helper signature change (PR-005, PR-006). Power user: `[resources] scope = "tree"` users get the E-05 gain; deep event payloads keep today's drop behavior. Security: no redaction or share-safety change; PR-003 protects bundle export. Release engineer: the 3-OS by Python 3.8 to 3.14 CI matrix is required for capture-engine changes and is now recorded as outstanding until the maintainer pushes (PR-011).

### Step R6

- Checked: whether the plan should be split. It is already a child of Set `a1128-perf` with five independent single-file E-items and no internal dependencies, at the right-sizing guidance of about five E-items; `IPD-Z603` reports info only. Splitting further would add five orchestrator rows for no isolation gain, since the runner already isolates each plan. Recorded as decision D-2, not a finding.

### Step R7

- Checked: Set `a1128-perf` and plans in other Sets that edit the same modules. Orchestrator `67pun-mut28` lists `23gew-hof80` as Order 01 with no dependency; its completion criteria require the children to "meet their measured speedup targets", which the revised E-items now define as same-session relative targets. Sibling `10gah-mar92` owns `benchmarks/scaling_bench.py` and `_bench/harness.py`, so this plan runs the full `--quick` sweep rather than depending on `--only` (D-9). Sibling `56pum-ciw49` depends on `executed:23gew-hof80` and `executed:10gah-mar92` and owns the combined Set benchmark. No file overlap exists inside the Set. Outside the Set, `23yug-gek29` E-03 edits `EventStream.emit`; `67bev-pux26`, `50daq-yum47`, `69puy-fex94`, `72miz-xif46`, `68wih-fot15`, and `20web-xix93` edit `file_io.py`; `25tut-jev33`, `67bev-pux26`, `77cuv-sah50`, `20sik-maj10`, and `20web-xix93` edit `resources.py`; `96dof-muv52`, `48cuf-zix64`, `25wic-kaz36`, and `85bad-mux86` edit `config.py` (PR-013).

### Step S5

- Checked: open questions (none in the plan), questions created by findings, and instruction conflicts. Every question was answerable from repository evidence or direct measurement and is recorded as a decision below. All decisions are reversible implementation choices inside private functions. No finding is left `OPEN` or `DEFERRED`, and no human question was raised.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R4 design gain | `src/pubrun/capture/packages.py` `_get_distribution_index` caches one index per `_environment_fingerprint()` for every mode; default mode `imported-only` reads `module_to_dists` | Skipping `_extract_top_levels` by mode saves nothing: the index is shared, and the default mode needs the mapping. The proposed gate also has no mode to read inside `_build_distribution_index(fingerprint)`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 computes `top_levels`, `module_to_dists`, and `error_by_module` lazily on first access, under a lock, with `_record_error` results preserved. Recommendation strength: strong. |
| PR-002 | MEDIUM | IN-SCOPE | R4 correctness | E-01 text "handling folded continuation lines" versus proposed change "fallback on folded"; `_CountingPathDistribution` in `tests/test_package_resolution.py` overrides `metadata` and asserts `sum(metadata_reads.values()) == 8` | The plan contradicted itself on folded headers, and a hand-written header parser risks diverging from `email` parsing on encodings and edge cases. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 wraps the distribution in a `Distribution` subclass whose `read_text` truncates `METADATA` at the first blank line and lets the standard library parse it; gated on the class not overriding `metadata`; one read per distribution; edge-case tests listed. Measured 0 of 217 mismatches. Recommendation strength: strong. |
| PR-003 | HIGH | IN-SCOPE | R3 data integrity | `src/pubrun/events.py` `EventStream.emit`; `src/pubrun/bundle/redact.py` `redact_events_jsonl_for_bundle` | An unguarded strict encoder writes deeply nested payloads that the sanitizer rejects today, and bundle redaction then fails on them with `RecursionError`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-03 uses the fast path only for shallow records and keeps the sanitizer path for everything else; deep-payload test added. Recommendation strength: strong. |
| PR-004 | HIGH | IN-SCOPE | R3 cache correctness | E-04 "keyed by the config object identity"; `src/pubrun/tracker.py` `Run._merge_and_migrate` assigns `self.config = merged` | `id()` can be reused after garbage collection, and in-place edits of the section keep the same id, so the cache could return a stale config. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 holds a reference to the raw section dict and compares `tuple(raw.items())`; tests cover config replacement and in-place edits; first-resolution warnings preserved. Recommendation strength: strong. |
| PR-005 | MEDIUM | IN-SCOPE | R1 citations | `src/pubrun/capture/file_io.py` defines `hash_file_checked` and `sample_hash_file_checked`, not `hash_file` or `sample_hash_file`; E-04 "Depends on: E-03" | Wrong function names, and a dependency on an unrelated item that would serialize the work. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Real names used; E-04 depends on none. Recommendation strength: strong. |
| PR-006 | MEDIUM | IN-SCOPE | R2 test compatibility | `tests/test_capture.py` and `tests/test_env_capture.py` patch `_get_tree_cpu_jiffies_linux` with `lambda: 0`; `tests/test_platform_type_guards.py` shows `os.sysconf` missing on Windows | A new combined helper or a changed signature would break zero-argument monkeypatches, and reading page size at import fails on Windows. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-05 keeps the helpers callable with no arguments, passes PIDs through optional keywords, keeps `_poll_tree_*` routing, and reads page size inside the existing `try`. Recommendation strength: medium. |
| PR-007 | MEDIUM | IN-SCOPE | R4 correctness | `src/pubrun/core.py` `_USER_CONFIG_ENV_VARS`; no `PUBRUN_CONFIG` read under `src/pubrun`; `config.find_local_config_dir` stops at `.git`, world-writable dirs, and `st_dev` changes | The plan named a nonexistent env var, and caching an ancestor list per `(cwd, home)` would miss a later `.git` or world-writable ancestor, which the current walk catches. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 replaces only the signature walk with a string/`os.stat` probe tuple that applies every stop rule on each call; tests for each rule. Recommendation strength: strong. |
| PR-008 | HIGH | IN-SCOPE | R2 executability | `benchmarks/scaling_bench.py` accepts `--quick`, `--workdir`, `--json-out` only; `--only` comes from `10gah-mar92` E-04; `_build_distribution_index(fingerprint)` takes no mode | V-02 and V-04 cannot run as written, and V-01 asks for a mode argument that does not exist. No V-item proved output parity. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | V-items run the full `--quick` sweep and read the named rows; V-01 prints a digest of the full index before and after. Recommendation strength: strong. |
| PR-009 | MEDIUM | IN-SCOPE | R2 verifiability | Findings labeled "HEAD `43ca5b7f503e`" with author-machine numbers; V-01 ">3x", V-02 "materially reduced" | Targets compared against numbers from another machine and commit, or were not measurable. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Baseline measured first in the same session; targets are relative (25 or 30 percent, or lower for E-04); Findings label both measurement sets. Recommendation strength: medium. |
| PR-010 | MEDIUM | UNDER-SCOPE | Scope-Paths | E-03 tests belong in `tests/test_events.py`, E-05 tests in `tests/test_resources.py`; `tests/conftest.py` resets `_INACTIVE_POLICY_CACHE` and related memos | Three files the items must edit were not declared. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added to Scope-Paths; contract allows `--scope-ack` for `conftest.py` if unused. Recommendation strength: strong. |
| PR-011 | MEDIUM | UNDER-SCOPE | R2 validation | `.github/workflows/ci.yml` runs `pytest tests/ -v -p randomly` and three `mypy` platforms; suites that patch these functions include `test_edge_cases.py`, `test_file_io_provenance.py`, `test_sample_hash.py`, `test_capture_engine_bugs.py`, `test_exec_foundation.py`, `test_new_features.py` | Validation omitted the full suite, type checks, the CI matrix, and thirteen suites that exercise the changed functions. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required tests and V-items list the suites, CI commands, and the outstanding matrix check. Recommendation strength: strong. |
| PR-012 | LOW | IN-SCOPE | Conventions accuracy | `pyproject.toml` `requires-python = ">=3.8"` and conditional `tomli`; `docs/performance.md` has no "~70%" claim | The conventions section misstated the Python floor, the dependency list, and a doc claim. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Corrected from the files. Recommendation strength: medium. |
| PR-013 | MEDIUM | IN-SCOPE | R7 cross-plan overlap and carriers | `23yug-gek29` E-03 (`EventStream.emit`); `67bev-pux26` (`hash_file_checked`, `_inspect_local_target`, `resources.py`); `25tut-jev33` (`-1` return); `lint check.ipd-uncarried-obligation` | Several pending plans edit the same functions, and the deferred list had no carriers. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Sibling overlap rule in the checklist; eight deferred items, each with `Carrier` or `Carrier-Declined`. Recommendation strength: medium. |
| PR-014 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate paragraph | The gate lacked the scope fence, the honesty rule for benchmark numbers, conditional ownership of the transition, and dependents. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `23gew-hof80` | `complex` | `standard` | Tier Q3, Q4, and Q5 yes | yes |
| D-2 | Split the plan? | No | One plan per PERF item | Already a Set child; five independent single-file items; runner isolates each plan | yes |
| D-3 | How to parse only headers | `Distribution` wrapper that truncates `METADATA` | Hand-written RFC 822 parser | Standard library parsing kept; 0 of 217 mismatches measured | yes |
| D-4 | How to avoid eager `top_levels` | Lazy on first access | Gate by package mode | Index shared across modes; default mode reads the mapping | yes |
| D-5 | Edit `config.py` for E-02? | No; mirror the walk in `core.py` | Add a fast path to `find_local_config_dir` | Four other plans edit `config.py`; `_config_boot.py` already mirrors the walk | yes |
| D-6 | Deep event payloads in E-03 | Keep the sanitizer path via a shallow guard | Depend on `23yug-gek29` and encode everything | Keeps today's behavior without a cross-Set dependency | yes |
| D-7 | E-04 cache key | Held raw dict reference plus items snapshot | `id(run.config)` | `id` reuse and in-place edits | yes |
| D-8 | Speedup targets | Relative, same session | Absolute numbers from the assessment | Different machines and commits | yes |
| D-9 | Depend on `10gah-mar92` for `--only`? | No; run the full `--quick` sweep | Add `- Item-Dependencies: executed:10gah-mar92` | The sweep is short; a dependency would delay unrelated work | yes |

### Step S6

- Checked: whether the review's edits need another pass. No `E-*` or `V-*` item was added or removed, and `- Item-Dependencies:` did not change. `- Scope-Paths:` gained three test files, and E-01, E-02, E-03, and E-04 changed design, so another pass was required. I re-read the revised plan against R1 to R4, confirmed that `Run._merge_and_migrate`, `_raw_file_io_config`, `hash_file_checked`, `sample_hash_file_checked`, `test_inactive_policy_cache_invalidates_on_ancestor_config_change`, `test_deleted_cwd_degrades_safely_in_config_and_inactive_policy`, and `test_strict_json_sanitization_and_cycles_in_events_and_writer` exist, checked that each V-item names a code path and a runnable command, and ran `aw ipd lint --phase review-finalize`, which reported clean with one info (`IPD-Z603`, size guidance). No new finding.

AW-REVIEW: DONE


## Round 2

### Step P

- Checked: Complete text, front matter, Mermaid flowchart, `E-01`..`E-05`, `Project conventions`, `Findings`, `Proposed changes`, `Deferred / out of scope`, `Scope check`, `Required tests / validation`, `Spec / documentation sync`, `Open questions`, `V-01`..`V-05`, and `Approval and execution gate` of `.aw/records/plans/pending/20261128-a1128-perf-01-23gew-hof80-accelerate-startup-package-indexing-and-runtime-hot-paths.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`. Expanded first-use acronyms (`CRLF`, `PID`, `RSS`), normalized code citations to `path::Symbol` form, reconciled the E-03 deep-payload test contradiction with the Deferred section, and aligned baseline commands in `Required tests / validation` with the V-items.

### Proofreading

#### Changes

| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| E-01, V-01 | Omitted `locate_file` on `Distribution` wrapper, cut at `match.start()` (empty string on `\n\n`), suggested `_CACHE_LOCK` for nested lazy loads, and omitted shadowed-dist retention | Requires `locate_file` delegation, `match.start() + 1` slice, dedicated per-index lock (no nested `_CACHE_LOCK`), full `_DistInfo` and error-pair retention, eager `metadata_errors`, and value-level V-01 parity | PR-018; Requirements 5 and 6 |
| E-02, V-02 | Cited `_safe_home_dir()` as a `core.py` call, omitted `find_local_config_dir` monkeypatch guard, `S_ISREG` check, and dual-file probe in matched dir | Guards fast walk on unmodified `pubrun.config.find_local_config_dir`, cites `_config._safe_home_dir()`, requires `stat.S_ISREG` and probing both `.pubrun.toml` and `.config/pubrun/config.toml` in matched dir, and adds matching tests | PR-017; Requirements 5 and 7 |
| E-03, V-03 | Demanded asserting 2000-level payload "is dropped with a warning, as today" (contradicting HEAD `RecursionError` and Deferred) and assumed dict `payload` | Guards shallow check on non-container `event_type`/`name` and `payload is None or isinstance(payload, dict)`; updates deep-payload test to assert zero lines written and preserved sanitizer-path outcome across `23yug-gek29` merge orders | PR-015; Requirements 5, 6, and 10 |
| E-04, V-04 | Left cache return copy optional, omitted atomic tuple swap, and conflated `level="stat"` vs `level="hash"` symlink `os.stat` counts | Requires atomic `(raw, items, resolved)` tuple + shallow `dict(resolved)` copy, specifies symlink counts per entry point, and adds `sample_hash_file_checked` stat-count coverage | PR-019; Requirements 5 and 6 |
| E-05, V-05 | Guarded only `_get_tree_cpu_jiffies_linux` lambdas, missing zero-arg patches of `_poll_tree_rss` / `_poll_tree_cpu` | Guards both method layer (`_poll_tree_rss`, `_poll_tree_cpu` via `__func__`) and module helper layer, routes PID collection through `_get_linux_child_pids`, and expands `PID`/`RSS` | PR-016; Requirements 1 and 5 |
| Required tests / validation | Listed unused full `benchmarks/package_capture_bench.py` baseline and omitted V-03 baseline | Replaced unused command with V-03 10,000-emit baseline script | PR-020; Requirement 9 |

#### Issues

| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| (none) | - | No unresolved ambiguities remain after in-place revisions. | None | None | very strong |

### Step T

1. No. No spec, CLI option, output format, file format, or configuration key changes; every item must preserve identical manifest, `events.jsonl`, warning, and config outputs.
2. No. Does not touch code guarding private data, commits, worktree isolation, merges to main, or the sandbox.
3. Yes. Five execution items across four task groups spanning five independent runtime modules (`packages.py`, `core.py`, `events.py`, `file_io.py`, `resources.py`).
4. Yes. `- Scope-Paths:` explicitly lists all 11 source, test, and fixture files.
5. Yes. Mistakes in package indexing, inactive policy cache invalidation, event serialization, file stat/config caching, or resource tree polling can silently emit stale/wrong records, deadlock, or break existing monkeypatched tests.

AW-TIER: complex

### Step R1

- Checked: Re-verified every symbol, test function, benchmark flag, and sibling plan cited in `23gew-hof80` directly against the repository tree: `src/pubrun/capture/packages.py` (`_CACHE_LOCK`, `_DistInfo`, `_DistributionIndex`, `_extract_top_levels`, `_build_distribution_index`, `_get_distribution_index`), `src/pubrun/core.py` (`_inactive_policy`, `_INACTIVE_POLICY_CACHE`, `_USER_CONFIG_PATH_MEMO`, `_LOCAL_CONFIG_PATHS_MEMO`), `src/pubrun/config.py` (`_safe_home_dir`, `_dir_has_local_config`, `find_local_config_dir`, `_load_local_config_from_dir`), `src/pubrun/events.py` (`EventStream.emit`), `src/pubrun/writer.py` (`_sanitize_json_value`), `src/pubrun/bundle/redact.py` (`redact_events_jsonl_for_bundle`), `src/pubrun/capture/file_io.py` (`resolve_file_io_config`, `_raw_file_io_config`, `hash_file_checked`, `sample_hash_file_checked`, `_inspect_local_target`), `src/pubrun/capture/resources.py` (`_get_linux_child_pids`, `_get_tree_rss_linux`, `_get_tree_cpu_jiffies_linux`, `ResourceWatcher._poll_tree_rss`, `_poll_tree_cpu`, `_update_metrics`), `src/pubrun/tracker.py` (`Run._merge_and_migrate`), `benchmarks/scaling_bench.py`, `benchmarks/package_capture_bench.py`, `pyproject.toml`, `.github/workflows/ci.yml`, `tests/conftest.py`, all 20 named test files, and all 17 cited sibling plans. Caught inaccurate `_safe_home_dir()` attribution in E-02 (PR-017) and contradictory deep-payload claim in E-03 (PR-015).

### Step R2

- Checked: Ran `aw ipd lint --phase author --agent` (clean, 1 info `IPD-Z603`) before edits; verified 1:1 `E-01`..`E-05` -> `V-01`..`V-05` bijection, runtime-demonstration reachability for every V-item, `- Scope-Paths:` completeness, `- Item-Dependencies: none`, and the 5-point execution contract in `## Approval and execution gate`. Caught unsatisfiable deep-payload test in E-03 when executed before `23yug-gek29` (PR-015), broken monkeypatch compatibility for `_poll_tree_rss`/`_poll_tree_cpu` in E-05 (PR-016), ambiguous symlink `os.stat` count in E-04 (PR-019), and baseline script mismatch in `Required tests / validation` (PR-020).

### Step R3

- Checked: Full security and privacy rubric across all five items. No secrets, credentials, outbound calls, or redaction weakenings. Verified E-03's shallow guard protects `redact_events_jsonl_for_bundle` against unbounded nesting without bypassing `_sanitize_json_value` on non-dict or nested inputs (PR-015). Verified E-02 preserves `S_IWOTH` world-writable stop, `st_dev` mount boundary, `.git` stop, and home/global `.config` exclusion while fixing the dual-file cache invalidation hole (PR-017). Verified E-04 keeps broken-symlink detection intact and returns a shallow copy to prevent cache poisoning (PR-019).

### Step R4

- Checked: Engineering rubric (Correctness, Architecture/Operability, Anti-regression, Testing/Verification, KISS/UX, Right-sizing, Spec/Doc sync) with direct targeted probes:
  - **E-01 probe:** Verified on CPython 3.14 that `importlib.metadata.Distribution.metadata` chains `self.read_text('METADATA') or self.read_text('PKG-INFO') or self.read_text('')`, so slicing `\n\nName: foo` at `match.start()` yields `""` (falsy), whereas slicing to `match.start() + 1` stays truthy (`"\n"`) and matches `email.message_from_string` across all 7 tested edge cases (`long_body`, `crlf_folded`, `leading_blank_lf`, `leading_blank_single`, `leading_blank_crlf`, `whitespace_line`, `no_colon`). Also caught non-reentrant `_CACHE_LOCK` deadlock risk, missing `locate_file` ABC method for Python 3.8–3.11 / `mypy`, and shadowed-distribution loss if `module_to_dists` iterates only `by_normalized_name.values()` (PR-018).
  - **E-02:** Caught dual-file invalidation gap when `.pubrun.toml` and `.config/pubrun/config.toml` coexist, `S_ISREG` requirement for `.is_file()` parity, and monkeypatched `find_local_config_dir` fallback (PR-017).
  - **E-03 probe:** Verified directly on HEAD that `EventStream.emit` raises `RecursionError` on a 2000-level nested dict (matching `events.py:121` and Deferred, contradicting E-03 line 95) (PR-015).
  - **E-04:** Verified all `os.stat` call sites in `src/pubrun/capture/file_io.py` (lines 321, 709, 1096, 2170), confirmed `tests/test_file_registration.py:722-735` and `tests/test_file_io_provenance.py:278-279` patch both `os.stat` and `os.lstat`, and tightened cache copy/thread safety and symlink stat counts (PR-019).
  - **E-05:** Caught zero-argument monkeypatches of `_poll_tree_rss` and `_poll_tree_cpu` in `tests/test_exec_foundation.py:468,470` and `tests/test_new_features.py:398-401`, plus `_get_linux_child_pids` patch in `tests/test_runtime_safety.py:1207` (PR-016).
  - **Right-sizing & Spec/Doc sync:** 5 focused single-module items; internal speedups with no public API/config/schema changes; `docs/performance.md` deferral remains valid.

### Step R5

- Checked: Evaluated through all eight reviewer personas in `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`.
  - **QA/QC & Testing/Regression:** Caught unsatisfiable E-03 deep-payload assertion (PR-015), broken `_poll_tree_rss`/`_poll_tree_cpu` monkeypatch tests (PR-016), missing E-02 dual-file invalidation and E-01 shadowed-dist coverage (PR-017, PR-018), and symlink stat count clarity (PR-019).
  - **Architect & Software Engineer:** Caught non-reentrant `_CACHE_LOCK` deadlock and missing `locate_file` ABC override (PR-018), atomic cache tuple + shallow copy in `resolve_file_io_config` (PR-019), and clean `__func__` guard for method patches (PR-016).
  - **UI/UX, Power User, Novice, Stakeholder:** No public CLI/API/schema/warning changes; honest same-session relative targets and outstanding 3-OS CI matrix note preserved; wasted `package_capture_bench.py` baseline removed (PR-020).

### Step R6

- Checked: Decomposition assessment. `23gew-hof80` is already Order 01 of Set `a1128-perf` with 5 independent single-file items at right-sizing guidance (`IPD-Z603` info only). No split recommended.

### Step R7

- Checked: Cross-plan consistency across Set `a1128-perf` (`67pun-mut28`, `23gew-hof80`, `10gah-mar92`, `56pum-ciw49`) and cross-Set sibling `23yug-gek29` E-03. Disjoint Scope-Paths across all three children of `a1128-perf`, accurate dependency edges (`23gew-hof80` has none; `56pum-ciw49` waits on `executed:23gew-hof80` and `executed:10gah-mar92`), and E-03 now works cleanly regardless of whether `23yug-gek29` executes before or after `23gew-hof80` (PR-015).

### Step S5

- Checked: Open questions (none), all Round 2 findings (`PR-015`..`PR-020`), and carrier obligations on all Deferred items. All 6 findings had Low remediation risk and were fixed in place; all implementation choices are reversible internal choices recorded in `### Decisions` below. Zero open or blocking questions remain for the human.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-015 | BLOCKER | IN-SCOPE | R2/R4 E-03 correctness | `src/pubrun/events.py::EventStream.emit:120-126`; `23gew-hof80` E-03 vs Deferred; `23yug-gek29` E-03 | E-03 required asserting a 2000-level deep payload "is dropped with a warning, as today", contradicting HEAD (`EventStream.emit` catches only `(TypeError, ValueError, OverflowError)` and raises `RecursionError`, verified empirically) and Deferred (`23yug-gek29` E-03 owns catching `RecursionError`). Also omitted non-dict `payload` / container `name` guard in the shallow check. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Guarded the shallow check on `payload is None or isinstance(payload, dict)` and non-container `event_type`/`name`, and rewrote the E-03/V-03 deep-payload test to assert zero lines written and preserved sanitizer-path outcome across both `23yug-gek29` merge orders. Recommendation strength: strong. |
| PR-016 | HIGH | IN-SCOPE | R2/R4 E-05 test compatibility | `tests/test_exec_foundation.py:468,470` (`w_after._poll_tree_rss = lambda: 0`, `_poll_tree_cpu = lambda: 0.0`); `tests/test_new_features.py::TestResourceWatcherTreeScope.test_tree_scope_manifest_fields:398-401`; `tests/test_runtime_safety.py:1207` | E-05 passed `tree_pids` from `_update_metrics` through `_poll_tree_rss` and `_poll_tree_cpu` while only guarding zero-argument patches on `_get_tree_cpu_jiffies_linux`. Existing class-level and instance-level zero-arg monkeypatches on `_poll_tree_rss` and `_poll_tree_cpu` would raise `TypeError` (silently swallowed in `_update_metrics`, breaking `test_tree_scope_manifest_fields`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-05/V-05 to guard both the method layer (`_poll_tree_rss`, `_poll_tree_cpu` via `__func__` identity) and the module helper layer, skip pre-collecting PIDs when both methods are patched, and route collection through `_get_linux_child_pids`. Recommendation strength: strong. |
| PR-017 | HIGH | IN-SCOPE | R4 E-02 cache correctness | `src/pubrun/core.py::_inactive_policy:127-163`; `src/pubrun/config.py::_safe_home_dir:137`, `_dir_has_local_config:170-188`, `find_local_config_dir:191-257`, `_load_local_config_from_dir:260-289` | E-02 misattributed `_safe_home_dir()` to `core.py`, bypassed monkeypatched `config.find_local_config_dir`, did not require `stat.S_ISREG` for `.is_file()` parity, and did not require probing `.config/pubrun/config.toml` when `.pubrun.toml` matches in the same directory (which `_load_local_config_from_dir` merges and current `core.py:147-148` stats). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-02/V-02 to guard the fast walk on unmodified `pubrun.config.find_local_config_dir`, cite `_config._safe_home_dir()`, require `stat.S_ISREG`, probe both local config files in a matched directory before stopping, handle `.git` files/dirs and `step > 0` rules, and add tests for each case. Recommendation strength: strong. |
| PR-018 | HIGH | IN-SCOPE | R4 E-01 concurrency & parity | `src/pubrun/capture/packages.py::_CACHE_LOCK:155`, `_build_distribution_index:614-623,714-718`; stdlib `importlib.metadata.Distribution.metadata` | Four E-01 bugs: (1) guarding both `_DistributionIndex` and `_DistInfo.top_levels` with non-reentrant `_CACHE_LOCK` deadlocks; (2) omitting `locate_file` on the `Distribution` subclass fails Python 3.8–3.11 ABC and `mypy`; (3) cutting `\n\nName: ...` at `match.start()` yields falsy `""`, falling through to `PKG-INFO`; (4) building `module_to_dists` from `by_normalized_name.values()` drops shadowed distributions, and `metadata_errors` must stay eagerly populated. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-01/V-01 to require `locate_file`, `match.start() + 1` slicing (verified on 7 edge cases), a dedicated per-index lock (no nested `_CACHE_LOCK`), retaining all `_DistInfo` and error pairs for lazy maps with eager `metadata_errors`, and value-level V-01 parity. Recommendation strength: strong. |
| PR-019 | MEDIUM | IN-SCOPE | R2/R4 E-04 cache safety & tests | `src/pubrun/capture/file_io.py::resolve_file_io_config:221`, `hash_file_checked:685-728`, `sample_hash_file_checked:1073-1114`, `_inspect_local_target:2133-2204` | E-04 left returning a copy of the cached `resolve_file_io_config` dict optional, omitted atomic tuple assignment for thread safety, did not distinguish symlink `os.stat` counts at `level="stat"` (1) vs `level="hash"` (2 via `register_input`), and omitted `sample_hash_file_checked` stat-count coverage. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated E-04/V-04 to require an atomic `(raw, items, resolved)` cache tuple, always return `dict(resolved)`, specify exact symlink `os.stat` counts per entry point, and cover `sample_hash_file_checked` and returned-dict mutation safety. Recommendation strength: strong. |
| PR-020 | LOW | IN-SCOPE | R2 validation consistency | `23gew-hof80` Required tests / validation vs V-01..V-05; `benchmarks/package_capture_bench.py:526-532` | Baseline instructions asked to run full `benchmarks/package_capture_bench.py` (consumed by no V-item) while omitting the V-03 10,000-emit baseline script. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the unused `package_capture_bench.py` baseline with the V-03 10,000-emit baseline script so every baseline command maps to a V-item. Recommendation strength: medium. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-10 | How to test deep payloads in E-03 across `23yug-gek29` merge orders | Assert zero lines written to `events.jsonl` and accept either `RecursionError` (pre-`23yug-gek29`) or drop warning (post-`23yug-gek29`) | Add `- Item-Dependencies: executed:23yug-gek29` or pull `RecursionError` handling into `23gew-hof80` | `src/pubrun/events.py:121`, `23yug-gek29` E-03, and `23gew-hof80` Deferred keep cross-Set independence | yes |
| D-11 | How to slice `METADATA` headers in E-01 | Slice to `match.start() + 1` (keeping trailing `\n`) and cover `METADATA`, `PKG-INFO`, and `""` | Slice to `match.start()` | CPython `Distribution.metadata` `or`-chain treats `""` as falsy; 7-case probe confirmed `match.start() + 1` parity | yes |
| D-12 | How to guard E-05 method/helper monkeypatches | Check bound method `__func__` and module helper identity against saved defaults | Inspect signatures with `inspect.signature` on every poll | Zero per-poll overhead; preserves `tests/test_new_features.py:398-401`, `tests/test_exec_foundation.py:468,470`, `tests/test_capture.py:733`, and `tests/test_env_capture.py:393` | yes |
| D-13 | Should `resolve_file_io_config` always return a copy? | Yes, shallow `dict(resolved)` copy | Return shared cached dict and document callers as read-only | `resolve_file_io_config` is a public-named helper; shallow copy of 13 scalars prevents cache poisoning at negligible cost | yes |

### Step S6

- Checked: Whether Round 2 edits require another pass. No `E-*` or `V-*` items were added or removed, `- Scope-Paths:` and `- Item-Dependencies:` did not change, every edited E-item was swept into its matching V-item and `Required tests / validation`, all 6 Round 2 findings are `FIXED`, and `aw ipd lint --phase review-finalize --agent` will be verified before committing.

AW-REVIEW: DONE
