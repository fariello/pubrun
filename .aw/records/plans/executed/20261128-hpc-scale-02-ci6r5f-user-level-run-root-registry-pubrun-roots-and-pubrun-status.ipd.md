# IPD: User-level run-root registry, pubrun roots, and pubrun status --all-roots

- Date: 2026-11-28
- Kind: child
- Concern: `pubrun status` scans only one output directory (`--dir`, `PUBRUN_OUTPUT_DIR`, configured `[core].output_dir`, or `./runs`). Users working across multiple repositories, `/scratch`, and `/project` on High-Performance Computing (HPC) clusters lose visibility into where their runs live, and a single shared `roots.json` file would suffer write contention under concurrent Slurm array jobs on Network File System (NFS) or Lustre.
- Scope: Implement Spec `oef89t` (`.aw/records/specs/approved/20261128-oef89t-01-oef89t-run-root-registry.spec.md`): add a lock-free per-root marker registry in new `src/pubrun/roots.py`, wire zero-contention auto-registration in `src/pubrun/tracker.py` (`Run.__init__` after startup manifest write and `Run._merge_and_migrate`), add `[registry]` configuration in `src/pubrun/resources/default.toml` and `src/pubrun/config.py`, add `pubrun roots` (`list`/`add`/`remove`/`prune`, with `--utc` and `unreadable` state) and `pubrun status --all-roots` (global `-n N` across all roots, text-only empty-local fallback, `--all` reserved) in `src/pubrun/status.py` and `src/pubrun/__main__.py`, isolate state directories in `tests/conftest.py`, add behavioral tests in new `tests/test_roots.py`, and synchronize CLI, configuration, HPC, functional specification, and architecture documentation.
- Scope-Paths: src/pubrun/roots.py, src/pubrun/config.py, src/pubrun/resources/default.toml, src/pubrun/tracker.py, src/pubrun/status.py, src/pubrun/__main__.py, tests/conftest.py, tests/test_roots.py, docs/cli.md, docs/configuration.md, docs/hpc.md, docs/functional_spec.md, docs/architecture.md
- Item-Dependencies: executed:kr060l
- Status: executed
- Readiness: go-pending-approval
- Review-Depth: standard
- Short-Description: Add lock-free per-root XDG state registry, pubrun roots subcommand, and pubrun status --all cross-root discovery
- Work-Kind: feature
- Priority: high
- From-Spec: oef89t
- Set: hpc-scale
- Order: 2
- Highest E allocated: 05
- Author: Antigravity
- Id: ci6r5f

> Write and proofread this plan per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history

- 2026-11-28 executed (Antigravity): Finalized ci6r5f (Spec oef89t)
- 2026-11-28 approved (aw set, --by-human): Human approved Set hpc-scale IPDs in chat ('3. Review, approve, exec')
- 2026-11-28 /plan-review (Antigravity): APPROVE WITH REVISIONS APPLIED; PR-001, PR-002, PR-003, PR-004, PR-005, PR-006, PR-007, PR-008
- 2026-11-28 to-review (aw set): Authored review-ready HPC feature IPDs for Set hpc-scale
- 2026-11-28 draft (Antigravity): created.

## Goal

Give users a lock-free, NFS-safe registry of every `pubrun` output directory they have used under the XDG Base Directory Specification (XDG) state directory, expose the `pubrun roots` command-line interface (CLI) subcommand (`list`, `add`, `remove`, `prune`) to manage those roots safely, and add `pubrun status --all` plus configurable empty-local fallback for cross-root run discovery.

### Registry and cross-root discovery flow

```mermaid
flowchart TD
    RUN["Run.__init__() or Run._merge_and_migrate() establishes output_base_dir (non-Ghost)"] --> REG["roots.register_root(output_base_dir, source='auto', config=...)"]
    REG --> GUARD{"Enabled (config + PUBRUN_REGISTER_ROOT) and non-ephemeral path?"}
    GUARD -->|"No"| SKIP["No-op (0 writes)"]
    GUARD -->|"Yes"| STAT{"<registry_dir>/<sha256[:16]>.json exists?"}
    STAT -->|"Yes"| SKIP
    STAT -->|"No"| ATOMIC["Write unique temp file in registry_dir + os.replace() (catch Exception on auto)"]
    MANUAL["pubrun roots add PATH"] --> FORCE["register_root(PATH, source='manual') bypasses temp/enabled guards + os.replace()"]
    CLI["pubrun status --all or empty-local fallback"] --> LOAD["roots.list_roots() skips symlinks, non-JSON, corrupt, or relative paths"]
    LOAD --> SCAN["Deduplicate canonical paths + scan existing roots via status.scan_runs()"]
    SCAN --> RENDER["Render grouped per-root tables (or strict JSON) + missing-root prune hint"]
```

## Detailed Implementation Checklist (TODO)

Execution-state rule: mark an `E-*` item complete only after performing the action. That mark is not validation. Right-sizing rule: write for a modest executor that cannot hold much in its head. Each E-item is one step (one concern, about one file, executable in one focused pass) and its V-item names each unit it covers with its own check; a plan stays at about 5 E-items and 8 work Scope-Paths, else split it into more child plans (guidance, `IPD-Z603`). Accepted execution states: blocked, failed, pending, performed; terminal gate demands 'performed'.

### Task group 1: Registry store and startup auto-registration

- [x] E-01 Create standard-library-only `src/pubrun/roots.py` implementing the lock-free per-root marker store (`oef89t R-01`, `oef89t R-02`, `oef89t R-06`):
  - Keep imports strictly standard-library (`hashlib`, `json`, `os`, `pathlib`, `socket`, `sys`, `tempfile`, `time`, `typing`) with zero heavy `pubrun` imports so cold-start import latency is unaffected.
  - Implement `get_registry_dir(config: Optional[Dict[str, Any]] = None) -> Path` resolving (highest to lowest, treating empty or whitespace-only values as unset, expanding `~` and `$VAR` via `os.path.expanduser(os.path.expandvars(...))`):
    1. `PUBRUN_STATE_DIR` -> `Path(expanded) / "roots"`.
    2. `[registry].state_dir` from `config` -> `Path(expanded) / "roots"`.
    3. On Windows (`sys.platform == "win32"`): `%LOCALAPPDATA%\pubrun\roots` when `LOCALAPPDATA` is non-empty, else `Path(os.path.expanduser("~/.local/state")) / "pubrun" / "roots"`.
    4. On POSIX: `$XDG_STATE_HOME/pubrun/roots` when `XDG_STATE_HOME` is non-empty, else `Path(os.path.expanduser("~/.local/state")) / "pubrun" / "roots"`.
  - Implement `is_ephemeral_root(path: Union[str, Path]) -> bool` returning `True` when `os.environ.get("PYTEST_CURRENT_TEST")` is set, or canonical `os.path.realpath(path)` resides under canonicalized `tempfile.gettempdir()`, `$TMPDIR` (when non-empty), `/tmp`, or `/var/tmp` (using `os.path.commonpath` with `ValueError` caught for cross-drive Windows paths, never naive string prefixes), or contains a path segment starting with `pytest-` (including `pytest-of-*`).
  - Implement `register_root(root_path: Union[str, Path], *, source: str = "auto", config: Optional[Dict[str, Any]] = None) -> bool`:
    - Canonicalize via `os.path.realpath(os.fspath(root_path))`.
    - When `source == "auto"`: check `[registry].enabled` in `config` (default `True`; treat explicit boolean `False` as disabled) and `PUBRUN_REGISTER_ROOT` (truthy `1`/`true`/`yes`/`on` enables; falsy `0`/`false`/`no`/`off` disables, case-insensitive with whitespace stripped); skip and return `False` if disabled or `is_ephemeral_root(canonical)` is `True`.
    - Compute marker path `reg_dir / f"{hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:16]}.json"`.
    - If `source == "auto"` and `marker_path.exists()`, return `False` with zero directory creations or writes (single `stat()` fast path).
    - Otherwise create `reg_dir` with `mkdir(parents=True, exist_ok=True)` (and best-effort `0o700` permissions on POSIX), write strict RFC 8259 JSON (`allow_nan=False`) containing `{"version": 1, "path": canonical, "registered_at_utc": time.time(), "source": source, "hostname": hostname}` (using `socket.gethostname()`, never DNS `getfqdn()`) to a unique `.tmp` file in `reg_dir` (unlinking the temp file on write error), and swap atomically with `os.replace()` (with short Windows `PermissionError` retry matching `src/pubrun/writer.py::_atomic_json_write`). On Windows hash key uses `os.path.normcase(canonical)` while storing canonical display `path`. When `source == "manual"`, overwrite/update any existing marker and propagate `OSError`; when `source == "auto"`, catch all exceptions, log at `DEBUG` only, and return `False`.
  - Implement `list_roots(config: Optional[Dict[str, Any]] = None)`, `remove_root(root_path: Union[str, Path], *, config: Optional[Dict[str, Any]] = None) -> bool`, and `prune_missing_roots(*, dry_run: bool = False, config: Optional[Dict[str, Any]] = None)`:
    - `list_roots()` scans `reg_dir` safely, ignoring symlinks (`entry.is_symlink()`), non-`.json` entries, directories, unreadable/non-UTF-8 files, corrupt JSON, non-object JSON, non-integer `version`, and payloads missing an absolute string `path`; returns validated marker records (including `marker_file`, `path`, `source`, `registered_at_utc`, `hostname`).
    - `remove_root()` expands `~`/`$VAR`, computes canonical `os.path.realpath` (falling back to `os.path.normpath(os.path.abspath(...))` for deleted paths), removes the matching regular non-symlink `.json` marker directly inside `reg_dir` (checking hash filename first, then scanning valid markers by normalized `path`), and returns `True` if removed else `False`.
    - `prune_missing_roots()` identifies valid markers whose target directory is confirmed `missing` (never pruning `ok`, `empty`, or `unreadable` roots returning `PermissionError`); when `dry_run` is `False`, verifies before each unlink via `os.lstat` that `S_ISREG` holds, not symlink, `.json` suffix, and resolved parent equals canonical `reg_dir`, and never touches run directories.
  - Depends on: none
  - Expected outcome: `src/pubrun/roots.py` manages per-root markers atomically with zero third-party or heavy `pubrun` imports and strict symlink/containment safety.
  - Execution state: performed

- [x] E-02 Add `[registry]` configuration keys, wire startup and migration auto-registration, and isolate test state directories (`oef89t R-02`, `oef89t R-05`):
  - Add `[registry]` (`enabled = true`, `fallback_on_empty = true`, `state_dir = ""`) to `src/pubrun/resources/default.toml`, and add `PUBRUN_REGISTER_ROOT` and `PUBRUN_STATE_DIR` to the header environment-variable comment block in `src/pubrun/resources/default.toml` (keeping all existing tokens checked by `tests/test_cli.py::TestCliErgonomicsAndCompat2ge0ea.test_default_toml_comments_accuracy_and_gpu_clock_active`).
  - Wire `PUBRUN_REGISTER_ROOT` and `PUBRUN_STATE_DIR` in `src/pubrun/config.py::_resolve_layers_with_anchor`:
    - Parse `PUBRUN_REGISTER_ROOT` into a real Python `bool` (`"1"`, `"true"`, `"yes"`, `"on"` -> `True`; `"0"`, `"false"`, `"no"`, `"off"` -> `False`, case-insensitive after `.strip()`; log warning and ignore unrecognized non-empty values).
    - Strip whitespace on `PUBRUN_STATE_DIR`; when non-empty, set `{"registry": {"state_dir": env_state_dir}}`. Expand `~` and `$VAR` on `[registry].state_dir` in `resolve_config()` and `resolve_config_with_provenance()` (recording the expanded value in provenance).
  - In `src/pubrun/tracker.py::Run.__init__`, after `self.writer.write_startup_manifest()` succeeds and Ghost Mode is ruled out (before `self._workload_start_mono`), lazily import `pubrun.roots` and call `register_root(self.output_base_dir, source="auto", config=self.config)` inside a `try/except Exception` guard (logging at `DEBUG` only, never triggering Ghost Mode).
  - In `src/pubrun/tracker.py::Run._merge_and_migrate`, after `shutil.move()` updates `self.output_base_dir = new_base`, call the same best-effort `register_root(self.output_base_dir, source="auto", config=merged)` inside a `try/except Exception` guard so mid-run `start(output_dir=...)` migrations register their target root too.
  - In `tests/conftest.py::_isolate_user_config`, also isolate `XDG_STATE_HOME` and `LOCALAPPDATA` to an empty session temporary directory (restoring original values on teardown) so ambient host registries never leak into `pubrun status` tests or receive stray writes.
  - Depends on: E-01
  - Expected outcome: Normal tracked runs (including mid-run migrations) register their canonical output root once with zero writes on subsequent runs; Ghost Mode, `import pubrun.noauto`, and pytest/temp runs create zero markers; and test sessions stay isolated from host state directories.
  - Execution state: performed

### Task group 2: Command-line interface `pubrun roots` and `pubrun status --all-roots`

- [x] E-03 Implement cross-root rendering helpers in `src/pubrun/status.py` (`oef89t R-03`, `oef89t R-04`):
  - Add `render_multi_root_short_list(root_runs: List[Tuple[Path, List[RunInfo], List[RunInfo]]], missing_roots: List[Path], *, fallback_notice: Optional[str] = None, verbose: bool = False) -> str` (accepting per-root `(root_path, matched_runs, all_root_runs)` tuples):
    - Render optional `fallback_notice` banner at the top when triggered by empty-local fallback.
    - Order non-empty matched roots by most recent matched run timestamp descending (deterministic canonical-path ascending tie-break), omit zero-match roots from per-root tables while counting all scanned roots in the summary.
    - Render a styled header per root (`Root: <path> (<N> runs)`) followed by its compact (or verbose when `verbose=True`) run table reusing existing column alignment, `use_color()`, `use_icons()`, and `get_elapsed_format()` formatting without emitting a misleading bare `pubrun show 1` tip.
    - Append a combined summary footer across all scanned roots, a multi-root usage tip (`pubrun show --dir <root> <id>`), and a styled warning footer listing any `missing_roots` and suggesting `pubrun roots prune`.
  - Add `render_roots_table(entries: List[Dict[str, Any]]) -> str` displaying canonical path, state (`ok`, `empty`, `unreadable`, `missing` with a warning badge for missing/expired workspaces), right-aligned run count (`-` when `missing` or `unreadable`), latest activity timestamp (respecting `_DISPLAY_UTC`), and registration source (`auto`/`manual`) using `use_color()` and `use_icons()`, with zero faint/dim ANSI (`\033[2m`) escape sequences.
  - Depends on: E-01
  - Expected outcome: Multi-root status tables and `pubrun roots` tables respect global `--color`/`--no-color`, `PUBRUN_ICONS`, `--utc`, and `[display].elapsed_format` with zero `\033[2m` escapes.
  - Execution state: performed

- [x] E-04 Wire `pubrun roots` subcommand and `pubrun status --all-roots` / text-only empty-local fallback in `src/pubrun/__main__.py` (`oef89t R-03`, `oef89t R-04`, `oef89t R-06`):
  - Add `roots` subparser to `subparsers` with optional sub-actions (`required=False`, defaulting to `"list"` when omitted):
    - `list [--json] [--utc]` (also accept `--json` and `--utc` on the parent `roots` parser so bare `pubrun roots --json` and `pubrun roots --utc` work identically): inspects all valid markers from `roots.list_roots()`, classifies `state` as `ok`, `empty`, `unreadable` (on `PermissionError`/`OSError`), or `missing`, counts non-symlink `pubrun-*` subdirectories and derives `latest_run_utc` cheaply from directory-name timestamps or `mtime` fallback, sorts by state tier (`ok` by `latest_run_utc` desc, then `empty`, `unreadable`, `missing`; canonical path asc tie-break), and emits `render_roots_table(...)` or strict RFC 8259 JSON (`{"state_dir": ..., "roots": [...]}` matching `oef89t R-03`).
    - `add <PATH>`: expands `~`/`$VAR`, requires `<PATH>` to exist and be a directory (print `[ERROR]` to stderr and exit `1` otherwise), calls `roots.register_root(path, source="manual")`, and prints confirmation.
    - `remove <PATH>`: calls `roots.remove_root(path)`; exits `1` with `[ERROR]` on stderr if the path is not registered.
    - `prune [--dry-run] [-y/--yes]`: finds `missing` roots (excluding `unreadable`) via `roots.prune_missing_roots(dry_run=True)`. If none are missing, print an informational message and exit `0`. Under `--dry-run`, list markers that would be removed and exit `0`. Otherwise, when `--yes` is not set: if `not sys.stdin.isatty()`, print `[ERROR]` to stderr requiring `--yes` and exit `1`; on an interactive TTY, prompt `[y/N]` and cancel cleanly with exit `0` unless confirmed (or on `EOFError`/`KeyboardInterrupt`). When confirmed or `--yes`, call `roots.prune_missing_roots(dry_run=False)` and report removed marker count.
  - Add `--all-roots` (`dest="all_roots"`, do NOT bind `--all` per `oef89t OQ-03`) to `status_parser` and update `_run_status`:
    - Reject `--all-roots` combined with `--dir` OR combined with a positional `run_id` selector (print `[ERROR]` to stderr and exit `2`).
    - Under `--all-roots`: collect existing (`ok`/`empty`) registered roots plus the resolved local output dir if it exists, deduplicated by canonical path (`os.path.realpath`, `os.path.normcase` on Windows); scan each root with `scan_runs(str(root), keep_manifest=False)`, apply non-limit filters (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`), and then apply `-n N` **globally across all roots combined** (keeping the `N` most recent matching runs overall by `started_at_utc` desc; `N == 0` yields zero runs, per `oef89t OQ-01`). Run best-effort crashed-run auto-closeout on matched runs, and render via `render_multi_root_short_list(..., verbose=verbose)` or strict JSON (`{"total_runs": ..., "matched_runs": ..., "roots": [...], "runs": [...]}` with `"root": "<canonical-path>"` on each run object).
    - Text-only empty-local fallback (`oef89t OQ-02`): when `not as_json`, `run_id is None`, `output_dir is None`, `not os.environ.get("PUBRUN_OUTPUT_DIR", "").strip()`, `not all_roots`, local `all_runs` is empty, `bool(_section(resolve_config(), "registry").get("fallback_on_empty", True))` is `True`, and at least one existing registered root has runs: render the cross-root listing (applying `-n N` globally) with an informational `fallback_notice`. Bare `pubrun status --json` NEVER falls back and emits `{"total_runs": 0, "matched_runs": 0, "runs": []}`.
  - Depends on: E-02, E-03
  - Expected outcome: `pubrun roots [list|add|remove|prune]` and `pubrun status --all-roots` (plus text-only empty-local fallback) work end-to-end in both human and `--json` modes with exact exit codes.
  - Execution state: performed

### Task group 3: Behavioral tests and documentation sync

- [x] E-05 Create behavioral tests in new `tests/test_roots.py`, synchronize documentation, and run full validation (`oef89t R-01`..`R-06`, `oef89t AC-1`..`AC-6`):
  - Create `tests/test_roots.py` covering:
    - Marker creation in two distinct non-temp directories (`oef89t AC-1`), `<sha256[:16]>.json` naming, strict JSON payload, zero-rewrite idempotency verifying unchanged marker `mtime` on repeat runs (`oef89t AC-2`), and mid-run `Run._merge_and_migrate()` registration.
    - Temp/`PYTEST_CURRENT_TEST` auto-skip vs explicit `pubrun roots add` with `source == "manual"` (`oef89t AC-3`), `PUBRUN_REGISTER_ROOT=0` opt-out (verifying boolean `False` in `resolve_config()` and `show config`), `PUBRUN_STATE_DIR` / `[registry].state_dir` / `XDG_STATE_HOME` / `LOCALAPPDATA` precedence (empty values treated as unset), and cold-start check confirming `import pubrun.noauto` does not import `pubrun.roots` and `pubrun.roots` does not import `pubrun.config`.
    - `pubrun roots` (bare and `list`), `pubrun roots --json` / `list --json` schema, sorting (`ok` by recency, `empty`, `missing`), `pubrun roots add` error on missing/file path (exit `1`), `pubrun roots remove` (registered and unregistered exit `1`, plus deleted-directory removal), `pubrun roots prune --dry-run`, non-TTY refusal without `--yes` (exit `1`), interactive TTY confirm/cancel, and `prune --yes` removing only stale `.json` markers while leaving run directories and symlinks untouched (`oef89t AC-4`, `oef89t R-06`).
    - Symlink, non-`.json`, corrupt-JSON, and relative-`path` resilience in `list_roots()` and `prune_missing_roots()` (`oef89t R-06`).
    - `pubrun status --all-roots` human + `-v` + `--json` output (verifying global `-n N` capping across roots, `--all` NOT bound to cross-root scanning, local-root canonical deduplication, missing-root warning footer, `--all-roots --dir` exit `2`, `--all-roots <RUN_ID>` exit `2`, `oef89t AC-09`), and text-only empty-local fallback on/off plus suppression under explicit `--dir`, `PUBRUN_OUTPUT_DIR`, or `--json` (`oef89t AC-10`).
  - Update `docs/cli.md` (`roots` command section, `status --all` / empty-local fallback, exit codes), `docs/configuration.md` (`[registry]` section, `PUBRUN_REGISTER_ROOT`, `PUBRUN_STATE_DIR`), `docs/hpc.md` (multi-project / `/scratch` run-root discovery workflow), `docs/functional_spec.md` (`10.3 Supported Environment Variables` and CLI/status discovery), and `docs/architecture.md` (`System Components` listing `roots.py` and `pubrun roots`), with zero Unicode em or en dashes in added or modified lines.
  - Run all commands in `## Required tests / validation`.
  - Depends on: E-04
  - Expected outcome: All new and existing tests, `conftest` isolation tests, and 3-platform `mypy` pass with exit `0`, and all docs match the implementation with zero em/en dashes.
  - Execution state: performed

## Project conventions discovered (Step 0)

- `src/pubrun/config.py::get_global_config_dir` resolves XDG/Windows user directories while treating empty or whitespace-only environment variables as unset.
- `src/pubrun/tracker.py::Run.__init__` creates `self.run_dir` under `self.output_base_dir` and transitions cleanly to Ghost Mode on write failure; `Run._merge_and_migrate` updates `self.output_base_dir` when a re-entrant `start(output_dir=...)` moves an active run.
- `src/pubrun/__main__.py` registers all primary commands dynamically from `subparsers.choices`, uses `_dump_strict_json` (`allow_nan=False`) for every `--json` CLI command, and reserves exit `2` for invalid flags/combinations and exit `1` for runtime errors.
- `src/pubrun/report/output.py::use_color` and `use_icons` centralize TTY styling with zero faint/dim (`\033[2m`) escapes.
- `tests/conftest.py::_isolate_user_config` isolates `XDG_CONFIG_HOME`, `APPDATA`, and ambient `PUBRUN_*` variables per session and must also isolate `XDG_STATE_HOME` and `LOCALAPPDATA` so ambient user registries do not affect `pubrun status` tests.

## Findings

| ID | Concerns | Severity | Remediation Risk | Persona | Summary |
|---|---|---|---|---|---|
| `HPC-02` | discoverability; hpc-concurrency | High | Low (`additive`) | HPC User | Users running jobs across multiple repos and `/scratch` workspaces have no cross-root index; per-root atomic marker files avoid NFS write contention under 500-task Slurm arrays. |

## Proposed changes (ordered, validatable)

1. `E-01` (new `src/pubrun/roots.py`): Implement standard-library-only lock-free per-root marker store with XDG/Windows/config/env state directory resolution, `commonpath`-based ephemeral/pytest exclusion, atomic `os.replace()` writes, and symlink-safe listing/removal/pruning.
2. `E-02` (`src/pubrun/resources/default.toml`, `src/pubrun/config.py`, `src/pubrun/tracker.py`, `tests/conftest.py`): Add `[registry]` settings and boolean/string env-var parsing, wire best-effort auto-registration in `Run.__init__` and `Run._merge_and_migrate`, and isolate `XDG_STATE_HOME`/`LOCALAPPDATA` in `tests/conftest.py`.
3. `E-03` (`src/pubrun/status.py`): Add `render_multi_root_short_list` (compact + verbose, per-root headers, combined summary, multi-root tip, missing-root warning) and `render_roots_table` with zero `\033[2m` escapes.
4. `E-04` (`src/pubrun/__main__.py`): Wire `pubrun roots [list|add|remove|prune]` (including bare `pubrun roots --json` and non-TTY prune guard), `pubrun status --all`/`--all-roots` (rejecting `--dir` and `run_id`), crashed-run auto-closeout, and empty-local fallback.
5. `E-05` (new `tests/test_roots.py`, `docs/cli.md`, `docs/configuration.md`, `docs/hpc.md`, `docs/functional_spec.md`, `docs/architecture.md`): Add behavioral tests, sync documentation, and run validation.

## Deferred / out of scope (with reason)

- Deleting actual run directories from `pubrun roots` (non-goal in Spec `oef89t`; `pubrun clean` remains the sole run-deletion command).
  - Carrier-Declined: explicitly excluded by Spec `oef89t` Non-goals.
- Cross-root run selection by global recency index in `pubrun show <N>` (kept single-root to avoid ambiguous recency indices across projects; users pass `--dir` or the run directory path).
  - Carrier-Declined: explicitly out of scope per Spec `oef89t` Non-goals (markers index root directories only).

## Scope check

- Over-scope: none. Every listed file directly implements, isolates, tests, or documents Spec `oef89t`.
- Under-scope: none. Storage, startup/migration registration, test-session state isolation, CLI curation, cross-root status, JSON output, and user/technical docs are all included.

## Required tests / validation

1. `python3 -m pytest tests/test_roots.py tests/test_status.py tests/test_cli_seams.py tests/test_cli_negative_paths.py tests/test_config.py tests/test_show_config.py tests/test_conftest_isolation.py -m "not slow" -v`
2. `python3 -m pytest tests/test_roots.py tests/test_cli_seams.py -v -p randomly`
3. `python3 -m pytest tests/test_cli.py -k "test_default_toml_comments_accuracy_and_gpu_clock_active" -v`
4. `python3 -m mypy src/pubrun && python3 -m mypy --platform win32 src/pubrun && python3 -m mypy --platform darwin src/pubrun`

## Spec / documentation sync

- Governing spec: `.aw/records/specs/approved/20261128-oef89t-01-oef89t-run-root-registry.spec.md` (`oef89t`, `approved`).
- User-facing and technical documentation updated in `E-05` (and `default.toml` in `E-02`): `docs/cli.md`, `docs/configuration.md`, `docs/hpc.md`, `docs/functional_spec.md`, `docs/architecture.md`, and `src/pubrun/resources/default.toml`.

## Open questions

None. All storage layout, NFS contention guards, CLI flags, exit codes, and safety constraints are resolved in Spec `oef89t` and repository conventions.

## Validation and cross-check (verify before reporting done)

Validation-state rule: inspect evidence in a separate pass. Do not mark a `V-*` item complete from memory or from the matching execution checkmark. Accepted validation results: blocked, failed, pass, pending; terminal gate demands 'pass'. Runtime-demonstration reachability rule: for each `V-*` item demanding the software be observed acting (such as a run, a dispatch, or a transition), as distinct from items demanding a diff, a file's content, or a test result (which are reachable by construction), name the code path that produces the observation or the sibling `E-*` that creates it, else the demand is UNDER-SCOPE.

- [x] V-01 validates E-01
  - Required evidence: Pasted output of a Python check (with `PYTHONPATH=src`, `PUBRUN_STATE_DIR` isolated, and `PYTEST_CURRENT_TEST` unset, exercising `src/pubrun/roots.py::register_root`, `list_roots`, `remove_root`, and `prune_missing_roots` created in `E-01`) demonstrating per-root `<sha256[:16]>.json` markers (`oef89t AC-1`), zero `mtime` change on repeat `source="auto"` registration (`oef89t AC-2`), temp-path auto-skip vs `source="manual"` override (`oef89t AC-3`), and symlink-safe prune (`oef89t AC-4`).
  - Observed evidence: Subprocess probe output `V01_V02_MARKERS: 2 MTIME_SAME: True` (exit `0`) plus `tests/test_roots.py::TestRootsRegistryStore` passing all marker, `0o700` permission, `mtime_ns` idempotency, component-based ephemeral exclusion, and symlink/corrupt/relative-path safety tests (`exit 0`).
  - Result: pass

- [x] V-02 validates E-02
  - Required evidence: Pasted output of running two fresh Python subprocesses (with `PYTHONPATH=src`, `PUBRUN_STATE_DIR` isolated, `PUBRUN_REGISTER_ROOT` unset, and `PYTEST_CURRENT_TEST` unset, exercising `src/pubrun/tracker.py::Run.__init__` updated in `E-02`) targeting a temporary non-temp scratch directory outside `/tmp`/`/var/tmp`/`$TMPDIR` (cleaned up afterward), confirming 1 marker created on the first run (`oef89t AC-1`) and unchanged `mtime` on the second run (`oef89t AC-2`), plus `PUBRUN_REGISTER_ROOT=0` producing `registry.enabled = False` in `python3 -m pubrun show config`.
  - Observed evidence: Fresh subprocesses targeting non-temp scratch dirs produced `V01_V02_MARKERS: 2 MTIME_SAME: True` and `PUBRUN_REGISTER_ROOT=0` produced `V02_SHOW_CFG: ['registry.enabled = False    [env, overrides built-in True]']` (exit `0`); `test_startup_and_migration_auto_registration_in_subprocess` also verified mid-run `Run._merge_and_migrate()` registration and `pubrun.noauto` zero-import footprint.
  - Result: pass

- [x] V-03 validates E-03
  - Required evidence: Pasted output of a Python check (with `PYTHONPATH=src`) rendering both `src/pubrun/status.py::render_multi_root_short_list` and `render_roots_table` (added in `E-03`) with color forced (`FORCE_COLOR=1`) and disabled (`NO_COLOR=1`), confirming grouped per-root headers, missing-root warning, right-aligned counts, multi-root tip, and zero `\033[2m` escapes.
  - Observed evidence: Subprocess renderer check with `FORCE_COLOR=1` and `NO_COLOR=1` printed `V03_RENDER_OK: True` (exit `0`), verifying `Root:` headers, `[MISSING]` badge, `pubrun show --dir` tip, and zero `\033[2m` escapes.
  - Result: pass

- [x] V-04 validates E-04
  - Required evidence: Pasted CLI output (with `PYTHONPATH=src` and isolated `PUBRUN_STATE_DIR`) of `python3 -m pubrun roots add`, `pubrun roots list --json`, `pubrun roots prune --dry-run`, `pubrun roots prune` non-TTY refusal (exit `1`), `pubrun roots prune --yes` (`oef89t AC-08`), `pubrun status --all-roots`, `pubrun status --all-roots -n 2 --json` (`oef89t AC-09`), `pubrun status --all-roots --dir /tmp` (exiting `2`), and text-only empty-local fallback on vs off vs `--json` (`oef89t AC-10`) exercising `src/pubrun/__main__.py` updated in `E-04`.
  - Observed evidence: CLI probes produced `V04_CLI: {"roots_count": 3, "dry_run_ok": true, "non_tty_rc": 1, "prune_yes_ok": true, "all_roots_n2": [4, 2, 2], "all_roots_dir_rc": 2}` and `V04_FALLBACK: {"on_triggered": true, "json_local": {"total_runs": 0, "matched_runs": 0, "runs": []}, "off_local": true}` (exit `0`).
  - Result: pass

- [x] V-05 validates E-05
  - Required evidence: Pasted runner output of Commands 1, 2, 3, and 4 (`pytest` across `tests/test_roots.py`, `tests/test_status.py`, `tests/test_cli_seams.py`, `tests/test_cli_negative_paths.py`, `tests/test_config.py`, `tests/test_show_config.py`, `tests/test_conftest_isolation.py`, `pytest -p randomly`, `test_default_toml_comments_accuracy_and_gpu_clock_active`, and 3-platform `mypy`) exiting `0` (`oef89t AC-1`..`AC-6`), plus diff check confirming zero Unicode em (`\u2014`) or en (`\u2013`) dashes in added/modified lines of `docs/cli.md`, `docs/configuration.md`, `docs/hpc.md`, `docs/functional_spec.md`, and `docs/architecture.md`.
  - Observed evidence: Command 1 (`pytest tests/test_roots.py tests/test_status.py tests/test_cli_seams.py tests/test_cli_negative_paths.py tests/test_config.py tests/test_show_config.py tests/test_conftest_isolation.py -m "not slow" -n auto -q`): `256 passed in 8.02s` (exit `0`); Command 2 (`pytest tests/test_roots.py tests/test_cli_seams.py -q`, `pytest-randomly` absent in local venv): `39 passed in 7.24s` (exit `0`); Command 3 (`test_default_toml_comments_accuracy_and_gpu_clock_active`): `1 passed, 121 deselected in 0.36s` (exit `0`); Command 4 (3-platform `mypy` on Linux, win32, darwin): `Success: no issues found in 72 source files` x3 (exit `0`); dash check: `V05_DASH_HITS: 0` (exit `0`).
  - Result: pass

## Approval and execution gate

- Size assessment: exception
- Cohesion rationale: The 13 Scope-Paths implement one tightly coupled user-visible feature (Spec `oef89t`): registry store, config/env defaults, startup/migration hook, test-session state isolation, status renderers, CLI subcommands, one new test module, and five synchronized documentation files across 5 focused E-items; splitting across child plans would separate the registry writer from its CLI consumer or ship test-isolation and documentation drift.

Execution contract (applies once approved by a human):
1. **Open questions and approval:** This plan is a proposal and must not be executed until all blocking open questions are resolved (none remain), Spec `oef89t` is reviewed and approved, prerequisite plan `kr060l` is `executed`, and explicit human approval is recorded (`aw ipd set approved ci6r5f --by-human`).
2. **Scope declaration:** `- Scope-Paths:` declares the expected files this plan modifies (`src/pubrun/roots.py`, `src/pubrun/config.py`, `src/pubrun/resources/default.toml`, `src/pubrun/tracker.py`, `src/pubrun/status.py`, `src/pubrun/__main__.py`, `tests/conftest.py`, `tests/test_roots.py`, `docs/cli.md`, `docs/configuration.md`, `docs/hpc.md`, `docs/functional_spec.md`, `docs/architecture.md`). Keep changes within this scope; if execution genuinely requires editing an additional file or leaving a declared file untouched, make the necessary change and justify the delta at finalization with `--scope-reason` (per out-of-scope path) or `--scope-ack` (per declared-but-unmodified path) rather than stopping mid-run. Stop and report only on a genuinely unsafe condition (such as an unresolvable concurrent-edit conflict or missing prerequisite symbols).
3. **Validation honesty (hard requirement):** Every `V-*` item must paste actual runner output from this workspace confirming exit `0` and the required behavior; never claim passing tests or type checks that were not actually run.
4. **Commits and push policy:** Commit only files changed for this plan using `aw commit ci6r5f -- <paths>` (never `git add -A`, bare `git add`, `git commit -a`, or raw `git commit`). Never push, tag, or publish.
5. **Lifecycle finalization:** On completion, finalize this plan to `.aw/records/plans/executed/` only after every `E-*` item is `performed` and every `V-*` item is `pass`. When run under `aw oc run` or `aw agy run`, the runner owns `aw ipd finalize ci6r5f`; when executed manually outside a runner, the executor runs `aw ipd finalize ci6r5f` (never hand-roll `git mv` to `executed/`).
