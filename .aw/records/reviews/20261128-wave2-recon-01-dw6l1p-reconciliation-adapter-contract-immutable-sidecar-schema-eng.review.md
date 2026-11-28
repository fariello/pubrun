# Review findings: ipd dw6l1p

- Subject-Id: dw6l1p
- Subject-Type: ipd
- Reviewed-At: 2026-11-28
- Reviewer: Antigravity
- Verdict: APPROVE WITH REVISIONS APPLIED

## Round 1

### Step P

- Checked: the complete text of `.aw/records/plans/pending/20261128-wave2-recon-01-dw6l1p-reconciliation-adapter-contract-immutable-sidecar-schema-eng.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and spec Section 11.1 code citation rules. Working tree was clean (`git status --short` empty), so no pre-review snapshot commit was needed. `aw ipd lint --phase author --agent` exited `0` (`outcome: clean`, `error: 0`, `warning: 0`, `info: 2` for `IPD-C802` em dashes on line 238) and `aw ipd lint --phase author --citation-anchors --detail` exited `0`. Found two advisory Unicode em dashes (`IPD-C802`), missing prose introductions above both Mermaid diagrams (Requirement 12(d)), missing malformed/symlinked sidecar `error` branch in the flowchart, unexpanded first-use acronyms (`ISO 8601`, `I/O`, `ASCII`, `PID`) under Requirement 1, and an unqualified method citation `src/pubrun/tracker.py::_write_lock_file` (actual method is `Run._write_lock_file`) (`PR-005`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| `- Scope:`, `### Core reconciliation components and data model`, `### Reconciliation engine decision flow` | Cited `src/pubrun/tracker.py::_write_lock_file`; bare Mermaid diagrams without intro prose; flowchart omitted malformed/symlinked sidecar `error` branch and `candidate is None` outcome | Updated citation to `src/pubrun/tracker.py::Run._write_lock_file`; added one-sentence intro prose above both diagrams; added `Symlink or malformed -> Action: error` branch and `None -> unresolved` note to flowchart | Satisfy Technical Writing Standard Requirement 12(d), fix method citation, and align flowchart with `E-03` (`PR-002`, `PR-005`) |
| `E-01`, `E-02` | Unexpanded `ISO 8601`, `I/O`, `ASCII`; `ReconciliationObservation.evidence` lacked `field(default_factory=dict)`; unspecified Python 3.8-3.14 `entry_points()` handling; `build_reconciliation_record` omitted `bool` rejection, schema range checks (`signal >= 1`, `elapsed_seconds >= 0`), `evidence` dict check, `started_at_utc` fallback, and strip->redact->cap order; `write_reconciliation` lacked `dict` check, `O_NOFOLLOW`/`O_BINARY` flags, and raced dangling-symlink `ReconciliationWriteError` mapping | Expanded acronyms; specified `field(default_factory=dict)` and 3.8-3.14 `entry_points()` selection; required `bool`/range/dict checks, `started_at_utc` fallback, strip->redact->cap `<= 500` order, `isinstance(record, dict)` check, `getattr(os, "O_NOFOLLOW", 0)` / `getattr(os, "O_BINARY", 0)` fallback flags, and `ReconciliationWriteError` on raced dangling symlinks | Close type/schema bypass, redaction-length overflow, Python 3.8/win32 compatibility, and TOCTOU symlink gaps (`PR-001`, `PR-002`, `PR-005`) |
| `E-03` | Omitted non-resolving dedup (`os.path.normpath(os.path.abspath(...))`), symlinked/non-directory `run_dir` error handling, `is_symlink()` before `exists()` for dangling sidecars, `candidate is None -> unresolved`, `manifest.run.outcome` fallback, invoked-only `adapters_used`, and `FileExistsError` reload `None -> error` fallback | Specified all seven engine edge cases explicitly in `candidate_from_run_dir` and `reconcile_runs` | Prevent symlink dereferencing, dangling-symlink overwrites, empty-dir crashes, legacy finalized-manifest misclassification, and `None` race errors (`PR-002`) |
| `E-04` | Did not strip leading `/` from `/proc/self/cgroup` paths before `Path` join, did not specify NUL-byte rejection or Python 3.8-compatible `os.path.commonpath` confinement, and did not handle hybrid cgroup v1+v2 Linux hosts | Required stripping leading `/` (`rel = raw_path.lstrip("/")`), rejecting `..` and `"\x00"`, enforcing confinement via `os.path.commonpath`, and falling back to cgroup v1 `memory.oom_control` on hybrid hosts | Fix `pathlib` absolute-path root-discard bug and hybrid cgroup v1+v2 capture (`PR-003`) |
| `E-05`, `## Deferred / out of scope`, `## Required tests / validation`, `## Validation and cross-check`, `V-01`..`V-05`, `## Approval and execution gate` | Unexpanded `PID`; two `IPD-C802` em dashes on line 238; brittle `-k` filters in `## Required tests / validation` and `V-01`..`V-04`; single-platform `mypy`; missing bare `import pubrun` subprocess isolation check; execution contract item 2 omitted `--scope-reason`/`--scope-ack` and item 5 did not distinguish direct vs managed-lane finalization | Expanded `Process Identifier (PID)`; removed em dashes; replaced `-k` filters with full test files and `tests/test_status.py::TestLockFile`; upgraded `mypy` to `linux`/`win32`/`darwin`; added bare `import pubrun` subprocess test and tests for all hardened invariants; updated execution contract items 2 and 5 to canonical wording | Clear `IPD-C802`, eliminate brittle `-k` filters, catch win32 `mypy` issues early, and align execution contract (`PR-004`, `PR-005`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: front matter, `- Kind: child`, `- Set: wave2-recon`, `- Order: 1`, `- Scope-Paths:` (8 files), 5 E-items in 5 task groups, backlog item `iq836y`, and sibling plans `2gibu2` (Order 0), `tchbgo` (Order 2), `9w4aqx` (Order 3), `rn56i7` (Order 4), and `xjcuxd` (Order 5).

1. Yes: defines the formal `schemas/reconciliation.schema.json` contract, the pluggable `ReconciliationAdapter` protocol, `AdapterRegistry`, immutable write-once `reconciliation.json` sidecar I/O, `reconcile_runs` engine, and Linux `.pubrun.lock` identity schema consumed by all four downstream children (`tchbgo`, `9w4aqx`, `rn56i7`, `xjcuxd`).
2. Yes: enforces security and trust boundaries including symlink/dangling-symlink refusal, write-once immutability without mutating `manifest.json`, `/proc/self/cgroup` path confinement, ANSI/secret redaction, and strict host-path import isolation.
3. No: 5 cohesive E-items across 8 Scope-Paths.
4. Yes: `- Scope-Paths:` explicitly lists all 8 files.
5. Yes: defects in sidecar immutability, symlink handling, cgroup path joining, or Python 3.8/win32 typing would compromise runtime safety, corrupt lock/sidecar invariants, or break downstream Set `wave2-recon` children (`tchbgo`, `9w4aqx`, `rn56i7`).

AW-TIER: complex

### Step R1

- Checked: `.aw/records/backlog/graduated/20261128-wave2-recon-01-iq836y-status-reconcile-local-slurm.backlog.md`, sibling plans `2gibu2`, `tchbgo`, `9w4aqx`, `rn56i7`, `schemas/manifest.schema.json`, `src/pubrun/tracker.py`, `src/pubrun/writer.py`, `src/pubrun/capture/redaction.py`, `src/pubrun/status.py`, `src/pubrun/capture/liveness.py`, `tests/test_status.py`, and `tests/test_report_subpackage_integrity.py`.
- Verified: `src/pubrun/tracker.py` imports `os`, `sys`, `Path` at lines 1-60 and defines `Run._write_lock_file` at line 808 (using `_atomic_json_write(..., durability="atomic")`); `src/pubrun/writer.py` defines `_sanitize_json_value` (line 26) and `_fsync_directory` (line 112) without importing `pubrun.core`; `src/pubrun/capture/redaction.py` is stdlib-only and defines `_redact_value_string_heuristics` (line 261); `tests/test_status.py` defines `class TestLockFile` (line 75); `tests/test_report_subpackage_integrity.py` defines `_REPORT_ONLY_MODULES` and tests all six import modes in fresh subprocesses; and `src/pubrun/__main__.py:1177` checks both `manifest["status"]["outcome"]` and `manifest["run"]["outcome"]`.
- Found and fixed: corrected `src/pubrun/tracker.py::_write_lock_file` in `- Scope:` to `src/pubrun/tracker.py::Run._write_lock_file` (`PR-005`).

### Step R2

- Checked: E/V bijection (`E-01`..`E-05` <-> `V-01`..`V-05`), `- Scope-Paths:` fence (8 files), `- Item-Dependencies: none`, `- From-Backlog: iq836y`, carrier obligations on `## Deferred / out of scope` (`Carrier: tchbgo`, `Carrier: 9w4aqx`, `Carrier: rn56i7`, `Carrier: xjcuxd`), execution contract in `## Approval and execution gate`, and runtime-demonstration reachability of `V-01`..`V-05`.
- Found and fixed: removed brittle `-k` test filters in `## Required tests / validation` and `V-01`..`V-04`, upgraded `mypy` to three-platform (`linux`, `win32`, `darwin`), updated execution contract item 2 to the canonical `--scope-reason`/`--scope-ack` declaration rule, and clarified conditional managed-lane vs direct-execution finalization in item 5 (`PR-004`).

### Step R3

- Checked: write-once immutability (`os.link` + `O_CREAT | O_EXCL` fallback), non-mutation of `manifest.json`, symlink and dangling-symlink refusal on `run_dir` and `reconciliation.json`, ANSI/control-character stripping and heuristic secret redaction on `detail`, strict RFC 8259 JSON (`allow_nan=False`) with non-finite float sanitization, `/proc/self/cgroup` path-traversal confinement, and host-path import isolation.
- Found and fixed: added `getattr(os, "O_NOFOLLOW", 0)` / `getattr(os, "O_BINARY", 0)` and raced-symlink `ReconciliationWriteError` handling in `write_reconciliation`, required redaction before the 500-char cap and `bool`/range validation in `build_reconciliation_record` (`PR-001`), required `is_symlink()` before `exists()` and non-resolving `run_dir` dedup (`PR-002`), and required stripping leading `/` plus NUL/`..`/`os.path.commonpath` confinement in `_read_linux_lock_identity` (`PR-003`).

### Step R4

- Checked: Python 3.8 through 3.14 compatibility (`from __future__ import annotations`, `entry_points()` `.select()`/`.get()`, `os.path.commonpath` instead of 3.9+ `Path.is_relative_to`), cross-platform `mypy` (`linux`, `win32`, `darwin`), zero new imports or subprocesses on `src/pubrun/tracker.py` run startup, zero changes to `manifest.json`, right-sizing (5 E-items across 8 `Scope-Paths`), and `## Spec / documentation sync` truthfulness (docs synchronized in `xjcuxd` Order 05).
- Found and fixed: added `field(default_factory=dict)` for frozen `ReconciliationObservation.evidence`, `candidate is None -> unresolved`, `manifest.run.outcome` fallback, invoked-only `adapters_used`, `FileExistsError` reload `None -> error` (`PR-002`), hybrid cgroup v1+v2 fallback (`PR-003`), and bare `import pubrun` subprocess isolation test + three-platform `mypy` (`PR-004`).

### Step R5

- Checked: all eight reviewer personas against `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`:
  1. QA/QC: caught `Path(root) / "/user.slice/..."` discarding `cgroup_v2_root` when `/proc/self/cgroup` starts with `/`, `isinstance(True, int)` bypassing numeric validation, `[REDACTED]` expansion exceeding `maxLength: 500`, dangling symlink returning `exists() == False`, and `FileExistsError` race reload returning `None` (`PR-001`, `PR-002`, `PR-003`).
  2. Testing/regression: removed brittle `-k` filters, added explicit `tests/test_status.py::TestLockFile`, added bare `import pubrun` subprocess isolation check, added three-platform `mypy`, and expanded `E-05` to cover every hardened edge case (`PR-004`).
  3. UI/UX: verified actionable warnings on malformed/symlinked sidecars and adapter failures without aborting batch reconciliation.
  4. Architect: verified strict write-once sidecar contract, zero `manifest.json` mutation, disjoint `Scope-Paths` enabling parallel `tchbgo`/`9w4aqx`, and stdlib-only host-isolated `pubrun.reconcile` package.
  5. Software engineer: ensured `field(default_factory=dict)`, Python 3.8-3.14 `entry_points()` handling, `getattr(os, "O_NOFOLLOW", 0)` / `getattr(os, "O_BINARY", 0)` for win32 `mypy`, non-resolving dedup, and hybrid cgroup v1+v2 support (`PR-001`, `PR-002`, `PR-003`).
  6. Power user: verified deterministic `(priority, name)` adapter ordering, entry-point discovery with resilient error isolation, and zero startup overhead on non-Linux hosts.
  7. Novice: added intro prose above both Mermaid diagrams, updated the flowchart with the malformed/symlinked `error` branch, and expanded `ISO 8601`, `I/O`, `ASCII`, and `PID` (`PR-005`).
  8. Stakeholder: delivers the foundational reconciliation contract, schema, immutable sidecar I/O, orchestration engine, and Linux lock identity capture required by backlog item `iq836y`.

### Step R6

- Checked: decomposition and right-sizing of `dw6l1p` as Order 01 of Set `wave2-recon`. With 5 cohesive E-items across 8 `Scope-Paths`, `dw6l1p` sits directly inside the right-sizing guideline (~5 E-items, <= 8 Scope-Paths). No split is recommended.

### Step R7

- Checked: cross-plan consistency across Set `wave2-recon` (`2gibu2` Order 00, `dw6l1p` Order 01, `tchbgo` Order 02, `9w4aqx` Order 03, `rn56i7` Order 04).
- Verified: `ReconciliationCandidate` fields (`boot_id`, `cgroup_version`, `cgroup_path`, `cgroup_oom_kill_start`, `cgroup_oom_group_kill_start`, `scheduler`, `raw_script`, `pid`, `hostname`, `started_at_utc`), `ReconciliationObservation`, `AdapterBatchResult`, `ReconciliationAdapter` (`name`, `priority`, `can_handle`, `reconcile_batch`), `AdapterRegistry`, `get_default_registry`, `load_reconciliation`, `reconcile_runs`, and `ReconciliationSummary.to_json_dict()` match the exact signatures expected by `tchbgo` (Order 02), `9w4aqx` (Order 03), and `rn56i7` (Order 04). `Scope-Paths` for Orders 01, 02, and 03 are completely disjoint, and Order 04 extends `src/pubrun/reconcile/base.py` and `__init__.py` only after Orders 01-03 complete. Confinement via `os.path.commonpath` matches `tchbgo` line 71.

### Step S5

- Checked: `## Open questions` contains `None.`. All five findings (`PR-001` through `PR-005`) had `Low` overall Remediation Risk, were settled directly from repository evidence, sibling plans in Set `wave2-recon`, and backlog item `iq836y`, and were fixed in place. Zero open, deferred, or unfixed findings remain and zero irreversible decisions require human escalation. The lane outcome JSON carries `"questions": []`.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r3-security.md` B / `r4-engineering.md` A (`build_reconciliation_record` validation, redaction-length order, `write_reconciliation` TOCTOU/win32 guards) | `.aw/records/plans/pending/20261128-wave2-recon-01-dw6l1p-reconciliation-adapter-contract-immutable-sidecar-schema-eng.ipd.md:117-128` vs `schemas/reconciliation.schema.json` bounds in `E-01` lines 90-98 | `build_reconciliation_record` did not reject Python `bool` (`isinstance(True, int)`) or enforce `signal >= 1`, `elapsed_seconds >= 0`, `isinstance(evidence, dict)`, `started_at_utc` fallback, or truncating `detail` to `<= 500` chars AFTER `_redact_value_string_heuristics` (preventing `[REDACTED]` overflow); `write_reconciliation` did not validate `isinstance(record, dict)`, omitted `getattr(os, "O_NOFOLLOW", 0)` / `getattr(os, "O_BINARY", 0)` in the `O_CREAT \| O_EXCL` fallback, and did not map a raced dangling symlink on `FileExistsError` to `ReconciliationWriteError`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Hardened `build_reconciliation_record`, `load_reconciliation`, and `write_reconciliation` in `E-02` and added tests in `E-05` (recommendation strength: `very strong`). |
| PR-002 | HIGH | IN-SCOPE | `r2-executability.md` / `r4-engineering.md` A (`base.py` dataclass & 3.8 `entry_points()`; `engine.py` edge cases) | `.aw/records/plans/pending/20261128-wave2-recon-01-dw6l1p-reconciliation-adapter-contract-immutable-sidecar-schema-eng.ipd.md:110,113,140-157` vs `src/pubrun/__main__.py:1177` | `ReconciliationObservation.evidence` lacked `field(default_factory=dict)` and `load_entry_points` lacked explicit Python 3.8-3.14 `.select()`/`.get()` branching; `reconcile_runs` omitted non-resolving dedup (`os.path.normpath(os.path.abspath(...))`), symlinked/non-dir `run_dir` rejection, checking `is_symlink()` before `exists()` for dangling sidecars, `candidate is None -> unresolved`, `manifest["run"]["outcome"]` fallback, invoked-only `adapters_used`, and `FileExistsError` reload `None -> error`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified all of these behaviors in `E-02`, `E-03`, the flowchart, and `E-05` (recommendation strength: `very strong`). |
| PR-003 | HIGH | IN-SCOPE | `r3-security.md` B / `r4-engineering.md` A (`_read_linux_lock_identity` leading-`/` path join, confinement, hybrid cgroup v1+v2) | `.aw/records/plans/pending/20261128-wave2-recon-01-dw6l1p-reconciliation-adapter-contract-immutable-sidecar-schema-eng.ipd.md:168-170` vs `tchbgo` line 71 | `/proc/self/cgroup` paths start with `/` (e.g., `/user.slice/...`), so `Path(cgroup_v2_root) / raw_path` discards `cgroup_v2_root` unless leading `/` is stripped; `E-04` also needed NUL-byte/`..` rejection with Python 3.8-compatible `os.path.commonpath` confinement and hybrid cgroup v1+v2 fallback when `0::` lacks a readable `memory.events`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified `rel = raw_path.lstrip("/")`, NUL/`..`/`os.path.commonpath` confinement, and hybrid cgroup v1+v2 fallback in `E-04` and tests in `E-05` (recommendation strength: `very strong`). |
| PR-004 | MEDIUM | IN-SCOPE | `r2-executability.md` G / `s7-finalize.md` (brittle `-k` filters, 3-platform `mypy`, bare `import pubrun`, execution contract) | `.aw/records/plans/pending/20261128-wave2-recon-01-dw6l1p-reconciliation-adapter-contract-immutable-sidecar-schema-eng.ipd.md:233-234,249-283` vs `tests/test_status.py:75`, `.aw/system/workflows/plan-review/steps/r2-executability.md:57-65` | `## Required tests / validation` and `V-01`..`V-04` used brittle `-k` test filters; `mypy` checked only the host platform (missing `win32` typing for `O_NOFOLLOW`/`os.link`); `E-05` tested `pubrun.<mode>` without a bare `import pubrun` check; and execution contract items 2 and 5 omitted `--scope-reason`/`--scope-ack` and direct vs managed-lane finalization distinction. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Removed `-k` filters in favor of full test files + `tests/test_status.py::TestLockFile`, upgraded `mypy` to `linux`/`win32`/`darwin`, added bare `import pubrun` isolation test in `E-05`/`V-05`, and updated execution contract items 2 and 5 (recommendation strength: `strong`). |
| PR-005 | LOW | IN-SCOPE | `p-proofread.md` / `r1-references.md` / `technical-writing.md` Reqs 1, 12(d) and `IPD-C802` | `.aw/records/plans/pending/20261128-wave2-recon-01-dw6l1p-reconciliation-adapter-contract-immutable-sidecar-schema-eng.ipd.md:6,34-69,79,103,119,217,238` vs `src/pubrun/tracker.py:808` | `- Scope:` cited `_write_lock_file` without class qualification `Run._write_lock_file`; both Mermaid diagrams lacked intro prose; `ISO 8601`, `I/O`, `ASCII`, and `PID` were unexpanded on first body use; and line 238 contained two advisory `IPD-C802` Unicode em dashes. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Qualified `Run._write_lock_file`, added intro prose above both Mermaid diagrams, expanded all first-use acronyms, and replaced both em dashes with commas and parentheses (recommendation strength: `strong`). |

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-1 | Review tier for `dw6l1p` | `complex` | `standard`, `simple` | Establishes the foundational `reconciliation.json` schema, write-once sidecar security boundary, adapter registry, orchestration engine, and `.pubrun.lock` Linux identity schema consumed by all four downstream Set `wave2-recon` children (`tchbgo`, `9w4aqx`, `rn56i7`, `xjcuxd`), warranting full R5 persona, R6 decomposition, and R7 cross-plan checks. | yes |
| D-2 | Should `build_reconciliation_record` truncate `detail` to 500 characters before or after heuristic redaction? | Strip ANSI/control characters, run `_redact_value_string_heuristics`, and then cap at `<= 500` characters | Cap at 500 characters before redaction | Redaction replaces short secret tokens with longer `[REDACTED]` markers, which can push a 500-character string past the `schemas/reconciliation.schema.json` `maxLength: 500` limit and cause schema validation failure. | yes |
| D-3 | How should `_read_linux_lock_identity` handle hybrid cgroup v1+v2 Linux hosts? | Prefer cgroup v2 `0::<path>` when `memory.events` is readable; fall back to cgroup v1 `memory` controller `memory.oom_control` when `memory.events` is absent or unreadable; record v2 path without counters if neither file is readable | Only inspect cgroup v1 when no `0::` line exists | Many Linux distributions run hybrid cgroup hierarchies where systemd mounts unified `0::` without the v2 memory controller while memory accounting remains on cgroup v1, so falling back preserves OOM baseline detection on hybrid hosts. | yes |
| D-4 | Should Order 01 run three-platform `mypy` (`linux`, `win32`, `darwin`) immediately instead of host-only `mypy`? | Yes: run `mypy --platform "$p"` for `linux`, `win32`, and `darwin` on `src/pubrun/reconcile` and `src/pubrun/tracker.py` | Run single-platform `mypy` in Order 01 and defer cross-platform typing to Order 05 | `sidecar.py` uses POSIX-specific `os.O_NOFOLLOW` / `os.link` and `tracker.py` uses `sys.platform == "linux"` guards; catching win32/darwin typing defects in Order 01 avoids rework across Orders 02-05. | yes |

### Step S6

- Checked: neither the `E-*`/`V-*` item sets nor `- Scope-Paths:` nor `- Item-Dependencies:` changed during Round 1. Swept the complete revised plan end-to-end across front matter, workflow history, both Mermaid diagrams, `E-01`..`E-05`, `## Project conventions discovered`, `## Findings`, `## Proposed changes`, `## Deferred / out of scope`, `## Required tests / validation`, `V-01`..`V-05`, and `## Approval and execution gate`. Verified `aw ipd lint --phase review-finalize --agent`, `aw check plans`, and `aw check reviews` pass cleanly with zero errors or warnings. No further pass is needed.

AW-REVIEW: DONE
