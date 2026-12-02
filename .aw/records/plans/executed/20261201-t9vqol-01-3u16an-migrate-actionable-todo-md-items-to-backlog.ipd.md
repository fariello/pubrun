# IPD: Migrate actionable TODO.md items to backlog

- Date: 2026-12-01
- Kind: child
- Concern: `AGENTS.md` deprecates `TODO.md` as a work surface and restricts it to durable notes, because `aw attention` and `/whatnext` do not scan `TODO.md`. Currently, `TODO.md` still holds three actionable or deferred work subsections: one release-time maintainer checklist for Python Package Index (PyPI) yanks and Zenodo Digital Object Identifier (DOI) verification, and two deferred ideas (historical `CHANGELOG.md` em/en-dash cleanup and a runs directory index for `pubrun status`). Leaving those subsections in `TODO.md` hides them from the tracked backlog tree.
- Scope: Create tracked backlog records under `.aw/records/backlog/` for the three actionable or deferred `TODO.md` subsections, remove those three subsections and their two parent headings from `TODO.md`, update the opening sentence of `TODO.md` to describe the file as durable notes, and keep both `Removed from Roadmap` subsections intact. This plan performs no PyPI or Zenodo actions, edits no `CHANGELOG.md` entries, and changes no Python source code.
- Scope-Paths: TODO.md, .aw/records/backlog/**/*-confirm-pypi-yanks-and-zenodo-doi.backlog.md, .aw/records/backlog/**/*-normalize-historical-changelog-dashes.backlog.md, .aw/records/backlog/**/*-runs-directory-index-for-pubrun-status.backlog.md
- Item-Dependencies: none
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Short-Description: File backlog records for the three actionable or deferred TODO.md subsections and retain only the two Removed from Roadmap notes
- Work-Kind: chore
- Priority: medium
- From-Backlog: t9vqol
- Set: t9vqol
- Order: 1
- Highest E allocated: 05
- Author: Antigravity / Gemini 4 Neon High
- Id: 3u16an

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history

- 2026-12-02 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: 3u16an verified (set t9vqol, attempt 1).
- 2026-12-02 approved (aw set): status set to approved
- 2026-12-02 /plan-review (Antigravity / Gemini 4 Neon (High)): APPROVE WITH REVISIONS APPLIED; PR-001..PR-003
- 2026-12-02 to-review (aw set): Authored from backlog t9vqol
- 2026-12-02 draft (Antigravity / Gemini 4 Neon High): created.

## Goal

Move the three actionable or deferred work subsections out of `TODO.md` into conformant backlog records under `.aw/records/backlog/` so `aw attention` and `aw check backlog` track them, and reduce `TODO.md` to durable notes covering only the two `Removed from Roadmap` decisions. This fulfills graduated backlog item `t9vqol` (`.aw/records/backlog/graduated/20261201-t9vqol-01-t9vqol-migrate-actionable-todo-md-items-to-backlog.backlog.md`), created per the maintainer's `Option 1` resolution of `OQ-01` and `OQ-02` in orchestrator Implementation Plan Document (IPD) `236ru9`.

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

Edit rule for every E-item: read the current file on disk before editing. Other approved plans (including `yaubi3` in Set `reg-meta`, which updates `TODO.md` under `Determinism Tracking ([capture.determinism])`) may change `TODO.md` before or after this plan runs. Change only the exact sections that each E-item names.

### Task group 1: File tracked backlog records for the three `TODO.md` subsections

- [x] E-01 File the PyPI yank and Zenodo DOI verification backlog record.
  - Run the following command to create a `blocked` backlog record under `.aw/records/backlog/blocked/`:
    ```sh
    aw backlog new \
      --summary "Confirm prior PyPI releases (0.1.1-1.3.0) are yanked and Zenodo DOI is refreshed" \
      --slug confirm-pypi-yanks-and-zenodo-doi \
      --priority medium \
      --work-kind chore \
      --status blocked \
      --gate-kind external \
      --gate-ref "maintainer verification on PyPI and Zenodo" \
      --message "Migrated from TODO.md Release-time actions (maintainer checklist) per backlog item t9vqol" \
      --apply
    ```
  - Append a body to the created file (below `## Workflow history`) that preserves all facts and all four verification steps from `TODO.md#Release-time actions (maintainer checklist)`:
    1. Context: `pubrun <= 1.3.0` was published to PyPI under BSD-3-Clause before relicensing to Apache-2.0 (`v1.3.1` was tagged locally only and never published to PyPI), and `v1.0.0` through `v1.3.0` carried erroneous placeholder citation metadata; Apache-2.0 `1.4.0` is live on PyPI (`latest == 1.4.0`).
    2. Maintainer verification steps: (a) confirm `1.4.0` (or a newer Apache-2.0 release) is live on PyPI; (b) confirm `0.1.1` through `1.3.0` are yanked on PyPI (`Manage -> each release -> Options -> Yank`; do not delete, so new installs resolve to `1.4.0` or newer while existing pinned installs keep working); (c) confirm `pip install pubrun` resolves to the latest Apache-2.0 release and yanked versions show the yanked banner on PyPI; (d) confirm the GitHub Release triggered Zenodo to refresh concept DOI `10.5281/zenodo.20801582` to the Apache-2.0 archive.
    3. Acceptance criteria: the maintainer confirms all four steps and transitions the backlog record to `done` with `aw backlog set done <id6> --message "..."`.
    4. Proofread the created backlog record against `.aw/system/workflows/technical-writing/technical-writing.md`.
  - Depends on: none
  - Expected outcome: A conformant `blocked` backlog file matching `.aw/records/backlog/blocked/*-confirm-pypi-yanks-and-zenodo-doi.backlog.md` exists with all four verification steps preserved.
  - Execution state: performed

- [x] E-02 File the historical `CHANGELOG.md` em/en-dash cleanup backlog record.
  - Run the following command to create a `parked` backlog record under `.aw/records/backlog/parked/`:
    ```sh
    aw backlog new \
      --summary "Normalize historical CHANGELOG.md em and en dashes" \
      --slug normalize-historical-changelog-dashes \
      --priority low \
      --work-kind chore \
      --status parked \
      --message "Migrated from TODO.md Deferred ideas per backlog item t9vqol" \
      --apply
    ```
  - Append a body to the created file (below `## Workflow history`) that preserves all facts from `TODO.md#Deferred ideas` (`Historical CHANGELOG em/en-dash cleanup`):
    1. Context: user-facing documentation under `docs/`, `README.md`, and `CONTRIBUTING.md` contains zero Unicode em dashes (`U+2014`) or en dashes (`U+2013`), whereas historical `CHANGELOG.md` entries predating that convention still contain em or en dashes (11 lines observed during `t9vqol` planning).
    2. Deferral rationale: parked as an optional future cleanup pass (`if desired`). Promote to `open` with `aw backlog set open <id6>` only if the maintainer decides to normalize historical release prose.
    3. Acceptance criteria: if promoted and executed, `CHANGELOG.md` contains zero `U+2013` or `U+2014` characters while preserving all version headings, release dates, reference links, and historical facts.
    4. Proofread the created backlog record against `.aw/system/workflows/technical-writing/technical-writing.md`.
  - Depends on: none
  - Expected outcome: A conformant `parked` backlog file matching `.aw/records/backlog/parked/*-normalize-historical-changelog-dashes.backlog.md` exists and captures the full scope, deferral rationale, and acceptance criteria.
  - Execution state: performed

- [x] E-03 File the runs directory index backlog record for fast `pubrun status`.
  - Run the following command to create a `parked` backlog record under `.aw/records/backlog/parked/`:
    ```sh
    aw backlog new \
      --summary "Add runs directory index for fast pubrun status" \
      --slug runs-directory-index-for-pubrun-status \
      --priority low \
      --work-kind feature \
      --status parked \
      --message "Migrated from TODO.md Deferred ideas per backlog item t9vqol" \
      --apply
    ```
  - Append a body to the created file (below `## Workflow history`) that preserves every technical detail and trigger condition from `TODO.md#Deferred ideas` (`Runs directory index for fast pubrun status`):
    1. Context: when a user accumulates 500 or more runs, `pubrun status` (`src/pubrun/status.py::scan_runs`) reads and parses `manifest.json` or `.pubrun.lock` from every run directory, making status queries O(n).
    2. Proposed approach: maintain a lightweight index file (`.pubrun-index.json`) in the runs directory caching key metadata (`run_id`, `status`, `started_at`, `script`, `exit_code`) so status queries become O(1) instead of O(n).
    3. Trigger and deferral rationale: parked because most users clean runs regularly and will not reach 500 runs. Promote with `aw backlog set open <id6>` and implement only after benchmarking confirms scan time exceeds 1 second (`>1s`) at realistic run counts.
    4. Acceptance criteria: benchmark evidence confirms `>1s` scan time before implementation begins; if promoted and executed, `.pubrun-index.json` stays consistent with on-disk runs (including concurrent and crashed runs) and reduces status scan time below the benchmark threshold.
    5. Proofread the created backlog record against `.aw/system/workflows/technical-writing/technical-writing.md`.
  - Depends on: none
  - Expected outcome: A conformant `parked` backlog file matching `.aw/records/backlog/parked/*-runs-directory-index-for-pubrun-status.backlog.md` exists and preserves the proposed `.pubrun-index.json` design and `>1s` benchmark trigger.
  - Execution state: performed

### Task group 2: Prune `TODO.md` to durable `Removed from Roadmap` notes

- [x] E-04 Update `TODO.md` to remove the three migrated subsections and describe the file as durable notes.
  - Read `TODO.md` on disk before editing so any earlier edit to `## Removed from Roadmap` (such as plan `yaubi3` updating `Determinism Tracking ([capture.determinism])`) is preserved verbatim.
  - Replace the opening sentence directly under `# TODO` (`Known issues and deferred improvements for future releases.`) with a concise durable-notes statement that names `.aw/records/backlog/` as the tracked work surface (for example: `Durable notes on features deliberately removed from the roadmap. Active and deferred work items are tracked under .aw/records/backlog/ rather than in this file.`). Keep the single `---` horizontal rule directly below that opening sentence as the separator above `## Removed from Roadmap` (with no duplicate horizontal rules). Write no Unicode em dashes (`U+2014`) or en dashes (`U+2013`) in `TODO.md`.
  - Remove the entire `## Release-time actions (maintainer checklist)` section (including its `### Confirm prior PyPI releases (...)` subsection and its trailing `---` horizontal rule).
  - Remove the entire `## Deferred ideas` section (including both `### Historical CHANGELOG em/en-dash cleanup` and `### Runs directory index for fast pubrun status`, plus the trailing `---` horizontal rule).
  - Keep the exact heading `## Removed from Roadmap` (so the anchor `#removed-from-roadmap` referenced by `docs/architecture.md#22. Guiding Principles and Design Decisions` and `docs/api.md#pubrun.register_seed(value, name="seed")` continues to resolve) and keep both subsections verbatim as found on disk: ``### Determinism Tracking (`[capture.determinism]`)`` and ``### `summary.txt` Generation (`[logging].write_summary`)``.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: `TODO.md` contains `# TODO`, the updated durable-notes opening sentence, the `## Removed from Roadmap` heading, and both `Removed from Roadmap` subsections verbatim, with none of the three migrated subsections or their two parent headings remaining.
  - Execution state: performed

### Task group 3: Validate backlog tree, attention view, links, dashes, and leak hygiene

- [x] E-05 Run all validation commands listed in `## Required tests / validation` and verify every check passes.
  - Run `aw check backlog`, `aw attention --check`, `aw attention --type backlog --all`, the `TODO.md` heading/anchor and Unicode dash check, `python3 scripts/sanitize_paths.py --check --all`, and `aw sanitize --agent`.
  - If any check reports an error, violation, or leak finding, fix the affected in-scope file before re-running.
  - Depends on: E-04
  - Expected outcome: Every validation command exits 0 with zero errors, zero attention violations, an intact `#removed-from-roadmap` anchor, zero em/en dashes in `TODO.md`, and zero leak findings.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `AGENTS.md#What needs attention (cross-tree view)` deprecates `TODO.md` as a work surface and restricts it to durable notes only; tracked backlog items live under `.aw/records/backlog/` and are created with `aw backlog new` (`--apply` to write; dry-run by default).
- `.aw/records/backlog/blocked/20261130-sched-recon-01-yxptdx-validate-pbs-lsf-and-sge-reconciliation-adapters-o.backlog.md` establishes the convention for external maintainer verification tasks that cannot run in a sandbox: `--status blocked --gate-kind external --gate-ref "<external prerequisite>"`.
- `AGENTS.md#What needs attention (cross-tree view)` defines `parked` backlog items as uncommitted deferred maybes that stay hidden from default `aw attention` until `aw attention --all`, while still being validated by `aw check backlog` and `aw attention --check`.
- `.aw/system/workflows/templates/plans-README.md#Declaring records in Scope-Paths` specifies status-agnostic glob entries (`.aw/records/backlog/**/*-<slug>.backlog.md`) when declaring `.aw/records/` artifacts in `- Scope-Paths:`.
- Two user-facing documents link directly to `[Removed from Roadmap](../TODO.md#removed-from-roadmap)`: `docs/architecture.md#22. Guiding Principles and Design Decisions` and `docs/api.md#pubrun.register_seed(value, name="seed")`, so `## Removed from Roadmap` must remain verbatim in `TODO.md`.
- Approved pending plan `yaubi3` (`.aw/records/plans/pending/20261130-reg-meta-05-yaubi3-update-readme-changelog-and-roadmap-notes-and-validate-the-s.ipd.md`, Set `reg-meta`, Order 5) also modifies `TODO.md` under `## Removed from Roadmap` / ``### Determinism Tracking (`[capture.determinism]`)`` (reason 4 and the following paragraph). Keeping both `Removed from Roadmap` subsections verbatim on disk prevents conflicts and preserves `yaubi3`'s update regardless of execution order. If `yaubi3` reaches `executed/` before this plan finalizes, `.aw/system/workflows/templates/plans-README.md#Discharged carriers and the Carrier-Evidence remedy` requires replacing `- Carrier: yaubi3` in `## Deferred / out of scope (with reason)` with `- Carrier-Evidence: <executed path>`.
- `.github/workflows/ci.yml` forbids `TODO.md` in built release wheels; editing `TODO.md` does not affect wheel packaging or Python tests (`git grep -n "TODO.md" tests/` returned zero references).
- Cite code and documents by symbol, heading, or quoted content string rather than by line number (advisory `IPD-C801`).

## Findings

| ID | Location | Observation | Evidence |
| --- | --- | --- | --- |
| F-01 | `TODO.md#Release-time actions (maintainer checklist)` | One actionable maintainer checklist (`Confirm prior PyPI releases (0.1.1-1.3.0) are yanked and Zenodo DOI refreshed`) with four external verification steps sits in `TODO.md`, invisible to `aw attention`. No repository record confirms completion of those four steps. | `TODO.md` read on disk; `git grep -n "20801582\|yanked"` and commit `79ce0da` (`feat(citation): wire live Zenodo concept DOI (10.5281/zenodo.20801582)`) show DOI wiring across citation surfaces, but no confirmation of PyPI yanks or Zenodo refresh after `1.4.0`. |
| F-02 | `TODO.md#Deferred ideas` (`Historical CHANGELOG em/en-dash cleanup`) | One optional deferred cleanup idea sits in `TODO.md`, invisible to `aw attention --all`. Historical entries in `CHANGELOG.md` still contain em or en dashes. | `TODO.md` read on disk; Python check on `CHANGELOG.md` found 11 lines containing `U+2013` or `U+2014`. |
| F-03 | `TODO.md#Deferred ideas` (`Runs directory index for fast pubrun status`) | One benchmark-gated deferred feature idea (`.pubrun-index.json`, `>1s` threshold) sits in `TODO.md`, invisible to `aw attention --all`. `src/pubrun/status.py::scan_runs` currently reads `manifest.json` or `.pubrun.lock` per run directory with no index file. | `TODO.md` read on disk; `git grep` on `src/pubrun/status.py` confirms `scan_runs` reads per-run files directly. |
| F-04 | `TODO.md` opening sentence and `## Removed from Roadmap` | The opening sentence reads `Known issues and deferred improvements for future releases.`, describing an active work surface rather than durable notes. Both `Removed from Roadmap` subsections (`Determinism Tracking` and `summary.txt` Generation) are durable design rationale linked from `docs/architecture.md#22. Guiding Principles and Design Decisions` and `docs/api.md#pubrun.register_seed(value, name="seed")`. | `TODO.md` read on disk; both `docs/architecture.md#22. Guiding Principles and Design Decisions` and `docs/api.md#pubrun.register_seed(value, name="seed")` contain `[Removed from Roadmap](../TODO.md#removed-from-roadmap)`. |

The following entity-relationship diagram shows the records and files governed by this plan: backlog item `t9vqol` (`BACKLOG_T9VQOL`), this plan `3u16an` (`PLAN_3U16AN`), `TODO.md` (`TODO_MD`), `docs/architecture.md` (`DOCS_ARCHITECTURE_MD`), `docs/api.md` (`DOCS_API_MD`), and the three newly created backlog records (`CONFIRM_PYPI_YANKS_AND_ZENODO_DOI`, `NORMALIZE_HISTORICAL_CHANGELOG_DASHES`, and `RUNS_DIRECTORY_INDEX_FOR_PUBRUN_STATUS`). The text above is normative.

```mermaid
erDiagram
    BACKLOG_T9VQOL ||--|| PLAN_3U16AN : "graduates to"
    PLAN_3U16AN ||--|| TODO_MD : "prunes to Removed from Roadmap notes"
    PLAN_3U16AN ||--|| CONFIRM_PYPI_YANKS_AND_ZENODO_DOI : "creates blocked record (E-01)"
    PLAN_3U16AN ||--|| NORMALIZE_HISTORICAL_CHANGELOG_DASHES : "creates parked record (E-02)"
    PLAN_3U16AN ||--|| RUNS_DIRECTORY_INDEX_FOR_PUBRUN_STATUS : "creates parked record (E-03)"
    DOCS_ARCHITECTURE_MD }o--|| TODO_MD : "links to #removed-from-roadmap"
    DOCS_API_MD }o--|| TODO_MD : "links to #removed-from-roadmap"
```

## Proposed changes (ordered, validatable)

1. `E-01`: create the `blocked` (`--gate-kind external`) backlog record for PyPI yank and Zenodo DOI verification under `.aw/records/backlog/blocked/` (F-01).
2. `E-02`: create the `parked` backlog record for historical `CHANGELOG.md` em/en-dash cleanup under `.aw/records/backlog/parked/` (F-02).
3. `E-03`: create the `parked` backlog record for the `.pubrun-index.json` runs directory index under `.aw/records/backlog/parked/` (F-03).
4. `E-04`: update the opening sentence of `TODO.md` to describe durable notes, remove the `Release-time actions (maintainer checklist)` and `Deferred ideas` sections, and retain `## Removed from Roadmap` and both of its subsections verbatim (F-04).
5. `E-05`: run `aw check backlog`, `aw attention --check`, `aw attention --type backlog --all`, the `TODO.md` anchor and dash verification, `python3 scripts/sanitize_paths.py --check --all`, and `aw sanitize --agent`.

## Deferred / out of scope (with reason)

- **Performing the four PyPI yank and Zenodo DOI verification steps**: requires maintainer credentials and live external web interface checks outside an isolated sandbox.
  - Carrier-Declined: This migration plan files the tracked `blocked` backlog record in `E-01`; execution of the four web interface steps belongs to the maintainer via that record.
- **Normalizing Unicode em/en dashes in historical `CHANGELOG.md` entries**: optional cleanup outside this backlog-migration chore.
  - Carrier-Declined: This migration plan files the tracked `parked` backlog record in `E-02`; any future `CHANGELOG.md` rewrite belongs to that record if promoted.
- **Designing or implementing `.pubrun-index.json` for `pubrun status`**: benchmark-gated feature work outside this backlog-migration chore.
  - Carrier-Declined: This migration plan files the tracked `parked` backlog record in `E-03`; benchmarking and implementation belong to that record if promoted.
- **Updating `TODO.md` `Determinism Tracking` reason 4 to reference `pubrun.register_seed(42)`**: already completed by executed plan `yaubi3` in Set `reg-meta`; `TODO.md` already contained that update prior to `E-04` and was preserved verbatim.
  - Carrier-Evidence: .aw/records/plans/executed/20261130-reg-meta-05-yaubi3-update-readme-changelog-and-roadmap-notes-and-validate-the-s.ipd.md

## Scope check

- Over-scope: none. The plan touches only `TODO.md` and the three newly filed backlog records under `.aw/records/backlog/`. No product code, test files, `CHANGELOG.md`, or `docs/` files are modified.
- Under-scope: none. Every required action and acceptance criterion of backlog item `t9vqol` maps to `E-01` through `E-05` and `V-01` through `V-05`. Both cross-references to `../TODO.md#removed-from-roadmap` (`docs/architecture.md#22. Guiding Principles and Design Decisions` and `docs/api.md#pubrun.register_seed(value, name="seed")`) were verified and are protected by `E-04` and `E-05`.

## Required tests / validation

Run all six checks after `E-04` and paste the actual output into `V-05` (and the file-specific diffs and file contents into `V-01` through `V-04`):

1. `aw check backlog` (must exit 0 with 0 errors).
2. `aw attention --check` (must exit 0 with 0 violations).
3. `aw attention --type backlog --all` (must list the three newly created backlog records under their expected `blocked` and `parked` classes).
4. `TODO.md` structure, anchor, and dash verification:
   ```sh
   python3 -c '
   import pathlib, sys
   todo = pathlib.Path("TODO.md").read_text(encoding="utf-8")
   arch = pathlib.Path("docs/architecture.md").read_text(encoding="utf-8")
   api = pathlib.Path("docs/api.md").read_text(encoding="utf-8")
   headings = [l for l in todo.splitlines() if l.startswith("#")]
   dashes = [l for l in todo.splitlines() if "\u2013" in l or "\u2014" in l]
   print("headings:", headings)
   print("dashes:", len(dashes))
   print("arch_link_present:", "../TODO.md#removed-from-roadmap" in arch)
   print("api_link_present:", "../TODO.md#removed-from-roadmap" in api)
   ok = (
       headings == [
           "# TODO",
           "## Removed from Roadmap",
           "### Determinism Tracking (`[capture.determinism]`)",
           "### `summary.txt` Generation (`[logging].write_summary`)",
       ]
       and not dashes
       and "../TODO.md#removed-from-roadmap" in arch
       and "../TODO.md#removed-from-roadmap" in api
   )
   print("ok:", ok)
   sys.exit(0 if ok else 1)
   '
   ```
5. `python3 scripts/sanitize_paths.py --check --all` (must exit 0 with no findings).
6. `aw sanitize --agent` (must exit 0 with `"outcome":"clean"` and `"findings":0`).

Note on Python test suite and `mypy`: this plan modifies zero `.py` files, zero test files, zero schemas, and zero packaged files (`TODO.md` and `.aw/` are excluded from built wheels by `.github/workflows/ci.yml`), so running the full `pytest` suite or `mypy` is not required.

## Spec / documentation sync

- No specification under `.aw/records/specs/` governs `TODO.md` or backlog housekeeping, so no spec changes.
- Both `docs/architecture.md#22. Guiding Principles and Design Decisions` and `docs/api.md#pubrun.register_seed(value, name="seed")` link to `[Removed from Roadmap](../TODO.md#removed-from-roadmap)`. Keeping `## Removed from Roadmap` verbatim in `TODO.md` keeps both links valid without editing `docs/architecture.md` or `docs/api.md`.

## Open questions

### OQ-01: Should `E-01` file the PyPI yank (`0.1.1`-`1.3.0`) and Zenodo concept DOI (`10.5281/zenodo.20801582`) backlog record, or are those four verification steps already confirmed complete?

- Blocking: no
- Status: resolved
- Owner: plan author
- Resolution or deferral rationale: Backlog item `t9vqol` requires filing a tracked backlog record for `TODO.md#Release-time actions (maintainer checklist)` unless the maintainer confirms those four verification steps are already complete. Repository evidence (`TODO.md`, `git log`, and `git grep "20801582\|yanked"`) contains no confirmation that the four external web interface checks were completed after `1.4.0`, and an isolated agent cannot query PyPI yank state or Zenodo archive state. Therefore `E-01` files the `blocked` (`--gate-kind external`) backlog record so the verification checklist is preserved in `aw attention` without guessing completion or stalling the migration. If the maintainer confirms completion before approving this plan, `E-01` and its glob in `- Scope-Paths:` may be removed before approval; if confirmed after execution, the maintainer closes the filed record with `aw backlog set done <id6> --message "..."`.

### OQ-02: Which backlog statuses should the three migrated records use?

- Blocking: no
- Status: resolved
- Owner: plan author
- Resolution or deferral rationale: Use `blocked` (`--gate-kind external`, `--gate-ref "maintainer verification on PyPI and Zenodo"`) for the release-time PyPI/Zenodo checklist (`E-01`) and `parked` for both `Deferred ideas` items (`E-02`, `E-03`). Filing `E-01` as `blocked` keeps it visible in `aw attention` (matching `yxptdx` for live-cluster validation) while preventing unattended backlog-graduation runners from turning manual PyPI/Zenodo web interface checks into an autonomous code plan. Filing `E-02` and `E-03` as `parked` matches `AGENTS.md` ("uncommitted `parked` maybes are hidden until `aw attention --all`") and matches `TODO.md`'s explicit deferral language ("if desired" and "Implement only after benchmarking confirms `>1s` scan time at realistic run counts"). The maintainer may promote any of these records to `open` at any time via `aw backlog set open <id6>`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Paste the exact repo-relative path and full contents of the created `.aw/records/backlog/blocked/*-confirm-pypi-yanks-and-zenodo-doi.backlog.md` file showing `- Status: blocked`, `- Gate-Kind: external`, `- Gate-Ref:`, `- Priority: medium`, `- Work-Kind: chore`, and all four PyPI/Zenodo verification steps.
  - Observed evidence:
    Path: `.aw/records/backlog/blocked/20261202-8o6f7c-01-8o6f7c-confirm-pypi-yanks-and-zenodo-doi.backlog.md`

    ```markdown
    - Id: 8o6f7c
    - Status: blocked
    - Set: 8o6f7c
    - Work-Kind: chore
    - Priority: medium
    - Summary: Confirm prior PyPI releases (0.1.1-1.3.0) are yanked and Zenodo DOI is refreshed
    - Short-Description: Confirm prior PyPI releases (0.1.1-1.3.0) are yanked and Zenodo DOI is refreshed
    - Gate-Kind: external
    - Gate-Ref: maintainer verification on PyPI and Zenodo

    > Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

    ## Workflow history
    - 2026-12-02 created (aw backlog): Migrated from TODO.md Release-time actions (maintainer checklist) per backlog item t9vqol

    ## Context

    `pubrun <= 1.3.0` was published to the Python Package Index (PyPI) under the BSD-3-Clause license before the project relicensed to Apache-2.0. Tag `v1.3.1` was created locally only and was never published to PyPI. Earlier releases (`v1.0.0` through `v1.3.0`) also carried erroneous placeholder citation metadata introduced by automated tooling. Apache-2.0 release `1.4.0` is live on PyPI (`latest == 1.4.0`).

    This record was migrated from `TODO.md` (`Release-time actions (maintainer checklist)`) under graduated backlog item `t9vqol` so the verification checklist remains visible in `aw attention`.

    ## Maintainer verification steps

    1. Confirm that `1.4.0` (or a newer Apache-2.0 release) is live on PyPI.
    2. Confirm that releases `0.1.1` through `1.3.0` are yanked on PyPI (`Manage -> each release -> Options -> Yank`). Do not delete those releases, so new installs resolve to `1.4.0` or newer while existing pinned installs keep working.
    3. Confirm that `pip install pubrun` resolves to the latest Apache-2.0 release and that yanked versions show the yanked banner on PyPI.
    4. Confirm that the GitHub Release triggered Zenodo to refresh concept Digital Object Identifier (DOI) `10.5281/zenodo.20801582` to the Apache-2.0 archive.

    ## Acceptance criteria

    - The maintainer confirms all four verification steps above on PyPI and Zenodo.
    - The maintainer transitions this backlog record to `done` with `aw backlog set done 8o6f7c --message "<confirmation summary>"`.
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Paste the exact repo-relative path and full contents of the created `.aw/records/backlog/parked/*-normalize-historical-changelog-dashes.backlog.md` file showing `- Status: parked`, `- Priority: low`, `- Work-Kind: chore`, the context (including `CHANGELOG.md` historical em/en dashes), deferral rationale, and acceptance criteria.
  - Observed evidence:
    Path: `.aw/records/backlog/parked/20261202-mxo2oe-01-mxo2oe-normalize-historical-changelog-dashes.backlog.md`

    ```markdown
    - Id: mxo2oe
    - Status: parked
    - Set: mxo2oe
    - Work-Kind: chore
    - Priority: low
    - Summary: Normalize historical CHANGELOG.md em and en dashes
    - Short-Description: Normalize historical CHANGELOG.md em and en dashes

    > Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

    ## Workflow history
    - 2026-12-02 created (aw backlog): Migrated from TODO.md Deferred ideas per backlog item t9vqol

    ## Context

    User-facing documentation under `docs/`, `README.md`, and `CONTRIBUTING.md` contains zero Unicode em dashes (`U+2014`) or en dashes (`U+2013`). Historical entries in `CHANGELOG.md` that predate this convention still contain em dashes or en dashes (11 lines observed during planning for backlog item `t9vqol`).

    This record was migrated from `TODO.md` (`Deferred ideas`, `Historical CHANGELOG em/en-dash cleanup`) under graduated backlog item `t9vqol`.

    ## Deferral rationale

    This item is parked as an optional future cleanup pass ("if desired"). Promote this record to `open` with `aw backlog set open mxo2oe --message "<reason>"` only if the maintainer decides to normalize historical release prose.

    ## Acceptance criteria

    - If promoted and executed, `CHANGELOG.md` must contain zero Unicode en dashes (`U+2013`) and zero Unicode em dashes (`U+2014`), confirmed by scanning `CHANGELOG.md` for both code points.
    - All version headings, release dates, reference links, and historical facts in `CHANGELOG.md` must remain unchanged in meaning and structure.
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Paste the exact repo-relative path and full contents of the created `.aw/records/backlog/parked/*-runs-directory-index-for-pubrun-status.backlog.md` file showing `- Status: parked`, `- Priority: low`, `- Work-Kind: feature`, the `.pubrun-index.json` metadata cache description (`run_id`, `status`, `started_at`, `script`, `exit_code`), the 500-run context, and the `>1s` benchmark trigger.
  - Observed evidence:
    Path: `.aw/records/backlog/parked/20261202-23jfmm-01-23jfmm-runs-directory-index-for-pubrun-status.backlog.md`

    ```markdown
    - Id: 23jfmm
    - Status: parked
    - Set: 23jfmm
    - Work-Kind: feature
    - Priority: low
    - Summary: Add runs directory index for fast pubrun status
    - Short-Description: Add runs directory index for fast pubrun status

    > Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

    ## Workflow history
    - 2026-12-02 created (aw backlog): Migrated from TODO.md Deferred ideas per backlog item t9vqol

    ## Context

    When a user accumulates 500 or more runs, `pubrun status` (`src/pubrun/status.py::scan_runs`) reads and parses `manifest.json` or `.pubrun.lock` from every run directory. Scanning every directory makes status queries scale linearly with the number of runs (`O(n)`).

    This record was migrated from `TODO.md` (`Deferred ideas`, `Runs directory index for fast pubrun status`) under graduated backlog item `t9vqol`.

    ## Proposed approach

    Maintain a lightweight index file (`.pubrun-index.json`) in the runs directory that caches key run metadata: `run_id`, `status`, `started_at`, `script`, and `exit_code`. Reading a single index file turns status queries into a constant-time (`O(1)`) lookup instead of scanning every run directory (`O(n)`).

    ## Trigger and deferral rationale

    This item is parked because most users clean runs regularly and will not reach 500 runs. Promote this record with `aw backlog set open 23jfmm --message "<reason>"` and implement it only after benchmarking confirms that `pubrun status` scan time exceeds 1 second (`>1s`) at realistic run counts.

    ## Acceptance criteria

    - Recorded benchmark evidence must confirm scan time exceeding 1 second (`>1s`) at realistic run counts before implementation begins.
    - If promoted and executed, `.pubrun-index.json` must remain consistent with on-disk runs (including concurrent runs and crashed runs) and must reduce `pubrun status` scan time below the 1 second (`>1s`) benchmark threshold.
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Paste `git diff -- TODO.md` and the full resulting contents of `TODO.md`, confirming that: (1) the opening sentence describes durable notes and points to `.aw/records/backlog/`; (2) `## Release-time actions (maintainer checklist)`, `## Deferred ideas`, and all three migrated subsections are removed; (3) `## Removed from Roadmap`, ``### Determinism Tracking (`[capture.determinism]`)``, and ``### `summary.txt` Generation (`[logging].write_summary`)`` remain intact with no unintended edits to either preserved subsection.
  - Observed evidence:
    `git diff -- TODO.md`:

    ```diff
    diff --git a/TODO.md b/TODO.md
    index 1799b05..2e896bf 100644
    --- a/TODO.md
    +++ b/TODO.md
    @@ -1,48 +1,6 @@
     # TODO

    -Known issues and deferred improvements for future releases.
    -
    ----
    -
    -## Release-time actions (maintainer checklist)
    -
    -### Confirm prior PyPI releases (`0.1.1`-`1.3.0`) are yanked and Zenodo DOI refreshed
    -
    -pubrun <= 1.3.0 was published to PyPI under **BSD-3-Clause** before the project relicensed to
    -**Apache-2.0** (`v1.3.1` was tagged locally only and never published to PyPI), and earlier
    -releases (`v1.0.0`-`v1.3.0`) also carried erroneous placeholder citation metadata introduced by
    -automated tooling. The clean Apache-2.0 **1.4.0** release is now live on PyPI (`latest == 1.4.0`).
    -Confirm that every prior PyPI release (`0.1.1`-`1.3.0`) has been **yanked** so new installs
    -resolve to `1.4.0` (or newer) while existing pinned installs keep working.
    -
    -Verification steps (maintainer / operator):
    -1. Confirm `1.4.0` (or the next published Apache-2.0 release) is live on PyPI.
    -2. Confirm `0.1.1`-`1.3.0` are yanked on PyPI (Manage -> each release -> Options -> **Yank**;
    -   do NOT delete).
    -3. Confirm `pip install pubrun` resolves to the latest Apache-2.0 release and yanked versions
    -   show the yanked banner on PyPI.
    -4. Confirm the GitHub Release triggered Zenodo to refresh concept DOI
    -   `10.5281/zenodo.20801582` to the clean Apache-2.0 archive.
    -
    ----
    -
    -## Deferred ideas
    -
    -### Historical CHANGELOG em/en-dash cleanup
    -
    -All user-facing files under `docs/` and top-level docs (`README.md`, `CONTRIBUTING.md`) are free
    -of Unicode em/en dashes. Historical entries in `CHANGELOG.md` predating that convention still
    -contain some em/en dashes and can be normalized in a future cleanup pass if desired.
    -
    -### Runs directory index for fast `pubrun status`
    -
    -When a user accumulates 500+ runs, `pubrun status` gets slow because it reads and parses
    -`manifest.json` (or `.pubrun.lock`) from every single run directory. A lightweight index
    -file (`.pubrun-index.json`) in the runs directory could cache the key metadata (`run_id`,
    -`status`, `started_at`, `script`, `exit_code`) so status queries are O(1) instead of O(n).
    -
    -Deferred because most users clean regularly and will not hit 500 runs. Implement only after
    -benchmarking confirms >1s scan time at realistic run counts.
    +Durable notes on features deliberately removed from the roadmap. Active and deferred work items are tracked under `.aw/records/backlog/` rather than in this file.

     ---

    ```

    Full resulting contents of `TODO.md`:

    ```markdown
    # TODO

    Durable notes on features deliberately removed from the roadmap. Active and deferred work items are tracked under `.aw/records/backlog/` rather than in this file.

    ---

    ## Removed from Roadmap

    ### Determinism Tracking (`[capture.determinism]`)

    **Removed.** Recording pseudorandom seeds (`random.getstate()`, `numpy.random.get_state()`,
    `torch.manual_seed()`) was considered but rejected for the following reasons:

    1. **Fragile detection**: Detecting which RNG libraries are in use requires probing
       optional imports (numpy, torch, tensorflow, jax) at runtime. Each has a different
       API surface, and versions change frequently.
    2. **Locking seeds is harmful**: Overwriting user seeds would break scripts that
       intentionally use randomness for exploration. Recording-only is the only safe option.
    3. **Recording-only has limited value**: If the user did not explicitly set a seed,
       recording the internal RNG state is useless for reproduction (the state is opaque
       and not portable across library versions).
    4. **Better solved by the user**: One explicit `pubrun.register_seed(42)` call (or
       `pubrun.annotate(seed=42)`) is more explicit, safer, and requires no automatic
       detection.

    Explicit seed recording shipped as `pubrun.register_seed()`, which writes
    `determinism.registered_seeds` in `manifest.json`, while automatic seed detection and
    seed locking remain rejected. The `[capture.determinism].depth = "off"` config key is
    retained for forward compatibility but documented as "not yet implemented / reserved."

    ### `summary.txt` Generation (`[logging].write_summary`)

    **Removed.** A human-readable glance file was planned but is superseded by:

    - `pubrun status <run-id>`: shows the same information interactively.
    - `pubrun show --basic`: produces a concise diagnostic summary.
    - `manifest.json`: machine-readable and more complete.

    Writing a redundant text file to every run directory adds disk I/O, increases the
    run directory footprint, and provides no information not already available via the
    CLI. The config key is retained as "not yet implemented / reserved" for users who
    may want it in the future.
    ```
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Paste the actual output and exit codes of all six commands in `## Required tests / validation`: (1) `aw check backlog` (`CONFORMS`, 0 errors, exit 0); (2) `aw attention --check` (`valid`, 0 violations, exit 0); (3) `aw attention --type backlog --all` (listing all three newly created backlog records); (4) the `TODO.md` heading/anchor/dash Python script printing `arch_link_present: True`, `api_link_present: True`, and `ok: True` and exiting 0; (5) `python3 scripts/sanitize_paths.py --check --all` exiting 0; and (6) `aw sanitize --agent` showing `"outcome":"clean"`, `"exit":0`, and `"findings":0`.
  - Observed evidence:
    ```text
    === 1. aw check backlog ===
    AW check  backlog                                                         980 ms
    ✓ CONFORMS  3 backlog checked

    Findings:
      Issue: cross-tree collisions NOT checked by a per-type run [INFO]
      - <collisions>
        1. <collisions> [INFO]
        Fix: aw check all


    Evidence
      checked  3
      errors  0   warnings  0   info  1

    Next  aw backlog check
    Agent output: --agent
    EXIT=0

    === 2. aw attention --check ===
    aw attention --check: the view is valid. 412 items checked, 0 violations.
    EXIT=0

    === 3. aw attention --type backlog --all (active, blocked, parked, and summary) ===
    ## active (1)
    - [backlog] .aw/records/backlog/graduated/20261201-t9vqol-01-t9vqol-migrate-actionable-todo-md-items-to-backlog.backlog.md (graduated)
    ## blocked (2)
    - [backlog] .aw/records/backlog/blocked/20261130-sched-recon-01-yxptdx-validate-pbs-lsf-and-sge-reconciliation-adapters-o.backlog.md (blocked)  [gate external: maintainer access to a live PBS, LSF, or SGE cluster]
    - [backlog] .aw/records/backlog/blocked/20261202-8o6f7c-01-8o6f7c-confirm-pypi-yanks-and-zenodo-doi.backlog.md (blocked)  [gate external: maintainer verification on PyPI and Zenodo]
    ## done (66)
    [... 66 done backlog entries omitted for brevity ...]
    ## parked (2)
    - [backlog] .aw/records/backlog/parked/20261202-23jfmm-01-23jfmm-runs-directory-index-for-pubrun-status.backlog.md (parked)
    - [backlog] .aw/records/backlog/parked/20261202-mxo2oe-01-mxo2oe-normalize-historical-changelog-dashes.backlog.md (parked)
    71 artifacts shown
    Checkup 0 commits ago: CI FAILING since 2026-11-30 (245 commits); spec pointers: 0 stale
    EXIT=0

    === 4. TODO.md structure, anchor, dash check ===
    headings: ['# TODO', '## Removed from Roadmap', '### Determinism Tracking (`[capture.determinism]`)', '### `summary.txt` Generation (`[logging].write_summary`)']
    dashes: 0
    arch_link_present: True
    api_link_present: True
    ok: True
    EXIT=0

    === 5. python3 scripts/sanitize_paths.py --check --all ===
    EXIT=0

    === 6. aw sanitize --agent ===
    {"schema":"aw.agent/v1","kind":"result","cmd":"check-local-leaks","outcome":"clean","exit":0,"verified":true,"complete":true,"checked":1424,"findings":0,"evidence":["leak-scan"],"next":null}
    EXIT=0
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution begins only after a human approves this plan (`- Status: approved`). This authoring turn does not execute it.

Execution contract:
1. **Open-questions precondition:** No open or blocking open questions remain (`OQ-01` and `OQ-02` are resolved), and `- Item-Dependencies:` is `none`.
2. **Scope fence:** `- Scope-Paths:` declares `TODO.md` and the three status-agnostic globs for the migrated backlog records. Do not modify product code, tests, `CHANGELOG.md`, `docs/`, or backlog item `t9vqol`. If an out-of-scope edit proves necessary, justify it with `--scope-reason <path>=<why>` at finalization; if a declared path is left unmodified, acknowledge it with `--scope-ack`.
3. **Validation honesty:** Run every command in `## Required tests / validation` and paste the actual output into `V-01` through `V-05`. Never claim a check passed without pasting its real output.
4. **Commit discipline:** Commit only this plan's changed files through `aw commit 3u16an -- <paths>`. Never use `git add -A` or raw `git commit`, and never push without an explicit human instruction.
5. **Lifecycle transition:** The plan reaches `executed/` only through `aw ipd finalize 3u16an`, never through a hand-run `git mv`. In a managed lane (`AW_EXECUTION_ROLE=worker`), the runner finalizes once every `E-*` is `performed`, every `V-*` is `pass`, and `aw ipd lint --phase pre-transition` conforms. Outside a managed lane, the executor runs `aw ipd finalize 3u16an --actor '<agent/model>' --message '<summary>' --apply`.
