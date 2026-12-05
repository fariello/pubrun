---
id: 58joq-ser94
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/58joq-ser94.jsonl; use `aw show 58joq-ser94`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

In tests/test_explicit_api.py::test_report_and_artifact_reject_blank_and_reserved_names_case_insensitively, active_run() leaves capture.hardware.depth at default basic. The background pubrun-hw thread can finish between reading orig_manifest and asserting manifest equality, calling write_startup_manifest(is_refresh=True) and causing an intermittent assertion failure. Wait for _hardware_future_done or pass hardware depth=off before snapshotting orig_manifest.

## Summary

Fix background pubrun-hw manifest refresh race in test_report_and_artifact_reject_blank_and_reserved_names_case_insensitively
