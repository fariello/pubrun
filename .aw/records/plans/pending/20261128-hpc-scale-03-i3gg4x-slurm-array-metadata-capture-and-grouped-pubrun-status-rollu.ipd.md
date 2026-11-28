# IPD: Slurm array metadata capture and grouped pubrun status rollup

- Date: 2026-11-28
- Kind: child
- Concern: On High-Performance Computing (HPC) clusters, a Slurm job array produces hundreds of `pubrun-*` run directories in one output directory. `pubrun status` renders each task individually, drowning out non-array runs and obscuring job-level health, while `manifest.json` and `.pubrun.lock` lack a dedicated compact scheduler section independent of `[capture.environment]`.
- Scope: Implement Spec `rnh8y4` (`.aw/records/specs/to-review/20261128-rnh8y4-01-rnh8y4-slurm-array-grouping.spec.md`): add standard-library-only `src/pubrun/capture/scheduler.py`, record optional `scheduler` metadata in `manifest.json` (with `schemas/manifest.schema.json` update) and `.pubrun.lock`, add retroactive Slurm extraction (supporting both canonical list and dict `environment.variables`) plus grouped rollup rendering and `--job <ID>` drill-down in `src/pubrun/status.py`, `src/pubrun/report/output.py`, `src/pubrun/config.py`, `src/pubrun/resources/default.toml`, and `src/pubrun/__main__.py`, add tests in new `tests/test_slurm_grouping.py` and existing `tests/test_manifest_schema.py`, and synchronize CLI, configuration, manifest, HPC, functional specification, and architecture documentation.
- Scope-Paths: src/pubrun/capture/scheduler.py, src/pubrun/tracker.py, src/pubrun/config.py, src/pubrun/resources/default.toml, src/pubrun/report/output.py, src/pubrun/status.py, src/pubrun/__main__.py, schemas/manifest.schema.json, tests/test_slurm_grouping.py, tests/test_manifest_schema.py, docs/cli.md, docs/configuration.md, docs/manifest.md, docs/hpc.md, docs/functional_spec.md, docs/architecture.md
- Item-Dependencies: executed:ci6r5f
- Status: approved
- Readiness: go-pending-approval
- Review-Depth: standard
- Short-Description: Capture compact scheduler job/array metadata and group Slurm arrays in pubrun status
- Work-Kind: feature
- Priority: high
- From-Spec: rnh8y4
- Set: hpc-scale
- Order: 3
- Highest E allocated: 05
- Author: Antigravity
- Id: i3gg4x
- Approval: 2026-11-28, human ("approved"): Human approved Set hpc-scale IPDs in chat ('3. Review, approve, exec')

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 approved (aw set, --by-human): Human approved Set hpc-scale IPDs in chat ('3. Review, approve, exec')
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008
- 2026-11-28 to-review (aw set): Authored review-ready HPC feature IPDs for Set hpc-scale
- 2026-11-28 draft (Antigravity): created.

## Goal

Record compact, zero-subprocess Slurm job and array metadata in both `manifest.json` and `.pubrun.lock`, collapse multi-task Slurm arrays into readable rollup rows in the `pubrun status` command-line interface (CLI) command (including retroactively for existing manifests), and provide `--job <ID>` drill-down with a right-aligned `TASK` column and `--group`/`--no-group` controls.

### Scheduler capture and status grouping flow

```mermaid
flowchart TD
    ENV["os.environ (SLURM_JOB_ID / SLURM_ARRAY_JOB_ID / SLURM_ARRAY_TASK_ID / SLURM_ARRAY_TASK_COUNT / SLURM_JOB_NAME / SLURM_JOB_PARTITION)"] --> CAP["capture/scheduler.py::get_scheduler_info() (zero subprocesses)"]
    CAP --> MAN["Before _write_lock_file(): optional manifest['scheduler'] + .pubrun.lock['scheduler']"]
    MAN --> INFO["RunInfo extracts scheduler from manifest/lock (fallback: legacy environment.variables list or dict)"]
    INFO --> CLOSE["Apply non-limit filters + safe crashed-run auto-closeout"]
    CLOSE --> MODE{"--job ID passed?"}
    MODE -->|"Yes"| DRILL["Filter to array_job_id or job_id == ID + sort numerically by array_task_id + apply -n + TASK column"]
    MODE -->|"No"| GRP{"Effective group_mode (--group/--no-group last-wins > PUBRUN_GROUP_ARRAYS > [display].group_arrays)"}
    GRP -->|"never"| FLAT["Apply -n + render standard flat table"]
    GRP -->|"auto (count >= 2) or always (count >= 1)"| ROLLUP["Group by (scheduler_kind, array_job_id) + interleave by latest start + apply -n to display rows + drill-down tip"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Zero-subprocess scheduler capture and schema

- [ ] E-01 Create standard-library-only `src/pubrun/capture/scheduler.py`, update `schemas/manifest.schema.json`, and wire `src/pubrun/tracker.py` (`rnh8y4 R-01`, `rnh8y4 R-02`):
  - Create `src/pubrun/capture/scheduler.py` exporting `get_scheduler_info(config: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]` inspecting only `os.environ` (zero subprocess calls, reading only the 6 allowlisted Slurm variables):
    - Strip surrounding whitespace on each read value and treat blank strings as absent.
    - When `SLURM_JOB_ID` or `SLURM_ARRAY_JOB_ID` is non-empty, return `{"kind": "slurm", ..., "capture_state": {"status": "complete"}}` including only non-empty observed fields from `job_id` (`SLURM_JOB_ID`), `array_job_id` (`SLURM_ARRAY_JOB_ID`), `array_task_id` (`SLURM_ARRAY_TASK_ID`), `array_task_count` (`SLURM_ARRAY_TASK_COUNT`, parsed as `int` only when a valid non-negative integer and omitted otherwise), `job_name` (`SLURM_JOB_NAME`), and `partition` (`SLURM_JOB_PARTITION`).
    - Return `None` when neither `SLURM_JOB_ID` nor `SLURM_ARRAY_JOB_ID` is set so non-Slurm manifests remain unchanged.
  - Update `schemas/manifest.schema.json`:
    - Add optional top-level `"scheduler": {"$ref": "#/$defs/scheduler_section"}` to root `"properties"` (leaving root `"required"` unchanged so existing manifests without `"scheduler"` remain valid).
    - Define `$defs.scheduler_section` with `"type": "object"`, `"additionalProperties": false`, `"required": ["kind", "capture_state"]`, `kind` enum `["slurm", "pbs", "lsf", "sge", "unknown"]`, string fields `job_id`, `array_job_id`, `array_task_id`, `job_name`, `partition`, integer field `array_task_count` (`minimum: 0`), and `capture_state` referencing `#/$defs/capture_state`.
  - Wire `src/pubrun/tracker.py`:
    - Register `"get_scheduler_info": ("pubrun.capture.scheduler", "get_scheduler_info")` in `_LAZY_DEPS` so lazy loading and PEP 562 monkeypatch seams stay consistent.
    - Initialize `self.scheduler_data: Optional[Dict[str, Any]] = None` in `Run.__init__` alongside the other section attributes so Ghost Mode and partial runs stay well-formed.
    - In `Run._bootstrap_engines()`, capture `self.scheduler_data = _get_dep("get_scheduler_info")(self.config)` inside its own per-engine `try ... except Exception` guard (recording capture error and leaving `self.scheduler_data = None` on error) **BEFORE `self._write_lock_file()`** so live `.pubrun.lock` files carry scheduler metadata immediately.
    - In `Run._write_lock_file()`, when `isinstance(self.scheduler_data, dict)`, include a compact `"scheduler"` subset (`kind`, `job_id`, `array_job_id`, `array_task_id`, `job_name`, omitting empty keys) in `lock_data`.
    - In `Run.to_manifest_dict()`, emit `"scheduler": self.scheduler_data` only when `isinstance(self.scheduler_data, dict)` (never emitting `"scheduler": null` on non-Slurm runs).
  - Depends on: none
  - Expected outcome: Slurm runs record compact `scheduler` metadata in `manifest.json` and `.pubrun.lock` with zero subprocess calls; non-Slurm manifests omit `scheduler` and remain schema-valid and structurally unchanged.
  - Execution state: pending

- [ ] E-02 Add `[display].group_arrays` config key and `PUBRUN_GROUP_ARRAYS` environment variable (`rnh8y4 R-04`):
  - Add `group_arrays = "auto"` (`"auto"`, `"always"`, `"never"`) under `[display]` in `src/pubrun/resources/default.toml`, and add `PUBRUN_GROUP_ARRAYS` to the header environment-variable comment block in `src/pubrun/resources/default.toml` (keeping all existing tokens checked by `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active`).
  - Wire `PUBRUN_GROUP_ARRAYS` into `src/pubrun/config.py::_resolve_layers` (or `_resolve_layers_with_anchor`) under `"display"` (stripping whitespace and lowercasing; accepting valid values `"auto"`, `"always"`, `"never"`).
  - Add `get_group_arrays_mode() -> str` in `src/pubrun/report/output.py` (mirroring `get_elapsed_format()`) resolving `PUBRUN_GROUP_ARRAYS` > `[display].group_arrays` > `"auto"`, ignoring invalid values cleanly.
  - Depends on: none
  - Expected outcome: `[display].group_arrays` and `PUBRUN_GROUP_ARRAYS` resolve cleanly, ignore invalid values, and appear with provenance in `pubrun show config`.
  - Execution state: pending

### Task group 2: Status extraction, array rollup rendering, and `--job` drill-down

- [ ] E-03 Add scheduler extraction (with canonical list and dict legacy fallback), `--job` filtering, and array rollup rendering in `src/pubrun/status.py` (`rnh8y4 R-03`, `rnh8y4 R-04`, `rnh8y4 R-05`):
  - Extend `RunInfo.__init__` with `scheduler_kind`, `job_id`, `array_job_id`, `array_task_id`, `job_name` (all `Optional[str] = None`), `partition: Optional[str] = None`, and `array_task_count: Optional[int] = None`.
  - Populate scheduler attributes across all three `RunInfo` loading paths: `_load_from_lock` (from `lock_data["scheduler"]`), `_load_from_manifest` (from `manifest["scheduler"]` with legacy fallback), and `_enrich_from_manifest` (filling missing scheduler fields on lock-loaded runs when the startup manifest has them).
  - Implement legacy fallback extraction from `manifest["environment"]["variables"]` handling **BOTH** shapes:
    1. The real canonical `list` shape produced by `src/pubrun/capture/environment.py::get_environment` (`[{"name": "SLURM_ARRAY_JOB_ID", "value": {"representation": "plain", "value": "..."}}, ...]`, supporting raw string `value` too and ignoring redacted/hashed entries where `representation != "plain"`), AND
    2. The `dict` shape (`{"SLURM_ARRAY_JOB_ID": "..." or {"representation": "plain", "value": "..."}}`, ignoring redacted/hashed entries),
    extracting `SLURM_ARRAY_JOB_ID`, `SLURM_ARRAY_TASK_ID`, `SLURM_JOB_ID`, `SLURM_JOB_NAME`, and `SLURM_JOB_PARTITION`, and setting `scheduler_kind = "slurm"` whenever any Slurm job or array ID is found.
  - Extend `filter_runs()` with `job_id: Optional[str] = None` matching `r.array_job_id == job_id or r.job_id == job_id`.
  - Add `ArrayGroup` and `group_array_runs(runs: List[RunInfo], *, mode: str = "auto")` returning an interleaved ordered list of `ArrayGroup` rollups and standalone `RunInfo` items ordered by most recent `started_at_utc`, grouping runs sharing `(scheduler_kind, array_job_id)` when count >= 2 under `"auto"` or count >= 1 under `"always"`, and returning ungrouped runs under `"never"`.
  - Update `render_short_list()` (and integrate cleanly with `render_multi_root_short_list()` from prerequisite `ci6r5f`):
    - Support grouped rollup rows: `arr` in `#` (preserving accurate recency indices `#N` on standalone rows against `all_runs`), non-truncated `array_job_id` in `RUN ID` (widening `RUN ID` dynamically when needed so `--job <array_job_id>` is copy-pasteable), `<script> (<job_name>) (N tasks)` (omitting `(<job_name>)` if absent or identical to `<script>`) in `SCRIPT`, shared short commit or `mixed` in `COMMIT`, latest start timestamp in `STARTED`, compact per-status icon/color counts in dynamically widened `STATUS`, non-zero failure/crash count or `-` in `EXIT`, max task elapsed via `[display].elapsed_format` in `ELAPSED`, and discovery tip `Tip: pass --job <array_id> to inspect individual tasks in a Slurm array.` when at least one rollup row is shown.
    - Support `--job <ID>` drill-down rendering: print a concise job summary header (job ID, job name if present, and status counts), sort tasks numerically by integer `array_task_id` (placing non-numeric or missing task IDs after numeric ones sorted by most recent `started_at_utc`), and display a right-aligned `TASK` column.
    - Keep zero faint/dim ANSI (`\033[2m`) escape sequences across all new render paths.
  - Depends on: E-01, E-02
  - Expected outcome: 500-task Slurm arrays collapse into 1 readable rollup row (for both new and legacy list-format manifests) while standalone runs keep accurate recency indices and `--job <ID>` drills down to numerically sorted tasks.
  - Execution state: pending

- [ ] E-04 Wire `--job`, `--group`, `--no-group`, and `--json` `scheduler`/`array_groups` in `src/pubrun/__main__.py` (`rnh8y4 R-04`, `rnh8y4 R-05`, `rnh8y4 R-06`):
  - Add `--job JOB_ID` (metavar `"JOB_ID"`), `--group` (`action="store_const", const="always", dest="group_mode", default=None`), and `--no-group` (`action="store_const", const="never", dest="group_mode", default=None`) to `status_parser` directly (NOT inside `add_mutually_exclusive_group()` so passing both `--group` and `--no-group` honors last-flag-wins per `rnh8y4 R-04`).
  - Pass `job_id` and `group_mode` into `_run_status`:
    - Resolve effective grouping mode: `"never"` when `job_id` is set, else CLI `group_mode` when provided, else `get_group_arrays_mode()`.
    - Perform safe crashed-run auto-closeout (`can_safely_auto_close_crashed_run` / `close_out_crashed_run`) on matched runs **before** building `ArrayGroup` rollups so dead tasks count accurately as `crashed`.
    - Handle `--limit` (`-n N`) accurately per `rnh8y4 R-04`: in grouped mode (when `job_id is None` and effective mode is `"auto"` or `"always"`), apply non-limit filters in `filter_runs(..., limit=None)` first, build `group_array_runs(...)` over all filtered runs so task counts stay accurate, and then apply `limit` to the interleaved display rows (rollups + standalone runs) while reporting total run count in the summary footer; in `--job <ID>` mode, sort tasks numerically by `array_task_id` before applying `limit`.
    - Compose cleanly with `ci6r5f`'s `--all` / empty-local fallback so per-root tables honor `job_id` and `group_mode`.
  - Update `_serialize_run_info()`: include `"scheduler"` (non-empty `kind`, `job_id`, `array_job_id`, `array_task_id`, `job_name`, plus `partition`/`array_task_count` when present) only when scheduler metadata exists (omitted on non-Slurm runs).
  - In `pubrun status --json`, include top-level `"array_groups"` (list of `{kind, array_job_id, job_name, task_count, statuses, latest_started_at_utc, max_elapsed_seconds, commits}`) only when grouping is active and at least one group exists, serialized via `_dump_strict_json`.
  - Depends on: E-03
  - Expected outcome: `pubrun status`, `pubrun status --no-group`, `pubrun status --group --no-group` (last-flag-wins), `pubrun status -n <N>` (grouped row limiting), `pubrun status --job <ID>`, `pubrun status --job <ID> -s failed`, and `pubrun status --json` all function end-to-end.
  - Execution state: pending

### Task group 3: Behavioral tests, schema validation, and documentation sync

- [ ] E-05 Create behavioral tests in new `tests/test_slurm_grouping.py`, extend `tests/test_manifest_schema.py`, synchronize documentation, and run full validation (`rnh8y4 R-01`..`R-06`, `rnh8y4 AC-1`..`AC-6`):
  - Create `tests/test_slurm_grouping.py` covering:
    - `get_scheduler_info()` with and without Slurm env vars (asserting zero `subprocess.Popen`/`subprocess.run` calls, whitespace stripping, non-negative int `SLURM_ARRAY_TASK_COUNT` parsing, and `None` on non-Slurm env), live `.pubrun.lock["scheduler"]` capture before `stop()`, and `_enrich_from_manifest` fallback when lock lacks `scheduler` (`rnh8y4 AC-1`, `rnh8y4 AC-2`).
    - Retroactive legacy `environment.variables` extraction for **BOTH** the real canonical `list` format (including ignoring redacted/hashed entries and testing a real `pubrun`-generated manifest with `"scheduler"` removed) AND the `dict` format (`rnh8y4 AC-3`).
    - `group_arrays` resolution (`PUBRUN_GROUP_ARRAYS` > `[display].group_arrays` > `"auto"`, invalid value fallback), `auto` (count >= 2) vs `always` (count >= 1) vs `never`, mixed 5-task array + 1 standalone run displaying 2 rows with accurate standalone recency index (`rnh8y4 AC-4`), `-n` limiting display rows without truncating task counts inside a rollup, `--group --no-group` vs `--no-group --group` last-flag-wins, `--no-group` flat view, `--job <ID>` numeric `TASK` sorting (e.g., `2` before `10`), `--job <ID> -s failed`, composition with `--all` from `ci6r5f` (`rnh8y4 AC-5`), and `--json` `scheduler` + `array_groups` strict JSON output (`rnh8y4 AC-6`).
  - Extend `tests/test_manifest_schema.py` to validate a real Slurm run manifest (with `"scheduler"` populated), a non-Slurm manifest (omitting `"scheduler"`), and negative schema cases (unknown `scheduler.kind`, extra property, negative `array_task_count`) against `schemas/manifest.schema.json` (`rnh8y4 AC-1`, `rnh8y4 AC-2`).
  - Update `docs/cli.md` (`status` `--job`, `--group`, `--no-group`, rollup table and `--json` `array_groups`), `docs/configuration.md` (`[display].group_arrays` and `PUBRUN_GROUP_ARRAYS`), `docs/manifest.md` (optional top-level `scheduler` section and `.pubrun.lock` `scheduler` subset), `docs/hpc.md` (Slurm job-array grouping and drill-down workflow), `docs/functional_spec.md` (`10.3 Supported Environment Variables` for `PUBRUN_GROUP_ARRAYS`), and `docs/architecture.md` (`System Components` noting `capture/scheduler.py`), with zero Unicode em or en dashes in added or modified lines.
  - Run all commands in `## Required tests / validation`.
  - Depends on: E-04
  - Expected outcome: All new and existing tests, JSON Schema validation, and 3-platform `mypy` pass with exit `0`, and all docs match the implementation with zero em/en dashes.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `schemas/manifest.schema.json` enforces `"additionalProperties": false` on the root manifest object and is gated by `tests/test_manifest_schema.py::test_full_manifest_conforms_to_schema`.
- `src/pubrun/tracker.py` defers capture imports through `_LAZY_DEPS` / `_get_dep`, initializes all section attributes in `Run.__init__`, runs each capture engine inside its own failure-isolated guard in `Run._bootstrap_engines`, and calls `Run._write_lock_file` immediately after `get_invocation` and `get_git`.
- `src/pubrun/capture/environment.py::get_environment` stores `manifest["environment"]["variables"]` as a sorted `list` of `{"name": ..., "value": {"representation": "plain"|"redacted"|"hashed", ...}, "source": "process"}` objects (not a dict).
- `src/pubrun/status.py::RunInfo` loads metadata through `_load_from_lock`, `_load_from_manifest`, and `_enrich_from_manifest`, and `render_short_list` uses right-aligned numeric columns, `use_color()`, `use_icons()`, and `get_elapsed_format()` with zero faint/dim ANSI (`\033[2m`) escapes.
- `src/pubrun/__main__.py::_serialize_run_info` and `_dump_strict_json` produce RFC 8259 JSON for `pubrun status --json`, and `_run_status` performs safe crashed-run auto-closeout before rendering.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `HPC-03` | hpc-scale; readability | High | Low (`additive`) | HPC User | 500-task Slurm arrays flood `pubrun status` with individual rows and cannot group reliably when `[capture.environment]` is suppressed or tasks are still running. |

## Proposed changes (ordered, validatable)

1. `E-01` (new `src/pubrun/capture/scheduler.py`, `schemas/manifest.schema.json`, `src/pubrun/tracker.py`): Capture compact zero-subprocess Slurm metadata before `_write_lock_file()` via `_LAZY_DEPS`, store in `manifest.json` and `.pubrun.lock`, and extend `schemas/manifest.schema.json` with optional `$defs.scheduler_section`.
2. `E-02` (`src/pubrun/resources/default.toml`, `src/pubrun/config.py`, `src/pubrun/report/output.py`): Add `[display].group_arrays`, `PUBRUN_GROUP_ARRAYS`, and `get_group_arrays_mode()`.
3. `E-03` (`src/pubrun/status.py`): Extract scheduler metadata across lock/manifest/enrich paths (supporting both canonical list and dict legacy `environment.variables`), filter by `job_id`, group Slurm arrays, and render dynamically aligned rollup + `TASK` drill-down views.
4. `E-04` (`src/pubrun/__main__.py`): Add `--job`, last-flag-wins `--group`/`--no-group`, grouped display-row `--limit` handling, pre-rollup crashed-run closeout, `--all` composition, and `--json` `scheduler`/`array_groups` output.
5. `E-05` (new `tests/test_slurm_grouping.py`, `tests/test_manifest_schema.py`, `docs/cli.md`, `docs/configuration.md`, `docs/manifest.md`, `docs/hpc.md`, `docs/functional_spec.md`, `docs/architecture.md`): Add behavioral and schema tests, sync documentation, and run validation.

## Deferred / out of scope (with reason)

- Non-Slurm array grouping (PBS/LSF/SGE) is deferred until real cluster fixtures are gathered; `scheduler.kind` already reserves those enum values in `schemas/manifest.schema.json`.
  - Carrier-Declined: explicitly deferred by Spec `rnh8y4` Non-goals (first iteration targets Slurm only while reserving schema enum values).
- Live `squeue`/`sacct` queries are excluded by Spec `rnh8y4` Non-goals to avoid hangs when `slurmctld` is overloaded.
  - Carrier-Declined: explicitly prohibited by Spec `rnh8y4` Non-goals.

## Scope check

- Over-scope: none. Every listed file directly implements, validates, or documents Spec `rnh8y4`.
- Under-scope: none. Capture, lock-file liveness grouping, canonical list + dict legacy fallback, schema, CLI flags, grouped `--limit`, JSON output, tests, and docs are all covered.

## Required tests / validation

1. `python3 -m pytest tests/test_slurm_grouping.py tests/test_manifest_schema.py tests/test_status.py tests/test_status_clean_table.py tests/test_status_bugs.py tests/test_cli_seams.py tests/test_show_config.py -m "not slow" -v`
2. `python3 -m pytest tests/test_slurm_grouping.py tests/test_status.py -m "not slow" -v -p randomly`
3. `python3 -m pytest tests/test_cli.py -k "test_default_toml_comments_accuracy_and_gpu_clock_active" -v`
4. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`

## Spec / documentation sync

- Governing spec: `.aw/records/specs/to-review/20261128-rnh8y4-01-rnh8y4-slurm-array-grouping.spec.md` (`rnh8y4`; currently `to-review`, awaiting spec review and human approval prior to execution; note `rnh8y4 R-03` mentions `environment.variables` as a dict, whereas real manifests store a list of `{name, value, source}` objects, so `E-03` handles both shapes).
- User-facing and technical documentation updated in `E-05` (and `default.toml` in `E-02`): `docs/cli.md`, `docs/configuration.md`, `docs/manifest.md`, `docs/hpc.md`, `docs/functional_spec.md`, `docs/architecture.md`, and `src/pubrun/resources/default.toml`.

## Open questions

None. All capture fields, schema rules, legacy manifest formats, grouping defaults, and drill-down flags are resolved in Spec `rnh8y4` and verified against repository code.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted output of a fresh subprocess check (with `PYTHONPATH=src` and `SLURM_JOB_ID=2352979_7`, `SLURM_ARRAY_JOB_ID=2352979`, `SLURM_ARRAY_TASK_ID=7`, `SLURM_JOB_NAME=rdl-step01A`, exercising `src/pubrun/capture/scheduler.py::get_scheduler_info` and `src/pubrun/tracker.py` modified in `E-01`) inspecting `.pubrun.lock["scheduler"]` while the run is active, then after `stop()` verifying `manifest["scheduler"]` validates against `schemas/manifest.schema.json` (`rnh8y4 AC-1`), plus a non-Slurm run (with `SLURM_*` unset) omitting `scheduler` and validating cleanly (`rnh8y4 AC-2`).
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted output (with `PYTHONPATH=src`) of `python3 -m pubrun show config` and `get_group_arrays_mode()` (exercising `src/pubrun/report/output.py` and `src/pubrun/config.py` modified in `E-02`) verifying default `"auto"`, `.pubrun.toml` override (`[display].group_arrays = "never"`), and `PUBRUN_GROUP_ARRAYS=always` precedence (plus invalid value falling back cleanly).
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted output of a Python check (with `PYTHONPATH=src`) rendering `src/pubrun/status.py::render_short_list` (updated in `E-03`) on a mixed set of 5 Slurm array tasks (including 1 real canonical list-format legacy `environment.variables` manifest without `"scheduler"`, `rnh8y4 AC-3`) plus 1 standalone run, showing 1 rollup row + 1 standalone row with preserved recency index in grouped mode (`rnh8y4 AC-4`) and 5 numerically sorted task rows with right-aligned `TASK` column in drill-down mode (`rnh8y4 AC-5`) with zero `\033[2m` escapes.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted CLI output (with `PYTHONPATH=src` and `PUBRUN_GROUP_ARRAYS` unset) of `python3 -m pubrun status`, `pubrun status --no-group`, `pubrun status --group --no-group`, `pubrun status -n 2` (grouped row limit preserving full array task count), `pubrun status --job 2352979`, `pubrun status --job 2352979 -s failed` (`rnh8y4 AC-5`), and `pubrun status --json` showing `scheduler` and `array_groups` (`rnh8y4 AC-6`), exercising `src/pubrun/__main__.py` updated in `E-04`.
  - Observed evidence:
  - Result: pending

- [ ] V-05 validates E-05
  - Required evidence: Pasted runner output of Commands 1, 2, 3, and 4 (`pytest` across `tests/test_slurm_grouping.py`, `tests/test_manifest_schema.py`, `tests/test_status.py`, `tests/test_status_clean_table.py`, `tests/test_status_bugs.py`, `tests/test_cli_seams.py`, `tests/test_show_config.py`, `pytest -p randomly`, `test_default_toml_comments_accuracy_and_gpu_clock_active`, and 3-platform `mypy`) exiting `0` (`rnh8y4 AC-1`..`AC-6`), plus diff check confirming zero Unicode em (`\u2014`) or en (`\u2013`) dashes in added/modified lines of `docs/cli.md`, `docs/configuration.md`, `docs/manifest.md`, `docs/hpc.md`, `docs/functional_spec.md`, and `docs/architecture.md`.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: The 16 Scope-Paths implement one cohesive vertical slice (Spec `rnh8y4` Slurm array capture, schema, config, status rollup + drill-down, CLI flags, tests, and synchronized documentation) organized into 5 focused E-items; keeping capture, schema, and renderer in one child plan guarantees the schema contract, lock-file shape, and CLI flags ship together without dead metadata or doc drift.

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until all blocking open questions are resolved (none remain), Spec `rnh8y4` is reviewed and approved, prerequisite plan `ci6r5f` is `executed`, and explicit human approval is recorded (`aw ipd set approved i3gg4x --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan modifies (`src/pubrun/capture/scheduler.py`, `src/pubrun/tracker.py`, `src/pubrun/config.py`, `src/pubrun/resources/default.toml`, `src/pubrun/report/output.py`, `src/pubrun/status.py`, `src/pubrun/__main__.py`, `schemas/manifest.schema.json`, `tests/test_slurm_grouping.py`, `tests/test_manifest_schema.py`, `docs/cli.md`, `docs/configuration.md`, `docs/manifest.md`, `docs/hpc.md`, `docs/functional_spec.md`, `docs/architecture.md`). Keep changes within this scope; if execution genuinely requires editing an additional file or leaving a declared file untouched, make the necessary change and justify the delta at finalization with `--scope-reason` (per out-of-scope path) or `--scope-ack` (per declared-but-unmodified path) rather than stopping mid-run. Stop and report only on a genuinely unsafe condition (such as an unresolvable concurrent-edit conflict or missing prerequisite symbols).
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit i3gg4x -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** On completion, finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize i3gg4x`; when executed manually outside a runner, the executor runs `aw ipd finalize i3gg4x` (never hand-roll `git mv` to `executed/`).
