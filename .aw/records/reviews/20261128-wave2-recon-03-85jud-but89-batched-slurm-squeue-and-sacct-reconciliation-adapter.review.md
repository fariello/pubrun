---
subject: 85jud-but89
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/85jud-but89.jsonl; use aw show 85jud-but89; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 85jud-but89

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-wave2-recon-03-85jud-but89-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `error: 0`, `warning: 0`, `info: 2` for `IPD-C802` em dashes on line 179) and `aw ipd lint --phase author --detail --citation-anchors` exited `0`. Found two advisory Unicode em dashes (`IPD-C802` on line 179), a missing prose introduction and missing unknown-state / `--array` alignment in `### Batched Slurm reconciliation flow` (Requirements 12(d)/(e)), and unexpanded first-use acronyms `ANSI` (line 106) and `RSS` (line 141) under Requirement 1 (`PR-004`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `### Batched Slurm reconciliation flow` | Bare Mermaid `flowchart` with no prose introduction and omitting eligible filtering, `squeue --array`, and unknown-state unresolved handling | Added one-sentence diagram introduction and aligned flowchart nodes with `E-01`/`E-02` | Satisfy Technical Writing Standard Requirements 12(d) and 12(e) (`PR-004`) |
| `E-01` | Omitted Python 3.8-safe `"Z"`/fractional-second timestamp handling, strict non-negative `_parse_slurm_exit_code`, decimal/`B`-suffix/non-negative `_parse_slurm_memory_bytes`, username-generalized `" by <token>"` + ANSI/control sanitization, and had tension with `E-02` on `step_oom` overriding non-`FAILED` terminal states | Specified Python 3.8-safe `"Z"`/6-digit fractional UTC parsing, non-negative `_parse_slurm_exit_code` (`signal=None` on `:0`), decimal/`B`-suffix/non-negative `_parse_slurm_memory_bytes`, `_sanitize_slurm_text` (ANSI/control + `" by <token>"`), and unambiguous `_map_slurm_state` `step_oom` rules | Close Python 3.8, schema, state-mapping, and privacy defects (`PR-001`, `PR-002`, `PR-004`) |
| `E-02` | Probed `PATH` before filtering eligible candidates; omitted shared-`job_id` multi-run fanout, `bool` guard on `timeout_seconds`, `""`-disables-binary semantics, `squeue --array`, single-group dual-key `JobID`/`JobIDRaw` indexing, OOM-step/`DerivedExitCode` exit-code fallback, and finite `>= 0.0` `ElapsedRaw` validation | Filtered eligible candidates first (returning early when empty), required per-candidate multi-run lookup, added `bool` guard on `timeout_seconds` and `""` binary semantics, added `--array` to `squeue`, specified dual-key single-group `sacct` aggregation with OOM-step/`DerivedExitCode` fallback, and validated `ElapsedRaw >= 0.0` | Close batching, multi-run, Slurm array, exit-code, and schema-safety defects (`PR-001`, `PR-002`) |
| `E-03`, `## Findings`, `## Required tests / validation`, `## Validation and cross-check`, `V-01`..`V-03`, `## Approval and execution gate` | Omitted tests for `timeout_seconds`, `"Z"`/fractional/offset timestamps, shared-`job_id` fanout, `squeue` terminal fallback, non-overriding `step_oom`, decimal/`B`/invalid `MaxRSS`, and non-Slurm skipping; unexpanded `RSS`; single-platform `mypy` only; two `IPD-C802` em dashes on line 179; brittle `-k` filters in `V-01`/`V-02`; `"STOP and report"` scope-fence wording and non-lane-aware finalize rule | Added all missing behavioral unit tests, expanded `Resident Set Size (RSS)`, expanded `mypy` to three platforms (`linux`, `win32`, `darwin`), replaced em dashes, replaced `-k` filters with full `tests/test_reconcile_slurm.py` runs, and updated Execution contract items 2 and 5 to canonical `--scope-reason`/`--scope-ack` and conditional finalize wording | Close test coverage, cross-platform typing, `IPD-C802`, and Execution contract defects (`PR-003`, `PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: wave2-recon`, `- Order: 3`, `- Scope-Paths:` (2 files), `- Item-Dependencies: executed:20yus-bat96`, 3 E-items in 3 task groups, backlog item `77pis-van74`, and sibling plans `10jab-qed60` (Order 0), `20yus-bat96` (Order 1), `24net-ref87` (Order 2), `99xos-yoc11` (Order 4), and `76fed-nuk43` (Order 5).

1. Yes: introduces the public `SlurmReconciliationAdapter` (`name = "slurm"`, `priority = 10`) and its batched `squeue`/`sacct` observation and `evidence` contract consumed by `99xos-yoc11` (Order 04) and documented by `76fed-nuk43` (Order 05).
2. No: creates one new adapter module (`src/pubrun/reconcile/slurm.py`) and one new unit test file (`tests/test_reconcile_slurm.py`).
3. No: 3 cohesive E-items in 3 task groups across 2 Scope-Paths.
4. Yes: `- Scope-Paths:` explicitly lists both files.
5. Yes: defects in Slurm job ID validation, `<= 200` batching, Python 3.8 timestamp parsing, multi-row OOM/exit-code aggregation, shared-job fanout, or UID/username stripping would risk option injection, scheduler overload, Python 3.8 runtime failures, misclassified runs, or PII leakage in `reconciliation.json`.

AW-TIER: complex

### Step R1

- Checked: `.aw/records/backlog/graduated/20261128-wave2-recon-01-77pis-van74-status-reconcile-local-slurm.backlog.md`, sibling plans `10jab-qed60`, `20yus-bat96`, `24net-ref87`, `99xos-yoc11`, `76fed-nuk43`, `src/pubrun/capture/scheduler.py` (lines 1-69), `src/pubrun/status.py::_extract_legacy_slurm_env` (lines 368-393), and `src/pubrun/capture/subprocesses.py::disable_spy` (lines 42-54).
- Verified: all cited files and symbols exist with exact contracts (`src/pubrun/capture/scheduler.py::get_scheduler_info:38` emits `kind == "slurm"` with stripped string `job_id`, `array_job_id`, `array_task_id`, `job_name`, `partition`, and int `array_task_count`; `src/pubrun/status.py::_extract_legacy_slurm_env:368` extracts legacy `SLURM_*` env keys; `src/pubrun/capture/subprocesses.py::disable_spy:43` is a `@contextmanager` bypassing `SubprocessSpy`). Verified `20yus-bat96` requires `signal >= 1` (`minimum: 1`), `elapsed_seconds >= 0` (`minimum: 0`), finite POSIX epoch float timestamps, and `final: true` in `schemas/reconciliation.schema.json`.

### Step R2

- Checked: E/V bijection (`E-01`..`E-03` <-> `V-01`..`V-03`), `- Scope-Paths:` fence (2 files), `- Item-Dependencies: executed:20yus-bat96`, `- From-Backlog: 77pis-van74`, carrier obligations on `## Deferred / out of scope` (`Carrier: 24net-ref87`, `Carrier: 99xos-yoc11`, `Carrier-Declined`), Execution contract in `## Approval and execution gate`, and runtime-demonstration reachability of `V-01`..`V-03`.
- Found and fixed: Execution contract item 2 used `"STOP and report"` scope-fence wording instead of `--scope-reason`/`--scope-ack`, item 5 put `aw ipd finalize` ahead of managed-lane ownership, and `V-01`/`V-02` used brittle `-k` test filters (`PR-003`).

### Step R3

- Checked: command/option injection prevention (`^[0-9]+(?:_[0-9]+)?$`, `shell=False`, no shell string interpolation); `SubprocessSpy` isolation (`disable_spy()` when loaded without importing it); `TZ=UTC` and `LC_ALL=C` deterministic subprocess environment; UID/username and ANSI/control stripping across `raw_state`, `normalized_state`, `reason`, and `detail`; `<= 200` job IDs per call cap protecting `slurmctld`/`slurmdbd`; and strict read-only behavior (never mutates `manifest.json` or `.pubrun.lock`).
- Found and fixed: generalized `" by <token>"` + ANSI/control sanitization (`_sanitize_slurm_text`) so usernames (not just numeric UIDs) and Slurm `Reason` strings cannot leak PII or terminal escapes, added `bool` rejection on `timeout_seconds` and `batch_size`, and filtered non-Slurm candidates before probing `PATH` (`PR-002`).

### Step R4

- Checked: Python 3.8+ compatibility (`datetime.fromisoformat` `"Z"` and fractional-second normalization, three-platform `mypy` on `linux`/`win32`/`darwin`); Slurm `ExitCode`/`DerivedExitCode` and step-OOM elevation semantics (`FAILED` and non-zero `COMPLETED` elevated without overriding active, `TIMEOUT`, `CANCELLED`, `PREEMPTED`, `NODE_FAIL`, or clean `COMPLETED 0:0`); `MaxRSS` decimal/`B`-suffix/non-negative parsing; `ElapsedRaw` finite `>= 0.0` schema compliance; `squeue --array` for pending array tasks; dual-key `JobID`/`JobIDRaw` single-group `sacct` aggregation; shared-`job_id` multi-run fanout; right-sizing (3 E-items in 3 task groups across 2 Scope-Paths); and `## Spec / documentation sync` truthfulness (docs synchronized in `76fed-nuk43` Order 05).
- Found and fixed: `PR-001`, `PR-002`, and `PR-003`.

### Step R5

- Checked: all eight reviewer personas against `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`:
  1. QA/QC: caught Python 3.8-3.10 `datetime.fromisoformat("...Z")` crash, contradictory `ExitCode=0:0` on step-elevated OOM kills, `step_oom` potentially overriding clean `COMPLETED` or `TIMEOUT`/`CANCELLED` jobs, negative/non-finite `ElapsedRaw`, and `bool` `timeout_seconds` (`PR-001`, `PR-002`).
  2. Testing/regression: replaced brittle `-k` filters in `V-01`/`V-02`, expanded `mypy` to three platforms (`linux`, `win32`, `darwin`), specified `""` binary disable semantics so tests stay isolated even on HPC clusters with Slurm installed, and added behavioral tests for every new edge case (`PR-003`).
  3. UI/UX: avoided spurious missing-Slurm warnings when called with zero eligible Slurm candidates, kept `detail` free of UIDs/usernames and ANSI escapes, and specified `squeue` terminal fallback with explicit `confidence="medium"` (`PR-002`).
  4. Architect: specified single-group dual-key (`JobID`/`JobIDRaw`) `sacct` aggregation and per-candidate fanout when multiple runs share a single Slurm allocation (`PR-002`).
  5. Software engineer: added `--array` to `squeue` so pending array tasks expand to per-task rows (`12345_0`) instead of collapsed array ranges (`12345_[0-99]`), and defined `step_matched` clearly (`PR-002`).
  6. Power user: preserved `<= 200` IDs/call batching, deduplication of shared job IDs, and Phase A exclusion of active jobs from `sacct` to protect `slurmctld`/`slurmdbd`.
  7. Novice: added diagram intro prose, aligned flowchart nodes, expanded `ANSI` and `RSS`, and cleared `IPD-C802` em dashes (`PR-004`).
  8. Stakeholder: delivers bounded, cross-node Slurm out-of-band reconciliation with step-level OOM elevation and POSIX epoch floats required by backlog item `77pis-van74`.

### Step R6

- Checked: decomposition and right-sizing of `85jud-but89` as Order 03 of Set `wave2-recon`. With 3 cohesive E-items in 3 task groups across 2 `Scope-Paths`, `85jud-but89` fits comfortably inside the right-sizing guideline (~5 E-items, <= 8 Scope-Paths). No split is recommended.

### Step R7

- Checked: cross-plan consistency across Set `wave2-recon` (`10jab-qed60` Order 00, `20yus-bat96` Order 01, `24net-ref87` Order 02, `85jud-but89` Order 03, `99xos-yoc11` Order 04, `76fed-nuk43` Order 05).
- Verified: `85jud-but89` depends on `executed:20yus-bat96`, has completely disjoint `Scope-Paths` from parallel sibling `24net-ref87` (Order 02, local adapter), uses `priority = 10` ahead of `LocalReconciliationAdapter` (`priority = 20`), matches `20yus-bat96`'s `ReconciliationCandidate`/`ReconciliationObservation`/`AdapterBatchResult` and `schemas/reconciliation.schema.json` contract (`signal >= 1`, `elapsed_seconds >= 0`, finite POSIX epoch floats), and supplies `SlurmReconciliationAdapter` for `99xos-yoc11` (Order 04) and `76fed-nuk43` (Order 05).

### Step S5

- Checked: `## Open questions` contains `None.`. All four findings (`PR-001` through `PR-004`) had `Low` overall Remediation Risk, were settled directly from repository evidence, sibling plans in Set `wave2-recon`, and backlog item `77pis-van74`, and were fixed in place. Zero open, deferred, or unfixed findings remain and zero irreversible decisions require human escalation. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r4-engineering.md` A & C (Python 3.8 `"Z"` timestamp parsing, `ExitCode`/`DerivedExitCode`/step-OOM semantics, `MaxRSS`, `ElapsedRaw`) | `.aw/records/plans/pending/20261128-wave2-recon-03-85jud-but89-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md:64-77,102-105` vs `20yus-bat96` lines 93-98, 118-119 | `E-01` did not specify Python 3.8-safe `"Z"` and fractional-second normalization for `_parse_slurm_timestamp_utc` (`datetime.fromisoformat` rejects `"Z"` on Python 3.8-3.10); `_parse_slurm_exit_code` omitted negative/malformed rejection and `E-02` omitted OOM-step/`DerivedExitCode` exit-code fallback; `_map_slurm_state` conflicted with `E-02` on whether `step_oom=True` overrides non-`FAILED` terminal states; `_parse_slurm_memory_bytes` omitted decimals, `B` suffix, and non-negative validation; and `ElapsedRaw` lacked finite `>= 0.0` schema validation. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added Python 3.8-safe `"Z"`/6-digit fractional UTC parsing, strict non-negative `_parse_slurm_exit_code` with OOM-step/`DerivedExitCode` fallback, unambiguous `step_oom` elevation rules (elevating `FAILED` and non-zero `COMPLETED` only), decimal/`B`-suffix/non-negative `_parse_slurm_memory_bytes`, and finite `>= 0.0` `ElapsedRaw` validation in `E-01`/`E-02` (recommendation strength: `very strong`). |
| PR-002 | HIGH | IN-SCOPE | `r3-security.md` B / `r4-engineering.md` A & C (shared-`job_id` fanout, empty-eligible early exit, `timeout_seconds` `bool`, `squeue --array`, dual-key `sacct`, username/UID/ANSI sanitization) | `.aw/records/plans/pending/20261128-wave2-recon-03-85jud-but89-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md:62,67,86,91-108` vs `src/pubrun/capture/scheduler.py:45-69`, `20yus-bat96` line 120 | `E-02` probed `shutil.which` before filtering eligible Slurm candidates (emitting spurious warnings on non-Slurm batches); omitted shared-`job_id` multi-run fanout; omitted `bool` guard on `timeout_seconds` and `""`-disables-binary semantics; omitted `--array` on `squeue` (allowing collapsed pending array specs); omitted single-group dual-key `JobID`/`JobIDRaw` indexing and `step_matched` semantics in `sacct`; and only stripped numeric `" by <uid>"` rather than usernames and ANSI/control chars across `raw_state`, `reason`, and `detail`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Filtered eligible candidates before probing `PATH`, required per-candidate lookup supporting multiple runs per `job_id`, added `bool` guard on `timeout_seconds` and `""` binary disable semantics, added `--array` to `squeue`, specified single-group dual-key `JobID`/`JobIDRaw` aggregation and `step_matched`, and added `_sanitize_slurm_text` stripping `" by <token>"` and ANSI/control chars in `E-01`/`E-02` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | IN-SCOPE | `r2-executability.md` G / `r4-engineering.md` E / `s7-finalize.md` (Execution contract, `-k` filters, three-platform `mypy`, missing unit tests) | `.aw/records/plans/pending/20261128-wave2-recon-03-85jud-but89-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md:115-127,166-167,182,187,192,203,206` vs `.aw/system/workflows/plan-review/steps/s7-finalize.md:33-46`, `20yus-bat96` lines 239, 285, 288, `76fed-nuk43` line 118 | Execution contract item 2 used `"STOP and report"` scope-fence wording and item 5 put `aw ipd finalize` ahead of managed-lane ownership; `V-01`/`V-02` used brittle `-k` filters; `## Required tests / validation` and `V-03` ran single-platform `mypy` only; and `E-03` lacked tests for `timeout_seconds`, `"Z"`/fractional/offset timestamps, shared-`job_id` fanout, `squeue` terminal fallback, non-overriding `step_oom`, decimal/`B`/invalid `MaxRSS`, and direct non-Slurm skipping. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated Execution contract items 2 and 5 to canonical `--scope-reason`/`--scope-ack` and conditional finalize wording, replaced `-k` filters in `V-01`/`V-02` with full `tests/test_reconcile_slurm.py` runs, expanded `mypy` to three platforms (`linux`, `win32`, `darwin`), and added all missing behavioral unit tests in `E-03` (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 12(d), 12(e) and `IPD-C802` | `.aw/records/plans/pending/20261128-wave2-recon-03-85jud-but89-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md:31-48,106,141,179` | `### Batched Slurm reconciliation flow` lacked intro prose and omitted eligible filtering, `squeue --array`, and unknown-state unresolved handling; `ANSI` (line 106) and `RSS` (line 141) were unexpanded on first use; and line 179 contained two `IPD-C802` Unicode em dashes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added diagram intro prose and aligned flowchart nodes, expanded `American National Standards Institute (ANSI)` and `Resident Set Size (RSS)` on first use, and replaced the two em dashes on line 179 with commas and parentheses (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `85jud-but89` | `complex` | `standard`, `simple` | Defines the public `SlurmReconciliationAdapter` (`priority = 10`), external `squeue`/`sacct` subprocess security/batching boundary (`<= 200` IDs/call), multi-row OOM/exit-code semantics, and privacy-clean evidence contract consumed by `99xos-yoc11` (Order 04) and documented by `76fed-nuk43` (Order 05). | yes |
| D-2 | Which top-level Slurm states should `step_oom=True` elevate to `oom_killed`? | Elevate `FAILED` (`F`) and non-zero-exit `COMPLETED` (`CD`) only; never override active states, `TIMEOUT`, `CANCELLED`, `PREEMPTED`, `NODE_FAIL`, or clean `COMPLETED 0:0` | Elevate every terminal state when `step_oom=True` | Avoids misclassifying a job that recovered from a non-fatal intermediate `srun` OOM and exited `0` (or was later cancelled/timed out) while still catching the standard Slurm pattern where the allocation row reports `FAILED` and `.batch`/`.0` reports `OUT_OF_MEMORY`. | yes |
| D-3 | Should `squeue` pass `--array` (`-r`)? | Yes: pass `--array` alongside `--noheader --jobs <chunk>` and the 4-field pipe-delimited `--format` | Omit `--array` | Expands pending job arrays to one row per task (`12345_0`) so per-task lookups match reliably instead of missing collapsed array ranges (`12345_[0-99]`), while leaving non-array jobs unchanged. | yes |

### Step S6

- Checked: neither the `E-*`/`V-*` item sets nor `- Scope-Paths:` nor `- Item-Dependencies:` changed during Round 1. Swept the complete revised plan end-to-end across front matter, workflow history, Mermaid diagram, `E-01`..`E-03`, `## Project conventions discovered (Step 0)`, `## Findings`, `## Proposed changes`, `## Required tests / validation`, `V-01`..`V-03`, and `## Approval and execution gate` (and corrected the 451-candidate / 450-unique-ID wording in `E-03` during the sweep). Verified `aw ipd lint --phase review-finalize --agent`, `aw check plans`, and `aw check reviews` pass cleanly with zero errors or warnings. No further pass is needed.

AW-REVIEW: DONE
