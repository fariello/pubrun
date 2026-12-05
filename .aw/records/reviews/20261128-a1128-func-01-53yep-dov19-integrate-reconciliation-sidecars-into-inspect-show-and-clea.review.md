---
subject: 53yep-dov19
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/53yep-dov19.jsonl; use aw show 53yep-dov19; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 53yep-dov19

## Round 1

### Proofreading

### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Approval and execution gate` | Brief gate paragraph missing resolved-questions, scope-fence justification, never-push, and conditional finalize ownership | Replaced with full execution contract including conditional runner/executor `aw ipd finalize` ownership | PR-001: conform to plan-review execution-contract requirements |
| `## Deferred / out of scope (with reason)` | Deferred items named `96dof-muv52` and `72bop-ruw96` only in prose | Added `- Carrier: 96dof-muv52` and `- Carrier: 72bop-ruw96` | PR-002: satisfy `check.ipd-uncarried-obligation` |

### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. Yes: changes `pubrun inspect`, `pubrun show`, `pubrun show --json`, `assess_run`, and `pubrun clean` behavior and contracts.
2. No: touches `src/pubrun/report/`, `src/pubrun/__main__.py`, and `src/pubrun/status.py`.
3. No: 4 execution items across 3 task groups, 6 Scope-Paths.
4. Yes: `- Scope-Paths:` lists `crash_diag.py`, `diagnostics.py`, `reproducibility.py`, `__main__.py`, `status.py`, and `tests/test_reconcile_consumers.py`.
5. Yes: `safe_delete_run_dir` and `clean_runs` delete run directories; a bug in remote-lock verification could delete an active remote HPC run.

### Step R1

- Checked: `src/pubrun/report/crash_diag.py` (`diagnose_run`, `_evaluate_applicability`), `src/pubrun/report/diagnostics.py` (`print_report`, `build_show_payload`), `src/pubrun/report/reproducibility.py` (`_assess_capture_completeness`, `assess_run`), `src/pubrun/__main__.py` (`_run_inspect`), `src/pubrun/status.py` (`_inspect_run_lock`, `safe_delete_run_dir`, `clean_runs`), and `src/pubrun/reconcile/sidecar.py` (`load_reconciliation`). All cited symbols resolve.

### Step R2

- Checked: E/V 1:1 bijection (`E-01`..`E-04` to `V-01`..`V-04`), `- Scope-Paths:`, `- Item-Dependencies:`, concrete pasted evidence demands, runtime-demonstration reachability, execution contract in `## Approval and execution gate`, and `aw ipd lint --phase review-finalize --agent`. Fixed gate contract (PR-001) and deferred obligation carriers (PR-002).

### Step R3

- Checked: fail-closed remote-lock deletion rules (only valid, non-symlink, schema-valid, terminal `reconciliation.json` with `confidence == "authoritative"`), `manifest.json` immutability, and ANSI/control-character sanitization of external scheduler strings.

### Step R4

- Checked: correctness/data integrity, anti-regression invariants, testing/verification commands, KISS, right-sizing/conceptual density, and `## Spec / documentation sync` (delegated to sibling `96dof-muv52`).

### Step S5

- Checked: open questions (`None`), findings escalation (all findings `FIXED` in place; zero `OPEN` or `DEFERRED` findings), and deferred obligation carriers (`96dof-muv52`, `72bop-ruw96`).

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | IN-SCOPE | Plan Executability (Rubric G / S7 gate) | `.aw/records/plans/pending/20261128-a1128-func-01-53yep-dov19-integrate-reconciliation-sidecars-into-inspect-show-and-clea.ipd.md:152` (`## Approval and execution gate`) | Gate omitted the resolved-questions prerequisite, scope-fence justification rule, never-push rule, and conditional runner/executor `aw ipd finalize` ownership. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with the full execution contract including conditional runner/executor `aw ipd finalize` ownership (recommendation strength: `very strong`). |
| PR-002 | MEDIUM | IN-SCOPE | Structural Lint (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-func-01-53yep-dov19-integrate-reconciliation-sidecars-into-inspect-show-and-clea.ipd.md:106-107` (`## Deferred / out of scope (with reason)`) | Deferred items referenced sibling IPDs `96dof-muv52` and `72bop-ruw96` only in prose without typed `- Carrier: <id6>` lines required by `check.ipd-uncarried-obligation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: 96dof-muv52` and `- Carrier: 72bop-ruw96` under the two deferred bullets; `aw ipd lint --phase review-finalize --agent` exits `0` (`clean`) (recommendation strength: `very strong`). |


## Round 2

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `## Goal` & `### Data flow diagram` | Diagram used fabricated `"authoritative terminal sidecar"` labels and omitted unfinalized-manifest guard and single validator; `IPD` unexpanded | Added plain-language definitions (`Valid sidecar`, `Unfinalized manifest`, `Remote-host lock`), expanded `Implementation Plan Document (IPD)`, and aligned Mermaid diagram with `_load_reconciliation_sidecar()`, unfinalized-manifest guard, and `_remote_lock_reconciled()` (`high` confidence + matching `run_id`) | PR-003, PR-004, PR-005, PR-010 |
| `## Detailed Implementation Checklist (TODO)` & `## Validation and cross-check` | `E-01`..`E-04` / `V-01`..`V-04` with `E-02` bundling 3 large files, fabricated schema tokens (`authoritative`/`inferred`/`heuristic`, `broken_pipe`, `boot_changed`), `load_reconciliation` import leak, missing `run_id` check, missing lock-only `show` handling, unexpanded acronyms (`OOM`, `CLI`, `TUI`, `SHA-256`, `ANSI`), and 2 em-dash advisories (`IPD-C802`) | Added 5 cross-cutting rules (single validator, unfinalized-only precedence, read-only preservation, sanitization, cross-Set overlap), split `E-02` into single-file items (`E-01`..`E-06` and `V-01`..`V-06`), fixed all schema/contract/security details, expanded acronyms, qualified Section 11.1 code citations, and removed em dashes in validation boilerplate | PR-003, PR-004, PR-005, PR-006, PR-007, PR-008, PR-009, PR-010 |
| `## Deferred / out of scope (with reason)` & `## Required tests / validation` | Omitted TUI `ActionsPanel._preview_prune_candidates` deferral and neighboring module test suites | Added `- Carrier: 58pox-xop41` for TUI prune parity and added `tests/test_runtime_safety.py`, `tests/test_reproducibility_assessment.py`, `tests/test_structured_read_builders.py`, and `tests/test_diag_diff_cli.py` to required validation | PR-009 |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. Yes: changes `pubrun inspect`, `pubrun show`, `pubrun show --json` (adds `effective_status` and `reconciliation`), `assess_run`, and `pubrun clean` deletion contracts; overlaps sibling plans `58pox-xop41` and `30duh-qaz42`.
2. No: touches `src/pubrun/report/`, `src/pubrun/__main__.py`, and `src/pubrun/status.py`.
3. Yes: cross-cutting across 5 production modules (6 single-file E-items after splitting `E-02`), part of 3-child Set `a1128-func` with cross-Set overlaps (`58pox-xop41`, `30duh-qaz42`).
4. Yes: `- Scope-Paths:` lists all 6 files (`crash_diag.py`, `diagnostics.py`, `reproducibility.py`, `__main__.py`, `status.py`, `tests/test_reconcile_consumers.py`).
5. Yes: `safe_delete_run_dir` and `clean_runs` recursively delete run directories (`shutil.rmtree`); a defect in remote-lock reconciliation verification risks deleting an active remote HPC run, and importing `pubrun.reconcile` in `status.py` violates the CLI-only isolation contract.

Tier: `complex`.

### Step R1

- Checked: `schemas/reconciliation.schema.json` (`status`, `confidence`, `reason`), `src/pubrun/reconcile/base.py` (`CONFIDENCE_LEVELS`, `TERMINAL_RECONCILIATION_STATUSES`), `src/pubrun/reconcile/__init__.py`, `src/pubrun/reconcile/sidecar.py` (`load_reconciliation`), `src/pubrun/reconcile/slurm.py` (`_build_sacct_observation`, `SlurmReconciliationAdapter.reconcile_batch`), `src/pubrun/reconcile/local.py` (`LocalReconciliationAdapter.reconcile_batch`), `src/pubrun/status.py` (`_load_reconciliation_sidecar`, `RunInfo._apply_reconciliation_sidecar`, `_inspect_run_lock`, `safe_delete_run_dir`, `clean_runs`), `src/pubrun/report/crash_diag.py` (`RULE_IDS`, `_evaluate_applicability`, `diagnose_run`), `src/pubrun/report/diagnostics.py` (`print_report`, `build_show_payload`), `src/pubrun/report/reproducibility.py` (`_assess_capture_completeness`, `_NON_COMPLETED_OUTCOMES`), `src/pubrun/__main__.py` (`_serialize_run_info`, `_run_report`, `_run_inspect`, `_run_clean`), `docs/functional_spec.md`, `docs/cli.md`, `docs/hpc.md`, `tests/test_reconcile_cli.py`, `tests/test_crash_diag.py`, `tests/test_status.py`, `tests/test_structured_read_builders.py`. Found fabricated schema tokens (`PR-003`), `pubrun.reconcile` import-isolation conflict (`PR-004`), closed `RULE_IDS` / unfinalized precedence / confidence-preservation gaps (`PR-006`), and lock-only `show`/`inspect` and `build_show_payload` contract gaps (`PR-007`).

### Step R2

- Checked: E/V 1:1 bijection (`E-01`..`E-06` to `V-01`..`V-06`), `- Highest E allocated: 06`, `- Scope-Paths:`, `- Item-Dependencies:`, concrete pasted evidence demands, runtime-demonstration reachability (every `V-*` names concrete `path::Symbol` code paths), execution contract in `## Approval and execution gate`, deferred obligation carriers (`96dof-muv52`, `72bop-ruw96`, `58pox-xop41`), and deterministic `aw ipd lint --phase review-finalize --agent` plus `aw check plans --agent`.

### Step R3

- Checked: remote-lock deletion safety in `src/pubrun/status.py::safe_delete_run_dir` and `clean_runs`, non-bypassable symlink/confinement/unreadable-lock/active-local-PID guards, untrusted sidecar `run_id` forgery/copy vector (closed via `58pox-xop41` OQ-01 Option 1 in `PR-005`), ANSI/control-character sanitization of untrusted scheduler strings, strict RFC 8259 JSON sanitization (`allow_nan=False`), and `manifest.json` immutability.

### Step R4

- Checked: correctness/data integrity, `pubrun.reconcile` CLI-only import isolation invariant (`PR-004`), unfinalized-manifest-only precedence (`PR-006`, `PR-007`), reconciled-`completed` handling (`PR-006`, `PR-007`), per-E-item conceptual density (`E-02` split into 3 single-file items in `PR-008`), neighboring regression test suites (`PR-009`), and `## Spec / documentation sync` (`96dof-muv52` / `58pox-xop41`).

### Step R5

- Checked: all eight reviewer personas (QA/QC, Testing & Regression, UI/UX, Architect, Software Engineer, Power User, Novice, Stakeholder) per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`. Surfaced schema accuracy, import isolation, remote-lock `run_id` safety, lock-only `show`/`inspect` UX consistency, single-validator architecture, single-file executor ergonomics, scriptable `show --json` parity with `status --json`, and human-approved cleanup policy alignment.

### Step R6

- Checked: decomposition boundaries. `53yep-dov19` is already Order 01 child of Set `a1128-func` (6 `Scope-Paths`, 6 single-file E-items after splitting `E-02`), while TUI display (`72bop-ruw96` / `58pox-xop41`) and documentation (`96dof-muv52`) are already factored into sibling plans. Splitting `E-02` internally into single-file items satisfies right-sizing without requiring a further plan split.

### Step R7

- Checked: alignment within Set `a1128-func` (`48fup-sot58`, `72bop-ruw96`, `96dof-muv52`) and across overlapping pending plans in other Sets (`58pox-xop41` in `a1128-usecase`, `30duh-qaz42` E-03 in `a1128-bugs`). Aligned `53yep-dov19` verbatim with human-resolved `58pox-xop41` OQ-01 Option 1, preserved `E-01`/`E-02`/`E-03` module alignment (`E-02` owns `reproducibility.py` as cited by `58pox-xop41` Deferred, `E-03` owns `status.py`), aligned `build_show_payload` (`effective_status` + 7-key `reconciliation`) and `crash_diag.py` (`RULE_IDS` mapping + single validator) with `58pox-xop41`, added cross-Set sibling overlap rule 5, and added `- Carrier: 58pox-xop41` for TUI prune parity (`PR-009`).

### Step S5

- Checked: open questions (`None`; remote-lock cleanup policy was already decided by the human maintainer on 2026-11-29 in `58pox-xop41` OQ-01 Option 1), findings escalation (all 8 Round 2 findings `PR-003`..`PR-010` are `FIXED` in place; zero `OPEN` or `DEFERRED` findings), and deferred obligation carriers (`96dof-muv52`, `72bop-ruw96`, `58pox-xop41`).

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Which `reconciliation.json` sidecar criteria permit `pubrun clean` and `safe_delete_run_dir` to delete a remote-locked run without `--force-remote-locks`? | Option 1: valid non-symlink sidecar with `confidence == "high"` and non-empty string `run_id` matching `.pubrun.lock` (or `manifest.json` `run.run_id`). | Any `high`-confidence sidecar without `run_id` match; any valid sidecar regardless of confidence; never allow without `--force-remote-locks`. | Human maintainer ruling recorded in `.aw/records/plans/pending/20261128-a1128-usecase-01-58pox-xop41-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md` (`OQ-01`, resolved 2026-11-29 by the user via `/askme`) and `schemas/reconciliation.schema.json` (`confidence` enum `["high", "medium", "low"]`). | yes |
| D-2 | Which sidecar reader should downstream consumers use? | Reuse `src/pubrun/status.py::_load_reconciliation_sidecar` (lazily imported in report modules). | Import `pubrun.reconcile.sidecar.load_reconciliation` directly; write a third validator. | `tests/test_reconcile_cli.py::test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar` (line 594) and `docs/functional_spec.md` (line 589) forbid importing `pubrun.reconcile` during plain `pubrun status`; `_load_reconciliation_sidecar` also validates `adapter` and `reason`. | yes |
| D-3 | Should `crash_diag.py` add new `RULE_IDS` for reconciliation reasons and what shape should `build_show_payload["reconciliation"]` use? | Map reconciliation reasons onto existing closed `RULE_IDS` (no new rule IDs) and emit `effective_status` + the bounded 7-key `reconciliation` summary matching `pubrun status --json`. | Add new `RULE_IDS` (`scheduler_termination`, `host_reboot`); embed raw full `reconciliation.json` including adapter-specific `evidence`. | `src/pubrun/report/crash_diag.py::RULE_IDS` + `docs/cli.md` (lines 247-252) + `tests/test_crash_diag.py:104`; `src/pubrun/__main__.py::_serialize_run_info` (lines 106-116); cross-Set parity with `58pox-xop41`. | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-003 | BLOCKER | IN-SCOPE | Schema & Contract Accuracy (R1 / R4) | `schemas/reconciliation.schema.json` (`properties.confidence`, `properties.status`, `properties.reason`); `src/pubrun/reconcile/base.py::CONFIDENCE_LEVELS` (line 23), `TERMINAL_RECONCILIATION_STATUSES` (lines 17-22); plan `53yep-dov19` lines 51-52, 63, 72, 74, 81, 104, 144 | Plan specified fabricated schema enum tokens: `confidence == "authoritative"` / `"inferred"` / `"heuristic"` (actual enum: `["high", "medium", "low"]`), reconciliation status `"broken_pipe"` (actual enum: `["completed", "failed", "interrupted", "crashed"]`), and reason `"boot_changed"` (actual canonical token: `"host_rebooted"`). Implementing `confidence == "authoritative"` would never match any real sidecar. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced fabricated tokens across diagram, `E-*`, `Proposed changes`, and `V-*` with schema-valid values (`"high"` vs `"medium"`/`"low"`, canonical statuses, `"host_rebooted"`) (recommendation strength: `very strong`). |
| PR-004 | BLOCKER | IN-SCOPE | Architecture & Anti-Regression (R1 / R4) | `tests/test_reconcile_cli.py::test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar` (line 594); `docs/functional_spec.md` "Out-of-Band Reconciliation (`--reconcile`)" (line 589); `src/pubrun/status.py::_load_reconciliation_sidecar` (lines 409-443); `src/pubrun/reconcile/__init__.py` (lines 9-37) | Plan instructed `src/pubrun/status.py` and report modules to call `pubrun.reconcile.sidecar.load_reconciliation(run_dir)`. Importing any `pubrun.reconcile` submodule executes `pubrun/reconcile/__init__.py`, breaking the CLI-only isolation invariant enforced on plain `pubrun status`; additionally `sidecar.load_reconciliation` omits `adapter`/`reason` validation already present in `status._load_reconciliation_sidecar`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Standardized all consumers on `src/pubrun/status.py::_load_reconciliation_sidecar` (lazily imported in report modules) and added an import-isolation assertion to `E-06`/`V-06` (recommendation strength: `very strong`). |
| PR-005 | HIGH | UNDER-SCOPE | Security & Deletion Safety (R3 / R4) | `src/pubrun/status.py::safe_delete_run_dir` (lines 3039-3081), `clean_runs` (lines 3254-3270); `58pox-xop41` OQ-01 (resolved 2026-11-29 by the user via `/askme`, Option 1); plan `53yep-dov19` lines 72-74, 104, 144 | `E-03` allowed deleting a remote-locked run without `--force-remote-locks` without verifying that the sidecar's `run_id` matches `.pubrun.lock` (or `manifest.json`), allowing a stale or copied sidecar from another run to bypass the remote-lock guard and contradicting human decision `58pox-xop41` OQ-01 Option 1. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-03`/`V-03` to implement `_remote_lock_reconciled(run_dir)` requiring valid sidecar + `confidence == "high"` + non-empty `run_id` matching `.pubrun.lock` (or `manifest.json`), with negative tests for missing/mismatched `run_id` and `medium`/`low` confidence (recommendation strength: `very strong`). |
| PR-006 | HIGH | IN-SCOPE | Correctness & Public Contract (R1 / R4) | `src/pubrun/report/crash_diag.py::RULE_IDS` (lines 29-38), `_evaluate_applicability` (lines 582-668), `diagnose_run` (lines 1636-1841); `tests/test_crash_diag.py::_assert_rfc8259_json_safe` (line 104); `src/pubrun/status.py::RunInfo._apply_reconciliation_sidecar` (line 683) | `E-01` left `RULE_IDS` mapping and per-`rule_id` deduplication unspecified, implied `process_missing` must avoid `unknown_crash` (which would fabricate a cause when no other telemetry exists), omitted unfinalized-manifest-only precedence and reconciled `"completed"` non-applicability, and did not preserve sidecar `confidence` (`medium` for `squeue` fallback or shared cgroup). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified unfinalized-only precedence, sidecar status precedence over caller `run_status`, exact mapping onto existing `RULE_IDS` (`oom_killed` -> `host_oom`, `timeout` -> `timeout`, `cancelled`/`preempted` -> `signal_abort`; honest fallback with sidecar evidence for non-specific reasons), sidecar confidence preservation, and per-`rule_id` deduplication in `E-01`/`V-01` (recommendation strength: `very strong`). |
| PR-007 | HIGH | UNDER-SCOPE | Correctness & CLI Consistency (R1 / R4) | `src/pubrun/__main__.py::_run_report` (lines 1589-1683, line 1608, line 1673), `_run_inspect` (lines 2141-2162), `_serialize_run_info` (lines 106-116); `src/pubrun/report/diagnostics.py::build_show_payload` (lines 2267-2280); `src/pubrun/report/reproducibility.py::_assess_capture_completeness` (lines 1391-1415) | Lock-only `_run_inspect` and `_run_report` hardcoded `run_status="crashed"` and `CRASHED` without reconciliation details; `build_show_payload` lacked explicit `"effective_status"` and 7-key `"reconciliation"` contract and RFC 8259 float sanitization; `diagnostics.py` and `reproducibility.py` lacked unfinalized-manifest-only precedence and reconciled-`completed` unfinalized-manifest warning semantics. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified unfinalized-only precedence in `E-02` and `E-04`, aligned `build_show_payload` with `_serialize_run_info` (strict RFC 8259 safe, `manifest` untouched), defined reconciled-`completed` unfinalized warning in `E-02`, and added `_run_report` lock-only reconciliation handling alongside `_run_inspect` in `E-05` (recommendation strength: `very strong`). |
| PR-008 | MEDIUM | IN-SCOPE | Right-Sizing & Conceptual Density (R4) | Plan `53yep-dov19` lines 65-68 (`E-02` bundled `src/pubrun/report/diagnostics.py`, `src/pubrun/report/reproducibility.py`, and `src/pubrun/__main__.py`) | `E-02` combined three large independent modules and four functions into a single execution step and validation item, violating single-concern/single-file right-sizing guidance (`IPD-Z603`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Split `E-02` into three single-file items (`E-02` `reproducibility.py`, `E-04` `diagnostics.py`, `E-05` `__main__.py`), renumbered tests to `E-06`, updated `- Highest E allocated: 06` and `V-01`..`V-06`, preserving `E-01`/`E-02`/`E-03` module alignment with cross-Set references (recommendation strength: `very strong`). |
| PR-009 | MEDIUM | UNDER-SCOPE | Cross-Plan Consistency & Testing (R7 / R4) | `.aw/records/plans/pending/20261128-a1128-usecase-01-58pox-xop41-propagate-reconciliation-sidecars-to-inspect-show-clean-and.ipd.md` (lines 72, 104-111, 177-178); `.aw/records/plans/pending/20261128-a1128-bugs-06-30duh-qaz42-fix-cli-selector-report-diagnostics-hydration-and-methods-bu.ipd.md` (line 51); `tests/test_runtime_safety.py`, `tests/test_reproducibility_assessment.py`, `tests/test_structured_read_builders.py`, `tests/test_diag_diff_cli.py` | Plan omitted cross-Set overlap guidance for `58pox-xop41` and `30duh-qaz42` E-03, omitted Deferred tracking for TUI `ActionsPanel._preview_prune_candidates` parity (owned by `58pox-xop41`, not `72bop-ruw96`), and omitted four existing neighboring regression test suites from `Required tests / validation`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added cross-Set sibling overlap rule 5, added Deferred entry with `- Carrier: 58pox-xop41` for TUI prune parity, and added all four neighboring test suites to `Required tests / validation` and `V-06` (recommendation strength: `strong`). |
| PR-010 | LOW | IN-SCOPE | Technical Writing & Citations (Check P / R1) | Plan `53yep-dov19` lines 33-53, 63, 81, 88-89, 109-111, 133, 140, 144 | Unexpanded acronyms on first use (`IPD`, `OOM`, `CLI`, `TUI`, `SHA-256`, `ANSI`), unqualified helper citations, two em-dash advisories (`IPD-C802`), and stale diagram labels. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded acronyms on first use, qualified citations as `path::Symbol`, synchronized the Mermaid diagram with the normative text, and removed em dashes from line 133 boilerplate (recommendation strength: `strong`). |
