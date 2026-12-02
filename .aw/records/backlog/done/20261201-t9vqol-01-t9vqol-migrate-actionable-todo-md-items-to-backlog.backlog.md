- Id: t9vqol
- Status: done
- Graduated-To: t9vqol
- Set: t9vqol
- Work-Kind: chore
- Priority: medium
- Summary: Migrate 3 actionable TODO.md items to backlog and keep 2 Removed notes in TODO.md
- Short-Description: Migrate 3 actionable TODO.md items to backlog and keep 2 Removed notes in TODO.md

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md`, including requirement 12 (diagrams).

## Workflow history
- 2026-12-02 done (aw backlog): closed by aw agy run: IPD 3u16an executed (every IPD carrier is executed and this run executed .aw/records/plans/executed/20261201-t9vqol-01-3u16an-migrate-actionable-todo-md-items-to-backlog.ipd.md); evidence .aw/records/plans/executed/20261201-t9vqol-01-3u16an-migrate-actionable-todo-md-items-to-backlog.ipd.md
- 2026-12-02 graduated (aw set): Graduated via salvaged IPD 3u16an (Set t9vqol)
- 2026-12-01 created (aw backlog): Created per maintainer Option 1 resolution of OQ-01/OQ-02 in orchestrator plan 236ru9

Created per maintainer resolution (`Option 1`, 2026-12-01) of open questions `OQ-01` and `OQ-02` in orchestrator Implementation Plan Document (IPD) `236ru9` (Set `a1130-docs`). `AGENTS.md` deprecates `TODO.md` as a work surface and restricts it to durable notes only.

## Required actions

1. File a tracked backlog item under `.aw/records/backlog/` for each of the three actionable or deferred subsections currently in `TODO.md`:
   - Confirm prior Python Package Index (PyPI) releases (`0.1.1`-`1.3.0`) are yanked and the Zenodo Digital Object Identifier (DOI) is refreshed (`TODO.md#Release-time actions (maintainer checklist)`), unless the maintainer confirms those four verification steps are already complete.
   - Historical `CHANGELOG.md` em/en-dash cleanup (`TODO.md#Deferred ideas`).
   - Runs directory index for fast `pubrun status` (`TODO.md#Deferred ideas`).
2. Remove those three subsections and the emptied `Release-time actions (maintainer checklist)` and `Deferred ideas` headings from `TODO.md`.
3. Keep both `Removed from Roadmap` subsections in `TODO.md` as durable notes: `Determinism Tracking` (`[capture.determinism]`) and `summary.txt` Generation (`[logging].write_summary`). Update the opening sentence of `TODO.md` so it describes the file as durable notes rather than active work items.

## Acceptance criteria

- Each of the three actionable or deferred `TODO.md` subsections either has a conformant backlog record under `.aw/records/backlog/` or is confirmed already complete by the maintainer.
- `TODO.md` retains only the two `Removed from Roadmap` durable notes (`Determinism Tracking` and `summary.txt` Generation).
- Running `aw check backlog` and `aw attention --check` exits 0.
