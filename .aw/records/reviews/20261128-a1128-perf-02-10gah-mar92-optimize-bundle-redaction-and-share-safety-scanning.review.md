---
subject: 10gah-mar92
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/10gah-mar92.jsonl; use aw show 10gah-mar92; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 10gah-mar92

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-perf-02-10gah-mar92-optimize-bundle-redaction-and-share-safety-scanning.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12. The plan stated each design in one dense sentence, described the redaction step order incorrectly, and gave targets as absolute numbers from another machine. The revision states each item as sub-bullets (design, preserved behavior, characterization tests, measurable outcome), explains what a characterization test is at first use, and labels every number with its commit and machine.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal | Four deliverables in prose, "zero false negatives" | Numbered list, one speedup per item, plus a byte-identical output constraint | Requirements 2 and 3; PR-007 |
| Diagram | Boxes with no E-item labels | Boxes labeled by E-item, joined to an "identical output" node, with the before and after measurement loop | Requirement 12 |
| E-01 to E-04 | One expected-outcome sentence each | Sub-bullets: design, preserved behavior, characterization tests, measurable outcome | Requirements 2 and 3 |
| Checklist preamble | Right-sizing rule only | Execution order, characterization rule, and sibling overlap rule added | PR-004, PR-012 |
| E-04 | Scenario, flag, smoke test, and README in one item | E-04 (script) and E-05 (smoke test and README) | PR-005 |
| Findings | Author numbers only, unlabeled | Author and review numbers, each labeled with commit and machine, for few and many needles | PR-015 |
| Conventions | No mention of the missing `--only` flag | Accurate benchmark flags, CI commands, `cached_property` fit | PR-008, PR-009 |
| Deferred list | Items without carriers | Each item has `Carrier` or `Carrier-Declined` | PR-013 |
| Gate | Short instruction | Five-point execution contract | PR-013 |

#### Issues
| Location | Issue | Disposition |
|---|---|---|
| E-02 | Step order described as tokens, then URI, then identity; real order puts URI first on the whole text | Fixed (PR-001) |
| E-01 | Combined username and hostname regex proposed for redaction changes output | Fixed (PR-002) |
| V-01 to V-04 | Absolute targets not checkable on a different machine; "zero false negatives" undefined | Fixed (PR-007) |
| V-03 | Named test files that do not exercise `_scrub_pii_substrings` | Fixed (PR-006) |

### Step T

1. No. No spec, public API, CLI option of `pubrun`, output format, or configuration key changes. The benchmark script gains a flag, and redacted output, `counts`, and findings must stay identical.
2. Yes. `src/pubrun/bundle/redact.py` and `src/pubrun/bundle/share_safety.py` are the code that guards private data in portable bundles. A wrong fast path would leak a username, hostname, home path, or token into a shared archive.
3. No. Three closely related modules (bundle redaction, share-safety detection, benchmark result scrubbing) plus the benchmark script.
4. Yes. `- Scope-Paths:` is present; the review added `benchmarks/README.md`, `tests/test_benchmark_intake_bugs.py`, and `tests/test_compatibility.py`.
5. Yes. Every exported bundle passes through `_scrub_string` and `_scan_string_rules`; a silent divergence would change what is redacted or what is reported as unsafe.

AW-TIER: standard

### Step R1

- Checked: every cited symbol against the tree at HEAD `4638902`. `src/pubrun/bundle/redact.py`: `_apply_marker_safe` and `_scrub_string`, whose steps run URI userinfo and URI token substitution on the whole text first, then bearer tokens, the 10 `_HIGH_CONFIDENCE_TOKEN_REGEXES`, literals longest first, `_HOME_PATH_RE`, `extra_patterns`, and bare usernames and hostnames compiled per needle on every call. `src/pubrun/bundle/share_safety.py`: frozen dataclass `IdentityContext` (no `__slots__`), `_matches_identity_needles` (per-needle `re.search` on pattern strings), `_scan_string_rules`, `check_text_share_safe`. `src/pubrun/_bench/harness.py`: `_scrub_segment`, `_scrub_string`, `_scrub_pii_substrings(obj, needles: Sequence[str])`, `redact_result`. `benchmarks/scaling_bench.py`: `parse_args` accepts only `--quick`, `--workdir`, `--json-out`; `format_markdown` indexes all four scenarios; `tests/test_compatibility.py` asserts the exact four-key scenario set. `pyproject.toml`: `requires-python = ">=3.8"`; `re._MAXCACHE` is 512. The plan's absolute figures (1,592, 894, 249, 898 ms) did not reproduce here (476, 255, 11, 148 ms with few needles).

### Step R2

- Checked: whether a modest executor can perform each item and produce each V-item's evidence. The plan asked V-items to compare against absolute numbers from another machine, required a scenario run that the script could not select (no `--only`), and named test files for V-03 that never call `_scrub_pii_substrings`. The revision adds `--only` in E-04, gives a before and after protocol in one session, records output digests so parity is checkable, and names the tests that exercise each function.

### Step R3

- Checked: safety and data-integrity effects in detail, because tier Q2 is yes. Pinned today's outputs with direct calls on HEAD: overlapping needles (`a-b` and `b-c-d`), markers adjacent to short literals (`act`), usernames equal to marker words (`redacted`, `REDACTED`), a home path followed by a literal, metacharacter usernames (`a.b+c`), a caller pattern anchored with `^` after a marker, and URI userinfo with a pre-existing `[REDACTED]`. A single split of the text up front, as the plan proposed, would let a later step rescan a marker inserted by an earlier step; a username union would change output on overlapping needles. Both were replaced with designs proven output-identical by a prototype on every pinned case and on the benchmark corpus. Empty-needle detection behavior is preserved by building unions from the unfiltered tuples. The new scenario uses only synthetic identities and emits only counts, medians, digests, and booleans.

### Step R4

- Checked: whether each design delivers its claimed gain without changing output. Prototype on CPython 3.14 at `4638902`, best of 3, output and `counts` identical on every row: few needles 1.1x to 1.7x; many needles 2.2x to 6.3x. Micro-measurements over 5,000 lines: 10 separate token searches 47.8 ms versus one combined token regex 54.8 ms; 63 per-needle string-pattern searches 612 ms versus one union 12.7 ms; a per-pattern search guard 67.8 ms versus a combined guard 83.5 ms. About 150 to 170 ms of `redact_text` is `capture/redaction.py::_redact_diagnostic_message`, outside this plan's scope, which caps the few-needle gain. Benchmark result scrub: 1.38 to 1.10 ms with per-call compiled needles.

### Step R7

- Checked: Set `a1128-perf` and plans in other Sets that edit the same functions. Orchestrator `67pun-mut28` lists `10gah-mar92` as Order 02 with no dependency; sibling `56pum-ciw49` depends on `executed:10gah-mar92` and runs the whole-Set sweep. Plan `23gew-hof80` deferred the `--only` flag to this plan. `76joj-xun68` (E-02) and `51roj-mit87` (E-01) add PEM private-key block redaction inside `_scrub_string`; `23pez-nug19` edits `IdentityContext.from_manifest_and_runtime` and `redact_manifest_for_bundle`; `28pox-fod77` and `56yej-vod44` edit `redact_result`. The runner isolates file overlap, so only the semantic conflicts are recorded: the plan now keeps a whole-text pre-split stage where a PEM step can sit, computes cached matchers from fields so new needles are picked up, and leaves `redact_result` and the `_scrub_pii_substrings` signature unchanged. The orchestrator's claim that its children touch disjoint files holds inside the Set.

### Step S5

- Checked: open questions (none in the plan), questions created by findings, and instruction conflicts. Every design question was answerable from repository evidence and direct measurement, so no question is left for the human.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | R1 accuracy | `src/pubrun/bundle/redact.py` `_scrub_string`: URI substitution (`_DIAG_URI_USERPASS_RE`, `_DIAG_URI_TOKEN_RE`) runs on the whole text before `_apply_marker_safe` steps | The plan described the step order wrongly, so an executor following it would reorder steps and change output. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-02 lists the seven steps in their real order and requires keeping it. Recommendation strength: strong. |
| PR-002 | HIGH | IN-SCOPE | R3 data integrity | `_scrub_string` step for bare usernames and hostnames: sequential longest-first `subn`; measured `usernames=("a-b",)`, `hostnames=("b-c-d",)`, `"x a-b-c-d y"` gives `"x a-<redacted> y"` today and `"x <redacted>-c-d y"` with a union | A combined username or hostname regex for redaction changes output when needles overlap without one containing the other. | C:Low; U:Low; S:Medium; F:Medium; Overall:Medium | FIXED | Redaction keeps per-needle order with cached compiled regexes and a `needle in text` prefilter; unions are used only for detection, where only a yes or no answer and the rule id matter. Recommendation strength: strong. |
| PR-003 | HIGH | IN-SCOPE | R3 data integrity | `_apply_marker_safe` re-splits on `_MARKER_SPLIT_RE` at each step; measured `usernames=("redacted",)` on `"[REDACTED] redacted REDACTED"` | Splitting once up front would let a later step rescan a marker inserted by an earlier step, corrupting it, and the URI step needs the whole text. | C:Low; U:Low; S:Medium; F:Medium; Overall:Medium | FIXED | E-02 keeps each step marker-safe on its own, adds a no-marker fast path that is output-identical, keeps URI substitution on the whole text, and requires identical `counts`. Recommendation strength: strong. |
| PR-004 | HIGH | IN-SCOPE | R2 validation | Plan E-04 placed parity tests after the refactor | Parity tests written after the change cannot prove the old behavior was kept. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Characterization rule: E-01, E-02, and E-03 add their tests first, run them on the unchanged code, then refactor and rerun; exact pinned cases listed. Recommendation strength: strong. |
| PR-005 | MEDIUM | IN-SCOPE | R2 right-sizing | Plan E-04 covered the benchmark scenario, a new CLI flag, the smoke test, and the README | One item mixed script work with test and documentation updates. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Split into E-04 (script, scenario, `--only`) and E-05 (smoke test and README), each with its own V-item. Recommendation strength: moderate. |
| PR-006 | MEDIUM | IN-SCOPE | R2 validation | `tests/test_benchmark_intake_bugs.py` holds the direct `_scrub_pii_substrings` tests; `tests/test_bench_command.py` covers `redact_result` | V-03 named tests that do not call the changed function. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | V-03 runs the right tests, adds a digest and timing check on the committed result file, and keeps the `_scrub_pii_substrings(obj, needles: Sequence[str])` signature. Recommendation strength: strong. |
| PR-007 | MEDIUM | IN-SCOPE | R2 validation | Plan targets ">= 5x" against the author's numbers at `43ca5b7`; "zero false negatives" | Absolute numbers from another machine cannot be checked here, and "zero false negatives" has no test. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Targets are same-session ratios for few and many needles, set below the measured prototype gains, and parity is proven by output digests. Recommendation strength: strong. |
| PR-008 | MEDIUM | UNDER-SCOPE | R1 scope | `benchmarks/scaling_bench.py` `parse_args` has no `--only`; `tests/test_compatibility.py` asserts four scenario keys; `benchmarks/README.md` lists four scenarios; `format_markdown` indexes all four | Adding a scenario breaks the smoke test and leaves docs stale; the plan's runs needed a flag that does not exist. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 adds `--only` and tolerant rendering and updates docstrings; E-05 updates the smoke test and README; Scope-Paths and the documentation sync section updated. Recommendation strength: strong. |
| PR-009 | LOW | IN-SCOPE | R4 design | `IdentityContext` is `@dataclass(frozen=True)` without `__slots__` | A module-level `lru_cache` keyed on the context keeps contexts alive and fails on list fields. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 uses `functools.cached_property`; verified equality, hash, `repr`, and `deepcopy` unchanged. Recommendation strength: moderate. |
| PR-010 | LOW | IN-SCOPE | R1 accuracy | `benchmarks/startup_breakdown.py` `_scrub_segment` already precompiles its needles; `scaling_bench.py` uses it | Context only: the benchmark script's own redaction needs no change. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Recorded in the conventions section. Recommendation strength: weak. |
| PR-011 | MEDIUM | IN-SCOPE | R4 design gain | Measured over 5,000 lines: one combined token regex 54.8 ms versus 47.8 ms for 10 separate searches; combined guard 83.5 ms versus 67.8 ms per-pattern guard | The proposed combined token fast-reject is slower than what it replaces. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 keeps the per-rule loop; E-02 uses per-pattern search guards only on built-in regexes and none on caller patterns. Recommendation strength: strong. |
| PR-012 | MEDIUM | IN-SCOPE | R7 cross-plan | `76joj-xun68` E-02 and `51roj-mit87` E-01 add PEM block redaction to `_scrub_string`; `23pez-nug19` edits `from_manifest_and_runtime`; `28pox-fod77` and `56yej-vod44` edit `redact_result` | A refactor that removed the whole-text stage or changed `redact_result` would conflict semantically with those plans. | C:Low; U:Low; S:Low; F:Medium; Overall:Medium | FIXED | Sibling overlap rule added to the checklist preamble with per-plan instructions. Recommendation strength: strong. |
| PR-013 | MEDIUM | IN-SCOPE | S7 gate | Plan gate lacked the execution contract; Deferred items had no carriers | An executor had no scope fence, honesty rule, commit rule, or lifecycle owner, and deferred work had no durable carrier. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Five-point execution contract added; each Deferred item names `Carrier` or `Carrier-Declined`. Recommendation strength: strong. |
| PR-014 | LOW | IN-SCOPE | R3 edge case | Measured `IdentityContext(usernames=("",))` on `"a  b"`: detection reports `identity_username` today, redaction skips empty needles | Filtering empty needles when building the detection union would change detection results. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-01 builds detection unions from the unfiltered tuples; redaction tuples skip empties as today. Recommendation strength: moderate. |
| PR-015 | LOW | IN-SCOPE | R1 evidence | Plan Findings table numbers did not reproduce at `4638902` | Unlabeled numbers misdirect the executor about expected gains. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Findings table labels author and review numbers with commit and machine; the new scenario emits only numbers, digests, and booleans so `_validate_share_safety` passes. Recommendation strength: moderate. |
| PR-016 | LOW | UNDER-SCOPE | R7 cross-plan | Plan `23gew-hof80` Deferred section: `--only` row filter, "Carrier: 10gah-mar92" | This plan owned the deferred `--only` flag but did not include it. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | E-04 adds `--only` with a `bundle_redact_and_verify` choice. Recommendation strength: strong. |
| PR-017 | LOW | IN-SCOPE | R7 cross-plan | Orchestrator `67pun-mut28` claims its children touch disjoint files | The claim holds inside Set `a1128-perf`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | No edit needed; verified. Recommendation strength: weak. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `10gah-mar92` | `standard` | `complex` | Tier Q2 and Q5 yes, Q3 no | yes |
| D-2 | Split the plan into more child plans? | No; split E-04 into E-04 and E-05 inside the plan | One plan per PERF item | Five single-concern items; nine Scope-Paths, four of them tests | yes |
| D-3 | Redaction of bare usernames and hostnames | Per-needle cached regexes, longest first, with a substring prefilter | One union regex | Union changes output on overlapping needles (measured) | yes |
| D-4 | Marker handling | Per-step `_apply_marker_safe` with a no-marker fast path | Split once up front | Single split rescans inserted markers | yes |
| D-5 | Token fast-reject | Per-pattern search guard | Combined token regex | Combined regex measured slower | yes |
| D-6 | Cache mechanism | `functools.cached_property` on `IdentityContext` | Module-level `lru_cache` | Frozen dataclass without slots; no lifetime leak | yes |
| D-7 | Speedup targets | Same-session ratios for few and many needles, with output digests | Absolute numbers from the assessment | Different machines and commits | yes |
| D-8 | Empty-needle detection | Preserve current behavior | Filter empties in unions | Output-identical constraint | yes |

### Step S6

- Checked: whether the review's edits need another pass. E-04 was split into E-04 and E-05 (`aw ipd sync` assigned E-05 and the watermark advanced to 05), V-05 was written, `- Scope-Paths:` gained four paths, and E-01 to E-03 changed design, so another pass was required. I re-read the revised plan against R1 to R4 and R7, confirmed each V-item maps to exactly one E-item, confirmed every cited symbol exists at `4638902`, and ran `aw ipd lint --phase review-finalize`, which reports only the size advisory `IPD-Z603` (nine work Scope-Paths, four of them test files). No further finding.

AW-REVIEW: DONE


## Round 2

### Step P

- Checked: Complete text, front matter, Mermaid flowchart, `E-01`..`E-05`, `Project conventions`, `Findings`, `Proposed changes`, `Deferred / out of scope`, `Scope check`, `Required tests / validation`, `Spec / documentation sync`, `Open questions`, `V-01`..`V-05`, and `Approval and execution gate` of `.aw/records/plans/pending/20261128-a1128-perf-02-10gah-mar92-optimize-bundle-redaction-and-share-safety-scanning.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`. Fixed inaccurate sibling citations (`76joj-xun68` E-04 vs E-02 and `51roj-mit87` scope), clarified JSON scenario keys versus rendered Markdown table rows in E-04/V-04, replaced non-portable GNU `grep -nP` in V-05, added full-suite and CI-matrix enforcement to V-05, and inserted the missing blank line between V-04 and V-05.

### Proofreading

#### Changes

| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Checklist sibling overlap rule, Deferred | Cited `76joj-xun68` (E-02) and `51roj-mit87` as adding PEM private-key block redaction | Cites `76joj-xun68` (E-04) for PEM block redaction (and E-01 for `_OPENAI_KEY_RE`) and states `51roj-mit87` E-01/E-02's actual edits (`_is_safe_redacted_value`, `IdentityContext`, `_scrub_json_tree`, `redact_events_jsonl_for_bundle`) | PR-018; Requirements 4 and 7 |
| E-04, V-04 | Claimed `--quick` prints "five scenario rows" and `--only` prints "one row"; omitted `main()` wiring, `only` dedup/validation, and `_REDACT_KEYS` avoidance | Clarifies 5 JSON scenario keys vs Markdown table rows for all present scenarios, specifies `main()` `only=args.only`, `only` dedup/`ValueError`, and avoiding `_sb._REDACT_KEYS` | PR-019; Requirements 5 and 6 |
| V-05 | Used non-portable `grep -nP`, omitted full-suite `pytest tests/ -p randomly` summary and outstanding 3-OS CI matrix note, missing blank line above V-05 | Uses portable Python 3 check over added lines of `git diff benchmarks/README.md`, adds full-suite summary and outstanding CI matrix note matching `Required tests / validation`, restores blank line | PR-019, PR-020; Requirements 6 and 9 |

#### Issues

| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| (none) | - | No unresolved ambiguities remain after in-place revisions. | None | None | very strong |

### Step T

1. No. No spec, `pubrun` public API or CLI option, bundle/manifest format, or configuration key changes; only `benchmarks/scaling_bench.py` adds `--only` and a scenario, while redacted outputs, `counts`, and findings stay identical.
2. Yes. `src/pubrun/bundle/redact.py` and `src/pubrun/bundle/share_safety.py` guard private data in portable bundles.
3. No. Five cohesive items across two task groups covering bundle redaction, share-safety scanning, benchmark result scrubbing, and the scaling benchmark.
4. Yes. `- Scope-Paths:` explicitly lists all 9 source, benchmark, doc, and test files.
5. Yes. Every exported bundle passes through `_scrub_string` and `_scan_string_rules`; a wrong fast path or regex guard could leak credentials/identities or corrupt redacted output.

AW-TIER: standard

### Step R1

- Checked: Re-verified every symbol, line reference, regex, test helper, committed result file, and sibling plan directly against the tree: `src/pubrun/bundle/share_safety.py` (`IdentityContext:809`, `_matches_identity_needles:1045`, `_scan_string_rules:1079`, `_HIGH_CONFIDENCE_TOKEN_REGEXES:578`, `_HOME_PATH_RE:561`, `_MARKER_SPLIT_RE:557`), `src/pubrun/capture/redaction.py` (`_BEARER_TOKEN_RE:189`, `_OPENAI_KEY_RE:188`, `_PREFIXED_KEY_VALUE_RE:187`), `src/pubrun/bundle/redact.py` (`_apply_marker_safe:52`, `_scrub_string:68`, `_redact_multiline_diagnostic:179`, `_scrub_dict_key:229`, `redact_manifest_for_bundle:395`, `redact_events_jsonl_for_bundle:842`, `redact_text_for_bundle:869`), `src/pubrun/_bench/harness.py` (`_scrub_segment:670`, `_scrub_string:684`, `_scrub_pii_substrings:690`; verified no other callers of `_scrub_segment` or `_scrub_string` in `harness.py`), `benchmarks/scaling_bench.py` (`format_markdown:643`, `parse_args:715`, `main:745`, `_validate_share_safety:541`), `benchmarks/startup_breakdown.py` (`_REDACT_KEYS:51`, `_redact_keys_recursive:304`), `src/pubrun/_bench/share_safety.py`, `benchmarks/test_share_safety.py:154`, `tests/test_compatibility.py:495-501`, `tests/test_benchmark_intake_bugs.py:221-258`, `tests/test_bundle_redact.py:31-41`, `tests/test_bundle_share_safety.py:23-41`, `benchmarks/README.md:32-37,244-272`, `benchmarks/results/pubrun-bench-50687292-20260720T174137Z.redacted.json`, and sibling plans `76joj-xun68`, `51roj-mit87`, `23pez-nug19`, `28pox-fod77`, and `56yej-vod44`. Caught misattribution of PEM block redaction to `76joj-xun68` E-02 and `51roj-mit87` (PR-018) and `format_markdown` row-count inaccuracy (PR-019).

### Step R2

- Checked: Ran `aw ipd lint --phase author --agent` (clean, 1 info `IPD-Z603`) before edits; verified 1:1 `E-01`..`E-05` -> `V-01`..`V-05` bijection, runtime-demonstration reachability for every V-item, `- Scope-Paths:` completeness, `- Item-Dependencies: none`, and the 5-point execution contract. Caught missing full-suite `pytest tests/ -p randomly` and outstanding CI matrix enforcement in V-05 (PR-020) and non-portable GNU `grep -nP` plus incomplete `--only` wiring detail in E-04/V-04/V-05 (PR-019).

### Step R3

- Checked: Full security and privacy rubric (tier Q2 = yes). Independently inspected all 12 built-in regexes (`_BEARER_TOKEN_RE`, all 10 `_HIGH_CONFIDENCE_TOKEN_REGEXES`, and `_HOME_PATH_RE`): every boundary check uses `\b` or negative lookarounds over `[A-Za-z0-9_-]` / `[A-Za-z0-9]` that treat `<`, `>`, `[`, `]` as non-word boundaries, proving `pat.search(text) is None` implies `pat.search(seg) is None` for every marker-split segment (no false-negative skip possible). Verified directly on HEAD all 6 E-01 and all 8 E-02 characterization cases (on both `_scrub_string` and `redact_text_for_bundle`) pass 100% identically. Verified `functools.cached_property` on `@dataclass(frozen=True)` preserves `==`, `hash`, `repr`, `deepcopy`, and `dataclasses.replace`. Added `_sb._REDACT_KEYS` avoidance note in E-04 so the new benchmark scenario passes `_validate_share_safety` cleanly (PR-019).

### Step R4

- Checked: Engineering rubric across E-01..E-05. Verified NFA backtracking guarantees `(?<![A-Za-z0-9_])(?:a|b)(?![A-Za-z0-9_])` matches iff at least one individual needle matches, even when `usernames`/`hostnames` are unsorted or contain `""`. Verified `redact_manifest_for_bundle` returns `(dict, counts)` while `redact_events_jsonl_for_bundle` and `redact_text_for_bundle` return `str`, matching E-04's digest spec. Verified `pyproject.toml` `addopts = "-p no:randomly"` does not break `pytest benchmarks/test_benchmarks.py benchmarks/test_share_safety.py -v`. Verified right-sizing (5 focused single-concern items) and truthful `Spec / documentation sync`.

### Step R7

- Checked: Cross-plan consistency across Set `a1128-perf` (`67pun-mut28`, `23gew-hof80`, `10gah-mar92`, `56pum-ciw49`) and cross-Set siblings (`76joj-xun68`, `51roj-mit87`, `23pez-nug19`, `28pox-fod77`, `56yej-vod44`). Disjoint Scope-Paths across all three `a1128-perf` children; `10gah-mar92` properly carries `--only` deferred by `23gew-hof80` and supplies `bundle_redact_and_verify` verified by `56pum-ciw49` V-05. Corrected `76joj-xun68` E-04 and `51roj-mit87` E-01/E-02 overlap notes (PR-018).

### Step S5

- Checked: Open questions (none), all Round 2 findings (`PR-018`..`PR-020`), and carrier obligations on all Deferred items. All 3 findings had Low remediation risk and were fixed in place; all decisions are reversible (`Reversible: yes`). Zero open or blocking questions remain for the human.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-018 | MEDIUM | IN-SCOPE | R1/R7 cross-plan accuracy | `10gah-mar92:66,185`; `.aw/records/plans/pending/20261128-a1128-bugs-03-76joj-xun68-fix-redaction-subprocess-bytes-and-bundle-share-safety-bugs.ipd.md:123-125` (`E-04`); `.aw/records/plans/pending/20261128-a1128-edge-06-51roj-mit87-harden-portable-bundle-redaction-share-safety-export-and-ro.ipd.md:66-84,119` | Checklist overlap rule and Deferred section misattributed PEM block redaction to `76joj-xun68` E-02 and `51roj-mit87`; `76joj-xun68` E-04 owns PEM block redaction (and E-01 tightens `_OPENAI_KEY_RE`), while `51roj-mit87` E-01/E-02 edit `_is_safe_redacted_value`, `IdentityContext.from_manifest_and_runtime`, `_scrub_json_tree`, and `redact_events_jsonl_for_bundle`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated the sibling overlap rule and Deferred carrier note to cite `76joj-xun68` E-04 (plus E-01) and accurately describe `51roj-mit87` E-01/E-02. Recommendation strength: strong. |
| PR-019 | MEDIUM | IN-SCOPE | R2/R4 E-04/V-04/V-05 accuracy & portability | `benchmarks/scaling_bench.py:665-710,745-758`; `benchmarks/startup_breakdown.py:51-68`; `10gah-mar92:141-144,232,236` | E-04/V-04 described `--quick` as printing "five scenario rows" and `--only` as "one row" even though `format_markdown` emits multiple rows per scenario (9 rows for 4 scenarios); E-04 omitted `main()` `only=args.only` wiring, `only` deduplication/`ValueError`, and avoiding `_sb._REDACT_KEYS`; V-05 relied on non-portable GNU `grep -nP`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Distinguished JSON scenario keys from rendered Markdown rows in E-04/V-04, specified `main()` wiring, `only` dedup/validation, and `_sb._REDACT_KEYS` avoidance, and replaced GNU `grep -nP` in V-05 with a portable Python 3 check. Recommendation strength: strong. |
| PR-020 | MEDIUM | UNDER-SCOPE | R2/S7 validation completeness | `10gah-mar92:198-199` vs `10gah-mar92:216-238` | `Required tests / validation` mandated running `python -m pytest tests/ -p randomly` before reporting done and recording the 3-OS CI matrix as outstanding, but no `V-*` item demanded either in `Required evidence:`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added the full-suite `python -m pytest tests/ -p randomly` summary line and the outstanding 3-OS CI matrix statement to `V-05` `Required evidence:` and restored the blank line before V-05. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-9 | Where to enforce full-suite pytest and outstanding CI matrix note | In `V-05` `Required evidence:` | Add a new E-06/V-06 item | Mirrors sibling `23gew-hof80` V-05 without inflating item count past 5 | yes |
| D-10 | How to check `benchmarks/README.md` for em/en dashes in V-05 | Portable Python 3 check over added lines of `git diff benchmarks/README.md` | Keep GNU `grep -nP` | Works across Linux, macOS, and Windows without PCRE `grep` | yes |

### Step S6

- Checked: Whether Round 2 edits require another pass. No `E-*` or `V-*` items were added or removed, `- Scope-Paths:` and `- Item-Dependencies:` did not change, all 3 Round 2 findings are `FIXED` and swept across matching sections, and `aw ipd lint --phase review-finalize --agent` will be verified before committing.

AW-REVIEW: DONE
