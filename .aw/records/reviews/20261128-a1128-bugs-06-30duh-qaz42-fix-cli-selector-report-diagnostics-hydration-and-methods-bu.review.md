---
subject: 30duh-qaz42
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/30duh-qaz42.jsonl; use aw show 30duh-qaz42; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 30duh-qaz42

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-06-30duh-qaz42-fix-cli-selector-report-diagnostics-hydration-and-methods-bu.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 7`, `error: 0`, `warning: 0`, `info: 7` `IPD-C802`). Clear, concise, active wording; no diagram required under Requirement 12(c).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: a1128-bugs`, `- Order: 6`, `- Scope-Paths:` (8 files: `src/pubrun/__main__.py`, `src/pubrun/report/crash_diag.py`, `src/pubrun/report/diagnostics.py`, `src/pubrun/report/methods.py`, `src/pubrun/report/utils.py`, `src/pubrun/report/reproducibility.py`, `tests/test_report_checks_bugs.py`, `tests/test_structured_read_builders.py`), `- Item-Dependencies: executed:38poh-hub60`, 5 E-items in 5 task groups.

1. No: restores existing documented CLI, report, and hydration behavior without introducing new CLI flags, config keys, or manifest schema changes.
2. No: touches CLI/report modules only; does not touch secret-redaction, commit, worktree-isolation, merge, or sandbox code.
3. Yes: 5 E-items in 5 task groups across 6 production modules and 2 test files fixing 6 bugs.
4. Yes: `- Scope-Paths:` explicitly lists all 8 modified files.
5. Yes: regressions in `_get_manifest_path`, `build_resources_payload`, `diagnose_run`, or `hydrate_manifest_with_report` could misdirect `pubrun show` crash closeout, corrupt JSONL resource series, or alter exported bundles.

AW-TIER: standard

### Step R1

- Checked: `src/pubrun/__main__.py` (`_get_manifest_path`, `_resolve_direct_manifest_path`, `_run_inspect`), `src/pubrun/report/crash_diag.py` (`diagnose_run`, `_evaluate_applicability`), `src/pubrun/report/diagnostics.py` (`read_resource_series`, `build_resources_payload`, `iter_resources_jsonl`, `print_report`, `print_resources_report`, `format_resource_digest`), `src/pubrun/report/methods.py` (`generate_report`), `src/pubrun/report/utils.py` (`hydrate_manifest_with_report`), `src/pubrun/report/reproducibility.py` (`format_reproducibility_detail`), `src/pubrun/report/output.py` (`get_color_mode`, `set_color_mode`), `src/pubrun/reconcile/sidecar.py` (`load_reconciliation`), `tests/test_structured_read_builders.py` (`test_misaligned_tree_series_excluded_from_samples`), all seven test files, and prerequisite plan `38poh-hub60` (`.aw/records/plans/pending/20261128-a1128-bugs-04-38poh-hub60-fix-out-of-band-reconciliation-engine-sidecar-and-slurm-bugs.ipd.md`).
- Verified: every cited file, symbol, and dependency resolves accurately against the current workspace.

### Step R2

- Checked: E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`), `- Scope-Paths:` fence, `- Item-Dependencies: executed:38poh-hub60`, concrete non-tautological evidence in every `V-*`, runtime-demonstration reachability, and `## Approval and execution gate`.
- Found: `## Approval and execution gate` omitted the never-push rule, the explicit scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, and conditional runner/executor ownership of `aw ipd finalize`. Recorded as `PR-001` and fixed in place.

### Step R3

- Checked: security and privacy implications across `.pubrun.lock` parent fallback restriction, `reconciliation.json` sidecar reading, `exec` hydration suppression preservation, and color mode handling.
- Verified: restricting `.pubrun.lock` parent fallback prevents unintended mutation (`close_out_crashed_run`) of an unrelated parent run; reading `reconciliation.json` depends on `executed:38poh-hub60` for validated `adapter`/`reason` fields; preserving suppressed `python`/`packages` prevents leaking parent environment metadata into `exec` bundles.

### Step R4

- Checked: correctness and data integrity, architecture (reuses `load_reconciliation`, `hydrate_manifest_with_report`, and `get_color_mode`), anti-regression behavioral tests in `tests/test_report_checks_bugs.py` and `tests/test_structured_read_builders.py`, exact validation commands (`pytest` + `mypy`), right-sizing (5 E-items, 8 Scope-Paths), and `## Spec / documentation sync` truthfulness.
- Verified: no additional actionable defects found.

### Step S5

- Checked: `## Open questions` contains `None.`. `PR-001` was fixed in place (Low remediation risk). Zero open or deferred items remain, and zero human decisions are needed. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | R2 / Plan executability | `.aw/records/plans/pending/20261128-a1128-bugs-06-30duh-qaz42-fix-cli-selector-report-diagnostics-hydration-and-methods-bu.ipd.md#Approval and execution gate` | `## Approval and execution gate` omitted the never-push rule, the scope-fence (`--scope-reason`/`--scope-ack`) clause, the resolved-open-questions prerequisite, and conditional runner/executor ownership of `aw ipd finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added all missing execution-contract clauses in place (recommendation strength: very strong). |


## Round 2

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-a1128-bugs-06-30duh-qaz42-fix-cli-selector-report-diagnostics-hydration-and-methods-bu.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and Section 11.1 code-citation rules. The plan was tracked and unchanged (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, 7 non-blocking `IPD-C802` advisories only) before revision. Writing fixes: expanded CLI, CWD, JSONL, OOM, and ANSI on first use (requirement 1); normalized code references to `path::Symbol` (Section 11.1); added a Mermaid flowchart for E-03's branching reconciled-run applicability flow in `diagnose_run` (requirement 12(b)); and phrased test function names in V-02 as non-binding pointers beside the pinned behaviors.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal, E-01, E-02, E-03, E-04 | Unexpanded CLI, CWD, JSONL, OOM, ANSI | Expanded on first use | Requirement 1 (PR-204) |
| Goal | No diagram for E-03 branching sidecar/applicability flow | Added Mermaid `flowchart TD` for `diagnose_run` | Requirement 12(b) (PR-204) |
| Checklist preamble, Gate | No cross-plan overlap note for E-03 | Added sibling overlap rule naming `58pox-xop41` and `53yep-dov19` and explicit `executed:38poh-hub60` prerequisite in Gate | Cross-plan safety (PR-202) |
| E-01 to E-04, Proposed changes | Shortened symbol names (`methods.py:generate_report`) and underspecified edge cases | Full `path::Symbol` citations and explicit compatibility/precedence contracts | Section 11.1 and executability (PR-201, PR-202, PR-203) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|
| None | - | No unresolved proofreading ambiguity remains after Round 2 revisions. | None | None | very strong |

### Step T

1. No. Restores existing documented CLI, report, and hydration behavior without introducing new CLI flags, config keys, or manifest schema changes.
2. No. Touches CLI selector resolution and read-only report/hydration modules only; does not touch secret redaction, commits, worktree isolation, merges, or the sandbox.
3. Yes. Five execution items in five task groups spanning six production modules and two test files to fix six distinct bugs (`BUG-36`..`BUG-41`).
4. Yes. `- Scope-Paths:` lists all eight modified files.
5. Yes. Regressions in `read_resource_series` break `print_resources_report` and `tests/test_reports.py`; sidecar precedence bugs in `diagnose_run` misclassify reconciled runs; and `_get_manifest_path` regressions can trigger `close_out_crashed_run` on an unrelated parent lock.

AW-TIER: standard

### Step R1

- Checked: every cited file and symbol against the current checkout: `src/pubrun/__main__.py` (`_get_manifest_path` lines 217-255, `_resolve_direct_manifest_path` lines 950-966, `_emit_lock_only_crash_banner` lines 1598-1624, `_run_inspect` lines 2135-2287), `src/pubrun/report/diagnostics.py` (`read_resource_series` lines 407-445, `format_resource_digest` lines 495-525, `print_report` lines 870-887, `print_resources_report` lines 1621-1855, `build_resources_payload` lines 2430-2618, `iter_resources_jsonl` lines 2621-2639), `src/pubrun/report/crash_diag.py` (`_evaluate_applicability` lines 582-665, `diagnose_run` lines 1636-1765, `_effective_color` lines 1844-1857), `src/pubrun/report/utils.py` (`_is_direct_section` lines 97-103, `hydrate_manifest_with_report` lines 213-460), `src/pubrun/report/methods.py` (`generate_report` lines 425-550, `_commit_of` lines 623-627, `generate_report_multi` lines 679-783), `src/pubrun/report/reproducibility.py` (`format_reproducibility_detail` lines 5247-5327), `src/pubrun/bundle/export.py` (`hydrate_manifest_with_report` line 535), `tests/test_reports.py` (`test_read_resource_series_prefilter_and_finite_guards` lines 1412-1430), `tests/test_structured_read_builders.py` (`test_misaligned_tree_series_excluded_from_samples` lines 632-653, `test_non_finite_samples_filtered` lines 686-717), all seven test files in E-05, `.github/workflows/ci.yml` (`mypy` checks lines 258-262), prerequisite `38poh-hub60`, and overlapping siblings `58pox-xop41` and `53yep-dov19`.

### Step R2

- Checked: E/V bijection (`E-01`..`E-05` to `V-01`..`V-05`), scope fence, dependencies (`executed:38poh-hub60`), runtime-demonstration reachability, and execution contract. Found that E-02 left the `read_resource_series` return contract ambiguous in a way that risks breaking either `tests/test_reports.py` or `tests/test_structured_read_builders.py` (PR-201); E-03 missed `_emit_lock_only_crash_banner`, left sidecar vs `run_status` precedence undefined, claimed `print_report` needed editing when it already calls `diagnose_run(run_dir, manifest)`, and omitted a sibling-overlap rule for `58pox-xop41`/`53yep-dov19` (PR-202); E-04 needed exact guard conditions for BUG-39 and BUG-41 (`use_color=False`) (PR-203); and E-05/V-05 omitted multi-platform `mypy` and CI matrix confirmation (PR-204).

### Step R3

- Checked: security, privacy, and read-only guarantees. Restricting `.pubrun.lock` parent fallback in E-01 prevents `pubrun show` from running `close_out_crashed_run` on an unrelated parent lock. E-03 reads `reconciliation.json` strictly read-only via `pubrun.reconcile.sidecar.load_reconciliation` (which refuses symlinks and, after `executed:38poh-hub60`, validates `adapter` and `reason`). E-04's BUG-39 fix prevents leaking parent Python/package metadata into hydrated `pubrun exec` manifests and exported bundles (`src/pubrun/bundle/export.py:535`).

### Step R4

- Checked: engineering rubric (A, C, D, E, F), anti-regression invariants (`read_resource_series` compact lists, 5-key monkeypatch fallback, `exec` hydration of non-Python sections, `use_color=False` guard), multi-platform `mypy` and CI matrix discipline, right-sizing (5 E-items, 8 Scope-Paths), and `## Spec / documentation sync`. All gaps recorded in `PR-201`..`PR-204` and fixed in place.

### Step S5

- Checked: open questions (none in the plan), Round 2 findings, and reversibility. All four Round 2 findings were resolved from repository evidence and fixed in place with Low Remediation Risk; every decision is reversible (`Reversible: yes`). No finding remains `OPEN` or `DEFERRED`, and no human question is needed.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-201 | HIGH | IN-SCOPE | R1 / R4 BUG-37 `read_resource_series` contract | `src/pubrun/report/diagnostics.py:407-445,1825-1855,2544-2597`; `tests/test_reports.py:1412-1430` (`series["tree_rss"] == [4096.0]`); `tests/test_structured_read_builders.py:686-717` (5-key `read_resource_series` monkeypatch) | E-02 did not specify how `read_resource_series` and `build_resources_payload` preserve both existing contracts: putting `None` into `tree_rss`/`tree_cpu` breaks `test_reports.py` and `print_resources_report`, while requiring new keys unconditionally breaks `test_non_finite_samples_filtered`'s 5-key monkeypatch. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified keeping compact `tree_rss`/`tree_cpu`, adding additive `tree_rss_aligned`/`tree_cpu_aligned` (`List[Optional[float]]`), and preferring aligned keys in `build_resources_payload` with 5-key fallback; added `tests/test_reports.py` and `iter_resources_jsonl` checks to V-02. Recommendation strength: very strong. |
| PR-202 | HIGH | IN-SCOPE | R1 / R2 / R4 BUG-38 sidecar precedence, missed caller, and sibling overlap | `src/pubrun/__main__.py:1598-1624` (`_emit_lock_only_crash_banner` hardcodes `run_status="crashed"`), `:2141-2146,2221` (`_run_inspect`); `src/pubrun/report/crash_diag.py:589-594` (`run_status` checked first); `src/pubrun/report/diagnostics.py:873` (`print_report`); siblings `58pox-xop41` E-01 & `53yep-dov19` E-01 | E-03 missed `_emit_lock_only_crash_banner`, did not specify that a valid sidecar `status` must override caller `run_status` before `_evaluate_applicability` (and append `"reconciliation.json"` to `evidence_sources_checked`), listed `print_report` for editing even though it already calls `diagnose_run(run_dir, manifest)`, and omitted a sibling-overlap rule for `58pox-xop41` and `53yep-dov19`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified sidecar-over-`run_status` precedence and `"reconciliation.json"` evidence in `diagnose_run`, updated `_run_inspect` and `_emit_lock_only_crash_banner`, clarified `print_report` needs no edit (test-only), and added a sibling-overlap rule naming `58pox-xop41` and `53yep-dov19`. Recommendation strength: very strong. |
| PR-203 | MEDIUM | IN-SCOPE | R1 / R4 BUG-39/40/41 exact guard contracts | `src/pubrun/report/utils.py:424-431` (`hydrate_manifest_with_report`); `src/pubrun/report/methods.py:515` (`generate_report`); `src/pubrun/report/reproducibility.py:5257` (`format_reproducibility_detail`); `src/pubrun/report/crash_diag.py:1844-1857` (`_effective_color`) | E-04 did not explicitly state that `exec` hydration must still hydrate incomplete non-Python sections (`hardware`, `host`, `git`, `environment`), nor that `format_reproducibility_detail(..., use_color=False)` must remain colorless even when `get_color_mode() == "always"` (mirroring `_effective_color`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified exact guard contracts for BUG-39, BUG-40, and BUG-41 in E-04, Proposed changes, Required tests, and V-04. Recommendation strength: strong. |
| PR-204 | MEDIUM | UNDER-SCOPE | P / R4 multi-platform `mypy`, CI matrix, and writing | `.github/workflows/ci.yml:258-262` (`mypy --platform win32`, `mypy --platform darwin`); `AGENTS.md` Matrix-validation discipline; `30duh-qaz42` Goal, E-01..E-05, V-05 | E-05/V-05 ran only bare `mypy` without `win32`/`darwin` checks or the CI matrix confirmation note; acronyms CLI, CWD, JSONL, OOM, and ANSI were unexpanded on first use; and E-03's branching applicability flow lacked a diagram. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `mypy --platform win32`, `mypy --platform darwin`, and the CI matrix note to E-05/V-05; expanded acronyms on first use; and added a Mermaid flowchart for E-03 in Goal. Recommendation strength: strong. |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-201 | How should `read_resource_series` expose per-sample aligned tree series without breaking existing callers? | Keep compact `tree_rss`/`tree_cpu` and add additive `tree_rss_aligned`/`tree_cpu_aligned` (`List[Optional[float]]`), with 5-key fallback in `build_resources_payload` | Store `None` directly in `tree_rss`/`tree_cpu` (breaks `test_reports.py` and `print_resources_report`) | `tests/test_reports.py:1429-1430`, `src/pubrun/report/diagnostics.py:1826-1855`, `tests/test_structured_read_builders.py:686-717` | yes |
| D-202 | Should valid `reconciliation.json` `status` override caller-passed `run_status` in `diagnose_run` when the manifest is unfinalized? | Yes; override `run_status` before `_evaluate_applicability`, AND fix `_run_inspect` and `_emit_lock_only_crash_banner` not to hardcode `"crashed"` | Fix only callers (leaves any caller passing `run_status="crashed"` broken on reconciled `"completed"` runs) | `src/pubrun/report/crash_diag.py:589-594`, `src/pubrun/__main__.py:1608,2145`, sibling `58pox-xop41` E-01 | yes |
| D-203 | Does `format_reproducibility_detail(..., use_color=False)` stay colorless when `get_color_mode() == "always"`? | Yes; mirror `crash_diag.py::_effective_color` | Let `get_color_mode() == "always"` override explicit `use_color=False` | `src/pubrun/report/crash_diag.py:1844-1857` (`if not use_color: return False`) | yes |

### Step S6

- Checked: whether Round 2 edits require another pass. No `E-*` or `V-*` item was added or removed, and neither `- Scope-Paths:` nor `- Item-Dependencies:` changed. I re-read the entire revised plan (lines 1-177) across Goal, Mermaid flowchart, sibling overlap rule, E-01..E-05, Proposed changes, Required tests, V-01..V-05, and the execution gate. The sweep caught test function names in V-02 written as bare bars instead of non-binding pointers beside the pinned behaviors, which was reconciled in place. No further findings.

AW-REVIEW: DONE
