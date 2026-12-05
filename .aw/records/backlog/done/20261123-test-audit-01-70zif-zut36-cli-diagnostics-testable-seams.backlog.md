---
id: 70zif-zut36
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/70zif-zut36.jsonl; use `aw show 70zif-zut36`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Deferred from /assess-testing (Set test-audit, T-18) due to Medium-High Remediation Risk on complexity and functionality: src/pubrun/__main__.py:main (~878 lines) mutates global sys.argv, NO_COLOR, and status._DISPLAY_UTC inline, and src/pubrun/report/diagnostics.py:print_report / print_resources_report write to sys.stdout and call sys.exit(1) directly. Safe behavioral coverage is executed first by 21suv-sav16.

## Summary

Refactor monolithic CLI main() and diagnostics print_* into injectable testable seams (deferred from /assess-testing T-18)
