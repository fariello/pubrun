# Spec: User-Level Run-Root Registry and Cross-Root Discovery

- Id: oef89t
- Status: to-review
- Short-Description: Lock-free XDG state run-root registry with pubrun roots CLI and pubrun status --all cross-root listing
- Author: Antigravity

> Write and proofread this spec per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-28 to-review (aw specs): Authored complete review-ready spec
- 2026-11-28 created (aw specs): Lock-free XDG state run-root registry with pubrun roots CLI and pubrun status --all cross-root listing

## Scope

Define a user-level, Network File System (NFS)-safe registry of `pubrun` output directories (run roots), automatic registration during run startup, the `pubrun roots` Command-Line Interface (CLI) command family, and cross-root discovery in `pubrun status`.

## Problem

`pubrun status` inspects only one output directory (`--dir`, `PUBRUN_OUTPUT_DIR`, configured `[core].output_dir`, or `./runs`). Researchers working across multiple repositories, `/scratch`, and `/project` on High-Performance Computing (HPC) clusters lose track of where their runs live. A naive single-file registry (such as one shared `roots.json`) risks write contention and lost updates when 500 Slurm array tasks start simultaneously on NFS or Lustre.

## Goals

1. Maintain a user-level index of known run-root directories under the XDG Base Directory Specification (XDG) state directory with zero file locking and zero NFS contention during concurrent batch jobs.
2. Automatically register non-ephemeral run roots on first use while excluding temporary and `pytest` directories so test suites never pollute the user's registry.
3. Provide `pubrun roots` (`list`, `add`, `remove`, `prune`) to inspect, curate, and clean stale registry entries (never deleting actual run data).
4. Provide `pubrun status --all` (and configurable fallback when no local `./runs` exists) to view runs across all registered roots grouped by directory.

## Non-goals

- Deleting run directories on disk from `pubrun roots remove` or `pubrun roots prune` (those commands manage registry markers only; `pubrun clean` remains the sole run-deletion command).
- Maintaining a global database of individual runs (markers index root directories only; `pubrun status` scans run directories on demand).
- Syncing registries across distinct home directories or remote hosts without shared storage.

## Entities and registration flow

```mermaid
erDiagram
    STATE_DIR ||--o{ ROOT_MARKER : contains
    ROOT_MARKER ||--|| OUTPUT_DIR : references
    OUTPUT_DIR ||--o{ RUN_DIR : holds
```

```mermaid
flowchart TD
    START["Run.__init__() creates run_dir in output_base_dir"] --> GHOST{"Ghost Mode or registry disabled?"}
    GHOST -->|"Yes"| SKIP["Skip registration"]
    GHOST -->|"No"| CANON["Resolve canonical path = os.path.realpath(output_base_dir)"]
    CANON --> TEMP{"Temporary or pytest path?"}
    TEMP -->|"Yes"| SKIP
    TEMP -->|"No"| HASH["Compute marker path: state_dir/roots/<sha256(path)[:16]>.json"]
    HASH --> EXISTS{"marker_path.exists()? (single stat)"}
    EXISTS -->|"Yes"| DONE["Zero writes (no NFS contention)"]
    EXISTS -->|"No"| WRITE["Write unique temp file + os.replace(tmp, marker_path)"]
    WRITE --> DONE
```

## Functional requirements

### R-01: Lock-free per-root marker store
The registry must live in a new standard-library-only module `src/pubrun/roots.py`:
- Default state directory:
  - POSIX: `$XDG_STATE_HOME/pubrun/roots` if `XDG_STATE_HOME` is non-empty, else `~/.local/state/pubrun/roots`.
  - Windows: `%LOCALAPPDATA%\pubrun\roots` if `LOCALAPPDATA` is non-empty, else `~/.local/state/pubrun/roots`.
  - Overridden by `PUBRUN_STATE_DIR` (using `<PUBRUN_STATE_DIR>/roots`) or `[registry].state_dir` in configuration.
- One marker file per canonical root path: `<sha256(canonical_path_utf8)[:16]>.json`.
- Marker JSON payload (strict RFC 8259 JSON):
  ```json
  {
    "version": 1,
    "path": "/canonical/path/to/runs",
    "registered_at_utc": 1795842557.12,
    "source": "auto",
    "hostname": "node01"
  }
  ```
- Marker creation must write to a unique temporary file in the same directory and swap atomically with `os.replace()` (no `fsync` required). Two concurrent Slurm tasks targeting different roots write distinct filenames; two tasks targeting the same root perform an idempotent atomic replace of identical content.

### R-02: Zero-contention auto-registration on run startup
In `src/pubrun/tracker.py::Run.__init__`, after `self.run_dir` is created and confirmed not in Ghost Mode:
- Skip registration if `[registry].enabled` is `false` or `PUBRUN_REGISTER_ROOT` is set to a falsy value (`0`, `false`, `no`, `off`, case-insensitive).
- Canonicalize `self.output_base_dir` via `os.path.realpath`.
- Auto-skip ephemeral and test directories when `source == "auto"`:
  - `PYTEST_CURRENT_TEST` is set in `os.environ`, OR
  - the canonical path is inside `os.path.realpath(tempfile.gettempdir())`, `$TMPDIR`, `/tmp`, `/var/tmp`, or has a path component starting with `pytest-` or `tmp` followed by test temp patterns (`pytest-of-*`).
- Check `marker_path.exists()` before creating directories or writing; if the marker already exists, perform zero writes (1 `stat()` call total per task, so 500 Slurm array tasks targeting the same directory do 1 write total).
- Registration must be strictly best-effort: catch all `OSError` and `Exception`, log at `DEBUG` level only, never raise into the host script, and never trigger Ghost Mode.
- Must import only standard library modules (`hashlib`, `json`, `os`, `pathlib`, `tempfile`) so cold-start import latency stays minimal.

### R-03: `pubrun roots` CLI subcommand
Register a new `roots` subcommand in `src/pubrun/__main__.py`:
- `pubrun roots` / `pubrun roots list [--json]`:
  - Lists all valid markers in the registry directory.
  - For each root, reports canonical path, state (`ok`, `empty`, or `missing` when the directory no longer exists on disk, flagging expired scratch workspaces with a warning badge), run directory count (`pubrun-*` subdirectories), latest run timestamp (if available), and registration source (`auto`/`manual`).
  - Sorts existing roots by latest activity (most recent first), followed by `empty` and `missing` roots.
  - `--json` emits strict RFC 8259 JSON: `{"state_dir": "...", "roots": [...]}`.
- `pubrun roots add <PATH>`:
  - Requires `<PATH>` to exist and be a directory (exits `1` with an error otherwise).
  - Canonicalizes `<PATH>` and writes a `source: "manual"` marker (bypasses temp-path auto-skip so users can explicitly register any directory they choose).
- `pubrun roots remove <PATH>`:
  - Canonicalizes `<PATH>` (falling back to `os.path.abspath` if the directory was already deleted) and removes its marker file if present; exits `1` if not registered.
- `pubrun roots prune [--dry-run] [--yes]`:
  - Identifies all markers whose target directory does not exist (`missing`).
  - Under `--dry-run`, prints which markers would be removed and changes nothing.
  - Without `--yes`, prompts for confirmation on an interactive TTY (and refuses on non-TTY unless `--yes` is given).
  - Deletes ONLY `.json` marker files directly inside the registry directory (never follows symlinks, never touches user run directories).

### R-04: Cross-root discovery in `pubrun status`
Extend `src/pubrun/status.py` and `src/pubrun/__main__.py::_run_status`:
- Add `--all` (`--all-roots` alias optional) to `pubrun status`:
  - Reject `--all` combined with `--dir` (exit `2` with a clear error message).
  - Collect all existing registered roots (plus the resolved local output dir if it exists and is not already in the set).
  - Scan each root with `scan_runs(str(root), keep_manifest=False)` and apply standard run filters (`-f`, `-F`, `-s`, `-S`, `--older-than`, `--exit-code`, `-n`).
  - Render runs grouped under a styled header per root (`Root: <path> (<N> runs)`) with a combined summary footer across all scanned roots, plus a warning footer noting any `missing` roots (suggesting `pubrun roots prune`).
  - Under `--json`, emit strict JSON with `total_runs`, `matched_runs`, `roots` (per-root metadata), and `runs` (each run object including `"root": "<canonical-path>"`).
- Empty-local fallback:
  - When `pubrun status` is invoked with NO `RUN` selector, NO `--dir`, NO `PUBRUN_OUTPUT_DIR`, NO `--all`, `[registry].fallback_on_empty` is `true` (default), the resolved local output dir does not exist (or has zero runs), and at least one existing registered root has runs:
    - Automatically display the cross-root grouped listing with an informational header noting that no local runs were found and registered roots are shown instead.
    - When `--dir` or `PUBRUN_OUTPUT_DIR` is explicitly supplied, never fall back to other roots.

### R-05: Configuration and environment surface
Add `[registry]` to `src/pubrun/resources/default.toml` and wire env vars in `src/pubrun/config.py`:
- `[registry].enabled = true` (overridden by `PUBRUN_REGISTER_ROOT`)
- `[registry].fallback_on_empty = true`
- `[registry].state_dir = ""` (overridden by `PUBRUN_STATE_DIR`; empty uses XDG/LocalAppData default)

### R-06: Security and resilience
- Reading markers must ignore symlinks, non-`.json` files, unreadable files, corrupt JSON, and payloads with non-string or relative `path` values without crashing.
- `pubrun roots prune` must verify each target path is a regular non-symlink file directly inside `state_dir` before unlinking.

## Acceptance criteria

1. Running two tracked scripts into two separate directories registers two distinct `<sha256[:16]>.json` markers under the configured `PUBRUN_STATE_DIR` with zero locking and zero errors.
2. Running a second script into an already-registered directory does not rewrite or modify the marker file's `mtime` (verified by test).
3. Running under `PYTEST_CURRENT_TEST` or into `/tmp/...` creates zero registry markers under auto-registration, whereas `pubrun roots add <dir>` registers it explicitly with `source = "manual"`.
4. Deleting a registered directory causes `pubrun roots` to flag it as `missing`, and `pubrun roots prune --yes` removes the stale marker without touching any other files.
5. `pubrun status --all` displays runs grouped by root and emits valid JSON under `--all --json`.
6. Running bare `pubrun status` in a directory with no `./runs` falls back to registered roots when `[registry].fallback_on_empty = true` and stays empty when `fallback_on_empty = false` or `--dir` is explicitly given.

## Decisions

- **Per-root marker files over a single `roots.json`:** Single-file JSON requires read-modify-write, which loses concurrent updates when two jobs in different directories register simultaneously on NFS/Lustre. Per-root marker files make both steady-state checks (1 `stat()`) and concurrent first-time registrations completely lock-free.
- **Empty-local fallback gated on no explicit `--dir`/`PUBRUN_OUTPUT_DIR`:** Prevents surprising scripts or CI pipelines that intentionally target an explicit empty directory.

## Open questions

None. All storage layout, concurrency, CLI flags, and safety constraints are resolved above.
