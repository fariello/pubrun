---
id: 96ceb-tij99
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/96ceb-tij99.jsonl; use `aw show 96ceb-tij99`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

During execution of plan 35voj-bej35 (Set assess-bt), tests/test_benchmark_intake_bugs.py was observed to insert benchmarks/ and .github/scripts/ into sys.path and register aggregate, extract_attachment_url, validate_benchmark_submission, and pull_submissions into sys.modules without teardown cleanup (same TEST-I5 class fixed in benchmarks/test_*.py, .github/scripts/test_*.py, tests/test_package_benchmark.py, and tests/test_startup_benchmark.py). Scope this cleanup into a small follow-up change using scoped fixtures that snapshot and restore sys.path and sys.modules.

## Summary

Isolate collection-time sys.path and sys.modules mutations in tests/test_benchmark_intake_bugs.py
