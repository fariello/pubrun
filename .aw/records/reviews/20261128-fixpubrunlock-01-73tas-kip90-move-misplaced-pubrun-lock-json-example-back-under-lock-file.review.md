---
subject: 73tas-kip90
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/73tas-kip90.jsonl; use aw show 73tas-kip90; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 73tas-kip90

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-fixpubrunlock-01-73tas-kip90-move-misplaced-pubrun-lock-json-example-back-under-lock-file.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `findings: 0`). Confirmed Requirement 1 (acronyms `JSON` and `IPD` expanded), Requirements 2 through 11 (clear, direct, verifiable instructions with zero em/en dashes), and Requirement 12(c) (no diagram added for a single-file, one-step edit). No proofreading revisions needed.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: 40ped-zim47`, `- Order: 1`, `- Scope-Paths: docs/manifest.md`, `- Item-Dependencies: none`, 1 E-item in 1 task group, and graduated backlog item `40ped-zim47`.

1. No: relocates an existing misplaced JSON example block and adds a dedicated JSON example block inside `docs/manifest.md`; no spec, CLI option, schema, configuration key, or runtime contract changes.
2. No: touches only `docs/manifest.md` (documentation only).
3. No: 1 E-item in 1 task group touching 1 file (`docs/manifest.md`).
4. Yes: `- Scope-Paths:` explicitly lists the single modified file (`docs/manifest.md`).
5. No: localized, easily reversible documentation fix with no code, schema, or heading changes.

AW-TIER: simple

### Step Q

- Checked: `.aw/records/backlog/graduated/20261128-fixpubrunlock-01-40ped-zim47-move-misplaced-pubrun-lock-json-example-from-sched.backlog.md`, `docs/manifest.md` (`## signals`:343-368, `## Lock File (.pubrun.lock)`:682-706, `## scheduler (optional)`:709-740, `## Reconciliation Sidecar (reconciliation.json)`:743), `schemas/manifest.schema.json` (`$defs.scheduler_section`:2977-3036), `src/pubrun/capture/scheduler.py::get_scheduler_info`:38-69, `src/pubrun/tracker.py::Run._write_lock_file`:1034-1046, `tests/test_manifest_schema.py::test_scheduler_and_group_id_conform_to_schema`:1219, `tests/test_slurm_grouping.py`, commit `9eaeb824`, all seven documentation files named in `## Spec / documentation sync`, and a targeted `python3` check validating the proposed 8-key `scheduler` JSON example with `jsonschema.validate` against `$defs.scheduler_section`.
- Verified:
  - Commit `9eaeb824` inserted `## scheduler (optional)` between `## Lock File (.pubrun.lock)` and its 11-key `**Example:**` JSON block (`docs/manifest.md:724-739`); moving that block verbatim after the `cgroup_oom_group_kill_start` row (line 705) restores it without changing any heading, anchor, or table row (zero `#lock-file-pubrunlock` or `#scheduler-optional` links exist in `docs/` or `tests/`).
  - The proposed 8-key Slurm array task `scheduler` example matches `src/pubrun/capture/scheduler.py::get_scheduler_info` exactly and passes `jsonschema.validate` against `$defs.scheduler_section` (`additionalProperties: false`, Draft 2020-12).
  - `E-01` <-> `V-01` bijection, Command 1 regex/schema check, Command 2 diff check, Command 3 pytest suite, and all five execution-contract clauses in `## Approval and execution gate` are complete and accurate. No breakage or regression risk identified.

### Step S5

- Checked: `## Open questions` contains `None.`. Zero findings were raised, zero open or deferred items exist, and zero human decisions are needed. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `73tas-kip90` | `simple` | `standard`, `complex` | Single-file documentation example fix (`docs/manifest.md`, 1 E-item, 1 task group) with no public contract change, no security/sandbox code, and no data-loss or regression risk (tier Q1/Q2/Q3/Q5 = no, Q4 = yes). | yes |

### Step S6

- Checked: no plan content edits were made beyond Step S7 review metadata (`- Status: reviewed`, `- Readiness: go-pending-approval`, `- Review-Depth: simple`, and `## Workflow history`). Verified `aw ipd lint --phase review-finalize --agent`, `aw check plans`, and `aw check reviews` pass cleanly with zero errors or warnings. No further pass is needed.

AW-REVIEW: DONE
