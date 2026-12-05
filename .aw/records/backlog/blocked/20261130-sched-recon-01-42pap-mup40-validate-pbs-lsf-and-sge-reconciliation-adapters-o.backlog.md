---
id: 42pap-mup40
status: blocked
---
<!-- aw-managed: metadata lives in .aw/records/meta/42pap-mup40.jsonl; use `aw show 42pap-mup40`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

The Set sched-recon plans (orchestrator 44zaz-qah31, graduated from backlog item 98sih-jub70) add PBS, LSF, and SGE reconciliation adapters that are tested only against recorded fixture output through an injected fake runner. No PBS, LSF, or SGE cluster exists in CI, and the command formats in research 42xuh-buf98 were never checked against a live scheduler. Every terminal verdict from these adapters is therefore capped at confidence medium, so pubrun clean and the TUI never bypass a remote lock on their word.

When a maintainer has access to a live cluster, do the following for each scheduler that is available:

1. Run a short job that exits 0, one that exits 3, one killed by a memory limit, one killed by a wall-time limit, and one cancelled by the user (qdel, bkill, or qdel on SGE).
2. Capture the raw output of the adapter's command (qstat -x -f -F json, bjobs -a -json -o ..., qacct -j) for each job, and add it to the adapter's test fixtures.
3. Run pubrun status --reconcile against the runs and compare each reconciliation.json reason with the known cause.
4. Decide whether the authoritative accounting branch may be raised to confidence high, and record the decision.
5. Decide whether LSF needs a bhist or bacct fallback for jobs older than CLEAN_PERIOD.

Open questions carried here: PBS -29 versus 256 plus signal for wall-time kills; the LSF JOBID and JOBINDEX shape for array elements; whether SGE failed 37 can separate a run-time limit from a memory limit.

## Summary

Validate PBS, LSF, and SGE reconciliation adapters on live clusters
