---
id: 98sih-jub70
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/98sih-jub70.jsonl; use `aw show 98sih-jub70`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Deferred from orchestrator 25wic-kaz36 (Set a1128-usecase), finding UC-08, with Remediation Risk Medium-High (complexity, functionality): site accounting schemas differ and no PBS, LSF, or SGE cluster exists in CI. Third parties can already register site adapters through the pubrun.reconcile_adapters entry-point group (src/pubrun/reconcile/base.py::ADAPTER_ENTRY_POINT_GROUP). Reopen when a maintainer can test against a real PBS, LSF, or SGE cluster.

## Summary

Out-of-band PBS, LSF, and SGE reconciliation adapters (qstat, bjobs, qacct)
