---
id: 77pis-van74
status: done
---
<!-- aw-managed: metadata lives in .aw/records/meta/77pis-van74.jsonl; use `aw show 77pis-van74`; agents read .aw/AGENT_QUICKSTART.md -->
> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

Add CLI-only pubrun status --reconcile writing an immutable reconciliation.json sidecar (POSIX epoch floats, never mutating manifest.json) via a pluggable adapter interface starting with local PID/boot_id/cgroup OOM detection and batched Slurm squeue/sacct (<=200 IDs/call).

## Summary

Add local PID/cgroup and Slurm out-of-band reconciliation (pubrun status --reconcile) with immutable reconciliation.json sidecar
