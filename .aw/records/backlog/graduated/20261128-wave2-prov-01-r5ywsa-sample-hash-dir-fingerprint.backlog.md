- Id: r5ywsa
- Status: graduated
- Graduated-To: wave2-prov
- Set: wave2-prov
- Work-Kind: feature
- Priority: high
- Summary: Add sample_hash (sampled_3x1mib_v1) and mtime-free directory fingerprinting to [capture.file_io]
- Short-Description: Add sample_hash (sampled_3x1mib_v1) and mtime-free directory fingerprinting to [capture.file_io]

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-28 graduated (aw backlog): graduated by run run-20261128T182209Z-3915674: b1wbi4, c80qz6, dlpqfs, i31cy8, x7p3mx
- 2026-11-28 created (aw backlog): Add sample_hash (sampled_3x1mib_v1) and mtime-free directory fingerprinting to [capture.file_io]

Support level='sample_hash' and on_over_budget='sample_hash' (3x1 MiB deterministic sampled digest, never stored in full sha256 field) plus bounded directory/dataset fingerprinting (Hive Parquet, Zarr, Arrow) excluding mtime_ns from content digest so cross-machine matching survives file copies.
