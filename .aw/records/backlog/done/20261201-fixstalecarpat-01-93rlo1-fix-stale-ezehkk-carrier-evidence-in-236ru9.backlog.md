---
id: 93rlo1
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/93rlo1.jsonl; use `aw show 93rlo1`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Orchestrator plan 236ru9 (.aw/records/plans/pending/20261130-a1130-docs-00-236ru9-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md) still references Carrier-Evidence: .aw/records/plans/pending/20261130-a1130-bugs-06-ezehkk-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md in its Deferred / out of scope section. Plan ezehkk has already moved to .aw/records/plans/executed/, so pre-transition lint on 236ru9 fails check.ipd-uncarried-obligation for deferred row 1, which will block orchestrator retirement until the path is updated to .aw/records/plans/executed/.

## Summary

Update stale pending Carrier-Evidence path for executed plan ezehkk in orchestrator 236ru9
