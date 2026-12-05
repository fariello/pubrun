---
id: 67vuc-jek67
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/67vuc-jek67.jsonl; use `aw show 67vuc-jek67`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Add dedicated pubrun exec subcommand (keeping pubrun run for Python import-mode override) recording manifest, executable identity, tree RSS/CPU, --input/--output registration, PUBRUN_PARENT_RUN_ID double-tracking guard, and TTY-safe signal forwarding (avoiding start_new_session=True on interactive TTYs).

## Summary

Add pubrun exec wrapper for arbitrary non-Python executables (Rust, C++, R, DuckDB, containers)
