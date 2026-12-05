---
id: 84raz-yiw71
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/84raz-yiw71.jsonl; use `aw show 84raz-yiw71`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Summary

Audit lock ordering for lethal-signal finalization: the SIGTERM/SIGHUP shim finalizes on the main thread (taking _run_lock and _write_lock) while the interrupted code may hold any pubrun lock; get_records() was one such deadlock (fixed in 94e504a), others may exist
