# IPD: Optimize bundle redaction and share-safety scanning

- Date: 2026-11-28
- Kind: child
- Concern: performance
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, src/pubrun/_bench/harness.py, benchmarks/scaling_bench.py, tests/test_bundle_redact.py, tests/test_bundle_share_safety.py
- Item-Dependencies: none
- Status: to-review
- Work-Kind: chore
- Priority: high
- Set: a1128-perf
- Order: 2
- Highest E allocated: 04
- Author: Antigravity
- Id: d30p1u

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 /assess performance (Antigravity): assessed; proposed 2 performance fixes (PERF-02, PERF-09) in 4 execution steps.

## Goal

Eliminate per-string regex recompilation, per-string needle sorting, and 22x repeated marker splitting in `pubrun.bundle.redact`, `pubrun.bundle.share_safety`, and `pubrun._bench.harness`, and add a `bundle_redact_and_verify` scaling scenario to `benchmarks/scaling_bench.py` so multi-megabyte log and event bundle exports stay fast and never regress.

```mermaid
flowchart LR
    IC["IdentityContext (precompiled boundary regexes + sorted literals)"]
    R["bundle.redact._scrub_string (single _MARKER_SPLIT_RE split per string)"]
    SS["bundle.share_safety._scan_string_rules (combined fast-reject regex + per-rule attribution)"]
    B["benchmarks/scaling_bench.py (bundle_redact_and_verify regression guard)"]

    IC --> R
    IC --> SS
    R --> B
    SS --> B
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Precompiled identity and token matchers (PERF-02)

- [ ] E-01 Cache precompiled needle regexes and sorted literal tables on `IdentityContext` in `src/pubrun/bundle/share_safety.py`
  - Depends on: none
  - Expected outcome: `src/pubrun/bundle/share_safety.py::IdentityContext` (or a private cached helper keyed by `IdentityContext` values / `@functools.cached_property` on the frozen dataclass) builds once per context: (a) a precompiled identifier-boundary union regex for `usernames`, (b) a precompiled identifier-boundary union regex for `hostnames`, (c) a combined longest-first identifier-boundary regex for `usernames | hostnames`, and (d) the deduplicated longest-first literal table `(home_dirs + extra_literals)`. `_matches_identity_needles` uses these cached matchers instead of calling `re.escape` and `re.search` per username/hostname on every segment, and `_scan_string_rules` uses a module-level combined high-confidence token fast-reject regex (falling back to per-rule `_HIGH_CONFIDENCE_TOKEN_REGEXES` only when the combined regex matches) so clean text skips 10 separate regex scans per segment.
  - Execution state: pending

- [ ] E-02 Refactor `src/pubrun/bundle/redact.py::_scrub_string` to split on `_MARKER_SPLIT_RE` once per string and reuse `IdentityContext` compiled matchers
  - Depends on: E-01
  - Expected outcome: `src/pubrun/bundle/redact.py::_scrub_string` replaces ~22 consecutive `_apply_marker_safe` calls (each calling `_MARKER_SPLIT_RE.split(text)`) with a single `_MARKER_SPLIT_RE.split` pass over the non-marker segments, reusing the precompiled boundary regex and sorted literal table from `IdentityContext` rather than re-sorting `literal_pairs`/`bare_needles` and calling `re.compile` inside inner loops. All redaction categories, replacement markers (`[REDACTED]` / `<redacted>`), priority ordering (URI userinfo, home paths, bearer/token patterns, home/extra literals, extra patterns, bare usernames/hostnames), and `counts` increments remain behaviorally identical, verified by `tests/test_bundle_redact.py` and `tests/test_bundle_share_safety.py`.
  - Execution state: pending

- [ ] E-03 Precompile boundary regexes once per scrub call in `src/pubrun/_bench/harness.py::_scrub_pii_substrings`
  - Depends on: none
  - Expected outcome: `src/pubrun/_bench/harness.py::_scrub_pii_substrings` precompiles the non-path needle boundary regexes once before walking the JSON tree and passes the precompiled `(is_path, needle_or_pattern)` sequence into `_scrub_segment` instead of calling `re.split(r"(?<![A-Za-z0-9_])" + re.escape(needle) + ...)` on every string segment.
  - Execution state: pending

### Task group 2: Scaling benchmark coverage and behavioral regression tests (PERF-09)

- [ ] E-04 Add a `bundle_redact_and_verify` scaling scenario to `benchmarks/scaling_bench.py` and edge-case/parity tests in `tests/test_bundle_redact.py` and `tests/test_bundle_share_safety.py`
  - Depends on: E-01, E-02
  - Expected outcome: `benchmarks/scaling_bench.py` includes a `bundle_redact_and_verify` scenario timing `redact_manifest_for_bundle`, `redact_events_jsonl_for_bundle`, `redact_text_for_bundle` (multi-thousand-line console log), and `check_manifest_share_safe`/`check_text_share_safe` on realistic synthetic payloads. `tests/test_bundle_redact.py` and `tests/test_bundle_share_safety.py` cover overlapping username/hostname needles (longest-first precedence), regex metacharacters in usernames/hostnames/extra literals, marker preservation (`[REDACTED]`/`<redacted>` never rescanned or corrupted), and multi-rule token attribution parity.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `pubrun.bundle.share_safety` is fail-closed and non-echoing: `ShareSafetyFinding` messages must never echo raw leaked paths, usernames, hostnames, or tokens.
- `IdentityContext` is a `@dataclass(frozen=True)` with tuple fields (`home_dirs`, `usernames`, `hostnames`, `extra_literals`, `extra_patterns`), making it hashable/cache-friendly (note: `cached_property` on a frozen dataclass without `slots=True` or a module-level `@lru_cache` helper keyed on the frozen tuple fields both keep `IdentityContext` immutable).
- `benchmarks/scaling_bench.py` provides `--quick` and `--only <scenario>` CLI options for rapid regression checks.

## Findings

| ID | Severity | Remediation Risk | Symbol / Location | Empirical Measurement (HEAD `43ca5b7f503e`) |
|---|---|---|---|---|
| PERF-02 | High | Low | `src/pubrun/bundle/redact.py::_scrub_string`, `src/pubrun/bundle/share_safety.py` (`_matches_identity_needles`, `_scan_string_rules`), `src/pubrun/_bench/harness.py::_scrub_segment` | `redact_manifest_for_bundle` (1 manifest, ~1,400 strings): 248.75 ms (22,790 `_apply_marker_safe` calls, 24,131 `_MARKER_SPLIT_RE.split` calls). `redact_events_jsonl_for_bundle` (1,000 events): 893.97 ms (66,000 `_apply_marker_safe` calls, 54,000 `re._compile` calls). `redact_text_for_bundle` (5,000 lines / 589 KB): 1,592.21 ms (110,000 `_apply_marker_safe` calls; extrapolates to ~135 s for a 50 MiB `_DEFAULT_MAX_LOG_BYTES` log). `check_manifest_share_safe` + `check_text_share_safe`: 897.90 ms (127,620 `re.escape` + 127,620 `re._compile` calls, 400,586 `re.Pattern.search` calls). |
| PERF-09 | Low | Low | `benchmarks/scaling_bench.py` | Existing scaling benchmark covers `file_io`, `run_scan_lookup`, `inactive_hot_path`, and `large_manifest_diff`, with zero coverage of bundle redaction or share-safety scanning. |

## Proposed changes (ordered, validatable)

1. `src/pubrun/bundle/share_safety.py`: Add a cached compiled-matcher builder (`_get_compiled_identity_matchers(identity)` or cached fields on `IdentityContext`) plus a combined module-level `_ANY_HIGH_CONFIDENCE_TOKEN_RE` fast-reject regex used in `_scan_string_rules` before iterating `_HIGH_CONFIDENCE_TOKEN_REGEXES`.
2. `src/pubrun/bundle/redact.py`: Refactor `_scrub_string` to split on `_MARKER_SPLIT_RE` once (only if `"<redacted>"` or `"[REDACTED]"` is present in `text`, avoiding even a single split when no marker exists!) and transform each non-marker segment sequentially through URI, home-path, token, literal, extra-pattern, and bare-identity steps, using the cached sorted literals and compiled boundary regex from `IdentityContext`. Preserve exact per-category `counts` and marker-safety (newly inserted `[REDACTED]` markers from earlier steps must not be matched by later steps on the same segment; split/segment or run each step only on untouched spans).
3. `src/pubrun/_bench/harness.py`: Precompile non-path needle regexes once in `_scrub_pii_substrings` before tree traversal.
4. `benchmarks/scaling_bench.py`, `tests/test_bundle_redact.py`, `tests/test_bundle_share_safety.py`: Add the `bundle_redact_and_verify` scaling scenario and targeted redaction/share-safety parity tests.

## Deferred / out of scope (with reason)

- Streaming two-pass bundle export (`src/pubrun/bundle/export.py::export_bundle`, PERF-10): deferred in orchestrator `9ptewu` (Medium-High Remediation Risk: `complexity`/`security`).
- Startup, runtime hot paths, CLI scanning, reconciliation, and TUI: handled in sibling child IPDs `8uh9hj` and `6i97se`.

## Scope check

- Over-scope: none. All 6 Scope-Paths belong directly to bundle redaction, share safety, benchmark redaction, and scaling benchmarks.
- Under-scope: none. Marker-safety invariant (inserted markers must never be corrupted by short usernames such as `ed` or `act`) is explicitly preserved and tested.

## Required tests / validation

- Targeted unit tests: `pytest tests/test_bundle_redact.py tests/test_bundle_share_safety.py tests/test_bundle_export.py tests/test_bundle_rocrate.py tests/test_bundle_cli.py benchmarks/test_benchmarks.py benchmarks/test_share_safety.py`
- Benchmark verification: `python3 benchmarks/scaling_bench.py --quick --only bundle_redact_and_verify` and direct timing comparison on the 5,000-line log + 1,000-event + manifest workload.

## Spec / documentation sync

N/A with reason: internal optimization preserves all bundle redaction, share-safety finding schema, and RO-Crate contracts.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output of `pytest tests/test_bundle_share_safety.py` (all passing) AND pasted timing output of `check_manifest_share_safe` + `check_text_share_safe` on a manifest plus 5,000-line console log showing >=5x speedup over the 897.90 ms baseline with zero false negatives on injected leak fixtures.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted output of `pytest tests/test_bundle_redact.py tests/test_bundle_export.py tests/test_bundle_cli.py` (all passing) AND pasted timing output of `redact_manifest_for_bundle`, `redact_events_jsonl_for_bundle` (1,000 events), and `redact_text_for_bundle` (5,000 lines) showing >=5x speedup over the 248.75 ms / 893.97 ms / 1,592.21 ms baselines.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output of `pytest benchmarks/test_benchmarks.py benchmarks/test_share_safety.py` (all passing) confirming `redact_result` preserves exact benchmark redaction and marker-safety behavior.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted output of `python3 benchmarks/scaling_bench.py --quick --only bundle_redact_and_verify` executing cleanly and reporting per-operation timings, plus pasted `pytest tests/test_bundle_redact.py tests/test_bundle_share_safety.py` showing all new edge-case tests pass.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Requires explicit human approval (`- Status: approved`) before execution. Follow `AGENTS.md`: commit only listed `Scope-Paths` via `aw commit`, paste real runner output for every `V-*` item, move this plan to `.aw/records/plans/executed/` as a post-gate lifecycle transaction, and never tag or push without explicit human instruction.
