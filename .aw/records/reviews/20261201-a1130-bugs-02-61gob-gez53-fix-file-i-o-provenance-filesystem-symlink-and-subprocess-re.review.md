---
subject: 61gob-gez53
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/61gob-gez53.jsonl; use aw show 61gob-gez53; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 61gob-gez53

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-02-61gob-gez53-fix-file-i-o-provenance-filesystem-symlink-and-subprocess-re.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` requirements 1 through 12 and `.aw/system/workflows/plan-review/steps/p-proofread.md`.
- Found: line 18 carried legacy `.agents/workflows/` fallback boilerplate; key acronyms (`I/O`, `EOF`, `POSIX`, `CI`, `OS`) were unexpanded on first prose use; line 124 recommended dotted `module.function` citations instead of `path::Symbol`; `E-01` Change 4 cited `Run._finalize_state` instead of `Run._rollback_owned_hooks`; and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-001`, `PR-005`).

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Line 18 | Included legacy `.agents/workflows/` fallback path parenthetical | Clean technical-writing standard pointer | Remove unnecessary boilerplate (`PR-005`) |
| `## Goal`, `E-01`..`E-06`, `## Project conventions`, `## Findings` | Unexpanded `I/O`, `EOF`, `POSIX`, `CI`, `OS`; dotted `module.function` citations; cited `Run._finalize_state` step 4 instead of `Run._rollback_owned_hooks` | Expanded acronyms on first prose use; standardized key citations to `path::Symbol`; corrected `Run._rollback_owned_hooks` citation | `p-proofread.md` Section 11.1, R1 accuracy, and technical writing Req 1 (`PR-001`, `PR-005`) |
| `E-01`, `V-01` | Omitted threading `observation_time`, disabling streaming on `"at_finalization"`, using `finalization_lock`, skipping `level == "none"`, `if is_finalization:` guard, and asserting `not fh.closed` | Added all six requirements explicitly | Prevents overwriting `"at_finalization"`, lethal-signal deadlock, and startup-rollback misuse (`PR-001`) |
| `E-04`, `V-04` | Called `os.path.realpath(path)` unconditionally inside POSIX loop, omitted `//` normalization on `resolved`, omitted `real.mkdir()` in test | Guarded `os.path.realpath` on `os.name == "posix"`, preserved `//` normalization, noted truthful `filesystem.py` docstring update, and added `real.mkdir()` | Prevents breaking `test_macos_case_insensitive_mount_prefix_preserves_casing` on Windows CI (`PR-002`) |
| `E-05` | Iterated `cls._records` directly and omitted `argv` list copy and `isinstance(..., dict)` guard on `capture_state` | Iterates `list(cls._records)` under `finalization_lock(cls._lock, 0.25)` and copies `capture_state` dict and `argv` list | Safer lock-free fallback and snapshot isolation (`PR-003`) |
| `E-06`, `## Required tests / validation`, `V-02`, `V-04`, `V-06` | Omitted `mypy --python-version 3.10`, `docs/manifest.md` dash check, `<N>` re-derivation, and post-push 3-OS CI-matrix note; pinned test names as binding bars in `V-02`/`V-04` | Added `mypy --python-version 3.10`, added-line dash check, `<N>` re-derivation, and CI-matrix note; rewrote `V-02`/`V-04` around pinned behaviors with non-binding test-name pointers | `r2-executability.md`, `.github/workflows/ci.yml:260`, and `AGENTS.md` (`PR-004`) |
| `## Approval and execution gate` (clause 5) | Did not explicitly forbid hand-rolled `git mv` | Added explicit `Never hand-roll git mv to executed/.` | Plan Review S7 execution contract (`PR-005`) |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Checked: `.aw/records/plans/pending/20261130-a1130-bugs-02-61gob-gez53-fix-file-i-o-provenance-filesystem-symlink-and-subprocess-re.ipd.md` front matter, `E-01`..`E-06`, `- Scope-Paths:` (7 paths), and Set `a1130-bugs` orchestrator `37vip-xuh26`.
1. Yes. Changes `manifest.json` `data_files.*.access_observations` shape for text-mode `pubrun.open()` (`bytes_read`/`bytes_written` become `null` and `chars_read`/`chars_written` are added), changes `data_files` recording for unclosed handles (`observation_time: "at_finalization"`), changes POSIX `filesystem.<label>.mount_point` symlink resolution (`docs/manifest.md`), and changes `SubprocessSpy.get_records()` from returning the live list to a snapshot copy.
2. No. Does not touch code guarding private data, commits, worktree isolation, merges to main, or sandbox policy.
3. Yes. Declares 6 E-items (`IPD-Z603` advisory, documented with `- Size assessment: exception`) across 4 task groups spanning 4 core capture/tracker modules (`file_io.py`, `tracker.py`, `filesystem.py`, `subprocesses.py`), 2 test files, and `docs/manifest.md`.
4. Yes. `- Scope-Paths:` lists all 7 files (`src/pubrun/capture/file_io.py`, `src/pubrun/tracker.py`, `src/pubrun/capture/filesystem.py`, `src/pubrun/capture/subprocesses.py`, `tests/test_file_io_provenance.py`, `tests/test_capture_engine_bugs.py`, `docs/manifest.md`).
5. Yes. Unbounded locking on `_data_files_lock` in `finalize_open_proxies` can deadlock lethal-signal finalization, calling `os.path.realpath` on Windows when monkeypatching `sys.platform = "darwin"` breaks Windows CI across all Python versions, and overwriting `observation_time` breaks manifest provenance accuracy.

AW-TIER: complex

### Step R1

- Checked: `src/pubrun/capture/file_io.py` (`finalize_pending_registrations` lines 3073-3135, `ProvenanceFileProxy` lines 3165-3896), `src/pubrun/tracker.py` (`Run._rollback_owned_hooks` step 4 lines 2110-2116), `src/pubrun/capture/filesystem.py` (docstring lines 1-15, `_longest_prefix_fstype`, `_classify_path_linux` lines 209-231, `get_filesystem` lines 307-355), `src/pubrun/capture/subprocesses.py` (`SubprocessSpy`, `_complete_record`, `get_records` lines 792-795, `finalize_all`), `src/pubrun/capture/signals.py:148,151` (lock inventory), `schemas/manifest.schema.json:2864-2921` (`observation_time` enum and open-object `access_observations`), `docs/manifest.md:450,533,536`, `tests/test_file_io_provenance.py`, `tests/test_capture_engine_bugs.py:853-876`, `tests/test_env_capture.py:50`, `tests/test_capture.py`, and `tests/test_hook_ownership_rollback.py`.
- Found: `E-01` Change 4 cited `Run._finalize_state` teardown step 4, whereas step 4 is actually in `src/pubrun/tracker.py::Run._rollback_owned_hooks` (lines 2110-2116, guarded by `if is_finalization:`) (`PR-001`). All other referenced symbols, schema definitions, doc rows, and test classes/methods resolve and match.

### Step R2

- Checked: `aw ipd lint --phase author --agent` (clean, 1 `IPD-Z603` info advisory for 6 E-items, documented in `- Size assessment: exception`), 1:1 E/V bijection (`E-01`..`E-06` <-> `V-01`..`V-06`, `Highest E allocated: 06`), `- Scope-Paths:` (7 paths), `- Item-Dependencies: none`, live-artifact/test-name convention, CI `typecheck` commands, and S7 execution contract.
- Found: `E-06`/`V-06` omitted `mypy --python-version 3.10` (`.github/workflows/ci.yml:260`), a mechanical zero-em/en-dash check on added lines of `docs/manifest.md`, `<N>` re-derivation on `mypy` outputs, and the post-push 3-OS CI-matrix note; `V-02` and `V-04` pinned test function names as binding bars; and gate clause 5 omitted an explicit prohibition on hand-rolled `git mv` (`PR-004`, `PR-005`).

### Step R3

- Checked: security and privacy across `E-01`..`E-06` (full form).
- Verified: `finalize_open_proxies` never closes user file handles and uses `weakref.WeakSet` so closed proxies are garbage-collected without leaking handles or memory; `_register_provenance` continues to route errors through `format_safe_error_detail`; `os.path.realpath` runs only on already-touched run paths and only on `os.name == "posix"`; and `SubprocessSpy.get_records` returns snapshot copies without exposing internal mutable state.

### Step R4

- Checked: Engineering Rubric (A correctness/data integrity, C architecture/operability, D anti-regression/domain invariants, E testing/verification, F KISS/UX, right-sizing/conceptual density, and spec/documentation sync).
- Found: `observation_time` hardcoding, un-invalidated streaming fast path, and missing `finalization_lock` / `is_finalization` / `level != "none"` guards in `E-01` (`PR-001`); Windows CI breakage from unguarded `os.path.realpath` in `E-04` (`PR-002`); lock-free fallback list copy and `argv` list copy in `E-05` (`PR-003`); and `mypy --python-version 3.10` / docs dash check / CI-matrix note in `E-06`/`V-06` (`PR-004`). All fixed in place. `docs/manifest.md` sync is complete and `schemas/manifest.schema.json` already allows open-object `access_observations` and `"at_finalization"` in `observation_time`.

### Step R5

- Checked: all eight reviewer personas (`QA/QC`, `Testing and regression`, `UI/UX`, `Architect`, `Software engineer`, `Power user`, `Novice`, `Stakeholder`) per `.aw/system/workflows/release-review/00-run-protocol.md#Review mindset: the eight reviewer personas`.
- Findings surfaced across personas: Software Engineer and Architect caught the `_register_provenance`/`_apply_checked_hash_result` `"at_close"` hardcoding, open `"wb"` `stream_ready` override, and missing `finalization_lock` on `_data_files_lock` (`PR-001`); Testing/Regression and QA/QC caught the Windows CI breakage on `test_macos_case_insensitive_mount_prefix_preserves_casing` when `os.path.realpath` runs on `os.name == "nt"` (`PR-002`), the lock-free snapshot details in `SubprocessSpy.get_records` (`PR-003`), and missing `mypy --python-version 3.10` / dash check (`PR-004`).

### Step R6

- Checked: decomposition and splitting against `IPD-Z603` (6 E-items, 7 `Scope-Paths`, 4 task groups).
- Assessed: `61gob-gez53` is already Order 02 of Set `a1130-bugs` (orchestrator `37vip-xuh26`). E-01..E-03 all operate on `ProvenanceFileProxy` (`file_io.py`) sharing `tests/test_file_io_provenance.py`, E-04 and E-05 are single-function capture-engine fixes tested in `tests/test_capture_engine_bugs.py`, and E-06 is the child's validation run. Each E-item addresses one concern executable in one focused pass; `- Size assessment: exception` with `- Cohesion rationale:` is justified. No split is recommended.

### Step R7

- Checked: Set `a1130-bugs` orchestrator `.aw/records/plans/pending/20261130-a1130-bugs-00-37vip-xuh26-fix-verified-correctness-bugs-found-by-the-2026-11-30-bugs-a.ipd.md` (child table row 02, completion criteria row 2, cross-IPD validation shared-file partitions for `src/pubrun/tracker.py` with `69wuq-teb39` — disjoint methods `_finalize_state` vs `_rollback_owned_hooks` — and `docs/manifest.md`, and Order 08 `43qis-fus22` dependency `executed:61gob-gez53`).
- Verified: `61gob-gez53` aligns cleanly with `37vip-xuh26` and sibling plans with zero interface, scope-partition, or ordering conflicts.

### Step S5

- Checked: `## Open questions` (`None.`), `## Deferred / out of scope (with reason)` (both entries carry explicit `- Carrier-Declined:` declarations), and findings `PR-001`..`PR-005` (all Low Remediation Risk and fixed in place). Zero blocking open questions or human decisions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | HIGH | IN-SCOPE | `r4-engineering.md` A Correctness & C Operability / `r1-references.md` / `r5-personas.md` | `.aw/records/plans/pending/20261130-a1130-bugs-02-61gob-gez53-fix-file-i-o-provenance-filesystem-symlink-and-subprocess-re.ipd.md:54-65` (`E-01` Changes 1, 3, 4) vs `src/pubrun/capture/file_io.py:3497-3519,3621-3875`, `src/pubrun/capture/signals.py:148`, `src/pubrun/tracker.py:2110-2116` | `E-01` had four defects: (1) `_register_provenance`, `_populate_hash_fields`, and `_apply_checked_hash_result` hardcode `observation_time = "at_close"` (or `"during_stream"` when `stream_ready` is true), so `"at_finalization"` would be overwritten and open `"wb"` handles could hit `stream_ready`; (2) `finalize_open_proxies` omitted `finalization_lock(lock, 0.25)` on `_data_files_lock` (required by `signals.py:148`), skipping `level == "none"`, and `try/except` around `fileno()`/`from_fd()`; (3) Change 4 cited `Run._finalize_state` step 4 instead of `Run._rollback_owned_hooks` (which runs on both finalization and startup rollback and requires `if is_finalization:`); and (4) the open-at-finalization test did not assert `not fh.closed`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01` Changes 1, 3, and 4, `## Findings`, `## Proposed changes`, and `V-01` to thread `observation_time: str = "at_close"` through all branches, call `_invalidate_stream()` on `"at_finalization"`, snapshot `_live_file_proxies` under `finalization_lock(lock, 0.25)`, skip `level == "none"` and guard `fileno()`/`from_fd()`, cite `src/pubrun/tracker.py::Run._rollback_owned_hooks` under `if is_finalization:`, and assert `not fh.closed` (recommendation strength: `very strong`). |
| PR-002 | HIGH | IN-SCOPE | `r4-engineering.md` A Correctness & D Anti-regression / Cross-platform Windows CI | `.aw/records/plans/pending/20261130-a1130-bugs-02-61gob-gez53-fix-file-i-o-provenance-filesystem-symlink-and-subprocess-re.ipd.md:92-99` (`E-04` Changes 1-2) vs `src/pubrun/capture/filesystem.py:209-225,340-350`, `tests/test_capture_engine_bugs.py:861-876` | Calling `os.path.realpath(path)` unconditionally inside `get_filesystem`'s POSIX loop breaks `test_macos_case_insensitive_mount_prefix_preserves_casing` on Windows CI (`os.name == "nt"`), where `ntpath.realpath("/volumes/datadrive/runs/1")` produces `"C:\\volumes\\datadrive\\runs\\1"` and fails POSIX prefix matching against `"/Volumes/DataDrive"`. In addition, `_classify_path_linux` must preserve leading-`//` normalization on `resolved`, `filesystem.py`'s docstring needs a truthful note on `realpath`, and the test should explicitly call `real.mkdir()`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-04` Changes 1-2, `## Proposed changes`, and `V-04` to guard `os.path.realpath(path)` on `os.name == "posix"`, collapse leading `//` on `resolved` inside `_classify_path_linux`, note updating `filesystem.py`'s module docstring truthfully, and add `real.mkdir()` to the test (recommendation strength: `very strong`). |
| PR-003 | MEDIUM | IN-SCOPE | `r4-engineering.md` A Correctness & C Operability | `.aw/records/plans/pending/20261130-a1130-bugs-02-61gob-gez53-fix-file-i-o-provenance-filesystem-symlink-and-subprocess-re.ipd.md:101-108` (`E-05` Change 1) vs `src/pubrun/capture/subprocesses.py:421-427,792-795` | Iterating `cls._records` directly during `finalization_lock`'s lock-free fallback can race concurrent appends, and sharing the `argv` list or coercing non-dict `capture_state` to `{}` leaves mutable state shared or altered. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-05` Change 1 and `## Proposed changes` to iterate `list(cls._records)` under `finalization_lock(cls._lock, 0.25)` and copy each record dict, `capture_state` dict (when `isinstance(..., dict)`), and `argv` list (when `isinstance(..., list)`) (recommendation strength: `strong`). |
| PR-004 | MEDIUM | UNDER-SCOPE | `r2-executability.md` / `r4-engineering.md` E Testing / `AGENTS.md` | `.aw/records/plans/pending/20261130-a1130-bugs-02-61gob-gez53-fix-file-i-o-provenance-filesystem-symlink-and-subprocess-re.ipd.md:112-116,160,176-205` (`E-06`, `## Required tests / validation`, `V-02`, `V-04`, `V-06`) vs `.github/workflows/ci.yml:259-260`, `AGENTS.md#Matrix-validation discipline` | `E-06`/`V-06` omitted `mypy --python-version 3.10`, a zero-em/en-dash check on added lines of `docs/manifest.md`, `<N>` re-derivation on `mypy` output, and the post-push 3-OS CI-matrix confirmation note; `V-02` and `V-04` treated existing test names as binding bars instead of pinned behaviors re-derived at execution time. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `mypy --python-version 3.10`, a portable Python em/en-dash check on added lines of `docs/manifest.md`, `<N>` re-derivation, and the post-push 3-OS CI-matrix note to `E-06`, `## Required tests / validation`, and `V-06`; and rewrote `V-02` and `V-04` around pinned behaviors with non-binding test-name pointers (recommendation strength: `very strong`). |
| PR-005 | LOW | IN-SCOPE | `p-proofread.md` / `technical-writing.md` Reqs 1, 11 / `s7-finalize.md` | `.aw/records/plans/pending/20261130-a1130-bugs-02-61gob-gez53-fix-file-i-o-provenance-filesystem-symlink-and-subprocess-re.ipd.md:18,30,120,124,216` | Line 18 carried legacy `.agents/workflows/` fallback boilerplate; `I/O`, `EOF`, `POSIX`, `CI`, and `OS` were unexpanded at first prose use; line 124 recommended dotted `module.function` instead of `path::Symbol`; and gate clause 5 did not explicitly forbid hand-rolled `git mv` to `executed/`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Cleaned line 18, expanded key acronyms on first prose use, updated line 124 and key citations to `path::Symbol`, and added explicit prohibition of hand-rolled `git mv` to gate clause 5 (recommendation strength: `strong`). |

### Step S6

- Checked: Round 1 made no additions or removals of `E-*`/`V-*` items and no changes to `- Scope-Paths:` or `- Item-Dependencies:`. Re-read the complete revised plan and confirmed zero stale wording (`Run._finalize_state` step 4, unguarded `os.path.realpath`, legacy `.agents/workflows/` boilerplate, missing `mypy --python-version 3.10`) and zero new questions or ambiguities. Ready to finalize (`Step S7`).

AW-REVIEW: DONE
