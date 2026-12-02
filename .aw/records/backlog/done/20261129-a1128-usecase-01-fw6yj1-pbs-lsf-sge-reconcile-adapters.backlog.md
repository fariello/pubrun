- Id: fw6yj1
- Status: done
- Graduated-To: sched-recon
- Set: a1128-usecase
- Work-Kind: feature
- Priority: low
- Summary: Out-of-band PBS, LSF, and SGE reconciliation adapters (qstat, bjobs, qacct)
- Short-Description: Out-of-band PBS, LSF, and SGE reconciliation adapters (qstat, bjobs, qacct)

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-12-02 done (aw backlog): closed by aw agy run: IPD yln0d9 executed (every IPD carrier is executed and this run executed .aw/records/plans/executed/20261130-sched-recon-00-yln0d9-out-of-band-pbs-lsf-and-sge-reconciliation-adapters.ipd.md, .aw/records/plans/executed/20261130-sched-recon-01-nayeq7-shared-scheduler-cli-helpers-for-pbs-lsf-and-sge-reconciliat.ipd.md, .aw/records/plans/executed/20261130-sched-recon-02-hgfk8u-batched-pbs-qstat-reconciliation-adapter.ipd.md, .aw/records/plans/executed/20261130-sched-recon-03-vz6eqy-batched-lsf-bjobs-reconciliation-adapter.ipd.md, .aw/records/plans/executed/20261130-sched-recon-04-z4ubi0-sge-qacct-reconciliation-adapter.ipd.md, .aw/records/plans/executed/20261130-sched-recon-05-6010qd-register-pbs-lsf-and-sge-adapters-and-add-cli-end-to-end-tes.ipd.md, .aw/records/plans/executed/20261130-sched-recon-06-qdem95-document-pbs-lsf-and-sge-out-of-band-reconciliation.ipd.md); evidence .aw/records/plans/executed/20261130-sched-recon-00-yln0d9-out-of-band-pbs-lsf-and-sge-reconciliation-adapters.ipd.md
- 2026-12-01 graduated (aw backlog): graduated by run run-20261130T235759Z-2811763: 6010qd, hgfk8u, nayeq7, qdem95, vz6eqy, yln0d9, z4ubi0
- 2026-11-29 open (aw backlog): Deferred work carried by orchestrator vyqd2t; parked carriers count as abandoned
- 2026-11-29 created (aw backlog): Deferred from orchestrator vyqd2t (UC-08) at plan review

Deferred from orchestrator vyqd2t (Set a1128-usecase), finding UC-08, with Remediation Risk Medium-High (complexity, functionality): site accounting schemas differ and no PBS, LSF, or SGE cluster exists in CI. Third parties can already register site adapters through the pubrun.reconcile_adapters entry-point group (src/pubrun/reconcile/base.py::ADAPTER_ENTRY_POINT_GROUP). Reopen when a maintainer can test against a real PBS, LSF, or SGE cluster.
