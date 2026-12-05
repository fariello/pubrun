---
id: g2434y
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/g2434y.jsonl; use `aw show g2434y`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Observed while executing IPD 3tvesf (2026-11-22, git af36c85). Running 'python3 examples/verify_all.py' runs minimal-research-workflow/analysis.py, which writes Path("outputs") relative to the current directory (analysis.py line 165). verify_all runs it with the examples/ directory as cwd, so it creates examples/outputs/summary.json and examples/outputs/synthetic_data.csv. .gitignore line 66 ignores only examples/minimal-research-workflow/outputs/, so git status shows '?? examples/outputs/' after every verification run. Fix direction: resolve the output directory relative to analysis.py's own location, or run it with cwd set to its directory, or add the path to .gitignore.

## Summary

examples/verify_all.py leaves an untracked examples/outputs/ directory (gitignore covers only minimal-research-workflow/outputs/)
