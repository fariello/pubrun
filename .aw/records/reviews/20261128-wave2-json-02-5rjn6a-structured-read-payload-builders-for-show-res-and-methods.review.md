# Review findings: ipd 5rjn6a

- Subject-Id: 5rjn6a
- Subject-Type: ipd
- Reviewed-At: 2026-11-28
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-wave2-json-02-5rjn6a-structured-read-payload-builders-for-show-res-and-methods.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `error: 0`, `warning: 0`, `info: 2` for `IPD-C802` em dashes on line 164) and `aw ipd lint --phase author --citation-anchors --detail` exited `0`. Found two advisory Unicode em dashes (`IPD-C802`), a builder-count mismatch in `E-01` Expected outcome (`"all four builders"` instead of five), a missing prose introduction and missing `build_lock_only_logs_payload` / `SHOW_JSONL_RECORD` -> `WARNINGS_LIST` links in `### Structured builder architecture` (Requirement 12(d)/(e)), and unexpanded first-use acronyms (`MiB`, `CPU`, `OOM`) under Requirement 1 (`PR-006`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `### Structured builder architecture` | Bare Mermaid `erDiagram` with no intro prose, omitting `build_lock_only_logs_payload` and `SHOW_JSONL_RECORD` -> `WARNINGS_LIST` | Added one-sentence intro prose, added `LOCK_ONLY_LOGS_PAYLOAD` (`build_lock_only_logs_payload`), and connected `LOCK_ONLY_LOGS_PAYLOAD` and `SHOW_JSONL_RECORD` to `WARNINGS_LIST` | Satisfy Technical Writing Standard Requirements 12(d) and 12(e) (`PR-006`) |
| `E-01` | Unexpanded `MiB`; called `pubrun.report.checks.assess_run` without `current_hostname`; omitted `depth` validation and `events_summary` missing-file/sample-key/`skipped_lines` schema; called log lines `"stripped"` without binary byte-cap reading; omitted `build_lock_only_logs_payload` schema and eager `iter_show_section_jsonl` warning/resource rules; omitted exact `summary`/`samples` keys and partial `tree_*` alignment guard in `build_resources_payload`; said `"all four builders"` | Expanded `mebibytes (MiB)`; switched to lazy `pubrun.report.reproducibility.assess_run` with `current_hostname`; added `depth` validation and exact `events_summary` schema; required binary `MAX_JSON_LOG_BYTES + 1` reads with `rstrip("\r\n")`; specified `build_lock_only_logs_payload` schema and eager `iter_show_section_jsonl` warning population + metadata-key collision protection; specified exact `summary`/`samples` keys and `len(tree_*) == len(timestamps)` alignment guard; corrected `"all five builders"` | Fix import-isolation/schema/truncation/alignment defects and remove implementation ambiguity (`PR-001`, `PR-002`, `PR-003`, `PR-006`) |
| `E-02` | Computed `text` via `generate_report_multi` for `aggregate or len(manifests) > 1` while setting `mode` from `aggregate` only | Derived `is_aggregate = bool(aggregate or len(manifests) > 1)` for both `text` and `mode` and copied `run_refs` dicts | Eliminate `mode: "single"` inconsistency on multi-manifest calls (`PR-004`) |
| `E-03`, `E-04`, `## Findings`, `## Proposed changes`, `## Required tests / validation`, `V-01`..`V-04`, `## Validation and cross-check`, `## Approval and execution gate` | Unexpanded `CPU`/`OOM`; two `IPD-C802` em dashes on line 164; brittle `-k` filters in `V-01`/`V-02`; single-platform `mypy` only; scope-fence item 2 instructed `"Do not expand scope; if additional edits appear necessary, STOP and report."` | Expanded `Central Processing Unit (CPU)` and `Out-of-Memory (OOM)`; replaced the two em dashes with commas and parentheses; expanded `E-03` tests for all new contracts/edge cases; replaced `-k` filters with full builder + regression suites in `V-01`/`V-02`; added three-platform `mypy` (`linux`, `win32`, `darwin`); replaced scope-fence stop wording with canonical `--scope-reason`/`--scope-ack` declaration wording and clarified conditional finalize ownership | Close test/mypy gaps, satisfy 2026-09-01 scope-fence ruling, and clear `IPD-C802` advisories (`PR-005`, `PR-006`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: wave2-json`, `- Order: 2`, `- Scope-Paths:` (3 files), 4 E-items in 3 task groups, backlog item `w5gpy9`, and sibling plans `lvduv6` (Order 0), `hr8zi7` (Order 1), `27ret4` (Order 3), and `faez0s` (Order 4).

1. Yes: publishes six structured payload and JSONL builder contracts (`build_show_payload`, `build_lock_only_logs_payload`, `iter_show_section_jsonl`, `build_resources_payload`, `iter_resources_jsonl`, `build_methods_payload`) relied on by Order 03 (`27ret4`) and documented by Order 04 (`faez0s`) in Set `wave2-json`.
2. No: touches only report-side builders (`src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`) and a new unit test module (`tests/test_structured_read_builders.py`).
3. No: 4 cohesive E-items in 3 task groups across 3 Scope-Paths.
4. Yes: `- Scope-Paths:` explicitly lists all 3 files.
5. Yes: regressions in `diagnostics.py` or `methods.py` (such as stripping log indentation, misaligning partial `tree_rss`/`tree_cpu` series, leaving `warnings` empty before generator iteration, or breaking existing `print_report`/`print_resources_report`/`generate_report` output) would break five existing regression suites and downstream CLI wiring in `27ret4`.

AW-TIER: complex

### Step R1

- Checked: `.aw/records/backlog/graduated/20261128-wave2-json-01-w5gpy9-uniform-json-cli-output.backlog.md`, sibling plans `lvduv6`, `hr8zi7`, `27ret4`, `faez0s`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`, `src/pubrun/report/checks.py`, `src/pubrun/report/utils.py`, `src/pubrun/__main__.py`, and existence of all five cited regression test suites (`tests/test_show_sections.py`, `tests/test_methods_multi.py`, `tests/test_diagnostics_seams.py`, `tests/test_reports.py`, `tests/test_templates.py`).
- Verified: every cited symbol in `src/pubrun/report/diagnostics.py` (`SHOW_SECTIONS` line 19, `_as_dict` line 39, `_as_dict_list` line 43, `_section_status` line 49, `_section_detail` line 62, `_bound_text` line 75, `DiagnosticsError` line 350, `read_resource_series` line 364, `_series_stats` line 405, `print_report` line 589, `parse_duration` line 1153, `print_resources_report` line 1414) and `src/pubrun/report/methods.py` (`_failed_sections` line 27, `generate_report` line 239, `_VARIANCE_FIELDS` line 434, `generate_report_multi` line 446) exists and matches.
- Also verified `src/pubrun/report/diagnostics.py:1014-1030` imports `assess_run` lazily from `pubrun.report.reproducibility` with `current_hostname` (not `pubrun.report.checks`), `src/pubrun/report/diagnostics.py:392-397,1621` shows `tree_rss`/`tree_cpu` can be shorter than `timestamps` and requires length-alignment before pairing, and `src/pubrun/report/utils.py:59` defines `HydrationReport.to_dict()` (`PR-001`, `PR-003`).

### Step R2

- Checked: E/V bijection (`E-01`..`E-04` <-> `V-01`..`V-04`), `- Scope-Paths:` fence (3 files), `- Item-Dependencies: none`, `- From-Backlog: w5gpy9`, carrier obligations on `## Deferred / out of scope` (`Carrier: hr8zi7`, `Carrier: 27ret4`, `Carrier: faez0s`), execution contract in `## Approval and execution gate`, and runtime-demonstration reachability of `V-01`..`V-04`.
- Found and fixed: unspecified `events_summary`, `build_lock_only_logs_payload`, and `build_resources_payload` (`summary`/`samples`) schemas (`PR-001`, `PR-002`, `PR-003`), brittle `-k` test filters in `V-01`/`V-02` and single-platform `mypy` in `E-04`/`V-04`, and non-compliant `"STOP and report"` scope-fence wording in item 2 (`PR-005`).

### Step R3

- Checked: untrusted/corrupt `manifest.json`, `events.jsonl`, `config.resolved.json`, and huge console log files (`stdout.log`, `stderr.log`); OOM bounds (`MAX_JSON_LOG_BYTES` binary reads vs O(1) JSONL streaming); metadata-key collision protection on package records; file-handle cleanup inside `with open(...)` generators; and zero ANSI escapes or stdout writes inside pure builders.
- Found and fixed: required binary `MAX_JSON_LOG_BYTES + 1` reads with UTF-8 `errors="replace"` (preventing multi-byte or single-line OOM), context-managed `with open(...)` log streaming in `iter_show_section_jsonl`, and metadata-key precedence (`section`, `run_id`, `run_dir`, `record_type`) over unpacked package/unresolved entries (`PR-002`).

### Step R4

- Checked: backward compatibility for `print_report`, `print_resources_report`, `generate_report`, and `generate_report_multi`; import hygiene (lazy `pubrun.report.reproducibility.assess_run` without pulling in `pubrun.report.checks`); Python 3.8+ three-platform `mypy` typing; right-sizing (4 E-items in 3 task groups across 3 files); and `## Spec / documentation sync` truthfulness (docs synchronized in `faez0s` Order 04).
- Found and fixed: lazy `reproducibility.assess_run` with `current_hostname` and `depth` validation (`PR-001`), `rstrip("\r\n")` preserving leading log indentation and eager `warnings` population in `iter_show_section_jsonl` (`PR-002`), full-run `summary` vs `--last`-windowed `samples` and `len(tree_*) == len(timestamps)` alignment (`PR-003`), `is_aggregate = bool(aggregate or len(manifests) > 1)` in `build_methods_payload` (`PR-004`), and three-platform `mypy` plus non-`-k` regression suites (`PR-005`).

### Step R5

- Checked: all eight reviewer personas against `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`:
  1. QA/QC: caught `"list of stripped lines"` destroying traceback indentation, partial `tree_rss`/`tree_cpu` misalignment, lazy generator `warnings` arriving too late for `27ret4`, and `build_methods_payload([m1, m2])` emitting `mode == "single"` (`PR-002`, `PR-003`, `PR-004`).
  2. Testing/regression: caught brittle `-k` filters in `V-01`/`V-02` that could deselect `test_lock_only_logs_payload` and omitted the existing regression suites per E-item, plus single-platform `mypy` (`PR-005`).
  3. UI/UX: ensured leading whitespace in captured `stdout.log`/`stderr.log` is preserved verbatim and missing-events/over-cap truncation notices route cleanly to `stderr` via `warnings` (`PR-002`).
  4. Architect: eliminated unnecessary `pubrun.report.checks` import in favor of `pubrun.report.reproducibility.assess_run` (matching `print_report:1020`) and locked down exact payload schemas (`PR-001`, `PR-003`).
  5. Software engineer: specified binary byte-capped reads (`MAX_JSON_LOG_BYTES + 1`), `with open(...)` generator cleanup, metadata-key collision resistance, and defensive copies of `run_refs`/`warnings` (`PR-002`, `PR-004`).
  6. Power user: guaranteed O(1)-memory unbounded `show logs --jsonl` streaming alongside byte-bounded `show logs --json` and metric-scoped `res`/`cpu`/`mem` samples (`PR-002`, `PR-003`).
  7. Novice: aligned `### Structured builder architecture` with all five diagnostics builders plus `build_methods_payload`, expanded first-use acronyms, and corrected `"all four builders"` to `"all five builders"` (`PR-006`).
  8. Stakeholder: delivers every structured read-command builder required by backlog item `w5gpy9` while preserving 100% existing text-mode output parity.

### Step R6

- Checked: decomposition and right-sizing of `5rjn6a` as Order 02 of Set `wave2-json`. With 4 cohesive E-items in 3 task groups across 3 `Scope-Paths`, `5rjn6a` fits comfortably inside the right-sizing guideline (~5 E-items, <= 8 Scope-Paths). No split is recommended.

### Step R7

- Checked: cross-plan consistency across Set `wave2-json` (`lvduv6` Order 00, `hr8zi7` Order 01, `5rjn6a` Order 02, `27ret4` Order 03, `faez0s` Order 04).
- Verified: all six builder signatures (`build_show_payload`, `build_lock_only_logs_payload`, `iter_show_section_jsonl`, `build_resources_payload`, `iter_resources_jsonl`, `build_methods_payload`) and their `(payload_or_iter, warnings)` / `payload` return contracts match `27ret4` (lines 89-95, 100, 104) and `lvduv6` (line 85); `5rjn6a` and `hr8zi7` have strictly disjoint `Scope-Paths` and zero cross-dependencies so Orders 01 and 02 run safely in parallel; and the Set DAG (`hr8zi7`, `5rjn6a` -> `27ret4` -> `faez0s` -> `lvduv6`) is acyclic.

### Step S5

- Checked: `## Open questions` contains `None.`. All six findings (`PR-001` through `PR-006`) had `Low` overall Remediation Risk, were settled directly from repository evidence, sibling plans in Set `wave2-json`, and backlog item `w5gpy9`, and were fixed in place. Zero open, deferred, or unfixed findings remain and zero irreversible decisions require human escalation. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r1-references.md` / `r4-engineering.md` A & C (`build_show_payload` reproducibility import, `depth` validation, and `events_summary` schema) | `.aw/records/plans/pending/20261128-wave2-json-02-5rjn6a-structured-read-payload-builders-for-show-res-and-methods.ipd.md:52-60` vs `src/pubrun/report/diagnostics.py::print_report:881-931,1014-1030`, `src/pubrun/report/checks.py:11-26` | `E-01` called `pubrun.report.checks.assess_run` instead of lazily importing `pubrun.report.reproducibility.assess_run` with `current_hostname`, omitted `depth` validation, and left `events_summary`'s missing-file shape, sample-list key (`samples`), and `skipped_lines` warning parity unspecified. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01` and `E-03` to lazily import `pubrun.report.reproducibility.assess_run` with `current_hostname`, validate `depth in ("basic", "standard", "deep")` (exit code `2`), and specify exact `events_summary` keys (`present`, `total_events`, `skipped_lines`, `truncated`, `samples`) with warnings on corrupt/unreadable events (recommendation strength: `very strong`). |
| PR-002 | HIGH | IN-SCOPE | `r3-security.md` B / `r4-engineering.md` A (log indentation, binary byte-cap reads, lock-only logs schema, eager `iter_show_section_jsonl` warnings) | `.aw/records/plans/pending/20261128-wave2-json-02-5rjn6a-structured-read-payload-builders-for-show-res-and-methods.ipd.md:57,61-64` vs `src/pubrun/report/diagnostics.py::print_report:631-656`, `src/pubrun/__main__.py::_run_report:1209-1226`, `27ret4` lines 91-92 | Line 57 said `"list of stripped lines"` (risking `str.strip()` destroying indentation), did not require binary byte-capped reads (`MAX_JSON_LOG_BYTES + 1`), omitted `build_lock_only_logs_payload`'s exact return schema and `.pubrun.lock` `run_id` fallback, and did not require eager validation/warning population before returning `iter_show_section_jsonl`'s generator or metadata-key collision protection on `packages`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01` and `E-03` to require `rstrip("\r\n")`, binary `MAX_JSON_LOG_BYTES + 1` reads with UTF-8 `errors="replace"` and `DiagnosticsError` on `OSError`, `build_lock_only_logs_payload` matching `section == "logs"` with `.pubrun.lock` `run_id` fallback, and eager validation/warning population plus `with open(...)` streaming and metadata-key precedence in `iter_show_section_jsonl` (recommendation strength: `very strong`). |
| PR-003 | HIGH | IN-SCOPE | `r2-executability.md` / `r4-engineering.md` A / `r7-cross-plan.md` (`build_resources_payload` / `iter_resources_jsonl` schema and `tree_*` alignment) | `.aw/records/plans/pending/20261128-wave2-json-02-5rjn6a-structured-read-payload-builders-for-show-res-and-methods.ipd.md:65-72` vs `src/pubrun/report/diagnostics.py::read_resource_series:364-403`, `src/pubrun/report/diagnostics.py::print_resources_report:1514-1655`, `27ret4` line 104 | `E-01` did not specify exact `summary` stat dict keys (`peak`, `avg`, `min`, `end_rss_bytes`), per-`metric` scoping of `summary` and `samples`, full-run `summary` vs `--last`-windowed `samples` semantics, or length-alignment checks (`len(tree_*) == len(timestamps)`) for partial process-tree series. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified exact `summary` stat shapes (with manifest peak fallbacks), exact `metric`-scoped `summary` and `samples` keys, full-run `summary` vs `--last`-windowed `samples`, and `len(tree_*) == len(timestamps)` alignment guards in `E-01` and `E-03` (recommendation strength: `very strong`). |
| PR-004 | MEDIUM | IN-SCOPE | `r4-engineering.md` A (`build_methods_payload` `mode` consistency) | `.aw/records/plans/pending/20261128-wave2-json-02-5rjn6a-structured-read-payload-builders-for-show-res-and-methods.ipd.md:80-85` vs `src/pubrun/report/methods.py::generate_report_multi:446-466` | `E-02` used `generate_report_multi` when `aggregate or len(manifests) > 1` but set `mode` from `aggregate` only, returning aggregated text/variance under `mode == "single"` when `len(manifests) > 1` with `aggregate=False`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-02` and `E-03` to use `is_aggregate = bool(aggregate or len(manifests) > 1)` for both `text` and `mode`, and defensively copy `run_refs` and `warnings` (recommendation strength: `very strong`). |
| PR-005 | MEDIUM | IN-SCOPE | `r2-executability.md` G / `s7-finalize.md` (brittle `-k` filters, single-platform `mypy`, scope-fence wording) | `.aw/records/plans/pending/20261128-wave2-json-02-5rjn6a-structured-read-payload-builders-for-show-res-and-methods.ipd.md:152,167,172,182,193,196` vs `.aw/system/workflows/plan-review/steps/r2-executability.md:65`, `.aw/system/workflows/plan-review/steps/s7-finalize.md:37-46`, `faez0s` line 115 | `V-01`/`V-02` used narrow `-k` filters that risk silently deselecting tests; `E-04`/`V-04` ran single-platform `mypy` only; and execution contract item 2 used `"Do not expand scope; if additional edits appear necessary, STOP and report."`, violating the 2026-09-01 scope-fence ruling. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced `-k` filters in `V-01`/`V-02` with full builder plus matching regression suites, expanded `E-04`/`## Required tests / validation`/`V-04` to three-platform `mypy` (`linux`, `win32`, `darwin`), replaced item 2 with `--scope-reason`/`--scope-ack` declaration wording, and clarified conditional finalize ownership in item 5 (recommendation strength: `very strong`). |
| PR-006 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 12(d), 12(e) and `IPD-C802` | `.aw/records/plans/pending/20261128-wave2-json-02-5rjn6a-structured-read-payload-builders-for-show-res-and-methods.ipd.md:31-42,51,74,102,125,164` | `E-01` Expected outcome said `"all four builders"` instead of five; `### Structured builder architecture` lacked intro prose and omitted `build_lock_only_logs_payload` and `SHOW_JSONL_RECORD` -> `WARNINGS_LIST`; `MiB`, `CPU`, and `OOM` were unexpanded; and line 164 contained two `IPD-C802` Unicode em dashes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Corrected `"all five builders"`, added diagram intro prose and missing entities/links, expanded first-use acronyms, and replaced the two em dashes on line 164 with commas and parentheses (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `5rjn6a` | `complex` | `standard`, `simple` | Publishes six structured payload and JSONL builder contracts consumed by downstream Set `wave2-json` plans (`27ret4`, `faez0s`) inside high-regression report modules (`diagnostics.py`, `methods.py`), warranting full R5 persona, R6 decomposition, and R7 cross-plan checks. | yes |
| D-2 | Should `build_show_payload` call `pubrun.report.reproducibility.assess_run` directly instead of `pubrun.report.checks.assess_run`? | Yes: lazily import `pubrun.report.reproducibility.assess_run` and pass `current_hostname`, matching `print_report:1014-1030` | Import `pubrun.report.checks.assess_run` | Matches `src/pubrun/report/diagnostics.py:1014-1030` directly and avoids pulling the report-only `pubrun.report.checks` module into `show --json` paths. | yes |
| D-3 | How should `build_show_payload(..., section="logs")` and `build_lock_only_logs_payload` enforce `MAX_JSON_LOG_BYTES` and strip line endings? | Read at most `MAX_JSON_LOG_BYTES + 1` bytes in binary mode, decode the first `MAX_JSON_LOG_BYTES` as UTF-8 (`errors="replace"`), and strip only trailing `\r`/`\n` (`rstrip("\r\n")`) | Read in text mode or call `line.strip()` | Guarantees exact byte-bounded O(`MAX_JSON_LOG_BYTES`) memory even on single-line or multi-byte UTF-8 logs while preserving leading indentation in tracebacks and formatted output. | yes |
| D-4 | How should `build_resources_payload` handle `summary` vs `--last` filtering and partial `tree_rss`/`tree_cpu` series? | Compute full-run `summary` (with manifest peak fallbacks when no samples exist, matching `print_resources_report`), filter `samples` by `--last`, and include `tree_rss_bytes`/`tree_cpu_percent` on samples only when `len(tree_*) == len(timestamps)` | Recompute summary on the `--last` window or zip misaligned tree lists | Matches `src/pubrun/report/diagnostics.py::print_resources_report:1533-1641` and prevents index misalignment when only a subset of samples carry tree metrics (`diagnostics.py:392-397,1621`). | yes |

### Step S6

- Checked: neither the `E-*`/`V-*` item sets nor `- Scope-Paths:` nor `- Item-Dependencies:` changed during Round 1. Swept the complete revised plan end-to-end across front matter, workflow history, Mermaid diagram, `E-01`..`E-04`, `## Project conventions discovered`, `## Findings`, `## Proposed changes`, `## Required tests / validation`, `V-01`..`V-04`, and `## Approval and execution gate`. Verified `aw ipd lint --phase review-finalize --agent`, `aw check plans`, and `aw check reviews` pass cleanly with zero errors or warnings. No further pass is needed.

AW-REVIEW: DONE
