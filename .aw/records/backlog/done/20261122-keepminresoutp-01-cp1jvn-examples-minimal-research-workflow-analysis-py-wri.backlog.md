---
id: cp1jvn
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/cp1jvn.jsonl; use `aw show cp1jvn`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Summary

examples/minimal-research-workflow/analysis.py writes an untracked outputs/ directory into the current working directory (the repo root when run via examples/verify_all.py) and never removes it
