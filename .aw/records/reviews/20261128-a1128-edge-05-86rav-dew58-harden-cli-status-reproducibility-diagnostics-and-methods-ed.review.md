---
subject: 86rav-dew58
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/86rav-dew58.jsonl; use aw show 86rav-dew58; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 86rav-dew58

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-edge-05-86rav-dew58-harden-cli-status-reproducibility-diagnostics-and-methods-ed.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 0`). Confirmed clear, concise, active wording and verified the `flowchart TD` diagram in `## Goal` matches `E-01` and Proposed changes item 1. No proofreading-only revisions were needed.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: a1128-edge`, `- Order: 5`, `- Scope-Paths:` (8 files: `src/pubrun/report/reproducibility.py`, `src/pubrun/status.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`, `src/pubrun/report/utils.py`, `src/pubrun/__main__.py`, `tests/test_status_bugs.py`, `tests/test_report_checks_bugs.py`), `- Item-Dependencies: none`, 5 E-items in 3 task groups.

1. No: aligns CLI, status, reproducibility, diagnostics, and methods edge cases with existing fail-closed and schema contracts in `docs/cli.md` and `docs/architecture.md`.
2. No: touches CLI/status/report modules only; does not touch secret-redaction, commit, worktree-isolation, merge, or sandbox code.
3. Yes: 5 E-items in 3 task groups across 6 production modules and 2 test files covering 13 edge-case findings (`EC-30`..`EC-42`).
4. Yes: `- Scope-Paths:` explicitly lists all 8 modified files.
5. Yes: regressions in `assess_manifest_reproducibility` (`--strict`/`--fail-on`), `status` crashed-run auto-closeout, or `diagnostics` JSONL emission could cause fail-open strict checks, unintended disk mutation on `--limit 0`, or broken report output.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/report/reproducibility.py` (`assess_manifest_reproducibility`, `_assess_capture_completeness`, `_finding_action_priority`, `should_fail_strict`, `_preflight_runtime`), `src/pubrun/status.py` (`RunInfo`, `load_manifest`, `_load_from_manifest`, `_load_from_lock`, `_enrich_from_manifest`, `can_safely_auto_close_crashed_run`, `close_out_crashed_run`, `_inspect_run_lock`, `find_run`, `sort_job_tasks`, `render_short_list`, `_validate_limit`, `_format_timestamp`, `_render_summary`, `clean_runs`), `src/pubrun/report/diagnostics.py` (`read_resource_series`, `build_resources_payload`, `print_resources_report`, `print_report`, `_read_capped_log_lines`, `iter_show_section_jsonl`, `draw_ascii_chart`), `src/pubrun/report/utils.py` (`hydrate_manifest_with_report`), `src/pubrun/report/methods.py` (`generate_report`), `src/pubrun/__main__.py` (`_run_report_multi`, `main`, `_run_status`, `_run_methods`, `_run_rerun`, `_run_inspect`, `_run_report`, `_run_roots`), `src/pubrun/report/json_output.py` (`emit_json`, `emit_jsonl`, `_neutralize_broken_stdout`), and all eight test files.
- Verified: all cited modules, symbols, and test files resolve accurately against the current workspace.

### Step R2

- Checked: E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`), `- Scope-Paths:` fence, `- Item-Dependencies: none`, concrete non-tautological evidence in every `V-*`, runtime-demonstration reachability, and `## Approval and execution gate`.
- Found: `## Approval and execution gate` omitted the never-push rule, the explicit scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, the hard-MUST paste-actual-runner-output rule, and conditional runner/executor ownership of `aw ipd finalize`. Recorded as `PR-001` and fixed in place.

### Step R3

- Checked: security and privacy implications across `stat.S_ISREG` FIFO guards, fail-closed `manifest_assessment_failed` in `reproducibility.py`, and non-spoofable `schema_version`/`state_dir` envelope keys.
- Verified: all changes strictly strengthen fail-closed and DoS/spoofing resistance.

### Step R4

- Checked: correctness and data integrity (UTF-8 error handling, `RunInfo` type validation, ASCII digit checks, epoch `0.0` preservation, finite float bounds, `--limit 0` non-mutation), architecture (reuses `_validate_limit` and `_neutralize_broken_stdout`), anti-regression behavioral tests in `tests/test_status_bugs.py` and `tests/test_report_checks_bugs.py`, exact validation commands (`pytest` + `mypy`), right-sizing (5 E-items, 8 Scope-Paths), and `## Spec / documentation sync` truthfulness.
- Verified: no additional actionable defects found.

### Step S5

- Checked: `## Open questions` contains `None.`. `PR-001` was fixed in place (Low remediation risk). Zero open or deferred items remain, and zero human decisions are needed. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | R2 / Plan executability | `.aw/records/plans/pending/20261128-a1128-edge-05-86rav-dew58-harden-cli-status-reproducibility-diagnostics-and-methods-ed.ipd.md#Approval and execution gate` | `## Approval and execution gate` omitted the never-push rule, the scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, the hard-MUST paste-actual-runner-output rule, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added all missing execution-contract clauses in place (recommendation strength: very strong). |


## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-edge-05-86rav-dew58-harden-cli-status-reproducibility-diagnostics-and-methods-ed.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md` Section 11.1 citation rules. Working tree was clean (`git status --short` empty), so pre-review snapshot commit was skipped. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 0`). Found a dense 45-word single-sentence `## Goal`, unexpanded acronyms on first use, bare symbol citations lacking `path::Symbol` format, vague clauses ("reject negative `bytes_to_gb`", "(e.g. `<= 1000`)", unspecified fallback behavior), non-template right-sizing preamble, test-authoring inversion between `E-01`..`E-04` and `E-05`, inaccurate `N/A` documentation sync, and duplicate work owned by sibling plan `30duh-qaz42`.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` | Single 45-word sentence with unexpanded acronyms and simplified Mermaid flowchart | Four numbered outcomes with expanded acronyms on first use, sibling ownership paragraph naming `30duh-qaz42`, and Mermaid flowchart aligned with `E-01` | Requirements 1, 2, 5, 12(d), 12(e) (`PR-001`, `PR-008`) |
| Checklist preamble | Non-template right-sizing sentence | Template right-sizing sentence (`IPD-Z603` guidance wording) | Consistency with repo IPD template (`PR-008`) |
| `E-01`..`E-05` & `V-01`..`V-05` | Bundled test authoring in `E-05` while `V-01`..`V-04` demanded pytest output; ambiguous mechanisms and bare symbol names | Numbered per-item outcomes with `path::Symbol` citations, co-located module tests in `E-01`..`E-04`, combined validation in `E-05`, and enumerated behavioral checks in `V-01`..`V-05` | Requirements 2, 5, 6; R2/R4 right-sizing (`PR-002`, `PR-003`, `PR-005`, `PR-006`, `PR-007`, `PR-008`) |
| `## Deferred / out of scope (with reason)` | `None.` | Recorded `EC-33` and `EC-36` with `- Carrier: 30duh-qaz42` and `CHANGELOG.md` with `- Carrier-Declined:` | Cross-plan deduplication and `check.ipd-uncarried-obligation` (`PR-001`) |
| `## Spec / documentation sync` | Claimed `N/A` | Specified additive updates to `docs/cli.md` and `docs/functional_spec.md` for `methods -n/--limit` requiring `--all`, assigned to `E-04` | Accurate doc-sync contract (`PR-004`) |
| `## Approval and execution gate` | Single paragraph | Numbered 5-clause execution contract | `s7-finalize.md` execution-contract clarity (`PR-008`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| (none) | - | No unresolved ambiguities remain after in-place revisions. | None | None | very strong |

### Step T

- Checked: front matter (`- Kind: child`, `- Set: a1128-edge`, `- Order: 5`, `- Item-Dependencies: none`), `- Scope-Paths:` (8 files before revision; 10 files after adding `docs/cli.md` and `docs/functional_spec.md`), 5 E-items in 3 task groups, orchestrator `16mer-gug58`, and overlapping sibling plans.

1. Yes: changes `pubrun methods -n/--limit` without `--all` from silent ignore to exit `2` (requiring doc/spec sync in `docs/cli.md` and `docs/functional_spec.md`), changes lock-only `pubrun inspect --json` finding schema (`evidence_status: "unavailable"` plus `category`/`comparison`/`details`), changes `assess_manifest_reproducibility` exception fallback to fail closed (`manifest_assessment_failed`), and changes `render_short_list(display_limit=-1)` to raise `ValueError`.
2. No: touches CLI, status, and report/hydration modules only; does not touch secret-redaction, commit helpers, worktree isolation, merges, or sandbox enforcement.
3. Yes: spans 6 production modules (`reproducibility.py`, `status.py`, `diagnostics.py`, `methods.py`, `utils.py`, `__main__.py`), 2 user-facing documentation files, and 2 test files across 11 retained edge-case findings.
4. Yes: `- Scope-Paths:` listed 8 files before revision (omitting `docs/cli.md` and `docs/functional_spec.md`, added in `PR-004`).
5. Yes: errors in `status.py` auto-closeout or `clean_runs` affect disk mutations/deletions; errors in `reproducibility.py` affect `--strict`/`--fail-on` gates; duplicating `EC-36` (`BUG-37`) breaks `tests/test_structured_read_builders.py::test_misaligned_tree_series_excluded_from_samples` and conflicts with `30duh-qaz42`.

AW-TIER: complex

### Step R1

- Checked: every cited module, symbol, line, test, and doc section directly against the workspace:
  - `src/pubrun/report/reproducibility.py`: `_PY_VERSION_RE:101`, `_make_finding:170`, `_assess_capture_completeness:1418-1433`, `_finding_action_priority:2162-2198`, `_preflight_runtime:2418-2446`, `assess_manifest_reproducibility:4923-5013`, `should_fail_strict:5121-5176`. Confirmed `cfg.get("notices", [])` fails on non-list `notices` (for example `123`), non-string `notice["code"]` crashes `_finding_action_priority`, non-string `notice["message"]` is unguarded, fallback emits empty `findings: []` (failing open in `should_fail_strict`), and `_PY_VERSION_RE` lacks `re.ASCII` and `try/except ValueError` around `int()`.
  - `src/pubrun/status.py`: `RunInfo.load_manifest:506-518`, `_enrich_from_manifest:565-601`, `_load_from_manifest:734-890`, `_load_from_lock:892-974`, `can_safely_auto_close_crashed_run:1173-1217`, `close_out_crashed_run:1220-1266`, `find_run:1601,1635-1652`, `_format_elapsed:1677-1720`, `_format_timestamp:1792-1811`, `_render_summary:1923-1951`, `sort_job_tasks:2083-2092`, `render_short_list:2396-2462`, `_inspect_run_lock:2994-3036`, `clean_runs:3328,3406`. Caught second `if r.started_at_utc else None` site at `clean_runs:3406`, `find_run:1601` fast-path `isdigit()` check, `_enrich_from_manifest:582` unguarded dict `hostname`, and `_format_elapsed:1688` crashing on non-finite `inf`/`nan`.
  - `src/pubrun/report/diagnostics.py`: `bytes_to_gb:373-376`, `read_resource_series:407-445`, `_sparkline:456-492`, `print_report:698-740`, `draw_ascii_chart:1390-1619`, `print_resources_report:1640-1649,1825-1884`, `_load_and_hydrate_manifest_with_report:1970-1998`, `_read_lock_run_id:2001-2014`, `_read_capped_log_lines:2017-2039`, `_scan_events_summary:2087-2099`, `iter_show_section_jsonl:2349-2409`, `build_resources_payload:2458-2476`. Caught second `bytes_to_gb`, `_sparkline` overflow, `print_report`/`print_resources_report` missing general `OSError`, `print_report:732,738` swallowing `BrokenPipeError` into `DiagnosticsError`, missing `import stat`, and `test_misaligned_tree_series_excluded_from_samples` in `tests/test_structured_read_builders.py:632-652`.
  - `src/pubrun/report/utils.py`: `hydrate_manifest_with_report:324-403` (missing `import stat` and `S_ISREG`; line `402` `child_started_at_utc - parent_started_at_utc` produces `math.inf` on extreme floats).
  - `src/pubrun/report/methods.py`: `bytes_to_gb:216-221` (returns negative float on negative input); `generate_report:515` (duplicate of `30duh-qaz42` `BUG-40`).
  - `src/pubrun/report/json_output.py`: `build_json_envelope:141-159` (honors `payload["schema_version"]`), `_is_broken_pipe_error:183-191`, `_neutralize_broken_stdout:194-227`.
  - `src/pubrun/__main__.py`: `_run_methods:314-406`, `_run_rerun:666-682,787-888`, `_run_diff:1174`, `_run_resources:1250`, `_run_report:1570-1758`, `_run_report_multi:1788-1864`, `_run_inspect:2167-2194`, `_run_roots:3250-3260`, `_run_status_cross_root:3498-3507`, `_run_status:3708-3925`, `main:5805-5847`. Caught six broad `except Exception` handlers swallowing `BrokenPipeError`, all three single-root `_run_status` output branches, lock-only `_run_report` missing `S_ISREG` and epoch `0.0` truthiness (`1634`), and `_run_roots:3258` `schema_version` spoofing.
  - `docs/cli.md:90,744-771`, `docs/functional_spec.md:508-522`, `.github/workflows/ci.yml:257-262`, and `tests/test_diag_diff_cli.py:398-404`, `tests/test_status_bugs.py:256-278`, `tests/test_reproducibility_assessment.py:450-467`, `tests/test_reports.py:1432-1455`, `tests/test_methods_multi.py`. Ran `python -m pytest --collect-only -q` across all 10 target test suites (523 tests collected, exit 0).

### Step R2

- Checked: E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`, `Highest E allocated: 05`), `- Scope-Paths:` completeness (10 paths covering all 6 source modules, 2 doc files, and 2 test files), `- Item-Dependencies: none`, concrete non-tautological behavioral evidence in every `V-*`, runtime-demonstration reachability (all checks reachable by construction via local `git diff`, `pytest`, and `mypy`), carrier obligations on all deferred items (`EC-33`, `EC-36`, `CHANGELOG.md`), and the 5-clause execution contract in `## Approval and execution gate`.

### Step R3

- Checked: security and privacy effects across `stat.S_ISREG` FIFO guards (`meta_ref`, manifests, `events.jsonl`, `stdout.log`, `stderr.log`), fail-closed `manifest_assessment_failed` in `reproducibility.py` (recording only `type(exc).__name__`, not raw exception text), stripping `"schema_version"`/`"pubrun_version"` and enforcing `"state_dir"` precedence against untrusted `**entry` spoofing in JSONL envelopes, and capping `chart_width`/`height` against memory exhaustion DoS. No secrets or new egress paths introduced.

### Step R4

- Checked: correctness and data integrity (UTF-8 error handling, `RunInfo` type validation, ASCII digit checks with `ValueError` catch, epoch `0.0` preservation, finite float bounds, post-limit crashed-run closeout across all three `_run_status` branches, broken-pipe pass-through past broad `except Exception`), architecture (reuses `_validate_limit`, `_is_broken_pipe_error`, `_neutralize_broken_stdout`, `_make_finding`), anti-regression (`tests/test_status_bugs.py` legacy hostname tests, `tests/test_diag_diff_cli.py` lock-only inspect tests, `tests/test_reports.py` narrow chart tests, and preserving `tests/test_structured_read_builders.py` by deferring `EC-36` to `30duh-qaz42`), validation (10 pytest suites + 3 CI `mypy` platforms + doc dash check + CI matrix note), right-sizing (co-located tests inside `E-01`..`E-04`, 5 E-items total), and `## Spec / documentation sync` (`docs/cli.md`, `docs/functional_spec.md`).

### Step R5

- Checked: all eight reviewer personas per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`:
  1. **QA / QC engineer:** Verified every failure mode directly in source; caught second `clean_runs` epoch `0.0` site, second `bytes_to_gb`, `_format_elapsed(inf)`, `_sparkline` overflow, `find_run` fast-path `isdigit()`, and all six broad `except Exception` broken-pipe swallows.
  2. **Testing and regression expert:** Caught immediate breakage of `tests/test_structured_read_builders.py::test_misaligned_tree_series_excluded_from_samples` if `EC-36` stayed here, co-located module tests with `E-01`..`E-04`, added `test_diag_diff_cli.py` and `test_methods_multi.py`, added all three CI `mypy` platforms, and verified 523 tests collect cleanly.
  3. **UI / UX expert:** Verified clean exit `0` and silent stderr when piping CLI commands to `head`, explicit exit `2` guidance for `pubrun methods -n` without `--all` matching `bundle`, and non-negative elapsed formatting on clock skew.
  4. **Architect:** Reused existing canonical helpers (`_is_broken_pipe_error`, `_neutralize_broken_stdout`, `_validate_limit`, `_make_finding`), kept `_run_report` positional signature backward-compatible, and preserved clean Set ownership boundaries with `30duh-qaz42`.
  5. **Software engineer:** Eliminated vague specifications ("reject negative", "(e.g. `<= 1000`)", unspecified fallback and preflight error outputs) and noted sibling edits to preserve in shared files.
  6. **Power user:** Confirmed `pubrun show --dir .` works without false ambiguity, `pubrun status --limit 0` is strictly read-only, and piping `pubrun show`/`methods`/`status` to `head` emits no error noise.
  7. **Novice:** Expanded acronyms on first use, structured `## Goal` into numbered outcomes, aligned the Mermaid diagram with `E-01`, and synchronized `docs/cli.md` and `docs/functional_spec.md`.
  8. **Stakeholder:** Confirmed all 11 retained edge-case defects are addressed fail-closed with zero silent deferrals and both duplicates (`EC-33`, `EC-36`) explicitly carried by `30duh-qaz42`.

### Step R6

- Checked: decomposition and conceptual density. `86rav-dew58` is child 05 of 9 in Set `a1128-edge`. After deferring `EC-33` and `EC-36` to `30duh-qaz42` and co-locating tests with each owning E-item, it has 5 focused E-items (`E-01`..`E-05`) and 10 Scope-Paths (6 source, 2 doc, 2 test), matching the orchestrator's 5-E-item boundary and sibling `69puy-fex94`. No further split needed.

### Step R7

- Checked: alignment with Set `a1128-edge` orchestrator `16mer-gug58` (Order 0), whole-Set verifier `56yej-vod44` (Order 9, depends on `executed:86rav-dew58`), and all overlapping pending plans in other Sets:
  - `30duh-qaz42` (Set `a1128-bugs`, Order 6): directly duplicates `EC-33` (`BUG-40`, `methods.py::generate_report`) and `EC-36` (`BUG-37`, `diagnostics.py` tree alignment + `tests/test_structured_read_builders.py`). Both removed from `86rav-dew58` and deferred with `- Carrier: 30duh-qaz42`. `30duh-qaz42` also edits `_get_manifest_path`, `_run_inspect`, `hydrate_manifest_with_report`, and `format_reproducibility_detail` (distinct code regions; sibling preservation noted).
  - `69puy-fex94` (Set `a1128-compat`, Order 3): edits `_norm_run_dir_key`, `report_parser`, and `docs/cli.md#show` / `docs/functional_spec.md#11.6` (disjoint from `86rav-dew58`'s `methods` doc sections).
  - `94wej-gim89` (Set `a1128-memres`, Order 3): bounds `events.jsonl` line reads in `read_resource_series` and `_scan_events_summary` (disjoint from `S_ISREG` pre-open check; sibling preservation noted).
  - `53yep-dov19`, `72bop-ruw96`, `56pum-ciw49`, `41kuk-qad81`, `13pah-toz62`, `93suc-fig51`, `58pox-xop41`, `68wih-fot15`, `85bad-mux86`: touch overlapping files in disjoint functions/features; no duplicate fixes found; sibling preservation noted in `E-01`..`E-04`.

### Step S5

- Checked: `## Open questions` is `None.`. All 8 findings (`PR-001`..`PR-008`) had Low Remediation Risk and were fixed in place. Recorded reversible evidence-based decisions `D-1` through `D-6` below. Zero unresolved or blocking human questions remain; lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | R7 / R4.D | `.aw/records/plans/pending/20261128-a1128-bugs-06-30duh-qaz42-fix-cli-selector-report-diagnostics-hydration-and-methods-bu.ipd.md` E-02 (`BUG-37`), E-04 (`BUG-40`); `tests/test_structured_read_builders.py::TestBuildResourcesPayload::test_misaligned_tree_series_excluded_from_samples:632-652`; `src/pubrun/report/methods.py::generate_report:515` | `EC-33` (`methods.generate_report` `"unavailable"` slicing) and `EC-36` (`diagnostics.py` misaligned tree-series preservation) duplicate sibling plan `30duh-qaz42`, and implementing `EC-36` here would break `test_misaligned_tree_series_excluded_from_samples` which is outside `86rav-dew58`'s `- Scope-Paths:`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed `EC-33` and `EC-36` from E-03/Proposed changes/V-03 and deferred both with `- Carrier: 30duh-qaz42` (`D-1`, recommendation strength: very strong). |
| PR-002 | HIGH | UNDER-SCOPE | R1 / R4.A | `src/pubrun/__main__.py::_run_methods:403`, `_run_rerun:884`, `_run_diff:1174`, `_run_resources:1250`, `_run_report:1577,1583,1755`, `_run_report_multi:1861`; `src/pubrun/report/diagnostics.py::print_report:732,738`; `src/pubrun/report/json_output.py::_is_broken_pipe_error:183-191` | Catching `BrokenPipeError` only at `main()` fails because six CLI handlers and `diagnostics.py::print_report` catch broad `except Exception` around stdout writes (swallowing broken pipes into exit `1` noise or `DiagnosticsError`), and Windows broken pipes can arrive as `OSError(errno.EINVAL)`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required re-raising `_is_broken_pipe_error` `OSError` before every broad `except Exception` in `print_report` (E-03) and all six CLI handlers (E-04), handled once in `main()` via `_neutralize_broken_stdout` (`D-2`, recommendation strength: very strong). |
| PR-003 | HIGH | UNDER-SCOPE | R1 / R4.A | `src/pubrun/report/methods.py::bytes_to_gb:216-221`; `src/pubrun/report/diagnostics.py::bytes_to_gb:373-376`, `_sparkline:480-492`, `draw_ascii_chart:1418-1542`, `print_resources_report:1877`; `src/pubrun/report/utils.py::hydrate_manifest_with_report:400-403`; `src/pubrun/status.py::_format_elapsed:1684-1688` | Missed the second `bytes_to_gb` (`diagnostics.py:373`), left "reject negative `bytes_to_gb`" ambiguous between returning `0.0` and raising, left `chart_width` cap non-definite ("e.g. `<= 1000`"), omitted `_sparkline` and `_format_elapsed(inf)` overflow paths, and did not specify `age_seconds = None` on non-finite subtraction in `hydrate_manifest_with_report`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified exact contracts in E-02 (`_format_elapsed` non-finite/`bool` -> `"unknown"`) and E-03 (both `bytes_to_gb` return `0.0` for `<= 0`; `_MAX_CHART_WIDTH = 1000`, `_MAX_CHART_HEIGHT = 200`; finite guards in `draw_ascii_chart`, `_sparkline`, and `hydrate_manifest_with_report`) (`D-3`, recommendation strength: very strong). |
| PR-004 | MEDIUM | UNDER-SCOPE | R4 / Doc sync | `docs/cli.md:90,749-763`; `docs/functional_spec.md:521`; `src/pubrun/__main__.py::_run_bundle:4335-4339` | `## Spec / documentation sync` claimed `N/A`, but making `pubrun methods -n/--limit` without `--all` exit `2` contradicts `docs/cli.md:90` and `docs/functional_spec.md:521`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `docs/cli.md` and `docs/functional_spec.md` to `- Scope-Paths:`, updated `## Spec / documentation sync`, and assigned the targeted additive updates (with zero added em/en dashes) to E-04/V-04 (`D-4`, recommendation strength: very strong). |
| PR-005 | MEDIUM | UNDER-SCOPE | R1 / R4.A | `src/pubrun/status.py::clean_runs:3406`, `find_run:1601`, `_enrich_from_manifest:582`; `src/pubrun/report/diagnostics.py::print_report:701`, `print_resources_report:1643`, `read_resource_series:416`, `_scan_events_summary:2089`; `src/pubrun/__main__.py::_run_report:1573-1584,1634,1689-1700`, `_run_status:3708-3925`, `_run_status_cross_root:3505`, `_run_roots:3258` | Omitted sibling occurrences of the same bugs: second `clean_runs` epoch `0.0` check (`3406`) and `_run_report:1634`; `find_run:1601` fast-path `isdigit()`; `_enrich_from_manifest:582` dict hostname; `print_report`/`print_resources_report` general `OSError`; `S_ISREG` on lock-only `_run_report` logs and `events.jsonl`; all three single-root `_run_status` branches for post-limit auto-closeout; and `"schema_version"` stripping in `_run_roots:3258`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added every missed site, `import stat` requirement, and all three `_run_status` branches to E-02, E-03, E-04 and V-02..V-04 (`D-5`, recommendation strength: very strong). |
| PR-006 | MEDIUM | UNDER-SCOPE | R1 / R4.A | `src/pubrun/report/reproducibility.py::_assess_capture_completeness:1418-1433`, `_finding_action_priority:2175-2198`, `_preflight_runtime:2420-2446`, `assess_manifest_reproducibility:4981-5013` | E-01 did not guard non-string/blank `notice["message"]`, did not specify updating `capture_completeness` in `fallback_categories` (`status="gaps"`, `warn_count=1`) for consistency with `manifest_assessment_failed`, and did not specify `_preflight_runtime`'s fallback check on `int()` `ValueError`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified all three contracts explicitly in E-01, Proposed changes #1, and V-01 (`D-6`, recommendation strength: very strong). |
| PR-007 | MEDIUM | UNDER-SCOPE | R4.E / Validation | `.github/workflows/ci.yml:257-262`; `AGENTS.md#Matrix-validation discipline`; plan `Required tests / validation` and `E-05`/`V-05` | Validation omitted `tests/test_diag_diff_cli.py` and `tests/test_methods_multi.py`, ran only single-platform `mypy` on 6 files instead of CI's 3-platform `mypy` checks, and lacked POSIX-only FIFO skip reporting and the CI matrix note. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded E-05, V-05, and `## Required tests / validation` to run all 10 pytest suites, all 3 CI `mypy` platforms, the doc dash check, and explicit skip/matrix reporting (recommendation strength: strong). |
| PR-008 | MEDIUM | IN-SCOPE | Step P / R2 / R4 | Plan `## Goal`, checklist preamble, `E-01`..`E-05`, `V-01`..`V-05`, `## Approval and execution gate` before revision | Deferred all test authoring to `E-05` while `V-01`..`V-04` demanded pytest output; dense single-sentence Goal; unexpanded acronyms; bare symbol citations; non-template right-sizing sentence; single-paragraph gate. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Co-located per-module regression tests into `E-01`..`E-04`, enumerated per-case checks in `V-01`..`V-05`, standardized `path::Symbol` citations, expanded acronyms, structured `## Goal` and diagram, adopted template preamble and 5-clause execution contract (recommendation strength: strong). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Should `86rav-dew58` keep `EC-33` (`methods.generate_report`) and `EC-36` (`diagnostics.py` tree alignment) or defer them to `30duh-qaz42`? | Defer both `EC-33` and `EC-36` with `- Carrier: 30duh-qaz42`. | Implement in both plans (causes merge conflict and breaks `tests/test_structured_read_builders.py::test_misaligned_tree_series_excluded_from_samples` in `86rav-dew58`). | `.aw/records/plans/pending/20261128-a1128-bugs-06-30duh-qaz42-fix-cli-selector-report-diagnostics-hydration-and-methods-bu.ipd.md` E-02 & E-04; `tests/test_structured_read_builders.py:632-652` | yes |
| D-2 | How should CLI commands avoid error noise and exit `1` on `BrokenPipeError`? | Re-raise `_is_broken_pipe_error` `OSError` before broad `except Exception` handlers in `diagnostics.py::print_report` and `__main__.py`, then catch once in `main()` and call `_neutralize_broken_stdout(sys.stdout)` before returning exit `0`. | Catch `BrokenPipeError` only at top of `main()` (silently bypassed by six broad `except Exception` handlers and misses Windows `errno.EINVAL`). | `src/pubrun/__main__.py:403,884,1174,1250,1577,1583,1755,1861`; `src/pubrun/report/diagnostics.py:732,738`; `src/pubrun/report/json_output.py:183-227` | yes |
| D-3 | How should `bytes_to_gb` handle negative values, and what definite chart dimension caps should apply? | Both `methods.py::bytes_to_gb` and `diagnostics.py::bytes_to_gb` return `0.0` for `bytes_val <= 0`; cap chart width at `_MAX_CHART_WIDTH = 1000` and height at `_MAX_CHART_HEIGHT = 200`. | Raise `ValueError` in `bytes_to_gb` (crashes `generate_report` on corrupt manifests, contradicting existing `0.0` degradation for `bool`/non-finite inputs); leave cap unspecified. | `src/pubrun/report/methods.py:216-221`; `src/pubrun/report/diagnostics.py:373-376,1418-1419,1877` | yes |
| D-4 | Should `86rav-dew58` update `docs/cli.md` and `docs/functional_spec.md` for `methods -n/--limit` requiring `--all`? | Add both docs to `- Scope-Paths:` and apply the 3-line additive sync inside E-04. | Leave `## Spec / documentation sync` as `N/A` (leaves `docs/cli.md:90` and `docs/functional_spec.md:521` contradicting exit-2 behavior). | `docs/cli.md:90,749-763`; `docs/functional_spec.md:521`; `src/pubrun/__main__.py:4335-4339` | yes |
| D-5 | How should single-root `_run_status` apply `--limit` before crashed-run auto-closeout across grouped and `--job` views? | Move auto-closeout after `limit` slicing in all three branches (`ordered_tasks`, runs inside `grouped_items[:limit]`, and `runs`) wrapped in `try/except (OSError, UnicodeDecodeError, ValueError)`. | Slice `matched[:limit]` before grouping (breaks array-group limit semantics where `--limit` caps top-level displayed rows). | `src/pubrun/__main__.py:3815-3925` | yes |
| D-6 | What should `assess_manifest_reproducibility`'s exception fallback emit and how should `_preflight_runtime` handle `int()` `ValueError`? | Emit `manifest_assessment_failed` (`WARN`, `material`, `unavailable`, `capture_completeness`) and set `capture_completeness` fallback category to `status="gaps"`, `warn_count=1`; in `_preflight_runtime`, fall through to the existing unparseable-version check (`comparison="unknown"`, `evidence_status="unavailable"`). | Leave fallback `categories` at `warn_count=0` (inconsistent with `findings`) or return no check from `_preflight_runtime` (drops `python_version` preflight check). | `src/pubrun/report/reproducibility.py:2420-2446,4981-5013,5121-5176` | yes |

### Step S6

- Checked: `steps/s6-rereview.md` trigger rules against Round 2 edits. Round 2 expanded `- Scope-Paths:` (added `docs/cli.md` and `docs/functional_spec.md`) and materially revised `E-01`..`E-05` and `V-01`..`V-05`, so a Round 3 verification sweep is required before finalization.

AW-REVIEW: AGAIN

## Round 3

### Step R1

- Checked: re-read the entire revised `.aw/records/plans/pending/20261128-a1128-edge-05-86rav-dew58-harden-cli-status-reproducibility-diagnostics-and-methods-ed.ipd.md` after Round 2 edits. Verified every `path::Symbol` and `path#Heading` citation against the current files, swept for superseded tokens (`unavaila`, `tree_rss_bytes`, `tree_cpu_percent`, `N/A`, `e.g. <= 1000`, `²\.³`), and confirmed zero stale or contradictory occurrences remain (references to `EC-33`/`EC-36` appear only in the explicit `Deferred / out of scope` and sibling-ownership notes pointing to `30duh-qaz42`).

### Step R2

- Checked: re-verified 1:1 `E-01`..`E-05` <-> `V-01`..`V-05` bijection, `- Highest E allocated: 05`, 10-path `- Scope-Paths:` parity with gate clause 2, `- Item-Dependencies: none`, valid `- Carrier:` / `- Carrier-Declined:` lines on all three deferred items, compliant 5-clause execution contract, `- Status: reviewed`, `- Readiness: go-pending-approval`, `- Review-Depth: complex`, newest-first `## Workflow history`, and `aw ipd lint --phase review-finalize --agent` clean disposition.

### Step R7

- Checked: re-verified alignment with orchestrator `16mer-gug58`, whole-Set verifier `56yej-vod44`, and sibling plan `30duh-qaz42` (no remaining duplicate fixes; `docs/cli.md` and `docs/functional_spec.md` edits target `methods` only, disjoint from `69puy-fex94`'s `show`/`report` edits).

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Step S6

- Checked: Round 3 sweep confirmed zero new findings, zero changes to `E-*`/`V-*`, `- Scope-Paths:`, or `- Item-Dependencies:` in Round 3, and full cross-section consistency.

AW-REVIEW: DONE
