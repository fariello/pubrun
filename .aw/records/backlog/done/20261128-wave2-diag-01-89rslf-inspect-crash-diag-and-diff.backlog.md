- Id: 89rslf
- Status: done
- Graduated-To: wave2-diag
- Set: wave2-diag
- Work-Kind: feature
- Priority: high
- Summary: Fold crash root-cause diagnostics (OOM, GPU OOM, ENOSPC, iowait, signals) and --last-failed into pubrun inspect, plus diff regression extensions
- Short-Description: Fold crash root-cause diagnostics (OOM, GPU OOM, ENOSPC, iowait, signals) and --last-failed into pubrun inspect, plus diff regression extensions

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-29 done (aw backlog): closed by aw agy run: IPD ewol09 executed (every IPD carrier is executed and this run executed .aw/records/plans/executed/20261128-wave2-diag-00-ewol09-fold-crash-root-cause-diagnostics-into-pubrun-inspect-and-ex.ipd.md, .aw/records/plans/executed/20261128-wave2-diag-01-iagh4m-crash-root-cause-diagnostics-engine-and-pubrun-show-compact.ipd.md, .aw/records/plans/executed/20261128-wave2-diag-02-9e14zx-semantic-diff-regression-extensions-and-renderer.ipd.md, .aw/records/plans/executed/20261128-wave2-diag-03-bq9ba7-cli-integration-for-inspect-crash-diagnostics-last-failed-an.ipd.md); evidence .aw/records/plans/executed/20261128-wave2-diag-00-ewol09-fold-crash-root-cause-diagnostics-into-pubrun-inspect-and-ex.ipd.md
- 2026-11-28 graduated (aw backlog): graduated by run run-20261128T182209Z-3915674: 9e14zx, bq9ba7, ewol09, iagh4m
- 2026-11-28 created (aw backlog): Fold crash root-cause diagnostics (OOM, GPU OOM, ENOSPC, iowait, signals) and --last-failed into pubrun inspect, plus diff regression extensions

Add ranked crash diagnostic rules (OOM, GPU OOM, ENOSPC/EDQUOT, timeout, signal abort, network iowait) and --last-failed selector to pubrun inspect (and compact banner in pubrun show) rather than adding a duplicate diagnose verb; extend pubrun diff with phase timing, data_files, contention, and --git-diff deltas.
