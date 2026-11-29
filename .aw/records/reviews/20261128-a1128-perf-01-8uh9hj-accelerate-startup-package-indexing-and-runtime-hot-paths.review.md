# Review findings: ipd 8uh9hj

- Subject-Id: 8uh9hj
- Subject-Type: ipd
- Reviewed-At: 2026-11-29
- Reviewer: OpenCode (Claude Opus 5.5)
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-perf-01-8uh9hj-accelerate-startup-package-indexing-and-runtime-hot-paths.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan packed each item into one long expected-outcome sentence, used unmeasurable targets ("substantially", "materially reduced", "well below"), contradicted itself on folded headers, and cited two functions by names that do not exist. The Goal was one sentence listing five deliverables. The diagram was kept and extended to show that every path must leave output unchanged.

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

- Checked: whether a modest executor can perform each item and produce each V-item's evidence. V-02 and V-04 called `scaling_bench.py --only`, which does not exist at this plan's base; it is added by sibling `d30p1u` E-04, on which this plan does not depend (PR-008). V-01 asked to run `_build_distribution_index` "in modes", but the function takes only a fingerprint (PR-008). The targets compared against numbers measured on another machine at another commit (PR-009). E-04's false dependency on E-03 would have serialized unrelated items (PR-005). The executor needs explicit lists of tests that monkeypatch these functions, because the obvious refactors break them: `_CountingPathDistribution` in `tests/test_package_resolution.py` overrides `metadata`; tests patch `Path.cwd` and `Path.home` for `_inactive_policy`; tests patch both `os.stat` and `os.lstat` in `tests/test_file_registration.py` and `tests/test_file_io_provenance.py`; tests replace `_get_tree_cpu_jiffies_linux` with a zero-argument lambda in `tests/test_capture.py` and `tests/test_env_capture.py` (PR-006, PR-011). The revised items name each one.

### Step R3

- Checked: safety and data-integrity effects. E-03 as written would have let the strict encoder write payloads nested 1100 to 20000 levels deep that the sanitizer rejects today; `bundle/redact.py::redact_events_jsonl_for_bundle` then fails on them with `RecursionError`, so a speedup would have broken bundle export for those runs (PR-003). E-04's `id(run.config)` key could return a stale config after garbage collection reuses an id, or after in-place edits (PR-004). E-04's `st = lst` change keeps the symlink branch and the `broken symlink` detail; the deferred time-of-check race stays with `skc8er`. No item changes redaction rules, file contents read, or what is written.

### Step R4

- Checked: whether each design delivers its claimed gain without changing output. Direct measurements on this machine (CPython 3.14): `dist.metadata` for 217 distributions took 82 ms; a header-only `importlib.metadata.Distribution` wrapper took 49 ms with 0 of 217 field mismatches, and matched the full parse for a leading blank line, a whitespace-only line, a header line without a colon, and a CRLF folded `Requires-Dist`. Gating `top_levels` by mode would save nothing, because the cached index is shared by every mode and the default `imported-only` mode reads the module mapping (PR-001). The `_inactive_policy` check took 129 to 142 us at depth 1 and 453 us at 8 levels; a string/`os.stat` probe of the same files took 18 us and 99 us with parity on create, `.git`, world-writable, and restore. A per-`(cwd, home)` cached ancestor list, as originally proposed, would miss a `.git` directory or a world-writable ancestor appearing later (PR-007). The guarded encoder took 7.7 us versus 21.1 us per record with identical output, and NaN, infinity, and NaN dict keys still became `null` through the fallback. `resolve_file_io_config` took 3.0 us per call. With 8 children, two tree walks took 1311 us versus 840 us with one; the default `scope = "process"` and 15-second interval keep this gain small (Findings PERF-07 severity lowered to Low).

### Step R5

- Checked: the plan through the eight reviewer personas in `.aw/system/workflows/release-review/00-run-protocol.md` (Review mindset). QA / QC: the encoder and cache designs could produce wrong or stale output (PR-003, PR-004). Testing expert: no V-item proved output parity, and suites that monkeypatch the changed functions were not run (PR-008, PR-011). UI / UX: no user-facing text changes; warning text is required to stay identical. Architect: E-02 mirrors the config walk inside `core.py` rather than editing `config.py`, which four other plans edit; the duplication is recorded as a decision (D-5). Software engineer: wrong function names, a false dependency, and an incompatible helper signature change (PR-005, PR-006). Power user: `[resources] scope = "tree"` users get the E-05 gain; deep event payloads keep today's drop behavior. Security: no redaction or share-safety change; PR-003 protects bundle export. Release engineer: the 3-OS by Python 3.8 to 3.14 CI matrix is required for capture-engine changes and is now recorded as outstanding until the maintainer pushes (PR-011).

### Step R6

- Checked: whether the plan should be split. It is already a child of Set `a1128-perf` with five independent single-file E-items and no internal dependencies, at the right-sizing guidance of about five E-items; `IPD-Z603` reports info only. Splitting further would add five orchestrator rows for no isolation gain, since the runner already isolates each plan. Recorded as decision D-2, not a finding.

### Step R7

- Checked: Set `a1128-perf` and plans in other Sets that edit the same modules. Orchestrator `9ptewu` lists `8uh9hj` as Order 01 with no dependency; its completion criteria require the children to "meet their measured speedup targets", which the revised E-items now define as same-session relative targets. Sibling `d30p1u` owns `benchmarks/scaling_bench.py` and `_bench/harness.py`, so this plan runs the full `--quick` sweep rather than depending on `--only` (D-9). Sibling `6i97se` depends on `executed:8uh9hj` and `executed:d30p1u` and owns the combined Set benchmark. No file overlap exists inside the Set. Outside the Set, `8g5pa9` E-03 edits `EventStream.emit`; `ohej4n`, `piuxhc`, `hs7ist`, `skc8er`, `1vjfcg`, and `u658v4` edit `file_io.py`; `kvwplo`, `ohej4n`, `7et7z8`, `mcm1er`, and `u658v4` edit `resources.py`; `cs3zg3`, `ycln5u`, `vyqd2t`, and `ogpfbh` edit `config.py` (PR-013).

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
| PR-008 | HIGH | IN-SCOPE | R2 executability | `benchmarks/scaling_bench.py` accepts `--quick`, `--workdir`, `--json-out` only; `--only` comes from `d30p1u` E-04; `_build_distribution_index(fingerprint)` takes no mode | V-02 and V-04 cannot run as written, and V-01 asks for a mode argument that does not exist. No V-item proved output parity. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | V-items run the full `--quick` sweep and read the named rows; V-01 prints a digest of the full index before and after. Recommendation strength: strong. |
| PR-009 | MEDIUM | IN-SCOPE | R2 verifiability | Findings labeled "HEAD `43ca5b7f503e`" with author-machine numbers; V-01 ">3x", V-02 "materially reduced" | Targets compared against numbers from another machine and commit, or were not measurable. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Baseline measured first in the same session; targets are relative (25 or 30 percent, or lower for E-04); Findings label both measurement sets. Recommendation strength: medium. |
| PR-010 | MEDIUM | UNDER-SCOPE | Scope-Paths | E-03 tests belong in `tests/test_events.py`, E-05 tests in `tests/test_resources.py`; `tests/conftest.py` resets `_INACTIVE_POLICY_CACHE` and related memos | Three files the items must edit were not declared. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added to Scope-Paths; contract allows `--scope-ack` for `conftest.py` if unused. Recommendation strength: strong. |
| PR-011 | MEDIUM | UNDER-SCOPE | R2 validation | `.github/workflows/ci.yml` runs `pytest tests/ -v -p randomly` and three `mypy` platforms; suites that patch these functions include `test_edge_cases.py`, `test_file_io_provenance.py`, `test_sample_hash.py`, `test_capture_engine_bugs.py`, `test_exec_foundation.py`, `test_new_features.py` | Validation omitted the full suite, type checks, the CI matrix, and thirteen suites that exercise the changed functions. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required tests and V-items list the suites, CI commands, and the outstanding matrix check. Recommendation strength: strong. |
| PR-012 | LOW | IN-SCOPE | Conventions accuracy | `pyproject.toml` `requires-python = ">=3.8"` and conditional `tomli`; `docs/performance.md` has no "~70%" claim | The conventions section misstated the Python floor, the dependency list, and a doc claim. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Corrected from the files. Recommendation strength: medium. |
| PR-013 | MEDIUM | IN-SCOPE | R7 cross-plan overlap and carriers | `8g5pa9` E-03 (`EventStream.emit`); `ohej4n` (`hash_file_checked`, `_inspect_local_target`, `resources.py`); `kvwplo` (`-1` return); `lint check.ipd-uncarried-obligation` | Several pending plans edit the same functions, and the deferred list had no carriers. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Sibling overlap rule in the checklist; eight deferred items, each with `Carrier` or `Carrier-Declined`. Recommendation strength: medium. |
| PR-014 | MEDIUM | UNDER-SCOPE | S7 execution contract | Original gate paragraph | The gate lacked the scope fence, the honesty rule for benchmark numbers, conditional ownership of the transition, and dependents. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `8uh9hj` | `complex` | `standard` | Tier Q3, Q4, and Q5 yes | yes |
| D-2 | Split the plan? | No | One plan per PERF item | Already a Set child; five independent single-file items; runner isolates each plan | yes |
| D-3 | How to parse only headers | `Distribution` wrapper that truncates `METADATA` | Hand-written RFC 822 parser | Standard library parsing kept; 0 of 217 mismatches measured | yes |
| D-4 | How to avoid eager `top_levels` | Lazy on first access | Gate by package mode | Index shared across modes; default mode reads the mapping | yes |
| D-5 | Edit `config.py` for E-02? | No; mirror the walk in `core.py` | Add a fast path to `find_local_config_dir` | Four other plans edit `config.py`; `_config_boot.py` already mirrors the walk | yes |
| D-6 | Deep event payloads in E-03 | Keep the sanitizer path via a shallow guard | Depend on `8g5pa9` and encode everything | Keeps today's behavior without a cross-Set dependency | yes |
| D-7 | E-04 cache key | Held raw dict reference plus items snapshot | `id(run.config)` | `id` reuse and in-place edits | yes |
| D-8 | Speedup targets | Relative, same session | Absolute numbers from the assessment | Different machines and commits | yes |
| D-9 | Depend on `d30p1u` for `--only`? | No; run the full `--quick` sweep | Add `- Item-Dependencies: executed:d30p1u` | The sweep is short; a dependency would delay unrelated work | yes |

### Step S6

- Checked: whether the review's edits need another pass. No `E-*` or `V-*` item was added or removed, and `- Item-Dependencies:` did not change. `- Scope-Paths:` gained three test files, and E-01, E-02, E-03, and E-04 changed design, so another pass was required. I re-read the revised plan against R1 to R4, confirmed that `Run._merge_and_migrate`, `_raw_file_io_config`, `hash_file_checked`, `sample_hash_file_checked`, `test_inactive_policy_cache_invalidates_on_ancestor_config_change`, `test_deleted_cwd_degrades_safely_in_config_and_inactive_policy`, and `test_strict_json_sanitization_and_cycles_in_events_and_writer` exist, checked that each V-item names a code path and a runnable command, and ran `aw ipd lint --phase review-finalize`, which reported clean with one info (`IPD-Z603`, size guidance). No new finding.

AW-REVIEW: DONE
