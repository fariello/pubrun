---
id: 36dus-pew66
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/36dus-pew66.jsonl; use `aw show 36dus-pew66`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Summary

print_report renders literal 'None' in the Host line when host.os_version is missing (src/pubrun/report/diagnostics.py print_report uses host.get('os_version') unguarded)
