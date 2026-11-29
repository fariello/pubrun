- Id: iq836y
- Status: done
- Graduated-To: wave2-recon
- Set: wave2-recon
- Work-Kind: feature
- Priority: medium
- Summary: Add local PID/cgroup and Slurm out-of-band reconciliation (pubrun status --reconcile) with immutable reconciliation.json sidecar
- Short-Description: Add local PID/cgroup and Slurm out-of-band reconciliation (pubrun status --reconcile) with immutable reconciliation.json sidecar

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-29 done (aw backlog): closed by aw agy run: IPD 2gibu2 executed (every IPD carrier is executed and this run executed .aw/records/plans/executed/20261128-wave2-recon-00-2gibu2-add-local-pid-cgroup-and-slurm-out-of-band-reconciliation-wi.ipd.md, .aw/records/plans/executed/20261128-wave2-recon-01-dw6l1p-reconciliation-adapter-contract-immutable-sidecar-schema-eng.ipd.md, .aw/records/plans/executed/20261128-wave2-recon-02-tchbgo-local-pid-boot-id-and-linux-cgroup-oom-reconciliation-adapte.ipd.md, .aw/records/plans/executed/20261128-wave2-recon-03-9w4aqx-batched-slurm-squeue-and-sacct-reconciliation-adapter.ipd.md, .aw/records/plans/executed/20261128-wave2-recon-04-rn56i7-default-adapter-wiring-runinfo-sidecar-integration-and-pubru.ipd.md, .aw/records/plans/executed/20261128-wave2-recon-05-xjcuxd-documentation-sync-and-whole-set-verification-for-out-of-ban.ipd.md); evidence .aw/records/plans/executed/20261128-wave2-recon-00-2gibu2-add-local-pid-cgroup-and-slurm-out-of-band-reconciliation-wi.ipd.md
- 2026-11-28 graduated (aw backlog): graduated by run run-20261128T182209Z-3915674: 2gibu2, 9w4aqx, dw6l1p, rn56i7, tchbgo, xjcuxd
- 2026-11-28 created (aw backlog): Add local PID/cgroup and Slurm out-of-band reconciliation (pubrun status --reconcile) with immutable reconciliation.json sidecar

Add CLI-only pubrun status --reconcile writing an immutable reconciliation.json sidecar (POSIX epoch floats, never mutating manifest.json) via a pluggable adapter interface starting with local PID/boot_id/cgroup OOM detection and batched Slurm squeue/sacct (<=200 IDs/call).
