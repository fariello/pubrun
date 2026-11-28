- Id: iq836y
- Status: graduated
- Graduated-To: wave2-recon
- Set: wave2-recon
- Work-Kind: feature
- Priority: medium
- Summary: Add local PID/cgroup and Slurm out-of-band reconciliation (pubrun status --reconcile) with immutable reconciliation.json sidecar
- Short-Description: Add local PID/cgroup and Slurm out-of-band reconciliation (pubrun status --reconcile) with immutable reconciliation.json sidecar

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-28 graduated (aw backlog): graduated by run run-20261128T182209Z-3915674: 2gibu2, 9w4aqx, dw6l1p, rn56i7, tchbgo, xjcuxd
- 2026-11-28 created (aw backlog): Add local PID/cgroup and Slurm out-of-band reconciliation (pubrun status --reconcile) with immutable reconciliation.json sidecar

Add CLI-only pubrun status --reconcile writing an immutable reconciliation.json sidecar (POSIX epoch floats, never mutating manifest.json) via a pluggable adapter interface starting with local PID/boot_id/cgroup OOM detection and batched Slurm squeue/sacct (<=200 IDs/call).
