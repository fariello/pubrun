---
id: 94jec-bof76
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/94jec-bof76.jsonl; use `aw show 94jec-bof76`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Run._write_lock_file in src/pubrun/tracker.py writes a redacted sys_argv list (from sys.argv) into .pubrun.lock, but the Lock File table and JSON example in docs/manifest.md omit sys_argv.

## Summary

Document sys_argv in the Lock File section of docs/manifest.md
