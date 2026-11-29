- Id: 777g1f
- Status: done
- Graduated-To: wave2-bundle
- Set: wave2-bundle
- Work-Kind: feature
- Priority: high
- Summary: Add pubrun bundle portable provenance export with fail-closed share-safety redaction gate and optional RO-Crate
- Short-Description: Add pubrun bundle portable provenance export with fail-closed share-safety redaction gate and optional RO-Crate

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-29 done (aw backlog): closed by aw agy run: IPD n9ivn1 executed (every IPD carrier is executed and this run executed .aw/records/plans/executed/20261128-wave2-bundle-00-n9ivn1-portable-provenance-bundle-export-with-fail-closed-share-saf.ipd.md, .aw/records/plans/executed/20261128-wave2-bundle-01-tni9ek-generalized-structural-share-safety-gate-and-bundle-redactio.ipd.md, .aw/records/plans/executed/20261128-wave2-bundle-02-e2nz8u-portable-zip-tar-gz-bundle-exporter-verifier-and-optional-ro.ipd.md, .aw/records/plans/executed/20261128-wave2-bundle-03-9po32s-pubrun-bundle-cli-subcommand-documentation-sync-and-whole-se.ipd.md); evidence .aw/records/plans/executed/20261128-wave2-bundle-00-n9ivn1-portable-provenance-bundle-export-with-fail-closed-share-saf.ipd.md
- 2026-11-28 graduated (aw backlog): graduated by run run-20261128T182209Z-3915674: 9po32s, e2nz8u, n9ivn1, tni9ek
- 2026-11-28 created (aw backlog): Add pubrun bundle portable provenance export with fail-closed share-safety redaction gate and optional RO-Crate

Export self-contained zip/tar.gz provenance bundles reusing capture/redaction.py and a generalized structural share-safety gate modeled on src/pubrun/_bench/share_safety.py (fail-closed on any leaked home path, username, hostname, or token); optional RO-Crate JSON-LD metadata.
