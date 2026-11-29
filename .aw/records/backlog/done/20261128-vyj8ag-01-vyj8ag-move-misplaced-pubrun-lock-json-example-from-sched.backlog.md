- Id: vyj8ag
- Status: done
- Graduated-To: vyj8ag
- Set: vyj8ag
- Work-Kind: bug
- Priority: low
- Summary: Move misplaced .pubrun.lock JSON example from ## scheduler (optional) back under ## Lock File (.pubrun.lock) in docs/manifest.md
- Short-Description: Move misplaced .pubrun.lock JSON example from ## scheduler (optional) back under ## Lock File (.pubrun.lock) in docs/manifest.md
- Blocks-Release: next

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-29 done (aw backlog): closed by aw agy run: IPD 4lqi6v executed (every IPD carrier is executed and this run executed .aw/records/plans/executed/20261128-vyj8ag-01-4lqi6v-move-misplaced-pubrun-lock-json-example-back-under-lock-file.ipd.md); evidence .aw/records/plans/executed/20261128-vyj8ag-01-4lqi6v-move-misplaced-pubrun-lock-json-example-back-under-lock-file.ipd.md
- 2026-11-29 graduated (aw backlog): graduated by run run-20261129T024631Z-1061621: 4lqi6v
- 2026-11-29 created (aw backlog): Move misplaced .pubrun.lock JSON example from ## scheduler (optional) back under ## Lock File (.pubrun.lock) in docs/manifest.md

In `docs/manifest.md`, commit `9eaeb824` inserted the `## scheduler (optional)` section between the field table of `## Lock File (.pubrun.lock)` and its `**Example:**` JavaScript Object Notation (JSON) block (`pid`, `started_at_utc`, `script`, `run_id`, `hostname`, `git_commit`, `cwd`, `argv`, `sys_argv`, `import_mode`, `import_selected_by`). Move that `.pubrun.lock` example back under `## Lock File (.pubrun.lock)` and add a dedicated `scheduler` example (or remove the misplaced example from `## scheduler (optional)`).
