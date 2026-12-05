---
subject: 58zob-ged29
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/58zob-ged29.jsonl; use aw show 58zob-ged29; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 58zob-ged29

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-wave2-prov-03-58zob-ged29-downstream-show-inspect-methods-and-rerun-preflight-support.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --porcelain` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `error: 0`, `warning: 0`, `info: 2` for `IPD-C802` em dashes on line 170). Found two advisory Unicode em dashes (`IPD-C802` on line 170), a missing prose introduction and missing `check_hashes=False` / unhashed-directory / non-sampled-abort branches in `### Downstream evidence and preflight consumer flow` (Requirements 12(d)/(e)), and unexpanded first-use acronyms (`MiB`, `ANSI`, `mtime`, `cwd`) under Requirement 1 (`PR-006`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `### Downstream evidence and preflight consumer flow`, `E-04`, `E-05`, `## Validation and cross-check` | Bare Mermaid flowchart with no intro prose, omitting `check_hashes=False`, unhashed-directory fallback, and non-sampled abort outcomes; unexpanded `MiB`, `ANSI`, `mtime`, `cwd`; two `IPD-C802` Unicode em dashes on line 170 | Added one-sentence diagram intro prose and aligned all flowchart branches with `E-01`..`E-04`; expanded first-use acronyms (`mebibytes (MiB)`, `American National Standards Institute (ANSI)`, `modification-time (mtime)`, `current working directory (cwd)`); replaced the two em dashes on line 170 with commas and parentheses | Satisfy Technical Writing Standard Requirements 1, 12(d), and 12(e) and clear `IPD-C802` (`PR-006`) |
| `front matter` (`- Scope:`, `- Scope-Paths:`), `E-03`, `E-05`, `V-05` | Omitted `tests/test_reports.py` (whose `_summarize_data_files()` exact-dict equality assertion breaks when `"sampled": 0` is added); left `methods.py::generate_report_multi` aggregation key tuple implicit; cited non-existent `methods.generate_methods_text`, `reproducibility.assess_reproducibility`, and `reproducibility.preflight_rerun` | Added `tests/test_reports.py` to `- Scope-Paths:` and updated `E-05`/`V-05` to add `"sampled": 0` to `tests/test_reports.py::TestDiagnosticsDataFilesDisplay.test_summarize_and_print_data_files_block_require_nonempty_digest`; explicitly updated `src/pubrun/report/methods.py::generate_report_multi`'s hardcoded `agg_fp` key tuple in `E-03`; replaced all three phantom symbols with verified public symbols (`generate_report`, `generate_report_multi`, `assess_manifest_reproducibility`, `compare_with_current_environment`, `assess_run`) | Fix broken citations, prevent guaranteed `tests/test_reports.py` failure, and ensure multi-run aggregation sums `"sampled"` (`PR-001`, `PR-002`) |
| `E-02` | Allowed `badge == "sampled"` to share `_extract_display_digest` without blocking `"sha256"` default fallback or `rec["sha256"]`/`rec["md5"]` fallback; omitted `_sanitize_inline` on `dataset_format`/`hash_status_detail`, `bool`-safe `file_count` guard, and `content_truncated` tag handling | Scoped `badge == "sampled"` to `rec["digest"]` with non-`"sha256"` algorithm fallback (`rec.get("hash_algorithm") or "sampled"`), required `_sanitize_inline` on `dataset_format` and `hash_status_detail`, guarded `file_count` (`int`, not `bool`, `>= 0`), and handled strict `truncated is True` and `content_truncated is True` | Enforce display honesty and terminal escape sanitization (`PR-004`) |
| `E-04` | Omitted `cat_summary` and `is_unverified_asserted` updates for sampled records; used unsafe `rec.get("directory_fingerprint", {}).get("bounds")` (crashes when `directory_fingerprint` is `None`); omitted `DirectoryFingerprintConfig.from_bounds`, `str(resolved_path)`, `comparison="mismatch"`, `is_dir: True`, and unambiguous non-sampled outcome mappings | Updated `is_unverified_asserted` (`hash_status not in ("completed", "sampled")`) and `cat_summary` for sampled records; guarded `isinstance(rec.get("directory_fingerprint"), dict)` with `DirectoryFingerprintConfig.from_bounds(raw_bounds)` and `str(resolved_path)`; added `comparison="mismatch"` and `is_dir: True` on mismatch findings; defined exact mappings for `over_budget`, `file_changed`, and `failed`/`unavailable` | Prevent `None` dereference, false `"partially unhashed"` summaries, strict-mode mismatch drift, and ambiguous preflight abort handling (`PR-003`) |
| `E-05`, `V-01`..`V-05`, `## Approval and execution gate` | Brittle `-k` test filters in `V-01`..`V-03` that deselect existing tests in `tests/test_diagnostics_seams.py` and `tests/test_methods_multi.py`; minimal 3-item Execution contract omitting open-questions gate, `--scope-reason`/`--scope-ack` scope fence, honesty rule, and never-push, and unconditionally instructing `aw ipd set executed 58zob-ged29`; omitted `tests/test_checks_commands.py` and edge-case/subprocess isolation tests | Replaced `-k` filters with full targeted test-file runs, added `tests/test_checks_commands.py` and edge-case/lazy-import tests in `E-05`, and replaced the Execution contract with the canonical 6-item contract matching `90juf-cih86` and `97fef-tas23` | Close test coverage/filter gaps and enforce Execution contract rules (`PR-005`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: wave2-prov`, `- Order: 3`, `- Scope-Paths:` (6 files after adding `tests/test_reports.py`), `- Item-Dependencies: executed:90juf-cih86, executed:97fef-tas23`, 5 E-items in 3 task groups, backlog item `30poc-xor28`, and sibling plans `28joh-zor24` (Order 0), `90juf-cih86` (Order 1), `97fef-tas23` (Order 2), and `99teb-qer10` (Order 4).

1. Yes: changes public output and verification contracts across `pubrun show` (`Data Files` summary bucket, Deep `[sampled]` badge, digest formatting, and `[dir:...]` tags), `pubrun methods` (Markdown/LaTeX provenance note), `pubrun inspect` (`file_provenance_sampled_only` finding code), and `pubrun inspect --preflight` / `pubrun rerun --preflight` (`sampled_3x1mib_v1` and `dir_fingerprint_v1` local verification), documented by Order 04 (`99teb-qer10`).
2. No: touches report and reproducibility modules (`src/pubrun/report/{file_evidence,diagnostics,methods,reproducibility}.py`) and report test suites (`tests/test_sample_hash_and_dir_consumers.py`, `tests/test_reports.py`).
3. No: 5 cohesive E-items in 3 task groups across 6 Scope-Paths.
4. Yes: `- Scope-Paths:` explicitly lists all 6 modified/created files.
5. Yes: defects in `_classify_file_record`, `_summarize_data_files`, `generate_report_multi`, `_assess_inputs_outputs`, or `_preflight_inputs` would misclassify provenance, break `tests/test_reports.py` exact-dict equality assertions, crash on `directory_fingerprint = None`, or misreport preflight mismatches under `--strict --fail-on mismatch`.

AW-TIER: complex

### Step R1

- Checked: `.aw/records/backlog/graduated/20261128-wave2-prov-01-30poc-xor28-sample-hash-dir-fingerprint.backlog.md`, sibling plans `28joh-zor24`, `90juf-cih86`, `97fef-tas23`, `99teb-qer10`, `src/pubrun/report/file_evidence.py` (lines 1-69), `src/pubrun/report/diagnostics.py` (lines 1-1729), `src/pubrun/report/methods.py` (lines 1-548), `src/pubrun/report/reproducibility.py` (lines 1-4925, focusing on `_assess_inputs_outputs`, `_preflight_inputs`, `compare_with_current_environment`, `assess_manifest_reproducibility`, `assess_run`, `should_fail_strict`), `src/pubrun/report/checks.py`, `src/pubrun/__main__.py` (`_run_rerun` lines 508-700), `tests/test_reports.py`, `tests/test_diagnostics_seams.py`, `tests/test_methods_multi.py`, `tests/test_reproducibility_assessment.py`, `tests/test_reproducibility_preflight.py`, and `tests/test_report_subpackage_integrity.py`.
- Verified existing symbols: `file_evidence.py::_classify_file_record:37`, `_has_nonempty_digest_value:21`; `diagnostics.py::_sanitize_inline:92`, `_classify_file_record_display:131`, `_extract_display_digest:141`, `_summarize_data_files:181`, `_format_data_files_summary_line:215`, `_print_data_files_block:235`, `Colors.DIM:343`, `print_report:589`; `methods.py::_summarize_manifest_data_files:108`, `_format_file_provenance_note:153`, `generate_report:239`, `generate_report_multi:446`; `reproducibility.py::_SUPPORTED_PREFLIGHT_HASH_ALGS:94`, `_assess_inputs_outputs:868`, `_extract_input_digest:3788`, `_resolve_input_local_path:3815`, `_preflight_inputs:3843`, `compare_with_current_environment:4435`, `assess_manifest_reproducibility:4521`, `assess_run:4614`, `should_fail_strict:4719`.
- Found and fixed: three non-existent cited symbols (`methods.generate_methods_text`, `reproducibility.assess_reproducibility`, `reproducibility.preflight_rerun` -> `PR-001`), exact-dict equality test `tests/test_reports.py:1160` (`PR-002`), hardcoded 8-key tuple in `methods.py::generate_report_multi:490-502` (`PR-002`), and `reproducibility.py` `_assess_inputs_outputs` / `_preflight_inputs` edge cases (`PR-003`).

### Step R2

- Checked: E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`), `- Scope-Paths:` fence (6 files), `- Item-Dependencies: executed:90juf-cih86, executed:97fef-tas23`, `- From-Backlog: 30poc-xor28`, carrier obligations on `## Deferred / out of scope` (`Carrier: 99teb-qer10`, `Carrier-Declined`), execution contract in `## Approval and execution gate`, and runtime-demonstration reachability of `V-01`..`V-05`.
- Found and fixed: missing `tests/test_reports.py` in `- Scope-Paths:` (`PR-002`), minimal 3-item Execution contract with unconditional `aw ipd set executed 58zob-ged29` and missing scope-fence/honesty/never-push clauses (`PR-005`), and brittle `-k` test filters in `V-01`..`V-03` (`PR-005`).

### Step R3

- Checked: untrusted `manifest.json` display string sanitization via `_sanitize_inline()` for `dataset_format`, digest `algorithm`/`value`, and `hash_status_detail` (preventing terminal ANSI escape injection); strict `int` (non-`bool`) and `is True` checks on `directory_fingerprint` fields; read-only/offline preflight invariants (zero disk mutation, zero network, zero subprocesses, FIFO/symlink-loop safety inherited from `sample_hash_file_checked` and `fingerprint_directory` with `budget=None`); and `None`-safe `DirectoryFingerprintConfig.from_bounds(raw_bounds)` validation.
- Found and fixed: required `_sanitize_inline`, non-`bool` `file_count` guard, and non-`"sha256"` fallback in `diagnostics.py` (`PR-004`), plus `None`-safe `directory_fingerprint` bounds extraction in `reproducibility.py` (`PR-003`).

### Step R4

- Checked: canonical shared classifier `file_evidence.py::_classify_file_record` remaining stdlib-only (`pubrun.stop()` never loads `pubrun.report.reproducibility` or `pubrun.capture.*`); lazy imports of `sample_hash_file_checked` and `fingerprint_directory` inside `_preflight_inputs()`; Python 3.8+ three-platform `mypy` compatibility; accessibility (`Colors.DIM` never used); right-sizing (5 cohesive E-items in 3 task groups across 6 Scope-Paths); and `## Spec / documentation sync` truthfulness (docs synchronized in `99teb-qer10` Order 04).
- Found and fixed: `tests/test_reports.py` exact-dict assertion and `generate_report_multi` aggregation tuple (`PR-002`), `_assess_inputs_outputs` `cat_summary`/`is_unverified_asserted` and `_preflight_inputs` `comparison="mismatch"`/abort semantics (`PR-003`), `diagnostics.py` display guards (`PR-004`), and expanded behavioral test suite (`PR-005`).

### Step R5

- Checked: all eight reviewer personas against `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`:
  1. QA/QC: caught `rec.get("directory_fingerprint", {}).get("bounds")` `AttributeError` when `directory_fingerprint` is `None`, missing `comparison="mismatch"` on `preflight_input_hash_mismatch`, missing `"sampled"` in `generate_report_multi`, and breaking `tests/test_reports.py:1160` (`PR-002`, `PR-003`).
  2. Testing/regression: caught phantom function names in `E-05`, brittle `-k` filters in `V-01`..`V-03` that deselected existing regression suites, and missing `tests/test_checks_commands.py` / lazy-import / abort-path tests (`PR-001`, `PR-005`).
  3. UI/UX: caught false `"Tracked file provenance is partially unhashed (stat-only, pending, or over-budget)."` summary for sampled-only manifests, missing `content_truncated` tag, and ANSI sanitization gaps in `diagnostics.py` (`PR-003`, `PR-004`).
  4. Architect: aligned `_preflight_inputs` directly with `97fef-tas23`'s `DirectoryFingerprintConfig.from_bounds()` helper and kept `file_evidence.py` stdlib-only and capture imports lazy (`PR-003`, `PR-004`).
  5. Software engineer: specified exact non-sampled preflight status mappings (`over_budget`, `file_changed`, `failed`/`unavailable`) and `str(resolved_path)` typing for 3-platform `mypy` (`PR-003`).
  6. Power user: verified `sampled_3x1mib_v1` preflight bypasses `max_hash_bytes`, relocated `mtime`-shifted directory copies verify via `_resolve_input_local_path`, and `should_fail_strict(..., fail_on="warn"/"mismatch")` handles sampled records cleanly (`PR-003`, `PR-005`).
  7. Novice: added diagram intro prose, aligned flowchart branches with text, expanded first-use acronyms, and cleared `IPD-C802` em dashes (`PR-006`).
  8. Stakeholder: delivers honest end-to-end display, methods reporting, inspect assessment, and local preflight verification for `sampled_3x1mib_v1` and `dir_fingerprint_v1` required by backlog item `30poc-xor28`.

### Step R6

- Checked: decomposition and right-sizing of `58zob-ged29` as Order 03 of Set `wave2-prov`. With 5 cohesive E-items (1 per report module plus 1 behavioral test item) in 3 task groups across 6 `Scope-Paths`, `58zob-ged29` fits cleanly inside the right-sizing guideline (~5 E-items, <= 8 Scope-Paths). No split is recommended.

### Step R7

- Checked: cross-plan consistency across Set `wave2-prov` (`28joh-zor24` Order 00, `90juf-cih86` Order 01, `97fef-tas23` Order 02, `58zob-ged29` Order 03, `99teb-qer10` Order 04).
- Verified: `58zob-ged29` consumes `90juf-cih86`'s `hash_status = "sampled"`, `evidence_strength = "sampled_content"`, `hash_status_detail` downgrade reason, `sha256 = None` invariant, and `sample_hash_file_checked()`, and consumes `97fef-tas23`'s `dir_fingerprint_v1`, `DirectoryFingerprintConfig.from_bounds()`, `fingerprint_directory()`, and `directory_fingerprint` (`dataset_format`, `file_count`, `truncated`, `content_truncated`, `bounds`). Adding `tests/test_reports.py` to `58zob-ged29`'s `- Scope-Paths:` keeps all Scope-Paths across `90juf-cih86`, `97fef-tas23`, `58zob-ged29`, and `99teb-qer10` disjoint (only `90juf-cih86` and `97fef-tas23` share `file_io.py`, serialized via `executed:90juf-cih86`), and `- Item-Dependencies: executed:90juf-cih86, executed:97fef-tas23` ensures both capture engines exist before `58zob-ged29` executes.

### Step S5

- Checked: `## Open questions` contains `None.`. All six findings (`PR-001` through `PR-006`) had `Low` overall Remediation Risk, were settled directly from repository evidence, sibling plans in Set `wave2-prov`, and backlog item `30poc-xor28`, and were fixed in place. Zero open, deferred, or unfixed findings remain and zero irreversible decisions require human escalation. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r1-references.md` (non-existent cited public API symbols) | `.aw/records/plans/pending/20261128-wave2-prov-03-58zob-ged29-downstream-show-inspect-methods-and-rerun-preflight-support.ipd.md:102,110-112` vs `src/pubrun/report/methods.py::generate_report:239`, `generate_report_multi:446`, `src/pubrun/report/reproducibility.py::assess_manifest_reproducibility:4521`, `compare_with_current_environment:4435`, `assess_run:4614` | `E-04` and `E-05` cited three non-existent functions (`methods.generate_methods_text`, `reproducibility.assess_reproducibility`, `reproducibility.preflight_rerun`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced all three phantom symbols with the verified public symbols (`generate_report`, `generate_report_multi`, `assess_manifest_reproducibility`, `compare_with_current_environment`, `assess_run`) across `E-04`, `E-05`, and `V-04` (recommendation strength: `very strong`). |
| PR-002 | HIGH | UNDER-SCOPE | `r4-engineering.md` A & D (`tests/test_reports.py` exact-dict equality break and `generate_report_multi` aggregation tuple) | `.aw/records/plans/pending/20261128-wave2-prov-03-58zob-ged29-downstream-show-inspect-methods-and-rerun-preflight-support.ipd.md:7,64,76,115` vs `tests/test_reports.py::TestDiagnosticsDataFilesDisplay.test_summarize_and_print_data_files_block_require_nonempty_digest:1159-1169`, `src/pubrun/report/methods.py::generate_report_multi:490-502` | Adding `"sampled": 0` to `_summarize_data_files()` breaks the exact dict equality assertion in `tests/test_reports.py:1160`, which was omitted from `- Scope-Paths:` and `E-05`; and `methods.py::generate_report_multi:490-502` hardcodes an 8-key aggregation tuple omitting `"sampled"` that `E-03` did not explicitly name. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `tests/test_reports.py` to `- Scope-Paths:` and updated `E-05`/`V-05` to add `"sampled": 0` to that test assertion; explicitly directed `E-03` to add `"sampled"` to `src/pubrun/report/methods.py::generate_report_multi`'s `agg_fp` key tuple (recommendation strength: `very strong`). |
| PR-003 | HIGH | IN-SCOPE | `r4-engineering.md` A & C / `r7-cross-plan.md` (`reproducibility.py` `cat_summary`, `is_unverified_asserted`, `None` dereference on `directory_fingerprint`, `comparison="mismatch"`, non-sampled preflight aborts) | `.aw/records/plans/pending/20261128-wave2-prov-03-58zob-ged29-downstream-show-inspect-methods-and-rerun-preflight-support.ipd.md:84-101` vs `src/pubrun/report/reproducibility.py::_assess_inputs_outputs:954-960,1107-1117`, `_preflight_inputs:3984-4200`, `97fef-tas23` lines 68, 88-101 | `_assess_inputs_outputs` would emit a false `"partially unhashed (stat-only, pending, or over-budget)"` summary for sampled-only manifests and checked `hash_status != "completed"` in `is_unverified_asserted`; `_preflight_inputs` called `.get("bounds")` on `rec.get("directory_fingerprint", {})` (crashing when `directory_fingerprint` is `None`), omitted `DirectoryFingerprintConfig.from_bounds`, `str(resolved_path)`, `comparison="mismatch"`, and `is_dir: True`, and left non-sampled abort outcomes ambiguous. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-04` to fix `is_unverified_asserted` and `cat_summary`, guard `isinstance(rec.get("directory_fingerprint"), dict)` with `DirectoryFingerprintConfig.from_bounds(raw_bounds)` and `str(resolved_path)`, require `comparison="mismatch"` and `is_dir: True` on mismatch findings, and define exact mappings for `over_budget`, `file_changed`, and `failed`/`unavailable` (recommendation strength: `very strong`). |
| PR-004 | MEDIUM | IN-SCOPE | `r3-security.md` B / `r4-engineering.md` A & F (`diagnostics.py` `sha256` fallback guard, ANSI sanitization, `bool`-safe `file_count`, `content_truncated`) | `.aw/records/plans/pending/20261128-wave2-prov-03-58zob-ged29-downstream-show-inspect-methods-and-rerun-preflight-support.ipd.md:61-69` vs `src/pubrun/report/diagnostics.py::_extract_display_digest:141-163`, `_print_data_files_block:256-295`, `97fef-tas23` lines 94, 101 | `E-02` did not prevent `badge == "sampled"` from defaulting missing algorithm names to `"sha256"` or falling back to `sha256`/`md5`, omitted `_sanitize_inline` on `dataset_format`/`hash_status_detail`, omitted a non-`bool` `int` guard on `file_count`, and omitted `content_truncated` tag handling. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Scoped `badge == "sampled"` in `_extract_display_digest` strictly to `rec["digest"]` with fallback `"sampled"` (never `"sha256"`), required `_sanitize_inline` on `dataset_format` and `hash_status_detail`, guarded `file_count` (`int`, not `bool`, `>= 0`), and handled strict `truncated is True` and `content_truncated is True` in `E-02` (recommendation strength: `very strong`). |
| PR-005 | MEDIUM | IN-SCOPE | `r2-executability.md` G / `r4-engineering.md` E / `s7-finalize.md` (Execution contract, `-k` filters, test coverage) | `.aw/records/plans/pending/20261128-wave2-prov-03-58zob-ged29-downstream-show-inspect-methods-and-rerun-preflight-support.ipd.md:107-118,172-195,202-205` vs `r2-executability.md:57-65`, `s7-finalize.md:31-46`, `90juf-cih86` lines 232-238, `tests/test_diagnostics_seams.py`, `tests/test_methods_multi.py` | Execution contract omitted open-questions gate, `--scope-reason`/`--scope-ack` scope fence, honesty rule, and never-push, and unconditionally instructed `aw ipd set executed 58zob-ged29`; `V-01`..`V-03` used brittle `-k` filters deselecting most tests in existing suites; and `E-05` omitted `tests/test_checks_commands.py`, strict-mode, abort-path, sanitization, relocation, and fresh-subprocess lazy-import tests. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced Execution contract with canonical 6-item contract matching `90juf-cih86`/`97fef-tas23`, replaced `-k` filters in `V-01`..`V-03` with full targeted test-file runs, added `tests/test_checks_commands.py`, and added all missing behavioral tests in `E-05` (recommendation strength: `very strong`). |
| PR-006 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 12(d), 12(e) and `IPD-C802` | `.aw/records/plans/pending/20261128-wave2-prov-03-58zob-ged29-downstream-show-inspect-methods-and-rerun-preflight-support.ipd.md:5-6,31-44,99,113-114,170` | `### Downstream evidence and preflight consumer flow` lacked intro prose and omitted `check_hashes=False`, unhashed-dir fallback, and non-sampled abort branches; `MiB`, `ANSI`, `mtime`, and `cwd` were unexpanded on first use; and line 170 contained two `IPD-C802` Unicode em dashes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added diagram intro prose and aligned all flowchart branches with text, expanded first-use acronyms, and replaced the two em dashes on line 170 with commas and parentheses (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `58zob-ged29` | `complex` | `standard`, `simple` | Changes public output and verification contracts across `pubrun show`, `pubrun methods`, `pubrun inspect`, and `pubrun inspect/rerun --preflight` across Set `wave2-prov` with high regression sensitivity. | yes |
| D-2 | How should `_preflight_inputs()` map non-`"sampled"` return statuses (`over_budget`, `file_changed`, `failed`/`unavailable`) from `sample_hash_file_checked()` and `fingerprint_directory()`? | `over_budget` -> `not_checked` (`INFO`); `file_changed` -> `unknown` (`WARN`, `impact="material"`); `failed`/`unavailable` -> `mismatch` (`WARN`, `evidence_status="unavailable"`, finding `preflight_input_missing`) | Collapse all non-sampled statuses into `not_checked` or emit `preflight_input_hash_mismatch` without a current digest | Matches existing `_preflight_inputs` semantics in `src/pubrun/report/reproducibility.py:4070-4145` (`max_hash_bytes` -> `not_checked`, read `OSError` -> `mismatch` + `preflight_input_missing`) while avoiding fabricated `preflight_input_hash_mismatch` findings when no `current_digest` exists. | yes |
| D-3 | Should `tests/test_reports.py` be added to `58zob-ged29`'s `- Scope-Paths:`? | Yes: add `tests/test_reports.py` to `- Scope-Paths:` and update its exact `_summarize_data_files()` dict assertion to include `"sampled": 0` | Omit `"sampled"` from `_summarize_data_files()` when zero or defer updating `tests/test_reports.py` | `_summarize_data_files()` initializes every category key to `0` by invariant (`src/pubrun/report/diagnostics.py:183-192`), `tests/test_reports.py:1160` is run in `E-05`, and no sibling child in Set `wave2-prov` edits `tests/test_reports.py`. | yes |

### Step S6

- Checked: `- Scope-Paths:` changed during Round 1 (added `tests/test_reports.py` for `PR-002`). Per `steps/s6-rereview.md` rule 1, a Round 2 re-review pass is required to verify the complete revised plan after the `- Scope-Paths:` edit.

AW-REVIEW: AGAIN

## Round 2

### Step P

- Checked: complete re-read of the revised `.aw/records/plans/pending/20261128-wave2-prov-03-58zob-ged29-downstream-show-inspect-methods-and-rerun-preflight-support.ipd.md` (lines 1-233) against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Caught and removed one bare implementation line-number hint `(around lines 490-502)` in `E-03`, replacing it with the symbolic citation `src/pubrun/report/methods.py::generate_report_multi`.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `E-03` | Cited `generate_report_multi(manifests, format_type) (around lines 490-502)` | Cited `src/pubrun/report/methods.py::generate_report_multi` without implementation line numbers | Follow Technical Writing Standard reference rule (symbol/path over line numbers) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step R1

- Checked: verified every code citation, symbol, test file, and sibling-plan reference in the revised plan (lines 1-233) after Round 1 edits; confirmed zero remaining phantom symbols, zero broken anchors, and zero bare line-number citations.

### Step R2

- Checked: verified E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`), updated 6-path `- Scope-Paths:` fence matching `## Approval and execution gate` item 2, `- Item-Dependencies: executed:90juf-cih86, executed:97fef-tas23`, carrier obligations, non-`-k` validation commands, and canonical 6-item Execution contract.

### Step R7

- Checked: confirmed updated `- Scope-Paths:` (including `tests/test_reports.py`) remains strictly disjoint from `90juf-cih86`, `97fef-tas23`, and `99teb-qer10`, and confirmed every interface assumption matches `90juf-cih86` and `97fef-tas23`.

### Step S5

- Checked: zero open questions, zero deferred/open findings, zero unescalated irreversible decisions.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|

### Step S6

- Checked: neither `E-*`/`V-*` item sets nor `- Scope-Paths:` nor `- Item-Dependencies:` changed during Round 2. Swept the complete revised plan end-to-end and verified `aw ipd lint --phase review-finalize --agent`, `aw check plans`, and `aw check reviews` pass cleanly with zero errors or warnings. No further pass is needed.

AW-REVIEW: DONE
