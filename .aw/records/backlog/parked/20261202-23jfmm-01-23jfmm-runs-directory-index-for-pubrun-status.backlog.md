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
