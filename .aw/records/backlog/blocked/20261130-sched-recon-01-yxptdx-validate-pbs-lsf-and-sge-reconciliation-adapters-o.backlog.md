- Id: yxptdx
- Status: blocked
- Set: sched-recon
- Work-Kind: followup
- Priority: low
- Summary: Validate PBS, LSF, and SGE reconciliation adapters on live clusters
- Short-Description: Validate PBS, LSF, and SGE reconciliation adapters on live clusters
- Gate-Kind: external
- Gate-Ref: maintainer access to a live PBS, LSF, or SGE cluster

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-12-01 created (aw backlog): Carried from orchestrator yln0d9 (Set sched-recon): live-cluster validation the fixture-only plans cannot perform

The Set sched-recon plans (orchestrator yln0d9, graduated from backlog item fw6yj1) add PBS, LSF, and SGE reconciliation adapters that are tested only against recorded fixture output through an injected fake runner. No PBS, LSF, or SGE cluster exists in CI, and the command formats in research f13s5j were never checked against a live scheduler. Every terminal verdict from these adapters is therefore capped at confidence medium, so pubrun clean and the TUI never bypass a remote lock on their word.

When a maintainer has access to a live cluster, do the following for each scheduler that is available:

1. Run a short job that exits 0, one that exits 3, one killed by a memory limit, one killed by a wall-time limit, and one cancelled by the user (qdel, bkill, or qdel on SGE).
2. Capture the raw output of the adapter's command (qstat -x -f -F json, bjobs -a -json -o ..., qacct -j) for each job, and add it to the adapter's test fixtures.
3. Run pubrun status --reconcile against the runs and compare each reconciliation.json reason with the known cause.
4. Decide whether the authoritative accounting branch may be raised to confidence high, and record the decision.
5. Decide whether LSF needs a bhist or bacct fallback for jobs older than CLEAN_PERIOD.

Open questions carried here: PBS -29 versus 256 plus signal for wall-time kills; the LSF JOBID and JOBINDEX shape for array elements; whether SGE failed 37 can separate a run-time limit from a memory limit.
