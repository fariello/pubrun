---
id: 71row-foq69
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/71row-foq69.jsonl; use `aw show 71row-foq69`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Add ranked crash diagnostic rules (OOM, GPU OOM, ENOSPC/EDQUOT, timeout, signal abort, network iowait) and --last-failed selector to pubrun inspect (and compact banner in pubrun show) rather than adding a duplicate diagnose verb; extend pubrun diff with phase timing, data_files, contention, and --git-diff deltas.

## Summary

Fold crash root-cause diagnostics (OOM, GPU OOM, ENOSPC, iowait, signals) and --last-failed into pubrun inspect, plus diff regression extensions
