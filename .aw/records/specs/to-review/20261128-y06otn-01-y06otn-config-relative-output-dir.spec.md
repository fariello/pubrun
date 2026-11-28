# Spec: Config-Relative Output Directory and Upward Project Config Discovery

- Id: y06otn
- Status: to-review
- Short-Description: Resolve relative [core].output_dir against its defining config directory and discover nearest ancestor .pubrun.toml
- Author: Antigravity

> Write and proofread this spec per the technical writing standard, `.aw/system/workflows/technical-writing/technical-writing.md` (`.agents/workflows/technical-writing/technical-writing.md` in a legacy-layout install), including requirement 12 (diagrams).

## Workflow history
- 2026-11-28 to-review (aw specs): Authored complete review-ready spec
- 2026-11-28 created (aw specs): Resolve relative [core].output_dir against its defining config directory and discover nearest ancestor .pubrun.toml

## Scope

Define upward project-configuration discovery and config-relative `[core].output_dir` path resolution across `src/pubrun/config.py`, `src/pubrun/_config_boot.py`, and `src/pubrun/tracker.py`.

## Problem

On High-Performance Computing (HPC) clusters and in multi-stage repositories, batch scripts often change the Current Working Directory (CWD) before invoking Python (for example `cd Step-00B-Chunked/logs && python ../train.py`). Two defects occur today:

1. `src/pubrun/config.py::load_local_config` and `src/pubrun/_config_boot.py::_boot_config_paths` check only `Path.cwd() / ".pubrun.toml"` and `Path.cwd() / ".config/pubrun/config.toml"`. They miss a project `.pubrun.toml` placed at the repository or project root.
2. `src/pubrun/config.py::_expand_output_dir` expands environment variables (`$VAR`, `${VAR}`) and home (`~`), but leaves relative paths (such as `output_dir = "logs/pubrun"`) unanchored. When `Run.__init__` joins a relative path against `Path.cwd()`, runs scatter across subdirectories or nest accidentally (for example `Step-00B-Chunked/logs/logs/pubrun`).

## Goals

1. Discover the nearest ancestor project configuration directory when Python runs from a subdirectory inside a project.
2. Keep boot-time import-mode resolution (`src/pubrun/_config_boot.py`) and full configuration resolution (`src/pubrun/config.py`) strictly aligned on which project config file wins.
3. Anchor a relative `[core].output_dir` declared in a project config file to that project config's root directory rather than `Path.cwd()`.
4. Preserve existing CWD-relative behavior for the built-in empty default (`""` -> `./runs`), user-home config (`~/.config/pubrun/config.toml`), `PUBRUN_OUTPUT_DIR`, and explicit API `pubrun.start(output_dir=...)`.

## Non-goals

- Merging multiple `.pubrun.toml` files across different directory depths (only the nearest matching project directory is loaded).
- Discovering project configs across filesystem mount boundaries or above the user's home directory.
- Changing how `pubrun init` or `pubrun --create-config` chooses where to write a new config file.

## Architecture and resolution flow

```mermaid
flowchart TD
    START["Start at start_dir (default Path.cwd())"] --> CHECK_OPT{"PUBRUN_NO_CONFIG_WALK truthy?"}
    CHECK_OPT -->|"Yes"| CWD_ONLY["Check only start_dir for .config/pubrun/config.toml and .pubrun.toml"]
    CHECK_OPT -->|"No"| WALK["Inspect current directory D (max depth 64)"]
    WALK --> HOME_CHECK{"D equals user home directory?"}
    HOME_CHECK -->|"Yes"| HOME_ROOT["Check only D/.pubrun.toml (do not treat ~/.config/pubrun/config.toml as local)"]
    HOME_CHECK -->|"No"| LOCAL_CHECK["Check D/.config/pubrun/config.toml and D/.pubrun.toml"]
    HOME_ROOT --> FOUND{"Any project config found in D?"}
    LOCAL_CHECK --> FOUND
    FOUND -->|"Yes"| ANCHOR["Load project layer with anchor_dir = D"]
    FOUND -->|"No"| GIT_CHECK{"D contains .git or reaches mount/root boundary?"}
    GIT_CHECK -->|"Yes"| NONE["No local project config found"]
    GIT_CHECK -->|"No"| PARENT["Move to D.parent"]
    PARENT --> WALK
    CWD_ONLY --> REL_CHECK
    ANCHOR --> REL_CHECK{"Winning core.output_dir from local layer and relative after env/~ expansion?"}
    NONE --> REL_CHECK
    REL_CHECK -->|"Yes"| RESOLVE_D["Resolve path relative to anchor_dir D"]
    REL_CHECK -->|"No"| KEEP_CWD["Keep expanded path (relative paths resolve against CWD)"]
```

## Functional requirements

### R-01: Upward project config discovery
`src/pubrun/config.py` must provide a helper (`find_local_config_dir(start_dir: Optional[Path] = None) -> Optional[Path]`) that walks upward from `start_dir` (default `Path.cwd()`) to locate the nearest directory `D` containing `.pubrun.toml` or `.config/pubrun/config.toml`:
- The walk must stop immediately at the first directory `D` where either file exists (never merge configs from two different ancestor depths).
- When `D` equals the user's home directory (`Path.home()`), the walk must check only `D / ".pubrun.toml"` and must not treat `~/.config/pubrun/config.toml` as a local project config (it belongs to the user-home layer).
- The walk must stop after inspecting a directory that contains a `.git` entry (file or directory) so project discovery never leaks outside a repository root.
- The walk must stop if `D.parent == D` (filesystem root), if the walk crosses a different filesystem device (`st_dev` change, best-effort), or after 64 parent steps.
- Any `OSError` or `PermissionError` while inspecting a directory must fail open (stop walking cleanly and return `None` without raising into host code).
- When `PUBRUN_NO_CONFIG_WALK` is set to a truthy value (`1`, `true`, `yes`, `on`, case-insensitive), the helper must inspect only `start_dir` and must not walk parents.

### R-02: Boot-time discovery parity
`src/pubrun/_config_boot.py::_boot_config_paths` must use the same upward-walk rules and boundary guards as `R-01` (stopping at the first matching ancestor, `.git` boundary, home-directory `~/.config` guard, mount boundary, and `PUBRUN_NO_CONFIG_WALK`), while remaining free of `pubrun.config` imports on the cold-start path.

### R-03: Within-directory precedence preserved
Within the matched project directory `D`, `D / ".config" / "pubrun" / "config.toml"` must load before `D / ".pubrun.toml"`, so `.pubrun.toml` wins when both files exist in `D`.

### R-04: Config-relative `[core].output_dir` anchoring
When resolving `[core].output_dir` in `src/pubrun/config.py::resolve_config` and `resolve_config_with_provenance`:
- First expand environment variables (`$VAR`, `${VAR}`) and home (`~`) via `os.path.expanduser(os.path.expandvars(raw))`.
- If the winning layer for `core.output_dir` is `"local"` and the expanded string is non-empty and relative (`not os.path.isabs(expanded)`), resolve it against the matched project directory `D` (`os.path.normpath(os.path.join(str(D), expanded))`). Note that when the key came from `D / ".config" / "pubrun" / "config.toml"`, the anchor is the project root `D`, not `D / ".config" / "pubrun"`.
- If the winning layer for `core.output_dir` is `"user"`, `"env"` (`PUBRUN_OUTPUT_DIR`), `"api"` (`pubrun.start(output_dir=...)`), or `"built-in"` (`""`), a relative path must remain relative to `Path.cwd()` (preserving user-global `output_dir = "./runs"` semantics).

### R-05: Provenance reporting
`src/pubrun/config.py::resolve_config_with_provenance` must return the exact same final `core.output_dir` value as `resolve_config`, and its provenance entry for `core.output_dir` must report the expanded, anchored value while keeping `layer = "local"`.

### R-06: CLI and status consistency
Commands that resolve the default output directory through `resolve_config()` (`pubrun status`, `pubrun show`, `pubrun diff`, `pubrun clean`, `pubrun inspect`, `pubrun methods`, `pubrun res`, `pubrun ui`) must automatically discover runs in the anchored project `output_dir` when invoked from any subdirectory under `D`.

### R-07: Backward compatibility
- When `.pubrun.toml` is in `Path.cwd()` and sets `output_dir = "custom_runs"`, resolving against `D = Path.cwd()` produces `<cwd>/custom_runs`, which points to the same directory as before.
- Existing environment-variable expansion (`$VAR`, `${VAR}`, `~`) and explicit `--dir` / `PUBRUN_OUTPUT_DIR` / `pubrun.start(output_dir=...)` precedence must remain unchanged.

## Acceptance criteria

1. Running a tracked script from `project/sub/deep/` with `project/.pubrun.toml` setting `[core].output_dir = "pubrun_out"` writes the run into `project/pubrun_out/pubrun-...` rather than `project/sub/deep/pubrun_out/pubrun-...`.
2. Running `import pubrun` from `project/sub/deep/` with `project/.pubrun.toml` setting `[imports].mode = "noauto"` respects `noauto` at boot time without loading `pubrun.core`.
3. A `.pubrun.toml` located in a parent directory above a repository's `.git` root is ignored when running inside that repository.
4. A relative `output_dir = "./my_runs"` set in `~/.config/pubrun/config.toml` or `PUBRUN_OUTPUT_DIR` resolves against `Path.cwd()`, not `~/.config/pubrun/`.
5. Setting `PUBRUN_NO_CONFIG_WALK=1` restricts local config lookup to `Path.cwd()` only.
6. Running `pubrun status` from `project/sub/deep/` without `--dir` lists the runs stored in `project/pubrun_out/`.

## Decisions

- **Stop at `.git` root:** Stopping after inspecting the repository root prevents a `.pubrun.toml` in a user's workspace parent (for example `~/projects/.pubrun.toml`) from silently overriding an independent repository inside it.
- **Anchor `.config/pubrun/config.toml` to project root `D`:** Users treat `.config/pubrun/config.toml` as an alternative location for project config, so `output_dir = "./runs"` inside it means `<project>/runs`, not `<project>/.config/pubrun/runs`.
- **Keep user-home relative `output_dir` CWD-relative:** Users who set `output_dir = "./runs"` in `~/.config/pubrun/config.toml` expect per-project `./runs`, never `~/.config/pubrun/runs`.

## Open questions

None. All boundaries, precedence rules, and backward-compatibility constraints are resolved above.
