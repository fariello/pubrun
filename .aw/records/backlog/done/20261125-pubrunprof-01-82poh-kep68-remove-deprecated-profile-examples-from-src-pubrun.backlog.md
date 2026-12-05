---
id: 82poh-kep68
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/82poh-kep68.jsonl; use `aw show 82poh-kep68`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

During execution of plan 53bax-fuh41 (Set doc-audit), inspecting src/pubrun/core.py showed that public docstrings and default configuration header comments still show deprecated, inert profile= and PUBRUN_PROFILE= usage even though core.profile is deprecated and records a profile_deprecated manifest notice:
- src/pubrun/__init__.py (module docstring: pubrun.start(profile="deep") and @pubrun.audit_run(profile="basic"))
- src/pubrun/core.py (docstrings for start(), audit_run(), and tracked_run() show profile="deep" or profile="minimal")
- src/pubrun/resources/default.toml (Resolution Order header comments show pubrun.start(profile="deep") and PUBRUN_PROFILE="deep" directly above the core.profile deprecation notice)

Update those docstrings and header comments to show non-deprecated capture.* overrides instead.

## Summary

Remove deprecated profile= examples from src/pubrun docstrings and default.toml header comments
