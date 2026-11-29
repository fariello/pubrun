# IPD: Default adapter wiring, RunInfo sidecar integration, and pubrun status --reconcile CLI

- Date: 2026-11-28
- Kind: child
- Concern: Backlog item `iq836y` requires exposing out-of-band reconciliation exclusively via the Command-Line Interface (CLI) command `pubrun status --reconcile` using the pluggable local and Slurm adapters, writing immutable `reconciliation.json` sidecars without mutating `manifest.json`, and surfacing reconciled run state in `pubrun status` views.
- Scope: Register `SlurmReconciliationAdapter` (priority `10`) and `LocalReconciliationAdapter` (priority `20`) in `src/pubrun/reconcile/base.py` and re-export them from `src/pubrun/reconcile/__init__.py`; add read-only `reconciliation.json` sidecar loading, rendering, and auto-closeout protection in `src/pubrun/status.py`; wire CLI-only `pubrun status --reconcile` (list, `--job`, `--all-roots`, single `RUN`, `-v`, `--json`) in `src/pubrun/__main__.py`; and add end-to-end CLI and integration tests in `tests/test_reconcile_cli.py`.
- Scope-Paths: src/pubrun/reconcile/__init__.py, src/pubrun/reconcile/base.py, src/pubrun/status.py, src/pubrun/__main__.py, tests/test_reconcile_cli.py
- Scope-Exceeded: .aw/records/backlog/open/20261128-xshjlg-01-xshjlg-filter-runs-returns-early-on-blank-job-id-before-v.backlog.md (Filed low-priority backlog item xshjlg for adjacent filter_runs blank job_id validation bypass discovered during rn56i7)
- Item-Dependencies: executed:dw6l1p, executed:tchbgo, executed:9w4aqx
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: complex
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

- 2026-11-29 executed (aw agy run model=Gemini-4-Neon-High): aw agy run self-finalize: rn56i7 verified (set wave2-recon, attempt 1). [Scope reconciliation - out-of-scope .aw/records/backlog/open/20261128-xshjlg-01-xshjlg-filter-runs-returns-early-on-blank-job-id-before-v.backlog.md: Filed low-priority backlog item xshjlg for adjacent filter_runs blank job_id validation bypass discovered during rn56i7]
- 2026-11-28 approved (aw set): status set to approved
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005
- 2026-11-28 to-review (Antigravity): Authored review-ready child plan for Set wave2-recon from backlog item iq836y.
- 2026-11-28 draft (Antigravity): created.

## Goal

Connect the built-in Slurm and local reconciliation adapters to the default adapter registry, make `RunInfo` and `pubrun status` read and render immutable `reconciliation.json` sidecars without mutating `manifest.json`, and expose CLI-only `pubrun status --reconcile` across single-run, single-root, `--job`, `--all-roots`, `-v`, and `--json` modes.

### CLI status and reconciliation integration flow

The flowchart below traces how `pubrun status` handles plain read-only invocations versus `--reconcile` invocations, validating CLI filters before invoking `pubrun.reconcile.reconcile_runs`, refreshing `RunInfo` objects from immutable `reconciliation.json` sidecars, and routing warnings to `stderr`.

```mermaid
flowchart TD
    CMD["pubrun status [RUN] [--reconcile] [--job] [--all-roots] [--json]"] --> FLAG{"--reconcile passed?"}
    FLAG -->|"No"| PLAIN["Existing pubrun status flow (read-only reconciliation.json in RunInfo; auto-close skips runs with reconciliation.json)"]
    FLAG -->|"Yes"| VALID["Validate CLI filters/limit fail-closed (exit 1 on invalid flags before any sidecar write)"]
    VALID --> SCOPE["Select target run(s) using scope filters (--dir / --all-roots / --job / -f / -F / --older-than; suppress implicit empty-local fallback)"]
    SCOPE --> ENGINE["Lazily import and call pubrun.reconcile.reconcile_runs(target_dirs) (never mutate manifest.json; skip close_out_crashed_run)"]
    ENGINE --> REFRESH["Reload RunInfo for reconciled or already_reconciled runs to pick up immutable reconciliation.json"]
    REFRESH --> FILTER["Apply -s/--status, -S/--not-status, --exit-code, grouping, and -n/--limit"]
    FILTER --> FMT{"--json mode?"}
    FMT -->|"Yes"| JSON_OUT["Emit strict Request for Comments (RFC) 8259 JSON with per-run reconciliation and top-level reconciliation_summary on stdout; warnings on stderr"]
    FMT -->|"No"| TXT_OUT["Render table/verbose/inspect view + concise Reconciliation summary line on stdout; warnings on stderr"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Default adapter registry wiring

- [x] E-01 Wire `SlurmReconciliationAdapter` and `LocalReconciliationAdapter` into `src/pubrun/reconcile/base.py` and re-export them from `src/pubrun/reconcile/__init__.py`:
  - In `src/pubrun/reconcile/base.py::get_default_registry`, guard one-time built-in adapter registration with a module-level flag (for example `_DEFAULTS_REGISTERED = False`) so `SlurmReconciliationAdapter()` (priority `10`) and `LocalReconciliationAdapter()` (priority `20`) are lazily imported and registered once when not already present (`registry.get(adapter.name) is None`), before optional `entry_points` discovery (`include_entry_points=True`). This ensures `list_adapters()` yields `("slurm", "local", ...)` in deterministic `(priority, name)` order without creating import cycles, preserves custom overrides registered earlier via `register_adapter()`, and respects explicit `unregister()` calls on subsequent `get_default_registry()` invocations.
  - In `src/pubrun/reconcile/__init__.py`, export `LocalReconciliationAdapter` and `SlurmReconciliationAdapter` in `__all__` (keeping `pubrun.reconcile` free of `pubrun.core` or auto-start imports).
  - Depends on: none
  - Expected outcome: `get_default_registry().list_adapters()` includes `SlurmReconciliationAdapter` (priority `10`) before `LocalReconciliationAdapter` (priority `20`), respects `unregister()` and custom overrides, and composes cleanly with entry-point adapters.
  - Execution state: performed

### Task group 2: Read-only `reconciliation.json` support in `src/pubrun/status.py`

- [x] E-02 Update `src/pubrun/status.py` to consume and display existing `reconciliation.json` sidecars strictly read-only without importing `pubrun.reconcile`:
  - Define `_RECONCILIATION_TERMINAL_STATUSES = frozenset((STATUS_COMPLETED, STATUS_FAILED, STATUS_INTERRUPTED, STATUS_CRASHED))` (matching `schemas/reconciliation.schema.json` and excluding `"running"`, `"broken pipe"`, and `"ghost"`).
  - Add a private helper `_load_reconciliation_sidecar(run_dir: Path) -> Optional[Dict[str, Any]]` using only modules already imported in `src/pubrun/status.py` (`json`, `Path`, `_as_float`, `_RECONCILIATION_TERMINAL_STATUSES`):
    - Reject symlinked `run_dir` or symlinked `reconciliation.json`.
    - Validate that the parsed JSON is a dict with `record_type == "pubrun-reconciliation"`, `final is True`, `status in _RECONCILIATION_TERMINAL_STATUSES`, non-empty stripped string `adapter`, non-empty stripped string `reason`, and a finite non-`bool` float `reconciled_at_utc` (`_as_float(rec.get("reconciled_at_utc")) is not None`). Return `None` on missing or invalid files without raising.
  - Extend `RunInfo.__init__` with attributes `self.reconciliation: Optional[Dict[str, Any]] = None`, `self.reconciled: bool = False`, `self.reconciliation_reason: Optional[str] = None`, and `self.reconciliation_adapter: Optional[str] = None`.
  - Add `RunInfo._apply_reconciliation_sidecar(self) -> None` and call it at the end of `RunInfo._classify()`:
    - Skip applying when the run already has an in-band finalized non-crashed manifest (`self.outcome in ("completed", "failed", "interrupted", "ghost")`).
    - When `_load_reconciliation_sidecar(self.run_dir)` returns a valid sidecar:
      - Capture `was_running = self.status == STATUS_RUNNING`.
      - Set `self.reconciliation = rec`, `self.reconciled = True`, `self.reconciliation_adapter = rec["adapter"].strip()`, `self.reconciliation_reason = rec["reason"].strip()`, and `self.status = rec["status"]`.
      - Populate `self.exit_code` via `_as_int(rec.get("exit_code"))` when `self.exit_code is None` (rejecting `bool` and non-integers).
      - Populate `self.ended_at_utc` from `_as_float(rec.get("ended_at_utc"))` when `self.ended_at_utc is None`.
      - Parse `rec_elapsed = _as_float(rec.get("elapsed_seconds"))` (requiring `rec_elapsed >= 0.0`): when `rec_elapsed is not None`, set `self.elapsed = rec_elapsed` if `self.elapsed is None or was_running`; otherwise, if `was_running`, clear the stale live-running estimate (`self.elapsed = None`).
      - Clear live-only `self.rss_bytes = None` and `self.cpu_percent = None` (since every valid sidecar status is terminal and not `STATUS_RUNNING`).
      - Recompute `self.timing_semantics = classify_timing_semantics({"elapsed_seconds": self.elapsed} if self.elapsed is not None else {}, status=self.status)` so `render_inspect()` displays reconciled elapsed durations accurately (never `"unknown"` when `self.elapsed` is populated, and never `"Elapsed (running, wall-clock estimate)"`).
  - Update BOTH `can_safely_auto_close_crashed_run(run_dir, lock_data)` (returning `False`) AND `close_out_crashed_run(run_dir, lock_data)` (returning early before opening or mutating `manifest.json` or `.pubrun.lock`) whenever `(run_dir / "reconciliation.json").is_symlink()` or `(run_dir / "reconciliation.json").exists()`, providing defense-in-depth against Time-of-Check to Time-of-Use (TOCTOU) races or direct calls.
  - Update `render_verbose_list`: when `r.reconciled` is `True` and `isinstance(r.reconciliation, dict)`, append a sanitized line `  {_lbl('Reconciled:')} {reason} via {adapter} at {ts}` (sanitizing `reason` and `adapter` via `_sanitize_terminal_text`, formatting `reconciled_at_utc` via `_format_timestamp`, honoring `use_ansi`, zero American National Standards Institute (ANSI) `DIM`).
  - Update `render_inspect`: when `run_info.reconciled` is `True` and `isinstance(run_info.reconciliation, dict)`, emit a `Reconciliation:` block displaying sanitized `Adapter`, `Reason`, `Confidence`, `Reconciled At` (via `_format_timestamp`), sanitized `Detail` (omitted when blank), and `Sidecar: reconciliation.json` (honoring `use_ansi` / `NO_COLOR`, zero ANSI `DIM`).
  - Depends on: none
  - Expected outcome: `RunInfo`, `render_verbose_list`, `render_inspect`, `can_safely_auto_close_crashed_run`, and `close_out_crashed_run` respect immutable `reconciliation.json` sidecars with accurate terminal timing semantics and without importing `pubrun.reconcile` or modifying `manifest.json`.
  - Execution state: performed

### Task group 3: CLI-only `pubrun status --reconcile` in `src/pubrun/__main__.py`

- [x] E-03 Wire CLI-only `--reconcile` into `status_parser`, `_serialize_run_info`, `_run_status`, and `_run_status_cross_root` in `src/pubrun/__main__.py`:
  - Add `--reconcile` (`action="store_true"`, `default=False`, `help="Perform out-of-band local PID/cgroup and batched Slurm reconciliation for unfinalized runs, writing immutable reconciliation.json sidecars without modifying manifest.json."`) to `status_parser`, add `reconcile: bool = False` to both `_run_status` and `_run_status_cross_root`, and pass `reconcile=getattr(args, "reconcile", False)` from `main()` into `_run_status` (and forward `reconcile=reconcile` to `_run_status_cross_root` only on explicit `--all-roots`).
  - In `_serialize_run_info`: when `getattr(run_info, "reconciliation", None)` is a dict, attach an additive `"reconciliation"` field:
    `{"adapter", "status", "reason", "confidence", "reconciled_at_utc", "detail", "sidecar": "reconciliation.json"}`.
    Omit `"reconciliation"` when no sidecar exists so existing `status --json` payloads for non-reconciled runs remain unchanged (and stay additive with Set `wave2-json` regardless of execution order).
  - Add a concise CLI helper `_format_reconciliation_summary_line(summary) -> str` returning a plain, accessible line:
    `Reconciliation: <inspected> inspected, <reconciled> reconciled, <already_reconciled> already reconciled, <still_running> still running, <unresolved> unresolved` (appending `, <errors> errors` only when `errors > 0`).
  - In `_run_status` and `_run_status_cross_root` when `reconcile is True`:
    - Validate all CLI filter and limit flags (`filter_runs([], filter_str=..., status_filter=..., limit=..., older_than=..., exit_code=..., not_filter_str=..., not_status_filter=..., job_id=...)`) fail-closed BEFORE calling `reconcile_runs(...)` in both `_run_status` and `_run_status_cross_root`, so invalid flags exit `1` without writing sidecars or querying external Process Identifier (PID)/control group (cgroup)/Slurm state.
    - Lazily import `reconcile_runs` from `pubrun.reconcile` ONLY inside the `if reconcile:` branch (zero import when `--reconcile` is omitted).
    - Skip `close_out_crashed_run` completely across all branches (`single-run`, `single-root`, and `--all-roots`) during a `--reconcile` invocation so `pubrun status --reconcile` never mutates `manifest.json`.
    - Gate the implicit text-only empty-local `fallback_on_empty` branch in `_run_status` on `and not reconcile` so `--reconcile` never reconciles unrelated registered roots unless `--all-roots` is passed explicitly.
    - **Single-run mode (`pubrun status <RUN> --reconcile`):** resolve `run_info`, call `summary = reconcile_runs([run_info.run_dir])`, reload `run_info = RunInfo(run_info.run_dir, keep_manifest=False)`, emit any `summary.warnings` to `stderr` via `_print_warn`, and output:
      - In `--json` mode: include `"reconciliation_summary": summary.to_json_dict()` alongside `"run"` on `stdout`.
      - In text mode: print `render_inspect(run_info)` followed by `_format_reconciliation_summary_line(summary)`.
    - **Single-root listing, grouped mode, and `--job` mode:** apply scope-narrowing non-status filters (`job_id`, `filter_str`, `not_filter_str`, `older_than`, with `status_filter=None`, `not_status_filter=None`, `exit_code=None`, `limit=None`) to `all_runs`, call `summary = reconcile_runs([r.run_dir for r in scope_runs])` (even when `scope_runs` is empty so `"reconciliation_summary"` / summary line stay deterministic), refresh `RunInfo` entries in `all_runs` matched by normalized absolute path (`os.path.normpath(os.path.abspath(str(p)))`) for outcomes whose `action in ("reconciled", "already_reconciled")`, emit `summary.warnings` to `stderr` via `_print_warn`, and THEN run full `filter_runs` (including `status_filter`, `not_status_filter`, `exit_code`), grouping, and `limit` so newly reconciled terminal states match `-s` filters and rollups immediately. Attach `"reconciliation_summary": summary.to_json_dict()` in `--json` mode or print `_format_reconciliation_summary_line(summary)` in text mode across ALL THREE listing branches (`job_id is not None`, `eff_group_mode != "never"`, and flat listing).
    - **Cross-root mode (`pubrun status --all-roots --reconcile`):** scan all existing registered roots (plus local root), apply scope-narrowing non-status filters per root to collect candidate `run_dir`s, invoke ONE batched `reconcile_runs(all_candidate_dirs)` call across roots (so Slurm IDs batch globally at `<= 200` IDs/call across roots), emit `summary.warnings` to `stderr` via `_print_warn`, refresh affected `RunInfo` entries per root by normalized absolute path, and THEN run full per-root `filter_runs` (with status/exit-code filters), `sort_job_tasks`, and global `-n`/`--limit`. Include `"reconciliation_summary": summary.to_json_dict()` in `--json` output or print `_format_reconciliation_summary_line(summary)` after `render_multi_root_short_list(...)` in text output.
  - Depends on: E-01, E-02
  - Expected outcome: `pubrun status --reconcile` works consistently across single-run, single-root (flat, grouped, and `-v`), `--job`, `--all-roots`, and `--json` modes, validates flags fail-closed before sidecar writes, never mutates `manifest.json`, routes warnings to `stderr`, and leaves plain `pubrun status` free of `pubrun.reconcile` imports and external queries.
  - Execution state: performed

### Task group 4: End-to-end CLI and integration test suite

- [x] E-04 Create `tests/test_reconcile_cli.py` exercising observable CLI and subprocess behavior end to end:
  - Test `get_default_registry()` returns `slurm` (priority `10`) before `local` (priority `20`), preserves `unregister()` across subsequent calls, and re-exports `SlurmReconciliationAdapter` and `LocalReconciliationAdapter` from `pubrun.reconcile`.
  - Test `pubrun status --help` lists `--reconcile`.
  - Test plain `pubrun status` (without `--reconcile`) never creates `reconciliation.json`, never imports `pubrun.reconcile` (verified in a fresh subprocess), and never invokes `squeue` or `sacct` (verified with sentinel fake `squeue`/`sacct` scripts on `PATH` that fail loudly if invoked).
  - Test `RunInfo` sidecar validation and timing semantics:
    - Reject non-terminal `status: "running"` or symlinked `reconciliation.json` without raising (`reconciled is False`).
    - Verify a remote lock (<48 hours old, initially `STATUS_RUNNING`) reconciled to `crashed` with `elapsed_seconds=60.0` renders `60s` / `1m` (never `"unknown"` or `"Elapsed (running, wall-clock estimate)"`) in `render_inspect`, and when `elapsed_seconds=None` clears the stale live-running elapsed to `"unknown"`.
    - Verify ANSI escape sequences in `reason`/`adapter`/`detail` are stripped by `render_verbose_list` and `render_inspect`, and zero ANSI `DIM` (`\033[2m`) sequences are emitted.
    - Verify direct `close_out_crashed_run` and `can_safely_auto_close_crashed_run` both refuse to touch a run directory carrying `reconciliation.json`.
  - Test invalid CLI filter fail-closed behavior: `pubrun status --reconcile -s bogus_status --dir <tmp>` exits non-zero and writes zero `reconciliation.json` sidecars.
  - Test local dead lock-only run and local dead `manifest.status.outcome == "running"` run via `pubrun status --reconcile --dir <tmp>` in a fresh subprocess:
    - Exits `0`, writes `reconciliation.json` valid against `schemas/reconciliation.schema.json` with float `reconciled_at_utc`.
    - Preserves `manifest.json` Secure Hash Algorithm 256 (SHA-256) digest and bytes unchanged (and creates no `manifest.json` on the lock-only run).
    - Re-running `pubrun status --reconcile --dir <tmp> --json` reports `already_reconciled >= 1`, `reconciled == 0`, and leaves `reconciliation.json` bytes unchanged.
    - Running plain `pubrun status --dir <tmp> -v` and `pubrun status --dir <tmp> <run_id>` displays the reconciled status and `Reconciliation:` details while leaving `manifest.json` untouched.
  - Test Slurm batched reconciliation end to end via fake executable `squeue` and `sacct` scripts on `PATH` (cross-platform Python shims invoked via a temp `PATH` dir or monkeypatched in CLI tests):
    - `pubrun status --reconcile --job 98765 -s crashed --dir <tmp> --json` queries only job `98765` tasks, writes `reconciliation.json` with `reason="oom_killed"`, `exit_code=137`, and float Coordinated Universal Time (UTC) timestamps, filters to the newly discovered crashed task, emits strict RFC 8259 JSON on `stdout` with `"reconciliation"` and `"reconciliation_summary"`, and leaves `manifest.json` untouched.
    - Grouped array mode (`pubrun status --reconcile --group --dir <tmp>` and `--json`) reflects newly reconciled crashed tasks in rollup counts and includes `Reconciliation:` / `"reconciliation_summary"`.
    - When Slurm binaries are absent on `PATH`, `pubrun status --reconcile --dir <tmp> --json` emits valid JSON on `stdout` and routes the missing-Slurm warning strictly to `stderr`.
  - Test `pubrun status --reconcile --all-roots --json` reconciles runs across two registered roots in one batched pass, and test that bare `pubrun status --reconcile` in an empty local directory does NOT silently reconcile another registered root.
  - Test `pubrun status <run_id> --reconcile --dir <tmp>` reconciles only the targeted run and leaves sibling unfinalized runs untouched.
  - Test fresh-subprocess host-path isolation: `import pubrun` followed by `pubrun.stop()` never imports `pubrun.reconcile`.
  - Depends on: E-01, E-02, E-03
  - Expected outcome: All tests in `tests/test_reconcile_cli.py` pass with zero failures and zero skips.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/status.py::RunInfo._classify` classifies runs from `.pubrun.lock` and `manifest.json`; `can_safely_auto_close_crashed_run` gates whether `close_out_crashed_run` may mutate `manifest.json`, and `classify_timing_semantics` governs `render_inspect`'s elapsed label and `is_incomplete` display.
- `src/pubrun/__main__.py::_run_status` and `_run_status_cross_root` handle single-run, single-root (`--job`, grouped, and flat branches), and `--all-roots` modes and emit strict RFC 8259 JSON via `_dump_strict_json` (which Set `wave2-json` wraps additively with `schema_version` and `pubrun_version`).
- `src/pubrun/__main__.py::_print_warn` routes warnings to `stderr` via `pubrun.report.output.warn`, keeping `--json` `stdout` machine-parseable.
- `src/pubrun/status.py::_sanitize_terminal_text` strips ANSI escape sequences and ASCII control characters before terminal display.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `CLI-01` | immutability; manifest-safety | High | Low (`guard`) | Red-Teamer | Guarding both `can_safely_auto_close_crashed_run` and `close_out_crashed_run` on existing `reconciliation.json` and skipping `close_out_crashed_run` under `--reconcile` ensures `manifest.json` is never mutated either during or after reconciliation. |
| `CLI-02` | ux; filter-ordering | Medium | Low (`order`) | Domain Expert | Validating all CLI filters fail-closed before reconciliation, applying scope filters (`--job`, `-f`, `-F`, `--older-than`) before reconciliation, and applying status/exit-code filters (`-s`, `-S`, `--exit-code`) after reconciliation lets `pubrun status --reconcile --job <ID> -s crashed` discover and surface newly dead remote tasks in one command without mutating disk on invalid flags. |
| `CLI-03` | safety; multi-root | Medium | Low (`gate`) | Skeptic | Suppressing implicit empty-local `fallback_on_empty` when `--reconcile` is set prevents accidental sidecar writes into unrelated registered roots unless the user explicitly passes `--all-roots`. |

## Proposed changes (ordered, validatable)

1. `E-01` (`src/pubrun/reconcile/base.py`, `src/pubrun/reconcile/__init__.py`): Register built-in `SlurmReconciliationAdapter` (priority `10`) and `LocalReconciliationAdapter` (priority `20`) once in `get_default_registry()` and export them from `pubrun.reconcile`.
2. `E-02` (`src/pubrun/status.py`): Read immutable terminal `reconciliation.json` sidecars in `RunInfo` (with accurate `elapsed` and `timing_semantics`), protect reconciled runs in both `can_safely_auto_close_crashed_run` and `close_out_crashed_run`, and display sanitized reconciliation metadata in `-v` and `render_inspect`.
3. `E-03` (`src/pubrun/__main__.py`): Add CLI-only `pubrun status --reconcile` with fail-closed filter validation, wire single-run/single-root (flat, grouped, `--job`)/`--all-roots`/`--json` behavior with `stderr` warning routing, and add optional `"reconciliation"` and `"reconciliation_summary"` JSON fields.
4. `E-04` (`tests/test_reconcile_cli.py`): Add end-to-end CLI, subprocess, multi-root, immutability, timing/sanitization, and host-isolation tests.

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
2. `for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile src/pubrun/status.py src/pubrun/__main__.py || exit 1; done`

## Spec / documentation sync

N/A for Order 04. Documentation synchronization across `docs/` and `README.md` is executed by child `xjcuxd` (Order 05).

## Open questions

None. All CLI flags, `_run_status` / `_run_status_cross_root` flows, `RunInfo` classification paths, and JSON output keys are verified directly in `src/pubrun/status.py` and `src/pubrun/__main__.py`.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_cli.py -v` output confirming `get_default_registry()` returns `slurm` (priority 10) before `local` (priority 20), respects `unregister()`, and re-exports both adapters from `pubrun.reconcile`, plus pasted `python3 -m mypy src/pubrun/reconcile` output with 0 errors.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_cli.py -v
    tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_reconcile_package_reexports_builtin_adapters PASSED [  5%]
    tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_default_registry_order_unregister_persistence_and_override PASSED [ 11%]
    tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_custom_override_registered_before_first_get_default_registry_preserved PASSED [ 17%]
    ============================== 17 passed in 4.64s ==============================

    $ python3 -m mypy src/pubrun/reconcile
    Success: no issues found in 6 source files
    ```
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_cli.py tests/test_status.py tests/test_status_bugs.py -v` output confirming `RunInfo` loads valid terminal `reconciliation.json` with accurate `elapsed`/`timing_semantics`, rejects non-terminal/symlinked sidecars, both `can_safely_auto_close_crashed_run` and `close_out_crashed_run` refuse to mutate `manifest.json` when `reconciliation.json` exists, and `-v`/`render_inspect` display sanitized reconciliation details without ANSI `DIM`, plus pasted `python3 -m mypy src/pubrun/status.py` output with 0 errors.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_cli.py tests/test_status.py tests/test_status_bugs.py -v
    tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_rejects_non_terminal_and_symlinked_sidecars_without_raising PASSED [  2%]
    tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_remote_lock_reconciled_timing_semantics_populated_and_cleared PASSED [  2%]
    tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_ansi_stripping_and_zero_dim_in_verbose_and_inspect PASSED [  3%]
    tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_auto_close_helpers_refuse_reconciled_runs PASSED [  3%]
    tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_inband_finalized_manifest_wins_over_sidecar PASSED [  4%]
    ============================= 200 passed in 12.38s =============================

    $ python3 -m mypy src/pubrun/status.py
    Success: no issues found in 1 source file
    ```
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted `python3 -m pytest tests/test_reconcile_cli.py -v` output confirming `pubrun status --reconcile` validates filters fail-closed before sidecar writes, works across single-run, single-root (flat, grouped, `-v`), `--job`, `--all-roots`, and `--json`, routes warnings to `stderr`, never mutates `manifest.json`, and suppresses implicit empty-local fallback, plus pasted `python3 -m mypy src/pubrun/__main__.py` output with 0 errors.
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_cli.py -v
    tests/test_reconcile_cli.py::TestCliHelpIsolationAndFailClosed::test_status_help_lists_reconcile_flag PASSED [ 52%]
    tests/test_reconcile_cli.py::TestCliHelpIsolationAndFailClosed::test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar PASSED [ 58%]
    tests/test_reconcile_cli.py::TestCliHelpIsolationAndFailClosed::test_invalid_cli_filter_fails_closed_before_writing_sidecars PASSED [ 64%]
    tests/test_reconcile_cli.py::TestCliHelpIsolationAndFailClosed::test_host_path_isolation_import_pubrun_and_stop_never_imports_reconcile PASSED [ 70%]
    tests/test_reconcile_cli.py::TestLocalReconcileEndToEnd::test_local_dead_lock_and_running_manifest_reconcile_immutably_and_idempotently PASSED [ 76%]
    tests/test_reconcile_cli.py::TestSlurmReconcileEndToEnd::test_slurm_job_filter_oom_reconcile_and_grouped_rollup PASSED [ 82%]
    tests/test_reconcile_cli.py::TestSlurmReconcileEndToEnd::test_missing_slurm_binaries_routes_warning_to_stderr_and_keeps_stdout_valid_json PASSED [ 88%]
    tests/test_reconcile_cli.py::TestAllRootsFallbackAndSingleRun::test_all_roots_batches_across_roots_and_empty_local_does_not_fallback PASSED [ 94%]
    tests/test_reconcile_cli.py::TestAllRootsFallbackAndSingleRun::test_single_run_reconcile_touches_only_target_run PASSED [100%]
    ============================== 17 passed in 4.64s ==============================

    $ python3 -m mypy src/pubrun/__main__.py
    Success: no issues found in 1 source file
    ```
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted outputs from both commands in `## Required tests / validation` (full `python3 -m pytest tests/test_reconcile_cli.py tests/test_status.py tests/test_status_bugs.py tests/test_status_clean_table.py tests/test_slurm_grouping.py tests/test_roots.py -v` showing zero failures and zero skips, plus three-platform `mypy` on `linux`, `win32`, and `darwin` for `src/pubrun/reconcile`, `src/pubrun/status.py`, and `src/pubrun/__main__.py` with 0 errors).
  - Observed evidence:
    ```text
    $ python3 -m pytest tests/test_reconcile_cli.py tests/test_status.py tests/test_status_bugs.py tests/test_status_clean_table.py tests/test_slurm_grouping.py tests/test_roots.py -v
    collected 217 items
    tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_reconcile_package_reexports_builtin_adapters PASSED [  0%]
    tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_default_registry_order_unregister_persistence_and_override PASSED [  0%]
    tests/test_reconcile_cli.py::TestDefaultAdapterWiring::test_custom_override_registered_before_first_get_default_registry_preserved PASSED [  1%]
    tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_rejects_non_terminal_and_symlinked_sidecars_without_raising PASSED [  1%]
    tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_remote_lock_reconciled_timing_semantics_populated_and_cleared PASSED [  2%]
    tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_ansi_stripping_and_zero_dim_in_verbose_and_inspect PASSED [  2%]
    tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_auto_close_helpers_refuse_reconciled_runs PASSED [  3%]
    tests/test_reconcile_cli.py::TestRunInfoReconciliationSidecar::test_inband_finalized_manifest_wins_over_sidecar PASSED [  3%]
    tests/test_reconcile_cli.py::TestCliHelpIsolationAndFailClosed::test_status_help_lists_reconcile_flag PASSED [  4%]
    tests/test_reconcile_cli.py::TestCliHelpIsolationAndFailClosed::test_plain_status_never_imports_reconcile_or_invokes_slurm_or_writes_sidecar PASSED [  4%]
    tests/test_reconcile_cli.py::TestCliHelpIsolationAndFailClosed::test_invalid_cli_filter_fails_closed_before_writing_sidecars PASSED [  5%]
    tests/test_reconcile_cli.py::TestCliHelpIsolationAndFailClosed::test_host_path_isolation_import_pubrun_and_stop_never_imports_reconcile PASSED [  5%]
    tests/test_reconcile_cli.py::TestLocalReconcileEndToEnd::test_local_dead_lock_and_running_manifest_reconcile_immutably_and_idempotently PASSED [  5%]
    tests/test_reconcile_cli.py::TestSlurmReconcileEndToEnd::test_slurm_job_filter_oom_reconcile_and_grouped_rollup PASSED [  6%]
    tests/test_reconcile_cli.py::TestSlurmReconcileEndToEnd::test_missing_slurm_binaries_routes_warning_to_stderr_and_keeps_stdout_valid_json PASSED [  6%]
    tests/test_reconcile_cli.py::TestAllRootsFallbackAndSingleRun::test_all_roots_batches_across_roots_and_empty_local_does_not_fallback PASSED [  7%]
    tests/test_reconcile_cli.py::TestAllRootsFallbackAndSingleRun::test_single_run_reconcile_touches_only_target_run PASSED [  7%]
    ... (tests/test_status.py, tests/test_status_bugs.py, tests/test_status_clean_table.py, tests/test_slurm_grouping.py, tests/test_roots.py all PASSED)
    ============================= 217 passed in 16.40s =============================

    $ for p in linux win32 darwin; do python3 -m mypy --platform "$p" src/pubrun/reconcile src/pubrun/status.py src/pubrun/__main__.py || exit 1; done
    Success: no issues found in 8 source files
    Success: no issues found in 8 source files
    Success: no issues found in 8 source files
    ```
  - Result: pass

## Approval and execution gate

- Size assessment: standard
- Cohesion rationale: not required

Execution contract (applies once approved by a human):
1. **Open questions gate:** All open questions are resolved (zero open questions). Execute only after prerequisites `dw6l1p`, `tchbgo`, and `9w4aqx` reach `executed`.
2. **Scope fence:** Declared scope covers the five paths listed in `- Scope-Paths:` (`src/pubrun/reconcile/__init__.py`, `src/pubrun/reconcile/base.py`, `src/pubrun/status.py`, `src/pubrun/__main__.py`, `tests/test_reconcile_cli.py`). If an additional path must be edited to complete the task correctly, make the edit and justify it via `--scope-reason` at finalization (and acknowledge any declared-but-unmodified path via `--scope-ack`); stop only for a genuinely unsafe condition such as an unresolvable concurrent-edit conflict.
3. **Behavioral invariants:** Never mutate `manifest.json` during or after reconciliation, never import `pubrun.reconcile` during `import pubrun` or plain `pubrun status`, never emit ANSI `DIM`, and validate CLI filters fail-closed before writing sidecars.
4. **Honesty rule:** Paste actual command outputs in every `V-*` `Observed evidence:` field. Never claim tests or type checks passed without running them.
5. **Path-scoped commits:** Commit only this plan's changed files via `aw commit rn56i7 -- <paths>`. Never use `git add -A`, never commit unrelated files, and never push.
6. **Lifecycle transition:** After all `E-*` items are `performed`, all `V-*` items are `pass`, and `aw ipd lint --phase pre-transition` passes, in a managed lane report completed work and evidence so the runner finalizes the transition; in a direct execution outside a managed lane, run `aw ipd finalize rn56i7`.
