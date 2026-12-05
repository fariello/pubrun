---
id: 66pev-com82
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/66pev-com82.jsonl; use `aw show 66pev-com82`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Summary

Deduplicate overlapping pubrun_imports sections in docs/manifest.md

## Context
`docs/manifest.md` contains two separate `## pubrun_imports` top-level sections with overlapping but diverging field tables: the first section lists 7 fields including `capture_state` (without `core_loaded` or `requests`), while the second section lists 9 fields including `core_loaded`, `requests`, and `### pubrun_imports.requests[]` (without `capture_state`).

## Acceptance criteria
- `docs/manifest.md` contains a single authoritative `## pubrun_imports` section reconciled against `src/pubrun/_bootstrap.py::get_import_metadata` and `schemas/manifest.schema.json`.
- Zero em dashes (U+2014) or en dashes (U+2013) appear in edited lines.
