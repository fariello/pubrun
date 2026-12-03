# Spec: User-Level Run-Root Registry and Cross-Root Discovery

- Id: oef89t
- Status: implemented
- Graduated-To: hpc-scale
- Short-Description: Lock-free XDG state run-root registry with pubrun roots CLI and pubrun status --all-roots cross-root listing
- Author: Antigravity

> Write and proofread this spec per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-12-03 implemented (aw specs): Implemented by ci6r5f (commit 09c3e246, finalized 736549e2); verified tests/test_roots.py on HEAD.
- 2026-12-03 implementing (aw specs): Executed via IPD ci6r5f (Set hpc-scale, commit 09c3e246)
- 2026-11-28 approved (aw set, --by-human): Human approved specs in chat ('3. Review, approve, exec')
- 2026-11-28 note (aw specs): /spec-review (Antigravity): APPROVE WITH REVISIONS APPLIED; Round 3 resolved SR-011 (OQ-03)
- 2026-11-28 note (aw specs): /spec-review (Antigravity): REVIEWED - OPEN QUESTIONS; Round 2 resolved SR-001/SR-002 (OQ-01/OQ-02), opened SR-011 (OQ-03)
- 2026-11-28 note (aw specs): /spec-review (Antigravity): REVIEWED - OPEN QUESTIONS; SR-001..SR-010
- 2026-11-28 reviewed (aw set): REVIEWED - OPEN QUESTIONS; SR-001..SR-010 (SR-001, SR-002 open as OQ-01, OQ-02)
- 2026-11-28 to-review (aw specs): Authored complete review-ready spec
- 2026-11-28 created (aw specs): Lock-free XDG state run-root registry with pubrun roots CLI and pubrun status --all cross-root listing

## Scope

Define a user-level, Network File System (NFS)-safe registry of `pubrun` base output directories (called **run roots**, such as `./runs` or `/scratch/proj/runs`, each containing `pubrun-*` run directories), automatic registration during run startup and directory migration, the `pubrun roots` Command-Line Interface (CLI) command family, and cross-root listing in `pubrun status`.

### Neighbouring specifications and dependencies

- **Independent of sibling spec `y06otn`** (upward `.pubrun.toml` discovery and config-relative `[core].output_dir`): `oef89t` does not depend on `y06otn` and can ship in either order. When `y06otn` is also implemented, `Run.__init__` and `pubrun status` resolve the project-anchored `[core].output_dir` first, and `oef89t` canonicalizes and registers (or checks for empty-local fallback) that resolved directory.
- **Independent of sibling spec `rnh8y4`** (Slurm array metadata capture and array-task rollup grouping in `pubrun status`): `oef89t` does not depend on `rnh8y4` and can ship in either order. When `rnh8y4` is also implemented, per-root rendering in `pubrun status --all-roots` composes with array grouping within each root and preserves any per-run `scheduler` and grouping metadata in `--json` output.

## Problem

`pubrun status` inspects only one run root resolved from `--dir`, `PUBRUN_OUTPUT_DIR`, configured `[core].output_dir`, or `./runs` (`src/pubrun/status.py::_resolve_output_dir`, `src/pubrun/__main__.py::_run_status`). Researchers working across multiple repositories, `/scratch`, and `/project` on High-Performance Computing (HPC) clusters lose track of where their runs live. A single-file registry (such as one shared `roots.json`) requires read-modify-write updates that risk write contention and lost updates when hundreds of Slurm array tasks start simultaneously on NFS or Lustre.

## Goals

1. Maintain a user-level index of known run roots under the XDG Base Directory Specification (XDG) state directory using per-root marker files so registration needs zero file locking, concurrent batch jobs never lose updates, and steady-state runs perform zero writes (one `stat()` call per task).
2. Automatically register non-ephemeral run roots on first use (and after mid-run output-directory migration) while excluding temporary and `pytest` directories so test suites never pollute the user's registry.
3. Provide `pubrun roots` (`list`, `add`, `remove`, `prune`) to inspect, curate, and clean stale registry markers without ever deleting user run directories.
4. Provide `pubrun status --all-roots` and configurable empty-local fallback when no local runs exist so users can view runs across all registered roots grouped by directory.

## Non-goals

- Deleting run directories on disk from `pubrun roots remove` or `pubrun roots prune` (those commands manage registry markers only; `pubrun clean` remains the sole run-deletion command).
- Maintaining a global database of individual runs (markers index run roots only; `pubrun status` scans run directories on demand).
- Extending cross-root run-selector resolution to other CLI commands (`pubrun show`, `pubrun diff`, `pubrun clean`, `pubrun inspect`, `pubrun methods`, `pubrun res`, `pubrun rerun`, `pubrun combined`, or `pubrun ui`); users continue to pass `--dir <root>` or a direct run directory path to those commands.
- Adding a configurable default display row limit for `pubrun status` (such as `[display].default_limit = 100` lifted by `--all`); that feature belongs in a dedicated follow-up specification, and `oef89t` uses `--all-roots` so `--all` remains reserved for lifting a default display limit (consistent with `pubrun methods --all` and `pubrun show config --all`).
- Owning upward `.pubrun.toml` discovery or config-relative `[core].output_dir` resolution (owned by spec `y06otn`) or Slurm array rollup grouping in `pubrun status` (owned by spec `rnh8y4`).
- Syncing registries across distinct home directories or remote hosts without shared storage.

## Entities and registration flow

```mermaid
erDiagram
    STATE_DIR ||--|| ROOTS_DIR : contains
    ROOTS_DIR ||--o{ ROOT_MARKER : contains
    ROOT_MARKER ||--o| RUN_ROOT : references
    RUN_ROOT ||--o{ RUN_DIR : holds
```

```mermaid
flowchart TD
    START["Run.__init__() startup manifest verified, or Run._merge_and_migrate() moves run_dir"] --> ENABLED{"Ghost Mode active or registry.enabled is false?"}
    ENABLED -->|"Yes"| SKIP["Skip registration"]
    ENABLED -->|"No"| CANON["Resolve canonical path = os.path.realpath(output_base_dir)"]
    CANON --> TEMP{"PYTEST_CURRENT_TEST set or temporary/pytest path?"}
    TEMP -->|"Yes"| SKIP
    TEMP -->|"No"| HASH["Compute marker path: roots_dir/<sha256(key)[:16]>.json"]
    HASH --> EXISTS{"marker_path.exists()? (single stat)"}
    EXISTS -->|"Yes"| DONE["Zero writes (steady state)"]
    EXISTS -->|"No"| WRITE["Create roots_dir (0o700 POSIX), write unique .tmp file, os.replace(tmp, marker_path)"]
    WRITE --> DONE
```

## Functional requirements

### R-01: Lock-free per-root marker store
The registry must live in a new standard-library-only module `src/pubrun/roots.py`:
- **State directory and roots marker directory:**
  - Define the **state directory** (`<state_dir>`) by precedence (highest to lowest):
    1. Non-empty stripped `PUBRUN_STATE_DIR` environment variable (expanding `~` and `$VAR` via `os.path.expanduser(os.path.expandvars(...))`).
    2. Non-empty stripped `[registry].state_dir` configuration key (expanding `~` and `$VAR`).
    3. Platform default:
       - Portable Operating System Interface (POSIX): `$XDG_STATE_HOME/pubrun` when `XDG_STATE_HOME` is non-empty after stripping whitespace, else `~/.local/state/pubrun`.
       - Windows: `%LOCALAPPDATA%\pubrun` when `LOCALAPPDATA` is non-empty after stripping whitespace, else `~/.local/state/pubrun`.
  - Marker files must live directly inside the **roots marker directory** `<roots_dir> = <state_dir>/roots`.
- **Marker filename and canonicalization:**
  - Canonicalize each run root with `os.path.realpath`.
  - Compute the hash key from the UTF-8 encoding of the canonical path (using `os.path.normcase(canonical_path)` on Windows so case-only path variants map to one marker while storing the canonical display string in `"path"`).
  - Store one marker file per run root: `<roots_dir>/<sha256(key_utf8)[:16]>.json`.
- **Marker JSON payload (strict Request for Comments (RFC) 8259 JSON, `allow_nan=False`):**
  ```json
  {
    "version": 1,
    "path": "/canonical/path/to/runs",
    "registered_at_utc": 1795842557.12,
    "source": "auto",
    "hostname": "node01"
  }
  ```
  - `registered_at_utc` is a finite Coordinated Universal Time (UTC) POSIX epoch float (`time.time()`).
  - `hostname` is the local node hostname (`socket.gethostname()`, or `""` if unavailable; must not invoke DNS lookups such as `getfqdn()`).
- **Atomic lock-free creation:**
  - Create `<roots_dir>` on demand (`mkdir(parents=True, exist_ok=True)`), applying best-effort `0o700` permissions on POSIX (matching `run_dir` in `src/pubrun/tracker.py`).
  - Write to a unique temporary file in `<roots_dir>` whose filename does not end in `.json` (for example `.tmp`), flush and close it, and swap it into place with `os.replace()` (no `fsync` required).
  - On Windows, retry transient `PermissionError` during `os.replace()` with short backoff (matching `src/pubrun/writer.py::_atomic_json_write`).
  - On any write or replace error, unlink the temporary file on a best-effort basis so failed writes leave no orphaned `.tmp` files.
  - Concurrent tasks targeting different roots write distinct filenames; concurrent tasks racing on the first registration of the same root perform idempotent atomic replaces of semantically equivalent markers (last writer wins without corruption; `registered_at_utc` and `hostname` reflect the winning writer).

### R-02: Zero-contention auto-registration on run startup and migration
Wire best-effort auto-registration into `src/pubrun/tracker.py`:
- **Call sites:**
  1. In `Run.__init__`, after `self.writer.write_startup_manifest()` succeeds and Ghost Mode (pubrun's fail-open fallback when `run_dir` creation or startup manifest writing fails) is ruled out, and before `t1` (`self._workload_start_mono`).
  2. In `Run._merge_and_migrate`, after `shutil.move()` successfully moves `self.run_dir` and updates `self.output_base_dir = new_base`, using the merged configuration.
- **Enablement:** Skip registration when the resolved `[registry].enabled` boolean (from `self.config`, already incorporating `PUBRUN_REGISTER_ROOT` and API overrides per `R-05`) is `false`.
- **Ephemeral and test-path exclusion (when `source == "auto"`):**
  - Skip registration if `PYTEST_CURRENT_TEST` is set (non-empty) in `os.environ`, OR
  - Canonicalize `self.output_base_dir` via `os.path.realpath` and skip if:
    - the canonical path equals or is a descendant (checked by path components, never raw string prefix) of canonicalized `tempfile.gettempdir()`, non-empty `TMPDIR`, `TEMP`, or `TMP` environment variables, or (on POSIX) canonicalized `/tmp` or `/var/tmp`, OR
    - any path component starts with `pytest-`.
- **Steady-state zero-write fast path:** Check `marker_path.exists()` before creating `<roots_dir>` or writing. If the marker already exists, perform zero writes (one `stat()` call total per task).
- **Strict fail-open isolation:** Catch all `OSError` and `Exception`, log at `DEBUG` level only, never raise into the host script, and never trigger Ghost Mode.
- **Minimal import footprint:** `src/pubrun/roots.py` must import only Python standard library modules (for example `hashlib`, `json`, `logging`, `os`, `pathlib`, `socket`, `sys`, `tempfile`, `time`, `uuid`) with zero third-party dependencies and zero imports from heavy `pubrun` capture, report, or status modules on the registration path.

### R-03: `pubrun roots` CLI subcommand
Register a new `roots` subcommand in `src/pubrun/__main__.py`, honoring `pubrun`'s standard CLI output conventions (`--color`/`--no-color`, `NO_COLOR`, `FORCE_COLOR`, `PUBRUN_COLOR`, `[display].color`, `--utc`, and textual status labels from `src/pubrun/report/output.py` so color is never the sole signal):
- **`pubrun roots [--json] [--utc]` / `pubrun roots list [--json] [--utc]`:**
  - Lists all valid markers in `<roots_dir>`.
  - When no valid markers exist, exits `0`: prints guidance explaining automatic registration and `pubrun roots add <PATH>` in text mode, or emits `{"state_dir": "<roots_dir>", "roots": []}` under `--json`.
  - For each registered root, reports:
    - canonical path;
    - state: `ok` (directory exists and contains at least one non-symlink `pubrun-*` subdirectory), `empty` (directory exists with zero non-symlink `pubrun-*` subdirectories), `missing` (path does not exist or is not a directory), or `unreadable` (directory exists but cannot be scanned due to `PermissionError` or other `OSError`; never classified as `missing`);
    - run directory count (non-symlink `pubrun-*` subdirectories; `null` in JSON / `-` in text when `missing` or `unreadable`);
    - latest run timestamp if available (derived cheaply from `pubrun-*` directory-name timestamps or directory `mtime` fallback without parsing every `manifest.json`; formatted via `--utc` or local time in text mode, UTC epoch float or `null` in JSON);
    - registration source (`auto` or `manual`), flagging `missing` roots (such as expired scratch workspaces) with a textual warning badge.
  - Sorts roots by state tier and activity: `ok` roots first sorted by latest activity descending, followed by `empty`, `unreadable`, and `missing` roots, with deterministic canonical-path ascending tie-breaking.
  - `--json` emits strict RFC 8259 JSON to stdout (no extra text banners on stdout):
    ```json
    {
      "state_dir": "/path/to/state/pubrun/roots",
      "roots": [
        {
          "path": "/canonical/path/to/runs",
          "state": "ok",
          "run_count": 12,
          "latest_run_utc": 1795842557.0,
          "source": "auto",
          "registered_at_utc": 1795842557.12,
          "hostname": "node01",
          "marker_file": "0123456789abcdef.json"
        }
      ]
    }
    ```
- **`pubrun roots add <PATH>`:**
  - Expands `~` and `$VAR` on `<PATH>`. Requires `<PATH>` to exist and be a directory; otherwise prints an `[ERROR]` message to stderr and exits `1`.
  - Canonicalizes `<PATH>` and writes a `source: "manual"` marker (bypassing temp-path auto-skip so users can explicitly register any directory they choose). Re-adding an already-registered path is idempotent (updates the marker with `source: "manual"` and exits `0`).
  - If writing the marker fails (for example, unwritable `<roots_dir>`), prints an `[ERROR]` message to stderr and exits `1`.
- **`pubrun roots remove <PATH>`:**
  - Expands `~` and `$VAR` on `<PATH>` and canonicalizes via `os.path.realpath` (falling back to `os.path.normpath(os.path.abspath(...))` if the directory was already deleted).
  - Looks up the marker by computed hash filename, and if absent, falls back to matching the normalized stored `"path"` field among valid markers in `<roots_dir>` (so deleted paths shown by `pubrun roots` can always be removed).
  - Applies the confinement and non-symlink safety checks in `R-06` before unlinking the marker file, never touches user run directories, and exits `0` on removal or exits `1` with an `[ERROR]` message to stderr if the path is not registered.
- **`pubrun roots prune [--dry-run] [--yes]`:**
  - Identifies all valid markers whose target directory is confirmed `missing` (excludes `ok`, `empty`, and `unreadable` roots, and ignores non-`.json` or malformed files per `R-06`).
  - When zero `missing` markers exist, prints an informational notice and exits `0` without prompting.
  - Under `--dry-run`, prints which markers would be removed, changes nothing, and exits `0` (even on a non-interactive terminal without `--yes`).
  - Without `--yes`, prompts for confirmation (`[y/N]`, defaulting to No) on an interactive terminal (teletypewriter, TTY), cancelling cleanly with exit `0` on decline, `EOFError`, or `KeyboardInterrupt`. On a non-TTY stream without `--yes`, refuses with an `[ERROR]` message to stderr instructing the user to pass `--yes` and exits `1`.
  - Applies the `R-06` safety checks before unlinking each marker file and never touches user run directories.

### R-04: Cross-root discovery in `pubrun status`
Extend `src/pubrun/status.py` and `src/pubrun/__main__.py::_run_status`:
- **Explicit cross-root listing (`pubrun status --all-roots`):**
  - Register `--all-roots` on `pubrun status` (do NOT bind `--all` to cross-root scanning; `--all` remains reserved for a future default display limit override per `OQ-03`).
  - Reject `--all-roots` combined with `--dir` (exit `2` with an `[ERROR]` message to stderr).
  - Reject `--all-roots` combined with a positional `RUN` selector (exit `2` with an `[ERROR]` message to stderr guiding the user to pass `--dir <root> <RUN>` or a direct run directory path).
  - Collect all existing (`ok` / `empty`) registered roots plus the resolved local run root if it exists, deduplicated by canonical path (`os.path.realpath`, plus `os.path.normcase` on Windows) so a directory is never scanned twice.
  - Scan each candidate root with `src/pubrun/status.py::scan_runs(str(root), keep_manifest=False)`, apply standard non-limit run filters (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`), and then apply `-n N` (`--limit N`) **globally across all roots combined** (keeping the `N` most recent matching runs overall by `started_at_utc` descending, grouped under their respective root headers; `N == 0` matches zero runs, failing closed; per `OQ-01`). Preserve `_run_status`'s best-effort `can_safely_auto_close_crashed_run` behavior on matched crashed runs without failing the listing on `OSError`.
  - Order non-empty matched roots by most recent matched run timestamp descending (deterministic canonical-path ascending tie-break). Omit roots with zero matched runs from per-root rendered tables while still counting scanned roots in the summary and JSON `"roots"` metadata.
  - Support both default short tables and `-v`/`--verbose` blocks (and `--utc`), rendering each root under a styled header (`Root: <path> (<N> runs)`) with a combined summary footer across all scanned roots, a warning footer noting any `missing` roots (suggesting `pubrun roots prune`), and a cross-root discovery tip instructing the user to inspect runs with `pubrun show --dir <root> <id>` (never printing a broken bare `pubrun show 1` tip for non-local roots).
  - When zero runs exist across all scanned roots (or no roots are registered), exit `0` and print a clear empty-state message (plus any `missing`-root warning). When runs exist but filters match zero, print a cross-root `0 of N runs matched` message and exit `0`.
  - Under `pubrun status --all-roots --json`, emit strict RFC 8259 JSON to stdout only (no extra banners or warnings printed to stdout) containing `total_runs`, `matched_runs` (`<= N` when `-n N` is given), `roots` (per-root metadata list including `path`, `state`, `total_runs`, `matched_runs`), and `runs` (each serialized run object including `"root": "<canonical-path>"`).
- **Empty-local fallback:**
  - Triggers when `pubrun status` is invoked in text mode (NOT `--json`) with NO `RUN` selector, NO `--dir`, NO non-empty stripped `PUBRUN_OUTPUT_DIR`, NO `--all-roots`, `[registry].fallback_on_empty` is `true` (default), the resolved local run root does not exist or has zero runs, and at least one existing registered root has runs.
  - Displays the cross-root grouped listing (applying `-n N` globally across all roots per `OQ-01`) with an informational header noting that no local runs were found and registered roots are shown instead. If runs exist in registered roots but active filters match zero, displays the cross-root zero-match message with that informational header rather than claiming no runs exist locally.
  - When `--dir`, non-empty stripped `PUBRUN_OUTPUT_DIR`, or `--json` is supplied without `--all-roots`, never falls back to other roots (bare `pubrun status --json` stays strictly local and emits `{"total_runs": 0, "matched_runs": 0, "runs": []}` when local runs are empty, per `OQ-02`).

### R-05: Configuration, environment surface, and test isolation
Add `[registry]` to `src/pubrun/resources/default.toml` (including updating the top-of-file environment-variable comment) and wire layers and expansion in `src/pubrun/config.py`:
- `[registry].enabled = true` (overridden by `PUBRUN_REGISTER_ROOT` in `config.py::_resolve_layers`, accepting truthy `1`, `true`, `yes`, `on` and falsy `0`, `false`, `no`, `off`, case-insensitive and whitespace-trimmed, matching `src/pubrun/_config_boot.py::_auto_start_mode`; unrecognized non-empty values log a warning and fall back to the lower config layer without crashing). API overrides (`pubrun.start(registry={"enabled": ...})`) retain highest precedence.
- `[registry].fallback_on_empty = true` (boolean configuration key).
- `[registry].state_dir = ""` (overridden by non-empty stripped `PUBRUN_STATE_DIR` in `config.py::_resolve_layers`; empty string uses the `R-01` platform default). Expand `~` and `$VAR` on `[registry].state_dir` in `resolve_config()` and `resolve_config_with_provenance()` and record the expanded value in provenance (matching `_expand_output_dir` in `src/pubrun/config.py`).
- **Test-suite isolation:** Update `tests/conftest.py::_isolate_user_config` to isolate `XDG_STATE_HOME` and `LOCALAPPDATA` to a fresh session-scoped empty temporary directory (alongside existing `XDG_CONFIG_HOME` / `APPDATA` / `PUBRUN_*` isolation) so host user registries never contaminate `pytest` runs or break empty-directory `pubrun status` tests (such as `tests/test_status.py`).

### R-06: Security, privacy, and resilience
- **Safe reads:** Reading markers must ignore symlinks (`not entry.is_symlink()`), non-`.json` files, subdirectories, unreadable files, corrupt JSON, non-object JSON, unsupported non-integer `version`, and payloads whose `path` is missing, non-string, empty, or relative (`not os.path.isabs(path)`), without crashing.
- **Safe unlinks (`prune` and `remove`):** Before unlinking any marker file, both `pubrun roots prune` and `pubrun roots remove` must verify that the target path is a regular non-symlink `.json` file (`os.lstat` / `S_ISREG`) whose resolved parent directory equals the canonical `<roots_dir>`, and must never follow symlinks or touch user run directories.
- **Directory permissions and local privacy:** Create `<state_dir>` and `<roots_dir>` with best-effort `0o700` permissions on POSIX so registered project paths and hostnames are not world-readable on shared cluster filesystems. Registry markers are strictly local user state; they must never be transmitted over the network or embedded into `manifest.json` or shared benchmark bundles.

## Compatibility and migration

- **Existing run directories:** Upgrading `pubrun` does not scan the filesystem retroactively for pre-existing run directories. Existing run roots appear in the registry once a new run starts in them or the user registers them with `pubrun roots add <PATH>`.
- **Existing CLI workflows:** Single-root `pubrun status` in a directory with existing `./runs`, with `--dir`, or with `PUBRUN_OUTPUT_DIR` behaves identically to prior releases.
- **Existing test suites:** Isolating `XDG_STATE_HOME` and `LOCALAPPDATA` in `tests/conftest.py::_isolate_user_config` preserves deterministic empty-state test behavior on developer workstations with populated registries.

## Honest limits

- **Cold-start simultaneous burst:** Zero-write steady state (1 `stat()` per task) holds once a root's marker exists. If 500 Slurm array tasks start simultaneously into a brand-new unregistered directory, every task that checks `exists()` before the first `os.replace()` completes will perform an idempotent atomic write; updates never corrupt or lose the entry, and subsequent runs do zero writes.
- **No crash-durability `fsync` on markers:** Markers use atomic `os.replace()` without `fsync` to avoid network-filesystem latency. After a sudden power loss or kernel panic, a newly created marker may be lost and will be recreated on the next run; actual run data is unaffected.
- **Unmounted network filesystems:** If an NFS or Lustre mount is temporarily unmounted and reports `ENOENT`, `pubrun roots` cannot distinguish it from a deleted directory and reports it as `missing`. Requiring interactive confirmation or `--yes` on `pubrun roots prune`, and never deleting run directories, mitigates accidental marker removal.
- **No cross-home synchronization:** Systems that do not share `$HOME` or `$XDG_STATE_HOME` across hosts maintain separate registries.
- **64-bit hash prefix:** `<sha256[:16]>.json` uses 64 bits of SHA-256 (birthday collision bound ~2^32 roots). Collisions are negligible at per-user root counts, and marker files still store the full canonical `"path"` field.
- **On-demand scan cost in `pubrun status --all-roots`:** Scanning scales linearly with the total number of runs across all existing registered roots because no per-run global index is maintained.

## Acceptance criteria

- **AC-01** (Covers `R-01`, `R-02`, `R-05`): Running two tracked scripts into two separate non-temp directories (with `PYTEST_CURRENT_TEST` unset) writes two distinct `<sha256[:16]>.json` markers directly inside `<PUBRUN_STATE_DIR>/roots`, each containing strict RFC 8259 JSON with `version == 1`, canonical `path`, finite float `registered_at_utc`, `source == "auto"`, and string `hostname`, with zero `.tmp` files left behind and zero locking. Evidence: automated pytest test inspecting `<PUBRUN_STATE_DIR>/roots` filenames, JSON content, and `0o700` POSIX permissions.
- **AC-02** (Covers `R-01`, `R-05`): When `PUBRUN_STATE_DIR` and `[registry].state_dir` are empty, default marker placement resolves to `$XDG_STATE_HOME/pubrun/roots` (or `~/.local/state/pubrun/roots` when `XDG_STATE_HOME` is unset or whitespace-only) on POSIX and `%LOCALAPPDATA%\pubrun\roots` on Windows; `[registry].state_dir` and `PUBRUN_STATE_DIR` expand `~` and `$VAR`, follow `PUBRUN_STATE_DIR > [registry].state_dir > default`, and appear accurately in `resolve_config_with_provenance()`. Evidence: automated unit tests across env/config layers.
- **AC-03** (Covers `R-02`): Running a second tracked script into an already-registered root does not rewrite the marker file or modify its `mtime_ns`. Evidence: automated test comparing `os.stat(marker).st_mtime_ns` before and after the second run.
- **AC-04** (Covers `R-02`, `R-05`): Auto-registration is skipped when (a) `PYTEST_CURRENT_TEST` is set, (b) `output_base_dir` is inside `tempfile.gettempdir()`, `TMPDIR`, `/tmp`, `/var/tmp`, or has a `pytest-*` path component (while NOT skipping sibling paths like `/tmp_project/runs`), (c) `[registry].enabled = false` (unless overridden by `PUBRUN_REGISTER_ROOT=1`), (d) `PUBRUN_REGISTER_ROOT=0`, or (e) the run enters Ghost Mode due to `run_dir` or startup-manifest write failure; an unwritable state directory logs at `DEBUG` only, never raises, and never triggers Ghost Mode. Evidence: automated unit and integration tests covering each condition.
- **AC-05** (Covers `R-02`): Calling `pubrun.start(output_dir=<new_non_temp_dir>)` on an active run triggers `Run._merge_and_migrate()` and registers `<new_non_temp_dir>` in `<roots_dir>` after migration succeeds. Evidence: automated integration test verifying marker creation for the migrated root.
- **AC-06** (Covers `R-03`): `pubrun roots add <dir>` registers even a temp directory with `source == "manual"` (idempotent on repeat, exit `0`) and rejects non-existent or non-directory paths with exit `1`; `pubrun roots remove <dir>` removes an existing or deleted registered root (exit `0`) and exits `1` for an unregistered path without touching run directories. Evidence: CLI subprocess/in-process tests asserting exit codes, stderr messages, and filesystem state.
- **AC-07** (Covers `R-03`): `pubrun roots` and `pubrun roots list --json` sort `ok` roots by latest activity descending before `empty`, `unreadable`, and `missing` roots, flag deleted directories as `missing` (and permission-denied directories as `unreadable`, not `missing`), handle an empty registry with exit `0`, and emit strict RFC 8259 JSON matching the `R-03` schema with zero non-JSON bytes on stdout. Evidence: CLI tests asserting text output, JSON parsing, and sorting.
- **AC-08** (Covers `R-03`): `pubrun roots prune --dry-run` prints `missing` markers and deletes nothing (exit `0`); `pubrun roots prune` without `--yes` refuses on non-TTY with exit `1` and deletes nothing; `pubrun roots prune --yes` removes only `missing` markers (preserving `ok`, `empty`, and `unreadable` markers and touching no user run directories). Evidence: CLI tests covering `--dry-run`, non-TTY refusal, interactive decline, and `--yes`.
- **AC-09** (Covers `R-04`): `pubrun status --all-roots` displays runs grouped by canonical root (deduplicated with local root, supporting `-v`/`--verbose`, `--utc`, and run filters), applies `-n N` globally across all roots combined (`matched_runs <= N`), prints a warning footer for `missing` roots and a `--dir <root> <id>` discovery tip, emits strict JSON under `--all-roots --json` with `total_runs`, `matched_runs`, `roots`, and per-run `root`, and exits `2` when `--all-roots` is combined with `--dir` or a positional `RUN` selector. Evidence: CLI tests verifying grouped text output, global `-n` capping across multiple roots, JSON validity, and exit-2 rejections.
- **AC-10** (Covers `R-04`): Running bare `pubrun status` in text mode in a directory with no local runs falls back to registered roots with an informational header when `[registry].fallback_on_empty = true`, and stays local/empty when `fallback_on_empty = false`, `--dir` is passed, non-empty `PUBRUN_OUTPUT_DIR` is set, or `--json` is passed without `--all-roots` (`{"total_runs": 0, "matched_runs": 0, "runs": []}`). Evidence: CLI tests covering each gate condition including `--json`.
- **AC-11** (Covers `R-06`): Symlink marker entries, non-`.json` files, corrupt JSON, and markers with relative or non-string `path` values are ignored safely without crashing `pubrun roots` or cross-root `pubrun status`; `pubrun roots prune` and `pubrun roots remove` refuse to unlink symlinks or targets outside `<roots_dir>`. Evidence: security-focused unit and CLI tests with symlinks, malformed files, and relative-path payloads.
- **AC-12** (Covers `R-05`): `tests/conftest.py::_isolate_user_config` isolates `XDG_STATE_HOME` and `LOCALAPPDATA`, and existing empty-directory `pubrun status` tests pass even when the developer's host `~/.local/state/pubrun/roots` contains registered roots. Evidence: pytest run of `tests/test_status.py` and `tests/test_cli.py` with a populated simulated host state directory.

## Decisions

- **Per-root marker files over a single `roots.json`:** Single-file JSON requires read-modify-write, which loses concurrent updates when two jobs in different directories register simultaneously on NFS/Lustre. Per-root marker files make steady-state checks (1 `stat()`) and concurrent registrations lock-free.
- **16-hex-character SHA-256 filenames over URL-encoded paths:** Keeps filenames short, filesystem-safe across POSIX and Windows path-length limits, and collision-free in practice while storing the full canonical path inside the JSON payload.
- **Global `-n` / `--limit` across all roots (`OQ-01`):** Because a user may have many registered roots, `-n N` caps results globally to the `N` most recent matching runs across all roots combined (`matched_runs <= N`), keeping output bounded and consistent with single-root `pubrun status -n N`.
- **Empty-local fallback gated on text mode and no explicit `--dir`/`PUBRUN_OUTPUT_DIR` (`OQ-02`):** Prevents surprising scripts or CI pipelines that intentionally target an empty directory or parse bare `pubrun status --json`.
- **Cross-root flag named `--all-roots` instead of `--all` (`OQ-03`):** Both existing `--all` flags in `pubrun` (`pubrun methods --all` and `pubrun show config --all`) mean "show every item instead of the default subset." Naming the cross-root flag `--all-roots` keeps `--all` reserved for a dedicated follow-up specification covering a configurable default display limit (such as `[display].default_limit = 100` lifted by `--all`) while keeping `oef89t` narrowly scoped to the run-root registry.
- **Reject `--all-roots` combined with a positional `RUN` selector (exit `2`):** Keeps cross-root scope focused on listing rather than introducing cross-root recency/ID ambiguity; relaxing this later is backward-compatible.
- **Separate `unreadable` from `missing` in `pubrun roots`:** Prevents `pubrun roots prune` from deleting markers for existing directories that return `PermissionError`.
- **Irreversible published commitments:** Once released, the marker path layout (`<state_dir>/roots/<sha256[:16]>.json`), marker JSON schema `"version": 1` fields (`version`, `path`, `registered_at_utc`, `source`, `hostname`), CLI commands and flags (`pubrun roots [list|add|remove|prune]`, `pubrun status --all-roots`), `--json` payload keys, and configuration/environment keys (`[registry].*`, `PUBRUN_STATE_DIR`, `PUBRUN_REGISTER_ROOT`) become user-facing contracts shared across `pubrun` versions and cannot be changed incompatibly without a schema version bump or deprecation cycle.

## Open questions

### OQ-01: Scope of `-n` / `--limit` in `pubrun status --all`
- Status: resolved
- Blocking: yes
- Owner: maintainer
- Finding: SR-001
- Question: When a user runs `pubrun status --all -n N` (or empty-local fallback with `-n N`), should `-n N` limit matching runs **per root** (up to `N` most recent matching runs from each root) or **globally** (at most `N` most recent matching runs across all roots combined)?
- Options: (1) Per-root limit (up to `N` runs per root so one busy root such as a Slurm array cannot hide other projects, at the cost of `matched_runs` exceeding `N`), or (2) Global limit (at most `N` runs total across all roots grouped under their root headers, matching single-root `matched_runs <= N` semantics at the cost of one busy root filling all `N` slots).
- Recommendation: Per-root limit for multi-project discoverability, or global limit for strict single-root flag parity (recommendation strength: `weak`; genuine product preference).
- Resolution or deferral rationale: Pending human decision on public CLI and `--json` contract before approval. RESOLVED 2026-11-28 by the user via /askme: Option 2 (global limit of N across all roots combined). User noted there could in theory be many roots so `-n` should cap globally across all roots unless otherwise specified, and asked to reconsider `--all` flag naming vs a configurable default display limit (~100) with override to all (tracked in `OQ-03`).

### OQ-02: Empty-local fallback behavior under `pubrun status --json`
- Status: resolved
- Blocking: yes
- Owner: maintainer
- Finding: SR-002
- Question: When a user or script runs bare `pubrun status --json` in a directory with no local runs (no `--dir`, no `PUBRUN_OUTPUT_DIR`, no `--all`) and `[registry].fallback_on_empty = true`, should `--json` stay strictly local (`{"total_runs": 0, "matched_runs": 0, "runs": []}`) or fall back to registered roots using the cross-root JSON schema?
- Options: (1) Disable empty-local fallback under `--json` so scripts only receive cross-root runs when they explicitly pass `--all --json` (preserves strict single-root JSON schema and avoids leaking unrelated projects' runs into automation), or (2) Enable empty-local fallback under `--json` with `"fallback": true`, `"roots"`, and per-run `"root"` fields (keeps text and JSON behavior symmetric, at the cost of returning runs from other directories to scripts that omit `--dir`).
- Recommendation: Option 1 (disable empty-local fallback under `--json` and require `--all --json` for cross-root machine output; recommendation strength: `strong`).
- Resolution or deferral rationale: Pending human decision on public machine-readable JSON contract before approval. RESOLVED 2026-11-28 by the user via /askme: Option 1 (keep `pubrun status --json` strictly local; require the cross-root flag with `--json` for cross-root output). No reason was given.

### OQ-03: Cross-root flag naming (`--all-roots` vs `--all`) and configurable default display limit (~100)
- Status: resolved
- Blocking: yes
- Owner: maintainer
- Finding: SR-011
- Question: Should `oef89t` rename its cross-root flag from `--all` to `--all-roots` so `--all` remains available for "show all runs without a default row limit" (matching `pubrun methods --all` and `pubrun show config --all`), and should a configurable default display limit (for example `[display].default_limit = 100`, lifted by `--all`) be added to `oef89t` or tracked as a separate follow-up spec?
- Options: (1) Rename cross-root flag to `--all-roots` in `oef89t` and track the configurable default display limit (`[display].default_limit = 100` + `--all` override) in a separate follow-up spec; (2) Rename cross-root flag to `--all-roots` AND add `[display].default_limit = 100` (with `--all` to lift the cap in text mode, while keeping `--json` uncapped unless `-n N` is given) directly in `oef89t`; (3) Keep `--all` meaning "all registered roots" in `oef89t` and use a different flag (such as `--no-limit`) if a default display cap is added later.
- Recommendation: Option 1 (rename to `--all-roots` in `oef89t` now to prevent an irreversible `--all` collision with `methods --all` / `show config --all`, and design the default 100-row cap + `--all` override in a dedicated follow-up spec so single-root `status`, existing tests, and `rnh8y4` array-grouping interactions are specified cleanly; recommendation strength: `medium`).
- Resolution or deferral rationale: Raised 2026-11-28 in response to the maintainer's request during `OQ-01` to reconsider `--all` semantics and a configurable default display cap (~100) for directories with > 2,000 runs. RESOLVED 2026-11-28 by the user via /askme: Option 1 (rename cross-root flag to `--all-roots` in `oef89t`, removing `--all` for roots, and track the configurable default display limit plus `--all` override in a separate follow-up specification). No reason was given.
