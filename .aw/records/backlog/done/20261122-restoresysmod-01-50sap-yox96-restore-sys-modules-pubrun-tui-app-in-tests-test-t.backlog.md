---
id: 50sap-yox96
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/50sap-yox96.jsonl; use `aw show 50sap-yox96`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

tests/test_tui.py::test_tui_cli_parser_and_run overwrites sys.modules['pubrun.tui.app'] with a unittest.mock.Mock without restoring or removing it on teardown. When tests run out of file order (for example under pytest -p randomly), TestTuiResourceView.test_resource_view_populates_and_degrades imports the leaked Mock instead of the real PubrunTUIApp and fails. Use monkeypatch.setitem(sys.modules, 'pubrun.tui.app', mock_module) or a try/finally restore.

## Summary

Restore sys.modules['pubrun.tui.app'] in tests/test_tui.py::test_tui_cli_parser_and_run to prevent order-dependent TUI test failure
