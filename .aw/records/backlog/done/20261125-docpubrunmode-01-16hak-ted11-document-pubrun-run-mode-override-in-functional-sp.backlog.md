---
id: 16hak-ted11
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/16hak-ted11.jsonl; use `aw show 16hak-ted11`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Plan 29guw-rag49 added the PUBRUN_RUN_MODE_OVERRIDE launch-time environment variable in src/pubrun/__main__.py (pubrun run --mode) and src/pubrun/_bootstrap.py::select_mode, and documented it in docs/cli.md and docs/functional_spec.md section 11.13. Three environment-variable reference locations still omit it: docs/functional_spec.md section 10.2 (the paragraph listing boot environment variables excluded from resolve_config), docs/functional_spec.md section 10.3 (the Supported Environment Variables table), and docs/configuration.md (the Environment Variables table). Add PUBRUN_RUN_MODE_OVERRIDE to those three locations so every supported boot-time environment variable appears in the configuration reference and functional specification.

## Summary

Document PUBRUN_RUN_MODE_OVERRIDE in functional_spec.md sections 10.2 and 10.3 and configuration.md
