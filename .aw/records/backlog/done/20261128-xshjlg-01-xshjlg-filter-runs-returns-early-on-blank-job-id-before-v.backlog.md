- Id: xshjlg
- Status: done
- Graduated-To: xshjlg
- Set: xshjlg
- Work-Kind: bug
- Priority: low
- Summary: filter_runs returns early on blank job_id before validating --status, --not-status, and --older-than
- Short-Description: filter_runs returns early on blank job_id before validating --status, --not-status, and --older-than
- Blocks-Release: next

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-29 done (aw backlog): closed by aw agy run: IPD 5bzyp0 executed (every IPD carrier is executed and this run executed .aw/records/plans/executed/20261128-xshjlg-01-5bzyp0-validate-filter-runs-inputs-before-blank-job-id-short-circui.ipd.md); evidence .aw/records/plans/executed/20261128-xshjlg-01-5bzyp0-validate-filter-runs-inputs-before-blank-job-id-short-circui.ipd.md
- 2026-11-29 graduated (aw backlog): graduated by run run-20261129T024631Z-1061621: 5bzyp0
- 2026-11-29 created (aw backlog): filter_runs returns early on blank job_id before validating --status, --not-status, and --older-than

In src/pubrun/status.py::filter_runs, when job_id is a blank or whitespace-only string, the function returns [] at step 0 before validating status_filter (--status), not_status_filter (--not-status), and older_than (--older-than). Passing e.g. pubrun status --job '' -s bogus_status silently returns 0 matches instead of failing closed with ValueError. Move blank job_id short-circuiting after all input validators.
