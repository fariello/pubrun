---
id: 4ht7x4
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/4ht7x4.jsonl; use `aw show 4ht7x4`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

The `PUBRUN_IMPORT_MODE` row of `docs/configuration.md#Environment Variables` lists five import modes (`auto`, `noauto`, `nopatch`, `noconsole`, `minimal`) and omits `full`. `src/pubrun/_config_boot.py::resolve_import_mode` accepts every name in `src/pubrun/_modes.py::VALID_MODES`, which has six entries; with `PUBRUN_IMPORT_MODE=full` it returns `('full', 'env:PUBRUN_IMPORT_MODE')`. Acceptance: the row lists all six modes, including `full`, and no other row changes. Found while authoring plan q4f9wi (backlog mv1g3x), which is scoped to `docs/functional_spec.md` only.

## Summary

List full in the PUBRUN_IMPORT_MODE row of the docs/configuration.md Environment Variables table
