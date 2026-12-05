---
id: 40ped-zim47
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/40ped-zim47.jsonl; use `aw show 40ped-zim47`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

In `docs/manifest.md`, commit `9eaeb824` inserted the `## scheduler (optional)` section between the field table of `## Lock File (.pubrun.lock)` and its `**Example:**` JavaScript Object Notation (JSON) block (`pid`, `started_at_utc`, `script`, `run_id`, `hostname`, `git_commit`, `cwd`, `argv`, `sys_argv`, `import_mode`, `import_selected_by`). Move that `.pubrun.lock` example back under `## Lock File (.pubrun.lock)` and add a dedicated `scheduler` example (or remove the misplaced example from `## scheduler (optional)`).

## Summary

Move misplaced .pubrun.lock JSON example from ## scheduler (optional) back under ## Lock File (.pubrun.lock) in docs/manifest.md
