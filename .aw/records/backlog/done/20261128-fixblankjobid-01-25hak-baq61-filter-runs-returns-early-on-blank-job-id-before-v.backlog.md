---
id: 25hak-baq61
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/25hak-baq61.jsonl; use `aw show 25hak-baq61`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

In src/pubrun/status.py::filter_runs, when job_id is a blank or whitespace-only string, the function returns [] at step 0 before validating status_filter (--status), not_status_filter (--not-status), and older_than (--older-than). Passing e.g. pubrun status --job '' -s bogus_status silently returns 0 matches instead of failing closed with ValueError. Move blank job_id short-circuiting after all input validators.

## Summary

filter_runs returns early on blank job_id before validating --status, --not-status, and --older-than
