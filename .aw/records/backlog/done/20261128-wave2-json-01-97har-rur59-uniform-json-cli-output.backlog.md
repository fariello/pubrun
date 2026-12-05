---
id: 97har-rur59
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/97har-rur59.jsonl; use `aw show 97har-rur59`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Ensure all pubrun read commands (status, show, inspect, diff, methods, roots, res) emit strict RFC 8259 JSON with schema_version and pubrun_version on stdout while routing all warnings/notices to stderr, with consistent 0/1/2 exit codes.

## Summary

Standardize versioned --json / --jsonl output and deterministic exit codes across all pubrun read commands
