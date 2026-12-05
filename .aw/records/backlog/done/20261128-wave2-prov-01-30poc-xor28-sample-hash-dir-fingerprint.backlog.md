---
id: 30poc-xor28
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/30poc-xor28.jsonl; use `aw show 30poc-xor28`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Support level='sample_hash' and on_over_budget='sample_hash' (3x1 MiB deterministic sampled digest, never stored in full sha256 field) plus bounded directory/dataset fingerprinting (Hive Parquet, Zarr, Arrow) excluding mtime_ns from content digest so cross-machine matching survives file copies.

## Summary

Add sample_hash (sampled_3x1mib_v1) and mtime-free directory fingerprinting to [capture.file_io]
