# Review findings: ipd rn56i7

- Subject-Id: rn56i7
- Subject-Type: ipd
- Reviewed-At: 2026-11-28
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-wave2-recon-04-rn56i7-default-adapter-wiring-runinfo-sidecar-integration-and-pubru.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --porcelain` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `error: 0`, `warning: 0`, `info: 2` for `IPD-C802` em dashes on line 169). Found two advisory Unicode em dashes (`IPD-C802` on line 169), a missing prose introduction and missing fail-closed filter-validation step in `### CLI status and reconciliation integration flow` (Requirements 12(d)/(e)), and unexpanded first-use acronyms (`PID`, `cgroup`, `UTC`, `RFC`) under Requirement 1 (`PR-005`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `### CLI status and reconciliation integration flow`, `E-03`, `E-04`, `## Validation and cross-check` | Bare Mermaid flowchart with no intro prose and missing fail-closed filter-validation step; unexpanded `PID`, `cgroup`, `UTC`, `RFC`; two `IPD-C802` Unicode em dashes on line 169 | Added one-sentence diagram intro prose and fail-closed validation node; expanded first-use acronyms (`Process Identifier (PID)`, `control group (cgroup)`, `Coordinated Universal Time (UTC)`, `Request for Comments (RFC)`); replaced the two em dashes on line 169 with commas and parentheses | Satisfy Technical Writing Standard Requirements 1, 12(d), and 12(e) and clear `IPD-C802` (`PR-005`) |
| `E-01` | Re-registered `SlurmReconciliationAdapter` / `LocalReconciliationAdapter` whenever absent on every `get_default_registry()` call (silently undoing `unregister()`) | Guarded default registration with a one-time module-level flag while checking `registry.get(adapter.name) is None` so custom prior registrations and subsequent `unregister()` calls are both respected | Prevent `unregister()` regression in `AdapterRegistry` (`PR-003`) |
| `E-02` | Validated `reconciliation.json` `status` against `_VALID_STATUS_SET` (which includes non-terminal `"running"`, `"broken pipe"`, and `"ghost"`); omitted `_as_int` `bool` guard on `exit_code`, left `elapsed` and `timing_semantics` stale on reconciled runs, omitted `close_out_crashed_run` TOCTOU guard, and left `render_verbose_list`/`render_inspect` sanitization details incomplete | Defined `_RECONCILIATION_TERMINAL_STATUSES` matching `schemas/reconciliation.schema.json`; used `_as_int` on `exit_code`; checked finalized manifest via `self.outcome in (...)`; replaced or cleared stale live-running `elapsed` and recomputed `self.timing_semantics`; added `reconciliation.json` refusal guard to `close_out_crashed_run`; required `_sanitize_terminal_text` on all rendered sidecar strings | Close schema mismatch, stale timing/elapsed display bugs, and TOCTOU manifest mutation risk (`PR-001`) |
| `E-03` | Omitted fail-closed CLI filter/limit validation before `reconcile_runs(...)` in `_run_status`, omitted explicit `reconcile: bool = False` on `_run_status_cross_root`, and did not call out all three early-return listing branches (`job_id`, `eff_group_mode != "never"`, flat) in `_run_status` | Required fail-closed `filter_runs([], ...)` validation before `reconcile_runs(...)` in both `_run_status` and `_run_status_cross_root`, added explicit `reconcile: bool = False` on both functions, covered all three listing branches (including empty-list summary determinism), and specified normalized path matching when refreshing `RunInfo` | Prevent disk/Slurm side effects on invalid flags and missing summary output in `--job` or grouped mode (`PR-002`) |
| `E-04`, `## Required tests / validation`, `V-01`..`V-04`, `## Approval and execution gate` | Forbidden `"Do not expand scope; if additional edits appear necessary, STOP and report."` scope-fence clause; brittle `-k` test filters in `V-01`..`V-03`; single-platform `mypy`; omitted tests for `unregister()`, non-terminal sidecar rejection, reconciled `elapsed`/`timing_semantics`, invalid-filter fail-closed non-mutation, grouped `--reconcile`, ANSI sanitization, and plain `pubrun status` import isolation | Replaced scope fence with canonical `--scope-reason`/`--scope-ack` declaration and clear managed-lane vs direct-execution finalization rule; replaced `-k` filters with full targeted test-file runs; upgraded `mypy` to 3 platforms (`linux`, `win32`, `darwin`); added all missing behavioral tests in `E-04` | Enforce `s7-finalize.md` scope-fence ruling, close test coverage gaps, and match sibling 3-platform `mypy` gates (`PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: wave2-recon`, `- Order: 4`, `- Scope-Paths:` (5 files), `- Item-Dependencies: executed:dw6l1p, executed:tchbgo, executed:9w4aqx`, 4 E-items in 4 task groups, backlog item `iq836y`, and sibling plans `2gibu2` (Order 0), `dw6l1p` (Order 1), `tchbgo` (Order 2), `9w4aqx` (Order 3), and `xjcuxd` (Order 5).

1. Yes: exposes the public CLI flag `pubrun status --reconcile`, additive `status --json` `"reconciliation"` and `"reconciliation_summary"` contracts, default `get_default_registry()` adapter ordering (`slurm` priority `10`, `local` priority `20`), and `RunInfo` / `pubrun status` sidecar rendering documented by Order 05 (`xjcuxd`).
2. No: touches reconciliation registry wiring (`src/pubrun/reconcile/{__init__,base}.py`), status/CLI presentation (`src/pubrun/status.py`, `src/pubrun/__main__.py`), and CLI tests (`tests/test_reconcile_cli.py`).
3. No: 4 cohesive E-items in 4 task groups across 5 Scope-Paths.
4. Yes: `- Scope-Paths:` explicitly lists all 5 modified/created files.
5. Yes: defects in sidecar validation (`_VALID_STATUS_SET` accepting non-terminal `"running"`), auto-closeout protection (`can_safely_auto_close_crashed_run` / `close_out_crashed_run`), `RunInfo` timing semantics, or filter validation ordering in `_run_status` could mutate `manifest.json`, accept invalid sidecars, display wrong durations, or write sidecars before rejecting invalid CLI flags.

AW-TIER: complex

### Step R1

- Checked: `.aw/records/backlog/graduated/20261128-wave2-recon-01-iq836y-status-reconcile-local-slurm.backlog.md`, sibling plans `2gibu2`, `dw6l1p`, `tchbgo`, `9w4aqx`, `xjcuxd`, `src/pubrun/status.py` (`VALID_STATUSES`:42, `_VALID_STATUS_SET`:51, `_as_float`:75, `_as_int`:232, `classify_timing_semantics`:262, `_sanitize_terminal_text`:346, `RunInfo`:395, `_classify`:573, `_load_from_manifest`:621, `_load_from_lock`:769, `filter_runs`:910, `can_safely_auto_close_crashed_run`:1037, `close_out_crashed_run`:1079, `render_verbose_list`:2554, `render_inspect`:2619), and `src/pubrun/__main__.py` (`_serialize_run_info`:62, `_run_status_cross_root`:2664, `_run_status`:2861, `status_parser`:4222, `args.command == "status"`:4542).
- Verified all cited symbols in `src/pubrun/status.py` and `src/pubrun/__main__.py` exist, and verified `src/pubrun/status.py:51` (`_VALID_STATUS_SET`) includes non-terminal `"running"`, `"broken pipe"`, and `"ghost"` (`PR-001`), `src/pubrun/status.py:2641-2650` (`render_inspect`) prints `"unknown"` whenever `timing_semantics["is_incomplete"]` is `True` (`PR-001`), and `src/pubrun/__main__.py:3031-3095` has three early-return listing branches in `_run_status` (`PR-002`).

### Step R2

- Checked: E/V bijection (`E-01`..`E-04` <-> `V-01`..`V-04`), `- Scope-Paths:` fence (5 files), `- Item-Dependencies: executed:dw6l1p, executed:tchbgo, executed:9w4aqx`, `- From-Backlog: iq836y`, carrier obligations on `## Deferred / out of scope` (`Carrier: xjcuxd`, `Carrier: lvduv6`, `Carrier-Declined`), execution contract in `## Approval and execution gate`, and runtime-demonstration reachability of `V-01`..`V-04`.
- Found and fixed: forbidden `"STOP and report"` scope-fence wording on line 198, brittle `-k` test filters in `V-01`..`V-03`, and single-platform `mypy` (`PR-004`).

### Step R3

- Checked: symlink rejection on `run_dir` and `reconciliation.json` in `_load_reconciliation_sidecar`, `can_safely_auto_close_crashed_run`, and `close_out_crashed_run` (TOCTOU defense-in-depth); strict terminal status allowlist (`_RECONCILIATION_TERMINAL_STATUSES`); `bool`-safe `_as_int` / `_as_float` parsing; terminal ANSI escape and control-character stripping via `_sanitize_terminal_text` on all rendered sidecar strings; fail-closed CLI filter validation before any sidecar write or external Slurm query; suppression of implicit `fallback_on_empty` under `--reconcile`; and zero `manifest.json` mutation.
- Found and fixed: tightened status allowlist, `_as_int` parsing, `close_out_crashed_run` refusal guard, and fail-closed filter validation ordering (`PR-001`, `PR-002`).

### Step R4

- Checked: zero `pubrun.reconcile` imports in `src/pubrun/status.py`, `import pubrun`, or plain `pubrun status` (lazy import strictly inside `if reconcile:` in `__main__.py`); one-time default adapter registration preserving `unregister()` and custom `register_adapter()` overrides; accurate `elapsed` and `timing_semantics` recalculation when transitioning remote/local runs from `STATUS_RUNNING` to terminal status; additive `--json` compatibility with Set `wave2-json`; accessibility (zero ANSI `DIM`, honors `NO_COLOR`, warnings routed strictly to `stderr`); three-platform Python 3.8+ `mypy`; right-sizing (4 cohesive E-items in 4 task groups across 5 Scope-Paths); and `## Spec / documentation sync` truthfulness (docs synchronized in `xjcuxd` Order 05).
- Found and fixed: `status.py` validation/timing/guard issues (`PR-001`), `__main__.py` filter ordering and multi-branch summary output (`PR-002`), `get_default_registry` re-registration bug (`PR-003`), and test/mypy/contract alignment (`PR-004`).

### Step R5

- Checked: all eight reviewer personas against `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`:
  1. QA/QC: caught `_VALID_STATUS_SET` accepting `"running"` in `reconciliation.json`, stale `timing_semantics["is_incomplete"]` causing `render_inspect` to print `"unknown"` elapsed, stale live-running elapsed on remote Slurm locks <48h old, and invalid flags writing sidecars before exiting (`PR-001`, `PR-002`).
  2. Testing/regression: caught brittle `-k` filters in `V-01`..`V-03`, single-platform `mypy`, and missing tests for `unregister()`, non-terminal sidecar rejection, grouped `--reconcile`, and invalid-filter fail-closed non-mutation (`PR-004`).
  3. UI/UX: ensured `render_inspect` displays reconciled elapsed durations accurately (never `"Elapsed (running, wall-clock estimate)"` on a crashed run), sanitized all rendered sidecar fields with zero ANSI `DIM`, and guaranteed deterministic summary output across all listing branches including empty directories (`PR-001`, `PR-002`).
  4. Architect: fixed one-time default adapter registration in `get_default_registry()`, added `close_out_crashed_run` TOCTOU defense-in-depth, and preserved strict host-path import isolation (`PR-001`, `PR-003`).
  5. Software engineer: named explicit `reconcile: bool = False` signatures on `_run_status` and `_run_status_cross_root`, all three early-return listing branches in `_run_status`, and normalized-path matching for `RunInfo` refresh (`PR-002`).
  6. Power user: verified `--all-roots --reconcile` runs one global batched `reconcile_runs` pass across roots, `--reconcile --job <ID> -s crashed` reconciles before status filtering, and bare `--reconcile` suppresses implicit cross-root fallback (`PR-002`).
  7. Novice: added diagram intro prose and fail-closed validation step, expanded first-use acronyms, and cleared `IPD-C802` em dashes (`PR-005`).
  8. Stakeholder: delivers CLI-only `pubrun status --reconcile` with immutable `reconciliation.json` sidecars and zero `manifest.json` mutation required by backlog item `iq836y`.

### Step R6

- Checked: decomposition and right-sizing of `rn56i7` as Order 04 of Set `wave2-recon`. With 4 cohesive E-items in 4 task groups across 5 `Scope-Paths`, `rn56i7` fits cleanly inside the right-sizing guideline (~5 E-items, <= 8 Scope-Paths). No split is recommended.

### Step R7

- Checked: cross-plan consistency across Set `wave2-recon` (`2gibu2` Order 00, `dw6l1p` Order 01, `tchbgo` Order 02, `9w4aqx` Order 03, `rn56i7` Order 04, `xjcuxd` Order 05).
- Verified: `rn56i7` aligns `_RECONCILIATION_TERMINAL_STATUSES` and record fields with `dw6l1p`'s `schemas/reconciliation.schema.json` and `sidecar.py`, wires `9w4aqx`'s `SlurmReconciliationAdapter` (priority `10`) ahead of `tchbgo`'s `LocalReconciliationAdapter` (priority `20`) in `get_default_registry()`, preserves additive JSON compatibility with Set `wave2-json` (`lvduv6`), supplies the exact CLI behavior documented by `xjcuxd` (Order 05), and keeps `- Item-Dependencies: executed:dw6l1p, executed:tchbgo, executed:9w4aqx` accurate with zero conflicting Scope-Paths across parallel children.

### Step S5

- Checked: `## Open questions` contains `None.`. All five findings (`PR-001` through `PR-005`) had `Low` overall Remediation Risk, were settled directly from repository evidence, sibling plans in Set `wave2-recon`, and backlog item `iq836y`, and were fixed in place. Zero open, deferred, or unfixed findings remain and zero irreversible decisions require human escalation. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r4-engineering.md` A & D / `r7-cross-plan.md` (`status.py` terminal status allowlist, `exit_code` bool guard, stale `elapsed`/`timing_semantics`, `close_out_crashed_run` guard) | `.aw/records/plans/pending/20261128-wave2-recon-04-rn56i7-default-adapter-wiring-runinfo-sidecar-integration-and-pubru.ipd.md:64,67-71` vs `src/pubrun/status.py::_VALID_STATUS_SET:42-51`, `RunInfo._load_from_lock:815-840`, `close_out_crashed_run:1079-1110`, `render_inspect:2641-2650`, `dw6l1p` lines 86, 107, 124 | `_load_reconciliation_sidecar` validated `status` against `_VALID_STATUS_SET` (which accepts non-terminal `"running"`, `"broken pipe"`, and `"ghost"`); `_apply_reconciliation_sidecar` omitted `_as_int` on `exit_code`, left stale live-running `elapsed` and `timing_semantics` (`is_incomplete=True` or running label) on reconciled runs; and `close_out_crashed_run` lacked a TOCTOU `reconciliation.json` refusal guard. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `_RECONCILIATION_TERMINAL_STATUSES` matching `schemas/reconciliation.schema.json`, required `_as_int` on `exit_code`, checked finalized manifest via `self.outcome`, replaced or cleared live-running `elapsed` and recomputed `self.timing_semantics`, added `reconciliation.json` refusal guard to `close_out_crashed_run`, and required `_sanitize_terminal_text` on rendered sidecar fields in `E-02` (recommendation strength: `very strong`). |
| PR-002 | HIGH | IN-SCOPE | `r4-engineering.md` A & C (`__main__.py` fail-closed filter validation before `reconcile_runs`, all three `_run_status` listing branches, `_run_status_cross_root` signature) | `.aw/records/plans/pending/20261128-wave2-recon-04-rn56i7-default-adapter-wiring-runinfo-sidecar-integration-and-pubru.ipd.md:85-93` vs `src/pubrun/__main__.py::_run_status_cross_root:2664-2859`, `_run_status:2861-3095` | `_run_status` did not validate `-s`/`-S`/`--limit`/`--older-than` before calling `reconcile_runs` (allowing invalid flags to write sidecars and query Slurm before exiting `1`), omitted adding `reconcile: bool = False` to `_run_status_cross_root`, and did not specify attaching `"reconciliation_summary"` / summary line across all three early-return listing branches (`job_id`, grouped, flat) and empty lists. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Required fail-closed `filter_runs([], ...)` validation before `reconcile_runs(...)` in both `_run_status` and `_run_status_cross_root`, added explicit `reconcile: bool = False` on both functions, covered all three listing branches plus empty-list summary output, and specified normalized-path matching for `RunInfo` refresh in `E-03` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | IN-SCOPE | `r4-engineering.md` A & C / `r7-cross-plan.md` (`get_default_registry` re-registration on `unregister()`) | `.aw/records/plans/pending/20261128-wave2-recon-04-rn56i7-default-adapter-wiring-runinfo-sidecar-integration-and-pubru.ipd.md:53` vs `dw6l1p` lines 113-114 | Checking "if not already registered" on every `get_default_registry()` call silently re-registers `"slurm"` or `"local"` after a caller explicitly calls `registry.unregister(...)`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Guarded default adapter registration in `get_default_registry()` behind a one-time module-level flag while checking `registry.get(adapter.name) is None` so prior custom registrations and later `unregister()` calls are both respected (`E-01`) (recommendation strength: `very strong`). |
| PR-004 | MEDIUM | IN-SCOPE | `r2-executability.md` G / `r4-engineering.md` E / `s7-finalize.md` (forbidden `STOP and report` scope fence, `-k` filters, single-platform `mypy`, test coverage) | `.aw/records/plans/pending/20261128-wave2-recon-04-rn56i7-default-adapter-wiring-runinfo-sidecar-integration-and-pubru.ipd.md:100-115,156-157,171-189,196-201` vs `r2-executability.md:57-65`, `s7-finalize.md:31-46`, `tchbgo` lines 177, 211-216, `9w4aqx` lines 175, 209-214 | Execution contract line 198 contained the forbidden `"Do not expand scope; if additional edits appear necessary, STOP and report."` wording; `V-01`..`V-03` used brittle `-k` test filters; `mypy` ran on only one platform; and `E-04` omitted tests for `unregister()`, non-terminal sidecars, reconciled `elapsed`/`timing_semantics`, invalid-filter fail-closed non-mutation, grouped `--reconcile`, ANSI sanitization, and plain `pubrun status` import isolation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced scope fence with canonical `--scope-reason`/`--scope-ack` declaration and clear managed-lane vs direct-execution finalization rule, replaced `-k` filters in `V-01`..`V-03` with full targeted test-file runs, upgraded `mypy` to 3 platforms (`linux`, `win32`, `darwin`), and added all missing behavioral tests in `E-04` (recommendation strength: `very strong`). |
| PR-005 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 12(d), 12(e) and `IPD-C802` | `.aw/records/plans/pending/20261128-wave2-recon-04-rn56i7-default-adapter-wiring-runinfo-sidecar-integration-and-pubru.ipd.md:31-44,79,109,169` | `### CLI status and reconciliation integration flow` lacked intro prose and omitted the fail-closed filter-validation step; `PID`, `cgroup`, `UTC`, and `RFC` were unexpanded on first use; and line 169 contained two `IPD-C802` Unicode em dashes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added diagram intro prose and fail-closed filter-validation node, expanded first-use acronyms, and replaced the two em dashes on line 169 with commas and parentheses (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `rn56i7` | `complex` | `standard`, `simple` | Exposes public `pubrun status --reconcile` CLI contract, additive JSON schema keys, default adapter registry ordering, and `manifest.json` immutability guards relied on by users and Order 05 (`xjcuxd`). | yes |
| D-2 | How should `RunInfo._apply_reconciliation_sidecar()` handle `elapsed` and `timing_semantics` when a sidecar resolves a run initially classified as `STATUS_RUNNING`? | Overwrite `self.elapsed` with valid `rec["elapsed_seconds"]` (or clear to `None` if absent) and recompute `self.timing_semantics = classify_timing_semantics(...)` | Only populate `self.elapsed` when `None` and leave `self.timing_semantics` untouched | Remote locks <48h old start as `STATUS_RUNNING` with live wall-clock `elapsed` and `"Elapsed (running, wall-clock estimate)"` (`src/pubrun/status.py:820-840`), and `render_inspect` prints `"unknown"` whenever `timing_semantics["is_incomplete"]` is `True` (`src/pubrun/status.py:2646-2650`). | yes |
| D-3 | Should `pubrun status --reconcile` validate CLI filter and limit arguments before invoking `reconcile_runs`? | Yes: run `filter_runs([], ...)` fail-closed before calling `reconcile_runs` in both `_run_status` and `_run_status_cross_root` | Validate only after `reconcile_runs` finishes | Matches `_run_status_cross_root`'s existing fail-closed guard (`src/pubrun/__main__.py:2693-2708`) and guarantees an invalid CLI flag never writes `reconciliation.json` sidecars or queries Slurm. | yes |

### Step S6

- Checked: neither the `E-*`/`V-*` item sets nor `- Scope-Paths:` nor `- Item-Dependencies:` changed during Round 1. Swept the complete revised plan end-to-end across front matter, workflow history, Mermaid diagram, `E-01`..`E-04`, `## Project conventions discovered (Step 0)`, `## Findings`, `## Proposed changes`, `## Required tests / validation`, `V-01`..`V-04`, and `## Approval and execution gate`. Verified `aw ipd lint --phase review-finalize --agent`, `aw check plans`, and `aw check reviews` pass cleanly with zero errors or warnings. No further pass is needed.

AW-REVIEW: DONE
