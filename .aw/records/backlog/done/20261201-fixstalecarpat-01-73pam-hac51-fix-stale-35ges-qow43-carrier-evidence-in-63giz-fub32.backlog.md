---
id: 73pam-hac51
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/73pam-hac51.jsonl; use `aw show 73pam-hac51`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Orchestrator plan 63giz-fub32 (.aw/records/plans/pending/20261130-a1130-docs-00-63giz-fub32-remediate-documentation-drift-found-by-the-2026-11-30-docume.ipd.md) still references Carrier-Evidence: .aw/records/plans/pending/20261130-a1130-bugs-06-35ges-qow43-fix-cli-broken-pipe-exit-choice-errors-show-arguments-and-se.ipd.md in its Deferred / out of scope section. Plan 35ges-qow43 has already moved to .aw/records/plans/executed/, so pre-transition lint on 63giz-fub32 fails check.ipd-uncarried-obligation for deferred row 1, which will block orchestrator retirement until the path is updated to .aw/records/plans/executed/.

## Summary

Update stale pending Carrier-Evidence path for executed plan 35ges-qow43 in orchestrator 63giz-fub32
