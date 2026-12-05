---
id: 9mxiq1
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/9mxiq1.jsonl; use `aw show 9mxiq1`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Plan l7ko8p (E-02) enforces [capture.environment].mode = "allowlist", which is documented in src/pubrun/resources/default.toml and docs/configuration.md without defining a config key name, matching rule, or empty-list default. Maintainer decision is required before approving l7ko8p: Option 1 (recommended, strength: strong) defines allowlist = [] with exact + fnmatch globs and fail-closed empty list; Option 2 defines allowlist = [] with exact names only; Option 3 defines allowed_vars with a built-in default safe list.

## Summary

Decide [capture.environment] allowlist config key, matching rule, and empty default for l7ko8p OQ-01
