- Id: mxo2oe
- Status: done
- Set: mxo2oe
- Work-Kind: chore
- Priority: low
- Summary: Normalize historical CHANGELOG.md em and en dashes
- Short-Description: Normalize historical CHANGELOG.md em and en dashes

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-12-03 done (aw set): Replaced all 10 em dashes and 1 en dash in CHANGELOG.md (lines 299-407) with ASCII hyphens; verified zero U+2013 and U+2014 code points remain.
- 2026-12-03 open (aw set): Maintainer requested normalizing the remaining 11 historical CHANGELOG.md em/en dashes with ASCII hyphens.
- 2026-12-02 created (aw backlog): Migrated from TODO.md Deferred ideas per backlog item t9vqol

## Context

User-facing documentation under `docs/`, `README.md`, and `CONTRIBUTING.md` contains zero Unicode em dashes (`U+2014`) or en dashes (`U+2013`). Historical entries in `CHANGELOG.md` that predate this convention still contain em dashes or en dashes (11 lines observed during planning for backlog item `t9vqol`).

This record was migrated from `TODO.md` (`Deferred ideas`, `Historical CHANGELOG em/en-dash cleanup`) under graduated backlog item `t9vqol`.

## Deferral rationale

This item is parked as an optional future cleanup pass ("if desired"). Promote this record to `open` with `aw backlog set open mxo2oe --message "<reason>"` only if the maintainer decides to normalize historical release prose.

## Acceptance criteria

- If promoted and executed, `CHANGELOG.md` must contain zero Unicode en dashes (`U+2013`) and zero Unicode em dashes (`U+2014`), confirmed by scanning `CHANGELOG.md` for both code points.
- All version headings, release dates, reference links, and historical facts in `CHANGELOG.md` must remain unchanged in meaning and structure.
