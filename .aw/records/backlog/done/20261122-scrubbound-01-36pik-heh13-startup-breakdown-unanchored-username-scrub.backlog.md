---
id: 36pik-heh13
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/36pik-heh13.jsonl; use `aw show 36pik-heh13`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Summary

benchmarks/startup_breakdown.py::_scrub_substrings uses unanchored str.replace of the username, so a short username (e.g. ed, pub) corrupts <redacted> markers and schema strings; port the boundary-safe scrub from benchmarks/harness.py (82bot-joz78 BUG-20)
