# Spec: Slurm Array Grouping and Drill-Down in pubrun status

- Id: rnh8y4
- Status: to-review
- Short-Description: Capture compact Slurm job/array metadata and collapse array tasks into rollup rows with drill-down in pubrun status
- Author: Antigravity

> Write and proofread this spec per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-28 to-review (aw specs): Authored complete review-ready spec
- 2026-11-28 created (aw specs): Capture compact Slurm job/array metadata and collapse array tasks into rollup rows with drill-down in pubrun status

## Scope

Define compact batch-scheduler metadata capture (starting with Slurm job arrays) in `manifest.json` and `.pubrun.lock`, retroactive inference for existing manifests, grouped array rollup rendering in `pubrun status`, and `--job <ID>` drill-down filtering.

## Problem

On High-Performance Computing (HPC) clusters, a single Slurm array job routinely writes 500 to 1,000+ `pubrun-*` directories into one output directory. Today `pubrun status` renders every array task as its own row, pushing non-array runs off screen and making job-level health (`completed` / `running` / `failed` / `crashed`) hard to read. In addition, relying solely on `manifest["environment"]["variables"]` to identify Slurm arrays fails when `[capture.environment].mode` is `"off"` or a narrow `"allowlist"`, and does not cover in-progress runs that only have `.pubrun.lock`.

## Goals

1. Capture compact Slurm job and array identifiers from `os.environ` with zero subprocess calls and zero startup latency into both `manifest.json` (optional top-level `scheduler` section) and `.pubrun.lock`.
2. Retroactively extract Slurm array identifiers from existing manifests' `environment.variables` so already-recorded Slurm runs group immediately.
3. Collapse runs sharing a `SLURM_ARRAY_JOB_ID` into one readable rollup row in `pubrun status` with per-status task counts (for example `2352979 (rdl-step01A): 424 ✓, 48 ▶, 0 ✗`).
4. Provide `--job <ID>` drill-down (and `--group` / `--no-group` toggles plus `[display].group_arrays` / `PUBRUN_GROUP_ARRAYS` configuration) so users can inspect individual tasks and compose with filters such as `--status failed,crashed`.

## Non-goals

- Querying `squeue`, `sacct`, or any scheduler daemon during run startup or `pubrun status` (all metadata comes from environment variables recorded at runtime and local run artifacts).
- Deleting whole Slurm arrays from `pubrun clean` via new destructive flags (existing `pubrun clean` confirmation workflow stays unchanged; `--job` filter may be composed with `clean` only after confirmation).
- Supporting non-Slurm array syntax in this first iteration (the `scheduler.kind` schema field is designed to extend cleanly to Portable Batch System (PBS), Load Sharing Facility (LSF), and Sun Grid Engine (SGE) later).

## Architecture and data flow

```mermaid
erDiagram
    SCHEDULER_ENV ||--o| MANIFEST_SCHEDULER : populates
    SCHEDULER_ENV ||--o| LOCK_SCHEDULER : populates
    MANIFEST_SCHEDULER ||--o{ RUN_INFO : attaches_to
    LOCK_SCHEDULER ||--o{ RUN_INFO : attaches_to
    ARRAY_GROUP ||--|{ RUN_INFO : aggregates
```

```mermaid
flowchart TD
    SCAN["scan_runs() loads RunInfo list (manifest + lock)"] --> JOB_FLAG{"--job JOB_ID passed?"}
    JOB_FLAG -->|"Yes"| FILTER_JOB["Filter runs where array_job_id == JOB_ID or job_id == JOB_ID"]
    FILTER_JOB --> SORT_TASK["Sort tasks by numeric array_task_id (fallback started_at_utc)"]
    SORT_TASK --> RENDER_TASKS["Render ungrouped task table with TASK column + array summary header"]
    JOB_FLAG -->|"No"| GROUP_MODE{"Grouping active? (--group / --no-group / config)"}
    GROUP_MODE -->|"Off"| RENDER_FLAT["Render standard flat table"]
    GROUP_MODE -->|"On"| PARTITION["Group runs sharing (scheduler.kind, array_job_id) with count >= 2"]
    PARTITION --> INTERLEAVE["Order rollup rows and standalone runs by most recent started_at_utc"]
    INTERLEAVE --> RENDER_GROUPED["Render table with compact array rollup rows + drill-down tip"]
```

## Functional requirements

### R-01: Zero-subprocess scheduler metadata capture
Add a stdlib-only module `src/pubrun/capture/scheduler.py` exporting `get_scheduler_info(config: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]`:
- Inspect `os.environ` only (never spawn subprocesses).
- Detect Slurm when `SLURM_JOB_ID` or `SLURM_ARRAY_JOB_ID` is non-empty.
- Return a compact dictionary containing only non-empty observed fields plus `capture_state`:
  - `kind`: `"slurm"`
  - `job_id`: `SLURM_JOB_ID` (string)
  - `array_job_id`: `SLURM_ARRAY_JOB_ID` (string, if present)
  - `array_task_id`: `SLURM_ARRAY_TASK_ID` (string, if present)
  - `array_task_count`: integer parsed from `SLURM_ARRAY_TASK_COUNT` (if valid non-negative int)
  - `job_name`: `SLURM_JOB_NAME` (string, if present)
  - `partition`: `SLURM_JOB_PARTITION` (string, if present)
  - `capture_state`: `{"status": "complete"}`
- Return `None` when no supported scheduler environment variables are set (so non-HPC manifests omit the `scheduler` section completely and remain byte-identical in structure to existing manifests).
- Wire `get_scheduler_info` into `src/pubrun/tracker.py::Run._bootstrap_engines` (and `to_manifest_dict()` only when non-`None`) and include a compact `scheduler` subset (`kind`, `job_id`, `array_job_id`, `array_task_id`, `job_name`) in `Run._write_lock_file()` so live running Slurm tasks group before finalization.

### R-02: Manifest schema extension
Add an optional `"scheduler"` top-level property to `schemas/manifest.schema.json` (`additionalProperties: false`) referencing `$defs.scheduler_section` with the fields defined in `R-01` (`kind` enum `["slurm", "pbs", "lsf", "sge", "unknown"]`). Existing manifests without `"scheduler"` remain 100% valid.

### R-03: Retroactive Slurm extraction in `RunInfo`
In `src/pubrun/status.py::RunInfo`:
- Add attributes `scheduler_kind`, `job_id`, `array_job_id`, `array_task_id`, `job_name` (all `Optional[str]`, default `None`).
- Populate from `manifest["scheduler"]` (or `lock_data["scheduler"]`) when present.
- Fallback for legacy manifests without `manifest["scheduler"]`: when `manifest["environment"]["variables"]` is a dict, extract `SLURM_ARRAY_JOB_ID`, `SLURM_ARRAY_TASK_ID`, `SLURM_JOB_ID`, and `SLURM_JOB_NAME` (supporting both plain strings and `{"representation": "plain", "value": "..."}` entries; ignore redacted entries).

### R-04: Rollup grouping in `pubrun status`
- Add `[display].group_arrays` (`"auto"` default, `"always"`, `"never"`) in `src/pubrun/resources/default.toml`, overridden by `PUBRUN_GROUP_ARRAYS`, and overridden on CLI by `--group` / `--no-group` on `pubrun status` (last flag wins, mutually exclusive group).
- Grouping rules:
  - Under `"auto"` (default): collapse runs sharing `(scheduler_kind, array_job_id)` when at least 2 runs share that `array_job_id`. Single-task matches remain normal rows.
  - Under `"always"`: collapse any run with a non-empty `array_job_id` (even count 1).
  - Under `"never"` (or `--no-group` or `--job <ID>`): render flat ungrouped rows.
- Each rollup row displays:
  - `#` column: `arr` (or `·`) rather than a single recency index so recency indices on standalone rows stay unambiguous and continue to match `pubrun show <N>`.
  - `RUN ID` column: `array_job_id` (truncated to column width if needed, styled bold cyan).
  - `SCRIPT` column: `<script> (<job_name>)` if `job_name` is present and distinct from `<script>`, else `<script>`, plus task count `(N tasks)`.
  - `COMMIT` column: shared short commit (or `mixed` when tasks span multiple commits).
  - `STARTED` column: latest task start timestamp.
  - `STATUS` / `EXIT` / `ELAPSED` columns: compact per-status counts (using configured icons/colors, e.g. `424 ✓, 48 ▶, 2 ✗`), non-zero failure count or `-`, and max task elapsed (formatted via `[display].elapsed_format`).
- Order rollup rows alongside standalone runs by most recent `started_at_utc`.
- When `-n N` (`--limit N`) is passed in grouped mode, limit the displayed rows (rollups + standalone runs) to `N` while reporting total run count in the summary footer.
- When at least one array rollup row is displayed, append a discovery hint: `Tip: pass --job <array_id> to inspect individual tasks in a Slurm array.`

### R-05: Drill-down with `--job <JOB_ID>`
- Add `--job JOB_ID` to `pubrun status` (and `filter_runs(..., job_id=...)` in `src/pubrun/status.py`):
  - Matches runs where `r.array_job_id == JOB_ID` or `r.job_id == JOB_ID`.
  - Automatically renders ungrouped task rows with a right-aligned `TASK` column (showing `array_task_id` or `-`) sorted numerically by `array_task_id` (falling back to `started_at_utc` for non-numeric task IDs).
  - Composes cleanly with `-s`/`--status`, `--exit-code`, `-f`/`--filter`, and `-n`/`--limit` (for example `pubrun status --job 2352979 -s failed,crashed`).
  - Prints a concise header showing job ID, job name, and task status breakdown.

### R-06: `--json` schema compatibility
- `pubrun status --json` retains `total_runs`, `matched_runs`, and `runs` (each run dict includes `"scheduler": {...}` when scheduler metadata is present).
- When array grouping is active and at least one group exists, add an `"array_groups"` list to the top-level JSON payload containing `{kind, array_job_id, job_name, task_count, statuses, latest_started_at_utc, max_elapsed_seconds, commits}`.

## Acceptance criteria

1. A tracked run started with `SLURM_JOB_ID=2352979_42`, `SLURM_ARRAY_JOB_ID=2352979`, `SLURM_ARRAY_TASK_ID=42`, and `SLURM_JOB_NAME=rdl-step01A` records `manifest["scheduler"]` and `.pubrun.lock["scheduler"]` with zero subprocess calls, and the manifest validates against `schemas/manifest.schema.json`.
2. A non-Slurm run omits `manifest["scheduler"]` and validates against `schemas/manifest.schema.json`.
3. Legacy manifests without `manifest["scheduler"]` but with `SLURM_ARRAY_JOB_ID` in `environment.variables` group identically in `pubrun status`.
4. `pubrun status` with 5 tasks sharing `SLURM_ARRAY_JOB_ID=2352979` (3 completed, 1 running, 1 failed) plus 1 standalone run displays 2 rows (1 rollup row showing `2352979` and task counts + 1 standalone row) under default `group_arrays = "auto"`.
5. `pubrun status --no-group` displays all 6 rows flat; `pubrun status --job 2352979` displays the 5 array tasks ungrouped with a right-aligned `TASK` column sorted numerically by task ID; `pubrun status --job 2352979 -s failed` displays only the 1 failed task.
6. `pubrun status --json` emits valid strict JSON with `scheduler` on array runs and `array_groups` rollup metadata.

## Decisions

- **Default `group_arrays = "auto"` (group when >= 2 tasks share an `array_job_id`):** Keeps non-Slurm and single-task runs completely unchanged while collapsing 500-task Slurm arrays out of the box without forcing users to remember a flag.
- **Zero scheduler CLI calls (`squeue`/`sacct`):** Reading `os.environ` costs microseconds and never hangs a job or `pubrun status` when Slurm's controller (`slurmctld`) is busy or unreachable.

## Open questions

None. All capture fields, schema constraints, grouping rules, and drill-down flags are resolved above.
