---
subject: 24net-ref87
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/24net-ref87.jsonl; use aw show 24net-ref87; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 24net-ref87

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-wave2-recon-02-24net-ref87-local-pid-boot-id-and-linux-cgroup-oom-reconciliation-adapte.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `error: 0`, `warning: 0`, `info: 2` for `IPD-C802` em dashes on line 174) and `aw ipd lint --phase author --detail --citation-anchors` exited `0`. Found two advisory Unicode em dashes (`IPD-C802` on line 174), a missing prose introduction and missing invalid-PID unresolved / `oom_group_kill` / `exit=null` branches in `### Local reconciliation decision flow` (Requirements 12(d)/(e)), and shorthand `stdlib` / unexpanded `NUL` under Requirements 1 and 4 (`PR-004`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `### Local reconciliation decision flow` | Bare Mermaid `flowchart` with no prose introduction and missing invalid-PID unresolved, `oom_group_kill`, and medium-confidence `exit=null` details | Added one-sentence diagram introduction and aligned flowchart nodes with `E-01`/`E-02` decision rules | Satisfy Technical Writing Standard Requirements 12(d) and 12(e) (`PR-004`) |
| `E-01` | Used `stdlib` and `NUL`; omitted `bool`/non-finite validation helpers, backslash and `ValueError` guards in `_resolve_confined_cgroup_dir`, root cgroup `"/"` handling, `mountinfo` `" - "` separator and `\040` unescaping, symlink check on counter files, and exact whitespace-split key matching on `memory.oom_control` | Normalized terminology (`standard-library`, `null bytes ("\x00")`), added `_valid_pid`, `_valid_nonneg_int`, `_valid_finite_float`, backslash/`ValueError`/root-`"/"`/symlink counter guards, `" - "` `mountinfo` parsing, and exact key equality for cgroup v1/v2 counters | Close security, correctness, and writing defects (`PR-001`, `PR-004`) |
| `E-02` | Lacked direct-call `can_handle` host guard in `reconcile_batch`, hostname/`boot_id` whitespace stripping, `btime` fallback when `current_boot_id` is unreadable, dead-PID `is_same_process_fn` short-circuit, null-safe delta subtraction, and baseline-less `oom_group_kill > 0` handling | Added step 0 `can_handle` guard, stripped hostname/`boot_id`, broadened `btime` fallback to `cand_boot_id is None or current_boot_id is None`, skipped `is_same_process_fn` when dead, and null-guarded OOM deltas plus baseline-less `oom_group_kill > 0` | Close direct-call remote-host leakage, restricted-container fallback, and OOM delta bugs (`PR-001`, `PR-002`) |
| `E-03`, `## Required tests / validation`, `## Validation and cross-check`, `V-01`..`V-03`, `## Approval and execution gate` | Omitted unit tests for `bool`/non-finite inputs, `oom_kill_disable 1`, `mountinfo` fallback, backslash/symlinked counter files, `pid=None` warning, and direct `reconcile_batch` remote skip; single-platform `mypy` only; two `IPD-C802` em dashes on line 174; brittle `-k` filters in `V-01`/`V-02`; `"STOP and report"` scope-fence wording and non-lane-aware finalize rule in Execution contract | Added all missing behavioral unit tests, expanded `mypy` to three platforms (`linux`, `win32`, `darwin`), replaced em dashes, replaced `-k` filters with full `tests/test_reconcile_local.py` runs, and updated Execution contract items 2 and 5 to canonical `--scope-reason`/`--scope-ack` and conditional finalize wording | Close test coverage, cross-platform typing, `IPD-C802`, and Execution contract defects (`PR-003`, `PR-004`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: wave2-recon`, `- Order: 2`, `- Scope-Paths:` (2 files), `- Item-Dependencies: executed:20yus-bat96`, 3 E-items in 2 task groups, backlog item `77pis-van74`, and sibling plans `10jab-qed60` (Order 0), `20yus-bat96` (Order 1), `85jud-but89` (Order 3), `99xos-yoc11` (Order 4), and `76fed-nuk43` (Order 5).

1. Yes: introduces the public `LocalReconciliationAdapter` (`name = "local"`, `priority = 20`) and its terminal/non-terminal observation and privacy-clean `evidence` contract consumed by `99xos-yoc11` (Order 04) and documented by `76fed-nuk43` (Order 05).
2. No: creates one new adapter module (`src/pubrun/reconcile/local.py`) and one new unit test file (`tests/test_reconcile_local.py`).
3. No: 3 cohesive E-items in 2 task groups across 2 Scope-Paths.
4. Yes: `- Scope-Paths:` explicitly lists both files.
5. Yes: defects in remote-host filtering, Linux `boot_id`/`btime` reboot detection, cgroup path confinement, or cgroup v1/v2 OOM counter parsing would misclassify live or remote runs, risk path-traversal reads outside `/sys/fs/cgroup`, or leak host UUIDs/UID-bearing paths into `reconciliation.json`.

AW-TIER: complex

### Step R1

- Checked: `.aw/records/backlog/graduated/20261128-wave2-recon-01-77pis-van74-local-slurm-reconciliation.backlog.md`, sibling plans `10jab-qed60`, `20yus-bat96`, `85jud-but89`, `99xos-yoc11`, `76fed-nuk43`, and `src/pubrun/capture/liveness.py` (lines 1-788).
- Verified: all cited symbols exist with exact signatures (`src/pubrun/capture/liveness.py::is_pid_alive:44`, `is_same_process:220`, `get_hostname:280`). Confirmed `is_pid_alive` explicitly rejects `bool` and `<= 0` (`liveness.py:44`), and confirmed `is_same_process` expects a live PID with `started_at_utc` and optional `expected_script` (`liveness.py:220-277`). Confirmed `20yus-bat96` defines `ReconciliationCandidate`, `ReconciliationObservation`, `AdapterBatchResult`, `ReconciliationAdapter`, and `schemas/reconciliation.schema.json` with `final: true` and finite POSIX epoch floats.

### Step R2

- Checked: E/V bijection (`E-01`..`E-03` <-> `V-01`..`V-03`), `- Scope-Paths:` fence (2 files), `- Item-Dependencies: executed:20yus-bat96`, `- From-Backlog: 77pis-van74`, carrier obligations on `## Deferred / out of scope` (`Carrier: 85jud-but89`, `Carrier: 99xos-yoc11`, `Carrier: 76fed-nuk43`), Execution contract in `## Approval and execution gate`, and runtime-demonstration reachability of `V-01`..`V-03`.
- Found and fixed: Execution contract item 2 used `"STOP and report"` scope-fence wording instead of `--scope-reason`/`--scope-ack`, item 5 put `aw ipd finalize` ahead of managed-lane ownership, and `V-01`/`V-02` used brittle `-k` test filters (`PR-003`).

### Step R3

- Checked: path confinement inside Linux cgroup mount roots against forged `.pubrun.lock` `cgroup_path` values (null bytes, backslashes, `..`, symlinks on counter files, cross-drive `os.path.commonpath` `ValueError`); `mountinfo` parsing against variable optional fields; privacy hygiene (no raw `boot_id` UUID strings or raw UID-bearing `cgroup_path` strings in `evidence` or `detail`); zero subprocesses and zero network calls; and read-only enforcement (never mutates `manifest.json` or `.pubrun.lock`).
- Found and fixed: added backslash, `ValueError`, root `"/"`, and `not counter_path.is_symlink()` checks plus `" - "` `mountinfo` parsing (`PR-001`), and added direct `reconcile_batch` host guarding so direct callers cannot probe local PIDs for remote candidates (`PR-002`).

### Step R4

- Checked: reuse of `pubrun.capture.liveness` (`is_pid_alive`, `is_same_process`, `get_hostname`) without duplicating OS process checks; `bool` and non-finite float safety across untrusted lock fields; cgroup v1 `memory.oom_control` exact key parsing vs `oom_kill_disable 1`; null-guarded OOM delta subtraction and baseline-less `oom_group_kill > 0`; `btime` fallback on restricted containers where `/proc/sys/kernel/random/boot_id` is unreadable; dead-PID short-circuit avoiding unnecessary `is_same_process_fn` calls; Python 3.8+ compatibility (`os.path.commonpath` instead of Python 3.9+ `Path.is_relative_to`) with three-platform `mypy` (`linux`, `win32`, `darwin`); right-sizing (3 E-items in 2 task groups across 2 Scope-Paths); and `## Spec / documentation sync` truthfulness (docs updated in `76fed-nuk43` Order 05).
- Found and fixed: `PR-001`, `PR-002`, and `PR-003`.

### Step R5

- Checked: all eight reviewer personas against `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`:
  1. QA/QC: caught `bool`/`NaN`/`Inf` lock-field coercion traps, `oom_kill_disable 1` false positive on cgroup v1 `memory.oom_control`, missing null-guards on OOM counter subtraction, and missing baseline-less `oom_group_kill > 0` classification (`PR-001`).
  2. Testing/regression: replaced brittle `-k` filters in `V-01`/`V-02`, expanded `mypy` to three platforms (`linux`, `win32`, `darwin`), and added tests for `bool`/non-finite inputs, `oom_kill_disable 1`, `mountinfo` fallback, backslash/symlinked counter files, `pid=None` unresolved warning, and direct `reconcile_batch` remote skip (`PR-003`).
  3. UI/UX: ensured clear warnings when `pid` is absent/invalid without proven reboot, and clear medium-confidence caveat detail when shared cgroups lack a startup baseline (`PR-002`).
  4. Architect: ensured `reconcile_batch` enforces `can_handle` defensively so direct callers and the engine share identical host-boundary guarantees, and ensured `btime` fallback activates whenever either candidate or current `boot_id` is unavailable without overriding a matching `boot_id` (`PR-002`).
  5. Software engineer: specified `" - "` separator parsing for `/proc/self/mountinfo` (handling variable optional fields and `\040` escapes) and short-circuited `is_same_process_fn` on dead PIDs (`PR-001`, `PR-002`).
  6. Power user: preserved zero-subprocess, read-once-per-batch `/proc` reads and zero network I/O across large run directories.
  7. Novice: added diagram intro prose, aligned flowchart nodes with every decision branch, normalized `standard-library`/`null bytes` terminology, and cleared `IPD-C802` em dashes (`PR-004`).
  8. Stakeholder: delivers accurate local reboot, dead/recycled PID, and Linux cgroup v1/v2 OOM reconciliation with privacy-clean sidecars required by backlog item `77pis-van74`.

### Step R6

- Checked: decomposition and right-sizing of `24net-ref87` as Order 02 of Set `wave2-recon`. With 3 cohesive E-items in 2 task groups across 2 `Scope-Paths`, `24net-ref87` fits comfortably inside the right-sizing guideline (~5 E-items, <= 8 Scope-Paths). No split is recommended.

### Step R7

- Checked: cross-plan consistency across Set `wave2-recon` (`10jab-qed60` Order 00, `20yus-bat96` Order 01, `24net-ref87` Order 02, `85jud-but89` Order 03, `99xos-yoc11` Order 04, `76fed-nuk43` Order 05).
- Verified: `24net-ref87` depends on `executed:20yus-bat96`, has completely disjoint `Scope-Paths` from parallel sibling `85jud-but89` (Order 03, Slurm adapter), uses `priority = 20` strictly below `SlurmReconciliationAdapter` (`priority = 10`), matches `20yus-bat96`'s `ReconciliationCandidate`/`ReconciliationObservation`/`AdapterBatchResult` and `schemas/reconciliation.schema.json` contract, and supplies `LocalReconciliationAdapter` for `99xos-yoc11` (Order 04) and `76fed-nuk43` (Order 05).

### Step S5

- Checked: `## Open questions` contains `None.`. All four findings (`PR-001` through `PR-004`) had `Low` overall Remediation Risk, were settled directly from repository evidence, sibling plans in Set `wave2-recon`, and backlog item `77pis-van74`, and were fixed in place. Zero open, deferred, or unfixed findings remain and zero irreversible decisions require human escalation. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r3-security.md` B / `r4-engineering.md` A (`bool`/non-finite lock fields, cgroup confinement/symlink/mountinfo, exact v1 `oom_kill`, baseline-less `oom_group_kill`) | `.aw/records/plans/pending/20261128-wave2-recon-02-24net-ref87-local-pid-boot-id-and-linux-cgroup-oom-reconciliation-adapte.ipd.md:64-75,87-97` vs `src/pubrun/capture/liveness.py::is_pid_alive:44`, `20yus-bat96` lines 118-119, 172-174 | `E-01`/`E-02` did not reject Python `bool` or non-finite floats for `pid`, `started_at_utc`, or `cgroup_oom_*_start`; `_resolve_confined_cgroup_dir` omitted backslash, `ValueError`, root `"/"`, and counter-file `is_symlink()` guards; `mountinfo` parsing omitted splitting on `" - "` (variable optional fields); cgroup v1 `memory.oom_control` risked matching `oom_kill_disable 1` via prefix check; and `E-02` omitted null-guards before subtracting OOM counters and omitted baseline-less `oom_group_kill > 0`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `_valid_pid`, `_valid_nonneg_int`, `_valid_finite_float`, backslash/`ValueError`/root-`"/"`/symlink counter guards, `" - "` `mountinfo` parsing with `\040` unescaping, exact whitespace-split key equality, null-guarded deltas, and baseline-less `oom_group_kill > 0` handling in `E-01`/`E-02` (recommendation strength: `very strong`). |
| PR-002 | HIGH | IN-SCOPE | `r4-engineering.md` A & C (direct `reconcile_batch` host guard, `btime` fallback when `current_boot_id` unreadable, dead-PID `is_same_process` short-circuit) | `.aw/records/plans/pending/20261128-wave2-recon-02-24net-ref87-local-pid-boot-id-and-linux-cgroup-oom-reconciliation-adapte.ipd.md:64-66,80-91` vs `src/pubrun/capture/liveness.py::is_same_process:220-277` | `reconcile_batch` lacked a direct-call `if not self.can_handle(candidate): continue` guard (allowing direct callers to probe local PIDs for remote candidates), omitted whitespace stripping on hostname/`boot_id`, restricted `btime` fallback to `candidate.boot_id is None` even when `current_boot_id` is unreadable on restricted `/proc/sys` containers, and did not explicitly skip `is_same_process_fn` when `pid_alive` is `False`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added step 0 `can_handle` guard in `reconcile_batch`, stripped hostname/`boot_id`, broadened `btime` fallback to `cand_boot_id is None or current_boot_id is None` (never overriding a matching `boot_id`), and explicitly skipped `is_same_process_fn` when `not pid_alive` in `E-01`/`E-02` (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | IN-SCOPE | `r2-executability.md` G / `r4-engineering.md` E / `s7-finalize.md` (Execution contract, `-k` filters, three-platform `mypy`, missing unit test cases) | `.aw/records/plans/pending/20261128-wave2-recon-02-24net-ref87-local-pid-boot-id-and-linux-cgroup-oom-reconciliation-adapte.ipd.md:107-120,162,177,182,198,201` vs `.aw/system/workflows/plan-review/steps/s7-finalize.md:33-46`, `20yus-bat96` lines 239, 285, 288, `76fed-nuk43` line 118 | Execution contract item 2 used `"STOP and report"` scope-fence wording and item 5 put `aw ipd finalize` ahead of managed-lane ownership; `V-01`/`V-02` used brittle `-k` filters; `## Required tests / validation` and `V-03` ran single-platform `mypy` only; and `E-03` lacked tests for `bool`/non-finite inputs, `oom_kill_disable 1`, `mountinfo` fallback, backslash/symlinked counter files, `pid=None` unresolved warning, and direct `reconcile_batch` remote skip. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated Execution contract items 2 and 5 to canonical `--scope-reason`/`--scope-ack` and conditional finalize wording, replaced `-k` filters in `V-01`/`V-02` with full `tests/test_reconcile_local.py` runs, expanded `mypy` to three platforms (`linux`, `win32`, `darwin`), and added all missing behavioral tests in `E-03` (recommendation strength: `very strong`). |
| PR-004 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 4, 12(d), 12(e) and `IPD-C802` | `.aw/records/plans/pending/20261128-wave2-recon-02-24net-ref87-local-pid-boot-id-and-linux-cgroup-oom-reconciliation-adapte.ipd.md:31-45,54,71,174` | `### Local reconciliation decision flow` lacked intro prose and omitted invalid-PID unresolved, `oom_group_kill`, and medium-confidence `exit=null` details; `E-01` used `stdlib` and unexpanded `NUL`; and line 174 contained two `IPD-C802` Unicode em dashes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added diagram intro prose and aligned flowchart nodes, normalized `standard-library` and `null bytes ("\x00")` terminology, and replaced the two em dashes on line 174 with commas and parentheses (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `24net-ref87` | `complex` | `standard`, `simple` | Defines the public `LocalReconciliationAdapter` (`priority = 20`), host-reboot/PID-recycling/cgroup OOM classification logic, and privacy-clean evidence contract consumed by `99xos-yoc11` (Order 04) and documented by `76fed-nuk43` (Order 05). | yes |
| D-2 | When should `/proc/stat` `btime` fallback run for reboot detection? | Whenever `cand_boot_id is None or current_boot_id is None` (never overriding a matching `boot_id`) | Only when `cand_boot_id is None` | Handles restricted Linux containers where `/proc/sys/kernel/random/boot_id` is unreadable while still preserving exact `boot_id` matching whenever both values are available. | yes |
| D-3 | How should cgroup v1 `memory.oom_control` keys and counter files be validated? | Require exact whitespace-split key equality (`parts[0] == "oom_kill"`) and `not counter_path.is_symlink()` on counter files | Prefix matching (`startswith("oom_kill")`) and directory-only confinement | Prevents cgroup v1 `oom_kill_disable 1` from false-positiving as an OOM kill and prevents symlinked counter files from escaping the confined cgroup mount root. | yes |

### Step S6

- Checked: neither the `E-*`/`V-*` item sets nor `- Scope-Paths:` nor `- Item-Dependencies:` changed during Round 1. Swept the complete revised plan end-to-end across front matter, workflow history, Mermaid diagram, `E-01`..`E-03`, `## Project conventions discovered (Step 0)`, `## Findings`, `## Proposed changes`, `## Required tests / validation`, `V-01`..`V-03`, and `## Approval and execution gate`. Verified `aw ipd lint --phase review-finalize --agent`, `aw check plans`, and `aw check reviews` pass cleanly with zero errors or warnings. No further pass is needed.

AW-REVIEW: DONE
