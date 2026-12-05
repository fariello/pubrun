---
id: 67mor-pog14
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/67mor-pog14.jsonl; use `aw show 67mor-pog14`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Summary

Parallel test suite (aw suite / pytest -n) fails tests/test_liveness.py::TestIsSameProcess::test_expected_script_matches and two tests/test_tui.py TestTuiReproducibilityAndActions tests (leaked PubrunTUIApp MagicMock); all pass serially; reproduces on unmodified HEAD a3546cd
