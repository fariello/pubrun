- Id: 23jfmm
- Status: open
- Set: 23jfmm
- Work-Kind: feature
- Priority: low
- Summary: Add runs directory index for fast pubrun status
- Short-Description: Add runs directory index for fast pubrun status

> Write and proofread this backlog item per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-12-03 open (aw set): Benchmark on cluster NFS crossed the >1s trigger at 500 runs (2.447s cold scan_runs, 2.153s cold CLI, 1.342s warm CLI); promoted to open for post-1.5.0 implementation.
- 2026-12-02 created (aw backlog): Migrated from TODO.md Deferred ideas per backlog item t9vqol

## Context

When a user accumulates 500 or more runs, `pubrun status` (`src/pubrun/status.py::scan_runs`) reads and parses `manifest.json` or `.pubrun.lock` from every run directory. Scanning every directory makes status queries scale linearly with the number of runs (`O(n)`).

This record was migrated from `TODO.md` (`Deferred ideas`, `Runs directory index for fast pubrun status`) under graduated backlog item `t9vqol`.

## Proposed approach

Maintain a lightweight index file (`.pubrun-index.json`) in the runs directory that caches key run metadata: `run_id`, `status`, `started_at`, `script`, and `exit_code`. Reading a single index file turns status queries into a constant-time (`O(1)`) lookup instead of scanning every run directory (`O(n)`).

Design consideration for High-Performance Computing (HPC) shared filesystems: updating `.pubrun-index.json` only on the read path during `pubrun status` (or via atomic rename) avoids write contention when hundreds of concurrent array tasks write to the same runs directory over Network File System (NFS) or Lustre.

## Recorded benchmark evidence (2026-12-03)

A benchmark run on 2026-12-03 measured `src/pubrun/status.py::scan_runs(..., keep_manifest=False)` and the `python3 -m pubrun status --dir <runs_dir>` Command-Line Interface (CLI) against 500 and 1,000 synthetic `pubrun-*` run directories cloned from a real `45,737`-byte `manifest.json`. Each cold measurement evicted file data pages with `os.posix_fadvise(..., POSIX_FADV_DONTNEED)` before timing. Each warm measurement is the median of 3 consecutive passes.

| Filesystem | Runs | `scan_runs()` cold | `scan_runs()` warm median | `pubrun status` CLI cold | `pubrun status` CLI warm median |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cluster NFS home filesystem | 500 | 2.447 s | 0.834 s | 2.153 s | 1.342 s |
| Cluster NFS home filesystem | 1,000 | 4.745 s | 1.122 s | 3.976 s | 1.410 s |
| Local `ext4` (`/tmp`) | 500 | 0.230 s | 0.221 s | 0.546 s | 0.441 s |
| Local `ext4` (`/tmp`) | 1,000 | 0.455 s | 0.443 s | 0.996 s | 0.702 s |

## Trigger status and scheduling

The benchmark trigger (`>1s` at realistic run counts) is satisfied on NFS at 500 runs (`2.447s` cold `scan_runs()`, `2.153s` cold CLI, and `1.342s` warm CLI) and reaches `4.745s` cold `scan_runs()` at 1,000 runs. Local `ext4` remains under 1 second through 1,000 runs.

Per maintainer decision on 2026-12-03, this record is promoted to `open` and scheduled for implementation after the `1.5.0` release so `1.5.0` ships without new NFS cache-invalidation risk.

## Acceptance criteria

- Recorded benchmark evidence must confirm scan time exceeding 1 second (`>1s`) at realistic run counts before implementation begins. (Met on 2026-12-03 on cluster NFS; see table above.)
- When executed, `.pubrun-index.json` must remain consistent with on-disk runs (including concurrent runs and crashed runs) and must reduce `pubrun status` scan time below the 1 second (`>1s`) benchmark threshold on the same NFS workload.
