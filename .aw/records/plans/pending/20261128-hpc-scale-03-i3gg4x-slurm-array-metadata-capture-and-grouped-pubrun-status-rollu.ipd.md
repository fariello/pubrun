# IPD: Slurm array metadata capture and grouped pubrun status rollup

- Date: 2026-11-28
- Kind: child
- Concern: On High-Performance Computing (HPC) clusters, a Slurm job array produces hundreds of `pubrun-*` run directories in one output directory. `pubrun status` renders each task individually, drowning out non-array runs and obscuring job-level health, while `manifest.json` and `.pubrun.lock` lack a dedicated compact scheduler section independent of `[capture.environment]`.
- Scope: Implement Spec `rnh8y4` (`.aw/records/specs/to-review/20261128-rnh8y4-01-rnh8y4-slurm-array-grouping.spec.md`): add stdlib-only `src/pubrun/capture/scheduler.py`, record optional `scheduler` metadata in `manifest.json` (with `schemas/manifest.schema.json` update) and `.pubrun.lock`, add retroactive Slurm extraction plus grouped rollup rendering and `--job <ID>` drill-down in `src/pubrun/status.py`, `src/pubrun/report/output.py`, `src/pubrun/config.py`, `src/pubrun/resources/default.toml`, and `src/pubrun/__main__.py`, add tests, and update docs.
- Scope-Paths: src/pubrun/capture/scheduler.py, src/pubrun/tracker.py, src/pubrun/config.py, src/pubrun/resources/default.toml, src/pubrun/report/output.py, src/pubrun/status.py, src/pubrun/__main__.py, schemas/manifest.schema.json, tests/test_slurm_grouping.py, tests/test_manifest_schema.py, docs/cli.md, docs/configuration.md, docs/manifest.md
- Item-Dependencies: executed:ci6r5f
- Status: to-review
- Short-Description: Capture compact scheduler job/array metadata and group Slurm arrays in pubrun status
- Work-Kind: feature
- Priority: high
- Set: hpc-scale
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: i3gg4x

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (aw set): Authored review-ready HPC feature IPDs for Set hpc-scale
- 2026-11-28 draft (Antigravity): created.

## Goal

Record compact, zero-subprocess Slurm job and array metadata in both `manifest.json` and `.pubrun.lock`, collapse multi-task Slurm arrays into readable rollup rows in `pubrun status` (including retroactively for existing manifests), and provide `--job <ID>` drill-down with a right-aligned `TASK` column and `--group`/`--no-group` controls.

### Scheduler capture and status grouping flow

```mermaid
flowchart TD
    ENV["os.environ (SLURM_JOB_ID / SLURM_ARRAY_JOB_ID / SLURM_ARRAY_TASK_ID / SLURM_JOB_NAME)"] --> CAP["capture/scheduler.py::get_scheduler_info()"]
    CAP --> MAN["Optional manifest['scheduler'] + .pubrun.lock['scheduler']"]
    MAN --> INFO["RunInfo extracts scheduler (with legacy environment.variables fallback)"]
    INFO --> MODE{"--job ID passed?"}
    MODE -->|"Yes"| DRILL["Filter to job/array ID + sort numerically by array_task_id + TASK column"]
    MODE -->|"No"| GRP{"Grouping enabled and array count >= 2?"}
    GRP -->|"Yes"| ROLLUP["Collapse into 1 rollup row (counts per status + max elapsed) + drill-down tip"]
    GRP -->|"No"| FLAT["Render standard flat table"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Zero-subprocess scheduler capture and schema

- [ ] E-01 Create `src/pubrun/capture/scheduler.py`, update `schemas/manifest.schema.json`, and wire `src/pubrun/tracker.py` (Spec `rnh8y4` `R-01`, `R-02`):
  - Implement `get_scheduler_info(config: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]` inspecting only `os.environ` (zero subprocess calls): when `SLURM_JOB_ID` or `SLURM_ARRAY_JOB_ID` is non-empty, return `{"kind": "slurm", ...}` with non-empty `job_id`, `array_job_id`, `array_task_id`, `array_task_count` (int when parseable), `job_name`, `partition`, and `capture_state: {"status": "complete"}`. Return `None` when no scheduler env vars are set.
  - Add optional top-level `"scheduler"` property referencing `$defs.scheduler_section` (`additionalProperties: false`, `kind` enum `["slurm", "pbs", "lsf", "sge", "unknown"]`) to `schemas/manifest.schema.json`.
  - Wire `self.scheduler_data = get_scheduler_info(self.config)` in `src/pubrun/tracker.py::Run._bootstrap_engines`, emit `"scheduler"` in `to_manifest_dict()` only when non-`None`, and write the compact subset (`kind`, `job_id`, `array_job_id`, `array_task_id`, `job_name`) into `.pubrun.lock` in `Run._write_lock_file()`.
  - Depends on: none
  - Expected outcome: Slurm runs record compact `scheduler` metadata in `manifest.json` and `.pubrun.lock`; non-Slurm manifests omit `scheduler` and remain unchanged.
  - Execution state: pending

- [ ] E-02 Add `[display].group_arrays` config key and `PUBRUN_GROUP_ARRAYS` env var:
  - Add `group_arrays = "auto"` (`"auto"`, `"always"`, `"never"`) under `[display]` in `src/pubrun/resources/default.toml`.
  - Wire `PUBRUN_GROUP_ARRAYS` into `src/pubrun/config.py::_resolve_layers` under `"display"`.
  - Add `get_group_arrays_mode() -> str` in `src/pubrun/report/output.py` resolving `PUBRUN_GROUP_ARRAYS` > `[display].group_arrays` > `"auto"`.
  - Depends on: none
  - Expected outcome: `[display].group_arrays` and `PUBRUN_GROUP_ARRAYS` resolve cleanly and appear with provenance in `pubrun show config`.
  - Execution state: pending

### Task group 2: Status extraction, array rollup rendering, and `--job` drill-down

- [ ] E-03 Add scheduler extraction (with legacy fallback), `--job` filtering, and array rollup rendering in `src/pubrun/status.py` (Spec `rnh8y4` `R-03`, `R-04`, `R-05`):
  - Extend `RunInfo` with `scheduler_kind`, `job_id`, `array_job_id`, `array_task_id`, and `job_name`, loaded from `manifest["scheduler"]` or `lock_data["scheduler"]`, falling back to `manifest["environment"]["variables"]` (`SLURM_ARRAY_JOB_ID`, `SLURM_ARRAY_TASK_ID`, `SLURM_JOB_ID`, `SLURM_JOB_NAME`) for older manifests without `scheduler`.
  - Extend `filter_runs()` with `job_id: Optional[str] = None` matching `r.array_job_id == job_id or r.job_id == job_id`.
  - Add `group_array_runs(runs: List[RunInfo], *, mode: str = "auto")` returning an interleaved ordered list of `ArrayGroup` rollups and standalone `RunInfo` items (ordered by most recent `started_at_utc`, grouping when count >= 2 under `"auto"` or >= 1 under `"always"`).
  - Update `render_short_list()` to render rollup rows (`arr` in `#`, `array_job_id` in `RUN ID`, `<script> (<job_name>) (N tasks)` in `SCRIPT`, shared commit or `mixed`, latest start, per-status icon/color counts, failure count, max elapsed via `[display].elapsed_format`, and `--job <id>` drill-down tip) and to render a right-aligned `TASK` column sorted numerically by `array_task_id` when drilling down via `--job <ID>`.
  - Depends on: E-01, E-02
  - Expected outcome: 500-task Slurm arrays collapse into 1 readable rollup row while standalone runs keep accurate recency indices and `--job <ID>` drills down to numerically sorted tasks.
  - Execution state: pending

- [ ] E-04 Wire `--job`, `--group`, `--no-group`, and `--json` `array_groups` in `src/pubrun/__main__.py` (Spec `rnh8y4` `R-04`, `R-05`, `R-06`):
  - Add `--job JOB_ID`, `--group`, and `--no-group` to `status_parser` and pass them into `_run_status`.
  - Include optional `"scheduler"` in `_serialize_run_info()` when present, and include `"array_groups"` in `pubrun status --json` output when grouping is active and at least one group exists.
  - Depends on: E-03
  - Expected outcome: `pubrun status`, `pubrun status --no-group`, `pubrun status --job <ID>`, `pubrun status --job <ID> -s failed`, and `pubrun status --json` all function end-to-end.
  - Execution state: pending

### Task group 3: Behavioral tests, schema validation, and documentation sync

- [ ] E-05 Add tests in `tests/test_slurm_grouping.py` and `tests/test_manifest_schema.py`, update docs, and run validation:
  - Test `get_scheduler_info()` with and without Slurm env vars (asserting zero subprocess calls), `.pubrun.lock` scheduler capture on live runs, schema validation for Slurm and non-Slurm manifests in `tests/test_manifest_schema.py`, legacy `environment.variables` fallback, `group_arrays` (`auto`/`always`/`never`), CLI `--group` / `--no-group` / `--job <ID>` / `--job <ID> -s failed`, numeric `TASK` sorting, recency-index preservation on standalone runs, and `--json` `array_groups` output.
  - Update `docs/cli.md`, `docs/configuration.md`, and `docs/manifest.md` (zero Unicode em or en dashes).
  - Run all commands in `## Required tests / validation`.
  - Depends on: E-04
  - Expected outcome: All new and existing tests, JSON Schema validation, and 3-platform `mypy` pass with exit `0`.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `schemas/manifest.schema.json` enforces `"additionalProperties": false` on the root manifest object and is gated by `tests/test_manifest_schema.py::test_full_manifest_conforms_to_schema`.
- `src/pubrun/tracker.py::Run._write_lock_file` writes `.pubrun.lock` immediately after `get_invocation` and `get_git` so live processes appear in `pubrun status` before finalization.
- `src/pubrun/status.py::render_short_list` uses right-aligned numeric columns, `use_color()`, `use_icons()`, and `get_elapsed_format()` with zero `DIM` escapes.
- `src/pubrun/__main__.py::_serialize_run_info` and `_dump_strict_json` produce RFC 8259 JSON for `pubrun status --json`.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `HPC-03` | hpc-scale; readability | High | Low (`additive`) | HPC User | 500-task Slurm arrays flood `pubrun status` with individual rows and cannot group reliably when `[capture.environment]` is suppressed or tasks are still running. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/capture/scheduler.py`, `schemas/manifest.schema.json`, `src/pubrun/tracker.py`): Capture compact zero-subprocess Slurm metadata in `manifest.json` and `.pubrun.lock`.
2. `E-02` (`src/pubrun/resources/default.toml`, `src/pubrun/config.py`, `src/pubrun/report/output.py`): Add `[display].group_arrays` and `PUBRUN_GROUP_ARRAYS`.
3. `E-03` (`src/pubrun/status.py`): Extract scheduler metadata (with legacy env fallback), filter by `job_id`, group Slurm arrays, and render rollup + `TASK` drill-down views.
4. `E-04` (`src/pubrun/__main__.py`): Add `--job`, `--group`, `--no-group`, and `--json` `scheduler`/`array_groups` output.
5. `E-05` (`tests/test_slurm_grouping.py`, `tests/test_manifest_schema.py`, `docs/cli.md`, `docs/configuration.md`, `docs/manifest.md`): Add behavioral and schema tests, sync docs, and run validation.

## Deferred / out of scope (with reason)

- Non-Slurm array grouping (PBS/LSF/SGE) is deferred until real cluster fixtures are gathered; `scheduler.kind` already reserves those enum values in `schemas/manifest.schema.json`.
- Live `squeue`/`sacct` queries are excluded by Spec `rnh8y4` Non-goals to avoid hangs when `slurmctld` is overloaded.

## Scope check

- Over-scope: none. Every listed file directly implements, validates, or documents Spec `rnh8y4`.
- Under-scope: none. Capture, lock-file liveness grouping, legacy fallback, schema, CLI flags, JSON output, tests, and docs are all covered.

## Required tests / validation

1. `python3 -m pytest tests/test_slurm_grouping.py tests/test_manifest_schema.py tests/test_status.py tests/test_cli_seams.py -m "not slow" -v`
2. `python3 -m pytest tests/test_slurm_grouping.py tests/test_status.py -m "not slow" -v -p randomly`
3. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`

## Spec / documentation sync

- Governing spec: `.aw/records/specs/to-review/20261128-rnh8y4-01-rnh8y4-slurm-array-grouping.spec.md` (`rnh8y4`).
- User-facing docs updated in `E-05`: `docs/cli.md`, `docs/configuration.md`, `docs/manifest.md`.

## Open questions

None. All capture fields, schema rules, grouping defaults, and drill-down flags are resolved in Spec `rnh8y4`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output of a fresh subprocess run with `SLURM_JOB_ID=2352979_7`, `SLURM_ARRAY_JOB_ID=2352979`, `SLURM_ARRAY_TASK_ID=7`, and `SLURM_JOB_NAME=rdl-step01A` (exercising `src/pubrun/capture/scheduler.py::get_scheduler_info` and `src/pubrun/tracker.py` modified in `E-01`), showing `manifest["scheduler"]` populated, validating against `schemas/manifest.schema.json`, and a non-Slurm run omitting `scheduler`.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted output of `pubrun show config` / `get_group_arrays_mode()` (exercising `src/pubrun/report/output.py` and `src/pubrun/config.py` modified in `E-02`) verifying default `"auto"`, `.pubrun.toml` override, and `PUBRUN_GROUP_ARRAYS` precedence.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output of rendering `src/pubrun/status.py::render_short_list` (updated in `E-03`) on a mixed set of 5 Slurm array tasks (including 1 legacy manifest using `environment.variables`) + 1 standalone run, showing 1 rollup row + 1 standalone row in grouped mode and 5 task rows with right-aligned `TASK` column in drill-down mode.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted CLI output of `pubrun status`, `pubrun status --no-group`, `pubrun status --job 2352979`, `pubrun status --job 2352979 -s failed`, and `pubrun status --json` exercising `src/pubrun/__main__.py` updated in `E-04`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted runner output of Commands 1, 2, and 3 (`pytest`, `pytest -p randomly`, and 3-platform `mypy`) exiting `0`, plus diff check confirming zero Unicode em/en dashes in added lines of `docs/cli.md`, `docs/configuration.md`, and `docs/manifest.md`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: The 13 Scope-Paths span capture, schema, config, status renderer, CLI flags, tests, and docs for one cohesive vertical slice (Slurm array rollup + drill-down) organized into 5 focused E-items; keeping capture and renderer in one child plan guarantees the schema contract, lock-file shape, and CLI flags ship together without dead metadata.

Execution contract (applies once approved by a human):
1. All open questions are resolved; do not execute until `Status: approved` is recorded by the human.
2. **Scope fence:** Modify only the files listed in `Scope-Paths`. Do not expand scope; if additional files are needed, stop and report.
3. **Validation honesty:** Paste actual runner output for every `V-*` item; never claim tests or checks passed without running them.
4. **Commit hygiene:** Commit only files modified by this plan through `aw commit i3gg4x -- <paths>`; never use `git add -A`/`-a` and never push without explicit human instruction.
5. **Post-gate lifecycle move:** After all `E-*` items are `performed` and all `V-*` items are `pass`, run `aw ipd lint --phase pre-transition` and finalize via `aw ipd finalize` (or `git mv` to `.aw/records/plans/executed/`, `Status: executed`, and dated `## Workflow history` line).
