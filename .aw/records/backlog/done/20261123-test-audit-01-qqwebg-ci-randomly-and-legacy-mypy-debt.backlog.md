---
id: qqwebg
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/qqwebg.jsonl; use `aw show qqwebg`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Deferred from /assess-testing (Set test-audit, T-19) due to Medium-High Remediation Risk on functionality and complexity: enabling pytest-randomly across all 21 OS x Python CI jobs and burning down the remaining ~175 legacy mypy errors across ~20 modules after gzc672 establishes the [tool.mypy] ratchet and m66tfv hardens conftest.py isolation.

## Summary

Enable pytest-randomly across CI matrix and clear remaining legacy mypy errors (deferred from /assess-testing T-19)
