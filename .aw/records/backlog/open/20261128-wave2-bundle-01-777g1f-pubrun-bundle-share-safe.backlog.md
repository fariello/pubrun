- Id: 777g1f
- Status: open
- Set: wave2-bundle
- Work-Kind: feature
- Priority: high
- Summary: Add pubrun bundle portable provenance export with fail-closed share-safety redaction gate and optional RO-Crate
- Short-Description: Add pubrun bundle portable provenance export with fail-closed share-safety redaction gate and optional RO-Crate

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-28 created (aw backlog): Add pubrun bundle portable provenance export with fail-closed share-safety redaction gate and optional RO-Crate

Export self-contained zip/tar.gz provenance bundles reusing capture/redaction.py and a generalized structural share-safety gate modeled on src/pubrun/_bench/share_safety.py (fail-closed on any leaked home path, username, hostname, or token); optional RO-Crate JSON-LD metadata.
