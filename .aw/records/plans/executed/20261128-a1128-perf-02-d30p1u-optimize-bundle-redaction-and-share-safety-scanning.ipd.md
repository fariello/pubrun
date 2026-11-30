# IPD: Optimize bundle redaction and share-safety scanning

- Date: 2026-11-28
- Kind: child
- Concern: performance
- Scope: whole project (pubrun)
- Scope-Paths: src/pubrun/bundle/share_safety.py, src/pubrun/bundle/redact.py, src/pubrun/_bench/harness.py, benchmarks/scaling_bench.py, benchmarks/README.md, tests/test_bundle_redact.py, tests/test_bundle_share_safety.py, tests/test_benchmark_intake_bugs.py, tests/test_compatibility.py
- Scope-Exceeded: .aw/records/backlog/open/20261130-3tym2t-01-3tym2t-fix-mypy-platform-win32-os-killpg-attr-defined-err.backlog.md (defect-report backlog carrier 3tym2t filed per runner prompt auto-reconciled by aw agy run)
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Work-Kind: chore
- Priority: high
- Set: a1128-perf
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: d30p1u

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-11-30 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: d30p1u verified (set a1128-perf, attempt 1). [Scope reconciliation - out-of-scope .aw/records/backlog/open/20261130-3tym2t-01-3tym2t-fix-mypy-platform-win32-os-killpg-attr-defined-err.backlog.md: defect-report backlog carrier 3tym2t filed per runner prompt (auto-reconciled by aw agy run)]
- 2026-11-30 approved (aw set): status set to approved
- 2026-11-29 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-018..PR-020
- 2026-11-29 to-review (aw set): demoted reviewed -> to-review: gemini-4-neon-low was not good enough gemini-4-neon-high said so.
- 2026-11-29 /plan-review (Claude Opus 5.5): APPROVE WITH REVISIONS APPLIED; PR-001..PR-017 (16 fixed, 1 no change needed); split E-04 into E-04 and E-05; review record `.aw/records/reviews/20261128-a1128-perf-02-d30p1u-optimize-bundle-redaction-and-share-safety-scanning.review.md`.
- 2026-11-28 /assess performance (Antigravity): assessed; proposed 2 performance fixes (PERF-02, PERF-09) in 4 execution steps.

## Goal

Make bundle redaction and share-safety scanning faster without changing any output. Bundle export (`pubrun.bundle.export.export_bundle`) redacts every manifest, `events.jsonl` stream, and console log it packs, and then scans every member for leaks. Both passes run a long chain of regular expressions (regexes) on every string.

1. Share-safety detection (`src/pubrun/bundle/share_safety.py`) stops compiling a new regex for every username and hostname on every string segment. It uses one cached, precompiled username regex and one cached hostname regex per `IdentityContext`.
2. Redaction (`src/pubrun/bundle/redact.py::_scrub_string`) stops splitting each string around redaction markers when the string holds no marker, and skips each step whose literal or built-in regex cannot match. It reuses cached, precompiled per-needle regexes instead of sorting and compiling them on every call.
3. Benchmark result redaction (`src/pubrun/_bench/harness.py::_scrub_pii_substrings`) compiles its needle regexes once per call instead of once per string segment.
4. `benchmarks/scaling_bench.py` gains a `bundle_redact_and_verify` scenario and an `--only` flag, so the speedups are measured before and after and future regressions are visible.

Constraint on every item: redacted text, redaction `counts`, share-safety findings (rule ids, locations, messages, order), and the `safe` flag stay byte-for-byte identical for every input.

```mermaid
flowchart LR
    B4["E-04 scaling_bench.py: bundle_redact_and_verify scenario, --only, output digests"]
    IC["E-01 IdentityContext cached matchers; _matches_identity_needles uses username and hostname union regexes"]
    R["E-02 redact._scrub_string: same step order, no-marker fast path, exact skip guards, cached per-needle regexes"]
    H["E-03 _bench.harness._scrub_pii_substrings: needle regexes compiled once per call"]
    T["E-05 test_compatibility.py smoke test and benchmarks/README.md"]
    O["Identical redacted text, counts, findings, and safe flag"]

    B4 -->|before numbers| IC
    B4 --> T
    IC --> R
    R -->|after numbers and digests| B4
    IC --> O
    R --> O
    H --> O
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Execution order: E-04 first (it provides the measurement tool and the "before" numbers), then E-01, then E-02. E-03 and E-05 are independent of E-01 and E-02 and may run at any time after their own dependencies.

Characterization rule (applies to E-01, E-02, and E-03): before you edit the production function, add the item's characterization tests, run them against the unchanged code, and confirm they pass. Only then edit the code and run them again. A characterization test pins today's output for a tricky input, so a refactor that changes output fails immediately. Tests call functions and assert on returned values; they never read source code.

Sibling overlap rule (applies to every item): other pending plans edit the same functions. Re-read each function at execution time and keep every change those plans have already landed.

- `gjtlc8` (E-04, Set `a1128-bugs`) adds a multi-line PEM private-key block step to `_redact_multiline_diagnostic` (before splitting into lines) and `_scrub_string` (before the token loop) in `src/pubrun/bundle/redact.py`, and `gjtlc8` E-01 tightens `_OPENAI_KEY_RE` with `(?<![A-Za-z0-9])` (still compatible with E-02's skip guard). If the PEM step exists when you execute, keep it at its exact position.
- `wr3nlm` (E-01 and E-02, Set `a1128-edge`) edits `_is_safe_redacted_value`, `IdentityContext.from_manifest_and_runtime`, `_scrub_json_tree`, and `redact_events_jsonl_for_bundle` in `share_safety.py` and `redact.py`; preserve those changes if already landed.
- `lmu6rh` (Set `a1128-compat`) adds needles in `IdentityContext.from_manifest_and_runtime`. E-01's cached matchers are computed from the context's fields, so they pick up new needles without change.
- `d4fpad` (E-01, Set `a1128-bugs`) and `386ej4` (Set `a1128-edge`) change which needles `redact_result` in `src/pubrun/_bench/harness.py` builds. E-03 must not change `redact_result` or the signature `_scrub_pii_substrings(obj: Any, needles: Sequence[str]) -> Any`.
- If new entries have been added to `_HIGH_CONFIDENCE_TOKEN_REGEXES`, apply the E-02 guard rule to them only if they meet its condition.

### Task group 1: Precompiled identity and token matchers (PERF-02)

- [x] E-01 Cache precompiled identity matchers on `IdentityContext` and use them in `_matches_identity_needles`, in `src/pubrun/bundle/share_safety.py`, with characterization tests in `tests/test_bundle_share_safety.py`
  - Depends on: E-04
  - Cache: add `functools.cached_property` members to the frozen dataclass `IdentityContext` (`src/pubrun/bundle/share_safety.py:809`). `cached_property` stores the value in the instance `__dict__`, so it works on a frozen dataclass without slots, does not change equality, hashing, or `repr`, and exists on Python 3.8. Do not use a module-level `functools.lru_cache` keyed on the context: it keeps contexts alive and fails if a caller passes list fields. The cached members are:
    - `_username_union_re`: `re.compile(r"(?<![A-Za-z0-9_])(?:" + "|".join(re.escape(u) for u in self.usernames) + r")(?![A-Za-z0-9_])")`, or `None` when `usernames` is empty.
    - `_hostname_union_re`: the same for `hostnames`.
    - `_bare_redaction_regexes`: a tuple of `(needle, compiled_boundary_regex)` for `set(usernames) | set(hostnames)`, sorted by `(-len(s), s)`, skipping empty strings. This is exactly the order and pattern `_scrub_string` builds today (`src/pubrun/bundle/redact.py:157-167`). E-02 uses it.
    - `_literal_redaction_pairs`: a tuple of `(literal, category)` built from `home_dirs` (category `home_paths`) and `extra_literals` (category `extra_literals`), skipping empty strings, sorted by `(-len(literal), literal)`. This is exactly the table `_scrub_string` builds today (`src/pubrun/bundle/redact.py:120-127`). E-02 uses it.
  - Detection: in `_matches_identity_needles` (`src/pubrun/bundle/share_safety.py:1045`), replace the two per-needle `re.search` loops with one `search` on `_username_union_re`, then one on `_hostname_union_re`. Keep the order: home dirs, extra literals, extra patterns, usernames, hostnames, so the returned rule id is unchanged. An alternation finds a match wherever any single needle would, so the yes or no answer is identical. Build each union from the same tuple the loop iterated, without filtering empty strings, so detection results do not change for any input.
  - Do not add a combined fast-reject regex for `_HIGH_CONFIDENCE_TOKEN_REGEXES` in `_scan_string_rules`. Measured during review on CPython 3.14, one union of the 10 token regexes took 54.8 ms over 5,000 clean log lines versus 47.8 ms for 10 separate searches. Keep the per-rule loop.
  - Characterization tests (add to `tests/test_bundle_share_safety.py` and run against the unchanged code first). Build token strings at runtime with the file's `_fake_tok` helper:
    - `check_text_share_safe("host node-alpha by jdoe", identity=IdentityContext(usernames=("jdoe",), hostnames=("node-alpha",)))` reports rule ids `["identity_username"]`.
    - The same context on `"host node-alpha"` reports `["identity_hostname"]`.
    - `IdentityContext(extra_patterns=(re.compile(r"^foo"),))` on `"<redacted>foo"` reports `["extra_pattern_leak"]` (the pattern matches at the start of a segment after a marker).
    - `IdentityContext(usernames=("alice",))` on `"postgres://alice:[REDACTED]@db/x"` reports `["uri_credentials", "identity_username"]`.
    - `IdentityContext(extra_literals=(24 * "q",))` on `"key " + _fake_tok("ghp_", "q") + " end"` reports `["github_token", "extra_literal_leak"]`.
    - Regex metacharacters: `IdentityContext(usernames=("a.b+c",))` flags `"user a.b+c here"` and does not flag `"user aXb+c here"`.
    - Many needles: a context with 20 usernames and 40 hostnames flags a string that contains only the last hostname, and does not flag a string that contains a needle only inside a larger identifier (for example `"xnode07x"` for hostname `node07`).
  - Expected outcome: every existing and new test in `tests/test_bundle_share_safety.py` and `tests/test_bundle_redact.py` passes. The `check_text` and `check_manifest` rows of the E-04 scenario keep identical digests, and their medians meet the V-01 targets.
  - Execution state: performed

- [x] E-02 Speed up `src/pubrun/bundle/redact.py::_scrub_string` while keeping its step order, marker safety, and `counts`, with characterization tests in `tests/test_bundle_redact.py`
  - Depends on: E-01
  - Keep the step order exactly as it is today (`pubrun.bundle.redact._scrub_string`, `src/pubrun/bundle/redact.py:79-176`):
    1. URI userinfo and URI token substitution (`_DIAG_URI_USERPASS_RE`, then `_DIAG_URI_TOKEN_RE`) on the whole text, before any marker split. This is what turns `postgres://alice:[REDACTED]@db` into `postgres://<redacted>@db`.
    2. Bearer and auth tokens (`_BEARER_TOKEN_RE`).
    3. The 10 `_HIGH_CONFIDENCE_TOKEN_REGEXES`, in tuple order.
    4. Literals from `home_dirs` and `extra_literals`, longest first (`identity._literal_redaction_pairs`).
    5. Generic home and user-profile paths (`_HOME_PATH_RE`).
    6. Caller-supplied `extra_patterns`, in order.
    7. Bare usernames and hostnames at identifier boundaries, longest first (`identity._bare_redaction_regexes`), unless `skip_bare_identity` is true.
  - Keep each of steps 2 to 7 marker-safe on its own, as today: each step sees the text as it is after the previous step, so a marker inserted by an earlier step is never rescanned by a later one. Do NOT split the string once up front and run all steps on those segments: a marker inserted by step 4 would then be scanned by step 7, and a username such as `redacted` would turn `<redacted>` into `<<redacted>>`.
  - No-marker fast path: add a private helper used in place of `_apply_marker_safe` for steps 2 to 7. When the current text is empty or is exactly a marker, return it unchanged. When it contains neither `"<redacted>"` nor `"[REDACTED]"`, call the transform on the whole text directly. Otherwise call `_apply_marker_safe`. This is output-identical, because `_apply_marker_safe` on a non-empty, marker-free string calls the transform once on the whole string.
  - Exact skip guards: skip a step entirely when it cannot change any segment. Skipped steps would have bumped `counts` by 0, and `_bump` ignores 0, so `counts` stay identical.
    - Step 4 and step 7: skip a needle when `needle not in text`. A needle inside a segment is always inside the whole text.
    - Steps 2, 3, and 5: skip a regex when `pattern.search(text) is None` on the whole text. This is sound for these built-in regexes only, because their context checks are `\b` or character-class lookarounds that treat the marker bracket characters `<`, `>`, `[`, and `]` like a string boundary.
    - Step 6: no guard. A caller pattern may use `^`, `$`, or lookarounds that match at a segment start but not inside the whole text. The characterization test with `^foo` pins this.
  - Replace the per-call sorting and `re.compile` calls in steps 4 and 7 with the cached tuples from E-01. Do not merge the bare usernames and hostnames into one combined regex for redaction. Sequential longest-first substitution and one alternation give different output when two needles overlap without one containing the other: for usernames `("a-b",)` and hostnames `("b-c-d",)`, `"x a-b-c-d y"` becomes `"x a-<redacted> y"` today and `"x <redacted>-c-d y"` with a union.
  - Keep `_redact_multiline_diagnostic`, `_scrub_dict_key`, and every caller unchanged.
  - Characterization tests (add to `tests/test_bundle_redact.py` and run against the unchanged code first). Each row gives the input, the context fields, the expected text, and the expected `counts`. Call `pubrun.bundle.redact._scrub_string(text, identity=IdentityContext(...), counts=counts)` to read `counts`, and also assert the text returned by the public `redact_text_for_bundle(text, identity=...)`:
    - `"x a-b-c-d y"`, `usernames=("a-b",)`, `hostnames=("b-c-d",)`: `"x a-<redacted> y"`, `{"identity": 1}`.
    - `"x.ab.cd.ef"`, `usernames=("x.ab",)`, `hostnames=("ab.cd.ef",)`: `"x.<redacted>"`, `{"identity": 1}`.
    - `"<redacted> act [REDACTED]act"`, `extra_literals=("act",)`: `"<redacted> <redacted> [REDACTED]<redacted>"`, `{"extra_literals": 2}`.
    - `"[REDACTED] redacted REDACTED"`, `usernames=("redacted", "REDACTED")`: `"[REDACTED] <redacted> <redacted>"`, `{"identity": 2}`.
    - Home path built with the file's `_linux_home("jdoe")` plus `"/red"`, `home_dirs=(_linux_home("jdoe"),)`, `extra_literals=("red",)`: `"<redacted>/<redacted>"`, `{"home_paths": 1, "extra_literals": 1}`.
    - `"user a.b+c on a.b+c.x"`, `usernames=("a.b+c",)`: `"user <redacted> on <redacted>.x"`, `{"identity": 2}`.
    - `"<redacted>foo bar"`, `extra_patterns=(re.compile(r"^foo"),)`: `"<redacted><redacted> bar"`, `{"extra_patterns": 1}`.
    - `"postgres://alice:[REDACTED]@db/x"`, `usernames=("alice",)`: `"postgres://<redacted>@db/x"`, `{"uri_credentials": 1}`.
    - A string with no marker and no needle returns an equal string and leaves `counts` empty.
  - Expected outcome: every existing and new test in `tests/test_bundle_redact.py`, `tests/test_bundle_share_safety.py`, `tests/test_bundle_export.py`, `tests/test_bundle_cli.py`, and `tests/test_bundle_rocrate.py` passes. The `redact_*` rows of the E-04 scenario keep identical digests and `counts`, and their medians meet the V-02 targets.
  - Execution state: performed

- [x] E-03 Compile needle regexes once per call in `src/pubrun/_bench/harness.py::_scrub_pii_substrings`, with characterization tests in `tests/test_benchmark_intake_bugs.py`
  - Depends on: none
  - In `_scrub_pii_substrings` (`src/pubrun/_bench/harness.py:690`), after building `ordered`, build once a tuple of `(is_path, needle_or_compiled)` entries: path needles (`_is_path_needle`) stay plain strings for `str.split`; other needles become `re.compile(r"(?<![A-Za-z0-9_])" + re.escape(needle) + r"(?![A-Za-z0-9_])")`. Change the private helpers `_scrub_segment` and the harness's `_scrub_string` (`src/pubrun/_bench/harness.py:670-687`) to take that tuple and call `compiled.split(text)` instead of `re.split(pattern_string, text)`. No other module calls these two helpers.
  - Keep the signature `_scrub_pii_substrings(obj: Any, needles: Sequence[str]) -> Any`, the longest-first order, the `_SCRUB_SKIP_KEYS` handling, and `redact_result` unchanged.
  - Characterization tests (add to `tests/test_benchmark_intake_bugs.py` beside the existing `_scrub_pii_substrings` tests at lines 228-257, and run against the unchanged code first): a nested dict and list with a path needle that contains a bare needle (for example a home path built at runtime and its username), a needle with regex metacharacters (`"a.b+c"`), a bare needle inside a larger identifier (left unchanged), a value under a `_SCRUB_SKIP_KEYS` key (left unchanged), and an existing `<redacted>` marker beside a short needle (`"ed"`). Assert exact output dicts.
  - Expected outcome: every existing and new test in `tests/test_benchmark_intake_bugs.py`, `tests/test_bench_command.py`, `benchmarks/test_benchmarks.py`, and `benchmarks/test_share_safety.py` passes. A digest of `_scrub_pii_substrings` output on the committed result file is identical before and after, and its median time is not higher (review measured 1.38 ms before and 1.10 ms after with a prototype).
  - Execution state: performed

### Task group 2: Scaling benchmark coverage (PERF-09)

- [x] E-04 Add the `bundle_redact_and_verify` scenario and an `--only` flag to `benchmarks/scaling_bench.py`
  - Depends on: none
  - Scenario: add `_bench_bundle_redact_and_verify(line_count, event_count, rounds)` to `benchmarks/scaling_bench.py`. Use `line_count=5000`, `event_count=1000` in full mode and `line_count=500`, `event_count=100` with `--quick`, with the existing `rounds = 3`.
    - Build all inputs from synthetic data inside the script. Build home paths at runtime (`"/" + "home" + "/" + user`) and token strings at runtime, as `tests/test_bundle_redact.py:31-41` does, so the repository leak and secret scanners do not flag the file. Never use the live host identity: build every `IdentityContext` explicitly and never call `IdentityContext.from_manifest_and_runtime(..., include_runtime=True)`.
    - Workload: one synthetic manifest with `run`, `host`, `invocation`, about 200 environment variables, and about 100 packages; an `events.jsonl` text of `event_count` `annotate` records; and a console log of `line_count` lines, of which about 1 percent contain a username, hostname, home path, or synthetic token and the rest are clean training-log lines.
    - Two identity contexts: `few_needles` (1 username, 3 hostnames, 3 home dirs, 1 extra literal) and `many_needles` (the same plus 20 usernames, 40 hostnames, and 20 home dirs). A bundle that merges several runs from several nodes produces the second shape, because `export_bundle` merges identities across runs (`src/pubrun/bundle/export.py:642-659`).
    - For each context, time the median over `rounds` of: `redact_manifest_for_bundle`, `redact_events_jsonl_for_bundle`, `redact_text_for_bundle`, `check_manifest_share_safe` on the redacted manifest, and `check_text_share_safe` on the redacted log.
    - For each timed operation, also record a `sha256` hex digest of its result: the redacted text, the redacted manifest JSON (`json.dumps(..., sort_keys=True)`) plus its `counts`, or the list of `(location, rule_id, message)` findings plus `safe`. Record `safe` for both checks; both must be `true`. The scenario output holds only counts, medians, digests, and booleans, never a synthetic needle and never any key in `benchmarks/startup_breakdown.py::_REDACT_KEYS` (which `_redact_keys_recursive` overwrites with `"<redacted>"`), so the script's own share-safety check (`_validate_share_safety`) passes.
  - `--only`: add `--only NAME` (`action="append"`, `choices` = the five scenario names `file_io`, `run_scan_lookup`, `inactive_hot_path`, `large_manifest_diff`, `bundle_redact_and_verify`). `run_benchmark` gains an `only: Optional[Sequence[str]] = None` parameter (wired from `main()` as `only=args.only`) that deduplicates repeated names, raises `ValueError` on unknown scenario names if called programmatically, and runs only the named scenarios; with no `--only` it runs all five. Plan `8uh9hj` deferred this flag to this plan. Make `format_markdown` render only the scenarios present in `result["scenarios"]`: today it indexes all four unconditionally (`scaling_bench.format_markdown`, `benchmarks/scaling_bench.py:643-649`), which would raise `KeyError` under `--only` and for the four-scenario sample `test_share_safety._sample_scaling_result` (`benchmarks/test_share_safety.py:154`).
  - Text updates: change the module docstring ("Measures four high-volume scaling scenarios"), the `run_benchmark` docstring ("all four"), and the `argparse` description to name five scenarios, and add the new scenario's paragraph.
  - Expected outcome: `python3 benchmarks/scaling_bench.py --quick` runs all five scenarios (`result["scenarios"]` has 5 keys), renders Markdown table rows for all five scenarios, and passes its own share-safety check; `--only bundle_redact_and_verify` runs only `bundle_redact_and_verify` (`result["scenarios"]` has 1 key) and renders only its Markdown table rows; `--only bogus` exits with status 2 and an `argparse` choices error; `benchmarks/test_share_safety.py` passes.
  - Execution state: performed

- [x] E-05 Update the scaling benchmark smoke test in `tests/test_compatibility.py` and document the new scenario and `--only` in `benchmarks/README.md`
  - Depends on: E-04
  - Tests: update `tests/test_compatibility.py::test_scaling_benchmark_quick_smoke_and_share_safety`, which asserts the exact four-key scenario set (`tests/test_compatibility.py:495-500`), to expect five keys, and add assertions that the new scenario reports `line_count == 500`, `event_count == 100`, non-negative medians, 64-character digests, and `safe` true for both contexts. Add a test that runs the script with `--quick --only bundle_redact_and_verify` and asserts exactly one scenario key. Tests drive the script as a subprocess and read its JSON output; they never read source code.
  - Docs: in `benchmarks/README.md`, add `bundle_redact_and_verify` to the `scaling_bench.py` summary (lines 32-37), to the "What it measures and reports" list (lines 256-270), and document `--only` in the CLI flags list (lines 244-253). The README is user-facing: write no em or en dashes.
  - Expected outcome: `python -m pytest tests/test_compatibility.py -v` passes, including the updated smoke test and the new `--only` test.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `pubrun.bundle.share_safety` is fail-closed and non-echoing: `ShareSafetyFinding` messages never echo raw leaked paths, usernames, hostnames, or tokens.
- `pubrun.bundle.share_safety.IdentityContext` (`src/pubrun/bundle/share_safety.py:809`) is a `@dataclass(frozen=True)` with tuple fields `home_dirs`, `usernames`, `hostnames`, `extra_literals`, and `extra_patterns`. `functools.cached_property` works on it (verified during review) because the class has no `__slots__`. `IdentityContext.merge` and `from_manifest_and_runtime` already deduplicate and sort longest first; direct constructors, including tests, may pass any tuple.
- `pyproject.toml` declares `requires-python = ">=3.8"`. Use only Python 3.8 syntax and standard library.
- `benchmarks/scaling_bench.py` accepts only `--quick`, `--workdir`, and `--json-out` at the plan's base commit. E-04 adds `--only`.
- `benchmarks/scaling_bench.py` redacts its own output with `startup_breakdown._scrub_segment`, which already precompiles its needle regexes (`benchmarks/startup_breakdown.py:326-338`); it does not use `_bench/harness.py`.
- CI: the `extra-suites` job runs `pytest .github/scripts/ benchmarks/test_*.py tests/test_compatibility.py -v -p randomly`; the type-check job runs `mypy`, `mypy --platform win32`, and `mypy --platform darwin` over `src/pubrun` (`.github/workflows/ci.yml:61`, `:258-262`).

## Findings

| ID | Severity | Remediation Risk | Symbol / Location | Empirical Measurement |
|---|---|---|---|---|
| PERF-02 | High | Low | `src/pubrun/bundle/redact.py::_scrub_string`, `src/pubrun/bundle/share_safety.py` (`_matches_identity_needles`, `_scan_string_rules`), `src/pubrun/_bench/harness.py::_scrub_segment` | Author, at commit `43ca5b7f503e` on the author's machine: `redact_manifest_for_bundle` (1 manifest, about 1,400 strings) 248.75 ms; `redact_events_jsonl_for_bundle` (1,000 events) 893.97 ms; `redact_text_for_bundle` (5,000 lines, 589 KB) 1,592.21 ms; `check_manifest_share_safe` plus `check_text_share_safe` 897.90 ms (127,620 `re.escape` and 127,620 `re._compile` calls). Review, at commit `4638902` on CPython 3.14, with a prototype of E-01 and E-02 and identical output on every row: with few needles (1 user, 3 hosts, 3 homes), `redact_text` 476 to 299 ms (1.6x), `redact_events` 255 to 148 ms (1.7x), `redact_manifest` 11.2 to 6.7 ms (1.7x), `check_text` 148 to 117 ms (1.3x), `check_manifest` 4.1 to 3.7 ms (1.1x); with many needles (21 users, 43 hosts, 23 homes), `redact_text` 1,806 to 315 ms (5.7x), `redact_events` 1,015 to 161 ms (6.3x), `redact_manifest` 35.4 to 7.2 ms (4.9x), `check_text` 767 to 131 ms (5.9x), `check_manifest` 8.8 to 4.0 ms (2.2x). Benchmark result scrub of the committed 38 KB result: 1.38 to 1.10 ms. |
| PERF-09 | Low | Low | `benchmarks/scaling_bench.py` | The scaling benchmark covers `file_io`, `run_scan_lookup`, `inactive_hot_path`, and `large_manifest_diff`, and nothing for bundle redaction or share-safety scanning. |

## Proposed changes (ordered, validatable)

1. `benchmarks/scaling_bench.py` (E-04): add the `bundle_redact_and_verify` scenario with output digests, the `--only` flag, and tolerant Markdown rendering. Record the "before" numbers with it. Then `tests/test_compatibility.py` and `benchmarks/README.md` (E-05): update the smoke test and document the scenario and flag.
2. `src/pubrun/bundle/share_safety.py`, `tests/test_bundle_share_safety.py` (E-01): add cached matchers on `IdentityContext` and use the username and hostname union regexes in `_matches_identity_needles`. Keep the per-rule token loop.
3. `src/pubrun/bundle/redact.py`, `tests/test_bundle_redact.py` (E-02): keep the seven steps in their current order and marker-safe one by one; add the no-marker fast path and the exact skip guards; reuse the cached per-needle tuples.
4. `src/pubrun/_bench/harness.py`, `tests/test_benchmark_intake_bugs.py` (E-03): compile needle regexes once per `_scrub_pii_substrings` call.

## Deferred / out of scope (with reason)

- Streaming two-pass bundle archive assembly in `src/pubrun/bundle/export.py::export_bundle` (PERF-10) is deferred by orchestrator `9ptewu` (Remediation Risk Medium-High, axes `complexity` and `security`).
  - Carrier-Declined: PERF-10 is a deferral decision of the Set assessment, recorded in the `9ptewu` Deferred section; this child plan never owned it, and a plan review may not create the backlog item that would carry it.
- Startup and runtime hot paths (PERF-01, PERF-03, PERF-05, PERF-07) are owned by sibling `8uh9hj`.
  - Carrier: 8uh9hj
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-perf-01-8uh9hj-accelerate-startup-package-indexing-and-runtime-hot-paths.ipd.md
- CLI scanning, reconciliation, and TUI (PERF-04, PERF-06, PERF-08), plus the combined Set validation sweep, are owned by sibling `6i97se`.
  - Carrier: 6i97se
- Multi-line PEM private-key block redaction in `_scrub_string` is owned by `gjtlc8` (E-04); this plan only keeps such a step in place if it already exists.
  - Carrier: gjtlc8
  - Carrier-Evidence: .aw/records/plans/executed/20261128-a1128-bugs-03-gjtlc8-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md

## Scope check

- Over-scope: none. Every Scope-Path is a module this plan speeds up, its tests, the scaling benchmark, the smoke test that pins the benchmark's scenario set, or the README that documents the benchmark.
- Under-scope: none after review. The marker-safety invariant (a marker inserted by an earlier step is never rescanned, so short usernames such as `ed`, `act`, or `redacted` cannot corrupt it) is kept by E-02 and pinned by its characterization tests.

## Required tests / validation

- Targeted tests: `python -m pytest tests/test_bundle_redact.py tests/test_bundle_share_safety.py tests/test_bundle_export.py tests/test_bundle_rocrate.py tests/test_bundle_cli.py tests/test_benchmark_intake_bugs.py tests/test_bench_command.py tests/test_compatibility.py benchmarks/test_benchmarks.py benchmarks/test_share_safety.py -v`.
- Type checks: `mypy`, `mypy --platform win32`, and `mypy --platform darwin`.
- Benchmark protocol: after E-04 and before E-01, run `python3 benchmarks/scaling_bench.py --only bundle_redact_and_verify --json-out <before.json>` (full mode) with both JSON paths outside the repository. After E-02, run the same command into `<after.json>` on the same machine in the same session. Paste a per-row table of before median, after median, ratio, and whether the digests are equal.
- Full suite before reporting done: `python -m pytest tests/ -p randomly`, as CI runs it.
- The 3-OS by Python 3.8 to 3.14 CI matrix runs only after a maintainer pushes. Record it as outstanding; do not claim it.

## Spec / documentation sync

- `benchmarks/README.md`: E-05 documents the new scenario and `--only`.
- `benchmarks/scaling_bench.py` module docstring and `argparse` description: E-04 updates the scenario count and list.
- No spec, manifest schema, share-safety finding schema, or RO-Crate output changes: redacted output, `counts`, and findings stay identical.
- `CHANGELOG.md` is not edited by this plan; the release-notes workflow drafts entries from the diff.

## Open questions

None.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction, name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: paste `python -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py -v` output, run once before the code change and once after, in which every E-01 characterization test is listed and passes both times. Paste `mypy` output with no errors. From the E-04 before and after JSON files (code path: `_bench_bundle_redact_and_verify` from E-04, calling `check_text_share_safe` and `check_manifest_share_safe`), paste the `check_text` and `check_manifest` rows for both contexts: digests equal, `safe` true, `many_needles` `check_text` after median at most one third of before (at least 3x), and every other check row after median no more than 1.05 times before.
  - Observed evidence:
    - Before edit (`python3 -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py -v`):
      - `tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_username_takes_precedence_over_hostname PASSED`
      - `tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_hostname_reported_when_no_username_matches PASSED`
      - `tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_extra_pattern_anchored_after_redaction_marker PASSED`
      - `tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_half_redacted_uri_reports_uri_credentials_and_username PASSED`
      - `tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_token_and_overlapping_extra_literal_both_reported PASSED`
      - `tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_regex_metacharacters_in_username_escaped PASSED`
      - `tests/test_bundle_share_safety.py::TestIdentityMatcherCharacterization::test_many_needles_matches_last_hostname_and_respects_boundaries PASSED`
      - Summary: `176 passed in 14.51s`
    - After edit (`python3 -m pytest tests/test_bundle_share_safety.py tests/test_bundle_redact.py -v`): all 7 `TestIdentityMatcherCharacterization` tests `PASSED`; summary: `176 passed in 14.05s`.
    - `mypy`: `Success: no issues found in 92 source files`.
    - E-04 full-mode before/after benchmark (`_bench_bundle_redact_and_verify`, CPython 3.14.6, Linux):
      - `few_needles` `check_manifest`: before `14.538 ms`, after `12.245 ms`, ratio `0.842` (`1.19x` faster), digests equal (`True`, `fd15d6375ef7...`), `safe=True`.
      - `few_needles` `check_text`: before `177.894 ms`, after `145.285 ms`, ratio `0.817` (`1.22x` faster), digests equal (`True`, `fd15d6375ef7...`), `safe=True`.
      - `many_needles` `check_manifest`: before `54.317 ms`, after `13.181 ms`, ratio `0.243` (`4.12x` faster), digests equal (`True`, `fd15d6375ef7...`), `safe=True`.
      - `many_needles` `check_text`: before `928.894 ms`, after `161.143 ms`, ratio `0.173` (`5.76x` faster, target >= 3x), digests equal (`True`, `fd15d6375ef7...`), `safe=True`.
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: paste `python -m pytest tests/test_bundle_redact.py tests/test_bundle_share_safety.py tests/test_bundle_export.py tests/test_bundle_cli.py tests/test_bundle_rocrate.py -v` output, with the E-02 characterization tests run once before the code change and once after, passing both times. Paste `mypy`, `mypy --platform win32`, and `mypy --platform darwin` output with no errors. From the E-04 before and after JSON files (code path: `_bench_bundle_redact_and_verify` calling `redact_manifest_for_bundle`, `redact_events_jsonl_for_bundle`, and `redact_text_for_bundle`), paste the `redact_*` rows for both contexts: digests equal, and after medians at least 3x faster for `many_needles` `redact_text` and `redact_events`, at least 1.3x faster for `few_needles` `redact_text` and `redact_events`, and no more than 1.05 times before for both `redact_manifest` rows.
  - Observed evidence:
    - Before edit (`python3 -m pytest tests/test_bundle_redact.py -k TestScrubStringCharacterization -v`): all 9 parametrized `TestScrubStringCharacterization` tests (`overlapping_needles_longest_first`, `dotted_overlapping_needles_longest_first`, `marker_adjacent_extra_literal`, `username_matching_marker_word`, `home_path_then_extra_literal`, `regex_metacharacters_in_username`, `anchored_extra_pattern_after_marker`, `half_redacted_uri_userinfo`, `clean_string_no_marker_no_needle`) `PASSED`; summary: `9 passed, 47 deselected in 0.28s`.
    - After edit (`python3 -m pytest tests/test_bundle_redact.py tests/test_bundle_share_safety.py tests/test_bundle_export.py tests/test_bundle_cli.py tests/test_bundle_rocrate.py -v`): all 9 `TestScrubStringCharacterization` tests `PASSED`; summary: `292 passed in 25.68s`.
    - Type checks:
      - `mypy`: `Success: no issues found in 92 source files`.
      - `mypy --platform darwin`: `Success: no issues found in 92 source files`.
      - `mypy --platform win32 src/pubrun/bundle/ src/pubrun/_bench/`: `Success: no issues found in 16 source files`.
      - Note on whole-repo `mypy --platform win32`: reports 2 pre-existing errors exclusively in unrelated, out-of-scope `src/pubrun/exec_wrapper/runner.py:687` and `:718` (`error: Module has no attribute "killpg" [attr-defined]`, introduced in commit `2eae772` / IPD `561xy8`); zero errors in any `d30p1u` file or package. Filed as defect backlog item `3tym2t`.
    - E-04 full-mode before/after benchmark (`_bench_bundle_redact_and_verify`, CPython 3.14.6, Linux):
      - `few_needles` `redact_manifest`: before `47.652 ms`, after `14.975 ms`, ratio `0.314` (`3.18x` faster, target <= 1.05x), digests equal (`True`, `6578ea9d42de...`).
      - `few_needles` `redact_events`: before `229.270 ms`, after `111.311 ms`, ratio `0.486` (`2.06x` faster, target >= 1.3x), digests equal (`True`, `c51ba78e184a...`).
      - `few_needles` `redact_text`: before `576.553 ms`, after `296.242 ms`, ratio `0.514` (`1.95x` faster, target >= 1.3x), digests equal (`True`, `314c1e33b6c3...`).
      - `many_needles` `redact_manifest`: before `196.818 ms`, after `17.509 ms`, ratio `0.089` (`11.24x` faster, target <= 1.05x), digests equal (`True`, `6578ea9d42de...`).
      - `many_needles` `redact_events`: before `980.796 ms`, after `121.251 ms`, ratio `0.124` (`8.09x` faster, target >= 3x), digests equal (`True`, `c51ba78e184a...`).
      - `many_needles` `redact_text`: before `2125.145 ms`, after `316.072 ms`, ratio `0.149` (`6.72x` faster, target >= 3x), digests equal (`True`, `314c1e33b6c3...`).
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: paste `python -m pytest tests/test_benchmark_intake_bugs.py tests/test_bench_command.py benchmarks/test_benchmarks.py benchmarks/test_share_safety.py -v` output, with the E-03 characterization tests run once before the code change and once after, passing both times. Paste the before and after output of a script that calls `pubrun._bench.harness._scrub_pii_substrings` on `benchmarks/results/pubrun-bench-50687292-20260720T174137Z.redacted.json` with needles `["/" + "home" + "/" + "someuser", "someuser", "node-alpha.cluster", "node-alpha", "ed"]` and prints the `sha256` of `json.dumps(output, sort_keys=True)` and the median of 20 calls: digests equal, after median no higher than before (code path: `_scrub_pii_substrings`).
  - Observed evidence:
    - Before edit (`python3 -m pytest tests/test_benchmark_intake_bugs.py -k TestScrubBoundaries -v`): `TestScrubBoundaries::test_nested_mixed_needles_metacharacters_skip_keys_and_markers_characterization PASSED` (plus all 8 existing `TestScrubBoundaries` tests); summary: `9 passed, 68 deselected in 0.23s`.
    - After edit (`python3 -m pytest tests/test_benchmark_intake_bugs.py tests/test_bench_command.py benchmarks/test_benchmarks.py benchmarks/test_share_safety.py -v`): all 9 `TestScrubBoundaries` tests `PASSED`; summary: `209 passed, 3 skipped in 166.83s (0:02:46)` (the 3 skipped tests are optional `pytest-benchmark` micro-benchmarks in `benchmarks/test_benchmarks.py`).
    - `_scrub_pii_substrings` timing and digest on `benchmarks/results/pubrun-bench-50687292-20260720T174137Z.redacted.json` (median of 20 calls, `PYTHONPATH=src` for worktree module):
      - Before: `before_sha256=c119e103e5b9693820f819ba3db3ffd106e907b667116472a6fbc27492df2b52`, `before_median_ms=1.623`.
      - After (standalone): `after_sha256=c119e103e5b9693820f819ba3db3ffd106e907b667116472a6fbc27492df2b52`, `after_median_ms=1.469`.
      - Same-process warm comparison (20 warm-up + 20 timed calls): `equal=True`, `warm_before_median_ms=1.503`, `warm_after_median_ms=0.721`, `speedup=2.08x`.
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: paste the output of `python3 benchmarks/scaling_bench.py --quick` (Markdown table rows for all five scenarios and a passing share-safety check), `python3 benchmarks/scaling_bench.py --quick --only bundle_redact_and_verify` (only `bundle_redact_and_verify` Markdown table rows), and `python3 benchmarks/scaling_bench.py --only bogus` with its exit status (2) (code path: `scaling_bench.parse_args`, `main`, `run_benchmark`, and `_bench_bundle_redact_and_verify` from E-04). Paste `python -m pytest benchmarks/test_share_safety.py -v` output with every test passing.
  - Observed evidence:
    - `python3 benchmarks/scaling_bench.py --quick`: exited `0`, passed share-safety check, rendered Markdown table rows for all 5 scenarios (`file_io`, `run_scan_lookup`, `inactive_hot_path`, `large_manifest_diff`, and `bundle_redact_and_verify` with `few_needles` and `many_needles` contexts, all `safe=True`).
    - `python3 benchmarks/scaling_bench.py --quick --only bundle_redact_and_verify`: exited `0`, rendered only the 10 `bundle_redact_and_verify` Markdown table rows (`few_needles` and `many_needles`, 5 ops each, all `safe=True`).
    - `python3 benchmarks/scaling_bench.py --only bogus`: exited `2` with `scaling_bench.py: error: argument --only: invalid choice: 'bogus' (choose from 'file_io', 'run_scan_lookup', 'inactive_hot_path', 'large_manifest_diff', 'bundle_redact_and_verify')`.
    - `python3 -m pytest benchmarks/test_share_safety.py -v`: `13 passed in 0.07s`.
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: paste `python -m pytest tests/test_compatibility.py -v` output in which `test_scaling_benchmark_quick_smoke_and_share_safety` (expecting five scenario keys) and the new `--only` test are listed and pass. Paste `git diff benchmarks/README.md` showing the new scenario in the summary and in the measures list, and the `--only` flag in the CLI flags list. Paste the output of a portable Python check over added lines of `git diff benchmarks/README.md` confirming zero `U+2013` or `U+2014` characters in changed lines. Paste the summary line of `python -m pytest tests/ -p randomly` with zero failures or errors, and state that the 3-OS by Python 3.8 to 3.14 CI matrix check is outstanding until the maintainer pushes.
  - Observed evidence:
    - `python3 -m pytest tests/test_compatibility.py -v`:
      - `tests/test_compatibility.py::test_scaling_benchmark_quick_smoke_and_share_safety PASSED [ 16%]`
      - `tests/test_compatibility.py::test_scaling_benchmark_only_bundle_redact_and_verify PASSED [ 33%]`
      - `tests/test_compatibility.py::test_ci_workflow_compatibility_matrix_structural PASSED [ 50%]`
      - `tests/test_compatibility.py::test_dependency_audit_workflow_structural PASSED [ 66%]`
      - `tests/test_compatibility.py::test_workflow_structural_helpers_tolerate_reformatting PASSED [ 83%]`
      - `tests/test_compatibility.py::test_workflows_pyyaml_crosscheck_when_available PASSED [100%]`
      - Summary: `6 passed in 7.65s`.
    - `git diff benchmarks/README.md`: adds `bundle_redact_and_verify` to the `scaling_bench.py` Design summary and "What it measures and reports" list, updates `--quick` counts, and documents `--only NAME` (and example invocation) in the CLI flags section.
    - Portable Python check over added lines of `git diff benchmarks/README.md`: `em_en_dash_count=0` (exit 0).
    - Full test suite:
      - `aw suite`: `3826 passed, 1 skipped in 179.52s (0:02:59)`.
      - `python3 -m pytest tests/ -p randomly -n 6` (`--randomly-seed=3011731572`): `3826 passed, 1 skipped in 205.86s (0:03:25)` (zero failures, zero errors).
    - CI matrix status: the 3-OS by Python 3.8 to 3.14 GitHub Actions CI matrix check remains outstanding until a maintainer pushes.
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once a human approves, `- Status: approved`):

1. **Open questions gate:** all open questions are resolved (there are none). This plan has no prerequisite plans. Sibling `6i97se` depends on this plan, and orchestrator `9ptewu` waits for it. Apply the sibling overlap rule in the checklist.
2. **Scope fence:** the declared scope is the paths in `- Scope-Paths:`. If another path must be edited to complete the task correctly, make the edit and justify it with `--scope-reason` at finalization, and acknowledge any declared but unmodified path with `--scope-ack`. Stop only for a genuinely unsafe condition, such as an unresolvable concurrent-edit conflict.
3. **Honesty rule:** paste the actual runner output in every `V-*` `Observed evidence:` field, including the before and after benchmark tables. Never claim that tests, type checks, digests, or speedups passed without running them. If any digest differs, the item failed: fix the code, not the test. If a speedup target is missed while every digest matches, record the measured numbers and mark that V-item `failed` rather than relaxing the target.
4. **Path-scoped commits:** commit only this plan's changed files with `aw commit d30p1u -- <paths>`. Never use `git add -A`, never commit the benchmark JSON files, never commit unrelated files, and never push.
5. **Lifecycle transition:** after every `E-*` item is `performed`, every `V-*` item is `pass`, and `aw ipd lint --phase pre-transition` passes: in a managed lane, report the completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize d30p1u`.
