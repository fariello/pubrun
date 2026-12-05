---
subject: 94wej-gim89
subject_type: ipd
---
<!-- aw-managed: review metadata lives in .aw/records/meta/94wej-gim89.jsonl; use aw show 94wej-gim89; agents read .aw/AGENT_QUICKSTART.md -->
# Review findings: ipd 94wej-gim89

## Round 1

### Step P

- Checked: `.aw/records/plans/pending/20261128-a1128-memres-03-94wej-gim89-bound-bundle-export-event-lines-dir-walk-and-tui-archives.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` (including requirement 12 diagrams) and Check P structural preservation constraints.
- Verified: active voice, consistent terminology, valid Mermaid `flowchart LR` matching the four bounded-memory/atomic-archive items, and no unresolved ambiguities.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| (none) | — | — | No proofreading-only prose rewrites required; substantive fixes recorded in Findings. |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

1. No: `BundleExportOptions` gains optional backwards-compatible keyword parameters; `pubrun.report()` preserves normal-sized dict summaries and bounds oversized (> 8 KiB) payloads; no CLI flag, config key, or manifest schema changes.
2. No: does not touch private-data guards, commit helpers, worktree isolation, merges to main, or the sandbox.
3. Moderate: 5 execution items across 2 task groups touching 5 production modules and 3 test modules.
4. Yes: `- Scope-Paths:` explicitly lists all 8 target files.
5. Yes: a mistake in bundle export size caps, directory fingerprint ordering/truncation, or atomic zip replacement could corrupt bundles, alter deterministic fingerprints, or leave partial archives.

### Step R1

- Checked: `src/pubrun/bundle/export.py` (`_DEFAULT_MAX_LOG_BYTES`, `_DEFAULT_MAX_UNCOMPRESSED_BYTES`, `BundleExportOptions`, `_read_allowlisted_regular_file`, `export_bundle`), `src/pubrun/core.py` (`report`), `src/pubrun/report/diagnostics.py` (`read_resource_series`, `_scan_events_summary`), `src/pubrun/capture/dir_fingerprint.py` (`_walk_directory_bounded`, `_sort_key_surrogate`, `list(it)`), and `src/pubrun/tui/widgets/actions.py` (`ActionsPanel.archive_selected_run`).
- Verified: every cited file, symbol, and unbounded-allocation/non-atomic-write defect exists as described in the plan.

### Step R2

- Checked: structural preflight (`aw ipd lint --phase author --agent` exited 0), `E-*`/`V-*` 1:1 bijection, `- Scope-Paths:`, `- Item-Dependencies:`, `## Deferred / out of scope (with reason)` carriers, `## Approval and execution gate` execution contract, and post-revision `aw ipd lint --phase review-finalize --agent` (exited 0 after fixing PR-002).

### Step R3

- Checked: security and privacy lens across `export.py`, `core.py`, `diagnostics.py`, `dir_fingerprint.py`, and `actions.py`. Bounding uncompressed bundle sizes, event line reads, and directory scans directly hardens against memory-exhaustion DoS; atomic zip replacement prevents partial/corrupt archive artifacts.

### Step R4

- Checked: correctness, deterministic ordering preservation in `_walk_directory_bounded`, atomic write semantics, anti-regression invariants, behavioral test requirements (no code-pinning), right-sizing (each `E-*` item is cohesive and focused), and `## Spec / documentation sync` (N/A substantiated).

### Step S5

- Checked: open questions (`None.`), escalation rules, and carrier rules. Both findings were Low-risk and fixed in place; zero open questions remain.

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-001 | MEDIUM | UNDER-SCOPE | R2 / Plan Executability (G) | `.aw/records/plans/pending/20261128-a1128-memres-03-94wej-gim89-bound-bundle-export-event-lines-dir-walk-and-tui-archives.ipd.md:157` (`## Approval and execution gate`) | Execution gate instructed a hand-rolled move to `.aw/records/plans/executed/` instead of conditional runner/executor `aw ipd finalize` ownership, and omitted the hard-MUST honesty rule (paste actual runner output), never-push rule, resolved blocking open questions precondition, and `--scope-reason`/`--scope-ack` fence wording. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced the gate paragraph with the full conforming execution contract (recommendation strength: `very strong`). |
| PR-002 | HIGH | IN-SCOPE | R2 / Structural Lint (`check.ipd-uncarried-obligation`) | `.aw/records/plans/pending/20261128-a1128-memres-03-94wej-gim89-bound-bundle-export-event-lines-dir-walk-and-tui-archives.ipd.md:100-102` (`## Deferred / out of scope (with reason)`) | The three deferred rows named sibling plans/orchestrator in prose without structured `- Carrier: <id6>` sub-bullets, failing `check.ipd-uncarried-obligation` at `review-finalize`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added `- Carrier: 35jin-qah63`, `- Carrier: 77cuv-sah50`, and `- Carrier: 72miz-xif46` sub-bullets; `aw ipd lint --phase review-finalize --agent` exits 0 (`clean`) (recommendation strength: `very strong`). |


## Round 2

### Step P

- Checked: `.aw/records/plans/pending/20261128-a1128-memres-03-94wej-gim89-bound-bundle-export-event-lines-dir-walk-and-tui-archives.ipd.md` against `.aw/system/workflows/technical-writing/technical-writing.md` (including requirement 12 diagrams) and Check P structural preservation constraints.
- Verified: expanded acronyms on first use (`JSON Lines (JSONL)`, `Terminal User Interface (TUI)`, `JavaScript Object Notation (JSON)`), updated the Mermaid `flowchart LR` diagram to stay consistent with all revised execution steps (`print_report()`, Pass 1/Pass 4 bounds, reverse-heap top-k, 1-based deadline checks, and `finally:` unlink), active voice throughout, and no unresolved ambiguities.

### Proofreading

#### Changes
| Location | Old text summary | New text summary | Reason |
|---|---|---|---|
| Goal & Mermaid flowchart (`94wej-gim89:29-37`) | Used unexpanded `TUI`, `JSONL`, and `JSON` acronyms; diagram omitted `print_report()`, Pass 1/Pass 4 bounds, and 1-based deadline checks. | Expanded `JSON Lines (JSONL)`, `Terminal User Interface (TUI)`, and `JavaScript Object Notation (JSON)` on first use and updated Mermaid nodes to match the revised checklist. | Technical writing standard (acronym expansion and requirement 12 diagram consistency; `PR-010`). |

#### Issues
| ID | Location | Ambiguity | Information needed | Recommended answer | Recommendation strength |
|---|---|---|---|---|---|

### Step T

- Tier: `complex` (upgraded from `standard`).
1. Minimal public-surface change: `BundleExportOptions` gains optional backwards-compatible keyword fields (`max_events_bytes`, `max_uncompressed_bytes`), and `pubrun.report()` bounds `> 8 KiB` dict summaries in `events.jsonl`.
2. No: does not touch private-data guards, commit helpers, worktree isolation, merges to main, or the sandbox.
3. Cross-cutting: touches 5 production modules across 5 subsystems (`bundle`, `core`, `report`, `capture`, `tui/widgets`) and 5 test modules (10 files total), with active pending cross-Set overlaps on 4 of the 5 production modules.
4. Yes: `- Scope-Paths:` explicitly lists all 10 target files.
5. Yes: defects in bundle export bounds, `pubrun.report()` serialization, directory fingerprint heap ordering/`time.monotonic()` call count, or atomic zip replacement could corrupt bundles/archives or break existing tests (`test_explicit_api.py`, `test_dir_fingerprint.py`, `test_bundle_export.py`).

### Step R1

- Checked: `src/pubrun/bundle/export.py` (`BundleExportOptions`, `_read_allowlisted_regular_file`, `_CollectedRun`, `export_bundle` Pass 1–6), `src/pubrun/core.py` (`report`), `src/pubrun/report/diagnostics.py` (`read_resource_series`, `print_report` lines 995–1044, `_scan_events_summary`), `src/pubrun/capture/dir_fingerprint.py` (`_sort_key_surrogate`, `_walk_directory_bounded`), `src/pubrun/tui/widgets/actions.py` (imports lines 1–16 and `ActionsPanel.archive_selected_run` lines 482–531), `tests/test_bundle_export.py`, `tests/test_explicit_api.py`, `tests/test_reports.py`, `tests/test_dir_fingerprint.py`, `tests/test_tui_widgets.py`, and `.aw/records/plans/pending/20261128-a1128-memres-00-72miz-xif46-*.ipd.md`.
- Verified: uncovered a third unbounded `events.jsonl` reader in `diagnostics.py::print_report()` (`PR-003`), missing `os`/`uuid` imports in `actions.py` (`PR-007`), a nonexistent `MEM-11` decisions path (`PR-009`), and existing test contracts pinning `"max_log_bytes"` (`test_bundle_export.py:603`), `Path` -> `str` summary coercion (`test_explicit_api.py:637-672`), and exact 4-call `time.monotonic()` trace (`test_dir_fingerprint.py:390-409`).

### Step R2

- Checked: pre-review `aw ipd lint --phase author --agent` (exited 0), `E-*`/`V-*` 1:1 bijection, explicit test file placement in `- Scope-Paths:` and `E-05`/`V-02`/`V-05`, runtime-demonstration `code path:` citations in `V-01`..`V-04`, repaired Round 1 review record header (`- Subject-Type: ipd` fixing `REV-M102`), and post-revision `aw ipd lint --phase review-finalize --agent`.

### Step R3

- Checked: security and privacy lens across `export.py` (Pass 1 raw-byte cap + Pass 3/4 cumulative cap + non-log metadata caps preventing OOM before archive assembly), `core.py` (bounding both payload bytes and individual key string lengths in `events.jsonl` summaries), `diagnostics.py` (bounded binary `readline` with remainder draining across all three `events.jsonl` readers), `dir_fingerprint.py` (bounded `O(k)` memory + periodic `max_seconds` deadline), and `actions.py` (atomic temp-file write + `BaseException`-safe cleanup preserving sibling symlink/confinement/`ELOOP` guards).

### Step R4

- Checked: correctness, edge cases (`heapq` reverse-order wrapper for `bytes`/`DirEntry`, `k = 1` at `remaining <= 0` and `max_depth == 0`, 1-based `scanned_in_dir % 256 == 0` preserving `_slow_sample_clock`, keeping `json.loads(content)` on `<= 8 KiB` `core.report()` dicts to preserve `default=str` parity, `_CollectedRun` mutability and type-safe clearing, `ZipFile` close before Windows `os.replace`), and behavioral regression testing without code-pinning.

### Step R5

- Checked through Software Engineer, Operator, Security/Red-Teamer, and QA Engineer lenses: caught Pass 1 multi-run OOM gap (`PR-006`), oversized-key bypass in `core.report()` (`PR-005`), `print_report()` unbounded `events.jsonl` loop (`PR-003`), `os.DirEntry` unorderable tie-break and `_slow_sample_clock` regression (`PR-004`), and missing `os`/`uuid` imports in `actions.py` (`PR-007`).

### Step R6

- Checked: cohesion and right-sizing (`5` focused `E-*` items across `2` task groups, `1:1` mapped to `V-01`..`V-05`); splitting further would fragment cohesive memory-bounding tasks across `MEM-08`..`MEM-10`.

### Step R7

- Checked: cross-Set pending plans touching the same 5 production modules (`51roj-mit87`, `10gah-mar92`, `76joj-xun68` on `export.py`; `30duh-qaz42`, `86rav-dew58`, `53yep-dov19` on `diagnostics.py`; `50daq-yum47` on `dir_fingerprint.py`; `54ves-jes61`, `66jeq-rop67` on `actions.py`) and orchestrator `72miz-xif46` child table. Added explicit preservation and rebase instructions in `## Project conventions discovered (Step 0)` and `E-01`..`E-04` (`PR-008`).

### Step S5

- Checked: all 8 Round 2 findings (`PR-003`..`PR-010`) have Low Remediation Risk and are fully grounded in repository source/tests; zero blocking open questions remain.

### Decisions

| ID | Question | Chosen | Alternatives considered | Basis | Reversible |
|---|---|---|---|---|---|
| D-01 | Should `E-02` also bound `diagnostics.py::print_report()` alongside `read_resource_series()` and `_scan_events_summary()`? | Route all three `events.jsonl` readers through one shared `_iter_bounded_event_lines()` binary `readline` helper (`PR-003`). | Leave `print_report()` unbounded or open a separate plan for the same file. | Leaving `print_report()` unbounded leaves `pubrun show` text mode exposed to the exact `MEM-09` defect in the same module. | yes |
| D-02 | How should `core.report()` handle `<= 8 KiB` vs `> 8 KiB` dict summaries? | Retain `json.loads(content)` for `<= 8 KiB` dicts and skip it on `> 8 KiB` dicts while capping emitted key strings to 120 chars (`PR-005`). | Pass `sanitized` directly without `json.loads(content)` or leave keys uncapped. | Preserves `tests/test_explicit_api.py:637-672` (`Path` -> `str` via `default=str`) while preventing huge dict keys from defeating the 8 KiB cap. | yes |
| D-03 | How should `_walk_directory_bounded()` maintain top-k ordering, edge-case bounds, and `max_seconds` checks? | Use a reverse-order `(key_bytes, seq)` heap wrapper, `k = 1` floor for `remaining <= 0` or `max_depth == 0`, and a 1-based `scanned_in_dir % 256 == 0` deadline check (`PR-004`). | Raw `(bytes, DirEntry)` heap tuples or 0-based `idx % 256 == 0` deadline check. | Prevents `TypeError` on `DirEntry` tie-breaks, preserves `dir_max_entries`/`dir_max_depth` triggers, and preserves `tests/test_dir_fingerprint.py:390-409` (`_slow_sample_clock`). | yes |
| D-04 | Where should `export_bundle()` enforce `max_uncompressed_bytes`, and how should `_read_allowlisted_regular_file` name limits? | Parameterize `limit_name`, enforce Pass 1 raw/metadata caps, and re-check total member bytes after Pass 4 (`PR-006`). | Check only Pass 3 `members` or hardcode one error string for all files. | Prevents Pass 1 OOM across large multi-run inputs, guarantees archive fits `verify_bundle()`'s 256 MiB default, and preserves `tests/test_bundle_export.py:603` (`match="max_log_bytes"`). | yes |
| D-05 | Where should new `E-02` behavioral tests live and which existing suites should `V-02`/`V-05` run? | Place new tests in `tests/test_explicit_api.py` and `tests/test_reports.py`, add both to `- Scope-Paths:`, and run `tests/test_structured_read_builders.py` (`PR-009`). | Put unrelated report/diagnostics tests in `tests/test_bundle_export.py` or leave `V-02` vague. | Keeps tests beside sibling subsystem tests and removes vague `V-02` wording while exercising existing structured-read builders. | yes |

### Findings

| ID | Severity | Scope | Area | Evidence | Finding | Remediation Risk | Decision | Resolution |
|---|---|---|---|---|---|---|---|---|
| PR-003 | HIGH | UNDER-SCOPE | R1 / R4 / Diagnostics | `src/pubrun/report/diagnostics.py:995-1044` (`print_report`) | `E-02` bounded `read_resource_series()` and `_scan_events_summary()` but missed `print_report()`'s duplicate inline `for raw_line in ef:` loop over `events.jsonl`, leaving `pubrun show` text mode unbounded on oversized JSONL lines. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-02`, `Proposed changes`, `E-05`, and `V-02` to route all three readers (`read_resource_series`, `print_report`, `_scan_events_summary`) through one shared bounded binary `readline` helper (recommendation strength: `very strong`). |
| PR-004 | HIGH | IN-SCOPE | R4 / Capture / Tests | `src/pubrun/capture/dir_fingerprint.py:267-294`, `tests/test_dir_fingerprint.py:390-409` | `E-03` did not address three concrete failure modes: (1) Python's `heapq` is a min-heap, `bytes` cannot be negated, and `os.DirEntry` is not orderable; (2) `k` must floor at `1` when `remaining <= 0` or `child_depth > config.max_depth` (`max_depth == 0`) to preserve truncation triggers; (3) checking `time.monotonic()` on entry 0 breaks `test_dir_max_seconds_timeout_aborts_as_over_budget` (`_slow_sample_clock`, which counts 4 calls for a 2-entry walk). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Specified a reverse-order `(key_bytes, seq)` wrapper, explicit `k = 1` floor for `remaining <= 0` and `max_depth == 0`, and a 1-based `scanned_in_dir % 256 == 0` deadline check in `E-03`, `Proposed changes`, `E-05`, and `V-03` (recommendation strength: `very strong`). |
| PR-005 | HIGH | IN-SCOPE | R4 / Core / Tests | `src/pubrun/core.py:1143-1147`, `tests/test_explicit_api.py:637-672` | `E-02` suggested skipping `json.loads(content)` on `<= 8 KiB` dicts, which breaks `test_report_sanitizes_non_finite_floats_and_non_json_types` because `sanitized` still holds `Path` objects only stringified by `json.dumps(..., default=str)`; additionally, unbounded key strings in `keys[:20]` on the `> 8 KiB` summary allowed huge keys to defeat the 8 KiB cap. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-02`, `Proposed changes`, `E-05`, and `V-02` to keep `json.loads(content)` for `<= 8 KiB` dicts, skip it only on `> 8 KiB` dicts, and cap each emitted key string to 120 chars (recommendation strength: `very strong`). |
| PR-006 | MEDIUM | IN-SCOPE | R3 / R4 / Bundle Export | `src/pubrun/bundle/export.py:303-325`, `453-485`, `519-605`, `823-843`; `tests/test_bundle_export.py:603` | `E-01` left four gaps: (1) Pass 1 read non-log metadata files and accumulated all runs without enforcing `max_uncompressed_bytes` before Pass 3; (2) Pass 4 appended `bundle_manifest.json`/`ro-crate-metadata.json` after Pass 3 without re-checking total uncompressed bytes; (3) changing `_read_allowlisted_regular_file` error text without parameterizing `limit_name` risked breaking `test_bundle_export.py:603` (`match="max_log_bytes"`); (4) `BundleExportOptions` int validation needed explicit `not isinstance(val, int) or isinstance(val, bool) or val < 0`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-01`, `Proposed changes`, `E-05`, and `V-01` to enforce Pass 1 raw/metadata caps, Pass 4 post-metadata re-check, parameterized `limit_name`, strict non-negative `int` validation, and type-safe `_CollectedRun` buffer clearing (recommendation strength: `very strong`). |
| PR-007 | MEDIUM | IN-SCOPE | R1 / R4 / TUI | `src/pubrun/tui/widgets/actions.py:1-16`, `482-531` | `actions.py` does not currently import `os` or `uuid`, and `archive_selected_run()` catches `Exception` (not `BaseException`); `E-04` needed to explicitly call out the missing imports, closing `ZipFile` before Windows `os.replace()`, and guarding cleanup with `replaced = False` in `finally:`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Updated `E-04`, `Proposed changes`, and `V-04` to require `import os` / `import uuid`, closing `ZipFile` prior to `os.replace`, and `replaced = False` + `finally:` unlink covering both `Exception` and `BaseException` (recommendation strength: `very strong`). |
| PR-008 | MEDIUM | IN-SCOPE | R7 / Cross-Plan | `.aw/records/plans/pending/` (`51roj-mit87`, `10gah-mar92`, `76joj-xun68`, `30duh-qaz42`, `86rav-dew58`, `53yep-dov19`, `50daq-yum47`, `54ves-jes61`, `66jeq-rop67`) | Four of the five production modules have active pending cross-Set plans modifying the exact same functions (`archive_selected_run` in `54ves-jes61`/`66jeq-rop67`, `_walk_directory_bounded` in `50daq-yum47`, `read_resource_series`/`print_report` in `30duh-qaz42`/`86rav-dew58`/`53yep-dov19`, `export_bundle` in `51roj-mit87`/`10gah-mar92`), with no preservation instructions in `94wej-gim89`. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Added cross-Set preservation instructions in `## Project conventions discovered (Step 0)` and `E-01`..`E-04` so already-landed sibling guards are preserved during execution (recommendation strength: `very strong`). |
| PR-009 | MEDIUM | IN-SCOPE | R1 / R2 / Lint & Validation | `94wej-gim89:7,107,133-155`, `94wej-gim89.review.md:1-4` | Four hygiene/executability defects: (1) line 107 cited nonexistent `.aw/workflow-artifacts/assess-memory-resources/20261128-230700/decisions.md`; (2) `E-05`/`V-02` left test file placement for `core.report()`/`diagnostics.py` vague and omitted `tests/test_explicit_api.py`, `tests/test_reports.py`, and `tests/test_structured_read_builders.py`; (3) `V-01`..`V-04` lacked `code path:` citations; (4) Round 1 review record used `- Subject-Type: plan` instead of `ipd` (`REV-M102`). | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Replaced broken `MEM-11` path with orchestrator `72miz-xif46`, added `tests/test_explicit_api.py` and `tests/test_reports.py` to `- Scope-Paths:` and `E-05`/`V-02`/`V-05`, added `tests/test_structured_read_builders.py` to validation commands, added `code path:` citations to `V-01`..`V-04`, and repaired the review header to `- Subject-Type: ipd` (recommendation strength: `very strong`). |
| PR-010 | LOW | IN-SCOPE | Step P / Technical Writing | `94wej-gim89:29-37` | `TUI`, `JSONL`, and `JSON` were used without first-use expansion, and the Mermaid diagram did not reflect `print_report()`, Pass 1/Pass 4 bounds, reverse-heap top-k, or 1-based deadline checks. | C:Low; U:Low; S:Low; F:Low; Overall:Low | FIXED | Expanded acronyms on first use and updated the Mermaid `flowchart LR` to match every revised checklist item (recommendation strength: `strong`). |
