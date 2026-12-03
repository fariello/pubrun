# Spec: Slurm Array Grouping and Drill-Down in pubrun status

- Id: rnh8y4
- Status: implemented
- Graduated-To: hpc-scale
- Short-Description: Capture compact Slurm job/array metadata and collapse array tasks into rollup rows with drill-down in pubrun status
- Author: Antigravity

> Write and proofread this spec per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-12-03 implemented (aw specs): Implemented by i3gg4x (commit 9eaeb824, finalized c52b5b90) and amended by 1vjfcg (commit 816fa55b, finalized bbbf2e56); verified tests/test_slurm_grouping.py and tests/test_exec_and_scheduler_parity.py on HEAD.
- 2026-12-03 implementing (aw specs): Executed via IPD i3gg4x (Set hpc-scale, commit 9eaeb824) and amendment 1vjfcg (commit 816fa55b)
- 2026-11-30 note (aw specs): amended by plan 1vjfcg: PBS/LSF/SGE capture
- 2026-11-28 approved (aw set, --by-human): Human approved specs in chat ('3. Review, approve, exec')
- 2026-11-28 note (aw specs): /spec-review (Antigravity): APPROVE WITH REVISIONS APPLIED; Round 3 resolved SR-004 (OQ-01) and SR-011
- 2026-11-28 note (aw specs): /spec-review (Antigravity): REVIEWED - OPEN QUESTIONS; SR-004 (Round 2 UX analysis; OQ-01 recommendation updated to Option 2, strong)
- 2026-11-28 note (aw specs): /spec-review (Antigravity): REVIEWED - OPEN QUESTIONS; SR-001..SR-010
- 2026-11-28 reviewed (aw set): REVIEWED - OPEN QUESTIONS; SR-001..SR-010 (SR-004 open as OQ-01)
- 2026-11-28 to-review (aw specs): Authored complete review-ready spec
- 2026-11-28 created (aw specs): Capture compact Slurm job/array metadata and collapse array tasks into rollup rows with drill-down in pubrun status

## Scope

Define compact batch-scheduler metadata capture (starting with Slurm job arrays) in `manifest.json` and `.pubrun.lock`, preservation across crashed-run closeout, retroactive inference for existing manifests, grouped array rollup rendering in `pubrun status`, and `--job <ID>` drill-down filtering.

### Neighbouring specifications and dependencies

- **Independent of sibling spec `oef89t`** (user-level run-root registry and `pubrun status --all-roots`): `rnh8y4` does not depend on `oef89t` and can ship in either order. When `oef89t` is also implemented, array grouping applies within each root's run list in `pubrun status --all-roots`, and `--all-roots --json` preserves per-run `scheduler` and grouping metadata.
- **Independent of sibling spec `y06otn`** (upward `.pubrun.toml` discovery and config-relative `[core].output_dir`): `rnh8y4` does not depend on `y06otn` and can ship in either order. `pubrun status` reads `[display].group_arrays` from `src/pubrun/config.py::resolve_config()` regardless of how local config files are discovered.

## Problem

On High-Performance Computing (HPC) clusters, a single Slurm array job routinely writes 500 to 1,000+ `pubrun-*` directories into one output directory. Today `src/pubrun/status.py::render_short_list` and `src/pubrun/__main__.py::_run_status` render every array task as its own row, pushing non-array runs off screen and making job-level health (`completed` / `running` / `failed` / `crashed`) hard to read. In addition, relying solely on `manifest["environment"]["variables"]` (`src/pubrun/capture/environment.py::get_environment`) to identify Slurm arrays fails when `[capture.environment].mode` is `"off"` or a narrow `"allowlist"`, and does not cover in-progress runs that only have `.pubrun.lock`.

## Goals

1. Capture compact Slurm job and array identifiers from `os.environ` with zero subprocess calls and negligible startup latency into `manifest.json` (optional top-level `scheduler` section), `.pubrun.lock`, and crash-closeout manifests.
2. Retroactively extract Slurm array identifiers from existing manifests' `environment.variables` list so already-recorded Slurm runs group immediately.
3. Collapse runs sharing a `SLURM_ARRAY_JOB_ID` into one readable rollup row in `pubrun status` with per-status task counts (for example `424 ✓, 48 ▶, 0 ✗` when Unicode icons are enabled, or plain American Standard Code for Information Interchange (ASCII) labels when piped or when icons are disabled).
4. Provide `--job <ID>` drill-down and `--group` / `--no-group` toggles (plus `[display].group_arrays` and `PUBRUN_GROUP_ARRAYS`) on `pubrun status` so users can inspect individual tasks and compose with filters such as `--status failed,crashed`.

## Non-goals

- Querying `squeue`, `sacct`, or any scheduler daemon during run startup or `pubrun status` (all metadata comes from environment variables recorded at runtime and local run artifacts).
- Adding `--job` Command-Line Interface (CLI) flags to `pubrun clean`, `show`, `diff`, `methods`, `inspect`, `res`, `rerun`, or `combined`, or introducing array-deletion flags in `pubrun clean` (`src/pubrun/status.py::filter_runs(..., job_id=...)` provides the shared filter engine, while CLI wiring in this specification is scoped to `pubrun status` and `pubrun clean`'s existing confirmation workflow stays unchanged).
- Adding a `"scheduler"` section to parent `pubrun meta` snapshots (`src/pubrun/report/meta_snapshot.py`, because parent snapshots are shared across tasks and must not carry per-task array IDs) or adding a new `pubrun show <section>` selector.
- Supporting non-Slurm array environment variables in the initial v1 delivery (amended by plan `1vjfcg`: `src/pubrun/capture/scheduler.py::get_scheduler_info` now also detects Portable Batch System (PBS, including Torque), Load Sharing Facility (LSF), and Sun Grid Engine (SGE) from `os.environ` with zero subprocesses in precedence order Slurm > PBS > LSF > SGE, using the same `scheduler_section` schema keys).

## Architecture and data flow

```mermaid
erDiagram
    SCHEDULER_ENV ||--o| MANIFEST_SCHEDULER : populates
    SCHEDULER_ENV ||--o| LOCK_SCHEDULER : populates
    LOCK_SCHEDULER ||--o| MANIFEST_SCHEDULER : preserved_on_crash_closeout
    MANIFEST_SCHEDULER ||--o{ RUN_INFO : attaches_to
    LOCK_SCHEDULER ||--o{ RUN_INFO : attaches_to
    MANIFEST_ENV_VARS ||--o{ RUN_INFO : legacy_fallback
    ARRAY_GROUP ||--|{ RUN_INFO : aggregates
```

```mermaid
flowchart TD
    SCAN["scan_runs() loads RunInfo list (manifest + lock + legacy env fallback)"] --> FILTER["Apply non-limit filters (-f, -F, -s, -S, --older-than, --exit-code)"]
    FILTER --> JOB_FLAG{"--job JOB_ID passed?"}
    JOB_FLAG -->|"Yes"| FILTER_JOB["Filter runs where array_job_id == JOB_ID or job_id == JOB_ID"]
    FILTER_JOB --> SORT_TASK["Sort tasks by numeric array_task_id ascending (fallback started_at_utc desc) + apply -n"]
    SORT_TASK --> RENDER_TASKS["Render ungrouped task table with TASK column + array summary header"]
    JOB_FLAG -->|"No"| GROUP_MODE{"Effective group_arrays mode (CLI > env > config)"}
    GROUP_MODE -->|"never (or -v verbose)"| RENDER_FLAT["Apply -n and render standard flat table or verbose blocks"]
    GROUP_MODE -->|"auto (count >= 2) or always (count >= 1)"| PARTITION["Group runs sharing (scheduler_kind, array_job_id) per mode threshold"]
    PARTITION --> INTERLEAVE["Order rollup rows and standalone runs by most recent started_at_utc"]
    INTERLEAVE --> LIMIT_ROWS["Apply -n top-level item limit (text mode and --json)"]
    LIMIT_ROWS --> RENDER_GROUPED["Render grouped table + drill-down tip, or emit --json (array_groups + constituent runs)"]
```

## Functional requirements

### R-01: Zero-subprocess scheduler metadata capture
Add a Python standard-library-only module `src/pubrun/capture/scheduler.py` exporting `get_scheduler_info(config: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]`:
- Inspect `os.environ` only (never spawn subprocesses).
- Trim surrounding whitespace from observed environment values and treat empty/whitespace-only strings as absent.
- Detect Slurm when `SLURM_JOB_ID` or `SLURM_ARRAY_JOB_ID` is non-empty.
- Return a compact dictionary containing only non-empty observed fields plus `capture_state`:
  - `kind`: `"slurm"`
  - `job_id`: `SLURM_JOB_ID` (string, if present)
  - `array_job_id`: `SLURM_ARRAY_JOB_ID` (string, if present)
  - `array_task_id`: `SLURM_ARRAY_TASK_ID` (string, if present)
  - `array_task_count`: integer parsed from `SLURM_ARRAY_TASK_COUNT` (if valid non-negative integer; omit malformed or negative values without failing capture)
  - `job_name`: `SLURM_JOB_NAME` (string, if present; pass through `src/pubrun/capture/redaction.py::_redact_value_string_heuristics` when `[redaction].env_enabled` is true so accidental secret tokens embedded in a job name cannot leak into `manifest.json` or `.pubrun.lock`)
  - `partition`: `SLURM_JOB_PARTITION` (string, if present)
  - `capture_state`: `{"status": "complete"}`
- Return `None` when no supported scheduler environment variables are set, so non-HPC manifests omit the `scheduler` section completely and remain structurally identical to existing manifests.
- **Universal user-supplied run grouping (`run.group_id`):**
  - Support optional `run.group_id` (`string | null`) resolved by precedence: explicit `pubrun.start(group="...")` / API `core.group` > `PUBRUN_GROUP` environment variable > `[core].group` config key (trimmed; blank treated as unset).
  - Emit `"group_id"` inside `manifest["run"]` and `.pubrun.lock` only when non-empty (omitted when unset so non-grouped manifests remain identical), and preserve `lock_data["group_id"]` in `close_out_crashed_run()`.
  - Grouping in `pubrun status` collapses runs sharing `("group", r.group_id)` alongside `(r.scheduler_kind, r.array_job_id)` (with explicit `group_id` taking precedence when set), and `--job <ID>` matches `r.array_job_id == ID or r.job_id == ID or r.group_id == ID`.
- **Tracker wiring and bootstrap ordering (`src/pubrun/tracker.py`):**
  - Initialize `self.scheduler_data: Optional[Dict[str, Any]] = None` in `Run.__init__` alongside the other capture-section attributes so Ghost Mode and partial runs never fail with `AttributeError`.
  - Register `get_scheduler_info` in `_LAZY_DEPS` to preserve lazy loading and monkeypatch seams.
  - Capture `self.scheduler_data` inside its own isolated `try/except` guard in `Run._bootstrap_engines()` **before** `self._write_lock_file()` runs (`src/pubrun/tracker.py:1001`), so `.pubrun.lock` always receives the compact `scheduler` subset (`kind`, `job_id`, `array_job_id`, `array_task_id`, `job_name`, omitting absent keys) when non-`None`.
  - Include `"scheduler": self.scheduler_data` in `Run.to_manifest_dict()` only when `self.scheduler_data is not None`.
- **Crashed-run closeout preservation (`src/pubrun/status.py::close_out_crashed_run`):**
  - When `close_out_crashed_run()` synthesizes a fallback `manifest.json` from `.pubrun.lock` (because no startup `manifest.json` existed) and `lock_data.get("scheduler")` is a valid dict with a string `kind`, copy the valid scheduler fields into `manifest["scheduler"]` with `"capture_state": {"status": "partial"}` so auto-closing a crashed Slurm task never strips its scheduler metadata.

### R-02: Manifest schema extension
Add an optional `"scheduler"` top-level property to `schemas/manifest.schema.json` (which sets `additionalProperties: false`) referencing `$defs.scheduler_section`:
- `$defs.scheduler_section` sets `"type": "object"`, `"additionalProperties": false`, `"required": ["kind", "capture_state"]`.
- Properties:
  - `kind`: string enum `["slurm", "pbs", "lsf", "sge", "unknown"]`
  - `job_id`: string or null (optional)
  - `array_job_id`: string or null (optional)
  - `array_task_id`: string or null (optional)
  - `array_task_count`: integer with `"minimum": 0`, or null (optional)
  - `job_name`: string or null (optional)
  - `partition`: string or null (optional)
  - `capture_state`: `{"$ref": "#/$defs/capture_state"}`
- Existing manifests without `"scheduler"` remain 100% valid, and both full manifests and partial crash-closeout manifests with `"scheduler"` validate cleanly.
- Add optional `"group_id": {"type": ["string", "null"]}` under `$defs.run.properties` (omitted when unset so existing manifests remain unchanged).

### R-03: Scheduler extraction and legacy fallback in `RunInfo`
In `src/pubrun/status.py::RunInfo`:
- Add attributes `scheduler_kind`, `job_id`, `array_job_id`, `array_task_id`, `job_name` (all `Optional[str]`, default `None`).
- Populate from `manifest["scheduler"]` in `_load_from_manifest()`, from `lock_data["scheduler"]` in `_load_from_lock()`, and as a fallback from `manifest["scheduler"]` (or legacy `environment.variables`) in `_enrich_from_manifest()` when `.pubrun.lock` did not include `scheduler` (for example, a running job started by an older `pubrun` version). Coerce only non-empty strings (ignoring malformed non-string types without crashing).
- **Retroactive fallback for legacy manifests without `manifest["scheduler"]`:**
  - Read `manifest["environment"]["variables"]`:
    1. **Canonical manifest schema format (list of entry objects, per `schemas/manifest.schema.json` `$defs.environment_section` and `src/pubrun/capture/redaction.py::redact_env_vars`):** iterate dicts matching `entry.get("name")` in `{"SLURM_ARRAY_JOB_ID", "SLURM_ARRAY_TASK_ID", "SLURM_JOB_ID", "SLURM_JOB_NAME"}` and extract `entry.get("value")` when it is a non-empty plain string or a dict with `representation == "plain"` and a non-empty string `value` (ignoring `"redacted"`, `"hashed"`, or malformed entries).
    2. **Dict fallback (tolerance for hand-crafted or legacy dict fixtures):** if `variables` is a `dict`, inspect the same four keys with the same plain-string or `{"representation": "plain", "value": ...}` extraction and redaction exclusion.
  - When any of `SLURM_JOB_ID` or `SLURM_ARRAY_JOB_ID` is extracted retroactively, set `scheduler_kind = "slurm"`.

### R-04: Rollup grouping and display in `pubrun status`
- **Configuration, environment, and CLI controls:**
  - Add `[display].group_arrays = "auto"` (valid values: `"auto"`, `"always"`, `"never"`) to `src/pubrun/resources/default.toml` (updating the top-of-file environment-variable comment) and wire `PUBRUN_GROUP_ARRAYS` into `src/pubrun/config.py::_resolve_layers` (case-insensitive, trimmed). Unrecognized values in config or `PUBRUN_GROUP_ARRAYS` must log a warning and fall back safely to `"auto"` without crashing.
  - Add `--group` (sets `"always"`) and `--no-group` (sets `"never"`) to `pubrun status` writing to the same destination via `store_const` (NOT `add_mutually_exclusive_group()`), so passing both flags lets the **last flag win** (matching `pubrun`'s `--color`/`--no-color` convention in `src/pubrun/__main__.py`).
  - Precedence (highest to lowest): `--job <ID>` (always ungrouped) > CLI `--group` / `--no-group` (last flag wins) > `PUBRUN_GROUP_ARRAYS` > `[display].group_arrays` > built-in `"auto"`.
- **Grouping rules:**
  - Apply non-limit filters (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`) before grouping.
  - Under `"auto"` (default): collapse runs sharing `(scheduler_kind, array_job_id)` where `array_job_id` is non-empty and at least 2 matching runs share that key. Single-task matches remain normal standalone rows.
  - Under `"always"`: collapse any matching run with a non-empty `array_job_id` (even count 1).
  - Under `"never"`, `--no-group`, `--job <ID>`, or `-v`/`--verbose`: render flat ungrouped rows (or verbose blocks; in `-v` and `render_inspect`, print a `Scheduler:` detail line when scheduler metadata is present).
- **Rollup row rendering and accessibility (`src/pubrun/status.py`):**
  - Sanitize control characters and ANSI escape sequences when rendering `array_job_id`, `array_task_id`, `job_id`, and `job_name` to the terminal.
  - `#` column: display plain ASCII `arr` for rollup rows (widening the `#` column to at least 3 characters when rollup rows are present). Standalone rows must retain their exact 1-based recency index from `all_runs` (unfiltered, ungrouped) so `pubrun show <N>` continues to match the displayed number.
  - `RUN ID` column: display `array_job_id` (styled bold cyan when color is enabled), expanding the `RUN ID` column width up to 16 characters when needed so 8-10 digit Slurm job IDs are not truncated into unusable prefixes.
  - `SCRIPT` column: display `<script> (<job_name>) (N tasks)` when all tasks share one script and a distinct non-empty `job_name`; `<script> (N tasks)` when `job_name` is absent or equals `<script>`; or `<most_recent_script> (+K more) (N tasks)` when tasks span multiple distinct scripts.
  - `COMMIT` column: shared 7-character short commit when all tasks share one non-null commit, `-` when all tasks have no commit, or `mixed` when tasks differ.
  - `STARTED` column: latest task `started_at_utc` formatted via `_format_timestamp` (honoring `--utc`).
  - `STATUS` column: compact per-status task counts across all observed statuses (`completed`, `running`, `failed`, `crashed`, `interrupted`, `broken pipe`, `ghost`), using configured icons/colors when `use_icons()` is true (e.g. `424 ✓, 48 ▶, 2 ✗`) and plain ASCII status labels when `use_icons()` is false (e.g. `424 ok, 48 run, 2 fail`, never relying on color alone or emitting raw Unicode glyphs when piped or under `PUBRUN_ICONS=never`). Compute `STATUS` column width dynamically from visible width (stripping ANSI escapes) so subsequent columns stay aligned.
  - `EXIT` column: count of tasks with a non-zero integer `exit_code` (formatted with a distinct suffix such as `<N>!` so a failure count is never confused with a single-run exit code, expanding column width if needed), or `-` when zero tasks have a non-zero exit code.
  - `ELAPSED` column: maximum non-null task `elapsed` formatted via `[display].elapsed_format`, or `-` if all tasks have `elapsed is None`.
- **Ordering, limiting, and discovery hint:**
  - Order rollup rows alongside standalone runs by most recent `started_at_utc` descending (Coordinated Universal Time (UTC) epoch float, `None` last).
  - When `-n N` (`--limit N`) is passed with grouping active, limit the top-level items (rollups + standalone runs) to `N` (`N == 0` yields zero items, failing closed) in both text table mode (reporting the total run count in the summary footer) and `--json` mode (per `R-06` and `OQ-01`).
  - When at least one array rollup row is displayed, append a discovery hint citing an actual displayed array ID: `Tip: pass --job <array_id> to inspect individual tasks in a scheduler array.` (amended from `"in a Slurm array"` by plan `1vjfcg`).

### R-05: Drill-down with `--job <JOB_ID>`
- Add `--job JOB_ID` to `pubrun status` and `job_id: Optional[str] = None` to `src/pubrun/status.py::filter_runs`:
  - Matches runs where `r.array_job_id == JOB_ID` or `r.job_id == JOB_ID` (exact string match after trimming whitespace on `JOB_ID`; empty/whitespace-only `--job` matches zero runs).
  - Reject `--job` combined with a positional `RUN` selector (`pubrun status --job <ID> <RUN>`) with exit `2` and an `[ERROR]` message to stderr rather than silently ignoring `--job`.
  - Automatically renders ungrouped task rows with a right-aligned `TASK` column (width `max(4, max_task_id_len)`, showing `array_task_id` or `-`) while preserving `#` recency indices from `all_runs`.
  - Sorts tasks ascending numerically by `int(array_task_id)` for non-negative integer task IDs (so `2` precedes `10`), placing non-numeric or missing `array_task_id` entries afterward ordered by `started_at_utc` descending, with `started_at_utc` descending as tie-breaker when two runs share the same `array_task_id`.
  - Composes cleanly with `-s`/`--status`, `-S`/`--not-status`, `--exit-code`, `-f`/`--filter`, `-F`/`--not-filter`, `--older-than`, `-n`/`--limit`, `-v`/`--verbose`, `--utc`, and `--json`.
  - Prints a concise header showing job ID, shared/latest job name (if present), and task status breakdown.
  - When `--job <JOB_ID>` matches zero runs, exits `0` and prints a clear message distinguishing an empty output directory from `"0 of N runs matched job '<JOB_ID>'."` (or emits `{"total_runs": N, "matched_runs": 0, "runs": []}` under `--json`).

### R-06: `--json` schema compatibility and test isolation
- `pubrun status --json` must emit strict Request for Comments (RFC) 8259 JSON (`allow_nan=False`, via `src/pubrun/__main__.py::_dump_strict_json`) retaining `total_runs`, `matched_runs`, and `runs`.
- Each serialized run object in `runs` (and single-run `pubrun status <RUN> --json`) omits `"scheduler"` when the run has no scheduler metadata (preserving backward compatibility for non-HPC runs), and includes `"scheduler": {"kind": ..., "job_id": ..., "array_job_id": ..., "array_task_id": ..., "job_name": ...}` (with `null` for absent optional string fields) when scheduler metadata is present.
- When array grouping is active (`"auto"` or `"always"`, and NOT `--no-group` or `--job`) and at least one group exists, add an `"array_groups"` list to the top-level JSON payload; each element carries:
  - `kind` (`str`)
  - `array_job_id` (`str`)
  - `job_name` (`str | null`)
  - `task_count` (`int`)
  - `statuses` (`dict[str, int]`, status label to count)
  - `latest_started_at_utc` (`float | null`)
  - `max_elapsed_seconds` (`float | null`)
  - `commits` (`list[str]`, sorted unique non-null commit hashes)
- Omit `"array_groups"` when grouping is inactive (`--no-group`, `group_arrays = "never"`, or `--job`) or when zero groups are formed.
- **Grouped `-n N` (`--limit N`) semantics in `--json` (per `OQ-01`):** When array grouping is active (`"auto"` or `"always"`, and NOT `--no-group` or `--job`) and `-n N` is supplied, `-n N` caps the combined top-level items (`array_groups` plus standalone runs, ordered by most recent `started_at_utc` descending) to at most `N` items (`N == 0` yields zero groups and zero runs, failing closed), matching text table mode. Every constituent task run of each selected array group is included in `payload["runs"]`, `array_groups` entries carry untruncated counts and statuses across all matching tasks of each selected group, and `matched_runs == len(payload["runs"])` (which may exceed `N` when selected items include multi-task arrays). Passing `--no-group -n N --json` or `--job <ID> -n N --json` disables grouping and caps `payload["runs"]` strictly to at most `N` individual runs (`matched_runs <= N`); `pubrun status 1 --json` continues to inspect the single most recent run. CLI help and `docs/cli.md` must document that `-n N` caps top-level grouped items when grouping is active and `--no-group -n N` caps individual runs.
- **Test-suite isolation (`tests/conftest.py`):** Update `tests/conftest.py::_isolate_user_config` to strip ambient `SLURM_*`, `PBS_*`, `LSB_*`, `SGE_*`, `JOB_ID`, `JOB_NAME`, and `QUEUE` environment variables for the test session (restoring them on teardown, alongside `PUBRUN_*`; PBS/LSF/SGE variables added by plan `1vjfcg`) so running `pytest` inside a cluster allocation never injects live cluster job IDs into non-scheduler tests.

## Honest limits

- **No scheduler daemon queries:** Because `pubrun` never runs `squeue` or `sacct`, live vs dead status for tasks on remote compute nodes relies on `pubrun`'s existing `.pubrun.lock` Process Identifier (PID) and 48-hour remote-lock heuristic (`src/pubrun/status.py:686-701`), not real-time Slurm queue state.
- **Observed vs submitted tasks:** `pubrun status` only sees tasks that started and created run directories in the scanned output directory; pending or cancelled Slurm array tasks that never started Python are not shown (though `manifest["scheduler"]["array_task_count"]` records Slurm's reported task count for tasks that did start).
- **Legacy manifests without captured Slurm variables:** Retroactive grouping cannot recover Slurm IDs for historical runs recorded with `[capture.environment].mode = "off"`, a narrow allowlist excluding `SLURM_*`, or custom redaction rules that masked `SLURM_*` variables.
- **Scheduler detection scope (amended by plan `1vjfcg`):** Initially Slurm-only in v1; plan `1vjfcg` extended `src/pubrun/capture/scheduler.py::get_scheduler_info` to detect PBS/Torque (`PBS_JOBID`), LSF (`LSB_JOBID`), and SGE (`JOB_ID` plus an SGE marker `SGE_TASK_ID`, `SGE_ROOT`, or `SGE_O_HOST`) with zero subprocess calls, omitting `array_task_count` for PBS, LSF, and SGE. Retroactive legacy fallback from `environment.variables` remains Slurm-only.
- **Single-directory `(kind, array_job_id)` key:** If two distinct Slurm clusters reused the same numeric `SLURM_ARRAY_JOB_ID` inside the exact same output directory, their runs would group together.
- **Non-array Slurm jobs:** Single Slurm jobs (`SLURM_JOB_ID` set, `SLURM_ARRAY_JOB_ID` unset) record `manifest["scheduler"]` and match `--job <JOB_ID>`, but remain standalone rows because they have no `array_job_id`.

## Acceptance criteria

- **AC-01** (Covers `R-01`, `R-02`): A tracked run started with `SLURM_JOB_ID=2352979_42`, `SLURM_ARRAY_JOB_ID=2352979`, `SLURM_ARRAY_TASK_ID=42`, `SLURM_ARRAY_TASK_COUNT=500`, `SLURM_JOB_NAME=rdl-step01A`, and `SLURM_JOB_PARTITION=gpu` records `manifest["scheduler"]` and `.pubrun.lock["scheduler"]` with zero subprocess calls, handles invalid `SLURM_ARRAY_TASK_COUNT` safely, and validates against `schemas/manifest.schema.json`. Evidence: automated pytest test with subprocess mocking and `jsonschema` validation.
- **AC-02** (Covers `R-01`, `R-02`, `R-06`): A non-Slurm run omits `manifest["scheduler"]` and `.pubrun.lock["scheduler"]` and validates against `schemas/manifest.schema.json`; `tests/conftest.py::_isolate_user_config` strips ambient `SLURM_*` variables so non-Slurm tests pass even when `pytest` runs inside a Slurm job. Evidence: automated pytest test verifying manifest keys, schema validation, and ambient `SLURM_*` isolation.
- **AC-03** (Covers `R-01`, `R-02`): Auto-closing a crashed Slurm array run whose run directory has only `.pubrun.lock` (via `close_out_crashed_run()`) preserves `manifest["scheduler"]` with `capture_state.status == "partial"`, validates against `schemas/manifest.schema.json`, and keeps the crashed task grouped in subsequent `pubrun status` calls. Evidence: automated pytest test running `close_out_crashed_run()` and `jsonschema` validation.
- **AC-04** (Covers `R-03`): Legacy manifests without `manifest["scheduler"]` whose `manifest["environment"]["variables"]` uses the canonical list-of-dicts format (`[{"name": "SLURM_ARRAY_JOB_ID", "value": {"representation": "plain", "value": "2352979"}, "source": "process"}, ...]`) group identically in `pubrun status`, ignore redacted/hashed entries, and also tolerate dict-format fixtures; live running Slurm tasks with only `.pubrun.lock` group alongside finalized tasks. Evidence: automated unit and CLI tests covering list format, redacted entries, dict fallback, and live lock files.
- **AC-05** (Covers `R-04`): `pubrun status` with 5 tasks sharing `SLURM_ARRAY_JOB_ID=2352979` (3 completed, 1 running, 1 failed) plus 1 standalone run displays 2 rows under default `group_arrays = "auto"` (1 rollup row with `#` = `arr`, `2352979`, task counts, and drill-down tip + 1 standalone row retaining its exact `all_runs` recency index); a single-task array stays flat under `"auto"` and collapses under `"always"` or `--group`. Evidence: CLI tests inspecting rendered rows and verifying `pubrun show <N>` index parity.
- **AC-06** (Covers `R-04`): `--group` and `--no-group` override `PUBRUN_GROUP_ARRAYS` and `[display].group_arrays` with last-flag-wins semantics (`--group --no-group` renders flat, `--no-group --group` renders grouped); invalid `PUBRUN_GROUP_ARRAYS` or config values log a warning and fall back to `"auto"`; `-n N` in grouped text mode caps displayed rows (rollups + standalone) to `N` with accurate total run count in the footer. Evidence: CLI and config unit tests covering precedence, invalid values, and `-n` row limiting.
- **AC-07** (Covers `R-04`): Under `PUBRUN_ICONS=never` or non-TTY piped stdout, rollup rows render plain ASCII status labels with aligned columns and zero raw Unicode glyphs; control characters and ANSI escapes in `SLURM_JOB_NAME` are stripped/sanitized before terminal display; `pubrun status -v` and `pubrun status <RUN>` display a `Scheduler:` detail line. Evidence: CLI tests checking non-TTY/no-icons output, ANSI-injection fixture, and verbose/inspect rendering.
- **AC-08** (Covers `R-05`): `pubrun status --job 2352979` displays matching array tasks ungrouped with a right-aligned `TASK` column sorted numerically (`2` before `10`, non-numeric fallback after), preserves `all_runs` `#` indices, composes with `-s failed` and other run filters, prints a clear zero-match message when no runs match `--job <unknown>`, and exits `2` when `--job` is combined with a positional `RUN` selector. Evidence: CLI tests covering sorting, filtering, zero-match output, and exit-2 rejection.
- **AC-09** (Covers `R-06`): `pubrun status --json` emits strict RFC 8259 JSON with per-run `scheduler` on Slurm runs (omitted on non-Slurm runs) and `array_groups` rollup metadata when grouping is active, and omits `array_groups` under `--no-group` or `--job <ID>`; with grouping active on a 5-task array plus 2 older standalone runs, `-n 2 --json` selects the 2 newest top-level items (the 5-task array group with untruncated `task_count == 5` plus 1 standalone run, with `matched_runs == len(runs) == 6`), `-n 0 --json` returns zero runs and omits `array_groups`, and `--no-group -n 2 --json` caps `runs` strictly to 2 individual runs (`matched_runs == 2`, no `array_groups`). Evidence: CLI tests parsing stdout with `json.loads` and asserting exact keys, counts, and types.

## Decisions

- **Default `group_arrays = "auto"` (group when >= 2 tasks share an `array_job_id`):** Keeps non-Slurm and single-task runs unchanged while collapsing 500-task Slurm arrays out of the box without forcing users to remember a flag.
- **Zero scheduler CLI calls (`squeue`/`sacct`):** Reading `os.environ` costs microseconds and never hangs a job or `pubrun status` when Slurm's controller (`slurmctld`) is busy or unreachable.
- **Capture `scheduler` before `_write_lock_file()` and preserve on crash closeout:** Ensures live running tasks and dead-PID crashed tasks remain grouped consistently throughout their entire lifecycle.
- **Last-flag-wins `--group` / `--no-group` (not `add_mutually_exclusive_group()`):** Matches `pubrun`'s `--color`/`--no-color` convention and lets shell aliases or wrapper scripts override an earlier flag cleanly.
- **Plain ASCII `arr` marker and `use_icons=False` status labels:** Preserves screen-reader and piped-output readability and avoids non-ASCII glyphs on non-UTF-8 terminals.
- **Grouped-item `-n N` cap in `pubrun status --json` (`OQ-01`):** Because `pubrun status --json` is still `[Unreleased]` (`CHANGELOG.md:14`), adopting grouped-item `-n N` in `--json` establishes text/JSON parity from day one, keeps `--json` a pure output-format flag, prevents silently truncated `array_groups` counts, and shares one selection pipeline across text and JSON while preserving `--no-group -n N --json`, `pubrun status 1 --json`, and `--job <ID> -n N --json` as explicit bounded-run escape hatches.
- **Irreversible published commitments:** Once released, the top-level `"scheduler"` manifest schema section (`schemas/manifest.schema.json` `$defs.scheduler_section`), `.pubrun.lock["scheduler"]` keys, CLI flags (`--job`, `--group`, `--no-group`), `--json` `"scheduler"` and `"array_groups"` schemas, and `[display].group_arrays` / `PUBRUN_GROUP_ARRAYS` become published public contracts within manifest schema `1.0` and cannot be changed incompatibly without a schema version bump or deprecation cycle.

## Open questions

### OQ-01: `-n` / `--limit` semantics in `pubrun status --json` when array grouping is active
- Status: resolved
- Blocking: yes
- Owner: maintainer
- Finding: SR-004
- Question: When a user runs `pubrun status -n N --json` while array grouping is active (`[display].group_arrays = "auto"` or `"always"`, without `--no-group` or `--job`), should `-n N` cap `payload["runs"]` to at most `N` individual runs (preserving strict `matched_runs <= N` backward compatibility) or cap the top-level grouped display items (`array_groups` + standalone runs) to `N` (returning all constituent tasks of those groups in `payload["runs"]`, which can exceed `N`)?
- Options: (1) Run-level cap in `--json` (`payload["runs"]` always has at most `N` individual runs and `matched_runs <= N`, and `"array_groups"` summarizes only those `N` runs; guarantees bounded JSON payload size, but silently truncates `array_groups` counts/statuses whenever an array exceeds `N` tasks, drops `array_groups` at `-n 1` under `"auto"`, diverges from text mode, and offers no flag to request the top `N` grouped items in JSON), or (2) Grouped-item cap in `--json` (`-n N` caps the combined top-level items of `array_groups` plus standalone runs to `N`, matching text mode, and puts all constituent tasks of those `N` items into `payload["runs"]`; keeps `array_groups` untruncated and accurate, keeps `--json` a pure output-format flag, and provides `--no-group -n N --json` for a strict `N`-run cap, at the cost that `matched_runs` and `len(runs)` can exceed `N` when large Slurm arrays are among the top `N` items).
- Recommendation: Option 2 (updated from Option 1 after UX analysis and verifying in `CHANGELOG.md:14` and commit `9d79ed4` that `pubrun status --json` is still `[Unreleased]` with no published external script contract to break; Option 2 preserves text/JSON parity, prevents silently wrong truncated `array_groups` counts, and retains clean escape hatches via `--no-group -n N --json`, `pubrun status 1 --json`, and `--job <ID> -n N --json`; recommendation strength updated from `medium` on Option 1 to `strong` on Option 2).
- Resolution or deferral rationale: Pending human decision on public machine-readable JSON contract before approval. RESOLVED 2026-11-28 by the user via /askme: Option 2 (grouped-item cap in `--json`: `-n N` caps top-level grouped items of `array_groups` plus standalone runs to `N`, matching text mode, and includes all constituent tasks of those `N` items in `payload["runs"]`, with `--no-group -n N --json` for a strict `N`-run cap). No reason was given.
