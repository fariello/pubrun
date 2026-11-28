# IPD: Default adapter wiring, RunInfo sidecar integration, and pubrun status --reconcile CLI

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `iq836y` requires exposing out-of-band reconciliation exclusively via the Command-Line Interface (CLI) command `pubrun status --reconcile` using the pluggable local and Slurm adapters, writing immutable `reconciliation.json` sidecars without mutating `manifest.json`, and surfacing reconciled run state in `pubrun status` views.
- Scope: Register `SlurmReconciliationAdapter` (priority `10`) and `LocalReconciliationAdapter` (priority `20`) in `src/pubrun/reconcile/base.py` and re-export them from `src/pubrun/reconcile/__init__.py`; add read-only `reconciliation.json` sidecar loading, rendering, and auto-closeout protection in `src/pubrun/status.py`; wire CLI-only `pubrun status --reconcile` (list, `--job`, `--all-roots`, single `RUN`, `-v`, `--json`) in `src/pubrun/__main__.py`; and add end-to-end CLI and integration tests in `tests/test_reconcile_cli.py`.
- Scope-Paths: src/pubrun/reconcile/__init__.py, src/pubrun/reconcile/base.py, src/pubrun/status.py, src/pubrun/__main__.py, tests/test_reconcile_cli.py
- Item-Dependencies: executed:dw6l1p, executed:tchbgo, executed:9w4aqx
- Status: to-review
- Short-Description: Register default Slurm/local adapters, render immutable reconciliation.json in RunInfo/status, wire CLI-only pubrun status --reconcile, and add E2E tests
- Work-Kind: feature
- Priority: medium
- From-Backlog: iq836y
- Set: wave2-recon
- Order: 4
- Highest E allocated: 04
- Author: Antigravity
- Id: rn56i7

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 to-review (Antigravity): Authored review-ready child plan for Set wave2-recon from backlog item iq836y.
- 2026-11-28 draft (Antigravity): created.

## Goal

Connect the built-in Slurm and local reconciliation adapters to the default adapter registry, make `RunInfo` and `pubrun status` read and render immutable `reconciliation.json` sidecars without mutating `manifest.json`, and expose CLI-only `pubrun status --reconcile` across single-run, single-root, `--job`, `--all-roots`, `-v`, and `--json` modes.

### CLI status and reconciliation integration flow

```mermaid
flowchart TD
    CMD["pubrun status [RUN] [--reconcile] [--job] [--all-roots] [--json]"] --> FLAG{"--reconcile passed?"}
    FLAG -->|"No"| PLAIN["Existing pubrun status flow (read-only reconciliation.json in RunInfo; auto-close skips runs with reconciliation.json)"]
    FLAG -->|"Yes"| SCOPE["Select target run(s) using scope filters (--dir / --all-roots / --job / -f / -F / --older-than; suppress implicit empty-local fallback)"]
    SCOPE --> ENGINE["Lazily import and call pubrun.reconcile.reconcile_runs(target_dirs) (never mutate manifest.json; skip close_out_crashed_run)"]
    ENGINE --> REFRESH["Reload RunInfo for reconciled runs to pick up immutable reconciliation.json"]
    REFRESH --> FILTER["Apply -s/--status, -S/--not-status, --exit-code, grouping, and -n/--limit"]
    FILTER --> FMT{"--json mode?"}
    FMT -->|"Yes"| JSON_OUT["Emit strict RFC 8259 JSON with per-run reconciliation and top-level reconciliation_summary on stdout; warnings on stderr"]
    FMT -->|"No"| TXT_OUT["Render table/verbose/inspect view + concise Reconciliation summary line on stdout; warnings on stderr"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Default adapter registry wiring

- [ ] E-01 Wire `SlurmReconciliationAdapter` and `LocalReconciliationAdapter` into `src/pubrun/reconcile/base.py` and re-export them from `src/pubrun/reconcile/__init__.py`:
  - In `src/pubrun/reconcile/base.py::get_default_registry`, lazily register `SlurmReconciliationAdapter()` (priority `10`) and `LocalReconciliationAdapter()` (priority `20`) into the default registry if not already registered, before optional `entry_points` discovery (`include_entry_points=True`), so `list_adapters()` yields `("slurm", "local", ...)` in deterministic `(priority, name)` order without creating import cycles.
  - In `src/pubrun/reconcile/__init__.py`, export `LocalReconciliationAdapter` and `SlurmReconciliationAdapter` in `__all__` (keeping `pubrun.reconcile` free of `pubrun.core` or auto-start imports).
  - Depends on: none
  - Expected outcome: `get_default_registry().list_adapters()` includes `SlurmReconciliationAdapter` (priority `10`) before `LocalReconciliationAdapter` (priority `20`), and custom adapters registered via `register_adapter` or entry points compose cleanly with them.
  - Execution state: pending

### Task group 2: Read-only `reconciliation.json` support in `src/pubrun/status.py`

- [ ] E-02 Update `src/pubrun/status.py` to consume and display existing `reconciliation.json` sidecars strictly read-only without importing `pubrun.reconcile`:
  - Add a private helper `_load_reconciliation_sidecar(run_dir: Path) -> Optional[Dict[str, Any]]` using only modules already imported in `src/pubrun/status.py` (`json`, `Path`, `_as_float`, `_VALID_STATUS_SET`):
    - Reject symlinked `run_dir` or symlinked `reconciliation.json`.
    - Validate that the parsed JSON is a dict with `record_type == "pubrun-reconciliation"`, `final is True`, `status in _VALID_STATUS_SET`, non-empty string `adapter`, non-empty string `reason`, and a finite float `reconciled_at_utc`. Return `None` on missing or invalid files without raising.
  - Extend `RunInfo.__init__` with attributes `self.reconciliation: Optional[Dict[str, Any]] = None`, `self.reconciled: bool = False`, `self.reconciliation_reason: Optional[str] = None`, and `self.reconciliation_adapter: Optional[str] = None`.
  - Add `RunInfo._apply_reconciliation_sidecar(self) -> None` and call it at the end of `RunInfo._classify()`:
    - Skip applying when the run already has an in-band finalized non-crashed manifest (`self.outcome in ("completed", "failed", "interrupted", "ghost")` and `self.lock_data is None`).
    - When `_load_reconciliation_sidecar(self.run_dir)` returns a valid sidecar, set `self.reconciliation = rec`, `self.reconciled = True`, `self.reconciliation_adapter = rec["adapter"]`, `self.reconciliation_reason = rec["reason"]`, update `self.status = rec["status"]`, populate `self.exit_code` from `rec.get("exit_code")` when `self.exit_code is None`, populate `self.ended_at_utc` from `_as_float(rec.get("ended_at_utc"))` when `self.ended_at_utc is None`, and populate `self.elapsed` from `_as_float(rec.get("elapsed_seconds"))` when `self.elapsed is None`. Clear live-only `rss_bytes` and `cpu_percent` when `self.status != STATUS_RUNNING`.
  - Update `can_safely_auto_close_crashed_run(run_dir, lock_data)` to return `False` immediately if `(run_dir / "reconciliation.json").is_symlink()` or `(run_dir / "reconciliation.json").exists()`, ensuring plain `pubrun status` never mutates `manifest.json` for a run that already has a `reconciliation.json` sidecar.
  - Update `render_verbose_list`: when `r.reconciled` is `True`, append a sanitized line `  Reconciled: <reason> via <adapter> at <timestamp>` (honoring `use_color`, zero American National Standards Institute (ANSI) `DIM`).
  - Update `render_inspect`: when `run_info.reconciled` is `True`, emit a `Reconciliation:` block displaying `Adapter`, `Reason`, `Confidence`, `Reconciled At` (via `_format_timestamp`), sanitized `Detail`, and `Sidecar: reconciliation.json` (honoring `NO_COLOR`, zero ANSI `DIM`).
  - Depends on: none
  - Expected outcome: `RunInfo`, `render_verbose_list`, `render_inspect`, and `can_safely_auto_close_crashed_run` respect immutable `reconciliation.json` sidecars without importing `pubrun.reconcile` or modifying `manifest.json`.
  - Execution state: pending

### Task group 3: CLI-only `pubrun status --reconcile` in `src/pubrun/__main__.py`

- [ ] E-03 Wire CLI-only `--reconcile` into `status_parser`, `_serialize_run_info`, `_run_status`, and `_run_status_cross_root` in `src/pubrun/__main__.py`:
  - Add `--reconcile` (`action="store_true"`, `default=False`, `help="Perform out-of-band local PID/cgroup and batched Slurm reconciliation for unfinalized runs, writing immutable reconciliation.json sidecars without modifying manifest.json."`) to `status_parser` and pass `reconcile=getattr(args, "reconcile", False)` into `_run_status`.
  - In `_serialize_run_info`: when `getattr(run_info, "reconciliation", None)` is a dict, attach an additive `"reconciliation"` field:
    `{"adapter", "status", "reason", "confidence", "reconciled_at_utc", "detail", "sidecar": "reconciliation.json"}`.
    Omit `"reconciliation"` when no sidecar exists so existing `status --json` payloads for non-reconciled runs remain unchanged (and stay additive with Set `wave2-json` regardless of execution order).
  - Add a concise CLI helper `_format_reconciliation_summary_line(summary) -> str` returning a plain, accessible line such as:
    `Reconciliation: <inspected> inspected, <reconciled> reconciled, <already_reconciled> already reconciled, <still_running> still running, <unresolved> unresolved` (appending `, <errors> errors` only when `errors > 0`).
  - In `_run_status` and `_run_status_cross_root` when `reconcile is True`:
    - Lazily import `reconcile_runs` from `pubrun.reconcile` ONLY inside the `if reconcile:` branch (zero import when `--reconcile` is omitted).
    - Skip `close_out_crashed_run` completely during a `--reconcile` invocation so `pubrun status --reconcile` never mutates `manifest.json`.
    - Gate the implicit text-only empty-local `fallback_on_empty` branch in `_run_status` on `and not reconcile` so `--reconcile` never reconciles unrelated registered roots unless `--all-roots` is passed explicitly.
    - **Single-run mode (`pubrun status <RUN> --reconcile`):** resolve `run_info`, call `summary = reconcile_runs([run_info.run_dir])`, reload `run_info = RunInfo(run_info.run_dir, keep_manifest=False)`, emit any `summary.warnings` to `stderr` via `_print_warn`, and output:
      - In `--json` mode: include `"reconciliation_summary": summary.to_json_dict()` alongside `"run"` on `stdout`.
      - In text mode: print `render_inspect(run_info)` followed by `_format_reconciliation_summary_line(summary)`.
    - **Single-root listing and `--job` mode:** apply scope-narrowing non-status filters (`job_id`, `filter_str`, `not_filter_str`, `older_than`) to `all_runs`, call `summary = reconcile_runs([r.run_dir for r in scope_runs])`, refresh `RunInfo` objects in `all_runs` for runs whose action was `"reconciled"` or `"already_reconciled"`, emit `summary.warnings` to `stderr`, and THEN run full `filter_runs` (including `status_filter`, `not_status_filter`, `exit_code`), grouping, and `limit` so newly reconciled terminal states match `-s` filters and rollups immediately. Attach `"reconciliation_summary": summary.to_json_dict()` in `--json` mode or append `_format_reconciliation_summary_line(summary)` in text mode.
    - **Cross-root mode (`pubrun status --all-roots --reconcile`):** collect scope-filtered candidate `run_dir`s across all existing registered roots (plus local root), invoke ONE batched `reconcile_runs(all_candidate_dirs)` call across roots (so Slurm IDs batch globally at `<= 200` IDs/call across roots!), refresh affected `RunInfo` entries per root, apply status/exit-code filters and global `-n`/`--limit`, emit `summary.warnings` to `stderr`, and include `"reconciliation_summary"` in `--json` output or append the summary line in text output.
  - Depends on: E-01, E-02
  - Expected outcome: `pubrun status --reconcile` works consistently across single-run, single-root, `--job`, `--all-roots`, `-v`, and `--json` modes, never mutates `manifest.json`, routes warnings to `stderr`, and leaves plain `pubrun status` free of external queries.
  - Execution state: pending

### Task group 4: End-to-end CLI and integration test suite

- [ ] E-04 Create `tests/test_reconcile_cli.py` exercising observable CLI and subprocess behavior end to end:
  - Test `pubrun status --help` lists `--reconcile`.
  - Test plain `pubrun status` (without `--reconcile`) never creates `reconciliation.json` and never invokes `squeue` or `sacct` (verified with sentinel fake `squeue`/`sacct` scripts on `PATH` that fail loudly if invoked).
  - Test local dead lock-only run and local dead `manifest.status.outcome == "running"` run via `pubrun status --reconcile --dir <tmp>` in a fresh subprocess:
    - Exits `0`, writes `reconciliation.json` valid against `schemas/reconciliation.schema.json` with float `reconciled_at_utc`.
    - Preserves `manifest.json` Secure Hash Algorithm 256 (SHA-256) digest and bytes unchanged (and creates no `manifest.json` on the lock-only run).
    - Re-running `pubrun status --reconcile --dir <tmp> --json` reports `already_reconciled >= 1`, `reconciled == 0`, and leaves `reconciliation.json` bytes unchanged.
    - Running plain `pubrun status --dir <tmp> -v` and `pubrun status --dir <tmp> <run_id>` displays the reconciled status and `Reconciliation:` details while leaving `manifest.json` untouched (proving `can_safely_auto_close_crashed_run` skips reconciled runs).
  - Test Slurm batched reconciliation end to end via fake executable `squeue` and `sacct` scripts on `PATH` (cross-platform Python shims invoked via a temp `PATH` dir or monkeypatched in CLI tests):
    - `pubrun status --reconcile --job 98765 -s crashed --dir <tmp> --json` queries only job `98765` tasks, writes `reconciliation.json` with `reason="oom_killed"`, `exit_code=137`, and float UTC timestamps, filters to the newly discovered crashed task, emits strict Request for Comments (RFC) 8259 JSON on `stdout` with `"reconciliation"` and `"reconciliation_summary"`, and leaves `manifest.json` untouched.
    - When Slurm binaries are absent on `PATH`, `pubrun status --reconcile --dir <tmp> --json` emits valid JSON on `stdout` and routes the missing-Slurm warning strictly to `stderr`.
  - Test `pubrun status --reconcile --all-roots --json` reconciles runs across two registered roots in one pass, and test that bare `pubrun status --reconcile` in an empty local directory does NOT silently reconcile another registered root.
  - Test `pubrun status <run_id> --reconcile --dir <tmp>` reconciles only the targeted run and leaves sibling unfinalized runs untouched.
  - Test fresh-subprocess host-path isolation: `import pubrun` followed by `pubrun.stop()` never imports `pubrun.reconcile`.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: All tests in `tests/test_reconcile_cli.py` pass with zero failures and zero skips.
  - Execution state: pending

## Project conventions discovered (Step 0)

- `src/pubrun/status.py::RunInfo._classify` classifies runs from `.pubrun.lock` and `manifest.json`; `can_safely_auto_close_crashed_run` gates whether `close_out_crashed_run` may mutate `manifest.json`.
- `src/pubrun/__main__.py::_run_status` and `_run_status_cross_root` handle single-run, single-root, `--job`, and `--all-roots` modes and emit strict RFC 8259 JSON via `_dump_strict_json` (which Set `wave2-json` wraps additively with `schema_version` and `pubrun_version`).
- `src/pubrun/__main__.py::_print_warn` routes warnings to `stderr` via `pubrun.report.output.warn`, keeping `--json` `stdout` machine-parseable.
- `src/pubrun/status.py::_sanitize_terminal_text` strips ANSI escape sequences and ASCII control characters before terminal display.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `CLI-01` | immutability; manifest-safety | High | Low (`guard`) | Red-Teamer | Guarding `can_safely_auto_close_crashed_run` on existing `reconciliation.json` and skipping `close_out_crashed_run` under `--reconcile` ensures `manifest.json` is never mutated either during or after reconciliation. |
| `CLI-02` | ux; filter-ordering | Medium | Low (`order`) | Domain Expert | Applying scope filters (`--job`, `-f`, `-F`, `--older-than`) before reconciliation and status/exit-code filters (`-s`, `-S`, `--exit-code`) after reconciliation lets `pubrun status --reconcile --job <ID> -s crashed` discover and surface newly dead remote tasks in one command. |
| `CLI-03` | safety; multi-root | Medium | Low (`gate`) | Skeptic | Suppressing implicit empty-local `fallback_on_empty` when `--reconcile` is set prevents accidental sidecar writes into unrelated registered roots unless the user explicitly passes `--all-roots`. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/__init__.py`): Register built-in `SlurmReconciliationAdapter` (priority `10`) and `LocalReconciliationAdapter` (priority `20`) in `get_default_registry()` and export them from `pubrun.reconcile`.
2. `E-02` (`src/pubrun/status.py`): Read immutable `reconciliation.json` sidecars in `RunInfo`, protect reconciled runs from `close_out_crashed_run`, and display reconciliation metadata in `-v` and `render_inspect`.
3. `E-03` (`src/pubrun/__main__.py`): Add CLI-only `pubrun status --reconcile`, wire single-run/single-root/`--job`/`--all-roots`/`--json` behavior with `stderr` warning routing, and add optional `"reconciliation"` and `"reconciliation_summary"` JSON fields.
4. `E-04` (`tests/test_reconcile_cli.py`): Add end-to-end CLI, subprocess, multi-root, immutability, and host-isolation tests.

## Deferred / out of scope (with reason)

- Updating user-facing and architecture documentation (`docs/cli.md`, `docs/hpc.md`, `docs/manifest.md`, `docs/architecture.md`, `docs/functional_spec.md`, `README.md`) and running the full repository verification matrix are handled by child `xjcuxd` (Order 05).
  - Carrier: xjcuxd
- Standardizing top-level `schema_version` / `pubrun_version` envelopes and `--jsonl` streaming across all seven read commands is handled by Set `wave2-json`; additive `"reconciliation"` and `"reconciliation_summary"` fields remain compatible regardless of execution order.
  - Carrier: lvduv6
- Consuming `reconciliation.json` inside `pubrun inspect` crash root-cause diagnostics or Textual User Interface (TUI) widgets is outside backlog item `iq836y`.
  - Carrier-Declined: Backlog item `iq836y` scopes exclusively to CLI `pubrun status --reconcile`, pluggable local/Slurm adapters, and the immutable `reconciliation.json` sidecar.

## Scope check

- Over-scope: none. Every listed file directly wires the built-in adapters, sidecar consumption in `status.py`, `pubrun status --reconcile` in `__main__.py`, or end-to-end tests.
- Under-scope: none for Order 04. Documentation sync and whole-Set regression, typing, and isolation verification are assigned to child `xjcuxd` (Order 05).

## Required tests / validation

1. `python3 -m pytest tests/test_reconcile_cli.py tests/test_status.py tests/test_status_bugs.py tests/test_status_clean_table.py tests/test_slurm_grouping.py tests/test_roots.py -v`
2. `python3 -m mypy src/pubrun/reconcile src/pubrun/status.py src/pubrun/__main__.py`

## Spec / documentation sync

N/A for Order 04. Documentation synchronization across `docs/` and `README.md` is executed by child `xjcuxd` (Order 05).

## Open questions

None. All CLI flags, `_run_status` / `_run_status_cross_root` flows, `RunInfo` classification paths, and JSON output keys are verified directly in `src/pubrun/status.py` and `src/pubrun/__main__.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition)—as distinct from items demanding a diff, a file's content, or a test result, which are reachable by construction—name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [ ] V-01 validates E-01
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_cli.py -k "default_registry" -v` output confirming `get_default_registry()` returns `slurm` (priority 10) before `local` (priority 20), plus pasted `python3 -m mypy src/pubrun/reconcile` output with 0 errors.
  - Observed evidence:
  - Result: pending

- [ ] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_cli.py tests/test_status.py tests/test_status_bugs.py -k "reconcil or auto_close or inspect or verbose" -v` output confirming `RunInfo` loads valid `reconciliation.json`, `can_safely_auto_close_crashed_run` refuses to mutate `manifest.json` when `reconciliation.json` exists, and `-v`/`render_inspect` display reconciliation details without ANSI `DIM`, plus pasted `python3 -m mypy src/pubrun/status.py` output with 0 errors.
  - Observed evidence:
  - Result: pending

- [ ] V-03 validates E-03
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_cli.py -k "cli or json or job or all_roots or single" -v` output confirming `pubrun status --reconcile` works across single-run, single-root, `--job`, `--all-roots`, and `--json`, routes warnings to `stderr`, never mutates `manifest.json`, and suppresses implicit empty-local fallback, plus pasted `python3 -m mypy src/pubrun/__main__.py` output with 0 errors.
  - Observed evidence:
  - Result: pending

- [ ] V-04 validates E-04
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_cli.py tests/test_status.py tests/test_status_bugs.py tests/test_status_clean_table.py tests/test_slurm_grouping.py tests/test_roots.py -v` output showing zero failures and zero skips across all new and existing status/Slurm/roots tests.
  - Observed evidence:
  - Result: pending

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions).
2. **Scope fence:** Modify only the five paths listed in `Scope-Paths` (`src/pubrun/reconcile/__init__.py`, `src/pubrun/reconcile/base.py`, `src/pubrun/status.py`, `src/pubrun/__main__.py`, `tests/test_reconcile_cli.py`). Do not expand scope; if additional edits appear necessary, STOP and report.
3. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
4. **Path-scoped commits:** Commit only this plan's changed files via `aw commit rn56i7 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
5. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, finalize the plan through `aw ipd finalize rn56i7` (or report completed work and evidence so the runner finalizes the transition in a managed lane).
