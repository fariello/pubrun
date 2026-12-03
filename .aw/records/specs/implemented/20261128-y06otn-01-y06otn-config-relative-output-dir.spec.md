# Spec: Config-Relative Output Directory and Upward Project Config Discovery

- Id: y06otn
- Status: implemented
- Graduated-To: hpc-scale
- Short-Description: Resolve relative [core].output_dir against its defining config directory and discover nearest ancestor .pubrun.toml
- Author: Antigravity

> Write and proofread this spec per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-12-03 implemented (aw specs): Implemented by kr060l (commit aedf3e90, finalized 44d2a4b9); verified tests/test_config.py, tests/test_config_boot.py, and tests/test_show_config.py on HEAD.
- 2026-12-03 implementing (aw specs): Executed via IPD kr060l (Set hpc-scale, commit aedf3e90)
- 2026-11-28 approved (aw set, --by-human): Human approved specs in chat ('3. Review, approve, exec')
- 2026-11-28 note (aw specs): /spec-review (Antigravity): APPROVE WITH REVISIONS APPLIED; SR-001..SR-007
- 2026-11-28 reviewed (aw set): APPROVE WITH REVISIONS APPLIED; SR-001..SR-007
- 2026-11-28 to-review (aw specs): Authored complete review-ready spec
- 2026-11-28 created (aw specs): Resolve relative [core].output_dir against its defining config directory and discover nearest ancestor .pubrun.toml

## Scope

Define upward project-configuration discovery and config-relative `[core].output_dir` path resolution across `src/pubrun/config.py`, `src/pubrun/_config_boot.py`, `src/pubrun/tracker.py`, and the local-config consumers in `src/pubrun/core.py`, `src/pubrun/report/checks.py`, and `src/pubrun/tui/widgets/config.py`.

### Neighbouring specifications and dependencies

- **Independent of sibling spec `oef89t`** (user-level run-root registry and `pubrun status --all`): `y06otn` does not depend on `oef89t` and can ship in either order. When `oef89t` is also implemented, `Run.__init__` and `pubrun status` receive the anchored `[core].output_dir` produced by `y06otn`, which `oef89t` then canonicalizes and registers (or inspects for empty-local fallback).
- **Independent of sibling spec `rnh8y4`** (Slurm array metadata capture and rollup grouping in `pubrun status`): `y06otn` does not depend on `rnh8y4` and can ship in either order. `pubrun status` reads `[display].group_arrays` from `resolve_config()` using whichever local project config `y06otn` discovers.

## Problem

On High-Performance Computing (HPC) clusters and in multi-stage repositories, batch scripts often change the Current Working Directory (CWD) before invoking Python (for example `cd Step-00B-Chunked/logs && python ../train.py`). Two defects occur today:

1. `src/pubrun/config.py::load_local_config` and `src/pubrun/_config_boot.py::_boot_config_paths` check only `Path.cwd() / ".pubrun.toml"` and `Path.cwd() / ".config/pubrun/config.toml"` (Tom's Obvious, Minimal Language, TOML). They miss a project `.pubrun.toml` placed at the repository or project root.
2. `src/pubrun/config.py::_expand_output_dir` expands environment variables (`$VAR`, `${VAR}`) and home (`~`), but leaves relative paths (such as `output_dir = "logs/pubrun"`) unanchored. When `src/pubrun/tracker.py::Run.__init__` joins a relative path against `Path.cwd()`, runs scatter across subdirectories or nest accidentally (for example `Step-00B-Chunked/logs/logs/pubrun`).

## Goals

1. Discover the nearest ancestor project configuration directory when Python runs from a subdirectory inside a project.
2. Keep boot-time import-mode and import-conflict resolution (`src/pubrun/_config_boot.py`) and full configuration resolution (`src/pubrun/config.py`) strictly aligned on which project config file wins.
3. Anchor a relative `[core].output_dir` declared in a project config file to that project config's root directory rather than `Path.cwd()`.
4. Preserve existing CWD-relative behavior for the built-in empty default (`""` -> `./runs`), user-home config (`~/.config/pubrun/config.toml`), `PUBRUN_OUTPUT_DIR`, and explicit Application Programming Interface (API) `pubrun.start(output_dir=...)`.

## Non-goals

- Merging multiple `.pubrun.toml` files across different directory depths (only the nearest matching project directory is loaded).
- Discovering project configs across filesystem mount boundaries, above the user's home directory, or inside world-writable ancestor directories (such as `/tmp` or `/var/tmp`).
- Changing path resolution for `[core].meta_ref` (which remains relative to each child run directory per `docs/hpc.md`), `[report].meta_ref_allowed_dirs` (absolute allowlist), or `[registry].state_dir` (user-level state directory owned by spec `oef89t`).
- Changing how `pubrun init` or `pubrun --create-config` chooses where to write a new config file.

## Architecture and resolution flow

```mermaid
flowchart TD
    START["Start at resolved start_dir (default Path.cwd())"] --> CHECK_OPT{"PUBRUN_NO_CONFIG_WALK truthy?"}
    CHECK_OPT -->|"Yes"| CWD_ONLY["Check only start_dir for .config/pubrun/config.toml and .pubrun.toml"]
    CHECK_OPT -->|"No"| WALK["Inspect current directory D (step 0..64)"]
    WALK --> WW_CHECK{"D != start_dir and D is world-writable (POSIX S_IWOTH)?"}
    WW_CHECK -->|"Yes"| NONE["No local project config found"]
    WW_CHECK -->|"No"| HOME_CHECK{"D matches user home directory?"}
    HOME_CHECK -->|"Yes"| HOME_ROOT["Check only D/.pubrun.toml (skip ~/.config/pubrun/config.toml)"]
    HOME_CHECK -->|"No"| LOCAL_CHECK["Check D/.config/pubrun/config.toml and D/.pubrun.toml (.is_file())"]
    HOME_ROOT --> HOME_FOUND{"D/.pubrun.toml found?"}
    HOME_FOUND -->|"Yes"| ANCHOR["Load project layer with anchor_dir = D"]
    HOME_FOUND -->|"No"| NONE
    LOCAL_CHECK --> FOUND{"Any project config file found in D?"}
    FOUND -->|"Yes"| ANCHOR
    FOUND -->|"No"| GIT_CHECK{"D contains .git, reaches root, crosses st_dev, or reaches step 64?"}
    GIT_CHECK -->|"Yes"| NONE
    GIT_CHECK -->|"No"| PARENT["Move to D.parent"]
    PARENT --> WALK
    CWD_ONLY --> REL_CHECK
    ANCHOR --> REL_CHECK{"Winning core.output_dir from local layer and non-empty relative after env/~ expansion?"}
    NONE --> REL_CHECK
    REL_CHECK -->|"Yes"| RESOLVE_D["Resolve path relative to anchor_dir D"]
    REL_CHECK -->|"No"| KEEP_CWD["Keep expanded path (relative paths resolve against CWD)"]
```

## Functional requirements

### R-01: Upward project config discovery
`src/pubrun/config.py` must provide a public helper `find_local_config_dir(start_dir: Optional[Path] = None) -> Optional[Path]` that walks upward from `start_dir` (defaulting to `Path.cwd()`, preserving test monkeypatches of `Path.cwd`) to locate the nearest directory `D` containing a regular file (`.is_file()`, never a directory) at `D / ".pubrun.toml"` or `D / ".config" / "pubrun" / "config.toml"`:
- Normalize `start_dir` cleanly (resolving symlinks when readable, falling back to `os.path.abspath` on error) and compare against the user's home directory using resolved paths or `os.path.samefile` (tolerating `RuntimeError` or `OSError` when `HOME` is unset in minimal containers).
- Stop immediately at the first directory `D` where either file exists as a file (never merge configs from two different ancestor depths). If a matched file in `D` is malformed TOML, `_safe_load_toml()` logs a warning and skips that file while still stopping at `D` (never climbing into an unrelated ancestor).
- **Home-directory boundary:** When `D` matches the user's home directory (`Path.home()`), check only `D / ".pubrun.toml"` (do not treat `~/.config/pubrun/config.toml` as a local project config because it belongs to the user-home layer), and **stop walking after inspecting `Path.home()`** (never climb above the user's home directory, matching `## Non-goals`).
- **World-writable ancestor security guard:** On Portable Operating System Interface (POSIX) systems, when walking above `start_dir` (`D != start_dir`), stop before inspecting any world-writable directory (`bool(st.st_mode & stat.S_IWOTH)`, such as `/tmp` or `/var/tmp`) so another local user on a shared HPC node cannot plant `/tmp/.pubrun.toml` to hijack configuration, while preserving group-writable shared lab directories (such as `0775` or `2775`).
- **Repository, mount, and depth boundaries:** Stop after inspecting a directory that contains a `.git` entry (file or directory, supporting both standard repositories and Git worktrees/submodules) so project discovery never leaks outside a repository root. Stop if `D.parent == D` (filesystem root), if stepping to `D.parent` crosses a different filesystem device (`st_dev` change, best-effort), or after 64 parent steps.
- **Fail-open error handling:** Any `OSError` or `PermissionError` while inspecting or stat'ing a directory must stop walking cleanly and return `None` without raising into host code.
- **Opt-out environment variable:** When `PUBRUN_NO_CONFIG_WALK` is set to a truthy value (`1`, `true`, `yes`, `on`, case-insensitive after stripping whitespace), inspect only `start_dir` and do not walk parents (other values or unset keep walking enabled). Document `PUBRUN_NO_CONFIG_WALK` in the top-of-file environment-variable comment of `src/pubrun/resources/default.toml`.

### R-02: Boot-time discovery parity
`src/pubrun/_config_boot.py::_boot_config_paths` (which feeds both `resolve_import_mode()` and `_read_boot_toml_key()` for `[imports].on_conflict`) must apply the exact same upward-walk rules and boundary guards as `R-01` (first matching ancestor `.is_file()`, `.git` boundary, `Path.home()` stop and `~/.config` guard, POSIX world-writable ancestor stop, `st_dev` mount boundary, 64-step limit, `PUBRUN_NO_CONFIG_WALK`, and fail-open `OSError` handling), while remaining free of `pubrun.config` imports on the cold-start path.

### R-03: Within-directory precedence and `load_local_config` compatibility
- Within the matched project directory `D`, `D / ".config" / "pubrun" / "config.toml"` must load before `D / ".pubrun.toml"`, so `.pubrun.toml` wins when both files exist in `D`.
- `src/pubrun/config.py::load_local_config(start_dir: Optional[Path] = None) -> Optional[Dict[str, Any]]` must preserve its exact signature and return type (`Optional[Dict[str, Any]]`), delegating directory discovery to `find_local_config_dir(start_dir)`.
- `resolve_config()` and `resolve_config_with_provenance()` must continue to respect test monkeypatches of `pubrun.config.load_local_config` (when `load_local_config` is monkeypatched and returns a dict without a real filesystem anchor `D`, fall back to `Path.cwd()` as the anchor).

### R-04: Config-relative `[core].output_dir` anchoring and `${VAR:-default}` expansion
When resolving `[core].output_dir` in `src/pubrun/config.py::resolve_config` and `resolve_config_with_provenance`:
- First expand shell-style `${VAR:-default}` fallback expressions (using `os.environ[VAR]` when set and non-empty, else `default`), then expand standard environment variables (`$VAR`, `${VAR}`) and home (`~`) via `os.path.expanduser(os.path.expandvars(...))`.
- If an unexpanded `$VAR` or `${VAR}` token remains after expansion (for example `$RDL_SCRATCH` is unset without a `:-default`), log a clear warning on the `pubrun` logger (never raising into host code).
- If the winning layer for `core.output_dir` is `"local"` and the expanded string is non-empty (after stripping whitespace; an empty `""` stays `""` so default `./runs` CWD behavior applies) and relative (`not Path(expanded).is_absolute()` and not `os.path.isabs(expanded)`), resolve it against the matched project directory `D` (`os.path.normpath(os.path.join(str(D), expanded))`). When the key came from `D / ".config" / "pubrun" / "config.toml"`, the anchor is the project root `D`, not `D / ".config" / "pubrun"`.
- If the winning layer for `core.output_dir` is `"user"`, `"env"` (`PUBRUN_OUTPUT_DIR`), `"api"` (`pubrun.start(output_dir=...)`), or `"built-in"` (`""`), a relative path must remain relative to `Path.cwd()` (preserving user-global `output_dir = "./runs"` semantics).

### R-05: Provenance reporting
`src/pubrun/config.py::resolve_config_with_provenance` must return the exact same final `core.output_dir` value as `resolve_config`, and its provenance entry for `core.output_dir` must report the expanded, anchored value while keeping `layer = "local"` (and preserving shadowed lower-layer history in `overrides`).

### R-06: CLI, runtime cache, self-check, and TUI consistency
- **CLI commands:** Commands that resolve the default output directory through `resolve_config()` (`pubrun status`, `pubrun show`/`report`, `pubrun show config`, `pubrun diff`, `pubrun clean`, `pubrun inspect`, `pubrun methods`, `pubrun res`/`resources`/`cpu`/`mem`, `pubrun rerun`, `pubrun combined`, `pubrun ui`/`tui`/`gui`, and bare `pubrun`) must automatically discover runs in the anchored project `output_dir` when invoked from any subdirectory under `D`.
- **Inactive-policy cache invalidation (`src/pubrun/core.py::_inactive_policy`):** Update `_inactive_policy()` and `_LOCAL_CONFIG_PATHS_MEMO` to stat the config files inside `find_local_config_dir(cwd)` (rather than only `cwd`) and include `PUBRUN_NO_CONFIG_WALK` and `find_local_config_dir` in the cache signature so editing an ancestor `project/.pubrun.toml` or toggling `PUBRUN_NO_CONFIG_WALK` invalidates the cache immediately.
- **Self-check validation (`src/pubrun/report/checks.py::_config_file_findings`):** Inspect `D / ".config" / "pubrun" / "config.toml"` and `D / ".pubrun.toml"` for `D = find_local_config_dir()` (instead of only `Path.cwd()`) so `pubrun self-check` warns about malformed ancestor project config files that `resolve_config()` would load.
- **TUI project config editor (`src/pubrun/tui/widgets/config.py::ConfigPanel`):** Resolve `_target_path()` to `(find_local_config_dir() or Path.cwd()) / ".pubrun.toml"` so opening `pubrun ui` from a subdirectory edits the discovered project `.pubrun.toml` rather than writing a duplicate shadow `.pubrun.toml` into the subdirectory.

### R-07: Backward compatibility
- When `.pubrun.toml` is in `Path.cwd()` and sets `output_dir = "custom_runs"`, resolving against `D = Path.cwd()` produces `<cwd>/custom_runs`, which points to the same directory as before.
- Existing environment-variable expansion (`$VAR`, `${VAR}`, `~`) and explicit `--dir` / `PUBRUN_OUTPUT_DIR` / `pubrun.start(output_dir=...)` precedence must remain unchanged.

## Honest limits

- **Non-Git directories outside `$HOME`:** In a non-Git directory outside `$HOME` (for example `/project/team/a/b`), the walk stops at the nearest `.pubrun.toml`, mount boundary (`st_dev`), world-writable directory, 64-parent limit, or filesystem root. Users who want strict CWD-only discovery in deeply nested non-Git trees can set `PUBRUN_NO_CONFIG_WALK=1`.
- **Virtual/network filesystems and `st_dev`:** Mount-boundary detection relies on `os.stat().st_dev`; on filesystems or platforms where bind mounts or synthetic mounts share a device ID, the `.git`, `Path.home()`, world-writable, and 64-step limits remain the active stops.
- **Symlinked working directories:** Because POSIX `Path.cwd()` returns the physical path, upward discovery walks physical parent directories rather than logical `$PWD` symlink names.
- **Mid-process `os.chdir()`:** `resolve_config()` evaluates from `Path.cwd()` at the moment it is called (at `Run.__init__` or `pubrun.start()`), not retroactively if user code changes directory later.
- **Nested test `--basetemp`:** Running `pytest --basetemp=./.tmp` inside a repository containing `.pubrun.toml` without `PUBRUN_NO_CONFIG_WALK=1` allows upward discovery from `.tmp` up to the repository's `.git` root; default `pytest` `tmp_path` under `/tmp` is protected by the world-writable `/tmp` ancestor guard.

## Acceptance criteria

- **AC-01** (Covers `R-01`, `R-04`): Running a tracked script from `project/sub/deep/` with `project/.pubrun.toml` setting `[core].output_dir = "pubrun_out"` writes the run into `project/pubrun_out/pubrun-...` rather than `project/sub/deep/pubrun_out/pubrun-...`, and an empty `output_dir = ""` in `project/.pubrun.toml` remains CWD-relative (`./runs`). Evidence: automated integration test asserting `run.run_dir.parent == project / "pubrun_out"`.
- **AC-02** (Covers `R-01`, `R-03`, `R-04`): When `project/.config/pubrun/config.toml` sets `[core].output_dir = "runs_from_dotconfig"`, invoking from `project/sub/` anchors the output directory to `project/runs_from_dotconfig` (not `project/.config/pubrun/runs_from_dotconfig`), and if `project/.pubrun.toml` also exists, `.pubrun.toml` overrides `.config/pubrun/config.toml` within `project/`. Evidence: automated unit tests in `tests/test_config.py`.
- **AC-03** (Covers `R-02`): Running `import pubrun` from `project/sub/deep/` with `project/.pubrun.toml` setting `[imports].mode = "noauto"` (or `[imports].on_conflict = "error"`) respects both settings at boot time without importing `pubrun.config` or `pubrun.core`. Evidence: fresh-interpreter subprocess test inspecting `sys.modules` and selected mode/conflict policy.
- **AC-04** (Covers `R-01`, `R-02`): A `.pubrun.toml` located above a repository's `.git` entry (tested for both `.git` directory and `.git` worktree/submodule file), above `Path.home()`, across a mocked `st_dev` mount boundary, or inside a POSIX world-writable ancestor directory (`0o1777` / `0o777`) is ignored; when `start_dir == Path.home()`, `~/.config/pubrun/config.toml` is not treated as local while `~/.pubrun.toml` is. Evidence: automated unit tests for `find_local_config_dir` and `_boot_config_paths`.
- **AC-05** (Covers `R-01`, `R-03`): A directory entry named `.pubrun.toml` (not a file) is ignored; a malformed `.pubrun.toml` in `project/sub/` logs a warning and stops the walk at `project/sub/` without climbing into `project/.pubrun.toml`; an `OSError`/`PermissionError` during walking returns `None` cleanly without raising. Evidence: automated negative-path unit tests.
- **AC-06** (Covers `R-04`, `R-07`): A relative `output_dir = "./my_runs"` set in `~/.config/pubrun/config.toml`, `PUBRUN_OUTPUT_DIR`, or `pubrun.start(output_dir="./my_runs")` resolves against `Path.cwd()`, not `~/.config/pubrun/` or an ancestor project root; `PUBRUN_NO_CONFIG_WALK=1` restricts both `find_local_config_dir()` and `_boot_config_paths()` to `start_dir` only. Evidence: automated unit tests across all config layers.
- **AC-07** (Covers `R-03`, `R-05`): `resolve_config_with_provenance()` returns the exact anchored `core.output_dir` matching `resolve_config()` with `layer == "local"`, and existing monkeypatches of `pubrun.config.load_local_config` continue to pass unchanged. Evidence: automated unit tests plus existing `tests/test_config.py` and `tests/test_profile_deprecation.py`.
- **AC-08** (Covers `R-06`): Running `pubrun status` and `pubrun show config` from `project/sub/deep/` without `--dir` discovers runs in `project/pubrun_out/`; `pubrun self-check` warns on a malformed `project/.pubrun.toml` from `project/sub/deep/`; `pubrun.core._inactive_policy()` invalidates its cache when `project/.pubrun.toml` changes or `PUBRUN_NO_CONFIG_WALK` toggles; and `ConfigPanel._target_path()` targets `project/.pubrun.toml`. Evidence: automated CLI, core-cache, self-check, and TUI widget unit tests.

## Decisions

- **Stop at `.git` root (file or directory):** Stopping after inspecting the repository root prevents a `.pubrun.toml` in a user's workspace parent (for example `~/projects/.pubrun.toml`) from silently overriding an independent repository or worktree inside it.
- **Stop at `Path.home()` and before POSIX world-writable ancestors (`S_IWOTH`):** Prevents climbing into `/home/`, `/tmp/`, or `/var/tmp/` on shared multi-user HPC clusters where another user could plant a malicious `.pubrun.toml`, while keeping shared group-writable lab directories (`0775`/`2775`) working.
- **Anchor `.config/pubrun/config.toml` to project root `D`:** Users treat `.config/pubrun/config.toml` as an alternative location for project config, so `output_dir = "./runs"` inside it means `<project>/runs`, not `<project>/.config/pubrun/runs`.
- **Keep user-home relative `output_dir` CWD-relative:** Users who set `output_dir = "./runs"` in `~/.config/pubrun/config.toml` expect per-project `./runs`, never `~/.config/pubrun/runs`.
- **Preserve `load_local_config()` return type and monkeypatch seam:** Keeps external callers, TUI widgets, and existing test monkeypatches backward-compatible.
- **Irreversible published commitments:** Once released, `PUBRUN_NO_CONFIG_WALK`, the public `pubrun.config.find_local_config_dir` helper signature, and config-relative anchoring of `[core].output_dir` in project `.pubrun.toml` files become user-facing configuration contracts relied upon by HPC batch scripts and cannot be reverted incompatibly without breaking existing subdirectory workflows.

## Open questions

None. All boundaries, precedence rules, security guards, caller alignments, and backward-compatibility constraints are resolved above.
