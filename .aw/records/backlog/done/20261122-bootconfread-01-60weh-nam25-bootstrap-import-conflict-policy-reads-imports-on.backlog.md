---
id: 60weh-nam25
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/60weh-nam25.jsonl; use `aw show 60weh-nam25`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Summary

_bootstrap import-conflict policy reads [imports].on_conflict only from ./.pubrun.toml, ignoring ./.config/pubrun/config.toml and the user global config.toml that resolve_import_mode now searches (src/pubrun/_bootstrap.py via _config_boot._read_local_toml_key)
